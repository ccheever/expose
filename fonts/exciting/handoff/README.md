# Exciting — Stage 2 Designer Handoff Package

Prepared 2026-08-12 at the end of Stage 1 (parametric construction), per
[LLP 0164 Part 6](../../../llp/0164-exciting-build-runbook.plan.md).
Updated 2026-09-12 to **v12**, refining I/m/w, adding 15 Latin extensions and
utility symbols, and applying kerning in the shared app/specimen renderer.
The canonical TTF, generated UFO, and current specimens match v12. Earlier
versioned binaries and reviews remain available for comparison.
Skeletons remain the authored source until the designer handoff actually occurs.

[Interactive comparison](./finish-review-v12.html) ·
[outline comparison](./finish-comparison-v12.png) ·
[runtime kerning comparison](./runtime-kerning-v12.png) ·
[size ladder](./finish-specimen-v12.png) · [v12 TTF](./Exciting-Regular-v12.ttf).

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
| `Exciting-Regular.ufo` | Current generated v12 output, 184 glyphs including spaces, with 633 kerning pairs; source of truth AFTER handoff |
| `Exciting-Regular.ttf` / `Exciting-Regular-v12.ttf` | Current binary at the frozen knob set; 184 mapped characters, 185 glyphs including compiler-generated .notdef |
| `specimen-grid.png` | Labeled specimen sheet across the display ladder, both polarities |
| `gates-full-v12.json` | Current geometry, counter, stem, tabular, provenance and all inventory coverage gates pass; fontbakery SKIP (existing crash) |
| `../skeletons/` + `../accents/` + `../config/build-config.json` | Skeleton source and frozen knob values — diff any designer change against regenerated output |
| `../tournament/SUMMARY.md` | What was tried, what won, why, with caveats |
| `../decisions.md` | The frozen-knob log with full rationale |
| [LLP 0159](../../../llp/0159-exciting-display-typeface.rfc.md) | Brief, keep/fix/reject lists, legal firewall |

## Frozen knobs (tournament, 2026-08-12)

stroke_width 0.17 · squareness 3.2 · counter_size 1.05 · x_height 0.59 ·
sidebearing 1.15 · cap_height 0.7275 (design-frozen). Defaults not yet
converged: bar_ratio 0.93, overshoot 0.012, joint_relief 0.012,
terminal_angle 0, width 1.0, ascender 0.78 (raised during the first glyph
review), descender −0.19.

## Known-weak glyphs — the honest list

- **s / S**: v8 replaces the ring/bar seams with continuous curved skeletons.
  Review their rounder sweep against the square bowl family in the designer pass.
- **a / g**: v11 opens their counters modestly; the compact bowl/stem
  relationship and g's descender hook still warrant a designer's review.
- **e**: v8 levels the lower terminal and thins the bar to preserve the eye
  while opening the mouth. Eye area is 9px² at 17px in both polarities,
  above the current 8px² floor. V11 adds 6 UPM to each inner radius while
  retaining the level lower lip; the measured 17px eye remains 9px².
- **k / K, Q, 3 5**: v11 lightens the diagonal joins, gives Q a thinner curved
  tail, and replaces 3/5's assembled bowls with continuous curves and level
  inner terminals. Compare against v10 during the next owner/designer review.
- **New accents and symbols**: v10 extends the existing style and passes the
  display ladder. Their optical weight and spacing, especially `& @ %` and
  quote pairs, should join the designer's review. Ring/dieresis details are
  small at the 17px floor. V11 gives @ a stronger outside stroke, opens %/ampersand
  counters, and reduces the size and spacing of curly quotes.
- **Spacing**: v11 is the first authored kerning pass; 569 pairs include accent
  inheritance. V12 extends this to 633 pairs with the new joined/slashed
  letters. Further optical spacing work remains part of Stage 3.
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
- The source-of-truth handover rule (LLP 0164): once a designer edits the
  UFO, skeletons become historical. Generate any second weight BEFORE that.
