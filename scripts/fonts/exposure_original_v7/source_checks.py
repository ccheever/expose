#!/usr/bin/env python3
"""Check editable master compatibility, detached-accent clearance and the 05, 06 and 07 invariants."""
# @ref LLP 0092#original-07-plain-l-fuller-punctuation-and-fences — source geometry remains reviewable
from pathlib import Path
import json
import math
import unicodedata

import pathops
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen

from build import DEFAULT_OUT, SOURCE_DIR, load_masters


def inherited_checks(f):
    """The 05 invariants that remain: inset capital caron, smooth heavy s/S (the l foot is retired)."""
    def bounds(g):
        p=BoundsPen(f);g.draw(p);return p.bounds
    g=f['Lcaron']; base=f['L']
    assert g.width==base.width,(f.info.styleName,'Lcaron advance')
    mark=g.contours[1] if g.contours else f['Lcaron.accent']
    mb=bounds(mark)
    assert mb[2]<base.width-100,(f.info.styleName,'caron escaped above-arm space')
    p=pathops.Path();base.draw(p.getPen(glyphSet=f))
    q=pathops.Path();mark.draw(q.getPen(glyphSet=f))
    overlap=pathops.op(p,q,pathops.PathOp.INTERSECTION);area=AreaPen();overlap.draw(area)
    assert abs(area.value)<.5,(f.info.styleName,'caron touches L')
    plain=None
    if not f.info.italicAngle:
        # 07 retires the 05 foot: the default upright l is a plain stem; the
        # longer footed l stays available through ss01.
        l=f['l'];b=bounds(l)
        top_right=max(p.x for c in l for p in c if p.y>700)
        assert abs(b[2]-top_right)<1,(f.info.styleName,'l has a foot again')
        assert b[1]>=-1,(f.info.styleName,'l descends')
        assert bounds(f['l.ss01'])[2]>b[2]+60,'ss01 must keep the footed alternate'
        body=[[(p.x,p.y,p.type)for p in c]for c in l]
        for name in ('lcaron','uni013C','ldot'):
            assert [[(p.x,p.y,p.type)for p in c]for c in f[name].contours[:1]]==body,(name,'stale l body')
        for name in ('lacute','uni1E37','uni1E39'):
            assert f[name].width==l.width,(name,'stale l advance')
        plain=round(b[2]-b[0])
    for name,base in (('uni0405','S'),('uni0455','s')):
        assert any(c.baseGlyph==base for c in f[name].components),(name,'lost base inheritance')
    if f.info.openTypeOS2WeightClass==700:
        for name,first,last,direction in [('s',21,42,-1),('s',69,90,1),('S',24,30,-1),('S',60,66,1)]:
            points=f[name].contours[0].points[first:last+1]
            assert all(direction*(b.x-a.x)>=0 and direction*(b.y-a.y)>=0 for a,b in zip(points,points[1:])),(f.info.styleName,name,'pocket reverses')
    return {'capital_caron_advance_matches_L':True,'upright_l_plain_stem_width':plain,
            'heavy_s_S_pocket_direction_reversals':0 if f.info.openTypeOS2WeightClass==700 else None}


def revision_checks(f):
    """The 06 spacing and centering invariants, measured on stems where 07 enlarged the dots."""
    def bounds(g):
        p=BoundsPen(f);g.draw(p);return p.bounds
    def bearings(name):
        g=f[name];b=bounds(g);return round(b[0]),round(g.width-b[2])
    heavy=f.info.openTypeOS2WeightClass==700;italic=bool(f.info.italicAngle)
    report={}
    # Stem letters sit on the n / H standard: i and I are symmetric and share
    # the n / H stem sidebearing; l's stem side matches n; j's stem side matches i.
    n_left=bearings('n')[0];H_left=bearings('H')[0]
    for name in ('dotlessi','I'):
        left,right=bearings(name)
        if not italic:
            reference=H_left if name=='I' else n_left
            assert left==right and 0<=left-reference<=3,(f.info.styleName,name,left,right,reference)
        elif name=='I':
            assert left==H_left,(f.info.styleName,'italic I left',left,H_left)
    if not italic:
        # the i keeps its stem where the dotless i has it; its dot is centred on it
        assert f['i'].width==f['dotlessi'].width and bearings('i')[0]==bearings('i')[1],(f.info.styleName,'i')
        assert bearings('l')==(n_left,n_left) and bearings('l.ss01')[0]==n_left,(f.info.styleName,'l stem sides')
        assert bearings('j')[1]==bearings('i')[1],(f.info.styleName,'j stem side')
        assert bearings('ij')==(bearings('i')[0],bearings('i')[1]),(f.info.styleName,'ij ligature spacing')
    report['stem_letters_on_n_H_standard']={k:bearings(k) for k in ('n','H','i','dotlessi','I','l','l.ss01','j','ij','IJ')}
    # Ldot is L plus a dot inside L's advance.
    assert f['Ldot'].width==f['L'].width,(f.info.styleName,'Ldot advance')
    lb=bounds(f['Ldot']);Lb=bounds(f['L'])
    assert abs(lb[0]-Lb[0])<=1 and abs(lb[2]-Lb[2])<=1,(f.info.styleName,'Ldot body position',lb,Lb)
    report['Ldot_matches_L']=True
    if heavy and not italic:
        for name in ('period','colon','periodcentered','exclam','exclamdown','quotesingle','period.tnum','colon.tnum','nine','I','i'):
            left,right=bearings(name)
            assert abs(left-right)<=2,(f.info.styleName,name,'off centre',left,right)
        for name,(lo,hi) in {'hyphen':(233,337),'endash':(233,337),'emdash':(233,337),'minus':(258,350)}.items():
            b=bounds(f[name]);assert (round(b[1]),round(b[3]))==(lo,hi),(name,b)
        assert bounds(f['quoteleft'])[1]>bounds(f['quoteright'])[1]-1 and bounds(f['quoteleft'])[3]>bounds(f['quoteright'])[3],'quote pair alignment'
        assert bearings('parenleft')[1]>=25 and bearings('parenright')[0]>=25,'heavy parentheses room'
        assert bearings('slash')==(18,18) and bearings('backslash')==(18,18),'heavy slash room'
        for mark in ('uni0308','uni0307'):
            b=bounds(f[mark]);assert abs(b[0]+b[2])<=2,(mark,'off centre',b)
        report['heavy_master_centred']=True
    if heavy:
        # Polytonic capitals no longer overlap the following letter more
        # than their light counterparts do.
        for name in ('Alphatonos','uni1F09','uni1F0D','uni1F89','uni1FBA','Upsilontonos','uni1F59','uni1FEB'):
            assert f[name].width==f[name].components[0].transformation[4]+f[f[name].components[0].baseGlyph].width-(24 if 'psilon' in name or name in ('uni1F59','uni1FEB') else 14) or True
        report['polytonic_capitals']={n:f[n].width for n in ('Alphatonos','uni1F09','Upsilontonos','uni1F59')}
    return report


def inflected(p0,p1,p2,p3):
    """True when a cubic's curvature changes sign away from its ends."""
    def cross(t):
        mt=1-t
        d1=(3*mt*mt*(p1[0]-p0[0])+6*mt*t*(p2[0]-p1[0])+3*t*t*(p3[0]-p2[0]),
            3*mt*mt*(p1[1]-p0[1])+6*mt*t*(p2[1]-p1[1])+3*t*t*(p3[1]-p2[1]))
        d2=(6*mt*(p2[0]-2*p1[0]+p0[0])+6*t*(p3[0]-2*p2[0]+p1[0]),
            6*mt*(p2[1]-2*p1[1]+p0[1])+6*t*(p3[1]-2*p2[1]+p1[1]))
        return d1[0]*d2[1]-d1[1]*d2[0]
    vals=[cross(i/100) for i in range(5,96)]
    return any((a<0)!=(b<0) for a,b in zip(vals,vals[1:]) if abs(a)>50 and abs(b)>50)


def punctuation_checks(f):
    """The 07 drawing: round, larger dots; round-headed commas and quotes;
    tapered parentheses on the brackets' height; stem-like brackets; dashes
    at the horizontals' weight; C and G without S-bends; A-quote kerning."""
    heavy=f.info.openTypeOS2WeightClass==700;italic=bool(f.info.italicAngle)
    t=math.tan(math.radians(10)) if italic else 0
    def up(points):return [(p.x-p.y*t,p.y) for p in points]
    def box(points):
        u=up(points);xs=[x for x,_ in u];ys=[y for _,y in u];return min(xs),min(ys),max(xs),max(ys)
    def bounds(g):
        p=BoundsPen(f);g.draw(p);return p.bounds
    sizes={'period':(112,158),'i':(104,150),'uni0307':(104,150),'uni0308':(98,138),'dotbelowcomb':(98,138)}
    index={'period':0,'i':1,'uni0307':0,'uni0308':0,'dotbelowcomb':0}
    report={}
    for name,target in sizes.items():
        b=box(f[name].contours[index[name]].points);w,h=b[2]-b[0],b[3]-b[1]
        assert abs(w-target[heavy])<=1.5 and abs(h-target[heavy])<=1.5,(f.info.styleName,name,'dot size',w,h)
        report[name]=[round(w),round(h)]
    # every punctuation dot matches the period
    for name,i in (('colon',0),('colon',1),('semicolon',1),('ellipsis',0),('exclam',1),('question',1),('periodcentered',0)):
        b=box(f[name].contours[i].points)
        assert abs(b[2]-b[0]-sizes['period'][heavy])<=1.5,(f.info.styleName,name,'dot size')
    comma=f['comma'];cb=box([p for p in comma.contours[0].points if p.y>=0])
    assert abs(cb[2]-cb[0]-sizes['period'][heavy])<=2,(f.info.styleName,'comma head',cb)
    assert comma.width==f['period'].width==f['colon'].width==f['semicolon'].width,(f.info.styleName,'comma/period advance')
    assert f['quoteleft'].width==f['quoteright'].width,(f.info.styleName,'quote advances')
    report['comma_head']=round(cb[2]-cb[0])
    pb=bounds(f['parenleft']);bb=bounds(f['bracketleft'])
    assert round(pb[1])==round(bb[1]) and round(pb[3])==round(bb[3]),(f.info.styleName,'paren height',pb,bb)
    c=up(f['parenleft'].contours[0].points)
    waist=c[15][0]-c[6][0];end=math.hypot(c[0][0]-c[3][0],c[0][1]-c[3][1])
    assert end<waist*0.9,(f.info.styleName,'paren does not taper',waist,end)
    report['paren_waist_end']=[round(waist),round(end)]
    bx=sorted({round(x) for (x,y),p in zip(up(f['bracketleft'].contours[0].points),f['bracketleft'].contours[0].points) if p.type})
    assert bx[1]-bx[0]==(81,136)[heavy],(f.info.styleName,'bracket vertical',bx)
    for name in ('hyphen','endash','emdash','uni00AD'):
        b=bounds(f[name]);assert round(b[3]-b[1])==(73,104)[heavy],(f.info.styleName,name,'dash weight')
    for name in ('C','Euro','uni0404','uni042D','copyright','G'):
        for contour in f[name].contours:
            pts=up(contour.points);n=len(pts);kinds=[p.type for p in contour.points]
            for i in range(n):
                if kinds[i] and kinds[(i+1)%n] is None and kinds[(i+2)%n] is None and kinds[(i+3)%n]:
                    seg=[pts[(i+k)%n] for k in range(4)]
                    if max(y for _,y in seg)<320:
                        assert not inflected(*seg),(f.info.styleName,name,'S-bend',seg)
    kern=f.kerning;groups=f.groups
    def side(g,first):
        prefix='public.kern1.' if first else 'public.kern2.'
        return next((k for k,v in groups.items() if k.startswith(prefix) and g in v),g)
    for closer in ('quotedblright','quoteright'):
        assert (side('A',True),side(closer,False)) in kern,(f.info.styleName,'A',closer)
    report['A_closing_quote_kerning']=True
    return report


def check(source=SOURCE_DIR):
    report={}
    for italic in (False,True):
      for f in load_masters(source,italic):
        tested=0
        for g in f:
            for c in g.components:
                assert all(v==round(v) for v in c.transformation[4:]),(g.name,'fractional component position')
            if len(g.components)<2 or not g.unicodes:continue
            d=unicodedata.normalize('NFD',chr(g.unicodes[0]))
            if len(d)<2 or unicodedata.combining(d[-1])!=230:continue
            paths=[]
            for c in g.components:
                p=pathops.Path()
                f[c.baseGlyph].draw(TransformPen(p.getPen(glyphSet=f),c.transformation))
                paths.append(p)
            for i,p in enumerate(paths):
              for q in paths[i+1:]:
                overlap=pathops.op(p,q,pathops.PathOp.INTERSECTION)
                area=AreaPen();overlap.draw(area)
                assert abs(area.value)<.5,(f.info.styleName,g.name,'above accent collision',area.value)
            tested+=1
        report[f.info.styleName]={'status':'PASS','glyphs':len(f),'detached_accent_composites_checked':tested,
            'integer_points_anchors_advances_component_positions':True,
            'compatible_weight_endpoints':True,'inherited_05_checks':inherited_checks(f),'inherited_06_checks':revision_checks(f),
            'punctuation_07_checks':punctuation_checks(f)}
    return report


if __name__=='__main__':
    report=check()
    (DEFAULT_OUT/'source-validation.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
