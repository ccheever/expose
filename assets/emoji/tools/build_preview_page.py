#!/usr/bin/env python3
"""Emit the self-contained Core 100 preview page."""
import json, sys, html
from build_preview import main as build

glyphs, defs = build()
PAYLOAD = json.dumps({"g": glyphs, "d": defs})

CSS = """
:root{
  --bg:#EEECE6; --panel:#FFFFFF; --panel-2:#F6F4EF; --ink:#1E1811; --ink-2:#5B5044;
  --ink-3:#8C8073; --rule:#DAD5C9; --accent:#B87407; --slate:#4E606E; --chip:#E4E0D6;
}
@media (prefers-color-scheme:dark){:root{
  --bg:#14110C; --panel:#1D1912; --panel-2:#241F17; --ink:#EDE7DC; --ink-2:#B0A695;
  --ink-3:#7C7263; --rule:#312A21; --accent:#F0A317; --slate:#93AABB; --chip:#2A241B;
}}
:root[data-theme="dark"]{
  --bg:#14110C; --panel:#1D1912; --panel-2:#241F17; --ink:#EDE7DC; --ink-2:#B0A695;
  --ink-3:#7C7263; --rule:#312A21; --accent:#F0A317; --slate:#93AABB; --chip:#2A241B;
}
:root[data-theme="light"]{
  --bg:#EEECE6; --panel:#FFFFFF; --panel-2:#F6F4EF; --ink:#1E1811; --ink-2:#5B5044;
  --ink-3:#8C8073; --rule:#DAD5C9; --accent:#B87407; --slate:#4E606E; --chip:#E4E0D6;
}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
  font:400 15px/1.55 ui-sans-serif,-apple-system,"Segoe UI",system-ui,sans-serif;
  -webkit-font-smoothing:antialiased}
.mono,.cp,.prim,.count{font-family:ui-monospace,"SF Mono",SFMono-Regular,Menlo,monospace}
.wrap{max-width:1180px;margin:0 auto;padding:0 22px 5rem}
header{padding:3.2rem 0 1.4rem}
h1{font-size:clamp(1.7rem,4vw,2.5rem);font-weight:700;letter-spacing:-.03em;margin:0 0 .5rem;line-height:1.05}
.sub{color:var(--ink-2);max-width:44rem;margin:0 0 .3rem;font-size:1rem}
.eyebrow{font:500 .66rem/1 ui-monospace,Menlo,monospace;letter-spacing:.16em;
  text-transform:uppercase;color:var(--slate);margin-bottom:.85rem}
h2{font-size:.78rem;font-weight:600;letter-spacing:.13em;text-transform:uppercase;
  color:var(--slate);margin:2.6rem 0 .8rem;font-family:ui-monospace,Menlo,monospace}

/* controls */
.bar{position:sticky;top:0;z-index:20;background:var(--bg);
  border-bottom:1px solid var(--rule);padding:.7rem 0;margin-bottom:.4rem;
  display:flex;gap:.9rem;flex-wrap:wrap;align-items:center}
.grp{display:flex;align-items:center;gap:.35rem}
.grp>label{font:500 .64rem/1 ui-monospace,Menlo,monospace;letter-spacing:.1em;
  text-transform:uppercase;color:var(--ink-3);margin-right:.15rem}
button.seg{background:var(--panel-2);border:1px solid var(--rule);color:var(--ink-2);
  font:inherit;font-size:.79rem;font-weight:530;padding:.32rem .68rem;border-radius:5px;
  cursor:pointer;transition:background .12s,color .12s,border-color .12s}
button.seg:hover{border-color:var(--accent)}
button.seg[aria-pressed="true"]{background:var(--accent);border-color:var(--accent);color:#1A1408}
button.seg:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
input[type=search]{background:var(--panel-2);border:1px solid var(--rule);color:var(--ink);
  font:inherit;font-size:.82rem;padding:.34rem .6rem;border-radius:5px;min-width:170px}
input[type=search]:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
.count{margin-left:auto;font-size:.72rem;color:var(--ink-3);letter-spacing:.04em}

/* grounds */
.g-white{background:#fff}.g-dark{background:#0B0B0C}
.g-bubble{background:#2C7DF6}.g-paper{background:#E9E4D8}

/* strips */
.strip{border-radius:9px;padding:14px 16px;display:flex;flex-wrap:wrap;
  gap:10px 12px;align-items:center;overflow-x:auto}
.strip svg{width:16px;height:16px;flex:none;display:block}
.strip.lg svg{width:24px;height:24px}
.note{font-size:.82rem;color:var(--ink-3);margin:.5rem 0 0;max-width:44rem}

/* running text */
.sent{border-radius:9px;padding:.85rem 1.1rem;margin-bottom:.5rem;
  font-size:1.02rem;line-height:1.75;color:#15130F}
.g-dark .sent,.sent.on-dark{color:#EDE7DC}
.sent svg{width:1.15em;height:1.15em;vertical-align:-.22em;margin:0 .06em}

/* grid */
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(184px,1fr));gap:12px}
.card{background:var(--panel);border:1px solid var(--rule);border-radius:9px;
  padding:11px;display:flex;flex-direction:column;gap:8px}
.card .art{display:flex;gap:7px;align-items:center}
.card .art .big{border-radius:6px;padding:7px;flex:1;display:flex;justify-content:center}
.card .art .big svg{width:100%;height:auto;max-width:96px;display:block}
.card .art .tiny{border-radius:5px;padding:6px 5px;display:flex;flex-direction:column;gap:6px;align-items:center}
.card .art .tiny svg{width:16px;height:16px;display:block}
.card .art .tiny svg.m{width:24px;height:24px}
.rank{font:500 .62rem/1 ui-monospace,Menlo,monospace;color:var(--ink-3);letter-spacing:.06em}
.nm{font-size:.83rem;font-weight:600;line-height:1.25;letter-spacing:-.005em}
.cp{font-size:.62rem;color:var(--slate);letter-spacing:.05em}
.brief{font-size:.75rem;color:var(--ink-2);line-height:1.42}
.prim{font-size:.6rem;color:var(--ink-3);line-height:1.5;word-break:break-word}
.tag{display:inline-block;font:500 .56rem/1 ui-monospace,Menlo,monospace;letter-spacing:.08em;
  text-transform:uppercase;padding:.25em .45em;border-radius:3px;background:var(--chip);color:var(--ink-3)}
.tag.std{color:var(--accent)}
.dupe{color:var(--accent)}
.hide{display:none}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
"""

JS = r"""
const DATA = __PAYLOAD__;
document.getElementById('kitdefs').innerHTML = DATA.d;
let paint = 'lit', ground = 'g-white';

const svg = (b, cls) =>
  `<svg viewBox="0 0 128 128" ${cls?`class="${cls}"`:''} aria-hidden="true">${b}</svg>`;

function bodyOf(g){ return paint === 'lit' ? g.lit : g.flat; }

function renderStrips(){
  const list = DATA.g;
  document.getElementById('strip16').innerHTML = list.map(g=>svg(bodyOf(g))).join('');
  document.getElementById('strip24').innerHTML = list.map(g=>svg(bodyOf(g))).join('');
  const by = {}; DATA.g.forEach(g=>by[g.cp]=g);
  document.querySelectorAll('.sent').forEach(s=>{
    s.innerHTML = s.dataset.tpl.replace(/\{([0-9A-F ]+)\}/g, (m,cp)=>
      by[cp] ? svg(bodyOf(by[cp])) : '');
  });
}

function renderGrid(){
  const q = document.getElementById('q').value.trim().toLowerCase();
  const seen = {};
  DATA.g.forEach(g => seen[g.brief] = (seen[g.brief]||0)+1);
  let shown = 0;
  document.getElementById('grid').innerHTML = DATA.g.map(g=>{
    const hit = !q || g.name.toLowerCase().includes(q) || g.cp.toLowerCase().includes(q)
             || (g.brief||'').toLowerCase().includes(q);
    if(hit) shown++;
    const generic = seen[g.brief] > 1;
    return `<article class="card ${hit?'':'hide'}">
      <div class="art">
        <div class="big ${ground}">${svg(bodyOf(g))}</div>
        <div class="tiny ${ground}">${svg(bodyOf(g),'m')}${svg(bodyOf(g))}</div>
      </div>
      <div>
        <div class="rank">#${g.rank}</div>
        <div class="nm">${g.name}</div>
        <div class="cp">U+${g.cp.replace(/_/g,' U+')}</div>
      </div>
      <div class="brief ${generic?'dupe':''}">${g.brief||''}${generic?' <span class="tag">shared brief</span>':''}</div>
      <div><span class="tag ${g.composed?'':'std'}">${g.composed?'composed':'standalone'}</span></div>
    </article>`;
  }).join('');
  document.getElementById('count').textContent =
    shown === DATA.g.length ? `${DATA.g.length} glyphs` : `${shown} of ${DATA.g.length}`;
}

function applyGround(){
  document.querySelectorAll('[data-ground]').forEach(el=>{
    el.className = el.className.replace(/g-(white|dark|bubble|paper)/g,'').trim()+' '+ground;
  });
  document.querySelectorAll('.sent').forEach(s=>
    s.classList.toggle('on-dark', ground==='g-dark'||ground==='g-bubble'));
}

document.querySelectorAll('[data-paint]').forEach(b=>b.onclick=()=>{
  paint=b.dataset.paint;
  document.querySelectorAll('[data-paint]').forEach(x=>x.setAttribute('aria-pressed', x===b));
  renderStrips(); renderGrid();
});
document.querySelectorAll('[data-set-ground]').forEach(b=>b.onclick=()=>{
  ground=b.dataset.setGround;
  document.querySelectorAll('[data-set-ground]').forEach(x=>x.setAttribute('aria-pressed', x===b));
  applyGround(); renderGrid();
});
document.getElementById('q').oninput = renderGrid;

renderStrips(); renderGrid(); applyGround();
"""

SENTENCES = [
    ("Nice work today {1F602} thanks for pushing that through {1F44D} see you tomorrow {1F44B}"),
    ("that meeting was rough {1F62D} but we got there {1F4AA} appreciate the backup {1F64F}"),
    ("wait what {1F62E} no way {1F631} I am completely done {1F480}"),
    ("congrats!! {1F929} so happy for you {1F970} you earned this {2764 FE0F}"),
]

page = f"""<title>Exposure Emoji — Core 100</title>
<style>{CSS}</style>
<svg id="kitdefs" width="0" height="0" style="position:absolute" aria-hidden="true"></svg>
<div class="wrap">
<header>
  <div class="eyebrow">Expose · LLP 0095 · Core 100</div>
  <h1>Exposure Emoji — Core 100</h1>
  <p class="sub">Every glyph is geometry plus role tags; the light comes from one shared
  paint kit applied at render time. Nothing here chose its own colour. Switch to
  <b>Flat</b> to see the raw silhouettes underneath the material.</p>
  <p class="sub" style="color:var(--ink-3);font-size:.88rem">81 of 100 are compositions over a
  92-primitive face library — the head is a single shared asset, not redrawn 81 times.</p>
</header>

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
    <input type="search" id="q" placeholder="name or codepoint" aria-label="Filter glyphs"></div>
  <div class="count" id="count"></div>
</div>

<h2>At 16 px — read this first</h2>
<div class="strip g-white" data-ground id="strip16"></div>
<p class="note">The binding constraint. Emoji live inline in text, and a set that only works
on a specimen grid does not work. Per LLP 0161 the grid below is triage; judgements belong
here and in running text.</p>

<h2>At 24 px</h2>
<div class="strip lg g-white" data-ground id="strip24"></div>

<h2>In running text</h2>
{''.join(f'<div class="sent g-white" data-ground data-tpl="{html.escape(s, quote=True)}"></div>' for s in SENTENCES)}

<h2>All 100, by usage rank</h2>
<div class="grid" id="grid"></div>
</div>
<script>{JS.replace('__PAYLOAD__', PAYLOAD)}</script>
"""

open(sys.argv[1], "w").write(page)
print("wrote %s (%d KB)" % (sys.argv[1], len(page) // 1024), file=sys.stderr)
