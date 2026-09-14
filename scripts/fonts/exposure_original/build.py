#!/usr/bin/env python3
"""Build four original Exposure Sans text weights without reading font inputs."""
# @ref LLP 0092#original-drawing-study — a separate original candidate, with editable sources
from __future__ import annotations

import argparse
import copy
import hashlib
from io import BytesIO
import json
from pathlib import Path
import unicodedata

import pathops

from fontTools import agl
from fontTools.misc.transform import Transform
from fontTools.ttLib import TTFont
from ufo2ft import compileTTF, compileOTF
from ttfautohint import ttfautohint
import ufoLib2
from ufoLib2.objects import Anchor

from drawing import drawings, marks, path, poly, rect, move, unite, subtract

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_OUT = ROOT / 'fonts/exposure-sans/original'
FAMILY = 'Exposure Sans Original'
STYLES = {'Regular':400, 'Medium':500, 'Semibold':600, 'Bold':700}
EPOCH = 3849984000


def name(ch):
    return agl.UV2AGL.get(ord(ch), f'uni{ord(ch):04X}')


def make_ufo(style='Regular'):
    weight = STYLES[style]
    f = ufoLib2.Font()
    info = f.info
    info.familyName, info.styleName = FAMILY, style
    info.unitsPerEm, info.ascender, info.descender = 1000, 1000, -260
    info.capHeight, info.xHeight = 710, 520
    info.versionMajor, info.versionMinor = 0, 1
    info.copyright = 'Copyright (c) 2026 Charlie Cheever. Original drawing for Expose.'
    info.openTypeNameLicense = (ROOT/'LICENSE').read_text().strip()
    info.openTypeNameLicenseURL = 'https://opensource.org/license/mit/'
    info.openTypeNameDesigner = 'Expose / Codex'
    info.openTypeNameManufacturer = 'Expose'
    info.openTypeNameDescription = ('Exposure Sans Original: an original sans serif for quiet, everyday reading, '
        'with a little individuality. Every outline is drawn from original coordinates; no existing font is a build input.')
    info.openTypeOS2WeightClass, info.openTypeOS2WidthClass = weight, 5
    info.openTypeOS2VendorID = 'EXPO'
    info.openTypeOS2TypoAscender, info.openTypeOS2TypoDescender = 1000, -260
    info.openTypeOS2TypoLineGap = 0
    info.openTypeHheaAscender, info.openTypeHheaDescender, info.openTypeHheaLineGap = 1000, -260, 0
    info.openTypeOS2WinAscent, info.openTypeOS2WinDescent = 1040, 290
    info.openTypeOS2Selection = [7]
    info.openTypeHeadCreated = '2026/01/01 00:00:00'
    info.postscriptBlueValues = [-12,0,509,531,698,722,734,746]
    info.postscriptOtherBlues = [-224,-212]
    info.postscriptStemSnapV = [78+(weight-400)*.16]
    info.postscriptStemSnapH = [69+(weight-400)*.137]
    forms = drawings(weight)
    for ch,(width,p) in forms.items():
        g=f.newGlyph(name(ch));g.unicodes=[ord(ch)];g.width=width
        p.draw(g.getPen())
        top=max(520,p.bounds[3])+55
        # Dots are removed for above marks, and a/j have optical anchor offsets.
        cx={'a':268,'f':205,'r':192,'ı':119,'ȷ':128,'I':125,'l':121}.get(ch,width/2)
        ox,oy={'A':(585,0),'a':(470,0),'E':(475,0),'e':(376,8),
               'O':(500,24),'o':(379,10),
               'I':(125,0),'i':(119,0),'ı':(119,0),'U':(450,8),'u':(477,0)}.get(ch,(width*.69,0))
        g.anchors=[Anchor(cx,top,'top'),Anchor(width/2,0,'bottom'),Anchor(ox,oy,'ogonek')]
    for ch,width in [(' ',260),('\u00a0',260),('\u2002',500),('\u2003',1000),('\u2009',170),('\u202f',170),('\u2007',590),('\u2008',248),('\u200b',0),('\u200c',0),('\u200d',0),('\u2060',0)]:
        g=f.newGlyph(name(ch));g.unicodes=[ord(ch)];g.width=width
    g=f.newGlyph('.notdef');g.width=600
    subtract(rect(60,0,480,710),rect(128,68,344,574)).draw(g.getPen())
    mark_forms=marks(weight)
    for ch,p in mark_forms.items():
        g=f.newGlyph(name(ch));g.unicodes=[ord(ch)];g.width=0;p.draw(g.getPen())
        label='ogonek' if ord(ch)==0x328 else 'bottom' if ord(ch) in (0x326,0x327) else 'top'
        g.anchors=[Anchor(0,0,'_'+label),Anchor(0,220 if label=='top' else -240,label)]
    s=60+(weight-400)*.105
    side=f.newGlyph('caron.side');side.width=0
    poly((0,0),(23,147),(23+s*.88,147),(s*.55,0)).draw(side.getPen())
    compositions=[]
    # Canonical Latin accents, including Extended A, B, Additional and Vietnamese
    # only where the alphabet actually supplies the bases and marks.
    for cp in list(range(0xC0,0x250))+list(range(0x1E00,0x1F00)):
        ch=chr(cp)
        if name(ch) in f: continue
        decomposition=unicodedata.normalize('NFD',ch)
        if len(decomposition)!=2 or name(decomposition[0]) not in f or name(decomposition[1]) not in f: continue
        base,accent=decomposition
        below=ord(accent) in (0x326,0x327,0x328)
        source_name=name({'i':'ı','j':'ȷ'}.get(base,base) if not below else base)
        source=f[source_name]
        label='ogonek' if ord(accent)==0x328 else 'bottom' if below else 'top'
        anchor=next(a for a in source.anchors if a.name==label)
        g=f.newGlyph(name(ch));g.unicodes=[cp];g.width=source.width
        pen=g.getPen();pen.addComponent(source_name,Transform())
        if ch=='ģ':
            pen.addComponent('comma',Transform(-.64,0,0,-.64,source.width/2+78,667))
        elif ch in 'ďľťĽ':
            side_x=max(source.width-38,source.getBounds(f).xMax+28)
            pen.addComponent('caron.side',Transform().translate(side_x,588))
            g.width=max(source.width+59,side_x+23+s*.88+28)
        elif ch in 'ĢĶķĻļŅņŖŗ':
            pen.addComponent(name('\u0326'),Transform().translate(source.width/2,0))
        else:
            pen.addComponent(name(accent),Transform().translate(anchor.x,anchor.y))
        g.anchors=[Anchor(a.x,a.y+(220 if a.name=='top' and not below else 0),a.name) for a in source.anchors]
        compositions.append((ch,base,accent))
    for spacing,combining in [('`','\u0300'),('´','\u0301'),('¨','\u0308'),('¯','\u0304'),('¸','\u0327'),('˘','\u0306'),('˙','\u0307'),('˚','\u030A'),('˛','\u0328'),('˜','\u0303'),('˝','\u030B'),('ˇ','\u030C'),('ˆ','\u0302')]:
        g=f.newGlyph(name(spacing));g.unicodes=[ord(spacing)];g.width=350
        g.getPen().addComponent(name(combining),Transform().translate(175,0 if combining in '\u0327\u0328' else 592))
    g=f.newGlyph('uni00AD');g.unicodes=[0xAD];g.width=f['hyphen'].width
    g.getPen().addComponent('hyphen',Transform())

    # Prose uses proportional figures. Tabular substitutions keep clocks and
    # decimals still without adding conspicuous code forms to ordinary text.
    numerals='0123456789'
    for ch in numerals+':.,':
        base=f[name(ch)];g=f.newGlyph(name(ch)+'.tnum')
        g.width=590 if ch in numerals else 280
        g.getPen().addComponent(base.name,Transform().translate((g.width-base.width)/2,0))
    # Optional ambiguity forms use this drawing's stems; never on by default.
    sv=78+(weight-400)*.16;sh=69+(weight-400)*.137
    g=f.newGlyph('I.ss01');g.width=340
    unite(rect(170-sv/2,0,sv,710),rect(40,0,260,sh*.88),rect(40,710-sh*.88,260,sh*.88)).draw(g.getPen())
    g=f.newGlyph('l.ss01');g.width=282
    path(f'M82 734 L{82+sv} 734 L{82+sv} 118 C{82+sv} 69 184 {sh-8} 237 {sh-8} L237 -3 '
         f'C126 -17 82 28 82 116 Z').draw(g.getPen())
    from drawing import line
    g=f.newGlyph('zero.slash');g.width=590
    unite(forms['0'][1],line(134,52,456,654,sv*.57)).draw(g.getPen())

    kern={}
    def pairs(left,right,value):
        for l in left:
            for r in right:
                if name(l) in f and name(r) in f:kern[(name(l),name(r))]=value
    pairs('A','TVWY',-49);pairs('A','CGOQ',-17)
    pairs('TVWY','A',-49);pairs('VY','acegopqs',-40)
    pairs('T','acegopqs',-53);pairs('T','ruvwymn',-32)
    pairs('W','acegopqs',-27);pairs('Y','uvmn',-28)
    pairs('F','acego',-22);pairs('FP','A',-37)
    pairs('FP','.,',-71);pairs('TVWY','.,',-63)
    pairs('L','TVWY',-60);pairs('L','CGOQ',-17)
    pairs('L','’”',-72);pairs('’”','A',-56)
    pairs('P','aeo',-19);pairs('K','CGOQ',-20);pairs('K','aeou',-15)
    pairs('CGOQ','AVWXY',-18);pairs('R','TVWY',-13)
    pairs('vwy','.,',-39);pairs('.,','vwy',-17)
    pairs('r','.,',-47);pairs('r','acego',-13)
    pairs('a','vwy',-9);pairs('bcdeop','vwy',-13)
    pairs('vwy','acego',-14);pairs('f','.,',-23)
    pairs('‘“','A',-45);pairs('.,','’”',-24)
    pairs('f','f',8);pairs('r','n',5);pairs('r','i',4)
    inherited={name(ch):name(base) for ch,base,mark in compositions}
    inherited.update({name('Ø'):'O',name('ø'):'o',name('Ł'):'L',name('ł'):'l'})
    for a in f.keys():
        for b in f.keys():
            key=(inherited.get(a,a),inherited.get(b,b))
            if key in kern:f.kerning[(a,b)]=kern[key]
    above=' '.join(name(ch) for ch in mark_forms if ord(ch) not in (0x326,0x327,0x328))
    tnum=' '.join(f'sub {name(ch)} by {name(ch)}.tnum;' for ch in numerals+':.,')
    f.features.text=(f'languagesystem DFLT dflt;\nlanguagesystem latn dflt;\n'
        f'@Above = [{above}];\n'
        f'feature ccmp {{ sub i\' @Above by dotlessi; sub j\' @Above by uni0237; }} ccmp;\n'
        f'feature tnum {{ {tnum} }} tnum;\n'
        f'feature ss01 {{ featureNames {{ name "Distinct I and l"; }}; sub I by I.ss01; sub l by l.ss01; }} ss01;\n'
        f'feature zero {{ sub zero by zero.slash; }} zero;\n')
    f.glyphOrder=['.notdef']+sorted(n for n in f.keys() if n!='.notdef')
    return f,compositions


def build(out=DEFAULT_OUT, styles=None):
    out.mkdir(parents=True,exist_ok=True)
    (out/'sources').mkdir(exist_ok=True)
    (out/'LICENSE.txt').write_text((ROOT/'LICENSE').read_text())
    reports={}
    for style in styles or STYLES:
        source,compositions=make_ufo(style)
        stem=f'ExposureSansOriginal-{style}'
        source.save(out/'sources'/f'{stem}.ufo',overwrite=True)
        hashes={}
        for ext,compiler in [('ttf',compileTTF),('otf',compileOTF)]:
            # A component is unioned as a complete filled shape: winding repair
            # must not reinterpret an attached cedilla as a counter. Keep the
            # source UFO composited and editable, flatten only the binaries.
            compiled_source=copy.deepcopy(source)
            def resolved(glyph_name):
                glyph=source[glyph_name];plain=pathops.Path()
                for contour in glyph:contour.draw(plain.getPen())
                parts=[plain]
                for component in glyph.components:
                    parts.append(resolved(component.baseGlyph).transform(*component.transformation))
                return unite(*parts)
            for glyph in compiled_source:
                if glyph.components:
                    outline=resolved(glyph.name)
                    glyph.clearComponents();glyph.clearContours();outline.draw(glyph.getPen())
            del compiled_source['caron.side']
            compiled_source.glyphOrder=[n for n in source.glyphOrder if n!='caron.side']
            font=compiler(compiled_source,removeOverlaps=True,overlapsBackend='pathops',useProductionNames=False)
            font['head'].created=font['head'].modified=EPOCH
            font.recalcTimestamp=False
            font['name'].setName('Version 0.001',5,3,1,0x409)
            if ext=='ttf':
                buffer=BytesIO();font.save(buffer)
                hinted=ttfautohint(in_buffer=buffer.getvalue(),no_info=True,
                    hinting_range_min=8,hinting_range_max=40,hinting_limit=40,
                    increase_x_height=0,gray_stem_width_mode=-1,
                    gdi_cleartype_stem_width_mode=-1,dw_cleartype_stem_width_mode=-1,
                    epoch=1767225600)
                font=TTFont(BytesIO(hinted),recalcTimestamp=False)
                font['head'].created=font['head'].modified=EPOCH
            font.save(out/f'{stem}.{ext}')
            hashes[f'{stem}.{ext}']=hashlib.sha256((out/f'{stem}.{ext}').read_bytes()).hexdigest()
        web=TTFont(out/f'{stem}.ttf',recalcTimestamp=False);web.flavor='woff2';web.save(out/f'{stem}.woff2')
        hashes[f'{stem}.woff2']=hashlib.sha256((out/f'{stem}.woff2').read_bytes()).hexdigest()
        reports[style]={'weight':STYLES[style],'glyphs':len(source),'characters':sum(len(g.unicodes) for g in source),
            'kerning_pairs':len(source.kerning),'compositions':compositions,'sha256':hashes}
        print(f'{style}: {reports[style]["characters"]} characters, {len(source)} glyphs, {len(source.kerning)} kern pairs')
    report={'family':FAMILY,'version':'0.001','provenance':'Original coordinates in scripts/fonts/exposure_original/drawing.py; no font input.',
        'metrics':{'upm':1000,'x_height':520,'cap_height':710,'ascender':734,'descender':-224},'styles':reports}
    (out/'build-report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=DEFAULT_OUT)
    p.add_argument('--style',choices=STYLES,action='append')
    args=p.parse_args();build(args.out,args.style)
