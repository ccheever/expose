# LLP 0159: Exciting — Display Typeface

**Type:** RFC
**Status:** Draft
**Systems:** Typography, System UI
**Author:** Charlie Cheever / Claude
**Date:** 2026-08-05
**Revised:** 2026-09-14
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
  font.
- **A two-story `a`.** Chicago's most characterful lowercase letter, and at
  this weight the only way `an` and `on` stay distinct at the floor size. The
  v2 single-story `a` was `o` with a straight wall (2 of 66 pixels apart at
  17px); v13 draws a real low-bowl `a` with a lighter hood.
- **A usable size floor.** Chicago's counters close up when scaled down.
  Exciting is specified from 17px and is not to be used below it.

### What to reject

- **Nostalgia as a feature.** This is not a retro font, and it should not read as
  a costume. Someone who has never seen a Macintosh should find it simply good.
- **Pixel-font aesthetics.** No visible stair-stepping, no chunky-by-imitation
  forms, no fake bitmap texture in the outlines.
- **Any Chicago outline data.** See Legal.

### Proportions

Display faces want the opposite vertical strategy from text faces. Where
Exposure Sans lowers its x-height to 0.527 for calm (LLP 0092), Exciting runs a
**high x-height (~0.56–0.58)** with **short ascenders**, because it sets short
strings at large sizes where filling the box is the point and word-shape
legibility across paragraphs is irrelevant.

**Cap height matches Exposure Sans at 0.7275**, so the two faces can sit in the
same layout — a title in Exciting above a body in Exposure Sans — without
optical misalignment.

### Scope

Deliberately small, and this is the main lever on whether it ever ships:

- **Latin only** at launch. Uppercase, lowercase, digits, common punctuation,
  currency, arrows. Roughly 200 glyphs.
- **One weight** to start. A second, heavier weight if the first proves useful.
- **No italic.** A display face used in short strings does not need one.
- **No variable axes** initially.
- **Digits are first-class.** The lock-screen clock is the most likely home for
  this face, so tabular figures and a vertically centered colon are launch
  requirements, not refinements.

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
Its visual hypothesis is warmth through round bowls, flared uprights,
moderate stroke contrast, open counters, and flowing exits on `R/g/y`.
A two-storey `a`, distinct `I/l/1`, and open-top `4` retain ordinary reading cues.

The original coordinate source is
[`scripts/fonts/exciting_lilt/build.py`](../scripts/fonts/exciting_lilt/build.py).
It authors contours and shared construction primitives directly; no existing
font, old Exciting skeleton, traced bitmap, or third-party outline enters the
build. This independent construction is the scope of the fresh study, not a
retroactive change to LLP 0164's skeleton pipeline. It uses the repository MIT
license. The editable UFO and TTF/OTF/WOFF2 files are reproducible outputs.

The prototype has one Bold weight, 351 mapped characters, 352 glyphs, and 2,772
kerning pairs, including accent inheritance. Cap height is **716/1000**, aligned
with the current V2 counterpart rather than the older 727.5/1000 target above;
x-height is **548/1000**. Line metrics are +1000/−260, with Windows clearance
+1000/−280. The ordinary size floor stays **17px** and the rationed use-site list
above still governs. Start with native kerning and **zero tracking**; the older
Exciting's display tracking was fitted to a different spacing design.

Every digit advances 651 units, the centred colon advances 290, and all 1,440
`HH:MM` times shape to 2,894 units. Canonical Latin compositions, combining marks,
and dot removal are supported; Romanian comma accents, Latvian forms, and
Czech/Slovak side carons receive explicit drawings. Coverage remains selected
Latin, not a claim of full localization or non-Latin support.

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
changes and produces a [before/after drawing proof](../fonts/exciting-lilt/drawing-review-v2.png)
and [native 17–48px comparison](../fonts/exciting-lilt/joins-at-size-v2.png).
The latter uses the shipping rasterizer, with a separately labelled 5×
nearest-neighbour enlargement of the 17px samples. The interactive specimen
offers both Lilt revisions, Exciting v15, and the existing system counterpart.
The revision is ready for owner visual comparison; it does not select a product
font or claim that measured repairs alone settle the identity question.
