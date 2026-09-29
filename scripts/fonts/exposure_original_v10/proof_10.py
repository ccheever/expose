#!/usr/bin/env python3
"""Reproducible proofs of 10's ẞ and ₹ in their company, and native renders through Expose's rasterizer."""
# @ref LLP 0092#original-10-capital-sharp-s-and-rupee — judge the new glyphs in words and prices, not alone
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
from build import ROOT, DEFAULT_OUT, PREFIX

sys.path.insert(0, str(ROOT / 'scripts/fonts/exciting'))
import render_harness

OUT = DEFAULT_OUT
INK, PAPER, MUTED = '#171b1a', '#faf9f6', '#606a66'
STYLES = ('Regular', 'Semibold', 'Bold', 'Italic', 'BoldItalic')


def path(style):
    return OUT / f'{PREFIX}-{style}.ttf'


@lru_cache(maxsize=256)
def faces(style, size):
    p = path(style); ft = freetype.Face(str(p)); ft.set_char_size(round(size * 64))
    hf = hb.Font(hb.Face(p.read_bytes())); hf.scale = (round(size * 64), round(size * 64))
    return ft, hf


def text(im, x, baseline, string, style='Regular', size=24, color=INK):
    ft, hf = faces(style, size)
    b = hb.Buffer(); b.add_str(string); b.guess_segment_properties(); hb.shape(hf, b, {})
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
    ImageDraw.Draw(im).text((x, y), string, font=ImageFont.truetype(str(path('Regular')), size), fill=MUTED)


def specimen():
    im = Image.new('RGB', (1560, 2130), PAPER)
    label(im, 30, 20, 'Exposure Sans Original 10 — capital sharp s and rupee sign', 25)
    label(im, 30, 60, 'ẞ between B, ß, S and 3; ₹ among the family\'s currency signs. Then words and prices at 25 and 17 px.')
    y = 200
    for style in STYLES:
        label(im, 30, y - 92, style, 15)
        x = text(im, 30, y, 'BẞßS3 ₹€₽₴$£', style, 96)
        y += 128
    y -= 70
    lines = ['STRAẞE · GROẞ · FUẞBALL · GRÜẞE · MAẞE · Straße',
             '₹1,299 · ₹99 · ₹0.50 · ₹ 12,40,000 · €5 · ₽5 · $5 · £5']
    for style in STYLES:
        label(im, 30, y, style, 15); y += 30
        for line in lines:
            for size in (25, 17):
                text(im, 30, y + size, line, style, size)
                y += size + 14
        y += 28
    im.crop((0, 0, im.width, round(y))).save(OUT / 'sharp-s-rupee-10.png')


def native():
    binary = render_harness.harness_binary()
    strings = ['STRAẞE · GROẞ · FUẞBALL · Straße', '₹1,299 · ₹99 · €5 · ₽5 · $5']
    metadata = []
    with tempfile.TemporaryDirectory(prefix='exposure10-native-') as td:
        td = Path(td); jobs = []; rows = []
        for polarity in ('dark', 'light'):
            for style in STYLES:
                for size in (12, 14, 17):
                    pair = []
                    for string in strings:
                        dest = td / f'{len(jobs)}.ppm'
                        jobs.append({'font': str(path(style)), 'text': string, 'size_px': size,
                                     'polarity': polarity, 'padding_px': 6, 'fit': 'vertical', 'out': str(dest)})
                        pair.append(dest)
                    rows.append((polarity, style, size, pair))
        (td / 'jobs.json').write_text(json.dumps({'jobs': jobs}))
        subprocess.run([str(binary), '--batch', str(td / 'jobs.json')], check=True, capture_output=True)
        tiles = [(r, [Image.open(p).convert('RGB') for p in r[3]]) for r in rows]
        cellw = max(t.width for _, pair in tiles for t in pair) + 20
        im = Image.new('RGB', (240 + 2 * cellw, 130 + sum(max(t.height for t in pair) + 8 for _, pair in tiles)), '#eeeeee')
        label(im, 30, 25, 'Original 10 — Expose shipping rasterizer, with its small-size fitting', 24)
        y = 80
        for (polarity, style, size, _), pair in tiles:
            label(im, 22, y + 5, f'{style} {size}px {polarity}', 14)
            for x, tile in zip((240, 240 + cellw), pair): im.paste(tile, (x, y))
            y += max(t.height for t in pair) + 8
        im.save(OUT / 'native-10.png')
        metadata.append({'file': 'native-10.png', 'jobs': len(jobs)})
    return {'sheets': metadata, 'harness_sha256': hashlib.sha256(binary.read_bytes()).hexdigest()}


if __name__ == '__main__':
    specimen()
    report = {'native': native(), 'font_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.glob('*.ttf'))},
              'limits': 'Rendered proof images, not physical-device photographs or measured human reading evidence.'}
    (OUT / 'proof-10.json').write_text(json.dumps(report, indent=2) + '\n')
    print('Wrote the ẞ ₹ specimen and native renders.')
