#!/usr/bin/env python3
"""Verify the compiled v17 Latin marks, attachment, stacking and case feature."""
# @ref fonts/exciting/SPEC.md#12-accent-composition [tests] — actual shaping, zero advances, local forms and dot removal
# @ref fonts/exciting/SPEC.md#14-spaces-and-contextual-forms [tests] — explicit capital punctuation preserves the clock

from __future__ import annotations

import argparse
from pathlib import Path
import unicodedata

from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
import uharfbuzz as hb

import accents
import v17_features


def check(path: Path) -> None:
    font = TTFont(path)
    hbfont = hb.Font(hb.Face(path.read_bytes()))
    order = font.getGlyphOrder()
    cmap = font.getBestCmap()
    glyphset = font.getGlyphSet()

    def shape(text, features=None):
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        hb.shape(hbfont, buffer, features or {})
        return [(order[info.codepoint], pos.x_advance, pos.x_offset, pos.y_offset)
                for info, pos in zip(buffer.glyph_infos, buffer.glyph_positions)]

    def bounds(name):
        pen = BoundsPen(glyphset)
        glyphset[name].draw(pen)
        return pen.bounds

    def ink(text):
        cursor = 0
        result = []
        for name, advance, dx, dy in shape(text):
            box = bounds(name)
            if box:
                x0, y0, x1, y1 = box
                result.append((name, (cursor + dx + x0, dy + y0, cursor + dx + x1, dy + y1)))
            cursor += advance
        return result

    marks = {cmap[codepoint] for codepoint in accents.MARKS}
    assert len(marks) == 14
    gdef = font["GDEF"].table.GlyphClassDef.classDefs
    for name in marks:
        assert font["hmtx"][name][0] == 0, name
        assert gdef[name] == 3, (name, gdef.get(name))
    all_marks = {name for name, glyphclass in gdef.items() if glyphclass == 3}
    assert all(font["hmtx"][name][0] == 0 for name in all_marks)
    lookup_types = {lookup.LookupType for lookup in font["GPOS"].table.LookupList.Lookup}
    assert {4, 6} <= lookup_types, lookup_types
    tags = {record.FeatureTag for record in font["GSUB"].table.FeatureList.FeatureRecord}
    assert {"ccmp", "calt", "case"} <= tags, tags
    assert ord("Ж") not in cmap and ord("Ω") not in cmap

    compositions = 0
    for codepoint in sorted(cmap):
        text = chr(codepoint)
        nfd = unicodedata.normalize("NFD", text)
        if nfd != text and all(ord(char) in cmap for char in nfd):
            assert shape(text) == shape(nfd), (text, shape(text), shape(nfd))
            compositions += 1

    # Every intended mark has a real glyph on arbitrary covered Latin bases.
    for base in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ":
        for codepoint in accents.MARKS:
            shaped = shape(base + chr(codepoint))
            assert all(name != ".notdef" for name, *_ in shaped), (base, codepoint, shaped)
            assert sum(p[1] for p in shaped) == sum(p[1] for p in shape(base)) or base in "dltL", (base, codepoint, shaped)
            if accents.MARKS[codepoint] not in accents.ATTACHED_BELOW | accents.DETACHED_BELOW:
                positioned = ink(base + chr(codepoint))
                assert all(box[3] <= font["hhea"].ascent for _, box in positioned), (base, codepoint, positioned)

    for text, expected_base in (("j\u0301", "j.nodot"), ("j\u0326\u0301", "j.nodot"),
                                ("į\u0301", "iogonek.nodot")):
        shaped = shape(text)
        assert shaped[0][0] == expected_base, (text, shaped)
        assert bounds(expected_base)[3] <= font["OS/2"].sxHeight + 1
        assert sum(p[1] for p in shaped) == font["hmtx"][expected_base][0]
    assert "i.nodot" not in [item[0] for item in shape("i\u0326")]

    single = ink("j\u0301")
    base, mark = single
    gap = mark[1][1] - base[1][3]
    assert 20 <= gap <= 70, single
    assert abs(sum(mark[1][::2]) / 2 - sum(bounds("i")[::2]) / 2) <= 2, single
    ogonek_above = ink("į\u0301")
    assert abs(sum(ogonek_above[1][1][::2]) / 2 - sum(bounds("i")[::2]) / 2) <= 2, ogonek_above
    above = ink("j\u0301\u0304")
    assert len(above) == 3 and above[2][1][1] - above[1][1][3] >= 25, above
    below = ink("x\u0326\u0326")
    assert len(below) == 3 and below[1][1][1] - below[2][1][3] >= 15, below
    mixed = ink("j\u0326\u0301")
    assert mixed[1][1][3] < mixed[0][1][1] and mixed[2][1][1] > mixed[0][1][3], mixed

    # These comparisons also catch a GDEF/IgnoreMarks error in generated kern.
    assert sum(p[1] for p in shape("K\u0301O")) == sum(p[1] for p in shape("KO"))
    for text in ("ď", "ľ", "ť", "Ľ", "ģ", "ķ", "ņ", "ș", "ş", "ţ", "ț", "ą", "į"):
        assert shape(text) == shape(unicodedata.normalize("NFD", text)), text
    assert bounds(cmap[ord("ș")]) != bounds(cmap[ord("ş")])
    assert bounds(cmap[ord("ț")]) != bounds(cmap[ord("ţ")])

    for text in ("A–Z", "A – Z"):
        assert "endash.case" in [item[0] for item in shape(text, {"case": True})], text
    assert "endash" in [item[0] for item in shape("A – Z")]
    assert "colon" in [item[0] for item in shape("A: B")]
    assert "colon.case" in [item[0] for item in shape("A: B", {"case": True})]
    for source in v17_features.CASE_PUNCTUATION:
        alternate = source + ".case"
        assert font["hmtx"][source][0] == font["hmtx"][alternate][0], source
        y0, y1 = bounds(alternate)[1::2]
        assert abs((y0 + y1) / 2 - font["OS/2"].sCapHeight / 2) <= 2, (alternate, y0, y1)

    widths = set()
    for hour in range(24):
        for minute in range(60):
            text = f"{hour:02d}:{minute:02d}"
            shaped = shape(text)
            assert "colon.clock" in [item[0] for item in shaped], text
            width = sum(item[1] for item in shaped)
            assert width == sum(item[1] for item in shape(text, {"case": True}))
            widths.add(width)
    assert len(widths) == 1, widths

    hhea = font["hhea"]
    for name in order:
        box = bounds(name)
        if box:
            assert box[1] >= hhea.descent and box[3] <= hhea.ascent, (name, box, hhea.descent, hhea.ascent)
    print(f"PASS: {len(marks)} encoded Latin combining marks / {len(all_marks)} optical forms, "
          f"zero advances, GDEF, mark/mkmk, {compositions} NFC/NFD compositions, dot replacement, "
          f"above/below/mixed stacks, kerning across marks, localized forms, case punctuation, "
          f"all 1440 clocks at {widths.pop()} units and outline line clearance")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", type=Path, required=True)
    check(parser.parse_args().font)
