"""Two optical masters of Exposure Sans Original, in a 1000-unit em.

The JSON files contain independently editable original coordinates. The optical
drawings below replace the small-text problem glyphs in both masters. There is
no weight formula: only Regular and Bold are drawn; all other weights are
interpolated by the designspace compiler.
"""
# @ref LLP 0092#original-02-optical-masters — separate outer contours, spacing and joins
from __future__ import annotations

import json
import math
from pathlib import Path

import pathops
from fontTools.svgLib.path import parse_path


def path(d):
    p = pathops.Path(); parse_path(d, p.getPen()); return p


def poly(*pts):
    return path('M' + ' L'.join(f'{x} {y}' for x,y in pts) + ' Z')


def rect(x,y,w,h):
    return poly((x,y),(x+w,y),(x+w,y+h),(x,y+h))


def unite(*parts):
    p=pathops.Path()
    for part in parts: p=pathops.op(p,part,pathops.PathOp.UNION)
    return p


def subtract(a,b): return pathops.op(a,b,pathops.PathOp.DIFFERENCE)


def move(p,x=0,y=0,sx=1,sy=1): return p.transform(sx,0,0,sy,x,y)


def oval(x,y,w,h,k=.574):
    cx,cy,rx,ry=x+w/2,y+h/2,w/2,h/2
    return path(f'M{cx} {y} C{cx-rx*k} {y} {x} {cy-ry*k} {x} {cy} '
        f'C{x} {cy+ry*k} {cx-rx*k} {y+h} {cx} {y+h} '
        f'C{cx+rx*k} {y+h} {x+w} {cy+ry*k} {x+w} {cy} '
        f'C{x+w} {cy-ry*k} {cx+rx*k} {y} {cx} {y} Z')


def ring(x,y,w,h,v,hz,k=.574):
    return subtract(oval(x,y,w,h,k),oval(x+v,y+hz,w-2*v,h-2*hz,.56))


def line(x1,y1,x2,y2,t):
    dx,dy=x2-x1,y2-y1;length=math.hypot(dx,dy);nx,ny=-dy*t/length/2,dx*t/length/2
    return poly((x1+nx,y1+ny),(x2+nx,y2+ny),(x2-nx,y2-ny),(x1-nx,y1-ny))


def drawings(weight=400):
    if weight not in (400,700): raise ValueError('Draw masters only; interpolate other weights.')
    bold=weight==700
    def p(regular,bold_value): return bold_value if bold else regular
    data=json.loads((Path(__file__).parent/'masters'/('Bold.json' if bold else 'Regular.json')).read_text())
    forms={ch:(g['advance'],path(g['path'])) for ch,g in data['forms'].items()}
    s,h=p(86,144),p(73,104)
    # Shift the inherited lowercase coordinates to the initial 535-unit study.
    # Final x-height selection is a separate blinded ladder, not a font input.
    from fontTools.pens.recordingPen import RecordingPen
    for ch in 'cskvwxyzðßæœøłħŋĸŧĳŉŀſµ¢':
        aw,outline=forms[ch];rec=RecordingPen();outline.draw(rec);new=pathops.Path();pen=new.getPen()
        for op,pts in rec.value:
            pts=[(x,y*535/520 if y<=520 else 535+(y-520)*(734-535)/(734-520)) if y>=0 else (x,y) for x,y in pts]
            getattr(pen,op)(*pts)
        forms[ch]=(aw,new)

    def put(ch,aw,*parts): forms[ch]=(aw,unite(*parts))
    def dup(ch,src,aw=None,**transform):
        width,outline=forms[src];put(ch,width if aw is None else aw,move(outline,**transform))

    put('o',p(578,604),ring(p(43,39),-11,p(492,526),557,s+2,h))
    # A thinner crossbar and a lower inner shelf give Bold e a real upper counter.
    el,er,ec,eb,bar=p(43,39),p(530,566),p(285,302),p(246,224),p(73,94)
    put('e',p(568,599),subtract(path(
        f'M{er-2} {eb} L{el+s} {eb} C{el+s+5} 121 {p(202,236)} {h-11} {p(300,320)} {h-11} '
        f'C{p(374,399)} {h-11} {p(414,441)} {h+12} {p(468,485)} {p(133,142)} '
        f'L{p(511,548)} 92 C{p(459,490)} 24 {p(387,410)} -11 {p(291,309)} -11 '
        f'C{p(137,146)} -11 {el} 99 {el} 267 C{el} 435 {p(137,146)} 546 {ec} 546 '
        f'C{p(438,469)} 546 {er} 435 {er} 276 C{er} 262 {er-1} {eb+12} {er-2} {eb} Z'),
        path(f'M{el+s} {eb+bar} L{er-s} {eb+bar} C{er-s-5} {p(451,414)} {p(377,407)} {546-h} {ec+1} {546-h} '
             f'C{p(195,206)} {546-h} {el+s+10} {p(416,399)} {el+s} {eb+bar} Z')))

    left,right=p(68,61),p(516,551)
    def shoulder(asc,eng=False):
        return_stroke=(f'L{right} -24 C{right} -166 {right-53} -224 {right-154} -224 '
            f'L{right-172} -224 L{right-172} {-224+h} L{right-155} {-224+h} '
            f'C{right-82} {-224+h} {right-s} -108 {right-s} -24 L{right-s} 316') if eng else (
                f'L{right} 0 L{right-s} 0 L{right-s} 316')
        return path(f'M{left} 0 L{left} {asc} L{left+s} {asc} L{left+s} {p(456,429)} '
            f'C{p(188,244)} 513 {p(246,303)} 546 {p(342,386)} 546 '
            f'C{p(455,490)} 546 {right} {p(471,475)} {right} 327 {return_stroke} '
            f'C{right-s} {p(433,407)} {p(395,407)} {546-h} {p(325,354)} {546-h} '
            f'C{p(218,243)} {546-h} {left+s} {p(410,378)} {left+s} 304 L{left+s} 0 Z')
    put('n',p(584,612),shoulder(535));put('h',p(584,612),shoulder(734))
    ml,mm,mr,ms=p(68,61),p(396,389),p(809,856),p(86,138)
    put('m',p(877,917),path(f'M{ml} 0 L{ml} 535 L{ml+ms-3} 535 L{ml+ms-3} {p(455,428)} '
        f'C{p(187,239)} 515 {p(226,268)} 546 {p(282,308)} 546 '
        f'C{p(360,388)} 546 {p(413,434)} 511 {mm+ms*.57} {p(453,434)} '
        f'C{p(485,507)} 515 {p(550,573)} 546 {p(611,638)} 546 '
        f'C{p(742,784)} 546 {mr} 468 {mr} 329 L{mr} 0 L{mr-ms} 0 L{mr-ms} 317 '
        f'C{mr-ms} {p(427,405)} {p(678,698)} {546-h} {p(609,631)} {546-h} '
        f'C{p(525,564)} {546-h} {mm+ms} {p(410,387)} {mm+ms} 310 L{mm+ms} 0 L{mm} 0 L{mm} 317 '
        f'C{mm} {p(431,407)} {p(358,357)} {546-h} {p(285,308)} {546-h} '
        f'C{p(206,241)} {546-h} {ml+ms} {p(405,374)} {ml+ms} 304 L{ml+ms} 0 Z'))
    put('u',p(584,612),path(f'M{left} 535 L{left+s} 535 L{left+s} 214 '
        f'C{left+s} 110 {p(194,233)} {h-11} {p(268,286)} {h-11} '
        f'C{p(362,375)} {h-11} {right-s} 131 {right-s} 224 L{right-s} 535 L{right} 535 '
        f'L{right} 0 L{right-s+3} 0 L{right-s+3} {p(80,107)} '
        f'C{p(378,374)} 20 {p(370,365)} -11 {p(297,294)} -11 '
        f'C{p(148,139)} -11 {left} 73 {left} 207 Z'))

    bl,br=p(68,61),p(547,585)
    def bowl(asc,desc=0):
        return subtract(path(f'M{bl} {desc} L{bl} {asc} L{bl+s} {asc} L{bl+s} {p(459,431)} '
            f'C{p(188,245)} 517 {p(243,299)} 546 {p(317,355)} 546 '
            f'C{p(461,500)} 546 {br} 435 {br} 267 C{br} 97 {p(459,501)} -11 {p(316,353)} -11 '
            f'C{p(241,295)} -11 {p(189,242)} 21 {bl+s-3} {p(82,107)} L{bl+s-3} {desc} Z'),
            path(f'M{bl+s} 270 C{bl+s} {p(399,380)} {p(211,255)} {546-h} {p(307,340)} {546-h} '
                 f'C{p(405,424)} {546-h} {br-s-2} {p(399,377)} {br-s-2} 267 '
                 f'C{br-s-2} {p(129,151)} {p(405,424)} {h-11} {p(307,339)} {h-11} '
                 f'C{p(211,252)} {h-11} {bl+s} {p(136,155)} {bl+s} 270 Z'))
    put('b',p(590,626),bowl(734));dup('d','b',x=p(590,626),sx=-1)
    put('p',p(590,626),bowl(535,-212));dup('q','p',x=p(590,626),sx=-1)
    put('þ',p(590,626),bowl(734,-212))

    def a_shape(stem,horizontal):
        ar,foot=p(496,536),p(534,574)
        return subtract(path(f'M68 469 C122 518 {p(194,218)} 546 {p(282,309)} 546 '
            f'C{p(425,470)} 546 {ar} 475 {ar} 335 L{ar} 116 '
            f'C{ar} 78 {ar+10} 64 {foot} 67 L{foot+2} 3 '
            f'C{foot-10} -3 {foot-22} -6 {ar-3} -6 C{ar-stem*.46} -6 {ar-stem+8} 18 {ar-stem+4} {p(72,102)} '
            f'C{ar-stem-39} 19 {p(295,310)} -11 {p(224,238)} -11 '
            f'C{p(108,108)} -11 {p(42,38)} 52 {p(42,38)} 155 '
            f'C{p(42,38)} 267 {p(135,145)} 330 {p(288,311)} 330 L{ar-stem} 330 L{ar-stem} 349 '
            f'C{ar-stem} {p(437,412)} {p(369,400)} {546-horizontal} {p(281,309)} {546-horizontal} '
            f'C{p(208,231)} {546-horizontal} {p(151,177)} {519-horizontal} {p(108,122)} {469-horizontal*.77} Z'),
            path(f'M{ar-stem} {330-horizontal} L{p(289,308)} {330-horizontal} '
                 f'C{p(183,213)} {330-horizontal} {p(42,38)+stem} {p(219,216)} {p(42,38)+stem} 163 '
                 f'C{p(42,38)+stem} {p(100,131)} {p(165,207)} {horizontal-11} {p(235,254)} {horizontal-11} '
                 f'C{p(337,347)} {horizontal-11} {ar-stem} {p(132,148)} {ar-stem} {p(218,185)} Z'))
    put('a',p(568,603),a_shape(s,h))
    gr=p(510,550);gl=p(42,38)
    put('g',p(578,611),subtract(path(f'M{gr} 535 L{gr} 15 '
        f'C{gr} -149 {p(422,457)} -234 {p(279,295)} -234 '
        f'C{p(204,214)} -234 {p(141,153)} -211 {p(93,102)} -174 L{p(132,155)} {p(-119,-99)} '
        f'C{p(173,192)} {p(-151,-123)} {p(216,239)} {-234+h} {p(279,296)} {-234+h} '
        f'C{p(383,398)} {-234+h} {gr-s} -91 {gr-s} 18 L{gr-s} {p(81,107)} '
        f'C{p(391,373)} 26 {p(340,349)} -3 {p(275,295)} -3 '
        f'C{p(132,129)} -3 {gl} 106 {gl} 271 C{gl} 435 {p(134,139)} 546 {p(281,312)} 546 '
        f'C{p(351,374)} 546 {p(406,408)} 515 {gr-s+3} {p(455,428)} L{gr-s+3} 535 Z'),
        path(f'M{gl+s+2} 271 C{gl+s+2} {p(138,155)} {p(183,218)} {h-3} {p(280,303)} {h-3} '
             f'C{p(379,400)} {h-3} {gr-s} {p(141,153)} {gr-s} 271 '
             f'C{gr-s} {p(399,379)} {p(379,400)} {546-h} {p(280,303)} {546-h} '
             f'C{p(182,216)} {546-h} {gl+s+2} {p(404,380)} {gl+s+2} 271 Z')))
    # The r and f have the same modest angled terminal as the open bowls.
    rt=p(360,388)
    put('r',p(379,407),path(f'M{left} 0 L{left} 535 L{left+s-4} 535 L{left+s-4} {p(439,415)} '
        f'C{p(193,244)} 510 {p(254,295)} 546 {p(322,354)} 546 '
        f'C{p(336,367)} 546 {rt-10} 544 {rt} 540 L{rt-p(12,18)} {p(448,414)} '
        f'C{rt-27} {p(455,422)} {p(332,357)} {p(459,426)} {p(314,337)} {p(459,426)} '
        f'C{p(216,245)} {p(459,426)} {left+s} {p(391,366)} {left+s} 276 L{left+s} 0 Z'))
    for ch,aw,asc in [('i',p(250,282),535),('ı',p(250,282),535),('l',p(250,294),734),('I',p(260,294),710)]:
        x=(aw-s)/2;parts=[rect(x,0,s,asc)]
        if ch=='i': parts.append(oval((aw-p(92,144))/2,646,p(92,144),p(87,100),.63))
        put(ch,aw,*parts)
    jaw=p(258,294);jx=(jaw-s)/2+4
    jshape=path(f'M{jx} 535 L{jx+s} 535 L{jx+s} -57 C{jx+s} -174 {p(131,150)} -218 35 -218 '
        f'C13 -218 -5 -215 -22 -209 L-10 {-209+h} C0 {-212+h} 14 {-215+h} 29 {-215+h} '
        f'C{p(77,91)} {-215+h} {jx} -122 {jx} -60 Z')
    put('ȷ',jaw,jshape);put('j',jaw,jshape,oval(jx+(s-p(92,144))/2,646,p(92,144),p(87,100),.63))
    fl=p(94,88);fr=p(341,371)
    put('f',p(348,380),path(f'M{fl} 0 L{fl} {535-h} L14 {535-h} L14 535 L{fl} 535 L{fl} 589 '
        f'C{fl} 697 {p(152,166)} 746 {p(255,285)} 746 C{p(285,316)} 746 {fr-24} 741 {fr} 732 '
        f'L{fr-p(13,21)} {732-h} C{fr-34} {739-h} {p(292,317)} {746-h} {p(271,295)} {746-h} '
        f'C{p(208,237)} {746-h} {fl+s} {p(653,632)} {fl+s} 589 '
        f'L{fl+s} 535 L{p(328,353)} 535 L{p(328,353)} {535-h} L{fl+s} {535-h} L{fl+s} 0 Z'))
    tl=p(92,85);tr=p(334,367)
    put('t',p(357,387),path(f'M{tl} 665 L{tl+s} 683 L{tl+s} 535 L{tr} 535 L{tr} {535-h} '
        f'L{tl+s} {535-h} L{tl+s} 146 C{tl+s} 82 {p(210,249)} {h-11} {p(261,289)} {h-11} '
        f'C{p(285,315)} {h-11} {tr-20} {h-4} {tr-2} {h+9} L{tr+3} 12 '
        f'C{tr-26} -4 {p(276,310)} -11 {p(242,274)} -11 C{p(141,132)} -11 {tl} 40 {tl} 141 '
        f'L{tl} {535-h} L14 {535-h} L14 535 L{tl} 535 Z'))
    put('y',p(527,551),path(f'M14 535 L{p(103,164)} 535 L{p(266,286)} {p(113,177)} '
        f'L{p(429,419)} 535 L{p(513,537)} 535 L{p(299,329)} -35 '
        f'C{p(247,281)} -174 {p(205,230)} -224 {p(128,144)} -224 '
        f'C97 -224 69 -217 49 -207 L{p(68,81)} {p(-141,-114)} '
        f'C84 {p(-150,-124)} 101 {-220+h} 118 {-220+h} C{p(164,180)} {-220+h} {p(191,205)} -121 {p(224,249)} -30 '
        f'L{p(237,258)} 4 Z'))

    # A tail confined to Q's lower-right quadrant, with a curved exit.
    qw=forms['O'][0]
    put('Q',qw,forms['O'][1],path(f'M{p(477,490)} 83 C{p(522,548)} 4 {p(574,603)} -18 {p(674,709)} -19 '
        f'L{p(665,697)} -89 C{p(548,574)} -87 {p(480,497)} -41 {p(431,428)} 35 Z'))
    # Nine has its own lower spine, eye and terminal; it is not a rotated six.
    nr=p(547,587);nl=p(43,39)
    put('9',p(590,614),subtract(path(f'M78 58 C{p(131,150)} 11 {p(200,225)} -12 {p(276,303)} -12 '
        f'C{p(458,500)} -12 {nr} 132 {nr} 378 C{nr} 595 {p(460,501)} 718 {p(300,324)} 718 '
        f'C{p(144,153)} 718 {nl} 622 {nl} 476 C{nl} 333 {p(132,140)} 250 {p(270,291)} 250 '
        f'C{p(352,376)} 250 {p(415,432)} 282 {nr-s} {p(344,368)} '
        f'C{nr-s} {p(145,176)} {p(405,419)} {h-12} {p(275,300)} {h-12} '
        f'C{p(213,240)} {h-12} {p(163,183)} {h+12} {p(123,143)} {p(117,142)} Z'),
        path(f'M{nl+s+2} 480 C{nl+s+2} 579 {p(196,227)} {718-h} {p(299,321)} {718-h} '
        f'C{p(399,426)} {718-h} {nr-s} 579 {nr-s} 480 C{nr-s} 379 {p(399,426)} {250+h} {p(297,319)} {250+h} '
        f'C{p(196,227)} {250+h} {nl+s+2} 379 {nl+s+2} 480 Z')))
    put('4',p(596,620),rect(p(459,481)-s,0,s,706),rect(33,180,p(528,553),h),
        poly((33,180+h),(p(238,170),706),(p(317,293),706),(p(109,161),180+h)))

    # Larger upper eye, a usable arm, and lighter crossover in the ampersand.
    av,ah=p(80,126),p(70,95);al=p(107,98);ar=p(490,549);bottom=p(42,38)
    put('&',p(748,785),subtract(path(f'M{p(702,743)} 0 L{p(603,584)} 0 L{p(493,486)} {p(79,100)} '
        f'C{p(426,423)} 17 {p(354,367)} -12 {p(274,290)} -12 '
        f'C{p(127,124)} -12 {bottom} 68 {bottom} 195 C{bottom} 284 {p(99,97)} 350 {p(200,212)} 412 '
        f'C{p(138,134)} 483 {al} 530 {al} 583 C{al} 670 {p(183,195)} 731 {p(298,328)} 731 '
        f'C{p(418,464)} 731 {ar} 670 {ar} 581 C{ar} 497 {p(429,467)} 445 {p(319,349)} 384 '
        f'L{p(506,530)} {p(173,192)} C{p(544,568)} 229 {p(563,592)} 292 {p(570,607)} 366 '
        f'L{p(657,733)} 366 C{p(644,719)} 265 {p(610,678)} 181 {p(555,611)} 119 Z'),unite(
        path(f'M{al+av} 580 C{al+av} 537 {p(226,260)} 494 {p(276,309)} 442 '
        f'C{p(361,413)} 491 {ar-av} 534 {ar-av} 582 C{ar-av} 632 {p(357,395)} {731-ah} {p(298,325)} {731-ah} '
        f'C{p(232,257)} {731-ah} {al+av} 632 {al+av} 580 Z'),
        path(f'M{bottom+av} 201 C{bottom+av} 109 {p(184,217)} {ah-12} {p(280,299)} {ah-12} '
        f'C{p(343,359)} {ah-12} {p(404,414)} 85 {p(447,435)} {p(131,158)} L{p(245,259)} 376 '
        f'C{p(166,199)} 327 {bottom+av} 270 {bottom+av} 201 Z'))))
    # @'s enclosing stroke, inner bowl, and return all progress in weight.
    atv,ath=p(72,111),p(65,96);ax=p(51,45);rx=p(941,997);il=p(316,334);ir=p(655,676);iv=p(79,123)
    put('@',p(995,1051),subtract(path(f'M{p(856,910)} 111 C{p(768,806)} 34 {p(659,695)} -5 {p(524,552)} -5 '
        f'C{p(234,227)} -5 {ax} 160 {ax} 418 C{ax} 675 {p(239,252)} 841 {p(515,546)} 841 '
        f'C{p(771,827)} 841 {rx} 692 {rx} 469 C{rx} 299 {p(864,916)} 202 {p(751,792)} 202 '
        f'C{p(685,720)} 202 {p(647,679)} 238 {p(642,673)} {p(300,327)} '
        f'C{p(599,627)} 238 {p(550,568)} 207 {p(486,504)} 207 '
        f'C{p(380,389)} 207 {il} 290 {il} 415 C{il} 571 {p(401,426)} 682 {p(523,558)} 682 '
        f'C{p(586,620)} 682 {p(631,663)} 658 {ir} {p(612,599)} '
        f'L{ir+11} 668 L{ir+iv+8} 668 L{p(720,746)} 352 '
        f'C{p(707,733)} 293 {p(720,767)} {202+ath} {p(752,801)} {202+ath} '
        f'C{p(828,871)} {202+ath} {rx-atv} 347 {rx-atv} 470 '
        f'C{rx-atv} 661 {p(736,776)} {841-ath} {p(515,546)} {841-ath} '
        f'C{p(277,305)} {841-ath} {ax+atv} 640 {ax+atv} 419 '
        f'C{ax+atv} 197 {p(277,298)} {ath-5} {p(528,556)} {ath-5} '
        f'C{p(644,666)} {ath-5} {p(743,781)} {p(94,124)} {p(820,845)} {p(160,188)} Z'),
        path(f'M{il+iv} 417 C{il+iv} 327 {p(432,463)} {207+ath} {p(499,535)} {207+ath} '
        f'C{p(587,622)} {207+ath} {ir-9} 364 {ir-9} 481 C{ir-9} 569 {p(607,638)} {682-ath} {p(541,570)} {682-ath} '
        f'C{p(453,489)} {682-ath} {il+iv} 535 {il+iv} 417 Z')))

    # Rebuild dependent letters after the master-specific spacing changes.
    put('ŋ',forms['n'][0],shoulder(535,eng=True))
    put('ħ',forms['h'][0],forms['h'][1],rect(12,613,p(302,337),h*.77))
    put('ł',forms['l'][0],forms['l'][1],line(16,332,p(234,281),468,h*.84))
    put('đ',forms['d'][0],forms['d'][1],rect(p(309,327),615,p(292,315),h*.81))
    put('ø',forms['o'][0],forms['o'][1],line(98,-54,p(480,507),589,s*.68))
    put('æ',p(887,936),move(forms['a'][1],sx=.94),move(forms['e'][1],x=p(350,370),sx=.94))
    put('œ',p(945,995),move(forms['o'][1],sx=.92),move(forms['e'][1],x=p(418,442),sx=.92))
    put('ĳ',forms['i'][0]+jaw,forms['i'][1],move(forms['j'][1],x=forms['i'][0]))
    put('µ',forms['u'][0],forms['u'][1],rect(left,-212,s,249))
    put('¢',forms['c'][0],forms['c'][1],line(211,-107,343,641,s*.67))
    put('Œ',p(998,1042),subtract(path(f'M354 0 C164 0 42 134 42 355 C42 576 175 710 354 710 '
        f'L{p(955,999)} 710 L{p(955,999)} {710-h} L{p(580,595)+s} {710-h} '
        f'L{p(580,595)+s} {326+h} L{p(906,950)} {326+h} L{p(906,950)} 326 '
        f'L{p(580,595)+s} 326 L{p(580,595)+s} {h} L{p(963,1007)} {h} L{p(963,1007)} 0 Z'),
        path(f'M354 {h} C205 {h} {42+s} 177 {42+s} 355 C{42+s} 533 205 {710-h} 354 {710-h} '
             f'L{p(580,595)} {710-h} L{p(580,595)} {h} Z')))
    # Continuous arrow contours keep the head/stem junction stable in weight.
    ay,top,btm=p(320,320),p(358,369),p(282,271)
    put('←',p(832,866),poly((52,ay),(302,548),(p(350,370),p(496,501)),(p(208,221),top),
        (p(774,808),top),(p(774,808),btm),(p(208,221),btm),(p(350,370),p(144,139)),(302,92)))
    dup('→','←',x=forms['←'][0],sx=-1)
    put('↔',p(1000,1040),poly((52,ay),(302,548),(p(350,370),p(496,501)),(p(208,221),top),
        (p(792,819),top),(p(650,670),p(496,501)),(p(698,738),548),(p(948,988),ay),
        (p(698,738),92),(p(650,670),p(144,139)),(p(792,819),btm),(p(208,221),btm),
        (p(350,370),p(144,139)),(302,92)))
    put('↑',640,forms['←'][1].transform(0,-1,1,0,0,744));dup('↓','↑',x=640,y=488,sx=-1,sy=-1)
    # Small figures are drawn at their final proportions with an optical weight.
    small_figures={}
    ss,hh=p(58,82),p(48,63)
    small_figures['1']=poly((26,277),(124,362),(185,362),(185,0),(185-ss,0),(185-ss,295),(55,239))
    small_figures['2']=path(f'M20 278 C38 338 86 368 151 368 C233 368 281 326 281 259 '
        f'C281 202 242 166 184 122 L79 {hh} L290 {hh} L290 0 L14 0 L14 {hh+5} L148 156 '
        f'C203 201 {281-ss} 229 {281-ss} 261 C{281-ss} 301 198 {368-hh} 151 {368-hh} '
        f'C106 {368-hh} 78 295 {20+ss*.88} {278-ss*.24} Z')
    small_figures['3']=path(f'M30 329 C65 355 105 368 153 368 C235 368 283 331 283 273 '
        f'C283 230 259 202 219 187 C264 174 292 143 292 99 C292 31 238 -6 153 -6 '
        f'C99 -6 53 10 19 40 L45 {40+hh*.84} C72 {hh+7} 109 {hh-6} 151 {hh-6} '
        f'C210 {hh-6} {292-ss} 61 {292-ss} 101 C{292-ss} 143 207 {187-hh*.5} 148 {187-hh*.5} '
        f'L111 {187-hh*.5} L111 {187+hh*.5} L148 {187+hh*.5} '
        f'C206 {187+hh*.5} {283-ss} 238 {283-ss} 272 C{283-ss} 308 205 {368-hh} 152 {368-hh} '
        f'C112 {368-hh} 76 {353-hh} 53 {329-hh*.81} Z')
    small_figures['4']=unite(rect(242-ss,0,ss,362),rect(17,87,283,hh),
        poly((17,87+hh),(p(112,78),362),(p(161,142),362),(17+ss,87+hh)))
    for ch,src in [('¹','1'),('²','2'),('³','3')]: put(ch,344,move(small_figures[src],x=16,y=350))
    for ch,num,den in [('¼','1','4'),('½','1','2'),('¾','3','4')]:
        put(ch,p(818,842),move(small_figures[num],x=14,y=350),line(251,-7,598,712,p(54,75)),move(small_figures[den],x=p(496,515)))
    put('ª',p(383,406),move(a_shape(p(112,163),p(84,108)),x=14,y=377,sx=.61,sy=.61))
    put('º',p(392,411),ring(41,370,p(304,329),340,p(65,92),p(53,72)))
    cv,chz=p(63,91),p(50,66)
    mini_c=path(f'M384 346 C343 391 290 412 221 412 C101 412 30 330 30 201 C30 73 100 -6 219 -6 '
        f'C290 -6 344 17 386 66 L{386-chz*.72} {66+chz*.7} C315 {36+chz} 273 {chz-6} 221 {chz-6} '
        f'C140 {chz-6} {30+cv} 95 {30+cv} 201 C{30+cv} 308 141 {412-chz} 221 {412-chz} '
        f'C273 {412-chz} 315 {393-chz} {384-chz*.72} {346-chz*.7} Z')
    mini_r=unite(subtract(path('M30 0 L30 406 L170 406 C270 406 329 359 329 275 C329 193 268 145 166 145 L93 145 L93 0 Z'),
        path(f'M{30+cv} {406-chz} L167 {406-chz} C229 {406-chz} {329-cv} 330 {329-cv} 275 '
             f'C{329-cv} 222 229 {145+chz} 167 {145+chz} L{30+cv} {145+chz} Z')),
        rect(30,0,cv,406),poly((161,167),(161+cv,167),(359,0),(359-cv-9,0)))
    put('©',p(817,846),ring(43,-9,p(731,760),731,p(54,79),p(54,79),.5523),move(mini_c,x=p(198,212),y=151))
    put('®',p(817,846),ring(43,-9,p(731,760),731,p(54,79),p(54,79),.5523),move(mini_r,x=p(222,236),y=151))
    mini_t=unite(rect(13,380-chz,335,chz),rect(181-cv/2,0,cv,380-chz))
    mini_m=poly((30,0),(30,380),(30+cv+13,380),(247,p(79,112)),(464-cv-13,380),(464,380),
        (464,0),(464-cv,0),(464-cv,p(267,244)),(247+cv*.44,0),(247-cv*.44,0),(30+cv,p(267,244)),(30+cv,0))
    put('™',p(924,948),move(mini_t,x=16,y=330),move(mini_m,x=p(409,433),y=330))
    return forms


def marks(weight=400):
    style={400:'Regular',700:'Bold'}[weight]
    data=json.loads((Path(__file__).parent/'masters'/f'{style}.json').read_text())
    return {ch:path(d) for ch,d in data['marks'].items()}
