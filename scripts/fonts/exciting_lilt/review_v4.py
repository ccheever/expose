#!/usr/bin/env python3
"""Measure and proof the terminal/colour revision against the preserved v3."""
# @ref LLP 0159#lilt-v4-terminal-and-colour-review — inspect ends in words and at scale
from __future__ import annotations

import hashlib
import itertools
import json
from pathlib import Path
import subprocess
import tempfile

from PIL import Image, ImageDraw
from fontTools.ttLib import TTFont
import pathops

import proof
from review_v2 import kerning_xml, sections, widths, render_harness
from review_v3 import glyph, text, credit
from validate import shape

# Historical: targets the preserved v4 binaries now that v5 is current.
OUT=proof.OUT/'versions/v4'
FONTS={'v3':proof.V3,'v4':proof.V4}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def measure():
    faces={label:TTFont(path) for label,path in FONTS.items()}
    before,after=faces.values()
    report={'font_sha256':{label:sha(path) for label,path in FONTS.items()},
            'measurement_note':'Built TTF outlines; end samples are 6 units inside the curved face.'}
    # Probe every free arm, including the smaller crossbars and inherited z.
    # The named point selects one stroke when the scanline crosses several.
    horizontal={
        'E':[(561,669),(508,362),(577,47)],'F':[(551,669),(496,362)],
        'L':[(556,48)],'T':[(21,667),(630,667)],
        'I':[(41,44),(319,44),(41,672),(319,672)],
        'Z':[(54,669),(618,47)],'z':[(46,505),(507,43)],
        'f':[(18,505),(349,505)],'t':[(19,505),(359,505)],
        'G':[(420,331)],'1':[(115,46),(573,46)],
        '2':[(599,47)],'5':[(558,668)],'7':[(41,667)],'4':[(616,204)]}
    report['horizontal_ends']={}
    for char,points in horizontal.items():
        measurements=[]
        for x,y in points:
            pair={}
            for label,face in faces.items():
                spans=sections(glyph(face,char).transform(0,-1,1,0,0,0),-x)
                matching=[(a,b) for a,b in spans if a<y<b]
                assert len(matching)==1,(char,x,y,spans)
                a,b=matching[0];pair[label]=round(b-a,2)
            assert pair['v4']>=pair['v3']+8,(char,x,pair)
            measurements.append({'x':x,'select_y':y,'thickness':pair})
        report['horizontal_ends'][char]=measurements

    diagonal=[('v',542,[0,1]),('w',542,[0,1]),('x',542,[0,1]),('x',6,[0,1]),
              ('y',542,[0,1]),('A',6,[0,1]),('V',710,[0,1]),('W',710,[0,1]),
              ('X',710,[0,1]),('X',6,[0,1]),('Y',710,[0,1]),
              ('K',710,[-1]),('K',6,[-1]),('k',542,[-1]),('k',6,[-1]),
              ('7',6,[0]),('4',710,[0])]
    report['diagonal_ends']=[]
    for char,y,indices in diagonal:
        pair={label:[round(widths(face,char,y)[i],2) for i in indices]
              for label,face in faces.items()}
        assert all(b>a+8 for a,b in zip(pair['v3'],pair['v4'])),(char,y,pair)
        report['diagonal_ends'].append({'glyph':char,'y':y,'span_indices':indices,**pair})

    samples={'H':(274,710,0),'n':(274,6,0),'m':(274,6,0),'h':(274,6,0),
             'r':(274,6,0),'i':(274,542,0),'l':(300,734,0),'j':(300,542,0),
             'f':(274,6,0),'P':(128,6,0),'R':(128,6,0),'J':(588,710,0),
             'U':(350,710,0),'M':(200,6,0),'N':(200,6,0),'4':(350,710,-1)}
    report['uprights']={}
    for char,(waist_y,end_y,index) in samples.items():
        pair={label:{'waist':round(widths(face,char,waist_y)[index],2),
                     'end':round(widths(face,char,end_y)[index],2)}
              for label,face in faces.items()}
        assert 115<=pair['v4']['waist']<=125,(char,pair)
        assert 149<=pair['v4']['end']<=160,(char,pair)
        assert 31<=pair['v4']['end']-pair['v4']['waist']<=37,(char,pair)
        report['uprights'][char]={'waist_y':waist_y,'end_y':end_y,**pair}
    report['word_colour']={char:{label:[round(w,2) for w in widths(face,char,274)]
                         for label,face in faces.items()} for char in 'onmhu'}
    report['bowled_capital_uprights']={char:{label:round(widths(face,char,y)[0],2)
                                    for label,face in faces.items()}
                                    for char,y in [('B',208),('D',358),('P',479),('R',479)]}
    for char,pair in report['bowled_capital_uprights'].items():
        assert 121<=pair['v4']<=124,(char,pair)

    report['g_head']={}
    for label,face in faces.items():
        a,b=sections(glyph(face,'g'),542)[-1]
        c,d=sections(glyph(face,'g'),274)[-1]
        report['g_head'][label]={'head_width':round(b-a,2),'waist_width':round(d-c,2),
                                'outer_projection_beyond_waist':round(b-d,2)}
    assert report['g_head']['v4']['outer_projection_beyond_waist']<16
    assert report['g_head']['v4']['head_width']<=report['g_head']['v3']['head_width']+.2
    report['device_review']='Pending physical-device inspection; native rasterizer proofs are not device screenshots.'

    report['joins']={}
    for char in 'bdpqg':
        row=widths(after,char,274)
        assert len(row)==2,(char,row)
        join,far=row if char in 'bp' else row[::-1]
        assert 116<=join<=121 and 127<=far<=129,(char,row)
        report['joins'][char]={'join':round(join,2),'far_side':round(far,2)}
    clip=pathops.Path();clip.moveTo(200,-40);clip.lineTo(390,-40)
    clip.lineTo(390,60);clip.lineTo(200,60);clip.close()
    assert pathops.op(glyph(after,'g'),clip,pathops.PathOp.INTERSECTION).bounds[1]==-12
    assert glyph(after,'S').bounds[0]==26 and glyph(after,'S').bounds[2]==625
    for char,count in [('k',1),('K',1),('R',2),('G',1),('u',1),('ſ',1),('Ą',2),('Ţ',1),('į',2),('ų',1)]:
        assert len(list(glyph(after,char).contours))==count,char
    rotated=glyph(after,'n').transform(-1,0,0,-1,632,548)
    assert abs(pathops.op(rotated,glyph(after,'u'),pathops.PathOp.XOR).area)>1000
    run=shape(proof.V4.read_bytes(),'an')
    report['a_spacing']={'right_sidebearing':after['hmtx']['a'][0]-glyph(after,'a').bounds[2],
                         'an_horizontal_ink_gap':run[0][1]+glyph(after,'n').bounds[0]-glyph(after,'a').bounds[2]}
    assert report['a_spacing']['right_sidebearing']==36
    assert report['a_spacing']['an_horizontal_ink_gap']>=70
    report['retained_repairs']='Open bowl joins; g bowl at -12; S at 26/26; continuous k/K/R/G; drawn u; attached accents.'

    preserved='03689:ceosQ@$§'
    for char in preserved:
        n=after.getBestCmap()[ord(char)]
        assert after['glyf'][n].compile(after['glyf'])==before['glyf'][n].compile(before['glyf']),char
    assert after.getBestCmap()==before.getBestCmap()
    assert {n:v[0] for n,v in after['hmtx'].metrics.items()}=={n:v[0] for n,v in before['hmtx'].metrics.items()}
    assert kerning_xml(after)==kerning_xml(before)
    # Wider tips must still clear adjacent letters at the existing spacing.
    chars='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'
    report['pair_ink_clearance']={'pairs_per_version':len(chars)**2,'area_tolerance_units2':.1}
    for label,face in faces.items():
        paths={c:glyph(face,c) for c in chars};data=FONTS[label].read_bytes();collisions={}
        for a,b in itertools.product(chars,repeat=2):
            run=shape(data,a+b)
            assert len(run)==2,(label,a+b,run)
            dx=run[0][1];pa,pb=paths[a],paths[b]
            if pa.bounds[2]<=pb.bounds[0]+dx: continue
            overlap=pathops.op(pa,pb.transform(1,0,0,1,dx,0),pathops.PathOp.INTERSECTION)
            if abs(overlap.area)>.1: collisions[a+b]=round(abs(overlap.area),2)
        assert not collisions,(label,collisions)
        report['pair_ink_clearance'][label+'_collisions']=collisions
    report['preserved_outlines']=preserved
    report['layout']='All glyph advances, mapped coverage and kerning lookups identical to v3.'
    validation=json.loads((OUT/'validation.json').read_text())
    assert validation['font_sha256']==report['font_sha256']['v4'],'Run validate.py first.'
    report['clocks']=validation['clocks']
    report['phase_counter_minima']={char:{p:v[p]['minimum_sampled_counter_area_px2'] for p in ('dark','light')}
        for char,v in validation['phase_counters']['measurements']['glyphs'].items()}
    (OUT/'drawing-review-v4.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    print('PASS: horizontal/diagonal ends, fuller uprights, restrained g head, preserved repairs and layout.')


def comparison():
    im=Image.new('RGB',(2000,1890),proof.PAPER);d=ImageDraw.Draw(im)
    text(im,55,64,'Exciting Lilt / drawing review 04',34,'v4')
    text(im,55,110,'The same terminal language, in every direction. More even colour through words.',23)
    d.line((1000,148,1000,1650),fill='#cbd1c1',width=1)
    for x,face,label in [(55,'v3','V3 / PRESERVED'),(1055,'v4','V4 / TERMINALS AND COLOUR')]:
        text(im,x,176,label,16,weight=600)
        for y,size,s in [(308,112,'E F L T Z I'),(432,106,'v w x y k'),(558,100,'A V W X Y K'),
                         (698,112,'17:41  25'),(818,89,'Hello, little.'),
                         (933,75,'Hamburgefonstiv'),(1042,84,'nonono  lilil'),(1154,79,'bag dog pug'),
                         (1270,69,'Good things ahead.'),(1350,48,'A bright beginning.'),
                         (1413,32,'Bring your people together.'),(1460,24,'Hello, Lilt. A little more life. 17:41'),
                         (1496,17,'Good things ahead. an annual minimum. bag dog pub'),
                         (1562,35,'Ą À Ŵ Ý Ź · B D P R U M N'),(1632,48,'g q  ggg  going')]:
            advance=text(im,x,y,s,size,face)
            assert advance<930,(s,advance)
    text(im,55,1709,'Typical upright: 110 / 150 → 120 / 155 units · g head ≈150 · All advances unchanged',23)
    credit(im,1775)
    text(im,55,1850,'HarfBuzz / FreeType composition. The native-size sheet uses the shipping rasterizer.',17,color=proof.MUTED)
    im.save(OUT/'drawing-review-v4.png')


def details():
    im=Image.new('RGB',(2500,2190),proof.PAPER)
    for x,face,label in [(55,'v3','V3 / PRESERVED'),(1305,'v4','V4 / FITTED ENDS AND FULLER STRAIGHTS')]:
        text(im,x,54,label,18,weight=600)
        text(im,x,635,'Tv',700,face)
        text(im,x,1265,'gx',700,face)
        text(im,x,2030,'Df',700,face)
    credit(im,2110)
    text(im,55,2175,'700px HarfBuzz / FreeType detail. Physical-device review of the g head remains open.',17,color=proof.MUTED)
    im.save(OUT/'terminal-detail-v4.png')


def shipping():
    binary=render_harness.harness_binary()
    strings=['E F L T Z I  17:41  25',
             'Hamburgefonstiv  AVWXYK',
             'nonono lilil  Hello, little.',
             'Good things ahead. bag dog pug']
    with tempfile.TemporaryDirectory(prefix='lilt-v4-') as td:
        td=Path(td);jobs=[];rows=[]
        for polarity in ('dark','light'):
            for size in (17,24,32,48):
                for s in strings:
                    pair=[]
                    for path in FONTS.values():
                        out=td/f'{len(jobs)}.ppm'
                        jobs.append({'font':str(path),'text':s,'size_px':size,'polarity':polarity,
                                     'padding_px':8,'out':str(out)})
                        pair.append(out)
                    rows.append((polarity,size,s,pair))
        batch=td/'jobs.json';batch.write_text(json.dumps({'jobs':jobs}))
        subprocess.run([str(binary),'--batch',str(batch)],check=True,capture_output=True)
        im=Image.new('RGB',(2200,2800),'#eeeeee');y=38
        text(im,24,y,'Native shipping rasterizer / zero tracking',24);y+=48
        text(im,215,y,'V3 / PRESERVED',18);text(im,1205,y,'V4 / REVISED',18);y+=22
        for polarity,size,s,pair in rows:
            raw=[Image.open(p).convert('RGB') for p in pair]
            text(im,24,y+20,f'{size}px / {polarity}',15)
            for x,tile in zip((215,1205),raw):
                assert tile.width<970,(s,size,tile.size)
                im.paste(tile,(x,y))
            y+=max(t.height for t in raw)+10
        y+=25;credit(im,y);y+=65
        assert y<=im.height,y
        im.crop((0,0,im.width,y)).save(OUT/'coherence-at-size-v4.png')
        im=Image.new('RGB',(3300,2050),'#eeeeee');y=50
        text(im,35,y,'17px / 5× nearest-neighbour enlargement of shipping-renderer pixels',27);y+=50
        for _,_,s,pair in [row for row in rows if row[1]==17 and row[0]=='dark']:
            text(im,35,y,s,20);y+=22
            for label,p in zip(('V3','V4'),pair):
                raw=Image.open(p);tile=raw.resize((raw.width*5,raw.height*5),Image.Resampling.NEAREST)
                text(im,35,y+35,label,21)
                assert tile.width+115<=im.width
                im.paste(tile,(115,y));y+=tile.height+12
            y+=18
        credit(im,y+15);y+=80
        assert y<=im.height,y
        im.crop((0,0,im.width,y)).save(OUT/'reading-floor-v4.png')
        (OUT/'coherence-at-size-v4.json').write_text(json.dumps({
            'harness_sha256':sha(binary),'font_sha256':{label:sha(p) for label,p in FONTS.items()},
            'sizes_px':[17,24,32,48],'polarities':['dark','light'],'strings':strings,
            'tracking':0,'native_jobs':len(jobs),'enlargement':'5x nearest-neighbour, from the native 17px render',
            'device_review':'Not performed; these are native rasterizer outputs, not device screenshots.'},indent=2)+'\n')


if __name__=='__main__':
    measure();comparison();details();shipping()
    print('Wrote v3/v4 comparison, 700px details, 64 native renders and 17px enlargement.')
