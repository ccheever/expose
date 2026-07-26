#!/usr/bin/env python3
"""Offline fixtures for the LLP 0143 credited-run admission stop."""

from __future__ import annotations

import contextlib
import copy
import importlib.util
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock


ROOT = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location(
    "llp0143_credited_runner", ROOT / "credited_runner.py"
)
assert SPEC is not None and SPEC.loader is not None
runner = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(runner)


def host_manifest(host_id: str, launcher_sha256: str = "a" * 64) -> dict:
    return {
        "host_id": host_id,
        "tools": [
            {
                "declared_entry": "toolchain:bin/credit-launcher",
                "name": runner.LAUNCHER_ROLE,
                "sha256": launcher_sha256,
            }
        ],
    }


def admitted_binding(host_ids: list[str], launcher_sha256: str = "a" * 64) -> dict:
    return {
        "format": runner.FORMAT_ADMISSION,
        "hosts": [
            {
                "enforcement": list(runner.REQUIRED_ENFORCEMENT),
                "evidence_formats": ["exec-set.v1.json", "read-set.v1.json"],
                "host_id": host_id,
                "launcher": {
                    "declared_entry": "toolchain:bin/credit-launcher",
                    "role": runner.LAUNCHER_ROLE,
                    "sha256": launcher_sha256,
                },
                "loss_detection": "fail-closed-zero-drop-counter",
                "observation": list(runner.REQUIRED_OBSERVATION),
            }
            for host_id in sorted(host_ids)
        ],
    }


class CreditedAdmissionTests(unittest.TestCase):
    def test_current_approved_inputs_reach_only_named_no_launcher_blocker(self) -> None:
        input_lock = json.loads((ROOT / "input.lock").read_text(encoding="utf-8"))
        manifests = {}
        for path in sorted((ROOT / "native-toolchains").glob("*.v1.json")):
            manifest = json.loads(path.read_text(encoding="utf-8"))
            manifests[manifest["host_id"]] = manifest
        with self.assertRaises(runner.GateError) as raised:
            runner.validate_credited_admission_binding(
                input_lock,
                manifests,
                {
                    host_id: [
                        {
                            "entry": "headers:linux/landlock.h",
                            "executable": False,
                            "mode": 0o644,
                            "type": "regular",
                        }
                    ]
                    for host_id in manifests
                },
            )
        self.assertEqual(raised.exception.code, "SANDBOX_CAPABILITY_UNAPPROVED")
        self.assertEqual(raised.exception.phase, "credited-admission-binding")
        self.assertEqual(
            [item["approved_launcher_count"] for item in raised.exception.observed["hosts"]],
            [0, 0],
        )
        self.assertIsNone(raised.exception.observed["read_set"])
        self.assertIsNone(raised.exception.observed["exec_set"])

    def test_complete_owner_bound_launcher_schema_fixture_is_positive(self) -> None:
        host_ids = ["host-a", "host-b"]
        manifests = {host_id: host_manifest(host_id) for host_id in host_ids}
        input_lock = {"credited_admission": admitted_binding(host_ids)}
        self.assertEqual(
            runner.validate_credited_admission_binding(input_lock, manifests, {}),
            input_lock["credited_admission"],
        )

    def test_every_enforcement_capability_is_mandatory(self) -> None:
        host_id = "host-a"
        manifests = {host_id: host_manifest(host_id)}
        for missing in runner.REQUIRED_ENFORCEMENT:
            with self.subTest(missing=missing):
                binding = admitted_binding([host_id])
                binding["hosts"][0]["enforcement"].remove(missing)
                with self.assertRaises(runner.GateError) as raised:
                    runner.validate_credited_admission_binding(
                        {"credited_admission": binding}, manifests, {}
                    )
                self.assertEqual(
                    raised.exception.code,
                    "CREDITED_ADMISSION_ENFORCEMENT_INCOMPLETE",
                )

    def test_every_observation_capability_is_mandatory(self) -> None:
        host_id = "host-a"
        manifests = {host_id: host_manifest(host_id)}
        for missing in runner.REQUIRED_OBSERVATION:
            with self.subTest(missing=missing):
                binding = admitted_binding([host_id])
                binding["hosts"][0]["observation"].remove(missing)
                with self.assertRaises(runner.GateError) as raised:
                    runner.validate_credited_admission_binding(
                        {"credited_admission": binding}, manifests, {}
                    )
                self.assertEqual(
                    raised.exception.code,
                    "CREDITED_ADMISSION_OBSERVATION_INCOMPLETE",
                )

    def test_deny_only_trace_only_and_lossy_launchers_fail_closed(self) -> None:
        host_id = "host-a"
        manifests = {host_id: host_manifest(host_id)}
        mutations = (
            (
                "enforcement",
                [],
                "CREDITED_ADMISSION_ENFORCEMENT_INCOMPLETE",
            ),
            (
                "observation",
                [],
                "CREDITED_ADMISSION_OBSERVATION_INCOMPLETE",
            ),
            (
                "evidence_formats",
                ["read-set.v1.json"],
                "CREDITED_ADMISSION_EVIDENCE_FORMATS_INCOMPLETE",
            ),
            (
                "loss_detection",
                "best-effort",
                "CREDITED_ADMISSION_LOSS_DETECTION_INCOMPLETE",
            ),
        )
        for field, value, expected_code in mutations:
            with self.subTest(field=field):
                binding = admitted_binding([host_id])
                binding["hosts"][0][field] = value
                with self.assertRaises(runner.GateError) as raised:
                    runner.validate_credited_admission_binding(
                        {"credited_admission": binding}, manifests, {}
                    )
                self.assertEqual(raised.exception.code, expected_code)

    def test_unapproved_or_hash_mismatched_launcher_fails_closed(self) -> None:
        host_id = "host-a"
        binding = admitted_binding([host_id])
        cases = (
            {"host_id": host_id, "tools": []},
            host_manifest(host_id, launcher_sha256="b" * 64),
        )
        for manifest in cases:
            with self.subTest(manifest=manifest):
                with self.assertRaises(runner.GateError) as raised:
                    runner.validate_credited_admission_binding(
                        {"credited_admission": binding},
                        {host_id: manifest},
                        {},
                    )
                self.assertEqual(
                    raised.exception.code, "CREDITED_ADMISSION_LAUNCHER_UNBOUND"
                )

    def test_ambient_path_or_nonexecutable_name_match_never_admits(self) -> None:
        input_lock = {}
        manifests = {"host-a": {"host_id": "host-a", "tools": []}}
        matches = {
            "host-a": [
                {
                    "entry": "sdk:usr/share/man/man1/sandbox-exec.1",
                    "executable": False,
                    "mode": 0o644,
                    "type": "regular",
                }
            ]
        }
        with mock.patch.dict(
            os.environ, {"PATH": "/ambient/with/sandbox-exec:/ambient/strace"}
        ):
            with self.assertRaises(runner.GateError) as raised:
                runner.validate_credited_admission_binding(
                    input_lock, manifests, matches
                )
        self.assertEqual(raised.exception.code, "SANDBOX_CAPABILITY_UNAPPROVED")
        self.assertEqual(
            raised.exception.observed["hosts"][0]["launcher_like_closure_entries"],
            matches["host-a"],
        )

    def test_launcher_like_closure_entries_use_native_root_and_path_fields(self) -> None:
        self.assertEqual(
            runner.launcher_like_entries(
                {
                    "entries": [
                        {
                            "mode": 0o644,
                            "path": "linux/landlock.h",
                            "root": "sysroot_include",
                            "type": "regular",
                        },
                        {
                            "mode": 0o755,
                            "path": "bin/strace",
                            "root": "ambient_tools",
                            "type": "regular",
                        },
                    ]
                }
            ),
            [
                {
                    "entry": "sysroot_include:linux/landlock.h",
                    "executable": False,
                    "mode": 0o644,
                    "type": "regular",
                },
                {
                    "entry": "ambient_tools:bin/strace",
                    "executable": True,
                    "mode": 0o755,
                    "type": "regular",
                },
            ],
        )

    def test_unknown_schema_field_fails_closed(self) -> None:
        host_id = "host-a"
        binding = admitted_binding([host_id])
        binding["hosts"][0]["ambient_escape_hatch"] = True
        with self.assertRaises(runner.GateError) as raised:
            runner.validate_credited_admission_binding(
                {"credited_admission": binding},
                {host_id: host_manifest(host_id)},
                {},
            )
        self.assertEqual(
            raised.exception.code, "CREDITED_ADMISSION_SCHEMA_INVALID"
        )

    def test_blocker_fingerprint_excludes_timestamps(self) -> None:
        first = runner.GateError(
            "SANDBOX_CAPABILITY_UNAPPROVED",
            "credited-admission-binding",
            {"capability": "complete"},
            {"binding": None},
        )
        second = runner.GateError(
            "SANDBOX_CAPABILITY_UNAPPROVED",
            "credited-admission-binding",
            {"capability": "complete"},
            {"binding": None},
        )
        self.assertEqual(
            runner.blocker_fingerprint(first), runner.blocker_fingerprint(second)
        )


class InputAndAuthorityTests(unittest.TestCase):
    def test_injection_diagnostic_names_only_the_acquisition_rejections(self) -> None:
        with self.assertRaises(runner.GateError) as raised:
            runner.reject_injection_environment(
                {"CCACHE_DIR": "/allowed-unrelated", "RUSTFLAGS": "-C surprise"}
            )
        self.assertEqual(raised.exception.code, "AMBIENT_BUILD_INJECTION")
        self.assertEqual(raised.exception.observed["rejected_names"], ["RUSTFLAGS"])

    def test_size_and_hash_mutations_fail_before_capability_admission(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input"
            path.write_bytes(b"approved")
            expected_sha = runner.sha256_bytes(b"approved")
            self.assertEqual(
                runner.verify_identity(path, 8, expected_sha, "fixture"), b"approved"
            )
            for value, size, digest in (
                (b"approved!", 8, expected_sha),
                (b"changed!", 8, expected_sha),
                (b"approved", 8, "0" * 64),
            ):
                with self.subTest(value=value, size=size, digest=digest):
                    path.write_bytes(value)
                    with self.assertRaises(runner.GateError) as raised:
                        runner.verify_identity(path, size, digest, "fixture")
                    self.assertEqual(
                        raised.exception.code,
                        "APPROVED_INPUT_IDENTITY_MISMATCH",
                    )

    def test_injecting_launcher_binding_changes_approved_input_lock_identity(self) -> None:
        raw = (ROOT / "input.lock").read_bytes()
        value = json.loads(raw)
        value["credited_admission"] = admitted_binding(
            ["expo-build-1000-x86_64-unknown-linux-gnu"]
        )
        mutated = runner.canonical_bytes(value)
        self.assertNotEqual(runner.sha256_bytes(mutated), runner.INPUT_LOCK_SHA256)
        self.assertNotEqual(len(mutated), runner.INPUT_LOCK_SIZE)

    def test_integration_manifest_uses_canonical_template_identity_basis(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            expose_root = Path(directory).resolve()
            template = (
                expose_root
                / "tools"
                / "exact-native-host"
                / "Cargo.integration.toml.in"
            )
            template.parent.mkdir(parents=True)
            template.write_bytes(b"[package]\nname = \"fixture\"\n")
            blob = runner.acquire.git_blob_sha1(template.read_bytes())
            repository = SimpleNamespace(
                root=expose_root,
                blob_id=lambda relative: blob,
            )
            input_lock = {
                "dependency_manifests": [
                    {
                        "id": "fixture@0.1.0::path:<INTEGRATION>",
                        "manifest": {
                            "git_blob_sha1": blob,
                            "identity_basis": "canonical-template",
                            "sha256": runner.sha256_bytes(template.read_bytes()),
                        },
                        "manifest_path": "<INTEGRATION>/Cargo.toml",
                    }
                ]
            }
            phases: list[dict] = []
            runner.verify_dependency_manifests(
                input_lock, repository, SimpleNamespace(), phases
            )
            self.assertEqual(
                phases,
                [
                    {
                        "phase": "dependency-manifest-verification",
                        "status": "PASS",
                        "count": 1,
                    }
                ],
            )

    def approval_record(self) -> bytes:
        return (
            "# record\n"
            "**Status:** `APPROVED`\n"
            f"**Approved at:** `{runner.APPROVED_AT}`\n"
            f"blob {runner.APPROVAL_BLOB}\n"
            f"sha {runner.APPROVAL_SHA256}\n\n"
            f"{runner.APPROVAL_QUOTE}\n"
        ).encode("utf-8")

    def fake_repository(self, root: Path) -> SimpleNamespace:
        record = root / runner.ACCEPTANCE_RECORD
        record.parent.mkdir(parents=True)
        record.write_bytes(self.approval_record())
        return SimpleNamespace(
            root=root,
            command=lambda *arguments, **keywords: b"",
            blob_id=lambda relative: runner.CURRENT_APPROVAL_RECORD_BLOB,
        )

    def test_wrong_approval_status_timestamp_or_text_fails(self) -> None:
        mutations = (
            (b"`APPROVED`", b"`PENDING`"),
            (runner.APPROVED_AT.encode(), b"2026-07-26T00:00:00Z"),
            (b"authorize the offline", b"do not authorize the offline"),
        )
        for old, new in mutations:
            with self.subTest(old=old):
                with tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    repository = self.fake_repository(root)
                    path = root / runner.ACCEPTANCE_RECORD
                    path.write_bytes(path.read_bytes().replace(old, new))
                    with (
                        mock.patch.object(
                            runner,
                            "verify_git_blob",
                            side_effect=(
                                b"**Status:** Draft\n",
                                (
                                    b"**Status:** `AWAITING_OWNER_APPROVAL`\n"
                                    b"## Owner approval\n**Pending.**\n"
                                ),
                            ),
                        ),
                        mock.patch.object(
                            runner,
                            "verify_identity",
                            side_effect=lambda path, *arguments, **keywords: path.read_bytes(),
                        ),
                        self.assertRaises(runner.GateError) as raised,
                    ):
                        runner.verify_authority(repository, [])
                    self.assertEqual(
                        raised.exception.code, "OWNER_APPROVAL_RECORD_MISMATCH"
                    )


class EvidenceDurabilityTests(unittest.TestCase):
    def test_evidence_root_and_started_record_are_exclusive_and_canonical(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            evidence = root / "evidence"
            opened = runner.create_evidence_root(
                evidence, {"format": runner.FORMAT_STARTED, "status": "STARTED"}
            )
            raw = (evidence / "started.v1.json").read_bytes()
            self.assertEqual(
                raw,
                runner.canonical_bytes(
                    {"format": runner.FORMAT_STARTED, "status": "STARTED"}
                ),
            )
            opened.close()
            with self.assertRaises(runner.GateError) as raised:
                runner.create_evidence_root(evidence, {"status": "STARTED"})
            self.assertEqual(raised.exception.code, "EVIDENCE_ROOT_REUSED")

    def test_symlink_evidence_root_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            target = root / "target"
            target.mkdir()
            evidence = root / "evidence"
            evidence.symlink_to(target, target_is_directory=True)
            with self.assertRaises(runner.GateError) as raised:
                runner.create_evidence_root(evidence, {"status": "STARTED"})
            self.assertEqual(raised.exception.code, "EVIDENCE_ROOT_REUSED")

    def test_started_fsync_failure_cannot_produce_terminal_outcome(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            evidence = Path(directory).resolve() / "evidence"
            with (
                mock.patch.object(os, "fsync", side_effect=OSError("fixture fsync")),
                self.assertRaises(runner.GateError) as raised,
            ):
                runner.create_evidence_root(evidence, {"status": "STARTED"})
            self.assertEqual(raised.exception.code, "EVIDENCE_START_WRITE_FAILED")
            self.assertFalse((evidence / "receipt.v1.json").exists())

    def test_terminal_directory_fsync_failure_removes_outcome_receipt(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            evidence = Path(directory).resolve()
            receipt = evidence / "receipt.v1.json"
            real_fsync_directory_fd = runner.fsync_directory_fd
            calls = 0

            def fail_first_directory_sync(descriptor: int) -> None:
                nonlocal calls
                calls += 1
                if calls == 1:
                    raise OSError("fixture directory fsync")
                real_fsync_directory_fd(descriptor)

            with (
                mock.patch.object(
                    runner,
                    "fsync_directory_fd",
                    side_effect=fail_first_directory_sync,
                ),
                self.assertRaises(OSError),
            ):
                runner.write_exclusive_json(receipt, {"status": "OUTCOME_2_BLOCKER"})
            self.assertFalse(receipt.exists())

    def test_exclusive_write_failure_does_not_delete_preexisting_record(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            receipt = Path(directory).resolve() / "receipt.v1.json"
            receipt.write_bytes(b"preexisting")
            with self.assertRaises(FileExistsError):
                runner.write_exclusive_json(receipt, {"status": "replacement"})
            self.assertEqual(receipt.read_bytes(), b"preexisting")

    def test_retained_directory_descriptor_rejects_parent_entry_swap(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            path = root / "evidence"
            opened = runner.create_evidence_root(path, {"status": "STARTED"})
            moved = root / "moved"
            path.rename(moved)
            path.mkdir()
            try:
                with self.assertRaises(runner.GateError) as raised:
                    opened.write("receipt.v1.json", {"outcome": 2})
                self.assertEqual(raised.exception.code, "EVIDENCE_ROOT_CHANGED")
                self.assertFalse((path / "receipt.v1.json").exists())
                self.assertFalse((moved / "receipt.v1.json").exists())
            finally:
                opened.close()

    def test_evidence_root_must_not_overlap_any_admitted_input_root(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            protected = root / "protected"
            protected.mkdir()
            for candidate in (
                protected,
                protected / "child",
                root,
            ):
                with self.subTest(candidate=candidate):
                    with self.assertRaises(runner.GateError) as raised:
                        runner.reject_evidence_overlap(
                            candidate, {"approved": protected}
                        )
                    self.assertEqual(
                        raised.exception.code,
                        "EVIDENCE_ROOT_OVERLAPS_APPROVED_INPUT",
                    )

    def test_terminal_receipt_scopes_activity_to_unobserved_control_flow(
        self,
    ) -> None:
        error = runner.GateError(
            "SANDBOX_CAPABILITY_UNAPPROVED",
            "credited-admission-binding",
            {"approved": True},
            {"approved": False},
        )
        receipt = runner.terminal_result(error, [], "2026-07-26T00:00:00Z")
        self.assertEqual(receipt["outcome"], 2)
        self.assertEqual(receipt["evidence_class"], runner.EVIDENCE_CLASS)
        self.assertNotEqual(receipt["evidence_class"], "PinnedRealProducerHostCredit")
        self.assertEqual(
            receipt["actions"],
            {
                "activity_claim_scope": "fixed-runner-control-flow-noncredit",
                "build_phase_reached": False,
                "cargo_invocations": None,
                "complete_process_observation": False,
                "device_activity": "not_observed",
                "integration_executions": None,
                "link_invocations": None,
                "network_activity": "not_observed",
                "process_counts_claimed": False,
                "rustc_invocations": None,
                "ssh_invocations": None,
                "worker_executions": None,
            },
        )

    def test_runner_source_must_be_the_admitted_expose_checkout(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            options = SimpleNamespace(
                expose_root=root,
                exact_root=root,
                cargo_cas_root=root,
                native_cas_root=root,
                git=Path("/usr/bin/git"),
            )
            with (
                mock.patch.object(
                    runner.sys, "flags", SimpleNamespace(isolated=1)
                ),
                self.assertRaises(runner.GateError) as raised,
            ):
                runner.admit_invocation(options)
            self.assertEqual(raised.exception.code, "RUNNER_SOURCE_ROOT_MISMATCH")

    def test_run_with_known_blocker_never_calls_later_build_phase(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            evidence = Path(directory).resolve() / "evidence"
            options = SimpleNamespace(evidence_dir=evidence)
            blocker = runner.GateError(
                "SANDBOX_CAPABILITY_UNAPPROVED",
                "credited-admission-binding",
                {"approved": True},
                {"approved": False},
            )
            with (
                mock.patch.object(runner, "admit_invocation", return_value={}),
                mock.patch.object(runner, "verify_preflight", side_effect=blocker),
                mock.patch.object(runner, "print_result"),
            ):
                status = runner.execute_run(options)
            self.assertEqual(status, 78)
            receipt = json.loads((evidence / "receipt.v1.json").read_text())
            self.assertIsNone(receipt["actions"]["cargo_invocations"])
            self.assertIsNone(receipt["actions"]["rustc_invocations"])
            self.assertIsNone(receipt["actions"]["integration_executions"])
            self.assertFalse(receipt["actions"]["process_counts_claimed"])

    def test_unexpected_failure_and_receipt_write_failure_claim_no_outcome(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            evidence = Path(directory).resolve() / "evidence"
            options = SimpleNamespace(evidence_dir=evidence)
            real_write = runner.write_exclusive_json_at

            def fail_terminal_write(
                directory_fd: int, name: str, value: object
            ) -> None:
                if name == "receipt.v1.json":
                    raise OSError("fixture terminal write failure")
                real_write(directory_fd, name, value)

            with (
                mock.patch.object(runner, "admit_invocation", return_value={}),
                mock.patch.object(
                    runner,
                    "verify_preflight",
                    side_effect=RuntimeError("fixture unexpected failure"),
                ),
                mock.patch.object(
                    runner,
                    "write_exclusive_json_at",
                    side_effect=fail_terminal_write,
                ),
                mock.patch.object(runner, "print_result") as printed,
            ):
                status = runner.execute_run(options)
            self.assertEqual(status, 2)
            self.assertFalse((evidence / "receipt.v1.json").exists())
            output = printed.call_args.args[0]
            self.assertEqual(
                output["status"],
                "EVIDENCE_TERMINAL_WRITE_FAILED_NO_OUTCOME_CLAIM",
            )
            self.assertNotIn("outcome", output)


if __name__ == "__main__":
    unittest.main()
