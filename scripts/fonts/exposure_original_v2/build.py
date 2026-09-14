#!/usr/bin/env python3
"""Compile two original optical masters to a variable font and static instances."""
# @ref LLP 0092#original-02-optical-masters — interpolation, not inward inflation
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
from ufo2ft import compileVariableTTF, compileOTF
from fontTools.designspaceLib import DesignSpaceDocument, AxisDescriptor, SourceDescriptor, InstanceDescriptor
from fontTools.varLib.instancer import instantiateVariableFont
from ttfautohint import ttfautohint
import ufoLib2
from ufoLib2.objects import Anchor

from drawing import drawings, marks, path, poly, rect, move, unite, subtract

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_OUT = ROOT / 'fonts/exposure-sans/original-02'
FAMILY = 'Exposure Sans Original 02'
PREFIX = 'ExposureSansOriginal02'
STYLES = {'Regular':400, 'Medium':500, 'Semibold':600, 'Bold':700}
EPOCH = 3849984000


def name(ch):
    return agl.UV2AGL.get(ord(ch), f'uni{ord(ch):04X}')


def make_ufo(style='Regular'):
    weight = STYLES[style]
    f = ufoLib2.Font()
    info = f.info
    info.familyName, info.styleName = FAMILY, style
    info.unitsPerEm, info.ascender, info.descender = 1000, 953, -237
    info.capHeight, info.xHeight = 710, 535
    info.versionMajor, info.versionMinor = 0, 2
    info.copyright = 'Copyright (c) 2026 Charlie Cheever. Original drawing for Expose.'
    info.openTypeNameLicense = (ROOT/'LICENSE').read_text().strip()
    info.openTypeNameLicenseURL = 'https://opensource.org/license/mit/'
    info.openTypeNameDesigner = 'Expose / Codex'
    info.openTypeNameManufacturer = 'Expose'
    info.openTypeNameDescription = ('Exposure Sans Original: an original sans serif for quiet, everyday reading, '
        'with a little individuality. Every outline is drawn from original coordinates; no existing font is a build input.')
    info.openTypeOS2WeightClass, info.openTypeOS2WidthClass = weight, 5
    info.openTypeOS2VendorID = 'EXPO'
    info.openTypeOS2TypoAscender, info.openTypeOS2TypoDescender = 953, -237
    info.openTypeOS2TypoLineGap = 0
    info.openTypeHheaAscender, info.openTypeHheaDescender, info.openTypeHheaLineGap = 953, -237, 0
    info.openTypeOS2WinAscent, info.openTypeOS2WinDescent = 1040, 290
    info.openTypeOS2Selection = [7]
    info.openTypeHeadCreated = '2026/01/01 00:00:00'
    info.postscriptBlueValues = [-12,0,535,546,710,722,734,746]
    info.postscriptOtherBlues = [-234,-212]
    sv,sh = {'Regular':(86,73),'Bold':(144,104)}[style]
    info.postscriptStemSnapV = [sv]
    info.postscriptStemSnapH = [sh]
    forms = drawings(weight)
    for ch,(width,p) in forms.items():
        g=f.newGlyph(name(ch));g.unicodes=[ord(ch)];g.width=width
        p.draw(g.getPen())
        top=max(535,p.bounds[3])+55
        # Dots are removed for above marks, and a/j have optical anchor offsets.
        bold=style=='Bold'
        cx={'a':(282,308),'f':(210,230),'r':(202,226)}.get(ch,(width/2,width/2))[bold]
        ox,oy={'A':(width*.89,0),'a':(width-89,0),'E':(width-108,0),'e':(width*.665,8),
               'O':(width*.675,24),'o':(width*.655,10),
               'I':(width/2,0),'i':(width/2,0),'ı':(width/2,0),'U':(width*.644,8),'u':(width-105,0)}.get(ch,(width*.69,0))
        bottom_x=260 if ch=='d' else width/2
        g.anchors=[Anchor(cx,top,'top'),Anchor(bottom_x,0,'bottom'),Anchor(ox,oy,'ogonek')]
    for ch,width in [(' ',260),('\u00a0',260),('\u2002',500),('\u2003',1000),('\u2009',170),('\u202f',170),('\u2007',590),('\u2008',248),('\u200b',0),('\u200c',0),('\u200d',0),('\u2060',0)]:
        g=f.newGlyph(name(ch));g.unicodes=[ord(ch)];g.width=width
    g=f.newGlyph('.notdef');g.width=600
    subtract(rect(60,0,480,710),rect(128,68,344,574)).draw(g.getPen())
    mark_forms=marks(weight)
    for ch,p in mark_forms.items():
        g=f.newGlyph(name(ch));g.unicodes=[ord(ch)];g.width=0;p.draw(g.getPen())
        label='ogonek' if ord(ch)==0x328 else 'bottom' if ord(ch) in (0x326,0x327) else 'top'
        g.anchors=[Anchor(0,0,'_'+label),Anchor(0,220 if label=='top' else -240,label)]
    s={'Regular':63.15,'Bold':91.5}[style]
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
    g=f.newGlyph('I.ss01');g.width=340
    unite(rect(170-sv/2,0,sv,710),rect(40,0,260,sh*.88),rect(40,710-sh*.88,260,sh*.88)).draw(g.getPen())
    g=f.newGlyph('l.ss01');g.width=300 if style=='Regular' else 346
    lx=82 if style=='Regular' else 75;end=g.width-31
    path(f'M{lx} 734 L{lx+sv} 734 L{lx+sv} 123 C{lx+sv} 78 {end-54} {sh-8} {end} {sh-8} '
         f'L{end} -3 C{lx+48} -17 {lx} 29 {lx} 120 Z').draw(g.getPen())
    from drawing import line
    g=f.newGlyph('zero.slash');g.width=f['zero'].width
    g.getPen().addComponent('zero',Transform())
    line(134,52,g.width-134,654,sv*.57).draw(g.getPen())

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
    pairs('A','vwy',-25);pairs('r','y',-14);pairs('y','.',-43)
    pairs('1','0',-9);pairs('1','123456789',-13);pairs('7','01234689',-16)
    pairs('2','7',-10);pairs('4','7',-13);pairs('6','7',-8);pairs('9','1',-8)
    pairs('0123456789',':',-6);pairs(':','0123456789',-6)
    if style=='Bold':
        # Optical kerning belongs to each master and varies through GPOS.
        kern={pair:round(value*.84) for pair,value in kern.items()}
        pairs('A','vwy',-31);pairs('r','y',-7);pairs('y','.',-38)
        pairs('r','n',9);pairs('r','i',7);pairs('f','f',13)
        pairs('T','acegopqs',-43);pairs('VY','acegopqs',-36)
        pairs('1','0',-5);pairs('7','01234689',-19);pairs('4','7',-17)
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


def set_x_height(font,height):
    if height==535:return
    def ymap(y):
        if y<0 or y>=734:return y
        return y*height/535 if y<=535 else height+(y-535)*(734-height)/(734-535)
    for g in font:
        if not g.unicodes:continue
        ch=chr(g.unicodes[0])
        if not ch.islower() or ch in 'ªº':continue
        for contour in g:
            for point in contour:point.y=ymap(point.y)
        for anchor in g.anchors:
            if anchor.name=='top':anchor.y=ymap(anchor.y-55)+55
        # Composite accents follow their base's attachment height.
        for component in g.components:
            if component.baseGlyph.startswith('uni03') or component.baseGlyph in ('acutecomb','gravecomb','tildecomb','hookabovecomb'):
                xx,xy,yx,yy,dx,dy=component.transformation
                if dy>500:component.transformation=Transform(xx,xy,yx,yy,dx,ymap(dy-55)+55)
    font.info.xHeight=height


def static_ufo(masters,style):
    from fontMath.mathGlyph import MathGlyph
    t=(STYLES[style]-400)/300
    f=copy.deepcopy(masters[0])
    if t:
        for n in f.keys():
            ((MathGlyph(masters[0][n])*(1-t))+(MathGlyph(masters[1][n])*t)).extractGlyph(f[n],onlyGeometry=True)
        f.kerning={pair:round(masters[0].kerning[pair]*(1-t)+masters[1].kerning[pair]*t) for pair in masters[0].kerning}
    f.info.styleName=style;f.info.openTypeOS2WeightClass=STYLES[style]
    f.info.postscriptStemSnapV=[86*(1-t)+144*t]
    f.info.postscriptStemSnapH=[73*(1-t)+104*t]
    return f


def normalize_binary(font):
    font['head'].created=font['head'].modified=EPOCH;font.recalcTimestamp=False
    font['name'].setName('Version 0.002',5,3,1,0x409)
    font['head'].fontRevision=.002
    return font


def build(out=DEFAULT_OUT,x_height=535,quick=False):
    from compatible import make_compatible
    from fontTools.otlLib.builder import buildStatTable
    out.mkdir(parents=True,exist_ok=True);(out/'sources').mkdir(exist_ok=True)
    (out/'LICENSE.txt').write_text((ROOT/'LICENSE').read_text())
    pairs=[make_ufo(s) for s in ('Regular','Bold')]
    source=[f for f,c in pairs];compositions=pairs[0][1]
    for f in source:set_x_height(f,x_height)
    masters,compatibility=make_compatible(source)
    ds=DesignSpaceDocument()
    axis=AxisDescriptor();axis.name='Weight';axis.tag='wght';axis.minimum=400;axis.default=400;axis.maximum=700;ds.addAxis(axis)
    for f in masters:
        style=f.info.styleName;filename=f'{PREFIX}-{style}.ufo'
        f.save(out/'sources'/filename,overwrite=True)
        src=SourceDescriptor();src.font=f;src.name=style;src.familyName=FAMILY;src.styleName=style
        src.filename=filename;src.location={'Weight':STYLES[style]}
        src.copyInfo=src.copyLib=src.copyFeatures=style=='Regular';ds.addSource(src)
    for style,weight in STYLES.items():
        instance=InstanceDescriptor();instance.name=style;instance.familyName=FAMILY;instance.styleName=style
        instance.location={'Weight':weight};ds.addInstance(instance)
    ds.write(out/'sources'/f'{PREFIX}.designspace')
    variable=compileVariableTTF(ds,removeOverlaps=False,useProductionNames=False,cubicConversionError=.0007)
    normalize_binary(variable)
    buildStatTable(variable,[{'tag':'wght','name':'Weight','values':[
        {'value':400,'name':'Regular','flags':2,'linkedValue':700},
        {'value':500,'name':'Medium'},{'value':600,'name':'Semibold'},{'value':700,'name':'Bold'}]}])
    variable.save(out/f'{PREFIX}-Variable.ttf')
    web=copy.deepcopy(variable);web.flavor='woff2';web.save(out/f'{PREFIX}-Variable.woff2')
    reports={}
    for style,weight in STYLES.items():
        font=instantiateVariableFont(variable,{'wght':weight},inplace=False,updateFontNames=True)
        normalize_binary(font)
        if not quick:
            buffer=BytesIO();font.save(buffer)
            hinted=ttfautohint(in_buffer=buffer.getvalue(),no_info=True,
                hinting_range_min=8,hinting_range_max=40,hinting_limit=40,
                increase_x_height=0,gray_stem_width_mode=-1,
                gdi_cleartype_stem_width_mode=-1,dw_cleartype_stem_width_mode=-1,
                epoch=1767225600)
            font=normalize_binary(TTFont(BytesIO(hinted),recalcTimestamp=False))
        stem=f'{PREFIX}-{style}';font.save(out/f'{stem}.ttf')
        web=copy.deepcopy(font);web.flavor='woff2';web.save(out/f'{stem}.woff2')
        if not quick:
            # CFF is interpolated from exactly the same compatible cubic masters.
            cf=compileOTF(static_ufo(masters,style),removeOverlaps=True,overlapsBackend='pathops',useProductionNames=False)
            normalize_binary(cf).save(out/f'{stem}.otf')
        reports[style]={'weight':weight,'glyphs':len(font.getGlyphOrder()),'characters':len(font.getBestCmap()),
            'kerning_pairs':len(masters[0].kerning),'compositions':compositions,
            'sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.glob(stem+'.*'))}}
        print(style,weight,'interpolated')
    report={'family':FAMILY,'version':'0.002','provenance':'Original coordinate masters; no third-party font inputs.',
        'masters':['Regular','Bold'],'axis':{'wght':[400,400,700]},
        'metrics':{'upm':1000,'x_height':x_height,'cap_height':710,'ascender':734,'descender':-234,
                   'hhea':[953,-237,0],'typo':[953,-237,0],'win':[1040,290]},
        'hinting':'Variable unhinted; static TTFs naturally autohinted at 8–40px. Product renderer does not execute hints.',
        'compatibility':compatibility,'styles':reports,
        'variable_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.glob('*-Variable.*'))}}
    (out/'build-report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    return variable


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=DEFAULT_OUT)
    parser.add_argument('--x-height',type=int,default=535)
    parser.add_argument('--quick',action='store_true',help='unhinted TTF-only study build')
    args=parser.parse_args();build(args.out,args.x_height,args.quick)
