# LLP 0038: Performance Beyond the Compositor

**Type:** Research
**Status:** Draft
**Systems:** Graphics, Compositor, Runtime, Kernel, Power
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Related:** LLP 0002, LLP 0004, LLP 0007, LLP 0008, LLP 0010, LLP 0011, LLP 0017

## Summary

LLPs 0007 and 0008 cover the rendering and compositing pipeline — the biggest single area for performance work. But there are several other techniques, ranging from kernel-level scheduling to speculative pre-rendering, that could make Expose feel noticeably faster. This document surveys six areas where targeted engineering could improve perceived and actual performance, with rough effort estimates and expected impact.

These range from low-effort wins (shader pre-compilation, scheduling) to ambitious bets (predictive pre-rendering). They're presented together because they interact: touch prediction is more valuable when the compositor has less other work to do; hardware plane offloading frees GPU budget that pre-rendering can use; PGO'd bytecode reduces cold-start time that pre-rendering aims to hide.

---

## 1. Touch and Gesture Prediction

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

---

## 2. Predictive Pre-rendering

### The problem

App launch and screen transitions have irreducible costs: loading code, evaluating JS, running layout, rendering the first frame. Even with a fast runtime, cold launch takes hundreds of milliseconds. The user waits.

### The idea

Predict what the user is about to do and start rendering before they act.

**Launch prediction:** When the user unlocks the phone, the system knows (from historical patterns) which apps they're most likely to open. Time-of-day is the strongest signal — people check the same apps at the same times every day. Before the user taps anything, pre-render the first frame of the top 2-3 predicted apps into offscreen buffers.

**Transition prediction:** When the user is on a list screen, pre-render the detail view for the most likely tap target. When the user is composing a message, pre-render the "sent" confirmation screen. These speculative renders happen in idle time between frames.

**Keyboard prediction:** When the user is typing, pre-layout the text field content with the top autocomplete suggestion applied. If they accept the suggestion, layout is already done.

### Implementation sketch

```
Prediction Oracle (small on-device model or heuristic)
  │
  ├─ "User likely to launch Messages (82% confidence)"
  │   → Pre-warm Messages Hermes instance
  │   → Pre-render Messages first frame to offscreen buffer
  │   → Hold buffer for 5 seconds or until another app launches
  │
  ├─ "User scrolling feed, item 3 most likely tap target"
  │   → Ask app to pre-render detail view for item 3
  │   → If user taps item 3: transition starts with pre-rendered frame (instant)
  │   → If user taps item 5: discard, render normally
  │
  └─ "User typing, top suggestion: 'tomorrow'"
      → Pre-layout text field with 'tomorrow' inserted
      → If accepted: instant layout. If rejected: discard.
```

### What "pre-render" means concretely

For launch prediction:
1. The system starts the app's Hermes instance in the background (if not already warm).
2. The app renders its initial screen to an offscreen scene graph.
3. The compositor holds the rendered scene graph (not a rasterized bitmap — a live scene graph that can animate).
4. When the user taps the app, the compositor transitions to the pre-rendered scene graph. The app is already running and can take over immediately.

For transition prediction:
1. The system sends a speculative "prepare" message to the foreground app via the SDK.
2. The app renders the predicted next screen offscreen and returns a scene graph handle.
3. If the prediction is correct, the compositor starts the transition using the pre-rendered scene graph. The app catches up in the background.
4. If wrong, the handle is discarded. Cost: wasted CPU/GPU time for the speculative render.

### Prediction accuracy

Launch prediction doesn't need to be highly accurate. Even 50% accuracy means half of app launches feel instant. The cost of a wrong prediction is a few ms of wasted CPU time for a render that gets discarded — negligible.

Transition prediction is trickier. Pre-rendering the wrong detail view wastes more work. Start conservatively: only pre-render when confidence is high (>80%) and the cost is low (the predicted screen is simple).

### Power budget

Speculative rendering costs energy. The power management system (LLP 0017) should gate this:

| Battery state | Pre-rendering policy |
|---------------|---------------------|
| Charging | Aggressive (top 3 predicted apps, transition pre-render) |
| >50% battery | Moderate (top 1 predicted app, no transition pre-render) |
| >20% battery | Conservative (pre-warm Hermes only, no render) |
| <20% battery | Disabled |
| Thermal throttling | Disabled |

### The AI angle

LLP 0025 plans for on-device AI models (Tier 1: always-local utility models). Launch prediction is a perfect use case: small input (time, last-used apps, notifications pending, day of week), small output (ranked app list), needs to run locally for privacy and latency. A simple logistic regression or tiny neural net would work; this doesn't need a foundation model.

### Expected impact

For correctly predicted launches: cold launch feels like warm launch (<600ms → near-instant). For correctly predicted transitions: transition feels zero-latency.

The subjective impact depends entirely on prediction accuracy. With naive time-of-day heuristics, 50-60% of morning app launches could be predicted. With a learned model, possibly higher.

### Effort

High. This touches the app lifecycle (LLP 0017), the compositor (LLP 0008), the SDK (apps need to support speculative rendering), and a prediction system. Estimate 2-3 months for launch prediction; transition prediction adds another 1-2 months. But it can be built incrementally: launch prediction first, transition prediction later.

### How to evaluate

Instrument launch times with and without prediction. Measure: what fraction of launches were predicted correctly? For those, what was the perceived launch time? Use the golden interactions benchmark (LLP 0010) cold-launch metric as baseline.

Subjective evaluation: use the phone for a week with prediction on, then a week off. The "on" week should feel like apps are always ready.

---

## 3. Hardware Plane Offloading and Direct Scanout

### The problem

The compositor currently plans to render everything through the GPU: merge scene graphs, generate draw list, submit Vulkan commands, write to framebuffer, scanout. This works, but it means the GPU runs every frame even when nothing visually changed, and it adds one frame of latency (render → buffer → scanout).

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
- This eliminates one frame of latency (no compositor render pass) and all compositor GPU cost.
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

For Expo apps that render via the unified scene graph, the compositor renders to a scanout-capable buffer when the app is fullscreen. For Wayland apps that manage their own buffers, direct scanout works if the buffer meets DPU requirements.

### Expected impact

| Scenario | GPU savings | Latency savings | Power savings |
|----------|-------------|-----------------|---------------|
| Static home screen (clock, wallpaper) | ~100% (DPU only) | 1 frame | Significant |
| Fullscreen video | ~100% (DPU + hardware decoder) | 1 frame | Large (GPU sleeps) |
| Fullscreen game | ~compositor cost (game still uses GPU) | 1 frame | Moderate |
| Normal app use with status bar | ~status bar cost | None | Small |
| Split screen | Varies | None | Moderate |

The power savings are the main win for typical use. The latency savings matter for immersive/fullscreen content.

### Effort

Medium. DRM/KMS plane management is well-understood (wlroots has a reference implementation). The compositor already plans to use DRM/KMS for display output. Adding plane assignment is incremental.

The tricky parts:
- **Per-device plane capabilities vary.** The Nothing Phone and Pixel 10 have different DPUs with different plane counts, format support, and scaling capabilities. Need per-device configuration.
- **Atomic commit failures.** The kernel's atomic commit API is all-or-nothing. If any part of the plane configuration fails, the entire commit fails. The compositor must have a fast fallback path.
- **Buffer allocation.** Buffers intended for direct scanout need specific allocation flags. This interacts with the scene graph renderer's buffer management.

Estimate: 3-5 weeks for basic plane offloading, another 2-3 weeks for direct scanout, ongoing tuning per device.

---

## 4. Profile-Guided Bytecode Optimization

### The problem

Hermes compiles JavaScript to bytecode ahead of time. This bytecode is generic — it's laid out in the order the compiler emits it, not the order the CPU will execute it. On cold start, the CPU pages in bytecode from storage, and the pages it needs first (module initialization, component registration, first render) are scattered throughout the file. This causes I-cache misses and page faults that add tens of milliseconds to cold start.

### What Android learned

Android's journey is instructive:

1. **Dalvik (2008):** JIT compilation. Fast install, slow runtime.
2. **ART (2014):** AOT compilation at install. Slow install, fast runtime, huge storage cost.
3. **Profile-guided compilation (2016, Android N):** Collect runtime profiles, then AOT-compile only hot methods. Best of both worlds.

The key insight: **the runtime profile tells you what matters**. You don't need to optimize all code equally. The 10% of code that runs during startup should be physically contiguous in memory and optimized aggressively. The 90% that runs rarely can stay as generic bytecode.

### Proposed approach for Hermes on Expose

**Phase 1: Profile collection**

On the first 3-5 launches of an app, the Hermes runtime records:
- Which functions executed, in what order
- Which bytecode pages were touched during the first 500ms (startup phase)
- Hot loops and frequently called functions
- GC pressure points (large allocation sequences)

Profiles are stored alongside the app in the content-addressed store (LLP 0009). They're keyed to the app version — a new version resets profiling.

**Phase 2: Bytecode rewriting**

After enough profile data, a background job rewrites the bytecode:

1. **Function reordering:** Functions that execute during startup are placed contiguously at the beginning of the bytecode file. This means cold-start page faults load useful code, not random functions.
2. **Page alignment:** The startup working set is aligned to page boundaries so that the minimum number of pages covers the startup-critical code.
3. **Inline caching hints:** Hot call sites get pre-populated inline caches based on observed types.
4. **Dead code separation:** Functions that never executed across all profiled runs are moved to the end of the file (or a separate segment). They're never paged in unless actually needed.

**Phase 3: Memory-mapped execution**

Instead of loading bytecode into heap memory:
- `mmap()` the bytecode file directly from the content-addressed store.
- Pages load on demand — only bytecode pages that execute get paged into physical memory.
- After PGO rewriting, the startup working set is contiguous, so cold start touches minimal pages.
- Read-only pages can be shared across multiple instances of the same app (relevant for multi-window).
- The OS can evict bytecode pages under memory pressure and re-fault them from storage (no swap needed, since the backing store is the content-addressed file).

### Expected impact

Based on Android's experience with profile-guided compilation:

| Metric | Before PGO | After PGO |
|--------|-----------|-----------|
| Cold start page faults | 50-200 (scattered) | 10-30 (contiguous) |
| Cold start time | Baseline | 15-30% faster |
| Startup memory footprint | Full bytecode in heap | Only touched pages mapped |
| Steady-state memory | Bytecode in heap | mmap'd, evictable by kernel |

The 15-30% cold-start improvement is a rough estimate extrapolating from ART's published numbers. Actual impact depends on app size and complexity.

### Interaction with content-addressed store

LLP 0009's content-addressed store is a natural fit:
- Original bytecode is stored as a blob with its content hash.
- PGO-optimized bytecode is stored as a separate blob with a different hash.
- The package manifest records both: `bytecode_original: <hash>`, `bytecode_pgo: <hash>`.
- If the PGO blob is missing or stale (version mismatch), fall back to original.
- On app update, the PGO blob is invalidated. Re-profiling starts automatically.

### Effort

Medium-high. Hermes would need to support profile collection (some infrastructure exists for internal profiling, but not the specific data needed here), and a bytecode rewriter. The `mmap()` execution path may require Hermes changes if it currently assumes bytecode is in heap memory.

Estimate: 2-3 months for a first version, assuming collaboration with the Hermes team.

---

## 5. Shader Pre-compilation and Pipeline Caching

### The problem

Vulkan requires explicit creation of graphics pipelines: combinations of shaders, vertex formats, blend modes, and render state. Creating a pipeline involves compiling shaders to GPU machine code, which takes 5-50ms depending on complexity. If this happens during rendering, the frame drops.

This is "shader jank" — one of the most common and annoying sources of stuttering on Android. The first time a visual pattern appears (first shadow, first blur, first text with a particular style), the driver compiles a new pipeline, and the frame takes 30ms+ instead of 8ms.

### Why this is solvable on Expose

Expose defines the scene graph protocol (LLP 0007) with exactly 8 node types. Each node type maps to a small, finite set of shader pipeline configurations:

| Node type | Pipeline variants |
|-----------|------------------|
| SolidRect | With/without corner radius (SDF), with/without anti-aliasing |
| Image | Nearest/bilinear/trilinear sampling, with/without corner radius clip, color space variants |
| TextRun | Grayscale AA, subpixel AA (if ever needed), LCD filter variants |
| Shadow | Gaussian blur kernel sizes (3x3, 5x5, 7x7, 9x9, ..., up to max radius) |
| Blur | Same as Shadow |
| Clip | Rect, rounded rect, arbitrary path (fallback) |
| Transform | 2D affine, 3D perspective |
| Opacity | Alpha blend variants |

This is a finite, enumerable set — maybe 50-100 pipeline configurations total. All of them can be compiled ahead of time.

### Implementation

**At OS build/install time:**
1. Enumerate all pipeline configurations for the scene graph node types.
2. Compile all shaders to SPIR-V.
3. Create all Vulkan pipeline objects and serialize to a pipeline cache.
4. Store the cache per-GPU-model (since compiled pipelines are GPU-specific).

**At OS boot:**
1. Load the pipeline cache into the Vulkan driver.
2. All standard UI rendering uses pre-compiled pipelines. Zero runtime compilation.

**At app install time:**
1. Analyze the app's declared scene graph patterns (if available in the bundle manifest).
2. If the app uses custom shaders or extended node types, compile those pipelines in the background.
3. Store per-app pipeline caches in the content-addressed store.

**Fallback:**
If a pipeline cache miss occurs at runtime (new combination not seen before), compile it on a background thread while the current frame uses a simpler fallback (e.g., no rounded corners, simpler shadow). Next frame uses the compiled pipeline. This prevents janky frames while still allowing new visual patterns.

### Expected impact

Eliminates shader jank entirely for standard UI rendering. First launch of any app that uses only standard scene graph nodes will have zero shader compilation. This is something Android still struggles with — apps regularly see 30ms+ hitches on first render of new visual patterns.

### Effort

Low-medium. This is mostly engineering discipline rather than novel work:
1. Enumerate pipeline configurations (design work, ~1 week).
2. Build the pre-compilation pipeline (tooling work, ~2 weeks).
3. Integrate pipeline cache loading into compositor startup (~1 week).
4. Handle cache invalidation on GPU driver updates (~few days).

Total: 4-6 weeks for a robust implementation.

---

## 6. Kernel Scheduling for the Render Pipeline

### The problem

Linux's default scheduler (CFS — Completely Fair Scheduler) is designed for throughput fairness, not latency. All threads get "fair" CPU time, and scheduling decisions are based on nice values and cgroup weights. This means the compositor's render thread competes with background tasks, system services, and other apps for CPU time.

On Android, this causes a well-known problem: even with foreground priority boosting, the render thread occasionally gets preempted by a background task at exactly the wrong time, causing a single dropped frame. Android addresses this with various hacks (priority inheritance for Binder calls, render thread priority boosting, ADPF hints to the governor).

Expose can do better by designing the scheduling policy from scratch.

### Proposed scheduling policy

**Render pipeline as a latency-critical chain:**

```
Touch input → Compositor input processing → Scene graph update → GPU submit
```

This chain has an 8.3ms deadline (120Hz). Every component in the chain should be scheduled with latency priority.

**Implementation:**

1. **Compositor render thread: `SCHED_FIFO` priority 50.**
   - Real-time priority. Will preempt any `SCHED_NORMAL` thread immediately.
   - Priority 50 is high but not highest — leaves room for kernel threads and critical interrupt handlers.

2. **Input thread: `SCHED_FIFO` priority 51.**
   - Slightly higher than render thread. Input events should never be delayed by rendering.

3. **CPU affinity for the render chain:**
   - Pin input thread and compositor render thread to the **same big core**.
   - Data (touch coordinates, scene graph state) stays in L1/L2 cache.
   - Other big cores handle app JS threads.
   - Little cores handle background services, system daemons.

4. **`SCHED_DEADLINE` for frame production (if available):**
   - Declare: "the compositor needs 4ms of CPU time every 8.3ms."
   - Kernel guarantees this budget using earliest-deadline-first scheduling.
   - More principled than SCHED_FIFO because it prevents the compositor from starving other threads if it accidentally runs long.

5. **Foreground app JS thread: boosted `SCHED_NORMAL` with high nice value.**
   - Not real-time (JS execution time is unpredictable), but high priority among normal threads.
   - Pinned to a big core (different from compositor's core).

6. **Background apps: little cores only, cgroup-limited.**
   - Suspended apps get zero CPU (per LLP 0017).
   - Background-mode apps (audio, location) are pinned to little cores with cgroup CPU limits.

### CPU governor integration

The CPU frequency governor should be aware of the render pipeline's activity:

- When the compositor starts a frame, boost the big core to maximum frequency immediately (don't wait for the governor's sampling interval).
- When the frame is submitted to the GPU, allow the core to clock down.
- Use the Energy Aware Scheduler (EAS) hints to communicate "this thread is latency-sensitive."

Android's ADPF (Android Dynamic Performance Framework) does something similar but goes through layers of HAL abstraction. Expose can configure the governor directly via sysfs/cpufreq, tuned per device.

### cgroup hierarchy

```
/sys/fs/cgroup/
├── system.slice/          # systemd services — little cores, low priority
├── user.slice/
│   ├── render.slice/      # Compositor + input — big core, SCHED_FIFO
│   ├── foreground.slice/  # Active app — big cores, high priority
│   ├── background.slice/  # Background-mode apps — little cores, limited
│   └── frozen.slice/      # Suspended apps — FROZEN, zero CPU
└── machine.slice/         # Android compat containers (if any)
```

### Expected impact

Difficult to quantify precisely because the benefit is eliminating worst-case jank, not improving average performance. On a well-loaded system with background work, proper scheduling could be the difference between 0 dropped frames and 2-5 dropped frames per minute.

The CPU affinity benefit is more measurable: keeping the render pipeline's data in L1 cache avoids cache misses that each cost 10-100ns. Over thousands of scene graph nodes per frame, this adds up to 0.1-0.5ms per frame.

### Risks

- **Real-time priority is dangerous.** A bug in the compositor that causes an infinite loop will lock the core and require a watchdog to kill it. Must have a hardware watchdog timer configured.
- **CPU affinity reduces flexibility.** If the compositor's core is busy and another big core is idle, the scheduler can't migrate. Worth the tradeoff for cache locality, but monitor in practice.
- **`SCHED_DEADLINE` availability.** Supported in mainline Linux since 3.14, but may need kernel config options enabled. Validate on target devices.

### Effort

Low. Scheduling policy is mostly configuration — `sched_setscheduler()`, `sched_setaffinity()`, cgroup configuration, systemd unit file properties. The compositor's process startup sets these.

The harder part is tuning: observing real scheduling behavior with `perf sched`, `trace-cmd`, and `ftrace` to verify that the render thread actually gets the latency it needs. Estimate 2-3 weeks for initial implementation, ongoing tuning.

---

## Interactions Between These Techniques

These techniques are not independent. They compose:

| Technique | Enables | Competes with |
|-----------|---------|---------------|
| Touch prediction | — | Pre-rendering (both use prediction) |
| Pre-rendering | Hides cold start (reduces need for PGO) | Power budget (GPU usage) |
| Hardware planes | Frees GPU for pre-rendering | — |
| PGO bytecode | Faster cold start (reduces need for pre-rendering) | — |
| Shader pre-compilation | Eliminates first-frame jank | — |
| Kernel scheduling | All techniques benefit from stable frame timing | — |

The recommended implementation order optimizes for these interactions:

1. **Kernel scheduling** (low effort, benefits everything)
2. **Shader pre-compilation** (low effort, eliminates a class of jank)
3. **Hardware plane offloading** (medium effort, frees GPU budget)
4. **Touch prediction** (medium effort, immediately perceptible)
5. **PGO bytecode** (medium effort, cold start improvement)
6. **Predictive pre-rendering** (high effort, uses freed GPU budget from #3)

## Open Questions

1. **How do we measure perceived snappiness?** Frame times and latency numbers don't fully capture how a device "feels." Do we need a subjective evaluation framework alongside the golden interactions benchmark (LLP 0010)?

2. **What's the power cost of touch prediction?** The prediction math is cheap, but waking the compositor earlier (to process predicted position before vsync) has a power cost. Worth measuring on device.

3. **How aggressive should pre-rendering be?** The power budget table above is a starting point, but real tuning requires real usage data. Ship conservative, measure, adjust.

4. **Do we need a `SCHED_DEADLINE` kernel or is `SCHED_FIFO` sufficient?** FIFO is simpler and more predictable. DEADLINE is more theoretically correct but adds complexity. Prototype with FIFO, evaluate if DEADLINE's guarantees are needed.

5. **Can hardware planes handle rounded corners?** Some DPUs support per-plane alpha masks or rounded corner clipping. If the target DPUs support this, more layers can be offloaded. Requires per-device investigation.
