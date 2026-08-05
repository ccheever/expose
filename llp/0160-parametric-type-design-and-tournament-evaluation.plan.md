# LLP 0160: Parametric Type Design and Tournament Evaluation

**Type:** Plan
**Status:** Draft
**Systems:** Typography, AI Tooling, Build Tooling
**Author:** Charlie Cheever / Claude
**Date:** 2026-08-05
**Related:** LLP 0092, LLP 0093, LLP 0094, LLP 0096, LLP 0157, LLP 0158, LLP 0159, LLP 0161

## Summary

This document defines how Expose converges typeface designs: a **parametric knob
layer** over font sources, a set of **hard automated gates**, and a **blinded
pairwise tournament** whose judges include AI models and humans, driving a
**coordinate-ascent hill climb**.

It exists to answer a specific question: can a model do the design work? The
short answer is that models cannot draw production typeface outlines, but they
are useful — reliably so — at *judging rendered specimens in pairs*. The
pipeline is built around that asymmetry. It replaces the generation-centric
approach sketched in LLP 0094, which pointed the model at the task it is worst
at.

## Can models emit Bézier control points?

Not at typeface quality. Worth being precise about why, because the failure is
not "the curves look bad" — it is more specific and more fatal.

**General LLMs emitting SVG or path data** (including me) produce syntactically
valid outlines with plausible silhouettes. They fail at everything that makes
type work: control points land where they are convenient rather than at
extrema, tangent continuity across joins is inconsistent, and — decisively —
stem widths vary from glyph to glyph. A typeface is a system of repeated parts.
A generator that draws each glyph independently produces a set of letters, not a
font, and the incoherence is visible immediately in running text even when every
individual glyph looks fine.

**Font-specific generative research** is real and worth tracking. The line runs
roughly SVG-VAE (2019) → DeepSVG (2020) → DeepVecFont (2021) and v2 (2023) →
multi-implicit font representations (2021) → VecFusion (2024), alongside
image-side work like Im2Vec and StarVector. The state of the art is credible
few-shot *style transfer*: give it a handful of glyphs in a style and get a
plausible remainder of the alphabet. That is genuinely useful for exploration.
It is well short of a system font, and the gap is in exactly the systemic
properties above, plus spacing, interpolation compatibility, and point
structures that survive hinting.

**Differentiable rasterization** — DiffVG (2020) and descendants like LIVE — is
the most useful primitive in the literature for our purposes. It makes
rasterization differentiable, so control points can be optimized by gradient
descent against an image-space objective. That is optimization, not generation,
which is the right frame.

*Caveat: this survey reflects knowledge through May 2026 and should be
re-verified before any commitment. The field moves; the structural argument
about coherence is more durable than the model list.*

### The reframe

**Do not generate. Optimize.**

We already have excellent outlines — Inter's, drawn by people who knew what they
were doing. The task is not to invent letterforms but to move a small number of
typographically meaningful parameters to better values. That is a search problem
in ~15 dimensions with an expensive, noisy objective function, which is a
well-understood shape of problem and does not require a model to draw anything.

For Exciting (LLP 0159), where there is no upstream to transform, the equivalent
is skeleton-and-stroke construction: the parameters define skeletons and a
stroke profile, and the same gates and tournament apply to the output.

## Architecture

```
  sources (Inter masters | Exciting skeletons)
        |
        v
  [ knob layer ]  ~15 named parametric transforms
        |
        v
  [ build ]  fontmake -> variable + static binaries
        |
        v
  [ hard gates ]  automated, cheap, pass/fail  --X-> rejected
        |
        v
  [ specimen harness ]  render through the SHIPPING rasterizer
        |
        v
  [ tournament ]  blinded pairwise, models + humans, with anchors
        |
        v
  [ coordinate ascent ]  freeze one knob, record the decision, repeat
```

## The knob layer

Each knob is a deterministic transform over the source, with a unit, a range, a
default, and a defined set of affected glyphs. Knobs are composable and ordered.
The catalog below is the starting set; it is expected to grow.

**Vertical proportion**

| Knob | Unit | Range | Notes |
|---|---|---|---|
| `x_height` | em | 0.50–0.56 | Scales lowercase to target. **Must** co-apply `bar_weight` compensation or horizontals thin proportionally |
| `cap_height` | em | 0.70–0.75 | |
| `ascender_length` | em | 0.70–0.79 | In grotesques `l` = cap; decoupling is itself a design choice |
| `descender_depth` | em | −0.17 to −0.22 | |
| `overshoot` | /1000 em | 0–16 | Applied at round extrema vs. flat reference |

**Weight and color**

| Knob | Unit | Range | Notes |
|---|---|---|---|
| `stem_width` | em/1000 | ±8% | Global vertical stem delta |
| `bar_weight` | ratio | 0.85–1.0 | Horizontal:vertical stroke ratio; compensates `x_height` |
| `joint_relief` | em/1000 | 0–20 | Interior relief where stems meet bowls; matters most at heavy weights |

**Shape**

| Knob | Unit | Range | Notes |
|---|---|---|---|
| `flat_tangent` | em/1000 | 0–120 | Length of the near-flat region at round extrema. The crispness lever |
| `aperture` | em/1000 | 0–60 | Terminal displacement on `c e s a g r f t y` |
| `terminal_angle` | degrees | 0–20 | 0 = horizontal cut, higher = perpendicular to stroke |
| `squareness` | superellipse n | 2.0–3.2 | Circle → squarish round |

**Spacing**

| Knob | Unit | Range | Notes |
|---|---|---|---|
| `sidebearing` | ratio | 0.92–1.10 | Global |
| `round_flat_ratio` | ratio | 0.90–1.05 | Round-sided vs flat-sided sidebearing balance |
| `tracking_curve` | px→em | — | Size-dependent letterspacing; applied by the text layer, not baked into the font |

`tracking_curve` is the cheap stand-in for an `opsz` axis. It delivers a large
share of the perceived optical-sizing benefit for a small fraction of the work
(LLP 0092, LLP 0096).

### Gradients without differentiable rasterization

With ~15 scalar knobs, finite differences are entirely tractable: a numeric
gradient costs ~30 builds, and a build is seconds. **We do not need DiffVG.**
That matters because our shipping rasterizer is a hand-written Rust scan
converter and is not differentiable; making it so would be a project in itself.
Reserve differentiable rasterization for a targeted sub-problem (fitting a
specific glyph to a specific raster target) if one ever justifies it.

## Hard gates

Automated, cheap, and run **before** anything reaches a judge. A candidate
failing any gate is rejected without consuming judgment. These encode the
constraints that are not matters of taste:

1. **Attribution** — LLP 0158 check passes on every built face.
2. **fontbakery** universal profile, no FAIL-level results.
3. **Interpolation compatibility** — all masters compatible, intermediate
   instances build.
4. **Contour integrity** — no self-intersections, no stray points, extrema on
   curve.
5. **Stem consistency** — coefficient of variation of vertical stem widths
   across the lowercase alphabet below threshold. This is the gate that catches
   incoherence.
6. **Minimum stem coverage** — at 12px through the shipping rasterizer, minimum
   stem coverage above a floor. Catches candidates that go invisible.
7. **Tabular stability** — zero advance-width shift across the test pairs in
   `fonts/exposure-sans/config/build-config.json`.
8. **Coverage** — glyph set unchanged versus upstream.
9. **Vertical metrics** — identical across all weights.

## The specimen harness

**Rendering must go through the rasterizer we ship.** The current validation
scripts in LLP 0096 render with FreeType and PIL, while the product uses the
in-tree Rust scan converter (`product/backend-headless/src/exposure_sans.rs`,
LLP 0157). Tuning a font against a rasterizer we do not ship means optimizing
the wrong objective — this is a live defect in the existing plan, not a
hypothetical.

The harness renders a fixed specimen set — the files already in
`fonts/exposure-sans/specimens/` — across:

- the size ladder: 12, 14, 16, 17, 20, 24, 32 px
- both polarities: dark-on-light and light-on-dark
- both embedded weights: 400 and 700
- deterministically, so any two runs are byte-comparable

Output is a labeled PNG grid per candidate, plus an unlabeled grid for judging.

## The tournament

### Format

- **Pairwise, not absolute.** Both models and humans are markedly more reliable
  comparing two things than scoring one. Never ask for a rating.
- **Blinded.** No candidate labels, no knob values, no history.
- **Order-randomized**, and every pair is shown in both orders. Disagreement
  between the two orders measures position bias directly.
- **Aggregated** with Bradley-Terry (or Elo for incremental updates).

### Judges

Me, one or two other models, Charlie, and Nico. Model judgments are cheap and
plentiful; human judgments are scarce and authoritative. Models rank the field
and narrow it; humans decide the finalists and hold an unconditional veto.

### Anchors

Every round includes unlabeled anchor candidates: **upstream Inter, SF, and
Helvetica**, plus at least one deliberately degraded candidate.

Anchors do three jobs: they detect regression (a candidate that loses to plain
Inter is not an improvement, whatever the knob values say), they calibrate the
judges across rounds, and the degraded anchor is an attention check — a judge
that ranks it highly is not being careful, and that round's votes are discarded.

### The question asked

This is the part most likely to be got wrong, and it differs per face:

- **Exposure Sans:** *"In which sample is the typeface less noticeable while
  remaining easy to read?"* Not "which is more beautiful" — that question
  optimizes toward attractive and away from correct, and neutrality is a goal
  that inverts most evaluative instincts.
- **Exciting:** *"Which has more presence at a glance without reading as a
  costume or a novelty?"*

## The optimizer

**Coordinate ascent.** One knob at a time, a 5-point ladder across its range,
tournament picks the winner, freeze it, record the decision and its rationale,
move to the next knob. Knob order runs from most to least consequential:
`x_height` → `overshoot` → `aperture` → `flat_tangent` → `sidebearing` → the
rest.

After a full pass, a **second joint pass over the top four knobs**, since
coordinate ascent cannot see interactions and `x_height`, `bar_weight`,
`sidebearing`, and `aperture` demonstrably interact.

Why not CMA-ES or Bayesian optimization from the start: judgments are expensive
and noisy, the space is small, and — most importantly — **every decision in a
typeface should be explainable.** "The x-height is 0.527 because it won a
five-way comparison against 0.515 through 0.546, with these specimens, against
these anchors" is a defensible design record. "The optimizer converged there" is
not. Fancier search is available later if coordinate ascent stalls.

## Failure modes

Each of these has bitten similar pipelines and each has a specific mitigation:

| Failure | Mitigation |
|---|---|
| Converges to a generic model-preferred mean | Anchors every round; human veto; reject anything losing to upstream Inter |
| Overfits the shipping rasterizer | Score across the full size ladder; hold out two sizes; sanity-check against FreeType |
| Position bias in pairwise judging | Both orders shown; disagreement rate tracked and reported |
| Judges drift or get lazy | Degraded anchor as attention check; discard rounds that fail it |
| Wins per glyph, loses per page | Judge running text and real UI specimens, never glyph grids |
| Knob interactions invisible to coordinate ascent | Second joint pass over the top four |
| Overfits the specimen set | Hold out two specimens; final candidates re-judged on held-out material |
| Real hardware disagrees with the harness | Final candidates confirmed on a Nothing or Pixel bench unit before freezing |

## Staged path to hill climbing

The climb is the last stage, not the first. Each stage is independently useful
and independently verifiable:

**Stage A — Harness.** Render an arbitrary font binary through the shipping
rasterizer across the size ladder and both polarities, deterministically, into
labeled and unlabeled PNG grids. *Nothing else can be trusted until this exists,
because today's validation renders through the wrong rasterizer.*

**Stage B — Gates.** Implement the nine hard gates. Wire into the font build and
CI. Cheap, automatic, and immediately valuable regardless of the rest.

**Stage C — Knobs.** Implement three knobs end to end: `x_height` (with
`bar_weight` compensation), `overshoot`, `aperture`. Three is enough to exercise
the whole loop and expose the integration problems. Add the remainder after.

**Stage D — Tournament, and calibrate it.** Build the pairwise judging harness,
then **prove it works before trusting it**: it must reliably rank the degraded
anchor last, and it must reproduce a known human judgment on a held-out pair.
An uncalibrated judging harness that drives design decisions is worse than no
harness, because it launders arbitrary choices as evidence.

**Stage E — Climb.** Coordinate ascent over the full knob set, freezing and
recording each decision into LLP 0092's design-target table as it is made.

**Gate between D and E:** the tournament must pass calibration before its
output drives any design decision.

## Reuse

- **Exposure Sans** (LLP 0092) — transform-stack mode over Inter masters. The
  first target, and the one that validates the pipeline.
- **Exciting** (LLP 0159) — skeleton-and-stroke mode. Same gates, same
  tournament, different question asked of judges.
- **Exposure Serif** (LLP 0094) — supersedes that document's generation-centric
  Stage 2. Serif work should adopt transform-stack mode over a single chosen
  base rather than latent-space blending of four references.
- **Exposure Mono** (LLP 0093) — skeleton mode, where stroke consistency is
  paramount and the parametric approach is strongest.
- **Exposure Emoji** (LLP 0095, LLP 0161) — the tournament transfers to the
  paint kit, which is a ~12-knob parameter space. The "do not generate,
  optimize" claim does **not** transfer to emoji silhouettes: there is no
  system of repeated parts across a bicycle and a pizza, and the coherence
  emoji need comes from the shared kit rather than from the outlines. LLP 0161
  handles that half separately.

## Decision

Converge Expose's typefaces with a parametric knob layer, hard automated gates,
and a blinded pairwise tournament driving coordinate ascent. Use models for
judgment rather than for outline generation. Build the harness before the
knobs, the gates before the tournament, and calibrate the tournament before it
is allowed to decide anything.
