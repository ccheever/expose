#!/usr/bin/env python3
# @ref fonts/exciting/SPEC.md#8-what-the-expander-must-reject-fail-loudly — exercise contour and counter gates at knob extremes
# @ref fonts/exciting/SPEC.md#9-determinism — rebuild both source and binary artifacts byte-for-byte

from __future__ import annotations

import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Dict, Mapping, Optional, Sequence

from fontTools.ttLib import TTFont
from ufoLib2 import Font

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import build_exciting
import expand
import provenance


REPO_ROOT = Path(__file__).resolve().parents[3]
CONTROL_FILES = ("H_.json", "O_.json", "n.json", "o.json")
CONTROL_GLYPHS = ("H", "O", "n", "o")
CANDIDATES: Sequence[tuple] = (
    ("selftest-default", {}),
    ("selftest-thin-square", {"stroke_width": 0.14, "squareness": 3.2}),
    ("selftest-heavy-round", {"stroke_width": 0.20, "squareness": 2.4}),
)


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
    print(json.dumps(results, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
