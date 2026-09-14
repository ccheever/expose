#!/usr/bin/env python3
"""Compose font review panels from positioned text rendered by the app harness."""
# @ref LLP 0164#triangular-and-stacked-counters — compare alert and clock layouts beside the embedded text face

from __future__ import annotations

import argparse
import json
from pathlib import Path
import tempfile

import render_harness
import review_sheets


def compose(spec: dict, binary: Path, destination: Path) -> None:
    panel_width, panel_height = spec["panel_width"], spec["panel_height"]
    columns, gap = spec.get("columns", 2), 16
    panels = spec["panels"]
    width = columns * (panel_width + gap) + gap
    height = ((len(panels) + columns - 1) // columns) * (panel_height + gap) + gap
    pixels = bytearray(bytes([224, 224, 224]) * width * height)
    rows = [{**item, "padding": 0, "polarity": panel["polarity"]}
            for panel in panels for item in panel["items"]]
    with tempfile.TemporaryDirectory(prefix="exciting-context-") as temporary:
        rendered = iter(review_sheets.render_rows(rows, binary, Path(temporary)))
        for index, panel in enumerate(panels):
            px = gap + index % columns * (panel_width + gap)
            py = gap + index // columns * (panel_height + gap)
            background = 255 if panel["polarity"] == "dark" else 0
            render_harness.paste_rgb(pixels, width, px, py, panel_width, panel_height,
                                     bytes([background, background, background]) * panel_width * panel_height)
            for item in panel["items"]:
                _, (w, h, data) = next(rendered)
                x, y = item["x"], item["y"]
                if x < 0 or y < 0 or x + w > panel_width or y + h > panel_height:
                    raise ValueError(f"text leaves panel: {panel['label']}: {item['text']!r}")
                render_harness.paste_rgb(pixels, width, px + x, py + y, w, h, data)
    render_harness.write_rgb_png(destination, width, height, bytes(pixels))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sheet", required=True, type=Path)
    parser.add_argument("--binary", type=Path)
    args = parser.parse_args()
    spec = json.loads(args.sheet.read_text())
    destination = args.sheet.parent / spec["out"]
    compose(spec, args.binary or render_harness.harness_binary(), destination)
    print(f"wrote {destination}")


if __name__ == "__main__":
    main()
