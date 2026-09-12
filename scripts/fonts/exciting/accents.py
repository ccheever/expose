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

MARKS = {0x0300: "grave", 0x0301: "acute", 0x0302: "circumflex",
         0x0303: "tilde", 0x0308: "dieresis", 0x030A: "ring", 0x0327: "cedilla"}


def recipes(config: Mapping[str, object]) -> dict:
    result = {}
    for name in config.get("inventory", {}).get("stage_accents", []):
        character = agl.toUnicode(name)
        parts = unicodedata.normalize("NFD", character)
        if len(character) != 1 or len(parts) != 2 or ord(parts[1]) not in MARKS or not parts[0].isascii():
            raise expand.ExpansionError(f"unsupported accent recipe {name!r}")
        if name in result:
            raise expand.ExpansionError(f"duplicate accent recipe {name!r}")
        result[name] = (ord(character), parts[0], MARKS[ord(parts[1])])
    return result


def bounds(contours: Sequence[expand.Contour]) -> tuple:
    points = [p for contour in contours for p in expand.flatten_contour(contour)]
    return (min(x for x, y in points), min(y for x, y in points),
            max(x for x, y in points), max(y for x, y in points))


def compose(name: str, recipe: tuple, base: expand.ExpandedGlyph,
            mark: expand.ExpandedGlyph, knobs: Mapping[str, float], config: Mapping[str, object]) -> expand.ExpandedGlyph:
    codepoint, base_name, mark_name = recipe
    base_contours = base.contours
    if base_name == "i":
        # Accents replace the dot, while retaining the exact stem and advance.
        base_contours = tuple(c for c in base.contours if bounds((c,))[3] <= knobs["x_height"] + 0.002)
        if len(base_contours) != 1 or len(base.contours) != 2:
            raise expand.ExpansionError("accented i requires a separate stem and dot")
    bx0, by0, bx1, by1 = bounds(base_contours)
    mx0, my0, mx1, my1 = bounds(mark.contours)
    scale_x = min(1.0, (base.advance_width - 0.04) / (mx1 - mx0))
    shift_x = (bx0 + bx1) / 2 - (mx0 + mx1) * scale_x / 2
    gap = expand.evaluate_expression(config.get("accent_top_gap", 0.05), expand.variable_table(knobs), "accent_top_gap")
    if gap <= 0:
        raise expand.ExpansionError("accent_top_gap must be positive")
    shift_y = by0 if mark_name == "cedilla" else by1 + gap - my0

    def transform(point):
        return (point[0] * scale_x + shift_x, point[1] + shift_y)

    shifted = tuple(expand.Contour(transform(c.start), tuple(
        expand.Segment(s.kind, tuple(transform(p) for p in s.points)) for s in c.segments
    )) for c in mark.contours)
    contours = base_contours + shifted
    if mark_name == "cedilla":
        # Its neck overlaps the bowl; resolve that junction before integer rounding.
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
        if mark_name not in marks:
            mark = expand.load_json(directory / f"{mark_name}.json")
            marks[mark_name] = expand.expand_glyph(mark, knobs, spacing)
        result.append(compose(name, recipe, bases[base_name], marks[mark_name], knobs, config))
    return result
