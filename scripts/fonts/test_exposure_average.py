#!/usr/bin/env python3
"""Check A1 outline interpolation, inherited features and control isolation.

@ref LLP 0092#fresh-letterform-study-a1 — FORM must not alter shaping or spacing.
"""
import hashlib
import json

import uharfbuzz as hb
from fontTools.ttLib import TTFont

from build_exposure_average import DIRECTORY, EXPECTED_TOPOLOGY, SOURCE
from build_exposure_sans import enforce_attribution, name_table_report
from exposure_sans.gates import _FlattenPen, _self_intersection


def shape(data, text, weight, size, form, features=None):
    font = hb.Font(hb.Face(data))
    font.set_variations({'wght':weight,'opsz':size,'FORM':form})
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    hb.shape(font,buffer,features or {})
    return [(g.codepoint,p.x_advance,p.y_advance,p.x_offset,p.y_offset)
            for g,p in zip(buffer.glyph_infos,buffer.glyph_positions)]


def main():
    path = DIRECTORY/'ExposureSans-A1.ttf'
    data = path.read_bytes()
    font = TTFont(path)
    source = TTFont(SOURCE)
    assert font.getBestCmap() == source.getBestCmap(), 'Unicode coverage changed'
    assert font.getGlyphOrder() == source.getGlyphOrder(), 'Glyph order changed'
    assert 'Inter' in font['name'].getDebugName(0)
    paths = sorted(DIRECTORY.glob('*.ttf'))
    enforce_attribution([name_table_report(p) for p in paths])
    for p in paths:
        f=TTFont(p)
        assert f.getBestCmap() == source.getBestCmap(), p.name
        for record in f['name'].names:
            record.toUnicode()
        if 'fvar' in f:
            for instance in f['fvar'].instances:
                assert f['name'].getDebugName(instance.subfamilyNameID)
        else:
            bold = f['OS/2'].usWeightClass == 700
            assert bool(f['OS/2'].fsSelection & (1 << 5)) == bold, 'Bold style linking'
            assert bool(f['head'].macStyle & 1) == bold, 'Legacy bold style linking'
        for tag,field in [('hhea','ascent'),('hhea','descent'),('hhea','lineGap'),
                          ('OS/2','sTypoAscender'),('OS/2','sTypoDescender'),('OS/2','sTypoLineGap')]:
            assert getattr(f[tag],field) == getattr(source[tag],field)
    samples=0
    inherited=set()
    failures=[]
    for weight in [100,250,400,550,700,900]:
        for size in [14,23,32]:
            baseline = font.getGlyphSet(location={'wght':weight,'opsz':size,'FORM':0})
            base_crossings={}
            for name in EXPECTED_TOPOLOGY:
                pen=_FlattenPen(baseline);baseline[name].draw(pen)
                for index,contour in enumerate(pen.contours):
                    base_crossings[name,index]=_self_intersection(contour['points'],.5)
            for form in [0,50,100]:
                glyphs=font.getGlyphSet(location={'wght':weight,'opsz':size,'FORM':form})
                for name in EXPECTED_TOPOLOGY:
                    pen=_FlattenPen(glyphs);glyphs[name].draw(pen)
                    for index,contour in enumerate(pen.contours):
                        assert contour['closed'],(weight,size,form,name)
                        crossing=_self_intersection(contour['points'],.5)
                        if crossing and not base_crossings[name,index]:
                            failures.append((weight,size,form,name,index))
                        elif crossing:
                            inherited.add(name)
                for text,features in [
                    ('Arrange a quiet space. AVATAR To rn ri ft ffi',{}),
                    ('a\u0301 e\u0323 g\u0302 n\u0303 s\u0301',{'ccmp':False}),
                    ('àáâäãå ç éèêë ğ śñ café garçon Straße',{}),
                    ('Καλημέρα κόσμε · Привет мир',{}),
                    ('0123456789 9:41 $24.80',{'tnum':True}),
                ]:
                    control=shape(data,text,weight,size,0,features)
                    assert shape(data,text,weight,size,form,features)==control,(weight,size,form,text)
                    assert all(row[0] != 0 for row in control),'Missing glyph'
                digits=[shape(data,str(i),weight,size,form,{'tnum':True})[0][1] for i in range(10)]
                assert len(set(digits))==1,'Tabular digits drift'
                samples+=1
    assert not failures,('New intersections',failures)
    sets=[font.getGlyphSet(location={'wght':400,'opsz':14,'FORM':v}) for v in [0,100]]
    edited=list(EXPECTED_TOPOLOGY)+['aacute','ccedilla','eacute','gbreve','sacute','racute','ntilde']
    for name in edited+['o','H','zero','ampersand']:
        # Components keep their source references; check flattened outlines.
        flattened=[]
        for glyphs in sets:
            pen=_FlattenPen(glyphs);glyphs[name].draw(pen);flattened.append(pen.contours)
        assert (flattened[0]!=flattened[1])==(name in edited),('Unexpected contour delta',name)
    report={'status':'PASS','variable_sha256':hashlib.sha256(data).hexdigest(),
            'axis_locations_checked':samples,'base_glyphs_checked':list(EXPECTED_TOPOLOGY),
            'composite_inheritance_checked':edited[7:],
            'unchanged_controls':['o','H','zero','ampersand'],
            'known_control_overlap_glyphs':sorted(inherited),
            'checks':['attribution and names','source Unicode coverage and glyph order',
                      'stable family line metrics','no new self-intersecting contour in sampled edited glyphs',
                      'FORM-invariant shaping, kerning and combining-mark placement',
                      'tabular digits','direct and composite contour changes'],
            'limits':'Sampled interpolation and engineering checks, not full fontbakery or production certification'}
    (DIRECTORY/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
