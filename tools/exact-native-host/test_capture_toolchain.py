#!/usr/bin/env python3
"""Host fixtures for the LLP 0143 native-toolchain capture."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent
TOOL = ROOT / "capture_toolchain.py"
TOOL_SPEC = importlib.util.spec_from_file_location("llp0143_capture_toolchain_test", TOOL)
assert TOOL_SPEC is not None and TOOL_SPEC.loader is not None
capture_toolchain = importlib.util.module_from_spec(TOOL_SPEC)
TOOL_SPEC.loader.exec_module(capture_toolchain)
REQUIRED_ROLES = (
    "archiver",
    "c_compiler",
    "cargo",
    "cxx_compiler",
    "linker",
    "ranlib",
    "rustc",
)


def canonical_bytes(value: Any) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        + "\n"
    ).encode("utf-8")


class CaptureToolchainTests(unittest.TestCase):
    def run_tool(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(TOOL), *arguments],
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

    def write_spec(
        self,
        path: Path,
        *,
        roots: list[dict[str, str]],
        tool_path: Path,
        native_link_inputs: list[str],
        allowed_cross_root_symlinks: list[dict[str, str]] | None = None,
    ) -> None:
        tools = []
        for role in REQUIRED_ROLES:
            declared_path = tool_path
            if role == "cxx_compiler" and (tool_path.parent / "fixture-link").exists():
                declared_path = tool_path.parent / "fixture-link"
            tools.append(
                {
                    "name": role,
                    "path": str(declared_path),
                    "version_args": [],
                }
            )
        path.write_bytes(
            canonical_bytes(
                {
                    "allowed_cross_root_symlinks": (
                        allowed_cross_root_symlinks
                        if allowed_cross_root_symlinks is not None
                        else []
                    ),
                    "deployment_target": "fixture-deployment",
                    "format": "exact-native-toolchain-capture-spec-v1",
                    "host_id": "fixture-host",
                    "native_link_inputs": native_link_inputs,
                    "roots": roots,
                    "target_triple": "fixture-target",
                    "tools": tools,
                }
            )
        )

    def make_fixture(self, temporary: Path) -> tuple[Path, Path, Path, Path]:
        temporary = temporary.resolve()
        toolchain = temporary / "toolchain"
        binary = toolchain / "bin" / "fixture-tool"
        binary.parent.mkdir(parents=True)
        toolchain = toolchain.resolve(strict=True)
        binary = toolchain / "bin" / "fixture-tool"
        binary.write_text("#!/bin/sh\nprintf 'fixture 1.0\\n'\n", encoding="ascii")
        binary.chmod(0o755)
        (toolchain / "include").mkdir()
        (toolchain / "include" / "fixture.h").write_text("fixture\n", encoding="ascii")
        os.symlink("fixture-tool", toolchain / "bin" / "fixture-link")
        version = toolchain / "lib" / "versions" / "v1"
        version.mkdir(parents=True)
        (version / "libfixture.so").write_bytes(b"fixture-library\n")
        os.symlink("v1", version.parent / "current")
        os.symlink(
            "versions/current/libfixture.so",
            toolchain / "lib" / "libfixture.so",
        )
        spec = temporary / "spec.json"
        self.write_spec(
            spec,
            roots=[{"name": "toolchain", "path": str(toolchain)}],
            tool_path=binary,
            native_link_inputs=["toolchain:lib/libfixture.so"],
        )
        host = temporary / "host.v1.json"
        cas = temporary / "cas"
        return spec, host, cas, binary

    def capture_fixture(
        self, temporary: Path
    ) -> tuple[Path, Path, Path, Path, subprocess.CompletedProcess[str]]:
        spec, host, cas, binary = self.make_fixture(temporary)
        capture = self.run_tool(
            "capture",
            "--spec",
            str(spec),
            "--host-manifest",
            str(host),
            "--cas-root",
            str(cas),
        )
        return spec, host, cas, binary, capture

    def test_capture_then_verify_binds_roots_tools_and_explicit_link_chain(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            spec, host, cas, _, capture = self.capture_fixture(Path(directory))
            self.assertEqual(capture.returncode, 0, capture.stdout + capture.stderr)
            self.assertIn("native_toolchain_capture=PASS", capture.stdout)
            manifest = json.loads(host.read_text(encoding="utf-8"))
            self.assertEqual(
                manifest["roots"],
                {"toolchain": str(Path(directory).resolve() / "toolchain")},
            )
            self.assertEqual(
                [item["name"] for item in manifest["tools"]],
                list(REQUIRED_ROLES),
            )
            self.assertEqual(
                [
                    identity["entry"]
                    for identity in manifest["native_link_inputs"][0]["identities"]
                ],
                [
                    "toolchain:lib/libfixture.so",
                    "toolchain:lib/versions/current",
                    "toolchain:lib/versions/v1/libfixture.so",
                ],
            )
            cxx = next(item for item in manifest["tools"] if item["name"] == "cxx_compiler")
            self.assertEqual(cxx["declared_entry"], "toolchain:bin/fixture-link")
            self.assertEqual(cxx["resolved_entry"], "toolchain:bin/fixture-tool")
            verify = self.run_tool(
                "verify",
                "--spec",
                str(spec),
                "--host-manifest",
                str(host),
                "--cas-root",
                str(cas),
            )
            self.assertEqual(verify.returncode, 0, verify.stdout + verify.stderr)
            self.assertIn("native_toolchain_verify=PASS", verify.stdout)

    def test_transfer_verifier_reconstructs_symlinks_without_remote_roots(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory)
            spec, host, cas, _, capture = self.capture_fixture(temporary)
            self.assertEqual(capture.returncode, 0, capture.stdout + capture.stderr)
            shutil.rmtree(temporary / "toolchain")

            program_sha256 = hashlib.sha256(TOOL.read_bytes()).hexdigest()
            admitted, _, _, _ = capture_toolchain.validate_capture_artifacts(
                spec,
                host,
                cas,
                expected_capture_program_sha256=program_sha256,
                require_physical_roots=False,
            )
            self.assertEqual(admitted["host_id"], "fixture-host")

            manifest = json.loads(host.read_text(encoding="utf-8"))
            closure_digest = manifest["closure"]["sha256"]
            closure_path = (
                cas
                / "native-toolchain"
                / "sha256"
                / closure_digest
                / "manifest.v1.json"
            )
            closure = json.loads(closure_path.read_text(encoding="utf-8"))
            link = next(
                entry
                for entry in closure["entries"]
                if entry["root"] == "toolchain"
                and entry["path"] == "lib/libfixture.so"
            )
            link["target"] = "../../../../outside"
            tampered_bytes = canonical_bytes(closure)
            tampered_digest = hashlib.sha256(tampered_bytes).hexdigest()
            tampered_path = (
                cas
                / "native-toolchain"
                / "sha256"
                / tampered_digest
                / "manifest.v1.json"
            )
            tampered_path.parent.mkdir(parents=True)
            tampered_path.write_bytes(tampered_bytes)
            manifest["closure"] = {
                "byte_size": len(tampered_bytes),
                "format": "exact-native-toolchain-closure-v1",
                "sha256": tampered_digest,
                "storage_pointer": (
                    f"cas://native-toolchain/sha256/{tampered_digest}"
                ),
            }
            host.write_bytes(canonical_bytes(manifest))
            with self.assertRaisesRegex(
                capture_toolchain.CaptureError, "escapes declared roots"
            ):
                capture_toolchain.validate_capture_artifacts(
                    spec,
                    host,
                    cas,
                    expected_capture_program_sha256=program_sha256,
                    require_physical_roots=False,
                )

    def test_checked_macos_spec_includes_metalkit_link_input(self) -> None:
        spec = capture_toolchain.parse_spec(
            ROOT
            / "native-toolchain-specs"
            / "m5-macbook-pro-aarch64-apple-darwin.v1.json"
        )
        self.assertIn(
            "macos_sdk:System/Library/Frameworks/MetalKit.framework/MetalKit.tbd",
            spec["native_link_inputs"],
        )

    def test_mutated_tool_is_rejected_without_mutating_real_cas(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory)
            spec, host, cas, binary, capture = self.capture_fixture(temporary)
            self.assertEqual(capture.returncode, 0, capture.stdout + capture.stderr)
            before = sorted(path.relative_to(cas) for path in cas.rglob("*"))
            binary.write_text("#!/bin/sh\nprintf 'fixture 2.0\\n'\n", encoding="ascii")
            binary.chmod(0o755)
            verify = self.run_tool(
                "verify",
                "--spec",
                str(spec),
                "--host-manifest",
                str(host),
                "--cas-root",
                str(cas),
            )
            self.assertEqual(verify.returncode, 2)
            self.assertIn("differs from the approved host manifest", verify.stdout)
            self.assertEqual(before, sorted(path.relative_to(cas) for path in cas.rglob("*")))

    def test_absolute_symlink_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            spec, host, cas, _ = self.make_fixture(Path(directory))
            toolchain = spec.parent / "toolchain"
            os.symlink("/etc/passwd", toolchain / "escape")
            result = self.run_tool(
                "capture",
                "--spec",
                str(spec),
                "--host-manifest",
                str(host),
                "--cas-root",
                str(cas),
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("absolute target is forbidden", result.stdout)

    def test_cross_root_symlink_requires_exact_allowlist(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory).resolve()
            spec, host, cas, binary = self.make_fixture(temporary)
            second = temporary / "second"
            second.mkdir()
            (second / "libcross.so").write_bytes(b"cross\n")
            os.symlink("../../second/libcross.so", temporary / "toolchain/lib/cross.so")
            value = json.loads(spec.read_text(encoding="utf-8"))
            value["roots"].append({"name": "second", "path": str(second)})
            value["native_link_inputs"].append("toolchain:lib/cross.so")
            value["native_link_inputs"].sort()
            spec.write_bytes(canonical_bytes(value))
            denied = self.run_tool(
                "capture",
                "--spec",
                str(spec),
                "--host-manifest",
                str(host),
                "--cas-root",
                str(cas),
            )
            self.assertEqual(denied.returncode, 2)
            self.assertIn("allowed_cross_root_symlinks differs", denied.stdout)
            value["allowed_cross_root_symlinks"] = [
                {
                    "destination": "second:libcross.so",
                    "source": "toolchain:lib/cross.so",
                    "target": "../../second/libcross.so",
                }
            ]
            spec.write_bytes(canonical_bytes(value))
            admitted = self.run_tool(
                "capture",
                "--spec",
                str(spec),
                "--host-manifest",
                str(host),
                "--cas-root",
                str(cas),
            )
            self.assertEqual(admitted.returncode, 0, admitted.stdout + admitted.stderr)

    def test_leave_and_return_symlink_requires_exact_allowlist(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory).resolve()
            spec, host, cas, _ = self.make_fixture(temporary)
            os.symlink(
                "../../toolchain/lib/versions/v1/libfixture.so",
                temporary / "toolchain/lib/leave.so",
            )
            value = json.loads(spec.read_text(encoding="utf-8"))
            value["native_link_inputs"].append("toolchain:lib/leave.so")
            value["native_link_inputs"].sort()
            spec.write_bytes(canonical_bytes(value))
            denied = self.run_tool(
                "capture",
                "--spec",
                str(spec),
                "--host-manifest",
                str(host),
                "--cas-root",
                str(cas),
            )
            self.assertEqual(denied.returncode, 2)
            self.assertIn("allowed_cross_root_symlinks differs", denied.stdout)
            value["allowed_cross_root_symlinks"] = [
                {
                    "destination": "toolchain:lib/versions/v1/libfixture.so",
                    "source": "toolchain:lib/leave.so",
                    "target": "../../toolchain/lib/versions/v1/libfixture.so",
                }
            ]
            spec.write_bytes(canonical_bytes(value))
            admitted = self.run_tool(
                "capture",
                "--spec",
                str(spec),
                "--host-manifest",
                str(host),
                "--cas-root",
                str(cas),
            )
            self.assertEqual(admitted.returncode, 0, admitted.stdout + admitted.stderr)

    def test_symlink_cycle_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            spec, host, cas, _ = self.make_fixture(Path(directory))
            toolchain = spec.parent / "toolchain"
            os.symlink("cycle-b", toolchain / "cycle-a")
            os.symlink("cycle-a", toolchain / "cycle-b")
            result = self.run_tool(
                "capture",
                "--spec",
                str(spec),
                "--host-manifest",
                str(host),
                "--cas-root",
                str(cas),
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("symlink cycle", result.stdout)

    def test_overlapping_roots_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            spec, host, cas, _ = self.make_fixture(Path(directory))
            value = json.loads(spec.read_text(encoding="utf-8"))
            value["roots"].append(
                {
                    "name": "nested",
                    "path": str(spec.parent / "toolchain/lib"),
                }
            )
            spec.write_bytes(canonical_bytes(value))
            result = self.run_tool(
                "capture",
                "--spec",
                str(spec),
                "--host-manifest",
                str(host),
                "--cas-root",
                str(cas),
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("roots overlap", result.stdout)

    def test_required_tool_role_schema_is_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            spec, host, cas, _ = self.make_fixture(Path(directory))
            value = json.loads(spec.read_text(encoding="utf-8"))
            value["tools"] = value["tools"][:-1]
            spec.write_bytes(canonical_bytes(value))
            missing = self.run_tool(
                "capture",
                "--spec",
                str(spec),
                "--host-manifest",
                str(host),
                "--cas-root",
                str(cas),
            )
            self.assertEqual(missing.returncode, 2)
            self.assertIn("roles must contain exactly", missing.stdout)
            value["tools"].append(
                {
                    "name": "shell",
                    "path": value["tools"][0]["path"],
                    "version_args": [],
                }
            )
            spec.write_bytes(canonical_bytes(value))
            unknown = self.run_tool(
                "capture",
                "--spec",
                str(spec),
                "--host-manifest",
                str(host),
                "--cas-root",
                str(cas),
            )
            self.assertEqual(unknown.returncode, 2)
            self.assertIn("unknown tool role", unknown.stdout)

    def test_declared_tool_entry_must_be_manifested(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            spec, host, cas, _ = self.make_fixture(Path(directory))
            outside = Path(directory) / "outside"
            outside.write_text("#!/bin/sh\nexit 0\n", encoding="ascii")
            outside.chmod(0o755)
            value = json.loads(spec.read_text(encoding="utf-8"))
            value["tools"][0]["path"] = str(outside)
            spec.write_bytes(canonical_bytes(value))
            result = self.run_tool(
                "capture",
                "--spec",
                str(spec),
                "--host-manifest",
                str(host),
                "--cas-root",
                str(cas),
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("declared entry is not manifested", result.stdout)

    def test_native_link_inputs_are_explicit_sorted_and_regular_resolving(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            spec, host, cas, _ = self.make_fixture(Path(directory))
            value = json.loads(spec.read_text(encoding="utf-8"))
            value["native_link_inputs"] = [
                "toolchain:lib/libfixture.so",
                "toolchain:include/fixture.h",
            ]
            spec.write_bytes(canonical_bytes(value))
            unsorted = self.run_tool(
                "capture",
                "--spec",
                str(spec),
                "--host-manifest",
                str(host),
                "--cas-root",
                str(cas),
            )
            self.assertEqual(unsorted.returncode, 2)
            self.assertIn("must be sorted and unique", unsorted.stdout)
            value["native_link_inputs"] = ["toolchain:include"]
            spec.write_bytes(canonical_bytes(value))
            directory_input = self.run_tool(
                "capture",
                "--spec",
                str(spec),
                "--host-manifest",
                str(host),
                "--cas-root",
                str(cas),
            )
            self.assertEqual(directory_input.returncode, 2)
            self.assertIn("expected regular file or symlink", directory_input.stdout)

    def test_spec_output_and_cas_must_be_outside_captured_roots(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory)
            spec, host, cas, _ = self.make_fixture(temporary)
            toolchain = spec.parent / "toolchain"
            for label, spec_path, output_path, cas_path in (
                ("host manifest output", spec, toolchain / "host.json", cas),
                ("CAS root", spec, host, toolchain / "cas"),
            ):
                result = self.run_tool(
                    "capture",
                    "--spec",
                    str(spec_path),
                    "--host-manifest",
                    str(output_path),
                    "--cas-root",
                    str(cas_path),
                )
                self.assertEqual(result.returncode, 2)
                self.assertIn(f"{label} is inside captured root", result.stdout)
            inside_spec = toolchain / "spec.json"
            inside_spec.write_bytes(spec.read_bytes())
            result = self.run_tool(
                "capture",
                "--spec",
                str(inside_spec),
                "--host-manifest",
                str(host),
                "--cas-root",
                str(cas),
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("capture spec is inside captured root", result.stdout)

    def test_verify_rejects_host_and_cas_inside_captured_roots(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory)
            spec, host, cas, _, capture = self.capture_fixture(temporary)
            self.assertEqual(capture.returncode, 0, capture.stdout + capture.stderr)
            toolchain = spec.parent / "toolchain"
            inside_host = toolchain / "host.json"
            inside_host.write_bytes(host.read_bytes())
            host_result = self.run_tool(
                "verify",
                "--spec",
                str(spec),
                "--host-manifest",
                str(inside_host),
                "--cas-root",
                str(cas),
            )
            self.assertEqual(host_result.returncode, 2)
            self.assertIn("host manifest output is inside captured root", host_result.stdout)
            inside_cas = toolchain / "cas"
            shutil.copytree(cas, inside_cas)
            cas_result = self.run_tool(
                "verify",
                "--spec",
                str(spec),
                "--host-manifest",
                str(host),
                "--cas-root",
                str(inside_cas),
            )
            self.assertEqual(cas_result.returncode, 2)
            self.assertIn("CAS root is inside captured root", cas_result.stdout)

    def test_verify_rejects_unknown_host_field_and_pointer_digest_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory)
            spec, host, cas, _, capture = self.capture_fixture(temporary)
            self.assertEqual(capture.returncode, 0, capture.stdout + capture.stderr)
            original = json.loads(host.read_text(encoding="utf-8"))
            unknown = dict(original)
            unknown["ambient"] = True
            host.write_bytes(canonical_bytes(unknown))
            result = self.run_tool(
                "verify",
                "--spec",
                str(spec),
                "--host-manifest",
                str(host),
                "--cas-root",
                str(cas),
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("missing or unknown field", result.stdout)
            mismatched = dict(original)
            mismatched["closure"] = dict(original["closure"])
            mismatched["closure"][
                "storage_pointer"
            ] = "cas://native-toolchain/sha256/" + ("0" * 64)
            host.write_bytes(canonical_bytes(mismatched))
            result = self.run_tool(
                "verify",
                "--spec",
                str(spec),
                "--host-manifest",
                str(host),
                "--cas-root",
                str(cas),
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("pointer digest differs", result.stdout)

    def test_verify_rejects_unknown_closure_field_even_when_rehashed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory)
            spec, host, cas, _, capture = self.capture_fixture(temporary)
            self.assertEqual(capture.returncode, 0, capture.stdout + capture.stderr)
            manifest = json.loads(host.read_text(encoding="utf-8"))
            old_digest = manifest["closure"]["sha256"]
            old_closure = (
                cas
                / "native-toolchain"
                / "sha256"
                / old_digest
                / "manifest.v1.json"
            )
            closure = json.loads(old_closure.read_text(encoding="utf-8"))
            closure["ambient"] = True
            closure_bytes = canonical_bytes(closure)
            digest = hashlib.sha256(closure_bytes).hexdigest()
            new_closure = (
                cas
                / "native-toolchain"
                / "sha256"
                / digest
                / "manifest.v1.json"
            )
            new_closure.parent.mkdir(parents=True)
            new_closure.write_bytes(closure_bytes)
            manifest["closure"].update(
                {
                    "byte_size": len(closure_bytes),
                    "sha256": digest,
                    "storage_pointer": f"cas://native-toolchain/sha256/{digest}",
                }
            )
            host.write_bytes(canonical_bytes(manifest))
            result = self.run_tool(
                "verify",
                "--spec",
                str(spec),
                "--host-manifest",
                str(host),
                "--cas-root",
                str(cas),
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("closure manifest: missing or unknown field", result.stdout)

    def test_single_regular_file_may_be_a_declared_root(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory).resolve()
            binary = temporary / "fixture-tool"
            binary.write_text("#!/bin/sh\nprintf 'fixture 1.0\\n'\n", encoding="ascii")
            binary.chmod(0o755)
            spec = temporary / "spec.json"
            self.write_spec(
                spec,
                roots=[{"name": "single_tool", "path": str(binary)}],
                tool_path=binary,
                native_link_inputs=["single_tool:."],
            )
            result = self.run_tool(
                "capture",
                "--spec",
                str(spec),
                "--host-manifest",
                str(temporary / "host.v1.json"),
                "--cas-root",
                str(temporary / "cas"),
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_io_failure_is_reported_without_traceback(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory)
            spec, _, cas, _ = self.make_fixture(temporary)
            parent_file = temporary / "not-a-directory"
            parent_file.write_bytes(b"x")
            result = self.run_tool(
                "capture",
                "--spec",
                str(spec),
                "--host-manifest",
                str(parent_file / "host.json"),
                "--cas-root",
                str(cas),
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("native_toolchain_capture=FAIL", result.stdout)
            self.assertNotIn("Traceback", result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
