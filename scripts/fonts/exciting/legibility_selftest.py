#!/usr/bin/env python3
"""Check v13's scope: two-story a, letter-weight marks, footed 1, full-weight Q tail, deeper kerning."""
# @ref LLP 0164#legibility-and-identity [tests] — a/o distinction is measured at the 17px floor, not asserted by eye

from __future__ import annotations

import argparse
from pathlib import Path

import freetype
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont
from ufoLib2 import Font
import uharfbuzz as hb

import accents
import build_exciting
import coverage_selftest
import expand
from polish_selftest import shape_width


CHANGED_BASES = {'a', 'one', 'Q'}


def bounds(font: TTFont, name: str) -> tuple:
    pen = BoundsPen(font.getGlyphSet())
    font.getGlyphSet()[name].draw(pen)
    return pen.bounds


def ink_difference(font_path: Path, first: str, second: str, size_px: int) -> float:
    """Share of inked pixels (>50% coverage) that differ between two glyphs at one size."""
    face = freetype.Face(str(font_path))
    face.set_char_size(size_px * 64)
    masks = []
    for character in (first, second):
        face.load_char(character, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_HINTING)
        bitmap = face.glyph.bitmap
        rows = [bitmap.buffer[r * bitmap.width:(r + 1) * bitmap.width] for r in range(bitmap.rows)]
        masks.append({(x, y) for y, row in enumerate(rows) for x, v in enumerate(row) if v > 127})
    return len(masks[0] ^ masks[1]) / len(masks[0] | masks[1])


def check(font_path: Path) -> None:
    baseline_path = build_exciting.REPO_ROOT / 'fonts/exciting/handoff/Exciting-Regular-v12.ttf'
    config = expand.load_config()
    changed = set(CHANGED_BASES) | set(accents.recipes(config))
    assert len(changed) == 57
    coverage_selftest.check(font_path, baseline_path, changed)
    current, baseline = TTFont(font_path), TTFont(baseline_path)
    assert current.getGlyphOrder() == baseline.getGlyphOrder()
    assert current.getBestCmap() == baseline.getBestCmap()
    actual_outlines = {name for name in baseline.getGlyphOrder()
                       if coverage_selftest.outline(current, name) != coverage_selftest.outline(baseline, name)}
    actual_advances = {name for name in baseline.getGlyphOrder()
                       if current['hmtx'][name][0] != baseline['hmtx'][name][0]}
    assert actual_outlines == changed, actual_outlines ^ changed
    assert actual_advances == set(), actual_advances

    # Two-story a: same advance and body, but no longer an o with a straight wall.
    before, after = ink_difference(baseline_path, 'a', 'o', 17), ink_difference(font_path, 'a', 'o', 17)
    # v12 measured 3%; v13 measures ~23%. The floor is set well below the measurement so a
    # later bowl tweak cannot silently regress the a back toward an o.
    assert before < 0.10 <= 0.15 < after, (before, after)
    assert len([c for c in current['glyf']['a'].getCoordinates(current['glyf'])[1]]) >= 2
    assert current['glyf']['a'].numberOfContours == 2, 'the bowl must stay one enclosed counter'

    # Footed 1 fills its tabular cell; the cell itself is untouched.
    one_before, one_after = bounds(baseline, 'one'), bounds(current, 'one')
    assert one_after[0] == one_before[0] and one_after[1] == 0 and one_after[2] > one_before[2] + 60
    assert current['hmtx']['one'] == baseline['hmtx']['one']
    # Q tail carries letter weight and reaches the descender line.
    assert bounds(current, 'Q')[1] < bounds(baseline, 'Q')[1] - 15  # -164 vs -144
    # Marks sit at letter weight: the acute is taller and the dieresis dots wider than v12's.
    e_top, eacute_top = bounds(current, 'e')[3], bounds(current, 'eacute')[3]
    assert eacute_top - e_top >= 200 > bounds(baseline, 'eacute')[3] - bounds(baseline, 'e')[3]
    glyf = current['glyf']
    dots = [c for c in _contours(current, 'adieresis') if c[1] > bounds(current, 'a')[3]]
    assert len(dots) == 2 and all(105 <= c[2] - c[0] <= 130 for c in dots), dots
    assert current['hhea'].ascent == 970 and current['hhea'].descent == -210
    assert current['OS/2'].usWeightClass == 900

    shaped = hb.Font(hb.Face(font_path.read_bytes()))
    old_shaped = hb.Font(hb.Face(baseline_path.read_bytes()))
    for text, adjustment in [('AV', -45), ('Té', -60), ('Tá', -60), ('y.', -30), ('w,', -30),
                             ('PA', -35), ('PÁ', -35), ('OA', -15), ('OV', -20), ('ØV', -20),
                             ('AO', -15), ('YO', -20), ('ov', -12), ('vo', -12), ('ry', -10),
                             ('L’', -50), ('an', 0), ('ÆV', 0)]:
        assert shape_width(shaped, text) - shape_width(shaped, text, False) == adjustment, text
    for a in '0123456789:':
        for b in '0123456789:':
            assert shape_width(shaped, a + b) == shape_width(shaped, a + b, False)
            assert shape_width(shaped, a + b) == shape_width(old_shaped, a + b)

    # Accented a's rebuild from the new base without the base in the output.
    names = ['aacute', 'adieresis', 'ccedilla', 'one', 'Q', 'T', 'P', 'A']
    ufo_path, _, _, _ = build_exciting.expand_ufo(identifier='legibility-selftest-subset', glyph_names=names)
    subset_path = ufo_path.parent / 'Exciting-Regular.ttf'
    build_exciting.build_ttf(ufo_path, subset_path)
    subset = TTFont(subset_path)
    for name in ('aacute', 'adieresis', 'ccedilla', 'one', 'Q'):
        assert coverage_selftest.outline(subset, name) == coverage_selftest.outline(current, name), name
    subset_shaped = hb.Font(hb.Face(subset_path.read_bytes()))
    for text in ['Tá', 'PA', 'Pá']:
        assert shape_width(subset_shaped, text) == shape_width(shaped, text), text
    pairs = dict(Font.open(ufo_path).kerning)
    assert pairs[('P', 'A')] == -35 and pairs[('P', 'aacute')] == -20 and ('one', 'one') not in pairs
    print(f'PASS: exactly 57 outlines changed (a, 1, Q, 54 accents), no advance changed; '
          f'a/o ink difference at 17px {before:.0%} -> {after:.0%}; marks, foot, tail, '
          f'{len(dict(Font.open(build_exciting.BUILD_ROOT / "full-v13" / build_exciting.UFO_NAME).kerning)) if (build_exciting.BUILD_ROOT / "full-v13" / build_exciting.UFO_NAME).exists() else "?"} '
          f'kerning pairs, and all 121 clock pairs')


def _contours(font: TTFont, name: str) -> list:
    glyph = font['glyf'][name]
    coordinates, end_points, _ = glyph.getCoordinates(font['glyf'])
    result, start = [], 0
    for end in end_points:
        points = coordinates[start:end + 1]
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        result.append((min(xs), min(ys), max(xs), max(ys)))
        start = end + 1
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--font', required=True, type=Path)
    check(parser.parse_args().font)
