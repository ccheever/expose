#!/usr/bin/env python3
"""Validate the canonical module-list TSV consumed by noncredit_init."""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from pathlib import Path


MODULE_FILE_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.+-]{0,122}\.ko\Z")
MODULE_NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}\Z")


@dataclass(frozen=True)
class ModuleLoadEntry:
    filename: str
    module_name: str
    arguments: str


# @ref LLP 0120#d3-display-up-per-lane — Preserve module arguments verbatim.
# @ref LLP 0137#stock-kmi-kernel-module-contract — Load order and arguments are identity.
def parse_module_load_list_bytes(data: bytes, label: str) -> list[ModuleLoadEntry]:
    try:
        text = data.decode("ascii")
    except UnicodeDecodeError as error:
        raise ValueError(f"{label} must be ASCII") from error

    if not text.endswith("\n"):
        raise ValueError(f"{label} must end with a newline")

    entries: list[ModuleLoadEntry] = []
    filenames: set[str] = set()
    module_names: set[str] = set()
    for number, line in enumerate(text.splitlines(), 1):
        fields = line.split("\t")
        if len(fields) != 3:
            raise ValueError(
                f"{label}:{number} must contain exactly filename, module name, "
                "and arguments separated by two tabs"
            )
        filename, module_name, arguments = fields
        if MODULE_FILE_RE.fullmatch(filename) is None:
            raise ValueError(f"{label}:{number} has an unsupported module filename")
        if MODULE_NAME_RE.fullmatch(module_name) is None:
            raise ValueError(f"{label}:{number} has an unsupported module name")
        if filename in filenames or module_name in module_names:
            raise ValueError(f"{label}:{number} repeats a filename or module name")
        if len(arguments) > 512 or any(
            ord(character) < 0x20 or ord(character) > 0x7E
            for character in arguments
        ):
            raise ValueError(f"{label}:{number} has unsupported module arguments")
        filenames.add(filename)
        module_names.add(module_name)
        entries.append(ModuleLoadEntry(filename, module_name, arguments))

    if not 1 <= len(entries) <= 4096:
        raise ValueError(f"{label} must contain 1..4096 ordered module rows")

    return entries


def parse_module_load_list(path: Path) -> list[ModuleLoadEntry]:
    try:
        data = path.read_bytes()
    except OSError as error:
        raise ValueError(f"cannot read module list: {path}: {error}") from error
    return parse_module_load_list_bytes(data, str(path))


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
