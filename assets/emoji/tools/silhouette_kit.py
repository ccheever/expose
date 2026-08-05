#!/usr/bin/env python3
"""
Exposure Emoji - silhouette composition, flat-paint binding, and rule checking.

@ref LLP 0095#the-material-system - silhouettes carry geometry and role tags only.
The bindings below are a *review* paint set: flat mid-tones so a human can look at
a contact sheet. They are not the shipping kit, which is the gradient stack in
assets/emoji/reference/paint-kit-v1.svg and is applied by the font build.

Face glyphs are compositions: <use href="#prim"> against face-kit.svg. This module
resolves those references (the SVG-in-HTML analogue of COLRv1 PaintColrGlyph),
then binds data-role/data-hue to flat fills.
"""

import math
import os
import re
import xml.etree.ElementTree as ET

SVG_NS = "http://www.w3.org/2000/svg"
XLINK_NS = "http://www.w3.org/1999/xlink"
ET.register_namespace("", SVG_NS)

HERE = os.path.dirname(os.path.abspath(__file__))
EMOJI_DIR = os.path.dirname(HERE)
SIL_DIR = os.path.join(EMOJI_DIR, "silhouettes")
KIT_PATH = os.path.join(SIL_DIR, "face-kit.svg")

ROLES = {"base", "base-alt", "ink", "cavity", "teeth", "tongue",
         "glass", "metal", "flat", "accent"}
HUES = {"yellow", "amber", "orange", "red", "pink", "brown", "green", "teal",
        "blue", "indigo", "violet", "white", "black", "warm-grey", "cool-grey",
        "skin"}

# --- review palette -------------------------------------------------------
HUE_FLAT = {
    "yellow": "#F6C33C", "amber": "#EFA61C", "orange": "#F5872C",
    "red": "#E14337", "pink": "#F290AE", "brown": "#8B5A38",
    "green": "#3EAE49", "teal": "#1BA69C", "blue": "#3C8DDE",
    "indigo": "#5758C8", "violet": "#8B57D0", "white": "#F5F2EB",
    "black": "#2C2118", "warm-grey": "#A7998A", "cool-grey": "#98A2AB",
    "skin": "#E7AE79",
}
# Roles whose paint is a material, not a hue. Hue still rides along for the
# skin-tone remap and for the few cases where it genuinely modulates.
ROLE_MATERIAL = {
    "ink": "#33251A",
    "cavity": "#6E2028",
    "teeth": "#FFFFFF",
    "tongue": "#DE5A6B",
    "glass": "#7CC9EE",
    "metal": "#BAC1C7",
}
ROLE_HUE_EXCEPTIONS = {
    ("ink", "white"): "#EFE9DC",
    ("ink", "red"): "#8E2018",
    ("cavity", "black"): "#241B14",
    ("cavity", "brown"): "#4B2A18",
    ("glass", "white"): "#F2F6F8",
    ("tongue", "pink"): "#F0899A",
}


def paint_for(role, hue):
    if (role, hue) in ROLE_HUE_EXCEPTIONS:
        return ROLE_HUE_EXCEPTIONS[(role, hue)]
    if role in ROLE_MATERIAL:
        return ROLE_MATERIAL[role]
    return HUE_FLAT.get(hue, "#FF00FF")


# --- transforms -----------------------------------------------------------
def mat_mul(a, b):
    return (a[0]*b[0]+a[2]*b[1], a[1]*b[0]+a[3]*b[1],
            a[0]*b[2]+a[2]*b[3], a[1]*b[2]+a[3]*b[3],
            a[0]*b[4]+a[2]*b[5]+a[4], a[1]*b[4]+a[3]*b[5]+a[5])


def parse_transform(s):
    m = (1, 0, 0, 1, 0, 0)
    if not s:
        return m
    for name, args in re.findall(r"(\w+)\s*\(([^)]*)\)", s):
        v = [float(x) for x in re.split(r"[\s,]+", args.strip()) if x]
        if name == "translate":
            t = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif name == "scale":
            sx = v[0]; sy = v[1] if len(v) > 1 else v[0]
            t = (sx, 0, 0, sy, 0, 0)
        elif name == "rotate":
            a = math.radians(v[0]); c, si = math.cos(a), math.sin(a)
            t = (c, si, -si, c, 0, 0)
            if len(v) == 3:
                t = mat_mul(mat_mul((1, 0, 0, 1, v[1], v[2]), t),
                            (1, 0, 0, 1, -v[1], -v[2]))
        elif name == "matrix":
            t = tuple(v[:6])
        elif name == "skewX":
            t = (1, 0, math.tan(math.radians(v[0])), 1, 0, 0)
        elif name == "skewY":
            t = (1, math.tan(math.radians(v[0])), 0, 1, 0, 0)
        else:
            continue
        m = mat_mul(m, t)
    return m


def apply_mat(m, x, y):
    return (m[0]*x + m[2]*y + m[4], m[1]*x + m[3]*y + m[5])


# --- path flattening (for bbox / rule checks) -----------------------------
NUM = re.compile(r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?")
CMD = re.compile(r"([MmZzLlHhVvCcSsQqTtAa])")


def _tokens(d):
    out = []
    for part in CMD.split(d):
        part = part.strip()
        if not part:
            continue
        if CMD.fullmatch(part):
            out.append(part)
        else:
            out.extend(float(x) for x in NUM.findall(part))
    return out


def flatten_path(d, steps=14):
    """Return (points, node_count). node_count = number of path commands."""
    toks = _tokens(d)
    pts, i, cmd = [], 0, None
    cur = (0.0, 0.0); start = (0.0, 0.0); prev_c = None; prev_q = None
    nodes = 0

    def bez3(p0, p1, p2, p3):
        for k in range(1, steps + 1):
            t = k / steps; u = 1 - t
            pts.append((u*u*u*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t*t*t*p3[0],
                        u*u*u*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t*t*t*p3[1]))

    def bez2(p0, p1, p2):
        for k in range(1, steps + 1):
            t = k / steps; u = 1 - t
            pts.append((u*u*p0[0] + 2*u*t*p1[0] + t*t*p2[0],
                        u*u*p0[1] + 2*u*t*p1[1] + t*t*p2[1]))

    while i < len(toks):
        if isinstance(toks[i], str):
            cmd = toks[i]; i += 1
            nodes += 1
            if cmd in "Zz":
                cur = start
                pts.append(cur)
                continue
        rel = cmd.islower(); C = cmd.upper()
        if C == "M":
            x, y = toks[i], toks[i+1]; i += 2
            cur = (cur[0]+x, cur[1]+y) if rel else (x, y)
            start = cur; pts.append(cur); prev_c = prev_q = None
            cmd = "l" if rel else "L"
        elif C == "L":
            x, y = toks[i], toks[i+1]; i += 2
            cur = (cur[0]+x, cur[1]+y) if rel else (x, y)
            pts.append(cur); prev_c = prev_q = None
        elif C == "H":
            x = toks[i]; i += 1
            cur = (cur[0]+x, cur[1]) if rel else (x, cur[1])
            pts.append(cur); prev_c = prev_q = None
        elif C == "V":
            y = toks[i]; i += 1
            cur = (cur[0], cur[1]+y) if rel else (cur[0], y)
            pts.append(cur); prev_c = prev_q = None
        elif C == "C":
            a = toks[i:i+6]; i += 6
            if rel:
                p1 = (cur[0]+a[0], cur[1]+a[1]); p2 = (cur[0]+a[2], cur[1]+a[3])
                p3 = (cur[0]+a[4], cur[1]+a[5])
            else:
                p1 = (a[0], a[1]); p2 = (a[2], a[3]); p3 = (a[4], a[5])
            bez3(cur, p1, p2, p3); prev_c = p2; cur = p3; prev_q = None
        elif C == "S":
            a = toks[i:i+4]; i += 4
            p1 = (2*cur[0]-prev_c[0], 2*cur[1]-prev_c[1]) if prev_c else cur
            if rel:
                p2 = (cur[0]+a[0], cur[1]+a[1]); p3 = (cur[0]+a[2], cur[1]+a[3])
            else:
                p2 = (a[0], a[1]); p3 = (a[2], a[3])
            bez3(cur, p1, p2, p3); prev_c = p2; cur = p3; prev_q = None
        elif C == "Q":
            a = toks[i:i+4]; i += 4
            if rel:
                p1 = (cur[0]+a[0], cur[1]+a[1]); p2 = (cur[0]+a[2], cur[1]+a[3])
            else:
                p1 = (a[0], a[1]); p2 = (a[2], a[3])
            bez2(cur, p1, p2); prev_q = p1; cur = p2; prev_c = None
        elif C == "T":
            a = toks[i:i+2]; i += 2
            p1 = (2*cur[0]-prev_q[0], 2*cur[1]-prev_q[1]) if prev_q else cur
            p2 = (cur[0]+a[0], cur[1]+a[1]) if rel else (a[0], a[1])
            bez2(cur, p1, p2); prev_q = p1; cur = p2; prev_c = None
        elif C == "A":
            a = toks[i:i+7]; i += 7
            rx, ry, rot, laf, sf = a[0], a[1], a[2], a[3], a[4]
            end = (cur[0]+a[5], cur[1]+a[6]) if rel else (a[5], a[6])
            pts.extend(_arc_points(cur, end, rx, ry, rot, laf, sf, steps))
            cur = end; prev_c = prev_q = None
        else:
            break
    return pts, nodes


def _arc_points(p0, p1, rx, ry, rot, laf, sf, steps):
    if rx == 0 or ry == 0 or (abs(p0[0]-p1[0]) < 1e-9 and abs(p0[1]-p1[1]) < 1e-9):
        return [p1]
    phi = math.radians(rot)
    cosp, sinp = math.cos(phi), math.sin(phi)
    dx2 = (p0[0]-p1[0])/2.0; dy2 = (p0[1]-p1[1])/2.0
    x1 = cosp*dx2 + sinp*dy2; y1 = -sinp*dx2 + cosp*dy2
    rx, ry = abs(rx), abs(ry)
    lam = x1*x1/(rx*rx) + y1*y1/(ry*ry)
    if lam > 1:
        s = math.sqrt(lam); rx *= s; ry *= s
    num = rx*rx*ry*ry - rx*rx*y1*y1 - ry*ry*x1*x1
    den = rx*rx*y1*y1 + ry*ry*x1*x1
    co = math.sqrt(max(0.0, num/den)) if den else 0.0
    if laf == sf:
        co = -co
    cx1 = co*rx*y1/ry; cy1 = -co*ry*x1/rx
    cx = cosp*cx1 - sinp*cy1 + (p0[0]+p1[0])/2.0
    cy = sinp*cx1 + cosp*cy1 + (p0[1]+p1[1])/2.0

    def ang(ux, uy, vx, vy):
        d = math.sqrt((ux*ux+uy*uy)*(vx*vx+vy*vy))
        if d == 0:
            return 0.0
        c = max(-1.0, min(1.0, (ux*vx+uy*vy)/d))
        a = math.acos(c)
        return -a if ux*vy - uy*vx < 0 else a

    th1 = ang(1, 0, (x1-cx1)/rx, (y1-cy1)/ry)
    dth = ang((x1-cx1)/rx, (y1-cy1)/ry, (-x1-cx1)/rx, (-y1-cy1)/ry)
    if not sf and dth > 0:
        dth -= 2*math.pi
    elif sf and dth < 0:
        dth += 2*math.pi
    out = []
    n = max(steps, 8)
    for k in range(1, n+1):
        t = th1 + dth*k/n
        xx = rx*math.cos(t); yy = ry*math.sin(t)
        out.append((cosp*xx - sinp*yy + cx, sinp*xx + cosp*yy + cy))
    return out


SHAPE_TAGS = {"path", "circle", "ellipse", "rect", "polygon", "polyline", "line"}


def shape_points(el):
    tag = el.tag.split("}")[-1]
    if tag == "path":
        return flatten_path(el.get("d", ""))
    if tag == "circle":
        cx, cy, r = float(el.get("cx", 0)), float(el.get("cy", 0)), float(el.get("r", 0))
        return ([(cx + r*math.cos(a*math.pi/24), cy + r*math.sin(a*math.pi/24))
                 for a in range(48)], 1)
    if tag == "ellipse":
        cx, cy = float(el.get("cx", 0)), float(el.get("cy", 0))
        rx, ry = float(el.get("rx", 0)), float(el.get("ry", 0))
        return ([(cx + rx*math.cos(a*math.pi/24), cy + ry*math.sin(a*math.pi/24))
                 for a in range(48)], 1)
    if tag == "rect":
        x, y = float(el.get("x", 0)), float(el.get("y", 0))
        w, h = float(el.get("width", 0)), float(el.get("height", 0))
        return ([(x, y), (x+w, y), (x+w, y+h), (x, y+h)], 1)
    if tag in ("polygon", "polyline"):
        v = [float(t) for t in NUM.findall(el.get("points", ""))]
        return (list(zip(v[0::2], v[1::2])), 1)
    if tag == "line":
        return ([(float(el.get("x1", 0)), float(el.get("y1", 0))),
                 (float(el.get("x2", 0)), float(el.get("y2", 0)))], 1)
    return ([], 0)


# --- composition ----------------------------------------------------------
def load_kit(path=KIT_PATH):
    tree = ET.parse(path)
    kit = {}
    for g in tree.getroot().iter():
        gid = g.get("id")
        if gid:
            kit[gid] = g
    return kit


def _clone(el):
    new = ET.Element(el.tag, dict(el.attrib))
    for c in el:
        new.append(_clone(c))
    return new


def resolve(el, kit, depth=0):
    """Return a copy of el with all <use> expanded."""
    tag = el.tag.split("}")[-1]
    if tag == "use":
        href = el.get("href") or el.get("{%s}href" % XLINK_NS) or ""
        ref = kit.get(href.lstrip("#"))
        if ref is None:
            raise KeyError("unknown kit reference: %r" % href)
        g = ET.Element("{%s}g" % SVG_NS)
        t = el.get("transform")
        if el.get("x") or el.get("y"):
            t = ("translate(%s,%s) " % (el.get("x", 0), el.get("y", 0))) + (t or "")
        if t:
            g.set("transform", t)
        for c in ref:
            g.append(resolve(c, kit, depth+1))
        return g
    new = ET.Element(el.tag, dict(el.attrib))
    for c in el:
        new.append(resolve(c, kit, depth+1))
    return new


def paint_tree(el):
    """Bind data-role/data-hue to flat fills, in place."""
    tag = el.tag.split("}")[-1]
    if tag in SHAPE_TAGS:
        role = el.get("data-role"); hue = el.get("data-hue")
        col = paint_for(role, hue)
        if el.get("data-expand") == "stroke":
            el.set("fill", "none"); el.set("stroke", col)
        else:
            el.set("fill", col)
        if el.get("data-fill-rule"):
            el.set("fill-rule", el.get("data-fill-rule"))
    for c in el:
        paint_tree(c)


def leaves(el, mat=(1, 0, 0, 1, 0, 0)):
    m = mat_mul(mat, parse_transform(el.get("transform")))
    tag = el.tag.split("}")[-1]
    if tag in SHAPE_TAGS:
        yield el, m
    for c in el:
        yield from leaves(c, m)


def glyph_bbox(root):
    lo = [1e9, 1e9]; hi = [-1e9, -1e9]
    for el, m in leaves(root):
        pts, _ = shape_points(el)
        pad = 0.0
        if el.get("data-expand") == "stroke":
            pad = float(el.get("stroke-width", 0)) / 2.0
        for p in pts:
            x, y = apply_mat(m, p[0], p[1])
            sx = math.hypot(m[0], m[1]); sy = math.hypot(m[2], m[3])
            px, py = pad*sx, pad*sy
            lo[0] = min(lo[0], x-px); lo[1] = min(lo[1], y-py)
            hi[0] = max(hi[0], x+px); hi[1] = max(hi[1], y+py)
    return lo[0], lo[1], hi[0], hi[1]


def compose(glyph_path, kit):
    tree = ET.parse(glyph_path)
    root = resolve(tree.getroot(), kit)
    return root


def inner_svg(root):
    out = []
    for c in root:
        out.append(ET.tostring(c, encoding="unicode"))
    s = "".join(out)
    return s.replace("ns0:", "").replace(":ns0", "").replace(
        ' xmlns="%s"' % SVG_NS, "")


def render_svg(glyph_path, kit, size=128, ground=None, outline=False):
    root = compose(glyph_path, kit)
    paint_tree(root)
    body = inner_svg(root)
    extra = ""
    if outline:
        extra = ('<style>*{stroke-linejoin:round}[data-role]{stroke:#00000055;'
                 'stroke-width:0.8;paint-order:stroke fill}'
                 '[data-expand="stroke"]{stroke-width:inherit}</style>')
    bg = '<rect width="128" height="128" fill="%s"/>' % ground if ground else ""
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" '
            'width="%d" height="%d">%s%s%s</svg>' % (size, size, bg, extra, body))
