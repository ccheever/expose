#!/usr/bin/env python3
"""Check v12's narrow outline scope, extended coverage, and shaped spacing."""
# @ref LLP 0164#legibility-extensions-and-runtime-shaping [tests] — keep approved forms and clock widths stable

from __future__ import annotations

import argparse
from pathlib import Path

from fontTools.ttLib import TTFont
from ufoLib2 import Font
import uharfbuzz as hb

import accents
import build_exciting
import coverage_selftest
import expand
from polish_selftest import shape_width


EXTENSIONS = 'ÆæŒœØøß°×÷©®™«»'


def check(font_path: Path) -> None:
    baseline_path = build_exciting.REPO_ROOT / 'fonts/exciting/handoff/Exciting-Regular-v11.ttf'
    config = expand.load_config()
    changed = {'I', 'm', 'w'}
    changed.update(name for name, (_, base, _) in accents.recipes(config).items() if base == 'I')
    coverage_selftest.check(font_path, baseline_path, changed)
    current, baseline = TTFont(font_path), TTFont(baseline_path)
    cmap = current.getBestCmap()
    assert set(cmap) - set(baseline.getBestCmap()) == set(map(ord, EXTENSIONS))
    actual_outlines = {name for name in baseline.getGlyphOrder()
                       if coverage_selftest.outline(current, name) != coverage_selftest.outline(baseline, name)}
    actual_advances = {name for name in baseline.getGlyphOrder()
                       if current['hmtx'][name][0] != baseline['hmtx'][name][0]}
    assert actual_outlines == changed, actual_outlines
    assert actual_advances == changed, actual_advances
    assert current['hmtx']['I'][0] > current['hmtx']['l'][0]

    shaped = hb.Font(hb.Face(font_path.read_bytes()))
    old_shaped = hb.Font(hb.Face(baseline_path.read_bytes()))
    for character in EXTENSIONS:
        glyphs = coverage_selftest.shape(shaped, character)
        assert len(glyphs) == 1 and glyphs[0][0] != 0, character
    for text, adjustment in [('AV', -45), ('Té', -60), ('Wä', -25),
                             ('Tæ', -60), ('Tœ', -60), ('Tø', -60),
                             ('VÆ', -45), ('æT', -20), ('œY', -20), ('øT', -20)]:
        assert shape_width(shaped, text) - shape_width(shaped, text, False) == adjustment, text
    # Æ ends in E: it must not inherit the right-hand diagonal of A.
    assert shape_width(shaped, 'ÆV') == shape_width(shaped, 'ÆV', False)
    for a in '0123456789:':
        for b in '0123456789:':
            assert shape_width(shaped, a+b) == shape_width(shaped, a+b, False)
            assert shape_width(shaped, a+b) == shape_width(old_shaped, a+b)

    # Build all extensions without their source letters in the output.
    names = config['inventory']['stage_extended'] + ['T', 'V']
    ufo_path, _, _, _ = build_exciting.expand_ufo(identifier='finish-selftest-subset', glyph_names=names)
    subset_path = ufo_path.parent / 'Exciting-Regular.ttf'
    build_exciting.build_ttf(ufo_path, subset_path)
    subset = hb.Font(hb.Face(subset_path.read_bytes()))
    for text in list(EXTENSIONS) + ['Tæ', 'Tœ', 'Tø', 'VÆ', 'æT', 'øT']:
        assert shape_width(subset, text) == shape_width(shaped, text)
    pairs = dict(Font.open(ufo_path).kerning)
    assert pairs[('T', 'oe')] == -60 and ('AE', 'V') not in pairs
    print('PASS: exactly 7 existing outlines/advances changed; 15 new characters; '
          'asymmetric ligature kerning, independent extension subsets, and all 121 clock pairs')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--font', required=True, type=Path)
    check(parser.parse_args().font)
