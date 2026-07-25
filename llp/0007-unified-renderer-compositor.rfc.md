# LLP 0007: Unified Renderer + Compositor Pipeline

**Type:** RFC
**Status:** Draft
**Systems:** Graphics, Compositor
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Revised:** 2026-07-25 (direction reconciliation; original research retained)
**Related:** LLP 0002, LLP 0003, LLP 0004, LLP 0141, LLP 0144

## Summary

This RFC explores what a unified renderer + compositor would look like for Expose — a single GPU pipeline that renders app content and composites the final frame in one pass, rather than the traditional two-pass approach (apps render to buffers, compositor composites buffers). We analyze the concrete performance wins, the engineering cost, and a path to get there incrementally.

This is a **research-track** RFC, not the default v1 plan. Expose's chosen v1 contract is LLP 0008's layer/surface compositor model. Work under this RFC should proceed only if benchmark data later shows that compositor-native motion plus the normal app-side renderer still leaves a large, user-visible gap.

> **2026-07-25 direction note:** LLP 0141 supersedes this RFC's April
> framework assumptions. Exact is Expose's primary application framework and
> runtime, not a Yoga-style layout component. References below to Expo,
> React Native, or Fabric as the default producer are retained as historical
> design examples and apply only to a release that elects and claims the
> conditional Expo compatibility tier. This Draft does not make the unified
> renderer operative, and it does not select the Exact Native system-UI,
> containment, recovery, or motion proposals that remain non-operative in
> Draft LLP 0144.

## Motivation

### The two-pass problem

In a traditional graphics stack (Android, desktop Linux, even iOS to some degree), rendering happens in two passes:

**Pass 1 — App rendering.** Each app renders its own content into a GPU buffer (texture/framebuffer). The app's renderer (Skia, in our case) draws views, text, images, shadows into this buffer. The app doesn't know about other apps or system UI.

**Pass 2 — Compositing.** The compositor takes the rendered buffers from all visible apps plus system UI (status bar, navigation bar, notification shade) and composites them into the final frame that goes to the display. This is typically a second GPU submission: sample each app's buffer as a texture, apply transforms and alpha, output to the display framebuffer.

This two-pass approach exists because apps and the compositor are separate processes with separate security contexts. It's the right design for a desktop where untrusted apps from many vendors share a screen. But it has concrete costs.

### What the two-pass approach costs

#### 1. Memory bandwidth

Every pixel rendered by an app is written to a GPU buffer (pass 1), then read back during compositing (pass 2). On a 1080x2400 display at 120Hz, that's:

```
Per frame:  1080 × 2400 × 4 bytes (RGBA) = ~10 MB written + ~10 MB read = ~20 MB
Per second: 20 MB × 120 fps = ~2.4 GB/s of memory bandwidth just for the buffer round-trip
```

On a mobile SoC where the GPU shares memory bandwidth with the CPU and the display controller, 2.4 GB/s is significant. Mobile GPUs are bandwidth-constrained — every GB/s spent on buffer copies is bandwidth not available for actual rendering.

With multiple visible apps (split-screen, picture-in-picture, notification overlays), multiply accordingly.

#### 2. GPU memory

Each visible app needs at least one full-resolution GPU buffer (often two for double-buffering):

```
Per app:    1080 × 2400 × 4 bytes × 2 buffers = ~20 MB
5 visible surfaces (app + status bar + nav bar + notification + keyboard): ~100 MB
```

100 MB of GPU memory dedicated to intermediate buffers that exist only because the renderer and compositor are separate.

#### 3. Latency

The two-pass approach adds latency to the touch → pixel path:

```
Traditional:
  Touch event → App processes input → App renders frame (pass 1) → Buffer handoff → Compositor composites (pass 2) → Display

Unified:
  Touch event → App processes input → Single render pass (app content + system UI) → Display
```

The buffer handoff and second GPU submission add time. On Android, this is mitigated by hardware overlays (the display controller composites some layers directly), but the general case still requires GPU compositing.

Conservative estimate: **1-3ms of additional latency per frame** from the extra GPU submission, buffer synchronization, and compositor scheduling. At 120Hz (8.3ms frame budget), that's 12-36% of the frame budget consumed by architectural overhead.

#### 4. Animation discontinuity

When the compositor animates an app's buffer (e.g., during an app transition), it's animating a *snapshot*. The app rendered its content at one point in time; the compositor moves that snapshot around. If the animation needs the app's content to update during the transition (e.g., an interactive dismiss gesture), the app must keep rendering new frames in sync with the compositor's animation — which requires tight coordination across the process boundary.

iOS handles this well because Core Animation manages both the app's layer tree and the compositing in a unified render server. Android handles it less well, which is why Android app transitions sometimes feel less fluid.

#### 5. Overdraw

In the two-pass approach, the compositor doesn't know what's inside each app's buffer. If app content is partially transparent, the compositor must composite the full buffer — even for regions where the app drew nothing. A unified pipeline can skip drawing for regions that are occluded or empty, because it has visibility into the entire scene graph.

### What iOS actually does

iOS's approach is the closest production system to what we're proposing:

1. **Apps submit a layer tree, not a rendered buffer.** When an app calls `setNeedsDisplay`, it doesn't render pixels — it marks layers as dirty in a tree managed by Core Animation.

2. **The render server composites the layer tree.** A separate process (the "render server" / backboardd) takes the layer trees from all apps and the system UI, merges them into a single scene graph, and renders everything in one pass (or a minimal number of passes).

3. **Animations happen in the render server.** When you animate a view's position, opacity, or transform, the animation runs in the render server — the app process isn't involved per-frame. This is why iOS animations stay smooth even when the app's main thread is blocked.

4. **The app only re-renders when content changes.** If a view is being animated but its content hasn't changed, the layer's cached texture is reused. The render server handles the transform/opacity animation without the app doing any work.

This architecture is a major reason iOS feels smoother than Android. The render server has complete knowledge of the entire screen's content and can make globally optimal rendering decisions.

### What Expose can do better than iOS

iOS's render server still operates on layers (cached textures). When a layer's content needs to update, the app re-renders it and uploads a new texture. Expose could go further:

1. **Scene graph, not textures.** Instead of apps submitting rendered textures (layers), apps submit scene graph nodes (rectangles, text runs, images with transforms). The unified renderer rasterizes everything from the scene graph directly — no intermediate textures at all for the common case.

2. **GPU-compute rendering.** Using Vello's approach, the entire screen (all apps + system UI) could be rendered in a single GPU compute dispatch. The compute shader walks the merged scene graph and outputs pixels directly to the display framebuffer. Zero intermediate buffers.

3. **Primary-framework integration.** The current primary opportunity is an
   Exact producer and renderer host designed around Exact's kernel protocol.
   A direct React Native/Fabric bridge remains a possible optimization only
   for a release that activates the conditional Expo compatibility tier.

### Current project stance

Expose should not treat this RFC as an assumed destination. The current direction is:

- ship LLP 0008's layer/surface transaction model first
- benchmark it using LLP 0010 and the app/runtime investigations in LLP 0031 and LLP 0038
- only invest in a unified renderer if those measurements show that renderer/compositor architecture, rather than app-side commit/layout/text/image work, is the limiting factor

## Design

### Architecture

```
Historical April producer sketch (conditional Expo tier):

┌──────────────────────────────────────────────────────┐
│             Expose App (Expo; conditional tier)       │
│                                                      │
│  React component tree                                │
│       ↓ (reconciliation)                             │
│  Fabric shadow tree                                  │
│       ↓ (layout via Yoga)                            │
│  Positioned view tree                                │
│       ↓ (submitted to render service)                │
├──────────────────────────────────────────────────────┤
│                 Render Service                        │
│                                                      │
│  App scene graphs + System UI scene graph            │
│       ↓ (merge into unified scene graph)             │
│  Global scene graph (entire screen)                  │
│       ↓ (occlusion culling, dirty region tracking)   │
│  Optimized draw list                                 │
│       ↓ (GPU submission)                             │
│  Single Vulkan render/compute pass                   │
│       ↓                                              │
│  Display framebuffer → Screen                        │
└──────────────────────────────────────────────────────┘
```

### The render service

A system service (separate process with elevated GPU access) that owns the display and the GPU pipeline. All visible content on screen is rendered by this one service.

**Inputs:**
- Scene graph fragments from the primary Exact renderer-host path
- Scene graph fragments from a conditional Expo host only when that
  compatibility tier is active
- System UI scene graph (status bar, nav bar, notification shade, keyboard)
- Buffer references from clients outside the direct scene-graph path — these
  take the traditional texture-compositing path

**Processing:**
1. Merge all scene graph fragments into one global scene graph
2. Run occlusion culling — determine which regions are fully covered and skip rendering them
3. Track dirty regions — only re-render parts of the screen that changed
4. Generate an optimized draw list
5. Submit a single Vulkan command buffer

**Output:**
- Pixels in the display framebuffer, ready for scanout

### Scene graph protocol

The interface between apps and the render service. Apps submit scene graph updates, not rendered frames.

```
Scene graph node types:
  - SolidRect { bounds, corner_radius, color }
  - Image { bounds, texture_id, sampling }
  - TextRun { origin, glyph_ids[], positions[], font, color }
  - Shadow { bounds, radius, color, offset }
  - Blur { bounds, radius, source_region }
  - Clip { bounds, corner_radius, children[] }
  - Transform { matrix, children[] }
  - Opacity { value, children[] }
```

The April sketch was deliberately close to what React Native's Fabric
renderer produces internally. A current prototype must first map the
supported Exact renderer-host boundary; Fabric similarity matters only to a
conditional compatibility host. In either case, the proposed scene graph is
not an arbitrary 2D canvas — it is a structured description of UI elements.
This constraint enables optimizations that a general-purpose renderer cannot:

- **Rounded rectangles** are a single node, not a complex path. The renderer can use a specialized fast path (SDF-based or hard-coded shader).
- **Shadows** are declared, not computed. The renderer can choose the optimal shadow technique (Gaussian blur, pre-baked, SDF) per frame budget.
- **Text** is pre-shaped glyph runs, not strings. The renderer just rasterizes and positions glyphs from a cached atlas.

### Animation in the render service

Like iOS's Core Animation, animations run in the render service, not in the app:

```
App:        "animate this view's opacity from 1.0 to 0.0 over 300ms, ease-out"
             ↓ (one-time message to render service)
Render:     Interpolates opacity on every frame for 300ms
             (app process not involved per-frame)
```

This means:
- **Animations stay smooth even if the app's JS thread is busy.** The render service drives the animation independently.
- **Gesture-driven animations are low-latency.** A swipe-to-dismiss gesture can be driven by the render service at compositor frame rate, with the app's scene graph updating only when needed (e.g., loading new content during a scroll).
- **Interruptible animations are trivial.** The render service owns the animation state and can respond to touch input immediately.

### Handling clients outside the direct scene-graph path

Not every client would submit the proposed scene graph directly. The render
service handles other content via the traditional texture path:

- **Buffer clients (Wayland clients, native binaries, and a conditional
  compatibility host):** Render to their own buffer, produce a GPU texture,
  and let the compositor sample it as a single textured quad in the unified
  scene graph
- **Native binary apps (Rust, C++, etc.):** Can either use the scene graph
  protocol directly (via a C API / Rust bindings) or render to a buffer and
  hand it off like other buffer clients
- **Terminal emulator:** Could use the scene graph protocol (text runs are a native node type) for better performance, or render to a texture

The scene graph protocol should have a clean, stable C API so that native apps
in any language can use the fast path without a framework-specific host.

## Benefits quantified

### Memory bandwidth savings

Eliminating intermediate buffers saves ~2.4 GB/s of memory bandwidth at 1080x2400@120Hz for a single full-screen app. With dirty-region tracking (only re-rendering changed parts of the screen), actual bandwidth use could be far lower — a screen where only a blinking cursor changed needs to render almost nothing.

### Memory savings

Eliminating per-app double-buffered framebuffers saves ~20 MB per visible app. On a phone with 8 GB of RAM shared between CPU and GPU, this is meaningful — it's 20 MB more for app data, caches, or additional apps in memory.

### Latency savings

Eliminating the buffer handoff and second GPU submission saves **1-3ms per frame**. This is:
- 12-36% of the 8.3ms frame budget at 120Hz
- The difference between consistently hitting 120fps and occasionally dropping to 60fps
- Potentially enough to achieve sub-8ms touch-to-pixel latency (approaching the theoretical limit set by the display refresh rate)

### Animation quality

Render-service-driven animations are:
- **Immune to app jank.** JS garbage collection, slow API calls, heavy computation — none of these can cause animation stutters because the render service drives animations independently.
- **Consistent across all apps.** The system enforces standard animation curves, timing, and behavior. Every app's transitions feel the same.
- **Interruptible with zero latency.** Touch during an animation is handled in the render service's next frame, not after a round-trip to the app.

### Battery life

Less GPU work per frame (no redundant buffer reads/writes, occlusion culling, dirty-region tracking) means:
- Lower GPU power draw
- GPU can clock down sooner (race-to-idle)
- Significant battery impact over a full day — the display pipeline runs millions of frames per day

### Rendering quality

With visibility into the entire scene graph:
- **Global anti-aliasing.** The renderer can anti-alias edges correctly even when views from different apps overlap.
- **Correct transparency.** Transparent app content composited with system UI renders correctly without pre-multiplied alpha artifacts.
- **Optimized overdraw.** Fully occluded regions are never rendered.

## Engineering cost

This is the hard part. A unified renderer + compositor is a large, complex system.

### What needs to be built

| Component | Effort | Risk |
|-----------|--------|------|
| **Scene graph protocol** | Medium. It's a data format + IPC mechanism. The current primary design must map Exact's supported renderer-host boundary; the April node sketch was also informed by React Native's shadow tree. | Low. Well-understood problem. |
| **Render service** | Very high. A GPU-accelerated scene graph renderer with occlusion culling, dirty tracking, animation, and display output. | High. This is essentially a custom 2D renderer (the thing we said was hard). |
| **Exact protocol → scene graph bridge** | Medium. Translate the primary Exact producer stream into scene graph nodes without treating Exact as only a layout engine. | Medium. Depends on the eventual supported Exact renderer-host boundary. |
| **Conditional Fabric → scene graph bridge** | Medium. Translate React Native's Fabric shadow tree into scene graph nodes only when an Expo compatibility release claims this path. | Medium. Depends on how closely the scene graph maps to Fabric's internal representation. |
| **Animation system** | High. Declarative animation protocol, interpolation engine, gesture-driven animations, spring physics. | Medium. Well-understood problem but lots of detail work. |
| **Text rendering in render service** | Very high. Glyph atlas management, text shaping integration, subpixel rendering. | Very high. This is the hard part of text rendering all over again, now in the compositor. |
| **Blur / filter effects** | High. Real-time Gaussian blur, backdrop filters, frosted glass. Must be fast enough for 120Hz. | Medium. Known algorithms but GPU-intensive. |
| **Buffer-client fallback path** | Medium. Wayland-compatible buffer submission and texture compositing for clients outside the direct scene-graph path. | Low. Standard compositor problem. |

### Total effort estimate

A small team (3-5 experienced graphics engineers) would need **12-18 months** to build a production-quality unified renderer. The critical dependency is text rendering — if we can use Skia or the Linebender text stack for glyph rasterization and shaping (delegating only the final compositing to our renderer), the timeline shortens significantly.

## Alternatives

### Layer/surface compositor first (chosen v1 path)

This is the LLP 0008 path Expose has chosen for v1. Apps render with Skia, the compositor owns motion and transitions, and the app-to-compositor contract is layers/surfaces rather than a full scene graph. Simpler, faster to ship, and directly testable against the benchmark suite.

**Tradeoff:** We leave some potential bandwidth and latency gains on the table, and we do not get the full occlusion/overdraw benefits of a unified scene graph. But we gain a much shorter path to a shippable system and a clearer way to measure whether the harder architecture is actually justified.

### Use Vello as the unified renderer

If Vello matures (blur, glyph caching, filters), it could serve as both the app renderer and the compositor — a single Vello instance rendering the entire screen's scene graph in one GPU compute dispatch.

**Tradeoff:** Depends on Vello's maturity timeline. Vello is alpha today. But this is architecturally the cleanest path to the unified pipeline.

### iOS-style layer tree compositor (without full scene graph)

A middle ground: apps submit layers (cached textures + transforms), not a scene graph. The compositor animates and composites layers but doesn't rasterize app content. This is essentially iOS's Core Animation model.

**Tradeoff:** Gets us render-service-driven animations and some latency savings without the full complexity of scene-graph rendering. Doesn't get us the memory bandwidth or overdraw benefits.

## Implementation plan

This work should be staged only after the motion-first path is implemented and benchmarked. It is a follow-on investment, not a prerequisite for Expose v1.

### Phase A: Scene graph protocol design (only if the benchmark gate is met)
- Define the scene graph node types
- Define the IPC mechanism (shared memory, not socket-based)
- Build a prototype: Exact producer → supported renderer-host boundary →
  scene graph → simple renderer → display
- Benchmark against Skia-based rendering on the same content

### Phase B: Render service MVP
- Render simple scenes (solid rects, images, text from glyph atlas) from the scene graph
- Use Skia internally for text rasterization (glyph atlas generation)
- Basic dirty-region tracking
- No animations yet — apps still drive rendering per-frame

### Phase C: Animation system
- Declarative animation protocol
- Render-service-driven animations (opacity, transform, layout)
- Gesture-driven animations (swipe-to-dismiss, scroll)
- Test the primary Exact producer path under producer-thread stalls; add a
  blocked-JS Expo arm only if the conditional compatibility tier is active

### Phase D: Full pipeline
- Blur and filter effects
- Occlusion culling
- Complete fallback path for buffer clients
- Migrate from Skia to Vello for rasterization (if Vello is ready)
- Performance optimization and battery impact measurement

## Open questions

1. **Shared memory scene graph IPC.** The scene graph protocol needs to be very fast — ideally zero-copy shared memory between app process and render service. What's the right data structure? A persistent arena that apps write into and the render service reads from? How do we handle synchronization without locks on the critical path?

2. **Security of the scene graph.** If apps submit scene graph nodes to a shared render service, a malicious app could try to render outside its bounds, read other apps' texture data, or submit a pathologically complex scene graph to DoS the renderer. How do we validate scene graph nodes cheaply?

3. **Conditional React Native Fabric compatibility.** If a release activates
   Expo compatibility, how much of Fabric's internal representation can its
   host expose directly as scene graph nodes? The closer the mapping, the
   less translation overhead. But Fabric may make assumptions about being the
   final renderer that do not hold when submitting to an external render
   service.

4. **What is the benchmark gate?** Before this becomes the default, Expose needs evidence that the layer/surface compositor path from LLP 0008 is materially insufficient on user-visible workloads, and that app-side runtime work from LLP 0031 / LLP 0038 is not the dominant bottleneck.

5. **Vello timeline.** If Vello ships blur/filters and glyph caching in 2026-2027, it could serve as the rasterization engine inside the render service. Should we invest in contributing to Vello to accelerate this, rather than building our own rasterization?

6. **Text in the render service.** Does the render service rasterize glyphs itself (hard, requires full text stack) or does it consume pre-rasterized glyph atlases from Skia/Vello (easier, but adds a dependency and potential cache coherence issues)?
