#!/usr/bin/env python3
"""Check Exciting's Latin Extended-A coverage: compositions, marks, authored letters and metrics.

Contracts are structural (checked against the same build's own bases), so they
hold across later redraws of the base letters.
"""
# @ref fonts/exciting/SPEC.md#12-accent-composition — attachment classes and composition policy under test

from __future__ import annotations

import argparse
import json
import math
import sys
import unicodedata
from pathlib import Path

from fontTools import agl
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
import pathops
import uharfbuzz as hb

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import accents
import build_exciting
import expand

# Letters whose marks are unioned with the base (their contours merge).
UNIONED = {"cedilla", "ogonek"}
MIN_MARK_CLEARANCE = 0.02  # em between a free-standing mark and its letter
PAIRS = ["ďá", "ťá", "ľá", "Ľú", "ďé", "ľú", "ťé", "đá", "ħá", "ŀl", "Ŀl", "ĳ", "ŉa"]


def contours(font: TTFont, name: str) -> list:
    pen = DecomposingRecordingPen(font.getGlyphSet())
    font.getGlyphSet()[name].draw(pen)
    result, current = [], []
    for op, args in pen.value:
        if op == "moveTo":
            current = [(op, args)]
        elif op in ("closePath", "endPath"):
            current.append((op, args))
            result.append(tuple(current))
        else:
            current.append((op, args))
    return result


def points(contour: tuple) -> list:
    return [p for op, args in contour for p in args if p is not None]


def distance(a: list, b: list) -> float:
    return min(math.hypot(p[0] - q[0], p[1] - q[1]) for p in a for q in b)


def shape(face: hb.Face, text: str) -> list:
    font = hb.Font(face)
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    hb.shape(font, buffer, {})
    return [(i.codepoint, p.x_advance, p.x_offset, p.y_offset) for i, p in zip(buffer.glyph_infos, buffer.glyph_positions)]


def kerning(face: hb.Face, left: str, right: str) -> int:
    font = hb.Font(face)
    buffer = hb.Buffer()
    buffer.add_str(left + right)
    buffer.guess_segment_properties()
    hb.shape(font, buffer, {"kern": True})
    first = buffer.glyph_positions[0].x_advance
    buffer = hb.Buffer()
    buffer.add_str(left)
    buffer.guess_segment_properties()
    hb.shape(font, buffer, {})
    return first - buffer.glyph_positions[0].x_advance


def check(font_path: Path) -> str:
    config = expand.load_config()
    stage = config["inventory"]["stage_latin_ext"]
    font = TTFont(font_path)
    face = hb.Face(font_path.read_bytes())
    cmap = font.getBestCmap()
    upm = font["head"].unitsPerEm
    recipes = accents.recipes(config)

    missing = [name for name in stage if ord(agl.toUnicode(name)) not in cmap]
    assert not missing, f"unmapped: {missing}"
    composites = {name: recipe for name, recipe in recipes.items() if name in stage}
    authored = [name for name in stage if name not in composites]

    for name, (codepoint, base_char, mark) in composites.items():
        glyph = cmap[codepoint]
        base = cmap[ord(base_char)]
        nfc = shape(face, chr(codepoint))
        nfd = shape(face, unicodedata.normalize("NFD", chr(codepoint)))
        assert nfc == nfd, f"{name}: NFC and NFD shape differently {nfc} vs {nfd}"
        if mark in UNIONED:
            continue
        composite, base_contours = contours(font, glyph), contours(font, base)
        if base_char in accents.DOTTED_BASES and mark not in accents.SIDE:
            base_contours = [c for c in base_contours if max(p[1] for p in points(c)) <= font["OS/2"].sxHeight + 2]
        kept = [c for c in composite if c in base_contours]
        assert len(kept) == len(base_contours), f"{name}: base outline not preserved"
        marks = [points(c) for c in composite if c not in base_contours]
        assert marks, f"{name}: no mark contours"
        base_points = [p for c in base_contours for p in points(c)]
        clearance = min(distance(m, base_points) for m in marks) / upm
        assert clearance >= MIN_MARK_CLEARANCE, f"{name}: mark {clearance:.3f} em from its letter"
        advance, base_advance = font["hmtx"][glyph][0], font["hmtx"][base][0]
        if mark in accents.SIDE and base_char.islower() and base_char != "t":
            assert advance > base_advance, f"{name}: side caron needs its own advance"
        elif mark not in accents.SIDE:
            assert advance == base_advance, f"{name}: advance {advance} differs from {base} {base_advance}"
        for other in ("o", "T", "V", "A", "period", "quoteright"):
            if other in cmap.values():
                other_char = chr(next(c for c, g in cmap.items() if g == other))
                if mark not in accents.SIDE:
                    assert kerning(face, chr(codepoint), other_char) == kerning(face, base_char, other_char), \
                        f"{name}: kerning with {other} differs from {base}"

    inherit = config.get("kerning_inherit", {})
    for name, base in inherit.items():
        assert name in stage, f"kerning_inherit names undeclared {name}"
        glyph_char = agl.toUnicode(name)
        base_char = agl.toUnicode(base)
        for other in "TVAoe":
            assert kerning(face, glyph_char, other) == kerning(face, base_char, other), f"{name}: kerning differs from {base}"
            assert kerning(face, other, glyph_char) == kerning(face, other, base_char), f"{name}: kerning differs from {base}"

    # The tallest capital stack (Å) sets the line; nothing new may rise above it
    # or below the existing descender line.
    gs = font.getGlyphSet()
    bounds = {}
    for name in font.getGlyphOrder():
        pen = BoundsPen(gs)
        gs[name].draw(pen)
        if pen.bounds:
            bounds[name] = pen.bounds
    ceiling = bounds[cmap[ord("Å")]][3]
    tallest = max(b[3] for b in bounds.values())
    assert tallest <= ceiling, f"new ink rises to {tallest}, above Å's {ceiling}"
    assert font["hhea"].ascent >= ceiling and font["hhea"].descent <= min(b[1] for b in bounds.values())

    order = font.getGlyphOrder()
    for text in PAIRS:
        if not all(ord(c) in cmap for c in text):
            continue
        glyphs = shape(face, text)
        assert len(glyphs) == len(text), f"{text}: did not shape one glyph per character"
        pen_x, paths = 0, []
        for gid, advance, x_offset, y_offset in glyphs:
            path = pathops.Path()
            pen = TransformPen(path.getPen(), (1, 0, 0, 1, pen_x + x_offset, y_offset))
            gs[order[gid]].draw(pen)
            paths.append(path)
            pen_x += advance
        for left, right in zip(paths, paths[1:]):
            overlap = pathops.op(left, right, pathops.PathOp.INTERSECTION)
            assert overlap.area == 0, f"{text}: adjacent letters' ink overlaps ({overlap.area:g} units²)"

    return (f"PASS: {len(composites)} compositions (NFC=NFD, base outlines kept, marks >= {MIN_MARK_CLEARANCE} em "
            f"clear, inherited kerning), {len(authored)} authored letters with kerning_inherit, ink within "
            f"{font['hhea'].descent}..{font['hhea'].ascent} under Å's {ceiling:g}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", type=Path)
    args = parser.parse_args()
    font_path = args.font
    if font_path is None:
        ufo_path, _, _, config = build_exciting.expand_ufo(identifier="latin-ext-selftest")
        font_path = ufo_path.parent / "Exciting-Regular.ttf"
        build_exciting.build_ttf(ufo_path, font_path, config)
    print(check(font_path))


if __name__ == "__main__":
    main()
