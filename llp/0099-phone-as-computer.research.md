# LLP 0099: Phone as Computer — Convergent Desktop Mode

**Type:** Research
**Status:** Draft
**Systems:** Compositor, Window Manager, Input, Display, Apps
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-10
**Related:** LLP 0002, LLP 0004, LLP 0007, LLP 0008, LLP 0013, LLP 0014, LLP 0017, LLP 0026, LLP 0030, LLP 0048, LLP 0058, LLP 0063, LLP 0073, LLP 0090, LLP 0140

> **Note (2026-07-22, updated 2026-07-23):** [LLP 0140 "Phone First, Portable Core"](./0140-phone-first-portable-core.principle.md) (Review) establishes phone-first plus a portable product core, and **deliberately ranks neither** native desktop (portability) nor this document's dock mode (convergence): both are peer doors requiring their own future Accepted Decision, ranked then on user evidence and priced cost. This document's user theses (education, enterprise, travel, docked Studio) are recorded there as convergence's input to that ranking; its convergence-specific residue is larger than display-out alone (audio routing, per-display persistence, sustained thermals, the undock transition — this document's own inventory). This document's cheap-now guardrails are absorbed and extended by LLP 0140 §Guardrails. Note in particular that LLP 0140 guardrail 3 proposes the opposite lifecycle default to this document's "desktop background state" sketch (declared execution classes only; no ambient minimized execution) and supersedes it once Active; the app-facing desktop-context flag sketched here is held open by LLP 0140 open question 9.

## Summary

This document explores whether an Exposé phone could function as a full desktop computer when connected to an external display, keyboard, and mouse — not by casting the phone screen, but by the compositor switching to a genuine desktop window-management mode with floating/tiling windows, mouse cursor, keyboard shortcuts, and multi-monitor support.

**This is a thought experiment, not a commitment.** The question is whether Exposé's architecture makes this more achievable than prior attempts (Samsung DeX, Motorola Atrix, Ubuntu Touch convergence), and whether the result would be good enough to replace a laptop for a meaningful segment of users.

## Prior art and why it failed

### Samsung DeX (2017–present)

The most sustained attempt. DeX gives Android a desktop-like mode: floating windows, taskbar, mouse cursor. It works. The problem is that it doesn't work *well*:

- **Android apps don't expect windows.** Most Android apps are designed for exactly one window size (the phone screen). In DeX, they either stretch awkwardly, letterbox, or crash. The fundamental issue is that Android's `Activity` lifecycle and configuration-change system was designed for one display.
- **Performance is mediocre.** Android's compositor (SurfaceFlinger) was not designed for overlapping floating windows with mouse-driven resize. Animations stutter. Window management feels sluggish.
- **No developer buy-in.** Samsung can't change the Android app model. Developers don't optimize for DeX because the user base is tiny.
- **Peripheral support is uneven.** Keyboard shortcut handling is fragmented across apps. Multi-monitor is limited.

### Ubuntu Touch convergence (2013–2016)

Canonical's vision was exactly right: the phone *is* the computer, the mode switches based on the display. The execution failed because:
- The phone hardware of 2013 was too slow.
- The app ecosystem never materialized.
- Mir (their display server) was custom and immature.
- The project was cancelled before convergence shipped properly.

### Motorola Atrix (2011)

Too early. Interesting hardware (laptop dock), but the software was a hacked-up Android/Linux hybrid that satisfied neither mobile nor desktop users.

## Why Exposé might succeed where others didn't

### 1. The compositor is designed from scratch

Exposé's compositor (LLP 0007, 0008) is custom, not inherited from Android's SurfaceFlinger. It already supports:
- Arbitrary surface sizes and positions.
- Compositor-native motion (smooth animations owned by the compositor, not the app).
- Layer-based composition with hardware plane offload.
- Input routing to arbitrary surfaces.

Adding floating windows, tiling, and mouse cursor support is a natural extension of this architecture, not a hack on top of a phone-only compositor.

### 2. Expo apps are responsive by nature

React Native apps built with Expo already support responsive layouts — the same component tree adapts to different screen sizes. Flexbox layout, which is the default, handles width changes naturally. This is the opposite of Android's Activity/Fragment/configuration-change model, which fights against dynamic resizing.

An Expo app running in a floating desktop window should "just work" for layout, because the layout system is designed for flexibility. There will be edge cases (hardcoded dimensions, phone-specific navigation patterns), but the baseline is dramatically better than Android.

### 3. Web apps scale naturally

Exposé treats web apps as a first-class tier (LLP 0073). Web apps already work at any window size — that's what they were designed for. In desktop mode, web apps would behave exactly as they do in a desktop browser. This gives the desktop mode a large, functional app library from day one with zero developer effort.

### 4. Chromium is already in the stack

Full Chromium (LLP 0002) is already a committed dependency. In desktop mode, Chromium can run as a full desktop browser with tabs, extensions, and developer tools. This alone covers a huge percentage of "laptop replacement" use cases: email, docs, spreadsheets, Slack, Figma, GitHub, etc. — all in the browser.

### 5. Terminal is planned

A terminal app (LLP 0036) is already on the roadmap. In desktop mode with a keyboard, the terminal becomes a real development and system administration tool. Combined with the first-class development environment (LLP 0090), this makes the phone a genuine workstation.

## What desktop mode would look like

### Display connection

When the user connects an external display (USB-C DisplayPort alt-mode, or wireless via Miracast/AirPlay-equivalent):

1. The compositor detects the new display and its capabilities (resolution, refresh rate, HDR).
2. The phone screen continues as a phone (or becomes a touchpad/secondary display).
3. The external display enters desktop mode: desktop wallpaper, taskbar, and windows.

### Window management

The compositor supports two window modes, switchable per-display:

**Phone mode (default on phone screen):**
- Full-screen or split-screen apps.
- Gesture navigation (swipe home, swipe for recents).
- The current Exposé experience.

**Desktop mode (default on external display):**
- Floating, resizable windows with title bars (close, minimize, maximize/tile).
- Tiling support: drag a window to the left/right edge to tile half-screen; drag to a corner for quarter-tile.
- A taskbar at the bottom: running apps, system tray (clock, battery, Wi-Fi, volume), app launcher.
- Right-click context menus.
- Keyboard shortcuts: Alt+Tab (window switcher), Super key (app launcher), Ctrl+Q (close app), etc.
- Multi-window: multiple apps visible simultaneously, each in its own window.
- Virtual desktops / workspaces (optional).

### Input handling

**Mouse/trackpad:**
- Standard desktop cursor (pointer, text cursor, hand, resize cursors).
- Click, right-click, scroll wheel, drag.
- The compositor translates mouse events into the appropriate input for each app surface.

**Keyboard:**
- Physical keyboard input routed directly to the focused window.
- System-level shortcuts (Alt+Tab, etc.) handled by the compositor.
- Per-app shortcuts work naturally (Ctrl+C for copy, Ctrl+Z for undo in apps that support it).
- The on-screen keyboard is hidden when a physical keyboard is connected.

**Phone screen as touchpad:**
- When an external display is connected, the phone screen can optionally act as a large touchpad for cursor control.
- Or it can remain as a phone screen (e.g., showing a different app, showing media controls, or continuing a phone conversation while working on the external display).

### App behavior in desktop mode

**Expo apps:**
- Render at the window's current size. Flexbox layout adapts.
- The app receives a "desktop" context flag, allowing it to optionally show a desktop-optimized UI (e.g., a sidebar that's hidden on phone, a toolbar instead of a bottom tab bar). This is opt-in — apps work without it.
- The app's title bar shows the app name and icon. The compositor owns the title bar, not the app.

**Web apps:**
- Render in a browser-like window. Standard responsive web design handles the rest.
- Multiple web apps can run in separate windows (not just tabs within Chromium).

**Chromium:**
- Runs as a full desktop browser. Tabs, extensions, DevTools, multiple windows.

**Terminal:**
- Runs in a resizable window. Multiple terminal windows supported.

**Native apps (Rust, C++, Zig):**
- Render at whatever size they support. Most native apps built for Exposé would use the compositor's surface API and handle resize.

### App lifecycle in desktop mode

This is the hardest design question for convergence, and it arises from a fundamental tension with LLP 0017's iOS-style suspension model.

**The problem:** LLP 0017 establishes that background apps are suspended — zero CPU, process frozen in memory. This is essential for phone battery life. But desktop users expect background windows to keep running: Slack stays connected, terminal processes continue, music plays, downloads proceed. Suspending a window just because it lost focus would make desktop mode feel broken.

**Proposed resolution: desktop mode relaxes the suspension policy.** When an external display is connected and desktop mode is active:

- **Visible windows on any display are never suspended.** An app with an open window on the external display stays active even if the phone screen shows a different app.
- **Minimized-to-taskbar apps enter a "desktop background" state** — reduced priority but not frozen. They can maintain network connections, run timers, and process events. This is closer to desktop behavior but still subject to memory pressure (the OS can freeze minimized apps if RAM is tight, with a visual indicator on the taskbar).
- **When the external display is disconnected, the phone reverts to phone-mode suspension rules.** Apps that were running in desktop background mode are suspended as normal. This transition must be smooth — the user sees their phone as they left it, and desktop-mode apps gracefully save state.
- **Battery impact:** Desktop mode will drain the battery faster than phone mode. This is acceptable because desktop mode typically implies the phone is connected to power (via the USB-C dock). If the phone is running desktop mode on battery (wireless display), the OS should warn about battery drain and optionally apply more aggressive background limits.

This is a pragmatic compromise: desktop mode opts into higher power consumption in exchange for desktop behavior, but only while the display is connected. The phone's default power discipline is preserved for phone-mode use.

### Audio routing

When an external display is connected, audio routing needs explicit policy (interacts with LLP 0026's audio session model):

- **Default priority order:** (1) Connected Bluetooth audio, (2) external display's speakers (via HDMI/DP audio), (3) phone speakers.
- **The user can override** via a quick-settings audio-output picker (same as phone mode, but with the display as an additional output option).
- **Per-session routing:** Media audio (music, video) defaults to the highest-priority output. Communication audio (calls) defaults to the phone's earpiece or connected headset, not the display speakers. Notification sounds follow media output by default but can be pinned to the phone.
- **Disconnect behavior:** If the display disconnects, audio seamlessly falls back to the next available output (Bluetooth → phone speaker). No audio interruption.

### Window state persistence

Users expect their desktop layout to persist across sessions:

- **Disconnect + reconnect:** Windows restore to their previous positions and sizes. The compositor serializes window geometry per-display (identified by EDID) on disconnect and restores on reconnect. This enables the "dock at work, undock for commute, dock at home" workflow.
- **App termination:** If an app was killed by the OS during phone mode (memory pressure), its window position is still remembered. On relaunch in desktop mode, the window appears where it was.
- **Per-display memory:** Different displays remember different layouts. The office monitor gets one window arrangement; the home TV gets another.

### Performance considerations

Modern phone SoCs are powerful enough for desktop workloads in many scenarios:

- **Snapdragon 7 Gen 4 (Nothing Phone 4a Pro):** 8 cores, Adreno 735 GPU. Adequate for productivity, web browsing, light creative work. Not for video editing or heavy 3D.
- **Tensor G5 (Pixel 10 Pro XL):** 9 cores, Imagination PowerVR GPU. Similar tier.

The limiting factors are:
- **RAM.** 8-12 GB is typical for a flagship phone. Desktop multitasking with many windows pushes this. Exposé's aggressive app suspension (LLP 0017) helps — background apps consume zero CPU and their memory can be compressed or paged.
- **Thermal throttling.** Sustained desktop workloads (compiling, video calls, many browser tabs) generate more heat than brief phone interactions. The phone form factor has limited thermal dissipation. Desktop mode may need to be more aggressive about throttling or warning the user.
- **GPU.** Driving an external 4K display while maintaining 60fps across multiple windows is demanding. 1080p or 1440p external display is more realistic for smooth performance.
- **Storage I/O.** Launching many apps simultaneously hits storage bandwidth. F2FS (LLP 0066) helps, but phone flash is slower than desktop NVMe.

### What this replaces (and what it doesn't)

**Desktop mode could replace a laptop for:**
- Email, messaging, calendar (web or native apps).
- Document editing (Google Docs, Notion, etc. in browser).
- Web browsing (full Chromium).
- Slack, Discord, Teams (web or native).
- Light coding (terminal + editor, or web-based IDEs).
- SSH/remote access to servers.
- Presentations (slides on external display).
- Light photo/video review (not heavy editing).
- Reading, research, note-taking.

**Desktop mode would not replace a laptop for:**
- Heavy video editing (DaVinci Resolve, Premiere).
- 3D rendering or CAD.
- Large compilation workloads (though remote compilation is fine).
- Running x86 desktop software (no emulation in scope).
- Gaming beyond mobile-tier.

This covers a large percentage of knowledge workers, students, and casual users — especially in markets where a phone is the only computing device people own.

## Difficulty assessment

### What's relatively easy (given Exposé's architecture)

- **Floating windows in the compositor.** The compositor already handles arbitrary surfaces. Adding title bars, resize handles, and drag is incremental.
- **Mouse cursor rendering.** A hardware cursor plane or compositor-rendered cursor is standard.
- **Keyboard shortcut dispatch.** The input system already routes to the focused surface. Adding a shortcut table for system-level bindings is straightforward.
- **Taskbar.** It's an Expo app (or a compositor-owned surface) that shows running apps and a system tray.
- **Expo app resizing.** Flexbox layout handles this.

### What's moderately hard

- **Multi-display management.** Tracking two displays with different resolutions, refresh rates, and DPI. Deciding which display gets which windows. Handling connect/disconnect gracefully.
- **Drag-and-drop between windows.** Cross-app drag-and-drop requires IPC and a shared data transfer protocol. This is solvable but needs design.
- **Alt+Tab / window switcher.** Needs a smooth, compositor-native overlay that shows window previews.
- **Desktop-mode UX polish.** Making the desktop feel *good* — smooth window animations, crisp text at non-phone DPI, responsive resize — is a lot of detail work.

### What's hard

- **USB-C DisplayPort alt-mode detection.** Not all USB-C ports on every SoC support DP alt-mode, and detection is hardware-specific. On the Snapdragon 7 Gen 4, alt-mode support depends on the USB PHY configuration, which requires driver work per device. The document assumes the compositor "detects the new display" but this requires explicit kernel-level support (DRM subsystem hotplug events + USB Type-C connector class drivers + device-specific USB PHY bring-up). This must be validated per-device during bring-up, and is a blocker for desktop mode on any given device. Wireless display (Miracast) avoids this entirely but adds latency. See LLP 0063 for driver architecture implications.
- **Performance at 4K.** Driving a 4K external display at 60fps with multiple composited windows and transparency effects is GPU-intensive. May need to limit to 1080p/1440p or simplify compositing on the external display.
- **Thermal management.** Sustained desktop workloads on phone hardware need careful thermal policy. The phone may need to communicate "I'm throttling, close some windows" in a user-friendly way.
- **Third-party app compatibility.** Some Expo apps will hardcode phone dimensions or use phone-specific navigation patterns (bottom tabs that don't make sense in a desktop window). Encouraging responsive design is a long game.

### What's not in scope

- **x86 emulation.** Not running Windows apps or traditional Linux desktop apps (unless compiled for ARM64 and the Exposé runtime).
- **GPU compute.** Not targeting desktop-class GPU workloads.
- **Multi-user.** The phone is a single-user device even in desktop mode.

### Wayland consideration

LLP 0007 treats Wayland vs. custom compositor protocol as an open decision point. Desktop mode is a strong argument *for* Wayland compatibility:

- **Protocol maturity.** Wayland defines well-tested protocols for floating windows (`xdg-shell`), drag-and-drop (`wl_data_device`), clipboard (`wl_data_device`), input method, and multi-display — exactly the primitives desktop mode needs. Building custom equivalents is reinventing well-solved problems.
- **Desktop Linux app compatibility.** If Exposé ever supports native Linux desktop apps (ARM64 binaries), they'll expect Wayland. GTK4 and Qt6 apps work out of the box on Wayland compositors.
- **Ecosystem tooling.** Wayland-compatible compositors get display management tools, screen capture protocols, and accessibility hooks for free.
- **Tradeoff:** Wayland adds protocol complexity to the compositor. For phone-mode (full-screen surfaces, no floating windows), a simpler custom protocol may be faster. A viable hybrid: use a custom fast path for phone-mode Expo apps (shared-memory layer commits, LLP 0013), and support `xdg-shell` for desktop-mode windows and native apps. The compositor can speak both protocols.

This decision should be made explicitly before compositor work proceeds too far. Desktop mode doesn't require Wayland, but it makes the Wayland case significantly stronger.

## Relationship to other platforms

If Exposé nails this, the pitch becomes: "Buy one device. It's your phone, your tablet (with a Bluetooth keyboard case), and your desktop (with a dock)." This is especially compelling in:

- **Developing markets** where many people's only computer is their phone. A $400 phone + $50 dock + any monitor = a full computing setup.
- **Education** where schools could buy phones instead of phones + laptops.
- **Enterprise** where employees get one device for mobile and desk work, with the enterprise profile (LLP 0086) ensuring consistent configuration.
- **Travel** where carrying one device instead of phone + laptop is genuinely liberating.

## Recommendation

Desktop mode is a high-impact, technically feasible feature that plays to Exposé's architectural strengths. It is not a v1 feature — the compositor, apps, and input system need to be solid on-phone first. But it should be a v2 or v3 headline feature, and the compositor architecture should be designed now to not preclude it.

**Specific near-term actions:**
1. Ensure the compositor's surface model supports arbitrary positioning, sizing, and overlapping from day one. Don't optimize exclusively for full-screen phone surfaces.
2. Ensure the input system cleanly separates touch from mouse/keyboard from the start. Don't hardcode touch assumptions.
3. Ensure Expo apps receive their container size dynamically and re-layout, rather than querying "the screen size" at startup.

These are cheap now and expensive to retrofit later.
