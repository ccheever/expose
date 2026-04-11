#!/usr/bin/env python3
# @ref LLP 0098#review-protocol — assemble a compact review sheet from rendered specimens so each checkpoint is fast to scan

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from common import QA_DIR


def main() -> None:
    parser = argparse.ArgumentParser(description="Assemble a simple Exposure Mono review sheet from rendered PNGs.")
    parser.add_argument("--style", default="Regular")
    parser.add_argument("--size", default="14px")
    parser.add_argument("--variant", default="light")
    parser.add_argument("--limit", type=int, default=6)
    args = parser.parse_args()

    render_dir = QA_DIR / "renders" / args.style / args.size
    images = sorted(render_dir.glob(f"*-{args.variant}.png"))[: args.limit]
    if not images:
        raise SystemExit(f"no rendered specimens found in {render_dir}")

    opened = [Image.open(path).convert("RGB") for path in images]
    columns = 2
    rows = math.ceil(len(opened) / columns)
    thumb_width = max(image.width for image in opened)
    thumb_height = max(image.height for image in opened)
    margin = 24
    title_height = 36
    sheet = Image.new(
        "RGB",
        (margin * 2 + columns * thumb_width, margin * 2 + title_height + rows * thumb_height),
        (248, 248, 248),
    )
    draw = ImageDraw.Draw(sheet)
    draw.text((margin, margin // 2), f"Exposure Mono review sheet - {args.style} {args.size} {args.variant}", fill=(16, 16, 16), font=ImageFont.load_default())

    for index, (path, image) in enumerate(zip(images, opened)):
        row = index // columns
        col = index % columns
        x = margin + col * thumb_width
        y = margin + title_height + row * thumb_height
        sheet.paste(image, (x, y))
        draw.text((x + 8, y + 8), path.stem, fill=(140, 140, 140), font=ImageFont.load_default())

    destination = QA_DIR / "renders" / f"review-sheet-{args.style}-{args.size}-{args.variant}.png"
    sheet.save(destination)
    print("Wrote", destination)


if __name__ == "__main__":
    main()
