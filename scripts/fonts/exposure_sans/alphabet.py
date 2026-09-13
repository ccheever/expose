"""A2's shared contour language and explicit alphabet refinements.

@ref LLP 0092#alphabet-extension-a2 — complete the character set without adding quirks.
The outlines remain Inter-derived, © 2016 The Inter Project Authors, SIL OFL 1.1.
"""
from __future__ import annotations

from collections import Counter, defaultdict
import math
import unicodedata

from fontTools.pens.recordingPen import DecomposingRecordingPen

A1 = frozenset('acegsrn')
# Each adjustment names a semantic point group in the pinned Inter topology:
# (indices, horizontal delta, vertical delta), in the original 2048-unit em.
# Straight strokes retain their thickness; changes are at joins or terminals.
MANUAL = {
    'f': ([3,20], [([0,1,2,3],0,-8), ([11,12],-6,-8), ([13,14],-6,8)]),
    'h': ([22], [([8,20],-16,0), ([10,18],16,0)]),
    'k': ([6,10,14], [([0,1,2,5,6,12,13],0,-8)]),
    'm': ([41], [([7,37],-12,0), ([9,35],12,0), ([15,27],-12,0), ([17,25],12,0)]),
    't': ([3,19], [([0,1,2,3],0,-8), ([11,12],-6,-5), ([13,14],-6,5)]),
    'u': ([22], [([1,9],-16,0), ([22,11],16,0)]),
    'v': ([13], [([6,7],0,8), ([5,8],0,4)]),
    'w': ([35], [([6,7,16,17],0,8), ([5,8,15,18],0,4), ([29,30],0,-6)]),
    'x': ([27], [([1,2,8,9,15,16,22,23],0,-6), ([7,10,21,24],0,-3)]),
    'y': ([26], [([13,14],0,8), ([12,15],0,4)]),
    'z': ([11], [([4,5],8,0), ([10,11],-8,0)]),
    'A': ([13,17], [([14,15,16,17],0,-12)]),
    'B': ([19,29,39], [([9,10,11,12,27,28,29,30,31,32],0,-10)]),
    'C': ([37], [([12,13,14,15,31,32,33,34],-8,0)]),
    'E': ([11], [([5,6,7,8],0,-12), ([6,7],-12,0)]),
    'F': ([9], [([5,6,7,8],0,-12), ([6,7],-12,0)]),
    'G': ([39], [([12,13,14,15],-8,0), ([31,32,33,34,35,36],0,-10)]),
    'H': ([11], [([3,4,9,10],0,-12)]),
    'J': ([17], [([3,4,5,6],0,-8), ([2,7],0,-4)]),
    'K': ([9,16,20], [([0,1,2,3,8,9,18,19],0,-8)]),
    'L': ([5], [([4,5],-10,0)]),
    'M': ([45], [([8,9],0,8), ([7,10],0,4)]),
    'N': ([27], [([7,8],0,6), ([21,22],0,-6)]),
    'P': ([23], [([8,9,10,11,12,13,14,15],0,-8)]),
    'Q': ([7,23,39], [([4,5],-10,14)]),
    'R': ([23,27], [([8,9,10,11,12,13,14,15,25,26],0,-8)]),
    'S': ([50], [([16,17,40,41],0,8), ([18,19,42,43],0,-8)]),
    'T': ([7], [([0,1],8,0), ([2,3],-8,0)]),
    'V': ([13], [([6,7],0,8), ([5,8],0,4)]),
    'W': ([37], [([7,8,19,20],0,8), ([6,9,18,21],0,4), ([32,33],0,-6)]),
    'X': ([31], [([1,2,9,10,17,18,25,26],0,-6), ([8,11,24,27],0,-3)]),
    'Y': ([15], [([1,14,7,8],0,-8), ([6,9],0,-4)]),
    'Z': ([23], [([10,11],8,0), ([22,23],-8,0)]),
    'one': ([7], [([5,6],8,0)]),
    'two': ([31], [([30,31],-8,0)]),
    'three': ([52], [([17,18,19,20,44,45],0,-8)]),
    'four': ([9,15], [([0,1,6,7,8,9],0,-8)]),
    'five': ([38], [([23,24],-8,0), ([19,20],0,4), ([21],0,-4)]),
    'six': ([34,51], [([14,15],0,-8), ([13,16],0,-4)]),
    'seven': ([7], [([3,4],8,0)]),
    'nine': ([34,51], [([4,5],0,8), ([3,6],0,4)]),
    'hyphen': ([3], [([0,1],-6,0), ([2,3],6,0)]),
    'bracketleft': ([7], [([2,3,6,7],-8,0)]),
    'bracketright': ([7], [([0,1,4,5],8,0)]),
}


def eligible_glyphs(font):
    """Include every supported script, marks, figures, punctuation and currency.

    Technical symbols and enclosing geometries stay exact. Unencoded glyphs
    are included through their named base or a character's component graph.
    """
    cmap = font.getBestCmap()
    eligible = {name for cp,name in cmap.items()
                if unicodedata.category(chr(cp))[0] in 'LMNP'
                or unicodedata.category(chr(cp)) == 'Sc'}
    geometric = {name for cp,name in cmap.items()
                 if unicodedata.category(chr(cp)) in ('Sm','So')}
    for name in font.getGlyphOrder():
        if name.split('.')[0] in eligible:
            eligible.add(name)
    pending = list(eligible)
    while pending:
        name = pending.pop()
        glyph = font['glyf'][name]
        if glyph.isComposite():
            for component in glyph.components:
                child = component.glyphName
                if child not in eligible and child not in geometric:
                    eligible.add(child)
                    pending.append(child)
    return eligible


def lengthen_tangents(glyph, amount):
    """Broaden the approach to round extrema; keep endpoints and tangent lines.

    Moving only quadratic handles along their existing horizontal/vertical
    tangent retains extrema, stroke endpoints and direction continuity. Each
    movement is bounded by 12% of the handle's existing length. Small marks get
    a proportionally smaller adjustment. This is not affine outline scaling.
    """
    coordinates = list(glyph.coordinates)
    changed = 0
    start = 0
    for end in glyph.endPtsOfContours:
        contour = coordinates[start:end+1]
        width = max(x for x,y in contour)-min(x for x,y in contour)
        height = max(y for x,y in contour)-min(y for x,y in contour)
        maximum = 8 * min(1.0, min(width,height)/1100) * amount
        for i in range(start,end+1):
            if glyph.flags[i] & 1:
                continue
            x,y = coordinates[i]
            neighbours = [start+(i-start-1) % (end-start+1),
                          start+(i-start+1) % (end-start+1)]
            candidates = []
            for j in neighbours:
                a,b = coordinates[j]
                if abs(y-b) < .01 and abs(x-a) > 1:
                    candidates.append((min(maximum,abs(x-a)*.12), 0, math.copysign(1,x-a)))
                elif abs(x-a) < .01 and abs(y-b) > 1:
                    candidates.append((min(maximum,abs(y-b)*.12), 1, math.copysign(1,y-b)))
            # One tangent per handle. Ambiguous/straight collinear controls do
            # not justify changing the contour; they retain the source design.
            if len(candidates) == 1:
                distance,axis,sign = candidates[0]
                if distance:
                    glyph.coordinates[i] = (x+distance*sign,y) if axis==0 else (x,y+distance*sign)
                    changed += 1
        start = end+1
    return changed


def sculpt_alphabet(font, amount, weight):
    strength = amount * {100:.65,400:1.0,900:.55}[weight]
    eligible = eligible_glyphs(font)
    glyphs = font['glyf']
    # Carry any intentional left-edge change into the sidebearing while
    # retaining each glyph's advance and the source's rounding conventions.
    old_left = {}
    for name in font.getGlyphOrder():
        coordinates,_,_ = glyphs[name].getCoordinates(glyphs)
        if coordinates:
            old_left[name] = min(x for x,y in coordinates)
    for name,(ends,_) in MANUAL.items():
        if glyphs[name].isComposite() or list(glyphs[name].endPtsOfContours)!=ends:
            raise ValueError('A2 source topology changed: '+name)
    for name in font.getGlyphOrder():
        glyph = glyphs[name]
        if name not in eligible or name in A1 or glyph.isComposite() or not glyph.numberOfContours:
            continue
        base = name.split('.')[0]
        if base in MANUAL:
            ends,adjustments = MANUAL[base]
            # Matching topologies cover f/i ligature helpers and several
            # proportional, tabular and small-figure variants. Other alternate
            # constructions receive the shared curve pass, not guessed indices.
            if list(glyph.endPtsOfContours)==ends:
                base_coords = glyphs[base].coordinates
                base_height = max(y for x,y in base_coords)-min(y for x,y in base_coords)
                height = max(y for x,y in glyph.coordinates)-min(y for x,y in glyph.coordinates)
                factor = strength * min(1.0,height/base_height)
                for indices,dx,dy in adjustments:
                    for index in indices:
                        x,y = glyph.coordinates[index]
                        glyph.coordinates[index] = (x+dx*factor,y+dy*factor)
        # The A1 shoulder vocabulary is already explicit in these three forms.
        # Avoid applying it twice to the same anatomical feature.
        if base not in {'h','m','u'}:
            lengthen_tangents(glyph,strength)
    for name,left in old_left.items():
        coordinates,_,_ = glyphs[name].getCoordinates(glyphs)
        delta = min(x for x,y in coordinates)-left
        advance, bearing = font['hmtx'][name]
        font['hmtx'][name] = (advance,bearing+delta)


def inventory(font):
    """Account for every glyph, including intentional non-changes."""
    sets = [font.getGlyphSet(location={'wght':400,'opsz':14,'FORM':f}) for f in [0,100]]
    cmap = defaultdict(list)
    for cp,name in font.getBestCmap().items():
        cmap[name].append(f'U+{cp:04X}')
    eligible = eligible_glyphs(font)
    rows = []
    directly = []
    for name in font.getGlyphOrder():
        drawings=[]
        for glyphset in sets:
            pen=DecomposingRecordingPen(glyphset)
            glyphset[name].draw(pen)
            drawings.append(pen.value)
        glyph=font['glyf'][name]
        changed=drawings[0]!=drawings[1]
        if changed:
            status='inherited' if glyph.isComposite() else 'direct'
            reason='Component inherits A2 contours' if glyph.isComposite() else 'Shared tangent refinement and/or explicit join/terminal edit'
            if not glyph.isComposite():directly.append(name)
        elif name in A1:
            status='preserved-a1';reason='Owner-liked A1 contour retained exactly'
        elif not drawings[0]:
            status='spacing';reason='Empty/spacing/control glyph; no outline to alter'
        elif name not in eligible:
            status='retained-symbol';reason='Technical/geometric symbol or interface helper retains its defined construction'
        else:
            status='retained-construction';reason='Straight construction, A1-dependent form, or no safe shared-tangent change; no added quirk'
        rows.append({'glyph':name,'unicode':cmap[name],'status':status,'reason':reason})
    return {'summary':dict(Counter(r['status'] for r in rows)),
            'total_glyphs':len(rows),'directly_edited':directly,'glyphs':rows}
