#!/usr/bin/env python3
"""Build the Apple-comparison page for the hand glyphs.

Apple's glyphs are rasterised from the system font and embedded as data URIs, so
the page does not depend on the viewer's platform emoji font to make its point.
"""
import json, sys
from pathlib import Path
import build_preview as bp

S = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(".")
W = Path("/Users/ccheever/tmp")
TILES = json.loads((S / "apple_tiles.json").read_text())

HAND = ["1F44D", "1F44E", "1F44B", "1F44C", "1F4AA", "1F64F", "1F91D", "1FAF6",
        "1F914", "1F917", "1F92B", "1F92D", "1FAE1", "1FAE2", "1FAE3", "1F631"]
STANDALONE = {"1F44D", "1F44E", "1F44B", "1F44C", "1F4AA", "1F64F", "1F91D", "1FAF6"}

recs = json.load(open(bp.MAN))["records"]
info = {r["unicode_sequence"]: r["short_name"] for r in recs}

# "after" — current binding (hands yellow) plus the pose pass
after, defs = bp.main(W / "emoji-hand-pose/assets/emoji/silhouettes")
after = {x["cp"]: x["lit"] for x in after}

# "before" — the peach skin ramp that shipped previously. Both columns live in one
# document and would otherwise collide on the `h-skin` / `o-skin` gradient ids, so
# the before-bodies are rewritten onto a private `p-` prefix and those two extra
# gradients are appended to the shared defs.
PEACH = ["FFD9BC", "F5BE99", "E8A176", "D08355", "B0653C"]
before, _ = bp.main(W / "emoji-fable-moderate/assets/emoji/silhouettes")
before = {x["cp"]: x["lit"].replace("url(#h-skin)", "url(#p-skin)")
                           .replace("url(#o-skin)", "url(#po-skin)") for x in before}

STOPS = (0, 0.30, 0.60, 0.84, 1)
extra = ('<radialGradient id="p-skin" cx="0.36" cy="0.27" r="0.83">%s</radialGradient>'
         '<radialGradient id="po-skin" cx="0.44" cy="0.40" r="0.64">'
         '<stop offset="0.66" stop-color="#%s" stop-opacity="0"/>'
         '<stop offset="0.90" stop-color="#%s" stop-opacity="0.18"/>'
         '<stop offset="1" stop-color="#%s" stop-opacity="0.45"/></radialGradient>'
         % ("".join('<stop offset="%s" stop-color="#%s"/>' % (o, c)
                    for o, c in zip(STOPS, PEACH)), PEACH[4], PEACH[4], PEACH[4]))
defs = defs.replace("</defs>", extra + "</defs>")

def svg(b, px):
    return '<svg viewBox="0 0 128 128" style="width:%dpx;height:%dpx">%s</svg>' % (px, px, b)

def img(cp, px):
    return '<img src="%s" width="%d" height="%d" alt="" loading="lazy">' % (TILES[cp], px, px)

rows = []
for cp in HAND:
    tag = "standalone" if cp in STANDALONE else "on a face"
    rows.append(
      '<tr><th>%s<em>U+%s · %s</em></th>'
      '<td><div class=b>%s</div><div class=s>%s</div></td>'
      '<td><div class=b>%s</div><div class=s>%s</div></td>'
      '<td class=hi><div class=b>%s</div><div class=s>%s</div></td></tr>' % (
        info[cp], cp, tag,
        img(cp, 92), "".join(img(cp, n) for n in (28, 16)),
        svg(before[cp], 92), "".join(svg(before[cp], n) for n in (28, 16)),
        svg(after[cp], 92), "".join(svg(after[cp], n) for n in (28, 16))))

CSS = """
:root{--bg:#EEECE6;--panel:#FFF;--ink:#1E1811;--ink-2:#5B5044;--ink-3:#8C8073;
 --rule:#DAD5C9;--accent:#B87407;--slate:#4E606E;--hi:#FFF9EC;--bad:#A8324A}
@media(prefers-color-scheme:dark){:root{--bg:#14110C;--panel:#1D1912;--ink:#EDE7DC;
 --ink-2:#B0A695;--ink-3:#7C7263;--rule:#312A21;--accent:#F0A317;--slate:#93AABB;
 --hi:#241E13;--bad:#E0768A}}
:root[data-theme="dark"]{--bg:#14110C;--panel:#1D1912;--ink:#EDE7DC;--ink-2:#B0A695;
 --ink-3:#7C7263;--rule:#312A21;--accent:#F0A317;--slate:#93AABB;--hi:#241E13;--bad:#E0768A}
:root[data-theme="light"]{--bg:#EEECE6;--panel:#FFF;--ink:#1E1811;--ink-2:#5B5044;
 --ink-3:#8C8073;--rule:#DAD5C9;--accent:#B87407;--slate:#4E606E;--hi:#FFF9EC;--bad:#A8324A}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
 font:400 15px/1.6 ui-sans-serif,-apple-system,"Segoe UI",system-ui,sans-serif;-webkit-font-smoothing:antialiased}
.wrap{max-width:940px;margin:0 auto;padding:0 22px 5rem}
header{padding:3rem 0 .5rem}
h1{font-size:clamp(1.7rem,4.5vw,2.6rem);font-weight:700;letter-spacing:-.03em;margin:0 0 .6rem;line-height:1.04}
.eyebrow{font:500 .66rem/1 ui-monospace,Menlo,monospace;letter-spacing:.16em;text-transform:uppercase;
 color:var(--slate);margin-bottom:.85rem}
.lede{color:var(--ink-2);font-size:1.08rem;max-width:44rem;margin:0 0 .4rem}
h2{font-size:.76rem;font-weight:600;letter-spacing:.14em;text-transform:uppercase;color:var(--slate);
 margin:2.8rem 0 .8rem;font-family:ui-monospace,Menlo,monospace}
p{max-width:44rem;color:var(--ink-2)}p b{color:var(--ink)}
.key{border-left:2px solid var(--accent);padding:.1rem 0 .1rem 1.1rem;margin:1.4rem 0}
.key p{margin:.5rem 0}
table.cmp{border-collapse:collapse;width:100%;margin:1rem 0}
table.cmp th{text-align:left;padding:10px 12px 10px 0;border-bottom:1px solid var(--rule);
 font-size:.82rem;font-weight:600;vertical-align:top;width:150px}
table.cmp th em{display:block;color:var(--ink-3);font:400 .62rem/1.7 ui-monospace,Menlo,monospace;font-style:normal}
table.cmp td{padding:10px;border-bottom:1px solid var(--rule);background:var(--panel);text-align:center}
table.cmp td.hi{background:var(--hi)}
thead th{font:600 .62rem/1.4 ui-monospace,Menlo,monospace!important;letter-spacing:.1em;
 text-transform:uppercase;color:var(--slate)!important;width:auto!important}
.b{height:100px;display:flex;align-items:center;justify-content:center}
.s{display:flex;gap:11px;align-items:flex-end;justify-content:center;height:32px;margin-top:2px}
img{image-rendering:auto;display:block}
table.mech{border-collapse:collapse;width:100%;max-width:44rem;font-size:.9rem;margin:1rem 0}
table.mech th{text-align:left;font:600 .62rem/1 ui-monospace,Menlo,monospace;letter-spacing:.1em;
 text-transform:uppercase;color:var(--slate);padding:.55rem .8rem .55rem 0;border-bottom:1px solid var(--rule)}
table.mech td{padding:.55rem .8rem .55rem 0;border-bottom:1px solid var(--rule);vertical-align:top;color:var(--ink-2)}
.no{color:var(--bad);font-weight:600}.yes{color:var(--accent);font-weight:600}
.note{font-size:.85rem;color:var(--ink-3);max-width:44rem}
"""

page = f"""<title>Why Apple's hands work</title>
<style>{CSS}</style>
<svg width="0" height="0" style="position:absolute" aria-hidden="true">{defs}</svg>
<div class="wrap">
<header>
  <div class="eyebrow">Expose · LLP 0095 · hand glyphs</div>
  <h1>Why Apple's hands work and ours didn't</h1>
  <p class="lede">Sixteen hand-bearing glyphs from our Core 100, next to Apple's own. Apple's column
  is rasterised from the system font and embedded, so it shows Apple's artwork rather than whatever
  emoji font your device happens to use.</p>
</header>

<div class="key">
<p><b>Apple uses one colour for hands. We were using three.</b> Every Apple hand — standalone and
on-face alike — is the same yellow as its faces. Peach and brown are what the Fitzpatrick modifiers
<em>produce</em>; they are never the base.</p>
<p>We shipped peach standalone hands and orange on-face hands against yellow faces. Beside a cartoon
head that reads as disembodied flesh, and the inconsistency is the clip-art incoherence the whole
architecture exists to prevent.</p>
<p>The cause was a conflation in our own authoring contract, between <em>the region tone modifiers
remap</em> — which the tag correctly marks — and <em>the colour it renders unmodified</em>, which is
yellow. One binding line. Rebinding it fixed eight glyphs with no geometry touched.</p>
</div>

<h2>All sixteen</h2>
<table class="cmp">
<thead><tr><th></th><th>Apple</th><th>Ours, before</th><th>Ours, now</th></tr></thead>
{''.join(rows)}
</table>
<p class="note">“Before” is peach hands and pre-pose geometry. “Now” is the yellow rebind plus a
pose-only pass on the eight standalone glyphs. The eight on-face glyphs keep a shifted hue — rebinding
those to yellow was tested and dissolved the hand into the face on three of them.</p>

<h2>Apple's three mechanisms</h2>
<table class="mech">
<tr><th>Mechanism</th><th>Available to us?</th><th></th></tr>
<tr><td>Value-separated digits — the curled fingers of 👍 divided by soft shading, no gaps</td>
    <td class="no">No</td><td>Rule 5: a glyph may not define its own light. Our only substitute is a
    cut gap, and a row of cut gaps is what produced the comb-and-spider silhouettes.</td></tr>
<tr><td>Contact shadow at a hand/face boundary</td><td class="no">No</td>
    <td>Rule 2: no cast shadows. Hue shift is our substitute for a contour line.</td></tr>
<tr><td>Gestural pose — diagonal, three-quarter, off-axis, motion marks</td><td class="yes">Yes</td>
    <td>Nothing in the contract forbids it. We simply had not used it.</td></tr>
</table>
<p>That last row was free the whole time. Our handshake read as a bandage roll because it was a
horizontal capsule where Apple's is a diagonal clasp; the thumbs-up was a flat frontal slab where
Apple's is three-quarter with the curled fingers stacked; the biceps was an L-shaped blob where
Apple's has a bulge, a taper and a fist. A pose-only pass fixed six of the eight outright, and the
biggest gain came from the glyph that had never been posed at all.</p>

<h2>What pose could not give</h2>
<p>A residue, and it is the same three glyphs every time: the finger <em>interlace</em> of 🤝, the
palm-press seam of 🙏, and the crossed fingertips of 🫶. Ours read as “two arms meet in a clasp”
rather than “fingers laced over the back of the other hand.” That is exactly what Apple buys with
value-separated digits and contact shadows — the two mechanisms our rules forbid.</p>
<p>None of the eight <em>needs</em> it to read correctly now, so nothing here justifies loosening a
rule for launch. But pose is a spent lever, and the next step change on those three is a decision
about licensing a narrow occlusion role, not more drawing.</p>
</div>
"""
open(sys.argv[1], "w").write(page)
print("wrote %s (%d KB)" % (sys.argv[1], len(page) // 1024), file=sys.stderr)
