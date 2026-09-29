# Exposure Sans Original 09

The heavy masters, and the interface details outside basic Latin, catch up
with the rest of the family. A whole-family review of Original 08 beside
Exciting Lilt and against LLP 0092 found the Latin letters sound. The
problems were in the Bold master (Greek, the remaining diagonals and several
marks) and in behaviour 08 had dropped from V2. 09 corrects those and keeps
everything else. The previous [Original 08](../original-08/README.md) sources
and binaries are preserved. This is an original drawing under the
[MIT license](LICENSE.txt), with no third-party font outlines in its source
or build.

[Download the family and editable sources](ExposureSansOriginal-09.zip) ·
[Greek](greek-08-09.png) · [Diagonals](diagonals-08-09.png) ·
[Horns and marks](marks-08-09.png) · [Spacing and kerning](spacing-08-09.png) ·
[Figure colon, case forms, new characters](interface-08-09.png) ·
[Native upright](native-08-09.png) · [Native italic](native-italic-08-09.png)

## Drawing changes

| | 08 | 09 |
|---|---|---|
| Bold `Λ` `Δ` | the diagonals thicken toward the apex (154 → 199 units across); the crotch and the `Δ` counter stop at y = 364 | `A`'s legs in every master; crotch and counter apex at 580 (Bold) and 594 (Regular) |
| Bold `ζ ξ ς` ink (× Regular) | 1.19, 1.19, 1.28 | 1.44, 1.48, 1.48 (`σ` 1.45, `ο` 1.46) |
| Bold diagonals across the stroke (stem 144) | `V` 121 / 114, `W` 116 / 93 / 102 / 113, `X` 116 / 106, `Y` 123 / 114, `v` 119 / 110, `w` 113 / 88, `y` 117 / 112 | `V` 130 / 121, `W` 126 / 106 / 112 / 123, `X` 126 / 116, `Y` 130 / 121, `v` 125 / 116, `w` 119 / 97, `y` 125 / 118 |
| Bold horns (`ơ ư Ơ Ư`) | Regular's 54-unit horn | about 70 units across, grown with the letters |
| Bold hook above, ogonek, cedilla, comma below, breathings (stroke × Regular) | 1.18, 1.11, 1.18, 1.18, 1.10 | 1.38, 1.26, 1.25, 1.30, 1.18–1.21 |
| Cyrillic `м` diagonals | 99 (Regular; `М` 82), 118 (Bold) | 84, 112 |

Bold changes carry through Medium, Semibold and the italics, which in both 08
and 09 are exact 10° shears of the uprights for every glyph edited here.
`Λ` and `Δ` change in every master because the reversed taper was already in
the Regular drawing. Stems, horizontals, figures, spacing of the Latin
alphabet, the footed `l` and every other glyph are 08's.

Straight strokes widen along their normals, as Original 04 did for `N K Z A`.
Curves grow along their normals at the family's own stem and horizontal
weights (86 → 144 and 73 → 104), with the x-height, baseline and descender held
in place. The strokes the review found light were measured by width across
the stroke. The circumflex, caron, breve and ring already progress like the
acute and are unchanged.

## Spacing and kerning

| | 08 | 09 |
|---|---|---|
| `j` stem side (`i`: 71 / 61) | 90 / 79, advance 247 / 284 | 71 / 61, advance 228 / 266; `ĵ ǰ ȷ ј ĳ` follow |
| Ukrainian `її` ink gap | −56 / −90 (dots overlap) | +24 / +26, the four dots evenly spaced: a narrower Cyrillic dieresis, and a Bold `ї ї` kern |
| `ЇЇ` | −46 / −76 | +34 / +26 |
| `γγ` | 29 / 1 | 40 / 30, `γ` on `v`'s sidebearings |
| `VO WO XO YO` | 0, while `OV OW OX OY` were −20 to −29 | the same values as their mirrors, with `Q C G Ö …` and every composite |
| `DA DV DY …` | 0 | `O`'s right-side pairs, for `D Ð Đ Ď Ḍ …` |
| `ox xo ex xe` | 0, while `ov vo ev ve` were −16 | `v`'s values, for `x` and Cyrillic `х` |

Values are Regular / Bold. The upright masters add 2,898 kerning pairs and the
italics 2,935. No 08 value changes, except j's pairs after the ogonek letters
`ą ų į Ą Ų Į` and the opening fences `( [ { ¡ ¿`. There j keeps its 08
position, and `ą Ą` clear its hook by 10 units ("įjungti", "naująją").

## Interface forms and coverage

- **Figure colon.** `calt` swaps a colon between two figures for one centred on
  the figures (353, half their 706-unit height). "9:41" and "16:9" no longer
  set their colon on the baseline; "Note:" still does. With `tnum` the raised
  colon keeps the tabular 280-unit width, so every `HH:MM` still measures
  2,640 units. V2 and SF behave the same way.
- **Case forms.** `case` lifts hyphens and dashes (+70), parentheses, brackets
  and braces (+58), guillemets (+90) and the middle dot (+64) to the capitals'
  centre. It raises `¡ ¿` to the capital height and uses the figure colon, as
  V2 did.
- **New characters (1,093 → 1,107).** `‐ ‑ ‒ ―`: U+2011 is the non-breaking
  hyphen that keeps "Wi‑Fi" together. `ʼ ʻ` are the apostrophe and turned comma
  used as letters. `′ ″` are the straight quote leaned 15°. `№` is `N` with the
  ordinal `o`. `∆` repeats Delta, and U+2126 Ω maps to Omega, which it
  canonically is. `₽ ₴ ₺` are the Russian, Ukrainian and Turkish currency
  signs, built from `P`, a mirrored `S` and a mirrored `J` with the family's
  bars.
- **Deferred.** `₹` and `ẞ` need drawings of their own, not constructions.

## Use and scope

Eight static styles are available as TTF, OTF and WOFF2: Regular, Medium,
Semibold, Bold and the four italics. Separate upright and italic variable
TTF/WOFF2 files cover `wght` 400–700. The family is named **Exposure Sans
Original 09**, version **0.009**, so it coexists with 08.

The 535-unit x-height, 710-unit capitals, 734-unit ascenders, 953/−237/0 line
metrics, 1170/290 Windows clearance and 2,640-unit tabular clocks are 08's.
Static TTFs are autohinted and the variable files are unhinted. The product
rasterizer runs no TrueType hints; it does its own vertical fitting below 24
device pixels per em (see [Original 08](../original-08/README.md#small-sizes)).

## Evidence

- [Revision audit](revision-validation.json): every changed glyph belongs to a
  named 09 correction or is built from one. 08's kerning values stand except
  the listed j pairs. 08's features are kept and extended. The measured
  corrections hold: Bold diagonal widths within 2 units of target, Bold
  `ζ ξ ς` at least 1.40× Regular ink, `Λ`'s foot equal to `A`'s, `j`'s stem on
  `i`'s.
- [Source checks](source-validation.json): compatible masters,
  detached-accent clearance, and every 05–08 invariant.
- [Full validation](validation.json), [webfont equivalence](webfont-validation.json)
  and the [portable build check](portable-build-check.json):
  - all 28 binaries, coverage, shaping and marks;
  - the figure colon, case forms, and the `її ЇЇ γγ` gaps;
  - symmetric round/diagonal kerning;
  - 26 variable instances;
  - 14,336 counter renders, now including `Δ`;
  - a byte-for-byte rebuild.
- [Proof metadata](comparison-08-09.json) and [FontBakery](fontbakery-summary.json).

These are rendered proofs, not physical-device photographs or reading studies.
The product continues to embed V2.

## Sources and reproduction

The [four UFO masters and two designspaces](sources/) are authoritative.
[derive_from_08.py](../../../scripts/fonts/exposure_original_v9/derive_from_08.py)
records the one-time derivation in [derivation-report.json](derivation-report.json);
[stroke_growth.py](../../../scripts/fonts/exposure_original_v9/stroke_growth.py)
and [edge_offsets.py](../../../scripts/fonts/exposure_original_v9/edge_offsets.py)
are its stroke tools.

```sh
.venv/fonts/bin/python scripts/fonts/exposure_original_v9/derive_from_08.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v9/revision_checks.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v9/source_checks.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v9/build.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v9/validate.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v9/compare_08_09.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v9/fontbakery_check.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v9/package.py
```

See [REBUILD.md](REBUILD.md) for the standalone build.
