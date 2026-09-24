"""Move straight edges of a UFO glyph outward along their normals.

Used once by derive_from_03.py; kept as provenance for the 04 masters.

Each moved edge keeps its direction; its endpoints are re-intersected with
the neighbouring segment lines (moved or not), so joins stay exact. Curved
neighbours are translated with their adjacent handle, keeping tangents.
Point structure is untouched, so interpolation compatibility is preserved.
"""
from __future__ import annotations

import math

from fontTools.pens.pointInsidePen import PointInsidePen

# @ref LLP 0092#original-04-heavy-master-and-spacing-corrections — widen strokes, keep point structure


def _xy(p):
    return (p.x, p.y)


def on_indices(contour):
    return [i for i, p in enumerate(contour.points) if p.type is not None]


def segments(contour):
    on = on_indices(contour)
    n = len(contour.points)
    segs = []
    for k, i in enumerate(on):
        j = on[(k + 1) % len(on)]
        handles = [(i + t) % n for t in range(1, (j - i) % n)]
        segs.append((i, j, handles))
    return segs


def is_straight(contour, seg, tol=2.0):
    i, j, handles = seg
    a, b = contour.points[i], contour.points[j]
    L = math.hypot(b.x - a.x, b.y - a.y)
    if L < 1e-6:
        return False
    for h in handles:
        h = contour.points[h]
        d = abs((b.x - a.x) * (a.y - h.y) - (a.x - h.x) * (b.y - a.y)) / L
        if d > tol:
            return False
    return True


def intersect(p, u, q, v):
    """Intersection of p + s*u and q + t*v, or None if nearly parallel."""
    det = u[0] * (-v[1]) - u[1] * (-v[0])
    if abs(det) < 1e-6:
        return None
    dx, dy = q[0] - p[0], q[1] - p[1]
    s = (dx * (-v[1]) - dy * (-v[0])) / det
    return (p[0] + s * u[0], p[1] + s * u[1])


def outward_normal(glyph, glyphset, a, b):
    ux, uy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(ux, uy)
    ux, uy = ux / L, uy / L
    nx, ny = -uy, ux
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    pen = PointInsidePen(glyphset, (mx + 3 * nx, my + 3 * ny))
    glyph.draw(pen)
    if pen.getResult():
        nx, ny = -nx, -ny
    return (ux, uy), (nx, ny)


def shift_edges(glyph, moves, glyphset=None, round_result=True):
    """moves: {(contour_index, i, j): delta_outward_units}. i, j are on-curve indices."""
    by_contour = {}
    for (ci, i, j), d in moves.items():
        by_contour.setdefault(ci, {})[(i, j)] = d
    # A moved edge carries any straight, collinear continuation with it (short
    # compatibility segments that are really the same stroke side).
    for ci, edge_moves in by_contour.items():
        c = glyph.contours[ci]
        segs = segments(c)
        idx = {(s[0], s[1]): n for n, s in enumerate(segs)}
        def direction(s):
            a, b = c.points[s[0]], c.points[s[1]]
            return math.atan2(b.y - a.y, b.x - a.x)
        for (i, j), d in list(edge_moves.items()):
            n0 = idx[(i, j)] if (i, j) in idx else idx[(j, i)]
            base = direction(segs[n0])
            for step in (1, -1):
                n = n0
                while True:
                    n = (n + step) % len(segs)
                    s = segs[n]
                    if (s[0], s[1]) in edge_moves or not is_straight(c, s):
                        break
                    diff = abs((direction(s) - base + math.pi) % (2 * math.pi) - math.pi)
                    if diff > math.radians(4):
                        break
                    edge_moves[(s[0], s[1])] = d
    # Compute everything from the original geometry first.
    plans = []
    for ci, edge_moves in by_contour.items():
        c = glyph.contours[ci]
        segs = segments(c)
        seg_by_end = {}
        seg_by_start = {}
        for s in segs:
            seg_by_start[s[0]] = s
            seg_by_end[s[1]] = s
        orig = [(p.x, p.y) for p in c.points]
        shifted = {}
        for s in segs:
            key = (s[0], s[1])
            rkey = (s[1], s[0])
            if key in edge_moves or rkey in edge_moves:
                d = edge_moves.get(key, edge_moves.get(rkey))
                assert is_straight(c, s), (glyph.name, ci, key, "not straight")
                a, b = orig[s[0]], orig[s[1]]
                u, n = outward_normal(glyph, glyphset, a, b)
                shifted[(s[0], s[1])] = ((a[0] + d * n[0], a[1] + d * n[1]), u, (d * n[0], d * n[1]))
        found = {k for k in shifted} | {(k[1], k[0]) for k in shifted}
        missing = [k for k in edge_moves if k not in found]
        assert not missing, (glyph.name, ci, "edges are not segments", missing)
        new = list(orig)
        for k in on_indices(c):
            sp, sn = seg_by_end[k], seg_by_start[k]
            mp, mn = shifted.get((sp[0], sp[1])), shifted.get((sn[0], sn[1]))
            if not mp and not mn:
                continue

            def line(seg, moved):
                if moved:
                    return moved[0], moved[1]
                if is_straight(c, seg):
                    a, b = orig[seg[0]], orig[seg[1]]
                    L = math.hypot(b[0] - a[0], b[1] - a[1])
                    return a, ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
                return None

            lp, ln = line(sp, mp), line(sn, mn)
            pt = None
            if lp and ln and abs(lp[1][0] * ln[1][1] - lp[1][1] * ln[1][0]) > 0.17:
                pt = intersect(lp[0], lp[1], ln[0], ln[1])
            elif lp and ln:
                # nearly parallel neighbour: treat like a curve (translate)
                if not mp: lp = None
                if not mn: ln = None
            if pt is None:
                off = (mp or mn)[2]
                pt = (orig[k][0] + off[0], orig[k][1] + off[1])
                # carry the curved neighbour's adjacent handle with the point
                if not lp and sp[2]:
                    h = sp[2][-1]
                    new[h] = (orig[h][0] + off[0], orig[h][1] + off[1])
                if not ln and sn[2]:
                    h = sn[2][0]
                    new[h] = (orig[h][0] + off[0], orig[h][1] + off[1])
            new[k] = pt
        # straight segments: keep handle fractions along the new chord
        for s in segs:
            if not s[2] or not is_straight(c, s):
                continue
            a, b = orig[s[0]], orig[s[1]]
            na, nb = new[s[0]], new[s[1]]
            L2 = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2
            for h in s[2]:
                t = ((orig[h][0] - a[0]) * (b[0] - a[0]) + (orig[h][1] - a[1]) * (b[1] - a[1])) / L2
                new[h] = (na[0] + t * (nb[0] - na[0]), na[1] + t * (nb[1] - na[1]))
        plans.append((c, new))
    for c, new in plans:
        for p, (x, y) in zip(c.points, new):
            p.x, p.y = (round(x), round(y)) if round_result else (x, y)


def width_between(glyph, e1, e2):
    c1, i1, j1 = e1
    c2, i2, j2 = e2
    A, B = glyph.contours[c1].points[i1], glyph.contours[c1].points[j1]
    C, D = glyph.contours[c2].points[i2], glyph.contours[c2].points[j2]
    L = math.hypot(B.x - A.x, B.y - A.y)
    nx, ny = -(B.y - A.y) / L, (B.x - A.x) / L
    return (abs((C.x - A.x) * nx + (C.y - A.y) * ny) + abs((D.x - A.x) * nx + (D.y - A.y) * ny)) / 2
