#!/usr/bin/env python3

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path


SOURCE = Path(__file__).with_name("expose_emergency_record_reader.c")
IDENTITY = "23" * 32


class EmergencyRecordReaderTests(unittest.TestCase):
    def compile_reader(self, output: Path, device: str | None = None) -> None:
        command = [
            os.environ.get("CC", "cc"),
            "-std=c11",
            "-Wall",
            "-Wextra",
            "-Werror",
            f'-DEXPOSE_RECOVERY_RUNTIME_IDENTITY_SHA256="{IDENTITY}"',
        ]
        if device is not None:
            command.append(f'-DEXPOSE_OPEN_DEVICE_PATH="{device}"')
        command.extend([str(SOURCE), "-o", str(output)])
        subprocess.run(command, check=True, capture_output=True)

    def test_compiled_identity_is_exact(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            binary = Path(directory) / "reader"
            self.compile_reader(binary)
            result = subprocess.run(
                [str(binary), "--identity"],
                check=True,
                capture_output=True,
                text=True,
            )
        self.assertEqual(result.stdout, f"{IDENTITY}\n")
        self.assertEqual(result.stderr, "")

    def test_unpinned_identity_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            binary = Path(directory) / "reader"
            subprocess.run(
                [
                    os.environ.get("CC", "cc"),
                    "-std=c11",
                    "-Wall",
                    "-Wextra",
                    "-Werror",
                    str(SOURCE),
                    "-o",
                    str(binary),
                ],
                check=True,
                capture_output=True,
            )
            result = subprocess.run(
                [str(binary), "--identity"], capture_output=True, text=True
            )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("runtime identity is not pinned", result.stderr)

    def test_same_fd_rejects_wrong_character_device_number(self) -> None:
        status = os.stat("/dev/null")
        observed_major = os.major(status.st_rdev)
        observed_minor = os.minor(status.st_rdev)
        wrong_major = observed_major + 1 if observed_major < 4095 else observed_major - 1
        with tempfile.TemporaryDirectory() as directory:
            binary = Path(directory) / "reader"
            self.compile_reader(binary, "/dev/null")
            result = subprocess.run(
                [
                    str(binary),
                    "--device",
                    "/dev/expose-emergency-record",
                    "--major",
                    str(wrong_major),
                    "--minor",
                    str(observed_minor),
                    "--size",
                    "65536",
                ],
                capture_output=True,
            )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"evidence fd dev_t mismatch", result.stderr)
        self.assertEqual(result.stdout, b"")

    def test_same_fd_rejects_regular_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fake_device = root / "not-a-device"
            fake_device.write_bytes(b"\0" * 65536)
            binary = root / "reader"
            self.compile_reader(binary, str(fake_device))
            result = subprocess.run(
                [
                    str(binary),
                    "--device",
                    "/dev/expose-emergency-record",
                    "--major",
                    "1",
                    "--minor",
                    "0",
                    "--size",
                    "65536",
                ],
                capture_output=True,
            )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"not a character device", result.stderr)
        self.assertEqual(result.stdout, b"")

    def test_exact_character_device_that_ends_early_is_rejected(self) -> None:
        status = os.stat("/dev/null")
        with tempfile.TemporaryDirectory() as directory:
            binary = Path(directory) / "reader"
            self.compile_reader(binary, "/dev/null")
            result = subprocess.run(
                [
                    str(binary),
                    "--device",
                    "/dev/expose-emergency-record",
                    "--major",
                    str(os.major(status.st_rdev)),
                    "--minor",
                    str(os.minor(status.st_rdev)),
                    "--size",
                    "65536",
                ],
                capture_output=True,
            )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"ended early", result.stderr)
        self.assertEqual(result.stdout, b"")

    def test_argument_alias_or_noncanonical_number_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            binary = Path(directory) / "reader"
            self.compile_reader(binary)
            result = subprocess.run(
                [
                    str(binary),
                    "--device",
                    "/dev/null",
                    "--major",
                    "01",
                    "--minor",
                    "0",
                    "--size",
                    "65536",
                ],
                capture_output=True,
            )
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"")


if __name__ == "__main__":
    unittest.main()
