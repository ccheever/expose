#!/usr/bin/env python3
"""Check shape-specific counter floors and independent stacked-counter identity."""
# @ref LLP 0164#part-4--gates [tests] — missing or clogged stacked counters cannot hide behind the larger bowl

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from unittest.mock import patch

from fontTools.ttLib import TTFont

import gates


BASELINE = gates.REPO_ROOT / "fonts/exciting/handoff/Exciting-Regular-v14.ttf"
FLOORS = {"o": 8, "e": 8, "A": 4, "B": 6, "4": 4, "8": 6}
PHASES = {(x, y) for x in (0.0, 0.25, 0.5, 0.75) for y in (0.0, 0.25, 0.5, 0.75)}
BAD_PHASE = (0.75, 0.5)


def _hole(area: int, x: int, y: int, width: int = 3) -> set[tuple[int, int]]:
    return {(x + index % width, y + index // width) for index in range(area)}


def _write_fixture(job: dict, defect: tuple[str, str, str] | None) -> None:
    """Write threshold-edge pixels, exercising the real flood fill and gate."""
    glyph, polarity = job["text"], job["polarity"]
    floor = FLOORS[glyph]
    if glyph in ("B", "8"):
        # Reverse the area ordering across phases: names must follow position.
        larger_upper = job["origin_x_px"] < 0.5
        holes = {
            "upper": _hole(floor + (4 if larger_upper else 0), 5, 7),
            "lower": _hole(floor + (0 if larger_upper else 4), 5, 18),
        }
    else:
        holes = {"counter": _hole(floor, 5, 7, width=4)}
    if polarity == "light":
        # Exercise advisory area failures and a missing upper bowl separately.
        holes = {name: {min(pixels)} for name, pixels in holes.items()}
        if glyph == "B":
            del holes["upper"]
    if (defect is not None and glyph == defect[0] and polarity == "dark"
            and (job["origin_x_px"], job["origin_y_px"]) == BAD_PHASE):
        _, kind, name = defect
        if kind == "small":
            x, y = min(holes[name])
            holes[name] = _hole(floor - 1, x, y)
        elif kind == "collapse":
            del holes[name]
        elif kind == "merge":
            holes["upper"].update((5, y) for y in range(7, 19))
        elif kind == "extra":
            holes["extra"] = {(14, 12)}
        elif kind == "wrong_region":
            holes = {"upper": _hole(6, 5, 17), "lower": _hole(6, 11, 21)}
        elif kind == "overlap":
            holes = {"upper": {(5, y) for y in range(10, 16)},
                     "lower": {(11, y) for y in range(13, 19)}}
        else:
            raise AssertionError(kind)
    white = set().union(*holes.values()) if holes else set()
    fringe = {(min(pixels)[0] - 1, min(pixels)[1]) for pixels in holes.values()}
    width, height = 22, 30
    pixels = bytearray()
    for y in range(height):
        for x in range(width):
            value = 0 if 2 <= x < 18 and 2 <= y < 26 else 255
            if (x, y) in fringe:
                value = 127  # Immediately below the dark background cutoff stays ink.
            if (x, y) in white:
                value = 128  # Inclusive dark cutoff; inversion is inclusive light 127.
            if polarity == "light":
                value = 255 - value
            pixels.extend((value, value, value))
    Path(job["out"]).write_bytes(f"P6\n{width} {height}\n255\n".encode() + pixels)


def _synthetic_gate(font: TTFont, defect: tuple[str, str, str] | None = None,
                    expected_glyphs: tuple[str, ...] = tuple(FLOORS)) -> dict:
    def render(args, **kwargs):
        if args[1] == "--capabilities":
            return subprocess.CompletedProcess(args, 0, '{"origin_offsets_px":true}', "")
        jobs = json.loads(Path(args[2]).read_text())["jobs"]
        assert len(jobs) == len(expected_glyphs) * 32
        assert {job["text"] for job in jobs} == set(expected_glyphs)
        for glyph in expected_glyphs:
            for polarity in ("dark", "light"):
                assert {(job["origin_x_px"], job["origin_y_px"]) for job in jobs
                        if job["text"] == glyph and job["polarity"] == polarity} == PHASES
        for job in jobs:
            assert job["size_px"] == 17
            _write_fixture(job, defect)
        return subprocess.CompletedProcess(args, 0, "", "")

    with patch.object(gates.render_harness, "harness_binary", return_value=Path("fixture-harness")), \
            patch.object(gates.subprocess, "run", side_effect=render):
        return gates.counter_area_gate(BASELINE, font)


def check_samples(result: dict, expected_glyphs: tuple[str, ...] = tuple(FLOORS)) -> None:
    report = result["measurements"]
    assert report["minimum_counter_area_px2_by_glyph"] == {glyph: FLOORS[glyph] for glyph in expected_glyphs}
    assert report["admission_polarity"] == "dark"
    for glyph in expected_glyphs:
        names = ("upper", "lower") if glyph in ("B", "8") else ("counter",)
        for polarity in ("dark", "light"):
            measurement = report["glyphs"][glyph][polarity]
            samples = measurement["samples"]
            assert len(samples) == 16
            assert {(sample["origin_x_px"], sample["origin_y_px"]) for sample in samples} == PHASES
            assert set(measurement["counters"]) == set(names)
            for name in names:
                minimum = min(sample["counter_areas_px2"][name] for sample in samples)
                counter = measurement["counters"][name]
                assert counter["minimum_counter_area_px2"] == FLOORS[glyph]
                assert counter["minimum_sampled_counter_area_px2"] == minimum
                assert {(origin["x"], origin["y"]) for origin in counter["minimum_origins_px"]} == {
                    (sample["origin_x_px"], sample["origin_y_px"])
                    for sample in samples if sample["counter_areas_px2"][name] == minimum
                }
            assert measurement["minimum_sampled_counter_area_px2"] == min(
                sample["counter_areas_px2"][name] for sample in samples for name in names)
            assert measurement["passed"] == all(sample["passed"] for sample in samples)


def check_gate_behavior(font: TTFont) -> None:
    passed = _synthetic_gate(font)
    check_samples(passed)
    assert passed["status"] == "PASS", passed["summary"]
    for glyph, polarities in passed["measurements"]["glyphs"].items():
        assert polarities["dark"]["minimum_sampled_counter_area_px2"] == FLOORS[glyph]
        assert not polarities["light"]["passed"]  # Light's failures stay advisory.
        if glyph == "B":
            assert all(sample["topology_errors"] for sample in polarities["light"]["samples"])
        if glyph in ("B", "8"):
            for sample in polarities["dark"]["samples"]:
                upper, lower = sample["counters"]["upper"], sample["counters"]["lower"]
                assert upper["centroid_px"]["y"] < 14 < lower["centroid_px"]["y"]
                assert upper["bounds_px"]["y_max"] <= lower["bounds_px"]["y_min"]
                assert upper["area_px2"] == (10 if sample["origin_x_px"] < 0.5 else 6)
                assert lower["area_px2"] == (6 if sample["origin_x_px"] < 0.5 else 10)

    defects = [(glyph, "small", name) for glyph in FLOORS
               for name in (("upper", "lower") if glyph in ("B", "8") else ("counter",))]
    defects += [(glyph, kind, "upper") for glyph in ("B", "8")
                for kind in ("collapse", "merge", "extra", "wrong_region", "overlap")]
    defects.append(("A", "extra", "counter"))
    for defect in defects:
        failed = _synthetic_gate(font, defect)
        check_samples(failed)
        assert failed["status"] == "FAIL", defect
        assert failed["measurements"]["failed_glyphs"] == [defect[0]], defect
        measurement = failed["measurements"]["glyphs"][defect[0]]["dark"]
        assert measurement["failed_origins_px"] == [{"x": BAD_PHASE[0], "y": BAD_PHASE[1]}], defect
        sample = next(sample for sample in measurement["samples"] if not sample["passed"])
        if defect[1] == "small":
            assert sample["below_floor_counters"] == [defect[2]], defect
            assert not sample["topology_errors"], defect
        else:
            assert sample["topology_errors"], defect
        if defect[0] in ("B", "8") and defect[1] in ("merge", "extra", "wrong_region", "overlap"):
            # These fixtures retain enough aggregate white area to fool the old check.
            assert sum(sample["enclosed_component_areas_px2"]) >= 12, defect

    # Control-stage fonts still admit o alone; o itself is always required.
    with patch.object(font, "getBestCmap", return_value={ord("o"): "o"}):
        control = _synthetic_gate(font, expected_glyphs=("o",))
        check_samples(control, expected_glyphs=("o",))
        assert control["status"] == "PASS"
    with patch.object(font, "getBestCmap", return_value={ord("B"): "B"}):
        missing = gates.counter_area_gate(BASELINE, font)
        assert missing["status"] == "FAIL" and missing["measurements"]["failed_glyphs"] == ["o"]
    print(f"PASS: all per-shape floors are inclusive; {len(defects)} single-phase defects reject; "
          "stacked identity follows position; 192 phase/polarity jobs; light area/topology failures advisory; subsets")


def check(candidate: Path | None) -> None:
    with TTFont(BASELINE) as font:
        check_gate_behavior(font)
        baseline = gates.counter_area_gate(BASELINE, font)
    check_samples(baseline)
    assert baseline["status"] == "FAIL"
    assert baseline["measurements"]["failed_glyphs"] == ["A", "B", "4", "8"]
    expected = {"o": {"counter": 18}, "e": {"counter": 8}, "A": {"counter": 2},
                "B": {"upper": 3, "lower": 7}, "4": {"counter": 2}, "8": {"upper": 6, "lower": 4}}
    for glyph, minima in expected.items():
        for polarity in ("dark", "light"):
            measurement = baseline["measurements"]["glyphs"][glyph][polarity]
            assert {name: counter["minimum_sampled_counter_area_px2"]
                    for name, counter in measurement["counters"].items()} == minima
            assert not any(sample["topology_errors"] for sample in measurement["samples"])
    print(f"PASS: frozen v14 is the negative control: {baseline['summary']}")
    if candidate is not None:
        with TTFont(candidate) as font:
            result = gates.counter_area_gate(candidate.resolve(), font)
        check_samples(result)
        assert result["status"] == "PASS", result["summary"]
        print(f"PASS: {candidate.name}: {result['summary']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", type=Path, help="also require the v15 candidate to pass every dark phase")
    check(parser.parse_args().font)
