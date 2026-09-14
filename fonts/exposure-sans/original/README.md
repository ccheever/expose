# Exposure Sans Original

**Superseded.** Original 01 is preserved as a historical study. The active original family is [Original 03](../original-03/README.md), developed from the corrected Original 02 masters. Do not use 01 as an active tournament comparator.

**An original typeface for quiet, everyday reading, with a little individuality.**
Every outline is drawn from new coordinates. No existing font, traced alphabet,
Inter outline or Exciting/Lilt drawing is a build input.

[**Try the interactive specimen**](specimen.html) · [**View the specimen**](specimen.png) ·
[**Download the family**](ExposureSansOriginal-01.zip) · [**Regular TTF**](ExposureSansOriginal-Regular.ttf)

## The drawing

The brief is the same as Exposure Sans: stay out of the content's way, with
just enough individuality to feel like itself. Familiar grotesque forms carry
the text; gently sustained curves, relaxed shoulders and the small exit on
`a` give it a little character. The two-storey `a`, returning `g`, open four,
modest stroke contrast and even spacing serve ordinary reading.

The design uses a 1,000-unit em, 520-unit lowercase and 710-unit capitals.
Regular, Medium, Semibold and Bold have separately controlled vertical,
horizontal and diagonal strokes. They are four real upright fonts. In this
first original family, italics, variable axes and non-Latin scripts remain
future work.

Visual refinements included rebalancing `m` across the weights, preserving
the open `4` in Bold, enlarging the heavy `e` counter, smoothing the section
sign, joining ogoneks and correcting extended-Latin descenders. The designed
specimen puts paragraphs and ordinary interface text before enlarged forms.

## Use

For desktop applications, install the four TTF files. Their family name is
**Exposure Sans Original**. The four OTFs are an alternative desktop format
of the same family. WOFF2 files and working CSS are in the HTML specimen.

Start with Regular for body text, Medium for labels and Semibold for headings.
Use the font's native spacing and kerning. The proof covers 12–28px in the
available Expose renderer; dense captions still merit inspection in their
actual application and display.

Proportional figures are the default. Set `font-variant-numeric: tabular-nums`
on clocks and number columns: all ten figures then advance 590 units, and
colon/decimal punctuation 280 units. `ss01` provides distinct capital `I` and
lowercase `l`; `zero` selects the slashed zero. These are opt-in features.

The character set has **477 mapped characters**, including complete printable
ASCII, Latin-1 and Latin Extended-A, selected additional Latin, combining
marks, punctuation, currency and arrows. See the
[machine-readable character list](character-set.json),
[Regular atlas](glyph-atlas-Regular.png) and [Bold atlas](glyph-atlas-Bold.png).
There are 6,756 GPOS kerning pairs, including accented inheritance; mark and
mark-to-mark positioning; and dot removal for accented `i/j`.

## Sources and reproduction

The editable coordinate source is
[`drawing.py`](../../../scripts/fonts/exposure_original/drawing.py).
The four generated UFOs in [sources/](sources/) can be opened in a font editor.
The coordinates remain the source of truth: rebuilding replaces the UFOs and
binaries. The downloadable archive also includes a copy of the build scripts;
their full workflow runs from this repository using its existing font tools.

From the repository root:

```sh
.venv/fonts/bin/python scripts/fonts/exposure_original/build.py
.venv/fonts/bin/python scripts/fonts/exposure_original/validate.py
.venv/fonts/bin/python scripts/fonts/exposure_original/proof.py
.venv/fonts/bin/python scripts/fonts/exposure_original/package.py
```

If needed, initialize the environment using
`scripts/fonts/bootstrap_font_toolchain.sh`. The build uses the repository's
fontTools, ufoLib2, ufo2ft, skia-pathops and ttfautohint stack. There is no
font download step. `build.py --out /some/directory` makes an isolated copy.

TTF and WOFF2 contain natural-mode ttfautohint instructions from 8–40 ppem,
with the additional x-height increase disabled. OTF carries cubic outlines.
The Expose renderer reads its usual outlines and does not interpret these
TrueType hints; the hinting is for renderers that support it.

## Evidence and limits

[Validation](validation.json) · [Build hashes](build-report.json) ·
[Actual renderer ladder](renderer-ladder.png) ·
[TTF FontBakery report](fontbakery-ttf.txt) · [OTF FontBakery report](fontbakery-otf.txt)

Validation checks every glyph in all twelve binaries for contour integrity,
finite geometry and clipping against the declared line metrics. All 262
supported NFC/NFD decompositions shape identically in each weight. Combining
mark stacks, accent kerning, actual alternate substitutions, 1,440 tabular
clock times and all 169 numeral/punctuation pairs are checked. All twelve
binaries and all four UFOs rebuild byte for byte.

The small-size counter check renders `o e A B 8` at 12, 14, 16 and 20px in
both polarities and all sixteen quarter-pixel origins: **2,560 actual renderer
images**. Every vector-defined counter retains at least half a pixel² of
weighted background and a pixel with at least 50% background. The tightest
12px Bold `e` retains 1.218 pixel² and 62.4% background at its brightest
eligible pixel. These are engineering survival checks, not reading scores.

The separate 50%-ink flood-fill diagnostic has 32 nonclosed/ambiguous cases:
a thin Regular border split across pixels can fall below the threshold and
connect a healthy white counter to the surrounding white area. The report
preserves that diagnostic and uses the vector counter's measured background
to distinguish it from filling in.

FontBakery is run separately on the TTF family and OTF family so the two
formats are not mistaken for duplicate family styles. Its reports retain
warnings about the intentionally drawn soft hyphen and manual inspection of
flattened side carons. The two runs have **444 passing checks, zero failures
or errors, and 16 warnings**; network checks are disabled. The
[summary](fontbakery-summary.json) records exact counts and output hashes.

The specimen PNG uses HarfBuzz and FreeType, and its interface panel is a
designed composition. The ladder uses the available shipping font harness.
The interactive HTML and its assets/scripts are checked statically; no browser
surface was connected for a live interaction test. Owner preference, physical
device review and native-language review of extended Latin remain unmeasured.

## Design context and provenance

The governing brief is [LLP 0092#original-drawing-study](../../../llp/0092-exposure-sans-system-font.rfc.md#original-drawing-study).
The typography attribution rule is [LLP 0158](../../../llp/0158-derived-typeface-attribution.principle.md).
Both live at the corpus root, with no current/foundation overlay in scope.
No new LLP number or review hand-off is required for this separately recorded
owner-directed concept.

This original study is independently named and carries the repository's
[MIT license](LICENSE.txt). It does not change the selected product baseline.
The earlier Exposure Sans V1–V4 and A1–A3 are modified versions of Inter,
created by Rasmus Andersson and The Inter Project Authors, copyright (c) 2016
The Inter Project Authors, under SIL OFL 1.1. Their provenance and licenses
remain with those versions. None of their font data is used here.
