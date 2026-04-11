#!/usr/bin/env python3
# @ref LLP 0098#build-pipeline — build static Exposure Mono artifacts from the checked-in UFO sources and emit compact machine-readable reports
# @ref LLP 0098#working-decisions — keep the first build path static-first and conservative instead of introducing variable-font complexity too early

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from fontTools.ttLib import TTFont

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from common import BUILD_DIR, SRC_DIR, ensure_dir, load_config, run, venv_tool, write_json


def build_style(source_ufo: Path, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    run(
        [
            sys.executable,
            "-m",
            "fontmake",
            "-u",
            str(source_ufo),
            "-o",
            "ttf",
            "--output-path",
            str(output_path),
            "--no-production-names",
            "--overlaps-backend",
            "pathops",
            "--flatten-components",
        ]
    )


def autohint(font_path: Path) -> None:
    tool = Path(venv_tool("ttfautohint"))
    if tool.exists():
        command = [str(tool)]
    else:
        command = [sys.executable, "-m", "ttfautohint"]
    with tempfile.TemporaryDirectory(prefix="exposure-mono-hint-") as temp_dir:
        hinted = Path(temp_dir) / font_path.name
        run(
            command
            + [
                "--stem-width-mode=nnn",
                "--increase-x-height=0",
                str(font_path),
                str(hinted),
            ]
        )
        shutil.move(str(hinted), str(font_path))


def font_report(font_path: Path) -> dict[str, object]:
    font = TTFont(font_path)
    cmap = font.getBestCmap()
    return {
        "path": str(font_path),
        "glyph_count": len(font.getGlyphOrder()),
        "encoded_glyphs": len(cmap),
        "advance_width_max": font["hhea"].advanceWidthMax,
        "ascender": font["hhea"].ascent,
        "descender": font["hhea"].descent,
        "weight_class": font["OS/2"].usWeightClass,
    }


def run_fontbakery(font_path: Path, report_path: Path) -> None:
    tool = Path(venv_tool("fontbakery"))
    command = [str(tool)] if tool.exists() else [sys.executable, "-m", "fontbakery"]
    completed = subprocess.run(
        command + ["check-universal", str(font_path), "--loglevel", "WARN"],
        text=True,
        capture_output=True,
    )
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text((completed.stdout or "") + (completed.stderr or ""), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build static Exposure Mono fonts from the mono UFO sources.")
    parser.add_argument("--with-autohint", action="store_true", help="Run ttfautohint on the built TTFs.")
    parser.add_argument("--with-fontbakery", action="store_true", help="Capture a FontBakery report for each built style.")
    parser.add_argument("--bootstrap-if-missing", action="store_true", help="Generate the mono bootstrap sources if they do not already exist.")
    args = parser.parse_args()

    config = load_config()
    if args.bootstrap_if_missing and not (SRC_DIR / "ufo" / "ExposureMono-Regular.ufo").exists():
        run([sys.executable, str(SCRIPT_DIR / "bootstrap_sources.py")])

    reports: dict[str, object] = {"styles": {}}
    for style in config["styles"]:
        source_ufo = SRC_DIR / "ufo" / f"ExposureMono-{style['name']}.ufo"
        output_path = BUILD_DIR / "ttf" / f"ExposureMono-{style['name']}.ttf"
        build_style(source_ufo, output_path)
        if args.with_autohint:
            autohint(output_path)
        if args.with_fontbakery:
            run_fontbakery(output_path, BUILD_DIR / "reports" / f"fontbakery-{style['name'].lower()}.txt")
        reports["styles"][style["name"]] = font_report(output_path)

    write_json(BUILD_DIR / "reports" / "build-report.json", reports)
    print(json.dumps(reports, indent=2))


if __name__ == "__main__":
    main()
