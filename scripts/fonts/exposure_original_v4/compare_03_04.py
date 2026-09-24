#!/usr/bin/env python3
"""Measure and proof Original 04 against the preserved Original 03."""
# @ref LLP 0092#original-04-heavy-master-and-spacing-corrections — record the before/after evidence
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont
import pathops

from build import ROOT, DEFAULT_OUT

sys.path.insert(0, str(ROOT / 'scripts/fonts/exciting'))
import gates  # noqa: E402
import render_harness  # noqa: E402

OLD = ROOT / 'fonts/exposure-sans/original-03'
NEW = DEFAULT_OUT
LABEL_FONT = NEW / 'ExposureSansOriginal04-Regular.ttf'


def path_of(font, ch):
    return gates._glyph_path(font, font.getBestCmap()[ord(ch)])


def runs(path, y):
    band = pathops.Path()
    band.moveTo(-3000, y - .01)
    band.lineTo(3000, y - .01)
    band.lineTo(3000, y + .01)
    band.lineTo(-3000, y + .01)
    band.close()
    sliced = pathops.op(path, band, pathops.PathOp.INTERSECTION)
    return sorted((c.bounds[0], c.bounds[2]) for c in sliced.contours)


def perpendicular(font, ch, y1, y2, index):
    """Perpendicular stroke width of the index-th scanline run between two heights."""
    path = path_of(font, ch)
    a, b = runs(path, y1)[index], runs(path, y2)[index]
    angle = math.atan2((b[0] + b[1]) / 2 - (a[0] + a[1]) / 2, y2 - y1)
    return round(((a[1] - a[0]) + (b[1] - b[0])) / 2 * math.cos(angle), 1)


def measure():
    report = {'diagonal_to_stem': {}, 'accent_area_ratio_to_regular': {}, 'sidebearings': {}}
    probes = {'N': (250, 460, 1), 'M': (300, 420, 1), 'z': (200, 330, 0), 'Z': (260, 450, 0),
              '2': (180, 300, 0), '7': (200, 400, 0), 'A': (380, 480, 1), 'K': (520, 640, 1), 'k': (400, 470, 1)}
    for label, folder, prefix in (('03', OLD, 'ExposureSansOriginal03'), ('04', NEW, 'ExposureSansOriginal04')):
        for style in ('Regular', 'Semibold', 'Bold'):
            font = TTFont(folder / f'{prefix}-{style}.ttf')
            stem = runs(path_of(font, 'H'), 200)[0]
            stem = stem[1] - stem[0]
            report['diagonal_to_stem'][f'{label} {style}'] = {
                'stem': round(stem), **{ch: round(perpendicular(font, ch, *p) / stem, 2) for ch, p in probes.items()}}
        regular = TTFont(folder / f'{prefix}-Regular.ttf')
        bold = TTFont(folder / f'{prefix}-Bold.ttf')
        ratios = {}
        for mark in ('´', '`', '˝', '¨', '~'):
            areas = []
            for font in (regular, bold):
                pen = AreaPen(font.getGlyphSet())
                font.getGlyphSet()[font.getBestCmap()[ord(mark)]].draw(pen)
                areas.append(abs(pen.value))
            ratios[mark] = round(areas[1] / areas[0], 2)
        report['accent_area_ratio_to_regular'][label] = ratios
        for style in ('Regular', 'Bold'):
            font = TTFont(folder / f'{prefix}-{style}.ttf')
            gs = font.getGlyphSet()
            rows = {}
            for ch in 'HnoATVWXYZzxvwKkELFSs':
                name = font.getBestCmap()[ord(ch)]
                pen = BoundsPen(gs)
                gs[name].draw(pen)
                x0, _, x1, _ = pen.bounds
                rows[ch] = [round(x0), round(gs[name].width - x1)]
            report['sidebearings'][f'{label} {style}'] = rows
    for style in ('Regular', 'Bold'):
        for ch in 'Hno':
            assert report['sidebearings'][f'04 {style}'][ch] == report['sidebearings'][f'03 {style}'][ch], (style, ch)
    bold04 = report['diagonal_to_stem']['04 Bold']
    assert all(.79 <= bold04[ch] <= .95 for ch in 'NMzZ27Kk'), bold04
    assert all(1.2 <= v for v in report['accent_area_ratio_to_regular']['04'].values()), report['accent_area_ratio_to_regular']
    report['font_sha256'] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                             for p in sorted(NEW.glob('ExposureSansOriginal04-*.ttf'))}
    (NEW / 'comparison-03-04.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    return report


def label(im, x, y, s, size=18, fill=(70, 80, 74)):
    ImageDraw.Draw(im).text((x, y), s, font=ImageFont.truetype(str(LABEL_FONT), size), fill=fill)


def native_sheet():
    binary = render_harness.harness_binary()
    strings = ['MINIMUM NUANCE KNOWN · ZAZZLE 2022 · Kazakhstan',
               'Café à Kraków, Győr, Hà Nội · « 1 → 2 »',
               'The Wi-Fi TV at Zoe’s. AVAILABLE TAXI · waxy fizz']
    with tempfile.TemporaryDirectory(prefix='exposure04-native-') as td:
        td = Path(td)
        jobs, rows = [], []
        for polarity in ('dark', 'light'):
            for style in ('Bold', 'Regular'):
                for size in (13, 15, 17):
                    for s in strings:
                        pair = []
                        for folder, prefix in ((OLD, 'ExposureSansOriginal03'), (NEW, 'ExposureSansOriginal04')):
                            out = td / f'{len(jobs)}.ppm'
                            jobs.append({'font': str(folder / f'{prefix}-{style}.ttf'), 'text': s, 'size_px': size,
                                         'polarity': polarity, 'padding_px': 6, 'out': str(out)})
                            pair.append(out)
                        rows.append((polarity, style, size, s, pair))
        (td / 'jobs.json').write_text(json.dumps({'jobs': jobs}))
        subprocess.run([str(binary), '--batch', str(td / 'jobs.json')], check=True, capture_output=True)
        tiles = [(r, [Image.open(p).convert('RGB') for p in r[4]]) for r in rows]
        width = 40 + 170 + max(t.width for _, pair in tiles for t in pair) * 2 + 40
        height = 120 + sum(max(t.height for t in pair) + 8 for _, pair in tiles) + 80
        im = Image.new('RGB', (width, height), '#eeeeee')
        half = (width - 210) // 2
        label(im, 30, 26, 'Exposure Sans Original 03 / 04 — native shipping rasterizer, static TTFs, zero tracking', 24)
        label(im, 210, 76, 'ORIGINAL 03 / PRESERVED', 16)
        label(im, 210 + half, 76, 'ORIGINAL 04 / REVISED', 16)
        y = 104
        for (polarity, style, size, s, _), pair in tiles:
            label(im, 30, y + 6, f'{style} {size}px {polarity}', 15)
            for x, tile in zip((210, 210 + half), pair):
                im.paste(tile, (x, y))
            y += max(t.height for t in pair) + 8
        label(im, 30, y + 20, 'Rendered by the Expose font harness; these are native renderer outputs, not device photographs.', 15)
        im.save(NEW / 'native-03-04.png')
        return {'jobs': len(jobs), 'harness_sha256': hashlib.sha256(binary.read_bytes()).hexdigest()}


if __name__ == '__main__':
    report = measure()
    report['native_sheet'] = native_sheet()
    (NEW / 'comparison-03-04.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({k: report[k] for k in ('diagonal_to_stem', 'accent_area_ratio_to_regular')}, indent=1))
