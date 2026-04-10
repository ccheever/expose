# LLP 0064: Compositor-Driven System Signals — Prior Art Analysis

**Type:** Research
**Status:** Draft
**Systems:** Compositor, Power Management, Drivers, OS Architecture
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-09
**Related:** LLP 0002, LLP 0008, LLP 0030, LLP 0048, LLP 0060, LLP 0063

## Summary

LLP 0063 proposes using the compositor as an authoritative broadcaster of a system-wide "interaction mode" that drives drivers, schedulers, interrupt coalescing, and display policy. This raises an obvious question: **if this is such a good idea, why doesn't any existing operating system do it?**

This document surveys what existing mobile, desktop, and microkernel operating systems actually do, identifies the closest prior art, and explains the historical, architectural, and commercial reasons the full pattern has not been implemented elsewhere. The short answer is that the idea has fallen between the cracks of *who has the right incentives*, *who has the right control over the stack*, and *when the enabling technologies became available*. Exposé is in an unusual position on all three axes.

## The question

A compositor-driven system signal has several attractive properties:

- The compositor is the single point in the system that knows the exact interaction state at all times (touch down, animation running, static content, screen off).
- This signal is cheap to compute and broadcast.
- Every subsystem (drivers, scheduler, interrupt controller, display firmware) has different optimal behavior depending on interaction state.
- A single authoritative broadcast lets the entire system shift behavior coherently, rather than each subsystem inferring interaction state independently.

Given these benefits, the absence of this pattern in production operating systems is conspicuous. Each major OS either lacks the architectural preconditions, has the pieces but not the authority, or has the capability but keeps it proprietary.

## iOS: probably the closest existing architecture, but invisible

iOS is the strongest candidate for "an OS that already does this." Apple's software stack has the right shape:

- **Core Animation** owns animations, scroll physics, view hierarchy, implicit transitions, and frame scheduling. It is far more than a compositor — it is the central authority for visual state on iOS.
- **UIKit / AppKit** route touch input and gestures through Core Animation's runloop.
- **QuartzCore** and the display server work closely with display firmware on Apple Silicon.
- **Apple Silicon** has co-designed power management (proprietary C-states, coordinated GPU/CPU/DRAM power domains, and a dedicated Display Coprocessor — DCP — that runs Apple-signed firmware and coordinates display timing with the SoC power domains) that can respond to software hints with very low latency.

Multiple behaviors observable on iOS devices strongly suggest there is some form of system-wide interaction signal:

- **Scroll-aware CPU boost.** Scrolling immediately raises CPU frequency and GPU clocks, then they drop the moment the finger lifts.
- **LTPO refresh rate coordination.** ProMotion displays shift between 10 Hz and 120 Hz on iPhone Pro (1 Hz and 120 Hz on iPad Pro M4+) with no visible lag, responding to both content (video cadence) and interaction state.
- **Sub-millisecond wake-from-lock.** First-touch wake appears to trigger simultaneous power-up across CPU cluster, GPU, display, and input subsystems. This is hard to achieve without a unified signal.
- **Thermal coordination.** Under thermal pressure, iOS degrades gracefully and coherently — scroll physics, animation frame rate, and background work all back off together, suggesting a common policy input.

**Why this does not help Exposé directly:**

1. Apple publishes essentially nothing about these internals. There are no public protocol descriptions, no exported APIs, no developer documentation beyond the framework-level abstractions.
2. The architecture is tightly coupled to Apple Silicon's hardware capabilities. Apple's DCP, power management unit, and interrupt controller are custom silicon that non-Apple SoCs do not have. Even if Apple published the design, most of the latency properties depend on hardware that Exposé cannot use.
3. Apple has no incentive to publish. This is a durable competitive advantage.

**Conclusion:** iOS is the best-known existence proof that the architecture works, but it is an unobservable existence proof. It validates the concept without providing any implementation leverage.

## Android: has the pieces, lacks the authority

Android has each of the ingredients of a compositor-driven system signal, but they do not combine into a unified authority.

### What Android has

- **SurfaceFlinger** — the compositor. Owns buffer composition and display timing.
- **Choreographer** — a frame-timing utility that apps use to schedule rendering to vsync.
- **WindowManager** — owns window layout and touch routing (part of system_server).
- **InputDispatcher** — routes touch events from the kernel's input subsystem to the focused window.
- **ADPF (Android Dynamic Performance Framework)** — introduced in Android 12. Lets apps and frameworks hint at workload type (e.g., `CPU_LOAD_UP`, `POWER_EFFICIENCY`) and register performance sessions with target durations.
- **PowerHAL / power management subsystem** — accepts hints from the framework and applies them to CPU governors and thermal limits.

### Why it does not compose into the right pattern

1. **No single component has authoritative interaction state.**
   - Touch events enter the kernel via evdev and are delivered to InputDispatcher, not SurfaceFlinger.
   - Gestures are recognized per-app by the View system, not by the compositor.
   - Animations run in each app's own process, through `ValueAnimator` and `ObjectAnimator` — SurfaceFlinger only sees the resulting frames.
   - SurfaceFlinger composites pre-rendered buffers. It does not know *why* a frame changed or whether a user is actively interacting.

2. **ADPF is advisory, not authoritative.**
   - Apps voluntarily send hints. If an app forgets, stays silent, or uses an older API, the system has no information.
   - Hints target CPU scheduling and thermal policy — not drivers, not interrupt coalescing, not display refresh rate, not sensor polling, not network queueing.
   - The direction of the signal is wrong for this RFC's model: in Android, *apps tell the system*; in Exposé's proposal, *the compositor tells the drivers*.

3. **Drivers do not observe framework signals.**
   - Android driver code runs in the Linux kernel and in vendor HALs. It has no visibility into ADPF hints, SurfaceFlinger state, or WindowManager decisions.
   - Even if Google wanted drivers to observe a system signal, Google does not ship most Android drivers. Qualcomm, MediaTek, Samsung, and others do. Google cannot unilaterally require every OEM driver to participate in a new protocol.

4. **The Google Play / OEM / AOSP split fragments authority.**
   - AOSP defines the framework.
   - OEMs add their own launcher, WindowManager modifications, and driver stack.
   - Google Play Services adds its own background runtime.
   - No party controls the full vertical slice needed to wire compositor state to driver behavior.

**Conclusion:** Android has the individual components but cannot combine them into the architecture proposed in LLP 0063. The closest extant Android feature — ADPF — is a hint protocol flowing in the wrong direction, covering the wrong subsystems, and managed by an ecosystem that fragments authority across many companies.

## Linux (Wayland compositors): modular by design, which is the problem

Desktop Linux has the opposite problem from Android. The compositor is fully under the developer's control, but *the compositor is intentionally swappable*.

### The Wayland ecosystem

- **wlroots** (used by Sway and many minor compositors) — a library for building compositors, not a compositor itself.
- **Mutter** (GNOME) — GNOME Shell's compositor.
- **KWin** (KDE) — KDE Plasma's compositor.
- **Weston** — the reference Wayland compositor.
- **Others** — Hyprland, river, Cage, etc.

Each of these can be swapped freely. A user can install Sway today and GNOME tomorrow without changing anything below the compositor layer.

### Why this blocks the LLP 0063 architecture

1. **Drivers cannot depend on a specific compositor being present.** If `libinput` or a kernel driver assumed Mutter was running, it would break Sway users. Linux drivers are written to be compositor-agnostic.

2. **There is no stable protocol for broadcasting system-wide policy from a compositor.** Wayland protocols mostly concern per-client presentation (buffer handoff, input routing, clipboard). There is no equivalent of "everyone in the system observe this atomic variable that the compositor updates."

3. **Power management is historically a kernel concern on Linux**, managed by systemd, upowerd, TLP, auto-cpufreq, etc. These do not talk to the compositor. The compositor is one of many clients of the kernel's power interfaces.

4. **Linux desktop use cases do not create strong pressure to solve this.** Desktop Linux is overwhelmingly run on wall-powered hardware. Laptops get some benefit from power optimization, but nobody is suffering from 10-minute battery drain the way a phone user would. The pain that would drive this design does not exist.

### Where Linux is nonetheless relevant

- The **per-subsystem building blocks are strong**: eBPF, io_uring, NAPI (adaptive polling), IOMMU/VFIO, timerfd, eventfd, shared memfd, cgroups v2, PSI (Pressure Stall Information). The pieces of LLP 0063's architecture all exist.
- **NAPI** specifically is the closest prior-art primitive: a kernel-subsystem-level adaptive polling scheme that transitions between interrupt-driven and polling based on load. LLP 0063's per-subsystem adaptive signaling generalizes this pattern to non-network subsystems.
- **DRM/KMS** exposes enough low-level display control that a compositor can drive LTPO refresh rate and vsync timing. This capability is unusual — most OSes hide display timing behind abstraction.

**Conclusion:** Linux has the mechanism-level building blocks but lacks the policy layer because desktop Linux's modularity is actively hostile to a single authoritative compositor. Exposé can take the building blocks while discarding the modular compositor assumption.

## Fuchsia: clean architecture, different priorities

Fuchsia's architecture is the cleanest expression of "drivers and compositors are user-space components that communicate via well-typed protocols." In principle, Fuchsia could implement LLP 0063's signal broadcast extremely cleanly:

- Scenic (the compositor) could expose a FIDL protocol broadcasting interaction mode.
- Drivers, which are user-space components in Fuchsia's DFv2 model, could consume this protocol.
- The capability routing system could enforce that only the compositor can broadcast the signal.

So why doesn't Fuchsia do this?

1. **Fuchsia's design priorities are generality, composability, and security — not mobile power/latency.** The project's goals are around capability-oriented composition and safe component isolation. Cross-cutting performance signals were not part of the original design brief.

2. **Fuchsia's deployment context is consumer devices (Google Nest Hub smart displays), not phones.** Smart displays are plugged in, have constant compute load, and do not have duty cycles that reward this architecture.

3. **Scenic / Flatland is not privileged enough to broadcast system-wide policy.** Fuchsia does have privileged components (component manager, driver host), but Scenic is not among them in a way that would let it push a global mode signal to all drivers. Adding such a broadcast would require an explicit capability route from Scenic to every driver that consumes it — achievable, but a design choice Fuchsia has not made.

4. **Fuchsia does not ship a mainstream phone.** The architecture exists on paper, but there is no product pushing the design toward mobile-specific optimizations. Without deployment pressure, the pattern has no reason to emerge.

LLP 0060 documents why Exposé does not use Fuchsia as its foundation. The takeaway here is that even if Exposé *were* built on Fuchsia, the compositor-driven signal pattern would not come for free — it would still need to be designed and deployed.

## QNX and other microkernel RTOSes

QNX (Blackberry) is a microkernel RTOS widely used in automotive infotainment and industrial systems. It has strong driver isolation, good latency, and careful power management. Its architecture is in some ways the closest to LLP 0063's abstract shape: user-space drivers, message-passing IPC, deterministic scheduling.

However:

1. **QNX targets embedded systems with known, fixed workloads.** There is no "interaction mode" because the system is not reacting to an interactive user the way a phone does. The scheduling problems are different.
2. **QNX is proprietary and not used in phones at scale.** Blackberry 10 was the last mainstream phone OS built on QNX, and that is discontinued.
3. **QNX's power management is tuned for embedded duty cycles**, not phone duty cycles.

Other RTOSes (seL4, VxWorks, Integrity, Zephyr) similarly do not address the phone interactive-latency + power pattern that LLP 0063 targets.

## Windows and macOS (desktop)

Desktop operating systems face a milder version of this problem. Laptops benefit from power savings, but desktops do not, and both run on relatively uniform x86-64 hardware where aggressive sleep states are less impactful than on mobile.

- **Windows DWM (Desktop Window Manager)** composites application windows, but it does not drive driver behavior. Windows has a power management subsystem (Modern Standby, power plans, PPM) but it is controlled by the OS core, not the compositor.
- **macOS WindowServer / Quartz Compositor** owns more of the interaction pipeline than Windows DWM does — it is closer to iOS's Core Animation model — but Apple has not publicly tied WindowServer to driver-level coalescing policy.

Neither desktop OS has been under enough power pressure to implement the full LLP 0063 pattern. And Windows especially is constrained by a vast legacy driver ecosystem where a new system-wide signal protocol would face the same adoption problem Android faces.

## ChromeOS

ChromeOS has an interesting position: a Google-controlled Linux distribution targeted at laptops, with decent power-management discipline and a tightly controlled driver stack (Google ships most of the drivers, or at least reviews them for Chromebooks). It uses Wayland (via Exo) and Ozone for compositing.

ChromeOS has some of the preconditions:

- Google controls the stack.
- Hardware is mostly laptops, where power matters more than on desktops.
- The driver ecosystem is relatively small and vetted.

But it does not implement the LLP 0063 pattern because:

1. **Laptops still plug in frequently.** The duty-cycle asymmetry is weaker than on phones.
2. **ChromeOS inherits most of its driver and scheduling stack from upstream Linux** and follows mainstream kernel norms.
3. **ChromeOS's product pressure is on web browser responsiveness**, not on fine-grained interaction latency budgets the way a phone OS is.

The pattern could plausibly be added to ChromeOS, but there is no obvious product pressure doing so.

## Prior-art primitives worth studying

Several existing mechanisms implement pieces of the LLP 0063 architecture and deserve explicit reference in the RFC:

### NAPI (Linux networking)

NAPI is a Linux kernel mechanism where a network driver, upon receiving an interrupt, masks further interrupts and switches to polling until the burst of incoming packets subsides. When the queue drains, it re-enables interrupts. This is a *per-subsystem adaptive poll/interrupt switch* — exactly what LLP 0063 proposes to generalize across subsystems with a global signal.

Key things to borrow from NAPI:

- The "weight" concept: a polling budget per callback invocation, preventing one subsystem from starving others.
- The re-enable-interrupts-when-queue-drains pattern: reliable and simple.
- Years of production tuning experience across many drivers.

LLP 0063 should cite NAPI as direct prior art and explain what is different: NAPI is reactive to hardware load (packets arriving), while LLP 0063's signal is driven by a global interaction state (the compositor).

### Android Dynamic Performance Framework (ADPF)

ADPF is the closest Android analog to LLP 0063's interaction-mode signal, even though it flows in the opposite direction. Studying ADPF's categories (`ADPF_MODE_FAST_RESPONSE`, `ADPF_MODE_POWER_SAVER`, etc.) gives real-world guidance on how to label workload types, and its tuning results on Pixel devices quantify the benefit that targeted performance hints can provide.

LLP 0063 should:

- Cite ADPF explicitly.
- Map ADPF's workload categories to Exposé's interaction modes (Active, Animating, Attentive, Dormant) for cross-reference.
- Note where the direction of information flow differs.

### io_uring

io_uring is a Linux kernel interface for asynchronous I/O submission and completion via shared-memory rings. It includes:

- Submission and completion queues in user-accessible shared memory.
- Adaptive behavior: can be driven by syscalls (`io_uring_enter`) or by polling (`IORING_SETUP_SQPOLL`).
- Batching: submit many operations in one syscall, receive many completions in one wait.

io_uring is a proof-of-concept for the "shared-memory rings with adaptive signaling" pattern LLP 0063 proposes. Exposé should build on io_uring concepts rather than reinvent them.

### XDP (eXpress Data Path)

XDP is the eBPF hook for network packet processing at the earliest kernel ingress point, before the socket layer. It is production-proven at massive scale (Meta, Cloudflare, Google). XDP demonstrates that eBPF can run at kernel driver speed with per-packet latency under one microsecond for simple paths.

LLP 0063 should cite XDP as the existence proof that eBPF can do driver hot paths for the *network* subsystem. The open question is whether other subsystems (touch, sensors, audio) will grow analogous eBPF hooks. Some are early in development; others do not have any eBPF hook yet and would need one added to mainline Linux.

### DRM atomic KMS

Linux DRM's atomic mode-setting interface allows a compositor to submit a complete, consistent display state (plane positions, refresh rate, gamma, HDR metadata) in one transaction. This is what allows a compositor to drive LTPO refresh rate correctly — change it atomically across a vsync boundary rather than in an uncoordinated sequence.

LLP 0063's assumption that the compositor can drive LTPO refresh rate rests on DRM atomic KMS working on the target hardware. This is worth validating during Phase 0 bring-up.

## Why the pattern only becomes possible now

Several enabling technologies have converged in the last three to five years. Before this convergence, a compositor-driven system signal architecture was not implementable even if someone had thought of it.

| Technology | Status | Year mature |
|---|---|---|
| eBPF (kernel-side verified code) | Production (XDP, tc, tracing) | ~2018 |
| io_uring (shared-memory async I/O) | Mainline, widely adopted | ~2020 |
| LTPO displays (1–120 Hz variable) | Apple ProMotion, later Android flagships | ~2021 |
| Mesa/Turnip Vulkan on Qualcomm | Production | ~2021 |
| ARM SMMU v3 (IOMMU for per-device isolation) | Mainstream mobile SoCs | ~2020 |
| Rich per-core C-states on mobile | Mainstream | ~2019 |
| Mainline Linux on phones (postmarketOS, etc.) | Workable on select devices | ~2022 |

An engineer who wanted to build LLP 0063's architecture in 2018 would have had a workable kernel primitive (eBPF/XDP) but nothing else in the list above. By 2026, all of these pieces exist and are production-tested in isolation. Nobody has *composed* them yet.

## Summary: why no existing OS does this

| OS | Has the architecture? | Why / why not |
|---|---|---|
| iOS | **Probably yes, internally** | Apple almost certainly does this. Invisible, undocumented, tied to Apple Silicon. Not reusable. |
| Android | No | Has the pieces (SurfaceFlinger, ADPF, kernel primitives) but no unified authority. Google does not control drivers. |
| Fuchsia | No | Architecturally clean enough to express the pattern, but priorities are generality and safety, not mobile power. No deployment pressure. |
| Desktop Linux | No | Wayland compositors are modular by design. No single authoritative compositor. Desktops do not need the power savings. |
| Windows | No | DWM is not an authority over drivers. Legacy driver ecosystem would make adoption impossible. |
| macOS | Partial (via Quartz/WindowServer) | Close to iOS's model, but not publicly documented or tied to driver-level policy. |
| ChromeOS | No | Has some preconditions but no product pressure. Laptops plug in. |
| QNX / RTOSes | No | Different workload model. Embedded duty cycles. Not interactive phones. |

Three structural reasons recur across every "no":

1. **No single authoritative component.** The compositor is one of many clients in most systems, not the driver.
2. **No control over drivers.** The OS vendor does not ship most drivers and cannot require new protocols.
3. **No product pressure.** Desktops and embedded systems do not have the phone duty-cycle asymmetry that makes this architecture pay off.

Exposé is unusual on all three axes simultaneously:

1. The Exposé compositor is explicitly designed to be authoritative (LLP 0002, LLP 0008, LLP 0033).
2. Exposé ships its own drivers, built from scratch for a small set of devices.
3. Exposé is a phone OS, where the duty-cycle payoff is largest.

Plus the enabling technologies (eBPF, LTPO, io_uring, Turnip, mainline Linux on phones) are all mature enough in 2026 to compose into the architecture LLP 0063 proposes.

## Implications for LLP 0063

This prior-art review supports LLP 0063's core thesis but suggests the RFC should:

1. **Cite the specific prior art** — NAPI, ADPF, XDP, io_uring, DRM atomic KMS — so readers can see how the pieces have been built and tested individually.
2. **Acknowledge that iOS is the closest existing system** and treat it as an existence proof rather than a design source.
3. **Be specific about what is novel** — not the individual techniques, but the *composition*: a compositor with authoritative interaction state broadcasting a global signal to drivers, schedulers, interrupt controllers, and display firmware.
4. **Note the adoption problem.** The architecture's dependency on a fixed, non-swappable compositor and a controlled driver stack is a feature of Exposé's environment, not a property that can be imitated on Android or desktop Linux. This is part of why the architecture is possible here and nowhere else.

## References

- Core Animation (Apple Developer Documentation): https://developer.apple.com/documentation/quartzcore
- Android Dynamic Performance Framework: https://developer.android.com/games/optimize/adpf
- Android Choreographer: https://developer.android.com/reference/android/view/Choreographer
- Linux NAPI: https://docs.kernel.org/networking/napi.html
- io_uring: https://kernel.dk/io_uring.pdf
- XDP: https://www.iovisor.org/technology/xdp
- DRM KMS atomic: https://docs.kernel.org/gpu/drm-kms.html
- Fuchsia Scenic architecture: https://fuchsia.dev/fuchsia-src/concepts/ui/scenic
- LLP 0008: Compositor-Native Motion
- LLP 0030: Interaction QoS and Deadline Scheduling
- LLP 0048: Display Phase and Refresh Rate Policy
- LLP 0060: Fuchsia Is Not A Reasonable Foundation
- LLP 0063: Adaptive Driver Architecture
