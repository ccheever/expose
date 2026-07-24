#!/usr/bin/env python3

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path


MODULE_PATH = Path(__file__).with_name("stock_kmi_emergency_record.py")
SPEC = importlib.util.spec_from_file_location("stock_kmi_emergency_record", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
record_format = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = record_format
SPEC.loader.exec_module(record_format)

PROOF = "23" * 32
OTHER_PROOF = "42" * 32
NONCE = "987654321012345678"
OTHER_NONCE = "123456789"


def region_with(*records: bytes) -> bytes:
    region = bytearray(b"\xa5" * record_format.MIN_REGION_SIZE)
    for index, record in enumerate(records):
        start = index * record_format.SLOT_SIZE
        region[start : start + record_format.SLOT_SIZE] = record
    return bytes(region)

def zero_region_with(*records: bytes) -> bytes:
    region = bytearray(record_format.MIN_REGION_SIZE)
    for index, record in enumerate(records):
        start = index * record_format.SLOT_SIZE
        region[start : start + record_format.SLOT_SIZE] = record
    return bytes(region)


def sink_preflight(nonce: str = NONCE, sink: int = 1) -> bytes:
    return (
        f"expose-stock-kmi event=sink-preflight sink={sink} nonce={nonce}\n"
    ).encode("ascii")


def failure_terminal(
    nonce: str = NONCE,
    *,
    sink: int = 1,
    code: str = "module_load",
    primary: str = "module_load",
) -> bytes:
    return (
        "expose-stock-kmi event=failure "
        f"sink={sink} code={code} primary={primary} "
        "line=17 module=3 errno=13 taint=0 taint_errno=0 "
        f"nonce={nonce} detail=fixture failure detail\n"
    ).encode("ascii")


def credit_terminal(nonce: str = NONCE) -> bytes:
    return (
        f"expose-stock-kmi event=credit-boundary taint=0 nonce={nonce}\n"
    ).encode("ascii")


class EmergencyRecordTests(unittest.TestCase):
    def make_sysfs_capture(self, root: Path) -> None:
        values = {
            "link.txt": (
                "../../devices/virtual/expose_emergency_record/"
                "expose-emergency-record\n"
            ).encode(),
            "uevent.txt": (
                "MAJOR=240\nMINOR=0\nDEVNAME=expose-emergency-record\n"
            ).encode(),
            "format.txt": b"stock-kmi-emergency-record-v1\n",
            "physical_address.txt": b"0x00000000aff00000\n",
            "region_size.txt": b"65536\n",
            "slot_size.txt": b"1024\n",
            "max_payload.txt": b"512\n",
            "provisioning_sha256.txt": f"{PROOF}\n".encode(),
        }
        for name, value in values.items():
            (root / name).write_bytes(value)

    def test_positive_sysfs_identity_is_deterministic(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.make_sysfs_capture(root)
            first = record_format.inspect_sysfs_directory(root, 240, 0)
            second = record_format.inspect_sysfs_directory(root, 240, 0)
        self.assertEqual(first, second)
        self.assertEqual(first["format"], "stock-kmi-sink1-sysfs-v2")
        self.assertEqual(first["physical_address"], "0x00000000aff00000")
        self.assertEqual(first["region_size"], 65536)
        self.assertEqual(
            first["sysfs_identity_sha256"],
            "77ae1f08c60fb1c1db593302f2b070bbe5f94c514ce0e94d7e79c7d7377affcd",
        )

    def test_sysfs_identity_rejects_geometry_drift(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.make_sysfs_capture(root)
            (root / "slot_size.txt").write_bytes(b"2048\n")
            with self.assertRaisesRegex(record_format.FormatError, "slot size"):
                record_format.inspect_sysfs_directory(root, 240, 0)

    def test_positive_records_and_random_free_space(self) -> None:
        first = record_format.encode_record(1, b"first\n", PROOF)
        second = record_format.encode_record(2, b"second\n", PROOF)
        report = record_format.inspect_region(region_with(first, second), PROOF)
        self.assertEqual(report["record_count"], 2)
        self.assertEqual(report["next_sequence"], 3)
        self.assertEqual(report["first_free_slot"], 2)
        self.assertEqual(report["records"][1]["payload_utf8"], "second\n")

    def test_empty_random_region_is_available(self) -> None:
        report = record_format.inspect_region(region_with(), PROOF)
        self.assertEqual(report["record_count"], 0)
        self.assertEqual(report["first_free_slot"], 0)

    def test_strict_driver_capture_requires_zero_free_slots(self) -> None:
        record = record_format.encode_record(1, b"first\n", PROOF)
        report = record_format.inspect_region(
            zero_region_with(record),
            PROOF,
            require_zero_free_slots=True,
        )
        self.assertEqual(report["record_count"], 1)
        with self.assertRaisesRegex(record_format.FormatError, "zero-filled"):
            record_format.inspect_region(
                region_with(record),
                PROOF,
                require_zero_free_slots=True,
            )

    def test_torn_commit_is_rejected(self) -> None:
        record = bytearray(record_format.encode_record(1, b"failure\n", PROOF))
        record[record_format.COMMIT_OFFSET :] = b"\x00" * len(record_format.COMMIT)
        with self.assertRaisesRegex(record_format.FormatError, "torn commit"):
            record_format.inspect_region(region_with(bytes(record)), PROOF)

    def test_payload_corruption_is_rejected(self) -> None:
        record = bytearray(record_format.encode_record(1, b"failure\n", PROOF))
        record[record_format.HEADER_SIZE] ^= 0x01
        with self.assertRaisesRegex(record_format.FormatError, "payload CRC mismatch"):
            record_format.inspect_region(region_with(bytes(record)), PROOF)

    def test_record_corruption_is_rejected(self) -> None:
        record = bytearray(record_format.encode_record(1, b"failure\n", PROOF))
        record[record_format.HEADER_SIZE + len(b"failure\n") + 7] = 1
        with self.assertRaisesRegex(record_format.FormatError, "nonzero padding"):
            record_format.inspect_region(region_with(bytes(record)), PROOF)

    def test_sequence_gap_is_rejected(self) -> None:
        record = record_format.encode_record(2, b"failure\n", PROOF)
        with self.assertRaisesRegex(record_format.FormatError, "expected sequence 1"):
            record_format.inspect_region(region_with(record), PROOF)

    def test_committed_record_after_free_slot_is_rejected(self) -> None:
        region = bytearray(region_with())
        second = record_format.encode_record(2, b"failure\n", PROOF)
        region[record_format.SLOT_SIZE : 2 * record_format.SLOT_SIZE] = second
        with self.assertRaisesRegex(record_format.FormatError, "follows free slot"):
            record_format.inspect_region(bytes(region), PROOF)

    def test_provisioning_mismatch_is_rejected(self) -> None:
        record = record_format.encode_record(1, b"failure\n", OTHER_PROOF)
        with self.assertRaisesRegex(record_format.FormatError, "identity mismatch"):
            record_format.inspect_region(region_with(record), PROOF)

    def test_mixed_provisioning_is_rejected(self) -> None:
        first = record_format.encode_record(1, b"first\n", PROOF)
        second = record_format.encode_record(2, b"second\n", OTHER_PROOF)
        with self.assertRaisesRegex(record_format.FormatError, "mixed provisioning"):
            record_format.inspect_region(region_with(first, second))

    def test_oversize_payload_is_rejected(self) -> None:
        with self.assertRaisesRegex(record_format.FormatError, "1..512"):
            record_format.encode_record(
                1, b"x" * (record_format.MAX_PAYLOAD_SIZE + 1), PROOF
            )

    def test_bad_region_geometry_is_rejected(self) -> None:
        with self.assertRaisesRegex(record_format.FormatError, "region: size"):
            record_format.inspect_region(b"\x00" * record_format.SLOT_SIZE, PROOF)

    def test_failure_transaction_matches_exact_ordered_pair(self) -> None:
        old = record_format.encode_record(
            1, sink_preflight(OTHER_NONCE), PROOF
        )
        preflight = record_format.encode_record(2, sink_preflight(), PROOF)
        terminal = record_format.encode_record(3, failure_terminal(), PROOF)
        report = record_format.inspect_region(
            region_with(old, preflight, terminal),
            PROOF,
            expected_nonce=NONCE,
            expected_event="failure",
            expected_failure_code="module_load",
        )
        match = report["transaction_match"]
        self.assertEqual(match["preflight_sequence"], 2)
        self.assertEqual(match["terminal_sequence"], 3)
        self.assertEqual(match["same_nonce_record_count"], 2)
        self.assertEqual(match["terminal"]["code"], "module_load")
        self.assertEqual(match["terminal"]["detail"], "fixture failure detail")

    def test_credit_boundary_transaction_matches_exact_ordered_pair(self) -> None:
        preflight = record_format.encode_record(1, sink_preflight(), PROOF)
        terminal = record_format.encode_record(2, credit_terminal(), PROOF)
        report = record_format.inspect_region(
            region_with(preflight, terminal),
            PROOF,
            expected_nonce=NONCE,
            expected_event="credit-boundary",
        )
        match = report["transaction_match"]
        self.assertEqual(match["terminal_event"], "credit-boundary")
        self.assertEqual(match["terminal"]["taint"], 0)

    def test_transaction_rejects_missing_preflight(self) -> None:
        terminal = record_format.encode_record(1, failure_terminal(), PROOF)
        with self.assertRaisesRegex(record_format.FormatError, "one canonical"):
            record_format.inspect_region(
                region_with(terminal),
                PROOF,
                expected_nonce=NONCE,
                expected_event="failure",
                expected_failure_code="module_load",
            )

    def test_transaction_rejects_missing_terminal(self) -> None:
        preflight = record_format.encode_record(1, sink_preflight(), PROOF)
        with self.assertRaisesRegex(record_format.FormatError, "one canonical failure"):
            record_format.inspect_region(
                region_with(preflight),
                PROOF,
                expected_nonce=NONCE,
                expected_event="failure",
                expected_failure_code="module_load",
            )

    def test_transaction_rejects_duplicate_preflight(self) -> None:
        first = record_format.encode_record(1, sink_preflight(), PROOF)
        second = record_format.encode_record(2, sink_preflight(), PROOF)
        terminal = record_format.encode_record(3, failure_terminal(), PROOF)
        with self.assertRaisesRegex(record_format.FormatError, "found 2"):
            record_format.inspect_region(
                region_with(first, second, terminal),
                PROOF,
                expected_nonce=NONCE,
                expected_event="failure",
                expected_failure_code="module_load",
            )

    def test_transaction_rejects_duplicate_terminal(self) -> None:
        preflight = record_format.encode_record(1, sink_preflight(), PROOF)
        first = record_format.encode_record(2, failure_terminal(), PROOF)
        second = record_format.encode_record(3, failure_terminal(), PROOF)
        with self.assertRaisesRegex(record_format.FormatError, "terminal, found 2"):
            record_format.inspect_region(
                region_with(preflight, first, second),
                PROOF,
                expected_nonce=NONCE,
                expected_event="failure",
                expected_failure_code="module_load",
            )

    def test_transaction_rejects_terminal_before_preflight(self) -> None:
        terminal = record_format.encode_record(1, credit_terminal(), PROOF)
        preflight = record_format.encode_record(2, sink_preflight(), PROOF)
        with self.assertRaisesRegex(record_format.FormatError, "does not follow"):
            record_format.inspect_region(
                region_with(terminal, preflight),
                PROOF,
                expected_nonce=NONCE,
                expected_event="credit-boundary",
            )

    def test_transaction_rejects_other_same_nonce_record(self) -> None:
        preflight = record_format.encode_record(1, sink_preflight(), PROOF)
        extra = record_format.encode_record(
            2,
            (
                f"expose-stock-kmi event=diagnostic nonce={NONCE}\n"
            ).encode("ascii"),
            PROOF,
        )
        terminal = record_format.encode_record(3, credit_terminal(), PROOF)
        with self.assertRaisesRegex(record_format.FormatError, "noncanonical record"):
            record_format.inspect_region(
                region_with(preflight, extra, terminal),
                PROOF,
                expected_nonce=NONCE,
                expected_event="credit-boundary",
            )

    def test_transaction_rejects_other_same_nonce_terminal(self) -> None:
        preflight = record_format.encode_record(1, sink_preflight(), PROOF)
        failure = record_format.encode_record(2, failure_terminal(), PROOF)
        credit = record_format.encode_record(3, credit_terminal(), PROOF)
        with self.assertRaisesRegex(
            record_format.FormatError, "unexpected same-nonce terminal"
        ):
            record_format.inspect_region(
                region_with(preflight, failure, credit),
                PROOF,
                expected_nonce=NONCE,
                expected_event="failure",
                expected_failure_code="module_load",
            )

    def test_transaction_rejects_noncanonical_preflight(self) -> None:
        malformed = record_format.encode_record(
            1,
            (
                "expose-stock-kmi event=sink-preflight "
                f"sink=01 nonce={NONCE}\n"
            ).encode("ascii"),
            PROOF,
        )
        terminal = record_format.encode_record(2, credit_terminal(), PROOF)
        with self.assertRaisesRegex(record_format.FormatError, "noncanonical record"):
            record_format.inspect_region(
                region_with(malformed, terminal),
                PROOF,
                expected_nonce=NONCE,
                expected_event="credit-boundary",
            )

    def test_transaction_rejects_noncanonical_terminal(self) -> None:
        preflight = record_format.encode_record(1, sink_preflight(), PROOF)
        malformed = record_format.encode_record(
            2,
            (
                "expose-stock-kmi event=failure "
                "sink=1 code=module_load primary=module_load "
                "line=017 module=3 errno=13 taint=0 taint_errno=0 "
                f"nonce={NONCE} detail=fixture\n"
            ).encode("ascii"),
            PROOF,
        )
        with self.assertRaisesRegex(record_format.FormatError, "noncanonical record"):
            record_format.inspect_region(
                region_with(preflight, malformed),
                PROOF,
                expected_nonce=NONCE,
                expected_event="failure",
                expected_failure_code="module_load",
            )

    def test_transaction_rejects_wrong_sink(self) -> None:
        preflight = record_format.encode_record(
            1, sink_preflight(sink=0), PROOF
        )
        terminal = record_format.encode_record(2, failure_terminal(), PROOF)
        with self.assertRaisesRegex(record_format.FormatError, "sink-1 preflight"):
            record_format.inspect_region(
                region_with(preflight, terminal),
                PROOF,
                expected_nonce=NONCE,
                expected_event="failure",
                expected_failure_code="module_load",
            )

    def test_transaction_rejects_wrong_failure_code(self) -> None:
        preflight = record_format.encode_record(1, sink_preflight(), PROOF)
        terminal = record_format.encode_record(
            2, failure_terminal(code="module_hash"), PROOF
        )
        with self.assertRaisesRegex(record_format.FormatError, "does not match"):
            record_format.inspect_region(
                region_with(preflight, terminal),
                PROOF,
                expected_nonce=NONCE,
                expected_event="failure",
                expected_failure_code="module_load",
            )

    def test_transaction_rejects_wrong_primary_failure(self) -> None:
        preflight = record_format.encode_record(1, sink_preflight(), PROOF)
        terminal = record_format.encode_record(
            2, failure_terminal(primary="module_hash"), PROOF
        )
        with self.assertRaisesRegex(record_format.FormatError, "primary failure"):
            record_format.inspect_region(
                region_with(preflight, terminal),
                PROOF,
                expected_nonce=NONCE,
                expected_event="failure",
                expected_failure_code="module_load",
            )

    def test_transaction_accepts_declared_distinct_primary_failure(self) -> None:
        preflight = record_format.encode_record(1, sink_preflight(), PROOF)
        terminal = record_format.encode_record(
            2,
            failure_terminal(code="evidence_write", primary="module_load"),
            PROOF,
        )
        report = record_format.inspect_region(
            region_with(preflight, terminal),
            PROOF,
            expected_nonce=NONCE,
            expected_event="failure",
            expected_failure_code="evidence_write",
            expected_primary_failure_code="module_load",
        )
        self.assertEqual(
            report["transaction_match"]["terminal"]["code"], "evidence_write"
        )
        self.assertEqual(
            report["transaction_match"]["terminal"]["primary"], "module_load"
        )

    def test_transaction_cli_emits_match_report(self) -> None:
        preflight = record_format.encode_record(1, sink_preflight(), PROOF)
        terminal = record_format.encode_record(2, credit_terminal(), PROOF)
        with tempfile.TemporaryDirectory() as directory:
            region_path = Path(directory) / "region.raw"
            region_path.write_bytes(region_with(preflight, terminal))
            output = io.StringIO()
            errors = io.StringIO()
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
                result = record_format.main(
                    [
                        str(region_path),
                        "--expected-provisioning-sha256",
                        PROOF,
                        "--expected-nonce",
                        NONCE,
                        "--expected-event",
                        "credit-boundary",
                    ]
                )
        self.assertEqual(result, 0, errors.getvalue())
        report = json.loads(output.getvalue())
        self.assertEqual(
            report["transaction_match"]["terminal_event"], "credit-boundary"
        )


if __name__ == "__main__":
    unittest.main()
