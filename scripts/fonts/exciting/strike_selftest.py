#!/usr/bin/env python3
"""Check the Exciting bitmap strikes: FreeType serves them at their sizes and nothing else changed.

Asserts, for each strike (12, 18, 24 ppem):
- FreeType returns a 1-bit bitmap glyph at exactly that pixel size whose rows,
  bearings and advance equal the strike JSON, and an outline at other sizes;
- every glyph the outline font's default-on `calt` can substitute has a strike,
  so a line never mixes bitmaps and outlines;
- flat capitals, figures, x-height letters and descenders sit on their zone
  lines, no glyph has ink above the ascender line or dust, and every glyph
  keeps a pixel of air on the right;
- the bitmap binary carries the v18 outline tables byte for byte (only EBDT
  and EBLC are new; `head` differs in its checksum adjustment alone).
"""
# @ref LLP 0164#v18-bitmap-strike-prototype — the strike is a separate binary with the outline font untouched inside it

from __future__ import annotations

import json
import sys
from pathlib import Path

import freetype
from fontTools.ttLib import TTFont

REPO_ROOT = Path(__file__).resolve().parents[3]
OUT = REPO_ROOT / "fonts" / "exciting" / "handoff" / "strike"
OUTLINE = REPO_ROOT / "fonts" / "exciting" / "handoff" / "Exciting-Black-v18.ttf"
BITMAP = OUT / "Exciting-Black-v18-bitmap.ttf"
PPEMS = (12, 18, 24)
ALTERNATES = ("colon.clock", "hyphen.case", "endash.case", "emdash.case", "colon.case",
              "periodcentered.case", "exclamdown.case", "questiondown.case", "space.case")
FLAT_CAPS = "HEFILTBDPRZ"
FIGURES = "0123456789"
FLAT_LOWER = "xzvwunmr"
DESCENDERS = "gjpqy"
# Glyphs whose design reaches below the baseline or above the x-height on purpose.
BELOW_BASELINE = set("gjpqyQ,;()[]{}/\\_$@¿¡|&%") | {"comma", "semicolon"}


def tight(entry):
    """The strike JSON rows cropped to the ink box, as FreeType returns them."""
    rows = entry["rows"]
    left = min(0, entry["left"])
    cols = [c for c in range(len(rows[0])) if any(r[c] == "#" for r in rows)] if rows else []
    if not cols:
        return [], 0, 0
    x0, x1 = cols[0], cols[-1] + 1
    inked = [i for i, r in enumerate(rows) if "#" in r]
    # Blank rows between a dot and its stem stay: the bitmap box spans the ink.
    return [r[x0:x1] for r in rows[inked[0]:inked[-1] + 1]], x0 + left, x1 + left


def freetype_glyph(face, char):
    face.load_char(char, freetype.FT_LOAD_DEFAULT)
    g = face.glyph
    if g.format != freetype.FT_GLYPH_FORMAT_BITMAP:
        return None
    b = g.bitmap
    assert b.pixel_mode == freetype.FT_PIXEL_MODE_MONO, (char, b.pixel_mode)
    raw = bytes(b.buffer)
    rows = []
    for r in range(b.rows):
        bits = "".join(f"{byte:08b}" for byte in raw[r * b.pitch:(r + 1) * b.pitch])[:b.width]
        rows.append(bits.replace("1", "#").replace("0", "."))
    return rows, g.bitmap_left, g.bitmap_top, g.advance.x // 64


def main() -> int:
    outline = TTFont(OUTLINE)
    bitmap = TTFont(BITMAP)
    cmap = outline.getBestCmap()
    face = freetype.Face(str(BITMAP))
    problems = []

    # Outline tables untouched.
    assert set(bitmap.reader.keys()) - set(outline.reader.keys()) == {"EBDT", "EBLC"}, sorted(bitmap.reader.keys())
    for tag in outline.reader.keys():
        if tag == "head":
            for attr in ("fontRevision", "unitsPerEm", "flags", "created", "modified", "xMin", "yMin", "xMax", "yMax",
                         "macStyle", "lowestRecPPEM", "indexToLocFormat"):
                assert getattr(outline["head"], attr) == getattr(bitmap["head"], attr), attr
            continue
        assert outline.reader[tag] == bitmap.reader[tag], f"{tag} differs between the outline and bitmap binaries"

    checked = 0
    for ppem in PPEMS:
        data = json.loads((OUT / f"strike-{ppem}.json").read_text())
        zones, bitmaps = data["zones"], data["bitmaps"]
        for name in ALTERNATES:
            if name not in bitmaps:
                problems.append(f"{ppem}: calt alternate {name} has no strike")
        face.set_pixel_sizes(0, ppem)
        for cp, name in sorted(cmap.items()):
            if name not in bitmaps or cp < 0x20:
                continue
            entry = bitmaps[name]
            rows, x0, x1 = tight(entry)
            got = freetype_glyph(face, chr(cp))
            if rows and got is None:
                problems.append(f"{ppem}: FreeType served an outline for {name}")
                continue
            if got is not None:
                ft_rows, ft_left, ft_top, ft_adv = got
                if ft_rows != rows or (rows and (ft_left != x0 or ft_top != entry["top"])) or ft_adv != entry["advance"]:
                    problems.append(f"{ppem}: FreeType bitmap for {name} differs from the strike JSON")
                checked += 1
            # Zones and hygiene.
            top = entry["top"]; bottom = top - len(rows)
            ch = chr(cp)
            if rows:
                if top > zones["asc"]:
                    problems.append(f"{ppem}: {name} rises above the ascender line ({top} > {zones['asc']})")
                if bottom < zones["desc"] - 1:
                    problems.append(f"{ppem}: {name} falls below the descender line")
                if bottom < 0 and ch not in BELOW_BASELINE and name not in BELOW_BASELINE:
                    problems.append(f"{ppem}: {name} has ink below the baseline")
                if entry["advance"] - x1 < 1:
                    problems.append(f"{ppem}: {name} has no air on the right")
                pixels = {(c, top - 1 - r) for r, row in enumerate(entry["rows"]) for c, v in enumerate(row) if v == "#"}
                lonely = [p for p in pixels if not any((p[0] + dx, p[1] + dy) in pixels
                                                       for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx, dy) != (0, 0))]
                if lonely:
                    problems.append(f"{ppem}: {name} has dust at {lonely}")
                if ch in FLAT_CAPS or ch in FIGURES:
                    if top != zones["cap"] or bottom != 0:
                        problems.append(f"{ppem}: {name} does not sit between the baseline and cap ({bottom}..{top})")
                if ch in FLAT_LOWER and (top != zones["xh"] or bottom != 0):
                    problems.append(f"{ppem}: {name} does not sit between the baseline and x-height ({bottom}..{top})")
                if ch in DESCENDERS and bottom != zones["desc"]:
                    problems.append(f"{ppem}: {name} does not reach the descender line ({bottom})")
        # Not a strike size: outlines.
        face.set_pixel_sizes(0, ppem + 1)
        face.load_char("A", freetype.FT_LOAD_DEFAULT)
        if face.glyph.format == freetype.FT_GLYPH_FORMAT_BITMAP:
            problems.append(f"{ppem + 1}: FreeType served a bitmap where no strike exists")

    for p in problems:
        print("FAIL", p)
    print(f"checked {checked} FreeType bitmaps across {len(PPEMS)} strikes; {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
