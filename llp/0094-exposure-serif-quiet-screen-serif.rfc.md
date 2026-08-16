# LLP 0094: Exposure Serif — A Quiet Screen Serif

**Type:** RFC
**Status:** Draft
**Systems:** Typography, System UI
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-10
**Revised:** 2026-08-12
**Related:** LLP 0006, LLP 0016, LLP 0092, LLP 0093, LLP 0096, LLP 0158, LLP 0159, LLP 0160, LLP 0165

> **2026-08-12 — the brief changed.** This document previously specified a
> four-way AI-assisted synthesis of EB Garamond (elegance), Source Serif (screen
> metrics), Lora (warmth), and Charter (rendering resilience). That brief is
> **withdrawn**. Following LLP 0092's decision to give Exposure Sans a
> personality budget of zero and route all expression to Exciting (LLP 0159),
> the serif takes the same posture: **derive from Source Serif 4 and tune toward
> Charter's construction.** The generation pipeline is superseded by LLP 0160.
> The old brief is preserved in git history; nothing below depends on it.

## Attribution

Exposure Serif is planned as a **modified version of [Source Serif 4](https://github.com/adobe-fonts/source-serif)**,
copyright Adobe, released under the SIL Open Font License 1.1. If built, it
inherits every obligation in [LLP 0158](./0158-derived-typeface-attribution.principle.md)
— name-table credit, bundled license, credit on every surface that names the
font, and an attribution gate in the build — on exactly the terms Exposure Sans
already meets.

**Charter is a design target, not a source.** Exposure Serif takes measurements
and construction principles from Matthew Carter's Charter; it does not take
outline data. This is a design choice rather than a legal firewall — unlike
Chicago (LLP 0159), Charter is permissively licensed, so sampling its outlines
*would* be allowed. We decline because Source Serif is the better engineering
base, not because Charter is off limits. If that ever changes, Charter gets
credited exactly as Inter is.

## Summary

Exposure Serif is Expose's system serif, for reading contexts: articles, books,
email, notes, documents. The design goal is **quiet** — it should disappear over
thousands of words while staying robust at 14–18px under our own rasterizer.

The plan is a **transform-stack derivation from Source Serif 4, tuned toward
Charter's construction**: lower contrast, shorter and sturdier bracketed serifs,
sheared terminals, near-vertical stress.

The work is **sequenced, not deferred**: the x-height match to Exposure Sans
happens on vendoring because pairing requires it either way; the shape tuning
waits on LLP 0096 Phase 0, because grid fitting and stem darkening change
exactly what contrast decisions depend on. See "Sequencing" below.

## Motivation

### A quiet serif is harder than a quiet sans

A sans can be neutral by omission — leave things plain and it recedes. A serif
has more decisions per glyph, and every terminal, bracket, and stress angle is a
place personality leaks in. Neutrality has to be actively engineered.

That work concentrates in a handful of properties, and getting them wrong is how
serifs become loud: contrast that sparkles, ball terminals, wedge serifs,
calligraphic italics, old-style figures. None of these are flaws in general —
they are what makes a good book face good. They are wrong for a system font read
in a phone at arm's length in variable light.

### Why quiet matters more here than in the Sans

Exposure Sans sets labels, timestamps, and battery percentages — short strings,
read constantly. Exposure Serif sets long-form text. A tic that a reader
notices on the four-hundredth encounter in the UI gets noticed on the fortieth
paragraph in a reading view, and it compounds across an article rather than
across a screen. If anything, the case for zero personality is stronger in the
serif than in the sans.

### Charter's constraints are the specification

The old brief treated Charter as one contribution of four, and described its
conservatism as a limitation — "the design constraints that make it resilient
also make it conservative."

Under a quiet brief that inverts completely. **Charter's constraints stop being
a limitation and become the entire specification.** Matthew Carter derived low
contrast, short sturdy bracketed serifs, sheared terminals, near-vertical
stress, and simplified curves from the demands of hostile low-resolution output.
That set of decisions happens to be exactly what quiet looks like.

This collapses the project. Garamond's elegance and Lora's warmth were the two
hardest and most personality-laden contributions, and both are now out of scope.
It is a two-reference problem, not a four-reference one — and it dissolves the
old document's own risk 3, the "uncanny valley of font blending," which was
specifically about reconciling Garamond's diagonal stress with Charter's
near-vertical stress. Those two were never going to agree.

## Design

### Base: Source Serif 4

Source Serif is the right engineering base for the same reasons Inter was right
for the Sans, and the reasons are practical rather than aesthetic:

- OFL 1.1, so LLP 0158's machinery applies unchanged
- Designed for screen from the start, with modern vertical metrics
- Already low-to-moderate contrast — the tuning is a short move, not a redesign
- Real italics and a broad weight range (italics arrived in version 4 —
  **verify the current release's italic and axis coverage when vendoring**)
- Actively maintained, so upstream improvements remain mergeable

Charter is the better *design target* and the worse *base*: it is old, its weight
range is narrow, and its screen metrics predate high-DPI. Take its construction,
not its files.

### Design targets

**Measured 2026-08-12** from `vendor/source-serif` — full data in
`fonts/exposure-serif/reports/baseline.json`. The measurements **inverted three
of this document's original targets**, which had been written from reasoning
rather than from the font. They are corrected below; the originals are in git
history as a caution about writing targets before measuring.

Source Serif 4 Variable carries `wght` 200–900 and **`opsz` 8–60** (default 20).
Optical size moves x-height and contrast together, so most of what this brief
asked for is reachable by driving `opsz` rather than by tuning anything:

| opsz | x/em | contrast | thin/em |
|---|---|---|---|
| 8 | 0.5080 | 1:1.73 | 0.0600 |
| 14 | 0.4915 | 1:1.88 | 0.0530 |
| 20 (default) | 0.4750 | 1:2.07 | 0.0460 |
| 60 | 0.4520 | 1:3.48 | 0.0210 |

| Property | Measured | Target | Note |
|---|---|---|---|
| Contrast (thick:thin) | **1:1.73–1:2.07** across opsz 8–20 | **hold; no contrast knob** | ⚠️ **Original target 1:2.5 was wrong in direction.** Upstream at the reading band is *already lower* contrast than the target, and lower than Georgia's 1:2.72. Nothing to reduce |
| Optical size | `opsz` 8–60 | **drive by rendered size** | The axis LLP 0092 deferred for the Sans as too expensive, shipped free here. Reading band 14–18px maps to roughly opsz 10–16 |
| x-height / em | **0.4750** @opsz 20, **0.5080** @opsz 8 | **0.527** | ⚠️ **Direction reversed** — the move is *up*, not down. From opsz 8 the gap is +3.7%, not the +11% it would be from the default. The only substantive shape change this face needs |
| Cap height / em | **0.6700** (constant across opsz) | **hold 0.67** | ⚠️ Original target ~0.70 was invented. 0.67 is fine; serifs conventionally sit below the sans, and Exposure Sans is 0.7275 |
| Ascender (`l`) | **0.7400**, above cap | **hold** | Prediction confirmed: unlike the grotesques in LLP 0092 where `l` = `H`, this face's ascenders clear the caps. That is the reading texture |
| Descender (`p`) | **−0.2400** | **hold** | |
| Overshoot | **13.0/1000** | **hold** | ⚠️ Original target ~10/1000 was lower than upstream. 13 is right for a serif |
| Stress angle | *not measured* | 5–10° off vertical | Needs outline analysis, not bounding boxes. Still open |
| Serif shape / bracket | *not measured* | bracketed, flat-topped, short-to-medium | Same — still open |
| Terminals | *not measured* | sheared/flat, no ball terminals | Qualitative; verify by inspection |
| Figures | — | lining, tabular by default | Old-style figures are lovely and noticeable. Wrong as a system default; fine as opt-in |

### What the measurements imply

**The tuning program mostly evaporates.** Contrast — the property this brief
called "the biggest single lever" — is already where the brief wants it, and
moves correctly with `opsz` for free. Overshoot and cap height are already
right. What remains is:

1. **x-height +3.7%** from the opsz-8 end, for pairing with Exposure Sans.
2. **An `opsz` policy** — what rendered size maps to what axis value.
3. **Unmeasured qualitative checks** — stress, serifs, terminals — which may
   well also come back "already fine."

That is a metric-matching and integration exercise, not a redesign. It is close
to what the "cheaper option" in an earlier revision predicted, now on evidence
rather than intuition.

**Measurement caveats, stated because they bound the above:** contrast here is a
bounding-box approximation on `o` (thick = inner-left minus outer-left; thin =
outer-top minus inner-top), which is directional rather than definitive and
slightly overestimates thin under diagonal stress. Stress angle, serif length,
and bracket depth are not measured at all. And **Charter is not present on this
machine** — it cannot serve as an anchor until sourced.

### Two open design questions

**The `g`.** Double-story is expected in a reading face and reads better at
length, but it is the most personality-dense glyph in any serif — ear, link, and
lower bowl are three signature moments in one character. Recommendation: keep
double-story with maximally generic construction (small ear, symmetrical lower
bowl, no flourish). Single-story is quieter but drifts toward looking sans-ish
in a serif, which is its own kind of noticeable.

**The italic.** The hard part of this project. A true cursive italic carries a
lot of voice; a sloped roman is quiet but reads as cheap and is genuinely worse
for emphasis. The target is a lightly cursive italic with the calligraphic
energy dialed down. Source Serif's existing italic is a reasonable starting
point and should be evaluated before assuming work is needed.

### Anti-goals

Each is a thing a well-meaning revision might propose, and each is refused:

- No ball terminals, anywhere, at any weight
- No high contrast, however elegant it looks at 48px
- No wedge or calligraphic serifs
- No unbracketed slabs; nothing Didone
- No swashes, no decorative alternates, no discretionary ligatures on by default
- No old-style figures by default
- No attempt at "warmth" — that was the old brief and it is withdrawn

## Method

Transform-stack mode per [LLP 0160](./0160-parametric-type-design-and-tournament-evaluation.plan.md),
following the runbook shape of [LLP 0096](./0096-exposure-sans-implementation-plan.plan.md):
vendor the base, build unmodified, define knobs, gate, render through the
shipping rasterizer, judge, freeze, record.

**The executable process is [LLP 0165](./0165-exposure-serif-build-runbook.plan.md).**

Serif-specific notes:

- **Knobs differ.** `contrast`, `serif_length`, `serif_bracket`, `stress_angle`,
  and `terminal_shear` join the shared set from LLP 0160. `x_height` and
  `bar_weight` carry over unchanged.
- **Discriminability sits between the Sans and Exciting.** Exciting's Stage 1
  rounds worked well because its knobs produce large differences. Contrast and
  terminal shape are also large, visible differences and should judge cleanly;
  serif length and bracket depth are closer to the Sans's marginal-delta problem
  and may fall below the noise floor. Expect a mix, and read a flat ranking as
  information rather than as a harness bug.
- **The specimen set is long-form.** Paragraphs at 15–18px, not UI labels. The
  reading ladder is 14, 15, 16, 17, 18, 20, 24 px.
- **Anchors:** unmodified Source Serif 4 (the must-beat baseline, exactly as
  upstream Inter is for the Sans), Charter, Georgia, and a degraded candidate.

## Sequencing

An earlier draft of this document recommended deferring the build until
Exposure Sans and Exciting were finished, on the grounds that a quiet serif is
"close to a solved problem." That reasoning was wrong in two ways and is
corrected here.

**It is not effort-competitive with Exciting.** Exciting Stage 2 is blocked on a
*person* — Nico or a commissioned designer. Serif work is blocked on machine
time and review attention. They do not draw on the same resource, and the serif
is a good use of the window while a designer is unavailable.

**"Nearly solved" proves too much.** Inter is also excellent; the Sans is being
modified because its proportions are a fingerprint that does not match our grid.
Source Serif has the same problem, and its contrast was never tuned against our
scan converter. The argument that justifies building the Sans justifies building
this.

### What actually gates it

**1. No consumer yet.** Nothing in the OS renders serif text. There is no
reading app, no article view, no document viewer. A face with no surface cannot
be evaluated in situ, and every judgment about it stays theoretical. This is the
real reason to sequence it later, and it is a scheduling fact rather than a
judgment about the work's value.

**2. The rasterizer contract (LLP 0096 Phase 0).** Grid fitting and stem
darkening change exactly what contrast decisions depend on at 14–18px. Tuning
contrast against a rasterizer that is about to change means tuning twice — and
this dependency binds harder here than for the Sans, because low contrast is
this face's central design lever rather than one property among many.

### Therefore

- **Do now, whenever Source Serif is vendored:** the x-height match to 0.527.
  It is required for pairing with Exposure Sans regardless of which path we take,
  it is a single knob, and deferring it means shipping a serif that visibly does
  not pair.
- **Do after LLP 0096 Phase 0:** contrast, serif shape, bracket, and terminal
  tuning. These are the ones the rasterizer work invalidates.
- **Do when a reading surface exists:** final judgment and acceptance. Long-form
  specimens in the harness are a proxy; an actual reading view is the test.

This is a sequencing constraint, not a deferral. The pipeline is shared with the
Sans (LLP 0096) and proven by Exciting's Stage 1, so the marginal cost of taking
a third face through it keeps falling.

## Relationship to the other faces

- **Exposure Sans** (LLP 0092) — pairs with this face. The x-height match is the
  hard constraint; both faces at 0.527.
- **Exciting** (LLP 0159, LLP 0164) — holds all the personality, which is what
  lets both the Sans and this face have none.
- **Exposure Mono** (LLP 0093) — owns the disambiguation forms both text faces
  decline.
- **Placeholder** — Source Serif 4 is now both the placeholder *and* the base,
  which removes the old awkwardness of shipping Literata while building toward
  something unrelated. LLP 0006's Literata fallback is retired.

## Risks and open questions

1. **The x-height adjustment is the same trap as the Sans.** Scaling lowercase
   at constant advance width thins horizontals and corrupts stress. `x_height`
   and `bar_weight` are applied together or not at all.
2. **Contrast reduction can flatten the face into a sans with feet.** There is a
   floor below which a serif stops reading as a serif. If tournament rounds keep
   pushing contrast down, that is the signal to stop, not to keep going.
3. **The italic may be more work than the roman.** Evaluate Source Serif's
   existing italic honestly before committing to touching it.
4. **Verify the licensing and release facts before vendoring** — Source Serif's
   current OFL status, italic coverage, and axis range, and Charter's exact
   permissive terms if it is ever sampled rather than measured.
5. **Judging without a reading surface.** Long-form specimens in the harness are
   a proxy for a reading view that does not exist yet. Expect the tournament to
   settle contrast and terminals credibly and to be less trustworthy about
   rhythm over a full article. Hold final acceptance until there is something
   real to read.

## Decision

Adopt **Source Serif 4 as the base for Exposure Serif, tuned toward Charter's
construction**, under a quiet brief with a personality budget of zero — matching
Exposure Sans. This supersedes the four-reference AI-synthesis brief and retires
LLP 0006's Literata fallback.

Sequence the work rather than deferring it: **x-height match on vendoring**
(required for pairing either way), **shape tuning after LLP 0096 Phase 0**
(the rasterizer contract invalidates contrast decisions made before it), and
**final acceptance once a reading surface exists**.
