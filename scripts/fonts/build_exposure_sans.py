#!/usr/bin/env python3
# @ref LLP 0096#build-pipeline — build renamed Exposure Sans artifacts and validation reports from Inter-derived sources
# @ref LLP 0096#variable-font-vs-static-instances-decision — keep the variable fonts primary and derive static fallback instances from them
# @ref LLP 0006#rendering-configuration — keep hinting conservative and optional rather than forcing aggressive post-processing

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
import uharfbuzz as hb


REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = REPO_ROOT / "fonts" / "exposure-sans" / "config" / "build-config.json"
INTER_VENDOR_DIR = REPO_ROOT / "vendor" / "inter"
EXPOSURE_DIR = REPO_ROOT / "fonts" / "exposure-sans"
SOURCE_DIR = EXPOSURE_DIR / "src"
BUILD_DIR = EXPOSURE_DIR / "build"
REPORT_DIR = REPO_ROOT / "fonts" / "exposure-sans" / "reports"


@dataclass(frozen=True)
class SourcePackage:
    upstream: str
    local: str
    italic: bool


WEIGHT_NAMES = [
    (100, "Thin"),
    (200, "ExtraLight"),
    (300, "Light"),
    (400, "Regular"),
    (500, "Medium"),
    (600, "SemiBold"),
    (700, "Bold"),
    (800, "ExtraBold"),
    (900, "Black"),
]


def run(cmd: list[str], cwd: Path | None = None, allow_failure: bool = False) -> subprocess.CompletedProcess[str]:
    print("+", " ".join(str(part) for part in cmd))
    completed = subprocess.run(
        cmd,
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
    return str(Path(sys.executable).parent / name)


def load_config(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def ensure_repo(url: str, refresh: bool = False) -> None:
    if INTER_VENDOR_DIR.exists():
        if refresh:
            run(["git", "-C", str(INTER_VENDOR_DIR), "pull", "--ff-only"])
        return
    INTER_VENDOR_DIR.parent.mkdir(parents=True, exist_ok=True)
    run(["git", "clone", "--depth", "1", url, str(INTER_VENDOR_DIR)])


def replace_source_strings(text: str) -> str:
    text = text.replace('"Inter Display"', '"Exposure Sans Display"')
    text = re.sub(r'=\s*Inter;', '= "Exposure Sans";', text)
    text = text.replace('"Inter"', '"Exposure Sans"')
    text = text.replace(
        "Copyright 2016 The Inter Project Authors",
        "Copyright 2016 The upstream font authors and Expose contributors",
    )
    text = text.replace(
        "Inter UI and Inter is a trademark of rsms.",
        "Exposure Sans is an Expose system font build.",
    )
    return text


def rewrite_text_file(path: Path) -> None:
    original = path.read_text(encoding="utf-8")
    updated = replace_source_strings(original)
    if updated != original:
        path.write_text(updated, encoding="utf-8")


def prepare_source_tree(config: dict, force: bool = False) -> List[SourcePackage]:
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    feature_src = INTER_VENDOR_DIR / "src" / "features"
    feature_dst = SOURCE_DIR / "features"
    if feature_dst.exists() and force:
        shutil.rmtree(feature_dst)
    if not feature_dst.exists():
        shutil.copytree(feature_src, feature_dst)

    packages = []
    for item in config["source_packages"]:
        upstream = INTER_VENDOR_DIR / "src" / item["upstream"]
        local = SOURCE_DIR / item["local"]
        if local.exists() and force:
            shutil.rmtree(local)
        if not local.exists():
            shutil.copytree(upstream, local)
        fontinfo = local / "fontinfo.plist"
        if fontinfo.exists():
            rewrite_text_file(fontinfo)
        packages.append(SourcePackage(item["upstream"], item["local"], item["italic"]))
    return packages


def ensure_clean_dir(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


def build_variable_font(source: Path, output_path: Path, fmt: str) -> None:
    shared_args = [
        "--overlaps-backend",
        "pathops",
        "--flatten-components",
        "--no-autohint",
        "--production-names",
    ]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    direct_result = run(
        [
            sys.executable,
            "-m",
            "fontmake",
            "-g",
            str(source),
            "-o",
            fmt,
            "--output-path",
            str(output_path),
            *shared_args,
        ],
        cwd=REPO_ROOT,
        allow_failure=True,
    )
    if direct_result.returncode == 0:
        return

    glyphs_dir = BUILD_DIR / "intermediate" / "glyphs"
    glyphs_dir.mkdir(parents=True, exist_ok=True)
    glyphspkg_bin = Path(sys.executable).parent / "glyphspkg"
    run([str(glyphspkg_bin), "-o", str(glyphs_dir), str(source)], cwd=REPO_ROOT)
    glyphs_file = glyphs_dir / f"{source.stem}.glyphs"
    run(
        [
            sys.executable,
            "-m",
            "fontmake",
            "-g",
            str(glyphs_file),
            "-o",
            fmt,
            "--output-path",
            str(output_path),
            *shared_args,
        ],
        cwd=REPO_ROOT,
    )


def rename_font_names(font_path: Path, family_name: str, italic: bool, style_name: str | None = None) -> None:
    font = TTFont(font_path)

    def transform(value: str) -> str:
        updated = value
        replacements = [
            ("Inter Display", family_name),
            ("InterVariableItalic", "ExposureSansVariableItalic"),
            ("InterVariable", "ExposureSansVariable"),
            ("InterDisplay", "ExposureSansDisplay"),
            ("Inter", family_name),
            ("RSMS", "EXPO"),
        ]
        for old, new in replacements:
            updated = updated.replace(old, new)
        updated = updated.replace("The Exposure Sans Project Authors", "The upstream font authors and Expose contributors")
        updated = updated.replace(
            "Exposure Sans UI and Exposure Sans is a trademark of rsms.",
            "Exposure Sans is an Expose system font build.",
        )
        updated = updated.replace(
            "Exposure Sans is a trademark of rsms.",
            "Exposure Sans is an Expose system font build.",
        )
        return updated

    name_table = font["name"]
    for record in name_table.names:
        text = record.toUnicode()
        record.string = transform(text).encode(record.getEncoding())

    family_record = family_name
    subfamily_record = style_name or ("Italic" if italic else "Regular")
    full_record = family_record if subfamily_record == "Regular" else f"{family_record} {subfamily_record}"
    ps_prefix = "ExposureSansVariableItalic" if italic else "ExposureSansVariable"
    if style_name and style_name not in {"Regular", "Italic"}:
        ps_full = f"ExposureSans-{style_name.replace(' ', '')}"
    else:
        ps_full = "ExposureSans-Italic" if italic else "ExposureSans-Regular"

    name_table.setName(family_record, 1, 3, 1, 0x409)
    name_table.setName(subfamily_record, 2, 3, 1, 0x409)
    name_table.setName(full_record, 4, 3, 1, 0x409)
    name_table.setName(ps_full, 6, 3, 1, 0x409)
    name_table.setName(family_record, 16, 3, 1, 0x409)
    name_table.setName(subfamily_record, 17, 3, 1, 0x409)
    if "fvar" in font:
        name_table.setName(ps_prefix, 25, 3, 1, 0x409)

    if "OS/2" in font:
        font["OS/2"].fsSelection |= (1 << 7)
        if "head" in font:
            font["OS/2"].usWinAscent = max(font["OS/2"].usWinAscent, font["head"].yMax)
            font["OS/2"].usWinDescent = max(font["OS/2"].usWinDescent, abs(font["head"].yMin))
    if "head" in font:
        font["head"].fontRevision = max(font["head"].fontRevision, 1.0)

    font.save(font_path)


def instantiate_static_instance(
    variable_path: Path,
    output_path: Path,
    weight: int,
    opsz: float,
    family_name: str,
    italic: bool,
    style_name: str,
) -> None:
    font = TTFont(variable_path)
    static_font = instantiateVariableFont(font, {"wght": weight, "opsz": opsz}, inplace=False)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    static_font.save(output_path)
    rename_font_names(output_path, family_name=family_name, italic=italic, style_name=style_name)


def maybe_autohint(ttf_path: Path) -> None:
    result = run(
        [
            sys.executable,
            "-m",
            "ttfautohint",
            "--stem-width-mode=nnn",
            "--increase-x-height=0",
            "--no-info",
            str(ttf_path),
            str(ttf_path.with_suffix(".hinted.ttf")),
        ],
        cwd=REPO_ROOT,
        allow_failure=True,
    )
    hinted_path = ttf_path.with_suffix(".hinted.ttf")
    if result.returncode == 0 and hinted_path.exists():
        hinted_path.replace(ttf_path)


def metric_snapshot(font_path: Path) -> dict:
    font = TTFont(font_path)
    os2 = font["OS/2"]
    hhea = font["hhea"]
    head = font["head"]
    return {
        "path": str(font_path.relative_to(REPO_ROOT)),
        "units_per_em": head.unitsPerEm,
        "sTypoAscender": os2.sTypoAscender,
        "sTypoDescender": os2.sTypoDescender,
        "sTypoLineGap": os2.sTypoLineGap,
        "sxHeight": getattr(os2, "sxHeight", None),
        "sCapHeight": getattr(os2, "sCapHeight", None),
        "hheaAscent": hhea.ascent,
        "hheaDescent": hhea.descent,
        "hheaLineGap": hhea.lineGap,
        "usWinAscent": os2.usWinAscent,
        "usWinDescent": os2.usWinDescent,
    }


def name_table_report(font_path: Path) -> dict:
    font = TTFont(font_path)
    values = sorted({record.toUnicode() for record in font["name"].names})
    contains_inter = [value for value in values if "Inter" in value]
    return {
        "path": str(font_path.relative_to(REPO_ROOT)),
        "contains_inter_strings": contains_inter,
        "sample_names": values[:20],
    }


def load_hb_font(font_path: Path) -> hb.Font:
    font_bytes = font_path.read_bytes()
    face = hb.Face(font_bytes)
    font = hb.Font(face)
    upem = face.upem
    font.scale = (upem, upem)
    return font


def shape_width(font_path: Path, text: str, features: dict[str, int] | None = None) -> int:
    hb_font = load_hb_font(font_path)
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    hb.shape(hb_font, buffer, features or {})
    return sum(position.x_advance for position in buffer.glyph_positions)


def tabular_report(font_path: Path, pairs: list[list[str]]) -> dict:
    digits = {}
    for digit in "0123456789:.":
        digits[digit] = {
            "default_width": shape_width(font_path, digit),
            "tnum_width": shape_width(font_path, digit, {"tnum": 1}),
        }
    pair_reports = []
    for before, after in pairs:
        pair_reports.append(
            {
                "before": before,
                "after": after,
                "default_widths": [shape_width(font_path, before), shape_width(font_path, after)],
                "tnum_widths": [
                    shape_width(font_path, before, {"tnum": 1}),
                    shape_width(font_path, after, {"tnum": 1}),
                ],
            }
        )
    return {
        "path": str(font_path.relative_to(REPO_ROOT)),
        "glyph_widths": digits,
        "pairs": pair_reports,
    }


def glyph_coverage_report(font_path: Path, upstream_font_path: Path) -> dict:
    font = TTFont(font_path)
    upstream = TTFont(upstream_font_path)
    font_cmap = set(font.getBestCmap().keys())
    upstream_cmap = set(upstream.getBestCmap().keys())
    missing = sorted(upstream_cmap - font_cmap)
    extra = sorted(font_cmap - upstream_cmap)
    return {
        "path": str(font_path.relative_to(REPO_ROOT)),
        "upstream_reference": str(upstream_font_path.relative_to(REPO_ROOT)),
        "missing_count": len(missing),
        "extra_count": len(extra),
        "missing_sample": [f"U+{codepoint:04X}" for codepoint in missing[:20]],
        "extra_sample": [f"U+{codepoint:04X}" for codepoint in extra[:20]],
    }


def maybe_run_fontbakery(font_path: Path, report_path: Path) -> None:
    result = run(
        [
            venv_tool("fontbakery"),
            "check-universal",
            str(font_path),
            "--loglevel",
            "WARN",
        ],
        cwd=REPO_ROOT,
        allow_failure=True,
    )
    report_path.write_text(
        (result.stdout or "") + ("\n" if result.stderr else "") + (result.stderr or ""),
        encoding="utf-8",
    )


def build_all(config: dict, refresh_vendor: bool = False, force_source: bool = False) -> None:
    ensure_repo(config["inter_repo_url"], refresh=refresh_vendor)
    packages = prepare_source_tree(config, force=force_source)

    ensure_clean_dir(BUILD_DIR)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    variable_outputs: list[tuple[Path, bool]] = []
    cff2_outputs: list[Path] = []
    family_name = config["family_name"]
    opsz_for_static = config.get("static_opsz", 14)

    for package in packages:
        source_path = SOURCE_DIR / package.local
        variable_name = "ExposureSansVariableItalic.ttf" if package.italic else "ExposureSansVariable.ttf"
        cff2_name = "ExposureSansVariableItalic.otf" if package.italic else "ExposureSansVariable.otf"
        variable_path = BUILD_DIR / variable_name
        cff2_path = BUILD_DIR / cff2_name
        build_variable_font(source_path, variable_path, "variable")
        build_variable_font(source_path, cff2_path, "variable-cff2")
        rename_font_names(variable_path, family_name=family_name, italic=package.italic)
        rename_font_names(cff2_path, family_name=family_name, italic=package.italic)
        variable_outputs.append((variable_path, package.italic))
        cff2_outputs.append(cff2_path)

        static_dir = BUILD_DIR / "static"
        for weight, label in WEIGHT_NAMES:
            style_name = f"{label} Italic" if package.italic and label != "Regular" else ("Italic" if package.italic else label)
            if package.italic:
                file_stem = "Italic" if label == "Regular" else f"{label}Italic"
            else:
                file_stem = label
            file_name = f"ExposureSans-{file_stem}.ttf"
            output_path = static_dir / file_name
            instantiate_static_instance(
                variable_path=variable_path,
                output_path=output_path,
                weight=weight,
                opsz=opsz_for_static,
                family_name=family_name,
                italic=package.italic,
                style_name=style_name,
            )
            maybe_autohint(output_path)

    primary_variable = BUILD_DIR / "ExposureSansVariable.ttf"
    upstream_reference = INTER_VENDOR_DIR / "docs" / "font-files" / "InterVariable.ttf"
    reports = {
        "metrics": [metric_snapshot(path) for path, _ in variable_outputs],
        "name_tables": [name_table_report(path) for path, _ in variable_outputs] + [name_table_report(path) for path in cff2_outputs],
        "glyph_coverage": [glyph_coverage_report(primary_variable, upstream_reference)],
        "tabular_figures": [tabular_report(primary_variable, config["tabular_test_pairs"])],
    }

    report_path = REPORT_DIR / "exposure-sans-report.json"
    report_path.write_text(json.dumps(reports, indent=2), encoding="utf-8")
    maybe_run_fontbakery(primary_variable, REPORT_DIR / "fontbakery.txt")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build and validate Exposure Sans assets.")
    parser.add_argument("command", choices=["fetch", "prepare-source", "build", "validate", "all"])
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--refresh-vendor", action="store_true")
    parser.add_argument("--force-source", action="store_true")
    return parser.parse_args()


def validate_only(config: dict) -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    primary_variable = BUILD_DIR / "ExposureSansVariable.ttf"
    upstream_reference = INTER_VENDOR_DIR / "docs" / "font-files" / "InterVariable.ttf"
    reports = {
        "metrics": [metric_snapshot(primary_variable)],
        "name_tables": [name_table_report(primary_variable)],
        "glyph_coverage": [glyph_coverage_report(primary_variable, upstream_reference)],
        "tabular_figures": [tabular_report(primary_variable, config["tabular_test_pairs"])],
    }
    report_path = REPORT_DIR / "exposure-sans-report.json"
    report_path.write_text(json.dumps(reports, indent=2), encoding="utf-8")
    maybe_run_fontbakery(primary_variable, REPORT_DIR / "fontbakery.txt")


def main() -> None:
    args = parse_args()
    config = load_config(args.config)

    if args.command == "fetch":
        ensure_repo(config["inter_repo_url"], refresh=args.refresh_vendor)
        return
    if args.command == "prepare-source":
        ensure_repo(config["inter_repo_url"], refresh=args.refresh_vendor)
        prepare_source_tree(config, force=args.force_source)
        return
    if args.command in {"build", "all"}:
        build_all(config, refresh_vendor=args.refresh_vendor, force_source=args.force_source)
        return
    if args.command == "validate":
        validate_only(config)
        return


if __name__ == "__main__":
    main()
