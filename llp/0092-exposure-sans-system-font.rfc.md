# LLP 0092: Exposure Sans System Font

**Type:** RFC
**Status:** Draft
**Systems:** Typography, System UI, Compositor
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-10
**Revised:** 2026-08-12
**Related:** LLP 0006, LLP 0058, LLP 0093, LLP 0094, LLP 0096, LLP 0157, LLP 0158, LLP 0159, LLP 0160

## Attribution

**Exposure Sans is a modified version of [Inter](https://github.com/rsms/inter),
copyright (c) 2016 The Inter Project Authors, created by Rasmus Andersson and
contributors, used under the SIL Open Font License 1.1.** The letterforms are
Inter's. Expose's contribution is a set of refinements to proportions,
apertures, spacing, and default character variants — meaningful for a system
font, small next to the work of drawing the typeface in the first place. This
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

### The real problem is not the gap to San Francisco

The original version of this RFC framed the goal as closing the polish gap to
SF. That framing is available but not the sharpest one. The sharper problem:

**Inter is now the most recognizable typeface in software.** Figma, Linear,
Vercel, Mozilla, GitHub's marketing, and a decade of startup landing pages. It
has become the visual default of a particular industry aesthetic. Look at the
rendered specimen in `docs/text-rasterization-samples/exposure-sans-specimen.png`
— the Wi-Fi card with its blue Connect button reads as a web dashboard, and the
typeface is a large part of why.

"Not attention-grabbing" does not mean generic. It means **unplaceable**. A
system font should feel like it belongs to the device and to nothing else. Inter
is extremely placeable, and shipping it unmodified means the OS wears someone
else's house style.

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

Inter is large on the body, short in the ascender gap, and almost flat in
overshoot. That combination is what makes it feel dense and slightly insistent:
a tall x-height with little clearance above it flattens word shapes, so every
word tends toward the same rectangle and the reader loses the outline cues that
make text scannable.

Useful structural note: in all four faces, `l` and `H` are the same height. The
ascender does not need to move. **The `l`-to-x gap opens by lowering the
x-height alone**, which makes the primary change a single coordinated
adjustment rather than a redraw of the ascending letters.

And conveniently: the proportions above are precisely where Inter's
recognizability lives. The change that makes the face calmer is the same change
that makes it stop looking like a SaaS product.

### Design targets

*Revised 2026-08-12 after tournament rounds 01–02 (LLP 0096, evidence in
`fonts/exposure-sans/decisions.md`). The proportion targets below were tested
and did not survive contact with 12–16px through the shipping rasterizer:
every x-height reduction lost to upstream on held-out material once the
tournament was calibrated, and the judges' evidence shows sub-pixel grid
alignment dominating proportion at UI sizes. The proportion direction is
parked, not disproven — re-test only after rasterizer vertical grid fitting
lands.*

| Property | Current | Target | Status / rationale |
|---|---|---|---|
| x-height / em | 0.5459 | **0.5459 (hold)** | **Frozen 2026-08-12, reduction rejected.** Former target 0.527 lost 0–16 to upstream in round 01; the 0.541/0.535 mild reductions won on in-set material but lost 0–16 on held-out material in calibrated round 02. Anchor rule applied |
| cap height / em | 0.7275 | **hold** | Unchanged |
| x / cap | 0.750 | **hold** | Follows x-height freeze |
| `l`-to-x gap | 0.182 | **hold** | Follows x-height freeze; the word-shape benefit was real at 12–14px in round 01 but cannot beat upstream pre-grid-fitting |
| `o` overshoot | 6.8/1000 | **6.8/1000 (hold)** | **Frozen 2026-08-12 by measurement:** the 10/1000 target alters ≤0.15% of pixels at 12–14px — sub-perceptual through the shipping rasterizer. Deferred to the `opsz` phase |
| Descender (`p`) | −0.2041 | **hold** | Already between SF and Helvetica |
| Apertures on `c e s a g` | Inter default | **hold (for v1)** | **Frozen 2026-08-12, round 03:** opening buys counter survival at 12px/w700 but costs typographic color almost one-for-one (terminal ink keeps round-heavy words at stem density); best cutback only tied upstream 8–8. Knob proven and live — re-test after grid fitting and at opsz sizes |
| Flat tangent at round extrema | Inter default | **extended** | Untested; the crispness lever, see below |

The honest trade: lowering the x-height costs small-size legibility, which is
exactly what the old Phase 3 wanted to increase. The resolution is to **buy
legibility back with apertures rather than with size**. Inter's `c`, `e`, `s`,
and `a` are fairly closed, which is what makes dense UI look spotty at 12–14px;
opening them recovers more than the 3.5% body reduction costs.

Two consequences to handle rather than discover later:

- Scaling lowercase vertically at constant advance width thins horizontal
  strokes by ~3.5% while leaving vertical stems untouched. Stroke weight must be
  compensated or the face gets subtly lighter and its stress goes wrong. This is
  a parametric operation with a gate, not a one-line metric edit — see LLP 0160.
- Shorter lowercase at unchanged widths makes letters relatively wider, so
  spacing needs a compensating pass to keep the color even.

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
fitting is expected to fix more of the observed 12px softness than any amount of
outline editing.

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

- **Serif:** Exposure Serif (LLP 0094). Its x-height must match Exposure Sans's
  *final* target of 0.527, not Inter's 0.5459 — a constraint that changes with
  this revision and needs to reach LLP 0094 before serif work starts.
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
   pixel-grid alignment of the x-line — grid fitting (rasterizer work, item
   1 of the crispness list above) gates any proportion change. Re-test after
   it lands.
4. **Maintenance against upstream.** Keeping modifications as a parametric
   transform stack over Inter's masters (LLP 0160) rather than a hard fork keeps
   upstream improvements mergeable.
5. **Variable vs. static.** Ship variable as primary, statics as fallback. The
   stage0 payload currently embeds two statics for size reasons (LLP 0157);
   that is an interim constraint, not a decision against the variable font.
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
