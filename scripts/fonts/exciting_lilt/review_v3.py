#!/usr/bin/env python3
"""Measure the coherence revision and proof words, terminals and clock figures."""
# @ref LLP 0159#lilt-v3-coherence-review — compare the drawing at native and large sizes
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

from PIL import Image, ImageDraw
from fontTools.ttLib import TTFont
import pathops

import proof
from review_v2 import gates, kerning_xml, sections, widths, render_harness
from validate import shape

OUT=proof.OUT


def glyph(face, char):
    return gates._glyph_path(face,face.getBestCmap()[ord(char)])


def measure():
    faces={'v2':TTFont(proof.V2),'v3':TTFont(proof.LILT)}
    before,after=faces.values()
    report={'before_sha256':hashlib.sha256(proof.V2.read_bytes()).hexdigest(),
            'after_sha256':hashlib.sha256(proof.LILT.read_bytes()).hexdigest()}
    # Free terminals are sampled inside their soft corners, not at the crown's
    # single baseline extremum. Counters/bars are avoided at the waist sample.
    samples={'H':(274,710,0),'n':(274,6,0),'m':(274,6,0),'h':(274,6,0),
             'r':(274,6,0),'i':(274,542,0),'l':(300,734,0),'j':(300,542,0),
             'f':(274,6,0),'P':(128,6,0),'R':(128,6,0),'J':(588,710,0),
             'U':(350,710,0),'M':(200,6,0),'N':(200,6,0),'4':(350,710,-1)}
    report['free_terminals']={}
    for char,(waist_y,end_y,index) in samples.items():
        pair={label:{'waist':round(widths(face,char,waist_y)[index],2),
                     'end':round(widths(face,char,end_y)[index],2)}
              for label,face in faces.items()}
        now=pair['v3']
        assert 104<=now['waist']<=115,(char,pair)
        assert 143<=now['end']<=155,(char,pair)
        assert 35<=now['end']-now['waist']<=43,(char,pair)
        report['free_terminals'][char]={'waist_y':waist_y,'end_y':end_y,**pair}
    for char in 'nmh':
        assert all(145<=w<=155 for w in widths(after,char,6)),char
    for char in 'lj':
        for dimension in ('waist','end'):
            assert abs(report['free_terminals'][char]['v3'][dimension]-
                       report['free_terminals']['i']['v3'][dimension])<.2,(char,dimension)

    # Attached ends are transitions into bowls, bends, bars, or diagonals.
    # Record their actual scanlines rather than pretending they are free caps.
    report['attached_transitions']={}
    for char,waist_y,end_y,index in [('B',208,110,0),('D',358,110,0),
                                    ('a',224,170,-1),('t',274,688,0),('1',300,125,0)]:
        pair={label:{'waist':round(widths(face,char,waist_y)[index],2),
                     'transition':round(widths(face,char,end_y)[index],2)}
              for label,face in faces.items()}
        assert pair['v3']['waist']<pair['v2']['waist']-8,(char,pair)
        assert pair['v3']['transition']>pair['v3']['waist']+5,(char,pair)
        report['attached_transitions'][char]={'waist_y':waist_y,'transition_y':end_y,**pair}

    report['joins']={}
    for char in 'bdpqg':
        row=widths(after,char,274)
        assert len(row)==2,(char,row)
        join,far=row if char in 'bp' else row[::-1]
        assert 106<=join<=114 and 124<=far<=132,(char,row)
        report['joins'][char]={'join':round(join,2),'far_side':round(far,2)}
    clip=pathops.Path();clip.moveTo(200,-40);clip.lineTo(390,-40)
    clip.lineTo(390,60);clip.lineTo(200,60);clip.close()
    assert pathops.op(glyph(after,'g'),clip,pathops.PathOp.INTERSECTION).bounds[1]==-12
    assert list(glyph(after,'S').bounds[::2])==[26,625]
    for char,count in [('k',1),('K',1),('R',2),('G',1),('u',1),('Ţ',1),('į',2),('ų',1)]:
        assert len(list(glyph(after,char).contours))==count,char
    report['retained_repairs']='Open bowl joins, -12 g bowl, balanced S, continuous k/K/R/G; attached accents union cleanly.'

    rotated=glyph(after,'n').transform(-1,0,0,-1,632,548)
    difference=pathops.op(rotated,glyph(after,'u'),pathops.PathOp.XOR)
    assert abs(difference.area)>1000,'u is still a rotated n'
    report['u']={'difference_from_rotated_n_units2':round(abs(difference.area),2),
                 'lower_right_at_y100':{label:round(widths(face,'u',100)[-1],2) for label,face in faces.items()}}
    assert report['u']['lower_right_at_y100']['v3']>report['u']['lower_right_at_y100']['v2']+12

    report['a_spacing']={}
    for label,face in faces.items():
        data=(proof.V2 if label=='v2' else proof.LILT).read_bytes()
        run=shape(data,'an')
        rsb=face['hmtx']['a'][0]-glyph(face,'a').bounds[2]
        gap=run[0][1]+glyph(face,'n').bounds[0]-glyph(face,'a').bounds[2]
        report['a_spacing'][label]={'advance':face['hmtx']['a'][0],'right_sidebearing':rsb,
                                   'an_horizontal_ink_gap':gap}
    assert report['a_spacing']['v3']['right_sidebearing']==36
    assert report['a_spacing']['v3']['an_horizontal_ink_gap']>=75

    preserved='02356789:ceosQ@$§'
    for char in preserved:
        n=after.getBestCmap()[ord(char)]
        assert after['hmtx'][n]==before['hmtx'][n],char
        assert after['glyf'][n].compile(after['glyf'])==before['glyf'][n].compile(before['glyf']),char
    assert after.getBestCmap()==before.getBestCmap()
    assert kerning_xml(after)==kerning_xml(before)
    report['preserved_outlines']=preserved
    report['coverage_and_kerning']='Identical to v2; regenerated mark anchors and a-family advances.'
    validation=json.loads((OUT/'validation.json').read_text())
    assert validation['font_sha256']==report['after_sha256'],'Run validate.py on the current font first.'
    report['clocks']=validation['clocks']
    report['phase_counter_minima']={char:{p:v[p]['minimum_sampled_counter_area_px2'] for p in ('dark','light')}
        for char,v in validation['phase_counters']['measurements']['glyphs'].items()}
    (OUT/'drawing-review-v3.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    print('PASS: coherent terminals, attached transitions, u weight, a spacing, retained repairs and clock layout.')


def text(im,x,y,s,size=22,face='sans',color=proof.INK,weight=400):
    return proof.shaped_text(im,x,y,s,size,face,color,weight)


def credit(im,y):
    text(im,55,y,'Supporting text: Exposure Sans V2, modified Inter by Rasmus Andersson and The Inter Project Authors.',17,color=proof.MUTED)
    text(im,55,y+28,'Copyright (c) 2016 The Inter Project Authors. SIL OFL 1.1. Lilt is original drawing under MIT.',17,color=proof.MUTED)


def comparison():
    im=Image.new('RGB',(1800,1740),proof.PAPER);d=ImageDraw.Draw(im)
    text(im,55,64,'Exciting Lilt / drawing review 03',34,'lilt')
    text(im,55,110,'One glyphic voice. Quieter feet. Curves that belong together.',23)
    d.line((900,150,900,1500),fill='#cbd1c1',width=1)
    for x,face,label in [(55,'v2','V2 / PRESERVED'),(955,'lilt','V3 / COHERENCE PASS')]:
        text(im,x,176,label,16,weight=600)
        for y,size,s in [(306,110,'Hello, Lilt.'),(408,87,'minimum  u n'),(508,86,'l i j f t g ß'),
                         (618,85,'B D P R H'),(727,85,'J U M N Y'),(836,86,'a an na fan'),
                         (972,100,'14:41 10:08'),(1118,61,'Good things ahead.'),
                         (1203,44,'A bright beginning.'),(1266,32,'Bring your people together.'),
                         (1320,24,'Hello, Lilt. A little more life. 14:41'),
                         (1358,17,'Hello, Lilt. an annual minimum. bag dog pub'),
                         (1434,32,'Ĺ Ľ Ţ į ų · À bientôt. ¡Qué alegría!')]:
            text(im,x,y,s,size,face)
    text(im,55,1544,'Stem ends ≈150 / waist 110 · Drawn u · a right sidebearing 13 → 36 units',23)
    text(im,55,1587,'Clock advances stay fixed. This is a drawing revision; selection of the OS’s signature face remains open.',20)
    credit(im,1647)
    text(im,55,1710,'HarfBuzz / FreeType composition. See coherence-at-size-v3.png for the shipping rasterizer.',17,color=proof.MUTED)
    im.save(OUT/'drawing-review-v3.png')


def details():
    im=Image.new('RGB',(2300,1530),proof.PAPER)
    for x,face,label in [(55,'v2','V2 / PRESERVED'),(1205,'lilt','V3 / SOFT TERMINALS AND DRAWN TRANSITIONS')]:
        text(im,x,54,label,18,weight=600)
        text(im,x,660,'liu',700,face)
        text(im,x,1370,'aR',700,face)
    credit(im,1445)
    text(im,55,1511,'700px HarfBuzz / FreeType detail. The separate native-size sheet is the reading-size evidence.',17,color=proof.MUTED)
    im.save(OUT/'terminal-detail-v3.png')


def shipping():
    binary=render_harness.harness_binary()
    strings=['Hello, Lilt. A little more life.',
             'an annual minimum.  bag dog pub',
             'B D P R J U M N  Il1  14:41 10:08',
             'Good things ahead.']
    with tempfile.TemporaryDirectory(prefix='lilt-coherence-') as td:
        td=Path(td);jobs=[];rows=[]
        for polarity in ('dark','light'):
            for size in (17,24,32,48):
                for s in strings:
                    pair=[]
                    for label,p in [('v2',proof.V2),('v3',proof.LILT)]:
                        out=td/f'{len(jobs)}.ppm'
                        jobs.append({'font':str(p),'text':s,'size_px':size,'polarity':polarity,
                                     'padding_px':8,'out':str(out)})
                        pair.append(out)
                    rows.append((polarity,size,s,pair))
        batch=td/'jobs.json';batch.write_text(json.dumps({'jobs':jobs}))
        subprocess.run([str(binary),'--batch',str(batch)],check=True,capture_output=True)
        im=Image.new('RGB',(2200,2700),'#eeeeee');y=38
        text(im,24,y,'Native shipping rasterizer / zero tracking',24)
        y+=48
        text(im,215,y,'V2 / PRESERVED',18);text(im,1205,y,'V3 / REVISED',18)
        y+=22
        for polarity,size,s,pair in rows:
            raw=[Image.open(p).convert('RGB') for p in pair]
            text(im,24,y+20,f'{size}px / {polarity}',15)
            for x,tile in zip((215,1205),raw):
                assert tile.width<970,(s,size,tile.size)
                im.paste(tile,(x,y))
            y+=max(t.height for t in raw)+10
        y+=25
        credit(im,y);y+=65
        assert y<=im.height,y
        im.crop((0,0,im.width,y)).save(OUT/'coherence-at-size-v3.png')
        # Labelled enlargement keeps the actual 17px coverage pixels visible.
        chosen=[row for row in rows if row[1]==17 and row[0]=='dark']
        im=Image.new('RGB',(3300,2050),'#eeeeee');y=50
        text(im,35,y,'17px / 5× nearest-neighbour enlargement of shipping-renderer pixels',27);y+=50
        for _,_,s,pair in chosen:
            text(im,35,y,s,20);y+=22
            for label,p in zip(('V2','V3'),pair):
                raw=Image.open(p);tile=raw.resize((raw.width*5,raw.height*5),Image.Resampling.NEAREST)
                text(im,35,y+35,label,21)
                assert tile.width+115<=im.width
                im.paste(tile,(115,y));y+=tile.height+12
            y+=18
        credit(im,y+15);y+=80
        assert y<=im.height,y
        im.crop((0,0,im.width,y)).save(OUT/'reading-floor-v3.png')
        (OUT/'coherence-at-size-v3.json').write_text(json.dumps({
            'harness_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),
            'font_sha256':{label:hashlib.sha256(p.read_bytes()).hexdigest() for label,p in [('v2',proof.V2),('v3',proof.LILT)]},
            'sizes_px':[17,24,32,48],'polarities':['dark','light'],'strings':strings,
            'tracking':0,'native_jobs':len(jobs),'enlargement':'5x nearest-neighbour, from the native 17px render'},indent=2)+'\n')


if __name__=='__main__':
    measure();comparison();details();shipping()
    print('Wrote v2/v3 comparison, 700px details, native size sheet and labelled 17px enlargement.')
