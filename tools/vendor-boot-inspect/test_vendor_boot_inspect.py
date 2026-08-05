#!/usr/bin/env python3
"""Host-only regression tests for vendor_boot inspection."""

from __future__ import annotations

import gzip
import importlib.util
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path


HERE = Path(__file__).resolve().parent
TOOL_PATH = HERE / "vendor_boot_inspect.py"
SPEC = importlib.util.spec_from_file_location("vendor_boot_inspect", TOOL_PATH)
assert SPEC is not None and SPEC.loader is not None
TOOL = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = TOOL
SPEC.loader.exec_module(TOOL)


def align(value: int, boundary: int) -> int:
    return ((value + boundary - 1) // boundary) * boundary


def newc_entry(name: str, data: bytes, mode: int = 0o100644, ino: int = 1) -> bytes:
    fields = [ino, mode, 0, 0, 1, 0, len(data), 0, 0, 0, 0, len(name.encode()) + 1, 0]
    header = b"070701" + b"".join(f"{value:08x}".encode() for value in fields)
    result = header + name.encode() + b"\0"
    result += b"\0" * ((-len(result)) % 4)
    result += data
    result += b"\0" * ((-len(result)) % 4)
    return result


def newc(files: list[tuple[str, bytes, int]]) -> bytes:
    result = bytearray()
    for index, (name, data, mode) in enumerate(files, 1):
        result.extend(newc_entry(name, data, mode, index))
    result.extend(newc_entry("TRAILER!!!", b"", 0, len(files) + 1))
    result.extend(b"\0" * ((-len(result)) % 512))
    return bytes(result)


def literal_lz4_block(data: bytes) -> bytes:
    initial = min(len(data), 15)
    result = bytearray([initial << 4])
    remaining = len(data) - initial
    if initial == 15:
        while remaining >= 255:
            result.append(255)
            remaining -= 255
        result.append(remaining)
    result.extend(data)
    return bytes(result)


def lz4_legacy(data: bytes) -> bytes:
    block = literal_lz4_block(data)
    return TOOL.LZ4_LEGACY_MAGIC + struct.pack("<I", len(block)) + block + struct.pack("<I", 0)


def lz4_frame_uncompressed(data: bytes) -> bytes:
    flg = 0x60
    bd = 0x40
    descriptor = bytes([flg, bd])
    checksum = (TOOL.xxh32(descriptor) >> 8) & 0xFF
    return (
        TOOL.LZ4_FRAME_MAGIC
        + descriptor
        + bytes([checksum])
        + struct.pack("<I", 0x80000000 | len(data))
        + data
        + struct.pack("<I", 0)
    )


def elf64_modinfo(items: list[str]) -> bytes:
    names = b"\0.shstrtab\0.modinfo\0"
    modinfo = b"\0".join(item.encode() for item in items) + b"\0"
    header_size = 64
    names_offset = header_size
    modinfo_offset = names_offset + len(names)
    shoff = align(modinfo_offset + len(modinfo), 8)
    data = bytearray(shoff + 3 * 64)
    data[:16] = b"\x7fELF" + bytes([2, 1, 1]) + b"\0" * 9
    struct.pack_into("<HHIQQQIHHHHHH", data, 16, 1, 183, 1, 0, 0, shoff, 0, 64, 0, 0, 64, 3, 1)
    data[names_offset : names_offset + len(names)] = names
    data[modinfo_offset : modinfo_offset + len(modinfo)] = modinfo
    struct.pack_into("<IIQQQQIIQQ", data, shoff + 64, 1, 3, 0, 0, names_offset, len(names), 0, 0, 1, 0)
    struct.pack_into("<IIQQQQIIQQ", data, shoff + 128, 11, 1, 0, 0, modinfo_offset, len(modinfo), 0, 0, 1, 0)
    return bytes(data)


def make_v3(ramdisk: bytes, *, page_size: int = 4096) -> bytes:
    header = bytearray(page_size)
    header[:8] = TOOL.VENDOR_BOOT_MAGIC
    struct.pack_into("<IIIIII", header, 8, 3, page_size, 0x8000, 0x1000000, len(ramdisk), 0)
    struct.pack_into("<I", header, 2076, 0x100)
    struct.pack_into("<IIQ", header, 2096, 2112, 0, 0)
    return bytes(header) + ramdisk


def make_v4(fragments: list[tuple[str, int, bytes]], *, page_size: int = 4096) -> bytes:
    aggregate = b"".join(fragment for _, _, fragment in fragments)
    table = bytearray()
    fragment_offset = 0
    for name, type_id, fragment in fragments:
        name_bytes = name.encode()
        assert len(name_bytes) < 32
        entry = bytearray(108)
        struct.pack_into("<III", entry, 0, len(fragment), fragment_offset, type_id)
        entry[12 : 12 + len(name_bytes)] = name_bytes
        table.extend(entry)
        fragment_offset += len(fragment)
    header = bytearray(page_size)
    header[:8] = TOOL.VENDOR_BOOT_MAGIC
    struct.pack_into("<IIIIII", header, 8, 4, page_size, 0x8000, 0x1000000, len(aggregate), 0)
    struct.pack_into("<I", header, 2076, 0x100)
    struct.pack_into("<IIQ", header, 2096, 2128, 0, 0)
    struct.pack_into("<IIII", header, 2112, len(table), len(fragments), 108, 0)
    result = bytearray(header)
    result.extend(aggregate)
    result.extend(b"\0" * ((-len(result)) % page_size))
    result.extend(table)
    return bytes(result)


def fixture_cpio() -> bytes:
    module = elf64_modinfo(
        ["name=touch_test", "depends=spi_test,panel_event_notifier", "firmware=touch.bin"]
    )
    return newc(
        [
            ("lib", b"", 0o040755),
            ("lib/modules", b"", 0o040755),
            ("lib/modules/touch-test.ko", module, 0o100644),
            (
                "lib/modules/modules.load.recovery",
                b"spi-test.ko\ntouch-test.ko debug=1\nmissing.ko\n",
                0o100644,
            ),
            (
                "lib/modules/modules.dep",
                b"/lib/modules/touch-test.ko: /lib/modules/spi-test.ko\n",
                0o100644,
            ),
        ]
    )


class VendorBootInspectTests(unittest.TestCase):
    def test_v3_gzip_inventory_and_modinfo(self) -> None:
        image = make_v3(gzip.compress(fixture_cpio(), mtime=0))
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "vendor_boot.img"
            path.write_bytes(image)
            inventory = TOOL.inspect_image(path)
        self.assertEqual(inventory["header"]["version"], 3)
        self.assertEqual(inventory["ramdisks"][0]["compression"], "gzip")
        self.assertEqual(len(inventory["modules"]), 1)
        self.assertEqual(
            inventory["modules"][0]["modinfo_dependencies"],
            ["spi_test", "panel_event_notifier"],
        )
        rows = inventory["load_lists"][0]["entries"]
        self.assertEqual([row["status"] for row in rows], ["missing", "found", "missing"])
        self.assertEqual(rows[1]["raw"], "touch-test.ko debug=1")

    def test_v4_legacy_lz4_and_extraction(self) -> None:
        image = make_v4([("dlkm", 3, lz4_legacy(fixture_cpio()))])
        with tempfile.TemporaryDirectory() as temporary:
            image_path = Path(temporary) / "vendor_boot.img"
            output_path = Path(temporary) / "out"
            image_path.write_bytes(image)
            inventory = TOOL.inspect_image(image_path, output_path)
            extracted = output_path / "ramdisks/00-dlkm/root/lib/modules/touch-test.ko"
            self.assertTrue(extracted.is_file())
            persisted = json.loads((output_path / "inventory.json").read_text())
        self.assertEqual(inventory["header"]["version"], 4)
        self.assertEqual(inventory["ramdisks"][0]["type"], "dlkm")
        self.assertEqual(inventory["ramdisks"][0]["compression"], "lz4-legacy")
        self.assertEqual(persisted["modules"][0]["sha256"], inventory["modules"][0]["sha256"])

    def test_lz4_frame(self) -> None:
        self.assertEqual(TOOL.xxh32(b""), 0x02CC5D05)
        encoded = lz4_frame_uncompressed(fixture_cpio())
        compression, decoded = TOOL.decompress_ramdisk(encoded)
        self.assertEqual(compression, "lz4-frame")
        self.assertEqual(decoded, fixture_cpio())

    def test_rejects_unknown_header_version(self) -> None:
        data = TOOL.VENDOR_BOOT_MAGIC + struct.pack("<I", 5) + b"\0" * 4096
        with self.assertRaisesRegex(TOOL.InspectError, "unsupported vendor boot header version 5"):
            TOOL.parse_vendor_boot(data)

    def test_rejects_unknown_compression(self) -> None:
        with self.assertRaisesRegex(TOOL.InspectError, "unsupported vendor ramdisk compression"):
            TOOL.decompress_ramdisk(b"not-a-compressed-ramdisk")

    def test_rejects_cpio_path_traversal(self) -> None:
        archive = newc([("../escape", b"bad", 0o100644)])
        entries = TOOL.parse_cpio(archive)
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(TOOL.InspectError, "unsafe cpio pathname"):
                TOOL.extract_cpio(entries, Path(temporary) / "out")

    def test_refuses_tracked_output_area(self) -> None:
        tracked = HERE / "must-not-exist"
        with self.assertRaisesRegex(TOOL.InspectError, "tracked repository area"):
            TOOL.validate_output_path(tracked)

    def test_rejects_output_path_that_is_a_file(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "not-a-directory"
            output.write_text("occupied")
            with self.assertRaisesRegex(TOOL.InspectError, "not a directory"):
                TOOL.validate_output_path(output)


if __name__ == "__main__":
    unittest.main()
