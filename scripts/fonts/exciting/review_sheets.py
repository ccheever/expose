#!/usr/bin/env python3
"""Compose labeled review sheets through Expose's shipping text renderer.

Each sheet is a list of rows; a row renders one string with one font at one
size and polarity, optionally with the display tracking rule, and stacks
them vertically with a small caption. Used for the versioned handoff PNGs.
"""
# @ref LLP 0164#part-3--harness — review images must come from the rasterizer Expose ships

from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import tempfile

import render_harness

REPO_ROOT = render_harness.REPO_ROOT
GAP = 10
LABEL_HEIGHT = 18



def _repo_path(value: str) -> pathlib.Path:
    path = pathlib.Path(value)
    return path if path.is_absolute() else (REPO_ROOT / path).resolve()


def render_rows(rows: list[dict], binary: pathlib.Path, workdir: pathlib.Path) -> list[tuple[dict, tuple]]:
    jobs = []
    for index, row in enumerate(rows):
        job = {
            "font": str(_repo_path(row["font"])),
            "text": row["text"],
            "size_px": float(row["size"]),
            "polarity": row.get("polarity", "dark"),
            "out": str(workdir / f"{index}.ppm"),
            "padding_px": int(row.get("padding", 12)),
        }
        if row.get("tracking") is not None:
            job["tracking"] = row["tracking"]
        # Shipping-renderer options: small-size fitting, logical-size tracking
        # at a device scale, fractional origins and variable-font axes.
        for key in ("fit", "device_scale", "origin_x_px", "origin_y_px", "weight", "optical_size"):
            if row.get(key) is not None:
                job[key] = row[key]
        jobs.append(job)
    batch = workdir / "batch.json"
    batch.write_text(json.dumps({"jobs": jobs}, indent=1), encoding="utf-8")
    subprocess.run([str(binary), "--batch", str(batch)], check=True, cwd=str(REPO_ROOT))
    return [(row, render_harness.read_ppm(workdir / f"{index}.ppm")) for index, row in enumerate(rows)]


def compose(rendered: list[tuple[dict, tuple]], destination: pathlib.Path) -> None:
    width = max(image[0] for _, image in rendered) + 2 * GAP
    height = sum(image[1] + LABEL_HEIGHT + GAP for _, image in rendered) + GAP
    pixels = bytearray(bytes([236, 236, 236]) * width * height)
    y = GAP
    for row, (w, h, data) in rendered:
        label = row.get("label", f"{row['text']}  {row['size']}px")
        render_harness.draw_text(pixels, width, GAP, y, label.upper()[:96], (70, 70, 70), scale=2)
        y += LABEL_HEIGHT
        render_harness.paste_rgb(pixels, width, GAP, y, w, h, data)
        y += h + GAP
    render_harness.write_rgb_png(destination, width, height, bytes(pixels))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sheet", required=True, type=pathlib.Path, help="JSON: {\"out\": png, \"rows\": [...]}")
    parser.add_argument("--binary", type=pathlib.Path)
    args = parser.parse_args()
    spec = json.loads(args.sheet.read_text(encoding="utf-8"))
    binary = args.binary or render_harness.harness_binary()
    with tempfile.TemporaryDirectory(prefix="exciting-review-") as temporary:
        rendered = render_rows(spec["rows"], binary, pathlib.Path(temporary))
        destination = (args.sheet.parent / spec["out"]) if not pathlib.Path(spec["out"]).is_absolute() else pathlib.Path(spec["out"])
        compose(rendered, destination)
    print(f"wrote {destination}")


if __name__ == "__main__":
    main()
