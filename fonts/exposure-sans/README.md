# Exposure Sans

**Exposure Sans is a modified version of [Inter](https://github.com/rsms/inter),
copyright (c) 2016 The Inter Project Authors, created by Rasmus Andersson and
contributors and released under the [SIL Open Font License 1.1](https://scripts.sil.org/OFL).**

The letterforms are Inter's. Expose's contribution is a set of refinements to
vertical proportions, apertures, spacing, and default character variants. That
credit is required on every surface that names this font, and the build enforces
it — see [LLP 0158](../../llp/0158-derived-typeface-attribution.principle.md).
The upstream license ships as `build/OFL.txt` alongside the binaries and must
travel with them wherever they go.

This directory is the tracked workspace for [LLP 0096](../../llp/0096-exposure-sans-implementation-plan.plan.md).
The design brief is [LLP 0092](../../llp/0092-exposure-sans-system-font.rfc.md);
the method for converging it is [LLP 0160](../../llp/0160-parametric-type-design-and-tournament-evaluation.plan.md).

## Tracked here

- `config/build-config.json` — repo-local settings for the build.
- `specimens/` — browser-viewable proofing assets pointing at generated fonts.

## Generated locally, ignored by git

- `src/` — Inter source packages, copied and renamed as the working source tree.
- `build/` — built variable and static binaries, plus `OFL.txt`.
- `reports/` — validation output: metric snapshots, attribution checks,
  fontbakery logs.

## Build

```sh
python3 scripts/fonts/build_exposure_sans.py
```

Fetches Inter into `vendor/inter`, copies and renames the source, builds
variable and static faces, and validates naming, glyph coverage, metrics, and
tabular-figure behavior. **The build fails if any face does not credit The Inter
Project Authors.**

## Current state

No design change has been made yet. `metric_override.enabled` is `false` and the
built metrics are identical to Inter's — ascender 1984, descender −494, x-height
1118, cap height 1490 at 2048 UPM. Exposure Sans today is Inter with a different
name and correct credit.

The design targets in LLP 0092 (x-height 0.5459 → 0.527 em, overshoot 6.8 →
10/1000, opened apertures) are unstarted. LLP 0096 Phase 0 — the rasterizer
contract and the specimen harness — comes first, because the current validation
path renders through FreeType while the product ships its own Rust rasterizer.
