#!/usr/bin/env python3
"""Generate A1/A2/A3 editable proofs and product-renderer comparison sheets.

@ref LLP 0092#fresh-letterform-study-a1 — compare actual contours at fixed metrics.
@ref LLP 0092#helvetica-and-san-francisco-direction-a3 — include changed proportions.
"""
import argparse
import hashlib
import html
import json
from pathlib import Path
import subprocess
import tempfile

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'fonts/exposure-sans/average'
EDITION = 'A1'

def previous_font():
    return '../a2/ExposureSans-A2.ttf' if EDITION == 'A3' else '../ExposureSans-A1.ttf'

EDITS = {
    'a': ('A softer exit', 'A small curved foot replaces the square bottom corner. The upper hook has a flatter cut.'),
    'c': ('Quieter terminals', 'Flatter cuts and a slight cutback change the opening while retaining the bowl.'),
    'e': ('A lower crossbar', 'The bar moves down as a unit, preserving thickness; the lower terminal becomes flatter.'),
    'g': ('A shorter descent', 'The descending bowl lifts slightly. Its horizontal stroke keeps its thickness.'),
    's': ('A calmer spine', 'Flatter terminal cuts and a less diagonal center make the curve feel slightly steadier.'),
    'r': ('A quieter shoulder', 'A flatter crown and shorter overhang reduce the prominence of the shoulder.'),
    'n': ('A broader transition', 'Small changes to the shoulder handles broaden its turn without moving the stems.'),
}


def outline_cards(edits=None):
    font = TTFont(OUT/f'ExposureSans-{EDITION}.ttf')
    sets = [font.getGlyphSet(location={'wght':400,'opsz':14,'FORM':v}) for v in [0,100]]
    if EDITION == 'A3':
        previous = TTFont(OUT/previous_font())
        sets[0] = previous.getGlyphSet(location={'wght':400,'opsz':14,'FORM':100})
    cards = []
    for ch,(title,description) in (edits or EDITS).items():
        name = font.getBestCmap()[ord(ch)]
        paths=[]
        for glyphs in sets:
            pen=SVGPathPen(glyphs);glyphs[name].draw(pen);paths.append(pen.getCommands())
        width = max(1400, font['hmtx'][name][0]+140) if EDITION != 'A1' else 1400
        height,baseline = (2250,1750) if EDITION != 'A1' else (1750,1300)
        svg = (f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="'+html.escape(ch)+' contour comparison">'
               f'<path d="M0 {baseline}H{width} M0 {baseline-1082}H{width}" stroke="var(--line)" stroke-width="5"/>'
               f'<g transform="translate(70 {baseline}) scale(1 -1)">'
               '<path class="new-outline" d="'+paths[1]+'"/>'
               '<path class="old-outline" d="'+paths[0]+'"/></g></svg>')
        cards.append('<article class="glyph-card">'+svg+'<h3>'+html.escape(ch)+' · '+title+'</h3><p>'+description+'</p></article>')
    return ''.join(cards)


def write_html():
    template = r'''<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Exposure Sans A1 — Letterform study</title>
<style>
@font-face{font-family:A1;src:url('ExposureSans-A1.woff2') format('woff2');font-weight:100 900;font-display:swap}
@font-face{font-family:InterReference;src:url('sources/InterVariable.ttf');font-weight:100 900}
@font-face{font-family:GeistReference;src:url('sources/GeistVariable.ttf');font-weight:100 900}
:root{--bg:#f8f7f4;--paper:#fff;--ink:#20211f;--muted:#686a64;--line:#dddeda;--accent:#ad4827;--size:17px;--weight:400;--form:100;--opsz:17}
body.dark{--bg:#191b1a;--paper:#222523;--ink:#ebede8;--muted:#a6ada5;--line:#424941;--accent:#efab87}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.5 system-ui,sans-serif}
main{max-width:1280px;margin:auto;padding:44px 34px 70px}a{color:inherit;text-underline-offset:4px}
header{max-width:900px}h1{font:500 clamp(32px,5vw,62px)/1.12 A1;margin:18px 0}h2{font-size:21px;font-weight:550;margin:0}h3{font-size:14px;margin:0 0 7px}
.eyebrow{text-transform:uppercase;letter-spacing:.1em;font-size:11px;color:var(--accent);font-weight:650}.intro{font-size:17px;max-width:720px}.credit{font-size:12px;color:var(--muted)}
.toolbar{display:flex;gap:25px;flex-wrap:wrap;padding:22px 0;margin:28px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line);align-items:center}
label{display:block;font-size:12px}label span{display:block;margin-bottom:5px}input[type=range]{accent-color:var(--accent);width:150px}output{font-variant-numeric:tabular-nums}
select,button{background:var(--paper);color:var(--ink);border:1px solid var(--line);border-radius:5px;padding:8px 10px;font:inherit}button{cursor:pointer}
.section-head{display:flex;justify-content:space-between;gap:20px;align-items:baseline;margin:38px 0 14px}.section-head p{color:var(--muted);margin:0;font-size:12px}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:18px}.panel{background:var(--paper);padding:25px 28px;border:1px solid var(--line);border-radius:6px;min-width:0}
.caption{font-size:11px;color:var(--muted);text-transform:uppercase;letter-spacing:.07em;margin:0 0 19px}.type{font-family:A1;font-size:var(--size);font-weight:var(--weight);font-optical-sizing:none;font-variation-settings:'wght' var(--weight),'opsz' var(--opsz),'FORM' var(--form);line-height:1.55;overflow-wrap:anywhere;white-space:pre-wrap;margin:0}.control{font-variation-settings:'wght' var(--weight),'opsz' var(--opsz),'FORM' 0}
[contenteditable]{outline-offset:8px}.ui-title{font-family:A1;font-size:24px;font-weight:600;margin:4px 0 16px}.ui-row{padding:12px 0;border-top:1px solid var(--line);display:flex;justify-content:space-between;gap:20px}.ui-copy{font-family:A1;font-variation-settings:'FORM' var(--form);font-size:15px}.sub{font-size:13px;color:var(--muted);margin:3px 0 0}
.glyphs{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}.glyph-card{background:var(--paper);border:1px solid var(--line);padding:18px;border-radius:6px}.glyph-card svg{width:100%;height:235px}.glyph-card p{font-size:12px;color:var(--muted);margin:0}.new-outline{fill:var(--ink)}.old-outline{fill:none;stroke:var(--accent);stroke-width:5;opacity:.9}body.no-overlay .old-outline{display:none}
.reference{display:grid;grid-template-columns:repeat(2,1fr);gap:18px}.reference .type{font-variation-settings:'wght' var(--weight),'opsz' var(--opsz)}
.reference small{color:var(--muted)}.downloads{display:flex;gap:20px;flex-wrap:wrap;margin:25px 0}.render{width:100%;height:auto;border:1px solid var(--line)}
footer{border-top:1px solid var(--line);padding-top:22px;margin-top:38px;color:var(--muted);font-size:12px}
@media(max-width:760px){main{padding:28px 18px}.pair,.reference{grid-template-columns:1fr}.glyphs{grid-template-columns:repeat(2,1fr)}.panel{padding:20px}.section-head{display:block}.section-head p{margin-top:7px}.glyph-card svg{height:190px}}
</style><main>
<header><div class="eyebrow">Exposure Sans · A1 / Letterform study</div><h1>Just a little of its own.</h1>
<p class="intro">An ordinary, quiet sans with a small amount of individuality in its curves, joins and terminals. Familiar in a paragraph; a little different when you look closely.</p>
<p class="credit">Derived from Inter by Rasmus Andersson and The Inter Project Authors, © 2016, SIL OFL 1.1. Geist, San Francisco and Helvetica inform the study. This is a first contour experiment.</p></header>
<div class="toolbar">
<label><span>Letterform changes · <output id="formValue">100%</output></span><input id="form" type="range" min="0" max="100" value="100"></label>
<label><span>Text size · <output id="sizeValue">17 px</output></span><input id="size" type="range" min="11" max="48" value="17"></label>
<label><span>Weight · <output id="weightValue">400</output></span><input id="weight" type="range" min="100" max="900" step="50" value="400"></label>
<button id="theme" type="button" aria-pressed="false">Dark background</button><button id="reset" type="button">Reset</button>
</div>
<div class="section-head"><h2>Read it first.</h2><p>Edit the right-hand text. Both panels keep identical size, spacing and content.</p></div>
<div class="pair"><article class="panel"><p class="caption">Control · Inter-derived proportions, original letterforms</p><div class="type control" id="control"></div></article>
<article class="panel"><p class="caption">Exposure Sans A1 · edited letterforms</p><div class="type" id="candidate" contenteditable="plaintext-only" role="textbox" aria-label="Editable specimen" aria-multiline="true"></div></article></div>
<div class="section-head"><h2>In the interface.</h2><p>A1 at ordinary UI sizes</p></div><div class="pair">
<article class="panel ui-copy"><p class="caption">Settings</p><div class="ui-title">Make yourself at home.</div><div class="ui-row"><div>Display &amp; brightness<p class="sub">A comfortable screen, day and night.</p></div><span>›</span></div><div class="ui-row"><span>Language &amp; region</span><span>English ›</span></div><div class="ui-row"><span>Notifications</span><span>›</span></div><div class="ui-row"><span>Battery</span><span>87%</span></div></article>
<article class="panel ui-copy"><p class="caption">Notes · Today, 9:41</p><div class="ui-title">A place to think clearly.</div><p>Leave enough room around the words. A good interface helps you find what you need, then lets you get on with your day.</p><p class="sub">Saved just now · 3 paragraphs</p><div class="ui-row"><span>Reading time</span><span>2 minutes</span></div></article></div>
<div class="section-head"><h2>Then look closely.</h2><label><input type="checkbox" id="overlay" checked> Show original contour in orange</label></div>
<p class="credit">Fixed at Regular, text optical size, 100% changes. Orange is the control; solid ink is A1. The slider above affects live text.</p><div class="glyphs">__CARDS__</div>
<div class="section-head"><h2>The references.</h2><p>Same requested size and weight; original font proportions.</p></div>
<div class="reference"><article class="panel"><p class="caption">Inter</p><p class="type" style="font-family:InterReference">Arrange a quiet space for reading. The message matters more than the type.</p><small>© 2016 The Inter Project Authors · SIL OFL 1.1</small></article>
<article class="panel"><p class="caption">Geist</p><p class="type" style="font-family:GeistReference">Arrange a quiet space for reading. The message matters more than the type.</p><small>© 2024 The Geist Project Authors · SIL OFL 1.1</small></article>
<article class="panel"><p class="caption" id="sfLabel">Native system reference</p><p class="type" style="font-family:system-ui,-apple-system,sans-serif">Arrange a quiet space for reading. The message matters more than the type.</p><small>Rendered by your system; no Apple font is bundled.</small></article>
<article class="panel"><p class="caption">Helvetica · local font, if available</p><p class="type" style="font-family:Helvetica,Arial,sans-serif">Arrange a quiet space for reading. The message matters more than the type.</p><small>Falls back to Arial or your browser sans if Helvetica is unavailable.</small></article></div>
<div class="section-head"><h2>Through the Expose renderer.</h2><p>Fixed Regular samples · control above A1 in each pair</p></div><img class="render" src="renderer-light-1x.png" alt="12, 14, 17 and 24 pixel control and A1 comparison through Expose's renderer" loading="lazy">
<div class="downloads"><a href="ExposureSans-A1.ttf" download>Variable font ↗</a><a href="ExposureSans-A1-Regular.ttf" download>Regular ↗</a><a href="ExposureSans-A1-Medium.ttf" download>Medium ↗</a><a href="ExposureSans-A1-SemiBold.ttf" download>Semibold ↗</a><a href="ExposureSans-A1-Bold.ttf" download>Bold ↗</a><a href="README.md">Design notes ↗</a></div>
<footer>Exposure Sans A1 is a modified version of Inter, used under the <a href="OFL.txt">SIL Open Font License 1.1</a>. Seven base glyphs and their dependent composites have contour edits. Remaining glyphs retain Inter's construction. There is no claim of a literal four-font outline average, upstream endorsement, or improved reading performance. A1 is a study; the existing product baseline is V2.</footer>
</main><script>
const initial='There is a particular kind of quiet in a room where someone is reading. The light changes, a message arrives, and the page keeps its place.\n\nA good typeface should feel at home here: clear enough to read without effort, familiar enough to let the words lead. A little individuality is welcome, provided it never asks for attention.\n\nArrange · Message · Reading · Settings\n0123456789 · 9:41 · $24.80 · 87%';
const root=document.documentElement, candidate=document.getElementById('candidate'), control=document.getElementById('control');
function syncText(){control.textContent=candidate.textContent}candidate.addEventListener('input',syncText);
function update(){for(const id of ['form','size','weight']){const v=document.getElementById(id).value;root.style.setProperty('--'+id,id==='size'?v+'px':v);document.getElementById(id+'Value').textContent=v+(id==='size'?' px':id==='form'?'%':'')}root.style.setProperty('--opsz',Math.max(14,Math.min(32,Number(document.getElementById('size').value))))}
for(const id of ['form','size','weight'])document.getElementById(id).addEventListener('input',update);
document.getElementById('theme').onclick=()=>{const dark=document.body.classList.toggle('dark');document.getElementById('theme').textContent=dark?'Light background':'Dark background';document.getElementById('theme').setAttribute('aria-pressed',dark)};
document.getElementById('overlay').onchange=e=>document.body.classList.toggle('no-overlay',!e.target.checked);
document.getElementById('reset').onclick=()=>{candidate.textContent=initial;syncText();for(const [id,v] of [['form',100],['size',17],['weight',400]])document.getElementById(id).value=v;update()};
if(navigator.platform.includes('Mac'))document.getElementById('sfLabel').textContent='San Francisco · native macOS system font';
document.getElementById('reset').click();
</script></html>'''
    if EDITION != 'A1':
        template = template.replace('A1','A2').replace("url('sources/", "url('../sources/")
        template = template.replace('</style>',
            "@font-face{font-family:A1Preserved;src:url('../ExposureSans-A1.woff2') format('woff2');font-weight:100 900}"
            ".control{font-family:A1Preserved;font-variation-settings:'wght' var(--weight),'opsz' var(--opsz),'FORM' 100}</style>")
        template = template.replace('This is a first contour experiment.', 'The alphabet extension preserves the seven original A1 letters.')
        template = template.replace('Control · Inter-derived proportions, original letterforms', 'A1 · preserved first study')
        template = template.replace('Show original contour in orange', 'Show A1 contour in orange')
        template = template.replace('Orange is the control; solid ink is A2.', 'Orange is A1; solid ink is A2.')
        template = template.replace('control above A2 in each pair', 'A1 above A2 in each pair')
        template = template.replace('Seven base glyphs and their dependent composites have contour edits. Remaining glyphs retain Inter\'s construction.',
                                    'A2 extends the contour treatment across Latin, Greek, Cyrillic, figures, marks and punctuation. Simple straight forms and technical symbols are deliberately retained; every glyph has a recorded disposition.')
        template = template.replace('<h1>Just a little of its own.</h1>', '<h1>The same quiet voice.<br>Across the alphabet.</h1>')
        template = template.replace('<div class="section-head"><h2>Then look closely.',
                                    alphabet_specimen()+'<div class="section-head"><h2>Then look closely.')
        template = template.replace('<div class="glyphs">__CARDS__</div>', alphabet_cards())
        template = template.replace('<div class="downloads">',
            '<p class="credit"><a href="alphabet-light-1x.png">Full alphabet / 1×</a> · <a href="alphabet-dark-2x.png">Full alphabet / dark 2×</a> · <a href="glyph-inventory.json">Complete glyph inventory</a> · <a href="../index.html">Preserved A1 proof</a></p><div class="downloads">')
    else:
        template = template.replace('__CARDS__',outline_cards())
    if EDITION == 'A3':
        template = template.replace('A2','A3').replace('A1','A2')
        template = template.replace("url('../ExposureSans-A2.woff2')", "url('../a2/ExposureSans-A2.woff2')")
        template = template.replace('The same quiet voice.<br>Across the alphabet.', 'A little closer to the classics.')
        template = template.replace('An ordinary, quiet sans with a small amount of individuality in its curves, joins and terminals. Familiar in a paragraph; a little different when you look closely.',
            'A slightly smaller lowercase, level terminals, gentler exits and softly squared dots. A restrained step toward Helvetica and San Francisco, still familiar in a paragraph.')
        template = template.replace('The alphabet extension preserves the seven original A2 letters.', 'A3 builds on A2, with Helvetica and San Francisco as visual references.')
        template = template.replace('A2 · preserved first study', 'A2 · previous alphabet study')
        template = template.replace('Both panels keep identical size, spacing and content.', 'Both panels use the same size and content; A3 has subtly different proportions and spacing.')
        template = template.replace('A3 extends the contour treatment across Latin, Greek, Cyrillic, figures, marks and punctuation. Simple straight forms and technical symbols are deliberately retained; every glyph has a recorded disposition.',
            'A3 combines coordinated optical proportion changes across the supported upright character set with targeted Latin terminal and dot refinements. The FORM slider moves from reconstructed A2 to A3; the left paragraph loads the preserved A2 directly.')
        template = template.replace('href="../index.html">Preserved A2 proof', 'href="../a2/index.html">Preserved A2 proof')
    (OUT/'index.html').write_text(template)


def alphabet_specimen():
    passages = [
        ('Latin','abcdefghijklmnopqrstuvwxyz\nABCDEFGHIJKLMNOPQRSTUVWXYZ\nÀÁÂÃÄÅ Æ Ç ÈÉÊË ÌÍÎÏ Ñ ÒÓÔÕÖ Ø Œ ÙÚÛÜ ÝŸ ß'),
        ('Greek','ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ\nαβγδεζηθικλμνξοπρστυφχψω\nΚαλημέρα κόσμε · ἄνθρωπος'),
        ('Cyrillic','АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ\nабвгдеёжзийклмнопрстуфхцчшщъыьэюя\nПривет мир · Українська · Љубав'),
        ('Figures and punctuation','0123456789 · 9:41 · $24.80 · 87%\n€ £ ¥ $ % ‰ & @ ? ! … “quotes” (round) [square] {braces}\nAVATAR To Wa rn ri fi fl ffi · I l 1 O 0')]
    rows=['<div class="section-head"><h2>One family, together.</h2><p>Live A2 specimens follow the size, weight and contour controls.</p></div><div class="pair">']
    for label,text in passages:
        rows.append('<article class="panel"><p class="caption">'+label+'</p><p class="type">'+html.escape(text)+'</p></article>')
    return ''.join(rows)+'</div>'


def alphabet_cards():
    import string
    from exposure_sans.alphabet import A1
    descriptions = {
        'b':'Round bowl transitions share o\'s fuller curve approach.',
        'd':'The bowl matches b and q while the straight ascender stays quiet.',
        'f':'A slightly lower crossbar and flatter hook cut.',
        'h':'The shoulder follows the preserved n treatment.',
        'i':'The round dot receives the same restrained tangent treatment as punctuation.',
        'j':'Dot and descending hook receive the shared curve treatment.',
        'k':'The diagonal junction moves slightly lower; the stem stays straight.',
        'm':'Both shoulders follow the same treatment as n and h.',
        'o':'Longer tangents make the bowl subtly fuller without changing its extrema.',
        'p':'A coordinated bowl; the descender stays straight.',
        'q':'A coordinated bowl with a conventional straight descender.',
        't':'A slightly lower crossbar and a calmer exit cut.',
        'u':'Its turn mirrors the shoulder treatment of n.',
    }
    groups=[('Lowercase',string.ascii_lowercase),('Capitals',string.ascii_uppercase),
            ('Figures and punctuation',string.digits+'&@?!.,:;()[]{}')]
    rows=[]
    for title,characters in groups:
        edits={}
        for ch in characters:
            if EDITION == 'A3':
                descriptions_a3 = {
                    'a':'A slightly more developed curved exit, with the lower bowl retained.',
                    'c':'Level terminal cuts and a slightly quieter opening.',
                    'e':'A level lower cut and a modestly lifted exit.',
                    's':'Level cuts at both ends of the curved spine.',
                    'r':'A steadier shoulder with less flare at its end.',
                    't':'A more upright exit cut on the lower hook.',
                    'f':'A more upright cut on the upper hook.',
                    'i':'A subtly squared dot with soft corners and the same extrema.',
                    'j':'The dot follows i; the descending hook keeps its construction.',
                    '.':'The dot has a restrained rounded-square tendency.',
                    ':':'Both dots inherit the period treatment.',
                }
                edits[ch]=('Grotesque refinement',descriptions_a3.get(ch,
                    'Coordinated optical proportions from the source design; conventional construction retained.'))
            elif ch in A1:
                edits[ch]=('Preserved A1','The original owner-liked contour is unchanged.')
            elif ch in 'Il':
                edits[ch]=('Retained straight form','A plain straight stem fits the family; no signature detail is added.')
            else:
                edits[ch]=('Coordinated refinement',descriptions.get(ch,
                    'Restrained adjustments to curves, joins or terminals; advance widths stay fixed.'))
        rows.append('<details'+(' open' if title=='Lowercase' else '')+' style="margin:18px 0"><summary style="cursor:pointer;padding:12px 0">'+title+'</summary><div class="glyphs">'+outline_cards(edits)+'</div></details>')
    return ''.join(rows)


def render():
    binary=ROOT/'target/debug/font_harness'
    if not binary.exists():
        raise SystemExit('Build font_harness with the font-harness feature before rendering')
    text='Arrange a quiet space for reading.  Message · Settings · 9:41'
    jobs=[]
    with tempfile.TemporaryDirectory(prefix='exposure-a1-') as temporary:
        temporary=Path(temporary)
        for polarity in ['light','dark']:
            for density in [1,2]:
                for size in [12,14,17,24]:
                    control_file=previous_font() if EDITION!='A1' else 'ExposureSans-A1-Control.ttf'
                    for name,file in [('control',control_file),('a1',f'ExposureSans-{EDITION}.ttf')]:
                        jobs.append({'font':str(OUT/file),'text':text,'size_px':size*density,
                                     'weight':400,'optical_size':max(14,size),
                                     'polarity':'dark' if polarity=='light' else 'light',
                                     'out':str(temporary/f'{polarity}-{density}-{size}-{name}.ppm'),
                                     'padding_px':6*density})
        batch=temporary/'jobs.json';batch.write_text(json.dumps({'jobs':jobs}))
        subprocess.run([str(binary),'--batch',str(batch)],check=True,cwd=ROOT)
        for polarity in ['light','dark']:
            bg,ink=('#ffffff','#232522') if polarity=='light' else ('#000000','#ebede8')
            for density in [1,2]:
                canvas=Image.new('RGB',(1000*density,710*density),bg)
                draw=ImageDraw.Draw(canvas)
                label=ImageFont.truetype(str(OUT/f'ExposureSans-{EDITION}-Regular.ttf'),13*density)
                draw.text((24*density,18*density),f'Exposure Sans {EDITION} / Inter-derived letterform study',fill=ink,font=label)
                draw.text((24*density,40*density),'Derived from Inter, © 2016 The Inter Project Authors · SIL OFL 1.1',fill=ink,font=label)
                for row,size in enumerate([12,14,17,24]):
                    y=(88+row*148)*density
                    caption = {'A1':'Control above / A1 below','A2':'A1 above / A2 below','A3':'A2 above / A3 below'}[EDITION]
                    draw.text((24*density,y),f'{size}px · '+caption,fill=ink,font=label)
                    for j,name in enumerate(['control','a1']):
                        with Image.open(temporary/f'{polarity}-{density}-{size}-{name}.ppm') as image:
                            canvas.paste(image,(24*density,y+(24+j*51)*density))
                canvas.save(OUT/f'renderer-{polarity}-{density}x.png')
    report={'renderer_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),
            'renderer':'Existing local font_harness binary; current worktree may contain independent renderer edits',
            'images':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.glob('renderer-*.png')}}
    (OUT/'renders.json').write_text(json.dumps(report,indent=2)+'\n')


def render_alphabet():
    lines=['abcdefghijklmnopqrstuvwxyz', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ',
           '0123456789  € £ $ % & @ ? ! … (round) [square]',
           'αβγδεζηθικλμνξοπρστυφχψω', 'абвгдеёжзийклмнопрстуфхцчшщъыьэюя']
    binary=ROOT/'target/debug/font_harness'
    with tempfile.TemporaryDirectory(prefix='exposure-a2-alphabet-') as temporary:
        temporary=Path(temporary);jobs=[]
        for polarity in ['light','dark']:
            for density in [1,2]:
                for weight in [400,700]:
                    for row,text in enumerate(lines):
                        for version,file in [('previous',previous_font()),('candidate',f'ExposureSans-{EDITION}.ttf')]:
                            jobs.append({'font':str(OUT/file),'text':text,'size_px':26*density,
                                'weight':weight,'optical_size':26,'polarity':'dark' if polarity=='light' else 'light',
                                'out':str(temporary/f'{polarity}-{density}-{weight}-{row}-{version}.ppm'),'padding_px':6*density})
        batch=temporary/'jobs.json';batch.write_text(json.dumps({'jobs':jobs}))
        subprocess.run([str(binary),'--batch',str(batch)],cwd=ROOT,check=True)
        for polarity in ['light','dark']:
            bg,ink=('#fff','#20211f') if polarity=='light' else ('#000','#ebede8')
            for density in [1,2]:
                canvas=Image.new('RGB',(1200*density,1500*density),bg);draw=ImageDraw.Draw(canvas)
                label=ImageFont.truetype(str(OUT/f'ExposureSans-{EDITION}-Regular.ttf'),14*density)
                draw.text((24*density,20*density),('Exposure Sans A3 / Alphabet · A2 above A3 in each pair' if EDITION=='A3' else 'Exposure Sans A2 / Alphabet extension · A1 above A2 in each pair'),font=label,fill=ink)
                draw.text((24*density,43*density),'Derived from Inter, © 2016 The Inter Project Authors · SIL OFL 1.1',font=label,fill=ink)
                for wi,weight in enumerate([400,700]):
                    y=(90+wi*700)*density
                    draw.text((24*density,y),'Regular' if weight==400 else 'Bold',font=label,fill=ink)
                    for row in range(len(lines)):
                        for vi,version in enumerate(['previous','candidate']):
                            with Image.open(temporary/f'{polarity}-{density}-{weight}-{row}-{version}.ppm') as image:
                                assert image.width<1150*density,'Alphabet proof would clip'
                                canvas.paste(image,(24*density,y+(30+row*128+vi*56)*density))
                canvas.save(OUT/f'alphabet-{polarity}-{density}x.png')
    path=OUT/'renders.json';report=json.loads(path.read_text())
    report['images'].update({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.glob('alphabet-*.png')})
    path.write_text(json.dumps(report,indent=2)+'\n')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skip-render',action='store_true')
    parser.add_argument('--edition',choices=['A1','A2','A3'],default='A1')
    args=parser.parse_args()
    EDITION=args.edition
    if EDITION!='A1':OUT=OUT/EDITION.lower()
    write_html()
    if not args.skip_render:
        render()
        if EDITION!='A1':render_alphabet()
    print(OUT/'index.html')
