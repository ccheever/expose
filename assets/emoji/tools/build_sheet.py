#!/usr/bin/env python3
"""
Build assets/emoji/reference/core100-sheet.html - the review contact sheet.

Roles are bound to FLAT colours here on purpose. This is the silhouette review
surface: it shows what the geometry alone carries. The shipping look comes from
the gradient stack in reference/paint-kit-v1.svg and is applied by the font
build, per LLP 0095#the-material-system.

Per LLP 0161#evaluation-mechanics a contact sheet is triage only - decisions are
made from actual-size specimens in running text, which is what the last section
of the page provides.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from silhouette_kit import (EMOJI_DIR, SIL_DIR, load_kit, compose, paint_tree,
                            inner_svg)

OUT = os.path.join(EMOJI_DIR, "reference", "core100-sheet.html")
MANIFEST = os.path.join(EMOJI_DIR, "manifest", "emoji_manifest.json")
OVERRIDES = os.path.join(EMOJI_DIR, "manifest", "semantic_brief_overrides.json")


def main():
    kit = load_kit()
    man = json.load(open(MANIFEST))
    ov = json.load(open(OVERRIDES))
    idx = json.load(open(os.path.join(SIL_DIR, "index.json")))
    recs = {r["id"]: r for r in man["records"]
            if r.get("priority_tier") == "core-100"}

    cells, strip16w, strip16d, sentence = [], [], [], []
    for e in idx["glyphs"]:
        gid = e["id"]
        r = recs[gid]
        root = compose(os.path.join(SIL_DIR, gid + ".svg"), kit)
        paint_tree(root)
        body = inner_svg(root)
        brief = ov.get(r["unicode_sequence"].split(" ")[0], r["semantic_brief"])
        sv = ('<svg viewBox="0 0 128 128" width="%d" height="%d">%s</svg>')
        cells.append(
            '<figure><div class=row>'
            '<span class="pad lt">%s</span><span class="pad dk">%s</span>'
            '<span class="pad lt s">%s</span><span class="pad dk s">%s</span>'
            '</div><figcaption><b>%d</b> %s <i>%s</i><br><small>%s</small>'
            '<br><small class=p>%s</small></figcaption></figure>'
            % (sv % (128, 128, body), sv % (128, 128, body),
               sv % (16, 16, body), sv % (16, 16, body),
               e["rank"], r["emoji"], r["short_name"], brief,
               " + ".join(e["primitives"]) or "standalone"))
        strip16w.append(sv % (16, 16, body))
        strip16d.append(sv % (16, 16, body))
        sentence.append(sv % (18, 18, body))

    words = ("ok " * 400).split()
    inline = []
    for i, s in enumerate(sentence):
        inline.append(s)
    run = ("<p class=run>Nice work today " + inline[0] + inline[4] + inline[13]
           + " I am heading out now " + inline[8] + " see you tomorrow "
           + inline[17] + inline[2] + "</p>"
           "<p class=run>that meeting was rough " + inline[15] + inline[58]
           + " but we got there " + inline[31] + inline[22] + " thanks for the "
           "backup " + inline[5] + inline[42] + "</p>"
           "<p class=run>wait what " + inline[63] + inline[65] + " no way "
           + inline[74] + " I am done " + inline[85] + inline[97] + "</p>")

    html = """<!doctype html><html lang=en><meta charset=utf-8>
<title>Exposure Emoji - Core 100 silhouettes</title>
<style>
:root{--bg:#f4f2ee;--fg:#1c1a17;--card:#fff;--line:#dcd8d0}
@media (prefers-color-scheme:dark){:root{--bg:#141210;--fg:#e8e3da;--card:#1e1b18;--line:#332e29}}
*{box-sizing:border-box}
body{margin:0;padding:20px;background:var(--bg);color:var(--fg);
 font:13px/1.45 ui-sans-serif,-apple-system,Segoe UI,system-ui,sans-serif}
h1{font-size:18px;margin:0 0 4px}
h2{font-size:14px;margin:26px 0 8px;letter-spacing:.06em;text-transform:uppercase;opacity:.7}
.lede{max-width:74ch;opacity:.8;margin:0 0 14px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:10px}
figure{margin:0;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:8px}
.row{display:flex;align-items:center;gap:6px}
.pad{display:inline-flex;align-items:center;justify-content:center;border-radius:6px}
.lt{background:#fff}.dk{background:#141210}
.pad svg{display:block}
.pad:not(.s){padding:4px}
.s{width:34px;height:34px}
figcaption{margin-top:6px;font-size:11px;line-height:1.35}
figcaption b{display:inline-block;min-width:22px;opacity:.5}
figcaption i{opacity:.75}
small{opacity:.65;font-size:10px}
small.p{font-family:ui-monospace,Menlo,monospace;opacity:.45;word-break:break-all}
.strip{background:#fff;padding:10px;border-radius:8px;line-height:2.2;border:1px solid var(--line)}
.strip.d{background:#141210}
.strip svg{margin:0 2px}
.run{background:#fff;color:#111;padding:10px 14px;border-radius:8px;
 font:16px/1.9 ui-serif,Georgia,serif;max-width:70ch}
.run svg{vertical-align:-3px;margin:0 1px}
@media (prefers-color-scheme:dark){.run{background:#1e1b18;color:#e8e3da}}
</style>
<h1>Exposure Emoji &mdash; Core 100 silhouettes</h1>
<p class=lede>Geometry and role tags only. Roles are bound here to <b>flat</b> review
colours; the shipping look is the gradient kit in
<code>reference/paint-kit-v1.svg</code>, applied by the font build
(LLP&nbsp;0095). Every face is a composition over
<code>silhouettes/face-kit.svg</code> &mdash; the primitive list is printed under each
glyph. Four panels per glyph: 128&nbsp;px on white, 128&nbsp;px on black,
16&nbsp;px on white, 16&nbsp;px on black.</p>
<p class=lede><b>Read the 16&nbsp;px panels first.</b> Per LLP&nbsp;0161 a contact
sheet is triage; the running-text specimens at the bottom are where judgements
belong.</p>
<h2>16 px strip &mdash; white</h2>
<div class=strip>%s</div>
<h2>16 px strip &mdash; dark</h2>
<div class="strip d">%s</div>
<h2>In running text</h2>
%s
<h2>All 100, by priority rank</h2>
<div class=grid>%s</div>
</html>""" % ("".join(strip16w), "".join(strip16d), run, "".join(cells))
    open(OUT, "w").write(html)
    print(OUT, len(idx["glyphs"]))


if __name__ == "__main__":
    main()
