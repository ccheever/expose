#!/usr/bin/env python3
"""Inspect the bounded reserved-memory evidence log used by stock-KMI stage0."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import struct
import sys
import zlib
from dataclasses import dataclass
from pathlib import Path


# @ref LLP 0137#stock-kmi-kernel-module-contract — the independent pre-UFS
# sink has a fixed, integrity-checked format so post-reset evidence can be
# validated without trusting the module closure that caused the reset.
MAGIC = b"EXSKMI1\x00"
COMMIT = b"COMMIT1\x00"
VERSION = 1
SLOT_SIZE = 1024
MAX_PAYLOAD_SIZE = 512
MIN_REGION_SIZE = 64 * 1024
MAX_REGION_SIZE = 1024 * 1024
COMMIT_OFFSET = SLOT_SIZE - len(COMMIT)
HEADER = struct.Struct("<8sHHIQIIII32s")
HEADER_SIZE = HEADER.size
RECORD_CRC_OFFSET = 32
SHA256_RE = re.compile(r"[0-9a-f]{64}")
PHYSICAL_ADDRESS_RE = re.compile(r"0x[0-9a-f]{16}\n")
CANONICAL_DECIMAL_RE = re.compile(r"(?:0|[1-9][0-9]*)\n")
SYSFS_ATTRIBUTE_NAMES = (
    "format",
    "physical_address",
    "region_size",
    "slot_size",
    "max_payload",
    "provisioning_sha256",
)
U64_MAX = 2**64 - 1
U32_MAX = 2**32 - 1
INT32_MIN = -(2**31)
INT32_MAX = 2**31 - 1
CANONICAL_UNSIGNED_BYTES = rb"(?:0|[1-9][0-9]*)"
CANONICAL_NONZERO_UNSIGNED_BYTES = rb"[1-9][0-9]*"
CANONICAL_SIGNED_BYTES = rb"(?:0|-?[1-9][0-9]*)"
CANONICAL_IDENTIFIER_BYTES = rb"[a-z][a-z0-9_]{0,63}"
SINK_PREFLIGHT_RECORD_RE = re.compile(
    rb"expose-stock-kmi event=sink-preflight "
    rb"sink=(?P<sink>"
    + CANONICAL_UNSIGNED_BYTES
    + rb") nonce=(?P<nonce>"
    + CANONICAL_NONZERO_UNSIGNED_BYTES
    + rb")\n"
)
FAILURE_RECORD_RE = re.compile(
    rb"expose-stock-kmi event=failure "
    rb"sink=(?P<sink>"
    + CANONICAL_UNSIGNED_BYTES
    + rb") code=(?P<code>"
    + CANONICAL_IDENTIFIER_BYTES
    + rb") primary=(?P<primary>"
    + CANONICAL_IDENTIFIER_BYTES
    + rb") line=(?P<line>"
    + CANONICAL_UNSIGNED_BYTES
    + rb") module=(?P<module>"
    + CANONICAL_UNSIGNED_BYTES
    + rb") errno=(?P<errno>"
    + CANONICAL_SIGNED_BYTES
    + rb") taint=(?P<taint>(?:unreadable|"
    + CANONICAL_UNSIGNED_BYTES
    + rb")) taint_errno=(?P<taint_errno>"
    + CANONICAL_SIGNED_BYTES
    + rb") nonce=(?P<nonce>"
    + CANONICAL_NONZERO_UNSIGNED_BYTES
    + rb") detail=(?P<detail>[\x20-\x7e]*)\n"
)
CREDIT_BOUNDARY_RECORD_RE = re.compile(
    rb"expose-stock-kmi event=credit-boundary taint=(?P<taint>"
    + CANONICAL_UNSIGNED_BYTES
    + rb") nonce=(?P<nonce>"
    + CANONICAL_NONZERO_UNSIGNED_BYTES
    + rb")\n"
)


class FormatError(ValueError):
    """The raw region does not satisfy the canonical on-media format."""


@dataclass(frozen=True)
class Record:
    slot: int
    sequence: int
    payload: bytes
    provisioning_sha256: str
    payload_crc32: int
    record_crc32: int

    def as_json(self) -> dict[str, object]:
        try:
            payload_utf8: str | None = self.payload.decode("utf-8")
        except UnicodeDecodeError:
            payload_utf8 = None
        return {
            "slot": self.slot,
            "sequence": self.sequence,
            "payload_length": len(self.payload),
            "payload_crc32": f"{self.payload_crc32:08x}",
            "record_crc32": f"{self.record_crc32:08x}",
            "payload_sha256": hashlib.sha256(self.payload).hexdigest(),
            "payload_hex": self.payload.hex(),
            "payload_utf8": payload_utf8,
            "provisioning_sha256": self.provisioning_sha256,
        }


def _canonical_sha256(value: str, where: str) -> str:
    if SHA256_RE.fullmatch(value) is None:
        raise FormatError(f"{where}: expected 64 lowercase hexadecimal characters")
    return value


def _canonical_nonce(value: str, where: str) -> str:
    if (
        not isinstance(value, str)
        or re.fullmatch(r"[1-9][0-9]*", value) is None
        or int(value, 10) > U64_MAX
    ):
        raise FormatError(
            f"{where}: expected canonical nonzero unsigned 64-bit decimal"
        )
    return value


def _canonical_identifier(value: str, where: str) -> str:
    if (
        not isinstance(value, str)
        or re.fullmatch(r"[a-z][a-z0-9_]{0,63}", value) is None
    ):
        raise FormatError(f"{where}: expected a canonical lowercase identifier")
    return value


def _match_unsigned(
    match: re.Match[bytes], name: str, maximum: int, where: str
) -> int:
    value = int(match.group(name), 10)
    if value > maximum:
        raise FormatError(f"{where}: {name} is outside its producer type")
    return value


def _match_signed(match: re.Match[bytes], name: str, where: str) -> int:
    value = int(match.group(name), 10)
    if value < INT32_MIN or value > INT32_MAX:
        raise FormatError(f"{where}: {name} is outside signed int")
    return value


def _parse_transaction_payload(
    payload: bytes, sequence: int
) -> dict[str, object] | None:
    where = f"sequence {sequence}"
    match = SINK_PREFLIGHT_RECORD_RE.fullmatch(payload)
    if match is not None:
        return {
            "event": "sink-preflight",
            "sink": _match_unsigned(match, "sink", U32_MAX, where),
            "nonce": str(_match_unsigned(match, "nonce", U64_MAX, where)),
        }

    match = FAILURE_RECORD_RE.fullmatch(payload)
    if match is not None:
        taint_raw = match.group("taint")
        taint: int | str
        if taint_raw == b"unreadable":
            taint = "unreadable"
        else:
            taint = int(taint_raw, 10)
            if taint > U64_MAX:
                raise FormatError(f"{where}: taint is outside unsigned long")
        return {
            "event": "failure",
            "sink": _match_unsigned(match, "sink", U32_MAX, where),
            "code": match.group("code").decode("ascii"),
            "primary": match.group("primary").decode("ascii"),
            "line": _match_unsigned(match, "line", U64_MAX, where),
            "module": _match_unsigned(match, "module", U64_MAX, where),
            "errno": _match_signed(match, "errno", where),
            "taint": taint,
            "taint_errno": _match_signed(match, "taint_errno", where),
            "nonce": str(_match_unsigned(match, "nonce", U64_MAX, where)),
            "detail": match.group("detail").decode("ascii"),
        }

    match = CREDIT_BOUNDARY_RECORD_RE.fullmatch(payload)
    if match is not None:
        return {
            "event": "credit-boundary",
            "taint": _match_unsigned(match, "taint", U64_MAX, where),
            "nonce": str(_match_unsigned(match, "nonce", U64_MAX, where)),
        }
    return None


# @ref LLP 0137#stock-kmi-kernel-module-contract — evidence is creditable only
# when this sink contains exactly one canonical pre-insertion proof and one
# later terminal record for the named transaction. A nonce substring may never
# make a malformed or additional record look like either half of that pair.
def match_transaction(
    records: list[Record],
    expected_nonce: str,
    expected_event: str,
    expected_failure_code: str | None = None,
    expected_primary_failure_code: str | None = None,
) -> dict[str, object]:
    expected_nonce = _canonical_nonce(expected_nonce, "expected nonce")
    if expected_event not in ("failure", "credit-boundary"):
        raise FormatError(
            "expected event: expected either failure or credit-boundary"
        )
    if expected_event == "failure":
        if expected_failure_code is None:
            raise FormatError("expected failure code is required for failure")
        expected_failure_code = _canonical_identifier(
            expected_failure_code, "expected failure code"
        )
        if expected_primary_failure_code is None:
            expected_primary_failure_code = expected_failure_code
        expected_primary_failure_code = _canonical_identifier(
            expected_primary_failure_code, "expected primary failure code"
        )
    elif (
        expected_failure_code is not None
        or expected_primary_failure_code is not None
    ):
        raise FormatError(
            "expected failure codes are valid only for a failure transaction"
        )

    nonce_field = re.compile(
        rb"nonce=" + re.escape(expected_nonce.encode("ascii")) + rb"(?![0-9])"
    )
    preflights: list[tuple[Record, dict[str, object]]] = []
    terminals: list[tuple[Record, dict[str, object]]] = []
    for record in records:
        parsed = _parse_transaction_payload(record.payload, record.sequence)
        if parsed is None:
            if nonce_field.search(record.payload) is not None:
                raise FormatError(
                    f"sequence {record.sequence}: noncanonical record carries "
                    "the expected nonce"
                )
            continue
        if parsed["nonce"] != expected_nonce:
            continue
        if parsed["event"] == "sink-preflight":
            if parsed["sink"] != 1:
                raise FormatError(
                    f"sequence {record.sequence}: expected sink-1 preflight"
                )
            preflights.append((record, parsed))
            continue
        if parsed["event"] != expected_event:
            raise FormatError(
                f"sequence {record.sequence}: unexpected same-nonce terminal "
                f"event {parsed['event']}"
            )
        if expected_event == "failure":
            if parsed["sink"] != 1:
                raise FormatError(
                    f"sequence {record.sequence}: expected sink-1 failure"
                )
            if parsed["code"] != expected_failure_code:
                raise FormatError(
                    f"sequence {record.sequence}: failure code "
                    f"{parsed['code']} does not match {expected_failure_code}"
                )
            if parsed["primary"] != expected_primary_failure_code:
                raise FormatError(
                    f"sequence {record.sequence}: primary failure "
                    f"{parsed['primary']} does not match "
                    f"{expected_primary_failure_code}"
                )
        terminals.append((record, parsed))

    if len(preflights) != 1:
        raise FormatError(
            "transaction: expected exactly one canonical sink-1 preflight, "
            f"found {len(preflights)}"
        )
    if len(terminals) != 1:
        raise FormatError(
            f"transaction: expected exactly one canonical {expected_event} "
            f"terminal, found {len(terminals)}"
        )
    preflight_record, _preflight = preflights[0]
    terminal_record, terminal = terminals[0]
    if preflight_record.sequence >= terminal_record.sequence:
        raise FormatError(
            "transaction: terminal sequence does not follow sink-1 preflight"
        )

    return {
        "format": "stock-kmi-transaction-match-v1",
        "nonce": expected_nonce,
        "sink": 1,
        "same_nonce_record_count": 2,
        "preflight_sequence": preflight_record.sequence,
        "terminal_event": expected_event,
        "terminal_sequence": terminal_record.sequence,
        "terminal": terminal,
    }


def _record_crc(slot: bytes | bytearray) -> int:
    canonical = bytearray(slot)
    canonical[RECORD_CRC_OFFSET : RECORD_CRC_OFFSET + 4] = b"\x00" * 4
    return zlib.crc32(canonical[len(MAGIC) : COMMIT_OFFSET]) & 0xFFFFFFFF


def encode_record(
    sequence: int, payload: bytes, provisioning_sha256: str
) -> bytes:
    """Create one canonical slot for fixtures and format interoperability tests."""

    if sequence <= 0 or sequence > (2**64 - 1):
        raise FormatError("sequence: expected an unsigned nonzero 64-bit integer")
    if not payload or len(payload) > MAX_PAYLOAD_SIZE:
        raise FormatError(f"payload: expected 1..{MAX_PAYLOAD_SIZE} bytes")
    proof = bytes.fromhex(_canonical_sha256(provisioning_sha256, "provisioning"))
    payload_crc = zlib.crc32(payload) & 0xFFFFFFFF
    slot = bytearray(SLOT_SIZE)
    HEADER.pack_into(
        slot,
        0,
        MAGIC,
        VERSION,
        HEADER_SIZE,
        SLOT_SIZE,
        sequence,
        len(payload),
        payload_crc,
        0,
        0,
        proof,
    )
    slot[HEADER_SIZE : HEADER_SIZE + len(payload)] = payload
    struct.pack_into("<I", slot, RECORD_CRC_OFFSET, _record_crc(slot))
    slot[COMMIT_OFFSET:] = COMMIT
    return bytes(slot)


def _decode_record(
    slot_index: int,
    slot: bytes,
    expected_provisioning_sha256: str | None,
) -> Record | None:
    magic = slot[: len(MAGIC)]
    commit = slot[COMMIT_OFFSET:]
    if magic != MAGIC and commit != COMMIT:
        return None
    if magic != MAGIC or commit != COMMIT:
        raise FormatError(f"slot {slot_index}: torn commit marker")

    (
        _magic,
        version,
        header_size,
        slot_size,
        sequence,
        payload_length,
        payload_crc,
        record_crc,
        flags,
        proof,
    ) = HEADER.unpack_from(slot)
    if version != VERSION or header_size != HEADER_SIZE or slot_size != SLOT_SIZE:
        raise FormatError(f"slot {slot_index}: unsupported record geometry")
    if sequence != slot_index + 1:
        raise FormatError(
            f"slot {slot_index}: expected sequence {slot_index + 1}, got {sequence}"
        )
    if payload_length == 0 or payload_length > MAX_PAYLOAD_SIZE:
        raise FormatError(f"slot {slot_index}: invalid payload length")
    if flags != 0:
        raise FormatError(f"slot {slot_index}: nonzero reserved flags")
    payload = slot[HEADER_SIZE : HEADER_SIZE + payload_length]
    if any(slot[HEADER_SIZE + payload_length : COMMIT_OFFSET]):
        raise FormatError(f"slot {slot_index}: noncanonical nonzero padding")
    actual_payload_crc = zlib.crc32(payload) & 0xFFFFFFFF
    if actual_payload_crc != payload_crc:
        raise FormatError(f"slot {slot_index}: payload CRC mismatch")
    actual_record_crc = _record_crc(slot)
    if actual_record_crc != record_crc:
        raise FormatError(f"slot {slot_index}: record CRC mismatch")
    proof_hex = proof.hex()
    if expected_provisioning_sha256 is not None and (
        proof_hex != expected_provisioning_sha256
    ):
        raise FormatError(f"slot {slot_index}: provisioning identity mismatch")
    return Record(
        slot=slot_index,
        sequence=sequence,
        payload=payload,
        provisioning_sha256=proof_hex,
        payload_crc32=payload_crc,
        record_crc32=record_crc,
    )


def sink1_sysfs_identity(
    major: int,
    minor: int,
    link: bytes,
    uevent: bytes,
    attributes: dict[str, bytes],
) -> str:
    """Hash the exact static sysfs identity attested by the production loader."""

    if (
        not isinstance(major, int)
        or isinstance(major, bool)
        or major < 1
        or major > 4095
        or not isinstance(minor, int)
        or isinstance(minor, bool)
        or minor < 0
        or minor > 1048575
    ):
        raise FormatError("sysfs identity: invalid Linux dev_t")
    if (
        not link
        or len(link) > 4096
        or any(byte < 0x20 or byte > 0x7E for byte in link)
    ):
        raise FormatError("sysfs identity: malformed raw device link")
    if not uevent or len(uevent) > 16384 or not uevent.endswith(b"\n"):
        raise FormatError("sysfs identity: malformed uevent")
    for line in uevent.splitlines(keepends=True):
        if (
            line == b"\n"
            or not line.endswith(b"\n")
            or any(byte < 0x20 or byte > 0x7E for byte in line[:-1])
        ):
            raise FormatError("sysfs identity: malformed uevent line")
    if set(attributes) != set(SYSFS_ATTRIBUTE_NAMES):
        raise FormatError("sysfs identity: wrong static attribute set")
    for name in SYSFS_ATTRIBUTE_NAMES:
        value = attributes[name]
        if (
            not value
            or len(value) > 128
            or not value.endswith(b"\n")
            or b"\n" in value[:-1]
            or any(byte < 0x20 or byte > 0x7E for byte in value[:-1])
        ):
            raise FormatError(f"sysfs identity: malformed {name} value")
    if attributes["format"] != b"stock-kmi-emergency-record-v1\n":
        raise FormatError("sysfs identity: wrong record format")
    if PHYSICAL_ADDRESS_RE.fullmatch(
        attributes["physical_address"].decode("ascii")
    ) is None:
        raise FormatError("sysfs identity: noncanonical physical address")
    region_text = attributes["region_size"].decode("ascii")
    if CANONICAL_DECIMAL_RE.fullmatch(region_text) is None:
        raise FormatError("sysfs identity: noncanonical region size")
    region_size = int(region_text[:-1], 10)
    if (
        region_size < MIN_REGION_SIZE
        or region_size > MAX_REGION_SIZE
        or region_size & (region_size - 1)
    ):
        raise FormatError("sysfs identity: unsupported region size")
    if attributes["slot_size"] != f"{SLOT_SIZE}\n".encode("ascii"):
        raise FormatError("sysfs identity: wrong slot size")
    if attributes["max_payload"] != f"{MAX_PAYLOAD_SIZE}\n".encode("ascii"):
        raise FormatError("sysfs identity: wrong maximum payload")
    provisioning = attributes["provisioning_sha256"].decode("ascii")[:-1]
    _canonical_sha256(provisioning, "sysfs provisioning")

    canonical = bytearray(
        (
            "stock-kmi-sink1-sysfs-v2\n"
            f"major={major}\n"
            f"minor={minor}\n"
            f"link-size={len(link)}\n"
        ).encode("ascii")
    )
    canonical.extend(link)
    canonical.extend(b"\n")
    canonical.extend(f"uevent-size={len(uevent)}\n".encode("ascii"))
    canonical.extend(uevent)
    canonical.extend(
        f"attribute-count={len(SYSFS_ATTRIBUTE_NAMES)}\n".encode("ascii")
    )
    for name in SYSFS_ATTRIBUTE_NAMES:
        value = attributes[name]
        canonical.extend(
            f"attribute={name}\nvalue-size={len(value)}\n".encode("ascii")
        )
        canonical.extend(value)
    return hashlib.sha256(canonical).hexdigest()


def inspect_sysfs_directory(directory: Path, major: int, minor: int) -> dict[str, object]:
    try:
        link_line = (directory / "link.txt").read_bytes()
        uevent = (directory / "uevent.txt").read_bytes()
        attributes = {
            name: (directory / f"{name}.txt").read_bytes()
            for name in SYSFS_ATTRIBUTE_NAMES
        }
    except OSError as error:
        raise FormatError(f"sysfs identity read failed: {error}") from error
    if link_line.endswith(b"\r\n"):
        link = link_line[:-2]
    elif link_line.endswith(b"\n"):
        link = link_line[:-1]
    else:
        raise FormatError("sysfs identity: readlink capture is unterminated")
    digest = sink1_sysfs_identity(major, minor, link, uevent, attributes)
    return {
        "format": "stock-kmi-sink1-sysfs-v2",
        "major": major,
        "minor": minor,
        "physical_address": attributes["physical_address"].decode("ascii").strip(),
        "region_size": int(attributes["region_size"].decode("ascii").strip(), 10),
        "provisioning_sha256": attributes["provisioning_sha256"]
        .decode("ascii")
        .strip(),
        "sysfs_identity_sha256": digest,
    }


def inspect_region(
    raw: bytes,
    expected_provisioning_sha256: str | None = None,
    *,
    expected_nonce: str | None = None,
    expected_event: str | None = None,
    expected_failure_code: str | None = None,
    expected_primary_failure_code: str | None = None,
    require_zero_free_slots: bool = False,
) -> dict[str, object]:
    if expected_provisioning_sha256 is not None:
        expected_provisioning_sha256 = _canonical_sha256(
            expected_provisioning_sha256, "expected provisioning"
        )
    if (
        len(raw) < MIN_REGION_SIZE
        or len(raw) > MAX_REGION_SIZE
        or len(raw) % SLOT_SIZE != 0
    ):
        raise FormatError(
            "region: size must be a 1024-byte multiple between "
            f"{MIN_REGION_SIZE} and {MAX_REGION_SIZE}"
        )

    records: list[Record] = []
    first_free: int | None = None
    provisioning_identity: str | None = expected_provisioning_sha256
    for slot_index in range(len(raw) // SLOT_SIZE):
        start = slot_index * SLOT_SIZE
        record = _decode_record(
            slot_index,
            raw[start : start + SLOT_SIZE],
            expected_provisioning_sha256,
        )
        if record is None:
            if require_zero_free_slots and any(
                raw[start : start + SLOT_SIZE]
            ):
                raise FormatError(
                    f"slot {slot_index}: free slot is not zero-filled"
                )
            if first_free is None:
                first_free = slot_index
            continue
        if first_free is not None:
            raise FormatError(
                f"slot {slot_index}: committed record follows free slot {first_free}"
            )
        if provisioning_identity is None:
            provisioning_identity = record.provisioning_sha256
        elif record.provisioning_sha256 != provisioning_identity:
            raise FormatError(f"slot {slot_index}: mixed provisioning identity")
        records.append(record)

    report: dict[str, object] = {
        "format": "stock-kmi-emergency-record-v1",
        "region_size": len(raw),
        "region_sha256": hashlib.sha256(raw).hexdigest(),
        "slot_size": SLOT_SIZE,
        "slot_count": len(raw) // SLOT_SIZE,
        "record_count": len(records),
        "next_sequence": len(records) + 1,
        "first_free_slot": first_free,
        "full": first_free is None,
        "provisioning_sha256": provisioning_identity,
        "records": [record.as_json() for record in records],
    }
    transaction_requested = any(
        value is not None
        for value in (
            expected_nonce,
            expected_event,
            expected_failure_code,
            expected_primary_failure_code,
        )
    )
    if transaction_requested:
        if expected_nonce is None or expected_event is None:
            raise FormatError(
                "transaction match requires expected nonce and expected event"
            )
        report["transaction_match"] = match_transaction(
            records,
            expected_nonce,
            expected_event,
            expected_failure_code,
            expected_primary_failure_code,
        )
    return report


def read_region_path(path: Path) -> bytes:
    """Read one stable, nonsymlinked, bounded regular region capture."""

    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(
        os, "O_NOFOLLOW", 0
    )
    try:
        fd = os.open(path, flags)
    except OSError as error:
        raise FormatError(f"region open failed: {error}") from error
    try:
        before = os.fstat(fd)
        if (
            not stat.S_ISREG(before.st_mode)
            or before.st_size < MIN_REGION_SIZE
            or before.st_size > MAX_REGION_SIZE
        ):
            raise FormatError("region path is not a bounded regular file")
        chunks: list[bytes] = []
        remaining = before.st_size
        while remaining:
            chunk = os.read(fd, min(remaining, 65536))
            if not chunk:
                raise FormatError("region path ended early")
            chunks.append(chunk)
            remaining -= len(chunk)
        if os.read(fd, 1):
            raise FormatError("region path grew while reading")
        after = os.fstat(fd)
        current = os.lstat(path)
        identity = (
            "st_dev",
            "st_ino",
            "st_mode",
            "st_size",
            "st_mtime_ns",
            "st_ctime_ns",
        )
        if any(getattr(before, name) != getattr(after, name) for name in identity):
            raise FormatError("region fd changed while reading")
        if any(getattr(after, name) != getattr(current, name) for name in identity):
            raise FormatError("region pathname changed while reading")
        return b"".join(chunks)
    except OSError as error:
        raise FormatError(f"region read failed: {error}") from error
    finally:
        os.close(fd)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate and decode a stock-KMI emergency-record raw dump."
    )
    parser.add_argument(
        "region", type=Path, nargs="?", help="raw character-device dump"
    )
    parser.add_argument(
        "--expected-provisioning-sha256",
        help="require every record to match this reviewed provisioning proof",
    )
    parser.add_argument(
        "--sysfs-directory",
        type=Path,
        help="hash a captured sink-1 sysfs directory instead of a raw region",
    )
    parser.add_argument("--major", type=int, help="reviewed character-device major")
    parser.add_argument("--minor", type=int, help="reviewed character-device minor")
    parser.add_argument(
        "--expected-nonce",
        help="require one exact sink-1 transaction for this canonical nonce",
    )
    parser.add_argument(
        "--expected-event",
        choices=("failure", "credit-boundary"),
        help="required terminal event for --expected-nonce",
    )
    parser.add_argument(
        "--expected-failure-code",
        help="required failure code when --expected-event=failure",
    )
    parser.add_argument(
        "--expected-primary-failure-code",
        help="expected primary cause; defaults to --expected-failure-code",
    )
    parser.add_argument(
        "--require-zero-free-slots",
        action="store_true",
        help="require the sanitized driver-read representation",
    )
    arguments = parser.parse_args(argv)

    try:
        if arguments.sysfs_directory is not None:
            if (
                arguments.region is not None
                or arguments.major is None
                or arguments.minor is None
                or arguments.expected_nonce is not None
                or arguments.expected_event is not None
                or arguments.expected_failure_code is not None
                or arguments.expected_primary_failure_code is not None
                or arguments.require_zero_free_slots
            ):
                parser.error(
                    "--sysfs-directory requires --major/--minor, no region, "
                    "and no transaction match"
                )
            report = inspect_sysfs_directory(
                arguments.sysfs_directory, arguments.major, arguments.minor
            )
            if (
                arguments.expected_provisioning_sha256 is not None
                and report["provisioning_sha256"]
                != _canonical_sha256(
                    arguments.expected_provisioning_sha256,
                    "expected provisioning",
                )
            ):
                raise FormatError("sysfs provisioning identity mismatch")
        else:
            if arguments.region is None:
                parser.error("a region or --sysfs-directory is required")
            raw = read_region_path(arguments.region)
            report = inspect_region(
                raw,
                arguments.expected_provisioning_sha256,
                expected_nonce=arguments.expected_nonce,
                expected_event=arguments.expected_event,
                expected_failure_code=arguments.expected_failure_code,
                expected_primary_failure_code=(
                    arguments.expected_primary_failure_code
                ),
                require_zero_free_slots=arguments.require_zero_free_slots,
            )
    except (OSError, FormatError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2
    json.dump(report, sys.stdout, sort_keys=True, separators=(",", ":"))
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
