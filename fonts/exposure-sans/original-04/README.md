# Exposure Sans Original 04

The quiet original sans, corrected in its Bold masters and in the spacing of
letters with open sides. The drawing, proportions, coverage and styles are
those of [Original 03](../original-03/README.md), which is preserved unchanged
as the comparison baseline.

[Native-renderer comparison](native-03-04.png) · [Measurements](comparison-03-04.json) ·
[Validation](validation.json) · [Derivation report](derivation-report.json)

## This revision

A glyph-by-glyph review of 03 at its four weights, in running text and in
interface layouts, found three problems. All of them were measurable.

**Bold diagonals were lighter than Regular's.** Stems grow from 86 units in
Regular to 144 in Bold, but the Bold master kept its diagonals at or below
their Regular width. The Bold N diagonal was 0.47 of a stem (Regular 0.96;
Exposure Sans V2 Bold 0.86). Medium and Semibold interpolate from these
masters, so every weight above Regular had diagonals that got relatively
lighter as the stems got heavier. In Bold and Bold Italic, 04 widens the
straight diagonal strokes of N, M, K, k, z, Z, 2, 7, the 1 flag and A, the
related Ņ, Ŋ, И, м, я, и, Σ, κ, ĸ, Ķ and ķ outlines, and < > ≤ ≥, the arrowheads,
« » ‹ › and the superior-figure flags.

| Diagonal ÷ stem | N | M | K arm | k arm | z | Z | 2 | 7 | A |
|---|---|---|---|---|---|---|---|---|---|
| Regular (unchanged) | 0.96 | 0.95 | 0.90 | 0.81 | 0.97 | 1.03 | 0.92 | 1.01 | 0.95 |
| 03 Semibold | 0.59 | 0.62 | 0.59 | 0.53 | 0.66 | 0.72 | 0.63 | 0.81 | 0.82 |
| 03 Bold | 0.47 | 0.52 | 0.49 | 0.44 | 0.55 | 0.61 | 0.53 | 0.75 | 0.77 |
| 04 Semibold | 0.89 | 0.89 | 0.87 | 0.81 | 0.85 | 0.89 | 0.85 | 0.92 | 0.87 |
| 04 Bold | 0.86 | 0.86 | 0.86 | 0.80 | 0.80 | 0.84 | 0.81 | 0.89 | 0.83 |

Targets follow the Regular master's proportions, damped toward what bold text
faces do: SF Bold measures 0.72–0.91 and V2 Bold 0.83–0.98 on the same strokes.
Straight edges move outward along their normals and their joins are
re-intersected with the neighbouring edges, so every point, handle and
contour keeps its place in the interpolation structure.

**Bold accents were Regular accents.** The acute, grave and double acute
(and their combining forms) were byte-identical in the Regular and Bold
masters, as they were in Italic and Bold Italic. About 200 composed letters
(é, à, ő, Vietnamese tones, Greek tonos) had light marks in Bold. They now
carry 1.33× their Regular area, in line with the other bold marks (dieresis
1.36×, tilde 1.45×). Eleven stacked composites (Ầ ầ Ề ề Ồ ồ and the Greek
capitals with breathing and varia) had their tone mark slid 8–11 units so it
keeps clearing its neighbour.

**Open-sided letters had half the room.** Measured against SF at its text
optical size and against V2, 03's stem and round letters are spaced 8–12
units tighter, a deliberate and even choice. Letters with open or diagonal
sides were 15–38 units tighter: T had 16-unit sidebearings (SF 46), Z 31
(SF 71), and Bold A, V, X and Y had zero or negative ones. Words like
"Tuesday", "Zoom", "TAXI" and "fizz" clumped. 04 gives T, Z, A, V, W, X, Y,
the right sides of C, E, F, K, L and P, S/s, v, w, x, z, k, f and t the
same relative room as the stem letters. Composed letters follow their bases.
Kerned pairs open by half the added room, unkerned pairs by all of it.
H, n, o and every other stem or round letter keep their exact spacing.

| Ink sidebearing | 03 Regular | 04 Regular | 03 Bold | 04 Bold | SF text, R / B |
|---|---|---|---|---|---|
| H (unchanged) | 76 | 76 | 68 | 68 | 91 / 86 |
| T | 16 | 36 | 5 | 30 | 46 / 45 |
| Z | 31 | 54 | 22 | 50 | 71 / 66 |
| A, V | 12 | 19 | 0 | 23 | 34 / 35 |
| z | 34 / 32 | 53 | 26 / 25 | 50 | 67 / 60 |
| E right side | 39 | 56 | 34 | 55 | 70 / 70 |

SF is the owner's direction reference for proportion and rhythm (LLP 0092);
it is measured, never used as an outline input.

Left alone deliberately: the lighter Bold Ж/ж joins (an explicit 03 request),
the squarish counters of Bold s and S, the `a` exit and the x-height, cap
height and line metrics.

## Use

Same eight styles and two `wght` 400–700 variable fonts as 03, under the
family name **Exposure Sans Original 04**, so it can coexist with 03.

```css
@font-face {
  font-family: "Exposure Original 04";
  src: url("ExposureSansOriginal04-Variable.woff2") format("woff2");
  font-weight: 400 700;
  font-style: normal;
}
@font-face {
  font-family: "Exposure Original 04";
  src: url("ExposureSansOriginal04-Italic-Variable.woff2") format("woff2");
  font-weight: 400 700;
  font-style: italic;
}
```

Line metrics are unchanged (hhea and typo 953 / −237 / 0). Respaced letters
have wider advances, so text containing them sets slightly wider than 03 and
can wrap differently. Tabular figures and the 2,640-unit tabular clock are
unchanged.

## Evidence

- [validation.json](validation.json): all 28 binaries, 1,093 characters per
  style, NFC/NFD shaping, localized Serbian/Macedonian forms, marks, kerning,
  1,440 tabular clocks, 26 variable outline instances and 12,288 counter
  renders at 12–20px in both polarities and 16 pixel origins; a byte-for-byte
  rebuild from an extracted-package layout ([portable-build-check.json](portable-build-check.json)).
- [source-validation.json](source-validation.json): integer coordinates,
  compatible masters, and no above-accent collisions in the 573–577
  detached-accent composites of each master.
- [comparison-03-04.json](comparison-03-04.json) and [native-03-04.png](native-03-04.png):
  the measurements above and 72 native shipping-rasterizer renders at 13, 15
  and 17px.
- [fontbakery-summary.json](fontbakery-summary.json): 490/418/154 passes for
  TTF/OTF/variable, identical to 03, with the same soft-hyphen, side-caron and
  contour-count warnings. The only failures are the pinned-tool-version
  check, one per binary.

One small-size trade-off: the heavier Bold A diagonals shrink its 12px counter
from 1.85 to 1.58 px² in the worst of 16 pixel origins, against a 0.5 px²
survival floor. The Bold e is unchanged at 2.58 px².

These are rendered and measured results, not a reading study, device
photographs, native-reader review or a promotion decision. V2 remains the
embedded system font.

## Sources and reproduction

The four UFO masters and two designspaces in [sources/](sources/) are
authoritative. They were produced once from the Original 03 masters by
[derive_from_03.py](../../../scripts/fonts/exposure_original_v4/derive_from_03.py),
which records every stroke target, spacing change and mark shift and writes
[derivation-report.json](derivation-report.json). Edit the UFOs directly from
here on; rerunning the derivation overwrites them.

```sh
.venv/fonts/bin/python scripts/fonts/exposure_original_v4/derive_from_03.py   # provenance only
.venv/fonts/bin/python scripts/fonts/exposure_original_v4/source_checks.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v4/build.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v4/validate.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v4/compare_03_04.py
```

The compiler, geometry export and checks are Original 03's, renamed for this
family. No third-party typeface outline is a build input. MIT license.
