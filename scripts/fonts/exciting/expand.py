#!/usr/bin/env python3
# @ref fonts/exciting/SPEC.md#2-expressions — skeleton expressions are a deliberately tiny, non-eval language
# @ref LLP 0164#part-2--stage-1-parametric-construction — expand original skeletons into a deterministic UFO master

from __future__ import annotations

import argparse
import ast
import json
import math
import operator
import shutil
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple, Union

import pathops
from ufoLib2 import Font


REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CONFIG = REPO_ROOT / "fonts" / "exciting" / "config" / "build-config.json"
DEFAULT_SKELETON_DIR = REPO_ROOT / "fonts" / "exciting" / "skeletons"
UFO_NAME = "Exciting-Regular.ufo"
UPM = 1000
FIXED_CREATED = "2026/01/01 00:00:00"
WELD_ENDPOINT_TOLERANCE = 1e-6
WELD_TANGENT_LIMIT_DEGREES = 25.0
STRAIGHT_WELD_COLLINEAR_TOLERANCE = 1e-8
COPYRIGHT = (
    "Copyright 2026 Expose. Exciting is an original design inspired by, and not "
    "derived from, Susan Kare's Chicago."
)
REQUIRED_KNOBS = {
    "stroke_width",
    "bar_ratio",
    "squareness",
    "counter_size",
    "x_height",
    "cap_height",
    "ascender",
    "descender",
    "overshoot",
    "joint_relief",
    "terminal_angle",
    "sidebearing",
    "width",
}

Point = Tuple[float, float]


class ExpansionError(ValueError):
    """A skeleton or active knob set cannot produce a valid outline."""


@dataclass(frozen=True)
class Segment:
    kind: str
    points: Tuple[Point, ...]


@dataclass(frozen=True)
class Contour:
    start: Point
    segments: Tuple[Segment, ...]


@dataclass(frozen=True)
class ExpandedGlyph:
    name: str
    codepoint: Optional[int]
    body_width: float
    left_sidebearing: float
    right_sidebearing: float
    advance_width: float
    contours: Tuple[Contour, ...]
    counter_areas: Tuple[float, ...]


@dataclass(frozen=True)
class PreparedStroke:
    original_indices: Tuple[int, ...]
    stroke: Mapping[str, object]
    centerline: Tuple[Point, ...]
    curve: Optional[str]
    width_scale: float


_BINARY_OPERATORS: Dict[type, Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}
_UNARY_OPERATORS: Dict[type, Callable[[float], float]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def _finite_number(value: object, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ExpansionError(f"{label}: expected a number, got {value!r}")
    result = float(value)
    if not math.isfinite(result):
        raise ExpansionError(f"{label}: value must be finite")
    return result


def evaluate_expression(value: object, variables: Mapping[str, float], label: str = "expression") -> float:
    """Evaluate the arithmetic subset declared by SPEC section 2."""

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return _finite_number(value, label)
    if not isinstance(value, str):
        raise ExpansionError(f"{label}: expected a number or expression string")
    try:
        tree = ast.parse(value, mode="eval")
    except SyntaxError as error:
        raise ExpansionError(f"{label}: invalid expression {value!r}: {error.msg}") from error

    def walk(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return walk(node.body)
        if isinstance(node, ast.Constant):
            return _finite_number(node.value, label)
        if isinstance(node, ast.Num):  # pragma: no cover - retained for older AST producers
            return _finite_number(node.n, label)
        if isinstance(node, ast.Name):
            if node.id not in variables:
                raise ExpansionError(f"{label}: unknown variable {node.id!r} in {value!r}")
            return _finite_number(variables[node.id], label)
        if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPERATORS:
            left = walk(node.left)
            right = walk(node.right)
            try:
                result = _BINARY_OPERATORS[type(node.op)](left, right)
            except ZeroDivisionError as error:
                raise ExpansionError(f"{label}: division by zero in {value!r}") from error
            return _finite_number(result, label)
        if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
            return _finite_number(_UNARY_OPERATORS[type(node.op)](walk(node.operand)), label)
        raise ExpansionError(
            f"{label}: disallowed syntax {type(node).__name__} in {value!r}; "
            "only numbers, names, parentheses, +, -, *, and / are allowed"
        )

    return walk(tree)


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict):
        raise ExpansionError(f"{path}: expected a JSON object")
    return payload


def load_config(path: Union[Path, str] = DEFAULT_CONFIG) -> dict:
    return load_json(Path(path))


def parse_glyph_names(value: Optional[str]) -> Optional[Tuple[str, ...]]:
    if value is None:
        return None
    names = tuple(part.strip() for part in value.split(","))
    if not names or any(not name for name in names):
        raise ExpansionError("--glyphs must be a comma-separated list of non-empty glyph names")
    return names


def resolve_knobs(config: Mapping[str, object], candidate: Optional[Union[Path, str, Mapping[str, object]]] = None) -> dict:
    knob_specs = config.get("knobs")
    if not isinstance(knob_specs, dict):
        raise ExpansionError("config: missing knob declarations")
    if candidate is None:
        overrides: Mapping[str, object] = {}
    elif isinstance(candidate, Mapping):
        overrides = candidate
    else:
        overrides = load_json(Path(candidate))

    unknown = sorted(set(overrides) - set(knob_specs))
    if unknown:
        raise ExpansionError(f"candidate: unknown knob override(s): {', '.join(unknown)}")

    resolved: Dict[str, float] = {}
    for name in sorted(knob_specs):
        spec = knob_specs[name]
        if not isinstance(spec, dict) or "default" not in spec or "range" not in spec:
            raise ExpansionError(f"config knob {name!r}: expected default and range")
        value = _finite_number(overrides.get(name, spec["default"]), f"knob {name}")
        limits = spec["range"]
        if not isinstance(limits, list) or len(limits) != 2:
            raise ExpansionError(f"config knob {name!r}: range must contain two values")
        low = _finite_number(limits[0], f"knob {name} minimum")
        high = _finite_number(limits[1], f"knob {name} maximum")
        if value < low or value > high:
            raise ExpansionError(
                f"candidate knob {name!r}={value:g} is outside declared range [{low:g}, {high:g}]"
            )
        resolved[name] = value
    return resolved


def variable_table(knobs: Mapping[str, float], body_width: Optional[float] = None) -> Dict[str, float]:
    table = {
        "SW": knobs["stroke_width"],
        "BAR": knobs["stroke_width"] * knobs["bar_ratio"],
        "DIAG": knobs["stroke_width"] * 0.95,
        "XH": knobs["x_height"],
        "CAP": knobs["cap_height"],
        "ASC": knobs["ascender"],
        "DESC": knobs["descender"],
        "OS": knobs["overshoot"],
        "JR": knobs["joint_relief"],
        "CS": knobs["counter_size"],
    }
    if body_width is not None:
        table["W"] = body_width
    return table


def _point(value: object, variables: Mapping[str, float], label: str) -> Point:
    if not isinstance(value, list) or len(value) != 2:
        raise ExpansionError(f"{label}: point must be a two-item array")
    return (
        evaluate_expression(value[0], variables, f"{label}.x"),
        evaluate_expression(value[1], variables, f"{label}.y"),
    )


def _distance(a: Point, b: Point) -> float:
    return math.hypot(b[0] - a[0], b[1] - a[1])


def _unit(vector: Point, label: str = "vector") -> Point:
    length = math.hypot(vector[0], vector[1])
    if length <= 1e-12:
        raise ExpansionError(f"{label}: degenerate zero-length direction")
    return (vector[0] / length, vector[1] / length)


def _lerp(a: Point, b: Point, amount: float) -> Point:
    return (a[0] + (b[0] - a[0]) * amount, a[1] + (b[1] - a[1]) * amount)


def _superellipse_point(center: Point, rx: float, ry: float, exponent: float, angle: float) -> Point:
    power = 2.0 / exponent
    cosine = math.cos(angle)
    sine = math.sin(angle)
    x = math.copysign(abs(cosine) ** power, cosine) if abs(cosine) > 1e-15 else 0.0
    y = math.copysign(abs(sine) ** power, sine) if abs(sine) > 1e-15 else 0.0
    return (center[0] + rx * x, center[1] + ry * y)


def _superellipse_tangent(rx: float, ry: float, exponent: float, angle: float, direction: float) -> Point:
    quarter = math.pi / 2.0
    nearest = round(angle / quarter)
    if abs(angle - nearest * quarter) <= 1e-10:
        axis = nearest % 4
        increasing = ((0.0, 1.0), (-1.0, 0.0), (0.0, -1.0), (1.0, 0.0))[axis]
        return (increasing[0] * direction, increasing[1] * direction)
    power = 2.0 / exponent
    cosine = math.cos(angle)
    sine = math.sin(angle)
    derivative = (
        -rx * power * (abs(cosine) ** (power - 1.0)) * sine,
        ry * power * (abs(sine) ** (power - 1.0)) * cosine,
    )
    return _unit((derivative[0] * direction, derivative[1] * direction), "superellipse tangent")


def _fit_cubic(samples: Sequence[Point], start_tangent: Point, end_tangent: Point) -> Segment:
    if len(samples) < 2:
        raise ExpansionError("cubic refit requires at least two samples")
    p0 = samples[0]
    p3 = samples[-1]
    chord = _distance(p0, p3)
    if chord <= 1e-12:
        raise ExpansionError("cubic refit encountered coincident endpoints")

    distances = [0.0]
    for index in range(1, len(samples)):
        distances.append(distances[-1] + _distance(samples[index - 1], samples[index]))
    total = distances[-1]
    if total <= 1e-12:
        raise ExpansionError("cubic refit encountered a degenerate sample run")

    c00 = 0.0
    c01 = 0.0
    c11 = 0.0
    x0 = 0.0
    x1 = 0.0
    for sample, distance in zip(samples, distances):
        t = distance / total
        one_minus = 1.0 - t
        b0 = one_minus ** 3
        b1 = 3.0 * t * one_minus ** 2
        b2 = 3.0 * t * t * one_minus
        b3 = t ** 3
        base = (
            (b0 + b1) * p0[0] + (b2 + b3) * p3[0],
            (b0 + b1) * p0[1] + (b2 + b3) * p3[1],
        )
        residual = (sample[0] - base[0], sample[1] - base[1])
        a0 = (b1 * start_tangent[0], b1 * start_tangent[1])
        a1 = (-b2 * end_tangent[0], -b2 * end_tangent[1])
        c00 += a0[0] * a0[0] + a0[1] * a0[1]
        c01 += a0[0] * a1[0] + a0[1] * a1[1]
        c11 += a1[0] * a1[0] + a1[1] * a1[1]
        x0 += a0[0] * residual[0] + a0[1] * residual[1]
        x1 += a1[0] * residual[0] + a1[1] * residual[1]

    determinant = c00 * c11 - c01 * c01
    if abs(determinant) <= 1e-14:
        alpha = chord / 3.0
        beta = chord / 3.0
    else:
        alpha = (x0 * c11 - x1 * c01) / determinant
        beta = (c00 * x1 - c01 * x0) / determinant
    minimum = chord * 0.01
    maximum = chord * 2.0
    if not math.isfinite(alpha) or alpha < minimum or alpha > maximum:
        alpha = chord / 3.0
    if not math.isfinite(beta) or beta < minimum or beta > maximum:
        beta = chord / 3.0

    control1 = (p0[0] + start_tangent[0] * alpha, p0[1] + start_tangent[1] * alpha)
    control2 = (p3[0] - end_tangent[0] * beta, p3[1] - end_tangent[1] * beta)
    return Segment("cubic", (control1, control2, p3))


def _superellipse_contour(center: Point, rx: float, ry: float, exponent: float, clockwise: bool) -> Contour:
    if rx <= 0 or ry <= 0:
        raise ExpansionError(f"superellipse radii must be positive, got ({rx:g}, {ry:g})")
    direction = -1.0 if clockwise else 1.0
    start = _superellipse_point(center, rx, ry, exponent, 0.0)
    segments: List[Segment] = []
    # @ref fonts/exciting/SPEC.md#42-geometry — sample 64 points per quadrant and keep extrema/tangents exact
    samples_per_quadrant = 64
    fits_per_quadrant = 2
    for quadrant in range(4):
        angle0 = direction * quadrant * math.pi / 2.0
        angle1 = direction * (quadrant + 1) * math.pi / 2.0
        samples = [
            _superellipse_point(
                center,
                rx,
                ry,
                exponent,
                angle0 + (angle1 - angle0) * index / samples_per_quadrant,
            )
            for index in range(samples_per_quadrant + 1)
        ]
        for piece in range(fits_per_quadrant):
            first = piece * samples_per_quadrant // fits_per_quadrant
            last = (piece + 1) * samples_per_quadrant // fits_per_quadrant
            piece_angle0 = angle0 + (angle1 - angle0) * first / samples_per_quadrant
            piece_angle1 = angle0 + (angle1 - angle0) * last / samples_per_quadrant
            segments.append(
                _fit_cubic(
                    samples[first : last + 1],
                    _superellipse_tangent(rx, ry, exponent, piece_angle0, direction),
                    _superellipse_tangent(rx, ry, exponent, piece_angle1, direction),
                )
            )
    return Contour(start, tuple(segments))


def _axis_angle(point: Point, center: Point, label: str) -> float:
    dx = point[0] - center[0]
    dy = point[1] - center[1]
    scale = max(abs(dx), abs(dy), 1.0)
    tolerance = 1e-7 * scale
    if abs(dy) <= tolerance and dx > 0:
        return 0.0
    if abs(dx) <= tolerance and dy > 0:
        return math.pi / 2.0
    if abs(dy) <= tolerance and dx < 0:
        return math.pi
    if abs(dx) <= tolerance and dy < 0:
        return 3.0 * math.pi / 2.0
    raise ExpansionError(f"{label}: superellipse endpoint is not an axis extremum")


def _shortest_angle_delta(start: float, end: float) -> float:
    delta = (end - start + math.pi) % (2.0 * math.pi) - math.pi
    if abs(delta) <= 1e-12:
        raise ExpansionError("superellipse arc endpoints resolve to the same extremum")
    return delta


def _sample_superellipse_arc(start: Point, end: Point, center: Point, exponent: float, label: str) -> List[Point]:
    rx = max(abs(start[0] - center[0]), abs(end[0] - center[0]))
    ry = max(abs(start[1] - center[1]), abs(end[1] - center[1]))
    if rx <= 1e-12 or ry <= 1e-12:
        raise ExpansionError(f"{label}: degenerate superellipse quadrant")
    angle0 = _axis_angle(start, center, label)
    angle1 = _axis_angle(end, center, label)
    delta = _shortest_angle_delta(angle0, angle1)
    if abs(abs(delta) - math.pi / 2.0) > 1e-7:
        raise ExpansionError(f"{label}: endpoints must be adjacent superellipse extrema")
    return [
        _superellipse_point(center, rx, ry, exponent, angle0 + delta * index / 64.0)
        for index in range(65)
    ]


def _superellipse_tangent_types(points: Sequence[Point], label: str) -> List[str]:
    """Infer the alternating tangent role at every point in a quadrant chain."""

    tangent_types: List[Optional[str]] = [None] * len(points)
    for index in range(1, len(points) - 1):
        previous = points[index - 1]
        following = points[index + 1]
        if abs(previous[1] - following[1]) <= 1e-9:
            middle_type = "horizontal"
        elif abs(previous[0] - following[0]) <= 1e-9:
            middle_type = "vertical"
        else:
            raise ExpansionError(
                f"{label}: cannot infer tangent at path point {index}; neighboring extrema must share x or y"
            )
        if tangent_types[index] not in {None, middle_type}:
            raise ExpansionError(f"{label}: inconsistent tangent alternation at path point {index}")
        tangent_types[index] = middle_type
        opposite = "vertical" if middle_type == "horizontal" else "horizontal"
        for neighbor in (index - 1, index + 1):
            if tangent_types[neighbor] not in {None, opposite}:
                raise ExpansionError(f"{label}: inconsistent tangent alternation at path point {neighbor}")
            tangent_types[neighbor] = opposite
    if any(value is None for value in tangent_types):
        raise ExpansionError(f"{label}: could not infer all superellipse tangents")
    return [str(value) for value in tangent_types]


def _sample_centerline(
    points: Sequence[Point],
    curve: Optional[str],
    exponent: float,
    label: str,
    apex: object = None,
) -> List[Point]:
    if len(points) < 2:
        raise ExpansionError(f"{label}: stroke path needs at least two points")
    for index in range(1, len(points)):
        if _distance(points[index - 1], points[index]) <= 1e-12:
            raise ExpansionError(f"{label}: path points {index - 1} and {index} coincide")
    if curve is None:
        if apex is not None:
            raise ExpansionError(f"{label}: apex is only valid on a 2-point superellipse path")
        result: List[Point] = []
        for segment_index in range(len(points) - 1):
            run = [_lerp(points[segment_index], points[segment_index + 1], index / 32.0) for index in range(33)]
            result.extend(run if not result else run[1:])
        return result
    # @ref fonts/exciting/SPEC.md#42-geometry — inflected skeletons share one continuous stroke profile
    if curve == "cubic":
        if apex is not None:
            raise ExpansionError(f"{label}: apex is only valid on a 2-point superellipse path")
        if len(points) < 4 or (len(points) - 1) % 3:
            raise ExpansionError(f"{label}: cubic path needs 1 + 3n points")
        for index in range(3, len(points) - 1, 3):
            incoming = _unit((
                points[index][0] - points[index - 1][0],
                points[index][1] - points[index - 1][1],
            ))
            outgoing = _unit((
                points[index + 1][0] - points[index][0],
                points[index + 1][1] - points[index][1],
            ))
            if incoming[0] * outgoing[0] + incoming[1] * outgoing[1] < 1.0 - 1e-6:
                raise ExpansionError(f"{label}: cubic join {index // 3} must have continuous tangents")
        result = [points[0]]
        for index in range(0, len(points) - 1, 3):
            p0, p1, p2, p3 = points[index:index + 4]
            for step in range(1, 65):
                t = step / 64.0
                u = 1.0 - t
                result.append(tuple(
                    u**3 * p0[axis]
                    + 3*u*u*t * p1[axis]
                    + 3*u*t*t * p2[axis]
                    + t**3 * p3[axis]
                    for axis in (0, 1)
                ))
        return result
    if curve != "superellipse":
        raise ExpansionError(f"{label}: unsupported curve {curve!r}")
    if len(points) == 2:
        apex_name = "end" if apex is None else apex
        if apex_name not in {"start", "end"}:
            raise ExpansionError(f"{label}: apex must be 'start' or 'end'")
        tangent_types = ["horizontal", "vertical"] if apex_name == "start" else ["vertical", "horizontal"]
    else:
        if apex is not None:
            raise ExpansionError(f"{label}: apex is only valid on a 2-point superellipse path")
        # @ref fonts/exciting/SPEC.md#42-geometry — longer chains alternate top/bottom and side-facing extrema
        tangent_types = _superellipse_tangent_types(points, label)

    result: List[Point] = []
    for index in range(len(points) - 1):
        start = points[index]
        end = points[index + 1]
        if tangent_types[index] == "vertical" and tangent_types[index + 1] == "horizontal":
            center = (end[0], start[1])
        elif tangent_types[index] == "horizontal" and tangent_types[index + 1] == "vertical":
            center = (start[0], end[1])
        else:
            raise ExpansionError(f"{label}: adjacent path extrema do not alternate tangent direction")
        arc = _sample_superellipse_arc(start, end, center, exponent, label)
        result.extend(arc if not result else arc[1:])
    return result


def _polyline_tangents(points: Sequence[Point]) -> List[Point]:
    tangents: List[Point] = []
    for index in range(len(points)):
        if index == 0:
            vector = (points[1][0] - points[0][0], points[1][1] - points[0][1])
        elif index == len(points) - 1:
            vector = (points[-1][0] - points[-2][0], points[-1][1] - points[-2][1])
        else:
            vector = (points[index + 1][0] - points[index - 1][0], points[index + 1][1] - points[index - 1][1])
        tangents.append(_unit(vector, "stroke tangent"))
    return tangents


def _endpoint_inward_tangent(stroke: PreparedStroke, endpoint: str) -> Point:
    if endpoint == "start":
        return _unit(
            (
                stroke.centerline[1][0] - stroke.centerline[0][0],
                stroke.centerline[1][1] - stroke.centerline[0][1],
            ),
            "stroke start tangent",
        )
    return _unit(
        (
            stroke.centerline[-2][0] - stroke.centerline[-1][0],
            stroke.centerline[-2][1] - stroke.centerline[-1][1],
        ),
        "stroke end tangent",
    )


def _endpoint_point(stroke: PreparedStroke, endpoint: str) -> Point:
    return stroke.centerline[0] if endpoint == "start" else stroke.centerline[-1]


def _validate_endpoint_flags(stroke: Mapping[str, object], field: str, label: str) -> None:
    value = stroke.get(field, [])
    if not isinstance(value, list) or any(item not in {"start", "end"} for item in value):
        raise ExpansionError(f"{label}: {field} must contain only 'start' and/or 'end'")


def _prepare_strokes(
    strokes: Sequence[Mapping[str, object]],
    variables: Mapping[str, float],
    exponent: float,
    glyph_label: str,
) -> List[PreparedStroke]:
    prepared = []
    for index, stroke in enumerate(strokes):
        label = f"{glyph_label} stroke {index}"
        raw_path = stroke.get("path")
        if not isinstance(raw_path, list):
            raise ExpansionError(f"{label}: path must be an array")
        authored = tuple(
            _point(value, variables, f"{label}.path[{point_index}]")
            for point_index, value in enumerate(raw_path)
        )
        curve = stroke.get("curve")
        if curve is not None and not isinstance(curve, str):
            raise ExpansionError(f"{label}: curve must be a string")
        centerline = tuple(
            _sample_centerline(authored, curve, exponent, label, stroke.get("apex"))
        )
        width_scale = evaluate_expression(
            stroke.get("width_scale", 1.0), variables, f"{label}.width_scale"
        )
        if width_scale <= 0:
            raise ExpansionError(f"{label}: width_scale must be positive")
        _validate_endpoint_flags(stroke, "junction", label)
        _validate_endpoint_flags(stroke, "taper", label)
        prepared.append(
            PreparedStroke(
                original_indices=(index,),
                stroke=dict(stroke),
                centerline=centerline,
                curve=curve,
                width_scale=width_scale,
            )
        )
    return prepared


def _strokes_can_weld(
    first: PreparedStroke,
    first_endpoint: str,
    second: PreparedStroke,
    second_endpoint: str,
) -> bool:
    if first.stroke.get("kind") != second.stroke.get("kind"):
        return False
    if not math.isclose(first.width_scale, second.width_scale, rel_tol=0.0, abs_tol=1e-12):
        return False
    if first.curve != second.curve or first.curve not in {None, "superellipse"}:
        return False
    if (
        _distance(
            _endpoint_point(first, first_endpoint),
            _endpoint_point(second, second_endpoint),
        )
        > WELD_ENDPOINT_TOLERANCE
    ):
        return False

    # Authored strokes may run either way, so compare their tangent lines
    # without treating either endpoint direction as canonical.
    first_tangent = _endpoint_inward_tangent(first, first_endpoint)
    second_tangent = _endpoint_inward_tangent(second, second_endpoint)
    dot = first_tangent[0] * second_tangent[0] + first_tangent[1] * second_tangent[1]
    if abs(dot) < math.cos(math.radians(WELD_TANGENT_LIMIT_DEGREES)):
        return False
    if first.curve is None:
        if not _is_collinear(first.centerline) or not _is_collinear(second.centerline):
            return False
        cross = (
            first_tangent[0] * second_tangent[1]
            - first_tangent[1] * second_tangent[0]
        )
        if abs(cross) > STRAIGHT_WELD_COLLINEAR_TOLERANCE:
            return False
    return True


def _walk_weld_chain(
    start: Tuple[int, str],
    links: Mapping[Tuple[int, str], Tuple[int, str]],
) -> List[Tuple[int, str]]:
    ordered = []
    current = start
    seen = set()
    while current[0] not in seen:
        index, entry_endpoint = current
        seen.add(index)
        ordered.append(current)
        exit_endpoint = "end" if entry_endpoint == "start" else "start"
        neighbor = links.get((index, exit_endpoint))
        if neighbor is None:
            break
        current = neighbor
    return ordered


def _outer_flag(
    prepared: Sequence[PreparedStroke],
    index: int,
    field: str,
    endpoint: str,
) -> bool:
    value = prepared[index].stroke.get(field, [])
    return isinstance(value, list) and endpoint in value


# @ref fonts/exciting/SPEC.md#10-chain-welding — continuous authored pieces are offset as one centerline
def _weld_stroke_chains(
    strokes: Sequence[Mapping[str, object]],
    variables: Mapping[str, float],
    exponent: float,
    glyph_label: str,
) -> List[PreparedStroke]:
    prepared = _prepare_strokes(strokes, variables, exponent, glyph_label)
    endpoint_names = ("start", "end")
    candidates: Dict[Tuple[int, str], List[Tuple[int, str]]] = {
        (index, endpoint): []
        for index in range(len(prepared))
        for endpoint in endpoint_names
    }
    for first_index in range(len(prepared)):
        for second_index in range(first_index + 1, len(prepared)):
            for first_endpoint in endpoint_names:
                for second_endpoint in endpoint_names:
                    if _strokes_can_weld(
                        prepared[first_index],
                        first_endpoint,
                        prepared[second_index],
                        second_endpoint,
                    ):
                        candidates[(first_index, first_endpoint)].append(
                            (second_index, second_endpoint)
                        )
                        candidates[(second_index, second_endpoint)].append(
                            (first_index, first_endpoint)
                        )

    ambiguous = sorted(endpoint for endpoint, matches in candidates.items() if len(matches) > 1)
    if ambiguous:
        rendered = ", ".join(f"stroke {index} {endpoint}" for index, endpoint in ambiguous)
        raise ExpansionError(f"{glyph_label}: ambiguous tangent-continuous weld at {rendered}")
    links = {
        endpoint: matches[0]
        for endpoint, matches in candidates.items()
        if matches
    }
    neighbors: Dict[int, set] = {index: set() for index in range(len(prepared))}
    for (index, _), (neighbor, _) in links.items():
        neighbors[index].add(neighbor)

    components = []
    unseen = set(range(len(prepared)))
    while unseen:
        seed = min(unseen)
        pending = [seed]
        component = set()
        while pending:
            index = pending.pop()
            if index in component:
                continue
            component.add(index)
            pending.extend(sorted(neighbors[index] - component, reverse=True))
        unseen -= component
        components.append(tuple(sorted(component)))

    welded = []
    for component in components:
        if len(component) == 1:
            welded.append(prepared[component[0]])
            continue
        free_endpoints = sorted(
            (index, endpoint)
            for index in component
            for endpoint in endpoint_names
            if (index, endpoint) not in links
        )
        if len(free_endpoints) != 2:
            rendered = ", ".join(str(index) for index in component)
            raise ExpansionError(f"{glyph_label}: closed or branching weld chain across strokes {rendered}")
        walks = [_walk_weld_chain(endpoint, links) for endpoint in free_endpoints]
        ordered = min(walks, key=lambda walk: tuple(index for index, _ in walk))
        if len(ordered) != len(component):
            rendered = ", ".join(str(index) for index in component)
            raise ExpansionError(f"{glyph_label}: could not order weld chain across strokes {rendered}")

        centerline: List[Point] = []
        for index, entry_endpoint in ordered:
            points = list(prepared[index].centerline)
            if entry_endpoint == "end":
                points.reverse()
            if not centerline:
                centerline.extend(points)
                continue
            shared = (
                (centerline[-1][0] + points[0][0]) / 2.0,
                (centerline[-1][1] + points[0][1]) / 2.0,
            )
            centerline[-1] = shared
            centerline.extend(points[1:])

        style = dict(prepared[min(component)].stroke)
        style.pop("apex", None)
        style.pop("junction", None)
        style.pop("taper", None)
        first_index, first_endpoint = ordered[0]
        last_index, last_entry_endpoint = ordered[-1]
        last_endpoint = "end" if last_entry_endpoint == "start" else "start"
        for field in ("junction", "taper"):
            flags = []
            if _outer_flag(prepared, first_index, field, first_endpoint):
                flags.append("start")
            if _outer_flag(prepared, last_index, field, last_endpoint):
                flags.append("end")
            if flags:
                style[field] = flags
        welded.append(
            PreparedStroke(
                original_indices=component,
                stroke=style,
                centerline=tuple(centerline),
                curve=prepared[component[0]].curve,
                width_scale=prepared[component[0]].width_scale,
            )
        )
    return sorted(welded, key=lambda item: item.original_indices[0])


def _arc_fractions(points: Sequence[Point]) -> List[float]:
    lengths = [0.0]
    for index in range(1, len(points)):
        lengths.append(lengths[-1] + _distance(points[index - 1], points[index]))
    if lengths[-1] <= 1e-12:
        raise ExpansionError("stroke has zero arc length")
    return [length / lengths[-1] for length in lengths]


def _stroke_widths(
    stroke: Mapping[str, object],
    tangents: Sequence[Point],
    fractions: Sequence[float],
    variables: Mapping[str, float],
    label: str,
) -> List[float]:
    kind = stroke.get("kind")
    width_by_kind = {
        "stem": variables["SW"],
        "bar": variables["BAR"],
        "diagonal": variables["DIAG"],
    }
    if kind not in set(width_by_kind) | {"shoulder", "hook"}:
        raise ExpansionError(f"{label}: unsupported stroke kind {kind!r}")
    scale = evaluate_expression(stroke.get("width_scale", 1.0), variables, f"{label}.width_scale")
    if scale <= 0:
        raise ExpansionError(f"{label}: width_scale must be positive")
    taper = stroke.get("taper", [])
    junction = stroke.get("junction", [])
    if not isinstance(taper, list) or any(item not in {"start", "end"} for item in taper):
        raise ExpansionError(f"{label}: taper must contain only 'start' and/or 'end'")
    if not isinstance(junction, list) or any(item not in {"start", "end"} for item in junction):
        raise ExpansionError(f"{label}: junction must contain only 'start' and/or 'end'")

    widths = []
    for tangent, fraction in zip(tangents, fractions):
        if kind in {"shoulder", "hook"}:
            base = variables["BAR"] + (variables["SW"] - variables["BAR"]) * abs(tangent[1])
        else:
            base = width_by_kind[str(kind)]
        width = base * scale
        if "start" in taper and fraction < 0.35:
            width -= 2.0 * variables["JR"] * (1.0 - fraction / 0.35)
        if "end" in taper and fraction > 0.65:
            width -= 2.0 * variables["JR"] * ((fraction - 0.65) / 0.35)
        # joint_relief: false disables the junction width ramp. A diagonal
        # welded at BOTH ends has its two 25% ramps meet mid-stroke, bowing
        # the edges ~0.8-1.4px at 120px (2 and 4, glyph review round 4);
        # when the welds are buried inside much wider strokes the relief
        # serves nothing, so those strokes opt out and stay straight.
        if kind == "diagonal" and stroke.get("joint_relief", True):
            if "start" in junction and fraction < 0.25:
                width -= 2.0 * variables["JR"] * (1.0 - fraction / 0.25)
            if "end" in junction and fraction > 0.75:
                width -= 2.0 * variables["JR"] * ((fraction - 0.75) / 0.25)
        if width <= 1e-6:
            raise ExpansionError(f"{label}: active taper/joint relief collapses the stroke width")
        widths.append(width)
    return widths


def _is_collinear(points: Sequence[Point], tolerance: float = 1e-8) -> bool:
    if len(points) <= 2:
        return True
    start = points[0]
    end = points[-1]
    chord = _distance(start, end)
    if chord <= 1e-12:
        return False
    for point in points[1:-1]:
        cross = (end[0] - start[0]) * (point[1] - start[1]) - (end[1] - start[1]) * (point[0] - start[0])
        if abs(cross) / chord > tolerance:
            return False
    return True


def _refit_polyline(points: Sequence[Point], chunk_size: int = 8) -> List[Segment]:
    if len(points) < 2:
        return []
    if _is_collinear(points):
        return [Segment("line", (points[-1],))]
    tangents = _polyline_tangents(points)
    segments: List[Segment] = []
    start = 0
    while start < len(points) - 1:
        end = min(len(points) - 1, start + chunk_size)
        samples = points[start : end + 1]
        if _is_collinear(samples):
            segments.append(Segment("line", (samples[-1],)))
        else:
            segments.append(_fit_cubic(samples, tangents[start], tangents[end]))
        start = end
    return segments


def _cap_direction(tangent: Point, angle_degrees: float) -> Point:
    """Return the terminal line direction required by SPEC section 4.3."""

    tangent = _unit(tangent, "terminal tangent")
    base_angle = 0.0 if abs(tangent[1]) > abs(tangent[0]) else math.pi / 2.0
    perpendicular_angle = math.atan2(tangent[1], tangent[0]) + math.pi / 2.0
    # Cap lines are unoriented, so find the shortest rotation modulo pi.
    delta = (perpendicular_angle - base_angle + math.pi / 2.0) % math.pi - math.pi / 2.0
    rotation = min(abs(delta), math.radians(angle_degrees))
    if delta < 0:
        rotation = -rotation
    angle = base_angle + rotation
    return (math.cos(angle), math.sin(angle))


def _boundary_to_cap(boundary: Sequence[Point], center: Point, cap_direction: Point) -> List[Point]:
    """Trim or extend the beginning of one offset boundary to a cap line."""

    def signed_distance(point: Point) -> float:
        return cap_direction[0] * (point[1] - center[1]) - cap_direction[1] * (point[0] - center[0])

    if len(boundary) < 2:
        raise ExpansionError("cannot cap a degenerate offset boundary")
    distances = [signed_distance(point) for point in boundary]
    if abs(distances[0]) <= 1e-12:
        return list(boundary)
    search_limit = min(len(boundary) - 1, max(2, len(boundary) // 4))
    for index in range(search_limit):
        first = distances[index]
        second = distances[index + 1]
        if first == second or first * second > 0:
            continue
        amount = first / (first - second)
        intersection = _lerp(boundary[index], boundary[index + 1], amount)
        return [intersection] + list(boundary[index + 1 :])

    delta = distances[1] - distances[0]
    if abs(delta) <= 1e-12:
        raise ExpansionError("terminal cap is parallel to its offset boundary")
    amount = -distances[0] / delta
    intersection = _lerp(boundary[0], boundary[1], amount)
    if amount < 0:
        return [intersection] + list(boundary)
    return [intersection] + list(boundary[1:])


def _expanded_stroke_contour(
    stroke: Mapping[str, object],
    variables: Mapping[str, float],
    exponent: float,
    terminal_angle: float,
    label: str,
    prepared_centerline: Optional[Sequence[Point]] = None,
) -> Tuple[Contour, List[Point]]:
    if prepared_centerline is None:
        raw_path = stroke.get("path")
        if not isinstance(raw_path, list):
            raise ExpansionError(f"{label}: path must be an array")
        authored = [_point(value, variables, f"{label}.path[{index}]") for index, value in enumerate(raw_path)]
        curve_value = stroke.get("curve")
        if curve_value is not None and not isinstance(curve_value, str):
            raise ExpansionError(f"{label}: curve must be a string")
        centerline = _sample_centerline(authored, curve_value, exponent, label, stroke.get("apex"))
    else:
        centerline = list(prepared_centerline)
    junction = stroke.get("junction", [])
    if isinstance(junction, list) and "start" in junction:
        tangent = _unit((centerline[1][0] - centerline[0][0], centerline[1][1] - centerline[0][1]))
        centerline.insert(0, (centerline[0][0] - tangent[0] * 0.02, centerline[0][1] - tangent[1] * 0.02))
    if isinstance(junction, list) and "end" in junction:
        tangent = _unit((centerline[-1][0] - centerline[-2][0], centerline[-1][1] - centerline[-2][1]))
        centerline.append((centerline[-1][0] + tangent[0] * 0.02, centerline[-1][1] + tangent[1] * 0.02))

    tangents = _polyline_tangents(centerline)
    fractions = _arc_fractions(centerline)
    widths = _stroke_widths(stroke, tangents, fractions, variables, label)
    left = []
    right = []
    for point, tangent, width in zip(centerline, tangents, widths):
        normal = (-tangent[1], tangent[0])
        left.append((point[0] + normal[0] * width / 2.0, point[1] + normal[1] * width / 2.0))
        right.append((point[0] - normal[0] * width / 2.0, point[1] - normal[1] * width / 2.0))

    if not isinstance(junction, list) or "start" not in junction:
        direction = _cap_direction(tangents[0], terminal_angle)
        left = _boundary_to_cap(left, centerline[0], direction)
        right = _boundary_to_cap(right, centerline[0], direction)
    if not isinstance(junction, list) or "end" not in junction:
        direction = _cap_direction(tangents[-1], terminal_angle)
        left = list(reversed(_boundary_to_cap(list(reversed(left)), centerline[-1], direction)))
        right = list(reversed(_boundary_to_cap(list(reversed(right)), centerline[-1], direction)))

    polygon = left + list(reversed(right))
    segments = _refit_polyline(left)
    segments.append(Segment("line", (right[-1],)))
    segments.extend(_refit_polyline(list(reversed(right))))
    return Contour(left[0], tuple(segments)), polygon


def _draw_contour(path: pathops.Path, contour: Contour) -> None:
    path.moveTo(*contour.start)
    for segment in contour.segments:
        if segment.kind == "line":
            path.lineTo(*segment.points[0])
        elif segment.kind == "cubic":
            path.cubicTo(
                segment.points[0][0],
                segment.points[0][1],
                segment.points[1][0],
                segment.points[1][1],
                segment.points[2][0],
                segment.points[2][1],
            )
        else:
            raise ExpansionError(f"unsupported contour segment {segment.kind!r}")
    path.close()


def _path_to_contours(path: pathops.Path) -> List[Contour]:
    contours: List[Contour] = []
    start: Optional[Point] = None
    segments: List[Segment] = []
    for verb, raw_points in path:
        name = verb.name
        points = tuple((float(point[0]), float(point[1])) for point in raw_points)
        if name == "MOVE":
            if start is not None:
                raise ExpansionError("pathops emitted an open contour")
            start = points[0]
            segments = []
        elif name == "LINE":
            segments.append(Segment("line", (points[-1],)))
        elif name == "CUBIC":
            segments.append(Segment("cubic", (points[0], points[1], points[2])))
        elif name == "QUAD":
            if start is None:
                raise ExpansionError("pathops emitted a quadratic before move")
            current = segments[-1].points[-1] if segments else start
            control, end = points
            control1 = (current[0] + (control[0] - current[0]) * 2.0 / 3.0, current[1] + (control[1] - current[1]) * 2.0 / 3.0)
            control2 = (end[0] + (control[0] - end[0]) * 2.0 / 3.0, end[1] + (control[1] - end[1]) * 2.0 / 3.0)
            segments.append(Segment("cubic", (control1, control2, end)))
        elif name == "CLOSE":
            if start is None or not segments:
                raise ExpansionError("pathops emitted an empty contour")
            contours.append(Contour(start, tuple(segments)))
            start = None
            segments = []
        else:
            raise ExpansionError(f"pathops emitted unsupported verb {name}")
    if start is not None:
        raise ExpansionError("pathops emitted an unterminated contour")
    return contours


def _point_line_distance(point: Point, start: Point, end: Point) -> float:
    chord = _distance(start, end)
    if chord <= 1e-12:
        return _distance(point, start)
    return abs((end[0] - start[0]) * (start[1] - point[1]) - (start[0] - point[0]) * (end[1] - start[1])) / chord


def _flatten_cubic(start: Point, controls: Tuple[Point, Point, Point], tolerance: float, depth: int = 0) -> List[Point]:
    control1, control2, end = controls
    if depth >= 14 or max(_point_line_distance(control1, start, end), _point_line_distance(control2, start, end)) <= tolerance:
        return [end]
    p01 = _lerp(start, control1, 0.5)
    p12 = _lerp(control1, control2, 0.5)
    p23 = _lerp(control2, end, 0.5)
    p012 = _lerp(p01, p12, 0.5)
    p123 = _lerp(p12, p23, 0.5)
    middle = _lerp(p012, p123, 0.5)
    return _flatten_cubic(start, (p01, p012, middle), tolerance, depth + 1) + _flatten_cubic(
        middle, (p123, p23, end), tolerance, depth + 1
    )


def flatten_contour(contour: Contour, tolerance: float = 0.0001) -> List[Point]:
    points = [contour.start]
    current = contour.start
    for segment in contour.segments:
        if segment.kind == "line":
            points.append(segment.points[0])
        else:
            points.extend(_flatten_cubic(current, segment.points, tolerance))
        current = segment.points[-1]
    if len(points) > 1 and _distance(points[0], points[-1]) <= 1e-10:
        points.pop()
    deduplicated = [points[0]]
    for point in points[1:]:
        if _distance(point, deduplicated[-1]) > 1e-10:
            deduplicated.append(point)
    return deduplicated


def polygon_area(points: Sequence[Point]) -> float:
    return sum(
        points[index][0] * points[(index + 1) % len(points)][1]
        - points[(index + 1) % len(points)][0] * points[index][1]
        for index in range(len(points))
    ) / 2.0


def _orientation(a: Point, b: Point, c: Point) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _on_segment(a: Point, b: Point, point: Point, epsilon: float = 1e-9) -> bool:
    return (
        min(a[0], b[0]) - epsilon <= point[0] <= max(a[0], b[0]) + epsilon
        and min(a[1], b[1]) - epsilon <= point[1] <= max(a[1], b[1]) + epsilon
        and abs(_orientation(a, b, point)) <= epsilon
    )


def _segments_intersect(a: Point, b: Point, c: Point, d: Point, epsilon: float = 1e-9) -> bool:
    o1 = _orientation(a, b, c)
    o2 = _orientation(a, b, d)
    o3 = _orientation(c, d, a)
    o4 = _orientation(c, d, b)
    if ((o1 > epsilon and o2 < -epsilon) or (o1 < -epsilon and o2 > epsilon)) and (
        (o3 > epsilon and o4 < -epsilon) or (o3 < -epsilon and o4 > epsilon)
    ):
        return True
    if abs(o1) <= epsilon and _on_segment(a, b, c, epsilon):
        return True
    if abs(o2) <= epsilon and _on_segment(a, b, d, epsilon):
        return True
    if abs(o3) <= epsilon and _on_segment(c, d, a, epsilon):
        return True
    if abs(o4) <= epsilon and _on_segment(c, d, b, epsilon):
        return True
    return False


def contour_self_intersects(points: Sequence[Point]) -> bool:
    count = len(points)
    if count < 3:
        return True
    for first in range(count):
        a = points[first]
        b = points[(first + 1) % count]
        if _distance(a, b) <= 1e-10:
            return True
        for second in range(first + 1, count):
            if second == first or second == (first + 1) % count or first == (second + 1) % count:
                continue
            c = points[second]
            d = points[(second + 1) % count]
            if _segments_intersect(a, b, c, d):
                return True
    return False


def _contour_sort_key(contour: Contour) -> Tuple[int, float, float, float]:
    points = flatten_contour(contour)
    area = polygon_area(points)
    return (0 if area < 0 else 1, min(point[0] for point in points), min(point[1] for point in points), -abs(area))


# @ref fonts/exciting/SPEC.md#11-cuts — interior cuts open counters without changing the outer drawing
def _apply_cuts(
    combined: pathops.Path,
    cuts: object,
    variables: Mapping[str, float],
    glyph_name: str,
    squareness: float,
) -> pathops.Path:
    if not isinstance(cuts, list):
        raise ExpansionError(f"glyph {glyph_name}: cuts must be an array")
    result = combined
    for index, cut in enumerate(cuts):
        label = f"glyph {glyph_name} cut {index}"
        if not isinstance(cut, dict):
            raise ExpansionError(f"{label}: expected an object")
        unknown = sorted(set(cut) - {"polygon", "superellipse"})
        if unknown:
            raise ExpansionError(f"{label}: unsupported field(s): {', '.join(unknown)}")
        if len(cut) != 1:
            raise ExpansionError(f"{label}: expected exactly one polygon or superellipse")
        if "polygon" in cut:
            raw_polygon = cut["polygon"]
            if not isinstance(raw_polygon, list) or len(raw_polygon) < 3:
                raise ExpansionError(f"{label}.polygon: expected at least three points")
            points = [
                _point(value, variables, f"{label}.polygon[{point_index}]")
                for point_index, value in enumerate(raw_polygon)
            ]
            if contour_self_intersects(points) or abs(polygon_area(points)) <= 1e-8:
                raise ExpansionError(f"{label}.polygon: expected a simple nonzero-area polygon")
            contour = Contour(points[0], tuple(Segment("line", (point,)) for point in points[1:]))
        else:
            shape = cut["superellipse"]
            if not isinstance(shape, dict) or set(shape) != {"center", "rx", "ry"}:
                raise ExpansionError(f"{label}.superellipse: expected center, rx, and ry")
            center = _point(shape["center"], variables, f"{label}.superellipse.center")
            rx = evaluate_expression(shape["rx"], variables, f"{label}.superellipse.rx")
            ry = evaluate_expression(shape["ry"], variables, f"{label}.superellipse.ry")
            if rx <= 0 or ry <= 0:
                raise ExpansionError(f"{label}.superellipse: radii must be positive")
            contour = _superellipse_contour(center, rx, ry, squareness * 1.06, clockwise=False)
        cutter = pathops.Path()
        cutter.fillType = pathops.FillType.WINDING
        _draw_contour(cutter, contour)
        try:
            cutter.simplify(fix_winding=True, keep_starting_points=False, clockwise=False)
            result = pathops.op(
                result,
                cutter,
                pathops.PathOp.DIFFERENCE,
                fix_winding=True,
                keep_starting_points=False,
                clockwise=True,
            )
            result.fillType = pathops.FillType.WINDING
            result.simplify(fix_winding=True, keep_starting_points=False, clockwise=True)
        except pathops.PathOpsError as error:
            raise ExpansionError(f"{label}: pathops difference failed: {error}") from error
    return result


def expand_glyph(
    skeleton: Mapping[str, object],
    knobs: Mapping[str, float],
    spacing: Optional[Mapping[str, object]] = None,
) -> ExpandedGlyph:
    if not REQUIRED_KNOBS.issubset(knobs):
        knobs = resolve_knobs(load_config(), knobs)
    if spacing is None:
        default_spacing = load_config().get("spacing")
        if not isinstance(default_spacing, dict):
            raise ExpansionError("default config: spacing must be an object")
        spacing = default_spacing
    name = skeleton.get("glyph")
    if not isinstance(name, str) or not name:
        raise ExpansionError("skeleton: glyph must be a non-empty string")
    if "components" in skeleton:
        raise ExpansionError(f"glyph {name}: components must be resolved (expand_all) before expansion")
    base_variables = variable_table(knobs)
    base_width = evaluate_expression(skeleton.get("width"), base_variables, f"glyph {name}.width")
    body_width = base_width * knobs["width"]
    if body_width <= 0:
        raise ExpansionError(f"glyph {name}: body width must be positive")
    variables = variable_table(knobs, body_width)

    spacing_spec = skeleton.get("spacing")
    if not isinstance(spacing_spec, dict):
        raise ExpansionError(f"glyph {name}: missing spacing object")
    capital_room = spacing.get("_capital_room") or {}
    codepoint_text = skeleton.get("codepoint")
    is_capital = bool(capital_room) and isinstance(codepoint_text, str) and \
        unicodedata.category(chr(int(codepoint_text[2:], 16))) == "Lu"
    sidebearings = []
    for side in ("left", "right"):
        spacing_class = spacing_spec.get(side)
        if spacing_class not in spacing:
            raise ExpansionError(f"glyph {name}: unknown {side} spacing class {spacing_class!r}")
        bearing = _finite_number(spacing[spacing_class], f"spacing.{spacing_class}") * knobs["sidebearing"]
        # @ref fonts/exciting/SPEC.md#16-v18-components-coverage-and-case — capitals get room for their wider counters
        if is_capital and spacing_class in capital_room:
            bearing += _finite_number(capital_room[spacing_class], f"capital_room.{spacing_class}")
        # @ref fonts/exciting/SPEC.md#6-spacing-model — local optical offsets retain the shared spacing classes
        bearing += evaluate_expression(spacing_spec.get(f"{side}_adjust", 0), variables,
                                       f"glyph {name}.spacing.{side}_adjust")
        if bearing < 0:
            raise ExpansionError(f"glyph {name}: {side} sidebearing must not be negative")
        sidebearings.append(bearing)
    # @ref fonts/exciting/SPEC.md#6-spacing-model — bearings may be measured from a reference edge inside the body
    # A j is spaced by its stem, not by the foot that hangs under the
    # previous letter; the foot then sits left of the origin.
    left_edge = evaluate_expression(spacing_spec.get("left_edge", 0), variables, f"glyph {name}.spacing.left_edge")
    right_edge = evaluate_expression(spacing_spec.get("right_edge", "W"), variables, f"glyph {name}.spacing.right_edge")
    if not -0.002 <= left_edge < right_edge <= body_width + 0.002:
        raise ExpansionError(
            f"glyph {name}: spacing edges [{left_edge:g}, {right_edge:g}] must be ordered inside the body"
        )
    origin_offset = sidebearings[0] - left_edge
    advance_width = sidebearings[0] + (right_edge - left_edge) + sidebearings[1]

    source_contour_groups: List[Tuple[Contour, ...]] = []
    strokes = skeleton.get("strokes", [])
    if not isinstance(strokes, list):
        raise ExpansionError(f"glyph {name}: strokes must be an array")
    stroke_mappings = []
    for index, stroke in enumerate(strokes):
        if not isinstance(stroke, dict):
            raise ExpansionError(f"glyph {name} stroke {index}: expected an object")
        stroke_mappings.append(stroke)
    welded_strokes = _weld_stroke_chains(
        stroke_mappings, variables, knobs["squareness"], f"glyph {name}"
    )
    for prepared in welded_strokes:
        rendered_indices = ",".join(str(index) for index in prepared.original_indices)
        label = f"glyph {name} stroke {rendered_indices}"
        contour, polygon = _expanded_stroke_contour(
            prepared.stroke,
            variables,
            knobs["squareness"],
            knobs["terminal_angle"],
            label,
            prepared.centerline,
        )
        # Tight superellipse quadrants can make the concave offset or its
        # cubic refit double back locally even when the stroked region is
        # sound. Resolve those loops at the documented boolean-cleanup
        # boundary, while retaining the stroke-specific error if cleanup
        # fails. Straight strokes pass through unchanged apart from pathops'
        # deterministic normalization.
        raw_self_intersects = contour_self_intersects(polygon)
        cleaned_path = pathops.Path()
        cleaned_path.fillType = pathops.FillType.WINDING
        _draw_contour(cleaned_path, contour)
        try:
            cleaned_path.simplify(fix_winding=True, keep_starting_points=True, clockwise=True)
        except pathops.PathOpsError as error:
            detail = "offset self-intersection" if raw_self_intersects else "offset contour"
            raise ExpansionError(f"{label}: {detail} cleanup failed: {error}") from error
        cleaned_contours = _path_to_contours(cleaned_path)
        cleaned_contours.sort(key=lambda item: abs(polygon_area(flatten_contour(item))), reverse=True)
        if not cleaned_contours:
            raise ExpansionError(f"{label}: offset cleanup produced no contours")
        main_area = abs(polygon_area(flatten_contour(cleaned_contours[0])))
        artifact_area = sum(abs(polygon_area(flatten_contour(item))) for item in cleaned_contours[1:])
        if artifact_area > max(1e-8, main_area * 0.001):
            raise ExpansionError(f"{label}: offset cleanup split into material contours")
        contour = cleaned_contours[0]
        cleaned = flatten_contour(contour)
        if contour_self_intersects(cleaned) or abs(polygon_area(cleaned)) <= 1e-8:
            raise ExpansionError(f"{label}: invalid contour remains after offset cleanup")
        source_contour_groups.append((contour,))

    rings = skeleton.get("rings", [])
    if not isinstance(rings, list):
        raise ExpansionError(f"glyph {name}: rings must be an array")
    has_unfilled_ring = False
    for index, ring in enumerate(rings):
        if not isinstance(ring, dict) or ring.get("kind") != "ring":
            raise ExpansionError(f"glyph {name} ring {index}: expected kind 'ring'")
        label = f"glyph {name} ring {index}"
        if ring.get("sides"):
            raise ExpansionError(
                f"{label}: partial ring sides are not used in Stage 1; author open forms as shoulder/hook strokes"
            )
        center = _point(ring.get("center"), variables, f"{label}.center")
        rx = evaluate_expression(ring.get("rx"), variables, f"{label}.rx")
        ry = evaluate_expression(ring.get("ry"), variables, f"{label}.ry")
        filled = ring.get("filled", False)
        if not isinstance(filled, bool):
            raise ExpansionError(f"{label}: filled must be a boolean")
        ring_contours = [_superellipse_contour(center, rx, ry, knobs["squareness"], clockwise=True)]
        if not filled:
            has_unfilled_ring = True
            counter_scale = evaluate_expression(
                ring.get("counter_scale", 1.0), variables, f"{label}.counter_scale"
            )
            inner_rx = (rx - variables["SW"]) * variables["CS"] * counter_scale
            inner_ry = (ry - variables["BAR"]) * variables["CS"] * counter_scale
            # Explicit counter radii override the derived ones. Needed where the
            # wall weights must be anisotropic (s/S serpentine rings): uniform
            # counter_scale cannot thin the horizontal walls without blowing the
            # counter past the ring sides.
            if ring.get("counter_rx") is not None:
                inner_rx = evaluate_expression(ring["counter_rx"], variables, f"{label}.counter_rx")
            if ring.get("counter_ry") is not None:
                inner_ry = evaluate_expression(ring["counter_ry"], variables, f"{label}.counter_ry")
            if inner_rx <= 0 or inner_ry <= 0:
                raise ExpansionError(
                    f"{label}: degenerate counter radii ({inner_rx:g}, {inner_ry:g}) at active knobs"
                )
            ring_contours.append(
                # Counters need a markedly higher exponent than the outer shell: at
                # smaller radii the same exponent yields visibly shorter flats, which
                # rounds the counter against a square outside and clots the corners
                # (round-1 glyph review, O).
                _superellipse_contour(center, inner_rx, inner_ry, knobs["squareness"] * 1.3, clockwise=False)
            )
        source_contour_groups.append(tuple(ring_contours))

    if not source_contour_groups:
        raise ExpansionError(f"glyph {name}: no strokes or rings")

    # @ref fonts/exciting/SPEC.md#43-expansion-caps-taper — pathops is the required boolean-union boundary
    try:
        # Normalize each filled operand in the same direction before asking
        # PathOps to union them. A one-shot simplify of overlapping clockwise
        # contours can misclassify a near-tangent overlap as a counter (the
        # compact s hits this while the geometrically similar S does not).
        builder = pathops.OpBuilder()
        for group in source_contour_groups:
            operand = pathops.Path()
            operand.fillType = pathops.FillType.WINDING
            for contour in group:
                _draw_contour(operand, contour)
            operand.simplify(fix_winding=True, keep_starting_points=False, clockwise=False)
            builder.add(operand, pathops.PathOp.UNION)
        combined = builder.resolve()
        combined.fillType = pathops.FillType.WINDING
        combined.simplify(fix_winding=True, keep_starting_points=False, clockwise=True)
    except pathops.PathOpsError as error:
        raise ExpansionError(f"glyph {name}: pathops union failed: {error}") from error
    cuts = skeleton.get("cuts", [])
    combined = _apply_cuts(combined, cuts, variables, name, knobs["squareness"])
    contours = _path_to_contours(combined)
    # Pathops can retain a MOVE/LINE/CLOSE remnant when a buried, near-tangent
    # seam collapses exactly during union. It is not a contour and cannot
    # represent a ring counter; discard it before the topology checks below.
    contours = [contour for contour in contours if len(flatten_contour(contour)) >= 3]
    if not contours:
        raise ExpansionError(f"glyph {name}: boolean union produced no contours")
    if not has_unfilled_ring and not cuts:
        # Boolean joins between tapered strokes can leave a one-unit sliver
        # contour at 1000 UPM. It is cleanup residue, not an authored counter;
        # glyphs with real counter rings stay strict so counters can never
        # disappear through this path.
        boolean_sliver_area = 2.0 / (UPM * UPM)
        contours = [
            contour
            for contour in contours
            if abs(polygon_area(flatten_contour(contour))) > boolean_sliver_area
        ]
        if not contours:
            raise ExpansionError(f"glyph {name}: boolean cleanup left no representable contours")

    counter_areas = []
    all_points: List[Point] = []
    for index, contour in enumerate(contours):
        flattened = flatten_contour(contour)
        if contour_self_intersects(flattened):
            raise ExpansionError(f"glyph {name} contour {index}: self-intersection after pathops union")
        area = polygon_area(flattened)
        if abs(area) <= 1e-8:
            raise ExpansionError(f"glyph {name} contour {index}: degenerate zero-area contour")
        if area > 0:
            counter_areas.append(area)
        all_points.extend(flattened)

    minimum_x = min(point[0] for point in all_points)
    maximum_x = max(point[0] for point in all_points)
    body_bound_epsilon = 1e-8
    if minimum_x < -0.002 - body_bound_epsilon or maximum_x > body_width + 0.002 + body_bound_epsilon:
        raise ExpansionError(
            f"glyph {name}: body black [{minimum_x:.12f}, {maximum_x:.12f}] exceeds "
            f"allowed [-0.002000000000, {body_width + 0.002:.12f}]"
        )

    codepoint_value = skeleton.get("codepoint")
    codepoint: Optional[int]
    if codepoint_value is None:
        codepoint = None
    elif isinstance(codepoint_value, str) and codepoint_value.startswith("U+"):
        try:
            codepoint = int(codepoint_value[2:], 16)
        except ValueError as error:
            raise ExpansionError(f"glyph {name}: invalid codepoint {codepoint_value!r}") from error
    else:
        raise ExpansionError(f"glyph {name}: codepoint must use U+XXXX notation")

    ordered = tuple(sorted(contours, key=_contour_sort_key))
    return ExpandedGlyph(
        name=name,
        codepoint=codepoint,
        body_width=body_width,
        left_sidebearing=origin_offset,
        right_sidebearing=sidebearings[1] + body_width - right_edge,
        advance_width=advance_width,
        contours=ordered,
        counter_areas=tuple(sorted(counter_areas)),
    )


def _pad_skeleton(base: Mapping[str, object], pad: object, label: str) -> dict:
    """Widen a base body by ``pad`` = [left, right] without moving its drawing.

    Barred and stroked letters (Đ ł ħ) carry ink past their base's body.
    Every base x coordinate shifts right by the left pad, and each ``W``
    becomes the base's own width inside the padded body, so the base drawing
    is unchanged at any width knob. Spacing edges default to the base body,
    so the derived letter keeps the base's advance and its extra ink hangs
    into the sidebearings unless the derived skeleton says otherwise.
    """

    if not isinstance(pad, list) or len(pad) != 2:
        raise ExpansionError(f"{label}: expected [left, right]")
    left, right = (str(value) for value in pad)
    base_width = str(base.get("width"))
    padded_width = f"({base_width}) + ({left}) + ({right})"
    ratio = ast.parse(f"W * ({base_width}) / ({padded_width})", mode="eval").body
    shift = f"W * ({left}) / ({padded_width})"

    def rewrite(value: object, x_position: bool = False) -> str:
        tree = ast.parse(str(value), mode="eval")

        class ReplaceW(ast.NodeTransformer):
            def visit_Name(self, node: ast.Name) -> ast.AST:
                return ratio if node.id == "W" else node

        expression = ast.unparse(ast.fix_missing_locations(ReplaceW().visit(tree)))
        return f"({expression}) + ({shift})" if x_position else expression

    def point(value: object) -> list:
        if not isinstance(value, list) or len(value) != 2:
            raise ExpansionError(f"{label}: base point must be a two-item array")
        return [rewrite(value[0], True), rewrite(value[1])]

    padded = dict(base)
    padded["width"] = padded_width
    strokes = []
    for stroke in base.get("strokes", []):
        stroke = dict(stroke)
        stroke["path"] = [point(value) for value in stroke["path"]]
        if "width_scale" in stroke:
            stroke["width_scale"] = rewrite(stroke["width_scale"])
        strokes.append(stroke)
    rings = []
    for ring in base.get("rings", []):
        ring = dict(ring)
        ring["center"] = point(ring["center"])
        for field in ("rx", "ry", "counter_rx", "counter_ry", "counter_scale"):
            if field in ring:
                ring[field] = rewrite(ring[field])
        rings.append(ring)
    cuts = []
    for cut in base.get("cuts", []):
        cut = dict(cut)
        if "polygon" in cut:
            cut["polygon"] = [point(value) for value in cut["polygon"]]
        if "superellipse" in cut:
            shape = dict(cut["superellipse"])
            shape["center"] = point(shape["center"])
            shape["rx"] = rewrite(shape["rx"])
            shape["ry"] = rewrite(shape["ry"])
            cut["superellipse"] = shape
        cuts.append(cut)
    for field, value in (("strokes", strokes), ("rings", rings), ("cuts", cuts)):
        if field in base:
            padded[field] = value
    spacing = dict(base.get("spacing", {}))
    for field in ("left_adjust", "right_adjust"):
        if field in spacing:
            spacing[field] = rewrite(spacing[field])
    spacing["left_edge"] = rewrite(spacing.get("left_edge", 0), True)
    spacing["right_edge"] = rewrite(spacing.get("right_edge", "W"), True)
    padded["spacing"] = spacing
    return padded


# @ref fonts/exciting/SPEC.md#3-glyph-file — a derived letter reuses its base drawing, so base edits propagate
def resolve_extends(skeleton: Mapping[str, object], by_name: Mapping[str, Mapping[str, object]],
                    _seen: Tuple[str, ...] = ()) -> dict:
    """Merge a skeleton onto the base it names in ``extends``.

    The derived glyph keeps its own name and codepoint (never the base's).
    Width and each spacing key fall back to the base; strokes, rings and cuts
    are the base's followed by the derived glyph's own, so added strokes are
    unioned with the base drawing and added cuts subtract after the base's.
    """

    base_name = skeleton.get("extends")
    if base_name is None:
        return dict(skeleton)
    name = skeleton.get("glyph")
    if not isinstance(base_name, str) or base_name not in by_name:
        raise ExpansionError(f"glyph {name}: extends unknown base {base_name!r}")
    if base_name in _seen or base_name == name:
        raise ExpansionError(f"glyph {name}: extends cycle through {base_name!r}")
    base = resolve_extends(by_name[base_name], by_name, _seen + (str(name),))
    if "pad" in skeleton:
        if "width" in skeleton:
            raise ExpansionError(f"glyph {name}: pad and width cannot both be set on a derived glyph")
        base = _pad_skeleton(base, skeleton["pad"], f"glyph {name}.pad")
    merged = {key: value for key, value in base.items() if key not in {"glyph", "codepoint"}}
    for key, value in skeleton.items():
        if key in {"extends", "pad"}:
            continue
        if key == "spacing":
            merged["spacing"] = {**base.get("spacing", {}), **value}
        elif key in {"strokes", "rings", "cuts"}:
            merged[key] = list(base.get(key, [])) + list(value)
        else:
            merged[key] = value
    return merged


COMPONENT_KEYS = {"glyph", "scale", "weight", "offset"}


# @ref fonts/exciting/SPEC.md#16-v18-components-coverage-and-case — superiors, fractions and ordinals reuse a skeleton at a scale and weight
def resolve_components(skeleton: Mapping[str, object], by_name: Mapping[str, Mapping[str, object]],
                       _seen: Tuple[str, ...] = ()) -> dict:
    """Append scaled copies of other skeletons named in ``components``.

    Each component names a skeleton, a ``scale`` and an ``offset`` in the host's
    body coordinates. Every coordinate is scaled about the component's origin and
    moved by the offset; each ``W`` in it becomes the component's own width inside
    the host body, so both follow the width knob. Stroke widths and ring walls
    scale by ``scale * weight``: ``weight`` 1 is a pure reduction, above 1 keeps a
    small form from thinning as much as its size. Component cuts subtract from the
    whole host after the union, like the host's own.
    """

    components = skeleton.get("components")
    if components is None:
        return dict(skeleton)
    name = skeleton.get("glyph")
    if not isinstance(components, list) or not components:
        raise ExpansionError(f"glyph {name}: components must be a non-empty array")
    if "width" not in skeleton:
        raise ExpansionError(f"glyph {name}: a glyph with components needs its own width")
    host_width = str(skeleton["width"])
    merged = {key: value for key, value in skeleton.items() if key != "components"}
    strokes = list(skeleton.get("strokes", []))
    rings = list(skeleton.get("rings", []))
    cuts = list(skeleton.get("cuts", []))
    for index, component in enumerate(components):
        label = f"glyph {name}.components[{index}]"
        if (not isinstance(component, dict) or set(component) - COMPONENT_KEYS
                or "glyph" not in component or "scale" not in component):
            raise ExpansionError(f"{label}: expected glyph, scale and optional weight and offset")
        base_name = component["glyph"]
        if not isinstance(base_name, str) or base_name not in by_name:
            raise ExpansionError(f"{label}: unknown component {base_name!r}")
        if base_name in _seen or base_name == name:
            raise ExpansionError(f"{label}: component cycle through {base_name!r}")
        base = resolve_components(resolve_extends(by_name[base_name], by_name), by_name, _seen + (str(name),))
        offset = component.get("offset", [0, 0])
        if not isinstance(offset, list) or len(offset) != 2:
            raise ExpansionError(f"{label}: offset must be [x, y]")
        scale, weight = str(component["scale"]), str(component.get("weight", 1))
        ox, oy = (str(value) for value in offset)
        ratio = ast.parse(f"W * ({base.get('width')}) / ({host_width})", mode="eval").body

        def rewrite(value: object) -> str:
            class ReplaceW(ast.NodeTransformer):
                def visit_Name(self, node: ast.Name) -> ast.AST:
                    return ratio if node.id == "W" else node
            tree = ast.parse(str(value), mode="eval")
            return ast.unparse(ast.fix_missing_locations(ReplaceW().visit(tree)))

        def point(value: object) -> list:
            if not isinstance(value, list) or len(value) != 2:
                raise ExpansionError(f"{label}: component point must be a two-item array")
            return [f"({ox}) + ({rewrite(value[0])}) * ({scale})", f"({oy}) + ({rewrite(value[1])}) * ({scale})"]

        for stroke in base.get("strokes", []):
            stroke = dict(stroke)
            stroke["path"] = [point(value) for value in stroke["path"]]
            stroke["width_scale"] = f"({rewrite(stroke.get('width_scale', 1))}) * ({scale}) * ({weight})"
            strokes.append(stroke)
        for ring in base.get("rings", []):
            ring = dict(ring)
            rx, ry = rewrite(ring["rx"]), rewrite(ring["ry"])
            ring["center"] = point(ring["center"])
            ring["rx"], ring["ry"] = f"({rx}) * ({scale})", f"({ry}) * ({scale})"
            if not ring.get("filled", False):
                counter_scale = rewrite(ring.pop("counter_scale", 1))
                crx = rewrite(ring["counter_rx"]) if ring.get("counter_rx") is not None else f"(({rx}) - SW) * CS * ({counter_scale})"
                cry = rewrite(ring["counter_ry"]) if ring.get("counter_ry") is not None else f"(({ry}) - BAR) * CS * ({counter_scale})"
                # Walls thicken by weight about a counter that shrinks by the same amount.
                ring["counter_rx"] = f"({scale}) * (({rx}) - (({rx}) - ({crx})) * ({weight}))"
                ring["counter_ry"] = f"({scale}) * (({ry}) - (({ry}) - ({cry})) * ({weight}))"
            rings.append(ring)
        for cut in base.get("cuts", []):
            cut = dict(cut)
            if "polygon" in cut:
                cut["polygon"] = [point(value) for value in cut["polygon"]]
            if "superellipse" in cut:
                shape = dict(cut["superellipse"])
                shape["center"] = point(shape["center"])
                shape["rx"] = f"({rewrite(shape['rx'])}) * ({scale})"
                shape["ry"] = f"({rewrite(shape['ry'])}) * ({scale})"
                cut["superellipse"] = shape
            cuts.append(cut)
    for field, value in (("strokes", strokes), ("rings", rings), ("cuts", cuts)):
        if value:
            merged[field] = value
    return merged


def expand_all(
    config: Union[Path, str, Mapping[str, object]] = DEFAULT_CONFIG,
    candidate: Optional[Union[Path, str, Mapping[str, object]]] = None,
    skeleton_dir: Union[Path, str] = DEFAULT_SKELETON_DIR,
    include_context: bool = False,
    glyph_names: Optional[Sequence[str]] = None,
) -> Union[List[ExpandedGlyph], Tuple[List[ExpandedGlyph], dict, dict]]:
    config_payload = load_config(config) if not isinstance(config, Mapping) else dict(config)
    knobs = resolve_knobs(config_payload, candidate)
    spacing = config_payload.get("spacing")
    if not isinstance(spacing, dict):
        raise ExpansionError("config: spacing must be an object")
    if config_payload.get("capital_room") is not None:
        room = config_payload["capital_room"]
        if not isinstance(room, dict) or set(room) - set(spacing):
            raise ExpansionError("config: capital_room must map spacing classes to em values")
        spacing = {**spacing, "_capital_room": room}
    paths = sorted(Path(skeleton_dir).glob("*.json"), key=lambda path: path.name)
    if not paths:
        raise ExpansionError(f"no skeleton JSON files found in {skeleton_dir}")
    skeletons = [(path, load_json(path)) for path in paths]
    names = [payload.get("glyph") for _, payload in skeletons]
    if len(names) != len(set(names)):
        raise ExpansionError("skeleton directory contains duplicate glyph names")
    by_name = {p.get("glyph"): p for _, p in skeletons}
    skeletons = [(path, resolve_components(resolve_extends(payload, by_name), by_name))
                 for path, payload in skeletons]
    if isinstance(config, (str, Path)):
        # Relative data files named by the config (features) resolve beside it.
        config_payload.setdefault("_config_dir", str(Path(config).resolve().parent))
    # @ref fonts/exciting/SPEC.md#12-accent-composition — resolve composite dependencies without exporting them in a subset
    import accents
    accent_dir = Path(skeleton_dir).parent / "accents"
    accent_recipes = accents.recipes(config_payload) if accent_dir.is_dir() else {}
    if set(names) & set(accent_recipes):
        raise ExpansionError("accent recipe duplicates an authored glyph")
    available = set(names) | set(accent_recipes)
    wanted = available
    if glyph_names is not None:
        requested = list(glyph_names)
        if not requested:
            raise ExpansionError("glyph selection must contain at least one name")
        duplicates = sorted({name for name in requested if requested.count(name) > 1})
        if duplicates:
            raise ExpansionError(f"glyph selection contains duplicate name(s): {', '.join(duplicates)}")
        requested_set = set(requested)
        missing = sorted(requested_set - available)
        if missing:
            raise ExpansionError(f"requested glyph skeleton(s) not found: {', '.join(missing)}")
        wanted = requested_set
    dependencies = {recipe[1] for name, recipe in accent_recipes.items() if name in wanted}
    expanded = [expand_glyph(payload, knobs, spacing) for _, payload in skeletons
                if payload.get("glyph") in wanted | dependencies]
    glyphs = [glyph for glyph in expanded if glyph.name in wanted]
    glyphs.extend(accents.expand_selected(accent_recipes, wanted, {g.name: g for g in expanded},
                                         accent_dir, knobs, spacing, config_payload))
    if include_context:
        return glyphs, knobs, config_payload
    return glyphs


def _round_upm(value: float, scale: float = 1.0) -> int:
    return int(round(value * UPM * scale))


# @ref LLP 0159#proportions — the whole design is scaled so its cap height lands on the partner Sans
def design_scale(config: Mapping[str, object], knobs: Mapping[str, float]) -> float:
    """Uniform em scale that puts the frozen cap height on ``em_scale.cap_height_target``.

    Every authored em value (outline, advance, bearing, metric and kerning)
    is multiplied by the same factor at the unit boundary, so all proportions
    the tournament froze are preserved; only the design's size on the em moves.
    """

    spec = config.get("em_scale")
    if spec is None:
        return 1.0
    if not isinstance(spec, dict) or "cap_height_target" not in spec or set(spec) - {"cap_height_target", "note"}:
        raise ExpansionError("config: em_scale must contain cap_height_target (and an optional note)")
    target = _finite_number(spec["cap_height_target"], "em_scale.cap_height_target")
    scale = target / knobs["cap_height"]
    if not 0.5 <= scale <= 1.5:
        raise ExpansionError(f"config: em_scale {scale:g} is outside [0.5, 1.5]")
    return scale


def _rounded_ufo_contour(contour: Contour, x_offset: float, scale: float = 1.0) -> Contour:
    transform = lambda point: (_round_upm(point[0] + x_offset, scale), _round_upm(point[1], scale))
    return Contour(
        transform(contour.start),
        tuple(Segment(segment.kind, tuple(transform(point) for point in segment.points)) for segment in contour.segments),
    )


def _snap_ufo_contour(contour: Contour) -> Contour:
    """Snap a contour already expressed in UPM units back to integer coordinates."""

    transform = lambda point: (int(round(point[0])), int(round(point[1])))
    return Contour(
        transform(contour.start),
        tuple(Segment(segment.kind, tuple(transform(point) for point in segment.points)) for segment in contour.segments),
    )


def _rounded_contour_sort_key(contour: Contour) -> Tuple[int, float, float, float]:
    points = flatten_contour(contour, tolerance=0.1)
    area = polygon_area(points)
    return (0 if area < 0 else 1, min(point[0] for point in points), min(point[1] for point in points), -abs(area))


def _cleanup_rounded_contours(contours: Sequence[Contour], glyph_name: str) -> List[Contour]:
    """Resolve only topology defects introduced at the integer UPM boundary."""

    rounded = list(contours)
    for _ in range(3):
        if all(
            not contour_self_intersects(flatten_contour(contour, tolerance=0.1))
            for contour in rounded
        ):
            return rounded

        # @ref fonts/exciting/SPEC.md#43-expansion-caps-taper — repeat the union after target-grid rounding
        combined = pathops.Path()
        combined.fillType = pathops.FillType.WINDING
        for contour in rounded:
            _draw_contour(combined, contour)
        try:
            combined.simplify(fix_winding=True, keep_starting_points=True, clockwise=True)
        except pathops.PathOpsError as error:
            raise ExpansionError(f"glyph {glyph_name}: UPM contour cleanup failed: {error}") from error

        cleaned = []
        for contour in _path_to_contours(combined):
            snapped = _snap_ufo_contour(contour)
            flattened = flatten_contour(snapped, tolerance=0.1)
            # A region this small cannot survive at 1000 UPM. Pathops can emit
            # one while clipping the sub-unit loop that prompted this cleanup.
            if abs(polygon_area(flattened)) <= 1.0:
                continue
            cleaned.append(snapped)
        if not cleaned:
            raise ExpansionError(f"glyph {glyph_name}: UPM contour cleanup left no representable contours")
        rounded = sorted(cleaned, key=_rounded_contour_sort_key)

    for index, contour in enumerate(rounded):
        if contour_self_intersects(flatten_contour(contour, tolerance=0.1)):
            raise ExpansionError(
                f"glyph {glyph_name} contour {index}: self-intersection remains after UPM cleanup"
            )
    return rounded


def _snap_axis_flanks(contour: Contour, wobble: float = 1.0, min_extent: float = 15.0) -> Contour:
    """Snap near-vertical/near-horizontal curve flanks to a single grid column.

    UPM rounding makes the on-curve/control points of a superellipse flank
    alternate between adjacent grid columns (x = 220/221 down a "straight"
    counter wall). The wander is only 1 unit but it renders as double-alpha
    banding mid-wall, and the sRGB text blend makes it legible (glyph review
    round 5: C G O Q counter walls). For every maximal run of >=3 consecutive
    points whose x spans <= `wobble` while y advances monotonically by at
    least `min_extent`, snap x to the run's rounded mean; mirrored for y.
    A run bounded to a 1-unit column is visually straight already, so the
    snap changes nothing but the banding.
    """

    points = [contour.start]
    layout = []  # (segment_index, point_index)
    is_control = [False]
    for seg_index, segment in enumerate(contour.segments):
        for pt_index in range(len(segment.points)):
            points.append(segment.points[pt_index])
            layout.append((seg_index, pt_index))
            is_control.append(
                segment.kind != "line" and pt_index < len(segment.points) - 1
            )

    coords = [list(point) for point in points]
    for axis in (0, 1):
        other = 1 - axis
        start = 0
        while start < len(coords) - 2:
            end = start
            values = {coords[start][axis]}
            direction = 0
            while end + 1 < len(coords):
                candidate = coords[end + 1][axis]
                if max(values | {candidate}) - min(values | {candidate}) > wobble:
                    break
                step = coords[end + 1][other] - coords[end][other]
                if step != 0:
                    if direction == 0:
                        direction = 1 if step > 0 else -1
                    elif (step > 0) != (direction > 0):
                        break
                values.add(candidate)
                end += 1
            run_extent = abs(coords[end][other] - coords[start][other])
            if end - start >= 2 and run_extent >= min_extent:
                snapped = round(sum(coords[i][axis] for i in range(start, end + 1)) / (end - start + 1))
                for i in range(start, end + 1):
                    coords[i][axis] = snapped
                # Absorb one curve peel-off CONTROL point per side: quad
                # controls sit 1-2 units past the snapped column (O/Q counter
                # walls, x=212 beside a 213 run) and pull the wall into a
                # 0.1-0.2px dip just outside it. Snapping only the immediate
                # control keeps tight hooks (question) undistorted.
                probe = start - 1
                if probe >= 0 and is_control[probe] and abs(coords[probe][axis] - snapped) <= 2.0:
                    coords[probe][axis] = snapped
                probe = end + 1
                if probe < len(coords) and is_control[probe] and abs(coords[probe][axis] - snapped) <= 2.0:
                    coords[probe][axis] = snapped
                start = end
            else:
                start += 1

    new_start = tuple(coords[0])
    segment_points = [list(segment.points) for segment in contour.segments]
    for (seg_index, pt_index), coord in zip(layout, coords[1:]):
        segment_points[seg_index][pt_index] = tuple(coord)
    return Contour(
        new_start,
        tuple(
            Segment(segment.kind, tuple(pts))
            for segment, pts in zip(contour.segments, segment_points)
        ),
    )


def _merge_collinear_lines(contour: Contour, tolerance: float = 1.0) -> Contour:
    """Drop line-run interior points within `tolerance` units of their chord.

    The boolean pipeline leaves 1-3 unit facet chains where curve pieces were
    clipped and re-rounded (glyph review round 5: faceted counter walls on
    B C G O P Q R, 1-unit floor dips on P/R). Sub-unit wobble is invisible ink
    but the alternating segment directions render as faint banding, so merge
    interior points that sit within one grid unit of the straight line through
    their neighbors. Curves are never touched, and a point is only dropped
    when its projection lies strictly between the neighbors (no fold-backs).
    """

    segments = list(contour.segments)
    changed = True
    while changed and len(segments) > 2:
        changed = False
        for i in range(len(segments) - 1):
            j = i + 1
            if segments[i].kind != "line" or segments[j].kind != "line":
                continue
            prev_pt = contour.start if i == 0 else segments[i - 1].points[-1]
            mid = segments[i].points[0]
            nxt = segments[j].points[0]
            dx, dy = nxt[0] - prev_pt[0], nxt[1] - prev_pt[1]
            length_sq = dx * dx + dy * dy
            if length_sq == 0:
                continue
            cross = abs(dx * (mid[1] - prev_pt[1]) - dy * (mid[0] - prev_pt[0]))
            projection = ((mid[0] - prev_pt[0]) * dx + (mid[1] - prev_pt[1]) * dy) / length_sq
            if cross / length_sq ** 0.5 <= tolerance and 0.0 < projection < 1.0:
                segments[i] = Segment("line", (nxt,))
                del segments[j]
                changed = True
                break
    return Contour(contour.start, tuple(segments))


def _draw_ufo_contour(pen, contour: Contour) -> None:
    pen.moveTo(contour.start)
    for segment in contour.segments:
        if segment.kind == "line":
            pen.lineTo(segment.points[0])
        else:
            pen.curveTo(segment.points[0], segment.points[1], segment.points[2])
    pen.closePath()


def font_style(config: Mapping[str, object]) -> str:
    style = config.get("style", "Regular")
    if style not in {"Regular", "Black"}:
        raise ExpansionError(f"config: unsupported style {style!r}")
    return str(style)


def font_version(config: Mapping[str, object]) -> Tuple[int, int]:
    """(major, minor) for the UFO; head.fontRevision follows as major + minor / 1000."""

    revision = config.get("font_revision")
    if revision is None:
        return 0, 100
    value = _finite_number(revision, "font_revision")
    major = int(math.floor(value))
    minor = int(round((value - major) * 1000))
    if not 0 <= minor < 1000:
        raise ExpansionError(f"config: font_revision {value!r} needs at most three decimals")
    return major, minor


# @ref fonts/exciting/SPEC.md#14-spaces-and-contextual-forms — contextual forms are generated from config, subset-safe
def contextual_features(font, config: Mapping[str, object]) -> str:
    """OpenType source for default-on contextual alternates (calt).

    The runtime shapes with default features only, so layout-dependent forms
    (the clock colon, case-height hyphens) must be chosen by context. Rules
    whose glyphs are absent from a subset build are skipped, and class members
    are filtered to the glyphs present, so subsets still compile.
    """

    rules = config.get("contextual_alternates", [])
    if not rules:
        return ""
    present = set(font.keys())
    classes = {}
    for class_name, members in config.get("glyph_classes", {}).items():
        expanded = []
        for member in members:
            if member.startswith("@unicode:"):
                # A general category (Lu, Nd, ...) selects every encoded glyph in it,
                # so contexts follow coverage without restating letter lists.
                category = member.split(":", 1)[1]
                expanded.extend(sorted(
                    glyph.name for glyph in font
                    if glyph.unicodes and unicodedata.category(chr(glyph.unicodes[0])) == category
                ))
            else:
                expanded.append(member)
        classes[class_name] = list(dict.fromkeys(expanded))
    lines = []
    used_classes = set()
    body = []
    for index, rule in enumerate(rules):
        if not isinstance(rule, dict) or set(rule) - {"target", "by", "before", "after", "note"}:
            raise ExpansionError(f"contextual_alternates[{index}]: expected target, by, before, after")
        if rule["target"] not in present or rule["by"] not in present:
            continue
        contexts = []
        for side in ("before", "after"):
            class_name = rule[side]
            if class_name not in classes:
                raise ExpansionError(f"contextual_alternates[{index}]: unknown class {class_name!r}")
            if not any(member in present for member in classes[class_name]):
                contexts = None
                break
            used_classes.add(class_name)
            contexts.append(f"@{class_name}")
        if contexts is None:
            continue
        body.append(f"    sub {contexts[0]} {rule['target']}' {contexts[1]} by {rule['by']};")
    if not body:
        return ""
    for class_name in sorted(used_classes):
        members = [member for member in classes[class_name] if member in present]
        lines.append(f"@{class_name} = [{' '.join(members)}];")
    lines.append("")
    lines.append("feature calt {")
    lines.extend(body)
    lines.append("} calt;")
    return "\n".join(lines) + "\n"


def write_ufo(
    destination: Union[Path, str], glyphs: Sequence[ExpandedGlyph], knobs: Mapping[str, float], config: Mapping[str, object]
) -> Path:
    destination = Path(destination)
    if destination.exists():
        if destination.is_dir():
            shutil.rmtree(destination)
        else:
            destination.unlink()
    destination.parent.mkdir(parents=True, exist_ok=True)

    scale = design_scale(config, knobs)
    ascender = _round_upm(knobs["ascender"], scale)
    descender = _round_upm(knobs["descender"], scale)
    cap_height = _round_upm(knobs["cap_height"], scale)
    x_height = _round_upm(knobs["x_height"], scale)
    style = font_style(config)
    font = Font()
    font.info.familyName = "Exciting"
    font.info.styleName = style
    font.info.unitsPerEm = UPM
    font.info.ascender = ascender
    font.info.descender = descender
    font.info.capHeight = cap_height
    font.info.xHeight = x_height
    font.info.openTypeHeadCreated = FIXED_CREATED
    font.info.openTypeHheaAscender = ascender
    font.info.openTypeHheaDescender = descender
    font.info.openTypeHheaLineGap = 0
    font.info.openTypeOS2TypoAscender = ascender
    font.info.openTypeOS2TypoDescender = descender
    font.info.openTypeOS2TypoLineGap = 0
    font.info.openTypeOS2WinAscent = max(ascender, _round_upm(knobs["cap_height"] + knobs["overshoot"], scale))
    font.info.openTypeOS2WinDescent = max(abs(descender), _round_upm(knobs["overshoot"], scale))
    font.info.openTypeOS2Selection = [7]
    # @ref LLP 0159#design — a 0.17 em stroke is a Black; 900 keeps CSS/system weight matching honest
    font.info.openTypeOS2WeightClass = 900
    font.info.openTypeOS2WidthClass = 5
    font.info.openTypeOS2VendorID = "EXPO"
    font.info.postscriptFontName = f"Exciting-{style}"
    font.info.versionMajor, font.info.versionMinor = font_version(config)
    underline = config.get("underline")
    if underline is not None:
        # A Black's rules should carry its weight: position/thickness in em.
        font.info.postscriptUnderlinePosition = _round_upm(_finite_number(underline["position"], "underline.position"), scale)
        font.info.postscriptUnderlineThickness = _round_upm(_finite_number(underline["thickness"], "underline.thickness"), scale)
        font.info.openTypeOS2StrikeoutSize = font.info.postscriptUnderlineThickness
        font.info.openTypeOS2StrikeoutPosition = _round_upm(
            knobs["x_height"] / 2.0 + _finite_number(underline["thickness"], "underline.thickness") / 2.0, scale)
    font.info.copyright = COPYRIGHT
    font.info.openTypeNameManufacturer = "Expose"
    font.info.openTypeNameDesigner = "Expose"
    font.info.openTypeNameDescription = COPYRIGHT

    glyph_order = []
    for expanded in glyphs:
        glyph = font.newGlyph(expanded.name)
        glyph.width = _round_upm(expanded.advance_width, scale)
        if expanded.codepoint is not None:
            glyph.unicodes = [expanded.codepoint]
        pen = glyph.getPen()
        rounded_contours = [
            _rounded_ufo_contour(contour, expanded.left_sidebearing, scale)
            for contour in expanded.contours
        ]
        rounded_contours = _cleanup_rounded_contours(rounded_contours, expanded.name)
        polished = []
        for contour in rounded_contours:
            # Flank snapping and collinear merging are cosmetic; a contour they
            # would fold keeps its cleaned, unsnapped form instead.
            candidate = _merge_collinear_lines(_snap_axis_flanks(contour))
            if contour_self_intersects(flatten_contour(candidate, tolerance=0.1)):
                candidate = contour
            polished.append(candidate)
        rounded_contours = polished
        for contour_index, rounded in enumerate(rounded_contours):
            flattened = flatten_contour(rounded, tolerance=0.1)
            if contour_self_intersects(flattened):
                raise ExpansionError(
                    f"glyph {expanded.name} contour {contour_index}: self-intersection after UPM rounding"
                )
            if abs(polygon_area(flattened)) <= 1.0:
                raise ExpansionError(f"glyph {expanded.name} contour {contour_index}: degenerate after UPM rounding")
            _draw_ufo_contour(pen, rounded)
        glyph_order.append(expanded.name)

    # @ref LLP 0164#latin-accents-and-punctuation — line metrics must clear all accent ink
    # Include controls: the compiled glyf bounds include quadratic controls,
    # which can extend slightly beyond the curve's tight geometric bounds.
    ink_y = [point.y for glyph in font for contour in glyph for point in contour]
    maximum_y = max(ink_y, default=0)
    minimum_y = min(ink_y, default=0)
    line_ascender = max(ascender, int(math.ceil(maximum_y / 10.0)) * 10)
    line_descender = min(descender, int(math.floor(minimum_y / 10.0)) * 10)
    font.info.openTypeHheaAscender = line_ascender
    font.info.openTypeHheaDescender = line_descender
    font.info.openTypeOS2TypoAscender = line_ascender
    font.info.openTypeOS2TypoDescender = line_descender
    font.info.openTypeOS2WinAscent = max(font.info.openTypeOS2WinAscent, line_ascender)
    font.info.openTypeOS2WinDescent = max(font.info.openTypeOS2WinDescent, abs(line_descender))

    # @ref fonts/exciting/SPEC.md#16-v18-components-coverage-and-case — alternate code points share one drawing and its contextual forms
    mapped = {code for glyph in font for code in glyph.unicodes}
    for glyph_name, codepoints in sorted(config.get("extra_codepoints", {}).items()):
        if glyph_name not in font:
            continue
        codes = [int(str(value)[2:], 16) for value in codepoints]
        if mapped & set(codes):
            raise ExpansionError(f"extra_codepoints {glyph_name}: code point already mapped")
        font[glyph_name].unicodes = list(font[glyph_name].unicodes) + codes
        mapped |= set(codes)

    space = font.newGlyph("space")
    space.width = _round_upm(0.240, scale)
    space.unicodes = [0x20]
    glyph_order.append("space")

    nbspace = font.newGlyph("uni00A0")
    nbspace.width = _round_upm(0.240, scale)
    nbspace.unicodes = [0xA0]
    glyph_order.append("uni00A0")
    # @ref fonts/exciting/SPEC.md#14-spaces-and-contextual-forms — extra spaces are empty glyphs with authored widths
    for space_name, space_spec in sorted(config.get("spaces", {}).items()):
        if space_name in font:
            raise ExpansionError(f"space {space_name}: duplicates a drawn glyph")
        extra = font.newGlyph(space_name)
        extra.unicodes = [int(str(space_spec["codepoint"])[2:], 16)]
        if "same_as" in space_spec:
            reference = space_spec["same_as"]
            if reference not in font:
                raise ExpansionError(f"space {space_name}: same_as names missing glyph {reference!r}")
            extra.width = font[reference].width
        else:
            extra.width = _round_upm(_finite_number(space_spec["width"], f"space {space_name}.width"), scale)
        glyph_order.append(space_name)
    font.lib["public.glyphOrder"] = glyph_order
    # @ref LLP 0164#optical-polish-and-kerning — kerning includes the accented families and survives subset builds
    import kerning
    kerning.apply(font, config, scale)
    features = contextual_features(font, config)
    if features:
        font.features.text = features
    font.save(destination, formatVersion=3, overwrite=True)
    return destination


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Expand Exciting skeletons into deterministic cubic UFO outlines.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--skeleton-dir", type=Path, default=DEFAULT_SKELETON_DIR)
    parser.add_argument("--glyphs", help="comma-separated glyph names to expand")
    parser.add_argument("--out", type=Path, required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    try:
        glyph_names = parse_glyph_names(args.glyphs)
        glyphs, knobs, config = expand_all(
            args.config,
            args.candidate,
            args.skeleton_dir,
            include_context=True,
            glyph_names=glyph_names,
        )
        destination = args.out if args.out.suffix.lower() == ".ufo" else args.out / UFO_NAME
        write_ufo(destination, glyphs, knobs, config)
    except (ExpansionError, OSError, json.JSONDecodeError) as error:
        print(f"Exciting expansion failed: {error}", file=sys.stderr)
        raise SystemExit(2)
    print(f"Expanded {len(glyphs)} skeleton glyphs plus space to {destination}")


if __name__ == "__main__":
    main()
