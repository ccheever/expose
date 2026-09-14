#!/usr/bin/env python3
"""Make the type specimen, complete glyph atlases and real renderer proofs."""
# @ref LLP 0092#original-02-optical-masters — paragraphs before enlarged letterforms
from __future__ import annotations

from functools import lru_cache
import json
import math
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
import freetype
import uharfbuzz as hb

from build import ROOT, DEFAULT_OUT, STYLES

OUT=DEFAULT_OUT
INK='#27322e';MUTED='#64736b';PAPER='#f7f8f3';RULE='#d5ded3';ACCENT='#586d4b'
READING=('At the end of the street, the bakery was still open. A few people waited for coffee while someone swept '
    'the pavement. We had no particular reason to hurry. It was enough to walk, talk, and notice what was there.')


@lru_cache(maxsize=96)
def faces(size,style):
    file=OUT/f'ExposureSansOriginal02-{style}.ttf'
    ft=freetype.Face(str(file));ft.set_pixel_sizes(0,size)
    hf=hb.Font(hb.Face(file.read_bytes()));hf.scale=(size*64,size*64)
    return ft,hf


def run(text,size,style='Regular',tabular=False):
    ft,hf=faces(size,style);b=hb.Buffer();b.add_str(text);b.guess_segment_properties()
    hb.shape(hf,b,{'tnum':tabular})
    return ft,b


def width(text,size,style='Regular'):
    return sum(p.x_advance for p in run(text,size,style)[1].glyph_positions)/64


def text(im,x,y,string,size=24,style='Regular',color=INK,tabular=False):
    ft,b=run(string,size,style,tabular);advance=0
    for info,p in zip(b.glyph_infos,b.glyph_positions):
        gx=x+advance+p.x_offset/64;floor_x=math.floor(gx)
        ft.set_transform(freetype.Matrix(65536,0,0,65536),freetype.Vector(round((gx-floor_x)*64),p.y_offset))
        ft.load_glyph(info.codepoint,freetype.FT_LOAD_RENDER|freetype.FT_LOAD_NO_HINTING)
        bm=ft.glyph.bitmap
        if bm.width and bm.rows:
            raw=bytes(bm.buffer)
            mask=Image.frombytes('L',(bm.width,bm.rows),b''.join(raw[r*bm.pitch:r*bm.pitch+bm.width] for r in range(bm.rows)))
            box=(floor_x+ft.glyph.bitmap_left,round(y-ft.glyph.bitmap_top))
            assert box[0]>=0 and box[1]>=0 and box[0]+mask.width<=im.width and box[1]+mask.height<=im.height,(string,box,mask.size)
            im.paste(color,box,mask)
        advance+=p.x_advance/64
    return advance


def paragraph(im,x,y,string,max_width,size=26,leading=41,style='Regular',color=INK):
    line=''
    for word in string.split():
        test=(line+' '+word).strip()
        if width(test,size,style)>max_width and line:
            text(im,x,y,line,size,style,color);y+=leading;line=word
        else:line=test
    if line:text(im,x,y,line,size,style,color)
    return y+leading


def poster():
    im=Image.new('RGB',(1600,1900),PAPER);d=ImageDraw.Draw(im)
    def rule(y):d.line((80,y,1520,y),fill=RULE,width=1)
    text(im,80,73,'Exposure Sans',30,'Medium')
    text(im,1230,71,'ORIGINAL / 02',18,'Medium',MUTED)
    rule(112)
    text(im,80,181,'AN ORIGINAL TYPEFACE FOR EVERYDAY READING',17,'Medium',MUTED)
    text(im,71,326,'Room for what',119)
    text(im,71,455,'matters.',119)
    text(im,80,516,'Quiet by nature. A little itself.',29,color=MUTED)
    text(im,1240,358,'ag',144,color=ACCENT)
    text(im,1199,415,'A closer look.',18,color=MUTED)
    text(im,1199,444,'A softer join.',18,color=MUTED)
    rule(564)

    text(im,80,619,'01 / READING',16,'Medium',MUTED)
    text(im,80,686,'The long way home',43,'Medium')
    y=paragraph(im,80,745,READING,810,27,42)
    text(im,80,y+29,'Ordinary words. Comfortable company.',22,color=MUTED)
    d.rounded_rectangle((1010,606,1520,1027),radius=16,fill='#e7ede3')
    text(im,1044,647,'02 / INTERFACE',15,'Medium',MUTED)
    text(im,1044,703,'Today',35,'Semibold')
    text(im,1044,740,'Monday, September 14',19,color=MUTED)
    d.line((1044,766,1486,766),fill='#cbd6c7')
    text(im,1044,801,'Grocery list',22,'Medium')
    text(im,1044,832,'Milk, coffee, bread',19,color=MUTED)
    text(im,1044,890,'A note for later',22,'Medium')
    text(im,1044,921,'Take the long way home.',19,color=MUTED)
    d.line((1044,949,1486,949),fill='#cbd6c7')
    text(im,1044,988,'10:48',24,'Medium',tabular=True)
    text(im,1417,987,'86%',21,'Medium',tabular=True)
    rule(1075)

    text(im,80,1125,'03 / FOUR WEIGHTS',16,'Medium',MUTED)
    for i,style in enumerate(STYLES):
        y=1197+i*67
        text(im,80,y-3,f'{style} / {STYLES[style]}',19,color=MUTED)
        text(im,420,y,'Something worth saying.',43,style)
    rule(1448)
    text(im,80,1498,'04 / THE LETTERFORMS',16,'Medium',MUTED)
    text(im,78,1570,'ABCDEFGHIJKLMNOPQRSTUVWXYZ',57)
    text(im,78,1642,'abcdefghijklmnopqrstuvwxyz',65)
    text(im,80,1715,'0123456789  & @ € £ $ %  “Hello.”',55)
    rule(1761)
    text(im,80,1810,'477 characters · Regular, Medium, Semibold, Bold · Original outlines throughout',20,color=MUTED)
    text(im,80,1844,'Exposure Sans Original 02 / Expose / September 2026',19,'Medium')
    text(im,80,1873,'A type specimen rendered with HarfBuzz and FreeType. Interface panel is a composition.',16,color=MUTED)
    im.save(OUT/'specimen.png')


def atlas(style):
    font=TTFont(OUT/f'ExposureSansOriginal02-{style}.ttf');cmap=font.getBestCmap()
    chars=[chr(cp) for cp in cmap if cp>=32 and not 0x2000<=cp<=0x200f and cp!=0x2060]
    cw,ch,cols=96,112,16
    im=Image.new('RGB',(cw*cols,math.ceil(len(chars)/cols)*ch+75),PAPER);d=ImageDraw.Draw(im)
    for i,c in enumerate(chars):
        x=i%cols*cw;y=i//cols*ch
        d.rectangle((x,y,x+cw,y+ch),outline=RULE)
        text(im,x+9,y+18,f'{ord(c):04X}',11,color=MUTED)
        if 0x300<=ord(c)<0x370:
            text(im,x+cw/2,y+73,c,58,style)
        else:
            w=width(c,56,style)
            text(im,x+(cw-w)/2,y+88,c,56,style)
    text(im,18,im.height-39,f'Exposure Sans Original 02 / {style} / Full mapped character inventory',19,'Medium')
    text(im,18,im.height-15,'All text uses the original typeface. Zero-width controls omitted from this visual atlas.',14,color=MUTED)
    im.save(OUT/f'glyph-atlas-{style}.png')


def raster_sheets():
    rows=[]
    for polarity in ['dark','light']:
        for style in ['Regular','Semibold','Bold']:
            for size in [12,14,16,17,18,20,28]:
                rows.append({'font':str((OUT/f'ExposureSansOriginal02-{style}.ttf').relative_to(ROOT)),
                    'text':'A quiet place for words. 10:48 86%  a e g m n 38',
                    'size':size,'polarity':polarity,'label':f'{style} - {size}px - {polarity} - original drawing'})
    spec={'out':'renderer-ladder.png','rows':rows,
        'note':'Native, unscaled output from the available Expose font harness; font hints are not interpreted by this rasterizer.'}
    (OUT/'renderer-ladder.json').write_text(json.dumps(spec,indent=2)+'\n')
    subprocess.run([sys.executable,str(ROOT/'scripts/fonts/exciting/review_sheets.py'),'--sheet',str(OUT/'renderer-ladder.json')],check=True,capture_output=True)


def inventory():
    cmap=TTFont(OUT/'ExposureSansOriginal02-Regular.ttf').getBestCmap()
    data=[{'codepoint':cp,'character':chr(cp),'glyph':g} for cp,g in sorted(cmap.items())]
    (OUT/'character-set.json').write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')


def shape_review():
    im=Image.new('RGB',(1700,1600),PAPER);d=ImageDraw.Draw(im)
    text(im,54,63,'Exposure Sans Original 02',32,'Medium')
    text(im,54,101,'Two optical masters. A continuous weight range.',22,color=MUTED)
    for i,style in enumerate(STYLES):
        y=149+i*350
        text(im,54,y+28,style+' / '+str(STYLES[style]),19,'Medium',MUTED)
        text(im,49,y+133,'hamburgefontsiv minimum',88,style)
        text(im,54,y+224,'a e g m n 9 & @ Q   Il1   © ® ™  ½',64,style)
        text(im,54,y+283,'Avery · Illinois · little · minimum · $38.25 · billie@fieldnotes.email',29,style)
        d.line((54,y+321,1646,y+321),fill=RULE)
    text(im,54,1573,'HarfBuzz / unhinted FreeType. Enlarged forms are diagnostic; the product scenes decide small-text use.',17,color=MUTED)
    im.save(OUT/'shape-review.png')


if __name__=='__main__':
    poster();atlas('Regular');atlas('Bold');raster_sheets();inventory();shape_review()
    print('Wrote specimen, shape review, two glyph atlases, native renderer ladder and character set.')
