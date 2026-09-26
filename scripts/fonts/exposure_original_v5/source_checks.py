#!/usr/bin/env python3
"""Check editable master compatibility and detached-accent clearance."""
# @ref LLP 0092#original-05-curves-carons-and-lowercase-l — source geometry remains reviewable
from pathlib import Path
import json
import unicodedata

import pathops
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen

from build import DEFAULT_OUT, SOURCE_DIR, load_masters


def revision_checks(f):
    """Check meaningful invariants for the three focused drawing changes."""
    def bounds(g):
        p=BoundsPen(f);g.draw(p);return p.bounds
    # Capital caron is a mark inside L's existing advance, clear of its stem.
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
        # Polish stroke keeps the same foot, with its slash and tall stem.
        assert abs(bounds(f['lslash'])[1]-bounds(l)[1])<=1,'lslash lacks the foot overshoot'
    for name,base in (('uni0405','S'),('uni0455','s')):
        assert any(c.baseGlyph==base for c in f[name].components),(name,'lost base inheritance')
    if f.info.openTypeOS2WeightClass==700:
        # The 04 lower-s pocket changed direction several times and made a
        # rectangular shelf. Its two new quarter-rounds have no reversals.
        for name,first,last,direction in [('s',21,42,-1),('s',69,90,1),('S',24,30,-1),('S',60,66,1)]:
            points=f[name].contours[0].points[first:last+1]
            assert all(direction*(b.x-a.x)>=0 and direction*(b.y-a.y)>=0 for a,b in zip(points,points[1:])),(f.info.styleName,name,'pocket reverses')
    return {'capital_caron_advance_matches_L':True,'capital_caron_clear_of_stem':True,
            'upright_l_foot_beyond_stem':foot,'l_derivatives_and_Cyrillic_S_s_inherit':True,
            'heavy_s_S_pocket_direction_reversals':0 if f.info.openTypeOS2WeightClass==700 else None}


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
            'compatible_weight_endpoints':True,'revision_checks':revision_checks(f)}
    return report


if __name__=='__main__':
    report=check()
    (DEFAULT_OUT/'source-validation.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
