"""Anisotropic variable-weight mixing for lowercase horizontal strokes.

@ref fonts/exposure-sans/SPEC.md#knob-1-bar_weight--anisotropic-weight-mix —
take x from the base instance and y from a calibrated heavier donor.
@ref LLP 0096#part-5--stage-c-the-knob-layer — x-height and bar-weight
compensation are co-applied or not applied at all.
"""

from __future__ import annotations

import math
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, MutableMapping

from fontTools.pens.basePen import decomposeQuadraticSegment
from fontTools.pens.recordingPen import DecomposingRecordingPen

from .x_height import IDENTITY_EPSILON, glyph_bounds


def _quadratic_roots(a: float, b: float, c: float) -> list[float]:
    if abs(a) < 1e-12:
        if abs(b) < 1e-12:
            return []
        return [-c / b]
    discriminant = b * b - 4 * a * c
    if discriminant < -1e-9:
        return []
    discriminant = max(0.0, discriminant)
    root = math.sqrt(discriminant)
    return [(-b - root) / (2 * a), (-b + root) / (2 * a)]


def _line_intersection_y(start: tuple[float, float], end: tuple[float, float], x: float) -> list[float]:
    x0, y0 = start
    x1, y1 = end
    if abs(x1 - x0) < 1e-12:
        return []
    t = (x - x0) / (x1 - x0)
    # Half-open segments avoid counting a shared endpoint twice.
    if 0 <= t < 1:
        return [y0 + t * (y1 - y0)]
    return []


def _quadratic_intersection_y(
    start: tuple[float, float],
    control: tuple[float, float],
    end: tuple[float, float],
    x: float,
) -> list[float]:
    x0, y0 = start
    x1, y1 = control
    x2, y2 = end
    roots = _quadratic_roots(x0 - 2 * x1 + x2, 2 * (x1 - x0), x0 - x)
    intersections = []
    for t in roots:
        if -1e-10 <= t < 1 - 1e-10:
            t = max(0.0, t)
            one_minus_t = 1 - t
            intersections.append(
                one_minus_t * one_minus_t * y0
                + 2 * one_minus_t * t * y1
                + t * t * y2
            )
    return intersections


def _vertical_intersections(font: Any, glyph_name: str, scan_x: float) -> list[float]:
    glyph_set = font.getGlyphSet()
    pen = DecomposingRecordingPen(glyph_set)
    glyph_set[glyph_name].draw(pen)
    intersections: list[float] = []
    current: tuple[float, float] | None = None
    contour_start: tuple[float, float] | None = None

    for operator, operands in pen.value:
        if operator == "moveTo":
            current = operands[0]
            contour_start = current
        elif operator == "lineTo":
            if current is None:
                raise ValueError(f"malformed outline in {glyph_name}: lineTo before moveTo")
            end = operands[0]
            intersections.extend(_line_intersection_y(current, end, scan_x))
            current = end
        elif operator == "qCurveTo":
            if current is None:
                raise ValueError(f"malformed outline in {glyph_name}: qCurveTo before moveTo")
            for control, end in decomposeQuadraticSegment(operands):
                intersections.extend(
                    _quadratic_intersection_y(current, control, end, scan_x)
                )
                current = end
        elif operator in ("closePath", "endPath"):
            if operator == "closePath" and current is not None and contour_start is not None:
                intersections.extend(_line_intersection_y(current, contour_start, scan_x))
            current = None
            contour_start = None
        else:
            raise ValueError(f"unsupported {operator} segment in TrueType glyph {glyph_name}")

    intersections.sort()
    deduplicated: list[float] = []
    for y in intersections:
        if not deduplicated or abs(y - deduplicated[-1]) > 1e-6:
            deduplicated.append(y)
    return deduplicated


def measure_e_bar(font: Any) -> float:
    """Measure the middle filled interval through the center of lowercase e."""

    x_min, _, x_max, _ = glyph_bounds(font, "e")
    intersections = _vertical_intersections(font, "e", (x_min + x_max) / 2)
    if len(intersections) < 4 or len(intersections) % 2:
        raise ValueError(
            f"cannot measure e crossbar: expected an even scanline intersection set, got {intersections}"
        )
    intervals = [
        (intersections[index], intersections[index + 1])
        for index in range(0, len(intersections), 2)
    ]
    middle = intervals[len(intervals) // 2]
    return middle[1] - middle[0]


def _structure(font: Any, glyph_name: str) -> tuple[int, tuple[int, ...], tuple[int, ...]]:
    glyf = font["glyf"]
    glyph = glyf[glyph_name]
    coordinates, end_points, flags = glyph.getCoordinates(glyf)
    return len(coordinates), tuple(end_points), tuple(flags)


def _assert_structure_equal(base: Any, donor: Any, glyph_names: set[str]) -> None:
    base_glyf = base["glyf"]
    donor_glyf = donor["glyf"]
    for glyph_name in sorted(glyph_names):
        if _structure(base, glyph_name) != _structure(donor, glyph_name):
            raise ValueError(
                f"bar_weight point-structure mismatch in glyph {glyph_name}"
            )
        base_glyph = base_glyf[glyph_name]
        donor_glyph = donor_glyf[glyph_name]
        if base_glyph.isComposite() != donor_glyph.isComposite():
            raise ValueError(
                f"bar_weight point-structure mismatch in glyph {glyph_name}"
            )
        if base_glyph.isComposite():
            base_components = [component.glyphName for component in base_glyph.components]
            donor_components = [component.glyphName for component in donor_glyph.components]
            if base_components != donor_components:
                raise ValueError(
                    f"bar_weight point-structure mismatch in glyph {glyph_name}"
                )


def _mix_y_from_donor(base: Any, donor: Any, lower: dict[str, object]) -> None:
    affected = lower["affected"]
    _assert_structure_equal(base, donor, affected)
    base_glyf = base["glyf"]
    donor_glyf = donor["glyf"]

    for glyph_name in sorted(lower["simple_glyphs"]):
        base_coordinates, _, _ = base_glyf[glyph_name].getCoordinates(base_glyf)
        donor_coordinates, _, _ = donor_glyf[glyph_name].getCoordinates(donor_glyf)
        for point_index, ((x, _), (_, donor_y)) in enumerate(
            zip(base_coordinates, donor_coordinates)
        ):
            base_coordinates[point_index] = (x, donor_y)

    for glyph_name in sorted(lower["composite_glyphs"]):
        base_components = base_glyf[glyph_name].components
        donor_components = donor_glyf[glyph_name].components
        for base_component, donor_component in zip(base_components, donor_components):
            if not hasattr(base_component, "y") or not hasattr(donor_component, "y"):
                raise ValueError(
                    f"bar_weight requires XY component offsets in glyph {glyph_name}"
                )
            base_component.y = donor_component.y


def _rounded_tenth(value: float) -> float:
    return float(Decimal(str(value)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def apply(font: Any, value: object, context: MutableMapping[str, Any]) -> dict[str, object]:
    if value == 0 and not isinstance(value, bool):
        context["bar_weight_delta"] = 0.0
        return {
            "status": "disabled",
            "value": 0,
            "delta": 0.0,
            "e_bar_before": measure_e_bar(font),
            "e_bar_probe_plus_50": None,
            "e_bar_after_mix": measure_e_bar(font),
        }
    if value != "auto":
        raise ValueError('bar_weight must be "auto", 0, or null')

    target_x_height = context["knobs"].get("x_height")
    if isinstance(target_x_height, bool) or not isinstance(target_x_height, (int, float)):
        raise ValueError('bar_weight "auto" requires a numeric x_height knob')

    units_per_em = font["head"].unitsPerEm
    current_x_height = glyph_bounds(font, "x")[3]
    scale = float(target_x_height) * units_per_em / current_x_height
    thickness = measure_e_bar(font)
    if abs(scale - 1.0) < IDENTITY_EPSILON:
        context["bar_weight_delta"] = 0.0
        return {
            "status": "identity-noop",
            "value": "auto",
            "delta": 0.0,
            "e_bar_before": thickness,
            "e_bar_probe_plus_50": None,
            "e_bar_after_mix": thickness,
        }

    instantiate = context["instantiate"]
    weight = context["weight"]
    probe = instantiate(weight + 50)
    probe_thickness = measure_e_bar(probe)
    slope = probe_thickness - thickness
    if abs(slope) < 1e-9:
        raise ValueError(
            f"bar_weight cannot calibrate at wght={weight}: e thickness is unchanged at wght+50"
        )
    raw_delta = thickness * (1 / scale - 1) * 50 / slope
    delta = _rounded_tenth(raw_delta)
    donor = instantiate(weight + delta)
    _mix_y_from_donor(font, donor, context["lowercase"])
    context["bar_weight_delta"] = delta
    return {
        "status": "applied",
        "value": "auto",
        "delta": delta,
        "delta_unrounded": raw_delta,
        "e_bar_before": thickness,
        "e_bar_probe_plus_50": probe_thickness,
        "e_bar_after_mix": measure_e_bar(font),
    }


__all__ = ["apply", "measure_e_bar"]
