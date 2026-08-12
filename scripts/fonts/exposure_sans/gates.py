#!/usr/bin/env python3
# @ref LLP 0160#hard-gates — reject mechanical defects before tournament judgment
# @ref LLP 0096#part-4--stage-b-the-gates — implement the Exposure Sans gate set

"""Run the nine hard gates for Exposure Sans tournament candidates."""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import math
import re
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable, Mapping, Sequence

from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import flagOverlapSimple


REPO_ROOT = Path(__file__).resolve().parents[3]
FONT_SCRIPTS_DIR = REPO_ROOT / "scripts" / "fonts"
if str(FONT_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(FONT_SCRIPTS_DIR))

# This is deliberately imported as a plain script. These checks are shared with
# the release builder so the candidate path cannot drift from its definitions.
from build_exposure_sans import (  # noqa: E402
    enforce_attribution,
    glyph_coverage_report,
    metric_snapshot,
    name_table_report,
    shape_width,
    tabular_report,
)


EXPOSURE_SANS_DIR = REPO_ROOT / "fonts" / "exposure-sans"
BUILD_DIR = EXPOSURE_SANS_DIR / "build"
CANDIDATES_DIR = BUILD_DIR / "candidates"
BASE_VARIABLE_FONT = BUILD_DIR / "ExposureSansVariable.ttf"
CONFIG_PATH = EXPOSURE_SANS_DIR / "config" / "build-config.json"
HARNESS_BINARY = REPO_ROOT / "target" / "debug" / "font_harness"

FACE_FILENAMES = {
    "Regular": "ExposureSans-Regular.ttf",
    "Bold": "ExposureSans-Bold.ttf",
}
STEM_GLYPHS = tuple("bdhilmnpqru")
STEM_SCANLINE_RATIO = 0.55
STEM_SPEC_LIMIT_RATIO = 0.35 / 10.0
STEM_IDENTITY_LIMIT_RATIO = 0.35
STEM_RELATIVE_LIMIT = 1.10
COVERAGE_TEXTS = ("n", "l", "o", "minimum")
COVERAGE_SIZE_PX = 12.0
COVERAGE_PEAK_THRESHOLD = 0.40
COVERAGE_RELATIVE_LIMIT = 0.92
FLATTEN_TOLERANCE = 0.5
INTERSECTION_TOLERANCE_EM = 1e-3
METRIC_KEYS = (
    "units_per_em",
    "sTypoAscender",
    "sTypoDescender",
    "sTypoLineGap",
    "sxHeight",
    "sCapHeight",
    "hheaAscent",
    "hheaDescent",
    "hheaLineGap",
    "usWinAscent",
    "usWinDescent",
)
GATE_ORDER = (
    "attribution",
    "fontbakery",
    "interpolation",
    "contour_integrity",
    "stem_consistency",
    "minimum_stem_coverage_12px",
    "tabular_stability",
    "coverage",
    "vertical_metrics",
)

Point = tuple[float, float]


class GateInputError(ValueError):
    """The requested gate run cannot be configured or loaded."""


def _relative(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(REPO_ROOT))
    except ValueError:
        return str(path.resolve())


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")


def _result(status: str, summary: str, measurements: object, **extra: object) -> dict:
    result = {"status": status, "summary": summary, "measurements": measurements}
    result.update(extra)
    return result


def _skipped(reason: str) -> dict:
    return _result("SKIPPED", f"SKIPPED({reason})", {}, reason=reason)


def _guard(name: str, gate: Callable[[], dict]) -> dict:
    try:
        result = gate()
    except Exception as error:  # A broken measurement must never admit a candidate.
        return _result(
            "FAIL",
            f"measurement error: {type(error).__name__}: {error}",
            {"error": str(error), "error_type": type(error).__name__},
        )
    if result.get("status") not in {"PASS", "FAIL", "SKIPPED"}:
        return _result("FAIL", f"{name} returned an invalid status", {"result": result})
    return result


def _candidate_faces(candidate_dir: Path) -> dict[str, Path]:
    faces = {style: candidate_dir / filename for style, filename in FACE_FILENAMES.items()}
    missing = [str(path) for path in faces.values() if not path.is_file()]
    if missing:
        raise GateInputError(
            f"candidate {candidate_dir.name!r} is missing required face(s): " + ", ".join(missing)
        )
    return faces


def _resolve_candidates(selector: str) -> list[Path]:
    if not CANDIDATES_DIR.is_dir():
        raise GateInputError(f"candidate root does not exist: {CANDIDATES_DIR}")
    matches: dict[str, Path] = {}
    tokens = [token.strip() for token in selector.split(",")]
    if not tokens or any(not token for token in tokens):
        raise GateInputError("--candidates must contain non-empty comma-separated ids or globs")
    for token in tokens:
        if "/" in token or "\\" in token or token in {".", ".."}:
            raise GateInputError(f"candidate selector must be relative to the candidate root: {token!r}")
        token_matches = sorted(path for path in CANDIDATES_DIR.glob(token) if path.is_dir())
        if not token_matches:
            raise GateInputError(f"candidate selector matched no directories: {token!r}")
        for path in token_matches:
            matches[path.name] = path.resolve()
    return [matches[name] for name in sorted(matches)]


class _FlattenPen(BasePen):
    """Decompose and flatten a glyph while preserving contour closure state."""

    def __init__(self, glyph_set: object, tolerance: float = FLATTEN_TOLERANCE) -> None:
        super().__init__(glyph_set)
        self.tolerance = tolerance
        self.contours: list[dict[str, object]] = []
        self._points: list[Point] | None = None

    @staticmethod
    def _point(point: Sequence[float]) -> Point:
        return float(point[0]), float(point[1])

    def _moveTo(self, point: Sequence[float]) -> None:
        if self._points is not None:
            self.contours.append({"closed": False, "points": self._points})
        self._points = [self._point(point)]

    def _lineTo(self, point: Sequence[float]) -> None:
        assert self._points is not None
        self._points.append(self._point(point))

    @staticmethod
    def _distance_to_line(point: Point, start: Point, end: Point) -> float:
        dx = end[0] - start[0]
        dy = end[1] - start[1]
        length = math.hypot(dx, dy)
        if length == 0:
            return math.hypot(point[0] - start[0], point[1] - start[1])
        return abs(dx * (start[1] - point[1]) - (start[0] - point[0]) * dy) / length

    def _flatten_quadratic(
        self, start: Point, control: Point, end: Point, depth: int = 0
    ) -> None:
        if depth >= 14 or self._distance_to_line(control, start, end) <= self.tolerance:
            assert self._points is not None
            self._points.append(end)
            return
        start_control = _midpoint(start, control)
        control_end = _midpoint(control, end)
        middle = _midpoint(start_control, control_end)
        self._flatten_quadratic(start, start_control, middle, depth + 1)
        self._flatten_quadratic(middle, control_end, end, depth + 1)

    def _qCurveToOne(self, control: Sequence[float], end: Sequence[float]) -> None:
        assert self._points
        self._flatten_quadratic(self._points[-1], self._point(control), self._point(end))

    def _flatten_cubic(
        self,
        start: Point,
        control_one: Point,
        control_two: Point,
        end: Point,
        depth: int = 0,
    ) -> None:
        flatness = max(
            self._distance_to_line(control_one, start, end),
            self._distance_to_line(control_two, start, end),
        )
        if depth >= 14 or flatness <= self.tolerance:
            assert self._points is not None
            self._points.append(end)
            return
        p01 = _midpoint(start, control_one)
        p12 = _midpoint(control_one, control_two)
        p23 = _midpoint(control_two, end)
        p012 = _midpoint(p01, p12)
        p123 = _midpoint(p12, p23)
        middle = _midpoint(p012, p123)
        self._flatten_cubic(start, p01, p012, middle, depth + 1)
        self._flatten_cubic(middle, p123, p23, end, depth + 1)

    def _curveToOne(
        self,
        control_one: Sequence[float],
        control_two: Sequence[float],
        end: Sequence[float],
    ) -> None:
        assert self._points
        self._flatten_cubic(
            self._points[-1],
            self._point(control_one),
            self._point(control_two),
            self._point(end),
        )

    def _closePath(self) -> None:
        assert self._points is not None
        if self._points and self._points[-1] != self._points[0]:
            self._points.append(self._points[0])
        self.contours.append({"closed": True, "points": self._points})
        self._points = None

    def _endPath(self) -> None:
        assert self._points is not None
        self.contours.append({"closed": False, "points": self._points})
        self._points = None


def _midpoint(first: Point, second: Point) -> Point:
    return (first[0] + second[0]) / 2.0, (first[1] + second[1]) / 2.0


def _flatten_glyph(font: TTFont, glyph_name: str) -> list[dict[str, object]]:
    glyph_set = font.getGlyphSet()
    pen = _FlattenPen(glyph_set)
    glyph_set[glyph_name].draw(pen)
    if pen._points is not None:
        pen.contours.append({"closed": False, "points": pen._points})
        pen._points = None
    return pen.contours


def _intentional_overlap_contours(
    font: TTFont, glyph_name: str, active: frozenset[str] = frozenset()
) -> list[bool]:
    """Return one overlap flag per decomposed contour in glyph drawing order."""

    if "glyf" not in font or glyph_name in active:
        return []
    glyph = font["glyf"][glyph_name]
    if glyph.isComposite():
        nested_active = active | {glyph_name}
        flags = []
        for component in glyph.components:
            flags.extend(_intentional_overlap_contours(font, component.glyphName, nested_active))
        return flags
    if glyph.numberOfContours <= 0:
        return []
    _, end_points, point_flags = glyph.getCoordinates(font["glyf"])
    starts = [0, *(end_point + 1 for end_point in end_points[:-1])]
    return [bool(point_flags[start] & flagOverlapSimple) for start in starts]


def _near(first: Point, second: Point, tolerance: float) -> bool:
    return math.hypot(first[0] - second[0], first[1] - second[1]) <= tolerance


def _cross(first: Point, second: Point, third: Point) -> float:
    return (second[0] - first[0]) * (third[1] - first[1]) - (
        second[1] - first[1]
    ) * (third[0] - first[0])


def _orientation(first: Point, second: Point, third: Point, tolerance: float) -> int:
    length = max(math.hypot(second[0] - first[0], second[1] - first[1]), 1.0)
    value = _cross(first, second, third)
    epsilon = tolerance * length
    if value > epsilon:
        return 1
    if value < -epsilon:
        return -1
    return 0


def _inside_segment(point: Point, start: Point, end: Point, tolerance: float) -> bool:
    if _orientation(start, end, point, tolerance) != 0:
        return False
    return (
        min(start[0], end[0]) - tolerance <= point[0] <= max(start[0], end[0]) + tolerance
        and min(start[1], end[1]) - tolerance <= point[1] <= max(start[1], end[1]) + tolerance
    )


def _segments_intersect(
    first_start: Point,
    first_end: Point,
    second_start: Point,
    second_end: Point,
    tolerance: float,
) -> bool:
    if (
        max(first_start[0], first_end[0]) + tolerance
        < min(second_start[0], second_end[0])
        or max(second_start[0], second_end[0]) + tolerance
        < min(first_start[0], first_end[0])
        or max(first_start[1], first_end[1]) + tolerance
        < min(second_start[1], second_end[1])
        or max(second_start[1], second_end[1]) + tolerance
        < min(first_start[1], first_end[1])
    ):
        return False

    # Repeated vertices are common in upstream outlines. Endpoint contact is
    # not treated as a crossing; proper crossings and interior T-junctions are.
    if any(
        _near(first, second, tolerance)
        for first in (first_start, first_end)
        for second in (second_start, second_end)
    ):
        return False

    orientations = (
        _orientation(first_start, first_end, second_start, tolerance),
        _orientation(first_start, first_end, second_end, tolerance),
        _orientation(second_start, second_end, first_start, tolerance),
        _orientation(second_start, second_end, first_end, tolerance),
    )
    if orientations[0] * orientations[1] < 0 and orientations[2] * orientations[3] < 0:
        return True
    return (
        (orientations[0] == 0 and _inside_segment(second_start, first_start, first_end, tolerance))
        or (orientations[1] == 0 and _inside_segment(second_end, first_start, first_end, tolerance))
        or (orientations[2] == 0 and _inside_segment(first_start, second_start, second_end, tolerance))
        or (orientations[3] == 0 and _inside_segment(first_end, second_start, second_end, tolerance))
    )


def _self_intersection(points: Sequence[Point], tolerance: float) -> tuple[int, int] | None:
    segments = [
        (points[index], points[index + 1])
        for index in range(len(points) - 1)
        if not _near(points[index], points[index + 1], tolerance / 100.0)
    ]
    count = len(segments)
    for first_index, first in enumerate(segments):
        for second_index in range(first_index + 1, count):
            if second_index == first_index + 1 or (first_index == 0 and second_index == count - 1):
                continue
            if _segments_intersect(*first, *segments[second_index], tolerance):
                return first_index, second_index
    return None


def contour_integrity_gate(
    faces: Mapping[str, Path],
    baseline_intersections: Mapping[str, set[str]] | None = None,
) -> dict:
    face_reports = {}
    offending = set()
    for style, font_path in faces.items():
        with TTFont(font_path) as font:
            tolerance = INTERSECTION_TOLERANCE_EM * float(font["head"].unitsPerEm)
            outlined_glyphs = 0
            contour_count = 0
            intentional_overlap_contours = 0
            intersection_contours = set()
            baseline_tolerated = []
            violations = []
            for glyph_name in font.getGlyphOrder():
                contours = _flatten_glyph(font, glyph_name)
                overlap_flags = _intentional_overlap_contours(font, glyph_name)
                if len(overlap_flags) != len(contours):
                    overlap_flags = [False] * len(contours)
                if contours:
                    outlined_glyphs += 1
                contour_count += len(contours)
                for contour_index, contour in enumerate(contours):
                    points = contour["points"]
                    assert isinstance(points, list)
                    if not contour["closed"]:
                        violations.append(f"{glyph_name} contour {contour_index}: open contour")
                        offending.add(glyph_name)
                        continue
                    if len(points) < 4:
                        violations.append(f"{glyph_name} contour {contour_index}: fewer than 3 edges")
                        offending.add(glyph_name)
                        continue
                    if any(not (math.isfinite(x) and math.isfinite(y)) for x, y in points):
                        violations.append(f"{glyph_name} contour {contour_index}: non-finite coordinate")
                        offending.add(glyph_name)
                        continue
                    if overlap_flags[contour_index]:
                        intentional_overlap_contours += 1
                        continue
                    crossing = _self_intersection(points, tolerance)
                    if crossing is not None:
                        contour_key = f"{glyph_name}:{contour_index}"
                        intersection_contours.add(contour_key)
                        detail = (
                            f"{glyph_name} contour {contour_index}: segments "
                            f"{crossing[0]}/{crossing[1]} self-intersect"
                        )
                        allowed = baseline_intersections and contour_key in baseline_intersections[style]
                        if allowed:
                            baseline_tolerated.append(detail)
                        else:
                            violations.append(detail)
                            offending.add(glyph_name)
            face_reports[style] = {
                "baseline_tolerated_intersections": baseline_tolerated,
                "contour_count": contour_count,
                "font": _relative(font_path),
                "glyph_count": outlined_glyphs,
                "intentional_overlap_contours": intentional_overlap_contours,
                "intersection_contours": sorted(intersection_contours),
                "intersection_tolerance_font_units": tolerance,
                "violations": violations,
            }
    violation_count = sum(len(report["violations"]) for report in face_reports.values())
    tolerated_count = sum(
        len(report["baseline_tolerated_intersections"]) for report in face_reports.values()
    )
    status = "PASS" if not violation_count else "FAIL"
    return _result(
        status,
        f"faces={len(face_reports)} defects={violation_count} "
        f"baseline_tolerated={tolerated_count} offending_glyphs={len(offending)}",
        {
            "faces": face_reports,
            "flatten_tolerance_font_units": FLATTEN_TOLERANCE,
            "offending_glyphs": sorted(offending),
        },
    )


def _scanline_fill_intervals(contours: Sequence[Mapping[str, object]], y: float) -> list[float]:
    events: list[tuple[float, int]] = []
    for contour in contours:
        points = contour["points"]
        assert isinstance(points, list)
        for start, end in zip(points, points[1:]):
            if start[1] <= y < end[1]:
                direction = 1
            elif end[1] <= y < start[1]:
                direction = -1
            else:
                continue
            fraction = (y - start[1]) / (end[1] - start[1])
            x = start[0] + fraction * (end[0] - start[0])
            events.append((x, direction))
    events.sort()

    grouped: list[tuple[float, int]] = []
    for x, direction in events:
        if grouped and abs(x - grouped[-1][0]) <= 1e-7:
            previous_x, previous_direction = grouped[-1]
            grouped[-1] = (previous_x, previous_direction + direction)
        else:
            grouped.append((x, direction))

    intervals = []
    winding = 0
    start_x = 0.0
    for x, direction in grouped:
        previous = winding
        winding += direction
        if previous == 0 and winding != 0:
            start_x = x
        elif previous != 0 and winding == 0 and x > start_x:
            intervals.append(x - start_x)
    return intervals


def _stem_profile(font_path: Path, maximum_width: float | None = None) -> dict:
    with TTFont(font_path) as font:
        upm = float(font["head"].unitsPerEm)
        x_height = getattr(font["OS/2"], "sxHeight", None)
        if x_height is None:
            raise GateInputError(f"{font_path.name}: OS/2.sxHeight is absent")
        measurement_y = STEM_SCANLINE_RATIO * float(x_height)
        specified_maximum = STEM_SPEC_LIMIT_RATIO * upm
        effective_maximum = specified_maximum if maximum_width is None else maximum_width
        glyph_order = set(font.getGlyphOrder())
        by_glyph = {}
        all_widths = []
        missing = []
        for glyph_name in STEM_GLYPHS:
            if glyph_name not in glyph_order:
                missing.append(glyph_name)
                continue
            intervals = _scanline_fill_intervals(
                _flatten_glyph(font, glyph_name), measurement_y
            )
            stems = [width for width in intervals if 0 < width < effective_maximum]
            by_glyph[glyph_name] = {
                "fill_intervals": intervals,
                "stem_widths": stems,
            }
            if not stems:
                missing.append(glyph_name)
            all_widths.extend(stems)
        mean = statistics.fmean(all_widths) if all_widths else None
        deviation = statistics.pstdev(all_widths) if all_widths else None
        coefficient = deviation / mean if mean else None
        return {
            "coefficient_of_variation": coefficient,
            "effective_max_stem_width": effective_maximum,
            "font": _relative(font_path),
            "glyphs": by_glyph,
            "mean": mean,
            "measurement_y": measurement_y,
            "missing_glyph_measurements": missing,
            "specified_max_stem_width": specified_maximum,
            "standard_deviation": deviation,
            "stem_count": len(all_widths),
            "units_per_em": upm,
            "x_height": x_height,
        }


def _baseline_stem_profiles(faces: Mapping[str, Path]) -> dict[str, dict]:
    profiles = {}
    for style, font_path in faces.items():
        profile = _stem_profile(font_path)
        if profile["coefficient_of_variation"] is None:
            # The literal table cutoff is 0.035 em, while real Inter stems are
            # about 0.09 em (Regular) and 0.15 em (Bold). A no-sample gate is
            # not a gate, so calibrate the smallest factor-of-ten correction
            # against the required identity ground truth and disclose it.
            relaxed = STEM_IDENTITY_LIMIT_RATIO * float(profile["units_per_em"])
            profile = _stem_profile(font_path, maximum_width=relaxed)
            profile["identity_calibration"] = {
                "applied": True,
                "reason": "literal 0.35*UPM/10 cutoff selected no identity stems",
            }
        else:
            profile["identity_calibration"] = {"applied": False}
        if profile["coefficient_of_variation"] is None:
            raise GateInputError(f"baseline {style} produced no measurable stems")
        if profile["missing_glyph_measurements"]:
            raise GateInputError(
                f"baseline {style} has no stem measurement for "
                + ", ".join(profile["missing_glyph_measurements"])
            )
        profiles[style] = profile
    return profiles


def stem_consistency_gate(
    faces: Mapping[str, Path], baseline_profiles: Mapping[str, Mapping[str, object]]
) -> dict:
    face_reports = {}
    failures = []
    for style, font_path in faces.items():
        baseline = baseline_profiles[style]
        profile = _stem_profile(font_path, float(baseline["effective_max_stem_width"]))
        coefficient = profile["coefficient_of_variation"]
        baseline_coefficient = float(baseline["coefficient_of_variation"])
        maximum = STEM_RELATIVE_LIMIT * baseline_coefficient
        passed = (
            coefficient is not None
            and not profile["missing_glyph_measurements"]
            and coefficient <= maximum + 1e-12
        )
        profile["baseline_coefficient_of_variation"] = baseline_coefficient
        profile["maximum_coefficient_of_variation"] = maximum
        profile["passed"] = passed
        profile["identity_calibration"] = baseline.get("identity_calibration")
        face_reports[style] = profile
        if not passed:
            failures.append(style)
    status = "PASS" if not failures else "FAIL"
    summary = "; ".join(
        f"{style}:cv={report['coefficient_of_variation']} "
        f"max={report['maximum_coefficient_of_variation']:.6f}"
        for style, report in face_reports.items()
    )
    if failures:
        summary += "; failed=" + ",".join(failures)
    return _result(status, summary, {"faces": face_reports})


def _read_ppm(path: Path) -> tuple[int, int, bytes]:
    data = path.read_bytes()
    position = 0

    def token() -> bytes:
        nonlocal position
        while position < len(data):
            if data[position] == ord("#"):
                newline = data.find(b"\n", position)
                position = len(data) if newline < 0 else newline + 1
            elif chr(data[position]).isspace():
                position += 1
            else:
                break
        start = position
        while position < len(data) and not chr(data[position]).isspace():
            position += 1
        if start == position:
            raise GateInputError(f"truncated PPM header: {path}")
        return data[start:position]

    if token() != b"P6":
        raise GateInputError(f"not a binary PPM: {path}")
    try:
        width = int(token())
        height = int(token())
        maximum = int(token())
    except ValueError as error:
        raise GateInputError(f"invalid PPM header: {path}") from error
    if maximum != 255 or width <= 0 or height <= 0:
        raise GateInputError(f"unsupported PPM dimensions/range in {path}")
    if position >= len(data) or not chr(data[position]).isspace():
        raise GateInputError(f"PPM header has no payload separator: {path}")
    position += 1
    pixels = data[position:]
    if len(pixels) != width * height * 3:
        raise GateInputError(
            f"PPM payload has {len(pixels)} bytes, expected {width * height * 3}: {path}"
        )
    return width, height, pixels


def _dark_stem_peaks(path: Path) -> dict:
    width, height, pixels = _read_ppm(path)
    columns = []
    for x in range(width):
        maximum_darkness = 0
        for y in range(height):
            index = (y * width + x) * 3
            darkness = 255 - min(pixels[index : index + 3])
            maximum_darkness = max(maximum_darkness, darkness)
        columns.append(maximum_darkness)
    global_maximum = max(columns, default=0)
    threshold = COVERAGE_PEAK_THRESHOLD * global_maximum
    peaks = []
    run = []
    for value in [*columns, 0]:
        if value >= threshold and value > 0:
            run.append(value)
        elif run:
            peaks.append(max(run))
            run = []
    return {
        "column_max_darkness": columns,
        "floor": min(peaks) if peaks else None,
        "global_max_darkness": global_maximum,
        "height": height,
        "peak_count": len(peaks),
        "peaks": peaks,
        "threshold": threshold,
        "width": width,
    }


def _coverage_profiles(faces: Mapping[str, Path]) -> dict[str, dict]:
    if not HARNESS_BINARY.is_file():
        raise GateInputError(
            f"font harness is missing: {HARNESS_BINARY}; build it before running gates"
        )
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    profiles = {}
    with tempfile.TemporaryDirectory(prefix="exposure-sans-gates-", dir=BUILD_DIR) as temporary:
        temporary_dir = Path(temporary)
        jobs = []
        for style, font_path in faces.items():
            for index, text in enumerate(COVERAGE_TEXTS):
                output = temporary_dir / f"{style.lower()}-{index}.ppm"
                jobs.append(
                    {
                        "font": str(font_path),
                        "out": str(output),
                        "padding_px": 4,
                        "polarity": "dark",
                        "size_px": COVERAGE_SIZE_PX,
                        "style": style,
                        "text": text,
                    }
                )
        batch = {
            "jobs": [
                {key: job[key] for key in ("font", "out", "padding_px", "polarity", "size_px", "text")}
                for job in jobs
            ]
        }
        batch_path = temporary_dir / "jobs.json"
        _write_json(batch_path, batch)
        completed = subprocess.run(
            [str(HARNESS_BINARY), "--batch", str(batch_path)],
            cwd=REPO_ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        if completed.returncode != 0:
            message = (completed.stderr or completed.stdout).strip()
            raise GateInputError(f"font_harness failed ({completed.returncode}): {message}")
        for style, font_path in faces.items():
            renders = {}
            for job in jobs:
                if job["style"] == style:
                    renders[str(job["text"])] = _dark_stem_peaks(Path(str(job["out"])))
            floors = [render["floor"] for render in renders.values() if render["floor"] is not None]
            profiles[style] = {
                "floor": min(floors) if len(floors) == len(renders) else None,
                "font": _relative(font_path),
                "peak_threshold_ratio": COVERAGE_PEAK_THRESHOLD,
                "renders": renders,
                "size_px": COVERAGE_SIZE_PX,
            }
    return profiles


def minimum_stem_coverage_gate(
    faces: Mapping[str, Path], baseline_profiles: Mapping[str, Mapping[str, object]]
) -> dict:
    candidate_profiles = _coverage_profiles(faces)
    failures = []
    for style, profile in candidate_profiles.items():
        floor = profile["floor"]
        baseline_floor = baseline_profiles[style]["floor"]
        minimum = COVERAGE_RELATIVE_LIMIT * float(baseline_floor)
        passed = floor is not None and floor + 1e-12 >= minimum
        profile["baseline_floor"] = baseline_floor
        profile["minimum_floor"] = minimum
        profile["passed"] = passed
        if not passed:
            failures.append(style)
    status = "PASS" if not failures else "FAIL"
    summary = "; ".join(
        f"{style}:floor={profile['floor']} min={profile['minimum_floor']:.2f}"
        for style, profile in candidate_profiles.items()
    )
    if failures:
        summary += "; failed=" + ",".join(failures)
    return _result(status, summary, {"faces": candidate_profiles})


def attribution_gate(faces: Mapping[str, Path]) -> dict:
    reports = [name_table_report(path) for path in faces.values()]
    output = io.StringIO()
    try:
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            enforce_attribution(reports)
    except SystemExit as error:
        return _result(
            "FAIL",
            f"faces={len(reports)} failed={sum(not report['attribution_ok'] for report in reports)}",
            {"faces": reports, "enforcement": str(error)},
        )
    return _result("PASS", f"faces={len(reports)} all credited", {"faces": reports})


def _fontbakery_face(font_path: Path, output_path: Path) -> dict:
    executable = Path(sys.executable).parent / "fontbakery"
    command = [str(executable), "check-universal", str(font_path), "--loglevel", "WARN"]
    try:
        completed = subprocess.run(
            command,
            cwd=REPO_ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
    except OSError as error:
        return {
            "command": command,
            "error": str(error),
            "failed_checks": [],
            "fail_results": 0,
            "font": _relative(font_path),
            "passed": False,
        }
    output = completed.stdout or ""
    output_path.write_text(output, encoding="utf-8")
    current_check = None
    failed_checks = []
    for line in output.splitlines():
        if line.startswith(" >> "):
            current_check = line[4:].strip()
        elif re.fullmatch(r"\s*Result:\s*FAIL\s*", line):
            failed_checks.append(current_check or "unknown-check")
    result_count = len(re.findall(r"^\s*Result:\s*FAIL\s*$", output, flags=re.MULTILINE))
    summary_counts = [
        int(value) for value in re.findall(r"^\s*FAIL:\s*(\d+)\s*$", output, flags=re.MULTILINE)
    ]
    fail_count = max([result_count, *summary_counts], default=0)
    passed = completed.returncode == 0 and fail_count == 0
    return {
        "command": command,
        "exit_code": completed.returncode,
        "failed_checks": failed_checks,
        "fail_results": fail_count,
        "font": _relative(font_path),
        "output": _relative(output_path),
        "passed": passed,
    }


def fontbakery_gate(faces: Mapping[str, Path], candidate_dir: Path) -> dict:
    reports = {
        style: _fontbakery_face(
            font_path, candidate_dir / f"fontbakery-{style.lower()}.txt"
        )
        for style, font_path in faces.items()
    }
    failures = [style for style, report in reports.items() if not report["passed"]]
    status = "PASS" if not failures else "FAIL"
    summary = f"faces={len(reports)} failed={len(failures)}"
    if failures:
        summary += "; " + ",".join(failures)
    return _result(status, summary, {"faces": reports})


def _tabular_data(report: Mapping[str, object]) -> dict:
    return {
        "glyph_widths": report["glyph_widths"],
        "pairs": report["pairs"],
    }


def _numeric_differences(candidate: object, baseline: object, path: str = "") -> list[dict]:
    differences = []
    if isinstance(candidate, dict) and isinstance(baseline, dict):
        if set(candidate) != set(baseline):
            differences.append(
                {
                    "path": path or "$",
                    "candidate_keys": sorted(candidate),
                    "baseline_keys": sorted(baseline),
                }
            )
            return differences
        for key in candidate:
            differences.extend(
                _numeric_differences(candidate[key], baseline[key], f"{path}.{key}" if path else key)
            )
        return differences
    if isinstance(candidate, list) and isinstance(baseline, list):
        if len(candidate) != len(baseline):
            return [{"path": path, "candidate_length": len(candidate), "baseline_length": len(baseline)}]
        for index, (candidate_value, baseline_value) in enumerate(zip(candidate, baseline)):
            differences.extend(
                _numeric_differences(candidate_value, baseline_value, f"{path}[{index}]")
            )
        return differences
    if candidate != baseline:
        entry = {"path": path, "candidate": candidate, "baseline": baseline}
        if isinstance(candidate, (int, float)) and isinstance(baseline, (int, float)):
            entry["shift"] = candidate - baseline
        differences.append(entry)
    return differences


def _tabular_pair_reports(font_path: Path, pairs: list[list[str]]) -> list[dict]:
    reports = []
    for before, after in pairs:
        digit_slots = max(
            sum(character in "0123456789" for character in before),
            sum(character in "0123456789" for character in after),
        )
        normalized = []
        for value in (before, after):
            missing_slots = digit_slots - sum(
                character in "0123456789" for character in value
            )
            normalized.append("0" * missing_slots + value)
        widths = [
            shape_width(font_path, value, {"tnum": 1}) for value in normalized
        ]
        difference = widths[1] - widths[0]
        reports.append(
            {
                "after": after,
                "before": before,
                "digit_slots": digit_slots,
                "normalized_inputs": normalized,
                "tnum_widths": widths,
                "within_pair_difference": difference,
                "zero_within_pair_difference": difference == 0,
            }
        )
    return reports


def tabular_stability_gate(
    faces: Mapping[str, Path],
    baseline_reports: Mapping[str, Mapping[str, object]],
    pairs: list[list[str]],
) -> dict:
    face_reports = {}
    failures = []
    for style, font_path in faces.items():
        candidate = tabular_report(font_path, pairs)
        baseline_differences = _numeric_differences(
            _tabular_data(candidate), _tabular_data(baseline_reports[style])
        )
        pair_reports = _tabular_pair_reports(font_path, pairs)
        within_pair_mismatches = [
            report for report in pair_reports if not report["zero_within_pair_difference"]
        ]
        face_reports[style] = {
            "baseline_differences": baseline_differences,
            "baseline_drift_count": len(baseline_differences),
            "font": _relative(font_path),
            "pairs": pair_reports,
            "report": candidate,
            "within_pair_mismatches": within_pair_mismatches,
            "zero_within_pair_difference": not within_pair_mismatches,
        }
        if within_pair_mismatches:
            failures.append(style)
    status = "PASS" if not failures else "FAIL"
    mismatch_count = sum(
        len(report["within_pair_mismatches"]) for report in face_reports.values()
    )
    baseline_drift_count = sum(
        report["baseline_drift_count"] for report in face_reports.values()
    )
    return _result(
        status,
        (
            f"faces={len(face_reports)} within_pair_mismatches={mismatch_count} "
            f"baseline_differences={baseline_drift_count} (informational)"
        ),
        {"faces": face_reports, "test_pairs": pairs},
    )


def coverage_gate(faces: Mapping[str, Path]) -> dict:
    with TTFont(BASE_VARIABLE_FONT) as reference:
        reference_glyphs = set(reference.getGlyphOrder())
    face_reports = {}
    failures = []
    for style, font_path in faces.items():
        helper_report = glyph_coverage_report(font_path, BASE_VARIABLE_FONT)
        with TTFont(font_path) as font:
            glyphs = set(font.getGlyphOrder())
        missing = sorted(reference_glyphs - glyphs)
        extra = sorted(glyphs - reference_glyphs)
        face_reports[style] = {
            "exact_glyph_set": not missing and not extra,
            "extra_count": len(extra),
            "extra_glyphs": extra,
            "font": _relative(font_path),
            "glyph_count": len(glyphs),
            "helper_cmap_report": helper_report,
            "missing_count": len(missing),
            "missing_glyphs": missing,
            "reference_glyph_count": len(reference_glyphs),
        }
        if missing or extra or helper_report["missing_count"] or helper_report["extra_count"]:
            failures.append(style)
    status = "PASS" if not failures else "FAIL"
    return _result(
        status,
        f"reference_glyphs={len(reference_glyphs)} failed_faces={len(failures)}",
        {"faces": face_reports, "reference": _relative(BASE_VARIABLE_FONT)},
    )


def _metric_values(report: Mapping[str, object], include_x_height: bool = True) -> dict:
    keys = METRIC_KEYS if include_x_height else tuple(key for key in METRIC_KEYS if key != "sxHeight")
    return {key: report.get(key) for key in keys}


def _find_scale(report: object) -> float:
    if isinstance(report, dict):
        direct = report.get("s")
        if isinstance(direct, (int, float)) and not isinstance(direct, bool):
            return float(direct)
        weights = report.get("weights")
        if isinstance(weights, dict):
            scales = []
            for weight in ("400", "700"):
                weight_report = weights.get(weight)
                value = weight_report.get("s") if isinstance(weight_report, dict) else None
                if value is None:
                    # x_height knob not applied (e.g. aperture-only candidate):
                    # identity scale — sxHeight must match the baseline exactly.
                    scales.append(1.0)
                    continue
                if not isinstance(value, (int, float)) or isinstance(value, bool):
                    raise GateInputError(
                        f"build-report.json weights.{weight}.s is not numeric"
                    )
                scales.append(float(value))
            if not math.isclose(scales[0], scales[1], rel_tol=0.0, abs_tol=1e-12):
                raise GateInputError(
                    f"build-report.json weight scales disagree: {scales[0]} vs {scales[1]}"
                )
            return scales[0]
        preferred_paths = (
            ("x_height", "s"),
            ("transforms", "x_height", "s"),
            ("measurements", "x_height", "s"),
        )
        for keys in preferred_paths:
            value: object = report
            for key in keys:
                if not isinstance(value, dict) or key not in value:
                    break
                value = value[key]
            else:
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    return float(value)
    raise GateInputError("build-report.json is present but contains no numeric x-height scale s")


def vertical_metrics_gate(
    candidate_dir: Path,
    faces: Mapping[str, Path],
    baseline_reports: Mapping[str, Mapping[str, object]],
) -> dict:
    reports = {style: metric_snapshot(path) for style, path in faces.items()}
    report_path = candidate_dir / "build-report.json"
    if report_path.is_file():
        build_report = json.loads(report_path.read_text(encoding="utf-8"))
        scale = _find_scale(build_report)
        source = _relative(report_path)
        inferred = False
        expected_x_height = round(scale * 1118)
    else:
        first_report = reports[next(iter(FACE_FILENAMES))]
        observed = first_report.get("sxHeight")
        if not isinstance(observed, int):
            raise GateInputError("cannot infer s because OS/2.sxHeight is absent")
        scale = observed / 1118.0
        source = "inferred from candidate OS/2.sxHeight"
        inferred = True
        expected_x_height = observed

    face_reports = {}
    failures = []
    for style, report in reports.items():
        baseline = baseline_reports[style]
        differences = _numeric_differences(
            _metric_values(report, include_x_height=False),
            _metric_values(baseline, include_x_height=False),
        )
        observed_x_height = report.get("sxHeight")
        x_height_matches = observed_x_height == expected_x_height
        passed = not differences and x_height_matches
        face_reports[style] = {
            "baseline": baseline,
            "candidate": report,
            "non_x_height_differences": differences,
            "observed_sxHeight": observed_x_height,
            "passed": passed,
            "sxHeight_matches": x_height_matches,
        }
        if not passed:
            failures.append(style)
    status = "PASS" if not failures else "FAIL"
    return _result(
        status,
        f"s={scale:.9g} expected_sxHeight={expected_x_height} failed_faces={len(failures)}",
        {
            "expected_sxHeight": expected_x_height,
            "faces": face_reports,
            "s": scale,
            "s_inferred": inferred,
            "s_source": source,
        },
    )


def _baseline_context(faces: Mapping[str, Path], pairs: list[list[str]]) -> dict:
    contour_scan = contour_integrity_gate(faces)
    return {
        "contours": {
            style: set(report["intersection_contours"])
            for style, report in contour_scan["measurements"]["faces"].items()
        },
        "coverage": _coverage_profiles(faces),
        "metrics": {style: metric_snapshot(path) for style, path in faces.items()},
        "stems": _baseline_stem_profiles(faces),
        "tabular": {style: tabular_report(path, pairs) for style, path in faces.items()},
    }


def _run_candidate(
    candidate_dir: Path,
    baseline_id: str,
    baseline: Mapping[str, object],
    pairs: list[list[str]],
    run_fontbakery: bool,
) -> dict:
    faces = _candidate_faces(candidate_dir)
    gates = {
        "attribution": _guard("attribution", lambda: attribution_gate(faces)),
        "fontbakery": _guard(
            "fontbakery",
            lambda: fontbakery_gate(faces, candidate_dir)
            if run_fontbakery
            else _skipped("freeze-time"),
        ),
        "interpolation": _skipped("deferred"),
        "contour_integrity": _guard(
            "contour_integrity", lambda: contour_integrity_gate(faces, baseline["contours"])
        ),
        "stem_consistency": _guard(
            "stem_consistency",
            lambda: stem_consistency_gate(faces, baseline["stems"]),
        ),
        "minimum_stem_coverage_12px": _guard(
            "minimum_stem_coverage_12px",
            lambda: minimum_stem_coverage_gate(faces, baseline["coverage"]),
        ),
        "tabular_stability": _guard(
            "tabular_stability",
            lambda: tabular_stability_gate(faces, baseline["tabular"], pairs),
        ),
        "coverage": _guard("coverage", lambda: coverage_gate(faces)),
        "vertical_metrics": _guard(
            "vertical_metrics",
            lambda: vertical_metrics_gate(candidate_dir, faces, baseline["metrics"]),
        ),
    }
    failed = [name for name in GATE_ORDER if gates[name]["status"] == "FAIL"]
    skipped = [name for name in GATE_ORDER if gates[name]["status"] == "SKIPPED"]
    payload = {
        "baseline_id": baseline_id,
        "candidate_id": candidate_dir.name,
        "failed_gates": failed,
        "faces": {style: _relative(path) for style, path in faces.items()},
        "gates": gates,
        "passed": not failed,
        "skipped_gates": skipped,
    }
    _write_json(candidate_dir / "gates.json", payload)
    return payload


def _print_table(reports: Sequence[Mapping[str, object]]) -> None:
    abbreviations = {
        "attribution": "ATTR",
        "fontbakery": "FB",
        "interpolation": "INTERP",
        "contour_integrity": "CONTOUR",
        "stem_consistency": "STEMS",
        "minimum_stem_coverage_12px": "COV12",
        "tabular_stability": "TAB",
        "coverage": "GLYPHS",
        "vertical_metrics": "METRICS",
    }
    widths = {name: max(len(abbreviations[name]), 7) for name in GATE_ORDER}
    candidate_width = max(9, *(len(str(report["candidate_id"])) for report in reports))
    header = ["CANDIDATE".ljust(candidate_width)] + [
        abbreviations[name].ljust(widths[name]) for name in GATE_ORDER
    ] + ["OVERALL"]
    print("  ".join(header))
    for report in reports:
        gates = report["gates"]
        row = [str(report["candidate_id"]).ljust(candidate_width)]
        row.extend(str(gates[name]["status"]).ljust(widths[name]) for name in GATE_ORDER)
        row.append("PASS" if report["passed"] else "FAIL")
        print("  ".join(row))
    for report in reports:
        if report["failed_gates"]:
            print(f"{report['candidate_id']}: failed {', '.join(report['failed_gates'])}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run Exposure Sans candidate hard gates before tournament judgment."
    )
    parser.add_argument("--candidates", required=True, help="candidate id/glob, or comma-separated ids/globs")
    parser.add_argument("--baseline-id", required=True)
    parser.add_argument(
        "--fontbakery",
        action="store_true",
        help="run the freeze-time FontBakery universal profile",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    try:
        candidate_dirs = _resolve_candidates(args.candidates)
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", args.baseline_id):
            raise GateInputError("--baseline-id is not a valid candidate id")
        baseline_dir = (CANDIDATES_DIR / args.baseline_id).resolve()
        if baseline_dir.parent != CANDIDATES_DIR.resolve() or not baseline_dir.is_dir():
            raise GateInputError(f"baseline candidate does not exist: {args.baseline_id}")
        if not CONFIG_PATH.is_file():
            raise GateInputError(f"build config does not exist: {CONFIG_PATH}")
        if not BASE_VARIABLE_FONT.is_file():
            raise GateInputError(f"base variable font does not exist: {BASE_VARIABLE_FONT}")
        config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        pairs = config.get("tabular_test_pairs")
        if not isinstance(pairs, list) or any(
            not isinstance(pair, list)
            or len(pair) != 2
            or any(not isinstance(value, str) for value in pair)
            for pair in pairs
        ):
            raise GateInputError("build-config.json tabular_test_pairs must be string pairs")
        baseline_faces = _candidate_faces(baseline_dir)
        baseline = _baseline_context(baseline_faces, pairs)
    except (GateInputError, OSError, json.JSONDecodeError) as error:
        print(f"Exposure Sans gates failed to start: {error}", file=sys.stderr)
        raise SystemExit(2)

    reports = [
        _run_candidate(candidate_dir, args.baseline_id, baseline, pairs, args.fontbakery)
        for candidate_dir in candidate_dirs
    ]
    _print_table(reports)
    if any(not report["passed"] for report in reports):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
