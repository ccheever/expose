#!/usr/bin/env python3
"""Host/static fixtures for the LLP 0143 single-use transaction."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location(
    "llp0143_initial_acquisition", ROOT / "initial_acquisition.py"
)
assert SPEC is not None and SPEC.loader is not None
transaction = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = transaction
SPEC.loader.exec_module(transaction)


def canonical_bytes(value: Any) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        + "\n"
    ).encode("utf-8")


def make_executable(path: Path) -> Path:
    path.write_bytes(b"#!/bin/sh\nexit 99\n")
    path.chmod(0o755)
    return path.resolve(strict=True)


def source_file_snapshot(root: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for path in sorted(root.rglob("*")):
        if path.is_file() and not path.is_symlink():
            result[path.relative_to(root).as_posix()] = hashlib.sha256(
                path.read_bytes()
            ).hexdigest()
    return result


class FakeExecutor:
    """No-process backend that models all local, SSH, SCP, and Cargo effects."""

    def __init__(
        self,
        configuration: transaction.Configuration,
        *,
        fail_label: str | None = None,
        malformed_remote_output: bool = False,
        overloaded: bool = False,
    ) -> None:
        self.configuration = configuration
        self.fail_label = fail_label
        self.malformed_remote_output = malformed_remote_output
        self.overloaded = overloaded
        self.commands: list[transaction.Command] = []
        self.remote_host_raw = b""
        self.remote_closure_raw = b""

    def execute(self, command: transaction.Command) -> bytes:
        self.commands.append(command)
        if command.label == self.fail_label:
            raise transaction.TransactionError(f"injected failure: {command.label}")
        if command.label == "Expose Git top":
            return f"{self.configuration.expose_root}\n".encode("utf-8")
        if command.label == "Exact Git top":
            return f"{self.configuration.exact_root}\n".encode("utf-8")
        if command.label == "Expose Git HEAD":
            return ("a" * 40 + "\n").encode("ascii")
        if command.label == "Expose Git tree":
            return ("b" * 40 + "\n").encode("ascii")
        if command.label == "Exact Git HEAD":
            return (transaction.EXACT_COMMIT + "\n").encode("ascii")
        if command.label == "Exact Git tree":
            return (transaction.EXACT_TREE + "\n").encode("ascii")
        if command.label.endswith(" Git status") or command.label.endswith(
            " Git index flags"
        ):
            return b""
        if command.label == "Exact Cargo.lock blob":
            return (transaction.EXACT_LOCK_BLOB + "\n").encode("ascii")
        if command.label == "Exact Taffy tree":
            return (transaction.TAFFY_TREE + "\n").encode("ascii")
        if command.label == "Exact Cargo.lock SHA-256":
            return (transaction.EXACT_LOCK_SHA256 + "\n").encode("ascii")
        if command.label == "deep source admission":
            return canonical_bytes(
                {
                    "exact": {
                        "cargo_lock_sha256": transaction.EXACT_LOCK_SHA256,
                        "commit": transaction.EXACT_COMMIT,
                        "taffy_tree": transaction.TAFFY_TREE,
                        "tree": transaction.EXACT_TREE,
                    },
                    "expose": {
                        "commit": "a" * 40,
                        "tree": "b" * 40,
                    },
                }
            )
        if command.label.startswith("admit Git blob "):
            relative = command.label.removeprefix("admit Git blob ")
            return (self.configuration.expose_root / relative).read_bytes()
        if command.label == "remote preflight":
            load = b"1000.00" if self.overloaded else b"1.00"
            return (
                b"REMOTE_MARKER_ABSENT\n"
                b"Filesystem 1024-blocks Used Available Capacity Mounted on\n"
                b"fixture 20000000 0 20000000 0% /var/cache\n"
                b"PROCESSORS 96\n"
                + b"LOADAVG "
                + load
                + b" 0.50 0.25 1/100 1\n"
                b"MEMAVAILABLE_KIB 100000000\n"
            )
        if command.label == "create remote transaction marker":
            return b""
        if command.label == "local native capture":
            return self._capture_local(command)
        if command.label == "local native verify":
            return b"native_toolchain_verify=PASS\n"
        if command.label == "transfer capture inputs":
            return b""
        if command.label == "verify remote transfer hashes":
            remote = self.configuration.remote_transaction_directory
            capture = (self.configuration.expose_root / transaction.CAPTURE_RELATIVE).read_bytes()
            spec = (self.configuration.expose_root / transaction.REMOTE_SPEC_RELATIVE).read_bytes()
            return (
                f"{hashlib.sha256(capture).hexdigest()}  {remote}/stage/capture_toolchain.py\n"
                f"{hashlib.sha256(spec).hexdigest()}  {remote}/stage/ubuntu-spec.v1.json\n"
            ).encode("ascii")
        if command.label == "remote native capture":
            output = self._capture_remote()
            if self.malformed_remote_output:
                output += b"unexpected=field\n"
            return output
        if command.label == "remote native verify":
            return b"native_toolchain_verify=PASS\n"
        if command.label == "pull remote host manifest":
            Path(command.argv[-1]).write_bytes(self.remote_host_raw)
            return b""
        if command.label == "pull remote closure manifest":
            Path(command.argv[-1]).write_bytes(self.remote_closure_raw)
            return b""
        if command.label == "dependency acquisition":
            return self._acquire(command)
        raise AssertionError(f"unexpected command: {command.label}: {command.argv}")

    def _spec_fields(self, path: Path) -> dict[str, Any]:
        return json.loads(path.read_bytes())

    def _closure(
        self, spec: dict[str, Any], entry_value: bytes
    ) -> tuple[dict[str, Any], bytes]:
        closure = {
            "allowed_cross_root_symlinks": [],
            "deployment_target": spec["deployment_target"],
            "entries": [
                {
                    "mode": 0o755,
                    "path": "bin/tool",
                    "root": "fixture",
                    "sha256": hashlib.sha256(entry_value).hexdigest(),
                    "size": len(entry_value),
                    "type": "regular",
                }
            ],
            "format": transaction.FORMAT_NATIVE_CLOSURE,
            "host_id": spec["host_id"],
            "roots": {"fixture": "/fixture"},
            "target_triple": spec["target_triple"],
        }
        return closure, canonical_bytes(closure)

    def _host(
        self,
        spec: dict[str, Any],
        capture_sha: str,
        spec_sha: str,
        closure_raw: bytes,
    ) -> tuple[dict[str, Any], bytes]:
        digest = hashlib.sha256(closure_raw).hexdigest()
        host = {
            "capture_program_sha256": capture_sha,
            "capture_spec_sha256": spec_sha,
            "closure": {
                "byte_size": len(closure_raw),
                "format": transaction.FORMAT_NATIVE_CLOSURE,
                "sha256": digest,
                "storage_pointer": f"cas://native-toolchain/sha256/{digest}",
            },
            "deployment_target": spec["deployment_target"],
            "format": transaction.FORMAT_NATIVE_HOST,
            "host_id": spec["host_id"],
            "native_link_inputs": [],
            "roots": {"fixture": "/fixture"},
            "target_triple": spec["target_triple"],
            "tools": [],
        }
        return host, canonical_bytes(host)

    def _capture_local(self, command: transaction.Command) -> bytes:
        arguments = list(command.argv)
        host_path = Path(arguments[arguments.index("--host-manifest") + 1])
        cas_root = Path(arguments[arguments.index("--cas-root") + 1])
        spec_path = Path(arguments[arguments.index("--spec") + 1])
        capture_path = Path(arguments[arguments.index("capture") - 1])
        spec = self._spec_fields(spec_path)
        _, closure_raw = self._closure(spec, b"local-tool")
        host, host_raw = self._host(
            spec,
            hashlib.sha256(capture_path.read_bytes()).hexdigest(),
            hashlib.sha256(spec_path.read_bytes()).hexdigest(),
            closure_raw,
        )
        digest = host["closure"]["sha256"]
        destination = cas_root / "native-toolchain" / "sha256" / digest
        destination.mkdir(parents=True)
        (destination / "manifest.v1.json").write_bytes(closure_raw)
        host_path.write_bytes(host_raw)
        return (
            f"native_toolchain_capture=PASS\n"
            f"host_id={host['host_id']}\n"
            f"closure_sha256={digest}\n"
        ).encode("ascii")

    def _capture_remote(self) -> bytes:
        capture = (self.configuration.expose_root / transaction.CAPTURE_RELATIVE).read_bytes()
        spec_raw = (
            self.configuration.expose_root / transaction.REMOTE_SPEC_RELATIVE
        ).read_bytes()
        spec = json.loads(spec_raw)
        _, self.remote_closure_raw = self._closure(spec, b"remote-tool")
        host, self.remote_host_raw = self._host(
            spec,
            hashlib.sha256(capture).hexdigest(),
            hashlib.sha256(spec_raw).hexdigest(),
            self.remote_closure_raw,
        )
        return (
            "native_toolchain_capture=PASS\n"
            f"host_id={host['host_id']}\n"
            f"closure_sha256={host['closure']['sha256']}\n"
        ).encode("ascii")

    def _acquire(self, command: transaction.Command) -> bytes:
        arguments = list(command.argv)
        output = Path(arguments[arguments.index("--output-dir") + 1])
        host_indexes = [
            index for index, argument in enumerate(arguments) if argument == "--host-manifest"
        ]
        host_paths = [Path(arguments[index + 1]) for index in host_indexes]
        native = output / "native-toolchains"
        native.mkdir()
        for host_path in host_paths:
            host = json.loads(host_path.read_bytes())
            (native / f"{host['host_id']}.v1.json").write_bytes(host_path.read_bytes())
        lock = b"version = 4\n"
        graph = canonical_bytes({"format": "fixture-graph"})
        input_lock = canonical_bytes(
            {"format": "fixture-input", "status": transaction.STATUS_AWAITING_OWNER}
        )
        (output / "Cargo.lock").write_bytes(lock)
        (output / "resolved-graph.v1.json").write_bytes(graph)
        (output / "input.lock").write_bytes(input_lock)
        return (
            f"status={transaction.STATUS_AWAITING_OWNER}\n"
            f"integration_lock_sha256={hashlib.sha256(lock).hexdigest()}\n"
            f"resolved_graph_sha256={hashlib.sha256(graph).hexdigest()}\n"
            f"cargo_closure=cas://cargo/sha256/{'c' * 64}\n"
        ).encode("ascii")


class InitialAcquisitionTests(unittest.TestCase):
    def test_checked_known_hosts_is_strict_ascii_and_valid(self) -> None:
        raw = (ROOT / "known_hosts.expo-build-1000").read_bytes()
        self.assertTrue(raw.isascii())
        transaction.validate_known_hosts(raw)

    def make_fixture(
        self, base: Path, suffix: str = "one"
    ) -> tuple[transaction.Configuration, FakeExecutor]:
        expose = (base / f"expose-{suffix}").resolve()
        exact = (base / f"exact-{suffix}").resolve()
        external = (base / f"external-{suffix}").resolve()
        expose.mkdir()
        exact.mkdir()
        (exact / "Cargo.lock").write_bytes(b"fixture Exact lock\n")
        external.mkdir()
        host = expose / "tools" / "exact-native-host"
        specs = host / "native-toolchain-specs"
        specs.mkdir(parents=True)
        files = {
            transaction.CAPTURE_RELATIVE: b"#!/usr/bin/python3\n# capture fixture\n",
            transaction.ACQUIRE_RELATIVE: b"#!/usr/bin/python3\n# acquire fixture\n",
            transaction.WRAPPER_RELATIVE: b"#!/usr/bin/python3\n# wrapper fixture\n",
            transaction.TEMPLATE_RELATIVE: b"[workspace]\nmembers=[]\n",
            transaction.ORCHESTRATOR_RELATIVE: b"#!/usr/bin/python3\n# orchestrator fixture\n",
            transaction.KNOWN_HOSTS_RELATIVE: (
                b"100.65.137.99 ssh-ed25519 "
                b"AAAAC3NzaC1lZDI1NTE5AAAAIMwEFKOwj3hEdfv3WqQ2eVbaxFfZ59pDtRDEzmzEwg03\n"
            ),
        }
        local_spec = {
            "allowed_cross_root_symlinks": [],
            "deployment_target": "macos-fixture",
            "format": "exact-native-toolchain-capture-spec-v1",
            "host_id": transaction.LOCAL_HOST_ID,
            "native_link_inputs": [],
            "roots": [],
            "target_triple": "aarch64-apple-darwin",
            "tools": [],
        }
        remote_spec = {
            **local_spec,
            "deployment_target": "ubuntu-fixture",
            "host_id": transaction.REMOTE_HOST_ID,
            "target_triple": "x86_64-unknown-linux-gnu",
        }
        files[transaction.LOCAL_SPEC_RELATIVE] = canonical_bytes(local_spec)
        files[transaction.REMOTE_SPEC_RELATIVE] = canonical_bytes(remote_spec)
        for relative, value in files.items():
            path = expose / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(value)
            if relative.endswith(".py"):
                path.chmod(0o755)

        output = host
        workspace = external / "workspace"
        cargo_cas = external / "cargo-cas"
        native_cas = external / "native-cas"
        receipts = external / "receipts"
        transactions = external / "transactions"
        for directory in (workspace, cargo_cas, native_cas, receipts, transactions):
            directory.mkdir()
        fake_tool = make_executable(external / "fake-tool")
        configuration = transaction.Configuration(
            expose_root=expose,
            exact_root=exact,
            output_directory=output,
            workspace_parent=workspace,
            cargo_cas_root=cargo_cas,
            native_cas_root=native_cas,
            receipt_path=receipts / "initial.json",
            local_transaction_directory=transactions / "initial",
            remote_transaction_directory=f"/var/cache/expose-build/llp0143/{suffix}",
            python=fake_tool,
            git=fake_tool,
            cargo=fake_tool,
            rustc=fake_tool,
            ssh=fake_tool,
            scp=fake_tool,
            ssh_identity=fake_tool,
            minimum_remote_bytes=1,
        )
        return configuration, FakeExecutor(configuration)

    def read_receipt(self, configuration: transaction.Configuration) -> dict[str, Any]:
        return json.loads(configuration.receipt_path.read_bytes())

    def test_read_only_preflight_uses_strict_pinned_ssh_and_writes_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            configuration, executor = self.make_fixture(Path(directory))
            admitted = transaction.preflight(configuration, executor)
            self.assertGreater(admitted.remote_available_bytes, 1)
            self.assertFalse(configuration.receipt_path.exists())
            self.assertFalse(configuration.local_transaction_directory.exists())
            labels = [command.label for command in executor.commands]
            self.assertEqual(labels.count("remote preflight"), 1)
            self.assertTrue(all("capture" not in label or "blob" in label for label in labels))
            remote = next(
                command
                for command in executor.commands
                if command.label == "remote preflight"
            )
            joined = "\0".join(remote.argv)
            self.assertIn("StrictHostKeyChecking=yes", joined)
            self.assertIn("GlobalKnownHostsFile=/dev/null", joined)
            self.assertIn(str(configuration.expose_root / transaction.KNOWN_HOSTS_RELATIVE), joined)
            self.assertIn(transaction.REMOTE_ENDPOINT, remote.argv)
            self.assertIn("IdentitiesOnly=yes", joined)

    def test_preflight_checks_effective_interpreter_environment_before_git(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            configuration, executor = self.make_fixture(Path(directory))
            transaction.preflight(configuration, executor)
            command = next(
                item
                for item in executor.commands
                if item.label == "deep source admission"
            )
            helper = command.argv[3]
            environment_check = helper.index(
                "module.reject_injection_environment(os.environ)"
            )
            repository_admission = helper.index(
                'module.GitRepository(git, expose, "Expose")'
            )
            self.assertLess(environment_check, repository_admission)
            self.assertEqual(
                dict(command.environment),
                transaction.closed_environment("/usr/bin:/bin"),
            )
            self.assertFalse(configuration.receipt_path.exists())
            self.assertFalse(configuration.local_transaction_directory.exists())

    def test_nonzero_command_preserves_both_diagnostic_channels(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            program = root / "fail"
            program.write_bytes(
                b"#!/bin/sh\n"
                b"printf 'acquisition-status-on-stdout\\n'\n"
                b"printf 'launcher-detail-on-stderr\\n' >&2\n"
                b"exit 2\n"
            )
            program.chmod(0o755)
            command = transaction.Command(
                argv=(str(program),),
                cwd=root,
                environment={"PATH": "/usr/bin:/bin"},
                label="diagnostic fixture",
                timeout_seconds=30,
                maximum_stdout=4096,
            )
            with self.assertRaises(transaction.TransactionError) as raised:
                transaction.SubprocessExecutor().execute(command)
            message = str(raised.exception)
            self.assertIn("command failed (2)", message)
            self.assertIn("acquisition-status-on-stdout", message)
            self.assertIn("launcher-detail-on-stderr", message)

    def test_overloaded_remote_does_not_consume_receipt(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            configuration, _ = self.make_fixture(Path(directory))
            executor = FakeExecutor(configuration, overloaded=True)
            with self.assertRaisesRegex(transaction.TransactionError, "overloaded"):
                transaction.run_transaction(configuration, executor)
            self.assertFalse(configuration.receipt_path.exists())

    def test_positive_run_stops_at_owner_gate_and_binds_every_output(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            configuration, executor = self.make_fixture(Path(directory))
            before = source_file_snapshot(configuration.expose_root)
            result = transaction.run_transaction(
                configuration, executor, clock=lambda: "2026-07-25T20:00:00Z"
            )
            self.assertEqual(result["status"], transaction.STATUS_AWAITING_OWNER)
            receipt = self.read_receipt(configuration)
            self.assertEqual(receipt["status"], transaction.STATUS_AWAITING_OWNER)
            self.assertEqual(
                [item["status"] for item in receipt["history"]],
                [transaction.STATUS_STARTED, transaction.STATUS_AWAITING_OWNER],
            )
            self.assertIsNone(receipt["failure"])
            self.assertEqual(len(receipt["evidence"]["generated_artifacts"]), 5)
            self.assertIn("local_native_capture", receipt["evidence"])
            self.assertIn("remote_native_capture", receipt["evidence"])
            self.assertEqual(
                [command.label for command in executor.commands].count(
                    "dependency acquisition"
                ),
                1,
            )
            python_commands = [
                command
                for command in executor.commands
                if command.label
                in {
                    "Exact Cargo.lock SHA-256",
                    "deep source admission",
                    "local native capture",
                    "local native verify",
                    "dependency acquisition",
                }
            ]
            self.assertTrue(python_commands)
            self.assertTrue(
                all(command.argv[1] == "-B" for command in python_commands)
            )
            lock_hash_command = next(
                command
                for command in executor.commands
                if command.label == "Exact Cargo.lock SHA-256"
            )
            self.assertEqual(lock_hash_command.argv[2], "-c")
            self.assertIn("digest.update", lock_hash_command.argv[3])
            self.assertNotIn("file_digest", lock_hash_command.argv[3])
            acquisition_command = next(
                command
                for command in executor.commands
                if command.label == "dependency acquisition"
            )
            self.assertEqual(
                dict(acquisition_command.environment),
                transaction.closed_environment("/usr/bin:/bin"),
            )
            transfer = next(
                command
                for command in executor.commands
                if command.label == "transfer capture inputs"
            )
            transferred = "\0".join(transfer.argv)
            self.assertIn("capture_toolchain.py", transferred)
            self.assertIn("ubuntu-spec.v1.json", transferred)
            self.assertNotIn(str(configuration.exact_root), transferred)
            self.assertEqual(stat.S_IMODE(configuration.receipt_path.stat().st_mode), 0o600)
            after = source_file_snapshot(configuration.expose_root)
            added = set(after) - set(before)
            self.assertEqual(
                added,
                {
                    "tools/exact-native-host/Cargo.lock",
                    "tools/exact-native-host/input.lock",
                    "tools/exact-native-host/resolved-graph.v1.json",
                    (
                        "tools/exact-native-host/native-toolchains/"
                        f"{transaction.LOCAL_HOST_ID}.v1.json"
                    ),
                    (
                        "tools/exact-native-host/native-toolchains/"
                        f"{transaction.REMOTE_HOST_ID}.v1.json"
                    ),
                },
            )
            self.assertFalse(
                any("__pycache__" in relative or relative.endswith(".pyc") for relative in after)
            )
            for relative in before:
                self.assertEqual(before[relative], after[relative])

    def test_existing_local_marker_refuses_before_any_command(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            configuration, executor = self.make_fixture(Path(directory))
            configuration.receipt_path.write_bytes(b"already consumed\n")
            with self.assertRaisesRegex(transaction.TransactionError, "already exists"):
                transaction.run_transaction(configuration, executor)
            self.assertEqual(executor.commands, [])

    def test_dirty_source_and_existing_output_do_not_consume_receipt(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            dirty_configuration, _ = self.make_fixture(base, "dirty")
            dirty = FakeExecutor(dirty_configuration, fail_label="Exact Git status")
            with self.assertRaisesRegex(transaction.TransactionError, "injected failure"):
                transaction.run_transaction(dirty_configuration, dirty)
            self.assertFalse(dirty_configuration.receipt_path.exists())
            self.assertNotIn(
                "remote preflight", [command.label for command in dirty.commands]
            )

            output_configuration, output_executor = self.make_fixture(base, "output")
            (output_configuration.output_directory / "Cargo.lock").write_bytes(b"stale\n")
            with self.assertRaisesRegex(transaction.TransactionError, "output already exists"):
                transaction.run_transaction(output_configuration, output_executor)
            self.assertFalse(output_configuration.receipt_path.exists())
            self.assertEqual(output_executor.commands, [])

    def test_remote_marker_race_is_terminal_and_not_retryable(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            configuration, _ = self.make_fixture(Path(directory))
            first = FakeExecutor(
                configuration, fail_label="create remote transaction marker"
            )
            with self.assertRaises(transaction.TransactionError):
                transaction.run_transaction(configuration, first)
            receipt = self.read_receipt(configuration)
            self.assertEqual(receipt["status"], transaction.STATUS_FAILED)
            self.assertEqual(receipt["failure"]["phase"], "create-remote-marker")
            calls_before = len(first.commands)
            with self.assertRaisesRegex(transaction.TransactionError, "already exists"):
                transaction.run_transaction(configuration, first)
            self.assertEqual(len(first.commands), calls_before)

    def test_capture_transfer_and_acquire_failures_leave_failed_receipt(self) -> None:
        labels = (
            "local native capture",
            "transfer capture inputs",
            "dependency acquisition",
        )
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            for index, label in enumerate(labels):
                configuration, _ = self.make_fixture(base, f"failure-{index}")
                executor = FakeExecutor(configuration, fail_label=label)
                with self.subTest(label=label):
                    with self.assertRaises(transaction.TransactionError):
                        transaction.run_transaction(configuration, executor)
                    receipt = self.read_receipt(configuration)
                    self.assertEqual(receipt["status"], transaction.STATUS_FAILED)
                    self.assertIn("injected failure", receipt["failure"]["message"])
                    self.assertTrue(configuration.receipt_path.exists())

    def test_malformed_remote_output_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            configuration, _ = self.make_fixture(Path(directory))
            executor = FakeExecutor(configuration, malformed_remote_output=True)
            with self.assertRaisesRegex(transaction.TransactionError, "output key"):
                transaction.run_transaction(configuration, executor)
            receipt = self.read_receipt(configuration)
            self.assertEqual(receipt["status"], transaction.STATUS_FAILED)
            self.assertEqual(receipt["failure"]["phase"], "remote-native-capture")
            self.assertNotIn(
                "dependency acquisition",
                [command.label for command in executor.commands],
            )

    def test_retry_after_mid_transaction_failure_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            configuration, _ = self.make_fixture(Path(directory))
            failing = FakeExecutor(configuration, fail_label="local native verify")
            with self.assertRaises(transaction.TransactionError):
                transaction.run_transaction(configuration, failing)
            self.assertEqual(
                self.read_receipt(configuration)["status"], transaction.STATUS_FAILED
            )
            fresh_executor = FakeExecutor(configuration)
            with self.assertRaisesRegex(transaction.TransactionError, "already exists"):
                transaction.run_transaction(configuration, fresh_executor)
            self.assertEqual(fresh_executor.commands, [])

    def test_unsafe_remote_path_is_rejected_without_commands(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            configuration, executor = self.make_fixture(Path(directory))
            configuration = transaction.dataclasses.replace(
                configuration,
                remote_transaction_directory="/var/cache/expose-build/llp0143/a;touch-pwn",
            )
            with self.assertRaisesRegex(transaction.TransactionError, "unsafe"):
                transaction.run_transaction(configuration, executor)
            self.assertEqual(executor.commands, [])


if __name__ == "__main__":
    unittest.main()
