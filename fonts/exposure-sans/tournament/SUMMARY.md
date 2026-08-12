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
anchor. If round 02 confirms, x_height freezes at **0.541** with 0.535 the
recorded fallback — a milder reduction than LLP 0092's 0.527 target, exactly
the "back off rather than abandon" path its risk register anticipated.
