#!/usr/bin/env python3
"""Negative command-contract fixtures for the acquisition rustc wrapper."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent
WRAPPER = ROOT / "rustc_query_wrapper.py"


class RustcQueryWrapperTests(unittest.TestCase):
    def fake_rustc(self, root: Path) -> Path:
        executable = root / "rustc"
        executable.write_text(
            "#!/bin/sh\nprintf '%s\\n' \"$*\"\n",
            encoding="ascii",
        )
        executable.chmod(0o755)
        return executable

    def run_wrapper(self, rustc: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(WRAPPER), str(rustc), *arguments],
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        )

    def test_version_and_print_queries_are_admitted(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            rustc = self.fake_rustc(Path(directory))
            version = self.run_wrapper(rustc, "-vV")
            self.assertEqual(version.returncode, 0, version.stderr)
            self.assertEqual(version.stdout, "-vV\n")
            target = self.run_wrapper(
                rustc,
                "--target",
                "x86_64-unknown-linux-gnu",
                "--print=cfg",
            )
            self.assertEqual(target.returncode, 0, target.stderr)
            cargo_target_query = self.run_wrapper(
                rustc,
                "-",
                "--crate-name",
                "___",
                "--print=file-names",
                "--crate-type",
                "bin",
                "--crate-type",
                "rlib",
                "--print=sysroot",
                "--print=split-debuginfo",
                "--print=crate-name",
                "--print=cfg",
                "-Wwarnings",
            )
            self.assertEqual(cargo_target_query.returncode, 0, cargo_target_query.stderr)

    def test_checked_wrapper_starts_with_an_empty_path(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rustc = self.fake_rustc(root)
            result = subprocess.run(
                [str(WRAPPER), str(rustc), "-vV"],
                check=False,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env={
                    "HOME": str(root),
                    "LANG": "C",
                    "LC_ALL": "C",
                    "PATH": "",
                    "TZ": "UTC",
                },
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, "-vV\n")

    def test_compile_shaped_queries_are_denied(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            rustc = self.fake_rustc(Path(directory))
            for arguments in (
                ("source.rs",),
                ("-", "--crate-name", "probe", "--print=file-names"),
                ("-", "--print=file-names"),
                ("-", "--crate-name", "___", "--print=link-args"),
                ("--emit=metadata", "source.rs"),
                ("--crate-type", "bin", "--print", "cfg"),
                ("--out-dir", "/tmp/output", "--print", "cfg"),
            ):
                with self.subTest(arguments=arguments):
                    result = self.run_wrapper(rustc, *arguments)
                    self.assertEqual(result.returncode, 86)
                    self.assertIn("RUSTC_QUERY_DENIED", result.stderr)


if __name__ == "__main__":
    unittest.main()
