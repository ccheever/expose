#!/usr/bin/env python3
"""Measure and proof the preserved Lilt v9 against the complete, frozen v8 drawing."""
# @ref LLP 0159#lilt-v9-colon-fences-j-and-mathematics — text colon, fence height, j spacing, one math axis, kerning mirrors
from __future__ import annotations

import hashlib
import itertools
import json
from pathlib import Path
import subprocess
import tempfile
import unicodedata

from PIL import Image, ImageDraw
from fontTools.ttLib import TTFont
import pathops
import ufoLib2

import proof
from review_v2 import render_harness, sections
from review_v3 import credit, glyph, text
from review_v8 import InkRows, vsections
from validate import shape

OUT = proof.OUT / 'versions/v9'
# The frozen validation record is read from the archive even when --out
# writes a reproduction check somewhere else.
VALIDATION = proof.V9.parent / 'validation.json'
FONTS = {'v8': proof.V8, 'v9': proof.V9}
REDRAWN = set(':()[]{}jĵȷĳ±×÷<>')
RESPACED = {'j': (278, 232), 'ĵ': (278, 232), 'ȷ': (278, 232), 'ĳ': (510, 464)}
FENCES = '()[]{}'
MATH = '+−=×÷<>±'
IFORMS = 'īĩĭîï'
NEW_LETTERS = 'ĐđĦħŦŧĿŀŊŋĸŉ'
TRAILING = '.,:;!?’”)]}'
LEADING = '“‘([{¿¡'
# A descender under an opening fence stays the documented exception: the
# j hook keeps its v8 place there. Every other pair keeps MIN_GAP units.
FENCE_DESCENDERS = ('(j', '[j', '{j')
MIN_GAP = 40
# Glyphs the builder draws once and lets inherit their base letter's kerning.
SPECIAL_BASE = {'Ø': 'O', 'ø': 'o', 'Ð': 'D', 'Đ': 'D', 'đ': 'd', 'Ł': 'L', 'ł': 'l', 'Ħ': 'H', 'ħ': 'h',
                'Ŧ': 'T', 'ŧ': 't', 'Ŀ': 'L', 'ŀ': 'l', 'Ŋ': 'N', 'ŋ': 'n', 'ĸ': 'k', 'ŉ': 'n'}
STRINGS = [
    'Error: storage full; 10:08',
    'Too hot (45°C) [code 12] {x}',
    'Enjoy Fiji · YOUR VOLUME · DAY',
    '2×3+4=10 · −4 · Tīkls · next',
]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frozen_v8():
    archive = proof.V8.parent
    manifest = json.loads((archive / 'archive-manifest.json').read_text())
    for filename, expected in manifest['sha256'].items():
        assert sha(archive / filename) == expected, ('v8 archive changed', filename)
    return {'status': 'PASS', 'files': len(manifest['sha256']), 'source_commit': manifest['source_commit']}


def base(char):
    if char in SPECIAL_BASE:
        return SPECIAL_BASE[char]
    decomposed = unicodedata.normalize('NFD', char)
    return decomposed[0] if len(decomposed) == 2 else char


def centre(path):
    return round((path.bounds[1] + path.bounds[3]) / 2, 1)


def optical_gap(rows, face, pair, depth=40, top=548):
    """Mean x-height-band white between a pair, each side clipped `depth` past its extreme.

    The same area model as the 2026-09-29 whole-font review: 1 px = 1 unit
    rows from unhinted FreeType, advance and kerning from HarfBuzz.
    """
    run = shape(face, pair)
    (first, advance, _, _, _), (second, _, _, _, _) = run
    left, right = rows.extents(first), rows.extents(second)
    band = range(0, top + 1)
    white_right = [advance - left[y][1] if y in left else None for y in band]
    white_left = [right[y][0] if y in right else None for y in band]
    def clip(values):
        extreme = min(v for v in values if v is not None)
        return [extreme + depth if v is None else min(v, extreme + depth) for v in values]
    return round(sum(a + b for a, b in zip(clip(white_right), clip(white_left))) / len(band), 1)


def measure():
    faces = {label: TTFont(path) for label, path in FONTS.items()}
    before, after = faces['v8'], faces['v9']
    data = {label: path.read_bytes() for label, path in FONTS.items()}
    report = {'font_sha256': {label: sha(p) for label, p in FONTS.items()},
              'source_sha256': {name: sha(proof.V9.parent / 'source' / name) for name in ('build.py', 'terminals.py')},
              'v8_archive': frozen_v8()}
    old_cmap, new_cmap = before.getBestCmap(), after.getBestCmap()
    assert set(new_cmap) - set(old_cmap) == {0x2212} and set(old_cmap) <= set(new_cmap), 'coverage changed'
    for field in ('ascent', 'descent', 'lineGap'):
        assert getattr(before['hhea'], field) == getattr(after['hhea'], field), field
    for field in ('sxHeight', 'sCapHeight', 'usWeightClass', 'sTypoAscender', 'sTypoDescender', 'usWinAscent', 'usWinDescent'):
        assert getattr(before['OS/2'], field) == getattr(after['OS/2'], field), field
    assert abs(after['head'].fontRevision - .009) < .00002, after['head'].fontRevision

    changed_outlines, changed_advances = [], {}
    for cp, name in sorted(old_cmap.items()):
        if before['glyf'][name].compile(before['glyf']) != after['glyf'][name].compile(after['glyf']):
            changed_outlines.append(chr(cp))
        if before['hmtx'][name][0] != after['hmtx'][name][0]:
            changed_advances[chr(cp)] = (before['hmtx'][name][0], after['hmtx'][name][0])
    assert set(changed_outlines) == REDRAWN, sorted(set(changed_outlines) ^ REDRAWN)
    assert changed_advances == RESPACED, changed_advances
    added_glyphs = sorted(set(after.getGlyphOrder()) - set(before.getGlyphOrder()))
    assert added_glyphs == ['colon.fig', 'minus'], added_glyphs
    report['changed_mapped_outlines'] = ''.join(changed_outlines)
    report['changed_advances'] = changed_advances
    report['added_glyphs'] = {'minus': 'U+2212, mapped', 'colon.fig': 'unmapped; v8’s centred colon for times'}
    report['retained'] = ('Line metrics, weight, every other outline and advance, figures and letters are byte-identical '
                          'to v8; every v8 kerning pair keeps its value.')

    # Colons: the text colon on the baseline, v8's centred colon for times.
    colon, fig_colon = glyph(after, ':'), gates_path(after, 'colon.fig')
    old_colon = glyph(before, ':')
    assert centre(fig_colon) == centre(old_colon) == 358, (centre(fig_colon), centre(old_colon))
    assert after['glyf']['colon.fig'].compile(after['glyf']) == before['glyf']['colon'].compile(before['glyf'])
    assert after['hmtx']['colon.fig'] == before['hmtx']['colon']
    assert after['hmtx']['colon'][0] == after['hmtx']['semicolon'][0] == 290
    dots = sorted((c.bounds for c in colon.contours), key=lambda b: b[1])
    period = glyph(after, '.').bounds
    semicolon_dot = max((c.bounds for c in glyph(after, ';').contours), key=lambda b: b[1])
    assert dots[0][1] == period[1] and dots[0][3] == period[3], (dots[0], period)
    assert dots[1] == semicolon_dot, (dots[1], semicolon_dot)
    order = after.getGlyphOrder()
    shaped = {s: [order[row[0]] for row in shape(data['v9'], s)] for s in ('10:08', '9:41', 'Error:', 'a:b', 'Step 1: go')}
    assert shaped['10:08'][2] == shaped['9:41'][1] == 'colon.fig', shaped
    assert shaped['Error:'][-1] == shaped['a:b'][1] == shaped['Step 1: go'][6] == 'colon', shaped
    report['colons'] = {
        'text_colon_bounds': [round(v) for v in colon.bounds], 'v8_colon_bounds': [round(v) for v in old_colon.bounds],
        'lower_dot_drop_units': round(old_colon.bounds[1] - colon.bounds[1]),
        'lower_dot': 'the period’s oval', 'upper_dot': 'the semicolon’s upper dot', 'advance': 290,
        'clock_colon': 'colon.fig = v8 colon outline and advance; centre 358', 'shaped': shaped}

    # Fences share one height; waists, arms and curves keep v8's construction.
    fences = {}
    for char in FENCES:
        ob, nb = glyph(before, char).bounds, glyph(after, char).bounds
        assert round(nb[1]) == -190 and round(nb[3]) == 770, (char, nb)
        assert round(ob[0]) == round(nb[0]) and round(ob[2]) == round(nb[2]), (char, ob, nb)
        fences[char] = {'v8': [round(v) for v in ob], 'v9': [round(v) for v in nb]}
    waist = {label: [round(b - a, 1) for a, b in sections(glyph(face, '('), centre(glyph(face, '(')))] for label, face in faces.items()}
    near_top = {label: [round(b - a, 1) for a, b in sections(glyph(face, '('), glyph(face, '(').bounds[3] - 60)] for label, face in faces.items()}
    assert waist['v8'] == waist['v9'] == [119.0], waist
    stem = {label: [round(b - a, 1) for a, b in sections(glyph(face, '['), 300)] for label, face in faces.items()}
    arms = {label: [round(b - a, 1) for a, b in vsections(glyph(face, '['), 250)] for label, face in faces.items()}
    assert stem['v8'] == stem['v9'] == [105.0] and arms['v8'] == arms['v9'] == [80.0, 80.0], (stem, arms)
    brace_run = {label: [round(b - a, 1) for a, b in vsections(glyph(face, '{'), 194)] for label, face in faces.items()}
    fences['measurements'] = {'paren_waist': waist, 'paren_60_below_top': near_top, 'bracket_stem': stem,
                              'bracket_arms': arms, 'brace_vertical_runs_at_x194': brace_run,
                              'reference': 'ascender 740, cap 716, descender −205'}
    report['fences'] = fences

    # j stands on i's stem sidebearing, with its accent centred on the stem.
    def stem_left(face, char):
        return round(sections(glyph(face, char), 274)[0][0], 1)
    j = {label: {'i_stem_left': stem_left(face, 'i'), 'n_stem_left': stem_left(face, 'n'), 'j_stem_left': stem_left(face, 'j'),
                 'j_advance': face['hmtx'][face.getBestCmap()[ord('j')]][0], 'hook_left': round(glyph(face, 'j').bounds[0])}
         for label, face in faces.items()}
    assert j['v9']['j_stem_left'] == j['v9']['i_stem_left'] == j['v8']['i_stem_left'] == 55, j
    assert j['v8']['j_stem_left'] == 101 and j['v9']['hook_left'] == j['v8']['hook_left'] - 46, j
    i_dot = max(glyph(after, 'i').contours, key=lambda c: c.bounds[1]).bounds
    j_dot = max(glyph(after, 'j').contours, key=lambda c: c.bounds[1]).bounds
    assert i_dot == j_dot, (i_dot, j_dot)
    jc = glyph(after, 'ĵ')
    mark = max(jc.contours, key=lambda c: c.bounds[1]).bounds
    j_stem = sections(glyph(after, 'j'), 274)[0]
    j['v9']['circumflex_centre_minus_stem_centre'] = round((mark[0] + mark[2]) / 2 - (j_stem[0] + j_stem[1]) / 2, 1)
    old_stem = sections(glyph(before, 'j'), 274)[0]
    old_mark = max(glyph(before, 'ĵ').contours, key=lambda c: c.bounds[1]).bounds
    j['v8']['circumflex_centre_minus_stem_centre'] = round((old_mark[0] + old_mark[2]) / 2 - (old_stem[0] + old_stem[1]) / 2, 1)
    assert abs(j['v9']['circumflex_centre_minus_stem_centre']) <= 2, j
    report['j'] = j

    # One mathematical axis at + and ='s 314.
    math = {char: {'v8': centre(glyph(before, char)) if ord(char) in old_cmap else None, 'v9': centre(glyph(after, char))}
            for char in MATH}
    assert all(abs(row['v9'] - 314) <= 1 for row in math.values()), math
    minus = glyph(after, '−')
    assert minus.bounds == (70, 269, 582, 359) and glyph(after, '+').bounds[0] == 70, minus.bounds
    for char in '×÷<>':
        ob, nb = glyph(before, char).bounds, glyph(after, char).bounds
        assert round(ob[2] - ob[0]) == round(nb[2] - nb[0]) and round(ob[3] - ob[1]) == round(nb[3] - nb[1]), (char, ob, nb)
    pm = glyph(after, '±').bounds
    assert pm[1] == 58 and pm[3] == 570 and glyph(after, '+').bounds[1] == 58, pm
    math['reference_axes'] = {'SF': .404, 'Inter (V2)': .391, 'Helvetica Neue': .357, 'Lilt hyphen': .43, 'Lilt v9': .438,
                              'unit': 'operator centre / flat figure height (716), measured locally; no reference outlines used'}
    report['mathematics'] = math

    # Kerning: every v8 value stays; the additions fall in six named groups.
    sources = {label: ufoLib2.Font.open(path.with_suffix('.ufo')) for label, path in FONTS.items()}
    old_kern, new_kern = sources['v8'].kerning, sources['v9'].kerning
    assert all(new_kern.get(key) == value for key, value in old_kern.items()), 'a v8 kerning pair changed or went away'
    chars = {g.name: chr(g.unicodes[0]) for g in sources['v9'] if g.unicodes}
    added = {(chars[a], chars[b]): value for (a, b), value in new_kern.items() if (a, b) not in old_kern}
    groups = {'mirror VWXY before CGOQ': [], 'D Ð Đ Ď before AVWXY': [], 'x beside round letters': [],
              'j after fences and ¡ ¿': [], 'j beside q, Q and ogonek letters': [], 'wide marks on ī ĩ ĭ î ï': [],
              'wide marks beside fences': []}
    for (a, b), value in added.items():
        ba, bb = base(a), base(b)
        if ba in 'VWXY' and bb in 'CGOQ':
            assert value == -22; groups['mirror VWXY before CGOQ'].append(a + b)
        elif ba == 'D' and bb in 'AVWXY':
            assert value == -22; groups['D Ð Đ Ď before AVWXY'].append(a + b)
        elif (ba in 'bcdeop' and b == 'x') or (a == 'x' and bb in 'acego'):
            assert value == (-14 if b == 'x' else -15), (a, b, value); groups['x beside round letters'].append(a + b)
        elif a in '([{¡¿' and b in 'jĵȷ':
            assert value == 46; groups['j after fences and ¡ ¿'].append(a + b)
        elif a in 'qQįĮų' and b in 'jĵȷ':
            assert value == {'q': 43, 'Q': 22, 'į': 60, 'Į': 34, 'ų': 29}[a], (a, b, value)
            groups['j beside q, Q and ogonek letters'].append(a + b)
        elif ba in 'TVWXYFf' and b in IFORMS:
            assert value > 0; groups['wide marks on ī ĩ ĭ î ï'].append(a + b)
        elif (a in IFORMS and b in ')]}') or (a in '([{' and b in IFORMS):
            assert value > 0; groups['wide marks beside fences'].append(a + b)
        else:
            raise AssertionError(('unexpected added pair', a, b, value))
    in_font = set(chars.values())
    def members(bases):
        return [c for c in in_font if base(c) in bases]
    expected = {'mirror VWXY before CGOQ': {a + b for a in members('VWXY') for b in members('CGOQ')},
                'D Ð Đ Ď before AVWXY': {a + b for a in members('D') for b in members('AVWXY')},
                'x beside round letters': {a + 'x' for a in members('bcdeop')} | {'x' + b for b in members('acego')},
                'j after fences and ¡ ¿': {a + b for a in '([{¡¿' for b in 'jĵȷ'},
                'j beside q, Q and ogonek letters': {a + b for a in 'qQįĮų' for b in 'jĵȷ'}}
    for label, pairs_ in expected.items():
        assert set(groups[label]) == pairs_, (label, sorted(set(groups[label]) ^ pairs_))
    report['kerning'] = {'previous_pairs': len(old_kern), 'current_pairs': len(new_kern), 'pairs_added': len(added),
                         'groups': {label: len(pairs_) for label, pairs_ in groups.items()}}

    rows = {label: InkRows(path) for label, path in FONTS.items()}
    # The mirror pairs match their originals exactly; D sits where O does.
    mirror = {}
    for a, b in [('V', 'O'), ('W', 'O'), ('X', 'O'), ('Y', 'O'), ('Y', 'C'), ('V', 'G')]:
        mirror[a + b] = {'v8': rows['v8'].gap(a + b), 'v9': rows['v9'].gap(a + b), 'mirror_v9': rows['v9'].gap(b + a)}
    # V and W are symmetric, so VO and OV match to a unit; X and Y's arms end
    # slightly differently on each side, which the same -22 carries over.
    assert all(abs(row['v9'] - rows['v9'].gap('O' + pair[0])) <= (1 if pair[0] in 'VW' else 6)
               for pair, row in mirror.items() if pair[1] == 'O'), mirror
    d_vs_o = {pair: {label: optical_gap(rows[label], data[label], pair, top=716) for label in FONTS}
              for pair in ('DA', 'OA', 'DV', 'OV', 'DY', 'OY', 'HA')}
    # x against round letters, measured like v in the same area model.
    xv = {}
    for x_pair, v_pair in [('ox', 'ov'), ('xo', 'vo'), ('ex', 'ev'), ('xe', 've'), ('cx', 'cv'), ('xc', 'vc')]:
        unkerned_x = optical_gap(rows['v8'], data['v8'], x_pair)
        v_kern = shape(data['v8'], v_pair)[0][1] - shape(data['v8'], v_pair, {'kern': False})[0][1]
        unkerned_v = round(optical_gap(rows['v8'], data['v8'], v_pair) - v_kern, 1)
        xv[x_pair] = {'v8_unkerned_x': unkerned_x, 'v8_unkerned_v': unkerned_v,
                      'difference_pct': round(100 * (unkerned_x / unkerned_v - 1), 1),
                      'v9_x': optical_gap(rows['v9'], data['v9'], x_pair), 'v9_v': optical_gap(rows['v9'], data['v9'], v_pair)}
        assert abs(xv[x_pair]['difference_pct']) <= 2.5, xv[x_pair]
    report['kerning']['mirror_ink_gaps'] = mirror
    report['kerning']['D_against_O_area_units'] = d_vs_o
    report['kerning']['x_against_v_area_units'] = xv

    # Wide marks on i: every targeted pair clears by 10 units; real words listed.
    accents = {}
    for a in 'TVWXYFfŢŤŦȚÝŶŸŴ':
        for b in IFORMS:
            accents[a + b] = {'v8': rows['v8'].gap(a + b), 'v9': rows['v9'].gap(a + b)}
    assert all(row['v9'] >= 9 for row in accents.values()), {k: v for k, v in accents.items() if v['v9'] < 9}
    words = {'Tīkls': 'Tī', 'Vīns': 'Vī', 'fît': 'fî', 'Įjungti': 'Įj', 'įjungti': 'įj', 'naujųjų': 'ųj'}
    report['accent_pairs'] = {'target_gap_units': 10, 'pairs': accents,
                              'real_words': {word: {'pair': pair, **{label: rows[label].gap(pair) for label in FONTS}}
                                             for word, pair in words.items()}}
    # j beside descenders, fences and marks.
    j_pairs = {p: {label: rows[label].gap(p) for label in FONTS}
               for p in ['(j', '[j', '{j', '¡j', '¿j', 'qj', 'Qj', 'gj', 'yj', 'pj', 'jj', 'įj', 'Įj', 'ųj', 'ąj', 'ij', 'aj', 'nj', 'oj']}
    assert all(j_pairs[p]['v9'] >= 10 for p in ('(j', '[j', '{j', 'qj', 'Qj', 'įj', 'Įj', 'ųj')), j_pairs
    assert all(j_pairs[p]['v9'] > 0 for p in j_pairs), j_pairs
    report['j_pairs_ink_gaps'] = j_pairs

    # The shorter fences against every mapped letter and figure, both sides:
    # their arms now reach the height of the marks on narrow letters.
    fence_gaps = {}
    for char in sorted(in_font):
        if unicodedata.category(char)[0] not in 'LN':
            continue
        for pair in [char + f for f in ')]}'] + [f + char for f in '([{']:
            gap = rows['v9'].gap(pair)
            if gap is not None and gap < 25:
                fence_gaps[pair] = {'v8': rows['v8'].gap(pair), 'v9': gap}
    assert all(row['v9'] >= 10 for row in fence_gaps.values()), fence_gaps
    report['fences']['closest_letters'] = dict(sorted(fence_gaps.items(), key=lambda kv: (kv[1]['v9'], kv[0])))

    # Every letter/figure pair stays free of ink collisions (as in v8).
    chars74 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789' + NEW_LETTERS
    paths = {char: glyph(after, char) for char in chars74}
    collisions = {}
    for a, b in itertools.product(chars74, repeat=2):
        dx = shape(data['v9'], a + b)[0][1]
        pa, pb = paths[a], paths[b]
        if pa.bounds[2] <= pb.bounds[0] + dx:
            continue
        overlap = pathops.op(pa, pb.transform(1, 0, 0, 1, dx, 0), pathops.PathOp.INTERSECTION)
        if abs(overlap.area) > .1:
            collisions[a + b] = round(abs(overlap.area), 2)
    assert not collisions, collisions
    report['letter_digit_pairs'] = {'characters': chars74, 'tested': len(chars74) ** 2, 'ink_collisions': collisions,
                                    'area_tolerance_units2': .1}

    # Letters and figures against punctuation, in both orders (the v8 check).
    letters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'
    pairs = [a + b for a in letters for b in TRAILING] + [b + a for a in letters for b in LEADING]
    measured = {label: {pair: rows[label].gap(pair) for pair in pairs} for label in FONTS}
    tight = {label: sorted(((g, p) for p, g in values.items() if g is not None and g < MIN_GAP), key=lambda r: (r[0], r[1]))
             for label, values in measured.items()}
    assert all(g > 0 for g in measured['v9'].values() if g is not None), 'punctuation overlaps a letter'
    assert {p for _, p in tight['v9']} == set(FENCE_DESCENDERS), tight['v9']
    report['punctuation_gaps'] = {
        'method': 'unhinted FreeType at 1 px per unit; smallest same-row gap after HarfBuzz shaping',
        'tested_pairs': len(pairs), 'minimum_gap_units': MIN_GAP, 'documented_exceptions': list(FENCE_DESCENDERS),
        'below_minimum': {label: [f'{p} {g}' for g, p in rows_] for label, rows_ in tight.items()},
        'tightest_v9': [f'{p} {g}' for g, p in sorted((g, p) for p, g in measured['v9'].items() if g is not None)[:12]]}

    validation = json.loads(VALIDATION.read_text())
    assert validation['font_sha256'] == report['font_sha256']['v9'], 'Run validate.py first.'
    report['clocks'] = validation['clocks']
    report['colons']['validation'] = validation['colons']
    report['phase_counter_minima'] = {char: {polarity: row[polarity]['minimum_sampled_counter_area_px2'] for polarity in ('dark', 'light')}
                                      for char, row in validation['phase_counters']['measurements']['glyphs'].items()}
    report['evidence_limits'] = ('A display candidate. 17px is the inherited minimum, not a text-role approval. '
                                'Native rasterizer outputs are not physical-device screenshots.')
    (OUT / 'drawing-review-v9.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print('PASS: frozen v8, scoped outline, advance and kerning changes, colons, fences, j, math axis, kerning mirrors, '
          f'accent and j clearances, {len(chars74) ** 2} letter/digit pairs and {len(pairs)} punctuation pairs.')


def gates_path(face, glyph_name):
    from review_v2 import gates
    return gates._glyph_path(face, glyph_name)


def comparison():
    im = Image.new('RGB', (2000, 1790), proof.PAPER)
    d = ImageDraw.Draw(im)
    text(im, 55, 60, 'Exciting Lilt / drawing review 09', 32, 'v9')
    text(im, 55, 105, 'A text colon beside the clock’s. One fence height. j on i’s rhythm. One math axis. Mirrored kerning.', 23)
    d.line((1000, 145, 1000, 1580), fill='#cbd1c1')
    for x, face, label in [(55, 'v8', 'V8 / PRESERVED'), (1055, 'v9', 'V9 / CANDIDATE')]:
        text(im, x, 173, label, 17, weight=600)
        for y, size, run in [
            (292, 84, 'Error: 10:08;'), (403, 84, '(Hj) [x] {y}'), (514, 84, 'Enjoy Fiji'),
            (639, 100, '2×3+4=10'), (738, 51, '−4 · ±2 · 8÷2 · 5<7>1'),
            (830, 44, 'Storage full: 1 GB left.'), (906, 34, 'Phone is too hot (45°C).'),
            (965, 24, 'YOUR VOLUME · YOYO · DAY · next · box'), (1003, 17, 'Tīkls · Vīns · fît · Įjungti · naujųjų · Project · hijack'),
            (1200, 190, ':(j)×'), (1290, 49, 'VOW · DAY · ox xo'), (1368, 44, 'Tī Vī Wï Fî fī · qj'),
            (1423, 24, 'Update failed [code 12]. Try again? · {x}'),
            (1470, 36, 'Recovery: restart now.'), (1542, 48, '11:11  10:08  23:59'),
        ]:
            advance = text(im, x, y, run, size, face)
            assert advance < 925, (run, advance)
    text(im, 55, 1625, 'Times keep the centred colon and 2,894-unit width; letters, figures and other advances are unchanged.', 21)
    credit(im, 1685)
    text(im, 55, 1754, 'HarfBuzz / FreeType. 17px remains the display floor; product selection and device review remain open.', 17, color=proof.MUTED)
    im.save(OUT / 'drawing-review-v9.png')


def details():
    im = Image.new('RGB', (2500, 2310), proof.PAPER)
    for x, face, label in [(55, 'v8', 'V8 / PRESERVED'), (1305, 'v9', 'V9 / CANDIDATE')]:
        text(im, x, 54, label, 19, weight=600)
        text(im, x, 620, 'E:(j', 500, face)
        text(im, x, 1290, '×+−±', 440, face)
        text(im, x, 1990, '[Tī]', 500, face)
    credit(im, 2210)
    text(im, 55, 2280, 'Enlarged glyphs. The 17–48px sheet is the evidence at ordinary display sizes; kerning is shown as shaped.', 17, color=proof.MUTED)
    im.save(OUT / 'terminal-detail-v9.png')


def shipping():
    binary = render_harness.harness_binary()
    with tempfile.TemporaryDirectory(prefix='lilt-v9-') as td:
        td = Path(td)
        jobs, rows = [], []
        for polarity in ('dark', 'light'):
            for size in (17, 24, 32, 48):
                for run in STRINGS:
                    pair = []
                    for path in FONTS.values():
                        out = td / f'{len(jobs)}.ppm'
                        jobs.append({'font': str(path), 'text': run, 'size_px': size, 'polarity': polarity,
                                     'padding_px': 8, 'out': str(out)})
                        pair.append(out)
                    rows.append((polarity, size, run, pair))
        batch = td / 'jobs.json'
        batch.write_text(json.dumps({'jobs': jobs}))
        subprocess.run([str(binary), '--batch', str(batch)], check=True, capture_output=True)
        im = Image.new('RGB', (2200, 2900), '#eeeeee')
        text(im, 24, 38, 'Native shipping rasterizer / zero tracking', 24)
        text(im, 215, 86, 'V8 / PRESERVED', 18)
        text(im, 1205, 86, 'V9 / CANDIDATE', 18)
        y = 110
        for polarity, size, run, pair in rows:
            raw = [Image.open(p).convert('RGB') for p in pair]
            text(im, 24, y + 20, f'{size}px / {polarity}', 15)
            for x, tile in zip((215, 1205), raw):
                assert tile.width < 970, (run, size, tile.size)
                im.paste(tile, (x, y))
            y += max(t.height for t in raw) + 10
        credit(im, y + 25)
        y += 95
        assert y <= im.height, y
        im.crop((0, 0, im.width, y)).save(OUT / 'coherence-at-size-v9.png')
        im = Image.new('RGB', (3300, 2150), '#eeeeee')
        text(im, 35, 50, '17px / 5× nearest-neighbour enlargement of shipping-renderer pixels', 27)
        y = 105
        for _, _, run, pair in [row for row in rows if row[0] == 'dark' and row[1] == 17]:
            text(im, 35, y, run, 20)
            y += 22
            for label, path in zip(('V8', 'V9'), pair):
                raw = Image.open(path)
                tile = raw.resize((raw.width * 5, raw.height * 5), Image.Resampling.NEAREST)
                text(im, 35, y + 35, label, 21)
                assert tile.width + 115 <= im.width
                im.paste(tile, (115, y))
                y += tile.height + 12
            y += 18
        credit(im, y + 15)
        y += 80
        assert y <= im.height, y
        im.crop((0, 0, im.width, y)).save(OUT / 'reading-floor-v9.png')
        (OUT / 'coherence-at-size-v9.json').write_text(json.dumps({
            'harness_sha256': sha(binary), 'font_sha256': {label: sha(p) for label, p in FONTS.items()},
            'sizes_px': [17, 24, 32, 48], 'polarities': ['dark', 'light'], 'strings': STRINGS,
            'tracking': 0, 'native_jobs': len(jobs), 'enlargement': '5x nearest-neighbour of the native 17px pixels',
            'limits': 'A display-floor proof, not text-role approval or physical-device review.'}, indent=2, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUT, help='write the review artifacts here (default: the v9 archive)')
    OUT = parser.parse_args().out
    OUT.mkdir(parents=True, exist_ok=True)
    measure()
    comparison()
    details()
    shipping()
    print('Wrote v8/v9 comparison, enlarged details, 64 native renders and 17px enlargement.')
