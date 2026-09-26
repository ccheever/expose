# Exposure Sans Original 07

*Superseded by [Original 08](../original-08/README.md), which keeps everything
here except the plain `l`: at the owner's request 08 restores the footed `l`.*

A new candidate in the quiet original sans family. The review behind it asked
one question: is the face boring enough? Its letters are. A few details were
not: the default `l` had a foot, the parentheses were heavy and tall, the `C`
curled at its lower end, and the punctuation was undersized next to every
reference UI face. 07 returns the upright `l` to a plain stem and gives the
punctuation ordinary size and weight. That means round, larger dots; round-headed
commas and quotes; dashes at the letters' horizontal weight; parentheses on the
brackets' height that taper instead of swelling; and brackets at a stem-like
weight. It also smooths `C` and `G`. The previous
[Original 06](../original-06/README.md) sources and binaries are preserved.
This is an original drawing under the [MIT license](LICENSE.txt), with no
third-party font outlines in its source or build.

[Download the family and editable sources](ExposureSansOriginal-07.zip) ·
[Plain l](plain-l-06-07.png) · [Punctuation through the weights](punctuation-06-07.png) ·
[Parentheses, brackets, C and G](fences-06-07.png) · [Reading](reading-06-07.png) ·
[Native upright](native-06-07.png) · [Native italic](native-italic-06-07.png)

## What the review found

The 06 drawing was compared glyph by glyph with SF Text (optical size 17),
Helvetica Neue and the Inter-derived V2 at matched x-height, then in running
text at 16px, 1× and 2×. The reference fonts are measurements, not sources.

- **The default `l` was a signature.** The 64-unit foot added in 05 shows on
  every `l` in “little”, “still”, “Illinois” and “all”. LLP 0092 rules
  disambiguation forms out of the text face ("noticeable is disqualifying");
  SF, Helvetica and Inter all draw a plain stem. The footed form stays in
  `ss01`.
- **Punctuation was undersized.** The Regular period was 92 units, 1.07 stems;
  SF Text, Helvetica and V2 measure 127, 111 and 129 (1.31–1.50 stems). The Bold
  period was 124×115, 0.86 of its own stem and not round, and the Bold `i` dot
  144×100. Commas and quotes were 217 units tall against 257–278, with square
  heads beside the round period. Accent dots were 81–88 against 104–120. At
  12–16px, “9:41 a.m.” read faint.
- **The parentheses swelled.** Their horizontal section grew from 86 at the waist
  to 115 near the ends. SF and Helvetica thin to 76 and 69 there. They
  stood 1,030 units tall against 931 for Exposure's own brackets and 894–928
  for the references, so “(and/or)” set darker than its words.
- **Brackets and dashes were light.** Bracket verticals were 0.80 of a stem
  (references 0.94–0.97). The hyphen and dashes were lighter than the letters'
  own horizontals: 66 against 73 in Regular, 94 against 104 in Bold.
- **Two curves bent the wrong way.** Just before `C`'s lower terminal, the inner
  curve turned up and back (an S-bend of 16–21° in all four masters), so the end
  read as a beak. `€ Є Э ©` share it. `G`'s bowl reversed where it met the stem
  (Regular and Italic) and had a 2–5 unit notch on its outer corner.
- **The heavy `! ¡ ? ¿` dots sat 12–14 units off their strokes' axis.** 06
  centred the glyphs' boxes, not the dots on their strokes.

## Drawing changes

| | 06 | 07 |
|---|---|---|
| Default upright `l` | 64-unit foot, advance 268 / 316 | plain stem on `n`'s sidebearings, 222 / 266 |
| Period, colon, `!?¡¿·ŀ` dots | 92 / 124×115 | 112 / 158, round |
| `i j` dot · dot above · dieresis · dot below | 92×87 · 88 · 81×85 · 86 (Regular) | 104 · 104 · 98 · 98 (Bold 150 · 150 · 138 · 138) |
| Comma and quote heads | square, 92 / 124×115 | round, the period's dot |
| `. , : ;` advance | 248 / 258 | 268 / 292 |
| Parentheses | −216…814, swell 86 → 115 at the ends | −169…762 (the brackets'), taper 86 → 70 |
| Bracket vertical | 69 / 115 | 81 / 136 |
| Hyphen, en, em, soft hyphen | 66 / 94 thick | 73 / 104, the horizontals' weight |
| `C € Є Э ©` lower terminal · `G` join | S-bend · reversal and notch | one-way curves |

Values are Regular / Bold. Medium and Semibold interpolate; the italics
follow along their slant.

**A plain `l`.** `l ľ ŀ ł ļ` take the 04 plain stem, placed on `n`'s stem
sidebearings (68 Regular, 61 Bold), and `ĺ ḷ ḹ` follow. The upright `l`
advance becomes 222 / 266, from 268 / 316. The side-caron `ľ` keeps its room.
`ss01` still selects the barred `I` and the longer footed `l`. The italic keeps
its footed `l`: there it is part of the cursive construction, not a
disambiguation form.

**Round, larger dots.** Every dot is a circle: the punctuation dots, `i j`,
the combining and spacing dots above, the dieresis (its two dots spread to keep
88 / 80 units of white between them) and the dot below. Baseline punctuation keeps its
sidebearings and grows its advance. Tabular `. , :` keep 280 units, so every
`HH:MM` clock still measures 2,640. The `ŀ` dot keeps its distance from the
stem. The heavy `! ¡ ? ¿` dots move 12–14 units onto their strokes' axis.
Marks stacked at fixed offsets on a dieresis or dot above rise with it:
Greek `ΐ ΰ ῒ ῗ ῢ ῧ ΅ ῭ ῁`, Pinyin `ǖ ǘ ǚ ǜ`, and `ǟ ǡ ȫ ȱ ḯ`, 29 composites
per master. Anchored marks follow moved mark-to-mark anchors. Bold `Ṥ Ṧ` now
reach 1161, so the Windows clipping ascent rises from 1160 to 1170. Line spacing
is unchanged, because `USE_TYPO_METRICS` keeps it on the 953 / −237 typo
metrics.

**Round-headed commas and quotes.** The comma keeps 06's tail, scaled with the
head (×1.22 / ×1.27), and its square head becomes the period's round dot: the
tail's outer edge rises into the head's right side with a vertical tangent.
`, ; ‚ „ ’ ” ‘ “` share the drawing. Commas keep the period's advance, and
quotes keep both sidebearings (`’ ‘` 224 → 248, `” “` 398 → 446 in Regular).

**Tapered parentheses.** Each edge is a circular arc from a stem-weight waist
to ends cut square to a 34° tangent. The ends are 70 / 116 units thick, the
curve is 212 / 268 wide instead of 274 / 347, and the parentheses span the
brackets' −169…762. The advances (332 / 384) are unchanged.

**Fences and dashes.** Bracket verticals thicken toward the counter (69 → 81,
115 → 136). The arms keep their weight and the outer edges and advances stay put.
The hyphen, soft hyphen, en and em dash thicken about their centres to 73 /
104. Minus and the other math operators are unchanged.

**Smooth `C` and `G`.** The handle beside `C`'s inner lower terminal now
leaves square to the terminal cut, so the inner curve turns one way into the
end. `€ Є Э ©` and every composed `C` (`Ç Ć Č Ĉ Ċ С`) follow. `G`'s inner
handle at the stem turns to 225° in Regular and Italic, and its outer notch
is removed.

**Kerning.** `“A` and `‘A` were kerned (−48 / −54) while `A”` and `A’` were
not; the mirrored pairs are added. No other pair changes. Re-centring the
Bold `! ¡` touches no kerned pair.

Nothing else moves. `n`, `H`, the round letters, figures, `s S § & @ / −`, the
`ss01` alternates, groups and feature code keep their 06 geometry.

## Use and scope

Eight static styles are available as TTF, OTF and WOFF2: Regular, Medium,
Semibold, Bold and the four matching italics. Separate upright and italic
variable TTF/WOFF2 files cover `wght` 400–700. The family is named
**Exposure Sans Original 07**, version **0.007**, so it coexists with 06.

```css
@font-face {
  font-family: "Exposure Original 07";
  src: url("ExposureSansOriginal07-Variable.woff2") format("woff2");
  font-weight: 400 700;
  font-style: normal;
}
@font-face {
  font-family: "Exposure Original 07";
  src: url("ExposureSansOriginal07-Italic-Variable.woff2") format("woff2");
  font-weight: 400 700;
  font-style: italic;
}
```

All styles retain 1,093 mapped characters: Latin/Vietnamese, modern and
polytonic Greek, and the documented core Cyrillic set. X-height 535, capitals
710, ascenders 734, the 953/−237/0 hhea/typo line metrics, features, and
2,640-unit tabular clocks are unchanged. Text with periods, commas, quotes or
`l` sets slightly differently: punctuation a little wider, `l` narrower.
Static TTFs are autohinted; variable files are unhinted. The product
renderer ignores those hints.

## Evidence

- [Source checks](source-validation.json) cover integer geometry, compatible
  masters and detached-accent clearance. They keep the 05 invariants (inset
  caron, smooth heavy `s/S`) and 06's (stem letters, `Ŀ`, centred heavy
  punctuation), and add 07's: plain `l`, dot sizes, comma heads and
  advances, parenthesis height and taper, bracket and dash weights, no
  S-bend in `C € Є Э © G`, and the `A` quote kerning.
- [Revision audit](revision-validation.json) proves every changed source
  record belongs to a named category. That is 81 / 81 / 74 / 74 records across
  Regular, Bold, Italic and Bold Italic. Only the two `A` pairs are added to kerning,
  and groups, features and the `ss01` alternates are untouched.
- [Full validation](validation.json) covers all 28 binaries, coverage,
  canonical normalization, mark stacks, localized forms, 1,440 tabular times
  and 169 tabular pairs per style, 26 variable outline instances (plain `l` at
  every weight), 13,312 counter renders, contour integrity and line clearance.
- [Webfont equivalence](webfont-validation.json) and the
  [portable build check](portable-build-check.json) confirm all 28 files
  rebuild byte for byte from the four UFO masters and two designspaces.
- [Proof metadata](comparison-06-07.json) records font and harness hashes and
  192 native renderer comparisons at 12, 14, 16 and 18px in both polarities.
- [FontBakery](fontbakery-summary.json) reports the same counts as 06. The only
  failure is the repository-pinned tool's version check.

These are measurements and drawing judgments. They do not establish faster
reading, native-reader approval or physical-device acceptance. The product
continues to embed its existing font; this candidate does not accept or
promote the Draft font RFC.

## Sources and reproduction

The [four UFO masters and two designspaces](sources/) are authoritative.
[derive_from_06.py](../../../scripts/fonts/exposure_original_v7/derive_from_06.py)
records the one-time derivation in [derivation-report.json](derivation-report.json):
every dot, comma, fence, dash and curve edit with before/after measurements,
the restacked marks and the added kerning. Rerunning it overwrites the 07 UFOs;
normal rebuilds only read them.

```sh
.venv/fonts/bin/python scripts/fonts/exposure_original_v7/source_checks.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v7/revision_checks.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v7/build.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v7/validate.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v7/compare_06_07.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v7/fontbakery_check.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v7/package.py
```

The archive includes the compiler and exact dependency versions. See
[REBUILD.md](REBUILD.md) for the standalone build.
