#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from emoji_pipeline import (
    assign_priority_tiers,
    build_categories_artifact,
    build_manifest_artifact,
    parse_emoji_test,
    resolve_relationships,
    validate_records,
    write_json_file,
    write_sqlite_database,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Parse emoji-test.txt into a canonical manifest and SQLite DB.")
    parser.add_argument(
        "--emoji-test",
        type=Path,
        default=Path("assets/emoji/unicode/emoji-test.txt"),
        help="Path to the Unicode emoji-test.txt source file.",
    )
    parser.add_argument(
        "--manifest-output",
        type=Path,
        default=Path("assets/emoji/manifest/emoji_manifest.json"),
        help="Where to write the JSON manifest.",
    )
    parser.add_argument(
        "--categories-output",
        type=Path,
        default=Path("assets/emoji/manifest/categories.json"),
        help="Where to write group/subgroup summaries.",
    )
    parser.add_argument(
        "--tiers-output",
        type=Path,
        default=Path("assets/emoji/manifest/priority_tiers.json"),
        help="Where to write coverage tier metadata.",
    )
    parser.add_argument(
        "--database-output",
        type=Path,
        default=Path("assets/emoji/manifest/emoji.db"),
        help="Where to write the SQLite database.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    metadata, records = parse_emoji_test(args.emoji_test)
    resolve_relationships(records)
    tier_artifact = assign_priority_tiers(records)
    summary = validate_records(records)

    write_json_file(args.manifest_output, build_manifest_artifact(metadata, records))
    write_json_file(args.categories_output, build_categories_artifact(records))
    write_json_file(args.tiers_output, tier_artifact)
    write_sqlite_database(args.database_output, metadata, records)

    print(f"Parsed {summary['record_count']} records from {args.emoji_test}")
    print(f"Base records: {summary['base_count']}")
    print(f"Derived records: {summary['derived_count']}")
    print(f"JSON manifest -> {args.manifest_output}")
    print(f"SQLite database -> {args.database_output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
