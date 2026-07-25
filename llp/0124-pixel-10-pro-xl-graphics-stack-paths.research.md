# LLP 0124: Pixel 10 Pro XL Graphics Stack Paths

**Type:** Research
**Status:** Draft
**Systems:** Graphics, Hardware, Device Support
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-14
**Revised:** 2026-07-25 (app-framework direction reconciliation)
**Related:** LLP 0002, LLP 0003, LLP 0011, LLP 0016, LLP 0058, LLP 0059, LLP 0063, LLP 0087, LLP 0091, LLP 0105, LLP 0108, LLP 0141, LLP 0144

## Summary

This document answers two closely related questions:

1. **What graphics stack does the stock Pixel 10 Pro XL appear to use?**
2. **What would a viable Pixel graphics stack for Expose actually have to look like?**

The short answer is:

- stock Pixel clearly uses a **PowerVR vendor graphics stack** on top of Android's standard graphics architecture
- a viable Expose Pixel path is **not** "reuse whatever stock Android does"
- the real target would be a **Linux-native Vulkan-capable PowerVR stack** that can support Expose's own compositor, Skia-backed app rendering, and standard Linux buffer / display primitives

As of **2026-04-14**, the public evidence still supports the repo's current negative prior:

- the Pixel 10 Pro XL exposes `ro.hardware.egl=powervr` and `ro.hardware.vulkan=powervr`
- public Android docs describe the stock architecture as **surface producers -> BufferQueue -> SurfaceFlinger -> Hardware Composer / gralloc**
- public Mesa and Linux kernel PowerVR documentation show active open-source work, but the published support story is still centered on other PowerVR cores, not the Pixel's documented **Imagination DXT-48-1536** path

So the honest answer today is:

- **stock Pixel graphics are real and shipping**
- **a clean Expose-native Pixel graphics stack is still a research problem**
- **a proprietary-blob probe may be useful, but it is not the same thing as having a sustainable Expose graphics answer**

> **2026-07-25 direction note:** The hardware, driver, and viability research
> remains useful, but LLP 0141 supersedes the April app-framework examples.
> Exact is the primary application framework and runtime. The primary path is
> an Exact producer through Exact's kernel protocol and a supported Expose
> renderer host into the LLP 0008 layer/compositor contract. Expo/React
> Native/Fabric is a conditional compatibility tier only when a release elects
> and claims it. This graphics research does not select Exact Native system-UI
> process placement, recovery, or motion; those proposals remain non-operative
> in Draft LLP 0144.

## The Question Behind The Question

The repo already knows that the Pixel 10 Pro XL is risky as a graphics target. But "Pixel graphics are risky" is still too vague to guide good engineering choices.

The useful question is narrower:

> **If Expose ever did have a credible Pixel graphics story, what exact stack would that be?**

Without answering that precisely, the project risks conflating four very different things:

- stock Android graphics working on the device
- a vendor-blob bring-up probe
- a Linux-native open graphics path
- a genuinely maintainable Expose graphics target

Those are not equivalent.

## Evidence Base

This document synthesizes four kinds of evidence:

1. **Direct device findings already in the repo**
2. **Existing Expose LLP decisions and planning docs**
3. **Official Android graphics documentation**
4. **Current official Mesa and Linux kernel documentation for PowerVR**

Where this document makes an inference rather than stating a directly observed fact, it says so explicitly.

## What Stock Pixel Appears To Use

### 1. Direct evidence on the actual device

LLP 0108 recorded two highly relevant stock properties on the connected Pixel 10 Pro XL:

- `ro.hardware.egl=powervr`
- `ro.hardware.vulkan=powervr`

That is the strongest direct evidence currently in-tree about the shipped GPU userspace stack.

It means the stock phone is not using Mesa's generic open Linux stack in the way Expose would want to. It is using a **PowerVR-specific vendor path** exposed to Android's EGL and Vulkan loaders.

### 2. What Android's stock graphics architecture is

Official Android graphics documentation describes the platform graphics model as:

- apps and framework code render into **surfaces**
- surfaces are backed by **BufferQueue**
- **SurfaceFlinger** is the system compositor
- **Hardware Composer (HWC)** and **gralloc** handle composition offload and graphics buffer allocation

In Android's own terminology, everything renders onto a surface, SurfaceFlinger consumes the visible surfaces, and HWC / gralloc form the hardware-facing half of the pipeline.

So the most defensible stock-Pixel picture is:

```text
App / framework rendering
  -> Surface / BufferQueue
  -> SurfaceFlinger
  -> HWC / gralloc
  -> display

with vendor PowerVR EGL / Vulkan userspace below the Android graphics framework
```

### 3. What is still not directly proven from the repo

The repo does **not** currently contain enough analyzed live evidence to prove exactly which internal SurfaceFlinger render-engine backend this specific device uses at runtime in every mode.

Current AOSP code does show that SurfaceFlinger has a **Skia RenderEngine** with backend-specific implementations, so the unresolved point is the exact runtime/backend choice on this unit, not whether the Android graphics stack has Skia-backed composition machinery at all.

Important distinction:

- **directly proven:** the device exposes `powervr` EGL and Vulkan hardware properties
- **well-supported by AOSP docs:** SurfaceFlinger + HWC + gralloc architecture
- **not yet directly proven on this unit from committed artifacts:** the exact mix of GL- versus Vulkan-backed composition paths inside Android's own framework on this device

That uncertainty is not important for Expose's architecture decision, but it is important for making claims honestly.

## Why Stock Pixel Graphics Do Not Automatically Transfer To Expose

This is the core architectural point.

Expose's v1 graphics plan is:

- **Vulkan** as the primary GPU API
- **Skia over Vulkan** as the initial rendering engine
- a **custom Expose compositor**
- the standard **Linux DRM/Mesa** GPU access model
- no restartable GPU daemon and no Android graphics stack as the substrate

That means a viable Pixel answer for Expose is **not**:

- "the Pixel already has graphics, therefore graphics are solved"
- "just reuse SurfaceFlinger"
- "just keep Android's vendor graphics middleware under Expose forever"

Those would answer the wrong question.

Expose does not need "pixels on a screen somehow." It needs a stack that can support:

- Expose's compositor contracts
- Skia-backed app rendering
- a buffer/native fallback for clients outside the primary Exact path
- normal Linux display and buffer primitives
- release-to-release maintenance without the whole device being a fragile one-off

## What A Viable Expose Graphics Stack On Pixel Would Actually Look Like

### 1. Kernel and display foundation

At minimum, the Pixel would need a Linux-side graphics and display substrate that can support:

- a working display pipeline with DRM/KMS
- atomic modesetting
- fence-based synchronization
- dma-buf buffer sharing
- power-management interactions that do not immediately destabilize suspend / resume
- a GPU kernel interface that userspace can submit work through reliably

This is broader than "the panel lights up." It is the hardware-facing base needed for a real compositor.

### 2. A real PowerVR userspace rendering path for this GPU

The Expose-compatible GPU path would need to provide:

- a Vulkan implementation that can enumerate the Pixel GPU cleanly
- reliable shader compilation and command submission
- enough Vulkan support for Skia's Vulkan backend to initialize and render correctly
- enough buffer and synchronization integration for the compositor and apps to share images cleanly
- behavior stable enough for repeated present, not just one-off demos

Per LLP 0059, the practical floor is **Vulkan 1.1 capability** with no assumption of Adreno-specific extensions.

### 3. Expose's own compositor on top of that path

If the GPU path exists, Expose would still need to run its own graphics architecture on top:

- a Vulkan compositor
- Expose's layer / surface transaction model from LLP 0008
- primary app rendering through `Exact producer -> Exact kernel protocol ->
  Expose renderer host -> Skia/Vulkan -> GPU`
- Wayland-compatible fallback for standalone binaries and other buffer clients

That is the real "Pixel graphics works for Expose" moment.

It is **not** enough that Android's graphics stack continues to work.

### 4. The minimum viability bar

A credible Pixel graphics stack for Expose would need to clear all of the following:

1. `vulkaninfo` works on the target Expose kernel / userspace stack
2. a simple Vulkan triangle renders correctly
3. a repeated present loop stays stable
4. Skia/Vulkan basic rendering works
5. the Expose compositor can present repeatedly without corruption, hangs, or obvious leaks
6. interactive shell primitives work at least at the LLP 0087 Gate 2 level:
   - touch
   - drag
   - list scroll
   - keyboard
   - home gesture
7. suspend / resume and display re-init do not wedge the GPU path
8. thermals and performance are good enough that this teaches Expose something real rather than just producing a lab demo

Anything below that is still a probe, not a viable device graphics story.

## Plausible Stack Shapes

There are several stack shapes that could exist on paper. They are not equally good.

### Path A: Open Linux-first PowerVR stack

This is the **best** answer if it exists.

It would look like:

```text
Expose apps / compositor
  -> Skia + Vulkan
  -> open Linux userspace driver for the Pixel's PowerVR GPU
  -> Linux kernel graphics / display stack
  -> display
```

Properties:

- aligns with LLP 0002, LLP 0003, LLP 0059, and LLP 0063
- gives Expose a truthful non-Qualcomm graphics result
- is potentially maintainable and upstreamable
- actually tests the graphics architecture Expose intends to ship

This is the answer the project would want to promote.

### Path B: Proprietary PowerVR blob on Linux as a bounded probe

This is the **expedient research** answer.

It would look like:

```text
Expose compositor / Skia / Vulkan
  -> vendor PowerVR userspace blob
  -> Linux kernel + compatibility glue
  -> display
```

The compatibility glue here is the dangerous part. Inference from Android's published architecture:

- vendor userspace likely expects Android-flavored buffer allocation and synchronization conventions
- it may depend on Android-oriented loader, ABI, allocator, or protected-content assumptions
- getting it to run in a normal glibc/Linux environment may require awkward shims

Possible benefits:

- may get pixels on screen faster
- may answer "is the hardware basically capable of running Expose's renderer?"

Costs:

- weak maintenance story
- unclear redistribution / licensing story
- weak upstream story
- validates "Expose plus a blob" rather than "Expose on a credible Linux graphics stack"

Per LLP 0087, this can be useful as a **tightly bounded feasibility probe**, but it should not quietly become the default answer.

### Path C: Reuse Android graphics substrate long-term

This is the **misleading** answer.

Examples:

- keeping SurfaceFlinger or large parts of Android graphics middleware as the long-term substrate
- treating the Android graphics stack as a permanent hidden dependency under Expose

Why this is a bad answer:

- it conflicts with Expose's own graphics architecture
- it splits the project into "real graphics stack" versus "Pixel exception stack"
- it teaches the compositor the wrong lessons
- it makes release engineering and debugging much harder

This is exactly the kind of architectural concession LLP 0087 warns against.

### Path D: Software Vulkan or GL-only fallback

This is acceptable only for debugging, not as a real phone answer.

Examples:

- `lavapipe`
- a purely OpenGL ES bring-up path
- any stack that cannot honestly satisfy the project's Vulkan-first contract

These may be useful to:

- validate userspace boot
- test basic compositor control flow
- catch portability issues in the Expose codebase

But they do **not** count as a credible Pixel graphics story for a full phone OS.

## What The Public Open-Source PowerVR Story Looks Like Right Now

As of **2026-04-14**, the public upstream picture still looks materially incomplete for the Pixel 10 Pro XL.

### 1. Mesa PowerVR

Mesa's official PowerVR documentation says:

- the Mesa PowerVR driver is an **open-source Vulkan driver**
- it starts with PowerVR GPUs based on the **Rogue** architecture
- it is conformant to **Vulkan 1.0 on BXS-4-64**
- other GPUs may still require `PVR_I_WANT_A_BROKEN_VULKAN_DRIVER=1`
- current active-development hardware listed in the docs is centered on **AXE**, **BXM**, and **BXS** parts, with **GX6250** listed as partially supported
- the driver also ships a **`drm-shim`** for offline testing and compiler / control-stream work, which is useful for lab experiments but not a substitute for real device support

The key negative fact is what the public docs do **not** say:

- they do **not** list the Pixel 10 Pro XL's documented **DXT-48-1536**

That is not proof that support is impossible. But it is strong evidence that the public open userspace story is **not yet an obvious drop-in match** for this Pixel.

### 2. Linux kernel PowerVR documentation

Current Linux kernel documentation for the Imagination PowerVR driver lists support for:

- `AXE-1-16M`
- `BXS-4-64 MC1`

Again, the important negative fact is:

- the published kernel documentation does **not** identify `DXT-48-1536` as a supported target

That raises the obvious concern that both the kernel and userspace halves of the open stack may still require substantial enablement work for this exact device.

### 3. What this most likely means

The best current inference is:

- Google clearly ships a working proprietary PowerVR path on the stock Pixel
- that does **not** imply the same GPU is already well covered by the public Mesa + upstream-kernel stack
- therefore the repo's current negative prior remains justified

That is why LLP 0105 is written as a bounded gate rather than an optimistic assumption.

## What "Good Enough" Would Mean For Expose

For this project, "good enough" does **not** mean:

- one demo works once
- `vulkaninfo` prints something
- the stock vendor blob can be coerced into drawing a triangle

It means the stack is good enough that Expose can honestly build on it without distorting the primary architecture.

Concretely, a Pixel graphics path becomes interesting only when it can support:

- Expose's compositor and app renderer on the normal Vulkan-first design
- stable repeated presentation
- Skia-backed text and UI primitives
- shell interactivity
- suspend / resume survival
- enough maintainability that fixing the next bug does not require black-box archaeology every time

That is the threshold between "probe" and "device program."

## Recommended Project Stance

### 1. Keep the architectural target clear

The target Pixel answer should remain:

- **Linux-native**
- **Vulkan-first**
- **Skia-compatible**
- **compatible with Expose's own compositor**

That is the stack worth promoting if it proves real.

### 2. Allow a proprietary probe only if it is explicitly labeled as such

If the project chooses to test a proprietary PowerVR path, it should be framed as:

- a bounded feasibility probe
- evidence-gathering for the GPU
- not proof that Pixel graphics are solved

The output of that experiment should be recorded separately from the open-path result.

One useful refinement to LLP 0105 would be to distinguish:

- `Open path advances`
- `Blob path only`
- `Open path blocked`

That would prevent ambiguity about what kind of success actually occurred.

### 3. Do not bend Expose around a weak Pixel path

The Pixel is allowed to fail the graphics gate.

If the Pixel requires:

- long-term Android-specific graphics substrate reuse
- a GL-only fork of the renderer contract
- permanent blob-only graphics with no realistic maintenance path

then the honest answer is still `Park` or `Drop for now`, even if a few demos render.

## Bottom Line

Stock Pixel graphics and Expose Pixel graphics are different questions.

Stock Pixel likely looks like:

```text
Android apps / framework
  -> surfaces / BufferQueue
  -> SurfaceFlinger
  -> HWC / gralloc
  -> vendor PowerVR stack
  -> display
```

A viable Expose answer would instead look like:

```text
Expose apps / compositor
  -> Skia + Vulkan
  -> Linux-native PowerVR-capable userspace driver
  -> Linux kernel graphics / display stack
  -> display
```

The first stack clearly exists today.

The second stack is the one Expose actually needs, and as of **2026-04-14** it still appears to be a real research problem rather than an available foundation.

## Open Questions

1. What is the exact architectural relationship between the Pixel's documented `DXT-48-1536` GPU and the PowerVR hardware families currently listed in Mesa's public docs?
2. Can the stock Pixel vendor PowerVR Vulkan userspace be exercised in a normal non-Android Linux environment with a bounded and maintainable shim, or is it too Android-specific to be useful outside feasibility probing?
3. What exact kernel interfaces would be required to expose this GPU cleanly to a Linux-native Vulkan userspace path?
4. If the open path is blocked, is a blob-only Pixel result still strategically useful enough to justify continued graphics effort, or should Pixel be kept primarily for boot / AVB / security work?

## Sources

Repo sources:

- LLP 0108: [Pixel 10 Pro XL Initial Stock Findings](./0108-pixel-10-pro-xl-initial-stock-findings.research.md)
- LLP 0105: [Pixel 10 Pro XL Parallel Bring-Up](./0105-pixel-10-pro-xl-parallel-bring-up.plan.md)
- LLP 0087: [Secondary Target GPU Strategy](./0087-secondary-target-gpu-strategy.research.md)
- LLP 0002: [Expose OS Architecture](./0002-expose-os-architecture.rfc.md)
- LLP 0003: [Graphics Stack Research](./0003-graphics-stack.research.md)
- LLP 0059: [Broad Device Support Strategy](./0059-broad-device-support-strategy.plan.md)
- LLP 0141: [Exact as Primary UI Framework](./0141-exact-primary-ui-framework.decision.md)
- LLP 0144: [Exact Native System UI Architecture](./0144-exact-native-system-ui-architecture.decision.md)

Primary external sources, accessed 2026-04-14:

- Android Graphics Overview: <https://source.android.com/docs/core/graphics>
- Android Hardware Composer HAL: <https://source.android.com/docs/core/graphics/implement-hwc>
- Android OpenGLRenderer configuration: <https://source.android.com/docs/core/graphics/renderer>
- Mesa PowerVR driver docs: <https://docs.mesa3d.org/drivers/powervr.html>
- Linux kernel PowerVR driver docs: <https://docs.kernel.org/gpu/imagination/index.html>
- AOSP SurfaceFlinger Skia RenderEngine header: <https://android.googlesource.com/platform/frameworks/native/+/refs/heads/main/libs/renderengine/skia/SkiaRenderEngine.h>
