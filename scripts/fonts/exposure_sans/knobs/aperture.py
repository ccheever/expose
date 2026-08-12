"""Terminal cutback for the Exposure Sans aperture candidates.

@ref fonts/exposure-sans/SPEC.md#knob-4-aperture--terminal-cutback-specd-2026-08-12-for-round-03 —
find the declared c/e/s/a tips, estimate each arm, and blend its cap backward.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, MutableMapping


TARGET_CODEPOINTS = (0x0063, 0x0065, 0x0073, 0x0061)


@dataclass(frozen=True)
class TerminalDeclaration:
    name: str
    x_min: float
    x_max: float
    y_min: float
    y_max: float
    extremum_x: float
    extremum_y: float


TERMINALS = {
    0x0063: (
        TerminalDeclaration("upper_arm", 0.55, 1.0, 0.55, 1.0, 1.0, 0.35),
        TerminalDeclaration("lower_arm", 0.55, 1.0, 0.0, 0.45, 1.0, -0.35),
    ),
    0x0065: (
        TerminalDeclaration("lower_arm", 0.55, 1.0, 0.0, 0.40, 1.0, -0.35),
    ),
    0x0073: (
        TerminalDeclaration("upper_arm", 0.50, 1.0, 0.60, 1.0, 1.0, 0.35),
        TerminalDeclaration("lower_arm", 0.0, 0.50, 0.0, 0.40, -1.0, -0.35),
    ),
    0x0061: (
        TerminalDeclaration("bowl_entry_arm", 0.60, 1.0, 0.45, 0.85, 1.0, 0.20),
    ),
}


@dataclass
class TerminalGeometry:
    declaration: TerminalDeclaration
    contour_start: int
    contour_end: int
    tip_index: int
    tip: tuple[float, float]
    arm_axis: tuple[float, float]
    local_stroke_width: float
    radius: float
    arc_distances: dict[int, float]


def _smoothstep(value: float) -> float:
    value = min(1.0, max(0.0, value))
    return value * value * (3.0 - 2.0 * value)


def _distance(first: tuple[float, float], second: tuple[float, float]) -> float:
    return math.hypot(second[0] - first[0], second[1] - first[1])


def _contours(end_points: list[int]) -> list[tuple[int, int]]:
    starts = [0, *(end_point + 1 for end_point in end_points[:-1])]
    return list(zip(starts, end_points))


def _contour_index(start: int, end: int, index: int, offset: int) -> int:
    return start + (index - start + offset) % (end - start + 1)


def _branch_arc_length(
    coordinates: Any,
    start: int,
    end: int,
    tip_index: int,
    direction: int,
    point_count: int,
) -> float:
    current = tip_index
    distance = 0.0
    for offset in range(1, point_count + 1):
        following = _contour_index(start, end, tip_index, direction * offset)
        distance += _distance(coordinates[current], coordinates[following])
        current = following
    return distance


def _sample_branch(
    coordinates: Any,
    start: int,
    end: int,
    tip_index: int,
    direction: int,
    target_distance: float,
) -> tuple[float, float]:
    """Linearly sample one raw-point branch at an approximate arc distance."""

    current = tip_index
    remaining = target_distance
    for offset in range(1, end - start + 2):
        following = _contour_index(start, end, tip_index, direction * offset)
        first = coordinates[current]
        second = coordinates[following]
        segment = _distance(first, second)
        if segment > 0.0 and remaining <= segment:
            ratio = remaining / segment
            return (
                first[0] + ratio * (second[0] - first[0]),
                first[1] + ratio * (second[1] - first[1]),
            )
        remaining -= segment
        current = following
    raise ValueError("aperture branch walk wrapped its contour")


def _branch_separation(
    coordinates: Any,
    start: int,
    end: int,
    tip_index: int,
    arc_distance: float,
) -> float:
    before = _sample_branch(coordinates, start, end, tip_index, -1, arc_distance)
    after = _sample_branch(coordinates, start, end, tip_index, 1, arc_distance)
    return _distance(before, after)


def _walk_count(
    coordinates: Any,
    start: int,
    end: int,
    tip_index: int,
    target_distance: float,
) -> int:
    """Choose one K whose mean two-branch walk is closest to the target arc."""

    maximum = max(1, (end - start + 1) // 2 - 1)
    candidates: list[tuple[float, int]] = []
    for point_count in range(1, maximum + 1):
        backward = _branch_arc_length(
            coordinates, start, end, tip_index, -1, point_count
        )
        forward = _branch_arc_length(
            coordinates, start, end, tip_index, 1, point_count
        )
        candidates.append(
            (abs((backward + forward) / 2.0 - target_distance), point_count)
        )
    return min(candidates)[1]


def _arm_axis(
    coordinates: Any,
    start: int,
    end: int,
    tip_index: int,
    local_stroke_width: float,
) -> tuple[float, float]:
    point_count = _walk_count(
        coordinates,
        start,
        end,
        tip_index,
        1.5 * local_stroke_width,
    )
    walked = [
        coordinates[_contour_index(start, end, tip_index, direction * offset)]
        for direction in (-1, 1)
        for offset in range(1, point_count + 1)
    ]
    centroid_x = sum(point[0] for point in walked) / len(walked)
    centroid_y = sum(point[1] for point in walked) / len(walked)
    tip_x, tip_y = coordinates[tip_index]
    axis_x = tip_x - centroid_x
    axis_y = tip_y - centroid_y
    magnitude = math.hypot(axis_x, axis_y)
    if magnitude <= 1e-9:
        raise ValueError("aperture arm direction collapsed to zero")
    return axis_x / magnitude, axis_y / magnitude


def _arc_distances(
    coordinates: Any,
    start: int,
    end: int,
    tip_index: int,
) -> dict[int, float]:
    """Approximate contour arc length with the raw quadratic point polyline."""

    distances = {tip_index: 0.0}
    point_total = end - start + 1
    for direction in (-1, 1):
        current = tip_index
        walked = 0.0
        for offset in range(1, point_total):
            following = _contour_index(start, end, tip_index, direction * offset)
            walked += _distance(coordinates[current], coordinates[following])
            previous = distances.get(following)
            if previous is None or walked < previous:
                distances[following] = walked
            current = following
    return distances


def _inside_region(
    x: float,
    y: float,
    bounds: tuple[float, float, float, float],
    declaration: TerminalDeclaration,
) -> bool:
    x_min, y_min, x_max, y_max = bounds
    width = x_max - x_min
    height = y_max - y_min
    relative_x = (x - x_min) / width
    relative_y = (y - y_min) / height

    lower_x = relative_x > declaration.x_min if declaration.x_min > 0.0 else True
    upper_x = relative_x < declaration.x_max if declaration.x_max < 1.0 else True
    lower_y = relative_y > declaration.y_min if declaration.y_min > 0.0 else True
    upper_y = relative_y < declaration.y_max if declaration.y_max < 1.0 else True
    return lower_x and upper_x and lower_y and upper_y


def _find_terminal(
    coordinates: Any,
    end_points: list[int],
    declaration: TerminalDeclaration,
) -> TerminalGeometry:
    if not coordinates:
        raise ValueError("aperture cannot search an empty outline")
    xs = [point[0] for point in coordinates]
    ys = [point[1] for point in coordinates]
    bounds = min(xs), min(ys), max(xs), max(ys)
    if bounds[0] == bounds[2] or bounds[1] == bounds[3]:
        raise ValueError("aperture cannot search a zero-span outline")

    candidates: list[tuple[float, int, int, int]] = []
    for contour_number, (start, end) in enumerate(_contours(end_points)):
        for point_index in range(start, end + 1):
            x, y = coordinates[point_index]
            if _inside_region(x, y, bounds, declaration):
                score = declaration.extremum_x * x + declaration.extremum_y * y
                candidates.append((score, -point_index, contour_number, point_index))
    if not candidates:
        raise ValueError(
            f"aperture terminal {declaration.name!r} search region is empty"
        )

    _, _, contour_number, tip_index = max(candidates)
    start, end = _contours(end_points)[contour_number]
    region_points = [
        coordinates[point_index]
        for point_index in range(len(coordinates))
        if _inside_region(*coordinates[point_index], bounds, declaration)
    ]
    region_xs = [point[0] for point in region_points]
    region_ys = [point[1] for point in region_points]
    region_span = math.hypot(
        max(region_xs) - min(region_xs),
        max(region_ys) - min(region_ys),
    )
    if region_span <= 1e-9:
        raise ValueError(
            f"aperture terminal {declaration.name!r} has zero search-region span"
        )

    # Bootstrap from the two branch samples one quarter across the actual
    # search-region point cloud, then make the spec's single refinement pass.
    initial_width = _branch_separation(
        coordinates, start, end, tip_index, region_span / 4.0
    )
    local_stroke_width = _branch_separation(
        coordinates, start, end, tip_index, initial_width
    )
    if local_stroke_width <= 1e-9:
        raise ValueError(
            f"aperture terminal {declaration.name!r} has zero stroke width"
        )

    return TerminalGeometry(
        declaration=declaration,
        contour_start=start,
        contour_end=end,
        tip_index=tip_index,
        tip=tuple(coordinates[tip_index]),
        arm_axis=_arm_axis(
            coordinates,
            start,
            end,
            tip_index,
            local_stroke_width,
        ),
        local_stroke_width=local_stroke_width,
        radius=2.2 * local_stroke_width,
        arc_distances=_arc_distances(coordinates, start, end, tip_index),
    )


def _assert_distinct_tips(glyph_name: str, terminals: list[TerminalGeometry]) -> None:
    for first_index, first in enumerate(terminals):
        for second in terminals[first_index + 1 :]:
            tip_distance = _distance(first.tip, second.tip)
            collision_distance = 1.5 * max(
                first.local_stroke_width, second.local_stroke_width
            )
            if tip_distance <= collision_distance:
                raise ValueError(
                    f"aperture tip collision in {glyph_name}: "
                    f"{first.declaration.name} and {second.declaration.name} are "
                    f"{tip_distance:.3f} units apart (minimum {collision_distance:.3f})"
                )


def _opposing_point(
    coordinates: Any,
    terminal: TerminalGeometry,
) -> tuple[int, tuple[float, float]]:
    candidates: list[tuple[float, int]] = []
    for point_index, point in enumerate(coordinates):
        on_tip_contour = terminal.contour_start <= point_index <= terminal.contour_end
        if on_tip_contour and terminal.arc_distances[point_index] <= terminal.radius:
            continue
        candidates.append(
            (_distance(coordinates[terminal.tip_index], point), point_index)
        )
    if not candidates:
        raise ValueError(
            f"aperture terminal {terminal.declaration.name!r} has no opposing stroke point"
        )
    _, point_index = min(candidates)
    return point_index, tuple(coordinates[point_index])


def _json_point(point: tuple[float, float]) -> list[float]:
    return [float(point[0]), float(point[1])]


def apply(font: Any, value: object, context: MutableMapping[str, Any]) -> dict[str, object]:
    del context
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("aperture must be a numeric /1000-em value")
    target = float(value)
    if not 0.0 <= target <= 60.0:
        raise ValueError(f"aperture {target} is outside the supported safety range")

    units_per_em = font["head"].unitsPerEm
    target_units = target / 1000.0 * units_per_em
    cmap = font.getBestCmap()
    glyf = font["glyf"]
    glyph_reports: dict[str, object] = {}
    planned: list[tuple[str, Any, list[TerminalGeometry], int | None, float]] = []

    for codepoint in TARGET_CODEPOINTS:
        glyph_name = cmap.get(codepoint)
        if glyph_name is None:
            raise ValueError(f"aperture target U+{codepoint:04X} is absent from the cmap")
        glyph = glyf[glyph_name]
        if glyph.isComposite():
            raise ValueError(
                f"aperture target U+{codepoint:04X} maps to composite glyph {glyph_name!r}"
            )
        coordinates, end_points, _ = glyph.getCoordinates(glyf)
        terminals = [
            _find_terminal(coordinates, list(end_points), declaration)
            for declaration in TERMINALS[codepoint]
        ]
        _assert_distinct_tips(glyph_name, terminals)
        if len(terminals) == 2:
            opposing_index = None
            base_gap = _distance(terminals[0].tip, terminals[1].tip)
        else:
            opposing_index, opposing_point = _opposing_point(
                coordinates, terminals[0]
            )
            base_gap = _distance(terminals[0].tip, opposing_point)
        planned.append((glyph_name, coordinates, terminals, opposing_index, base_gap))

    moved_points = 0
    moved_glyphs: set[str] = set()
    for glyph_name, coordinates, terminals, opposing_index, base_gap in planned:
        displacements: dict[int, tuple[float, float]] = {}
        for terminal in terminals:
            axis_x, axis_y = terminal.arm_axis
            for point_index, arc_distance in terminal.arc_distances.items():
                if arc_distance >= terminal.radius:
                    continue
                weight = _smoothstep(1.0 - arc_distance / terminal.radius)
                old_x, old_y = displacements.get(point_index, (0.0, 0.0))
                displacements[point_index] = (
                    old_x - target_units * axis_x * weight,
                    old_y - target_units * axis_y * weight,
                )
        if target_units != 0.0:
            for point_index, (delta_x, delta_y) in displacements.items():
                if delta_x == 0.0 and delta_y == 0.0:
                    continue
                x, y = coordinates[point_index]
                coordinates[point_index] = (x + delta_x, y + delta_y)
                moved_points += 1
                moved_glyphs.add(glyph_name)

        terminal_reports: dict[str, object] = {}
        total_cutback = 0.0
        for terminal in terminals:
            transformed_tip = tuple(coordinates[terminal.tip_index])
            cutback_distance = _distance(terminal.tip, transformed_tip)
            total_cutback += cutback_distance
            terminal_reports[terminal.declaration.name] = {
                "tip": _json_point(transformed_tip),
                "tip_before": _json_point(terminal.tip),
                "tip_index": terminal.tip_index,
                "arm_axis": _json_point(terminal.arm_axis),
                "local_stroke_width": terminal.local_stroke_width,
                "R": terminal.radius,
                "cutback_distance": cutback_distance,
            }

        if len(terminals) == 2:
            geometric_gap = _distance(
                coordinates[terminals[0].tip_index],
                coordinates[terminals[1].tip_index],
            )
            opposing_report: dict[str, object] | None = None
        else:
            terminal = terminals[0]
            assert opposing_index is not None
            opposing = tuple(coordinates[opposing_index])
            geometric_gap = _distance(coordinates[terminal.tip_index], opposing)
            opposing_report = {
                "point": _json_point(opposing),
                "point_index": opposing_index,
            }
        # The terminal arms are not generally collinear (most visibly in s),
        # so their Euclidean chord can shrink while both arms retract and the
        # aperture opens. Measure the opening along the walked arm paths; keep
        # the chord/opposing-stroke distance beside it for geometric auditing.
        aperture_gap = base_gap + total_cutback
        glyph_report: dict[str, object] = {
            "aperture_gap": aperture_gap,
            "base_gap": base_gap,
            "geometric_gap": geometric_gap,
            "terminals": terminal_reports,
        }
        if opposing_report is not None:
            glyph_report["opposing_stroke"] = opposing_report
        glyph_reports[glyph_name] = glyph_report

    return {
        "status": "identity-noop" if target_units == 0.0 else "applied",
        "value": target,
        "target_units": target_units,
        "moved_glyph_count": len(moved_glyphs),
        "moved_point_count": moved_points,
        "glyphs": glyph_reports,
    }


__all__ = ["TARGET_CODEPOINTS", "TERMINALS", "apply"]
