#!/usr/bin/env python3
"""Audit the 07-to-08 source edit: only the upright l family may change."""
# @ref LLP 0092#original-08-the-footed-l-returns — preserve all settled drawing outside the restored l family
import hashlib
import json
from pathlib import Path
import ufoLib2
from build import ROOT, DEFAULT_OUT, PREFIX

L_FAMILY={'l','lcaron','ldot','lslash','uni013C','lacute','uni1E37','uni1E39'}


def geometry(g):
    return {'contours':[[(p.x,p.y,p.type)for p in c]for c in g],
            'components':[(c.baseGlyph,tuple(c.transformation))for c in g.components],
            'anchors':[(a.name,a.x,a.y)for a in g.anchors],'advance':g.width,'unicodes':g.unicodes}


def check():
    old=ROOT/'fonts/exposure-sans/original-07/sources'
    before06=ROOT/'fonts/exposure-sans/original-06/sources'
    provenance=json.loads((DEFAULT_OUT/'derivation-report.json').read_text())
    hashes={str(p.relative_to(old)):hashlib.sha256(p.read_bytes()).hexdigest()for p in sorted(old.rglob('*'))if p.is_file()}
    assert hashes==provenance['baseline_source_sha256'],'07 source changed since derivation'
    report={'status':'PASS','baseline_source_files_preserved':len(hashes),'styles':{}}
    for style in ('Regular','Bold','Italic','BoldItalic'):
        a=ufoLib2.Font.open(old/f'ExposureSansOriginal07-{style}.ufo')
        b=ufoLib2.Font.open(DEFAULT_OUT/'sources'/f'{PREFIX}-{style}.ufo')
        assert set(a.keys())==set(b.keys())
        changed={n for n in a.keys()if geometry(a[n])!=geometry(b[n])}
        allowed=set() if style.endswith('Italic') else L_FAMILY
        assert changed==allowed,(style,'unexpected source edit',sorted(changed^allowed))
        assert a.kerning==b.kerning and a.groups==b.groups and a.features.text==b.features.text,(style,'kerning, group or feature drift')
        if not style.endswith('Italic'):
            six=ufoLib2.Font.open(before06/f'ExposureSansOriginal06-{style}.ufo')
            for name in ('l','lcaron','lslash','uni013C'):
                assert geometry(six[name])==geometry(b[name]),(style,name,"not 06's footed drawing")
            assert geometry(six['ldot'])['contours'][0]==geometry(b['ldot'])['contours'][0],(style,'ldot body')
        report['styles'][style]={'changed_glyph_records':len(changed),'changed':sorted(changed),
            'restored_from_original_06':sorted(changed&{'l','lcaron','lslash','uni013C'}),
            'other_glyph_geometry_unchanged':len(a)-len(changed),'kerning_groups_features_unchanged':True}
    (DEFAULT_OUT/'revision-validation.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({s:v['changed_glyph_records']for s,v in report['styles'].items()}))
    return report


if __name__=='__main__':check()
