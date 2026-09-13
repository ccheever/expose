#!/usr/bin/env python3
"""Verify A2's full glyph inventory, contour deltas and text behavior.

@ref LLP 0092#alphabet-extension-a2 — preserve A1 and audit every glyph.
"""
import hashlib
import json
import math
import string

from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont

from build_exposure_average import DIRECTORY, SOURCE
from build_exposure_sans import enforce_attribution, name_table_report
from exposure_sans.alphabet import A1, inventory
from exposure_sans.gates import _FlattenPen, _self_intersection
from test_exposure_average import shape

OUT = DIRECTORY/'a2'


def drawing(glyphs,name):
    pen=DecomposingRecordingPen(glyphs)
    glyphs[name].draw(pen)
    return pen.value


def outline_delta(before,after):
    assert len(before)==len(after)
    maximum=0
    for a,b in zip(before,after):
        assert a[0]==b[0] and len(a[1])==len(b[1])
        for p,q in zip(a[1],b[1]):
            if p is None:
                assert q is None
            else:
                maximum=max(maximum,max(abs(x-y) for x,y in zip(p,q)))
    return maximum


def main():
    data=(OUT/'ExposureSans-A2.ttf').read_bytes()
    font=TTFont(OUT/'ExposureSans-A2.ttf')
    old=TTFont(DIRECTORY/'ExposureSans-A1.ttf')
    source=TTFont(SOURCE)
    assert hashlib.sha256((DIRECTORY/'ExposureSans-A1.ttf').read_bytes()).hexdigest() == '55c74e3a78ec7cc4df213abda11d9a614ed72906fda86ca2956c4b9e907bda57'
    assert font.getBestCmap()==source.getBestCmap()
    assert font.getGlyphOrder()==source.getGlyphOrder()
    records=inventory(font)
    assert len(records['glyphs'])==len(source.getGlyphOrder())==2937
    assert records==json.loads((OUT/'glyph-inventory.json').read_text())
    statuses={row['glyph']:row['status'] for row in records['glyphs']}
    for character in string.ascii_letters+string.digits:
        name=font.getBestCmap()[ord(character)]
        expected = ('retained-construction',) if character in 'Il' else ('preserved-a1',) if name in A1 else ('direct','inherited')
        assert statuses[name] in expected,(character,statuses[name])
    paths=sorted(OUT.glob('*.ttf'))
    enforce_attribution([name_table_report(path) for path in paths])
    for path in paths:
        face=TTFont(path)
        assert face.getBestCmap()==font.getBestCmap()
        if 'fvar' not in face:
            bold=face['OS/2'].usWeightClass==700
            assert bool(face['OS/2'].fsSelection & (1<<5))==bold
            assert bool(face['head'].macStyle & 1)==bold
        for tag,fields in {'hhea':['ascent','descent','lineGap'],
                           'OS/2':['sTypoAscender','sTypoDescender','sTypoLineGap']}.items():
            for field in fields:
                assert getattr(face[tag],field)==getattr(old[tag],field)
    cmap=font.getBestCmap()
    texts=[(string.ascii_letters+string.digits+' .,:;!?&@€£$%()[]{}',{}),
           ('AVATAR To Wa Te rn ri ft ffi ffl office affinity',{}),
           ('Ångström · garçon · Straße · naïve · Đorđe · Œuvre · İstanbul',{}),
           ('a\u0301 e\u0323 i\u0308 o\u0302 u\u0308 n\u0303',{'ccmp':False}),
           ('Ελληνικά · Καλημέρα κόσμε · ἄνθρωπος',{}),
           ('Русский · Привет мир · Українська · Їжак · Љубав',{}),
           ('0123456789 9:41 $24.80 87%',{'tnum':True}),
           ('0123456789',{'zero':True,'tnum':True}),
           ('0123456789',{'sups':True}),('0123456789',{'dnom':True})]
    checked=0
    for weight in [100,250,400,550,700,900]:
        for size in [14,23,32]:
            for form in [0,50,100]:
                glyphs=font.getGlyphSet(location={'wght':weight,'opsz':size,'FORM':form})
                a1=old.getGlyphSet(location={'wght':weight,'opsz':size,'FORM':100})
                for name in A1:
                    assert drawing(glyphs,name)==drawing(a1,name),('Changed A1 glyph',weight,size,form,name)
                for text,features in texts:
                    result=shape(data,text,weight,size,form,features)
                    assert result==shape(data,text,weight,size,0,features),('FORM changed shaping',weight,size,form,text)
                    assert all(g[0]!=0 for g in result),'Missing glyph in proof text'
                digits=[shape(data,str(i),weight,size,form,{'tnum':True})[0][1] for i in range(10)]
                assert len(set(digits))==1
                checked+=1
    print('Text behavior and A1 preservation:',checked,'locations',flush=True)
    # Audit complete flattened geometry at the default, and all directly edited
    # contours at every master corner plus a central interpolated sample. Retain
    # source overlaps (e.g. e's bar); reject new self-crossing contours.
    corners=[(w,s,100) for w in [100,400,900] for s in [14,32]]+[(550,23,50)]
    failures=[]
    inherited=set()
    tested=0
    control_error={'maximum_font_units':0,'location':None}
    default_sets=[font.getGlyphSet(location={'wght':400,'opsz':14,'FORM':f}) for f in [0,100]]
    old_default=old.getGlyphSet(location={'wght':400,'opsz':14,'FORM':100})
    for name in font.getGlyphOrder():
        # A2's control is a genuine preserved A1 outline, for the entire font.
        assert drawing(default_sets[0],name)==drawing(old_default,name),('A1 control drift',name)
        pen=_FlattenPen(default_sets[1]);default_sets[1][name].draw(pen)
        for contour in pen.contours:
            assert contour['closed'],name
            assert all(math.isfinite(x) and math.isfinite(y) for x,y in contour['points']),name
    for weight,size,form in corners:
        sets=[font.getGlyphSet(location={'wght':weight,'opsz':size,'FORM':f}) for f in [0,form]]
        old_set=old.getGlyphSet(location={'wght':weight,'opsz':size,'FORM':100})
        for name in font.getGlyphOrder():
            delta=outline_delta(drawing(sets[0],name),drawing(old_set,name))
            if delta>control_error['maximum_font_units']:
                control_error={'maximum_font_units':delta,'location':[weight,size,name]}
        # Weight/optical IUP compression retains its historical half-unit-per-
        # tuple tolerance; multiple tuples can contribute. FORM is lossless.
        assert control_error['maximum_font_units']<2,control_error
        for name in records['directly_edited']:
            contours=[]
            for glyphs in sets:
                pen=_FlattenPen(glyphs);glyphs[name].draw(pen);contours.append(pen.contours)
            assert len(contours[0])==len(contours[1])
            for i,(before,after) in enumerate(zip(*contours)):
                crossing=_self_intersection(after['points'],.5)
                if crossing:
                    if _self_intersection(before['points'],.5):inherited.add(name)
                    else:failures.append((weight,size,form,name,i,crossing))
            tested+=1
        print('Contour corner',weight,size,form,'checked; new defects',len(failures),flush=True)
    assert not failures,failures
    report={'status':'PASS','variable_sha256':hashlib.sha256(data).hexdigest(),
            'glyph_summary':records['summary'],'total_glyphs_audited':len(records['glyphs']),
            'shaping_axis_locations':checked,'contour_glyph_locations':tested,
            'source_overlap_glyphs':sorted(inherited),'preserved_a1_glyphs':sorted(A1),
            'reconstructed_control_rounding_away_from_default':control_error,
            'checks':['unchanged source coverage and glyph order','every glyph accounted for',
                      'every A2 control glyph equals A1 at Regular/Text',
                      'A1 seven glyphs exactly preserved at all sampled locations',
                      'Latin/Greek/Cyrillic and feature shaping invariant under FORM',
                      'kerning, marks, tabular and small figures','stable line metrics and style naming',
                      'no new self-intersecting contour in sampled direct edits'],
            'limits':'Sampled geometry and engineering validation; not proof of better reading or complete production certification'}
    (OUT/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({key:value for key,value in report.items() if key!='source_overlap_glyphs'},indent=2))


if __name__=='__main__':main()
