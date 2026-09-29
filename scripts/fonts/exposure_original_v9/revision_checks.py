#!/usr/bin/env python3
"""Audit the 08-to-09 source edit: every change belongs to a named 09 correction."""
# @ref LLP 0092#original-09-heavy-greek-diagonals-and-interface-forms — preserve all settled drawing outside the named corrections
import hashlib
import json
from pathlib import Path
import sys

from fontTools.pens.areaPen import AreaPen
import pathops
import ufoLib2

from build import ROOT, DEFAULT_OUT, PREFIX

sys.path.insert(0, str(Path(__file__).resolve().parent))
import derive_from_08 as d  # noqa: E402
from edge_offsets import width_between  # noqa: E402

OUTLINES_ALL = {'Lambda', 'uni0394', 'uni043C', 'j', 'uni0237', 'ij', 'gamma', 'cedilla', 'ogonek'}
OUTLINES_HEAVY = set(d.DIAGONALS) | set(d.GREEK_CURVES) | set(d.HEAVY_MARKS) | set(d.HORNS)
RECOMPOSED = {'uni0457', 'uni0407',  # ї Ї take the narrower Ukrainian dieresis
              'uni03A9'}  # Ω also maps U+2126 OHM SIGN


def geometry(g):
    return {'contours': [[(p.x, p.y, p.type) for p in c] for c in g],
            'components': [(c.baseGlyph, tuple(c.transformation)) for c in g.components],
            'anchors': [(a.name, a.x, a.y) for a in g.anchors], 'advance': g.width, 'unicodes': g.unicodes}


def depends_on(font, name, changed):
    """A composite may move only because a glyph it is built from moved."""
    g = font[name]
    return bool(g.components) and any(c.baseGlyph in changed or depends_on(font, c.baseGlyph, changed)
                                      for c in g.components)


def area(font, name):
    p = pathops.Path(); font[name].draw(p.getPen(glyphSet=font)); p.simplify(fix_winding=True)
    a = AreaPen(); p.draw(a); return abs(a.value)


def check():
    old_dir = ROOT / 'fonts/exposure-sans/original-08/sources'
    provenance = json.loads((DEFAULT_OUT / 'derivation-report.json').read_text())
    hashes = {str(p.relative_to(old_dir)): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted(old_dir.rglob('*')) if p.is_file()}
    assert hashes == provenance['baseline_source_sha256'], '08 source changed since derivation'
    report = {'status': 'PASS', 'baseline_source_files_preserved': len(hashes), 'styles': {}}
    fonts = {s: ufoLib2.Font.open(DEFAULT_OUT / 'sources' / f'{PREFIX}-{s}.ufo') for s in d.STYLES}
    olds = {s: ufoLib2.Font.open(old_dir / f'ExposureSansOriginal08-{s}.ufo') for s in d.STYLES}
    for style in d.STYLES:
        a, b = olds[style], fonts[style]
        heavy = style in d.HEAVY
        added = set(b.keys()) - set(a.keys())
        assert set(a.keys()) <= set(b.keys()), (style, 'glyph removed')
        changed = {n for n in a.keys() if geometry(a[n]) != geometry(b[n])}
        outlines = OUTLINES_ALL | (OUTLINES_HEAVY if heavy else set())
        unexplained = {n for n in changed if n not in outlines | RECOMPOSED and not depends_on(b, n, changed | added)}
        assert not unexplained, (style, 'unexpected source edit', sorted(unexplained))
        # kerning: 08's values stand, except j after the ogonek letters and fences
        keep_j = {(l, r) for l in d.J_KEEP_AFTER for r in d.J_LIKE}
        for pair, value in a.kerning.items():
            assert pair in b.kerning, (style, 'kerning pair removed', pair)
            assert b.kerning[pair] == value or pair in keep_j, (style, 'kerning value changed', pair)
        assert b.features.text.startswith(a.features.text.rstrip('\n')), (style, 'features rewritten')
        assert a.groups == b.groups
        entry = {'changed_glyph_records': len(changed), 'added_glyphs': sorted(added),
                 'kerning_pairs_added': len(set(b.kerning) - set(a.kerning)),
                 'other_glyph_geometry_unchanged': len(a) - len(changed)}
        # measured corrections (heavy upright master)
        if style == 'Bold':
            for name, strokes in d.DIAGONALS.items():
                widths = [width_between(b[name], e1, e2) for e1, e2, t in strokes]
                assert all(abs(w - t) <= 2 for w, (e1, e2, t) in zip(widths, strokes)), (name, widths)
            ratios = {n: round(area(b, n) / area(fonts['Regular'], n), 3) for n in d.GREEK_CURVES}
            assert all(r >= 1.40 for r in ratios.values()), ratios
            entry['greek_bold_regular_ink'] = ratios
        if not style.endswith('Italic'):
            # Λ and Δ legs no longer thicken toward the apex (A's taper)
            A = b['A'].contours[0].points
            a_foot = ((A[3].x - A[0].x) + (A[15].x - A[12].x)) / 2  # mean of A's two legs
            c = b['Lambda'].contours[0].points
            assert abs((c[3].x - c[0].x) - a_foot) <= 1 and abs((c[12].x - c[9].x) - a_foot) <= 1, (style, 'Lambda foot', a_foot)
            entry['lambda_crotch_y'] = c[6].y
            y = 267.5
            assert abs(d.stem_left(b, 'j', y) - d.stem_left(b, 'dotlessi', y)) <= 1, (style, 'j stem side')
        report['styles'][style] = entry
    (DEFAULT_OUT / 'revision-validation.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({s: v['changed_glyph_records'] for s, v in report['styles'].items()}))
    return report


if __name__ == '__main__':
    check()
