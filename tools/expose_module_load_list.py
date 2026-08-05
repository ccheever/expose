#!/usr/bin/env python3
"""Validate the exact plain-line module-list format consumed by expose-init."""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from pathlib import Path


_MODULE_NAME = re.compile(r"[A-Za-z0-9_.+-]+\.ko")


@dataclass(frozen=True)
class ModuleLoadEntry:
    filename: str
    arguments: str


# @ref LLP 0120#d3-display-up-per-lane — Preserve module arguments verbatim.
# @ref LLP 0137#stock-kmi-kernel-module-contract — Load order and arguments are identity.
def parse_module_load_list(path: Path) -> list[ModuleLoadEntry]:
    try:
        data = path.read_bytes()
    except OSError as error:
        raise ValueError(f"cannot read module list: {path}: {error}") from error

    try:
        text = data.decode("ascii")
    except UnicodeDecodeError as error:
        raise ValueError(f"module list is not ASCII: {path}") from error

    if not text:
        raise ValueError("module list is empty")
    if not text.endswith("\n"):
        raise ValueError("module list must end with a newline")

    entries: list[ModuleLoadEntry] = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line:
            raise ValueError(f"blank module list line {number}")
        if "\t" in line or "\r" in line:
            raise ValueError(f"module list line {number} contains non-space whitespace")
        if line != line.strip(" ") or "  " in line:
            raise ValueError(f"module list line {number} is not canonically space-separated")
        if "#" in line:
            raise ValueError(f"module list line {number} contains a comment marker")
        if any(ord(character) < 0x20 or ord(character) == 0x7F for character in line):
            raise ValueError(f"module list line {number} contains a control character")

        filename, separator, arguments = line.partition(" ")
        if _MODULE_NAME.fullmatch(filename) is None or ".." in filename:
            raise ValueError(f"unsafe module filename on line {number}: {filename!r}")
        if separator and not arguments:
            raise ValueError(f"empty module arguments on line {number}")
        entries.append(ModuleLoadEntry(filename, arguments))

    return entries


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    try:
        parse_module_load_list(args.path)
    except ValueError as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
