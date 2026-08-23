#!/usr/bin/env python3
"""Deterministically disable the pre-routing DONE branch in the rung-7b gate."""

from __future__ import annotations

import argparse
import hashlib
import os
from pathlib import Path


INPUT_SHA256 = "a601f3c4cfefd6ade8a19abb6d4436bb7e5f1133162c881108dd99f00a161925"
PATCH_OFFSET = 0x36D584
EXPECTED_INSTRUCTION = bytes.fromhex("a8dd0037")  # tbnz w8, #0, done-button
REPLACEMENT_INSTRUCTION = bytes.fromhex("1f2003d5")  # nop


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    source = args.input.read_bytes()
    actual_sha256 = sha256(source)
    if actual_sha256 != INPUT_SHA256:
        raise SystemExit(
            f"refusing unexpected input: expected {INPUT_SHA256}, got {actual_sha256}"
        )
    if source[PATCH_OFFSET : PATCH_OFFSET + 4] != EXPECTED_INSTRUCTION:
        raise SystemExit("refusing unexpected DONE branch instruction")

    # This is the smallest recoverable change to the device-proven static gate:
    # the host-owned DONE hit remains visible but cannot preempt authenticated
    # Exact scroll routing. The existing bounded attended timeout still exits.
    # @ref LLP 0157#5-direct-manipulation-scroll — a completion convenience
    # must not consume the genuine drag that constitutes the physical oracle.
    patched = bytearray(source)
    patched[PATCH_OFFSET : PATCH_OFFSET + 4] = REPLACEMENT_INSTRUCTION

    descriptor = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o755)
    try:
        with os.fdopen(descriptor, "wb") as output:
            output.write(patched)
    except BaseException:
        args.output.unlink(missing_ok=True)
        raise

    print(f"input_sha256={actual_sha256}")
    print(f"patch_offset=0x{PATCH_OFFSET:x}")
    print(f"before={EXPECTED_INSTRUCTION.hex()}")
    print(f"after={REPLACEMENT_INSTRUCTION.hex()}")
    print(f"output_sha256={sha256(patched)}")


if __name__ == "__main__":
    main()
