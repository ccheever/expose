#!/usr/bin/env python3
"""Derive the Exposure Sans Original 04 UFO masters from Original 03.

A one-time, reproducible edit of the authoritative 03 sources; afterwards the
04 UFOs are the source of truth and this script is provenance. Three changes:

1. Heavy-master diagonals. Bold and Bold Italic kept Regular-weight (or
   lighter) diagonals in N/M/K/k/z/Z/2/7/1/A and relatives while stems grew
   86 -> 144, so every interpolated weight above Regular got relatively
   lighter diagonals. Straight edges move outward along their normals;
   joins are re-intersected, point structure is untouched.
2. Heavy-master acute, grave and double acute were byte-identical to
   Regular. They take the ~1.33 weight ratio the other marks already have.
3. Open-sided letters (A V W X Y T Z, E/F/L/P/K/C right sides, S/s, v w x y
   z) carried roughly half the relative sidebearing of the stem letters.
   They gain room; kerned pairs open by half as much (see KERN_KEEP).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import ufoLib2
from fontTools.designspaceLib import DesignSpaceDocument
from fontTools.pens.boundsPen import BoundsPen

sys.path.insert(0, str(Path(__file__).resolve().parent))
from edge_offsets import shift_edges, width_between  # noqa: E402

# @ref LLP 0092#original-04-heavy-master-and-spacing-corrections — why each correction exists

# Heavy-master diagonal targets for Exposure Sans Original 04.
# 
# Each stroke: (edge_a, [edges_b...], target_width, fraction_of_growth_on_a).
# Widths are perpendicular font units. Targets follow the Regular master's
# diagonal/stem proportions, damped toward SF 700 / Inter 700 practice for
# bold diagonals (0.80-0.92 of the 144-unit stem).
UPRIGHT = {
    'N': [((0, 6, 9), [(0, 21, 24)], 124, .5)],
    'uni0145': [((0, 6, 9), [(0, 21, 24)], 124, .5)],
    'uni0418': [((0, 6, 9), [(0, 21, 24)], 124, .5)],
    'Eng': [((0, 6, 9), [(0, 54, 57)], 124, .5)],
    'M': [((0, 6, 9), [(0, 30, 33)], 118, .5), ((0, 12, 15), [(0, 27, 30)], 118, .5)],
    'uni043C': [((0, 6, 9), [(0, 30, 33)], 118, .5), ((0, 12, 15), [(0, 27, 30)], 118, .5)],
    'K': [((0, 24, 27), [(0, 6, 9), (0, 18, 21)], 121, .5), ((0, 9, 12), [(0, 15, 18)], 132, .5)],
    'uni0136': [((0, 24, 27), [(0, 6, 9), (0, 18, 21)], 121, .5), ((0, 9, 12), [(0, 15, 18)], 132, .5)],
    'k': [((0, 24, 27), [(0, 6, 9), (0, 18, 21)], 115, .5), ((0, 9, 12), [(0, 15, 18)], 127, .5)],
    'uni0137': [((0, 24, 27), [(0, 6, 9), (0, 18, 21)], 115, .5), ((0, 9, 12), [(0, 15, 18)], 127, .5)],
    'kgreenlandic': [((0, 24, 27), [(0, 6, 9), (0, 18, 21)], 115, .5), ((0, 9, 12), [(0, 15, 18)], 127, .5)],
    'kappa': [((0, 24, 27), [(0, 6, 9), (0, 18, 21)], 115, .5), ((0, 9, 12), [(0, 15, 18)], 127, .5)],
    'z': [((0, 6, 9), [(0, 21, 24)], 115, .5)],
    'Z': [((0, 6, 9), [(0, 21, 24)], 121, .5)],
    'two': [((0, 21, 24), [(0, 36, 39)], 115, .5)],
    'two.tnum': [((0, 21, 24), [(0, 36, 39)], 115, .5)],
    'seven': [((0, 6, 9), [(0, 12, 15)], 127, .5)],
    'seven.tnum': [((0, 6, 9), [(0, 12, 15)], 127, .5)],
    'one': [((0, 3, 6), [(0, 18, 0)], 112, .5)],
    'one.tnum': [((0, 3, 6), [(0, 18, 0)], 112, .5)],
    'A': [((0, 21, 0), [(0, 3, 6), (1, 0, 3)], 127, .6), ((0, 15, 18), [(0, 9, 12), (1, 3, 6)], 127, .6)],
    'uni044F': [((0, 21, 24), [(0, 27, 30)], 120, .5)],
    'uni0438': [((0, 3, 6), [(0, 18, 21)], 121, .5)],
    'Sigma': [((0, 12, 15), [(0, 27, 30)], 125, .5), ((0, 9, 12), [(0, 30, 33)], 125, .5)],
}

# Symbols: arrowheads match the 98-unit bold shaft, < > match + and =,
# guillemets and superior figures keep the Regular master's proportions.
def _chevron(ci, target):
    return [((ci, 0, 3), [(ci, 6, 9)], target, .5), ((ci, 9, 12), [(ci, 15, 18)], target, .5)]

SYMBOLS = {
    'less': _chevron(0, 96), 'lessequal': _chevron(0, 96),
    'greater': [((0, 3, 6), [(0, 9, 12)], 96, .5), ((0, 12, 15), [(0, 18, 0)], 96, .5)],
    'greaterequal': [((0, 3, 6), [(0, 9, 12)], 96, .5), ((0, 12, 15), [(0, 18, 0)], 96, .5)],
    'guillemotleft': _chevron(0, 66) + _chevron(1, 66),
    'guilsinglleft': _chevron(0, 66),
    'guillemotright': [((0, 3, 6), [(0, 9, 12)], 66, .5), ((0, 12, 15), [(0, 18, 0)], 66, .5),
                       ((1, 3, 6), [(1, 9, 12)], 66, .5), ((1, 12, 15), [(1, 18, 0)], 66, .5)],
    'guilsinglright': [((0, 3, 6), [(0, 9, 12)], 66, .5), ((0, 12, 15), [(0, 18, 0)], 66, .5)],
    'uni00B9': [((0, 3, 6), [(0, 18, 0)], 72, .5)],
    'uni00B2': [((0, 21, 24), [(0, 36, 39)], 65, .5)],
    'onehalf': [((2, 3, 6), [(2, 18, 0)], 72, .5), ((0, 21, 24), [(0, 36, 39)], 65, .5)],
    'onequarter': [((2, 3, 6), [(2, 18, 0)], 72, .5)],
}
for _arrow in ('arrowleft', 'arrowright', 'arrowup', 'arrowdown'):
    SYMBOLS[_arrow] = [((0, 18, 21), [(0, 24, 0)], 98, .5), ((0, 0, 3), [(0, 6, 9)], 98, .5)]
SYMBOLS['arrowboth'] = [((0, 12, 15), [(0, 18, 21)], 98, .5), ((0, 33, 36), [(0, 39, 0)], 98, .5),
                        ((0, 0, 3), [(0, 6, 9)], 98, .5), ((0, 21, 24), [(0, 27, 30)], 98, .5)]

ITALIC = {k: v for k, v in UPRIGHT.items() if k not in ('uni0145', 'uni0136', 'uni0137', 'uni0438')}

# Bold accents were byte-identical to Regular: widen their strokes by the
# ~1.33 area ratio the other bold marks already have (dieresis 1.36,
# dot 1.37, tilde 1.33). Centrelines and heights stay put.
def _accents(acute, grave, double):
    return {
        'acute': [((0, 3, 6), [(0, 9, 0)], acute, .5)],
        'acutecomb': [((0, 3, 6), [(0, 9, 0)], acute, .5)],
        'grave': [((0, 0, 3), [(0, 6, 9)], grave, .5)],
        'gravecomb': [((0, 0, 3), [(0, 6, 9)], grave, .5)],
        'hungarumlaut': [((0, 3, 6), [(0, 9, 0)], double, .5), ((1, 3, 6), [(1, 9, 0)], double, .5)],
        'uni030B': [((0, 3, 6), [(0, 9, 0)], double, .5), ((1, 3, 6), [(1, 9, 0)], double, .5)],
    }

ACCENTS_UPRIGHT = _accents(92, 94, 80)
ACCENTS_ITALIC = _accents(84, 101, 74)


OLD_PREFIX, NEW_PREFIX = 'ExposureSansOriginal03', 'ExposureSansOriginal04'
OLD_FAMILY, NEW_FAMILY = 'Exposure Sans Original 03', 'Exposure Sans Original 04'

# Light masters: explicit deltas (left, right), font units. Italic uses the
# upright deltas; the italic spacing was built from the same positions.
LIGHT_DELTAS = {
    'A': (7, 7), 'V': (7, 7), 'W': (5, 5), 'X': (15, 15), 'Y': (9, 9), 'T': (20, 20),
    'Z': (23, 23), 'C': (0, 12), 'E': (0, 17), 'F': (0, 14), 'L': (0, 17), 'P': (0, 13),
    'K': (0, 11), 'J': (7, 8), 'S': (13, 0), 'v': (5, 5), 'w': (8, 8), 'x': (9, 12),
    'y': (5, 5), 'z': (19, 21), 's': (7, 5), 'k': (0, 5), 'f': (0, 6), 't': (0, 4),
}
# Heavy masters: target ink sidebearings (left, right) measured on the
# corrected Bold outlines; None keeps that side. Bold Italic takes Bold's deltas.
HEAVY_TARGETS = {
    'A': (23, 23), 'V': (23, 23), 'W': (25, 25), 'X': (26, 26), 'Y': (23, 23), 'T': (30, 30),
    'Z': (50, 50), 'C': (None, 40), 'E': (None, 55), 'F': (None, 40), 'L': (None, 42),
    'P': (None, 38), 'K': (66, 19), 'J': (30, 66), 'S': (41, 42), 'v': (14, 14), 'w': (16, 16),
    'x': (19, 19), 'z': (50, 50), 's': (35, 34), 'k': (61, 10), 'f': (None, 15), 't': (None, 25),
}
# Outline copies (not components) that must move with their prototype.
COPIES = {'kappa': 'k', 'kgreenlandic': 'k', 'uni0137': 'k', 'uni0136': 'K'}
KERN_KEEP = 0.5  # kerned pairs open by half of the added room; unkerned pairs by all of it


def bounds(font, name):
    pen = BoundsPen(font)
    font[name].draw(pen)
    return pen.bounds


def translate_glyph(g, dx):
    for c in g.contours:
        for p in c.points:
            p.x += dx
    for comp in g.components:
        t = comp.transformation
        comp.transformation = (t[0], t[1], t[2], t[3], t[4] + dx, t[5])
    for a in g.anchors:
        a.x += dx


def apply_strokes(font, spec, iterations=4):
    report = {}
    for name, strokes in spec.items():
        g = font[name]
        original = [[(p.x, p.y) for p in c.points] for c in g.contours]

        def measure():
            return [sum(width_between(g, a, b) for b in bs) / len(bs) for a, bs, t, fa in strokes]
        before = measure()
        targets = [t for a, bs, t, fa in strokes]
        grow = [t - w for t, w in zip(targets, before)]
        for _ in range(iterations):
            for c, pts in zip(g.contours, original):
                for p, (x, y) in zip(c.points, pts):
                    p.x, p.y = x, y
            moves = {}
            for (a, bs, t, fa), gr in zip(strokes, grow):
                moves[a] = moves.get(a, 0) + gr * fa
                for b in bs:
                    moves[b] = moves.get(b, 0) + gr * (1 - fa)
            shift_edges(g, moves, glyphset=font, round_result=False)
            grow = [gr + (t - w) for gr, t, w in zip(grow, targets, measure())]
        for c in g.contours:
            for p in c.points:
                p.x, p.y = round(p.x), round(p.y)
        report[name] = [(round(b, 1), round(a, 1)) for b, a in zip(before, measure())]
    return report


def respace(font, deltas):
    """deltas: {glyph: (dl, dr)}; propagates to copies and base-first composites."""
    cmap = {u: g.name for g in font for u in g.unicodes}
    named = {}
    for ch, d in deltas.items():
        named[cmap[ord(ch)]] = d
    for copy_name, proto in COPIES.items():
        proto_name = cmap[ord(proto)]
        if proto_name in named and font[copy_name].contours:
            named[copy_name] = named[proto_name]
    applied = dict(named)
    old_widths = {g.name: g.width for g in font}
    for name, (dl, dr) in named.items():
        g = font[name]
        translate_glyph(g, dl)
        g.width += dl + dr
    # Composites whose first component is a respaced glyph at x = 0 follow it.
    changed = True
    while changed:
        changed = False
        for g in font:
            if g.name in applied or not g.components:
                continue
            base = g.components[0]
            if base.baseGlyph not in applied or base.transformation[4] != 0:
                continue
            if old_widths[g.name] != old_widths[base.baseGlyph]:
                continue
            dl, dr = applied[base.baseGlyph]
            for comp in g.components[1:]:
                t = comp.transformation
                comp.transformation = (t[0], t[1], t[2], t[3], t[4] + dl, t[5])
            for c in g.contours:  # joined attachments kept as outlines
                for p in c.points:
                    p.x += dl
            for a in g.anchors:
                a.x += dl
            g.width += dl + dr
            applied[g.name] = (dl, dr)
            changed = True
    return applied


def compensate_kerning(font, applied):
    for (left, right), value in list(font.kerning.items()):
        added = applied.get(left, (0, 0))[1] + applied.get(right, (0, 0))[0]
        if added:
            font.kerning[(left, right)] = round(value - KERN_KEEP * added)


def heavy_deltas(bold):
    cmap = {u: g.name for g in bold for u in g.unicodes}
    out = {}
    for ch, (tl, tr) in HEAVY_TARGETS.items():
        n = cmap[ord(ch)]
        x0, y0, x1, y1 = bounds(bold, n)
        dl = 0 if tl is None else round(tl - x0)
        dr = 0 if tr is None else round(tr - (bold[n].width - x1))
        out[ch] = (dl, dr)
    return out


def rename(font, style):
    font.info.familyName = NEW_FAMILY
    if font.info.styleMapFamilyName:
        font.info.styleMapFamilyName = font.info.styleMapFamilyName.replace(OLD_FAMILY, NEW_FAMILY)
    if font.info.openTypeNameDescription:
        font.info.openTypeNameDescription = (
            'Original upright and italic UFO masters for Latin, Vietnamese, Greek and Cyrillic; '
            'Original 04 corrects heavy-master diagonals and marks and opens the open-sided letters. '
            'No third-party typeface outline is a build input.')
    for key in ('postscriptFontName', 'postscriptFullName', 'openTypeNamePreferredFamilyName'):
        v = getattr(font.info, key, None)
        if v:
            setattr(font.info, key, v.replace(OLD_PREFIX, NEW_PREFIX).replace(OLD_FAMILY, NEW_FAMILY))
    font.info.versionMajor, font.info.versionMinor = 0, 4
    font.lib['com.expose.sourceProvenance'] = (
        'Derived from the Original 03 UFO masters by scripts/fonts/exposure_original_v4/derive_from_03.py '
        '(heavy-master diagonal and accent weights, open-sided letter spacing). No third-party font input.')


TONE_MARKS = ('acutecomb', 'gravecomb', 'uni030B')


def _component_path(font, comp):
    import pathops
    from fontTools.pens.transformPen import TransformPen
    path = pathops.Path()
    font[comp.baseGlyph].draw(TransformPen(path.getPen(glyphSet=font), comp.transformation))
    return path


def _overlap(p, q):
    import pathops
    from fontTools.pens.areaPen import AreaPen
    pen = AreaPen()
    pathops.op(p, q, pathops.PathOp.INTERSECTION).draw(pen)
    return abs(pen.value)


def clear_tone_marks(font, margin=4):
    """Heavier tone marks must not start touching a neighbour they cleared in 03.

    Vietnamese circumflex + grave and Greek breathing/accent capitals stack
    marks tightly; the bolder grave now reaches its neighbour. Slide only the
    tone mark horizontally, away from that neighbour, until it clears by
    `margin` units.
    """
    moved = {}
    for g in font:
        if len(g.components) < 2:
            continue
        for ti, tone in enumerate(g.components):
            if tone.baseGlyph not in TONE_MARKS:
                continue
            others = [c for i, c in enumerate(g.components) if i != ti]
            hits = [o for o in others if _overlap(_component_path(font, tone), _component_path(font, o)) > 0]
            if not hits:
                continue
            ob, tb = _component_path(font, hits[0]).bounds, _component_path(font, tone).bounds
            direction = 1 if (tb[0] + tb[2]) >= (ob[0] + ob[2]) else -1
            step = 0
            while any(_overlap(_component_path(font, tone), _component_path(font, o)) > 0 for o in others):
                t = tone.transformation
                tone.transformation = (t[0], t[1], t[2], t[3], t[4] + direction, t[5])
                step += 1
                assert step < 80, (g.name, 'tone mark cannot clear')
            t = tone.transformation
            tone.transformation = (t[0], t[1], t[2], t[3], t[4] + direction * margin, t[5])
            moved[g.name] = direction * (step + margin)
    return moved

def derive(src: Path, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    fonts = {s: ufoLib2.Font.open(src / f'{OLD_PREFIX}-{s}.ufo') for s in ('Regular', 'Bold', 'Italic', 'BoldItalic')}
    report = {'strokes': {}, 'deltas': {}}
    report['strokes']['Bold'] = apply_strokes(fonts['Bold'], {**UPRIGHT, **SYMBOLS, **ACCENTS_UPRIGHT})
    report['strokes']['BoldItalic'] = apply_strokes(fonts['BoldItalic'], {**ITALIC, **SYMBOLS, **ACCENTS_ITALIC})
    report['tone_marks_cleared'] = {st: clear_tone_marks(fonts[st]) for st in ('Bold', 'BoldItalic')}
    hd = heavy_deltas(fonts['Bold'])
    report['deltas'] = {'light': LIGHT_DELTAS, 'heavy': hd}
    for style, deltas in (('Regular', LIGHT_DELTAS), ('Italic', LIGHT_DELTAS), ('Bold', hd), ('BoldItalic', hd)):
        applied = respace(fonts[style], deltas)
        compensate_kerning(fonts[style], applied)
        report.setdefault('respaced_glyphs', {})[style] = len(applied)
    for style, f in fonts.items():
        rename(f, style)
        f.save(out / f'{NEW_PREFIX}-{style}.ufo', overwrite=True)
    for ds_name in (f'{OLD_PREFIX}.designspace', f'{OLD_PREFIX}-Italic.designspace'):
        ds = DesignSpaceDocument.fromfile(src / ds_name)
        for s in ds.sources:
            s.filename = s.filename.replace(OLD_PREFIX, NEW_PREFIX)
            s.path = None
            if s.familyName:
                s.familyName = NEW_FAMILY
        for i in ds.instances:
            if i.familyName:
                i.familyName = NEW_FAMILY
            if i.filename:
                i.filename = i.filename.replace(OLD_PREFIX, NEW_PREFIX)
            if i.postScriptFontName:
                i.postScriptFontName = i.postScriptFontName.replace(OLD_PREFIX, NEW_PREFIX)
            i.path = None
        ds.write(out / ds_name.replace(OLD_PREFIX, NEW_PREFIX))
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    root = Path(__file__).resolve().parents[3]
    p.add_argument('--src', type=Path, default=root / 'fonts/exposure-sans/original-03/sources')
    p.add_argument('--out', type=Path, default=root / 'fonts/exposure-sans/original-04/sources')
    a = p.parse_args()
    report = derive(a.src, a.out)
    (a.out.parent / 'derivation-report.json').write_text(json.dumps(report, indent=1, default=str) + '\n')
    print(json.dumps({k: v for k, v in report.items() if k != 'strokes'}, indent=1, default=str))
