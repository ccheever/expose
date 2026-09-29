#!/usr/bin/env python3
"""One-time derivation of Original 09; the saved UFOs are authoritative.

The 2026-09-29 review measured Original 08 as a whole family, beside Exciting
Lilt and against its brief. Its Latin letters held up; the heavy masters and
the interface details outside basic Latin did not. 09 corrects:

1. Greek Λ and Δ. Their diagonals thickened toward the apex while A's hold
   or taper, so the heavy Δ filled in above half its height. They now take
   A's leg geometry in every master.
2. Heavy-master weight. Bold ζ ξ ς, the remaining diagonals (V W X Y v w x y
   and Cyrillic У Ж ж), the horns of ơ ư Ơ Ư, and the hook above, ogonek,
   cedilla, comma below and breathing marks kept close to Regular weight while
   the stems grew 86 -> 144. Straight strokes move outward along their normals
   (Original 04's method); curves grow along their normals by the family's
   stem and horizontal weights. (Measured by stroke width, the circumflex,
   caron, breve and ring already progress like the acute and are unchanged.)
3. Spacing and kerning. j's stem sits on i's stem sidebearing; ї ї and γ γ no
   longer collide; Cyrillic м's Regular diagonals match М's; V W X Y kern
   before round capitals as the round capitals already kern before them;
   D Ð Đ join O's right-side class; x joins the round/diagonal pairs.
4. Interface forms and coverage. A raised colon between figures (calt), a case
   feature, and characters the family's languages need (‐ ‑ ‒ ― ʼ ʻ ′ ″ № ∆ Ω
   ₽ ₴ ₺).

Every other glyph, kerning pair and feature stays 08's. No third-party
outline is an input.
"""
# @ref LLP 0092#original-09-heavy-greek-diagonals-and-interface-forms — what 09 corrects, and why
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import sys

from fontTools.designspaceLib import DesignSpaceDocument
from fontTools.pens.boundsPen import BoundsPen
import ufoLib2

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parents[3]
OLD_PREFIX, NEW_PREFIX = 'ExposureSansOriginal08', 'ExposureSansOriginal09'
OLD_FAMILY, NEW_FAMILY = 'Exposure Sans Original 08', 'Exposure Sans Original 09'
STYLES = ('Regular', 'Bold', 'Italic', 'BoldItalic')
HEAVY = ('Bold', 'BoldItalic')
SLANT = math.tan(math.radians(10))


def slant(style):
    return SLANT if style.endswith('Italic') else 0.0


def bounds(font, name):
    pen = BoundsPen(font); font[name].draw(pen); return pen.bounds


def measure(font, name):
    b = bounds(font, name); g = font[name]
    return {'advance': g.width, 'bounds': [round(v) for v in b] if b else None}


# --- 1. Λ and Δ take A's leg geometry -------------------------------------

def _set_straight(points, i, j, handles, a, b):
    """Put on-curve points i, j at a, b and their handles at 1/3 and 2/3."""
    points[i].x, points[i].y = a
    points[j].x, points[j].y = b
    for k, h in enumerate(handles, 1):
        t = k / (len(handles) + 1)
        points[h].x, points[h].y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t


def lambda_delta(font, style):
    """Rebuild the inner edges of Λ and Δ from A's legs, in unslanted space.

    A's inner leg edge (below the bar and in the counter) is one line; its
    foot width and its slope relative to the outer edge define the stroke.
    Λ and Δ keep their outer contour and give each diagonal that stroke; the
    crotch (Λ) and the counter apex (Δ) are where the two inner edges meet.
    """
    t = slant(style)
    up = lambda p: (p.x - p.y * t, p.y)
    down = lambda x, y: (x + y * t, y)
    a0, a1 = font['A'].contours
    apex = up(a1.points[3])
    legs = []
    # (outer foot, outer top, inner foot): the left leg, then the right leg mirrored
    for of, ot, inf, sign in ((0, 21, 3, 1), (15, 18, 12, -1)):
        o0, o1, i0 = up(a0.points[of]), up(a0.points[ot]), up(a0.points[inf])
        s_out = (o1[0] - o0[0]) / (o1[1] - o0[1])
        s_in = (apex[0] - i0[0]) / (apex[1] - i0[1])
        legs.append((sign * (i0[0] - o0[0]), sign * (s_in - s_out)))
    # Italic A's legs differ slightly; Λ and Δ are symmetric in unslanted
    # space, so they take the mean of the two.
    foot = sum(f for f, _ in legs) / 2
    s_in, s_out = sum(d for _, d in legs) / 2, 0.0
    heavy = style in HEAVY
    report = {'A_foot_width': round(foot, 1), 'A_inner_minus_outer_slope': round(s_in - s_out, 4)}
    for name in ('Lambda', 'uni0394'):
        g = font[name]; c = g.contours[0].points
        left_foot, left_top = up(c[0]), up(c[18] if name == 'Lambda' else c[9])
        right_foot = up(c[12] if name == 'Lambda' else c[3])
        centre = (left_foot[0] + right_foot[0]) / 2
        slope = (left_top[0] - left_foot[0]) / (left_top[1] - left_foot[1]) + (s_in - s_out)
        x0 = left_foot[0] + foot
        apex_y = (centre - x0) / slope
        mirror = lambda x: 2 * centre - x
        before = measure(font, name)
        if name == 'Lambda':
            _set_straight(c, 0, 3, (1, 2), down(left_foot[0], 0), down(x0, 0))
            _set_straight(c, 3, 6, (4, 5), down(x0, 0), down(centre, apex_y))
            _set_straight(c, 6, 9, (7, 8), down(centre, apex_y), down(mirror(x0), 0))
            _set_straight(c, 9, 12, (10, 11), down(mirror(x0), 0), down(right_foot[0], 0))
        else:
            bar = 104 if heavy else 73
            xb = x0 + slope * bar
            k = g.contours[1].points
            _set_straight(k, 0, 3, (1, 2), down(xb, bar), down(centre, apex_y))
            _set_straight(k, 3, 6, (4, 5), down(centre, apex_y), down(mirror(xb), bar))
            _set_straight(k, 6, 0, (7, 8), down(mirror(xb), bar), down(xb, bar))
        for contour in g.contours:
            for p in contour.points:
                p.x, p.y = round(p.x), round(p.y)
        report[name] = {'before': before, 'after': measure(font, name), 'apex_or_crotch_y': round(apex_y)}
    return report


# --- 2. heavy-master weight ----------------------------------------------------

from edge_offsets import shift_edges, width_between  # noqa: E402
from stroke_growth import grow  # noqa: E402

# Bold diagonal strokes: (edge_a, edge_b, target perpendicular width). Each
# stroke grows equally on both sides. 08 measured the Bold diagonals of these
# letters at 0.64-0.85 of the 144-unit stem while Original 04's N K Z A sit at
# 0.86-0.92 and SF/Helvetica Neue Bold at 0.91-0.98 (W's inner strokes 0.75-0.81).
# Targets keep each letter's own thick/thin pattern.
DIAGONALS = {
    'V': [((0, 0, 3), (0, 15, 18), 130), ((0, 6, 9), (0, 12, 15), 121)],
    'W': [((0, 0, 3), (0, 33, 36), 126), ((0, 6, 9), (0, 30, 33), 106),
          ((0, 9, 12), (0, 24, 27), 112), ((0, 15, 18), (0, 21, 24), 123)],
    'X': [((0, 0, 3), (0, 30, 33), 126), ((0, 3, 6), (0, 9, 12), 116),
          ((0, 12, 15), (0, 18, 21), 128), ((0, 21, 24), (0, 27, 30), 117)],
    'Y': [((0, 0, 3), (0, 21, 24), 130), ((0, 12, 15), (0, 18, 21), 121)],
    'v': [((0, 0, 3), (0, 15, 18), 125), ((0, 6, 9), (0, 12, 15), 115)],
    'w': [((0, 0, 3), (0, 33, 36), 119), ((0, 6, 9), (0, 30, 33), 97),
          ((0, 9, 12), (0, 24, 27), 101), ((0, 15, 18), (0, 21, 24), 116)],
    'x': [((0, 0, 3), (0, 30, 33), 122), ((0, 3, 6), (0, 9, 12), 117),
          ((0, 12, 15), (0, 18, 21), 128), ((0, 21, 24), (0, 27, 30), 116)],
    'y': [((0, 0, 3), (0, 51, 54), 125), ((0, 42, 45), (0, 48, 51), 118)],
    'uni0423': [((0, 0, 3), (0, 72, 75), 125), ((0, 63, 66), (0, 69, 72), 118)],
    'uni0416': [((0, 6, 9), (0, 15, 18), 115), ((0, 18, 21), (0, 27, 30), 115),
                ((0, 39, 42), (0, 48, 51), 115), ((0, 51, 54), (0, 60, 63), 115)],
    'uni0436': [((0, 6, 9), (0, 15, 18), 110), ((0, 18, 21), (0, 27, 30), 110),
                ((0, 39, 42), (0, 48, 51), 110), ((0, 51, 54), (0, 60, 63), 110)],
}


def apply_strokes(font, spec, iterations=4):
    """Original 04's iterative stroke widening, on (edge_a, edge_b, target) strokes."""
    report = {}
    for name, strokes in spec.items():
        g = font[name]
        original = [[(p.x, p.y) for p in c.points] for c in g.contours]
        measure = lambda: [width_between(g, a, b) for a, b, t in strokes]
        before = measure()
        grow_by = [t - w for (a, b, t), w in zip(strokes, before)]
        for _ in range(iterations):
            for c, pts in zip(g.contours, original):
                for p, (x, y) in zip(c.points, pts):
                    p.x, p.y = x, y
            moves = {}
            for (a, b, t), gr in zip(strokes, grow_by):
                moves[a] = moves.get(a, 0) + gr / 2
                moves[b] = moves.get(b, 0) + gr / 2
            shift_edges(g, moves, glyphset=font, round_result=False)
            grow_by = [gr + (t - w) for gr, (a, b, t), w in zip(grow_by, strokes, measure())]
        for c in g.contours:
            for p in c.points:
                p.x, p.y = round(p.x), round(p.y)
        report[name] = [(round(b, 1), round(a, 1)) for b, a in zip(before, measure())]
    return report


def translate(g, dx):
    for c in g.contours:
        for p in c.points:
            p.x += dx
    for comp in g.components:
        t = comp.transformation
        comp.transformation = (t[0], t[1], t[2], t[3], t[4] + dx, t[5])
    for a in g.anchors:
        a.x += dx


def keep_ink_sidebearings(font, old, names):
    """Restore 08's ink sidebearings after a stroke grew outward; composites follow.

    Kerned gaps therefore stay 08's. A composite whose first component is the
    base at x = 0 and which had the base's advance shifts its other
    components by the same amount and takes the new advance.
    """
    applied = {}
    for name in names:
        g = font[name]
        ob, nb = bounds(old, name), bounds(font, name)
        dl = round(ob[0] - nb[0]); translate(g, dl)
        nb = bounds(font, name)
        g.width = round(nb[2] + (old[name].width - ob[2]))
        applied[name] = (dl, g.width - old[name].width)
    follow_composites(font, old, applied)
    return applied


def follow_composites(font, old, applied):
    """Composites built on a respaced glyph keep their spacing around it.

    The base keeps its place in the composite; the composite's advance takes
    the base's advance change; marks placed on the base (at or right of it)
    move with the base's ink, marks set before it (Greek tonos and breathings
    on capitals) stay.
    """
    changed = True
    while changed:
        changed = False
        for g in font:
            if g.name in applied or not g.components:
                continue
            bases = [(i, c) for i, c in enumerate(g.components) if c.baseGlyph in applied]
            if not bases:
                continue
            i, base = bases[0]
            ox = base.transformation[4]
            dl, dw = applied[base.baseGlyph]
            for k, comp in enumerate(g.components):
                t = comp.transformation
                if k != i and t[4] >= ox:
                    comp.transformation = (t[0], t[1], t[2], t[3], t[4] + dl, t[5])
            for c in g.contours:
                for p in c.points:
                    p.x += dl
            for a in g.anchors:
                if a.x >= ox:
                    a.x += dl
            g.width += dw
            applied[g.name] = (dl, dw)
            changed = True
    return applied


# Bold ζ ξ ς are regrown from the light master's drawing. Vertical strokes gain
# 29 units a side and horizontal strokes 15.5 (86 -> 144 and 73 -> 104, the
# family's stem and horizontal weights). The x-height, baseline overshoot and
# descender lines stay put; strokes that meet them take their growth inward.
GROW_V, GROW_H = 29, 15.5
GREEK_CURVES = {
    'zeta': dict(locks={(0, 0): 'y', (0, 54): 'y', (0, 15): 'y', (0, 18): 'y', (0, 30): 'y'},
                 extra={(0, 3): (0, -15.5), (0, 6): (0, -15.5), (0, 39): (0, 11), (0, 42): (0, 11)}),
    'xi': dict(locks={(0, 3): 'y', (0, 6): 'y', (0, 24): 'y', (0, 27): 'y', (0, 39): 'y'},
               extra={(0, 48): (0, 15.5), (0, 51): (0, 15.5)}),
    'sigma1': dict(locks={(0, 3): 'y', (0, 6): 'y', (0, 15): 'y', (0, 18): 'y', (0, 30): 'y'},
                   extra={(0, 51): (0, -12), (0, 54): (0, -12), (0, 39): (0, 8), (0, 42): (0, 8)}),
}


def regrow(font, light, old, name, gx, gy, locks=None, extra=None, lock_extreme=None):
    """Replace the heavy outline with the light one grown along its normals."""
    g = copy.deepcopy(light[name])
    if lock_extreme:
        ys = [p.y for c in g.contours for p in c.points if p.type]
        edge = min(ys) if lock_extreme == 'bottom' else max(ys)
        locks = dict(locks or {})
        for ci, c in enumerate(g.contours):
            for i, p in enumerate(c.points):
                if p.type and abs(p.y - edge) < 1:
                    locks[(ci, i)] = 'y'
    grow(g, gx, gy, locks=locks, extra=extra)
    target = font[name]
    target.clearContours()
    for c in g.contours:
        target.appendContour(copy.deepcopy(c))
    return target


def heavy_greek(font, light, style):
    old = copy.deepcopy(font)
    report = {}
    for name, spec in GREEK_CURVES.items():
        before = measure(font, name)
        regrow(font, light, old, name, GROW_V, GROW_H, spec['locks'], spec['extra'])
        # 08's ink sidebearings; anchors on the new advance's centre line
        ob, nb = bounds(old, name), bounds(font, name)
        g = font[name]; translate(g, round(ob[0] - nb[0])); nb = bounds(font, name)
        g.width = round(nb[2] + (old[name].width - ob[2]))
        shift = (g.width - old[name].width) / 2
        for a, oa in zip(g.anchors, old[name].anchors):
            a.x = round(oa.x + shift)
        report[name] = {'before': before, 'after': measure(font, name)}
    return report


# Heavy marks that kept Regular weight: 08's Bold/Regular stroke ratio (twice
# the area over the perimeter) was 1.10 for the breathings and 1.11-1.18 for
# ogonek, cedilla, comma below and hook above, against 1.20 for 08's own acute
# and 1.23-1.36 for SF's marks (the horn, 0.98, is HORNS below). Each grows
# along its normals; the side that meets the letter keeps its clearance.
HEAVY_MARKS = {
    # The hook's inner curl is a run of very short segments that fold if
    # offset; the hook thickens along its outer arc only.
    'hookabovecomb': dict(g=12, extreme='bottom', only={39: 1.0, 42: 1.0, 45: 1.0, 0: 1.0, 36: 0.5}),
    # The breathings' inner turn is a run of near-coincident points (6-24);
    # their outer curve carries the growth.
    'uni0313': dict(g=8, extreme='bottom', hold=range(6, 25)),      # psili
    'uni0314': dict(g=8, extreme='bottom', hold=range(9, 22)),      # dasia (its turn is 9-21)
    'uni0328': dict(g=7, extreme='top'),         # ogonek
    # 08's heavy cedilla carries a run of near-coincident points (9-21) where
    # the bowl meets the tail; they stay put so the outline cannot fold.
    'uni0327': dict(g=4.5, extreme='top', hold=range(9, 22)),       # cedilla
    'uni0326': dict(g=5, extreme='top'),         # comma below
}


def heavy_marks(font, style):
    report = {}
    for name, spec in HEAVY_MARKS.items():
        if name not in font or not font[name].contours:
            continue
        before = measure(font, name)
        g = font[name]
        locks, weights = {}, {}
        if spec['extreme']:
            ys = [p.y for c in g.contours for p in c.points if p.type]
            edge = min(ys) if spec['extreme'] == 'bottom' else max(ys)
            locks = {(ci, i): 'y' for ci, c in enumerate(g.contours)
                     for i, p in enumerate(c.points) if p.type and abs(p.y - edge) < 1}
        if 'only' in spec:
            weights = {(ci, i): spec['only'].get(i, 0.0) if ci == 0 else 0.0
                       for ci, c in enumerate(g.contours) for i, p in enumerate(c.points) if p.type}
        if 'hold' in spec and spec['extreme'] != 'top':
            weights = {(ci, i): 0.0 if (ci == 0 and i in spec['hold']) else 1.0
                       for ci, c in enumerate(g.contours) for i, p in enumerate(c.points) if p.type}
        if spec['extreme'] == 'top':
            # Cedilla, ogonek and comma below join their letter at the top. The
            # neck keeps its exact outline, so each joined letter unions to the
            # same corner structure in both masters; growth fades in below it.
            weights = {(ci, i): min(1.0, max(0.0, (-p.y - 40) / 50))
                       for ci, c in enumerate(g.contours) for i, p in enumerate(c.points) if p.type}
            for i in spec.get('hold', ()):
                if (0, i) in weights:
                    weights[(0, i)] = 0.0
        grow(g, spec['g'], spec['g'], locks=locks, weights=weights)
        report[name] = {'before': before, 'after': measure(font, name)}
    return report


# Horns merged into ơ ư Ơ Ư, and the combining horn, kept Regular's body in
# Bold (54 units wide in both). The horn points grow; the stem or bowl
# junctions stay.
HORNS = {
    'ohorn': (0, (3, 6, 9, 12, 15)),
    'uhorn': (0, (33, 36, 39, 42, 45)),
    'Ohorn': (0, (3, 6, 9, 12, 15)),
    'Uhorn': (0, (24, 27, 30, 33, 36)),
    'uni031B': (0, (3, 6, 9, 12)),
}
HORN_GROWTH = 9


def heavy_horns(font):
    report = {}
    for name, (ci, moving) in HORNS.items():
        g = font[name]
        before = measure(font, name)
        weights = {(k, i): 0.0 for k, c in enumerate(g.contours) for i, p in enumerate(c.points) if p.type}
        for i in moving:
            weights[(ci, i)] = 1.0
        grow(g, HORN_GROWTH, HORN_GROWTH, weights=weights)
        report[name] = {'before': before, 'after': measure(font, name)}
    return report


def spacing_marks(font):
    """The spacing cedilla and ogonek are their combining marks, 175 units in.

    08's spacing cedilla repeated the combining outline with six extra
    near-coincident points, which fold when the heavy stroke grows. Both
    spacing marks now copy their combining mark exactly, in every master.
    """
    for spacing_name, mark in (('cedilla', 'uni0327'), ('ogonek', 'uni0328')):
        g = font[spacing_name]; g.clearContours()
        for c in font[mark].contours:
            nc = copy.deepcopy(c)
            for p in nc.points:
                p.x += 175
            g.appendContour(nc)
    return True


# --- 3. spacing ----------------------------------------------------------------

def respace(font, old, deltas):
    """deltas: {glyph: (dl, dr)} ink moves; base-first composites of the same advance follow."""
    applied = {}
    for name, (dl, dr) in deltas.items():
        g = font[name]; translate(g, dl); g.width += dl + dr
        applied[name] = (dl, dl + dr)
    return follow_composites(font, old, applied)


def stem_left(font, name, y):
    """Leftmost ink at height y (a stem letter's stem at mid-x-height)."""
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    rec = DecomposingRecordingPen(font); font[name].draw(rec)
    xs = []; cur = start = None
    y += 1e-3  # never exactly on a sampled vertex

    def cross(a, b):
        if (a[1] - y) * (b[1] - y) < 0:
            xs.append(a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1]))
    for op, pts in rec.value:
        if op == 'moveTo':
            cur = start = pts[0]
        elif op == 'lineTo':
            cross(cur, pts[0]); cur = pts[0]
        elif op == 'curveTo':
            a, (p1, p2, p3) = cur, pts
            for k in range(1, 65):
                t = k / 64; u = 1 - t
                q = (u ** 3 * a[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                     u ** 3 * a[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1])
                cross(cur, q); cur = q
        elif op == 'closePath':
            cross(cur, start); cur = start
    return min(xs)


def spacing(font, old, style):
    """j on i's stem sidebearing; γ on v's sidebearings (upright masters)."""
    y = 267.5
    shift_j = round(stem_left(font, 'dotlessi', y) - stem_left(font, 'j', y))
    deltas = {'j': (shift_j, 0), 'uni0237': (shift_j, 0)}
    report = {'j_stem_shift': shift_j}
    # ĳ: move only its j contours (the two contours right of the i)
    ij = font['ij']
    xmid = old['dotlessi'].width
    for c in ij.contours:
        if min(p.x for p in c.points) >= xmid - 60 and max(p.x for p in c.points) > xmid:
            for p in c.points:
                p.x += shift_j
    ij.width += shift_j
    report['ij_width'] = ij.width
    gb, vb = bounds(font, 'gamma'), bounds(font, 'v')
    v_lsb, v_rsb = vb[0], font['v'].width - vb[2]
    deltas['gamma'] = (round(v_lsb - gb[0]), round(v_rsb - (font['gamma'].width - gb[2])))
    report['gamma_deltas'] = deltas['gamma']
    report['applied'] = respace(font, old, deltas)
    return report


# Cyrillic м drew its diagonals at 99 units in Regular (М: 81); Bold's м
# carried M's 118 on a lowercase height, filling the V. 09: 84 and 112.
EM_DIAGONALS = {'Regular': 84, 'Bold': 112, 'BoldItalic': 112}


def cyrillic_em(font, style):
    target = EM_DIAGONALS[style]
    return apply_strokes(font, {'uni043C': [((0, 6, 9), (0, 30, 33), target), ((0, 12, 15), (0, 27, 30), target)]})


# --- 4. Ukrainian ї ----------------------------------------------------------------

# dot size and inner gap: in "її" the gap inside each letter equals the gap to
# its neighbour (24 / 26 units), so each pair of dots reads as its own stem's
YI_DOT = {'Regular': (90, 24), 'Bold': (120, 26)}


def narrow_dieresis(font, style):
    """uni0308.yi: the dieresis on ї and Ї, dots closer together so "її" clears.

    08's dieresis (98/138-unit dots, 284/356 units across) overhangs i's
    228/266-unit advance by 28/45 units a side, so the dots of "її" overlapped by
    56/90. The Ukrainian dots move in and shrink slightly (the approach SF takes
    with a narrower Cyrillic yi), spaced so all four dots of "її" fall evenly;
    Bold adds a small ї ї / Ї Ї kern.
    """
    size, gap = YI_DOT[style]
    src = font['uni0308']
    g = font.newGlyph('uni0308.yi')
    g.width = 0
    for c in src.contours:
        g.appendContour(copy.deepcopy(c))
    g.anchors = copy.deepcopy(src.anchors)
    centres = []
    for c in g.contours:
        xs = [p.x for p in c.points]; ys = [p.y for p in c.points]
        centres.append(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(xs) - min(xs)))
    mid = sum(cx for cx, _, _ in centres) / len(centres)
    for c, (cx, cy, w) in zip(g.contours, centres):
        s = size / w
        ncx = mid + (1 if cx > mid else -1) * (size + gap) / 2
        for p in c.points:
            p.x = round(ncx + (p.x - cx) * s)
            p.y = round(cy + (p.y - cy) * s)
    for name in ('uni0457', 'uni0407'):
        for comp in font[name].components:
            if comp.baseGlyph == 'uni0308':
                comp.baseGlyph = 'uni0308.yi'
    b = bounds(font, 'uni0308.yi')
    return {'bounds': [round(v) for v in b], 'dot': size, 'gap': gap}


# --- 5. kerning ------------------------------------------------------------------

def base_of(font, name):
    """A composite's base letter (first component at the origin), recursively."""
    g = font[name]
    while not g.contours and g.components and g.components[0].transformation[4:] == (0, 0):
        g = font[g.components[0].baseGlyph]
    return g.name


ROUND_CAPS = {'O', 'Q', 'C', 'G', 'OE', 'Oslash', 'Oslashacute', 'Ohorn', 'Theta', 'uni0404'}
DIAGONAL_CAPS = {'V', 'W', 'X', 'Y'}
D_LIKE = {'D', 'Eth', 'Dcroat'}
ROUND_LOWER = {'o', 'c', 'e', 'd', 'q', 'g', 'oe', 'oslash', 'oslashacute', 'ohorn', 'omicron'}


def _greek_extended_or_tonos(font, name):
    g = font[name]
    return 'tonos' in name.lower() or any(0x1F00 <= u <= 0x1FFF for u in g.unicodes)


def kerning_additions(font):
    """The pairs 09 adds, as {(left, right): value}, from this master's own values.

    - V W X Y (and every composite on them) before round capitals take the
      value round capitals already have before them (OV -> VO). 08 kerned
      OV/OW/OX/OY -20 to -29 in every master and left VO/WO/XO/YO at zero.
    - D Ð Đ and their composites take O's right-side pairs (DA = OA, DV = OV...).
    - x and х take v's pairs with round lowercase letters on either side.
    """
    k = font.kerning
    names = [g.name for g in font if g.unicodes or g.components]
    base = {n: base_of(font, n) for n in names}
    add = {}
    rounds = [n for n in names if base[n] in ROUND_CAPS and not _greek_extended_or_tonos(font, n)]
    diagonals = [r for (l, r) in list(k) if l == 'O' and base.get(r) in DIAGONAL_CAPS]
    for d in diagonals:
        for r in rounds:
            if (d, r) not in k:
                add[(d, r)] = k[('O', d)]
    for d in (n for n in names if base[n] in D_LIKE):
        for (l, r), v in list(k.items()):
            if l == 'O' and (d, r) not in k:
                add[(d, r)] = v
    xs = [n for n in names if base[n] == 'x']
    lower = {n for n in names if base[n] in ROUND_LOWER and not _greek_extended_or_tonos(font, n)}
    for (l, r), v in list(k.items()):
        if r == 'v' and l in lower:
            for x in xs:
                if (l, x) not in k:
                    add[(l, x)] = v
        if l == 'v' and r in lower:
            for x in xs:
                if (x, r) not in k:
                    add[(x, r)] = v
    return add


# Ukrainian ї ї / Ї Ї, heavy masters only: Bold's narrowed dieresis spans the
# whole 266-unit advance, so these kerns open the neighbour gap to the 26 units
# between the dots (ЇЇ: 14 + 12). The light masters need none: Regular's dots
# already sit 24 units from their neighbours (ЇЇ: 34).
YI_KERN = {('uni0457', 'uni0457'): 26, ('uni0407', 'uni0407'): 12}


def apply_kerning(light, heavy):
    """Add the same pair set to both masters of a designspace, each with its own values."""
    a, b = kerning_additions(light), kerning_additions(heavy)
    pairs = sorted(set(a) | set(b))
    for pair in pairs:
        light.kerning[pair] = a.get(pair, 0)
        heavy.kerning[pair] = b.get(pair, 0)
    for pair, v in YI_KERN.items():
        light.kerning[pair] = 0
        heavy.kerning[pair] = v
    return {'pairs_added': len(pairs) + len(YI_KERN),
            'examples': {f'{l} {r}': [light.kerning[(l, r)], heavy.kerning[(l, r)]]
                         for l, r in [('V', 'O'), ('W', 'O'), ('Y', 'G'), ('uni0425', 'uni041E'), ('D', 'A'),
                                      ('Dcaron', 'V'), ('Eth', 'Y'), ('o', 'x'), ('x', 'e'), ('uni0445', 'uni043E')]
                         if (l, r) in light.kerning}}


# After ogonek letters and opening fences, j keeps 08's position: its hook now
# reaches 19/18 units further left and met the ogonek of Lithuanian įj ąj ųj.
J_LIKE = ('j', 'jcircumflex', 'uni01F0', 'uni0237', 'uni0458')
J_KEEP_AFTER = ('aogonek', 'iogonek', 'uogonek', 'Aogonek', 'Iogonek', 'Uogonek',
                'parenleft', 'bracketleft', 'braceleft', 'exclamdown', 'questiondown')


# ą and Ą already touched j in 08 (-4 to -16 units) and Bold's ogonek grew; these
# extra units leave the ogonek 10 clear of the hook (measured on the 09 outlines).
J_OGONEK_CLEAR = {('Regular', 'aogonek'): 16, ('Bold', 'aogonek'): 26, ('Regular', 'Aogonek'): 26, ('Bold', 'Aogonek'): 12,
                  ('Italic', 'aogonek'): 14, ('BoldItalic', 'aogonek'): 0, ('Italic', 'Aogonek'): 26, ('BoldItalic', 'Aogonek'): 12}


def keep_j_after(light, heavy, shifts, styles):
    for left in J_KEEP_AFTER:
        for right in J_LIKE:
            light.kerning[(left, right)] = light.kerning.get((left, right), 0) - shifts[0] + J_OGONEK_CLEAR.get((styles[0], left), 0)
            heavy.kerning[(left, right)] = heavy.kerning.get((left, right), 0) - shifts[1] + J_OGONEK_CLEAR.get((styles[1], left), 0)
    return len(J_KEEP_AFTER) * len(J_LIKE)


# --- 6. interface forms and coverage ------------------------------------------------

FIGURES = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine']
FIGURE_CENTRE = 353  # half the 706-unit flat figure height


def add_composite(font, name, parts, width, unicode=None):
    """parts: [(base glyph, dx, dy)]"""
    g = font.newGlyph(name)
    for base, dx, dy in parts:
        g.components.append(ufoLib2.objects.Component(base, (1, 0, 0, 1, round(dx), round(dy))))
    g.width = round(width)
    if unicode:
        g.unicodes = [unicode]
    return g


def centre_y(font, name):
    b = bounds(font, name); return (b[1] + b[3]) / 2


def interface_forms(font, style):
    """A raised colon between figures (calt) and case-sensitive punctuation (case).

    08 dropped two behaviours V2 has by default: "9:41" set its colon on the
    baseline, and all-caps text kept lowercase-height hyphens, fences and
    guillemets. SF and V2 both raise the time colon; both ship case forms.
    """
    cap_centre = font.info.capHeight / 2
    raise_colon = round(FIGURE_CENTRE - centre_y(font, 'colon'))
    report = {'colon_raise': raise_colon}
    add_composite(font, 'colon.fig', [('colon', 0, raise_colon)], font['colon'].width)
    add_composite(font, 'colon.tnum.fig', [('colon.tnum', 0, raise_colon)], font['colon.tnum'].width)
    offsets = {}
    for name in ('hyphen', 'endash', 'emdash', 'guillemotleft', 'guillemotright',
                 'guilsinglleft', 'guilsinglright', 'periodcentered'):
        offsets[name] = round(cap_centre - centre_y(font, name))
    fence = round(cap_centre - centre_y(font, 'parenleft'))
    for name in ('parenleft', 'parenright', 'bracketleft', 'bracketright', 'braceleft', 'braceright'):
        offsets[name] = fence
    # inverted marks rise until their dot meets the capital height (¿ its overshoot)
    offsets['exclamdown'] = round(font.info.capHeight - bounds(font, 'exclamdown')[3])
    offsets['questiondown'] = round(bounds(font, 'question')[3] - bounds(font, 'questiondown')[3])
    for name, dy in offsets.items():
        add_composite(font, f'{name}.case', [(name, 0, dy)], font[name].width)
    report['case_offsets'] = offsets
    return report


FEATURES = '''
@FiguresCalt = [{figures}];
feature calt {{
    # a colon between figures sits on the figures' centre (9:41, 16:9)
    sub @FiguresCalt colon' @FiguresCalt by colon.fig;
    sub @FiguresCalt colon.tnum' @FiguresCalt by colon.tnum.fig;
}} calt;
feature case {{
    sub [hyphen uni2010 uni2011] by hyphen.case;
    sub endash by endash.case;
    sub emdash by emdash.case;
    sub parenleft by parenleft.case;
    sub parenright by parenright.case;
    sub bracketleft by bracketleft.case;
    sub bracketright by bracketright.case;
    sub braceleft by braceleft.case;
    sub braceright by braceright.case;
    sub guillemotleft by guillemotleft.case;
    sub guillemotright by guillemotright.case;
    sub guilsinglleft by guilsinglleft.case;
    sub guilsinglright by guilsinglright.case;
    sub exclamdown by exclamdown.case;
    sub questiondown by questiondown.case;
    sub periodcentered by periodcentered.case;
    sub colon by colon.fig;
    sub colon.tnum by colon.tnum.fig;
}} case;
'''


def features(font):
    figs = FIGURES + [f + '.tnum' for f in FIGURES] + ['zero.slash']
    figs = [f for f in figs if f in font]
    font.features.text = font.features.text.rstrip('\n') + '\n' + FEATURES.format(figures=' '.join(figs))
    return len(figs)


def coverage(font, style):
    """Characters the family's own languages need that 08 lacked.

    ‐ ‑ ‒ ― are the hyphen and dashes (U+2011 keeps "Wi‑Fi" on one line);
    ʼ ʻ are the apostrophe and turned comma used as letters (Ukrainian,
    Hawaiian); ′ ″ lean the straight quote 15°; № is N with the ordinal o;
    ∆ is the Greek letter and Ω (ohm) maps to omega; ₽ and ₴ are the Russian and Ukrainian
    currency signs, built from P and a mirrored S with the family's bars.
    """
    heavy = style == 'Bold'
    hbar = 104 if heavy else 73
    added = []
    add_composite(font, 'uni2010', [('hyphen', 0, 0)], font['hyphen'].width, 0x2010)
    add_composite(font, 'uni2011', [('hyphen', 0, 0)], font['hyphen'].width, 0x2011)
    fw = font['zero.tnum'].width
    add_composite(font, 'uni2012', [('endash', (fw - font['endash'].width) / 2, 0)], fw, 0x2012)
    add_composite(font, 'uni2015', [('emdash', 0, 0)], font['emdash'].width, 0x2015)
    add_composite(font, 'uni02BC', [('quoteright', 0, 0)], font['quoteright'].width, 0x02BC)
    add_composite(font, 'uni02BB', [('quoteleft', 0, 0)], font['quoteleft'].width, 0x02BB)
    add_composite(font, 'uni2206', [('uni0394', 0, 0)], font['uni0394'].width, 0x2206)
    # Ω OHM SIGN is canonically Ω OMEGA: the same glyph, so both shape alike
    font['uni03A9'].unicodes = sorted(set(font['uni03A9'].unicodes) | {0x2126})
    added += ['uni2010', 'uni2011', 'uni2012', 'uni2015', 'uni02BC', 'uni02BB', 'uni2206']
    # primes: the straight quote leaned 15° about its foot
    q = font['quotesingle']; qb = bounds(font, 'quotesingle')
    lean = math.tan(math.radians(15))
    for name, uni, strokes in (('uni2032', 0x2032, 1), ('uni2033', 0x2033, 2)):
        g = font.newGlyph(name); g.unicodes = [uni]
        src = font['quotedbl'] if strokes == 2 else q
        for c in src.contours:
            nc = copy.deepcopy(c)
            for p in nc.points:
                p.x = round(p.x + (p.y - qb[1]) * lean)
            g.appendContour(nc)
        g.width = src.width + round((qb[3] - qb[1]) * lean)
        added.append(name)
    # № : N and the ordinal o, drawn together
    N = font['N']
    add_composite(font, 'uni2116', [('N', 0, 0), ('ordmasculine', N.width - 30, 0)],
                  N.width - 30 + font['ordmasculine'].width, 0x2116)
    added.append('uni2116')
    # ₽ : P with a horizontal bar through its stem below the bowl
    pb = bounds(font, 'P'); stem = 144 if heavy else 86
    left_overhang = 96; dx = left_overhang - pb[0] + 60
    bar = font.newGlyph('ruble.bar')
    # the bar's top stays 30 units under the bowl (whose lower edge is 256 in
    # both masters), so the joined outline has the same corners in each
    y1 = 226
    _rect(bar, dx + pb[0] - left_overhang, y1 - hbar, dx + pb[0] + stem + 190, y1)
    add_composite(font, 'uni20BD', [('P', dx, 0), ('ruble.bar', 0, 0)], font['P'].width + dx, 0x20BD)
    added.append('uni20BD')
    # ₴ : the S mirrored, with two bars across its spine
    from fontTools.pens.reverseContourPen import ReverseContourPen
    from fontTools.pens.transformPen import TransformPen
    S = font['S']; sb = bounds(font, 'S'); w = S.width
    g = font.newGlyph('uni20B4'); g.unicodes = [0x20B4]
    S.draw(TransformPen(ReverseContourPen(g.getPen()), (-1, 0, 0, 1, w, 0)))
    for c in g.contours:
        for p in c.points:
            p.x, p.y = round(p.x), round(p.y)
    bars = font.newGlyph('hryvnia.bars')
    t = round(hbar * 0.85)
    for yc in (262, 448):
        _rect(bars, w - sb[2] - 24, yc - t / 2, w - sb[0] + 24, yc + t / 2)
    g.components.append(ufoLib2.objects.Component('hryvnia.bars', (1, 0, 0, 1, 0, 0)))
    g.width = w
    added += ['uni20B4', 'ruble.bar', 'hryvnia.bars']
    # ₺ : J mirrored (a stem whose foot curves up to the right) with two bars
    # rising 18° across the stem
    J = font['J']; jw = J.width; shift = 50
    g = font.newGlyph('uni20BA'); g.unicodes = [0x20BA]
    J.draw(TransformPen(ReverseContourPen(g.getPen()), (-1, 0, 0, 1, jw + shift, 0)))
    for c in g.contours:
        for p in c.points:
            p.x, p.y = round(p.x), round(p.y)
    jb = bounds(font, 'J')
    stem_l, stem_r = jw + shift - jb[2], jw + shift - jb[2] + stem
    bars = font.newGlyph('lira.bars')
    t = round(hbar * 0.9); slope = math.tan(math.radians(18))
    x0, x1 = stem_l - 70, stem_r + 160
    centre = (stem_l + stem_r) / 2
    for yc in (255, 415):
        pen = bars.getPen()
        y_at = lambda x: yc + (x - centre) * slope
        pen.moveTo((round(x0), round(y_at(x0) - t / 2))); pen.lineTo((round(x1), round(y_at(x1) - t / 2)))
        pen.lineTo((round(x1), round(y_at(x1) + t / 2))); pen.lineTo((round(x0), round(y_at(x0) + t / 2)))
        pen.closePath()
    g.components.append(ufoLib2.objects.Component('lira.bars', (1, 0, 0, 1, 0, 0)))
    g.width = jw + shift
    added += ['uni20BA', 'lira.bars']
    return added


def _rect(glyph, x0, y0, x1, y1):
    pen = glyph.getPen()
    pen.moveTo((round(x0), round(y0))); pen.lineTo((round(x1), round(y0)))
    pen.lineTo((round(x1), round(y1))); pen.lineTo((round(x0), round(y1))); pen.closePath()


# --- italics follow their uprights --------------------------------------------

def shear_offset(up, it):
    a = [(p.x, p.y) for c in up.contours for p in c.points]
    b = [(p.x, p.y) for c in it.contours for p in c.points]
    offs = [bx - (ax + ay * SLANT) for (ax, ay), (bx, by) in zip(a, b)]
    if len(a) != len(b) or any(ay != by for (_, ay), (_, by) in zip(a, b)) or max(offs) - min(offs) > 3:
        return None
    return sum(offs) / len(offs)


def follow_upright(upright, old_upright, italic, old_italic):
    """Give the italic master every upright edit: sheared outlines, same advances,
    the same component and anchor moves. 08's italics are exact 10° shears of
    these uprights (checked per glyph), so 09 keeps that relationship."""
    changed, own_drawing = [], []
    for g in upright:
        name = g.name
        old = old_upright[name] if name in old_upright else None
        if old is not None and geometry(old) == geometry(g):
            continue
        if old is not None and geometry(old)[:4] == geometry(g)[:4]:
            italic[name].unicodes = list(g.unicodes)  # a new code point only
            changed.append(name)
            continue
        offset = -44.0
        if g.contours and old is not None and old.contours:
            offset = shear_offset(old, old_italic[name])
            if offset is None:
                own_drawing.append(name)  # edited in the italic master itself
                continue
        it = italic[name] if name in italic else italic.newGlyph(name)
        if g.contours:
            it.clearContours()
            for c in g.contours:
                nc = copy.deepcopy(c)
                for p in nc.points:
                    p.x = round(p.x + p.y * SLANT + offset)
                it.appendContour(nc)
            new_anchors = []
            for a in g.anchors:
                na = copy.deepcopy(a); na.x = round(a.x + a.y * SLANT + offset); new_anchors.append(na)
            it.anchors = new_anchors
        if g.components:
            if old is not None and [c.baseGlyph for c in old.components] == [c.baseGlyph for c in g.components] \
                    and not g.contours:
                for comp, oc, ic in zip(g.components, old.components, italic[name].components):
                    dx = comp.transformation[4] - oc.transformation[4]
                    dy = comp.transformation[5] - oc.transformation[5]
                    t = ic.transformation
                    ic.transformation = (t[0], t[1], t[2], t[3], t[4] + dx + dy * SLANT, t[5] + dy)
                    ic.baseGlyph = comp.baseGlyph
                if old is not None:
                    for a, oa in zip(it.anchors, old.anchors):
                        a.x += 0
            else:
                it.clearComponents()
                for comp in g.components:
                    t = comp.transformation
                    it.components.append(type(comp)(comp.baseGlyph, (t[0], t[1], t[2], t[3], round(t[4] + t[5] * SLANT), t[5])))
            if old is not None:
                for a, oa, ia in zip(g.anchors, old.anchors, it.anchors):
                    ia.x += a.x - oa.x
        it.width = g.width if old is None else old_italic[name].width + (g.width - old.width)
        it.unicodes = list(g.unicodes)
        changed.append(name)
    return {'sheared_or_moved': changed, 'italic_own_drawing': own_drawing}


# --- derivation --------------------------------------------------------------

def rename(font):
    for field in ('familyName', 'styleMapFamilyName', 'postscriptFontName', 'postscriptFullName',
                  'openTypeNamePreferredFamilyName', 'openTypeNameCompatibleFullName', 'openTypeNameUniqueID'):
        value = getattr(font.info, field, None)
        if isinstance(value, str):
            setattr(font.info, field, value.replace(OLD_FAMILY, NEW_FAMILY).replace(OLD_PREFIX, NEW_PREFIX).replace('0.008', '0.009'))
    font.info.versionMinor = 9
    font.info.openTypeNameDescription = (
        'Original upright and italic UFO masters for Latin, Vietnamese, Greek and Cyrillic; '
        'Original 09 gives the heavy Greek, diagonals and marks the family\'s weight, spaces j, '
        'її and γγ, and adds a figure colon, case forms and missing currency signs. '
        'No third-party typeface outline is a build input.')
    font.lib['com.expose.sourceProvenance'] = (
        'Derived from the Original 08 UFO masters by scripts/fonts/exposure_original_v9/derive_from_08.py. '
        'No third-party font input.')


def geometry(g):
    return ([[(p.x, p.y, p.type) for p in c] for c in g],
            [(c.baseGlyph, tuple(c.transformation)) for c in g.components],
            [(a.name, a.x, a.y) for a in g.anchors], g.width, list(g.unicodes))


def derive(src, out):
    before_hashes = {str(p.relative_to(src)): hashlib.sha256(p.read_bytes()).hexdigest()
                     for p in sorted(src.rglob('*')) if p.is_file()}
    fonts = {s: ufoLib2.Font.open(src / f'{OLD_PREFIX}-{s}.ufo') for s in STYLES}
    baseline = {s: copy.deepcopy(f) for s, f in fonts.items()}
    report = {'baseline_source_sha256': before_hashes, 'styles': {s: {} for s in STYLES}}
    # Outline edits are made on the uprights; the italics follow by shear.
    for style in ('Regular', 'Bold'):
        font = fonts[style]; entry = report['styles'][style]
        entry['lambda_delta'] = lambda_delta(font, style)
        if style == 'Bold':
            old = copy.deepcopy(font)
            entry['diagonals'] = apply_strokes(font, DIAGONALS)
            entry['diagonal_respacing'] = keep_ink_sidebearings(font, old, list(DIAGONALS))
            entry['greek_curves'] = heavy_greek(font, fonts['Regular'], style)
            entry['marks'] = heavy_marks(font, style)
            entry['horns'] = heavy_horns(font)
        entry['spacing_marks'] = spacing_marks(font)
        entry['cyrillic_em'] = cyrillic_em(font, style)
        entry['spacing'] = spacing(font, baseline[style], style)
        entry['yi_dieresis'] = narrow_dieresis(font, style)
        entry['interface_forms'] = interface_forms(font, style)
        entry['coverage'] = coverage(font, style)
    for italic, upright in (('Italic', 'Regular'), ('BoldItalic', 'Bold')):
        entry = report['styles'][italic]
        entry['follows_upright'] = follow_upright(fonts[upright], baseline[upright], fonts[italic], baseline[italic])
        # Original 04 drew the heavy italic м separately; it takes the same edit.
        if 'uni043C' in entry['follows_upright']['italic_own_drawing']:
            entry['cyrillic_em'] = cyrillic_em(fonts[italic], italic)
            entry['follows_upright']['italic_own_drawing'].remove('uni043C')
        assert not entry['follows_upright']['italic_own_drawing'], entry['follows_upright']
    for light, heavy in (('Regular', 'Bold'), ('Italic', 'BoldItalic')):
        report['styles'][light]['kerning'] = apply_kerning(fonts[light], fonts[heavy])
        # italics follow their uprights, so they share the upright j shift
        shifts = (report['styles']['Regular']['spacing']['j_stem_shift'], report['styles']['Bold']['spacing']['j_stem_shift'])
        report['styles'][light]['kerning']['j_keeps_08_position_after'] = keep_j_after(fonts[light], fonts[heavy], shifts, (light, heavy))
    for style, font in fonts.items():
        report['styles'][style]['feature_figures'] = features(font)
        # new glyphs join the glyph order (the compiler resolves joined parts in that order)
        order = list(font.glyphOrder)
        font.glyphOrder = order + sorted(n for n in font.keys() if n not in set(order))
        # the currency signs' bars are construction parts, merged at export and not shipped
        font.lib['public.skipExportGlyphs'] = ['hryvnia.bars', 'lira.bars', 'ruble.bar']
    for style, font in fonts.items():
        old = baseline[style]
        report['styles'][style]['changed_glyphs'] = sorted(
            n for n in font.keys() if n not in old or geometry(font[n]) != geometry(old[n]))
        report['styles'][style]['added_glyphs'] = sorted(n for n in font.keys() if n not in old)
        rename(font); font.save(out / f'{NEW_PREFIX}-{style}.ufo', overwrite=True)
    for suffix in ('', '-Italic'):
        ds = DesignSpaceDocument.fromfile(src / f'{OLD_PREFIX}{suffix}.designspace')
        for node in [*ds.sources, *ds.instances]:
            node.path = None
            if node.filename: node.filename = node.filename.replace(OLD_PREFIX, NEW_PREFIX)
            if node.familyName: node.familyName = NEW_FAMILY
            if getattr(node, 'postScriptFontName', None): node.postScriptFontName = node.postScriptFontName.replace(OLD_PREFIX, NEW_PREFIX)
        # ufo2ft reads a designspace build's skip list from the designspace itself
        ds.lib['public.skipExportGlyphs'] = ['hryvnia.bars', 'lira.bars', 'ruble.bar']
        ds.write(out / f'{NEW_PREFIX}{suffix}.designspace')
    assert before_hashes == {str(p.relative_to(src)): hashlib.sha256(p.read_bytes()).hexdigest()
                             for p in sorted(src.rglob('*')) if p.is_file()}
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--src', type=Path, default=ROOT / 'fonts/exposure-sans/original-08/sources')
    p.add_argument('--out', type=Path, default=ROOT / 'fonts/exposure-sans/original-09/sources')
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    report = derive(a.src, a.out)
    (a.out.parent / 'derivation-report.json').write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str) + '\n')
    for style, entry in report['styles'].items():
        print(style, len(entry['changed_glyphs']), 'glyph records changed,', len(entry['added_glyphs']), 'added')
    print('Derived 09 from preserved 08.')
