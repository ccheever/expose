# LLP 0058: Implementation Sequence

**Type:** Plan
**Status:** Draft
**Systems:** OS, Runtime, System Services, Apps, UX, Tooling
**Author:** Charlie Cheever
**Date:** 2026-04-08
**Revised:** 2026-04-08
**Related:** LLP 0002, LLP 0009, LLP 0010, LLP 0014, LLP 0016, LLP 0021, LLP 0036, LLP 0040, LLP 0045

## Overview

Rough order for turning the Expose design documents into a working phone OS.

The key distinction is between the **bootstrap path** and the **long-term architecture**:

- Bootstrap fast with a Wayland-based compositor scaffold and React Native rendering to a Wayland surface.
- Then build the Binder + shared-memory render path that matches the long-term Expose architecture.

Up through Step 8 the work is mostly serial. After that, several tracks should move in parallel. Browser, camera, and Android compatibility are long-lead efforts and should start as soon as their prerequisites exist rather than being treated as late add-ons.

Two cross-cutting efforts start early and continue through the whole project:

- **Golden Interactions** benchmarking starts once touch, rendering, and a minimal app path exist.
- **Accessibility** starts once shell surfaces and SDK primitives exist. It is launch-critical, not late polish.

The overall goal is to always have something runnable. Never go more than a week or two without a device that still boots and shows visible progress.

## Step 0: Boot Linux on the Nothing Phone (4a) Pro

**You are here.** Scripts and docs exist in [docs/phase0-getting-started.md](/Users/ccheever/projects/expose/docs/phase0-getting-started.md).

- [ ] Set up the build machine
- [ ] Extract firmware blobs from stock Nothing OS
- [ ] Unlock bootloader
- [ ] Build a mainline kernel with the Qualcomm path
- [ ] Create a minimal initramfs with a BusyBox shell
- [ ] `fastboot boot` into a shell over serial or framebuffer

**Done when:** Kernel boots and you can reach a `#` prompt.

## Step 1: Display, Touch, and GPU Feasibility

Still bare-metal Linux. No real userspace yet beyond the initramfs.

- [ ] Bring up the display panel
- [ ] Bring up touch input
- [ ] Load Adreno firmware and confirm the GPU is recognized
- [ ] Build Mesa/Turnip and run `vulkaninfo`
- [ ] Run a simple Vulkan triangle on-device
- [ ] Measure whether the basic path is viable at 60fps and 120fps

**Done when:** You can draw to the screen, receive touch input, and confirm that the Nothing Phone graphics stack is feasible.

**Risk:** If Turnip is not viable on this Adreno path, the project direction needs reconsideration before going further.

## Step 2: Minimal Userspace

Move from the initramfs to the real base system direction: glibc + systemd on a root filesystem built from scratch.

- [ ] Set up a proper root filesystem
- [ ] Get systemd running as init
- [ ] Bring up Wi-Fi with iwd/systemd-networkd
- [ ] Confirm Bluetooth scanning
- [ ] Set up the cross-compilation and deploy workflow

**Done when:** The phone boots into a systemd-managed userspace and you can SSH into it over Wi-Fi.

## Step 3: Bootstrap Compositor Scaffold

This is the fastest path to pixels and touch. It is scaffolding, not the final render architecture.

- [ ] Bring up a minimal Wayland compositor skeleton or equivalent scaffold
- [ ] Render a solid color, gradient, and moving rectangle
- [ ] Handle touch input end to end
- [ ] Add basic Skia rendering for text and simple UI primitives
- [ ] Show a simple clock or status strip

**Done when:** A Wayland-based compositor scaffold renders basic UI primitives at high frame rate and responds to touch.

## Step 4: Hermes + React Native Bootstrap on the Scaffold

Follow the agreed feasibility path first: React Native on Linux/Wayland before attempting the custom scene-graph transport.

- [ ] Build Hermes for ARM64 Linux
- [ ] Bring up React Native Fabric targeting a Wayland surface on the scaffold
- [ ] Render a simple React Native app on-device
- [ ] Send touch events through the full loop: compositor -> app -> redraw
- [ ] Load enough Expo runtime/module infrastructure to run a simple Expo app

**Done when:** A React Native/Expo app renders through the bootstrap compositor path and responds to touch on real hardware.

## Step 5: Binder, Shared-Memory Render Path, and Sandbox Foundation

Now replace the bootstrap assumptions with the core Expose transport model.

- [ ] Build Rust Binder userspace bindings
- [ ] Ship a trivial Binder echo/ping service
- [ ] Build the shared-memory + eventfd scene-graph transport
- [ ] Define the service manager and discovery rules
- [ ] Build the process launcher and sandbox baseline
- [ ] Prototype app -> render-service scene-graph submission on the new path

**Done when:** An app process can call system services over Binder and can submit scene-graph updates over the shared-memory render path.

## Step 6: Interaction, Measurement, and Accessibility Foundations

These are not "late polish." They are foundational platform behavior.

- [ ] Implement compositor-owned system gesture arbitration
- [ ] Add the first cut of the app gesture DSL / recognizer model
- [ ] Move scroll physics into the compositor
- [ ] Add touch prediction on the critical path
- [ ] Start Golden Interactions Phase 1: scripts, metrics schema, fixture apps, manual traces
- [ ] Add frame-timing instrumentation to compositor and app paths
- [ ] Define the accessibility tree/semantics model, focus model, and announcement hooks for shell surfaces and the SDK

**Done when:** Core shell interactions are measurable, the compositor owns gesture/scroll fundamentals, and there is an accessibility architecture the rest of the system can build on.

## Step 7: Shell, Keyboard, and Core Surfaces

This is the first point where the device should start feeling like a phone shell rather than a demo.

- [ ] Define the text-input protocol and input-method manager
- [ ] Ship the system keyboard as a privileged compositor surface
- [ ] Build the launcher/home surface
- [ ] Build the lock screen with PIN/password first
- [ ] Build the status bar
- [ ] Build quick settings shell surfaces
- [ ] Build the task switcher / recent-apps surface

**Done when:** You can unlock the device, navigate the shell, type into fields, launch apps, and switch between them.

## Step 8: Package, Signing, and Install-Record Foundation

This comes before the full capability-broker model so permissions can key off real signed manifests rather than ad hoc bootstrap state.

- [ ] Define the package manifest and capability manifest schemas
- [ ] Define the signature envelope format
- [ ] Implement install records and atomic activation
- [ ] Implement the local content-addressed store
- [ ] Implement `.xpk`
- [ ] Implement install from disk and manifest-first install from URL
- [ ] Implement signed updates and rollback basics
- [ ] Keep bootstrap first-party apps image-baked only until this path is stable

**Done when:** Signed apps can be installed, updated, and rolled back through a coherent package/install-record model.

## Step 9: Core System Services

With signed manifests and install records in place, the rest of the capability and picker model can be built coherently.

- [ ] Capability broker
- [ ] Notification service
- [ ] Settings app basics
- [ ] File/document/media picker flows with scoped handles
- [ ] Clipboard service
- [ ] Account/session service
- [ ] Contacts provider and contact picker
- [ ] Media library and photo picker foundation

**Done when:** Apps can request permissions, show notifications, and use broker-owned picker flows instead of broad ambient access.

## Step 10: Networking

Move from base Linux connectivity to the managed mobile networking stack.

- [ ] Expose Network Service
- [ ] Basic Wi-Fi UI in Settings
- [ ] Captive portal detection and handling
- [ ] Per-app network policy and access control
- [ ] DNS-over-TLS via systemd-resolved
- [ ] Cellular bearer integration behind the telephony service boundary once telephony is ready

**Done when:** Apps can make HTTP requests through the managed networking path, Wi-Fi is reliable, and the networking layer matches the Expose policy model.

## Step 11: Browser Track

This is a long-lead track. Start it as soon as keyboard, compositor, and networking prerequisites exist. Do not wait for the native app ecosystem to be mature.

- [ ] Build Chromium for Expose
- [ ] Build the browser app shell
- [ ] Add downloads UI
- [ ] Add link handling, share integration, and default-browser behavior
- [ ] Close the major mobile-web gaps as audio/compositor integration matures

**Done when:** You can browse the web, log into accounts, and rely on the browser as the real escape hatch for missing apps.

## Step 12: Audio System

Audio is critical-path infrastructure for phone behavior, alarms, media, and the assistant.

- [ ] Bring up PipeWire
- [ ] Build the Expose Audio Service
- [ ] Implement speaker, earpiece, wired, and Bluetooth routing
- [ ] Implement session-based focus policy
- [ ] Make volume buttons context-aware
- [ ] Gate microphone access through the capability model

**Done when:** Media playback, notifications, alarms, and call routing all work through the real audio stack.

## Step 13: Telephony and Cellular

Telephony follows the audio foundation because voice calls are not done until the real audio path is in place.

- [ ] Bring up ModemManager + libqmi on the Nothing Phone path
- [ ] Handle SIM detection, registration, and signal reporting
- [ ] Bring up VoLTE voice calls
- [ ] Bring up SMS send/receive
- [ ] Bring up cellular data and APN management through the telephony service boundary
- [ ] Implement emergency calling with the appropriate seriousness and testing

**Done when:** You can make and receive calls and texts, and cellular data works through the real telephony path.

## Step 14: Camera Track

This is another long-lead track. Start it early and keep it moving in parallel with networking, audio, and telephony.

- [ ] Integrate libcamera for the Nothing Phone sensors
- [ ] Build a live preview surface into the compositor
- [ ] Implement photo capture
- [ ] Implement video recording
- [ ] Build the first camera app shell
- [ ] Enforce camera permissions through the broker model

**Done when:** The camera app can take photos and record video on real hardware.

## Step 15: Android Compatibility Track

This should begin as soon as the compositor/input/storage path is usable. It is the escape hatch for daily-driving before the native ecosystem catches up.

- [ ] Bring up Waydroid or the equivalent Android container path
- [ ] Render Android apps into compositor-managed Wayland surfaces
- [ ] Bridge notifications and basic inter-environment sharing
- [ ] Validate that Android apps do not tank system performance
- [ ] Support a practical app source such as F-Droid/Aurora

**Done when:** Common Android apps can run alongside native Expose apps without breaking the rest of the system.

## Step 16: Expo SDK Adaptation

Make standard Expo modules work on the real Expose services rather than Android/iOS shims.

- [ ] `expo-camera` -> Expose camera service
- [ ] `expo-notifications` -> Expose notification service
- [ ] `expo-location` -> Expose location service
- [ ] `expo-sensors` -> sensor services
- [ ] `expo-file-system` -> scoped storage / picker-backed flows
- [ ] `expo-haptics` -> Expose haptics
- [ ] `expo-image-picker` -> Expose media picker
- [ ] `expo-contacts` -> Expose contacts provider
- [ ] `expo-av` -> Expose audio/media stack

**Done when:** A non-trivial existing Expo app using common modules can run on Expose with minimal changes.

## Step 17: Built-In Apps and Communication

Once the platform services are real, build the first-party product surfaces that make the device usable as a phone.

- [ ] Phone/Dialer app
- [ ] Incoming call UI
- [ ] Messages with SMS/MMS fallback
- [ ] Contacts app
- [ ] Photos app
- [ ] Media player
- [ ] Clock/alarm app
- [ ] Calculator
- [ ] First-run setup wizard

**Done when:** The core first-party apps needed to use the phone day to day exist on top of the real platform services.

## Step 18: AI Runtime and Assistant Framework

Assistant work follows the runtime, app-action, and privileged-role foundations rather than preceding them.

- [ ] AI runtime with local/cloud policy tiers
- [ ] Assistant privileged role, audit trail, and capability hooks
- [ ] App action and state-query manifests
- [ ] Action registry and prepare/commit execution path
- [ ] First-party system assistant
- [ ] Wake-word activation after the audio/capability path is ready
- [ ] Smart suggestions on top of the same framework

**Done when:** The first-party assistant works on top of the same runtime, action, and audit foundations the LLPs call for.

## Step 19: Performance Ratchet, Accessibility Completion, and Launch Polish

By this point the goal is not "invent the architecture" but "close the loop on quality."

- [ ] Expand Golden Interactions to automated runs, dashboards, and regression budgets
- [ ] Audit and fix every recurring >16ms frame on the key interactions
- [ ] Implement app launch optimization, snapshots, and prewarming where justified
- [ ] Finish daily-driver bug fixing, crash reporting, diagnostics, and battery-management UI
- [ ] Finish launch-grade accessibility: screen reader, magnification, high contrast, font scaling, switch access, hearing-aid support
- [ ] Harden OTA updates and rollback
- [ ] Polish onboarding and device-migration flows

**Done when:** The phone is daily-drivable, the launch-critical accessibility bar is met, and performance has a real regression discipline instead of wishful thinking.

## Step 20: Developer Experience and Ecosystem

Some developer-workflow pieces begin earlier, but the full ecosystem push comes after the platform is stable enough to deserve outside adoption.

- [ ] Developer mode with persistent debug surfaces
- [ ] Paired-host flows for fast local iteration
- [ ] Expose CLI / SDK
- [ ] `expo run:expose`
- [ ] Documentation site
- [ ] App directory

**Done when:** A third-party developer can build, install, debug, and ship an Expose app without heroics.

## Step 21: Second Device (Pixel 10 Pro XL)

Only do this once the Nothing Phone path is solid enough that you are not multiplying unknowns.

- [ ] Port the kernel/device-tree bring-up to the Pixel 10 Pro XL
- [ ] Validate the real graphics path for its Imagination/PowerVR GPU; this is a separate feasibility risk, not a PanVK/Mali task
- [ ] Bring up telephony through the Android-compat-backed path first if needed; native Shannon work can follow later
- [ ] Calibrate device-specific display, touch, camera, and sensor behavior

**Done when:** The Pixel runs the same baseline Expose stack, or you have a clear, evidence-backed reason to keep it as a later research target.

## Notes on Sequencing

**Serial foundation:**
- Steps 0-4 are the bootstrap feasibility chain.
- Step 5 is the handoff from the bootstrap path to the real Expose IPC/render architecture.
- Steps 6-9 establish the shell, package model, and core service foundations the rest of the project needs.

**Parallel platform tracks:**
- Steps 10-16 overlap heavily.
- Browser, camera, and Android compatibility should begin as soon as their prerequisites exist and then continue in parallel.
- Audio should land before telephony is considered complete for voice calls.

**Cross-cutting work that starts early and never really ends:**
- Golden Interactions starts in Step 6 and gets stricter over time.
- Accessibility starts in Step 6 and must be present in shell surfaces and SDK primitives long before launch polish.
- Performance tuning starts with instrumentation, not with late-stage wishful thinking.

## The Hardest Parts

1. **Step 1**: GPU driver validation on the Nothing Phone.
2. **Step 5**: The Binder userspace stack plus the shared-memory render path.
3. **Step 11**: Chromium porting and mobile-web quality.
4. **Step 13**: Telephony, especially VoLTE reliability.
5. **Step 14**: Camera bring-up and tuning.
6. **Step 21**: The Pixel 10 graphics path, because it is a different and riskier GPU story.

## What to Keep in Mind

- Always keep the phone bootable.
- Start measuring early. Do not defer benchmarks until the end.
- Accessibility is launch-critical from the start.
- Browser, camera, and Android compatibility are long-lead tracks, not "after the core OS is done."
- Telephony is the milestone that turns the device from a Wi-Fi handheld into a phone.
- Bootstrap shortcuts are fine, but remove them deliberately once the real architecture is ready.
