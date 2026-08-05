#!/usr/bin/env python3
"""Render every face-kit primitive on a head, for visual inspection."""
import os, sys, xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from silhouette_kit import (load_kit, resolve, paint_tree, inner_svg, SVG_NS,
                            glyph_bbox)

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/kit-sheet.html"
kit = load_kit()

HEADLESS = {"head", "head-red", "head-violet", "head-cat", "head-skull",
            "head-melt", "head-distort", "head-dotted", "halo", "horns",
            "zzz", "sunglasses", "hearts-float", "motion-lines"}


def cell(name):
    g = kit[name]
    root = ET.Element("{%s}svg" % SVG_NS)
    if name not in HEADLESS:
        u = ET.SubElement(root, "{%s}use" % SVG_NS); u.set("href", "#head")
    u = ET.SubElement(root, "{%s}use" % SVG_NS); u.set("href", "#" + name)
    r = resolve(root, kit)
    bb = glyph_bbox(r)
    paint_tree(r)
    body = inner_svg(r)
    warn = ""
    if bb[0] < 3.9 or bb[1] < 3.9 or bb[2] > 124.1 or bb[3] > 124.1:
        warn = " OUT[%.0f %.0f %.0f %.0f]" % bb
    return ('<figure><svg viewBox="0 0 128 128" width="112" height="112">%s</svg>'
            '<svg viewBox="0 0 128 128" width="20" height="20">%s</svg>'
            '<figcaption>%s<b>%s</b></figcaption></figure>'
            % (body, body, name, warn))


names = list(kit.keys())
cells = "".join(cell(n) for n in names)
html = ("""<!doctype html><meta charset=utf-8><style>
body{background:#f6f5f2;font:11px ui-monospace,Menlo,monospace;margin:0;padding:12px}
.grid{display:flex;flex-wrap:wrap;gap:6px}
figure{margin:0;background:#fff;border:1px solid #ddd;padding:4px;width:140px;
       display:flex;flex-direction:column;align-items:center}
figure svg:nth-of-type(2){margin-top:2px;background:#eee}
figcaption{margin-top:3px;text-align:center;word-break:break-all;font-size:9px}
b{color:#c00}
</style><div class=grid>""" + cells + "</div>")
open(OUT, "w").write(html)
print(OUT, len(names), "primitives")
