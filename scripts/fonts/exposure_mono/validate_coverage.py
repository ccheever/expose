#!/usr/bin/env python3
# @ref LLP 0098#testing-strategy — report tier-by-tier coverage so the mono workspace can distinguish between the build being healthy and the glyph program being complete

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
    parser = argparse.ArgumentParser(description="Validate tier coverage for the built Exposure Mono Regular font.")
    parser.add_argument("--require-tiers", nargs="*", default=[], help="Tiers that must be complete for the command to exit successfully.")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero if any required tier is incomplete.")
    args = parser.parse_args()

    config = load_config()
    entries = expand_coverage_entries(config)
    font = TTFont(BUILD_DIR / "ttf" / "ExposureMono-Regular.ttf")
    present = set(font.getBestCmap())

    tier_stats: dict[str, dict[str, object]] = defaultdict(lambda: {"present": 0, "missing": 0, "total": 0, "missing_codepoints": []})
    for entry in entries:
        tier_stat = tier_stats[entry.tier]
        tier_stat["total"] += 1
        if entry.codepoint in present:
            tier_stat["present"] += 1
        else:
            tier_stat["missing"] += 1
            if len(tier_stat["missing_codepoints"]) < 40:
                tier_stat["missing_codepoints"].append(f"U+{entry.codepoint:04X}")

    report = {"tiers": tier_stats}
    write_json(BUILD_DIR / "reports" / "coverage-report.json", report)
    print(json.dumps(report, indent=2))

    if args.strict:
        for tier in args.require_tiers:
            stats = tier_stats.get(tier, {"missing": 1})
            if stats["missing"]:
                raise SystemExit(1)


if __name__ == "__main__":
    main()
