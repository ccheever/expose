#!/usr/bin/env python3
"""Make the type specimen, complete glyph atlases and real renderer proofs."""
# @ref LLP 0092#original-03-multilingual-family — paragraphs before enlarged letterforms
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
    file=OUT/f'ExposureSansOriginal03-{style}.ttf'
    ft=freetype.Face(str(file));ft.set_pixel_sizes(0,size)
    hf=hb.Font(hb.Face(file.read_bytes()));hf.scale=(size*64,size*64)
    return ft,hf


def run(text,size,style='Regular',tabular=False,language=None):
    ft,hf=faces(size,style);b=hb.Buffer();b.add_str(text);b.guess_segment_properties()
    if language:b.language=language
    hb.shape(hf,b,{'tnum':tabular})
    return ft,b


def width(text,size,style='Regular'):
    return sum(p.x_advance for p in run(text,size,style)[1].glyph_positions)/64


def text(im,x,y,string,size=24,style='Regular',color=INK,tabular=False,language=None):
    ft,b=run(string,size,style,tabular,language);advance=0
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
    im=Image.new('RGB',(1600,2010),PAPER);d=ImageDraw.Draw(im)
    def rule(y):d.line((80,y,1520,y),fill=RULE,width=1)
    text(im,80,74,'Exposure Sans',30,'Medium')
    text(im,1250,71,'ORIGINAL / 03',18,'Medium',MUTED);rule(112)
    text(im,80,181,'A QUIET FAMILY, WITH MORE TO SAY',17,'Medium',MUTED)
    text(im,71,326,'Room for what',119)
    text(im,71,455,'matters.',119)
    text(im,80,524,'Quiet by nature. A little itself.',30,'Italic',MUTED)
    text(im,1240,351,'ag',144,'Italic',ACCENT)
    rule(572)
    text(im,80,627,'01 / EVERYDAY WORDS',16,'Medium',MUTED)
    text(im,80,693,'The long way home',42,'Medium')
    paragraph(im,80,750,READING,795,27,42)
    text(im,80,980,'Take your time. There is room.',27,'Italic',MUTED)
    d.rounded_rectangle((1010,615,1520,1024),radius=16,fill='#e7ede3')
    text(im,1044,659,'TODAY',15,'Medium',MUTED)
    text(im,1044,716,'A note for later',30,'Bold')
    text(im,1044,754,'Monday, September 14',19,color=MUTED)
    d.line((1044,781,1486,781),fill='#cbd6c7')
    text(im,1044,826,'Grocery list',22,'Medium')
    text(im,1044,859,'Milk, coffee, bread',19,color=MUTED)
    text(im,1044,918,'Take the long way home.',21,'Italic')
    text(im,1044,985,'10:48',24,'Medium',tabular=True)
    text(im,1417,984,'86%',21,'Medium',tabular=True);rule(1072)
    text(im,80,1124,'02 / FOUR WEIGHTS, UPRIGHT AND ITALIC',16,'Medium',MUTED)
    for i,(roman,italic) in enumerate([('Regular','Italic'),('Medium','MediumItalic'),('Semibold','SemiboldItalic'),('Bold','BoldItalic')]):
        y=1192+i*70
        text(im,80,y-3,f'{roman} / {STYLES[roman]}',18,color=MUTED)
        text(im,365,y,'Something worth saying.',37,roman)
        text(im,1000,y,'A softer voice.',37,italic)
    rule(1457)
    text(im,80,1510,'03 / MORE EVERYDAY LANGUAGES',16,'Medium',MUTED)
    text(im,78,1580,'Một ngày bình yên. Cà phê và những câu chuyện.',42)
    text(im,78,1653,'Μια ήσυχη μέρα. Λίγος χρόνος για όσα μετράνε.',42)
    text(im,78,1726,'Тихий вечер. Время для самого важного.',42)
    text(im,78,1799,'Доброго ранку. Її нове повідомлення.',42,'Italic')
    rule(1850)
    text(im,80,1899,'1,093 characters · Eight styles · Two variable fonts · Original outlines throughout',21,color=MUTED)
    text(im,80,1938,'Exposure Sans Original 03 / Expose / September 2026',20,'Medium')
    text(im,80,1974,'HarfBuzz + unhinted FreeType specimen. The interface panel is a composition.',17,color=MUTED)
    im.save(OUT/'specimen.png')


def atlas(style):
    font=TTFont(OUT/f'ExposureSansOriginal03-{style}.ttf');cmap=font.getBestCmap()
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
    text(im,18,im.height-39,f'Exposure Sans Original 03 / {style} / Full mapped character inventory',19,'Medium')
    text(im,18,im.height-15,'All text uses the original typeface. Zero-width controls omitted from this visual atlas.',14,color=MUTED)
    im.save(OUT/f'glyph-atlas-{style}.png')


def raster_sheets():
    rows=[]
    for polarity in ['dark','light']:
        for style in ['Regular','Bold','Italic','BoldItalic']:
            for size in [12,14,16,17,18,20,28]:
                rows.append({'font':str((OUT/f'ExposureSansOriginal03-{style}.ttf').relative_to(ROOT)),
                    'text':'A quiet place for words. 10:48 86%  a e g m n 38',
                    'size':size,'polarity':polarity,'label':f'{style} - {size}px - {polarity} - original drawing'})
    spec={'out':'renderer-ladder.png','rows':rows,
        'note':'Native, unscaled output from the available Expose font harness; font hints are not interpreted by this rasterizer.'}
    (OUT/'renderer-ladder.json').write_text(json.dumps(spec,indent=2)+'\n')
    subprocess.run([sys.executable,str(ROOT/'scripts/fonts/exciting/review_sheets.py'),'--sheet',str(OUT/'renderer-ladder.json')],check=True,capture_output=True)


def inventory():
    cmap=TTFont(OUT/'ExposureSansOriginal03-Regular.ttf').getBestCmap()
    data=[{'codepoint':cp,'character':chr(cp),'glyph':g} for cp,g in sorted(cmap.items())]
    (OUT/'character-set.json').write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')


def shape_review():
    im=Image.new('RGB',(1700,1600),PAPER);d=ImageDraw.Draw(im)
    text(im,54,63,'Exposure Sans Original 03',32,'Medium')
    text(im,54,101,'Four source masters. Two continuous weight ranges.',22,color=MUTED)
    for i,style in enumerate(['Regular','Bold','Italic','BoldItalic']):
        y=149+i*350
        text(im,54,y+28,style+' / '+str(STYLES[style]),19,'Medium',MUTED)
        text(im,49,y+133,'hamburgefontsiv minimum',88,style)
        text(im,54,y+224,'a e g m n 9 & @ Q   Il1   © ® ™  ½',64,style)
        text(im,54,y+283,'Avery · Illinois · little · minimum · $38.25 · billie@fieldnotes.email',29,style)
        d.line((54,y+321,1646,y+321),fill=RULE)
    text(im,54,1573,'HarfBuzz / unhinted FreeType. Enlarged forms are diagnostic; the product scenes decide small-text use.',17,color=MUTED)
    im.save(OUT/'shape-review.png')


def multilingual():
    rows=[
      ('Vietnamese','Một ngày bình yên. Cà phê và những câu chuyện.'),
      ('Tones / horns','Ắ Ằ Ẳ Ẵ Ặ Ấ Ầ Ẩ Ẫ Ậ Ớ Ờ Ở Ỡ Ợ Ứ Ừ Ử Ữ Ự'),
      ('Lowercase','ắ ằ ẳ ẵ ặ ấ ầ ẩ ẫ ậ ớ ờ ở ỡ ợ ứ ừ ử ữ ự ễ ể ệ ỹ ỷ ỵ'),
      ('Greek','Καλημέρα. Μια ήσυχη μέρα στην πόλη.'),
      ('Greek accents','Ά Έ Ή Ί Ό Ύ Ώ Ϊ Ϋ   ά έ ή ί ό ύ ώ ϊ ϋ ΐ ΰ'),
      ('Polytonic','ἄνθρωπος ᾧ Ἀθήνη Ὀδυσσεύς Ἕλλην ᾠδή'),
      ('Cyrillic','Тихий вечер. Новое сообщение. Важные подробности.'),
      ('Ukrainian','Доброго ранку. Її нове повідомлення. Ґанок і подвір’я.'),
      ('Serbian / MK','Љубав, њива, ђак, ћирилица. Ѓорѓи, ѕвезда, џеб.'),
      ('Dense text','minimum Illinois little @ billie@fieldnotes.email 10:48'),
    ]
    for style in ['Regular','Bold','Italic','BoldItalic']:
        im=Image.new('RGB',(1760,1380),PAPER);d=ImageDraw.Draw(im)
        text(im,60,70,'Exposure Sans Original 03 / '+style,32,'Medium')
        text(im,60,111,'Original drawings. Shared proportions. Independent script forms.',21,color=MUTED)
        for i,(label,string) in enumerate(rows):
            y=179+i*112
            text(im,60,y,label,16,'Medium',MUTED)
            text(im,57,y+53,string,43,style)
            d.line((60,y+76,1700,y+76),fill=RULE)
        text(im,60,1344,'HarfBuzz + FreeType, unhinted. Language-specific italic alternatives have a separate proof.',18,color=MUTED)
        im.save(OUT/f'multilingual-{style}.png')
    native=[]
    for polarity in ['dark','light']:
      for style in ['Regular','Bold','Italic','BoldItalic']:
       for size in [12,14,16,18]:
        for language,string in [('vi','Tiếng Việt: Nguyễn, Đặng, Trường, phở, ướt.'),('el','Καλημέρα. Μια ήσυχη μέρα στην πόλη.'),('cyrl','Тихий вечер. Її повідомлення. Љубав и њива.'),('latin','minimum little Illinois  billie@fieldnotes.email')]:
            native.append({'font':str((OUT/f'ExposureSansOriginal03-{style}.ttf').relative_to(ROOT)),
              'text':string,'size':size,'polarity':polarity,'label':f'{style} - {language} - {size}px - {polarity}'})
    (OUT/'multilingual-ladder.json').write_text(json.dumps({'out':'multilingual-ladder.png','rows':native,
        'note':'Native Expose harness pixels. Vietnamese, Greek, Cyrillic and dense Latin; 12–18px in both polarities.'},ensure_ascii=False,indent=2)+'\n')
    subprocess.run([sys.executable,str(ROOT/'scripts/fonts/exciting/review_sheets.py'),'--sheet',str(OUT/'multilingual-ladder.json')],check=True,capture_output=True)
    for style in ['Regular','Bold','Italic','BoldItalic']:
      for polarity in ['dark','light']:
        rows=[r for r in native if r['font'].endswith('-'+style+'.ttf') and r['polarity']==polarity]
        dest=OUT/f'multilingual-ladder-{style}-{polarity}.json'
        dest.write_text(json.dumps({'out':dest.with_suffix('.png').name,'rows':rows},ensure_ascii=False,indent=2)+'\n')
        subprocess.run([sys.executable,str(ROOT/'scripts/fonts/exciting/review_sheets.py'),'--sheet',str(dest)],check=True,capture_output=True)


def locale_proof():
    im=Image.new('RGB',(1580,980),PAPER)
    text(im,60,66,'Cyrillic italic / language-specific forms',32,'Medium')
    for i,style in enumerate(['Italic','BoldItalic']):
      text(im,60,128+i*410,style,19,'Medium',MUTED)
      for j,(lang,label) in enumerate([('ru','Default Cyrillic'),('sr','Serbian'),('mk','Macedonian')]):
        y=181+i*410+j*116
        text(im,60,y,label,17,'Medium',MUTED)
        text(im,265,y,'б г д п т · Београд · људи · тихи дани',44,style,language=lang)
        text(im,265,y+39,'Љубав, њива, ђак, ћирилица. Ѓорѓи, ѕвезда, џеб.',22,style,language=lang)
    text(im,60,944,'OpenType locl through HarfBuzz; the language tags are explicit. Unhinted FreeType.',18,color=MUTED)
    im.save(OUT/'cyrillic-localization.png')


if __name__=='__main__':
    poster();atlas('Regular');atlas('Bold');atlas('Italic');atlas('BoldItalic')
    raster_sheets();inventory();shape_review();multilingual();locale_proof()
    print('Wrote family specimen, shape review, four atlases, multilingual and native renderer proofs.')
