#!/usr/bin/env python3
"""One-time derivation of Original 05; the saved UFOs are authoritative.

Recurve heavy s/S and section, move capital side-carons above the L arm,
and draw a restrained default upright l foot. No third-party outline input.
"""
# @ref LLP 0092#original-05-curves-carons-and-lowercase-l — preserve quiet UI texture while resolving three recurring details
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
from pathlib import Path

from fontTools.designspaceLib import DesignSpaceDocument
from fontTools.misc.bezierTools import splitCubicAtT
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.boundsPen import BoundsPen
import ufoLib2

ROOT = Path(__file__).resolve().parents[3]
OLD_PREFIX, NEW_PREFIX = 'ExposureSansOriginal04', 'ExposureSansOriginal05'
OLD_FAMILY, NEW_FAMILY = 'Exposure Sans Original 04', 'Exposure Sans Original 05'
STYLES = ('Regular', 'Bold', 'Italic', 'BoldItalic')


def measure(font, name):
    p = BoundsPen(font); font[name].draw(p)
    a = AreaPen(font); font[name].draw(a)
    return {'advance': font[name].width, 'bounds': p.bounds, 'ink_area': round(abs(a.value), 3)}


def arc(contour, first, last, cubic, cuts):
    """Replace a curved span with exact subdivisions of one clean cubic.

    Keep the existing contour structure so the untouched Regular master
    remains compatible. Cuts follow the old landmarks, avoiding point slides
    from a short quarter-round into the spine at intermediate weights.
    """
    indices = list(range(first, last + 1)) if last >= first else list(range(first, len(contour))) + list(range(last + 1))
    segments = splitCubicAtT(*cubic, *cuts)
    points = [segments[0][0]] + [p for segment in segments for p in segment[1:]]
    assert len(indices) == len(points), (first, last, len(indices), len(points))
    for i, (x, y) in zip(indices, points):
        contour[i].x, contour[i].y = round(x), round(y)


def heavy_curves(font):
    c = font['s'].contours[0]
    arc(c, 21, 42, [(354, 160), (354, 117), (314, 96), (266, 96)], [.10, .18, .32, .48, .66, .85])
    c[67].x, c[67].y = 234, 331
    c[68].x, c[68].y = 207, 354
    arc(c, 69, 90, [(207, 389), (207, 422), (245, 439), (284, 439)], [.25, .4, .44, .63, .77, .97])
    c = font['S'].contours[0]
    arc(c, 24, 30, [(487, 177), (487, 122), (418, 92), (345, 92)], [.927])
    arc(c, 60, 66, [(226, 535), (226, 592), (282, 618), (359, 618)], [.964])

    # These joined cedilla forms retain their own contours, rather than a
    # component. Recurve the same pockets in that topology too.
    c = font['scedilla'].contours[0]
    arc(c, 21, 42, [(347, 160), (347, 117), (307, 96), (259, 96)], [.10, .18, .32, .48, .66, .85])
    c[112].x, c[112].y = 222, 334
    c[113].x, c[113].y = 200, 354
    arc(c, 114, 135, [(200, 389), (200, 422), (238, 439), (278, 439)], [.17, .31, .4, .57, .72, .99])
    c = font['Scedilla'].contours[0]
    arc(c, 24, 30, [(470, 177), (470, 122), (401, 92), (328, 92)], [.927])
    arc(c, 105, 111, [(209, 535), (209, 592), (265, 618), (342, 618)], [.987])

    # The section sign had the same squared pocket construction, plus
    # tiny reversals in the heavy counter. Keep its central opening generous.
    c, hole = font['section'].contours
    arc(c, 27, 30, [(342, 22), (380, 5), (400, -18), (400, -61)], [])
    arc(c, 30, 42, [(400, -61), (400, -110), (340, -136), (262, -135)], [.12, .17, .85])
    arc(c, 81, 84, [(263, 502), (224, 518), (203, 540), (203, 578)], [])
    arc(c, 84, 105, [(203, 578), (203, 604), (231, 616), (274, 616)], [.16, .29, .36, .54, .69, .98])
    arc(hole, 0, 6, [(310, 128), (240, 145), (199, 189), (199, 243)], [.98])
    arc(hole, 6, 15, [(199, 243), (199, 314), (225, 361), (269, 350)], [.15, .93])
    arc(hole, 15, 21, [(269, 350), (337, 328), (379, 306), (379, 260)], [.97])
    arc(hole, 21, 0, [(379, 260), (379, 204), (359, 164), (310, 128)], [.15, .85, .95])


def transfer_deltas(before, after, target, names):
    """Carry the focused upright changes through the existing 10° italic.

    These five bodies were slanted counterparts in 04. Applying deltas in
    its slanted coordinates retains its existing position and rounding.
    """
    shear = math.tan(math.radians(10))
    for name in names:
        if not target[name].contours:
            # Italic cedillas are composed from the body and accent and
            # already inherit the revised S/s automatically.
            continue
        assert [len(c) for c in before[name]] == [len(c) for c in target[name]], name
        for old, new, dest in zip(before[name], after[name], target[name]):
            for p, q, r in zip(old, new, dest):
                dx, dy = q.x - p.x, q.y - p.y
                r.x += round(dx + shear * dy); r.y += dy


def foot(g, bold, slash=False):
    """A short curved return, smaller and calmer than the existing ss01 l."""
    left, right = (75, 219) if bold else (82, 168)
    low, high, top = (146, 145, 96) if bold else (126, 115, 64)
    old = copy.deepcopy(g.contours[0]) if slash else None
    g.clearContours(); pen = g.getPen()
    # Build in one direction with explicit matching segments in both masters.
    pen.moveTo((left, old[33].y if slash else 734))
    pen.lineTo((left, low))
    pen.curveTo((left, 39), (left + 42, -8), (right + 30, -8))
    pen.curveTo((right + 43, -8), (right + 53, -7), (right + 64, -5))
    pen.lineTo((right + 64, top))
    pen.curveTo((right + 45, top - 4), (right + 25, top - 4), (right + 14, top + 4))
    pen.curveTo((right + 4, top + 11), (right, high - 28), (right, high))
    if slash:
        pen.lineTo((old[6].x, old[6].y))
        for end in range(9, 34, 3):
            pen.curveTo(*[(old[i].x, old[i].y) for i in range(end - 2, end + 1)])
    else:
        pen.lineTo((right, 734))
        pen.lineTo((left, 734))
    pen.closePath()
    g.width = 330 if bold else 282


def upright_l(font, bold):
    old_width = font['l'].width
    foot(font['l'], bold)
    delta = font['l'].width - old_width
    # Flattened local forms use exactly the same new body; their detached
    # marks stay over/under the stem. The side-caron already controls width.
    for name in ('lcaron', 'uni013C', 'ldot'):
        g = font[name]; accents = copy.deepcopy(g.contours[1:])
        g.clearContours()
        for c in font['l'].contours: g.appendContour(copy.deepcopy(c))
        for c in accents:
            if name == 'ldot':
                for p in c: p.x += round(delta / 2)
            g.appendContour(c)
        if name != 'lcaron': g.width += delta
    foot(font['lslash'], bold, slash=True)
    changed = {'l': delta, 'uni013C': delta, 'ldot': delta, 'lslash': delta}
    # Recursive inherited widths include lacute, dotted l and dotted+macron l.
    for _ in range(4):
        for g in font:
            if g.name in changed: continue
            base = next((c.baseGlyph for c in g.components if c.baseGlyph in changed), None)
            if base:
                g.width += changed[base]; changed[g.name] = changed[base]
    return changed


def capital_caron(font, bold, italic):
    g = font['Lcaron']; before = measure(font, 'Lcaron')
    # 44 / 47 units between the stem and the small mark at its bottom.
    # Both marks fit comfortably in the white space above L's horizontal arm.
    dx = -322 if bold else -347
    if italic:
        mark = font['Lcaron.accent']
        for c in mark:
            for p in c: p.x += dx
    else:
        for p in g.contours[1]: p.x += dx
        g.anchors = copy.deepcopy(font['L'].anchors)
    g.width = font['L'].width
    return {'shift_x': dx, 'before': before, 'after': measure(font, 'Lcaron')}


def rename(font):
    for field in ('familyName', 'styleMapFamilyName', 'postscriptFontName', 'postscriptFullName',
                  'openTypeNamePreferredFamilyName', 'openTypeNameCompatibleFullName', 'openTypeNameUniqueID'):
        value = getattr(font.info, field, None)
        if isinstance(value, str): setattr(font.info, field, value.replace(OLD_FAMILY, NEW_FAMILY).replace(OLD_PREFIX, NEW_PREFIX).replace('0.004', '0.005'))
    font.info.versionMinor = 5
    font.info.openTypeNameDescription = ('Original upright and italic UFO masters for Latin, Vietnamese, Greek and Cyrillic; '
        'Original 05 smooths heavy s/S and section pockets, insets the capital L caron, and adds a restrained default upright l foot. '
        'No third-party typeface outline is a build input.')
    font.lib['com.expose.sourceProvenance'] = (
        'Derived from the Original 04 UFO masters by scripts/fonts/exposure_original_v5/derive_from_04.py '
        '(smooth heavy s/S and section pockets, inset capital L caron, restrained default upright l foot). '
        'No third-party font input.')


def derive(src, out):
    before_hashes = {str(p.relative_to(src)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(src.rglob('*')) if p.is_file()}
    fonts = {s: ufoLib2.Font.open(src / f'{OLD_PREFIX}-{s}.ufo') for s in STYLES}
    before = copy.deepcopy(fonts['Bold'])
    names = ('s', 'S', 'scedilla', 'Scedilla', 'section')
    report = {'baseline_source_sha256': before_hashes, 'curves': {}, 'capital_caron': {}, 'upright_l_width_deltas': {}}
    for s in ('Bold', 'BoldItalic'):
        report['curves'][s] = {n: {'before': measure(fonts[s], n)} for n in names}
    heavy_curves(fonts['Bold'])
    transfer_deltas(before, fonts['Bold'], fonts['BoldItalic'], names)
    for s in ('Bold', 'BoldItalic'):
        for n in names: report['curves'][s][n]['after'] = measure(fonts[s], n)
    for style, f in fonts.items():
        bold, italic = style.startswith('Bold'), style.endswith('Italic')
        if not italic: report['upright_l_width_deltas'][style] = upright_l(f, bold)
        report['capital_caron'][style] = capital_caron(f, bold, italic)
        rename(f); f.save(out / f'{NEW_PREFIX}-{style}.ufo', overwrite=True)
    for suffix in ('', '-Italic'):
        ds = DesignSpaceDocument.fromfile(src / f'{OLD_PREFIX}{suffix}.designspace')
        for node in [*ds.sources, *ds.instances]:
            node.path = None
            if node.filename: node.filename = node.filename.replace(OLD_PREFIX, NEW_PREFIX)
            if node.familyName: node.familyName = NEW_FAMILY
            if getattr(node, 'postScriptFontName', None): node.postScriptFontName = node.postScriptFontName.replace(OLD_PREFIX, NEW_PREFIX)
        ds.write(out / f'{NEW_PREFIX}{suffix}.designspace')
    assert before_hashes == {str(p.relative_to(src)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(src.rglob('*')) if p.is_file()}
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--src', type=Path, default=ROOT / 'fonts/exposure-sans/original-04/sources')
    p.add_argument('--out', type=Path, default=ROOT / 'fonts/exposure-sans/original-05/sources')
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    report = derive(a.src, a.out)
    (a.out.parent / 'derivation-report.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print('Derived 05 from preserved 04: smooth heavy pockets, inset capital caron, footed default upright l.')
