#!/usr/bin/env python3
# @ref LLP 0164#the-provenance-gate — original skeleton inputs must never silently acquire font-derived material

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Sequence, Set


REPO_ROOT = Path(__file__).resolve().parents[3]
EXCITING_DIR = REPO_ROOT / "fonts" / "exciting"
SCRIPTS_DIR = REPO_ROOT / "scripts" / "fonts" / "exciting"
OUTPUT_DIRECTORY_NAMES = {"build", "handoff"}
FONT_SUFFIXES = {
    ".ttf",
    ".otf",
    ".woff",
    ".woff2",
    ".glyphs",
    ".glyphspackage",
    ".ufo",
    ".bdf",
    ".pcf",
    ".dfont",
    ".suit",
}

TOP_LEVEL_KEYS = {"glyph", "codepoint", "width", "spacing", "strokes", "rings", "cuts", "extends", "pad", "components"}
COMPONENT_KEYS = {"glyph", "scale", "weight", "offset"}
SPACING_KEYS = {"left", "right", "left_adjust", "right_adjust", "left_edge", "right_edge"}
STROKE_KEYS = {"kind", "path", "curve", "junction", "taper", "width_scale", "apex", "joint_relief"}
RING_KEYS = {"kind", "center", "rx", "ry", "counter_scale", "counter_rx", "counter_ry", "sides", "filled"}
CUT_KEYS = {"polygon", "superellipse"}
CUT_SUPERELLIPSE_KEYS = {"center", "rx", "ry"}


class ProvenanceError(RuntimeError):
    def __init__(self, violations: Sequence[str]) -> None:
        self.violations = tuple(violations)
        super().__init__("\n".join(self.violations))


def _is_font_artifact(path: Path) -> bool:
    return path.suffix.lower() in FONT_SUFFIXES


def _display_path(path: Path) -> str:
    try:
        return str(path.relative_to(REPO_ROOT))
    except ValueError:
        return str(path)


def _font_artifact_violations(root: Path, allow_output_directories: bool) -> List[str]:
    violations = []
    if not root.exists():
        return violations
    for directory_name, directory_names, file_names in os.walk(str(root), followlinks=False):
        directory = Path(directory_name)
        if allow_output_directories and directory == root:
            directory_names[:] = [name for name in directory_names if name not in OUTPUT_DIRECTORY_NAMES]
        kept_directories = []
        for name in sorted(directory_names):
            path = directory / name
            if _is_font_artifact(path):
                violations.append(f"font input package is forbidden: {_display_path(path)}")
            else:
                kept_directories.append(name)
        directory_names[:] = kept_directories
        for name in sorted(file_names):
            path = directory / name
            if _is_font_artifact(path):
                violations.append(f"font input binary is forbidden: {_display_path(path)}")
    return violations


def _unknown_keys(payload: Mapping[str, object], allowed: Set[str], label: str) -> List[str]:
    return [f"{label}: key {key!r} is outside the SPEC vocabulary" for key in sorted(set(payload) - allowed)]


def skeleton_vocabulary_violations(skeleton_dir: Path) -> List[str]:
    violations: List[str] = []
    for path in sorted(skeleton_dir.glob("*.json"), key=lambda item: item.name):
        relative = _display_path(path)
        try:
            with path.open("r", encoding="utf-8") as handle:
                payload = json.load(handle)
        except (OSError, json.JSONDecodeError) as error:
            violations.append(f"{relative}: cannot read skeleton JSON: {error}")
            continue
        if not isinstance(payload, dict):
            violations.append(f"{relative}: skeleton must be a JSON object")
            continue
        violations.extend(_unknown_keys(payload, TOP_LEVEL_KEYS, str(relative)))
        spacing = payload.get("spacing")
        if isinstance(spacing, dict):
            violations.extend(_unknown_keys(spacing, SPACING_KEYS, f"{relative}.spacing"))
        elif spacing is not None:
            violations.append(f"{relative}.spacing: expected an object")
        strokes = payload.get("strokes", [])
        if isinstance(strokes, list):
            for index, stroke in enumerate(strokes):
                if isinstance(stroke, dict):
                    violations.extend(_unknown_keys(stroke, STROKE_KEYS, f"{relative}.strokes[{index}]"))
                else:
                    violations.append(f"{relative}.strokes[{index}]: expected an object")
        else:
            violations.append(f"{relative}.strokes: expected an array")
        rings = payload.get("rings", [])
        if isinstance(rings, list):
            for index, ring in enumerate(rings):
                if isinstance(ring, dict):
                    violations.extend(_unknown_keys(ring, RING_KEYS, f"{relative}.rings[{index}]"))
                else:
                    violations.append(f"{relative}.rings[{index}]: expected an object")
        else:
            violations.append(f"{relative}.rings: expected an array")
        cuts = payload.get("cuts", [])
        if isinstance(cuts, list):
            for index, cut in enumerate(cuts):
                if isinstance(cut, dict):
                    violations.extend(_unknown_keys(cut, CUT_KEYS, f"{relative}.cuts[{index}]"))
                    if "superellipse" in cut:
                        shape = cut["superellipse"]
                        label = f"{relative}.cuts[{index}].superellipse"
                        if isinstance(shape, dict):
                            violations.extend(_unknown_keys(shape, CUT_SUPERELLIPSE_KEYS, label))
                        else:
                            violations.append(f"{label}: expected an object")
                else:
                    violations.append(f"{relative}.cuts[{index}]: expected an object")
        else:
            violations.append(f"{relative}.cuts: expected an array")
        # A component names another skeleton by glyph; it carries no outline data.
        components = payload.get("components", [])
        if isinstance(components, list):
            for index, component in enumerate(components):
                if isinstance(component, dict):
                    violations.extend(_unknown_keys(component, COMPONENT_KEYS, f"{relative}.components[{index}]"))
                else:
                    violations.append(f"{relative}.components[{index}]: expected an object")
        else:
            violations.append(f"{relative}.components: expected an array")

        def reject_object_geometry(value: object, label: str) -> None:
            if isinstance(value, dict):
                violations.append(f"{label}: object-form outline data is outside the SPEC vocabulary")
            elif isinstance(value, list):
                for item_index, item in enumerate(value):
                    reject_object_geometry(item, f"{label}[{item_index}]")

        if isinstance(strokes, list):
            for index, stroke in enumerate(strokes):
                if isinstance(stroke, dict):
                    reject_object_geometry(stroke.get("path"), f"{relative}.strokes[{index}].path")
        if isinstance(rings, list):
            for index, ring in enumerate(rings):
                if isinstance(ring, dict):
                    reject_object_geometry(ring.get("center"), f"{relative}.rings[{index}].center")
        if isinstance(cuts, list):
            for index, cut in enumerate(cuts):
                if isinstance(cut, dict):
                    reject_object_geometry(cut.get("polygon"), f"{relative}.cuts[{index}].polygon")
                    shape = cut.get("superellipse")
                    if isinstance(shape, dict):
                        for field in CUT_SUPERELLIPSE_KEYS:
                            reject_object_geometry(shape.get(field), f"{relative}.cuts[{index}].superellipse.{field}")
        if isinstance(components, list):
            for index, component in enumerate(components):
                if isinstance(component, dict):
                    reject_object_geometry(component.get("offset"), f"{relative}.components[{index}].offset")
    return violations


def check_provenance(
    exciting_dir: Path = EXCITING_DIR,
    scripts_dir: Path = SCRIPTS_DIR,
    skeleton_dir: Path = EXCITING_DIR / "skeletons",
) -> List[str]:
    violations = []
    violations.extend(_font_artifact_violations(exciting_dir, allow_output_directories=True))
    violations.extend(_font_artifact_violations(scripts_dir, allow_output_directories=False))
    violations.extend(skeleton_vocabulary_violations(skeleton_dir))
    violations.extend(skeleton_vocabulary_violations(skeleton_dir.parent / "accents"))
    return sorted(set(violations))


def assert_provenance(
    exciting_dir: Path = EXCITING_DIR,
    scripts_dir: Path = SCRIPTS_DIR,
    skeleton_dir: Path = EXCITING_DIR / "skeletons",
) -> None:
    violations = check_provenance(exciting_dir, scripts_dir, skeleton_dir)
    if violations:
        raise ProvenanceError(violations)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Reject font-derived material from Exciting build inputs.")
    parser.add_argument("--fonts-dir", type=Path, default=EXCITING_DIR)
    parser.add_argument("--scripts-dir", type=Path, default=SCRIPTS_DIR)
    parser.add_argument("--skeleton-dir", type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    skeleton_dir = args.skeleton_dir or args.fonts_dir / "skeletons"
    try:
        assert_provenance(args.fonts_dir, args.scripts_dir, skeleton_dir)
    except ProvenanceError as error:
        print("Exciting provenance gate FAILED:", file=sys.stderr)
        for violation in error.violations:
            print(f"  - {violation}", file=sys.stderr)
        raise SystemExit(2)
    print("Exciting provenance gate passed: inputs contain only original skeleton source.")


if __name__ == "__main__":
    main()
