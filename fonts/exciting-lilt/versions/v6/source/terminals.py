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


def _param_at_length(points,target,from_end=False):
    """Bisection for the parameter whose arc length from the chosen end is target."""
    total=length(points)
    if target>=total*.9: return .1 if from_end else .9
    lo,hi=0.,1.
    for _ in range(30):
        mid=(lo+hi)/2
        piece=portion(points,mid,1) if from_end else portion(points,0,mid)
        if (length(piece)<target)==(not from_end): lo=mid
        else: hi=mid
    return (lo+hi)/2


# @ref LLP 0159#lilt-v5-curved-ends-punctuation-and-capital-rhythm — long flares for curved exits
def flare(path,cuts,radius=7,crown=2.5):
    """cuts = [(A, B, spread_at_A, spread_at_B), ...] on straight authored cuts.

    Curved exits cannot take the upright terminal: trimming a curving stroke
    and re-entering along its tangent leaves a barb on the concave side. Here
    the cut's corners slide outward along the cut and the adjoining curves keep
    their own far ends and handles, so the swell is spread over the whole
    approach curve. The face gets the uprights' shallow crown and small round
    corners. Nothing is selected by angle; every cut is named in build.py.
    """
    specs={frozenset((a,b)):(a,b,fa,fb) for a,b,fa,fb in cuts}
    found=set();recording=RecordingPen();path.draw(recording)
    contours=[];segments=[];cursor=None;start=None
    for op,points in recording.value:
        if op=='moveTo':
            start=cursor=points[0];segments=[]
        elif op in ('lineTo','curveTo','qCurveTo'):
            segments.append([cursor,*points]);cursor=points[-1]
        elif op=='closePath':
            if cursor!=start: segments.append([cursor,start])
            contours.append(segments)
        else: raise ValueError(op)
    output=pathops.Path();pen=output.getPen()
    for segments in contours:
        segments=[list(s) for s in segments]
        plan={}
        for i,pts in enumerate(segments):
            key=frozenset((pts[0],pts[-1]))
            if len(pts)!=2 or key not in specs: continue
            assert key not in found,('repeated cut',key)
            found.add(key)
            a,b,fa,fb=specs[key]
            s,e=pts[0],pts[1]
            fs,fe=(fa,fb) if s==a else (fb,fa)
            u=unit(sub(e,s))
            s2=sub(s,mul(u,fs));e2=add(e,mul(u,fe))
            prev=segments[i-1];nxt=segments[(i+1)%len(segments)]
            ds=sub(s2,s);de=sub(e2,e)
            if len(prev)==4: prev[2]=add(prev[2],ds)
            prev[-1]=s2
            if len(nxt)==4: nxt[1]=add(nxt[1],de)
            nxt[0]=e2
            segments[i]=[s2,e2]
            plan[i]=u
        commands=[]
        n=len(segments)
        # Trim neighbours for round corners after every endpoint has moved.
        trimmed=[list(s) for s in segments]
        for i,u in plan.items():
            p,q=(i-1)%n,(i+1)%n
            tp=_param_at_length(trimmed[p],radius,from_end=True)
            tq=_param_at_length(trimmed[q],radius)
            trimmed[p]=portion(trimmed[p],0,tp) if len(trimmed[p])>2 else [trimmed[p][0],add(trimmed[p][0],mul(sub(trimmed[p][1],trimmed[p][0]),tp))]
            trimmed[q]=portion(trimmed[q],tq,1) if len(trimmed[q])>2 else [add(trimmed[q][0],mul(sub(trimmed[q][1],trimmed[q][0]),tq)),trimmed[q][1]]
        for i,pts in enumerate(trimmed):
            if i not in plan:
                commands.append((['','','lineTo','qCurveTo','curveTo'][len(pts)],tuple(pts[1:])))
                continue
            u=plan[i];s2,e2=segments[i]
            before=trimmed[(i-1)%n];after=trimmed[(i+1)%n]
            p0=before[-1];q0=after[0]
            tin=unit(sub(before[-1],before[-2]));tout=unit(sub(after[1],after[0]))
            normal=(-u[1],u[0])
            body=add(sub(before[0],s2),sub(after[-1],e2))
            if normal[0]*body[0]+normal[1]*body[1]>0: normal=mul(normal,-1)
            c0=add(s2,mul(u,radius));c1=sub(e2,mul(u,radius))
            span=math.dist(c0,c1)
            k=.5523
            commands.extend([
                ('curveTo',(add(p0,mul(tin,radius*k)),sub(c0,mul(u,radius*k)),c0)),
                ('curveTo',(add(add(c0,mul(u,span/3)),mul(normal,crown*4/3)),
                            add(sub(c1,mul(u,span/3)),mul(normal,crown*4/3)),c1)),
                ('curveTo',(add(c1,mul(u,radius*k)),sub(q0,mul(tout,radius*k)),q0)),
            ])
        pen.moveTo(commands[-1][1][-1])
        for op,pts in commands: getattr(pen,op)(*pts)
        pen.closePath()
    assert found==specs.keys(),('missing authored cuts',specs.keys()-found)
    return output
