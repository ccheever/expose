#!/usr/bin/env python3
"""Audit the 06-to-07 source edit: every changed record must belong to a named category."""
# @ref LLP 0092#original-07-plain-l-fuller-punctuation-and-fences — preserve all settled drawing outside the scoped edits
import hashlib
import json
from pathlib import Path
import ufoLib2
from build import ROOT, DEFAULT_OUT, PREFIX

PLAIN_L={'l','lcaron','ldot','lslash','uni013C'}
DOTS={'period','colon','semicolon','periodcentered','period.tnum','colon.tnum','ellipsis','exclam','question',
      'exclamdown','questiondown','ldot','Ldot','i','j','ij','uni0307','dotaccent','dotbelowcomb','uni0308','dieresis'}
COMMAS={'comma','semicolon','comma.tnum','quotesinglbase','quotedblbase','quoteright','quotedblright','quoteleft','quotedblleft'}
FENCES={'parenleft','parenright','bracketleft','bracketright'}
DASHES={'hyphen','uni00AD','endash','emdash'}
CURVES={'C','Euro','uni0404','uni042D','copyright','G'}
RECENTRED={'exclam','exclamdown'}
ADDED_KERNING={('A','quotedblright'),('A','quoteright')}


def geometry(g):
    return {'contours':[[(p.x,p.y,p.type)for p in c]for c in g],
            'components':[(c.baseGlyph,tuple(c.transformation))for c in g.components],
            'anchors':[(a.name,a.x,a.y)for a in g.anchors],'advance':g.width,'unicodes':g.unicodes}


def dependents(font,seeds):
    """Composites that place any seed glyph, transitively."""
    found=set(seeds)
    while True:
        more={g.name for g in font if any(c.baseGlyph in found for c in g.components)}
        if more<=found:return found
        found|=more


def check():
    old=ROOT/'fonts/exposure-sans/original-06/sources'
    provenance=json.loads((DEFAULT_OUT/'derivation-report.json').read_text())
    hashes={str(p.relative_to(old)):hashlib.sha256(p.read_bytes()).hexdigest()for p in sorted(old.rglob('*'))if p.is_file()}
    assert hashes==provenance['baseline_source_sha256'],'06 source changed since derivation'
    report={'status':'PASS','baseline_source_files_preserved':len(hashes),'styles':{}}
    for style in ('Regular','Bold','Italic','BoldItalic'):
        italic=style.endswith('Italic')
        a=ufoLib2.Font.open(old/f'ExposureSansOriginal06-{style}.ufo')
        b=ufoLib2.Font.open(DEFAULT_OUT/'sources'/f'{PREFIX}-{style}.ufo')
        assert set(a.keys())==set(b.keys())
        changed={n for n in a.keys()if geometry(a[n])!=geometry(b[n])}
        categories={'plain_l':set() if italic else dependents(b,PLAIN_L),'dots':dependents(b,DOTS),
                    'commas_and_quotes':dependents(b,COMMAS),'fences':dependents(b,FENCES),
                    'dashes':dependents(b,DASHES),'c_and_g_curves':dependents(b,CURVES)}
        allowed=set().union(*categories.values())
        unexplained=changed-allowed
        assert not unexplained,(style,'unexpected source edit',sorted(unexplained))
        if italic:
            assert geometry(a['l'])==geometry(b['l']) and geometry(a['l.ss01'])==geometry(b['l.ss01']),(style,'italic l changed')
        assert a.groups==b.groups and a.features.text==b.features.text,(style,'feature drift')
        side=lambda g,first:next((k for k,v in b.groups.items() if k.startswith('public.kern1.' if first else 'public.kern2.') and g in v),g)
        added={k for k in b.kerning if k not in a.kerning}
        assert added=={(side(l,True),side(r,False)) for l,r in ADDED_KERNING},(style,'kerning pairs added',added)
        assert all(k in b.kerning for k in a.kerning),(style,'kerning pairs removed')
        kern_changed={k for k in a.kerning if a.kerning[k]!=b.kerning[k]}
        assert all(k[0] in RECENTRED or k[1] in RECENTRED for k in kern_changed),(style,'kerning drift outside re-centred glyphs')
        assert geometry(a['I.ss01'])==geometry(b['I.ss01']) and geometry(a['l.ss01'])==geometry(b['l.ss01']),(style,'changed ss01 alternates')
        untouched=[n for n in ('n','H','o','e','a','s','S','g','t','f','r','y','Q','R','B','section','ampersand','at','one','zero','seven','slash','minus')
                   if geometry(a[n])==geometry(b[n])]
        assert len(untouched)==23,(style,'reference glyph drifted',sorted(set(('n','H','o','e','a','s','S','g','t','f','r','y','Q','R','B','section','ampersand','at','one','zero','seven','slash','minus'))-set(untouched)))
        report['styles'][style]={'changed_glyph_records':len(changed),
            **{k:len(changed&v) for k,v in categories.items()},
            'kerning_pairs_added':sorted('|'.join(k) for k in added),
            'kerning_values_compensated':len(kern_changed),'other_glyph_geometry_unchanged':len(a)-len(changed),
            'groups_features_and_ss01_alternates_unchanged':True}
    (DEFAULT_OUT/'revision-validation.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({s:v['changed_glyph_records']for s,v in report['styles'].items()}))
    return report


if __name__=='__main__':check()
