# LLP 0016: Key Decisions Log

**Type:** Decision
**Status:** Active
**Systems:** OS, Graphics, Runtime, Security, Distribution, Communication, Networking, Input, Performance
**Author:** Charlie Cheever
**Date:** 2026-04-08
**Revised:** 2026-12-26
**Related:** LLP 0002, LLP 0003, LLP 0004, LLP 0005, LLP 0006, LLP 0007, LLP 0009, LLP 0011, LLP 0012, LLP 0013, LLP 0015, LLP 0017, LLP 0018, LLP 0019, LLP 0020, LLP 0021, LLP 0026, LLP 0027, LLP 0028, LLP 0029, LLP 0030, LLP 0031, LLP 0032, LLP 0033, LLP 0034, LLP 0039, LLP 0040, LLP 0042, LLP 0043, LLP 0050, LLP 0051, LLP 0052, LLP 0056, LLP 0057, LLP 0061, LLP 0069, LLP 0071, LLP 0073, LLP 0076, LLP 0077, LLP 0080, LLP 0083, LLP 0087, LLP 0089, LLP 0090, LLP 0091, LLP 0092, LLP 0093, LLP 0094, LLP 0095, LLP 0101, LLP 0102, LLP 0103, LLP 0104, LLP 0141, LLP 0142, LLP 0143, LLP 0144, LLP 0151

> **Expose2-Astra (2026-12-26).** [LLP 0170](./0170-expose2-astra.decision.md) records
> the owner's new direction for Nothing Phone and Pixel. Build a new OS
> kernel, drivers and services in Laser, starting with Laser S. Design for
> security, performance, Exact UI and agent access throughout.
> The original Rust default and the Linux, GKI, Binder, glibc and
> systemd choices below apply only to the earlier implementation. Standing
> execution and device safeguards continue across both versions.

> **Authority note (2026-07-21, LLP 0137/0138 acceptance):** LLP 0137
> (Accepted) revises the "mainline Linux, no Android kernel fork" working
> direction for the bootstrap window ending 2026-08-19: GKI plus pinned
> stock-KMI vendor modules are an authorized, replaceable bootstrap substrate
> for the Nothing 4a Pro lane, with mainline as the destination. LLP 0138
> (Accepted) sets the reset operating model through 2026-08-19: N-CLEAR is the
> sole schedule-driving phone lane, the host Rust product slice is the second
> workstream, and the interim public posture is a research and developer OS
> program (Community/developer only) pending an Accepted product-channel
> Decision. The Pixel 10 Pro XL promotion to a co-lead evidence lane
> (2026-04-30..2026-05-04, LLP 0120/0134) is recorded here retroactively; the
> Pixel lanes are paused during the reset per LLP 0138.

> **Authority note (2026-07-25, LLP 0142 acceptance):** LLP 0142
> (Accepted) makes the Android-derived-dependency containment architecture
> standing: mainline remains the destination (Tier 1 target state); Android
> common/GKI kernels and pinned stock-KMI modules are governed Tier 2/3
> substrates requiring Accepted per-device admission on every device. Tier 4
> vendor islands remain outside Supported and Reference eligibility, and
> Reference critical backends are native-only — the telephony "Android
> compat bridge" sketch in this log is subject to those ceilings. LLP 0142's
> ledgers and hard redlines govern every entry here that touches
> Android-derived dependencies.

> **Direction and sequencing amendment (2026-07-25):** Exact's kernel and
> protocol are the primary UI foundation. Exact Native is the preferred
> system-UI substrate to investigate under Draft LLP 0144, not an Active shell
> mandate. Expo/React Native remains a separate secondary
> compatibility tier. The former Hermes/Fabric host slice is preserved as
> secondary-tier evidence but is no longer the current renderer-host gate.
> Hermes remains Exact's JS/worklet engine and the future Expo runtime.
> LLP 0143 records the proposed next bounded Exact host vertical. Exact commit
> `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f` satisfies its prior source/API
> precondition. The Plan was independently reviewed and owner-accepted on
> 2026-07-25; authorized acquisition/handoff, separate exact-byte
> integration-input approval, implementation, and required host evidence
> remain.

> **Owner execution and product-direction amendment (2026-07-26, LLP
> 0151):** Agents have standing authority for routine Expose and Exact
> implementation, review, commits, pushes, evidence, and `expo-build-*` work.
> Machine identities remain fail-closed provenance, but Charlie is not a human
> hash verifier and does not need to approve exact-byte tokens for routine
> continuation. The immediate product outcome is Exact/Expose-driven pixels on
> the physical Nothing Phone through an Expose-controlled Linux userspace and
> Linux DRM/KMS, with no Android userspace in the credited pixel path.
> Telephony is deferred until after that milestone.

## Summary

Running log of Expose's current architectural direction. This document captures three different things in one place: settled decisions, current working directions that downstream planning is assuming, and cross-cutting open questions that still need resolution.

It exists to keep the repo coordinated while many source LLPs are still in `Draft`. It is a coordination document, not a replacement for the source LLPs.

## Semantics

- **Source LLPs remain authoritative.** This log summarizes where the project currently stands; the detailed rationale and change history still live in the referenced LLPs.
- **Accepted decision** means the source LLP is `Accepted`/`Active`, or the project is intentionally treating the choice as effectively settled.
- **Current working direction** means the source LLP is still `Draft`, but downstream planning should assume that direction unless and until the source LLP changes.
- **Open questions** at the end are the residual unresolved items from those draft LLPs. If a question has been answered elsewhere, it should not remain listed as open in higher-level planning docs.

## Current project direction

Unless an entry explicitly says `Accepted`, treat it as the current working direction rather than an immutable contract.

### Target hardware

**Nothing Phone (4a) Pro** (Pink, 12+256GB) is the primary bring-up and shipping target. **Pixel 10 Pro XL** (Porcelain, 512GB, Unlocked) is the current non-primary research device. Phase 0 targets the Nothing path directly and runs a bounded secondary-candidate feasibility probe in parallel per LLP 0087; Pixel is not treated as a guaranteed second supported device unless it clears the gates.

### Reference phone first

Current working direction from LLP 0091 and LLP 0104. The schedule-driving goal is one credible reference phone on the primary device, not simultaneous closure of every attractive platform idea in the repo. The spine is the work needed to clear daily-driver viability plus honest supportability; other programs are real, but non-blocking until the first phone is credible.

### Immediate milestone: Linux-driven Exact pixels on Nothing Phone

**Active in LLP 0151.** Before broader daily-driver completeness, the
schedule-driving outcome is visible Exact/Expose content on the physical
Nothing Phone through an Expose-controlled Linux userspace and Linux DRM/KMS.
Android applications, SurfaceFlinger, Android Hardware Composer userspace, and
other Android userspace compositors are outside the credited path. Governed
GKI and stock-KMI kernel substrates remain permitted only under LLP 0137 and
LLP 0142. Ubuntu presenter evidence is preparation, not phone credit.

### Primary language: Rust

**Accepted in LLP 0005 for the original Expose.** Rust for all core OS components, with a thin C ABI layer at system boundaries for interop with C, C++, Swift, Zig.
For Expose2-Astra see the [Laser S plan in LLP 0170](./0170-expose2-astra.decision.md#first-laser-milestone).

### App framework: Exact primary; Expo optional secondary compatibility

Active decision from LLP 0141, reconciled 2026-07-25. Exact (the Rust-kernel application framework at `~/projects/exact`, with the Contract UI language and React-family adapters) is the primary app framework; this supersedes the earlier Expo-primary framework choice. Expo/React Native is an optional secondary compatibility tier running **as React Native** (Hermes/Fabric/Yoga) on an Expose RN host — not on the Exact kernel. When activated, the tiers share Expose's framework-neutral service contracts, capability broker, `.xpk` packaging, and the LLP 0008 compositor contract. Expose system APIs are framework-neutral service contracts first; Exact bindings are authored first, and an activated Expo profile binds the same implementations. Its conformance gate remains a pinned real published Expo app running from its published bundle with no code changes. That is not the current renderer-host gate, and core Expose/Exact releases do not wait for it. This also supersedes earlier descriptions of Exact as "a layout engine."

### Exact Native system UI: preferred Draft direction, not an Active mandate

Owner direction establishes Exact Native as useful for building the OS, not a
blanket shell architecture. Draft LLP 0144 proposes separate Exact Native
processes as the default containment boundary, keyboard-only investigation of
compositor embedding, an independent recovery boundary, and compositor-native
motion. None of those placement or promotion rules is Active yet. The first
renderer-host evidence has not been credited yet. Exact commit
`fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f` now exposes the public canonical
streaming host-session/action API and is pinned by Accepted LLP 0143. Its
LLPs 0143 and 0147–0150 preserve the reviewed host-vertical provenance and
`DeveloperPixelProof` sequence. Their recorded byte identities remain
evidence, but LLP 0151 removes any prospective requirement for Charlie to
approve machine identities before routine work continues. None of that host
evidence accepts Draft LLP 0144's broader shell architecture or earns
physical-phone pixel credit.

### Graphics: Vulkan + Skia (start), Vello (track)

Current working direction from LLP 0003. Vulkan is the GPU API. Start with Skia for 2D rendering and text. Track Vello as a potential replacement once it matures (blur/filters, glyph caching). The unified renderer/compositor (LLP 0007) is now a benchmark-gated research track, not an assumed long-term roadmap item.

### Compositor: custom, but bootstrap fast

Lean toward a custom compositor, but bootstrap with whatever gets pixels on screen quickly. The current v1 target is LLP 0008's layer/surface transaction model with compositor-native motion, not a full unified renderer by default. Scaffolding should lead toward that motion-first compositor path.

### GPU access model: standard Linux/Mesa in v1

Current working direction from LLP 0002 and LLP 0063. Expose keeps the standard Linux DRM/Mesa model for GPU access in v1. Exact apps, native binaries, and any activated Expo apps use normal per-process Vulkan/OpenGL access; Expose is not assuming a restartable GPU daemon or service-mediated submission path.

### Hermes: Exact JS/worklet engine, per-app and not shared

Hermes is the engine embedded by Exact's `ibex` runtime layer for Exact JS/TS
profiles and the engine used for custom UI worklets. Runtime state remains
per-app rather than shared across apps. Exact Native profiles carry no JS
runtime; Draft LLP 0144 decides whether and where they become system UI. A
future Expo/React Native compatibility host also uses per-app Hermes; bringing
up Fabric is a separate secondary-tier activation decision, not the present
engine or renderer-host gate. LLP 0062 owns engine strategy and keeps the
runtime-host layer distinct from the engine itself.

### Perceived speed: readiness over residency

Current working direction from LLP 0029, LLP 0032, LLP 0050, and LLP 0056. The system should spend CPU and memory budget on first visible response, first useful frame, snapshots, bounded prewarm, and interaction shielding rather than maximizing the count of resident background apps. Warm background retention is a tool, not the objective.

### Runtime performance strategy: public hot-path primitives first

Current working direction from LLP 0031, LLP 0037, LLP 0051, LLP 0052, and LLP 0057. A smoother compositor is necessary but not sufficient. Prioritize public fast paths for feeds, lists, text editing, sheets/navigation, and other dominant workloads before betting on deeper renderer/runtime rewrites. Compiled reactive rendering remains analysis-first and benchmark-gated.

### Web browser: ship full Chromium

Embedded WebView or stripped-down browser is unlikely to be good enough. Ship a full Chromium port. This is a large dependency but non-negotiable for a usable OS.

### Installed web apps: basic tier first, deep Chromium integration later

Current working direction from LLP 0073. Expose should support installable web apps with launcher presence, isolated process/accounting, lifecycle, notifications, and capability bridging. Full Chromium compositor/input unification is a later, benchmark-gated optimization rather than a launch assumption. The Expose-provided developer-handle namespace and other hosted identity conveniences are valuable, but they are not allowed to become reference-phone blockers.

### Expo SDK: adapters for Expose

The canonical authority is Expose's framework-neutral service contracts. Exact bindings are authored first. When the secondary compatibility tier is activated, Expo SDK adapters bind those same native service implementations; the existing iOS and Android implementations remain useful references, but Expo adapter delivery is not on the current Exact renderer-host critical path.

### UIKitCompat scope: Level 0/1 first

Current working direction from LLP 0061. v1 planning assumes Swift/Objective-C toolchain support plus Foundation-level portability first. Level 2 UIKit-style app portability is a later expansion and must not block the primary Exact renderer-host and shell path, browser, telephony, camera, or readiness work.

### On-device development: launch-adjacent, non-blocking

Current working direction from LLP 0090. A strong on-device development story is desirable and aligned with the product identity, but it should advance as a parallel program and must not outrank reference-phone credibility work.

### Fonts and text rendering

Current working direction from LLP 0006, LLP 0092, LLP 0093, LLP 0094, LLP 0095, LLP 0158, LLP 0159, and LLP 0160. Rendering stays FreeType + HarfBuzz + Skia with slight hinting, grayscale AA, and gamma-correct blending. Typography direction is Exposure Sans, Exposure Mono, Exposure Serif, Exposure Emoji, and Exciting. The fallback launch stack is upstream Inter / JetBrains Mono / Source Serif 4 / Noto Color Emoji if the custom family slips or proves too ambitious (Literata retired 2026-08-12), and the Noto family remains the internationalization coverage strategy.

**Exposure Sans is a modified version of Inter**, copyright (c) 2016 The Inter Project Authors, used under the SIL Open Font License 1.1. Crediting the Inter authors on every surface that names the font is a hard requirement enforced by the build (LLP 0158).

Two typography decisions from 2026-08-05 worth logging here: Exposure Sans has a **personality budget of zero** — it is designed to be as unnoticeable as possible — and all typographic expression moves to **Exciting**, a separate display face inspired by (but not derived from) Susan Kare's Chicago, used only for alerts, boot and recovery screens, and other attention moments.

**2026-08-12 — Exposure Serif reframed to the same quiet brief.** The four-reference AI synthesis (EB Garamond / Source Serif / Lora / Charter) is withdrawn. Exposure Serif is now a modified **Source Serif 4** (Adobe, OFL 1.1) tuned toward **Charter's construction** — low contrast, short bracketed serifs, sheared terminals, near-vertical stress. Charter is a design target contributing no outline data. Literata is retired; Source Serif 4 becomes both the interim serif and the base, so users see one continuous face rather than a swap. Work is sequenced behind LLP 0096 Phase 0 (the rasterizer contract changes what contrast decisions depend on), not deferred behind the other faces.

### Design philosophy

- **Grayscale-first system UI.** Black, white, and grays for system chrome.
- **Color is for content and apps.** The OS uses color only to draw attention to something specific.
- **Intentionality.** Every element placed in front of the user draws their attention — don't overwhelm. Be deliberate about what you show.
- Reference point: the Expo.dev website aesthetic.
- Designer: Nico (needs to be involved in all design work).

### Instant app loading / URL-based apps

Current working direction: pursue this as a key differentiator for the platform — apps loadable on-demand from URLs, cached locally after first load. Build the authority on Expose's signed package/update manifests and content-addressed store. A future Expo compatibility adapter may reuse appropriate Expo OTA transport and tooling patterns, but does not own the primary update contract. Keep the security model explicitly open until it has its own settled design.

### Architecture principles

Current working direction from LLP 0004. Performance is foundational. Use our stack-control advantage. Beautiful and intentional. User owns the device. Secure by default, open by choice. Native-first.

### Open execution path: raw binaries are not ordinary installed apps

Current working direction from LLP 0002, LLP 0009, LLP 0020, and LLP 0021. Expose allows raw executable launch through terminal, developer, and expert paths, but ordinary launcher-visible apps remain package-based with `app_id`, signed/capability manifests, and system-managed lifecycle identity.

### Kernel foundation: mainline Linux

Current working direction from LLP 0002, with rationale expanded in LLP 0039. Expose builds on **mainline Linux**, not XNU, FreeBSD, or Android's long-lived kernel fork. Linux is the only practical foundation for the target devices, GPU/driver stack, Binder, and Linux sandboxing primitives.

**Licensing implication:** the kernel layer is GPLv2-governed, and Expose should treat kernel patches and Linux-derived kernel code separately from the higher-level Expose userland. The syscall boundary means Expose user-space code and apps do not need to be GPL merely because they run on Linux.

### Suspend strategy

**Target: Suspend-to-RAM (deep suspend)** for multi-day standby battery life. **Fallback: Suspend-to-idle (s2idle)** as a reliable baseline that works on any Linux hardware without special firmware support. Deep suspend on Qualcomm/Tensor SoCs requires platform-specific firmware integration (TrustZone/PSCI) that may need reverse-engineering or vendor cooperation. The app lifecycle is designed so apps don't know or care which suspend mode is active — they're frozen either way.

### App lifecycle: iOS-style suspension

**Default: suspended.** When an app moves to background, it gets ~30 seconds to finish work, then receives zero CPU time. The process stays in memory but cannot execute. No wakelocks — apps cannot override the OS's sleep decisions.

**Enforcement without a gatekeeper** (four layers):
1. **Visibility** — battery usage per app in Settings, active background indicator in status bar, "using significant energy" proactive notifications
2. **Power budgets** — each app gets a background CPU time budget per hour, adjusted by usage frequency, battery level, and charging state. Budget exhausted = suspended.
3. **Declared background modes** — continuous background execution (audio, location, VoIP, Bluetooth) requires declaring a type, shows a persistent system indicator, and is user-revocable at any time. System nudges user if a mode runs unusually long (e.g. "Strava has been using your location for 6 hours").
4. **Thermal/critical override** — OS can forcibly suspend all background work when the phone is overheating or battery is critically low.

**Background modes supported:**
- Audio playback (music, podcasts) — unlimited while playing
- Location tracking (navigation, fitness) — unlimited, visible indicator
- VoIP — wake on incoming call
- Bluetooth/external accessory — smartwatch, headphones
- Background task completion — ~30 seconds to finish in-progress work
- Background sync — OS-scheduled (see below)
- Background processing — heavy work, only when charging and idle
- Push-triggered sync — brief wake to fetch specific data

### Background sync: OS-scheduled

**Default: OS decides when.** Apps register a sync interest ("I want to check for new messages"). The OS batches all pending syncs and fires them together — one radio wake instead of N. The OS learns usage patterns (you check email at 8am → it syncs at 7:55am).

**Urgent updates: push-triggered.** Time-sensitive events (new DM, breaking alert) come via push notification, which wakes the app briefly to fetch specific data. This handles 95% of "I need this now" cases.

**Real-time exception: user-granted.** Apps that genuinely need near-real-time updates (active messaging conversations, stock trading) can request tighter sync. This costs a background mode declaration, shows the status bar indicator, and counts against the power budget. User sees the cost and can revoke.

**Principle: apps declare *what* they need, the OS decides *when*.**

### Push notifications: system push service (WebPush/UnifiedPush)

FCM cannot be used by native Expose apps — it requires Google Play Services, which requires Google certification.

**Architecture:** A system push daemon maintains a single persistent TLS connection to a push relay server (like APNs). All apps' pushes flow through this one connection. Minimal power cost — periodic keepalives aligned with modem idle cycles.

**Protocol:** WebPush (RFC 8030) / UnifiedPush compatible. Open standard, not proprietary. App backends send pushes via standard HTTP POST to a WebPush endpoint. Libraries exist in every language.

**Default server: Expo-operated.** Out of the box, the device connects to a push relay server run by Expo. It just works, no configuration needed, but this is a convenience default rather than a mandatory sign-in path.

**User-configurable.** In Settings, users can see which push relay servers they're connected to, add additional ones (self-hosted ntfy, corporate server, etc.), or remove the Expo default. Multiple relay servers can be active simultaneously.

**Server implementation:** ntfy (open source, production-ready) or a fork of it. The system push daemon is a straightforward system service.

### Cloud service boundary

Current working direction from LLP 0101. Expose-operated cloud services are convenience and control-plane services layered on top of a device that still works without them. Push, optional account identity, the directory backend, model updates, and hosted backup may default to Expo-operated services, but the device's core phone viability, local install path, and security model do not depend on those services being mandatory or exclusive.

### Telemetry, crash reporting, and diagnostics

Current working direction from LLP 0102. Stable-channel telemetry and crash upload are explicit user-consent features, not ambient entitlements the platform silently assumes. Rollout gating should rely on opt-in cohorts, dogfood, and preview channels rather than pretending universal diagnostics upload exists. Cross-app tracking is out of bounds.

### Live Activities (real-time glanceable UI)

Expose will have a Live Activities equivalent — real-time, glanceable UI on the lock screen (and potentially other system surfaces) for tracking ongoing events: delivery status, sports scores, ride tracking, timers, etc.

**Key design:** Live Activities are *not* background execution. The app provides a layout template (likely a constrained layer/render fragment in v1, with richer render-service options possible later) and data. The compositor/render-service path displays and updates it. Updates arrive via the push notification system (WebPush). The app process can remain fully suspended.

This pairs naturally with the instant app / URL-based model — a Live Activity could be the entry point for an app loaded from a URL, appearing immediately with minimal code.

### Timer coalescing

Required from day one. The OS batches CPU wakes aggressively — instead of each app/service waking the CPU independently, the system groups pending timers and services them in one wake. Implementable on mainline Linux via `PR_SET_TIMERSLACK` and `NO_HZ_FULL`. This is one of the biggest power wins iOS has over Android.

### Accessibility

Current working direction from LLP 0069 and LLP 0071. The compositor owns a unified semantic substrate; accessibility is a first consumer of that substrate, not a separate retrofit stack. Dynamic type, contrast accommodations, screen reader, and other non-visual interaction paths are launch architecture, not Phase 5 polish.

### Base system: from scratch, glibc, systemd

**Build from scratch** with a glibc-based minimal rootfs and systemd. Not postmarketOS, not a hybrid.

**Why not postmarketOS:** musl libc breaks Chromium builds, which is a core Expose feature. postmarketOS also doesn't have ports for either target device (Nothing Phone (4a) Pro or Pixel 10 Pro XL), so the main value proposition (reusing device support work) doesn't apply.

**Why from scratch over hybrid:** Since we'd need to do kernel/device bringup for the Nothing path ourselves anyway, and likely for any non-primary validation target that survives feasibility, going from scratch lets us learn the hardware deeply (essential for power management tuning), optimize the kernel and boot chain for a very small set of serious devices, and pursue direct vendor relationships where they exist. The upfront cost is higher but the long-term position is better.

**Key choices:**
- **glibc** — binary compatibility with Chromium and the broader Linux ecosystem. musl's size advantages are irrelevant on 256GB devices with 12GB RAM.
- **systemd** — service management, udev, logind, power management (sleep targets, inhibit system), cgroup resource management. postmarketOS itself migrated to systemd in v25.06 because OpenRC lacked these.
- **Nothing Phone (4a) Pro is device #1.** Snapdragon 7 Gen 4 with Adreno 722 GPU — Mesa's Turnip driver is the most mature mobile Vulkan driver. The Pixel 10 Pro XL has a Imagination DXT-48-1536 GPU (PowerVR) with no mature open-source Vulkan driver, so it remains a research candidate rather than an assumed second validation device unless LLP 0087's gates are met.

### Recovery, factory reset, and supportability

Current working direction from LLP 0103. OTA rollback, recovery mode, safe mode, factory reset, and diagnosable failure paths are part of launch readiness for a real phone. They are not cleanup work for "later when the OS is stable."

See LLP 0011 for full research.

### IPC: Binder control plane + shared-memory side channels

**Layer 1 — Compositor fast path: shared memory + eventfd.** A per-app shared memory arena where apps write high-rate compositor metadata and the render service reads it. In v1 this means layer/surface transactions and motion descriptors (LLP 0008); a future scene-graph protocol (LLP 0007) could reuse the same substrate. Zero-copy. Signaling via `eventfd` (under 1 microsecond). Encoding via Cap'n Proto or Flatbuffers. This is the hot path — must be under 1ms per frame at 120Hz.

**Layer 2 — System service IPC: Binder.** Binder (mainline Linux kernel driver) for all app-to-system-service and service-to-service communication: permission requests, notifications, sensor data, camera access, etc. 5-15 microsecond latency (10-40x faster than D-Bus). Kernel-verified caller identity on every transaction (stronger security for capability enforcement than D-Bus's socket-based identification).

**Requires building a Rust Binder userspace stack** — kernel ioctl bindings, service manager, serialization format, interface definition macros. A few months of focused work, but a one-time investment that makes every service interaction faster and more secure for the life of the OS.

**D-Bus remains for systemd internals only.** systemd exposes its APIs over D-Bus (logind, networkd, service activation). We use D-Bus (via zbus) to talk to systemd, but it's internal plumbing — apps and Expose services talk Binder.

**Note:** Binder is also Android's native IPC mechanism. If Android binary compatibility is ever explored as a future addition, having Binder as Expose's native IPC would simplify the integration.

**Capability enforcement:** The capability broker validates tokens on Binder transactions. Binder's kernel-verified caller UID/PID means the broker always knows exactly who's asking — no spoofing possible. Shared-memory side channels are established and authorized over Binder rather than replacing it.

See LLP 0013 for full research.

### Telephony: ModemManager + Shannon reverse engineering

**Deferred relative to the current pixel milestone.** Voice calls, SMS, and
cellular data remain important later phone-viability work, but they do not gate
the LLP 0151 goal of Linux-driven Exact/Expose pixels on the Nothing Phone.

**Nothing Phone (Qualcomm): ModemManager.** The Qualcomm modem speaks QMI over QRTR (mainlined in Linux). ModemManager + libqmi is proven for voice calls, SMS, and cellular data on Snapdragon hardware. This is the Phase 3 telephony target.

**Pixel 10 / Tensor-class Shannon modem path (research):** The Exynos 5400 modem uses a proprietary Samsung IPC protocol — not QMI, not MBIM, not AT commands. No open-source driver exists. If a Pixel/Tensor-class device survives the secondary-target gates, near-term telephony may require an Android compat bridge while longer-term work reverse-engineers the Shannon IPC protocol using AI-assisted decompilation (Ghidra + LLM analysis of the extracted Android RIL blob). Previous Shannon RE efforts took years manually; with AI tooling, weeks-to-months is plausible. This would be a major open-source contribution, but it is not a v1 planning assumption.

**Scope:** "Telephony" means the entire modem — voice calls, SMS, *and* cellular data. Without a working modem driver, the device is a WiFi-only tablet.

**Architecture:** A Rust telephony service wrapping ModemManager's API, exposing a clean Expose-native API to apps. The abstraction lets us swap backends (add Shannon support) without changing the app-facing API.

**VoLTE is non-negotiable** — 2G/3G networks are shutting down globally. Validate VoLTE on the Nothing Phone early.

See LLP 0019 (telephony research) for full analysis.

### Camera responsiveness: tier-1 performance goal

Current working direction from LLP 0018. Camera startup latency, zero-copy preview, zero-shutter-lag, and instant shutter feedback are core parts of the platform smoothness story, not camera-app polish.

### App trust, developer identity, and attestation

Current working direction from LLP 0020 and LLP 0045. Expose separates three things that other platforms often blur together:

1. **Package authenticity** — was this app version signed by an authorized signer for this `app_id`?
2. **Publisher identity** — who does that signer claim to be, and how strong is that claim?
3. **Device attestation** — what can the device truthfully claim about hardware-backed keys and boot state?

**Signing continuity uses long-lived app root keys.** Every app has a stable `app_id` and one or more root signing keys. Short-lived CI/release keys are allowed, but only as delegated signers authorized by the app's root key set. Expose does **not** use pure ephemeral keyless signing as the continuity anchor for updates.

**Trust tiers are explicit and user-visible:**

1. **Unsigned app** — expert override or active developer workflow only
2. **Self-signed** — signed, continuity-guaranteed, no verified real-world identity
3. **Identity-bound** — signed, continuity-guaranteed, signer bound to verified identity evidence
4. **Directory-verified** — identity-bound plus Expose Directory verification and automated safety checks
5. **System/OEM** — reserved for platform software

**Self-signed apps are allowed.** This is the open-distribution baseline. Unsigned apps require either a per-app expert override or an active developer workflow. Developer mode is for persistent debug surfaces and repeated development-build workflows, not for ordinary openness.

**Sigstore-style identity binding is an overlay, not the root of continuity.** OIDC-backed identity proofs and transparency logs are the recommended identity layer, but they sit on top of the app's root signing authority rather than replacing it.

**Directory trust is optional and additive.** The Expose Directory can verify publisher claims and publish safety signals, but it is not the gatekeeper and not the root of whether an app is installable.

**User-data permissions and privileged entitlements are separate.** Trust tier never silently grants camera, microphone, location, or photos access. Higher trust tiers may matter for unusually powerful roles such as keyboard replacement, accessibility services, always-on VPN, or other privileged system integrations.

**Key rotation and ownership transfer require signed continuity.** Root-key rotation, delegated signing, and app ownership transfer are all recorded through signed proofs and transparency logs. If ownership changes, users should be told.

**Device attestation on unlocked hardware must be truthful.** Expose may provide its own attestation root for Expose-aware services, but it will not pretend that an unlocked device is OEM-verified stock. Attestation is claim-based and separate from ordinary app installation.

See LLP 0020 for the full model, LLP 0015 for ecosystem comparison research, and LLP 0012 for hardware security/TEE background.

### Capability broker: centralized policy, local enforcement

Current working direction from LLP 0021. Expose's capability model has three layers:

1. **Declaration** in the signed capability manifest
2. **Persistent grant policy** stored by the system
3. **Runtime lease or handle** used for a specific operation or session

The key point is that the permission bit is not the actual enforcement primitive. The real authority object is the broker-issued scoped lease or handle.

**Minimal install-time approval.** The manifest declares what the app may ask for, but ordinary permissions are almost never approved during install. Important decisions happen in context at runtime.

**Binder caller identity is canonical.** Every app-to-service request arrives over Binder. Services derive the caller from Binder UID/PID and never trust app-supplied identity strings as authorization input.

**Broker owns policy; services enforce locally.** The capability broker handles prompts, persistent grants, revocation, audit logs, and privileged-role approval. System services validate broker-issued leases and handles locally, so the broker is not on the hot path for every request.

**Picker-first access is the default.** Photos, contacts, and files should prefer system pickers that return scoped handles over broad library or database permissions. Full-library access still exists, but it becomes a deliberate escalation path instead of the normal one.

**Privileged entitlements use dedicated flows.** Keyboards, accessibility services, always-on VPN, and similar roles are enabled through a system-owned Special Access flow, not ordinary first-use prompts. Trust tier affects friction here, not ordinary user-data access.

**Revocation tears down live sessions.** Changing a grant immediately blocks new leases and invalidates existing ones. Active camera, microphone, location, keyboard, accessibility, and VPN sessions are terminated promptly; stateless calls fail on the next attempt.

### Audio: PipeWire + iOS-style sessions with system-enforced focus

**PipeWire** as the audio server (mixing, routing, device management). A custom **Expose Audio Service** on top for policy (focus arbitration, session management, volume control). Apps declare an **audio session type** (ambient, media, communication, notification, alarm, navigation, accessibility, recording) and the system enforces mixing/ducking/interruption rules.

**Key design choices:**
- Focus rules are **system-enforced**, not advisory (unlike Android). When the system ducks an app, PipeWire's graph is modified server-side.
- More flexible than iOS: apps can opt into mixing (`mixWithOthers`) when it makes sense.
- `navigation` and `accessibility` are first-class session types (not hacked onto Playback).
- Volume buttons are context-sensitive (like iOS).
- Headphone disconnect pauses media (not redirect to speaker).
- Background audio requires declaring the `background-audio` capability.

See LLP 0026 for full design.

### Communication: Video calling and messaging

Expose ships two first-party communication apps — **Expose Call** (video/audio calling) and **Expose Messages** (messaging) — as system apps with deep OS integration.

**Video calling (LLP 0027):**
- **WebRTC** as the transport layer. P2P for 1:1 calls, SFU for group calls.
- Expo accounts as the primary identity. Phone numbers as secondary discovery.
- Call links let anyone join from a browser (no app, no account needed).
- AV1 preferred codec, VP9/H.264 fallback.
- Full FaceTime feature parity: group calls, PiP, portrait mode, reactions, live captions, screen sharing, call handoff.
- CallKit-equivalent SDK so third-party VoIP apps get the same system call UI.

**Messaging (LLP 0028):**
- **Flat conversation model — no sub-threads.** Quoted replies and reactions instead. Simpler than iMessage's threading.
- Custom **Expose Messages Protocol (EMP)** for Expose-to-Expose messaging. E2E encrypted (Signal Protocol). Thin relay server that never sees plaintext.
- **RCS as fallback** for cross-platform interop, **SMS/MMS as final fallback**.
- **No green/blue bubble distinction.** All conversations look the same regardless of transport. Subtle transport indicator, not a color-coded shaming mechanism.
- AI features: catch-up summaries, smart replies, action extraction, translation, voice message transcription. All on-device by default.
- Cross-platform: phone, desktop (companion daemon), web client.
- Message extensions SDK for third-party interactive content (polls, RSVPs, etc.).

**Key design choices:**
- Own protocol for Expose-to-Expose (not Matrix, not RCS-first) for full control over features, encryption, and performance.
- RCS is a fallback transport, not a foundation — carrier dependency and Google's control of Jibe make it a strategic risk.
- Privacy-first: messages stored on-device only, server deletes after delivery, contact discovery uses private set intersection.
- Read receipts and online status off by default.

### Gesture recognition: OS-level primitive with compositor arbitration

Current working direction from LLP 0033. Gesture recognition is a **system primitive**, not a per-app library concern. Three tiers:

- **Tier A (system gestures):** Compiled into the compositor. Back swipe, home gesture, notification shade pull. These always win arbitration.
- **Tier B (app declarative gestures):** Apps describe gestures via a DSL; the compositor compiles recognizers from the declarations. Tap, long press, pan, pinch, swipe — standard gestures with consistent parameters across all apps.
- **Tier C (app custom recognizers):** For gestures that can't be expressed declaratively. Run app-side but participate in the same arbitration system.

**Key design choices:**
- iOS's `UIGestureRecognizer` state machine model as the conceptual foundation, but declarative rather than imperative.
- Arbitration happens in the compositor, so system vs. app gesture conflicts are resolved before touch dispatch, not after.
- Direct-manipulation motion starts immediately during recognition — no buffered wait.
- Touch prediction for lower perceived latency.

See LLP 0033 for full design.

### Scroll physics: compositor-native

Current working direction from LLP 0034. Scroll physics run in the **compositor**, not in the app process. This is the single most important interaction to get right.

**Key design choices:**
- Exponential deceleration (iOS-style), not linear friction.
- Logarithmic rubber-banding at content edges.
- Compositor owns the physics simulation — if the app's JS thread stalls, scroll continues smoothly.
- Consistent scroll feel across all apps (not app-configurable physics, only app-configurable content bounds and snap points).
- Directional locking, nested scroll arbitration, and snap points are compositor-native.
- Start with iOS-matching parameters, then empirically test improvements on hardware.

See LLP 0034 for full design.

### Networking: systemd-networkd + iwd + Expose Network Service

Current working direction from LLP 0040. Networking uses **systemd-networkd** (link config, DHCP, IPv6) and **systemd-resolved** (DNS with DoT) as the base layer, **iwd** for Wi-Fi management (smaller and cleaner than wpa_supplicant), and a custom **Expose Network Service** for mobile-specific orchestration: network selection, metering, per-app policy, captive portal handling, and seamless Wi-Fi/cellular transitions.

**Key design choices:**
- iwd over wpa_supplicant (smaller, uses kernel crypto API, no OpenSSL dependency).
- systemd-networkd over NetworkManager (lighter, no desktop assumptions, integrates with rest of systemd).
- DNS-over-TLS via systemd-resolved by default. DoH as Phase 2.
- MPTCP for seamless network transitions (Wi-Fi to cellular without dropping connections).
- Per-app network access control aligned with the app lifecycle — background apps don't silently consume bandwidth.
- MAC address randomization on by default.

See LLP 0040 for full design.

### Performance cluster: app readiness, interaction QoS, scene-graph runtime, derived artifacts

Four related RFCs (LLP 0029–0032) address end-to-end app performance:

- **App Readiness Service (LLP 0029):** System-owned app launch and resume. Render snapshots of last UI, bounded predictive prewarming on clear user-intent signals, atomic handoff from snapshot to live frame. Goal: "tap icon -> useful visual" is a system feature, not per-app luck.
- **Interaction QoS (LLP 0030):** User interactions create **deadline-carrying work**, not just "high priority" threads. Deadlines propagate through input dispatch, render service, Binder IPC, GPU submission, and I/O. Active interaction beats background throughput every time.
- **Scene-graph-native runtime (LLP 0031):** Research into moving hot-path UI workloads (feed scroll, keyboard editing, warm resume) deeper into a retained scene-graph-native model, reducing dependence on the React reconciliation -> Fabric -> layout -> submission pipeline for the interactions that matter most.
- **Derived Artifact Cache (LLP 0032):** Ahead-of-time preparation of device-specific artifacts (Hermes bytecode, shader caches, image variants) at install/update/idle time instead of at launch time. Builds on the content-addressed package store (LLP 0009).

These are all Draft status and have open questions tracked below.

### Media framework and video

The system media framework provides hardware codec access, zero-copy video surfaces in the compositor, and DRM support for streaming services. Video recording covers real-time encoding, stabilization, and audio sync for the camera app.

**Media framework (LLP 0042):**
- **Media service daemon** owns hardware codecs and arbitrates access across apps (browser, video player, video calling, camera).
- **Zero-copy video surfaces** via DMA-BUF: hardware decoder writes directly to GPU-accessible memory, compositor samples it — no CPU copies.
- **Codec support:** H.264, H.265, VP9, AV1 hardware decode on both target SoCs. Software fallbacks via dav1d and libvpx.
- **DRM/Widevine L1** is non-negotiable. Without it, Netflix and other streaming services cap at 480p. Requires TEE integration (LLP 0012) and secure video path. Certification process with Google should start early.
- **Adaptive streaming:** HLS + DASH support for the native SDK. Browser gets this via Chromium's media stack.
- **Container demux** via libavformat (MP4, WebM, MKV, MPEG-TS).
- `expo-video` SDK for apps, `expo-media-codec` for advanced use cases.

**Video recording (LLP 0043):**
- **H.265 hardware encode** as default recording codec. H.264 as compatibility option.
- **Gyroscope-based EIS** with rolling shutter correction. Optical flow EIS as Phase 2 enhancement.
- **Audio sync** via shared monotonic clock and PTS-based muxing.
- **Fragmented MP4** container to survive interrupted recordings.
- **Thermal management:** proactive quality step-down (4K60 -> 4K30 -> 1080p) rather than abrupt recording stop.
- Modes: standard, slow motion (120fps), time-lapse, cinematic (stretch goal).

## Open questions from other LLPs

These are tracked in their respective LLPs but listed here for visibility:

- GPU driver readiness on target devices (LLP 0003) — Phase 0 validation blocker
- Compositor: Vulkan directly or through Skia? (LLP 0003)
- HDR / wide color gamut support (LLP 0003)
- Variable refresh rate (LLP 0003)
- Shader pre-compilation strategy (LLP 0003)
- Scene graph IPC design (LLP 0007)
- Scene graph security model (LLP 0007)
- React Native Fabric compatibility with scene graph (LLP 0007)
- Variable font axis animation (LLP 0006)
- Font size accessibility / Dynamic Type equivalent (LLP 0006)
- ~~Emoji rendering format: CBDT vs COLRv1 (LLP 0006)~~ — resolved 2026-08-05: COLRv1 (LLP 0095)
- Spatial audio / head-tracked audio for headphones (LLP 0026)
- Multi-device audio casting (LLP 0026)
- Pro-audio / low-latency session type for music apps (LLP 0026)
- Haptic-audio synchronization (LLP 0026)
- Ducking fade curve tuning — system-enforced or per-app configurable? (LLP 0026)
- App readiness snapshot format and predictive prewarming policy (LLP 0029)
- Interaction QoS deadline propagation and scheduling policy (LLP 0030)
- Scene-graph-native runtime and feed fast-path strategy (LLP 0031)
- Derived artifact cache and ahead-of-time preparation strategy (LLP 0032)
- Declarative gesture DSL expressiveness boundary vs. custom recognizers (LLP 0033)
- Gesture latency budgets per display refresh rate (LLP 0033)
- Gesture recognition interaction with keyboard / swipe typing (LLP 0033)
- Touch sampling rate target (LLP 0033)
- Accessibility overrides for gesture recognizers (LLP 0033)
- Variable-height content interaction with scroll snap points (LLP 0034)
- Scroll physics tuning for 120Hz vs 60Hz displays (LLP 0034)
- Scroll position as a compositor-native shared value for scroll-linked animations (LLP 0034)
- Scroll physics behavior under Reduce Motion accessibility setting (LLP 0034)
- GStreamer vs. custom media pipeline (LLP 0042)
- Widevine L1 certification timeline — business process should start immediately, in parallel with Phase 1 (LLP 0042)
- HDR video playback and HDR-SDR compositor compositing (LLP 0042)
- Chromium media integration: use our media service, direct V4L2, or hybrid (LLP 0042)
- H.265 patent licensing costs for encode — MPEG-LA + HEVC Advance (LLP 0042, LLP 0043)
- EIS crop factor tuning per device (LLP 0043)
- H.264 vs. H.265 default for recording — compatibility vs. quality vs. licensing tradeoff (LLP 0043)
- OIS metadata availability on target devices — determines OIS+EIS integration strategy (LLP 0043)
- Slow motion encoder throughput — can hardware encoders sustain 120fps at 1080p? (LLP 0043)
- Front camera EIS anchor — face-anchored vs. background-anchored stabilization (LLP 0043)
- 3A temporal smoothing tuning for video recording (LLP 0043)
