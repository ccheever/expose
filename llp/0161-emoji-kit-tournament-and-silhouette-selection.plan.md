# LLP 0161: Emoji Kit Tournament and Silhouette Selection

**Type:** Plan
**Status:** Draft
**Systems:** Typography, AI Tooling, Build Tooling, System UI
**Author:** Charlie Cheever / Claude
**Date:** 2026-08-05
**Related:** LLP 0095, LLP 0097, LLP 0016, LLP 0160

## Summary

LLP 0095 splits every emoji into a **shared paint kit** (one light, whole set) and a **per-glyph silhouette**. This document defines how each half gets decided.

The two halves need different machinery, and the reason is an asymmetry that inverts the obvious plan:

- **The kit is a small continuous parameter space that is cheap to change.** Editing it re-renders all ~5,000 glyphs from one file. It is knob-shaped, and it is exactly the problem LLP 0160 already solved for typefaces. Reuse that pipeline wholesale.
- **The silhouettes are ~5,000 discrete, individually irreversible decisions.** That is a search-and-filter problem, not an optimization problem, and LLP 0160 has nothing to say about it because typefaces do not have one — Inter's outlines already exist.

The practical consequence: **do not gate silhouette production on locking the style.** Pick a kit provisionally, produce silhouettes under it, and re-run the kit tournament at the end for nearly free. That ordering is available to us specifically because of the 0095 architecture and it should be used.

## Relationship to LLP 0160

LLP 0160 is the parent. This document borrows its machinery and adds only what emoji need that typefaces do not.

| From LLP 0160 | Status here |
|---|---|
| Blinded pairwise judging, never absolute ratings | Reused unchanged |
| Both presentation orders shown; disagreement measures position bias | Reused unchanged |
| Bradley-Terry aggregation | Reused unchanged |
| Anchors every round, including a deliberately degraded attention check | Reused unchanged |
| Models judge every round; the owner reviews at checkpoints, not rounds | Reused unchanged (LLP 0160 § Judges) |
| Hard gates run *before* anything consumes judgment | Reused, with an emoji-specific gate set (LLP 0095) |
| Render through the **shipping** rasterizer, not a convenient one | Reused, and load-bearing — see below |
| Calibrate the tournament before it decides anything | Reused unchanged |
| Coordinate ascent over knobs, one at a time, decisions recorded | Reused for the kit only |
| "Do not generate. Optimize." | **Does not transfer.** See below |

### Where the parent's central claim stops applying

LLP 0160 argues that models cannot emit production outlines, because a typeface is a system of repeated parts and a generator drawing each glyph independently produces a set of letters rather than a font — stem widths drift, and the incoherence is visible in running text.

**That objection largely does not apply to emoji silhouettes.** There is no stem-width relationship between a bicycle and a slice of pizza. The systemic property emoji require — one light across the whole set — is supplied by the kit, not by the outlines. Coherence is guaranteed by construction and cannot drift.

So the generative route that is closed for typefaces is open here, and the split runs along a different line:

- **The face kit is typeface-like.** Eyes, brows and mouths are a library of repeated parts, reused across ~120 glyphs, and they must be systemically consistent. Hand-authored. LLP 0160's skepticism applies in full.
- **The long tail is not.** ~3,700 independent objects with no shared skeleton. A per-item search problem where generation plus hard filtering is the right shape.

Different methods for each. Conflating them is the main way this goes wrong.

## Two evaluations that must not be conflated

Typefaces have one question: is this good. Emoji have two, and they are not the same question.

**1. Does it read?** Show the glyph at 20 px with no label and ask *"what is this, and what is the feeling?"* as free response. Score against the semantic brief from LLP 0095. This is objective, it is the failure mode that caused real miscommunication on old Samsung devices, and it is cheaply automatable with a VLM across thousands of glyphs.

**2. Do we like it?** Pairwise, model-judged per LLP 0160 § Judges, with the owner reviewing sampled sheets at checkpoints rather than per glyph.

**Gate on (1) before spending any of (2).** Preference votes on a glyph that does not communicate are wasted. Note that (1) is *also* model-run and cheaply automatable across thousands of glyphs — with the owner out of the per-item loop, the real bottleneck in this program is silhouette production, not review.

## Fork versus slider

A common failure is treating every style variation as a competing alternative deserving a tournament. Most are not.

- **Sliders** change no silhouette: sheen alpha, ramp saturation slope, occlusion depth, bounce strength, key-light offset. Gloss versus satin is a slider. These belong in the knob tournament and cost nothing to revisit.
- **Forks** would change silhouettes: lit-object versus paper-cut versus flat-graphic versus outline. These are genuinely different material philosophies, and only these justify a separate up-front bake-off.

Per LLP 0095, alternate kits that *are* forks (flat, outline, pixel) are Phase 3 user-selectable styles, not competitors for the primary direction. So the up-front fork question is small: three or four philosophies, decided once, early.

## Part 1 — The kit tournament

### Knobs

The kit is roughly a dozen scalars. Same treatment as LLP 0160's knob layer: each has a unit, a range, a default, and a defined effect.

| Knob | Unit | Range | Notes |
|---|---|---|---|
| `sheen_alpha` | 0–1 | 0.30–0.55 | The gloss-versus-satin lever. Current kit ships 0.50 |
| `sheen_spread` | ratio | 0.8–1.4 | Breadth of the specular falloff |
| `key_offset` | polar | — | Light direction. **Frozen after round 1**; it is the property the whole set depends on |
| `key_falloff` | ratio | 0.7–1.0 | Terminator softness |
| `bounce_alpha` | 0–1 | 0.4–0.8 | Warm return light from below |
| `bounce_height` | em fraction | 0.4–0.7 | How far up the bounce reaches |
| `occlusion_depth` | 0–1 | 0.25–0.55 | Rim darkening; carries the silhouette |
| `occlusion_start` | offset | 0.55–0.80 | Where the falloff begins |
| `sat_slope` | ΔS per stop | ≥ 0 | Saturation gain into shadow. **Hard-gated non-negative** (LLP 0095) |
| `hue_shift` | degrees | 0–14 | Rotation toward amber across the ramp |
| `ink_contrast` | ratio | — | Feature-to-face luminance separation |

`key_offset` freezing early is deliberate. It is the one parameter that is genuinely expensive to revisit, because illustrators internalize it while drawing.

### Control set

The kit tournament varies the material with silhouettes **held fixed**. Twelve glyphs spanning the difficulty axes: two simple faces, one nuanced face (grimacing), one with overlays (joy), a hand, a simple object, a complex object (bicycle), an animal, a food, a symbol, a scene glyph, one non-round hue test (red heart).

**The control silhouettes must not be drawn by whoever proposes a material philosophy.** Otherwise they get drawn to flatter it, and the comparison is rigged before it starts.

### The question asked

LLP 0160 is right that this is the part most likely to be got wrong. For the kit it is **not** "which is more beautiful" — that optimizes toward showy and away from native:

> *"Which set looks more like objects from a single physical world, rather than like drawings that were shaded?"*

That phrasing targets exactly the property LLP 0095 identifies as the thing Apple's familiarity actually earned, and it is answerable by someone who has never thought about emoji before.

### Anchors

Per LLP 0160, every round carries unlabeled anchors: **Noto Color Emoji, Twemoji, Fluent 3D**, plus the two deliberate counterexamples already drawn in `assets/emoji/reference/paint-kit-v1.svg` — flat fill, and naive gradient-plus-gloss. The naive-gloss candidate is the attention check. A judge ranking it highly is not looking carefully, and that round's votes are discarded.

A kit that loses to Noto is not an improvement, whatever the knob values say.

### Who decides

**One person owns the kit call.** Amanda, or Nico — but one. Taste does not average; a panel vote on direction regresses to the option that offends nobody. Models rank the field and narrow it to finalists; the owner picks among finalists and holds veto. Once decided, the owner is protected from re-litigating it — revisit only at the scheduled end-of-production re-run.

## Part 2 — Silhouette selection

### Two generation routes

**Route A — diffusion to raster to trace.** GPT Image, Nano Banana, FLUX, Seedream, Ideogram, Midjourney. Produces bitmaps; autotrace to paths.

**Route B — a reasoning model emits SVG paths directly.** Opus, Fable, GPT-5.x, Gemini. No tracing step at all, and the output is already the shipping format.

Route B is more attractive here than its general reputation suggests, for three reasons specific to this problem: the target is a *constrained* domain (flat unshaded fills on a 128 grid, complexity-budgeted), the tracing step LLP 0097 called the pipeline's weakest link disappears entirely, and — per the section above — the coherence objection that rules Route B out for typefaces does not apply.

Both routes stay in the bake-off. They fail differently, which is the point.

### Model landscape, as of August 2026

*Caveat, in the spirit of LLP 0160: this reflects a survey run 2026-08-05 and should be re-verified before any commitment. The structural argument above is durable; the model list is not, and Round 2 below is designed to replace this table with our own measurements.*

- **Route A.** GPT Image 2 leads published arenas on prompt adherence. Nano Banana Pro, FLUX.2, and Seedream are competitive and dramatically faster and cheaper. Midjourney V8.1 remains the artistic-quality reference but is the weakest at *following precise constraints*, which is most of what we need. Grok does not appear in credible comparisons.
- **Route B.** Opus and GPT-5.x show near-perfect render validity on SVG generation benchmarks. Gemini is materially weaker on complex SVGs, with validity dropping into the low 80s on image-conditioned tasks as output truncation sets in.

Reputation is not the selection criterion. Round 2 is.

### Round 2 — the bake-off that actually matters

Before any mass generation, run every candidate model on the **same 20 glyphs**, k = 5, under the locked kit. Measure per model:

- pass rate through LLP 0095's hard gates and legibility gates
- read-test accuracy against the semantic brief
- human accept rate on survivors
- cost and latency per accepted glyph

This produces an empirical routing table — which models to use, for which categories, at what k — instead of a reputational guess. It is also the cheapest possible way to discover that a model everyone likes is bad at *this*.

### Filtering, and why k should not be large

Generation is cheap; review is not. LLP 0097 already states the rule: if the pipeline needs a human to inspect twenty raw candidates per emoji, the plan has failed.

So k is set per category from Round 2 data — high where the automated gates are demonstrably trustworthy, low where they are not. Panel judging applies only to what survives the gates and the read test, in the batch cadence LLP 0097 specifies. Silhouette filtering is the one place a panel is correct rather than harmful: it is coverage work, not vision work.

## Staged path

Mirrors LLP 0160's structure. Each stage independently useful and independently verifiable.

**Stage A — Harness.** Render a kit-plus-silhouette pair through the **shipping** COLRv1 rasterization path, across 16/20/26/34/64/160 px, on the four grounds from LLP 0095 (white, chat bubble, black, paper), deterministically, into labeled and unlabeled grids. LLP 0160 flags rendering through a convenient rasterizer rather than the shipping one as a live defect in the type plan; do not repeat it here.

**Stage B — Gates.** Implement LLP 0095's hard rules and legibility gates. Valuable immediately, independent of everything else.

**Stage C — Read test.** Build the free-response semantic scorer and validate it against a small human-labeled benchmark of ambiguous faces and gestures. This is the gate that protects everything downstream, and per LLP 0095 the benchmark comes first — no neural-response proxy substitutes for it.

**Stage D — Kit tournament, calibrated.** Reuse LLP 0160's judging harness. Prove it ranks the naive-gloss anchor last and reproduces a known human judgment before it decides anything. Then run the fork question (3–4 philosophies) and the slider pass (coordinate ascent over the knobs).

**Stage E — Model bake-off.** Round 2 above. Produces the routing table.

**Stage F — Production.** Category batches under the locked kit, at LLP 0097's cadence.

**Stage G — Kit re-run.** After the face kit and Core 300 exist, re-run Stage D against real production silhouettes rather than the twelve-glyph control set. This is the payoff of the asymmetry and it should be scheduled, not left to chance.

**Gate between D and E:** the tournament must pass calibration before its output drives any decision. **Gate between C and F:** no glyph enters production review before the read test can score it.

## Evaluation mechanics

Inherited from LLP 0160: pairwise only, blinded, both orders, Bradley-Terry, anchors every round, degraded attention check.

Emoji-specific additions:

- **Judge at actual size, inside a real sentence.** Reviewing emoji zoomed on a contact sheet is the single most common way a set goes wrong — it is LLP 0160's "wins per glyph, loses per page" failure with a different name. Contact sheets are for triage, never for decisions.
- **Judge on all four grounds.** A glyph that reads on white and dies on a chat bubble has failed, and the occlusion knob is what fixes it.
- **Read test before preference test**, always.
- **Neighborhood check.** A glyph must be distinguishable from its semantic neighbors, not merely good alone. Retained from LLP 0097's quality gates.

## Failure modes

| Failure | Mitigation |
|---|---|
| Preference confounded across style and silhouette | Never vary both at once. Kit tournament holds silhouettes fixed; silhouette rounds hold the kit fixed |
| Control silhouettes flatter one material | Control set drawn by someone not proposing a philosophy |
| Panel vote flattens the style into the inoffensive mean | One owner decides direction; panels filter only |
| Set drifts toward Apple lookalikes | Judging question asks about single-physical-world, never about similarity; LLP 0095 forbids shape-chasing |
| Beautiful glyphs that do not communicate | Read test gates before any preference judging |
| Review debt swamps the operator | k tuned per category from Round 2; LLP 0097's rule — stop generating, clear the queue |
| Model reputation drives routing | Round 2 measures on our task; the landscape table above is explicitly disposable |
| Judging on contact sheets at 10× | Decisions only from actual-size specimens in running text |
| Style locked too early and expensively | Stage G re-run scheduled against real silhouettes |
| Kit tournament launders arbitrary choices as evidence | Calibration gate between D and E, per LLP 0160 |

## Open questions

1. **How many fork candidates are real?** This plan assumes 3–4 material philosophies are worth comparing. It may be that lit-object is so clearly right for a system emoji set that the fork round is ceremonial and should be collapsed into the slider pass. Decide before building the fork harness.

2. **Who draws the twelve control silhouettes?** Constrained by the rule that it cannot be a philosophy proposer. This is small, high-leverage, and blocking Stage D.

3. **Does the read test correlate with human read?** Stage C's benchmark answers this. If a VLM's free-response accuracy does not track human accuracy on ambiguous faces, the whole gating structure needs rethinking and the fallback is expensive human read testing on Tier A only.

4. **Route A or Route B for the long tail — or both, per category?** Round 2 answers it with data. Plausible outcome is Route B for symbols and simple objects, Route A for organic and scene glyphs.

5. **Does the face kit belong in a tournament at all?** It is typeface-like and hand-authored. Feature libraries may be better served by LLP 0160's coordinate-ascent treatment over feature parameters (eye height ratio, mouth curve depth) than by candidate selection. Worth trying once the kit is locked.

## Decision

Decide the emoji kit and the emoji silhouettes with **separate machinery**, never in the same comparison.

1. Reuse LLP 0160's tournament pipeline — blinded pairwise, anchors, attention checks, calibration gate, coordinate ascent — for the **kit**, treating it as a ~12-knob parameter space.
2. Treat **silhouettes** as a search-and-filter problem: generate wide across dissimilar models, gate hard and automatically, spend human judgment only on survivors.
3. Gate the **read test** ahead of any preference judging.
4. **One person owns the style call**; panels filter silhouettes only.
5. **Do not gate silhouette production on the style decision.** Lock the kit provisionally, produce under it, and re-run the kit tournament against real glyphs at Stage G.
6. Select generation models from **Round 2 measurements on our own task**, not from published rankings.
