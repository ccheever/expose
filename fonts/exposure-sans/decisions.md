# Exposure Sans — Decision Log

Every frozen knob lands here with the evidence that froze it: the ladder that
was run, what won, against which anchors, and the vote margins. "The
optimizer converged there" is not a rationale (LLP 0160). Newest entries at
the top.

Format:

```
## <knob> = <value> — <date>
Ladder: <points tried>
Result: <winner, margins, judge agreement, anchor outcomes>
Rationale: <one paragraph>
```

## V4 refinement candidate over V2 — 2026-09-12

The owner requested the feasible next refinements as V4. V4 is a separate
upright/italic candidate; the V2 working product baseline is preserved.
Derived from Inter, © 2016 The Inter Project Authors, SIL OFL 1.1.

Implemented optical spacing, selective mark-aware pair kerning, bracket and
word-space padding, an 11px caption master with slightly stronger strokes,
a small guarded upright caption aperture change, genuine italic, stable
line metrics, expanded clipping bounds and repaired variable-font naming.
Body/display proportions remain V2's. Existing numbers, punctuation and
language shaping features are retained and exercised by regression tests.

Evidence includes half/selected/1.5× spacing and a spacing-only ablation,
1×/2× light/dark product sheets, all-glyph clipping checks and OpenType
Sanitizer passes. FontBakery's remaining inherited coverage/outline warnings
and tool-version failures are recorded explicitly. A separate sampling trial
at 8×8/16×16/32×32 did not justify changing the renderer in this font pass.
No new tournament win, human reading benefit or physical-device acceptance
is claimed. The aperture intervention is still experimental, not a new
frozen optimum. See [the V4 notes](versions/V4.md) and LLP 0092
§ V4 refinement candidate for parameters, limitations and reproduction.

## V2 selected as working baseline — 2026-09-12

Owner explicitly selected V2 after comparing the three versions. The product
embeds the exact preserved V2 binary (SHA-256 `3b3b8bee05347277c9b75c38fd3186eda3646528649066d10240caf3f4d58816`,
884,384 bytes), and the comparison opens on V2. V1 and V3 remain preserved.
Exposure Sans remains derived from Inter, © 2016 The Inter Project Authors,
under SIL OFL 1.1.

This is a working design choice, not a new tournament verdict. Keep V2's
overall proportions for the next pass, and compare future candidates against
untouched V2 with V1 as an additional control. Proposed next priorities are
spacing, small-text optical behavior and rendering, then weight balance,
glyph details, numbers/punctuation, metrics and coverage. These refinements
are recommendations, not implemented by the baseline selection. See LLP 0092
§ V2 working baseline and § Proposed refinement priorities after V2.

## V1 preserved; V2/V3 San Francisco proportion studies — 2026-09-12

Owner requested preserving the current version and a new version two steps
further toward San Francisco. Tag `exposure-sans-quiet-v1` and the exact font
copy in `versions/` preserve V1. V2/V3 are separate Inter-derived binaries
(© 2016 The Inter Project Authors, SIL OFL 1.1), not promoted product defaults.

V2 scales the complete font by 2015/2048 with source optical sizes
14.75–29.5; V3 uses 1983/2048 and 15.5–27. Each exposes 14–32. This moves
cap/x-height proportions toward measured SF text/display references while
keeping the optical design coordinated and all positioning data scaled with
the outlines. Small-text spacing becomes more compact too; exact SF spacing
and letterforms are not reproduced. The builder consumes only preserved V1.

Evidence: byte-identical V1 font and four V1 product images; reproducible
V2/V3 variable binaries; identical-scene product comparisons at 1×/2× in both
themes; geometry and shaping checks across weight/optical coordinates.
Visual inspection suggests a smaller, more restrained V3. No new tournament,
human readability claim or physical-device acceptance. See LLP 0092
§ Preserved versions and San Francisco studies and `versions/README.md`.

## Variable-font integration and device-scale positioning — 2026-09-12

Owner requested an integration-first quietness pass, using San Francisco as
the direction when choices are close. Exposure Sans remains derived from
Inter (© 2016 The Inter Project Authors, SIL OFL 1.1).

Implementation: the existing 878,436-byte variable face replaces the 893,960-byte
embedded 400/700 pair. Requested weights 100–900 and logical optical sizes
14–32 are passed to both shaping and rasterization. Fractional glyph origins
and layer scale reach the outline scan converter before rasterization; masks
are no longer enlarged after rendering. No custom outline transform is frozen.

Evidence: actual compositor comparisons hold scene content, requested styles,
layout, colors, and sizes fixed at 1× and 2× in both polarities. New regression
checks cover intermediate weights, fractional translations, scaled outlines,
clipped allocation, and harness/product pixel equality. The reviewer-facing
artifact and reproduction command are in LLP 0092 § Quiet UI comparison.

Visual assessment: headings are less heavy with real 600; device-density text
has finer edges; body changes are subtle. This is not a tournament or human
reading study, and the combined comparison does not isolate every axis's
benefit. Optical-size mapping remains a policy to refine, not an optimum.
Owner and physical-device validation remain outstanding. August no-change
outline decisions remain historical evidence under the old renderer.

## aperture = 0 (upstream terminals, unchanged) — 2026-08-12 (round 03)

Ladder: terminal cutback at 0 / 15 / 30 / 45 em·1000 on `c e s a` (mechanism
per SPEC.md Knob 4: tip search, arm-axis retraction, smoothstep blend;
visually reviewed at 160px before ballots). 160 votes, Opus 5 + Sonnet 5,
20 blinded presentations, both orders, anchors identity + degraded-v2.
Ballot cells weighted to 12px and included w700 (bold counters clog first).

Result: the cleanest calibration of the three rounds — degraded-v2 lost all
64 of its votes, judge agreement 85%, position bias 6.2% — and a perfectly
polarized trade with no winner. Per-question ladder Bradley-Terry:
`color` → ap0 at 0.96 (terminal ink evens the gray; round-heavy words go
pale as terminals shorten); `openness` → ap45 at 0.96; `wordshape` → ap15
(0.58); `invisibility` → ap0 (0.60). Head-to-head vs identity: ap15 8–8,
ap30 8–8, ap45 9–7 — ties, within noise. The two judges preferred different
trade points (Opus ap15, Sonnet ap45) while agreeing on every degraded pair.

Rationale: opening the apertures buys exactly what LLP 0092 predicted —
counters that survive 12px and w700 — and pays for it, almost one for one,
in typographic color, because terminal ink is what keeps round-heavy words
at stem density. A change that ties the must-beat anchor is not an
improvement (LLP 0160 anchor rule: a win is required), and neutrality favors
the upstream form when the evidence is a wash. Frozen at upstream for v1.

**The knob stays live.** Unlike overshoot it is clearly perceptible and the
mechanism is proven. Two futures: (1) after rasterizer grid fitting, the
color half of the trade may soften (terminal rows snapping to the grid
instead of feathering), so re-run this ladder then, with x_height's re-test;
(2) at display/opsz sizes the openness benefit persists while the 12px color
cost vanishes. Implementation: `scripts/fonts/exposure_sans/knobs/aperture.py`.

## overshoot = 6.8/1000 (upstream, unchanged) — 2026-08-12 (measured, not judged)

Ladder: probes at 10.0 and 13.0 /1000 em (os10-d82bd9, os13-635498) built at
frozen x_height, measured against the identity candidate by pixel diff across
the full harness (12–32px, long-form + clock-status, shipping rasterizer).

Result: at 12–14px the 10/1000 target changes ≤0.15% of pixels by ≤20 gray
levels — below the threshold at which rounds 01–02 showed judges can
discriminate design intent from pixel-grid coincidence. At 24–32px the change
reaches 0.4–0.6% of pixels at ≤34 gray levels: machine-measurable, marginal
in reading.

Rationale: LLP 0160 guard 3 — where a property can be measured it outranks a
vote. A tournament at these deltas would collect antialiasing noise and
launder it as evidence. The optical property overshoot serves (rounds reading
the same size as flats) lives at display sizes Exposure Sans v1 does not
ship. Frozen at upstream for v1; revisit with the `opsz` phase (LLP 0096
Phase 5) or a display cut. The knob implementation is built, verified
geometrically exact, and ready when that day comes.

## x_height = 0.5459 (upstream, unchanged) — 2026-08-12 (rounds 01–02)

Ladder: 0.5459 / 0.541 / 0.535 / 0.527 / 0.521, all with mandatory
bar_weight compensation (verified: e-crossbar 152→152 units, caps/descenders
held, advances unchanged). Round 01: 400 votes, Opus 5 + Sonnet 5, 50 blinded
presentations, both orders, anchors SF/Helvetica/degraded. Round 02
(confirmation on held-out material — notifications, data-table, 16px, w700):
96 votes, same panel, redesigned degraded anchor.

Result: round 01 ladder-only Bradley-Terry put xh541 first (0.443) and xh535
second (0.263), both beating upstream head-to-head 12–4, with the deep
reductions crushed (0.527 lost 0–16 to upstream — LLP 0092's numeric target
is decisively rejected at UI sizes). But round 01's calibration was invalid
(degraded anchor accidentally grid-locked at 12/14px; see SUMMARY.md). Round
02, cleanly calibrated (degraded-v2 ranked last for both judges 2–14;
position bias 0.0%; judge agreement 75%), reversed the leaders on held-out
material: **upstream swept xh541 and xh535 16–0 each.** Under LLP 0160's
anchor rule — a candidate that loses to upstream Inter is rejected regardless
of rank — the change is rejected. The round-01 preference was specimen
overfit, exactly the failure mode the held-out material exists to catch.

Rationale: at 12–16px through the shipping unhinted rasterizer, a 1–5%
x-height reduction mostly re-rolls how the x-line lands on the pixel grid;
judge evidence across both rounds keyed on sub-pixel grid alignment and
counter fill, not on the word-shape benefit LLP 0092 predicts. The l-to-x
gap mechanism showed real signal at 12–14px in round 01, so the direction is
not disproven — but it cannot beat upstream until the rasterizer does
vertical grid fitting (LLP 0092 § crispness, item 1: grid fitting is the
first-order lever and it is rasterizer work). Freezing at upstream is the
anchor doing its job, and LLP 0096 names this outcome explicitly: shipping
upstream Inter's proportions with correct attribution is not a failure.

**Consequence for the roadmap:** font-side proportion knobs are subordinate
to rasterizer vertical grid-fitting (LLP 0157 rung-2 territory). Re-run this
ladder only after grid fitting lands. Aperture (`c e s a g` terminals)
remains the most promising font-side knob — both rounds' judges repeatedly
cited 12px counter/aperture closure as the discriminating defect — and does
not depend on grid fitting to deliver value.
