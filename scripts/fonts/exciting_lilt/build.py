#!/usr/bin/env python3
"""Build Exciting Lilt Semibold and Bold from original cubic outlines; no font is an input.

Run with .venv/fonts/bin/python scripts/fonts/exciting_lilt/build.py.
Coordinates are font units, y up. This file is the editable drawing source
for both styles.
"""
# @ref LLP 0159#alternate-concept-exciting-lilt — fresh modulated display drawing
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path
import unicodedata

import pathops
from fontTools import agl
from fontTools.misc.transform import Transform
from fontTools.svgLib.path import parse_path
from fontTools.ttLib import TTFont
import ufoLib2
from ufoLib2.objects import Anchor
from ufo2ft import compileTTF, compileOTF
from terminals import finish as _finish, flare as _flare
import weight

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_OUT = ROOT / "fonts/exciting-lilt"
EPOCH = 3849984000  # 2026-01-01 in the OpenType epoch; reproducible output.

# @ref LLP 0159#lilt-v10-a-heavier-bold — the Bold carries the display role's mass
# v9's 120-unit waist on its 548 x-height set a lowercase no darker than
# Exposure Sans Semibold (ink density 0.505 against 0.513; Sans Bold 0.562).
# Every finished drawing now grows by an ellipse with half-axes of 11 and 6:
# stems gain 22 and horizontals about 10, so the contrast stays moderate, and the
# zones are restored so strokes thicken inward from the baseline, x-height,
# cap height, ascender and descender. Each sidebearing gives back 5 units.
# @ref LLP 0159#lilt-v10-semibold-and-bold — one source, two styles
# Semibold is v9's drawing exactly: no weight pass and none of the redraws
# that keep the Bold's 17px counters open. Every such choice below goes
# through per_style(), so the two styles differ only where it says so.
STYLES = {
    'Semibold': {'weight_class': 600, 'weight': {'dx': 0, 'dy': 0, 'room': 0}, 'flare': 1.0,
                 'names': {'styleMapFamilyName': 'Exciting Lilt Semibold', 'styleMapStyleName': 'regular',
                           'openTypeNamePreferredFamilyName': 'Exciting Lilt',
                           'openTypeNamePreferredSubfamilyName': 'Semibold'}},
    'Bold': {'weight_class': 700, 'weight': {'dx': 11, 'dy': 6, 'room': 5}, 'flare': 1.18, 'names': {}},
}
X_HEIGHT = 548
MATH_AXIS = 314


def use_style(style):
    """Select the style that every drawing, spacing and kerning rule reads."""
    global STYLE, WEIGHT, FLARE, FIGURE, SHIFT
    STYLE = style
    WEIGHT = dict(STYLES[style]['weight'])
    # Flares grow with the stems so the ends keep v9's 1.29 end-to-waist ratio.
    FLARE = STYLES[style]['flare']
    FIGURE = 651 + 2 * WEIGHT['dx'] - 2 * WEIGHT['room']
    SHIFT = WEIGHT['dx'] - WEIGHT['room']


def per_style(**values):
    """This style's value: Semibold's is v9's drawing, Bold's the v10 redraw."""
    return values[STYLE]


def weighted():
    return bool(WEIGHT['dx'] or WEIGHT['dy'])


use_style('Bold')


def finish(path, ends):
    if FLARE == 1:
        return _finish(path, ends)
    return _finish(path, [(a, b, depth, fa * FLARE, fb * FLARE) for a, b, depth, fa, fb in ends])


def flare(path, cuts, **options):
    if FLARE == 1:
        return _flare(path, cuts, **options)
    return _flare(path, [(a, b, fa * FLARE, fb * FLARE) for a, b, fa, fb in cuts], **options)


def shape(d):
    p = pathops.Path()
    parse_path(d, p.getPen())
    return p


def polygon(*points):
    return shape("M" + " L".join(f"{x} {y}" for x, y in points) + " Z")


def rect(x, y, w, h):
    return polygon((x, y), (x+w, y), (x+w, y+h), (x, y+h))


def oval(x, y, w, h):
    a, b, cx, cy = w/2, h/2, x+w/2, y+h/2
    k = 0.55228475
    return shape(f"M{cx} {y} C{cx-a*k} {y} {x} {cy-b*k} {x} {cy} "
                 f"C{x} {cy+b*k} {cx-a*k} {y+h} {cx} {y+h} "
                 f"C{cx+a*k} {y+h} {x+w} {cy+b*k} {x+w} {cy} "
                 f"C{x+w} {cy-b*k} {cx+a*k} {y} {cx} {y} Z")


def union(*parts):
    p = pathops.Path()
    for part in parts:
        p = pathops.op(p, part, pathops.PathOp.UNION)
    return p


def minus(a, b):
    return pathops.op(a, b, pathops.PathOp.DIFFERENCE)


def moved(p, dx=0, dy=0, sx=1, sy=1):
    return p.transform(sx, 0, 0, sy, dx, dy)


# @ref LLP 0159#lilt-v4-terminal-and-colour-review — fuller waists with restrained ends
def terminal(x, y=0, w=126, top=False, depth=128, reverse=False, swell=None):
    """From left to right waist at a foot, right to left at a head.

    A 126-unit nominal stem has a 120-unit waist and about 155-unit ends.
    The shallow convex face reaches the baseline/cap line at its centre.
    Curvature lives near the terminal, leaving the middle of an upright calm.
    """
    if swell is None:
        swell = 17.5 * FLARE if FLARE != 1 else 17.5
    def point(a, b):
        return f'{x+w-a if top != reverse else x+a} {y+(-1 if top else 1)*b*depth/128}'
    edge=3-swell
    return (f'C{point(3,76)} {point(-5,32)} {point(edge+1,10)} '
            f'C{point(edge-1,6)} {point(edge,4)} {point(edge+4,3)} '
            f'C{point(30,-1)} {point(w-30,-1)} {point(w-edge-4,3)} '
            f'C{point(w-edge,4)} {point(w-edge+1,6)} {point(w-edge-1,10)} '
            f'C{point(w+5,32)} {point(w-3,76)} {point(w-3,128)} ')


def stem(x, y=0, h=716, w=126):
    depth=min(128,h/2)
    return shape(f'M{x+3} {y+depth} '+terminal(x,y,w,depth=depth)+
                 f'L{x+w-3} {y+h-depth} '+terminal(x,y+h,w,top=True,depth=depth)+
                 f'L{x+3} {y+depth} Z')


def arch(left, right):
    """A written entry, round shoulder and flared foot; shared by n/h/m."""
    crest=left+.74*(right-left)
    return shape(f'M{left+90} 458 C{left+128} 525 {crest-65} 562 {crest} 562 '
                 f'C{right+48} 562 {right+131} 475 {right+131} 320 '
                 f'C{right+131} 242 {right+123} 198 {right+123} 128 '
                 + terminal(right,reverse=True) +
                 f'L{right+3} 312 '
                 f'C{right+3} 427 {right-34} 482 {crest-12} 482 '
                 f'C{crest-85} 482 {left+142} 443 {left+90} 399 Z')


def open_bowl():
    # @ref LLP 0159#lilt-v2-drawing-review — the attachment side belongs to the stem alone
    return shape('M142 458 C194 529 249 562 340 562 '
                 'C503 562 600 449 600 274 C600 99 503 -12 340 -12 '
                 'C254 -12 192 25 142 98 L142 179 '
                 'C186 111 248 68 324 68 C420 68 472 148 472 274 '
                 'C472 401 420 482 324 482 C248 482 186 439 142 371 Z')


def ring(x, y, w, h, vertical=126, horizontal=86):
    return minus(oval(x, y, w, h), oval(x+vertical, y+horizontal, w-2*vertical, h-2*horizontal))


def name(ch):
    return agl.UV2AGL.get(ord(ch), f"uni{ord(ch):04X}")


# @ref LLP 0159#lilt-v9-colon-fences-j-and-mathematics — one fence height for ( [ {
# v8 drew the parentheses 1,050 units tall (−207…843) and the brackets and
# braces 1,004–1,006 (−183…821), 81–103 units above the ascender. All three now
# span the same −190…770: 30 units above the 740 ascender, 15 above the 205
# descender. Each keeps its own construction, advance and stroke weights.
FENCE_TOP, FENCE_BOTTOM = 770, -190


def paren(top, bottom):
    """A crescent with v8's 119-unit waist and 81 × 44 end cuts at any height."""
    c, k = (top+bottom)/2, (top-bottom)/1050
    return shape(f'M320 {top-44} C201 {top-44-145*k} 150 {c+191*k} 150 {c} '
                 f'C150 {c-191*k} 201 {bottom+44+145*k} 320 {bottom+44} '
                 f'L239 {bottom} C88 {bottom+160*k} 31 {c-202*k} 31 {c} '
                 f'C31 {c+202*k} 88 {top-160*k} 239 {top} Z')


def bracket(top, bottom):
    """A 105-unit stem with 80-unit arms reaching 241 units."""
    return polygon((79,bottom),(79,top),(320,top),(320,top-80),(184,top-80),
                   (184,bottom+80),(320,bottom+80),(320,bottom))


def brace(top, bottom):
    """v8's brace curves and point; only the straight runs change length."""
    c = (top+bottom)/2
    return shape(f'M365 {top} L365 {top-82} L322 {top-82} C272 {top-82} 248 {top-108} 248 {top-164} '
                 f'L248 {c+158} C248 {c+73} 216 {c+23} 155 {c} C216 {c-23} 248 {c-73} 248 {c-158} '
                 f'L248 {bottom+164} C248 {bottom+108} 272 {bottom+82} 322 {bottom+82} L365 {bottom+82} '
                 f'L365 {bottom} L305 {bottom} C198 {bottom} 140 {bottom+57} 140 {bottom+165} '
                 f'L140 {c-158} C140 {c-79} 111 {c-43} 43 {c-41} L43 {c+41} C111 {c+43} 140 {c+79} 140 {c+158} '
                 f'L140 {top-165} C140 {top-57} 198 {top} 305 {top} Z')


def clock_colon():
    """v8's colon, centred on the figures (358); calt sets it between digits."""
    return union(oval(78,130,134,130), oval(78,456,134,130))


def centre(path):
    return (path.bounds[1]+path.bounds[3])/2


def heavier(path):
    """The v10 weight: grow by the WEIGHT ellipse, then restore the zones."""
    if not weighted():
        return path
    grown=weight.offset(path,WEIGHT['dx'],WEIGHT['dy'])
    return weight.zone_map(grown,WEIGHT['dy'],X_HEIGHT)


# Open diagonal sides keep v9's sidebearings: their flared tips already sat
# 4–8 units apart in vv, xx and yy, and the heavier tips would touch.
DIAGONAL_SIDES = {'v':(1,1),'w':(1,1),'x':(1,1),'y':(1,1),'V':(1,1),'W':(1,1),'X':(1,1),'Y':(1,1),
                  'A':(1,1),'K':(0,1),'k':(0,1),'ĸ':(0,1),'Æ':(1,0)}


def heavier_glyph(width, path, ch=None):
    """Grow a spaced drawing; each sidebearing keeps its v9 value less WEIGHT['room']."""
    left, right = (WEIGHT['room']*(1-open_) for open_ in DIAGONAL_SIDES.get(ch,(0,0)))
    return width+2*WEIGHT['dx']-left-right, moved(heavier(path),dx=WEIGHT['dx']-left)


def heavier_mark(path, below=False):
    """Marks keep the edge that faces their base, so accent gaps stay v9's."""
    if not weighted():
        return path
    grown=weight.offset(path,WEIGHT['dx'],WEIGHT['dy'])
    return moved(grown,dy=-WEIGHT['dy'] if below else WEIGHT['dy'])


def draw_alphabet():
    drawings = {}
    def put(ch, width, *parts):
        drawings[ch] = (width, union(*parts))
    def copy(ch, source, width=None, **transform):
        aw, p = drawings[source]
        put(ch, width or aw, moved(p, **transform))

    # Lowercase: round bowls, lighter cross strokes, unhurried curved exits.
    # @ref LLP 0159#lilt-v5-curved-ends-punctuation-and-capital-rhythm — o matches c/e and the open bowls
    put('o', 606, ring(32, -12, 542, 574, 131, 78))
    put('c', 567, shape('M515 488 C460 539 396 562 310 562 C137 562 32 453 32 274 C32 97 132 -12 307 -12 C409 -12 486 18 537 72 L460 158 C420 105 372 70 312 70 C212 70 159 151 159 275 C159 400 214 482 314 482 C372 482 412 460 452 424 Z'))
    # @ref LLP 0159#lilt-v7-stem-spacing-e-f-and-coverage — e's crest and sides carry o's weight
    # @ref LLP 0159#lilt-v10-a-heavier-bold — a wider e and a lower bar keep the 17px eye
    # The heavier weight took 22 units from the eye's width and 12 from its
    # height, and its 17px minimum fell from 10 to 7 px² (floor 8). The right
    # of the bowl moves out 16 and the bar, still 58 before the weight pass,
    # sits 14 lower; the crest keeps its full growth, and the eye is back at
    # v9's 10 px² in all sixteen phases. The Semibold keeps v9's e.
    width, body, eye = per_style(
        Semibold=(597, 'M563 252 L159 252 C167 130 221 70 321 70 C386 70 437 96 479 143 L544 82 C490 21 412 -12 308 -12 C133 -12 32 99 32 274 C32 448 138 562 304 562 C470 562 566 450 566 285 C566 274 565 263 563 252 Z',
                  'M155 310 L445 310 C441 434 388 492 302 492 C218 492 168 434 155 310 Z'),
        Bold=(613, 'M579 238 L159 238 C168 126 222 70 321 70 C396 70 450 96 494 143 L559 82 C504 21 422 -12 316 -12 C137 -12 32 99 32 274 C32 448 140 562 312 562 C484 562 582 450 582 285 C582 269 581 253 579 238 Z',
              'M155 296 L461 296 C457 432 402 492 310 492 C222 492 168 432 155 296 Z'))
    put('e', width, shape(body))
    drawings['e'] = (width, minus(drawings['e'][1], shape(eye)))
    put('n', 632, stem(52,0,548),arch(52,445))
    put('h', 632, stem(52,0,740),arch(52,445))
    put('m', 934, stem(52,0,548),arch(52,408),arch(408,751))
    # @ref LLP 0159#lilt-v3-coherence-review — u carries weight into its lower right
    put('u', 632, stem(454,0,548),shape('M175 420 '+terminal(52,548,top=True)+
        'L55 224 C55 66 133 -12 272 -12 C366 -12 428 34 478 122 L478 284 L457 284 '
        'C457 158 405 70 306 70 C218 70 175 116 175 224 L175 420 Z'))
    put('b', 637, stem(52,0,740,124),open_bowl())
    put('d', 637, stem(461,0,740,124),moved(open_bowl(),dx=637,sx=-1))
    put('p', 637, stem(52,-205,753,124),open_bowl())
    put('q', 637, stem(461,-205,753,124),moved(open_bowl(),dx=637,sx=-1))
    put('a', 650, shape('M74 494 C129 540 201 562 295 562 C459 562 554 479 554 327 C554 278 546 217 546 158 C546 101 564 73 605 91 L614 12 C589 -3 565 -12 540 -12 C480 -12 445 18 424 74 C383 15 318 -12 235 -12 C110 -12 32 54 32 159 C32 277 134 341 305 341 L424 341 L424 356 C424 443 379 487 292 487 C227 487 175 467 129 429 Z'))
    drawings['a'] = (650, minus(drawings['a'][1], shape('M424 269 L314 269 C211 269 157 236 157 177 C157 117 194 77 257 77 C350 77 424 140 424 224 Z')))
    # @ref LLP 0159#lilt-v10-a-heavier-bold — g's tail ends earlier for the heavier weight
    # The heavier tail end came within a pixel of the bowl and closed a second
    # counter at 17px in some phases; it now stops 31 units sooner along its
    # curve, with the same width across the cut. The Semibold keeps v9's tail.
    tail = per_style(Semibold='C232 -128 175 -99 121 -54 L66 -132 C133 -188 216 -217 316 -217 ',
                     Bold='C244 -128 193 -107 146 -73 L93 -152 C155 -195 229 -217 316 -217 ')
    put('g', 637, moved(open_bowl(),dx=637,sx=-1),shape('M580 420 '+terminal(457,548,top=True,swell=15*FLARE)+
        'L460 274 C460 178 457 98 457 31 C457 -78 410 -128 311 -128 '+tail+
        'C481 -217 583 -131 583 36 '
        'C583 150 580 220 580 274 L580 420 Z'))
    put('r', 419, stem(52,0,548),shape('M144 458 C192 534 271 562 348 562 C374 562 396 558 411 550 L389 423 C366 439 343 455 319 455 C245 455 189 426 144 389 Z'))
    put('s', 529, shape('M457 511 C406 546 345 562 274 562 C137 562 52 497 52 397 C52 292 134 261 250 230 C333 208 377 191 377 147 C377 99 337 70 270 70 C205 70 143 94 97 133 L35 61 C95 12 176 -12 270 -12 C412 -12 498 54 498 161 C498 264 416 301 303 330 C216 353 172 368 172 411 C172 455 210 482 270 482 C323 482 367 465 407 436 Z'))
    # @ref LLP 0159#lilt-v7-stem-spacing-e-f-and-coverage — i, l and j on n's stem sidebearings
    put('i', 232, stem(52, 0, 548, 126), oval(44, 638, 142, 130))
    put('l', 275, shape('M175 612 '+terminal(52,740,top=True)+
        'L55 178 C55 41 94 -9 174 -9 C197 -9 219 -6 237 0 L237 85 '
        'C195 80 175 99 175 150 L175 612 Z'))
    put('j', 278, shape('M221 420 '+terminal(98,548,top=True)+
        'L101 54 C101 -59 88 -120 44 -120 C25 -120 10 -117 -6 -111 L-24 -200 '
        'C0 -210 27 -215 58 -215 C168 -215 229 -160 229 -39 '
        'C229 56 221 144 221 222 L221 420 Z'), oval(90, 638, 142, 130))
    put('f', 390, shape('M89 128 '+terminal(86)+
        'L209 376 C209 423 209 449 212 462 L355 462 L355 548 L212 548 L212 586 '
        'C212 630 235 659 284 659 C308 659 330 653 350 644 L376 732 '
        'C345 745 309 753 268 753 C152 753 86 691 86 581 L86 548 L12 548 L12 462 '
        'L86 462 C89 437 89 411 89 376 L89 128 Z'))
    put('t', 405, shape('M81 685 C122 699 170 711 222 720 C225 720 228 718 227 714 '
        'C214 675 213 625 213 588 L213 548 L365 548 L365 462 L213 462 L213 192 '
        'C213 120 234 85 286 85 C316 85 342 94 366 107 L392 26 '
        'C355 1 309 -12 258 -12 C146 -12 94 49 94 177 L94 462 L13 462 L13 548 L94 548 '
        'L94 579 C94 622 92 656 79 679 C78 682 78 684 81 685 Z'))
    put('k', 592, stem(52, 0, 740), polygon((148,260),(427,548),(572,548),(344,299),(588,0),(434,0),(256,222),(148,143)))
    put('v', 574, polygon((9,548),(146,548),(295,126),(451,548),(565,548),(348,0),(228,0)))
    put('w', 844, polygon((12,548),(145,548),(256,135),(369,515),(474,515),(593,135),(706,548),(832,548),(656,0),(533,0),(418,360),(309,0),(188,0)))
    put('x', 570, polygon((17,548),(161,548),(293,353),(430,548),(555,548),(356,282),(564,0),(419,0),(277,210),(130,0),(5,0),(214,281)))
    put('y', 580, shape('M8 548 L145 548 L297 139 L456 548 L574 548 L353 -31 C302 -162 243 -217 145 -217 C105 -217 66 -210 36 -195 L65 -105 C86 -114 110 -119 131 -119 C179 -119 210 -88 238 -18 L245 0 Z'))
    put('z', 546, polygon((40,548),(508,548),(508,470),(190,86),(513,86),(513,0),(28,0),(28,78),(346,462),(40,462)))

    # Capitals share the modulation and round overshoot.
    put('H', 748, stem(54), stem(568), rect(150,319,449,92))
    put('O', 772, ring(34,-13,704,742,138,86))
    put('C', 722, shape('M694 602 C621 687 523 729 395 729 C176 729 34 582 34 358 C34 134 173 -13 391 -13 C524 -13 628 37 702 126 L614 199 C555 126 488 83 396 83 C254 83 170 188 170 358 C170 528 256 634 399 634 C488 634 552 598 610 528 Z'))
    put('G', 748, shape('M694 602 C621 687 523 729 395 729 C176 729 34 582 34 358 C34 134 173 -13 391 -13 C524 -13 628 37 708 102 L708 377 L414 377 L414 286 L578 286 L578 151 C526 106 465 83 396 83 C254 83 170 188 170 358 C170 528 256 634 399 634 C488 634 552 598 610 528 Z'))
    # Bowled capitals carry the same waist into their counters; the flare blends
    # into a bowl at attached ends instead of adding a second stroke over it.
    back='C49 36 57 78 57 136 L57 580 C57 639 49 679 41.5 708 C42 712 43 714 44.5 714 C82 717 120 716 182 716 '
    put('D', 756, minus(shape('M41.5 10 '+back+
        'L337 716 C575 716 720 585 720 358 C720 131 575 0 337 0 L182 0 C120 0 82 0 44.5 4 C43 4 42 7 41.5 10 Z'),
        shape('M182 96 L326 96 C490 96 585 188 585 358 C585 528 490 620 326 620 L182 620 C182 548 179 454 179 358 C179 262 182 168 182 96 Z')))
    put('B', 674, minus(shape('M41.5 10 '+back+
        'L344 716 C512 716 608 649 608 530 C608 453 566 398 497 374 C593 350 640 289 640 202 C640 74 539 0 353 0 L182 0 C120 0 82 0 44.5 4 C43 4 42 7 41.5 10 Z'),
        union(shape('M182 413 L329 413 C426 413 477 450 477 517 C477 588 427 625 329 625 L182 625 C182 579 179 546 179 517 C179 488 182 451 182 413 Z'),
              shape('M182 91 L342 91 C451 91 506 131 506 208 C506 285 450 327 342 327 L182 327 C182 280 179 242 179 208 C179 174 182 134 182 91 Z'))))
    upper_counter=shape('M184 331 L328 331 C435 331 490 381 490 479 C490 576 435 624 328 624 L184 624 C184 570 179 529 179 479 C179 429 184 386 184 331 Z')
    put('P', 656, minus(shape('M57 128 '+terminal(54)+
        'C177 178 177 213 184 239 L340 239 C521 239 622 325 622 478 C622 630 525 716 344 716 L182 716 '
        'C120 716 82 717 44.5 714 C43 714 42 712 41.5 708 C49 679 57 639 57 580 L57 128 Z'),upper_counter))
    put('R', 700, minus(shape('M57 128 '+terminal(54)+
        'C177 178 177 213 184 239 L348 239 C394 176 440 87 483 42 C530 -8 597 -17 682 4 L666 90 '
        'C620 82 591 90 566 119 C539 148 511 192 484 259 C477 273 480 278 493 284 '
        'C564 313 622 380 622 478 C622 630 525 716 344 716 L182 716 '
        'C120 716 82 717 44.5 714 C43 714 42 712 41.5 708 C49 679 57 639 57 580 L57 128 Z'),upper_counter))
    # v10: the Bold's crossbar sits 16 lower so A's counter keeps 6 px² at
    # 17px (v9 7); the Semibold's stays at v9's 185.
    put('A', 715, polygon((7,0),(292,716),(421,716),(708,0),(563,0),(354,553),(135,0)),
        rect(160,per_style(Semibold=185,Bold=169),389,86))
    put('E', 610, stem(54), rect(160,622,407,94), rect(160,317,354,90), rect(160,0,423,94))
    put('F', 584, stem(54), rect(160,622,397,94), rect(160,317,342,90))
    put('I', 361, stem(117), rect(35,0,290,88), rect(35,628,290,88))
    put('J', 555, shape('M486 588 '+terminal(359,716,w=130,top=True)+
        'L362 270 C362 142 332 84 255 84 C195 84 159 119 136 190 L29 145 '
        'C65 43 145 -13 265 -13 C409 -13 489 64 489 219 C489 373 486 478 486 588 Z'))
    put('K', 721, stem(54), polygon((150,299),(520,716),(674,716),(391,378),(708,0),(546,0),(304,289),(150,151)))
    put('L', 585, stem(54), rect(160,0,402,97))
    put('M', 894, shape('M57 128 '+terminal(54)+
        'L177 512 L390 57 L499 57 L717 512 L717 128 '+terminal(714)+
        'L837 580 C837 639 845 679 852.5 708 C854.5 712 853.5 714 849.5 714 C806 717 749 716 691 716 L450 189 L207 716 '
        'C144 716 82 717 44.5 714 C43 714 42 712 41.5 708 C49 679 57 639 57 580 L57 128 Z'))
    put('N', 762, shape('M57 128 '+terminal(54)+
        'L177 539 L568 3 C612 -1 672 -1 718.5 3 C722.5 4 723.5 6 721.5 10 '
        'C713 32 705 76 705 128 L705 588 '+terminal(582,716,top=True)+
        'L585 197 L196 716 L182 716 C120 716 82 717 44.5 714 C43 714 42 712 41.5 708 C49 679 57 639 57 580 L57 128 Z'))
    # The tail grows out of the bowl's lower stroke and sweeps right like R's leg;
    # it no longer pokes into the counter. Its free end is finished with the others.
    put('Q', 772, drawings['O'][1], shape('M390 42 C470 -20 590 -76 738 -64 L730 -150 C580 -162 455 -120 336 0 Z'))
    # A continuous S, including its spine; no joined oval ledges.
    put('S', 651, shape('M596 632 C520 696 437 729 332 729 C160 729 57 648 57 522 C57 390 168 347 298 309 C410 276 481 249 481 179 C481 115 425 81 335 81 C239 81 156 121 88 191 L17 112 C97 29 208 -13 335 -13 C512 -13 616 67 616 198 C616 331 505 379 365 420 C255 452 191 478 191 538 C191 600 246 635 333 635 C411 635 481 604 535 554 Z'))
    copy('S','S',dx=9)
    put('T', 651, rect(15,619,621,97), stem(262,0,654,127))
    put('U', 746, shape('M177 588 '+terminal(54,716,top=True)+
        'L57 269 C57 79 168 -13 373 -13 C578 -13 688 79 688 269 L688 588 '+terminal(565,716,top=True)+
        'L568 270 C568 145 497 83 374 83 C250 83 177 145 177 270 L177 588 Z'))
    put('V', 706, polygon((7,716),(154,716),(363,157),(574,716),(699,716),(418,0),(288,0)))
    put('W', 1000, polygon((15,716),(157,716),(311,153),(452,666),(561,666),(711,153),(854,716),(985,716),(780,0),(645,0),(498,495),(360,0),(223,0)))
    put('X', 708, polygon((25,716),(176,716),(361,447),(550,716),(684,716),(426,367),(697,0),(544,0),(340,289),(140,0),(5,0),(274,370)))
    put('Y', 692, shape('M285 128 '+terminal(282,w=133)+
        'L412 286 L684 716 L551 716 L354 393 L159 716 L8 716 L285 286 L285 128 Z'))
    put('Z', 657, polygon((48,716),(618,716),(618,629),(207,94),(624,94),(624,0),(30,0),(30,87),(441,622),(48,622)))

    # Lining figures: identical advances, no numeral kerning, open-top four.
    put('0', 651, ring(38,-13,575,742,135,85))
    put('1', 651, shape('M89 560 L301 716 C340 718 389 718 429 713 C432 712 434 710 432 706 '
        'C421 676 418 631 418 588 L418 220 C418 160 420 115 433 96 '
        'C482 92 530 92 579 92 L579 0 L109 0 L109 92 L279 92 '
        'C291 132 294 173 294 220 L294 584 L146 483 Z'))
    put('2', 651, shape('M40 552 C81 670 179 729 317 729 C485 729 586 643 586 506 C586 386 503 309 390 225 L210 95 L605 95 L605 0 L42 0 L42 87 L304 296 C394 368 452 422 452 501 C452 586 402 634 316 634 C235 634 182 594 150 515 Z'))
    put('3', 651, shape('M67 650 C139 702 222 729 326 729 C491 729 587 657 587 540 C587 457 538 395 455 370 C552 348 607 288 607 200 C607 68 497 -13 320 -13 C205 -13 108 21 37 87 L99 167 C156 111 229 81 314 81 C415 81 473 125 473 200 C473 279 411 320 294 320 L236 320 L236 409 L294 409 C399 409 455 447 455 516 C455 592 404 635 317 635 C243 635 180 611 126 570 Z'))
    put('4', 651, stem(426,0,716,122), rect(25,158,597,93),
        polygon((25,251),(239,716),(345,716),(139,251)))
    put('5', 651, shape('M103 716 L564 716 L564 621 L210 621 L195 432 C237 453 286 465 339 465 C503 465 603 377 603 230 C603 78 494 -13 320 -13 C205 -13 112 21 44 88 L109 166 C166 111 233 81 313 81 C412 81 470 135 470 227 C470 320 415 374 320 374 C261 374 211 357 171 325 L68 350 Z'))
    put('6', 651, ring(45,-13,563,461,126,87), shape('M45 218 L45 345 C45 595 154 729 352 729 C440 729 515 705 577 659 L519 578 C472 615 420 634 356 634 C228 634 171 531 171 349 L171 206 Z'))
    copy('9','6', dx=651, dy=716, sx=-1, sy=-1)
    put('7', 651, polygon((35,716),(613,716),(613,632),(299,0),(157,0),(474,619),(35,619)))
    put('8', 651, minus(union(oval(67,335,517,394),oval(33,-13,585,420)), union(oval(190,416,271,230),oval(163,72,325,253))))

    # @ref LLP 0159#lilt-v4-terminal-and-colour-review — free cuts, fitted individually
    # Each entry is (cut A, cut B, transition depth, A spread, B spread).
    # Top/baseline arms swell inward; diagonals follow their own entry tangents.
    ends={
        'E':[((567,716),(567,622),100,0,18),((514,407),(514,317),88,9,9),((583,94),(583,0),104,18,0)],
        'F':[((557,716),(557,622),100,0,18),((502,407),(502,317),88,9,9)],
        'L':[((562,97),(562,0),100,18,0)],
        'T':[((15,716),(15,619),105,0,18),((636,716),(636,619),105,0,18)],
        'I':[((35,88),(35,0),75,14,0),((325,88),(325,0),75,14,0),
             ((35,716),(35,628),75,0,14),((325,716),(325,628),75,0,14)],
        'Z':[((48,716),(48,622),96,0,18),((624,94),(624,0),96,18,0)],
        'z':[((40,548),(40,462),86,0,16),((513,86),(513,0),86,16,0)],
        # @ref LLP 0159#lilt-v6-crossbar-rhythm-and-symbol-joins — quieter facing crossbars
        # Retain the bar reach, crown and soft corners; halve the end swelling
        # after checking the positive pair spacing in running words.
        'f':[((12,548),(12,462),60,4,4),((355,548),(355,462),78,4,4)],
        't':[((13,548),(13,462),60,4,4),((365,548),(365,462),78,4,4)],
        'G':[((414,377),(414,286),80,7,7)],
        '1':[((109,92),(109,0),88,16,0),((579,92),(579,0),88,16,0)],
        '2':[((605,95),(605,0),92,16,0)],
        '5':[((564,716),(564,621),92,0,16)],
        '7':[((35,716),(35,619),96,0,18),((299,0),(157,0),116,10,10)],
        '4':[((622,251),(622,158),65,8,8),((239,716),(345,716),94,9,9)],
        'v':[((9,548),(146,548),110,6,13),((451,548),(565,548),104,13,6)],
        'w':[((12,548),(145,548),106,8,12),((706,548),(832,548),106,12,8)],
        'x':[((17,548),(161,548),96,8,11),((430,548),(555,548),96,11,8),
             ((564,0),(419,0),96,3,11),((130,0),(5,0),96,11,2)],
        'y':[((8,548),(145,548),108,5,13),((456,548),(574,548),108,13,3)],
        'A':[((7,0),(135,0),120,4,12),((563,0),(708,0),120,12,4)],
        'V':[((7,716),(154,716),120,4,12),((574,716),(699,716),120,12,4)],
        'W':[((15,716),(157,716),116,9,12),((854,716),(985,716),116,12,9)],
        'X':[((25,716),(176,716),108,10,12),((550,716),(684,716),108,12,10),
             ((697,0),(544,0),108,8,12),((140,0),(5,0),108,12,2)],
        'Y':[((8,716),(159,716),116,5,12),((551,716),(684,716),116,12,5)],
        'K':[((520,716),(674,716),112,12,9),((708,0),(546,0),112,9,12)],
        'k':[((427,548),(572,548),100,11,8),((588,0),(434,0),100,1,11)],
    }
    # @ref LLP 0159#lilt-v5-curved-ends-punctuation-and-capital-rhythm — curved exits share the soft end
    # Curved strokes now end the way the uprights do: a shallow crown, soft
    # corners and a restrained flare (~15% over the stroke, against the stems'
    # ~29%). The counter side spreads less than the outer side so apertures
    # keep their v4 openings. Cuts are named inner point first.
    def soft(inner, outer, fi=5, fo=9):
        return (inner, outer, fi, fo)
    curved={
        'c':[soft((452,424),(515,488)),soft((460,158),(537,72))],
        'e':[per_style(Semibold=soft((479,143),(544,82)),Bold=soft((494,143),(559,82)))],
        's':[soft((407,436),(457,511)),soft((97,133),(35,61))],
        'a':[soft((129,429),(74,494)),soft((605,91),(614,12),3,5)],
        'r':[soft((389,423),(411,550),4,8)],
        'f':[soft((350,644),(376,732))],
        't':[soft((366,107),(392,26))],
        'l':[soft((237,85),(237,0),4,7)],
        'j':[soft((-6,-111),(-24,-200))],
        'g':[per_style(Semibold=soft((121,-54),(66,-132)),Bold=soft((146,-73),(93,-152)))],
        'y':[soft((65,-105),(36,-195))],
        'C':[soft((610,528),(694,602)),soft((614,199),(702,126))],
        'G':[soft((610,528),(694,602))],
        'J':[soft((136,190),(29,145))],
        'S':[soft((544,554),(605,632)),soft((97,191),(26,112))],
        'R':[soft((666,90),(682,4),4,7)],
        'Q':[soft((738,-64),(730,-150),7,7)],
        '1':[soft((146,483),(89,560),7,7)],
        '2':[soft((150,515),(40,552))],
        '3':[soft((126,570),(67,650)),soft((99,167),(37,87))],
        '5':[soft((109,166),(44,88))],
        '6':[soft((519,578),(577,659))],
        '9':[soft((132,138),(74,57))],
    }
    for char,cuts in ends.items():
        width,path=drawings[char]
        drawings[char]=(width,union(finish(path,cuts)))
    for char,cuts in curved.items():
        width,path=drawings[char]
        drawings[char]=(width,union(flare(path,cuts)))
    # @ref LLP 0159#lilt-v9-colon-fences-j-and-mathematics — j's stem on i's sidebearing
    # v7 gave j n's right side but left its stem 101 units from the origin
    # where i and n measure 55, so "Enjoy", "Fiji" and "Project" opened a gap
    # before every j. The finished drawing moves 46 units left with its
    # advance; the hook tucks under the previous letter, and the few
    # descenders and fences it would meet are kerned in make_ufo.
    width,path=drawings['j']
    drawings['j']=(width-46,moved(path,dx=-46))

    # Original punctuation, mathematics, currency and utility marks.
    put('.', 276, oval(67,-7,142,139))
    # @ref LLP 0159#lilt-v5-curved-ends-punctuation-and-capital-rhythm — comma and quotes share the round dot
    comma=union(oval(67,-7,142,139),shape('M209 62 C209 -30 175 -105 96 -150 L64 -112 C112 -76 133 -40 136 0 Z'))
    put(',', 276, flare(comma,[((96,-150),(64,-112),4,2)],radius=6,crown=2))
    # @ref LLP 0159#lilt-v9-colon-fences-j-and-mathematics — a text colon beside the clock's
    # v8's only colon was centred on the figures, so "Error:" floated 137 units
    # above the period and semicolon beside it. The text colon takes the
    # period's dot on the baseline and the semicolon's upper dot, on the
    # semicolon's 290 advance; clock_colon() keeps v8's outline for times.
    put(':', 290, oval(74,-7,142,139), oval(78,406,134,130))
    put(';', 290, moved(drawings[','][1],7,0), oval(78,406,134,130))
    put('!', 298, oval(78,-7,142,139), polygon((74,716),(224,716),(204,228),(95,228)))
    put('?', 558, flare(shape('M28 569 C73 674 161 729 287 729 C438 729 533 650 533 526 C533 430 477 377 401 328 C338 288 316 264 316 214 L316 199 L203 199 L203 225 C203 311 237 348 310 397 C369 437 404 468 404 522 C404 590 359 632 285 632 C214 632 165 598 135 530 Z'),[((135,530),(28,569),5,9)]), oval(190,-7,140,139))
    put('-', 409, rect(43,263,323,91))
    put('–', 650, rect(39,263,572,83))
    put('—', 1000, rect(39,263,922,83))
    put('_', 550, rect(0,-127,550,84))
    # @ref LLP 0159#lilt-v9-colon-fences-j-and-mathematics — one mathematical axis at 314
    # v8's operators sat on four centres: + = 314, < > 322, ÷ 343.5 and × 347.
    # SF, Inter and Helvetica Neue put every operator on one axis at or below
    # the hyphen (0.36–0.43 of the figure height); Lilt's hyphen centre is 308
    # and + = already sit at 314 (0.44), so the other operators come down to
    # them. The new minus is the plus bar. ± fits the plus's 58…570 box.
    put('+', 652, rect(70,269,512,90), rect(280,58,93,512))
    put('−', 652, rect(70,269,512,90))
    put('±', 652, rect(70,354,512,90), rect(280,228,93,342), rect(70,58,512,87))
    put('=', 652, rect(70,170,512,86), rect(70,372,512,86))
    put('×', 652, moved(polygon((113,73),(51,139),(258,348),(51,555),(117,621),(326,414),(534,621),(600,555),(392,348),(600,139),(534,73),(326,281)),dy=-33))
    put('÷', 652, rect(70,270,512,87), oval(264,470,125,120), oval(264,37,125,120))
    put('/', 434, polygon((1,-108),(106,-108),(433,763),(328,763)))
    copy('\\','/',dx=434,sx=-1)
    # v10: the pointed ends grow 4 units past their cuts in the weight pass,
    # so the Bold's crescent is drawn 4 inside each edge and finishes at
    # −190…770; the Semibold draws it at the fence height itself.
    inset = per_style(Semibold=0, Bold=4)
    put('(', 357, paren(FENCE_TOP-inset,FENCE_BOTTOM+inset))
    copy(')','(',dx=357,sx=-1)
    put('[', 357, bracket(FENCE_TOP,FENCE_BOTTOM))
    copy(']','[',dx=357,sx=-1)
    put('{', 409, brace(FENCE_TOP,FENCE_BOTTOM))
    copy('}','{',dx=409,sx=-1)
    put('<', 652, moved(polygon((580,619),(580,510),(193,322),(580,133),(580,24),(71,278),(71,366)),dy=-8))
    copy('>','<',dx=652,sx=-1)
    put('|', 300, rect(101,-190,98,995))
    put('¦', 300, rect(101,-190,98,415),rect(101,391,98,414))
    put('~', 652, shape('M53 250 C89 364 145 415 221 415 C312 415 359 328 430 328 C474 328 504 358 531 413 L594 365 C560 260 509 212 435 212 C343 212 296 299 225 299 C178 299 145 266 118 206 Z'))
    put('^', 590, polygon((55,420),(244,716),(346,716),(535,420),(423,420),(293,621),(167,420)))
    # @ref LLP 0159#lilt-v8-punctuation-percent-and-guillemets — the asterisk's spokes end like the family's strokes
    # Six square-cut spokes were the last sharp free ends among the marks set
    # beside letters. Each gets the soft crown and a 2-unit spread, so the
    # ends flare about as much as an upright's; size, height and advance stay.
    star=polygon((216,716),(289,716),(282,579),(403,652),(440,588),(312,526),(440,463),(403,399),(282,473),(289,335),(216,335),(222,473),(103,399),(66,463),(192,526),(66,588),(103,652),(222,579))
    put('*', 500, finish(star, [(a, b, 40, 2, 2) for a, b in [((216,716),(289,716)),((403,652),(440,588)),((440,463),(403,399)),
                                                            ((289,335),(216,335)),((103,399),(66,463)),((66,588),(103,652))]]))
    put('#', 651, polygon((176,0),(80,0),(227,716),(323,716)),polygon((421,0),(325,0),(472,716),(568,716)),rect(35,182,557,84),rect(66,447,557,84))
    # @ref LLP 0159#lilt-v8-punctuation-percent-and-guillemets — % carries the figures' colour
    # v7's rings (84-unit sides, 73 tops) and 73-unit diagonal read light beside
    # 120–135-unit figures in "Battery at 4%". The rings grow 16 x 14 units so
    # their counters stay open while the sides reach 104, the tops 80 and the
    # diagonal 96 across its stroke; advance, bounds and centring are unchanged.
    # Heavier or larger rings let the diagonal pinch off a third pocket at 17px.
    # @ref LLP 0159#lilt-v10-a-heavier-bold — the rings step apart for the heavier weight
    # Grown in place, v9's rings closed to within a pixel of the diagonal and
    # pinched off one or two extra pockets at 17px, and their counters fell to
    # 1 px². The lower ring moves 54 right, the diagonal 26, and the rings
    # start from 92 x 72 (finished 114 x 82–84; v9 104 x 80) and 4 units
    # taller, so % and ‰ keep exactly two and three counters in all sixteen
    # phases, each at least 6 px² (v9 5 and 6). The diagonal starts 108 wide,
    # 88 across its stroke, and finishes 107 across.
    # The Semibold keeps v9's rings, diagonal and advances.
    if weighted():
        put('%', 929, ring(30,355,352,374,92,72), ring(547,-13,352,374,92,72), polygon((158,0),(266,0),(773,716),(665,716)))
    else:
        put('%', 875, ring(30,359,352,370,104,80), ring(493,-13,352,370,104,80), polygon((127,0),(245,0),(752,716),(634,716)))
    # Per mille keeps a 26-unit gap between its lower rings and stays centred
    # (v10 Bold: 48 before the weight pass).
    put('‰', *per_style(Semibold=(1240, moved(drawings['%'][1],-6), ring(865,-13,352,370,104,80)),
                        Bold=(1317, moved(drawings['%'][1],-6), ring(941,-13,352,374,92,72))))
    put('$', 651, moved(drawings['S'][1],dx=1), rect(293,-105,67,925))
    put('¢', 567, drawings['c'][1], polygon((223,-104),(293,-104),(375,666),(305,666)))
    put('£', 651, flare(shape('M61 0 L61 90 C142 127 172 181 172 269 L172 298 L58 298 L58 380 L172 380 L172 491 C172 647 260 729 414 729 C501 729 568 704 617 655 L555 577 C519 615 475 635 423 635 C345 635 300 589 300 501 L300 380 L486 380 L486 298 L300 298 L300 270 C300 194 273 138 217 95 L610 95 L610 0 Z'),[((555,577),(617,655),5,9)]))
    put('€', 722, drawings['C'][1], rect(4,400,473,66), rect(4,251,445,66))
    put('¥', 692, drawings['Y'][1], rect(99,271,494,68),rect(99,142,494,68))
    put('¤', 651, ring(124,161,403,403,84,84), *[polygon((x,y),(x+58,y-58),(x+150,y+34),(x+92,y+92)) for x,y in [(68,167),(432,531)]], *[polygon((x,y),(x+58,y+58),(x+150,y-34),(x+92,y-92)) for x,y in [(68,556),(432,192)]])
    # @ref LLP 0159#lilt-v6-crossbar-rhythm-and-symbol-joins — a continuous @ return and open counter
    # Draw the bowl-to-return transition instead of intersecting an oval with
    # a hook. The outer spiral keeps its 88-unit sides and top; its free exit
    # and the inner head receive the family's restrained soft terminal.
    # v10: the head sits 20 lower along its slant. v9 left 2 units between
    # it and the ring; grown in place they joined and closed the channel
    # into a third contour. The finished slot is 3.5 units, as near as v9's.
    # The Semibold keeps v9's head at 610.
    head = per_style(Semibold=((705,610),(599,610)), Bold=((702,590),(596,590)))
    at = shape('M686 103 C622 81 551 74 478 74 '
        'C251 74 110 186 110 367 C110 558 250 669 471 669 '
        'C687 669 823 563 823 383 C823 277 783 211 713 211 '
        f'C671 211 651 243 663 326 L{head[0][0]} {head[0][1]} L{head[1][0]} {head[1][1]} L591 562 '
        'C561 598 515 616 445 616 C327 616 255 529 255 390 '
        'C255 250 324 165 435 165 C493 165 541 195 565 235 '
        'C574 248 583 250 587 234 C605 159 644 123 716 123 '
        'C840 123 911 219 911 382 '
        'C911 610 738 757 471 757 C195 757 22 608 22 367 '
        'C22 126 195 -14 473 -14 C559 -14 641 -4 717 22 Z')
    at = finish(at, [(head[0],head[1],42,3,3)])
    at = flare(at, [((686,103),(717,22),3,5)])
    put('@', 942, minus(at, shape('M439 236 C373 236 342 292 342 390 '
        'C342 489 380 545 444 545 C511 545 549 493 549 400 '
        'C549 303 507 236 439 236 Z')))
    loop, counter = per_style(
        Semibold=('C144 492 120 537 120 590 C120 676 191 729 297 729 C409 729 479 671 479 584 C479 501 425 450 342 407',
                  'M283 474 C342 509 370 539 370 580 C370 620 342 647 300 647 C257 647 229 621 229 582 C229 549 246 518 283 474 Z'),
        Bold=('C138 492 114 537 114 590 C114 676 185 729 297 729 C415 729 485 671 485 584 C485 501 431 450 342 407',
              'M283 468 C350 503 378 536 378 580 C378 626 350 653 300 653 C249 653 221 627 221 582 C221 546 238 512 283 468 Z'))
    put('&', 755, shape('M685 398 C666 291 633 212 587 148 L725 0 L568 0 L505 68 C432 14 355 -13 267 -13 C121 -13 29 70 29 198 C29 304 92 374 198 429 '+loop+' L511 228 C540 279 560 335 574 398 Z'))
    # The arm and the leg are free ends like any diagonal foot (v5).
    # @ref LLP 0159#lilt-v10-a-heavier-bold — the ampersand's upper loop opens with the weight
    # v10: the upper loop is 6 wider each side and its counter 8 wider each
    # side and 6 taller at both ends, so the 17px counter keeps v9's 4 px²
    # (grown in place it fell to 2) while the loop's sides still gain 20.
    # The Semibold keeps v9's loop.
    drawings['&'] = (755, finish(drawings['&'][1], [((574,398),(685,398),60,6,6),((725,0),(568,0),84,2,10)]))
    drawings['&'] = (755, minus(drawings['&'][1], union(shape('M264 359 C194 317 156 272 156 206 C156 126 204 80 283 80 C340 80 393 99 438 138 Z'),shape(counter))))
    put("'", 244, polygon((59,716),(186,716),(164,480),(77,480)))
    put('"', 434, drawings["'"][1], moved(drawings["'"][1],190))
    put('’', 262, moved(drawings[','][1],-11,595))
    copy('‘','’',dx=262,dy=1172,sx=-1,sy=-1)
    put('”', 478, drawings['’'][1],moved(drawings['’'][1],216))
    put('“', 478, drawings['‘'][1],moved(drawings['‘'][1],216))
    copy('‚',',')
    put('„', 484, drawings[','][1],moved(drawings[','][1],208))
    put('…', 816, drawings['.'][1],moved(drawings['.'][1],270),moved(drawings['.'][1],540))
    put('·', 276, oval(71,267,134,130))
    put('•', 410, oval(61,174,288,288))
    put('°', 410, ring(39,418,332,332,78,76))
    put('←', 825, rect(118,272,675,91),polygon((329,615),(32,316),(329,20),(395,84),(203,272),(395,550)))
    copy('→','←',dx=825,sx=-1)
    put('↑', 700, moved(drawings['←'][1].transform(0,-1,1,0,32,762)))
    copy('↓','↑',dy=716,sy=-1)
    put('↔', 925, drawings['←'][1],moved(drawings['→'][1],100))
    # @ref LLP 0159#lilt-v10-a-heavier-bold — small forms scale the finished letters
    # Grown after scaling, a small letter or figure would gain the full 22
    # units on strokes about 60% as wide: ©'s C closed its aperture at 17px
    # and ®'s bowl fell from 7 to 4 px².
    # ©, ®, ™, the superiors, ordinals and fraction figures are scaled from
    # the finished drawings instead, so they keep v9's proportions to the
    # letters and figures; their rings and the fraction bar are grown like
    # any stroke, and the weight pass only spaces them. The © and ® rings
    # finish at 72 x 61 (v9 60 x 59).
    # Without the weight pass (Semibold) heavier() changes nothing, so these
    # are v9's forms, and © and ® keep v9's rings and letter placement.
    weighed = set('©®™¹²³ªº¼½¾')
    if weighted():
        circle = heavier(ring(32,-13,804,742,50,49))
        put('©', 868, circle, moved(heavier(drawings['C'][1]),219,137,sx=.58,sy=.62))
        put('®', 868, circle, moved(heavier(drawings['R'][1]),221,140,sx=.61,sy=.62))
    else:
        put('©', 868, ring(32,-13,804,742,60,59),moved(drawings['C'][1],211,130,sx=.60,sy=.64))
        put('®', 868, ring(32,-13,804,742,60,59),moved(drawings['R'][1],225,140,sx=.60,sy=.62))
    put('™', 873, moved(heavier(drawings['T'][1]),0,387,sx=.53,sy=.46),moved(heavier(drawings['M'][1]),352,387,sx=.53,sy=.46))
    # @ref LLP 0159#lilt-v8-punctuation-percent-and-guillemets — guillemets end like the diagonals
    # Their free ends take the soft crown and small spread of v/w/x; the
    # chevrons' position, weight and advances are v7's.
    chevron=polygon((264,525),(327,471),(173,282),(327,91),(264,36),(49,282))
    chevron=finish(chevron,[((264,525),(327,471),60,6,6),((327,91),(264,36),60,6,6)])
    # v10: the Bold's pair sits 18 further apart (advance +18), so the heavier
    # chevrons keep v9's clear channel and pinch off no pocket at 17px.
    advance, apart = per_style(Semibold=(623, 244), Bold=(641, 262))
    put('«', advance, chevron, moved(chevron,apart))
    copy('»','«',dx=advance,sx=-1)
    put('‹', 379, chevron)
    copy('›','‹',dx=379,sx=-1)
    put('¬', 652, rect(70,339,512,87),rect(495,105,87,270))
    copy('¡','!',dx=298,dy=548,sx=-1,sy=-1)
    copy('¿','?',dx=558,dy=548,sx=-1,sy=-1)
    # Extensions that cannot be assembled by Unicode canonical decomposition.
    put('Ø',772,drawings['O'][1],polygon((72,-52),(159,-52),(702,768),(615,768)))
    put('ø',606,drawings['o'][1],polygon((53,-48),(126,-48),(557,600),(484,600)))
    put('Æ',967,moved(drawings['A'][1],sx=.88),moved(drawings['E'][1],417,sx=.89))
    # The Bold's e is 16 wider, and æ and œ widen with it.
    put('æ',per_style(Semibold=948,Bold=962),moved(drawings['a'][1],sx=.89),moved(drawings['e'][1],403,sx=.89))
    put('Œ',1087,moved(drawings['O'][1],sx=.87),moved(drawings['E'][1],541,sx=.89))
    put('œ',per_style(Semibold=969,Bold=984),moved(drawings['o'][1],sx=.90),moved(drawings['e'][1],427,sx=.90))
    # v10: the Bold's lower terminal stops 20 units sooner, so the heavier
    # stroke no longer closes against the stem at 17px; the Semibold's is v9's.
    exit_, cut = per_style(Semibold=('C344 80 314 86 282 100 L262 12 C301 -5 347 -13 394 -13 ', ((282,100),(262,12))),
                           Bold=('C351 80 326 84 301 93 L286 3 C319 -8 356 -13 394 -13 ', ((301,93),(286,3))))
    put('ß',651,flare(shape('M55 128 '+terminal(52,w=128)+
        'L177 384 C177 433 180 473 180 515 C180 608 219 661 297 661 C364 661 400 619 400 555 '
        'C400 487 360 438 296 408 L296 312 C420 277 484 237 484 166 C484 112 447 80 378 80 '
        +exit_+'C524 -13 613 48 613 170 '
        'C613 265 548 333 421 375 C487 413 526 477 526 559 C526 676 444 753 292 753 '
        'C137 753 55 666 55 512 L55 128 Z'),[(cut[0],cut[1],5,9)]))
    put('ð',622,ring(37,-12,548,561,124,86),shape('M172 710 L248 773 C467 661 585 511 585 287 L471 264 C471 454 384 599 172 710 Z'),polygon((117,587),(440,749),(474,683),(151,521)))
    put('Ð',756,drawings['D'][1],rect(0,315,344,83))
    # A joined form has one upright: layering complete flared letters leaves
    # false terminals halfway along thorn's ascender or micro's descender.
    put('Þ',656,stem(54),shape('M142 586 L344 586 C525 586 622 500 622 348 C622 195 521 109 340 109 '
        'L142 109 L142 201 L328 201 C435 201 490 251 490 349 C490 446 435 494 328 494 L142 494 Z'))
    put('þ',637,stem(52,-205,945,124),open_bowl())
    put('Ł',585,drawings['L'][1],polygon((0,253),(335,478),(335,382),(0,157)))
    put('ł',317,drawings['l'][1],polygon((-16,269),(284,471),(284,376),(-16,174)))
    put('ı',232,stem(52,0,548,126))
    put('ȷ',232,minus(drawings['j'][1],rect(-100,600,600,300)))
    put('Ĳ',916,drawings['I'][1],moved(drawings['J'][1],361))
    put('ĳ',464,drawings['i'][1],moved(drawings['j'][1],232))
    # Clear the whole flared crossbar when deriving long s, including its crown.
    put('ſ',390,minus(drawings['f'][1],rect(212,440,220,130)))
    for ch, src in [('¹','1'),('²','2'),('³','3'),('ª','a'),('º','o')]:
        put(ch, round(drawings[src][0]*.60),moved(heavier(drawings[src][1]),0,370,sx=.60,sy=.60))
    for ch, num, den in [('¼','1','4'),('½','1','2'),('¾','3','4')]:
        put(ch, 940,moved(heavier(drawings[num][1]),0,365,sx=.53,sy=.49),heavier(polygon((244,0),(322,0),(712,716),(634,716))),
            moved(heavier(drawings[den][1]),584,0,sx=.53,sy=.49))
    put('µ',632,drawings['u'][1],shape('M55 -77 '+terminal(52,-205)+'L175 224 L55 224 Z'))
    put('¶',619,moved(minus(union(oval(34,278,438,438),rect(261,0,276,716)),union(rect(357,-1,65,623),rect(120,371,138,252))),24))
    # @ref LLP 0159#lilt-v6-crossbar-rhythm-and-symbol-joins — rounded waists and a roomier § counter
    put('§',607,flare(shape('M538 681 C471 731 393 752 310 752 C166 752 85 694 85 595 '
        'C85 538 113 495 161 469 C179 458 181 453 164 446 C77 409 32 366 32 292 '
        'C32 212 83 159 190 117 L343 57 C394 37 423 13 423 -20 '
        'C423 -64 382 -90 311 -90 C231 -90 160 -60 97 -6 L44 -82 '
        'C116 -146 207 -178 310 -178 C459 -178 544 -120 544 -20 '
        'C544 42 515 83 465 107 C447 118 445 123 462 130 C549 167 594 215 594 284 '
        'C594 364 543 417 438 459 L285 519 C234 539 205 563 205 596 '
        'C205 640 245 666 312 666 C377 666 437 644 491 606 Z'),
        [((491,606),(538,681),5,9),((97,-6),(44,-82),5,9)]))
    drawings['§'] = (607,minus(drawings['§'][1],shape('M286 421 '
        'C277 425 273 425 263 422 C184 396 145 357 145 306 '
        'C145 250 183 214 256 186 L342 152 C349 149 354 149 363 152 '
        'C442 178 481 220 481 270 C481 326 443 362 370 390 Z')))
    drawings['§'] = (607, moved(drawings['§'][1], dx=-10))
    # @ref LLP 0159#lilt-v7-stem-spacing-e-f-and-coverage — the rest of Latin Extended-A
    copy('Đ','Ð')
    put('đ',690,drawings['d'][1],rect(372,600,290,83))
    put('Ħ',748,drawings['H'][1],rect(20,545,708,84))
    put('ħ',632,drawings['h'][1],rect(0,600,262,78))
    put('Ŧ',651,drawings['T'][1],rect(198,250,255,84))
    put('ŧ',405,drawings['t'][1],rect(74,236,230,80))
    put('Ŀ',585,drawings['L'][1],oval(400,267,134,130))
    put('ŀ',470,drawings['l'][1],oval(268,267,134,130))
    # Eng: the right stem runs through the baseline into a hook of j's depth
    # with the family's soft curved end; N's diagonal meets the footless stem
    # just below the baseline, where its own edge would have reached.
    hook=flare(shape('M705 300 L705 -30 C705 -140 640 -217 520 -217 C465 -217 420 -140 385 -110 '
        'L430 -35 C455 -75 485 -122 515 -122 C560 -122 585 -95 585 -30 L585 300 Z'),[((430,-35),(385,-110),5,9)])
    put('Ŋ',762,minus(drawings['N'][1],rect(585,-30,200,158)),polygon((560,14),(585,-20),(585,130),(560,130)),hook)
    hook=flare(shape('M568 300 L568 -30 C568 -140 503 -217 383 -217 C328 -217 283 -140 248 -110 '
        'L293 -35 C318 -75 348 -122 378 -122 C423 -122 448 -95 448 -30 L448 300 Z'),[((293,-35),(248,-110),5,9)])
    put('ŋ',632,stem(52,0,548),minus(arch(52,445),rect(400,-30,250,158)),hook)
    put('ĸ',592,stem(52,0,548),polygon((148,260),(427,548),(572,548),(344,299),(588,0),(434,0),(256,222),(148,143)))
    drawings['ĸ']=(592,union(finish(drawings['ĸ'][1],ends['k'])))
    put('ŉ',782,moved(drawings['’'][1],-33),moved(drawings['n'][1],150))
    # @ref LLP 0159#lilt-v10-a-heavier-bold — one weight pass over the finished drawings
    # Derived glyphs above were composed from v9's drawings, so each outline
    # here is grown exactly once. The operators return to v9's 314 axis and
    # the clock colon (make_ufo) to the figures' middle after the zone map.
    # The Semibold has no weight pass; its drawings are v9's as they stand.
    if not weighted():
        return drawings
    for ch,(width,path) in list(drawings.items()):
        if ch in weighed:
            drawings[ch]=(width+2*SHIFT,moved(path,dx=SHIFT)); continue
        width,path=heavier_glyph(width,path,ch)
        if ch in '+−=×÷<>±':
            path=moved(path,dy=MATH_AXIS-centre(path))
        drawings[ch]=(width,path)
    return drawings


def mark_drawings():
    tilde = shape('M-176 13 C-162 98 -126 139 -68 139 C-13 139 16 95 57 95 C83 95 99 113 112 144 L178 112 C163 27 127 -14 69 -14 C14 -14 -15 30 -56 30 C-82 30 -98 12 -111 -19 Z')
    if weighted():
        # v10: the Bold's tilde sits 8 higher, so its dipping left end clears
        # A's apex at 17px.
        tilde = moved(tilde,0,8)
    acute = polygon((-74,0),(18,0),(135,142),(5,142))
    grave = moved(acute,sx=-1)
    marks = {
        '\u0300': grave, '\u0301': acute,
        '\u0302': polygon((-165,0),(-63,142),(63,142),(165,0),(61,0),(0,72),(-61,0)),
        '\u0303': tilde,
        '\u0304': rect(-157,29,314,73),
        '\u0306': shape('M-169 137 L-93 137 C-85 86 -51 61 0 61 C51 61 85 86 93 137 L169 137 C162 31 102 -17 0 -17 C-102 -17 -162 31 -169 137 Z'),
        '\u0307': oval(-60,14,120,111),
        '\u0308': union(oval(-157,10,116,110),oval(41,10,116,110)),
        '\u030A': ring(-116,-15,232,224,59,56),
        '\u030B': union(moved(acute,-96,sx=.76),moved(acute,87,sx=.76)),
        '\u030C': polygon((-165,142),(-63,0),(63,0),(165,142),(61,142),(0,70),(-61,142)),
        '\u0327': shape('M-25 0 L51 0 L16 -51 C101 -50 142 -84 142 -135 C142 -196 85 -228 -3 -228 C-43 -228 -82 -221 -116 -205 L-95 -146 C-71 -159 -39 -166 -12 -166 C25 -166 44 -154 44 -135 C44 -114 20 -103 -41 -103 L-57 -70 Z'),
        '\u0328': shape('M-11 0 L69 0 C-10 -49 -45 -88 -45 -128 C-45 -154 -29 -169 -4 -169 C16 -169 36 -162 52 -150 L82 -207 C50 -230 11 -240 -23 -240 C-86 -240 -128 -204 -128 -147 C-128 -93 -88 -45 -11 0 Z'),
        '\u0326': shape('M-46 -48 L47 -48 L44 -101 C41 -160 13 -200 -35 -230 L-65 -199 C-30 -174 -14 -150 -12 -130 L-46 -130 Z'),
    }
    return {ch: heavier_mark(p, below=ord(ch) in (0x326,0x327,0x328)) for ch, p in marks.items()}


# Flared curved ends reach a few units past their v4 cuts; C, J and S absorb
# that so their visible room matches the rest (S stays balanced, as in v2).
CAPITAL_ROOM = {
    'A': (6, 6), 'B': (20, 8), 'C': (8, 10), 'D': (20, 8), 'E': (20, 6), 'F': (20, 6),
    'G': (8, 15), 'H': (20, 20), 'I': (12, 12), 'J': (13, 11), 'K': (20, 6), 'L': (20, 6),
    'M': (20, 20), 'N': (20, 20), 'O': (8, 8), 'P': (20, 8), 'Q': (8, 8), 'R': (20, 6),
    'S': (12, 8), 'T': (8, 8), 'U': (20, 20), 'V': (6, 6), 'W': (6, 6), 'X': (6, 6),
    'Y': (6, 6), 'Z': (8, 8), 'Æ': (6, 6), 'Œ': (8, 6), 'Ø': (8, 8), 'Ð': (20, 8),
    'Þ': (20, 8), 'Ł': (20, 6), 'Ĳ': (12, 11), 'Đ': (20, 8), 'Ħ': (20, 20), 'Ŧ': (8, 8),
    'Ŀ': (20, 6), 'Ŋ': (20, 20),
}


def make_ufo():
    f = ufoLib2.Font()
    info = f.info
    info.familyName, info.styleName = 'Exciting Lilt', STYLE
    # Semibold is outside the four-style link: nameID 1 "Exciting Lilt
    # Semibold", nameID 2 "Regular", 16/17 the family and style. Bold keeps
    # the names it always had.
    for field, value in STYLES[STYLE]['names'].items():
        setattr(info, field, value)
    info.unitsPerEm, info.ascender, info.descender = 1000, 1000, -260
    info.capHeight, info.xHeight = 716, 548
    info.versionMajor, info.versionMinor = 0, 10
    info.copyright = 'Copyright (c) 2026 Charlie Cheever. Original drawing for Expose.'
    info.openTypeNameLicense = (ROOT/'LICENSE').read_text().strip()
    info.openTypeNameDesigner = 'Expose / Codex'
    info.openTypeNameManufacturer = 'Expose'
    info.openTypeNameDescription = 'Exciting Lilt: an original glyphic display face with softly flared terminals and balanced stroke colour. All outlines authored from scratch; no third-party font data used.'
    info.openTypeOS2WeightClass = STYLES[STYLE]['weight_class']
    info.openTypeOS2WidthClass = 5
    info.openTypeOS2VendorID = 'EXPO'
    info.openTypeOS2TypoAscender, info.openTypeOS2TypoDescender = 1000, -260
    info.openTypeOS2TypoLineGap = 0
    info.openTypeHheaAscender, info.openTypeHheaDescender, info.openTypeHheaLineGap = 1000, -260, 0
    info.openTypeOS2WinAscent, info.openTypeOS2WinDescent = 1000, 280
    info.openTypeOS2Selection = [7]
    info.openTypeHeadCreated = '2026/01/01 00:00:00'
    info.postscriptBlueValues = [-13,0,536,562,704,729,740,766]
    info.postscriptOtherBlues = [-217,-205]
    drawings = draw_alphabet()
    # @ref LLP 0159#lilt-v5-curved-ends-punctuation-and-capital-rhythm — capitals get cap-sized room
    # v4 capitals carried lowercase-sized sidebearings (H 57 at its waist, n 55)
    # around counters nearly half as wide again. Straight sides gain 20, round
    # sides 8, open and diagonal sides 6; figures and lowercase are unchanged.
    for ch, (left, right) in CAPITAL_ROOM.items():
        width, path = drawings[ch]
        drawings[ch] = (width + left + right, moved(path, dx=left))
    for ch, (width, path) in drawings.items():
        g = f.newGlyph(name(ch))
        g.unicodes, g.width = [ord(ch)], width
        path.draw(g.getPen())
        # @ref LLP 0159#lilt-v10-a-heavier-bold — marks over the x-height sit 8 higher
        # With heavier marks over the broader tops of a, e, o and u, the clear
        # row between them at 17px fell below half a pixel in some phases, and
        # â, ê, ô and û closed a pocket under the circumflex. Capitals and
        # ascenders keep 57, under the 1,000-unit ascender (Å and Ů reach 994).
        # The Semibold's marks keep v9's 57 everywhere.
        lift = per_style(Semibold=0, Bold=8)
        top = max(548, path.bounds[3]) + (57 + lift if path.bounds[3] < 600 else 57)
        # v10: the Bold's ą ogonek hangs 16 further right; under the heavier
        # bowl it pinched a 1 px² pocket against the foot at 17px. Its e is 16
        # wider, so e's ogonek moves 8 with the bowl.
        a_ogonek, e_ogonek = per_style(Semibold=(487, 384), Bold=(503, 392))
        ogonek_x,ogonek_y={'A':(639+WEIGHT['dx'],6),'a':(a_ogonek+SHIFT,0),'E':(514+SHIFT,0),'e':(e_ogonek+SHIFT,0),
                           'I':(245+SHIFT,0),'i':(130+SHIFT,6),'U':(477+SHIFT,5),'u':(499+SHIFT,6)}.get(ch,(width*.7,0))
        if ch in 'AEIU': ogonek_x += CAPITAL_ROOM[ch][0]
        # Attached accents overlap the shallow terminal crown, rather than
        # touching at a single rounded-grid point or floating below the edge.
        # l's foot leans right; its accents centre on the stem, not the advance.
        g.anchors = [Anchor(115+SHIFT if ch=='l' else width/2,top,'top'),Anchor(width/2,6 if ch=='T' else 0,'bottom'),Anchor(ogonek_x,ogonek_y,'ogonek')]
    for ch, width in [(' ',280),('\u00a0',280),('\u2002',500),('\u2003',1000),('\u2009',180),('\u202f',180),('\u2007',FIGURE)]:
        g=f.newGlyph(name(ch));g.unicodes=[ord(ch)];g.width=width
    # The clock colon is unencoded; calt chooses it between two figures.
    g=f.newGlyph('colon.fig');g.width=290+2*SHIFT
    if weighted():
        clock=moved(heavier(clock_colon()),dx=SHIFT)
        moved(clock,dy=358-centre(clock)).draw(g.getPen())
    else:
        clock_colon().draw(g.getPen())
    g=f.newGlyph('.notdef');g.width=651
    minus(rect(60,0,531,716),rect(139,79,373,558)).draw(g.getPen())
    for ch, p in mark_drawings().items():
        g=f.newGlyph(name(ch));g.unicodes=[ord(ch)];g.width=0
        p.draw(g.getPen())
        label = 'ogonek' if ord(ch)==0x328 else 'bottom' if ord(ch) in (0x326,0x327) else 'top'
        g.anchors=[Anchor(0,0,'_'+label),Anchor(0,190 if label=='top' else -245,label)]
    side=f.newGlyph('caron.side');side.width=0
    heavier_mark(polygon((0,0),(24,152),(94,152),(52,0))).draw(side.getPen())
    # Original precomposed accents + GPOS marks for decomposed text.
    compositions=[]
    for cp in list(range(0xC0,0x180))+[0x218,0x219,0x21A,0x21B]:
        ch=chr(cp)
        if name(ch) in f:
            continue
        decomp=unicodedata.normalize('NFD',ch)
        if len(decomp)!=2 or name(decomp[0]) not in f or name(decomp[1]) not in f:
            continue
        base, accent=decomp
        below=ord(accent) in (0x326,0x327,0x328)
        base_name=name({'i':'ı','j':'ȷ'}.get(base,base) if not below else base)
        source=f[base_name]
        label='ogonek' if ord(accent)==0x328 else 'bottom' if below else 'top'
        anchor=next(a for a in source.anchors if a.name==label)
        g=f.newGlyph(name(ch));g.unicodes=[cp];g.width=source.width
        pen=g.getPen();pen.addComponent(base_name,Transform())
        if ch == 'ģ':
            # Latvian lowercase g carries a turned comma above its bowl.
            pen.addComponent('comma',Transform(-.65,0,0,-.65,source.width/2+89.7,701))
        elif ch == 'Ľ':
            # Slovak Ľ keeps its mark beside the stem, inside the open arm space;
            # v4 hung it past the arm, which read as L + apostrophe.
            # v10: the stem grew by dx and moved by SHIFT; the mark grew by dx.
            pen.addComponent('caron.side',Transform().translate(54+126+CAPITAL_ROOM['L'][0]+24+SHIFT+2*WEIGHT['dx'],594))
        elif ch in 'ďľť':
            # These carons are upright side marks, clear of the ascender.
            pen.addComponent('caron.side',Transform().translate(source.width-23+WEIGHT['dx']+WEIGHT['room'],594))
            g.width += 85+2*WEIGHT['dx']
        elif ch in 'ĢĶķĻļŅņŖŗ':
            pen.addComponent(name('\u0326'),Transform().translate(source.width/2,0))
        else:
            pen.addComponent(name(accent),Transform().translate(anchor.x,anchor.y))
        compositions.append((ch,base,accent))
    for spacing, combining in [('`','\u0300'),('´','\u0301'),('¨','\u0308'),('¯','\u0304'),('¸','\u0327')]:
        if name(spacing) in f: continue
        g=f.newGlyph(name(spacing));g.unicodes=[ord(spacing)];g.width=390
        y=0 if combining=='\u0327' else 653
        g.getPen().addComponent(name(combining),Transform().translate(195,y))
    # Soft hyphen has an ordinary outline; line-break handling is the layout engine's job.
    g=f.newGlyph('uni00AD');g.unicodes=[0xAD];g.width=f['hyphen'].width
    g.getPen().addComponent('hyphen',Transform())

    kern={}
    def pairs(left,right,value):
        for l in left:
            for r in right:
                if name(l) in f and name(r) in f: kern[(name(l),name(r))]=value
    pairs('VWY','.,',-67);pairs('FPT','.,',-74)
    # @ref LLP 0159#lilt-v8-punctuation-percent-and-guillemets — A's foot stands on the baseline
    # Grouped with V/W/Y, A. and A, sat 28 units from A's flared foot. Its
    # diagonal-foot relatives X and K take no pair; A keeps a little for the
    # open space above its foot, leaving a 70-unit ink gap.
    pairs('A','.,',-25)
    pairs('A','TVWY',-48);pairs('A','CGOQ',-24)
    pairs('TVWY','A',-48);pairs('TVWY','acegopqs',-40)
    pairs('T','ruvwymn',-29);pairs('F','acego',-30)
    pairs('L','TVWY',-58);pairs('L','CGOQ',-20)
    pairs('L','’”',-74);pairs('’”','A',-60)
    pairs('P','A',-49);pairs('P','aeo',-21)
    pairs('K','CGOQ',-22);pairs('K','aeou',-17)
    pairs('COQ','AVWXY',-22);pairs('G','AVWXY',-10);pairs('R','TVWY',-17)
    pairs('vwy','.,',-48);pairs('.,','vwy',-28)
    pairs('r','.,',-58);pairs('r','acego',-16)
    pairs('a','vwy',-12);pairs('bcdeop','vwy',-14)
    pairs('vwy','acego',-15);pairs('f','.,',-30)
    pairs('‘“','A',-53);pairs('.,','’”',-35)
    # The closing side mirrors “A with the same 215-unit ink gap beside the
    # apex; straight quotes take the value that gives that gap on both sides.
    pairs('A','’”',-46);pairs('\'"','A',-69);pairs('A','\'"',-69)
    # @ref LLP 0159#lilt-v6-crossbar-rhythm-and-symbol-joins — space repeated crossbars locally
    # Keep the ordinary letter advances; these facing bars need a little more
    # air in off, little, Getting, Battery and left than a generic sidebearing.
    pairs('f','f',12);pairs('f','t',10)
    pairs('t','f',10);pairs('t','t',12)
    # @ref LLP 0159#lilt-v9-colon-fences-j-and-mathematics — the kerning classes' missing mirrors
    # O Q C G were kerned before V W X Y but not after them, so YOYO and
    # YOUR VOLUME alternated tight and loose; the mirror takes the same -22.
    # D's bowl leaves the same space as O's against A V W X Y (unkerned, 116
    # area units for both in review_v9), so D, Ð, Đ and Ď join O's right side.
    # Unkerned, x beside o c e measures within 1.2% of v's space, so it takes
    # v's pairs.
    pairs('VWXY','CGOQ',-22);pairs('D','AVWXY',-22)
    pairs('bcdeop','x',-14);pairs('x','acego',-15)
    # j's hook reaches 70 units left of its origin. After an opening fence
    # or ¡ ¿ it keeps v9's gaps (v10: +57, +58 after ( and +61 after ¿; v9
    # took +46 after all five). Beside q's stem, Q's
    # tail, a second j and below an ogonek it clears the ink by 10 units; the
    # ogonek pairs also mend v8's Lithuanian "įjungti" and "naujųjų". g clears
    # it by 27 at the v10 weight. The Semibold keeps v9's values.
    if weighted():
        pairs('[{¡','jĵȷ',57);pairs('(','jĵȷ',58);pairs('¿','jĵȷ',61);pairs('q','jĵȷ',56);pairs('Q','jĵȷ',33);pairs('jĵȷ','jĵȷ',14)
        # v10: r's heavier arm came within 33 units of the question mark, and the
        # brackets' heavier arms within 39 of Y's; both keep the 40-unit rule.
        pairs('r','?',7);pairs('Y',']',1);pairs('[','Y',1)
    else:
        pairs('([{¡¿','jĵȷ',46);pairs('q','jĵȷ',43);pairs('Q','jĵȷ',22)
    # Class inheritance folds accented letters into their bases, so pairs that
    # belong to one accented form are kept exactly. Their left side still
    # inherits: Ţ Ť Ț Ŧ Ý Ŷ Ÿ Ŵ follow T Y W.
    exact={}
    def exact_pairs(left,right,value):
        for l in left:
            for r in right:
                if name(l) in f and name(r) in f: exact[(name(l),name(r))]=value
    exact_pairs('į','jĵȷ',per_style(Semibold=60,Bold=69))
    exact_pairs('Į','jĵȷ',per_style(Semibold=34,Bold=39))
    exact_pairs('ų','jĵȷ',per_style(Semibold=29,Bold=38))
    if weighted():
        # v10: ą's ogonek hangs 16 further right and met j's hook; it takes the
        # same 10-unit clearance (v9 cleared it by 11 unkerned).
        exact_pairs('ą','jĵȷ',20)
    # The marks of ī ĩ î ï ĭ are wider than i and met the arms of T V W X Y
    # and the hooks of F f (Latvian "Tīkls" overlapped by 18 units). Each pair
    # opens just enough for a 10-unit ink gap in unhinted FreeType at 1 px per
    # unit; pairs that already clear it are left alone.
    # The Bold's values are re-measured at its weight and mark heights.
    for left, values in per_style(
            Semibold={'T':(28,46,34,33,28),'V':(41,30,50,3,30),'W':(38,28,47,6,28),
                      'X':(28,15,40,0,14),'Y':(40,26,51,0,26),'F':(18,35,24,23,18),
                      'f':(32,27,50,0,24)},
            Bold={'T':(38,57,39,50,37),'V':(48,48,51,18,44),'W':(46,47,49,21,42),
                  'X':(38,39,42,0,35),'Y':(49,49,52,0,45),'F':(28,47,29,39,27),
                  'f':(47,46,57,17,40)}).items():
        for right, value in zip('īĩĭîï', values):
            if value: exact_pairs(left, right, value)
    # The shorter fences' arms and ends now reach the height of those marks
    # (v8's arms sat above them), so [ī ī] and ĩ) touched or overlapped. Beside
    # each fence the narrow accented i opens to the same 10-unit gap.
    # At the Bold's weight the arms also reach the narrower marks of ì í.
    for mark, values in per_style(
            Semibold={'ĩ':(27,35,28,0,10,4),'ĭ':(24,26,19,24,26,19),
                      'ī':(0,14,7,0,14,7),'ï':(0,10,4,0,10,4)},
            Bold={'ĩ':(42,45,38,20,34,27),'ĭ':(32,36,29,32,36,29),
                  'ī':(26,24,17,26,24,17),'ï':(16,24,17,16,24,17),
                  'ì':(0,0,0,0,8,1),'í':(0,8,1,0,0,0)}).items():
        for fence, value in zip(')]}([{', values):
            if value: exact_pairs(mark, fence, value) if fence in ')]}' else exact_pairs(fence, mark, value)
    # Left and right class inheritance across all composed Latin letters.
    inherited={name(ch):name(base) for ch,base,mark in compositions}
    inherited.update({name('Ø'):'O',name('ø'):'o',name('Ð'):'D',name('Ł'):'L',name('ł'):'l',name('Đ'):'D',name('đ'):'d',
                      name('Ħ'):'H',name('ħ'):'h',name('Ŧ'):'T',name('ŧ'):'t',name('Ŀ'):'L',name('ŀ'):'l',
                      name('Ŋ'):'N',name('ŋ'):'n',name('ĸ'):'k',name('ŉ'):'n'})
    for a in f.keys():
        for b in f.keys():
            key=(inherited.get(a,a),inherited.get(b,b))
            if (a,b) in exact: f.kerning[(a,b)]=exact[(a,b)]
            elif (key[0],b) in exact: f.kerning[(a,b)]=exact[(key[0],b)]
            elif key in kern: f.kerning[(a,b)]=kern[key]
    # ccmp removes dots before above marks; precomposed glyphs use the same source.
    above=' '.join(name(c) for c in mark_drawings() if ord(c) not in (0x326,0x327,0x328))
    figures=' '.join(name(c) for c in '0123456789')
    # @ref LLP 0159#lilt-v9-colon-fences-j-and-mathematics — times take the centred colon
    f.features.text=(f'languagesystem DFLT dflt;\nlanguagesystem latn dflt;\n@Above = [{above}];\n@Figures = [{figures}];\n'
                     f'feature ccmp {{ sub i\' @Above by dotlessi; sub j\' @Above by uni0237; }} ccmp;\n'
                     f'feature calt {{ sub @Figures colon\' @Figures by colon.fig; }} calt;\n')
    f.glyphOrder=['.notdef']+sorted(n for n in f.keys() if n!='.notdef')
    return f, compositions


def build_style(out, style):
    """One style's UFO, TTF, OTF and WOFF2; returns its build record."""
    use_style(style)
    f, compositions=make_ufo()
    f.save(out/f'ExcitingLilt-{style}.ufo',overwrite=True)
    paths=[]
    for ext,compiler in [('ttf',compileTTF),('otf',compileOTF)]:
        compiled_source=copy.deepcopy(f)
        for glyph in compiled_source:
            if glyph.components:
                # Union each component as a complete shape so an attached mark
                # cannot be mistaken for an overlapping counter by winding repair.
                parts=[]
                plain=pathops.Path()
                for contour in glyph:
                    contour.draw(plain.getPen())
                parts.append(plain)
                for component in glyph.components:
                    path=pathops.Path()
                    f[component.baseGlyph].draw(path.getPen(f))
                    parts.append(path.transform(*component.transformation))
                glyph.clearComponents();glyph.clearContours()
                union(*parts).draw(glyph.getPen())
        del compiled_source['caron.side']
        compiled_source.glyphOrder=[n for n in f.glyphOrder if n!='caron.side']
        font=compiler(compiled_source,removeOverlaps=True,overlapsBackend='pathops',useProductionNames=False)
        font['head'].created=font['head'].modified=EPOCH
        font.recalcTimestamp=False
        font['name'].setName('Version 0.010',5,3,1,0x409)
        path=out/f'ExcitingLilt-{style}.{ext}'
        font.save(path);paths.append(path)
    web=TTFont(paths[0],recalcTimestamp=False);web.flavor='woff2'
    web.save(out/f'ExcitingLilt-{style}.woff2');paths.append(out/f'ExcitingLilt-{style}.woff2')
    return {'weight_class':STYLES[style]['weight_class'],'weight_pass':STYLES[style]['weight'],
            'glyphs':len(TTFont(paths[0]).getGlyphOrder()),'source_glyphs':len(f),
            'mapped_characters':sum(len(g.unicodes) for g in f),
            'kerning_pairs':len(f.kerning),'figure_advance':FIGURE,
            'sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}, compositions


def build(out):
    out.mkdir(parents=True,exist_ok=True)
    (out/'LICENSE.txt').write_text((ROOT/'LICENSE').read_text())
    styles={}
    try:
        for style in ('Bold','Semibold'):
            styles[style],compositions=build_style(out,style)
    finally:
        use_style('Bold')
    report={'family':'Exciting Lilt','version':'0.010','styles':styles,'compositions':compositions,
            'provenance':'Original coordinates in scripts/fonts/exciting_lilt/build.py; no font inputs.'}
    (out/'build-report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='compositions'},indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=DEFAULT_OUT)
    build(parser.parse_args().out)
