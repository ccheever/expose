#!/usr/bin/env python3
"""Reproduce identical UI scenes with the old and current text renderers.

@ref LLP 0092#quiet-ui-comparison — hold content, layout, color, and requested weights fixed.
Requires cargo and Pillow (available in .venv/fonts).
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile

from PIL import Image

REPO = Path(__file__).resolve().parents[2]
BASE = "94fab63cdad58e849c6de5b10bc67f27a96bd64a"
EXAMPLE = Path("product/backend-headless/examples/render_text_samples.rs")
OUTPUT = REPO / "docs/text-rasterization-samples/quiet-ui"


def run(*args: str, cwd: Path = REPO, **kwargs):
    return subprocess.run(args, cwd=cwd, check=True, **kwargs)


def render(root: Path, destination: Path, target: Path) -> None:
    env = os.environ.copy()
    env["CARGO_TARGET_DIR"] = str(target)
    run("cargo", "run", "--quiet", "--locked", "-p", "expose-backend-headless",
        "--example", "render_text_samples", "--", str(destination), cwd=root, env=env)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before-rev", default=BASE)
    args = parser.parse_args()
    base = run("git", "rev-parse", "--verify", args.before_rev + "^{commit}",
               capture_output=True, text=True).stdout.strip()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="expose-quiet-ui-") as temporary:
        temporary = Path(temporary)
        before = temporary / "source"
        before.mkdir()
        archive = run("git", "archive", base, "Cargo.toml", "Cargo.lock", "product",
                      capture_output=True).stdout
        with tarfile.open(fileobj=io.BytesIO(archive)) as tree:
            # Only ordinary tracked files/directories are needed. This also
            # works with the font toolchain's Python before tar extraction filters.
            for member in tree:
                name = Path(member.name)
                if name.is_absolute() or ".." in name.parts or not (member.isdir() or member.isfile()):
                    raise ValueError("unexpected archive entry: " + member.name)
                destination = before / name
                if member.isdir():
                    destination.mkdir(parents=True, exist_ok=True)
                else:
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    with tree.extractfile(member) as source:
                        destination.write_bytes(source.read())
        # The current scene generator runs against both renderers, so the
        # comparison does not accidentally compare two different UI designs.
        shutil.copyfile(REPO / EXAMPLE, before / EXAMPLE)
        for variant, source in [("before", before), ("after", REPO)]:
            ppm_dir = temporary / variant
            render(source, ppm_dir, REPO / "target" / ("quiet-ui-" + variant))
            for mode in ("light", "dark"):
                for scale in (1, 2):
                    with Image.open(ppm_dir / f"quiet-ui-{mode}-{scale}x.ppm") as image:
                        image.save(OUTPUT / f"{variant}-{mode}-{scale}x.png", optimize=True)

    # Resolve relative to the repository even when invoked from elsewhere.
    sources = [EXAMPLE, Path("product/backend-headless/fonts/ExposureSansVariable.ttf")]
    sources += [p.relative_to(REPO) for p in sorted((REPO / "product/backend-headless/src").glob("*.rs"))]
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    (OUTPUT / "manifest.json").write_text(json.dumps({
        "before_commit": base,
        "comparison": "same scene, requested weights, layout, colors, and logical sizes",
        "logical_dimensions": [900, 580],
        "device_scales": [1, 2],
        "after_sources_sha256": {str(p): digest(REPO / p) for p in sources},
        "images_sha256": {p.name: digest(p) for p in sorted(OUTPUT.glob("*.png"))},
    }, indent=2) + "\n")
    print(OUTPUT / "index.html")


if __name__ == "__main__":
    main()
