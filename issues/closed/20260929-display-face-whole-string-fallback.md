# Display face: whole-string fallback needs a text role in the scene

**Status:** Closed 2026-09-29. Option (a) is implemented; selecting a display face stays with LLP 0159.
**Date:** 2026-09-29
**Systems:** Typography, Scene, Compositor
**Related:** LLP 0006 (§ Font loading and fallback, item 5), LLP 0159 (§ Coverage and whole-string fallback), LLP 0092, LLP 0158

## Finding

The policy is written down, but no code path exists where the product could
apply it. LLP 0159 and LLP 0006 say that a display string is set in the
display face only when that face covers every character in it. Otherwise the
whole string is set in Exposure Sans at a heavier weight. Per-glyph fallback
would switch faces mid-word: Vietnamese "Chào mừng" has `à` in Lilt but not `ừ`.

The product has no display face and no way to ask for one:

- `product/backend-headless/src/exposure_sans.rs` embeds one face,
  `VARIABLE_BYTES`, which is V2's `ExposureSansVariable.ttf`.
  `FontFaces::run(font_size, font_weight)` selects only by size and weight.
  The `font-harness` study faces are also chosen by weight alone.
- `product/scene/src/lib.rs`: `Content::StyledGlyphBlocks { text, color,
  font_size, font_weight }` carries no family or role. A producer cannot say
  "this is an alert title". The renderer therefore has nowhere to decide per
  string.

So building "whole-string fallback" means three pieces of work. Only the last
one is the fallback itself.

## Proposed shape

1. **Scene.** Add a role to styled text, for example `role: TextRole` with
   `Text` (the default) and `Display`. This changes the transaction format:
   either bump `TRANSACTION_FORMAT_VERSION`, or default the field so existing
   fixtures and their golden hashes stay valid. Producers in
   `product/exact-adapter` and `product/backend-window` keep `Text` unless a
   use site in LLP 0159's rationed list asks for `Display`.
2. **Backend.** Give `FontFaces` an optional display face. Build its coverage
   set from the cmap once, at load. For a `Display` run:
   - if every character of the NFC-normalized string is covered, including
     spaces and punctuation, shape it in the display face;
   - otherwise shape the whole string in Exposure Sans at a heavier weight.
     LLP 0006 does not fix the number. One candidate is `max(weight + 200, 700)`,
     clamped to the face's axis.

   Decide once per string, never per glyph. With no display face embedded,
   every `Display` string takes the Sans path. That is LLP 0006's specified
   behaviour "until Exciting exists".
3. **Tests.** Cover four cases:
   - "Welcome back" in the display face;
   - "Chào mừng": the whole string in Sans, and no display glyph is emitted;
   - a Greek or Cyrillic alert: the whole string in Sans;
   - figures and punctuation: a clock such as "10:08" stays in one face.

## Owner decision needed

Embedding a display face in the product amounts to selecting one. Exciting
and Lilt are both Draft (LLP 0159), and no display face has been chosen. The
options:

- **(a) Plumbing only.** Add the role and the per-string decision with no
  display face embedded. Every display string renders in heavier Sans, as
  LLP 0006 specifies today. When a face is chosen, embedding it is one
  change.
- **(b) Evaluation face.** As (a), plus a candidate display face (Lilt v10 or
  Exciting v17) loadable behind the `font-harness` feature or an environment
  variable. That allows judging it on device without shipping it.
- **(c) Wait** until LLP 0159 selects a face.

Recommendation: (a) now, with (b) if an on-device display review is wanted.
Either touches shared scene types, so it should land in coordination with the
lanes that own `product/scene` fixtures.

## Resolution

The owner chose (a), plumbing only.

- `product/scene` has `TextRole { Text, Display }` (default `Text`) as a new
  `role` field on `Content::StyledGlyphBlocks`. Every producer passes `Text`,
  so fixture pixels and golden hashes are unchanged.
- `FontFaces::run_for(role, text, size, weight)` in
  `product/backend-headless/src/exposure_sans.rs` makes the per-string
  decision:
  - shape the string with the display face nearest the requested weight, and
    use that face only if no glyph is missing;
  - otherwise set the whole string in Exposure Sans at the requested weight,
    but never below 600.
  
  The product still embeds no display face, so every display string renders
  in Sans Semibold or Bold.
- Tests:
  - display with no face embedded renders pixel-identical to Sans Semibold;
  - Lilt sets "Storage almost full", "10:08" and a decomposed "Crème";
  - "Chào mừng trở lại", Greek and "STRAẞE" fall back whole to Sans;
  - the nearest display weight is chosen;
  - the fixture renderer ignores the role.
- LLP 0006 § Font loading and fallback, item 5, records the mechanism.

Still open, outside this ticket:

- Choosing and embedding a display face (LLP 0159). Embedding it is then a
  `display` entry in `FontFaces::new`.
- Marking use sites as `Display` once they exist in the product slice: alerts,
  boot and recovery, onboarding, the lock-screen clock, and a dialog's primary
  action.
