#!/usr/bin/env python3
"""Compile the authoritative, editable Original 09 UFOs without drawing glyphs."""
# @ref LLP 0092#original-09-heavy-greek-diagonals-and-interface-forms — 09 masters derive from 08, then are authoritative
from __future__ import annotations

import argparse
import copy
import hashlib
from io import BytesIO
import json
from pathlib import Path
import shutil
import unicodedata

from fontTools import agl
from fontTools.designspaceLib import DesignSpaceDocument
from fontTools.otlLib.builder import buildStatTable
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontMath.mathGlyph import MathGlyph
from ttfautohint import ttfautohint
from ufo2ft import compileVariableTTF, compileOTF
import ufoLib2

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_OUT = (Path(__file__).resolve().parent.parent if Path(__file__).parent.name == 'build-source'
               else ROOT / 'fonts/exposure-sans/original-09')
SOURCE_DIR = DEFAULT_OUT / 'sources'
FAMILY = 'Exposure Sans Original 09'
PREFIX = 'ExposureSansOriginal09'
STYLES = {'Regular':400,'Medium':500,'Semibold':600,'Bold':700,
          'Italic':400,'MediumItalic':500,'SemiboldItalic':600,'BoldItalic':700}
EPOCH = 3849984000


def name(ch):
    return agl.UV2AGL.get(ord(ch), f'uni{ord(ch):04X}')


def display_style(style):
    return style.replace('Italic',' Italic').strip()


def normalize_binary(font):
    font['head'].created=font['head'].modified=EPOCH
    font.recalcTimestamp=False
    font['name'].setName('Version 0.009',5,3,1,0x409)
    font['head'].fontRevision=.009
    return font


def load_masters(source, italic=False):
    names=('Italic','BoldItalic') if italic else ('Regular','Bold')
    masters=[ufoLib2.Font.open(source/f'{PREFIX}-{style}.ufo') for style in names]
    assert set(masters[0].keys())==set(masters[1].keys()),'Master glyph inventories differ'
    for glyph in masters[0]:
        other=masters[1][glyph.name]
        assert [[p.type for p in c] for c in glyph]==[[p.type for p in c] for c in other],glyph.name
        assert [c.baseGlyph for c in glyph.components]==[c.baseGlyph for c in other.components],glyph.name
        assert glyph.unicodes==other.unicodes,glyph.name
        for g in (glyph,other):
            assert g.width==round(g.width),(g.name,'fractional advance')
            assert all(p.x==round(p.x) and p.y==round(p.y) for c in g for p in c),(g.name,'fractional source point')
            assert all(a.x==round(a.x) and a.y==round(a.y) for a in g.anchors),(g.name,'fractional anchor')
    assert set(masters[0].kerning)==set(masters[1].kerning),'Kerning keys differ'
    return masters


def designspace(masters,source,italic=False):
    filename=PREFIX+('-Italic' if italic else '')+'.designspace'
    ds=DesignSpaceDocument.fromfile(source/filename)
    assert [(a.tag,a.name,a.minimum,a.default,a.maximum) for a in ds.axes]==[('wght','Weight',400,400,700)]
    names=('Italic','BoldItalic') if italic else ('Regular','Bold')
    expected={f'{PREFIX}-{style}.ufo':f for style,f in zip(names,masters)}
    assert len(ds.sources)==2 and {s.filename for s in ds.sources}==set(expected)
    for src in ds.sources:
        src.font=expected[src.filename]
        assert src.location=={'Weight':400 if src.font is masters[0] else 700}
    assert {(i.styleName,i.location['Weight']) for i in ds.instances}=={
        (display_style(s),w) for s,w in STYLES.items() if s.endswith('Italic')==italic}
    return ds


def export_masters(masters):
    """Resolve touching components at export; keep the source UFOs editable.

    Cedillas/ogoneks deliberately join their base. Their union needs compatible
    curves for a variable font. Detached accents and ordinary component reuse
    remain components; drawing code and path-string data are never inputs.
    """
    import pathops
    from fontTools.pens.areaPen import AreaPen
    from fontTools.varLib.interpolatableHelpers import min_cost_perfect_bipartite_matching
    from edit_geometry import curves, signature, align_contour, outline
    results=[copy.deepcopy(f) for f in masters]
    cleaned=[]
    for gn in masters[0].glyphOrder:
        if not any(f[gn].components for f in masters):continue
        paths=[];unions=[];overlap=False
        for f in masters:
            p=pathops.Path();f[gn].draw(p.getPen(glyphSet=f))
            q=pathops.op(p,pathops.Path(),pathops.PathOp.UNION)
            a=AreaPen();p.draw(a);b=AreaPen();q.draw(b)
            overlap |= abs(abs(a.value)-abs(b.value))>1
            paths.append(p);unions.append(q)
        if not overlap:continue
        cs=[curves(p) for p in unions]
        assert len(cs[0])==len(cs[1]),(gn,'joined component topology differs')
        sigs=[[signature(c) for c in contours] for contours in cs]
        costs=[[sum(((x-y)/max(abs(x),abs(y),50))**2 for x,y in zip(a,b))+(1e6 if a[0]*b[0]<0 else 0)
                for b in sigs[1]] for a in sigs[0]]
        matching,_=min_cost_perfect_bipartite_matching(costs)
        pairs=[align_contour(cs[0][i],cs[1][j],gn) for i,j in enumerate(matching)]
        for i,f in enumerate(results):
            g=f[gn];g.clearContours();g.clearComponents()
            outline([pair[i] for pair in pairs]).draw(g.getPen())
        cleaned.append(gn)
    return results,cleaned


def static_ufo(masters,style):
    t=(STYLES[style]-400)/300
    f=copy.deepcopy(masters[0])
    if t:
        for n in f.keys():
            (MathGlyph(masters[0][n])*(1-t)+MathGlyph(masters[1][n])*t).extractGlyph(f[n],onlyGeometry=True)
        f.kerning={pair:round(masters[0].kerning[pair]*(1-t)+masters[1].kerning[pair]*t) for pair in masters[0].kerning}
    f.info.styleName=display_style(style);f.info.openTypeOS2WeightClass=STYLES[style]
    italic=style.endswith('Italic')
    f.info.styleMapStyleName=('bold italic' if italic else 'bold') if STYLES[style]==700 else ('italic' if italic else 'regular')
    f.info.styleMapFamilyName=FAMILY+(' '+style.replace('Italic','') if STYLES[style] in (500,600) else '')
    f.info.postscriptStemSnapV=[86*(1-t)+144*t]
    f.info.postscriptStemSnapH=[73*(1-t)+104*t]
    return f


def build(out=DEFAULT_OUT, source=SOURCE_DIR, quick=False, upright_only=False):
    out=out.resolve();source=source.resolve();out.mkdir(parents=True,exist_ok=True)
    # This is the only input to compilation. In particular, building never
    # writes back to an authoritative master or recreates it from Python/JSON.
    source_hashes={str(p.relative_to(source)):hashlib.sha256(p.read_bytes()).hexdigest()
                   for p in sorted(source.rglob('*')) if p.is_file()}
    if source != out/'sources':shutil.copytree(source,out/'sources',dirs_exist_ok=True)
    license_file = ROOT/'LICENSE' if (ROOT/'LICENSE').is_file() else source.parent/'LICENSE.txt'
    (out/'LICENSE.txt').write_text(license_file.read_text())
    reports={};variable_hashes={}
    for italic in ([False] if upright_only else [False,True]):
        masters=load_masters(source,italic)
        masters,joined_components=export_masters(masters)
        ds=designspace(masters,source,italic)
        variable=normalize_binary(compileVariableTTF(ds,removeOverlaps=False,useProductionNames=False,cubicConversionError=.0007))
        axes=[{'tag':'wght','name':'Weight','values':[
            {'value':400,'name':'Regular','flags':2,'linkedValue':700},
            {'value':500,'name':'Medium'},{'value':600,'name':'Semibold'},{'value':700,'name':'Bold'}]},
            {'tag':'ital','name':'Italic','values':[{'value':int(italic),'name':'Italic' if italic else 'Roman',
                'flags':0 if italic else 2,**({} if italic else {'linkedValue':1})}]}]
        buildStatTable(variable,axes)
        varstem=PREFIX+('-Italic-Variable' if italic else '-Variable')
        variable.save(out/f'{varstem}.ttf')
        web=copy.deepcopy(variable);web.flavor='woff2';web.save(out/f'{varstem}.woff2')
        for style,weight in STYLES.items():
            if style.endswith('Italic')!=italic:continue
            font=normalize_binary(instantiateVariableFont(variable,{'wght':weight},inplace=False,updateFontNames=True))
            if not quick:
                buffer=BytesIO();font.save(buffer)
                hinted=ttfautohint(in_buffer=buffer.getvalue(),no_info=True,
                    hinting_range_min=8,hinting_range_max=40,hinting_limit=40,increase_x_height=0,
                    gray_stem_width_mode=-1,gdi_cleartype_stem_width_mode=-1,dw_cleartype_stem_width_mode=-1,epoch=1767225600)
                font=normalize_binary(TTFont(BytesIO(hinted),recalcTimestamp=False))
            stem=f'{PREFIX}-{style}';font.save(out/f'{stem}.ttf')
            web=copy.deepcopy(font);web.flavor='woff2';web.save(out/f'{stem}.woff2')
            if not quick:
                cf=compileOTF(static_ufo(masters,style),removeOverlaps=True,overlapsBackend='pathops',useProductionNames=False)
                # CFF decomposes components. Discard construction-only accents
                # afterward, while retaining every encoded glyph and feature.
                from fontTools import subset
                options=subset.Options();options.layout_features=['*'];options.name_IDs=['*']
                options.name_languages=['*'];options.glyph_names=True;options.notdef_outline=True
                subsetter=subset.Subsetter(options=options);subsetter.populate(unicodes=cf.getBestCmap())
                subsetter.subset(cf)
                normalize_binary(cf).save(out/f'{stem}.otf')
            cmap=font.getBestCmap()
            decompositions=[chr(cp) for cp in cmap if unicodedata.normalize('NFD',chr(cp))!=chr(cp)]
            reports[style]={'weight':weight,'italic':italic,'glyphs':len(font.getGlyphOrder()),'characters':len(cmap),
                           'kerning_pairs':len(masters[0].kerning),'canonical_decompositions':decompositions,
                           'joined_components_resolved_at_export':joined_components,
                           'sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.glob(stem+'.*'))}}
            print(style,weight,len(cmap),'characters')
        variable_hashes.update({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.glob(varstem+'.*'))})
    assert source_hashes=={str(p.relative_to(source)):hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in sorted(source.rglob('*')) if p.is_file()},'Compilation changed source files'
    report={'family':FAMILY,'version':'0.009','source_format':'UFO 3, authoritative integer coordinates',
            'provenance':'Our Original 09 UFOs, derived from Original 08 by derive_from_08.py. No third-party font input.',
            'source_sha256':source_hashes,'axis':{'wght':[400,400,700]},'styles':reports,
            'variable_sha256':variable_hashes,
            'hinting':'Static TTFs naturally autohinted at 8–40px; variable fonts unhinted; product ignores hints.'}
    (out/'build-report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,default=DEFAULT_OUT)
    p.add_argument('--source',type=Path,default=SOURCE_DIR);p.add_argument('--quick',action='store_true')
    p.add_argument('--upright-only',action='store_true')
    a=p.parse_args();build(a.out,a.source,a.quick,a.upright_only)
