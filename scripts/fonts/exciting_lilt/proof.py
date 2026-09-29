#!/usr/bin/env python3
"""Produce the designed FreeType specimen and unscaled shipping-renderer ladder."""
# @ref LLP 0159#alternate-concept-exciting-lilt — distinguish design specimens from renderer evidence
# @ref LLP 0158#required-surfaces — credit Inter on every pairing specimen
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import math
from functools import lru_cache

from PIL import Image,ImageDraw,ImageFont
from fontTools.ttLib import TTFont
import freetype
import uharfbuzz as hb

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'fonts/exciting-lilt'
LILT=OUT/'ExcitingLilt-Bold.ttf'
SANS=ROOT/'fonts/exposure-sans/versions/ExposureSans-V2.ttf'
OLD=ROOT/'fonts/exciting/handoff/Exciting-Regular-v15.ttf'
V1=OUT/'versions/v1/ExcitingLilt-Bold.ttf'
V2=OUT/'versions/v2/ExcitingLilt-Bold.ttf'
V3=OUT/'versions/v3/ExcitingLilt-Bold.ttf'
V4=OUT/'versions/v4/ExcitingLilt-Bold.ttf'
V5=OUT/'versions/v5/ExcitingLilt-Bold.ttf'
V6=OUT/'versions/v6/ExcitingLilt-Bold.ttf'
V7=OUT/'versions/v7/ExcitingLilt-Bold.ttf'
V8=OUT/'versions/v8/ExcitingLilt-Bold.ttf'
V9=OUT/'versions/v9/ExcitingLilt-Bold.ttf'
FACES={'lilt':LILT,'sans':SANS,'old':OLD,'v1':V1,'v2':V2,'v3':V3,'v4':V4,'v5':V5,'v6':V6,'v7':V7,'v8':V8,'v9':V9}
INK='#203d31';PAPER='#f3f0e6';MUTED='#52645a'


def font(size,face='lilt',weight=400):
    path=FACES[face]
    f=ImageFont.truetype(str(path),size)
    if face=='sans':
        axes=TTFont(path)['fvar'].axes
        f.set_variation_by_axes([weight if a.axisTag=='wght' else min(32,max(14,size)) if a.axisTag=='opsz' else a.defaultValue for a in axes])
    return f


@lru_cache(maxsize=64)
def shaping_font(size,face,weight):
    path=FACES[face]
    ft=freetype.Face(str(path));ft.set_pixel_sizes(0,size)
    hf=hb.Font(hb.Face(path.read_bytes()));hf.scale=(size*64,size*64)
    if face=='sans':
        variations={'wght':weight,'opsz':min(32,max(14,size))}
        hf.set_variations(variations)
        ft.set_var_design_coords([variations.get(a.axisTag,a.defaultValue) for a in TTFont(path)['fvar'].axes])
    return ft,hf


def shaped_text(im,x,y,s,size,face,color,weight):
    """HarfBuzz positions reach FreeType before rasterization, including fractions."""
    ft,hf=shaping_font(size,face,weight)
    buf=hb.Buffer();buf.add_str(s);buf.guess_segment_properties();hb.shape(hf,buf)
    advance=0
    for info,pos in zip(buf.glyph_infos,buf.glyph_positions):
        gx=x+advance+pos.x_offset/64
        floor_x=math.floor(gx)
        ft.set_transform(freetype.Matrix(65536,0,0,65536),freetype.Vector(round((gx-floor_x)*64),pos.y_offset))
        ft.load_glyph(info.codepoint,freetype.FT_LOAD_RENDER|freetype.FT_LOAD_NO_HINTING)
        bitmap=ft.glyph.bitmap
        if bitmap.width and bitmap.rows:
            raw=bytes(bitmap.buffer)
            mask=Image.frombytes('L',(bitmap.width,bitmap.rows),b''.join(raw[r*bitmap.pitch:r*bitmap.pitch+bitmap.width] for r in range(bitmap.rows)))
            box=(floor_x+ft.glyph.bitmap_left,round(y-ft.glyph.bitmap_top))
            assert box[0]>=0 and box[1]>=0 and box[0]+mask.width<=im.width and box[1]+mask.height<=im.height,(s,box,mask.size)
            im.paste(color,box,mask)
        advance+=pos.x_advance/64
    return advance


def poster():
    im=Image.new('RGB',(1600,1900),PAPER);d=ImageDraw.Draw(im)
    def text(x,y,s,size=24,face='sans',color=INK,weight=400):
        shaped_text(im,x,y,s,size,face,color,weight)
    def line(y):d.line((80,y,1520,y),fill='#cbd1c1',width=1)
    text(80,70,'Exciting Lilt',34,'lilt')
    text(1232,68,'ORIGINAL DRAWING / 10',15,weight=600)
    line(99)
    text(80,161,'A NEW DISPLAY VOICE FOR EXPOSE',16,weight=600)
    text(74,305,'A little more',152,'lilt')
    text(74,458,'life on screen.',152,'lilt')
    text(80,519,'Generous curves. Clear words. A little lift.',27)
    text(80,558,'An original typeface for welcome screens, clocks, and the moments that matter.',21,color=MUTED)
    panels=[(80,'#203d31'),(572,'#ded7ee'),(1064,'#f0d5c6')]
    for x,c in panels:d.rounded_rectangle((x,611,x+456,1206),radius=27,fill=c)
    lime='#eff4c0';purple='#342c45';brown='#5b3028'
    text(115,660,'LOCK SCREEN',15,color=lime,weight=600)
    text(169,752,'Monday, September 14',19,color=lime)
    text(130,870,'10:08',119,'lilt',lime)
    text(147,1005,'Make room',39,'lilt',lime)
    text(136,1051,'for a good day.',39,'lilt',lime)
    d.rounded_rectangle((260,1177,356,1182),radius=3,fill=lime)
    text(607,660,'A FRESH START',15,color=purple,weight=600)
    text(602,807,'Hello,',88,'lilt',purple)
    text(602,897,'you.',88,'lilt',purple)
    for j,s in enumerate(['Your people, your projects, your','little everyday things. All together.']):text(609,965+j*30,s,21,color=purple)
    d.rounded_rectangle((607,1070,991,1127),radius=29,fill=purple)
    text(632,1106,'Make yourself at home →',22,color='#ded7ee',weight=600)
    text(1099,660,'RECOVERY',15,color=brown,weight=600)
    text(1094,813,'Let’s get',62,'lilt',brown)
    text(1094,882,'you back.',62,'lilt',brown)
    for j,s in enumerate(['Something interrupted startup.','Your files are safe. A restart should','get things moving again.']):text(1100,965+j*30,s,20,color=brown)
    d.rounded_rectangle((1099,1070,1275,1127),radius=29,fill=brown)
    text(1123,1106,'Restart →',22,color='#f0d5c6',weight=600)
    text(80,1275,'THE ALPHABET',15,weight=600)
    text(78,1350,'ABCDEFGHIJKLMNOPQRSTUVWXYZ',67,'lilt')
    text(78,1429,'abcdefghijklmnopqrstuvwxyz',70,'lilt')
    text(78,1508,'0123456789 & @ € £ $ % ! ?',68,'lilt')
    line(1557)
    text(80,1610,'À bientôt. ¡Qué alegría! Schön, dass du da bist. Đurđa.',38,'lilt')
    text(80,1661,'Round bowls · Soft flared terminals · Tabular figures · 364 characters · 17px and above',19,color=MUTED)
    line(1710)
    text(80,1755,'Exciting Lilt is original drawing. This is a concept specimen, not a running OS screenshot.',18)
    text(80,1790,'Supporting text: Exposure Sans V2, a modified version of Inter by Rasmus Andersson and The Inter Project Authors.',17,color=MUTED)
    text(80,1819,'Copyright (c) 2016 The Inter Project Authors. SIL Open Font License 1.1. Specimen rendered with FreeType / HarfBuzz.',17,color=MUTED)
    text(80,1864,'EXPOSE / SEPTEMBER 2026',14,weight=600)
    im.save(OUT/'specimen.png')


def atlas():
    cmap=TTFont(LILT).getBestCmap()
    chars=[chr(cp) for cp in cmap if cp>=32 and not (0x2000<=cp<=0x200f)]
    cols=16;cw=90;ch=112
    im=Image.new('RGB',(cols*cw,((len(chars)+cols-1)//cols)*ch+70),PAPER);d=ImageDraw.Draw(im)
    for i,c in enumerate(chars):
        x=(i%cols)*cw;y=(i//cols)*ch
        d.rectangle((x,y,x+cw,y+ch),outline='#d9dccf')
        d.text((x+9,y+6),f'{ord(c):04X}',font=font(11,'sans'),fill=MUTED)
        f=font(56)
        if 0x300<=ord(c)<=0x36f:
            # Zero-advance marks straddle their attachment origin.
            d.text((x+cw/2,y+77),c,font=f,fill=INK,anchor='ls')
        else:d.text((x+cw/2,y+83),c,font=f,fill=INK,anchor='ms')
    d.text((12,im.height-51),'Exciting Lilt / full mapped inventory. Labels: Exposure Sans, modified Inter.',font=font(14,'sans'),fill=MUTED)
    d.text((12,im.height-28),'Inter: Rasmus Andersson & The Inter Project Authors, copyright (c) 2016. SIL OFL 1.1.',font=font(14,'sans'),fill=MUTED)
    im.save(OUT/'glyph-atlas.png')


def renderer():
    rows=[]
    def row(label,text,size,polarity='dark',face=LILT):
        rows.append({'label':label,'text':text,'size':size,'polarity':polarity,'font':str(face.relative_to(ROOT))})
    for polarity in ['dark','light']:
        for size in [17,20,24,32,48,64,96]:
            row(f'Lilt {size}px {polarity} / zero tracking','Battery at 4%. 10:08',size,polarity)
        row(f'Lilt accent coverage / {polarity}','À bientôt. ¡Qué alegría! Ď Ģ Ľ Ť',32,polarity)
        row(f'Lilt confusion set / {polarity}','Il1 O0 a o rn m c e 6 9 3 8 4',32,polarity)
    row('Lilt / new concept','A bright beginning.',48)
    row('Exciting / existing v15','A bright beginning.',48,face=OLD)
    row('Exposure Sans V2 / modified Inter','All your everyday things. A little more together.',22,face=SANS)
    row('Source credit','Exposure Sans is a modified version of Inter.',14,face=SANS)
    row('Source credit','Created by Rasmus Andersson and The Inter Project Authors.',14,face=SANS)
    row('Source credit','Copyright (c) 2016 The Inter Project Authors. SIL OFL 1.1.',14,face=SANS)
    spec={'out':'renderer-ladder.png','rows':rows,'note':'Unscaled shipping-rasterizer proof; no display tracking. Exposure Sans is modified Inter, copyright (c) 2016 The Inter Project Authors, created by Rasmus Andersson and contributors, SIL OFL 1.1.'}
    (OUT/'renderer-ladder.json').write_text(json.dumps(spec,indent=2,ensure_ascii=False)+'\n')
    subprocess.run([sys.executable,str(ROOT/'scripts/fonts/exciting/review_sheets.py'),'--sheet',str(OUT/'renderer-ladder.json')],check=True)


if __name__=='__main__':
    poster();atlas();renderer()
    print('Wrote specimen.png, glyph-atlas.png and renderer-ladder.png')
