# Exciting — Versioned Fonts and Designer Handoff Package

Current release: **v18**, Exciting Black `Version 0.180`, 2026-09-29.
[Compare v17/v18](review-v18.html) · [TTF](Exciting-Black-v18.ttf) ·
[WOFF2](Exciting-Black-v18.woff2) · [editable sources](Exciting-v18-sources.zip) ·
[usage and rebuild](REBUILD-v18.md) · [validation](validation-v18.json) ·
[bitmap strike proof](strike/strike-proof.html).

V18 carries letter weight into the arrows and `%`, redraws `A Æ ð @ 8 ª £ ~`,
rounds the `i j` dots, levels `r`, gives capitals their own spacing and
contextual capital punctuation and word space, solves kerning to measured
targets, and completes Latin-1 (except the soft hyphen) with the dash code
points. Canonical `Exciting-Black.ttf` and `Exciting-Black.ufo` now match v18.
The v17 binary and its complete source package are preserved, verified by
[preserved-v17.json](preserved-v17.json) and `v17_package_selftest.py --rebuild`.
`strike/` holds the prototype bitmap strikes for boot and recovery (12, 18 and
24 ppem): `Exciting-Black-v18-bitmap.ttf`, per-size JSON and atlases, the
pen's text-art dumps and the proofs ([strike-proof.html](strike/strike-proof.html)).

The dated notes below describe earlier revisions. Their weaknesses and feature
limits are historical; current behavior is specified by
[LLP 0164 v18](../../../llp/0164-exciting-build-runbook.plan.md#v18-weight-construction-spacing-and-capital-context).
The formal designer handoff and owner visual checkpoint remain open.

## Historical v16 and earlier notes

Prepared 2026-08-12 at the end of Stage 1 (parametric construction), per
[LLP 0164 Part 6](../../../llp/0164-exciting-build-runbook.plan.md).
Updated 2026-09-29 to **v16**, **Exciting Black** `Version 0.160`: caps on
Exposure Sans Original 08's 710 by a uniform design scale; spacing, punctuation,
colour, construction and Latin Extended-A from the 2026-09-29 review
([decisions](../decisions.md), [LLP 0164 § v16](../../../llp/0164-exciting-build-runbook.plan.md#v16-spacing-punctuation-colour-and-coverage)).
[Interactive review](./review-v16.html) ·
[comparison](./review-comparison-v16.png) ·
[size ladder](./review-specimen-v16.png) ·
[alert, clock and recovery with Original 08](./review-context-v16.png) ·
[3x](./review-context-3x-v16.png) ·
[full specimen](./review-grid-v16.png) ·
[v16 TTF](./Exciting-Black-v16.ttf) · [v15 TTF](./Exciting-Regular-v15.ttf).
The v15 notes below are kept as history; at that revision the canonical files were
`Exciting-Black.ttf` and `Exciting-Black.ufo`, and v15's generated UFO is
preserved as `Exciting-Regular-v15.ufo`.
Updated 2026-09-14 to **v15**: larger triangular `A/4` openings and more
balanced `B/8` counters, with lighter horizontal walls and unchanged outer
geometry. Six accented As inherit the interior change. The canonical TTF,
generated UFO, and current specimens match v15. v14 and earlier versioned
binaries remain available. Skeletons remain the authored source until the
designer handoff occurs.

[Interactive comparison](./counter-review-v15.html) ·
[outline comparison](./counter-comparison-v15.png) ·
[size ladder](./counter-specimen-v15.png) ·
[alert and clock proofs](./counter-context-v15.png) ·
[full specimen](./counter-grid-v15.png) ·
[v15 TTF](./Exciting-Regular-v15.ttf) · [v14 TTF](./Exciting-Regular-v14.ttf).
Previous: [v14 review](./optical-review-v14.html).

**Provenance:** every outline here was generated from original skeleton
coordinates in `../skeletons/` and `../accents/`. No Chicago, Charcoal, ChicagoFLF, or any
third-party font data touched any input. The provenance gate enforces this
mechanically and passes.

## Status: awaiting owner checkpoint

Per LLP 0164, handoff happens only after an owner checkpoint that explicitly
asks whether the designer stage is still funded. **That checkpoint has not
happened.** Two owner items are open:

1. Review three-finalist screenshots at real size and say whether anything
   bothers you (the tournament converged a single knob set, so the "three
   finalists" are: frozen set, frozen-but-sw155 fallback, frozen-but-sb107).
2. The once-only calibration set of a dozen owner-judged easy pairs
   (LLP 0160 Stage D) was never collected — decide whether to collect it
   before Stage 2 re-judging.

## Contents

| File | What |
|---|---|
| `Exciting-Black.ufo` | Current generated v16 output with 3,922 kerning pairs and the generated `calt`; source of truth AFTER handoff |
| `Exciting-Black.ttf` / `Exciting-Black-v16.ttf` | Current binary: Exciting Black, `Version 0.160`, 332 mapped characters, usWeightClass 900, caps 710 |
| `Exciting-Regular-v15.ttf` / `Exciting-Regular-v15.ufo` | v15, preserved |
| `specimen-grid.png` | Labeled specimen sheet across the display ladder, both polarities, rendered with the display tracking rule |
| `gates-full-v16.json` | All gates pass, counters admitted with the shipping vertical fit (e 11, o 18, A 6, B 10/10, 4 8, 8 9/8 px²) and the unfitted minima kept as an advisory; FontBakery passes with 0 WARN |
| `gates-full-v15.json` | v15's report (FontBakery SKIP was a gate misparse, fixed in v16) |
| `../skeletons/` + `../accents/` + `../config/build-config.json` | Skeleton source and frozen knob values — diff any designer change against regenerated output |
| `../tournament/SUMMARY.md` | What was tried, what won, why, with caveats |
| `../decisions.md` | The frozen-knob log with full rationale |
| [LLP 0159](../../../llp/0159-exciting-display-typeface.rfc.md) | Brief, keep/fix/reject lists, legal firewall |

## Frozen knobs (tournament, 2026-08-12)

stroke_width 0.17 · squareness 3.2 · counter_size 1.05 · x_height 0.59 ·
sidebearing 1.15 · cap_height 0.7275 (design-frozen; since v16 the whole
design is scaled by `em_scale` so compiled caps land on 710). Defaults not yet
converged: bar_ratio 0.93, overshoot 0.012, joint_relief 0.012,
terminal_angle 0, width 1.0, ascender 0.80 (0.78 until v16), descender −0.19.

## Known-weak glyphs — the honest list

- **A / B / 4 / 8**: v15 opens their interiors while preserving exterior
  geometry and layout. Triangular minima rise from 2 to 4px²; both B/8
  bowls retain at least 8px² across the quarter-pixel grid. Each stacked
  opening is now checked independently; compare their balance against
  v14 in the size ladder and the alert/clock proofs.

- **s / S**: v14 lengthens the outer cubic handles from 0.62 to 0.72 of
  each span, giving the continuous sweeps squarer extrema. `$` inherits S.
  The designer can compare the preserved v13 curves.
- **a**: v13 is two-story — a lighter cubic hood over a low bowl whose ring
  hides its far wall in the stem. The eye between hood and bowl is a slit
  at 17px (it closes like `e`'s aperture); the hood corner's roundness
  versus the family's superellipse corners is the designer's call.
- **g**: v14 replaces the superellipse descender with one continuous cubic
  at 0.82 stroke (was 0.85), opening the turn under the unchanged bowl.
  Its final silhouette remains part of the designer review.
- **e / æ / œ**: v14 opens e's inner radii while preserving its outer
  bowl, bar, and level lower lip. The 17px minimum is 8px² across the
  quarter-pixel x/y grid, replacing the obsolete 9px² integer-origin claim.
  Accents and joined e halves inherit. `æ` now has the two-story a hood
  and low bowl, with its top cut confined to the shared upright.

- **k / K, Q, 3 5**: v11 lightens the diagonal joins, gives Q a thinner curved
  tail, and replaces 3/5's assembled bowls with continuous curves and level
  inner terminals. Compare against v10 during the next owner/designer review.
- **New accents and symbols**: v10 extends the existing style and passes the
  display ladder. Their optical weight and spacing, especially `& @ %` and
  quote pairs, should join the designer's review. V11 gives @ a stronger
  outside stroke, opens %/ampersand counters, and reduces the size and
  spacing of curly quotes. V13 redraws all seven marks at 0.70–0.85 of the
  letter stroke; at 17px the marks nearly touch their letters (the gap is
  0.3 stroke), which is the Black-weight reality rather than a defect.
- **Spacing**: v11 is the first authored kerning pass; 569 pairs include accent
  inheritance. V12 extends this to 633 pairs with the new joined/slashed
  letters; v13 to 1129 with diagonal/punctuation, round/diagonal, `PA`, and
  `L`-quote families, plus the display tracking rule for sizes above 24px.
  Further optical spacing work remains part of Stage 3.
- **1 / Q**: v13 gives `1` a baseline foot (Chicago's, and it fills the
  tabular cell) and returns `Q`'s tail to letter weight. Both are one-line
  skeleton changes if the designer prefers v12's forms.
- **I / m / w**: v12 adds restrained bars to I and its accents, widens m/w
  modestly, and smooths their joins with slightly lighter internal strokes.
- **Latin extensions and utility symbols**: v12 adds `Æ æ Œ œ Ø ø ß ° × ÷
  © ® ™ « »`. Small marks remain compact at 17px; use the extension ladder
  to judge them in their intended display context.
- **Diagonal caps (A V W X Y)**: horizontal-cut terminals produce angular
  corner details — deliberate Chicago-adjacent flavor, but a designer should
  own the final cut angles (`terminal_angle` knob is unconverged).

## Engineering notes for whoever runs the pipeline next

- Build: `source .venv/fonts/bin/activate && python3
  scripts/fonts/exciting/build_exciting.py all --id <id> [--glyphs a,b,...]`
- Gates: `python3 scripts/fonts/exciting/gates.py --font <ttf> --stages ...`
- Harness renders through the SHIPPING rasterizer (`font-harness` feature of
  `expose-backend-headless`); deterministic, hashes in each manifest.
- v8 was checked at 17/20/24/32/48/64/96px plus 120/240px in both
  polarities, and independently with FreeType. Exactly the eight requested
  outlines changed from v7; all advance widths, coverage, and vertical metrics
  match v7. TTF and UFO rebuild byte-for-byte.
- v9 repeats the size-ladder and gate checks. Exactly `two`, `four`, and `e`
  differ from v8; coverage, advances, vertical metrics, and `e`'s 9px² eye
  remain unchanged. The comparison shows the three removed ledges.
- v10 preserves every v9 outline and horizontal metric. All 54 accent pairs
  shape identically in NFC/NFD through HarfBuzz; composite subsets, dotless
  accented i, attached cedillas, complete ASCII and line clearance pass
  `coverage_selftest.py`. TTF/UFO rebuild byte-for-byte. The shipping-renderer
  review covers 17/20/24/32/48/64/96/120/240px in both polarities.
- Line metrics now extend to +980/−210 UPM to clear accent ink; cap and
  x-height stay unchanged. V10's per-codepoint renderer needed NFC input;
  v12 replaces that path with run shaping. Exciting still does not contain
  a general combining-mark set beyond the supported accent compositions.
- v11 changes exactly 25 outlines (15 authored forms plus 10 accented
  derivatives) and five advances (`r` and the four curly quotes). Coverage,
  vertical metrics, and clock widths match v10. `polish_selftest.py` checks
  the exact change scope, real GPOS adjustments, all digit/colon pairs,
  accented kerning, subsets, and invalid inputs. TTF/UFO rebuild byte-for-byte.
- V11's outline proofs use the shipping renderer at 17–240px, both polarities.
  The kerning proof positions its glyph masks using HarfBuzz advances. The
  interactive comparison uses browser shaping and has a kerning switch.
  The app did not yet apply GPOS in v11; v12 closes that gap below.
- V12 changes exactly seven existing outlines/advances: I, its four accents,
  m, and w. It adds 15 codepoints and 64 kerning pairs, with all other
  existing forms, vertical metrics, and clock widths preserved.
  `finish_selftest.py` checks scope, coverage, accent normalization, extension
  subsets, asymmetric ligature kerning, and all 121 digit/colon pairs.
  TTF/UFO rebuild byte-for-byte. Both polarities are reviewed at 17–240px.
- Rustybuzz now shapes text before the CPU rasterizer in both the actual
  app compositor and the runtime font harness. The workspace tests pass,
  including kerning, mark offsets, replacement handling, NFC/NFD equality,
  compositor positioning, and unchanged 5x7 fixtures. The app still embeds
  Exposure Sans; Exciting loads in the harness. Full paragraph layout and
  fallback remain separate, per [LLP 0006](../../../llp/0006-fonts-and-text-rendering.rfc.md#interim-cpu-text-shaping).
- The v8 full selftest passed its default and thin-square builds, then hit
  the existing [heavy-round B failure](../../../issues/20260812-selftest-heavy-round-B-does-not-build.md).
  Reproduced with the unchanged pre-v8 expander. New cubic-curve regression
  checks and existing superellipse/welding/cut checks pass.
- fontbakery crashes on the full font (`[] 0%` — see
  `../reports/fontbakery-full-v1.txt`); gate reports SKIP, not PASS.
  Diagnose before Stage 2 sign-off. It passed on the 29-glyph control build.
- V13 changes exactly 57 outlines (a, one, Q, and the 54 accented letters)
  and no advances; line ascender 970, descender −210; 1129 kerning pairs.
  `legibility_selftest.py` checks scope, the measured a/o ink difference at
  17px, mark/foot/tail bounds, real GPOS values for the new pairs, all 121
  digit/colon pairs, and an accented-`a` subset build. `review_sheets.py`
  composes the versioned PNGs through the shipping renderer from a JSON
  sheet spec; `render_harness.py --tracking display` applies the display
  tracking rule. TTF/UFO rebuild byte-for-byte.
- The source-of-truth handover rule (LLP 0164): once a designer edits the
  UFO, skeletons become historical. Generate any second weight BEFORE that.

- V14 changes exactly eleven outlines and no advances, kerning, coverage,
  clock widths, or line metrics. `optical_selftest.py` checks the scope,
  accent/subset consistency, 54 NFC/NFD pairs, 121 clock pairs, æ/œ ink
  distinction, and the phase-aware counter floor. `phase_selftest.py`
  tests the gate and rejects stale harness binaries. Batch jobs accept
  optional `origin_x_px` / `origin_y_px` in [0,1), applied to the outlines.
  Default-origin rendering retains the prior behavior.
- The v14 JSON sheet specifications beside the PNGs can be rerendered with
  `.venv/fonts/bin/python scripts/fonts/exciting/review_sheets.py --sheet
  fonts/exciting/handoff/optical-comparison-v14.json` (or the specimen/grid
  JSON). The live HTML embeds both fonts; it applies identical kerning and
  display-spacing settings to v13 and v14.

- V15 changes ten interiors: A and six accents, B, 4 and 8. All outer
  geometry and horizontal/vertical metrics match v14, along with coverage,
  GPOS and all 121 digit/colon pairs. `counter_refinement_selftest.py`
  checks that scope and accent subsets. `stacked_counter_selftest.py`
  checks area, spatial identity, topology and phase failures independently.
  A denser 64-position probe also passes, with minima A4, B8/8, 4=4,
  8=9/8, e8 and o15px² in both polarities.
- The new `cuts.superellipse` primitive reuses the ring-counter curve
  profile. Cut geometry and provenance vocabulary checks pass; the broad
  selftest's existing heavy-round B failure remains unchanged.
- Rerender v15 comparison, ladder and grid JSON with `review_sheets.py`.
  Rerender `counter-context-v15.json` with `context_sheets.py --sheet
  fonts/exciting/handoff/counter-context-v15.json`. These alert/clock panels
  are review layouts through the shipping renderer, not app screenshots.
  The supporting Exposure Sans text uses the app's embedded font, derived
  from Inter by Rasmus Andersson and contributors under the
  [SIL Open Font License](../../../product/backend-headless/fonts/OFL.txt).
