#!/usr/bin/env python3
"""Audit the 05-to-06 source edit: every changed record must belong to a named category."""
# @ref LLP 0092#original-06-stem-spacing-and-heavy-master-centering — preserve all settled drawing outside the scoped edits
import hashlib
import json
from pathlib import Path
import ufoLib2
from build import ROOT, DEFAULT_OUT, PREFIX

STEM_BASES={'i','dotlessi','I','l','l.ss01','j','uni0237'}
STEM_COPIES={'ij','IJ','lcaron','ldot','uni013C','lslash'}
LIGHT_CENTERING={'exclam','exclamdown'}
HEAVY_CENTERING={'period','comma','colon','semicolon','periodcentered','ellipsis','exclam','exclamdown',
    'quotesingle','quotedbl','period.tnum','colon.tnum','comma.tnum','nine','nine.tnum','uni0308','uni0307',
    'uni0326','tonoscomb','dieresis','dotaccent','hyphen','endash','emdash','uni00AD','minus','equal',
    'logicalnot','quoteleft','quotedblleft','quoteright','quotedblright','asciitilde','underscore',
    'parenleft','parenright','slash','backslash'}
REPAIRS={'Ldot'}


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
    old=ROOT/'fonts/exposure-sans/original-05/sources'
    provenance=json.loads((DEFAULT_OUT/'derivation-report.json').read_text())
    hashes={str(p.relative_to(old)):hashlib.sha256(p.read_bytes()).hexdigest()for p in sorted(old.rglob('*'))if p.is_file()}
    assert hashes==provenance['baseline_source_sha256'],'05 source changed since derivation'
    report={'status':'PASS','baseline_source_files_preserved':len(hashes),'styles':{}}
    for style in ('Regular','Bold','Italic','BoldItalic'):
        heavy=style.startswith('Bold')
        a=ufoLib2.Font.open(old/f'ExposureSansOriginal05-{style}.ufo')
        b=ufoLib2.Font.open(DEFAULT_OUT/'sources'/f'{PREFIX}-{style}.ufo')
        assert set(a.keys())==set(b.keys())
        changed={n for n in a.keys()if geometry(a[n])!=geometry(b[n])}
        spacing=dependents(b,STEM_BASES|STEM_COPIES)
        polytonic={n for n in b.keys() if heavy and not b[n].contours and b[n].components
                   and a[n].width!=b[n].width and n not in spacing}
        allowed=spacing|(HEAVY_CENTERING if heavy else LIGHT_CENTERING)|REPAIRS|dependents(b,{'periodcentered','uni0308','uni0307','uni0326','tonoscomb','dieresistonos'} if heavy else set())|polytonic
        unexplained=changed-allowed
        assert not unexplained,(style,'unexpected source edit',sorted(unexplained))
        for n in polytonic:
            base=b[n].components[0].baseGlyph
            assert b[n].width>a[n].width and (b[base].width==a[base].width or base in polytonic),(style,n,'polytonic advance')
        assert a.groups==b.groups and a.features.text==b.features.text,(style,'feature drift')
        kern_changed={k for k in a.kerning if a.kerning[k]!=b.kerning.get(k)}
        assert set(a.kerning)==set(b.kerning),(style,'kerning pairs added or removed')
        centred=HEAVY_CENTERING if heavy else LIGHT_CENTERING
        assert all(k[0] in centred or k[1] in centred for k in kern_changed),(style,'kerning drift outside re-centred glyphs')
        assert geometry(a['I.ss01'])==geometry(b['I.ss01']),(style,'changed barred I alternate')
        untouched=[n for n in ('n','H','o','e','a','s','S','g','t','f','r','y','Q','R','B','section','ampersand','at','one','zero','seven') if geometry(a[n])==geometry(b[n])]
        assert len(untouched)==21,(style,'reference glyph drifted')
        report['styles'][style]={'changed_glyph_records':len(changed),'stem_spacing_family':len(changed&spacing),
            'centering_edits':sorted(changed&(HEAVY_CENTERING if heavy else LIGHT_CENTERING)),
            'polytonic_capital_advances':sorted(polytonic),'repairs':sorted(changed&REPAIRS),
            'kerning_values_compensated':len(kern_changed),'other_glyph_geometry_unchanged':len(a)-len(changed),
            'groups_features_and_barred_I_unchanged':True}
    (DEFAULT_OUT/'revision-validation.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({s:v['changed_glyph_records']for s,v in report['styles'].items()}))
    return report


if __name__=='__main__':check()
