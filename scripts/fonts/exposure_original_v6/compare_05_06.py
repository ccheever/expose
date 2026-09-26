#!/usr/bin/env python3
"""Focused, reproducible 05/06 proofs with HarfBuzz/FreeType and Expose."""
# @ref LLP 0092#original-06-stem-spacing-and-heavy-master-centering — judge rhythm in ordinary words, not isolated glyphs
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

OLD = ROOT / 'fonts/exposure-sans/original-05'
NEW = DEFAULT_OUT
INK, PAPER, MUTED = '#171b1a', '#faf9f6', '#606a66'


def path(version, style):
    return (NEW if version == '06' else OLD) / f'ExposureSansOriginal{version}-{style}.ttf'


@lru_cache(maxsize=256)
def faces(version, style, size):
    p = path(version, style); ft = freetype.Face(str(p)); ft.set_char_size(round(size * 64))
    hf = hb.Font(hb.Face(p.read_bytes())); hf.scale = (round(size * 64), round(size * 64))
    return ft, hf


def text(im, x, baseline, string, version='06', style='Regular', size=24, color=INK, features=None):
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
    ImageDraw.Draw(im).text((x, y), string, font=ImageFont.truetype(str(path('05', 'Regular')), size), fill=MUTED)


def spacing_sheet(styles, filename):
    im = Image.new('RGB', (1500, 1990), PAPER)
    label(im, 30, 20, 'Exposure Sans Original 05 / 06 — stem letters on the n / H standard', 25)
    label(im, 30, 61, 'Top in each pair: 05 preserved. Bottom: 06 revised. 96px / 25px / 17px; HarfBuzz + unhinted FreeType, zero tracking.')
    for i, style in enumerate(styles):
        y = 120 + i * 465; label(im, 30, y - 24, style, 20)
        for j, version in enumerate(('05', '06')):
            yy = y + 70 + j * 196; label(im, 30, yy - 44, version, 17)
            text(im, 85, yy, 'Illinois  Lily  Ŀ  Ilı', version, style, 96)
            text(im, 85, yy + 50, 'little · still · will · Illinois · minimum · Lily · Milan · Hill · IJssel · ij', version, style, 25)
            text(im, 85, yy + 84, 'Your files, messages, and settings are ready. Call Lily when you arrive in Illinois. Still filling in.', version, style, 17)
    im.save(NEW / filename)


def centering_sheet():
    im = Image.new('RGB', (1500, 2060), PAPER)
    label(im, 30, 20, 'Exposure Sans Original 05 / 06 — punctuation, bars, quotes and accents through the weights', 25)
    label(im, 30, 61, 'Regular is nearly unchanged; the corrections live in the Bold master and fade in through Medium and Semibold.')
    for i, style in enumerate(('Regular', 'Medium', 'Semibold', 'Bold')):
        y = 128 + i * 480; label(im, 30, y - 28, style, 20)
        for j, version in enumerate(('05', '06')):
            yy = y + 66 + j * 212; label(im, 30, yy - 44, version, 17)
            text(im, 85, yy, 'Ready? Yes. “Quoted,” ‘yes’ 9:09 ¡Sí!', version, style, 62)
            text(im, 85, yy + 62, 'e-mail · 3−1=2 · a=b · (Ready?) · and/or · ~5 · ¬x · Ïsland · ż ė ï Ë · Ἁ Ὑ', version, style, 30)
            text(im, 85, yy + 104, 'Saved. Done! Ready? “Hello,” she said; 9:09 (and/or) e-mail, 3−1=2, 1969, naïve Ïsland, Ŀ ŀ.', version, style, 20)
            text(im, 85, yy + 136, 'Saved. Done! Ready? “Hello,” she said; 9:09 (and/or) e-mail, 3−1=2, 1969, naïve Ïsland, Ŀ ŀ.', version, style, 15)
    im.save(NEW / 'centering-05-06.png')


def reading_sheet():
    im = Image.new('RGB', (1460, 1950), PAPER)
    label(im, 30, 20, 'Exposure Sans Original 05 / 06 — ordinary reading', 25)
    label(im, 30, 63, 'Same text, size, zero added tracking. 06 above / 05 below each label. Both retain the 1.190em metrics.')
    strings = ['Your files, messages, and settings are ready. Call Lily when you arrive in Illinois.',
               'On Friday morning, Milan checked the train times and sent a message to his sister.',
               'The next train leaves at 11:18. There is still time to pick up coffee and read the notes.']
    for i, style in enumerate(STYLES):
        y = 155 + i * 220; label(im, 30, y - 50, style, 19)
        for j, version in enumerate(('06', '05')):
            for k, string in enumerate(strings):
                text(im, 85, y + j * 86 + k * 24, string, version, style, 17)
            label(im, 30, y - 14 + j * 86, version, 14)
    im.save(NEW / 'reading-05-06.png')


def focused():
    spacing_sheet(('Regular', 'Medium', 'Semibold', 'Bold'), 'spacing-05-06.png')
    spacing_sheet(('Italic', 'MediumItalic', 'SemiboldItalic', 'BoldItalic'), 'spacing-italic-05-06.png')
    centering_sheet()
    reading_sheet()


def native():
    binary = render_harness.harness_binary()
    strings = ['Illinois · little · still · Lily · Milan · Hill',
               'Ready? Yes. “Hello,” 9:09 e-mail 3−1=2 (and/or)',
               'Naïve Ïsland · Ŀ ŀ · Ἁ Ὑ · 1969 · ¡Sí! ~5']
    metadata = []
    for italic in (False, True):
      with tempfile.TemporaryDirectory(prefix='exposure06-native-') as td:
        td = Path(td); jobs = []; rows = []
        for polarity in ('dark', 'light'):
            for style in (('Italic', 'BoldItalic') if italic else ('Regular', 'Bold')):
                for size in (12, 14, 16, 18):
                    for string in strings:
                        pair = []
                        for version in ('05', '06'):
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
        label(im, 30, 25, '05 preserved / 06 revised — Expose shipping rasterizer', 24)
        label(im, 220, 68, 'ORIGINAL 05'); label(im, 220 + cellw, 68, 'ORIGINAL 06')
        y = 98
        for (polarity, style, size, _), pair in tiles:
            label(im, 22, y + 5, f'{style} {size}px {polarity}', 14)
            for x, tile in zip((220, 220 + cellw), pair): im.paste(tile, (x, y))
            y += max(t.height for t in pair) + 8
        filename = 'native-italic-05-06.png' if italic else 'native-05-06.png'
        im.save(NEW / filename)
        metadata.append({'file': filename, 'jobs': len(jobs)})
    return {'sheets': metadata, 'harness_sha256': hashlib.sha256(binary.read_bytes()).hexdigest()}


if __name__ == '__main__':
    focused()
    report = {'native': native(), 'font_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(NEW.glob('*.ttf'))},
        'limits': 'Rendered proof images, not physical-device photographs or measured human reading evidence.'}
    (NEW / 'comparison-05-06.json').write_text(json.dumps(report, indent=2) + '\n')
    print('Wrote spacing, centering, ordinary reading and native comparisons.')
