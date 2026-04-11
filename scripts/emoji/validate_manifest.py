#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate generated LLP 0097 emoji artifacts.")
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path("assets/emoji/manifest/emoji_manifest.json"),
        help="Generated JSON manifest.",
    )
    parser.add_argument(
        "--database",
        type=Path,
        default=Path("assets/emoji/manifest/emoji.db"),
        help="Generated SQLite database.",
    )
    parser.add_argument(
        "--benchmark",
        type=Path,
        default=Path("assets/emoji/manifest/reaction_benchmark.json"),
        help="Generated benchmark artifact.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    records = manifest["records"]
    ids = {record["id"] for record in records}

    if len(ids) != len(records):
        raise SystemExit("Duplicate IDs found in manifest.")

    with sqlite3.connect(args.database) as connection:
        database_count = connection.execute("SELECT COUNT(*) FROM emoji_sequences").fetchone()[0]
        if database_count != len(records):
            raise SystemExit(
                f"SQLite row count mismatch: manifest has {len(records)}, database has {database_count}."
            )

    benchmark = json.loads(args.benchmark.read_text(encoding="utf-8"))
    for sample in benchmark.get("samples", []):
        if sample["id"] not in ids:
            raise SystemExit(f"Benchmark sample {sample['id']} missing from manifest.")
        for confusable in sample.get("confusable_with", []):
            if confusable["id"] not in ids:
                raise SystemExit(f"Benchmark confusable {confusable['id']} missing from manifest.")

    tier_counts = {}
    for record in records:
        tier_counts[record["priority_tier"]] = tier_counts.get(record["priority_tier"], 0) + 1

    print(f"Validated {len(records)} manifest rows")
    print(f"Tier counts: {tier_counts}")
    print(f"Benchmark samples: {len(benchmark.get('samples', []))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
