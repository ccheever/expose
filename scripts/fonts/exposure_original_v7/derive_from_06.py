#!/usr/bin/env python3
"""One-time derivation of Original 07; the saved UFOs are authoritative.

The 07 review asked whether the face is boring enough. Its letters are; a few
details were not. The default upright l returns to a plain stem (the 05 foot
was a disambiguation form, which LLP 0092 rules out of the text face), and
the punctuation gets the size and weight of ordinary UI sans text: round,
larger dots; commas and quotes with round heads that grow with them; hyphen
and dashes at the letters' horizontal weight; parentheses on the brackets'
height, tapering instead of swelling toward their ends; brackets at a
stem-like weight. The S-bend at the inner lower terminal of C (and Є Э € ©)
and the reversal where G's bowl meets its stem are removed. No third-party
outline input.
"""
# @ref LLP 0092#original-07-plain-l-fuller-punctuation-and-fences — quieter defaults, measured punctuation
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
OLD_PREFIX, NEW_PREFIX = 'ExposureSansOriginal06', 'ExposureSansOriginal07'
OLD_FAMILY, NEW_FAMILY = 'Exposure Sans Original 06', 'Exposure Sans Original 07'
STYLES = ('Regular', 'Bold', 'Italic', 'BoldItalic')
HEAVY = {'Bold', 'BoldItalic'}
SHEAR = math.tan(math.radians(10))

# Upright diameters (light master, heavy master). The 06 Regular period was
# 92 units (1.07 stems) and the Bold one 124x115 (0.86 stems); SF Text,
# Helvetica Neue and Inter measure 1.31-1.50 stems in Regular and 1.11-1.21
# in Bold. The i dot and accent dots sit a little under the period, as in
# those faces, and every dot is round.
DOT = {
    'punct': (112, 158),     # . , : ; ! ? … · and the ŀ Ŀ dots
    'idot': (104, 150),      # i j ij
    'above': (104, 150),     # combining and spacing dot above
    'dieresis': (98, 138),   # each dot of the dieresis
    'below': (98, 138),      # combining dot below
}
DIERESIS_GAP = (88, 80)      # white between the two dieresis dots
# Each dot contour: (glyph, contour index, class, anchor, advance rule).
# Anchors are in upright space: 'bl' keeps bottom and left edge, 'bc' bottom
# and centre, 'cl' centre height and left edge, 'cc' centre, 'tc' top and
# centre. Advance 'grow' adds the width gained (sidebearings kept); 'keep'
# holds the advance (tabular forms, centred glyphs).
DOTS = [
    ('period', 0, 'punct', 'bl', 'grow'),
    ('colon', 1, 'punct', 'bl', 'grow'), ('colon', 0, 'punct', 'cl', None),
    ('semicolon', 1, 'punct', 'cl', None),
    ('periodcentered', 0, 'punct', 'cl', 'grow'),
    ('period.tnum', 0, 'punct', 'bc', 'keep'),
    ('colon.tnum', 1, 'punct', 'bc', 'keep'), ('colon.tnum', 0, 'punct', 'cc', None),
    ('ellipsis', 0, 'punct', 'bc', 'keep'), ('ellipsis', 1, 'punct', 'bc', None), ('ellipsis', 2, 'punct', 'bc', None),
    ('exclam', 1, 'punct', 'bc', 'keep'), ('question', 1, 'punct', 'bc', 'keep'),
    ('exclamdown', 1, 'punct', 'cc', 'keep'), ('questiondown', 1, 'punct', 'cc', 'keep'),
    ('ldot', 1, 'punct', 'cl', 'grow'), ('Ldot', 1, 'punct', 'cc', 'keep'),
    ('i', 1, 'idot', 'cc', 'keep'), ('j', 1, 'idot', 'cc', 'keep'),
    ('ij', 2, 'idot', 'cc', 'keep'), ('ij', 3, 'idot', 'cc', None),
    ('uni0307', 0, 'above', 'bc', 'keep'), ('dotaccent', 0, 'above', 'bc', 'keep'),
    ('dotbelowcomb', 0, 'below', 'tc', 'keep'),
]
DIERESES = ('uni0308', 'dieresis')
# Comma-shaped marks: (glyph, contour indices, orientation, advance rule).
# A comma's head sits on its baseline or on the quote's top line; turned
# marks (quoteleft) are the comma rotated half a turn.
COMMAS = [
    ('comma', [0], 'comma', 'grow'), ('semicolon', [0], 'comma', 'grow'),
    ('comma.tnum', [0], 'comma', 'keep'), ('quotesinglbase', [0], 'comma', 'grow'),
    ('quotedblbase', [0, 1], 'comma', 'grow'),
    ('quoteright', [0], 'quote', 'grow'), ('quotedblright', [0, 1], 'quote', 'grow'),
    ('quoteleft', [0], 'turned', 'grow'), ('quotedblleft', [0, 1], 'turned', 'grow'),
]
# Parentheses share the brackets' extent (-169..762) and the stem weight at
# their waist, and thin to about 0.8 of it at the ends, like SF (0.88) and
# Helvetica (0.77) rather than 06's swelling to 1.34. Advances are kept.
PAREN = {  # light, heavy: outer lsb, bbox width, waist, end thickness
    'lsb': (70, 72), 'width': (212, 268), 'waist': (86, 144), 'end': (70, 116)}
PAREN_Y = (-169, 762)
# Bracket verticals were 0.80 of a stem (SF, Helvetica, Inter: 0.94-0.97);
# their arms, at 0.84 of the horizontals, match those faces and stay.
BRACKET_VERTICAL = (81, 136)
# The hyphen and dashes were lighter than the letters' own horizontals
# (66/73 Regular, 94/104 Bold); every reference face draws them at or above.
DASHES = ('hyphen', 'uni00AD', 'endash', 'emdash')
DASH_THICKNESS = (73, 104)
C_FAMILY = {'C': 0, 'Euro': 0, 'uni0404': 0, 'uni042D': 0, 'copyright': 2}


def bounds(font, name):
    pen = BoundsPen(font); font[name].draw(pen); return pen.bounds


def measure(font, name):
    b = bounds(font, name); g = font[name]
    return {'advance': g.width, 'bounds': [round(v) for v in b] if b else None,
            'lsb': round(b[0]) if b else None, 'rsb': round(g.width - b[2]) if b else None}


def upright(points, t):
    return [(p.x - p.y * t, p.y) for p in points]


def put(points, coords, t):
    for p, (x, y) in zip(points, coords):
        p.x, p.y = round(x + y * t), round(y)


# --- 1. A plain default upright l -------------------------------------------

L_FAMILY = ('l', 'lcaron', 'ldot', 'lslash', 'uni013C')


def plain_l(font, old04):
    """Return the 04 stem family, placed on n's stem sidebearings (06 spacing)."""
    n_left = round(bounds(font, 'n')[0])
    left04 = min(p.x for p in old04['l'].contours[0])
    stem = max(p.x for p in old04['l'].contours[0]) - left04
    dx = n_left - left04
    old_width = font['l'].width
    new_width = 2 * n_left + stem
    report = {'n_stem_sidebearing': n_left, 'stem': stem, 'shift_from_04': dx,
              'l_advance': [old_width, new_width]}
    for name in L_FAMILY:
        g, src = font[name], old04[name]
        before = measure(font, name)
        g.clearContours()
        for c in src.contours:
            c = copy.deepcopy(c)
            for p in c:
                p.x += dx
            g.appendContour(c)
        # ľ keeps its side-caron room and ŀ its dot room from 04; the stem
        # side of every member sits on n's standard.
        g.width = src.width + dx if name in ('lcaron', 'ldot') else new_width
        report[name] = {'before': before, 'after': measure(font, name)}
    return report


def compensate_kerning(font, name, dx):
    """Keep tuned pair gaps when a glyph moves inside its advance."""
    adjusted = 0
    for (left, right), value in list(font.kerning.items()):
        if right == name and left != name:
            font.kerning[(left, right)] = value - dx; adjusted += 1
        elif left == name and right != name:
            font.kerning[(left, right)] = value + dx; adjusted += 1
    return adjusted


# --- 2. Round, larger dots ---------------------------------------------------

def resize(points, size, anchor, t):
    """Scale a dot contour to a round `size` in upright space about `anchor`."""
    up = upright(points, t)
    xs, ys = [x for x, _ in up], [y for _, y in up]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    w, h = x1 - x0, y1 - y0
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    nx0 = {'bl': x0, 'cl': x0}.get(anchor, cx - size / 2)
    ny0 = {'bl': y0, 'bc': y0, 'tc': y1 - size}.get(anchor, cy - size / 2)
    new = [(nx0 + (x - x0) * size / w, ny0 + (y - y0) * size / h) for x, y in up]
    put(points, new, t)
    return {'from': [round(w), round(h)], 'to': size, 'grow_x': round(size - w), 'grow_y': round(size - h),
            'centre_shift': [round(nx0 + size / 2 - cx), round(ny0 + size / 2 - cy)]}


def dots(font, heavy, italic):
    t = SHEAR if italic else 0
    report = {}
    for name, index, cls, anchor, rule in DOTS:
        g = font[name]; size = DOT[cls][heavy]
        before = measure(font, name) if name not in report else report[name]['before']
        r = resize(g.contours[index].points, size, anchor, t)
        entry = report.setdefault(name, {'before': before, 'dots': []})
        entry['dots'].append({'contour': index, **r})
        if rule == 'grow':
            g.width += r['grow_x']
            for a in g.anchors:
                a.x += round(r['grow_x'] / 2)
        if name in ('uni0307',):
            for a in g.anchors:
                if a.name == 'top':
                    a.y += r['grow_y']; a.x = round(a.x + r['grow_y'] * t)
        if name == 'dotbelowcomb':
            for a in g.anchors:
                if a.name == 'bottom':
                    a.y -= r['grow_y']; a.x = round(a.x - r['grow_y'] * t)
    # The heavy masters' ! ¡ ? ¿ dots sat 11–14 units off their stroke's axis
    # (06 centred the glyph's box, not the dot on the stroke). Put each dot on
    # the centre of the stroke end it answers, then re-centre ! and ¡.
    for name, near in (('exclam', 'bottom'), ('exclamdown', 'top'), ('question', 'bottom'), ('questiondown', 'top')):
        g = font[name]; stroke, dot = g.contours[0], g.contours[1]
        su = upright(stroke.points, t); ys = [y for _, y in su]
        edge = min(ys) if near == 'bottom' else max(ys)
        ends = [x for x, y in su if abs(y - edge) <= 2]
        axis = (min(ends) + max(ends)) / 2
        du = upright(dot.points, t)
        dx = axis - (min(x for x, _ in du) + max(x for x, _ in du)) / 2
        put(dot.points, [(x + dx, y) for x, y in du], t)
        report[name]['dot_on_stroke_axis'] = round(dx, 1)
        if name in ('exclam', 'exclamdown') and not italic:
            b = bounds(font, name); shift = round((g.width - b[2] - b[0]) / 2)
            if shift:
                for c in g.contours:
                    for q in c:
                        q.x += shift
                for a in g.anchors:
                    a.x += shift
                report[name]['recentred'] = shift
                report[name]['kerning_pairs_compensated'] = compensate_kerning(font, name, shift)
    size, gap = DOT['dieresis'][heavy], DIERESIS_GAP[heavy]
    for name in DIERESES:
        g = font[name]; before = measure(font, name)
        pair = sorted(g.contours, key=lambda c: min(p.x - p.y * t for p in c))
        mids = [sum(x for x, _ in upright(c.points, t)) / len(c.points) for c in pair]
        centre = (mids[0] + mids[1]) / 2
        grown = []
        for c, side in zip(pair, (-1, 1)):
            r = resize(c.points, size, 'bc', t)
            up = upright(c.points, t)
            cx = (min(x for x, _ in up) + max(x for x, _ in up)) / 2
            dx = centre + side * (size + gap) / 2 - cx
            put(c.points, [(x + dx, y) for x, y in up], t)
            grown.append(r)
        spread = round((size + gap) / 2 - (mids[1] - mids[0]) / 2)
        for a in g.anchors:
            if a.name == 'top':
                a.y += grown[0]['grow_y']; a.x = round(a.x + grown[0]['grow_y'] * t)
            elif a.name == 'top_right':
                a.x += spread
            elif a.name == 'top_left':
                a.x -= spread
        if g.width:
            ink = bounds(font, name)
            need = round(ink[2] - ink[0]) + 60
            if need > g.width:
                shift = round((need - g.width) / 2)
                for c in g.contours:
                    for p in c:
                        p.x += shift
                g.width = need
        report[name] = {'before': before, 'dots': grown, 'spread_each_side': spread, 'after': measure(font, name)}
    for name in report:
        report[name]['after'] = measure(font, name)
    return report


ABOVE = {'acutecomb', 'gravecomb', 'hookabovecomb', 'tildecomb', 'uni0302', 'uni0304', 'uni0306', 'uni0307',
         'uni0308', 'uni030A', 'uni030B', 'uni030C', 'uni0313', 'uni0314', 'uni0342', 'tonoscomb'}


def restack(font, grown, italic):
    """Lift marks that sit on a grown dot mark at a fixed offset.

    Anchor-attached marks follow the moved mark-to-mark anchors, but some
    Greek composites (ῗ ῧ ῒ ΐ ΰ ῁ ΅ ῭) place their tonos or perispomeni a
    fixed distance above the dieresis; they rise by the dieresis' growth.
    """
    t = SHEAR if italic else 0

    def holds(name, mark):
        g = font[name]
        return name == mark or any(holds(c.baseGlyph, mark) for c in g.components)

    lifted = {}
    for g in font:
        if len(g.components) < 2:
            continue
        for mark, dy in grown.items():
            holders = [c for c in g.components if holds(c.baseGlyph, mark)]
            if not holders:
                continue
            h = holders[0]
            for c in g.components:
                if c is h or c.baseGlyph not in ABOVE or holds(c.baseGlyph, mark):
                    continue
                if c.transformation[5] <= h.transformation[5] + (0 if h.baseGlyph == mark else 400):
                    continue   # below, or level with, the dotted mark
                tr = list(c.transformation); tr[5] += dy; tr[4] += round(dy * t)
                c.transformation = tuple(tr)
                lifted.setdefault(g.name, []).append([c.baseGlyph, dy])
    return lifted


# --- 3. Commas and quotes with round heads -----------------------------------

def comma_outline(D, s, left, t0):
    """A 24-point comma: round head of diameter D on (left, 0), tail scaled by s.

    The 06 tail (tip, inner handles and thickness) is kept, scaled with the
    head; the square head becomes the period's round dot. The outer tail
    edge rises into the head's right side with a vertical tangent, and the
    inner edge leaves the head's underside at the 06 crotch. Points run
    counter-clockwise from the head's left middle in eight cubic segments.
    """
    r = D / 2
    cx, cy = left + r, r
    tail = [(p[0] * s + left, p[1] * s) for p in t0]
    (i_start, i_h1, i_h2, tip_in, tip_out, o_h1, o_h2, o_join) = tail
    ang = math.atan2(i_start[1] - cy, i_start[0] - cx)
    if ang < 0:
        ang += 2 * math.pi
    inner = (cx + r * math.cos(ang), cy + r * math.sin(ang))
    i_h1 = (inner[0] + (i_h1[0] - i_start[0]), inner[1] + (i_h1[1] - i_start[1]))
    top, lmid, rmid = (cx, cy + r), (cx - r, cy), (cx + r, cy)

    def arc(p, q, a0, a1):
        h = 4 / 3 * math.tan((a1 - a0) / 4) * r
        return [p, (p[0] - h * math.sin(a0), p[1] + h * math.cos(a0)),
                (q[0] + h * math.sin(a1), q[1] - h * math.cos(a1)), q]

    def split(c, u):
        (p0, p1, p2, p3) = c
        lerp = lambda a, b: (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
        a, b, cc = lerp(p0, p1), lerp(p1, p2), lerp(p2, p3)
        d, e = lerp(a, b), lerp(b, cc); f = lerp(d, e)
        return [p0, a, d, f], [f, e, cc, p3]

    # outer tail: from the tip up into the right middle, arriving vertically;
    # drawn as one cubic and split in three so every handle stays long
    lift = rmid[1] - o_h2[1]
    outer = [tip_out, o_h1, (rmid[0], rmid[1] - lift), rmid]
    first, rest = split(outer, 1 / 3)
    second, third_ = split(rest, 1 / 2)
    third = lambda p, q, f: (p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f)
    segs = [arc(lmid, inner, math.pi, ang),                                  # 1 left middle -> crotch
            [inner, i_h1, i_h2, tip_in],                                     # 2 inner tail
            [tip_in, third(tip_in, tip_out, 1 / 3), third(tip_in, tip_out, 2 / 3), tip_out],  # 3 tip
            first, second, third_,                                           # 4-6 outer tail
            arc(rmid, top, 0, math.pi / 2),                                  # 7 right middle -> top
            arc(top, lmid, math.pi / 2, math.pi)]                            # 8 top -> left middle
    pts = []
    for seg in segs:
        pts.extend([(seg[1], None), (seg[2], None), (seg[3], 'curve')])
    return pts


def commas(font, heavy, italic):
    """Give every comma-shaped mark the period's round head, grown with it."""
    t = SHEAR if italic else 0
    D = DOT['punct'][heavy]
    base = font['comma'].contours[0]
    up = upright(base.points, t)
    xs = [x for x, _ in up]; ys = [y for _, y in up]
    # 06 head: the square from the comma's first point (left, bottom) to the
    # head's right edge; tail points are described relative to that corner.
    head_left, head_right = up[0][0], max(x for x, y in up if y >= 0)
    head_w = head_right - head_left
    s = D / head_w
    rel = lambda i: (up[i][0] - head_left, up[i][1])
    # indices: 3 inner tail start, 4/5 handles, 6 tip inner, 9 tip outer, 10/11 handles, 12 outer join
    t0 = [rel(3), rel(4), rel(5), rel(6), rel(9), rel(10), rel(11), rel(12)]
    report = {'scale': round(s, 4), 'head_06': [round(head_w), round(max(ys))], 'head_07': D}
    quote_grow = None
    for name, indices, kind, rule in COMMAS:
        g = font[name]; before = measure(font, name)
        grow = None
        for n, index in enumerate(indices):
            c = g.contours[index]
            cu = upright(c.points, t)
            cxs = [x for x, _ in cu]; cys = [y for _, y in cu]
            if kind == 'turned':
                # quoteleft is the comma rotated half a turn about its box
                left = min(cxs); top = max(cys)
                right = max(cxs)
                pts = comma_outline(D, s, 0, t0)
                bx = [p[0][0] for p in pts]; by = [p[0][1] for p in pts]
                w = max(bx) - min(bx); h = max(by) - min(by)
                # rotate 180 degrees; keep the mark's left edge and top line
                new = [((max(bx) - x) + left, top - (y - min(by))) for (x, y), _ in pts]
                old_w = right - left
            else:
                pts = comma_outline(D, s, 0, t0)
                bx = [p[0][0] for p in pts]; by = [p[0][1] for p in pts]
                old_w = max(cxs) - min(cxs)
                if kind == 'comma':
                    # the head keeps the period's left edge on the baseline
                    hl = cu[0][0]
                    new = [(x + hl, y) for (x, y), _ in pts]
                else:
                    # quoteright: the comma raised; its box keeps the 06 box's
                    # left edge and its head the 06 top line
                    new = [(x - min(bx) + min(cxs), y + max(cys) - max(by)) for (x, y), _ in pts]
            if n and grow:
                new = [(x + grow * n, y) for x, y in new]
            # write points in the 06 contour's order and types
            assert len(pts) == len(c.points), (name, len(pts), len(c.points))
            for p, (x, y), (_, typ) in zip(c.points, new, pts):
                p.x, p.y = round(x + y * t), round(y)
                p.type = typ; p.smooth = False
            nb = [x for x, _ in new]
            if grow is None:
                # baseline commas keep the period's advance (grow with the
                # head); quotes keep both sidebearings (grow with the box).
                # All quotes share one template, so one gain serves them all.
                if kind == 'comma':
                    grow = round(D - head_w)
                else:
                    if quote_grow is None:
                        quote_grow = round((max(nb) - min(nb)) - old_w)
                    grow = quote_grow
        if rule == 'grow':
            g.width += grow * len(indices)
            for a in g.anchors:
                a.x += round(grow * len(indices) / 2)
        elif rule == 'keep':
            b = bounds(font, name); shift = round((g.width - b[2] - b[0]) / 2)
            for c in g.contours:
                for p in c:
                    p.x += shift
        report[name] = {'before': before, 'after': measure(font, name), 'width_gain_per_mark': grow}
    return report


# --- 4. Parentheses on the brackets' height, tapering to their ends ----------

def paren_left(heavy):
    """An 18-point left parenthesis in the 06 point order.

    Each edge is a circular arc from the waist (vertical tangent) to its end,
    so the curvature is even along the stroke; the end cut is square to a
    34° end tangent, and the ends are thinner than the waist.
    """
    lsb, W = PAREN['lsb'][heavy], PAREN['width'][heavy]
    T, E = PAREN['waist'][heavy], PAREN['end'][heavy]
    yb, yt = PAREN_Y; ym = (yb + yt) / 2
    theta = math.radians(34)
    xi_e = lsb + W; xo_e = xi_e - E * math.cos(theta)
    yo_e = yt; yi_e = yt - E * math.sin(theta)

    def arc(xm, xe, ye):
        d, h = xe - xm, ye - ym
        th = 2 * math.atan2(d, h); R = h / math.sin(th)
        L = 4 / 3 * math.tan(th / 4) * R
        return [(xm, ym + L), (xe - L * math.sin(th), ye - L * math.cos(th)), (xe, ye)]

    def mirror(p):
        return (p[0], 2 * ym - p[1])
    ou = arc(lsb, xo_e, yo_e)          # outer: waist -> top end
    iu = arc(lsb + T, xi_e, yi_e)      # inner: waist -> top end
    top_in, top_out = (xi_e, yi_e), (xo_e, yo_e)
    bot_in, bot_out = mirror(top_in), mirror(top_out)
    third = lambda p, q, f: (p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f)
    pts = [(top_in, 'curve'), (third(top_in, top_out, 1 / 3), None), (third(top_in, top_out, 2 / 3), None),
           (top_out, 'curve'), (ou[1], None), (ou[0], None), ((lsb, ym), 'curve'),
           (mirror(ou[0]), None), (mirror(ou[1]), None), (bot_out, 'curve'),
           (third(bot_out, bot_in, 1 / 3), None), (third(bot_out, bot_in, 2 / 3), None), (bot_in, 'curve'),
           (mirror(iu[1]), None), (mirror(iu[0]), None), ((lsb + T, ym), 'curve'),
           (iu[0], None), (iu[1], None)]
    return pts


def parentheses(font, heavy, italic, upright_ref=None):
    t = SHEAR if italic else 0
    report = {}
    pts = paren_left(heavy)
    for name in ('parenleft', 'parenright'):
        g = font[name]; before = measure(font, name)
        c = g.contours[0]
        assert len(c.points) == 18
        if italic:
            # 06 italic parentheses are the upright ones sheared about the
            # baseline and moved left by a fixed offset; keep that offset.
            ref = upright_ref[name].contours[0].points[6]
            off = c.points[6].x - (ref.x + ref.y * t)
        else:
            off = 0
        mirrored = name == 'parenright'
        new = [((g.width - x) if mirrored else x, y) for (x, y), _ in pts]
        types = [typ for _, typ in pts]
        for p, (x, y), typ in zip(c.points, new, types):
            p.x, p.y = round(x + y * t + off), round(y)
            p.type = typ
            p.smooth = typ == 'curve' and abs(y - (PAREN_Y[0] + PAREN_Y[1]) / 2) < 1
        report[name] = {'before': before, 'after': measure(font, name)}
    return report


# --- 5. Brackets at a stem-like weight ---------------------------------------

def brackets(font, heavy, italic):
    t = SHEAR if italic else 0
    target = BRACKET_VERTICAL[heavy]
    report = {}
    for name, side in (('bracketleft', 1), ('bracketright', -1)):
        g = font[name]; before = measure(font, name)
        c = g.contours[0]; up = upright(c.points, t)
        on = [(x, y) for (x, y), p in zip(up, c.points) if p.type]
        xs = sorted({round(x) for x, _ in on})
        outer = xs[0] if side == 1 else xs[-1]
        ys = sorted({round(y) for _, y in on})
        lo, hi = ys[0], ys[-1]
        inner_y = sorted(y for y in ys if lo < y < hi)
        # the vertical's inner edge is the on-curve x next to the outer one
        inner = xs[1] if side == 1 else xs[-2]
        grow = side * (target - abs(inner - outer))
        new = []
        for (x, y) in up:
            if abs(x - inner) < .6 and inner_y[0] - .6 <= y <= inner_y[-1] + .6:
                x += grow
            new.append([x, y])
        # re-space the arm handles on the inner horizontals
        pts = c.points
        for i, p in enumerate(pts):
            if p.type is None and round(new[i][1]) in (round(inner_y[0]), round(inner_y[-1])):
                prev = next(j for j in range(i, i - 3, -1) if pts[j % len(pts)].type)
                nxt = next(j for j in range(i, i + 3) if pts[j % len(pts)].type)
                a, b = new[prev % len(pts)], new[nxt % len(pts)]
                f = 1 / 3 if pts[(i - 1) % len(pts)].type else 2 / 3
                new[i] = [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f]
        put(pts, new, t)
        report[name] = {'vertical': [abs(inner - outer), target], 'before': before, 'after': measure(font, name)}
    return report


# --- 6. Hyphen and dashes at the horizontals' weight -------------------------

def dashes(font, heavy, italic):
    t = SHEAR if italic else 0
    report = {}
    for name in DASHES:
        g = font[name]; c = g.contours[0]; before = measure(font, name)
        up = upright(c.points, t)
        y0, y1 = min(y for _, y in up), max(y for _, y in up)
        target = DASH_THICKNESS[heavy]; centre = (y0 + y1) / 2
        ny0 = math.floor(centre - target / 2 + .5)
        new = [(x, ny0 + (y - y0) * target / (y1 - y0)) for x, y in up]
        put(c.points, new, t)
        report[name] = {'thickness': [round(y1 - y0), target], 'before': before, 'after': measure(font, name)}
    return report


# --- 7. Smooth C's lower terminal and G's bowl-to-stem join ------------------

def c_terminal(font, italic):
    """Turn the inner terminal handle square to the terminal cut.

    06 approached the lower inner corner of C at 23° while the cut and the
    outer curve ran at 46–50°, so the inner edge bent up and back (an S-bend
    of 16–21° across the four masters) and the terminal read as a beak.
    """
    t = SHEAR if italic else 0
    report = {}
    for name, ci in C_FAMILY.items():
        c = font[name].contours[ci]; pts = c.points; n = len(pts)
        up = [list(xy) for xy in upright(pts, t)]
        best = None
        for i, p in enumerate(pts):
            if p.type is None:
                continue
            # a lower terminal corner on the inner side: an on-curve point whose
            # previous segment is a straight cut and next segment curves away
            prev_on = next((i - k) % n for k in range(1, 4) if pts[(i - k) % n].type)
            nxt_on = next((i + k) % n for k in range(1, 4) if pts[(i + k) % n].type)
            for a, b, h1 in ((prev_on, i, (i + 1) % n), (nxt_on, i, (i - 1) % n)):
                if pts[h1].type is not None:
                    continue
                cut = (up[b][0] - up[a][0], up[b][1] - up[a][1])
                L = math.hypot(*cut)
                # C's terminal cut is slanted; bar ends (€) are vertical
                if not (35 < L < 110) or up[b][1] > 300 or up[b][1] < 40 or min(abs(cut[0]), abs(cut[1])) < 20:
                    continue
                # the cut must be straight (collinear handles) and the other side a curve
                between = [(a + k) % n for k in (1, 2)] if (b - a) % n == 3 else [(b + k) % n for k in (1, 2)]
                colinear = all(abs((up[m][0] - up[a][0]) * cut[1] - (up[m][1] - up[a][1]) * cut[0]) / L < 2 for m in between)
                if not colinear:
                    continue
                # the inner corner of a slanted lower terminal is its higher corner
                if best is None or up[b][1] > up[best[0]][1]:
                    best = (b, h1, a)
        b, h, a = best
        cut = (up[b][0] - up[a][0], up[b][1] - up[a][1]); L = math.hypot(*cut)
        normal = (-cut[1] / L, cut[0] / L)
        hv = (up[h][0] - up[b][0], up[h][1] - up[b][1])
        if normal[0] * hv[0] + normal[1] * hv[1] < 0:
            normal = (-normal[0], -normal[1])
        length = math.hypot(*hv)
        before = [pts[h].x, pts[h].y]
        up[h] = [up[b][0] + normal[0] * length, up[b][1] + normal[1] * length]
        put(pts, up, t)
        report[name] = {'terminal': [pts[b].x, pts[b].y], 'handle_before': before, 'handle_after': [pts[h].x, pts[h].y]}
    return report


def g_join(font, italic):
    """Steepen G's inner handle at the stem so the bowl turns one way only."""
    t = SHEAR if italic else 0
    c = font['G'].contours[0]; pts = c.points; n = len(pts)
    up = [list(xy) for xy in upright(pts, t)]
    # the inner stem foot: the lowest on-curve point of the inner vertical
    # (x > 500 and 120 < y < 200) followed by a handle going down-left
    k = next(i for i, p in enumerate(pts) if p.type and up[i][0] > 500 and 120 < up[i][1] < 200
             and pts[(i + 1) % n].type is None and up[(i + 1) % n][0] < up[i][0])
    h = (k + 1) % n; h2 = (k + 2) % n; end = (k + 3) % n
    ang = lambda v: math.degrees(math.atan2(v[1], v[0]))
    start = ang((up[h][0] - up[k][0], up[h][1] - up[k][1]))
    mid = ang((up[h2][0] - up[h][0], up[h2][1] - up[h][1]))
    report = {'start_before': round(start % 360, 1), 'mid_before': round(mid % 360, 1)}
    if (mid - start) % 360 > 0 and (mid - start) % 360 < 180:
        # the start is flatter than the middle: turn it to 225° (down-left)
        L = math.hypot(up[h][0] - up[k][0], up[h][1] - up[k][1])
        up[h] = [up[k][0] - L * math.sqrt(.5), up[k][1] - L * math.sqrt(.5)]
    # remove the 2–5 unit notch where the outer bowl meets the stem
    outer = [i for i, p in enumerate(pts) if p.type and 100 < up[i][1] < 120 and up[i][0] > 600]
    if len(outer) == 3:
        first = min(outer, key=lambda i: up[i][1])
        last = max(outer, key=lambda i: up[i][0])
        middle = [i for i in outer if i not in (first, last)][0]
        up[middle] = [(up[first][0] + up[last][0]) / 2, (up[first][1] + up[last][1]) / 2]
        for seg_start, seg_end in ((first, middle), (middle, last)):
            h1, h2_ = (seg_start + 1) % n, (seg_start + 2) % n
            up[h1] = [up[seg_start][0] + (up[seg_end][0] - up[seg_start][0]) / 3, up[seg_start][1] + (up[seg_end][1] - up[seg_start][1]) / 3]
            up[h2_] = [up[seg_start][0] + (up[seg_end][0] - up[seg_start][0]) * 2 / 3, up[seg_start][1] + (up[seg_end][1] - up[seg_start][1]) * 2 / 3]
        report['outer_notch_removed'] = True
    put(pts, up, t)
    report['start_after'] = round(ang((up[h][0] - up[k][0], up[h][1] - up[k][1])) % 360, 1)
    return report


# --- 8. Kerning: closing quotes after A --------------------------------------

def quote_kerning(font):
    """“A and ‘A were kerned; A” and A’ were not, leaving a hole at the apex."""
    kern = font.kerning; groups = font.groups
    def side(glyph, first):
        prefix = 'public.kern1.' if first else 'public.kern2.'
        for gname, members in groups.items():
            if gname.startswith(prefix) and glyph in members:
                return gname
        return glyph
    added = {}
    for opener, closer in (('quotedblleft', 'quotedblright'), ('quoteleft', 'quoteright')):
        value = kern.get((side(opener, True), side('A', False)))
        if value is None:
            continue
        key = (side('A', True), side(closer, False))
        if key not in kern:
            kern[key] = value; added['|'.join(key)] = value
    return added


# --- bookkeeping ---------------------------------------------------------------

def follow_advances(font, before_widths):
    """Composites that carry a changed base's advance follow it."""
    changed = {n for n in font.keys() if font[n].width != before_widths[n]}
    followed = {}
    progress = True
    while progress:
        progress = False
        for g in font:
            if g.name in changed or g.contours or not g.components:
                continue
            base = g.components[0].baseGlyph
            if base in changed and before_widths[g.name] == before_widths[base]:
                g.width = font[base].width
                followed[g.name] = base; changed.add(g.name); progress = True
    return followed


def win_clearance(font):
    """Raise the Windows clipping ascent for the taller heavy dot stacks.

    Bold Ṥ and Ṧ stack the 150-unit dot above an acute or caron and reach
    1161; USE_TYPO_METRICS is set, so line spacing stays on the 953/−237
    typo metrics and only the clipping bound moves (1160 → 1170).
    """
    before = font.info.openTypeOS2WinAscent
    font.info.openTypeOS2WinAscent = 1170
    return [before, 1170]


def rename(font):
    for field in ('familyName', 'styleMapFamilyName', 'postscriptFontName', 'postscriptFullName',
                  'openTypeNamePreferredFamilyName', 'openTypeNameCompatibleFullName', 'openTypeNameUniqueID'):
        value = getattr(font.info, field, None)
        if isinstance(value, str):
            setattr(font.info, field, value.replace(OLD_FAMILY, NEW_FAMILY).replace(OLD_PREFIX, NEW_PREFIX).replace('0.006', '0.007'))
    font.info.versionMinor = 7
    font.info.openTypeNameDescription = (
        'Original upright and italic UFO masters for Latin, Vietnamese, Greek and Cyrillic; '
        'Original 07 returns the default upright l to a plain stem, gives the punctuation round, larger dots, '
        'round-headed commas and quotes, dash weight, tapered parentheses and fuller brackets, and smooths C and G. '
        'No third-party typeface outline is a build input.')
    font.lib['com.expose.sourceProvenance'] = (
        'Derived from the Original 06 UFO masters by scripts/fonts/exposure_original_v7/derive_from_06.py '
        '(plain default l, punctuation dots, commas and quotes, dashes, parentheses, brackets, C terminal, G join, '
        'A-quote kerning). No third-party font input.')


def derive(src, out, old04):
    before_hashes = {str(p.relative_to(src)): hashlib.sha256(p.read_bytes()).hexdigest()
                     for p in sorted(src.rglob('*')) if p.is_file()}
    fonts = {s: ufoLib2.Font.open(src / f'{OLD_PREFIX}-{s}.ufo') for s in STYLES}
    baseline = {s: copy.deepcopy(f) for s, f in fonts.items()}
    report = {'baseline_source_sha256': before_hashes, 'styles': {}}
    for style, font in fonts.items():
        heavy, italic = style in HEAVY, style.endswith('Italic')
        widths = {g.name: g.width for g in font}
        entry = {}
        if not italic:
            entry['plain_l'] = plain_l(font, ufoLib2.Font.open(old04 / f'ExposureSansOriginal04-{style}.ufo'))
        entry['dots'] = dots(font, heavy, italic)
        entry['restacked_marks'] = restack(font, {'uni0308': entry['dots']['uni0308']['dots'][0]['grow_y'],
                                                  'uni0307': entry['dots']['uni0307']['dots'][0]['grow_y']}, italic)
        entry['commas_and_quotes'] = commas(font, heavy, italic)
        entry['parentheses'] = parentheses(font, heavy, italic,
                                           baseline['Bold' if heavy else 'Regular'] if italic else None)
        entry['brackets'] = brackets(font, heavy, italic)
        entry['dashes'] = dashes(font, heavy, italic)
        entry['c_terminal'] = c_terminal(font, italic)
        entry['g_join'] = g_join(font, italic)
        entry['quote_kerning_added'] = quote_kerning(font)
        entry['advances_following_their_base'] = follow_advances(font, widths)
        entry['windows_clipping_ascent'] = win_clearance(font)
        report['styles'][style] = entry
    for style, font in fonts.items():
        geometry = lambda g: ([[(p.x, p.y, p.type) for p in c] for c in g],
                              [(c.baseGlyph, tuple(c.transformation)) for c in g.components],
                              [(a.name, a.x, a.y) for a in g.anchors], g.width)
        old = baseline[style]
        report['styles'][style]['changed_glyphs'] = sorted(n for n in font.keys() if geometry(font[n]) != geometry(old[n]))
        report['styles'][style]['kerning_pairs_added'] = sorted('|'.join(k) for k in font.kerning if k not in old.kerning)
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
    p.add_argument('--src', type=Path, default=ROOT / 'fonts/exposure-sans/original-06/sources')
    p.add_argument('--old04', type=Path, default=ROOT / 'fonts/exposure-sans/original-04/sources')
    p.add_argument('--out', type=Path, default=ROOT / 'fonts/exposure-sans/original-07/sources')
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    report = derive(a.src, a.out, a.old04)
    (a.out.parent / 'derivation-report.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    for style, entry in report['styles'].items():
        print(style, len(entry['changed_glyphs']), 'glyph records changed;', entry['kerning_pairs_added'], 'kerning pairs added')
    print('Derived 07 from preserved 06: plain l, punctuation, parentheses, brackets, dashes, C terminal, G join.')
