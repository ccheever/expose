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

**2026-09-12 calibration amendment:** judges may abstain with `TIE` when
there is no reliable visible difference. New Sans ballots include identical
candidate images on both sides in both orders. A judge choosing a winner on
that control is excluded for the round; the report lists failed judges and
excluded votes. The collector preserves ties, and the shared aggregator counts
them separately from decisive wins. Disconnected decisive-comparison graphs
produce no ranking. Visual preferences are screening evidence, not measured
human reading speed. Previous forced-choice results do not pass this new gate
retroactively.

**2026-09-14 sparse-evidence amendment:** connectivity alone is insufficient
to publish a ranking. The shared aggregator now requires at least **24 decisive
votes overall** and a connected graph whose contributing edges each contain
at least **8 decisive votes**. Below either floor, `ranking_identified` is false,
`ranking` and `strengths` are empty, `log_strength_span` is null, and explicit
reasons and thresholds accompany the raw tallies. Connectivity remains a
separate diagnostic. These are conservative reporting floors, not a statistical
significance claim; repeated questions, swapped orders and related models are
correlated. Historical Original 02 tallies are reanalyzed under this policy,
with raw judgments preserved.

### Judges

**Models judge every round. The owner reviews at checkpoints, not rounds.**

Charlie has said plainly that he does not have nuanced visual acuity and does
not want to be in the per-round loop. That is the right call — fine visual
discrimination across hundreds of pairs is exactly the work to hand to a vision
model, and a human forced through it produces noisy votes that look like signal.

The panel:

| Judge | Model ID | Role |
|---|---|---|
| Primary | `claude-opus-5` | Every pair, every round. High-resolution vision (2576px long edge) |
| Secondary | `claude-sonnet-5` | Every pair. Also high-res; disagreement with the primary flags a genuinely close call |
| Diversity | `claude-opus-4-8` | Sampled subset. A differently-tuned judge as a check on single-model taste |
| Gate screen | `claude-haiku-4-5` | Cheap pre-screen for obvious failures before a pair reaches the panel |

**Vision setup matters more than judge count.** Give judges a crop tool and let
them zoom into glyphs rather than shipping one enormous specimen grid — on
current Opus, iterative crop-and-verify is a markedly better lever than raising
thinking, and a full-resolution image can cost ~4,800 visual tokens, so
whole-grid-per-pair gets expensive fast. Render tight, targeted crops and let
the judge ask for more.

**Nico** remains welcome in any round and is the right reviewer for Exciting's
design language (LLP 0016 asks for designer involvement in design work), but the
loop must never *block* on human availability.

### The owner's checkpoints

Three points where Charlie looks, designed to be answerable without fine visual
discrimination:

1. **End of each phase** — three finalists, rendered as full phone screenshots
   at real size, not glyph grids or magnified outlines.
2. **Before freezing any value** — on a real bench device, live for a day.
3. **Final acceptance** — the whole face in the actual OS.

The question at each is deliberately coarse: *"does anything here bother you?"*
An unexplained veto is valid and final. The tournament's job is to make sure
that by the time something reaches this gate, all three candidates are good.

### What replaces the per-round human veto

Removing the human from the loop removes the main guard against converging on
whatever a model finds attractive. Four things replace it, and all four are
load-bearing rather than nice-to-have:

1. **Anchors become a hard gate, not calibration.** A candidate that does not
   beat upstream Inter is rejected automatically, whatever the knob values say.
2. **Judge the decomposed question, not preference.** Ask "in which does the
   word shape resolve faster?", "which has more even color?", "in which do
   `c`/`e`/`s` stay open at 12px?" — checkable perceptual questions rather than
   "which is better". This is the single biggest defense against drift toward
   generic prettiness, because it never asks for taste in the first place.
3. **Measured properties count equally.** Stem-width consistency, flat-tangent
   extent, and 12px coverage are computed, not judged. Where a property can be
   measured it outranks a vote.
4. **Bounded search.** Knobs may only move within ranges pre-declared in LLP
   0092. The panel picks a point on a ladder; it cannot wander the space.

**The honest limitation:** every judge above is a Claude model, so their
aesthetic priors are correlated. Multiple models reduce single-model idiosyncrasy;
they do not deliver independent taste. That is precisely why guards 1, 3, and 4
are automated and non-negotiable, and why the owner checkpoints exist at all.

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
| Converges to a generic model-preferred mean | Anchors as a hard gate (reject anything losing to upstream Inter); decomposed perceptual questions instead of preference; measured properties outrank votes; knob ranges bounded by LLP 0092 |
| All judges are Claude models with correlated priors | Cannot be fixed by adding more of them — carried by the automated guards and the owner checkpoints |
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
then **prove it works before trusting it**. Three calibration checks, all
required:

- It ranks the deliberately degraded anchor last, reliably, across repeats.
- It reproduces a small set of judgments the owner *has* made — collect a dozen
  deliberately easy pairs once, as a fixed calibration set. This is the only
  human judgment the loop needs, and it is collected once rather than per round.
- Its two primary judges agree at better than chance on clear pairs. Persistent
  disagreement on easy material means the question is badly posed, not that the
  pair is close.

An uncalibrated judging harness that drives design decisions is worse than no
harness, because it launders arbitrary choices as evidence — and with the human
out of the per-round loop, calibration is the only thing standing between the
tournament and confident nonsense.

**Stage E — Climb.** Coordinate ascent over the full knob set, freezing and
recording each decision into LLP 0092's design-target table as it is made.

**Gate between D and E:** the tournament must pass calibration before its
output drives any design decision.

## Reuse

- **Exposure Sans** (LLP 0092) — transform-stack mode over Inter masters. The
  first target, and the one that validates the pipeline.
- **Exciting** (LLP 0159, runbook LLP 0164) — skeleton-and-stroke mode, as the
  first stage of a hybrid that hands off to a designer. Same tournament, a
  different gate set, and no upstream to anchor against — LLP 0164 constructs an
  anchor set and deliberately excludes Chicago from it.
- **Exposure Serif** (LLP 0094) — transform-stack mode over **Source Serif 4**,
  tuned toward Charter's construction. Supersedes that document's former
  generation-centric synthesis of four references. Discriminability sits between
  the Sans and Exciting: contrast and terminal shape judge cleanly, serif length
  and bracket depth may fall below the noise floor.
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
