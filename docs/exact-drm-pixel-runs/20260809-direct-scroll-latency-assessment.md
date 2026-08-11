# DirectScroll latency assessment (rung 5 → rung 8 bridge)

**Date:** 2026-08-09
**Context:** LLP 0157 rung 5. Image 192's attended run scrolled correctly
(offset and geometry now fixed) but presented at ~6 fps with a growing touch
backlog. This records where the ~157 ms per interaction frame goes, what is
cheaply recoverable, and what is a present-path architecture change.

## Measured decomposition

Per-move phases were instrumented in the host gate's real-producer
drag-parity path and measured on the Minisforum (x86, **debug** build — so
absolute numbers are conservative-high for compute and not phone-accurate,
but the *ratios and the structural conclusion* hold). Six-move fractional
drag:

| Phase | What it does | Time (debug/x86) |
| --- | --- | --- |
| dispatch + receive_projection | worker IPC round trip | ~7–8 ms |
| normalize_scroll_projection | parse + validate kernel scene | ~2 ms |
| stage_update | authenticated offset/geometry validation | ~0.03 ms |
| render_scene_parity | CPU raster of the 8-row list | ~12 ms |
| **host subtotal** | | **~22 ms** |
| DRM present_and_prove | **phone only, not in this measurement** | — |

The phone's end-to-end frame marker was 157–162 ms. Host compute is ~22 ms
in debug/x86 (less in release/aarch64 for the compute, though the phone CPU
is slower for the raster). The **~130 ms remainder is the DRM
`present_and_prove`**.

## Why present_and_prove is ~130 ms

The Linux DRM path (`product/backend-drm-linux-sys`) presents through a
**writeback connector** with a **crtc out-fence** and a completion timeout
(`CompletionPolicy::out_fence`). Every frame does an atomic commit that
renders the composited output into a CPU-readable writeback buffer and blocks
on the out-fence before the frame is considered proven. This is the strict
per-frame pixel-proof contract — exactly right for the discrete,
authenticated counter/haptic/Glyph commits it was built for, where one
proven frame per tap is the whole point. Applied to continuous scroll it
means every one of a stream of moves pays a full writeback-and-fence
readback.

At ~157 ms/frame the consume rate is ~6 fps while touch arrives at
~60–120 Hz, so the queue grows (the run showed `queued_remaining` 8 → 26).
Coalescing already collapses to the latest sample per projection, but cannot
help when each projection is 157 ms: the finger outruns the presenter.

## What is cheaply recoverable

- **render_scene_parity does ~3× the necessary work**: it renders the scene
  twice through `HeadlessBackend` (a determinism check) plus once through
  `WindowBackend` (a backend-parity check) on non-musl, and constructs a
  fresh backend — re-initializing the embedded Exposure Sans font — every
  call. Determinism and backend parity are per-build properties, not
  per-frame ones; proving them on the first frame and using a single reused
  render for subsequent scroll frames recovers ~⅔ of the render phase
  (~8 ms of the ~12 ms). Real, but ~8 ms against a 157 ms frame — it does not
  reach smoothness on its own, so it is deferred to land with the present
  work rather than risk an unvalidated phone-path change in the correctness
  image.

## What actually blocks smooth tracking (rung 8-adjacent)

The dominant cost is the per-frame writeback pixel-proof, which is
architectural. Reaching "the list continuously follows a held finger"
requires decoupling *presentation* from *proof*, one of:

1. **Prove-sampled presentation** — present interior scroll frames with a
   cheap atomic flip (out-fence only, no writeback readback), and take the
   full writeback pixel-proof on a sampled cadence and at gesture end. The
   authenticated Exact receipt chain still covers every accepted move; only
   the *pixel* readback is sampled.
2. **Vsync-cadenced coalescing** — drive one present per vsync from the
   latest coalesced offset, decoupled from the input event rate, so the
   presenter runs at panel cadence regardless of touch frequency.
3. **Partial/dirty-rect present** — only the list content translates; the
   composited output is a vertical shift, which a scanout-plane offset or a
   dirty-rect commit can express far more cheaply than a full recomposite +
   readback.

These change the DRM present contract and belong with rung 8 (measured
120 Hz interaction), which is explicitly the rung that owns presentation
cadence. Rung 5's correctness (input → authenticated Exact projection →
correct geometry) is now met; its *smoothness* acceptance depends on this
work.

## Recommendation

- Ship image 193 with the correctness fixes (offset + geometry). It will
  scroll *correctly* and, on small/slow finger motion, visibly follow — but
  it will still step at ~6 fps under fast motion.
- Do **not** mark rung 5 complete until an owner sees smooth tracking. That
  needs the present/proof decoupling above, tracked as the entry point to
  rung 8.
- The 157 ms figure is rung 8's starting baseline; the target is one present
  per panel refresh (8.3 ms at 120 Hz).
