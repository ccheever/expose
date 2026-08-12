# Exciting — Stage 2 Designer Handoff Package

Prepared 2026-08-12 at the end of Stage 1 (parametric construction), per
[LLP 0164 Part 6](../../../llp/0164-exciting-build-runbook.plan.md).

**Provenance:** every outline here was generated from original skeleton
coordinates in `../skeletons/`. No Chicago, Charcoal, ChicagoFLF, or any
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
| `Exciting-Regular.ufo` | Full parametric output, 72 glyphs, source of truth AFTER handoff |
| `Exciting-Regular.ttf` | Built binary at the frozen knob set |
| `specimen-grid.png` | Labeled specimen sheet across the display ladder, both polarities |
| `gates-full-v1.json` | Gate results: all hard gates pass (fontbakery SKIP — crashes on this font, tracked below) |
| `../skeletons/` + `../config/build-config.json` | Skeleton source and frozen knob values — diff any designer change against regenerated output |
| `../tournament/SUMMARY.md` | What was tried, what won, why, with caveats |
| `../decisions.md` | The frozen-knob log with full rationale |
| [LLP 0159](../../../llp/0159-exciting-display-typeface.rfc.md) | Brief, keep/fix/reject lists, legal firewall |

## Frozen knobs (tournament, 2026-08-12)

stroke_width 0.17 · squareness 3.2 · counter_size 1.05 · x_height 0.59 ·
sidebearing 1.15 · cap_height 0.7275 (design-frozen). Defaults not yet
converged: bar_ratio 0.93, overshoot 0.012, joint_relief 0.012,
terminal_angle 0, width 1.0, ascender 0.75, descender −0.19.

## Known-weak glyphs — the honest list

- **s / S**: connected and legible but mechanically constructed from six
  quadrants; the spine has stepped transitions and the aperture terminals are
  crude. The single most designer-needy glyph.
- **a**: two-story structure works; upper aperture and bar relationship need
  a designer's eye; counters run tight at 17px.
- **e**: eye sits exactly at the 6px counter floor at 17px; bar height was
  lowered to 0.40·XH to pass — wants optical rebalancing.
- **g**: single-story (ring + descender hook), serviceable; the hook and
  ring join could carry more character.
- **k / K**: arms now attach solidly but the joint geometry is blunt.
- **2 3 5**: quadrant-built spines/bowls read slightly lumpy at 96px.
- **Q**: tail is a plain diagonal slash; wants a drawn tail.
- **Diagonal caps (A V W X Y)**: horizontal-cut terminals produce angular
  corner details — deliberate Chicago-adjacent flavor, but a designer should
  own the final cut angles (`terminal_angle` knob is unconverged).

## Engineering notes for whoever runs the pipeline next

- Build: `source .venv/fonts/bin/activate && python3
  scripts/fonts/exciting/build_exciting.py all --id <id> [--glyphs a,b,...]`
- Gates: `python3 scripts/fonts/exciting/gates.py --font <ttf> --stages ...`
- Harness renders through the SHIPPING rasterizer (`font-harness` feature of
  `expose-backend-headless`); deterministic, hashes in each manifest.
- fontbakery crashes on the full font (`[] 0%` — see
  `../reports/fontbakery-full-v1.txt`); gate reports SKIP, not PASS.
  Diagnose before Stage 2 sign-off. It passed on the 29-glyph control build.
- The source-of-truth handover rule (LLP 0164): once a designer edits the
  UFO, skeletons become historical. Generate any second weight BEFORE that.
