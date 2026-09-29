#!/usr/bin/env python3
"""Validate the concept's usable coverage, shaping, clocks and real rasterization."""
# @ref LLP 0159#alternate-concept-exciting-lilt — concept admission and evidence limits
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unicodedata

from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
from ufo2ft import compileTTF
import uharfbuzz as hb
from build import FIGURE, make_ufo

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'scripts/fonts/exciting'))
import gates
import render_harness


def shape(data,text,features=None):
    f=hb.Font(hb.Face(data))
    b=hb.Buffer();b.add_str(text);b.guess_segment_properties()
    hb.shape(f,b,features or {})
    return [(i.codepoint,p.x_advance,p.y_advance,p.x_offset,p.y_offset)
            for i,p in zip(b.glyph_infos,b.glyph_positions)]


def validate(directory, rebuild=True):
    path=(directory/'ExcitingLilt-Bold.ttf').resolve()
    font=TTFont(path,checkChecksums=2)
    data=path.read_bytes();cmap=font.getBestCmap()
    report={}
    required=set(range(32,127))|set(range(160,256))|set(map(ord,'ŒœŁł←→↑↓↔€‘’“”–—…−'))
    missing=sorted(required-cmap.keys())
    assert not missing,missing
    report['coverage']={'mapped':len(cmap),'ASCII_and_Latin1':'PASS','required_symbols':'PASS'}
    for ext in ('ttf','otf','woff2'):
        with TTFont(directory/f'ExcitingLilt-Bold.{ext}',checkChecksums=2) as face:
            assert face.getBestCmap()==cmap,ext
            assert face['name'].getDebugName(1)=='Exciting Lilt'
            glyphset=face.getGlyphSet()
            for glyph_name in face.getGlyphOrder():
                pen=BoundsPen(glyphset);glyphset[glyph_name].draw(pen)
                if pen.bounds:
                    assert -face['OS/2'].usWinDescent<=pen.bounds[1]
                    assert pen.bounds[3]<=face['OS/2'].usWinAscent,(ext,glyph_name,pen.bounds)
    report['formats_and_line_clearance']='PASS (TTF / OTF / WOFF2)'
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
    # @ref LLP 0159#lilt-v10-a-heavier-bold — tabular figures at the heavier weight's common advance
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
    source,_=make_ufo()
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
    if rebuild:
        with tempfile.TemporaryDirectory(prefix='lilt-rebuild-') as td:
            subprocess.run([sys.executable,str(Path(__file__).with_name('build.py')),'--out',td],check=True,capture_output=True)
            for ext in ('ttf','otf','woff2'):
                filename=f'ExcitingLilt-Bold.{ext}'
                assert (directory/filename).read_bytes()==(Path(td)/filename).read_bytes(),filename
            original={p.relative_to(directory/'ExcitingLilt-Bold.ufo'):p.read_bytes() for p in (directory/'ExcitingLilt-Bold.ufo').rglob('*') if p.is_file()}
            fresh={p.relative_to(Path(td)/'ExcitingLilt-Bold.ufo'):p.read_bytes() for p in (Path(td)/'ExcitingLilt-Bold.ufo').rglob('*') if p.is_file()}
            assert original==fresh,'UFO reproducibility'
        report['reproducibility']='PASS (byte-identical TTF, OTF, WOFF2 and UFO)'
    report['font_sha256']=hashlib.sha256(data).hexdigest()
    report['harness_sha256']=hashlib.sha256(render_harness.harness_binary().read_bytes()).hexdigest()
    report['limits']='Concept proof; no owner acceptance, physical-device trial, hinting program or full fontbakery certification.'
    (directory/'validation.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    print('PASS: coverage, three formats, accents, 1,440 clocks, kerning, contours, 16-phase counters and reproducibility.')
    print(counter['summary'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--directory',type=Path,default=ROOT/'fonts/exciting-lilt')
    validate(p.parse_args().directory)
