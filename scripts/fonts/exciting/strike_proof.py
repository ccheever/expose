#!/usr/bin/env python3
"""Proof sheets for the Exciting bitmap strikes: magnified glyph grids, text lines, phone screens and an atlas.

Text on the screens is shaped with HarfBuzz through the bitmap binary, so the
same default `calt` that a device would apply picks the clock colon, the
capital punctuation and the capital space; kerning is off because a pixel
strike has none. Advances come from the strike, not from `hmtx`, the way a
bootloader drawing from the atlas would place them.
"""
# @ref LLP 0164#v18-bitmap-strike-prototype — strikes are judged on the grid and at device scale

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import freetype
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from strike import PixelGlyph, Zones, render_line  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[3]
STRIKES = REPO_ROOT / "fonts" / "exciting" / "handoff" / "strike"
BITMAP_FONT = STRIKES / "Exciting-Black-v18-bitmap.ttf"
OUTLINE_FONT = REPO_ROOT / "fonts" / "exciting" / "handoff" / "Exciting-Black-v18.ttf"
SANS = REPO_ROOT / "fonts/exposure-sans/original-10/ExposureSansOriginal10-Regular.ttf"
PAPER, INK, GRID, MUTED = (245, 243, 238), (22, 27, 22), (214, 215, 204), (104, 110, 99)
# Nothing Phone (4a) Pro panel, the first bench device: 1260 × 2800.
SCREEN = (1260, 2800)

_cache: dict = {}


def load(ppem: int) -> dict:
    if ppem not in _cache:
        _cache[ppem] = json.loads((STRIKES / f"strike-{ppem}.json").read_text())
    return _cache[ppem]


def glyph_pixels(entry):
    top, left = entry["top"], entry["left"]
    pixels = set()
    for r, row in enumerate(entry["rows"]):
        for c, ch in enumerate(row):
            if ch == "#":
                pixels.add((min(0, left) + c, top - 1 - r))
    return pixels


def strike_glyphs(ppem: int):
    key = ("glyphs", ppem)
    if key not in _cache:
        _cache[key] = {n: PixelGlyph(n, b["advance"], glyph_pixels(b)) for n, b in load(ppem)["bitmaps"].items()}
    return _cache[key]


# --- shaping -----------------------------------------------------------------
def _hb_font():
    if "hb" not in _cache:
        blob = hb.Blob.from_file_path(str(BITMAP_FONT))
        face = hb.Face(blob)
        font = hb.Font(face)
        font.scale = (face.upem, face.upem)
        _cache["hb"] = font
        _cache["names"] = TTFont(BITMAP_FONT).getGlyphOrder()
    return _cache["hb"], _cache["names"]


def shape(text: str):
    """Glyph names for `text` under the font's default features, kerning off."""
    font, names = _hb_font()
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, {"kern": False})
    return [names[info.codepoint] for info in buf.glyph_infos]


def measure(ppem: int, text: str) -> int:
    glyphs = strike_glyphs(ppem)
    return sum(glyphs[n].advance for n in shape(text) if n in glyphs)


def set_text(ppem: int, text: str, scale: int, colour=(255, 255, 255)) -> Image.Image:
    """The shaped line as an RGBA image at `scale` device pixels per strike pixel."""
    data = load(ppem)
    zones = data["zones"]
    glyphs = strike_glyphs(ppem)
    names = shape(text)
    missing = [n for n in names if n not in glyphs]
    if missing:
        raise SystemExit(f"{ppem} ppem strike lacks {missing} for {text!r}")
    top, bottom = zones["asc"] + 1, zones["desc"] - 1
    width = sum(glyphs[n].advance for n in names)
    mask = Image.new("L", (max(1, width), top - bottom), 0)
    x = 0
    for n in names:
        g = glyphs[n]
        for (px_, py_) in g.pixels:
            mask.putpixel((x + px_, top - 1 - py_), 255)
        x += g.advance
    mask = mask.resize((mask.width * scale, mask.height * scale), Image.NEAREST)
    out = Image.new("RGBA", mask.size, colour + (0,))
    out.putalpha(mask)
    return out


def baseline_offset(ppem: int, scale: int) -> int:
    """Device pixels from the top of a set_text image to its baseline."""
    return (load(ppem)["zones"]["asc"] + 1) * scale


def outline_text(text: str, size_px: int, colour=INK, scale: int = 1) -> Image.Image:
    """Antialiased outline rendering (FreeType, unhinted, no embedded bitmaps) for comparison."""
    face = freetype.Face(str(OUTLINE_FONT))
    face.set_pixel_sizes(0, size_px)
    pen = 0.0; glyphs = []
    font, names = _hb_font()
    for name in shape(text):
        index = names.index(name)
        face.load_glyph(index, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_NO_BITMAP)
        g = face.glyph; b = g.bitmap
        raw = bytes(b.buffer)
        rows = b"".join(raw[r * b.pitch:r * b.pitch + b.width] for r in range(b.rows)) if b.rows else b""
        mask = Image.frombytes("L", (b.width, b.rows), rows) if b.rows and b.width else None
        glyphs.append((pen + g.bitmap_left, g.bitmap_top, mask))
        pen += g.advance.x / 64
    asc = int(round(face.size.ascender / 64)); desc = int(round(face.size.descender / 64))
    img = Image.new("RGBA", (int(pen) + 2, asc - desc + 2), colour + (0,))
    alpha = Image.new("L", img.size, 0)
    for x, top, mask in glyphs:
        if mask:
            alpha.paste(mask, (int(round(x)), asc - top), mask)
    img.putalpha(alpha)
    if scale > 1:
        img = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
    return img


# --- sheets ------------------------------------------------------------------
def draw_glyph(img, x0, y0, entry, zones, scale, show_grid=True):
    """Draw one glyph cell: rows from asc+1 down to desc-1, columns 0..advance (plus overhang)."""
    d = ImageDraw.Draw(img)
    top, bottom = zones["asc"] + 1, zones["desc"] - 1
    pixels = glyph_pixels(entry)
    width = max(entry["advance"], max((p[0] + 1 for p in pixels), default=0)) - min(0, min((p[0] for p in pixels), default=0))
    xoff = -min(0, min((p[0] for p in pixels), default=0))
    for y in range(bottom, top):
        for x in range(-xoff, width - xoff):
            X, Y = x0 + (x + xoff) * scale, y0 + (top - 1 - y) * scale
            fill = INK if (x, y) in pixels else PAPER
            d.rectangle((X, Y, X + scale - 1, Y + scale - 1), fill=fill, outline=GRID if show_grid and scale >= 6 else None)
    for zone, colour in ((0, (90, 140, 230)), (zones["xh"], (80, 170, 90)), (zones["cap"], (80, 170, 90))):
        Y = y0 + (top - zone) * scale
        d.line((x0, Y, x0 + width * scale, Y), fill=colour, width=1)
    X = x0 + (entry["advance"] + xoff) * scale
    d.line((X, y0, X, y0 + (top - bottom) * scale), fill=(240, 130, 40), width=1)
    return width * scale


def sheet(ppem: int, out: Path, scale: int = 8, columns: int = 12):
    data = load(ppem)
    zones, bitmaps = data["zones"], data["bitmaps"]
    label = ImageFont.truetype(str(SANS), 12)
    names = [n for n in bitmaps if not n.startswith("space")]
    cell_h = (zones["asc"] - zones["desc"] + 2) * scale + 28
    cell_w = max(max(b["advance"], len(b["rows"][0]) if b["rows"] else 0) for b in bitmaps.values()) * scale + 24
    rows = (len(names) + columns - 1) // columns
    img = Image.new("RGB", (columns * cell_w + 20, rows * cell_h + 50), PAPER)
    d = ImageDraw.Draw(img)
    d.text((12, 10), f"Exciting bitmap strike — {ppem} ppem — stems {zones['stem']}px, x-height {zones['xh']}, caps {zones['cap']}, "
                     f"ascender {zones['asc']}, descender {zones['desc']}  ({scale}× magnified; ✎ = hand-drawn)",
           font=ImageFont.truetype(str(SANS), 16), fill=INK)
    for i, n in enumerate(names):
        x = 12 + (i % columns) * cell_w
        y = 44 + (i // columns) * cell_h
        d.text((x, y), n + (" ✎" if n in data["hand_tuned"] else ""), font=label, fill=MUTED)
        draw_glyph(img, x, y + 18, bitmaps[n], zones, scale)
    img.save(out)
    return img


def line_image(ppem: int, text: str, scale: int, gap: int = 0):
    data = load(ppem)
    zones = Zones(**data["zones"])
    cmap = TTFont(BITMAP_FONT).getBestCmap()
    return render_line(strike_glyphs(ppem), cmap, text, zones, scale, gap)


def lines_sheet(out: Path, samples, ppems=(12, 18, 24), scale=4):
    label = ImageFont.truetype(str(SANS), 14)
    images = []
    for ppem in ppems:
        for text in samples:
            im = set_text(ppem, text, scale, INK)
            flat = Image.new("RGB", im.size, (255, 255, 255)); flat.paste(im, (0, 0), im)
            images.append((f"{ppem} ppem · {scale}×", flat))
    width = max(im.width for _, im in images) + 40
    height = sum(im.height + 34 for _, im in images) + 20
    sheet_img = Image.new("RGB", (width, height), PAPER)
    d = ImageDraw.Draw(sheet_img)
    y = 10
    for caption, im in images:
        d.text((20, y), caption, font=label, fill=MUTED)
        y += 18
        sheet_img.paste(im, (20, y))
        y += im.height + 16
    sheet_img.save(out)


# --- screens -----------------------------------------------------------------
def _put(canvas, ppem, text, x, baseline_y, scale, colour):
    im = set_text(ppem, text, scale, colour)
    canvas.paste(im, (x, baseline_y - baseline_offset(ppem, scale)), im)
    return im.width


def _menu(canvas, items, selected, ppem, scale, x, y, colour, bg, width):
    """A recovery-style list; the selected row is inverted."""
    d = ImageDraw.Draw(canvas)
    zones = load(ppem)["zones"]
    row_h = (zones["asc"] - zones["desc"] + 4) * scale
    for i, item in enumerate(items):
        top = y + i * row_h
        if i == selected:
            d.rectangle((x - 6 * scale, top, x + width, top + row_h - scale), fill=colour)
            _put(canvas, ppem, item, x, top + (zones["asc"] + 2) * scale, scale, bg)
        else:
            _put(canvas, ppem, item, x, top + (zones["asc"] + 2) * scale, scale, colour)
    return y + len(items) * row_h


def fastboot_screen(out: Path, scale: int = 4):
    """A bootloader screen: black, white strike text, one highlighted option."""
    W, H = SCREEN
    canvas = Image.new("RGB", (W, H), (0, 0, 0))
    white, grey = (255, 255, 255), (170, 170, 170)
    margin = 96
    _put(canvas, 24, "FASTBOOT MODE", margin, 240, scale, white)
    pairs = [("PRODUCT", "asteroids"), ("VARIANT", "SM8735 UFS"), ("BOOTLOADER", "expose-2026.09.29"),
             ("BASEBAND", "none"), ("SERIAL", "2C0A1B3D"), ("SECURE BOOT", "yes"), ("DEVICE STATE", "unlocked")]
    y = 400
    for key, value in pairs:
        _put(canvas, 12, key, margin, y, scale, grey)
        _put(canvas, 12, value, margin + 480, y, scale, white)
        y += 17 * scale
    _menu(canvas, ["START", "Restart bootloader", "Recovery mode", "Power off"], 0, 18, scale, margin, 1400, white, (0, 0, 0), W - margin)
    _put(canvas, 12, "Volume ↑↓ move · Power → select", margin, H - 260, scale, grey)
    _put(canvas, 12, "18:08 · 4% · Wi‑Fi off", margin, H - 260 + 20 * scale, scale, grey)
    canvas.save(out)
    return canvas


def recovery_screen(out: Path, scale: int = 4):
    """A recovery screen on paper, in the grayscale system idiom."""
    W, H = SCREEN
    canvas = Image.new("RGB", (W, H), PAPER)
    margin = 96
    _put(canvas, 24, "Expose Recovery", margin, 240, scale, INK)
    _put(canvas, 12, "Your phone couldn't start normally.", margin, 380, scale, INK)
    _put(canvas, 12, "Choose an option.", margin, 380 + 17 * scale, scale, MUTED)
    _put(canvas, 12, "Volume keys move, Power selects.", margin, 380 + 34 * scale, scale, MUTED)
    items = ["Reboot system now", "Reboot to bootloader", "Apply update from ADB", "Wipe data/factory reset",
             "Mount /system", "View recovery logs", "Power off"]
    _menu(canvas, items, 0, 18, scale, margin, 700, INK, PAPER, W - margin)
    _put(canvas, 12, "ASTEROIDS · EXPOSE-2026.09.29", margin, H - 260, scale, MUTED)
    _put(canvas, 12, "18:08 · 4% · Wi‑Fi off", margin, H - 260 + 20 * scale, scale, MUTED)
    canvas.save(out)
    return canvas


def crop(canvas: Image.Image, box, out: Path):
    canvas.crop(box).save(out)


def compare_sheet(out: Path):
    """Strike at integer scale beside the antialiased outline at the same device size, and a naive upscale."""
    label = ImageFont.truetype(str(SANS), 14)
    small = ImageFont.truetype(str(SANS), 12)
    samples = [(24, 4, "Reboot system now"), (18, 4, "FASTBOOT MODE · 18:08 · Wi‑Fi"), (12, 4, "Your phone couldn't start normally.")]
    blocks = []
    for ppem, scale, text in samples:
        size = ppem * scale
        a = set_text(ppem, text, scale, INK)
        b = outline_text(text, size, INK)
        c = outline_text(text, ppem, INK, scale=scale)
        blocks.append((f"{ppem} ppem strike × {scale} = {size} px em", a, f"outline, antialiased at {size} px", b,
                       f"outline antialiased at {ppem} px, then × {scale}", c))
    width = max(max(a.width, b.width, c.width) for _, a, _, b, _, c in blocks) + 60
    height = sum(a.height + b.height + c.height + 90 for _, a, _, b, _, c in blocks) + 40
    sheet_img = Image.new("RGB", (width, height), PAPER)
    d = ImageDraw.Draw(sheet_img)
    d.text((20, 10), "Exciting on a device: hand-finished strike versus the outline", font=label, fill=INK)
    y = 40
    for caption_a, a, caption_b, b, caption_c, c in blocks:
        for caption, im in ((caption_a, a), (caption_b, b), (caption_c, c)):
            d.text((20, y), caption, font=small, fill=MUTED)
            y += 18
            sheet_img.paste(im, (20, y), im)
            y += im.height + 12
        y += 12
    sheet_img.save(out)


def native_strip(out: Path):
    """The strikes at one device pixel per strike pixel: what a 1× panel would show."""
    rows = []
    for ppem in (12, 18, 24):
        im = set_text(ppem, "Recovery · Restart · More options 18:08", 1, INK)
        rows.append(im)
    width = max(r.width for r in rows) + 16
    height = sum(r.height + 6 for r in rows) + 10
    strip = Image.new("RGB", (width, height), (255, 255, 255))
    y = 5
    for im in rows:
        strip.paste(im, (8, y), im)
        y += im.height + 6
    strip.save(out)


def atlas(ppem: int, out: Path, columns: int = 16):
    """A 1-bit sprite sheet: every strike glyph in a fixed cell, baseline shared, for a firmware text path."""
    data = load(ppem)
    zones, bitmaps = data["zones"], data["bitmaps"]
    names = list(bitmaps)
    cell_w = max(max(b["advance"], len(b["rows"][0]) if b["rows"] else 0) for b in bitmaps.values()) + 1
    cell_h = zones["asc"] - zones["desc"] + 2
    rows = (len(names) + columns - 1) // columns
    img = Image.new("1", (columns * cell_w, rows * cell_h), 1)
    index = {}
    for i, n in enumerate(names):
        cx, cy = (i % columns) * cell_w, (i // columns) * cell_h
        baseline = cy + zones["asc"] + 1
        for (x, y) in glyph_pixels(bitmaps[n]):
            img.putpixel((cx + x, baseline - 1 - y), 0)
        index[n] = {"cell": [cx, cy], "advance": bitmaps[n]["advance"]}
    img.save(out)
    (out.with_suffix(".json")).write_text(json.dumps({"ppem": ppem, "cell": [cell_w, cell_h], "baseline_row": zones["asc"] + 1,
                                                       "zones": zones, "glyphs": index}, indent=1) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ppem", default="12,18,24")
    args = parser.parse_args()
    ppems = [int(p) for p in args.ppem.split(",")]
    for ppem in ppems:
        sheet(ppem, STRIKES / f"strike-grid-{ppem}.png", scale=8 if ppem <= 18 else 6, columns=12 if ppem <= 18 else 10)
        atlas(ppem, STRIKES / f"strike-atlas-{ppem}.png")
    lines_sheet(STRIKES / "strike-lines.png", ["FASTBOOT MODE · WARNING: BATTERY LOW", "Recovery · Restart · More options",
                                              "Your phone couldn't start normally. 18:08 · 4% · Wi‑Fi",
                                              "The quick brown fox jumps over the lazy dog 0123456789"])
    fb = fastboot_screen(STRIKES / "strike-screen-fastboot.png")
    rc = recovery_screen(STRIKES / "strike-screen-recovery.png")
    crop(fb, (48, 1340, 1248, 2140), STRIKES / "strike-screen-fastboot-crop.png")
    crop(rc, (48, 640, 1248, 1440), STRIKES / "strike-screen-recovery-crop.png")
    compare_sheet(STRIKES / "strike-compare.png")
    native_strip(STRIKES / "strike-native.png")
    print("wrote proofs to", STRIKES)
