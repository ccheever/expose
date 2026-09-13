"""A3: restrained Helvetica/SF direction, using only pinned Inter outlines.

@ref LLP 0092#helvetica-and-san-francisco-direction-a3 — change rhythm and terminals.
Derived from Inter, © 2016 The Inter Project Authors, SIL OFL 1.1.
"""
from collections import Counter

from exposure_sans.alphabet import inventory


def optical_shift(size):
    """Use upstream's coordinated counters, strokes, spacing and mark anchors."""
    return {14: 2.6, 32: 1.2}[size]


TOPOLOGY = {'a':[45,63], 'c':[37], 'e':[39], 's':[43], 'r':[19],
            't':[3,19], 'f':[3,20], 'period':[11], 'uni0307':[11]}


def sculpt_grotesque(font, amount, weight):
    glyphs = font['glyf']
    for name, ends in TOPOLOGY.items():
        if glyphs[name].isComposite() or list(glyphs[name].endPtsOfContours) != ends:
            raise ValueError('A3 source topology changed: '+name)
    strength = amount * {100:.65,400:1.,900:.55}[weight]
    old_left = {}
    for name in font.getGlyphOrder():
        coordinates,_,_ = glyphs[name].getCoordinates(glyphs)
        if coordinates:
            old_left[name] = min(x for x,y in coordinates)

    def move(name, indices, dx=0, dy=0):
        for i in indices:
            x,y = glyphs[name].coordinates[i]
            glyphs[name].coordinates[i] = (x+dx*strength,y+dy*strength)

    def level(name, first, second, axis=1):
        # Terminal endpoint and its adjacent handle travel together, preserving
        # the incoming tangent. At Regular the two endpoints become level.
        points = glyphs[name].coordinates
        center = (points[first[0]][axis]+points[second[0]][axis])/2
        for group in [first,second]:
            delta = center-points[group[0]][axis]
            move(name, group, **({'dy':delta} if axis else {'dx':delta}))

    # Lowercase c/e/s lose the remaining diagonal cut, with modestly quieter
    # apertures. Their existing bowl contours and double-storey construction stay.
    level('c',[13,12],[14,15]); level('c',[32,31],[33,34])
    move('c',[12,13,14,15,31,32,33,34],dx=10)
    level('e',[35,34],[36,37]); move('e',[34,35,36,37],dy=8)
    level('s',[4,3],[5,6]); level('s',[26,25],[27,28])
    # The a exit is a slightly more developed curve, not a serif. Keep its
    # bottom on the baseline and move the inner turn with the outer turn.
    move('a',[33],dy=26); move('a',[34,35,36],dy=18)
    move('a',[35,36,37],dx=16); move('a',[38,39,40],dx=7,dy=4)
    # Level the shoulder's small flare while retaining a vertical cut on r.
    points=glyphs['r'].coordinates
    for indices, target in [([8,9,10],points[7][1]),([11,12,13],points[14][1])]:
        for i in indices: move('r',[i],dy=target-points[i][1])
    move('r',list(range(7,15)),dx=-8)
    # Conventional upright exit cuts on the t and f hooks. Control points
    # move with the terminal endpoints instead of kinking the curve approach.
    level('t',[12,11],[13,14],axis=0)
    level('f',[12,11],[13,14],axis=0)
    # A small rounded-square tendency in dots gives a Helvetica-like detail
    # while retaining curved corners. It reaches i/j, accents and punctuation
    # through components, and matching small/case variants through topology.
    for name in font.getGlyphOrder():
        glyph=glyphs[name]
        if name.split('.')[0] not in {'period','uni0307'} or glyph.isComposite():
            continue
        if list(glyph.endPtsOfContours) != [11]:
            continue
        points=list(glyph.coordinates)
        cx=(min(x for x,y in points)+max(x for x,y in points))/2
        cy=(min(y for x,y in points)+max(y for x,y in points))/2
        rx=(max(x for x,y in points)-min(x for x,y in points))/2
        ry=(max(y for x,y in points)-min(y for x,y in points))/2
        for i,((x,y),flag) in enumerate(zip(points,glyph.flags)):
            if flag & 1: continue
            # Off-curve controls approach their quadrant's corner. Extrema,
            # dot size and smooth horizontal/vertical tangents remain fixed.
            dx=((cx+rx if x>cx else cx-rx)-x)*.24
            dy=((cy+ry if y>cy else cy-ry)-y)*.24
            move(name,[i],dx,dy)
    for name,left in old_left.items():
        coordinates,_,_ = glyphs[name].getCoordinates(glyphs)
        advance,bearing=font['hmtx'][name]
        font['hmtx'][name]=(advance,bearing+min(x for x,y in coordinates)-left)


def inventory_a3(font):
    report=inventory(font)
    for row in report['glyphs']:
        if row['status'] in ('direct','inherited'):
            row['reason'] = ('Coordinated optical design and/or explicit A3 terminal/dot edit'
                             if row['status']=='direct' else 'Component inherits A3 geometry')
        elif row['status'] != 'spacing':
            row['status']='retained-a2'
            row['reason']='A2 outline retained at Regular/Text; spacing may follow optical design'
    report['summary']=dict(Counter(r['status'] for r in report['glyphs']))
    return report
