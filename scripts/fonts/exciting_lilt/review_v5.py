#!/usr/bin/env python3
"""Measure and proof the v5 revision against the preserved v4."""
# @ref LLP 0159#lilt-v5-curved-ends-punctuation-and-capital-rhythm — inspect the changes in words and at scale
from __future__ import annotations

import hashlib
import itertools
import json
import math
from pathlib import Path
import subprocess
import tempfile

from PIL import Image, ImageDraw
from fontTools.ttLib import TTFont
import pathops

import proof
from build import CAPITAL_ROOM
from review_v2 import kerning_xml, sections, widths, render_harness
from review_v3 import glyph, text, credit
from validate import shape

OUT = proof.OUT / 'versions/v5'
FONTS = {'v4': proof.V4, 'v5': proof.V5}
# Curved free cuts as authored in build.py (inner point first), before the
# capital spacing shift that make_ufo applies afterwards.
CURVED = {
    'c': [((452, 424), (515, 488)), ((460, 158), (537, 72))], 'e': [((479, 143), (544, 82))],
    's': [((407, 436), (457, 511)), ((97, 133), (35, 61))], 'a': [((129, 429), (74, 494))],
    'r': [((389, 423), (411, 550))], 'f': [((350, 657), (376, 745))], 't': [((366, 107), (392, 26))],
    'j': [((-6, -111), (-24, -200))], 'g': [((121, -54), (66, -132))], 'y': [((65, -105), (36, -195))],
    'C': [((610, 528), (694, 602)), ((614, 199), (702, 126))], 'G': [((610, 528), (694, 602))],
    'J': [((136, 190), (29, 145))], 'S': [((544, 554), (605, 632)), ((97, 191), (26, 112))],
    '2': [((150, 515), (40, 552))], '3': [((126, 570), (67, 650)), ((99, 167), (37, 87))],
    '5': [((109, 166), (44, 88))], '6': [((519, 578), (577, 659))], '9': [((132, 138), (74, 57))],
    '?': [((135, 530), (28, 569))],
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def face_width(path, a, b, inset=8):
    """Stroke width across a terminal, measured along the cut line `inset` inside it."""
    angle = math.atan2(b[1] - a[1], b[0] - a[0])
    rotated = path.transform(math.cos(-angle), math.sin(-angle), -math.sin(-angle), math.cos(-angle), 0, 0)
    ax = a[0] * math.cos(-angle) - a[1] * math.sin(-angle)
    ay = a[0] * math.sin(-angle) + a[1] * math.cos(-angle)
    length = math.dist(a, b)
    best = 0
    for side in (inset, -inset):
        for left, right in sections(rotated, ay + side):
            overlap = min(right, ax + length) - max(left, ax)
            if overlap > length * .5:
                best = max(best, right - left)
    return round(best, 2)


def measure():
    faces = {label: TTFont(path) for label, path in FONTS.items()}
    before, after = faces['v4'], faces['v5']
    report = {'font_sha256': {label: sha(path) for label, path in FONTS.items()},
              'measurement_note': 'Built TTF outlines. Terminal widths are taken 8 units inside each named cut.'}
    report['curved_terminals'] = {}
    for char, cuts in CURVED.items():
        shift = CAPITAL_ROOM.get(char, (0, 0))[0]
        rows = []
        for a, b in cuts:
            pair = {'v4': face_width(glyph(before, char), a, b),
                    'v5': face_width(glyph(after, char), (a[0] + shift, a[1]), (b[0] + shift, b[1]))}
            assert pair['v5'] >= pair['v4'] + 7, (char, a, b, pair)
            assert pair['v5'] <= pair['v4'] + 16, (char, a, b, pair)
            rows.append({'cut': [a, b], **pair})
        report['curved_terminals'][char] = rows
    # Round letters now sit with their siblings instead of above them.
    report['round_weights'] = {}
    for char, y in [('o', 274), ('O', 358), ('Q', 358), ('c', 274), ('e', 200), ('b', 274), ('C', 358), ('D', 358)]:
        report['round_weights'][char] = {label: [round(w, 2) for w in widths(face, char, y)] for label, face in faces.items()}
    o5, big5 = report['round_weights']['o']['v5'], report['round_weights']['O']['v5']
    assert all(129 <= w <= 133 for w in o5), o5
    assert all(136 <= w <= 140 for w in big5), big5
    # Q's tail stays out of the counter: its counter equals O's.
    q_counter = [abs(c.area) for c in glyph(after, 'Q').contours]
    o_counter = [abs(c.area) for c in glyph(after, 'O').contours]
    report['Q'] = {'v5_contour_areas': sorted(round(a) for a in q_counter),
                   'O_contour_areas': sorted(round(a) for a in o_counter)}
    assert min(q_counter) == min(o_counter), report['Q']
    # Comma and quotes share the period's round head.
    period = glyph(after, '.').bounds
    comma = glyph(after, ',').bounds
    report['punctuation'] = {'period_bounds': period, 'comma_bounds': comma,
                             'quoteright_bounds': glyph(after, '’').bounds,
                             'quoteleft_bounds': glyph(after, '‘').bounds}
    assert abs(comma[3] - period[3]) < 1 and comma[1] < -140
    # Capital rhythm: bounds and waist sidebearings.
    report['capital_sidebearings'] = {}
    for char in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
        pair = {}
        for label, face in faces.items():
            b = glyph(face, char).bounds
            width = face['hmtx'][face.getBestCmap()[ord(char)]][0]
            pair[label] = {'left': round(b[0]), 'right': round(width - b[2]), 'advance': width}
        dl, dr = CAPITAL_ROOM[char]
        assert pair['v5']['advance'] == pair['v4']['advance'] + dl + dr, (char, pair)
        report['capital_sidebearings'][char] = pair
    h_waist = {label: [round(face['hmtx'][face.getBestCmap()[ord('H')]][0] - s[1], 2) if i else round(s[0], 2)
                       for i, s in enumerate(sections(glyph(face, 'H'), 358)[::2])]
               for label, face in faces.items()}
    report['H_waist_sidebearings'] = h_waist
    # Slovak Ľ keeps its mark beside the stem, inside the letter.
    lcaron = glyph(after, 'Ľ')
    parts = sorted(lcaron.contours, key=lambda c: c.bounds[0])
    mark = max(parts, key=lambda c: c.bounds[1])
    report['Lcaron'] = {'mark_bounds': mark.bounds, 'advance': after['hmtx'][after.getBestCmap()[ord('Ľ')]][0],
                        'L_advance': after['hmtx'][after.getBestCmap()[ord('L')]][0]}
    assert report['Lcaron']['advance'] == report['Lcaron']['L_advance']
    assert mark.bounds[0] < 260, mark.bounds
    # Unchanged: lowercase and figure advances, kerning lookups, the untouched outlines.
    cmap = after.getBestCmap()
    for ch in 'abcdefghijklmnopqrstuvwxyz0123456789:':
        assert after['hmtx'][cmap[ord(ch)]][0] == before['hmtx'][cmap[ord(ch)]][0], ch
    for ch in '0478:bdhkmnpquvwxz':
        n = cmap[ord(ch)]
        assert after['glyf'][n].compile(after['glyf']) == before['glyf'][n].compile(before['glyf']), ch
    assert kerning_xml(after) == kerning_xml(before)
    assert after.getBestCmap() == before.getBestCmap()
    report['layout'] = ('Lowercase, figure and punctuation advances unchanged; capitals gain '
                        'CAPITAL_ROOM; kerning lookups identical to v4.')
    chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'
    report['pair_ink_clearance'] = {'pairs_per_version': len(chars) ** 2, 'area_tolerance_units2': .1}
    for label, face in faces.items():
        paths = {c: glyph(face, c) for c in chars}
        data = FONTS[label].read_bytes()
        collisions = {}
        for a, b in itertools.product(chars, repeat=2):
            run = shape(data, a + b)
            dx = run[0][1]
            pa, pb = paths[a], paths[b]
            if pa.bounds[2] <= pb.bounds[0] + dx:
                continue
            overlap = pathops.op(pa, pb.transform(1, 0, 0, 1, dx, 0), pathops.PathOp.INTERSECTION)
            if abs(overlap.area) > .1:
                collisions[a + b] = round(abs(overlap.area), 2)
        assert not collisions, (label, collisions)
        report['pair_ink_clearance'][label + '_collisions'] = collisions
    validation = json.loads((OUT / 'validation.json').read_text())
    assert validation['font_sha256'] == report['font_sha256']['v5'], 'Run validate.py first.'
    report['clocks'] = validation['clocks']
    report['phase_counter_minima'] = {char: {p: v[p]['minimum_sampled_counter_area_px2'] for p in ('dark', 'light')}
                                      for char, v in validation['phase_counters']['measurements']['glyphs'].items()}
    (OUT / 'drawing-review-v5.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print('PASS: curved ends, round weights, Q, punctuation, capital room, Ľ, layout and pair clearance.')


def comparison():
    im = Image.new('RGB', (2000, 1890), proof.PAPER)
    d = ImageDraw.Draw(im)
    text(im, 55, 64, 'Exciting Lilt / drawing review 05', 34, 'v5')
    text(im, 55, 110, 'Curved ends join the terminal language. Rounder punctuation. Capitals get their own room.', 23)
    d.line((1000, 148, 1000, 1650), fill='#cbd1c1', width=1)
    for x, face, label in [(55, 'v4', 'V4 / PRESERVED'), (1055, 'v5', 'V5 / CURVES, PUNCTUATION, CAPITALS')]:
        text(im, x, 176, label, 16, weight=600)
        for y, size, s in [(308, 112, 'c e s a r'), (432, 106, 'C G S J Q'), (558, 100, '2 3 5 6 9 ?'),
                           (698, 112, 'Hello, you.'), (818, 89, 'Let’s go; “yes.”'),
                           (933, 75, 'HOLD ON — RESTART'), (1042, 84, 'moon room book'), (1154, 79, 'Quiet Quay'),
                           (1270, 69, 'Welcome back.'), (1350, 48, 'A little more life.'),
                           (1413, 32, 'Your files are safe. Restart?'), (1460, 24, 'LOW BATTERY — 4% · Ľubica · 10:08'),
                           (1496, 17, 'Good things ahead. Something interrupted startup.'),
                           (1562, 35, 'ĽUDIA · Œ Ø Ð Þ · “Oh,” she said.'), (1632, 48, 'OOHOO nnonn')]:
            advance = text(im, x, y, s, size, face)
            assert advance < 930, (s, advance)
    text(im, 55, 1709, 'o 139 → 131 · O 148 → 138 · curved ends +7–16 units · capitals: straight +20, round +8, open +6', 23)
    credit(im, 1775)
    text(im, 55, 1850, 'HarfBuzz / FreeType composition. The native-size sheet uses the shipping rasterizer.', 17, color=proof.MUTED)
    im.save(OUT / 'drawing-review-v5.png')


def details():
    im = Image.new('RGB', (2500, 2190), proof.PAPER)
    for x, face, label in [(55, 'v4', 'V4 / PRESERVED'), (1305, 'v5', 'V5 / CURVED ENDS, ROUND COMMA, Q')]:
        text(im, x, 54, label, 18, weight=600)
        text(im, x, 635, 'ce', 700, face)
        text(im, x, 1265, 'Q,', 700, face)
        text(im, x, 2030, 'S2', 700, face)
    credit(im, 2110)
    text(im, 55, 2175, '700px HarfBuzz / FreeType detail. Physical-device review remains open.', 17, color=proof.MUTED)
    im.save(OUT / 'terminal-detail-v5.png')


def shipping():
    binary = render_harness.harness_binary()
    strings = ['c e s a  C G S  2 3 5 6 9',
               'Hello, you. Let’s go.',
               'HOLD ON  Quiet Quay  moon',
               'Good things ahead. 10:08']
    with tempfile.TemporaryDirectory(prefix='lilt-v5-') as td:
        td = Path(td)
        jobs = []
        rows = []
        for polarity in ('dark', 'light'):
            for size in (17, 24, 32, 48):
                for s in strings:
                    pair = []
                    for path in FONTS.values():
                        out = td / f'{len(jobs)}.ppm'
                        jobs.append({'font': str(path), 'text': s, 'size_px': size, 'polarity': polarity,
                                     'padding_px': 8, 'out': str(out)})
                        pair.append(out)
                    rows.append((polarity, size, s, pair))
        batch = td / 'jobs.json'
        batch.write_text(json.dumps({'jobs': jobs}))
        subprocess.run([str(binary), '--batch', str(batch)], check=True, capture_output=True)
        im = Image.new('RGB', (2200, 2800), '#eeeeee')
        y = 38
        text(im, 24, y, 'Native shipping rasterizer / zero tracking', 24)
        y += 48
        text(im, 215, y, 'V4 / PRESERVED', 18)
        text(im, 1205, y, 'V5 / REVISED', 18)
        y += 22
        for polarity, size, s, pair in rows:
            raw = [Image.open(p).convert('RGB') for p in pair]
            text(im, 24, y + 20, f'{size}px / {polarity}', 15)
            for x, tile in zip((215, 1205), raw):
                assert tile.width < 970, (s, size, tile.size)
                im.paste(tile, (x, y))
            y += max(t.height for t in raw) + 10
        y += 25
        credit(im, y)
        y += 65
        assert y <= im.height, y
        im.crop((0, 0, im.width, y)).save(OUT / 'coherence-at-size-v5.png')
        im = Image.new('RGB', (3300, 2050), '#eeeeee')
        y = 50
        text(im, 35, y, '17px / 5× nearest-neighbour enlargement of shipping-renderer pixels', 27)
        y += 50
        for _, _, s, pair in [row for row in rows if row[1] == 17 and row[0] == 'dark']:
            text(im, 35, y, s, 20)
            y += 22
            for label, p in zip(('V4', 'V5'), pair):
                raw = Image.open(p)
                tile = raw.resize((raw.width * 5, raw.height * 5), Image.Resampling.NEAREST)
                text(im, 35, y + 35, label, 21)
                assert tile.width + 115 <= im.width
                im.paste(tile, (115, y))
                y += tile.height + 12
            y += 18
        credit(im, y + 15)
        y += 80
        assert y <= im.height, y
        im.crop((0, 0, im.width, y)).save(OUT / 'reading-floor-v5.png')
        (OUT / 'coherence-at-size-v5.json').write_text(json.dumps({
            'harness_sha256': sha(binary), 'font_sha256': {label: sha(p) for label, p in FONTS.items()},
            'sizes_px': [17, 24, 32, 48], 'polarities': ['dark', 'light'], 'strings': strings,
            'tracking': 0, 'native_jobs': len(jobs), 'enlargement': '5x nearest-neighbour, from the native 17px render',
            'device_review': 'Not performed; these are native rasterizer outputs, not device screenshots.'}, indent=2) + '\n')


if __name__ == '__main__':
    measure()
    comparison()
    details()
    shipping()
    print('Wrote v4/v5 comparison, 700px details, 64 native renders and 17px enlargement.')
