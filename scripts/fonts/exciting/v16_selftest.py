#!/usr/bin/env python3
"""Check the Exciting v16 contract: spacing, punctuation, colour, construction, coverage and shaping."""
# @ref LLP 0164#v16-spacing-punctuation-colour-and-coverage [tests] — each v16 promise is measured, not eyeballed

from __future__ import annotations

import argparse
import itertools
import unicodedata
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont
import uharfbuzz as hb

import build_exciting
import gates

HANDOFF = build_exciting.REPO_ROOT / "fonts/exciting/handoff"
DEFAULT_FONT = HANDOFF / "Exciting-Black-v16.ttf"
BASELINE = HANDOFF / "Exciting-Regular-v15.ttf"
SCALE = 0.71 / 0.7275  # em_scale: caps on Exposure Sans Original 08's 710
ASCII = ("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
         ".,:;!?\"()[]{}“”‘’«»-–—/&@#%*")


def units(value: float) -> int:
    return round(value * 1000 * SCALE)


def bounds(font: TTFont, name: str) -> tuple:
    pen = BoundsPen(font.getGlyphSet())
    font.getGlyphSet()[name].draw(pen)
    return pen.bounds


def glyph(font: TTFont, char: str) -> str:
    return font.getBestCmap()[ord(char)]


def shape(font: hb.Font, text: str) -> list:
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    hb.shape(font, buffer, {})
    return [(info.codepoint, pos.x_advance, pos.x_offset, pos.y_offset)
            for info, pos in zip(buffer.glyph_infos, buffer.glyph_positions)]


def names_of(font: TTFont, shaped: list) -> list:
    order = font.getGlyphOrder()
    return [order[gid] for gid, *_ in shaped]


def ink_rows(font: TTFont, name: str, step: int = 4) -> dict:
    """Leftmost/rightmost ink per scanline band, from the flattened outline."""
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    from fontTools.pens.basePen import BasePen

    segments = []

    class Flatten(BasePen):
        def _moveTo(self, p):
            self.start = self.last = p

        def _lineTo(self, p):
            segments.append((self.last, p))
            self.last = p

        def _curveToOne(self, a, b, c):
            p0 = self.last
            for i in range(1, 17):
                t = i / 16
                u = 1 - t
                p = (u**3 * p0[0] + 3*u*u*t * a[0] + 3*u*t*t * b[0] + t**3 * c[0],
                     u**3 * p0[1] + 3*u*u*t * a[1] + 3*u*t*t * b[1] + t**3 * c[1])
                segments.append((self.last, p))
                self.last = p

        def _qCurveToOne(self, a, b):
            p0 = self.last
            for i in range(1, 17):
                t = i / 16
                u = 1 - t
                p = (u*u * p0[0] + 2*u*t * a[0] + t*t * b[0], u*u * p0[1] + 2*u*t * a[1] + t*t * b[1])
                segments.append((self.last, p))
                self.last = p

        def _closePath(self):
            if self.last != self.start:
                segments.append((self.last, self.start))

    gs = font.getGlyphSet()
    recording = DecomposingRecordingPen(gs)
    gs[name].draw(recording)
    recording.replay(Flatten(gs))
    rows = {}
    for y in range(-400, 1200, step):
        xs = sorted(x0 + (x1 - x0) * (y + 0.5 - y0) / (y1 - y0)
                    for (x0, y0), (x1, y1) in segments
                    if (y0 <= y + 0.5 < y1) or (y1 <= y + 0.5 < y0))
        if xs:
            rows[y] = (xs[0], xs[-1])
    return rows


def check(font_path: Path) -> None:
    font_path = font_path.resolve()
    font = TTFont(font_path)
    baseline = TTFont(BASELINE)
    hb_font = hb.Font(hb.Face(font_path.read_bytes()))
    cmap = font.getBestCmap()
    hmtx = font["hmtx"]
    names = font["name"]

    # Metadata and metrics.
    assert names.getDebugName(1) == "Exciting Black" and names.getDebugName(2) == "Regular"
    assert names.getDebugName(16) == "Exciting" and names.getDebugName(17) == "Black"
    assert names.getDebugName(6) == "Exciting-Black"
    assert names.getDebugName(5) == "Version 0.160" and abs(font["head"].fontRevision - 0.16) < 1e-3
    assert font["OS/2"].usWeightClass == 900
    assert font["post"].underlineThickness >= 80, font["post"].underlineThickness
    assert font["OS/2"].sCapHeight == 710 == bounds(font, "H")[3]
    assert font["OS/2"].sxHeight == units(0.59) == bounds(font, "x")[3]
    assert bounds(font, "l")[3] == units(0.80), "v16 ascender is 0.80 of the design em"

    # Spacing: j is spaced by its stem and hangs its foot; f/k/K lose their slack.
    i_adv, i_lsb = hmtx[glyph(font, "i")]
    j_adv, j_lsb = hmtx[glyph(font, "j")]
    assert j_adv == i_adv and j_lsb < -60, (j_adv, i_adv, j_lsb)
    j_rows = ink_rows(font, glyph(font, "j"))
    i_rows = ink_rows(font, glyph(font, "i"))
    assert abs(j_rows[200][0] - i_rows[200][0]) <= 2, "j's stem must sit where i's does"
    for char, limit in (("f", 45), ("k", 32), ("K", 32)):
        name = glyph(font, char)
        rsb = hmtx[name][0] - bounds(font, name)[2]
        assert rsb <= limit, (char, rsb)

    # Punctuation: one dot size, a text colon, a clock colon, descending inverted marks.
    # Measure every dot through its centre row (the ellipsis shares the radius).
    low_dot, high_dot = units(0.0884), units(0.59 - 0.0884)
    dot_widths = {}
    for char, y in ((".", low_dot), (",", low_dot), (":", low_dot), (";", high_dot), ("!", low_dot),
                    ("?", low_dot), ("·", units(0.295)), ("…", low_dot)):
        rows = ink_rows(font, glyph(font, char), step=2)
        left, right = rows[min(rows, key=lambda row: abs(row - y))]
        dot_widths[char] = right - left
    dot_widths.pop("…")
    assert max(dot_widths.values()) - min(dot_widths.values()) <= 3, dot_widths
    colon = bounds(font, "colon")
    assert abs(colon[1]) <= 2 and abs(colon[3] - units(0.59)) <= 2, colon
    clock = bounds(font, "colon.clock")
    assert abs((clock[1] + clock[3]) / 2 - 355) <= 3, clock
    for char in "¡¿":
        low, high = bounds(font, glyph(font, char))[1::2]
        assert low < -100 and abs(high - units(0.59)) <= 14, (char, low, high)
    dashes = [bounds(font, name) for name in ("hyphen", "endash", "emdash")]
    assert max(b[1] + b[3] for b in dashes) - min(b[1] + b[3] for b in dashes) <= 2, dashes
    assert max(b[3] - b[1] for b in dashes) - min(b[3] - b[1] for b in dashes) <= 1, dashes
    math = ["plus", "minus", "equal", "multiply", "divide", "less", "greater", "plusminus"]
    assert len({hmtx[name][0] for name in math}) == 1, {name: hmtx[name][0] for name in math}
    assert abs(sum(bounds(font, "plus")[1::2]) / 2 - sum(bounds(font, "minus")[1::2]) / 2) <= 1
    fences = [bounds(font, name) for name in ("parenleft", "bracketleft", "braceleft")]
    assert max(b[1] for b in fences) - min(b[1] for b in fences) <= 2, fences
    assert max(b[3] for b in fences) - min(b[3] for b in fences) <= 2, fences

    # Construction repairs.
    glyf = font["glyf"]
    assert glyf["percent"].numberOfContours == 5 and glyf["AE"].numberOfContours == 2
    m_rows = ink_rows(font, "M", step=2)
    middle = hmtx["M"][0] / 2
    assert any(left <= middle <= right for y, (left, right) in m_rows.items() if 0 <= y <= 6), "M vertex on the baseline"
    assert bounds(font, "ampersand")[1] <= -10, "ampersand overshoots like o"
    three = bounds(font, "three")
    assert abs(three[3] - bounds(font, "O")[3]) <= 1 and three[1] <= -10, three
    z = bounds(font, "Z")
    assert z[1] >= 0 and z[3] <= 710, z
    zero_lsb = hmtx["zero"][1]
    for name in ("four", "seven"):
        assert abs(hmtx[name][1] - zero_lsb) <= 3, (name, hmtx[name][1], zero_lsb)

    # Coverage never shrinks, and the new utility characters are present.
    assert set(baseline.getBestCmap()) <= set(cmap)
    for codepoint in (0x00B7, 0x2039, 0x203A, 0x201A, 0x201E, 0x00B1, 0x2007, 0x2009, 0x200A, 0x202F):
        assert codepoint in cmap, hex(codepoint)

    # Contextual forms and the tabular clock.
    assert "colon.clock" in names_of(font, shape(hb_font, "12:34"))
    assert "colon" in names_of(font, shape(hb_font, "a:b"))
    assert "hyphen.case" in names_of(font, shape(hb_font, "A-Z"))
    assert "hyphen" in names_of(font, shape(hb_font, "Wi-Fi"))
    widths = {sum(p[1] for p in shape(hb_font, f"{h:02d}:{m:02d}")) for h in range(24) for m in range(60)}
    assert len(widths) == 1, widths
    for first, second in itertools.product("0123456789:", repeat=2):
        text = first + second
        assert sum(p[1] for p in shape(hb_font, text)) == sum(hmtx[font.getGlyphOrder()[g]][0]
                                                               for g, *_ in shape(hb_font, text)), text

    # Kerning families added in v16.
    def kern(pair: str) -> int:
        shaped = shape(hb_font, pair)
        return shaped[0][1] - hmtx[font.getGlyphOrder()[shaped[0][0]]][0]
    for pair in ("Av", "FA", "Ly", "ko", "Ko", "RV", "ro", "f."):
        assert kern(pair) < 0, (pair, kern(pair))
    for pair in ("gj", "qj", "(j"):
        assert kern(pair) > 0, (pair, kern(pair))

    # No ink collisions in the ASCII working set.
    rows = {char: ink_rows(font, glyph(font, char)) for char in ASCII}
    worst = []
    for a, b in itertools.product(ASCII, repeat=2):
        offset = shape(hb_font, a + b)[0][1]
        shared = rows[a].keys() & rows[b].keys()
        if shared:
            gap = min(rows[b][y][0] + offset - rows[a][y][1] for y in shared)
            worst.append((gap, a + b))
    worst.sort()
    assert worst[0][0] > 0, worst[:8]

    # Every canonical composition shapes identically from NFC and NFD.
    compositions = 0
    for codepoint in sorted(cmap):
        character = chr(codepoint)
        decomposed = unicodedata.normalize("NFD", character)
        if decomposed != character and all(ord(part) in cmap for part in decomposed[:1]):
            assert shape(hb_font, character) == shape(hb_font, decomposed), character
            compositions += 1

    # Counters: admitted in the shipping configuration; the unfitted 1x case stays open.
    fitted = gates.counter_area_gate(font_path, font, fit="vertical")
    assert fitted["status"] == "PASS", fitted["summary"]
    unfitted = gates.counter_area_gate(font_path, font, fit="off")
    for name, polarities in unfitted["measurements"]["glyphs"].items():
        for counter in polarities["dark"]["counters"].values():
            assert counter["minimum_sampled_counter_area_px2"] >= 4, (name, counter)
    assert unfitted["measurements"]["glyphs"]["e"]["dark"]["minimum_sampled_counter_area_px2"] >= 7
    print(f"PASS: v16 metadata/metrics, j/f/k/K spacing, one dot size, text and clock colons, "
          f"descending inverted marks, dash/maths/fence systems, %/AE/M/&/3/Z/4/7 repairs, "
          f"{len(cmap)} mapped characters, calt forms, {len(widths)} clock width, kerning families, "
          f"no ASCII collisions (min gap {worst[0][0]:.0f} at {worst[0][1]!r}), {compositions} NFC/NFD compositions, "
          f"fitted counters ({fitted['summary']})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", type=Path, default=DEFAULT_FONT)
    check(parser.parse_args().font)
