#!/usr/bin/env python3
"""Multi-producer comparison page for the Core 100 runs (LLP 0161 Round 2)."""
import json, sys
from pathlib import Path
import build_preview as bp

W = Path("/Users/ccheever/tmp")
PRODUCERS = [
    ("opus",   "Claude Opus 5",   "xhigh",   bp.SIL,                                        "a", "100/100"),
    ("fable",  "Claude Fable 5",  "xhigh",   W / "emoji-fable/assets/emoji/silhouettes",    "f", "hands only"),
    ("opush",  "Opus 5 guided",   "xhigh",   W / "emoji-opus-hands/assets/emoji/silhouettes", "h", "hands only"),
    ("fsimp",  "Fable simple",    "xhigh",   W / "emoji-fable-simple/assets/emoji/silhouettes", "f", "hands only"),
    ("fmod",   "Fable moderate",  "xhigh",   W / "emoji-fable-moderate/assets/emoji/silhouettes", "h", "hands only"),
    ("codex",  "GPT-5.6-sol",     "xhigh",   W / "emoji-core100-codex/assets/emoji/silhouettes", "b", "76/100"),
    ("grok",   "Grok",            "default", W / "emoji-grok/assets/emoji/silhouettes",     "g", "100/100"),
    ("gemini", "Gemini Pro",      "latest",  W / "emoji-gemini/assets/emoji/silhouettes",   "m", "100/100"),
]
# The ten glyphs the Opus run could not make read at 16px; Fable's whole task.
HANDS = ["1F64F", "1F914", "1F91D", "1FAE2", "1F917", "1F92D", "1FAE3", "1F92B", "1FAE1", "1F631"]

recs = json.load(open(bp.MAN))["records"]
core = sorted([r for r in recs if r.get("priority_tier") == "core-100"],
              key=lambda r: r.get("priority_rank") or 0)

sets, defs = {}, None
for key, _, _, d, _, _ in PRODUCERS:
    g, dd = bp.main(d)
    defs = defs or dd
    sets[key] = {x["cp"]: x for x in g}

def pack(x):
    return {"lit": x["lit"], "flat": x["flat"]}

glyphs = []
for r in core:
    cp = r["unicode_sequence"]
    by = {k: pack(sets[k][cp]) for k, *_ in PRODUCERS if cp in sets[k]}
    glyphs.append({"cp": cp, "n": r["short_name"], "rank": r.get("priority_rank"),
                   "hand": cp in HANDS, "by": by})

PAYLOAD = json.dumps({
    "d": defs,
    "p": [{"k": k, "name": n, "eff": e, "cls": c, "cov": cov} for k, n, e, _, c, cov in PRODUCERS],
    "g": glyphs,
    "hands": HANDS,
})

CSS = """
:root{--bg:#EEECE6;--panel:#FFF;--panel-2:#F6F4EF;--ink:#1E1811;--ink-2:#5B5044;
 --ink-3:#8C8073;--rule:#DAD5C9;--accent:#B87407;--slate:#4E606E;--chip:#E4E0D6;
 --a:#2F6F5E;--f:#B5462F;--h:#1D7A54;--b:#7A4BA8;--g:#1F6FA8;--m:#8A6D1F;--bad:#A8324A}
@media(prefers-color-scheme:dark){:root{--bg:#14110C;--panel:#1D1912;--panel-2:#241F17;
 --ink:#EDE7DC;--ink-2:#B0A695;--ink-3:#7C7263;--rule:#312A21;--accent:#F0A317;
 --slate:#93AABB;--chip:#2A241B;--a:#6FCBB0;--f:#F0876A;--h:#5FD9A0;--b:#C39BE8;--g:#6FB6E8;--m:#DCBB55;--bad:#E0768A}}
:root[data-theme="dark"]{--bg:#14110C;--panel:#1D1912;--panel-2:#241F17;--ink:#EDE7DC;
 --ink-2:#B0A695;--ink-3:#7C7263;--rule:#312A21;--accent:#F0A317;--slate:#93AABB;
 --chip:#2A241B;--a:#6FCBB0;--f:#F0876A;--h:#5FD9A0;--b:#C39BE8;--g:#6FB6E8;--m:#DCBB55;--bad:#E0768A}
:root[data-theme="light"]{--bg:#EEECE6;--panel:#FFF;--panel-2:#F6F4EF;--ink:#1E1811;
 --ink-2:#5B5044;--ink-3:#8C8073;--rule:#DAD5C9;--accent:#B87407;--slate:#4E606E;
 --chip:#E4E0D6;--a:#2F6F5E;--f:#B5462F;--h:#1D7A54;--b:#7A4BA8;--g:#1F6FA8;--m:#8A6D1F;--bad:#A8324A}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
 font:400 15px/1.55 ui-sans-serif,-apple-system,"Segoe UI",system-ui,sans-serif;-webkit-font-smoothing:antialiased}
.wrap{max-width:1240px;margin:0 auto;padding:0 22px 5rem}
header{padding:3rem 0 1rem}
h1{font-size:clamp(1.7rem,4vw,2.5rem);font-weight:700;letter-spacing:-.03em;margin:0 0 .5rem;line-height:1.05}
.eyebrow{font:500 .66rem/1 ui-monospace,Menlo,monospace;letter-spacing:.16em;text-transform:uppercase;
 color:var(--slate);margin-bottom:.8rem}
.sub{color:var(--ink-2);max-width:48rem;margin:0 0 .5rem}
h2{font-size:.78rem;font-weight:600;letter-spacing:.13em;text-transform:uppercase;color:var(--slate);
 margin:2.8rem 0 .7rem;font-family:ui-monospace,Menlo,monospace}
.note{font-size:.84rem;color:var(--ink-3);margin:.5rem 0 0;max-width:48rem}
.warn{border-left:2px solid var(--accent);padding:.15rem 0 .15rem 1rem;margin:1.3rem 0;
 color:var(--ink-2);font-size:.94rem;max-width:48rem}
.warn b{color:var(--ink)}
table.res{border-collapse:collapse;width:100%;max-width:52rem;margin:1rem 0;font-size:.86rem}
table.res th{text-align:left;font:600 .62rem/1 ui-monospace,Menlo,monospace;letter-spacing:.1em;
 text-transform:uppercase;color:var(--slate);padding:.5rem .7rem .5rem 0;border-bottom:1px solid var(--rule)}
table.res td{padding:.5rem .7rem .5rem 0;border-bottom:1px solid var(--rule);vertical-align:top}
table.res td.mono{font-family:ui-monospace,Menlo,monospace;font-size:.78rem;color:var(--ink-2)}
.dot{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:.45rem;vertical-align:1px}
tr.fail td{color:var(--ink-3)} .x{color:var(--bad);font-weight:600}
.bar{position:sticky;top:0;z-index:20;background:var(--bg);border-bottom:1px solid var(--rule);
 padding:.7rem 0;display:flex;gap:.9rem;flex-wrap:wrap;align-items:center}
.grp{display:flex;align-items:center;gap:.35rem}
.grp>label{font:500 .64rem/1 ui-monospace,Menlo,monospace;letter-spacing:.1em;text-transform:uppercase;color:var(--ink-3)}
button.seg{background:var(--panel-2);border:1px solid var(--rule);color:var(--ink-2);font:inherit;
 font-size:.79rem;font-weight:530;padding:.32rem .68rem;border-radius:5px;cursor:pointer;transition:.12s}
button.seg:hover{border-color:var(--accent)}
button.seg[aria-pressed=true]{background:var(--accent);border-color:var(--accent);color:#1A1408}
button.seg:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
input[type=search]{background:var(--panel-2);border:1px solid var(--rule);color:var(--ink);font:inherit;
 font-size:.82rem;padding:.34rem .6rem;border-radius:5px;min-width:150px}
.count{margin-left:auto;font:.72rem/1 ui-monospace,Menlo,monospace;color:var(--ink-3)}
.g-white{background:#fff}.g-dark{background:#0B0B0C}.g-bubble{background:#2C7DF6}.g-paper{background:#E9E4D8}
.who{font:600 .6rem/1 ui-monospace,Menlo,monospace;letter-spacing:.09em;text-transform:uppercase}
.who.a{color:var(--a)}.who.h{color:var(--h)}.who.f{color:var(--f)}.who.b{color:var(--b)}.who.g{color:var(--g)}.who.m{color:var(--m)}
.striprow{display:flex;gap:10px;align-items:flex-start;margin-bottom:7px}
.striprow .who{padding-top:15px;min-width:74px;flex:none}
.strip{border-radius:9px;padding:12px 14px;display:flex;flex-wrap:wrap;gap:9px 11px;flex:1}
.strip svg{width:16px;height:16px;flex:none;display:block}
.strip.lg svg{width:30px;height:30px}
/* hand cluster before/after */
.hands{display:grid;grid-template-columns:repeat(auto-fill,minmax(560px,1fr));gap:12px}
.hcard{background:var(--panel);border:1px solid var(--rule);border-radius:9px;padding:11px;
 display:flex;flex-direction:column;gap:8px}
.ba{display:flex;gap:5px}
.ba>div{flex:1;display:flex;flex-direction:column;gap:4px;align-items:center}
.ba .art{border-radius:6px;padding:7px;width:100%;display:flex;justify-content:center;align-items:center;gap:7px}
.ba .art svg.lg{width:56px;height:56px}.ba .art svg.sm{width:16px;height:16px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(360px,1fr));gap:12px}
.card{background:var(--panel);border:1px solid var(--rule);border-radius:9px;padding:11px;
 display:flex;flex-direction:column;gap:8px}
.card.isHand{border-color:var(--accent)}
.row5{display:flex;gap:6px}
.row5>div{flex:1;display:flex;flex-direction:column;gap:3px;align-items:center}
.row5 .art{border-radius:5px;padding:5px;width:100%;display:flex;flex-direction:column;
 justify-content:center;align-items:center;gap:4px}
.row5 .art svg.lg{width:100%;height:auto;max-width:56px}.row5 .art svg.sm{width:16px;height:16px}
.row5 .none{font:.58rem/1 ui-monospace,Menlo,monospace;color:var(--ink-3);padding:1.4rem 0}
.nm{font-size:.82rem;font-weight:600;line-height:1.25}
.rank{font:500 .6rem/1 ui-monospace,Menlo,monospace;color:var(--ink-3)}
.cp{font:.6rem/1 ui-monospace,Menlo,monospace;color:var(--slate)}
.tag{display:inline-block;font:500 .55rem/1 ui-monospace,Menlo,monospace;letter-spacing:.07em;
 text-transform:uppercase;padding:.25em .45em;border-radius:3px;background:var(--chip);color:var(--ink-3)}
.tag.hot{background:color-mix(in srgb,var(--accent) 20%,transparent);color:var(--accent)}
.hide{display:none}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
"""

JS = r"""
const D = __PAYLOAD__;
document.getElementById('kitdefs').innerHTML = D.d;
let paint='lit', ground='g-white', only=false;
const S=(b,c)=>`<svg viewBox="0 0 128 128" ${c?`class="${c}"`:''} aria-hidden="true">${b}</svg>`;
const P=o=>paint==='lit'?o.lit:o.flat;
const meta=Object.fromEntries(D.p.map(p=>[p.k,p]));

function render(){
  // strips: one row per producer, canonical order
  document.getElementById('strips').innerHTML = D.p.filter(p=>!['fable','opush','fsimp','fmod'].includes(p.k)).map(p=>
    `<div class="striprow"><span class="who ${p.cls}">${p.name}</span>
     <div class="strip ${ground}" data-ground>${
       D.g.map(g=>g.by[p.k]?S(P(g.by[p.k])):'').join('')}</div></div>`).join('');

  // hand cluster: Opus before vs Fable after
  document.getElementById('hands').innerHTML = D.g.filter(g=>g.hand).map(g=>
    `<article class="hcard"><div class="ba">
      <div><div class="art ${ground}">${S(P(g.by.opus),'lg')}${S(P(g.by.opus),'sm')}</div>
        <span class="who a">Opus v1</span></div>
      <div><div class="art ${ground}">${S(P(g.by.opush),'lg')}${S(P(g.by.opush),'sm')}</div>
        <span class="who h">Opus guided</span></div>
      <div><div class="art ${ground}">${S(P(g.by.fable),'lg')}${S(P(g.by.fable),'sm')}</div>
        <span class="who f">Fable v1</span></div>
      <div><div class="art ${ground}">${S(P(g.by.fsimp),'lg')}${S(P(g.by.fsimp),'sm')}</div>
        <span class="who f">Fable simple</span></div>
      <div><div class="art ${ground}">${S(P(g.by.fmod),'lg')}${S(P(g.by.fmod),'sm')}</div>
        <span class="who h">Fable moderate</span></div>
     </div><div><div class="nm">${g.n}</div><div class="cp">U+${g.cp.replace(/ /g,' U+')}</div></div>
    </article>`).join('');

  // full grid
  const q=document.getElementById('q').value.trim().toLowerCase();
  let n=0;
  document.getElementById('grid').innerHTML = D.g.map(g=>{
    const hit=(!q||g.n.toLowerCase().includes(q)||g.cp.toLowerCase().includes(q))&&(!only||g.hand);
    if(hit)n++;
    const cells=D.p.filter(p=>!['fable','opush','fsimp','fmod'].includes(p.k)).map(p=>{
      const src = (p.k==='opus' && g.hand && g.by.fable) ? g.by.fable : g.by[p.k];
      const lbl = (p.k==='opus' && g.hand) ? 'Opus+Fable' : p.name;
      return `<div><div class="art ${ground}">${
        src?S(P(src),'lg')+S(P(src),'sm'):'<span class="none">none</span>'}</div>
        <span class="who ${p.cls}">${lbl}</span></div>`;}).join('');
    return `<article class="card ${g.hand?'isHand':''} ${hit?'':'hide'}">
      <div class="row5">${cells}</div>
      <div><div class="rank">#${g.rank}${g.hand?' · <span class="tag hot">hand cluster</span>':''}</div>
      <div class="nm">${g.n}</div><div class="cp">U+${g.cp.replace(/ /g,' U+')}</div></div>
    </article>`;}).join('');
  document.getElementById('count').textContent=`${n} of ${D.g.length}`;
  document.querySelectorAll('[data-ground]').forEach(e=>{
    e.className=e.className.replace(/g-(white|dark|bubble|paper)/g,'').trim()+' '+ground;});
}
document.querySelectorAll('[data-paint]').forEach(x=>x.onclick=()=>{paint=x.dataset.paint;
  document.querySelectorAll('[data-paint]').forEach(y=>y.setAttribute('aria-pressed',y===x));render();});
document.querySelectorAll('[data-set-ground]').forEach(x=>x.onclick=()=>{ground=x.dataset.setGround;
  document.querySelectorAll('[data-set-ground]').forEach(y=>y.setAttribute('aria-pressed',y===x));render();});
document.getElementById('onlyhands').onclick=e=>{only=!only;
  e.currentTarget.setAttribute('aria-pressed',only);render();};
document.getElementById('q').oninput=render;
render();
"""

page = f"""<title>Core 100 — five models compared</title>
<style>{CSS}</style>
<svg id="kitdefs" width="0" height="0" style="position:absolute" aria-hidden="true"></svg>
<div class="wrap">
<header>
  <div class="eyebrow">Expose · LLP 0161 Round 2 · head-to-head</div>
  <h1>Core 100 — five models compared</h1>
  <p class="sub">Same brief, same manifest, same shared paint kit applied at render time.
  Every model authored geometry and role tags only; none of them chose a colour.</p>
</header>

<h2>Results</h2>
<table class="res">
<tr><th>Model</th><th>Effort</th><th>Coverage</th><th>Notes</th></tr>
<tr><td><span class="dot" style="background:var(--a)"></span>Claude Opus 5</td><td class="mono">xhigh</td>
  <td class="mono">100/100</td><td>Followed the manifest exactly. Weak on hands.</td></tr>
<tr><td><span class="dot" style="background:var(--f)"></span>Claude Fable 5</td><td class="mono">xhigh</td>
  <td class="mono">10 glyphs</td><td>Hand cluster only, de-prescribed brief. Falsified the occlusion premise.</td></tr>
<tr><td><span class="dot" style="background:var(--g)"></span>Grok</td><td class="mono">default</td>
  <td class="mono">100/100</td><td>Full canonical coverage, 92 primitives.</td></tr>
<tr><td><span class="dot" style="background:var(--m)"></span>Gemini Pro (latest)</td><td class="mono">via pi</td>
  <td class="mono">100/100 <span class="x">*</span></td><td>Full file coverage, but several non-face glyphs
  are wrong — 💯 and 💥 render as plain faces, 🤝 as an arrow. Coverage is not correctness.</td></tr>
<tr><td><span class="dot" style="background:var(--b)"></span>GPT-5.6-sol</td><td class="mono">xhigh</td>
  <td class="mono">76/100</td><td>Re-derived its own glyph list, then reported exact conformance.</td></tr>
<tr class="fail"><td><span class="dot" style="background:var(--ink-3)"></span>Kimi K3</td><td class="mono">default</td>
  <td class="mono x">0/100</td><td>Reasoned about path data in prose for 154&nbsp;KB of log and never wrote a file.</td></tr>
</table>
<p class="note">Zero rule violations across every set that produced output — no colours, gradients,
filters, or opacity anywhere. The contract held for all of them. Note what that does <em>not</em>
mean: the machine-checkable gates pass on a glyph that is drawn wrong, which is how Gemini reaches
100/100 while several of its symbols are placeholder faces. Scroll the grid and compare columns —
that is the only check that catches it.</p>

<div class="warn">
  <p><b>Two caveats before you read the pictures.</b> Codex re-derived its own Core 100 rather than
  taking the manifest's, so only 76 glyphs are a like-for-like comparison and it shows blanks
  elsewhere. And Fable ran a <b>different, de-prescribed brief</b> on ten glyphs only — its
  documented failure mode is that over-prescriptive specs reduce its output quality, so reusing the
  Core 100 spec verbatim would have tested the prompt rather than the model.</p>
  <p>Kimi is the one result I would not score. It rejects its own permission flags when run
  single-prompt, so its failure may be a harness artifact rather than a capability result.</p>
</div>

<div class="bar">
  <div class="grp"><label>Paint</label>
    <button class="seg" data-paint="lit" aria-pressed="true">Lit</button>
    <button class="seg" data-paint="flat" aria-pressed="false">Flat</button></div>
  <div class="grp"><label>Ground</label>
    <button class="seg" data-set-ground="g-white" aria-pressed="true">White</button>
    <button class="seg" data-set-ground="g-dark" aria-pressed="false">Black</button>
    <button class="seg" data-set-ground="g-bubble" aria-pressed="false">Bubble</button>
    <button class="seg" data-set-ground="g-paper" aria-pressed="false">Paper</button></div>
  <div class="grp"><button class="seg" id="onlyhands" aria-pressed="false">Hand cluster only</button></div>
  <div class="grp"><label>Find</label>
    <input type="search" id="q" placeholder="name or codepoint" aria-label="Filter"></div>
  <div class="count" id="count"></div>
</div>

<h2>The hand cluster — the premise that got falsified</h2>
<p class="note" style="margin-bottom:1rem">Ten glyphs failed the same way: a hand in the same hue
family as the face it sits on has almost no read at 16&nbsp;px. The first pass concluded no
geometric fix existed and bet on the kit's occlusion rim to separate them. Fable implemented that
bet, rendered it, and showed the rim band is about one unit at 16&nbsp;px — sub-pixel, no effect;
at double strength it registers but reads as a pasted-on seam at 128&nbsp;px, the exact failure the
spec forbids. The fix is geometry and hue tags: hands overlapping the face become a different hue
family, and 🤫 gets a full-width mouth so the visible dash <em>beside</em> the finger is what says
shush rather than nose.</p>
<div class="hands" id="hands"></div>
<p class="note"><b>Then the register went too far, and came back.</b> Guidance pushing anatomical
detail — fingertip ratios, knuckle arcs, joint hints — produced long thin splayed digits that read
as spidery at emoji scale. Two further passes tested the correction from opposite sides:
<em>simple</em> (fewer, fatter, may drop below five digits) and <em>moderate</em> (five digits,
properly formed, no fussiness). Moderate wins nearly across the board. Simple's own brief warned it
about regressing to lumps, and on 🫢 and 🤭 it did — a hand with no digit definition is a featureless
lobe no matter how well posed.</p>
<p class="note">One confound worth stating: moderate changed <em>two</em> things, adopting orange
over amber as well as the digit register, so its margin is not purely the register. The places the
register alone is visible are 🫢 and 🤭, where simple keeps a plain lobe and moderate shows a hand —
that difference is digits, not hue.</p>
<p class="note">The line both passes converged on, from opposite directions: fat beats true. Digits
around 2.5–3:1 length-to-width with one generous tip radius read as hands; past that, or the moment
tips stagger into independent wavy curves, they read as spiders. 🫡 remains weakest at 16&nbsp;px in
every version — salute is weak at 16&nbsp;px in every vendor's set.</p>

<h2>At 16 px — the deciding view</h2>
<div id="strips"></div>
<p class="note">Same glyphs, same order, same paint. Per LLP 0161 this is where judgement belongs —
the grid below is triage. The Opus row still shows its original hands; the fixed versions are in
the cluster above and in the grid.</p>

<h2>Every glyph, every model</h2>
<p class="note" style="margin-bottom:.8rem">Hand-cluster cards are outlined and show Fable's fix in
the Opus column. Blanks are glyphs Codex chose not to draw.</p>
<div class="grid" id="grid"></div>
</div>
<script>{JS.replace('__PAYLOAD__', PAYLOAD)}</script>
"""

open(sys.argv[1], "w").write(page)
print("producers=%d glyphs=%d -> %s (%d KB)"
      % (len(PRODUCERS), len(glyphs), sys.argv[1], len(page) // 1024), file=sys.stderr)
