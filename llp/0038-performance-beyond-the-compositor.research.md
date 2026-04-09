# LLP 0038: Performance Beyond the Compositor

**Type:** Research
**Status:** Draft
**Systems:** Graphics, Compositor, Runtime, Kernel, Power
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Related:** LLP 0002, LLP 0004, LLP 0007, LLP 0008, LLP 0010, LLP 0011, LLP 0017, LLP 0029, LLP 0030, LLP 0031, LLP 0032, LLP 0037

## Summary

This document is a **survey and roadmap** for performance work outside the rendering and compositing pipeline (which is covered by LLPs 0007 and 0008). Several of the areas identified here now have their own dedicated RFCs. This document's purpose is to show how they fit together, identify the two areas that don't yet have dedicated coverage (touch prediction and hardware plane offloading), and recommend an implementation order.

| Area | Dedicated LLP | Status |
|------|--------------|--------|
| Touch and gesture prediction | **This document, §1** | Needs own RFC if pursued |
| Predictive pre-rendering / app readiness | **LLP 0029** | Draft RFC |
| Hardware plane offloading / direct scanout | **This document, §2** | Needs own RFC if pursued |
| Profile-guided bytecode optimization | **LLP 0032** | Draft RFC (derived artifact cache) |
| Shader pre-compilation / pipeline caching | **LLP 0032** | Draft RFC (derived artifact cache) |
| Kernel scheduling / interaction QoS | **LLP 0030** | Draft RFC |
| Compiled reactive rendering | **LLP 0037** | Draft RFC (Exact-scoped) |
| Scene-graph-native runtime | **LLP 0031** | Draft research |

---

## 1. Touch and Gesture Prediction

This area has no dedicated RFC yet. The detail below is the current state of thinking.

### The problem

Touch digitizers on modern phones sample at 120-240Hz, but there's inherent latency in the pipeline: digitizer scan → USB/I2C transport → kernel input subsystem → userspace read → compositor processing → GPU render → display scanout. Even with a perfectly fast compositor, the user sees their touch position from 1-2 frames ago.

This is why dragging something on a phone always feels like it's chasing your finger slightly. iOS masks this well; Android less so. The technique is input prediction.

### How it works

Given the last N touch samples (positions + timestamps), extrapolate where the finger will be at the next vsync:

```
predicted_position = current_position + velocity * dt + 0.5 * acceleration * dt^2

where:
  velocity = estimated from recent samples (Kalman filter or simple regression)
  acceleration = estimated from velocity changes
  dt = time from last sample to next vsync
```

The compositor renders to the predicted position instead of the last-known position. If the prediction overshoots, the next frame corrects — at 120Hz, a single frame of overshoot is 8.3ms and visually imperceptible.

### Implementation in Expose

Since the compositor (LLP 0008) already owns gesture-driven motion, touch prediction plugs in naturally:

1. **Input service** maintains a per-pointer sample ring buffer (last 5-10 samples).
2. **Prediction module** runs a Kalman filter or quadratic regression on each pointer.
3. **At vsync**, compositor queries predicted position for each active pointer at `vsync_time + render_latency`.
4. **Compositor-native animations** (springs, gestures) use predicted position as input.
5. **Apps** receive the actual (not predicted) position for hit testing and state updates. Prediction is compositor-only.

### Subtleties

- **Lift-off prediction.** When the finger decelerates, don't overshoot past the intended stop point. Dampen prediction as velocity approaches zero.
- **Direction changes.** If the finger reverses direction, reset the predictor rather than extrapolating through the turn.
- **Pen/stylus.** Prediction is even more important for stylus (users expect ink to appear under the tip, not behind it). The prediction model should account for tilt and pressure.
- **Per-gesture tuning.** Scrolling benefits from aggressive prediction (smooth, one direction). Drag-and-drop benefits from conservative prediction (precision matters). The compositor knows which gesture type is active and can adjust.
- **Per-device tuning.** The Kalman filter parameters need tuning per device because touch digitizer latency and noise characteristics differ between the Nothing Phone and Pixel. Digitizer noise floor, sampling rate, and transport latency are hardware-specific.

### Prior art

- **Apple:** Has used touch prediction since at least iOS 9 (`UITouch.predictedTouches`). It's a significant contributor to iOS's perceived responsiveness.
- **Android:** Added `MotionPredictor` API in Android 13, primarily for stylus. Less consistently applied to general touch.
- **ChromeOS:** Uses touch prediction for scrolling.

### Expected impact

4-8ms reduction in perceived touch-to-visual latency. At 120Hz this is roughly half a frame. Combined with compositor-native motion, the result should feel like UI elements are "attached" to the finger rather than trailing it.

### Effort

Medium. The prediction math is straightforward. Integration with the compositor input path is the real work — needs to handle multi-touch, gesture recognizer interaction, and edge cases gracefully. Estimate 2-4 weeks for a solid implementation, then tuning.

### How to evaluate

This needs to be felt, not just measured. Build a prototype with a toggle: prediction on vs off. Side-by-side comparison dragging a list, moving a map, drawing with a stylus. The difference should be obvious at 60Hz and subtle but real at 120Hz.

A more rigorous test: high-speed camera (240fps+) recording the screen and the finger simultaneously. Measure the pixel distance between finger position and the rendered object position. Prediction should cut this distance roughly in half.

### Status

This section is detailed enough to serve as a draft RFC. It should be extracted into a standalone document when compositor input handling (LLP 0008) and gesture recognition (LLP 0033) are ready for integration.

---

## 2. Hardware Plane Offloading and Direct Scanout

This area has no dedicated RFC yet. The detail below is the current state of thinking.

### The problem

The compositor currently plans to render everything through the GPU: merge scene graphs, generate draw list, submit Vulkan commands, write to framebuffer, scanout. This works, but it means the GPU runs every frame even when nothing visually changed, and it uses power for compositing work that display hardware could do for free.

### What hardware planes are

Modern mobile display controllers (DPU — Display Processing Unit) have 4-8 hardware overlay planes. Each plane can:

- Display a rectangular region of a buffer at a specified position
- Apply scaling, rotation, and color space conversion in hardware
- Composite multiple planes using alpha blending — in the DPU, not the GPU

This means the DPU can composite simple scenes without the GPU doing any work at all.

### How Expose should use them

**Static system UI layers:**
- Status bar → dedicated hardware plane. It changes rarely (clock update once per minute, signal bars, battery icon). No GPU needed.
- Navigation bar → dedicated hardware plane if visible.

**Video playback:**
- Video frames are typically YUV buffers from the hardware decoder. The DPU can convert YUV→RGB and display them directly. No GPU copy, no color space conversion shader.
- For fullscreen video, this means the GPU is completely idle. Huge power savings.

**Fullscreen apps — direct scanout:**
- When a single app covers the entire screen and the compositor has no overlays (no status bar, no notification shade), the app's framebuffer can be displayed directly by the DPU — **bypassing the compositor entirely**.
- This eliminates compositor GPU cost and reduces latency (the exact saving depends on the presentation model — with double-buffered vsync it's up to one frame; with mailbox presentation it's less).
- Games, video players, camera viewfinder, and immersive reading apps all benefit.

**Split-screen / picture-in-picture:**
- Two apps visible → two hardware planes. If both apps are Wayland clients with their own buffers, the DPU composites them. GPU only runs if one of the apps has scene-graph-based rendering that needs rasterization.

### Decision logic (per frame)

```
For each frame:
  1. Compositor evaluates scene graph
  2. If scene can be satisfied by hardware planes alone:
     → Submit plane configuration to DPU (no GPU render)
  3. If some layers can be offloaded but others need GPU:
     → GPU renders complex layers, DPU composites them with simple layers
  4. If scene is too complex for planes (too many layers, unsupported blend modes):
     → Full GPU composite as today

Criteria for hardware plane eligibility:
  - Rectangular bounds (no arbitrary clip paths)
  - Simple transform (translate, scale; not arbitrary rotation on all DPUs)
  - Supported pixel format (RGBA, YUV)
  - No per-pixel effects (blur, shadow — these need GPU)
  - Total planes ≤ hardware limit (typically 4-8)
```

### Integration with the compositor

The compositor (LLP 0008) already maintains a layer tree. Plane offloading is an optimization pass over that tree:

1. After the compositor computes the final layer tree for a frame, a **plane assignment pass** checks which layers are eligible for hardware planes.
2. Eligible layers are submitted to the DPU via the DRM/KMS API (`drmModeAtomicCommit` with plane properties).
3. Remaining layers are rendered by the GPU.
4. If the atomic commit fails (DPU can't handle the configuration), fall back to full GPU composite.

This is the same strategy Android's SurfaceFlinger and Wayland compositors like wlroots use. The difference is that Expose's compositor has more information (structured scene graph vs opaque buffers) and can make better offloading decisions.

### Direct scanout details

For direct scanout (fullscreen app, no overlays), the app's buffer is set as the DPU's primary plane. Requirements:

- Buffer must be in a DPU-compatible format and tiling mode
- Buffer must be allocated with scanout-capable flags (set at buffer creation time)
- No compositor transformations needed (no rounded corners on the app surface, no system overlays)

### Phase 1 vs. unified renderer (LLP 0007)

How plane offloading works depends on which phase of the compositor architecture is active:

**Phase 1 (layer-tree compositor, LLP 0008):** Apps render to their own buffers. The compositor composites them. Plane offloading is an explicit optimization — the compositor checks whether app buffers can be assigned to DPU planes instead of being GPU-composited. Direct scanout is a special case where a fullscreen app's buffer goes straight to the primary plane. This is the standard approach used by wlroots and SurfaceFlinger.

**LLP 0007 endgame (unified renderer):** The render service produces the final framebuffer directly from merged scene graphs. The distinction between "app buffer" and "compositor buffer" dissolves — there's only the render service's output buffer. Direct scanout becomes simpler (the render service's output buffer *is* the scanout buffer), but per-layer hardware plane offloading becomes less relevant because there are no separate app buffers to offload. Video playback and system UI overlays are the remaining cases where hardware planes help, by letting the DPU composite a video layer or status bar without re-rendering the full scene.

The practical implication: invest in plane offloading for Phase 1 (where it provides the most benefit), but design the compositor's plane management so it gracefully simplifies when the unified renderer arrives.

For Wayland apps (native binaries and other non-Expo clients) that manage their own buffers, direct scanout works if the buffer meets DPU requirements regardless of which phase is active.

### Expected impact

| Scenario | GPU savings | Latency savings | Power savings |
|----------|-------------|-----------------|---------------|
| Static home screen (clock, wallpaper) | ~100% (DPU only) | Up to 1 frame | Significant |
| Fullscreen video | ~100% (DPU + hardware decoder) | Up to 1 frame | Large (GPU sleeps) |
| Fullscreen game | ~compositor cost (game still uses GPU) | Reduced | Moderate |
| Normal app use with status bar | ~status bar cost | None | Small |
| Split screen | Varies | None | Moderate |

The power savings are the main win for typical use. The latency savings matter most for immersive/fullscreen content.

### Effort

Medium. DRM/KMS plane management is well-understood (wlroots has a reference implementation). The compositor already plans to use DRM/KMS for display output. Adding plane assignment is incremental.

The tricky parts:
- **Per-device plane capabilities vary.** The Nothing Phone and Pixel 10 have different DPUs with different plane counts, format support, and scaling capabilities. Need per-device configuration.
- **Atomic commit failures.** The kernel's atomic commit API is all-or-nothing. If any part of the plane configuration fails, the entire commit fails. The compositor must have a fast fallback path.
- **Buffer allocation.** Buffers intended for direct scanout need specific allocation flags. This interacts with the scene graph renderer's buffer management.
- **Rounded corner support.** Some DPUs support per-plane alpha masks or rounded corner clipping. If the target DPUs support this, more layers can be offloaded. Requires per-device investigation during Phase 0.

Estimate: 3-5 weeks for basic plane offloading, another 2-3 weeks for direct scanout, ongoing tuning per device.

---

## 3. Cross-references to Detailed RFCs

> The additions noted below should be merged into their respective RFCs and then removed from this section.

### Predictive pre-rendering and app readiness → LLP 0029

LLP 0029 covers this comprehensively: render snapshots of the app's last UI, bounded predictive prewarming on unlock and app-switch, and atomic handoff from snapshot to live frame. It subsumes the pre-rendering section that was originally in this document.

**Addition not yet in LLP 0029:** Power-budget gating for speculative work. The power management system (LLP 0017) should gate pre-rendering based on battery state:

| Battery state | Pre-rendering policy |
|---------------|---------------------|
| Charging | Aggressive (top 3 predicted apps, transition pre-render) |
| >50% battery | Moderate (top 1 predicted app, no transition pre-render) |
| >20% battery | Conservative (pre-warm Hermes only, no render) |
| <20% battery | Disabled |
| Thermal throttling | Disabled |

### Profile-guided bytecode optimization and shader pre-compilation → LLP 0032

LLP 0032's Derived Artifact Service covers both bytecode PGO and shader pipeline caching as specific artifact types, within a broader framework that also handles image variants, font warm seeds, and native module metadata.

**Addition not yet in LLP 0032:** Memory-mapped bytecode execution. Rather than loading PGO-optimized bytecode into heap memory, `mmap()` the bytecode file directly from the content-addressed store. Pages load on demand, and the OS can evict and re-fault them under memory pressure without swap. After PGO rewriting places startup-critical functions contiguously, cold start touches minimal pages. This should be proposed as an enhancement to 0032.

### Kernel scheduling and interaction QoS → LLP 0030

LLP 0030 takes a more principled approach than the static priority assignment originally described here: it treats interactions as deadline-carrying work and propagates deadlines through input dispatch, render scheduling, Binder IPC, GPU submission, and I/O arbitration. This subsumes the SCHED_FIFO/SCHED_DEADLINE/cgroup discussion from this document.

---

## 4. How These Techniques Interact

These performance areas are not independent. The table below maps each technique to its dedicated LLP and shows how they enable or compete with each other:

| Technique | LLP | Effort | Enables |
|-----------|-----|--------|---------|
| Basic scheduling policy (SCHED_FIFO, cgroups) | 0030 (subset) | Low | Stable frame timing for everything downstream |
| Derived artifact cache (shaders, PGO, assets) | 0032 | Medium | Eliminates first-frame jank + faster cold start |
| Hardware plane offloading / direct scanout | 0038 §2 | Medium | Frees GPU budget, reduces power draw |
| Touch and gesture prediction | 0038 §1 | Medium | Immediately perceptible responsiveness improvement |
| Full interaction QoS / deadline propagation | 0030 | High | Eliminates tail-latency jank under contention |
| App readiness / predictive pre-rendering | 0029 | High | Hides cold start entirely for predicted launches |
| Compiled reactive rendering | 0037 | Very high | Reduces worst-case frame time for structurally static UI |
| Scene-graph-native runtime / feed fast paths | 0031 | Very high | Eliminates app-side bottleneck for scroll, keyboard, resume |

### Recommended implementation order

The order optimizes for effort-to-impact ratio and technical dependencies:

1. **Basic scheduling policy** (LLP 0030, subset) — SCHED_FIFO for compositor, cgroup hierarchy for foreground/background/frozen. Low effort, benefits everything downstream. Do first.
2. **Derived artifact cache** (LLP 0032) — Medium effort, eliminates shader jank and improves cold start. Foundational for app readiness.
3. **Hardware plane offloading** (this doc §2) — Medium effort, frees GPU budget and power. Enables more aggressive pre-rendering later.
4. **Touch prediction** (this doc §1) — Medium effort, immediately perceptible. Best introduced once the compositor (LLP 0008) is stable enough to integrate with.
5. **Full interaction QoS** (LLP 0030) — Propagating deadlines through Binder IPC, GPU submission, and I/O arbitration is significantly harder than basic scheduling. Build iteratively alongside other work once the basic policy is in place and you have tracing data to identify where deadline misses actually occur.
6. **App readiness / predictive pre-rendering** (LLP 0029) — High effort, but builds on 0032 (fast artifact loading) and hardware planes (freed GPU budget).
7. **Compiled reactive rendering** (LLP 0037) and **scene-graph-native runtime** (LLP 0031) — Very high effort, highest ceiling. These are the long bets that redefine the performance frontier. Start with LLP 0037's Phase 1 (analysis tool) early to collect data, but defer heavy implementation until the lower layers are solid.

### Why this order

Items 1-3 improve the platform for all apps without requiring app changes. Item 4 is system-internal (touches both the input service and compositor, but requires no app API changes). Item 5 is iterative and data-driven — you need tracing from the basic scheduling policy to know where full deadline propagation matters. Item 6 requires SDK integration (apps need to support speculative rendering). Items 7 require framework-level changes and are the riskiest. The early items also create measurement infrastructure and freed resources that make the later items more feasible and their impact easier to measure.

## Open Questions

1. **How do we measure perceived snappiness?** Frame times and latency numbers don't fully capture how a device "feels." Do we need a subjective evaluation framework alongside the golden interactions benchmark (LLP 0010)?

2. **Where do touch prediction and hardware plane offloading live long-term?** Touch prediction is self-contained enough for its own RFC (see §1 Status note). Hardware plane offloading might fold into the compositor RFC (LLP 0008) as a design subsection rather than a standalone doc.
