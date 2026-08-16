# Exciting's recorded stroke_width=0.155 fallback does not build

**Opened:** 2026-08-12
**Area:** Typography / Exciting Stage 1
**Refs:** LLP 0164, `fonts/exciting/decisions.md`, issues/20260812-counter-area-floor-gate-not-enforcing.md

## Finding

`fonts/exciting/decisions.md` freezes `stroke_width = 0.17` and records `0.155`
as the fallback "if later rounds show 17px counters failing the gate."

That fallback is not currently a buildable font. A full-alphabet build at 0.155
fails during expansion:

```
expand.ExpansionError: glyph c stroke 0,1,2,3: invalid contour remains after offset cleanup
```

The `o`/`e` subset needed for the counter gate builds and passes (dark `o` =
24px², `e` = 9px², comfortably above the floor of 6), so the *gate-relevant*
measurement stands. The complete face does not.

Surfaced by the Codex session fixing the counter-gate reporting defects, which
built the fallback in order to calibrate the floor. It was out of that task's
scope and correctly reported rather than worked around.

## Why it matters

The freeze at 0.17 is defensible partly *because* a fallback was recorded. A
safety net that cannot be built is not a safety net. Right now, if 17px counters
were found wanting, the recorded remedy would not produce a font.

This compounds with the zero-margin problem: `e` measures exactly 6px² against a
floor of exactly 6. The frozen build is one pixel from needing a fallback that
does not currently exist.

## Fix

1. Reproduce the failure and diagnose `c`'s offset cleanup at 0.155. The
   stroke-expansion self-intersection cleanup is the known-fragile part of the
   pipeline (LLP 0164 risk 1), and `c` is one of the hard curves.
2. Either fix expansion so 0.155 builds, or replace the recorded fallback in
   `decisions.md` with one that does — and say which, rather than leaving a
   fallback that has never been built end to end.
3. Add a check that any value recorded as a fallback in a decision log has
   actually been built and gated at least once. A fallback recorded from a
   subset build is not validated.

## Related

The counter-area floor itself is weakly calibrated — derived from a 3px²
separation between two specimens. See the companion ticket. If the floor moves
up on better calibration, the probability of needing this fallback rises.
