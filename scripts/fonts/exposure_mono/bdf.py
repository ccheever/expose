#!/usr/bin/env python3
# @ref LLP 0098#metric-framework — parse the upstream 9x15 bitmap source so the mono workspace reasons from concrete bitmap structure rather than vibes

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class BDFGlyph:
    name: str
    encoding: int
    dwidth: int
    bbx_width: int
    bbx_height: int
    bbx_xoff: int
    bbx_yoff: int
    bitmap_rows: tuple[str, ...]

    @property
    def pixel_count(self) -> int:
        return sum(bin(int(row, 16)).count("1") for row in self.bitmap_rows)

    @property
    def active_bounds(self) -> tuple[int, int, int, int] | None:
        points: list[tuple[int, int]] = []
        for row_index, row in enumerate(self.bitmap_rows):
            bits = row_to_bits(row, self.bbx_width)
            for col_index, bit in enumerate(bits):
                if bit:
                    points.append((col_index, row_index))
        if not points:
            return None
        xs = [point[0] for point in points]
        ys = [point[1] for point in points]
        return min(xs), min(ys), max(xs), max(ys)


@dataclass(frozen=True)
class BDFFont:
    path: Path
    font_bbox: tuple[int, int, int, int]
    glyphs: dict[int, BDFGlyph]

    def get(self, codepoint: int) -> BDFGlyph | None:
        return self.glyphs.get(codepoint)


def row_to_bits(row_hex: str, width: int) -> list[int]:
    storage_width = max(((width + 7) // 8) * 8, len(row_hex) * 4)
    bit_string = bin(int(row_hex, 16))[2:].zfill(storage_width)
    return [1 if bit == "1" else 0 for bit in bit_string[:width]]


def parse_bdf(path: Path) -> BDFFont:
    font_bbox = (0, 0, 0, 0)
    glyphs: dict[int, BDFGlyph] = {}
    current: dict[str, object] | None = None
    in_bitmap = False

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("FONTBOUNDINGBOX "):
            _, width, height, xoff, yoff = line.split()
            font_bbox = (int(width), int(height), int(xoff), int(yoff))
            continue
        if line.startswith("STARTCHAR "):
            current = {
                "name": line.split(maxsplit=1)[1],
                "encoding": -1,
                "dwidth": font_bbox[0],
                "bbx_width": font_bbox[0],
                "bbx_height": font_bbox[1],
                "bbx_xoff": font_bbox[2],
                "bbx_yoff": font_bbox[3],
                "bitmap_rows": [],
            }
            in_bitmap = False
            continue
        if current is None:
            continue
        if line == "BITMAP":
            in_bitmap = True
            continue
        if line == "ENDCHAR":
            glyph = BDFGlyph(
                name=str(current["name"]),
                encoding=int(current["encoding"]),
                dwidth=int(current["dwidth"]),
                bbx_width=int(current["bbx_width"]),
                bbx_height=int(current["bbx_height"]),
                bbx_xoff=int(current["bbx_xoff"]),
                bbx_yoff=int(current["bbx_yoff"]),
                bitmap_rows=tuple(current["bitmap_rows"]),
            )
            if glyph.encoding >= 0:
                glyphs[glyph.encoding] = glyph
            current = None
            in_bitmap = False
            continue
        if in_bitmap:
            current["bitmap_rows"].append(line)
            continue
        if line.startswith("ENCODING "):
            current["encoding"] = int(line.split()[1])
        elif line.startswith("DWIDTH "):
            current["dwidth"] = int(line.split()[1])
        elif line.startswith("BBX "):
            _, width, height, xoff, yoff = line.split()
            current["bbx_width"] = int(width)
            current["bbx_height"] = int(height)
            current["bbx_xoff"] = int(xoff)
            current["bbx_yoff"] = int(yoff)

    return BDFFont(path=path, font_bbox=font_bbox, glyphs=glyphs)
