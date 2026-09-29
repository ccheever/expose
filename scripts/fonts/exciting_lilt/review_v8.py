#!/usr/bin/env python3
"""Measure and proof the preserved Lilt v8 against the complete, frozen v7 drawing."""
# @ref LLP 0159#lilt-v8-punctuation-percent-and-guillemets — A's punctuation fit, percent colour, soft guillemets
from __future__ import annotations

import hashlib
import itertools
import json
import math
from pathlib import Path
import subprocess
import tempfile
import unicodedata

import freetype
import numpy as np
from PIL import Image, ImageDraw
from fontTools.ttLib import TTFont
import pathops
import uharfbuzz as hb
import ufoLib2

import proof
from review_v2 import gates, render_harness, sections
from review_v3 import credit, glyph, text
from validate import shape

OUT = proof.OUT / 'versions/v8'
# The frozen validation record is read from the archive even when --out
# writes a reproduction check somewhere else.
VALIDATION = proof.V8.parent / 'validation.json'
FONTS = {'v7': proof.V7, 'v8': proof.V8}
REDRAWN = '%‰«»‹›*'
A_FAMILY = 'AÀÁÂÃÄÅĀĂĄ'
NEW_LETTERS = 'ĐđĦħŦŧĿŀŊŋĸŉ'
# Trailing and leading punctuation checked against every letter and figure.
TRAILING = '.,:;!?’”)]}'
LEADING = '“‘([{¿¡'
# Descenders under an opening fence are the ordinary exception in display
# settings; every other pair must keep at least MIN_GAP units of ink gap.
FENCE_DESCENDERS = ('(j', '[j', '{j')
MIN_GAP = 40
STRINGS = [
    'USA. A, “A” A’s "A" · Battery at 4%.',
    '100% · 5‰ · « Bonjour » ‹ › *note',
    'little Illinois Tiffany. Battery at 4%.',
    'eoc off fb · § 4 ¶ ‹<>› · 11:11 10:08',
]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def vsections(path, x):
    band = pathops.Path()
    band.moveTo(x - .01, -1000); band.lineTo(x + .01, -1000)
    band.lineTo(x + .01, 2000); band.lineTo(x - .01, 2000); band.close()
    sliced = pathops.op(path, band, pathops.PathOp.INTERSECTION)
    return sorted((c.bounds[1], c.bounds[3]) for c in sliced.contours)


def frozen_v7():
    archive = proof.V7.parent
    manifest = json.loads((archive / 'archive-manifest.json').read_text())
    for filename, expected in manifest['sha256'].items():
        assert sha(archive / filename) == expected, ('v7 archive changed', filename)
    return {'status': 'PASS', 'files': len(manifest['sha256']), 'source_commit': manifest['source_commit']}


def base_of(char):
    decomposed = unicodedata.normalize('NFD', char)
    return decomposed[0] if len(decomposed) > 1 else char


class InkRows:
    """Per-row ink extents at 1 px = 1 font unit, from unhinted FreeType."""

    def __init__(self, path):
        self.face = freetype.Face(str(path)); self.face.set_char_size(1000 * 64)
        self.font = hb.Font(hb.Face(path.read_bytes())); self.font.scale = (1000, 1000)
        self.rows = {}

    def extents(self, gid):
        if gid not in self.rows:
            self.face.load_glyph(gid, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_HINTING)
            bitmap = self.face.glyph.bitmap
            top, left, found = self.face.glyph.bitmap_top, self.face.glyph.bitmap_left, {}
            if bitmap.width and bitmap.rows:
                ink = np.frombuffer(bytes(bitmap.buffer), dtype=np.uint8).reshape(bitmap.rows, bitmap.pitch)[:, :bitmap.width] >= 128
                for row in range(bitmap.rows):
                    xs = np.nonzero(ink[row])[0]
                    if len(xs):
                        found[top - row] = (left + int(xs[0]), left + int(xs[-1]) + 1)
            self.rows[gid] = found
        return self.rows[gid]

    def gap(self, pair):
        """Smallest horizontal ink gap between the shaped pair, in font units."""
        buffer = hb.Buffer(); buffer.add_str(pair); buffer.guess_segment_properties()
        hb.shape(self.font, buffer, {})
        (first, second), (p, q) = buffer.glyph_infos, buffer.glyph_positions
        left, right = self.extents(first.codepoint), self.extents(second.codepoint)
        dx = p.x_advance + q.x_offset - p.x_offset
        gaps = [dx + right[y][0] - extent[1] for y, extent in left.items() if y in right]
        return min(gaps) if gaps else None


def percent_counters():
    """% and ‰ counters at 17px in the shipping rasterizer, 16 phases, both polarities."""
    binary = render_harness.harness_binary()
    capabilities = subprocess.run([str(binary), '--capabilities'], capture_output=True, text=True)
    assert json.loads(capabilities.stdout).get('origin_offsets_px') is True, 'harness lacks fractional origins'
    expected = {'%': 2, '‰': 3}
    with tempfile.TemporaryDirectory(prefix='lilt-v8-percent-') as td:
        td = Path(td)
        jobs, keys = [], []
        for label, path in FONTS.items():
            for char in expected:
                for polarity in ('dark', 'light'):
                    for origin_y in gates.COUNTER_ORIGIN_OFFSETS_PX:
                        for origin_x in gates.COUNTER_ORIGIN_OFFSETS_PX:
                            jobs.append({'font': str(path), 'out': str(td / f'{len(jobs)}.ppm'),
                                         'padding_px': render_harness.DEFAULT_PADDING_PX, 'polarity': polarity,
                                         'size_px': gates.COUNTER_SIZE_PX, 'text': char,
                                         'origin_x_px': origin_x, 'origin_y_px': origin_y})
                            keys.append((label, char, polarity))
        (td / 'jobs.json').write_text(json.dumps({'jobs': jobs}, ensure_ascii=False, sort_keys=True))
        subprocess.run([str(binary), '--batch', str(td / 'jobs.json')], check=True, capture_output=True, cwd=str(proof.ROOT))
        found = {}
        for job, (label, char, polarity) in zip(jobs, keys):
            components = gates._background_components(Path(job['out']), polarity)['enclosed_components']
            row = found.setdefault(label, {}).setdefault(char, {}).setdefault(
                polarity, {'enclosed_components': set(), 'areas': [[] for _ in range(expected[char])]})
            row['enclosed_components'].add(len(components))
            if len(components) == expected[char]:
                # Rings are named left to right by centroid; identity follows location.
                for index, component in enumerate(sorted(components, key=lambda c: c['centroid_px']['x'])):
                    row['areas'][index].append(component['area_px2'])
    report = {}
    for label, chars in found.items():
        for char, polarities in chars.items():
            for polarity, row in polarities.items():
                assert row['enclosed_components'] == {expected[char]}, (label, char, polarity, row['enclosed_components'])
                report.setdefault(label, {}).setdefault(char, {})[polarity] = {
                    'minimum_counter_areas_px2': [min(areas) for areas in row['areas']],
                    'mean_counter_areas_px2': [round(sum(areas) / len(areas), 2) for areas in row['areas']]}
    return report


def measure():
    faces = {label: TTFont(path) for label, path in FONTS.items()}
    before, after = faces['v7'], faces['v8']
    data = {label: path.read_bytes() for label, path in FONTS.items()}
    report = {'font_sha256': {label: sha(p) for label, p in FONTS.items()},
              'source_sha256': {name: sha(proof.V8.parent / 'source' / name) for name in ('build.py', 'terminals.py')},
              'v7_archive': frozen_v7()}
    old_cmap, new_cmap = before.getBestCmap(), after.getBestCmap()
    assert old_cmap == new_cmap, 'coverage changed'
    for field in ('ascent', 'descent', 'lineGap'):
        assert getattr(before['hhea'], field) == getattr(after['hhea'], field), field
    for field in ('sxHeight', 'sCapHeight', 'usWeightClass', 'sTypoAscender', 'sTypoDescender', 'usWinAscent', 'usWinDescent'):
        assert getattr(before['OS/2'], field) == getattr(after['OS/2'], field), field
    assert abs(after['head'].fontRevision - .008) < .00002, after['head'].fontRevision

    changed_outlines, changed_advances = [], []
    for cp, name in sorted(old_cmap.items()):
        if before['glyf'][name].compile(before['glyf']) != after['glyf'][name].compile(after['glyf']):
            changed_outlines.append(chr(cp))
        if before['hmtx'][name][0] != after['hmtx'][name][0]:
            changed_advances.append(chr(cp))
    assert sorted(changed_outlines) == sorted(REDRAWN), changed_outlines
    assert not changed_advances, changed_advances
    report['changed_mapped_outlines'] = changed_outlines
    report['changed_advances'] = changed_advances
    report['retained'] = ('Coverage, line metrics, weight, every advance and every outline outside % ‰ « » ‹ › * '
                          'are byte-identical to v7; clocks and figures are untouched.')

    # Kerning: only A-row punctuation values change, and A gains its closing quotes.
    sources = {label: ufoLib2.Font.open(path.with_suffix('.ufo')) for label, path in FONTS.items()}
    old_kern, new_kern = sources['v7'].kerning, sources['v8'].kerning
    a_names = {new_cmap[ord(char)] for char in A_FAMILY}
    period, comma = new_cmap[ord('.')], new_cmap[ord(',')]
    quotes_after = {new_cmap[ord(char)] for char in '’”\'"'}
    straight = {new_cmap[ord(char)] for char in '\'"'}
    assert set(old_kern) <= set(new_kern), 'a v7 kerning pair was removed'
    changed = {key: (old_kern[key], new_kern[key]) for key in sorted(old_kern) if old_kern[key] != new_kern[key]}
    assert set(changed) == {(a, p) for a in a_names for p in (period, comma)}, sorted(changed)
    assert set(changed.values()) == {(-67, -25)}, set(changed.values())
    added = {key: new_kern[key] for key in sorted(set(new_kern) - set(old_kern))}
    expected_added = {(a, q) for a in a_names for q in quotes_after} | {(q, a) for a in a_names for q in straight}
    assert set(added) == expected_added, sorted(set(added) ^ expected_added)
    for (left, right), value in added.items():
        assert value == (-46 if right in {new_cmap[ord('’')], new_cmap[ord('”')]} else -69), (left, right, value)
    report['kerning'] = {'previous_pairs': len(old_kern), 'current_pairs': len(new_kern),
                         'A_period_comma': f'-67 → -25 for {len(a_names)} A letters (A and its composed forms)',
                         'A_closing_quotes': '-46 (’ ”), new', 'straight_quotes_around_A': '-69 (\' " on either side), new',
                         'pairs_added': len(added)}

    # Ink gaps measured at 1 px = 1 unit through unhinted FreeType.
    rows = {label: InkRows(path) for label, path in FONTS.items()}
    gap_pairs = ['A.', 'A,', 'Á.', 'Ą,', 'X.', 'K.', 'L.', '“A', 'A”', '‘A', 'A’', '"A', 'A"', "'A", "A'"]
    gaps = {pair: {label: rows[label].gap(pair) for label in FONTS} for pair in gap_pairs}
    assert gaps['A.']['v7'] == 28 and gaps['A.']['v8'] == 70 and gaps['A,']['v8'] == 70, gaps['A.']
    assert gaps['Á.']['v8'] == gaps['Ą,']['v8'] == 70
    assert gaps['A”']['v8'] == gaps['“A']['v8'] and gaps['A’']['v8'] == gaps['‘A']['v8'], (gaps['A”'], gaps['“A'])
    assert all(abs(gaps[p]['v8'] - gaps['“A']['v8']) <= 1 for p in ('"A', 'A"', "'A", "A'")), gaps
    report['ink_gaps_units'] = gaps

    # % and ‰ carry the figures' colour: ring sides, tops and diagonal.
    def percent(face, upper_centre):
        path = glyph(face, '%')
        runs = sections(path, upper_centre[1])
        verticals = [r for r in vsections(path, upper_centre[0]) if r[0] > 300]
        sides = [round(runs[0][1] - runs[0][0], 1), round(runs[1][1] - runs[1][0], 1)]
        tops = [round(verticals[0][1] - verticals[0][0], 1), round(verticals[-1][1] - verticals[-1][0], 1)]
        diagonal_run = runs[2][1] - runs[2][0]
        (x0, y0), (x1, y1) = (186, 0), (693 if face is after else 692.5, 716)
        across = diagonal_run * math.sin(math.atan2(y1 - y0, x1 - x0))
        holes = sorted(abs(c.area) for c in path.contours)[:2]
        return {'ring_sides': sides, 'ring_top_bottom': tops, 'diagonal_across_stroke': round(across, 1),
                'bounds': [round(v) for v in path.bounds], 'counter_areas_units2': [round(v) for v in holes],
                'advance': face['hmtx'][face.getBestCmap()[ord('%')]][0]}
    pct = {'v7': percent(before, (198, 551)), 'v8': percent(after, (206, 544))}
    zero = sections(glyph(after, '0'), 358)
    pct['figure_reference'] = {'0_sides': [round(zero[0][1] - zero[0][0], 1), round(zero[-1][1] - zero[-1][0], 1)],
                               '0_top_bottom': [round(b - a, 1) for a, b in vsections(glyph(after, '0'), 325)]}
    assert pct['v7']['ring_sides'] == [84, 84] and pct['v8']['ring_sides'] == [104, 104], pct
    assert pct['v8']['ring_top_bottom'] == [80, 80] and pct['v8']['diagonal_across_stroke'] >= 95, pct
    assert pct['v8']['bounds'] == pct['v7']['bounds'] and pct['v8']['advance'] == pct['v7']['advance'] == 875, pct
    permille = glyph(after, '‰'); advance = after['hmtx'][new_cmap[ord('‰')]][0]
    lower_gap = sections(permille, 172)
    pct['permille'] = {'left': round(permille.bounds[0]), 'right': round(advance - permille.bounds[2]), 'advance': advance,
                       'lower_ring_gap': round(lower_gap[-2][0] - lower_gap[-3][1], 1)}
    assert abs(pct['permille']['left'] - pct['permille']['right']) <= 1 and pct['permille']['lower_ring_gap'] >= 25, pct['permille']
    counters = percent_counters()
    for char, minimum in (('%', 5), ('‰', 6)):
        for polarity in ('dark', 'light'):
            assert min(counters['v8'][char][polarity]['minimum_counter_areas_px2']) >= minimum, (char, polarity, counters['v8'][char])
    pct['counters_17px_16_phases'] = counters
    report['percent'] = pct

    # Guillemets and asterisk: finished ends, same place, same advances.
    ends = {}
    for char in '«»‹›*':
        old_path, new_path = glyph(before, char), glyph(after, char)
        ob, nb = old_path.bounds, new_path.bounds
        assert abs(ob[1] - nb[1]) <= 2 and abs(ob[3] - nb[3]) <= 2, (char, ob, nb)
        ends[char] = {'v7_bounds': [round(v) for v in ob], 'v8_bounds': [round(v) for v in nb],
                      'ink_area_change_pct': round(100 * (abs(new_path.area) / abs(old_path.area) - 1), 1)}
    report['finished_ends'] = {'spec': 'guillemets: 60-unit transition, 6-unit spread each side of an 83-unit stroke; '
                                       'asterisk: 40-unit transition, 2-unit spread each side of a 73-unit spoke',
                               **ends}

    # Every letter/figure pair stays free of ink collisions (as in v7).
    chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789' + NEW_LETTERS
    paths = {char: glyph(after, char) for char in chars}
    collisions = {}
    for a, b in itertools.product(chars, repeat=2):
        run = shape(data['v8'], a + b)
        dx = run[0][1]
        pa, pb = paths[a], paths[b]
        if pa.bounds[2] <= pb.bounds[0] + dx:
            continue
        overlap = pathops.op(pa, pb.transform(1, 0, 0, 1, dx, 0), pathops.PathOp.INTERSECTION)
        if abs(overlap.area) > .1:
            collisions[a + b] = round(abs(overlap.area), 2)
    assert not collisions, collisions
    report['letter_digit_pairs'] = {'characters': chars, 'tested': len(chars) ** 2, 'ink_collisions': collisions, 'area_tolerance_units2': .1}

    # New in v8: letters and figures against punctuation, in both orders.
    letters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'
    pairs = [a + b for a in letters for b in TRAILING] + [b + a for a in letters for b in LEADING]
    measured = {label: {pair: rows[label].gap(pair) for pair in pairs} for label in FONTS}
    tight = {label: sorted(((g, p) for p, g in values.items() if g is not None and g < MIN_GAP), key=lambda r: (r[0], r[1]))
             for label, values in measured.items()}
    assert all(g > 0 for g in measured['v8'].values() if g is not None), 'punctuation overlaps a letter'
    assert {p for _, p in tight['v8']} == set(FENCE_DESCENDERS), tight['v8']
    report['punctuation_gaps'] = {
        'method': 'unhinted FreeType at 1 px per unit; smallest same-row gap after HarfBuzz shaping',
        'tested_pairs': len(pairs), 'minimum_gap_units': MIN_GAP, 'documented_exceptions': list(FENCE_DESCENDERS),
        'below_minimum': {label: [f'{p} {g}' for g, p in rows_] for label, rows_ in tight.items()},
        'tightest_v8': [f'{p} {g}' for g, p in sorted((g, p) for p, g in measured['v8'].items() if g is not None)[:12]]}

    validation = json.loads(VALIDATION.read_text())
    assert validation['font_sha256'] == report['font_sha256']['v8'], 'Run validate.py first.'
    report['clocks'] = validation['clocks']
    report['phase_counter_minima'] = {char: {polarity: row[polarity]['minimum_sampled_counter_area_px2'] for polarity in ('dark', 'light')}
                                      for char, row in validation['phase_counters']['measurements']['glyphs'].items()}
    report['evidence_limits'] = ('A display candidate. 17px is the inherited minimum, not a text-role approval. '
                                'Native rasterizer outputs are not physical-device screenshots.')
    (OUT / 'drawing-review-v8.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print('PASS: frozen v7, scoped outline and kerning changes, A punctuation and quote gaps, % colour and 17px counters, '
          f'finished guillemets and asterisk, {len(chars) ** 2} letter/digit pairs and {len(pairs)} punctuation pairs.')


def comparison():
    im = Image.new('RGB', (2000, 1790), proof.PAPER)
    d = ImageDraw.Draw(im)
    text(im, 55, 60, 'Exciting Lilt / drawing review 08', 32, 'v8')
    text(im, 55, 105, 'A’s punctuation fits. The percent sign carries the figures’ colour. Guillemets and the asterisk end softly.', 23)
    d.line((1000, 145, 1000, 1580), fill='#cbd1c1')
    for x, face, label in [(55, 'v7', 'V7 / PRESERVED'), (1055, 'v8', 'V8 / CANDIDATE')]:
        text(im, x, 173, label, 17, weight=600)
        for y, size, run in [
            (292, 84, 'USA. A, “A”'), (403, 84, 'A’s  "A"  ‘A’'), (514, 84, 'Battery 4%'),
            (639, 110, '100% ‰'), (738, 51, '« Bonjour » ‹ Salut › *note'),
            (830, 44, 'Only 5% left. Charging to 80%.'), (906, 34, 'Plan “A” is set. See the USA, too.'),
            (965, 24, 'Battery at 4%. « Bonjour » ‹ › * 5‰ · USA.'), (1003, 17, 'Battery at 4%. Plan “A” for the USA. « Bonjour » * 5‰'),
            (1200, 190, '4%«*»'), (1290, 49, 'A. A, A” A’ ’A "A"'), (1368, 44, 'Á. Ą, Å” · ‹ oui › · ** '),
            (1423, 24, 'Only 5% left · Down 12% · ‰ · A, B, C. · “A” · ‹ › « »'),
            (1470, 36, 'Low battery: 4%. Plug in now.'), (1542, 48, '11:11  10:08  23:59'),
        ]:
            advance = text(im, x, y, run, size, face)
            assert advance < 925, (run, advance)
    text(im, 55, 1625, 'A. and A, keep a 70-unit gap; A” mirrors “A. Advances, figures and clocks are unchanged.', 21)
    credit(im, 1685)
    text(im, 55, 1754, 'HarfBuzz / FreeType. 17px remains the display floor; product selection and device review remain open.', 17, color=proof.MUTED)
    im.save(OUT / 'drawing-review-v8.png')


def details():
    im = Image.new('RGB', (2500, 2310), proof.PAPER)
    for x, face, label in [(55, 'v7', 'V7 / PRESERVED'), (1305, 'v8', 'V8 / CANDIDATE')]:
        text(im, x, 54, label, 19, weight=600)
        text(im, x, 620, 'A.%', 560, face)
        text(im, x, 1290, '«*»', 560, face)
        text(im, x, 1990, 'A”‹›', 500, face)
    credit(im, 2210)
    text(im, 55, 2280, '560px glyphs. The 17–48px sheet is the evidence at ordinary display sizes; kerning is shown as shaped.', 17, color=proof.MUTED)
    im.save(OUT / 'terminal-detail-v8.png')


def shipping():
    binary = render_harness.harness_binary()
    with tempfile.TemporaryDirectory(prefix='lilt-v8-') as td:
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
        text(im, 215, 86, 'V7 / PRESERVED', 18)
        text(im, 1205, 86, 'V8 / CANDIDATE', 18)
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
        im.crop((0, 0, im.width, y)).save(OUT / 'coherence-at-size-v8.png')
        im = Image.new('RGB', (3300, 2150), '#eeeeee')
        text(im, 35, 50, '17px / 5× nearest-neighbour enlargement of shipping-renderer pixels', 27)
        y = 105
        for _, _, run, pair in [row for row in rows if row[0] == 'dark' and row[1] == 17]:
            text(im, 35, y, run, 20)
            y += 22
            for label, path in zip(('V7', 'V8'), pair):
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
        im.crop((0, 0, im.width, y)).save(OUT / 'reading-floor-v8.png')
        (OUT / 'coherence-at-size-v8.json').write_text(json.dumps({
            'harness_sha256': sha(binary), 'font_sha256': {label: sha(p) for label, p in FONTS.items()},
            'sizes_px': [17, 24, 32, 48], 'polarities': ['dark', 'light'], 'strings': STRINGS,
            'tracking': 0, 'native_jobs': len(jobs), 'enlargement': '5x nearest-neighbour of the native 17px pixels',
            'limits': 'A display-floor proof, not text-role approval or physical-device review.'}, indent=2, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUT, help='write the review artifacts here (default: the v8 archive)')
    OUT = parser.parse_args().out
    OUT.mkdir(parents=True, exist_ok=True)
    measure()
    comparison()
    details()
    shipping()
    print('Wrote v7/v8 comparison, enlarged details, 64 native renders and 17px enlargement.')
