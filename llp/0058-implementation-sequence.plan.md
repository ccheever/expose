# LLP 0058: Implementation Sequence

- **Type:** Plan
- **Status:** Draft
- **Systems:** All
- **Author:** Charlie Cheever
- **Date:** 2026-04-08
- **Revised:** 2026-04-08

---

## Overview

Rough step-by-step order for turning the Expose design documents into a working phone OS. Each step builds on the previous one. The goal is to always have something runnable — never go more than a week or two without being able to boot and see progress.

---

## Step 0: Boot Linux on the Nothing Phone

**You are here.** Scripts and docs exist (`phase0-getting-started.md`).

- [ ] Set up the build machine (Ubuntu 24.04 on mini PC)
- [ ] Extract firmware blobs from stock Nothing OS
- [ ] Unlock bootloader
- [ ] Build mainline kernel with Qualcomm defconfig
- [ ] Create minimal initramfs (BusyBox shell)
- [ ] `fastboot boot` — get to a shell prompt over serial/framebuffer

**Done when:** Kernel boots, you see a `#` prompt.

---

## Step 1: Display, Touch, GPU

Still bare-metal Linux. No userspace yet beyond BusyBox.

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

- [ ] Design partition layout: root, user data, content-addressed app store, vendor firmware
- [ ] Set up a proper root filesystem (debootstrap or build from scratch)
- [ ] Get systemd running as init
- [ ] Get Wi-Fi working (ath11k/ath12k firmware + iwd) — this unlocks SSH from your Mac
- [ ] Get Bluetooth scanning at least (bluez, confirm the chip responds)
- [ ] Set up a cross-compilation workflow so you can build on Mac/build-machine and push to phone quickly
- [ ] Persistent storage: mount user data partition, verify writes survive reboot

**Done when:** Phone boots to a systemd-managed system with persistent storage, you can SSH into it over Wi-Fi.

---

## Step 3: Compositor Prototype

The first real Expose code. Write it in Rust.

- [ ] Wayland compositor skeleton (wlroots-based or from scratch against libdrm/libinput)
- [ ] Render a solid color fullscreen, then a gradient, then a moving rectangle
- [ ] Handle touch input — move a rectangle around the screen
- [ ] Target 120fps from the start — measure frame timing, log dropped frames
- [ ] Basic Skia integration: render text, rounded rectangles, simple UI primitives via Skia + Vulkan backend
- [ ] Display a clock or status bar — something that looks like a phone UI
- [ ] Basic gesture recognition: detect swipe directions, tap vs. long-press, pinch (compositor-native, not app-level — these are system primitives per LLP 0033)
- [ ] Basic scroll physics: exponential deceleration, rubber banding at edges (compositor-owned per LLP 0034)
- [ ] Scrollable list of items that responds to touch — proves gesture + scroll + rendering work together

**Done when:** Compositor draws UI primitives at 120fps, responds to touch, handles basic gestures, and scrolls smoothly.

---

## Step 4: Hermes + React Native on the Compositor

This is the big integration milestone. Expo's rendering stack talks to your compositor. It's also the hardest single step — nobody has done this before. Break it into sub-milestones.

### 4a: Hermes runs on the phone
- [ ] Build Hermes for ARM64 Linux (not Android, not iOS — bare Linux)
- [ ] Run a JS script that prints to stdout — proves the engine works

### 4b: Fabric renders offscreen
- [ ] Build React Native Fabric renderer targeting a headless buffer (no platform UI yet)
- [ ] "Hello World" component tree renders to an in-memory surface
- [ ] Verify: View, Text, Image, ScrollView produce the expected layout

### 4c: Fabric output routes to compositor
- [ ] Write a custom `RendererBinding` that submits Fabric output to the compositor via shared memory
- [ ] React Native content appears on the phone screen for the first time

### 4d: Touch events flow back
- [ ] Touch events from compositor → React Native → re-render
- [ ] A button you can tap, a list you can scroll — interactive React Native UI on the phone

### 4e: Expo bootstrap
- [ ] Basic Expo module loading (just enough to run a simple Expo app)
- [ ] `expo start` on your Mac → app appears on the phone (dev workflow)

**Done when:** A React Native component tree renders on the phone screen and responds to touch.

**Dev tooling starts here.** From this point on, you need a fast build-deploy-debug loop: build on Mac, push to phone, see logs, iterate. Don't treat dev tooling as a Step 21 concern — it's infrastructure that makes everything after this step possible.

This is the "it's real" moment. Everything before this is plumbing; everything after is building on a foundation.

---

## Step 5: IPC and System Service Foundation

Before building any real system services, you need the communication layer.

- [ ] Rust Binder userspace bindings (ioctl wrappers, service manager, serialization)
- [ ] First Binder service: a trivial echo/ping service to prove the stack works
- [ ] Shared-memory scene graph path: app → render service at 120Hz (memfd + eventfd)
- [ ] Define the service manager: how services register, how apps discover them
- [ ] Process launcher: start an app as a sandboxed Linux process (namespaces + seccomp baseline)

**Done when:** An app process can call a system service over Binder and get a response.

---

## Step 6: App Lifecycle and Sandbox

Make it possible to run multiple apps safely.

- [ ] App launch: process creation, Hermes init, Fabric attach to compositor surface
- [ ] App suspend/resume: freeze background apps (SIGSTOP or cgroup freezer)
- [ ] Task switcher: compositor manages multiple app surfaces, switch between them
- [ ] Sandbox enforcement: Landlock + seccomp profiles per app
- [ ] Background task completion (~30s grace period)
- [ ] Kill and reclaim: OOM policy that kills background apps by priority

**Done when:** You can launch two apps, switch between them, and the background one is frozen.

---

## Step 7: Shell and Home Screen

The "launcher" — the app you see when you swipe home.

- [ ] **On-screen keyboard** (even a crude grid keyboard — you need text input before the lock screen works)
- [ ] Home screen app (Expo app, runs in a privileged surface)
- [ ] App grid/list with icons
- [ ] System gestures wired up: swipe up for home, swipe from edge for back, swipe down for notification shade (uses the gesture recognition built in Step 3)
- [ ] Lock screen (PIN/password — requires the keyboard above)
- [ ] Status bar: time, battery, Wi-Fi/cellular indicators
- [ ] Quick settings panel

**Done when:** It looks and feels like a phone when you pick it up. You can unlock it, see apps, launch them, go home.

---

## Step 8: Core System Services

Build out the services that apps actually need.

- [ ] **Capability broker:** Permission model (default-deny, picker-first)
- [ ] **Notifications:** Service + UI (shade, banners, badges)
- [ ] **Settings app:** Wi-Fi, Bluetooth, display, sound, about — the basics
- [ ] **File system access:** Scoped storage, media picker, document picker
- [ ] **Clipboard:** System clipboard service

**Done when:** An app can request a permission, show a notification, and read a file through the picker.

---

## Step 9: Power Management

A phone that dies in 2 hours is unusable. This can't wait for polish.

- [ ] CPU frequency governors (schedutil or similar)
- [ ] Display sleep/wake on timeout and power button
- [ ] Suspend-to-RAM (s2idle as fallback) — phone sleeps when screen is off
- [ ] Wake sources: touch, power button, modem events (incoming call/SMS), timers
- [ ] Timer coalescing (PR_SET_TIMERSLACK, batch CPU wakes)
- [ ] Battery monitoring: read charge level from fuel gauge, expose to status bar
- [ ] Cgroup freezer integration with app lifecycle (Step 6) — frozen apps get zero CPU

**Done when:** Phone lasts a reasonable amount of time with screen off. Battery percentage shows in the status bar.

---

## Step 10: Audio System

Audio must come before telephony — you can't route call audio without it.

- [ ] PipeWire bring-up (replace bare ALSA)
- [ ] Expose Audio Service (session-based focus policy)
- [ ] Speaker, earpiece, and headphone jack routing
- [ ] Bluetooth audio (A2DP, HFP via PipeWire + bluez)
- [ ] Volume buttons context-aware by session type
- [ ] Media controls in notification shade / lock screen
- [ ] Microphone access control (capability-gated)

**Done when:** Music plays through speaker and Bluetooth, volume buttons work, earpiece routing is ready for calls.

---

## Step 11: Networking Stack

Move from bare iwd/systemd-networkd to the managed networking layer.

- [ ] Expose Network Service (policy daemon)
- [ ] Captive portal detection and handling
- [ ] Per-app network access control
- [ ] DNS-over-TLS via systemd-resolved
- [ ] Cellular data (ModemManager + QMI on Nothing Phone) — this may overlap with Step 13

**Done when:** Apps can make HTTP requests through the managed network stack, Wi-Fi connects reliably, captive portals work.

---

## Step 12: Sensors and Location

The hardware underneath expo-sensors and expo-location.

- [ ] Accelerometer, gyroscope, magnetometer (I2C/SPI drivers, verify with `iio` subsystem)
- [ ] Proximity sensor (screen-off-during-call depends on this)
- [ ] Ambient light sensor (auto-brightness)
- [ ] GPS/GNSS bring-up (Qualcomm GNSS via QMI or dedicated UART)
- [ ] Location service: GPS + Wi-Fi positioning, capability-gated per-app access
- [ ] Sensor service: batched delivery, power-aware sampling rates

**Done when:** `cat /sys/bus/iio/devices/*/in_accel_*` returns data. GPS gets a fix. Location service responds to app queries.

---

## Step 13: Telephony

Making it a phone. Requires audio (Step 10) and networking (Step 11).

- [ ] ModemManager + libqmi bring-up on Nothing Phone's Qualcomm modem
- [ ] SIM detection, network registration, signal strength
- [ ] Voice calls (dialer app, audio routing via PipeWire, call UI)
- [ ] SMS send/receive
- [ ] Cellular data (APN configuration, mobile data toggle)
- [ ] Wake-from-suspend on incoming call/SMS (integration with power management, Step 9)
- [ ] Emergency calling (this has legal implications — take it seriously)

**Done when:** You can make and receive phone calls and texts.

---

## Step 14: Web Browser

A browser makes the device usable for everyday tasks — more critical than camera for daily driving.

- [ ] Chromium build for Expose (Linux ARM64 + Vulkan)
- [ ] Browser app (tabs, navigation, URL bar)
- [ ] Download manager
- [ ] Integration with system: share sheet, default browser, link handling
- [ ] Web content works — YouTube, Google Docs, etc.

**Done when:** You can browse the web, watch YouTube, log into your accounts.

---

## Step 15: Android Compatibility Layer

Your escape hatch for apps that don't exist on Expose yet. Don't defer this too long — it's what makes the phone daily-drivable before the native ecosystem exists.

- [ ] Waydroid (containerized Android runtime)
- [ ] Android apps render into Wayland surfaces → compositor composites them
- [ ] Binder bridge for basic integration (notifications, intents)
- [ ] Performance validation: Android apps shouldn't tank system performance
- [ ] Play Store or alternative (F-Droid, Aurora)

**Done when:** You can install and run common Android apps (Maps, Uber, bank apps) alongside native Expose apps.

---

## Step 16: Camera

- [ ] libcamera integration for Nothing Phone's camera sensors
- [ ] Viewfinder (live preview surface from camera → compositor)
- [ ] Photo capture (JPEG/HEIF)
- [ ] Video recording (H.265 hardware encode, fragmented MP4)
- [ ] Basic camera app (switch front/rear, capture, record)
- [ ] Camera permission enforcement

**Done when:** Camera app takes photos and records video.

---

## Step 17: App Packages and Installation

- [ ] `.xpk` package format (signed, content-addressed bundles)
- [ ] Package installer (verify signature → check capabilities → atomic install)
- [ ] App signing toolchain (developer self-signs, identity-bound signing later)
- [ ] Install from file, install from URL
- [ ] App updates (signed update manifests, atomic swap, rollback)
- [ ] Uninstall / storage reclaim

**Done when:** You can build an Expo app, package it as `.xpk`, install it on the phone, and update it.

---

## Step 18: Expo SDK Adaptation

Make the standard Expo SDK modules work on Expose.

- [ ] expo-camera → Expose camera service
- [ ] expo-notifications → Expose notification service
- [ ] expo-location → GPS/GNSS service
- [ ] expo-sensors → accelerometer, gyroscope, magnetometer
- [ ] expo-file-system → scoped storage
- [ ] expo-haptics → vibration motor
- [ ] expo-image-picker → system media picker
- [ ] expo-contacts → contacts database (new)
- [ ] expo-av → PipeWire audio service

**Done when:** An existing Expo app that uses common SDK modules can run on Expose with minimal changes.

---

## Step 19: Identity and Account System

Prerequisite for messaging, calling, cross-device sync, and app directory.

- [ ] Expo account integration (or new Expose account system)
- [ ] Authentication flow (sign up, sign in, token management)
- [ ] Account-linked device identity (for E2E encryption key exchange)
- [ ] Contacts sync (import from SIM, Expo account, or file)
- [ ] Account settings in Settings app

**Done when:** You can sign into an account, and the device has a stable identity for messaging and calling.

---

## Step 20: Communication Apps

First-party messaging and calling. Requires identity (Step 19) and telephony (Step 13).

- [ ] **Expose Messages:** EMP protocol (E2E encrypted), SMS/MMS fallback via modem
- [ ] **Expose Call:** WebRTC 1:1 video/voice calls, call links in browser
- [ ] Contacts app (synced with account or imported)
- [ ] Integration: incoming call UI, message notifications, share-to-contact

**Done when:** You can message and video call other Expose users, and send/receive SMS.

---

## Step 21: Interaction Tuning and Benchmarks

The gesture and scroll foundations were built in Step 3. This step is about tuning, optimization, and automated regression testing.

- [ ] Gesture recognition polish: app gesture DSL, compositor arbitration between system and app gestures
- [ ] Scroll physics tuning: snap points, directional locking, nested scroll arbitration
- [ ] Interaction QoS / deadline scheduling (LLP 0030)
- [ ] Touch prediction
- [ ] App launch optimization (snapshots, predictive prewarming)
- [ ] Golden Interactions benchmark suite — automated regression testing on reference hardware
- [ ] Frame timing audit: find and fix every >16ms frame

**Start the benchmark suite early** — even if you only have a few tests. Run it continuously from Step 3 onward. This step is when you invest in completeness and tuning, not when you start measuring.

**Done when:** The phone feels fast. Subjectively comparable to iOS in scroll, gesture, and app launch feel.

---

## Step 22: Daily-Driver Polish

The long tail of things you need to actually use it as your phone.

- [ ] Alarm clock / timer / clock app
- [ ] Calculator
- [ ] Photos app (gallery, albums, basic editing)
- [ ] Maps integration (web-based initially, native app later)
- [ ] OTA updates (atomic, rollback-safe)
- [ ] Battery management UI
- [ ] Fingerprint reader bring-up + unlock integration
- [ ] Accessibility basics (font scaling, high contrast, screen reader stub)
- [ ] Crash reporting / diagnostics
- [ ] First-run setup wizard (Wi-Fi, account, SIM, transfer data)

**Done when:** You can use it as your only phone for a day without reaching for another device.

---

## Step 23: AI Integration

- [ ] On-device wake word detection
- [ ] System assistant (voice-activated, context-aware)
- [ ] AI runtime (local tier 0/1, cloud tier 2)
- [ ] App action intents (assistant can invoke app features with consent)
- [ ] Smart suggestions (contextual, privacy-respecting)

---

## Step 24: Developer Experience and Ecosystem

Basic dev tooling (build, deploy, logs) has been in use since Step 4. This step is about the polished public-facing developer experience.

- [ ] Developer mode with persistent debug surfaces
- [ ] Expose CLI / SDK for building and packaging apps
- [ ] App directory (optional, curated, not a gatekeeper)
- [ ] Documentation site
- [ ] Expo integration: `expo run:expose` works

---

## Step 25: Second Device (Pixel 10 Pro XL)

- [ ] Port kernel, drivers, DT to Tensor G5 / Mali GPU
- [ ] PanVK (Mali Vulkan) validation
- [ ] Shannon modem reverse engineering or Android compat shim
- [ ] Device-specific calibration (display, touch, camera, sensors)

---

## Notes on Sequencing

**What can be parallelized:**
- Steps 0–4 are strictly serial (each depends on the last)
- Steps 5–8 are somewhat serial but overlap (you need IPC before services, but you can prototype services while finishing IPC)
- Steps 9–12 (power, audio, networking, sensors) can be parallelized across people
- Steps 13–16 (telephony, browser, Android compat, camera) can be parallelized — telephony needs audio+networking done, but browser and Android compat are independent
- Steps 17–18 (packages, SDK) can happen in parallel with 13–16
- Steps 21–24 are ongoing polish that starts whenever the foundation is ready

**The hardest parts:**
1. **Step 1** — GPU driver validation. If Turnip doesn't work on this Adreno, you're stuck.
2. **Step 4** — React Native on a custom compositor. Nobody has done this before. This is novel engineering.
3. **Step 5** — Rust Binder stack. The userspace bindings don't exist; you're writing them from scratch.
4. **Step 13** — Telephony. Modem bring-up is notoriously painful and underdocumented.
5. **Step 16** — Camera ISP. Vendor-specific, poorly documented, lots of tuning.

**What to keep in mind:**
- Always keep the phone bootable. Never go dark for more than a few days.
- Write the Golden Interactions benchmarks early and run them continuously, even if you only have a few tests at first. Don't wait for Step 21.
- The Android compat layer (Step 15) is your escape hatch for daily-driving before the native ecosystem exists.
- Telephony (Step 13) is what makes it a phone vs. a Wi-Fi tablet. It can come after the core platform is solid, but it's the milestone that changes what the device *is*.
- Dev tooling is infrastructure, not polish. A fast build-deploy-debug loop should exist from Step 4 onward.
