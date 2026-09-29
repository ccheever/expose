#!/usr/bin/env python3
"""Focused, reproducible 08/09 proofs, and native renders through Expose's rasterizer."""
# @ref LLP 0092#original-09-heavy-greek-diagonals-and-interface-forms — judge each 09 correction in ordinary text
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
from build import ROOT, DEFAULT_OUT

sys.path.insert(0, str(ROOT / 'scripts/fonts/exciting'))
import render_harness

OLD = ROOT / 'fonts/exposure-sans/original-08'
NEW = DEFAULT_OUT
INK, PAPER, MUTED = '#171b1a', '#faf9f6', '#606a66'


def path(version, style):
    return (NEW if version == '09' else OLD) / f'ExposureSansOriginal{version}-{style}.ttf'


@lru_cache(maxsize=256)
def faces(version, style, size):
    p = path(version, style); ft = freetype.Face(str(p)); ft.set_char_size(round(size * 64))
    hf = hb.Font(hb.Face(p.read_bytes())); hf.scale = (round(size * 64), round(size * 64))
    return ft, hf


def text(im, x, baseline, string, version='09', style='Regular', size=24, color=INK, features=None):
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
    ImageDraw.Draw(im).text((x, y), string, font=ImageFont.truetype(str(path('09', 'Regular')), size), fill=MUTED)


def pair_sheet(filename, title, note, big, lines, styles, big_size=96, width=1560):
    """For each style: the big string in 08 then 09, then each line at 25px and 17px, 08 then 09."""
    block = 2 * (big_size * 1.25) + len(lines) * 2 * 2 * 34 + 70
    im = Image.new('RGB', (width, round(110 + len(styles) * block)), PAPER)
    label(im, 30, 20, title, 25); label(im, 30, 60, note)
    y = 110
    for style in styles:
        label(im, 30, y, style, 19); y += 30
        for version in ('08', '09'):
            label(im, 30, y + big_size * .55, version, 14)
            text(im, 85, y + big_size, big, version, style, big_size)
            y += big_size * 1.25
        for line in lines:
            for size in (25, 17):
                for version in ('08', '09'):
                    label(im, 30, y + 6, f'{version} {size}', 12)
                    text(im, 85, y + size + 6, line, version, style, size)
                    y += 34
        y += 40
    im.save(NEW / filename)


def focused():
    pair_sheet('greek-08-09.png', 'Exposure Sans Original 08 / 09 — heavy Greek',
               'Λ and Δ take A\'s legs in every master; Bold ζ ξ ς are regrown at the family\'s stem and horizontal weights.',
               'AΛΔ ζξς εσο', ['ΔΙΑΓΡΑΦΗ · ΛΑΘΟΣ · ΑΛΛΑΓΗ ΔΕΔΟΜΕΝΩΝ · Εγγραφή',
                               'Διαγραφή λογαριασμού · σύνδεση ζωής · ξένος · Δίκτυο και διαδίκτυο'],
               ('Bold', 'Semibold', 'BoldItalic', 'Regular'))
    pair_sheet('diagonals-08-09.png', 'Exposure Sans Original 08 / 09 — heavy diagonals',
               'Bold V W X Y v w x y У Ж ж reach 0.82-0.90 of the stem (08: 0.64-0.85), keeping each letter\'s thick and thin strokes.',
               'AVWXY NMKZ vwxy nmkz', ['WAVY · Wi-Fi & Bluetooth · Wallpaper · Privacy · Every day · Keyboard',
                                        'Вход · Жёлтый · Уведомления · Next text box · Your way'],
               ('Bold', 'Semibold', 'Medium', 'BoldItalic'))
    pair_sheet('marks-08-09.png', 'Exposure Sans Original 08 / 09 — heavy horns and marks',
               'Bold horns, hook above, ogonek, cedilla, comma below and breathings grow with the letters; circumflex, caron, breve and ring already did.',
               'ơư ƠƯ ả ąęį çș ἀἁ', ['Người được những Trường · Ưu tiên · Cài đặt · Kết nối',
                                   'Sprzęt · Français · Ayarlar · Setări · Ἀθῆναι · įjungti'],
               ('Bold', 'Semibold', 'BoldItalic'))
    pair_sheet('spacing-08-09.png', 'Exposure Sans Original 08 / 09 — spacing and kerning',
               'її and ЇЇ clear; γγ opens; j on i\'s stem; Regular м like М; V W X Y before round capitals and D like O; x beside rounds.',
               'її Її γγ Fiji мн', ['Я бачу її. Її телефон · Εγγραφή · Αγγλικά · Enjoy Fiji hijack · Время Модем',
                                  'YOUR VOLUME · YOYO · WOW · DAY · DVD · next text box · flex'],
               ('Regular', 'Bold', 'Italic'))
    interface_sheet()


def interface_sheet():
    im = Image.new('RGB', (1560, 1260), PAPER)
    label(im, 30, 20, 'Exposure Sans Original 08 / 09 — figure colon, case forms and new characters', 25)
    label(im, 30, 60, 'calt raises a colon only between figures; case (when the text is set in capitals) lifts fences, dashes, guillemets, ¡ ¿ and ·.')
    y = 200
    for style in ('Regular', 'Bold'):
        for version in ('08', '09'):
            label(im, 30, y - 92, f'{version} {style}  ·  9:41, 10:08, 16:9, “Note:”, then 10:08 with tnum', 15)
            x = text(im, 30, y, '9:41 · 10:08 · 16:9 · Note: 3', version, style, 64)
            text(im, x + 40, y, '10:08', version, style, 64, features={'tnum': True})
            y += 118
    for style in ('Regular', 'Bold'):
        label(im, 30, y - 80, f'09 {style}  ·  case off, then case on', 15)
        x = text(im, 30, y, '(WI-FI) «ÇA» ¡HOLA!', '09', style, 50)
        text(im, x + 40, y, '(WI-FI) «ÇA» ¡HOLA! L·L', '09', style, 50, features={'case': True})
        y += 104
    for style in ('Regular', 'Bold', 'Italic', 'BoldItalic'):
        label(im, 30, y - 84, f'09 {style}  ·  new characters', 15)
        text(im, 30, y, 'Wi‑Fi ‐‒― ʼʻ 5′11″ №5 ∆Ω ₽150 ₴200 ₺100', '09', style, 54)
        y += 104
    im.save(NEW / 'interface-08-09.png')


def native():
    binary = render_harness.harness_binary()
    strings = ['ΔΙΑΓΡΑΦΗ ΛΑΘΟΣ · σύνδεσης ζωή ξένος',
               'WAVY Every day · Người được · її · Fiji',
               '9:41 · Note: · (and/or) · ₽ ₴ ₺ №']
    metadata = []
    for italic in (False, True):
      with tempfile.TemporaryDirectory(prefix='exposure09-native-') as td:
        td = Path(td); jobs = []; rows = []
        for polarity in ('dark', 'light'):
            for style in (('Italic', 'BoldItalic') if italic else ('Regular', 'Semibold', 'Bold')):
                for size in (12, 14, 17):
                    for string in strings:
                        pair = []
                        for version in ('08', '09'):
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
        label(im, 30, 25, '08 preserved / 09 revised — Expose shipping rasterizer, unfitted', 24)
        label(im, 220, 68, 'ORIGINAL 08'); label(im, 220 + cellw, 68, 'ORIGINAL 09')
        y = 98
        for (polarity, style, size, _), pair in tiles:
            label(im, 22, y + 5, f'{style} {size}px {polarity}', 14)
            for x, tile in zip((220, 220 + cellw), pair): im.paste(tile, (x, y))
            y += max(t.height for t in pair) + 8
        filename = 'native-italic-08-09.png' if italic else 'native-08-09.png'
        im.save(NEW / filename)
        metadata.append({'file': filename, 'jobs': len(jobs)})
    return {'sheets': metadata, 'harness_sha256': hashlib.sha256(binary.read_bytes()).hexdigest()}


if __name__ == '__main__':
    focused()
    report = {'native': native(), 'font_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(NEW.glob('*.ttf'))},
        'limits': 'Rendered proof images, not physical-device photographs or measured human reading evidence.'}
    (NEW / 'comparison-08-09.json').write_text(json.dumps(report, indent=2) + '\n')
    print('Wrote Greek, diagonal, mark, spacing, interface and native comparisons.')
