"""Banded round-extremum displacement for Exposure Sans candidates.

@ref fonts/exposure-sans/SPEC.md#knob-3-overshoot--round-extremum-displacement —
move only points in narrow bands beyond flat lowercase/cap/baseline references.
"""

from __future__ import annotations

from typing import Any, MutableMapping

from .x_height import glyph_bounds, ot_iround


LOWERCASE_ROUNDS = ("o", "c", "e", "s", "b", "d", "p", "q", "g", "u", "a")
CAP_ROUNDS = ("O", "C", "G", "Q", "S", "U", "J")
FIGURE_ROUNDS = ("zero", "three", "six", "eight", "nine", "five", "two")
EXCLUSION_GLYPHS = ("x", "z", "E", "H")


def _smoothstep(value: float) -> float:
    value = min(1.0, max(0.0, value))
    return value * value * (3 - 2 * value)


def _simple_coordinates(font: Any, glyph_name: str) -> list[tuple[float, float]]:
    glyf = font["glyf"]
    glyph = glyf[glyph_name]
    if glyph.isComposite():
        return []
    coordinates, _, _ = glyph.getCoordinates(glyf)
    return coordinates


def _coordinate_snapshot(font: Any, names: tuple[str, ...]) -> dict[str, tuple[tuple[float, float], ...]]:
    return {
        name: tuple(_simple_coordinates(font, name))
        for name in names
        if name in font["glyf"]
    }


def _move_group(
    font: Any,
    glyph_names: tuple[str, ...],
    flat_top: float,
    old_top: float,
    top_delta: float,
    old_bottom: float,
    bottom_delta: float,
) -> tuple[int, set[str]]:
    moved_points = 0
    moved_glyphs: set[str] = set()
    for glyph_name in glyph_names:
        if glyph_name not in font["glyf"]:
            continue
        coordinates = _simple_coordinates(font, glyph_name)
        for point_index, (x, y) in enumerate(coordinates):
            moved_y = y
            if old_top > 0 and flat_top < y <= flat_top + old_top + 8:
                moved_y += top_delta * _smoothstep((y - flat_top) / old_top)
            if old_bottom > 0 and -old_bottom - 8 <= y < 0:
                moved_y -= bottom_delta * _smoothstep((-y) / old_bottom)
            if moved_y != y:
                coordinates[point_index] = (x, moved_y)
                moved_points += 1
                moved_glyphs.add(glyph_name)
    return moved_points, moved_glyphs


def _group_measurements(font: Any, flat_name: str, round_name: str) -> tuple[float, float, float]:
    flat_top = glyph_bounds(font, flat_name)[3]
    round_bounds = glyph_bounds(font, round_name)
    return flat_top, round_bounds[3] - flat_top, -round_bounds[1]


def apply(font: Any, value: object, context: MutableMapping[str, Any]) -> dict[str, object]:
    del context
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("overshoot must be a numeric /1000-em value")
    target = float(value)
    if not -2 <= target <= 24:
        raise ValueError(f"overshoot {target} is outside the supported safety range")

    target_units = ot_iround(target / 1000 * font["head"].unitsPerEm)
    groups = (
        ("lowercase", LOWERCASE_ROUNDS, *_group_measurements(font, "x", "o")),
        ("caps", CAP_ROUNDS, *_group_measurements(font, "H", "O")),
        ("figures", FIGURE_ROUNDS, *_group_measurements(font, "H", "zero")),
    )
    exclusions_before = _coordinate_snapshot(font, EXCLUSION_GLYPHS)
    group_reports: dict[str, object] = {}
    total_points = 0
    all_moved_glyphs: set[str] = set()

    for group_name, glyph_names, flat_top, old_top, old_bottom in groups:
        top_delta = target_units - old_top
        bottom_delta = target_units - old_bottom
        moved_points, moved_glyphs = _move_group(
            font,
            glyph_names,
            flat_top,
            old_top,
            top_delta,
            old_bottom,
            bottom_delta,
        )
        total_points += moved_points
        all_moved_glyphs.update(moved_glyphs)
        group_reports[group_name] = {
            "flat_top": flat_top,
            "old_top": old_top,
            "old_bottom": old_bottom,
            "top_delta": top_delta,
            "bottom_delta": bottom_delta,
            "moved_glyph_count": len(moved_glyphs),
            "moved_point_count": moved_points,
        }

    exclusions_after = _coordinate_snapshot(font, EXCLUSION_GLYPHS)
    if exclusions_before != exclusions_after:
        changed = sorted(
            name for name in exclusions_before if exclusions_before[name] != exclusions_after[name]
        )
        raise ValueError(f"overshoot moved flat-reference glyph(s): {', '.join(changed)}")

    return {
        "status": "applied",
        "value": target,
        "target_units": target_units,
        "moved_glyph_count": len(all_moved_glyphs),
        "moved_point_count": total_points,
        "groups": group_reports,
    }


__all__ = ["apply"]
