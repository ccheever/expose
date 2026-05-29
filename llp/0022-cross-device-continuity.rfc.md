# LLP 0022: Cross-Device Continuity & Super Device

**Type:** RFC
**Status:** Draft
**Systems:** Connectivity, System Services, Security, SDK
**Author:** Charlie Cheever / Claude / Opencode
**Date:** 2026-04-08
**Revised:** 2026-05-28
**Related:** LLP 0002, LLP 0099, LLP 0115

## Summary

This RFC proposes **Expose Continuity**, a cross-device system inspired by Apple's ecosystem and Huawei's HarmonyOS "Super Device". It treats the user's collection of devices (phones, computers, tablets, wearables, peripherals) as a single, shared pool of virtualized resources. 

Features are implemented via a lightweight **companion daemon** running on the user's desktop (macOS, Windows, Linux) and the phone's native services. Devices discover each other via mDNS (local network) or BLE (proximity), authenticate through a shared Expo account, and communicate over E2E-encrypted channels (X25519 + Noise KK).

Because we cannot implement everything on day one, features are strictly prioritized from easiest/highest-value to most difficult.

## Motivation

The best thing about using an iPhone with a Mac is that they feel like one system. HarmonyOS takes this even further, treating hardware boundaries as entirely flexible (e.g., using a phone's camera on a PC, or dragging a video call from a phone to a TV using a visual radar UI). 

Expose has a structural advantage here: **Expo accounts already exist.** Millions of developers have them. If we tie device continuity to Expo account sign-in, we get instant pairing, key distribution, and cloud relaying for free.

## Prioritized Feature Roadmap

This section defines the implementation order for cross-device capabilities, blending Expose's original continuity plans with the most powerful concepts from HarmonyOS.

### Priority 1: Universal Clipboard & Basic Handoff (Phase 1)
- **Universal Clipboard:** Copy text, URLs, images, or files on the Expose phone and paste on the computer (and vice versa).
- **Basic Handoff (onContinue / onNewWant):** Pass a URL or an app state token from the phone to the PC. If you are looking at a webpage or an Expo app on your phone, click a button to instantly open it on your PC.

### Priority 2: Message, Notification & Call Syncing (Phase 2)
- **Notification Mirroring:** Phone notifications appear natively in the Windows/macOS/Linux notification center.
- **Remote Reply:** Reply to SMS or messaging apps directly from the desktop notification.
- **Call Routing:** Answer or initiate cellular phone calls directly from the PC using the PC's microphone and speakers/headphones.

### Priority 3: Peripheral Sharing & Smart Audio (Phase 3)
- **Smart Audio Switching:** Headphones connected via Bluetooth Multipoint intelligently duck or pause based on device state (e.g., watching a video on PC, phone rings -> PC pauses, audio switches to phone). 
- **Keyboard & Mouse Sharing (Universal Control):** Move the PC's mouse cursor off the edge of the monitor and have it seamlessly appear on the phone or tablet screen, allowing you to control the mobile UI with desktop peripherals.

### Priority 4: Virtual Drives & File System Mounting (Phase 4)
- **Native OS Mounting:** The phone's entire file system mounts directly into Windows File Explorer, macOS Finder, or Linux file managers as a native network drive (via WebDAV or FUSE).
- **Direct Edit:** Open a file stored on the phone using PC software (like Word or Photoshop), edit it, and save it directly back to the phone without manual file transfers.

### Priority 5: Distributed Hardware (Camera & Mic) (Phase 5)
- **Continuity Camera:** Use the phone's high-quality rear camera as a wireless, low-latency webcam for the PC (in Zoom, Meet, etc.). 
- **Distributed Mic:** Use the phone's microphone array for PC audio input.

### Priority 6: Visual "Super Device" UI & Task Handoff (Phase 6)
- **The "Pull" Gesture (Visual Radar):** A graphical interface in the Control Center showing nearby devices as bubbles. Dragging the phone bubble into the PC bubble instantly hands off the active task (e.g., moving an active video call or a playing video to the bigger screen).
- **Cross-device Drag & Drop:** Drag a photo from the phone's screen (while using Keyboard/Mouse sharing) and drop it directly onto a Photoshop canvas on the PC.

### Priority 7: Advanced Displays & Multi-Screen Collaboration (Phase 7)
- **Tablet as Monitor/Input:** Use an Expose tablet as a wireless extended monitor for the PC, with support for stylus input routed back to the PC (like Apple Sidecar).
- **Multi-Screen Collaboration / Native Emulation:** Project the phone's interface onto the PC. Open multiple phone apps simultaneously in separate desktop windows. (Extremely hard: requires streaming compositor surfaces or shipping a mobile app engine for the desktop).

### Priority 8: Context-Aware Magic (Future)
- **Proximity Unlock:** Unlock the PC automatically when the user's unlocked Expose phone is physically close (via BLE RSSI or UWB).
- **Shared Compute:** Offload heavy ML tasks or compilation from the phone to a plugged-in PC on the same network to save battery and speed up processing.
- **Tap to Transfer:** NFC/UWB bumping the phone to the PC or a smart speaker to instantly transfer the currently playing media session.

## Architecture & Protocol Design

### Discovery and Pairing
Devices signed into the same Expo account discover each other in three tiers:
1. **Local network (primary):** mDNS/DNS-SD advertisement (`_expose-continuity._tcp`). Discovery is instant on the same Wi-Fi network.
2. **BLE proximity (supplementary):** The phone broadcasts a rotating identifier. The companion daemon listens for it. This enables the "walk up to your computer and it's already connected" experience.
3. **Cloud relay (fallback):** Devices connect through an Expo-hosted relay server. The relay never sees plaintext data — it's an encrypted pipe.

### Key Exchange and Trust
1. On first sign-in, each device generates an X25519 keypair and uploads the public key to the Expo account.
2. Devices perform a **Noise KK handshake** over the available transport. Both sides are mutually authenticated.
3. The resulting session provides forward-secret, E2E encryption.
4. **Offline key caching:** Keys are cached locally, allowing LAN connections to work even if Expo's servers are down.

### The Companion Daemon
The companion daemon is a lightweight system tray application running on the desktop:
- **Core:** Written in Rust. Handles mDNS, Noise transport, the Continuity protocol, and plugin dispatch.
- **Platform UI:** Native system tray integration per-platform (macOS menu bar app, Windows tray app, Linux AppIndicator).
- **Size & Performance:** Target <20 MB installed, <50 MB RAM at idle.
- **Message Protocol:** Uses a JSON plugin format inspired by KDE Connect (e.g., `id`, `type`, `body`).

## Deep Dives into Core Features

### Universal Clipboard (Phase 1)
When the active clipboard state changes:
1. The local clipboard service selects the **Continuity-syncable representation subset** (Text, URLs, Rich Text, Images, Files).
2. It sends a `clipboard-available` message to all connected devices. 
3. **Text/URLs (<1MB):** Sent immediately inline.
4. **Images/Files (<50MB):** Sent as a "lazy fetch". The receiving device stores metadata and only fetches the actual data when the user hits "Paste".
5. **Pre-fetching:** To hide paste latency, if a lazy payload is <5MB and on the same LAN, the receiving device eagerly pre-fetches it in the background.

### Smart Audio & Peripheral Coordination (Phase 3)
Instead of spoofing proprietary protocols like Apple's W1/H1 chips, Expose uses standard Bluetooth Multipoint and coordinates via the companion daemon:
- Devices exchange `audio-state` messages (`ringing`, `voice-active`, `media-playing`, `idle`).
- If the phone enters `ringing` or `voice-active` state, the PC companion daemon automatically ducks (reduces volume) or pauses its active media using native OS APIs (MPRIS, WASAPI, CoreAudio).
- The audio naturally routes to the phone via the headphones' native Multipoint support.

### AirPods And Account-Level Audio Handoff

AirPods should be treated as a first-class Expose continuity target, but Expose
should not pretend that it can clone Apple's private AirPods continuity stack.
The Apple experience is not just Bluetooth. It depends on Apple account
association, private BLE advertisements, accessory metadata, coordinated audio
route arbitration, and AirPods firmware behavior that trusts Apple devices in
special ways. Expose should not depend on spoofing W1/H1/H2 or iCloud protocols
for its product experience.

The product goal is narrower and shippable: **AirPods still connect through
standard Bluetooth, but the user interacts with them as an Expose account
accessory instead of as a Bluetooth settings object.**

#### Accessory Registry

When a user pairs AirPods or another personal headset to an Expose device, the
device creates a local accessory record and may sync non-secret metadata through
the user's Expose account:

- accessory display name
- Bluetooth address or privacy-stable identifier where available
- supported profiles and codecs
- last known battery state, if exposed through public or reverse-engineered
  metadata
- devices that have successfully paired with the accessory
- user preference for automatic, prompted, or manual handoff

Pairing keys remain local to each device unless a future Bluetooth key escrow
design is explicitly reviewed. Copying host Bluetooth identities or pairing keys
between devices is brittle, privacy-sensitive, and likely to produce bad
multi-device behavior.

#### Claim Audio Flow

Expose devices signed into the same account coordinate audio routing through the
continuity channel:

1. Device A is using the AirPods.
2. Device B sees the AirPods as a known nearby or account-known accessory.
3. Device B offers `Use AirPods Here`.
4. If the user accepts, Device B sends an `audio-claim-request` to Device A.
5. Device A pauses or ducks local media, releases the Bluetooth audio profile
   where possible, and records the handoff.
6. Device B connects to the AirPods through normal Bluetooth and resumes the
   target media or call session.

This is not as magical as Apple's private auto-switching, but it should remove
the worst Bluetooth UX failure: opening a settings panel, disconnecting on one
device, reconnecting on another, and manually resuming playback.

#### Proximity And Case Events

Where platform Bluetooth APIs expose enough information, Expose should listen
for nearby AirPods BLE advertisements and case-open/battery metadata. The system
may show a proximity sheet such as:

- `Connect AirPods`
- `Move AirPods from MacBook to Phone`
- `Resume Podcast on Phone`

The sheet must be best-effort. AirPods advertisement formats and metadata vary
by firmware and are not public platform contracts. If a field disappears or
becomes unreadable, Expose should degrade to known-device and manual claim flows
rather than breaking audio routing.

#### Session Handoff Beats Pairing Handoff

Expose controls its own apps, media sessions, and companion daemon. It should
therefore hand off **sessions** even when the underlying headset transport is
ordinary Bluetooth:

- pause on the source device before claiming audio
- transfer app state or media queue through Basic Handoff
- connect the headset on the target device
- resume at the same position

For many user-visible cases, this session-level handoff is more important than
whether the Bluetooth connection itself switched automatically.

#### Non-Goals

- Do not impersonate Apple devices or depend on private W1/H1/H2 protocols.
- Do not promise iCloud-style universal AirPods pairing.
- Do not require Bluetooth identity cloning across Expose devices.
- Do not block Smart Audio on AirPods-specific reverse engineering.
- Do not treat unreliable battery/case metadata as security- or routing-critical.

#### Open Questions

- Which AirPods BLE metadata can Expose read reliably on Linux, Android-derived
  Bluetooth stacks, macOS companions, and Windows companions?
- Is a secure, user-consented Bluetooth pairing-key escrow ever worth the
  privacy and reliability cost?
- Should Expose define a generic `PersonalAudioAccessory` model that also
  covers non-Apple earbuds, hearing aids, car audio, and speakers?
- How should this interact with Bluetooth Multipoint accessories that can stay
  connected to two devices at once?

### Distributed Camera (Phase 5)
- The phone advertises a virtual camera service.
- The companion daemon registers a virtual webcam driver on the host OS (e.g., a CoreMediaIO extension on macOS, or a DirectShow filter on Windows).
- Video frames are encoded (H.264/HEVC) and streamed over the E2E encrypted local network socket to the PC.

## Security Considerations
- **E2E encryption is mandatory.** Even on LAN, traffic is encrypted. The cloud relay is a dumb pipe.
- **Device revocation:** Revoking a device from the Expo account immediately invalidates its keys.
- **Clipboard expiry:** Payloads expire after 5 minutes to limit replay attack windows.
- **BLE privacy:** BLE advertisements use rotating MAC addresses derived from the account key to prevent physical tracking.

## Implementation Plan
- **Phase 1:** Core daemon (Rust), mDNS discovery, Noise transport, Expo account auth, Text/Image clipboard sync. (Target: Windows, macOS, Linux).
- **Phase 2:** Notification mirroring, remote reply, call routing.
- **Phase 3:** Bluetooth Multipoint detection, audio state exchange, fast pairing.
- **Phase 4:** WebDAV/FUSE file system mounting.
- **Phase 5:** Virtual webcam drivers and video streaming.
- **Phase 6 & 7:** Visual "Super Device" UI, multi-screen streaming (Post-v1 research).
