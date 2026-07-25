# LLP 0058: Implementation Sequence

**Type:** Plan
**Status:** Draft
**Systems:** All
**Author:** Charlie Cheever
**Date:** 2026-04-08
**Revised:** 2026-07-25
**Related:** LLP 0002, LLP 0004, LLP 0007, LLP 0008, LLP 0009, LLP 0010, LLP 0012, LLP 0013, LLP 0014, LLP 0017, LLP 0019, LLP 0020, LLP 0021, LLP 0026, LLP 0028, LLP 0029, LLP 0030, LLP 0032, LLP 0033, LLP 0034, LLP 0036, LLP 0037, LLP 0039, LLP 0040, LLP 0042, LLP 0043, LLP 0045, LLP 0046, LLP 0047, LLP 0048, LLP 0049, LLP 0050, LLP 0051, LLP 0052, LLP 0053, LLP 0054, LLP 0055, LLP 0056, LLP 0057, LLP 0061, LLP 0069, LLP 0071, LLP 0073, LLP 0077, LLP 0080, LLP 0083, LLP 0087, LLP 0089, LLP 0090, LLP 0091, LLP 0101, LLP 0102, LLP 0103, LLP 0104, LLP 0105, LLP 0119, LLP 0141, LLP 0143, LLP 0144

---

> **Active-direction amendment (2026-07-25):** Exact's kernel/protocol is the
> primary UI foundation. Exact Native is the preferred system-UI substrate to
> investigate under Draft LLP 0144, not an accepted blanket shell path.
> Expo/React Native remains a separate secondary compatibility tier.
> The old Step 4 Hermes/Fabric bring-up and Step 20 Expo SDK adaptation are
> explicitly deferred to a future secondary-tier activation; their checklists
> remain here as historical planning inventory, not as current gates or
> prerequisites for the primary path. Hermes remains Exact's JS/worklet
> engine and the future Expo runtime. Accepted LLP 0143 records the proposed
> bounded Exact host sequence. Exact commit
> `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f` satisfies its prior source/API
> precondition. The Plan was independently reviewed and owner-accepted on
> 2026-07-25; authorized acquisition/handoff, separate exact-byte
> integration-input approval, implementation, and required host evidence
> remain.

## Overview

Long-range implementation inventory for turning the Expose design documents into a working phone OS. The original numbering records useful dependencies, but it is no longer a claim that every numbered step is on the active critical path. The goal remains to always have something runnable — never go more than a week or two without being able to boot and see progress.

This plan is now explicitly organized around **one schedule-driving goal**: clear the **Reference Phone** bar from LLP 0104 on one primary Qualcomm-family device. That means clearing LLP 0091's Bar B ("real phone viability") and enough of Bar C to make honest support claims, before treating broader platform ambitions as launch blockers.

The supported public Exact streaming host-session/action API now exists at
the commit pinned by Accepted LLP 0143. Its independent review, exact-blob
owner acceptance, and two operational grants are recorded. The next
renderer-host gates are the authorized acquisition/handoff, separate
exact-byte integration-input approval before compilation, implementation, and
required evidence. Draft LLP 0144 separately owns the proposed Exact Native
system-UI architecture. In this document, Step 4 and Step 20 are
secondary-tier activation work and are excluded from the schedule-driving
spine. The remaining phone work is prioritized by what LLP 0104 actually
requires, together with Step 23 tuning and the supportability /
final-user-critical work in Step 25.

---

## Step 0: Boot Linux and Secondary-Target Feasibility

**Phone-lane starting point.** Scripts and docs exist
(`phase0-getting-started.md`). The current product-side host prerequisite is
the input-admission, implementation, and evidence sequence described by
Accepted LLP 0143; its Exact source/API, review, acceptance, and
operational-authorization prerequisites are satisfied. This heading does not
make device work a prerequisite for that host/static work.

Nothing Phone is the only assumed primary bring-up target in Phase 0. In parallel, run a bounded feasibility probe for one non-primary research candidate per LLP 0087. The current candidate is Pixel 10 Pro XL, but it is not treated as device #2 unless it advances through the documented gates.

> **Refs:** LLP 0039 (Kernel Foundation Rationale), LLP 0011 (Base System Selection), LLP 0016 (Key Decisions Log), LLP 0091 (Hardware Reality and Device Priorities), LLP 0104 (Reference Phone Exit Criteria)

### 0a: Nothing Phone (4a) Pro — primary target
- [ ] Set up the build machine (Ubuntu 24.04 on mini PC)
- [ ] Extract firmware blobs from stock Nothing OS
- [ ] Unlock bootloader
- [ ] Build an ARM64 kernel with the required Qualcomm paths enabled; if upstream still lacks `sm7750` DT support, use the stock `vendor_boot` / `dtbo` path as the temporary board-description substrate for the first boot experiment
- [ ] Create minimal initramfs (BusyBox shell)
- [ ] `fastboot boot` — get to a shell prompt over serial/framebuffer

### 0b: Current non-primary research candidate (Pixel 10 Pro XL) — Gate 1 feasibility probe (parallel)
Detailed bounded attack plan: LLP 0105.

- [ ] Unlock bootloader, extract firmware blobs
- [ ] Build mainline kernel with Tensor G5 defconfig
- [ ] **GPU driver validation:** The Pixel 10 uses an **Imagination DXT-48-1536 (PowerVR) GPU** — not Mali. There is no mature open-source Vulkan driver in Mesa for this GPU. Evaluate: (a) Mesa PowerVR/imagination driver maturity, (b) proprietary blob from Imagination/Google, (c) defer Pixel 10 if neither path works.
- [ ] If Vulkan works: run `vulkaninfo`, simple triangle demo, and record whether the device should `Advance` as the active research candidate for Gate 2 work
- [ ] If Vulkan doesn't work: document the gap, `Park` or `Drop for now`, and continue with Nothing Phone as the sole schedule-driving target

**Done when:** Nothing Phone kernel boots and you see a `#` prompt. The current non-primary research candidate has an explicit `Advance`, `Park`, or `Drop for now` state from the Gate 1 probe.

**Risk:** The current non-primary GPU path is the open question. If the open Vulkan path is not viable, the device should be parked or dropped rather than distorting the primary schedule. See LLP 0087 for the target-class split and promotion gate.

---

## Step 1: Display, Touch, GPU

Still bare-metal Linux on the Nothing Phone. No userspace yet beyond BusyBox. (Non-primary display/touch/GPU work proceeds in parallel only if Step 0b advanced the current research candidate.)

> **Refs:** LLP 0003 (Graphics Stack Research)

- [ ] Get the display panel working (DRM/MSM driver, find the right DSI parameters from stock DT)
- [ ] Get touch input working (Goodix or Focaltech I2C driver)
- [ ] Load Adreno firmware, confirm GPU is recognized (`/sys/class/gpu/`)
- [ ] Build Mesa (Turnip) from source, run `vulkaninfo` — confirm Vulkan works
- [ ] Run a simple Vulkan triangle demo on the framebuffer
- [ ] Measure: does Turnip Vulkan get 60fps for a simple scene? 120fps?

**Done when:** You can draw a Vulkan triangle on screen and register touch events.

**Risk:** If Turnip on this specific Adreno variant is broken, everything downstream is blocked. This is the feasibility gate.

---

## Step 2: Minimal Userspace

Move from BusyBox to a real-ish Linux system.

> **Refs:** LLP 0011 (Base System Selection)

- [ ] Design partition layout: root, user data, content-addressed store (LLP 0009), vendor firmware
- [ ] Set up a proper root filesystem (debootstrap or build from scratch)
- [ ] Get systemd running as init
- [ ] Get Wi-Fi working (ath11k/ath12k firmware + iwd) — this unlocks SSH from your Mac
- [ ] Get Bluetooth scanning at least (bluez, confirm the chip responds)
- [ ] Set up a cross-compilation workflow so you can build on Mac/build-machine and push to phone quickly
- [ ] Persistent storage: mount user data partition, verify writes survive reboot

**Done when:** Phone boots to a systemd-managed system with persistent storage, you can SSH into it over Wi-Fi.

---

## Step 3: Compositor, Semantics, and Interaction Foundations

The first real phone/compositor code. Write it in Rust. This step builds the compositor-native motion layer (LLP 0008) — not the full unified renderer (LLP 0007), which comes later once motion quality is proven. The focus is: own motion at the compositor level, prove it feels great.

> **Refs:** LLP 0007 (Unified Renderer — future target), LLP 0008 (Compositor-Native Motion — build this first), LLP 0010 (Golden Interactions), LLP 0014 (Keyboard — privileged compositor surface), LLP 0033 (Gesture Recognition), LLP 0034 (Scroll Physics), LLP 0046 (Haptics), LLP 0047 (Touch Prediction), LLP 0048 (Display Refresh Rate), LLP 0069 (Agent-Native Operating System), LLP 0071 (Accessibility)

**Architectural decision: Wayland vs. custom protocol.** Going wlroots-based means you get a working compositor skeleton faster and better compatibility with existing Linux apps. Going custom against libdrm/libinput means more control over the layer protocol (LLP 0008) but more initial work. **Decide this before writing code** — it affects the Exact renderer host, any future Step 4 React Native adapter, and the compositor's long-term architecture.

- [ ] Compositor skeleton (resolve Wayland vs. custom decision above)
- [ ] Render a solid color fullscreen, then a gradient, then a moving rectangle
- [ ] Handle touch input — move a rectangle around the screen
- [ ] Target 120fps from the start — measure frame timing, log dropped frames
- [ ] Basic Skia integration: render text, rounded rectangles, simple UI primitives via Skia + Vulkan backend
- [ ] Display a clock or status bar — something that looks like a phone UI
- [ ] **Compositor semantic tree skeleton:** stable node IDs, roles, labels, state, and actions live alongside the rendered scene from the start (LLP 0069 / LLP 0071)
- [ ] **Semantic-first core primitives:** buttons, text fields, lists, dialogs, status items, and gesture surfaces emit semantics by default rather than treating accessibility as later metadata
- [ ] **Semantics inspection and audit tooling:** dump the semantic tree, highlight focus order, and fail obvious missing-label / missing-role cases on system surfaces during development
- [ ] Touch prediction prototype: extrapolate touch position to reduce perceived latency (LLP 0047) — build this early, don't defer to polish
- [ ] Adaptive refresh rate: switch between 60/120Hz based on activity, drop to low rate when idle (LLP 0048) — critical for power
- [ ] Gesture recognition — Tier A system gestures (swipe directions, tap vs. long-press, pinch) as compositor-native primitives (LLP 0033). Basic Tier B pan recognizer for scroll. Full Tier B (app-declared gesture DSL compiled to compositor kernels) advances through the Exact host path and Step 23; a future Step 4 adapter must map Expo declarations into the same contract.
- [ ] Scroll physics engine: exponential deceleration, rubber banding at edges, tap-to-stop, directional locking (LLP 0034) — compositor-owned, not app-level
- [ ] Haptic feedback integration: tap confirmation, rubber-band edge feel, scroll snap haptics (LLP 0046) — haptics are a system primitive, not polish
- [ ] Scrollable list of items that responds to touch — proves gesture + scroll + haptics + rendering work together
- [ ] Crude on-screen keyboard stub (grid of buttons, no autocorrect) — needed for Wi-Fi passwords, dev testing, and anything requiring text input before the real keyboard (Step 7). Not the final architecture; just enough to unblock the Exact host vertical and Steps 5–6. A future Step 4 reuses it for Expo bring-up.
- [ ] **Start the Golden Interactions benchmark suite** (LLP 0010) — even if you only have 3 tests (scroll latency, gesture recognition timing, frame pacing). Run continuously from here on.

**Done when:** Compositor draws UI primitives at 120fps, responds to touch, handles basic gestures, scrolls smoothly with haptic feedback, and exposes a coherent semantic tree for those same surfaces. Benchmark suite and semantic inspection tooling are running.

---

## Step 4 (Deferred Secondary Activation): Hermes + React Native on the Compositor

This was the original Expo-primary integration milestone. Its checklist
remains useful for a future, explicitly funded Expo/React Native compatibility
activation, but it is **not** the current renderer-host gate and is not a
prerequisite for the primary Exact path. Accepted LLP 0143 records the
bounded Exact host vertical; its source/API, review, acceptance, and
operational-authorization prerequisites are satisfied, but input admission,
implementation, and evidence remain.

A future activation of this step must pin the RN/Hermes/Fabric inputs and
restore LLP 0141's published-app conformance gate before any item below
receives current-program credit.

> **Refs:** LLP 0008 (layer protocol for motion), LLP 0013 (IPC — shared-memory fast path), LLP 0031 (future runtime fast paths), LLP 0069 (Agent-Native Operating System), LLP 0071 (Accessibility)

### 4a: Hermes runs on the phone
- [ ] Build Hermes for ARM64 Linux (not Android, not iOS — bare Linux)
- [ ] Run a JS script that prints to stdout — proves the engine works

### 4b: Fabric renders into app-owned surfaces
- [ ] Build React Native Fabric renderer targeting app-owned headless surfaces (no platform UI yet)
- [ ] "Hello World" component tree renders to an in-memory surface
- [ ] Verify: View, Text, Image, ScrollView produce the expected layout
- [ ] Fabric-to-compositor semantic emission for standard components: roles, labels, value/state, focus order, and action affordances ship with the first working component set
- [ ] Missing-semantic warnings for standard controls in development builds so Expo apps fail loudly when they fall off the semantic contract

### 4c: Shared-memory layer transaction transport
This is the hot-path IPC for LLP 0008's v1 contract and the most performance-critical communication channel in the entire system. Build the memfd/eventfd path for surfaces, stable layer identities, transforms, clips, and motion descriptors. Do **not** make general scene-graph submission the baseline assumption here.

- [ ] Define the shared-memory layer transaction protocol: memfd arena per app, eventfd signaling, encoding for stable layer identities, transforms, clips, and motion descriptors (LLP 0013)
- [ ] Write a custom `RendererBinding` that submits Fabric-backed surfaces plus layer state to the compositor via this protocol
- [ ] React Native content appears on the phone screen for the first time
- [ ] Measure: layer-transaction submission latency must be <1ms including all overhead

### 4d: Touch events flow back
- [ ] Touch events from compositor → React Native → re-render
- [ ] A button you can tap, a list you can scroll — interactive React Native UI on the phone

### 4e: Expo bootstrap
- [ ] Basic Expo module loading (just enough to run a simple Expo app)
- [ ] `expo start` on your Mac → app appears on the phone (dev workflow)

**Secondary activation is done when:** A React Native component tree renders on the phone screen, responds to touch through the v1 layer/surface contract, and contributes correct semantic nodes to the compositor-owned tree.

**Expo/RN dev tooling starts here when the secondary tier is activated.** The
primary Exact build-run-inspect loop starts with an accepted and authorized
LLP 0143 execution and must not wait for this step. Neither path should
treat dev tooling as a Step 27 concern.

**Historical note:** under the Expo-primary sequence this was described as the
"it's real" moment. Under the active direction, that role belongs to a
creditable Exact renderer-host vertical after LLP 0143's remaining governance,
admission, implementation, and evidence gates clear.

---

## Step 5: IPC and System Service Foundation

Step 3 establishes the framework-neutral compositor transaction boundary. An
accepted and authorized LLP 0143 execution must prove a bounded Exact
producer-to-Expose scene/input/semantics host vertical without claiming a
production compositor. This step builds the structured service layer on top.
A future Step 4c React Native host adapts to the same boundary rather than
owning it.

> **Refs:** LLP 0013 (IPC Mechanisms — Binder layer), LLP 0021 (Capability Broker — service identity model)

- [ ] Rust Binder userspace bindings (ioctl wrappers, service manager, serialization)
- [ ] First Binder service: a trivial echo/ping service to prove the stack works
- [ ] Define the service manager: how services register, how apps discover them
- [ ] Process launcher: start an app as a sandboxed Linux process (namespaces + seccomp baseline)
- [ ] **Provisional development install contract:** before the formal package system (Step 19) exists, every dev-installed app still needs a machine-readable contract. Define a lightweight dev-time install record containing:
  - app ID
  - signer identity or explicit `Unsigned` marker
  - declared capability families, background modes, and privileged-entitlement requests
  - install source (`paired_host`, `local_file`, etc.)
  - trust tier (`self_signed`, `identity_bound`, `unsigned`)
- [ ] **Signed provisional capability manifest:** self-signed and signed development builds carry the same declaration model the capability broker will later use for `.xpk` installs. This keeps Step 9 mechanically consistent with LLP 0009/0021 instead of authorizing apps by Binder identity alone.
- [ ] **Unsigned dev-build path:** repeated unsigned edit-build-run workflows are allowed only from a paired development host with developer-mode policy from LLP 0045. One-off unsigned launches outside that workflow require an explicit expert override and remain marked `Unsigned` everywhere relevant in system UI.

**Done when:** An app process can call a system service over Binder and get a response. Binder caller identity is verified, and every dev-installed app has a provisional signed capability contract or an explicit unsigned override state.

---

## Step 6: App Lifecycle, Sandbox, and Readiness

Make it possible to run multiple apps safely. The App Readiness Service (LLP 0029) is core platform architecture, not late-stage polish — it defines the system's answer to launch and resume latency. Build it here alongside app lifecycle, not in a tuning step.

> **Refs:** LLP 0017 (Power Management & App Lifecycle), LLP 0021 (Capability Broker — sandbox enforcement), LLP 0029 (App Readiness, Predictive Launch and Resume), LLP 0056 (Wake, Unlock, and First Interaction Latency)

- [ ] App launch: process creation, select the declared Exact runtime profile (Contract Native/no-JS or Hermes-backed JS through `ibex`), and attach Exact renderer-host output to a compositor surface. A future Expo profile adds Hermes/Fabric attachment under deferred Step 4.
- [ ] App suspend/resume: freeze background apps (SIGSTOP or cgroup freezer) — default-suspended model per LLP 0017
- [ ] Task switcher: compositor manages multiple app surfaces, switch between them
- [ ] Sandbox enforcement: Landlock + seccomp profiles per app
- [ ] Background task completion (~30s grace period, the first regulated background mode from LLP 0017)
- [ ] Kill and reclaim: OOM policy that kills background apps by priority
- [ ] **Memory / readiness budget baseline** (LLP 0050): establish `active_interaction`, `foreground_ready`, `warm_background`, and `cold_background` classes. Protect the foreground milestone path first; do not optimize for maximum resident app count.
- [ ] **Interaction shield baseline** (LLP 0050): avoid synchronous reclaim, compaction, large writeback, and broad speculative work during active interaction timelines from LLP 0030 whenever possible.
- [ ] **App Readiness Service** (LLP 0029) — built in phases. The architecture for all four subsystems is designed here; implementation is incremental:
  - **Phase 1 (build now):** Snapshot manager — capture app state on suspend, redact secure text, invalidate on update/permission-revocation/logout. This is the minimum for instant-feeling app resume.
  - **Phase 2 (build now):** Activation coordinator — handoff from snapshot to live content without visible gap.
  - **Phase 3 (architecture now, complete in Step 23):** Prediction engine — predict next app from touch-down, notification, app-switch signals. Initial heuristics here; accuracy tuning in Step 23.
  - **Phase 4 (architecture now, complete in Step 23):** Prewarm engine — bounded startup work in stages (code mapped → process at checkpoint). Initial prewarm support here; budget tuning and adaptive profiles in Step 23.
- [ ] Readiness tiers: Cold → Snapshotted → Primed → Prewarmed → Active. Prewarmed apps are first to be reclaimed under memory pressure (compatible with suspended-by-default lifecycle).

**Done when:** You can launch two apps, switch between them, the background one is frozen, and re-launching a recently-used app shows a snapshot instantly while the live surface activates. App readiness is system-owned, bounded, and visible in traces. Prediction and prewarm are functional with initial heuristics; tuning deferred to Step 23.

---

## Step 7: System Keyboard

The system keyboard is a candidate for **Exact Native system UI** under Draft
LLP 0144, not an accepted placement. That Draft proposes proving a separate
process first and treating same-pass compositor embedding as a keyboard-only
promotion that must earn its latency, fault-containment, and recovery case.
Adversarial-content handling and IME engine/library work remain outside the
compositor process under the proposal. This is deep system infrastructure that
everything from lock screen to browser to messaging depends on.

> **Refs:** LLP 0014 (Keyboard and Text Input), LLP 0036 (Built-in Apps — keyboard as Phase 2 enabler), LLP 0046 (Haptics), LLP 0052 (Text Editing Fast Path)

- [ ] **Input Method Manager** in the compositor: keyboard lifecycle, touch routing, text protocol, layout switching. Communicates with input methods via shared-memory IPC (Layer 1 from LLP 0013) for scene graph/touch and Binder (Layer 2) for lifecycle.
- [ ] **If LLP 0144 is accepted, system keyboard as a privileged Exact Native
      producer:** prove the separate-process path first, including bounded
      transport and recovery. Promote only the minimal renderer/kernel
      instance into the compositor if LLP 0014's measured latency bar cannot
      otherwise be met and LLP 0144's fault-containment gate passes. Must
      support QWERTY and number-pad layouts, multi-language, autocorrect,
      marked text (CJK), undo/redo, and smooth field-to-field transitions
      without keyboard dismissal.
- [ ] **Text input protocol:** Bidirectional — app → IMM (field focus, config), IMM ↔ keyboard (touch, text operations), keyboard → app (committed text). Support concurrent editing with conflict resolution.
- [ ] Key feel haptics: per-key haptic feedback via LLP 0046
- [ ] Paste bypasses keyboard for privacy — keyboard is notified paste occurred but not content
- [ ] Globe key: compositor-rendered, 44x44dp bottom-left, always present, guaranteed keyboard switcher
- [ ] Sensitive field handling: password/payment fields can restrict text visibility
- [ ] **Third-party keyboard support** (architecture only, not polished): capability-gated `input_method` apps run as privileged apps using shared-memory IPC, ~0.5-1ms added latency vs. native. System keyboard remains default and fallback — cannot be disabled.
- [ ] Dictation pluggability: `InputSource` provider protocol for apps like Whispr Flow (concurrent mode with 800ms idle timeout)

**Deferred:** Glide/swipe typing is a high-priority goal but deferred to post-launch per LLP 0014.

**Done when:** You can type fluently into any text field, with autocorrect, multi-language support, and <16ms touch-to-character latency. Keyboard handles password fields, paste, and field switching correctly.

---

## Step 8: Shell, Home Screen, Lock Screen, and Terminal

The "launcher" — the app you see when you swipe home. The lock screen requires notification service and biometric auth (LLP 0036), so those are built here too, not deferred.

> **Refs:** LLP 0002 (Expose OS Architecture — terminal as product identity), LLP 0012 (Hardware Security TEE), LLP 0033 (Gesture Recognition — system gestures), LLP 0036 (Built-in Apps — lock screen dependencies and early Terminal), LLP 0029 (App Readiness — unlock depends on readiness), LLP 0056 (Wake/Unlock Latency), LLP 0069 (Agent-Native Operating System), LLP 0071 (Accessibility)

- [ ] Resolve LLP 0144; if accepted for this surface, implement Home/Launcher
      as an admitted Exact Native producer with the approved process boundary
- [ ] App grid/list with icons
- [ ] System gestures wired up: swipe up for home, swipe from edge for back, swipe down for notification shade (uses the Tier A gesture recognition built in Step 3)
- [ ] Status bar: time, battery, Wi-Fi/cellular indicators
- [ ] Quick settings panel
- [ ] Shell semantic audit: home screen, notification shade, quick settings, and lock screen all expose correct traversal order, labels, actions, and protected-surface redaction rules from first implementation
- [ ] **Terminal app:** launcher-visible terminal emulator backed by a real PTY and shell environment. This is an early debugging surface and part of the product identity, not a hidden developer-only tool.
- [ ] **Notification system service** (LLP 0036 Phase 2 enabler): daemon that accepts notifications from apps and system services, manages shade/banners/badges. Must be functional before lock screen — lock screen displays notifications.
- [ ] **Biometric auth service:** Fingerprint reader bring-up + enrollment + unlock. LLP 0036 lists this as a lock screen dependency, not daily-driver polish. If fingerprint hardware bring-up is blocked, fall back to PIN-only but build the auth service abstraction now.
- [ ] **TEE integration and key storage** (LLP 0012): Biometric templates and credential keys must be stored in hardware-backed secure storage, not the normal filesystem. Users switching from stock Android expect non-extractable private key material.
  - TEE bring-up: identify and initialize the vendor TEE on Nothing Phone (Qualcomm QTEE). Pixel 10 uses Trusty — different TEE, same abstraction boundary.
  - Hardware-backed keystore: generate and store biometric enrollment keys, PIN/password credential keys, and device identity keys in TEE/SE. Keys are non-extractable even if the normal world is compromised.
  - Secure rate limiting: PIN/password attempts bounded by TEE-enforced delay (prevents brute force even with root access to Linux side).
  - Attestation verifier: verify boot state and TEE integrity. Required for PassKey support.
  - Abstract the TEE interface so the same auth service works across vendor TEEs (QTEE, Trusty).
- [ ] **Lock screen** (depends on notification service + biometric auth + compositor): display notifications, biometric unlock, PIN/password fallback. Wake-to-first-interaction target: <500ms from button press to usable surface (LLP 0056). Unlock is not "done" when the animation ends — it's done when the first post-unlock tap/swipe lands into a responsive surface (LLP 0056). This depends on the App Readiness Service (Step 6) prewarming the likely next surface before unlock begins.

**Done when:** It looks and feels like a phone when you pick it up. You can unlock it with fingerprint or PIN, see notifications on the lock screen, see apps, launch them, go home, and open a real terminal from the launcher. Wake-to-usable is under 500ms.

---

## Step 9: Core System Services

Build out the services that apps actually need. The capability broker uses the provisional development install contract from Step 5 until the formal package system (Step 19) is ready.

> **Refs:** LLP 0021 (Capability Broker), LLP 0009 (App Bundles — capability manifest schema), LLP 0020 (App Trust & Developer Identity), LLP 0028 (Messaging — push service dependency), LLP 0101 (Cloud Services and Federation)

- [ ] **Capability broker:** Declaration → grant → runtime lease model (LLP 0021). Default-deny, picker-first for photos/contacts/files. System-owned prompt UI. Binder caller identity as root of authorization. Only foreground-visible apps can trigger permission prompts.
- [ ] **Capability-broker bridge for provisional dev manifests:** until `.xpk` installs land, the broker enforces declared capabilities from Step 5's provisional signed manifests. This is a compatibility bridge, not a separate security model.
- [ ] **Contacts provider and contact picker** (LLP 0036 Phase 3, but the system layer is needed before Messages/Phone): contacts database, SIM import, capability-gated picker flow via broker. Distinct from the Contacts app UI (Step 22).
- [ ] **Push service** — first-party platform infrastructure, not Messages-specific (LLP 0028). Architecture: one persistent TLS connection per device to the default Expose push gateway using a WebPush/UnifiedPush-compatible model per LLP 0101. Push content never includes message plaintext — push only signals "app X has data, fetch it." At-least-once delivery, 30-day retention window. **This is load-bearing infrastructure for notifications, messaging, and all real-time features, but it must remain independent from whether the user signs into an Expose account.**
- [ ] **Account / session service** (LLP 0036 Phase 2 enabler): optional device sign-in, token management, account-linked device identity. Required for contacts sync, Messages, Expose Call, and cross-device features, but **not** for core phone viability. Minimal version here; full account system in Step 21 adds signup flow and cross-device continuity.
- [ ] **Settings app:** Wi-Fi, Bluetooth, display, sound, about — the basics
- [ ] **File system access:** Scoped storage, media picker, document picker (brokered object access per LLP 0021)
- [ ] **Clipboard:** System clipboard service
- [ ] **Alarm scheduling service:** RTC wake registrations and alarm delivery separate from app timers. This is built early because `Clock` must prove suspend wake, notification delivery, and alarm audio before daily-driver claims are credible.

**Done when:** An app can request a permission, show a notification, receive a push, access contacts through the picker, sign into an account, read a file through the picker, and register an alarm with a system-owned wake path.

---

## Step 10: Power Management

A phone that dies in 2 hours is unusable. This can't wait for polish.

> **Refs:** LLP 0017 (Power Management & App Lifecycle), LLP 0035 (Screen Brightness), LLP 0048 (Display Refresh Rate — idle rate reduction), LLP 0049 (Hardware Plane Offload — power savings from direct scanout), LLP 0055 (Thermal Degradation Policy)

- [ ] CPU frequency governors (schedutil or similar)
- [ ] Display sleep/wake on timeout and power button
- [ ] Suspend-to-RAM (s2idle as fallback) — phone sleeps when screen is off. **Suspend reliability is the biggest gap in Linux mobile** (LLP 0017) — invest time here.
- [ ] Wake sources: touch, power button, modem events (incoming call/SMS), timers
- [ ] Timer coalescing (PR_SET_TIMERSLACK, NO_HZ_FULL, batch CPU wakes) — from day one, not as optimization (LLP 0017)
- [ ] Battery monitoring: read charge level from fuel gauge, expose to status bar
- [ ] Cgroup freezer integration with app lifecycle (Step 6) — frozen apps get zero CPU
- [ ] Hardware plane offload for static/video content — bypass GPU composition for direct scanout to save power (LLP 0049)
- [ ] Thermal policy: degrade gracefully under thermal pressure — reduce refresh rate, throttle background work, notify apps (LLP 0055)

**Done when:** Phone lasts a reasonable amount of time with screen off. Battery percentage shows in the status bar.

---

## Step 11: Audio System

Audio must come before telephony — you can't route call audio without it.

> **Refs:** LLP 0026 (Audio System & Mixing Policy)

- [ ] PipeWire bring-up (replace bare ALSA)
- [ ] Expose Audio Service: session-based focus policy with session types — ambient, media, communication, navigation, notification, ringtone, alarm (LLP 0026)
- [ ] Speaker, earpiece, and headphone jack routing
- [ ] Bluetooth audio (A2DP, HFP via PipeWire + bluez)
- [ ] Volume buttons context-aware by session type
- [ ] Media controls in notification shade / lock screen
- [ ] Microphone access control (capability-gated via LLP 0021)
- [ ] **Clock app:** alarm, timer, stopwatch, world clock. Build this here, not in polish, because it is the cheapest real validation that notification delivery, suspend wake, alarm scheduling, and audio session policy all work together.
- [ ] Alarm audio path validation: alarms wake the device from suspend, surface through the notification system, and play through the `alarm` audio session class rather than ordinary media policy.

**Risk:** PipeWire's mobile maturity — hardware codec/DSP integration may need vendor-specific UCM profiles and SPA plugins. Power management designed for plugged-in desktops. Bluetooth edge cases (profile switching, LE Audio). Expose Audio Service is a policy layer *above* PipeWire, so subsystems can be replaced without redesigning the policy model.

**Done when:** Music plays through speaker and Bluetooth, volume buttons work, earpiece routing is ready for calls, and alarms fire reliably after suspend.

---

## Step 12: Networking Stack

Move from bare iwd/systemd-networkd to the managed networking layer.

> **Refs:** LLP 0040 (Networking Stack)

- [ ] Expose Network Service (policy daemon) — score and select best path (Wi-Fi preferred, signal strength, reachability, metered/unmetered)
- [ ] Captive portal detection and handling — validate connectivity before switching to avoid the no-internet Wi-Fi trap
- [ ] Per-app network access control and data usage attribution (cgroup/classid per app)
- [ ] DNS-over-TLS via systemd-resolved
- [ ] Cellular data (ModemManager + QMI on Nothing Phone) — this may overlap with Step 13
- [ ] Metering and budgets: classify networks, per-app toggles for cellular, system warnings (LLP 0040)
- [ ] MPTCP for seamless Wi-Fi → cellular transitions (power-aware: cellular subflow only when Wi-Fi degrades)

**Done when:** Apps can make HTTP requests through the managed network stack, Wi-Fi connects reliably, captive portals work.

---

## Step 13: Sensors and Location

The hardware underneath expo-sensors and expo-location.

- [ ] Accelerometer, gyroscope, magnetometer (I2C/SPI drivers, verify with `iio` subsystem)
- [ ] Proximity sensor (screen-off-during-call depends on this)
- [ ] Ambient light sensor (auto-brightness, LLP 0035)
- [ ] GPS/GNSS bring-up (Qualcomm GNSS via QMI or dedicated UART)
- [ ] Location service: GPS + Wi-Fi positioning, capability-gated per-app access (LLP 0021)
- [ ] Sensor service: batched delivery, power-aware sampling rates

**Done when:** `cat /sys/bus/iio/devices/*/in_accel_*` returns data. GPS gets a fix. Location service responds to app queries.

---

## Step 14: Telephony

Making it a phone. Requires audio (Step 11) and networking (Step 12).

> **Refs:** LLP 0019 (Telephony Stack)

- [ ] ModemManager + libqmi bring-up on Nothing Phone's Qualcomm modem (Snapdragon 7 Gen 4 — QMI over QRTR, proven path per LLP 0019)
- [ ] Modem firmware loading — extract from Android image, load via `qcom_q6v5_mss` driver
- [ ] SIM detection, network registration, signal strength
- [ ] VoLTE validation — **non-negotiable**, 2G/3G shutdown progressing, validate early (LLP 0019)
- [ ] Voice calls (dialer app, audio routing via PipeWire, call UI, proximity sensor screen-off)
- [ ] SMS send/receive
- [ ] Cellular data (APN configuration using Apache-licensed Android APN database, mobile data toggle)
- [ ] Wake-from-suspend on incoming call/SMS (integration with power management, Step 10)
- [ ] Emergency calling — **legal requirement** in most jurisdictions for any device with a cellular radio. Has testing, certification, and liability implications. Don't ship without this working and tested.

**Risk:** Modem bring-up is notoriously painful and underdocumented. Modem firmware loading is fragile. VoLTE support in ModemManager may have gaps on this specific hardware.

**Done when:** You can make and receive phone calls and texts. Emergency calling works.

---

## Step 15: Media Framework and Video Pipeline

Video playback and hardware encode/decode are prerequisites for the browser (YouTube), camera (video recording), and video calling.

> **Refs:** LLP 0042 (Media Framework and Video Pipeline), LLP 0043 (Video Recording Pipeline)

- [ ] Hardware video decode bring-up (V4L2 stateless codec or Venus driver for Qualcomm)
- [ ] Hardware video encode bring-up (H.265/H.264)
- [ ] GStreamer or FFmpeg integration for container demuxing/muxing
- [ ] Expose Media Service: playback sessions with audio session integration (LLP 0026)
- [ ] DRM/protected content pipeline (Widevine L1 if available — required for Netflix/streaming in browser)

**Done when:** Hardware-accelerated video decode and encode work. A test app can play an H.265 video file smoothly.

---

## Step 16: Web Browser

A browser makes the device usable for everyday tasks — more critical than camera for daily driving. **Long lead time** (LLP 0036) — start the Chromium build as early as capacity allows, even if it ships later. The Chromium porting work is 8-12 weeks of specialized effort that can run in parallel with Steps 10-14.

> **Refs:** LLP 0036 (Built-in Apps — long-lead item), LLP 0042 (Media Framework — video playback in browser depends on Step 15)

- [ ] Chromium build for Expose (Linux ARM64 + Ozone/Wayland + Vulkan)
- [ ] Browser app (tabs, navigation, URL bar)
- [ ] Video playback in browser (YouTube — depends on hardware decode from Step 15)
- [ ] Download manager
- [ ] Integration with system: share sheet, default browser, link handling
- [ ] Web content works — YouTube, Google Docs, etc.

**Risk: Chromium is a massive, permanent maintenance burden.** Building Chromium for a custom Linux ARM64 platform involves Ozone/Wayland integration, GPU process sandboxing, codec integration, and ongoing security patches. This is not a one-time task — it requires continuous investment.

**Done when:** You can browse the web, watch YouTube, log into your accounts.

---

## Step 17: Swift / Objective-C Source-Port Foundation

Make it practical for a developer who owns an iOS source repo to target Expose
without turning broad UIKit compatibility into a launch-critical milestone.
See LLP 0061 for the runtime/SDK contract and LLP 0119 for the source-port
workflow. This strengthens the developer story, but it must not displace the
primary Exact renderer-host path or any system-UI work later accepted under
Draft LLP 0144. Expo/React Native is a separate secondary compatibility tier.

- [ ] Swift toolchain targeting Expose (native ARM64 Linux binaries)
- [ ] Objective-C runtime (libobjc2) and Swift interop
- [ ] Foundation and Dispatch support (swift-corelibs-foundation)
- [ ] `expose ios doctor`: inspect Xcode/SwiftPM/CocoaPods inputs, target graph, Info.plist, entitlements, assets, and likely blockers
- [ ] `expose ios import`: generate `.expose/ios/` state, package manifest draft, capability manifest draft, target map, extension plan, and recipe lock
- [ ] `expose ios build`: reach structured build failures with normalized compatibility error codes
- [ ] Patch queue and migration recipe scaffolding for reviewable source adaptations
- [ ] Compatibility packaging metadata from LLP 0009: profile requirements, runtime-pack digest, adapter pack requirements, recipe lock digest, and source-port report digest
- [ ] Validate one Foundation-heavy library or utility app as a normal Expose package
- [ ] Validate at least one real Xcode-origin project through doctor/import/build/package
- [ ] Prove notification and permission mapping on a small end-to-end sample

Broad UIKitCompat, Auto Layout, SwiftUI source compatibility, and medium-complexity UIKit app portability are **not** launch-critical at this stage. Treat them as follow-on work once phone fundamentals (browser, telephony, camera, power, readiness) are stable.

**Done when:** Real Swift / Objective-C code and at least one Xcode-origin project reach a signed `.xpk` or a structured build-to-first-failure report with reviewable capability manifests, working Foundation/Dispatch behavior, and clear source-port gaps.

---

## Step 18: Camera

**Long lead time** (LLP 0036) — camera ISP bring-up and tuning is 8-12 weeks of specialized work. Start as early as capacity allows, in parallel with other steps.

> **Refs:** LLP 0018 (Camera Pipeline), LLP 0043 (Video Recording Pipeline)

- [ ] Camera readiness service integration: prewarm on lock-screen gesture, icon tap, and other explicit camera intents; keep bounded AE/AF/ISP standby where privacy and power policy allow (LLP 0018)
- [ ] libcamera integration for Nothing Phone's camera sensors
- [ ] Zero-copy viewfinder path (camera → DMA-BUF → compositor), with hardware plane offload where possible for power per LLP 0049
- [ ] Preview startup and stability targets: live preview should feel prewarmed, maintain frame stability, and avoid preview-first-frame stalls during ordinary launch paths
- [ ] Photo capture with zero-shutter-lag ring buffer and instant perceptual feedback (haptic, screen flash, thumbnail animation) per LLP 0018
- [ ] Progressive photo availability: immediate preview-quality result, fast minimally processed result, later final processed result
- [ ] Video recording (H.265 hardware encode from Step 15, fragmented MP4 per LLP 0043)
- [ ] Basic camera app (switch front/rear, capture, record)
- [ ] Camera permission enforcement (capability-gated per LLP 0021)

**Done when:** Camera app launches into a live preview that feels prewarmed, shutter feedback lands immediately, photos appear progressively without blocking the next shot, and video recording works.

---

## Step 19: App Packages and Installation

> **Refs:** LLP 0009 (Signed Content-Addressed App Bundles), LLP 0015 (App Signing Research), LLP 0020 (App Trust & Developer Identity), LLP 0032 (Derived Artifact Cache and AOT Preparation), LLP 0045 (Developer Mode and Expert Overrides)

- [ ] Content-addressed local store: immutable objects, deduplication, atomic installs, writable app data separate (LLP 0009 — the Nix-like store that the Step 2 partition layout reserved space for)
- [ ] `.xpk` package format: manifest, capability manifest, optional assistant action manifest, signature envelope, embedded/remote blobs (LLP 0009)
- [ ] Package installer (verify signature → resolve app ID & signer → display capabilities → fetch blobs → atomic install)
- [ ] App signing toolchain (developer self-signs, identity-bound signing later per LLP 0020)
- [ ] Migrate from the provisional development install contract (Step 5) to formal `.xpk`-based identity — update capability broker, Binder caller verification, and grant storage to use package-based identity
- [ ] Install from file, install from URL (URL-first loading per LLP 0009). **Normal open path:** signed and self-signed apps install from any source. **Exceptional path:** unsigned apps require a per-app expert override or paired-host developer workflow per LLP 0045. No silent unsigned execution.
- [ ] Unsigned install UX: package hash, claimed app ID, declared capabilities, source location, strong warning, device-auth + hold-to-confirm, persistent `Unsigned` markings in system UI
- [ ] App updates (signed update manifests, atomic swap, rollback)
- [ ] Uninstall / storage reclaim
- [ ] **Derived Artifact Service — Phase 1** (LLP 0032): System component that builds and manages device-specific artifacts from immutable package objects. Integrated with the content-addressed store. Phase 1 (deterministic derivation at install time):
  - Hermes bytecode compilation for Exact JS/TS profiles through `ibex` at install time (not at launch), with future Expo bundle derivation using the same content-addressed machinery
  - Shader/pipeline cache pre-compilation for known GPU target
  - Image transcode and mip chain generation for device display density
  - Glyph atlas warm-seeding for app's declared locales
  - All derived artifacts are reproducible from source objects and can be rebuilt (cache invalidation on OS or driver update)

**Done when:** You can build an Exact app, package it as `.xpk`, install it on the phone, and update it across its declared no-JS or Hermes-backed profile. Install triggers derived artifact generation where applicable. The provisional development install contract is retired. Expo package conformance remains part of deferred Step 20 activation.

---

## Step 20 (Deferred Secondary Activation): Expo SDK Adaptation

When the Expo/React Native compatibility tier is explicitly activated, make the standard Expo SDK modules work on Expose by adapting the canonical framework-neutral services whose Exact bindings were authored first. This step is not on the current Exact critical path, and it does not become active merely because Hermes is already available to Exact.

- [ ] expo-camera → Expose camera service
- [ ] expo-notifications → Expose notification service
- [ ] expo-location → GPS/GNSS service
- [ ] expo-sensors → accelerometer, gyroscope, magnetometer
- [ ] expo-file-system → scoped storage
- [ ] expo-haptics → vibration motor (LLP 0046)
- [ ] expo-image-picker → system media picker
- [ ] expo-contacts → contacts database (new)
- [ ] expo-av → PipeWire audio service (LLP 0026)

**Secondary activation is done when:** An existing Expo app that uses common SDK modules can run on Expose with minimal changes and the pinned published-app conformance gate passes.

---

## Step 21: Optional Identity and Account Cloud Services

Full account system, building on the minimal account/session service from Step 9. This is important platform work, but it is **not** a reference-phone blocker as long as the device remains fully functional without an Expose account per LLP 0077 / LLP 0101.

> **Refs:** LLP 0012 (Hardware Security TEE — key material for E2E and PassKeys), LLP 0020 (App Trust & Developer Identity), LLP 0022 (Cross-Device Continuity), LLP 0077 (Accounts and Identity Framework), LLP 0101 (Cloud Services and Federation)

- [ ] Expose account integration as the default optional cloud identity — upgrade the minimal session service from Step 9 without making sign-in mandatory for core device use
- [ ] Full authentication flow (sign up, sign in, token management, password reset)
- [ ] Account-linked device identity (for E2E encryption key exchange, cross-device continuity per LLP 0022) — **identity keys stored in TEE** (Step 8's hardware-backed keystore). E2E key exchange material must be non-extractable.
- [ ] **PassKey support:** FIDO2/WebAuthn credential creation and assertion backed by TEE key storage (LLP 0012). Required for passwordless login in browser and apps.
- [ ] Contacts sync (import from SIM, Expo account, CardDAV, or file)
- [ ] Account settings in Settings app

**Done when:** You can sign into an account, and the device has a stable identity for messaging and calling.

---

## Step 22: Post-Reference-Phone Communication Apps

First-party messaging and calling. Requires identity (Step 21), telephony (Step 14), contacts provider (Step 9), and push service (Step 9). This is a major product track, but it should not delay the reference phone reaching daily-driver credibility.

> **Refs:** LLP 0028 (Messaging — EMP protocol), LLP 0027 (Video Calling)

### 22a: Expose Messages
Building an E2E encrypted messaging protocol is non-trivial. Sub-milestones:

- [ ] EMP protocol core: key exchange (X3DH or similar), double ratchet, message encryption/decryption
- [ ] Message transport: server-side message relay via push service (Step 9), delivery receipts, offline queuing
- [ ] Group messaging: sender keys or similar group encryption scheme
- [ ] Media transfer: encrypted attachment upload/download, thumbnails
- [ ] SMS/MMS fallback via modem for non-Expose contacts
- [ ] Message UI: conversation list, chat view, media preview

### 22b: Expose Call
- [ ] WebRTC 1:1 video/voice calls (LLP 0027)
- [ ] Call links shareable in browser
- [ ] Incoming call UI, call audio routing via PipeWire

### 22c: Contacts App and Integration
- [ ] Contacts app UI (on top of the contacts provider from Step 9)
- [ ] Message notifications, share-to-contact

**Done when:** You can message and video call other Expose users, and send/receive SMS.

---

## Step 23: Interaction Tuning and Benchmarks

The gesture, scroll, and readiness foundations were built in Steps 3 and 6, and the benchmark suite has been running since Step 3. This step is about completeness, tuning, and automated regression testing.

> **Refs:** LLP 0010 (Golden Interactions), LLP 0029 (App Readiness — Phase 3/4 completion), LLP 0030 (Interaction QoS & Deadline Scheduling), LLP 0032 (Derived Artifact Cache — Phase 2), LLP 0033 (Gesture Recognition — full Tier B), LLP 0034 (Scroll Physics — advanced features), LLP 0037 (Compiled Reactive Rendering), LLP 0047 (Touch Prediction — polish), LLP 0050 (Memory Pressure & Anti-Jank), LLP 0051 (Velocity-Aware Feed Pipeline), LLP 0053 (Cross-Modal Interaction Feedback), LLP 0054 (Per-Device Feel Calibration), LLP 0056 (Wake/Unlock/First Interaction Latency), LLP 0057 (System Interaction Primitives)

- [ ] **Interaction QoS / deadline scheduling** (LLP 0030): Interaction timelines with explicit milestones. QoS classes (interaction_critical → frame_critical → user_visible → utility → maintenance). Deadline propagation through input dispatch, render service, Binder IPC, GPU submission, I/O. Admission to critical path based on gesture arena state.
- [ ] **System interaction primitives completion** (LLP 0057): harden and benchmark sheets, navigation transitions, at least one public feed/list primitive, and at least one public text-entry primitive so the best hot paths are available to third-party apps, not only first-party surfaces.
- [ ] Full Tier B gesture recognition: app gesture DSL compiled to compositor recognition kernels, compositor arbitration between system and app gestures (LLP 0033)
- [ ] Scroll physics tuning: snap points (mandatory/proximity/paging), nested scroll arbitration with velocity transfer, scroll-linked animations as compositor-native animated values (LLP 0034)
- [ ] **Velocity-aware feed and image pipeline** (LLP 0051): finish scroll-band-aware decode, upload, placeholder, and directional prefetch policy on real app traces and image-heavy feed fixtures.
- [ ] **Text editing fast path** (LLP 0052): complete stable editor nodes, incremental shaping/relayout around the caret, selection/composition handling, and benchmark coverage for chat, notes, and long-document fixtures.
- [ ] **Compiled reactive rendering** (LLP 0037): analysis-first only. Measure actual structural staticness and app-side commit cost in real apps, and only proceed to code generation if traces still show renderer/commit work as the dominant bottleneck after LLP 0051/0052/0057 work.
- [ ] Touch prediction polish: tune extrapolation, measure improvement against baseline
- [ ] **App readiness — Phase 3/4 completion and tuning** (LLP 0029): refine prediction engine accuracy (better heuristics from usage data), tune prewarm budgets (CPU/memory cost vs. launch latency benefit), adaptive snapshot validity policies. This completes the work architecturally started in Step 6.
- [ ] **Derived Artifact Service — Phase 2** (LLP 0032): local adaptive artifacts from execution history — startup profiles that optimize code loading order, hot-path shader variants from actual usage patterns, per-user glyph atlas priorities. Builds on Phase 1 (Step 19) deterministic derivation.
- [ ] **Memory pressure anti-jank policy** (LLP 0050): tune reclaim, compaction avoidance, and speculative-work shedding around active interactions. Optimize for first visible response and first useful progress, not for maximum resident app count.
- [ ] Cross-modal feedback synchronization — visual + haptic + audio timing (LLP 0053)
- [ ] Per-device feel calibration (LLP 0054)
- [ ] Wake/unlock/first interaction latency optimization — tune the pipeline from Step 8 (LLP 0056)
- [ ] Golden Interactions benchmark suite — expand to comprehensive automated regression testing on reference hardware (LLP 0010)
- [ ] Frame timing audit: find and fix every >16ms frame

**Done when:** The phone feels fast. Subjectively comparable to iOS in scroll, gesture, and app launch feel. Benchmark suite covers all critical interaction paths with automated regression detection.

---

## Step 24: Conditional Unified Renderer Migration

Only begin this if real-app traces still show app-side commit / render cost as a dominant bottleneck after compositor-native motion, readiness, public hot-path primitives, and interaction QoS work are in place.

> **Refs:** LLP 0007 (Unified Renderer-Compositor Pipeline), LLP 0031 (Scene Graph Native Runtime)

- [ ] Collect A/B traces on real apps and prove the remaining bottleneck is the general render/commit path rather than readiness, feed, text, or interaction scheduling
- [ ] Apps submit scene graph fragments (structured view trees), not pre-rendered textures
- [ ] Centralized render service merges all scene graphs (app + system UI) into one global scene graph
- [ ] GPU-compute-based rendering path (Vello) for simple scenes — solid rects, images, text
- [ ] Expand Vello coverage to blur, filters, complex paths
- [ ] Compatibility paths outside the primary Exact renderer host (UIKitCompat, native binaries, and any framework host not migrated on evidence) continue using the texture-compositing fallback
- [ ] Validate memory savings (~20MB per visible app) and latency savings (~1-3ms per frame) against the LLP 0008 layer/surface baseline, not against a hypothetical old architecture

**Done when:** Native Expose apps render through the unified pipeline and the improvement is demonstrated on real workloads over the compositor-native motion baseline, not assumed from architectural purity.

---

## Step 25: Reference-Phone Finish and Supportability

The long tail of things you need to actually use it as your phone, plus the supportability work required to keep a real device recoverable and diagnosable.

> **Refs:** LLP 0036 (Built-in Apps), LLP 0045 (Developer Mode), LLP 0071 (Accessibility), LLP 0102 (Telemetry, Crash Reporting, and Diagnostics Policy), LLP 0103 (Recovery, Factory Reset, and Device Supportability), LLP 0104 (Reference Phone Exit Criteria)

- [ ] Calculator
- [ ] Photos app (gallery, albums, basic editing)
- [ ] Maps integration (web-based initially, native app later)
- [ ] OTA updates (atomic, rollback-safe)
- [ ] Recovery mode, factory reset flow, and rollback-safe rescue path
- [ ] Safe mode / third-party-app disable path for support and debugging
- [ ] Battery management UI
- [ ] Accessibility launch baseline: dynamic type, high contrast / contrast accommodations, screen reader, and the minimum non-visual shell traversal required by LLP 0071
- [ ] Crash reporting / diagnostics policy implementation and user consent flows
- [ ] User-visible support bundle export with redaction and explicit consent
- [ ] First-run setup wizard (Wi-Fi, account, SIM, transfer data)

**Done when:** You can use it as your only phone for a day without reaching for another device.

---

## Step 26: AI Integration

This is a post-reference-phone product program unless a specific accessibility or supportability requirement from LLP 0071 / LLP 0104 pulls a subset of the work earlier.

> **Refs:** LLP 0024 (System Intelligent Assistant), LLP 0025 (AI Model Runtime), LLP 0041 (On-Device AI Model Delivery), LLP 0023 (Agent Introspection)

- [ ] On-device wake word detection (low-power audio DSP, <5mW, off by default per LLP 0026)
- [ ] System assistant (voice-activated, context-aware)
- [ ] AI runtime (local tier 0/1, cloud tier 2 per LLP 0025)
- [ ] App action intents (assistant can invoke app features with consent per LLP 0024)
- [ ] Smart suggestions (contextual, privacy-respecting)

**Done when:** The assistant can answer questions, perform actions in apps with user consent, and run on-device models for basic tasks without network access.

---

## Step 27: Developer Experience and Ecosystem

Basic Exact dev tooling (build, deploy, inspect, logs) begins with an accepted
and authorized LLP 0143 execution; Expo/RN-specific tooling begins only if
deferred Step 4 is activated. This step is about the polished public-facing
developer experience.

> **Refs:** LLP 0045 (Developer Mode & Expert Overrides), LLP 0083 (App Directory and Distribution), LLP 0090 (First-Class On-Device Development)

- [ ] Developer mode: USB debug bridge (host pairing), network debug bridge, DevTools transport (LLP 0045)
- [ ] Expose CLI / SDK for building and packaging apps
- [ ] App directory (optional, curated, not a gatekeeper)
- [ ] Documentation site
- [ ] Exact integration and public renderer-host tooling
- [ ] Deferred Expo integration: `expo run:expose` works after the secondary tier is activated
- [ ] On-device development, if pursued for launch or launch-adjacent timing, remains a parallel non-blocking track until the reference phone is already credible

**Done when:** A third-party developer can build, package, sign, install, and debug an Exact app on Expose using public documentation. A future secondary-tier completion additionally proves the same workflow for a pinned published Expo app.

---

## Step 28: Promoted Secondary Validation Device

This step is only for a non-primary device that survived LLP 0087's feasibility process and is worth validating as a real second-family target. The current research branch is Pixel/Tensor-class hardware, but if another device clears the gates first, this step applies to that promoted device instead.

> **Refs:** LLP 0011 (Base System Selection), LLP 0019 (Telephony Stack), LLP 0054 (Per-Device Feel Calibration), LLP 0087 (Secondary Target GPU Strategy)

- [ ] Port kernel, drivers, DT, and firmware integration to the promoted device
- [ ] Validate the non-primary Vulkan/Mesa path on the real Expose stack (for example PowerVR, PanVK, or RADV depending on the promoted family)
- [ ] Bring up the device's telephony path using the family-appropriate backend strategy from LLP 0019 / LLP 0089
- [ ] Device-specific calibration: display, touch, camera, sensors, interaction feel tuning (LLP 0054)

**Done when:** Expose runs on the promoted secondary validation device with display, touch, GPU, telephony, and camera working. The device clears LLP 0087 Gate 2 and Gate 3 and produces useful LLP 0010 benchmark data alongside the primary device.

---

## Notes on Sequencing

**What can be parallelized:**
- Steps 0–3 contain serial device/compositor dependencies for the Nothing
  Phone. The bounded Exact host vertical's source/API prerequisite is
  satisfied; Accepted LLP 0143's exact-byte acceptance and operational
  authorizations are recorded, while integration-input admission remains
  before compilation. Deferred Step 4 is not part of that serial chain. Step
  0b remains separately time-boxed.
- Steps 5–9 are somewhat serial but overlap (you need IPC before services, but you can prototype services while finishing IPC)
- Steps 10–13 (power, audio, networking, sensors) can be parallelized across people
- Steps 14–18 (telephony, media, browser, Swift/Foundation portability, camera) can be parallelized — telephony needs audio+networking done, but browser, portability foundation work, and camera are largely independent. Media framework (Step 15) should precede browser and camera.
- **Browser (Step 16) and camera (Step 18) are long-lead items** (LLP 0036). Start specialized work on these as early as team capacity allows, even if they don't ship until their step number. Chromium porting is 8-12 weeks; camera ISP is 8-12 weeks. Both can run in parallel with Steps 10–14 if you have the people.
- Step 19 package work can happen in parallel with Steps 14–18. Deferred Step 20 begins only under an explicit Expo secondary-tier activation.
- Steps 23–27 are ongoing polish that starts whenever the foundation is ready
- Step 24 (unified renderer) should wait for evidence that LLP 0008 + LLP 0029 + LLP 0051/0052/0057 still leave meaningful performance on the table

**What is on the critical path:**
- The schedule-driving path is whatever is required to satisfy LLP 0104 on the
  primary device, using the Exact renderer host and whatever system-UI
  architecture is separately accepted after Draft LLP 0144. It includes the
  applicable device/platform steps, Step 23 tuning, and the
  user-critical/supportability subset of Step 25; it explicitly excludes
  deferred Steps 4 and 20.
- Deferred Steps 4 and 20, Steps 21-22, Step 24, Steps 26-28, and LLP 0090's on-device-development program are valuable, but they are not allowed to silently become launch blockers for the first credible phone.

**The hardest parts:**
1. **Step 0b** — current non-primary GPU driver feasibility. A weak non-primary Vulkan path can consume time without producing a usable validation device unless it is time-boxed aggressively.
2. **Step 1** — Nothing Phone GPU driver validation. If Turnip doesn't work on this Adreno, you're stuck.
3. **Exact streaming host boundary and renderer-host vertical** — the pinned
   Exact commit now exposes the canonical live session/action API; Accepted LLP
   0143 has cleared exact-byte review/acceptance and must still clear input
   admission, then close opcode execution/layout, presentation, semantics,
   input/focus, receipts, lifecycle, and teardown as one bounded host contract.
4. **Step 5** — Rust Binder stack. The userspace bindings don't exist; you're writing them from scratch.
5. **Step 14** — Telephony. Modem bring-up is notoriously painful and underdocumented.
6. **Step 16** — Chromium build. Massive codebase, Ozone/Wayland integration, GPU sandboxing, ongoing security patches. This is a permanent maintenance burden, not a one-time build task.
7. **Step 18** — Camera ISP. Vendor-specific, poorly documented, lots of tuning.

Deferred Step 4 remains novel engineering for the secondary tier, but it is not a current critical-path risk.

**What to keep in mind:**
- Always keep the phone bootable. Never go dark for more than a few days.
- The Golden Interactions benchmark suite starts in Step 3 and runs continuously. Step 23 is when you invest in completeness and tuning, not when you start measuring.
- Step 17 is portability-foundation work first. Broad UIKit compatibility is useful, but it is not a launch blocker and should not outrank browser, telephony, camera, readiness, or power quality.
- Accessibility and semantic infrastructure are launch architecture, not late
  polish. LLP 0069 / LLP 0071 work starts in Step 3 and the accepted Exact
  host vertical, then is audited again in Steps 8 and 25. A future Step 4 must
  meet the same contract for Expo.
- Telephony (Step 14) is what makes it a phone vs. a Wi-Fi tablet. It can come after the core platform is solid, but it's the milestone that changes what the device *is*.
- Dev tooling is infrastructure, not polish. A fast Exact build-run-inspect
  loop starts with the accepted Exact host vertical; a future Expo
  build-deploy-debug loop starts with deferred Step 4.
- The Wayland vs. custom compositor decision (Step 3) is architectural — it affects the layer protocol and long-term compositor control. Decide it deliberately, not by default.
- Compositor-native motion (LLP 0008) first, unified renderer (LLP 0007) later. Prove motion quality before committing to the full scene graph pipeline.
- The provisional development install contract (Step 5) bridges the gap until formal packages (Step 19). Plan the migration path so capability grants and Binder identity don't break.
- App Readiness (LLP 0029) is core launch architecture, not tuning. It's built in Step 6 and refined in Step 23.
- Optimize for first visible response and first useful progress, not for keeping the maximum number of apps resident. Snapshots, bounded prewarm, derived artifacts, and interaction shielding matter more than raw residency counts.
- Public hot-path primitives matter more than renderer purity. If third-party apps cannot get excellent feed scrolling, text entry, sheets, and navigation through the public platform, the platform is still missing its highest-value performance work.
- The system keyboard (Step 7) is deep compositor infrastructure, not a shell subtask. It blocks browser, terminal, account login, and daily-driver use.
- `Clock` ships early with the audio and alarm stack, not in polish. If suspend wake, notification delivery, and alarm audio are broken, the phone is not ready to claim daily-driver viability.
- `Terminal` ships early as a first-class launcher app. It is a debugging tool and part of the product identity, not a hidden developer-only surface.
- Push service (Step 9) is shared platform infrastructure. Messages, notifications, and all real-time features depend on it.
- Cloud convenience services are not the trust root of the device. Keep the account / push / directory / backup boundary from LLP 0101 explicit so local phone viability is never entangled with Expose-operated services.
- Run non-primary device feasibility early, but do not let the current research candidate become an unbounded schedule requirement. Promote only after LLP 0087's gates are met.
- TEE integration (LLP 0012) is not optional — biometric keys, credential storage, E2E identity keys, and PassKeys all require hardware-backed secure storage. Nothing Phone and Pixel 10 have different TEEs (QTEE vs. Trusty); abstract early.
- Camera feel is a product-level performance feature, not polish. Readiness, zero-copy preview, ZSL, and immediate shutter feedback are among the most visible smoothness wins in the whole system.
