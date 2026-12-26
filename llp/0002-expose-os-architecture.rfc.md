# LLP 0002: Expose OS Architecture

**Type:** RFC
**Status:** Draft
**Systems:** OS, Kernel, Runtime, Graphics, Security
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Revised:** 2026-12-26
**Related:** LLP 0008, LLP 0011, LLP 0016, LLP 0018, LLP 0029, LLP 0050, LLP 0051, LLP 0052, LLP 0056, LLP 0061, LLP 0069, LLP 0071, LLP 0073, LLP 0087, LLP 0091, LLP 0101, LLP 0104, LLP 0119, LLP 0141, LLP 0142, LLP 0143, LLP 0144

> **Version scope (2026-12-26).** This RFC describes the original Linux
> architecture. [LLP 0170](./0170-expose2-astra.decision.md) sets the direction
> for Expose2-Astra, including its independent kernel and system services.

> **Authority note (2026-07-21, LLP 0137 acceptance):** During the bootstrap
> window ending 2026-08-19, LLP 0137 (Accepted) governs the kernel/vendor
> substrate for the Nothing Phone (4a) Pro lane: "mainline Linux" in this RFC
> names the destination platform contract, not a prerequisite for bootstrap
> images. Android common/GKI kernels and pinned stock-KMI vendor modules are
> authorized for that one device under LLP 0137's tier rules and Tier 3
> contract. The product architecture here is otherwise unchanged; Android and
> vendor types must not leak through Expose-owned interfaces.

> **Authority note (2026-07-25, LLP 0142 acceptance):** LLP 0142
> (Accepted) is the standing Android-derived-dependency containment
> architecture. Product contamination stays at zero; Tier 2–4 substrates are
> standing governed categories requiring Accepted per-device admission, with
> mainline ("Tier 1") as the destination — the window framing in the note
> above is superseded by that standing regime. The "Android compatibility
> (future consideration)" section below covers app-level compatibility only;
> hardware-enablement Android dependency (including any modem compat
> fallback) is governed by LLP 0142's zones, ledgers, and redlines.

> **Direction note (2026-07-22, revised 2026-07-25; LLP 0141/0143):** Exact is
> the primary app framework direction. Expo/React Native is a first-class
> secondary path running **as React Native** (Hermes/Fabric/Yoga) on an
> Expose RN host — not on the Exact kernel; the tiers share Expose's
> framework-neutral platform contracts (services, capability broker, `.xpk`
> packaging, the LLP 0008 compositor contract). Exact Native is the preferred
> system-UI substrate to investigate, with its architecture still Draft in
> LLP 0144.
> The former Hermes/Fabric host slice is preserved as Expo-tier evidence but
> is not the current renderer-host gate. LLP 0143 defines the proposed next
> bounded Exact host vertical. Exact commit
> `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f` satisfies its prior source/API
> precondition. LLP 0143 was independently reviewed and owner-accepted on
> 2026-07-25; its authorized acquisition/handoff, separate exact-byte
> integration-input approval, implementation, and required host evidence
> remain. Section 5 and related passages below have been revised
> accordingly. This supersedes this RFC's original Expo-primary framing;
> passages arguing from that framing are historical rationale for the
> secondary tier and must be read with LLP 0141's tiering.

## Summary

This RFC proposes the high-level architecture for Expose, a new open-source
mobile operating system built around the Exact kernel/protocol and
framework-neutral Expose platform contracts. Expose targets Android hardware,
starting with **one deeply supported Qualcomm-family reference phone** and
only bounded secondary-device research. It replaces Android's JVM-centric
userland with a native stack, uses **Exact as the primary app framework**, and
keeps Expo/React Native as an optional secondary compatibility path on a
separate Expose RN host—not on the Exact kernel. Exact Native is the preferred
system-UI substrate to investigate, but Draft LLP 0144 owns the unaccepted
surface, placement, recovery, and motion proposal. Installed web apps and
developer-owned iOS source ports remain important secondary tiers, but they
are **not** coequal v1 schedule drivers for the first credible phone.

The v1 performance strategy is broader than "build a fast compositor." It centers on compositor-native motion plus app readiness, wake/unlock latency, text-editing and feed/image hot paths, and camera responsiveness. Expose should optimize for first visible response and first useful progress rather than maximizing the number of resident background apps.

## Motivation

The mobile OS landscape is a duopoly with real structural problems:

**Android** chose the JVM (now ART) as the center of its application model. Every app pays a runtime tax — startup latency, memory overhead, GC pauses. The "open source" claim (AOSP) is increasingly hollow: Google Play Services is proprietary, OEMs are locked into Google's terms, and meaningful forks (like Amazon's Fire OS) require enormous effort. The UI layer (Material Design) is functional but rarely loved the way iOS is.

**iOS** is beautifully designed and performant, but Apple controls every aspect: hardware, software, distribution, and monetization. Developers and users have no meaningful choice or ownership.

**The opportunity:** a mobile OS that is genuinely fast (no JVM tax), genuinely open (MIT licensed, forkable), genuinely beautiful (iOS-caliber design), and built on a UI foundation the project can shape end to end. Exact's kernel, protocol, Contract language, and adapter model are that primary foundation. Expo/React Native remains a valuable secondary ecosystem bridge: its large developer base can reduce the app-availability cold start once the compatibility tier is deliberately activated, without making Meta's renderer roadmap the substrate for Expose's shell or primary apps.

## Design

### Layer model

Expose is organized in six layers, bottom to top:

```
┌─────────────────────────────────────────────┐
│    Expose Apps                               │
│    (Exact, Expo, native binaries, terminal,  │
│     Swift/UIKitCompat, Rust, Zig…)           │
├─────────────────────────────────────────────┤
│         System Services & Frameworks        │  ← Notifications, permissions, settings, etc.
├─────────────────────────────────────────────┤
│        Native Runtime & Sandboxing          │  ← Process model, capabilities, app isolation
├─────────────────────────────────────────────┤
│     Compositor / Graphics / Input Stack     │  ← Vulkan, Skia, Wayland, touch input
├─────────────────────────────────────────────┤
│              Linux Kernel                   │  ← Hardware abstraction, drivers
└─────────────────────────────────────────────┘
```

**Important: app frameworks talk directly to the OS.** Both the Exact stack (Contract or React on the Exact kernel) and the Expo/Hermes/React Native stack sit on top of Expose's native APIs and compositor. All app paths are native:

- **Primary path:** Exact apps -> Exact kernel -> Expose system APIs -> kernel
- **Secondary framework path:** Expo apps -> Expose system APIs -> kernel
- **Native path:** Native binaries (Rust, C++, Swift, Zig), terminal apps -> Expose system APIs -> kernel
- **iOS compat path:** Swift/Objective-C apps compiled via UIKitCompat -> native ARM64 binaries -> Expose system APIs -> kernel

### 1. Kernel: Linux

Expose uses the Linux kernel directly. Not the Android-patched kernel — mainline Linux, with minimal device-specific patches upstreamed or maintained as a thin layer.

**Why Linux:**
- Runs on the target hardware. Both Pixel and Nothing Phone have mainline or near-mainline kernel support thanks to efforts like postmarketOS and Google's GKI (Generic Kernel Image).
- Massive driver ecosystem. Android's existence means Qualcomm, ARM, MediaTek, and other mobile silicon vendors invest heavily in Linux drivers. No other kernel comes close.
- Truly open source with a functioning upstream process.
- Well-understood security primitives (namespaces, cgroups, seccomp, SELinux/AppArmor, Landlock).

**Alternatives evaluated:**

| Kernel | Pros | Why not (for now) |
|--------|------|-------------------|
| **Darwin/XNU** (iOS's kernel) | Proven on mobile, hybrid microkernel/BSD design | iOS-specific parts are proprietary. Open-source Darwin has near-zero driver support for non-Apple hardware. The useful parts of iOS aren't available. |
| **FreeBSD** | Excellent Capsicum capability framework (directly relevant to our security model), proven at scale (PlayStation OS), clean codebase | Mobile hardware driver support is very limited. GPU, modem, camera ISP drivers don't exist. |
| **Zircon** (Fuchsia) | Capability-based from the ground up, modern microkernel design | Driver support thin outside Google hardware. Google controls governance. Flutter-centric app model. |
| **seL4** | Formally verified microkernel, strongest security guarantees | Research-grade. No mobile driver ecosystem. Not viable for a consumer device. |
| **Android's kernel fork** | Binder IPC, wakelocks, ashmem — proven on mobile hardware | Carries Android-specific baggage. Many patches have mainline equivalents now. Using mainline avoids coupling to Android's architecture. |

**FreeBSD's Capsicum** is worth studying as a model for Expose's capability-based security layer, even though we're building on Linux. Capsicum's "capability mode" — where a process voluntarily gives up ambient authority and can only access resources through explicitly passed capabilities — is closely aligned with Expose's security goals. The implementation would use Linux primitives (namespaces, seccomp, Landlock) but the conceptual model can borrow from Capsicum.

**Long-term kernel migration** is not ruled out. If a capability-based microkernel (Zircon or something new) achieves sufficient driver support, it could be a better foundation. But for the first several years, Linux is the only pragmatic choice.

### 2. Graphics and compositor

The graphics stack is one of the most critical layers for achieving the "feels as good as iOS" goal. Frame drops, input latency, and animation smoothness are all determined here.

**GPU API: Vulkan.** Vulkan is the low-level graphics API for Expose. All rendering goes through Vulkan — the compositor, the UI toolkit, app rendering. Vulkan gives us:
- Direct, low-overhead GPU access (no OpenGL state machine overhead)
- Explicit control over memory, synchronization, and command submission
- Multi-threaded rendering (critical for smooth 120Hz compositing while apps render)
- Wide support on mobile GPUs via Mesa (Freedreno for Qualcomm, Turnip for newer Adreno, Panfrost/Mali)

OpenGL ES is available as a compatibility fallback (Mesa provides it), but Vulkan is the primary path.

**Compositor:** A custom compositor purpose-built for mobile, rendering via Vulkan. Expose's v1 fast path is a **layer/surface transaction model with compositor-native motion**, not a full unified scene-graph renderer.

- **Primary path (Exact apps):** Exact kernel opcodes are presented by the
  Expose renderer host through the normal Skia/Vulkan/Mesa stack and committed
  as layer state to the compositor. Exact Native system-UI producers may join
  this path only under a separately accepted successor to Draft LLP 0144.
- **Secondary framework path (Expo/React Native, when activated):** Fabric-rendered app surfaces and Yoga layout adapt to the same framework-neutral compositor transaction and semantic contracts through a separate Expose RN host.
- **Other compatibility paths (UIKitCompat, standalone binaries, terminal):** Wayland-compatible interface. These apps render to buffers and hand them off via standard Wayland protocol. Slower but provides isolation and compatibility.
- **Future path (benchmark-gated):** A deeper scene-graph or unified renderer remains a research direction (LLP 0007), not a v1 assumption. Expose should only pursue it if benchmark data shows the layer/surface model leaves significant user-visible performance on the table.

The compositor is designed from the start for:
- 120Hz+ rendering with frame-perfect vsync
- Touch input with minimal latency (target: <16ms touch-to-pixel)
- Smooth, interruptible animations as a first-class primitive
- System gesture handling (swipe to go back, swipe up for home, etc.)
- Atomic layer/surface transactions and compositor-native motion for Exact
  apps; Draft LLP 0144 proposes the Exact Native arm, and an activated
  secondary framework host adds only the motion support it claims (LLP 0008)

**Perceived speed is broader than compositor smoothness.** Expose's speed story also depends on app readiness, wake/unlock latency, text editing, image-heavy feeds, and camera preview/capture responsiveness. The compositor is necessary but not sufficient; LLP 0029, LLP 0050, LLP 0051, LLP 0052, LLP 0056, and LLP 0018 are co-equal parts of the v1 performance architecture.

**Rendering toolkit: Skia over Vulkan.** Skia is the 2D rendering engine used by both Android and Flutter. It has a mature Vulkan backend. On Expose, the primary stack is: App code -> Exact kernel (absolute frames) -> Skia -> Vulkan -> GPU; on the Expo path, App code -> React Native Fabric renderer -> Skia -> Vulkan -> GPU. Skia handles the 2D drawing (text, paths, images, shadows); Vulkan handles the GPU submission. Alternatively, investigate whether newer GPU-compute renderers (Vello) can achieve better performance for specific workloads (vector graphics, complex path rendering).

**GPU drivers:** Mesa is the open-source GPU driver stack. Key drivers for current target hardware:
- **Nothing Phone (Qualcomm Snapdragon):** Freedreno (OpenGL) / Turnip (Vulkan). This is the primary bring-up path and the least risky GPU target.
- **Pixel-class secondary target:** A less mature non-Turnip path on current Tensor-family hardware. Treat this as a separate feasibility risk rather than assuming parity with the Nothing Phone path.

**GPU access model:** For v1, Expose keeps the standard Linux DRM/Mesa model for both apps and the compositor. Exact apps, native binaries, and any activated Expo apps use normal per-process Vulkan/OpenGL access via Mesa/DRM. Expose is **not** assuming a restartable GPU daemon or service-mediated submission path in v1.

Mesa's mobile Vulkan support is a key feasibility risk to validate in Phase 0.

### 3. System services and frameworks

System services provide the OS-level capabilities that apps rely on: notifications, permissions, networking, telephony, sensors, camera, storage, accounts, etc.

**Init system:** systemd. It manages service lifecycle, handles boot, provides supervision, and supplies the cgroup/logind/power-management integration Expose already relies on elsewhere in the architecture.

**IPC:** Binder is the control plane for app-to-system-service and service-to-service IPC. Shared memory + eventfd are side channels for the high-frequency compositor/render path and other bulk streams, established and authorized over Binder. D-Bus remains only for systemd and other Linux plumbing that already speaks it.

**Key system services:**
- **Window manager** — Integrated with the compositor. Manages app lifecycles, multitasking, split-screen.
- **Notification service** — Push notifications, local notifications, notification management.
- **Permission service** — The capability-based permission system (see Security section).
- **Telephony** — Cellular modem management, calls, SMS, and data. The working direction is ModemManager/libqmi on Qualcomm hardware (Nothing Phone) and only a bounded compat fallback on some non-primary Shannon modem paths until native support exists.
- **Camera** — A camera readiness service plus native device backend. libcamera is relevant infrastructure where it helps, but Expose should not assume libcamera alone solves target-device startup, preview, and capture quality.
- **Sensors** — Accelerometer, gyroscope, ambient light, etc. via IIO (Industrial I/O) subsystem.
- **Settings** — System preferences, connectivity (Wi-Fi, Bluetooth, NFC), display, sound.

For shipping-phone viability, the real hardware bottlenecks are telephony, camera ISP integration, power management, and audio routing. GPU/compositor quality matters, but a beautiful shell without those subsystems is still not a credible phone.

**API surface:** The system API should feel familiar to iOS developers. This doesn't mean copying UIKit verbatim — it means the conceptual model (view controllers, navigation stacks, lifecycle events, delegate patterns) should be recognizable. An iOS developer reading Expose API docs should think "oh, this is like X" rather than "what is this."

**Reference-phone discipline:** The architecture distinguishes between work required to make one device a credible daily-driver phone and work that expands the platform afterward. The reference-phone bar is defined in LLP 0104 and grounded in LLP 0091's Bar B / Bar C split. Broad UIKit portability, deeper installed-web-app identity services, and other expansion tracks should not distort the primary phone schedule.

### 4. Native runtime and process model

A core principle of Expose: **no JVM in the stack.** The system is native-first. Apps are either compiled native binaries or run in lightweight runtimes (Hermes for JS). The OS should be fast to run code written in Rust, C++, Swift, and Zig — these four languages are first-class citizens.

**Process model:** Every app runs as one or more native processes, sandboxed via Linux namespaces and capabilities. There is no virtual machine layer between apps and the kernel (unlike Android's ART). This means:
- App startup is as fast as `exec()` — no VM warmup
- Memory overhead per app is minimal — no per-process runtime
- FFI between languages is cheap — Rust calling C calling Swift is just function calls, no JNI-style serialization
- System libraries are shared via standard dynamic linking

**Open execution is distinct from installable app identity.** Expose lets the user execute compiled executables. A Rust CLI tool, a Zig program, a C++ daemon — if it compiles for ARM Linux, it can run. But that is **not** the same thing as being an ordinary installable Expose app. Installable apps use the signed `.xpk` path with an `app_id`, capability manifest, lifecycle integration, and system-managed identity. Raw executables remain available through terminal, developer workflow, and explicit expert-override paths, but they do not automatically receive launcher presence, background modes, privileged roles, or ordinary capability-broker integration.

**First-class language support:**

| Language | How it works on Expose |
|----------|----------------------|
| **Rust** | Compiles to native ARM binary. Can call Expose system APIs directly via C FFI or Rust bindings. Ideal for system services, performance-critical apps, and native modules. |
| **C++** | Native compilation. Full access to system APIs. Likely used for compositor, rendering pipeline, and performance-critical system components. |
| **Swift** | Ships with Swift runtime libraries. Expose's API surface is designed to feel familiar to Swift/iOS developers. Potential for Swift-native UI framework. |
| **Zig** | Compiles to native ARM binary. Zero-overhead C interop makes it natural for system-level work and native modules. |
| **JavaScript/TypeScript** | Runs on Hermes in Exact's JS/TS profiles through `ibex`; Exact custom worklets also use Hermes. A future Expo/React Native tier uses Hermes through its separate host. Exact Native and other no-JS profiles carry no engine; Draft LLP 0144 decides whether they become system UI (LLP 0062). |

**Terminal and shell.** Expose ships with a terminal emulator and a proper shell (zsh or similar), just like macOS or desktop Linux. You can open a terminal, run commands, pipe things together, install packages, ssh into servers, run scripts. This is a real computer in your pocket, not a sandboxed appliance. Power users and developers should feel at home immediately.

The terminal is a first-class app with full system access (subject to user authorization). It's not hidden or crippled — it's in the app launcher like any other app.

### 5. App framework: Exact (primary), Expo (secondary, first-class)

**Exact is the primary way to build apps for Expose** (LLP 0141). Exact is a full application framework — not the "layout engine" earlier drafts of this RFC described. It consists of a Rust kernel (Taffy layout: flexbox and CSS Grid), a zero-copy binary opcode protocol, the **Contract** UI language whose `contract` blocks compile to verifier-checkable clauses against a live semantics tree, a built-in agent API, and framework adapters that make React, Solid, Vue, and Svelte peers on the same host-ops layer (plus a separate Expo SDK module adapter, Exact RFC 0079, for using Expo native modules inside Exact apps). The strategic bet is the kernel and protocol as Expose's UI substrate; Contract is the flagship authoring layer, and the React adapter keeps the existing ecosystem reachable.

**Why Exact is primary:** the OS's differentiators (agent introspection per LLP 0023/0069, verifiable UI, compositor-native motion) align with Exact's design rather than needing to be bolted onto React Native; the kernel emits absolute frames, making the Expose renderer host (opcodes -> Skia/Vulkan -> compositor layer transactions) the cleanest presenter Exact has; and the primary UI layer of the OS is controlled by this project, not by Meta's roadmap. The expected marginal developer is an agent: Contract's compiler/verifier loop lets an AI author an app and prove its change satisfies the contract, so the framework's learning curve is not the adoption bottleneck it would have been in the pre-agent era.

**Exact Native system UI is a Draft proposal:** LLP 0144 proposes Exact
Native—Rust on the Exact kernel, no JS runtime—as the preferred producer model
for selected system surfaces. It does not pre-approve every surface or process
placement. The Settings app remains an ordinary Exact app. Startup, memory,
containment, recovery, accessibility, and motion benefits are evidence
obligations, not assumptions.

**Expo is the secondary path, and it must stay genuinely good when activated.** Expo apps run **as React Native apps** — Hermes, Fabric renderer, Yoga layout — on an Expose RN host; their UI does not execute on the Exact kernel (Exact explicitly scopes out rendering RN UI; its RFC 0079 adapter hosts Expo SDK *native modules* inside Exact apps, a separate mechanism). What the tiers share is Expose's framework-neutral platform surface: service contracts and the capability broker, signed `.xpk` packaging and lifecycle, the LLP 0008 compositor/motion contract, and the LLP 0069 semantic-tree obligations. The former LLP 0138 Hermes/Fabric slice is frozen as useful secondary-tier evidence, not the current renderer-host gate. A future Expo activation must explicitly fund the Fabric/Yoga host and clear LLP 0141's conformance criterion: a pinned, real published Expo app runs from its published bundle with no code changes. Details of that future path:

- **JavaScript engine:** Hermes, one runtime instance per app process: simpler isolation, cleaner failure boundaries, no shared-runtime coupling in v1. Hermes is also the engine embedded by Exact's `ibex` runtime layer for Exact JS/TS and custom-worklet profiles; Exact Native/no-JS profiles carry no engine.
- **React Native runtime:** React Native's new architecture (Fabric renderer, TurboModules, bridgeless mode) is the baseline where the RN runtime is used. The "bridge" targets Expose's own native APIs — no JNI overhead, direct compositor access, native modules in C/C++/Rust/Swift/Zig.
- **Expo SDK:** The full Expo SDK (camera, file system, notifications, sensors, auth, etc.) targets Expose natively, binding the same framework-neutral Expose service implementations that back the Exact module bindings (LLP 0141: the service contract is the canonical authority; both frameworks' bindings sit atop it). Expo developers can build for Expose with minimal or zero changes to their existing apps.
- **Router/navigation:** Navigation is a core OS concern on mobile. File-based routing (Expo Router on the Expo path; Exact's router on the primary path) integrates with system-level back navigation, deep linking, and URL-based app addressing.

**Non-framework apps are welcome.** Exact is the primary path, not a mandate. Apps can be:
- Native binaries packaged as `.xpk` using Expose system APIs directly
- Terminal and CLI tools, including raw executables launched through the shell
- Specialized developer or expert-mode programs that intentionally sit outside the ordinary installable-app contract

The ecosystem should feel like macOS: there's a "blessed" framework (SwiftUI/AppKit on Mac, Exact on Expose), but you can always drop down to the metal.

### 6. iOS source compatibility layer

Expose provides an iOS source compatibility layer (`UIKitCompat`) that enables developers to recompile Swift and Objective-C apps for Expose as native `.xpk` packages. This is source compatibility, not binary compatibility — developers compile their code for Expose, and the output is a native ARM64 binary running under Expose's process model and security sandbox. LLP 0119 defines the developer-owned source workflow around this: `expose ios doctor`, import, build, fix, compare, and package.

See LLP 0061 for the full design. Key points:

- Swift and Objective-C are first-class languages on Expose
- Foundation, Dispatch, and a constrained UIKit subset (`UIKitCompat`) provide familiar APIs
- Compatibility apps are native Expose apps — they use the same compositor, capability broker, and packaging contracts as Exact apps and any activated Expo apps
- `UIKitCompat` is a supported secondary SDK, not a replacement for Exact as the primary app framework, and v1 planning assumes Level 0/1 portability plus source-port tooling before any broader UIKit ambition
- Metal is not supported; rendering goes through Expose's Vulkan/Skia stack

**Why source compat over binary compat:** iOS binaries depend on Apple-signed frameworks, proprietary runtime behavior, and an ABI contract Expose doesn't control. Source compatibility is realistic; binary compatibility is not.

### Android compatibility (future consideration)

Android binary compatibility (running APKs via a containerized runtime like Waydroid) is not a current goal. The Linux kernel's support for namespaces, cgroups, and Binder means the technical path exists if the need arises, but the project's focus is on building a strong native ecosystem around Exact, framework-neutral Expose services, and developer-owned source portability. Expo/React Native remains a separate secondary compatibility tier. Android compatibility may be explored in the future as a community contribution or if market needs demand it.

### 7. Security model

Security is a first-class design concern, not a bolt-on. The model draws heavily from iOS with a capability-based twist.

**Principles:**
- **Default deny.** Apps have no capabilities by default. Every sensitive operation requires an explicit grant.
- **Capability-based.** Permissions are fine-grained capabilities, not coarse groups. "Access photos the user selected" is different from "access all photos." "Use the camera right now" is different from "use the camera anytime."
- **Transparent.** Users can see exactly what each app can do, when it last used each capability, and revoke any capability at any time.
- **Sandboxed.** Each app runs in its own isolated environment. Apps cannot read each other's data, interfere with each other's execution, or access system resources without capabilities.

**Implementation primitives:**
- Linux namespaces for app isolation
- seccomp-bpf for syscall filtering
- Landlock or AppArmor for filesystem access control
- A capability broker that owns grants, prompts, and revocation for system services

**App signing:** All normal apps must be signed. The OS verifies signatures at install time and at runtime. Unsigned apps may still be allowed through explicit expert-override or developer-workflow paths, with clear warnings; follow-on LLPs define the detailed policy.

**Verified boot:** Secure boot chain from bootloader through kernel through init. Users can unlock the bootloader (it's their device), but the OS makes the security implications clear.

### 8. Distribution model

**No mandatory app store.** Apps can be installed from any source — a website, a file share, ADB-style sideloading, an app directory. The OS warns about risks (unverified developer, unusual permissions) but does not block installation.

**Expose Directory:** An optional app directory. It is a discovery and convenience service, not the trust root of the device and not a requirement for app installation. Listing is not a tollbooth — there's no 30% cut, no multi-week review process. Basic safety checks (malware scanning, permission transparency) with fast turnaround.

**URL-first installation / instant loading:** Explore a model where signed Expose packages can be installed or lazily fetched from a URL, cached locally, and activated with minimal first-open delay. URL is transport, not trust. A parallel installed-web-app tier may exist under its own RFC, but it does not replace signed package identity for native apps.

**Updates:** Apps update through Expose's signed package/update manifests and content-addressed store. A future Expo compatibility adapter may reuse appropriate Expo Updates transport and tooling patterns, but Expo OTA infrastructure is not the primary app-update authority. The OS provides a separate system-level update mechanism for OS components.

**Cloud boundary:** Expose-operated services such as optional accounts, push, directory infrastructure, and hosted backup are convenience/control-plane services governed by LLP 0101. Core phone viability must not depend on signing into Expose cloud services.

## Alternatives considered

### Fork AOSP and clean it up
The most obvious path: take AOSP, strip out the Google dependencies, improve the UI. This is what LineageOS, /e/OS, and others do. Rejected because:
- The JVM (ART) remains at the center. The performance ceiling is baked in.
- The architecture carries 15+ years of accumulated complexity.
- "Cleaning up Android" doesn't create a platform people love — it creates a slightly less annoying Android.

### Build on top of postmarketOS / Alpine Linux
postmarketOS runs mainline Linux on phones and has solved many of the low-level problems (kernel support, drivers, telephony). It remains a useful bring-up and research reference, but it is **rejected as Expose's base system direction**. Expose's current direction is a from-scratch glibc + systemd base because Chromium, service management, and long-term platform control matter more than reusing Alpine/mobile-Linux packaging decisions.

### Use Flutter instead of Expo/React Native
Flutter has a mature rendering engine (Skia-based) and compiles to native code. Rejected because:
- Expo already has a massive developer ecosystem. Expose is built to leverage that ecosystem.
- The project's identity is "Expo's OS" — using Flutter would undermine the thesis. *(Historical rationale, pre-LLP 0141: the identity argument now reads "built on frameworks we control or champion — Exact primary, Expo secondary"; the rejection of Flutter stands unchanged.)*
- React Native's new architecture closes the performance gap with Flutter for most use cases.

### Use a microkernel (Fuchsia/Zircon)
Google's Fuchsia uses the Zircon microkernel and has a capability-based security model that aligns with Expose's goals. Rejected for now because:
- Driver availability is limited. Mobile hardware support is far behind Linux.
- Fuchsia's app model (Flutter-based) doesn't align with Expose's Exact-first framework strategy.
- Could revisit as a long-term kernel migration if Zircon matures.

## Implementation plan

### Phase 0: Feasibility validation (weeks)
- Boot mainline Linux on the Nothing Phone (4a) Pro, the primary bring-up target
- Get a Wayland compositor displaying graphics with touch input
- Execute Accepted LLP 0143's authorized acquisition/handoff, clear its
  separate exact-byte integration-input admission before compilation, and
  prove the bounded host vertical against the now-present public Exact
  streaming host-session/action API
- Validate GPU driver status (Mesa) on target hardware
- Run only a bounded secondary-target feasibility probe (currently Pixel 10 Pro XL) once the Nothing path is understood

If any of these steps prove infeasible, the architecture needs revision before proceeding.

### Phase 1: Skeleton OS and semantic foundations (months)
- Minimal bootable system: kernel + init + compositor + shell
- Touch input, basic gestures
- Compositor-owned semantic tree and accessibility / agent substrate foundations
- An Exact renderer-host app vertical; select a first Exact Native system-UI
  candidate only if LLP 0144 is separately accepted
- Basic system services: Wi-Fi, display brightness, battery
- No telephony, no camera yet

### Phase 2: Reference-phone app platform (months)
- Exact bindings over framework-neutral Expose service contracts
- Multiple apps running simultaneously
- App lifecycle management (background, suspend, kill)
- Permission system (basic capability model)
- File system, storage, basic sharing between apps
- Shell surfaces and core components audited for semantic correctness

### Phase 3: Reference-phone functionality and supportability (months)
- Telephony (calls, SMS/MMS)
- Cellular data
- Camera
- Notifications (local + push)
- Bluetooth, NFC
- GPS / location services
- OTA system updates, recovery, and factory reset
- Accessibility launch baseline for core shell and first-party apps

### Phase 4: Expansion programs (parallel, non-blocking)
- Activate the separate Expo/React Native host, Expo SDK adapters, and published-app conformance gate when explicitly funded
- Swift toolchain targeting Expose plus Level 0/1 iOS portability groundwork
- Installed-web-app tier with basic first-class integration
- Optional account/cloud services beyond core phone viability
- Other platform-expansion work that does not distort the reference-phone schedule

### Phase 5: Broader hardware and audience
- Additional device support
- Developer documentation and tooling
- Community building
- Hardware partnerships with OEMs

## Questions resolved since the initial draft

Several questions from the first version of this RFC now have current answers in follow-on LLPs. They remain subject to change until those source LLPs move out of `Draft`, but they should no longer appear as architecture-level open questions.

1. **Base system selection.** Current working direction: build from scratch with glibc + systemd, not on postmarketOS. See LLP 0011 and LLP 0016.
2. **Compositor bootstrap strategy.** Current working direction: bootstrap quickly with existing scaffolding, then converge on LLP 0008's custom compositor path centered on layer/surface transactions and compositor-native motion. LLP 0007 remains benchmark-gated research, not the default follow-on assumption. See LLP 0008, LLP 0007, and LLP 0016.
3. **Hermes process model.** Current working direction: Exact JS/TS and
   custom-worklet profiles use per-app Hermes through the `ibex` runtime layer;
   Exact Native profiles use no engine, with system-UI use still Draft in LLP
   0144. A future Expo/React Native host also uses per-app Hermes. See LLP 0016
   and LLP 0062.
4. **Telephony backend direction.** Current working direction: a native telephony service over ModemManager/QMI on the Nothing Phone path, with a separate bridge/research story for the Pixel modem. See LLP 0019 and LLP 0016.
5. **Accessibility and semantic architecture.** Current working direction: the compositor owns a unified semantic substrate and accessibility is built into the platform from the start, not bolted on later. See LLP 0069, LLP 0071, and LLP 0016.
6. **App signing and developer identity.** Current working direction: long-lived app root keys with optional identity binding layered on top, plus explicit trust tiers. See LLP 0015, LLP 0020, and LLP 0016.
7. **Browser strategy.** Current working direction: ship full Chromium rather than a thin WebView shell or a from-scratch browser. See LLP 0016.
8. **Battery management direction.** Current working direction: iOS-style suspension, OS-scheduled background work, timer coalescing, and deep suspend when the hardware path allows it. See LLP 0017 and LLP 0016.
9. **Reference-phone-first execution discipline.** Current working direction: one deeply supported primary device clears the reference-phone bar before expansion programs become schedule drivers. See LLP 0091 and LLP 0104.
10. **Cloud service boundary.** Current working direction: Expose-operated cloud services are optional conveniences layered on top of a device that still works without them. See LLP 0101.

## Remaining open questions

1. **What about Kotlin Multiplatform / native Android developers?** The primary developer story focuses on Exact, with Expo/React Native and Swift source portability as secondary paths. What's the story for developers who write Kotlin or Java? Kotlin Native could be a future first-class language, but this is not a current priority.

2. **How much of Expo SDK needs to be rewritten vs. adapted when the secondary tier activates?** Expo SDK modules currently have Android and iOS native implementations. Each activated module needs an Expose adapter over the canonical framework-neutral service. How much of the iOS implementation logic can inform that adapter?

3. **GPU driver readiness.** How complete is Mesa's support for the GPUs in the target devices? What are the actual frame-rate, power, and feature-coverage limits on the target hardware? This remains a feasibility blocker.
   See LLP 0087 for the recommended way to turn this from a vague risk into an explicit primary/secondary/research target strategy.

4. **What does "feels like iOS" mean concretely?** We need a more explicit design language, interaction vocabulary, motion system, and typography governance so "polish" is reviewable rather than purely aspirational.

5. **Instant app loading model.** How does the "load apps like websites" model work in practice? What is the security model for apps loaded from arbitrary URLs, and how does that interact with signing, capabilities, caching, and updates?
