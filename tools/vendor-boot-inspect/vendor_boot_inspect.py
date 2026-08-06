#!/usr/bin/env python3
"""Inspect Android vendor_boot images without writing vendor artifacts by default.

The parser supports vendor boot header versions 3 and 4, gzip and LZ4
ramdisks, ``newc``/CRC cpio archives, module load lists, ``modules.dep``, and
ELF ``.modinfo`` sections.  Extraction is opt-in and intentionally refuses to
write vendor-derived files into tracked areas of this repository.

@ref LLP 0118#35-artifact-provenance-rules — vendor extraction stays local-only
@ref LLP 0137#stock-kmi-kernel-module-contract — inventory roots and load order
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import os
import re
import shlex
import struct
import sys
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any, Iterable, Sequence


VENDOR_BOOT_MAGIC = b"VNDRBOOT"
CPIO_MAGICS = (b"070701", b"070702")
GZIP_MAGIC = b"\x1f\x8b"
LZ4_LEGACY_MAGIC = b"\x02\x21\x4c\x18"
LZ4_FRAME_MAGIC = b"\x04\x22\x4d\x18"
MAX_DECOMPRESSED_BYTES = 2 * 1024 * 1024 * 1024
V4_RAMDISK_ENTRY_SIZE = 108
RAMDISK_TYPES = {0: "none", 1: "platform", 2: "recovery", 3: "dlkm"}
SAFE_COMPONENT_RE = re.compile(r"[^A-Za-z0-9_.-]+")


class InspectError(Exception):
    """A malformed or unsupported artifact was encountered."""


@dataclass(frozen=True)
class CpioEntry:
    name: str
    mode: int
    uid: int
    gid: int
    nlink: int
    mtime: int
    data: bytes
    archive_index: int

    @property
    def kind(self) -> str:
        file_type = self.mode & 0o170000
        return {
            0o040000: "directory",
            0o100000: "regular",
            0o120000: "symlink",
            0o020000: "character-device",
            0o060000: "block-device",
            0o010000: "fifo",
            0o140000: "socket",
        }.get(file_type, f"unknown-0o{file_type:o}")


def _u32(data: bytes, offset: int, label: str) -> int:
    if offset < 0 or offset + 4 > len(data):
        raise InspectError(f"truncated {label}: need four bytes at offset {offset}")
    return struct.unpack_from("<I", data, offset)[0]


def _u64(data: bytes, offset: int, label: str) -> int:
    if offset < 0 or offset + 8 > len(data):
        raise InspectError(f"truncated {label}: need eight bytes at offset {offset}")
    return struct.unpack_from("<Q", data, offset)[0]


def _slice(data: bytes, offset: int, size: int, label: str) -> bytes:
    if size == 0 and offset >= 0:
        return b""
    if offset < 0 or size < 0 or offset + size > len(data):
        raise InspectError(
            f"truncated {label}: range [{offset}, {offset + size}) exceeds "
            f"image size {len(data)}"
        )
    return data[offset : offset + size]


def _align(value: int, alignment: int) -> int:
    if alignment <= 0:
        raise InspectError(f"invalid alignment {alignment}")
    return ((value + alignment - 1) // alignment) * alignment


def _cstring(data: bytes, label: str) -> str:
    raw = data.split(b"\0", 1)[0]
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise InspectError(f"{label} is not UTF-8: {exc}") from exc


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_vendor_boot(data: bytes) -> dict[str, Any]:
    if len(data) < 12:
        raise InspectError("image is too short to contain a vendor boot header")
    if data[:8] != VENDOR_BOOT_MAGIC:
        got = data[:8].hex()
        raise InspectError(f"not an Android vendor_boot image: magic is {got}")

    version = _u32(data, 8, "header version")
    if version not in (3, 4):
        raise InspectError(
            f"unsupported vendor boot header version {version}; supported versions are 3 and 4"
        )

    minimum_header_size = 2112 if version == 3 else 2128
    if len(data) < minimum_header_size:
        raise InspectError(
            f"truncated vendor boot v{version} header: need {minimum_header_size} bytes"
        )

    page_size = _u32(data, 12, "page size")
    header_size = _u32(data, 2096, "header size")
    if header_size != minimum_header_size:
        raise InspectError(
            f"unsupported vendor boot v{version} header size {header_size}; "
            f"expected {minimum_header_size}"
        )
    if page_size < header_size or page_size % 512 != 0:
        raise InspectError(
            f"invalid vendor boot page size {page_size}; it must fit the header "
            "and be a multiple of 512"
        )

    ramdisk_size = _u32(data, 24, "vendor ramdisk size")
    dtb_size = _u32(data, 2100, "DTB size")
    ramdisk_offset = page_size
    dtb_offset = ramdisk_offset + _align(ramdisk_size, page_size)
    ramdisk_blob = _slice(data, ramdisk_offset, ramdisk_size, "vendor ramdisk")
    dtb = _slice(data, dtb_offset, dtb_size, "DTB")

    header: dict[str, Any] = {
        "version": version,
        "header_size": header_size,
        "page_size": page_size,
        "kernel_addr": _u32(data, 16, "kernel address"),
        "ramdisk_addr": _u32(data, 20, "ramdisk address"),
        "vendor_ramdisk_size": ramdisk_size,
        "cmdline": _cstring(data[28:2076], "vendor cmdline"),
        "tags_addr": _u32(data, 2076, "tags address"),
        "name": _cstring(data[2080:2096], "board name"),
        "dtb_size": dtb_size,
        "dtb_addr": _u64(data, 2104, "DTB address"),
    }
    sections: dict[str, Any] = {
        "vendor_ramdisk": {"offset": ramdisk_offset, "size": ramdisk_size},
        "dtb": {"offset": dtb_offset, "size": dtb_size, "sha256": _sha256(dtb)},
    }

    fragments: list[dict[str, Any]] = []
    bootconfig = b""
    table = b""
    if version == 3:
        if ramdisk_size:
            fragments.append(
                {
                    "index": 0,
                    "name": "vendor_ramdisk",
                    "type": "platform",
                    "type_id": 1,
                    "board_id": [0] * 16,
                    "offset": 0,
                    "size": ramdisk_size,
                    "data": ramdisk_blob,
                }
            )
    else:
        table_size = _u32(data, 2112, "vendor ramdisk table size")
        entry_count = _u32(data, 2116, "vendor ramdisk table entry count")
        entry_size = _u32(data, 2120, "vendor ramdisk table entry size")
        bootconfig_size = _u32(data, 2124, "bootconfig size")
        header.update(
            {
                "vendor_ramdisk_table_size": table_size,
                "vendor_ramdisk_table_entry_count": entry_count,
                "vendor_ramdisk_table_entry_size": entry_size,
                "bootconfig_size": bootconfig_size,
            }
        )
        if entry_count and entry_size != V4_RAMDISK_ENTRY_SIZE:
            raise InspectError(
                f"unsupported vendor ramdisk table entry size {entry_size}; "
                f"vendor boot v4 requires {V4_RAMDISK_ENTRY_SIZE}"
            )
        if table_size != entry_count * entry_size:
            raise InspectError(
                f"vendor ramdisk table size {table_size} does not equal "
                f"entry_count * entry_size ({entry_count * entry_size})"
            )
        if ramdisk_size and not entry_count:
            raise InspectError("vendor boot v4 has ramdisk bytes but no ramdisk table entries")

        table_offset = dtb_offset + _align(dtb_size, page_size)
        bootconfig_offset = table_offset + _align(table_size, page_size)
        table = _slice(data, table_offset, table_size, "vendor ramdisk table")
        bootconfig = _slice(data, bootconfig_offset, bootconfig_size, "bootconfig")
        sections["vendor_ramdisk_table"] = {
            "offset": table_offset,
            "size": table_size,
            "sha256": _sha256(table),
        }
        sections["bootconfig"] = {
            "offset": bootconfig_offset,
            "size": bootconfig_size,
            "sha256": _sha256(bootconfig),
        }

        occupied: list[tuple[int, int, int]] = []
        for index in range(entry_count):
            entry_offset = index * entry_size
            fragment_size = _u32(table, entry_offset, f"ramdisk table entry {index} size")
            fragment_offset = _u32(
                table, entry_offset + 4, f"ramdisk table entry {index} offset"
            )
            type_id = _u32(table, entry_offset + 8, f"ramdisk table entry {index} type")
            if type_id not in RAMDISK_TYPES:
                raise InspectError(
                    f"unsupported vendor ramdisk type {type_id} in table entry {index}"
                )
            name = _cstring(
                table[entry_offset + 12 : entry_offset + 44],
                f"ramdisk table entry {index} name",
            )
            board_id = list(struct.unpack_from("<16I", table, entry_offset + 44))
            fragment_data = _slice(
                ramdisk_blob,
                fragment_offset,
                fragment_size,
                f"vendor ramdisk fragment {index}",
            )
            occupied.append((fragment_offset, fragment_offset + fragment_size, index))
            fragments.append(
                {
                    "index": index,
                    "name": name or f"fragment-{index}",
                    "type": RAMDISK_TYPES[type_id],
                    "type_id": type_id,
                    "board_id": board_id,
                    "offset": fragment_offset,
                    "size": fragment_size,
                    "data": fragment_data,
                }
            )
        occupied.sort()
        for previous, current in zip(occupied, occupied[1:]):
            if previous[1] > current[0]:
                raise InspectError(
                    f"vendor ramdisk table entries {previous[2]} and {current[2]} overlap"
                )

    return {
        "header": header,
        "sections": sections,
        "ramdisk_blob": ramdisk_blob,
        "dtb": dtb,
        "table": table,
        "bootconfig": bootconfig,
        "fragments": fragments,
    }


def _rotl32(value: int, count: int) -> int:
    return ((value << count) | (value >> (32 - count))) & 0xFFFFFFFF


def xxh32(data: bytes, seed: int = 0) -> int:
    """Small XXH32 implementation for LZ4 frame checksum validation."""

    prime1 = 0x9E3779B1
    prime2 = 0x85EBCA77
    prime3 = 0xC2B2AE3D
    prime4 = 0x27D4EB2F
    prime5 = 0x165667B1

    def round_(accumulator: int, value: int) -> int:
        accumulator = (accumulator + value * prime2) & 0xFFFFFFFF
        accumulator = _rotl32(accumulator, 13)
        return (accumulator * prime1) & 0xFFFFFFFF

    offset = 0
    if len(data) >= 16:
        v1 = (seed + prime1 + prime2) & 0xFFFFFFFF
        v2 = (seed + prime2) & 0xFFFFFFFF
        v3 = seed & 0xFFFFFFFF
        v4 = (seed - prime1) & 0xFFFFFFFF
        limit = len(data) - 16
        while offset <= limit:
            v1 = round_(v1, struct.unpack_from("<I", data, offset)[0])
            v2 = round_(v2, struct.unpack_from("<I", data, offset + 4)[0])
            v3 = round_(v3, struct.unpack_from("<I", data, offset + 8)[0])
            v4 = round_(v4, struct.unpack_from("<I", data, offset + 12)[0])
            offset += 16
        result = (
            _rotl32(v1, 1) + _rotl32(v2, 7) + _rotl32(v3, 12) + _rotl32(v4, 18)
        ) & 0xFFFFFFFF
    else:
        result = (seed + prime5) & 0xFFFFFFFF
    result = (result + len(data)) & 0xFFFFFFFF
    while offset + 4 <= len(data):
        result = (
            _rotl32(
                (result + struct.unpack_from("<I", data, offset)[0] * prime3)
                & 0xFFFFFFFF,
                17,
            )
            * prime4
        ) & 0xFFFFFFFF
        offset += 4
    while offset < len(data):
        result = (_rotl32((result + data[offset] * prime5) & 0xFFFFFFFF, 11) * prime1) & 0xFFFFFFFF
        offset += 1
    result ^= result >> 15
    result = (result * prime2) & 0xFFFFFFFF
    result ^= result >> 13
    result = (result * prime3) & 0xFFFFFFFF
    result ^= result >> 16
    return result & 0xFFFFFFFF


def _lz4_length(data: bytes, offset: int, initial: int, label: str) -> tuple[int, int]:
    length = initial
    if initial != 15:
        return length, offset
    while True:
        if offset >= len(data):
            raise InspectError(f"truncated LZ4 {label} length")
        extension = data[offset]
        offset += 1
        length += extension
        if extension != 255:
            return length, offset


def decompress_lz4_block(
    data: bytes, *, history: bytes = b"", output_limit: int = MAX_DECOMPRESSED_BYTES
) -> bytes:
    output = bytearray(history)
    history_size = len(output)
    offset = 0
    while offset < len(data):
        token = data[offset]
        offset += 1
        literal_length, offset = _lz4_length(data, offset, token >> 4, "literal")
        if offset + literal_length > len(data):
            raise InspectError("truncated LZ4 literal run")
        output.extend(data[offset : offset + literal_length])
        offset += literal_length
        if len(output) - history_size > output_limit:
            raise InspectError(f"LZ4 output exceeds safety limit of {output_limit} bytes")
        if offset == len(data):
            break
        if offset + 2 > len(data):
            raise InspectError("truncated LZ4 match offset")
        match_offset = struct.unpack_from("<H", data, offset)[0]
        offset += 2
        if match_offset == 0 or match_offset > len(output):
            raise InspectError(f"invalid LZ4 match offset {match_offset}")
        match_length, offset = _lz4_length(data, offset, token & 0x0F, "match")
        match_length += 4
        if len(output) - history_size + match_length > output_limit:
            raise InspectError(f"LZ4 output exceeds safety limit of {output_limit} bytes")
        for _ in range(match_length):
            output.append(output[-match_offset])
    return bytes(output[history_size:])


def decompress_lz4_legacy(data: bytes) -> bytes:
    if not data.startswith(LZ4_LEGACY_MAGIC):
        raise InspectError("not an LZ4 legacy stream")
    offset = 4
    output = bytearray()
    block_index = 0
    while offset < len(data):
        if offset + 4 > len(data):
            raise InspectError("truncated LZ4 legacy block size")
        block_size = struct.unpack_from("<I", data, offset)[0]
        offset += 4
        if block_size == 0:
            if any(data[offset:]):
                raise InspectError("non-zero bytes follow LZ4 legacy end marker")
            break
        if block_size > 64 * 1024 * 1024:
            raise InspectError(
                f"LZ4 legacy block {block_index} has unreasonable size {block_size}"
            )
        block = _slice(data, offset, block_size, f"LZ4 legacy block {block_index}")
        offset += block_size
        remaining = MAX_DECOMPRESSED_BYTES - len(output)
        output.extend(decompress_lz4_block(block, output_limit=remaining))
        block_index += 1
    if not block_index:
        raise InspectError("LZ4 legacy stream contains no blocks")
    return bytes(output)


def decompress_lz4_frame(data: bytes) -> bytes:
    if not data.startswith(LZ4_FRAME_MAGIC):
        raise InspectError("not an LZ4 frame stream")
    if len(data) < 7:
        raise InspectError("truncated LZ4 frame header")
    offset = 4
    descriptor_start = offset
    flg = data[offset]
    bd = data[offset + 1]
    offset += 2
    if (flg >> 6) != 1:
        raise InspectError(f"unsupported LZ4 frame version {(flg >> 6) & 0x03}")
    if flg & 0x02:
        raise InspectError("LZ4 frame has a reserved FLG bit set")
    if bd & 0x8F:
        raise InspectError("LZ4 frame has reserved BD bits set")
    block_code = (bd >> 4) & 0x07
    block_maximums = {4: 64 * 1024, 5: 256 * 1024, 6: 1024 * 1024, 7: 4 * 1024 * 1024}
    if block_code not in block_maximums:
        raise InspectError(f"unsupported LZ4 frame block-size code {block_code}")
    content_size: int | None = None
    if flg & 0x08:
        content_size = _u64(data, offset, "LZ4 frame content size")
        offset += 8
    if flg & 0x01:
        raise InspectError("LZ4 frames requiring a preset dictionary are unsupported")
    if offset >= len(data):
        raise InspectError("truncated LZ4 frame header checksum")
    expected_header_checksum = data[offset]
    descriptor = data[descriptor_start:offset]
    actual_header_checksum = (xxh32(descriptor) >> 8) & 0xFF
    if expected_header_checksum != actual_header_checksum:
        raise InspectError(
            f"LZ4 frame header checksum mismatch: expected {expected_header_checksum:#x}, "
            f"computed {actual_header_checksum:#x}"
        )
    offset += 1

    independent = bool(flg & 0x20)
    block_checksum = bool(flg & 0x10)
    content_checksum = bool(flg & 0x04)
    block_maximum = block_maximums[block_code]
    output = bytearray()
    block_index = 0
    while True:
        if offset + 4 > len(data):
            raise InspectError("truncated LZ4 frame block size")
        size_word = struct.unpack_from("<I", data, offset)[0]
        offset += 4
        if size_word == 0:
            break
        uncompressed = bool(size_word & 0x80000000)
        block_size = size_word & 0x7FFFFFFF
        if block_size > block_maximum:
            raise InspectError(
                f"LZ4 frame block {block_index} size {block_size} exceeds {block_maximum}"
            )
        block = _slice(data, offset, block_size, f"LZ4 frame block {block_index}")
        offset += block_size
        if block_checksum:
            expected = _u32(data, offset, f"LZ4 frame block {block_index} checksum")
            offset += 4
            actual = xxh32(block)
            if expected != actual:
                raise InspectError(
                    f"LZ4 frame block {block_index} checksum mismatch: "
                    f"expected {expected:#x}, computed {actual:#x}"
                )
        if uncompressed:
            decoded = block
        else:
            history = b"" if independent else bytes(output[-65536:])
            decoded = decompress_lz4_block(
                block,
                history=history,
                output_limit=min(block_maximum, MAX_DECOMPRESSED_BYTES - len(output)),
            )
        output.extend(decoded)
        if len(output) > MAX_DECOMPRESSED_BYTES:
            raise InspectError(
                f"LZ4 frame output exceeds safety limit of {MAX_DECOMPRESSED_BYTES} bytes"
            )
        block_index += 1
    if content_checksum:
        expected = _u32(data, offset, "LZ4 frame content checksum")
        offset += 4
        actual = xxh32(bytes(output))
        if expected != actual:
            raise InspectError(
                f"LZ4 frame content checksum mismatch: expected {expected:#x}, "
                f"computed {actual:#x}"
            )
    if any(data[offset:]):
        raise InspectError("non-zero bytes follow the LZ4 frame")
    if content_size is not None and len(output) != content_size:
        raise InspectError(
            f"LZ4 frame content size mismatch: header says {content_size}, "
            f"decoded {len(output)}"
        )
    return bytes(output)


def decompress_ramdisk(data: bytes) -> tuple[str, bytes]:
    if data.startswith(GZIP_MAGIC):
        try:
            with gzip.GzipFile(fileobj=io.BytesIO(data)) as archive:
                decoded = archive.read(MAX_DECOMPRESSED_BYTES + 1)
        except (OSError, EOFError) as exc:
            raise InspectError(f"invalid gzip ramdisk: {exc}") from exc
        if len(decoded) > MAX_DECOMPRESSED_BYTES:
            raise InspectError(
                f"gzip output exceeds safety limit of {MAX_DECOMPRESSED_BYTES} bytes"
            )
        return "gzip", decoded
    if data.startswith(LZ4_LEGACY_MAGIC):
        return "lz4-legacy", decompress_lz4_legacy(data)
    if data.startswith(LZ4_FRAME_MAGIC):
        return "lz4-frame", decompress_lz4_frame(data)
    if data.startswith(CPIO_MAGICS):
        return "cpio-newc", data
    magic = data[:8].hex()
    raise InspectError(
        "unsupported vendor ramdisk compression: first bytes are "
        f"{magic}; supported formats are gzip, LZ4 legacy/frame, and raw newc cpio"
    )


def _parse_hex_field(header: bytes, start: int, label: str) -> int:
    raw = header[start : start + 8]
    try:
        return int(raw, 16)
    except ValueError as exc:
        raise InspectError(f"invalid newc {label} field {raw!r}") from exc


def parse_cpio(data: bytes) -> list[CpioEntry]:
    entries: list[CpioEntry] = []
    offset = 0
    archive_index = 0
    saw_trailer = False
    while True:
        while offset < len(data) and data[offset] == 0:
            offset += 1
        if offset == len(data):
            if not saw_trailer:
                raise InspectError("newc archive ended without TRAILER!!!")
            return entries
        if data[offset : offset + 6] not in CPIO_MAGICS:
            raise InspectError(
                f"unsupported cpio record magic {data[offset:offset + 6]!r} at offset {offset}"
            )
        if offset + 110 > len(data):
            raise InspectError(f"truncated newc header at offset {offset}")
        header = data[offset : offset + 110]
        magic = header[:6]
        fields = [
            _parse_hex_field(header, 6 + index * 8, label)
            for index, label in enumerate(
                [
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
                ]
            )
        ]
        (
            _ino,
            mode,
            uid,
            gid,
            nlink,
            mtime,
            file_size,
            _devmajor,
            _devminor,
            _rdevmajor,
            _rdevminor,
            name_size,
            check,
        ) = fields
        if name_size < 1:
            raise InspectError(f"newc record at offset {offset} has empty name field")
        name_start = offset + 110
        name_raw = _slice(data, name_start, name_size, "newc pathname")
        if name_raw[-1] != 0 or b"\0" in name_raw[:-1]:
            raise InspectError(f"malformed newc pathname at offset {name_start}")
        try:
            name = name_raw[:-1].decode("utf-8")
        except UnicodeDecodeError as exc:
            raise InspectError(f"newc pathname is not UTF-8 at offset {name_start}: {exc}") from exc
        data_start = _align(name_start + name_size, 4)
        payload = _slice(data, data_start, file_size, f"newc payload for {name!r}")
        offset = _align(data_start + file_size, 4)
        if magic == b"070702" and (sum(payload) & 0xFFFFFFFF) != check:
            raise InspectError(f"newc CRC mismatch for {name!r}")
        if name == "TRAILER!!!":
            if file_size:
                raise InspectError("newc TRAILER!!! record has a non-empty payload")
            saw_trailer = True
            archive_index += 1
            continue
        entries.append(CpioEntry(name, mode, uid, gid, nlink, mtime, payload, archive_index))


def _safe_archive_path(name: str) -> PurePosixPath | None:
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts:
        raise InspectError(f"unsafe cpio pathname {name!r}")
    parts = tuple(part for part in path.parts if part not in ("", "."))
    if not parts:
        return None
    return PurePosixPath(*parts)


def extract_cpio(entries: Iterable[CpioEntry], destination: Path) -> list[str]:
    warnings: list[str] = []
    destination.mkdir(parents=True, exist_ok=True)
    for entry in entries:
        relative = _safe_archive_path(entry.name)
        if relative is None:
            continue
        target = destination.joinpath(*relative.parts)
        if entry.kind == "directory":
            target.mkdir(parents=True, exist_ok=True)
        elif entry.kind == "regular":
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists() and target.is_dir():
                raise InspectError(f"cpio regular file collides with directory: {entry.name!r}")
            target.write_bytes(entry.data)
            os.chmod(target, entry.mode & 0o777)
        elif entry.kind == "symlink":
            warnings.append(
                f"did not materialize symlink {entry.name!r}; target is recorded in inventory"
            )
        else:
            warnings.append(f"did not materialize {entry.kind} {entry.name!r}")
    return warnings


def parse_elf_modinfo(data: bytes) -> tuple[dict[str, list[str]], str | None]:
    if not data.startswith(b"\x7fELF"):
        return {}, "module is not an ELF file"
    if len(data) < 16:
        return {}, "truncated ELF identification"
    elf_class = data[4]
    encoding = data[5]
    if elf_class not in (1, 2):
        return {}, f"unsupported ELF class {elf_class}"
    if encoding not in (1, 2):
        return {}, f"unsupported ELF byte order {encoding}"
    endian = "<" if encoding == 1 else ">"
    try:
        if elf_class == 1:
            if len(data) < 52:
                return {}, "truncated ELF32 header"
            shoff = struct.unpack_from(endian + "I", data, 32)[0]
            shentsize, shnum, shstrndx = struct.unpack_from(endian + "HHH", data, 46)
            expected_shentsize = 40
            offset_field, size_field, word_format = 16, 20, "I"
        else:
            if len(data) < 64:
                return {}, "truncated ELF64 header"
            shoff = struct.unpack_from(endian + "Q", data, 40)[0]
            shentsize, shnum, shstrndx = struct.unpack_from(endian + "HHH", data, 58)
            expected_shentsize = 64
            offset_field, size_field, word_format = 24, 32, "Q"
    except struct.error as exc:
        return {}, f"truncated ELF header: {exc}"
    if shnum == 0:
        return {}, "ELF extended section counts are unsupported"
    if shentsize != expected_shentsize:
        return {}, f"unexpected ELF section-header size {shentsize}"
    if shstrndx >= shnum:
        return {}, f"ELF section-name table index {shstrndx} is out of range"
    if shoff + shentsize * shnum > len(data):
        return {}, "ELF section-header table exceeds file size"

    sections: list[tuple[int, int, int]] = []
    for index in range(shnum):
        base = shoff + index * shentsize
        name_offset = struct.unpack_from(endian + "I", data, base)[0]
        section_offset = struct.unpack_from(endian + word_format, data, base + offset_field)[0]
        section_size = struct.unpack_from(endian + word_format, data, base + size_field)[0]
        if section_offset + section_size > len(data):
            return {}, f"ELF section {index} exceeds file size"
        sections.append((name_offset, section_offset, section_size))
    _, names_offset, names_size = sections[shstrndx]
    names = data[names_offset : names_offset + names_size]

    def section_name(name_offset: int) -> bytes | None:
        if name_offset >= len(names):
            return None
        end = names.find(b"\0", name_offset)
        return None if end < 0 else names[name_offset:end]

    for name_offset, section_offset, section_size in sections:
        if section_name(name_offset) != b".modinfo":
            continue
        raw = data[section_offset : section_offset + section_size]
        result: dict[str, list[str]] = {}
        for item in raw.split(b"\0"):
            if not item:
                continue
            try:
                text = item.decode("utf-8")
            except UnicodeDecodeError:
                return {}, "ELF .modinfo contains non-UTF-8 bytes"
            if "=" not in text:
                result.setdefault("_unparsed", []).append(text)
                continue
            key, value = text.split("=", 1)
            result.setdefault(key, []).append(value)
        return result, None
    return {}, None


def _read_text(entry: CpioEntry) -> str:
    try:
        return entry.data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise InspectError(f"{entry.name!r} is not UTF-8: {exc}") from exc


def _module_token(raw_line: str, source: str, line_number: int) -> str:
    try:
        words = shlex.split(raw_line, comments=True, posix=True)
    except ValueError as exc:
        raise InspectError(f"{source}:{line_number}: invalid load-list syntax: {exc}") from exc
    return words[0] if words else ""


def _module_keys(path: str, modinfo: dict[str, list[str]]) -> set[str]:
    keys = {path, path.lstrip("/"), PurePosixPath(path).name}
    name_values = modinfo.get("name", [])
    for name in name_values:
        keys.add(name)
        keys.add(name.replace("_", "-"))
        keys.add(name.replace("-", "_"))
        keys.add(name + ".ko")
        keys.add(name.replace("_", "-") + ".ko")
    return keys


def inventory_fragment(
    fragment: dict[str, Any], entries: list[CpioEntry]
) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    fragment_id = fragment["index"]
    modules: list[dict[str, Any]] = []
    for entry in entries:
        if entry.kind != "regular" or not entry.name.endswith(".ko"):
            continue
        modinfo, modinfo_error = parse_elf_modinfo(entry.data)
        depends: list[str] = []
        for value in modinfo.get("depends", []):
            depends.extend(part for part in value.split(",") if part)
        row: dict[str, Any] = {
            "fragment_index": fragment_id,
            "path": entry.name,
            "size": len(entry.data),
            "sha256": _sha256(entry.data),
            "modinfo": modinfo,
            "modinfo_dependencies": depends,
        }
        if modinfo_error:
            row["modinfo_error"] = modinfo_error
        modules.append(row)

    key_map: dict[str, list[str]] = {}
    for module in modules:
        for key in _module_keys(module["path"], module["modinfo"]):
            key_map.setdefault(key, []).append(module["path"])

    load_lists: list[dict[str, Any]] = []
    dependency_files: list[dict[str, Any]] = []
    metadata_files: list[dict[str, Any]] = []
    for entry in entries:
        basename = PurePosixPath(entry.name).name
        if entry.kind != "regular":
            continue
        if basename.startswith("modules.load"):
            rows: list[dict[str, Any]] = []
            for line_number, original in enumerate(_read_text(entry).splitlines(), 1):
                token = _module_token(original, entry.name, line_number)
                if not token:
                    continue
                lookup_keys = [token, token.lstrip("/"), PurePosixPath(token).name]
                matches: list[str] = []
                for key in lookup_keys:
                    matches.extend(key_map.get(key, []))
                matches = sorted(set(matches))
                rows.append(
                    {
                        "order": len(rows) + 1,
                        "source_line": line_number,
                        "raw": original,
                        "module": token,
                        "matches": matches,
                        "status": "found" if len(matches) == 1 else "ambiguous" if matches else "missing",
                    }
                )
            load_lists.append(
                {
                    "fragment_index": fragment_id,
                    "path": entry.name,
                    "entry_count": len(rows),
                    "entries": rows,
                }
            )
        elif basename == "modules.dep":
            rows = []
            for line_number, original in enumerate(_read_text(entry).splitlines(), 1):
                if not original.strip():
                    continue
                if ":" not in original:
                    raise InspectError(f"{entry.name}:{line_number}: modules.dep line has no colon")
                module_path, dependency_text = original.split(":", 1)
                rows.append(
                    {
                        "source_line": line_number,
                        "module": module_path.strip(),
                        "dependencies": dependency_text.split(),
                    }
                )
            dependency_files.append(
                {
                    "fragment_index": fragment_id,
                    "path": entry.name,
                    "entry_count": len(rows),
                    "entries": rows,
                }
            )
        elif basename in ("modules.alias", "modules.softdep", "modules.options"):
            text = _read_text(entry)
            metadata_files.append(
                {
                    "fragment_index": fragment_id,
                    "path": entry.name,
                    "line_count": len(text.splitlines()),
                    "sha256": _sha256(entry.data),
                }
            )

    fragment_summary = {
        "index": fragment_id,
        "name": fragment["name"],
        "type": fragment["type"],
        "type_id": fragment["type_id"],
        "board_id": fragment["board_id"],
        "offset": fragment["offset"],
        "size": fragment["size"],
        "sha256": _sha256(fragment["data"]),
        "compression": fragment["compression"],
        "decompressed_size": fragment["decompressed_size"],
        "cpio_entry_count": len(entries),
        "cpio_archive_count": max((entry.archive_index for entry in entries), default=0) + 1,
    }
    return fragment_summary, modules, load_lists, dependency_files + metadata_files


def _path_within(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def validate_output_path(path: Path) -> None:
    resolved = path.resolve()
    repository = Path(__file__).resolve().parents[2]
    if _path_within(resolved, repository) and not _path_within(
        resolved, repository / "roms-etc"
    ):
        raise InspectError(
            f"refusing to extract vendor artifacts into tracked repository area {resolved}; "
            "use roms-etc/ or a temporary directory"
        )
    if resolved.exists():
        if not resolved.is_dir():
            raise InspectError(f"output path is not a directory: {resolved}")
        if any(resolved.iterdir()):
            raise InspectError(f"output directory is not empty: {resolved}")


def _safe_component(value: str, fallback: str) -> str:
    cleaned = SAFE_COMPONENT_RE.sub("_", value).strip("._")
    return cleaned or fallback


def inspect_image(image_path: Path, output_path: Path | None = None) -> dict[str, Any]:
    try:
        data = image_path.read_bytes()
    except OSError as exc:
        raise InspectError(f"cannot read {image_path}: {exc}") from exc
    parsed = parse_vendor_boot(data)
    warnings: list[str] = []
    fragment_summaries: list[dict[str, Any]] = []
    all_modules: list[dict[str, Any]] = []
    all_load_lists: list[dict[str, Any]] = []
    all_metadata: list[dict[str, Any]] = []
    decoded: list[tuple[dict[str, Any], bytes, list[CpioEntry]]] = []

    for fragment in parsed["fragments"]:
        compression, cpio = decompress_ramdisk(fragment["data"])
        entries = parse_cpio(cpio)
        fragment["compression"] = compression
        fragment["decompressed_size"] = len(cpio)
        summary, modules, load_lists, metadata = inventory_fragment(fragment, entries)
        fragment_summaries.append(summary)
        all_modules.extend(modules)
        all_load_lists.extend(load_lists)
        all_metadata.extend(metadata)
        decoded.append((fragment, cpio, entries))

    inventory: dict[str, Any] = {
        "schema": "vendor-boot-inventory-v1",
        "image": {
            "path": str(image_path),
            "size": len(data),
            "sha256": _sha256(data),
        },
        "header": parsed["header"],
        "sections": parsed["sections"],
        "ramdisks": fragment_summaries,
        "modules": sorted(all_modules, key=lambda row: (row["fragment_index"], row["path"])),
        "load_lists": sorted(
            all_load_lists, key=lambda row: (row["fragment_index"], row["path"])
        ),
        "module_metadata": sorted(
            all_metadata, key=lambda row: (row["fragment_index"], row["path"])
        ),
        "warnings": warnings,
    }

    if output_path is not None:
        validate_output_path(output_path)
        output_path.mkdir(parents=True, exist_ok=True)
        (output_path / "vendor_ramdisk.bin").write_bytes(parsed["ramdisk_blob"])
        (output_path / "dtb").write_bytes(parsed["dtb"])
        if parsed["table"]:
            (output_path / "vendor_ramdisk_table.bin").write_bytes(parsed["table"])
        if parsed["bootconfig"]:
            (output_path / "bootconfig").write_bytes(parsed["bootconfig"])
        ramdisks_output = output_path / "ramdisks"
        for fragment, cpio, entries in decoded:
            label = _safe_component(fragment["name"], f"fragment-{fragment['index']}")
            fragment_output = ramdisks_output / f"{fragment['index']:02d}-{label}"
            fragment_output.mkdir(parents=True, exist_ok=True)
            (fragment_output / "ramdisk.compressed").write_bytes(fragment["data"])
            (fragment_output / "ramdisk.cpio").write_bytes(cpio)
            warnings.extend(extract_cpio(entries, fragment_output / "root"))
        inventory["warnings"] = warnings
        (output_path / "inventory.json").write_text(
            json.dumps(inventory, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    return inventory


def render_text(inventory: dict[str, Any], output_path: Path | None = None) -> str:
    image = inventory["image"]
    header = inventory["header"]
    lines = [
        f"image: {image['path']}",
        f"sha256: {image['sha256']}",
        f"vendor boot: v{header['version']}, page_size={header['page_size']}, "
        f"ramdisk_bytes={header['vendor_ramdisk_size']}, dtb_bytes={header['dtb_size']}",
        f"ramdisk fragments: {len(inventory['ramdisks'])}",
    ]
    for ramdisk in inventory["ramdisks"]:
        lines.append(
            f"  [{ramdisk['index']}] {ramdisk['name']} ({ramdisk['type']}): "
            f"{ramdisk['compression']}, {ramdisk['cpio_entry_count']} cpio entries"
        )
    lines.append(f"modules ({len(inventory['modules'])}):")
    for module in inventory["modules"]:
        names = module["modinfo"].get("name", [])
        name = names[0] if names else "?"
        dependencies = module["modinfo_dependencies"]
        dependency_text = ",".join(dependencies) if dependencies else "-"
        lines.append(
            f"  [{module['fragment_index']}] {module['path']} "
            f"size={module['size']} sha256={module['sha256']} "
            f"name={name} depends={dependency_text}"
        )
    if inventory["load_lists"]:
        lines.append("load lists:")
        for load_list in inventory["load_lists"]:
            missing = sum(1 for row in load_list["entries"] if row["status"] == "missing")
            ambiguous = sum(1 for row in load_list["entries"] if row["status"] == "ambiguous")
            lines.append(
                f"  {load_list['path']}: {load_list['entry_count']} entries, "
                f"{missing} missing, {ambiguous} ambiguous"
            )
            for row in load_list["entries"]:
                lines.append(
                    f"    {row['order']:>4} {row['module']} [{row['status']}]"
                )
    else:
        lines.append("load lists: none")
    if inventory["warnings"]:
        lines.append("warnings:")
        lines.extend(f"  {warning}" for warning in inventory["warnings"])
    if output_path is not None:
        lines.append(f"unpacked to: {output_path.resolve()}")
    return "\n".join(lines)


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Unpack an Android vendor_boot v3/v4 image and inventory its modules."
    )
    parser.add_argument("image", type=Path, help="vendor_boot image")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="optional empty output directory (use roms-etc/ or a temp directory)",
    )
    parser.add_argument(
        "--json", action="store_true", help="print the complete inventory as JSON"
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_argument_parser().parse_args(argv)
    try:
        inventory = inspect_image(args.image, args.output)
    except InspectError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(inventory, indent=2, sort_keys=True))
    else:
        print(render_text(inventory, args.output))
    return 0


if __name__ == "__main__":
    sys.exit(main())
