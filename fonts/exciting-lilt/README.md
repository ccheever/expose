# Exciting Lilt

**An original display typeface, drawn from scratch for Expose.** Every outline
comes from the coordinate source in this repository. No existing font outlines,
bitmaps, Exciting skeletons, or traced references are inputs to the build.

The companion used in the proofs is **Exposure Sans V2, a modified version of
Inter**, created by Rasmus Andersson and The Inter Project Authors, copyright
(c) 2016 The Inter Project Authors, under the SIL Open Font License 1.1.
Its [license](../exposure-sans/versions/OFL.txt) stays with its existing binary.
It supplies supporting text and a comparison, never source outlines for Lilt.
The v10 pairing proofs also set **Exposure Sans Original 10**, an original
drawing for Expose under the MIT license.

[**Open the interactive specimen**](specimen.html) · [**View the specimen image**](specimen.png) ·
**Download Bold** [TTF](ExcitingLilt-Bold.ttf) · [OTF](ExcitingLilt-Bold.otf) · [WOFF2](ExcitingLilt-Bold.woff2) ·
**Semibold** [TTF](ExcitingLilt-Semibold.ttf) · [OTF](ExcitingLilt-Semibold.otf) · [WOFF2](ExcitingLilt-Semibold.woff2)

**Current drawing: v10 / 0.010, in two styles:** Bold and Semibold
([below](#two-styles-semibold-and-bold)). [V9 / v10 comparison](drawing-review-v10.png) ·
[Native 17–48px proof](coherence-at-size-v10.png) · [Enlarged details](terminal-detail-v10.png) ·
[17px pixels, enlarged](reading-floor-v10.png) · [Measurements](drawing-review-v10.json) ·
[Preserved v9](versions/v9/README.md) · [v8](versions/v8/README.md) · [v7](versions/v7/README.md) · [v6](versions/v6/README.md) · [v5](versions/v5/README.md) ·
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
Two weights, Semibold (600) and Bold (700), upright, **17px and above**. Use native kerning and zero
tracking to start. The existing Exciting's −0.03em display tracking is not
automatically appropriate for this drawing.

This is an **alternate concept**, not the next version of Exciting v15 and not
the selected product font. It deliberately explores a different construction
and visual direction under the owner's 2026-09-14 from-scratch brief.
The [brief and rationale](../../llp/0159-exciting-display-typeface.rfc.md#alternate-concept-exciting-lilt)
record that scope separately from the current Exciting runbook.

## Two styles: Semibold and Bold

The owner asked to keep both weights as one family. The heavier v10 drawing is
**Bold** (700); v9's drawing becomes **Semibold** (600). Both are version
0.010 and are built from the one source,
[build.py](../../scripts/fonts/exciting_lilt/build.py). Each style sets its
weight pass (Bold: an 11 × 6 ellipse with 5 units of spacing back; Semibold:
none) and its flare growth. Every v10 redraw goes through `per_style()`, so
Semibold keeps v9's `e`, `A`, `% ‰`, `@`, `&`, `© ® ™`, guillemets, `g`, `ß`,
parentheses, mark heights, `ą`, figures and kerning.

| | Semibold | Bold |
|---|---|---|
| Drawing | v9, unchanged | v10 |
| `usWeightClass` · names | 600 · nameID 1 “Exciting Lilt Semibold”, 2 “Regular”, 16/17 “Exciting Lilt” / “Semibold” | 700 · nameID 1 “Exciting Lilt”, 2 “Bold” |
| Lowercase ink density | 0.505 (Sans 10 Semibold 0.513) | 0.572 (Sans 10 Bold 0.562) |
| Figures · clock colon · `HH:MM` | 651 · 290 · **2,894** | 663 · 302 · **2,954** |
| 17px minimum counters `o e A B 8` | 24 · 10 · 7 · 13/15 · 11/17 | 20 · 10 · 6 · 12/14 · 10/15 |
| Kerning pairs | 3,467 | 3,501 |

**Suggested use, a starting point for the owner's review:** Bold for 17–36px
titles and actions beside Exposure Sans Bold. Semibold for large display, such
as the lock-screen clock and big numerals, and for light-on-dark display, where
the heavier weight spreads.

[validate.py](../../scripts/fonts/exciting_lilt/validate.py) proves both
halves. It shows that the Semibold UFO is v9's file for file: every `.glif`
(contours, components, anchors, advances, unicodes), `kerning.plist`,
`groups.plist`, `features.fea` and `lib.plist` is byte-identical to
[versions/v9](versions/v9/README.md). Only `fontinfo.plist`'s names, weight
class and version differ. The Bold binaries and UFO are byte-identical to
their first v10 build (`d117fba0`). Both styles pass every check below, and
FontBakery reports the same findings for each.

## Drawing review: v10

The owner suggested making Lilt's Bold bolder. V9's lowercase measured
like Exposure Sans Original *Semibold*, not Bold, while Lilt's brief asks for
presence through mass. V10 puts every finished drawing through one weight pass,
then rebalances what the heavier strokes closed at 17px. Coverage, line
metrics, zones, the tabular clock and every v9 fix stay; v9 is preserved in
[versions/v9](versions/v9/README.md).

| Measured | V9 | V10 | Exposure Sans Original 10 |
|---|---:|---:|---|
| Lowercase ink density (Σ area / Σ advance × x-height, a–z) | 0.505 | **0.572** | Semibold 0.513 · Bold 0.562 |
| Capitals · figures (cap height) | 0.392 · 0.401 | 0.442 · 0.452 | Bold 0.425 · 0.458 |
| Rendered colour, 28–36px title (native; coverage per x-height box) | 0.43 | 0.489 | Semibold 0.44 · Bold 0.487 |
| 17px primary action “Turn off” · “Cancel” | 0.43 · 0.461 | 0.488 · 0.523 | Bold 0.487 · 0.515 |
| `n` waist (stem / x-height) | 120 (0.219) | 142 (0.259) | |
| `n` foot · end-to-waist ratio | 154.6 · 1.288 | 182.7 · 1.287 | |
| `o` sides / top and bottom (side-to-top) | 131 / 78 (1.68) | 153 / 88 (1.74) | |
| `H` stems / bar · `e` bar | 120 / 92 · 58 | 142 / 102 · 68 | |
| x-height · cap · ascender · descender · `o` overshoot | 548 · 716 · 740 · −205 · −12/562 | identical | |
| Sidebearings at the stems: `n` · `H` · `o` | 55/57 · 77 · 32 | 50/52 · 72 · 27 | |
| Area-model white: `nn` · `oo` · `HH` · `OO` | 117.8 · 114.3 · 150.3 · 138.0 | 106.7 · 104.7 · 139.2 · 128.4 | |
| Figures · clock colon · `HH:MM` | 651 · 290 · 2,894 | 663 · 302 · **2,954** | |
| 17px minimum counters `o e A B 8` (floors 8 8 4 6 6) | 24 · 10 · 7 · 13/15 · 11/17 | 20 · 10 · 6 · 12/14 · 10/15 | |
| 17px `%` · `‰` (exactly 2 and 3 counters) · `©` · `®` · `&` | 5 · 6 · 72 · 7 · 4 | 6 · 6 · 70 · 7 · 4 | |
| Kerning pairs | 3,467 | 3,501 | |

Every outline grows by an ellipse with half-axes of 11 and 6 units
([weight.py](../../scripts/fonts/exciting_lilt/weight.py)): a Minkowski
offset fitted as one smooth cubic per piece of at most 60° turn, with exact
miters, and Skia's stroker only as a fallback for an outline that would cross
itself. A piecewise-linear vertical map then returns the baseline,
x-height, cap height, ascender and descender to v9's lines, so strokes
thicken inward: stems gain 22 and horizontals about 10. Flares grow by the
stems' 1.18, so the soft ends keep v9's end-to-waist ratio. Each sidebearing
gives back 5 units; open diagonal sides keep v9's, because the heavier tips of
`vv`, `xx` and `yy` would touch. The lowercase lands at 0.572, inside the
0.56–0.58 target: 1.8% darker than Sans Bold by outline and level with it at
size, where v9 sat below Semibold. Contrast rises slightly, since the
horizontals grow less than the stems.

Grown in place, the heavier strokes closed or pinched counters at 17px. No
floor is lowered; the drawings make room instead. `e` is 16 units wider with
its bar 14 lower, back to v9's 10 px² eye. `A`'s crossbar sits 16 lower (6 px²,
floor 4). The `%` rings step apart — the lower ring 54 right, the diagonal
26 — and start lighter, so `%` and `‰` keep exactly two and three 6 px²
counters. `©`, `®`, `™`, the superiors, ordinals and fraction figures are
scaled from the finished letters instead of being grown after scaling, which
had closed `©`'s C and shrunk `®`'s bowl from 7 to 4 px². `&`'s upper loop opens 6 each side;
`g`'s tail and `ß`'s lower terminal end sooner; marks over the x-height sit 8
higher, and the tilde itself 8 higher; `ą`'s ogonek hangs 16 further right;
the guillemet chevrons sit 18 units further apart; `@`'s head is 20 lower, keeping its channel
open, as FontBakery's contour count expects. The parentheses are drawn 4
inside so their grown points still stop at −190…770.

A census of all 342 inked characters at 17px, in 16 phases and both
polarities, finds only three count changes from v9: `@` (its 3.5-unit slot
and heavier head leave at least three enclosed spaces, v9 at least two), `ª` (its bowl no
longer breaks open, but its aperture pinches to 2 px²) and `Ţ` (the cedilla's
own 1 px² curl, already present in v9's `¸ Ç ç Ş ş ţ`). `Õ ã î ĵ ŝ ũ ŷ` lose
v9's pockets.

Figures stay tabular at 663, the figure colon is 302 and centred on them at
358, so every `HH:MM` is 2,954 units (v9 2,894); `calt` still sets it between
two figures. Every clearance pair was re-measured at the new weight and mark
heights: 118 values change and 34 pairs are added, all in named groups
(wide marks on `ī ĩ ĭ î ï`, marks beside fences, `j` after fences and `¡ ¿`,
`j` beside `q Q` and the ogonek letters, `j` beside `j`, `r?`, `Y` inside
brackets). No v9 pair goes away, and `j` after `( [ { ¡ ¿` keeps v9's ink gaps
exactly.

[review_v10.py](../../scripts/fonts/exciting_lilt/review_v10.py) verifies the
frozen v9 archive and every number above; that each advance change is the
weight pass's +12 or a change named in `build.py`; the kerning groups; all
5,476 letter/figure pairs; the 1,116 letter/figure × punctuation pairs, with
the `j` descender under an opening fence still the only pairs closer than 40
units; wide-mark pairs at 9 or more (target 10); every letter beside a fence
at 10 or more; and the 17px census. It renders the pairing: a 28–36px Lilt
title over Sans 10 Regular 17px text, and a 17px Lilt primary action beside
Sans 10 Semibold and Bold secondary actions. Validation, the contour gate,
the 16-phase floors and byte-identical rebuilds pass, and FontBakery reports
the same results as v9. **17px remains the inherited minimum**, not approval
for an everyday text role. Owner comparison and physical-device review remain
open.

Deliberately left: `×` stays 7% larger than `+`; the brackets' arm ends stay
square; the three census changes above; the fractions' small `4`, whose 17px
counter measures 2 px² (v9 4) without a change in count; and which style
serves which role, which is the owner's call (both now ship; see
[Two styles](#two-styles-semibold-and-bold)).

V9's binaries, editable UFO, original drawing source, license, reports and
specimens are preserved with an exact hash manifest in
[versions/v9](versions/v9/README.md). Its documented rebuild reproduces all
three binary formats and the UFO byte for byte. `review_v9.py` now targets
the archive and takes `--out`.

## Drawing review: v9

*Historical: the complete v9 source, binaries and evidence are preserved in
[versions/v9](versions/v9/README.md).*

A whole-font review of Lilt v8 and Exposure Sans Original 08 — as a pair,
against their briefs and glyph by glyph — found Lilt's letters sound and its
punctuation outside the clock unfinished. The owner asked for a new version
of each, keeping the current ones. V9 fixes what the review measured; apart
from `j`'s place, the letters' outlines, figures, weight and line metrics are v8's.

| Drawing concern | V8 | V9 |
|---|---|---|
| Colon in text (“Error:”, “Recovery:”) | only the clock's colon, centred on the figures; lower dot 137 units above the period's | a baseline colon: the period's dot and the semicolon's upper dot, 290 advance |
| Colon in times (`10:08`, `9:41`) | the same centred colon | `calt` keeps v8's centred colon between two figures; all 1,440 times stay 2,894 units |
| `( )` · `[ ]` `{ }` height | −207…843 (1,050) · −183…821 (1,004–1,006) | all −190…770 (960): 30 above the ascender, 15 above the descender |
| `j` stem side (`i` and `n`: 55) | 101; advance 278 | 55; advance 232 (`ĵ ȷ` follow, `ĳ` 510 → 464) |
| Operator centres (+ = at 314) | `<` `>` 321.5, `÷` 343.5, `×` 347, `±` 344.5; no `−` | all on 314 ±0.5; `−` added (U+2212); `±` in the plus's box |
| `VO WO XO YO` beside `OV OW OX OY` (−22) | unkerned; `VO` 166-unit ink gap against `OV` 144 | −22 through `C G O Q`; 144 either way |
| `D Ð Đ Ď` before `A V W X Y` | unkerned (`O` −22 with the same unkerned space) | −22 |
| `x` beside `o c e` (`v`: −14 / −15) | unkerned; unkerned space within 1.2% of `v`'s | `v`'s pairs |
| Wide marks on `ī ĩ ĭ î ï` beside `T V W X Y F f` and the fences | Latvian “Tī” overlapped by 18, “Vī” by 31; “[ĭ” by 16 | every pair clears by 10 or more |
| `j` hook below an ogonek | Lithuanian “įjungti” overlapped by 4 | 10-unit gap; “Įjungti” and “naujųjų” too |

The text colon is the change a reader will notice. Lilt's brief asks for a
colon centred on the figures, and v8 drew only that one, so the dots of
“Error:” and “Recovery:” floated above the period beside them. V9 draws a
text colon from the period's dot and the semicolon's upper dot on the
semicolon's advance, and a contextual alternate substitutes v8's centred
colon — the same outline, `colon.fig` — whenever a colon stands between two
figures. Both colons advance 290, so a clock keeps its width even where
contextual alternates are unavailable.

The parentheses stood 1,050 units tall and the brackets and braces 1,004,
81–103 units above the ascender: “(45°C)” in a heat alert set its fences a
size above the capitals. All six now share −190…770 and are drawn from
their own parameters: the parentheses keep v8's 119-unit waist and end
cuts, the brackets their 105-unit stem and 80-unit arms, the braces every
curve and point, with only the straight runs 23 units shorter. The shorter
arms reach the height of the marks on `ī ĩ ĭ ï`, which now clear them by 10.

`j` sat 46 units farther from the previous letter than `i` in “Enjoy”,
“Fiji” and “Project”: v7 gave it `n`'s right side but left its stem 101
units in. The finished drawing moves left with its advance, so its hook
tucks under the neighbour; after `( [ { ¡ ¿` it keeps v8's place, and beside
`q`, `Q` and the ogonek letters it clears by 10. The operators come down to
`+` and `=` rather than up to the figures' middle: SF, Inter and Helvetica
Neue put every operator on one axis at or below the hyphen (0.36–0.43 of the
figure height; Lilt's hyphen is 0.43 and `+` 0.44).

The kerning had one-sided classes: `O Q C G` were kerned before `V W X Y`
but not after them, and `D`'s bowl — which measures as `O`'s does against
`A V W X Y` — took no pairs at all. The mirrors take the same −22, `x` takes
`v`'s round pairs, and 118 pairs clear the wide marks and the j hook. Every
v8 value is kept: **3,467 pairs** (from 3,029).

[review_v9.py](../../scripts/fonts/exciting_lilt/review_v9.py) verifies the
frozen v8 archive; that only `: ( ) [ ] { } j ĵ ȷ ĳ ± × ÷ < >` change
outline, only `j ĵ ȷ ĳ` change advance, and only `−` and `colon.fig` are
new; that `colon.fig` is v8's colon exactly; every measurement above; that
each of the 438 new pairs belongs to a named group and no v8 pair changes;
all 5,476 letter/figure pairs; the 1,116 letter/figure × punctuation pairs,
with the `j` descender under an opening fence still the only pairs closer
than 40 units; and every mapped letter beside `( ) [ ] { }`, none closer than
10. Format, normalization, marks, clocks (now also asserting the substituted
colon in all 1,440 times and the text colon elsewhere), contours, 16-phase
counter floors and deterministic builds pass, and FontBakery is unchanged.
**17px remains the inherited minimum**, not approval for an everyday text
role. Owner comparison and physical-device review remain open.

Deliberately left: `×` stays 7% larger than `+` (only its centre moved), the
brackets' arm ends stay square, and Lilt's weight — its lowercase measures
like Exposure Sans Original *Semibold*, not Bold — is an owner decision, not a
drawing fix.

V8's binaries, editable UFO, original drawing source, license, reports and
specimens are preserved with an exact hash manifest in
[versions/v8](versions/v8/README.md). Its documented rebuild reproduces all
three binary formats and the UFO byte for byte. `review_v8.py` now targets
the archive and takes `--out`; rerun in a separate directory it reproduces
all six review artifacts byte for byte except the `harness_sha256` line of
`coherence-at-size-v8.json`, because the font harness was rebuilt with
opt-in small-text fitting after v8 — its unfitted renders are pixel-identical.

## Drawing review: v8

*Historical: the complete v8 source, binaries and evidence are preserved in
[versions/v8](versions/v8/README.md).*

The owner asked for another review of both faces — as sets, glyph by glyph
and in common usage — and a new version of each, keeping the current ones.
V7's letters measured consistent, so this pass looked at what sits beside
them: punctuation fit, the percent sign and the marks that never received
the family's soft ends. One kerning class was wrong and three symbols were
out of voice.

| Drawing concern | V7 | V8 |
|---|---|---|
| `A.` / `A,` (A's flared foot on the baseline) | kerned −67 with V/W/Y; 28-unit ink gap | −25; 70-unit gap (unkerned `X.` 103, `K.` 105) |
| `A”` / `A’` beside `“A` / `‘A` (−53, 215-unit gap) | unkerned; 261-unit gap | −46; 215, the same gap |
| Straight quotes around `A` | unkerned; 283–284 | −69 either side; 214–215 |
| `%` ring sides · tops · diagonal across its stroke | 84 · 73 · 74 (figures: `0` 135 · 85) | 104 · 80 · 96, rings 16 × 14 units larger |
| `%` counters at 17px, 16 phases (min px²) | 6 / 6 | 5 / 6; `‰` 6 / 6 / 6 in both |
| `« » ‹ ›` and `*` free ends | square cuts | the family's soft crown; spread 6 (guillemets) and 2 (asterisk) per side |

`A` was grouped with `V`, `W` and `Y` for the period and comma, but unlike
them it stands on the baseline: “USA.” and “A,” put the dot against the
flared foot. Its diagonal-foot relatives `X` and `K` take no pair; `A` keeps
−25 for the open space above its foot. The closing quotes now mirror `“A`
with the same ink gap beside the apex, and straight quotes on either side
match it. Every composed `A` (`À Á Â Ã Ä Å Ā Ă Ą`) inherits both, for
**3,029 pairs** (from 2,969); no other kerning value changes.

In “Battery at 4%”, one of the critical-alert phrases Lilt exists for, the
percent sign read a weight lighter than the figure beside it. Its rings
grow 16 × 14 units so their counters stay open while the sides reach 104,
the tops 80 and the diagonal 96 across its stroke; the advance, bounds and
centring are v7's. A ladder of heavier and larger rings was measured through
the shipping rasterizer first: past this point the diagonal pinches off a
third enclosed pocket at some 17px phases. `‰` follows, re-centred, with a
26-unit gap between its lower rings.

The guillemets and the asterisk were the last marks set beside letters with
sharp, square-cut ends. Their free ends take the soft crown and small spread
of `v`, `w` and `x`; position, weight and advances are unchanged.

[review_v8.py](../../scripts/fonts/exciting_lilt/review_v8.py) verifies the
frozen v7 archive, that only `% ‰ « » ‹ › *` change outline and only the
`A` punctuation and quote pairs change kerning, every measurement above, the
17px `%`/`‰` counters in both polarities, all 5,476 letter/figure pairs, and
— new in v8 — 1,116 letter/figure × punctuation pairs (`. , : ; ! ? ’ ” ) ] }`
after, `“ ‘ ( [ { ¿ ¡` before): none overlaps, and none sits closer than 40
units except the descender of `j` under an opening fence. Format,
normalization, marks, clocks, contours, 16-phase counter floors and
deterministic builds also pass, with FontBakery unchanged. **17px remains
the inherited minimum**, not approval for an everyday text role. Owner
comparison and physical-device review remain open.

V7's binaries, editable UFO, original drawing source, license, reports and
specimens are preserved with an exact hash manifest in
[versions/v7](versions/v7/README.md). Its documented rebuild reproduces all
three binary formats and the UFO byte for byte; `review_v7.py` now targets
the archive and reproduces its six review artifacts exactly (its symbol
table now replays the recorded order instead of a hash-seeded set order).

## Drawing review: v7

*Historical: the complete v7 source, binaries and evidence are preserved in
[versions/v7](versions/v7/README.md).*

The owner asked for a fresh review of Lilt v6 and Exposure Sans Original 05
as sets, glyph by glyph and in common usage, and a new version of each. The
v6 drawing measured consistent: stems, horizontals and overshoots agree
across the alphabet. What the review found was rhythm, one light letter, two
tall hooks, a few off-centre symbols and a coverage gap.

| Drawing concern | V6 | V7 |
|---|---|---|
| `i` / `ı` stem sidebearings (n's stem: 55 / 57) | 79 / 79, advance 278 | 55 / 57, advance 232 |
| `l` stem side · `j` stem side | 71 · 75 | 55 · 57 (advances 291 → 275, 296 → 278) |
| `G` right sidebearing | 77 (a straight capital stem has 59) | 55; the outline is unchanged |
| `e` crest (o's is 78) · bar | 61 · 256–314 | 70 · 252–310; the 17px eye keeps 10 px² |
| `f` / `ß` hook top (ascender 740) | 766 | 753, a round overshoot |
| `' " < > $ § ¶ ← →` in their advances | 6–24 units off centre | centred within 1 unit |
| Latin Extended-A | `Đ đ Ħ ħ Ŧ ŧ Ŀ ŀ Ŋ ŋ ĸ ŉ` missing | all 128 code points mapped |

In “little”, “Illinois”, “minimum”, “will” and “Lily” the stem letters
floated: `i` carried 24 more units per side than `n`'s stem and `l` 16 more.
V7 puts `i`, `ı`, `l` and `j` on `n`'s stem sidebearings; every composed
`í ì î ï ĩ ī ĭ į ĺ ļ ľ ł ĳ ȷ` follows, and `ĺ`'s acute now centres on the
stem rather than on the footed advance. `G`'s right side was spaced like a
straight stem plus 18; it gives up 22 units and its `AVWXY` pairs relax from
−22 to −10. No other advance changes.

The `e` was the one letter drawn lighter than its siblings: 61 units at the
crest against `o`'s 78 and `c`'s 80, with 117 units on its right side. The
eye's top and right wall move in so the crest measures 70 and the sides 121
and 117, and the bar sits four units lower to keep the eye's height. At 17px
the enclosed eye still measures 10 px² in all sixteen phases, as in v6. The
`f` and `ß` hooks reached 26 units above the ascender; they now overshoot it
by 13 like a round letter, with the crossbar, stem and flares untouched.

Twelve letters complete Latin Extended-A: `Đ đ` (Croatian, Bosnian, Serbian
Latin, Vietnamese), `Ħ ħ` (Maltese), `Ŧ ŧ Ŋ ŋ` (Sámi), `Ŀ ŀ` (Catalan) and
the rare `ĸ ŉ`. The barred forms add one lighter horizontal to their base
letter; `Ŋ` and `ŋ` run the right stem through the baseline into a hook of
`j`'s depth, ending in the family's soft curved terminal. Each inherits its
base letter's kerning (172 pairs), for **2,969 pairs** in all.

[review_v7.py](../../scripts/fonts/exciting_lilt/review_v7.py) verifies the
frozen v6 archive, that only the named outlines and advances change, the
stem measurements, the `e` and hook geometry, symbol centring, the twelve
new letters and their kerning, and all 5,476 letter/figure pairs, then
writes the [v6/v7 comparison](drawing-review-v7.png),
[native 17–48px proof](coherence-at-size-v7.png),
[enlarged details](terminal-detail-v7.png) and
[17px pixels](reading-floor-v7.png). Format, normalization, marks, clocks,
contours, 16-phase counter floors and deterministic builds also pass. **17px
remains the inherited minimum**, not approval for an everyday text role.
Owner comparison and physical-device review remain open.

V6's binaries, editable UFO, original drawing source, license, reports and
specimens are preserved with an exact hash manifest in
[versions/v6](versions/v6/README.md). Its documented rebuild reproduces all
three binary formats and the UFO byte for byte; `review_v6.py` now targets
the archive and reproduces its seven review artifacts exactly.

## Drawing review: v6

*Historical: the complete v6 source, binaries and evidence are preserved in
[versions/v6](versions/v6/README.md).*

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

- Two styles, Semibold and Bold, each with 364 mapped characters / 366 glyphs: complete printable ASCII, Latin-1 and
  Latin Extended-A, Romanian comma accents, combining marks, currency, the
  minus sign, punctuation, and arrows. No claim of complete Unicode or global
  script coverage.
- All ten digits share one advance — 663 in the Bold, 651 in the Semibold.
  Between two figures `calt` sets a colon centred on them, so every `HH:MM`
  clock is 2,954 units wide in the Bold and 2,894 in the Semibold. Text keeps a
  baseline colon of the same advance (302 / 290). Digits and colons receive no
  pair kerning.
- 3,501 (Bold) and 3,467 (Semibold) kerning pairs, including accented and barred-letter inheritance; mark and mark-to-mark GPOS;
  dot removal before above marks on `i/j`; native side carons, ogoneks, and
  Latvian comma forms. NFC/NFD equivalents shape identically.
- Installable TTF and OTF, browser WOFF2, and an editable UFO for each style
  ([Bold](ExcitingLilt-Bold.ufo), [Semibold](ExcitingLilt-Semibold.ufo)). The Python coordinates remain the source of truth;
  rebuilding overwrites the generated UFO and binaries.
- The repository's [MIT license](LICENSE.txt), also carried in the font metadata.

## Build and check

From the repository root, using the existing font environment:

```sh
.venv/fonts/bin/python scripts/fonts/exciting_lilt/build.py
.venv/fonts/bin/python scripts/fonts/exciting_lilt/validate.py
.venv/fonts/bin/python scripts/fonts/exciting_lilt/review_v10.py
.venv/fonts/bin/python scripts/fonts/exciting_lilt/proof.py
.venv/fonts/bin/python scripts/fonts/exciting_lilt/fontbakery_check.py
```

If needed, create that environment using `scripts/fonts/bootstrap_font_toolchain.sh`.
`build.py` writes both styles; `build.py --out /some/directory` builds an isolated copy. Build dependencies are
the repository's existing fontTools, ufoLib2, ufo2ft and skia-pathops stack.
There is no font download step. The scripts read no third-party font data when
building the face. Proofing reads the two existing comparison fonts and the
preserved v1–v9 Lilt binaries; `review_v10.py` also reads Exposure Sans
Original 10 for the pairing proofs. `review_v2.py` through `review_v9.py` target
their archived files and reproduce those historical reviews independently;
`review_v8.py --out` and `review_v9.py --out` check their six artifacts in a
separate directory. The [v9](versions/v9/README.md) and
[v8](versions/v8/README.md) archives also provide tested rebuild commands
using their exact source snapshots.

## Evidence

[Validation report](validation.json) · [build hashes](build-report.json) ·
[glyph atlas](glyph-atlas.png) · [shipping-renderer ladder](renderer-ladder.png)

For both styles, the validation checks all three output formats, the naming
and style linking, line-metric clearance, canonical normalization, mark stacks,
real GPOS adjustments, all 1,440 clock times with their substituted centred
colon, the text colon elsewhere, all 121 digit/colon pairs, contour integrity
and composite contour support. It also checks the Semibold's equality with v9
and byte-identical rebuilds of every TTF, OTF, WOFF2 and UFO.

At 17px through the shipping rasterizer, across all 16 quarter-pixel x/y
positions, the minimum enclosed backgrounds in **both** polarities are:

| Glyph | Bold, px² | Semibold, px² | Existing admission floor |
|---|---:|---:|---:|
| `o` | 20 | 24 | 8 |
| `e` | 10 | 10 | 8 |
| `A` | 6 | 7 | 4 |
| `B`, upper / lower | 12 / 14 | 13 / 15 | 6 each |
| `8`, upper / lower | 10 / 15 | 11 / 17 | 6 each |

The `4` is open at the top, so the existing enclosed-triangle test does not
apply. Its shape is included in the visual and confusion-set proofs.
`review_v10.py` measures the Bold's `%` and `‰` rings the same way: 6 / 6 and
6 / 6 / 6 px², with exactly two and three enclosed counters in every phase,
and counts the enclosed backgrounds of all 342 inked characters against v9;
the Semibold's are v9's (5 / 6 and 6 / 6 / 6).
The ladder covers 17, 20, 24, 32, 48, 64, and 96px in both polarities.
The v9/v10 coherence sheet adds 94 native renderer jobs at 17/24/32/48px,
including the pairing with Exposure Sans Original 10;
the separate 17px enlargement shows the same pixels at 5× nearest-neighbour.
The 700px detail sheet exposes terminal cuts, corners, and curve transitions.
The colour specimen uses HarfBuzz shaping and FreeType rasterization; it is a
designed composition. The separate ladder uses Expose's actual rasterizer.
Neither is a screenshot of the running OS.

[FontBakery output](fontbakery.txt) and its [summary](fontbakery-summary.json),
written by [fontbakery_check.py](../../scripts/fonts/exciting_lilt/fontbakery_check.py),
run both styles together so the family checks see them: 118 checks pass across
the two fonts, and each style has the same findings. The only FAIL is the
repository-pinned FontBakery version being older than upstream; the remaining
warnings concern decomposed side carons and the deliberately drawn soft hyphen
(also reported by the contour-count check).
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
- Open questions: owner preference (including which style serves which role),
  physical-size review, and locale-specific polish. Strings Lilt cannot cover
  fall back whole to Exposure Sans
  ([LLP 0159#coverage-and-whole-string-fallback](../../llp/0159-exciting-display-typeface.rfc.md#coverage-and-whole-string-fallback)).
  Document updates: the alternate-concept, Lilt v9 colon, fences, j and
  mathematics, and Lilt v10 heavier Bold sections in LLP 0159. Hand-off: none required to complete this
  concept.
