# Per-glyph critique loop — FINAL (2026-08-12)

Owner-requested loop: an Opus 5 reviewer critiqued every letter a–z A–Z
(round-1 files in this directory), every "off" item was fixed, and each
revised letter went back to the same reviewer setup until it said yes.
**All 52 letters are signed off.** Three verification rounds were needed;
the build is `full-v3`, all hard gates pass.

## Recorded design decisions (made during the loop, all documented in place)

1. **Flat crests at exact x-height for all arch glyphs (n h m r)** — arches
   align with flat stems; only true rounds overshoot. Resolves contradictory
   panel rulings.
2. **l stays a plain bar** (Chicago-faithful); Il1 ambiguity accepted.
3. **p/q flat stem tops beside overshooting bowls** — the configuration the
   reviewer accepted at b/d's baselines.
4. **Single-story a; merged-tail single-story g** — two-story forms clog at
   this weight.
5. **r's arm is a flat bar at x-height** (blocky, consistent with k).
6. **c uses cap C's aperture construction** — the taper at aperture lips is
   the family's cut-into-curve detail.
7. **e's mid bar is lightened to 80%** — the vertical budget (arch + eye +
   bar + aperture + terminal) cannot fit at full weight while clearing the
   17px counter gate.
8. **w has a deliberately lowered middle apex** (88% of x-height).
9. **ascender raised 0.75 → 0.78** (dot clearance; the round-04 joint-pass
   interaction).
10. **Mirror pixel-phase deltas (~0.45px, b/d p/q left/right stems) accepted**
    as raster phase, not drawing error — confirmed independently by two
    panels.
11. **i/j dots at 84% stem width, square-cut** — family choice.

## Handed to the human designer stage (Stage 2), verifier-worded

- **e**: aperture is a 6:1 horizontal channel (~11% of x-height) hooded by
  the bar's overhang — the face's ink-trap floor; open outward.
- **f**: hook/bar notch is the tightest white in the set (~6px at 120px);
  consider letting the hook overhang the bar.
- **g**: merged tail carries 2.3× peer descender ink — taper inside the
  merged form; confirm hooked-descender overshoot policy (g/j vs p/q/y);
  re-cut fit for the lower-left white pocket.
- **s**: ±2–3px waist dimples at the ring seam (slightly unequal); mid band
  is the densest zone (inherent to the bar construction).
- **w**: dark band reduced and moved but present — stagger the three pinch
  heights further; inner/outer angle spread 3.4°.
- **y**: left-arm angle spread vs trunk (3.85°) — decide if the splay is
  intentional.
- **M**: middle vertex floats 4px above the baseline with a full-stem flat.
- **O**: counter sits 0.22px left of the shell (real outline offset,
  sub-visible; fix at source when next touched).
- **r**: dead-square inner corner may fill at text sizes (consider a trap);
  right fit reads loose.
- **c**: mouth is the most open white in the lowercase; ring 2px narrower
  than o on the right.
