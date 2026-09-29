#!/usr/bin/env python3
"""One-time derivation of Original 10; the saved UFOs are authoritative.

Original 09 deferred two characters because each needed a drawing of its own,
not a construction from other letters:

- the capital sharp s ẞ (U+1E9E), which German orthography has allowed in
  capitals since 2017 ("STRAẞE", "GROẞ");
- the Indian rupee sign ₹ (U+20B9).

10 draws both in the Regular and Bold masters from the family's own
measurements: stems, horizontals, bowls, bars, diagonals and joins. Every
segment is a cubic, as in the rest of the sources, and the two masters share
one point structure. The italics take the exact 10° shear, as 09's italics
do for every edited glyph. Every other glyph, kerning pair and feature stays
09's. No third-party outline is an input.
"""
# @ref LLP 0092#original-10-capital-sharp-s-and-rupee — what 10 adds, and why these proportions
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
from pathlib import Path

from fontTools.designspaceLib import DesignSpaceDocument
import ufoLib2

ROOT = Path(__file__).resolve().parents[3]
OLD_PREFIX, NEW_PREFIX = 'ExposureSansOriginal09', 'ExposureSansOriginal10'
OLD_FAMILY, NEW_FAMILY = 'Exposure Sans Original 09', 'Exposure Sans Original 10'
STYLES = ('Regular', 'Bold', 'Italic', 'BoldItalic')
SLANT = math.tan(math.radians(10))
ITALIC_OFFSET = -44  # 09's italics: x = x_upright + y·tan 10° − 44
SKIP_EXPORT = ['hryvnia.bars', 'lira.bars', 'ruble.bar']  # 09's construction parts
NEW_GLYPHS = {'uni1E9E': 0x1E9E, 'uni20B9': 0x20B9}


# --- contour writing ---------------------------------------------------------

class Contour:
    """A closed contour of cubic segments. Straight segments carry their
    handles at thirds, as every straight segment in these sources does."""

    def __init__(self, start):
        self.start = self.cur = start
        self.segments = []

    def line(self, p):
        a = self.cur
        self.segments.append(((a[0] + (p[0] - a[0]) / 3, a[1] + (p[1] - a[1]) / 3),
                              (a[0] + 2 * (p[0] - a[0]) / 3, a[1] + 2 * (p[1] - a[1]) / 3), p, 'line'))
        self.cur = p
        return self

    def curve(self, h1, h2, p):
        self.segments.append((h1, h2, p, 'curve'))
        self.cur = p
        return self

    def points(self):
        """UFO points (x, y, type, smooth), starting on the start point.

        A point is smooth when its handles are collinear through it (a corner
        between two straight segments never is)."""
        if math.dist(self.cur, self.start) > 1e-6:
            self.line(self.start)
        out = []
        for i, (h1, h2, p, kind) in enumerate(self.segments):
            nxt = self.segments[(i + 1) % len(self.segments)]
            tin = (p[0] - h2[0], p[1] - h2[1]); tout = (nxt[0][0] - p[0], nxt[0][1] - p[1])
            li, lo = math.hypot(*tin), math.hypot(*tout)
            smooth = (li > 1e-6 and lo > 1e-6 and not (kind == 'line' and nxt[3] == 'line')
                      and abs(tin[0] * tout[1] - tin[1] * tout[0]) / (li * lo) < .02
                      and tin[0] * tout[0] + tin[1] * tout[1] > 0)
            out += [(h1, None, False), (h2, None, False), (p, 'curve', smooth)]
        out = out[-1:] + out[:-1]
        return [(round(x), round(y), t, s) for (x, y), t, s in out]


def _lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def split_at_y(p0, p1, p2, p3, y):
    """Split a cubic that is monotonic in y where it crosses y."""
    def Y(t):
        return (1 - t) ** 3 * p0[1] + 3 * (1 - t) ** 2 * t * p1[1] + 3 * (1 - t) * t * t * p2[1] + t ** 3 * p3[1]
    lo, hi, rising = 0.0, 1.0, p3[1] > p0[1]
    for _ in range(80):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if (Y(m) < y) == rising else (lo, m)
    t = (lo + hi) / 2
    a, b, c = _lerp(p0, p1, t), _lerp(p1, p2, t), _lerp(p2, p3, t)
    d, e = _lerp(a, b, t), _lerp(b, c, t)
    f = _lerp(d, e, t)
    return (p0, a, d, f), (f, e, c, p3)


def _reverse(segment):
    return segment[::-1]


# --- ẞ -----------------------------------------------------------------------

# The capital sharp s takes the form German type has settled on: B's stem
# rising into a round shoulder, a flat top at the cap height, and at the
# top-right a diagonal (joined like Z's and 7's, with a vertical end the
# bar's height) running down to a lower bowl. The bowl joins the diagonal the
# way the lowercase ß's lower bowl joins its upper one: a short vertical cut
# on the inside and a notch outside. It ends in ß's vertical terminal, held
# clear of the stem. The shoulder thickens from the bar (73 / 104) to the stem
# (86 / 144); the diagonal is Z's weight.
SHARP_S = {
    'Regular': dict(stem_left=76, stem=86, bar=73, shoulder=(215, 235), shoulder_inside=(135, 165),
                    handle=.60, handle_inside=.66, corner=588, diagonal=88, angle=56,
                    notch=398, cut=76, cut_bottom=324, right=630, widest=192, side=88,
                    bottom_inside=62, bottom_x=400, bottom_inside_x=392,
                    terminal=258, terminal_bottom=4, terminal_top=79, notch_tangent=17, rsb=40),
    'Bold': dict(stem_left=65, stem=144, bar=104, shoulder=(230, 250), shoulder_inside=(112, 150),
                 handle=.60, handle_inside=.68, corner=606, diagonal=122, angle=55,
                 notch=398, cut=98, cut_bottom=300, right=662, widest=192, side=144,
                 bottom_inside=93, bottom_x=420, bottom_inside_x=405,
                 terminal=262, terminal_bottom=4, terminal_top=108, notch_tangent=17, rsb=36),
}


def sharp_s(style):
    """Width, one contour and the construction measurements of ẞ."""
    P = SHARP_S[style]
    left, stem_right, top = P['stem_left'], P['stem_left'] + P['stem'], 710
    under = top - P['bar']
    angle = math.radians(P['angle'])
    across = P['diagonal'] / math.sin(angle)  # the diagonal's width along the bar's underside
    corner = P['corner']

    def outside(y):  # the diagonal's lower-right edge
        return corner - (under - y) / math.tan(angle)

    notch = (outside(P['notch']), P['notch'])
    cut_top_y = P['cut_bottom'] + P['cut']
    cut_top = (corner - across - (under - cut_top_y) / math.tan(angle), cut_top_y)
    cut_bottom = (cut_top[0], P['cut_bottom'])
    sdx, sdy = P['shoulder']; idx, idy = P['shoulder_inside']
    c = Contour((left, 0))
    c.line((stem_right, 0)).line((stem_right, under - idy))
    k = P['handle_inside']
    c.curve((stem_right, under - idy + k * idy), (stem_right + idx - k * idx, under), (stem_right + idx, under))
    c.line((corner - across, under)).line(cut_top).line(cut_bottom)
    # the bowl, inside: from the cut, round the right side, back along the bottom to the terminal
    inside_right = (P['right'] - P['side'], P['widest'])
    inside_bottom = (P['bottom_inside_x'], P['bottom_inside'])
    terminal_top = (P['terminal'], P['terminal_top']); terminal_bottom = (P['terminal'], P['terminal_bottom'])
    c.curve((cut_bottom[0] + .62 * (inside_right[0] - cut_bottom[0]), cut_bottom[1]),
            (inside_right[0], inside_right[1] + .60 * (cut_bottom[1] - inside_right[1])), inside_right)
    c.curve((inside_right[0], inside_right[1] - .58 * (inside_right[1] - inside_bottom[1])),
            (inside_bottom[0] + .60 * (inside_right[0] - inside_bottom[0]), inside_bottom[1]), inside_bottom)
    c.curve((inside_bottom[0] - .45 * (inside_bottom[0] - terminal_top[0]), inside_bottom[1]),
            (terminal_top[0] + .35 * (inside_bottom[0] - terminal_top[0]),
             terminal_top[1] - .2 * (terminal_top[1] - inside_bottom[1])), terminal_top)
    c.line(terminal_bottom)
    # outside: the bottom, the widest point, and up to the notch under the diagonal
    bottom = (P['bottom_x'], -12); widest = (P['right'], P['widest'])
    c.curve((terminal_bottom[0] + .35 * (bottom[0] - terminal_bottom[0]),
             terminal_bottom[1] - .6 * (terminal_bottom[1] - bottom[1])),
            (bottom[0] - .45 * (bottom[0] - terminal_bottom[0]), bottom[1]), bottom)
    c.curve((bottom[0] + .56 * (widest[0] - bottom[0]), bottom[1]),
            (widest[0], widest[1] - .56 * (widest[1] - bottom[1])), widest)
    tangent = math.radians(P['notch_tangent'])
    reach = .55 * math.dist(widest, notch)
    c.curve((widest[0], widest[1] + .55 * (notch[1] - widest[1])),
            (notch[0] + reach * math.cos(tangent), notch[1] - reach * math.sin(tangent)), notch)
    c.line((corner, under)).line((corner, top)).line((left + sdx, top))
    k = P['handle']
    c.curve((left + sdx - k * sdx, top), (left, top - sdy + k * sdy), (left, top - sdy))
    width = round(P['right'] + P['rsb'])
    measures = {'notch': [round(v) for v in notch], 'cut': [round(cut_top[0]), round(cut_bottom[1]), round(cut_top[1])],
                'diagonal_across_bar': round(across, 1), 'terminal_to_stem': P['terminal'] - stem_right}
    return width, [c.points()], measures


# --- ₹ -----------------------------------------------------------------------

# The rupee sign: the top line; a stemless bowl hanging from it, drawn at P's
# proportions and weights (73 / 104 horizontals, 86 / 144 at the side); the
# second line crossing the bowl; and a leg from the bowl's closing stroke to
# the baseline at R's leg weight. The two lines are the family's currency
# bars (€ and ¥: 56 / 80). The second line sits where the three left-hand
# stroke ends (bowl top, line, bowl bottom) are evenly spaced.
RUPEE = {
    'Regular': dict(left=52, bar=56, stroke=73, side=86, bowl_bottom=285, bowl=395, bars=478,
                    handles=(.64, .61), handles_inside=(.68, .69), leg=80, angle=47, rsb=44),
    'Bold': dict(left=46, bar=80, stroke=104, side=144, bowl_bottom=254, bowl=420, bars=505,
                 handles=(.64, .61), handles_inside=(.70, .70), leg=126, angle=47, rsb=40),
}


def rupee(style):
    """Width, one contour and the construction measurements of ₹."""
    P = RUPEE[style]
    left, top = P['left'], 710
    under = top - P['bar']
    inner_top = top - P['stroke']
    bowl_bottom = P['bowl_bottom']; inner_bottom = bowl_bottom + P['stroke']
    line_bottom = (inner_top - P['bar'] + inner_bottom) / 2; line_top = line_bottom + P['bar']
    outer_right = left + P['bowl']; inner_right = outer_right - P['side']; bars_right = left + P['bars']
    middle = (top + bowl_bottom) / 2
    k1, k2 = P['handles']; j1, j2 = P['handles_inside']
    # P's bowl corner is 251 wide for 226 high outside, 187 for 153 inside
    oy = top - middle; ox = oy * 251 / 226; outer_start = outer_right - ox
    upper = ((outer_start, top), (outer_start + k1 * ox, top), (outer_right, middle + k2 * oy), (outer_right, middle))
    lower = ((outer_right, middle), (outer_right, middle - k2 * oy), (outer_start + k1 * ox, bowl_bottom), (outer_start, bowl_bottom))
    iy = inner_top - middle; ix = iy * 187 / 153; inner_start = inner_right - ix
    upper_in = ((inner_start, inner_top), (inner_start + j1 * ix, inner_top), (inner_right, middle + j2 * iy), (inner_right, middle))
    lower_in = ((inner_right, middle), (inner_right, middle - j2 * iy), (inner_start + j1 * ix, inner_bottom), (inner_start, inner_bottom))
    _, visible = split_at_y(*upper, under)               # the part below the top line
    outer_upper, _ = split_at_y(*visible, line_top)      # ... down to the second line
    _, outer_lower = split_at_y(*lower, line_bottom)
    inner_upper, _ = split_at_y(*upper_in, line_top)
    _, inner_lower = split_at_y(*lower_in, line_bottom)
    angle = math.radians(P['angle']); across = P['leg'] / math.sin(angle)
    foot = left + bowl_bottom / math.tan(angle)
    c = Contour((left, top))
    c.line((left, inner_top)).line((inner_start, inner_top))
    c.curve(*inner_upper[1:])
    c.line((left, line_top)).line((left, line_bottom)).line(inner_lower[0])
    c.curve(*inner_lower[1:])
    c.line((left, inner_bottom)).line((left, bowl_bottom))
    c.line((foot, 0)).line((foot + across, 0)).line((left + across, bowl_bottom)).line((outer_start, bowl_bottom))
    c.curve(*_reverse(outer_lower)[1:])
    c.line((bars_right, line_bottom)).line((bars_right, line_top)).line(outer_upper[3])
    c.curve(*_reverse(outer_upper)[1:])
    c.line((bars_right, under)).line((bars_right, top))
    width = round(bars_right + P['rsb'])
    measures = {'second_line': [round(line_bottom), round(line_top)], 'left_gaps': round(inner_top - line_top),
                'foot': [round(foot), round(foot + across)], 'notch_under_top_line': [round(visible[0][0]), round(under)]}
    return width, [c.points()], measures


# --- masters -----------------------------------------------------------------

def put_glyph(font, name, unicode, width, contours, anchors=True):
    g = font.newGlyph(name)
    g.width = width
    g.unicodes = [unicode]
    pen = g.getPointPen()
    for points in contours:
        pen.beginPath()
        for x, y, kind, smooth in points:
            pen.addPoint((x, y), segmentType=kind, smooth=smooth)
        pen.endPath()
    if anchors:
        # the family's letter anchors: centred on the advance, 55 above the
        # cap height, and the ogonek at 0.69 of the advance
        for anchor, x, y in (('top', width / 2, 765), ('bottom', width / 2, 0), ('ogonek', .69 * width, 0)):
            g.appendAnchor({'name': anchor, 'x': round(x), 'y': y})
    return g


def shear(upright, italic, names):
    for name in names:
        g = upright[name]
        it = italic.newGlyph(name)
        it.width = g.width
        it.unicodes = list(g.unicodes)
        for contour in g.contours:
            nc = copy.deepcopy(contour)
            for p in nc.points:
                p.x = round(p.x + p.y * SLANT + ITALIC_OFFSET)
            it.appendContour(nc)
        for a in g.anchors:
            it.appendAnchor({'name': a.name, 'x': round(a.x + a.y * SLANT + ITALIC_OFFSET), 'y': a.y})


def rename(font):
    for field in ('familyName', 'styleMapFamilyName', 'postscriptFontName', 'postscriptFullName',
                  'openTypeNamePreferredFamilyName', 'openTypeNameCompatibleFullName', 'openTypeNameUniqueID'):
        value = getattr(font.info, field, None)
        if isinstance(value, str):
            setattr(font.info, field, value.replace(OLD_FAMILY, NEW_FAMILY).replace(OLD_PREFIX, NEW_PREFIX).replace('0.009', '0.010'))
    font.info.versionMinor = 10
    font.info.openTypeNameDescription = (
        'Original upright and italic UFO masters for Latin, Vietnamese, Greek and Cyrillic; '
        'Original 10 adds drawn capital sharp s and rupee sign to 09. '
        'No third-party typeface outline is a build input.')
    font.lib['com.expose.sourceProvenance'] = (
        'Derived from the Original 09 UFO masters by scripts/fonts/exposure_original_v10/derive_from_09.py. '
        'No third-party font input.')


def derive(src, out):
    before = {str(p.relative_to(src)): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted(src.rglob('*')) if p.is_file()}
    fonts = {s: ufoLib2.Font.open(src / f'{OLD_PREFIX}-{s}.ufo') for s in STYLES}
    report = {'baseline_source_sha256': before, 'styles': {s: {} for s in STYLES}}
    for style in ('Regular', 'Bold'):
        font = fonts[style]
        assert not set(NEW_GLYPHS) & set(font.keys())
        width, contours, measures = sharp_s(style)
        put_glyph(font, 'uni1E9E', NEW_GLYPHS['uni1E9E'], width, contours)
        report['styles'][style]['uni1E9E'] = {'advance': width, **measures}
        width, contours, measures = rupee(style)
        put_glyph(font, 'uni20B9', NEW_GLYPHS['uni20B9'], width, contours, anchors=False)
        report['styles'][style]['uni20B9'] = {'advance': width, **measures}
    for italic, upright in (('Italic', 'Regular'), ('BoldItalic', 'Bold')):
        shear(fonts[upright], fonts[italic], NEW_GLYPHS)
        report['styles'][italic]['sheared_from'] = upright
    for style, font in fonts.items():
        font.glyphOrder = list(font.glyphOrder) + list(NEW_GLYPHS)
        font.lib['public.skipExportGlyphs'] = SKIP_EXPORT
        rename(font)
        font.save(out / f'{NEW_PREFIX}-{style}.ufo', overwrite=True)
        report['styles'][style]['added_glyphs'] = list(NEW_GLYPHS)
    for suffix in ('', '-Italic'):
        ds = DesignSpaceDocument.fromfile(src / f'{OLD_PREFIX}{suffix}.designspace')
        for node in [*ds.sources, *ds.instances]:
            node.path = None
            if node.filename: node.filename = node.filename.replace(OLD_PREFIX, NEW_PREFIX)
            if node.familyName: node.familyName = NEW_FAMILY
            if getattr(node, 'postScriptFontName', None):
                node.postScriptFontName = node.postScriptFontName.replace(OLD_PREFIX, NEW_PREFIX)
        ds.lib['public.skipExportGlyphs'] = SKIP_EXPORT
        ds.write(out / f'{NEW_PREFIX}{suffix}.designspace')
    assert before == {str(p.relative_to(src)): hashlib.sha256(p.read_bytes()).hexdigest()
                      for p in sorted(src.rglob('*')) if p.is_file()}, '09 sources changed'
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--src', type=Path, default=ROOT / 'fonts/exposure-sans/original-09/sources')
    p.add_argument('--out', type=Path, default=ROOT / 'fonts/exposure-sans/original-10/sources')
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    report = derive(a.src, a.out)
    (a.out.parent / 'derivation-report.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({s: {k: v for k, v in e.items() if k != 'added_glyphs'} for s, e in report['styles'].items()}, indent=1))
    print('Derived 10 from preserved 09.')
