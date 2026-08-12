# Owner checkpoint — rounds 01–02 (x_height)

The question, per LLP 0160: **does anything here bother you?** An unexplained
veto is valid and final.

What happened: the tournament tested lowering the x-height (LLP 0092's 0.527
target plus milder steps) against upstream Inter's 0.5459. Once calibrated
and shown held-out material, the judges kept upstream — every reduction lost.
x_height and overshoot are frozen at upstream values; **the shipped font is
unchanged**. Full evidence: `../SUMMARY.md`, `../../decisions.md`.

These PNGs are rendered through the shipping rasterizer:

- `xh5459-*` — upstream proportions (what ships)
- `xh541-*` — the mildest tested reduction (round-01 leader, round-02 loser)
- `xh527-*` — LLP 0092's original numeric target (rejected 0–16)

Look at the 12px and 14px long-form paragraphs first; that is where the face
lives. The differences are deliberately subtle — if they all look the same to
you, that is itself confirmation that the change wasn't worth taking against
the upstream-anchor rule.

The one decision worth an explicit owner yes/no: **the redirect** — font-side
proportion work is parked until the rasterizer does vertical grid fitting
(baseline/x-height/cap snapped to whole pixels), which both rounds showed
dominates everything else at UI sizes. Next font-side work is the aperture
knob (issue `issues/20260812-exposure-sans-phase2-residue.md`).
