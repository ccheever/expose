"""Grow curved strokes along their normals, keeping every point's structure.

Used once by derive_from_08.py; kept as provenance for the 09 heavy masters.

Each on-curve point moves along the contour's outward normal (the side away
from the ink), scaled separately for vertical strokes (gx) and horizontal
strokes (gy): an edge whose normal is n moves by gx*n.x² + gy*n.y². Handles
move with their point at smooth points and with their own segment's normal at
corners, so tangents stay continuous and straight segments stay straight.
Points and handles keep their order and count, so the masters interpolate.
"""
from __future__ import annotations

import math

# @ref LLP 0092#original-09-heavy-greek-diagonals-and-interface-forms — heavy curves take the stem/horizontal ratio


def _unit(v):
    L = math.hypot(*v)
    return (v[0] / L, v[1] / L) if L > 1e-9 else None


def _right(u):
    # Outer contours run counter-clockwise and counters clockwise, so the
    # right-hand normal always points away from the ink.
    return (u[1], -u[0])


def _aniso(n, gx, gy):
    return (gx * n[0], gy * n[1])


def grow(glyph, gx, gy, contours=None, weights=None, locks=None, extra=None, round_result=True):
    """Offset glyph contours in place.

    contours: contour indices to change (default all).
    weights: {(ci, i): w} scales the offset of on-curve point i and its handles.
    locks: {(ci, i): 'x' | 'y' | 'xy'} coordinates that must stay (a zone line
           or an extreme that keeps its clearance); handles on the same line follow.
    extra: {(ci, i): (dx, dy)} added to an on-curve point and its handles.
    """
    weights = weights or {}; locks = locks or {}; extra = extra or {}
    plans = []
    for ci, contour in enumerate(glyph.contours):
        if contours is not None and ci not in contours:
            continue
        pts = contour.points; n = len(pts)
        xy = [(p.x, p.y) for p in pts]
        on = [i for i, p in enumerate(pts) if p.type is not None]
        move = [None] * n

        def tangent_in(k):
            for step in range(1, n):
                q = xy[(k - step) % n]
                u = _unit((xy[k][0] - q[0], xy[k][1] - q[1]))
                if u: return u
        def tangent_out(k):
            for step in range(1, n):
                q = xy[(k + step) % n]
                u = _unit((q[0] - xy[k][0], q[1] - xy[k][1]))
                if u: return u

        for k in on:
            w = weights.get((ci, k), 1.0)
            n1, n2 = _right(tangent_in(k)), _right(tangent_out(k))
            cross = n1[0] * n2[1] - n1[1] * n2[0]
            if pts[k].smooth or abs(cross) < 0.2:
                nn = _unit((n1[0] + n2[0], n1[1] + n2[1])) or n1
                d = _aniso(nn, gx, gy)
            else:
                d1 = gx * n1[0] ** 2 + gy * n1[1] ** 2
                d2 = gx * n2[0] ** 2 + gy * n2[1] ** 2
                det = n1[0] * n2[1] - n1[1] * n2[0]
                d = ((d1 * n2[1] - d2 * n1[1]) / det, (n1[0] * d2 - n2[0] * d1) / det)
            e = extra.get((ci, k), (0, 0))
            move[k] = (d[0] * w + e[0], d[1] * w + e[1])
            # handles: the one before k belongs to the incoming segment, after k to the outgoing
            for side, h in ((-1, (k - 1) % n), (1, (k + 1) % n)):
                if pts[h].type is not None:
                    continue
                if pts[k].smooth or abs(cross) < 0.2:
                    hd = d
                else:
                    seg_n = n1 if side < 0 else n2
                    hd = _aniso(seg_n, gx, gy)
                move[h] = (hd[0] * w + e[0], hd[1] * w + e[1])
        for (lci, k), axes in locks.items():
            if lci != ci:
                continue
            for idx in (k, (k - 1) % n, (k + 1) % n):
                if move[idx] is None:
                    continue
                if idx != k and pts[idx].type is not None:
                    continue
                same_y = abs(xy[idx][1] - xy[k][1]) < 0.5
                same_x = abs(xy[idx][0] - xy[k][0]) < 0.5
                dx, dy = move[idx]
                if 'y' in axes and (idx == k or same_y): dy = 0
                if 'x' in axes and (idx == k or same_x): dx = 0
                move[idx] = (dx, dy)
        plans.append((contour, xy, move))
    for contour, xy, move in plans:
        for p, (x, y), m in zip(contour.points, xy, move):
            if m is None:
                continue
            p.x, p.y = x + m[0], y + m[1]
            if round_result:
                p.x, p.y = round(p.x), round(p.y)
