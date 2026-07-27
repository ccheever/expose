# LLP 0003: Graphics Stack Research

**Type:** Research
**Status:** Draft
**Systems:** Graphics
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Revised:** 2026-07-26
**Related:** LLP 0002, LLP 0141, LLP 0143

> **Direction note (2026-07-25):** The Vulkan/Skia/compositor research remains
> useful, but the body predates Active LLP 0141. Where it names Expo as the
> primary or direct-rendered fast path, read **Exact's kernel and protocol** as
> the primary UI substrate and the Expose Exact renderer host as that fast
> path. Expo/React Native keeps a separate, secondary Fabric/Yoga host; it does
> not execute on the Exact kernel. LLP 0143 owns the first bounded Exact host
> vertical.

## Summary

Research into the graphics stack options for Expose, covering GPU APIs, rendering engines, compositors, and driver readiness on target hardware. The goal is to understand what's available, what the risks are, and how close we can get to iOS-quality graphics performance on Linux.

## GPU APIs: Vulkan vs Metal vs OpenGL ES

### Vulkan and Metal are the same generation

Both are post-OpenGL explicit low-level GPU APIs. They replaced the old model (OpenGL's implicit state machine, driver doing optimization guesswork) with an explicit model (app manages memory, synchronization, and command submission directly). They're direct competitors at the same abstraction level.

### Comparison

| Dimension | Vulkan | Metal |
|-----------|--------|-------|
| **Platform** | Linux, Android, Windows, Switch | Apple only |
| **Governance** | Open standard (Khronos Group) | Proprietary (Apple) |
| **API complexity** | Very verbose. Thousands of lines of boilerplate for basic rendering. Explicit about everything. | Cleaner, more ergonomic. Apple designed it to be usable, not just powerful. |
| **Performance ceiling** | Near-zero driver overhead when used correctly | Near-zero driver overhead, with Apple co-designing API + driver + hardware |
| **Compute shaders** | Yes | Yes |
| **Multi-threaded command recording** | Yes (designed for it) | Yes |
| **Ray tracing** | VK_KHR_ray_tracing extension (hardware-dependent) | Metal ray tracing (Apple Silicon) |
| **Tooling** | RenderDoc, Vulkan Validation Layers, vendor tools | Xcode GPU Debugger, Metal Performance Shaders, Metal System Trace |
| **Driver quality** | Varies enormously by hardware and vendor. Mesa (open source) vs proprietary drivers. | Excellent — Apple writes drivers in-house for one GPU architecture |

### Where Metal has an edge

**Vertical integration.** Apple designs the GPU hardware (Apple Silicon), the driver, and the API together. This co-design means:
- The API naturally fits the hardware's capabilities
- The driver can make assumptions about how the API will be used
- New hardware features and API features ship simultaneously
- Performance pathologies are caught during development, not after

**API ergonomics.** Metal is simply easier to write correct code in. Vulkan's explicitness is powerful but punishing — incorrect synchronization, memory barriers, or pipeline state can cause subtle bugs or silent performance cliffs. Metal's defaults are more forgiving.

**Shader compilation.** Metal shaders compile to Metal IR (intermediate representation) at build time, then to GPU machine code at install time. Vulkan uses SPIR-V, which is more portable but adds a compilation step. In practice, both achieve good shader performance; Metal's path is more predictable.

### Where Vulkan has an edge

**Cross-platform.** This is the decisive factor for Expose. Metal does not exist on non-Apple hardware. There is no alternative.

**Openness.** Vulkan is an open standard. The spec is public, multiple driver implementations exist (Mesa, proprietary vendor drivers), and no single company controls the API's evolution.

**Explicitness.** More control over memory allocation, queue submission, and synchronization. For an OS compositor that needs deterministic frame timing, this level of control is valuable.

**SPIR-V ecosystem.** Shaders can be written in GLSL, HLSL, or Rust (via rust-gpu) and compiled to SPIR-V. More language flexibility than Metal Shading Language.

### The real performance gap: drivers, not APIs

The performance difference users perceive between iOS and Android graphics is mostly not about Metal vs Vulkan. It's about:

1. **Driver quality.** Apple's in-house drivers are exceptional. Android's drivers vary from excellent (Qualcomm's proprietary Adreno drivers) to mediocre. Mesa's open-source drivers are good and improving but not yet at Apple's level for all hardware.

2. **Whole-stack optimization.** iOS optimizes from app framework through compositor through driver through hardware. Android has more layers and more variability.

3. **Consistent hardware.** Apple controls the GPU. Android runs on dozens of GPU families with different capabilities and driver maturity.

For Expose, the implication is clear: the GPU API (Vulkan) is not the bottleneck. Driver quality on target hardware is the actual risk.

### Verdict for Expose

Vulkan is the only viable choice. It's ~90-95% of Metal in raw capability and potential performance. The gap is real but small, and it's caused by Apple's vertical integration advantage, not an API deficiency. Vulkan is absolutely sufficient to build an iOS-quality graphics experience — *if* the drivers on our target hardware are solid.

## Rendering engines

### Skia

The most proven option. Skia is Google's 2D graphics library, used by:
- Android (the entire UI stack)
- Chrome/Chromium (all 2D rendering)
- Flutter (via Impeller, which is Skia-inspired but custom)
- React Native (new architecture uses Skia for some rendering paths)

**Vulkan backend:** Skia has a mature Vulkan backend (GrVkGpu). It handles text rendering, path drawing, image compositing, shadows, blur effects, and more.

**Pros:**
- Battle-tested on mobile at massive scale
- Already used by React Native's rendering pipeline
- Handles text layout and rendering (complex, hard to get right)
- Active development by Google

**Cons:**
- Large dependency
- Optimized for Android/Chrome use cases, which may not perfectly match Expose's needs
- Google controls the project

### Vello

A GPU-compute-based 2D renderer written in Rust, from the Linebender project (led by Raph Levien). Currently at v0.8.0 (March 2026), alpha status by its own assessment.

#### How Vello works (vs Skia)

The fundamental difference is *where the work happens:*

**Skia (traditional pipeline):**
```
CPU: path flattening → geometry sorting → tiling → triangle generation
GPU: vertex shader → fragment shader → pixel output
```
The CPU does significant work per frame: flattening curves, sorting draw calls, generating triangles for the GPU's rasterization pipeline. The GPU then processes triangles through the traditional vertex/fragment shader pipeline.

**Vello (GPU-compute pipeline):**
```
CPU: submit scene encoding (minimal work)
GPU compute: path flattening → prefix-sum sorting → tiling → fine rasterization
GPU: pixel output
```
Vello uses **prefix-sum algorithms** to parallelize inherently sequential operations (sorting, tiling) entirely in GPU compute shaders. The CPU does almost nothing per frame — it just encodes the scene description and submits it. All the heavy lifting happens on the GPU, which is massively parallel.

This architectural difference means:
- **Vello scales better with scene complexity.** 30,000 paths is trivial for the GPU; it would hammer Skia's CPU pipeline.
- **Vello's CPU overhead is near-zero.** The CPU is free to do app logic, JS execution, etc.
- **Skia's approach is more predictable.** The rasterization pipeline is well-understood, well-optimized, and works on every GPU ever made. Compute shaders are less universally supported and have more performance variability across hardware.

#### Performance

Published benchmark: **177 fps on the paris-30k test scene** (30,000 paths) at 1600x1600 on an M1 Max. No formal head-to-head Vello vs Skia benchmarks have been published — the README says "more formal benchmarks are on their way."

Known performance issues:
- Performance cliffs with images >4096 pixels (issue #1545)
- Slow rendering of complex web content in the hybrid backend (issue #1380)
- No glyph caching yet (issue #204) — text-heavy scenes pay repeated rasterization cost

#### What Vello can render today

Working well: path fills, strokes, gradients (linear, radial, sweep), images, SVG (via vello_svg), Lottie animations (via velato), clip layers, luminance masks, blend modes.

Missing or incomplete:
- **Blur and filter effects** (issue #476) — critical for a polished OS UI (shadows, frosted glass, etc.)
- **Conflation artifacts** on overlapping filled regions (issue #49)
- **Glyph caching** (issue #204)
- **Robust GPU memory allocation** on constrained devices (issue #366)

#### Vello's text stack

Vello does not bundle its own text rendering. It uses the **Linebender text ecosystem**, which is a fully Rust-native pipeline with no C dependencies:

| Component | Role |
|-----------|------|
| **Parley** | Rich text layout (line breaking, paragraph flow) |
| **Fontique** | Font enumeration and fallback |
| **HarfRust** | Glyph shaping (Rust port of HarfBuzz — not a binding, a rewrite) |
| **Skrifa** | Font file parsing (OpenType/TrueType) |
| **ICU4X** | Unicode algorithms (bidi, segmentation, normalization) |

This is ambitious and aligns with Expose's Rust-first preference, but it's less battle-tested than Skia's text path (which uses HarfBuzz, FreeType, and ICU — decades of production hardening).

#### The Linebender ecosystem

Vello is part of a broader Rust-native UI stack:
- **Xilem** (5K stars): Experimental Rust UI framework, uses Vello for rendering
- **Masonry**: Widget library (layout, hit-testing, accessibility)
- **Parley**: Rich text layout
- **Kurbo**: 2D geometry primitives
- **Peniko**: Paint/brush/gradient types shared across the stack

Also in development: **Sparse Strips / Vello Hybrid** — a fallback rendering backend that uses vertex/fragment shaders instead of compute shaders, enabling Vello to run on WebGL and low-end GPUs without compute support. Pre-release (v0.0.7, March 2026).

### Flutter's Impeller

Flutter's custom rendering engine, designed to replace Skia in Flutter. Pre-compiles all shaders at build time to avoid jank from runtime shader compilation.

**Pros:**
- No runtime shader compilation (eliminates a common source of jank)
- Designed specifically for mobile UI rendering
- Well-tested on iOS and Android via Flutter

**Cons:**
- Tightly coupled to Flutter's widget model
- Not designed as a general-purpose 2D renderer
- Extracting it from Flutter would be substantial effort

### Custom renderer: what's the realistic upside?

Building a custom 2D renderer for Expose (rather than using Skia or Vello) would mean writing a rendering engine optimized specifically for our scene graph, our compositor, and our target hardware.

**What you'd gain:**
- **Eliminate the Skia abstraction.** Skia is general-purpose — it handles canvas drawing, SVG, PDF output, CPU rendering, and dozens of GPU backends. We only need Vulkan mobile rendering. A purpose-built renderer could be simpler and faster for our specific workload.
- **Unified compositor + renderer.** If the renderer and compositor share the same Vulkan pipeline, you can composite and render in a single pass (no buffer handoff). Skia doesn't know about your compositor.
- **Pure Rust stack.** Skia is ~2 million lines of C++. A custom renderer could be Rust throughout, aligning with Expose's language preferences and improving memory safety.
- **Optimized for React Native's scene graph.** React Native generates a specific kind of scene: view hierarchies with rounded rectangles, shadows, images, and text. A renderer tuned for this workload (rather than arbitrary 2D paths) could be faster.

**What you'd lose:**
- **Text rendering.** This is the killer. (See section below.)
- **20 years of edge-case fixes.** Skia handles anti-aliasing, subpixel rendering, color spaces, complex gradients, image scaling, and countless rendering edge cases correctly. Replicating this takes years.
- **React Native integration.** React Native's Fabric renderer already targets Skia. A custom renderer means writing a new Fabric backend.
- **Development velocity.** Every hour spent on rendering fundamentals is an hour not spent on the OS.

**Verdict:** A custom renderer is a long-term possibility, not a starting point. Start with Skia, measure where it's slow, and replace specific hot paths with custom Vulkan code. If Vello matures (especially blur/filters and glyph caching), it becomes a compelling replacement — it's Rust-native, GPU-compute-first, and architecturally closer to what we'd build custom anyway.

### Why text rendering is hard

Text rendering is the single biggest reason not to write a custom 2D renderer from scratch. The pipeline has five stages, each with deep complexity:

#### 1. Font parsing

OpenType/TrueType font files are complex binary formats. A single font file can contain:
- Multiple outline formats (TrueType quadratic curves, PostScript cubic curves, variable font axes)
- Hundreds of tables (GSUB for glyph substitution, GPOS for positioning, COLR for color glyphs, etc.)
- Font collections (multiple faces in one file)
- Variable fonts (weight, width, slant as continuous axes, not discrete files)

Libraries: FreeType (C, ~250K lines, 30 years of development), Skrifa (Rust, from Linebender)

#### 2. Shaping

Converting a sequence of Unicode codepoints into positioned glyphs. This is where "text" becomes "a specific sequence of specific glyphs at specific positions." Shaping handles:
- **Ligatures:** "fi" → a single ligature glyph in many fonts
- **Contextual forms:** Arabic letters change shape based on position in a word (initial, medial, final, isolated — four forms per letter)
- **Reordering:** Devanagari and other Indic scripts require reordering of codepoints during shaping (a vowel typed after a consonant may render before it)
- **Kerning:** Adjusting spacing between specific glyph pairs ("AV" should be tighter than "AX")
- **Mark positioning:** Combining diacritics (accents, vowel marks) positioned relative to base glyphs

Getting this wrong means text in Arabic, Hindi, Thai, Korean, and dozens of other scripts renders incorrectly — not just ugly, but *wrong* (unreadable, offensive, or nonsensical).

Libraries: HarfBuzz (C++, the industry standard, used by Chrome, Firefox, Android, iOS), HarfRust (Rust port, from Linebender, less mature)

#### 3. Layout

Arranging shaped text into lines and paragraphs:
- **Line breaking:** Where to break a line? Unicode Line Break Algorithm handles most cases, but CJK text, Thai (no spaces between words), and hyphenation each have their own rules.
- **Bidirectional text:** A paragraph mixing English and Arabic needs the Unicode Bidi Algorithm to determine visual order. Nested bidi levels (English inside Arabic inside English) are common and tricky.
- **Justification:** Full justification requires distributing extra space. Arabic justification uses kashida (elongation of connecting strokes), not just inter-word spacing.
- **Vertical layout:** CJK text can be laid out vertically. Characters rotate, punctuation changes, Latin text within vertical CJK gets special treatment.

Libraries: Pango (C, GNOME's text layout), Parley (Rust, Linebender), ICU (C/C++, Unicode algorithms)

#### 4. Rasterization

Converting glyph outlines to pixels:
- **Hinting:** Adjusting glyph outlines to align with the pixel grid at small sizes. Without hinting, small text looks blurry. With bad hinting, it looks distorted.
- **Subpixel rendering:** Using the RGB subpixels of an LCD to triple effective horizontal resolution for text. Requires knowledge of the display's subpixel layout.
- **Anti-aliasing:** Smoothing glyph edges. Multiple approaches (grayscale AA, subpixel AA, signed distance fields for GPU rendering).
- **Emoji:** Color emoji are either bitmaps (CBDT/CBLC tables), SVG (SVG table), or layered vector paths (COLR/CPAL tables). Each format requires different rendering.

Libraries: FreeType (rasterization + hinting), Swash (Rust, from Linebender)

#### 5. Caching

Text rendering is expensive. Every text-heavy frame needs glyph caching:
- **Glyph atlas:** Pre-rendered glyphs packed into a GPU texture. Cache eviction when the atlas fills up.
- **Shaped text caching:** Caching the output of shaping so it doesn't re-run on every frame.
- **Layout caching:** Caching line-break decisions so relayout doesn't re-run unnecessarily.

Skia, FreeType, and HarfBuzz all have sophisticated caching. Vello currently has no glyph caching (issue #204), which is one of its biggest gaps for text-heavy UIs.

### Cheng Lou's Pretext

Pretext (github.com/chenglou/pretext, ~41.5K stars) is a pure JavaScript library for multiline text measurement and layout by Cheng Lou. It solves a specific web problem: eliminating expensive DOM measurements (`getBoundingClientRect`, `offsetHeight`) that trigger layout reflow.

**How it works:**
- `prepare()` — one-time: normalize whitespace, segment text, measure segments via Canvas `measureText`, cache widths
- `layout()` — hot path: pure arithmetic over cached widths, no DOM touching. Supports complex scripts (CJK, Arabic/RTL, emoji), `white-space: pre-wrap`, `word-break: keep-all`, and rich inline flow (mentions, chips, code spans)

**Relevance to Expose:**

Pretext operates at the **layout** level — it handles line breaking, text measurement, and paragraph flow. It delegates actual glyph shaping and rasterization to the browser's built-in font engine. For Expose, we need the full stack (shaping, rasterization, layout).

However, Pretext's approach is relevant in two ways:
1. **Layout algorithms.** Its line-breaking and paragraph flow logic, including support for complex scripts, variable-width containers, and inline flow objects, could inform Expose's text layout layer (whether we use Parley or build our own).
2. **Performance-first design.** Pretext's two-phase architecture (expensive preparation once, cheap layout repeatedly) is exactly the pattern Expose's text stack should follow — especially for scroll-heavy UIs where text layout runs on every frame during scrolling.

Pretext would not be directly usable in Expose (it depends on Canvas `measureText` for glyph widths), but its layout algorithms and the thinking behind its API design are worth studying.

### Recommendation

**Start with Skia** for rendering and text. It's battle-tested, integrates with React Native, and handles the full text pipeline.

**Track Vello closely.** If blur/filter effects and glyph caching land (the two biggest gaps for a mobile OS UI), Vello becomes a serious candidate to replace Skia. Its GPU-compute architecture, Rust codebase, and the Linebender text stack align with Expose's values. The Sparse Strips fallback also addresses the "what if compute shaders aren't available" concern.

**Study Pretext's layout approach** for the text layout layer, regardless of which renderer we use. Its performance-oriented two-phase design and complex-script support are directly applicable.

**Long-term aspiration:** A Rust-native rendering stack (Vello + Linebender text) tightly integrated with the Expose compositor for single-pass rendering. This is the "custom renderer" path, but built on existing foundations rather than from scratch.

## 2026-07-26 landscape re-survey: Skia vs Vello

A fresh sweep of both projects (July 2026 sources) materially updates the
comparison above. The body sections remain useful background; where they
conflict with this section, this section wins. The LLP 0016 decision
("Vulkan + Skia (start), Vello (track)") stands, but its terms need
restating: *which Skia backend*, *which Vello*, and *what tracking means*
have all changed since April.

### What changed on the Skia side

- **Graphite is real.** Skia's ground-up Ganesh replacement (Vulkan 1.1+,
  Metal, D3D12; multithreaded recording; depth-test overdraw elimination)
  shipped as Chrome's default on Apple Silicon in 2025 (~15% Motionmark
  gain on M3) and is rolling out to Windows and Android through 2026.
  Android integration is functional-but-"limited" per the Skia team (Dec
  2025); AOSP HWUI itself still runs Ganesh pipelines as of mid-2026.
- **Graphite answers the shader-jank problem structurally.**
  `PrecompileContext` (M135) builds pipelines ahead of time without
  recording draws; M143 added **persistent pipeline storage for the Vulkan
  backend** (serialize pipeline keys, precompile on later launches); there
  are Android-specific precompile hooks. An OS that controls install and
  boot time can exploit this far more aggressively than an app framework
  could. This is new since April and unproven outside Google, but it is a
  credible counter to the problem that drove Flutter off Skia.
- **Ganesh is deprecated-in-place.** Google's stated goal is
  Graphite-only; Ganesh is maintained "for a while" for non-Chrome
  consumers (chiefly Android itself). Any new adopter should treat Ganesh
  as a bring-up vehicle, not an endpoint.
- **The Rust bindings only expose Ganesh.** skia-safe 0.99.0 (June 2026,
  Skia m150) has no Graphite support; binding work started January 2026
  (driven partly by Slint) and has not landed. rust-skia is a ~2-person
  project on a 4-week upstream milestone treadmill with zero API-stability
  guarantees from Skia. Starting "with Skia via skia-safe" therefore means
  starting on the deprecated backend, with a forced future migration
  (co-fund Graphite bindings, or bind C++ directly with a project-owned
  shim, as SkiaSharp/Skiko do).
- **Flutter's exit clarified what Skia's crown jewel is.** Flutter 3.29
  (Feb 2025) removed Skia rendering entirely (Impeller everywhere, ~50 AOT
  shaders) — but **kept SkParagraph for text layout and Skia's codecs**.
  The text stack (SkShaper/SkParagraph/HarfBuzz + SkUnicode) is the part
  of Skia nobody has replaced. Notably, SkUnicode now has an **ICU4X
  backend** (Rust, 50–90% smaller than ICU4C) — a natural fit if Expose
  wants one Unicode stack shared between Rust code and Skia.
- Cost check: ~4–8 MB stripped per ABI with text stack (one system copy);
  20–40 min clean builds needing LLVM/clang + Ninja + Python; BSD-3,
  Google-controlled roadmap.

### What changed on the Vello side

- **The center of gravity moved from "Vello Classic" to sparse strips.**
  The compute-centric renderer described in the body is now effectively in
  maintenance ("alpha" per its own README, latest v0.9.0 May 2026). The
  team's forward path is the **sparse strips family**: `vello_cpu`
  (CPU SIMD + multithreaded fine rasterization; its docs claim "ready for
  production use cases" at 0.0.9, API unstable) and `vello_hybrid`
  (CPU coarse rasterization + **fragment-shader-only** GPU fine raster —
  no compute shaders required, runs down to WebGL2; "roughly beta," Q1
  2026). Ironically, vello_hybrid's design is the *least* dependent on
  mobile compute-shader driver quality — the original concern with
  Classic — but it is also the least GPU-offloaded.
- **The April promotion gates partially landed, in the new family.**
  Filters (Gaussian blur, drop shadow) landed in vello_cpu/vello_hybrid
  during 2025–2026 but are marked *experimental*; initial glyph caching
  arrived via the new `glifo` crate (mid-2026). Classic still lacks both.
  Conflation artifacts remain open (issue #49, 2020→present), and the
  sparse-strips renderers are analytic-AA-only today (no MSAA escape
  hatch, unlike Classic).
- **Funding shifted Google → Canva.** Raph Levien left Google (Oct 2025)
  and joined Canva (Jan 2026) along with Daniel McNab and Laurenz Stampfl;
  Canva engineers co-developed vello_hybrid. Linebender work continues as
  part of their jobs, plus two NLnet grants for Parley. Consequence: the
  sponsoring company's product needs are a **web editor on WebGL**, not
  Android/Vulkan. Bus factor is ~4–6 people, majority at one company.
- **CPU performance is now well-characterized; mobile GPU performance is
  not characterized at all.** A rigorous 2025 ETH thesis (Blend2D suite,
  M1 Pro) places vello_cpu second only to Blend2D, regularly beating
  Skia's CPU pipeline and Cairo, with best-in-class multithreaded scaling.
  But there are **zero published Adreno/Mali/PowerVR benchmarks** for any
  Vello variant, an open "~10 fps demo on Android" issue (#765, Dec 2024,
  no root cause), and Android/Vulkan correctness fixes still landing in
  May 2026 (clip-layer black frames; Adreno WebGL compatibility). GPU
  memory robustness on constrained devices (issue #366) remains open.
- **Production adoption is middleware-heavy:** Servo (canvas backends;
  vello_cpu slated to replace raqote), Blitz/Dioxus Native, Graphite
  editor, bevy_vello, Canva (in development). No text-heavy 120 Hz
  phone-class UI ships on it. Zed does **not** use Vello (custom GPUI
  rasterizer).

### Gaps that matter less for Expose than they would elsewhere

- **LCD/subpixel text:** moot — LLP 0006 mandates grayscale AA only, and
  target panels are 400+ ppi OLED. Vello's grayscale-only, vertical-hint
  rendering is close to our mandated config; Skia's subpixel machinery is
  capability we've already decided not to use.
- **Low-DPI hinting quality:** moot at 400+ ppi.
- **Arbitrary-content long tail:** the Exact opcode stream (LLP 0141) is a
  constrained, known scene vocabulary — closer to Impeller's "bounded
  shader space" situation than to a browser's arbitrary content. This
  shrinks Skia's edge-case advantage for the *primary* tier (Chromium
  covers the web tier with its own Skia regardless).

### Gaps that still bite

- **HDR / wide gamut:** Vello has a color-managed API direction (`color`
  crate) but no shipped wide-gamut/HDR pipeline; Skia runs Android's
  actual HDR pipeline (PQ/HLG, gainmaps, SMPTE 2094-50) and is investing
  further. For a phone OS this matters for photos/video/camera — though
  much of it can live at the compositor/display-pipeline level rather than
  in the 2D renderer. Needs an explicit owner either way.
- **Conflation-free AA** in sparse strips (system UI has lots of abutting
  opaque shapes).
- **API stability:** sparse strips is 0.0.x with a still-settling API
  split (`AnyRender` vs `imaging`, Q1 2026).

### The coupling the April analysis didn't price: wgpu

Exact's RFC 0115 chose **wgpu** for the kernel GPU service, explicitly
citing "vello is wgpu-native" as a consumer. Skia does not run on wgpu
(it drives Vulkan directly). So the two candidate stacks are not
symmetric:

- **Skia path:** two GPU stacks in the renderer host process family —
  Skia's Vulkan context *plus* wgpu for the LLP 0115 GPU service (games
  per LLP 0075 also use wgpu) — sharing devices/queues/memory budgets
  across an FFI boundary, in a ~2 MLoC C++ island inside an otherwise
  Rust stack.
- **Vello path:** one GPU stack (wgpu) shared by UI rendering, the GPU
  service, and Exact's (design-stage) Linux renderer — but resting on
  wgpu's Vulkan backend on Adreno/Mali, exactly where wgpu has the least
  production mileage (Firefox hadn't shipped WebGPU on Android as of
  mid-2026).

Also note the cross-repo tension: Expose LLP 0016 says Skia/Vulkan;
Exact's RFC 0115 / LLP 0352 designate a "vello-class" shared backend for
Exact-native scenes. These are reconcilable (bring-up vs endpoint) but no
document currently says which renderer the *production* Expose Exact host
uses. This LLP now flags that as the open item; the empirical plan below
is how it gets closed.

### Two compounding facts (added 2026-07-26, post-review discussion)

**Investment asymmetry is the main strategic fact.** Skia: a dedicated
Google team, roadmap driven by Chrome + Android — pointed directly at our
GPUs and use case. Vello: ~4–6 core people, majority at Canva, whose
sponsorship vector is web/WebGL/CPU, not Android/Vulkan. (Exception: the
Linebender *text* stack — HarfRust/skrifa/ICU4X/Parley — is well funded,
largely by Google Fonts + NLnet. It's the GPU renderer's mobile path that
has no sponsor.) Practical meaning: adopting Vello for Expose means
becoming the primary funder/maintainer of Vello-on-mobile-GPUs — a
staffing decision, not a library pick. "Track Vello" therefore mostly
means tracking whether its mobile path gains a sponsor.

**Momentum evidence (measured 2026-07-26).** Repo/registry data and a
qualitative sweep, to answer "is Linebender a train losing steam?":

- *Linebender output is at an all-time high, not declining.* vello 2026-H1
  = 256 commits (highest half-year ever); parley 2026-H1 = 116 commits /
  29 authors (both records); 10 vello-family release tags in the first
  5.5 months of 2026; crates.io 90-day download slopes strongly up
  (vello_cpu +151%, parley +74%, vello +105%) while skia-safe is flat
  (+12%, and only 20% of its lifetime downloads are recent vs 57–80% for
  the vello crates). vello's reverse-dependency count (57) already
  matches skia-safe's (55) despite a 5-year head start for the latter.
- *But the energy moved off the original bet.* Sparse strips vs the
  classic GPU-compute crate: 220 vs 20 commits in 2026-H1; 28 vs 0 in
  July 2026. The compute renderer — the architecturally radical part —
  is in maintenance; what's thriving is a CPU-first/hybrid renderer
  shaped by Canva's web-editor needs (downlevel GPUs, WebGL). Canva
  authors now dominate the contributor list (~5 FTE-equivalents incl.
  Levien and McNab; first Canva commit lands the same week sparse_strips
  appears). Funding is again single-patron (Google→Canva) plus two NLnet
  Parley grants; comms cadence dropped monthly→quarterly; no 1.0 or API-
  stability roadmap exists (sparse strips is 0.0.x, vello_api self-
  describes as short-term-experiments only).
- *Adoption is real but confined to pre-1.0 Rust projects.* Servo deleted
  raqote and is Vello-only for canvas (Mar 2026); Dioxus 0.7 shipped
  Dioxus Native on Blitz/Vello; Bevy adopted Parley (text, not renderer);
  Slint has a community feature request, no commitment; Zed still
  bespoke. Zero mainstream-product adoptions. Xilem — the GUI layer — is
  the genuinely slow car: no release since Oct 2025, still self-described
  alpha.
- *The Rust text/font layer is a separate, faster train.* Chrome shipped
  fontations/skrifa for all font parsing and deleted FreeType from Blink
  (Chrome 145); Google funds that stack independent of Linebender's
  renderer; HarfRust is at parity but not yet in Chrome (pixel-identical
  rebaseline required). Betting on Rust text plumbing is now the
  consensus industry direction; betting on the Rust renderer is not.
- *Skia/Graphite is executing on schedule at planetary scale.* Mac
  default 2025, Windows default in Chromium builds 2026, Android
  trailing; ~78 commits/week steady; Skia itself is absorbing Rust
  components (skrifa inside Skia's font path). The weak link is the
  boarding ramp, not the train: rust-skia is ~one maintainer
  (~85–90% of commits) with flat activity, and Graphite bindings remain
  a single-contributor exploration (Jan 2026, unlanded).

Net: Vello is not losing steam — it is gaining steam *toward a different
destination* (web/CPU/downlevel), with nobody funded to drive it toward
mobile GPU. The "wrong train" risk for Expose is misdirection, not
abandonment. Meanwhile the appealing "Rust instead of C++" property is
partially separable: the text/font layer (skrifa/ICU4X/Parley-class) is
winning industry-wide and usable with Skia, without betting the
rasterizer.

**Chromium ships on Expose (LLP 0016), which tilts everything further
toward Skia.** (1) Chromium statically links its own Skia, so a Vello
system renderer never yields a Skia-free OS — the "pure Rust stack, no
C++ island" upside was already foreclosed by the browser decision; we'd
ship both renderers. (2) Skia's treadmill costs are partially sunk: the
Chromium port already commits us to vendoring, building, and tracking
Skia, and builds in-house expertise. (3) Chrome's Graphite-on-Vulkan
Android rollout means our Chromium port doubles as a zero-cost
Graphite-on-Turnip proving ground for the eventual Ganesh→Graphite
migration, and Chromium's GPU process hardens Turnip in Skia-shaped ways.
(4) Web text renders via Skia's text stack regardless; a Linebender-text
system UI would mean two subtly different glyph rasterizers on one
screen.

**Consequence for the recommendation below:** Skia (Ganesh bring-up →
Graphite endpoint, Chromium as testbed) is the *presumptive production*
renderer, not merely the bring-up one. Vello demotes from "candidate
replacement" to "watch + cheap probe": E2 remains worth running because
it is cheap and its wgpu-on-Turnip validation is needed for RFC 0115 /
LLP 0075 anyway, but its framing is pricing the Rust option, not a live
bake-off. The promotion gates below stand, with the investment question
added: promotion additionally requires a credible external sponsor for
Vello's mobile path (or an explicit Expose staffing commitment to it).

### Build-time cost (measured 2026-07-27): a non-factor

One sometimes-cited Vello advantage is avoiding Skia's C++ build. Measured
on an M5 Max (18 cores), clean debug builds of a minimal consumer crate:
vello 0.9 + wgpu (219 crates) 1m 51s; vello_cpu (sparse strips, 72 crates)
13s; skia-safe from prebuilt binaries 26s; skia-safe **built from C++
source** with `vulkan` + `textlayout` (HarfBuzz/ICU included) 2m 36s.
Incremental rebuilds after touching the leaf crate are ~0.5–2s in every
configuration — Skia is a static lib you never edit, so the day-to-day
loop is identical. The from-source cost is paid only per Skia version
bump or feature/target change, and caching the built library (sccache or
artifact cache on the builder fleet) reduces it to the prebuilt case.
The real Skia build cost is not minutes but *toolchain surface*: gn,
ninja, python, clang, NDK wrangling for the phone target — complexity
already priced into "own the boarding ramp" above. Build time itself
should carry ~zero weight in the renderer decision.

### Risk symmetry, stated plainly

Skia's risks are **known and bounded**: shader jank on Ganesh (structural,
mitigable by OS-managed pipeline caching, properly fixed only by a
Graphite migration whose Rust bindings don't exist yet); a milestone-
rebase treadmill; a C++ island. Vello's risks are **unmeasured**: nobody
— including Linebender — knows how it performs on our exact GPUs, and its
roadmap is steered by a sponsor with orthogonal priorities. Unmeasured
risk is the kind a cheap experiment converts into known risk.

### Do we need empirical experiments? Yes — two, and they're cheap because they're mostly already planned

**No experiment needed** (paper facts suffice): text-stack completeness
(Skia wins today; Parley/HarfRust is credible but younger), HDR gap,
binary size, build cost, governance, API stability. Don't spend bench
time confirming these.

**Experiment E1 — instrumented Skia bring-up (already sequenced work).**
The LLP 0058 / LLP 0087 Gate 1 item "Skia/Vulkan basic rendering on
Turnip" should be executed with measurement discipline rather than as a
smoke test: 3–4 canonical scenes (scrolling text list; overdraw-heavy
animated shadows/blur; many-path vector scene; full-screen image
compositing) driven from the Exact opcode boundary, reporting p50/p95/p99
frame times per LLP 0354 conventions, cold-start vs warm pipeline-cache
jank explicitly measured on Adreno 722/Turnip (Pink or Clear bench
units). This costs almost nothing beyond the bring-up we already planned
and produces the baseline everything else is judged against.

**Experiment E2 — Vello probe on the same rig (the new information).**
Same scenes, same device, same opcode boundary: `vello_hybrid` (primary
candidate) and Vello Classic (secondary), via wgpu/Vulkan on Turnip.
Record correctness first (clip layers, conflation artifacts on abutting
opaque shapes, glyph output at our LLP 0006 config), then frame times and
memory. Nobody on earth has published this measurement; it is the single
highest-information experiment available, it doubles as validation of
wgpu-on-Turnip for RFC 0115 and LLP 0075, and with scenes reused from E1
it is days, not weeks.

**Explicitly deferred:** power/thermal comparison (needs the LLP 0055
harness); anything on Pixel 10 PowerVR (no viable driver path yet, LLP
0124); vello_cpu as a deterministic software/test backend for the Exact
host (cheap, useful for CI goldens, zero device dependency — worth a
ticket, not a gate).

**Sequencing:** E1/E2 belong at the moment compositor bring-up first
produces GPU frames — not before (today the entire stack renders through
minifb software paths; there is no rig to run them on) and not after
Skia integration deepens past the opcode boundary.

### Revised recommendation (supersedes "Recommendation" above)

1. **Keep the LLP 0016 decision, re-scoped:** Skia (Ganesh/Vulkan via
   skia-safe) is the bring-up renderer — fastest proven path to first
   light on Turnip and to shipping. Treat it as *disposable by
   construction*: the renderer lives behind the Exact opcode boundary
   (LLP 0141) and nothing renderer-specific may leak into the opcode
   contract (effect semantics, text metrics, AA behavior). The opcode
   boundary is the strategic hedge that keeps this decision reversible;
   guard it accordingly.
2. **Re-point "track Vello" at sparse strips** (`vello_hybrid` +
   `vello_cpu` + glifo), not Classic. Measurable promotion gates:
   (a) filters and glyph caching non-experimental in sparse strips;
   (b) E2 shows p99 frame times within ~20% of the E1 Skia baseline on
   the canonical scenes on Adreno 722; (c) no disqualifying conflation
   artifacts in system-UI-class scenes; (d) an owned answer for HDR
   (renderer-level or compositor-level).
3. **On the Skia side, plan the Graphite question, don't drift into it.**
   If Skia is still the renderer when Ganesh's deprecation starts to
   bind, the choice is co-funding rust-skia Graphite bindings vs a
   project-owned C++ shim — decide then, with E1 jank data in hand.
4. **Run E1 and E2 back-to-back at first-GPU-frames time** and record
   results in this LLP. If E2 embarrasses the paper analysis in either
   direction, revisit LLP 0016 then — with data, once, instead of
   re-litigating on vibes quarterly.

## Display protocol: Wayland vs direct rendering

### What is Wayland?

Wayland is a display protocol that defines how apps communicate with the compositor. An app renders a frame into a GPU buffer, hands the buffer to the compositor via Wayland's protocol (IPC over Unix sockets, buffer passing via file descriptors), and the compositor composites all app buffers together and presents the result to the display. Wayland replaced X11, the previous Linux display protocol from the 1980s.

### Why Wayland exists

On a desktop Linux system, you have untrusted apps from many sources that need to share a screen. They need a protocol to:
- Negotiate screen space (windows)
- Hand off rendered buffers safely
- Route input events to the right app
- Isolate apps from each other (unlike X11, where any app could spy on any other app's input)

### Why Wayland may not be right for Expose

Expose is not a desktop Linux distribution. We control the primary app
framework (now Exact under LLP 0141) and the compositor. Wayland's design
assumptions don't match our situation:

**Overhead Wayland adds:**
- **IPC per frame.** Every frame from every app crosses a Unix socket to reach the compositor. At 120Hz with multiple apps, that's a lot of IPC.
- **Buffer handoff.** Apps allocate GPU buffers, render into them, then pass file descriptors to the compositor. The compositor imports those buffers. This involves kernel-level dmabuf operations per frame.
- **Double compositing.** The app renders its content (pass 1), then the compositor composites all app buffers into the final frame (pass 2). Two GPU submissions instead of potentially one.
- **Synchronization overhead.** Fence passing between app and compositor to coordinate GPU work.
- **Protocol overhead.** Wayland messages are small but they add latency to the critical path.

**What direct rendering could look like:**

If the Expo app framework and the compositor are tightly integrated (same process or shared memory), we could:
- **Skip the IPC.** App rendering and compositing happen in one unified pipeline.
- **Render in a single pass.** The compositor understands the Expo scene graph directly and renders system UI + app content in one GPU submission. This is essentially how iOS's Core Animation works — the compositor doesn't see opaque buffers, it sees a tree of layers.
- **Eliminate buffer copies.** No dmabuf handoff, no buffer import. The compositor and app share the same GPU memory.
- **Tighter input → render coupling.** Touch input can modify the scene graph and trigger a re-render without crossing process boundaries.

**iOS's approach (for reference):** iOS has no display protocol. Core Animation is both the app's rendering API and the compositor. Apps submit a layer tree (not a rendered buffer), and the compositor renders everything in one pass. This is a major reason iOS feels smoother than Android — the entire rendering pipeline is unified.

### The hybrid approach

Expose likely needs two paths:

1. **Fast path (Expo apps):** Direct rendering. The Expo framework renders into the compositor's scene graph, no IPC, no buffer handoff. This is the iOS model. This is where we spend our optimization effort.

2. **Fallback path (standalone binaries, terminal):** A Wayland-compatible interface for apps that aren't part of the Expo framework. These apps render to buffers and hand them off. This path is slower but provides isolation and compatibility.

The fast path is what most users experience most of the time. The fallback path exists for the long tail.

### Recommendation

**Design the compositor around direct rendering for Expo apps.** Use a Wayland-compatible interface as a secondary path for non-Expo apps. Don't adopt wlroots or Smithay as the foundation — design the compositor around the fast path first, then add Wayland compatibility as a feature.

This is a bigger engineering effort than starting from wlroots, but it's aligned with the performance principle (LLP 0004): if we control both sides of the interface, the interface may not need to exist.

## Compositor requirements

These are non-negotiable for an iOS-quality experience:

1. **Frame-perfect vsync at 120Hz.** Every frame must hit its 8.3ms deadline. Missed frames are immediately perceptible.
2. **Sub-16ms touch-to-pixel latency.** Touch input must be processed, the frame must be rendered, and the result must be on screen within one frame. iOS achieves this; Android often doesn't.
3. **Interruptible animations.** If the user touches during an animation, the animation must respond immediately — not finish and then accept input.
4. **System gesture recognition.** Swipe from edge (back), swipe up (home), swipe down (notifications) must be handled at the compositor level, before apps see the input.
5. **Smooth app transitions.** App open/close/switch animations are compositor-driven, not app-driven. This is how iOS achieves consistent transition quality.
6. **Single-pass rendering for Expo apps.** The compositor should understand the Expo scene graph and render system UI + app content together, not composite pre-rendered buffers.

## GPU driver readiness on target hardware

This is the single biggest feasibility risk for the graphics stack.

### Nothing Phone (Qualcomm Snapdragon)

- **GPU:** Adreno (generation depends on specific model)
- **Mesa driver:** Turnip (Vulkan), Freedreno (OpenGL)
- **Status:** Turnip has made excellent progress. Vulkan 1.3 conformant for several Adreno generations. Active development.
- **Risk level:** Medium. Turnip is the most mature mobile Vulkan driver in Mesa, but may have gaps in specific extensions or performance compared to Qualcomm's proprietary driver.

### Google Pixel (Google Tensor / ARM Mali)

- **GPU:** ARM Mali (in Tensor SoC, which is Samsung Exynos-derived)
- **Mesa driver:** PanVK (Vulkan), Panfrost (OpenGL)
- **Status:** PanVK is less mature than Turnip. Vulkan conformance is partial. Panfrost (OpenGL) is more mature.
- **Risk level:** High. Mali Vulkan support in Mesa is a known weak spot. This may require falling back to OpenGL ES on Pixel initially, or waiting for PanVK to mature.

Newer Pixels with Qualcomm chips (if Google switches back) would use Turnip instead, which is in better shape.

### Validation plan (Phase 0)

1. Boot postmarketOS or similar on both target devices
2. Run Vulkan conformance tests (dEQP-VK) on each device's Mesa driver
3. Benchmark: render a non-trivial UI (scrolling list, animations, alpha compositing) via Skia+Vulkan
4. Measure frame timing, dropped frames, and touch-to-pixel latency
5. Compare against the same device running Android (to establish a performance baseline)

If Vulkan performance is within 80% of Android's OpenGL ES performance on the same hardware, that's sufficient to proceed. If it's significantly worse, we may need to contribute to Mesa driver development or adjust target hardware.

## Open questions

1. **Should the compositor use Vulkan directly or go through Skia?** The compositor itself (not app rendering, but the compositing step) could use raw Vulkan for maximum control over frame timing, or it could use Skia for consistency with the rest of the rendering pipeline.

2. **HDR and wide color gamut.** Modern phone displays support HDR and P3 color. How does this interact with the Vulkan + Skia stack? Skia has some HDR support; Wayland's HDR protocol extensions are still maturing.

3. **Variable refresh rate.** Some displays support VRR (adaptive sync). Should the compositor target a fixed refresh rate or support VRR? VRR can save battery when the screen content isn't changing.

4. **Shader pre-compilation.** Flutter's Impeller solves jank from runtime shader compilation by pre-compiling everything. Should Expose adopt a similar strategy? Skia's Vulkan backend does some runtime shader compilation, which can cause first-frame jank.

5. **Video decode and camera preview.** These use dedicated hardware decoders (V4L2/VA-API) and need zero-copy paths to the compositor. How does this integrate with the Vulkan rendering pipeline?
