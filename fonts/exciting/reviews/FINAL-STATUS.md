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

---

# v4 round — owner review of v3 (2026-08-12)

The owner's second review rejected three constructions and listed edge
defects. All items were fixed and re-verified by the same Opus reviewer
setup; **every glyph in the round is signed off** (g s w, S A, digits 0-9).
Build `full-v4`, all hard gates pass.

## What changed

- **g** rebuilt: full bowl + open descender white + 0.75-weight tail that
  runs tangent from the bowl's widest point straight down (owner: "jammed,
  doesn't look like a g"). Root constraint: DESC 0.19 vs BAR 0.17 leaves
  0.02em of descender white at full weight — hence the lighter tail; hooked
  descenders now overshoot DESC by OS (recorded policy).
- **s and S** rebuilt on a new construction (stacked-ring retired): aligned
  rings with explicit counter radii (`counter_rx`/`counter_ry`, new SPEC
  vocabulary), full-span C-style aperture cuts, one straight waist bar.
  Reviewer: single straight waist, both apertures open, symmetric counters,
  no notches.
- **A**: apex overlap ±0.30 DIAG — solid mass above the counter.
- **1**: flag meets the stem flush at cap (CAP clip cut). **2**: seam
  chamfer, single blunt cut. **3**: middle bar is a stroke-weight protrusion
  with a flat vertical face. **5**: blunt vertical bottom-left terminal.
  **4**: CAP clip cut kills the 5.5px apex spike. **w**: exact-meet bottom
  vertices.
- **6 and 9**: 1px specks were inner-offset cusps — the arms turned
  vertical-to-horizontal over a rise (0.0725em) smaller than the stroke
  half-width (0.085em). Turn rises lengthened to 0.105em.
- **7**: diagonal's buried start moved inboard; bar edge now dead straight.

## Designer-stage notes from this round (add to the Stage 2 list)

- **S/s**: waist-side silhouette dip ≤1.5px where the bar face meets the
  ring corners; S runs ~73% ink coverage (darkest cap) — color, not error.
- **g**: descender channel is 0.44× stroke (~9px at 120px) — tight but open
  at 24px; inherent to DESC 0.19.
- **6/9**: mouth apertures ~10.5px at 120px after the cusp fix — open at
  24px but tighter than before.
- **7**: bar overhangs the diagonal's outer edge ~4px at bottom-right —
  reads as a blocky corner.

---

# v5 round — owner review of v4 (2026-08-12)

Owner items: g tail too skinny; s/S "rectangle in the middle"; 2 rough
edges; 3 middle odd; 4 left-middle corner; 7 joint. All fixed and verified
to sign-off (three reviewer panels, two iterations each on s/S and 3).
Build `full-v5`, all hard gates pass.

- **s/S**: new diagonal-spine construction (see decisions.md). Signed off:
  "reads as S and never Z", point-symmetric wedges, monotone profiles.
- **g**: tail 0.85 weight; right silhouette still single-peak monotone.
- **3**: ring silhouette with pinched waist, no protrusion — signed off as
  the cleanest version yet (the interim stroke rebuild read as backwards E
  and was reverted on reviewer verdict).
- **2/4/7**: facet 1.9px, deliberate bar nose, one-corner joint.

## Designer-stage notes added this round

- **S**: ink density 0.557 vs A 0.591 / G 0.616 — runs ~10% light beside
  neighbors (was 73% dark in v4's ring S; the pendulum swung). Cap-height
  flat sits ~17px right of center, baseline flat ~18px left — slight lean.
- **s**: more diagonal in flavor than the strictly orthogonal a/n/i/w —
  family-fit call.
- **s/S**: ~4px blunt chamfers at wall/spine joins (flush numbers recorded
  if the designer wants them truly swept).
- **g**: descender channel 7px at 120px (0.44× stroke) — unchanged at 24px.
- **t**: owner musing about the abrupt bottom-right angle — open question.

---

# v6 round — owner review of v5 (2026-08-12)

Owner items: s/S "look weird now, rather fix the previous generation's
forms"; 2 & 4 rough edges. All addressed, all verified to sign-off.
Build `full-v6`, all hard gates pass.

- **s/S**: back on the v4 ring forms with sheared (trapezoid) aperture
  cuts — "the middle flows now" / "visibly moves into the bowls" per both
  reviewers; silhouettes pixel-identical to v4 elsewhere.
- **2/4**: the roughness was bowed diagonals from double-ended junction
  relief (expander behavior, root-caused by the reviewer); joint_relief
  opt-out added, both diagonals now straight to raster noise.
- **g**: v5 tail weight kept (owner: "looking a bit better").

## Designer-stage notes updated

- **S**: ink density 0.701 vs A 0.591 / G 0.616 — still the darkest cap
  (improved from v4's 0.726). The stacked-ring S is inherently dense at
  this weight; balancing is a weight-system decision.
- **s/S**: waist-side dips ~1.1-1.6px (real geometry, threshold of
  perception at 120px, gone by 48px) — family tolerance.
- **t**: owner's open musing on the bottom-right angle stands.

---

# v7 round — jagged-edge sweep + r/t trials (2026-08-12, owner round 5)

Owner: "Looking at every glyph and looking for jagged edges and similar to
smooth out — I see them in G S e s 2 4 and there may be more." Plus an
exploration request for r/t. All 72 glyphs swept by three panels at 96px;
every finding fixed and re-verified. Build `full-v7`, all hard gates pass.

## The root cause was the compositor

All three panels independently proved the outlines were mostly innocent:
the shipping rasterizer's coverage is geometrically exact, but it blended
text in linear light — 50% coverage of black-on-white emitted at L* 76, so
AA ramps behaved near-1-bit and every diagonal/shallow curve read as
stairs, identically at every size. Text now blends in sRGB (perceptual)
space (product/backend-headless). Measured effect: perceived-edge ripple
on the digit diagonals dropped 75-80% (e.g. the 4: 0.063 → 0.016px RMS
against a 0.010px geometric ideal); dark and light polarity now render
identical ink. Gate cutoffs recalibrated to the new model (128/127, floor
6→8; e's eye passes with margin instead of zero).

## Geometry fixed and verified this round

- e: aperture-floor shelf 0.75 → 0.33 → <0.06px (slanted slot floor, two
  iterations). m/n/h/r: arch crests raised past XH and clipped dead flat —
  junction nicks and sunken plateaus gone (h needed its clip to start at
  exactly SW). 2: diagonal/bowl cluster collapsed to one clean corner.
  4: counter apex blunted with a 0.77px flat (one misplaced attempt was
  caught and reverted by the verifier). G: crossbar shelf (a +0.005 cut
  offset) removed. P/R: counter-floor nicks and facet clusters cleared.
  S: seam bump (1-unit) closed, cuts now matched 2-segment arcs.
  C/G/O/Q: counter-wall banding eliminated by two new expander passes —
  collinear line-run merge and axis-flank snap (with one-control peel-off
  absorption); O/Q walls now measure 0.0000px wander.
- r/t: owner picked "rounded joins" from the three-way trials page — r is
  n's shoulder construction stopped short, t's tail is g/j's hook. Both
  sweep clean.

## Recorded, not defects

- Stair pitch on diagonals/shallow slants is now purely a function of
  design angle (z is the coarsest at 1.30px/row; s/S aperture slants
  ~9° with 6px pitch). The sRGB blend gives each riser a true mid-tone.
- 2: three sub-visible residues (0.29px bottom-bar dent, 0.25px inner
  terminal spur, 1.34px rounded ledge at the bowl weld reading as a
  corner). Z: latent 2-3 unit corner spurs, invisible. M: designed vertex
  stubs. 4: the counter's narrowest point is its 0.77px top flat — expect
  a 1-row near-black partial tip at sizes where it lands mid-row.
