#!/usr/bin/env python3
"""One-time derivation of Original 06; the saved UFOs are authoritative.

Space i/l/I/j on the n/H stem standard, centre the heavy master's dot
punctuation, bars, quotes, figure 9 and dot accents, open the heavy
parentheses and slashes, repair Ldot, and give the heavy polytonic capitals
their full advance. No third-party outline input.
"""
# @ref LLP 0092#original-06-stem-spacing-and-heavy-master-centering — quiet rhythm fixes measured against n/H and Regular
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
from pathlib import Path

from fontTools.designspaceLib import DesignSpaceDocument
from fontTools.pens.boundsPen import BoundsPen
import ufoLib2

ROOT = Path(__file__).resolve().parents[3]
OLD_PREFIX, NEW_PREFIX = 'ExposureSansOriginal05', 'ExposureSansOriginal06'
OLD_FAMILY, NEW_FAMILY = 'Exposure Sans Original 05', 'Exposure Sans Original 06'
STYLES = ('Regular', 'Bold', 'Italic', 'BoldItalic')
HEAVY = {'Bold', 'BoldItalic'}
SHEAR = math.tan(math.radians(10))

# Stem letters measured 11 (Regular) and 8 (Bold) units looser per side than
# the n stem, l 14 looser on its stem side, I 11/7 looser than H. Each entry
# is (outline shift, advance change); composites, contour copies and the
# ij/IJ ligatures follow their base.
SPACING = {
    'light': {'i': (-11, -22), 'dotlessi': (-11, -22), 'I': (-11, -22),
              'l': (-14, -14), 'l.ss01': (-14, -14), 'j': (0, -11), 'uni0237': (0, -11)},
    'heavy': {'i': (-8, -16), 'dotlessi': (-8, -16), 'I': (-7, -14),
              'l': (-14, -14), 'l.ss01': (-14, -14), 'j': (0, -10), 'uni0237': (0, -10)},
}
COPIES = {'ij': ('i', 'j'), 'IJ': ('I', None), 'lcaron': ('l', None),
          'ldot': ('l', None), 'uni013C': ('l', None), 'lslash': ('l', None)}

# The heavy dots kept Regular's left sidebearing while growing 32 units
# wider, so period, comma, colon, quotes and exclamation sat 11–19 units
# right of centre; the 9 sat 6 right; the dot accents 8 right. Regular's
# exclamation was itself 7 left of centre.
CENTER_X = {
    'period': -11, 'comma': -11, 'colon': -11, 'semicolon': -11, 'periodcentered': -11,
    'ellipsis': -10, 'exclam': -15, 'exclamdown': 15, 'quotesingle': -19, 'quotedbl': -17,
    'period.tnum': -11, 'colon.tnum': -11, 'comma.tnum': -11, 'nine': -6, 'nine.tnum': -6,
    'uni0308': -8, 'uni0307': -8, 'uni0326': -7, 'tonoscomb': -6, 'dieresis': -8, 'dotaccent': -8,
}
CENTER_X_LIGHT = {'exclam': 7, 'exclamdown': -7}
MARKS_KEEP_ANCHORS = {'uni0308', 'uni0307', 'uni0326', 'tonoscomb'}
# Heavy bars and quotes grew from one edge only: the hyphen, dashes, minus,
# equal and not signs rose 14 units, the middle dot 12, the closing quotes
# rose 12 while the opening quotes dropped 12, the tilde dropped 16.
CENTER_Y = {
    'hyphen': -14, 'endash': -14, 'emdash': -14, 'uni00AD': -14, 'minus': -14, 'equal': -14,
    'logicalnot': -14, 'periodcentered': -12, 'quoteleft': 12, 'quotedblleft': 12,
    'quoteright': -12, 'quotedblright': -12, 'asciitilde': 16, 'underscore': -13,
}
TOP_DOT_Y = {'colon': -12, 'semicolon': -12, 'colon.tnum': -12}
# Heavy parentheses ended 9 units past their advance on the inner side
# (Regular 45) and the slashes 4 past on both sides (Regular 23).
OPEN = {'parenleft': (0, 39), 'parenright': (39, 39), 'slash': (22, 44), 'backslash': (22, 44)}


def bounds(font, name):
    pen = BoundsPen(font); font[name].draw(pen); return pen.bounds


def measure(font, name):
    b = bounds(font, name); g = font[name]
    return {'advance': g.width, 'bounds': [round(v) for v in b] if b else None,
            'lsb': round(b[0]) if b else None, 'rsb': round(g.width - b[2]) if b else None}


def shift(g, dx=0, dy=0, contours=True, components=False, anchors=True):
    if contours:
        for c in g.contours:
            for p in c:
                p.x += dx; p.y += dy
    if components:
        for comp in g.components:
            t = list(comp.transformation); t[4] += dx; t[5] += dy; comp.transformation = tuple(t)
    if anchors:
        for a in g.anchors:
            a.x += dx; a.y += dy


def respace(font, table):
    """Move the stem letters and carry the change through every dependent glyph."""
    moved = {}
    originals = {name: [[(p.x, p.y) for p in c] for c in font[name]] for name in table}

    def resembles(points, base):
        """The ij/IJ ligatures copy their stem within a unit or two."""
        xs, ys = [x for x, _ in points], [y for _, y in points]
        for original in originals[base]:
            ox, oy = [x for x, _ in original], [y for _, y in original]
            if len(original) == len(points) and abs(min(xs) - min(ox)) <= 3 and abs(max(xs) - max(ox)) <= 3 \
                    and abs(min(ys) - min(oy)) <= 3 and abs(max(ys) - max(oy)) <= 3:
                return True
        return False
    for name, (dx, dadv) in table.items():
        g = font[name]
        if not g.contours:
            continue  # the italic default l is a component of l.ss01
        shift(g, dx); g.width += dadv; moved[name] = (dx, dadv)
    for name, (base, extra) in COPIES.items():
        g = font[name]; dx, dadv = table[base]
        if name in ('ij', 'IJ'):
            matched = 0
            for c in g.contours:
                points = [(p.x, p.y) for p in c]
                if resembles(points, base):
                    for p in c: p.x += dx
                    matched += 1
                else:
                    for p in c: p.x += dadv
            assert matched, (name, 'no contour matched its base')
            for a in g.anchors: a.x += dx
            g.width += dadv + (table[extra][1] if extra else 0)
        else:
            # Upright copies carry the body as contours; the italic ľ and ļ
            # compose the moved l with a separately placed accent glyph.
            shift(g, dx)
            for comp in g.components:
                if comp.baseGlyph not in table:
                    t = list(comp.transformation); t[4] += dx; comp.transformation = tuple(t)
            g.width += dadv
        moved[name] = (dx, dadv)
    changed = True
    while changed:
        changed = False
        for g in font:
            if g.name in moved or not g.components:
                continue
            hits = [c.baseGlyph for c in g.components if c.baseGlyph in moved]
            if not hits:
                continue
            assert len(set(hits)) == 1 and hits[0] == g.components[0].baseGlyph, (g.name, hits)
            dx, dadv = moved[hits[0]]
            for comp in g.components[1:]:
                t = list(comp.transformation); t[4] += dx; comp.transformation = tuple(t)
            shift(g, dx, contours=True, components=False, anchors=True)
            g.width += dadv; moved[g.name] = (dx, dadv); changed = True
    return moved


def compensate_kerning(font, name, dx):
    """Keep tuned pair gaps when a glyph is re-centred inside its advance."""
    adjusted = 0
    for (left, right), value in list(font.kerning.items()):
        if right == name and left != name:
            font.kerning[(left, right)] = value - dx; adjusted += 1
        elif left == name and right != name:
            font.kerning[(left, right)] = value + dx; adjusted += 1
    return adjusted


def recentre(font, heavy, italic):
    report = {'x': {}, 'y': {}, 'top_dot': {}, 'kerning_pairs_adjusted': 0}
    table = CENTER_X if heavy else CENTER_X_LIGHT
    for name, dx in table.items():
        g = font[name]; before = measure(font, name)
        shift(g, dx, anchors=name not in MARKS_KEEP_ANCHORS)
        report['kerning_pairs_adjusted'] += compensate_kerning(font, name, dx)
        report['x'][name] = {'dx': dx, 'before': before, 'after': measure(font, name)}
    if heavy:
        for name, dy in CENTER_Y.items():
            g = font[name]; before = measure(font, name)
            dx = round(dy * SHEAR) if italic else 0
            shift(g, dx, dy)
            report['y'][name] = {'dy': dy, 'dx': dx, 'before': before, 'after': measure(font, name)}
        for name, dy in TOP_DOT_Y.items():
            g = font[name]; before = measure(font, name); dx = round(dy * SHEAR) if italic else 0
            upper = [c for c in g.contours if min(p.y for p in c) > 300]
            assert len(upper) == 1, (name, len(upper))
            for p in upper[0]:
                p.x += dx; p.y += dy
            report['top_dot'][name] = {'dy': dy, 'dx': dx, 'before': before, 'after': measure(font, name)}
        for name, (dx, dadv) in OPEN.items():
            g = font[name]; before = measure(font, name)
            shift(g, dx); g.width += dadv
            report['x'][name] = {'dx': dx, 'dadv': dadv, 'before': before, 'after': measure(font, name)}
    return report


def repair_Ldot(font):
    """Ldot carried L at the wrong position (heavy) and a too-narrow advance."""
    g = font['Ldot']; L = font['L']; before = measure(font, 'Ldot')
    assert len(L.contours) == 1 and len(g.contours) == 2
    body, dot = g.contours
    # Keep the dot where it sat relative to the stem; put the L back on its
    # own outline and give the pair L's advance.
    offset = min(p.x for p in L.contours[0]) - min(p.x for p in body)
    dot_contour = copy.deepcopy(dot)
    for p in dot_contour:
        p.x += offset
    g.clearContours()
    g.appendContour(copy.deepcopy(L.contours[0]))
    g.appendContour(dot_contour)
    g.width = L.width
    g.anchors = copy.deepcopy(L.anchors)
    return {'body_shift': offset, 'before': before, 'after': measure(font, 'Ldot'), 'L_advance': L.width}


def polytonic_widths(light, heavy, extra=()):
    """Heavy capitals with a breathing or tonos kept Regular-sized advances.

    Regular sets each of these composites a fixed number of units short of
    its base offset plus base advance; repeat that shortfall with the heavy
    base advance instead of overlapping the next letter by 27–37 units. The
    italic pair repeats the upright list, since the slanted Y already
    overhangs and hides the shortfall from the measurement.
    """
    flagged = list(extra)
    for g in light:
        if g.contours or not g.components or g.width == 0 or g.name in flagged:
            continue
        rl = measure(light, g.name); rh = measure(heavy, g.name)
        if rl['rsb'] is None or rh['rsb'] is None:
            continue
        if rh['rsb'] < rl['rsb'] - 15 and rl['rsb'] >= 0:
            flagged.append(g.name)
    fixed = {}
    pending = list(flagged)
    while pending:
        progressed = False
        for name in list(pending):
            base = heavy[name].components[0].baseGlyph
            if base in pending:
                continue
            ox_light = light[name].components[0].transformation[4]
            ox_heavy = heavy[name].components[0].transformation[4]
            shortfall = light[name].width - (ox_light + light[base].width)
            expected = ox_heavy + heavy[base].width + shortfall
            before = measure(heavy, name)
            heavy[name].width = expected
            fixed[name] = {'base': base, 'before': before, 'after': measure(heavy, name), 'regular_shortfall': shortfall}
            pending.remove(name); progressed = True
        assert progressed, pending
    return fixed


def rename(font):
    for field in ('familyName', 'styleMapFamilyName', 'postscriptFontName', 'postscriptFullName',
                  'openTypeNamePreferredFamilyName', 'openTypeNameCompatibleFullName', 'openTypeNameUniqueID'):
        value = getattr(font.info, field, None)
        if isinstance(value, str):
            setattr(font.info, field, value.replace(OLD_FAMILY, NEW_FAMILY).replace(OLD_PREFIX, NEW_PREFIX).replace('0.005', '0.006'))
    font.info.versionMinor = 6
    font.info.openTypeNameDescription = (
        'Original upright and italic UFO masters for Latin, Vietnamese, Greek and Cyrillic; '
        'Original 06 spaces i/l/I on the n/H stem standard, centres the heavy master\'s punctuation, bars, '
        'quotes and dot accents, opens heavy parentheses and slashes, repairs Ldot and sizes heavy polytonic capitals. '
        'No third-party typeface outline is a build input.')
    font.lib['com.expose.sourceProvenance'] = (
        'Derived from the Original 05 UFO masters by scripts/fonts/exposure_original_v6/derive_from_05.py '
        '(stem-letter spacing, heavy-master centering, parentheses and slash room, Ldot repair, '
        'heavy polytonic capital advances). No third-party font input.')


def derive(src, out):
    before_hashes = {str(p.relative_to(src)): hashlib.sha256(p.read_bytes()).hexdigest()
                     for p in sorted(src.rglob('*')) if p.is_file()}
    fonts = {s: ufoLib2.Font.open(src / f'{OLD_PREFIX}-{s}.ufo') for s in STYLES}
    baseline = {s: copy.deepcopy(f) for s, f in fonts.items()}
    report = {'baseline_source_sha256': before_hashes, 'styles': {}}
    for style, font in fonts.items():
        heavy, italic = style in HEAVY, style.endswith('Italic')
        entry = {'spacing_reference': {n: measure(font, n) for n in ('n', 'H', 'i', 'dotlessi', 'I', 'l', 'l.ss01', 'j', 'ij', 'IJ')}}
        moved = respace(font, SPACING['heavy' if heavy else 'light'])
        entry['spacing_after'] = {n: measure(font, n) for n in entry['spacing_reference']}
        entry['spacing_dependents'] = {n: list(v) for n, v in sorted(moved.items())}
        entry['centering'] = recentre(font, heavy, italic)
        entry['Ldot'] = repair_Ldot(font)
        report['styles'][style] = entry
    upright = polytonic_widths(fonts['Regular'], fonts['Bold'])
    report['styles']['Bold']['polytonic_capital_advances'] = upright
    report['styles']['BoldItalic']['polytonic_capital_advances'] = polytonic_widths(
        fonts['Italic'], fonts['BoldItalic'], extra=[n for n, v in upright.items() if v['before']['advance'] != v['after']['advance']])
    for style, font in fonts.items():
        geometry = lambda g: ([[(p.x, p.y, p.type) for p in c] for c in g],
                              [(c.baseGlyph, tuple(c.transformation)) for c in g.components],
                              [(a.name, a.x, a.y) for a in g.anchors], g.width)
        old = baseline[style]
        report['styles'][style]['changed_glyphs'] = sorted(n for n in font.keys() if geometry(font[n]) != geometry(old[n]))
        report['styles'][style]['kerning_values_changed'] = sum(1 for k, v in font.kerning.items() if old.kerning.get(k) != v)
        rename(font); font.save(out / f'{NEW_PREFIX}-{style}.ufo', overwrite=True)
    for suffix in ('', '-Italic'):
        ds = DesignSpaceDocument.fromfile(src / f'{OLD_PREFIX}{suffix}.designspace')
        for node in [*ds.sources, *ds.instances]:
            node.path = None
            if node.filename: node.filename = node.filename.replace(OLD_PREFIX, NEW_PREFIX)
            if node.familyName: node.familyName = NEW_FAMILY
            if getattr(node, 'postScriptFontName', None): node.postScriptFontName = node.postScriptFontName.replace(OLD_PREFIX, NEW_PREFIX)
        ds.write(out / f'{NEW_PREFIX}{suffix}.designspace')
    assert before_hashes == {str(p.relative_to(src)): hashlib.sha256(p.read_bytes()).hexdigest()
                             for p in sorted(src.rglob('*')) if p.is_file()}
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--src', type=Path, default=ROOT / 'fonts/exposure-sans/original-05/sources')
    p.add_argument('--out', type=Path, default=ROOT / 'fonts/exposure-sans/original-06/sources')
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    report = derive(a.src, a.out)
    (a.out.parent / 'derivation-report.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    for style, entry in report['styles'].items():
        print(style, len(entry['changed_glyphs']), 'glyph records changed;', entry['kerning_values_changed'], 'kerning values compensated')
    print('Derived 06 from preserved 05: stem spacing, heavy-master centering, parentheses/slash room, Ldot, polytonic advances.')
