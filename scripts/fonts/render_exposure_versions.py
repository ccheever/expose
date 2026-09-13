#!/usr/bin/env python3
"""Render preserved versions and V4 with the same product compositor.

@ref LLP 0092#preserved-versions-and-san-francisco-studies — control rendering and layout.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "fonts/exposure-sans/versions"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    images = {}
    with tempfile.TemporaryDirectory(prefix="exposure-versions-") as temporary:
        subprocess.run(["cargo", "run", "--quiet", "--locked", "-p", "expose-backend-headless",
                        "--features", "font-harness", "--example", "render_font_versions", "--", temporary],
                       cwd=ROOT, check=True)
        for ppm in sorted(Path(temporary).glob("*.ppm")):
            png = args.output / (ppm.stem + ".png")
            with Image.open(ppm) as image:
                image.save(png, optimize=True)
            images[png.name] = hashlib.sha256(png.read_bytes()).hexdigest()
    sources = sorted((ROOT / "product/backend-headless/src").glob("*.rs"))
    sources += sorted((ROOT / "product/backend-headless/examples").glob("render_*.rs"))
    sources += sorted(OUTPUT.glob("*.ttf"))
    manifest = {
        "comparison": "same compositor, layout, colors, requested weights and logical sizes; font changes only",
        "logical_dimensions": [900, 580], "detail_dimensions": [900, 820], "device_scales": [1, 2],
        "sources_sha256": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
        "images_sha256": images,
    }
    (args.output / "renders.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(args.output / "index.html")


if __name__ == "__main__":
    main()
