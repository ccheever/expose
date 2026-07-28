#!/usr/bin/env python3
"""Local/static adversarial tests for the selection-recovery profile.

These tests do not open sockets, invoke SSH, touch the fleet, execute a remote
bootstrap, mutate package state, or access a device.
"""

from __future__ import annotations

import ast
import base64
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import types
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parent
TRANSACTION = "20260728T120000Z-0123456789abcdef"
COMMIT = "a" * 40


def load_module(name: str, filename: str) -> types.ModuleType:
    specification = importlib.util.spec_from_file_location(name, ROOT / filename)
    if specification is None or specification.loader is None:
        raise AssertionError(f"cannot load {filename}")
    module = importlib.util.module_from_spec(specification)
    sys.modules[name] = module
    specification.loader.exec_module(module)
    return module


executor = load_module("llp0151_selection_executor_test", "executor.py")
bootstrap = load_module("llp0151_selection_bootstrap_test", "remote_bootstrap.py")
launcher = load_module("llp0151_selection_launcher_test", "remote_launcher.py")
validator = load_module(
    "llp0151_selection_terminal_validator_test",
    "terminal_validator.py",
)
frozen = load_module(
    "llp0151_selection_frozen_controller_test",
    "llp0151-r4-selection-recovery.py",
)


def digest(path: Path) -> tuple[int, str]:
    raw = path.read_bytes()
    return len(raw), hashlib.sha256(raw).hexdigest()


def parsed(filename: str) -> ast.Module:
    return ast.parse((ROOT / filename).read_bytes(), filename=filename)


def call_keyword_constants(
    tree: ast.AST,
    function_name: str,
    keyword: str,
) -> list[str]:
    values: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        function = node.func
        name = function.id if isinstance(function, ast.Name) else None
        if name != function_name:
            continue
        for item in node.keywords:
            if (
                item.arg == keyword
                and isinstance(item.value, ast.Constant)
                and isinstance(item.value.value, str)
            ):
                values.append((node.lineno, item.value.value))
    return [value for _, value in sorted(values)]


def attribute_calls(tree: ast.AST) -> set[str]:
    output: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        function = node.func
        if isinstance(function, ast.Attribute):
            owner = function.value
            if isinstance(owner, ast.Name):
                output.add(f"{owner.id}.{function.attr}")
            else:
                output.add(function.attr)
        elif isinstance(function, ast.Name):
            output.add(function.id)
    return output


class FrozenInputTests(unittest.TestCase):
    def test_frozen_inputs_are_exact_source_copies(self) -> None:
        expected = {
            "llp0151-r4-selection-recovery.py": (
                223_478,
                "6963ec6d52fea023035aeb5233a110bd09cbff3ebaf62cd3a04211a208d79f1d",
            ),
            "llp0151-r4-selection-recovery-fixture.py": (
                181_121,
                "8adf37a67e3e68f606aabb2ebcae277ccb232ac63e3f25329dd0e67e7310e072",
            ),
        }
        source = Path("/Users/ccheever/expose-build")
        for name, identity in expected.items():
            with self.subTest(name=name):
                self.assertEqual(digest(ROOT / name), identity)
                self.assertEqual((ROOT / name).read_bytes(), (source / name).read_bytes())

    def test_every_python_file_parses_without_writing_bytecode(self) -> None:
        for path in sorted(ROOT.glob("*.py")):
            with self.subTest(path=path.name):
                ast.parse(path.read_bytes(), filename=str(path))

    def test_non_obvious_components_reference_llp_0151(self) -> None:
        for name in (
            "executor.py",
            "remote_bootstrap.py",
            "remote_launcher.py",
            "terminal_validator.py",
        ):
            with self.subTest(name=name):
                self.assertIn(b"@ref LLP 0151#", (ROOT / name).read_bytes())

    def test_constants_agree_on_frozen_inputs(self) -> None:
        for module in (executor, bootstrap, launcher, validator):
            with self.subTest(module=module.__name__):
                self.assertEqual(module.CONTROLLER_SIZE, 223_478)
                self.assertEqual(
                    module.CONTROLLER_SHA256,
                    "6963ec6d52fea023035aeb5233a110bd09cbff3ebaf62cd3a04211a208d79f1d",
                )
        for module in (executor, bootstrap, launcher):
            with self.subTest(module=module.__name__):
                self.assertEqual(module.FIXTURE_SIZE, 181_121)
                self.assertEqual(
                    module.FIXTURE_SHA256,
                    "8adf37a67e3e68f606aabb2ebcae277ccb232ac63e3f25329dd0e67e7310e072",
                )

    def test_profile_file_set_is_explicit(self) -> None:
        self.assertEqual(
            executor.PROFILE_NAMES,
            (
                "README.md",
                "executor.py",
                "remote_bootstrap.py",
                "llp0151-r4-selection-recovery.py",
                "llp0151-r4-selection-recovery-fixture.py",
                "remote_launcher.py",
                "terminal_validator.py",
                "test_profile.py",
            ),
        )
        self.assertEqual(
            executor.ARTIFACT_NAMES,
            bootstrap.ARTIFACT_NAMES,
        )
        self.assertEqual(
            executor.ARTIFACT_NAMES,
            launcher.ARTIFACT_NAMES,
        )


class BootstrapManifestTests(unittest.TestCase):
    def manifest(self) -> tuple[dict[str, object], bytes]:
        records = []
        for name in bootstrap.ARTIFACT_NAMES:
            raw = (ROOT / name).read_bytes()
            records.append(
                {
                    "name": name,
                    "sha256": hashlib.sha256(raw).hexdigest(),
                    "size": len(raw),
                }
            )
        value: dict[str, object] = {
            "artifacts": records,
            "format": "llp0151-r4-selection-recovery-artifacts-v1",
            "profile": bootstrap.PROFILE,
            "source_commit": COMMIT,
        }
        return value, bootstrap.canonical_bytes(value)

    def setUp(self) -> None:
        self.previous = getattr(bootstrap, "__bootstrap_raw__", None)
        bootstrap.__bootstrap_raw__ = (ROOT / "remote_bootstrap.py").read_bytes()

    def tearDown(self) -> None:
        if self.previous is None:
            delattr(bootstrap, "__bootstrap_raw__")
        else:
            bootstrap.__bootstrap_raw__ = self.previous

    def test_positive_exact_manifest(self) -> None:
        value, raw = self.manifest()
        self.assertEqual(
            bootstrap.validate_manifest(raw, source_commit=COMMIT),
            value,
        )

    def test_rejects_wrong_order_before_receipt(self) -> None:
        value, _ = self.manifest()
        artifacts = value["artifacts"]
        assert isinstance(artifacts, list)
        artifacts[0], artifacts[1] = artifacts[1], artifacts[0]
        with self.assertRaises(bootstrap.BootstrapError):
            bootstrap.validate_manifest(
                bootstrap.canonical_bytes(value),
                source_commit=COMMIT,
            )

    def test_rejects_frozen_controller_mismatch(self) -> None:
        value, _ = self.manifest()
        artifacts = value["artifacts"]
        assert isinstance(artifacts, list)
        controller = next(
            item
            for item in artifacts
            if isinstance(item, dict)
            and item["name"] == bootstrap.CONTROLLER_NAME
        )
        controller["sha256"] = "0" * 64
        with self.assertRaises(bootstrap.BootstrapError):
            bootstrap.validate_manifest(
                bootstrap.canonical_bytes(value),
                source_commit=COMMIT,
            )

    def test_rejects_executing_bootstrap_mismatch(self) -> None:
        _, raw = self.manifest()
        bootstrap.__bootstrap_raw__ += b"\n"
        with self.assertRaises(bootstrap.BootstrapError):
            bootstrap.validate_manifest(raw, source_commit=COMMIT)

    def test_rejects_noncanonical_and_invalid_base64(self) -> None:
        value, _ = self.manifest()
        noncanonical = json.dumps(value, indent=2).encode("utf-8")
        with self.assertRaises(bootstrap.BootstrapError):
            bootstrap.validate_manifest(noncanonical, source_commit=COMMIT)
        with self.assertRaises(bootstrap.BootstrapError):
            bootstrap.decode_manifest("!!!!", source_commit=COMMIT)


class BootstrapProcessCensusTests(unittest.TestCase):
    def census(
        self,
        executable: str,
        argv: tuple[bytes, ...],
        *,
        comm: bytes,
        identity_after: tuple[int, ...] = (1, 2, 0, 0),
    ) -> list[dict[str, object]]:
        identities = iter(((1, 2, 0, 0), identity_after))
        return bootstrap.bounded_process_census(
            [101],
            read_identity=lambda _pid: next(identities),
            read_executable=lambda _pid: executable,
            read_cmdline=lambda _pid: b"\0".join(argv) + b"\0",
            read_comm=lambda _pid: comm,
        )

    def test_interpreter_unattended_shutdown_is_forbidden(self) -> None:
        result = self.census(
            "/usr/bin/python3",
            (
                b"/usr/bin/python3",
                (
                    b"/usr/share/unattended-upgrades/"
                    b"unattended-upgrade-shutdown"
                ),
                b"--wait-for-signal",
            ),
            comm=b"unattended-upgr\n",
        )
        self.assertEqual([record["pid"] for record in result], [101])

    def test_native_apt_systemd_daily_is_forbidden(self) -> None:
        result = self.census(
            "/usr/lib/apt/apt.systemd.daily",
            (b"/usr/lib/apt/apt.systemd.daily",),
            comm=b"apt.systemd.daily\n",
        )
        self.assertEqual(len(result), 1)

    def test_shell_wrapped_dpkg_is_forbidden(self) -> None:
        for option in (b"-c", b"-lc"):
            with self.subTest(option=option):
                result = self.census(
                    "/usr/bin/dash",
                    (b"/usr/bin/dash", option, b"/usr/bin/dpkg --audit"),
                    comm=b"dash\n",
                )
                self.assertEqual(len(result), 1)

    def test_shell_option_families_wrapping_dpkg_are_forbidden(self) -> None:
        cases = (
            (
                "/usr/bin/bash",
                (
                    b"/usr/bin/bash",
                    b"-o",
                    b"pipefail",
                    b"-c",
                    b"/usr/bin/dpkg --audit",
                ),
                b"bash\n",
            ),
            (
                "/usr/bin/dash",
                (
                    b"/usr/bin/dash",
                    b"-o",
                    b"errexit",
                    b"-c",
                    b"/usr/bin/dpkg --audit",
                ),
                b"dash\n",
            ),
            (
                "/usr/bin/bash",
                (
                    b"/usr/bin/bash",
                    b"--noprofile",
                    b"-O",
                    b"extglob",
                    b"-c",
                    b"/usr/bin/dpkg --audit",
                ),
                b"bash\n",
            ),
            (
                "/usr/bin/bash",
                (
                    b"/usr/bin/bash",
                    b"--norc",
                    b"-c",
                    b"/usr/bin/dpkg --audit",
                ),
                b"bash\n",
            ),
            (
                "/usr/bin/bash",
                (
                    b"/usr/bin/bash",
                    b"--rcfile",
                    b"/tmp/fixture.rc",
                    b"-ilc",
                    b"/usr/bin/dpkg --audit",
                ),
                b"bash\n",
            ),
        )
        for executable, argv, comm in cases:
            with self.subTest(argv=argv):
                self.assertEqual(
                    len(self.census(executable, argv, comm=comm)),
                    1,
                )

    def test_shell_option_false_positive_controls_are_admitted(self) -> None:
        unrelated = b"printf '%s\\n' ready"
        cases = (
            (
                b"/usr/bin/bash",
                b"-o",
                b"pipefail",
                b"-c",
                unrelated,
            ),
            (
                b"/usr/bin/dash",
                b"-o",
                b"errexit",
                b"-c",
                unrelated,
            ),
            (
                b"/usr/bin/bash",
                b"--noprofile",
                b"-O",
                b"extglob",
                b"-c",
                unrelated,
            ),
            (b"/usr/bin/bash", b"--norc", b"-ilc", unrelated),
            (
                b"/usr/bin/bash",
                b"--",
                b"-c",
                b"/usr/bin/dpkg --audit",
            ),
        )
        for argv in cases:
            with self.subTest(argv=argv):
                executable = os.fsdecode(argv[0])
                comm = os.path.basename(argv[0]) + b"\n"
                self.assertEqual(
                    self.census(executable, argv, comm=comm),
                    [],
                )

    def test_unproved_shell_option_shapes_fail_closed(self) -> None:
        for argv in (
            (
                b"/usr/bin/bash",
                b"--future-option",
                b"-c",
                b"printf ready",
            ),
            (
                b"/usr/bin/dash",
                b"--norc",
                b"-c",
                b"printf ready",
            ),
            (
                b"/usr/bin/bash",
                b"-oc",
                b"printf ready",
            ),
        ):
            with self.subTest(argv=argv):
                with self.assertRaises(bootstrap.BootstrapError):
                    self.census(
                        os.fsdecode(argv[0]),
                        argv,
                        comm=os.path.basename(argv[0]) + b"\n",
                    )

    def test_empty_shell_option_argument_is_preserved_and_rejected(
        self,
    ) -> None:
        for option in (b"--rcfile", b"--init-file"):
            with self.subTest(option=option):
                with self.assertRaisesRegex(
                    bootstrap.BootstrapError,
                    "process argv framing",
                ):
                    self.census(
                        "/usr/bin/bash",
                        (
                            b"/usr/bin/bash",
                            option,
                            b"",
                            b"-c",
                            b"/usr/bin/dpkg --audit",
                        ),
                        comm=b"bash\n",
                    )

    def test_deleted_executable_spelling_is_forbidden(self) -> None:
        result = self.census(
            "/usr/bin/dpkg (deleted)",
            (b"/usr/bin/dpkg", b"--audit"),
            comm=b"dpkg\n",
        )
        self.assertEqual(len(result), 1)

    def test_unrelated_interpreter_and_shell_are_admitted(self) -> None:
        self.assertEqual(
            self.census(
                "/usr/bin/python3",
                (b"/usr/bin/python3", b"/srv/example/worker.py"),
                comm=b"python3\n",
            ),
            [],
        )
        self.assertEqual(
            self.census(
                "/usr/bin/dash",
                (b"/usr/bin/dash", b"-c", b"printf '%s\\n' ready"),
                comm=b"dash\n",
            ),
            [],
        )
        self.assertEqual(
            self.census(
                "/usr/bin/python3",
                (
                    b"/usr/bin/python3",
                    b"-c",
                    b"REFERENCE = '/usr/bin/dpkg'; print('ready')",
                ),
                comm=b"python3\n",
            ),
            [],
        )

    def test_vanished_pid_is_ignored(self) -> None:
        def vanished(_pid: int) -> tuple[int, ...]:
            raise FileNotFoundError

        self.assertEqual(
            bootstrap.bounded_process_census(
                [101],
                read_identity=vanished,
                read_executable=lambda _pid: "/usr/bin/dpkg",
                read_cmdline=lambda _pid: b"/usr/bin/dpkg\0",
                read_comm=lambda _pid: b"dpkg\n",
            ),
            [],
        )

    def test_permission_failure_is_fail_closed(self) -> None:
        with self.assertRaises(bootstrap.BootstrapError):
            bootstrap.bounded_process_census(
                [101],
                read_identity=lambda _pid: (1, 2, 0, 0),
                read_executable=mock.Mock(side_effect=PermissionError),
                read_cmdline=lambda _pid: b"/usr/bin/dpkg\0",
                read_comm=lambda _pid: b"dpkg\n",
            )

    def test_malformed_cmdline_and_shell_are_fail_closed(self) -> None:
        with self.assertRaises(bootstrap.BootstrapError):
            bootstrap.bounded_process_census(
                [101],
                read_identity=lambda _pid: (1, 2, 0, 0),
                read_executable=lambda _pid: "/usr/bin/dash",
                read_cmdline=lambda _pid: b"/usr/bin/dash\0-c\0unterminated",
                read_comm=lambda _pid: b"dash\n",
            )
        with self.assertRaises(bootstrap.BootstrapError):
            self.census(
                "/usr/bin/dash",
                (b"/usr/bin/dash", b"-c", b"'unterminated"),
                comm=b"dash\n",
            )

    def test_process_identity_race_is_fail_closed(self) -> None:
        with self.assertRaises(bootstrap.BootstrapError):
            self.census(
                "/usr/bin/python3",
                (b"/usr/bin/python3", b"/srv/example/worker.py"),
                comm=b"python3\n",
                identity_after=(1, 3, 0, 0),
            )

    def test_process_starttime_parser_handles_parenthesized_comm(self) -> None:
        suffix = b"S " + b" ".join([b"0"] * 18 + [b"123456"]) + b"\n"
        raw = b"101 (worker ) with spaces) " + suffix
        self.assertEqual(bootstrap.parse_process_starttime(raw, 101), 123456)
        with self.assertRaises(bootstrap.BootstrapError):
            bootstrap.parse_process_starttime(
                raw.replace(b"123456", b"x"),
                101,
            )

    def test_process_field_and_result_bounds_are_fail_closed(self) -> None:
        with self.assertRaises(bootstrap.BootstrapError):
            bootstrap.bounded_process_census(
                [101],
                read_identity=lambda _pid: (1, 2, 0, 0),
                read_executable=lambda _pid: "/usr/bin/python3",
                read_cmdline=lambda _pid: (
                    b"x" * (bootstrap.PROCESS_CMDLINE_MAX + 1)
                ),
                read_comm=lambda _pid: b"python3\n",
            )
        with mock.patch.object(bootstrap, "PROCESS_MATCH_MAX", 0):
            with self.assertRaises(bootstrap.BootstrapError):
                self.census(
                    "/usr/bin/dpkg",
                    (b"/usr/bin/dpkg", b"--audit"),
                    comm=b"dpkg\n",
                )


class StaticScopeTests(unittest.TestCase):
    def test_bootstrap_has_no_resume_or_cleanup_mode(self) -> None:
        choices = bootstrap.parser()._subparsers
        del choices
        mode_action = next(
            action
            for action in bootstrap.parser()._actions
            if action.dest == "mode"
        )
        self.assertEqual(tuple(mode_action.choices), ("observe", "prepare", "receive"))

    def test_executor_has_no_resume_or_cleanup_mode(self) -> None:
        parser = executor.parser()
        mode_action = next(
            action for action in parser._actions if action.dest == "mode"
        )
        self.assertEqual(
            set(mode_action.choices),
            {"describe", "preflight", "execute"},
        )

    def test_remote_launcher_has_exact_four_phase_graph(self) -> None:
        tree = parsed("remote_launcher.py")
        self.assertEqual(
            call_keyword_constants(tree, "run_unit", "phase"),
            [
                "rehearsal",
                "initial-preflight",
                "repair",
                "postrepair-preflight",
            ],
        )
        self.assertEqual(
            call_keyword_constants(tree, "controller_command", "mode"),
            ["preflight", "repair", "preflight"],
        )

    def test_live_controller_locator_satisfies_frozen_validator(self) -> None:
        self.assertEqual(launcher.LIVE_CONTROLLER.parent, launcher.RESTORE_PARENT)
        self.assertEqual(
            launcher.LIVE_CONTROLLER.name,
            "llp0151-r4-selection-recovery-"
            + launcher.CONTROLLER_SHA256
            + ".py",
        )
        self.assertEqual(bootstrap.LIVE_CONTROLLER, launcher.LIVE_CONTROLLER)
        self.assertEqual(validator.CONTROLLER_PATH, launcher.LIVE_CONTROLLER)

    def test_process_census_has_required_bounded_capability(self) -> None:
        self.assertIn("CAP_SYS_PTRACE", launcher.BOUNDING_CAPABILITIES)
        properties = launcher.common_properties(
            Path("/tmp/stdout"),
            Path("/tmp/stderr"),
        )
        bounding = next(
            value for value in properties if value.startswith("CapabilityBoundingSet=")
        )
        self.assertIn("CAP_SYS_PTRACE", bounding.split())
        rehearsal = launcher.rehearsal_properties(
            Path("/tmp/stdout"),
            Path("/tmp/stderr"),
        )
        self.assertIn("CapabilityBoundingSet=", rehearsal)
        self.assertNotIn(
            "CapabilityBoundingSet=" + " ".join(launcher.BOUNDING_CAPABILITIES),
            rehearsal,
        )

    def test_policy_and_service_mutation_apis_are_absent(self) -> None:
        forbidden = {
            "os.remove",
            "os.unlink",
            "Path.unlink",
            "shutil.rmtree",
            "unlink",
        }
        for name in (
            "executor.py",
            "remote_bootstrap.py",
            "remote_launcher.py",
            "terminal_validator.py",
        ):
            with self.subTest(name=name):
                self.assertTrue(forbidden.isdisjoint(attribute_calls(parsed(name))))
        source = (ROOT / "remote_launcher.py").read_text(encoding="utf-8")
        for command in (
            '"/usr/bin/apt"',
            '"/usr/bin/apt-get"',
            '"/usr/bin/adb"',
            '"/usr/bin/fastboot"',
        ):
            with self.subTest(command=command):
                self.assertNotIn(command, source)

    def test_controller_command_never_admits_finalize(self) -> None:
        root = Path("/var/lib/expose-test/evidence")
        for mode in ("preflight", "repair"):
            command = launcher.controller_command(mode=mode, root=root)
            self.assertEqual(command[command.index("--mode") + 1], mode)
            self.assertNotIn("finalize", command)
        with self.assertRaises(launcher.LaunchError):
            launcher.controller_command(mode="finalize", root=root)

    def test_describe_preserves_claim_boundary(self) -> None:
        value = executor.describe()
        self.assertEqual(
            value["status"],
            "BLOCKED_ON_SUCCESSOR_COPIED_ADMINDIR_PROBE_REVIEW",
        )
        self.assertEqual(
            set(value["exclusions"]),
            {
                "apt-or-package-transaction",
                "device",
                "finalize",
                "phone",
                "policy-unlink",
                "presenter",
                "service-restoration",
            },
        )

    def test_strict_ssh_argv_has_one_endpoint_and_no_scp(self) -> None:
        argv = executor.ssh_argv(
            "/private/tmp/example-agent.sock",
            ("/usr/bin/python3.12", "-B", "-c", "pass"),
        )
        joined = "\0".join(argv)
        self.assertEqual(argv.count(executor.REMOTE_ENDPOINT), 1)
        self.assertEqual(argv[0], "/usr/bin/ssh")
        self.assertNotIn("scp", joined)
        for required in (
            "BatchMode=yes",
            "CheckHostIP=yes",
            "ClearAllForwardings=yes",
            "ForwardAgent=no",
            "GlobalKnownHostsFile=/dev/null",
            "IdentityAgent=/private/tmp/example-agent.sock",
            "PermitLocalCommand=no",
            "ProxyCommand=none",
            "ServerAliveCountMax=2",
            "ServerAliveInterval=15",
            "StrictHostKeyChecking=yes",
            "TCPKeepAlive=no",
            "UpdateHostKeys=no",
            f"UserKnownHostsFile={executor.KNOWN_HOSTS}",
        ):
            with self.subTest(option=required):
                self.assertIn(required, argv)

    def test_remote_bootstrap_and_launcher_argv_are_fixed(self) -> None:
        manifest = base64.b64encode(b"{}\n").decode("ascii")
        command = executor.bootstrap_command(
            bootstrap_raw=b"bootstrap",
            mode="receive",
            transaction_id=TRANSACTION,
            source_commit=COMMIT,
            manifest_b64=manifest,
            name=executor.CONTROLLER_NAME,
        )
        self.assertEqual(command[0], "/usr/bin/python3.12")
        self.assertEqual(command.count("--name"), 1)
        self.assertEqual(command[-1], executor.CONTROLLER_NAME)
        launch = executor.launcher_command(
            transaction_id=TRANSACTION,
            source_commit=COMMIT,
            manifest_b64=manifest,
            launcher_sha256="b" * 64,
        )
        self.assertEqual(launch[0], "/usr/bin/python3.12")
        self.assertEqual(
            launch[launch.index("--expected-launcher-sha256") + 1],
            "b" * 64,
        )
        self.assertNotIn("finalize", launch)

    def test_failed_v1_is_hard_blocked_in_every_entry_layer(self) -> None:
        self.assertIs(executor.SUCCESSOR_PROBE_ADMITTED, False)
        self.assertIs(bootstrap.SUCCESSOR_PROBE_ADMITTED, False)
        self.assertIs(launcher.SUCCESSOR_PROBE_ADMITTED, False)
        self.assertIsNone(executor.SUCCESSOR_COPIED_ADMINDIR)
        self.assertIsNone(executor.SUCCESSOR_PROBE_TERMINAL_SIZE)
        self.assertIsNone(executor.SUCCESSOR_PROBE_TERMINAL_SHA256)
        self.assertIsNone(bootstrap.SUCCESSOR_COPIED_ADMINDIR)
        self.assertIsNone(bootstrap.SUCCESSOR_PROBE_TERMINAL_SIZE)
        self.assertIsNone(bootstrap.SUCCESSOR_PROBE_TERMINAL_SHA256)
        self.assertIsNone(launcher.COPIED_ADMIN)
        self.assertIsNone(launcher.SUCCESSOR_PROBE_TERMINAL_SIZE)
        self.assertIsNone(launcher.SUCCESSOR_PROBE_TERMINAL_SHA256)

    def test_repair_evidence_write_failure_prevents_arming(self) -> None:
        with mock.patch.object(
            launcher,
            "exclusive_write",
            side_effect=OSError("fixture evidence write failure"),
        ), mock.patch.object(launcher, "advance_journal") as advance:
            with self.assertRaisesRegex(OSError, "evidence write failure"):
                launcher.arm_one_repair(
                    transaction_id=TRANSACTION,
                    source_commit=COMMIT,
                    repair_root=Path("/var/lib/expose-repair"),
                    repair_argv=("/usr/bin/python3.12", "controller"),
                )
        advance.assert_not_called()

    def test_remote_journal_failure_is_terminal_to_transition(self) -> None:
        with mock.patch.object(
            launcher,
            "read_journal",
            return_value={"phases": [], "sequence": 4, "state": "TRANSFERRED"},
        ), mock.patch.object(
            launcher,
            "replace_journal",
            side_effect=OSError("fixture journal failure"),
        ) as replace:
            with self.assertRaisesRegex(OSError, "journal failure"):
                launcher.advance_journal(
                    expected_sequence=4,
                    expected_state="TRANSFERRED",
                    state="SOURCE_STAGED",
                    record={"status": "PASS"},
                )
        replace.assert_called_once()

    def test_remote_journals_reject_float_and_boolean_sequences(self) -> None:
        bootstrap_base = {
            "artifact_manifest_sha256": hashlib.sha256(b"manifest").hexdigest(),
            "format": "llp0151-r4-selection-recovery-remote-journal-v1",
            "observation": {},
            "profile": bootstrap.PROFILE,
            "received": [],
            "source_commit": COMMIT,
            "state": "PREPARED",
            "transaction_id": TRANSACTION,
        }
        for sequence in (0.0, False, True):
            with self.subTest(layer="bootstrap", sequence=sequence):
                journal = {**bootstrap_base, "sequence": sequence}
                with mock.patch.object(
                    bootstrap,
                    "validate_directory",
                ), mock.patch.object(
                    bootstrap,
                    "read_journal",
                    return_value=journal,
                ), self.assertRaises(bootstrap.BootstrapError):
                    bootstrap.receive(
                        transaction_id=TRANSACTION,
                        source_commit=COMMIT,
                        manifest={"artifacts": []},
                        manifest_raw=b"manifest",
                        name=bootstrap.RECEIVED_NAMES[0],
                    )
        for sequence in (4.0, False, True):
            with self.subTest(layer="launcher-transition", sequence=sequence):
                replace = mock.Mock()
                with mock.patch.object(
                    launcher,
                    "read_journal",
                    return_value={
                        "phases": [],
                        "sequence": sequence,
                        "state": "TRANSFERRED",
                    },
                ), mock.patch.object(
                    launcher,
                    "replace_journal",
                    replace,
                ), self.assertRaises(launcher.LaunchError):
                    launcher.advance_journal(
                        expected_sequence=4,
                        expected_state="TRANSFERRED",
                        state="SOURCE_STAGED",
                        record={"status": "PASS"},
                    )
                replace.assert_not_called()


def fake_context() -> dict[str, object]:
    profile = {
        name: (f"exact-{name}\n").encode("ascii")
        for name in executor.ARTIFACT_NAMES
    }
    records = [
        {
            "name": name,
            "sha256": hashlib.sha256(profile[name]).hexdigest(),
            "size": len(profile[name]),
        }
        for name in executor.ARTIFACT_NAMES
    ]
    manifest = {
        "artifacts": records,
        "format": "llp0151-r4-selection-recovery-artifacts-v1",
        "profile": executor.PROFILE,
        "source_commit": COMMIT,
    }
    manifest_raw = executor.canonical_bytes(manifest)
    return {
        "agent_socket": "/private/tmp/test-agent.sock",
        "manifest_b64": base64.b64encode(manifest_raw).decode("ascii"),
        "source": {
            "artifact_manifest": manifest,
            "artifact_manifest_raw": manifest_raw,
            "profile": profile,
            "source_commit": COMMIT,
            "source_tree": "c" * 40,
        },
        "successor": {
            "copied_admindir": "/var/lib/expose-successor/state/dpkg",
            "profile": "successor-copied-state-v2",
            "terminal_sha256": "f" * 64,
            "terminal_size": 4096,
        },
        "transaction_id": TRANSACTION,
        "transport": {
            "agent_socket": {"identity": "STATIC_FIXTURE"},
            "status": "STATIC_FIXTURE",
        },
    }


def success_values(context: dict[str, object]) -> list[dict[str, object]]:
    source = context["source"]
    assert isinstance(source, dict)
    profile = source["profile"]
    assert isinstance(profile, dict)
    successor = context["successor"]
    assert isinstance(successor, dict)

    def file_record(
        path: str,
        size: int,
        sha256: str,
        mode: int,
        inode: int,
    ) -> dict[str, object]:
        return {
            "device": 259,
            "inode": inode,
            "mode": mode,
            "path": path,
            "sha256": sha256,
            "size": size,
        }

    observation: dict[str, object] = {
        "copied_admindir": successor["copied_admindir"],
        "dirty_status": file_record(
            "/var/lib/dpkg/status",
            executor.DIRTY_STATUS_SIZE,
            executor.DIRTY_STATUS_SHA256,
            0o644,
            1001,
        ),
        "dirty_status_old": file_record(
            "/var/lib/dpkg/status-old",
            executor.ORIGINAL_STATUS_OLD_SIZE,
            executor.ORIGINAL_STATUS_OLD_SHA256,
            0o644,
            1002,
        ),
        "executables": {
            path: {
                "device": 259,
                "inode": 2000 + index,
                "path": path,
                "sha256": identity[1],
                "size": identity[0],
            }
            for index, (path, identity) in enumerate(
                executor.REMOTE_EXECUTABLES.items()
            )
        },
        "extended_states": file_record(
            "/var/lib/apt/extended_states",
            executor.EXTENDED_STATES_SIZE,
            executor.EXTENDED_STATES_SHA256,
            0o644,
            1003,
        ),
        "format": "llp0151-r4-selection-recovery-observation-v1",
        "hostname": "expose-builder-pixel",
        "mount": {
            "device": "259:4",
            "filesystem": "ext4",
            "source": "/dev/nvme0n1p4",
        },
        "policy": file_record(
            "/usr/sbin/policy-rc.d",
            executor.POLICY_SIZE,
            executor.POLICY_SHA256,
            0o755,
            executor.POLICY_INODE,
        ),
        "profile": executor.PROFILE,
        "resources": {
            "available_disk": 8 * 1024**3,
            "available_memory": 2 * 1024**3,
            "load_one": 1.0,
        },
        "service_states": executor.REMOTE_QUARANTINE_SERVICE_STATES,
        "status": "PASS",
        "successor_probe_profile": successor["profile"],
        "successor_probe_terminal_sha256": successor["terminal_sha256"],
        "successor_probe_terminal_size": successor["terminal_size"],
        "transaction_id": TRANSACTION,
    }
    policy = observation["policy"]
    assert isinstance(policy, dict)
    policy["device"] = executor.POLICY_DEVICE
    manifest_raw = source["artifact_manifest_raw"]
    assert isinstance(manifest_raw, bytes)
    journal_base = {
        "artifact_manifest_sha256": hashlib.sha256(manifest_raw).hexdigest(),
        "format": "llp0151-r4-selection-recovery-remote-journal-v1",
        "observation": observation,
        "profile": executor.PROFILE,
        "source_commit": COMMIT,
        "transaction_id": TRANSACTION,
    }
    prepared: dict[str, object] = {
        **journal_base,
        "received": [],
        "sequence": 0,
        "state": "PREPARED",
    }
    values: list[dict[str, object]] = [
        json.loads(json.dumps(observation)),
        json.loads(json.dumps(prepared)),
    ]
    received: list[dict[str, object]] = []
    for index, name in enumerate(executor.RECEIVED_NAMES, start=1):
        raw = profile[name]
        assert isinstance(raw, bytes)
        received = [
            *received,
            {
                "device": 259,
                "inode": 3000 + index,
                "mode": 0o700,
                "path": str(executor.REMOTE_INCOMING / name),
                "sha256": hashlib.sha256(raw).hexdigest(),
                "size": len(raw),
            },
        ]
        values.append(
            json.loads(
                json.dumps(
                    {
                **journal_base,
                "received": received,
                "sequence": index,
                "state": (
                    "TRANSFERRED"
                    if index == len(executor.RECEIVED_NAMES)
                    else "RECEIVING"
                ),
                    }
                )
            )
        )
    repair_root = executor.expected_repair_root(TRANSACTION)

    def terminal_policy_identity(
        path: str,
        device: int,
        inode: int,
    ) -> dict[str, object]:
        return {
            "device": device,
            "gid": 0,
            "inode": inode,
            "mode": 0o755,
            "mtime_ns": 1_784_349_643_175_488_314,
            "nlink": 1,
            "path": path,
            "sha256": executor.POLICY_SHA256,
            "size": executor.POLICY_SIZE,
            "uid": 0,
            "xattrs": [],
        }

    terminal_evidence = {
        "controller_sha256": executor.CONTROLLER_SHA256,
        "live": {
            "admin_sha256": "1" * 64,
            "failure_provenance": {
                "armed_sha256": "2" * 64,
                "controller_sha256": "3" * 64,
                "intent_sha256": "4" * 64,
                "primary_failure_sha256": "5" * 64,
                "result_sha256": "6" * 64,
            },
            "path_snapshot_sha256": executor.PATH_SNAPSHOT_SHA256,
            "policy": {
                "source": terminal_policy_identity(
                    str(executor.REMOTE_RESTORE_PARENT / "policy-rc.d"),
                    executor.POLICY_SOURCE_DEVICE,
                    executor.POLICY_SOURCE_INODE,
                ),
                "target": terminal_policy_identity(
                    "/usr/sbin/policy-rc.d",
                    executor.POLICY_DEVICE,
                    executor.POLICY_INODE,
                ),
            },
            "service_states": executor.REMOTE_QUARANTINE_SERVICE_STATES,
            "state": "repaired",
            "status": "PASS",
        },
        "postflight": {
            "completion_sha256": "7" * 64,
            "file_count": 64,
            "gate_sha256": "8" * 64,
            "manifest_sha256": "9" * 64,
            "root": executor.expected_phase_root(
                TRANSACTION,
                "postrepair-preflight",
                "preflight",
            ),
            "state": "repaired",
            "status": "PASS",
        },
        "profile": executor.PROFILE,
        "repair": {
            "admin_after_sha256": "1" * 64,
            "completion_sha256": "a" * 64,
            "lock_authority": [
                {
                    "device": 259,
                    "gid": 0,
                    "inode": 5000 + index,
                    "mode": 0o640,
                    "nlink": 1,
                    "path": path,
                    "rdev": 0,
                    "size": 0,
                    "uid": 0,
                    "xattrs": [],
                }
                for index, path in enumerate(executor.LOCK_PATHS)
            ],
            "manifest_sha256": "b" * 64,
            "root": repair_root,
        },
        "repair_manifest": {
            "file_count": 72,
            "manifest_sha256": "b" * 64,
            "root": repair_root,
        },
        "status": "PASS",
    }
    values.append(
        {
            "journal_sequence": 14,
            "profile": executor.PROFILE,
            "repair_evidence_root": repair_root,
            "source_commit": COMMIT,
            "status": "PASS",
            "terminal": terminal_evidence,
            "terminal_sha256": hashlib.sha256(
                executor.canonical_bytes(terminal_evidence)
            ).hexdigest(),
            "transaction_id": TRANSACTION,
            "transfer": {
                Path(record["path"]).name: {
                    "device": record["device"],
                    "inode": record["inode"],
                    "sha256": record["sha256"],
                    "size": record["size"],
                }
                for record in received
            },
        }
    )
    return values


class FakeRunner:
    def __init__(
        self,
        values: list[dict[str, object]],
        *,
        fail_at: int | None = None,
        corrupt_at: int | None = None,
    ):
        self.values = values
        self.fail_at = fail_at
        self.corrupt_at = corrupt_at
        self.calls: list[dict[str, object]] = []

    def __call__(
        self,
        argv: tuple[str, ...],
        *,
        stdin: bytes,
        timeout: int,
    ) -> dict[str, object]:
        index = len(self.calls)
        self.calls.append(
            {"argv": argv, "stdin": stdin, "timeout": timeout}
        )
        if index == self.fail_at:
            return {
                "argv": argv,
                "returncode": 255,
                "stderr": b"ambiguous failure",
                "stdout": b"",
            }
        value = json.loads(json.dumps(self.values[index]))
        if index == self.corrupt_at:
            value["state"] = "ADVERSARIAL"
        return {
            "argv": argv,
            "returncode": 0,
            "stderr": b"",
            "stdout": executor.canonical_bytes(value),
        }


class NoRetryExecutorTests(unittest.TestCase):
    def run_execute(
        self,
        runner: FakeRunner,
        journal_root: Path,
    ) -> dict[str, object]:
        context = fake_context()
        with mock.patch.object(
            executor,
            "make_context",
            return_value=context,
        ), mock.patch.object(
            executor,
            "validate_agent_socket",
            return_value={"identity": "STATIC_FIXTURE"},
        ):
            return executor.execute(
                source_commit=COMMIT,
                transaction_id=TRANSACTION,
                agent_socket="/private/tmp/test-agent.sock",
                journal_root=journal_root,
                runner=runner,
            )

    def assert_remote_value_rejected(
        self,
        call_index: int,
        mutate: object,
    ) -> None:
        context = fake_context()
        values = success_values(context)
        value = values[call_index]
        assert callable(mutate)
        mutate(value)
        runner = FakeRunner(values)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "journal"
            with self.assertRaises(executor.ExecutionError):
                self.run_execute(runner, root)
            self.assertEqual(len(runner.calls), call_index + 1)
            names = sorted(path.name for path in root.glob("*.json"))
            self.assertTrue(names[-1].endswith("-FAILED_NO_RETRY.json"))
            self.assertFalse(any(name.endswith("-COMPLETE.json") for name in names))

    def test_positive_transaction_has_exact_seven_calls(self) -> None:
        context = fake_context()
        runner = FakeRunner(success_values(context))
        with tempfile.TemporaryDirectory() as temporary:
            parent = Path(temporary)
            root = parent / "journal"
            result = self.run_execute(runner, root)
            self.assertEqual(result["status"], "PASS")
            self.assertEqual(len(runner.calls), 7)
            source = context["source"]
            assert isinstance(source, dict)
            profile = source["profile"]
            assert isinstance(profile, dict)
            self.assertEqual(
                [call["stdin"] for call in runner.calls],
                [
                    b"",
                    b"",
                    profile[executor.CONTROLLER_NAME],
                    profile[executor.FIXTURE_NAME],
                    profile[executor.LAUNCHER_NAME],
                    profile[executor.VALIDATOR_NAME],
                    b"",
                ],
            )
            records = sorted(root.glob("*.json"))
            self.assertEqual(len(records), 16)
            self.assertTrue(records[-1].name.endswith("-COMPLETE.json"))
            for path in records:
                self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
                raw = path.read_bytes()
                self.assertEqual(executor.canonical_bytes(json.loads(raw)), raw)

    def test_every_remote_failure_is_terminal_without_retry(self) -> None:
        context = fake_context()
        for fail_at in range(7):
            with self.subTest(fail_at=fail_at):
                runner = FakeRunner(success_values(context), fail_at=fail_at)
                with tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary) / "journal"
                    with self.assertRaises(executor.ExecutionError):
                        self.run_execute(runner, root)
                    self.assertEqual(len(runner.calls), fail_at + 1)
                    names = sorted(path.name for path in root.glob("*.json"))
                    self.assertTrue(names[-1].endswith("-FAILED_NO_RETRY.json"))
                    failed = json.loads((root / names[-1]).read_bytes())
                    self.assertEqual(failed["state"], "FAILED_NO_RETRY")

    def test_successful_but_wrong_receipt_is_terminal(self) -> None:
        context = fake_context()
        runner = FakeRunner(success_values(context), corrupt_at=3)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "journal"
            with self.assertRaises(executor.ExecutionError):
                self.run_execute(runner, root)
            self.assertEqual(len(runner.calls), 4)
            self.assertTrue(
                sorted(path.name for path in root.glob("*.json"))[-1].endswith(
                    "-FAILED_NO_RETRY.json"
                )
            )

    def test_every_remote_receipt_requires_exact_key_shape(self) -> None:
        cases = (
            ("observation-omitted", 0, lambda value: value.pop("format")),
            (
                "observation-extra",
                0,
                lambda value: value.__setitem__("extra", "ADVERSARIAL"),
            ),
            ("prepare-omitted", 1, lambda value: value.pop("state")),
            (
                "prepare-extra",
                1,
                lambda value: value.__setitem__("extra", "ADVERSARIAL"),
            ),
            ("receive-omitted", 2, lambda value: value.pop("state")),
            (
                "receive-extra",
                2,
                lambda value: value.__setitem__("extra", "ADVERSARIAL"),
            ),
            ("terminal-omitted", 6, lambda value: value.pop("status")),
            (
                "terminal-extra",
                6,
                lambda value: value.__setitem__("extra", "ADVERSARIAL"),
            ),
        )
        for label, call_index, mutate in cases:
            with self.subTest(label=label):
                self.assert_remote_value_rejected(call_index, mutate)

    def test_sequence_authorities_reject_float_and_boolean_json(self) -> None:
        cases = (
            ("prepare-float", 1, 0.0),
            ("prepare-false", 1, False),
            ("prepare-true", 1, True),
            ("receive-float", 2, 1.0),
            ("receive-false", 2, False),
            ("receive-true", 2, True),
            ("terminal-float", 6, 14.0),
            ("terminal-false", 6, False),
            ("terminal-true", 6, True),
        )
        for label, call_index, sequence in cases:
            with self.subTest(label=label):
                key = (
                    "journal_sequence"
                    if call_index == 6
                    else "sequence"
                )
                self.assert_remote_value_rejected(
                    call_index,
                    lambda value, key=key, sequence=sequence: (
                        value.__setitem__(key, sequence)
                    ),
                )

    def test_numeric_receipt_fields_reject_bool_and_float(self) -> None:
        def observation_mode(value: dict[str, object]) -> None:
            policy = value["policy"]
            assert isinstance(policy, dict)
            policy["mode"] = float(0o755)

        def observation_size(value: dict[str, object]) -> None:
            policy = value["policy"]
            assert isinstance(policy, dict)
            policy["size"] = float(executor.POLICY_SIZE)

        def successor_size(value: dict[str, object]) -> None:
            value["successor_probe_terminal_size"] = 4096.0

        def received_mode(value: dict[str, object]) -> None:
            received = value["received"]
            assert isinstance(received, list)
            record = received[-1]
            assert isinstance(record, dict)
            record["mode"] = float(0o700)

        def received_device(value: dict[str, object]) -> None:
            received = value["received"]
            assert isinstance(received, list)
            record = received[-1]
            assert isinstance(record, dict)
            record["device"] = True

        def terminal_numeric(
            value: dict[str, object],
            mutation: object,
        ) -> None:
            terminal = value["terminal"]
            assert isinstance(terminal, dict)
            assert callable(mutation)
            mutation(terminal)
            value["terminal_sha256"] = hashlib.sha256(
                executor.canonical_bytes(terminal)
            ).hexdigest()

        def lock_gid(value: dict[str, object]) -> None:
            def mutation(terminal: dict[str, object]) -> None:
                repair = terminal["repair"]
                assert isinstance(repair, dict)
                locks = repair["lock_authority"]
                assert isinstance(locks, list)
                record = locks[0]
                assert isinstance(record, dict)
                record["gid"] = False

            terminal_numeric(value, mutation)

        def policy_inode(value: dict[str, object]) -> None:
            def mutation(terminal: dict[str, object]) -> None:
                live = terminal["live"]
                assert isinstance(live, dict)
                policy = live["policy"]
                assert isinstance(policy, dict)
                target = policy["target"]
                assert isinstance(target, dict)
                target["inode"] = float(executor.POLICY_INODE)

            terminal_numeric(value, mutation)

        def transfer_size(value: dict[str, object]) -> None:
            transfer = value["transfer"]
            assert isinstance(transfer, dict)
            record = transfer[executor.CONTROLLER_NAME]
            assert isinstance(record, dict)
            record["size"] = float(record["size"])

        cases = (
            ("observation-mode", 0, observation_mode),
            ("observation-size", 0, observation_size),
            ("successor-size", 0, successor_size),
            ("receive-mode", 2, received_mode),
            ("receive-device", 2, received_device),
            ("terminal-lock-gid", 6, lock_gid),
            ("terminal-policy-inode", 6, policy_inode),
            ("terminal-transfer-size", 6, transfer_size),
        )
        for label, call_index, mutate in cases:
            with self.subTest(label=label):
                self.assert_remote_value_rejected(call_index, mutate)

    def test_final_cumulative_receipt_revalidates_every_carried_value(
        self,
    ) -> None:
        def predecessor_numeric(
            record_index: int,
            key: str,
            replacement: object,
        ) -> object:
            def mutate(value: dict[str, object]) -> None:
                received = value["received"]
                assert isinstance(received, list)
                record = received[record_index]
                assert isinstance(record, dict)
                if replacement == "equal-float":
                    record[key] = float(record[key])
                else:
                    record[key] = replacement

            return mutate

        def carried_observation_mode(value: dict[str, object]) -> None:
            observation = value["observation"]
            assert isinstance(observation, dict)
            policy = observation["policy"]
            assert isinstance(policy, dict)
            policy["mode"] = float(policy["mode"])

        def carried_observation_bool(value: dict[str, object]) -> None:
            observation = value["observation"]
            assert isinstance(observation, dict)
            policy = observation["policy"]
            assert isinstance(policy, dict)
            policy["nlink"] = True

        cases = (
            (
                "first-device-equal-float",
                predecessor_numeric(0, "device", "equal-float"),
            ),
            (
                "second-inode-equal-float",
                predecessor_numeric(1, "inode", "equal-float"),
            ),
            (
                "third-mode-equal-float",
                predecessor_numeric(2, "mode", "equal-float"),
            ),
            (
                "first-device-boolean",
                predecessor_numeric(0, "device", True),
            ),
            ("observation-mode-equal-float", carried_observation_mode),
            ("observation-link-boolean", carried_observation_bool),
        )
        for label, mutate in cases:
            with self.subTest(label=label):
                self.assert_remote_value_rejected(5, mutate)

    def test_manifest_and_cumulative_receipts_are_semantically_joined(
        self,
    ) -> None:
        def reorder(value: dict[str, object]) -> None:
            received = value["received"]
            assert isinstance(received, list)
            received.reverse()

        def alter_predecessor(value: dict[str, object]) -> None:
            received = value["received"]
            assert isinstance(received, list)
            predecessor = received[0]
            assert isinstance(predecessor, dict)
            predecessor["inode"] = int(predecessor["inode"]) + 1

        def omit_predecessor(value: dict[str, object]) -> None:
            received = value["received"]
            assert isinstance(received, list)
            del received[0]

        def append_extra(value: dict[str, object]) -> None:
            received = value["received"]
            assert isinstance(received, list)
            received.append(json.loads(json.dumps(received[-1])))

        cases = (
            (
                "remanifested-prepare",
                1,
                lambda value: value.__setitem__(
                    "artifact_manifest_sha256", "0" * 64
                ),
            ),
            (
                "remanifested-receive",
                2,
                lambda value: value.__setitem__(
                    "artifact_manifest_sha256", "0" * 64
                ),
            ),
            ("reordered-cumulative", 3, reorder),
            ("altered-cumulative", 4, alter_predecessor),
            ("omitted-cumulative", 4, omit_predecessor),
            ("extra-cumulative", 3, append_extra),
        )
        for label, call_index, mutate in cases:
            with self.subTest(label=label):
                self.assert_remote_value_rejected(call_index, mutate)

    def test_terminal_receipt_is_complete_and_hash_bound(self) -> None:
        def wrong_transfer(value: dict[str, object]) -> None:
            transfer = value["transfer"]
            assert isinstance(transfer, dict)
            record = transfer[executor.CONTROLLER_NAME]
            assert isinstance(record, dict)
            record["inode"] = int(record["inode"]) + 1

        def omitted_transfer_entry(value: dict[str, object]) -> None:
            transfer = value["transfer"]
            assert isinstance(transfer, dict)
            transfer.pop(executor.CONTROLLER_NAME)

        def extra_transfer_entry(value: dict[str, object]) -> None:
            transfer = value["transfer"]
            assert isinstance(transfer, dict)
            transfer["extra"] = {}

        def wrong_validator_transfer(value: dict[str, object]) -> None:
            transfer = value["transfer"]
            assert isinstance(transfer, dict)
            record = transfer[executor.VALIDATOR_NAME]
            assert isinstance(record, dict)
            record["sha256"] = "0" * 64

        def mutate_terminal(
            value: dict[str, object],
            mutation: object,
        ) -> None:
            terminal = value["terminal"]
            assert isinstance(terminal, dict)
            assert callable(mutation)
            mutation(terminal)
            value["terminal_sha256"] = hashlib.sha256(
                executor.canonical_bytes(terminal)
            ).hexdigest()

        def replace_repair_with_placeholder(value: dict[str, object]) -> None:
            mutate_terminal(
                value,
                lambda terminal: terminal.__setitem__("repair", {}),
            )

        def add_live_field(value: dict[str, object]) -> None:
            def mutation(terminal: dict[str, object]) -> None:
                live = terminal["live"]
                assert isinstance(live, dict)
                live["extra"] = "ADVERSARIAL"

            mutate_terminal(value, mutation)

        def break_manifest_join(value: dict[str, object]) -> None:
            def mutation(terminal: dict[str, object]) -> None:
                manifest = terminal["repair_manifest"]
                assert isinstance(manifest, dict)
                manifest["manifest_sha256"] = "c" * 64

            mutate_terminal(value, mutation)

        def wrong_postflight_root(value: dict[str, object]) -> None:
            def mutation(terminal: dict[str, object]) -> None:
                postflight = terminal["postflight"]
                assert isinstance(postflight, dict)
                postflight["root"] = "/var/lib/adversarial"

            mutate_terminal(value, mutation)

        cases = (
            (
                "wrong-terminal-digest",
                lambda value: value.__setitem__("terminal_sha256", "0" * 64),
            ),
            (
                "wrong-repair-root",
                lambda value: value.__setitem__(
                    "repair_evidence_root", "/var/lib/adversarial"
                ),
            ),
            (
                "omitted-terminal-sha",
                lambda value: value.pop("terminal_sha256"),
            ),
            (
                "omitted-repair-root",
                lambda value: value.pop("repair_evidence_root"),
            ),
            ("omitted-transfer", lambda value: value.pop("transfer")),
            ("wrong-transfer", wrong_transfer),
            ("wrong-validator-transfer", wrong_validator_transfer),
            ("omitted-transfer-entry", omitted_transfer_entry),
            ("extra-transfer-entry", extra_transfer_entry),
            ("placeholder-repair", replace_repair_with_placeholder),
            ("extra-live-field", add_live_field),
            ("broken-repair-manifest-join", break_manifest_join),
            ("wrong-postflight-root", wrong_postflight_root),
        )
        for label, mutate in cases:
            with self.subTest(label=label):
                self.assert_remote_value_rejected(6, mutate)

    def test_fresh_local_root_is_single_use(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "journal"
            first = executor.LocalLedger(
                root,
                {"transaction_id": TRANSACTION, "status": "TEST"},
            )
            first.append("PASS", {"status": "PASS"})
            with self.assertRaises(executor.ExecutionError):
                executor.LocalLedger(
                    root,
                    {"transaction_id": TRANSACTION, "status": "TEST"},
                )

    def test_ledger_rejects_insecure_parent(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            parent = Path(temporary) / "shared"
            parent.mkdir(mode=0o777)
            os.chmod(parent, 0o777)
            with self.assertRaises(executor.ExecutionError):
                executor.LocalLedger(
                    parent / "journal",
                    {"transaction_id": TRANSACTION, "status": "TEST"},
                )

    def test_failed_v1_predecessor_blocks_before_runner(self) -> None:
        calls: list[tuple[object, ...]] = []

        def never(*args: object, **kwargs: object) -> dict[str, object]:
            calls.append((*args, kwargs))
            raise AssertionError("runner reached")

        with self.assertRaisesRegex(
            executor.ExecutionError,
            "successor copied-admindir probe is not pinned",
        ):
            executor.preflight(
                source_commit=COMMIT,
                transaction_id=TRANSACTION,
                agent_socket="/private/tmp/not-used",
                runner=never,
            )
        self.assertEqual(calls, [])

    def test_bounded_command_stops_output_flood(self) -> None:
        with mock.patch.object(executor, "MAX_COMMAND_OUTPUT", 32):
            with self.assertRaisesRegex(
                executor.ExecutionError,
                "output exceeds bound",
            ):
                executor.bounded_command(
                    (
                        sys.executable,
                        "-B",
                        "-c",
                        "import sys;sys.stdout.buffer.write(b'x'*4096)",
                    ),
                    timeout=10,
                )

    def test_agent_expansion_tokens_are_rejected_before_stat(self) -> None:
        for value in ("/tmp/%h-agent", "/tmp/$SSH_AUTH_SOCK"):
            with self.subTest(value=value):
                with self.assertRaises(executor.ExecutionError):
                    executor.validate_agent_socket(value)

    def test_agent_identity_is_reattested_across_every_call(self) -> None:
        identities = iter(({"inode": 1}, {"inode": 2}))
        runner = mock.Mock(
            return_value={
                "returncode": 0,
                "stderr": b"",
                "stdout": b"{}\n",
            }
        )
        with mock.patch.object(
            executor,
            "validate_agent_socket",
            side_effect=lambda _: next(identities),
        ):
            with self.assertRaisesRegex(
                executor.ExecutionError,
                "changed across SSH",
            ):
                executor.invoke_remote(
                    runner=runner,
                    agent_socket="/private/tmp/test",
                    remote_argv=("/usr/bin/true",),
                    stdin=b"",
                    timeout=1,
                    expected_agent_identity={"inode": 1},
                )
        runner.assert_called_once()

    def test_current_launchd_agent_shape_is_admitted_when_present(self) -> None:
        value = os.environ.get("SSH_AUTH_SOCK")
        if not value or not os.path.exists(value):
            self.skipTest("no current SSH agent socket")
        identity = executor.validate_agent_socket(value)
        self.assertEqual(identity["uid"], os.getuid())
        self.assertGreater(identity["inode"], 0)


class PureValidationTests(unittest.TestCase):
    @staticmethod
    def preflight_command_payloads() -> dict[str, bytes]:
        names = ("fixture-package",)
        commands = frozen._repair_gate_command_sequence("initial", names)
        payloads: dict[str, bytes] = {}
        records: list[dict[str, object]] = []
        for label, argv in commands:
            if label.startswith("service-initial-"):
                index = int(label.rsplit("-", 1)[1])
                unit = frozen.PACKAGE_UNITS[index]
                state = frozen.QUARANTINE_SERVICE_STATES[unit]
                stdout = "".join(
                    f"{key}={state[key]}\n" for key in sorted(state)
                ).encode("utf-8")
            elif label == "failure-unit-initial":
                stdout = (
                    b"ActiveState=inactive\n"
                    b"ControlGroup=\n"
                    b"Job=\n"
                    b"LoadState=not-found\n"
                    b"MainPID=0\n"
                    b"SubState=dead\n"
                )
            elif label in {"dpkg-audit-initial", "dpkg-verify-initial"}:
                stdout = b""
            else:
                stdout = b"fixture\n"
            stderr = b""
            record = {
                "argv": list(argv),
                "label": label,
                "returncode": 0,
                "stderr_sha256": hashlib.sha256(stderr).hexdigest(),
                "stdout_sha256": hashlib.sha256(stdout).hexdigest(),
            }
            payloads[f"{label}.stdout.bin"] = stdout
            payloads[f"{label}.stderr.bin"] = stderr
            payloads[f"{label}.result.v1.json"] = validator.canonical_bytes(
                record
            )
            records.append(record)
        payloads["command-graph.v1.json"] = validator.canonical_bytes(
            {"commands": records, "count": len(records)}
        )
        return payloads

    def test_preflight_command_graph_rejects_substitution(self) -> None:
        payloads = self.preflight_command_payloads()
        result = validator.validate_preflight_command_graph(
            frozen,
            payloads,
            names=("fixture-package",),
        )
        self.assertEqual(result["count"], 12)
        graph = json.loads(payloads["command-graph.v1.json"])
        graph["commands"][0]["argv"][-1] = "--adversarial"
        payloads["command-graph.v1.json"] = validator.canonical_bytes(graph)
        with self.assertRaises(validator.ValidationError):
            validator.validate_preflight_command_graph(
                frozen,
                payloads,
                names=("fixture-package",),
            )

    def test_preflight_command_graph_rejects_numeric_type_confusion(
        self,
    ) -> None:
        for label, mutate in (
            (
                "float-count",
                lambda graph: graph.__setitem__("count", 12.0),
            ),
            (
                "boolean-returncode",
                lambda graph: graph["commands"][0].__setitem__(
                    "returncode",
                    False,
                ),
            ),
        ):
            with self.subTest(label=label):
                payloads = self.preflight_command_payloads()
                graph = json.loads(payloads["command-graph.v1.json"])
                mutate(graph)
                payloads["command-graph.v1.json"] = validator.canonical_bytes(
                    graph
                )
                with self.assertRaises(validator.ValidationError):
                    validator.validate_preflight_command_graph(
                        frozen,
                        payloads,
                        names=("fixture-package",),
                    )

    def test_same_host_json_joins_reject_numeric_type_confusion(
        self,
    ) -> None:
        controls = (
            (
                "controller-mode-float",
                {"controller": {"mode": 493.0}},
                {"controller": {"mode": 493}},
            ),
            (
                "runtime-size-float",
                {"runtime": {"size": 8_020_928.0}},
                {"runtime": {"size": 8_020_928}},
            ),
            (
                "admin-device-float",
                {"admin": {"device": 259.0}},
                {"admin": {"device": 259}},
            ),
            (
                "completion-bool-integer",
                {"mutation_performed": False},
                {"mutation_performed": 0},
            ),
        )
        for label, observed, expected in controls:
            with self.subTest(label=label):
                self.assertFalse(
                    validator.exact_json_equal(observed, expected)
                )
                self.assertFalse(
                    executor.exact_json_equal(observed, expected)
                )
        canonical = {
            "device": 259,
            "mode": 0o755,
            "nested": {"enabled": False},
        }
        self.assertTrue(
            validator.exact_json_equal(
                canonical,
                json.loads(json.dumps(canonical)),
            )
        )

    def test_rehearsal_output_requires_exact_pinned_bytes(self) -> None:
        copied = Path("/var/lib/expose-successor-fixture/state/dpkg")
        stdout = launcher.canonical_bytes(
            {
                "admindir_source": str(copied),
                "inverse_selection_sha256": (
                    launcher.INVERSE_SELECTION_SHA256
                ),
                "post_status_old_sha256": launcher.DIRTY_STATUS_SHA256,
                "post_status_sha256": launcher.REPAIRED_STATUS_SHA256,
                "status": "PASS",
            }
        )
        stderr = b"Ran 142 tests in 1.000s\n\nOK\n"
        with mock.patch.object(launcher, "COPIED_ADMIN", copied):
            result = launcher.validate_rehearsal_output(stdout, stderr)
            self.assertEqual(result["test_count"], 142)
            with self.assertRaises(launcher.LaunchError):
                launcher.validate_rehearsal_output(
                    stdout.replace(b'"PASS"', b'"ADVERSARIAL"'),
                    stderr,
                )
            with self.assertRaises(launcher.LaunchError):
                launcher.validate_rehearsal_output(b"", stderr)

    def test_controller_receipt_is_exact(self) -> None:
        root = Path("/var/lib/expose-evidence")
        good = launcher.canonical_bytes(
            {
                "evidence_root": str(root),
                "mode": "preflight",
                "status": "PASS",
            }
        )
        self.assertEqual(
            launcher.validate_controller_stdout(
                good,
                mode="preflight",
                root=root,
            )["status"],
            "PASS",
        )
        with self.assertRaises(launcher.LaunchError):
            launcher.validate_controller_stdout(
                good + b"\n",
                mode="preflight",
                root=root,
            )

    def test_terminal_validator_rejects_controller_outside_restore_parent(self) -> None:
        wrong = Path("/var/lib/expose-wrong") / (
            "llp0151-r4-selection-recovery-"
            + validator.CONTROLLER_SHA256
            + ".py"
        )
        with self.assertRaises(validator.ValidationError):
            validator.load_controller(wrong)

    def test_live_terminal_provenance_is_canonical_json(self) -> None:
        runtime = types.SimpleNamespace(
            close=mock.Mock(),
            dpkg_query=object(),
            systemctl=object(),
        )
        provenance = {
            "armed_sha256": "1" * 64,
            "controller_sha256": "2" * 64,
            "deinstall": b"admitted raw bytes",
            "intent_sha256": "3" * 64,
            "primary_failure_sha256": "4" * 64,
            "result_sha256": "5" * 64,
        }
        controller = types.SimpleNamespace(
            BASE_ENVIRONMENT={},
            QUARANTINE_SERVICE_STATES=(
                executor.REMOTE_QUARANTINE_SERVICE_STATES
            ),
            QUERY_ARGV=("/usr/bin/dpkg-query",),
            Runtime=types.SimpleNamespace(open=lambda: runtime),
            capture_admin_tree=lambda: {"sha256": "a" * 64},
            capture_presenter_snapshot=lambda _paths: {
                "path_count": 17_354,
                "snapshot_sha256": validator.PATH_SNAPSHOT_SHA256,
            },
            classify_dpkg_state=lambda *_args: "repaired",
            load_presenter_paths=lambda: (),
            probe_locks=lambda: [],
            process_snapshot=lambda: [],
            read_status_pair=lambda: (b"status", b"status-old"),
            require_clean_command=lambda *_args, **_kwargs: None,
            run_pinned=lambda *_args, **_kwargs: types.SimpleNamespace(
                stdout=b"query"
            ),
            verify_exact_policy=lambda: {"source": {}, "target": {}},
            verify_failure_provenance=lambda: provenance,
            verify_quarantine_services=lambda *_args, **_kwargs: (
                executor.REMOTE_QUARANTINE_SERVICE_STATES
            ),
        )
        result = validator.validate_live_quarantine(
            controller,
            expected_admin_sha256="a" * 64,
        )
        self.assertNotIn("deinstall", result["failure_provenance"])
        validator.canonical_bytes(result)
        runtime.close.assert_called_once()


# @ref LLP 0151#routine-successor-transaction-binding — Adversarial fixtures
# prove exact source/transport graphs, fresh ledgers, and terminal no-retry.
# @ref LLP 0151#human-stop-boundary — The fixture substitutes every SSH call
# and contains no fleet, presenter, finalization, or device operation.
if __name__ == "__main__":
    unittest.main(verbosity=2)
