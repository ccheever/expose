#!/usr/bin/env python3
"""Phone-resolution screens set in Exposure Sans and Exciting Lilt, rasterized by Expose.

Every text run goes through the shipping rasterizer (the font harness) at
device pixels. The screen is a Nothing Phone (4a) Pro panel, 1260 × 2800 at
3 device pixels per logical pixel, and the sizes are logical UI sizes. The
compositor places each run's coverage on its background. The output is a
pixel-exact picture of what the panel would show, meant to be viewed at one
image pixel per device pixel. It is not a photograph of a phone.
"""
# @ref LLP 0006#font-loading-and-fallback — display strings fall back whole, never per glyph
# @ref LLP 0159#coverage-and-whole-string-fallback — Lilt only where it covers the whole string
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unicodedata

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/fonts/exciting'))
import render_harness  # noqa: E402

SCALE = 3
WIDTH, HEIGHT = 1260, 2800
SANS = ROOT / 'fonts/exposure-sans/original-10'
LILT = {600: ROOT / 'fonts/exciting-lilt/ExcitingLilt-Semibold.ttf', 700: ROOT / 'fonts/exciting-lilt/ExcitingLilt-Bold.ttf'}
OUT = ROOT / 'fonts/pairing/phone'


def sans(weight):
    return SANS / f'ExposureSansOriginal10-{weight}.ttf'


class Screen:
    def __init__(self, background):
        self.image = Image.new('RGB', (WIDTH, HEIGHT), background)
        self.runs = []

    def text(self, x, baseline, string, font, size, color, align='left', display=False):
        """Queue a run at logical coordinates; baseline in logical px."""
        self.runs.append(dict(x=x, baseline=baseline, text=string, font=Path(font), size=size,
                              color=color, align=align, display=display))

    def rect(self, x0, y0, x1, y1, fill, radius=0):
        ImageDraw.Draw(self.image).rounded_rectangle(
            [x0 * SCALE, y0 * SCALE, x1 * SCALE - 1, y1 * SCALE - 1], radius=radius * SCALE, fill=fill)


def covers(font_path, string):
    cmap = TTFont(font_path).getBestCmap()
    return all(ord(ch) in cmap for ch in unicodedata.normalize('NFC', string))


def display(screen, x, baseline, string, size, color, align='left', weight=700):
    """A display string: Lilt when Lilt covers all of it, otherwise all of it in Sans at the same weight."""
    if covers(LILT[weight], string):
        screen.text(x, baseline, string, LILT[weight], size, color, align, display=True)
        return 'lilt'
    screen.text(x, baseline, string, sans({600: 'Semibold', 700: 'Bold'}[weight]), size, color, align)
    return 'sans'


def render(screens):
    binary = render_harness.harness_binary()
    with tempfile.TemporaryDirectory(prefix='phone-screens-') as td:
        td = Path(td); jobs = []
        for screen in screens.values():
            for run in screen.runs:
                job = {'font': str(run['font']), 'text': run['text'], 'size_px': run['size'] * SCALE,
                       'polarity': 'dark', 'padding_px': 0, 'device_scale': SCALE,
                       'fit': 'vertical', 'out': str(td / f'{len(jobs)}.ppm')}
                if run['display']:
                    job['tracking'] = 'display'
                jobs.append(job); run['tile'] = Path(job['out'])
        (td / 'jobs.json').write_text(json.dumps({'jobs': jobs}))
        subprocess.run([str(binary), '--batch', str(td / 'jobs.json')], check=True, capture_output=True)
        for screen in screens.values():
            for run in screen.runs:
                tile = Image.open(run['tile']).convert('L')
                coverage = tile.point(lambda v: 255 - v)  # dark polarity: black ink on white
                font = TTFont(run['font'])
                ascent = font['hhea'].ascent / font['head'].unitsPerEm * run['size'] * SCALE
                x = run['x'] * SCALE
                if run['align'] == 'center': x -= tile.width / 2
                elif run['align'] == 'right': x -= tile.width
                top = round(run['baseline'] * SCALE - ascent)
                screen.image.paste(run['color'], (round(x), top), coverage)
    return {'jobs': len(jobs), 'harness_sha256': hashlib.sha256(binary.read_bytes()).hexdigest()}


def lock_screen():
    s = Screen('#101312'); ink, quiet, card = '#f4f4f1', '#9ba19e', '#232826'
    s.text(26, 34, '9:41', sans('Semibold'), 15, ink)
    s.text(394, 34, '82 %', sans('Semibold'), 15, ink, 'right')
    s.text(210, 150, 'Tuesday 29 September', sans('Medium'), 20, ink, 'center')
    # Lilt's Semibold for the clock; its Bold for titles and actions (LLP 0159 suggested use)
    display(s, 210, 262, '10:08', 104, ink, 'center', weight=600)
    y = 330
    for app, when, title, body in [
            ('MESSAGES', 'now', 'Nico', ['The new build is on the phone.', 'GROẞE STRAẞE 12, second floor.']),
            ('CALENDAR', '11:30', 'Design review', ['Room 4 · Lilt v10 and Sans 10', 'Bring the printed proofs']),
            ('WALLET', '09:12', '₹1,299 paid to Chai Point', ['Balance ₹12,40,000 · €5 · ₽5', 'Tap to see the receipt'])]:
        s.rect(16, y, 404, y + 124, card, radius=22)
        s.text(34, y + 30, app, sans('Semibold'), 12, quiet)
        s.text(386, y + 30, when, sans('Regular'), 12, quiet, 'right')
        s.text(34, y + 58, title, sans('Semibold'), 17, ink)
        for i, line in enumerate(body):
            s.text(34, y + 83 + 21 * i, line, sans('Regular'), 15, ink if i == 0 else quiet)
        y += 136
    s.text(210, 900, 'Swipe up to unlock', sans('Regular'), 15, quiet, 'center')
    return s


def alerts():
    s = Screen('#e9eae6'); ink, quiet, card, accent = '#171b1a', '#606a66', '#fbfbf9', '#171b1a'
    s.text(26, 34, '9:41', sans('Semibold'), 15, ink)
    s.text(394, 34, '82 %', sans('Semibold'), 15, ink, 'right')
    notes = []
    y = 92
    for title, body, primary, secondary in [
            ('Storage almost full', ['Free up 2 GB to keep taking', 'photos and videos.'], 'Manage storage', 'Not now'),
            ('Chào mừng trở lại', ['Đăng nhập để tiếp tục đồng bộ', 'ảnh và tin nhắn.'], 'Tiếp tục', 'Để sau'),
            ('Update failed', ['Expose could not install 1.4.2.', 'Your data is safe.'], 'Try again', 'Details')]:
        s.rect(28, y, 392, y + 258, card, radius=28)
        face = display(s, 52, y + 56, title, 28, ink)
        for i, line in enumerate(body):
            s.text(52, y + 92 + 23 * i, line, sans('Regular'), 17, quiet)
        # the dialog's single primary action is a display use site; the secondary is Sans
        s.rect(52, y + 150, 368, y + 198, accent, radius=24)
        action = display(s, 210, y + 181, primary, 17, card, 'center')
        s.text(210, y + 234, secondary, sans('Semibold'), 17, ink, 'center')
        notes.append({'title': title, 'title_face': face, 'action': primary, 'action_face': action})
        y += 276
    return s, notes


def settings():
    s = Screen('#f5f5f2'); ink, quiet, rule, card = '#171b1a', '#6b7470', '#dcdedb', '#ffffff'
    s.text(26, 34, '9:41', sans('Semibold'), 15, ink)
    s.text(394, 34, '82 %', sans('Semibold'), 15, ink, 'right')
    s.text(20, 104, 'Settings', sans('Bold'), 34, ink)
    s.rect(16, 122, 404, 160, '#e7e8e4', radius=12)
    s.text(34, 147, 'Search', sans('Regular'), 17, quiet)
    y = 200
    for header, rows in [
            ('CONNECTIONS', [('Wi‑Fi', 'Expose-5G'), ('Bluetooth', 'On'), ('Mobile data', '4.2 GB')]),
            ('LANGUAGE & REGION', [('Language', 'Deutsch'), ('Region', 'Indien'), ('Currency', '₹ Rupie'),
                                   ('Address', 'GROẞE STRAẞE 12')]),
            ('KEYBOARDS', [('Ελληνικά', 'QWERTY'), ('Русский', 'ЙЦУКЕН'), ('Українська', 'її · Її'),
                           ('Tiếng Việt', 'Telex')])]:
        s.text(34, y, header, sans('Semibold'), 13, quiet)
        y += 12
        s.rect(16, y, 404, y + 48 * len(rows), card, radius=16)
        for i, (label, value) in enumerate(rows):
            base = y + 30 + 48 * i
            s.text(34, base, label, sans('Regular'), 17, ink)
            s.text(386, base, value, sans('Regular'), 17, quiet, 'right')
            if i: s.rect(34, y + 48 * i, 404, y + 48 * i + 1 / SCALE, rule)
        y += 48 * len(rows) + 40
    return s


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, default=OUT)
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    alert_screen, notes = alerts()
    screens = {'lock': lock_screen(), 'alerts': alert_screen, 'settings': settings()}
    meta = render(screens)
    for name, screen in screens.items():
        screen.image.save(a.out / f'{name}.png', optimize=True)
    report = {'panel': {'model': 'Nothing Phone (4a) Pro', 'pixels': [WIDTH, HEIGHT], 'device_pixels_per_logical': SCALE},
              'fonts': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in sorted({run['font'] for s in screens.values() for run in s.runs})},
              'display_choices': notes, **meta,
              'limits': 'Rasterized by Expose at device resolution; not a photograph of a phone and not a reading study.'}
    (a.out / 'screens.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({k: v for k, v in report.items() if k != 'fonts'}, indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main()
