# Exciting Tournament — Stage 1 Record

Five rounds of blinded pairwise judging, 2026-08-12, per LLP 0160/0164.
Coordinate ascent order as planned: stroke_width → squareness → counter_size
→ x_height → sidebearing. Full ballots, raw votes, and Bradley-Terry results
live under `round-0N/`. Question set and panel in `JUDGE-PROTOCOL.md`.
Rationale per decision in `../decisions.md`.

| Round | Knob | Ladder | Winner | Overall strength | Deciding signal |
|---|---|---|---|---|---|
| 01 | stroke_width | 0.14–0.20 | **0.17** | 0.208 (vs 0.193 next) | costume check (0.354); presence/counters balance point |
| 02 | squareness | 2.4–3.2 | **3.2** | 0.318 (vs 0.191) | costume check AND counters — squarer counters hold more area |
| 03 | counter_size | 0.85–1.05 | **1.05** | 0.490 (vs 0.236) | deliberate+counters+evenness all 0.864 |
| 04 | x_height | 0.55–0.59 | **0.59** | 0.676 (vs 0.165) | tall lowercase wins everything but raw mass; largest span (7.7) |
| 05 | sidebearing | 0.90–1.15 | **1.15** | 0.351 (vs 0.214) | counters+evenness 0.864; costume check flat |

## Protocol notes

- Round 01–02: full double panel (Opus 5 + Sonnet 5, 320 votes/round, both
  orders). Rounds 03–05: full Opus panel (160 votes, both orders) + Sonnet
  spot-check on the decision-relevant pairs in both orders — adaptation
  recorded in decisions.md round-03; every spot-check confirmed the Opus
  winner on the deciding questions.
- Calibration (LLP 0160 Stage D): degraded anchor ranked last in every round
  for at least one judge and below all real candidates in overall BT every
  round; judge agreement 78.7% (round-01); position-bias disagreement 16.9%
  (round-01) rising to 26.9% (round-02) on subtler pairs. One partial
  attention-check wobble recorded in round-02 (Opus placed degraded above
  bottom candidate sw240); round verdict unchanged under either treatment.
- **Outstanding:** the once-only owner-judged easy-pair calibration set (LLP
  0160 Stage D item 2) was not collectable in this run — the owner was not in
  the loop. Flagged for the owner checkpoint.
- Anchors every round: Inter Black (opsz 32, instanced locally from vendored
  InterVariable — never committed) and a deliberately degraded candidate.
  Chicago appeared in no ballot (LLP 0164 Part 5).
- Four of five rounds were won at a range endpoint. Each freeze records why
  the cap is principled (monolinearity, ascender differentiation, costume
  risk) rather than extending ranges mid-run; the pattern itself is the
  strongest single finding: at this weight, openness and squareness pay for
  themselves everywhere except raw mass.

## Flagged for the joint pass / Stage 2

1. `ascender` (default 0.75) vs frozen `x_height` 0.59: only 0.16 em of
   ascender clearance (< 1 stroke width). Candidate fix: ASC toward 0.77.
2. `bar_ratio`, `overshoot`, `joint_relief`, `terminal_angle`, `width`
   remain at LLP 0164 defaults — not yet tournament-converged.
3. Per-pair spacing (round-flat) is Stage 3 designer work; sidebearing 1.15
   is the global class scale only.
