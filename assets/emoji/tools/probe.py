#!/usr/bin/env python3
"""Render an ad-hoc list of kit primitives (optionally over a head) large, with
an inspection hairline so same-hue overlaps are visible."""
import os, sys, xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from silhouette_kit import load_kit, resolve, paint_tree, inner_svg, SVG_NS, glyph_bbox

out = sys.argv[1]
specs = sys.argv[2:]   # "name" or "name+head" or "name+head@tx,ty,s"
kit = load_kit()


def cell(spec):
    head = None; tr = None
    if "@" in spec:
        spec, t = spec.split("@"); tx, ty, s = t.split(",")
        tr = "translate(%s,%s) scale(%s)" % (tx, ty, s)
    parts = spec.split("+")
    name = parts[0]
    head = parts[1] if len(parts) > 1 else None
    root = ET.Element("{%s}svg" % SVG_NS)
    if head:
        u = ET.SubElement(root, "{%s}use" % SVG_NS)
        u.set("href", "#" + head)
        if tr:
            u.set("transform", tr)
    u = ET.SubElement(root, "{%s}use" % SVG_NS); u.set("href", "#" + name)
    r = resolve(root, kit); bb = glyph_bbox(r); paint_tree(r)
    body = inner_svg(r)
    return ('<figure><svg viewBox="0 0 128 128" width="200" height="200" class=o>'
            '<rect width="128" height="128" fill="#cfd8e0"/>%s</svg>'
            '<svg viewBox="0 0 128 128" width="200" height="200">'
            '<rect width="128" height="128" fill="#fff"/>%s</svg>'
            '<figcaption>%s [%.1f %.1f %.1f %.1f]</figcaption></figure>'
            % (body, body, spec, *bb))


html = ("""<!doctype html><meta charset=utf-8><style>
body{background:#f6f5f2;font:12px ui-monospace,Menlo,monospace;margin:0;padding:10px}
.grid{display:flex;flex-wrap:wrap;gap:8px}
figure{margin:0;background:#fff;border:1px solid #ccc;padding:4px}
.o [data-role]{stroke:#00000066;stroke-width:0.7;paint-order:stroke fill}
figcaption{text-align:center;font-size:10px}
</style><div class=grid>""" + "".join(cell(s) for s in specs) + "</div>")
open(out, "w").write(html)
print(out)
