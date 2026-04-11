#!/usr/bin/env python3
# @ref LLP 0098#specimen-suite — render the stable mono specimens into reviewable images after every meaningful source change
# @ref LLP 0098#review-protocol — keep the review loop anchored in code, logs, and terminal text rather than only isolated glyphs

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from common import QA_DIR, SPECIMENS_DIR, BUILD_DIR, load_config, write_json


def image_for_text(text: str, font_path: Path, size: int, background: tuple[int, int, int], foreground: tuple[int, int, int]) -> Image.Image:
    font = ImageFont.truetype(str(font_path), size=size)
    probe = Image.new("RGB", (4, 4), background)
    draw = ImageDraw.Draw(probe)
    lines = text.splitlines() or [""]
    line_spacing = int(size * 0.55)
    line_boxes = [draw.textbbox((0, 0), line, font=font) for line in lines]
    max_width = max((box[2] - box[0]) for box in line_boxes) if line_boxes else 0
    line_height = max((box[3] - box[1]) for box in line_boxes) if line_boxes else size
    margin = 20
    width = max_width + margin * 2
    height = len(lines) * line_height + (len(lines) - 1) * line_spacing + margin * 2
    image = Image.new("RGB", (max(width, 320), max(height, 120)), background)
    draw = ImageDraw.Draw(image)
    y = margin
    for line in lines:
        draw.text((margin, y), line, fill=foreground, font=font)
        y += line_height + line_spacing
    return image


def main() -> None:
    parser = argparse.ArgumentParser(description="Render Exposure Mono specimen text files to PNG.")
    parser.add_argument("--sizes", nargs="*", type=int, default=[12, 14, 16], help="Pixel sizes to render.")
    args = parser.parse_args()

    config = load_config()
    render_index: dict[str, object] = {"styles": {}}
    specimen_files = sorted(SPECIMENS_DIR.glob("*.txt"))
    variants = {
        "light": ((250, 250, 250), (16, 16, 16)),
        "dark": ((20, 20, 20), (240, 240, 240)),
    }

    for style in config["styles"]:
        style_name = style["name"]
        font_path = BUILD_DIR / "ttf" / f"ExposureMono-{style_name}.ttf"
        style_index: dict[str, object] = {}
        for size in args.sizes:
            size_key = f"{size}px"
            outputs = []
            for specimen_path in specimen_files:
                text = specimen_path.read_text(encoding="utf-8")
                for variant_name, (background, foreground) in variants.items():
                    image = image_for_text(text, font_path, size, background, foreground)
                    destination = QA_DIR / "renders" / style_name / size_key / f"{specimen_path.stem}-{variant_name}.png"
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    image.save(destination)
                    outputs.append(str(destination))
            style_index[size_key] = outputs
        render_index["styles"][style_name] = style_index

    write_json(QA_DIR / "renders" / "render-index.json", render_index)
    print(json.dumps(render_index, indent=2))


if __name__ == "__main__":
    main()
