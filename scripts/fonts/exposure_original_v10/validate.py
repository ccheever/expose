#!/usr/bin/env python3
"""Check coverage, actual shaping, outlines, counters and reproducible delivery."""
# @ref LLP 0092#original-10-capital-sharp-s-and-rupee — validate the full interpolation, not only endpoints
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unicodedata

from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.areaPen import AreaPen
from fontTools.varLib.instancer import instantiateVariableFont
import uharfbuzz as hb

from build import ROOT, DEFAULT_OUT, STYLES, FAMILY, PREFIX

sys.path.insert(0,str(ROOT/'scripts/fonts/exciting'))
import gates
import render_harness


def shape(data,text,features=None,language=None):
    f=hb.Font(hb.Face(data));b=hb.Buffer();b.add_str(text);b.guess_segment_properties()
    if language:b.language=language
    hb.shape(f,b,features or {})
    return [(i.codepoint,p.x_advance,p.y_advance,p.x_offset,p.y_offset) for i,p in zip(b.glyph_infos,b.glyph_positions)]


def advance(data,text,features=None):
    return sum(r[1] for r in shape(data,text,features))


def webfont_equivalence(directory):
    """WOFF2 is a container of the matching TTF, including both variable fonts."""
    report={}
    for style in [*STYLES,'Variable','Italic-Variable']:
        binary=TTFont(directory/f'{PREFIX}-{style}.ttf')
        web=TTFont(directory/f'{PREFIX}-{style}.woff2')
        assert binary.getGlyphOrder()==web.getGlyphOrder(),(style,'WOFF2 glyph inventory')
        assert binary.getBestCmap()==web.getBestCmap(),(style,'WOFF2 cmap')
        assert binary['hmtx'].metrics==web['hmtx'].metrics,(style,'WOFF2 advance')
        tags=['fvar','gvar','HVAR','STAT','GPOS','GSUB','name','OS/2','hhea']
        for tag in tags:
            if tag in binary:
                assert binary.getTableData(tag)==web.getTableData(tag),(style,tag,'WOFF2 table changed')
        for name in binary.getGlyphOrder():
            a=binary['glyf'][name];b=web['glyf'][name]
            ac,ae,af=a.getCoordinates(binary['glyf']);bc,be,bf=b.getCoordinates(web['glyf'])
            assert ac==bc and ae==be and af==bf,(style,name,'WOFF2 outline changed')
        report[style]={'status':'PASS','outline_coordinates_advances_names_layout_variations_match_TTF':True}
    (directory/'webfont-validation.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


def counter_proof(directory):
    """All 16 subpixel origins in both polarities, without changing the renderer.

    At 12px, a regular stem split across two pixels can be below 50% ink in
    both. Flood-fill then calls a healthy counter "outside". Use the original
    counter geometry to measure actual white area as well as reporting that
    threshold-topology diagnostic; don't confuse a light border with clogging.
    """
    binary=render_harness.harness_binary()
    capabilities=json.loads(subprocess.check_output([str(binary),'--capabilities']))
    assert capabilities.get('origin_offsets_px') is True
    summary={};counter_paths={};topology_failures=0
    for style in STYLES:
        font=TTFont(directory/f'ExposureSansOriginal10-{style}.ttf')
        for ch in 'oeAB8αβθвфя@§Δ':
            holes=[]
            for contour in gates._glyph_path(font,font.getBestCmap()[ord(ch)]).contours:
                pen=AreaPen();contour.draw(pen)
                if pen.value>0:holes.append(contour)
            holes.sort(key=lambda c:-c.bounds[3])
            assert len(holes)==(2 if ch in 'B8βθвф' else 1),(style,ch,len(holes))
            counter_paths[style,ch]=holes
    with tempfile.TemporaryDirectory(prefix='exposure-original-counters-') as td:
        temp=Path(td);jobs=[];keys=[]
        for style in STYLES:
            for size in [12,14,16,20]:
                for ch in 'oeAB8αβθвфя@§Δ':
                    for polarity in ['dark','light']:
                        for y in [0,.25,.5,.75]:
                            for x in [0,.25,.5,.75]:
                                keys.append((style,size,ch,polarity,x,y))
                                jobs.append({'font':str(directory/f'ExposureSansOriginal10-{style}.ttf'),
                                    'text':ch,'size_px':size,'polarity':polarity,
                                    'origin_x_px':x,'origin_y_px':y,'padding_px':12,
                                    'out':str(temp/f'{len(jobs)}.ppm')})
        (temp/'jobs.json').write_text(json.dumps({'jobs':jobs}))
        subprocess.run([str(binary),'--batch',str(temp/'jobs.json')],check=True,capture_output=True)
        failures=[]
        for key,job in zip(keys,jobs):
            style,size,ch,polarity,x,y=key
            sample=gates._background_components(Path(job['out']),polarity)
            if len(sample['enclosed_components'])!=len(counter_paths[style,ch]):topology_failures+=1
            dest=summary.setdefault(style,{}).setdefault(str(size),{}).setdefault(ch,{})
            width,height,pixels=render_harness.read_ppm(Path(job['out']))
            labels=['first','second'] if ch in 'B8βθвф' else ['counter']
            for label,hole in zip(labels,counter_paths[style,ch]):
                x1,y1,x2,y2=hole.bounds;scale=size/1000
                left=math.floor(12+x+x1*scale);right=math.ceil(12+x+x2*scale)
                baseline=size*.953
                top=math.floor(12+baseline+y-y2*scale);bottom=math.ceil(12+baseline+y-y1*scale)
                white_area=0;brightest=0
                for py in range(top,bottom):
                    for px in range(left,right):
                        inside=sum(hole.contains(((px+dx-12-x)/scale,(12+baseline+y-py-dy)/scale))
                            for dy in [.125,.375,.625,.875] for dx in [.125,.375,.625,.875])/16
                        if not inside:continue
                        offset=(py*width+px)*3
                        v=sum(pixels[offset:offset+3])/765
                        white=v if polarity=='dark' else 1-v
                        white_area+=inside*white
                        if inside>=.25:brightest=max(brightest,white)
                previous=dest.setdefault(label,{'white_area_px2':99999,'brightest_background_fraction':1})
                previous['white_area_px2']=round(min(previous['white_area_px2'],white_area),3)
                previous['brightest_background_fraction']=round(min(previous['brightest_background_fraction'],brightest),3)
                if white_area<.5 or brightest<.5:
                    failures.append({'style':style,'size':size,'glyph':ch,'counter':label,'polarity':polarity,'x':x,'y':y,
                        'white_area':white_area,'brightest_background':brightest})
        assert not failures,failures[:20]
    return {'status':'PASS','raster_jobs':len(jobs),'criterion':'Each vector-defined counter retains >=0.5 px² of weighted background and a pixel with >=50% background (>=25% pixel/counter overlap).',
        'sizes_px':[12,14,16,20],'origins_px':[0,.25,.5,.75],'polarities':['dark','light'],
        'minimum_counter_areas_px2':summary,'half_coverage_topology_diagnostics':{'nonclosed_or_ambiguous_samples':topology_failures,
            'note':'Thin antialiased borders can connect counters to outside at this threshold; geometry-guided background measurement decides survival.'},
        'harness_sha256':hashlib.sha256(binary.read_bytes()).hexdigest()}


def ink_gap(data,text):
    """Smallest horizontal ink distance, row by row, between the two shaped glyphs of text."""
    from io import BytesIO
    from fontTools.pens.basePen import BasePen
    class Flat(BasePen):
        def __init__(s,gs):super().__init__(gs);s.polys=[];s.cur=[]
        def _moveTo(s,p):s.cur=[p]
        def _lineTo(s,p):s.cur.append(p)
        def _curveToOne(s,a,b,c):
            p0=s.cur[-1]
            for i in range(1,17):
                t=i/16;u=1-t
                s.cur.append((u**3*p0[0]+3*u*u*t*a[0]+3*u*t*t*b[0]+t**3*c[0],u**3*p0[1]+3*u*u*t*a[1]+3*u*t*t*b[1]+t**3*c[1]))
        def _qCurveToOne(s,a,b):
            p0=s.cur[-1]
            for i in range(1,13):
                t=i/12;u=1-t;s.cur.append((u*u*p0[0]+2*u*t*a[0]+t*t*b[0],u*u*p0[1]+2*u*t*a[1]+t*t*b[1]))
        def _closePath(s):
            if s.cur:s.polys.append(s.cur);s.cur=[]
        _endPath=_closePath
    f=TTFont(BytesIO(data));gs=f.getGlyphSet();order=f.getGlyphOrder()
    profiles=[];x=0
    for gid,adv,_,dx,dy in shape(data,text)[:2]:
        pen=Flat(gs);gs[order[gid]].draw(pen);rows={}
        for poly in pen.polys:
            for (x0,y0),(x1,y1) in zip(poly,poly[1:]+poly[:1]):
                for yy in range(int(min(y0,y1))//4*4,int(max(y0,y1))+4,4):
                    if (y0-yy-.5)*(y1-yy-.5)<0:
                        xs=x0+(yy+.5-y0)*(x1-x0)/(y1-y0)+x+dx
                        lo,hi=rows.get(yy,(1e9,-1e9));rows[yy]=(min(lo,xs),max(hi,xs))
        profiles.append(rows);x+=adv
    gaps=[profiles[1][y][0]-profiles[0][y][1] for y in profiles[0] if y in profiles[1]]
    return min(gaps) if gaps else None


def revision_09(style,data,font):
    """The 09 corrections, measured in every compiled style."""
    cmap=font.getBestCmap();gs=font.getGlyphSet();heavy=font['OS/2'].usWeightClass>=600
    def names(text):return [font.getGlyphOrder()[r[0]] for r in shape(data,text)]
    out={}
    # the figure colon: raised between figures, plain elsewhere, and in tnum
    assert names('9:41')[1]=='colon.fig' and names('a:b')[1]=='colon',(style,'calt colon')
    assert names('09:41') and shape(data,'09:41',{'tnum':True}) and font.getGlyphOrder()[shape(data,'09:41',{'tnum':True})[2][0]]=='colon.tnum.fig',(style,'tnum figure colon')
    pen=BoundsPen(gs);gs['colon.fig'].draw(pen);b=pen.bounds
    out['figure_colon_centre']=round((b[1]+b[3])/2,1)
    assert abs((b[1]+b[3])/2-353)<=2,(style,'figure colon centre',b)
    # case forms
    for ch,expected in (('-','hyphen.case'),('(','parenleft.case'),('«','guillemotleft.case'),('¡','exclamdown.case'),(':','colon.fig')):
        assert font.getGlyphOrder()[shape(data,ch,{'case':True})[0][0]]==expected,(style,ch,'case form')
    # collisions that 08 had: Ukrainian її / ЇЇ, Greek γγ
    for text,floor in (('її',8),('ЇЇ',8),('γγ',20)):
        g=ink_gap(data,text);out[text]=round(g)
        assert g>=floor,(style,text,g)
    # symmetric round/diagonal kerning, and D on O's right side
    k=lambda t:advance(data,t)-advance(data,t,{'kern':False})
    for a,b in (('VO','OV'),('WO','OW'),('YO','OY'),('XO','OX'),('DA','OA'),('DV','OV')):
        assert k(a)==k(b) and k(a)<0,(style,a,b,k(a),k(b))
    assert k('ox')<0 and k('xo')<0,(style,'x kerning')
    out['VO_kern']=k('VO')
    return out


def runs_at_y(font,name,y):
    """The ink runs of a glyph along one horizontal line, left to right."""
    from fontTools.pens.basePen import BasePen
    class Crossings(BasePen):
        def __init__(s,gs):super().__init__(gs);s.xs=[];s.cur=None
        def _cross(s,a,b):
            # half-open, so a vertex exactly on the line counts once
            if (a[1]<=y)!=(b[1]<=y):s.xs.append(a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1]))
        def _moveTo(s,p):s.cur=s.start=p
        def _lineTo(s,p):s._cross(s.cur,p);s.cur=p
        def _curveToOne(s,a,b,c):
            p0=s.cur
            for i in range(1,65):
                t=i/64;u=1-t;q=(u**3*p0[0]+3*u*u*t*a[0]+3*u*t*t*b[0]+t**3*c[0],u**3*p0[1]+3*u*u*t*a[1]+3*u*t*t*b[1]+t**3*c[1])
                s._cross(s.cur,q);s.cur=q
        def _qCurveToOne(s,a,b):
            p0=s.cur
            for i in range(1,33):
                t=i/32;u=1-t;q=(u*u*p0[0]+2*u*t*a[0]+t*t*b[0],u*u*p0[1]+2*u*t*a[1]+t*t*b[1])
                s._cross(s.cur,q);s.cur=q
        def _closePath(s):
            if s.cur!=s.start:s._cross(s.cur,s.start)
        _endPath=_closePath
    pen=Crossings(font.getGlyphSet());font.getGlyphSet()[name].draw(pen);xs=sorted(pen.xs)
    return [(xs[i],xs[i+1]) for i in range(0,len(xs)-1,2)]


def revision_10(style,data,font):
    """The 10 additions, measured in every compiled style."""
    order=font.getGlyphOrder();cmap=font.getBestCmap();out={}
    assert cmap[0x1E9E]=='uni1E9E' and cmap[0x20B9]=='uni20B9',(style,'new code points')
    assert [order[r[0]] for r in shape(data,'STRAẞE')][4]=='uni1E9E',(style,'STRAẞE')
    assert [order[r[0]] for r in shape(data,'₹1,299')][0]=='uni20B9',(style,'rupee')
    for name in ('uni1E9E','uni20B9'):
        assert font['glyf'][name].numberOfContours==1,(style,name,'one contour')
    # ẞ keeps its open lower counter: the terminal stands at least as far from
    # the stem as the lowercase ß's does, measured at the same height
    def aperture(name):
        runs=runs_at_y(font,name,40);return runs[1][0]-runs[0][1]
    out['sharp_s_aperture']=round(aperture('uni1E9E'));out['germandbls_aperture']=round(aperture('germandbls'))
    assert aperture('uni1E9E')>=aperture('germandbls')-1,(style,'ẞ aperture',out)
    # spacing beside capitals and figures: no collision, B's company
    for text,floor in (('ẞE',40),('Sẞ',40),('₹1',20),('₹0',20),('1₹',20)):
        g=ink_gap(data,text);out[text]=round(g)
        assert g>=floor,(style,text,g)
    return out


def validate(directory=DEFAULT_OUT,rebuild=True):
    directory=directory.resolve();report={'styles':{}}
    webfont_equivalence(directory)
    required=set(range(32,127))|set(range(160,384))|set(map(ord,'ŒœŁł←→↑↓↔€‘’“”–—…'))
    required |= set(range(0x400,0x460)) | {0x490,0x491}
    required |= {cp for cp in range(0x1f00,0x2000) if unicodedata.category(chr(cp))[0] in 'LS'}
    required |= set(map(ord,'ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩαβγδεζηθικλμνξοπρσςτυφχψωΆΈΉΊΌΎΏάέήίόύώΪΫϊϋΐΰ'))
    vietnamese=[unicodedata.normalize('NFC',base+tone) for base in 'aăâeêioôơuưyAĂÂEÊIOÔƠUƯY' for tone in ('','\u0300','\u0301','\u0309','\u0303','\u0323')]
    required |= {ord(c) for s in vietnamese for c in s} | set(map(ord,'Đđ₫\u0309\u031b\u0323'))
    # 09: characters the family's own languages need
    required |= set(map(ord,'\u2010\u2011\u2012\u2015\u02bc\u02bb\u2032\u2033\u2116\u2206\u2126\u20bd\u20b4\u20ba'))
    # 10: the drawn capital sharp s and rupee sign
    required |= {0x1E9E,0x20B9}
    for style,weight in STYLES.items():
        p=directory/f'ExposureSansOriginal10-{style}.ttf'
        font=TTFont(p,checkChecksums=2);data=p.read_bytes();cmap=font.getBestCmap()
        assert not required-cmap.keys(),sorted(required-cmap.keys())
        for ext in ['ttf','otf','woff2']:
            with TTFont(directory/f'ExposureSansOriginal10-{style}.{ext}',checkChecksums=2) as f:
                assert f.getBestCmap()==cmap,ext
                assert f['name'].getDebugName(16)==FAMILY or f['name'].getDebugName(1)==FAMILY
                assert f['OS/2'].usWeightClass==weight
                italic=style.endswith('Italic')
                assert bool(f['OS/2'].fsSelection & 1)==italic,(style,'italic selection bit')
                assert abs(f['post'].italicAngle-(-10 if italic else 0))<.001
                assert 'Original drawing' in f['name'].getDebugName(0)
                assert 'MIT' in f['name'].getDebugName(13)
                gs=f.getGlyphSet()
                for glyph_name in f.getGlyphOrder():
                    pen=BoundsPen(gs);gs[glyph_name].draw(pen)
                    if pen.bounds:
                        assert pen.bounds[1]>=-f['OS/2'].usWinDescent,(style,ext,glyph_name,pen.bounds)
                        assert pen.bounds[3]<=f['OS/2'].usWinAscent,(style,ext,glyph_name,pen.bounds)
                contour=gates.contour_integrity_gate(f)
                assert contour['status']=='PASS',(style,ext,contour['measurements']['violations'])
        normalized=[]
        for cp in cmap:
            ch=chr(cp);nfd=unicodedata.normalize('NFD',ch)
            if nfd!=ch and all(ord(c) in cmap for c in nfd):
                assert shape(data,ch)==shape(data,nfd),(style,ch,shape(data,ch),shape(data,nfd))
                normalized.append(ch)
        for text in ['i\u0301','j\u0301','a\u0301\u0308','A\u0328\u0301','O\u030A\u0301','l\u0301\u0308','Ľ\u0301']:
            run=shape(data,text)
            assert all(r[0] for r in run),(style,text)
            assert advance(data,text)==advance(data,text[0]),(style,text)
        for text in vietnamese+['Tiếng Việt: Nguyễn, Đặng, Trường, phở, ướt.','Καλημέρα. Μια ήσυχη μέρα στην πόλη.',
             'ἄνθρωπος ᾧ Ἀθήνη Ὀδυσσεύς','Тихий вечер. Новое сообщение.','Її Єє Ґґ Љљ Њњ Ђђ Ћћ Џџ']:
            assert all(r[0] for r in shape(data,text)),(style,'missing script glyph',text)
            assert shape(data,unicodedata.normalize('NFC',text))==shape(data,unicodedata.normalize('NFD',text)),(style,'script normalization',text)
        for text in ['a\u0309','e\u0323','o\u031b\u0301','u\u031b\u0323']:
            assert all(r[0] for r in shape(data,text)),(style,text)
        if style.endswith('Italic'):
            assert shape(data,'бгдпт',language='sr')!=shape(data,'бгдпт',language='ru'),(style,'missing Serbian locl')
            assert shape(data,'бгдпт',language='mk')==shape(data,'бгдпт',language='sr'),(style,'missing Macedonian locl')
            assert shape(data,'ѓ',language='mk')!=shape(data,'ѓ',language='ru'),(style,'unlocalized Macedonian accented ghe')
            assert shape(data,'ѓ',language='mk')==shape(data,'г\u0301',language='mk'),(style,'Macedonian localized normalization')
        # Every minute of the day stays fixed when the actual tnum feature is on.
        clock_widths={advance(data,f'{h:02d}:{m:02d}',{'tnum':True}) for h in range(24) for m in range(60)}
        assert clock_widths=={2640},clock_widths
        assert len({advance(data,ch) for ch in '0123456789'})>1
        for a in '0123456789:.,':
            for b in '0123456789:.,':
                assert advance(data,a+b,{'tnum':True})==advance(data,a,{'tnum':True})+advance(data,b,{'tnum':True})
        for text in ['AV','To','WA','L’','Tó','Tö','Av','Ay','ry','y.','17','70']:
            assert advance(data,text)<advance(data,text,{'kern':False}),(style,text)
        assert advance(data,'Tó')-advance(data,'Tó',{'kern':False})==advance(data,'To')-advance(data,'To',{'kern':False})
        assert shape(data,'Il',{'ss01':True})!=shape(data,'Il',{'ss01':False})
        # The saved ss01 alternates still expose the barred capital I and the
        # longer footed l; the shorter default foot never replaces them.
        for ch,expected in [('I','I.ss01'),('l','l.ss01')]:
            assert shape(data,ch,{'ss01':True})[0][0]==font.getGlyphID(expected),(style,ch,'ss01 mapping')
        assert advance(data,'Ľ')==advance(data,'L'),(style,'capital caron excess advance')
        assert advance(data,'Ŀ')==advance(data,'L'),(style,'Ldot advance')
        glyf=font['glyf'];hmtx=font['hmtx']
        if not style.endswith('Italic'):
            for name in ['i','I']:
                aw,lsb=hmtx[name];assert abs(lsb-(aw-glyf[name].xMax))<=1,(style,name,'stem letter off centre')
            # i/ı keep their stems where 06 put them (on n's standard, within 3);
            # 07's larger dot overhangs the stem, so measure the dotless i.
            assert 0<=hmtx['dotlessi'][1]-hmtx['n'][1]<=3,(style,'i stem sidebearing differs from n')
            assert hmtx['l'][1]==hmtx['n'][1],(style,'l stem side differs from n')
            assert glyf['parenleft'].yMin==glyf['bracketleft'].yMin and glyf['parenleft'].yMax==glyf['bracketleft'].yMax,(style,'paren height')
            if weight in (400,700):
                dot={400:112,700:158}[weight];p=glyf['period']
                assert p.xMax-p.xMin==dot and p.yMax-p.yMin==dot,(style,'period size',p.xMax-p.xMin,p.yMax-p.yMin)
                assert advance(data,',')==advance(data,'.')==advance(data,':')==advance(data,';'),(style,'comma/period advance')
        if weight==700:
            for name in ['period','colon','exclam','quotesingle','nine']:
                aw,lsb=hmtx[name];assert style.endswith('Italic') or abs(lsb-(aw-glyf[name].xMax))<=2,(style,name,'heavy punctuation off centre')
            for name in ['uni1F09','Alphatonos','Upsilontonos']:
                aw,lsb=hmtx[name];assert aw-glyf[name].xMax>=(0 if not style.endswith('Italic') else -120),(style,name,'polytonic capital overlaps')
        for name in ['Ldot']:
            aw,lsb=hmtx[name];assert lsb>=0 and aw-glyf[name].xMax>=0,(style,'Ldot outside its advance')
        assert shape(data,'0',{'zero':True})!=shape(data,'0',{'zero':False})
        assert all(t in font for t in ['fpgm','prep','cvt ']),'Missing TrueType hint program'
        report.setdefault('revision_09',{})[style]=revision_09(style,data,font)
        report.setdefault('revision_10',{})[style]=revision_10(style,data,font)
        report['styles'][style]={'status':'PASS','mapped_characters':len(cmap),'glyphs':len(font.getGlyphOrder()),
            'formats':['TTF','OTF','WOFF2'],'normalization_pairs':len(normalized),'mark_stacks':'PASS',
            'tabular_clock_times':1440,'tabular_pair_combinations':169,'kerning_and_alternates':'PASS',
            'contours_and_line_clearance':'PASS','sha256':hashlib.sha256(data).hexdigest()}
        report['styles'][style]['vietnamese_vowel_tone_forms']=len(vietnamese)
        report['styles'][style]['script_tests']='Vietnamese NFC/NFD, modern/polytonic Greek, Cyrillic 0400–045F plus Ukrainian Ghe; italic SRB/MKD locl'
    report['small_size_counters']=counter_proof(directory)
    report['variable']={}
    for variant in ('Variable','Italic-Variable'):
        variable=TTFont(directory/f'{PREFIX}-{variant}.ttf')
        assert [(a.axisTag,a.minValue,a.defaultValue,a.maxValue) for a in variable['fvar'].axes]==[('wght',400,400,700)]
        assert all(tag in variable for tag in ['gvar','HVAR','STAT','GPOS'])
        variable_checks=[]
        for weight in range(400,701,25):
            instance=instantiateVariableFont(variable,{'wght':weight},inplace=False)
            result=gates.contour_integrity_gate(instance)
            assert result['status']=='PASS',(variant,weight,result['measurements']['violations'])
            assert instance['hhea'].ascent==953 and instance['hhea'].descent==-237 and instance['hhea'].lineGap==0
            assert instance['OS/2'].sTypoAscender==953 and instance['OS/2'].sTypoDescender==-237
            if variant=='Variable':
                for name in ['i','I']:
                    glyph=instance['glyf'][name];aw,lsb=instance['hmtx'][name]
                    assert abs(lsb-(aw-glyph.xMax))<=1,(weight,name,aw,lsb,glyph.xMax)
                # The default l has its short asymmetric return again (08).
                # Its top keeps the stem; the foot extends 64 units at every weight.
                glyph=instance['glyf']['l']; coords=glyph.getCoordinates(instance['glyf'])[0]
                stem_right=max(x for x,y in coords if y>700)
                assert 60<=glyph.xMax-stem_right<=68,(weight,'l foot disappeared')
            variable_checks.append(weight)
        assert variable['HVAR'].table is not None
        report['variable'][variant]={'status':'PASS','axis':'wght 400–700','contour_weights':variable_checks,
            'advances':'HVAR','kerning':'variable GPOS',
            'line_metrics':'hhea and typo 953 / -237 / 0, 1.190em; V2 is 1.1904297em'}
    if rebuild:
        with tempfile.TemporaryDirectory(prefix='exposure-original10-rebuild-') as td:
            package=Path(td)/'ExposureSansOriginal-10';package.mkdir()
            shutil.copytree(directory/'sources',package/'sources')
            shutil.copyfile(directory/'LICENSE.txt',package/'LICENSE.txt')
            compiler=package/'build-source';compiler.mkdir()
            for name in ['build.py','edit_geometry.py','source_checks.py']:
                shutil.copyfile(Path(__file__).with_name(name),compiler/name)
            fresh=package/'rebuilt'
            subprocess.run([sys.executable,str(compiler/'build.py'),'--source',str(package/'sources'),
                '--out',str(fresh)],cwd=package,check=True,capture_output=True)
            for filename in [f'{PREFIX}-{variant}.{ext}' for variant in ('Variable','Italic-Variable') for ext in ('ttf','woff2')]:
                assert (directory/filename).read_bytes()==(fresh/filename).read_bytes(),filename
            for style in STYLES:
                for ext in ['ttf','otf','woff2']:
                    filename=f'ExposureSansOriginal10-{style}.{ext}'
                    assert (directory/filename).read_bytes()==(fresh/filename).read_bytes(),filename
            original={str(p.relative_to(directory/'sources')):p.read_bytes() for p in (directory/'sources').rglob('*') if p.is_file()}
            rebuilt={str(p.relative_to(fresh/'sources')):p.read_bytes() for p in (fresh/'sources').rglob('*') if p.is_file()}
            assert original==rebuilt,'UFO reproducibility'
        report['reproducibility']='PASS: all 28 binaries rebuild byte for byte; four authoritative UFO masters and two designspaces remain unchanged.'
        (directory/'portable-build-check.json').write_text(json.dumps({'status':'PASS',
            'procedure':'Full rebuild from a temporary extracted-package layout outside the repository, using copied compiler, canonical UFOs/designspaces and MIT license. No reference fonts.',
            'font_binaries_matched_byte_for_byte':28,
            'compiler_sha256':{n:hashlib.sha256(Path(__file__).with_name(n).read_bytes()).hexdigest()
                for n in ['build.py','edit_geometry.py','source_checks.py']}},indent=2)+'\n')
    report['limits']='Original candidate, not a measured human reading study or product promotion. Vietnamese, modern/polytonic Greek and the documented Cyrillic set are included. No opsz axis; coverage is not the entire V2 inventory.'
    (directory/'validation.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    print('PASS: coverage, shaping, marks, spacing, 09 corrections, 10 additions (ẞ ₹), 28 binaries, 26 variable outline instances and 14,336 counter renders.')
    if rebuild:print(report['reproducibility'])
    print('12px Bold e:',report['small_size_counters']['minimum_counter_areas_px2']['Bold']['12']['e'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--directory',type=Path,default=DEFAULT_OUT)
    p.add_argument('--no-rebuild',action='store_true')
    p.add_argument('--webfonts-only',action='store_true')
    args=p.parse_args()
    if args.webfonts_only:
        webfont_equivalence(args.directory.resolve());print('PASS: all ten WOFF2 files match their TTF font data.')
    else:validate(args.directory,not args.no_rebuild)
