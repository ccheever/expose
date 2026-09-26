#!/usr/bin/env python3
"""One-time derivation of Original 08; the saved UFOs are authoritative.

The owner asked for the footed default l back after seeing Original 07's
plain one. 08 is 07 with the upright l family
restored from Original 06 (the 05 foot on n's stem sidebearings). The
Catalan ŀ keeps 07's larger round dot, placed where 06 put its dot. Every
other glyph, the kerning, groups and features are 07's. No third-party
outline input.
"""
# @ref LLP 0092#original-08-the-footed-l-returns — owner preference restores the 05 foot as the default
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path

from fontTools.designspaceLib import DesignSpaceDocument
from fontTools.pens.boundsPen import BoundsPen
import ufoLib2

ROOT = Path(__file__).resolve().parents[3]
OLD_PREFIX, NEW_PREFIX = 'ExposureSansOriginal07', 'ExposureSansOriginal08'
OLD_FAMILY, NEW_FAMILY = 'Exposure Sans Original 07', 'Exposure Sans Original 08'
STYLES = ('Regular', 'Bold', 'Italic', 'BoldItalic')
UPRIGHT = ('Regular', 'Bold')
# The footed body and its side-caron, dotted, slashed and comma-accent forms.
L_FAMILY = ('l', 'lcaron', 'ldot', 'lslash', 'uni013C')
# Composites that carry l's advance.
FOLLOWERS = ('lacute', 'uni1E37', 'uni1E39')
# 07's punctuation dot, which ŀ keeps (Regular, Bold).
PUNCT_DOT = {'Regular': 112, 'Bold': 158}


def bounds(font, name):
    pen = BoundsPen(font); font[name].draw(pen); return pen.bounds


def measure(font, name):
    b = bounds(font, name); g = font[name]
    return {'advance': g.width, 'bounds': [round(v) for v in b] if b else None}


def resize_dot_keep_left(contour, size):
    """Scale a round dot to `size`, keeping its left edge and centre height."""
    xs = [p.x for p in contour]; ys = [p.y for p in contour]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    cy = (y0 + y1) / 2
    for p in contour:
        p.x = round(x0 + (p.x - x0) * size / (x1 - x0))
        p.y = round(cy - size / 2 + (p.y - y0) * size / (y1 - y0))
    return size - (x1 - x0)


def footed_l(font, old06, style):
    report = {}
    for name in L_FAMILY:
        before = measure(font, name)
        source = old06[name]; g = font[name]
        g.clearContours()
        for c in source.contours:
            g.appendContour(copy.deepcopy(c))
        g.width = source.width
        g.anchors = copy.deepcopy(source.anchors)
        report[name] = {'before': before, 'after': measure(font, name)}
    # ŀ: 06's position for the dot, 07's size.
    grow = resize_dot_keep_left(font['ldot'].contours[1], PUNCT_DOT[style])
    font['ldot'].width += round(grow)
    report['ldot']['after'] = measure(font, 'ldot')
    report['ldot']['dot'] = PUNCT_DOT[style]
    for name in FOLLOWERS:
        before = measure(font, name)
        font[name].width = font['l'].width
        report[name] = {'before': before, 'after': measure(font, name)}
    return report


def rename(font):
    for field in ('familyName', 'styleMapFamilyName', 'postscriptFontName', 'postscriptFullName',
                  'openTypeNamePreferredFamilyName', 'openTypeNameCompatibleFullName', 'openTypeNameUniqueID'):
        value = getattr(font.info, field, None)
        if isinstance(value, str):
            setattr(font.info, field, value.replace(OLD_FAMILY, NEW_FAMILY).replace(OLD_PREFIX, NEW_PREFIX).replace('0.007', '0.008'))
    font.info.versionMinor = 8
    font.info.openTypeNameDescription = (
        'Original upright and italic UFO masters for Latin, Vietnamese, Greek and Cyrillic; '
        'Original 08 keeps 07\'s round, fuller punctuation, tapered parentheses and smooth C and G, '
        'and brings back the footed default l. No third-party typeface outline is a build input.')
    font.lib['com.expose.sourceProvenance'] = (
        'Derived from the Original 07 UFO masters by scripts/fonts/exposure_original_v8/derive_from_07.py '
        '(the upright l family restored from Original 06). No third-party font input.')


def derive(src, out, old06):
    before_hashes = {str(p.relative_to(src)): hashlib.sha256(p.read_bytes()).hexdigest()
                     for p in sorted(src.rglob('*')) if p.is_file()}
    fonts = {s: ufoLib2.Font.open(src / f'{OLD_PREFIX}-{s}.ufo') for s in STYLES}
    baseline = {s: copy.deepcopy(f) for s, f in fonts.items()}
    report = {'baseline_source_sha256': before_hashes, 'styles': {}}
    for style, font in fonts.items():
        entry = {}
        if style in UPRIGHT:
            entry['footed_l'] = footed_l(font, ufoLib2.Font.open(old06 / f'ExposureSansOriginal06-{style}.ufo'), style)
        report['styles'][style] = entry
    for style, font in fonts.items():
        geometry = lambda g: ([[(p.x, p.y, p.type) for p in c] for c in g],
                              [(c.baseGlyph, tuple(c.transformation)) for c in g.components],
                              [(a.name, a.x, a.y) for a in g.anchors], g.width)
        old = baseline[style]
        report['styles'][style]['changed_glyphs'] = sorted(n for n in font.keys() if geometry(font[n]) != geometry(old[n]))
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
    p.add_argument('--src', type=Path, default=ROOT / 'fonts/exposure-sans/original-07/sources')
    p.add_argument('--old06', type=Path, default=ROOT / 'fonts/exposure-sans/original-06/sources')
    p.add_argument('--out', type=Path, default=ROOT / 'fonts/exposure-sans/original-08/sources')
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    report = derive(a.src, a.out, a.old06)
    (a.out.parent / 'derivation-report.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    for style, entry in report['styles'].items():
        print(style, len(entry['changed_glyphs']), 'glyph records changed:', ' '.join(entry['changed_glyphs']))
    print('Derived 08 from preserved 07: the footed default l returns.')
