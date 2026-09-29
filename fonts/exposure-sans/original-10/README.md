# Exposure Sans Original 10

Original 09 deferred the capital sharp s `ẞ` and the Indian rupee sign `₹`
because each needed a drawing of its own. Original 10 draws both and changes
nothing else. The previous [Original 09](../original-09/README.md) sources and
binaries are preserved. This is an original drawing under the
[MIT license](LICENSE.txt), with no third-party font outlines in its source or
build.

[Download the family and editable sources](ExposureSansOriginal-10.zip) ·
[Specimen](sharp-s-rupee-10.png) · [Native renders](native-10.png)

## ẞ

German orthography has allowed the capital sharp s since 2017, as in
"STRAẞE" and "GROẞ". Original 10 draws it in the form German type has
settled on:

- `B`'s stem rises into a round shoulder and a flat top at the cap height.
  The shoulder thickens from the bar's weight to the stem's (73 → 86 Regular,
  104 → 144 Bold).
- At the top right a diagonal of `Z`'s weight (88 / 122 across) runs down to
  a lower bowl. It joins the top the way `Z` and `7` do, with a vertical end
  as tall as the bar.
- The bowl meets the diagonal the way the lowercase `ß`'s lower bowl meets its
  upper one: a short vertical cut inside, a notch outside.
- The bowl ends in `ß`'s vertical terminal. The terminal stands clear of the
  stem: 96 units in Regular and 53 in Bold, against `ß`'s 88 and 44, so the
  lower counter stays open.

The advance is 670 / 698 (`B`: 650 / 676), and the sidebearings are `B`'s.
Bold carries 1.48× the Regular ink, between `B` (1.43) and `ß` (1.48). The
mark anchors follow the family's letters.

## ₹

The rupee sign has four parts:

- a top line;
- a bowl with no stem, hanging from the line at `P`'s proportions and
  weights (73 / 104 horizontals, 86 / 144 at the side);
- a second line crossing the bowl;
- a leg from the bowl's closing stroke to the baseline, at `R`'s leg weight
  (80 / 126 across).

The two lines are the family's currency bars, the 56 / 80 of `€` and `¥`. The
second line sits where the three stroke ends on the left (bowl top, line,
bowl bottom) are evenly spaced, 112 / 84 units apart. The advance is
574 / 591. Bold carries 1.45× the Regular ink; the other currency signs range
from 1.43 to 1.49. As with `₽ ₴ ₺`, there are no anchors and no kerning.

## Construction

Both glyphs are drawn in
[derive_from_09.py](../../../scripts/fonts/exposure_original_v10/derive_from_09.py)
from the family's own measurements. Each is a single contour. Every segment is
a cubic, as in the rest of the sources, and Regular and Bold share one point
structure. The italics are the exact 10° shear that 09's italics use for
every edited glyph. SF and V2 were consulted only for the structure each
character takes in a neo-grotesque. No outline was traced or copied, and none
is a build input.

## Use and scope

Eight static styles are available as TTF, OTF and WOFF2: Regular, Medium,
Semibold, Bold and the four italics. Separate upright and italic variable
TTF/WOFF2 files cover `wght` 400–700. The family is named **Exposure Sans
Original 10**, version **0.010**, so it coexists with 09. Coverage grows from
1,107 to 1,109 characters. Metrics, hinting and every other glyph, kerning
pair and feature are 09's; see [Original 09](../original-09/README.md).

## Evidence

- [Revision audit](revision-validation.json): the only records added are
  `ẞ` and `₹`. All 1,146 upright and 1,166 italic glyph records of 09 are
  unchanged, and so are its kerning, groups and features. The audit also
  checks:
  - the italics are exact shears;
  - `ẞ`'s stem is `B`'s, and its opening is at least `ß`'s;
  - `₹`'s lines have `€`'s bar weight;
  - both weight progressions sit within the family's.
- [Full validation](validation.json), [webfont equivalence](webfont-validation.json)
  and the [portable build check](portable-build-check.json):
  - every 09 check;
  - `ẞ` and `₹` shaping in "STRAẞE" and "₹1,299", with one contour each;
  - `ẞ`'s opening in every style;
  - clearances in `ẞE`, `Sẞ`, `₹1`, `₹0` and `1₹`;
  - 26 variable instances and 14,336 counter renders;
  - a byte-for-byte rebuild.
- [Proof metadata](proof-10.json) and [FontBakery](fontbakery-summary.json).

These are rendered proofs, not physical-device photographs or reading studies.
The product continues to embed V2.

## Sources and reproduction

The [four UFO masters and two designspaces](sources/) are authoritative.
[derive_from_09.py](../../../scripts/fonts/exposure_original_v10/derive_from_09.py)
records the one-time derivation in [derivation-report.json](derivation-report.json).

```sh
.venv/fonts/bin/python scripts/fonts/exposure_original_v10/derive_from_09.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v10/revision_checks.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v10/source_checks.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v10/build.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v10/validate.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v10/proof_10.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v10/fontbakery_check.py
.venv/fonts/bin/python scripts/fonts/exposure_original_v10/package.py
```

See [REBUILD.md](REBUILD.md) for the standalone build.
