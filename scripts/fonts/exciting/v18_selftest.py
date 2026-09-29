#!/usr/bin/env python3
"""Validate the compiled v18 font: every review change, preserved behaviour and tracked spacing."""
# @ref LLP 0164#v18-weight-construction-spacing-and-capital-context — measured review changes on the exported font

from __future__ import annotations

import argparse
import hashlib
import json
import math
import unicodedata
from pathlib import Path

from fontPens.flattenPen import FlattenPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
import uharfbuzz as hb

import gates
from v17_selftest import kerning_subtables, kern, shape, spacing_report
from v17_spacing import Edges, ink_rows

ROOT = Path(__file__).resolve().parents[3]
HANDOFF = ROOT / 'fonts/exciting/handoff'
V16_HASH = '5cbc7534cf98adabff72b3b4aeb10dd19be75453e810295061d0bfb5b1bb9b57'
V17_HASH = '6d5681681cea56cf2d5487c6ec9135538f02fb15e3aaa85ad9da630a012e4456'
# Latin-1 completion, dashes and review additions. U+00AD is deliberately absent:
# shapers hide the default-ignorable soft hyphen, and a mapped glyph would show
# mid-word in renderers that do not.
NEW_CODEPOINTS = [0xA4, 0xA6, 0xA8, 0xAC, 0xAF, 0xB2, 0xB3, 0xB4, 0xB8, 0xB9, 0xBC, 0xBD, 0xBE,
                  0x237, 0x2010, 0x2011, 0x2012, 0x2015, 0x2030, 0x2194]
# v17's fitted 17px counter minima; v18 must not lose any of them.
V17_COUNTERS = {'o': (18,), 'e': (11,), 'A': (6,), 'B': (10, 10), '4': (8,), '8': (9, 8)}


def edges(font, name):
    glyphset = font.getGlyphSet()
    recording = DecomposingRecordingPen(glyphset)
    glyphset[name].draw(recording)
    pen = Edges()
    recording.replay(FlattenPen(pen, approximateSegmentLength=2))
    return pen.edges


def runs(font, name, *, y=None, x=None):
    """Ink runs along a horizontal (y=) or vertical (x=) line, as (start, length)."""
    hits = []
    for (x0, y0), (x1, y1) in edges(font, name):
        if y is not None and (y0 <= y < y1 or y1 <= y < y0):
            hits.append(x0 + (x1 - x0) * (y - y0) / (y1 - y0))
        if x is not None and (x0 <= x < x1 or x1 <= x < x0):
            hits.append(y0 + (y1 - y0) * (x - x0) / (x1 - x0))
    hits.sort()
    return [(round(a), round(b - a)) for a, b in zip(hits[::2], hits[1::2])]


def contours(font, name):
    glyph = font['glyf'][name]
    coords, ends, flags = glyph.getCoordinates(font['glyf'])
    start, out = 0, []
    for end in ends:
        out.append((list(coords[start:end + 1]), list(flags[start:end + 1])))
        start = end + 1
    return out


def area(points):
    return 0.5 * sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]))


def facing_gap(font, lookups, rows, a, b):
    shared = rows[a].keys() & rows[b].keys()
    return min(rows[b][y][0] - rows[a][y][1] for y in shared) + font['hmtx'][a][0] + kern(lookups, a, b)


def check(path: Path, counter_fit=True):
    for name, expected in (('Exciting-Black-v16.ttf', V16_HASH), ('Exciting-Black-v17.ttf', V17_HASH)):
        assert hashlib.sha256((HANDOFF / name).read_bytes()).hexdigest() == expected, f'{name} must stay byte-identical'
    font, old = TTFont(path), TTFont(HANDOFF / 'Exciting-Black-v17.ttf')
    hb_font = hb.Font(hb.Face(path.read_bytes()))
    cmap, old_cmap = font.getBestCmap(), old.getBestCmap()
    names = font.getGlyphOrder()
    glyph = lambda text: [names[g] for g, *_ in shape(hb_font, text)]
    assert set(old_cmap) <= set(cmap), 'coverage must not shrink'
    assert set(NEW_CODEPOINTS) <= set(cmap), sorted(set(NEW_CODEPOINTS) - set(cmap))
    assert 0xAD not in cmap, 'the soft hyphen stays unmapped (default-ignorable)'
    assert cmap[0x2010] == cmap[0x2011] == cmap[0x2D] == 'hyphen' and cmap[0x2015] == 'emdash'
    assert font['name'].getDebugName(5) == 'Version 0.180'
    assert font['OS/2'].sCapHeight == 710 and font['OS/2'].sxHeight == 576 and font['OS/2'].usWeightClass == 900
    assert font['head'].yMax <= font['OS/2'].usWinAscent and -font['head'].yMin <= font['OS/2'].usWinDescent

    # Topology of the redrawn and added glyphs.
    expected_contours = {'section': 2, 'percent': 5, 'perthousand': 7, 'at': 2, 'eth': 2, 'eight': 3,
                         'A': 2, 'AE': 2, 'onequarter': 4, 'onehalf': 3, 'threequarters': 4,
                         'ordfeminine': 3, 'currency': 2, 'r': 1, 'sterling': 1, 'asciitilde': 1}
    for name, count in expected_contours.items():
        assert font['glyf'][name].numberOfContours == count, (name, font['glyf'][name].numberOfContours)
    for name in ('i', 'j', 'ij'):
        dots = [c for c in contours(font, name) if min(p[1] for p in c[0]) > font['OS/2'].sxHeight]
        assert dots and all(any(not flag & 1 for flag in flags) for _, flags in dots), f'{name} dot is not rounded'

    # Weight: arrows and percent carry letter colour (v17: 93 and 101 units).
    shaft = runs(font, 'arrowright', x=300)
    assert len(shaft) == 1 and shaft[0][1] >= 120, shaft
    stem = runs(font, 'arrowup', y=300)
    assert len(stem) == 1 and stem[0][1] >= 120, stem
    ring_row = runs(font, 'percent', y=530)
    assert ring_row[0][1] >= 110 and ring_row[1][1] >= 110, ring_row
    assert runs(font, 'percent', y=355)[0][1] >= 130, 'percent diagonal'

    # A: a full-weight crossbar under a narrower flat apex, same counter.
    top = sorted(x for x, y in contours(font, 'A')[0][0] if y == 710)
    assert top[-1] - top[0] <= 230, top
    bar = [r for r in runs(font, 'A', x=font['hmtx']['A'][0] // 2) if r[0] < 400]
    assert len(bar) == 1 and 140 <= bar[0][1] <= 160, bar
    counter = lambda f: abs(min(area(pts) for pts, _ in contours(f, 'A')))
    assert counter(font) >= 0.95 * counter(old), (counter(font), counter(old))
    # AE: the A crossbar and the E middle arm are one horizontal.
    ae = font['hmtx']['AE'][0]
    stem_left = runs(font, 'AE', y=600)[-1][0]  # the E stem (with its top arm) is the last run
    left_bar = [r for r in runs(font, 'AE', x=stem_left - 15) if 100 < r[0] < 500]
    right_bar = [r for r in runs(font, 'AE', x=round(ae * 0.8)) if 100 < r[0] < 500]
    assert left_bar and right_bar and abs(left_bar[0][0] - right_bar[0][0]) <= 2 \
        and abs(left_bar[0][1] - right_bar[0][1]) <= 2, (left_bar, right_bar)
    # 8: the lower counter is at least as tall as the upper (v17: 129 under 167).
    counters8 = sorted((min(p[1] for p in pts), max(p[1] for p in pts)) for pts, _ in contours(font, 'eight')[1:])
    heights = [hi - lo for lo, hi in counters8]
    assert heights[0] >= 0.95 * heights[1], counters8
    # r: level underside to the terminal (v17 drooped ~30 units).
    xmax = font['glyf']['r'].xMax
    underside = lambda x: max(start for start, length in runs(font, 'r', x=x) if start > 300)
    assert abs(underside(xmax - 8) - underside(xmax - 120)) <= 3
    # eth: a real bowl and ascender, one piece to the ascender line.
    assert font['glyf']['eth'].yMax == 781

    # Spacing: capital room and solved kerning.
    hmtx = font['hmtx']
    assert hmtx['H'][0] > old['hmtx']['H'][0] and hmtx['n'][0] == old['hmtx']['n'][0]
    lookups = kerning_subtables(font)
    glyphset = font.getGlyphSet()
    rows = {n: ink_rows(glyphset, n) for n in {'A', 'V', 'W', 'Y', 'T', 'L', 'H', 'o', 'e', 'a', 'period', 'quoteright'}}
    gap = lambda a, b: facing_gap(font, lookups, rows, a, b)
    for pair in ('AV', 'VA', 'AW', 'WA', 'AY', 'YA'):
        assert 145 <= gap(*pair) <= 175, (pair, gap(*pair))
    for pair in ('LT', 'LV', 'LW', 'LY'):
        assert 135 <= gap(*pair) <= 170, (pair, gap(*pair))
    for right in 'oea':
        assert gap('Y', right) <= 150, ('Y' + right, gap('Y', right))
    period_left = min(x for pts, _ in contours(font, 'period') for x, _ in pts)
    for left in ('T', 'P', 'F', 'V', 'Y'):
        overhang_end = font['glyf'][left].xMax
        assert hmtx[left][0] + kern(lookups, left, 'period') + period_left < overhang_end, f'{left}. not tucked'
    l_stem = max(start + length for start, length in runs(font, 'L', y=500))
    quote_left = min(x for pts, _ in contours(font, 'quoteright') for x, _ in pts)
    assert 120 <= hmtx['L'][0] + kern(lookups, 'L', 'quoteright') + quote_left - l_stem <= 180

    # Capital context chosen without feature requests; text keeps text forms.
    expectations = {
        'WARNING: LOW': ['colon.case', 'space.case'], 'PIN:': ['colon.case'], 'ERROR 404:': ['colon.case'],
        '¡HOLA!': ['exclamdown.case'], '¿QUÉ?': ['questiondown.case'], 'START · RESTART': ['periodcentered.case', 'space.case'],
        'COL·LECCIÓ': ['periodcentered.case'], 'FASTBOOT MODE': ['space.case'], 'STEP 2 OF 3': ['space.case'],
        'WI‑FI': ['hyphen.case'],
    }
    for text, forms in expectations.items():
        shaped = glyph(text)
        assert all(form in shaped for form in forms), (text, shaped)
    for text in ('Note: 5', '¡Hola!', 'Get Started', 'Battery · 4%', 'Wi‑Fi'):
        shaped = glyph(text)
        assert not any(n.endswith('.case') for n in shaped) and 'space.case' not in shaped, (text, shaped)
    for text in ('Wi‑Fi', 'x²', '½', '4‰', 'A↔B', 'ȷ'):
        assert all(g != 0 for g, *_ in shape(hb_font, text)), text
    for text in ('¡A', '·', ' '):  # contexts too short for calt; explicit case applies
        assert shape(hb_font, text, {'case': True}) != shape(hb_font, text, {'case': False}), text

    # Behaviour retained from v17: clocks, contextual colon and dashes, marks, NFC/NFD.
    widths = {sum(p[1] for p in shape(hb_font, f'{h:02}:{m:02}')) for h in range(24) for m in range(60)}
    assert widths == {3230}, widths
    for text in ['9:41', '10:08', '11:11', '20:20', '18:58']:
        assert 'colon.clock' in glyph(text)
    normalized = 0
    for cp in cmap:
        decomposed = unicodedata.normalize('NFD', chr(cp))
        if decomposed != chr(cp):
            assert shape(hb_font, chr(cp)) == shape(hb_font, decomposed), chr(cp)
            normalized += 1
    for cp in [0x300, 0x301, 0x302, 0x303, 0x304, 0x306, 0x307, 0x308, 0x30a, 0x30b, 0x30c, 0x326, 0x327, 0x328]:
        assert cp in cmap and hmtx[cmap[cp]][0] == 0, hex(cp)
    assert any(g == 0 for g, *_ in shape(hb_font, 'Chào mừng')), 'scope stays selected Latin'

    print('Checking every advancing glyph pair, including contextual forms...', flush=True)
    spacing = spacing_report(font)
    counters = gates.counter_area_gate(path, font, fit='vertical') if counter_fit else None
    if counters is not None:
        assert counters['status'] == 'PASS', counters['summary']
        for letter, minima in V17_COUNTERS.items():
            measured = [c['minimum_sampled_counter_area_px2'] for c in
                        counters['measurements']['glyphs'][letter]['dark']['counters'].values()]
            assert all(m >= v for m, v in zip(measured, minima)), (letter, measured, minima)
    features = {r.FeatureTag for tag in ('GSUB', 'GPOS') for r in font[tag].table.FeatureList.FeatureRecord}
    return {'font': str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else path.name,
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'preserved_v17_sha256': V17_HASH, 'preserved_v16_sha256': V16_HASH,
            'glyphs': len(names), 'characters': len(cmap), 'new_codepoints': [f'U+{c:04X}' for c in NEW_CODEPOINTS],
            'features': sorted(features), 'normalized_compositions': normalized,
            'clock_width': 3230, 'clock_times_checked': 1440, 'spacing': spacing,
            'counters': counters['summary'] if counters else 'not run', 'passed': True}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--font', type=Path, default=HANDOFF / 'Exciting-Black-v18.ttf')
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    report = check(args.font.resolve())
    if args.out:
        args.out.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))
