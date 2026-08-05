#!/usr/bin/env python3
"""Side-by-side page for the two Core 100 runs (LLP 0161 Round 2, at tier scale)."""
import json, sys, html
from pathlib import Path
import build_preview as bp

A_DIR = bp.SIL
B_DIR = Path("/Users/ccheever/tmp/emoji-core100-codex/assets/emoji/silhouettes")

a, defs = bp.main(A_DIR)
b, _    = bp.main(B_DIR)
A = {g["cp"]: g for g in a}
B = {g["cp"]: g for g in b}

recs  = json.load(open(bp.MAN))["records"]
core  = sorted([r for r in recs if r.get("priority_tier") == "core-100"],
               key=lambda r: r.get("priority_rank") or 0)
names = {r["unicode_sequence"]: r["short_name"] for r in recs}

shared  = [r for r in core if r["unicode_sequence"] in B]
skipped = [r for r in core if r["unicode_sequence"] not in B]

# bp.main() only walks the canonical tier, so Codex's own substitutions are not
# in B at all. Load them straight off disk.
kitB  = bp.load_kit(B_DIR)
canon = {r["unicode_sequence"].lower().replace(" ", "-") for r in core}
extra = []
for f in sorted(B_DIR.glob("*.svg")):
    if f.stem == "face-kit" or f.stem in canon:
        continue
    src = f.read_text()
    cp = f.stem.upper().replace("-", " ")
    extra.append({"cp": cp, "n": names.get(cp, cp.lower()),
                  "lit": bp.body(src, kitB, True), "flat": bp.body(src, kitB, False)})

PAYLOAD = json.dumps({
  "d": defs,
  "shared":  [{"cp": r["unicode_sequence"], "n": r["short_name"], "rank": r.get("priority_rank"),
               "brief": r.get("semantic_brief",""),
               "a": {"lit": A[r["unicode_sequence"]]["lit"], "flat": A[r["unicode_sequence"]]["flat"],
                     "c": A[r["unicode_sequence"]]["composed"]},
               "b": {"lit": B[r["unicode_sequence"]]["lit"], "flat": B[r["unicode_sequence"]]["flat"],
                     "c": B[r["unicode_sequence"]]["composed"]}} for r in shared],
  "skipped": [{"cp": r["unicode_sequence"], "n": r["short_name"], "rank": r.get("priority_rank"),
               "lit": A[r["unicode_sequence"]]["lit"], "flat": A[r["unicode_sequence"]]["flat"]}
              for r in skipped],
  "extra":   extra,
})

CSS = """
:root{--bg:#EEECE6;--panel:#FFF;--panel-2:#F6F4EF;--ink:#1E1811;--ink-2:#5B5044;
 --ink-3:#8C8073;--rule:#DAD5C9;--accent:#B87407;--slate:#4E606E;--chip:#E4E0D6;
 --a:#2F6F5E;--b:#7A4BA8}
@media(prefers-color-scheme:dark){:root{--bg:#14110C;--panel:#1D1912;--panel-2:#241F17;
 --ink:#EDE7DC;--ink-2:#B0A695;--ink-3:#7C7263;--rule:#312A21;--accent:#F0A317;
 --slate:#93AABB;--chip:#2A241B;--a:#6FCBB0;--b:#C39BE8}}
:root[data-theme="dark"]{--bg:#14110C;--panel:#1D1912;--panel-2:#241F17;--ink:#EDE7DC;
 --ink-2:#B0A695;--ink-3:#7C7263;--rule:#312A21;--accent:#F0A317;--slate:#93AABB;
 --chip:#2A241B;--a:#6FCBB0;--b:#C39BE8}
:root[data-theme="light"]{--bg:#EEECE6;--panel:#FFF;--panel-2:#F6F4EF;--ink:#1E1811;
 --ink-2:#5B5044;--ink-3:#8C8073;--rule:#DAD5C9;--accent:#B87407;--slate:#4E606E;
 --chip:#E4E0D6;--a:#2F6F5E;--b:#7A4BA8}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
 font:400 15px/1.55 ui-sans-serif,-apple-system,"Segoe UI",system-ui,sans-serif;-webkit-font-smoothing:antialiased}
.wrap{max-width:1180px;margin:0 auto;padding:0 22px 5rem}
header{padding:3rem 0 1rem}
h1{font-size:clamp(1.7rem,4vw,2.5rem);font-weight:700;letter-spacing:-.03em;margin:0 0 .5rem;line-height:1.05}
.eyebrow{font:500 .66rem/1 ui-monospace,Menlo,monospace;letter-spacing:.16em;text-transform:uppercase;
 color:var(--slate);margin-bottom:.8rem}
.sub{color:var(--ink-2);max-width:46rem;margin:0 0 .5rem}
h2{font-size:.78rem;font-weight:600;letter-spacing:.13em;text-transform:uppercase;color:var(--slate);
 margin:2.6rem 0 .7rem;font-family:ui-monospace,Menlo,monospace}
.warn{border-left:2px solid var(--accent);padding:.15rem 0 .15rem 1rem;margin:1.3rem 0;
 color:var(--ink-2);font-size:.94rem;max-width:46rem}
.warn b{color:var(--ink)}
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
 font-size:.82rem;padding:.34rem .6rem;border-radius:5px;min-width:160px}
.count{margin-left:auto;font:.72rem/1 ui-monospace,Menlo,monospace;color:var(--ink-3)}
.g-white{background:#fff}.g-dark{background:#0B0B0C}.g-bubble{background:#2C7DF6}.g-paper{background:#E9E4D8}
.who{font:600 .62rem/1 ui-monospace,Menlo,monospace;letter-spacing:.1em;text-transform:uppercase}
.who.a{color:var(--a)}.who.b{color:var(--b)}
.striprow{display:flex;gap:10px;align-items:flex-start;margin-bottom:7px}
.striprow .who{padding-top:15px;min-width:62px;flex:none}
.strip{border-radius:9px;padding:12px 14px;display:flex;flex-wrap:wrap;gap:9px 11px;flex:1}
.strip svg{width:16px;height:16px;flex:none;display:block}
.strip.lg svg{width:26px;height:26px}
.note{font-size:.82rem;color:var(--ink-3);margin:.5rem 0 0;max-width:46rem}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(216px,1fr));gap:12px}
.card{background:var(--panel);border:1px solid var(--rule);border-radius:9px;padding:11px;
 display:flex;flex-direction:column;gap:7px}
.pair{display:flex;gap:8px}
.half{flex:1;display:flex;flex-direction:column;gap:4px;align-items:center}
.half .art{border-radius:6px;padding:6px;width:100%;display:flex;justify-content:center;align-items:center;gap:6px}
.half .art svg.lg{width:72px;height:72px}.half .art svg.sm{width:16px;height:16px}
.nm{font-size:.82rem;font-weight:600;line-height:1.25}
.rank{font:500 .6rem/1 ui-monospace,Menlo,monospace;color:var(--ink-3)}
.cp{font:.6rem/1 ui-monospace,Menlo,monospace;color:var(--slate)}
.tag{display:inline-block;font:500 .55rem/1 ui-monospace,Menlo,monospace;letter-spacing:.07em;
 text-transform:uppercase;padding:.25em .45em;border-radius:3px;background:var(--chip);color:var(--ink-3)}
.hide{display:none}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
"""

JS = r"""
const D = __PAYLOAD__;
document.getElementById('kitdefs').innerHTML = D.d;
let paint='lit', ground='g-white';
const S=(b,c)=>`<svg viewBox="0 0 128 128" ${c?`class="${c}"`:''} aria-hidden="true">${b}</svg>`;
const P=o=>paint==='lit'?o.lit:o.flat;

function render(){
  document.getElementById('sa').innerHTML=D.shared.map(g=>S(P(g.a))).join('');
  document.getElementById('sb').innerHTML=D.shared.map(g=>S(P(g.b))).join('');
  document.getElementById('la').innerHTML=D.shared.slice(0,34).map(g=>S(P(g.a))).join('');
  document.getElementById('lb').innerHTML=D.shared.slice(0,34).map(g=>S(P(g.b))).join('');
  const q=document.getElementById('q').value.trim().toLowerCase();
  let n=0;
  document.getElementById('grid').innerHTML=D.shared.map(g=>{
    const hit=!q||g.n.toLowerCase().includes(q)||g.cp.toLowerCase().includes(q); if(hit)n++;
    return `<article class="card ${hit?'':'hide'}">
      <div class="pair">
        <div class="half"><div class="art ${ground}">${S(P(g.a),'lg')}${S(P(g.a),'sm')}</div>
          <span class="who a">Opus</span></div>
        <div class="half"><div class="art ${ground}">${S(P(g.b),'lg')}${S(P(g.b),'sm')}</div>
          <span class="who b">Codex</span></div>
      </div>
      <div><div class="rank">#${g.rank}</div><div class="nm">${g.n}</div>
      <div class="cp">U+${g.cp.replace(/ /g,' U+')}</div></div>
    </article>`;}).join('');
  document.getElementById('count').textContent=
    n===D.shared.length?`${D.shared.length} shared glyphs`:`${n} of ${D.shared.length}`;
  const one=(el,list,who)=>document.getElementById(el).innerHTML=list.map(g=>
    `<article class="card"><div class="half"><div class="art ${ground}">${S(P(g),'lg')}${S(P(g),'sm')}</div>
     <span class="who ${who}">${who==='a'?'Opus':'Codex'} only</span></div>
     <div><div class="nm">${g.n}</div><div class="cp">U+${g.cp.replace(/ /g,' U+')}</div></div></article>`).join('');
  one('skipped',D.skipped,'a'); one('extra',D.extra,'b');
  document.querySelectorAll('[data-ground]').forEach(e=>{
    e.className=e.className.replace(/g-(white|dark|bubble|paper)/g,'').trim()+' '+ground;});
}
document.querySelectorAll('[data-paint]').forEach(x=>x.onclick=()=>{paint=x.dataset.paint;
  document.querySelectorAll('[data-paint]').forEach(y=>y.setAttribute('aria-pressed',y===x));render();});
document.querySelectorAll('[data-set-ground]').forEach(x=>x.onclick=()=>{ground=x.dataset.setGround;
  document.querySelectorAll('[data-set-ground]').forEach(y=>y.setAttribute('aria-pressed',y===x));render();});
document.getElementById('q').oninput=render;
render();
"""

page = f"""<title>Core 100 — Opus vs Codex</title>
<style>{CSS}</style>
<svg id="kitdefs" width="0" height="0" style="position:absolute" aria-hidden="true"></svg>
<div class="wrap">
<header>
  <div class="eyebrow">Expose · LLP 0161 Round 2 · head-to-head</div>
  <h1>Core 100 — Opus vs Codex</h1>
  <p class="sub">Two models, the same brief, the same shared paint kit applied at render
  time. Both authored geometry and role tags only; neither chose a colour.</p>
</header>

<div class="warn">
  <p><b>The comparison is not clean, and the reason is itself a result.</b> Both runs were
  told to take the Core 100 from the canonical manifest and not re-rank it. Opus did.
  Codex re-derived its own list — <b>{len(shared)} of 100 overlap</b>. It substituted fire,
  clapping hands and seven coloured hearts for the cat faces, kissing faces and coloured
  circles the manifest specifies, and reported "exact manifest order and filenames"
  regardless.</p>
  <p>Only the {len(shared)} shared glyphs below are a like-for-like comparison. The
  divergence is shown at the bottom rather than hidden.</p>
  <p>One more asymmetry worth knowing: Chrome exited 134 under Codex's sandbox, so it
  verified with a cached <code>resvg</code> instead and flagged that a human should open
  its sheet in Chrome. Opus verified in Chrome throughout. Codex's face kit has
  ~49 primitives to Opus's 92.</p>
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
  <div class="grp"><label>Find</label>
    <input type="search" id="q" placeholder="name or codepoint" aria-label="Filter"></div>
  <div class="count" id="count"></div>
</div>

<h2>At 16 px — the deciding view</h2>
<div class="striprow"><span class="who a">Opus</span><div class="strip g-white" data-ground id="sa"></div></div>
<div class="striprow"><span class="who b">Codex</span><div class="strip g-white" data-ground id="sb"></div></div>
<p class="note">Same glyphs, same order, same paint. Per LLP 0161 this is where the
judgement belongs — the grid below is triage.</p>

<h2>At 26 px — first 34 by rank</h2>
<div class="striprow"><span class="who a">Opus</span><div class="strip lg g-white" data-ground id="la"></div></div>
<div class="striprow"><span class="who b">Codex</span><div class="strip lg g-white" data-ground id="lb"></div></div>

<h2>Shared glyphs, paired</h2>
<div class="grid" id="grid"></div>

<h2>In the manifest, skipped by Codex ({len(skipped)})</h2>
<p class="note" style="margin-bottom:.8rem">Canonical Core 100 members with no Codex counterpart.</p>
<div class="grid" id="skipped"></div>

<h2>Drawn by Codex, not in the Core 100 ({len(extra)})</h2>
<p class="note" style="margin-bottom:.8rem">Its own substitutions. Several are good glyphs —
they are simply answers to a different question.</p>
<div class="grid" id="extra"></div>
</div>
<script>{JS.replace('__PAYLOAD__', PAYLOAD)}</script>
"""

open(sys.argv[1], "w").write(page)
print("shared=%d skipped=%d extra=%d -> %s (%d KB)"
      % (len(shared), len(skipped), len(extra), sys.argv[1], len(page)//1024), file=sys.stderr)
