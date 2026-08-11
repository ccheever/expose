# LLP 0163: Decoupling Scroll Presentation From Per-Frame Pixel Proof

**Type:** Decision
**Status:** Draft
**Systems:** Graphics, Input, Product, Exact Native, Evidence
**Author:** Charlie Cheever / Claude
**Date:** 2026-08-09
**Related:** LLP 0003, LLP 0034, LLP 0138, LLP 0151, LLP 0157, docs/exact-drm-pixel-runs/20260809-direct-scroll-latency-assessment.md

## Summary

Direct-manipulation scroll (LLP 0157 rung 5) is correct — input routes to an
authenticated Exact projection with the right offset and geometry — but
presents at ~157 ms/frame (~6 fps), so a held finger drags the list in steps
instead of a glide. The measured cause is not compute: host work is ~22 ms.
The dominant ~130 ms is the DRM `present_and_prove` per-frame **writeback
pixel-proof** — an atomic commit that renders the composite into a
CPU-readable writeback buffer and blocks on the CRTC out-fence to compare it,
byte for byte, against the frame the host composed.

That per-frame pixel-proof is exactly right for the **discrete, authenticated
commits** it was built for — one tap, one haptic pulse, one Glyph pulse, each
producing one proven frame — where proving every frame is the entire point.
Applied to a **continuous 60–120 Hz stream** of scroll moves it is ruinous:
the finger outruns the presenter and the touch backlog grows.

This Decision separates two things that the tap path conflates and that scroll
must keep separate:

- **Authenticity of each move** — that an accepted scroll offset came from a
  genuine routed input through the Exact receipt chain. This stays per-move,
  unchanged.
- **Pixel fidelity of the scanned-out frame** — that the bytes on the panel
  equal the bytes the host composed. For scroll this becomes **sampled**, not
  per-frame.

## The decision

Introduce a **proof cadence** on the DRM present path. A present is one of:

- **Full** — atomic flip + writeback readback + SHA compare + capture write.
  This is today's `present_and_prove` behaviour, unchanged. **Every**
  tap/counter/haptic/Glyph frame, and the scroll gesture's first and last
  frame, use Full.
- **Flip-only (sampled-out)** — atomic flip to the real scanout plane with
  out-fence completion, emitting the same `atomic_submit=accepted
  completion=out-fence` evidence, but **skipping** the writeback readback and
  byte compare. Interior scroll moves use this.

The scroll gesture's cadence policy is: **Full on the first move, Full on the
last move (the release/Up), Full every Nth interior move (N configurable), and
Flip-only otherwise.** Proof coverage is emitted as markers (`proof=full` /
`proof=flip-only-sampled`) and a per-gesture summary, so a run is auditable —
sampling is visible, never hidden.

### Why this is the right proof story for scroll, not a weakening

The writeback pixel-proof answers "did the scanout hardware faithfully present
the composed bytes?" That is a property of the **display path**, not of any one
scroll offset. It does not drift within a gesture: the same plane, format,
letterbox, and scale are used for every interior frame; only the source
offset changes. Proving it on the first frame, the last frame, and a sampled
interior cadence establishes that the path is faithful across the gesture's
full range of offsets without paying the readback 60–120 times a second.

Meanwhile **every accepted move still carries its full authenticated Exact
receipt** (`ScrollAdapter::stage_update`/`publish`, the receipt/replay chain in
`product/exact-adapter/src/scroll.rs`) — that is untouched. A flip-only frame
is still a genuine, authenticated projection presented to the real panel; it
simply defers the pixel-level readback to the sampled cadence.

Contrast with the tap path, which keeps Full every frame: a tap's whole value
is one proven frame, there is no continuous stream to outrun, and the ~130 ms
is invisible against human tap cadence. Nothing about the tap/haptic/Glyph
guarantee changes — see the byte-identical acceptance tests.

## What this Decision does not do

- It does not touch the Exact receipt/replay authenticity chain. Every move is
  as authenticated as before.
- It does not change the tap/counter/haptic/Glyph present path — those remain
  Full per-frame and byte-identical where tests pin them.
- It does not, by itself, reach 120 Hz. Removing the ~130 ms readback lifts the
  ceiling from the writeback cost to the compute cost (~22 ms host, less with
  the render win below); reaching a measured 8.3 ms/frame (120 Hz) may still
  need the render optimisation, a release/aarch64 build, and possibly a
  dirty-rect / plane-offset present (a scanout-plane vertical shift instead of a
  full recomposite). Those are follow-ons, tracked in the assessment doc, not
  resolved here.
- It does not decide the eventual 2D/GPU API (LLP 0003) or fling physics
  (LLP 0034).

## Rejected / deferred alternatives

- **Vsync-cadenced coalescing** (one present per refresh, decoupled from input
  rate) — complementary and worth adding, but it is a scheduler change on top
  of this; prove-sampled is the smaller, lower-risk first step and is what
  actually removes the 130 ms.
- **Dirty-rect / plane-offset scroll** (express the vertical shift as a plane
  offset) — the largest win and the likely 120 Hz enabler, but it is a real
  DRM present-contract change that needs the phone to validate; deferred as the
  named follow-on once prove-sampled lands and is measured on hardware.

## The cheap render win (lands with this)

`render_scene_parity` runs the scene through `HeadlessBackend` twice (a
determinism check) plus once through `WindowBackend` (a backend-parity check)
and re-initialises the embedded Exposure Sans font on every call. Those are
per-build properties, not per-frame ones. Scroll interior frames use a single
lean render (font init hoisted, parity/determinism proven once on the first
frame), recovering ~⅔ of the ~12 ms render phase. The tap path keeps the full
parity render.

## On-phone validation plan

Prove-sampled and the render win are host-implementable and host-testable for
**correctness and call-path**, but the ~130 ms → cheap win only manifests on
real DRM hardware (the host has no writeback connector). The attended/credited
on-phone run completes rung 8 only against these markers:

1. `scroll=frame-latency ms=` per move, and `scroll=latency-summary frames=…
   mean_ms=… measured_hz=…` — the measured presentation rate, which must reach
   the target cadence (60 Hz first; 120 Hz is the rung target). A mode label
   (the 120.3 Hz timing generator) is **not** proof of presentation rate; frame
   timestamps are.
2. A per-gesture `proof=full` / `proof=flip-only-sampled` split and count, so
   proof coverage is explicit and auditable.
3. Dropped/repeated-frame accounting from the frame timestamps, so a "smooth"
   claim is backed by the cadence actually holding under fast motion, not just
   a mean.
4. The Full sampled frames' writeback comparisons all pass across the gesture's
   offset range — the fidelity evidence that sampling is safe on this panel.

Completion still requires the owner to see the list track a finger smoothly;
these markers are the machine half that the physical observation confirms.

## Status

`Draft`. The prove-sampled present cadence and the render win are implemented
host-side with tests under this number; the measured-cadence acceptance and the
120 Hz follow-ons await the on-phone run and are recorded above.
