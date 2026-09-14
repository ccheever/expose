#!/usr/bin/env python3
"""Focused, reproducible proofs for findings from the independent reviews."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
from PIL import Image, ImageDraw

from build import ROOT, DEFAULT_OUT, PREFIX
import proof

OUT=DEFAULT_OUT


def enlarged():
    for style in ['Regular','Bold','Italic','BoldItalic']:
        im=Image.new('RGB',(1660,1110),proof.PAPER)
        proof.text(im,60,62,'Greek breathings / '+style,29,'Medium')
        proof.text(im,60,111,'Smooth / rough · acute / grave · perispomeni',21,color=proof.MUTED)
        for i,string in enumerate(['ἀ ἁ ἄ ἅ ἂ ἃ ἆ ἇ','Ἀ Ἁ Ἄ Ἅ Ἂ Ἃ','Ἀθήνη  Ὀδυσσεύς  Ἕλλην','᾿ ῾   ᾶ ᾷ   φ ϕ  π ϖ  ω']):
            proof.text(im,53,284+i*209,string,112 if i!=2 else 79,style)
        proof.text(im,60,1068,'Actual mapped characters; original outlines. HarfBuzz + unhinted FreeType.',18,color=proof.MUTED)
        im.save(OUT/f'greek-breathings-{style}.png')

        im=Image.new('RGB',(1660,1290),proof.PAPER)
        proof.text(im,60,63,'Horns, tails and joins / '+style,29,'Medium')
        for i,(label,string) in enumerate([
            ('Vietnamese horn pairs','ươ  uơ  ưo  uo   ƯƠ  UƠ'),
            ('Correct / diagnostic plain-u spelling','Trường  Truờng   ướt  uớt'),
            ('Vietnamese marks','Nguyễn  ễ  ẫ  ỗ  Đặng  ỵ'),
            ('Cyrillic joins and tail','Важные  Жж  џеб  џ  ụ'),
            ('Belarusian breve','Беларусь · Добры дзень · ў Ў'),
            ('Everyday symbols','a@b  e@f  @  9 & Q  10:48'),
        ]):
            y=138+i*179
            proof.text(im,60,y,label,17,'Medium',proof.MUTED)
            proof.text(im,55,y+104,string,87,style)
        proof.text(im,60,1250,'Diagnostic contrasts are intentional. Source strings are recorded in this proof script.',18,color=proof.MUTED)
        im.save(OUT/f'review-details-{style}.png')


def native():
    rows=[]
    for polarity in ['dark','light']:
      for size in [12,14,16,18]:
       for label,path in [('02',ROOT/'fonts/exposure-sans/original-02/ExposureSansOriginal02-Bold.ttf'),('03',OUT/f'{PREFIX}-Bold.ttf')]:
        rows.append({'font':str(path.relative_to(ROOT)),'text':'@  a@b e@f  marin@quiet.example  minimum little Illinois',
            'size':size,'polarity':polarity,'label':f'{label} BOLD {size}px {polarity}'})
    sheets={'bold-02-03':rows}
    sheets['vietnamese-horn-final']=[
        {'font':str((OUT/f'{PREFIX}-{style}.ttf').relative_to(ROOT)),
         'text':'ư u · ươ uơ · Trường Truờng · ướt uớt',
         'size':size,'polarity':polarity,'label':f'{style[:1]}{"I" if style.endswith("Italic") else ""} {size}px {"reverse" if polarity=="light" else "normal"}'}
        for style in ['Bold','BoldItalic'] for polarity in ['dark','light'] for size in [16,18]]
    for style in ['Regular','Bold','Italic','BoldItalic']:
      for polarity in ['dark','light']:
        rows=[]
        for size in [12,14,16,18,24,32]:
          for text in ['ươ uơ  ưo uo  Trường Truờng  ướt uớt','Nguyễn  ễ  ẫ  ỗ  Đặng  ỵ','Важные Жж  џеб  џ ụ  Добры дзень, Беларусь.','@  a@b e@f  marin@quiet.example']:
            rows.append({'font':str((OUT/f'{PREFIX}-{style}.ttf').relative_to(ROOT)),
                'text':text,'size':size,'polarity':polarity,'label':f'{style} {size}px {polarity}'})
        sheets[f'review-native-{style}-{polarity}']=rows
    for name,rows in sheets.items():
        p=OUT/f'{name}.json';p.write_text(json.dumps({'out':name+'.png','rows':rows},ensure_ascii=False,indent=2)+'\n')
        subprocess.run([sys.executable,str(ROOT/'scripts/fonts/exciting/review_sheets.py'),'--sheet',str(p)],check=True,capture_output=True)


def locales():
    for style in ['Italic','BoldItalic']:
      for polarity in ['dark','light']:
        bg,fg=('#ffffff','#000000') if polarity=='dark' else ('#000000','#ffffff')
        im=Image.new('RGB',(950,1190),bg)
        proof.text(im,30,44,style+' / tagged Cyrillic / '+polarity,24,'Medium',fg)
        for i,(lang,size) in enumerate([(lang,size) for lang in ['sr','mk'] for size in [12,14,16,18]]):
            y=103+i*129
            proof.text(im,30,y,lang+' / '+str(size)+'px',14,'Medium',fg)
            for j,string in enumerate(['б г д п т ш џ · Београд · људи · тихи дани','гѓг · г ѓ ѓ · Ѓорѓи, Београд, глас, ѓавол','Љубав, њива, ђак, ћирилица. Ѓорѓи, ѕвезда, џеб.']):
                proof.text(im,175,y+j*29,string,size,style,fg,language=lang)
        proof.text(im,30,1160,'Explicit HarfBuzz language tags; native pixel sizes; unhinted FreeType.',16,'Regular',fg)
        im.save(OUT/f'localized-native-{style}-{polarity}.png')


def leading():
    rows=[('Latin descenders','gypqj gypqj gypqj gypqj gypqj gypqj gypqj gypqj'),
          ('Vietnamese capitals','ẮẰẲẴẶ ẤẦẨẪẬ ẾỀỂỄỆ ỚỜỞỠỢ ỨỪỬỮỰ'),
          ('Cyrillic descenders','џ ц џ ц џ ц џ ц џ ц џ ц џ ц џ ц џ ц џ ц џ ц'),
          ('Polytonic Greek','ἄνθρωπος · ᾠδή · ᾧ · ᾗ · ΐ · ῧ · ἄνθρωπος · ᾠδή')]
    for style in ['Regular','Bold','Italic','BoldItalic']:
      for polarity in ['dark','light']:
        bg,fg=('#ffffff','#000000') if polarity=='dark' else ('#000000','#ffffff')
        im=Image.new('RGB',(1070,1280),bg)
        proof.text(im,32,47,style+' / multiline accents / '+polarity,25,'Medium',fg)
        for i,(size,lead) in enumerate([(s,l) for s in [12,14,16,18] for l in [1.19,1.45]]):
            y=111+i*135
            proof.text(im,32,y,f'{size}px / {lead}em',14,'Medium',fg)
            for j,(_,string) in enumerate(rows):
                proof.text(im,218,y+j*size*lead,string,size,style,fg)
        proof.text(im,32,1240,'1.19em is the retained line box; 1.45em provides more room for stacked accents.',17,'Regular',fg)
        im.save(OUT/f'multiline-{style}-{polarity}.png')


def greek_native():
    for style in ['Regular','Bold','Italic','BoldItalic']:
        im=Image.new('RGB',(1040,1050),proof.PAPER)
        proof.text(im,32,45,'Greek accents in text / '+style,26,'Medium')
        for i,size in enumerate([12,14,16,18,24,32]):
            y=107+i*115
            proof.text(im,32,y,str(size)+'px',16,'Medium',proof.MUTED)
            proof.text(im,132,y,'Ἀθήνη  Ὀδυσσεύς  Ἕλλην  Ἄ Ἅ Ἂ Ἃ Ὕ',size,style)
            proof.text(im,132,y+size*1.6,'ἀ ἁ ἄ ἅ ἂ ἃ ἆ ἇ · ᾿ ῾ ῏ ῟ ῍ ῎ ῝ ῞ ῀ ῁ ῭ ΅ ΅',size,style)
        proof.text(im,32,862,'Standalone signs / 42px',19,'Medium',proof.MUTED)
        proof.text(im,32,938,'᾽ ᾿ ῾ ῏ ῟ ῍ ῎ ῝ ῞ ῀ ῁ ῭ ΅ ΅ ` ´',42,style)
        proof.text(im,32,1010,'Actual mapped signs and words; HarfBuzz + unhinted FreeType at labeled pixel sizes.',16,color=proof.MUTED)
        im.save(OUT/f'greek-native-{style}.png')


def spacing_signs():
    im=Image.new('RGB',(1520,1410),proof.PAPER);draw=ImageDraw.Draw(im)
    proof.text(im,32,48,'Standalone Greek accents / Bold Italic / 220px em',29,'Medium')
    signs='᾽᾿῾῏῟῍῎῝῞῀῁῭΅΅`´'
    for i,ch in enumerate(signs):
        x=32+(i%4)*376;y=350+(i//4)*300
        proof.text(im,x,y-250,f'U+{ord(ch):04X}',18,'Medium',proof.MUTED)
        draw.line((x,y,x+318,y),fill=proof.RULE,width=1)
        proof.text(im,x+55,y,ch,220,'BoldItalic')
        proof.text(im,x,y+28,'Baseline',14,color=proof.MUTED)
    proof.text(im,32,1380,'Marks sit above the baseline; their ink occupies a small fraction of the em. Full, unclipped glyph masks.',18,color=proof.MUTED)
    im.save(OUT/'greek-spacing-signs.png')


if __name__=='__main__':
    enlarged();native();locales();leading();greek_native();spacing_signs()
    files=[p for p in OUT.glob('*.png') if p.name.startswith(('greek-breathings-','greek-native-','greek-spacing-','review-details-','review-native-','localized-native-','multiline-','bold-02-03','vietnamese-horn-final'))]
    (OUT/'focused-proof-manifest.json').write_text(json.dumps({
        'images':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)},
        'fonts':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.glob('*.ttf'))},
        'native_rasterizer':'Expose harness for 02/03 Bold and horn/symbol ladders; unhinted FreeType + explicit HarfBuzz tags for locales and multiline layout.',
    },indent=2)+'\n')
    print('Wrote focused language, symbol, localization and multiline proofs.')
