#!/usr/bin/env python3
"""Compose the declared Latin accents from original bases and shared marks."""
# @ref LLP 0164#latin-accents-and-punctuation — preserve base shapes and advances when extending coverage

from __future__ import annotations

import unicodedata
from dataclasses import replace
from pathlib import Path
from typing import Mapping, Sequence

from fontTools import agl
import pathops

import expand

MARKS = {0x0300: "grave", 0x0301: "acute", 0x0302: "circumflex", 0x0303: "tilde",
         0x0304: "macron", 0x0306: "breve", 0x0307: "dotaccent", 0x0308: "dieresis",
         0x030A: "ring", 0x030B: "hungarumlaut", 0x030C: "caron", 0x0326: "commaaccent",
         0x0327: "cedilla", 0x0328: "ogonek"}
# Inventory stages whose names are composed here. stage_accents may hold only
# compositions; stage_latin_ext mixes them with authored letters (Đ ł ŋ ...),
# which have skeletons of their own and are skipped.
STRICT_STAGE = "stage_accents"
MIXED_STAGES = ("stage_latin_ext",)
# @ref fonts/exciting/SPEC.md#12-accent-composition — attachment classes for the marks
# The cedilla and ogonek grow out of the letter and are unioned with it.
ATTACHED_BELOW = frozenset({"cedilla", "ogonek"})
DETACHED_BELOW = frozenset({"commaaccent"})
SIDE = frozenset({"caron.side"})
# Czech and Slovak write ď ľ ť Ľ with the caron standing beside the stem top.
SIDE_CARON_BASES = frozenset({"d", "l", "t", "L"})
# Latvian letters decompose with U+0327 but are written with a comma accent;
# ģ, whose descender leaves no room below, turns that comma above the bowl.
LATVIAN_COMMA_BASES = frozenset({"G", "K", "k", "L", "l", "N", "n", "R", "r"})
# A top mark replaces the dot of i and j (and is centred where the dot was);
# the ogonek keeps it. J's foot pulls its ink centre off the stem, so its
# marks centre on the stem top instead.
DOTTED_BASES = frozenset({"i", "j"})
STEM_CENTRED_BASES = frozenset({"J"})
# The tallest cap stack (Å's ring) sets the line height; stacks on ascenders
# (ĥ ĺ) are drawn inside it rather than raising the line for every text.
TALLEST_MARK = 0.19
OGONEK_ROOT_X = 0.2
SIDE_CARON_GAP = 0.035
# The caron stands above x-height neighbours, so it may reach the advance edge.
SIDE_CARON_CLEARANCE = 0.0


def v17_profile(base_name: str) -> str:
    """The optical mark size; narrow ascenders need both adjustments."""
    if base_name in {"l", "t"}:
        return "narrow.tall"
    if base_name in {"i", "j", "dotlessi"}:
        return "narrow"
    if base_name in {"b", "d", "f", "h", "k"}:
        return "tall"
    if len(base_name) == 1 and base_name.isupper():
        return "cap"
    return "text"


def load_mark(directory: Path, base_name: str, mark_name: str, knobs: Mapping[str, float],
              spacing: dict, config: Mapping[str, object]) -> expand.ExpandedGlyph:
    """Load original marks, with the v17 optical drawings explicitly opt-in.

    Historical configs continue to select the original JSONs. Optical profiles
    are shared by precomposed letters and the encoded combining-mark glyphs.
    """
    filename = mark_name
    profile = v17_profile(base_name)
    if config.get("features_v17"):
        canonical = mark_name.removesuffix(".narrow")
        candidates = [f"{canonical}.v17"]
        if "narrow" in profile:
            candidates.insert(0, f"{canonical}.narrow.v17")
        filename = next((item for item in candidates if (directory / f"{item}.json").exists()), filename)
    mark = expand.expand_glyph(expand.load_json(directory / f"{filename}.json"), knobs, spacing)
    if not config.get("features_v17") or mark_name in ATTACHED_BELOW | DETACHED_BELOW | SIDE:
        return mark
    # @ref fonts/exciting/SPEC.md#12-accent-composition — caps and ascenders use optical mark heights
    scale_y = 0.90 if profile == "cap" else 0.74 if "tall" in profile else 1.0
    if scale_y != 1.0:
        mark = replace(mark, contours=tuple(expand.Contour((c.start[0], c.start[1] * scale_y), tuple(
            expand.Segment(s.kind, tuple((x, y * scale_y) for x, y in s.points)) for s in c.segments
        )) for c in mark.contours))
    return mark


def mark_for(base: str, mark: str) -> str:
    """The mark actually drawn for a canonical base + combining mark pair."""
    if mark == "caron" and base in SIDE_CARON_BASES:
        return "caron.side"
    if mark == "cedilla" and base in LATVIAN_COMMA_BASES:
        return "commaaccent"
    if mark == "cedilla" and base == "g":
        return "commaaccent.turned"
    if mark == "tilde" and base == "i":
        # Squeezing the full wave onto i's advance folds its curve.
        return "tilde.narrow"
    return mark


def _recipe(name: str):
    character = agl.toUnicode(name)
    if len(character) != 1:
        return None
    parts = unicodedata.normalize("NFD", character)
    if len(parts) != 2 or ord(parts[1]) not in MARKS or not parts[0].isascii():
        return None
    return (ord(character), parts[0], mark_for(parts[0], MARKS[ord(parts[1])]))


def recipes(config: Mapping[str, object]) -> dict:
    result = {}
    inventory = config.get("inventory", {})
    for name in inventory.get(STRICT_STAGE, []):
        recipe = _recipe(name)
        if recipe is None:
            raise expand.ExpansionError(f"unsupported accent recipe {name!r}")
        if name in result:
            raise expand.ExpansionError(f"duplicate accent recipe {name!r}")
        result[name] = recipe
    for stage in MIXED_STAGES:
        for name in inventory.get(stage, []):
            recipe = _recipe(name)
            if recipe is None:
                continue
            if name in result:
                raise expand.ExpansionError(f"duplicate accent recipe {name!r}")
            result[name] = recipe
    return result


def bounds(contours: Sequence[expand.Contour]) -> tuple:
    points = [p for contour in contours for p in expand.flatten_contour(contour)]
    return (min(x for x, y in points), min(y for x, y in points),
            max(x for x, y in points), max(y for x, y in points))


def _band_extent(contours: Sequence[expand.Contour], y0: float, y1: float) -> tuple:
    """Horizontal ink extent of the outline between two heights."""
    xs = []
    for contour in contours:
        points = expand.flatten_contour(contour)
        for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
            if (ay - y0) * (by - y0) <= 0 and ay != by:
                xs.append(ax + (bx - ax) * (y0 - ay) / (by - ay))
            if (ay - y1) * (by - y1) <= 0 and ay != by:
                xs.append(ax + (bx - ax) * (y1 - ay) / (by - ay))
            if y0 <= ay <= y1:
                xs.append(ax)
    if not xs:
        raise expand.ExpansionError("accent attachment band holds no ink")
    return min(xs), max(xs)


def _ogonek_root(base_name: str, contours: Sequence[expand.Contour], knobs: Mapping[str, float]) -> float:
    """Where the ogonek leaves the base: under the last stem, foot or bowl."""
    bx0, by0, bx1, _ = bounds(contours)
    stem = knobs["stroke_width"]
    if base_name == "I":
        # The capital's bars are serifs; the tail belongs under the stem.
        return (bx0 + bx1) / 2 + stem * 0.15
    _, right = _band_extent(contours, by0, by0 + 0.03)
    if base_name in {"e", "U", "E"}:
        return right - stem * 0.45
    return right - stem * 0.5


def compose(name: str, recipe: tuple, base: expand.ExpandedGlyph,
            mark: expand.ExpandedGlyph, knobs: Mapping[str, float], config: Mapping[str, object]) -> expand.ExpandedGlyph:
    codepoint, base_name, mark_name = recipe
    base_contours = base.contours
    below = mark_name in ATTACHED_BELOW | DETACHED_BELOW
    on_top = not below and mark_name not in SIDE
    if base_name in DOTTED_BASES and on_top:
        # Top marks replace the dot, while retaining the exact stem and advance.
        base_contours = tuple(c for c in base.contours if bounds((c,))[3] <= knobs["x_height"] + 0.002)
        if len(base_contours) != 1 or len(base.contours) != 2:
            raise expand.ExpansionError(f"accented {base_name} requires a separate stem and dot")
    bx0, by0, bx1, by1 = bounds(base_contours)
    mx0, my0, mx1, my1 = bounds(mark.contours)
    variables = expand.variable_table(knobs)
    gap = expand.evaluate_expression(config.get("accent_top_gap", 0.05), variables, "accent_top_gap")
    if gap <= 0:
        raise expand.ExpansionError("accent_top_gap must be positive")
    scale_x = scale_y = 1.0
    advance_width = base.advance_width
    right_sidebearing = base.right_sidebearing
    if mark_name == "cedilla":
        scale_x = min(1.0, (base.advance_width - 0.04) / (mx1 - mx0))
        shift_x = (bx0 + bx1) / 2 - (mx0 + mx1) * scale_x / 2
        shift_y = by0
    elif mark_name == "ogonek":
        shift_x = _ogonek_root(base_name, base_contours, knobs) - OGONEK_ROOT_X
        shift_y = by0
    elif mark_name in DETACHED_BELOW:
        # The comma hangs under the letter's middle; r's sits under its stem.
        center = bx0 + knobs["stroke_width"] / 2 if base_name == "r" else (bx0 + bx1) / 2
        shift_x = center - (mx0 + mx1) / 2
        shift_y = by0 - gap * 0.7 - my1
    elif mark_name in SIDE:
        # @ref fonts/exciting/SPEC.md#12-accent-composition — the side caron stands right of the stem top
        _, stem_right = _band_extent(base_contours, by1 - 0.06, by1)
        height = my1 - my0
        floor = knobs["x_height"] + gap * 0.8 if base_name.islower() else by0
        side_top = max(by1, knobs["ascender"]) if config.get("features_v17") and base_name == "t" else by1
        scale_y = min(1.0, (side_top - floor) / height)
        shift_x = stem_right + SIDE_CARON_GAP - mx0
        shift_y = side_top - my1 * scale_y
        edge = base.advance_width - base.left_sidebearing
        needed = shift_x + mx1 + SIDE_CARON_CLEARANCE - edge
        if needed > 0:
            advance_width += needed
            right_sidebearing += needed
    else:
        # Narrow optical forms can reach the advance edge; squeezing an already
        # narrow circumflex again would close the notch at the floor size.
        reserve = 0.0 if config.get("features_v17") and "narrow" in v17_profile(base_name) else 0.04
        scale_x = min(1.0, (base.advance_width - reserve) / (mx1 - mx0))
        center = (bx0 + bx1) / 2
        if base_name in DOTTED_BASES:
            # The mark takes the dot's place, not the middle of j's foot.
            dots = [c for c in base.contours if c not in base_contours]
            dx0, _, dx1, _ = bounds(dots)
            center = (dx0 + dx1) / 2
        elif base_name in STEM_CENTRED_BASES:
            center = sum(_band_extent(base_contours, by1 - 0.05, by1)) / 2
        elif config.get("features_v17") and base_name in {"h", "k", "l", "t", "b", "d", "f"}:
            center = sum(_band_extent(base_contours, by1 - 0.05, by1)) / 2
        shift_x = center - (mx0 + mx1) * scale_x / 2
        # Line metrics enclose control points, so measure the mark by them.
        control_top = max(p[1] for c in mark.contours for p in (c.start,) + tuple(
            q for s in c.segments for q in s.points))
        height = control_top - my0
        limit = knobs["cap_height"] + gap + TALLEST_MARK
        if by1 + gap + height > limit + 0.001:
            tight_gap = gap * 0.7
            scale_y = (limit - by1 - tight_gap) / height
            if scale_y < 0.6:
                raise expand.ExpansionError(f"accent composite {name}: no room for its mark")
            shift_y = by1 + tight_gap - my0 * scale_y
        else:
            shift_y = by1 + gap - my0

    def transform(point):
        return (point[0] * scale_x + shift_x, point[1] * scale_y + shift_y)

    shifted = tuple(expand.Contour(transform(c.start), tuple(
        expand.Segment(s.kind, tuple(transform(p) for p in s.points)) for s in c.segments
    )) for c in mark.contours)
    contours = base_contours + shifted
    if mark_name in ATTACHED_BELOW:
        # Its neck overlaps the letter; resolve that junction before integer rounding.
        path = pathops.Path()
        for contour in contours:
            expand._draw_contour(path, contour)
        path.simplify(fix_winding=True, keep_starting_points=False, clockwise=True)
        contours = tuple(expand._path_to_contours(path))
    counter_areas = []
    for contour in contours:
        points = expand.flatten_contour(contour)
        if expand.contour_self_intersects(points):
            raise expand.ExpansionError(f"accent composite {name}: self-intersection")
        area = expand.polygon_area(points)
        if abs(area) <= 1e-8:
            raise expand.ExpansionError(f"accent composite {name}: degenerate contour")
        if area > 0:
            counter_areas.append(area)
    return replace(base, name=name, codepoint=codepoint,
                   advance_width=advance_width, right_sidebearing=right_sidebearing,
                   contours=tuple(sorted(contours, key=expand._contour_sort_key)),
                   counter_areas=tuple(sorted(counter_areas)))


def expand_selected(recipes_by_name: dict, wanted: set, bases: dict, directory: Path,
                    knobs: dict, spacing: dict, config: dict) -> list:
    marks = {}
    result = []
    for name, recipe in recipes_by_name.items():
        if name not in wanted:
            continue
        _, base_name, mark_name = recipe
        if base_name not in bases:
            raise expand.ExpansionError(f"accent composite {name}: missing base {base_name}")
        key = (base_name, mark_name) if config.get("features_v17") else mark_name
        if key not in marks:
            marks[key] = load_mark(directory, base_name, mark_name, knobs, spacing, config)
        result.append(compose(name, recipe, bases[base_name], marks[key], knobs, config))
    return result
