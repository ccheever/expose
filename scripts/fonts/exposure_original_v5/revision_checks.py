#!/usr/bin/env python3
"""Audit the deliberately small 04-to-05 source edit and inherited glyphs."""
# @ref LLP 0092#original-05-curves-carons-and-lowercase-l — preserve all settled drawing outside the scoped edits
import hashlib
import json
from pathlib import Path
import ufoLib2
from build import ROOT, DEFAULT_OUT, PREFIX


def geometry(g):
    return {'contours':[[(p.x,p.y,p.type)for p in c]for c in g],
            'components':[(c.baseGlyph,tuple(c.transformation))for c in g.components],
            'anchors':[(a.name,a.x,a.y)for a in g.anchors],'advance':g.width,'unicodes':g.unicodes}


def check():
    old=ROOT/'fonts/exposure-sans/original-04/sources'
    provenance=json.loads((DEFAULT_OUT/'derivation-report.json').read_text())
    hashes={str(p.relative_to(old)):hashlib.sha256(p.read_bytes()).hexdigest()for p in sorted(old.rglob('*'))if p.is_file()}
    assert hashes==provenance['baseline_source_sha256'],'04 source changed since derivation'
    expected={
        'Regular':{'l','lslash','lcaron','ldot','uni013C','lacute','uni1E37','uni1E39','Lcaron'},
        'Bold':{'l','lslash','lcaron','ldot','uni013C','lacute','uni1E37','uni1E39','Lcaron','s','S','scedilla','Scedilla','section'},
        'Italic':{'Lcaron','Lcaron.accent'},
        'BoldItalic':{'Lcaron','Lcaron.accent','s','S','scedilla','Scedilla','section'},
    }
    report={'status':'PASS','baseline_source_files_preserved':len(hashes),'styles':{}}
    for style,allowed in expected.items():
        a=ufoLib2.Font.open(old/f'ExposureSansOriginal04-{style}.ufo')
        b=ufoLib2.Font.open(DEFAULT_OUT/'sources'/f'{PREFIX}-{style}.ufo')
        assert set(a.keys())==set(b.keys())
        changed={n for n in a.keys()if geometry(a[n])!=geometry(b[n])}
        assert changed==allowed,(style,'unexpected source edit',changed^allowed)
        assert a.kerning==b.kerning and a.groups==b.groups and a.features.text==b.features.text,(style,'feature or kerning drift')
        assert a['l.ss01']==b['l.ss01'] and a['I.ss01']==b['I.ss01'],(style,'changed preserved alternate')
        inherited=set(changed)
        while True:
            more={g.name for g in b if any(c.baseGlyph in inherited for c in g.components)}
            if more<=inherited:break
            inherited|=more
        report['styles'][style]={'direct_geometry_or_advance_edits':sorted(changed),
            'affected_including_composite_descendants':sorted(inherited),
            'other_glyph_geometry_unchanged':len(a)-len(changed),
            'kerning_groups_features_and_ss01_sources_unchanged':True}
    (DEFAULT_OUT/'revision-validation.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({s:len(v['affected_including_composite_descendants'])for s,v in report['styles'].items()}))
    return report


if __name__=='__main__':check()
