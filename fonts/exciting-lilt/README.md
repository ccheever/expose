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

**Current drawing: v3 / 0.003.** [V2 / v3 comparison](drawing-review-v3.png) ·
[Native 17–48px proof](coherence-at-size-v3.png) · [700px details](terminal-detail-v3.png) ·
[17px pixels, enlarged](reading-floor-v3.png) · [Preserved v2](versions/v2/README.md) ·
[Preserved v1](versions/v1/README.md).

## The concept

Lilt explores a warm **glyphic / flare-serif** voice: round bowls, softly
flared uprights, lighter horizontal strokes, and open forms. This is a deliberate
direction for the alternate, carried consistently across its upright letters.
The two-storey `a`, curved `R` leg, single-storey `g`, rising `t`, and relaxed
`y` tail carry the character.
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

## Drawing review: v3

The owner's v2 review identified a divided alphabet: the pronounced flare in
`H/n/m/h/r/i` sat beside parallel stems in `l/j/f/t`, the `a`, several capitals,
and `1/4`. This pass carries the same drawing language through those letters,
with quieter feet and transitions fitted to each form.

The shared terminal now has a shallow **convex face**, rounded corners, and a
flare confined to the outer 128 units of the upright. A typical end is about
**150 units wide on a 110-unit waist**, down from 170. The long middle of a
stem is calm. Open terminal widths in the built font are measured six units
inside the end, clear of the curved face's single baseline extremum.

| Drawing concern | V2 | V3 |
|---|---|---|
| Typical stem end / waist | 170 / 110 | ≈150 / 110 |
| `l` and `j` uprights | Parallel, 126 / 127 wide | 110-unit waists; matching ≈150-unit heads |
| `B/D/P/R` bowl-side uprights | 128–132 wide | ≈112 at the counters, swelling into the bowl joins |
| `u` | Rotated `n` | Drawn lower bowl with a smooth, weighted right join |
| `a` right sidebearing | 13 | 36 |
| `an` horizontal ink gap, with shaping | 43 | 76 |
| `1` and `4` | Parallel uprights | Modulated uprights; advances remain 651 |

`l/j` keep curved exits, `f` shares the softened foot, and `t` keeps its rising
head while its upright tapers into that head and its lower curve. The `a`
stem flows from the shoulder through a narrower waist into a slightly shorter
tail; its advance increases from 635 to 650. Capitals `B/D/P/R/J/U/M/N/Y`
receive related modulation, including continuous bowl-to-stem contours.
Accented and compound forms inherit the revisions; `ß/Þ/þ/µ` are also brought
into the same construction without overlapping internal flare ends.

The `u` is drawn independently. Its lower right carries more weight, and the
inside of the bowl meets the upright with a vertical tangent. It no longer
inherits the `n` arch's thin entry by rotation.

V2's engineering repairs remain: `b/d/p/q` joins measure 108 units and `g`
110, against 128 on the far bowl side; the `g` bowl reaches −12; `S` retains
26/26 sidebearings; and `k/K/R/G` retain continuous junctions. The open `c/e/s`
drawings, the `e` eye, eight other digits, colon, `Q`, and deferred `$/@/§`
are unchanged. Kerning lookups and mapped coverage are unchanged. Attached
accents overlap the curved terminals slightly so grid rounding cannot leave
a floating or self-intersecting attachment.

[Measured results](drawing-review-v3.json) and
[the design record](../../llp/0159-exciting-display-typeface.rfc.md#lilt-v3-coherence-review)
make the revision inspectable. The [v2 evidence](versions/v2/README.md) and
its source at commit `75d02777` remain available for comparison.
This is a coherence pass on an alternate concept; selection as the OS's
signature voice remains an owner design judgment.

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
.venv/fonts/bin/python scripts/fonts/exciting_lilt/review_v3.py
.venv/fonts/bin/python scripts/fonts/exciting_lilt/proof.py
```

If needed, create that environment using `scripts/fonts/bootstrap_font_toolchain.sh`.
`build.py --out /some/directory` builds an isolated copy. Build dependencies are
the repository's existing fontTools, ufoLib2, ufo2ft and skia-pathops stack.
There is no font download step. The scripts read no third-party font data when
building the face. Proofing reads the two existing comparison fonts and the
preserved v1 and v2 Lilt binaries. `review_v2.py` targets the archived v2
files and can still reproduce the earlier review independently.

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
The v2/v3 coherence sheet adds 64 native renderer jobs at 17/24/32/48px;
the separate 17px enlargement shows the same pixels at 5× nearest-neighbour.
The 700px detail sheet exposes terminal cuts, corners, and curve transitions.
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

Scope: `fonts/exciting-lilt/` and `scripts/fonts/exciting_lilt/`, using the
existing shared contour and rasterization gates. The existing Exciting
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
  Lilt v3 coherence-review section in LLP 0159. Hand-off: none required to
  complete this concept.
