# Exciting: prototype the bitmap strike for boot and recovery

**Status:** Closed 2026-09-29. Prototyped; residue moved to the designer checkpoint.
**Date:** 2026-09-29
**Systems:** Typography, Boot, Recovery
**Related:** LLP 0159 (§ The bitmap strike, § Where it is used), LLP 0164, LLP 0006

## Finding

LLP 0159 lists boot, recovery and bootloader screens among Exciting's use sites
and proposes an embedded bitmap strike (`EBDT`/`EBLC`) at one or two exact
pixel sizes, hand-tuned on the grid, for exactly those screens. The brief calls
it the one faithful homage to Chicago. It is also the practical path: boot and
recovery run before the shaping and antialiasing text stack exists, and a
fixed-size bitmap is the simplest renderer there is.

Eighteen outline versions have shipped and the strike has not been started.
The v18 review (fonts/exciting/decisions.md, 2026-09-29) found the outlines
ready to sample: capitals now have their own spacing and word space, which
matters most in the all-caps vocabulary of boot screens.

## Proposed shape

1. Choose the sizes from the boot and recovery layouts at their real device
   scale (a title size and a body size).
2. Hand-tune a strike for the characters those screens use (A–Z, 0–9 and
   the boot punctuation), starting from the v18 outlines rasterized and
   corrected on the grid, not from any Chicago data (LLP 0159 § Legal).
3. Decide the runtime path: `EBDT/EBLC` in the font for the product renderer,
   or a standalone bitmap table for the bootloader, which has no font stack.
4. Proof both beside the outline rendering at the same size.

## Out of scope

The outline font's drawing and spacing; the product display role
(issues/20260929-display-face-whole-string-fallback.md).

## Resolution (2026-09-29)

Built the same day the ticket was opened, at the owner's request ("I'd like to
see how it looks pixelated"). Against the proposed shape:

1. **Sizes:** 12, 18 and 24 ppem (stems 2/3/4 px). Three rather than two, because
   at four device pixels per strike pixel on the 1260-wide Nothing panel they
   give a title (96 px em), a body (72) and a caption (48). Confirming them
   against the real boot and recovery layouts is left to that work.
2. **Hand-tuned strike:** drawn on the grid from the v18 skeletons by
   `scripts/fonts/exciting/strike.py` (a pixel pen, not thresholded outlines),
   with 38/19/15 glyphs redrawn by hand as text art in
   `fonts/exciting/strike/overrides-{ppem}.txt`. Coverage is printable ASCII,
   the boot punctuation and every default-`calt` alternate (120 glyphs per
   strike). No Chicago data was consulted.
3. **Runtime path:** both. `handoff/strike/Exciting-Black-v18-bitmap.ttf` embeds
   the strikes as `EBDT`/`EBLC` for a FreeType renderer (verified: 342 bitmaps
   served exactly, outlines at other sizes, outline tables byte-identical);
   `strike-{ppem}.json` and `strike-atlas-{ppem}.png/.json` serve a bootloader
   with no font stack.
4. **Proofs:** phone screens at 1260 × 2800, the strike beside the antialiased
   outline and a naive upscale, 4× lines, magnified grids and a native-size
   strip, in `handoff/strike/strike-proof.html`.

Record: LLP 0164 § V18 bitmap strike prototype, LLP 0159 § The bitmap strike,
`fonts/exciting/decisions.md` (v18 bitmap strike), SPEC.md §17.

**Residue** (not tracked here): an owner or designer pass over the three grids
(`K k y @` at 18 and 24 could be tighter) — added to
`issues/20260929-exciting-designer-finish.md`; the final sizes and the renderer
integration belong to the boot and recovery work.
