#!/usr/bin/env python3
"""Audit the 09-to-10 source edit: two drawn glyphs are added and nothing else changes."""
# @ref LLP 0092#original-10-capital-sharp-s-and-rupee — preserve all of 09 outside the two additions
import hashlib
import json
import math
from pathlib import Path
import sys

import attr
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.basePen import BasePen
import ufoLib2

from build import ROOT, DEFAULT_OUT, PREFIX

sys.path.insert(0, str(Path(__file__).resolve().parent))
import derive_from_09 as d  # noqa: E402

NAME_FIELDS = {'familyName', 'styleMapFamilyName', 'postscriptFontName', 'postscriptFullName',
               'openTypeNamePreferredFamilyName', 'openTypeNameCompatibleFullName', 'openTypeNameUniqueID',
               'openTypeNameDescription', 'versionMinor'}


def geometry(g):
    return {'contours': [[(p.x, p.y, p.type, p.smooth) for p in c] for c in g],
            'components': [(c.baseGlyph, tuple(c.transformation)) for c in g.components],
            'anchors': [(a.name, a.x, a.y) for a in g.anchors], 'advance': g.width, 'unicodes': g.unicodes}


def ink(font, name):
    pen = AreaPen(font); font[name].draw(pen); return abs(pen.value)


def runs(font, name, *, x=None, y=None):
    """Ink runs of a glyph along a vertical (x=) or horizontal (y=) line."""
    along = 0 if y is not None else 1  # coordinate that varies along the line
    at = y if y is not None else x

    class Crossings(BasePen):
        def __init__(s, gs): super().__init__(gs); s.hits = []; s.cur = None

        def _cross(s, a, b):
            fa, fb = a[1 - along] - at, b[1 - along] - at
            if (fa <= 0) != (fb <= 0):  # half-open, so a vertex on the line counts once
                s.hits.append(a[along] + (b[along] - a[along]) * fa / (fa - fb))

        def _moveTo(s, p): s.cur = s.start = p
        def _lineTo(s, p): s._cross(s.cur, p); s.cur = p

        def _curveToOne(s, a, b, c):
            p0 = s.cur
            for i in range(1, 65):
                t = i / 64; u = 1 - t
                q = (u ** 3 * p0[0] + 3 * u * u * t * a[0] + 3 * u * t * t * b[0] + t ** 3 * c[0],
                     u ** 3 * p0[1] + 3 * u * u * t * a[1] + 3 * u * t * t * b[1] + t ** 3 * c[1])
                s._cross(s.cur, q); s.cur = q

        def _closePath(s):
            if s.cur != s.start: s._cross(s.cur, s.start)

    pen = Crossings(font); font[name].draw(pen); hits = sorted(pen.hits)
    return [(round(hits[i], 1), round(hits[i + 1], 1)) for i in range(0, len(hits) - 1, 2)]


def check():
    old_dir = ROOT / 'fonts/exposure-sans/original-09/sources'
    provenance = json.loads((DEFAULT_OUT / 'derivation-report.json').read_text())
    hashes = {str(p.relative_to(old_dir)): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted(old_dir.rglob('*')) if p.is_file()}
    assert hashes == provenance['baseline_source_sha256'], '09 source changed since derivation'
    report = {'status': 'PASS', 'baseline_source_files_preserved': len(hashes), 'styles': {}}
    fonts = {s: ufoLib2.Font.open(DEFAULT_OUT / 'sources' / f'{PREFIX}-{s}.ufo') for s in d.STYLES}
    olds = {s: ufoLib2.Font.open(old_dir / f'ExposureSansOriginal09-{s}.ufo') for s in d.STYLES}
    for style in d.STYLES:
        a, b = olds[style], fonts[style]
        assert set(b.keys()) - set(a.keys()) == set(d.NEW_GLYPHS) and set(a.keys()) <= set(b.keys()), style
        changed = sorted(n for n in a.keys() if geometry(a[n]) != geometry(b[n]))
        assert not changed, (style, '09 glyph edited', changed)
        assert b.kerning == a.kerning and b.groups == a.groups and b.features.text == a.features.text, style
        assert list(b.glyphOrder) == list(a.glyphOrder) + list(d.NEW_GLYPHS), (style, 'glyph order')
        assert b.lib['public.skipExportGlyphs'] == a.lib['public.skipExportGlyphs'], style
        fields = [f.name for f in attr.fields(type(a.info))]
        info_changes = {k for k in fields if getattr(a.info, k, None) != getattr(b.info, k, None)}
        assert info_changes <= NAME_FIELDS | {'_guidelines'}, (style, 'info changed', info_changes)
        entry = {'glyph_records_unchanged': len(a), 'added_glyphs': list(d.NEW_GLYPHS)}
        if style.endswith('Italic'):
            upright = fonts['Bold' if style.startswith('Bold') else 'Regular']
            for name in d.NEW_GLYPHS:
                up = [(p.x, p.y) for c in upright[name] for p in c.points]
                it = [(p.x, p.y) for c in b[name] for p in c.points]
                offsets = [bx - (ax + ay * d.SLANT) for (ax, ay), (bx, by) in zip(up, it)]
                assert len(up) == len(it) and all(ay == by for (_, ay), (_, by) in zip(up, it)), (style, name)
                assert max(abs(o - d.ITALIC_OFFSET) for o in offsets) <= .5, (style, name, 'not an exact shear')
            entry['exact_10_degree_shear'] = True
        else:
            B = b['B']
            stem = runs(b, 'B', y=500)[0]
            sharp = runs(b, 'uni1E9E', y=300)
            assert sharp[0] == stem, (style, 'ẞ stem is not B\'s', sharp[0], stem)
            aperture = runs(b, 'uni1E9E', y=40); germandbls = runs(b, 'germandbls', y=40)
            entry['sharp_s'] = {'advance': b['uni1E9E'].width, 'B_advance': B.width, 'stem': stem,
                                'aperture': round(aperture[1][0] - aperture[0][1]),
                                'germandbls_aperture': round(germandbls[1][0] - germandbls[0][1])}
            assert entry['sharp_s']['aperture'] >= entry['sharp_s']['germandbls_aperture'], entry['sharp_s']
            euro = runs(b, 'Euro', x=200)[1]
            rupee_bars = [r for r in runs(b, 'uni20B9', x=b['uni20B9'].width - 60)]
            entry['rupee'] = {'advance': b['uni20B9'].width, 'bars': rupee_bars, 'euro_bar': euro}
            assert all(round(r[1] - r[0]) == round(euro[1] - euro[0]) for r in rupee_bars) and len(rupee_bars) == 2, entry['rupee']
        report['styles'][style] = entry
    # weight progression: ẞ between B and ß, ₹ with the other currency signs
    ratio = lambda n: round(ink(fonts['Bold'], n) / ink(fonts['Regular'], n), 3)
    progression = {n: ratio(n) for n in ('uni1E9E', 'B', 'germandbls', 'uni20B9', 'Euro', 'yen', 'sterling')}
    assert min(progression['B'], progression['germandbls']) - .02 <= progression['uni1E9E'] <= max(progression['B'], progression['germandbls']) + .02, progression
    assert min(progression[n] for n in ('Euro', 'yen', 'sterling')) - .02 <= progression['uni20B9'] <= max(progression[n] for n in ('Euro', 'yen', 'sterling')) + .02, progression
    report['bold_regular_ink'] = progression
    (DEFAULT_OUT / 'revision-validation.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(report, indent=1, ensure_ascii=False))
    return report


if __name__ == '__main__':
    check()
