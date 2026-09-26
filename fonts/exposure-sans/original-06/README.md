# Exposure Sans Original 06

A new candidate in the quiet original sans family. It puts the stem letters
`i l I j` on the same sidebearings as `n` and `H`, centres the heavy master's
dot punctuation, bars, quotes, figure `9` and dot accents inside their
advances, gives the heavy parentheses and slashes Regular's room, repairs
`Ŀ`, and restores the advance of the heavy polytonic Greek capitals. The
previous [Original 05](../original-05/README.md) sources and binaries are
preserved. This is an original drawing under the [MIT license](LICENSE.txt),
with no third-party font outlines in its source or build.

[Download the family and editable sources](ExposureSansOriginal-06.zip) ·
[Stem spacing](spacing-05-06.png) · [Italic spacing](spacing-italic-05-06.png) ·
[Centering through the weights](centering-05-06.png) · [Reading](reading-05-06.png) ·
[Native upright](native-05-06.png) · [Native italic](native-italic-05-06.png)

## What the review found

The 05 drawing was measured letter by letter against its own references.
Outlines are consistent: stems, horizontals and overshoots agree to a unit or
two across the alphabet. The spacing and the heavy master's symbol placement
were not.

- `i` sat 11 units looser than the `n` stem on each side in Regular and 8 in
  Bold; `l` 14 looser on its stem side; `I` 11 and 7 looser than `H`. In
  “Illinois”, “still”, “will” and “Lily” the stem letters floated.
- The heavy dots kept Regular's left sidebearing while growing 32 units
  wider, so Bold `. , : ; … ! ' "` sat 11–19 units right of centre, and the
  Bold `9` 6 units right. Medium and Semibold inherited part of the drift.
- Bold hyphen, dashes, minus, equal and not signs grew upward only, rising
  14 units; the middle dot 12; the closing quotes rose 12 while the opening
  quotes dropped 12; the tilde dropped 16. The Bold dieresis and dot accents
  grew rightward by 8.
- Bold parentheses ended 9 units past their advance on the inner side
  (Regular 45); Bold slashes 4 past on both sides (Regular 23).
- `Ŀ` had a 458-unit advance around a 563-unit `L` in Regular, and its `L`
  sat 140 units left of the origin in Bold. Bold capitals with a breathing or
  tonos (`Ἁ Ἀ Ά Ὑ …`) kept Regular-sized advances and overlapped the next
  letter by 27–37 units.

## Drawing changes

**Stem letters on the n / H standard.** `i ı I` move onto the `n` and `H`
stem sidebearings (68/68 and 76/76 in Regular, 61/61 and 68/68 in Bold), `l`
and `l.ss01` take `n`'s stem side, and `j` and dotless `j` take `i`'s. The
`ij` and `IJ` ligatures, the Latin, Greek and Cyrillic composites of these
letters (60 per master), `ĺ ļ ľ ł ŀ ḷ ḹ` and the italic masters follow.
Text with these letters sets slightly narrower: `i` 250 → 228, `l` 282 →
268 and `I` 260 → 238 in Regular; 282 → 266, 330 → 316 and 294 → 280 in
Bold. The only kerning pairs that touch these letters (`r` + `i`) already
matched `r` + `n` and are unchanged.

**A centred heavy master.** Bold period, comma, colon, semicolon, middle
dot, ellipsis, exclamation marks, straight quotes and their tabular forms
move 10–19 units left so each sits centred; Regular's exclamation marks move
7 units the other way for the same reason. The Bold `9` and its tabular form
move 6 left. The combining dieresis, dot above and comma below, the tonos
and the spacing dieresis and dot accent move 6–8 left in Bold, which
re-centres about 90 composed letters. Bars and quotes are re-centred
vertically on Regular's centres: hyphen, dashes, minus, equal and not signs
−14, middle dot −12, colon and semicolon upper dots −12, opening quotes +12,
closing quotes −12, tilde +16, underscore −13. Kerning pairs that involve a
re-centred glyph are compensated by the same shift, so tuned pair gaps stay
put and only unkerned neighbours gain from the centring. Bold Italic carries
the same corrections along its slant.

**Room for heavy parentheses and slashes.** Bold `( )` gain 39 units on
their inner side (advance 345 → 384) and Bold `/ \` 22 units on each side
(449 → 493). Bold Italic follows.

**Repairs.** `Ŀ` is `L`'s outline with its dot where it was relative to the
stem, on `L`'s advance, in all four masters. The heavy polytonic capitals
repeat Regular's advance shortfall on the heavy base (26 upright and 26
italic composites, +32 to +46 units).

Nothing else moves. `n`, `H`, the round letters, figures, `s/S`, `§`, `&`,
`@`, the `l` foot, the inset `Ľ` caron and the `ss01` alternates keep their
05 geometry to the unit; groups and feature code are unchanged.

## Use and scope

Eight static styles are available as TTF, OTF and WOFF2: Regular, Medium,
Semibold, Bold and the four matching italics. Separate upright and italic
variable TTF/WOFF2 files cover `wght` 400–700. The family is named
**Exposure Sans Original 06**, version **0.006**, so it coexists with 05.

```css
@font-face {
  font-family: "Exposure Original 06";
  src: url("ExposureSansOriginal06-Variable.woff2") format("woff2");
  font-weight: 400 700;
  font-style: normal;
}
@font-face {
  font-family: "Exposure Original 06";
  src: url("ExposureSansOriginal06-Italic-Variable.woff2") format("woff2");
  font-weight: 400 700;
  font-style: italic;
}
```

All styles retain 1,093 mapped characters: Latin/Vietnamese, modern and
polytonic Greek, and the documented core Cyrillic set. X-height 535, capitals
710, ascenders 734, the 953/−237/0 hhea/typo line metrics, features, and
2,640-unit tabular clocks are unchanged. Static TTFs are autohinted;
variable files are unhinted. The product renderer ignores those hints.

## Evidence

- [Source checks](source-validation.json) exercise integer geometry,
  compatible masters, detached accent clearance, the 05 invariants (inset
  caron, `l` foot, smooth heavy `s/S`), and the 06 ones: stem letters on the
  `n`/`H` sidebearings, `ij`/`IJ` spacing, `Ŀ` on `L`'s outline and advance,
  centred heavy punctuation, bars at Regular's centres, quote alignment,
  parenthesis and slash room, centred dieresis and dot accents.
- [Revision audit](revision-validation.json) proves every changed source
  record belongs to a named category (stem-spacing family, centring edits and
  their composites, repairs, polytonic advances), that no kerning pair was
  added or removed and every changed value touches a re-centred glyph, and
  that groups, features and the barred `I` alternate are untouched.
- [Full validation](validation.json) covers all 28 binaries, coverage,
  canonical normalization, mark stacks, Serbian/Macedonian localized forms,
  1,440 tabular times and 169 tabular pairs per style, 26 variable outline
  instances, 13,312 counter renders, `Ŀ` and the polytonic advances, and the
  centred stem letters and heavy punctuation in the binaries.
- [Webfont equivalence](webfont-validation.json) checks that all ten WOFF2
  files retain their TTF's exact outline coordinates, advances, names, layout
  and variation data.
- [Portable build check](portable-build-check.json) records all 28 files
  rebuilding byte for byte from the four authoritative UFO masters and two
  designspaces in an extracted-package layout outside the repository.
- [Proof metadata](comparison-05-06.json) records font/harness hashes and 192
  native renderer comparisons at 12, 14, 16 and 18px in both polarities.
- [FontBakery](fontbakery-summary.json) reports the same counts as 05. All
  failures are the repository-pinned tool's version freshness check; there
  are no font-data failures or errors.

These are measurements and drawing judgments. They do not establish faster
reading, native-reader approval or physical-device acceptance. The product
continues to embed its existing font; this candidate does not accept or
promote the Draft font RFC.

## Sources and reproduction

The [four UFO masters and two designspaces](sources/) are authoritative.
[derive_from_05.py](../../../scripts/fonts/exposure_original_v6/derive_from_05.py)
records the one-time derivation in [derivation-report.json](derivation-report.json):
every shift, every dependent glyph, the kerning compensation and the
before/after measurements. Rerunning it overwrites the 06 UFOs; normal
rebuilds only read them.

```sh
.venv/fonts/bin/python scripts/fonts/exposure_original_v6/source_checks.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v6/revision_checks.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v6/build.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v6/validate.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v6/compare_05_06.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v6/fontbakery_check.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v6/package.py
```

The archive includes the compiler and exact dependency versions. See
[REBUILD.md](REBUILD.md) for the standalone build.
