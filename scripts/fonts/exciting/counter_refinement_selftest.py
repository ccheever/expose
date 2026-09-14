#!/usr/bin/env python3
"""Check v15 interior refinements and layout compatibility with preserved v14."""
# @ref LLP 0164#triangular-and-stacked-counters [tests] — open interior shapes while preserving silhouettes and layout

from __future__ import annotations

import argparse
from pathlib import Path

from fontTools.pens.areaPen import AreaPen
from fontTools.pens.recordingPen import replayRecording
from fontTools.ttLib import TTFont
import pathops
import uharfbuzz as hb

import build_exciting
import coverage_selftest


CHANGED = {"A", "B", "four", "eight", "Agrave", "Aacute", "Acircumflex",
           "Atilde", "Adieresis", "Aring"}
BASELINE = build_exciting.REPO_ROOT / "fonts/exciting/handoff/Exciting-Regular-v14.ttf"


def contours(font: TTFont, name: str) -> list[tuple[list, float]]:
    result, contour = [], []
    for command in coverage_selftest.outline(font, name):
        contour.append(command)
        if command[0] in ("closePath", "endPath"):
            area = AreaPen(None)
            replayRecording(contour, area)
            result.append((contour, area.value))
            contour = []
    assert not contour, name
    return result


def exterior(font: TTFont, name: str) -> pathops.Path:
    result = pathops.Path()
    for recording, area in contours(font, name):
        if area < 0:
            replayRecording(recording, result.getPen())
    return result


def check(font_path: Path) -> None:
    font_path = font_path.resolve()
    current, baseline = TTFont(font_path), TTFont(BASELINE)
    coverage_selftest.check(font_path, BASELINE, CHANGED)
    assert current.getGlyphOrder() == baseline.getGlyphOrder()
    assert current.getBestCmap() == baseline.getBestCmap()
    actual = {name for name in baseline.getGlyphOrder()
              if coverage_selftest.outline(current, name) != coverage_selftest.outline(baseline, name)}
    assert actual == CHANGED, actual ^ CHANGED
    assert current["hmtx"].metrics == baseline["hmtx"].metrics, "advance or bearing changed"
    assert current.getTableData("GPOS") == baseline.getTableData("GPOS"), "kerning changed"
    for table, fields in [("hhea", ("ascent", "descent", "lineGap")),
                          ("OS/2", ("sTypoAscender", "sTypoDescender", "sTypoLineGap",
                                    "usWinAscent", "usWinDescent", "usWeightClass"))]:
        for field in fields:
            assert getattr(current[table], field) == getattr(baseline[table], field), field

    for name in CHANGED:
        # Boolean cleanup may rotate a contour's start point. Compare the
        # actual filled exterior so the check remains independent of ordering.
        assert not pathops.op(exterior(current, name), exterior(baseline, name), pathops.PathOp.XOR), name
        assert current["glyf"][name].numberOfContours == baseline["glyf"][name].numberOfContours, name
    for name, count in [("A", 1), ("four", 1), ("B", 2), ("eight", 2)]:
        before = sorted(area for _, area in contours(baseline, name) if area > 0)
        after = sorted(area for _, area in contours(current, name) if area > 0)
        assert len(before) == len(after) == count, name
        assert all(new > old for old, new in zip(before, after)), (name, before, after)

    # Resolve changed accent bases even when A itself is omitted from export.
    names = ["Aacute", "Aring", "B", "four", "eight", "T", "V"]
    ufo_path, _, _, _ = build_exciting.expand_ufo(identifier="counter-refinement-selftest-subset", glyph_names=names)
    subset_path = ufo_path.parent / build_exciting.TTF_NAME
    build_exciting.build_ttf(ufo_path, subset_path)
    subset = TTFont(subset_path)
    for name in names:
        assert coverage_selftest.outline(subset, name) == coverage_selftest.outline(current, name), name
    full_hb, old_hb, subset_hb = [hb.Font(hb.Face(path.read_bytes()))
                                 for path in (font_path, BASELINE, subset_path)]
    for text in ["TÁ", "VÅ", "B48"]:
        assert [p[1:] for p in coverage_selftest.shape(subset_hb, text)] == [
            p[1:] for p in coverage_selftest.shape(full_hb, text)], text
    for first in "0123456789:":
        for second in "0123456789:":
            text = first + second
            assert coverage_selftest.shape(full_hb, text) == coverage_selftest.shape(old_hb, text), text
    print("PASS: exactly 10 interior outline changes; all exterior geometry, advances, bearings, "
          "kerning, coverage, line metrics and 121 clock pairs preserved; 54 NFC/NFD accents and subsets")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", required=True, type=Path)
    check(parser.parse_args().font)
