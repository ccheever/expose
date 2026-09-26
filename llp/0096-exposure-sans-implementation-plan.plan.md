# LLP 0096: Exposure Sans Build Runbook

**Type:** Plan
**Status:** Draft
**Systems:** Typography, Build Tooling
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-10
**Revised:** 2026-09-26
**Related:** LLP 0006, LLP 0092, LLP 0157, LLP 0158, LLP 0159, LLP 0160, LLP 0164

## Attribution

**Exposure Sans is a modified version of [Inter](https://github.com/rsms/inter),
copyright (c) 2016 The Inter Project Authors, used under the SIL Open Font
License 1.1.** Every step below operates on Inter's outlines and inherits the
obligations in [LLP 0158](./0158-derived-typeface-attribution.principle.md),
which the build enforces.

## What this document is

The **executable process** for building Exposure Sans. Three documents divide
the work and none of them repeats another:

| Document | Answers |
|---|---|
| LLP 0092 | *What* we are building and *why* — the brief, the numeric design targets, the anti-goals |
| LLP 0160 | *How we decide* — knob layer, gates, tournament, judges, optimizer |
| **LLP 0096 (this)** | *What you actually do* — environment, file layout, commands, one worked round end to end |

The 2026-08-12 revision converts this document from phase sequencing into a
runbook. The phase structure survives as the map at the end; the body is now
mechanics.

## Quick reference

```sh
# environment (once)
bash scripts/fonts/bootstrap_font_toolchain.sh
source .venv/fonts/bin/activate

# build and validate the current source tree
python3 scripts/fonts/build_exposure_sans.py all

# validate an existing build without rebuilding
python3 scripts/fonts/build_exposure_sans.py validate

# build one candidate from a knob spec
python3 scripts/fonts/build_candidate.py fonts/exposure-sans/candidates/<id>.json

# render a candidate through the shipping rasterizer
python3 scripts/fonts/render_specimens.py --candidate <id>

# run one tournament round
python3 scripts/fonts/tournament.py --round <NN>
```

Everything after `build_exposure_sans.py` is Stage A–D work that does not exist
yet. Building it is the first half of this runbook.

## Status

**Executed 2026-08-12.** Stages A–D were built (adapted from the Exciting
pipeline) and Phase 1 ran to a decisive conclusion the same day. The
authoritative implementation spec — including deliberate amendments to this
runbook (candidate fast path over instanced statics, per-face script dir,
interpolation gate deferred to productionization, fontbakery at freeze time,
explicit ballot cell lists, SF/Helvetica dropped from per-round ballots) —
is `fonts/exposure-sans/SPEC.md`. The round record is
`fonts/exposure-sans/tournament/SUMMARY.md`; frozen decisions are in
`fonts/exposure-sans/decisions.md`.

**Phase 1 outcome:** `x_height` frozen at upstream 0.5459 — every reduction
lost to upstream Inter on held-out material once the tournament was
calibrated (anchor rule). `overshoot` frozen at upstream 6.8/1000 by
measurement (sub-perceptual at v1 sizes). **No custom outline transform was promoted.** The
2026-09-12 V1 integration pass embedded the existing variable font, selected real
weights and upstream optical sizes, and fixed fractional positioning/device
scale in the rasterizer. See LLP 0092 § Quiet UI comparison. The previous
claim that vertical hinting must gate every useful improvement was too broad:
first evaluate the corrected unhinted renderer at the intended density.
Aperture was subsequently tested in round 03 and frozen at upstream too.

**Stage A–D machinery** (all under `scripts/fonts/exposure_sans/`,
self-tested, deterministic — see SPEC.md for contracts):

- `knobs/` — `bar_weight` (anisotropic weight mix), `x_height` (piecewise
  vertical remap), `overshoot` (banded extremum displacement), `tracking`
  (advance scale, used by the degraded anchor), `aperture` (stub, Phase 2).
- `build_candidate.py` / `make_ladder.py` — knob spec → static 400/700
  binaries in seconds, ids content-addressed from the canonical knobs JSON.
- `gates.py` — the nine hard gates, thresholds self-calibrated against the
  identity candidate.
- `render_specimens.py` — multi-line paragraph specimens through the shipping
  rasterizer, byte-deterministic.
- `make_ballots.py` / `collect_votes.py` / `prepare_anchors.py` — blinded
  pairwise ballots, vote joining, anchor instancing;
  `scripts/fonts/exciting/bradley_terry.py` reused for aggregation.

**Foundations that predate this work:**

- `scripts/fonts/build_exposure_sans.py` — clones Inter to `vendor/inter`, copies
  and renames the source, builds variable TTF/CFF2 for Roman and Italic plus 18
  static instances, autohints, runs fontbakery, writes
  `fonts/exposure-sans/reports/exposure-sans-report.json`, and **fails the build
  if any face does not credit The Inter Project Authors** (LLP 0158).
- `product/backend-headless/src/exposure_sans.rs` — the shipping rasterizer.
  Pure-Rust `ttf-parser` plus an in-tree scan converter, grayscale AA,
  sRGB coverage blending, no hinting (LLP 0157 rung 2 and LLP 0006).
- `product/backend-headless/examples/render_text_samples.rs` — renders specimen
  scenes through that rasterizer to PPM.
- `scripts/render-rung2-text-samples.py` — dependency-free PPM→PNG conversion.
- Text specimens in `fonts/exposure-sans/specimens/`.

**Current working baseline, owner-selected 2026-09-12: V2.** The product now
embeds `versions/ExposureSans-V2.ttf` (884,384 bytes): proportional scale
2015/2048, source optical range 14.75–29.5 re-exposed as 14–32. Regular
text-master x-height is 1097 and cap height 1466 at 2048 UPM. V1 remains
preserved at tag `exposure-sans-quiet-v1`; August results above are historical
evidence, not a claim that the product still uses unmodified outlines.

LLP 0092 § Proposed refinement priorities after V2 records the next proposed
sequence: spacing, small-text optical behavior and rendering first. Selection
of V2 does not approve or implement that whole sequence. The static candidate
pipeline below still targets the historical upstream input; rebase and
namespace it before using it for new V2 experiments.

## Part 1 — Environment

```sh
bash scripts/fonts/bootstrap_font_toolchain.sh
source .venv/fonts/bin/activate
python3 scripts/fonts/build_exposure_sans.py all
```

That last command must succeed, print `Attribution check passed for 22 faces.`,
and leave binaries in `fonts/exposure-sans/build/`. If it doesn't, stop — every
later stage builds on it.

Rust side: `cargo test -p expose-backend-headless` must pass. That suite covers
the rasterizer the whole evaluation loop depends on.

## Part 2 — Layout

Existing paths plus the ones the loop adds:

```
fonts/exposure-sans/
  config/build-config.json        # existing: sizes, grid module, tabular pairs
  specimens/                      # existing: specimen text + proof pages
  build/                          # existing: binaries + OFL.txt (gitignored)
  reports/                        # existing: validation JSON (gitignored)
  candidates/<id>.json            # NEW: one knob spec per candidate
  harness/<id>/                   # NEW: rendered PNG grids (gitignored)
  tournament/round-NN/            # NEW: pairs.json, ballots/, result.json
  decisions.md                    # NEW: the frozen-knob log

scripts/fonts/
  build_exposure_sans.py          # existing
  knobs/                          # NEW: one module per knob
  build_candidate.py              # NEW: knob spec -> binaries
  render_specimens.py             # NEW: binaries -> PNG grids
  gates.py                        # NEW: the nine hard gates
  tournament.py                   # NEW: pair generation, judging, aggregation
```

**A candidate is a knob spec.** Its id is a short hash of the canonicalized
JSON, so the same knobs always produce the same id and everything downstream —
build directory, specimen grid, ballots — keys off it.

```json
{
  "base": "inter-4.1",
  "knobs": { "x_height": 0.527, "bar_weight": 0.965, "overshoot": 10 }
}
```

## Part 3 — Stage A: the specimen harness

**This is the first thing to build and the one with a real blocker.**

### 3.1 The blocker

`product/backend-headless/src/exposure_sans.rs` embeds the variable face as
`VARIABLE_BYTES`. The existing `font-harness` Cargo feature exposes
`RuntimeFont` for path-loaded candidates without adding runtime file access to
the product. Both paths shape and scan-convert with the same variation and
fractional-position machinery. Optional `weight` and `optical_size` fields in
a harness batch select existing font axes; absent fields preserve the font's
or static instance's own defaults.

### 3.2 The harness

`render_specimens.py --candidate <id>` renders through the **shipping**
rasterizer across:

- size ladder: 12, 14, 16, 17, 20, 24, 32 px
- both polarities: dark-on-light and light-on-dark
- both weights: 400 and 700
- every file in `fonts/exposure-sans/specimens/`

Output to `fonts/exposure-sans/harness/<id>/`: one labeled grid for humans, one
unlabeled grid for judging, and **individual tight crops per glyph-of-interest
per size**. The crops matter — LLP 0160's judges work far better cropping and
verifying iteratively than squinting at one enormous sheet, and a
full-resolution image costs on the order of 4,800 visual tokens.

Reuse the PPM→PNG conversion already in `scripts/render-rung2-text-samples.py`
rather than adding an image dependency.

**Determinism is a requirement, not a nicety:** two runs on the same candidate
must produce byte-identical PNGs, or the tournament is comparing noise.

### 3.3 Why this replaces the old validation

Earlier revisions of this document validated through FreeType and PIL. The
product ships a hand-written Rust scan converter. Tuning a font against a
rasterizer we do not ship optimizes the wrong objective — this was a live defect,
not a hypothetical.

## Part 4 — Stage B: the gates

`scripts/fonts/gates.py`, run before anything reaches a judge. The nine gates are
specified in LLP 0160; the mechanics:

| Gate | Implementation |
|---|---|
| Attribution | `name_table_report()` from `build_exposure_sans.py`, already written |
| fontbakery | universal profile, no FAIL |
| Interpolation | build every master pair; intermediate instances must compile |
| Contour integrity | fontTools pens: no self-intersections, extrema on curve |
| Stem consistency | σ/μ of vertical stem widths across lowercase, below threshold |
| Min stem coverage | measured at 12px **through the shipping rasterizer** |
| Tabular stability | shape the pairs in `build-config.json`, assert zero advance shift |
| Coverage | glyph set matches upstream |
| Vertical metrics | identical across all 9 weights |

Wire into CI on any change under `fonts/` or `scripts/fonts/`. These are cheap
and independently valuable — they catch regressions whether or not the
tournament ever runs.

## Part 5 — Stage C: the knob layer

A knob is a deterministic transform over a UFO, applied between `glyphs2ufo` and
`fontmake`. One module per knob in `scripts/fonts/knobs/`, uniform signature:

```python
def apply(ufo, value: float) -> None:
    """Mutate `ufo` in place. Must be idempotent and order-declared."""
```

Build the first three end to end before adding the rest — three is enough to
exercise the whole loop and surface the integration problems.

**`x_height` + `bar_weight`.** The primary change and the one with a trap:
scaling lowercase vertically at constant advance width thins horizontal strokes
by ~3.5% while leaving vertical stems untouched, which lightens the face and
corrupts its stress. The two knobs are applied together or not at all; the
module should refuse to run alone.

**`overshoot`.** Displace round extrema relative to a flat reference. Simple and
independently verifiable — good second knob precisely because it isolates
cleanly.

**`aperture`.** Terminal displacement on `c e s a g`, then secondarily
`r f t y`. This is what buys back the small-size legibility the x-height
reduction costs.

Gradients, when needed, come from finite differences — ~30 builds for a numeric
gradient over 15 knobs, and a build is seconds. LLP 0160 explains why we do not
need a differentiable rasterizer.

## Part 6 — Stage D: the tournament

`scripts/fonts/tournament.py`. Mechanics:

**Pair generation.** Every candidate in the round against every other, plus the
anchors — upstream Inter, SF, Helvetica, and one deliberately degraded
candidate. Each pair is emitted twice, in both orders.

**Ballots.** One JSON file per judgment in `tournament/round-NN/ballots/`,
recording candidate ids, presentation order, judge, question, verdict, and the
specimen crops shown. Ballots are the audit trail; the aggregate is derived.

**Judges** per LLP 0160 § Judges: `claude-opus-5` primary, `claude-sonnet-5`
secondary on every pair, `claude-opus-4-8` on a sampled subset for diversity,
`claude-haiku-4-5` as a cheap pre-screen. Give each judge a crop tool rather
than one giant grid.

**Questions are decomposed and perceptual, never preference.** This is the load-
bearing detail with the owner out of the per-round loop:

- *"In which sample does the typeface call less attention to itself while
  remaining easy to read?"*
- *"In which does the word shape resolve faster at 14px?"*
- *"Which has more even color across the paragraph?"*
- *"In which do `c`, `e`, and `s` stay more open at 12px?"*

Never *"which is more beautiful"* — that question optimizes toward attractive
and away from correct.

**Aggregation.** Bradley-Terry over the ballots. Report the order-disagreement
rate alongside the ranking; a high rate means position bias, not a close call.

**Rejection rules, applied automatically:**

- loses to upstream Inter → rejected, regardless of rank
- degraded anchor ranked above last by any judge → discard that judge's round
- primary and secondary disagree on a pair the pre-screen called easy → flag the
  question, not the pair

**Calibrate before trusting** (LLP 0160 Stage D). The one piece of human
judgment the loop needs is a fixed set of ~12 deliberately easy pairs Charlie
rates once. Collect it before the first real round.

## Part 7 — A worked round

The first real round, start to finish. Everything else is this shape.

**Knob:** `x_height` (with `bar_weight` compensation).
**Ladder:** 0.5459, 0.541, 0.535, 0.527, 0.521 — five points spanning LLP 0092's
target of 0.527. Note 0.5459 is upstream Inter's value, so it doubles as the
regression anchor.

```sh
# 1. Write five candidate specs
python3 scripts/fonts/make_ladder.py --knob x_height \
    --values 0.5459,0.541,0.535,0.527,0.521 --out fonts/exposure-sans/candidates/

# 2. Build each
for spec in fonts/exposure-sans/candidates/xh-*.json; do
    python3 scripts/fonts/build_candidate.py "$spec"
done

# 3. Gate each — failures never reach a judge
python3 scripts/fonts/gates.py --candidates 'xh-*'

# 4. Render through the shipping rasterizer
python3 scripts/fonts/render_specimens.py --candidates 'xh-*'

# 5. Judge
python3 scripts/fonts/tournament.py --round 01 --candidates 'xh-*' --anchors all
```

**What to look at in the result.** Not the winner alone — the shape of the
ranking. A clean monotonic ordering means the knob does what LLP 0092 predicts.
A ranking that peaks in the middle and falls off at both ends is the expected
and healthy result. A flat ranking means the knob does not matter at these sizes
and the ladder should widen before concluding anything.

**Then confirm on hardware.** The winner and its two neighbours go onto a
Nothing or Pixel bench unit before the value is frozen. The harness models the
rasterizer; the phone *is* the rasterizer.

**If the winner is 0.5459 (upstream), the change is rejected.** That is the
anchor doing its job, and it is a real possible outcome.

## Part 8 — Freezing a decision

Every frozen knob gets an entry in `fonts/exposure-sans/decisions.md`:

```markdown
## x_height = 0.527

**Frozen:** 2026-08-20 · **Round:** 01 · **Candidate:** xh-527-a1b2c3

Won a five-way ladder (0.5459 / 0.541 / 0.535 / 0.527 / 0.521) against
upstream Inter, SF, and Helvetica anchors. Bradley-Terry margin over
runner-up (0.535): 0.18. Order-disagreement rate 6%.

Confirmed on N-SILVER at 12/14/16px, both polarities, 2026-08-21.

Co-applied: bar_weight = 0.965 (mandatory compensation).
Supersedes: LLP 0092 design-target table row "x-height / em".
```

Then update LLP 0092's design-target table to show the frozen value. **A knob
whose decision is not written down is not frozen** — the record is what makes
the typeface defensible later, and "the optimizer converged there" is not a
design rationale.

## Part 9 — Phase map

The phases from earlier revisions, re-sequenced 2026-08-12 after the Phase 1
outcome (rounds 01–02: grid alignment dominates proportion at UI sizes):

| Phase | Knobs | Status / depends on |
|---|---|---|
| 0 — Foundations | none | **Complete** — harness, gates, knob layer, tournament all exist |
| 1 — Proportions | `x_height`+`bar_weight`, `overshoot` | **Frozen at upstream** (decisions.md); re-test after evaluating the corrected fractional/device-density renderer |
| 2a — Apertures | `aperture` | **Frozen at upstream** (round 03: real but exactly offsetting trade, ties don't beat the anchor); knob proven, re-test with 2b |
| 2b — Crispness | `flat_tangent` | Unmeasured; first evaluate the corrected renderer, as for the Phase 1 re-test |
| 3 — Digits + tracking | tabular metrics, `tracking_curve` | tracking after Phase 2a |
| 4 — *(deleted)* | — | Personality budget is zero (LLP 0092); the absence is the decision |
| 5 — Optical sizing | `opsz` axis | Existing upstream axis integrated 2026-09-12: logical size clamped to 14–32; custom optical masters and policy optimization remain open |

**Rasterizer checkpoint, 2026-09-12:** fractional glyph placement and actual
device-scale outline rendering now land before any new hinting. The August
ballots used the previous renderer; they do not establish that vertical grid
fitting is necessary at high density. Re-evaluate the corrected pipeline
before choosing that trade. Remaining work is in
`issues/20260812-exposure-sans-phase2-residue.md`.

**Vertical fitting, 2026-09-26:** the rasterizer now fits text below 24 device
pixels per em (LLP 0006 § Rendering configuration), and harness jobs take
`"fit": "vertical"`. Phase 1 and 2 re-tests at 12–16px should judge fitted
renders, since that is what the product now draws at those sizes.

## Part 10 — Release

1. `python3 scripts/fonts/build_exposure_sans.py all` with frozen knob values in
   `build-config.json`. Attribution check must pass for all 22 faces.
2. Copy `build/ExposureSansVariable.ttf` into `product/backend-headless/fonts/`, verify
   `OFL.txt` sits beside them, and update the byte counts in that directory's
   README and in LLP 0157.
3. `cargo test -p expose-backend-headless` — outline changes *will* move golden
   hashes on the Exposure Sans path. Regenerate deliberately and review the
   diffs; the 5x7 fixture path must stay byte-identical.
4. Run `.venv/fonts/bin/python scripts/fonts/render_quiet_ui_comparison.py`
   for reproducible same-scene before/after renders, then inspect both densities
   and polarities. The base revision and source/image hashes are recorded.
5. Owner acceptance on a real device (LLP 0160 § The owner's checkpoints).

## When the loop stalls

| Symptom | Reading |
|---|---|
| Ranking is flat across the whole ladder | Knob doesn't matter at these sizes. Widen the ladder; if still flat, drop the knob |
| High order-disagreement rate | Position bias or a badly-posed question. Fix the question before trusting any result |
| Winner keeps landing at a ladder endpoint | Range is wrong — extend it, and check the LLP 0092 bound was not arbitrary |
| Everything loses to upstream Inter | The knob is harmful, or the harness is misrendering. Check the harness first |
| Judges agree but the phone disagrees | Trust the phone. Then find out what the harness is modelling wrong |

## What "done" looks like for v1

Phases 0–3: a font with its own name and honest credit, proportions that are
ours rather than Inter's, apertures and rasterization tuned together for
crispness at 12–14px, digits that hold still in the status bar, and a
`decisions.md` that explains every number.

If Phase 2 or 3 slips, ship Phase 0+1 — the proportion change alone is the
difference between a rename and a typeface. If Phase 1 slips, ship upstream
Inter with correct attribution. It is a very good font, and shipping it is not a
failure.
