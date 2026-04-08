# LLP 0049: Hardware Plane Offload and Direct Scanout

**Type:** RFC
**Status:** Draft
**Systems:** Compositor, Graphics, Display, Power, Performance
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-08
**Related:** LLP 0007, LLP 0008, LLP 0010, LLP 0038, LLP 0042

## Summary

This RFC proposes a hardware-plane and direct-scanout strategy for Expose. The compositor should opportunistically use display-controller planes for eligible layers and bypass full GPU composition when a scene can be scanned out directly.

The primary wins are:

- lower GPU cost
- lower power use
- reduced compositor latency in fullscreen cases
- more thermal headroom for the interactions users actually feel

This RFC extracts and formalizes the plane-offload work previously noted in LLP 0038.

## Motivation

If the GPU composites every frame, even simple scenes pay unnecessary cost:

- fullscreen video burns GPU for work the display controller can already do
- static overlays consume power despite barely changing
- fullscreen apps still pay compositor overhead when they could scan out directly

That waste shows up indirectly as heat, battery drain, and reduced headroom for scroll, camera, gaming, and other hot workloads.

## Design

### Product goals

1. Offload simple layers whenever doing so is predictably correct.
2. Use direct scanout for eligible fullscreen content with no system overlays.
3. Fall back instantly and safely to GPU composition when eligibility changes.

### Plane assignment pass

After scene evaluation, the compositor should run a plane assignment pass that attempts to map eligible layers to hardware planes.

Eligibility should consider:

- rectangular bounds
- supported pixel format
- supported transform and scaling
- blending limits
- plane count limits on the device
- absence of unsupported effects such as blur or arbitrary clipping

### Direct scanout

Direct scanout is the special case where a fullscreen surface can become the primary scanout target. Typical candidates:

- fullscreen video
- immersive games
- camera preview
- reading or photo-viewing surfaces with no active overlays

The system should treat direct scanout as a reversible optimization, not a separate presentation model visible to apps.

### Policy precedence

Correct interaction behavior outranks offload and scanout savings.

Rules:

1. **System gesture preview, shell overlays, and compositor-owned transition surfaces outrank direct scanout.**
2. **Any unresolved cross-boundary gesture arena in a fullscreen surface suspends direct scanout eligibility until ownership is known.** The compositor may keep using hardware planes for non-conflicting surfaces if that does not block the preview path.
3. **Touch-down near a system-gesture edge or other shell-owned affordance is sufficient to revoke direct scanout for that interaction window.** Expose should prefer one predictable fallback to a low-latency shell over clinging to scanout too long.
4. **Once the interaction commits and overlays clear, scanout may resume if the scene is eligible again.**

This makes offload subordinate to the product-defining behavior from LLP 0008 and LLP 0033 rather than a rival policy.

### Interaction with Expose architecture

In the LLP 0008 era, plane offload is mainly about app buffers and simple system surfaces.

In the LLP 0007 end state, per-app plane assignment matters less, but planes remain valuable for:

- video surfaces
- static overlays
- direct scanout of final render outputs where possible

### Fallback policy

Plane offload should fail safely:

- if atomic commit validation fails, fall back that frame
- if a scene stops being eligible, return to normal composition without visual discontinuity
- eligibility checks must be cheap enough to run per frame
- the fallback path must be fast enough to satisfy shell-owned preview gestures and overlay activation without a visible dead frame

### Measurement

Expose should report:

- percentage of time planes are used by scene class
- percentage of time direct scanout is active
- GPU savings and thermal delta
- presentation latency delta for fullscreen cases

## Alternatives considered

### Full GPU composition all the time

Rejected. It is simpler, but it gives away power and thermal budget for no product benefit.

### Device-specific hacks without a general policy

Rejected. Some per-device tuning is inevitable, but the compositor still needs a stable general model.

### Always prefer offload even when it complicates visual effects

Rejected. Chasing plane eligibility by removing blur, rounded corners, or overlay effects would trade visible quality for invisible power savings. Correct interaction behavior and visual fidelity outrank offload gains — the compositor should only offload when it can do so without degrading the scene.

## Implementation plan

### Phase 1

- Add plane capability discovery and a conservative assignment pass.
- Support obvious wins such as fullscreen video and static overlays.

### Phase 2

- Add direct scanout for eligible fullscreen surfaces.
- Add metrics and fallback tracing.

### Phase 3

- Tune per-device capabilities and costs.
- Reconcile the policy with the LLP 0007 renderer end state.

## Open questions

1. What plane capabilities do the initial target devices actually expose through a Linux-friendly stack?
2. Which visual effects are worth preserving in GPU composition rather than chasing offload eligibility?
3. How should rounded corners and system overlays interact with direct scanout on the target hardware?
