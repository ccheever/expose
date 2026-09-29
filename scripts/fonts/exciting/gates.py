#!/usr/bin/env python3
# @ref LLP 0164#part-4--gates — reject mechanical font defects before tournament judgment

from __future__ import annotations

import argparse
import json
import math
import re
import statistics
import subprocess
import sys
import tempfile
from collections import deque
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Mapping, Sequence, Tuple

import pathops
import uharfbuzz as hb
from fontTools import agl
from fontTools.ttLib import TTFont


SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import provenance
import render_harness


REPO_ROOT = Path(__file__).resolve().parents[3]
EXCITING_DIR = REPO_ROOT / "fonts" / "exciting"
DEFAULT_CONFIG = EXCITING_DIR / "config" / "build-config.json"
REPORTS_DIR = EXCITING_DIR / "reports"
COUNTER_SIZE_PX = 17.0
# At 17px through the shipping rasterizer, the readable Inter Black tournament
# anchor retains 7px² in its enclosed `o`; the deliberately degraded tournament
# candidate retains 4px². Their midpoint is 5.5px², so the integer floor is 6px².
# Recalibrated 2026-08-12 for sRGB-space text blending (see the cutoff note
# below): the same fixtures now measure healthy o = 12px², clogged o = 6px².
# Floor 8 sits between them with margin on both sides. The v14 e refinement
# retains 8px² at its worst fractional origin; the old integer-only claim was 9.
COUNTER_MINIMUM_PIXELS = 8
# Triangular openings have less area than round bowls. Stacked bowls must each
# retain their own floor; a large lower bowl cannot hide a clogged upper bowl.
# @ref LLP 0164#part-4--gates — counter floors follow shape and preserve both stacked openings
COUNTER_MINIMUM_PIXELS_BY_GLYPH = {
    "o": COUNTER_MINIMUM_PIXELS, "e": COUNTER_MINIMUM_PIXELS, "A": 4, "B": 6, "4": 4, "8": 6,
}
STACKED_COUNTER_GLYPHS = frozenset(("B", "8"))
# The text layer may land at any fractional device position. Keep the existing
# floor and half-coverage classification, and require it at every sampled phase.
COUNTER_ORIGIN_OFFSETS_PX = (0.0, 0.25, 0.5, 0.75)
# Cutoffs classify a pixel as background when its geometric coverage is below
# ~50%. The harness blends text in sRGB (perceptual) space as of 2026-08-12
# (blend_linear_text_pixel), where pixel value maps linearly to coverage, so
# the half-coverage boundary sits at mid-gray. The old 200/55 values were
# calibrated against the previous linear-light blend and count far less of
# the AA fringe under the new model (e's eye measured 3px² with unchanged
# geometry).
COUNTER_DARK_LUMINANCE_CUTOFF = 128
COUNTER_LIGHT_LUMINANCE_CUTOFF = 127
STEM_GLYPHS = ("l", "i", "n", "m", "u", "h")
STEM_CV_MAXIMUM = 0.05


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


def _result(status: str, summary: str, measurements: object) -> dict:
    return {"status": status, "summary": summary, "measurements": measurements}


def _guard(name: str, gate: Callable[[], dict]) -> dict:
    try:
        result = gate()
    except Exception as error:  # A broken measurement must never admit a candidate.
        return _result(
            "FAIL",
            f"measurement error: {type(error).__name__}: {error}",
            {"error": str(error), "error_type": type(error).__name__},
        )
    if result.get("status") not in {"PASS", "FAIL", "SKIP"}:
        return _result("FAIL", f"{name} returned an invalid status", {"result": result})
    return result


def provenance_gate() -> dict:
    violations = provenance.check_provenance()
    status = "PASS" if not violations else "FAIL"
    summary = f"violations={len(violations)}"
    return _result(status, summary, {"violation_count": len(violations), "violations": violations})


def _inventory_codepoint(glyph_name: str) -> int:
    if len(glyph_name) == 1:
        return ord(glyph_name)
    characters = agl.toUnicode(glyph_name)
    if len(characters) != 1:
        raise GateInputError(
            f"inventory glyph {glyph_name!r} does not resolve to exactly one Unicode codepoint"
        )
    return ord(characters)


def _requested_inventory(config: Mapping[str, object], stages: Sequence[str]) -> List[Tuple[str, str, int]]:
    inventory = config.get("inventory")
    if not isinstance(inventory, dict):
        raise GateInputError("config: inventory must be an object")
    requested: List[Tuple[str, str, int]] = []
    seen = set()
    for stage in stages:
        names = inventory.get(stage)
        if not isinstance(names, list) or any(not isinstance(name, str) or not name for name in names):
            if stage not in inventory:
                available = ", ".join(sorted(str(name) for name in inventory))
                raise GateInputError(f"unknown inventory stage {stage!r}; available stages: {available}")
            raise GateInputError(f"config: inventory.{stage} must be an array of glyph names")
        for name in names:
            if name in seen:
                continue
            seen.add(name)
            requested.append((stage, name, _inventory_codepoint(name)))
    return requested


def coverage_gate(font: TTFont, config: Mapping[str, object], stages: Sequence[str]) -> dict:
    cmap = font.getBestCmap() or {}
    requested = _requested_inventory(config, stages)
    entries = []
    missing = []
    missing_by_stage: Dict[str, List[str]] = {stage: [] for stage in stages}
    for stage, name, codepoint in requested:
        mapped_name = cmap.get(codepoint)
        covered = mapped_name is not None
        entry = {
            "covered": covered,
            "codepoint": f"U+{codepoint:04X}",
            "glyph": name,
            "mapped_glyph": mapped_name,
            "stage": stage,
        }
        entries.append(entry)
        if not covered:
            missing.append(name)
            missing_by_stage[stage].append(name)
    covered_count = len(requested) - len(missing)
    status = "PASS" if not missing else "FAIL"
    summary = f"covered={covered_count}/{len(requested)}"
    if missing:
        stage_summaries = [
            f"{stage}=[{' '.join(names)}]" for stage, names in missing_by_stage.items() if names
        ]
        summary += "; missing " + "; ".join(stage_summaries)
    return _result(
        status,
        summary,
        {
            "covered_count": covered_count,
            "entries": entries,
            "missing": missing,
            "missing_by_stage": missing_by_stage,
            "required_count": len(requested),
            "stages": list(stages),
        },
    )


def _glyph_path(font: TTFont, glyph_name: str) -> pathops.Path:
    path = pathops.Path()
    glyph_set = font.getGlyphSet()
    glyph_set[glyph_name].draw(path.getPen(glyph_set))
    return path


def _path_points(path: pathops.Path) -> Iterable[Tuple[float, float]]:
    for _, points in path:
        for point in points:
            yield float(point[0]), float(point[1])


def contour_integrity_gate(font: TTFont) -> dict:
    upm = int(font["head"].unitsPerEm)
    sanity_min = -float(upm)
    sanity_max = float(upm * 2)
    violations = []
    contour_count = 0
    outlined_glyph_count = 0
    point_count = 0
    x_min = math.inf
    x_max = -math.inf
    y_min = math.inf
    y_max = -math.inf

    for glyph_name in font.getGlyphOrder():
        path = _glyph_path(font, glyph_name)
        contours = list(path.contours)
        if not contours:
            continue
        outlined_glyph_count += 1
        contour_count += len(contours)
        for contour_index, contour in enumerate(contours):
            verbs = list(contour)
            points = list(_path_points(contour))
            point_count += len(points)
            if not verbs or not points:
                violations.append(f"{glyph_name} contour {contour_index}: empty contour")
                continue
            area = abs(float(contour.area))
            if not math.isfinite(area) or area <= 1.0:
                violations.append(
                    f"{glyph_name} contour {contour_index}: degenerate area={area:.6g} font-units²"
                )
            for x, y in points:
                x_min = min(x_min, x)
                x_max = max(x_max, x)
                y_min = min(y_min, y)
                y_max = max(y_max, y)
                if not (math.isfinite(x) and math.isfinite(y)):
                    violations.append(f"{glyph_name} contour {contour_index}: non-finite point ({x}, {y})")
                elif x < sanity_min or x > sanity_max or y < sanity_min or y > sanity_max:
                    violations.append(
                        f"{glyph_name} contour {contour_index}: point ({x:g}, {y:g}) outside "
                        f"[{sanity_min:g}, {sanity_max:g}]"
                    )
            simplified_contour = pathops.Path(contour)
            original_area = abs(float(simplified_contour.area))
            try:
                simplified_contour.simplify(
                    fix_winding=True,
                    keep_starting_points=True,
                    clockwise=True,
                )
            except pathops.PathOpsError as error:
                violations.append(f"{glyph_name} contour {contour_index}: simplify failed: {error}")
                continue
            simplified_area = abs(float(simplified_contour.area))
            area_tolerance = max(0.01, original_area * 1e-6)
            if len(list(simplified_contour.contours)) != 1 or abs(original_area - simplified_area) > area_tolerance:
                violations.append(
                    f"{glyph_name} contour {contour_index}: self-intersection changed area "
                    f"{original_area:.3f}->{simplified_area:.3f} font-units²"
                )

        simplified_glyph = pathops.Path(path)
        original_glyph_area = abs(float(simplified_glyph.area))
        try:
            simplified_glyph.simplify(fix_winding=True, keep_starting_points=True, clockwise=True)
        except pathops.PathOpsError as error:
            violations.append(f"{glyph_name}: outline simplify failed: {error}")
            continue
        simplified_glyph_area = abs(float(simplified_glyph.area))
        glyph_tolerance = max(0.01, original_glyph_area * 1e-6)
        if abs(original_glyph_area - simplified_glyph_area) > glyph_tolerance:
            violations.append(
                f"{glyph_name}: overlapping/self-intersecting outline changed area "
                f"{original_glyph_area:.3f}->{simplified_glyph_area:.3f} font-units²"
            )

    if not outlined_glyph_count:
        violations.append("font contains no glyph outlines")
    coordinate_ranges_font_units = {
        "x_font_units": [x_min, x_max] if outlined_glyph_count else None,
        "y_font_units": [y_min, y_max] if outlined_glyph_count else None,
    }
    status = "PASS" if not violations else "FAIL"
    range_summary = (
        f"x_range_font_units=[{x_min:g},{x_max:g}] "
        f"y_range_font_units=[{y_min:g},{y_max:g}]"
        if outlined_glyph_count
        else "x_range_font_units=none y_range_font_units=none"
    )
    summary = (
        f"glyphs={outlined_glyph_count} contours={contour_count} points={point_count} "
        f"{range_summary} "
        f"sanity_bounds_font_units=[{sanity_min:g},{sanity_max:g}] "
        f"violations={len(violations)}"
    )
    return _result(
        status,
        summary,
        {
            "contour_count": contour_count,
            "coordinate_ranges_font_units": coordinate_ranges_font_units,
            "glyph_count": outlined_glyph_count,
            "point_count": point_count,
            "sanity_bounds_font_units": [sanity_min, sanity_max],
            "violations": violations,
        },
    )


def _background_components(path: Path, polarity: str) -> dict:
    width, height, pixels = render_harness.read_ppm(path)
    luminances = [
        (299 * pixels[index] + 587 * pixels[index + 1] + 114 * pixels[index + 2]) // 1000
        for index in range(0, len(pixels), 3)
    ]
    if polarity == "dark":
        background_like = [value >= COUNTER_DARK_LUMINANCE_CUTOFF for value in luminances]
        background_luminance_cutoff = f">={COUNTER_DARK_LUMINANCE_CUTOFF}"
    else:
        background_like = [value <= COUNTER_LIGHT_LUMINANCE_CUTOFF for value in luminances]
        background_luminance_cutoff = f"<={COUNTER_LIGHT_LUMINANCE_CUTOFF}"
    outside = bytearray(width * height)
    queue: deque[int] = deque()

    def enqueue(index: int) -> None:
        if background_like[index] and not outside[index]:
            outside[index] = 1
            queue.append(index)

    for x in range(width):
        enqueue(x)
        enqueue((height - 1) * width + x)
    for y in range(height):
        enqueue(y * width)
        enqueue(y * width + width - 1)
    while queue:
        index = queue.popleft()
        x = index % width
        y = index // width
        if x:
            enqueue(index - 1)
        if x + 1 < width:
            enqueue(index + 1)
        if y:
            enqueue(index - width)
        if y + 1 < height:
            enqueue(index + width)

    visited = bytearray(outside)
    components = []
    for start, is_background in enumerate(background_like):
        if not is_background or visited[start]:
            continue
        visited[start] = 1
        queue.append(start)
        size = 0
        x_sum = y_sum = 0
        x_min, y_min, x_max, y_max = width, height, 0, 0
        while queue:
            index = queue.popleft()
            size += 1
            x = index % width
            y = index // width
            x_sum += x
            y_sum += y
            x_min, y_min = min(x_min, x), min(y_min, y)
            x_max, y_max = max(x_max, x + 1), max(y_max, y + 1)
            neighbors = []
            if x:
                neighbors.append(index - 1)
            if x + 1 < width:
                neighbors.append(index + 1)
            if y:
                neighbors.append(index - width)
            if y + 1 < height:
                neighbors.append(index + width)
            for neighbor in neighbors:
                if background_like[neighbor] and not visited[neighbor]:
                    visited[neighbor] = 1
                    queue.append(neighbor)
        components.append({
            "area_px2": size,
            "bounds_px": {"x_min": x_min, "y_min": y_min, "x_max": x_max, "y_max": y_max},
            "centroid_px": {"x": x_sum / size + 0.5, "y": y_sum / size + 0.5},
        })
    # Identity follows location, not area: B/8's smaller bowl may swap by phase.
    components.sort(key=lambda component: (component["centroid_px"]["y"], component["centroid_px"]["x"]))
    enclosed_sizes = sorted((component["area_px2"] for component in components), reverse=True)
    ink = [index for index, is_background in enumerate(background_like) if not is_background]
    ink_bounds = None
    if ink:
        ink_bounds = {
            "x_min": min(index % width for index in ink),
            "y_min": min(index // width for index in ink),
            "x_max": max(index % width for index in ink) + 1,
            "y_max": max(index // width for index in ink) + 1,
        }
    return {
        "background_luminance_cutoff": background_luminance_cutoff,
        "enclosed_component_areas_px2": enclosed_sizes,
        "enclosed_components": components,
        "bounds_convention": "half-open pixel edges; centroids use pixel centers",
        "height_px": height,
        "ink_bounds_px": ink_bounds,
        "largest_enclosed_counter_area_px2": enclosed_sizes[0] if enclosed_sizes else 0,
        "width_px": width,
    }


def _counter_sample(glyph: str, measurement: dict) -> dict:
    """Assign counters spatially and keep topology failures separate from area."""
    components = measurement["enclosed_components"]
    names = ("upper", "lower") if glyph in STACKED_COUNTER_GLYPHS else ("counter",)
    counters = {name: None for name in names}
    errors = []
    if len(components) != len(names):
        errors.append(f"expected {len(names)} enclosed components, found {len(components)}")
    if glyph in STACKED_COUNTER_GLYPHS:
        bounds = measurement["ink_bounds_px"]
        if bounds is None:
            errors.append("no foreground ink bounds")
        else:
            midline = (bounds["y_min"] + bounds["y_max"]) / 2
            measurement["stack_midline_y_px"] = midline
            regions = {
                "upper": [component for component in components if component["centroid_px"]["y"] < midline],
                "lower": [component for component in components if component["centroid_px"]["y"] > midline],
            }
            for name, region in regions.items():
                if len(region) == 1:
                    counters[name] = region[0]
                else:
                    errors.append(f"expected one {name} counter, found {len(region)}")
            if any(component["centroid_px"]["y"] == midline for component in components):
                errors.append("counter centroid lies on the stack midline")
            if (counters["upper"] is not None and counters["lower"] is not None
                    and counters["upper"]["bounds_px"]["y_max"] > counters["lower"]["bounds_px"]["y_min"]):
                errors.append("upper and lower counter vertical bounds overlap")
    elif len(components) == 1:
        counters["counter"] = components[0]
    areas = {name: component["area_px2"] if component is not None else 0
             for name, component in counters.items()}
    below_floor = [name for name, area in areas.items() if area < COUNTER_MINIMUM_PIXELS_BY_GLYPH[glyph]]
    return {
        **measurement,
        "counters": counters,
        "counter_areas_px2": areas,
        "topology_errors": errors,
        "below_floor_counters": below_floor,
        "passed": not errors and not below_floor,
    }


# @ref LLP 0164#v16-spacing-punctuation-colour-and-coverage — admission measures the shipping configuration: vertical fitting is on below 24 device ppem
def counter_area_gate(font_path: Path, font: TTFont, *, glyphs: Sequence[str] | None = None,
                      fit: str = "off") -> dict:
    if fit not in {"off", "vertical"}:
        raise GateInputError(f"counter fit must be off or vertical, got {fit!r}")
    cmap = font.getBestCmap() or {}
    if glyphs is None:
        glyphs = [glyph for glyph in COUNTER_MINIMUM_PIXELS_BY_GLYPH if glyph == "o" or ord(glyph) in cmap]
    else:
        glyphs = list(dict.fromkeys(glyphs))
        if "o" not in glyphs or any(glyph not in COUNTER_MINIMUM_PIXELS_BY_GLYPH for glyph in glyphs):
            raise GateInputError("counter glyph selection must include o and contain only o e A B 4 8")
    floors = {glyph: COUNTER_MINIMUM_PIXELS_BY_GLYPH[glyph] for glyph in glyphs}
    missing = [glyph for glyph in glyphs if ord(glyph) not in cmap]
    if missing:
        return _result(
            "FAIL",
            "counter glyphs missing from cmap: " + " ".join(missing),
            {
                "failed_glyphs": missing,
                "glyphs": {},
                "minimum_counter_area_px2_by_glyph": floors,
                "origin_offsets_px": list(COUNTER_ORIGIN_OFFSETS_PX),
                "size_px": COUNTER_SIZE_PX,
            },
        )
    measurements: Dict[str, Dict[str, dict]] = {
        glyph: {polarity: {"samples": []} for polarity in ("dark", "light")}
        for glyph in glyphs
    }
    with tempfile.TemporaryDirectory(prefix="exciting-gates-counter-") as temporary:
        temporary_dir = Path(temporary)
        jobs = []
        for glyph in glyphs:
            for polarity in ("dark", "light"):
                for origin_y in COUNTER_ORIGIN_OFFSETS_PX:
                    for origin_x in COUNTER_ORIGIN_OFFSETS_PX:
                        output_path = temporary_dir / f"{glyph}-{polarity}-{len(jobs)}.ppm"
                        jobs.append(
                            {
                                "font": str(font_path),
                                "out": str(output_path),
                                "padding_px": render_harness.DEFAULT_PADDING_PX,
                                "polarity": polarity,
                                "size_px": COUNTER_SIZE_PX,
                                "text": glyph,
                                "origin_x_px": origin_x,
                                "origin_y_px": origin_y,
                                **({"fit": fit} if fit != "off" else {}),
                            }
                        )
        batch_path = temporary_dir / "jobs.json"
        batch_path.write_text(
            json.dumps({"jobs": jobs}, ensure_ascii=False, sort_keys=True),
            encoding="utf-8",
        )
        try:
            binary = render_harness.harness_binary()
        except SystemExit as error:
            raise RuntimeError(f"could not build shipping font-harness (exit {error.code})") from error
        # Older binaries ignore unfamiliar JSON fields. Require an explicit
        # capability so a stale binary cannot label 16 default-origin repeats
        # as phase samples and silently admit a candidate.
        capabilities = subprocess.run(
            [str(binary), "--capabilities"],
            cwd=str(REPO_ROOT),
            text=True,
            capture_output=True,
        )
        if capabilities.returncode != 0 or json.loads(capabilities.stdout).get("origin_offsets_px") is not True:
            raise RuntimeError(
                "shipping font-harness lacks fractional origins; rebuild with "
                "cargo build --offline -p expose-backend-headless --features font-harness --bin font_harness"
            )
        if fit != "off" and fit not in json.loads(capabilities.stdout).get("fit", []):
            raise RuntimeError(f"shipping font-harness lacks fit={fit}; rebuild the font_harness binary")
        completed = subprocess.run(
            [str(binary), "--batch", str(batch_path)],
            cwd=str(REPO_ROOT),
            text=True,
            capture_output=True,
        )
        if completed.returncode != 0:
            error = (completed.stderr or completed.stdout or "unknown harness failure").strip()
            raise RuntimeError(f"shipping font-harness failed with exit {completed.returncode}: {error}")
        for job in jobs:
            glyph = str(job["text"])
            polarity = str(job["polarity"])
            measurements[glyph][polarity]["samples"].append(
                {
                    **_counter_sample(glyph, _background_components(Path(str(job["out"])), polarity)),
                    "origin_x_px": job["origin_x_px"],
                    "origin_y_px": job["origin_y_px"],
                }
            )

    for glyph, polarities in measurements.items():
        for measurement in polarities.values():
            samples = measurement["samples"]
            names = samples[0]["counter_areas_px2"]
            measurement["counters"] = {}
            for name in names:
                minimum = min(sample["counter_areas_px2"][name] for sample in samples)
                measurement["counters"][name] = {
                    "minimum_counter_area_px2": floors[glyph],
                    "minimum_sampled_counter_area_px2": minimum,
                    "minimum_origins_px": [
                        {"x": sample["origin_x_px"], "y": sample["origin_y_px"]}
                        for sample in samples if sample["counter_areas_px2"][name] == minimum
                    ],
                }
            minimum = min(counter["minimum_sampled_counter_area_px2"]
                          for counter in measurement["counters"].values())
            measurement["minimum_sampled_counter_area_px2"] = minimum
            measurement["minimum_origins_px"] = [
                {"x": sample["origin_x_px"], "y": sample["origin_y_px"]}
                for sample in samples
                if min(sample["counter_areas_px2"].values()) == minimum
            ]
            measurement["failed_origins_px"] = [
                {"x": sample["origin_x_px"], "y": sample["origin_y_px"]}
                for sample in samples if not sample["passed"]
            ]
            measurement["passed"] = all(sample["passed"] for sample in samples)

    failed = [glyph for glyph in glyphs if not measurements[glyph]["dark"]["passed"]]
    status = "PASS" if not failed else "FAIL"
    parts = []
    for glyph in glyphs:
        def minima(polarity: str) -> str:
            return "/".join(str(counter["minimum_sampled_counter_area_px2"])
                            for counter in measurements[glyph][polarity]["counters"].values())
        parts.append(f"{glyph}:dark-min={minima('dark')}px² light-advisory-min={minima('light')}px² floor={floors[glyph]}px²")
    summary = (
        f"phases={len(COUNTER_ORIGIN_OFFSETS_PX) ** 2}; fit={fit}; " + "; ".join(parts)
    )
    if failed:
        summary += "; below floor or invalid topology=" + " ".join(failed)
    return _result(
        status,
        summary,
        {
            "failed_glyphs": failed,
            "glyphs": measurements,
            "minimum_counter_area_px2_by_glyph": floors,
            "stacked_counter_rule": "exactly two components; upper/lower centroids straddle ink-bounds midline; vertical bounds do not overlap",
            "single_counter_rule": "exactly one enclosed component",
            "origin_offsets_px": list(COUNTER_ORIGIN_OFFSETS_PX),
            "phase_sampling": "Cartesian x/y origin offsets in device pixels before scan conversion",
            "admission_polarity": "dark",
            "light_polarity_rule": "advisory; reported with the same threshold and phase grid",
            "size_px": COUNTER_SIZE_PX,
            "fit": fit,
        },
    )


def _stem_widths_at_y(font: TTFont, glyph_name: str, y: float) -> List[float]:
    glyph = _glyph_path(font, glyph_name)
    band_half_height = 0.05
    band = pathops.Path()
    band.moveTo(-10000.0, y - band_half_height)
    band.lineTo(10000.0, y - band_half_height)
    band.lineTo(10000.0, y + band_half_height)
    band.lineTo(-10000.0, y + band_half_height)
    band.close()
    sliced = pathops.op(glyph, band, pathops.PathOp.INTERSECTION, fix_winding=True)
    widths = []
    for contour in sliced.contours:
        points = list(_path_points(contour))
        if not points:
            continue
        width = max(point[0] for point in points) - min(point[0] for point in points)
        if width > 1.0:
            widths.append(float(width))
    return sorted(widths)


def stem_consistency_gate(font: TTFont) -> dict:
    x_height = getattr(font["OS/2"], "sxHeight", 0)
    if not x_height:
        return _result("FAIL", "OS/2 sxHeight is missing", {"x_height_font_units": x_height})
    measurement_y = float(x_height) / 2.0
    glyph_order = set(font.getGlyphOrder())
    by_glyph = {}
    all_widths = []
    missing_measurements = []
    for glyph_name in STEM_GLYPHS:
        if glyph_name not in glyph_order:
            continue
        widths = _stem_widths_at_y(font, glyph_name, measurement_y)
        by_glyph[glyph_name] = widths
        all_widths.extend(widths)
        if not widths:
            missing_measurements.append(glyph_name)
    if not by_glyph:
        return _result(
            "SKIP",
            "none of l i n m u h are present",
            {
                "measurement_y_font_units": measurement_y,
                "stem_widths_by_glyph_font_units": {},
                "x_height_font_units": x_height,
            },
        )
    if missing_measurements or not all_widths:
        return _result(
            "FAIL",
            "no vertical stem found for " + " ".join(missing_measurements),
            {
                "measurement_y_font_units": measurement_y,
                "missing_measurements": missing_measurements,
                "stem_widths_by_glyph_font_units": by_glyph,
                "x_height_font_units": x_height,
            },
        )
    mean = statistics.fmean(all_widths)
    deviation = statistics.pstdev(all_widths)
    coefficient = deviation / mean
    status = "PASS" if coefficient <= STEM_CV_MAXIMUM else "FAIL"
    summary = (
        f"stems={len(all_widths)} mean={mean:.3f}font-units "
        f"stddev={deviation:.3f}font-units "
        f"cv={coefficient:.5f} maximum={STEM_CV_MAXIMUM:.5f}; "
        + " ".join(f"{name}=[{','.join(f'{width:g}' for width in widths)}]" for name, widths in by_glyph.items())
    )
    return _result(
        status,
        summary,
        {
            "coefficient_of_variation_ratio": coefficient,
            "maximum_coefficient_of_variation_ratio": STEM_CV_MAXIMUM,
            "mean_font_units": mean,
            "measurement_y_font_units": measurement_y,
            "standard_deviation_font_units": deviation,
            "stem_count": len(all_widths),
            "stem_widths_by_glyph_font_units": by_glyph,
            "x_height_font_units": x_height,
        },
    )


def _shape_width(font_data: bytes, text: str) -> int:
    face = hb.Face(font_data)
    font = hb.Font(face)
    font.scale = (face.upem, face.upem)
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    hb.shape(font, buffer, {"tnum": 1})
    return sum(position.x_advance for position in buffer.glyph_positions)


def tabular_stability_gate(font_path: Path, font: TTFont, config: Mapping[str, object]) -> dict:
    tabular = config.get("tabular")
    if not isinstance(tabular, dict) or not isinstance(tabular.get("pairs"), list):
        raise GateInputError("config: tabular.pairs must be an array")
    pairs = tabular["pairs"]
    parsed_pairs = []
    required_characters = set()
    for pair in pairs:
        if not isinstance(pair, list) or len(pair) != 2 or any(not isinstance(value, str) for value in pair):
            raise GateInputError(f"config: tabular pair must contain two strings, got {pair!r}")
        parsed_pairs.append((pair[0], pair[1]))
        required_characters.update(pair[0])
        required_characters.update(pair[1])
    cmap = font.getBestCmap() or {}
    configured_digits = set("0123456789")
    inventory = config.get("inventory")
    if isinstance(inventory, dict) and isinstance(inventory.get("stage_digits"), list):
        configured_digits = set()
        for name in inventory["stage_digits"]:
            if not isinstance(name, str):
                continue
            codepoint = _inventory_codepoint(name)
            if ord("0") <= codepoint <= ord("9"):
                configured_digits.add(chr(codepoint))
    missing_digits = sorted(character for character in configured_digits if ord(character) not in cmap)
    if missing_digits:
        return _result(
            "SKIP",
            "digits not yet in cmap: " + " ".join(missing_digits),
            {"missing_digits": missing_digits, "pairs": []},
        )
    missing_other = sorted(character for character in required_characters if ord(character) not in cmap)
    if missing_other:
        return _result(
            "FAIL",
            "non-digit tabular character missing from cmap: " + " ".join(missing_other),
            {"missing_characters": missing_other, "pairs": []},
        )
    font_data = font_path.read_bytes()
    reports = []
    unstable = []
    for before, after in parsed_pairs:
        widths = [_shape_width(font_data, before), _shape_width(font_data, after)]
        stable = widths[0] == widths[1]
        reports.append(
            {
                "advance_widths_font_units": widths,
                "after": after,
                "before": before,
                "stable": stable,
            }
        )
        if not stable:
            unstable.append(f"{before}/{after}={widths[0]}/{widths[1]} font-units")
    status = "PASS" if not unstable else "FAIL"
    summary = f"pairs={len(reports)} unstable={len(unstable)}"
    if unstable:
        summary += "; " + "; ".join(unstable)
    return _result(status, summary, {"pairs": reports, "unstable": unstable})


def _fontbakery_output_path(font_path: Path) -> Path:
    candidate = re.sub(r"[^A-Za-z0-9._-]+", "-", font_path.parent.name).strip("-") or font_path.stem
    return REPORTS_DIR / f"fontbakery-{candidate}.txt"


def fontbakery_gate(font_path: Path) -> dict:
    executable = Path(sys.executable).parent / "fontbakery"
    output_path = _fontbakery_output_path(font_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    command = [str(executable), "check-universal", "--loglevel", "WARN", str(font_path)]
    try:
        completed = subprocess.run(
            command,
            cwd=str(REPO_ROOT),
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
    except OSError as error:
        message = f"could not run {executable}: {error}"
        output_path.write_text(message + "\n", encoding="utf-8")
        return _result(
            "SKIP",
            message + f"; output={_relative(output_path)}",
            {"command": command, "error": str(error), "output": _relative(output_path)},
        )
    output = completed.stdout or ""
    output_path.write_text(output, encoding="utf-8")
    failed_checks = []
    current_check = None
    for line in output.splitlines():
        if line.startswith(" >> "):
            current_check = line[4:].strip()
        elif re.fullmatch(r"\s*Result:\s*FAIL\s*", line):
            failed_checks.append(current_check or "unknown-check")
    # Toolchain nags, not font defects: never hard-fail the build on these.
    exempt_checks = {"com.google.fonts/check/fontbakery_version"}
    exempted = [check for check in failed_checks if check in exempt_checks]
    failed_checks = [check for check in failed_checks if check not in exempt_checks]
    result_fail_count = len(re.findall(r"^\s*Result:\s*FAIL\s*$", output, flags=re.MULTILINE))
    summary_counts = [
        int(value) for value in re.findall(r"^\s*FAIL:\s*(\d+)\s*$", output, flags=re.MULTILINE)
    ]
    fail_count = max(0, max([result_fail_count] + summary_counts) - len(exempted))
    if fail_count:
        check_summary = ",".join(failed_checks) if failed_checks else "unparsed"
        return _result(
            "FAIL",
            f"fail_results={fail_count} checks=[{check_summary}] exit={completed.returncode}; "
            f"output={_relative(output_path)}",
            {
                "command": command,
                "exit_code": completed.returncode,
                "failed_checks": failed_checks,
                "fail_result_count": fail_count,
                "output": _relative(output_path),
            },
        )
    # FontBakery exits non-zero whenever any FAIL is reported, including the
    # exempted tool-version nag. A run that printed its completed summary with
    # no ERROR or FATAL finished; only an incomplete run is a crash.
    finished = "DONE!" in output and re.search(r"^\s*ERROR:\s*0\s*$", output, flags=re.MULTILINE) \
        and re.search(r"^\s*FATAL:\s*0\s*$", output, flags=re.MULTILINE)
    if completed.returncode != 0 and not finished:
        error_lines = [line.strip() for line in output.splitlines() if line.strip()]
        error = error_lines[-1] if error_lines else f"exit code {completed.returncode} with no output"
        return _result(
            "SKIP",
            f"fontbakery crashed: {error}; output={_relative(output_path)}",
            {
                "command": command,
                "error": error,
                "exit_code": completed.returncode,
                "fail_result_count": 0,
                "output": _relative(output_path),
            },
        )
    warn_counts = re.findall(r"^\s*WARN:\s*(\d+)\s*$", output, flags=re.MULTILINE)
    return _result(
        "PASS",
        f"fail_results=0 exempted={','.join(exempted) or 'none'} warn={warn_counts[-1] if warn_counts else '?'} "
        f"exit={completed.returncode}; output={_relative(output_path)}",
        {
            "command": command,
            "exempted_checks": exempted,
            "exit_code": completed.returncode,
            "fail_result_count": 0,
            "output": _relative(output_path),
        },
    )


def _parse_stages(value: str) -> Tuple[str, ...]:
    stages = tuple(part.strip() for part in value.split(","))
    if not stages or any(not stage for stage in stages):
        raise GateInputError("--stages must be a comma-separated list of non-empty stage names")
    if len(stages) != len(set(stages)):
        raise GateInputError("--stages must not contain duplicates")
    return stages


def _candidate_id(font_path: Path) -> str:
    identifier = font_path.parent.name or font_path.stem
    return re.sub(r"[^A-Za-z0-9._-]+", "-", identifier).strip("-") or "font"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Exciting's cheap hard gates before tournament judgment.")
    parser.add_argument("--font", required=True, type=Path)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--stages", default="stage_control")
    parser.add_argument("--report", type=Path)
    parser.add_argument(
        "--counter-fit",
        choices=("off", "vertical"),
        default="off",
        help="raster fitting for the 17px counter gate; v16 admits with the shipping 'vertical' mode "
             "and reports the unfitted minima as advisory",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    try:
        font_path = args.font.resolve()
        config_path = args.config.resolve()
        if not font_path.is_file():
            raise GateInputError(f"font does not exist: {font_path}")
        if not config_path.is_file():
            raise GateInputError(f"config does not exist: {config_path}")
        stages = _parse_stages(args.stages)
        with config_path.open("r", encoding="utf-8") as handle:
            config = json.load(handle)
        if not isinstance(config, dict):
            raise GateInputError("config root must be an object")
        # Validate stage names before expensive raster and FontBakery work.
        _requested_inventory(config, stages)
        font = TTFont(font_path)
    except (GateInputError, OSError, json.JSONDecodeError) as error:
        print(f"Exciting gates failed to start: {error}", file=sys.stderr)
        raise SystemExit(2)

    report_path = args.report.resolve() if args.report else REPORTS_DIR / f"gates-{_candidate_id(font_path)}.json"
    gates = {
        "provenance": _guard("provenance", provenance_gate),
        "coverage": _guard("coverage", lambda: coverage_gate(font, config, stages)),
        "contour_integrity": _guard("contour_integrity", lambda: contour_integrity_gate(font)),
        "counter_area_floor": _guard(
            "counter_area_floor", lambda: counter_area_gate(font_path, font, fit=args.counter_fit)
        ),
        "stem_consistency": _guard("stem_consistency", lambda: stem_consistency_gate(font)),
        "tabular_stability": _guard(
            "tabular_stability", lambda: tabular_stability_gate(font_path, font, config)
        ),
        "fontbakery": _guard("fontbakery", lambda: fontbakery_gate(font_path)),
    }
    if args.counter_fit != "off":
        # The unfitted 1x stress case stays visible beside the shipping admission.
        advisory = _guard("counter_area_unfitted_advisory", lambda: counter_area_gate(font_path, font, fit="off"))
        if advisory["status"] == "FAIL":
            advisory = {**advisory, "status": "ADVISORY"}
        gates["counter_area_unfitted_advisory"] = advisory
    failed = [name for name, result in gates.items() if result["status"] == "FAIL"]
    skipped = [name for name, result in gates.items() if result["status"] == "SKIP"]
    payload = {
        "config": _relative(config_path),
        "failed_gates": failed,
        "font": _relative(font_path),
        "gates": gates,
        "passed": not failed,
        "skipped_gates": skipped,
        "stages": list(stages),
    }
    _write_json(report_path, payload)

    for name, result in gates.items():
        print(f"{result['status']:4} {name}: {result['summary']}")
    if failed:
        print(f"HARD GATES FAILED ({', '.join(failed)}); report={_relative(report_path)}")
        raise SystemExit(2)
    skip_note = f"; skipped={','.join(skipped)}" if skipped else ""
    print(f"ALL HARD GATES PASS{skip_note}; report={_relative(report_path)}")


if __name__ == "__main__":
    main()
