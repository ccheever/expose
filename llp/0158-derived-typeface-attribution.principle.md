# LLP 0158: Derived Typeface Attribution

**Type:** Principle
**Status:** Active
**Systems:** Typography, Legal, Build Tooling, System UI
**Author:** Charlie Cheever / Claude
**Date:** 2026-08-05
**Revised:** 2026-09-14
**Related:** LLP 0092, LLP 0093, LLP 0094, LLP 0096, LLP 0159, LLP 0160

## The principle

**The Inter-derived Exposure Sans versions are Inter.** V1–V4 and A1–A3
are modified versions of Inter, created by Rasmus
Andersson and The Inter Project Authors, copyright (c) 2016, released under the
SIL Open Font License 1.1. Every surface that names one of these derivative
versions must say so.

This is not a footnote we satisfy once in a license file. Someone gave away
years of skilled work under a license that asked for almost nothing in return.
The one thing it asks for is credit. We give it prominently, everywhere, in
language a person actually reads — not only in the machine-readable field that
technically discharges the obligation.

The same rule binds every future Expose typeface that derives from someone
else's work, whatever the license permits.

**Original-drawing scope, 2026-09-14:** the owner's request for
**Exposure Sans Original** (LLP 0092#original-drawing-study) creates a separate
family with no upstream font input. It must describe its actual provenance,
and must not falsely credit Inter as an outline source. The original family
does not remove or dilute attribution on the existing derivatives. Any
comparison that includes a derivative still credits that derivative here.

## Why this document exists

An earlier revision of `scripts/fonts/build_exposure_sans.py` ran a blanket
`"Inter"` → `"Exposure Sans"` replacement across the entire name table. It
rewrote the copyright notice from

> Copyright (c) 2016 The Inter Project Authors (https://github.com/rsms/inter)

to

> Copyright 2016 The upstream font authors and Expose contributors

and replaced the upstream trademark acknowledgment with a sentence about
Expose. The build's validation step then *checked that no string containing
"Inter" survived* and reported success when none did.

Every built face carried that. So did the two static instances embedded in the
stage0 payload — the artifact that actually ships. This was a plain violation of
OFL 1.1 section 1, which requires the original copyright notice to travel with
every derivative, and it read as an attempt to obscure where the work came from.

Nobody decided to do this. It fell out of a rename script that was written to
solve a different problem and was never given the distinction below. The point
of writing it down as a principle is that the next person doing font work
inherits the distinction instead of rediscovering it.

## The distinction that got lost

Font name records divide into two classes governed by **opposite** rules.
Conflating them is what caused the defect, and it is the thing to hold onto:

**Identity records** — nameIDs 1, 2, 3, 4, 6, 16, 17, 18, 20–22, 25.
These name *this* font to font-matching systems. They must **not** say "Inter".
A modified font that keeps the upstream family name misreports itself: it will
be substituted for real Inter, cached under Inter's name, and blamed for
Inter's rendering. Renaming is confusion avoidance and a courtesy to upstream.
It is **not** permission to remove credit.

**Attribution records** — nameIDs 0 (copyright), 7 (trademark), 8
(manufacturer), 9 (designer), 10 (description), 11 (vendor URL), 13 (license),
14 (license URL).
These credit the people whose work this is. They must **say** "Inter". They are
never string-replaced, never templated over, never "cleaned up".

Inter declares no Reserved Font Name, so the rename was our choice rather than a
license requirement. Retaining the copyright notice was never optional.

## Required surfaces

Attribution appears in all of these. This list is the checklist:

1. **Font name table** — nameIDs 0, 10, and 13 must each contain the string
   "Inter" and name The Inter Project Authors. Canonical strings live in
   `ATTRIBUTION_STRINGS` in `scripts/fonts/build_exposure_sans.py`.
2. **Bundled license** — `OFL.txt`, carrying the upstream copyright line
   verbatim, ships in every directory that contains a font binary, and in every
   package, image, or payload that embeds one.
3. **Font directory READMEs** — `fonts/exposure-sans/README.md` and
   `product/backend-headless/fonts/README.md` lead with the derivation, before
   any Expose-specific detail.
4. **Every LLP that names Inter-derived Exposure Sans** — on first mention, in prose, not only
   in a Related header.
5. **The OS itself** — Settings → About → Legal Notices lists Inter with its
   copyright line and the full OFL text. A user who wants to know what their
   phone is made of can find it without leaving the device.
6. **Specimen pages and any published material** — `fonts/exposure-sans/specimens/`,
   documentation sites, marketing copy, launch posts, screenshots with captions.
   If we show off the typeface anywhere, we say where it came from in the same
   breath.
7. **Code that embeds a face** — the `include_bytes!` call sites in
   `product/backend-headless/src/exposure_sans.rs` carry an `@ref` to this
   document.

## Forbidden

- Rewriting, abridging, or genericizing an upstream copyright notice. "The
  upstream font authors" is not attribution; it is the absence of attribution
  wearing its clothes.
- Removing the upstream trademark acknowledgment.
- Any phrasing that implies Expose designed the underlying letterforms. We
  changed proportions, apertures, spacing, and default character variants. The
  design is Inter's.
- Claiming or implying endorsement. The Inter Project Authors have not reviewed
  or approved this modification, and nameIDs 7 and 10 say so explicitly.
- Shipping a font binary anywhere the license text does not also reach.

## Enforcement

Prose obligations decay. This one is checked:

- `name_table_report()` in `scripts/fonts/build_exposure_sans.py` asserts both
  halves of the rule — that nameIDs 0, 10, and 13 credit Inter, and that no
  identity record leaks the upstream name — for **every** built face, variable
  and static.
- `build_all()` raises `SystemExit` when any face fails. The build produces no
  shippable output without correct attribution.
- The build copies `vendor/inter/LICENSE.txt` to `fonts/exposure-sans/build/OFL.txt`
  on every run, so the license cannot drift away from the binaries.
- CI runs the font build, so a regression fails the pipeline rather than
  shipping quietly.

When Exposure Serif (LLP 0094) and Exposure Mono (LLP 0093) reach a build, they
get the equivalent gate before they get a release. A derived face without an
attribution check is not ready to ship.

## Scope beyond Inter

- **Exposure Mono** (LLP 0093) — credits every upstream it derives from, on the
same terms.
- **Exposure Serif** (LLP 0094) — a modified version of Source Serif 4 (Adobe,
  OFL 1.1), credited on exactly the terms Inter is credited here, with the same
  build gate. Charter is a design *target* and contributes no outline data; it
  is named as inspiration, which is the lesser claim. Should Charter's outlines
  ever be sampled — its license permits it — it moves to the derivation column
  and gets full credit.
- **Exciting** (LLP 0159) — an original drawing inspired by Chicago, deliberately
  built from no one else's outlines. It carries no derivation claim, and it must
  not acquire one by accident: no tracing, no cloned source, no "temporary"
  starting point that never gets replaced. Inspiration is credited as
  inspiration, which is a different and lesser claim than derivation, and the
  document says which one applies.

## Decision

Inter attribution is a correctness property of the Inter-derived Exposure Sans build, enforced
by the build itself and by this checklist. Any change that weakens it is a bug
of the same severity as a rendering regression, and is reverted on the same
terms.
