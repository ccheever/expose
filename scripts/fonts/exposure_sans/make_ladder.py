#!/usr/bin/env python3
"""Write deterministic Exposure Sans candidate specs for one knob ladder.

@ref fonts/exposure-sans/SPEC.md#candidate-spec-and-id — canonical knobs JSON
determines the candidate id.
@ref fonts/exposure-sans/SPEC.md#the-degraded-anchor — emit the fixed ugly but
mechanically valid calibration candidate on request.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import build_candidate


REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_OUT = REPO_ROOT / "fonts" / "exposure-sans" / "candidates"
DEFAULT_VALUES = "0.5459,0.541,0.535,0.527,0.521"
DEGRADED_KNOBS = {
    "x_height": 0.513,
    "bar_weight": 0,
    "overshoot": 1.0,
    "tracking": 0.95,
}


def _parse_values(raw: str) -> list[float]:
    values: list[float] = []
    for item in raw.split(","):
        item = item.strip()
        if not item:
            continue
        try:
            values.append(float(item))
        except ValueError as error:
            raise ValueError(f"invalid ladder value {item!r}") from error
    if not values:
        raise ValueError("--values must contain at least one numeric value")
    return values


def _write_spec(output_dir: Path, base: str, knobs: dict[str, object]) -> str:
    identifier = build_candidate.candidate_id(knobs)
    payload = {"base": base, "knobs": knobs}
    output_path = output_dir / f"{identifier}.json"
    output_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    return identifier


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--knob", choices=("x_height", "aperture"))
    parser.add_argument("--values", default=DEFAULT_VALUES)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument(
        "--degraded",
        action="store_true",
        help="also write the fixed degraded calibration anchor",
    )
    args = parser.parse_args()

    if args.knob is None and not args.degraded:
        parser.error("provide --knob x_height, --knob aperture, --degraded, or both")
    if not build_candidate.VARIABLE_FONT.is_file():
        parser.error(f"input variable font does not exist: {build_candidate.VARIABLE_FONT}")

    args.out.mkdir(parents=True, exist_ok=True)
    variable_sha256 = build_candidate.sha256_path(build_candidate.VARIABLE_FONT)
    base = build_candidate.base_identifier(variable_sha256)
    identifiers: list[str] = []
    try:
        if args.knob == "x_height":
            for value in _parse_values(args.values):
                knobs = {
                    "x_height": value,
                    "bar_weight": "auto",
                    "overshoot": None,
                    "aperture": None,
                }
                identifiers.append(_write_spec(args.out, base, knobs))
        if args.knob == "aperture":
            for value in _parse_values(args.values):
                knobs = {
                    "x_height": None,
                    "bar_weight": None,
                    "overshoot": None,
                    "aperture": value,
                }
                identifiers.append(_write_spec(args.out, base, knobs))
        if args.degraded:
            identifiers.append(_write_spec(args.out, base, dict(DEGRADED_KNOBS)))
    except (OSError, ValueError) as error:
        parser.error(str(error))

    for identifier in identifiers:
        print(identifier)


if __name__ == "__main__":
    main()
