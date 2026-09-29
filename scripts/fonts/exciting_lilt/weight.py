"""Heavier strokes from Lilt's drawn outlines, with its vertical zones kept.

The offset grows the ink by an ellipse with half-axes `dx` and `dy`, so stems
gain more than horizontals and the drawing keeps its contrast. Curves are
split until no piece turns more than 60 degrees, and each piece's offset is
fitted as one cubic: its ends sit exactly on the envelope (the ellipse's
support along the end normals) with the source's end tangents, and its
handle lengths are fitted by least squares to exact envelope points. Straight
edges move by the support along their normal; corners take exact miters, or
a bevel past the miter limit. Where a curve tighter than the offset would
turn inside out, the piece is dropped and its neighbours meet at their
shifted tangents. A glyph whose offset still crossed itself would be grown
instead with Skia's stroker, which pathops exposes: squeezed until the
ellipse is a circle, stroked with mitred joins, united with itself and
stretched back; no glyph in the current drawing needs it. A vertical map then
returns the baseline, x-height, cap height, ascender and descender to their
lines, so strokes grow inward from the zones rather than past them. No font
data is an input; only Lilt's own outlines pass through.
"""
# @ref LLP 0159#lilt-v10-a-heavier-bold — one offset for the whole drawing, zones restored
from __future__ import annotations

import math

import pathops

EPS = 1e-9
# The stroker's miter limit is the miter's length over the stroke width.
# Lilt's sharpest authored corner is about 47°, well inside 4 (29°).
MITER_LIMIT = 4.0


class _Collect:
    """Contours as ('L', (p0, p1)) and ('C', (p0, p1, p2, p3)); quadratics become cubics."""

    def __init__(self):
        self.contours, self.segments, self.start, self.point = [], None, None, None

    def moveTo(self, p):
        self.segments, self.start, self.point = [], tuple(p), tuple(p)

    def lineTo(self, p):
        p = tuple(p)
        if math.dist(p, self.point) > EPS:
            self.segments.append(('L', (self.point, p)))
        self.point = p

    def curveTo(self, *points):
        points = [tuple(p) for p in points]
        while len(points) > 3:
            self.curveTo(*points[:3]); points = points[3:]
        if len(points) == 2:
            self.qCurveTo(*points); return
        p1, p2, p3 = points
        self.segments.append(('C', (self.point, p1, p2, p3)))
        self.point = p3

    def qCurveTo(self, *points):
        points = [tuple(p) for p in points]
        off, end = points[:-1], points[-1]
        for i, q in enumerate(off):
            target = end if i == len(off) - 1 else ((q[0] + off[i + 1][0]) / 2, (q[1] + off[i + 1][1]) / 2)
            p0 = self.point
            c1 = (p0[0] + 2 / 3 * (q[0] - p0[0]), p0[1] + 2 / 3 * (q[1] - p0[1]))
            c2 = (target[0] + 2 / 3 * (q[0] - target[0]), target[1] + 2 / 3 * (q[1] - target[1]))
            self.segments.append(('C', (p0, c1, c2, target)))
            self.point = target

    def closePath(self):
        if self.segments is None:
            return
        if math.dist(self.point, self.start) > EPS:
            self.segments.append(('L', (self.point, self.start)))
        if self.segments:
            self.contours.append(self.segments)
        self.segments = None

    endPath = closePath

    def addComponent(self, *args):
        raise ValueError('flatten components before offsetting')


def contours(path):
    pen = _Collect()
    path.draw(pen)
    return pen.contours


def to_path(contour_list):
    path = pathops.Path()
    pen = path.getPen()
    for segments in contour_list:
        pen.moveTo(segments[0][1][0])
        for kind, points in segments:
            if kind == 'L':
                pen.lineTo(points[1])
            else:
                pen.curveTo(points[1], points[2], points[3])
        pen.closePath()
    return path


def _bez(points, t):
    p0, p1, p2, p3 = points
    u = 1 - t
    return (u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
            u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1])


def _split(points, t):
    p0, p1, p2, p3 = points
    lerp = lambda a, b: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    a, b, c = lerp(p0, p1), lerp(p1, p2), lerp(p2, p3)
    d, e = lerp(a, b), lerp(b, c)
    f = lerp(d, e)
    return (p0, a, d, f), (f, e, c, p3)


MAX_TURN = math.radians(60)
# Holes this small can only be offset artefacts: Lilt's smallest counter is
# tens of thousands of square units.
ARTEFACT_AREA = 400


def _unit(v):
    length = math.hypot(v[0], v[1])
    return (v[0] / length, v[1] / length) if length > 1e-7 else None


def _tangents(kind, points):
    if kind == 'L':
        u = _unit((points[1][0] - points[0][0], points[1][1] - points[0][1]))
        return u, u
    p0, p1, p2, p3 = points
    start = _unit((p1[0] - p0[0], p1[1] - p0[1])) or _unit((p2[0] - p0[0], p2[1] - p0[1])) or _unit((p3[0] - p0[0], p3[1] - p0[1]))
    end = _unit((p3[0] - p2[0], p3[1] - p2[1])) or _unit((p3[0] - p1[0], p3[1] - p1[1])) or _unit((p3[0] - p0[0], p3[1] - p0[1]))
    return start, end


def _angle(u, v):
    return math.acos(max(-1.0, min(1.0, u[0] * v[0] + u[1] * v[1])))


def _refine(segments):
    """Split cubics until each piece turns less than MAX_TURN."""
    out = []
    for kind, points in segments:
        if kind == 'L':
            out.append((kind, points)); continue
        stack, pieces = [(points, 0)], []
        while stack:
            piece, depth = stack.pop()
            start, end = _tangents('C', piece)
            if start is None or end is None:
                continue
            if depth < 4 and _angle(start, end) > MAX_TURN:
                first, second = _split(piece, .5)
                stack.append((second, depth + 1)); stack.append((first, depth + 1))
            else:
                pieces.append(('C', piece))
        out.extend(pieces)
    return out


def _signed_area(segments, samples=16):
    area = 0.0
    for kind, points in segments:
        pts = [points[0], points[1]] if kind == 'L' else [_bez(points, i / samples) for i in range(samples + 1)]
        for a, b in zip(pts, pts[1:]):
            area += a[0] * b[1] - b[0] * a[1]
    return area / 2


def _intersect(p, u, q, v):
    den = u[0] * v[1] - u[1] * v[0]
    if abs(den) < 1e-9:
        return None
    t = ((q[0] - p[0]) * v[1] - (q[1] - p[1]) * v[0]) / den
    return (p[0] + u[0] * t, p[1] + u[1] * t)


def _drop_collapsed(shifted, dx, dy):
    """Remove pieces that a concave curve tighter than the offset turned inside out."""
    def collapsed(seg):
        points, q = seg['source'][1], seg['p']
        old = (points[-1][0] - points[0][0], points[-1][1] - points[0][1])
        new = (q[-1][0] - q[0][0], q[-1][1] - q[0][1])
        return old[0] * new[0] + old[1] * new[1] <= 0
    for seg in shifted:
        if seg['kind'] == 'C' and not collapsed(seg):
            q0, q1, q2, q3 = seg['p']
            if (q1[0] - q0[0]) * seg['start'][0] + (q1[1] - q0[1]) * seg['start'][1] < 0:
                seg['p'][1] = q0
            if (q3[0] - q2[0]) * seg['end'][0] + (q3[1] - q2[1]) * seg['end'][1] < 0:
                seg['p'][2] = q3
    kept = list(shifted)
    for _ in range(len(shifted)):
        drop = [i for i, seg in enumerate(kept) if collapsed(seg)]
        if not drop or len(kept) - len(drop) < 2:
            break
        i = drop[0]
        previous, following = kept[i - 1], kept[(i + 1) % len(kept)]
        meet = _intersect(previous['p'][-1], previous['end'], following['p'][0], following['start'])
        if meet is None or math.dist(meet, kept[i]['p'][0]) > MITER_LIMIT * max(dx, dy):
            meet = ((previous['p'][-1][0] + following['p'][0][0]) / 2, (previous['p'][-1][1] + following['p'][0][1]) / 2)
        previous['p'][-1] = meet
        following['p'][0] = meet
        del kept[i]
    return kept


def _derivative(points, t):
    p0, p1, p2, p3 = points
    u = 1 - t
    return (3 * u * u * (p1[0] - p0[0]) + 6 * u * t * (p2[0] - p1[0]) + 3 * t * t * (p3[0] - p2[0]),
            3 * u * u * (p1[1] - p0[1]) + 6 * u * t * (p2[1] - p1[1]) + 3 * t * t * (p3[1] - p2[1]))


def _support(n, dx, dy):
    """The point of the (dx, dy) ellipse furthest along the unit normal n."""
    d = math.hypot(dx * n[0], dy * n[1])
    return (dx * dx * n[0] / d, dy * dy * n[1] / d)


def _fit_offset(points, start, end, sign, dx, dy, samples=12):
    """The offset of one cubic piece as one cubic: exact ends and tangents,
    handle lengths fitted by least squares to the exact envelope points."""
    def normal(u):
        return (u[1] * sign, -u[0] * sign)
    def edge_point(t):
        tangent = _unit(_derivative(points, t))
        if tangent is None:
            return None
        e = _support(normal(tangent), dx, dy)
        b = _bez(points, t)
        return (b[0] + e[0], b[1] + e[1])
    e0, e3 = _support(normal(start), dx, dy), _support(normal(end), dx, dy)
    q0 = (points[0][0] + e0[0], points[0][1] + e0[1])
    q3 = (points[3][0] + e3[0], points[3][1] + e3[1])
    targets = [(t, edge_point(t)) for t in ((i + .5) / samples for i in range(samples))]
    targets = [(t, q) for t, q in targets if q is not None]
    chord = math.dist(q0, q3)
    alpha = beta = chord / 3
    ts = [t for t, _ in targets]
    for _ in range(3):
        # Linear least squares for the two handle lengths at fixed parameters.
        a11 = a12 = a22 = b1 = b2 = 0.0
        for t, (qx, qy) in zip(ts, (q for _, q in targets)):
            u = 1 - t
            base = (u**3 * q0[0] + 3 * u * u * t * q0[0] + 3 * u * t * t * q3[0] + t**3 * q3[0],
                    u**3 * q0[1] + 3 * u * u * t * q0[1] + 3 * u * t * t * q3[1] + t**3 * q3[1])
            ca = (3 * u * u * t * start[0], 3 * u * u * t * start[1])
            cb = (-3 * u * t * t * end[0], -3 * u * t * t * end[1])
            rx, ry = qx - base[0], qy - base[1]
            a11 += ca[0] * ca[0] + ca[1] * ca[1]; a12 += ca[0] * cb[0] + ca[1] * cb[1]
            a22 += cb[0] * cb[0] + cb[1] * cb[1]
            b1 += ca[0] * rx + ca[1] * ry; b2 += cb[0] * rx + cb[1] * ry
        det = a11 * a22 - a12 * a12
        if abs(det) < 1e-12:
            break
        alpha = (b1 * a22 - b2 * a12) / det
        beta = (a11 * b2 - a12 * b1) / det
        alpha, beta = max(alpha, 0.0), max(beta, 0.0)
        curve = (q0, (q0[0] + alpha * start[0], q0[1] + alpha * start[1]),
                 (q3[0] - beta * end[0], q3[1] - beta * end[1]), q3)
        # Reparameterise: one Newton step toward each target's nearest point.
        new_ts = []
        for t, (_, q) in zip(ts, targets):
            b = _bez(curve, t); dv = _derivative(curve, t)
            denom = dv[0] * dv[0] + dv[1] * dv[1]
            if denom > 1e-12:
                t = min(1.0, max(0.0, t + ((q[0] - b[0]) * dv[0] + (q[1] - b[1]) * dv[1]) / denom))
            new_ts.append(t)
        ts = new_ts
    return [q0, (q0[0] + alpha * start[0], q0[1] + alpha * start[1]),
            (q3[0] - beta * end[0], q3[1] - beta * end[1]), q3]


def _polygon_offset(source, dx, dy):
    groups = [g for g in (_refine(c) for c in contours(source)) if g]
    if not groups:
        return source
    sign = 1 if _signed_area(max(groups, key=lambda g: abs(_signed_area(g)))) > 0 else -1

    def normal(u):
        n = (u[1] * sign, -u[0] * sign)  # away from the ink
        return n, math.hypot(dx * n[0], dy * n[1])

    def moved(point, direction):
        n, d = normal(direction)
        return (point[0] + n[0] * d, point[1] + n[1] * d)

    result = []
    for segments in groups:
        shifted = []
        for kind, points in segments:
            start, end = _tangents(kind, points)
            if kind == 'L':
                e = _support((start[1] * sign, -start[0] * sign), dx, dy)
                shifted.append({'kind': 'L', 'p': [(points[0][0] + e[0], points[0][1] + e[1]),
                                                  (points[1][0] + e[0], points[1][1] + e[1])],
                                'start': start, 'end': end, 'source': (kind, points)})
                continue
            shifted.append({'kind': 'C', 'p': _fit_offset(points, start, end, sign, dx, dy),
                            'start': start, 'end': end, 'source': (kind, points)})
        shifted = _drop_collapsed(shifted, dx, dy)
        count, out = len(shifted), []
        for i, seg in enumerate(shifted):
            nxt = shifted[(i + 1) % count]
            out.append(seg)
            a_end, b_start = seg['p'][-1], nxt['p'][0]
            if math.dist(a_end, b_start) < 1e-6:
                continue
            if _angle(seg['end'], nxt['start']) < math.radians(1):
                mid = ((a_end[0] + b_start[0]) / 2, (a_end[1] + b_start[1]) / 2)
                seg['p'][-1] = mid; nxt['p'][0] = mid
                continue
            miter = _intersect(a_end, seg['end'], b_start, nxt['start'])
            if miter is not None and math.dist(miter, seg['source'][1][-1]) <= MITER_LIMIT * max(dx, dy):
                seg['p'][-1] = miter; nxt['p'][0] = miter
            else:
                out.append({'kind': 'L', 'p': [a_end, b_start]})
        contour = [(seg['kind'], tuple(seg['p'])) for seg in out
                   if seg['kind'] == 'C' or math.dist(seg['p'][0], seg['p'][1]) > 1e-6]
        closed = []
        for i, (kind, points) in enumerate(contour):
            previous_end = contour[i - 1][1][-1]
            if math.dist(previous_end, points[0]) > 1e-6:
                closed.append(('L', (previous_end, points[0])))
            closed.append((kind, points))
        result.append(closed)
    grown = to_path(result)
    grown.simplify(fix_winding=True)
    grown = to_path([c for c in contours(grown) if abs(_signed_area(c)) >= ARTEFACT_AREA])
    grown.simplify(fix_winding=True)
    return to_path(contours(grown))


def _stroked_offset(source, dx, dy):
    radius = min(dx, dy)
    squeeze = source.transform(radius / dx, 0, 0, radius / dy, 0, 0)
    band = pathops.Path(); squeeze.draw(band.getPen())
    band.stroke(2 * radius, pathops.LineCap.BUTT_CAP, pathops.LineJoin.MITER_JOIN, MITER_LIMIT)
    grown = pathops.op(squeeze, band, pathops.PathOp.UNION)
    grown = grown.transform(dx / radius, 0, 0, dy / radius, 0, 0)
    grown.simplify(fix_winding=True)
    return to_path(contours(grown))


def crosses_itself(path, samples=24):
    """True if any contour's flattened outline crosses itself."""
    for segments in contours(path):
        points = []
        for kind, pts in segments:
            if kind == 'L':
                points.append(pts[0])
            else:
                points.extend(_bez(pts, i / samples) for i in range(samples))
        n = len(points)
        edges = [(points[i], points[(i + 1) % n]) for i in range(n)]
        boxes = [(min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])) for a, b in edges]
        order = sorted(range(n), key=lambda i: boxes[i][0])
        active = []
        for i in order:
            x0 = boxes[i][0]
            active = [j for j in active if boxes[j][2] >= x0]
            for j in active:
                if abs(i - j) in (0, 1, n - 1):
                    continue
                if boxes[i][1] > boxes[j][3] or boxes[j][1] > boxes[i][3]:
                    continue
                (a, b), (c, d) = edges[i], edges[j]
                o = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
                if o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0:
                    return True
            active.append(i)
    return False


def offset(path, dx, dy):
    """Grow ink by the ellipse (dx, dy): the Minkowski sum with mitred corners."""
    if dx == 0 and dy == 0:
        return path
    source = pathops.Path(); path.draw(source.getPen()); source.simplify(fix_winding=True)
    grown = _polygon_offset(source, dx, dy)
    if crosses_itself(grown):
        grown = _stroked_offset(source, dx, dy)
    return grown


def _cubic_roots(a, b, c, d):
    """Real roots in (0, 1) of a t^3 + b t^2 + c t + d."""
    roots = []
    if abs(a) < 1e-12:
        if abs(b) < 1e-12:
            if abs(c) > 1e-12:
                roots = [-d / c]
        else:
            disc = c * c - 4 * b * d
            if disc >= 0:
                s = math.sqrt(disc)
                roots = [(-c + s) / (2 * b), (-c - s) / (2 * b)]
    else:
        b, c, d = b / a, c / a, d / a
        p = c - b * b / 3
        q = 2 * b**3 / 27 - b * c / 3 + d
        disc = q * q / 4 + p**3 / 27
        if disc > 1e-14:
            s = math.sqrt(disc)
            u, v = -q / 2 + s, -q / 2 - s
            roots = [math.copysign(abs(u) ** (1 / 3), u) + math.copysign(abs(v) ** (1 / 3), v) - b / 3]
        elif abs(disc) <= 1e-14:
            u = math.copysign(abs(q / 2) ** (1 / 3), -q / 2)
            roots = [2 * u - b / 3, -u - b / 3]
        else:
            r = math.sqrt(-p**3 / 27)
            phi = math.acos(max(-1, min(1, -q / (2 * r))))
            m = 2 * math.sqrt(-p / 3)
            roots = [m * math.cos((phi + 2 * math.pi * k) / 3) - b / 3 for k in range(3)]
    return sorted(t for t in roots if 1e-6 < t < 1 - 1e-6)


def _split_at_levels(kind, points, levels):
    if kind == 'L':
        (x0, y0), (x1, y1) = points
        ts = sorted((level - y0) / (y1 - y0) for level in levels if (y0 - level) * (y1 - level) < 0)
        pieces, start = [], points[0]
        for t in ts:
            p = (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)
            pieces.append(('L', (start, p))); start = p
        pieces.append(('L', (start, points[1])))
        return pieces
    ts = set()
    y = [p[1] for p in points]
    for level in levels:
        a = -y[0] + 3 * y[1] - 3 * y[2] + y[3]
        b = 3 * y[0] - 6 * y[1] + 3 * y[2]
        c = -3 * y[0] + 3 * y[1]
        ts.update(_cubic_roots(a, b, c, y[0] - level))
    pieces, rest, consumed = [], points, 0.0
    for t in sorted(ts):
        first, rest = _split(rest, (t - consumed) / (1 - consumed))
        pieces.append(('C', first)); consumed = t
    pieces.append(('C', rest))
    return pieces


def zone_map(path, dy, x_height):
    """Return the grown zones to their lines.

    Below the baseline everything rises by dy, above the x-height it falls by
    dy, and between them it is compressed by x_height / (x_height + 2 dy), so
    every edge a zone line carried before the offset is on that line again.
    The map is continuous and increasing in y, so it cannot make an outline
    cross itself; curves are split where they cross its two bends.
    """
    low, high = -dy, x_height + dy
    k = x_height / (x_height + 2 * dy)
    def mapped(p, region):
        return (p[0], p[1] + dy if region == 0 else p[1] - dy if region == 2 else (p[1] + dy) * k)
    result = []
    for segments in contours(path):
        out = []
        for kind, points in segments:
            for piece_kind, piece in _split_at_levels(kind, points, (low, high)):
                mid = (piece[0][1] + piece[1][1]) / 2 if piece_kind == 'L' else _bez(piece, .5)[1]
                region = 0 if mid < low else 2 if mid > high else 1
                out.append((piece_kind, tuple(mapped(p, region) for p in piece)))
        result.append(out)
    mapped_path = to_path(result)
    mapped_path.simplify(fix_winding=True)
    return to_path(contours(mapped_path))
