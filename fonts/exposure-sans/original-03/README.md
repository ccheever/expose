# Exposure Sans Original 03

A quiet original sans, with upright and italic styles and a larger everyday language repertoire.

[Try the family](specimen.html) · [Specimen image](specimen.png) ·
[Product comparisons](comparisons/index.html) · [Download](ExposureSansOriginal-03.zip)

## This revision

Original 03 continues the successful 02 Regular proportions: a 535-unit
x-height, 710-unit capitals, 734-unit ascenders and an 86-unit vertical stem.
The restrained t, a exit and shoulders remain. Bold retains its independent
144-unit stems and wider advances, with more relief in the e, m/n shoulders
and @. The @ is smaller and keeps its inner eye open; Bold Ж/ж has lighter joins. Its word space narrows from 260 to 248 units.

The italic is a separate pair of masters at 10 degrees, with a single-storey
a, descending f, footed l, contained g return, and rounded Cyrillic running
forms. Bold Italic has its own A counter correction for small raster sizes.
Medium and Semibold interpolate within each style. This is eight named
styles and two continuous `wght` 400–700 fonts.

Four integer-coordinate UFO masters are the source of truth. The compiler
reads them, checks compatibility and leaves them unchanged. The old path-string
JSON masters and glyph-generating Python are retired from the active source
tree. Attached accents remain editable components where practical; selected
continuous attached-mark contours are retained as outlines.

## Coverage and shaping

All eight styles map **1,093 characters**, up from 477 in Original 02.
The [character list](character-set.json) is the exact inventory.

- Latin-1 and Latin Extended-A, additional Latin letters, punctuation,
  figures, currencies and arrows inherited or extended from 02.
- Vietnamese: all 144 uppercase/lowercase vowel-and-tone combinations,
  Đ/đ, the đồng sign, hook above, dot below, and attached O/U horns.
  Compound accents have separate attachment positions. U/ư horns project
  beyond the stem for small-text distinction; [16/18px controls](vietnamese-horn-final.png)
  compare them with deliberately unhorned spellings.
- Modern Greek and polytonic Greek letters, with breathing marks, tonos,
  diaeresis, perispomeni, iota subscript and standalone accent signs.
- Cyrillic U+0400–U+045F, Ukrainian Ґ/ґ, and additional canonically composed
  letters. This covers the alphabets of Russian, Ukrainian, Belarusian,
  Bulgarian, Serbian and Macedonian. It is **not all extended Cyrillic**.
- Serbian and Macedonian italic `locl` alternatives, selected through the
  text's language tag. The [localization proof](cyrillic-localization.png)
  explicitly sets those tags, including Macedonian ѓ and decomposed г + acute.

HarfBuzz checks precomposed and decomposed spellings, including canonical
Greek aliases. `mark` and `mkmk` place combining marks; `ccmp` removes dots
from i/j before above accents. Weight-specific kerning extends to script
pairs and accent inheritance. `tnum` keeps clocks and numerical columns
fixed; `ss01` selects distinct I/l forms; `zero` selects the slashed zero.

This is a defined language expansion, not parity with V2's entire inventory.
There is no optical-size axis. V2 remains embedded in Expose.

## Use

Install either the two variable TTFs or the eight static TTFs. OTF is an
alternative desktop format; WOFF2 is provided for the web. The family name is
**Exposure Sans Original 03**, so it can coexist with earlier studies.

```css
@font-face {
  font-family: "Exposure Original 03";
  src: url("ExposureSansOriginal03-Variable.woff2") format("woff2");
  font-weight: 400 700;
  font-style: normal;
}
@font-face {
  font-family: "Exposure Original 03";
  src: url("ExposureSansOriginal03-Italic-Variable.woff2") format("woff2");
  font-weight: 400 700;
  font-style: italic;
}
body {
  font-family: "Exposure Original 03", sans-serif;
  font-synthesis: none;
}
```

Set the appropriate HTML `lang` for language-specific forms, for example
`<em lang="sr">Београд</em>`. Regular suits body text; Medium, Semibold and
Bold provide progressively stronger hierarchy. Italic is available throughout
that range.

Hhea and typographic metrics remain **953 / −237 / 0**, a 1.190em line box,
close to V2's 1.190430em. Windows ink-clearance metrics are 1160 / 290 to
accommodate the expanded accent repertoire. These are separate from line
spacing. Tall accent stacks can exceed the nominal line box. Use
**1.45em as the demonstrated starting point** for passages with stacked accents;
the 1.19em stress proof shows strong interline crowding. Changed advances and italic
forms can change wrapping.

## Evidence

The [validation report](validation.json) passes all 28 binaries, 728 NFC/NFD
pairs per style, 26 variable outline instances, 12,288 counter rasters and a
byte-for-byte rebuild. At 12px, Bold e retains at least 2.578 pixel² of
background across tested origins; this is a counter-survival measure, not
a reading-performance score. [Source checks](source-validation.json)
cover compatible integer-coordinate masters and above-accent collisions.
[Measurements](measurements.json) compare 02, 03 and V2. The review record and
remaining limitations are in [reviews/README.md](reviews/README.md).

FontBakery records 1,062 passes and zero failures/errors across the three
export groups. The 31 warnings concern a deliberately drawn soft hyphen,
flattened side carons requiring manual inspection, and the contour-count
heuristic for the two-eyed beta. See [fontbakery-summary.json](fontbakery-summary.json)
and the full reports for skipped checks and warning details.

The [native renderer ladder](renderer-ladder.png) and multilingual sheets
cover 12–18px in both polarities. Designed specimens and atlases use HarfBuzz
and unhinted FreeType. Identical 1×/2× product scenes use Expose's actual
compositor and preserve the 02 and V2 references. Original 01 is superseded
and is no longer an active comparator.

Static TTFs contain natural-mode autohinting for 8–40px. Variable fonts are
unhinted; the product renderer does not interpret hints. These are rendered
proofs, not device photographs or measured human reading-speed results.
The available bench had no verified camera setup for a device photo pass.
Production promotion remains a separate decision.

## Sources and reproduction

Edit the four UFOs and two designspaces in [sources/](sources/) using a
UFO-capable font editor. Keep endpoint contour/point and component ordering
compatible. All outline points, anchors, advances and component positions
are integers. Building never redraws or writes back to these sources.

From the repository root, using the font environment:

```sh
.venv/fonts/bin/python scripts/fonts/exposure_original_v3/source_checks.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v3/build.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v3/validate.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v3/measure.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v3/proof.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v3/review_proofs.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v3/product_proof.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v3/package.py
```

`build.py --out /some/directory` creates an isolated export; `--source` selects
another compatible source directory. `--quick` omits hinting and OTF exports
for local iteration. The archive includes the compiler, four source masters,
proofs and review evidence. The full workflow uses this repository's existing
font and Rust toolchain. The point-pen authoring session was programmatic;
no GUI font-editor review is claimed.

For an extracted ZIP, see [REBUILD.md](REBUILD.md) for the standalone font compiler.

[The standalone package rebuild](portable-build-check.json) also reproduces
all 28 binaries outside the repository.

No third-party typeface outline is a build input. Original 03 continues our
Original 02 UFOs with original script and italic drawings. Both use the
repository's [MIT license](LICENSE.txt). The V2 comparison is derived from
Inter by Rasmus Andersson and The Inter Project Authors, © 2016,
[SIL OFL 1.1](comparisons/reference/Inter-OFL.txt).

Orthographic references informed the repertoire and mark conventions, not
the contours: [Unicode Greek](https://www.unicode.org/charts/PDF/U0370.pdf),
[Greek Extended](https://www.unicode.org/charts/PDF/U1F00.pdf),
[Cyrillic](https://www.unicode.org/charts/PDF/U0400.pdf),
[Donny Trương's Vietnamese diacritical details](https://vietnamesetypography.com/diacritical-details/),
[Glyphs' multiple-anchor guidance](https://glyphsapp.com/learn/advanced-diacritics-multiple-anchors),
and [Nostalgic Dolphin's Serbian italic discussion](https://nostalgicdolphin.com/blog-post-3/).
