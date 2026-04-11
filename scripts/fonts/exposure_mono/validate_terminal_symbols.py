#!/usr/bin/env python3
# @ref LLP 0098#quality-gates — report the state of terminal-geometry coverage separately from basic ASCII so terminal-readiness stays visible

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

from fontTools.ttLib import TTFont

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from common import BUILD_DIR, expand_coverage_entries, load_config, write_json


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate and report terminal-symbol readiness for Exposure Mono.")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero if any Tier C terminal geometry glyph is missing.")
    args = parser.parse_args()

    config = load_config()
    entries = [entry for entry in expand_coverage_entries(config) if entry.tier == "C"]
    font = TTFont(BUILD_DIR / "ttf" / "ExposureMono-Regular.ttf")
    cmap = font.getBestCmap()

    report: dict[str, dict[str, object]] = defaultdict(lambda: {"present": 0, "missing": 0, "total": 0})
    missing_total = 0
    for entry in entries:
        category = report[entry.category]
        category["total"] += 1
        if entry.codepoint in cmap:
            glyph_name = cmap[entry.codepoint]
            advance, _ = font["hmtx"][glyph_name]
            category["present"] += 1 if advance == config["advance_width"] else 0
            if advance != config["advance_width"]:
                category.setdefault("width_mismatches", []).append(f"U+{entry.codepoint:04X}")
        else:
            category["missing"] += 1
            missing_total += 1

    write_json(BUILD_DIR / "reports" / "terminal-report.json", report)
    print(json.dumps(report, indent=2))
    if args.strict and missing_total:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
