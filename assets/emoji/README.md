# Exposure Emoji Control Plane

This directory holds the LLP 0097 control-plane artifacts and scaffolding.

Inputs:

- `unicode/emoji-test.txt`: official Unicode emoji sequence source
- `manifest/semantic_brief_overrides.json`: hand-authored semantic brief overrides for ambiguous/high-value emoji
- `manifest/reaction_benchmark_seed.json`: small benchmark/control set for reaction-heavy emoji
- `manifest/style_exploration_set.json`: locked round-1 style exploration subject set
- `prompts/style_tokens.json`: prompt-side style token configuration
- `prompts/negative_tokens.json`: negative prompt configuration
- `prompts/style_directions.round1.json`: locked round-1 style directions for prompt expansion

Generated outputs:

- `manifest/emoji_manifest.json`: canonical row-by-row manifest
- `manifest/emoji.db`: SQLite mirror of the manifest
- `manifest/categories.json`: group/subgroup summaries
- `manifest/priority_tiers.json`: Core 100 / Core 300 / Daily 600 tier assignments
- `manifest/reaction_benchmark.json`: benchmark resolved against manifest IDs
- `prompts/generated/round1-style-exploration.jobs.jsonl`: concrete generation jobs for the locked style exploration matrix
- `prompts/generated/round1-style-exploration.summary.json`: grouped JSON summary of the exported jobs
- `previews/contact-sheets/<set>/<run_id>/review.html`: self-contained local review page for a generation run
- `previews/contact-sheets/<set>/<run_id>/review_data.json`: structured review payload used to build the page

Useful commands:

```bash
python3 scripts/emoji/build_control_plane.py --repo-root .
python3 scripts/emoji/validate_manifest.py
python3 scripts/emoji/validate_svg.py
python3 scripts/emoji/export_generation_jobs.py
python3 scripts/emoji/run_generation_jobs.py --direction warm-balanced --max-jobs 2
python3 scripts/emoji/build_review_page.py
# Live run:
# OPENAI_API_KEY=... python3 scripts/emoji/run_generation_jobs.py --direction warm-balanced --max-jobs 2 --execute
sqlite3 assets/emoji/manifest/emoji.db 'select priority_tier, count(*) from emoji_sequences group by 1 order by 1;'
```
