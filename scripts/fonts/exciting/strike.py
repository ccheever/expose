#!/usr/bin/env python3
"""Draw Exciting on the pixel grid: bitmap strikes for boot and recovery screens.

A strike is drawn from the skeletons, not rasterized from the outlines: each
stroke is stamped with a pixel pen of whole-pixel width along its centerline,
rings become rounded boxes with whole-pixel walls, and cuts erase pixels. The
vertical zones (baseline, x-height, cap, ascender, descender) are whole rows.
Per-glyph hand corrections live beside the zones as text art. The result is
embedded as EBDT/EBLC in a copy of the outline font and exported as a sprite
sheet for renderers that have no font stack.
"""
# @ref LLP 0159#the-bitmap-strike — the one faithful homage: pixels chosen on the grid, not scaled outlines
# @ref LLP 0164#v18-bitmap-strike-prototype — strike construction, zones, overrides and embedding

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from fontTools.ttLib import TTFont

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import expand  # noqa: E402

REPO_ROOT = expand.REPO_ROOT
STRIKE_DIR = REPO_ROOT / "fonts" / "exciting" / "strike"
DEFAULT_FONT = REPO_ROOT / "fonts" / "exciting" / "handoff" / "Exciting-Black-v18.ttf"
DEFAULT_OUT = REPO_ROOT / "fonts" / "exciting" / "handoff" / "strike"
ASCII = [chr(c) for c in range(0x21, 0x7F)]
EXTRA = "’‘“”–—…·→←↑↓°¡¿×"
# Every glyph the default-on `calt` can substitute must have a strike too, or a
# renderer would mix bitmaps and outlines in one line ("18:08", "WI-FI", "A · B").
DRAWN_ALTERNATES = ("colon.clock", "hyphen.case", "endash.case", "emdash.case")
CENTRED_ALTERNATES = {"colon.case": "colon", "periodcentered.case": "periodcentered"}
RAISED_ALTERNATES = {"exclamdown.case": "exclamdown", "questiondown.case": "questiondown"}
Pixel = Tuple[int, int]


@dataclass
class Zones:
    """Whole-row alignment for one ppem, in pixels above the baseline."""
    ppem: int
    xh: int
    cap: int
    asc: int
    desc: int
    stem: int
    bar: int

    @classmethod
    def default(cls, ppem: int, knobs: dict, scale: float) -> "Zones":
        px = lambda em: em * scale * ppem
        xh, cap = round(px(knobs["x_height"])), round(px(knobs["cap_height"]))
        asc = max(cap + 1, round(px(knobs["ascender"])))
        desc = -(round(px(-knobs["descender"])) + 1)
        stem = max(1, round(px(knobs["stroke_width"])))
        bar = max(1, round(px(knobs["stroke_width"] * knobs["bar_ratio"])))
        return cls(ppem, xh, cap, asc, desc, stem, bar)


@dataclass
class PixelGlyph:
    name: str
    advance: int
    pixels: set = field(default_factory=set)  # (x, y): x from the origin, y rows above baseline (0 = first row)
    source: str = "drawn"

    def bounds(self):
        if not self.pixels:
            return None
        xs = [p[0] for p in self.pixels]; ys = [p[1] for p in self.pixels]
        return min(xs), min(ys), max(xs) + 1, max(ys) + 1

    def shifted(self, dx: int, dy: int, name: Optional[str] = None) -> "PixelGlyph":
        return PixelGlyph(name or self.name, self.advance, {(x + dx, y + dy) for (x, y) in self.pixels}, source="derived")

    def rows(self) -> List[str]:
        """Text art, top row first, columns from x=0 to the advance (or the ink if wider)."""
        b = self.bounds()
        if not b:
            return []
        x0, y0, x1, y1 = b
        left, right = min(0, x0), max(self.advance, x1)
        return ["".join("#" if (x, y) in self.pixels else "." for x in range(left, right))
                for y in range(y1 - 1, y0 - 1, -1)]


class Warp:
    """Piecewise-linear map from design y (em) to pixel rows, with overshoot folded into the zones."""

    def __init__(self, knobs: dict, zones: Zones, scale: float):
        self.os = knobs["overshoot"]
        self.anchors = sorted([(knobs["descender"], zones.desc), (0.0, 0.0), (knobs["x_height"], zones.xh),
                               (knobs["cap_height"], zones.cap), (knobs["ascender"], zones.asc)])
        self.slope = scale * zones.ppem

    def __call__(self, y: float) -> float:
        for anchor_em, _ in self.anchors:
            if abs(y - anchor_em) <= self.os + 1e-9:
                y = anchor_em
                break
        anchors = self.anchors
        if y <= anchors[0][0]:
            return anchors[0][1] + (y - anchors[0][0]) * self.slope
        if y >= anchors[-1][0]:
            return anchors[-1][1] + (y - anchors[-1][0]) * self.slope
        for (a_em, a_px), (b_em, b_px) in zip(anchors, anchors[1:]):
            if a_em <= y <= b_em:
                if b_em == a_em:
                    return a_px
                return a_px + (y - a_em) / (b_em - a_em) * (b_px - a_px)
        return y * self.slope


def _on_plateau(p: Tuple[float, float], q: Tuple[float, float], stroke: dict) -> bool:
    """True for a level sample pair lying on a pixel row: the warp's folded overshoot, not the design."""
    if stroke.get("kind") == "bar":
        return False
    return abs(p[1] - q[1]) < 1e-9 and abs(p[1] - round(p[1])) < 1e-9


def _window_tangent(points: Sequence[Tuple[float, float]], index: int, reach: float = 1.0) -> Tuple[float, float]:
    """Unit direction from points[index] to the first later sample at least `reach` pixels away."""
    x0, y0 = points[index]
    target = points[-1]
    for candidate in points[index + 1:]:
        if math.hypot(candidate[0] - x0, candidate[1] - y0) >= reach:
            target = candidate
            break
    dx, dy = target[0] - x0, target[1] - y0
    length = math.hypot(dx, dy)
    if length < 1e-9:
        return 0.0, 1.0
    return dx / length, dy / length


def _densify(points: Sequence[Tuple[float, float]], step: float) -> List[Tuple[float, float, float, float]]:
    """Points every `step` along a polyline, with unit tangents."""
    out = []
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        length = math.hypot(x1 - x0, y1 - y0)
        if length < 1e-9:
            continue
        tx, ty = (x1 - x0) / length, (y1 - y0) / length
        n = max(1, int(math.ceil(length / step)))
        for i in range(n):
            t = i / n
            out.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, tx, ty))
    if points:
        x1, y1 = points[-1]
        if out:
            out.append((x1, y1, out[-1][2], out[-1][3]))
    return out


def _inside_superellipse(px: float, py: float, cx: float, cy: float, rx: float, ry: float, n: float) -> bool:
    if rx <= 0 or ry <= 0:
        return False
    return (abs(px - cx) / rx) ** n + (abs(py - cy) / ry) ** n <= 1.0


def _point_in_polygon(x: float, y: float, polygon: Sequence[Tuple[float, float]]) -> bool:
    inside = False
    j = len(polygon) - 1
    for i in range(len(polygon)):
        xi, yi = polygon[i]; xj, yj = polygon[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi:
            inside = not inside
        j = i
    return inside


def _polygon_coverage(x: int, y: int, polygon, samples: int = 4) -> float:
    hits = 0
    for i in range(samples):
        for j in range(samples):
            if _point_in_polygon(x + (i + 0.5) / samples, y + (j + 0.5) / samples, polygon):
                hits += 1
    return hits / (samples * samples)


class Pixelizer:
    def __init__(self, config: dict, knobs: dict, skeletons: Dict[str, dict], font: TTFont, zones: Zones):
        self.config, self.knobs, self.skeletons, self.font, self.zones = config, knobs, skeletons, font, zones
        self.scale = expand.design_scale(config, knobs)
        self.px = self.scale * zones.ppem  # pixels per design em
        self.warp = Warp(knobs, zones, self.scale)
        self.hmtx = font["hmtx"]
        self.exponent = knobs["squareness"]

    # --- geometry helpers -------------------------------------------------
    def pen_width(self, stroke: dict, tangent_y: float, width_scale: float, variables) -> int:
        kind = stroke.get("kind")
        if kind == "stem":
            base = variables["SW"]
        elif kind == "bar":
            base = variables["BAR"]
        elif kind == "diagonal":
            base = variables["DIAG"]
        else:
            base = variables["BAR"] + (variables["SW"] - variables["BAR"]) * abs(tangent_y)
        width = base * width_scale * self.px
        # Full-weight verticals and horizontals take the zone widths exactly.
        if kind == "stem" and abs(width_scale - 1) < 1e-9:
            return self.zones.stem
        if kind == "bar" and abs(width_scale - 1) < 1e-9:
            return self.zones.bar
        return max(1, int(round(width)))

    def zone_clamp(self, start: int, w: int, yc: float) -> int:
        """Keep a level pen run inside its zone when the design edge only overshoots the line.

        The apex of a 2 or 3 sits at the cap plus overshoot; rounding the run's rows
        could push a pixel past the line, so the run is nudged back unless the design
        edge really crosses by more than half a pixel.
        """
        os_px = self.knobs["overshoot"] * self.px
        top_edge, bottom_edge = yc + w / 2, yc - w / 2
        for line in (self.zones.xh, self.zones.cap, self.zones.asc):
            if start + w > line >= start and top_edge < line + 0.5 + os_px:
                start = line - w
        for line in (0, self.zones.desc):
            if start < line < start + w and bottom_edge > line - 0.5 - os_px:
                start = line
        return start

    def stamp_polyline(self, pixels: set, points, stroke, variables):
        """One pen run per row for steep segments and per column for shallow ones.

        Sampling the centre of each crossed row (or column) keeps a diagonal to
        exactly one run per row, the way a bitmap designer would draw it, and
        keeps a stroke that starts on a zone line inside that zone.
        """
        w0 = None
        for index, ((x0, y0), (x1, y1)) in enumerate(zip(points, points[1:])):
            dx, dy = x1 - x0, y1 - y0
            length = math.hypot(dx, dy)
            if length < 1e-9:
                continue
            # The warp flattens overshoot onto the zone lines, so the last samples of a
            # diagonal can run level along the cap or baseline. Steer such a plateau by
            # the tangent over a pixel of centerline; every other sample keeps its own.
            if _on_plateau((x0, y0), (x1, y1), stroke.stroke):
                tx, ty = _window_tangent(points, index)
            else:
                tx, ty = dx / length, dy / length
            w = self.pen_width(stroke.stroke, ty, stroke.width_scale, variables)
            w0 = w
            if abs(ty) >= abs(tx):
                # steep: visit every row the segment crosses
                lo, hi = sorted((y0, y1))
                first, last = int(math.floor(lo)), int(math.ceil(hi)) - 1
                run = w if abs(ty) > 0.85 or stroke.stroke.get("kind") != "diagonal" else min(w + 1, int(round(w / abs(ty))))
                for row in range(first, last + 1):
                    yc = min(max(row + 0.5, lo), hi)
                    xc = x0 + (yc - y0) / dy * dx if dy else x0
                    start = int(round(xc - run / 2))
                    for c in range(start, start + run):
                        pixels.add((c, row))
            else:
                lo, hi = sorted((x0, x1))
                first, last = int(math.floor(lo)), int(math.ceil(hi)) - 1
                for col in range(first, last + 1):
                    xc = min(max(col + 0.5, lo), hi)
                    yc = y0 + (xc - x0) / dx * dy if dx else y0
                    start = self.zone_clamp(int(round(yc - w / 2)), w, yc)
                    for r in range(start, start + w):
                        pixels.add((col, r))
        return w0

    # --- the glyph --------------------------------------------------------
    def draw(self, name: str) -> PixelGlyph:
        payload = self.skeletons[name]
        variables = expand.variable_table(self.knobs)
        base_width = expand.evaluate_expression(payload.get("width"), variables, f"{name}.width")
        body_width = base_width * self.knobs["width"]
        variables = expand.variable_table(self.knobs, body_width)
        advance_units, lsb_units = self.hmtx[name]
        advance = int(round(advance_units * self.zones.ppem / 1000))
        # The origin sits `lsb` pixels left of the body; keep at least one pixel of
        # air on one side of every letter.
        lsb = int(round(lsb_units * self.zones.ppem / 1000))
        origin_x = lsb  # body x = 0 lands here
        # Where a reference edge moves the origin inside the body (j, k, Q), keep the compiled bearing.
        spacing = payload.get("spacing", {})
        left_edge = expand.evaluate_expression(spacing.get("left_edge", 0), variables, "left_edge")
        origin_x = lsb - int(round(left_edge * self.px))

        X = lambda ex: ex * self.px + origin_x
        Y = self.warp
        pixels: set = set()

        prepared = expand._prepare_strokes(payload.get("strokes", []), variables, self.exponent, name)
        for stroke in prepared:
            points = [(X(ex), Y(ey)) for ex, ey in stroke.centerline]
            own: set = set()
            self.stamp_polyline(own, points, stroke, variables)
            # Axis-aligned end cuts: ink never passes a steep end's row or a shallow end's column.
            ys = [pt[1] for pt in points]; xs = [pt[0] for pt in points]
            for end_index in (0, -1):
                if len(points) < 2:
                    break
                ex_, ey_ = points[end_index]
                ordered = points if end_index == 0 else points[::-1]
                # The end's direction is read past any zone plateau, else from its neighbour.
                if _on_plateau(ordered[0], ordered[1], stroke.stroke):
                    dx, dy = _window_tangent(ordered, 0)
                else:
                    dx, dy = ordered[0][0] - ordered[1][0], ordered[0][1] - ordered[1][1]
                # A free end fills its last row or column only when it covers at least half of it.
                if abs(dy) >= abs(dx):
                    if ey_ <= min(ys) + 1e-9:
                        own = {(c, r) for (c, r) in own if r >= math.ceil(ey_ - 0.5)}
                    if ey_ >= max(ys) - 1e-9:
                        own = {(c, r) for (c, r) in own if r <= math.floor(ey_ - 0.5)}
                else:
                    if ex_ <= min(xs) + 1e-9:
                        own = {(c, r) for (c, r) in own if c >= math.ceil(ex_ - 0.5)}
                    if ex_ >= max(xs) - 1e-9:
                        own = {(c, r) for (c, r) in own if c <= math.floor(ex_ - 0.5)}
            pixels |= own

        for ring in payload.get("rings", []):
            cx, cy = expand._point(ring["center"], variables, "center")
            rx = expand.evaluate_expression(ring["rx"], variables, "rx")
            ry = expand.evaluate_expression(ring["ry"], variables, "ry")
            filled = bool(ring.get("filled", False))
            if filled:
                # Dots: a square of the stem's width, one clear row above the x-height when it is a tittle.
                w = max(1, int(round(2 * rx * self.px)))
                h = max(1, int(round(2 * ry * self.px)))
                x0 = int(round(X(cx - rx)))
                bottom = Y(cy - ry)
                if cy - ry > self.knobs["x_height"] - 1e-6:
                    y0 = self.zones.xh + 1
                else:
                    y0 = int(round(bottom))
                for c in range(x0, x0 + w):
                    for r in range(y0, y0 + h):
                        pixels.add((c, r))
                continue
            counter_scale = expand.evaluate_expression(ring.get("counter_scale", 1.0), variables, "counter_scale")
            inner_rx = (rx - variables["SW"]) * variables["CS"] * counter_scale
            inner_ry = (ry - variables["BAR"]) * variables["CS"] * counter_scale
            if ring.get("counter_rx") is not None:
                inner_rx = expand.evaluate_expression(ring["counter_rx"], variables, "counter_rx")
            if ring.get("counter_ry") is not None:
                inner_ry = expand.evaluate_expression(ring["counter_ry"], variables, "counter_ry")
            x0, x1 = int(round(X(cx - rx))), int(round(X(cx + rx)))
            y0, y1 = int(round(Y(cy - ry))), int(round(Y(cy + ry)))
            wall_x = max(1, int(round((rx - inner_rx) * self.px)))
            wall_y = max(1, int(round((ry - inner_ry) * self.px)))
            if abs((rx - inner_rx) - variables["SW"]) < 0.02:
                wall_x = self.zones.stem
            if abs((ry - inner_ry) - variables["BAR"]) < 0.02:
                wall_y = self.zones.bar
            # A counter that would close keeps one pixel if the box allows it.
            while x1 - x0 - 2 * wall_x < 1 and wall_x > 1:
                wall_x -= 1
            while y1 - y0 - 2 * wall_y < 1 and wall_y > 1:
                wall_y -= 1
            ocx, ocy = (x0 + x1) / 2, (y0 + y1) / 2
            orx, ory = (x1 - x0) / 2, (y1 - y0) / 2
            irx, iry = orx - wall_x, ory - wall_y
            for c in range(x0, x1):
                for r in range(y0, y1):
                    px_, py_ = c + 0.5, r + 0.5
                    if not _inside_superellipse(px_, py_, ocx, ocy, orx, ory, self.exponent):
                        continue
                    if irx >= 0.5 and iry >= 0.5 and _inside_superellipse(px_, py_, ocx, ocy, irx, iry, self.exponent * 1.06):
                        continue
                    pixels.add((c, r))

        for cut in payload.get("cuts", []):
            if "polygon" in cut:
                polygon = [(X(px_), Y(py_)) for px_, py_ in
                           (expand._point(p, variables, "cut") for p in cut["polygon"])]
                xs = [p[0] for p in polygon]; ys = [p[1] for p in polygon]
                for c in range(int(math.floor(min(xs))), int(math.ceil(max(xs))) + 1):
                    for r in range(int(math.floor(min(ys))), int(math.ceil(max(ys))) + 1):
                        if (c, r) in pixels and _polygon_coverage(c, r, polygon) >= 0.35:
                            pixels.discard((c, r))
            elif "superellipse" in cut:
                shape = cut["superellipse"]
                cx, cy = expand._point(shape["center"], variables, "cut")
                rx = expand.evaluate_expression(shape["rx"], variables, "rx")
                ry = expand.evaluate_expression(shape["ry"], variables, "ry")
                for (c, r) in list(pixels):
                    if _inside_superellipse(c + 0.5, r + 0.5, X(cx), Y(cy), rx * self.px, ry * self.px, self.exponent * 1.06):
                        pixels.discard((c, r))

        glyph = PixelGlyph(name, advance, pixels)
        self.tidy(glyph)
        # A bitmap glyph keeps its ink inside its own cell: no hanging feet, and a pixel of air on the right.
        b = glyph.bounds()
        if b:
            if b[0] < 0:
                shift = -b[0]
                glyph.pixels = {(x + shift, y) for (x, y) in glyph.pixels}
                glyph.advance += shift
                b = glyph.bounds()
            if glyph.advance - b[2] < 1:
                glyph.advance = b[2] + 1
        return glyph

    def tidy(self, glyph: PixelGlyph):
        """Drop lone pixels that touch nothing; a pixel font has no dust."""
        px = glyph.pixels
        lonely = [(x, y) for (x, y) in px if not any((x + dx, y + dy) in px for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx, dy) != (0, 0))]
        for p in lonely:
            px.discard(p)


# --- overrides ---------------------------------------------------------------
def load_overrides(path: Path) -> Dict[str, PixelGlyph]:
    """Text art: a header `# name adv=N top=T`, then rows from the top; `#` is ink, `.` is paper."""
    glyphs: Dict[str, PixelGlyph] = {}
    if not path.exists():
        return glyphs
    header = None; rows: List[str] = []

    def flush():
        if header is None:
            return
        name, adv, top = header
        pixels = set()
        for r, row in enumerate(rows):
            for c, ch in enumerate(row):
                if ch == "#":
                    pixels.add((c, top - 1 - r))
        glyphs[name] = PixelGlyph(name, adv, pixels, source="hand")

    for line in path.read_text().splitlines():
        m = re.match(r"#\s*(\S+)\s+adv=(-?\d+)\s+top=(-?\d+)", line)
        if m:
            flush()
            header, rows = (m.group(1), int(m.group(2)), int(m.group(3))), []
        elif re.fullmatch(r"[.#]+", line.strip()):
            rows.append(line.strip())
        elif line.startswith("#"):
            continue  # a comment
        elif line.strip():
            raise SystemExit(f"{path}: unexpected line {line!r}")
    flush()
    return glyphs


def derive_alternates(glyphs: Dict[str, PixelGlyph], zones: Zones, font: TTFont) -> None:
    """Case forms the feature stage derives by moving outlines are derived the same way in pixels.

    The middle dot and the capital colon centre on the capitals; the inverted
    marks rise by the x-height-to-cap difference; the capital space is wider.
    """
    order = set(font.getGlyphOrder())
    for target, source in CENTRED_ALTERNATES.items():
        if target in order and source in glyphs and glyphs[source].bounds():
            b = glyphs[source].bounds()
            dy = math.floor(zones.cap / 2 - (b[1] + b[3]) / 2 + 0.5)
            glyphs[target] = glyphs[source].shifted(0, dy, target)
    for target, source in RAISED_ALTERNATES.items():
        if target in order and source in glyphs:
            glyphs[target] = glyphs[source].shifted(0, zones.cap - zones.xh, target)
    if "space.case" in order and "space" in glyphs:
        extra = font["hmtx"]["space.case"][0] - font["hmtx"]["space"][0]
        glyphs["space.case"] = PixelGlyph("space.case", glyphs["space"].advance + max(1, int(round(extra * zones.ppem / 1000))), source="derived")


def glyph_to_override(glyph: PixelGlyph) -> str:
    b = glyph.bounds()
    top = b[3] if b else 0
    left = min(0, b[0]) if b else 0
    rows = glyph.rows()
    note = f"  (columns start at x={left})" if left < 0 else ""
    return f"# {glyph.name} adv={glyph.advance} top={top}{note}\n" + "\n".join(rows) + "\n"


# --- outputs -----------------------------------------------------------------
def render_line(glyphs: Dict[str, PixelGlyph], cmap: dict, text: str, zones: Zones, scale: int = 1, gap: int = 0):
    """Set a line of text from the pixel glyphs (no kerning); returns a PIL image at `scale` pixels per pixel."""
    from PIL import Image
    names = []
    for ch in text:
        if ch == " ":
            names.append(("space", None)); continue
        n = cmap.get(ord(ch))
        names.append((n, glyphs.get(n)))
    space_px = int(round(glyphs["space"].advance)) if "space" in glyphs else max(2, zones.ppem // 4)
    width = 0
    for n, g in names:
        width += (g.advance if g else space_px) + gap
    top, bottom = zones.asc + 1, zones.desc - 1
    height = top - bottom
    img = Image.new("L", (max(1, width) * scale, height * scale), 255)
    x = 0
    for n, g in names:
        if g:
            for (px_, py_) in g.pixels:
                X0, Y0 = (x + px_) * scale, (top - 1 - py_) * scale
                for i in range(scale):
                    for j in range(scale):
                        if 0 <= X0 + i < img.width and 0 <= Y0 + j < img.height:
                            img.putpixel((X0 + i, Y0 + j), 0)
        x += (g.advance if g else space_px) + gap
    return img


def build_ttx(strikes: List[Tuple[Zones, Dict[str, PixelGlyph]]], font: TTFont) -> str:
    order = font.getGlyphOrder()
    ids = {n: i for i, n in enumerate(order)}
    eblc = ['  <EBLC>', '    <header version="2.0"/>']
    ebdt = ['  <EBDT>', '    <header version="2.0"/>']
    for index, (zones, glyphs) in enumerate(strikes):
        names = sorted((n for n in glyphs if n in ids), key=lambda n: ids[n])
        width_max = max((g.bounds()[2] - min(0, g.bounds()[0]) for g in glyphs.values() if g.bounds()), default=1)
        metrics = (f'<ascender value="{zones.asc}"/><descender value="{zones.desc}"/><widthMax value="{min(255, width_max)}"/>'
                   '<caretSlopeNumerator value="1"/><caretSlopeDenominator value="0"/><caretOffset value="0"/>'
                   f'<minOriginSB value="0"/><minAdvanceSB value="0"/><maxBeforeBL value="{zones.asc}"/><minAfterBL value="{zones.desc}"/>'
                   '<pad1 value="0"/><pad2 value="0"/>')
        eblc += [f'    <strike index="{index}">', '      <bitmapSizeTable>',
                 f'        <sbitLineMetrics direction="hori">{metrics}</sbitLineMetrics>',
                 f'        <sbitLineMetrics direction="vert">{metrics}</sbitLineMetrics>',
                 f'        <colorRef value="0"/><startGlyphIndex value="{ids[names[0]]}"/><endGlyphIndex value="{ids[names[-1]]}"/>',
                 f'        <ppemX value="{zones.ppem}"/><ppemY value="{zones.ppem}"/><bitDepth value="1"/><flags value="1"/>',
                 '      </bitmapSizeTable>',
                 f'      <eblc_index_sub_table_4 imageFormat="1" firstGlyphIndex="{ids[names[0]]}" lastGlyphIndex="{ids[names[-1]]}">']
        eblc += [f'        <glyphLoc id="{ids[n]}" name="{n}"/>' for n in names]
        eblc += ['      </eblc_index_sub_table_4>', '    </strike>']
        ebdt += [f'    <strikedata index="{index}">']
        for n in names:
            g = glyphs[n]
            b = g.bounds()
            if b:
                x0, y0, x1, y1 = b
                rows = ["".join("@" if (x, y) in g.pixels else "." for x in range(x0, x1)) for y in range(y1 - 1, y0 - 1, -1)]
                height, width, bearing_x, bearing_y = y1 - y0, x1 - x0, x0, y1
            else:
                rows, height, width, bearing_x, bearing_y = [], 0, 0, 0, 0
            ebdt += [f'      <ebdt_bitmap_format_1 name="{n}">',
                     f'        <SmallGlyphMetrics><height value="{height}"/><width value="{width}"/><BearingX value="{bearing_x}"/>'
                     f'<BearingY value="{bearing_y}"/><Advance value="{g.advance}"/></SmallGlyphMetrics>',
                     f'        <bitwiseimagedata bitDepth="1" width="{width}" height="{height}">']
            ebdt += [f'          <row value="{row}"/>' for row in rows]
            ebdt += ['        </bitwiseimagedata>', '      </ebdt_bitmap_format_1>']
        ebdt += ['    </strikedata>']
    eblc += ['  </EBLC>']
    ebdt += ['  </EBDT>']
    return '<?xml version="1.0" encoding="UTF-8"?>\n<ttFont sfntVersion="\\x00\\x01\\x00\\x00" ttLibVersion="4.60">\n' + \
        "\n".join(eblc + ebdt) + "\n</ttFont>\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", type=Path, default=DEFAULT_FONT)
    parser.add_argument("--ppem", default="12,18,24")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--dump-overrides", action="store_true", help="write the drawn glyphs as override text art to inspect and edit")
    args = parser.parse_args()
    config = expand.load_config()
    knobs = expand.resolve_knobs(config, None)
    paths = sorted(expand.DEFAULT_SKELETON_DIR.glob("*.json"), key=lambda p: p.name)
    raw = [expand.load_json(p) for p in paths]
    by_name = {p.get("glyph"): p for p in raw}
    skeletons = {n: expand.resolve_components(expand.resolve_extends(p, by_name), by_name) for n, p in by_name.items()}
    font = TTFont(args.font)
    cmap = font.getBestCmap()
    wanted = [cmap[ord(ch)] for ch in ASCII + list(EXTRA) if ord(ch) in cmap and cmap[ord(ch)] in skeletons]
    order = set(font.getGlyphOrder())
    wanted += [n for n in DRAWN_ALTERNATES if n in skeletons and n in order]
    zones_file = STRIKE_DIR / "zones.json"
    zone_overrides = json.loads(zones_file.read_text()) if zones_file.exists() else {}
    args.out.mkdir(parents=True, exist_ok=True)
    strikes = []
    for ppem in [int(p) for p in args.ppem.split(",")]:
        scale = expand.design_scale(config, knobs)
        zones = Zones.default(ppem, knobs, scale)
        for key, value in zone_overrides.get(str(ppem), {}).items():
            setattr(zones, key, value)
        pixelizer = Pixelizer(config, knobs, skeletons, font, zones)
        glyphs: Dict[str, PixelGlyph] = {}
        for name in wanted:
            glyphs[name] = pixelizer.draw(name)
        glyphs["space"] = PixelGlyph("space", int(round(font["hmtx"]["space"][0] * ppem / 1000)))
        hand = load_overrides(STRIKE_DIR / f"overrides-{ppem}.txt")
        for name, glyph in hand.items():
            glyphs[name] = glyph
        derive_alternates(glyphs, zones, font)
        strikes.append((zones, glyphs))
        if args.dump_overrides:
            (args.out / f"drawn-{ppem}.txt").write_text("".join(glyph_to_override(glyphs[n]) + "\n" for n in wanted))
        summary = {"ppem": ppem, "zones": vars(zones), "glyphs": len(glyphs), "hand_tuned": sorted(hand)}
        (args.out / f"strike-{ppem}.json").write_text(json.dumps({**summary, "bitmaps": {
            n: {"advance": g.advance, "top": (g.bounds() or (0, 0, 0, 0))[3], "left": (g.bounds() or (0, 0, 0, 0))[0], "rows": g.rows()}
            for n, g in glyphs.items()}}, indent=1, ensure_ascii=False) + "\n")
        print(f"{ppem} ppem: {len(glyphs)} glyphs, zones {vars(zones)}, hand-tuned {len(hand)}")
    # The TTX is a build intermediate; the strike JSON and the binary are the deliverables.
    with tempfile.TemporaryDirectory() as scratch:
        ttx = Path(scratch) / "strike.ttx"
        ttx.write_text(build_ttx(strikes, font))
        out_font = TTFont(args.font, recalcTimestamp=False)
        out_font.importXML(str(ttx))
    target = args.out / (args.font.stem + "-bitmap.ttf")
    out_font.save(target)
    print("wrote", target)
    return strikes


if __name__ == "__main__":
    main()
