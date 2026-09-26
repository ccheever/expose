#!/usr/bin/env python3
"""Measure and proof the preserved Lilt v6 against the complete, frozen v5 drawing."""
# @ref LLP 0159#lilt-v6-crossbar-rhythm-and-symbol-joins — local rhythm and symbol refinements
from __future__ import annotations

import copy
import hashlib
import itertools
import json
from pathlib import Path
import subprocess
import tempfile

from PIL import Image, ImageDraw
from fontTools.ttLib import TTFont
import pathops
import ufoLib2

import proof
from build import rect
from review_v2 import gates, render_harness, sections
from review_v3 import credit, glyph, text
from review_v5 import face_width
from validate import shape

OUT = proof.OUT / 'versions/v6'
FONTS = {'v5': proof.V5, 'v6': proof.V6}
PAIR_SPACE = {'ff': 12, 'ft': 10, 'tf': 10, 'tt': 12}
STRINGS = [
    'Getting started. Battery at 4%.',
    'Tiffany left the little lift off.',
    'hi@example.org  § 12–14',
    '@ §  ff ft tf tt  11:11 10:08',
]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frozen_v5():
    archive = proof.V5.parent
    manifest = json.loads((archive / 'archive-manifest.json').read_text())
    for filename, expected in manifest['sha256'].items():
        assert sha(archive / filename) == expected, ('v5 archive changed', filename)
    return {'status': 'PASS', 'files': len(manifest['sha256']),
            'source_commit': manifest['source_commit']}


def measure():
    faces = {label: TTFont(path) for label, path in FONTS.items()}
    before, after = faces.values()
    data = {label: path.read_bytes() for label, path in FONTS.items()}
    report = {'font_sha256': {label: sha(p) for label, p in FONTS.items()},
              'source_sha256': {name: sha(proof.V6.parent / 'source' / name)
                                for name in ('build.py', 'terminals.py')},
              'v5_archive': frozen_v5()}
    assert before.getBestCmap() == after.getBestCmap()
    assert before['hmtx'].metrics == after['hmtx'].metrics
    assert before['hhea'].compile(before) == after['hhea'].compile(after)
    assert before['OS/2'].compile(before) == after['OS/2'].compile(after)
    changed = []
    for cp, name in before.getBestCmap().items():
        if before['glyf'][name].compile(before['glyf']) != after['glyf'][name].compile(after['glyf']):
            changed.append(chr(cp))
    assert set(changed) == set('@ft§ţťſț'), changed
    report['changed_mapped_outlines'] = changed
    report['retained'] = ('All glyph advances and bearings, line metrics, weight, proportions and coverage '
                          'are identical to v5. All other mapped outlines are byte-identical, including '
                          'a/e/g/Q/R, capitals, figures and round punctuation.')

    # The small drawing change is confined to the crossbars. In particular,
    # t's rising head and exit, and f's head and foot, are exact v5 outlines.
    report['crossbars'] = {}
    for char, ends in [('f', (12, 355)), ('t', (13, 365))]:
        old, new = glyph(before, char), glyph(after, char)
        difference = pathops.op(old, new, pathops.PathOp.XOR)
        outside = pathops.op(difference, rect(-100, 445, 1000, 120), pathops.PathOp.DIFFERENCE)
        assert abs(outside.area) < .1, (char, outside.area)
        widths = {label: [face_width(glyph(face, char), (x, 548), (x, 462), inset=6)
                          for x in ends] for label, face in faces.items()}
        assert widths['v5'] == [100, 102] and widths['v6'] == [94, 94], widths
        assert old.bounds == new.bounds
        report['crossbars'][char] = {'measurement': 'left/right thickness 6 units inside the free face',
                                     **widths, 'bounds_unchanged': list(new.bounds),
                                     'changed_region_bounds': list(difference.bounds)}

    report['pair_spacing'] = {}
    for pair, added in PAIR_SPACE.items():
        row = {}
        for label, face in faces.items():
            run = shape(data[label], pair)
            gap = run[0][1] + sections(glyph(face, pair[1]), 505)[0][0] - sections(glyph(face, pair[0]), 505)[-1][1]
            row[label] = {'advance': sum(g[1] for g in run), 'gap_at_crossbar_midline': round(gap, 2)}
        assert row['v6']['advance'] - row['v5']['advance'] == added
        assert row['v6']['gap_at_crossbar_midline'] - row['v5']['gap_at_crossbar_midline'] == added
        report['pair_spacing'][pair] = row

    # Original kerning remains intact; the new pairs include the composed t
    # derivatives so precomposed and decomposed language runs retain parity.
    sources = {label: ufoLib2.Font.open(path.with_suffix('.ufo')) for label, path in FONTS.items()}
    old_kern, new_kern = (source.kerning for source in sources.values())
    assert all(new_kern[key] == value for key, value in old_kern.items())
    added_pairs = {key: value for key, value in new_kern.items() if key not in old_kern}
    t_names = {before.getBestCmap()[ord(char)] for char in 'tţťț'}
    expected = {(a, b): PAIR_SPACE[('t' if a in t_names else a) + ('t' if b in t_names else b)]
                for a, b in itertools.product({'f'} | t_names, repeat=2)}
    assert added_pairs == expected, added_pairs
    for run in ['ft', 'fţ', 'fť', 'fț', 'ţť', 'țt', 'f\u0074\u0326']:
        assert sum(g[1] for g in shape(data['v6'], run)) >= sum(g[1] for g in shape(data['v5'], run)) + 10
    report['kerning'] = {'previous_pairs': len(old_kern), 'current_pairs': len(new_kern),
                         'retained_pairs': 'all', 'added_pairs_with_accent_inheritance': len(added_pairs)}

    report['symbols'] = {}
    for char in '@§':
        old, new = glyph(before, char), glyph(after, char)
        assert old.bounds == new.bounds
        assert len(list(new.contours)) == 2  # one exterior, one ordinary inner counter
        counters = {label: min(abs(c.area) for c in glyph(face, char).contours)
                    for label, face in faces.items()}
        assert 1.10 < counters['v6'] / counters['v5'] < 1.30
        report['symbols'][char] = {'bounds_unchanged': list(new.bounds),
            'contour_counts': {label: len(list(glyph(face, char).contours)) for label, face in faces.items()},
            'inner_counter_area_units2': {label: round(area, 2) for label, area in counters.items()},
            'inner_counter_increase_percent': round(100 * (counters['v6'] / counters['v5'] - 1), 1)}
    assert len(list(glyph(before, '@').contours)) == 4
    for cut in [((491, 606), (538, 681)), ((97, -6), (44, -82))]:
        assert face_width(glyph(before, '§'), *cut) == face_width(glyph(after, '§'), *cut)
    report['symbols']['@']['topology'] = 'Three counters become one: the inner a stays enclosed while the surrounding spiral and return open.'
    report['symbols']['§']['terminals'] = 'The upper and lower free ends retain their v5 thickness.'

    chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'
    paths = {char: glyph(after, char) for char in chars}
    collisions = {}
    for a, b in itertools.product(chars, repeat=2):
        pair = a + b
        old_run, run = shape(data['v5'], pair), shape(data['v6'], pair)
        assert sum(g[1] for g in run) - sum(g[1] for g in old_run) == PAIR_SPACE.get(pair, 0), pair
        dx = run[0][1]
        pa, pb = paths[a], paths[b]
        if pa.bounds[2] <= pb.bounds[0] + dx:
            continue
        overlap = pathops.op(pa, pb.transform(1, 0, 0, 1, dx, 0), pathops.PathOp.INTERSECTION)
        if abs(overlap.area) > .1:
            collisions[pair] = round(abs(overlap.area), 2)
    assert not collisions, collisions
    report['ASCII_letter_digit_pairs'] = {'characters': chars, 'tested': len(chars) ** 2, 'ink_collisions': collisions,
                            'area_tolerance_units2': .1, 'advance_changes': 'only ff / ft / tf / tt'}
    validation = json.loads((OUT / 'validation.json').read_text())
    assert validation['font_sha256'] == report['font_sha256']['v6'], 'Run validate.py first.'
    report['clocks'] = validation['clocks']
    report['phase_counter_minima'] = {char: {polarity: row[polarity]['minimum_sampled_counter_area_px2']
                                             for polarity in ('dark', 'light')}
                                      for char, row in validation['phase_counters']['measurements']['glyphs'].items()}
    report['evidence_limits'] = ('A display candidate. 17px is the inherited minimum, not a text-role approval. '
                                'Native rasterizer outputs are not physical-device screenshots.')
    (OUT / 'drawing-review-v6.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print('PASS: frozen v5, retained metrics/outlines, crossbars, kerning, symbols and 3,844 ASCII letter/digit pairs.')


def comparison():
    im = Image.new('RGB', (2000, 1790), proof.PAPER)
    d = ImageDraw.Draw(im)
    text(im, 55, 60, 'Exciting Lilt / drawing review 06', 32, 'v6')
    text(im, 55, 105, 'A little more air between crossbars. Clearer joins in @ and §.', 23)
    d.line((1000, 145, 1000, 1580), fill='#cbd1c1')
    for x, face, label in [(55, 'v5', 'V5 / PRESERVED'), (1055, 'v6', 'V6 / CANDIDATE')]:
        text(im, x, 173, label, 17, weight=600)
        for y, size, run in [
            (292, 84, 'Getting started'), (403, 84, 'little · Battery'), (514, 86, 'off · Tiffany'),
            (639, 110, 'ff  ft  tf  tt'), (738, 51, 'Left off at a little lift.'),
            (830, 44, 'Battery at 4%. Turn off?'), (906, 34, 'Getting started. Your files are safe.'),
            (965, 24, 'Tiffany took the little lift.'), (1003, 17, 'Getting started. Tiffany took the little lift.'),
            (1200, 190, '@ §  a e g'), (1290, 49, 'tiffany@expose.org'), (1368, 44, '§ 4 · §§ 12–14'),
            (1423, 24, 'hi@example.org · § 1.2 · fţ · fť · fț'),
            (1470, 36, 'Quiet Quay, “Hello, you.”'), (1542, 48, '11:11  10:08  23:59'),
        ]:
            advance = text(im, x, y, run, size, face)
            assert advance < 925, (run, advance)
    text(im, 55, 1625, 'Glyph advances stay fixed. ff/tt +12; ft/tf +10 units. The rising t and the family’s flares remain.', 21)
    credit(im, 1685)
    text(im, 55, 1754, 'HarfBuzz / FreeType. 17px remains the display floor; product selection and device review remain open.', 17, color=proof.MUTED)
    im.save(OUT / 'drawing-review-v6.png')


def details():
    im = Image.new('RGB', (2500, 2310), proof.PAPER)
    for x, face, label in [(55, 'v5', 'V5 / PRESERVED'), (1305, 'v6', 'V6 / CANDIDATE')]:
        text(im, x, 54, label, 19, weight=600)
        text(im, x, 679, '@', 700, face)
        text(im, x, 1490, '§', 700, face)
        text(im, x, 2110, 'f t', 420, face)
    credit(im, 2210)
    text(im, 55, 2280, '700px symbols / 420px letters. The 17–48px sheet is the evidence at ordinary display sizes.', 17, color=proof.MUTED)
    im.save(OUT / 'terminal-detail-v6.png')


def spacing_study():
    # This temporary proof face uses v5 outlines with v6's GPOS, showing exactly
    # what local spacing does before the small crossbar drawing change.
    with tempfile.TemporaryDirectory(prefix='lilt-spacing-study-') as td:
        candidate = TTFont(proof.V5, recalcTimestamp=False)
        revised = TTFont(proof.V6)
        candidate['GPOS'] = copy.deepcopy(revised['GPOS'])
        path = Path(td) / 'spacing-only.ttf'
        candidate.save(path)
        proof.FACES['spacing-study-v6'] = path
        im = Image.new('RGB', (2400, 770), proof.PAPER)
        for x, face, label in [(45, 'v5', 'V5 / preserved'),
                                (845, 'spacing-study-v6', 'Spacing only'),
                                (1645, 'v6', 'V6 / spacing + quieter ends')]:
            text(im, x, 54, label, 20, weight=600)
            for y, size, run in [(174, 72, 'Getting started'), (279, 78, 'off · little'),
                                 (386, 78, 'ft  tf  tt'), (487, 44, 'Battery at 4%.'),
                                 (559, 24, 'Tiffany took the little lift.'),
                                 (606, 17, 'Tiffany took the little lift.')]:
                advance = text(im, x, y, run, size, face)
                assert advance < 740, (run, advance)
        credit(im, 678)
        text(im, 55, 750, 'Temporary middle face: frozen v5 outlines + v6 GPOS. HarfBuzz / FreeType, zero tracking.', 17, color=proof.MUTED)
        im.save(OUT / 'spacing-study-v6.png')
        proof.shaping_font.cache_clear()
        del proof.FACES['spacing-study-v6']


def shipping():
    binary = render_harness.harness_binary()
    with tempfile.TemporaryDirectory(prefix='lilt-v6-') as td:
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
        text(im, 215, 86, 'V5 / PRESERVED', 18)
        text(im, 1205, 86, 'V6 / CANDIDATE', 18)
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
        im.crop((0, 0, im.width, y)).save(OUT / 'coherence-at-size-v6.png')
        im = Image.new('RGB', (3300, 2150), '#eeeeee')
        text(im, 35, 50, '17px / 5× nearest-neighbour enlargement of shipping-renderer pixels', 27)
        y = 105
        for _, _, run, pair in [row for row in rows if row[0] == 'dark' and row[1] == 17]:
            text(im, 35, y, run, 20)
            y += 22
            for label, path in zip(('V5', 'V6'), pair):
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
        im.crop((0, 0, im.width, y)).save(OUT / 'reading-floor-v6.png')
        (OUT / 'coherence-at-size-v6.json').write_text(json.dumps({
            'harness_sha256': sha(binary), 'font_sha256': {label: sha(p) for label, p in FONTS.items()},
            'sizes_px': [17, 24, 32, 48], 'polarities': ['dark', 'light'], 'strings': STRINGS,
            'tracking': 0, 'native_jobs': len(jobs), 'enlargement': '5x nearest-neighbour of the native 17px pixels',
            'limits': 'A display-floor proof, not text-role approval or physical-device review.'}, indent=2) + '\n')


if __name__ == '__main__':
    measure()
    comparison()
    details()
    spacing_study()
    shipping()
    print('Wrote v5/v6 comparison, enlarged details, spacing study, 64 native renders and 17px enlargement.')
