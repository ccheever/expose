# LLP 0164: Exciting Build Runbook

**Type:** Plan
**Status:** Draft
**Systems:** Typography, Build Tooling
**Author:** Charlie Cheever / Claude
**Date:** 2026-08-12
**Revised:** 2026-09-29
**Related:** LLP 0006, LLP 0016, LLP 0092, LLP 0096, LLP 0158, LLP 0159, LLP 0160

## Provenance

**Exciting is original drawing.** It is inspired by Susan Kare's Chicago and
derived from nothing — no Chicago outlines, no Charcoal, no ChicagoFLF, no
autotraced screenshots, no "temporary" derived starting point. It carries **no
derivation claim** and must not acquire one by accident. Per
[LLP 0158](./0158-derived-typeface-attribution.principle.md), inspiration is a
different and lesser claim than derivation, and the distinction is stated
wherever Exciting is described.

The design brief is [LLP 0159](./0159-exciting-display-typeface.rfc.md); the
evaluation method is [LLP 0160](./0160-parametric-type-design-and-tournament-evaluation.plan.md);
this document is the process.

## Summary

**Method: hybrid — parametric construction first, designer refinement second.**

Stage 1 builds a complete Latin alphabet by skeleton-and-stroke construction,
using LLP 0160's knob layer and tournament to converge the global parameters.
Stage 2 hands that alphabet to Nico or a type designer for the refinement pass.
Stage 3 is production.

The reason for this order: parametric construction is unusually well suited to
Exciting specifically — heavy, near-monolinear, geometric faces are what
skeleton-and-stroke does well, and it falls apart on subtle text faces. It gets a
complete, consistent, judgeable alphabet on screen fast. What it cannot do is the
last 20%: the optical corrections that make heavy type breathe, the curve quality
that separates competent from good, and the handful of glyphs that carry the
face's character. That is what the designer stage is for, and pretending
otherwise is the main way this project produces something mediocre.

## Relationship to LLP 0160

LLP 0160 is the parent. This document borrows its machinery and adds only what
an original display face needs that a derived text face does not.

| From LLP 0160 | Status here |
|---|---|
| Blinded pairwise judging, never absolute ratings | Reused unchanged |
| Both presentation orders shown; disagreement measures position bias | Reused unchanged |
| Bradley-Terry aggregation | Reused unchanged |
| Models judge every round; owner reviews at checkpoints | Reused unchanged |
| Hard gates run *before* anything consumes judgment | Reused, with a different gate set — see Part 4 |
| Render through the **shipping** rasterizer | Reused, at a different size ladder (display sizes) |
| Calibrate the tournament before it decides anything | Reused unchanged |
| Coordinate ascent over knobs, decisions recorded | Reused unchanged |
| "Do not generate. Optimize." | **Reused, but the substrate differs** — see below |
| Anchor against the upstream we derive from | **Does not transfer.** There is no upstream — see Part 5 |

### The substrate differs

For Exposure Sans, "optimize, don't generate" means transforming Inter's
existing outlines. Here there are no existing outlines, so the parametric layer
generates them — but from a **skeleton the parameters define**, not from a model
emitting Bézier control points. LLP 0160's central objection still holds and is
still what shapes the method: a typeface is a system of repeated parts, and
anything that draws each glyph independently produces a set of letters rather
than a font. Skeleton-and-stroke construction guarantees the systemic property
by construction — every stem is the same width because one parameter sets them
all.

## Part 1 — Layout

```
fonts/exciting/
  skeletons/<glyph>.json          # stroke skeletons, the authored source
  config/build-config.json        # global parameters, size ladder, inventory
  candidates/<id>.json            # knob specs
  build/                          # generated UFO + binaries (gitignored)
  harness/<id>/                   # rendered grids (gitignored)
  tournament/round-NN/            # ballots and results
  decisions.md                    # frozen-knob log
  handoff/                        # Stage 2 package
  README.md                       # leads with the no-derivation statement

scripts/fonts/exciting/
  expand.py                       # skeleton + profile -> UFO contours
  build_exciting.py               # UFO -> variable/static binaries
  gates.py                        # the Exciting gate set
  provenance.py                   # asserts no third-party font data in inputs
```

## Part 2 — Stage 1: parametric construction

### 2.1 The skeleton format

One JSON file per glyph. A skeleton is a set of strokes in em-normalized
coordinates, each carrying enough structure for the expander to know how to
treat it:

```json
{
  "glyph": "n",
  "strokes": [
    {"kind": "stem", "path": [[0.10, 0.00], [0.10, 0.58]]},
    {"kind": "shoulder", "path": [[0.10, 0.44], [0.30, 0.60], [0.50, 0.44]],
     "curve": "superellipse"},
    {"kind": "stem", "path": [[0.50, 0.00], [0.50, 0.44]]}
  ],
  "terminals": {"cut": "horizontal"}
}
```

`kind` matters: stems, bars, shoulders, bowls, and diagonals each get different
width treatment and different optical correction. A skeleton that says only
"here is a line" throws away the information the expander needs.

### 2.2 The stroke profile and expansion

`expand.py` turns skeletons into filled contours: offset each stroke by the
profile width, cap the terminals, then boolean-union the result into a single
outline per glyph.

**Expansion is the hard engineering in this project, and it is worth saying so
plainly.** Offsetting a Bézier is not exactly representable as a Bézier, so the
practical approach is flatten-at-high-resolution → offset → refit, then clean up.
`beziers` is already in `scripts/fonts/requirements.txt`; boolean union needs
`booleanOperations` or equivalent. Self-intersections at joins are the
characteristic failure and are why they get a dedicated gate.

### 2.3 Optical corrections — applied after expansion, non-negotiable

A geometrically correct heavy face looks wrong. These corrections are what make
it look right, and they are the reason "just expand the skeleton" is not a
finished font:

| Correction | Why |
|---|---|
| **Overshoot** on round extrema, ~1.5% of cap height | Circles read optically small against flats. Chicago's bitmap had none because it could not; the outline version inherited that as a visible error |
| **Horizontal bars thinner than vertical stems**, ~5–8% | The eye reads equal-measure horizontals as heavier |
| **Joint relief** where stems meet bowls and diagonals | At this weight junctions clog into blobs |
| **Diagonal junction narrowing** on `v w x y k A V W X Y K` | Two strokes meeting at an angle accumulate more ink than either alone |
| **Narrowed middles** on `m w` | Prevents the centre going dark |

### Continuous curve refinement

The v8 owner correction pass (2026-09-12) keeps the frozen global parameters
and the skeletons as the authored source. `S s 2 6 9 ?` now use continuous,
expression-based cubic **centerlines** where quadrant/bar assemblies left
visible notches, facets, or abrupt changes in direction. A chain uses the
existing shared stroke-width profile, offset, refit, and boolean cleanup;
its joins must have continuous tangent directions. This adds local curve
control, not independent filled outlines or a hand-edited UFO master.

The `6` and `9` hooks are rotations of the same skeleton with weight matched
to the bowl walls. `S` and `s` share a normalized construction with optical
weight adjustments for their heights. `2` turns continuously from its head
into the diagonal, whose buried foot is clipped flush with the baseline bar.
`4` retains a closed form with a larger counter and a straight diagonal;
the counter-filling patch is removed. `e` has a level lower terminal and a
slightly higher, thinner bar that preserves its eye. The question mark has
a continuous bend into the neck and more separation above the dot.

The v9 follow-up aligns the left faces of `2` and `4` with their diagonals
at the top of the adjoining bar, removing the short horizontal ledges.
The `e` aperture floor follows the ring's inner-bottom expression so its
lower lip joins the bowl at the same height. These are local cut/terminal
adjustments; the continuous skeletons and advances are retained.

These are refinements for the current single weight. Their local handle
ratios do not follow the `squareness` knob; reconverging that knob or adding
another weight requires re-evaluation. They do not constitute the Stage 2
designer handoff or final owner acceptance. Verify the display ladder in
both polarities, counters at 17px, tabular advances, and contour integrity.

### Latin accents and punctuation

The v10 owner coverage pass (2026-09-12) adds 54 precomposed Latin accented
letters and 45 punctuation/symbol glyphs. Printable ASCII is complete;
additional symbols include curly quotes, en/em dashes, ellipsis, bullet,
currency signs, arrows, mathematical minus, and Spanish opening punctuation.

Accents use seven original shared mark skeletons. Composition retains each
approved base drawing and advance, replacing the lowercase i dot, centering
above marks with a stroke-relative gap, and joining cedillas to C/c. Narrow
letters receive horizontally fitted marks. This keeps corrections to `e`
and other bases consistent across their accented forms. The mechanics and
normalization scope are in [SPEC §12](../fonts/exciting/SPEC.md#12-accent-composition).

All v9 glyph outlines and horizontal metrics remain unchanged. Font line
metrics grow to enclose the new accent ink; design cap/x/ascender heights
remain at the approved values. Punctuation uses lighter stroke scales where
full letter weight would close small counters or crowd repeated marks.
The new symbols are original skeleton drawings, with no external font data.

Verify the complete declared inventory, NFC/NFD equivalence through
HarfBuzz, composite-only builds, dot replacement, line clearance, unchanged
v9 shapes/spacing, and deterministic output. Judge the new forms through the
shipping renderer at 17–240px in both polarities. At v10 its per-codepoint
text path required precomposed accents; v12 adds run shaping below. The
designer handoff remains pending.

### Optical polish and kerning

The v11 owner refinement pass follows the v10 coverage extension. Preserve
the heavy, compact proportions and square bowls while refining local curve
transitions, dense joins, small counters, and punctuation rhythm. Existing
accented forms inherit corrections to their base letters.

Pair spacing is an authored list of em adjustments, expanded across accented
families and compiled from UFO kerning into GPOS. This moves a limited piece
of Stage 3 work forward for the current review; it does not declare the
designer handoff complete. Local sidebearing offsets retain the shared
spacing classes. Digit/colon advances and all clock pair widths stay fixed.

Review the complete display ladder in both polarities and compare with the
preserved v10 binary. At v11 the shipping renderer used unshaped character
advances, so those proofs cover outlines and base spacing. A separate shaped
proof and HarfBuzz checks cover kerning, accented family inheritance, and
unchanged clock widths. Do not describe the font's new GPOS table as runtime
integration; that integration follows in v12 below.

### Legibility, extensions, and runtime shaping

The v12 owner-requested pass implements the remaining recommendations:
distinguish capital I from lowercase l with restrained horizontal bars,
open the density of m/w through modest width/stroke changes and smooth
joins, and add `Æ æ Œ œ Ø ø ß ° × ÷ © ® ™ « »`. The new glyphs use original
skeleton geometry and the existing vocabulary. Shared-edge ligatures and
slashed bowls join kerning rules by their exposed left/right shapes.

The real-text renderer and specimen harness now share Rustybuzz run shaping
before rasterization. They consume glyph IDs, advances, and x/y offsets;
Exciting's GPOS pairs and supported NFC/NFD accents therefore work in the
actual CPU rendering path. The app still embeds Exposure Sans; this does
not select Exciting for every label. Scope and remaining text-stack work
are in [LLP 0006](./0006-fonts-and-text-rendering.rfc.md#interim-cpu-text-shaping).

Preserve v11 for comparison. Exactly seven existing outlines and advances
change: I, its four accents, m, and w. Vertical metrics and tabular clocks
stay fixed. Verify all 15 new codepoints, composite normalization, extension
subsets, GPOS behavior, and deterministic rebuilds. Compare 17–240px in
both polarities with the shared shipping renderer, and test its actual app
compositor plus byte-identical fixture mode. The designer handoff is still
pending.

### Legibility and identity

The v13 owner-requested pass (2026-09-12) implements every item from the
v12 assessment while preserving v12 for comparison. The frozen knobs,
advances, clock widths, and coverage do not change; exactly 57 outlines do
(`a`, `1`, `Q`, and the 54 accented letters).

- **Two-story `a`.** The single-story `a` shared `o`'s bounding box and
  differed from it in 2 of 66 inked pixels at 17px, so the floor size could
  not tell `an` from `on`. The v2 "two-story clogs" finding came from a
  full-height ring with a bar, which reads as `e`; a low-bowl `a` had not
  been tried. The new `a` keeps the full stem, draws the hood as one cubic
  centerline at 0.74 stroke (a superellipse quadrant that tight folds its
  inner offset), and centers its bowl ring left of the body so the ring's
  far wall hides inside the stem. Bowl walls are 0.70·BAR and 0.85·SW; the
  enclosed bowl measures 12px² at 17px against the 8px² floor, and the a/o
  ink difference at 17px rises from 3% to 23%. The accented `a`s inherit.
- **Marks at letter weight.** All seven marks are redrawn at 0.70–0.85 of
  the letter stroke; the cedilla becomes a single hook starting inside the
  base's wall. Composition rules and the accent gap are unchanged; the line
  ascender drops to 970 because the acute and grave got shorter.
- **Footed `1`, full-weight `Q` tail.** The `1` fills its tabular cell (the
  clock no longer opens a hole after every `1`) and gains a second cue
  against `l` and barred `I`; the `Q` tail returns to letter weight.
- **Kerning depth and weight class.** Ten more rule families (1129 pairs;
  digits and colon still untouched) and usWeightClass 900.
- **Display tracking.** `display_tracking_em` in the shared renderer applies
  0 through 24px, −0.03 em from 64px up, linear between. The sidebearing
  knob was frozen by the 17px counter test and applied at every size; the
  rule restores a compact fit at display sizes without touching advances.
  `render_harness.py --tracking display` and `review_sheets.py` use it for
  proofs; the app applies it once Exciting is selected at a use site
  (LLP 0006 § Interim CPU text shaping).
- **Squareness probe, no change.** A 2.8 build is nearly indistinguishable
  from 3.2 at 48–120px and 2.4 no longer builds; the knob is not where the
  Eurostile read lives. It stays frozen pending the owner.

Verify with `legibility_selftest.py` (scope, advances, the measured a/o
difference, mark/foot/tail bounds, real GPOS values, clock pairs, an
accented-`a` subset build), the full gate suite, byte-identical rebuilds,
the renderer's Rust tests, and shipping-renderer sheets at 17–160px in both
polarities. Known at v13: `counter_area_floor` fails on `e` (6px² at 17px)
for v12 and v13 alike under the fractional-positioning renderer that landed
after the v12 gate run; the gate needs phase-aware calibration before the
`e` is judged (see the 2026-09-12 counter-gate issue). The bitmap strike
(LLP 0159) remains the one v12 recommendation not started; the designer
handoff is still pending.

### Counter opening and curve finish

The v14 owner-requested pass (2026-09-13) finishes three local refinements
while preserving v13 and the frozen global parameters:

- **`e` counter:** enlarge the explicit inner radii by 10 UPM horizontally
  and 28 UPM vertically. The 0.70-scale bar stays in place; the lower
  terminal cut follows the enlarged inner bowl so its lip remains level.
  The outer bowl and advance are unchanged. The four accented `e`s and
  the `e` halves of `æ/œ` inherit the opening.
- **Two-story `æ`:** join the current `a` hood and low bowl to `e`, using
  a shared upright and retaining the existing 0.93 em body. Limit the
  hood's top cut to that upright so it cannot clip `e`'s overshoot.
  This gives `æ` its own silhouette instead of the former `œ`-like pair
  of full-height bowls. At 17px the independent FreeType ink difference
  between `æ/œ` rises from about 6% to 15%.
- **`s/S/g`:** lengthen the outer quarter-curve handles of `s/S` from
  0.62 to 0.72 of their spans, preserving the continuous middle sweep and
  stroke weights while making the extrema squarer. `$` inherits `S`.
  Draw `g`'s descender as one cubic with 0.76-span handles and a slightly
  lighter 0.82 stroke (formerly 0.85), opening the turn beneath its bowl
  while keeping the original bowl, terminal extent, and advance.

Exactly eleven outlines change: `e`, its four accents, `æ`, `œ`, `s`,
`S`, `$`, and `g`. No advance, GPOS pair, clock width, coverage, or line
metric changes. The new `æ` outline's left bound rounds one UPM farther
right; its advance remains 1022 UPM.

The counter gate now samples the Cartesian product of x/y origins
`0, 0.25, 0.5, 0.75` device pixels at 17px, through the shipping renderer.
Offsets translate the outlines before scan conversion. Gate admission uses
the minimum sampled dark-on-light counter, retaining the **8px²** floor;
light-on-dark remains separately reported and advisory. v13 measures a
minimum of 6px² for `e`; v14 measures 8px² in both polarities. A denser
64-position probe of v14 also retains the 8px² minimum. `o` stays at 18px².
This resolves the 2026-09-12 fractional-positioning counter issue without
lowering the threshold. The harness advertises `origin_offsets_px: true` via `--capabilities`; phase
checks reject older binaries that would silently ignore the new fields.

Verify with `optical_selftest.py`, `phase_selftest.py`, the full font gates,
reproducible TTF/UFO rebuilds, and the renderer tests. Review v13/v14 sheets
in both polarities at 17–240px, including real words and ligatures. The
FontBakery crash remains a reported SKIP, and the designer handoff remains
pending.

### Triangular and stacked counters

The v15 owner-requested pass (2026-09-14) opens the remaining tight
`A/B/4/8` interiors. The outside geometry is identical to v14, as are all
bearings, advances, GPOS pairs, clock widths, coverage and line metrics.
Exactly ten outlines change: these four and the six accented capital As.
The joined `Æ` drawing is independent and remains unchanged.

- **`A/4`:** subtract slightly larger triangular openings. A's base widens
  and lowers, and its apex rises; 4's opening extends slightly right, down
  and up. Keep the original exterior terminals and the flush left join of 4.
- **`B`:** open both counters with a rectangle meeting a superellipse,
  retaining square left edges and smooth right curves. The upper opening
  needs more relief than the lower one. This lightens the horizontal walls
  without leaving the internal notches produced by thinning the middle
  stroke alone. `cuts.superellipse` uses the existing counter curve profile;
  it adds no imported outlines or new global knob.
- **`8`:** keep the two outer rings; increase each inner radius by 10 UPM
  horizontally and 25 UPM vertically. Both openings gain room while the
  lower one retains the wider proportions of its bowl.

The default counter gate checks every present member of `o/e/A/B/4/8`
(`o` remains required for control builds). The existing `e/o` floor stays
**8px²**. New engineering floors are **4px²** for the triangular `A/4`
and **6px² per bowl** for the half-height stacked `B/8`; their shapes
occupy less white area than a full round bowl. These are regression limits
for this drawing, with visual review still required across the size ladder.

At each sampled origin, `B/8` must contain exactly two enclosed background
components. Identify upper/lower by centroids on opposite sides of the
ink bounding box's vertical midpoint; their vertical bounds cannot overlap.
Check each area independently, so a large bowl cannot mask a collapsed,
merged, displaced or undersized second bowl. Single-counter glyphs require
exactly one component. Reports preserve component areas, centroids, bounds,
per-counter minima and failing origins. The 16-position grid, half-coverage
cutoffs, dark admission and advisory light polarity remain unchanged.

| Counter at 17px | v14 minimum px² | v15 minimum px² | Admission floor px² |
|---|---:|---:|---:|
| A | 2 | 4 | 4 |
| B upper / lower | 3 / 7 | 8 / 8 | 6 each |
| 4 | 2 | 4 | 4 |
| 8 upper / lower | 6 / 4 | 9 / 8 | 6 each |
| e | 8 | 8 | 8 |
| o | 18 | 18 | 8 |

These minima match in both polarities. A denser 64-position probe retains
the same minima except `o`, which measures 15px² and remains above its floor.
The preserved v14 binary now fails the new `A/B/4/8` limits and serves as
the negative control. Historical v13/v14 tests explicitly select `e/o`.

Verify with `counter_refinement_selftest.py`, `stacked_counter_selftest.py`,
the existing phase/optical checks, cut and provenance checks, the full font
gates, reproducible TTF/UFO rebuilds, and renderer tests. Compare v14/v15
at 17–240px in both polarities and in alert/clock proofs beside the embedded
Exposure Sans. `context_sheets.py` composes those review layouts from JSON
through the shipping renderer; they are not screenshots of app integration.
FontBakery's crash, the heavy-round B stress-build failure, and the pending
designer handoff retain their existing status.

### v16: spacing, punctuation, colour and coverage

The 2026-09-29 review (owner-approved changes; Exposure Sans Original 08 named
as the partner) found that the remaining faults were mostly not drawing faults.
V16 fixes them in the source and adds the pipeline vocabulary they needed. All
of it is opt-in, and the v15 sources still rebuild the v15 binaries byte for
byte.

- **Design scale.** `em_scale.cap_height_target` multiplies every em value
  (outline, advance, bearing, metric, kerning) by one factor at the unit
  boundary. V16 uses 0.71, Original 08's cap height, so the frozen design is
  drawn at 0.976 of its v15 size with every tournament proportion intact. Do
  not re-anchor by moving `cap_height` alone: that changes x/cap and the caps'
  stroke-to-height ratio.
- **Reference edges.** Bearings were measured from the declared body, and
  nothing required the ink to reach it; `j f k J K A` hid 24–80 units that way.
  `spacing.left_edge`/`right_edge` name where a bearing is measured from. `j`
  measures from its stem so its foot hangs left of the origin; `k`, `K` and `Q`
  measure from their real extremes (Q from the bowl, so its tail can pass the
  advance). A negative *class* bearing is still rejected.
- **Derived letters.** A skeleton may `extend` another: it keeps its own name
  and code point, falls back to the base's width and spacing keys, and appends
  its strokes, rings and cuts, so barred and stroked letters follow base edits.
  `kerning_inherit` gives such letters their base's kerning family.
- **Contextual forms.** The runtime shapes with default features only, so
  layout-dependent forms are chosen by `calt`, generated from
  `contextual_alternates` and `glyph_classes` (`@unicode:Lu` selects every
  encoded uppercase letter). V16 swaps in `colon.clock` between figures and
  `hyphen/endash/emdash.case` between capitals or figures. Rules whose glyphs a
  subset lacks are skipped. `spaces` adds authored empty glyphs (thin, narrow
  no-break, figure, hair).
- **Systems, not glyphs.** One punctuation dot radius (SW/2 × 1.04); a baseline
  text colon; one dash weight (0.82 BAR) on one axis (0.52 XH); maths on one
  axis (0.45 CAP), weight and advance; fences on −0.15…ASC; inverted marks
  hanging with their dots at the x-height.
- **Colour at display sizes.** The `e`, `a`, `B` and `8` were lightened for the
  1x 17px gate at the cost of their colour at every size the phone actually
  shows. V16 draws them nearer `o`/`n` weight (`e` crest 117 → 132 design
  units) and gives `% © ® ° #` figure-like weight.

**Counter admission measures what ships.** The 17px floor is 17 logical pixels.
The gate still renders 17 *device* pixels, the 1x worst case, but admits with
the product's vertical fitting on (`gates.py --counter-fit vertical`), because
that is how the product draws text below 24 ppem (LLP 0006). Floors are
unchanged; the unfitted minima stay in the report as
`counter_area_unfitted_advisory`.

| 17px minimum, 16 phases | v15 fitted | v16 fitted | v16 unfitted (advisory) | Floor |
|---|---:|---:|---:|---:|
| o | 14 | 18 | 15 | 8 |
| e | 11 | 11 | 7 | 8 |
| A | 6 | 6 | 4 | 4 |
| B upper / lower | 12 / 12 | 10 / 10 | 7 / 8 | 6 each |
| 4 | 4 | 8 | 5 | 4 |
| 8 upper / lower | 9 / 12 | 9 / 8 | 6 / 8 | 6 each |

The FontBakery gate now distinguishes a crash from a finished run: FontBakery
exits non-zero for any FAIL, including the exempted tool-version nag, and the
gate had been reporting that as a crash since v1.

Verify with `v16_selftest.py`, the full gates with `--counter-fit vertical`,
the historical selftests against their own versions, reproducible rebuilds,
and renderer tests. Review v15/v16 with `review_sheets.py` and
`context_sheets.py` from the `review-*-v16.json` specs (which now pass `fit`,
`device_scale` and variable-font axes through to the harness).

### 2.4 The control set — build these four first

`H O n o` fixes almost every global parameter at once: stem width, round shape,
cap height, x-height, and both spacing defaults. Get them right and the rest of
the alphabet is comparatively mechanical; get them wrong and every later glyph
inherits the error.

Proof strings, in order: `nnoonn` and `HHOO` for rhythm, then `adhesion` for
lowercase spacing, then `HAMBURGEFONTSIV` for caps.

**Run the first tournament rounds on the control set alone.** Converging the
global knobs on four glyphs is far cheaper than on two hundred, and those four
carry the decisions.

### 2.5 Knobs

Exciting's knob set differs from Exposure Sans's because it is skeleton mode:

| Knob | Range | Notes |
|---|---|---|
| `stroke_width` | 0.14–0.20 em | The master weight. Everything else is relative to it |
| `bar_ratio` | 0.90–0.96 | Horizontal:vertical stroke ratio |
| `squareness` | 2.4–3.2 | Superellipse exponent for rounds. The Chicago-adjacent quality, and also the crispness lever |
| `counter_size` | 0.85–1.05 | Inner shape scale. Trades density against 17px legibility |
| `x_height` | 0.55–0.59 em | High, unlike Exposure Sans — display faces want to fill the box |
| `cap_height` | **0.7275 em** | Frozen: matches Exposure Sans so the two can share a layout (LLP 0159) |
| `overshoot` | 8–18 /1000 | Higher than a text face wants |
| `joint_relief` | 0–24 /1000 | Matters most here of any Expose face |
| `terminal_angle` | 0–12° | 0 = horizontal cut, the Chicago-adjacent default |
| `sidebearing` | 0.90–1.15 | Antialiasing needs more air than a 1-bit grid did |
| `width` | 0.92–1.12 | Overall advance scale |

Knob order for coordinate ascent: `stroke_width` → `squareness` → `counter_size`
→ `x_height` → `sidebearing` → the rest.

### 2.6 Glyph build order

1. **Control set** — `H O n o`
2. **Stems and ascenders** — `l i t f j`
3. **Stem + bowl** — `b d p q`
4. **The hard curves** — `c e a s g`
5. **Remaining lowercase** — `m u r h k v w x y z`
6. **Caps** — flats `E F L T I`, rounds `C D G Q`, diagonals `A V W X Y K M N Z`, then `B P R S J U`
7. **Digits** — first-class, see below
8. **Punctuation, currency, arrows**

**Digits are not step 7 in importance.** The lock-screen clock is the most likely
home for this face, so tabular figures sharing one advance width and a
vertically-centred colon are launch requirements. Build them immediately after
the control set if the clock is confirmed as a use site.

## Part 3 — Harness

Same shipping rasterizer, same determinism requirement, different ladder.
Exciting's floor is 17px, so render **17, 20, 24, 32, 48, 64, 96 px**, both
polarities. Below 17px is not tested because it is not supported.

Specimens are display-shaped: short strings, alert copy, a lock-screen clock, a
boot screen, a dialog with one primary action. Not paragraphs.

## Part 4 — Gates

The Exposure Sans gate set does not transfer wholesale — three change and one is
new:

| Gate | Change from LLP 0096 |
|---|---|
| Attribution | **Replaced by the provenance gate** — see below |
| Coverage | Compare against the declared inventory in `build-config.json`, not against an upstream |
| Contour integrity | **Load-bearing here.** Self-intersection after boolean union is the characteristic stroke-expansion failure |
| Counter area floor | **New.** At 17px through the shipping rasterizer, sample 16 fractional x/y origins. Require e/o ≥8px², A/4 ≥4px², and each B/8 bowl ≥6px² with valid topology; dark admission, light advisory. See [triangular and stacked counters](#triangular-and-stacked-counters). Since v16, admission uses the shipping vertical fit and reports unfitted minima as an advisory ([v16](#v16-spacing-punctuation-colour-and-coverage)) |
| Stem consistency | Unchanged, and matters more — a monolinear face with drifting stems has no excuse |
| Tabular stability | Unchanged |
| Interpolation | Applies once a second weight exists |
| fontbakery | Unchanged. A finished run whose only FAIL is the exempted tool-version check passes; only an incomplete run is a crash |

### The provenance gate

`scripts/fonts/exciting/provenance.py`, run in CI: assert that no third-party
font binary appears anywhere in Exciting's build inputs, and that
`fonts/exciting/` contains no font files other than its own output.

This is the mechanical counterpart of LLP 0158's attribution check. There, the
build fails if credit is *missing*; here, it fails if derived material is
*present*. A legal firewall that exists only as prose in an RFC is a firewall
that erodes the first time someone is in a hurry.

## Part 5 — Tournament

### The anchor problem, and a deliberate choice

Exposure Sans anchors against the upstream it derives from. Exciting has no
upstream, so the anchor set must be constructed — and the obvious candidate is
the wrong one.

**Chicago is deliberately excluded from the anchor set.** Including it would
train the tournament to reward similarity to Chicago, which is precisely the
failure mode LLP 0159 rejects: a font that reads as a Macintosh tribute rather
than as Expose's voice. Chicago is a reference for study and measurement, on a
designer's machine, never in the repo and never in a ballot.

Anchors instead:

- **Inter Black** — already in the tree, a competent contemporary heavy grotesque
- **One or two OFL heavy display faces** — Archivo Black is the leading candidate;
  confirm license and suitability before adopting
- **SF Pro Display Black** — system font, rendered for comparison only
- **One deliberately degraded candidate** — the attention check

Anchor rule: a candidate that loses to every anchor is rejected. Unlike Exposure
Sans there is no single must-beat baseline, because there is no upstream we are
claiming to improve on.

### The questions

Decomposed and perceptual, as in LLP 0160, but asking about presence rather than
absence:

- *"At 20px, which reads as more confident at a glance?"*
- *"Which looks like a typeface someone chose deliberately, rather than one
  borrowed from another era?"*
- *"In which do the counters stay open and distinct?"*
- *"Which has more even weight across the string — no dark spots at the joins?"*

The second is the costume check and is the one to watch. If candidates keep
winning it by getting *less* Chicago-like, that is real information about the
brief, and it should go back to LLP 0159 rather than being optimized around.

## V17 optical finish and portable Latin

**Owner-requested revision, 2026-09-29.** The owner asked for the complete
whole-font review to be implemented as a new version while preserving the
original. This is original Exciting v17 / **0.170**; Lilt remains separate.
The frozen knobs and 710/576 cap/x heights remain. This records the requested
revision without changing this plan's Draft status or asserting designer
handoff, owner visual acceptance, or physical-device sign-off.

### Drawing

`n m h r` use continuous local cubic shoulders without the raise-and-clip
ledge. The m has a natural valley and relieved inner joins. The a hood opens,
e's exit slopes slightly outward, and æ/œ follow those apertures. S/s gain
optical asymmetry; g's descender, K/k/R/G joins and f/t crossbars get local
weight corrections. & opens its upper counter and crossing; @ has a clearer
exit; § has a new oblique eye with flowing tails. `$` inherits S and `ħ`
inherits h, so these drawings cannot drift when their bases change.
M/W/w/X/x and the clock figures were inspected and retained. Q keeps its
characteristic tail; spacing supplies the clearance it needs before j.

### Accents, shaping and spacing

Versioned accent skeletons open circumflex/caron notches and curve the breve.
Narrow, capital and ascender placements preserve visible notches and clear
bases. Side carons, Latvian/ Romanian comma forms and attached hooks remain
language-specific. Fourteen combining codepoints and optical mark forms add
GDEF, `mark`, `mkmk` and dot removal, with DFLT and Latin feature registration.
The explicit `case` feature handles spaced capital punctuation while default
`calt` retains centered clock colons and contextual dashes. NFC and NFD must
shape identically for every supported canonical composition.

V17 shortens j's overhanging foot without moving its stem or advance. After
feature generation, `v17_spacing.py` measures every pair of advancing forms,
including contextual alternates, at 1-unit scan intervals. Authored optical
kerning stays the starting point. A positive correction reserves 50 units
where needed: 30 for maximum negative tracking, 20 left over. The exported
quadratic font must retain at least 48/18 units before/after tracking. This
is a facing-ink check, not a rectangular bounding-box spacing rule. Marks
are zero advance and are checked by their attachment tests and proofs;
unbounded arbitrary stacks are outside the pair-clearance guarantee.

Tracking now follows shaped clusters so a combining accent cannot be pulled
away from its base. The runtime font harness exposes whole-string selection
with a 17 **logical** pixel floor and actual shaped coverage. Callers use
Exposure Sans below the floor or for unsupported strings. This change does
not register Exciting as the product's global text font.

Normal line metrics enclose all encoded glyphs and case forms. `mkmk` can
create taller stacks; callers reserve actual ink height or explicit additional
line spacing. Enlarging every line to accommodate unbounded stacks is neither
possible nor desirable.

### Release evidence and preservation

The compiled-font `v17_selftest.py` checks the v16 binary hash, retained
coverage, line bounds, all advancing pairs, all 1,440 clock times, canonical
normalization and counter floors. The feature selftest checks localized marks,
dot removal, stack positioning, case and kerning across marks. Full gates
include provenance, contour integrity, coverage, stem consistency, counter
survival, tabular stability and FontBakery. Renderer tests cover cluster
tracking and whole-string/floor selection. A repeat build checks the TTF and
UFO against the packaged sources.

[Interactive comparison](../fonts/exciting/handoff/review-v17.html) embeds
v16, v17 and Exposure Sans Original 08. Native proofs show both polarities,
17–96px, 1×/3× contexts and mark stacks; the FreeType atlas covers every
glyph, including generated alternates. Both versions use the same partner
face and settings; recovery uses one primary action in Exciting.

`Exciting-Black-v17.ttf` and `.woff2` are versioned deliverables. Since v18
the canonical TTF/UFO match v18; v17's are preserved in its source package.
`Exciting-v16-sources.zip` preserves the exact pre-edit
source tree and original binary with hashes; `Exciting-v17-sources.zip`
contains the new editable sources, UFO, binaries and pinned toolchain.
[Rebuild and usage](../fonts/exciting/handoff/REBUILD-v17.md) explain the
family names, floor, fallback and extra height for stacked marks. Human
preference, native-language and physical-device review remain open.

## V18 weight, construction, spacing and capital context

**Owner-requested revision, 2026-09-29.** The owner asked for every change
from a third whole-font review of v17, preserving v17. This is original
Exciting v18 / **0.180**. Frozen knobs, 710/576 cap/x heights, the Black weight,
tabular clock figures and the accent system are unchanged. The full rationale
and the variants tried are in `fonts/exciting/decisions.md`.

### Drawing

Arrows move to hyphen weight (shafts 0.82·BAR, heads 0.8·DIAG) and `↑ ↓` widen
to hold them. `%` is re-solved for ring size, counter and diagonal slope
together, so ~117-unit walls keep 31 units of clearance; `‰` and `↔` reuse the
geometry. `A` narrows its flat apex (offset 0.18·DIAG, body 0.64) with its
crossbar at 0.345 CAP under v17's unchanged counter cut, and `Æ`'s bars share
0.49 CAP. `ð` and `@` are rebuilt as continuous strokes (a cubic ascender from
the bowl wall; one spiral from the `a` stem to a single exit). The `8`'s counters
are rebalanced (lower no shorter than upper, 0.150 waist) at the same small-size
area. `i j ij` dots become filled superellipses; `r`'s shoulder no longer dips
into its cut; `ª` is the two-story `a` at half size; `£` has a straight stem
on a base that reaches past it; `~` is one wave on the maths axis.

### Pipeline

Four opt-in additions, specified in `fonts/exciting/SPEC.md` §16, keep older
sources rebuilding as before. **Components** inline another skeleton at a scale,
weight and offset (`ª ¹ ² ³ ¼ ½ ¾`). **Capital room** adds per-class bearings
to uppercase skeletons. **Extra code points** map U+2010/U+2011 to the hyphen
and U+2015 to the em dash. **`features_v18`** runs after the v17 stage. It adds
`uni0237`, `exclamdown/questiondown/periodcentered.case` and `space.case`, and
default `calt` lookups that choose them beside capitals and figures. It also
adds them to `case`. The provenance vocabulary admits `components`, which names
skeletons and carries no outline data.

### Spacing

Capital room is 0.014 / 0.007 / 0.004 / 0.005 em per side (flat / round /
diagonal / open). Kerning values are solved from measured facing gaps on the
built font. Diagonal capital pairs sit at the `HH` gap (160), the `L` family at
150, `Y V W` before rounds near 130. Periods tuck under overhanging arms and
bowls, and `L’` sets its quote about 150 units from the stem. Spacing safety
still runs last and restored clearance only where accented letters inherit a
tucked pair (`Ľ Ł` before quotes).

### Release evidence and preservation

`v18_selftest.py` asserts each change on the compiled font by measurement.
It also checks the preserved v16/v17 hashes and coverage (20 new code points,
U+00AD absent by policy). It covers every advancing pair after maximum
tracking, all 1,440 clock times, NFC/NFD, marks and contextual forms. It
requires fitted 17px counters at or above v17's; v18 measures o 18, e 11, A 6,
B 10/10, 4 8 and 8 9/12. The full gates pass, and FontBakery matches v17.
`v18_package_selftest.py --rebuild` reproduces the TTF and UFO from
`Exciting-v18-sources.zip`. `v17_package_selftest.py --rebuild` still reproduces
v17 from its archive, and [preserved-v17.json](../fonts/exciting/handoff/preserved-v17.json)
records the v17 release. The [comparison](../fonts/exciting/handoff/review-v18.html),
native proofs and glyph atlas pair both versions with Exposure Sans Original 10,
which has Original 08's metrics. Human preference, designer handoff,
native-language and physical-device review remain open.

## V18 bitmap strike prototype

**Owner-requested, 2026-09-29.** After v18 the owner asked to see Exciting
pixelated: the embedded bitmap strike that
[LLP 0159 § The bitmap strike](./0159-exciting-display-typeface.rfc.md#the-bitmap-strike)
proposes for boot, fastboot and recovery screens. This is a prototype beside
the outline font, which it does not change. The rationale and the drawing rules
are in `fonts/exciting/decisions.md` (v18 bitmap strike) and
`fonts/exciting/SPEC.md` §17.

### What was built

Three strikes at **12, 18 and 24 ppem** (stems 2, 3 and 4 px; x-height 7/10/14,
caps 9/13/17), each covering printable ASCII, the boot punctuation
(`’ ‘ “ ” – — … · → ← ↑ ↓ ° ¡ ¿ ×`) and every glyph the default `calt` can
substitute (`colon.clock`, the `.case` punctuation, `space.case`): 120 glyphs
per strike. `scripts/fonts/exciting/strike.py` draws them **from the skeletons
on the pixel grid**, not by thresholding rasterized outlines. Strokes are
stamped with a whole-pixel pen along their centerlines (one run per row on a
steep segment, one per column on a shallow one), rings become rounded boxes
with whole-pixel walls, cuts erase pixels, and the vertical zones are whole rows
with the overshoot folded onto the zone lines. Hand corrections are text art in
`fonts/exciting/strike/overrides-{12,18,24}.txt`: 38, 19 and 15 glyphs (the
diagonals, `a e s g 8 & $ ~` and the fences at 12; `a 8 & S $ Y y R` and the
fences at 18; `8 & S $ Y R` and the fences at 24). The pen's output for every
glyph is dumped in the same format so a designer edits pixels, not code. No
Chicago data was consulted or entered the pipeline (LLP 0159 § Legal).

### Deliverables

`fonts/exciting/handoff/strike/Exciting-Black-v18-bitmap.ttf` is the v18
outline font with `EBDT`/`EBLC` added; every other table is byte-identical, so
it keeps the outline font's names and must be loaded by file, never registered
beside the outline font. `strike-{ppem}.json` carries each glyph's rows,
advance and bearings, and `strike-atlas-{ppem}.png/.json` is a 1-bit sprite
sheet with a shared baseline for a renderer with no font stack (the
bootloader). Proofs: magnified grids, lines at 4×, two 1260 × 2800 screens
(fastboot on black, recovery on paper; strikes at 4 device px per strike px),
the strike beside the antialiased outline and a naive upscale, and the
native-size strip, gathered in
[strike-proof.html](../fonts/exciting/handoff/strike/strike-proof.html).

### Verification

`strike_selftest.py` loads the bitmap binary through FreeType at each strike
size and checks that all 342 served one-bit bitmaps equal the JSON (rows,
bearings, advance) and that the neighbouring sizes get outlines; that flat
capitals and figures span baseline to cap, x-height letters baseline to
x-height, and descenders reach the descender row; that no glyph rises above the
ascender row, carries dust or lacks a pixel of air on the right; that every
`calt` alternate has a strike; and that the outline tables are unchanged.

### Decisions and residue

- Three sizes rather than the RFC's "one or two": at 4 device px per strike
  px on the 1260-wide Nothing panel they make a 96 px title, a 72 px body and
  a 48 px caption. The final sizes should be confirmed from the real boot and
  recovery layouts.
- The strike has no kerning and advances by whole pixels (a pixel wider than
  `hmtx` where a glyph needed air). Text is shaped with the outline font's
  default features, so "18:08", "WI-FI" and "A · B" pick the same alternates
  as the outline; the proofs shape with HarfBuzz through the bitmap binary.
- The renderer path follows the screen: FreeType serves the strike at exactly
  12/18/24 ppem; the bootloader draws from the atlas.
- Open: an owner or designer pass over the three grids (the pen's glyphs are
  correct but not all considered; `K k y @` at 18 and 24 could be tighter),
  the final sizes, and integration into the boot and recovery renderer. The
  prototype ticket is closed
  ([issue](../issues/closed/20260929-exciting-bitmap-strike.md)); the grids
  join the designer checkpoint
  ([issue](../issues/20260929-exciting-designer-finish.md)).

## Part 6 — Stage 2: designer handoff

### When

When the parametric alphabet passes all gates, has frozen global knobs recorded
in `decisions.md`, and has cleared an owner checkpoint. Not before — handing a
designer an unconverged alphabet wastes the expensive stage on decisions the
cheap stage can make.

### The handoff package

`fonts/exciting/handoff/`:

1. **The UFO** — full parametric output, all glyphs
2. **Skeleton source and frozen knob values** — so any change can be diffed
   against what generated it
3. **Specimen sheets** across the display ladder, both polarities
4. **The tournament record** — what was tried, what won, and why
5. **LLP 0159** — brief, keep/fix/reject lists, the legal firewall
6. **A written list of known-weak glyphs** — an honest one. `s`, `g`, `a`, and
   the diagonals are the usual suspects for parametric construction

### The source-of-truth handover

**At handoff, the designer's UFO becomes the source of truth and the skeleton
source becomes historical.** Decide this now, in writing, because the
alternative — trying to keep skeletons and hand-edited outlines in sync —
produces a two-headed source where every regeneration silently discards
handwork.

The cost is real and worth naming: after handoff, a new weight cannot simply be
generated from the skeletons. If a second weight is wanted, either generate it
*before* handoff or accept that it becomes designer work too.

### Division of labour after handoff

| Designer owns | Stays parametric / engineering |
|---|---|
| Curve quality and tangent continuity | Build pipeline and gates |
| Optical corrections the expander cannot do | Rasterizer behavior |
| Spacing and kerning polish | Tabular metrics enforcement |
| The signature glyphs — `g y k w Q R G & @` | Size-floor enforcement in the design system |
| The final judgment on whether it reads as a costume | Provenance gate |

## Part 7 — Stage 3: production

1. **Spacing and kerning** — spacing designed for antialiasing, not a one-pixel
   gap. Round-flat pairs need the most attention.
2. **Digits** — tabular by default, centred colon, no advance shift across the
   pairs in `build-config.json`.
3. **Size floor** — enforced in the design system, not by hoping. Exciting below
   17px should be a lint error, not a judgment call.
4. **Compositor integration** — registered as the display face per LLP 0006, with
   the rationed use-site list from LLP 0159. If it starts appearing on list
   titles, that is a bug in the design system.
5. **Bitmap strike prototype** — the optional `EBDT`/`EBLC` strike at one or two
   exact pixel sizes for boot and recovery. Prototype only after the outline
   face has a shape worth sampling. This is the one form of Chicago homage that
   is actually faithful, and it is also the simplest text path available before
   a real text stack exists.

## Definition of done

**Stage 1 done:** complete Latin alphabet, all gates passing, global knobs frozen
and recorded, owner checkpoint cleared, handoff package assembled.

**Stage 2 done:** designer pass complete, UFO is source of truth, re-gated,
re-judged against the same anchors, owner accepted.

**v1 done:** one weight, ~200 glyphs, tabular digits, 17px floor enforced,
integrated at the rationed use sites, and it does not read as a costume.

## Risks

1. **Stroke expansion is harder than it looks.** Self-intersection cleanup at
   joins is the classic time sink. Mitigated by building the control set first —
   if expansion cannot produce a clean `n` and `o`, that is known within days
   rather than after two hundred glyphs.
2. **The parametric alphabet may be good enough to ship, and it won't be.**
   Skipping Stage 2 because Stage 1 looks fine on a screenshot is the most likely
   way this ends up mediocre. The owner checkpoint before handoff should
   explicitly ask whether the designer stage is still funded.
3. **Designer availability gates Stage 2.** If Nico is unavailable and no
   designer is commissioned, the honest options are to wait or to ship Exposure
   Sans Black at display sizes as a placeholder — not to declare Stage 1 finished.
4. **Homage curdles.** Watched by the costume question in every round, and by a
   willingness to move further from Chicago whenever the two goals conflict.
5. **The two faces may fight.** Review Exciting and Exposure Sans together in
   real layouts from the first control-set round, not at the end.
