#!/usr/bin/env python3
"""Validate both Lilt styles' coverage, shaping, clocks, naming and real rasterization."""
# @ref LLP 0159#alternate-concept-exciting-lilt — concept admission and evidence limits
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile
import unicodedata

from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
from ufo2ft import compileTTF
import uharfbuzz as hb
import build

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'scripts/fonts/exciting'))
import gates
import render_harness

STYLES=('Bold','Semibold')
# @ref LLP 0159#lilt-v10-semibold-and-bold — the Semibold is v9's drawing under new names
V9_UFO=ROOT/'fonts/exciting-lilt/versions/v9/ExcitingLilt-Bold.ufo'
NAMING_FIELDS={'styleName','styleMapFamilyName','styleMapStyleName','openTypeNamePreferredFamilyName',
               'openTypeNamePreferredSubfamilyName','openTypeOS2WeightClass','versionMinor'}
LINKING={'Bold':{1:'Exciting Lilt',2:'Bold',16:None,17:None,'usWeightClass':700,'fsSelection_bit':5,'macStyle':1},
         'Semibold':{1:'Exciting Lilt Semibold',2:'Regular',16:'Exciting Lilt',17:'Semibold','usWeightClass':600,
                     'fsSelection_bit':6,'macStyle':0}}


def shape(data,text,features=None):
    f=hb.Font(hb.Face(data))
    b=hb.Buffer();b.add_str(text);b.guess_segment_properties()
    hb.shape(f,b,features or {})
    return [(i.codepoint,p.x_advance,p.y_advance,p.x_offset,p.y_offset)
            for i,p in zip(b.glyph_infos,b.glyph_positions)]


def validate_style(directory, style):
    build.use_style(style)
    path=(directory/f'ExcitingLilt-{style}.ttf').resolve()
    font=TTFont(path,checkChecksums=2)
    data=path.read_bytes();cmap=font.getBestCmap()
    report={}
    required=set(range(32,127))|set(range(160,256))|set(map(ord,'ŒœŁł←→↑↓↔€‘’“”–—…−'))
    missing=sorted(required-cmap.keys())
    assert not missing,missing
    report['coverage']={'mapped':len(cmap),'ASCII_and_Latin1':'PASS','required_symbols':'PASS'}
    for ext in ('ttf','otf','woff2'):
        with TTFont(directory/f'ExcitingLilt-{style}.{ext}',checkChecksums=2) as face:
            assert face.getBestCmap()==cmap,ext
            assert (face['name'].getDebugName(16) or face['name'].getDebugName(1))=='Exciting Lilt'
            expected=LINKING[style]
            for name_id in (1,2,16,17):
                assert face['name'].getDebugName(name_id)==expected[name_id],(style,ext,name_id)
            assert face['OS/2'].usWeightClass==expected['usWeightClass'],(style,ext)
            assert face['OS/2'].fsSelection==(1<<expected['fsSelection_bit'])|(1<<7),(style,ext,bin(face['OS/2'].fsSelection))
            assert face['head'].macStyle==expected['macStyle'],(style,ext)
            assert face['name'].getDebugName(6)==f'ExcitingLilt-{style}' and abs(face['head'].fontRevision-.010)<.00002
            glyphset=face.getGlyphSet()
            for glyph_name in face.getGlyphOrder():
                pen=BoundsPen(glyphset);glyphset[glyph_name].draw(pen)
                if pen.bounds:
                    assert -face['OS/2'].usWinDescent<=pen.bounds[1]
                    assert pen.bounds[3]<=face['OS/2'].usWinAscent,(ext,glyph_name,pen.bounds)
    report['formats_and_line_clearance']='PASS (TTF / OTF / WOFF2)'
    report['naming']={'nameID_1':LINKING[style][1],'nameID_2':LINKING[style][2],'nameID_16':LINKING[style][16],
                      'nameID_17':LINKING[style][17],'usWeightClass':LINKING[style]['usWeightClass'],
                      'fsSelection':'BOLD' if style=='Bold' else 'REGULAR','status':'PASS (TTF / OTF / WOFF2)'}
    normalized=[]
    for cp in cmap:
        ch=chr(cp);nfd=unicodedata.normalize('NFD',ch)
        if ch!=nfd and all(ord(c) in cmap for c in nfd):
            assert shape(data,ch)==shape(data,nfd),ch
            normalized.append(ch)
    for s in ['i\u0301','j\u0301','a\u0301\u0308','A\u0328\u0301']:
        run=shape(data,s);assert all(row[0] for row in run)
        assert sum(r[1] for r in run)==sum(r[1] for r in shape(data,s[0]))
    report['canonical_normalization']={'status':'PASS','pairs':len(normalized),'mark_stacks':'PASS'}
    # @ref LLP 0159#lilt-v10-a-heavier-bold — tabular figures at each style's common advance
    FIGURE=build.FIGURE
    assert {font['hmtx'][cmap[ord(c)]][0] for c in '0123456789'}=={FIGURE}
    clock_width=4*FIGURE+font['hmtx']['colon.fig'][0]
    widths=set()
    for hour in range(24):
        for minute in range(60):
            widths.add(sum(r[1] for r in shape(data,f'{hour:02d}:{minute:02d}')))
    assert widths=={clock_width},widths
    for a in '0123456789:':
        for b in '0123456789:':
            text=a+b
            assert sum(r[1] for r in shape(data,text))==sum(font['hmtx'][cmap[ord(c)]][0] for c in text),text
    report['clocks']={'status':'PASS','times':1440,'pair_combinations':121,'figure_advance':FIGURE,'advance_units':clock_width}
    # @ref LLP 0159#lilt-v9-colon-fences-j-and-mathematics — times take the centred colon, text the baseline one
    clock,text_colon=font.getGlyphID('colon.fig'),font.getGlyphID(cmap[ord(':')])
    for hour in range(24):
        for minute in range(60):
            assert shape(data,f'{hour:02d}:{minute:02d}')[2][0]==clock,(hour,minute)
    for s in ['Error:','a:b','Step 1: go',':5','5:','A:1']:
        colons=[r[0] for r,c in zip(shape(data,s),s) if c==':']
        assert colons==[text_colon],s
    report['colons']={'status':'PASS','clock':'colon.fig between two figures (all 1,440 times)','text':'colon elsewhere'}
    for s in ['AV','To','WA','L’','Tó','Tö']:
        assert sum(r[1] for r in shape(data,s))<sum(r[1] for r in shape(data,s,{'kern':False})),s
    report['kerning']='PASS (real GPOS, accent inheritance)'
    contours=gates.contour_integrity_gate(font)
    assert contours['status']=='PASS',contours['summary']
    report['contours']=contours
    # Exercise the shared gate with a real composite as well as final flattened
    # outlines. PathPen needs its glyph set to resolve accent components.
    source,_=build.make_ufo()
    composite_font=compileTTF(source,removeOverlaps=False,useProductionNames=False)
    assert composite_font['glyf']['Aacute'].isComposite()
    composite_path=gates._glyph_path(composite_font,'Aacute')
    assert composite_path.bounds[3]>composite_font['OS/2'].sCapHeight
    report['composite_contour_support']='PASS (Aacute components resolved by shared gate)'
    # Open-top 4 has no enclosed triangle. Apply closed-counter floors only
    # to glyphs with that topology, and report the distinction explicitly.
    counter=gates.counter_area_gate(path,font,glyphs=('o','e','A','B','8'))
    assert counter['status']=='PASS',counter['summary']
    report['phase_counters']=counter
    report['four']='Open-top drawing; enclosed-counter gate does not apply.'
    report['font_sha256']=hashlib.sha256(data).hexdigest()
    return report


def semibold_matches_v9(directory):
    """Every UFO file but fontinfo.plist is v9's byte for byte; fontinfo differs only in names and version."""
    fresh=directory/'ExcitingLilt-Semibold.ufo'
    files=sorted(p.relative_to(V9_UFO) for p in V9_UFO.rglob('*') if p.is_file())
    assert files==sorted(p.relative_to(fresh) for p in fresh.rglob('*') if p.is_file()),'UFO file lists differ'
    differing=[str(f) for f in files if (V9_UFO/f).read_bytes()!=(fresh/f).read_bytes()]
    assert differing==['fontinfo.plist'],differing
    old,new=(plistlib.loads((ufo/'fontinfo.plist').read_bytes()) for ufo in (V9_UFO,fresh))
    changed=sorted(k for k in set(old)|set(new) if old.get(k)!=new.get(k))
    assert set(changed)<=NAMING_FIELDS,changed
    glyphs=[f for f in files if f.suffix=='.glif']
    return {'status':'PASS','reference':str(V9_UFO.relative_to(ROOT)),'byte_identical_files':len(files)-1,
            'glyph_files':len(glyphs),'identical':'every .glif (contours, components, anchors, advances, unicodes), '
            'kerning.plist, groups.plist, features.fea and lib.plist',
            'fontinfo_fields_changed':{k:[old.get(k),new.get(k)] for k in changed}}


def validate(directory, rebuild=True):
    report={'styles':{}}
    try:
        for style in STYLES:
            report['styles'][style]=validate_style(directory,style)
    finally:
        build.use_style('Bold')
    report['semibold_matches_v9']=semibold_matches_v9(directory)
    if rebuild:
        with tempfile.TemporaryDirectory(prefix='lilt-rebuild-') as td:
            subprocess.run([sys.executable,str(Path(__file__).with_name('build.py')),'--out',td],check=True,capture_output=True)
            for style in STYLES:
                for ext in ('ttf','otf','woff2'):
                    filename=f'ExcitingLilt-{style}.{ext}'
                    assert (directory/filename).read_bytes()==(Path(td)/filename).read_bytes(),filename
                ufo=f'ExcitingLilt-{style}.ufo'
                original={p.relative_to(directory/ufo):p.read_bytes() for p in (directory/ufo).rglob('*') if p.is_file()}
                fresh={p.relative_to(Path(td)/ufo):p.read_bytes() for p in (Path(td)/ufo).rglob('*') if p.is_file()}
                assert original==fresh,('UFO reproducibility',style)
        report['reproducibility']='PASS (byte-identical TTF, OTF, WOFF2 and UFO for both styles)'
    report['harness_sha256']=hashlib.sha256(render_harness.harness_binary().read_bytes()).hexdigest()
    report['limits']='Concept proof; no owner acceptance, physical-device trial, hinting program or full fontbakery certification.'
    (directory/'validation.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    print('PASS: both styles — coverage, three formats, naming, accents, 1,440 clocks, kerning, contours, '
          '16-phase counters; Semibold equals v9; reproducibility.')
    for style in STYLES:
        print(style, report['styles'][style]['clocks']['advance_units'], report['styles'][style]['phase_counters']['summary'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--directory',type=Path,default=ROOT/'fonts/exciting-lilt')
    validate(p.parse_args().directory)
