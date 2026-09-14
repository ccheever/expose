# Exposure Sans Original 02

**Preserved baseline.** The current original family is [Original 03](../original-03/README.md). This page documents the 02 delivery; its font binaries remain unchanged. Original 01 is retired from active comparisons.

An original sans for quiet everyday text, refined around phone UI sizes.

[Try the font](specimen.html) · [Product comparisons](comparisons/index.html) ·
[Download the family](ExposureSansOriginal-02.zip) ·
[Variable TTF](ExposureSansOriginal02-Variable.ttf)

## What changed

Original 02 keeps the restrained shoulders, two-storey a, returning g, open 4,
slightly sustained curves and ascenders above the capitals. It replaces the
first version's fixed outside dimensions with two optical masters. Bold gains
width, its counters have more room, and its joins and horizontal strokes are
lighter relative to the main stems. Medium and Semibold are interpolated from
those masters, as is every intermediate value on the weight axis.

The following measurements are from the delivered TrueType outlines, in em:

| Property | Original 01 Regular | Original 02 Regular | Original 01 Bold | Original 02 Bold |
|---|---:|---:|---:|---:|
| x-height | .520 | .535 | .520 | .535 |
| n vertical stem | .078 | .086 | .126 | .144 |
| e crossbar | .069 | .073 | .110 | .094 |
| n counter | .292 | .276 | .196 | .202 |
| n advance | .584 | .584 | .584 | .612 |
| hhea line box | 1.260 | 1.190 | 1.260 | 1.190 |

[Full measurements](measurements.json) include V2 at optical size 14, plus the
reference settings used to match x-height and vertical-stem darkness. V2 is
.535645 in x-height, .086426/.143904 in stem width, and 1.190430 in line height.

The i, l and I are centered independently in both masters. Kerning changes with
weight, including Av, Ay, ry, y-period and figure pairs. The @ gains weight in
its enclosing stroke as well as its inner letter. The r and f now have modest
angled terminals; Q has a shorter curved tail, 9 has its own drawing, g has a
more contained return, and the ampersand has a larger upper eye and longer arm.
Superscripts and fraction figures are drawn at their intended small size.
Ordinals use a heavier optical drawing with uniform scaling; ©, ® and ™ have
their own small lettering and weight progression.

## Use

The family is named **Exposure Sans Original 02** so it can coexist with
Original 01 and the Inter-derived Exposure Sans studies.

- **Variable:** TTF and WOFF2, `wght` 400–700.
- **Static:** Regular 400, Medium 500, Semibold 600 and Bold 700, each in TTF,
  OTF and WOFF2.
- **Sources:** two compatible UFO masters and a designspace in [sources/](sources/).

Install either the variable TTF or the four static TTFs in a desktop font
manager. For a website:

```css
@font-face {
  font-family: "Exposure Original 02";
  src: url("ExposureSansOriginal02-Variable.woff2") format("woff2");
  font-weight: 400 700;
  font-style: normal;
}
body { font-family: "Exposure Original 02", sans-serif; }
```

Use Regular for body text, Medium for labels, and Semibold or Bold for hierarchy.
Native spacing is intended for text. `tnum` supplies 590-unit figures and
280-unit colon/decimal punctuation; `zero` selects a slashed zero; `ss01`
selects distinct I/l forms. These alternates stay off by default.

The 1,000-unit em retains 710-unit capitals and 734-unit ascenders. Hhea and
typographic metrics are 953 / −237 / 0. This deliberately brings the line box
close to V2: the residual difference is less than .008px at 18px. Ink and accent
clearance use separate Windows metrics of 1040 / 290. Width changes can still
change wrapping; line-box compatibility is not a promise of identical layout.

There are **477 mapped characters**: printable ASCII, Latin-1, Latin Extended-A,
selected additional Latin, combining marks, punctuation, currencies and arrows.
There is no italic or non-Latin design in this family.

## Evidence

The first step was to render Original 01 in the same unchanged product scenes
used for V1–V4, at 1× and 2× in both polarities. The static reference uses the
actual Regular, Medium, Semibold and Bold files. Original 02 uses its variable
font in the same compositor. The [comparison page](comparisons/index.html)
contains these settings and reading scenes plus the larger detail sheets.

The [evaluation record](evaluation/README.md) separates the preliminary
x-height ladder from two held-out passages. It preserves blinded A/B images,
both presentation orders, identical-image and degraded controls, raw judge
responses, and the shared tournament aggregator's output. The ladder tested
520, 527, 535, 542 and 550 after weight correction. Neighboring heights tied;
535 was selected to match the reference size, not because a precise optimum
was demonstrated. Held-out comparisons include both nominal settings and V2
matched to the new x-height and n stem.

The held-out results are mixed: 80 actual typeface judgments tied and 16 were
decisive. One judge sometimes preferred Original 02 to V2, but also preferred
Original 01's lighter Bold for quietness and color. The other judge tied all
actual typeface comparisons. Both passed the controls. This supports keeping
the visual judgment open rather than claiming an overall aesthetic win.

[Validation](validation.json) checks every glyph in all fourteen binaries,
262 NFC/NFD equivalences per static weight, stacked accents, real kerning,
alternates, all 1,440 clock times and 169 tabular pairs. Thirteen weights across
the variable axis pass contour checks and maintain centered i/l/I spacing.
Two UFO masters, the designspace and all fourteen binaries rebuild byte for byte.

The product-rasterizer counter test covers o, e, A, B and 8 at 12, 14, 16 and
20px, both polarities, and all sixteen quarter-pixel origins: 2,560 renders.
At its tightest 12px phase, Bold e retains 1.955 pixel² of background and an
eligible pixel with 82.7% background, versus 1.218 pixel² and 62.4% in Original
01. These are engineering survival measurements, not reading scores.

The three [FontBakery runs](fontbakery-summary.json) have 531 passing checks,
zero failures/errors, and 18 warnings. Remaining warnings concern the drawn
soft hyphen and manual inspection of flattened side carons. The product backend's
35 tests pass, including selection of actual static reference weights.

Static TTFs have natural-mode autohinting at 8–40px; the variable font is
unhinted. The product renderer does not execute hints. The designed specimen
and atlases use HarfBuzz/FreeType; the comparison scenes and small-text ballots
use Expose's actual unhinted rasterizer. These are rendered proofs, not physical
device photographs or measured human reading tests. The interactive HTML has
static asset and JavaScript checks; no connected browser was available for a
live interaction check.

## Sources and reproduction

The 02 drawing and build environment are preserved in the downloadable archive
under `build-source/` and at repository commit `fcc80a4d`. That historical
builder used `drawing.py` plus Regular/Bold JSON coordinate inputs. They have
been retired from the active source tree. The original 02 generated UFOs
remain in [sources/](sources/) as a frozen record.

**For ongoing edits, use the four authoritative UFO masters and compiler in
[Original 03](../original-03/README.md#sources-and-reproduction).** Building 03
reads those files and never regenerates or overwrites them from Python/JSON.

To reproduce historical 02, use an isolated checkout of `fcc80a4d` and its
`scripts/fonts/exposure_original_v2/build.py` and `validate.py`. The preserved
archive also contains that version's coordinate inputs and build scripts;
the complete historical workflow uses the repository's font and Rust tools.
Its byte-for-byte validation applies to the original 02 toolchain and sources.

The current evaluation JSON was reanalyzed on 2026-09-14 with the shared
24-decisive-vote / 8-per-connecting-edge reporting floor. It withholds rankings
for sparse evidence. Font binaries, proof images and raw judge responses were
not changed. The archive includes this correction; the original delivery is
recoverable from `fcc80a4d`.

Original 01 and 02 use the repository's [MIT license](LICENSE.txt). V2 is a
modified Inter by Rasmus Andersson and The Inter Project Authors, © 2016,
[SIL OFL 1.1](comparisons/reference/Inter-OFL.txt); its WOFF2 in the comparison
folder is solely a reference. The historical scene's unchanged footer credits
that reference, not the provenance of our original drawings.

This is the preserved 02 candidate baseline. V2 remains the product's embedded font.
Design context: [LLP 0092](../../../llp/0092-exposure-sans-system-font.rfc.md#original-02-optical-masters)
and [LLP 0158](../../../llp/0158-derived-typeface-attribution.principle.md).
