#!/usr/bin/env python3
# @ref LLP 0096#build-pipeline — build renamed Exposure Sans artifacts and validation reports from Inter-derived sources
# @ref LLP 0096#variable-vs-static — keep the variable fonts primary and derive static fallback instances from them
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


# @ref LLP 0158#required-surfaces — Inter attribution is a build gate, not a courtesy.
#
# Name records split into two classes and they are governed by opposite rules:
#
#   Identity records name *this* font. They must not say "Inter", because a
#   modified font that keeps the upstream family name misreports itself to
#   every font-matching system that reads it. This is confusion avoidance, and
#   it is the only reason the rename exists.
#
#   Attribution records credit the upstream authors. They must say "Inter",
#   because OFL 1.1 section 1 requires the original copyright notice to travel
#   with every derivative, and because The Inter Project Authors gave away the
#   work this typeface is built from.
#
# An earlier revision of this script ran a blanket "Inter" -> "Exposure Sans"
# replacement across every record, which satisfied the first rule by violating
# the second. Do not reintroduce that. The two rules are enforced together in
# attribution_report().
ATTRIBUTION_NAME_IDS = {0, 7, 8, 9, 10, 11, 13, 14}
MUST_CREDIT_NAME_IDS = {0, 10, 13}

UPSTREAM_COPYRIGHT = "Copyright (c) 2016 The Inter Project Authors (https://github.com/rsms/inter)"

ATTRIBUTION_STRINGS = {
    0: (
        f"{UPSTREAM_COPYRIGHT}. "
        "Exposure Sans is a modified version of Inter, "
        "copyright (c) 2026 The Expose Project Authors. "
        "Licensed under the SIL Open Font License, Version 1.1."
    ),
    7: (
        "Inter is a trademark of Rasmus Andersson. Exposure Sans is not "
        "affiliated with, sponsored by, or endorsed by the Inter project."
    ),
    8: "The Expose Project Authors",
    9: (
        "Rasmus Andersson and The Inter Project Authors (Inter); "
        "The Expose Project Authors (Exposure Sans modifications)"
    ),
    10: (
        "Exposure Sans is the system sans-serif typeface of Expose. It is a "
        "derivative work of Inter, designed by Rasmus Andersson and The Inter "
        "Project Authors, used and modified under the SIL Open Font License, "
        "Version 1.1. The modifications are changes to vertical proportions, "
        "apertures, spacing, and default character variants; the underlying "
        "design is Inter's. The Inter Project Authors do not endorse this "
        "modification."
    ),
    11: "https://github.com/rsms/inter",
    13: (
        "This Font Software is licensed under the SIL Open Font License, "
        "Version 1.1, available with a FAQ at https://scripts.sil.org/OFL. "
        f"Exposure Sans is derived from Inter, {UPSTREAM_COPYRIGHT}."
    ),
    14: "https://scripts.sil.org/OFL",
}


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
    # Family identity only. The copyright and trademark lines in the upstream
    # source are left exactly as The Inter Project Authors wrote them.
    # @ref LLP 0158#required-surfaces — never rewrite an upstream attribution string
    text = text.replace('"Inter Display"', '"Exposure Sans Display"')
    text = re.sub(r'=\s*Inter;', '= "Exposure Sans";', text)
    text = text.replace('"Inter"', '"Exposure Sans"')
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
        return updated

    name_table = font["name"]
    for record in name_table.names:
        # Attribution records are never transformed — they are replaced wholesale
        # below with strings that credit the upstream authors by name.
        # @ref LLP 0158#required-surfaces — identity renames must not touch credit
        if record.nameID in ATTRIBUTION_NAME_IDS:
            continue
        text = record.toUnicode()
        record.string = transform(text).encode(record.getEncoding())

    for name_id, value in ATTRIBUTION_STRINGS.items():
        name_table.setName(value, name_id, 3, 1, 0x409)
        name_table.setName(value, name_id, 1, 0, 0)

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
    """Enforce both halves of the naming rule.

    Identity records must not claim to be Inter; attribution records must
    credit it. A build that fails either half is not shippable.

    @ref LLP 0158#enforcement — attribution is checked, not just intended
    """
    font = TTFont(font_path)
    name_table = font["name"]

    identity_leaks = sorted(
        {
            f"nameID {record.nameID}: {record.toUnicode()}"
            for record in name_table.names
            if record.nameID not in ATTRIBUTION_NAME_IDS and "Inter" in record.toUnicode()
        }
    )

    missing_credit = []
    for name_id in sorted(MUST_CREDIT_NAME_IDS):
        values = [
            record.toUnicode()
            for record in name_table.names
            if record.nameID == name_id
        ]
        if not values:
            missing_credit.append(f"nameID {name_id} is absent")
        elif not any("Inter" in value for value in values):
            missing_credit.append(f"nameID {name_id} does not credit Inter")

    # Reproduction checks may build into a temporary directory outside the repo.
    try:
        report_path = font_path.resolve().relative_to(REPO_ROOT)
    except ValueError:
        report_path = font_path.resolve()
    return {
        "path": str(report_path),
        "identity_leaks": identity_leaks,
        "missing_attribution": missing_credit,
        "attribution_ok": not identity_leaks and not missing_credit,
        "copyright": next(
            (r.toUnicode() for r in name_table.names if r.nameID == 0), None
        ),
        "sample_names": sorted({r.toUnicode() for r in name_table.names})[:20],
    }


def enforce_attribution(name_tables: list[dict]) -> None:
    """Fail the run if any face does not credit The Inter Project Authors.

    @ref LLP 0158#enforcement — no shippable output without correct attribution
    """
    failed = [entry for entry in name_tables if not entry["attribution_ok"]]
    if failed:
        print("\nAttribution check FAILED:", file=sys.stderr)
        for entry in failed:
            print(f"  {entry['path']}", file=sys.stderr)
            for problem in entry["missing_attribution"] + entry["identity_leaks"]:
                print(f"    - {problem}", file=sys.stderr)
        raise SystemExit(
            "Exposure Sans must credit The Inter Project Authors in every built "
            "face. See LLP 0158."
        )
    print(f"\nAttribution check passed for {len(name_tables)} faces.")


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

    # OFL 1.1 requires the license and its copyright notice to travel with every
    # copy of the font, including derivatives.
    # @ref LLP 0158#required-surfaces — the license ships next to the binaries
    shutil.copyfile(INTER_VENDOR_DIR / "LICENSE.txt", BUILD_DIR / "OFL.txt")

    primary_variable = BUILD_DIR / "ExposureSansVariable.ttf"
    upstream_reference = INTER_VENDOR_DIR / "docs" / "font-files" / "InterVariable.ttf"
    all_faces = (
        [path for path, _ in variable_outputs]
        + cff2_outputs
        + sorted((BUILD_DIR / "static").glob("*.ttf"))
    )
    name_tables = [name_table_report(path) for path in all_faces]
    reports = {
        "metrics": [metric_snapshot(path) for path, _ in variable_outputs],
        "name_tables": name_tables,
        "glyph_coverage": [glyph_coverage_report(primary_variable, upstream_reference)],
        "tabular_figures": [tabular_report(primary_variable, config["tabular_test_pairs"])],
    }

    report_path = REPORT_DIR / "exposure-sans-report.json"
    report_path.write_text(json.dumps(reports, indent=2), encoding="utf-8")

    enforce_attribution(name_tables)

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
    all_faces = sorted(BUILD_DIR.glob("*.ttf")) + sorted(BUILD_DIR.glob("*.otf")) + sorted(
        (BUILD_DIR / "static").glob("*.ttf")
    )
    name_tables = [name_table_report(path) for path in all_faces]
    reports = {
        "metrics": [metric_snapshot(primary_variable)],
        "name_tables": name_tables,
        "glyph_coverage": [glyph_coverage_report(primary_variable, upstream_reference)],
        "tabular_figures": [tabular_report(primary_variable, config["tabular_test_pairs"])],
    }
    report_path = REPORT_DIR / "exposure-sans-report.json"
    report_path.write_text(json.dumps(reports, indent=2), encoding="utf-8")
    enforce_attribution(name_tables)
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
