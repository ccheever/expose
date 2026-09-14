"""Finish explicitly selected free cuts in Lilt's original coordinate outlines."""
# @ref LLP 0159#lilt-v4-terminal-and-colour-review — fit every free end to its stroke
from __future__ import annotations

import math

from fontTools.pens.recordingPen import RecordingPen
import pathops


def add(a,b):
    return (a[0]+b[0],a[1]+b[1])


def sub(a,b):
    return (a[0]-b[0],a[1]-b[1])


def mul(a,s):
    return (a[0]*s,a[1]*s)


def unit(a):
    return mul(a,1/math.hypot(*a))


def split(points,t):
    rows=[points]
    while len(rows[-1])>1:
        rows.append([add(mul(a,1-t),mul(b,t)) for a,b in zip(rows[-1],rows[-1][1:])])
    return [r[0] for r in rows],[r[-1] for r in rows[::-1]]


def portion(points,lo,hi):
    if hi<1: points=split(points,hi)[0]
    if lo>0: points=split(points,lo/hi)[1]
    return points


def length(points):
    sampled=[split(points,i/32)[0][-1] for i in range(33)]
    return sum(math.dist(a,b) for a,b in zip(sampled,sampled[1:]))


def finish(path,ends):
    """ends = [(A, B, depth, spread_at_A, spread_at_B), ...].

    Coordinates name the authored cut, even if union reverses its direction.
    Neighbouring curves are trimmed with de Casteljau and retain their tangents.
    Each side of a cut gets an explicit spread; top/baseline arms can swell
    inward without moving the alignment line. This never selects edges by angle.
    """
    specs={frozenset((a,b)):(a,b,depth,fa,fb) for a,b,depth,fa,fb in ends}
    found=set();recording=RecordingPen();path.draw(recording)
    contours=[];segments=[];cursor=None;start=None
    for op,points in recording.value:
        if op=='moveTo':
            start=cursor=points[0];segments=[]
        elif op in ('lineTo','curveTo','qCurveTo'):
            assert all(p is not None for p in points),op
            segments.append([cursor,*points]);cursor=points[-1]
        elif op=='closePath':
            if cursor!=start: segments.append([cursor,start])
            contours.append(segments)
        else: raise ValueError(op)
    output=pathops.Path();pen=output.getPen()
    for segments in contours:
        intervals=[[0.,1.] for _ in segments];cuts={}
        for i,pts in enumerate(segments):
            key=frozenset((pts[0],pts[-1]))
            if len(pts)!=2 or key not in specs: continue
            assert key not in found,('repeated cut',key)
            found.add(key)
            a,b,depth,fa,fb=specs[key]
            if pts[0]!=a: a,b,fa,fb=b,a,fb,fa
            prev,next_=(i-1)%len(segments),(i+1)%len(segments)
            intervals[prev][1]=1-min(.45,depth/length(segments[prev]))
            intervals[next_][0]=min(.45,depth/length(segments[next_]))
            cuts[i]=(a,b,depth,fa,fb)
        trimmed=[portion(pts,*interval) for pts,interval in zip(segments,intervals)]
        commands=[]
        for i,pts in enumerate(trimmed):
            if i not in cuts:
                commands.append((['','', 'lineTo','qCurveTo','curveTo'][len(pts)],tuple(pts[1:])))
                continue
            a,b,depth,fa,fb=cuts[i]
            prev,next_=trimmed[i-1],trimmed[(i+1)%len(trimmed)]
            p,q=prev[-1],next_[0]
            incoming=unit(sub(prev[-1],prev[-2]))
            outgoing=unit(sub(next_[1],next_[0]))
            edge=unit(sub(b,a));normal=(-edge[1],edge[0])
            interior=add(sub(p,a),sub(q,b))
            if sum(x*y for x,y in zip(normal,interior))<0: normal=mul(normal,-1)
            # Three-unit crown and small round corners share the upright's cut.
            af=add(sub(a,mul(edge,fa)),mul(normal,6))
            ae=add(sub(a,mul(edge,fa-3)),mul(normal,3))
            be=add(add(b,mul(edge,fb-3)),mul(normal,3))
            bf=add(add(b,mul(edge,fb)),mul(normal,6))
            span=math.dist(ae,be)
            commands.extend([
                ('curveTo',(add(p,mul(incoming,math.dist(p,a)*.5)),sub(af,mul(incoming,14)),af)),
                ('curveTo',(add(af,mul(incoming,3)),sub(ae,mul(edge,3)),ae)),
                ('curveTo',(sub(add(ae,mul(edge,span/3)),mul(normal,4)),
                            sub(sub(be,mul(edge,span/3)),mul(normal,4)),be)),
                ('curveTo',(add(be,mul(edge,3)),sub(bf,mul(outgoing,3)),bf)),
                ('curveTo',(add(bf,mul(outgoing,14)),sub(q,mul(outgoing,math.dist(q,b)*.5)),q)),
            ])
        pen.moveTo(commands[-1][1][-1])
        for op,pts in commands: getattr(pen,op)(*pts)
        pen.closePath()
    assert found==specs.keys(),('missing authored cuts',specs.keys()-found)
    return output
