# LLP 0022: Cross-Device Continuity

**Type:** RFC
**Status:** Draft
**Systems:** Connectivity, System Services, Security, SDK
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Revised:** 2026-04-10
**Related:** LLP 0002

## Summary

This RFC proposes **Expose Continuity**, a cross-device system that enables:

1. **Universal clipboard** -- copy on your Expose phone, paste on your computer (and vice versa).
2. **Peripheral sharing** -- Bluetooth headphones and other peripherals that work intelligently across your Expose phone and your computer, with a focus on audio devices.

Both features depend on a lightweight **companion daemon** that runs on the user's desktop (macOS, Windows, Linux). Devices discover each other via mDNS on the local network, authenticate through a shared Expo account, and communicate over E2E-encrypted channels (X25519 + Noise KK). A cloud relay is available as a fallback when devices are on different networks.

## Motivation

The best thing about using an iPhone with a Mac is that they feel like one system. Universal Clipboard, AirPods switching, Handoff -- these features are invisible when they work and deeply missed when they don't. Android users get a fraction of this via Phone Link (Windows-only, clunky) or KDE Connect (great but niche).

Expose has a structural advantage here: **Expo accounts already exist.** Millions of developers have them. The identity and auth infrastructure is built. If we tie device continuity to Expo account sign-in, we get:

- A natural pairing mechanism (sign in on both devices, they find each other)
- A key distribution channel (devices exchange public keys via the account)
- A cloud relay path when local networking isn't available
- A reason for users to create an Expo account (network effect for the ecosystem)

The peripheral story is harder because we're one side of a two-sided market -- we can't make AirPods do magic switching without Apple's cooperation. But we can build the best possible experience with standard Bluetooth, support Bluetooth Multipoint, implement Google Fast Pair for quick pairing, and lay groundwork for LE Audio as it matures.

## Design

### Architecture overview

```
┌──────────────────────────────────────────────────────┐
│                 Expose Phone                          │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────┐ │
│  │  Clipboard    │  │  Peripheral  │  │  Notif /   │ │
│  │  Service      │  │  Coordinator │  │  File Xfer │ │
│  └──────┬───────┘  └──────┬───────┘  └─────┬──────┘ │
│         └──────────┬──────┴────────────────┘         │
│              ┌─────┴──────┐                           │
│              │ Continuity │                           │
│              │  Daemon    │                           │
│              └─────┬──────┘                           │
│                    │ mDNS / BLE / Cloud               │
└────────────────────┼─────────────────────────────────┘
                     │  E2E encrypted (Noise KK)
┌────────────────────┼─────────────────────────────────┐
│              ┌─────┴──────┐                           │
│              │ Companion  │  (system tray app)        │
│              │  Daemon    │                           │
│              └─────┬──────┘                           │
│         ┌──────────┼──────────────────┐               │
│  ┌──────┴───────┐  ┌──────┴───────┐  ┌────────────┐ │
│  │  Clipboard    │  │  Peripheral  │  │  Notif /   │ │
│  │  Bridge       │  │  Coordinator │  │  File Xfer │ │
│  └──────────────┘  └──────────────┘  └────────────┘ │
│                Desktop (macOS / Win / Linux)          │
└──────────────────────────────────────────────────────┘
```

### Part 1: Universal Clipboard

#### Discovery and pairing

Devices signed into the same Expo account discover each other in three tiers:

1. **Local network (primary):** mDNS/DNS-SD advertisement on a well-known service type (e.g., `_expose-continuity._tcp`). Both the phone's continuity daemon and the desktop companion daemon advertise and browse for this service. Discovery is instant on the same Wi-Fi network or wired LAN.

2. **BLE proximity (supplementary):** When on different networks but physically nearby, devices can discover each other via BLE advertisements. The phone broadcasts a rotating identifier derived from the Expo account. The companion daemon listens for it (requires BLE hardware, common on modern laptops). This is how Apple's Handoff works and it enables the "walk up to your computer and it's already connected" experience.

3. **Cloud relay (fallback):** When neither local network nor BLE is available, devices connect through an Expo-hosted relay server. The relay never sees plaintext clipboard data -- it's an encrypted pipe. This enables clipboard sync even when your phone is on cellular and your computer is on home Wi-Fi behind a NAT.

#### Key exchange and trust

On first sign-in, each device generates an X25519 keypair. The public key is uploaded to the Expo account (associated with a device ID and human-readable name). When two devices want to communicate:

1. Each retrieves the other's public key from the Expo account API.
2. They perform a **Noise KK handshake** over whatever transport is available. KK (not NK) because both sides already know each other's static key from the account API, so both sides are mutually authenticated from the first message. NK would only authenticate the responder, leaving the initiator anonymous -- wrong model for peer-to-peer device trust.
3. The resulting session provides forward-secret, mutually-authenticated E2E encryption.

The user can manage trusted devices in the Expo account dashboard (revoke a lost device, see when devices last synced, etc.).

**Offline key caching:** Devices cache peer public keys locally after the first successful exchange. If the Expo account API is unreachable (server outage, no internet on either device), cached keys are used for LAN connections. Keys are refreshed on next successful API contact. This ensures clipboard sync keeps working over LAN even when Expo's servers are down.

#### Clipboard sync protocol

When the active clipboard state changes on either device (user copy, explicit clear, sensitive auto-expiry, or another clipboard-service state transition):

1. The local clipboard service detects the change.
2. It selects the **Continuity-syncable representation subset** and packages that payload: MIME type(s), size, and the data itself for inline types (see table below). App-specific MIME types are omitted in v1.
3. If the clip has at least one syncable representation, it sends a `clipboard-available` message to all connected devices. For inline types, the payload data is included in this message. For lazy types, only metadata is sent.
4. If the new active clip is **not** syncable (for example, it is sensitive, custom-only, or otherwise local-only), the source device sends a `clipboard-unavailable` withdrawal message instead of staying silent. This tells peers that the previously synced clipboard from this source is no longer current.
5. For lazy types, the receiving device stores the metadata. The actual data is fetched on paste -- this avoids sending large images over the network when you're just copying text for yourself.
6. On paste of a lazy type, the receiving device sends a `clipboard-fetch` request and receives the data.

**Payload limits and types:**

| Type | Max size | Transport |
|------|----------|-----------|
| Text, URLs | 1 MB | Inline (sent immediately) |
| Images | 50 MB | Lazy fetch on paste |
| Rich text / HTML | 5 MB | Lazy fetch on paste |
| Files | 50 MB | Lazy fetch on paste |

Files larger than 50 MB are out of scope for clipboard sync. When a user copies a file >50 MB and pastes on another device, the paste does NOT silently fail. Instead, the receiving device shows a notification: "This file is too large for clipboard sync. Send via file transfer instead?" with a one-tap action that opens the file transfer flow with the file pre-selected. The file transfer plugin is available from Phase 1.

**Continuity-syncable representation subset:** Universal clipboard v1 syncs only standard clipboard representations:

- plain text and URLs (`text/plain`, `text/uri-list` for URL-style payloads)
- rich text / HTML
- images
- files

App-specific clipboard types (for example `application/x-figma-objects`) are **local only** in v1. If a local clip contains both app-specific and standard fallback representations, Continuity syncs only the standard subset and the remote device pastes that fallback. If a clip contains only app-specific representations and no syncable standard fallback, the clip remains local-only and the source device sends a withdrawal update so peers invalidate the previously synced clipboard from that source.

For file-like clipboard content, the sender never forwards device-local `content://` or filesystem identifiers verbatim as remote clipboard text. It materializes the clipboard-owned bytes/metadata and syncs them using the file transport above so the receiving device gets a real file payload rather than a meaningless local URI string.

**Withdrawal / tombstone semantics:** `clipboard-unavailable` carries the source device ID, a timestamp, and a reason such as `sensitive`, `local_only`, `cleared`, or `expired`. A receiving device uses the timestamp with the same last-write-wins rule as `clipboard-available`. If the receiver's active clipboard still points to the older remote clip from that source, it clears that active remote clip. If the receiver has since copied newer local or remote content, the withdrawal is ignored for the active clip but still updates the remembered continuity state for that source. This prevents stale remote clipboard state without clobbering newer local copies.

**Pre-fetch to hide paste latency:** Lazy fetch means paste has network latency for non-inline payloads. To mitigate this, the receiving device **pre-fetches eagerly when conditions are good**: if the payload is <5 MB and the devices are on the same LAN, fetch immediately on `clipboard-available` rather than waiting for paste. Over cloud relay or for larger payloads, fetch on paste but show a brief progress indicator in the paste target (e.g., a shimmer or placeholder). Apple does something similar -- Cmd+V triggers a fetch before the app reads the pasteboard. We should hook into the OS paste event on the desktop side to start fetching as early as possible.

Ordinary foreground clipboard reads do **not** trigger `clipboard-fetch` for unresolved lazy payloads. Network fetch is reserved for (a) explicit paste, or (b) the daemon's opportunistic pre-fetch under the conditions above.

**Multi-device targeting:** When multiple devices are connected to the same Expo account (e.g., work laptop and home desktop), `clipboard-available` is broadcast to all of them. Any device can fetch on paste. If BLE proximity data is available, the message includes signal strength so receiving devices can deprioritize pre-fetching if they're far from the source (e.g., your home desktop doesn't eagerly pre-fetch when you're at the office). This is an optimization, not a filter -- any signed-in device can always paste.

**Conflict resolution:** If two devices copy at nearly the same time, last-write-wins based on the `clipboard-available` message timestamp. Timestamps are device-local (not synchronized), so there's a small window where clock skew could cause the "wrong" clipboard to win. This is acceptable -- clipboard conflicts are rare in practice, and the user can always re-copy. We do NOT attempt clock synchronization or vector clocks; the added complexity isn't worth it for ephemeral clipboard data.

**Expiry:** Clipboard payloads expire after 5 minutes by default (configurable). This limits the window for any potential replay or interception. Apple uses ~2 minutes; we go slightly longer because the cloud relay path adds latency.

#### Desktop clipboard integration

The companion daemon integrates with each platform's native clipboard API:

- **macOS:** `NSPasteboard` via Objective-C bridge
- **Windows:** `SetClipboardData` / `GetClipboardData` Win32 API, or WinRT `DataPackage`
- **Linux:** X11 selections (`CLIPBOARD`) or Wayland `wl_data_device`, with `wl-clipboard` as a convenient fallback

### Part 2: Cross-Device Peripherals

#### The problem

Apple's AirPods switching works because Apple controls both sides: the phone OS, the desktop OS, and the headphone firmware. They coordinate switching through iCloud using the proprietary AAP (Apple Audio Protocol). We can't replicate this -- and we shouldn't try to spoof it.

But we can build the best possible experience using standard Bluetooth, and we can define a protocol that *our* ecosystem can use for smart switching.

#### Strategy: three tiers of peripheral support

**Tier 1: Standard Bluetooth (works today with any headphones)**

Any Bluetooth audio device that supports A2DP will work normally with Expose. The baseline experience is manual pairing and manual switching -- exactly what Android does today.

Improvements over stock Android:
- Better pairing UI (full-screen, clear instructions, remember failed attempts)
- Battery level display for all devices that report it (standardized in HFP 1.7+)
- Quick-switch tile in the notification shade

**Tier 2: Bluetooth Multipoint (works today with many headphones)**

Many mid-to-high-end headphones (Sony WH-1000XM5/6, Bose QC series, JBL, Jabra, etc.) support Bluetooth Multipoint -- maintaining simultaneous A2DP connections to 2+ source devices. Audio routes to whichever device is actively playing.

Expose can make this better:
- Detect Multipoint capability during pairing and inform the user
- Coordinate with the companion daemon for smart audio routing (see below)
- Show a unified "now playing" indicator across devices

**Audio coordination protocol (Tier 2):** This is the hardest part of the peripheral story and the place where user experience will be made or broken. The core idea: devices on the same Expo account exchange `audio-state` messages over the Continuity channel.

Each device reports its audio state **on change** (event-driven), plus a heartbeat every 30 seconds to confirm connectivity. Event-driven reporting gives instant response (no waiting for a poll interval) and saves battery compared to frequent periodic updates.

| State | Priority | Examples |
|-------|----------|---------|
| `ringing` | Highest | Incoming phone call, alarm |
| `voice-active` | High | Active phone call, video call (Zoom, Meet, etc.) |
| `media-playing` | Medium | Music, video, podcast |
| `media-paused` | Low | Media app open but paused |
| `idle` | None | No audio activity |

When a higher-priority state appears on one device, the Continuity daemon on the other device takes action:

- **`ringing` or `voice-active`:** Duck (reduce volume 80%) or pause media on the other device. On desktop, this uses the platform media control API -- MPRIS on Linux, `MediaPlaybackCommandManager` on Windows, `MPNowPlayingInfoCenter` on macOS. We pause/duck the *media session*, not the system volume, so we don't interfere with the user's volume setting or mute an active video call on the desktop side.
- **`media-playing`:** No automatic action. Both devices can play simultaneously -- the headphones route to whichever is active (standard Multipoint behavior). Optionally, the user can enable "single-source mode" in settings, which pauses the other device's media.
- **`idle` on all:** No action.

**How audio state is detected:**

- On Expose (phone): we control the OS, so we hook directly into the audio routing service. We know exactly when audio sessions start, stop, and change category (call vs. media vs. notification).
- On desktop (companion daemon): this is platform-specific and less precise:
  - **Linux:** Monitor PulseAudio/PipeWire sink inputs. We can see which apps are producing audio and their stream roles (`music`, `phone`, `game`, etc.).
  - **Windows:** Use the Windows Audio Session API (WASAPI) `IAudioSessionManager2` to enumerate active audio sessions and their states.
  - **macOS:** Use `CoreAudio` `AudioObjectPropertyListenerBlock` to monitor default output device activity. Detecting *which app* is playing is harder -- `NSRunningApplication` can check if an app is active but not if it's producing audio. We may need to use the `AudioHardwareService` HAL-level API, or accept coarser detection on macOS.

**What this does NOT do:** It does not force-disconnect or reconnect Bluetooth devices. It only coordinates media playback state. The headphones stay connected to both devices via Multipoint; we just make sure they're not both blasting audio at the same time. This is a pragmatic choice -- managing Bluetooth connections from a userspace daemon is unreliable (see "Desktop Bluetooth limitations" below).

**Tier 3: Expose Continuity Audio (new protocol, future)**

For headphone manufacturers that want to opt in, we define an open protocol for smart audio switching:

- **Discovery:** headphones advertise an Expose Continuity service UUID over BLE.
- **Account binding:** on first pair, the headphone firmware stores a hash of the Expo account ID. All devices on that account can claim the headphones.
- **Switching:** when a device wants audio, it sends a `claim-audio` message over the Continuity channel. Other devices on the account release their A2DP connection. The headphones reconnect to the claiming device.
- **Priority hints:** devices send the same `audio-state` messages used in Tier 2 (`ringing`, `voice-active`, `media-playing`, `media-paused`, `idle`). Headphones use these to break ties when multiple devices claim audio simultaneously -- e.g., a `ringing` device always wins over `media-playing`.

This is aspirational -- it requires headphone manufacturers to ship firmware that speaks our protocol. But the protocol should be simple, well-documented, and MIT-licensed to minimize the barrier. Even if only 1-2 headphone brands support it initially, it demonstrates the value.

#### AirPods specifically

AirPods paired to an Expose phone work as standard Bluetooth headphones. You get:
- A2DP audio
- Basic play/pause/skip controls (AVRCP)
- Microphone (HFP)
- Battery level (for AirPods Pro, reported via standard BT battery service)

You do *not* get:
- Automatic switching between Expose phone and Mac/iPhone
- Spatial audio / head tracking
- Ear detection (this uses a proprietary Apple protocol, but some basic in-ear detection may work over standard HFP)
- Conversation Awareness, Adaptive Audio, etc.

This is the honest reality. We should document it clearly rather than promising magic. If a user has AirPods and an Expose phone, the AirPods work -- they just work like normal Bluetooth headphones, not like AirPods-with-an-iPhone.

#### Google Fast Pair

Google's Fast Pair protocol is semi-open and well-documented. Expose should implement Fast Pair provider support:

- Detect BLE advertisements with Fast Pair model IDs
- Show a quick-pair notification (similar to Android)
- Register paired devices with the Expo account for cross-device recognition
- Support the Fast Pair "Find My Device" network if the user opts in

This gets us instant pairing with hundreds of existing headphones, earbuds, and speakers that already support Fast Pair.

#### Generalized peripheral coordination

The Continuity daemon can coordinate more than just audio. The protocol is extensible to other peripheral types:

| Peripheral | Coordination type | Example |
|-----------|-------------------|---------|
| Keyboard / mouse | Input routing | Type on phone's keyboard, output appears on desktop (like a KVM) |
| Stylus | Active device hint | Stylus near phone screen -> route drawing input to phone |
| Game controller | Connection handoff | Controller follows the active game across devices |
| Camera | Stream sharing | Use phone camera as desktop webcam |
| Storage | File access | Mount phone storage on desktop, or vice versa |

Each of these would be a separate plugin in the Continuity daemon, not core protocol. But the transport, discovery, auth, and encryption layers are shared.

#### Desktop Bluetooth limitations

The generalized peripheral table above is aspirational. On the phone side, we control the OS and can manage Bluetooth connections directly. On the desktop side, the companion daemon is a userspace application with limited Bluetooth control:

- **macOS:** `CoreBluetooth` is designed for BLE accessories, not for managing system-level Classic Bluetooth connections (A2DP, HFP). A userspace app cannot force-pair, force-disconnect, or switch audio routes for Classic BT devices. We can observe BLE advertisements and manage BLE-only peripherals, but audio device switching is out of reach without private APIs or a system extension. Practical implication: on macOS, Tier 2 audio coordination works by controlling media playback (pause/duck), NOT by managing BT connections.
- **Windows:** More flexible. The Windows Bluetooth APIs (`Windows.Devices.Bluetooth`) allow userspace apps to enumerate paired devices and initiate connections. We have more control here, though managing A2DP routing still requires working with the audio stack.
- **Linux:** BlueZ (over D-Bus) gives full control of Bluetooth connections from userspace, including pairing, connecting profiles, and managing audio routing via PulseAudio/PipeWire bluetooth modules. Linux is the most capable platform for peripheral coordination.

Bottom line: the companion daemon's peripheral coordination is primarily about **media state coordination** (which works on all platforms) rather than **Bluetooth connection management** (which only works well on Linux and partially on Windows). This is why the Tier 2 design controls playback, not connections.

### Part 3: Protocol Design

The Continuity protocol is used by both the phone daemon and the desktop companion daemon. It has two layers:

**Transport layer (Noise-based):** All Expose-to-Expose communication uses X25519 + Noise KK handshake over TCP. This provides forward-secret, mutually-authenticated E2E encryption. Device identity is the X25519 keypair registered to the Expo account. This is our protocol -- we control it end-to-end and it works over all three discovery transports (mDNS, BLE, cloud relay).

**Message layer (KDE Connect-inspired):** On top of the Noise transport, messages use a JSON plugin format inspired by KDE Connect. KDE Connect's message format is simple and proven: a JSON envelope with `id`, `type`, `body` fields, and a plugin system where each capability (clipboard, notifications, file transfer, etc.) is a named plugin that handles its own message types. We adopt this structure because it's well-designed, extensible, and familiar to contributors.

We do NOT adopt KDE Connect's transport layer (raw TLS with RSA-2048 device certificates) or its pairing flow (manual accept/reject). Our Noise-based transport with Expo account auth replaces both.

**KDE Connect compatibility (optional, separate listener):** For users who already have KDE Connect installed on their desktop, the companion daemon can optionally run a KDE Connect-compatible listener on the standard KDE Connect port (1716). This listener speaks the native KDE Connect protocol (TLS + RSA, manual pairing) and bridges messages to the Expose Continuity channel. This gives free interop with existing KDE Connect desktop/laptop installs without compromising the Expose-native protocol. This compatibility mode is a convenience feature, not a core requirement -- it can ship later or be community-maintained.

**What we take from KDE Connect:**
- JSON message format and plugin architecture
- Plugin concepts: clipboard, notification sync, file transfer, media control, battery reporting
- mDNS service discovery pattern

**Where we diverge:**
- **Auth:** Expo account-based key exchange instead of manual pair-and-confirm
- **Transport:** Noise KK over TCP instead of raw TLS with RSA certificates
- **Discovery:** Add BLE proximity and cloud relay alongside mDNS
- **Peripherals:** Audio coordination and the Tier 3 Continuity Audio protocol (not in KDE Connect)

### Part 4: Companion Daemon

#### Implementation

The companion daemon is a lightweight system tray application:

- **Core:** Written in Rust. Handles mDNS, Noise transport, the Continuity protocol, and plugin dispatch.
- **Platform UI:** Native system tray integration per-platform. On macOS, a menu bar app (AppKit/SwiftUI wrapper around the Rust core). On Windows, a system tray app (WinUI or raw Win32). On Linux, a tray icon via `libappindicator` or the StatusNotifier spec.
- **Size:** Target <20 MB installed, <50 MB RAM at idle.
- **Startup:** Launches at login, runs as a background process. No persistent notifications -- it should be invisible when working correctly.

#### Distribution

- **macOS:** DMG download from expo.dev, plus Homebrew cask (`brew install --cask expose-companion`)
- **Windows:** MSIX package from expo.dev, plus winget (`winget install Expo.ExposeCompanion`)
- **Linux:** Flatpak, AppImage, plus distro packages for Debian/Ubuntu (apt), Fedora (dnf), Arch (AUR)

## Security considerations

- **E2E encryption is mandatory.** The cloud relay server is untrusted. Even on LAN, traffic is encrypted to protect against local network attackers.
- **No clipboard data stored server-side.** The relay is a dumb pipe. Clipboard metadata (timestamps, device IDs) may be logged for debugging but payload content is never persisted.
- **Device revocation:** Revoking a device from the Expo account immediately invalidates its keys. The relay server stops forwarding to revoked device IDs. LAN connections check a revocation list on the next heartbeat (every 30 seconds).
- **Clipboard expiry:** Payloads expire after 5 minutes. A compromised device that comes online later cannot fetch stale clipboard contents.
- **BLE privacy:** BLE advertisements use rotating addresses derived from the account key, changed every 15 minutes. An observer cannot track a device's physical location by watching for a fixed BLE address.
- **Peripheral auth:** Only devices signed into the same Expo account can participate in peripheral coordination. A rogue device on the same network cannot inject `claim-audio` messages without the account-derived session key.

## Resolved questions

1. **Expo account requirement:** Expo account sign-in is **required** for Continuity. This is the simplest UX (sign in on both devices, they find each other), solves key distribution and device revocation cleanly, and matches industry precedent (Apple requires iCloud, Microsoft requires a Microsoft account). No QR-code / manual pairing fallback for v1.

2. **Rich clipboard types:** Standard types only for now (plain text/URLs, HTML, images, files). App-specific clipboard types (Figma objects, spreadsheet selections, etc.) stay local unless the writing app also provides a syncable standard fallback representation. Full custom-type sync can be a future extension if there's demand.

3. **Companion daemon as Expo SDK feature:** Yes -- the companion daemon should also be discoverable by `expo start` and usable for dev builds, log streaming, etc. This gives every Expo developer a reason to install it before Expose ships, creating a large installed base. **Critical constraint:** the daemon must stay lightweight -- target <20 MB download, <50 MB RAM at idle. No bloatware. If it starts feeling like gamer keyboard software, we've failed.

4. **Cloud relay:** Cloud relay is **on by default**. Making it opt-in means the feature silently breaks when you leave your home Wi-Fi and users think it's broken. E2E encryption is the privacy guarantee, not the transport. Clear messaging during setup: "Your clipboard data is end-to-end encrypted and never readable by Expo."

5. **LE Audio:** Post-launch, as a Tier 3 extension. Hardware ecosystem isn't there yet (early 2026). But the protocol and daemon architecture should be designed with LE Audio in mind so it's not a painful retrofit later.

## Open questions

1. **Headphone manufacturer outreach:** Nothing is the most natural first partner. The spec needs to be simple enough that adding support is a small firmware update, not a 6-month integration. Publish the spec, ship a reference implementation for common BT chips (Airoha, Qualcomm S series), and let adoption happen organically. Charlie has a path to connect with Nothing directly.

2. **Companion daemon scope creep:** Where's the line between "lightweight Continuity daemon" and "full desktop Expo IDE"? The daemon should do discovery, sync, and dev tool integration -- but it should NOT become a build system, editor, or dashboard. Keep it focused.

## Implementation plan

**Phase 1: Clipboard + Core daemon (all desktop platforms)**
- Implement Continuity daemon on Expose (mDNS discovery, Noise transport, clipboard sync)
- Ship companion daemon for macOS, Windows, and Linux (Rust core, native tray UI)
- Expo account key exchange
- Text and image clipboard sync over LAN
- Basic file transfer plugin (drag-and-drop or explicit send, not clipboard -- for files >50 MB)

Windows ships in Phase 1, not later. Windows is ~75% of the desktop market. If Continuity is a selling point for Expose, it needs to work where most people's computers are.

**Phase 2: Peripherals + Audio coordination**
- Bluetooth Multipoint detection and coordination
- Audio state exchange protocol (Tier 2)
- Google Fast Pair implementation
- Desktop media session integration (MPRIS, WASAPI, CoreAudio)

**Phase 3: Cloud relay + Polish**
- Cloud relay service
- BLE proximity discovery
- Notification mirroring
- Clipboard pre-fetch tuning and latency optimization
- KDE Connect compatibility listener (optional)
- Publish Expose Continuity Audio spec

**Phase 4: Ecosystem**
- Reference firmware for Continuity Audio
- Headphone manufacturer partnerships
- Generalized peripheral plugins (camera, input, storage)
- LE Audio support
