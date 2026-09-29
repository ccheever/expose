#!/usr/bin/env python3
"""Validate the compiled v17 font, including the clearance used in display layouts."""
# @ref LLP 0164#v17-optical-finish-and-portable-latin — check the exported font, shaping and tracked spacing

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import unicodedata
from pathlib import Path

from fontTools.ttLib import TTFont
import uharfbuzz as hb

import gates
from v17_spacing import ink_rows

ROOT = Path(__file__).resolve().parents[3]
HANDOFF = ROOT / 'fonts/exciting/handoff'
OLD_HASH = '5cbc7534cf98adabff72b3b4aeb10dd19be75453e810295061d0bfb5b1bb9b57'


def shape(font, text, features=None):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, features or {})
    return [(g.codepoint, p.x_advance, p.y_advance, p.x_offset, p.y_offset)
            for g, p in zip(buf.glyph_infos, buf.glyph_positions)]


def kerning_subtables(font):
    table = font['GPOS'].table
    indices = {i for feature in table.FeatureList.FeatureRecord if feature.FeatureTag == 'kern'
               for i in feature.Feature.LookupListIndex}
    lookups = []
    for index in sorted(indices):
        lookup = table.LookupList.Lookup[index]
        subtables = []
        for subtable in lookup.SubTable:
            if lookup.LookupType == 9:
                assert subtable.ExtensionLookupType == 2
                subtable = subtable.ExtSubTable
            else:
                assert lookup.LookupType == 2
            if subtable.Format == 1:
                pairs = {a: {p.SecondGlyph: p for p in pairs.PairValueRecord}
                         for a, pairs in zip(subtable.Coverage.glyphs, subtable.PairSet)}
                subtables.append((1, pairs))
            else:
                assert subtable.Format == 2
                subtables.append((2, (set(subtable.Coverage.glyphs), subtable)))
        lookups.append(subtables)
    return lookups


def kern(lookups, a, b):
    adjustment = 0
    for lookup in lookups:
        for format_, data in lookup:
            if format_ == 1:
                pair = data.get(a, {}).get(b)
                if pair is None:
                    continue
            else:
                coverage, subtable = data
                if a not in coverage:
                    continue
                c1 = subtable.ClassDef1.classDefs.get(a, 0)
                c2 = subtable.ClassDef2.classDefs.get(b, 0)
                pair = subtable.Class1Record[c1].Class2Record[c2]
            v1, v2 = pair.Value1, pair.Value2
            adjustment += (getattr(v1, 'XAdvance', 0) - getattr(v1, 'XPlacement', 0)
                           + getattr(v2, 'XPlacement', 0))
            break
    return adjustment


def spacing_report(font):
    glyphset = font.getGlyphSet()
    names = [n for n in font.getGlyphOrder() if n != '.notdef' and font['hmtx'][n][0] > 0
             and font['glyf'][n].numberOfContours != 0]
    rows = {n: ink_rows(glyphset, n) for n in names}
    lookups = kerning_subtables(font)
    lowest = (float('inf'), '', '')
    checked = 0
    failures = []
    for a, b in itertools.product(names, repeat=2):
        shared = rows[a].keys() & rows[b].keys()
        if not shared:
            continue
        checked += 1
        gap = min(rows[b][y][0] - rows[a][y][1] for y in shared)
        gap += font['hmtx'][a][0] + kern(lookups, a, b)
        lowest = min(lowest, (gap, a, b))
        # The UFO guard reserves 50 units; tolerate <2 units of quadratic
        # conversion/rounding while still leaving >=18 after maximum tracking.
        if gap < 48:
            failures.append({'pair': [a, b], 'native_gap': round(gap, 3), 'tracked_gap': round(gap-30, 3)})
    assert not failures, failures[:20]
    return {'pairs': checked, 'glyphs': len(names), 'minimum_native_units': round(lowest[0], 3),
            'minimum_display_units': round(lowest[0]-30, 3), 'minimum_pair': list(lowest[1:]),
            'failures': failures}


def check(path: Path, counter_fit=True):
    old = HANDOFF / 'Exciting-Black-v16.ttf'
    assert hashlib.sha256(old.read_bytes()).hexdigest() == OLD_HASH, 'v16 must remain byte-identical'
    font = TTFont(path)
    old_font = TTFont(old)
    hb_font = hb.Font(hb.Face(path.read_bytes()))
    cmap = font.getBestCmap()
    assert set(old_font.getBestCmap()) <= set(cmap), 'existing coverage must not shrink'
    assert font['name'].getDebugName(5) == 'Version 0.170'
    assert font['OS/2'].sCapHeight == 710 and font['OS/2'].sxHeight == 576
    assert font['OS/2'].usWeightClass == 900
    assert font['glyf']['section'].numberOfContours == 2, 'section must have one clean eye, without a sliver contour'
    assert font['head'].yMax <= font['OS/2'].usWinAscent
    assert -font['head'].yMin <= font['OS/2'].usWinDescent
    features = {r.FeatureTag for tag in ('GSUB', 'GPOS') for r in font[tag].table.FeatureList.FeatureRecord}
    assert {'case', 'calt', 'kern', 'mark'} <= features, features
    assert 'GDEF' in font
    assert len({font['hmtx'][cmap[ord(c)]][0] for c in '0123456789'}) == 1
    widths = {sum(p[1] for p in shape(hb_font, f'{hour:02}:{minute:02}'))
              for hour in range(24) for minute in range(60)}
    assert widths == {3230}, widths
    for text in ['9:41', '10:08', '11:11', '20:20', '18:58']:
        assert 'colon.clock' in [font.getGlyphName(g) for g, *_ in shape(hb_font, text)]
    for text in ['A – Z', 'NOTE:', '(READY)', '«READY»']:
        assert shape(hb_font, text, {'case': True}) != shape(hb_font, text, {'case': False}), text
    for text in ['A–Z', 'A – Z']:
        assert 'endash.case' in [font.getGlyphName(g) for g, *_ in shape(hb_font, text, {'case': True})]
    normalized = 0
    for cp in cmap:
        text = chr(cp)
        decomposed = unicodedata.normalize('NFD', text)
        if decomposed != text:
            assert shape(hb_font, text) == shape(hb_font, decomposed), text
            normalized += 1
    mark_chars = [0x300, 0x301, 0x302, 0x303, 0x304, 0x306, 0x307,
                  0x308, 0x30a, 0x30b, 0x30c, 0x326, 0x327, 0x328]
    for cp in mark_chars:
        assert cp in cmap and font['hmtx'][cmap[cp]][0] == 0, hex(cp)
        shaped = shape(hb_font, 'X' + chr(cp))
        assert all(g != 0 for g, *_ in shaped), hex(cp)
    for text in ['j\u0301', 'i\u0301\u0304', 'X\u0301\u0304', 'ď ľ ť', 'ģ Ķ Ș']:
        assert all(g != 0 for g, *_ in shape(hb_font, text)), text
    assert any(g == 0 for g, *_ in shape(hb_font, 'Chào mừng')), 'scope stays selected Latin'
    print('Checking every advancing glyph pair, including contextual forms...', flush=True)
    spacing = spacing_report(font)
    counters = gates.counter_area_gate(path, font, fit='vertical') if counter_fit else None
    if counters is not None:
        assert counters['status'] == 'PASS', counters['summary']
    return {'font': str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else path.name,
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'preserved_v16_sha256': OLD_HASH,
            'glyphs': len(font.getGlyphOrder()), 'characters': len(cmap), 'features': sorted(features),
            'normalized_compositions': normalized, 'clock_width': 3230, 'clock_times_checked': 1440,
            'spacing': spacing, 'counters': counters['summary'] if counters else 'not run', 'passed': True}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--font', type=Path, default=HANDOFF / 'Exciting-Black-v17.ttf')
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    report = check(args.font.resolve())
    if args.out:
        args.out.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))
