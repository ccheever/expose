# LLP 0092: Exposure Sans System Font

**Type:** RFC
**Status:** Draft
**Systems:** Typography, System UI, Compositor
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-10
**Revised:** 2026-09-12
**Related:** LLP 0006, LLP 0058, LLP 0093, LLP 0094, LLP 0096, LLP 0157, LLP 0158, LLP 0159, LLP 0160

## Attribution

**Exposure Sans is a modified version of [Inter](https://github.com/rsms/inter),
copyright (c) 2016 The Inter Project Authors, created by Rasmus Andersson and
contributors, used under the SIL Open Font License 1.1.** The letterforms are
Inter's. Expose currently contributes naming, integration, weight and optical-size
selection, and rasterization. The tested custom outline refinements remain
unshipped. This
credit is mandatory on every surface that names Exposure Sans and is enforced by
the build. See [LLP 0158](./0158-derived-typeface-attribution.principle.md).

## Summary

Exposure Sans is Expose's system sans-serif. The design goal is **maximum
neutrality**: it should be the least noticeable typeface we can produce while
remaining exceptionally crisp at UI sizes. It carries no personality by design.
Everything expressive lives in **Exciting** (LLP 0159), a separate display face
built for the moments when the system genuinely wants attention.

The 2026-08-05 revision changes the design brief in three ways:

1. The personality budget is **zero**, not "subtle warmth". The former Phase 4
   ("warmth and character") is deleted rather than deferred.
2. The primary design targets are **vertical proportions**, stated numerically
   below, not curve character.
3. Crispness is treated as a joint property of the font **and the rasterizer**,
   which we also control. Half the work is not in the font.

This supersedes LLP 0006's provisional choice of shipping upstream Inter
unmodified. Upstream Inter remains the fallback if the refinement work slips —
it is a very good typeface and shipping it is not a failure.

## Motivation

### Familiar and effortless

**Owner direction, 2026-09-12:** pursue an ordinary, unobtrusive face; when
choices are close, use San Francisco as the direction reference. Familiarity
is useful. Removing Inter's recognizability is not itself a success criterion.
The previous motivation treated association with web dashboards as a defect
of the typeface; weight hierarchy, layout, and rendering also contribute and
must be controlled before attributing that impression to the outlines.

San Francisco guides proportion, spacing rhythm, and restrained hierarchy.
It is not an outline source or a bundled fallback. Inter remains the source
and the baseline. Judge running content at its actual display scale.

### Why neutrality is the goal, not a compromise

A system typeface is read millions of times and looked at almost never. It sets
labels, timestamps, battery percentages, error messages. Anything memorable in a
letterform becomes, at that frequency, a tic — the reader notices the `g` on the
four-hundredth encounter and cannot stop noticing it. Personality in a UI face
is a liability that compounds with use.

The corollary is that suppressing personality does not make the design work
easier or less interesting. Neutral is hard. It requires the proportions, the
spacing, and the rasterization to all be right, because there is nothing else
to look at.

### Where the character goes instead

Splitting expression into a second face (LLP 0159) is what makes zero
personality affordable here. The system still needs to shout occasionally —
alerts, onboarding, the lock screen, recovery mode, branding. Concentrating that
into a display face used at large sizes and low frequency is better than
smearing a little bit of character across every label in the OS.

## Design

### Measured starting point

Inter's proportions are outliers among screen grotesques. Measured from the
actual binaries on hand (glyph bounds, not declared metrics):

| | x-height/em | cap/em | x/cap | `l`-to-x gap | `o` overshoot |
|---|---|---|---|---|---|
| **Exposure Sans (= Inter today)** | **0.5459** | 0.7275 | **0.750** | **0.182** | **6.8**/1000 |
| SF NS | 0.5078 | 0.7046 | 0.721 | 0.197 | 9.8 |
| Helvetica | 0.5229 | 0.7173 | 0.729 | 0.194 | 15.1 |
| Arial | 0.5186 | 0.7158 | 0.724 | 0.197 | 11.7 |

Inter's text master has the tallest lowercase in this measured group and a
smaller ascender gap. Those numbers motivated the earlier proportion ladder;
they do not establish a reading disadvantage or a need to remove Inter's
recognizability. The updated brief values familiar, effortless reading.

In these measured faces, `l` and `H` are the same height. Lowering x-height
would open the ascender gap without moving ascenders, but that remains a
custom-outline experiment. The current integration instead uses Inter's
existing optical designs, whose coordinated changes are described below.

### Design targets

*Revised 2026-08-12 after tournament rounds 01–02 (LLP 0096, evidence in
`fonts/exposure-sans/decisions.md`). The proportion targets below were tested
and did not survive contact with 12–16px through the shipping rasterizer:
every x-height reduction lost to upstream on held-out material once the
tournament was calibrated, and the judges' evidence shows sub-pixel grid
alignment dominating proportion at UI sizes. The proportion direction is
parked, not disproven. The 2026-09-12 integration pass below changes the
rendering conditions; re-test that corrected pipeline before deciding whether
vertical grid fitting is necessary.*

| Property | Current | Target | Status / rationale |
|---|---|---|---|
| x-height / em | 0.5459 | **0.5459 (hold)** | **Frozen 2026-08-12, reduction rejected.** Former target 0.527 lost 0–16 to upstream in round 01; the 0.541/0.535 mild reductions won on in-set material but lost 0–16 on held-out material in calibrated round 02. Anchor rule applied |
| cap height / em | 0.7275 | **hold** | Unchanged |
| x / cap | 0.750 | **hold** | Follows x-height freeze |
| `l`-to-x gap | 0.182 | **hold** | Follows x-height freeze; the word-shape benefit was real at 12–14px in round 01 but cannot beat upstream pre-grid-fitting |
| `o` overshoot | 6.8/1000 | **6.8/1000 (hold)** | **Frozen 2026-08-12 by measurement:** the 10/1000 target alters ≤0.15% of pixels at 12–14px — sub-perceptual through the shipping rasterizer. Deferred to the `opsz` phase |
| Descender (`p`) | −0.2041 | **hold** | Already between SF and Helvetica |
| Apertures on `c e s a g` | Inter default | **hold (for v1)** | **Frozen 2026-08-12, round 03:** old-renderer judgments traded counter survival against typographic color; best cutback tied upstream 8–8. Re-test under the revised rendering conditions |
| Flat tangent at round extrema | Inter default | **extended** | Untested; the crispness lever, see below |

The proposed trade between smaller lowercase and wider apertures remains a
hypothesis. The old claim that opening apertures would recover more legibility
than reducing x-height costs was not established by the tournaments. Do not
reinstate the old numeric target on that reasoning alone.

Any future lowercase scaling still needs horizontal-stroke compensation and
spacing checks (LLP 0160); a metric edit alone is not an outline refinement.

### Quiet UI comparison

**Implemented 2026-09-12 following the owner's request to try the integration
pass.** Exposure Sans remains Inter-derived, with no custom outline transform
promoted. The opt-in CPU product renderer now uses the existing variable font:

- `wght`: the requested weight, clamped to the font's 100–900 range; 500 and
  600 are real Medium and Semibold, not aliases for 400 and 700.
- `opsz`: logical font size clamped to 14–32. This is a first integration
  policy to evaluate, not a measured optimum. Device scale does not change it.
  The prior x-height freeze refers to the text master at opsz 14. Measured
  from the embedded variable face at weight 400, x-height/em is 0.545898
  at opsz 14, 0.542536 at 16, 0.529080 at 24, 0.522353 at 28, and
  0.515625 at 32. Upstream's coordinated design supplies the quieter large-size
  proportions; we do not apply a separate lowercase scaling transform.
- Positions: shaped fractional origins reach the outline scan converter.
  Layer scaling applies to outlines before rasterization, at device density,
  with clipping before allocating glyph coverage. No horizontal grid snapping,
  synthetic weight, new hinting, or coverage-gamma change is added.

The identical-scene comparison is
[`docs/text-rasterization-samples/quiet-ui/index.html`](../docs/text-rasterization-samples/quiet-ui/index.html).
It holds content, layout, requested weights, colors, and logical sizes fixed
and shows before/after at 1× and 2× in both polarities. Settings use 500 labels,
600 headings, and 400 descriptions/body text. These are specimen roles, not a
new global app style override. Its optional native system-font view provides
San Francisco on macOS using the browser; it is a visual reference, not a
controlled cross-rasterizer experiment. No Apple font binaries or reference
screenshots are distributed.

**Evidence and limits:** automated checks establish genuine intermediate ink
weights, fractional coverage, device-scale rendering, shaping/raster variation
agreement, and harness/product pixel parity. Visual review finds less heavy
headings and finer 2× edges; paragraph changes are small. This is an engineering
comparison, not a new tournament or evidence of faster human reading. Physical
phone and owner acceptance remain unmeasured. The combined comparison does not
identify the independent aesthetic benefit of every axis; use ablations before
claiming an optimal opsz policy or changing outlines.

### Preserved versions and San Francisco studies

**Owner-directed experiment, 2026-09-12:** preserve the quiet UI version and
make another font two steps further toward San Francisco. The product font
remains V1. Tag `exposure-sans-quiet-v1` at `1b04fef` preserves its complete
renderer/font state; `fonts/exposure-sans/versions/ExposureSans-QuietV1.ttf`
preserves the exact 878,436-byte binary independently. Its four comparison
images remain pixel-identical to the original quiet UI “after” images.

V2 and V3 are separately named, Inter-derived variable binaries (© 2016 The
Inter Project Authors, SIL OFL 1.1). Their deterministic builder restricts
Inter's source optical range to 14.75–29.5 (V2) and 15.5–27 (V3), re-exposes
each as 14–32, and scales the complete font by 2015/2048 and 1983/2048
respectively. Outlines, deltas, advances, kerning and anchors move together.
This preserves coordinated optical designs; it is not the previous isolated
lowercase shrink, and it does not freeze a new default or overturn the
historical tournament results. Weight 100–900, named instances, coverage and
OpenType behavior remain available. No Apple font data enters the builder.

The measurable direction is smaller letterforms: regular cap height moves
0.72754 → 0.71582 → 0.70459 em; smallest-optical-size x-height moves
0.54590 → 0.53564 → 0.52637. The V3 endpoints approximate local SFNS.ttf
measurements at weight 400 (text optical size 17: cap 0.70459, x 0.52637;
display optical size 28: x 0.50781). The optical interpolation and spacing
remain approximations. Uniform scaling also makes small text more compact
than SF Text in some passages; do not claim an exact imitation or better
reading from height matching alone.

[`fonts/exposure-sans/versions/index.html`](../fonts/exposure-sans/versions/index.html)
compares V1/V2/V3 with fixed compositor, layout, content, requested sizes and
weights, both polarities and 1×/2× density. It provides font downloads and an
editable browser proof, plus the native SF reference on macOS. The feature-gated
`HeadlessBackend::with_study_font` selects a process-lived study font for the
same scene pipeline without changing the product's embedded default. Build,
restore and verification commands are in that directory's README.

Geometry and shaping checks cover axis boundaries, composites, non-Latin
glyph samples, kerning, mark offsets and tabular figures; manifests record
parameters and source/output hashes. Visual inspection finds V3 smaller and
more restrained, with tighter body text. This is an owner-reviewable study,
not tournament evidence, a reading study, or physical-phone acceptance.

### Where crispness actually comes from

In rough order of contribution at UI sizes:

1. **Grid fitting** — snapping baseline, x-height, and cap height to whole
   pixels. This is a rasterizer property.
2. **Gamma-correct coverage and stem darkening** — also the rasterizer.
3. **Consistent stem widths** — font, and it is why the weight compensation
   above matters.
4. **Long flat tangents at round extrema** — font. The vertical extent over
   which the outline stays within ~1% of its extremum determines whether a round
   letter rasterizes as a consistent-width column or a smear. This is
   measurable, so it is a target rather than a matter of taste.
5. **Curve quality everywhere else** — font, and the least of the five.

The previous plan spent its largest phase on (5) under the name "warmth" and
said nothing about (1) or (2). We ship our own rasterizer
(`product/backend-headless/src/exposure_sans.rs`, per LLP 0157), so we control
both halves — a position almost nobody designing a typeface is in. The
rasterizer requirements now live in LLP 0096 Phase 0, and vertical-only grid
fitting remains an experiment after the fractional-position/device-density
corrections above; its benefit is not established on the revised pipeline.

### Character variants: default to Inter's defaults

Inter ships an unusually large set of character variants — "Compact f",
"Compact t", "Flat-top three", "Capital G with spur", "Alternate one",
disambiguation sets. Curating these is the cheapest available source of
identity, which is exactly why we mostly decline it.

The rule: **use Inter's default form unless a variant measurably reduces
misreads without adding flavor.** Disambiguation forms — tailed `l`, slashed
zero — are noticeable, and noticeable is disqualifying here. They belong in
Exposure Mono (LLP 0093), where code, hashes, and identifiers actually live.

This implies a system decision worth stating plainly: **the OS renders serial
numbers, 2FA codes, hashes, and identifiers in Exposure Mono, not Exposure
Sans.** That is a better fix for character ambiguity than compromising the
neutrality of the text face, and it removes the main argument for putting
disambiguation forms in the Sans at all.

### Anti-goals

Explicitly not doing these, and each is a thing a well-meaning revision might
propose:

- No signature glyph. Nothing in the face should be identifiable in isolation.
- No single-story `a`, no geometric `o`, no humanist calligraphic stress.
- No ink traps or optical tricks visible below 20px.
- No decorative alternates enabled by default.
- No tightening toward a "designed" look; even color beats fashionable spacing.
- No attempt to be distinctive at display sizes — that is Exciting's job, and
  competing with it makes both faces worse.

## Relationship to other system fonts

- **Serif:** Exposure Serif (LLP 0094). Pairing should be evaluated at the chosen optical sizes; 0.527 is a
  rejected Sans experiment, not a final matching requirement.
- **Monospace:** Exposure Mono (LLP 0093), which additionally owns the
  disambiguation forms this face declines. JetBrains Mono remains the interim.
- **Display:** Exciting (LLP 0159). Complementary by construction: Exciting
  holds all the personality, so this face can hold none.

## Risks and open questions

1. **Neutrality is hard to evaluate.** "Did this get more invisible?" is a
   harder judgment than "is this prettier?", and it inverts the instincts of
   most evaluators, human and model alike. LLP 0160's tournament must ask the
   right question — which candidate is *less* noticeable in running text — or it
   will optimize toward attractive and away from correct.
2. **Optimizing toward a model's preference regresses to a generic mean.**
   Mitigated by anchor candidates (upstream Inter, SF, Helvetica) in every
   tournament round: a change that loses to plain Inter is not shipped.
3. **x-height reduction may not survive contact with 12px.** *Resolved
   2026-08-12: it did not.* Rounds 01–02 (LLP 0096) tested 0.541→0.521; even
   the mildest reduction lost 0–16 to upstream on held-out material once the
   tournament was calibrated. The empirical mechanism: at UI sizes through
   our unhinted rasterizer, sub-pixel proportion changes mostly re-roll
   pixel-grid alignment of the x-line. This was evidence under the old
   rendering conditions; re-test fractional positioning and device-density
   output before deciding whether vertical grid fitting is needed.
4. **Maintenance against upstream.** Keeping modifications as a parametric
   transform stack over Inter's masters (LLP 0160) rather than a hard fork keeps
   upstream improvements mergeable.
5. **Variable vs. static.** Ship variable as primary, statics as fallback. The
   CPU payload now embeds the 878,436-byte variable face (LLP 0157); the old
   statics remain as comparison fixtures.
6. **Rendering differences across backends.** Our rasterizer, FreeType, and
   CoreText will not agree. Validation runs through the rasterizer we ship, and
   the others are checked for absence of disasters, not for parity.

## Decision

Adopt **Exposure Sans** — a modified version of Inter, credited per LLP 0158 —
as the system sans-serif, designed for **maximum neutrality and maximum
crispness, with a personality budget of zero**. Pursue the numeric proportion
targets above, treat rasterizer work as in-scope, and route all expressive
typography to Exciting (LLP 0159). Implementation sequencing is in LLP 0096; the
method for converging the numbers is in LLP 0160.
