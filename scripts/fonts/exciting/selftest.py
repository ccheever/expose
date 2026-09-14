#!/usr/bin/env python3
# @ref fonts/exciting/SPEC.md#8-what-the-expander-must-reject-fail-loudly — exercise contour and counter gates at knob extremes
# @ref fonts/exciting/SPEC.md#9-determinism — rebuild both source and binary artifacts byte-for-byte

from __future__ import annotations

import hashlib
import json
import math
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Dict, Mapping, Optional, Sequence

from fontTools.ttLib import TTFont
import pathops
from ufoLib2 import Font

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import build_exciting
import expand
import gates
import provenance


REPO_ROOT = Path(__file__).resolve().parents[3]
CONTROL_FILES = ("H_.json", "O_.json", "n.json", "o.json")
CONTROL_GLYPHS = ("H", "O", "n", "o")
CANDIDATES: Sequence[tuple] = (
    ("selftest-default", {}),
    ("selftest-thin-square", {"stroke_width": 0.14, "squareness": 3.2}),
    ("selftest-heavy-round", {"stroke_width": 0.20, "squareness": 2.4}),
)
EXPECTED_SEAM_CONTOURS = {
    "c": (1, 0),
    "e": (2, 1),
    "s": (1, 0),
    "two": (1, 0),
    "three": (1, 0),
    "five": (1, 0),
    "six": (2, 1),
    "nine": (2, 1),
}
DEGRADED_CANDIDATE = REPO_ROOT / "fonts" / "exciting" / "candidates" / "degraded.json"


def _tree_digest(path: Path) -> str:
    digest = hashlib.sha256()
    for child in sorted((item for item in path.rglob("*") if item.is_file()), key=lambda item: str(item.relative_to(path))):
        relative = str(child.relative_to(path)).replace("\\", "/").encode("utf-8")
        digest.update(len(relative).to_bytes(4, "big"))
        digest.update(relative)
        data = child.read_bytes()
        digest.update(len(data).to_bytes(8, "big"))
        digest.update(data)
    return digest.hexdigest()


def _assert_integrity(glyphs: Sequence[expand.ExpandedGlyph]) -> None:
    by_name = {glyph.name: glyph for glyph in glyphs}
    for glyph in glyphs:
        for index, contour in enumerate(glyph.contours):
            flattened = expand.flatten_contour(contour)
            if expand.contour_self_intersects(flattened):
                raise AssertionError(f"{glyph.name} contour {index} self-intersects")
            if abs(expand.polygon_area(flattened)) <= 1e-8:
                raise AssertionError(f"{glyph.name} contour {index} is degenerate")
    for name in ("O", "o"):
        if name not in by_name or not by_name[name].counter_areas:
            raise AssertionError(f"{name} has no counter")
        if min(by_name[name].counter_areas) <= 1e-5:
            raise AssertionError(f"{name} has a degenerate counter")
    for name in ("i", "j"):
        if name in by_name and by_name[name].counter_areas:
            raise AssertionError(f"{name} filled dot unexpectedly produced a counter")
    for name, (contour_count, counter_count) in EXPECTED_SEAM_CONTOURS.items():
        if name not in by_name:
            continue
        glyph = by_name[name]
        if len(glyph.contours) != contour_count or len(glyph.counter_areas) != counter_count:
            raise AssertionError(
                f"{name} has {len(glyph.contours)} contours/{len(glyph.counter_areas)} counters; "
                f"expected {contour_count}/{counter_count}"
            )


def _assert_superellipse_chain_support() -> None:
    points = ((0.0, 0.0), (0.5, 0.5), (1.0, 0.0), (0.5, -0.5), (-0.25, 0.0))
    sampled = expand._sample_centerline(points, "superellipse", 2.8, "synthetic 5-point chain")
    if len(sampled) != 257:
        raise AssertionError(f"5-point chain produced {len(sampled)} samples instead of 257")
    for index, point in enumerate(points):
        if sampled[index * 64] != point:
            raise AssertionError(f"5-point chain lost authored extremum {index}: {sampled[index * 64]!r}")
    tangents = expand._polyline_tangents(sampled)
    if abs(tangents[64][1]) > 1e-9:
        raise AssertionError("top-facing apex does not have a horizontal tangent")
    if abs(tangents[128][0]) > 1e-9:
        raise AssertionError("side-facing apex does not have a vertical tangent")
    horizontal_cut = expand._cap_direction((0.0, 1.0), 0.0)
    vertical_cut = expand._cap_direction((1.0, 0.0), 0.0)
    if abs(horizontal_cut[1]) > 1e-12 or abs(vertical_cut[0]) > 1e-12:
        raise AssertionError("axis-aligned cap selection does not follow the terminal tangent")

    default_apex = expand._sample_centerline(((0.0, 0.0), (1.0, 1.0)), "superellipse", 2.8, "2-point end apex")
    start_apex = expand._sample_centerline(
        ((0.0, 0.0), (1.0, 1.0)), "superellipse", 2.8, "2-point start apex", apex="start"
    )
    if default_apex[0] != (0.0, 0.0) or default_apex[-1] != (1.0, 1.0):
        raise AssertionError("2-point end-apex quadrant lost an endpoint")
    if start_apex[0] != (0.0, 0.0) or start_apex[-1] != (1.0, 1.0):
        raise AssertionError("2-point start-apex quadrant lost an endpoint")


# @ref fonts/exciting/SPEC.md#42-geometry [tests] — a smooth inflection survives subdivision; kinked chains fail
def _assert_cubic_curve_support() -> None:
    points = ((0.1, 0.1), (0.1, 0.5), (0.7, 0.3), (0.7, 0.7))
    # De Casteljau subdivision describes exactly the same curve with two cubics.
    midpoint = lambda a, b: ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    a, b, c = [midpoint(points[i], points[i + 1]) for i in range(3)]
    d, e = midpoint(a, b), midpoint(b, c)
    split = (points[0], a, d, midpoint(d, e), e, c, points[-1])
    whole = expand._sample_centerline(points, "cubic", 3.2, "whole cubic")
    halves = expand._sample_centerline(split, "cubic", 3.2, "split cubic")
    assert whole[0] == halves[0] == points[0]
    assert whole[-1] == halves[-1] == points[-1]
    assert max(expand._distance(a, b) for a, b in zip(whole, halves[::2])) < 1e-12

    knobs = expand.resolve_knobs(expand.load_config())
    glyph = expand.expand_glyph({
        "glyph": "smoothInflection", "width": 0.8,
        "spacing": {"left": "flat", "right": "flat"},
        "strokes": [{"kind": "hook", "curve": "cubic", "path": [list(point) for point in split]}],
    }, knobs)
    assert len(glyph.contours) == 1 and not glyph.counter_areas
    assert not expand.contour_self_intersects(expand.flatten_contour(glyph.contours[0]))

    kink = list(split)
    kink[4] = (0.3, 0.6)
    reversal = list(split)
    reversal[4] = split[2]
    collapsed = list(points)
    collapsed[1] = collapsed[0]
    for invalid, apex in ((points[:-1], None), (kink, None), (reversal, None), (collapsed, None), (points, "end")):
        try:
            expand._sample_centerline(invalid, "cubic", 3.2, "invalid cubic", apex)
        except expand.ExpansionError:
            pass
        else:
            raise AssertionError(f"invalid cubic was accepted: {invalid!r}, apex={apex!r}")


def _point_segment_distance(point: expand.Point, start: expand.Point, end: expand.Point) -> float:
    dx = end[0] - start[0]
    dy = end[1] - start[1]
    length_squared = dx * dx + dy * dy
    if length_squared <= 1e-24:
        return math.hypot(point[0] - start[0], point[1] - start[1])
    amount = ((point[0] - start[0]) * dx + (point[1] - start[1]) * dy) / length_squared
    amount = min(1.0, max(0.0, amount))
    nearest = (start[0] + dx * amount, start[1] + dy * amount)
    return math.hypot(point[0] - nearest[0], point[1] - nearest[1])


def _directed_outline_distance(points: Sequence[expand.Point], target: Sequence[expand.Point]) -> float:
    return max(
        min(
            _point_segment_distance(point, target[index], target[(index + 1) % len(target)])
            for index in range(len(target))
        )
        for point in points
    )


# @ref fonts/exciting/SPEC.md#10-chain-welding [tests] — split quadrants equal one authored chain
# @ref fonts/exciting/SPEC.md#11-cuts [tests] — cuts remove their filled intersection after union
def _assert_welding_and_cuts() -> None:
    knobs = expand.resolve_knobs(expand.load_config())
    body_width = 0.50
    variables = expand.variable_table(knobs, body_width)
    points = ((0.10, 0.29), (0.23, 0.48), (0.40, 0.29), (0.23, 0.10))
    split_strokes = [
        {
            "kind": "shoulder",
            "curve": "superellipse",
            "apex": "end",
            "path": [list(points[0]), list(points[1])],
            "junction": ["end"],
            "taper": ["end"],
        },
        {
            "kind": "shoulder",
            "curve": "superellipse",
            "apex": "end",
            "path": [list(points[2]), list(points[1])],
            "junction": ["start", "end"],
            "taper": ["start", "end"],
        },
        {
            "kind": "shoulder",
            "curve": "superellipse",
            "apex": "end",
            "path": [list(points[2]), list(points[3])],
            "junction": ["start"],
            "taper": ["start"],
        },
    ]
    welded = expand._weld_stroke_chains(split_strokes, variables, knobs["squareness"], "synthetic weld")
    if len(welded) != 1 or welded[0].original_indices != (0, 1, 2):
        raise AssertionError(f"three-quadrant chain did not weld transitively: {welded!r}")
    if welded[0].stroke.get("junction") or welded[0].stroke.get("taper"):
        raise AssertionError("interior weld flags survived on the combined stroke")
    outer_flag_strokes = [dict(stroke) for stroke in split_strokes]
    for stroke in outer_flag_strokes:
        stroke.pop("junction", None)
        stroke.pop("taper", None)
    outer_flag_strokes[0]["junction"] = ["start"]
    outer_flag_strokes[0]["taper"] = ["start"]
    outer_flag_strokes[2]["junction"] = ["end"]
    outer_flag_strokes[2]["taper"] = ["end"]
    outer_welded = expand._weld_stroke_chains(
        outer_flag_strokes, variables, knobs["squareness"], "synthetic outer flags"
    )
    for field in ("junction", "taper"):
        if outer_welded[0].stroke.get(field) != ["start", "end"]:
            raise AssertionError(f"outer {field} flags were not preserved by welding")
    straight_strokes = [
        {"kind": "bar", "width_scale": "1 / 2", "path": [[0.05, 0.20], [0.20, 0.20]]},
        {"kind": "bar", "width_scale": 0.5, "path": [[0.20, 0.20], [0.35, 0.20]]},
    ]
    if len(
        expand._weld_stroke_chains(
            straight_strokes, variables, knobs["squareness"], "straight weld"
        )
    ) != 1:
        raise AssertionError("collinear straight strokes with equal effective widths did not weld")
    corner_strokes = [
        {"kind": "bar", "path": [[0.05, 0.20], [0.20, 0.20]]},
        {"kind": "bar", "path": [[0.20, 0.20], [0.20, 0.35]]},
    ]
    if len(
        expand._weld_stroke_chains(
            corner_strokes, variables, knobs["squareness"], "straight corner"
        )
    ) != 2:
        raise AssertionError("a straight corner was incorrectly welded")

    common = {
        "width": body_width,
        "spacing": {"left": "flat", "right": "flat"},
    }
    split_glyph = expand.expand_glyph(
        {"glyph": "splitChain", **common, "strokes": split_strokes},
        knobs,
    )
    single_glyph = expand.expand_glyph(
        {
            "glyph": "singleChain",
            **common,
            "strokes": [
                {
                    "kind": "shoulder",
                    "curve": "superellipse",
                    "path": [list(point) for point in points],
                }
            ],
        },
        knobs,
    )
    if len(split_glyph.contours) != 1 or len(single_glyph.contours) != 1:
        raise AssertionError("synthetic weld comparison did not produce one outline each")
    split_outline = expand.flatten_contour(split_glyph.contours[0], tolerance=0.00002)
    single_outline = expand.flatten_contour(single_glyph.contours[0], tolerance=0.00002)
    outline_distance = max(
        _directed_outline_distance(split_outline, single_outline),
        _directed_outline_distance(single_outline, split_outline),
    )
    if outline_distance > 1.0 / expand.UPM:
        raise AssertionError(f"welded outline differs from one authored chain by {outline_distance:g} em")

    base_cut_glyph = {
        "glyph": "cutBase",
        "width": 0.40,
        "spacing": {"left": "flat", "right": "flat"},
        "strokes": [
            {
                "kind": "bar",
                "path": [[0.05, "XH * 0.50"], ["W - 0.05", "XH * 0.50"]],
            }
        ],
    }
    polygon = [
        ["W * 0.45", "XH * 0.42"],
        ["W * 0.75", "XH * 0.50"],
        ["W * 0.45", "XH * 0.58"],
    ]
    uncut = expand.expand_glyph(base_cut_glyph, knobs)
    cut = expand.expand_glyph(
        {**base_cut_glyph, "glyph": "cutTriangle", "cuts": [{"polygon": polygon}]},
        knobs,
    )
    cut_variables = expand.variable_table(knobs, 0.40 * knobs["width"])
    cut_points = [expand._point(point, cut_variables, "synthetic cut") for point in polygon]
    expected_removed = abs(expand.polygon_area(cut_points))
    uncut_area = -sum(expand.polygon_area(expand.flatten_contour(contour)) for contour in uncut.contours)
    cut_area = -sum(expand.polygon_area(expand.flatten_contour(contour)) for contour in cut.contours)
    if abs((uncut_area - cut_area) - expected_removed) > 1e-6:
        raise AssertionError(
            f"triangle cut removed {uncut_area - cut_area:g} em^2 instead of {expected_removed:g} em^2"
        )
    if len(cut.contours) != 2 or len(cut.counter_areas) != 1:
        raise AssertionError("contained triangle cut did not create exactly one counter")

    # An independently computed superellipse area checks subtraction, not just
    # the presence of a second contour. The outer contour must be untouched.
    ellipse = {"center": ["W/2", "XH/2"], "rx": 0.08, "ry": 0.04}
    rounded = expand.expand_glyph(
        {**base_cut_glyph, "glyph": "cutRounded", "cuts": [{"superellipse": ellipse}]},
        knobs,
    )
    exponent = knobs["squareness"] * 1.06
    expected_area = 4 * 0.08 * 0.04 * math.gamma(1 + 1 / exponent) ** 2 / math.gamma(1 + 2 / exponent)
    assert len(rounded.counter_areas) == 1
    # The shared sampled/refitted curve approximates the analytic area.
    assert math.isclose(rounded.counter_areas[0], expected_area, rel_tol=0.005)
    outside = []
    for glyph in (rounded, uncut):
        path = pathops.Path()
        expand._draw_contour(path, glyph.contours[0])
        outside.append(path)
    assert not pathops.op(*outside, pathops.PathOp.XOR), "interior cut changed outer contour"
    for invalid in [
        {}, {"polygon": polygon, "superellipse": ellipse},
        {"superellipse": []}, {"superellipse": {"rx": .08, "ry": .10}},
        {"superellipse": {**ellipse, "rx": 0}},
        {"superellipse": {**ellipse, "ry": -0.1}},
        {"superellipse": {**ellipse, "rx": float("nan")}},
        {"superellipse": {**ellipse, "squareness": 3}},
    ]:
        try:
            expand.expand_glyph({**base_cut_glyph, "cuts": [invalid]}, knobs)
        except expand.ExpansionError:
            pass
        else:
            raise AssertionError(f"invalid cut accepted: {invalid}")
    with tempfile.TemporaryDirectory(prefix="exciting-cut-vocabulary-") as temporary:
        skeleton_dir = Path(temporary)
        source = skeleton_dir / "cut.json"
        source.write_text(json.dumps({**base_cut_glyph, "cuts": [{"superellipse": ellipse}]}))
        assert not provenance.skeleton_vocabulary_violations(skeleton_dir)
        for invalid in [
            {**ellipse, "outline": []},
            {**ellipse, "center": [{"x": 0.2}, 0.3]},
            {**ellipse, "rx": {"value": 0.08}},
            [],
        ]:
            source.write_text(json.dumps({**base_cut_glyph, "cuts": [{"superellipse": invalid}]}))
            assert provenance.skeleton_vocabulary_violations(skeleton_dir), invalid


def _assert_integer_ufo(ufo_path: Path) -> None:
    font = Font.open(ufo_path)
    if font.info.unitsPerEm != 1000:
        raise AssertionError(f"unexpected UPM: {font.info.unitsPerEm}")
    if font.info.capHeight != 728:
        raise AssertionError(f"cap height must round to 728, got {font.info.capHeight}")
    for glyph in font:
        if glyph.width != round(glyph.width):
            raise AssertionError(f"{glyph.name}: non-integer advance {glyph.width}")
        for contour in glyph:
            for point in contour:
                if point.x != round(point.x) or point.y != round(point.y):
                    raise AssertionError(f"{glyph.name}: non-integer UFO point ({point.x}, {point.y})")


def _assert_ttf(ttf_path: Path) -> None:
    font = TTFont(ttf_path)
    if font["head"].unitsPerEm != 1000:
        raise AssertionError("TTF UPM is not 1000")
    if font["OS/2"].sCapHeight != 728:
        raise AssertionError("TTF cap height is not 728")
    if not (font["OS/2"].fsSelection & (1 << 7)):
        raise AssertionError("TTF does not set USE_TYPO_METRICS")
    names = {record.toUnicode() for record in font["name"].names}
    if expand.COPYRIGHT not in names:
        raise AssertionError("TTF copyright statement is missing")


def _assert_counter_area_gate_rejects_clogged(build_root: Path) -> dict:
    ufo_path, glyphs, _, _ = build_exciting.expand_ufo(
        build_exciting.DEFAULT_CONFIG,
        DEGRADED_CANDIDATE,
        build_exciting.DEFAULT_SKELETON_DIR,
        build_root,
        "selftest-counter-clogged",
        glyph_names=("o",),
    )
    if [glyph.name for glyph in glyphs] != ["o"]:
        raise AssertionError("clogged counter fixture did not build exactly lowercase o")
    _, ttf_path = build_exciting.output_paths(build_root, "selftest-counter-clogged")
    build_exciting.build_ttf(ufo_path, ttf_path)
    result = gates.counter_area_gate(ttf_path, TTFont(ttf_path))
    gate_results = {"counter_area_floor": result}
    failed_gates = [name for name, gate_result in gate_results.items() if gate_result["status"] == "FAIL"]
    if result["status"] != "FAIL":
        raise AssertionError(f"deliberately clogged o passed counter-area gate: {result!r}")
    if "counter_area_floor" not in failed_gates:
        raise AssertionError(f"counter-area failure missing from failed_gates: {failed_gates!r}")
    failed_glyphs = result["measurements"].get("failed_glyphs", [])
    if "o" not in failed_glyphs:
        raise AssertionError(f"clogged o missing from failed_glyphs: {failed_glyphs!r}")
    return {
        "failed_gates": failed_gates,
        "failed_glyphs": failed_glyphs,
        "status": result["status"],
        "summary": result["summary"],
    }


def _copy_controls(destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    source = REPO_ROOT / "fonts" / "exciting" / "skeletons"
    for name in CONTROL_FILES:
        shutil.copyfile(source / name, destination / name)


def _exercise_candidate(
    identifier: str,
    overrides: Mapping[str, float],
    skeleton_dir: Path,
    report_path: Path,
    glyph_names: Optional[Sequence[str]] = None,
) -> Dict[str, str]:
    ufo_path, glyphs, _, config = build_exciting.expand_ufo(
        build_exciting.DEFAULT_CONFIG,
        overrides,
        skeleton_dir,
        build_exciting.BUILD_ROOT,
        identifier,
        glyph_names,
    )
    _assert_integrity(glyphs)
    _assert_integer_ufo(ufo_path)
    first_ufo = _tree_digest(ufo_path)
    _, ttf_path = build_exciting.output_paths(build_exciting.BUILD_ROOT, identifier)
    build_exciting.build_ttf(ufo_path, ttf_path)
    _assert_ttf(ttf_path)
    first_ttf = hashlib.sha256(ttf_path.read_bytes()).hexdigest()
    build_exciting.validate_ttf(
        ttf_path,
        config,
        report_path,
        skeleton_dir,
        run_provenance=True,
        identifier=identifier,
    )

    rebuilt_ufo, rebuilt_glyphs, _, _ = build_exciting.expand_ufo(
        build_exciting.DEFAULT_CONFIG,
        overrides,
        skeleton_dir,
        build_exciting.BUILD_ROOT,
        identifier,
        glyph_names,
    )
    _assert_integrity(rebuilt_glyphs)
    second_ufo = _tree_digest(rebuilt_ufo)
    build_exciting.build_ttf(rebuilt_ufo, ttf_path)
    second_ttf = hashlib.sha256(ttf_path.read_bytes()).hexdigest()
    if first_ufo != second_ufo:
        raise AssertionError(f"{identifier}: UFO rebuild is not byte-identical")
    if first_ttf != second_ttf:
        raise AssertionError(f"{identifier}: TTF rebuild is not byte-identical")
    return {"ufo_sha256": first_ufo, "ttf_sha256": first_ttf}


def main() -> None:
    build_exciting.BUILD_ROOT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="exciting-selftest-", dir=str(build_exciting.BUILD_ROOT)) as temporary:
        skeleton_dir = Path(temporary) / "skeletons"
        _copy_controls(skeleton_dir)
        provenance.assert_provenance(skeleton_dir=skeleton_dir)
        _assert_superellipse_chain_support()
        _assert_cubic_curve_support()
        _assert_welding_and_cuts()
        counter_failure = _assert_counter_area_gate_rejects_clogged(Path(temporary))

        config = expand.load_config()
        try:
            expand.resolve_knobs(config, {"stroke_width": 0.139})
        except expand.ExpansionError:
            pass
        else:
            raise AssertionError("out-of-range candidate override was accepted")
        try:
            expand.evaluate_expression("__import__('os')", expand.variable_table(expand.resolve_knobs(config)))
        except expand.ExpansionError:
            pass
        else:
            raise AssertionError("unsafe expression was accepted")
        try:
            expand.evaluate_expression("NOT_A_KNOB + 1", expand.variable_table(expand.resolve_knobs(config)))
        except expand.ExpansionError as error:
            if "unknown variable" not in str(error):
                raise
        else:
            raise AssertionError("unknown expression variable was accepted")
        try:
            expand.expand_glyph(
                {
                    "glyph": "badWidth",
                    "width": "W",
                    "spacing": {"left": "flat", "right": "flat"},
                    "strokes": [{"kind": "stem", "path": [["SW/2", "0"], ["SW/2", "XH"]]}],
                },
                expand.resolve_knobs(config),
            )
        except expand.ExpansionError as error:
            if "unknown variable 'W'" not in str(error):
                raise
        else:
            raise AssertionError("glyph width expression was allowed to reference W")

        selected = expand.expand_all(glyph_names=expand.parse_glyph_names("H,O,n,o"))
        if {glyph.name for glyph in selected} != set(CONTROL_GLYPHS):
            raise AssertionError("glyph selection did not restrict expansion to H,O,n,o")
        l_glyph = expand.expand_all(glyph_names=("l",))[0]
        expected_l_width = expand.resolve_knobs(config)["stroke_width"]
        if abs(l_glyph.body_width - expected_l_width) > 1e-12:
            raise AssertionError("valid expression-valued glyph width did not evaluate without W")

        results = {}
        report_path = build_exciting.REPORT_PATH
        for identifier, overrides in CANDIDATES:
            control_identifier = identifier.replace("selftest-", "selftest-control-", 1)
            results[control_identifier] = _exercise_candidate(
                control_identifier, overrides, skeleton_dir, report_path
            )
            results[identifier] = _exercise_candidate(
                identifier, overrides, build_exciting.DEFAULT_SKELETON_DIR, report_path
            )

        # Leave the canonical report describing the default face.
        default_ttf = build_exciting.output_paths(build_exciting.BUILD_ROOT, "selftest-default")[1]
        build_exciting.validate_ttf(
            default_ttf,
            config,
            report_path,
            build_exciting.DEFAULT_SKELETON_DIR,
            run_provenance=True,
            identifier="selftest-default",
        )

    print("Exciting self-test passed:")
    print("Counter-area negative case:", json.dumps(counter_failure, sort_keys=True))
    print(json.dumps(results, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
