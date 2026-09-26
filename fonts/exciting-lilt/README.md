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

**Current drawing: v6 / 0.006.** [V5 / v6 comparison](drawing-review-v6.png) ·
[Native 17–48px proof](coherence-at-size-v6.png) · [Enlarged details](terminal-detail-v6.png) ·
[17px pixels, enlarged](reading-floor-v6.png) · [Spacing study](spacing-study-v6.png) ·
[Measurements](drawing-review-v6.json) · [Preserved v5](versions/v5/README.md) ·
[v4](versions/v4/README.md) · [v3](versions/v3/README.md) · [v2](versions/v2/README.md) · [v1](versions/v1/README.md).

## The concept

Lilt explores a warm **glyphic / flare-serif** voice: round bowls, softly
flared terminals, lighter horizontal strokes, and open forms. This is a deliberate
direction for the alternate, carried across uprights, arms, and diagonals.
The two-storey `a`, curved `R` leg and `Q` tail, single-storey `g`, rising `t`,
and relaxed `y` tail carry the character.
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

## Drawing review: v6

The owner asked for another candidate after a review of Lilt alongside
Exposure Sans Original 04. V6 is a small optical pass within Lilt's warm,
flared direction. It addresses the repeated crossbars in “Getting started”,
“little”, “Battery”, “off” and “Tiffany”, and the congested joins in `@` and `§`.

| Drawing concern | V5 | V6 |
|---|---|---|
| Facing `ff` / `tt` bars | 47 / 53 units apart | 59 / 65, through +12-unit pair spacing |
| Facing `ft` / `tf` bars | 48 / 52 units apart | 58 / 62, through +10-unit pair spacing |
| `f/t` crossbar end thickness | 100 left / 102 right | 94 / 94; the reach, soft crown and corners remain |
| `@` | Overlapping bowl, return and loop; three closed counters | A drawn, continuous return and open spiral; one counter in the inner `a` |
| `§` | Sharp waist turns and a pointed central counter | Rounded turns and a roomier, softly cornered counter |

The [spacing study](spacing-study-v6.png) compares v5, spacing alone, and the
final drawing. Spacing helps separate consecutive bars; reducing the local
swell quiets their repeated horizontal emphasis. The ordinary glyph advances
and bearings stay fixed. The `f/t` outline differences are confined to their
crossbars: the rising `t`, curved exits, `f` head and flared feet are exact v5
drawings. All 2,772 existing kerning pairs stay intact; the four new pairs and
their accented `t` derivatives add 25, for **2,797 pairs**.

The new `@` resolves the pointed overlap at the lower exit and draws the inner
bowl into its return. Its inner counter grows by **18.9%**. `§` keeps its soft
free ends, eases the two waist turns, and opens its central counter by **14.2%**.
Both retain their advances and bounding boxes. Beyond `f/t/@/§` and their
derived forms (`ţ/ť/ț/ſ`), every mapped outline is byte-identical to v5,
including the established `a/e/g/Q/R`, figures and round punctuation.

The [revision checks](../../scripts/fonts/exciting_lilt/review_v6.py) verify
those boundaries, inherited kerning, all 3,844 ASCII letter/figure pairs, and
the complete frozen v5 archive. Format, normalization, marks, clocks, contours,
16-phase counter floors, and deterministic builds also pass. These are
subtle changes in a display candidate: **17px remains the inherited minimum**,
not approval for an everyday text role. Owner comparison and physical-device
review remain open.

V5's binaries, editable UFO, original drawing source, license, reports and
specimens are preserved with an exact hash manifest in
[versions/v5](versions/v5/README.md). Its documented rebuild reproduces all
three binary formats and the UFO byte for byte; all six historical review
artifacts also reproduce exactly.

## Drawing review: v5

*Historical: the complete v5 source, binaries and evidence are preserved in
[versions/v5](versions/v5/README.md).*

A design review of v4, letter by letter, in running text and in interface
layouts, found the flared voice unfinished in a few places rather than wrong.
V5 is a consistency and rhythm pass inside the same direction.

| Drawing concern | V4 | V5 |
|---|---|---|
| Curved free ends (`c e s a r f t j g y`, `C G J S`, `2 3 5 6 9`, `? ß £ § &`) | Flat cuts beside flared uprights | Soft crown and a long, restrained flare: about +14 units, ~15% (uprights ~29%) |
| Comma and quotes | Square-topped wedge beside a round period | Round head shared with the period and i dot |
| `Q` tail | Straight bar pushed into the counter | Grows from the bowl's lower stroke and sweeps right like `R`'s leg; soft end |
| `o` / `O` side strokes | 139 / 148 (c/e 127, C/G 136) | 131 / 138 |
| Capital sidebearings | H 57 at the waist, like n (55) | Straight sides +20, round +8, open/diagonal +6 (H 77, O 42, A/V 9) |
| Slovak `Ľ` | Side caron past the arm, read as L’ | Caron beside the stem, inside the letter |

The upright terminal (`finish()` in [terminals.py](../../scripts/fonts/exciting_lilt/terminals.py))
trims a stroke and re-enters along its tangent; on a curving stroke that
leaves a barb on the concave side. Curved exits therefore use a new
`flare()`: the cut's two corners slide outward along the cut, the adjoining
curves keep their far ends and handles so the swell is spread over the whole
approach, and the face takes the uprights' shallow crown and small round
corners. The counter side spreads 5 units and the outer side 9, so apertures
keep their v4 openings. Every cut is still named explicitly in
[build.py](../../scripts/fonts/exciting_lilt/build.py).

`CAPITAL_ROOM` in `build.py` records each capital's added sidebearings;
`C`, `J` and `S` absorb the few units their flared ends gained, and `S`
stays balanced (34/34). Lowercase, figure and punctuation advances are
unchanged, every clock still measures 2,894 units, and kerning lookups are
identical to v4. All 3,844 ASCII letter/figure pairs remain free of ink
collisions. The 17px counter minima are unchanged except `o`, which opens from
23 to 24 px². [review_v5.py](../../scripts/fonts/exciting_lilt/review_v5.py)
asserts each change and writes the proofs linked above.

Left alone deliberately: the swollen ends of the `f`/`t` crossbars and `E`/`F`
middle arms (v4's owner-approved terminal pass), and the figure advances.
Physical-device review remains open.

## Drawing review: v4

*Historical: v4 binaries and evidence are preserved in [versions/v4](versions/v4/README.md);
its source and UFO are in commit `37cd55e2`.*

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
- 2,797 kerning pairs, including accented inheritance; mark and mark-to-mark GPOS;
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
.venv/fonts/bin/python scripts/fonts/exciting_lilt/review_v6.py
.venv/fonts/bin/python scripts/fonts/exciting_lilt/proof.py
```

If needed, create that environment using `scripts/fonts/bootstrap_font_toolchain.sh`.
`build.py --out /some/directory` builds an isolated copy. Build dependencies are
the repository's existing fontTools, ufoLib2, ufo2ft and skia-pathops stack.
There is no font download step. The scripts read no third-party font data when
building the face. Proofing reads the two existing comparison fonts and the
preserved v1–v5 Lilt binaries. `review_v2.py`, `review_v3.py`, `review_v4.py` and
`review_v5.py` target their archived files and reproduce those historical reviews
independently. All six v5 review artifacts were reproduced byte-identically
during the v6 pass. The [v5 archive](versions/v5/README.md) also provides a
tested rebuild command using its exact source snapshot.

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
| `o` | 24 | 8 |
| `e` | 10 | 8 |
| `A` | 7 | 4 |
| `B`, upper / lower | 13 / 15 | 6 each |
| `8`, upper / lower | 11 / 17 | 6 each |

The `4` is open at the top, so the existing enclosed-triangle test does not
apply. Its shape is included in the visual and confusion-set proofs.
The ladder covers 17, 20, 24, 32, 48, 64, and 96px in both polarities.
The v5/v6 coherence sheet adds 64 native renderer jobs at 17/24/32/48px;
the separate 17px enlargement shows the same pixels at 5× nearest-neighbour.
The 700px detail sheet exposes terminal cuts, corners, and curve transitions.
The colour specimen uses HarfBuzz shaping and FreeType rasterization; it is a
designed composition. The separate ladder uses Expose's actual rasterizer.
Neither is a screenshot of the running OS.

[FontBakery output](fontbakery.txt) and its [summary](fontbakery-summary.json)
record 65 passing checks. The only FAIL is the repository-pinned FontBakery
version being older than upstream; the remaining warnings concern decomposed
side carons and the deliberately drawn soft hyphen (also reported by the
contour-count check). The new `@` no longer appears in the contour warning.
There are no font-content FAILs or tool ERROR/FATAL results.
These warnings are recorded rather than presented as a clean certification.

Engineering checks establish a usable concept; they do not establish an
aesthetic winner or a shipping decision. Owner comparison, physical-device
review, native-language review of extended Latin, and dedicated hinting remain
future production work. The interactive HTML's font and proof links were
statically checked; the render sheets do not stand in for a physical screen.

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
  Lilt v6 crossbar-rhythm and symbol-join section in LLP 0159. Hand-off: none required to
  complete this concept.
