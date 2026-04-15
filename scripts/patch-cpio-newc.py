#!/usr/bin/env python3
# @ref LLP 0099#offline-init_boot-property-only-probe-prep — property-only Nothing init_boot probes must preserve stock special files and metadata while leaving /init untouched
"""Rewrite existing members inside a newc/crc cpio archive without unpacking it.

This preserves entry order and metadata for untouched members, including special
files such as device nodes that are awkward to round-trip as an unprivileged
user.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path


FIELD_NAMES = (
    "ino",
    "mode",
    "uid",
    "gid",
    "nlink",
    "mtime",
    "filesize",
    "devmajor",
    "devminor",
    "rdevmajor",
    "rdevminor",
    "namesize",
    "check",
)


def align4(value: int) -> int:
    return (value + 3) & ~3


def crc32_sum(data: bytes) -> int:
    return sum(data) & 0xFFFFFFFF


@dataclass
class CpioEntry:
    magic: bytes
    fields: dict[str, int]
    name: str
    data: bytes


def parse_archive(path: Path) -> list[CpioEntry]:
    blob = path.read_bytes()
    entries: list[CpioEntry] = []
    offset = 0

    while True:
        if offset + 110 > len(blob):
            raise ValueError(f"truncated cpio header at offset {offset}")

        header = blob[offset : offset + 110]
        magic = header[:6]
        if magic not in (b"070701", b"070702"):
            raise ValueError(f"unsupported cpio magic {magic!r} at offset {offset}")

        values = [
            int(header[6 + i * 8 : 14 + i * 8], 16)
            for i in range(len(FIELD_NAMES))
        ]
        fields = dict(zip(FIELD_NAMES, values))
        offset += 110

        namesize = fields["namesize"]
        if offset + namesize > len(blob):
            raise ValueError(f"truncated cpio filename at offset {offset}")
        name_bytes = blob[offset : offset + namesize]
        name = name_bytes[:-1].decode("utf-8", "surrogateescape")
        offset += namesize
        offset = align4(offset)

        filesize = fields["filesize"]
        if offset + filesize > len(blob):
            raise ValueError(f"truncated cpio payload for {name} at offset {offset}")
        data = blob[offset : offset + filesize]
        offset += filesize
        offset = align4(offset)

        entries.append(CpioEntry(magic=magic, fields=fields, name=name, data=data))
        if name == "TRAILER!!!":
            break

    return entries


def build_archive(entries: list[CpioEntry], replacements: dict[str, bytes]) -> bytes:
    out = bytearray()
    replaced = set()

    for entry in entries:
        data = entry.data
        fields = dict(entry.fields)

        if entry.name in replacements:
            data = replacements[entry.name]
            fields["filesize"] = len(data)
            if entry.magic == b"070702":
                fields["check"] = crc32_sum(data)
            replaced.add(entry.name)

        header = entry.magic.decode("ascii") + "".join(
            f"{fields[name]:08x}" for name in FIELD_NAMES
        )
        name_bytes = entry.name.encode("utf-8", "surrogateescape") + b"\0"

        out.extend(header.encode("ascii"))
        out.extend(name_bytes)
        out.extend(b"\0" * (align4(len(out)) - len(out)))
        out.extend(data)
        out.extend(b"\0" * (align4(len(out)) - len(out)))

    missing = sorted(set(replacements) - replaced)
    if missing:
        joined = ", ".join(missing)
        raise ValueError(f"replacement target(s) not found in archive: {joined}")

    return bytes(out)


def parse_replace_arg(raw: str) -> tuple[str, Path]:
    if "=" not in raw:
        raise argparse.ArgumentTypeError(
            f"expected MEMBER=FILE syntax for --replace, got: {raw}"
        )
    member, file_path = raw.split("=", 1)
    return member, Path(file_path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument(
        "--replace",
        action="append",
        default=[],
        type=parse_replace_arg,
        metavar="MEMBER=FILE",
        help="replace an existing archive member with the contents of FILE",
    )
    args = parser.parse_args()

    replacements = {}
    for member, file_path in args.replace:
        replacements[member] = file_path.read_bytes()

    archive = parse_archive(args.input)
    rebuilt = build_archive(archive, replacements)
    args.output.write_bytes(rebuilt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
