#!/usr/bin/env python3
"""Measure and proof the Lilt v10 candidate, a heavier Bold, against the frozen v9 drawing."""
# @ref LLP 0159#lilt-v10-a-heavier-bold — one weight pass, restored zones, rebalanced 17px counters
from __future__ import annotations

import collections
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
from review_v2 import gates, render_harness, sections
from review_v3 import credit, glyph, text
from review_v8 import InkRows, vsections
from review_v9 import (FENCE_DESCENDERS, FENCES, IFORMS, LEADING, MATH, MIN_GAP, NEW_LETTERS, TRAILING,
                       base, centre, optical_gap)
from validate import shape

OUT = proof.OUT
FONTS = {'v9': proof.V9, 'v10': proof.LILT}
SANS = {weight: proof.ROOT / f'fonts/exposure-sans/original-10/ExposureSansOriginal10-{weight}.ttf'
        for weight in ('Regular', 'Medium', 'Semibold', 'Bold')}
proof.FACES.update({'s10' + weight[0].lower(): path for weight, path in SANS.items()})
WEIGHT = {'dx': 11, 'dy': 6, 'room': 5}
LOWER, UPPER, FIGURES = 'abcdefghijklmnopqrstuvwxyz', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', '0123456789'
# Advance changes beyond the weight pass's +12 (2 dx - 2 room), each named in build.py.
DIAGONAL = set('AVWXYvwxyÀÁÂÃÄÅÝýÿĀĂĄŴŵŶŷŸ')          # room 0 on both open sides: +22
HALF_DIAGONAL = set('KkÆĶķĸ')                          # one open side: +17
WIDER = {'æ': 26, 'œ': 27, '«': 30, '»': 30, 'ď': 34, 'ľ': 34, 'ť': 34, '%': 66, '‰': 89}
WIDER.update({c: 28 for c in 'eèéêëēĕėęě'})             # e is 16 wider before the weight pass
# 17px census: the count changes against v9 that remain, each explained in LLP 0159.
CENSUS_CHANGES = {'@': 'the head sits 3.5 units from the ring (v9 2); at 17px it leaves at least three enclosed spaces (v9 two)',
                  'ª': 'the bowl no longer breaks open (v9 [0, 1]); a 2 px² aperture pocket appears in some phases',
                  'Ţ': 'the cedilla’s own 1 px² curl pocket, already in v9’s ¸ Ç ç Ş ş ţ'}
STRINGS = [
    'Turn off your phone?',
    'Battery at 4% · 5‰ · 10:08',
    'Crème brûlée · São Paulo',
    'Enjoy Fiji · YOUR VOLUME',
    'ß & g · © ® · « Tīkls »',
]
TITLE, BODY = 'Turn off your phone?', 'Calls and alarms pause until you turn it on again.'
ACTIONS = ('Turn off', 'Cancel')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frozen_v9():
    archive = proof.V9.parent
    manifest = json.loads((archive / 'archive-manifest.json').read_text())
    for filename, expected in manifest['sha256'].items():
        assert sha(archive / filename) == expected, ('v9 archive changed', filename)
    return {'status': 'PASS', 'files': len(manifest['sha256']), 'source_commit': manifest['source_commit']}


def density(face, chars, height):
    """Outline ink: summed glyph area over summed advance x height (the 2026-09-29 review's measure)."""
    cmap = face.getBestCmap()
    area = sum(abs(glyph(face, c).area) for c in chars)
    return round(area / (sum(face['hmtx'][cmap[ord(c)]][0] for c in chars) * height), 3)


def run_jobs(jobs):
    """Render harness jobs in one batch; returns the job list with 'out' paths filled."""
    binary = render_harness.harness_binary()
    capabilities = subprocess.run([str(binary), '--capabilities'], capture_output=True, text=True)
    assert json.loads(capabilities.stdout).get('origin_offsets_px') is True, 'harness lacks fractional origins'
    td = Path(tempfile.mkdtemp(prefix='lilt-v10-'))
    for index, job in enumerate(jobs):
        job['out'] = str(td / f'{index}.ppm')
    (td / 'jobs.json').write_text(json.dumps({'jobs': jobs}, ensure_ascii=False, sort_keys=True))
    subprocess.run([str(binary), '--batch', str(td / 'jobs.json')], check=True, capture_output=True, cwd=str(proof.ROOT))
    return jobs


def counter_census(chars):
    """Enclosed background components at 17px, 16 quarter-pixel phases, both polarities."""
    jobs, keys = [], []
    for label, path in FONTS.items():
        for char in chars:
            for polarity in ('dark', 'light'):
                for origin_y in gates.COUNTER_ORIGIN_OFFSETS_PX:
                    for origin_x in gates.COUNTER_ORIGIN_OFFSETS_PX:
                        jobs.append({'font': str(path), 'padding_px': render_harness.DEFAULT_PADDING_PX,
                                     'polarity': polarity, 'size_px': gates.COUNTER_SIZE_PX, 'text': char,
                                     'origin_x_px': origin_x, 'origin_y_px': origin_y})
                        keys.append((label, char))
    found = {}
    for job, (label, char) in zip(run_jobs(jobs), keys):
        components = gates._background_components(Path(job['out']), job['polarity'])['enclosed_components']
        row = found.setdefault(label, {}).setdefault(char, {'counts': set(), 'areas': collections.defaultdict(list)})
        row['counts'].add(len(components))
        # Counters are named left to right by centroid; identity follows location.
        for index, component in enumerate(sorted(components, key=lambda c: c['centroid_px']['x'])):
            row['areas'][(len(components), index)].append(component['area_px2'])
    return found


def rendered_density(jobs_and_fonts):
    """Native ink per x-height box: summed coverage over (shaped advance x x-height), both in pixels."""
    results = []
    for job, face in zip(run_jobs([job for job, _ in jobs_and_fonts]), [face for _, face in jobs_and_fonts]):
        width, height, pixels = render_harness.read_ppm(Path(job['out']))
        ink = sum(255 - (299 * pixels[i] + 587 * pixels[i + 1] + 114 * pixels[i + 2]) // 1000
                  for i in range(0, len(pixels), 3)) / 255
        advance = sum(row[1] for row in shape(Path(job['font']).read_bytes(), job['text'])) / face['head'].unitsPerEm * job['size_px']
        x_height = face['OS/2'].sxHeight / face['head'].unitsPerEm * job['size_px']
        results.append(round(ink / (advance * x_height), 3))
    return results


def measure():
    faces = {label: TTFont(path) for label, path in FONTS.items()}
    before, after = faces['v9'], faces['v10']
    sans = {weight: TTFont(path) for weight, path in SANS.items()}
    data = {label: path.read_bytes() for label, path in FONTS.items()}
    report = {'font_sha256': {label: sha(p) for label, p in FONTS.items()},
              'sans_original_10_sha256': {weight: sha(p) for weight, p in SANS.items()},
              'source_sha256': {name: sha(Path(__file__).with_name(name)) for name in ('build.py', 'terminals.py', 'weight.py')},
              'v9_archive': frozen_v9()}
    old_cmap, new_cmap = before.getBestCmap(), after.getBestCmap()
    assert old_cmap == new_cmap and len(new_cmap) == 364, 'coverage changed'
    for field in ('ascent', 'descent', 'lineGap'):
        assert getattr(before['hhea'], field) == getattr(after['hhea'], field), field
    for field in ('sxHeight', 'sCapHeight', 'usWeightClass', 'sTypoAscender', 'sTypoDescender', 'usWinAscent', 'usWinDescent'):
        assert getattr(before['OS/2'], field) == getattr(after['OS/2'], field), field
    assert abs(after['head'].fontRevision - .010) < .00002, after['head'].fontRevision
    assert after['head'].yMax <= after['OS/2'].usWinAscent and -after['head'].yMin <= after['OS/2'].usWinDescent

    # Every drawn glyph is regrown; advances change only as build.py names.
    unchanged, deltas = [], collections.defaultdict(list)
    for cp, name in sorted(new_cmap.items()):
        char = chr(cp)
        if before['glyf'][name].compile(before['glyf']) == after['glyf'][name].compile(after['glyf']):
            unchanged.append(char)
        delta = after['hmtx'][name][0] - before['hmtx'][name][0]
        deltas[delta].append(char)
        blank = not list(glyph(after, char).contours)
        spacing_accent = char in '`´¨¯¸' or unicodedata.category(char) == 'Mn'
        expected = 0 if blank or spacing_accent else WIDER.get(char, 22 if char in DIAGONAL else 17 if char in HALF_DIAGONAL else 12)
        if char == '\u2007':
            expected = 12  # the figure space keeps the figures' advance
        assert delta == expected, (char, delta, expected)
    assert all(not list(glyph(after, c).contours) for c in unchanged), unchanged
    report['outlines'] = {'mapped': len(new_cmap), 'unchanged': [f'U+{ord(c):04X}' for c in unchanged],
                          'note': 'every mapped glyph with ink is regrown; the unchanged ones are spaces'}
    report['advance_changes'] = {str(delta): ''.join(chars) for delta, chars in sorted(deltas.items())}
    report['added_or_removed_glyphs'] = sorted(set(after.getGlyphOrder()) ^ set(before.getGlyphOrder()))
    assert not report['added_or_removed_glyphs']

    # Weight: outline ink against Exposure Sans Original 10.
    table = {}
    for label, face in [('lilt_v9', before), ('lilt_v10', after)] + [(f'sans10_{w.lower()}', f) for w, f in sans.items()]:
        x_height, cap = face['OS/2'].sxHeight, face['OS/2'].sCapHeight
        table[label] = {'lowercase': density(face, LOWER, x_height), 'capitals': density(face, UPPER, cap),
                        'figures': density(face, FIGURES, cap)}
    assert .56 <= table['lilt_v10']['lowercase'] <= .58, table['lilt_v10']
    report['ink_density'] = {'method': 'Σ outline area / Σ (advance × x-height), a–z; capitals and figures use cap height',
                             'fonts': table}

    # Stems, ends and horizontals: stems gain 22, horizontals about 10, ends keep v9's ratio.
    def run(path, y, index=0):
        a, b = sections(path, y)[index]
        return round(b - a, 1)
    stems = {}
    for label, face in faces.items():
        n, o, H, e = (glyph(face, c) for c in 'noHe')
        foot = max(run(n, y / 2) for y in range(0, 160))
        waist = run(n, 274)
        o_centre, H_centre, e_centre = ((p.bounds[0] + p.bounds[2]) / 2 for p in (o, H, e))
        stems[label] = {'n_waist': waist, 'n_foot_max': foot, 'end_to_waist': round(foot / waist, 3),
                        'o_sides': [round(b - a, 1) for a, b in sections(o, 274)],
                        'o_top_bottom': [round(b - a, 1) for a, b in vsections(o, o_centre)],
                        'H_stems': [round(b - a, 1) for a, b in sections(H, 500)],
                        'H_bar': [round(b - a, 1) for a, b in vsections(H, H_centre)],
                        'e_bar': round(vsections(e, e_centre)[1][1] - vsections(e, e_centre)[1][0], 1),
                        'o_side_to_top': round(run(o, 274) / (vsections(o, o_centre)[0][1] - vsections(o, o_centre)[0][0]), 2)}
    assert stems['v9']['n_waist'] == 120 and stems['v10']['n_waist'] == 142, stems
    assert abs(stems['v10']['end_to_waist'] - stems['v9']['end_to_waist']) <= .01, stems
    assert stems['v10']['H_stems'] == [142.0, 142.0] and stems['v10']['o_sides'] == [153.0, 153.0], stems
    report['strokes'] = stems
    report['strokes']['stem_to_x_height'] = {label: round(row['n_waist'] / 548, 3) for label, row in stems.items()}

    # Zones: the weight grows inward from every alignment edge.
    zones = {}
    for char, index in [('x', 3), ('H', 3), ('h', 3), ('p', 1), ('o', 1), ('o', 3), ('O', 1), ('O', 3), ('g', 1)]:
        values = [round(glyph(face, char).bounds[index]) for face in (before, after)]
        assert values[0] == values[1], (char, index, values)
        zones[f'{char}_{"top" if index == 3 else "bottom"}'] = values[1]
    report['zones'] = zones

    # Spacing: each sidebearing gives back 5 units at the stems.
    spacing = {}
    for label, face in faces.items():
        cmap = face.getBestCmap()
        n, H = glyph(face, 'n'), glyph(face, 'H')
        spacing[label] = {'n_at_waist': [round(sections(n, 274)[0][0], 1), round(face['hmtx'][cmap[ord('n')]][0] - sections(n, 274)[-1][1], 1)],
                          'H_at_500': [round(sections(H, 500)[0][0], 1), round(face['hmtx'][cmap[ord('H')]][0] - sections(H, 500)[-1][1], 1)],
                          'o_bounds': [round(glyph(face, 'o').bounds[0]), round(face['hmtx'][cmap[ord('o')]][0] - glyph(face, 'o').bounds[2])]}
    assert all(abs(a - b - WEIGHT['room']) <= .5 for key in ('n_at_waist', 'H_at_500', 'o_bounds')
               for a, b in zip(spacing['v9'][key], spacing['v10'][key])), spacing
    rows = {label: InkRows(path) for label, path in FONTS.items()}
    area = {pair: {label: optical_gap(rows[label], data[label], pair, top=548 if pair.islower() else 716) for label in FONTS}
            for pair in ('nn', 'no', 'oo', 'nl', 'HH', 'HO', 'OO')}
    report['spacing'] = {'sidebearings': spacing, 'area_model_units': area}

    # Clock: tabular figures, the figure colon between two figures, one width.
    family_validation = json.loads((OUT / 'validation.json').read_text())
    validation = family_validation['styles']['Bold']
    assert validation['font_sha256'] == report['font_sha256']['v10'], 'Run validate.py first.'
    # The family's Semibold is v9's drawing; validate.py proves it file by file.
    assert family_validation['semibold_matches_v9']['status'] == 'PASS'
    report['semibold'] = {'drawing': 'v9 (0.009) exactly, as Exciting Lilt Semibold 0.010',
                          'proof': family_validation['semibold_matches_v9']}
    assert validation['clocks']['figure_advance'] == 663 and validation['clocks']['advance_units'] == 2954, validation['clocks']
    clock = gates._glyph_path(after, 'colon.fig')
    assert centre(clock) == 358 and after['hmtx']['colon.fig'][0] == 302, (centre(clock), after['hmtx']['colon.fig'])
    order = after.getGlyphOrder()
    shaped = {s: [order[r[0]] for r in shape(data['v10'], s)] for s in ('10:08', '9:41', 'Error:', 'a:b')}
    assert shaped['10:08'][2] == shaped['9:41'][1] == 'colon.fig' and shaped['Error:'][-1] == shaped['a:b'][1] == 'colon', shaped
    report['clocks'] = {'v9': {'figure_advance': 651, 'colon_fig': 290, 'HH:MM_units': 2894},
                        'v10': {'figure_advance': 663, 'colon_fig': 302, 'HH:MM_units': 2954},
                        'colon_fig_centre': 358, 'validation': validation['clocks'], 'colons': validation['colons']}

    # One math axis, one fence height.
    math = {char: centre(glyph(after, char)) for char in MATH}
    assert all(abs(v - 314) <= 1 for v in math.values()), math
    fences = {char: [round(v) for v in glyph(after, char).bounds] for char in FENCES}
    assert all(b[1] == -190 and b[3] == 770 for b in fences.values()), fences
    report['mathematics_centres'] = math
    report['fence_bounds'] = fences

    # Kerning: every v9 pair stays or moves in a named clearance group; additions are named too.
    sources = {label: ufoLib2.Font.open(path.with_suffix('.ufo')) for label, path in FONTS.items()}
    old_kern, new_kern = sources['v9'].kerning, sources['v10'].kerning
    assert sources['v9'].groups == sources['v10'].groups
    assert set(old_kern) <= set(new_kern), 'a v9 kerning pair went away'
    chars = {g.name: chr(g.unicodes[0]) for g in sources['v10'] if g.unicodes}
    def char_of(glyph_name):
        return chars.get(glyph_name, glyph_name)
    j_after = {'(': 58, '¿': 61}
    j_beside = {'q': 56, 'Q': 33, 'į': 69, 'Į': 39, 'ų': 38, 'ą': 20}
    groups = collections.defaultdict(list)
    for key, value in new_kern.items():
        if old_kern.get(key) == value:
            continue
        a, b = char_of(key[0]), char_of(key[1])
        ba, bb = base(a), base(b)
        if ba in 'TVWXYFf' and b in IFORMS:
            label = 'wide marks on ī ĩ ĭ î ï'
        elif (a in IFORMS + 'ìí' and b in ')]}') or (a in '([{' and b in IFORMS + 'ìí'):
            label = 'marks beside fences'
        elif a in '([{¡¿' and b in 'jĵȷ':
            assert value == j_after.get(a, 57), (a, b, value); label = 'j after fences and ¡ ¿'
        elif a in j_beside and b in 'jĵȷ':
            assert value == j_beside[a], (a, b, value); label = 'j beside q, Q and ogonek letters'
        elif a in 'jĵȷ' and b in 'jĵȷ':
            assert value == 14; label = 'j beside j'
        elif ba == 'r' and b == '?':
            assert value == 7; label = 'r before ?'
        elif (ba == 'Y' and b == ']') or (a == '[' and bb == 'Y'):
            assert value == 1; label = 'Y inside brackets'
        else:
            raise AssertionError(('unexpected kerning change', a, b, old_kern.get(key), value))
        assert value > 0
        groups[label].append(f'{a}{b} {old_kern.get(key, 0)}→{value}')
    report['kerning'] = {'v9_pairs': len(old_kern), 'v10_pairs': len(new_kern),
                         'changed': sum(1 for k in old_kern if new_kern[k] != old_kern[k]),
                         'added': len(set(new_kern) - set(old_kern)),
                         'groups': {label: sorted(values) for label, values in sorted(groups.items())}}

    # Wide marks, j, fences, letters/figures and punctuation: the v9 checks at the v10 geometry.
    accents = {a + b: {label: rows[label].gap(a + b) for label in FONTS} for a in 'TVWXYFfŢŤŦȚÝŶŸŴ' for b in IFORMS}
    assert all(row['v10'] >= 9 for row in accents.values()), {k: v for k, v in accents.items() if v['v10'] < 9}
    words = {'Tīkls': 'Tī', 'Vīns': 'Vī', 'fît': 'fî', 'Įjungti': 'Įj', 'įjungti': 'įj', 'naujųjų': 'ųj'}
    report['accent_pairs'] = {'target_gap_units': 10, 'minimum': min(row['v10'] for row in accents.values()),
                              'real_words': {w: {'pair': p, **{label: rows[label].gap(p) for label in FONTS}} for w, p in words.items()}}
    j_pairs = {p: {label: rows[label].gap(p) for label in FONTS}
               for p in ['(j', '[j', '{j', '¡j', '¿j', 'qj', 'Qj', 'gj', 'yj', 'pj', 'jj', 'įj', 'Įj', 'ųj', 'ąj', 'ij', 'aj', 'nj', 'oj']}
    for p in ('(j', '[j', '{j', '¡j', '¿j'):
        assert j_pairs[p]['v10'] == j_pairs[p]['v9'], (p, j_pairs[p])
    assert all(j_pairs[p]['v10'] >= 10 for p in ('qj', 'Qj', 'įj', 'Įj', 'ųj', 'ąj', 'jj')), j_pairs
    assert all(j_pairs[p]['v10'] > 0 for p in j_pairs), j_pairs
    report['j_pairs_ink_gaps'] = j_pairs
    in_font = set(chars.values())
    fence_gaps = {}
    for char in sorted(in_font):
        if unicodedata.category(char)[0] not in 'LN':
            continue
        for pair in [char + f for f in ')]}'] + [f + char for f in '([{']:
            gap = rows['v10'].gap(pair)
            if gap is not None and gap < 25:
                fence_gaps[pair] = {'v9': rows['v9'].gap(pair), 'v10': gap}
    assert all(row['v10'] >= 10 for row in fence_gaps.values()), fence_gaps
    report['fences_closest_letters'] = dict(sorted(fence_gaps.items(), key=lambda kv: (kv[1]['v10'], kv[0])))
    chars74 = LOWER.upper() + LOWER + FIGURES + NEW_LETTERS
    paths = {char: glyph(after, char) for char in chars74}
    collisions = {}
    for a, b in itertools.product(chars74, repeat=2):
        dx = shape(data['v10'], a + b)[0][1]
        pa, pb = paths[a], paths[b]
        if pa.bounds[2] <= pb.bounds[0] + dx:
            continue
        overlap = pathops.op(pa, pb.transform(1, 0, 0, 1, dx, 0), pathops.PathOp.INTERSECTION)
        if abs(overlap.area) > .1:
            collisions[a + b] = round(abs(overlap.area), 2)
    assert not collisions, collisions
    report['letter_digit_pairs'] = {'tested': len(chars74) ** 2, 'ink_collisions': collisions, 'area_tolerance_units2': .1}
    letters = UPPER + LOWER + FIGURES
    pairs = [a + b for a in letters for b in TRAILING] + [b + a for a in letters for b in LEADING]
    measured = {label: {pair: rows[label].gap(pair) for pair in pairs} for label in FONTS}
    tight = {label: sorted(((g, p) for p, g in values.items() if g is not None and g < MIN_GAP)) for label, values in measured.items()}
    assert all(g > 0 for g in measured['v10'].values() if g is not None), 'punctuation overlaps a letter'
    assert {p for _, p in tight['v10']} == set(FENCE_DESCENDERS), tight['v10']
    report['punctuation_gaps'] = {'tested_pairs': len(pairs), 'minimum_gap_units': MIN_GAP,
                                  'documented_exceptions': list(FENCE_DESCENDERS),
                                  'below_minimum': {label: [f'{p} {g}' for g, p in rows_] for label, rows_ in tight.items()},
                                  'tightest_v10': [f'{p} {g}' for g, p in sorted((g, p) for p, g in measured['v10'].items() if g is not None)[:12]]}

    # 17px counters: the shared gate's floors, the v8/v9 symbol floors and a whole-font census.
    report['phase_counter_gate'] = {char: {pol: row[pol]['minimum_sampled_counter_area_px2'] for pol in ('dark', 'light')}
                                    for char, row in validation['phase_counters']['measurements']['glyphs'].items()}
    census_chars = [chr(c) for c in sorted(new_cmap) if not unicodedata.category(chr(c)).startswith(('Z', 'C', 'M'))]
    census = counter_census(census_chars)
    symbols = {}
    for char, count, floor in (('%', 2, 5), ('‰', 3, 6), ('©', 1, 60), ('®', None, 7), ('&', 2, 4)):
        row = {label: {'counts': sorted(census[label][char]['counts']),
                       'minimum_px2': min(min(v) for v in census[label][char]['areas'].values())} for label in FONTS}
        if count is not None:
            assert row['v10']['counts'] == [count], (char, row)
        assert row['v10']['minimum_px2'] >= floor, (char, row, floor)
        symbols[char] = row
    changes, improvements = {}, []
    for char in census_chars:
        old, new = census['v9'][char]['counts'], census['v10'][char]['counts']
        if max(new) > max(old) or min(new) != min(old):
            changes[char] = {'v9': sorted(old), 'v10': sorted(new), 'why': CENSUS_CHANGES.get(char)}
        elif max(new) < max(old):
            improvements.append(char)
    assert set(changes) == set(CENSUS_CHANGES), sorted(changes)
    report['counters_17px'] = {'symbols': symbols, 'census_glyphs': len(census_chars), 'phases': 16,
                               'polarities': ['dark', 'light'], 'count_changes': changes,
                               'fewer_pockets_than_v9': ''.join(improvements)}
    assert after['glyf']['at'].numberOfContours == before['glyf']['at'].numberOfContours == 2

    # Pairing: a Lilt title over Sans text, and a Lilt primary action beside a Sans secondary one.
    specs = []
    for size in (28, 32, 36):
        for label, path, face in [('lilt_v9', proof.V9, before), ('lilt_v10', proof.LILT, after),
                                  ('sans10_semibold', SANS['Semibold'], sans['Semibold']), ('sans10_bold', SANS['Bold'], sans['Bold'])]:
            specs.append((('title', size, label), {'font': str(path), 'text': TITLE, 'size_px': size, 'polarity': 'dark', 'padding_px': 8}, face))
    specs.append((('body', 17, 'sans10_regular'), {'font': str(SANS['Regular']), 'text': BODY, 'size_px': 17, 'polarity': 'dark', 'padding_px': 8}, sans['Regular']))
    for string in ACTIONS:
        for label, path, face in [('lilt_v9', proof.V9, before), ('lilt_v10', proof.LILT, after),
                                  ('sans10_semibold', SANS['Semibold'], sans['Semibold']), ('sans10_bold', SANS['Bold'], sans['Bold'])]:
            specs.append((('action', string, label), {'font': str(path), 'text': string, 'size_px': 17, 'polarity': 'dark', 'padding_px': 8}, face))
    values = rendered_density([(job, face) for _, job, face in specs])
    pairing = {'method': 'native harness, dark polarity: summed coverage / (shaped advance × x-height), both in px',
               'title': {}, 'body_17px_sans10_regular': None, 'actions_17px': {}}
    for (kind, key, label), value in zip([k for k, _, _ in specs], values):
        if kind == 'title':
            pairing['title'].setdefault(f'{key}px', {})[label] = value
        elif kind == 'body':
            pairing['body_17px_sans10_regular'] = value
        else:
            pairing['actions_17px'].setdefault(key, {})[label] = value
    report['pairing_density'] = pairing
    report['evidence_limits'] = ('A display candidate. 17px is the inherited minimum, not a text-role approval. '
                                 'Native rasterizer outputs are not physical-device screenshots.')
    (OUT / 'drawing-review-v10.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print(f"PASS: frozen v9, 364 regrown glyphs, density {table['lilt_v9']['lowercase']} → {table['lilt_v10']['lowercase']} "
          f"(Sans 10 Bold {table['sans10_bold']['lowercase']}), zones, spacing, clock 2,954, kerning groups, "
          f"{len(chars74) ** 2} letter/digit and {len(pairs)} punctuation pairs, 17px census of {len(census_chars)} glyphs.")
    return report


def comparison():
    im = Image.new('RGB', (2000, 1960), proof.PAPER)
    d = ImageDraw.Draw(im)
    text(im, 55, 60, 'Exciting Lilt / drawing review 10', 32, 'lilt')
    text(im, 55, 105, 'A heavier Bold: stems 120 → 142, horizontals 78 → 88, ends and zones kept, 17px counters rebalanced.', 23)
    d.line((1000, 145, 1000, 1760), fill='#cbd1c1')
    for x, face, label in [(55, 'v9', 'V9 / PRESERVED'), (1055, 'lilt', 'V10 / CANDIDATE')]:
        text(im, x, 173, label, 17, weight=600)
        for y, size, run in [
            (292, 84, 'Hamburgefonts'), (403, 84, 'Lilt 10:08'), (514, 84, 'RQ@ g ß & %'),
            (618, 60, 'Crème brûlée · São'), (700, 44, 'Welcome back, Charlie.'),
            (768, 34, 'Phone is too hot (45°C).'), (820, 24, 'YOUR VOLUME · YOYO · DAY · naïve · Tīkls'),
            (858, 17, 'Battery at 4% · 5‰ · © ® · « Bonjour » · Enjoy Fiji · Project'),
        ]:
            advance = text(im, x, y, run, size, face)
            assert advance < 925, (run, advance)
        # A title over Sans text, then a primary action beside Sans secondary ones.
        y = 960
        for size in (36, 32, 28):
            text(im, x, y, TITLE, size, face)
            text(im, x, y + 30, BODY, 17, 's10r')
            y += 100
        for secondary in ('s10s', 's10b'):
            d.rounded_rectangle((x, y - 26, x + 150, y + 14), radius=20, fill=proof.INK)
            text(im, x + 30, y, ACTIONS[0], 17, face, color='#f3f0e6')
            d.rounded_rectangle((x + 180, y - 26, x + 330, y + 14), radius=20, outline=proof.INK, width=2)
            text(im, x + 222, y, ACTIONS[1], 17, secondary)
            text(im, x + 360, y, 'Sans 10 ' + ('Semibold' if secondary == 's10s' else 'Bold'), 15, color=proof.MUTED)
            y += 64
        text(im, x, y + 250, 'aegs', 230, face)
    text(im, 55, 1805, 'Times take 2,954 units (v9 2,894): figures 663, the figure colon 302. Pairing text: Exposure Sans Original 10.', 21)
    credit(im, 1850)
    text(im, 55, 1916, 'HarfBuzz / FreeType. 17px remains the display floor; product selection and device review remain open.', 17, color=proof.MUTED)
    im.save(OUT / 'drawing-review-v10.png')


def details():
    im = Image.new('RGB', (2500, 2310), proof.PAPER)
    for x, face, label in [(55, 'v9', 'V9 / PRESERVED'), (1305, 'lilt', 'V10 / CANDIDATE')]:
        text(im, x, 54, label, 19, weight=600)
        text(im, x, 620, 'nar', 500, face)
        text(im, x, 1290, 'e@%', 440, face)
        text(im, x, 1990, 'gß©', 500, face)
    credit(im, 2210)
    text(im, 55, 2280, 'Enlarged glyphs: soft ends at the heavier weight. The 17–48px sheet is the evidence at display sizes.', 17, color=proof.MUTED)
    im.save(OUT / 'terminal-detail-v10.png')


def shipping():
    binary = render_harness.harness_binary()
    jobs, rows = [], []
    for polarity in ('dark', 'light'):
        for size in (17, 24, 32, 48):
            for run in STRINGS:
                pair = []
                for path in FONTS.values():
                    jobs.append({'font': str(path), 'text': run, 'size_px': size, 'polarity': polarity, 'padding_px': 8})
                    pair.append(len(jobs) - 1)
                rows.append((polarity, size, run, pair))
    # Pairing at size: a Lilt title over Sans 10 text; a Lilt action beside Sans 10 ones.
    pairing = []
    for path in FONTS.values():
        block = []
        for size in (36, 28):
            jobs.append({'font': str(path), 'text': TITLE, 'size_px': size, 'polarity': 'dark', 'padding_px': 8}); block.append(len(jobs) - 1)
            jobs.append({'font': str(SANS['Regular']), 'text': BODY, 'size_px': 17, 'polarity': 'dark', 'padding_px': 8}); block.append(len(jobs) - 1)
        jobs.append({'font': str(path), 'text': ACTIONS[0], 'size_px': 17, 'polarity': 'dark', 'padding_px': 8}); block.append(len(jobs) - 1)
        for weight in ('Semibold', 'Bold'):
            jobs.append({'font': str(SANS[weight]), 'text': ACTIONS[1], 'size_px': 17, 'polarity': 'dark', 'padding_px': 8}); block.append(len(jobs) - 1)
        pairing.append(block)
    jobs = run_jobs(jobs)
    im = Image.new('RGB', (2200, 3900), '#eeeeee')
    text(im, 24, 38, 'Native shipping rasterizer / zero tracking', 24)
    text(im, 215, 86, 'V9 / PRESERVED', 18)
    text(im, 1205, 86, 'V10 / CANDIDATE', 18)
    y = 110
    for polarity, size, run, pair in rows:
        raw = [Image.open(jobs[i]['out']).convert('RGB') for i in pair]
        text(im, 24, y + 20, f'{size}px / {polarity}', 15)
        for x, tile in zip((215, 1205), raw):
            assert tile.width < 970, (run, size, tile.size)
            im.paste(tile, (x, y))
        y += max(t.height for t in raw) + 10
    y += 30
    text(im, 24, y + 20, 'Pairing: Lilt title / Sans 10 Regular 17px; Lilt action beside Sans 10 Semibold and Bold', 18)
    y += 44
    top = y
    for x, block in zip((215, 1205), pairing):
        y = top
        tiles = [Image.open(jobs[i]['out']).convert('RGB') for i in block]
        for tile in tiles[:4]:
            assert tile.width < 970, tile.size
            im.paste(tile, (x, y)); y += tile.height + (4 if tile is tiles[0] or tile is tiles[2] else 16)
        cx = x
        for tile in tiles[4:]:
            im.paste(tile, (cx, y)); cx += tile.width + 24
        y += tiles[4].height + 10
    credit(im, y + 25)
    y += 95
    assert y <= im.height, y
    im.crop((0, 0, im.width, y)).save(OUT / 'coherence-at-size-v10.png')
    im = Image.new('RGB', (3300, 2600), '#eeeeee')
    text(im, 35, 50, '17px / 5× nearest-neighbour enlargement of shipping-renderer pixels', 27)
    y = 105
    for _, _, run, pair in [row for row in rows if row[0] == 'dark' and row[1] == 17]:
        text(im, 35, y, run, 20)
        y += 22
        for label, index in zip(('V9', 'V10'), pair):
            raw = Image.open(jobs[index]['out'])
            tile = raw.resize((raw.width * 5, raw.height * 5), Image.Resampling.NEAREST)
            text(im, 35, y + 35, label, 21)
            assert tile.width + 115 <= im.width
            im.paste(tile, (115, y))
            y += tile.height + 12
        y += 18
    credit(im, y + 15)
    y += 80
    assert y <= im.height, y
    im.crop((0, 0, im.width, y)).save(OUT / 'reading-floor-v10.png')
    (OUT / 'coherence-at-size-v10.json').write_text(json.dumps({
        'harness_sha256': sha(binary), 'font_sha256': {label: sha(p) for label, p in FONTS.items()},
        'pairing_font_sha256': {weight: sha(SANS[weight]) for weight in ('Regular', 'Semibold', 'Bold')},
        'sizes_px': [17, 24, 32, 48], 'polarities': ['dark', 'light'], 'strings': STRINGS,
        'pairing': {'title_px': [36, 28], 'title': TITLE, 'body': BODY, 'actions_17px': list(ACTIONS)},
        'tracking': 0, 'native_jobs': len(jobs), 'enlargement': '5x nearest-neighbour of the native 17px pixels',
        'limits': 'A display-floor proof, not text-role approval or physical-device review.'}, indent=2, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUT, help='write the review artifacts here (default: the candidate folder)')
    target = parser.parse_args().out
    target.mkdir(parents=True, exist_ok=True)
    if target != OUT:
        # The validation record stays with the candidate; copy it for a reproduction check.
        (target / 'validation.json').write_bytes((OUT / 'validation.json').read_bytes())
    OUT = target
    measure()
    comparison()
    details()
    shipping()
    print('Wrote v9/v10 comparison, enlarged details, native renders with pairing, and the 17px enlargement.')
