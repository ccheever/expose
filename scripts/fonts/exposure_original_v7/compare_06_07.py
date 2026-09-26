#!/usr/bin/env python3
"""Focused, reproducible 06/07 proofs with HarfBuzz/FreeType and Expose."""
# @ref LLP 0092#original-07-plain-l-fuller-punctuation-and-fences — judge punctuation and the plain l in ordinary text
from __future__ import annotations
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

import freetype
import uharfbuzz as hb
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
from build import ROOT, DEFAULT_OUT, STYLES

sys.path.insert(0, str(ROOT / 'scripts/fonts/exciting'))
import render_harness

OLD = ROOT / 'fonts/exposure-sans/original-06'
NEW = DEFAULT_OUT
INK, PAPER, MUTED = '#171b1a', '#faf9f6', '#606a66'


def path(version, style):
    return (NEW if version == '07' else OLD) / f'ExposureSansOriginal{version}-{style}.ttf'


@lru_cache(maxsize=256)
def faces(version, style, size):
    p = path(version, style); ft = freetype.Face(str(p)); ft.set_char_size(round(size * 64))
    hf = hb.Font(hb.Face(p.read_bytes())); hf.scale = (round(size * 64), round(size * 64))
    return ft, hf


def text(im, x, baseline, string, version='07', style='Regular', size=24, color=INK, features=None):
    ft, hf = faces(version, style, size)
    b = hb.Buffer(); b.add_str(string); b.guess_segment_properties(); hb.shape(hf, b, features or {})
    for gi, p in zip(b.glyph_infos, b.glyph_positions):
        gx = x + p.x_offset / 64; ix = math.floor(gx)
        ft.set_transform(freetype.Matrix(65536, 0, 0, 65536), freetype.Vector(round((gx - ix) * 64), p.y_offset))
        ft.load_glyph(gi.codepoint, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_HINTING)
        bm = ft.glyph.bitmap
        if bm.width and bm.rows:
            raw = bytes(bm.buffer)
            mask = Image.frombytes('L', (bm.width, bm.rows), b''.join(raw[r * bm.pitch:r * bm.pitch + bm.width] for r in range(bm.rows)))
            box = (ix + ft.glyph.bitmap_left, round(baseline - ft.glyph.bitmap_top))
            assert min(box) >= 0 and box[0] + mask.width <= im.width and box[1] + mask.height <= im.height, (string, box, im.size)
            im.paste(color, box, mask)
        x += p.x_advance / 64
    return x


def label(im, x, y, string, size=15):
    ImageDraw.Draw(im).text((x, y), string, font=ImageFont.truetype(str(path('06', 'Regular')), size), fill=MUTED)


def l_sheet(styles, filename):
    im = Image.new('RGB', (1500, 1990), PAPER)
    label(im, 30, 20, 'Exposure Sans Original 06 / 07 — a plain default l', 25)
    label(im, 30, 61, 'Top in each pair: 06 preserved (footed l). Bottom: 07 (plain stem on n\'s sidebearings). 96px / 25px / 17px.')
    for i, style in enumerate(styles):
        y = 120 + i * 465; label(im, 30, y - 24, style, 20)
        for j, version in enumerate(('06', '07')):
            yy = y + 70 + j * 196; label(im, 30, yy - 44, version, 17)
            text(im, 85, yy, 'Illinois  little  Lily  ł ľ', version, style, 96)
            text(im, 85, yy + 50, 'little · still · will · Illinois · all · full · Lily · Hill · Allow · Calls', version, style, 25)
            text(im, 85, yy + 84, 'Allow calls and alerts while this phone is locked. All your files will still be available.', version, style, 17)
    im.save(NEW / filename)


def punctuation_sheet():
    im = Image.new('RGB', (1500, 2060), PAPER)
    label(im, 30, 20, 'Exposure Sans Original 06 / 07 — punctuation through the weights', 25)
    label(im, 30, 61, 'Round dots grow (Regular 92 → 112, Bold 124x115 → 158); commas and quotes take the same round head; dashes reach the horizontals.')
    for i, style in enumerate(('Regular', 'Medium', 'Semibold', 'Bold')):
        y = 128 + i * 480; label(im, 30, y - 28, style, 20)
        for j, version in enumerate(('06', '07')):
            yy = y + 66 + j * 212; label(im, 30, yy - 44, version, 17)
            text(im, 85, yy, 'Ready? Yes. “Quoted,” ‘yes’ 9:41 ¡Sí!', version, style, 62)
            text(im, 85, yy + 62, 'e-mail · 3–5 · Wi-Fi — on · 98% · a.m. · ä ö ü ė ż · ạ ị · col·lecció · i j', version, style, 30)
            text(im, 85, yy + 104, 'Saved. Done! Ready? “Hello,” she said; 9:41 a.m. (and/or) [beta] e-mail, 3–5 p.m., naïve.', version, style, 20)
            text(im, 85, yy + 136, 'Saved. Done! Ready? “Hello,” she said; 9:41 a.m. (and/or) [beta] e-mail, 3–5 p.m., naïve.', version, style, 15)
    im.save(NEW / 'punctuation-06-07.png')


def fences_sheet():
    im = Image.new('RGB', (1500, 1500), PAPER)
    label(im, 30, 20, 'Exposure Sans Original 06 / 07 — parentheses, brackets, C and G', 25)
    label(im, 30, 61, 'Parentheses take the brackets\' height and taper to their ends; brackets reach a stem-like weight; C and G lose their S-bends.')
    for i, style in enumerate(('Regular', 'Bold', 'Italic', 'BoldItalic')):
        y = 150 + i * 330; label(im, 30, y - 30, style, 20)
        for j, version in enumerate(('06', '07')):
            yy = y + 100 + j * 150; label(im, 30, yy - 100, version, 15)
            text(im, 85, yy, '(a) [b] CGÇ€©', version, style, 110)
            text(im, 1010, yy - 40, 'Battery (80%) [Beta]', version, style, 30)
            text(im, 1010, yy, 'Call (555) 010-0199 or [edit]', version, style, 22)
    im.save(NEW / 'fences-06-07.png')


def reading_sheet():
    im = Image.new('RGB', (1460, 1950), PAPER)
    label(im, 30, 20, 'Exposure Sans Original 06 / 07 — ordinary reading', 25)
    label(im, 30, 63, 'Same text, size, zero added tracking. 07 above / 06 below each label. Both retain the 1.190em metrics.')
    strings = ['Your phone will restart to finish the update (about 10 min.). Photos, apps, and files stay put.',
               'Call Lily about the Illinois trip: flights leave Friday at 9:45 a.m. from gate B12.',
               'Don’t forget: the hotel’s Wi-Fi password is “sunflower-2026”, and check-in is at 3 p.m.']
    for i, style in enumerate(STYLES):
        y = 155 + i * 220; label(im, 30, y - 50, style, 19)
        for j, version in enumerate(('07', '06')):
            for k, string in enumerate(strings):
                text(im, 85, y + j * 86 + k * 24, string, version, style, 17)
            label(im, 30, y - 14 + j * 86, version, 14)
    im.save(NEW / 'reading-06-07.png')


def focused():
    l_sheet(('Regular', 'Medium', 'Semibold', 'Bold'), 'plain-l-06-07.png')
    punctuation_sheet()
    fences_sheet()
    reading_sheet()


def native():
    binary = render_harness.harness_binary()
    strings = ['Illinois · little · still · Lily · all · Hill',
               'Ready? Yes. “Hello,” 9:41 a.m. e-mail (and/or)',
               'Naïve Ïsland · ė ż · [beta] · C G · ¡Sí! 3–5']
    metadata = []
    for italic in (False, True):
      with tempfile.TemporaryDirectory(prefix='exposure07-native-') as td:
        td = Path(td); jobs = []; rows = []
        for polarity in ('dark', 'light'):
            for style in (('Italic', 'BoldItalic') if italic else ('Regular', 'Bold')):
                for size in (12, 14, 16, 18):
                    for string in strings:
                        pair = []
                        for version in ('06', '07'):
                            dest = td / f'{len(jobs)}.ppm'
                            jobs.append({'font': str(path(version, style)), 'text': string, 'size_px': size,
                                'polarity': polarity, 'padding_px': 6, 'out': str(dest)})
                            pair.append(dest)
                        rows.append((polarity, style, size, pair))
        (td / 'jobs.json').write_text(json.dumps({'jobs': jobs}))
        subprocess.run([str(binary), '--batch', str(td / 'jobs.json')], check=True, capture_output=True)
        tiles = [(r, [Image.open(p).convert('RGB') for p in r[3]]) for r in rows]
        cellw = max(t.width for _, pair in tiles for t in pair) + 20
        im = Image.new('RGB', (220 + 2 * cellw, 150 + sum(max(t.height for t in pair) + 8 for _, pair in tiles)), '#eeeeee')
        label(im, 30, 25, '06 preserved / 07 revised — Expose shipping rasterizer', 24)
        label(im, 220, 68, 'ORIGINAL 06'); label(im, 220 + cellw, 68, 'ORIGINAL 07')
        y = 98
        for (polarity, style, size, _), pair in tiles:
            label(im, 22, y + 5, f'{style} {size}px {polarity}', 14)
            for x, tile in zip((220, 220 + cellw), pair): im.paste(tile, (x, y))
            y += max(t.height for t in pair) + 8
        filename = 'native-italic-06-07.png' if italic else 'native-06-07.png'
        im.save(NEW / filename)
        metadata.append({'file': filename, 'jobs': len(jobs)})
    return {'sheets': metadata, 'harness_sha256': hashlib.sha256(binary.read_bytes()).hexdigest()}


if __name__ == '__main__':
    focused()
    report = {'native': native(), 'font_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(NEW.glob('*.ttf'))},
        'limits': 'Rendered proof images, not physical-device photographs or measured human reading evidence.'}
    (NEW / 'comparison-06-07.json').write_text(json.dumps(report, indent=2) + '\n')
    print('Wrote plain-l, punctuation, fences, ordinary reading and native comparisons.')
