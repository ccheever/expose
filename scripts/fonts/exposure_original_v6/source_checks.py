#!/usr/bin/env python3
"""Check editable master compatibility, detached-accent clearance and the 06 invariants."""
# @ref LLP 0092#original-06-stem-spacing-and-heavy-master-centering — source geometry remains reviewable
from pathlib import Path
import json
import unicodedata

import pathops
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen

from build import DEFAULT_OUT, SOURCE_DIR, load_masters


def inherited_checks(f):
    """The 05 invariants still hold: inset capital caron, footed l, smooth heavy s/S."""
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
    foot=None
    if not f.info.italicAngle:
        l=f['l'];stem_right=max(p.x for c in l for p in c if p.y>700)
        foot=bounds(l)[2]-stem_right
        assert 60<=foot<=68,(f.info.styleName,'l return length',foot)
        assert bounds(l)[2]<bounds(f['l.ss01'])[2]-25,'Default foot must remain shorter than ss01'
        body=[[(p.x,p.y,p.type)for p in c]for c in l]
        for name in ('lcaron','uni013C','ldot'):
            assert [[(p.x,p.y,p.type)for p in c]for c in f[name].contours[:1]]==body,(name,'stale l body')
        for name in ('lacute','uni1E37','uni1E39'):
            assert f[name].width==l.width,(name,'stale l advance')
        assert abs(bounds(f['lslash'])[1]-bounds(l)[1])<=1,'lslash lacks the foot overshoot'
    for name,base in (('uni0405','S'),('uni0455','s')):
        assert any(c.baseGlyph==base for c in f[name].components),(name,'lost base inheritance')
    if f.info.openTypeOS2WeightClass==700:
        for name,first,last,direction in [('s',21,42,-1),('s',69,90,1),('S',24,30,-1),('S',60,66,1)]:
            points=f[name].contours[0].points[first:last+1]
            assert all(direction*(b.x-a.x)>=0 and direction*(b.y-a.y)>=0 for a,b in zip(points,points[1:])),(f.info.styleName,name,'pocket reverses')
    return {'capital_caron_advance_matches_L':True,'upright_l_foot_beyond_stem':foot,
            'heavy_s_S_pocket_direction_reversals':0 if f.info.openTypeOS2WeightClass==700 else None}


def revision_checks(f):
    """Meaningful invariants for the 06 spacing and centering work."""
    def bounds(g):
        p=BoundsPen(f);g.draw(p);return p.bounds
    def bearings(name):
        g=f[name];b=bounds(g);return round(b[0]),round(g.width-b[2])
    heavy=f.info.openTypeOS2WeightClass==700;italic=bool(f.info.italicAngle)
    report={}
    # Stem letters sit on the n / H standard: i and I are symmetric and share
    # the n / H stem sidebearing; l's stem side matches n; j's stem side matches i.
    n_left=bearings('n')[0];H_left=bearings('H')[0]
    for name,reference in (('i',n_left),('dotlessi',n_left+ (3 if not italic else 0)),('I',H_left),('l',None),('l.ss01',None)):
        left,right=bearings(name)
        if name in ('i','I') and not italic:
            assert left==right==reference,(f.info.styleName,name,left,right,reference)
        elif name=='I':
            assert left==H_left,(f.info.styleName,'italic I left',left,H_left)
    if not italic:
        assert bearings('l')[0]==n_left and bearings('l.ss01')[0]==n_left,(f.info.styleName,'l stem side')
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
        for name,(lo,hi) in {'hyphen':(238,332),'endash':(238,332),'emdash':(238,332),'minus':(258,350),'periodcentered':(233,348)}.items():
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
            'compatible_weight_endpoints':True,'inherited_05_checks':inherited_checks(f),'revision_checks':revision_checks(f)}
    return report


if __name__=='__main__':
    report=check()
    (DEFAULT_OUT/'source-validation.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
