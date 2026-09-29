# Exciting: prototype the bitmap strike for boot and recovery

**Status:** Open. Not started.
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
