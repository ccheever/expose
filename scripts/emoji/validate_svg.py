#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

PATH_COMMAND_RE = re.compile(r"[AaCcHhLlMmQqSsTtVvZz]")
HEX_COLOR_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")

SVG_NAMESPACE = "{http://www.w3.org/2000/svg}"
ALLOWED_NON_PALETTE_VALUES = {"none", "currentColor", "transparent", "inherit"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate SVG source assets against LLP 0097 design tokens.")
    parser.add_argument(
        "--svg-dir",
        type=Path,
        default=Path("assets/emoji/svg/source"),
        help="Directory containing source SVG assets.",
    )
    parser.add_argument(
        "--style-tokens",
        type=Path,
        default=Path("assets/emoji/prompts/style_tokens.json"),
        help="JSON file containing design_tokens palette and limits.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print the validation report as JSON.",
    )
    return parser.parse_args()


def parse_style_attribute(value: str) -> Dict[str, str]:
    result: Dict[str, str] = {}
    for part in value.split(";"):
        if ":" not in part:
            continue
        key, raw_value = part.split(":", 1)
        result[key.strip()] = raw_value.strip()
    return result


def canonicalize_color(value: str) -> str:
    value = value.strip()
    if value.lower() in ALLOWED_NON_PALETTE_VALUES:
        return value.lower()
    if HEX_COLOR_RE.match(value):
        if len(value) == 4:
            return "#" + "".join(character * 2 for character in value[1:]).upper()
        return value.upper()
    return value


def parse_numeric_attribute(value: str) -> float:
    value = value.strip().replace("px", "")
    return float(value)


def load_design_tokens(path: Path) -> Tuple[Sequence[str], Dict[str, int], int]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    design_tokens = payload["design_tokens"]
    allowed_colors = [entry["hex"].upper() for entry in design_tokens["palette"]]
    limits = design_tokens["quality_limits"]
    return allowed_colors, limits, int(design_tokens["canvas_size"])


def validate_svg_file(svg_path: Path, allowed_colors: Sequence[str], limits: Dict[str, int], canvas_size: int) -> Dict[str, object]:
    errors: List[str] = []
    warnings: List[str] = []

    try:
        tree = ET.parse(svg_path)
    except ET.ParseError as exc:
        return {"file": str(svg_path), "errors": [f"XML parse error: {exc}"], "warnings": []}

    root = tree.getroot()
    width = root.attrib.get("width")
    height = root.attrib.get("height")
    view_box = root.attrib.get("viewBox")

    if view_box != f"0 0 {canvas_size} {canvas_size}":
        errors.append(f"viewBox must be '0 0 {canvas_size} {canvas_size}', got {view_box!r}")

    if width is not None and int(parse_numeric_attribute(width)) != canvas_size:
        errors.append(f"width must be {canvas_size}, got {width!r}")
    if height is not None and int(parse_numeric_attribute(height)) != canvas_size:
        errors.append(f"height must be {canvas_size}, got {height!r}")

    disallow_filters = bool(limits.get("disallow_filters", True))
    disallow_embedded_raster = bool(limits.get("disallow_embedded_raster", True))
    max_path_count = int(limits.get("max_path_count", 48))
    max_path_commands = int(limits.get("max_path_commands", 240))

    illegal_colors: List[str] = []
    path_count = 0
    path_commands = 0

    for element in root.iter():
        tag = element.tag.split("}", 1)[-1]
        attributes = dict(element.attrib)
        if "style" in attributes:
            attributes.update(parse_style_attribute(attributes["style"]))

        for color_key in ("fill", "stroke", "stop-color"):
            if color_key not in attributes:
                continue
            value = canonicalize_color(attributes[color_key])
            if value in ALLOWED_NON_PALETTE_VALUES:
                continue
            if value not in allowed_colors:
                illegal_colors.append(f"{color_key}={attributes[color_key]}")

        if "stroke-width" in attributes:
            try:
                float(attributes["stroke-width"])
            except ValueError:
                errors.append(f"Invalid stroke-width value {attributes['stroke-width']!r}")

        if tag == "path":
            path_count += 1
            path_commands += len(PATH_COMMAND_RE.findall(attributes.get("d", "")))

        if disallow_filters and tag == "filter":
            errors.append("Filters are not allowed by current quality limits.")
        if disallow_filters and "filter" in attributes:
            errors.append("filter attribute found on an element.")
        if disallow_embedded_raster and tag == "image":
            errors.append("Embedded raster images are not allowed.")
        if disallow_embedded_raster and attributes.get(f"{SVG_NAMESPACE}href", "").startswith("data:image"):
            errors.append("Embedded data:image asset is not allowed.")

    if path_count > max_path_count:
        errors.append(f"path count {path_count} exceeds limit {max_path_count}")
    if path_commands > max_path_commands:
        errors.append(f"path command count {path_commands} exceeds limit {max_path_commands}")
    if illegal_colors:
        unique_illegal_colors = sorted(set(illegal_colors))
        errors.append("off-palette colors: " + ", ".join(unique_illegal_colors[:12]))

    if path_count == 0:
        warnings.append("No <path> elements found; if intentional, ignore this warning.")

    return {
        "file": str(svg_path),
        "errors": errors,
        "warnings": warnings,
        "path_count": path_count,
        "path_commands": path_commands,
    }


# @ref LLP 0097#quality-gates — Palette, geometry, and complexity checks should
# reject obvious SVG problems before any human review cycle.
def main() -> int:
    args = parse_args()
    allowed_colors, limits, canvas_size = load_design_tokens(args.style_tokens)
    svg_paths = sorted(args.svg_dir.rglob("*.svg"))

    report = {
        "svg_count": len(svg_paths),
        "files": [
            validate_svg_file(svg_path, allowed_colors, limits, canvas_size)
            for svg_path in svg_paths
        ],
    }

    failing_files = [entry for entry in report["files"] if entry["errors"]]

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Validated {report['svg_count']} SVG files under {args.svg_dir}")
        if not report["files"]:
            print("No SVG files found yet.")
        for entry in report["files"]:
            status = "FAIL" if entry["errors"] else "OK"
            print(f"[{status}] {entry['file']} paths={entry['path_count']} commands={entry['path_commands']}")
            for error in entry["errors"]:
                print(f"  error: {error}")
            for warning in entry["warnings"]:
                print(f"  warning: {warning}")

    return 1 if failing_files else 0


if __name__ == "__main__":
    sys.exit(main())
