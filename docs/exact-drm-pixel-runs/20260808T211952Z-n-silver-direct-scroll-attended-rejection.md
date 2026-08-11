# N-SILVER attended DirectScroll rejection: f32/f64 offset divergence

**Run:** 2026-08-08T21:19:52Z

**Device:** N-SILVER, serial `00339362A000940`

**Image:** `bootimg-exactphone-n-silver-scroll-from-acm163-188`, SHA-256
`6507b0e8...` (the zero-input-validated artifact)

**Evidence directory:**
`ccheever@100.126.225.7:/home/ccheever/n-silver-scroll-188/runs/20260808T211952Z`

## Outcome

The attended session failed one Moved event deep, fail-closed and honest:
the owner's Down was accepted (`scroll=accepted phase=down host_sequence=1
offset=48.000`, frame scroll-1 committed), and the first genuine Moved
(`logical_y` 93.333 → 92.333) was rejected with
`error=direct-scroll_update_stage_failed:_invalid-protocol-history`. The
session tore down under the owner's finger; the phone returned to stock
cleanly. Rung 5 remains incomplete.

## Root cause

An arithmetic-domain divergence, not a direction or protocol bug. The Exact
producer computes the next offset in **f64**
(`offset + y - previous_y`, clamped), where the two f64-widened 1/3-pixel
coordinates cancel exactly: `48.0 + (92.333336 - 93.333336) = 47.0`. The
adapter mirrored the same formula in **f32** with left-associative
evaluation (`(48.0 + 92.333336) - 93.333336 ≈ 47.000004`), and its
acceptance tolerance was `f32::EPSILON` (≈1.2e-7) — smaller than the f32
rounding error. Integer-coordinate host tests could never expose this; the
phone's 3x scale produces fractional thirds on nearly every touch.

## Fix and enforcement

- The offset function has one source of truth: the producer's f64
  arithmetic. The adapter mirrors it bit-exactly (same type, same operation
  order), tracks producer state internally, and validates in the padding
  domain — the raw f64 `paddingTop` on the wire must equal
  `16.0 + expected_offset`, the producer's own serialization operation —
  with strict equality, no tolerance.
- A real-producer drag-parity self-check now runs in the host gate's
  `--self-checks`: Down/Moved/Up through the actual external worker at the
  failing fractional coordinates plus both clamp bounds. It closes the
  validation gap that let a zero-input run pass a broken drag protocol.
- A unit regression pins the fractional-thirds case in the adapter suite.

## Frame-latency note (rung-8 starting point)

The one committed interaction frame took 157 ms end-to-end
(dispatch → producer → normalize → stage → DRM commit with out-fence), in
line with the 157–159 ms per-commit figures across this lineage's runs.
Not a rung-5 blocker — no cadence is claimed yet — but this is the
measured baseline rung 8 starts from.

## Claim boundary

Stage0 noncredit, module-archive mismatch acknowledged, unchanged from the
image-188 prep doc. The successor image carrying the fix rebuilds from
reconciled main per that doc's rebase note.
