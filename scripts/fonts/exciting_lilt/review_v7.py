#!/usr/bin/env python3
"""Measure and proof the preserved Lilt v7 against the complete, frozen v6 drawing."""
# @ref LLP 0159#lilt-v7-stem-spacing-e-f-and-coverage — spacing, e, f and Latin Extended-A completion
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
from build import CAPITAL_ROOM
from review_v2 import render_harness, sections
from review_v3 import credit, glyph, text
from validate import shape

OUT = proof.OUT / 'versions/v7'
FONTS = {'v6': proof.V6, 'v7': proof.V7}
RESPACED = set('iıjlłĳȷG')
REDRAWN = set('efß')
CENTRED = set('\'"<>$§¶←→↑↓↔')
# Set iteration follows the per-process hash seed; replay the order the
# committed v7 report recorded so the preserved review reproduces byte for byte.
CENTRED_ORDER = '>\'$↑↓¶<←§"↔→'
NEW = 'ĐđĦħŦŧĿŀŊŋĸŉ'
STRINGS = [
    'little Illinois Tiffany. Battery at 4%.',
    'Getting started. Lily filled in.',
    'Đurđa · Ħal · Ŧavvá · Ŋuŋ · e-mail $12',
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


def frozen_v6():
    archive = proof.V6.parent
    manifest = json.loads((archive / 'archive-manifest.json').read_text())
    for filename, expected in manifest['sha256'].items():
        assert sha(archive / filename) == expected, ('v6 archive changed', filename)
    return {'status': 'PASS', 'files': len(manifest['sha256']), 'source_commit': manifest['source_commit']}


def base_of(char):
    decomposed = unicodedata.normalize('NFD', char)
    return decomposed[0] if len(decomposed) > 1 else char


def measure():
    faces = {label: TTFont(path) for label, path in FONTS.items()}
    before, after = faces['v6'], faces['v7']
    data = {label: path.read_bytes() for label, path in FONTS.items()}
    report = {'font_sha256': {label: sha(p) for label, p in FONTS.items()},
              'source_sha256': {name: sha(proof.V7.parent / 'source' / name) for name in ('build.py', 'terminals.py')},
              'v6_archive': frozen_v6()}
    old_cmap, new_cmap = before.getBestCmap(), after.getBestCmap()
    assert set(old_cmap) <= set(new_cmap)
    added = sorted(chr(cp) for cp in set(new_cmap) - set(old_cmap))
    assert added == sorted(NEW), added
    for field in ('ascent', 'descent', 'lineGap'):
        assert getattr(before['hhea'], field) == getattr(after['hhea'], field), field
    for field in ('sxHeight', 'sCapHeight', 'usWeightClass', 'sTypoAscender', 'sTypoDescender', 'usWinAscent', 'usWinDescent'):
        assert getattr(before['OS/2'], field) == getattr(after['OS/2'], field), field
    report['coverage'] = {'mapped_before': len(old_cmap), 'mapped_after': len(new_cmap), 'added': added,
                          'latin_extended_a_missing': [chr(cp) for cp in range(0x100, 0x180) if cp not in new_cmap]}
    assert not report['coverage']['latin_extended_a_missing']

    changed_outlines, changed_advances = [], []
    for cp, name in old_cmap.items():
        char = chr(cp)
        if before['glyf'][name].compile(before['glyf']) != after['glyf'][name].compile(after['glyf']):
            changed_outlines.append(char)
        if before['hmtx'][name][0] != after['hmtx'][new_cmap[cp]][0]:
            changed_advances.append(char)
    allowed = RESPACED | REDRAWN | CENTRED | {'ſ', 'æ', 'œ'}  # long s carries f; the ligatures carry e
    for char in changed_outlines:
        assert base_of(char) in allowed or char in allowed, ('unexpected outline change', char)
    for char in changed_advances:
        assert base_of(char) in RESPACED or char in RESPACED, ('unexpected advance change', char)
    report['changed_mapped_outlines'] = changed_outlines
    report['changed_advances'] = changed_advances
    report['retained'] = ('Line metrics, weight, proportions, figures, clocks, capitals other than G, and every '
                          'lowercase outside i/ı/j/l/ł/e/f/ß are byte-identical to v6.')

    # Stem letters sit on the n standard: i's stem, l's stem side and j's
    # stem side use n's 55 / 57 units; G keeps its left side and gives up 22
    # units of right sidebearing, matching a straight capital stem.
    n_left = sections(glyph(after, 'n'), 274)[0][0]
    n_right = after['hmtx'][new_cmap[ord('n')]][0] - sections(glyph(after, 'n'), 274)[-1][1]
    stems = {}
    for char in 'iıjl':
        run = sections(glyph(after, char), 274)
        old_run = sections(glyph(before, char), 274)
        advance = after['hmtx'][new_cmap[ord(char)]][0]
        stems[char] = {'v6': {'left': round(old_run[0][0], 1), 'right': round(before['hmtx'][old_cmap[ord(char)]][0] - old_run[-1][1], 1),
                              'advance': before['hmtx'][old_cmap[ord(char)]][0]},
                       'v7': {'left': round(run[0][0], 1), 'right': round(advance - run[-1][1], 1), 'advance': advance}}
    assert stems['i']['v7']['left'] == stems['ı']['v7']['left'] == stems['l']['v7']['left'] == n_left == 55, stems
    assert abs(stems['i']['v7']['right'] - n_right) <= 1 and abs(stems['j']['v7']['right'] - n_right) <= 1, (stems, n_right)
    assert stems['i']['v6']['left'] == 79 and stems['l']['v6']['left'] == 71 and stems['j']['v6']['right'] == 75
    g_bounds = {label: glyph(face, 'G').bounds for label, face in faces.items()}
    g_advance = {label: face['hmtx'][face.getBestCmap()[ord('G')]][0] for label, face in faces.items()}
    assert g_advance['v7'] == g_advance['v6'] - 22 and g_bounds['v7'] == g_bounds['v6']
    report['stem_spacing'] = {'n_reference': {'left': n_left, 'right': round(n_right, 1)}, **stems,
                              'G': {label: {'advance': g_advance[label], 'right': round(g_advance[label] - g_bounds[label][2], 1)} for label in faces}}

    # e carries o's weight at its crest and sides; the bar is a touch fuller.
    e = {label: glyph(face, 'e') for label, face in faces.items()}
    o_crest = vsections(glyph(after, 'o'), 303)[-1]
    crest = {label: vsections(path, 302)[-1] for label, path in e.items()}
    bar = {label: vsections(path, 302)[1] for label, path in e.items()}
    sides = {label: [round(w, 1) for w in (lambda s: [s[0][1] - s[0][0], s[-1][1] - s[-1][0]])(sections(path, 400))] for label, path in e.items()}
    report['e'] = {'o_crest': round(o_crest[1] - o_crest[0], 1),
                   'crest': {label: round(top - bottom, 1) for label, (bottom, top) in crest.items()},
                   'bar': {label: [round(bottom, 1), round(top, 1)] for label, (bottom, top) in bar.items()},
                   'sides_at_400': sides,
                   'eye_area_units2': {label: round(min(abs(c.area) for c in path.contours), 1) for label, path in e.items()}}
    # The crest closes most of the gap to o while the 17px eye keeps v6's 10 px².
    assert report['e']['crest']['v6'] < 62 and report['e']['crest']['v7'] >= 69
    assert 0 <= report['e']['o_crest'] - report['e']['crest']['v7'] <= 9
    assert e['v6'].bounds == e['v7'].bounds and after['hmtx'][new_cmap[ord('e')]] == before['hmtx'][old_cmap[ord('e')]]

    # f and ß hooks overshoot the ascender like a round letter.
    tops = {char: {label: round(glyph(face, char).bounds[3]) for label, face in faces.items()} for char in 'fßb'}
    assert tops['f']['v6'] == 766 and tops['f']['v7'] == 753 and tops['ß']['v7'] == 753 and tops['b']['v7'] == 740
    for char in 'ft':
        assert glyph(after, char).bounds[0] == glyph(before, char).bounds[0]
    report['ascender_hooks'] = {'ascender': 740, 'round_overshoot': 13, **tops}

    # Symbols are centred in their advances.
    centred = {}
    assert set(CENTRED_ORDER) == CENTRED
    for char in CENTRED_ORDER:
        b = glyph(after, char).bounds; advance = after['hmtx'][new_cmap[ord(char)]][0]
        centred[char] = {'left': round(b[0]), 'right': round(advance - b[2])}
        assert abs(centred[char]['left'] - centred[char]['right']) <= 2, (char, centred[char])
    report['centred_symbols'] = centred

    # New letters: Đ shares Ð's drawing; the bars sit on their base letters;
    # Ŋ/ŋ hooks reach j's depth; every new letter inherits kerning from its base.
    report['new_letters'] = {}
    assert after['glyf'][new_cmap[ord('Đ')]].compile(after['glyf']) == after['glyf'][new_cmap[ord('Ð')]].compile(after['glyf'])
    for char, base in zip(NEW, 'DdHhTtLlNnkn'):
        path, base_path = glyph(after, char), glyph(after, base)
        assert path.bounds[1] >= glyph(after, 'j').bounds[1] - 3, (char, path.bounds[1])
        if char not in 'Ŋŋ':
            assert path.bounds[1] == base_path.bounds[1], (char, 'baseline')
        report['new_letters'][char] = {'base': base, 'advance': after['hmtx'][new_cmap[ord(char)]][0], 'bounds': [round(v) for v in path.bounds]}
    for char in 'Ŋŋ':
        assert abs(glyph(after, char).bounds[1] - glyph(after, 'j').bounds[1]) <= 3, (char, glyph(after, char).bounds[1])
    sources = {label: ufoLib2.Font.open(path.with_suffix('.ufo')) for label, path in FONTS.items()}
    old_kern, new_kern = (source.kerning for source in sources.values())
    g_name = new_cmap[ord('G')]
    changed_pairs = {key: (value, new_kern.get(key)) for key, value in old_kern.items() if new_kern.get(key) != value}
    assert all(key[0] == g_name or sources['v7'][key[0]].components and sources['v7'][key[0]].components[0].baseGlyph == g_name
               for key in changed_pairs), changed_pairs
    assert all(old == -22 and new == -10 for old, new in changed_pairs.values()), changed_pairs
    added_pairs = {key for key in new_kern if key not in old_kern}
    new_names = {new_cmap[ord(char)] for char in NEW}
    assert all(key[0] in new_names or key[1] in new_names for key in added_pairs), added_pairs
    report['kerning'] = {'previous_pairs': len(old_kern), 'current_pairs': len(new_kern),
                         'G_to_AVWXY': '-22 → -10 after the tighter right side', 'pairs_inherited_by_new_letters': len(added_pairs)}

    chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789' + NEW
    paths = {char: glyph(after, char) for char in chars}
    collisions = {}
    for a, b in itertools.product(chars, repeat=2):
        run = shape(data['v7'], a + b)
        dx = run[0][1]
        pa, pb = paths[a], paths[b]
        if pa.bounds[2] <= pb.bounds[0] + dx:
            continue
        overlap = pathops.op(pa, pb.transform(1, 0, 0, 1, dx, 0), pathops.PathOp.INTERSECTION)
        if abs(overlap.area) > .1:
            collisions[a + b] = round(abs(overlap.area), 2)
    assert not collisions, collisions
    report['letter_digit_pairs'] = {'characters': chars, 'tested': len(chars) ** 2, 'ink_collisions': collisions, 'area_tolerance_units2': .1}
    validation = json.loads((OUT / 'validation.json').read_text())
    assert validation['font_sha256'] == report['font_sha256']['v7'], 'Run validate.py first.'
    report['clocks'] = validation['clocks']
    report['phase_counter_minima'] = {char: {polarity: row[polarity]['minimum_sampled_counter_area_px2'] for polarity in ('dark', 'light')}
                                      for char, row in validation['phase_counters']['measurements']['glyphs'].items()}
    report['evidence_limits'] = ('A display candidate. 17px is the inherited minimum, not a text-role approval. '
                                'Native rasterizer outputs are not physical-device screenshots.')
    (OUT / 'drawing-review-v7.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print('PASS: frozen v6, scoped outline/advance changes, stem spacing, e weight, hooks, centred symbols, '
          f'{len(NEW)} new letters, kerning inheritance and {len(chars) ** 2} letter/digit pairs.')


def comparison():
    im = Image.new('RGB', (2000, 1790), proof.PAPER)
    d = ImageDraw.Draw(im)
    text(im, 55, 60, 'Exciting Lilt / drawing review 07', 32, 'v7')
    text(im, 55, 105, 'Stems on one rhythm. A fuller e. Hooks on the ascender line. The rest of Latin Extended-A.', 23)
    d.line((1000, 145, 1000, 1580), fill='#cbd1c1')
    for x, face, label in [(55, 'v6', 'V6 / PRESERVED'), (1055, 'v7', 'V7 / CANDIDATE')]:
        text(im, x, 173, label, 17, weight=600)
        for y, size, run in [
            (292, 84, 'little Illinois'), (403, 84, 'Tiffany filled'), (514, 84, 'minimum will'),
            (639, 110, 'eoc off fb'), (738, 51, 'Hello, Lily. Still filling in.'),
            (830, 44, 'Getting started. GH GO AG.'), (906, 34, 'Your files are safe. Illinois still will fill.'),
            (965, 24, 'Tiffany took the little lift. Lily filled in.'), (1003, 17, 'Tiffany took the little lift. Lily filled in Illinois.'),
            (1200, 190, 'e f ß Ŋ ŋ'), (1290, 49, 'Đurđa · Ħal · Ŧavvá · Ŀleida'), (1368, 44, 'e-mail $12 · § 4 · ¶ · ‹<>› ← →'),
            (1423, 24, 'Đurđa Ŀleida Ħal Saflieni Ŋuŋ ĸ ŉ · $12 §4 ¶ "a" <b>'),
            (1470, 36, 'Quiet Quay, “Hello, you.”'), (1542, 48, '11:11  10:08  23:59'),
        ]:
            advance = text(im, x, y, run, size, face)
            assert advance < 925, (run, advance)
    text(im, 55, 1625, 'i, l and j take n’s stem sidebearings; G gives up 22 units. Every other advance is fixed.', 21)
    credit(im, 1685)
    text(im, 55, 1754, 'HarfBuzz / FreeType. 17px remains the display floor; product selection and device review remain open.', 17, color=proof.MUTED)
    im.save(OUT / 'drawing-review-v7.png')


def details():
    im = Image.new('RGB', (2500, 2310), proof.PAPER)
    for x, face, label in [(55, 'v6', 'V6 / PRESERVED'), (1305, 'v7', 'V7 / CANDIDATE')]:
        text(im, x, 54, label, 19, weight=600)
        text(im, x, 620, 'eoc', 560, face)
        text(im, x, 1290, 'fb ß', 560, face)
        text(im, x, 1990, 'ilj G', 500, face)
    credit(im, 2210)
    text(im, 55, 2280, '560px letters. The 17–48px sheet is the evidence at ordinary display sizes; Ŋ ŋ and the barred letters are new in v7.', 17, color=proof.MUTED)
    im.save(OUT / 'terminal-detail-v7.png')


def shipping():
    binary = render_harness.harness_binary()
    with tempfile.TemporaryDirectory(prefix='lilt-v7-') as td:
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
        text(im, 215, 86, 'V6 / PRESERVED', 18)
        text(im, 1205, 86, 'V7 / CANDIDATE', 18)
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
        im.crop((0, 0, im.width, y)).save(OUT / 'coherence-at-size-v7.png')
        im = Image.new('RGB', (3300, 2150), '#eeeeee')
        text(im, 35, 50, '17px / 5× nearest-neighbour enlargement of shipping-renderer pixels', 27)
        y = 105
        for _, _, run, pair in [row for row in rows if row[0] == 'dark' and row[1] == 17]:
            text(im, 35, y, run, 20)
            y += 22
            for label, path in zip(('V6', 'V7'), pair):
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
        im.crop((0, 0, im.width, y)).save(OUT / 'reading-floor-v7.png')
        (OUT / 'coherence-at-size-v7.json').write_text(json.dumps({
            'harness_sha256': sha(binary), 'font_sha256': {label: sha(p) for label, p in FONTS.items()},
            'sizes_px': [17, 24, 32, 48], 'polarities': ['dark', 'light'], 'strings': STRINGS,
            'tracking': 0, 'native_jobs': len(jobs), 'enlargement': '5x nearest-neighbour of the native 17px pixels',
            'limits': 'A display-floor proof, not text-role approval or physical-device review.'}, indent=2) + '\n')


if __name__ == '__main__':
    measure()
    comparison()
    details()
    shipping()
    print('Wrote v6/v7 comparison, enlarged details, 64 native renders and 17px enlargement.')
