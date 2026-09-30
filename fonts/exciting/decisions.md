# Exciting — Decision Log

Every frozen knob lands here with the evidence that froze it: the ladder that
was run, what won, against which anchors, and the vote margins. "The optimizer
converged there" is not a rationale (LLP 0160). Newest entries at the top.

Format:

```
## <knob> = <value> — <date>
Ladder: <points tried>
Result: <winner, margins, judge agreement, anchor outcomes>
Rationale: <one paragraph>
```

## v2 revision — 2026-08-12 (first owner design review)

Charlie reviewed the v1 build and flagged, glyph by glyph: seam notches in
c/e/s/9, stubby detached g hook, misaligned 1 flag, shelf joins on M and N,
detached G spur/bar, Y-reading V and w, and a clogged two-story a misread as
e. All confirmed by inspection and fixed:

- **Expander** (codex): tangent-continuous stroke chains now weld into one
  centerline before offsetting (kills apex-seam notches as a class), and
  glyphs gained polygon `cuts` subtracted after union (SPEC appended).
- **Rebuilt on rings+cuts**: c, e, C, G (seam-free curves, flat-cut
  apertures); s, S, 3 as stacked rings — 3 gained its classic left prong;
  s uses counter_scale 1.6 because x-height ring counters vanish at this
  weight.
- **Redrawn**: a single-story (two-story clogs at this weight — designer
  call recorded), g deep attached hook, 1 flag buried into stem, M/N
  diagonals from inner stem corners, V/v/w/W narrower+steeper with clean
  vertices, 2 shoulder overlap.

Both cuts kept: `build/full-v1` (and handoff/Exciting-Regular-v1.ttf) vs
`build/full-v2`. All hard gates pass on v2. Residuals for the designer:
A/M apex interior wedges (invisible at use sizes), s spine, e eye at the
counter-floor minimum.

## stroke_width = 0.17 — 2026-08-12 (round-01)

Ladder: 0.14, 0.155, 0.17, 0.185, 0.20 (all other knobs at defaults), control
set `H O n o`, judged on nnoonn + HOOnnoOH at 17/48px, both polarities.
Anchors: Inter Black (opsz 32, instanced from vendored InterVariable) and a
degraded candidate (0.20 stroke + 0.85 counters + tight fit + no relief).
Judges: Opus 5 (primary) and Sonnet 5 (secondary), 320 votes, blinded pairs,
both orders.

Result: sw170 wins overall Bradley-Terry (0.208 vs sw155 0.193, sw140 0.179,
sw185 0.149, Inter Black 0.112, sw200 0.099, degraded 0.061). Per-question:
*presence* ranks monotonically with weight (sw200 first); *counters* and
*evenness* monotonically against it (sw140 first); *deliberate* — the costume
check and the question that balances mass against control — picks sw170
clearly (0.354 vs sw155 0.246). Calibration passed: degraded ranked last
overall and below all real candidates for both judges; judge agreement 78.7%;
position-bias disagreement 16.9% (moderate — acceptable, keep watching).
Four of five candidates beat the Inter Black anchor outright.

Caveat recorded honestly: sw155 edged sw170 head-to-head 9–7. The freeze
follows overall strength plus the deliberate question, which is the round's
design-relevant signal; if later rounds show 17px counters failing the gate,
0.155 is the recorded fallback.

Rationale: 0.17 em is the point where the face is unmistakably a display
black (beats every lighter candidate on presence) while counters and joins
remain controlled (beats every heavier candidate on counters and evenness).
An interior ladder point, so the range needs no extension.

## squareness = 3.2 — 2026-08-12 (round-02)

Ladder: 2.4, 2.6, 2.8, 3.0, 3.2 at frozen stroke_width 0.17, control set,
same anchors/judges/protocol as round-01. 320 votes.

Result: monotonic in squareness — sq320 wins overall (0.318 vs sq300 0.191,
sq280 0.163, sq260 0.125, Inter Black 0.078, degraded 0.065, sq240 0.059).
sq320 wins *deliberate* (0.591) and — physically interesting — *counters*
(0.594): at this weight the squarer superellipse carries counter area into
its corners, so squarer is also the more open and legible shape. *Evenness*
mildly favors the middle (sq280) but by small margins. Both judges rank sq320
first independently.

Caveats recorded: (1) the winner sits at the declared range maximum; the
trend was monotonic, so a probe beyond 3.2 would need an owner range
extension — deliberately not done, both because LLP 0160 bounds the search
and because squarer-still approaches the rounded-rectangle/pixel-costume
territory LLP 0159 rejects. (2) Opus's overall ordering placed the degraded
anchor above sq240 (the thinnest+roundest candidate) — a partial attention-
check miss; the round verdict is identical using Sonnet's votes alone, so the
result stands with this noted. (3) Position-bias disagreement 26.9%, up from
round-01's 16.9% — expected for subtler pairs, watch it.

Rationale: squareness is the crispness lever and the Chicago-adjacent
quality; the tournament says the flattest-allowed rounds read as the most
deliberate AND keep the most open counters at 17px. 3.2 it is.

## counter_size = 1.05 — 2026-08-12 (round-03)

Ladder: 0.85, 0.90, 0.95, 1.00, 1.05 at frozen stroke_width 0.17 and
squareness 3.2. Control set, same anchors.

Protocol adaptation, recorded: full Opus panel (160 votes, both orders); the
Sonnet secondary ran as a 6-presentation spot-check on the decision-relevant
pairs (cs105 vs cs100, cs095, anchor; both orders) rather than the full 40 —
justified because the Opus-only margin was the largest of any round
(log-strength span 4.9) and could not plausibly be flipped.

Result: cs105 wins overwhelmingly (0.490 vs cs100 0.236, cs095 0.126, cs090
0.076, cs085 0.055; both anchors far below). Per-question: *deliberate*,
*counters*, and *evenness* all pick cs105 at 0.864; only raw *presence*
favors the smallest counters (more black = more mass, as in every round).
Sonnet spot-check agreed with Opus on deliberate/counters/evenness for every
checked pair in both presentation orders. Owner-eye check: at CS 1.05 the
rings still read fully heavy; at 0.85 the O is a compressed slit.

Endpoint win, same note as squareness: counter_size only scales ring
counters (O o b d p q). Beyond 1.05 the ring stroke thins below the stem
weight and the face stops being monolinear, so the range cap is a design
constraint, not an arbitrary bound. No extension sought.

## x_height = 0.59 — 2026-08-12 (round-04)

Ladder: 0.55, 0.56, 0.57, 0.58, 0.59 at frozen stroke 0.17 / squareness 3.2 /
counters 1.05. Full Opus panel (160 votes, both orders) + Sonnet spot-check
on the deciding pairs in both orders (same adapted protocol as round-03).

Result: xh590 dominates — 0.676 overall vs xh580 0.165, xh570 0.081; the
largest span of any round (7.7). Taller lowercase wins presence AND counters
AND the costume check simultaneously: judges consistently read the short-
lowercase candidates as "mid-century grotesque proportion" and the tall one
as drawn-for-screen, and the taller o bowl physically holds more counter at
the same stroke. Sonnet spot-check unanimous in both orders. This is the
brief's prediction (LLP 0159: display faces fill the box) confirmed by
measurement.

Endpoint win, principled cap: at XH 0.59 with ASC 0.75, ascenders clear the
x-height by 0.16 em — just under one stroke width. Going higher destroys
l/h/b/d differentiation. **Interaction flagged for the joint pass:** the
`ascender` knob (default 0.75, range to 0.78) should be revisited now that
x_height is at maximum; raising ASC toward 0.77 would restore ascender
clarity. Digits and the clock are unaffected (cap-height forms).

## sidebearing = 1.15 — 2026-08-12 (round-05)

Ladder: 0.90, 0.95, 1.00, 1.07, 1.15 at all prior knobs frozen. Full Opus
panel, 160 votes, both orders.

Result: sb115 wins overall (0.351 vs sb107 0.214, sb100 0.148, sb095 0.135,
sb090 0.123). Per-question: *counters* and *evenness* both 0.864 for sb115 —
the airier fit is what keeps letters separate and joins clean at 17px;
*presence* favors the tightest fits (denser slab); *deliberate* was a flat
four-way tie — spacing alone carries no era signal, which is itself a sane
judgment. The overall call rests on counters+evenness beating presence, which
is the right priority for a face whose hard gate is 17px clogging. Confirms
LLP 0159: antialiased spacing needs more air than Chicago's one-pixel grid.

Endpoint win at range max, third of the run. Note for Stage 3: this knob
scales four global spacing classes; per-pair fit (round-flat pairs
especially) is designer work and may claw back tightness at display sizes
via tracking, per LLP 0092's size-dependent letterspacing precedent.

## cap_height = 0.7275 — 2026-08-12 (frozen by design, not by tournament)

Matches Exposure Sans exactly so a title in Exciting can sit above a body in
Exposure Sans without optical misalignment. Set in LLP 0159, inherited here.
Not subject to coordinate ascent.

## v4 constructions: serpentine s/S, opened g descender — 2026-08-12 (owner round 2)

Owner review of v3 rejected three constructions outright; replacements, all
verified by the Opus reviewer loop:

- **g**: the merged-tail g (v3) filled the entire descender — DESC is only
  0.19 while BAR is 0.17, so a full-weight tail leaves 0.02em of white and
  the tail reads as jammed against the bowl. New construction: full bowl,
  single hook stroke at width_scale 0.75 buried in the bowl's right wall,
  sweeping to a blunt vertical face at W*0.14, bottom edge at DESC − OS.
  This sets the policy that **hooked descenders (g, j) overshoot DESC by
  OS**; flat descenders (p, q, y) stop at DESC.
- **s / S**: the stacked-ring construction (deep rings + counter_scale) is
  retired — its waist was two overlapping ring walls with seam bites at
  every depth tried. New construction: two rings whose horizontal walls are
  thinned via explicit `counter_rx`/`counter_ry` (new SPEC vocabulary), ring
  separation = ry + cry + ε (ε = 0.006) so each counter floor/ceiling is a
  single ring's own curve, C-style aperture cuts that run the full span from
  arm face to waist edge, and one explicit straight waist bar (width_scale
  0.86 lc / 1.07 UC, ends at 0.012 from the sides) laid over the ring seam.
  The waist is straight, both apertures open, and the only residue is a
  ≤1.5px silhouette dip where bar face meets ring corner.
- **three**: same family fix — the waist protrusion is cut to stroke weight
  (CAP*0.40..0.60) with a flat vertical face at W*0.22.
- **A**: apex overlap widened to ±0.30 DIAG so solid mass sits above the
  counter (owner: "no height above the hole").

## v5 constructions: diagonal-spine s/S, pinched-waist 3 — 2026-08-12 (owner round 3)

Owner: the aligned-ring s/S "has a rectangle in the middle creating sharp
edges". The rectangle is structural — a horizontal waist band always reads
as a slab — so the ring construction is retired for s/S entirely.

- **s / S**: three strokes — an upper hook (left wall rising into the top
  arm, right terminal), a falling diagonal spine at ~23-27° (0.7 weight lc /
  0.8 UC), and a lower hook (right wall descending into the bottom arm, left
  terminal). Spine ends bury mid-wall; each wall ends where its cap plane
  lands flush inside the spine edge (upper wall stops at 0.60 of the body
  height, lower starts at 0.40), leaving a ~4px blunt chamfer at each join
  — the family join, per reviewer, "undetectable by 48px". Wedge counters
  are point-symmetric; reviewer confirms "reads as S and never Z" at
  120/48/24.
- **three**: reverted to the ring silhouette (the stroke rebuild read as a
  backwards E — reviewer regression call), with the middle protrusion
  removed outright: one full-height left cut (x < W*0.40, CAP*0.20–0.80)
  leaves a dead-flat vertical waist face. "Cleanest version yet."
- **g**: tail weight 0.75 → 0.85 (owner: too skinny), re-centered flush.
- **two**: diagonal start pulled right (+0.02) — right-edge facet 4.5 →
  1.9px. **four**: diagonal foot at x 0.12 — the bar's nose reads deliberate.
  **seven**: full-height clip cut at the bar's right face (z idiom) — the
  joint is one crisp corner.
- Owner musing recorded, no change made: t's abrupt bottom-right angle —
  currently consistent with the blunt-terminal family language; designer-
  stage question.

## v6: s/S back on ring forms with sheared apertures; joint_relief opt-out — 2026-08-12 (owner round 4)

Owner on the diagonal-spine s/S: "they look weird now — I'd rather fix the
previous generation's forms. Or just make the middle curve fit into
everything better." Diagnosis of what made v4's middle a "rectangle": the
parallel-sided slot apertures, not the waist itself.

- **s / S**: v4 aligned-ring construction restored verbatim (rings + waist
  bar + full-span cuts) with one change — each aperture cut is a trapezoid:
  the upper aperture's floor slants down toward the right mouth, the lower
  aperture's ceiling slants up toward the left mouth (~6-7°, mouths widen
  14→18px at 120px on S). The waist reads as a sheared spine moving into
  the bowls; outer silhouette measures unchanged from v4 to the pixel.
  An offset-ring variant (bowls displaced horizontally) was tried first and
  scrapped — at this weight it clogs the counters.
- **two / four**: reviewer root-caused the owner's "rough edges" to bowed
  diagonals: junction ["start","end"] applies the JR width-relief ramp over
  the outer 25% at each end, and the two ramps meet mid-stroke (edges bowed
  0.8-1.4px at 120px; the single-junction 1 and 7 stay straight). New
  per-stroke `joint_relief: false` (SPEC §4.3, expander, provenance
  vocabulary) — used where welded ends are buried inside much wider strokes.
  Both diagonals now measure straight to raster noise (≤0.16-0.42px chord
  deviation vs the 7's ±0.27px baseline).
- **two**: also — right facet closed exactly (diagonal start W-SW/2+0.04
  clipped flush at x=W, the z idiom) and the head-underside jog buried
  (start CAP*0.78).

## r and t adopt rounded joins (trial B) — 2026-08-12 (owner round 5)

Owner explored three treatments of the r/t bottom-corner abruptness on the
trials page (A current blocky, B rounded joins, C drooped-r/cross-t) and
picked B as most consistent with the rest of the lowercase; design lead
concurred with the structural argument: n/m/h/u already turn stem-to-arch
through rounded shoulders and g/j already end in swept hooks — B's r is
n's shoulder construction stopped short, B's t tail is g/j's hook. A's r/t
were the only two lowercase letters with bare unsoftened 90° interior
joins; C would have introduced a one-off element (hanging stub) and
dropped the hook motif. r: stem + shoulder (apex end, taper start) to
W-0.02. t: stem to 0.14 + full crossbar + hook sweeping to W*0.92.

## Text AA blends in sRGB space — 2026-08-12 (owner round 5, jagged sweep)

Two review panels independently root-caused the owner's "jagged edges
everywhere" to the compositor, not the outlines: the 8×8 supersampler
matches exact-area coverage to ≤0.067, but `blend_linear_text_pixel`
composited in linear light — physically correct and perceptually wrong for
text. 50% coverage of black-on-white emitted sRGB 188 (L* 76), so the
0→50% coverage ramp spanned only 24 of 100 L* units and every AA edge
behaved near-1-bit. Measured identical at every size (the defect's share
of the letterform shrinks, the defect doesn't).

Fix in product/backend-headless (shipping path, font-harness shares it):
text coverage now blends in sRGB space — pixel value tracks coverage
linearly, 50% lands at perceptual mid-gray — the same pragmatic choice
Skia and macOS make for dark-on-light text. Consequence: the counter-area
gate cutoffs were recalibrated from 200/55 (tuned on the old blend) to
128/127 (the half-coverage boundary under the new model); e's eye
measures 9px² there, same geometry.

## Arch crest fix: raise-and-clip — 2026-08-12

The stem-top/shoulder junctions on arch glyphs carried 0.5-1.6px notches
(the shoulder's top edge is still below XH where the stem's flat ends).
Class fix: raise the shoulder apex past XH by the measured deficit and
clip dead flat at XH (the z/1/4 idiom) — level crests, no junction notch.
Applied to r (+0.02), m (+0.010), n and h (+0.006; h's clip spares the
ascender). Also: e's slot floor slanted (0.228→0.20 XH) to hand off to
the sweep curve without the 0.75px shelf; 2's diagonal buried deeper
(CAP*0.80); 4's sliver counter apex blunted with a filled stem patch.

## v8: continuous curves and open counters — 2026-09-12 (owner correction pass)

Owner flagged `S s`, the figures `4 6 9 2`, the bottom of `e`, and then `?`.
The frozen global knobs, advances, and vertical metrics stay unchanged.

- **S / s:** a continuous cubic centerline replaces the ring/bar waist,
  eliminating the silhouette notches. The cases share normalized handles,
  with stroke scales 1.07 / 0.88 for their different body heights. This
  produces a rounder sweep; the comparison preserves v7 for owner judgment.
- **2:** the head turns continuously into the descending stroke. Its buried
  foot is clipped to the baseline bar, removing the corner facet and foot jog.
- **4:** retains the closed construction, shifts the upright rightward,
  lightens the diagonal, lowers the crossbar slightly, and removes the
  counter-filling patch. The triangular counter now reads clearly.
- **6 / 9:** use rotationally matched continuous hooks at 0.96 stroke scale,
  aligned with the bowl walls. This removes the seam and stepped terminals.
- **e:** the lower terminal is level and shortened slightly from the full
  bowl width. A 0.70 bar scale raises its underside while preserving the
  former top edge, so the mouth opens without shrinking the eye.
- **?:** replaces the quadrant/stem assembly with a continuous bend into
  the neck; the neck ends at 0.31·CAP for a clearer gap above the dot.

The cubic vocabulary operates on skeletons, not filled outlines, with shared
stroke profiles and enforced tangent continuity. Rationale and limits:
[LLP 0164](../../llp/0164-exciting-build-runbook.plan.md#continuous-curve-refinement).
No global knob was reconverged and no designer handoff is implied.

Verification: shipping-renderer specimens at 17/20/24/32/48/64/96/120/240px,
both polarities, plus a FreeType check. Exactly these eight outlines differ
from v7; all 70 codepoints and every advance remain unchanged. TTF and UFO
rebuild byte-for-byte. Geometry, provenance, core/caps/digit coverage, stem,
and tabular gates pass; `e`'s eye is 9px² at 17px against the 8px² floor.
New cubic subdivision/continuity/invalid-chain checks and existing
superellipse/welding/cut regression checks pass. The full selftest passes
default and thin-square, then reproduces the already-tracked heavy-round
`B` failure with the pre-v8 expander; FontBakery retains its existing crash.

Artifacts: [interactive comparison](handoff/curve-review-v8.html),
[shipping-renderer comparison](handoff/curve-comparison-v8.png),
[size ladder](handoff/curve-specimen-v8.png), and
[gate report](handoff/gates-full-v8.json).

## v9: terminal ledges on 2, 4, e — 2026-09-12 (owner detail review)

Owner preferred v8 and supplied crops of three remaining steps:

- **2:** the baseline bar began at x=0.020, while the descending outline
  reached its top at x=0.042. Move the bar's left face and matching clip
  to 0.042, eliminating the 22-unit horizontal ledge.
- **4:** similarly, the crossbar began at 0.020 while the diagonal reached
  its top at 0.063. Align the face and clip at 0.063, removing the 43-unit
  nose without changing the diagonal or counter.
- **e:** the aperture floor at 0.255·XH intersected the rising inner bowl
  above its minimum, leaving a bump before the flat lip. Begin the cut at
  the bowl center and set its floor to the actual inner-bottom expression,
  `XH/2 - (XH/2 + OS - BAR) * CS`, so the lip and bowl meet level.

Only these three outlines change from v8. All advances, vertical metrics,
and coverage remain unchanged. Shipping-renderer review covers
17/20/24/32/48/64/96/120/240px in both polarities. Font gates pass with the
existing FontBakery crash reported as SKIP; `e` retains its 9px² eye at
17px. No expander or stroke-profile changes.

[Comparison](handoff/terminal-review-v9.html) ·
[enlarged image](handoff/terminal-comparison-v9.png) ·
[gate report](handoff/gates-full-v9.json).

## v10: Latin accents and common punctuation — 2026-09-12

Owner requested accented characters (especially `é` for “Exposé”) and the
common punctuation that was falling back to another font in the specimen.
Add 54 precomposed Latin accented letters and 45 punctuation/symbol glyphs:
all printable ASCII, curly quotes, en/em dashes, ellipsis, bullet, currencies,
arrows, mathematical minus, and `¿ ¡`. The binary now maps 169 characters
and contains 170 glyphs including `.notdef`.

Seven original mark skeletons compose onto the approved base letters;
lowercase i loses its dot, marks fit the base width, and cedillas attach to
C/c. Accented forms inherit their bases' exact advances. Punctuation uses
locally reduced stroke scales for small counters and repeated strokes;
`$` and `¢` reuse the existing S/c constructions. `&` has a continuous lower
sweep, while `@` uses nested square bowls and an open lower-right finish.
`£` has a flush foot join; `€` crossbars project beyond the bowl's left edge.

No v9 glyph outline or horizontal metric changes. Line metrics grow to
+980/−210 UPM, retaining the design cap/x heights while enclosing accents.
Construction and scope: [SPEC §12](SPEC.md#12-accent-composition) and
[LLP 0164](../../llp/0164-exciting-build-runbook.plan.md#latin-accents-and-punctuation).
General combining-mark layout and further Latin extensions remain future work.

Verification: complete inventory gates pass; FontBakery still reports its
existing crash as SKIP. The 54 NFC/NFD pairs shape identically through
HarfBuzz. Composite-only builds, i-dot replacement, cedilla attachment,
line clearance, all ASCII mappings, and preservation of all 71 v9 glyphs
pass `coverage_selftest.py`. Independent full TTF and UFO rebuilds are
byte-identical. Shipping-renderer proofs cover 17–240px in both polarities,
using precomposed text for that renderer's current per-codepoint lookup.

[Interactive preview](handoff/coverage-review-v10.html) ·
[specimen](handoff/coverage-specimen-v10.png) ·
[size ladder](handoff/coverage-ladder-v10.png) ·
[gate report](handoff/gates-full-v10.json).

## v11: optical polish and pair spacing — 2026-09-12

Owner asked to implement the suggested aesthetic refinements after v10.
Keep the compact proportions and square bowls; apply local adjustments:

- **K/k:** lighter arms meet inside the stem, reducing the dark center while
  retaining clean, straight terminal cuts.
- **Q:** a thinner, gently curved tail replaces the heavy straight slash.
  Its root remains buried in the bowl, keeping the counter edge uninterrupted.
- **3/5:** continuous cubic bowl centerlines replace the ring/quadrant
  assemblies. Left terminals turn smoothly into the bowls, with aperture
  cuts keeping their inner edges level.
- **a/e/g:** slightly larger counters; e's lower cut follows the new inner
  floor so the approved lip remains level. Accented a/e inherit these edits.
- **Symbols:** a stronger outer stroke on @, more open counters in % and &,
  and smaller curly quotes with closer advances.
- **Spacing:** reduce r's right bearing by 15 UPM. Author 32 kerning rules,
  expanded across accent families into 569 pairs. The main A/V/W/Y/T pairs,
  rounds, quotes, and punctuation receive small optical adjustments.

Exactly 25 outlines change from v10 (15 authored glyphs and 10 accented
derivatives). Only r and the four curly quotes change advance width. All
169 mapped characters, 980/−210 line metrics, and clock widths are retained.
Details: [SPEC §6](SPEC.md#6-spacing-model) and
[LLP 0164](../../llp/0164-exciting-build-runbook.plan.md#optical-polish-and-kerning).

Verification: the complete inventory, contour, counter, stem, tabular, and
provenance gates pass; FontBakery retains its existing crash/SKIP. The new
`polish_selftest.py` confirms exact edit scope, NFC/NFD coverage, actual GPOS
pair values, accent inheritance, every digit/colon pair, composite subset
kerning, and invalid-input rejection. Full TTF/UFO rebuilds are byte-identical.
Shipping-renderer proofs cover 17–240px in both polarities.

At v11, the app's text path did not consume shaping positions. The new
kerning works in browser shaping; the separate static spacing proof uses
HarfBuzz advances to place shipping-rasterizer glyph masks. This pass adds
font kerning, not app runtime shaping support or designer handoff acceptance.

[Interactive comparison](handoff/polish-review-v11.html) ·
[outline comparison](handoff/polish-comparison-v11.png) ·
[spacing comparison](handoff/kerning-comparison-v11.png) ·
[gate report](handoff/gates-full-v11.json).

## v12: legibility, extensions, and runtime shaping — 2026-09-12

Owner asked to implement all remaining recommendations. Preserve the heavy,
compact style and the approved v11 curves while making these changes:

- **I/l distinction:** add restrained horizontal bars to capital I. The four
  accented capital I forms inherit the bars and wider advance. Lowercase l
  and digit 1 retain their approved drawings.
- **m/w density:** widen m from 0.82 to 0.86 em and w from 0.88 to 0.90 em.
  The shoulders of m use continuous cubic centerlines with matched stroke widths;
  w's thinner inner diagonals meet the baseline without small return notches.
- **Coverage:** add original skeletons for `Æ æ Œ œ Ø ø ß ° × ÷ © ® ™ « »`.
  Joined letters share stems; small symbols use lighter strokes and lettering
  scaled from Exciting's own forms. No third-party font data enters the font.
- **Spacing:** extend the 32 authored rules to the new exposed letter edges,
  giving 633 pairs (64 more than v11). Ligatures are asymmetric: VÆ takes
  A's left-side adjustment, while ÆV does not inherit A's right diagonal.
- **Runtime:** Rustybuzz now provides glyph IDs, advances, and offsets to the
  existing CPU scan converter. The real-text app compositor and font harness
  share this path. Kerning and supported decomposed accents therefore work
  through the app renderer; Exposure Sans remains its embedded UI face.

Exactly seven existing outlines and advances change: I, its four accents,
m, and w. Coverage grows from 169 to 184 mapped characters (185 TTF glyphs
including .notdef). Vertical metrics remain 980/−210 UPM and all clock pairs
remain stable. The former v11 renderer limitation is superseded by the
[interim shaping contract](../../llp/0006-fonts-and-text-rendering.rfc.md#interim-cpu-text-shaping).
The designer handoff is still pending.

Verification: default build, all inventory/geometry/counter/stem/tabular/
provenance gates, the exact seven-glyph scope, 54 NFC/NFD pairs, independent
extension subsets, and all 121 digit/colon pairs pass. Repeat TTF bytes and
UFO trees match. The shipping renderer is checked at 17/20/24/32/48/64/96px
plus 120/240px, both polarities. All workspace Rust tests pass, including
actual compositor kerning, mark offsets, replacement handling, and unchanged
5x7 fixture output. FontBakery retains its existing crash, reported as SKIP.

[Interactive comparison](handoff/finish-review-v12.html) ·
[outline comparison](handoff/finish-comparison-v12.png) ·
[runtime kerning](handoff/runtime-kerning-v12.png) ·
[extension ladder](handoff/extensions-specimen-v12.png) ·
[gate report](handoff/gates-full-v12.json).

## v13: two-story a, letter-weight marks, footed 1, Q tail, kerning depth, display tracking — 2026-09-12

Owner asked for a new version carrying every change from the v12 assessment,
with v12 preserved (`handoff/Exciting-Regular-v12.ttf` and the v12 skeletons
in git history). Global knobs, advances, clock widths, and coverage are
unchanged. Exactly 57 outlines differ from v12: `a`, `1`, `Q`, and the 54
accented letters.

- **a — two-story.** v12's `a` shared `o`'s bounding box and differed from
  it in 2 of 66 inked pixels at 17px (3% of their union), so `an`/`on` was a
  guess at the floor size. The v2 "two-story clogs at this weight" call was
  drawn from a full-height ring with a bar (it read as `e`); a low-bowl `a`
  was never tried. New construction: full stem; a hood drawn as one cubic
  centerline at 0.74 stroke from mid-stem over a flat crest (clipped at XH,
  the arch idiom) to a blunt terminal at 0.745·XH; a bowl ring centered left
  of the stem so its right wall hides inside the stem, with 0.70·BAR top and
  bottom walls, a 0.85·SW left wall, and its top at 0.661·XH. A superellipse
  hood corner was tried first and rejected by the expander: a 0.095 em rise
  turns tighter than the stroke's half-width and the inner offset folds.
  Enclosed bowl measures 12px² at 17px (floor 8); a/o ink difference at 17px
  goes 3% → 23%. Advance unchanged (0.681 em); the six accented `a`s inherit.
- **Marks at letter weight.** Acute/grave 0.85·DIAG (was 0.48), 0.165 em
  tall; circumflex 0.75 (was 0.42) with a lower apex so its height stays
  0.18 em; dieresis dots 0.12 em squircles (was 0.095); ring 0.19 em with
  0.057 walls (was 0.175/0.0475); tilde 0.70 (was 0.38), flatter and 0.46 em
  wide so its blunt ends stay inside the mark body; cedilla one cubic hook at
  0.50 (was 0.35) that starts inside the letter's bottom wall — the old
  neck-plus-hook join left a nub that failed the composed `ç`. Accent gap
  unchanged. Line ascender 980 → 970 (the acute/grave got shorter, not
  taller); descender stays −210.
- **1 — footed.** Baseline bar from 0.15·W to 0.93·W at full BAR. Ink now
  spans its tabular cell (21…558 of 600 body units) instead of sitting left
  (21…409), so `12:34` and `11:11` no longer open a hole after every `1`. It
  is also Chicago's `1`, and a second cue against `l` and barred `I`.
  Advance and all 121 digit/colon pair widths unchanged.
- **Q — full-weight tail.** Stroke scale 0.70 → 0.95 (the diagonal ratio);
  root lowered 0.015 so the tail's upper edge stays under the counter floor.
  Lowest point −0.164 em (was −0.144). Presence from mass, per the brief.
- **Kerning depth.** Ten new rules (42 total): `y v w` before period/comma;
  `r` before `v w y`; `P` before `A`; round caps against `A V W Y` in both
  orders; round lowercase against `v w y` in both orders; `L` before quotes.
  633 → 1129 pairs after accent and ligature expansion. Digits and colon
  still receive none.
- **Weight class.** usWeightClass 700 → 900: a 0.17 em stroke is a Black and
  CSS/system matching should say so. Style name stays Regular (only cut).
- **Display tracking.** `display_tracking_em` in the shared renderer: 0
  through 24px, linear to −0.03 em at 64px, flat above. Sidebearing 1.15 was
  frozen by the 17px counter test and applied at every size; at 96px the
  n–n gap measured 0.81 stroke widths against Chicago's roughly 0.5. The
  harness applies it with `--tracking display`; the app applies it once
  Exciting is selected at a use site (LLP 0006). The rule is recorded in
  `build-config.json` (`display_tracking_em`) for proofs and docs; the Rust
  function is the runtime source of truth.
- **Squareness probe — no change.** A 2.8 build of the same skeletons is
  nearly indistinguishable from 3.2 at 48–120px
  ([probe](handoff/squareness-probe-v13.png)); 2.4 no longer builds (`P`).
  The Eurostile read comes from proportion, flat terminals, and (formerly)
  the single-story `a`, not from this knob. Left frozen; owner's call.
- **Not done:** the bitmap strike (LLP 0159). Prototype after the owner has
  looked at the new `a`.

Verification: `legibility_selftest.py` (exact 57-outline scope, zero advance
changes, a/o ink difference with a 15% floor, foot/tail/mark bounds, real
GPOS values for the new pairs, all 121 clock pairs, accented-`a` subset
build) passes. Provenance, coverage, contour integrity, stem consistency,
and tabular stability gates pass; TTF and UFO rebuild byte-for-byte; 29
Rust tests including the tracking ramp pass; shipping-renderer sheets cover
17–160px in both polarities. **One hard gate fails and is pre-existing:**
`counter_area_floor` reads `e` at 6px² at 17px. The `e` is byte-identical
to v12, and the untouched v12 binary measures the same 6px² under today's
renderer (its committed report said 9px²) because 5c5ff7f moved text to
fractional device positions after the v12 gate run. Tracked in
`issues/20260912-exciting-counter-gate-e-eye-under-fractional-positioning.md`;
the `e` was left alone because its bar is owner-tuned and the fix belongs
first to the gate's phase calibration.

[Interactive comparison](handoff/legibility-review-v13.html) ·
[outline comparison](handoff/legibility-comparison-v13.png) ·
[size ladder](handoff/legibility-specimen-v13.png) ·
[tracking](handoff/tracking-comparison-v13.png) ·
[squareness probe](handoff/squareness-probe-v13.png) ·
[gate report](handoff/gates-full-v13.json).


## v14: open counters, two-story æ, and curve finish — 2026-09-13

Owner asked to implement the three recommendations from the v13 assessment:
open e at the 17px floor, bring æ into line with the two-story a, and refine
s/S/g. v13 is preserved alongside v14. Frozen global knobs, all advances,
1129 kerning pairs, tabular clock widths, coverage, and line metrics remain
unchanged. Exactly eleven outlines change, including inherited forms.

- **e:** inner x/y radii gain 10/28 UPM (the additive terms go from 6/6
  to 16/34 UPM). The bar remains at 0.70 scale in its approved position.
  The lower cut tracks the new inner bowl floor, retaining the flat lip.
  The outer bowl is unchanged; four accented e forms and the e halves of
  æ/œ receive the same correction.
- **æ:** the current two-story a hood and low bowl fit the old 0.55 em
  left half, meeting e on one shared upright. Limit a's top cut to that
  upright to retain e's overshoot. The advance stays 1022 UPM; the new
  left bound rounds 51 → 52 UPM. FreeType's 17px æ/œ ink difference goes
  from 6% to 15%, with a 12% regression floor.
- **s/S/$:** outer quarter-cubic handles go 0.62 → 0.72 of their spans.
  This squares the extrema while retaining the continuous waist and
  stroke weights. The authored dollar sweep inherits capital S.
- **g:** the hook becomes one cubic with 0.76-span handles and 0.82 stroke
  scale (was 0.85). Its gentler turn and lighter stroke open the wedge
  beneath the unchanged bowl; the outside terminal extent is retained.
  Reviewed against both v13 and a simpler 0.80-scale superellipse probe.

The renderer harness accepts fractional x/y origins, applied to outlines
before scan conversion. The counter gate samples all 16 quarter-pixel
phase combinations and admits on the minimum dark-polarity area; light
remains advisory and separately reported. The **8px² threshold is not
lowered**. e goes from a 6px² minimum in v13 to 8px² in v14, in both
polarities; o stays at 18px². A denser 64-position e probe also retains
8px². This closes the fractional-positioning issue from 2026-09-12.
Old binaries lacking the explicit origin-offset capability fail the gate.

Verification: the full font gates pass except the existing FontBakery
crash/SKIP. `optical_selftest.py` passes: exact eleven-outline scope,
unchanged advances/GPOS/coverage/line metrics, 54 NFC/NFD accent pairs,
independent subsets, æ/œ distinction, both-polarity phase minima, and
all 121 digit/colon pairs. TTF and UFO rebuild byte-for-byte. The phase
regressions check negative-control v13, the inclusive 8px² threshold,
a single failing phase, and stale-binary rejection. Default-origin
rendering matches 24 captured pre-change specimens byte-for-byte.
Shipping-renderer sheets cover 17–240px in both polarities; the HTML
comparison embeds v13/v14 and applies identical tracking to both.
The designer handoff remains pending.

[Interactive comparison](handoff/optical-review-v14.html) ·
[outline comparison](handoff/optical-comparison-v14.png) ·
[size ladder](handoff/optical-specimen-v14.png) ·
[full specimen](handoff/optical-grid-v14.png) ·
[gate report](handoff/gates-full-v14.json).


## v15: triangular and stacked counters — 2026-09-14

Owner asked for the A/4 openings to be less pinched, B/8 to have better
balanced counters, and the phase gate to inspect both stacked openings.
v14 is preserved. Global knobs, exterior geometry, bearings, advances,
kerning, coverage and line metrics remain unchanged.

A and 4 receive larger triangular cuts confined to their interiors. B's
counters are opened with rectangles adjoining superellipses, keeping square
left edges and curved right edges. Thinning only B's middle stroke left
visible notches at the joins; the interior cuts avoid them. The new cut
primitive uses the existing counter curve profile and expression vocabulary.
8 retains its two outside rings and gains 10 UPM of inner radius horizontally
and 25 UPM vertically. Exactly ten glyph outlines change: A, its six accents,
B, four and eight. The independent Æ construction is unchanged.

| 17px minimum, quarter-pixel origins | v14 | v15 | Floor |
|---|---:|---:|---:|
| A | 2 | 4 | 4 |
| B upper/lower | 3/7 | 8/8 | 6 each |
| 4 | 2 | 4 | 4 |
| 8 upper/lower | 6/4 | 9/8 | 6 each |
| e | 8 | 8 | 8 |
| o | 18 | 18 | 8 |

Areas are px² and match in both polarities. The denser 64-position probe
retains these minima except o, which drops to 15px² and still passes. The
new shape-specific regression floors account for triangular and half-height
bowls; the original e/o floor is unchanged. The gate requires exactly two
components for B/8, identifies them spatially as upper/lower and checks
each separately. Missing, merged, extra or displaced counters fail even if
the largest remaining component has ample area. Light polarity is still
advisory; dark admits. Frozen v14 fails exactly the four new glyph checks.

`counter_refinement_selftest.py` verifies ten changed interiors, geometrically
identical exteriors, all bearings/advances, GPOS, coverage, line metrics,
54 NFC/NFD accent pairs, subset builds and all 121 clock pairs.
`stacked_counter_selftest.py` exercises inclusive area and luminance limits,
spatial identity, single-phase defects and light-only advisory failures.
Historical phase/optical checks retain their version-specific contracts.
Cut geometry and provenance vocabulary checks pass. The broad construction
selftest still fails at the pre-existing heavy-round B fixture, after its
default and thin-square passes; FontBakery's existing crash remains SKIP.
Neither is represented as a pass.

The v14/v15 comparison, full alphabet and 17–240px ladders use the shipping
renderer in both polarities. Alert and clock layouts put Exciting beside
the embedded Exposure Sans, with the actual app tracking rule. They support
judging the change in context; app integration and designer handoff remain
separate. The interactive HTML embeds both Exciting versions and applies
the same spacing controls to them.

[Interactive comparison](handoff/counter-review-v15.html) ·
[outline comparison](handoff/counter-comparison-v15.png) ·
[size ladder](handoff/counter-specimen-v15.png) ·
[alert and clock proofs](handoff/counter-context-v15.png) ·
[full specimen](handoff/counter-grid-v15.png) ·
[gate report](handoff/gates-full-v15.json).


## v16: spacing, punctuation, colour and coverage — 2026-09-29

Owner asked for a new version carrying every change from the 2026-09-29
whole-font review (as a set, in common words and sentences, glyph by glyph,
beside Exposure Sans, and against LLP 0159), keeping v15. Owner decisions:
**Exposure Sans Original 08 is the partner**, the ascender may rise to 0.80,
and the review's own preferences govern the rest. v15 is preserved as
`handoff/Exciting-Regular-v15.ttf`. The frozen tournament knobs are
unchanged.

**Partner and naming.** `em_scale.cap_height_target = 0.71` multiplies every
em value (outlines, advances, bearings, metrics, kerning) by 0.71/0.7275 =
0.976 at the unit boundary, so caps land on Original 08's 710 with every
proportion intact (x-height 576, stem 166, ascender 781 in font units). The
font is now **Exciting Black** (nameID 1 `Exciting Black`, 16/17
`Exciting`/`Black`, weight 900), `Version 0.160`, with a 93-unit underline.
Every earlier build said `Version 0.1.0`.

**Spacing.** Bearings were measured from each skeleton's declared body, and
nothing checked that the ink reached it: `j` hid 80 units, `f`/`k` 46, `J` 30,
`K` 27, `A` 24 a side. `f` becomes open on both sides with its body trimmed to
the ink (advance 598 → 483); `j` is spaced by its stem through the new
`spacing.left_edge`, so it matches `i` (301) and its foot hangs to −79; `k`/`K`
measure from their arms (right bearings 28); `A` loses 24 a side without a new
leg angle; `t` becomes open on its crossbar side; `J` is U's right half.
Kerning adds `k/K` before rounds, `f` before period/comma, `A` before `v w y`,
`FA`, `L` before `v w y`, `R` before `V W Y`, deeper `r` before rounds, and
clearance for `j` after `g j q`, fences, comma, semicolon and `Q`
(1129 → 3,922 pairs). Every ASCII letter/figure/punctuation pair clears
(minimum ink gap 16 units, `Qj`).

**Punctuation.** One dot (radius SW/2 × 1.04) for `. , : ; … ! ? ¡ ¿ ·`; `i`/`j`
dots become stem-wide. The default colon now sits on the baseline and the
x-height; a generated `calt` substitutes `colon.clock` (centred on the caps,
slightly larger dots) between figures, so `9:41` and `Note:` are both right
with no runtime feature request. `¡ ¿` hang below the baseline with their dots
at the x-height (v15's `¡` read as `i`). Hyphen, en and em dash share one
weight (0.82 BAR) and axis (0.52 XH), with `.case` forms between capitals or
figures chosen by the same `calt`. The maths signs share an axis (0.45 CAP),
a weight and one advance; `( [ {` share −0.15…ASC. Added `· ‹ › ‚ „ ±` and the
thin, narrow no-break, figure and hair spaces (CLDR puts U+202F before AM/PM).

**Colour.** `%` rings carry figure weight (walls 64 → 101) and separate from
a heavier diagonal (v15 merged nothing; a first v16 draft touched, caught by
FontBakery's contour count); `© ®` rings 60 → 93, `°` and `#` heavier. `e`
crest 117 → 129 and bar 111 → 123, `a` hood and bowl walls to ~133, `B` walls
136/137/136, `8` 138/160/139 (all in the scaled em).

**Construction.** `M`'s vertex stands on the baseline without ears; `Q` has a
straight full-weight tail at `R`'s leg angle, spaced from the bowl so it
hangs past the advance; `Æ` finally has a counter (v12–v15 were solid: the
diagonal and E stem never parted above the crossbar); `&` overshoots the
baseline; `3` tops at the round height and `3/5` bottoms overshoot fully; `Z`
loses its spurs; `4` and `7` fill the tabular cell like `0` (“9:41” is even);
`J j t` turn with an inside radius; `W`'s inner strokes are lighter with a
0.92 CAP apex; `a`'s hood turns into its terminal without the inner step.

**Coverage.** A parallel lane added all of Latin Extended-A (111 compositions through seven new original marks: macron, breve, dot above, double acute, caron, ogonek, comma below), with a side caron for d, l, t and L, Latvian comma-below forms, a turned comma for g, and 27 drawn letters (barred, stroked and joined forms, eng, dotless i, kra, long s, IJ/ij, eth, thorn, ordinals, micro, section, paragraph), plus Romanian S/T with comma below: 332 mapped characters and 337 glyphs (v15: 184 and 185). Derived letters extend their bases, so the v16 base redraws reach them; `pad` lets a derived letter carry ink past its base's body.

**The 17px floor.** The review asked what "17px" means. Decided with the owner's
"bias toward the changes you like": it is 17 **logical** pixels (~51 device
pixels on the phones). The counter gate keeps rendering 17 device pixels, the
1x worst case, but admits on the shipping configuration: vertical fitting on
below 24 ppem (`gates.py --counter-fit vertical`, LLP 0006). Floors are
unchanged. Fitted, v16 measures e 11, o 18, A 6, B 10/10, 4 8, 8 9/8 px²; the
unfitted advisory stays in the report (e 7, one under the old floor).
Display tracking is keyed to the logical size (`display_tracking_em
(logical_size_px)`, harness `device_scale`), like Sans's optical size.

**Tooling.** The pipeline gained `em_scale`, reference edges, `extends`,
`kerning_inherit`, generated contextual alternates and authored spaces (all
opt-in; v15's sources still rebuild v15 byte for byte). FontBakery never
crashed: it finished with only the exempted version FAIL, and the gate read
its non-zero exit as a crash. It now passes with 0 WARN on v16 (the contour
warnings were `%` and the counterless `Æ`; the math-width warning is fixed).

Verification: `v16_selftest.py` (metadata and metrics, spacing, dot system,
colons, inverted marks, dash/maths/fence systems, repairs, calt forms, all
1,440 clocks one width, kerning families, no ASCII collisions, NFC/NFD
compositions, fitted counters), the full gates, and reproducible rebuilds.

[Interactive review](handoff/review-v16.html) ·
[comparison](handoff/review-comparison-v16.png) ·
[size ladder](handoff/review-specimen-v16.png) ·
[alert, clock and recovery with Original 08](handoff/review-context-v16.png) ·
[3x](handoff/review-context-3x-v16.png) ·
[full specimen](handoff/review-grid-v16.png) ·
[gate report](handoff/gates-full-v16.json).


## V17 optical finish and portable Latin — 2026-09-29

The owner requested the whole-font review's changes as a new version, with
v16 preserved. V17 keeps all frozen knobs, cap 710/x-height 576, weight 900,
and clock figures. Its local changes replace n/m/h/r's clipped shoulders,
open a/e/æ/œ, balance S/s, smooth g and K/k/R/G joins, and refine f/t/&/@.
The section sign is rebuilt around an oblique central eye with tangent tail
joins. `$` and `ħ` now inherit S and h. Inspected M/W/w/X/x stay as drawn.

The j hook is shortened 0.035 design em at its free end while its stem and
advance stay fixed. Authored kerning is retained; a geometric clearance pass
adds only the positive correction necessary to reserve 50 units for the worst
pairs, including generated case forms. Thirty units are the maximum tracking
allowance. The compiled-font threshold is 48 native / 18 tracked units to
allow quadratic rounding. Arbitrary positioned mark stacks are outside this
advancing-pair guarantee and receive separate shaping and visual tests.

New versioned circumflex/caron skeletons have open notches; breves use a
curved cup. Optical mark placement handles narrow bases, capitals and tall
ascenders. Fourteen combining codepoints plus mark variants, GDEF, `mark`,
`mkmk`, dot removal and explicit `case` make this work outside precomposed
Latin. Ordinary line metrics enclose encoded outlines; extra stacks require
extra height. Tracking follows clusters. Whole-string font selection checks
shaped coverage and the 17 logical pixel floor.

[Comparison](handoff/review-v17.html) · [native drawing proof](handoff/review-comparison-v17.png) ·
[gates](handoff/gates-full-v17.json) · [validation](handoff/validation-v17.json) ·
[rebuild instructions](handoff/REBUILD-v17.md).
V16's font and complete sources are preserved with SHA-256 manifests.
The frozen tournament decisions remain; designer handoff, owner preference,
physical-device review and native-language review are not claimed by this pass.


## v18: weight, construction, capital spacing and context, Latin-1 — 2026-09-29

The owner asked for every change from a third whole-font review of v17 (as a
set, in common words and sentences, glyph by glyph, beside Exposure Sans and
against LLP 0159), with v17 preserved. The frozen tournament knobs, the Black
weight, 710/576 cap and x-heights, the tabular clock and the accent system are
unchanged. `Version 0.180`.

**Weight.** Arrow shafts were 93 units against 166-unit stems, lighter than
Exposure Sans Bold's own arrows (98). They are now 0.82·BAR (127, the dash
weight) with heads at 0.8·DIAG; `↑ ↓` widen to 0.58 em to hold the heavier
heads and their tips keep an 18-unit overshoot. `%` walls were 101 against the
figures' 160: v18 solves ring size, counter and diagonal slope together for
~117-unit walls and a 120-unit diagonal with 31 units between each ring and the
diagonal (v17 had 26). Its counters are squatter and the sign is 49 units wider.
`↔` and `‰` are new from the same geometry.

**A and Æ.** The flat apex was 256 units against `V`'s 164-unit vertex, and the
v15 counter cut shaved the crossbar to 119 against `H`'s 154. The apex offset
drops from 0.30 to 0.18·DIAG with the body widened 0.616 → 0.64 em, so the flat
narrows to 220 and the counter keeps its v17 shape; the crossbar moves to
0.345 CAP and shows about 145 units under the unchanged cut. Raising the cut to
follow the bar left stepped notches at the counter's base and cost the 17px
minimum (6 → 4px²), so the cut stays on v17's line. `Æ`'s A crossbar (0.38 CAP)
and E middle arm (0.52 CAP) now share 0.49 CAP: at 0.52 the triangle is a
sliver, at 0.45 the E's lower counter is.

**Constructions.** `ð` was an `o` with a straight stroke grafted onto its
shoulder; its ascender is now one cubic that rises from the bowl's right wall
and leans left, crossed at 0.67 em. `@` was a ring with a cut, which left a stub
of ring below the `a` join; it is now one spiral centerline (0.75 handles for
the family's squareness) from the `a` stem through a U turn into the ring, with
a single exit at the bottom. The `8`'s lower counter was 286×129 under a
214×167 upper; v18's upper bowl widens to 0.45·W and the counters are
0.162/0.1595 em tall with a 0.150 waist (the weight of `o`'s horizontals). An
equal-height first attempt dropped the upper 17px counter to its 6px² floor;
the final split measures 9/12 (v17 9/8). `i j ij` tittles become filled
superellipses in the same box, like every other dot. `r`'s shoulder centerline
no longer dips at its end (the underside dropped ~30 units into the cut). `ª` is
the two-story `a` at half size (components). `£`'s lower stem goes straight into
its base, which now reaches past the stem (two sweep variants kept the kink).
`~` is one wave on the maths axis with vertical cuts.

Tried and left: three `ß` tongue variants were not better than v17's; `§` keeps
v17's new drawing; larger arrowheads overpowered the shafts; the `s S` aperture
tangent breaks and the `v V` vertex chamfers need a designer's hand.

**Capital spacing.** Straight capitals carried lowercase sidebearings (`H` 67
= `n` 67) around a counter 47% wider: `HH` measured 136 against `OO` 156 while
`nn` 149 matched `oo` 147. `capital_room` adds 0.014 / 0.007 / 0.004 / 0.005 em
(flat / round / diagonal / open) to uppercase letters. Between capital words a
text space was about one `H` counter after display tracking; `space.case`
(+0.08 em) is chosen by `calt` there, and after a capital colon or around a
capital middle dot.

**Kerning.** Measured facing gaps were solved to targets rather than guessed.
The wider `A` and capital room had opened `AV` to 239: `AV VA AW WA AY YA` now
sit at 159–160 (`HH` 162), `AT TA` 150, `LT LV LW LY` 150, `Yo Ye Ya` 129–137,
`Vo Wo Yu` ~130. Periods and commas tuck under `T P F V W Y` (v17 left them
53–80 units past the arm or bowl), `r. y. v. w. f.` tighten to −0.08 em, and
`L’ L” L' L"` set the quote about 150 units from the stem instead of 340
(French "L’appareil"). Spacing safety restores clearance where `Ľ Ł` inherit
that pair.

**Coverage and context.** U+2011 was missing, so "Wi‑Fi" written with it fell
back to Sans as a whole string: U+2010/U+2011 now map to the hyphen and U+2015
to the em dash (`extra_codepoints`), with a figure dash (U+2012) at figure
width on the capital axis. Latin-1 is complete except the soft hyphen, which
stays unmapped deliberately. `¹ ² ³ ¼ ½ ¾` come from the figures through
`components`, `¨ ´ ¯ ¸` match the spacing grave, and `¬ ¦ ¤ ‰ ↔ ȷ` are new.
The runtime shapes with default features, so `case` forms never appeared:
`calt` now raises the colon after two capitals or figures, `¡ ¿` before an
all-caps word ("¡Hola!" keeps its hanging mark), and the middle dot between
capitals. Fences and guillemets stay explicit-only, since a one-sided context
could raise one parenthesis of a pair.

Verification: `v18_selftest.py` asserts each change by measurement on the
compiled font, v17's preserved hash, all 130,838 advancing pairs (≥ 49.7 units
native, 19.7 after −0.03em), all 1,440 clocks at 3230 units, 165 NFC/NFD
compositions, marks, and fitted counters at or above v17's (o 18, e 11, A 6,
B 10/10, 4 8, 8 9/12). All hard gates pass; FontBakery matches v17. Proofs pair
with Exposure Sans Original 10, whose 710 caps and 535 x-height equal
Original 08's.

[Comparison](handoff/review-v18.html) · [native drawing proof](handoff/review-comparison-v18.png) ·
[gates](handoff/gates-full-v18.json) · [validation](handoff/validation-v18.json) ·
[rebuild instructions](handoff/REBUILD-v18.md).

## v18 bitmap strike: 12, 18 and 24 ppem for boot and recovery — 2026-09-29

**Owner request.** After v18 the owner asked what the bitmap strike was and
then to build it: "I'd like to see how it looks pixelated." LLP 0159 § The
bitmap strike proposes an embedded `EBDT`/`EBLC` strike, hand-tuned on the
grid, for the screens whose pixel size we control (boot, fastboot, recovery),
as the one form of homage to Chicago that is faithful in method rather than in
silhouette. This is a prototype beside the outline font, which is unchanged.

**Method.** `scripts/fonts/exciting/strike.py` draws the strikes from the
skeletons on the pixel grid rather than thresholding rasterized outlines. The
zones are whole rows from the frozen proportions (12 ppem: x-height 7, caps 9,
ascender 10, descender −3, stems and bars 2 px; 18: 10/13/14/−4, 3 px; 24:
14/17/19/−5, 4 px). A piecewise-linear warp maps design y to rows with the
0.012 em overshoot folded onto the zone lines, so `O` and `H` share a top row.
Each stroke is stamped with a pen of whole-pixel width along its centerline:
one horizontal run per row on a steep segment (a diagonal is one step per row,
as a bitmap designer draws it) and one vertical run per column on a shallow one;
full-weight stems and bars take the zone widths exactly. A free end fills its
last row or column only when it covers half of it. Two rules protect the zones:
where the folded overshoot leaves a diagonal's last samples level on the cap or
baseline, the end steers by the tangent over a whole pixel, so `Y`'s arms and
`R`'s leg no longer leak a row past the line; and a level run whose design edge
only overshoots a zone line is clamped inside it (the tops of `2 3 6 ? ↑`).
Rings become integer boxes whose walls snap to the zone stem and bar and never
close the counter below a pixel; polygon cuts erase at 35 % coverage. Lone
pixels are dropped, and every glyph keeps a pixel of air on its right, widening
the advance where the pen needed it.

**Hand drawing.** Where the pen cannot judge — diagonal junctions, the
two-story `a`, the `8`'s two counters, `& $ ~`, thin fences — the glyph is
redrawn as text art in `fonts/exciting/strike/overrides-{ppem}.txt` and
replaces the drawn one: 38 glyphs at 12 ppem (`A V W X Y M N K R k v w x y a e
s g j 2 5 6 8 9 ? & $ % × ~ ( ) { } / \ ↑ ↓`), 19 at 18 (`a 8 & S $ Y y R ~ *
× / \ ( ) { } ↑ ↓`) and 15 at 24 (`8 & S $ Y R ~ / \ ( ) { } ↑ ↓`). The pen's
own output for every glyph is dumped in the same format (`drawn-{ppem}.txt`),
so a designer edits pixels, not code.

**Coverage.** Printable ASCII, `’ ‘ “ ” – — … · → ← ↑ ↓ ° ¡ ¿ ×`, and every
glyph the default `calt` can substitute — `colon.clock` and
`hyphen/endash/emdash.case` from their skeletons; `colon.case`,
`periodcentered.case`, `exclamdown.case`, `questiondown.case` and `space.case`
derived in pixels as the feature stage derives them in outlines — 120 glyphs
per strike, so a shaped line never mixes bitmaps and outlines.

**Deliverables.** `fonts/exciting/handoff/strike/Exciting-Black-v18-bitmap.ttf`
(v18 with `EBDT`/`EBLC`; every other table byte-identical, so it keeps the
outline font's names and must be loaded by file), `strike-{ppem}.json` (rows,
advance, bearings), `strike-atlas-{ppem}.png/.json` (1-bit sprite sheets with a
shared baseline for the bootloader, which has no font stack), and the proofs:
magnified grids, 4× lines, two 1260 × 2800 screens with strikes at 4 device px
per strike px, the strike beside the antialiased outline and a naive upscale,
and the native-size strip, gathered in `strike-proof.html`.

**Verification.** `strike_selftest.py`: FreeType serves 342 one-bit bitmaps at
12/18/24 ppem equal to the JSON in rows, bearings and advance, and outlines at
13/19/25; flat capitals and figures span baseline to cap, x-height letters
baseline to x-height, descenders reach the descender row; nothing rises above
the ascender row, carries dust or lacks air on the right; every `calt`
alternate is present; the outline tables are unchanged.

**Decisions.** Three sizes rather than LLP 0159's "one or two": at 4 device
px per strike px on the 1260-wide Nothing panel they make a 96 px title, a
72 px body and a 48 px caption. The strike has no kerning; text is shaped with
the outline's default features and advanced by whole pixels. Sizes should be
confirmed from the real boot and recovery layouts.

**Left open.** An owner or designer pass over the three grids (the pen's
glyphs are correct but not all considered: `K k y @` at 18 and 24 could be
tighter), the final sizes, and integration into the boot and recovery renderer.
The prototype ticket is closed; the grids join the designer checkpoint
(issues/20260929-exciting-designer-finish.md).

[Proof page](handoff/strike/strike-proof.html) · [bitmap font](handoff/strike/Exciting-Black-v18-bitmap.ttf) ·
[grids 12](handoff/strike/strike-grid-12.png) · [18](handoff/strike/strike-grid-18.png) · [24](handoff/strike/strike-grid-24.png) ·
[screens](handoff/strike/strike-screen-recovery.png) · [comparison](handoff/strike/strike-compare.png).
