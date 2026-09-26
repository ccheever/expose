# Exposure Sans Original 08

Original 07 with the footed `l` back. After seeing 07's plain `l`, the owner
preferred the foot after all, so the default upright `l` family returns to
Original 06's drawing: a 64-unit curved return on `n`'s stem sidebearings.
Everything else in 08 is 07. That includes the round, fuller punctuation,
round-headed commas and quotes, tapered parentheses, fuller brackets and
dashes, and the smooth `C` and `G`.
The previous [Original 07](../original-07/README.md) sources and binaries are
preserved. This is an original drawing under the [MIT license](LICENSE.txt),
with no third-party font outlines in its source or build.

The same pass added small-size fitting to Expose's own rasterizer; see
[Small sizes](#small-sizes) below. It is a renderer change, so every font it
draws benefits, not only 08.

[Download the family and editable sources](ExposureSansOriginal-08.zip) ·
[Footed l](footed-l-07-08.png) · [Reading](reading-07-08.png) ·
[Small sizes, 1x](small-sizes-08.png) · [Small sizes, enlarged](small-sizes-08-zoom.png) ·
[Italic, accents and symbols](small-sizes-08-italic-stress.png) · [Lilt](small-sizes-lilt.png) ·
[Native upright](native-07-08.png) · [Native italic](native-italic-07-08.png)

## Drawing change

| | 07 | 08 |
|---|---|---|
| Default upright `l` | plain stem, advance 222 / 266 | 06's footed `l`, 268 / 316 |
| `ľ ł ļ` and `ĺ ḷ ḹ` | plain | footed, as in 06 |
| `ŀ` | plain body, round dot | footed body, 07's round 112 / 158 dot where 06 placed its dot; advance 440 / 474 |

Values are Regular / Bold; Medium and Semibold interpolate. `l ľ ł ļ` are
06's records exactly; `ĺ ḷ ḹ` compose the restored `l`. The italic already
used its own footed `l` and is unchanged. `ss01` still selects the barred `I`
and the longer footed alternate. Eight glyph records change in each upright
master and none in the italics. Kerning, groups and features are 07's.

## Small sizes

Expose draws its text with its own CPU rasterizer. Until now that rasterizer
drew every outline exactly as designed. At one device pixel per CSS pixel
and 11–18px, the tops of x-height letters, the baseline and crossbars such as
`e`'s, `H`'s and `t`'s fell between pixel rows, so each rendered as two gray
rows and small text looked soft and uneven.

`product/backend-headless/src/pixel_fit.rs` now fits small text vertically
(slight hinting, per LLP 0006):

- Below 24 device pixels per em, the glyph's baseline, x-height, cap height,
  ascender and descender move to whole device rows. Round overshoot is kept
  only when it is at least half a pixel. The x-height rounds up from 0.4 of a
  row, because small text reads better slightly large than slightly small.
- Each horizontal stroke gets a whole number of rows, at least one, near its
  designed place.
- Everything else is interpolated between those anchors, so curves stay
  continuous and no counter can close.
- Horizontal positions are untouched. Widths, spacing and fractional glyph
  positions stay exactly as designed, which avoids the uneven letterspacing
  full hinting causes.

The fitter measures each face's own reference letters (`x o H O h f p`) and
reads strokes from each glyph's contours, so it works for Exposure Sans V2,
every Original, and Exciting Lilt without per-font data. On the target phones
(about 3 device pixels per point), 17pt text is 50 device pixels, so fitting
only reaches text under about 9pt there. It matters most at 1x and 2x.

The product turns it on by default; `EXPOSE_TEXT_FIT=off` draws unfitted.
The specimen harness stays unfitted unless a job asks for `"fit": "vertical"`,
so every historical proof still reproduces exactly. The harness and product
compositor still produce identical pixels, now with fitting on. The
[small-size sheets](small-sizes-08.png) put unfitted and fitted renders side
by side at 11–18px in all four weights, with
[4x enlargements](small-sizes-08-zoom.png),
[italic, accents, Greek, Cyrillic and symbols](small-sizes-08-italic-stress.png)
and [Lilt at 17–23px](small-sizes-lilt.png).

## Use and scope

Eight static styles are available as TTF, OTF and WOFF2: Regular, Medium,
Semibold, Bold and the four matching italics. Separate upright and italic
variable TTF/WOFF2 files cover `wght` 400–700. The family is named
**Exposure Sans Original 08**, version **0.008**, so it coexists with 07.

All styles retain 1,093 mapped characters, 535-unit x-height, 710-unit
capitals, 734-unit ascenders, the 953/−237/0 line metrics, the 1170/290
Windows clearance and 2,640-unit tabular clocks. Static TTFs are autohinted;
variable files are unhinted. The product rasterizer does not run TrueType
hints; it does its own fitting.

## Evidence

- [Source checks](source-validation.json): compatible masters, detached-accent
  clearance, the footed `l` again (64-unit return, shorter than `ss01`, shared by
  `ľ ļ ŀ`, advances of `ĺ ḷ ḹ`), and every 06 and 07 invariant.
- [Revision audit](revision-validation.json): exactly the eight `l` records
  change in each upright master, four of them byte-identical to 06, and
  nothing else changes.
- [Full validation](validation.json), [webfont equivalence](webfont-validation.json)
  and the [portable build check](portable-build-check.json): all 28 binaries,
  coverage, shaping, marks, clocks, 26 variable instances with the foot at every
  weight, 13,312 counter renders, byte-for-byte rebuild.
- [Proof metadata](comparison-07-08.json): native renders and small-size jobs.
- [FontBakery](fontbakery-summary.json): the same counts as 07.

Rendered proofs, not physical-device photographs or reading studies. The
product continues to embed V2.

## Sources and reproduction

The [four UFO masters and two designspaces](sources/) are authoritative.
[derive_from_07.py](../../../scripts/fonts/exposure_original_v8/derive_from_07.py)
records the one-time derivation in [derivation-report.json](derivation-report.json).

```sh
.venv/fonts/bin/python scripts/fonts/exposure_original_v8/source_checks.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v8/revision_checks.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v8/build.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v8/validate.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v8/compare_07_08.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v8/fontbakery_check.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v8/package.py
```

See [REBUILD.md](REBUILD.md) for the standalone build.
