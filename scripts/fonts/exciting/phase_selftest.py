#!/usr/bin/env python3
"""Check quarter-pixel counter sampling and the fixed 8px² admission floor."""
# @ref LLP 0164#part-4--gates [tests] — retain the v13 failure while sampling real coverage phases

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from unittest.mock import patch

from fontTools.ttLib import TTFont

import gates


BASELINE = gates.REPO_ROOT / "fonts/exciting/handoff/Exciting-Regular-v13.ttf"
PHASES = {(x, y) for x in (0.0, 0.25, 0.5, 0.75) for y in (0.0, 0.25, 0.5, 0.75)}


def check_samples(result: dict) -> None:
    assert result["measurements"]["minimum_counter_area_px2_by_glyph"] == {"o": 8, "e": 8}
    for glyph in ("e", "o"):
        for polarity in ("dark", "light"):
            measurement = result["measurements"]["glyphs"][glyph][polarity]
            samples = measurement["samples"]
            assert len(samples) == 16
            assert {(s["origin_x_px"], s["origin_y_px"]) for s in samples} == PHASES
            minimum = min(s["largest_enclosed_counter_area_px2"] for s in samples)
            assert measurement["minimum_sampled_counter_area_px2"] == minimum
            assert {(p["x"], p["y"]) for p in measurement["minimum_origins_px"]} == {
                (s["origin_x_px"], s["origin_y_px"])
                for s in samples if s["largest_enclosed_counter_area_px2"] == minimum
            }


def check_admission_boundary(font: TTFont) -> None:
    jobs = {}

    def render(args, **kwargs):
        if args[1] == "--capabilities":
            return subprocess.CompletedProcess(args, 0, '{"origin_offsets_px":true}', "")
        batch = json.loads(Path(args[2]).read_text())
        jobs.clear()
        jobs.update({job["out"]: job for job in batch["jobs"]})
        assert len(jobs) == 64
        return subprocess.CompletedProcess(args, 0, "", "")

    def area(path: Path, polarity: str) -> dict:
        job = jobs[str(path)]
        # Light remains advisory; every light sample fails the dark cutoff.
        pixels = 1 if polarity == "light" else 8
        if (dark_low_phase and polarity == "dark" and job["text"] == "e"
                and (job["origin_x_px"], job["origin_y_px"]) == (0.75, 0.5)):
            pixels = 7
        return {
            "largest_enclosed_counter_area_px2": pixels,
            "enclosed_components": [{"area_px2": pixels}],
        }

    with patch.object(gates.render_harness, "harness_binary", return_value=Path("mock-harness")), \
            patch.object(gates.subprocess, "run", side_effect=render), \
            patch.object(gates, "_background_components", side_effect=area):
        dark_low_phase = False
        passed = gates.counter_area_gate(BASELINE, font, glyphs=("o", "e"))
        check_samples(passed)
        assert passed["status"] == "PASS", passed
        dark_low_phase = True
        failed = gates.counter_area_gate(BASELINE, font, glyphs=("o", "e"))
        check_samples(failed)
        assert failed["status"] == "FAIL", failed
        assert failed["measurements"]["failed_glyphs"] == ["e"]

    with patch.object(gates.render_harness, "harness_binary", return_value=Path("stale-harness")), \
            patch.object(gates.subprocess, "run", return_value=subprocess.CompletedProcess([], 1, "", "old usage")):
        try:
            gates.counter_area_gate(BASELINE, font, glyphs=("o", "e"))
        except RuntimeError as error:
            assert "rebuild" in str(error)
        else:
            raise AssertionError("a stale harness must not silently ignore phase fields")


def check(candidate: Path | None) -> None:
    # This historical v13/v14 contract predates the v15 A/B/4/8 shape floors.
    with TTFont(BASELINE) as font:
        check_admission_boundary(font)
        baseline = gates.counter_area_gate(BASELINE, font, glyphs=("o", "e"))
    check_samples(baseline)
    assert baseline["status"] == "FAIL", baseline
    assert baseline["measurements"]["failed_glyphs"] == ["e"]
    for polarity in ("dark", "light"):
        eye = baseline["measurements"]["glyphs"]["e"][polarity]
        assert eye["minimum_sampled_counter_area_px2"] == 6, eye
        assert max(s["largest_enclosed_counter_area_px2"] for s in eye["samples"]) == 10
        assert eye["samples"][0]["largest_enclosed_counter_area_px2"] == 6
    print("PASS: fixed v13 fails at 6px²; all 16 phases are sampled in both polarities; "
          "8px² admits and a single 7px² dark phase rejects; stale binaries reject")
    if candidate is not None:
        with TTFont(candidate) as font:
            result = gates.counter_area_gate(candidate.resolve(), font, glyphs=("o", "e"))
        check_samples(result)
        assert result["status"] == "PASS", result["summary"]
        print(f"PASS: {candidate.name}: {result['summary']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", type=Path, help="also require this candidate to pass every dark phase")
    check(parser.parse_args().font)
