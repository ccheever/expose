#!/usr/bin/env python3
# @ref LLP 0096#14-metrics-grid-alignment-cross-weight — search for grid-aligned vertical metrics instead of guessing them

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Iterable, List, Sequence


REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = REPO_ROOT / "fonts" / "exposure-sans" / "config" / "build-config.json"


def load_config(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def metric_score(total_units: int, sizes: Sequence[int], grid_module: int, upm: int) -> float:
    score = 0.0
    for size in sizes:
        line_height = (size * total_units) / upm
        nearest = round(line_height / grid_module) * grid_module
        score += abs(line_height - nearest)
    return score


def project_metrics(
    total_units: int,
    current_ascender: int,
    current_descender: int,
    line_gap: int,
) -> tuple[int, int, int]:
    current_total = current_ascender + abs(current_descender) + line_gap
    ascender_ratio = current_ascender / current_total
    descender_ratio = abs(current_descender) / current_total
    ascender = round(total_units * ascender_ratio)
    descender = -round(total_units * descender_ratio)
    computed_line_gap = total_units - ascender - abs(descender)
    return ascender, descender, computed_line_gap


def search_candidates(
    sizes: Sequence[int],
    grid_module: int,
    upm: int,
    search_min: int,
    search_max: int,
    current_ascender: int,
    current_descender: int,
    line_gap: int,
    limit: int,
) -> List[dict]:
    results = []
    for total_units in range(search_min, search_max + 1):
        ascender, descender, computed_gap = project_metrics(
            total_units=total_units,
            current_ascender=current_ascender,
            current_descender=current_descender,
            line_gap=line_gap,
        )
        heights = []
        for size in sizes:
            line_height = (size * total_units) / upm
            nearest = round(line_height / grid_module) * grid_module
            heights.append(
                {
                    "size_px": size,
                    "line_height_px": round(line_height, 3),
                    "nearest_grid_px": nearest,
                    "delta_px": round(line_height - nearest, 3),
                }
            )
        results.append(
            {
                "score": round(metric_score(total_units, sizes, grid_module, upm), 6),
                "total_units": total_units,
                "ascender": ascender,
                "descender": descender,
                "line_gap": computed_gap,
                "line_heights": heights,
            }
        )
    results.sort(key=lambda item: (item["score"], abs(item["line_gap"]), abs(item["total_units"] - 2560)))
    return results[:limit]


def parse_sizes(value: str) -> List[int]:
    return [int(part.strip()) for part in value.split(",") if part.strip()]


def main() -> None:
    parser = argparse.ArgumentParser(description="Search for grid-aligned Exposure Sans metrics.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--sizes", type=parse_sizes, default=None)
    parser.add_argument("--grid-module", type=int, default=None)
    parser.add_argument("--upm", type=int, default=2048)
    parser.add_argument("--search-min", type=int, default=2400)
    parser.add_argument("--search-max", type=int, default=2700)
    parser.add_argument("--current-ascender", type=int, default=2048)
    parser.add_argument("--current-descender", type=int, default=-512)
    parser.add_argument("--line-gap", type=int, default=0)
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    config = load_config(args.config)
    sizes = args.sizes or config.get("target_sizes_px", [12, 14, 16, 20, 24, 32])
    grid_module = args.grid_module or config.get("grid_module_px", 4)

    candidates = search_candidates(
        sizes=sizes,
        grid_module=grid_module,
        upm=args.upm,
        search_min=args.search_min,
        search_max=args.search_max,
        current_ascender=args.current_ascender,
        current_descender=args.current_descender,
        line_gap=args.line_gap,
        limit=args.limit,
    )

    if args.json:
        print(json.dumps(candidates, indent=2))
        return

    print(f"Grid module: {grid_module}px")
    print(f"Sizes: {', '.join(str(size) for size in sizes)}px")
    print()
    for index, candidate in enumerate(candidates, start=1):
        print(
            f"{index:2d}. total={candidate['total_units']} "
            f"asc={candidate['ascender']} desc={candidate['descender']} "
            f"gap={candidate['line_gap']} score={candidate['score']:.3f}"
        )
        for line_height in candidate["line_heights"]:
            print(
                "    "
                f"{line_height['size_px']:>2}px -> "
                f"{line_height['line_height_px']:>6.3f}px "
                f"(nearest grid {line_height['nearest_grid_px']:>2}px, "
                f"delta {line_height['delta_px']:+.3f}px)"
            )
        print()


if __name__ == "__main__":
    main()
