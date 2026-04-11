#!/usr/bin/env python3
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

from emoji_pipeline import load_json_file, write_json_file


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Expand the locked style exploration set into concrete generation jobs."
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path("assets/emoji/manifest/emoji_manifest.json"),
        help="Enriched emoji manifest JSON.",
    )
    parser.add_argument(
        "--style-set",
        type=Path,
        default=Path("assets/emoji/manifest/style_exploration_set.json"),
        help="Locked round-1 style exploration set.",
    )
    parser.add_argument(
        "--style-directions",
        type=Path,
        default=Path("assets/emoji/prompts/style_directions.round1.json"),
        help="Locked round-1 style directions.",
    )
    parser.add_argument(
        "--output-jsonl",
        type=Path,
        default=Path("assets/emoji/prompts/generated/round1-style-exploration.jobs.jsonl"),
        help="Where to write JSONL generation jobs.",
    )
    parser.add_argument(
        "--output-summary",
        type=Path,
        default=Path("assets/emoji/prompts/generated/round1-style-exploration.summary.json"),
        help="Where to write a grouped JSON summary.",
    )
    return parser.parse_args()


def build_prompt(subject: Dict[str, Any], style_direction: Dict[str, Any], defaults: Dict[str, Any], manifest_row: Dict[str, Any]) -> str:
    prompt_lines = [
        "Create a single emoji concept for the Exposure Emoji round-1 style exploration.",
        f"Subject: {manifest_row['short_name']} {manifest_row['emoji']}",
        f"Semantic brief: {manifest_row['semantic_brief']}",
        f"Style direction: {style_direction['display_name']}. {style_direction['thesis']}",
        "Render requirements:",
        "- single isolated emoji only",
        "- centered composition on a transparent background",
        "- square composition suitable for a 128x128 vector emoji source",
        "- clear silhouette and internal structure at small sizes",
        "- no text, labels, border, badge, or decorative background",
        f"- must pass: {', '.join(subject['must_pass'])}",
        f"- review sizes: {', '.join(str(size) + 'px' for size in defaults['review_sizes_px'])}",
        "Style tokens:",
        "- " + "; ".join(manifest_row["prompt_tokens"] + style_direction["prompt_tokens"]),
        f"Role in exploration set: {subject['role']}. {subject['why_included']}",
    ]
    return "\n".join(prompt_lines)


def build_negative_prompt(manifest_row: Dict[str, Any], style_direction: Dict[str, Any]) -> str:
    tokens = manifest_row["negative_prompt_tokens"] + style_direction.get("negative_prompt_tokens", [])
    return ", ".join(tokens)


def validate_inputs(
    manifest: Dict[str, Any],
    style_set: Dict[str, Any],
    style_directions: Dict[str, Any],
) -> Dict[str, Dict[str, Any]]:
    manifest_rows = manifest["records"]
    manifest_by_id = {row["id"]: row for row in manifest_rows}

    seen_subject_ids = set()
    for item in style_set["items"]:
        subject_id = item["id"]
        if subject_id in seen_subject_ids:
            raise ValueError(f"Duplicate subject in style set: {subject_id}")
        seen_subject_ids.add(subject_id)

        if subject_id not in manifest_by_id:
            raise ValueError(f"Style set subject {subject_id} not found in manifest.")
        if not manifest_by_id[subject_id]["is_base"]:
            raise ValueError(f"Style set subject {subject_id} is not a base sequence.")

    seen_slugs = set()
    for direction in style_directions["directions"]:
        slug = direction["slug"]
        if slug in seen_slugs:
            raise ValueError(f"Duplicate style direction slug: {slug}")
        seen_slugs.add(slug)

    return manifest_by_id


# @ref LLP 0097#review-strategy — Humans should review small filtered batches,
# so generation needs explicit, comparable jobs rather than ad hoc prompts.
def main() -> int:
    args = parse_args()
    manifest = load_json_file(args.manifest, None)
    style_set = load_json_file(args.style_set, None)
    style_directions = load_json_file(args.style_directions, None)
    if manifest is None or style_set is None or style_directions is None:
        raise SystemExit("Missing required input JSON.")

    manifest_by_id = validate_inputs(manifest, style_set, style_directions)
    defaults = style_directions["generation_defaults"]
    style_set_name = style_set["name"]
    direction_jobs: List[Dict[str, Any]] = []

    for direction in style_directions["directions"]:
        for subject in style_set["items"]:
            manifest_row = manifest_by_id[subject["id"]]
            job = {
                "job_id": f"{style_set_name}__{direction['slug']}__{subject['id']}",
                "set_name": style_set_name,
                "set_status": style_set["status"],
                "style_direction_slug": direction["slug"],
                "style_direction_name": direction["display_name"],
                "style_direction_thesis": direction["thesis"],
                "unicode_sequence": manifest_row["unicode_sequence"],
                "emoji_id": manifest_row["id"],
                "emoji": manifest_row["emoji"],
                "short_name": manifest_row["short_name"],
                "bucket": subject["bucket"],
                "role": subject["role"],
                "why_included": subject["why_included"],
                "must_pass": subject["must_pass"],
                "priority_tier": manifest_row["priority_tier"],
                "priority_rank": manifest_row["priority_rank"],
                "semantic_brief": manifest_row["semantic_brief"],
                "candidates_requested": defaults["candidates_per_job"],
                "image_size_px": defaults["image_size_px"],
                "review_sizes_px": defaults["review_sizes_px"],
                "transparent_background": defaults["transparent_background"],
                "prompt": build_prompt(subject, direction, defaults, manifest_row),
                "negative_prompt": build_negative_prompt(manifest_row, direction),
                "metadata": {
                    "direction_axes": direction["axes"],
                    "direction_review_focus": direction.get("review_focus", []),
                    "manifest_prompt_tokens": manifest_row["prompt_tokens"],
                    "manifest_negative_prompt_tokens": manifest_row["negative_prompt_tokens"],
                    "direction_prompt_tokens": direction["prompt_tokens"],
                    "direction_negative_prompt_tokens": direction.get("negative_prompt_tokens", []),
                },
            }
            direction_jobs.append(job)

    args.output_jsonl.parent.mkdir(parents=True, exist_ok=True)
    with args.output_jsonl.open("w", encoding="utf-8") as handle:
        for job in direction_jobs:
            handle.write(__import__("json").dumps(job, ensure_ascii=False) + "\n")

    bucket_counts = Counter(job["bucket"] for job in direction_jobs)
    direction_counts = Counter(job["style_direction_slug"] for job in direction_jobs)

    summary = {
        "version": 1,
        "style_set": {
            "name": style_set["name"],
            "status": style_set["status"],
            "description": style_set["description"],
            "item_count": len(style_set["items"]),
        },
        "style_directions": {
            "name": style_directions["name"],
            "status": style_directions["status"],
            "direction_count": len(style_directions["directions"]),
            "generation_defaults": defaults,
        },
        "job_count": len(direction_jobs),
        "jobs_per_direction": dict(direction_counts),
        "jobs_per_bucket": dict(bucket_counts),
        "jobs": direction_jobs,
    }
    write_json_file(args.output_summary, summary)

    print(f"Exported {len(direction_jobs)} generation jobs")
    print(f"JSONL -> {args.output_jsonl}")
    print(f"Summary -> {args.output_summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
