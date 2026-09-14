#!/usr/bin/env python3
"""Measure the owner's six drawing concerns and render before/after evidence."""
# @ref LLP 0159#lilt-v2-drawing-review — drawing review is judged at real sizes
from __future__ import annotations

import hashlib
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image,ImageDraw
from fontTools.ttLib import TTFont
from fontTools.misc.xmlWriter import XMLWriter
import pathops

import proof
sys.path.insert(0,str(proof.ROOT/'scripts/fonts/exciting'))
import gates
import render_harness

OUT=proof.OUT/'versions/v2'


def sections(path,y):
    band=pathops.Path()
    band.moveTo(-2000,y-.01);band.lineTo(2000,y-.01)
    band.lineTo(2000,y+.01);band.lineTo(-2000,y+.01);band.close()
    sliced=pathops.op(path,band,pathops.PathOp.INTERSECTION)
    return sorted((c.bounds[0],c.bounds[2]) for c in sliced.contours)


def widths(face,char,y):
    path=gates._glyph_path(face,face.getBestCmap()[ord(char)])
    return [right-left for left,right in sections(path,y)]


def kerning_xml(face):
    """Compare kerning independently of the regenerated mark anchors."""
    table=face['GPOS'].table
    indices=sorted({index for record in table.FeatureList.FeatureRecord
                    if record.FeatureTag=='kern' for index in record.Feature.LookupListIndex})
    assert indices,'Missing kern feature'
    output=BytesIO();writer=XMLWriter(output)
    for index in indices:
        table.LookupList.Lookup[index].toXML(writer,face)
    return output.getvalue()


def measure():
    before=TTFont(proof.V1);after=TTFont(proof.V2)
    report={'before_sha256':hashlib.sha256(proof.V1.read_bytes()).hexdigest(),
            'after_sha256':hashlib.sha256(proof.V2.read_bytes()).hexdigest(),
            'scanline_y':274,'joins':{},'flare':{}}
    for char in 'bdpqg':
        pair=[]
        for face in (before,after):
            row=widths(face,char,274)
            assert len(row)==2,(char,row)
            join,far=(row if char in 'bp' else row[::-1])
            pair.append({'join':round(join,2),'far':round(far,2)})
        assert 104<=pair[1]['join']<=120,(char,pair)
        assert 124<=pair[1]['far']<=132,(char,pair)
        assert pair[1]['join']<pair[0]['join']-35,(char,pair)
        report['joins'][char]={'v1':pair[0],'v2':pair[1]}
    for char in 'nmhru':
        ends=[]
        for face in (before,after):
            mid=gates._stem_widths_at_y(face,char,274)
            terminal=gates._stem_widths_at_y(face,char,547 if char=='u' else 1)
            ends.append({'waist':round(min(mid),2),'terminal':round(max(terminal),2)})
        assert ends[1]['terminal']-ends[1]['waist']>=48,(char,ends)
        report['flare'][char]={'v1':ends[0],'v2':ends[1]}
    # g's lowest bowl point is distinct from the descender's extrema.
    clip=pathops.Path();clip.moveTo(200,-40);clip.lineTo(390,-40)
    clip.lineTo(390,60);clip.lineTo(200,60);clip.close()
    bowl_minima=[]
    for face in (before,after):
        bowl=pathops.op(gates._glyph_path(face,'g'),clip,pathops.PathOp.INTERSECTION)
        bowl_minima.append(bowl.bounds[1])
    assert bowl_minima==[8,-12],bowl_minima
    report['g_bowl_baseline']=dict(zip(('v1','v2'),bowl_minima))
    for char in 'kKRG':
        contours=list(gates._glyph_path(after,char).contours)
        assert len(contours)==(2 if char=='R' else 1),(char,len(contours))
    report['junction_topology']='PASS: k/K/G one contour; R one exterior and one counter'
    bounds=gates._glyph_path(after,'S').bounds
    sb=[bounds[0],after['hmtx']['S'][0]-bounds[2]]
    assert sb==[26,26],sb
    report['S_sidebearings']={'v1':[17,35],'v2':sb}
    report['e_crossbar']={}
    for label,face in [('v1',before),('v2',after)]:
        vertical=sections(gates._glyph_path(face,'e').transform(0,-1,1,0,0,0),-300)
        assert len(vertical)==3,vertical
        bottom,top=vertical[1]
        report['e_crossbar'][label]={'bottom':bottom,'top':top,'thickness':top-bottom}
    assert report['e_crossbar']['v2']['thickness']==58
    # Preserve the strongest parts of v1 as exact outlines, not just metrics.
    preserved='0123456789:tlQ@§$'
    for char in preserved:
        name=after.getBestCmap()[ord(char)]
        assert after['hmtx'][name]==before['hmtx'][name],char
        assert after['glyf'][name].compile(after['glyf'])==before['glyf'][name].compile(before['glyf']),char
    assert after.getBestCmap()==before.getBestCmap()
    assert kerning_xml(after)==kerning_xml(before)
    report['preserved_outlines']=preserved
    report['coverage_and_kerning']='Identical to v1; mark anchors regenerated for the revised outlines'
    validation=json.loads((OUT/'validation.json').read_text())
    eye=validation['phase_counters']['measurements']['glyphs']['e']
    assert all(eye[p]['minimum_sampled_counter_area_px2']>=10 for p in ('dark','light')),eye
    report['e_counter_min_px2']={p:eye[p]['minimum_sampled_counter_area_px2'] for p in ('dark','light')}
    (OUT/'drawing-review-v2.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('before_sha256','after_sha256')},indent=2))


def comparison():
    im=Image.new('RGB',(1600,1670),proof.PAPER);d=ImageDraw.Draw(im)
    def text(x,y,s,size=22,face='sans',color=proof.INK,weight=400):
        proof.shaped_text(im,x,y,s,size,face,color,weight)
    text(55,60,'Exciting Lilt / drawing review 02',32,'v2')
    text(55,105,'Open joins, a visible flare, and more room in the everyday letters.',22)
    text(55,166,'V1 / ORIGINAL',15,weight=600)
    text(825,166,'V2 / REDRAWN',15,weight=600)
    d.line((800,145,800,1450),fill='#cbd1c1',width=1)
    for x,face in [(55,'v1'),(825,'v2')]:
        text(x,266,'b d p q g',94,face)
        text(x,370,'n m h u r',84,face)
        text(x,465,'a c e s',84,face)
        text(x,556,'HSH R G k K',72,face)
        for y,size,s in [(670,48,'A bright beginning.'),(736,32,'Make room for a good day.'),
                         (790,24,'nnonnoo  HHOHHOO  rn m'),(837,17,'Battery at 4%. Bring your people together.')]:
            text(x,y,s,size,face)
        text(x,950,'10:08',104,face)
        text(x,994,'The figures are unchanged.',19)
        text(x,1080,'Good things',60,face)
        text(x,1148,'ahead.',60,face)
        text(x,1204,'Your people, your projects, your little',21)
        text(x,1235,'everyday things. All together.',21)
    d.line((55,1295,1545,1295),fill='#cbd1c1',width=1)
    text(55,1350,'Bowl joins: 153–162 → 110–113 units.  e eye at 17px: 8 → 10px².',24)
    text(55,1395,'58-unit crossbar · Balanced S · Tapered arches · Tailed a',22)
    text(55,1495,'Pairing text: Exposure Sans V2, a modified version of Inter by Rasmus Andersson and The Inter Project Authors.',17,color=proof.MUTED)
    text(55,1524,'Copyright (c) 2016 The Inter Project Authors. SIL OFL 1.1. Lilt is original drawing.',17,color=proof.MUTED)
    text(55,1569,'Colour proof: HarfBuzz / FreeType. See joins-at-size-v2.png for the shipping rasterizer at native sizes.',17,color=proof.MUTED)
    text(55,1614,'The engineering fixes are measured. Whether this is the right voice remains an owner design judgment.',17,color=proof.MUTED)
    im.save(OUT/'drawing-review-v2.png')


def shipping():
    binary=render_harness.harness_binary()
    with tempfile.TemporaryDirectory(prefix='lilt-drawing-review-') as td:
        td=Path(td);jobs=[];rows=[]
        for polarity in ('dark','light'):
            for size in (17,24,32,48):
                for label,path in [('v1',proof.V1),('v2',proof.V2)]:
                    output=td/f'{len(jobs)}.ppm'
                    jobs.append({'font':str(path),'text':'bdpqg  nmhru  a c e s  rn m',
                                 'size_px':size,'polarity':polarity,'padding_px':8,'out':str(output)})
                    rows.append((label,size,polarity,output))
        batch=td/'jobs.json';batch.write_text(json.dumps({'jobs':jobs}))
        subprocess.run([str(binary),'--batch',str(batch)],check=True)
        im=Image.new('RGB',(1400,1630),'#eeeeee');d=ImageDraw.Draw(im)
        y=12
        for label,size,polarity,p in rows:
            d.text((18,y),f'{label} / {size}px / {polarity}',font=proof.font(13,'sans'),fill='#333333')
            raw=Image.open(p)
            im.paste(raw,(220,y));y+=max(31,raw.height+8)
        d.text((18,y+12),'17px / 5x nearest-neighbour enlargement (not an additional render)',font=proof.font(16,'sans'),fill='#333333')
        y+=48
        for label,_,_,p in rows[:2]:
            raw=Image.open(p);large=raw.resize((raw.width*5,raw.height*5),Image.Resampling.NEAREST)
            d.text((18,y+15),label,font=proof.font(16,'sans'),fill='#333333')
            im.paste(large,(95,y));y+=large.height+10
        y+=20
        for line in ['Labels: Exposure Sans, modified Inter by Rasmus Andersson and The Inter Project Authors.',
                     'Copyright (c) 2016 The Inter Project Authors. SIL OFL 1.1. Lilt is original drawing.']:
            d.text((18,y),line,font=proof.font(14,'sans'),fill='#333333');y+=23
        assert y<=im.height,y
        im.crop((0,0,im.width,y+12)).save(OUT/'joins-at-size-v2.png')


if __name__=='__main__':
    measure();comparison();shipping()
