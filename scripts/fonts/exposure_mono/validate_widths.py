#!/usr/bin/env python3
# @ref LLP 0098#testing-strategy — verify that every encoded glyph in the built mono artifacts still honors the shared cell width

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from fontTools.ttLib import TTFont

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from common import BUILD_DIR, load_config, write_json


def validate_font(font_path: Path, expected_advance: int) -> dict[str, object]:
    font = TTFont(font_path)
    cmap = font.getBestCmap()
    mismatches = []
    for codepoint, glyph_name in sorted(cmap.items()):
        advance, _ = font["hmtx"][glyph_name]
        if advance != expected_advance:
            mismatches.append({"codepoint": f"U+{codepoint:04X}", "glyph_name": glyph_name, "advance": advance})
    return {
        "font": str(font_path),
        "expected_advance": expected_advance,
        "glyphs_checked": len(cmap),
        "mismatches": mismatches,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate monospaced advance widths in the built Exposure Mono fonts.")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero if any encoded glyph has the wrong advance width.")
    args = parser.parse_args()

    config = load_config()
    report = {"styles": {}}
    failures = 0
    for style in config["styles"]:
        font_path = BUILD_DIR / "ttf" / f"ExposureMono-{style['name']}.ttf"
        style_report = validate_font(font_path, config["advance_width"])
        report["styles"][style["name"]] = style_report
        failures += len(style_report["mismatches"])

    write_json(BUILD_DIR / "reports" / "width-report.json", report)
    print(json.dumps(report, indent=2))
    if failures and args.strict:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
