#!/usr/bin/env python3
"""Focused, reproducible 04/05 proofs with HarfBuzz/FreeType and Expose."""
# @ref LLP 0092#original-05-curves-carons-and-lowercase-l — judge default glyphs in ordinary runs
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

OLD = ROOT / 'fonts/exposure-sans/original-04'
NEW = DEFAULT_OUT
INK, PAPER, MUTED = '#171b1a', '#faf9f6', '#606a66'


def path(version, style):
    return (NEW if version == '05' else OLD) / f'ExposureSansOriginal{version}-{style}.ttf'


@lru_cache(maxsize=256)
def faces(version, style, size):
    p = path(version, style); ft = freetype.Face(str(p)); ft.set_char_size(round(size * 64))
    hf = hb.Font(hb.Face(p.read_bytes())); hf.scale = (round(size * 64), round(size * 64))
    return ft, hf


def text(im, x, baseline, string, version='05', style='Regular', size=24, color=INK, features=None):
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
    ImageDraw.Draw(im).text((x, y), string, font=ImageFont.truetype(str(path('04', 'Regular')), size), fill=MUTED)


def curve_sheet(styles,filename):
    im = Image.new('RGB', (1440, 1940), PAPER)
    label(im, 30, 20, 'Exposure Sans Original 04 / 05 — curved pockets across all weights', 25)
    label(im, 30, 61, 'Top in each pair: 04 preserved. Bottom: 05 revised. 112px / 25px / 17px; HarfBuzz + unhinted FreeType.')
    for i, style in enumerate(styles):
        y = 120 + i * 452; label(im, 30, y - 24, style, 20)
        for j, version in enumerate(('04', '05')):
            yy = y + 75 + j * 188; label(im, 30, yy - 46, version, 17)
            text(im, 85, yy, 'S s §   Ş ş  Ѕ ѕ', version, style, 112)
            text(im, 800, yy - 32, 'Settings', version, style, 70)
            text(im, 85, yy + 48, 'Settings  Messages  Save changes  System status', version, style, 25)
            text(im, 85, yy + 82, 'Settings  Messages  Save changes  System status', version, style, 17)
    im.save(NEW / filename)


def focused():
    curve_sheet(('Regular','Medium','Semibold','Bold'),'curves-04-05.png')
    curve_sheet(('Italic','MediumItalic','SemiboldItalic','BoldItalic'),'curves-italic-04-05.png')
    im = Image.new('RGB', (1480, 2020), PAPER)
    label(im, 30, 20, 'Exposure Sans Original 04 / 05 — character distinctions and side-carons', 25)
    label(im, 30, 62, 'A short default l foot; the existing longer ss01 alternate remains available. Capital carons move above the L arm.')
    for i, style in enumerate(('Regular', 'Bold', 'Italic', 'BoldItalic')):
        y = 134 + i * 456; label(im, 30, y - 35, style, 20)
        for j, version in enumerate(('04', '05')):
            yy = y + j * 202; label(im, 30, yy, version, 17)
            text(im, 85, yy + 48, 'Ľuboš  ĽUDIA  Ľ  L’  ľ  ĺ  ļ  ł  ŀ', version, style, 53)
            text(im, 85, yy + 113, 'Il1  Illinois  Illiana  lilly@example.com', version, style, 45)
            text(im, 85, yy + 157, 'Allow notifications · All files · Call Lily · Milan to Ľubotín · Łódź', version, style, 17)
        text(im, 85, y + 402, 'Il1  Illinois  Illiana   (ss01)', '05', style, 24, features={'ss01': True})
    im.save(NEW / 'distinctions-04-05.png')
    im = Image.new('RGB', (1460, 1950), PAPER)
    label(im, 30, 20, 'Exposure Sans Original 04 / 05 — ordinary reading', 25)
    label(im, 30, 63, 'Same text, size, zero added tracking. 05 above / 04 below each label. Both styles retain the 1.190em metrics.')
    strings = ['Your files, messages, and settings are ready. Call Lily when you arrive in Illinois.',
               'On Friday morning, Milan checked the train times and sent a message to his sister.',
               'The next train leaves at 11:18. There is still time to pick up coffee and read the notes.']
    for i, style in enumerate(STYLES):
        y = 155 + i * 220; label(im, 30, y - 50, style, 19)
        for j, version in enumerate(('05', '04')):
            for k, string in enumerate(strings):
                text(im, 85, y + j * 86 + k * 24, string, version, style, 17)
            label(im, 30, y - 14 + j * 86, version, 14)
    im.save(NEW / 'reading-04-05.png')


def native():
    binary = render_harness.harness_binary()
    strings = ['Settings · Messages · System status · Save changes',
               'Illiana calls Lily. All files · Illinois · Il1',
               'Ľuboš, ĽUDIA, ľalia. Café, Ştefan, ѕид.']
    metadata = []
    for italic in (False, True):
      with tempfile.TemporaryDirectory(prefix='exposure05-native-') as td:
        td = Path(td); jobs = []; rows = []
        for polarity in ('dark', 'light'):
            for style in (('Italic', 'BoldItalic') if italic else ('Regular', 'Bold')):
                for size in (12, 14, 16, 18):
                    for string in strings:
                        pair = []
                        for version in ('04', '05'):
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
        label(im, 30, 25, '04 preserved / 05 revised — Expose shipping rasterizer', 24)
        label(im, 220, 68, 'ORIGINAL 04'); label(im, 220 + cellw, 68, 'ORIGINAL 05')
        y = 98
        for (polarity, style, size, _), pair in tiles:
            label(im, 22, y + 5, f'{style} {size}px {polarity}', 14)
            for x, tile in zip((220, 220 + cellw), pair): im.paste(tile, (x, y))
            y += max(t.height for t in pair) + 8
        filename = 'native-italic-04-05.png' if italic else 'native-04-05.png'
        im.save(NEW / filename)
        metadata.append({'file': filename, 'jobs': len(jobs)})
    return {'sheets': metadata, 'harness_sha256': hashlib.sha256(binary.read_bytes()).hexdigest()}


if __name__ == '__main__':
    focused()
    report = {'native': native(), 'font_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(NEW.glob('*.ttf'))},
        'limits': 'Rendered proof images, not physical-device photographs or measured human reading evidence.'}
    (NEW / 'comparison-04-05.json').write_text(json.dumps(report, indent=2) + '\n')
    print('Wrote focused, ordinary reading and native comparisons.')
