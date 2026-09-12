#!/usr/bin/env python3
"""Check the v11 optical edits and real OpenType kerning behavior."""
# @ref LLP 0164#optical-polish-and-kerning [tests] — scope, family inheritance, subsets, and tabular layout

from __future__ import annotations

import argparse
import copy
from pathlib import Path

from fontTools.ttLib import TTFont
from ufoLib2 import Font
import uharfbuzz as hb

import accents
import build_exciting
import coverage_selftest
import expand
import kerning


def shape_width(font, text, enabled=True):
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    hb.shape(font, buffer, {'kern': enabled})
    return sum(position.x_advance for position in buffer.glyph_positions)


def check(font_path):
    baseline_path = build_exciting.REPO_ROOT / 'fonts/exciting/handoff/Exciting-Regular-v10.ttf'
    config = expand.load_config()
    outlines = {'K', 'k', 'Q', 'three', 'five', 'a', 'e', 'g', 'at', 'ampersand', 'percent',
                'quoteleft', 'quoteright', 'quotedblleft', 'quotedblright'}
    outlines.update(name for name, (_, base, _) in accents.recipes(config).items() if base in {'a', 'e'})
    advances = {'r', 'quoteleft', 'quoteright', 'quotedblleft', 'quotedblright'}
    coverage_selftest.check(font_path, baseline_path, outlines | advances)
    current, baseline = TTFont(font_path), TTFont(baseline_path)
    assert current.getBestCmap() == baseline.getBestCmap()
    actual_outlines = {name for name in baseline.getGlyphOrder()
                       if coverage_selftest.outline(current, name) != coverage_selftest.outline(baseline, name)}
    actual_advances = {name for name in baseline.getGlyphOrder()
                       if current['hmtx'][name][0] != baseline['hmtx'][name][0]}
    assert actual_outlines == outlines, (actual_outlines - outlines, outlines - actual_outlines)
    assert actual_advances == advances, actual_advances
    assert 'GPOS' in current
    shaped_font = hb.Font(hb.Face(font_path.read_bytes()))
    for text, adjustment in [('AV', -45), ('To', -60), ('Té', -60), ('Tè', -60),
                             ('Wä', -25), ('VÀ', -45), ('“A', -25), ('r.', -30)]:
        assert shape_width(shaped_font, text) - shape_width(shaped_font, text, False) == adjustment, text
    for a in '0123456789:':
        for b in '0123456789:':
            assert shape_width(shaped_font, a+b) == shape_width(shaped_font, a+b, False)
    for text in ['12:34', '10:08', '17', '28', '00', '11']:
        old_font = hb.Font(hb.Face(baseline_path.read_bytes()))
        assert shape_width(shaped_font, text) == shape_width(old_font, text)

    # Compile a two-letter subset and verify it keeps the same accented pair.
    identifier = 'polish-selftest-subset'
    ufo_path, _, _, _ = build_exciting.expand_ufo(identifier=identifier, glyph_names=['T', 'eacute'])
    subset_path = ufo_path.parent / 'Exciting-Regular.ttf'
    build_exciting.build_ttf(ufo_path, subset_path)
    subset_font = hb.Font(hb.Face(subset_path.read_bytes()))
    assert shape_width(subset_font, 'Té') == shape_width(shaped_font, 'Té')
    assert dict(Font.open(ufo_path).kerning) == {('T', 'eacute'): -60, ('eacute', 'T'): -20}

    invalid = copy.deepcopy(config)
    invalid['kerning'] = [{'left': ['missingGlyph'], 'right': ['A'], 'adjust': -.02}]
    try:
        kerning.apply(Font(), invalid)
        raise AssertionError('unknown kerning glyph accepted')
    except expand.ExpansionError:
        pass
    glyph = expand.load_json(build_exciting.DEFAULT_SKELETON_DIR / 'r.json')
    glyph['spacing']['right_adjust'] = -.2
    try:
        expand.expand_glyph(glyph, expand.resolve_knobs(config))
        raise AssertionError('negative sidebearing accepted')
    except expand.ExpansionError:
        pass
    print(f'PASS: exactly {len(outlines)} optical outlines and {len(advances)} advances changed; '
          'GPOS pair values, accented families, all clock pairs, subsets, and invalid inputs')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--font', required=True, type=Path)
    check(parser.parse_args().font)
