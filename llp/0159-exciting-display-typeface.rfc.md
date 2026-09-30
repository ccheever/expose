# LLP 0159: Exciting — Display Typeface

**Type:** RFC
**Status:** Draft
**Systems:** Typography, System UI
**Author:** Charlie Cheever / Claude
**Date:** 2026-08-05
**Revised:** 2026-09-29
**Related:** LLP 0006, LLP 0016, LLP 0092, LLP 0093, LLP 0094, LLP 0158, LLP 0160, LLP 0164

> **2026-08-12:** Construction method decided — **hybrid: parametric
> skeleton-and-stroke construction first, designer refinement second**. The
> executable process is [LLP 0164](./0164-exciting-build-runbook.plan.md). This
> settles risk 1 below.

## Summary

**Exciting** is Expose's display typeface: heavy, compact, confident, and built
to be looked at. It is the counterpart to Exposure Sans (LLP 0092), which is
designed for zero personality. Splitting the two is what lets each be good at
one thing — the text face can disappear completely because Exciting is there to
handle every moment the system genuinely needs attention.

Exciting is **inspired by Chicago**, Susan Kare's 1984 bitmap system font for
the original Macintosh. It is **not derived from Chicago**: no traced outlines,
no cloned source, no Apple font data of any kind. Chicago is a reference for
what to aim at, and the aim is deliberately at the bitmap original rather than
at the later TrueType version.

## Motivation

### Chicago was lovely, and then it wasn't

Chicago at 12px on a 512×342 one-bit screen was close to perfect. Every stem was
exactly two pixels. Every curve resolved to the same small vocabulary of steps.
Nothing was antialiased because nothing needed to be. It read as friendly and
authoritative at once — the Kare signature — and it was *crisp* in the most
literal available sense, because it was drawn directly on the pixel grid.

The later outline version does not have this quality, and the reason is
instructive. It inherited the bitmap's silhouette without the bitmap's grid: the
flat spots that were exact at 12px became arbitrary flats at arbitrary sizes,
the stair-steps became lumps, and the total absence of overshoot — correct and
invisible on a one-bit grid — became a visible optical error once the letters
were antialiased and scaled. Rendered large on a modern screen it looks
approximate. What made Chicago beautiful was inseparable from its medium, and
tracing it moved it to a medium where those decisions stopped paying off.

So the brief is not "revive Chicago". It is: **take what Chicago was actually
good at, and re-derive it for a 440ppi antialiased display.**

### Why a second face at all

An OS needs to raise its voice occasionally: a low-battery warning, a failed
boot, an onboarding screen, a lock-screen clock, the one button on a dialog that
matters. Handling these with weight and size alone means the text face has to
carry expressive load it was not designed for, which drags it away from
neutrality — the exact compromise LLP 0092 refuses.

Rationing personality into a separate face used rarely and large is strictly
better than distributing a little of it into every label in the system.

## Design

### What to keep from Chicago

- **Heavy, near-monolinear stroke.** Presence comes from mass, not contrast.
- **Compact, slightly wide letterforms.** Chicago's proportions are generous
  horizontally and short vertically. This is what reads as sturdy rather than
  shouty.
- **Tight counters.** Small enclosed shapes give it density and the
  characteristic dark, even texture.
- **Squarish rounds.** `o`, `c`, `e` sit closer to a superellipse than a circle.
  This is also, usefully, the crispness lever — long flat tangents at the
  extrema rasterize into consistent-width columns.
- **Flat horizontal terminals.** Cut on the horizontal, not perpendicular to the
  stroke.
- **The warmth.** Worth being precise about its source, because it is easy to
  reach for the wrong thing: Kare's friendliness comes from *generosity and
  regularity* — even rhythm, confident curves, nothing cramped or clever. It
  does not come from quirk. Quirk is what a revival adds when it has
  misdiagnosed the original.

### What to fix

- **Real overshoot.** Round letters overshoot flat ones by ~1.5% of cap height.
  The bitmap had none because it could not have any.
- **Real curves.** Drawn as curves with proper tangent continuity, not as a
  smoothed tracing of pixel steps. No stair-step residue anywhere.
- **Optical correction at joins.** At this weight, junctions clog. Where stems
  meet bowls and diagonals meet stems, the interior needs relief so the joint
  reads as a joint and not a blob.
- **Spacing for antialiasing.** Chicago's spacing assumed a one-pixel gap could
  do a lot of work. Antialiased rendering needs more air, especially between
  round-flat pairs. The air is sized for the 17px floor; display sizes claw
  it back with a size-dependent tracking rule in the renderer (0 through
  24px, −0.03 em from 64px up; v13, LLP 0164) rather than by re-spacing the
  font. The rule is keyed to the logical text size, like Exposure Sans's
  optical size, so a label tracks the same at 1x and 3x (v16).
- **A two-story `a`.** Chicago's most characterful lowercase letter, and at
  this weight the only way `an` and `on` stay distinct at the floor size. The
  v2 single-story `a` was `o` with a straight wall (2 of 66 pixels apart at
  17px); v13 draws a real low-bowl `a` with a lighter hood.
- **A usable size floor.** Chicago's counters close up when scaled down.
  Exciting is specified from 17px and is not to be used below it. The floor
  is 17 **logical** pixels, about 51 device pixels on the target phones. Its
  counter gate renders 17 device pixels, the 1x worst case, with the
  product's vertical fitting on (v16); weight that only served unfitted 1x
  rendering is not worth its cost at the sizes the phone shows.

### What to reject

- **Nostalgia as a feature.** This is not a retro font, and it should not read as
  a costume. Someone who has never seen a Macintosh should find it simply good.
- **Pixel-font aesthetics.** No visible stair-stepping, no chunky-by-imitation
  forms, no fake bitmap texture in the outlines.
- **Any Chicago outline data.** See Legal.

### Proportions

Display faces want the opposite vertical strategy from text faces. Where
Exposure Sans lowers its x-height to 0.527 for calm (LLP 0092), Exciting runs a
**high x-height** (0.59 of the design em, frozen by the tournament) with **short
ascenders** (0.80 since v16), because it sets short strings at large sizes
where filling the box is the point and word-shape legibility across paragraphs
is irrelevant.

**Cap height matches its partner Exposure Sans**, so the two faces can sit in
the same layout — a title in Exciting above a body in Exposure Sans — without
optical misalignment. The partner is **Exposure Sans Original 08**, with caps
at 710/1000. Exciting was drawn to Inter's 0.7275, which no product face still
has (V2 is 716), so since v16 the whole frozen design is scaled by 0.71/0.7275
at the unit boundary: the caps land on 710 and every tournament proportion is
unchanged.

### Scope

Deliberately small, and this is the main lever on whether it ever ships:

- **Latin only** at launch. Uppercase, lowercase, digits, common punctuation,
  currency, arrows. Roughly 200 glyphs at first; v16 added the Latin-1 letters
  and Latin Extended-A (332 characters), because a localized critical alert
  that falls back to another font mid-word looks broken. V16 and v17 still
  lacked 14 Latin-1 symbols and U+2011, which UI strings use in "Wi‑Fi"; v18
  completes Latin-1 (366 characters) except the soft hyphen, which shapers hide
  and which stays unmapped.
- **One weight** to start. A second, heavier weight if the first proves useful.
- **No italic.** A display face used in short strings does not need one.
- **No variable axes** initially.
- **Digits are first-class.** The lock-screen clock is the most likely home for
  this face, so tabular figures and a vertically centered colon are launch
  requirements, not refinements. Since v16 the centred colon is chosen by
  context between figures, and running text keeps a baseline colon.

### Where it is used

Rationed, and the list is part of the design. If Exciting shows up everywhere it
stops working:

- Critical alerts and failure states (low battery, thermal, storage full)
- Boot, recovery, and bootloader screens
- Onboarding and setup hero moments
- The lock-screen clock (candidate, wants a real design review)
- The single primary action in a dialog that has one
- First-party branding and easter eggs

Explicitly **not**: general headings, settings labels, notification bodies, list
titles, or anything that appears more than a few times per session.

### The bitmap strike

An optional idea worth prototyping, because it is the one form of homage that is
actually faithful: ship an **embedded bitmap strike** (`EBDT`/`EBLC`) at one or
two exact pixel sizes, hand-tuned on the grid, used in contexts where we control
the rendering size exactly — boot and recovery screens.

That reproduces the thing that made Chicago good, rather than the thing it
looked like. It is also genuinely practical: boot and recovery run before any
sophisticated text stack exists, and a fixed-size bitmap is the simplest text
rendering path available. Prototype after the outline face has a shape worth
sampling.

> **2026-09-29:** Prototyped from v18. Three strikes (12, 18 and 24 ppem) are
> drawn on the grid from the skeletons and hand-finished, embedded in
> `fonts/exciting/handoff/strike/Exciting-Black-v18-bitmap.ttf`, exported as
> sprite atlases for the bootloader and verified through FreeType; the proofs
> are in `strike-proof.html`. Three sizes rather than one or two, because at
> four device pixels per strike pixel they give a title, a body and a caption
> size. See [LLP 0164](./0164-exciting-build-runbook.plan.md#v18-bitmap-strike-prototype).
> The final sizes from the real boot layouts, a designer pass over the grids
> and the renderer integration remain open.

## Why this is the right font to draw from scratch

Conventional instinct is to derive the display face from something existing and
lavish original drawing on the text face. That is backwards.

A text face needs nine weights, italics, wide Unicode coverage, small-size
robustness, and subtlety that survives thousands of readings — thousands of
glyphs where any error compounds. Deriving from Inter is correct precisely
because that work is enormous and already done well.

A display face needs ~200 glyphs, one weight, Latin only, and forgives — even
rewards — character. It is small enough to actually finish, and it is where
original work returns the most identity per hour spent.

There is a second reason Exciting suits our tooling: a heavy, near-monolinear,
geometric face is unusually amenable to **skeleton-and-stroke parametric
construction**. Define the skeleton, apply a stroke profile, run optical
corrections at the joins. That approach falls apart on a subtle text face, but
here it is a good fit — which makes Exciting the best first real target for the
pipeline in LLP 0160.

## Legal

**Chicago is Apple's, and is not open-licensed.** Exciting must be original
drawing. Specifically forbidden:

- Any Chicago outline or bitmap data, from any Apple OS, ROM, or font file.
- Autotracing Chicago renders or screenshots.
- **Charcoal** (Chicago's successor) as a source, on the same terms.
- **ChicagoFLF** and similar clones — third-party redraws of Apple's design
  whose provenance is murky and whose whole value is being a copy. Starting
  there imports exactly the risk we are avoiding.
- Any "temporary" derived starting point intended to be replaced later. It never
  gets replaced, and the derivation becomes invisible once nobody remembers it.

Permitted and expected: studying Chicago, measuring it, writing down what it
does, and drawing something new that does those things well in a different
medium. Typeface designs as such are not protected by US copyright, but font
*files* are, and the point here is not to find the edge of what is allowed.

Exciting therefore carries **no derivation claim**. It credits Chicago as
inspiration, which per LLP 0158 is a different and lesser claim than derivation,
and the distinction is stated wherever Exciting is described.

## Risks and open questions

1. **Original drawing is real work.** ~~Decide before starting, not halfway.~~
   **Decided 2026-08-12: hybrid.** Parametric skeleton-and-stroke construction
   converges the global parameters and produces a complete alphabet cheaply;
   Nico or a commissioned type designer then does the refinement pass that
   parametric construction cannot — optical corrections, curve quality, and the
   signature glyphs. The residual risk is that the parametric alphabet looks
   good enough on a screenshot and the designer stage quietly gets skipped;
   LLP 0164 puts an owner checkpoint before handoff specifically to ask whether
   that stage is still funded.
2. **Homage curdles easily.** The failure mode is a font that reads as a
   Macintosh tribute rather than as Expose's voice. The mitigation is the
   rejection list, and a willingness to move further from Chicago whenever the
   two goals conflict.
3. **Heavy display faces clog at small sizes.** Enforced by a hard size floor in
   the design system, not by hoping nobody sets it at 12px.
4. **Two faces can fight.** Exciting and Exposure Sans need to be reviewed
   together in real layouts early. If they compete rather than complement,
   Exciting's proportions move, since the text face has the stricter brief.
5. **Naming.** "Exciting" breaks the `Exposure *` convention used by Sans,
   Serif, and Mono. That may be right — it is a different kind of thing and the
   name says so. Flagged as an owner call, defaulting to "Exciting" as
   specified.

## Decision

Adopt **Exciting** as Expose's display typeface: an original drawing inspired by
Chicago, heavy and compact and built for attention, scoped to Latin, one weight,
~200 glyphs, and a rationed list of use sites. It is the designated home for all
typographic personality in the system, which is what allows Exposure Sans
(LLP 0092) to have none. Construction method and evaluation are governed by
LLP 0160.


## Exciting v16

**Owner-requested revision, 2026-09-29.** A whole-font review (as a set, in
common words and sentences, glyph by glyph, beside Exposure Sans, and against
this brief) found the Chicago-inspired drawing sound and its remaining faults
mostly outside the drawing. The owner named Exposure Sans Original 08 as the
partner, approved a 0.80 ascender and asked for the review's changes. V16
(`Version 0.160`, now named **Exciting Black**) keeps every frozen knob:

- **Spacing:** `f`, `j`, `k`, `K`, `J` and `A` hid 24–80 units of body slack;
  `j` is spaced by its stem with its foot hanging left, and missing kerning
  families (`k`/`K` with rounds, `f`, `A` before `v w y`, `FA`, `Ly`, `R`
  before diagonals) are added.
- **Punctuation:** one dot size; a baseline text colon with the clock colon
  chosen by context between figures; `¡ ¿` hang below the baseline; one dash
  system with capital-height forms between capitals and figures; one maths
  axis, weight and width; fences on one height; `· ‹ › ‚ „ ±` and the thin,
  narrow, figure and hair spaces.
- **Colour:** `%` at figure weight; heavier `© ® ° #`; `e`, `a`, `B` and `8`
  drawn nearer the weight of `o` and `n` under the logical 17px floor above.
- **Construction:** `M` stands on the baseline, `Q` has a straight tail, `Æ`
  has a counter, `&` overshoots, `3` tops at the round height, `Z` loses its
  spurs, `4` and `7` fill the clock cell, and `J j t` turn with an inside radius.
- **Coverage:** Latin Extended-A and Romanian comma-below letters.

The rationale, measurements and verification are in `fonts/exciting/decisions.md`
and [LLP 0164](./0164-exciting-build-runbook.plan.md#v16-spacing-punctuation-colour-and-coverage);
the binary is `fonts/exciting/handoff/Exciting-Black-v16.ttf`, beside the
preserved v15. The designer checkpoint, the bitmap strike, capital-height
accent variants and hinting remain open.

## Exciting v17

**Owner-requested revision, 2026-09-29.** After reviewing original Exciting
again as words, individual glyphs and a partner to Exposure Sans Original 08,
the owner requested all proposed refinements in a new preserved version.
V17 / **0.170** refines shoulders, apertures, local joins, symbols and accent
construction while keeping the frozen heavy, compact proportions and tabular
clock figures. It adds explicit capital punctuation, zero-advance combining
marks, dot removal and mark stacking. The j foot and measured pair corrections
leave clearance after the full −0.03em display tracking allowance.

The [comparison](../fonts/exciting/handoff/review-v17.html) pairs both versions
with Original 08; supporting copy and secondary actions use the quiet partner.
The 17 logical pixel floor, whole-string fallback and rationed use-site list
still govern. The source packages preserve both versions independently.
See [the build record](./0164-exciting-build-runbook.plan.md#v17-optical-finish-and-portable-latin)
for exact construction and gates. This owner-directed refinement is not a
claim that the formal designer handoff or physical/native-language review has
occurred. The RFC retains its Draft status.

## Exciting v18

**Owner-requested revision, 2026-09-29.** A third whole-font review of v17 —
as a set, in the use-site vocabulary and eight languages, glyph by glyph at
300px, beside Exposure Sans and against this brief — found the drawing sound
and on-brief, with its faults in symbol weight, a few constructed glyphs,
capital spacing, and coverage and features that silently fell back. The owner
asked for all of it in a new preserved version. V18 / **0.180** keeps the frozen
proportions, Black weight, 710 caps, tabular clock and accent system.

- **Weight.** Arrows (93 units against 166-unit stems, lighter than Exposure
  Sans Bold's) and `%` (101 against the figures' 160) now carry letter weight;
  `↔ ‰` are new.
- **Construction.** `A`'s flat apex narrows and its crossbar reaches full
  weight; `Æ`'s A crossbar and E arm align; `ð` grows from its bowl; `@` is one
  spiral with one exit; the `8`'s lower bowl is no longer a slot; `i j` dots
  round like every other dot; `r` ends level; `ª` is the two-story `a`; `£` and
  `~` lose their kinks.
- **Capitals.** Capitals had lowercase sidebearings around wider counters, so
  capital words crowded and word spaces closed up under display tracking.
  Capitals get their own room; between capital words the space widens; the
  colon, middle dot and `¡ ¿` rise to the capitals. All of it is chosen by
  default `calt`, because the runtime requests no features. Fences and
  guillemets stay on explicit `case`.
- **Spacing.** Kerning is solved to measured gaps: diagonal capital pairs, the
  `L` family and `Y` before rounds tighten, periods tuck under `T P F V W Y`,
  and French `L’` holds together.
- **Coverage.** U+2010/U+2011 (so "Wi‑Fi" stays in Exciting), U+2012, U+2015,
  `¹ ² ³ ¼ ½ ¾ ¨ ´ ¯ ¸ ¬ ¦ ¤ ‰ ↔ ȷ`.

The [comparison](../fonts/exciting/handoff/review-v18.html) pairs both versions
with Exposure Sans Original 10, whose 710 caps and 535 x-height equal Original
08's. Every fitted 17px counter minimum matches or exceeds v17's. See
[the build record](./0164-exciting-build-runbook.plan.md#v18-weight-construction-spacing-and-capital-context).
Three `ß` variants, the `§` and the `s S v V` finishing details were examined
and left for a designer. The bitmap strike was prototyped from v18 the same day
at 12, 18 and 24 ppem
([LLP 0164](./0164-exciting-build-runbook.plan.md#v18-bitmap-strike-prototype),
[closed issue](../issues/closed/20260929-exciting-bitmap-strike.md)). The
designer checkpoint (risk 1,
[issue](../issues/20260929-exciting-designer-finish.md), now including the
strike grids) and the product's display role
([issue](../issues/20260929-display-face-whole-string-fallback.md)) remain
open, as do physical-device and native-language review. The RFC retains its
Draft status.

## Alternate concept: Exciting Lilt

**Owner-directed study, 2026-09-14.** The owner asked for a new font from scratch
that could fill Exciting's role as the beautiful, functional complement to
**Exposure Sans, a modified version of Inter** by Rasmus Andersson and The Inter
Project Authors, copyright (c) 2016 The Inter Project Authors, SIL OFL 1.1.
The alternate may establish its own design direction; it is not a refinement of
the Chicago-inspired drawing or a selection to replace it.

The resulting **Exciting Lilt** concept is in
[`fonts/exciting-lilt/`](../fonts/exciting-lilt/README.md), with an
[interactive pairing specimen](../fonts/exciting-lilt/specimen.html).
Its current visual hypothesis is a deliberate **glyphic / flare-serif**
direction: warmth through round bowls, softly flared terminals, moderate stroke
contrast, open counters, and flowing exits on `R/g/y`. V4 extends v3’s soft
upright language to free horizontal and diagonal ends and fills out the
straight strokes for more even colour. V5 carries the soft end into curved
exits, rounds the comma and quotes, finishes the `Q` tail, brings `o/O` to
their siblings' weight, and gives the capitals their own room. V6 adds a
little space and quieter swelling to repeated `f/t` crossbars and redraws
the congested joins of `@/§`. V7 puts the stem letters on `n`'s rhythm,
fills out `e` and completes Latin Extended-A. V8 fixes `A`'s punctuation
kerning, gives `%` the figures' colour and finishes the guillemets and
asterisk. V9 gives text a baseline colon beside the clock's centred one,
puts the fences on one height, spaces `j` like `i`, sets the operators on one
axis and completes one-sided kerning classes. V10 makes the Bold heavier, to
about Exposure Sans Bold's colour, in a single weight pass over the finished
drawing, and keeps v9's drawing as a Semibold beside it (see the versioned
reviews below).
A two-storey `a`, distinct `I/l/1`, and open-top `4` retain ordinary reading cues.

The original coordinate source is
[`scripts/fonts/exciting_lilt/build.py`](../scripts/fonts/exciting_lilt/build.py).
It authors contours and shared construction primitives directly; no existing
font, old Exciting skeleton, traced bitmap, or third-party outline enters the
build. This independent construction is the scope of the fresh study, not a
retroactive change to LLP 0164's skeleton pipeline. It uses the repository MIT
license. The editable UFO and TTF/OTF/WOFF2 files are reproducible outputs.

The prototype has two styles, Semibold (600, v9's drawing) and Bold (700),
each with 364 mapped characters and 366 glyphs, and 3,467 and 3,501 kerning pairs, including accent inheritance. Cap height is **716/1000**, aligned
with the current V2 counterpart rather than the older 727.5/1000 target above;
x-height is **548/1000**. Line metrics are +1000/−260, with Windows clearance
+1000/−280. The ordinary size floor stays **17px** and the rationed use-site list
above still governs. Start with native kerning and **zero tracking**; the older
Exciting's display tracking was fitted to a different spacing design.

In the Bold every digit advances 663 units; between two figures a contextual
alternate sets the colon centred on them, 302 units wide, and all 1,440 `HH:MM`
times shape to 2,954 units (Semibold: 651, 290 and 2,894). Text keeps a baseline colon of the same advance. Canonical Latin
compositions, combining marks, and dot removal are supported; Romanian comma
accents, Latvian forms, and Czech/Slovak side carons receive explicit drawings.
Coverage remains selected Latin, not a claim of full localization or non-Latin
support.

### Coverage and whole-string fallback

**Policy, 2026-09-29.** Lilt's use sites — alerts and failure states, boot and
recovery, onboarding, the lock-screen clock and a dialog's single primary
action — set a string in Lilt only when Lilt covers every character in it.
Otherwise the whole string is set in Exposure Sans at a heavier weight, as
LLP 0006 already specifies for the display role while Exciting does not exist.
Per-glyph fallback would switch faces mid-word: Vietnamese “Chào mừng” has `à`
in Lilt but not `ừ`, and a Greek or Cyrillic alert would set its letters in one
face and its figures and punctuation in another. The decision is per string,
not per glyph, and belongs to the text stack that chooses the display face.

**Implemented in the product, 2026-09-29** (LLP 0006 § Font loading and
fallback, item 5). Styled scene text carries a role, `Text` or `Display`. For a
display string the renderer tries the display face nearest the requested
weight; if the shaped string has any missing glyph, the whole string is set in
Exposure Sans at that weight, never below Semibold. Lilt's two styles are drawn
to Sans Semibold's and Bold's colour, so the weight numbers carry over. The
product embeds no display face yet. Choosing one is this RFC's open decision,
and embedding it is then one entry in the renderer's font table.

Validation covers format loading, coverage, line clearance, normalization,
kerning, clocks, contour integrity, and byte-identical rebuilding. The shared
contour gate now gives PathPen its glyph set so genuine composite glyphs can be
resolved; the validation exercises this separately from flattened final outlines.
The shipping renderer's 17px quarter-pixel grid passes the existing `o/e/A/B/8`
counter floors in both polarities. `4` has an open top and is visually reviewed,
so the enclosed-triangle gate is inapplicable. Exact minima and binary hashes
are in the [validation report](../fonts/exciting-lilt/validation.json).

This is a **reviewable alternate concept**, not a tournament winner, designer
handoff, completed production family, or product-font change. The colour proof
uses HarfBuzz/FreeType; a separate unscaled 17–96px ladder uses the shipping
renderer. Owner preference, physical-device and native-language review, and
hinting remain production questions. The existing Exciting v15 is preserved.

## Lilt v2 drawing review

This section records the preserved **0.002** drawing. Later revisions are
documented below; the current candidate is **0.009**.

**Owner-directed revision, 2026-09-14.** The owner's review of Lilt v1 found
the clock figures, spacing, and several individual letters successful, but
identified doubled bowl-to-stem joins and a visual identity that disappeared
at UI sizes. The owner requested open bowl attachments, a deliberate decision
about flare, repaired construction notches, a grounded `g`, balanced `S`
spacing, and more room in `e`. The broader direction was more warmth in the
frequent lowercase forms. This feedback governs the **0.002** alternate.

The revision keeps the stroke's readable waist and widens the terminals.
The shared 126-unit nominal stem now has **170-unit ends and a 110-unit waist**,
compared with 126 and approximately 104 before: nearly triple the end-to-waist
difference. `n/m/h` share an arch with a thinner entry and a flared foot;
`u` rotates that construction and `r` uses the shared stem with a drawn arm.
This makes the flare visible at 24–48px and removes the former treatment split
between `n/h` and `m/u/r`.

`b/d/p/q/g` use **open arcs**, with the attachment side supplied by the stem.
At y=274, measured join widths fall from 153.4 to 110.6–111.2 units in
`b/d/p/q`, and from 162.2 to 112.9 in `g`. The far side is 128 units in all five.
The `g` bowl reaches −12 instead of +8, while its descender still reaches −217.

The `k/K` polygons reach 30 units farther into the stem. `R` and `G` have
continuous exterior contours through the previous steps, retaining the curved
`R` exit. `S` moves right nine units without changing its advance, balancing
its sidebearings at 26/26. The `e` crossbar is 58 units instead of 69, with its
centre 3.5 units higher and additional headroom above. Across all 16 sampled
quarter-pixel phases at 17px, the minimum eye increases from **8 to 10px²** in
both polarities. `c/e/s` have more open apertures, and `a` has a curved tail with
26 units of extra advance; accent derivatives inherit the new drawing.

Digits, colon, `t/l/Q`, and the deferred `$/@/§` drawings and advances are
byte-identical to v1. Character coverage and the kerning lookups are unchanged;
mark anchors are regenerated for the revised outlines. The existing validation
still passes format, composition, clock, contour, and deterministic-build checks.

The original binaries and evidence are preserved in
[`versions/v1/`](../fonts/exciting-lilt/versions/v1/README.md); its original
source and UFO remain in commit `b17ee1d4546573e46c509c26f4b929c406ecab32`.
[`review_v2.py`](../scripts/fonts/exciting_lilt/review_v2.py) verifies the measured
changes and produces a [before/after drawing proof](../fonts/exciting-lilt/versions/v2/drawing-review-v2.png)
and [native 17–48px comparison](../fonts/exciting-lilt/versions/v2/joins-at-size-v2.png).
The latter uses the shipping rasterizer, with a separately labelled 5×
nearest-neighbour enlargement of the 17px samples. The interactive specimen
offers both Lilt revisions, Exciting v15, and the existing system counterpart.
The revision is ready for owner visual comparison; it does not select a product
font or claim that measured repairs alone settle the identity question.


## Lilt v3 coherence review

**Historical revision:** binaries and evidence are preserved under
[`versions/v3/`](../fonts/exciting-lilt/versions/v3/README.md); see later revisions below.

**Owner-directed revision, 2026-09-14.** The review of v2 verified the join,
notch, aperture, and spacing repairs, but found the newly prominent flare
inconsistent across the alphabet. The owner asked for a drawing pass toward
coherence: extend the flare to previously parallel uprights, soften and reduce
the feet, draw a true `u`, and give the `a` tail more space. This feedback governs
**0.003**. It authorizes the revision of the alternate, not selection of the OS's
signature font.

The direction is now explicitly **glyphic / flare-serif**. Warmth comes from
related stroke transitions throughout words, with free terminals that swell
gently and attached terminals that flow into their bowls or exits. It is a
larger departure from the original sans concept, chosen deliberately in
response to the owner's feedback. Round and diagonal letters retain their
existing modulation; flare is applied to uprights and adapted where those
uprights meet curves, bars, or diagonals.

The standard 126-unit nominal stem has approximately **150-unit ends and a
110-unit waist**, compared with v2's 170/110. A shallow convex terminal face
meets the baseline or cap line at its centre, with lightly rounded corners.
The flare is confined to the outer **128 units** of each end; the middle of
the upright is straight. This avoids repeating full-height concave sides and
reduces the excess foot width from about 1.02px to 0.68px at the 17px floor.
The built `i/l/j` have matching 110-unit waists and 149.9-unit heads, sampled
six units inside the terminal to clear the convex crown. `n/m/h/r` share the
softer foot, and `g` shares the head while retaining its grounded bowl.

Previously parallel `l/j/f/t/a`, `B/D/P/R/J/U/M/N`, and `1/4` receive individually
fitted transitions; `Y/ß` and compound forms follow the same language. The
`l/j` hooks, `t`'s rising head, and `R`'s continuous leg remain. `B/D/P/R` have
approximately 112-unit uprights at their counters, with the edges swelling
into their bowl joins. Free heads and feet are typically 150 units; the `J`
is 154 and the narrower `4` is 146. Neither bowl joins nor the `1`'s flag and
base bar are forced into the geometry of a free terminal. Thorn and micro
use one continuous upright instead of layering complete flared stems that
would leave false terminals at internal joins.

The `u` has a new lower bowl, not a rotated `n`. Its counter rises into the
right upright with a vertical tangent; the lower right carries a fuller return
stroke (178.6 units at y=100 versus 160.7 in v2). The `a` has a gently modulated
stem and a tail shortened by eight units. Its advance increases from 635 to
650, making the right sidebearing **36 instead of 13**. With native shaping,
the horizontal ink gap in `an` increases from **43 to 76 units**. Accented
forms inherit the drawing and advance; kerning lookups remain unchanged.

V2's repairs remain intact. The open `b/d/p/q` attachments measure 108 units
and `g` 110 at half x-height, with 128-unit far sides. The `g` bowl still reaches
−12; `S` remains 26/26; `k/K/R/G` retain continuous junctions. `c/e/s`, the eight
digits other than `1/4`, colon, `Q`, and the deferred `$/@/§` keep their exact
v2 outlines. All ten figure advances remain 651 and the colon remains 290:
all 1,440 clocks and all 121 digit/colon pairs retain their layout. Attached
`T` cedilla and `i/u` ogonek anchors overlap the shallow terminal crown by six
units to avoid floating attachments or intersections after grid rounding.

The generated UFO, TTF, OTF, and WOFF2 rebuild byte-identically. Format,
coverage, normalization, mark stacks, kerning, contour integrity, clock, and
17px quarter-pixel counter gates pass. Counter minima remain those of v2:
`o` 23px², `e` 10px², `A` 7px², `B` 13/15px², and `8` 11/17px² in both
polarities. FontBakery's remaining findings are recorded in the font directory;
its tool-version FAIL is not reported as a clean certification.

[`review_v3.py`](../scripts/fonts/exciting_lilt/review_v3.py) writes
[measured comparisons](../fonts/exciting-lilt/versions/v3/drawing-review-v3.json), a
[word comparison](../fonts/exciting-lilt/versions/v3/drawing-review-v3.png),
[700px details](../fonts/exciting-lilt/versions/v3/terminal-detail-v3.png), and
[64 native renderer jobs](../fonts/exciting-lilt/versions/v3/coherence-at-size-v3.png)
covering 17/24/32/48px in both polarities. A separately labelled
[5× enlargement](../fonts/exciting-lilt/versions/v3/reading-floor-v3.png) exposes the actual
17px coverage pixels. The larger detail and colour specimen use HarfBuzz and
FreeType; the native sheet uses the shipping rasterizer. None is a running
OS screenshot.

V2 binaries and evidence are preserved in
[`versions/v2/`](../fonts/exciting-lilt/versions/v2/README.md), with their source
and UFO in commit `75d02777`. At this revision, the interactive specimen compared
v3 with v2, v1, Exciting v15, and the existing system counterpart. The revision was ready
for visual comparison; owner preference, device review, native-language review,
and a production hinting pass remain open.


## Lilt v4 terminal and colour review

**Historical revision:** binaries and evidence are preserved under
[`versions/v4/`](../fonts/exciting-lilt/versions/v4/README.md); see later revisions below.

**Owner-directed revision, 2026-09-14.** The owner supplied Fable’s review of
v3 and requested another drawing pass. The review found the upright alphabet
coherent but identified square free arms and diagonal ends, a lighter colour
in straight letters than in bowls, and an ear-like projection at the `g`
head. This governs **0.004**, a consistency pass within the alternate’s chosen
glyphic direction. It does not select a product font or close the designer
checkpoints for Exciting.

### Free ends in every direction

The free horizontal ends of `E/F/L/T/Z`, the `7` head, and the `1` base bar
receive shallow convex faces, soft corners, and local flares. Related free
ends in `I/z`, `f/t/4`, `G`’s inner bar, and `2/5` receive the same treatment.
Top and baseline arms spread inward to keep their alignment lines. The
horizontal strokes remain lighter than uprights; six units inside the end,
their thickness increases by 14–18 units over the old square cuts.

Free diagonal ends of `v/w/x/y/A/V/W/X/Y/K/k`, the `7` foot, and the `4` head
now have fitted flares. Each authored cut has explicit spread values and a
transition length. [`terminals.py`](../scripts/fonts/exciting_lilt/terminals.py)
trims adjacent line or Bézier segments without losing their endpoint tangents
and fits the terminal into that stroke. It never selects outlines by angle or
applies an indiscriminate emboldening operation. The catalogue lives beside the
original drawings in `build.py`; it is applied before accents and compound
letters inherit those drawings. Diagonal heads/feet gain approximately
12–22 units of horizontal span at the six-unit sample. Internal meetings,
vertices, and already drawn curved exits are not free cuts.

### More even stroke colour

A standard upright now has a **120-unit waist and approximately 155-unit
ends** (154.4 in the built TTF six units inside the crown). V3 was 110/149.9.
The local 128-unit transitions, convex faces, and soft corners remain; the
end-to-waist difference decreases from about 40 to 35 units. This is a modest
increase in the body of the stroke, not a return to v2’s conspicuous feet.

The custom uprights and their attached transitions receive the same ten-unit
increase, including `l/j/f/t/a`, `B/D/P/R/J/U/M/N/Y`, `1/4`, and compounds.
`B/D/P/R` measure 122 at their counters. At half x-height, `n/m/h` measure
120 on the upright and 127.2 on the shoulder side, against the unchanged
139-unit sides of `o`. The straight/round contrast is reduced without making
all stroke orientations equally heavy.

The `g` head stays at **149.9 units**, while its waist grows from 110 to 120.
Its outer projection beyond the waist falls from 20 to 15 units. This tempers
the ear-like appearance in the enlarged proof without widening the head.
The [focused g comparison](../fonts/exciting-lilt/specimen.html#g-review)
provides 17/24/48px words and an enlarged glyph in both background modes.
**Physical-device inspection is pending:** no phone was attached locally
for this pass. The native-renderer proofs do not stand in for that check.

### Retained repairs and evidence

`b/d/p/q` attachment strokes now measure 118 units and `g` 120, still below
the 128-unit far bowl sides. The `g` bowl remains at −12, `S` at 26/26
sidebearings, and `k/K/R/G` at their continuous topology. The independently
drawn `u` retains its weighted lower-right return. The `a` right sidebearing
stays 36; `an` has a 74-unit horizontal ink gap with the slightly wider `n`
foot. Every glyph advance and every kerning lookup is unchanged from v3.
Outer diagonal tips are fitted within that spacing. All 3,844 ASCII
letter/figure pairs have no ink intersections with native shaping (0.1-unit²
numerical tolerance), including repeated `xx`, `YY`, and `VV`.
`c/e/s/o`, `0/3/6/8/9`, colon, `Q`, and deferred `$/@/§` keep exact outlines.
The A-ogonek anchor overlaps the new curved foot by six units, and the
long-s derivation clears the entire revised f crossbar without a loose fragment.

All 351 mapped characters, canonical compositions and mark stacks, real GPOS
kerning, contour integrity, and line clearance pass in the generated formats.
All 1,440 clocks retain their 2,894-unit advance; all 121 digit/colon pairs
remain unkerned. TTF, OTF, WOFF2, and UFO rebuild byte-identically. The 17px
quarter-pixel counter minima are unchanged in both polarities: `o` 23px²,
`e` 10px², `A` 7px², `B` 13/15px², and `8` 11/17px². FontBakery records
65 PASS, three WARN, no ERROR/FATAL, and its existing pinned-tool-version
FAIL; there is no font-content FAIL.

[`review_v4.py`](../scripts/fonts/exciting_lilt/review_v4.py) produces the
[measurements](../fonts/exciting-lilt/drawing-review-v4.json),
[v3/v4 word comparison](../fonts/exciting-lilt/drawing-review-v4.png),
[700px details](../fonts/exciting-lilt/terminal-detail-v4.png),
[64 native 17/24/32/48px renders](../fonts/exciting-lilt/coherence-at-size-v4.png),
and a labelled [5× view of the 17px pixels](../fonts/exciting-lilt/reading-floor-v4.png).
The large composition uses HarfBuzz/FreeType; the native sheet uses the
shipping rasterizer. Supporting text remains Exposure Sans V2, modified Inter
by Rasmus Andersson and The Inter Project Authors, copyright (c) 2016,
SIL OFL 1.1, with attribution on each proof. These are not OS screenshots.

V3 binaries and evidence are preserved in
[`versions/v3/`](../fonts/exciting-lilt/versions/v3/README.md), with source and
UFO in commit `3f2ae4e7`. Its six review artifacts still reproduce
byte-identically through `review_v3.py`. The interactive specimen now compares
v4, all three preserved Lilt versions, Exciting v15, and the system counterpart.
The drawing is a candidate for product-role comparison; owner selection,
physical-device review, native-language polish, and production hinting remain open.


## Lilt v5 curved ends, punctuation and capital rhythm

**Historical revision:** the complete source, UFO, binaries and evidence are
preserved under [`versions/v5/`](../fonts/exciting-lilt/versions/v5/README.md).

**Owner-requested review, 2026-09-24.** The owner asked for a fresh look at
the whole face — as a set, glyph by glyph, and in common usage — and a new
version based on what should be different, keeping the current one. The
review judged v4's direction sound and found it unfinished in places. This
governs **0.005**, a consistency and rhythm pass inside the chosen glyphic
direction. It does not select a product font.

### What the review found

- **Two terminal systems.** Every straight stroke ended in v4's soft, flared
  cap, while the curved exits of `c e s a r f t j g y`, `C G J S`, `2 3 5 6 9`,
  `? ß £ § &` stayed flat cuts from v1/v2. At display sizes the round letters
  read as a plainer face.
- **Round letters outweighed their siblings.** `o` measured 139 units at its
  sides against 127 for `c/e` and 128 for the open bowls; `O` was 148 against
  136 for `C/G` and 135 for `D`. Words with several o's darkened.
- **A square comma beside a round period.** The comma and quotes were
  flat-topped wedges next to the round period, colon and i dot.
- **A stick for a tail.** The `Q` tail was a straight bar pushed into the
  counter, unlike the flowing `R` leg the concept names as characteristic.
- **Lowercase-sized capital spacing.** `H` had 57 units at its waist, the same
  as `n` (55), around a counter nearly half again as wide. Cap words and
  capital-to-lowercase joins crowded.
- **Slovak `Ľ`.** Its side caron was placed at the advance edge past the arm,
  so `ĽUDIA` read as `L’UDIA`.

### Changes

Curved exits take the terminal language through a separate `flare()` in
[`terminals.py`](../scripts/fonts/exciting_lilt/terminals.py). The upright
`finish()` trims a stroke and re-enters along its tangent; on a curving stroke
that leaves a barb on the concave side (tried first and rejected in the
proofs). `flare()` slides the cut's two corners outward along the cut — 5
units on the counter side, 9 on the outer side — and keeps the adjoining
curves' far ends and handles, so the swell spreads across the whole approach.
The face takes the uprights' shallow crown and small round corners. Measured
eight units inside the cut, the 25 sampled curved ends widen by 12–14 units
(about 15%, against about 29% for uprights). Apertures keep their openings.
The `&` arm and leg use the diagonal `finish()`.

`o` becomes 131 and `O` (with `Q`, `Ø`, `Œ`) 138 units at the sides. The comma
is the period's oval with a tapering tail and a soft end; the quotes are the
comma raised, and the left quotes its rotation. The `Q` tail grows out of the
bowl's lower stroke, sweeps right with a slight lift like the `R` leg, and ends
in a soft terminal; the counter is now identical to `O`'s.

`CAPITAL_ROOM` in [`build.py`](../scripts/fonts/exciting_lilt/build.py) adds
20 units to straight capital sides, 8 to round sides and 6 to open or
diagonal sides (`H` 57 → 77 at the waist, `O` 34 → 42, `A/V` 3 → 9). `C`, `J`
and `S` absorb the units their new ends reach; `S` stays balanced at 34/34.
Lowercase, figure and punctuation advances and all kerning lookups are
unchanged. `Ľ` keeps its caron 24 units right of the stem, inside the
letter, with no added advance.

Left alone deliberately: the swollen ends of the `f/t` crossbars and `E/F`
middle arms (the owner-approved v4 treatment) and all figure advances.

### Evidence

All 351 mapped characters, canonical compositions, mark stacks, kerning,
contour integrity and line clearance pass. All 1,440 clocks keep their
2,894-unit advance. TTF, OTF, WOFF2 and UFO rebuild byte-identically. The 17px
quarter-pixel counter minima hold in both polarities; `o` opens from 23 to
24 px². No ink collisions occur in any of the 3,844 ASCII letter and figure
pairs. FontBakery matches v4: 65 PASS, three WARN and the pinned-tool-version
FAIL.

[`review_v5.py`](../scripts/fonts/exciting_lilt/review_v5.py) asserts each
change and writes the [measurements](../fonts/exciting-lilt/drawing-review-v5.json),
[v4/v5 word comparison](../fonts/exciting-lilt/drawing-review-v5.png),
[700px details](../fonts/exciting-lilt/terminal-detail-v5.png),
[64 native renders](../fonts/exciting-lilt/coherence-at-size-v5.png) and the
[5× view of the 17px pixels](../fonts/exciting-lilt/reading-floor-v5.png).
`review_v4.py` now targets the archived v4 binaries and reproduces its six
artifacts byte for byte. Owner preference, physical-device review,
native-language polish and production hinting remain open.


## Lilt v6 crossbar rhythm and symbol joins

**Historical revision:** the complete source, UFO, binaries and evidence are
preserved under [`versions/v6/`](../fonts/exciting-lilt/versions/v6/README.md).

**Owner-requested candidate, 2026-09-25.** After reviewing Lilt v5 and Exposure
Sans Original 04 together, in realistic runs and as individual glyphs, the
owner requested another drawing of each while preserving the previous ones.
V6 / **0.006** is a local optical pass within the warm, glyphic direction.
The display role, one Bold weight, 17px floor, proportions and charter remain.

The `f/t` crossbars formed a dense horizontal rhythm in “Getting started”,
“little”, “Battery”, “off” and “Tiffany”. A spacing-only proof came first:
`ff/tt` gain **12 units**, `ft/tf` **10**, without changing ordinary advances.
That separates the facing bars; a second, modest drawing change quiets the
swell at their ends. Six units inside the free faces, the bar ends now measure
**94 units** on both sides, against v5's 100 left / 102 right. Their reach,
shallow crowns and soft corners remain. All outline differences in `f/t` are
inside the crossbar band: `t`'s rising head and curved exit and `f`'s head and
foot remain byte-identical outside it. Their derived forms inherit the change.

The resulting midline gaps are **59/58/62/65 units** in `ff/ft/tf/tt`, against
47/48/52/53. All 2,772 previous kerning pairs stay intact. The four new pairs
and their composed `t` derivatives add 25 entries, giving **2,797 pairs**;
NFC/NFD forms retain identical shaping.

`@` is redrawn as a continuous spiral and bowl-to-return transition. This
removes the pointed overlap at the lower exit and opens the surrounding loop.
It has one inner `a` counter instead of three closed spaces; that inner
counter is **18.9% larger**. Its new free exit and inner head share the soft
terminal language. `§` keeps its established free ends, rounds the waist
turns, and enlarges the softly cornered central counter by **14.2%**. These
are optical refinements, not a new symbol style. Both retain exact advances
and bounding boxes.

Every glyph advance and bearing, all line metrics, weight and coverage stay
identical to v5. Only `f/t/@/§` and `ţ/ť/ț/ſ` change outlines. The established
`a/e/g/Q/R`, capital rhythm, round punctuation and all figures remain exact.
All 351 mapped characters, normalization, mark stacks, format loading, line
clearance and contour checks pass. All 1,440 clocks stay **2,894 units** wide,
with 651-unit figures and the 290-unit colon; all 121 digit/colon pairs remain
unkerned. All 3,844 ASCII letter/figure pairs clear without ink intersections.
The 17px quarter-pixel counter minima stay 24 (`o`), 10 (`e`), 7 (`A`), 13/15
(`B`), and 11/17 (`8`) px² in both polarities. TTF, OTF, WOFF2 and UFO rebuild
byte-identically.

[`review_v6.py`](../scripts/fonts/exciting_lilt/review_v6.py) checks these
boundaries and creates [measurements](../fonts/exciting-lilt/drawing-review-v6.json),
the [before/after proof](../fonts/exciting-lilt/drawing-review-v6.png),
[enlarged symbols and crossbars](../fonts/exciting-lilt/terminal-detail-v6.png),
the [spacing-only comparison](../fonts/exciting-lilt/spacing-study-v6.png),
[64 native 17–48px renders](../fonts/exciting-lilt/coherence-at-size-v6.png),
and [5× views of the 17px pixels](../fonts/exciting-lilt/reading-floor-v6.png).
FontBakery remains at 65 PASS, three WARN, no ERROR/FATAL and the known
repository-pinned-tool-version FAIL. `@` no longer appears in its contour
warning; the soft hyphen still does. The complete tool output remains linked
from the font README.

The [v5 archive](../fonts/exciting-lilt/versions/v5/README.md) includes exact
source snapshots and a hash manifest as well as the UFO, binaries, license,
reports and proofs. Its documented source rebuild reproduces all three font
formats and the UFO exactly. `review_v5.py` now targets the archive and
reproduces its six historical review artifacts byte for byte. Earlier archives
are untouched.

These comparisons use HarfBuzz/FreeType and the shipping rasterizer; none is a
running-device screenshot. **17px remains a display floor**, not a new text-role
approval. This candidate does not select the product font or accept this Draft
RFC. Owner comparison, physical-device and native-language review, and
production hinting remain open.


## Lilt v7 stem spacing, e, f and coverage

**Historical revision:** the complete source, UFO, binaries and evidence are
preserved under [`versions/v7/`](../fonts/exciting-lilt/versions/v7/README.md).

**Owner-requested candidate, 2026-09-26.** After reviewing Lilt v6 and
Exposure Sans Original 05 together — as sets, glyph by glyph and in common
usage — the owner asked for another drawing of each while preserving the
previous ones. The review measured v6 against its own references. Its
outlines are consistent: uprights 118–128 units, capitals 120–135, round
horizontals 78–87, diagonals modulated the same way in `v w y A V W`. Five
things were not consistent, and one common Latin block was missing. V7 /
**0.007** corrects those inside the warm, glyphic direction; the display
role, one Bold weight, 17px floor, proportions and charter remain.

**Stem letters on n's rhythm.** `i` and `ı` carried 79 units of sidebearing
on each side while `n`'s stem has 55 and 57; `l` carried 71 on its stem
side and `j` 75. In “little”, “Illinois”, “minimum”, “will” and “Lily” the
narrow letters floated. V7 draws `i ı l` at `n`'s stem position and gives
`i ı j` `n`'s right side: advances 278 → 232 (`i ı`), 291 → 275 (`l`), 296 →
278 (`j`). Every composed `í ì î ï ĩ ī ĭ į ĺ ļ ľ ł ĳ ȷ` follows, `ĺ`'s acute
centres on the stem instead of the footed advance, and `ł`'s slash keeps its
geometry. `G`'s right side measured 77 against a straight capital stem's 59
and `O`'s 42; it gives up 22 units and its `AVWXY` pairs relax from −22 to
−10. No other advance changes.

**A fuller e.** Alone among the round letters, `e` was drawn light: 61 units
at the crest against `o`'s 78 and `c`'s 80, with 117 units on its right
side. Its eye's top and right wall move in so the crest measures 70 and the
sides 121 and 117; the bar sits four units lower (252–310) to keep the eye's
height. A ladder of eye heights was measured through the shipping rasterizer
before choosing: crests of 76 dropped the 17px eye from 10 to 8 px², the
admission floor, so the crest settles at 70 and the eye keeps v6's 10 px² in
all sixteen phases. `æ` and `œ` inherit the change.

**Hooks on the ascender line.** `f` and `ß` reached 766, 26 units above the
740 ascender, and stood taller than `b h k l` beside them. Their hooks now
overshoot the line by 13 like a round letter; crossbar, stem and flares are
untouched, and `ſ` follows.

**Centred symbols.** `' "` were 13 units left of centre, `< >` 15, `$` 10,
`§` 10, `¶` 24 and `← →` 12; each is now centred within a unit, with `↑ ↓ ↔`
derived as before.

**The rest of Latin Extended-A.** `Đ đ Ħ ħ Ŧ ŧ Ŀ ŀ Ŋ ŋ ĸ ŉ` were unmapped, so
Croatian, Serbian Latin, Bosnian and Vietnamese `Đ`, Maltese `Ħ`, Sámi `Ŧ Ŋ`
and Catalan `Ŀ` fell to the missing-glyph box. `Đ` shares `Ð`'s drawing; the
other barred forms add one lighter horizontal to their base letter; `Ŋ ŋ`
run the right stem through the baseline into a hook of `j`'s depth with the
family's soft curved terminal, the `N` diagonal meeting the footless stem
just below the baseline. Each new letter inherits its base's kerning (172
pairs, for **2,969**), and coverage rises from 351 to **363 mapped
characters**; every code point from U+0100 to U+017F is now mapped.

[`review_v7.py`](../scripts/fonts/exciting_lilt/review_v7.py) verifies the
frozen v6 archive, that only the named outlines and advances change, the
stem measurements, the `e` and hook geometry, symbol centring, the new
letters and their kerning, and all 5,476 letter/figure pairs, and writes the
[measurements](../fonts/exciting-lilt/drawing-review-v7.json),
[before/after proof](../fonts/exciting-lilt/drawing-review-v7.png),
[enlarged letters](../fonts/exciting-lilt/terminal-detail-v7.png),
[64 native 17–48px renders](../fonts/exciting-lilt/coherence-at-size-v7.png)
and [5× views of the 17px pixels](../fonts/exciting-lilt/reading-floor-v7.png).
All 363 mapped characters, normalization, mark stacks, format loading, line
clearance and contour checks pass; all 1,440 clocks stay 2,894 units wide;
TTF, OTF, WOFF2 and UFO rebuild byte-identically. FontBakery remains at 65
PASS, three WARN and the pinned-tool-version FAIL, now written by
[`fontbakery_check.py`](../scripts/fonts/exciting_lilt/fontbakery_check.py).
The [v6 archive](../fonts/exciting-lilt/versions/v6/README.md) holds the
exact source snapshot, hash manifest and a tested rebuild; `review_v6.py`
targets it and reproduces its seven artifacts byte for byte.

These comparisons use HarfBuzz/FreeType and the shipping rasterizer; none is
a running-device screenshot. **17px remains a display floor**, not a text-role
approval. This candidate does not select the product font or accept this
Draft RFC. Owner comparison, physical-device and native-language review, and
production hinting remain open.

## Lilt v8 punctuation, percent and guillemets

**Historical revision:** the complete source, UFO, binaries and evidence are
preserved under [`versions/v8/`](../fonts/exciting-lilt/versions/v8/README.md).

**Owner-requested candidate, 2026-09-26.** The owner asked for another
review of Lilt v7 and Exposure Sans Original 06 — as sets, glyph by glyph
and in common usage — and a new version of each, keeping the current ones.
V7's letters measured consistent, so this pass looked at what sits beside
them. One kerning class was wrong and three symbols were out of voice.
V8 / **0.008** corrects them; no advance changes, and the display role, one
Bold weight, 17px floor, proportions and charter remain.

**A's punctuation.** V7 kerned `A` with `V W Y` against the period and
comma (−67). Unlike them, `A` stands on the baseline, so “USA.” and “A,”
left the dot 28 units from its flared foot. Unkerned, the diagonal-foot
`X.` and `K.` measure 103 and 105; `A.` keeps −25 for the open space above
its foot, a **70-unit** ink gap. The closing quotes were unkerned against
`A` (261 units) while `“A` measured 215; `A”` and `A’` now take −46 for the
same gap, and straight quotes on either side take −69 (214–215). Every
composed `A` inherits these pairs: 60 are added, for **3,029**.

**Percent colour.** In “Battery at 4%”, a critical-alert phrase this face
exists for, `%` read a weight lighter than the figure beside it: ring sides
84 and tops 73 against the `0`'s 135 and 85, and a diagonal 74 across its
stroke. The rings grow 16 × 14 units so the counters stay open while the
sides reach 104, the tops 80 and the diagonal 96; advance, bounds and
centring are v7's. Heavier or larger rings were measured through the
shipping rasterizer and rejected: they let the diagonal pinch off a third
enclosed pocket at some 17px phases. The rings keep exactly two counters in
all sixteen phases, at 5 and 6 px² minimum (v7: 6 and 6). `‰` follows,
re-centred with a 26-unit gap between its lower rings, at 6 / 6 / 6 px².

**Soft ends for the last sharp marks.** The guillemets `« » ‹ ›` and the
asterisk kept square-cut free ends beside letters that all end softly.
They take the v4 pass's upright and diagonal finish — a shallow
crown, round corners and a small spread (6 units a side on the guillemets'
83-unit strokes, 2 on the asterisk's 73-unit spokes) — with position,
weight and advances unchanged.

[`review_v8.py`](../scripts/fonts/exciting_lilt/review_v8.py) verifies the
frozen v7 archive; that only `% ‰ « » ‹ › *` change outline and only the
`A` punctuation and quote pairs change kerning; every measurement above;
all 5,476 letter/figure pairs; and, new in v8, 1,116 letter/figure ×
punctuation pairs (`. , : ; ! ? ’ ” ) ] }` after, `“ ‘ ( [ { ¿ ¡` before),
none overlapping and none closer than 40 units except `(j [j {j`, where a
descender sits under an opening fence. It writes the
[measurements](../fonts/exciting-lilt/drawing-review-v8.json),
[before/after proof](../fonts/exciting-lilt/drawing-review-v8.png),
[enlarged glyphs](../fonts/exciting-lilt/terminal-detail-v8.png),
[64 native 17–48px renders](../fonts/exciting-lilt/coherence-at-size-v8.png)
and [5× views of the 17px pixels](../fonts/exciting-lilt/reading-floor-v8.png).
All 363 mapped characters, normalization, mark stacks, format loading, line
clearance, contour and 16-phase counter checks pass; all 1,440 clocks stay
2,894 units wide; TTF, OTF, WOFF2 and UFO rebuild byte-identically; FontBakery
is unchanged at 65 PASS, three WARN and the pinned-tool-version FAIL. The
[v7 archive](../fonts/exciting-lilt/versions/v7/README.md) holds the exact
source snapshot, hash manifest and a tested rebuild; `review_v7.py` targets
it and reproduces its six artifacts byte for byte, now that its symbol table
replays the recorded order instead of a hash-seeded set order.

These comparisons use HarfBuzz/FreeType and the shipping rasterizer; none is
a running-device screenshot. **17px remains a display floor**, not a text-role
approval. This candidate does not select the product font or accept this
Draft RFC. Owner comparison, physical-device and native-language review, and
production hinting remain open.

## Lilt v9 colon, fences, j and mathematics

**Historical revision:** the complete source, UFO, binaries and evidence are
preserved under [`versions/v9/`](../fonts/exciting-lilt/versions/v9/README.md);
[Lilt v10](#lilt-v10-a-heavier-bold) settles the weight question left open here.

**Owner-requested candidate, 2026-09-29.** A whole-font review of Lilt v8
and Exposure Sans Original 08 — as a pair, against their briefs and glyph by
glyph — found Lilt's letters sound and its punctuation outside the clock
unfinished, and the owner asked for a new version of each, keeping the
current ones. V9 / **0.009** corrects what the review measured. Apart from
`j`'s place, the letters' outlines, figures, weight and line metrics are v8's;
the display role, one Bold weight, 17px floor, proportions and charter remain.

**A text colon beside the clock's.** The brief's launch requirement is a
colon centred on the figures, and v8 drew only that colon, so in “Error:”,
“Recovery:” and “Storage full:” its lower dot sat 137 units above the period
and semicolon beside it. The text colon now takes the period's dot on the
baseline and the semicolon's upper dot, on the semicolon's 290 advance. A
contextual alternate (`calt`) substitutes v8's centred colon, unchanged as
`colon.fig`, whenever a colon stands between two figures; all 1,440 `HH:MM`
times keep it and their 2,894-unit width, and both colons advance 290 so a
clock keeps its width even without contextual alternates.

**One fence height.** The parentheses stood 1,050 units tall (−207…843) and
the brackets and braces 1,004–1,006 (−183…821), 81–103 units above the
740 ascender, so “(45°C)” in a heat alert set its fences a size above the
capitals. All six now span −190…770: 30 units above the ascender, 15 above
the descender. They are drawn from their own parameters rather than scaled:
the parentheses keep the 119-unit waist and 81 × 44 end cuts, the brackets
their 105-unit stem and 80-unit arms, the braces every curve and point with
only their straight runs 23 units shorter. Advances are unchanged.

**j on i's rhythm.** V7 gave `j` `n`'s right side but left its stem 101 units
from its origin, where `i` and `n` measure 55, so “Enjoy”, “Fiji” and
“Project” opened a gap before every `j`. The finished drawing moves 46 units
left with its advance (278 → 232); `ĵ` and `ȷ` follow, `ĳ` narrows 510 → 464,
and `ĵ`'s circumflex now centres on the stem (it sat 22 units left of it).
The hook tucks under the previous letter. After `( [ { ¡ ¿` it keeps v8's
place (+46); beside `q`, `Q` and the ogonek letters it clears the ink by 10
units, which also mends Lithuanian “įjungti”, overlapped by 4 in v8.

**One mathematical axis.** The operators sat on four centres: `+ =` 314,
`< >` 321.5, `÷` 343.5, `×` 347. SF, Inter and Helvetica Neue put every
operator on one axis at or below the hyphen, 0.36–0.43 of the figure height;
Lilt's hyphen measures 0.43 and its `+` 0.44. So `× ÷ < >` come down to
`+ =` rather than all rising to the figures' middle, `±` is redrawn inside
the plus's 58…570 box, and the missing minus sign (U+2212) is added as the
plus's bar. The moved operators keep v8's sizes and advances.

**The kerning classes' missing mirrors.** `O Q C G` were kerned −22 before
`V W X Y` but not after them, so “YOUR VOLUME” and “YOYO” alternated tight
and loose; the mirror takes the same −22, and `VO` now matches `OV`'s
144-unit ink gap. `D`'s bowl measures as `O`'s does against `A V W X Y` —
the same unkerned space — yet took no pairs; `D Ð Đ Ď` now join `O`'s right
side. Unkerned, `x` beside `o c e` measures within 1.2% of `v`'s space, so it
takes `v`'s round pairs (−14 / −15). The marks of `ī ĩ ĭ î ï` are wider than
`i` and met the arms of `T V W X Y` and the hooks of `F f` — Latvian “Tīkls”
overlapped by 18 units and “Vīns” by 31 — and, once the fences were lower,
the fences' arms; each such pair now opens just enough for a 10-unit ink
gap. Every v8 value is kept; 438 pairs are added, for **3,467**.

[`review_v9.py`](../scripts/fonts/exciting_lilt/review_v9.py) verifies the
frozen v8 archive; that only `: ( ) [ ] { } j ĵ ȷ ĳ ± × ÷ < >` change
outline, only `j ĵ ȷ ĳ` change advance, and only `−` and `colon.fig` are
new; that `colon.fig` is v8's colon byte for byte; each measurement above;
that every added kerning pair belongs to one of seven named groups and no
v8 pair changes; all 5,476 letter/figure pairs; the 1,116 letter/figure ×
punctuation pairs, where a `j` under an opening fence is still the only pair
closer than 40 units; and every mapped letter beside a fence, none closer
than 10. It writes the [measurements](../fonts/exciting-lilt/drawing-review-v9.json),
[before/after proof](../fonts/exciting-lilt/drawing-review-v9.png),
[enlarged glyphs](../fonts/exciting-lilt/terminal-detail-v9.png),
[64 native 17–48px renders](../fonts/exciting-lilt/coherence-at-size-v9.png)
and [5× views of the 17px pixels](../fonts/exciting-lilt/reading-floor-v9.png).
All 364 mapped characters, normalization, mark stacks, format loading, line
clearance, contour and 16-phase counter checks pass; validation now also
asserts the substituted colon in every clock time and the text colon
elsewhere; TTF, OTF, WOFF2 and UFO rebuild byte-identically; FontBakery is
unchanged at 65 PASS, three WARN and the pinned-tool-version FAIL. The
[v8 archive](../fonts/exciting-lilt/versions/v8/README.md) holds the exact
source snapshot, hash manifest and a tested rebuild; `review_v8.py` targets
it and, run into a separate directory, reproduces its six artifacts byte for
byte except the harness hash line, as the harness gained opt-in small-text
fitting after v8.

Left deliberately: `×` stays 7% larger than `+`, only moving to the axis;
the brackets' arm ends stay square; and Lilt's weight, whose lowercase
measures like Exposure Sans Original Semibold rather than Bold, is an owner
decision rather than a drawing fix. The fallback policy for strings Lilt
cannot set is recorded under
[Coverage and whole-string fallback](#coverage-and-whole-string-fallback).

These comparisons use HarfBuzz/FreeType and the shipping rasterizer; none is
a running-device screenshot. **17px remains a display floor**, not a text-role
approval. This candidate does not select the product font or accept this
Draft RFC. Owner comparison, physical-device and native-language review, and
production hinting remain open.

## Lilt v10 a heavier Bold

**Owner-requested candidate, 2026-09-29.** The owner suggested making
Lilt's Bold bolder. V9's lowercase measured like
Exposure Sans Original Semibold — outline ink density 0.505 against
Semibold's 0.513 and Bold's 0.562 — while the brief asks for presence through
mass. V10 / **0.010** keeps v9 complete under
[`versions/v9/`](../fonts/exciting-lilt/versions/v9/README.md), makes the whole
drawing heavier and redraws only what the heavier strokes would otherwise have
closed at 17px: coverage, line metrics, zones, the glyphic shapes, the soft
ends, the tabular clock and every v9 fix stay. The
[README review](../fonts/exciting-lilt/README.md#drawing-review-v10) tables
each measurement against v9 and Exposure Sans Original 10.

**One weight pass over the finished drawing.** After construction every
drawing grows by an ellipse with 11- and 6-unit half-axes
([`weight.py`](../scripts/fonts/exciting_lilt/weight.py)): a Minkowski offset
fitted as one smooth cubic per piece of at most 60° turn, with exact miters
at corners and Skia's stroker only as a fallback for an outline that would
cross itself. A piecewise-linear vertical map then returns the baseline,
x-height, cap height, ascender and descender to v9's lines, so strokes
thicken inward: stems gain 22 (the `n` waist 120 → 142, 0.259 of the x-height)
and horizontals about 10 (`o` 78 → 88). Flares scale by the stems' 1.18, so
the ends keep v9's 1.29 end-to-waist ratio, and contrast rises only slightly
(`o` side to top 1.68 → 1.74). Each sidebearing gives back 5 units; open
diagonal sides keep v9's, where the heavier tips would touch. Derived glyphs
are composed from v9's drawings, so each outline grows once; the operators
return to the 314 axis and the clock colon to 358 after the zone map.

**Where it lands.** The lowercase measures 0.572 (target 0.56–0.58), the
capitals 0.442 and the figures 0.452, against Sans 10 Bold's 0.562, 0.425 and
0.458. Through the shipping rasterizer a 28–36px Lilt title carries 0.489 of
coverage per x-height box, level with Sans 10 Bold's 0.487 (Semibold 0.44,
v9 0.43), over Sans 10 Regular 17px text at 0.352; a 17px Lilt primary action
measures 0.488 beside a Sans 10 Bold secondary one at 0.487 (Semibold 0.445).

**Counters make room; the floors stay.** Grown in place, the heavier strokes
closed or pinched counters at 17px, so the drawings change instead of any
floor. `e` widens 16 with its bar 14 lower (a 10 px² eye, floor 8); `A`'s
crossbar drops 16 (6, floor 4); the `%` rings step apart and start lighter, so
`%` and `‰` keep exactly two and three counters of at least 6 px² (v8's
floors 5 and 6); `©`, `®`, `™`, the superiors, ordinals and fraction figures
scale the finished letters rather than growing after scaling (`©`'s C stays
open, `®`'s bowl keeps 7 px²); `&`'s upper loop opens to keep 4; `g`'s tail and
`ß`'s lower terminal end sooner; marks over the x-height sit 8 higher and the
tilde itself 8 higher; `ą`'s ogonek hangs 16 further right; the guillemets'
chevrons sit 18 further apart; `@`'s head sits 20 lower, so its channel stays
open and the outline keeps two contours; and the parentheses are drawn 4
inside so their grown points still stop at −190…770. The shared gate's minima
are `o` 20, `e` 10, `A` 6, `B` 12/14 and `8` 10/15 px² in both polarities
(floors 8, 8, 4, 6, 6). A census of all 342 inked characters at 17px, in 16
phases and both polarities, finds three count changes from v9 — `@`, `ª` and
`Ţ`, each explained in the measurements — while `Õ ã î ĵ ŝ ũ ŷ` lose v9's
pockets.

**Spacing, clock and kerning.** Advances grow 12 — 22 with two open diagonal
sides, 17 with one — and `e`, `æ`, `œ`, `%`, `‰`, `« »` and `ď ľ ť` by the
amounts `build.py` names. Figures stay tabular at 663 with the figure colon at
302, so every `HH:MM` is **2,954** units (v9 2,894), and `calt` still sets the
centred colon between two figures. Every clearance pair was re-measured at the
new weight and mark heights: 118 values change and 34 pairs are added, all in
named groups, for **3,501**; no v9 pair goes away, and `j` after `( [ { ¡ ¿`
keeps v9's ink gaps exactly.

[`review_v10.py`](../scripts/fonts/exciting_lilt/review_v10.py) verifies the
frozen v9 archive; that every inked glyph is regrown and each advance change
is named; the zones, strokes, spacing, clock, operators and fences; the
kerning groups; all 5,476 letter/figure pairs; the 1,116 letter/figure ×
punctuation pairs, where a `j` under an opening fence is still the only pair
closer than 40 units; wide-mark pairs at 9 or more and every letter beside a
fence at 10 or more; and the 17px census. It writes the
[measurements](../fonts/exciting-lilt/drawing-review-v10.json),
[before/after proof](../fonts/exciting-lilt/drawing-review-v10.png),
[enlarged glyphs](../fonts/exciting-lilt/terminal-detail-v10.png),
[94 native 17–48px renders with the pairing](../fonts/exciting-lilt/coherence-at-size-v10.png)
and [5× views of the 17px pixels](../fonts/exciting-lilt/reading-floor-v10.png).
Validation, the contour gate, the 16-phase floors and byte-identical TTF, OTF,
WOFF2 and UFO rebuilds pass; FontBakery is unchanged at 65 PASS, three WARN
and the pinned-tool-version FAIL. The
[v9 archive](../fonts/exciting-lilt/versions/v9/README.md) holds the exact
source snapshot, a hash manifest and a tested rebuild; `review_v9.py` targets
it.

Left deliberately: `×` stays 7% larger than `+`; the brackets' arm ends stay
square; the census's `@`, `ª` and `Ţ` changes; the fractions' small `4`, whose
17px counter measures 2 px² (v9 4); and which style serves which role, which
is the owner's call (both now ship; see
[Semibold and Bold](#lilt-v10-semibold-and-bold)). These comparisons use HarfBuzz/FreeType
and the shipping rasterizer; none is a running-device screenshot. **17px
remains a display floor**, not a text-role approval. This candidate does not
select the product font or accept this Draft RFC. Owner comparison,
physical-device and native-language review, and production hinting remain
open.

### Lilt v10 Semibold and Bold

**Owner decision, 2026-09-29: keep both weights as one family.** The heavier
v10 drawing stays **Exciting Lilt Bold** (700). V9's drawing becomes
**Exciting Lilt Semibold** (600), the name Exposure Sans uses for that weight.
Both are version 0.010: the v10 family gains a second style, and no new
drawing is involved.

One source, [`build.py`](../scripts/fonts/exciting_lilt/build.py), draws both.
Each style sets its weight pass — Bold's 11 × 6 ellipse with 5 units of spacing
back, none for Semibold — and its flare growth. Every v10 redraw is chosen
through `per_style()`, so the styles differ only where the source says so. The
Semibold therefore keeps v9's `e`, `A` crossbar, `% ‰`, `@` head, `&` loop,
`© ® ™` construction, guillemet spacing, `g` tail, `ß` terminal, fence-height
parentheses, mark heights, `ą` ogonek, 651-unit figures and v9's kerning.
[`validate.py`](../scripts/fonts/exciting_lilt/validate.py) proves both halves
on every run. The Semibold UFO matches the
[v9 archive](../fonts/exciting-lilt/versions/v9/README.md) file for file: every
glyph's contours, components, anchors, advances and unicodes, and the
kerning, groups, features and lib, byte for byte. Only `fontinfo.plist`'s
names, weight class and version differ. The Bold's TTF, OTF, WOFF2 and UFO are
byte-identical to their first v10 build (`d117fba0`).

| | Semibold | Bold |
|---|---|---|
| Names | nameID 1 “Exciting Lilt Semibold”, 2 “Regular”, 16 “Exciting Lilt”, 17 “Semibold”; `usWeightClass` 600; fsSelection REGULAR | nameID 1 “Exciting Lilt”, 2 “Bold” (unchanged); 700; BOLD |
| Lowercase ink density | 0.505 (Sans 10 Semibold 0.513) | 0.572 (Sans 10 Bold 0.562) |
| `HH:MM` | 2,894 units (figures 651) | 2,954 units (figures 663) |
| 17px minimum counters `o e A B 8` (floors 8 8 4 6 6) | 24 · 10 · 7 · 13/15 · 11/17 | 20 · 10 · 6 · 12/14 · 10/15 |
| Kerning pairs | 3,467 | 3,501 |

The Semibold stays outside the four-style link. The only RIBBI member of
“Exciting Lilt” is its Bold, and the typographic family groups both. Validation,
the contour and 16-phase counter gates and byte-identical rebuilds cover both
styles. FontBakery runs them together, so its family checks see them: it
reports the same findings for each style (the pinned-tool-version FAIL and
three WARNs), and the family checks pass.

**Suggested use, a starting point for the owner's review:** Bold for 17–36px
titles and actions beside Exposure Sans Bold. Semibold for large display, such
as the lock-screen clock and big numerals, and for light-on-dark display, where
the heavier weight spreads.

Two Bold changes could serve the Semibold too, and are left for the owner
rather than applied. First, the Bold's 8-unit mark lift and raised tilde also
cleared 17px pockets that v9 already had, in `ã Õ î ĵ ŝ ũ ŷ`. Second, the
Bold's `jj` pair opens v9's 6-unit ink gap to 10. Applying either would make
the Semibold differ from v9.
