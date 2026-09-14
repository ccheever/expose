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

**Current drawing: v4 / 0.004.** [V3 / v4 comparison](drawing-review-v4.png) ·
[Native 17–48px proof](coherence-at-size-v4.png) · [700px details](terminal-detail-v4.png) ·
[17px pixels, enlarged](reading-floor-v4.png) · [Focused g comparison](specimen.html#g-review) ·
[Preserved v3](versions/v3/README.md) · [v2](versions/v2/README.md) · [v1](versions/v1/README.md).

## The concept

Lilt explores a warm **glyphic / flare-serif** voice: round bowls, softly
flared terminals, lighter horizontal strokes, and open forms. This is a deliberate
direction for the alternate, carried across uprights, arms, and diagonals.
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

## Drawing review: v4

The owner supplied Fable’s review of v3 and asked for one more consistency
pass. The remaining square horizontal and diagonal ends now share the
uprights’ soft terminal language. Fuller straight strokes bring the colour of
whole words closer to their round letters. The flare stays restrained.

| Drawing concern | V3 | V4 |
|---|---|---|
| Typical upright waist / end | 110 / ≈150 | 120 / ≈155 |
| `o` side strokes | 139 | 139, unchanged |
| `n/m/h` shoulder-side stroke at half x-height | 117.2 | 127.2 |
| `B/D/P/R` uprights at their counters | 112 | 122 |
| Free horizontal and diagonal ends | Square cuts | Soft crowns and fitted flares |
| `g` head / waist | ≈150 / 110 | ≈150 / 120 |
| `g` outer head projection beyond its waist | 20 | 15 |
| `a` right sidebearing | 36 | 36 |

The free arms of `E/F/L/T/Z`, the `7` head, and the `1` base are finished,
along with `I/z`, the `f/t/4` crossbars, `G`’s inner bar, and the free bars of
`2/5`. Top and baseline arms swell inward so their alignment lines remain
steady. The horizontal strokes retain their lighter weight.

Free diagonal ends in `v/w/x/y/A/V/W/X/Y/K/k`, plus the `7` foot and `4` head,
receive individually selected spreads and transition lengths. Their curves
follow the stroke’s own tangents; they are not upright caps pasted onto
slanted stems. The original outline coordinates name each free cut explicitly
in [build.py](../../scripts/fonts/exciting_lilt/build.py), with the curve fitting
in [terminals.py](../../scripts/fonts/exciting_lilt/terminals.py). Meetings and
vertices are not free ends. Existing drawn curved exits remain. Outer tips are
fitted to the existing spacing: all 3,844 ASCII letter/figure pairs clear one
another with native shaping, including repeated `xx` and `YY`.

The 128-unit upright transitions retain their shallow convex faces and soft
corners. A built standard end measures 154.4 units six units inside the crown;
its waist is 120. The end-to-waist difference falls from about 40 to 35 units,
even as the straight strokes gain weight. Custom `l/j/f/t/a`, bowled capitals,
`J/U/M/N/Y`, figures, and compound forms carry the fuller waists too.

The `g` head stays at v3’s width while its upright fills out, reducing its
one-sided outer projection by five units. It looks quieter in the enlarged
and native-renderer proofs. **Physical-device inspection remains pending**:
no phone was attached locally during this pass. The
[focused comparison](specimen.html#g-review) supplies 17/24/48px words and an
enlarged `g` for that review, with a background toggle.

Previous repairs hold. `b/d/p/q` now join at 118 units and `g` at 120, still
lighter than the 128-unit far bowl sides. The `g` bowl reaches −12; `S` stays
26/26; `k/K/R/G` remain continuous; the `u` retains its drawn, weighted return;
and `a` keeps its 36-unit right sidebearing (`an` has a 74-unit ink gap).
All advances, mapped coverage, and kerning lookups are identical to v3.
`c/e/s/o`, `0/3/6/8/9`, colon, `Q`, and deferred `$/@/§` keep their exact
outlines. Derived long-s clears the whole revised f crossbar, and the A-ogonek
anchor overlaps its curved foot so grid rounding leaves a clean attachment.

[Measured results](drawing-review-v4.json) and
[the design record](../../llp/0159-exciting-display-typeface.rfc.md#lilt-v4-terminal-and-colour-review)
make the revision inspectable. The [v3 binaries and evidence](versions/v3/README.md)
are preserved, with source and UFO in commit `3f2ae4e7`. The drawing is ready
for comparison in its intended product roles; selection as the OS’s signature
voice remains an owner design judgment.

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
.venv/fonts/bin/python scripts/fonts/exciting_lilt/review_v4.py
.venv/fonts/bin/python scripts/fonts/exciting_lilt/proof.py
```

If needed, create that environment using `scripts/fonts/bootstrap_font_toolchain.sh`.
`build.py --out /some/directory` builds an isolated copy. Build dependencies are
the repository's existing fontTools, ufoLib2, ufo2ft and skia-pathops stack.
There is no font download step. The scripts read no third-party font data when
building the face. Proofing reads the two existing comparison fonts and the
preserved v1–v3 Lilt binaries. `review_v2.py` and `review_v3.py` target
their archived files and reproduce those historical reviews independently.
All six v3 review artifacts were reproduced byte-identically during this pass.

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
The v3/v4 coherence sheet adds 64 native renderer jobs at 17/24/32/48px;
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
  Lilt v4 terminal-and-colour review section in LLP 0159. Hand-off: none required to
  complete this concept.
