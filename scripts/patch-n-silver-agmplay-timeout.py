#!/usr/bin/env python3
"""Patch the one proven codex287 AGM child timeout for full-song playback."""

from __future__ import annotations

import hashlib
import pathlib
import sys
from typing import NoReturn


EXPECTED_INPUT_SHA256 = (
    "fe8283f9404a5293544d5f06becda7cf1a83c5036c6801381c4db2a6fa923ab5"
)
PATCH_OFFSET = 0x1C7B8
OLD_INSTRUCTION = bytes.fromhex("04 01 80 52")  # mov w4, #8
NEW_INSTRUCTION = bytes.fromhex("c4 17 80 52")  # mov w4, #190


def die(message: str) -> NoReturn:
    raise SystemExit(f"ERROR: {message}")


def main() -> int:
    if len(sys.argv) != 3:
        die(f"usage: {sys.argv[0]} INPUT_EXPOSE_TOOL OUTPUT_EXPOSE_TOOL")

    source = pathlib.Path(sys.argv[1])
    output = pathlib.Path(sys.argv[2])
    if source.resolve() == output.resolve():
        die("input and output must be different paths")

    payload = bytearray(source.read_bytes())
    actual_sha256 = hashlib.sha256(payload).hexdigest()
    if actual_sha256 != EXPECTED_INPUT_SHA256:
        die(
            "input expose-tool SHA-256 does not match codex287: "
            f"{actual_sha256}"
        )
    if payload[PATCH_OFFSET : PATCH_OFFSET + 4] != OLD_INSTRUCTION:
        die(
            f"unexpected instruction at file offset 0x{PATCH_OFFSET:x}: "
            f"{payload[PATCH_OFFSET : PATCH_OFFSET + 4].hex()}"
        )

    # @ref LLP 0157#11-sound — keep one bounded physical-sink stream open for
    # the full piece; the former eight-second kill made audible output choppy.
    payload[PATCH_OFFSET : PATCH_OFFSET + 4] = NEW_INSTRUCTION
    output.write_bytes(payload)
    print(
        "patched_expose_tool_sha256="
        f"{hashlib.sha256(payload).hexdigest()} "
        f"offset=0x{PATCH_OFFSET:x} old_timeout_seconds=8 "
        "new_timeout_seconds=190"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
