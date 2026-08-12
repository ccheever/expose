# selftest heavy-round fixture: B fails expansion (pre-existing)

**Opened:** 2026-08-12
**Area:** Typography / Exciting Stage 1
**Refs:** issues/20260812-exciting-0155-fallback-does-not-build.md, LLP 0164 risk 1

## Finding

`scripts/fonts/exciting/selftest.py` builds three full-alphabet candidates;
the `selftest-heavy-round` fixture (`stroke_width 0.20, squareness 2.4`)
fails:

```
expand.ExpansionError: glyph B stroke 2,3: invalid contour remains after offset cleanup
```

Verified pre-existing at commit `89c4f75` (clean tree, before the round-5
changes). `selftest-thin-square` (0.14/3.2) expands B fine; production knobs
(0.17/3.2) are unaffected — full builds and all hard gates pass.

B's strokes 2,3 are the bowl chain, reshaped during the per-glyph critique
loop (v3, P/R-style bar + chain); the selftest was evidently not re-run
against off-nominal knobs since. Same class as the 0.155-fallback `c`
failure: the stroke-offset self-intersection cleanup is the known-fragile
part of the pipeline (LLP 0164 risk 1) and off-nominal weights are where it
breaks.

## Why it matters

The selftest cannot run to completion, so its downstream assertions
(including the counter-gate FAIL demonstration) only run when invoked
before the candidate loop. Robustness fixtures that cannot build also mean
knob-space exploration (Stage 2/3 weights) will hit this wall.

## Fix

Diagnose B's chain offsetting at 0.20 weight (probably the same corner
budget arithmetic as `c` at 0.155 — inner offset radius going negative in
the chain weld). Either harden the cleanup for these knob ranges or shrink
the fixture's stroke_width until the full alphabet builds, recording why.
