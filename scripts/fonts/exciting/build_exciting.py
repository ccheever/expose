#!/usr/bin/env python3
# @ref LLP 0164#part-1--layout — one candidate id owns its UFO and static TTF outputs
# @ref LLP 0164#part-4--gates — validation reports geometry, shaping stability, and provenance together

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Mapping, Optional, Sequence, Tuple, Union

from fontTools.misc.timeTools import timestampSinceEpoch
from fontTools.ttLib import TTFont
import uharfbuzz as hb

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import expand
import provenance
import v17_spacing


REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CONFIG = REPO_ROOT / "fonts" / "exciting" / "config" / "build-config.json"
DEFAULT_SKELETON_DIR = REPO_ROOT / "fonts" / "exciting" / "skeletons"
BUILD_ROOT = REPO_ROOT / "fonts" / "exciting" / "build"
REPORT_PATH = REPO_ROOT / "fonts" / "exciting" / "reports" / "exciting-report.json"
UFO_NAME = "Exciting-Regular.ufo"
TTF_NAME = "Exciting-Regular.ttf"
FIXED_UNIX_TIMESTAMP = 1767225600  # 2026-01-01T00:00:00Z


def run(cmd: Sequence[str], cwd: Optional[Path] = None, allow_failure: bool = False) -> subprocess.CompletedProcess[str]:
    rendered = [str(part) for part in cmd]
    print("+", " ".join(rendered))
    completed = subprocess.run(
        rendered,
        cwd=str(cwd) if cwd else None,
        text=True,
        capture_output=True,
    )
    if completed.stdout:
        print(completed.stdout.rstrip())
    if completed.stderr:
        print(completed.stderr.rstrip(), file=sys.stderr)
    if completed.returncode != 0 and not allow_failure:
        raise SystemExit(completed.returncode)
    return completed


def venv_tool(name: str) -> str:
    return str(Path(sys.executable).resolve().parent / name)


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")


def candidate_id(candidate: Optional[Union[Path, str, Mapping[str, object]]], explicit_id: Optional[str] = None) -> str:
    if explicit_id:
        identifier = explicit_id
    elif candidate is None or isinstance(candidate, Mapping):
        identifier = "default"
    else:
        identifier = Path(candidate).stem
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", identifier):
        raise expand.ExpansionError(f"candidate id {identifier!r} is not filesystem-safe")
    return identifier


def output_paths(build_root: Path, identifier: str) -> Tuple[Path, Path]:
    directory = build_root / identifier
    return directory / UFO_NAME, directory / TTF_NAME


def expand_ufo(
    config_path: Union[Path, str] = DEFAULT_CONFIG,
    candidate: Optional[Union[Path, str, Mapping[str, object]]] = None,
    skeleton_dir: Union[Path, str] = DEFAULT_SKELETON_DIR,
    build_root: Path = BUILD_ROOT,
    identifier: Optional[str] = None,
    glyph_names: Optional[Sequence[str]] = None,
) -> Tuple[Path, list, dict, dict]:
    resolved_id = candidate_id(candidate, identifier)
    glyphs, knobs, config = expand.expand_all(
        config_path,
        candidate,
        skeleton_dir,
        include_context=True,
        glyph_names=glyph_names,
    )
    ufo_path, _ = output_paths(build_root, resolved_id)
    expand.write_ufo(ufo_path, glyphs, knobs, config)
    if config.get("features_v17"):
        import v17_features
        v17_features.apply(ufo_path, glyphs, knobs, config, Path(skeleton_dir).parent / "accents")
    if config.get("features_v18"):
        import v18_features
        v18_features.apply(ufo_path, knobs, config)
    spacing_report = v17_spacing.apply(ufo_path, config)
    if spacing_report:
        print(f"Spacing safety: {len(spacing_report['fixes'])} corrections across {spacing_report['pairs_checked']} pairs")
    print(f"Expanded {len(glyphs)} skeleton glyphs plus space to {ufo_path}")
    return ufo_path, glyphs, knobs, config


def _set_name(name_table, name_id: int, value: str) -> None:
    name_table.setName(value, name_id, 3, 1, 0x409)
    name_table.setName(value, name_id, 1, 0, 0)


def font_names(config: Optional[Mapping[str, object]] = None) -> Tuple[dict, float]:
    """Name records and head.fontRevision for the configured style and revision."""

    config = config or {}
    style = expand.font_style(config)
    description = ("Exciting is an original design inspired by, and not derived from, "
                   "Susan Kare's Chicago. Expose's display typeface.")
    if config.get("font_revision") is None:
        # The v1-v15 records, kept so historical sources rebuild byte for byte.
        version, unique, revision = "Version 0.1.0", "0.1.0", 0.1
    else:
        major, minor = expand.font_version(config)
        revision = major + minor / 1000.0
        version, unique = f"Version {revision:.3f}", f"{revision:.3f}"
    # @ref LLP 0164#v16-spacing-punctuation-colour-and-coverage — a single Black style is named as a non-RIBBI style of family Exciting
    legacy_family = "Exciting" if style == "Regular" else f"Exciting {style}"
    full_name = f"Exciting {style}"
    names = {
        0: expand.COPYRIGHT,
        1: legacy_family,
        2: "Regular",
        3: f"{unique};EXPO;Exciting-{style}",
        4: full_name,
        5: version,
        6: f"Exciting-{style}",
        8: "Expose",
        9: "Expose",
        10: description,
        16: "Exciting",
        17: style,
    }
    return names, revision


def normalize_ttf(ttf_path: Path, config: Optional[Mapping[str, object]] = None) -> None:
    font = TTFont(ttf_path, recalcTimestamp=False)
    name_table = font["name"]
    names, revision = font_names(config)
    for name_id in sorted(names):
        _set_name(name_table, name_id, names[name_id])

    if "OS/2" in font:
        os2 = font["OS/2"]
        os2.fsSelection |= 1 << 7
        os2.usWinAscent = max(os2.usWinAscent, font["head"].yMax)
        os2.usWinDescent = max(os2.usWinDescent, abs(font["head"].yMin))
    fixed_font_timestamp = timestampSinceEpoch(FIXED_UNIX_TIMESTAMP)
    font["head"].fontRevision = revision
    font["head"].created = fixed_font_timestamp
    font["head"].modified = fixed_font_timestamp
    font.recalcTimestamp = False
    font.save(ttf_path, reorderTables=True)


def build_ttf(ufo_path: Path, ttf_path: Path, config: Optional[Mapping[str, object]] = None) -> Path:
    if not ufo_path.exists():
        raise expand.ExpansionError(f"UFO does not exist: {ufo_path}; run the expand subcommand first")
    ttf_path.parent.mkdir(parents=True, exist_ok=True)
    run(
        [
            sys.executable,
            "-m",
            "fontmake",
            "-u",
            str(ufo_path),
            "-o",
            "ttf",
            "--output-path",
            str(ttf_path),
            "--overlaps-backend",
            "pathops",
            "--no-autohint",
        ],
        cwd=REPO_ROOT,
    )
    normalize_ttf(ttf_path, config)
    print(f"Built static TTF {ttf_path}")
    return ttf_path


def _font_relative(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(REPO_ROOT))
    except ValueError:
        return str(path.resolve())


def _glyph_report(font: TTFont) -> list:
    glyf = font["glyf"]
    hmtx = font["hmtx"]
    reports = []
    for name in font.getGlyphOrder():
        glyph = glyf[name]
        glyph.recalcBounds(glyf)
        has_bounds = hasattr(glyph, "xMin")
        contour_count = glyph.numberOfContours
        if contour_count < 0:
            contour_count = len(glyph.getCoordinates(glyf)[2])
        reports.append(
            {
                "advance": hmtx[name][0],
                "bbox": [glyph.xMin, glyph.yMin, glyph.xMax, glyph.yMax] if has_bounds else None,
                "contours": contour_count,
                "glyph": name,
                "left_sidebearing": hmtx[name][1],
            }
        )
    return reports


def _load_hb_font(font_path: Path) -> hb.Font:
    face = hb.Face(font_path.read_bytes())
    font = hb.Font(face)
    font.scale = (face.upem, face.upem)
    return font


def shape_width(font_path: Path, text: str) -> int:
    font = _load_hb_font(font_path)
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    hb.shape(font, buffer, {"tnum": 1})
    return sum(position.x_advance for position in buffer.glyph_positions)


def _tabular_report(font_path: Path, pairs: Sequence[Sequence[str]]) -> list:
    reports = []
    for pair in pairs:
        if len(pair) != 2:
            raise expand.ExpansionError(f"tabular pair must have two strings, got {pair!r}")
        before, after = pair
        widths = [shape_width(font_path, before), shape_width(font_path, after)]
        reports.append({"before": before, "after": after, "widths": widths, "stable": widths[0] == widths[1]})
    return reports


def validate_ttf(
    ttf_path: Path,
    config: Mapping[str, object],
    report_path: Path = REPORT_PATH,
    skeleton_dir: Path = DEFAULT_SKELETON_DIR,
    run_provenance: bool = True,
    identifier: str = "default",
) -> dict:
    if not ttf_path.exists():
        raise expand.ExpansionError(f"TTF does not exist: {ttf_path}; run the build subcommand first")
    if run_provenance:
        provenance.assert_provenance(skeleton_dir=skeleton_dir)
    font = TTFont(ttf_path)
    os2 = font["OS/2"]
    hhea = font["hhea"]
    head = font["head"]
    tabular = config.get("tabular", {})
    if not isinstance(tabular, dict) or not isinstance(tabular.get("pairs"), list):
        raise expand.ExpansionError("config: tabular.pairs must be an array")
    names = sorted({record.toUnicode() for record in font["name"].names})
    if expand.COPYRIGHT not in names:
        raise expand.ExpansionError("TTF name table is missing the required Exciting copyright string")
    report = {
        "candidate": identifier,
        "font": _font_relative(ttf_path),
        "glyphs": _glyph_report(font),
        "metrics": {
            "cap_height": getattr(os2, "sCapHeight", None),
            "fs_selection": os2.fsSelection,
            "hhea_ascender": hhea.ascent,
            "hhea_descender": hhea.descent,
            "hhea_line_gap": hhea.lineGap,
            "typo_ascender": os2.sTypoAscender,
            "typo_descender": os2.sTypoDescender,
            "typo_line_gap": os2.sTypoLineGap,
            "units_per_em": head.unitsPerEm,
            "win_ascent": os2.usWinAscent,
            "win_descent": os2.usWinDescent,
            "x_height": getattr(os2, "sxHeight", None),
        },
        "names": names,
        "provenance": {"passed": True if run_provenance else None},
        "tabular_pairs": _tabular_report(ttf_path, tabular["pairs"]),
    }
    write_json(report_path, report)
    print(f"Validated {ttf_path}; report written to {report_path}")
    return report


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Expand, build, and validate the Exciting display typeface.")
    parser.add_argument("command", choices=["expand", "build", "validate", "all"])
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--id", dest="identifier")
    parser.add_argument("--skeleton-dir", type=Path, default=DEFAULT_SKELETON_DIR)
    parser.add_argument("--glyphs", help="comma-separated glyph names to expand, for example H,O,n,o")
    parser.add_argument("--build-root", type=Path, default=BUILD_ROOT)
    parser.add_argument("--report", type=Path, default=REPORT_PATH)
    parser.add_argument(
        "--enforce-gates",
        action="store_true",
        help="after validate, run gates.py for the stage_control inventory and propagate failures",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    try:
        if args.enforce_gates and args.command not in {"validate", "all"}:
            raise expand.ExpansionError("--enforce-gates is only valid with validate or all")
        config = expand.load_config(args.config)
        glyph_names = expand.parse_glyph_names(args.glyphs)
        identifier = candidate_id(args.candidate, args.identifier)
        ufo_path, ttf_path = output_paths(args.build_root, identifier)
        if args.command in {"expand", "all"}:
            ufo_path, _, _, config = expand_ufo(
                args.config,
                args.candidate,
                args.skeleton_dir,
                args.build_root,
                identifier,
                glyph_names,
            )
        if args.command in {"build", "all"}:
            build_ttf(ufo_path, ttf_path, config)
        if args.command in {"validate", "all"}:
            validate_ttf(ttf_path, config, args.report, args.skeleton_dir, run_provenance=True, identifier=identifier)
            if args.enforce_gates:
                run(
                    [
                        sys.executable,
                        str(SCRIPT_DIR / "gates.py"),
                        "--font",
                        str(ttf_path),
                        "--config",
                        str(args.config),
                        "--stages",
                        "stage_control",
                    ],
                    cwd=REPO_ROOT,
                )
    except provenance.ProvenanceError as error:
        print("Exciting provenance gate FAILED:", file=sys.stderr)
        for violation in error.violations:
            print(f"  - {violation}", file=sys.stderr)
        raise SystemExit(2)
    except (expand.ExpansionError, OSError, json.JSONDecodeError) as error:
        print(f"Exciting build failed: {error}", file=sys.stderr)
        raise SystemExit(2)


if __name__ == "__main__":
    main()
