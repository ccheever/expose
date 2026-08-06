# LLP 0096: Exposure Sans Implementation Plan

**Type:** Plan
**Status:** Draft
**Systems:** Typography, Build Tooling
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-10
**Revised:** 2026-08-05
**Related:** LLP 0006, LLP 0092, LLP 0157, LLP 0158, LLP 0159, LLP 0160

## Attribution

**Exposure Sans is a modified version of [Inter](https://github.com/rsms/inter),
copyright (c) 2016 The Inter Project Authors, used under the SIL Open Font
License 1.1.** Every step below operates on Inter's outlines and inherits the
attribution obligations in [LLP 0158](./0158-derived-typeface-attribution.principle.md),
which the build enforces.

## Summary

The step-by-step plan for building Exposure Sans as specified in LLP 0092.

The 2026-08-05 revision reorders the work substantially. The original plan led
with vertical metrics and ended with a large, unfalsifiable "warmth" phase; it
also validated through FreeType while the product ships its own rasterizer.
Both are corrected here. Design-target *numbers* live in LLP 0092; the method
for converging them lives in LLP 0160; this document is the sequencing.

## Status: what already exists

Considerable machinery is built. Recording it so the plan stops describing
finished work as upcoming:

- **Source acquisition and rename** — `scripts/fonts/build_exposure_sans.py`
  clones Inter to `vendor/inter`, copies the Roman and Italic glyphs packages
  into `fonts/exposure-sans/src`, and renames the family.
- **Build pipeline** — variable TTF and CFF2 for Roman and Italic, plus 18
  static instances (9 weights × 2), autohinting, fontbakery, and a JSON report
  at `fonts/exposure-sans/reports/`.
- **Attribution enforcement** — name-table credit is verified for every built
  face and the build fails without it (LLP 0158).
- **A shipping rasterizer** — `product/backend-headless/src/exposure_sans.rs`,
  a pure-Rust `ttf-parser` + in-tree scan converter with grayscale AA and
  linear-light blending (LLP 0157 rung 2). Two static instances totalling
  893,960 bytes are embedded in the stage0 payload.
- **Specimens** — text specimens in `fonts/exposure-sans/specimens/` and
  rendered PNGs in `docs/text-rasterization-samples/`.

**What does not exist: any design change whatsoever.** `metric_override.enabled`
is `false` and the built metrics are identical to Inter's — ascender 1984,
descender −494, x-height 1118, cap height 1490. Exposure Sans today is Inter
with a different name and correct credit. Every phase below is unstarted.

## Phase 0: Foundations

Everything downstream is judged through the rasterizer, so the rasterizer comes
first. This phase did not exist in the original plan and is the largest change
to it.

### 0.1 Rasterizer contract

The commit that added real glyph rendering observed that output is strong from
~14px up and that 12px is "visibly softer and thinner for want of grid fitting
and stem darkening." That is a rasterizer deficiency, and fixing it will do more
for perceived crispness than any outline editing.

- **Vertical-only grid fitting.** Snap baseline, x-height, and cap height to
  integer pixel boundaries; scale in y only. This is the bulk of what "slight
  hinting" provides and is roughly fifty lines in the existing scan converter.
- **Stem darkening.** Compensate the coverage loss that makes thin stems fade at
  small sizes.
- **Gamma-correct coverage.** Linear-light blending is already implemented;
  confirm the coverage-to-alpha curve is also correct, not just the blend.
- Each lands behind a flag with before/after specimens, since these change every
  golden image on the Exposure Sans path.

### 0.2 Specimen harness

Stage A of LLP 0160. Render an arbitrary font binary through the **shipping**
rasterizer across the size ladder (12, 14, 16, 17, 20, 24, 32 px), both
polarities, both weights, deterministically.

This replaces the FreeType/PIL validation scripts described in earlier revisions
of this document. Those tuned against a rasterizer we do not ship.

### 0.3 Gates

Stage B of LLP 0160 — the nine hard gates, wired into the build and CI.

### 0.4 Grid module

The metric work needs a target. LLP 0092's grid-alignment goal still depends on
a compositor grid module the repo does not define; `build-config.json` assumes
4px provisionally. Confirm or replace it before Phase 1 freezes vertical
metrics. This remains the one genuine external dependency.

## Phase 1: Vertical proportions

The primary design change. Targets are in LLP 0092's design-target table:
x-height 0.5459 → 0.527 em at held cap height, `l`-to-x gap 0.182 → 0.198,
overshoot 6.8 → 10/1000.

### 1.1 Implement the `x_height` knob

Not a metric edit — a transform on the lowercase outlines with mandatory stroke
compensation. Scaling lowercase vertically at constant advance width thins
horizontal strokes by ~3.5% while leaving vertical stems untouched, which
lightens the face and corrupts its stress. `x_height` and `bar_weight` are
applied together or not at all.

### 1.2 Implement `overshoot`

Round extrema displaced relative to a flat reference. Mechanically simple and
independently verifiable.

### 1.3 Climb

Coordinate ascent per LLP 0160 Stage E, tournament-judged against anchors,
freezing values into LLP 0092's table with their rationale.

### 1.4 Metrics, grid alignment, cross-weight

Once proportions are frozen: set `OS/2` and `hhea` vertical metrics, set
`fsSelection` bit 7 (`USE_TYPO_METRICS`), compute `usWinAscent`/`usWinDescent`
from actual bounds, and verify line heights land on the grid module at each
target size. Vertical metrics must be identical across all 9 weights, and
switching weights must not shift text vertically.

## Phase 2: Apertures and crispness

These are one phase because they trade against each other and must be judged
together.

### 2.1 Apertures

Open `c`, `e`, `s`, `a`, `g`, and secondarily `r`, `f`, `t`, `y`. This buys back
the small-size legibility that the x-height reduction costs, and independently
fixes the spotty texture Inter shows in dense UI at 12–14px.

### 2.2 Flat tangent extension

The measurable crispness lever: extend the near-flat region at round extrema so
round letters rasterize as consistent-width columns. Define the metric as the
vertical extent over which the outline stays within 1% of its extremum, and
target it directly.

### 2.3 Verify the trade

The x-height reduction and the aperture opening must be judged as a pair at
12px on real hardware. If apertures do not recover the loss, back off x-height
toward 0.535 rather than abandoning the direction (LLP 0092 risk 3).

## Phase 3: Digits, tabular figures, and tracking

### 3.1 Digits

The clock, battery percentage, and notification badges are the most-looked-at
text in the OS. Tabular figures share one advance width; the colon is centered
vertically for clock use rather than sitting on the baseline; no layout shift
across the test pairs in `build-config.json` (`9:59 AM` → `10:00 AM`,
`11:11` → `00:00`, `99` → `100`, `$1,234.56` → `$9,876.54`).

Per LLP 0092, digits stay neutral. This is refinement, not the place to put
character.

### 3.2 Character variants

Default to Inter's defaults. Adopt a variant only where it measurably reduces
misreads without adding flavor. Disambiguation forms — tailed `l`, slashed zero
— are declined here and belong to Exposure Mono (LLP 0093), with the OS routing
codes, hashes, and identifiers to Mono.

### 3.3 Tracking curve

A size→letterspacing table applied by the text layer. This is the substitute for
optical sizing: a large share of the benefit for a small fraction of the work.

## Phase 4: (deleted)

The former "warmth and personality" phase is **removed, not deferred**. LLP 0092
sets the personality budget to zero and routes all expressive typography to
Exciting (LLP 0159). Nothing replaces this phase; the absence is the decision.

## Phase 5: Optical sizing — deferred

A true `opsz` axis with a separate Display master remains desirable and out of
scope for v1. The Phase 3.3 tracking curve stands in. Revisit only after Phases
0–3 are complete and shipping.

## Build pipeline

`scripts/fonts/build_exposure_sans.py` is the single entry point: fetch → rename
→ build variable (TTF + CFF2) → instantiate statics → autohint → validate →
report. It copies `vendor/inter/LICENSE.txt` to the build directory on every run
and fails if any face lacks attribution.

**Hinting.** Per LLP 0006, rendering uses slight hinting. No `ttfautohint` on
variable fonts — manual hints on variable outlines are fragile. Static instances
get conservative autohinting (`--stem-width-mode=nnn`, `--increase-x-height=0`).
Note that the shipping Rust rasterizer executes no hints at all, which is
precisely why Phase 0.1's grid fitting matters.

**CI.** Font build, gates, and the attribution check run on every change under
`fonts/` or `scripts/fonts/`. Artifacts archived.

## Variable vs. static

Ship variable as primary, statics as fallback. One variable file is smaller than
nine statics, the continuous weight axis lets the compositor request
intermediate weights, and Inter's source is designed for it.

The stage0 payload currently embeds two statics because it must be
filesystem-independent and small (LLP 0157). That is an interim constraint, not
a decision against variable fonts.

## Integration

```
system/fonts/
  ExposureSansVariable.ttf         # primary
  ExposureSans-Regular.ttf         # static fallback, weight 400
  ExposureSans-Bold.ttf            # static fallback, weight 700
  OFL.txt                          # required alongside the binaries
```

The compositor loads Exposure Sans as the default UI font with the fallback
chain Exposure Sans → Noto Sans → Noto Sans CJK → Exposure Emoji / Noto Color
Emoji, applies the `wght` axis from the requested weight, applies the Phase 3.3
tracking curve by rendered size, and enforces rendering settings regardless of
font. Apps requesting the system font get Exposure Sans with no code changes.

Settings → About → Legal Notices lists Inter with its copyright and the full OFL
text (LLP 0158).

## Testing

**Automated:** build succeeds; the nine gates pass; metrics match frozen targets
and are grid-aligned; tabular figures do not shift; glyph coverage matches
upstream; attribution present in every face; identity records free of the
upstream name.

**Judged:** tournament rounds per LLP 0160 — blinded, pairwise, with anchors.

**Manual:** weight ramp across all 9 weights; clock, timer, badge, and table
contexts with changing values; Exposure Sans beside Exposure Serif and Exciting
in real layouts; and **on-device rendering on a Nothing and a Pixel bench unit
before any value is frozen.**

## Sequence

```
Phase 0  Foundations
  0.1 Rasterizer contract       <- independent, start immediately
  0.2 Specimen harness          <- needs 0.1 to be meaningful
  0.3 Gates                     <- independent
  0.4 Grid module               <- needs compositor input (external dependency)

Phase 1  Vertical proportions   <- needs 0.1, 0.2, 0.3
  1.1 x_height + bar_weight
  1.2 overshoot
  1.3 Climb                     <- needs LLP 0160 Stage D calibration
  1.4 Metrics and grid          <- needs 0.4 and frozen 1.3

Phase 2  Apertures + crispness  <- needs Phase 1 frozen
Phase 3  Digits and tracking    <- 3.1/3.2 parallel with Phase 1; 3.3 after Phase 2
Phase 5  Optical sizing         <- deferred past v1
```

**Critical path:** rasterizer contract → specimen harness → tournament
calibration → Phase 1 climb → Phase 2.

## What "done" looks like for v1

Phases 0 through 3: a font with its own name and honest credit, proportions that
are ours rather than Inter's, apertures and rasterization tuned together for
crispness at 12–14px, and digits that hold still in the status bar.

If Phase 2 or 3 slips, ship Phase 0+1 — the proportion change alone is the
difference between a rename and a typeface. If Phase 1 slips, ship upstream
Inter with correct attribution. It is a very good font, and shipping it is not
a failure.
