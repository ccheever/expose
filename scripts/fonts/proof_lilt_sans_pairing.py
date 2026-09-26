#!/usr/bin/env python3
"""Compare Lilt v7/Sans 06 with Lilt v8/Sans 07 at identical sizes and roles.

Run with the font-toolchain Python. These are HarfBuzz/FreeType compositions,
not device screenshots; each family's own proof contains shipping-renderer
evidence. No added tracking, rescaling, or synthetic font weights are used.
"""
# @ref LLP 0092#where-the-character-goes-instead — Sans carries recurring UI text
# @ref LLP 0159#alternate-concept-exciting-lilt — Lilt is an occasional display voice
from __future__ import annotations

import argparse
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path

import freetype
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont
import uharfbuzz as hb

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'fonts/pairing'
FACES = {}
for generation, number, lilt in [
    ('before', '06', 'fonts/exciting-lilt/versions/v7/ExcitingLilt-Bold.ttf'),
    ('after', '07', 'fonts/exciting-lilt/ExcitingLilt-Bold.ttf'),
]:
    FACES[f'{generation}-lilt'] = ROOT / lilt
    for style in ['Regular', 'Medium', 'Semibold', 'Bold']:
        FACES[f'{generation}-{style}'] = ROOT / (
            f'fonts/exposure-sans/original-{number}/'
            f'ExposureSansOriginal{number}-{style}.ttf'
        )


@lru_cache(maxsize=64)
def face(key, size):
    ft = freetype.Face(str(FACES[key]))
    ft.set_char_size(size * 64)
    shaped = hb.Font(hb.Face(FACES[key].read_bytes()))
    shaped.scale = (size * 64, size * 64)
    return ft, shaped


def shape(value, key, size, features=None):
    ft, font = face(key, size)
    buffer = hb.Buffer()
    buffer.add_str(value)
    buffer.guess_segment_properties()
    hb.shape(font, buffer, features or {})
    assert all(g.codepoint for g in buffer.glyph_infos), (key, value)
    return ft, buffer


def advance(value, key, size, features=None):
    return sum(p.x_advance for p in shape(value, key, size, features)[1].glyph_positions) / 64


def draw_text(im, x, baseline, value, key, size, color, max_width=650, features=None):
    ft, buffer = shape(value, key, size, features)
    run_width = sum(p.x_advance for p in buffer.glyph_positions) / 64
    assert run_width <= max_width, (value, key, size, run_width, max_width)
    offset = 0
    for info, pos in zip(buffer.glyph_infos, buffer.glyph_positions):
        gx = x + offset + pos.x_offset / 64
        pixel_x = math.floor(gx)
        ft.set_transform(
            freetype.Matrix(65536, 0, 0, 65536),
            freetype.Vector(round((gx - pixel_x) * 64), pos.y_offset),
        )
        ft.load_glyph(info.codepoint, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_HINTING)
        bitmap = ft.glyph.bitmap
        if bitmap.width and bitmap.rows:
            raw = bytes(bitmap.buffer)
            packed = b''.join(raw[row * bitmap.pitch:row * bitmap.pitch + bitmap.width]
                              for row in range(bitmap.rows))
            mask = Image.frombytes('L', (bitmap.width, bitmap.rows), packed)
            box = (pixel_x + ft.glyph.bitmap_left, round(baseline - ft.glyph.bitmap_top))
            assert box[0] >= 0 and box[1] >= 0
            assert box[0] + mask.width <= x + max_width, (value, box, mask.size)
            assert box[0] + mask.width <= im.width and box[1] + mask.height <= im.height
            im.paste(color, box, mask)
        offset += pos.x_advance / 64
    return run_width


def paragraph(im, x, baseline, value, key, size, color, max_width=510, leading=26):
    line = ''
    lines = []
    for word in value.split():
        candidate = (line + ' ' + word).strip()
        if line and advance(candidate, key, size) > max_width:
            lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        lines.append(line)
    for index, line in enumerate(lines):
        draw_text(im, x, baseline + index * leading, line, key, size, color, max_width)
    return baseline + (len(lines) - 1) * leading


def proof(reverse):
    background, ink, muted, rule = (
        ('#17221d', '#f6f5ee', '#c4cec7', '#56665c') if reverse else
        ('#faf9f5', '#17221d', '#536359', '#d2d8d0')
    )
    im = Image.new('RGB', (1440, 1590), background)
    painter = ImageDraw.Draw(im)

    def label(x, y, value, size=14, color=muted):
        painter.text((x, y), value, font=ImageFont.load_default(size=size), fill=color)

    label(40, 25, 'One pair, one more drawing', 27, ink)
    label(40, 66, 'Matched text, sizes and roles. HarfBuzz + unhinted FreeType; zero added tracking.', 15)
    for index, (generation, description) in enumerate([
        ('before', 'BEFORE  /  Lilt v7 + Exposure Sans Original 06'),
        ('after', 'NEW CANDIDATES  /  Lilt v8 + Exposure Sans Original 07'),
    ]):
        x = 40 + index * 710
        label(x, 110, description, 15, ink)

        def text(baseline, value, role='Regular', size=17, dx=0, features=None):
            return draw_text(im, x + dx, baseline, value, f'{generation}-{role}',
                             size, ink, max_width=650 - dx, features=features)

        def body(baseline, value):
            return paragraph(im, x, baseline, value, f'{generation}-Regular', 17, ink)

        def divider(y):
            painter.line((x, y, x + 650, y), fill=rule)

        text(244, '10:08', 'lilt', 84, features={'tnum': True})
        text(281, 'Saturday, September 26', size=16)
        label(x, 304, 'Clock 84px / date 16px')
        divider(336)

        label(x, 354, 'WELCOME  /  36px display, 17px body')
        text(414, 'Welcome back.', 'lilt', 36)
        end = body(456, 'Your photos, messages, and settings are ready. Take a moment to make this phone yours.')
        assert end < 531
        painter.rounded_rectangle((x, 540, x + 510, 585), radius=9, outline=ink)
        text(570, 'Continue', 'Medium', dx=18)
        text(620, 'A little more time to settle in.', size=17)
        divider(654)

        label(x, 673, 'CRITICAL ACTION  /  32px display, 17px body')
        text(733, 'Turn off your phone?', 'lilt', 32)
        end = body(775, 'Calls and notifications will pause until you turn it on again.')
        assert end < 832
        text(850, 'Turn off', 'Medium')
        text(850, 'Cancel', dx=134)
        divider(892)

        label(x, 910, 'ROUTINE UI  /  23px semibold, 17px regular and medium')
        text(959, 'Settings & privacy', 'Semibold', 23)
        for baseline, name, value in [
            (1003, 'Allow notifications', 'On'),
            (1048, 'Software update', 'Up to date'),
            (1093, 'Screen time', '1 hr 11 min'),
        ]:
            text(baseline, name, 'Medium')
            text(baseline, value, dx=414)
        divider(1138)

        label(x, 1156, 'DISPLAY DETAIL  /  28px, 17px minimum, 24px symbols')
        text(1210, 'Battery at 4%. Plug in soon.', 'lilt', 28)
        text(1249, 'Made in the USA. “A” is for Alert.', 'lilt', 17)
        text(1292, '« Bonjour »  ‹ 4% › *  10:08', 'lilt', 24)
        divider(1321)

        label(x, 1339, 'SANS DETAIL IN WORDS  /  17px regular, 20px bold')
        text(1385, 'Illinois · little · still · all · (and/or) [beta]')
        text(1427, 'Ready? “Hello,” 9:41 a.m. e-mail (and/or)', 'Bold', 20)
        text(1466, 'Naïve Ïsland · ė ż · Ç G · ¡Sí! 3–5 · Lily', 'Bold', 20)

    label(40, 1510, 'Original drawings. Lilt is for occasional display moments; Sans carries repeated reading.', 15)
    label(40, 1540, 'These are proof compositions, not running-phone screenshots or device legibility approval.', 15)
    return im


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUT)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for key, path in FACES.items():
        with TTFont(path) as font:
            expected = (0.007 if key.endswith('lilt') else 0.006) if key.startswith('before') else (
                0.008 if key.endswith('lilt') else 0.007
            )
            revision = font['head'].fontRevision
            assert abs(revision - expected) < 0.00002, (key, revision, expected)
            manifest[key] = {
                'path': str(path.relative_to(ROOT)),
                'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                'font_revision': revision,
            }
    for reverse in [False, True]:
        proof(reverse).save(args.out / ('pairing-dark.png' if reverse else 'pairing-light.png'))
    (args.out / 'inputs.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(f'Wrote paired proofs and input hashes to {args.out}')


if __name__ == '__main__':
    main()
