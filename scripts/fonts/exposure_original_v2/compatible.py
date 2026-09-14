"""Match master contours by corners, preserving every Bézier exactly.

Boolean cleanup can insert different smooth extrema in the two masters. Split
the intervening smooth arcs at their combined arc-length landmarks. Corners
remain paired with corners; no polygon tracing or outline approximation is used.
"""
from __future__ import annotations
import copy
import math
import pathops
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.basePen import decomposeQuadraticSegment
from fontTools.pens.areaPen import AreaPen
from fontTools.misc.bezierTools import splitCubicAtT, calcCubicArcLength
from fontTools.varLib.interpolatableHelpers import min_cost_perfect_bipartite_matching
from drawing import unite


def lerp(a,b,t): return tuple(x+(y-x)*t for x,y in zip(a,b))


def curves(outline):
    rec=RecordingPen();outline.draw(rec);result=[]
    for op,pts in rec.value:
        if op=='moveTo': current=pts[0];start=current;segments=[]
        elif op=='lineTo':
            end=pts[0]
            if math.dist(current,end)>1e-5:
                segments.append((current,lerp(current,end,1/3),lerp(current,end,2/3),end))
            current=end
        elif op=='curveTo':
            segments.append((current,*pts));current=pts[-1]
        elif op=='qCurveTo':
            for control,end in decomposeQuadraticSegment(pts):
                segments.append((current,lerp(current,control,2/3),lerp(end,control,2/3),end));current=end
        elif op=='closePath':
            if math.dist(current,start)>1e-5:
                segments.append((current,lerp(current,start,1/3),lerp(current,start,2/3),start))
            if segments: result.append(segments)
        else: raise ValueError(op)
    return result


def outline(contours):
    p=pathops.Path();pen=p.getPen()
    for contour in contours:
        pen.moveTo(contour[0][0])
        for seg in contour:pen.curveTo(*seg[1:])
        pen.closePath()
    return p


def signature(contour):
    p=outline([contour]);area=AreaPen(None);p.draw(area);x0,y0,x1,y1=p.bounds
    return (area.value, (x0+x1)/2,(y0+y1)/2,x1-x0,y1-y0)


def corners(contour,angle=.035):
    result=[]
    for i,seg in enumerate(contour):
        prev=contour[i-1];a=(prev[-1][0]-prev[-2][0],prev[-1][1]-prev[-2][1])
        b=(seg[1][0]-seg[0][0],seg[1][1]-seg[0][1])
        la,lb=math.hypot(*a),math.hypot(*b)
        if la<1e-5 or lb<1e-5: continue
        dot=max(-1,min(1,(a[0]*b[0]+a[1]*b[1])/la/lb))
        if math.acos(dot)>angle:result.append(i)
    return result


def arcs(contour,indices):
    n=len(contour)
    return [[contour[j%n] for j in range(a,b if b>a else b+n)]
            for a,b in zip(indices,indices[1:]+indices[:1])]


def lengths(arc):return [calcCubicArcLength(*seg,tolerance=.002) for seg in arc]


def split_arc(arc,landmarks):
    ls=lengths(arc);total=sum(ls);edges=[0]
    for length in ls:edges.append(edges[-1]+length/total)
    result=[]
    for j,seg in enumerate(arc):
        start,end=edges[j:j+2];cuts=[]
        for target in landmarks:
            if start+1e-5<target<end-1e-5:
                target_length=(target-start)*total;lo,hi=0.,1.
                for _ in range(26):
                    mid=(lo+hi)/2
                    partial=splitCubicAtT(*seg,mid)[0]
                    if calcCubicArcLength(*partial,tolerance=.002)<target_length:lo=mid
                    else:hi=mid
                cuts.append((lo+hi)/2)
        result.extend(splitCubicAtT(*seg,*cuts) if cuts else [seg])
    return result


def pair_arcs(a,b):
    landmarks=[]
    for arc in (a,b):
        ls=lengths(arc);total=sum(ls);acc=0
        for length in ls[:-1]:acc+=length;landmarks.append(acc/total)
    ordered=sorted(landmarks);landmarks=[]
    for t in ordered:
        if not landmarks or t-landmarks[-1]>1e-5:landmarks.append(t)
    # Closely coincident extrema are one landmark, with a deterministic snap.
    aa,bb=split_arc(a,landmarks),split_arc(b,landmarks)
    if len(aa)!=len(bb):raise ValueError(('split count',len(aa),len(bb),landmarks))
    return aa,bb


def align_contour(a,b,label):
    def normalized(contour,indices):
        x0,y0,x1,y1=outline([contour]).bounds
        return [((contour[i][0][0]-x0)/max(x1-x0,1),(contour[i][0][1]-y0)/max(y1-y0,1)) for i in indices]
    options=[]
    max_count=max(len(corners(a,.017)),len(corners(b,.017)))
    # Equal corner counts alone are insufficient (the two sides of a diagonal
    # can cross the angle threshold in different masters). Compare positions.
    for angle in (.017,.035,.07,.105,.14,.21,.28):
        ca,cb=corners(a,angle),corners(b,angle)
        if len(ca)!=len(cb):continue
        if not ca:
            ca=[min(range(len(a)),key=lambda i:(a[i][0][1],a[i][0][0]))]
            cb=[min(range(len(b)),key=lambda i:(b[i][0][1],b[i][0][0]))]
        ap,bp=normalized(a,ca),normalized(b,cb)
        costs=[sum(math.dist(x,bp[(i+k)%len(bp)])**2 for i,x in enumerate(ap))/len(ap) for k in range(len(cb))]
        shift=min(range(len(cb)),key=lambda k:costs[k])
        options.append((costs[shift]+.0001*(max_count-len(ca)),ca,cb[shift:]+cb[:shift]))
    if not options:raise ValueError((label,'unmatched corners'))
    _,ca,cb=min(options,key=lambda item:item[0])
    aa,bb=[],[]
    for ar,br in zip(arcs(a,ca),arcs(b,cb)):
        x,y=pair_arcs(ar,br);aa.extend(x);bb.extend(y)
    return aa,bb


def make_compatible(fonts):
    results=[copy.deepcopy(f) for f in fonts]
    def resolve(font,name):
        g=font[name];p=pathops.Path()
        for c in g:c.draw(p.getPen())
        return unite(p,*[resolve(font,c.baseGlyph).transform(*c.transformation) for c in g.components])
    report={};problems=[]
    for name in fonts[0].glyphOrder:
        if name=='caron.side':continue
        cs=[curves(resolve(f,name)) for f in fonts]
        if len(cs[0])!=len(cs[1]):
            problems.append((name,'contour counts',*[len(c) for c in cs]));continue
        if not cs[0]:continue
        sigs=[[signature(c) for c in contours] for contours in cs]
        costs=[[sum(((x-y)/max(abs(x),abs(y),50))**2 for x,y in zip(a,b))+(1e6 if a[0]*b[0]<0 else 0)
                for b in sigs[1]] for a in sigs[0]]
        matching,_=min_cost_perfect_bipartite_matching(costs)
        pairs=[]
        try:
            for i,j in enumerate(matching):pairs.append(align_contour(cs[0][i],cs[1][j],name))
        except ValueError as error:
            problems.append(error.args[0]);continue
        for k,font in enumerate(results):
            g=font[name];g.clearContours();g.clearComponents();outline([pair[k] for pair in pairs]).draw(g.getPen())
        report[name]={'contours':len(pairs),'cubic_segments':sum(len(a) for a,b in pairs)}
    if problems:raise ValueError(problems)
    for f in results:
        del f['caron.side'];f.glyphOrder=[n for n in f.glyphOrder if n!='caron.side']
    return results,report
