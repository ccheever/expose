#!/usr/bin/env python3
"""Validate A3 geometry, layout, source coverage and preserved prior artifacts.

@ref LLP 0092#helvetica-and-san-francisco-direction-a3 — audit coordinated proportions.
"""
import hashlib
import json
import math
import string

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from build_exposure_average import DIRECTORY, SOURCE, SOURCE_OPSZ, SCALE_UNITS
from fontTools.ttLib.scaleUpem import scale_upem
from build_exposure_sans import enforce_attribution, name_table_report
from exposure_sans.grotesque import inventory_a3, optical_shift
from exposure_sans.gates import _FlattenPen, _self_intersection
from test_exposure_average import shape
from test_exposure_alphabet import drawing, outline_delta

OUT=DIRECTORY/'a3'


def main():
    font=TTFont(OUT/'ExposureSans-A3.ttf')
    data=(OUT/'ExposureSans-A3.ttf').read_bytes()
    old=TTFont(DIRECTORY/'a2/ExposureSans-A2.ttf')
    old_data=(DIRECTORY/'a2/ExposureSans-A2.ttf').read_bytes()
    source=TTFont(SOURCE)
    for directory in [DIRECTORY,DIRECTORY/'a2']:
        for name,digest in json.loads((directory/'manifest.json').read_text())['files'].items():
            assert hashlib.sha256((directory/name).read_bytes()).hexdigest()==digest,('Prior artifact changed',name)
    assert font.getGlyphOrder()==source.getGlyphOrder()
    assert font.getBestCmap()==source.getBestCmap()
    inventory=inventory_a3(font)
    assert inventory==json.loads((OUT/'glyph-inventory.json').read_text())
    assert inventory['total_glyphs']==2937
    paths=sorted(OUT.glob('*.ttf'))
    enforce_attribution([name_table_report(path) for path in paths])
    for path in paths:
        face=TTFont(path)
        assert face.getBestCmap()==font.getBestCmap()
        assert 'A3' in face['name'].getDebugName(1)
        if 'fvar' not in face:
            bold=face['OS/2'].usWeightClass==700
            assert bool(face['OS/2'].fsSelection & (1<<5))==bold
            assert bool(face['head'].macStyle & 1)==bold
        for tag,fields in {'hhea':['ascent','descent','lineGap'],
                           'OS/2':['sTypoAscender','sTypoDescender','sTypoLineGap']}.items():
            for field in fields:assert getattr(face[tag],field)==getattr(old[tag],field)
    texts=[(string.ascii_letters+string.digits+' .,:;!?&@€£$%()[]{}',{}),
           ('AVATAR To Wa Te rn ri ft ffi ffl office affinity',{}),
           ('Ångström · garçon · Straße · naïve · Đorđe · Œuvre · İstanbul',{}),
           ('a\u0301 e\u0323 i\u0308 o\u0302 u\u0308 n\u0303',{'ccmp':False}),
           ('Ελληνικά · Καλημέρα κόσμε · ἄνθρωπος',{}),
           ('Русский · Привет мир · Українська · Їжак · Љубав',{}),
           ('0123456789 9:41 $24.80 87%',{'tnum':True}),
           ('0123456789',{'zero':True,'tnum':True}),
           ('0123456789',{'sups':True}),('0123456789',{'dnom':True})]
    locations=0;max_width_change=0
    for weight in [100,250,400,550,700,900]:
        for size in [14,23,32]:
            for form in [0,50,100]:
                for text,features in texts:
                    before=shape(old_data,text,weight,size,100,features)
                    after=shape(data,text,weight,size,form,features)
                    assert [g[0] for g in before]==[g[0] for g in after],('Substitution changed',text)
                    assert all(g[0]!=0 for g in after)
                    width_before=sum(g[1] for g in before);width_after=sum(g[1] for g in after)
                    difference=abs(width_after/width_before-1)
                    max_width_change=max(max_width_change,difference)
                    assert difference<.035,('Excessive spacing change',weight,size,form,text,difference)
                digits=[shape(data,str(i),weight,size,form,{'tnum':True})[0][1] for i in range(10)]
                assert len(set(digits))==1
                locations+=1
    print('Shaping:',locations,'locations',flush=True)
    errors=[];inherited=set();shifted_source_overlaps=[];checks=0;control_error=0;control_location=None
    # Default glyph set plus every changed outline at all six master corners
    # and a central interpolation; preserve independently verified source
    # overlaps and reject unexplained/new custom crossings.
    locations_geometry=[(w,s,100) for w in [100,400,900] for s in [14,32]]+[(550,23,50)]
    for weight,size,form in locations_geometry:
        sets=[font.getGlyphSet(location={'wght':weight,'opsz':size,'FORM':f}) for f in [0,form]]
        previous=old.getGlyphSet(location={'wght':weight,'opsz':size,'FORM':100})
        ratio=(size-14)/18
        source_size=SOURCE_OPSZ[14]+(SOURCE_OPSZ[32]-SOURCE_OPSZ[14])*ratio
        source_size+=(optical_shift(14)+(optical_shift(32)-optical_shift(14))*ratio)*form/100
        raw=instantiateVariableFont(source,{'wght':weight,'opsz':source_size},inplace=False,optimize=False)
        scale_upem(raw,SCALE_UNITS);raw['head'].unitsPerEm=2048
        raw_glyphs=raw.getGlyphSet()
        for name in font.getGlyphOrder():
            delta=outline_delta(drawing(previous,name),drawing(sets[0],name))
            if delta>control_error:control_error=delta;control_location=[weight,size,name]
            assert delta<2,('Control drift',weight,size,name,delta)
            if name not in inventory['directly_edited'] and (weight,size)!=(400,14):continue
            pair=[]
            for glyphs in sets:
                pen=_FlattenPen(glyphs);glyphs[name].draw(pen);pair.append(pen.contours)
                for contour in pen.contours:
                    assert contour['closed'],name
                    assert all(math.isfinite(x) and math.isfinite(y) for x,y in contour['points']),name
                    assert all(-font['OS/2'].usWinDescent<=y<=font['OS/2'].usWinAscent for x,y in contour['points']),('Clipping',name)
            assert len(pair[0])==len(pair[1]),('Topology',name)
            for i,(before,after) in enumerate(zip(*pair)):
                a=_self_intersection(before['points'],.5);b=_self_intersection(after['points'],.5)
                if a:inherited.add(name)
                if b and not a:
                    # An optical-design shift can expose an overlap already
                    # present in unmodified Inter. Independently instantiate
                    # that source position: do not waive an unexplained crossing.
                    raw_pen=_FlattenPen(raw_glyphs);raw_glyphs[name].draw(raw_pen)
                    if i<len(raw_pen.contours) and _self_intersection(raw_pen.contours[i]['points'],.5):
                        shifted_source_overlaps.append([weight,size,form,name,i])
                    else:
                        errors.append([weight,size,form,name,i])
            checks+=1
        print('Geometry:',weight,size,form,flush=True)
    assert not errors,errors
    metrics={}
    for size in [14,32]:
        for label,face in [('A2',old),('A3',font)]:
            static=instantiateVariableFont(face,{'wght':400,'opsz':size,'FORM':100},inplace=False)
            metrics[f'{label}_{size}']={name:static['glyf'][name].yMax/2048 for name in ['x','H']}
        assert metrics[f'A3_{size}']['x']<metrics[f'A2_{size}']['x']
        assert metrics[f'A3_{size}']['H']==metrics[f'A2_{size}']['H']
    report={'font_sha256':hashlib.sha256(data).hexdigest(),'glyphs':len(font.getGlyphOrder()),
            'shaping_locations':locations,'geometry_glyph_locations':checks,
            'control_max_error_units':control_error,'control_error_location':control_location,
            'maximum_sampled_run_width_change_fraction':max_width_change,'height_metrics_em':metrics,
            'source_overlap_glyphs':sorted(inherited),'shifted_upstream_overlap_contours':shifted_source_overlaps,
            'new_custom_crossing_contours':errors,
            'passed':['Preserved A1/A2 artifacts','Coverage and substitutions','Attribution and style linking',
                      'Stable line metrics','Tabular figures','Finite closed outlines and clipping envelope',
                      'No unexplained contour crossings; changed optical-source overlaps independently verified','A2 control within two font units'],
            'limits':'Engineering and visual study, not measured reading improvement or full production certification.'}
    (OUT/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='source_overlap_glyphs'},indent=2))


if __name__=='__main__':main()
