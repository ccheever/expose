#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from emoji_pipeline import (
    assign_briefs_and_prompts,
    assign_priority_tiers,
    build_categories_artifact,
    build_manifest_artifact,
    build_reaction_benchmark_artifact,
    download_unicode_emoji_test,
    ensure_directories,
    load_json_file,
    parse_emoji_test,
    resolve_relationships,
    validate_records,
    write_json_file,
    write_sqlite_database,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="End-to-end builder for the LLP 0097 emoji control plane.")
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path("."),
        help="Repository root. Paths are resolved relative to this directory.",
    )
    parser.add_argument(
        "--unicode-url",
        default="https://unicode.org/Public/emoji/latest/emoji-test.txt",
        help="Official Unicode emoji-test.txt URL.",
    )
    parser.add_argument(
        "--refresh-unicode",
        action="store_true",
        help="Download emoji-test.txt even if it already exists locally.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    repo_root = args.repo_root.resolve()
    assets_root = repo_root / "assets" / "emoji"
    unicode_dir = assets_root / "unicode"
    manifest_dir = assets_root / "manifest"
    prompts_dir = assets_root / "prompts"
    candidates_dir = assets_root / "candidates"
    previews_dir = assets_root / "previews"
    font_dir = assets_root / "font"

    ensure_directories(
        [
            unicode_dir,
            manifest_dir,
            prompts_dir,
            candidates_dir / "raw",
            candidates_dir / "traced",
            candidates_dir / "normalized",
            assets_root / "svg" / "source",
            previews_dir / "contact-sheets",
            previews_dir / "sizes",
            font_dir / "build",
            font_dir / "colrv1",
        ]
    )

    emoji_test_path = unicode_dir / "emoji-test.txt"
    source_metadata_path = unicode_dir / "source.json"
    if args.refresh_unicode or not emoji_test_path.exists():
        download_unicode_emoji_test(args.unicode_url, emoji_test_path, source_metadata_path)

    metadata, records = parse_emoji_test(emoji_test_path)
    resolve_relationships(records)
    priority_tiers = assign_priority_tiers(records)

    semantic_overrides = load_json_file(manifest_dir / "semantic_brief_overrides.json", {})
    benchmark_seed = load_json_file(
        manifest_dir / "reaction_benchmark_seed.json",
        {"version": 1, "description": "", "samples": []},
    )
    style_tokens = load_json_file(prompts_dir / "style_tokens.json", {})
    negative_tokens = load_json_file(prompts_dir / "negative_tokens.json", {})

    assign_briefs_and_prompts(records, semantic_overrides, style_tokens, negative_tokens)
    summary = validate_records(records)

    write_json_file(manifest_dir / "emoji_manifest.json", build_manifest_artifact(metadata, records))
    write_json_file(manifest_dir / "categories.json", build_categories_artifact(records))
    write_json_file(manifest_dir / "priority_tiers.json", priority_tiers)
    write_json_file(
        manifest_dir / "reaction_benchmark.json",
        build_reaction_benchmark_artifact(records, benchmark_seed),
    )
    write_sqlite_database(manifest_dir / "emoji.db", metadata, records)

    print("Emoji control plane generated successfully.")
    print(f"Unicode source: {emoji_test_path}")
    print(f"Manifest JSON: {manifest_dir / 'emoji_manifest.json'}")
    print(f"SQLite DB: {manifest_dir / 'emoji.db'}")
    print(f"Tier counts: {summary['tier_counts']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
