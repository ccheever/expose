#!/usr/bin/env python3
"""Build one deterministic Exposure Sans candidate from a knob spec.

@ref fonts/exposure-sans/SPEC.md#architecture-the-candidate-fast-path — pin the
shipping variable font, apply the float knob stack, and round outlines once.
@ref fonts/exposure-sans/SPEC.md#candidate-spec-and-id — specs, ids, and build
directories share one canonical knobs hash.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path
from typing import Any, Mapping

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from knobs import APPLICATION_ORDER, REGISTRY, apply_all
from knobs.bar_weight import measure_e_bar
from knobs.x_height import derive_lowercase_glyphs, measure_geometry, ot_iround


REPO_ROOT = Path(__file__).resolve().parents[3]
VARIABLE_FONT = REPO_ROOT / "fonts" / "exposure-sans" / "build" / "ExposureSansVariable.ttf"
BUILD_ROOT = REPO_ROOT / "fonts" / "exposure-sans" / "build" / "candidates"
WEIGHTS = ((400, "Regular"), (700, "Bold"))
DEGRADED_KNOBS = {
    "x_height": 0.513,
    "bar_weight": 0,
    "overshoot": 1.0,
    "tracking": 0.95,
}


def sha256_path(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def canonical_knobs_bytes(knobs: Mapping[str, object]) -> bytes:
    return json.dumps(
        knobs,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")


def knobs_hash(knobs: Mapping[str, object]) -> str:
    return hashlib.sha256(canonical_knobs_bytes(knobs)).hexdigest()


def _compact_number(value: object) -> str:
    rendered = format(float(value), ".12g")
    if "e" in rendered.lower():
        rendered = format(float(value), "f").rstrip("0").rstrip(".")
    rendered = rendered.replace("-", "m").replace(".", "")
    return rendered.lstrip("0") or "0"


def _is_degraded(knobs: Mapping[str, object]) -> bool:
    normalized = {name: value for name, value in knobs.items() if value is not None}
    return normalized == DEGRADED_KNOBS


def candidate_tag(knobs: Mapping[str, object]) -> str:
    if _is_degraded(knobs):
        return "degraded"
    if knobs.get("x_height") is not None:
        return f"xh{_compact_number(knobs['x_height'])}"
    tags = {
        "bar_weight": "bw",
        "overshoot": "os",
        "aperture": "ap",
    }
    for knob_name in APPLICATION_ORDER:
        if knobs.get(knob_name) is not None:
            return f"{tags[knob_name]}{_compact_number(knobs[knob_name])}"
    return "identity"


def candidate_id(knobs: Mapping[str, object]) -> str:
    return f"{candidate_tag(knobs)}-{knobs_hash(knobs)[:6]}"


def base_identifier(variable_sha256: str) -> str:
    return f"exposure-sans-variable@{variable_sha256[:12]}"


def _load_spec(path: Path) -> dict[str, object]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"cannot read candidate spec {path}: {error}") from error
    if not isinstance(payload, dict):
        raise ValueError("candidate spec must be a JSON object")
    if set(payload) != {"base", "knobs"}:
        raise ValueError("candidate spec must contain exactly 'base' and 'knobs'")
    if not isinstance(payload["base"], str):
        raise ValueError("candidate spec base must be a string")
    if not isinstance(payload["knobs"], dict):
        raise ValueError("candidate spec knobs must be an object")
    unknown = sorted(set(payload["knobs"]) - set(REGISTRY))
    if unknown:
        raise ValueError(f"unknown knob(s): {', '.join(unknown)}")
    canonical_knobs_bytes(payload["knobs"])
    return payload


def _validate_coupling(knobs: Mapping[str, object]) -> None:
    x_height = knobs.get("x_height")
    bar_weight = knobs.get("bar_weight")
    if x_height is not None and bar_weight not in ("auto", 0):
        raise ValueError(
            'x_height requires bar_weight: "auto" (or bar_weight: 0 for the degraded escape hatch)'
        )
    if x_height is None and bar_weight == "auto":
        raise ValueError('bar_weight: "auto" requires x_height')


def instantiate_static(variable_path: Path, weight: float) -> TTFont:
    if not 100 <= weight <= 900:
        raise ValueError(f"requested donor wght={weight} is outside the source axis")
    variable = TTFont(
        variable_path,
        lazy=False,
        recalcBBoxes=True,
        recalcTimestamp=False,
    )
    variable.recalcTimestamp = False
    instance = instantiateVariableFont(
        variable,
        {"wght": float(weight), "opsz": 14.0},
        inplace=True,
        optimize=True,
    )
    instance.recalcBBoxes = True
    instance.recalcTimestamp = False
    return instance


def _round_glyf_coordinates(font: TTFont) -> None:
    # @ref fonts/exposure-sans/SPEC.md#architecture-the-candidate-fast-path —
    # all knob math stays in float and reaches the TrueType grid exactly once.
    glyf = font["glyf"]
    for glyph_name in font.getGlyphOrder():
        glyph = glyf[glyph_name]
        if glyph.isComposite():
            for component in glyph.components:
                if hasattr(component, "x"):
                    component.x = ot_iround(component.x)
                    component.y = ot_iround(component.y)
        else:
            coordinates, _, _ = glyph.getCoordinates(glyf)
            for point_index, (x, y) in enumerate(coordinates):
                coordinates[point_index] = (ot_iround(x), ot_iround(y))

    # Touch simple glyph bounds first, then composites whose bounds depend on
    # them. TTFont.save(recalcBBoxes=True) repeats this during compilation.
    for composite in (False, True):
        for glyph_name in font.getGlyphOrder():
            glyph = glyf[glyph_name]
            if glyph.isComposite() == composite:
                glyph.recalcBounds(glyf)


def _metric_snapshot(font: TTFont) -> dict[str, int]:
    os2 = font["OS/2"]
    hhea = font["hhea"]
    return {
        "hhea_ascent": hhea.ascent,
        "hhea_descent": hhea.descent,
        "hhea_line_gap": hhea.lineGap,
        "typo_ascender": os2.sTypoAscender,
        "typo_descender": os2.sTypoDescender,
        "typo_line_gap": os2.sTypoLineGap,
        "win_ascent": os2.usWinAscent,
        "win_descent": os2.usWinDescent,
        "cap_height": os2.sCapHeight,
        "x_height": os2.sxHeight,
    }


def _json_number(value: object) -> object:
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def _geometry_report(font: TTFont) -> dict[str, object]:
    return {name: _json_number(value) for name, value in measure_geometry(font).items()}


def _assert_sane_font(path: Path) -> None:
    loaded = TTFont(path, lazy=False, recalcTimestamp=False)
    if "glyf" not in loaded or "hmtx" not in loaded:
        raise ValueError(f"candidate output is not a loadable TrueType outline font: {path}")
    for required in ("a", "x", "H", "p"):
        bounds = loaded["glyf"][required]
        bounds.recalcBounds(loaded["glyf"])
        values = (bounds.xMin, bounds.yMin, bounds.xMax, bounds.yMax)
        if not all(math.isfinite(value) and abs(value) < 10000 for value in values):
            raise ValueError(f"candidate output has insane {required} bounds: {values}")
    loaded.close()


def build_candidate(spec_path: Path, build_root: Path = BUILD_ROOT) -> tuple[str, dict[str, object]]:
    spec_path = spec_path.resolve()
    spec = _load_spec(spec_path)
    knobs = spec["knobs"]
    _validate_coupling(knobs)
    if not VARIABLE_FONT.is_file():
        raise ValueError(f"input variable font does not exist: {VARIABLE_FONT}")

    variable_sha256 = sha256_path(VARIABLE_FONT)
    expected_base = base_identifier(variable_sha256)
    if spec["base"] != expected_base:
        raise ValueError(
            f"candidate base {spec['base']!r} does not match current input {expected_base!r}"
        )

    identifier = candidate_id(knobs)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", identifier):
        raise ValueError(f"generated candidate id is not filesystem-safe: {identifier}")
    output_dir = build_root / identifier
    output_dir.mkdir(parents=True, exist_ok=True)

    reports: dict[str, object] = {}
    output_hashes: dict[str, object] = {}
    expected_affected_count: int | None = None
    for weight, style in WEIGHTS:
        font = instantiate_static(VARIABLE_FONT, weight)
        geometry_before = _geometry_report(font)
        metrics_before = _metric_snapshot(font)
        e_bar_before = measure_e_bar(font)
        lowercase = derive_lowercase_glyphs(font)
        affected_count = len(lowercase["affected"])
        if expected_affected_count is None:
            expected_affected_count = affected_count
        elif affected_count != expected_affected_count:
            raise ValueError(
                f"lowercase glyph-set size differs by weight: {expected_affected_count} vs {affected_count}"
            )

        context: dict[str, Any] = {
            "instantiate": lambda donor_weight: instantiate_static(VARIABLE_FONT, donor_weight),
            "knobs": knobs,
            "lowercase": lowercase,
            "weight": weight,
        }
        knob_reports = apply_all(font, knobs, context)
        _round_glyf_coordinates(font)
        font.recalcBBoxes = True
        font.recalcTimestamp = False

        output_path = output_dir / f"ExposureSans-{style}.ttf"
        font.save(output_path, reorderTables=True)
        font.close()
        _assert_sane_font(output_path)

        output_font = TTFont(output_path, lazy=False, recalcTimestamp=False)
        geometry_after = _geometry_report(output_font)
        metrics_after = _metric_snapshot(output_font)
        e_bar_after = measure_e_bar(output_font)
        output_font.close()
        output_sha256 = sha256_path(output_path)
        output_hashes[style.lower()] = {
            "path": str(output_path.relative_to(REPO_ROOT)),
            "sha256": output_sha256,
        }

        reports[str(weight)] = {
            "affected_glyph_count": affected_count,
            "cmap_lowercase_glyph_count": len(lowercase["cmap_lowercase"]),
            "component_glyph_count": len(lowercase["component_glyphs"]),
            "simple_transformed_glyph_count": len(lowercase["simple_glyphs"]),
            "composite_lowercase_glyph_count": len(lowercase["composite_glyphs"]),
            "geometry_before": geometry_before,
            "geometry_after": geometry_after,
            "metrics_before": metrics_before,
            "metrics_after": metrics_after,
            "s": knob_reports.get("x_height", {}).get("s"),
            "delta": knob_reports.get("bar_weight", {}).get("delta"),
            "e_bar_thickness": {
                "before": e_bar_before,
                "after": e_bar_after,
            },
            "knobs": knob_reports,
        }

    report = {
        "candidate_id": identifier,
        "application_order": list(APPLICATION_ORDER),
        "spec": spec,
        "inputs": {
            "candidate_spec": {
                "sha256": sha256_path(spec_path),
            },
            "variable_font": {
                "path": str(VARIABLE_FONT.relative_to(REPO_ROOT)),
                "sha256": variable_sha256,
            },
        },
        "outputs": output_hashes,
        "weights": reports,
    }
    report_path = output_dir / "build-report.json"
    report_path.write_text(
        json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    return identifier, report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", type=Path, help="candidate JSON written by make_ladder.py")
    args = parser.parse_args()
    try:
        identifier, _ = build_candidate(args.spec)
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
    print(identifier)
    print(BUILD_ROOT / identifier / "ExposureSans-Regular.ttf")
    print(BUILD_ROOT / identifier / "ExposureSans-Bold.ttf")
    print(BUILD_ROOT / identifier / "build-report.json")


if __name__ == "__main__":
    main()
