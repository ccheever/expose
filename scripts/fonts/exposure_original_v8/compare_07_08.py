#!/usr/bin/env python3
"""Focused, reproducible 07/08 proofs, and small-size fitting through Expose's rasterizer."""
# @ref LLP 0092#original-08-the-footed-l-returns — judge the restored l in ordinary text
# @ref LLP 0006#rendering-configuration — small text is judged through the shipping rasterizer, fitted and not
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

OLD = ROOT / 'fonts/exposure-sans/original-07'
LILT = ROOT / 'fonts/exciting-lilt/ExcitingLilt-Bold.ttf'
NEW = DEFAULT_OUT
INK, PAPER, MUTED = '#171b1a', '#faf9f6', '#606a66'


def path(version, style):
    return (NEW if version == '08' else OLD) / f'ExposureSansOriginal{version}-{style}.ttf'


@lru_cache(maxsize=256)
def faces(version, style, size):
    p = path(version, style); ft = freetype.Face(str(p)); ft.set_char_size(round(size * 64))
    hf = hb.Font(hb.Face(p.read_bytes())); hf.scale = (round(size * 64), round(size * 64))
    return ft, hf


def text(im, x, baseline, string, version='08', style='Regular', size=24, color=INK, features=None):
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
    ImageDraw.Draw(im).text((x, y), string, font=ImageFont.truetype(str(path('08', 'Regular')), size), fill=MUTED)


def l_sheet(styles, filename):
    im = Image.new('RGB', (1500, 1990), PAPER)
    label(im, 30, 20, 'Exposure Sans Original 07 / 08 — the footed l returns', 25)
    label(im, 30, 61, 'Top in each pair: 07 preserved (plain l). Bottom: 08 (06\'s 64-unit foot on n\'s stem sidebearings). 96px / 25px / 17px.')
    for i, style in enumerate(styles):
        y = 120 + i * 465; label(im, 30, y - 24, style, 20)
        for j, version in enumerate(('07', '08')):
            yy = y + 70 + j * 196; label(im, 30, yy - 44, version, 17)
            text(im, 85, yy, 'Illinois  little  Lily  ł ľ ŀ', version, style, 96)
            text(im, 85, yy + 50, 'little · still · will · Illinois · all · full · Lily · Hill · Allow · Calls', version, style, 25)
            text(im, 85, yy + 84, 'Allow calls and alerts while this phone is locked. All your files will still be available.', version, style, 17)
    im.save(NEW / filename)


def harness_jobs(jobs):
    """Render harness jobs; returns RGB images in job order."""
    binary = render_harness.harness_binary()
    with tempfile.TemporaryDirectory(prefix='exposure08-fit-') as td:
        td = Path(td)
        for index, job in enumerate(jobs):
            job['out'] = str(td / f'{index}.ppm')
        (td / 'jobs.json').write_text(json.dumps({'jobs': jobs}))
        subprocess.run([str(binary), '--batch', str(td / 'jobs.json')], check=True, capture_output=True)
        return [Image.open(job['out']).convert('RGB') for job in jobs]


def fit_sheet(rows, filename, title, note, zoom=1):
    """rows: (label, font path, weight or None, size, text). Left as designed, right fitted."""
    jobs = []
    for _, font, weight, size, string in rows:
        for fit in ('off', 'vertical'):
            job = {'font': str(font), 'text': string, 'size_px': size, 'polarity': 'dark',
                   'padding_px': 4, 'fit': fit}
            if weight:
                job['weight'] = weight
            jobs.append(job)
    tiles = harness_jobs(jobs)
    pairs = [(rows[i][0], tiles[2 * i], tiles[2 * i + 1]) for i in range(len(rows))]
    cell = max(max(a.width, b.width) for _, a, b in pairs) * zoom + 24
    height = 110 + sum(max(a.height, b.height) * zoom + 8 for _, a, b in pairs)
    im = Image.new('RGB', (max(230 + 2 * cell, 1240), height), '#eeeeee')
    label(im, 30, 22, title, 22)
    label(im, 30, 56, note, 14)
    label(im, 230, 84, 'AS DESIGNED (UNFITTED)', 13); label(im, 230 + cell, 84, 'VERTICAL FITTING', 13)
    y = 108
    for name, a, b in pairs:
        label(im, 30, y + 4, name, 14)
        for x, tile in ((230, a), (230 + cell, b)):
            im.paste(tile.resize((tile.width * zoom, tile.height * zoom), Image.NEAREST), (x, y))
        y += max(a.height, b.height) * zoom + 8
    im.save(NEW / filename)
    return len(jobs)


def fit_sheets():
    words = 'Illinois little. (a.m.) Hello, General'
    ui = 'Settings › Software update · 9:41'
    rows = []
    for style, weight in (('Regular', 400), ('Medium', 500), ('Semibold', 600), ('Bold', 700)):
        for size in (11, 12, 13, 14, 16, 18):
            rows.append((f'{style} {size}px', path('08', 'Variable'), weight, size, words if size % 2 == 0 or size == 11 else ui))
    n = fit_sheet(rows, 'small-sizes-08.png', 'Exposure Sans Original 08 at small sizes — Expose rasterizer, 1x',
                  'Each row is one device-pixel render. Fitting snaps baselines, x-height, cap height and horizontal strokes to whole rows below 24 px per em; widths and spacing stay as designed.')
    zoom_rows = [(f'{style} {size}px', path('08', 'Variable'), weight, size, 'Illinois little. (a.m.) Hello')
                 for style, weight in (('Regular', 400), ('Bold', 700)) for size in (12, 14)]
    n += fit_sheet(zoom_rows, 'small-sizes-08-zoom.png', 'The same device pixels, enlarged 4x',
                   'Nearest-neighbour enlargement of the actual renders: fitted tops, baselines and crossbars land on whole rows.', zoom=4)
    italic_rows = [(f'Italic {size}px', path('08', 'Italic-Variable'), 400, size, 'Italic: Illinois little (a.m.) Hello') for size in (12, 14, 16)]
    italic_rows += [(f'Stress {size}px', path('08', 'Variable'), 400, size, 'ÀÉÎÕÜ àéîõü ǖ ΐ ĵ Ωμλ Жжщ 0123456789 %@&$€ ()[]') for size in (12, 14, 16)]
    n += fit_sheet(italic_rows, 'small-sizes-08-italic-stress.png', 'Italic, accents, Greek, Cyrillic and symbols at small sizes, 3x',
                   'Stacked marks, figures and fences keep their shapes; counters stay open.', zoom=3)
    lilt_rows = [(f'Lilt {size}px', LILT, None, size, text) for size in (17, 20, 23)
                 for text in ('Battery at 4%. Welcome back.', '10:08 Turn off your phone?')]
    n += fit_sheet(lilt_rows, 'small-sizes-lilt.png', 'Exciting Lilt v8 from its 17px floor to 23px, 2x',
                   'Lilt is a display face; fitting reaches it only below 24 device pixels per em.', zoom=2)
    return n


def reading_sheet():
    im = Image.new('RGB', (1460, 1950), PAPER)
    label(im, 30, 20, 'Exposure Sans Original 07 / 08 — ordinary reading', 25)
    label(im, 30, 63, 'Same text, size, zero added tracking. 08 above / 07 below each label.')
    strings = ['Call Lily about the Illinois trip: flights leave Friday at 9:45 a.m. from gate B12.',
               'All your files will still be available. Allow calls and alerts while it is locked.',
               'A little more time to settle in; the hotel’s Wi-Fi password is “sunflower-2026”.']
    for i, style in enumerate(STYLES):
        y = 155 + i * 220; label(im, 30, y - 50, style, 19)
        for j, version in enumerate(('08', '07')):
            for k, string in enumerate(strings):
                text(im, 85, y + j * 86 + k * 24, string, version, style, 17)
            label(im, 30, y - 14 + j * 86, version, 14)
    im.save(NEW / 'reading-07-08.png')


def focused():
    l_sheet(('Regular', 'Medium', 'Semibold', 'Bold'), 'footed-l-07-08.png')
    reading_sheet()


def native():
    binary = render_harness.harness_binary()
    strings = ['Illinois · little · still · Lily · all · Hill',
               'Allow calls · All files · Lily will call',
               'ł ľ ŀ ļ ḷ · col·lecció · Ĺlama']
    metadata = []
    for italic in (False, True):
      with tempfile.TemporaryDirectory(prefix='exposure08-native-') as td:
        td = Path(td); jobs = []; rows = []
        for polarity in ('dark', 'light'):
            for style in (('Italic', 'BoldItalic') if italic else ('Regular', 'Bold')):
                for size in (12, 14, 16, 18):
                    for string in strings:
                        pair = []
                        for version in ('07', '08'):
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
        label(im, 30, 25, '07 preserved / 08 revised — Expose shipping rasterizer, unfitted', 24)
        label(im, 220, 68, 'ORIGINAL 07'); label(im, 220 + cellw, 68, 'ORIGINAL 08')
        y = 98
        for (polarity, style, size, _), pair in tiles:
            label(im, 22, y + 5, f'{style} {size}px {polarity}', 14)
            for x, tile in zip((220, 220 + cellw), pair): im.paste(tile, (x, y))
            y += max(t.height for t in pair) + 8
        filename = 'native-italic-07-08.png' if italic else 'native-07-08.png'
        im.save(NEW / filename)
        metadata.append({'file': filename, 'jobs': len(jobs)})
    return {'sheets': metadata, 'harness_sha256': hashlib.sha256(binary.read_bytes()).hexdigest()}


if __name__ == '__main__':
    focused()
    report = {'native': native(), 'fit_jobs': fit_sheets(), 'font_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(NEW.glob('*.ttf'))},
        'limits': 'Rendered proof images, not physical-device photographs or measured human reading evidence.'}
    (NEW / 'comparison-07-08.json').write_text(json.dumps(report, indent=2) + '\n')
    print('Wrote footed-l, ordinary reading, native and small-size fitting comparisons.')
