#!/usr/bin/env python3
# @ref LLP 0098#metric-framework — derive a concrete 9x15 metric brief from the vendored bitmap source before widening the implementation scope
# @ref LLP 0098#execution-phases — phase 1 starts with a systematic reference study rather than unstructured glyph drawing

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from bdf import parse_bdf
from common import RESEARCH_DIR, format_codepoint, load_config, unicode_name, write_json


def glyph_summary(font, codepoint: int) -> dict[str, object]:
    glyph = font.get(codepoint)
    if glyph is None:
        return {
            "codepoint": format_codepoint(codepoint),
            "char": chr(codepoint),
            "name": unicode_name(codepoint),
            "present": False,
        }
    return {
        "codepoint": format_codepoint(codepoint),
        "char": chr(codepoint),
        "name": unicode_name(codepoint),
        "present": True,
        "dwidth": glyph.dwidth,
        "bbx": [glyph.bbx_width, glyph.bbx_height, glyph.bbx_xoff, glyph.bbx_yoff],
        "active_bounds": list(glyph.active_bounds) if glyph.active_bounds else None,
        "pixel_count": glyph.pixel_count,
    }


def build_markdown(summary: dict[str, object], control_rows: list[dict[str, object]]) -> str:
    lines = [
        "# 9x15 Metric Summary",
        "",
        "This file is generated from the vendored 9x15 BDF source.",
        "",
        f"- glyphs parsed: {summary['glyph_count']}",
        f"- printable ASCII coverage: {summary['ascii_present']} / {summary['ascii_total']}",
        f"- font bounding box: {summary['font_bbox']}",
        f"- dominant device width: {summary['dominant_dwidth']}",
        f"- average ASCII lit pixels: {summary['ascii_pixel_mean']:.2f}",
        f"- median ASCII lit pixels: {summary['ascii_pixel_median']:.2f}",
        f"- proposed UPM scaffold: {summary['proposed_upm']}",
        f"- proposed advance width: {summary['proposed_advance_width']}",
        "",
        "## Control Glyphs",
        "",
        "| Codepoint | Glyph | Pixels | Bounds |",
        "| --- | --- | ---: | --- |",
    ]
    for row in control_rows:
        if not row["present"]:
            lines.append(f"| {row['codepoint']} | {row['char']} | missing | missing |")
            continue
        lines.append(
            f"| {row['codepoint']} | {row['char']} | {row['pixel_count']} | {row['active_bounds']} |"
        )
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract metric and glyph-study reports from the vendored 9x15 BDF.")
    parser.add_argument(
        "--bdf",
        type=Path,
        default=Path("fonts/exposure-mono/refs/9x15/9x15.bdf"),
        help="Path to the vendored 9x15 BDF.",
    )
    args = parser.parse_args()

    config = load_config()
    font = parse_bdf(args.bdf)
    ascii_codepoints = list(range(32, 127))
    ascii_glyphs = [font.get(codepoint) for codepoint in ascii_codepoints if font.get(codepoint) is not None]
    ascii_pixel_counts = [glyph.pixel_count for glyph in ascii_glyphs]
    dwidths = [glyph.dwidth for glyph in font.glyphs.values()]
    control_rows = [glyph_summary(font, codepoint) for codepoint in config["control_codepoints"]]

    summary = {
        "glyph_count": len(font.glyphs),
        "ascii_total": len(ascii_codepoints),
        "ascii_present": len(ascii_glyphs),
        "font_bbox": list(font.font_bbox),
        "dominant_dwidth": statistics.mode(dwidths) if dwidths else config["analysis_grid"]["columns"],
        "ascii_pixel_mean": statistics.mean(ascii_pixel_counts) if ascii_pixel_counts else 0.0,
        "ascii_pixel_median": statistics.median(ascii_pixel_counts) if ascii_pixel_counts else 0.0,
        "proposed_upm": config["upm"],
        "proposed_advance_width": config["advance_width"],
        "control_rows": control_rows,
    }

    metrics_dir = RESEARCH_DIR / "metrics"
    write_json(metrics_dir / "9x15-summary.json", summary)
    (metrics_dir / "9x15-summary.md").write_text(build_markdown(summary, control_rows), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
