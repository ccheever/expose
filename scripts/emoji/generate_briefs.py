#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from emoji_pipeline import (
    assign_briefs_and_prompts,
    assign_priority_tiers,
    build_manifest_artifact,
    build_reaction_benchmark_artifact,
    load_json_file,
    parse_emoji_test,
    resolve_relationships,
    validate_records,
    write_json_file,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate semantic briefs, prompt tokens, and benchmark artifacts.")
    parser.add_argument(
        "--emoji-test",
        type=Path,
        default=Path("assets/emoji/unicode/emoji-test.txt"),
        help="Path to emoji-test.txt.",
    )
    parser.add_argument(
        "--semantic-overrides",
        type=Path,
        default=Path("assets/emoji/manifest/semantic_brief_overrides.json"),
        help="Human-authored semantic brief overrides.",
    )
    parser.add_argument(
        "--benchmark-seed",
        type=Path,
        default=Path("assets/emoji/manifest/reaction_benchmark_seed.json"),
        help="Seed data for the small ambiguous-emoji benchmark.",
    )
    parser.add_argument(
        "--style-tokens",
        type=Path,
        default=Path("assets/emoji/prompts/style_tokens.json"),
        help="Prompt-side style token configuration.",
    )
    parser.add_argument(
        "--negative-tokens",
        type=Path,
        default=Path("assets/emoji/prompts/negative_tokens.json"),
        help="Negative prompt token configuration.",
    )
    parser.add_argument(
        "--manifest-output",
        type=Path,
        default=Path("assets/emoji/manifest/emoji_manifest.json"),
        help="Where to write the enriched manifest.",
    )
    parser.add_argument(
        "--benchmark-output",
        type=Path,
        default=Path("assets/emoji/manifest/reaction_benchmark.json"),
        help="Where to write the enriched benchmark artifact.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    metadata, records = parse_emoji_test(args.emoji_test)
    resolve_relationships(records)
    assign_priority_tiers(records)

    semantic_overrides = load_json_file(args.semantic_overrides, {})
    benchmark_seed = load_json_file(args.benchmark_seed, {"version": 1, "description": "", "samples": []})
    style_tokens = load_json_file(args.style_tokens, {})
    negative_tokens = load_json_file(args.negative_tokens, {})

    assign_briefs_and_prompts(records, semantic_overrides, style_tokens, negative_tokens)
    summary = validate_records(records)

    write_json_file(args.manifest_output, build_manifest_artifact(metadata, records))
    write_json_file(args.benchmark_output, build_reaction_benchmark_artifact(records, benchmark_seed))

    print(f"Generated semantic briefs for {summary['record_count']} records")
    print(f"Enriched manifest -> {args.manifest_output}")
    print(f"Benchmark artifact -> {args.benchmark_output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
