#!/usr/bin/env python3
"""Check v14 counter survival, ae/oe distinction, and compatibility with v13."""
# @ref LLP 0164#counter-opening-and-curve-finish [tests] — optical edits must survive pixel phases and preserve layout

from __future__ import annotations

import argparse
from pathlib import Path

from fontTools.ttLib import TTFont
import uharfbuzz as hb

import build_exciting
import coverage_selftest
import gates
from legibility_selftest import ink_difference


CHANGED = {'e', 'egrave', 'eacute', 'ecircumflex', 'edieresis',
           'ae', 'oe', 's', 'S', 'dollar', 'g'}


def check(font_path: Path) -> None:
    font_path = font_path.resolve()
    baseline_path = build_exciting.REPO_ROOT / 'fonts/exciting/handoff/Exciting-Regular-v13.ttf'
    current, baseline = TTFont(font_path), TTFont(baseline_path)
    coverage_selftest.check(font_path, baseline_path, CHANGED)
    assert current.getGlyphOrder() == baseline.getGlyphOrder()
    assert current.getBestCmap() == baseline.getBestCmap()
    actual = {name for name in baseline.getGlyphOrder()
              if coverage_selftest.outline(current, name) != coverage_selftest.outline(baseline, name)}
    assert actual == CHANGED, actual ^ CHANGED
    assert all(current['hmtx'][name][0] == baseline['hmtx'][name][0]
               for name in baseline.getGlyphOrder()), 'advance width changed'
    assert current.getTableData('GPOS') == baseline.getTableData('GPOS'), 'kerning changed'
    for table, fields in [('hhea', ('ascent', 'descent', 'lineGap')),
                          ('OS/2', ('sTypoAscender', 'sTypoDescender', 'sTypoLineGap',
                                    'usWinAscent', 'usWinDescent', 'usWeightClass'))]:
        for field in fields:
            assert getattr(current[table], field) == getattr(baseline[table], field), field

    # Pin the v14 e/o contract; later A/B/4/8 floors have their own negative control.
    reports = [gates.counter_area_gate(path, font, glyphs=('o', 'e'))
               for path, font in [(baseline_path, baseline), (font_path, current)]]
    before_gate, after_gate = reports
    assert before_gate['status'] == 'FAIL' and before_gate['measurements']['failed_glyphs'] == ['e']
    assert after_gate['status'] == 'PASS', after_gate['summary']
    for polarity in ('dark', 'light'):
        before_e = before_gate['measurements']['glyphs']['e'][polarity]
        after_e = after_gate['measurements']['glyphs']['e'][polarity]
        assert len(after_e['samples']) == 16
        assert after_e['minimum_sampled_counter_area_px2'] >= 8
        assert after_e['minimum_sampled_counter_area_px2'] > before_e['minimum_sampled_counter_area_px2']

    # Measured on an independent rasterizer: joined a must no longer look like joined o.
    before = ink_difference(baseline_path, 'æ', 'œ', 17)
    after = ink_difference(font_path, 'æ', 'œ', 17)
    # v13 is about 6%, v14 about 15%; retain a margin below the new drawing.
    assert before < 0.10 and after > max(0.12, 2 * before), (before, after)
    for name in CHANGED:
        assert current['glyf'][name].numberOfContours == baseline['glyf'][name].numberOfContours, name

    # Subset builds must use the same revised bases, even when those bases are not exported.
    names = ['eacute', 'edieresis', 'ae', 'oe', 's', 'S', 'dollar', 'g', 'T', 'V']
    ufo_path, _, _, _ = build_exciting.expand_ufo(identifier='optical-selftest-subset', glyph_names=names)
    subset_path = ufo_path.parent / build_exciting.TTF_NAME
    build_exciting.build_ttf(ufo_path, subset_path)
    subset = TTFont(subset_path)
    for name in names:
        assert coverage_selftest.outline(subset, name) == coverage_selftest.outline(current, name), name
    full_hb, old_hb, subset_hb = [hb.Font(hb.Face(path.read_bytes()))
                                 for path in (font_path, baseline_path, subset_path)]
    for text in ['Té', 'Væ', 'Vœ', 'Sg']:
        # Glyph IDs can differ in the subset; compare all positioning fields.
        assert [p[1:] for p in coverage_selftest.shape(subset_hb, text)] == [
            p[1:] for p in coverage_selftest.shape(full_hb, text)], text
    for first in '0123456789:':
        for second in '0123456789:':
            text = first + second
            assert coverage_selftest.shape(full_hb, text) == coverage_selftest.shape(old_hb, text), text
    print(f'PASS: exactly {len(CHANGED)} outlines changed; all advances, kerning, coverage, '
          f'line metrics and 121 clock pairs preserved; 54 NFC/NFD accent pairs and subsets; '
          f'ae/oe ink difference {before:.0%} -> {after:.0%}; {after_gate["summary"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--font', required=True, type=Path)
    check(parser.parse_args().font)
