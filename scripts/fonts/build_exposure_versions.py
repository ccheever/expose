#!/usr/bin/env python3
"""Build the owner's two San Francisco proportion studies from preserved V1.

@ref LLP 0092#preserved-versions-and-san-francisco-studies — separate, reproducible experiments.
The input and every output derive from Inter, © 2016 The Inter Project Authors,
under SIL OFL 1.1. No Apple font is an input to this build.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path
import shutil

import fontTools
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.scaleUpem import scale_upem
from fontTools.varLib.instancer import instantiateVariableFont

from build_exposure_sans import enforce_attribution, name_table_report

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "fonts/exposure-sans/versions"
V1 = OUTPUT / "ExposureSans-QuietV1.ttf"
V1_SHA = "0f0b1c0d12a6b11bbad276303b244180d3d9c3d05473174c6d84a5b6b432928a"
CHECKPOINT = "1b04fef750256e9e779100f9889e41626120508f"
STUDIES = {
    "v2": {"source_opsz": [14.75, 29.5], "scale_units": 2015},
    "v3": {"source_opsz": [15.5, 27.0], "scale_units": 1983},
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_study(version: str, output: Path) -> None:
    if sha(V1) != V1_SHA:
        raise ValueError("Preserved V1 has changed; refusing to build from a different baseline")
    spec = STUDIES[version]
    font = TTFont(V1, recalcTimestamp=False)
    # Partial instancing removes named instances outside the restricted range.
    # Restore the weight menu at the new text/display endpoints afterward.
    instances = copy.deepcopy(font["fvar"].instances)
    lower, upper = spec["source_opsz"]
    instantiateVariableFont(font, {"opsz": (lower, lower, upper)}, inplace=True)
    axis = next(a for a in font["fvar"].axes if a.axisTag == "opsz")
    axis.minValue = axis.defaultValue = 14.0
    axis.maxValue = 32.0
    font["fvar"].instances = instances
    # Inter's opsz avar is identity and STAT has no AxisValue records. With
    # this pinned source, renaming the range maps normalized 0..1 affinely.
    assert font["avar"].segments["opsz"] == {-1.0: -1.0, 0.0: 0.0, 1.0: 1.0}
    assert font["STAT"].table.AxisValueCount == 0
    # Scale outlines, variation deltas, metrics, kerning and mark anchors
    # together, then restore the em. This is a real proportional reduction,
    # not a change to the declared x-height or a lowercase-only distortion.
    assert font["head"].unitsPerEm == 2048
    scale_upem(font, spec["scale_units"])
    font["head"].unitsPerEm = 2048
    family = "Exposure Sans " + version.upper()
    prefix = "ExposureSans" + version.upper()
    replacements = {
        1: family, 3: "3.001;EXPO;" + prefix + "-Regular",
        4: family, 5: "Version 3.001; " + version.upper() + " proportion study",
        6: prefix + "-Regular", 16: family, 25: prefix + "Variable",
        10: (family + " is a proportion study derived from Inter, designed by "
             "Rasmus Andersson and The Inter Project Authors. Copyright (c) 2016 "
             "The Inter Project Authors. Used and modified under SIL OFL 1.1. "
             "Expose remaps optical sizes and proportionally scales outlines, "
             "metrics, spacing, and anchors. The underlying design is Inter's."),
    }
    for record in font["name"].names:
        if record.nameID in replacements:
            record.string = replacements[record.nameID].encode(record.getEncoding())
    font["head"].fontRevision = 3.001
    font.save(output)


def metrics(path: Path) -> dict:
    font = TTFont(path, recalcTimestamp=False)
    result = {}
    for size in [14, 17, 24, 28, 32]:
        glyphs = font.getGlyphSet(location={"wght": 400, "opsz": size})
        heights = {}
        for name in ["x", "H"]:
            pen = BoundsPen(glyphs)
            glyphs[name].draw(pen)
            heights[name] = round(pen.bounds[3] / 2048, 6)
        result[str(size)] = heights
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    if sha(V1) != V1_SHA:
        raise ValueError("Preserved V1 SHA-256 mismatch")
    args.output.mkdir(parents=True, exist_ok=True)
    preserved = args.output / V1.name
    if preserved.resolve() != V1.resolve():
        shutil.copyfile(V1, preserved)
    shutil.copyfile(ROOT / "product/backend-headless/fonts/OFL.txt", args.output / "OFL.txt")
    paths = {"v1": preserved}
    for version in STUDIES:
        paths[version] = args.output / ("ExposureSans-" + version.upper() + ".ttf")
        build_study(version, paths[version])
    enforce_attribution([name_table_report(p) for p in paths.values()])
    manifest = {
        "checkpoint_commit": CHECKPOINT, "checkpoint_tag": "exposure-sans-quiet-v1",
        "fonttools_version": fontTools.__version__,
        "credit": "Derived from Inter, © 2016 The Inter Project Authors, SIL OFL 1.1",
        "working_baseline": "v2",
        "policy": "V2 is the owner-selected product and design baseline; V1 is preserved; V3 remains a study",
        "exposed_axes": {"opsz": [14, 14, 32], "wght": [100, 400, 900]},
        "studies": STUDIES,
        "fonts": {v: {"file": p.name, "sha256": sha(p), "bytes": p.stat().st_size,
                       "regular_heights_em": metrics(p)} for v, p in paths.items()},
    }
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest["fonts"], indent=2))


if __name__ == "__main__":
    main()
