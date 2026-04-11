# Exposure Mono

This directory holds the tracked workspace for LLP 0098.

What is tracked here:

- `config/build-config.json` - repo-local settings for the mono workspace, metric scaffold, required coverage tiers, and reference source locations.
- `refs/` - vendored source references, benchmark fonts, and licensing material.
- `research/` - generated analysis summaries, control-glyph studies, and review sheets worth keeping.
- `specimens/` - stable proofing text used throughout the project.
- `manifests/` - glyph tracking and coverage bookkeeping.
- `src/` - the current checked-in mono source skeleton and designspace.

What is generated locally and ignored by git:

- `build/` - built font binaries and compact machine-readable reports.
- `qa/renders/` - specimen render outputs.
- `qa/diffs/` - comparison images and raster diff output.

Current status:

- Phase 0 of LLP 0098 is being executed in-repo.
- The initial source skeleton is a bootstrap workspace for engineering, raster QA, and review loops.
- It is not the final type-design answer. The 9x15 reference is here to anchor proportion and character, not to justify shipping traced bitmap outlines.

The intended execution flow is:

1. fetch and vendor the reference corpus
2. generate the metric and reference reports
3. bootstrap the source skeleton and designspace
4. build static Regular and Bold artifacts
5. render and review specimens

The scripts for that live under `scripts/fonts/exposure_mono/`.
