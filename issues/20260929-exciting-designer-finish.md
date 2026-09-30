# Exciting: designer finish and the stage-2 checkpoint

**Status:** Open. Needs an owner decision (LLP 0159 risk 1).
**Date:** 2026-09-29
**Systems:** Typography
**Related:** LLP 0159 (§ Risks and open questions, item 1), LLP 0164 (Part 6, § V18 bitmap strike prototype), fonts/exciting/decisions.md (v18, v18 bitmap strike)

## Finding

LLP 0159 decided a hybrid method: parametric construction first, then a type
designer for "optical corrections, curve quality, and the signature glyphs".
LLP 0164 put an owner checkpoint before handoff to ask whether that stage is
still funded. After eighteen parametric versions the checkpoint has not
happened, which is the residual risk the RFC names. The v18 review found that
the remaining faults are the kind parametric passes handle least well:

- `s` and `S` aperture cuts meet the inner curve with small tangent breaks
  visible at 200px and above.
- `v`/`V` vertex corners carry 2–6 unit chamfers from the horizontal-cut
  terminals.
- `ß`'s middle tongue: three v18 variants were not better than v17's.
- `§` (redrawn in v17): the lower bowl and oblique eye are heavy at display sizes.
- Capital-height accent variants and hinting, listed as open since v16.
- The bitmap strike grids (`fonts/exciting/handoff/strike/strike-grid-{12,18,24}.png`,
  prototyped 2026-09-29): the pen-drawn glyphs are correct but unreviewed, and
  `K k y @` at 18 and 24 could be tighter. Pixels are edited as text art in
  `fonts/exciting/strike/overrides-{ppem}.txt`, starting from
  `handoff/strike/drawn-{ppem}.txt`.

## Needed

An owner decision on the designer stage: fund a designer pass on the items
above and the signature glyphs, or close the stage and accept the parametric
drawing as the shipping font. Either way, record it in LLP 0159.
