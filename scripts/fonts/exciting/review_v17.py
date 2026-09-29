#!/usr/bin/env python3
"""Produce the v16/v17 review, native proofs, glyph atlas and source archive."""
# @ref LLP 0164#v17-optical-finish-and-portable-latin — versioned evidence and reproducible editable sources

from __future__ import annotations

import argparse
import base64
import hashlib
import html as html_escape
import json
import shutil
import tempfile
import unicodedata
import zipfile
from pathlib import Path

import freetype
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

import context_sheets
import render_harness
import review_sheets

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'fonts/exciting/handoff'
OLD = OUT / 'Exciting-Black-v16.ttf'
NEW = OUT / 'Exciting-Black-v17.ttf'
SANS = ROOT / 'fonts/exposure-sans/original-08/ExposureSansOriginal08-Regular.ttf'


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')


def install(ttf, ufo):
    shutil.copyfile(ttf, NEW)
    shutil.copyfile(ttf, OUT / 'Exciting-Black.ttf')
    shutil.copytree(ufo, OUT / 'Exciting-Black.ufo', dirs_exist_ok=True)
    # Avoid stale glyph files if a future rebuild removes a generated alternate.
    names = {p.relative_to(ufo) for p in ufo.rglob('*') if p.is_file()}
    for path in (OUT / 'Exciting-Black.ufo').rglob('*'):
        if path.is_file() and path.relative_to(OUT / 'Exciting-Black.ufo') not in names:
            path.unlink()
    font = TTFont(NEW, recalcTimestamp=False)
    font.flavor = 'woff2'
    font.save(OUT / 'Exciting-Black-v17.woff2')


def row(text, size, font=NEW, polarity='dark', tracking='display', **extra):
    return {'font': str(font.relative_to(ROOT)), 'text': text, 'size': size,
            'polarity': polarity, 'tracking': tracking, 'fit': 'vertical',
            'label': f'{"v16" if font == OLD else "v17"} - {size}px - {polarity}', **extra}


def native_proofs(binary):
    samples = ['minimum memory error', 'Save & continue', 'a e æ œ g · K k R G',
               'S s $ & @ § f t', 'Â Ă Č Ď Ľ Ť î ĭ ĩ ĥ ĺ ģ', '¿j ¡j „j _j Qj ĦĦ']
    comparison = [row(s, 64, f, tracking=-.03) for s in samples for f in (OLD, NEW)]
    ladder = [row('Memory error · Aa eB48', size, f, polarity)
              for polarity in ('dark', 'light') for size in (17, 20, 24, 32, 48, 64, 96)
              for f in (OLD, NEW)]
    marks = [row(s, size, tracking=-.03) for size in (17, 32, 64)
             for s in ['X́ X̌ X̆ X̨ j́ í̄', 'X́̄ X̧̦ ḯ · ď ľ ť Ľ ģ Ș Ț', 'Â Ă Č Ê Î Ő Ů · â ă č ê î ő ů']]
    for name, rows in [('comparison', comparison), ('specimen', ladder), ('marks', marks)]:
        spec = {'out': f'review-{name}-v17.png', 'rows': rows}
        write_json(OUT / f'review-{name}-v17.json', spec)
        with tempfile.TemporaryDirectory() as temporary:
            rendered = review_sheets.render_rows(rows, binary, Path(temporary))
            if name == 'comparison':
                comparison_image(rendered, OUT / spec['out'])
            else:
                review_sheets.compose(rendered, OUT / spec['out'])

    panels = []
    for context, polarity in [('alert', 'dark'), ('alert', 'light'), ('recovery', 'dark'), ('clock', 'light')]:
        for font in (OLD, NEW):
            def item(text, size, x, y, display=False):
                return {**row(text, size, font if display else SANS, polarity, 'display' if display else 0),
                        'x': x, 'y': y, 'device_scale': 1}
            version = 'V16' if font == OLD else 'V17'
            items = [item(f'{version} + EXPOSURE SANS ORIGINAL 08', 11, 24, 14)]
            if context == 'alert':
                items += [item('Battery at 4%', 30, 24, 46, True),
                          item('Connect to power to keep going', 17, 24, 99),
                          item('without interruption.', 17, 24, 123),
                          item('Battery settings', 17, 24, 170, True), item('Not now', 17, 260, 170)]
            elif context == 'recovery':
                items += [item('Recovery', 34, 24, 46, True),
                          item('Your phone couldn’t start normally.', 17, 24, 99),
                          item('Restart to try again.', 17, 24, 123),
                          item('Restart', 20, 24, 170, True), item('More options', 17, 180, 170)]
            else:
                items += [item('Tuesday, September 29', 17, 24, 46),
                          item('9:41', 96, 20, 68, True), item('Alarm set for 6:30 AM', 15, 24, 180)]
            panels.append({'label': version + ' ' + context, 'polarity': polarity, 'items': items})
    for scale in (1, 3):
        spec = {'out': f'review-context{"-3x" if scale == 3 else ""}-v17.png',
                'panel_width': 400*scale, 'panel_height': 224*scale, 'columns': 2,
                'note': 'Review layouts, not app screenshots. Both versions pair with original MIT Exposure Sans Original 08.',
                'panels': json.loads(json.dumps(panels))}
        for panel in spec['panels']:
            for item_ in panel['items']:
                for key in ('x', 'y', 'size'):
                    item_[key] *= scale
                item_['device_scale'] = scale
        write_json(OUT / spec['out'].replace('.png', '.json'), spec)
        context_sheets.compose(spec, binary, OUT / spec['out'])


def comparison_image(rendered, destination):
    """Keep the font pixels native; draw only the surrounding labels with PIL."""
    labels = ['Shoulders and word rhythm', 'A primary action', 'Apertures and joins',
              'Curves and symbols', 'Accent construction', 'Difficult pairs at maximum tracking']
    pad, gap = 26, 20
    cell_width = max(pixels[0] for _, pixels in rendered)
    heights = [max(rendered[i][1][1], rendered[i+1][1][1]) for i in range(0, len(rendered), 2)]
    width = 2*cell_width+2*pad+gap
    height = 96+sum(h+60 for h in heights)+pad
    im = Image.new('RGB', (width, height), '#f5f3ed')
    draw = ImageDraw.Draw(im)
    title = ImageFont.truetype(str(SANS), 25)
    label = ImageFont.truetype(str(SANS), 17)
    draw.text((pad, 18), 'Exciting Black  /  v16 → v17', font=title, fill='#233226')
    draw.text((pad, 58), 'v16 · preserved', font=label, fill='#71786e')
    draw.text((pad+cell_width+gap, 58), 'v17 · refined', font=label, fill='#3f6542')
    y = 96
    for row_index, h in enumerate(heights):
        draw.text((pad, y), labels[row_index], font=label, fill='#71786e')
        y += 30
        for col in range(2):
            w, ih, data = rendered[row_index*2+col][1]
            x = pad+col*(cell_width+gap)
            draw.rectangle((x, y, x+cell_width, y+h), fill='white')
            im.paste(Image.frombytes('RGB', (w, ih), data), (x, y))
        y += h+30
    im.save(destination)


def atlas():
    fonts = [TTFont(p) for p in (OLD, NEW)]
    faces = [freetype.Face(str(p)) for p in (OLD, NEW)]
    for face in faces:
        face.set_pixel_sizes(0, 72)
    label = ImageFont.truetype(str(SANS), 12)
    title = ImageFont.truetype(str(SANS), 20)
    cmap = fonts[1].getBestCmap()
    entries = [(f'U+{cp:04X}', n) for cp, n in sorted(cmap.items())]
    entries += [('unencoded', n) for n in fonts[1].getGlyphOrder() if n not in cmap.values()]
    pages = []
    for page, start in enumerate(range(0, len(entries), 60), 1):
        im = Image.new('RGB', (1440, 1600), '#f5f3ed')
        d = ImageDraw.Draw(im)
        d.text((20, 15), f'Exciting v16 / v17 — glyph atlas {page} — 72px, FreeType, unhinted', font=title, fill='#242c24')
        for i, (cp, name) in enumerate(entries[start:start+60]):
            x, y = 20 + (i % 6)*236, 56 + (i//6)*152
            d.rectangle((x, y, x+226, y+142), fill='white', outline='#dddcd5')
            d.text((x+8, y+5), cp + ' · ' + name, font=label, fill='#555e53')
            for col, (font, face) in enumerate(zip(fonts, faces)):
                origin, baseline = x+10+col*112, y+103
                d.line((origin, baseline, origin+98, baseline), fill='#d4ded3')
                if name in font.getGlyphOrder():
                    advance = font['hmtx'][name][0]*72/1000
                    face.load_glyph(font.getGlyphID(name), freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_HINTING)
                    g = face.glyph
                    b = g.bitmap
                    if b.width and b.rows:
                        raw = bytes(b.buffer)
                        raw = b''.join(raw[r*b.pitch:r*b.pitch+b.width] for r in range(b.rows))
                        mask = Image.frombytes('L', (b.width, b.rows), raw)
                        ink_x = origin + (98-advance)/2+g.bitmap_left
                        # Zero-advance marks are drawn around their anchor origin.
                        if not advance:
                            ink_x = origin+(98-b.width)/2
                        im.paste('#161d16', (round(ink_x), round(baseline-g.bitmap_top)), mask)
                else:
                    d.text((origin+30, baseline-36), 'new', font=label, fill='#71836c')
                d.text((origin+30, y+122), 'v16' if col == 0 else 'v17', font=label, fill='#71836c')
        name = f'review-atlas-v17-{page}.png'
        im.save(OUT / name)
        pages.append(name)
    return pages


def html(pages):
    old, new = TTFont(OLD), TTFont(NEW)
    cmap, old_cmap = new.getBestCmap(), old.getBestCmap()
    inventory = [{'char': chr(cp), 'code': f'U+{cp:04X}', 'name': name,
                  'old': cp in old_cmap, 'mark': unicodedata.category(chr(cp)).startswith('M')}
                 for cp, name in sorted(cmap.items())]
    report = json.loads((OUT / 'validation-v17.json').read_text())
    stats = (f'{len(cmap)} characters; {len(new.getGlyphOrder())} glyphs. '
             f'{report["spacing"]["pairs"]:,} advancing pairs checked, '
             f'{report["spacing"]["minimum_display_units"]:.1f} units minimum clearance at −0.03em. '
             'All 1,440 clock times keep the same width.')
    replacements = {'OLD': base64.b64encode(OLD.read_bytes()).decode(),
                    'NEW': base64.b64encode((OUT / 'Exciting-Black-v17.woff2').read_bytes()).decode(),
                    'SANS': base64.b64encode(SANS.with_suffix('.woff2').read_bytes()).decode(),
                    'INVENTORY': json.dumps(inventory, ensure_ascii=True),
                    'OLD_COVERAGE': json.dumps(sorted(old_cmap)), 'NEW_COVERAGE': json.dumps(sorted(cmap)),
                    'STATS': stats,
                    'LICENSE': html_escape.escape((ROOT/'LICENSE').read_text()),
                    'ATLAS_LINKS': ' '.join(f'<a href="{p}">Glyph atlas {i}</a>' for i, p in enumerate(pages, 1))}
    page = Path(__file__).with_suffix('.html').read_text()
    for key, value in replacements.items():
        page = page.replace('__' + key + '__', value)
    (OUT / 'review-v17.html').write_text(page)


def package():
    paths = []
    for root in ['fonts/exciting/config', 'fonts/exciting/skeletons', 'fonts/exciting/accents',
                 'scripts/fonts/exciting', 'fonts/exciting/handoff/Exciting-Black.ufo']:
        paths += [p for p in (ROOT/root).rglob('*') if p.is_file() and '__pycache__' not in p.parts]
    paths += [ROOT/p for p in ['LICENSE', 'fonts/exciting/SPEC.md',
                             'fonts/exciting/README.md', 'fonts/exciting/decisions.md',
                             'scripts/fonts/requirements.txt']]
    paths += [NEW, OUT/'Exciting-Black-v17.woff2', OUT/'REBUILD-v17.md', OUT/'requirements-v17.txt']
    manifest = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(set(paths))}
    archive = OUT/'Exciting-v17-sources.zip'
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for path in sorted(set(paths)):
            info = zipfile.ZipInfo(str(path.relative_to(ROOT)), (2026, 9, 29, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            z.writestr(info, path.read_bytes())
        info = zipfile.ZipInfo('MANIFEST-v17.json', (2026, 9, 29, 0, 0, 0))
        z.writestr(info, json.dumps(manifest, indent=2)+'\n')
    write_json(OUT/'release-v17.json', {'version': '0.170', 'sources': manifest,
               'archive_sha256': hashlib.sha256(archive.read_bytes()).hexdigest(),
               'preserved_v16_sha256': hashlib.sha256(OLD.read_bytes()).hexdigest()})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--install-ttf', type=Path)
    parser.add_argument('--install-ufo', type=Path)
    parser.add_argument('--binary', type=Path)
    parser.add_argument('--package-only', action='store_true')
    parser.add_argument('--install-only', action='store_true')
    args = parser.parse_args()
    if args.install_ttf:
        if not args.install_ufo:
            parser.error('--install-ufo is required with --install-ttf')
        install(args.install_ttf, args.install_ufo)
    if not args.package_only and not args.install_only:
        native_proofs(args.binary or render_harness.harness_binary())
        html(atlas())
    if not args.install_only:
        package()
    print('Exciting v17 artifacts written to', OUT)
