"""Prepare local system-font anchors and smoke-render each surviving font.

The outputs stay under the gitignored fonts/exposure-sans/anchors directory.
SF and Helvetica are proprietary system fonts and must never be copied into
another repository location.

@ref LLP 0160#the-tournament — system-font anchors calibrate every round
"""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

REPO = Path(__file__).resolve().parents[3]
ANCHORS = REPO / "fonts" / "exposure-sans" / "anchors"
HARNESS = REPO / "target" / "debug" / "font_harness"
SFNS = Path("/System/Library/Fonts/SFNS.ttf")
ARIAL = Path("/System/Library/Fonts/Supplemental/Arial.ttf")
HELVETICA = Path("/System/Library/Fonts/Helvetica.ttc")


def remove(path: Path) -> None:
    try:
        path.unlink()
    except FileNotFoundError:
        pass


def prepare_sf(destination: Path) -> None:
    font = TTFont(SFNS)
    try:
        if "fvar" not in font:
            raise ValueError("SFNS.ttf is not a variable font")
        location = {axis.axisTag: axis.defaultValue for axis in font["fvar"].axes}
        location["wght"] = 400
        instantiateVariableFont(font, location, inplace=True)
        font.save(destination)
    finally:
        font.close()


def prepare_helvetica(destination: Path) -> None:
    font = TTFont(HELVETICA, fontNumber=0)
    try:
        font.save(destination)
    finally:
        font.close()


def smoke_render(font_path: Path) -> tuple[bool, str]:
    """Run one isolated noon/14px/dark batch job through the built harness."""
    if not HARNESS.is_file():
        return False, "missing %s (Cargo rebuild intentionally not attempted)" % HARNESS
    with tempfile.TemporaryDirectory(prefix="exposure-sans-anchor-") as temporary:
        temporary_dir = Path(temporary)
        output = temporary_dir / "noon.ppm"
        batch = {
            "jobs": [{
                "font": str(font_path),
                "text": "noon",
                "size_px": 14,
                "polarity": "dark",
                "out": str(output),
                "padding_px": 12,
            }]
        }
        batch_path = temporary_dir / "jobs.json"
        batch_path.write_text(json.dumps(batch, sort_keys=True), encoding="utf-8")
        completed = subprocess.run(
            [str(HARNESS), "--batch", str(batch_path)],
            cwd=REPO,
            text=True,
            capture_output=True,
        )
        detail = (completed.stderr or completed.stdout).strip()
        if completed.returncode != 0:
            return False, detail or "font_harness exited %d" % completed.returncode
        if not output.is_file() or output.stat().st_size <= len(b"P6\n1 1\n255\n"):
            return False, "font_harness produced no usable PPM output"
        return True, "rendered noon at 14px dark"


def try_anchor(destination: Path, prepare) -> tuple[bool, str]:
    remove(destination)
    try:
        prepare(destination)
    except Exception as error:
        remove(destination)
        return False, "prepare failed: %s: %s" % (type(error).__name__, error)
    okay, detail = smoke_render(destination)
    if not okay:
        remove(destination)
    return okay, detail


def main() -> None:
    ANCHORS.mkdir(parents=True, exist_ok=True)
    outputs = {
        "anchor-sf": ANCHORS / "anchor-sf.ttf",
        "anchor-arial": ANCHORS / "anchor-arial.ttf",
        "anchor-helvetica": ANCHORS / "anchor-helvetica.ttf",
    }
    for path in outputs.values():
        remove(path)

    survivors = []
    sf_ok, sf_detail = try_anchor(outputs["anchor-sf"], prepare_sf)
    print("%s anchor-sf: %s" % ("AVAILABLE" if sf_ok else "UNAVAILABLE", sf_detail))
    if sf_ok:
        survivors.append("anchor-sf")
    else:
        arial_ok, arial_detail = try_anchor(
            outputs["anchor-arial"],
            lambda destination: shutil.copyfile(ARIAL, destination),
        )
        print("%s anchor-arial: %s" % (
            "AVAILABLE" if arial_ok else "UNAVAILABLE", arial_detail
        ))
        if arial_ok:
            survivors.append("anchor-arial")

    helvetica_ok, helvetica_detail = try_anchor(
        outputs["anchor-helvetica"], prepare_helvetica
    )
    print("%s anchor-helvetica: %s" % (
        "AVAILABLE" if helvetica_ok else "UNAVAILABLE", helvetica_detail
    ))
    if helvetica_ok:
        survivors.append("anchor-helvetica")

    print("surviving anchors: %s" % (", ".join(survivors) if survivors else "none"))


if __name__ == "__main__":
    main()
