#!/usr/bin/env python3
"""Verify that the FocalTech runtime allowlist and load-order file agree."""

# @ref LLP 0137#stock-kmi-kernel-module-contract — Runtime and staged module
# sets must remain an exact, explicit union at the image boundary.

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from pathlib import Path


ARRAY_RE = re.compile(
    r"static const struct expose_touch_module g_focaltech_touch_modules\[\]\s*=\s*\{"
    r"(?P<body>.*?)^\};",
    re.MULTILINE | re.DOTALL,
)
ENTRY_RE = re.compile(
    r'\{\s*"(?P<filename>[^"]+)"\s*,\s*"(?P<module_name>[^"]+)"\s*,'
    r'\s*"(?P<sysfs_path>[^"]+)"\s*\}\s*,?'
)
FILENAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*\.ko\Z")
MODULE_NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_]*\Z")


@dataclass(frozen=True)
class TouchModule:
    filename: str
    module_name: str
    sysfs_path: str


def parse_loader_allowlist(path: Path) -> tuple[TouchModule, ...]:
    source = path.read_text(encoding="utf-8")
    array = ARRAY_RE.search(source)
    if array is None:
        raise ValueError("FocalTech touch-module allowlist is missing")
    body = array.group("body")
    modules: list[TouchModule] = []
    cursor = 0
    for match in ENTRY_RE.finditer(body):
        if body[cursor : match.start()].strip():
            raise ValueError("FocalTech touch-module allowlist has unparsed content")
        module = TouchModule(**match.groupdict())
        if FILENAME_RE.fullmatch(module.filename) is None:
            raise ValueError(f"invalid FocalTech module filename: {module.filename}")
        if MODULE_NAME_RE.fullmatch(module.module_name) is None:
            raise ValueError(f"invalid FocalTech kernel module name: {module.module_name}")
        if module.sysfs_path != f"/sys/module/{module.module_name}":
            raise ValueError(
                f"FocalTech sysfs path disagrees with module name: {module.filename}"
            )
        modules.append(module)
        cursor = match.end()
    if body[cursor:].strip():
        raise ValueError("FocalTech touch-module allowlist has trailing content")
    if not modules:
        raise ValueError("FocalTech touch-module allowlist is empty")
    for label, values in (
        ("filename", [module.filename for module in modules]),
        ("module name", [module.module_name for module in modules]),
        ("sysfs path", [module.sysfs_path for module in modules]),
    ):
        if len(values) != len(set(values)):
            raise ValueError(f"FocalTech touch-module allowlist repeats a {label}")
    return tuple(modules)


def parse_load_order(path: Path) -> tuple[str, ...]:
    data = path.read_bytes()
    if not data or not data.endswith(b"\n") or b"\x00" in data:
        raise ValueError("FocalTech load order must be nonempty, NUL-free, and newline-terminated")
    try:
        lines = data.decode("ascii").splitlines()
    except UnicodeDecodeError as error:
        raise ValueError("FocalTech load order must be ASCII") from error
    if any(FILENAME_RE.fullmatch(line) is None for line in lines):
        raise ValueError("FocalTech load order contains a malformed filename")
    if len(lines) != len(set(lines)):
        raise ValueError("FocalTech load order repeats a module")
    return tuple(lines)


def verify_loader_and_load_order(source_path: Path, load_order_path: Path) -> tuple[str, ...]:
    allowed = tuple(module.filename for module in parse_loader_allowlist(source_path))
    ordered = parse_load_order(load_order_path)
    if len(allowed) != len(ordered) or set(allowed) != set(ordered):
        raise ValueError(
            "compiled FocalTech allowlist and runtime load order name different modules"
        )
    return ordered


def verify_staged_touch_modules(
    staged_directory: Path,
    ordered: tuple[str, ...],
    *,
    ignored: frozenset[str] = frozenset(),
) -> None:
    staged: list[str] = []
    for path in staged_directory.iterdir():
        if path.name in ignored:
            continue
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"touch staging contains a non-regular file: {path.name}")
        staged.append(path.name)
    if len(staged) != len(ordered) or set(staged) != set(ordered):
        raise ValueError(
            "FocalTech loader modules differ from staged touch modules: "
            f"loader={list(ordered)!r} staged={sorted(staged)!r}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--load-order", required=True, type=Path)
    args = parser.parse_args()
    try:
        ordered = verify_loader_and_load_order(args.source, args.load_order)
    except (OSError, ValueError) as error:
        raise SystemExit(f"ERROR: {error}") from error
    for filename in ordered:
        print(filename)


if __name__ == "__main__":
    main()
