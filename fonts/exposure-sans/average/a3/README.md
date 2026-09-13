# Exposure Sans A3

**Derived from Inter by Rasmus Andersson and The Inter Project Authors,
© 2016, SIL OFL 1.1.** Keep [OFL.txt](OFL.txt) with the fonts. Helvetica and
San Francisco are visual references; Inter remains the sole outline source.

[Compare A2 and A3](index.html) · [Variable TTF](ExposureSans-A3.ttf) ·
[Regular](ExposureSans-A3-Regular.ttf) · [Medium](ExposureSans-A3-Medium.ttf) ·
[Semibold](ExposureSans-A3-SemiBold.ttf) · [Bold](ExposureSans-A3-Bold.ttf)

A3 responds to the request for a restrained move toward Helvetica and San
Francisco, making the face less obviously Inter while keeping ordinary text
quiet. It builds on A2's entire upright alphabet, including Latin, Greek,
Cyrillic, figures, marks and punctuation.

## What changes

- Lowercase is slightly smaller relative to capitals. At Regular/Text,
  x-height moves from 0.53125 to 0.52686 em, about a 0.8% reduction. Capital
  height stays 0.71484 em. Display x-height moves from 0.51904 to 0.51709 em.
- The remaining diagonal cuts on `c`, `e` and `s` become level at Regular.
  `c`'s ends extend a little; `e`'s lower exit lifts modestly.
- `a` has a slightly more developed curved exit, `r` a less flared shoulder,
  and `t`/`f` more upright hook cuts.
- Dots become subtly squarer with soft corners. This carries through `i`,
  `j`, dotted accents and punctuation via components. Dot extrema and tangent
  directions stay fixed during the contour edit.

The proportion change samples a slightly later part of Inter's coordinated
optical design: +2.6 source optical units at Text and +1.2 at Display, relative
to A2. This changes counters, stroke design, spacing and positioning together;
it is not a vertical squash of the lowercase. No global tracking compression
is added. Contour edits taper at the weight extremes. Alternate constructions
retain their own design rather than receiving guessed point-index edits.

## Comparison and controls

`FORM=0` reconstructs A2 and `FORM=100` gives A3. Unlike A2's original contour
experiment, this comparison intentionally changes proportions and spacing,
so wrapping can differ. The left paragraph, contour overlays and raster sheets
load the preserved A2 binary directly. The font retains the previous
half-unit tolerance for weight/optical variation compression; FORM deltas use
zero-error compression. Small reconstruction differences are recorded in
[verification.json](verification.json).

Weight spans 100–900, optical size 14–32. Typographic line metrics remain
stable. Source coverage, language features, kerning and number features remain
available. A1 and A2 are preserved as separate candidates. The proof includes
editable text, UI samples, glyph overlays, script specimens, and reference
panels using original Inter/Geist and local system/Helvetica fonts.

## Reproduction and validation

```sh
.venv/fonts/bin/python scripts/fonts/build_exposure_average.py --edition A3
.venv/fonts/bin/python scripts/fonts/test_exposure_grotesque.py
.venv/fonts/bin/python scripts/fonts/proof_exposure_average.py --edition A3
```

The build uses the pinned [Inter source](../sources/README.md). Add
`--output <directory>` for an independent build. [Manifest](manifest.json),
[glyph inventory](glyph-inventory.json), [geometry and shaping verification](verification.json),
[browser checks](browser-verification.json), and [reproducibility](reproducibility.json)
record the artifacts and checks. Geometry checks distinguish overlaps already
present in A2 from overlaps in unmodified Inter at the newly sampled optical
positions. Four additional overlap contours in `y`, `n.sups`, `u.sups` and
`nine.sups.ss01` are independently reproduced from that upstream source; they
are retained rather than attributed to the new contour edits. This is the same
contour-level overlap policy as the previous study, with the source comparison
made explicit for the changed optical design.

The checks cover 54 shaping axis locations and 9,123 glyph/location geometry
samples. All 2,937 glyphs remain available. The A2 control is exact at
Regular/Text; its maximum sampled reconstruction difference elsewhere is
1.475/2048 em. The largest measured change in the test strings' total advance
is 2.54%, including feature-selected small figures. Browser checks confirm
loaded fonts, editable mirrored text, the FORM control and a mobile layout
without horizontal overflow.

[Reading 1×](renderer-light-1x.png) · [Reading 2×](renderer-light-2x.png) ·
[Reading dark 1×](renderer-dark-1x.png) · [Reading dark 2×](renderer-dark-2x.png)

[Alphabet 1×](alphabet-light-1x.png) · [Alphabet 2×](alphabet-light-2x.png) ·
[Alphabet dark 1×](alphabet-dark-1x.png) · [Alphabet dark 2×](alphabet-dark-2x.png)

Raster sheets use the existing local Expose font harness, with the same
settings on both sides. [Render provenance](renders.json) records the binary
and image hashes; this harness can contain independent worktree changes.

A3 is an upright design candidate. It has not been promoted into the product;
V2 remains embedded. This is a visual and engineering study, not a measured
reading improvement, independent redraw of every glyph, native-script design
review, italic family or complete production certification.
