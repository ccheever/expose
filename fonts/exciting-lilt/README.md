# Exciting Lilt

**An original display typeface, drawn from scratch for Expose.** Every outline
comes from the coordinate source in this repository. No existing font outlines,
bitmaps, Exciting skeletons, or traced references are inputs to the build.

The companion used in the proofs is **Exposure Sans V2, a modified version of
Inter**, created by Rasmus Andersson and The Inter Project Authors, copyright
(c) 2016 The Inter Project Authors, under the SIL Open Font License 1.1.
Its [license](../exposure-sans/versions/OFL.txt) stays with its existing binary.
It supplies supporting text and a comparison, never source outlines for Lilt.

[**Open the interactive specimen**](specimen.html) · [**View the specimen image**](specimen.png) ·
[**Download TTF**](ExcitingLilt-Bold.ttf) · [OTF](ExcitingLilt-Bold.otf) · [WOFF2](ExcitingLilt-Bold.woff2)

**Current drawing: v2 / 0.002.** [Before/after proof](drawing-review-v2.png) ·
[Native 17–48px comparison](joins-at-size-v2.png) · [Preserved v1](versions/v1/README.md).

## The concept

Lilt gives the OS a warm, sculptural voice: round bowls, flared uprights,
lighter horizontal strokes, and open forms. The two-storey `a`, curved `R` leg,
single-storey `g`, rising `t`, and relaxed `y` tail carry the character.
The intent is a confident welcome and a calm, clear alert.

The 716-unit cap height aligns with the current system sans's V2 proportions;
the 548-unit lowercase is generous without filling the entire cap height.
One Bold weight (700), upright, **17px and above**. Use native kerning and zero
tracking to start. The existing Exciting's −0.03em display tracking is not
automatically appropriate for this drawing.

This is an **alternate concept**, not the next version of Exciting v15 and not
the selected product font. It deliberately explores a different construction
and visual direction under the owner's 2026-09-14 from-scratch brief.
The [brief and rationale](../../llp/0159-exciting-display-typeface.rfc.md#alternate-concept-exciting-lilt)
record that scope separately from the current Exciting runbook.

## Drawing review: v2

The owner's review found doubled bowl joins and a flare too restrained to give
the face a distinct voice at ordinary display sizes. V2 redraws the attachments
as open arcs that taper into the stem, strengthens the flare, and shares the
written arch construction across `n/m/h`, with related forms in `u/r`.
The default stem has 170-unit ends and a 110-unit waist: about three times the
original end-to-waist difference. The native-size comparison shows the effect
at 24–48px as well as the 17px reading floor.

| Drawing concern | V1 | V2 |
|---|---|---|
| `b/d/p/q` join at half x-height | 153 units | 111 units; far bowl side stays 128 |
| `g` join at half x-height | 162 units | 113 units; far bowl side 128 |
| `g` bowl bottom | +8 | −12, matching round overshoot |
| `S` left / right sidebearing | 17 / 35 | 26 / 26 |
| `e` crossbar | 69 units | 58 units, centre raised 3.5 units |
| `e` smallest counter at 17px | 8px² | 10px² in both polarities |

The `a` has a curved tail and 26 units more advance; `c/e/s` have more open
apertures. The `k/K` attachments overlap the stem properly, and `R/G` have
continuous contours through the former steps. Digit, colon, `t/l/Q`, and
low-priority `$/@/§` outlines and advances are byte-identical to v1. Kerning
lookups are unchanged; mark anchors are regenerated for the revised drawings.

[Measured results](drawing-review-v2.json) and
[the design record](../../llp/0159-exciting-display-typeface.rfc.md#lilt-v2-drawing-review)
make the changes inspectable. This is a stronger visual hypothesis for the same
role; choosing its voice remains a design judgment.

## What is included

- 351 mapped characters / 352 glyphs: complete printable ASCII and Latin-1,
  selected extended Latin, Romanian comma accents, combining marks, currency,
  punctuation, and arrows. No claim of complete Unicode or global script coverage.
- All ten digits have a 651-unit advance; a centred 290-unit colon makes every
  `HH:MM` clock 2,894 units wide. Digits and colons receive no pair kerning.
- 2,772 kerning pairs, including accented inheritance; mark and mark-to-mark GPOS;
  dot removal before above marks on `i/j`; native side carons, ogoneks, and
  Latvian comma forms. NFC/NFD equivalents shape identically.
- Installable TTF and OTF, browser WOFF2, and an editable
  [UFO](ExcitingLilt-Bold.ufo). The Python coordinates remain the source of truth;
  rebuilding overwrites the generated UFO and binaries.
- The repository's [MIT license](LICENSE.txt), also carried in the font metadata.

## Build and check

From the repository root, using the existing font environment:

```sh
.venv/fonts/bin/python scripts/fonts/exciting_lilt/build.py
.venv/fonts/bin/python scripts/fonts/exciting_lilt/validate.py
.venv/fonts/bin/python scripts/fonts/exciting_lilt/review_v2.py
.venv/fonts/bin/python scripts/fonts/exciting_lilt/proof.py
```

If needed, create that environment using `scripts/fonts/bootstrap_font_toolchain.sh`.
`build.py --out /some/directory` builds an isolated copy. Build dependencies are
the repository's existing fontTools, ufoLib2, ufo2ft and skia-pathops stack.
There is no font download step. The scripts read no third-party font data when
building the face. Proofing reads the two existing comparison fonts and the
preserved v1 Lilt binary.

## Evidence

[Validation report](validation.json) · [build hashes](build-report.json) ·
[glyph atlas](glyph-atlas.png) · [shipping-renderer ladder](renderer-ladder.png)

The validation checks all three output formats, line-metric clearance,
canonical normalization, mark stacks, real GPOS adjustments, all 1,440 clock
times, all 121 digit/colon pairs, contour integrity, composite contour support,
and byte-identical rebuilds of TTF, OTF, WOFF2, and UFO.

At 17px through the shipping rasterizer, across all 16 quarter-pixel x/y
positions, the minimum enclosed backgrounds in **both** polarities are:

| Glyph | Minimum area, px² | Existing admission floor |
|---|---:|---:|
| `o` | 23 | 8 |
| `e` | 10 | 8 |
| `A` | 7 | 4 |
| `B`, upper / lower | 13 / 15 | 6 each |
| `8`, upper / lower | 11 / 17 | 6 each |

The `4` is open at the top, so the existing enclosed-triangle test does not
apply. Its shape is included in the visual and confusion-set proofs.
The ladder covers 17, 20, 24, 32, 48, 64, and 96px in both polarities.
The colour specimen uses HarfBuzz shaping and FreeType rasterization; it is a
designed composition. The separate ladder uses Expose's actual rasterizer.
Neither is a screenshot of the running OS.

[FontBakery output](fontbakery.txt) and its [summary](fontbakery-summary.json)
record 65 passing checks. The only FAIL is the repository-pinned FontBakery
version being older than upstream; the remaining warnings concern decomposed
side carons, the deliberately drawn soft hyphen, and atypical contour counts
(the connected `@` construction). There are no font-content FAILs or tool errors.
These warnings are recorded rather than presented as a clean certification.

Engineering checks establish a usable concept; they do not establish an
aesthetic winner or a shipping decision. Owner comparison, physical-device
review, native-language review of extended Latin, and dedicated hinting remain
future production work. The interactive HTML was statically checked; no
connected browser was available for an automated browser interaction pass.

## Design context

Scope: `fonts/exciting-lilt/` and `scripts/fonts/exciting_lilt/`, with v1's
composite resolution in the shared contour gate. The existing Exciting
outlines and product font selection stay separate.

- Governing documents: [LLP 0159](../../llp/0159-exciting-display-typeface.rfc.md)
  (display role, Draft); [LLP 0092](../../llp/0092-exposure-sans-system-font.rfc.md)
  (quiet system counterpart, Draft); [LLP 0158](../../llp/0158-derived-typeface-attribution.principle.md)
  (attribution, Active). These are root-level corpus documents, not entries in a
  `foundation/` or `current/` overlay.
- Constraints: [LLP 0159#where-it-is-used](../../llp/0159-exciting-display-typeface.rfc.md#where-it-is-used),
  [#scope](../../llp/0159-exciting-display-typeface.rfc.md#scope), and
  [LLP 0158#required-surfaces](../../llp/0158-derived-typeface-attribution.principle.md#required-surfaces).
- Rationale: [LLP 0092#where-the-character-goes-instead](../../llp/0092-exposure-sans-system-font.rfc.md#where-the-character-goes-instead).
  The owner's fresh-concept request permits a separate visual direction; it does
  not promote this concept or mark the existing designer checkpoints complete.
- Open questions: owner preference, non-Latin fallback, physical-size review,
  and locale-specific polish. Document updates: the alternate-concept and
  Lilt v2 drawing-review sections in LLP 0159. Hand-off: none required to
  complete this concept.
