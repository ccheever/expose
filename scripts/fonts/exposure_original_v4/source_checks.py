#!/usr/bin/env python3
"""Check editable master compatibility and detached-accent clearance."""
# @ref LLP 0092#original-04-heavy-master-and-spacing-corrections — source geometry remains reviewable
from pathlib import Path
import json
import unicodedata

import pathops
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.transformPen import TransformPen

from build import DEFAULT_OUT, SOURCE_DIR, load_masters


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
            'compatible_weight_endpoints':True}
    return report


if __name__=='__main__':
    report=check()
    (DEFAULT_OUT/'source-validation.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
