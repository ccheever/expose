#!/usr/bin/env python3
"""
Mechanical rule check for the Core 100 silhouettes.

Enforces the hard rules in LLP 0095#hard-rules and
assets/emoji/prompts/silhouette-v1.md that can be checked without rendering.
Budgets are applied at the composition level for face glyphs - see the note in
the report; expanded counts are printed so the interpretation is visible.
"""
import glob
import os
import re
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from silhouette_kit import (SIL_DIR, ROLES, HUES, SHAPE_TAGS, load_kit, resolve,
                            glyph_bbox, leaves, shape_points, flatten_path)

BANNED_ATTR = {"fill", "stroke", "style", "opacity", "fill-opacity",
               "stroke-opacity", "filter", "color", "stop-color"}
BANNED_TAG = {"defs", "lineargradient", "radialgradient", "filter", "mask",
              "clippath", "image", "text", "pattern"}
HEX = re.compile(r"#[0-9a-fA-F]{3,8}")


def check_file(path, kit, report):
    tree = ET.parse(path)
    root = tree.getroot()
    name = os.path.basename(path)
    raw = open(path).read()

    for m in HEX.finditer(raw):
        report.append((name, "ERR", "hex colour %s" % m.group(0)))

    top = [c for c in root]
    n_top = 0
    for el in root.iter():
        tag = el.tag.split("}")[-1].lower()
        if tag in BANNED_TAG:
            report.append((name, "ERR", "banned element <%s>" % tag))
        for a in el.attrib:
            an = a.split("}")[-1]
            if an in BANNED_ATTR:
                if an == "fill" and el.get("data-expand") == "stroke" and \
                        el.get(a) == "none":
                    continue
                report.append((name, "ERR", "banned attribute %s on <%s>" % (an, tag)))

    def count(el):
        n = 0
        for c in el:
            t = c.tag.split("}")[-1]
            if t in SHAPE_TAGS or t == "use":
                n += 1
            elif t == "g":
                n += count(c)
        return n
    n_top = count(root)
    if n_top > 12:
        report.append((name, "ERR", "%d composition elements (max 12)" % n_top))

    r = resolve(root, kit)
    exp = list(leaves(r))
    for el, _ in exp:
        role, hue = el.get("data-role"), el.get("data-hue")
        if role not in ROLES:
            report.append((name, "ERR", "bad data-role %r" % role))
        if hue not in HUES:
            report.append((name, "ERR", "bad data-hue %r" % hue))
        if el.tag.split("}")[-1] == "path":
            _, nodes = flatten_path(el.get("d", ""))
            if nodes > 60:
                report.append((name, "ERR", "%d path nodes (max 60)" % nodes))
        if el.get("data-expand") == "stroke":
            if not el.get("stroke-width") or not el.get("stroke-linecap"):
                report.append((name, "ERR", "stroke without width/linecap"))
        d = el.get("d", "")
        if (el.tag.split("}")[-1] == "path" and d
                and el.get("data-expand") != "stroke"
                and not re.search(r"[Zz]\s*$", d.strip())):
            report.append((name, "WARN", "path does not close with Z"))

    bb = glyph_bbox(r)
    if bb[0] < 3.9 or bb[1] < 3.9 or bb[2] > 124.1 or bb[3] > 124.1:
        report.append((name, "ERR", "bbox %.1f %.1f %.1f %.1f outside 4..124" % bb))
    w, h = bb[2]-bb[0], bb[3]-bb[1]
    if w < 66 and h < 66:
        report.append((name, "WARN", "small: %.0f x %.0f" % (w, h)))
    return n_top, len(exp)


def main():
    kit = load_kit()
    report = []
    files = sorted(glob.glob(os.path.join(SIL_DIR, "emoji_*.svg")))
    stats = []
    for f in files:
        stats.append((os.path.basename(f), *check_file(f, kit, report)))
    errs = [r for r in report if r[1] == "ERR"]
    warns = [r for r in report if r[1] == "WARN"]
    for r in errs + warns:
        print("%-5s %-24s %s" % (r[1], r[0], r[2]))
    print("\n%d glyphs, %d errors, %d warnings" % (len(files), len(errs), len(warns)))
    print("max composition elements: %d ; max expanded elements: %d"
          % (max(s[1] for s in stats), max(s[2] for s in stats)))
    over = [s for s in stats if s[2] > 12]
    print("glyphs whose EXPANDED element count exceeds 12: %d" % len(over))
    for s in sorted(over, key=lambda s: -s[2])[:8]:
        print("   %-24s comp=%d expanded=%d" % s)
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
