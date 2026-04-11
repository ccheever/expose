#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from emoji_pipeline import (
    assign_priority_tiers,
    build_manifest_artifact,
    parse_emoji_test,
    resolve_relationships,
    validate_records,
    write_json_file,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Recompute LLP 0097 priority tiers from emoji-test.txt.")
    parser.add_argument(
        "--emoji-test",
        type=Path,
        default=Path("assets/emoji/unicode/emoji-test.txt"),
        help="Path to emoji-test.txt.",
    )
    parser.add_argument(
        "--manifest-output",
        type=Path,
        default=Path("assets/emoji/manifest/emoji_manifest.json"),
        help="Optional manifest output path. The manifest is rewritten with tier metadata.",
    )
    parser.add_argument(
        "--tiers-output",
        type=Path,
        default=Path("assets/emoji/manifest/priority_tiers.json"),
        help="Where to write the priority tier artifact.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    metadata, records = parse_emoji_test(args.emoji_test)
    resolve_relationships(records)
    tier_artifact = assign_priority_tiers(records)
    validate_records(records)

    write_json_file(args.tiers_output, tier_artifact)
    write_json_file(args.manifest_output, build_manifest_artifact(metadata, records))

    counts = tier_artifact["counts"]
    print(f"core-100: {counts['core-100']}")
    print(f"core-300: {counts['core-300']}")
    print(f"daily-600: {counts['daily-600']}")
    print(f"full-base: {counts['full-base']}")
    print(f"derived: {counts['derived']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
