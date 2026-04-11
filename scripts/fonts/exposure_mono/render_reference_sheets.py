#!/usr/bin/env python3
# @ref LLP 0098#review-protocol — generate fixed 9x15 review sheets so the control glyph study stays visual and repeatable
# @ref LLP 0098#execution-phases — provide the review artifacts needed at the reference-brief checkpoint

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from bdf import parse_bdf, row_to_bits
from common import RESEARCH_DIR, format_codepoint, load_config


def render_glyph(draw: ImageDraw.ImageDraw, glyph, x: int, y: int, scale: int, fg: tuple[int, int, int]) -> None:
    if glyph is None:
        return
    for row_index, row in enumerate(glyph.bitmap_rows):
        bits = row_to_bits(row, glyph.bbx_width)
        for col_index, bit in enumerate(bits):
            if not bit:
                continue
            global_col = glyph.bbx_xoff + col_index
            top_padding = 15 - (glyph.bbx_yoff + glyph.bbx_height + 2)
            global_row = top_padding + row_index
            draw.rectangle(
                (
                    x + global_col * scale,
                    y + global_row * scale,
                    x + (global_col + 1) * scale - 1,
                    y + (global_row + 1) * scale - 1,
                ),
                fill=fg,
            )


def make_sheet(codepoints: list[int], font, path: Path, title: str, scale: int = 8) -> None:
    columns = 4
    rows = math.ceil(len(codepoints) / columns)
    cell_w = 9 * scale + 120
    cell_h = 15 * scale + 50
    margin = 24
    image = Image.new("RGB", (margin * 2 + columns * cell_w, margin * 2 + rows * cell_h + 40), (245, 245, 245))
    draw = ImageDraw.Draw(image)
    label_font = ImageFont.load_default()
    draw.text((margin, 12), title, fill=(16, 16, 16), font=label_font)

    for index, codepoint in enumerate(codepoints):
        row = index // columns
        col = index % columns
        base_x = margin + col * cell_w
        base_y = margin + 28 + row * cell_h
        draw.rectangle((base_x, base_y, base_x + 9 * scale, base_y + 15 * scale), outline=(200, 200, 200), width=1)
        glyph = font.get(codepoint)
        render_glyph(draw, glyph, base_x, base_y, scale, (10, 10, 10))
        char = chr(codepoint)
        label = f"{char}  {format_codepoint(codepoint)}"
        draw.text((base_x + 9 * scale + 12, base_y + 8), label, fill=(16, 16, 16), font=label_font)
        if glyph is not None:
            draw.text(
                (base_x + 9 * scale + 12, base_y + 24),
                f"pixels={glyph.pixel_count} bbx={glyph.bbx_width}x{glyph.bbx_height}",
                fill=(80, 80, 80),
                font=label_font,
            )

    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Render 9x15 control-set review sheets.")
    parser.add_argument(
        "--bdf",
        type=Path,
        default=Path("fonts/exposure-mono/refs/9x15/9x15.bdf"),
        help="Path to the vendored 9x15 BDF.",
    )
    args = parser.parse_args()

    config = load_config()
    font = parse_bdf(args.bdf)
    control_codepoints = config["control_codepoints"]
    review_dir = RESEARCH_DIR / "review-sheets"
    make_sheet(control_codepoints, font, review_dir / "9x15-control-set.png", "9x15 control glyph set")
    make_sheet(list(range(32, 64)), font, review_dir / "9x15-ascii-punctuation.png", "9x15 ASCII punctuation and digits")
    print("Wrote reference sheets to", review_dir)


if __name__ == "__main__":
    main()
