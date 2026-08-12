# Exposure Sans Tournament — Record

Blinded pairwise judging per LLP 0160/0096, question set and panel in
`JUDGE-PROTOCOL.md`, machinery per `../SPEC.md`. Full ballots, raw votes, and
Bradley-Terry results live under `round-NN/`. Rationale per frozen decision in
`../decisions.md`. Newest rounds at the bottom.

## Round 01 — x_height ladder — 2026-08-12

**Setup.** Five-point ladder 0.5459 (upstream Inter, the must-beat identity
point) / 0.541 / 0.535 / 0.527 / 0.521, all with mandatory `bar_weight`
compensation; anchors SF (`anchor-sf`), Helvetica (`anchor-helvetica`), and a
degraded candidate (x_height 0.505, bar_weight 0, overshoot→0). 25 pairs × both
orders = 50 presentations × 4 questions × 2 judges (Opus 5 primary, Sonnet 5
secondary, five presentations per judging agent) = 400 votes. Ballot cells:
long-form/system-ui/clock-status at 12/14/17/24px, w400 (16/20/32px, w700,
notifications/data-table, and opposite polarities held out).

**Ladder result (the clean signal — 160 ladder-internal votes):**

| Rank | Candidate | BT strength (ladder-only) |
|---|---|---|
| 1 | **xh541** | 0.443 |
| 2 | xh535 | 0.263 |
| 3 | xh5459 (upstream) | 0.184 |
| 4 | xh521 | 0.055 |
| 5 | xh527 | 0.055 |

An interior peak with fall-off on both sides — the healthy shape LLP 0096
Part 7 describes. Both judges independently rank xh541 first on the ladder;
xh541 beats xh535 10–6 head-to-head and beats upstream 12–4. **Both xh541 and
xh535 beat upstream Inter**, satisfying the must-beat anchor rule. The deep
reductions fail hard: xh527 (LLP 0092's numeric target) lost 0–16 to both
xh541 and upstream.

Per-question: `wordshape` and `openness` strongly favor the mild reductions
over upstream (upstream 6th of 8 on wordshape) — the l-to-x gap mechanism of
LLP 0092 confirmed at mild magnitude. `color` and `invisibility` mildly favor
upstream/crisper rendering. 0.541 wins by taking wordshape/openness decisively
while staying within noise on color/invisibility; at 0.527 and below the
counters collapse at 12px and everything inverts.

**Calibration outcome — round is informative but cannot freeze:**

- *Degraded-ranked-last:* **FAILED, and the instrument (not the judges) is at
  fault.** The degraded anchor placed 3rd overall; head-to-head it loses 2–14
  to its visual neighbours (xh521/xh527) but beats the tallest candidates
  14–2, and it wins the `invisibility` question outright. Diagnosis: at
  x_height 0.505 em the x-line lands almost exactly on integer pixel rows at
  12px (6.06) and 14px (7.07), and zero overshoot gives hard flat crests — the
  anchor was accidentally the *crispest* sample at exactly the judge-weighted
  sizes, while its intended defects (uncompensated bars) are sub-pixel there.
  An attention check that is not perceptibly bad cannot fail a judge; both
  judges' evidence strings show careful pixel-level work and 75% agreement.
  Recorded as an invalid instrument; degraded anchor redesigned for round 02
  (x_height 0.513 to straddle pixel rows, tracking 0.95 as a visible
  degradation axis).
- *Judge agreement:* PASS — 75% overall on 100 compared pair-questions;
  unanimous or near-unanimous on the easy (anchor) pairs.
- *Position bias:* 9.5% order-disagreement (200 pairs seen both orders) —
  low; several judging agents independently verified their own verdicts flip
  correctly with A/B side swaps.
- *Owner calibration set (LLP 0160 Stage D item 2):* still uncollected —
  standing residue, as in the Exciting run.

**Anchor lesson, recorded as an amendment:** SF and Helvetica consumed 30 of
50 presentations and delivered no knob signal — through our unhinted
rasterizer at equal nominal size they set 7–15% narrower than Inter-derived
candidates, and every verdict against them keyed on set-width/word-space
collisions, not on anything x_height controls. Judges also read a suspected
rendering artifact on some SF samples (washed upper arcs) that suggests our
scan converter may not be doing SF's outlines justice. They are dropped from
per-round ballots (kept for owner-checkpoint materials); the identity ladder
point remains the must-beat anchor, per the SPEC.

**Empirical finding worth its own line:** whether the x-line lands on or
between pixel rows at 12/14px was a first-order driver of judge verdicts —
multiple judging agents independently converged on it (crisp grid-locked
x-line reads "quiet"; straddling rows reads "soft"). This is LLP 0092's
"crispness comes from grid fitting first" claim confirmed empirically, and it
strengthens the case for vertical grid fitting in the rasterizer (LLP 0092
§ Where crispness actually comes from, item 1) — the font knob cannot buy
this; the rasterizer must.

**Verdict:** ladder narrowed to {0.5459, 0.541, 0.535}. Freeze deferred to a
confirmation round (round 02) on held-out material with a valid degraded
anchor.

## Round 02 — x_height confirmation on held-out material — 2026-08-12

**Setup.** {0.5459 upstream, 0.541, 0.535} + degraded-v2 (x_height 0.513
straddling pixel rows, bar_weight 0, overshoot→0, tracking 0.95 — the new
`tracking` knob added as the visibly-bad axis after round 01's instrument
failure). 6 pairs × both orders = 12 presentations × 4 questions × 2 judges
= 96 votes. Cells drawn from held-out material: notifications 12/14px,
data-table 14px, system-ui 16px, long-form w700, plus core long-form 12/14px
and clock-status 14px light. SF/Helvetica dropped per round-01 amendment.

**Calibration: PASS.** Degraded-v2 ranked last for both judges (2–14 against
every opponent — its two wins are `invisibility` votes for its "unremarkable"
tighter set, within the design's tolerance); position bias 0.0% (0
disagreements across 48 both-order pairs); judge agreement 75%. The
attention-check instrument is now valid, and with it the round's authority
to freeze.

**Result: upstream sweeps.** xh5459 beat xh541 16–0 and xh535 16–0 — both
judges, both orders, unanimously. Round 01's mild-reduction preference did
not survive held-out material: specimen overfit, caught by exactly the
hold-out mechanism LLP 0160 prescribes. One useful physical note from the
Opus panel: the data-table (all-figures) cells are pixel-identical across
ladder candidates — figures don't move under the lowercase-only transform —
so that specimen carries no signal for this knob, by construction.

**Verdict: x_height frozen at 0.5459 (upstream, change rejected).** Anchor
rule applied. Full rationale and roadmap consequence in `../decisions.md`.

## Overshoot — decided by measurement, not tournament — 2026-08-12

Probes at 10 and 13 /1000 em (geometrically exact: o-top 1132→1138/1145)
pixel-diffed against identity across the full harness. At 12–14px the
LLP 0092 target (10/1000) alters ≤0.15% of pixels by ≤20/255 gray — below
demonstrated judge discrimination; at 24–32px, ≤0.6% at ≤34 gray. Per
LLP 0160 guard 3 (measured properties outrank votes), overshoot is frozen at
upstream 6.8/1000 for v1 and deferred to the optical-sizing phase. A
tournament at these deltas would have collected antialiasing noise.

## Round 03 — aperture ladder — 2026-08-12

**Setup.** Terminal cutback on `c e s a` at 0/15/30/45 em·1000 (knob spec'd
in SPEC.md after rounds 01–02 flagged 12px counter closure as the recurring
judge-cited defect). 10 pairs × both orders = 20 presentations × 4 questions
× 2 judges = 160 votes; anchors identity (must-beat) + degraded-v2; cells
weighted to 12px, w700 included.

**Calibration: best of the three rounds.** Degraded-v2 lost 0–16 against
every opponent (0 of 64 votes); judge agreement 85%; position bias 6.2%;
multiple judging agents independently verified their verdicts mirror across
A/B swaps.

**Result: a real, perfectly polarized trade — and no winner.** Ladder-only
BT: ap45 0.297, ap15 0.279, ap0 0.232, ap30 0.192 (a near-flat spread).
Per-question: `color` → ap0 at 0.96, `openness` → ap45 at 0.96, `wordshape`
→ ap15, `invisibility` → ap0. Head-to-head vs identity: 8–8, 8–8, 9–7 —
ties. Opus preferred ap15 overall, Sonnet ap45; both agreed on every easy
pair. Terminal ink turns out to be load-bearing for typographic color at
12–14px: what the aperture gains in counter survival it pays back in pale,
spotty round-heavy words.

**Verdict: aperture frozen at upstream (0) for v1** — the anchor rule
requires a win, not a tie. The knob is proven and perceptible (unlike
overshoot) and stays live for the post-grid-fitting re-test and the opsz
phase. Full rationale in `../decisions.md`.

**v1 coordinate ascent is closed:** every tested knob froze at its upstream
value. Exposure Sans v1 ships Inter's outlines with Expose's name, correct
attribution, and a three-round decision record demonstrating the upstream
values survived calibrated challenge. The productive path to visible
improvement at UI sizes is the rasterizer (vertical grid fitting), not the
outlines.

## Standing panel deviations

- Diversity judge (`claude-opus-4-8` sampled subset) and `claude-haiku-4-5`
  pre-screen from LLP 0160's panel were not used in rounds 01–02; the
  two-judge panel plus both-orders and the degraded anchor carried the
  hygiene load. Note for future rounds where margins are close.
- Owner calibration set (LLP 0160 Stage D item 2): still uncollected.
