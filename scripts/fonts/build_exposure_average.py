#!/usr/bin/env python3
"""Build the Inter-derived A1/A2 studies or A3 grotesque refinement with a FORM axis.

@ref LLP 0092#fresh-letterform-study-a1 — change contours, isolate proportions.
@ref LLP 0092#alphabet-extension-a2 — extend the family while preserving A1.
@ref LLP 0092#helvetica-and-san-francisco-direction-a3 — quieter grotesque shapes.
@ref LLP 0158#required-surfaces — retain upstream credit and bundle the OFL.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path

import fontTools
from fontTools import varLib
from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, SourceDescriptor
from fontTools.misc.roundTools import otRound
from fontTools.otlLib.builder import buildStatTable
from fontTools.ttLib import TTFont
from fontTools.ttLib.scaleUpem import scale_upem
from fontTools.ttLib.tables._f_v_a_r import NamedInstance
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

from build_exposure_sans import ATTRIBUTION_STRINGS, enforce_attribution, name_table_report
from build_exposure_v4 import decompose_transformed
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parents[2]
DIRECTORY = ROOT / 'fonts/exposure-sans/average'
SOURCE = DIRECTORY / 'sources/InterVariable.ttf'
EXPECTED_TOPOLOGY = {'a': [39, 57], 'c': [37], 'e': [39], 'g': [37, 53],
                     's': [43], 'r': [19], 'n': [22]}
WEIGHT_NAMES = ['Thin', 'ExtraLight', 'Light', 'Regular', 'Medium', 'SemiBold',
                'Bold', 'ExtraBold', 'Black']
# Four-way reference heights at regular weight. SF/Helvetica values are the
# measurements already recorded in LLP 0092; their binaries are not build inputs.
CAP_EM = (1490 / 2048 + .710 + 1443 / 2048 + 1469 / 2048) / 4
TEXT_X_EM = (1118 / 2048 + .530 + 1078 / 2048 + 1071 / 2048) / 4
DISPLAY_X_EM = (1056 / 2048 + .530 + 1040 / 2048 + 1071 / 2048) / 4
SCALE_UNITS = round(2048 * CAP_EM / (1490 / 2048))
SOURCE_OPSZ = {
    size: 14 + (1118 - height * 2048 * 2048 / SCALE_UNITS) / 62 * 18
    for size, height in [(14, TEXT_X_EM), (32, DISPLAY_X_EM)]
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sculpt(font, amount, weight):
    """Edit semantic groups of original quadratic points, before em scaling.

    Indices deliberately target the pinned source and fail on topology drift.
    Terminal endpoints and neighbouring handles move together. a's added points
    collapse to the original straight foot at FORM=0, so both masters have the
    same topology without changing the control's visible outline.
    """
    for name, ends in EXPECTED_TOPOLOGY.items():
        if list(font['glyf'][name].endPtsOfContours) != ends:
            raise ValueError('Source topology changed: ' + name)
    strength = amount * ({100: .65, 400: 1.0, 900: .55}[weight])
    def move(name, indices, dx=0, dy=0):
        points = font['glyf'][name].coordinates
        for index in indices:
            x, y = points[index]
            points[index] = (x + dx * strength, y + dy * strength)

    # c: halve the terminal slope, and pull the ends slightly back. These are
    # actual changes to the aperture and curve approach, with the bowl retained.
    move('c', [12, 13], -10, -13)
    move('c', [14, 15], -10, 13)
    move('c', [31, 32], -10, -13)
    move('c', [33, 34], -10, 13)
    # e: lower the crossbar as one piece, preserving its thickness; flatten
    # the lower terminal and broaden the upper-right counter very slightly.
    move('e', [13, 14, 15, 16, 17, 18], dy=-14)
    move('e', [19], dy=-7)
    move('e', [20, 21], dx=8)
    move('e', [34, 35], -8, -14)
    move('e', [36, 37], -8, 14)
    # s: flatter cuts and a less diagonal middle spine; move both boundaries
    # together to retain the central stroke's thickness.
    move('s', [3, 4], dy=13)
    move('s', [5, 6], dy=-13)
    move('s', [25, 26], dy=-13)
    move('s', [27, 28], dy=13)
    move('s', [13, 14, 36, 35], dy=9)
    move('s', [15, 16, 37, 38], dy=-9)
    # g: lift the bottom of the descending bowl instead of squeezing the
    # horizontal stroke. Its outer and inner bottom remain 157 units apart.
    move('g', [0, 1, 8, 9, 10, 37], dy=48)
    move('g', [2, 7, 11, 36], dy=30)
    move('g', [3, 6, 35], dy=14)
    move('g', [4], dy=25)
    move('g', [5], dy=-15)
    # r: flatter shoulder and shorter overhang, preserving terminal thickness.
    move('r', [6, 7, 8, 9, 10, 11, 12, 13, 14], dy=-16)
    move('r', [7, 8, 9, 10, 11, 12, 13, 14], dx=-24)
    move('r', [6, 15], dx=-12)
    move('r', [5, 15], dy=-8)
    # n: a wider crown transition, without moving either vertical stem.
    move('n', [8, 20], dx=-16)
    move('n', [10, 18], dx=16)
    # a: soften the upper hook and introduce a small curved exit foot.
    move('a', [21, 22], dy=18)
    move('a', [23, 24], dy=-18)
    glyph = font['glyf']['a']
    old, flags = list(glyph.coordinates), list(glyph.flags)
    right, left = old[33][0], old[34][0]
    join = old[35][1]
    t = strength * .65
    foot = [(right, 170*t), (right, 100*t), (right+55*t, 100*t),
            (right+78*t, 100*t), (right+78*t, 0),
            (left+(right-left)*.5*t, -8*t), (left+30*t, 40*t),
            (left, 70*t), (left, join)]
    glyph.coordinates = GlyphCoordinates(old[:33] + foot + old[36:])
    glyph.flags = type(glyph.flags)(flags[:33] + [1,0,1,1,1,0,1,0,1] + flags[36:])
    glyph.endPtsOfContours = [end + 6 for end in glyph.endPtsOfContours]


def rename(font, edition='A1'):
    family = 'Exposure Sans ' + edition
    records = dict(ATTRIBUTION_STRINGS)
    records.update({1: family, 2: 'Regular', 3: '5.001;EXPO;ExposureSansA1-Regular',
                    4: family, 5: 'Version 5.001', 6: 'ExposureSansA1-Regular',
                    16: family, 17: 'Regular', 25: 'ExposureSansA1Variable'})
    records[10] = (family + ' is derived from Inter by Rasmus Andersson and The Inter '
                   'Project Authors, under SIL OFL 1.1. A first contour study informed '
                   'by Geist, San Francisco and Helvetica; not a literal outline average. '
                   'The FORM axis compares the unsculpted Inter-derived control (0) '
                   'with the candidate (100). No upstream endorsement.')
    if edition in ('A2', 'A3'):
        records = {key: value.replace('A1', 'A2').replace('5.001', '5.002')
                   for key, value in records.items()}
        records[10] = (family + ' is derived from Inter by Rasmus Andersson and The Inter '
                       'Project Authors, SIL OFL 1.1. Extends A1 with coordinated contour '
                       'refinements across the supported alphabet, figures and punctuation. '
                       'FORM compares preserved A1 letterforms (0) with A2 (100). '
                       'Geist, San Francisco and Helvetica are design references. '
                       'No upstream endorsement.')
    if edition == 'A3':
        records = {key: value.replace('A2', 'A3').replace('5.002', '5.003')
                   for key, value in records.items()}
        records[10] = (family + ' is derived from Inter by Rasmus Andersson and The Inter '
                       'Project Authors, SIL OFL 1.1. A quieter grotesque study informed by '
                       'Helvetica and San Francisco, with smaller lowercase, level terminals '
                       'and softened square dots. FORM compares A2 (0) with A3 (100). '
                       'Inter is the sole outline source. No upstream endorsement.')
    # Preserve the pinned upstream copyright and trademark verbatim.
    for field in [0, 7]:
        records[field] = font['name'].getDebugName(field)
    for record in font['name'].names:
        if record.nameID in records and records[record.nameID] is not None:
            record.string = records[record.nameID].encode(record.getEncoding())
    for field, value in records.items():
        if value is not None:
            font['name'].setName(value, field, 3, 1, 0x409)
    font['head'].fontRevision = {'A1':5.001, 'A2':5.002, 'A3':5.003}[edition]
    font.recalcTimestamp = False
    font['fvar'].instances = []
    for weight, label in zip(range(100, 1000, 100), WEIGHT_NAMES):
        instance = NamedInstance()
        instance.subfamilyNameID = font['name'].addName(label)
        instance.postscriptNameID = 65535
        instance.coordinates = {'opsz': 14, 'wght': weight, 'FORM': 100}
        font['fvar'].instances.append(instance)
    buildStatTable(font, [
        {'tag':'wght', 'name':'Weight', 'ordering':0, 'values':[
            {'value': w, 'name': n, 'flags': 2 if w == 400 else 0}
            for w,n in zip(range(100,1000,100),WEIGHT_NAMES)]},
        {'tag':'opsz', 'name':'Optical size', 'ordering':1, 'values':[
            {'value':14,'name':'Text','flags':2}, {'value':32,'name':'Display'}]},
        {'tag':'FORM', 'name':'Letterform study', 'ordering':2, 'values':[
            {'value':0,'name':'Control'}, {'value':100,'name':'Sculpted','flags':2}]}
    ], elidedFallbackName='Regular')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--edition', choices=['A1', 'A2', 'A3'], default='A1')
    args = parser.parse_args()
    edition = args.edition
    args.output = args.output or (DIRECTORY / edition.lower() if edition != 'A1' else DIRECTORY)
    if edition != 'A1':
        from exposure_sans.alphabet import sculpt_alphabet, inventory
    if edition == 'A3':
        from exposure_sans.grotesque import sculpt_grotesque, optical_shift, inventory_a3
    source_info = json.loads((DIRECTORY / 'sources/provenance.json').read_text())
    if sha(SOURCE) != source_info['InterVariable.ttf']['sha256']:
        raise ValueError('Pinned Inter source hash changed')
    source = TTFont(SOURCE, recalcTimestamp=False)
    document = DesignSpaceDocument()
    for tag, lo, default, hi in [('opsz',14,14,32),('wght',100,400,900),('FORM',0,100,100)]:
        axis = AxisDescriptor()
        axis.name = axis.tag = tag
        axis.minimum, axis.default, axis.maximum = lo, default, hi
        document.addAxis(axis)
    bounds = [0,0]
    for form in [0,100]:
        for size in [14,32]:
            for weight in [100,400,900]:
                font = instantiateVariableFont(source, {'opsz':SOURCE_OPSZ[size] + (optical_shift(size)*form/100 if edition == 'A3' else 0), 'wght':weight},
                                               inplace=False, optimize=False)
                sculpt(font, 1 if edition != 'A1' else form/100, weight)
                if edition != 'A1':
                    sculpt_alphabet(font, 1 if edition == 'A3' else form/100, weight)
                if edition == 'A3':
                    sculpt_grotesque(font, form/100, weight)
                scale_upem(font, SCALE_UNITS)
                font['head'].unitsPerEm = 2048
                # Keep typography line metrics stable, independent of geometry.
                for tag, fields in {'hhea':['ascent','descent','lineGap'],
                                    'OS/2':['sTypoAscender','sTypoDescender','sTypoLineGap']}.items():
                    for field in fields:
                        setattr(font[tag],field,getattr(source[tag],field))
                decompose_transformed(font)
                for name in font.getGlyphOrder():
                    glyph = font['glyf'][name]
                    if not glyph.isComposite() and glyph.numberOfContours:
                        glyph.coordinates.toInt()
                        glyph.removeHinting()
                    glyph.recalcBounds(font['glyf'])
                    if glyph.numberOfContours:
                        bounds[0] = max(bounds[0],glyph.yMax)
                        bounds[1] = min(bounds[1],glyph.yMin)
                for tag in ['fpgm','prep','cvt ','hdmx','VDMX','LTSH']:
                    if tag in font: del font[tag]
                master = SourceDescriptor()
                master.name = f'{form}-{size}-{weight}'
                master.location = {'FORM':form,'opsz':size,'wght':weight}
                master.font = font
                document.addSource(master)
                print('master',master.name,flush=True)
    font,_,_ = varLib.build(document, optimize=edition == 'A1')
    if edition != 'A1':
        # Ordinary IUP compression allows a half-unit outline error. FORM is
        # comparison instrument: keep its deltas lossless and the Regular/Text
        # control exact. Weight/opsz retain their historical rounding policy;
        # the test records the resulting tiny differences away from default.
        for name, variations in font['gvar'].variations.items():
            coordinates, controls = font['glyf']._getCoordinatesAndControls(name, font['hmtx'].metrics)
            for variation in variations:
                variation.optimize(coordinates, controls.endPts,
                                   tolerance=0 if 'FORM' in variation.axes else .5,
                                   isComposite=font['glyf'][name].isComposite())
    font['avar'] = copy.deepcopy(source['avar'])
    font['avar'].segments['FORM'] = {-1.0:-1.0,0.0:0.0,1.0:1.0}
    font['OS/2'].fsSelection |= 1 << 7
    font['OS/2'].usWinAscent = bounds[0]+2
    font['OS/2'].usWinDescent = -bounds[1]+2
    rename(font, edition)
    args.output.mkdir(parents=True,exist_ok=True)
    paths = []
    variable = args.output/f'ExposureSans-{edition}.ttf'
    font.save(variable)
    paths.append(variable)
    font.flavor = 'woff2'
    font.save(args.output/f'ExposureSans-{edition}.woff2')
    font.flavor = None
    control = instantiateVariableFont(font, {'FORM':0}, inplace=False)
    for record in control['name'].names:
        if record.nameID in [1,3,4,6,16,25]:
            record.string = record.toUnicode().replace(edition,edition+'Control').encode(record.getEncoding())
    path = args.output/f'ExposureSans-{edition}-Control.ttf'
    control.save(path)
    paths.append(path)
    for weight,label in [(400,'Regular'),(500,'Medium'),(600,'SemiBold'),(700,'Bold')]:
        static = instantiateVariableFont(font, {'wght':weight,'opsz':14,'FORM':100}, inplace=False)
        static['OS/2'].fsSelection &= ~((1 << 5) | (1 << 6))
        static['OS/2'].fsSelection |= 1 << (5 if weight == 700 else 6)
        static['head'].macStyle = (static['head'].macStyle & ~1) | int(weight == 700)
        # Give each static its own legacy family except the Regular/Bold pair.
        family = 'Exposure Sans '+edition + (' '+label if weight in [500,600] else '')
        for field,value in {1:family,2:label if weight in [400,700] else 'Regular',
                            3:{'A1':'5.001','A2':'5.002','A3':'5.003'}[edition]+';EXPO;ExposureSans'+edition+'-'+label,
                            4:'Exposure Sans '+edition+' '+label,
                            6:'ExposureSans'+edition+'-'+label,16:'Exposure Sans '+edition,17:label}.items():
            for record in static['name'].names:
                if record.nameID == field: record.string = value.encode(record.getEncoding())
        path = args.output/f'ExposureSans-{edition}-{label}.ttf'
        static.save(path)
        paths.append(path)
    enforce_attribution([name_table_report(p) for p in paths])
    (args.output/'OFL.txt').write_bytes((DIRECTORY/'sources/OFL-Inter.txt').read_bytes())
    manifest = {'credit':'Derived from Inter, © 2016 The Inter Project Authors, SIL OFL 1.1',
                'status':edition+' contour experiment; V2 remains the product baseline',
                'fonttools_version':fontTools.__version__,'source_sha256':sha(SOURCE),
                'scale_units':SCALE_UNITS,'source_opsz':SOURCE_OPSZ,
                'reference_heights_em':{'cap':CAP_EM,'text_x':TEXT_X_EM,'display_x':DISPLAY_X_EM},
                'sculpted_glyphs':list(EXPECTED_TOPOLOGY),
                'axes':{'wght':[100,400,900],'opsz':[14,14,32],'FORM':[0,100,100]},
                'files':{p.name:sha(p) for p in paths}}
    if edition == 'A2':
        report = inventory(font)
        (args.output/'glyph-inventory.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
        manifest['glyph_summary'] = report['summary']
        manifest['sculpted_glyphs'] = report['directly_edited']
        manifest['preserved_a1_glyphs'] = list(EXPECTED_TOPOLOGY)
    if edition == 'A3':
        report = inventory_a3(font)
        (args.output/'glyph-inventory.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
        manifest['glyph_summary'] = report['summary']
        manifest['sculpted_glyphs'] = report['directly_edited']
        manifest['source_opsz_candidate'] = {s:SOURCE_OPSZ[s]+optical_shift(s) for s in [14,32]}
        manifest['reference_heights_em'] = {'note':'Historical A1/A2 reference mean; A3 uses the recorded shifted source optical designs'}
    (args.output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(variable)


if __name__ == '__main__':
    main()
