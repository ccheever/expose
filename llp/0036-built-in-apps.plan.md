# LLP 0036: Built-in App Surface

**Type:** Plan
**Status:** Draft
**Systems:** Apps, System Services, UX, SDK
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Revised:** 2026-04-08
**Related:** LLP 0002, LLP 0007, LLP 0008, LLP 0018, LLP 0019, LLP 0024, LLP 0026, LLP 0027, LLP 0028, LLP 0033

## Summary

Expose needs a set of first-party apps and system surfaces to be a usable phone on day one. This document catalogs every built-in app and system UI surface, assigns it to a ship tier, tracks its design status, and identifies dependencies. The goal is to ship the smallest credible set at launch and defer everything that users can get from the browser or third-party apps.

## Principles

1. **Fewer, better.** Every built-in app is code we maintain forever. Ship fewer apps and make them excellent rather than shipping a bloated default app suite.
2. **Browser is a real escape hatch.** We're shipping full Chromium (key decisions log, LLP 0016 §"Web browser: ship full Chromium"). That means Gmail, Google Calendar, Google Maps, YouTube, and dozens of other services work on day one without us building anything. Lean on this.
3. **Dogfood the SDK.** Built-in apps should be Expo apps wherever possible. If the Expo SDK + Expose adapters can't build a great built-in app, that's a signal to fix the SDK, not to bypass it.
4. **Contacts is the spine.** The contacts data store is a dependency for Phone, Messages, and Calling. It needs to be designed early and well.

## Tier 1: Ship-blocking

These apps and surfaces are required for the OS to function as a phone. Without any one of them, the device is not usable.

### Home / Launcher

The shell. App grid, dock, widgets (if any), search entry point. This is the most-seen surface on the device and the primary expression of the grayscale-first design philosophy.

- **Status:** Not started
- **Dependencies:** Compositor (LLP 0007, LLP 0008), gesture recognition (LLP 0033)
- **Notes:** Should be an Expo app with privileged system access. Needs to feel instant — no perceptible launch time, ever. Must be one of the earliest apps built since every other app needs a shell to launch from during development.

### Phone / Dialer

Make and receive phone calls. Dial pad, recents, voicemail, in-call UI, DTMF, speakerphone, bluetooth audio routing.

- **Status:** Telephony stack researched (LLP 0019)
- **Dependencies:** Contacts, telephony stack, audio system (LLP 0026)
- **Complexity:** Medium-high. The telephony integration is the hard part; the UI is straightforward.
- **Notes:** In-call UI must be a system overlay managed by the compositor, not a regular app window. Call audio routing ties into LLP 0026.
- **Regulatory:** Must support emergency calling (911/112/etc.) with E911 location data. This is a legal requirement in the US (FCC) and EU for any device sold as a phone, not an optional feature. Emergency calls must work without a SIM card and without unlocking the device.

### Contacts

The contacts app and, critically, the **contacts system service** — the identity backbone of the device. Phone, Messages, and Calling all depend on it.

- **Status:** Not started
- **Dependencies:** None (it's a dependency *for* others)
- **Complexity:** **High.** The UI is simple (list, detail, edit, search). The underlying system service is the hard part:
  - **Contacts provider:** A system service with a query interface, permissions model, and change notifications so that Phone, Messages, and Call can all read/write contacts through a well-defined API.
  - **Google sync:** OAuth + Google People API. Required at launch — most Android switchers will have Google contacts.
  - **iCloud sync:** Apple supports CardDAV, but Apple's auth flow is non-trivial. Important for iPhone switchers.
  - **SIM import:** Device-specific. Read contacts stored on the SIM card.
  - **Merge/dedup:** Contacts imported from multiple sources need intelligent deduplication.
- **Design priorities:**
  - Fast full-text search across name, number, email, notes
  - Clean system API with granular permissions (an app can request access to a single contact vs. the entire address book)
  - Photo/avatar support — contacts with faces feel more personal

### Messages

First-party messaging app. Expose-to-Expose encrypted messaging with SMS/MMS fallback.

- **Status:** RFC written (LLP 0028)
- **Dependencies:** Contacts, telephony stack (for SMS/MMS), Expo account system
- **Complexity:** High. Custom protocol, E2E encryption, SMS integration, media handling, notifications.

### Camera

Photo and video capture. Viewfinder, shutter, mode switching, HDR, portrait mode (stretch), video recording.

- **Status:** Pipeline researched (LLP 0018)
- **Dependencies:** Camera HAL, compositor (for viewfinder), Photos app (for review)
- **Complexity:** Very high. Camera quality is a phone-defining feature. The pipeline research in LLP 0018 is a strong start but implementation is enormous.
- **Notes:** Camera startup latency is the single most important metric. Target <300ms to first preview frame. Long lead time — start early, develop in parallel with other apps.

### Photos / Gallery

View, organize, and share photos and videos. Grid view, album organization, basic editing (crop, rotate, adjust), share sheet integration.

- **Status:** Not started
- **Dependencies:** Camera (as content source), file system / media store
- **Complexity:** Medium. The basic viewer is straightforward. AI-powered features (search by content, face grouping, memories) are high-value but can come later.
- **Design priorities:**
  - Fast scrolling through thousands of photos — this is a performance showcase
  - Pinch-to-zoom grid density (like iOS Photos)
  - Basic editing: crop, rotate, brightness/contrast, filters
  - Share to any app via system share sheet
- **Open:** Cloud backup is a major infrastructure decision. Expo account storage? Optional Google Photos sync? This needs its own design discussion — it's a key factor in switching from another phone.

### Browser

Full Chromium port. Tabs, bookmarks, history, downloads, autofill.

- **Status:** Decided — ship full Chromium (LLP 0016 §"Web browser: ship full Chromium")
- **Dependencies:** Compositor, keyboard/text input (LLP 0014), networking
- **Complexity:** Very high (but it's a port, not a from-scratch build). Chromium is the largest single dependency in the OS. Long lead time — start early, develop in parallel.
- **Notes:** The browser is the escape hatch for every app we don't build (Gmail, Maps, YouTube, etc.). It must be good. Needs a downloads UI so users can find files they've downloaded even without a full file manager.

### Settings

System configuration. Wi-Fi, Bluetooth, cellular, display, sound, notifications, accounts, storage, battery usage, about, developer options.

- **Status:** Not started
- **Dependencies:** All system services (it's the UI for everything)
- **Complexity:** Medium. Individually each settings panel is simple. The total surface area is large. Can be built incrementally — ship with the panels needed for basic device operation and add more over time.
- **Notes:** Good candidate for an Expo app. Settings doesn't need exotic performance — it needs to be clear and correct.

### Clock

Alarm, timer, stopwatch, world clock. People depend on their phone alarm to wake up every morning. Shipping without this makes the device unusable as a daily driver.

- **Status:** Not started
- **Dependencies:** Notification system (for alarm alerts), audio system (for alarm sound)
- **Complexity:** Low. Excellent Expo dogfooding candidate.
- **Notes:** The alarm must work reliably even when the device is in deep suspend (LLP 0016 §"Suspend strategy"). Alarms need to be registered with a system service that can schedule RTC wakeups, not just set timers in the app process. This is the one integration that's tricky despite the app itself being simple.

## System Surfaces

These are not standalone apps but major UI surfaces that need design and engineering. They're all Tier 1 — the device is unusable without them.

### Lock Screen

Always-on or wake-on-tap display. Shows time, date, notifications, and quick actions. Entry point for emergency calling (must be accessible without unlocking).

- **Status:** Not started
- **Dependencies:** Compositor (LLP 0007), notification system, biometric auth (fingerprint/face)
- **Notes:** The lock screen is the most-seen surface after the home screen. It sets the first impression every time you pick up the phone. Grayscale-first design philosophy applies strongly here.

### Notification Center / Shade

Pull-down notification list. Grouped by app, actionable (reply, dismiss, expand), clearable.

- **Status:** Not started
- **Dependencies:** Compositor, notification system service, gesture recognition (LLP 0033)
- **Notes:** Notification grouping and priority are critical — a notification system that overwhelms the user is worse than none. The AI assistant could help here (smart summary, priority ranking).

### Quick Settings / Control Center

Swipe-accessible toggles: Wi-Fi, Bluetooth, brightness, flashlight, Do Not Disturb, airplane mode, cellular data, screen rotation, volume. Possibly expandable to a fuller grid.

- **Status:** Not started
- **Dependencies:** Compositor, system services for each toggle
- **Notes:** This is where flashlight, screen recording toggle, and other quick utilities live. They don't need standalone apps.

### Recent Apps / Task Switcher

View and switch between running apps. Swipe to dismiss. Clear all.

- **Status:** Not started
- **Dependencies:** Compositor (LLP 0007, LLP 0008), gesture recognition (LLP 0033), app lifecycle (LLP 0016 §"App lifecycle")
- **Notes:** Performance-critical — this transition must be fluid. The compositor's app snapshot system feeds directly into this.

### Share Sheet

System-wide share target picker. Any app can register as a share source or destination. Used by Photos, Browser, Messages, and third-party apps.

- **Status:** Not started
- **Dependencies:** App registration system, capability broker (LLP 0021)
- **Notes:** Gets referenced by multiple apps in this doc. Needs to be a well-defined system service, not ad-hoc per-app implementation.

### Incoming Call UI

Full-screen or banner overlay for incoming phone/video calls. Accept, decline, reply-with-message. Must work from lock screen, home screen, and within any app.

- **Status:** Not started
- **Dependencies:** Compositor (overlay management), Phone/Dialer, Expose Call (LLP 0027), audio system (LLP 0026)
- **Notes:** This is a compositor-level surface, not part of the Phone app. It must interrupt any app smoothly and return cleanly when the call ends or is declined.

## Tier 2: Expected on day one

These aren't strictly required to make phone calls and send texts, but users will notice and be frustrated if they're missing. Ship them at launch if possible; if not, they're the first post-launch priority.

### Video / Audio Calling (Expose Call)

FaceTime equivalent. Video and audio calls to Expose users (via Expo account) and to anyone (via shareable browser link).

- **Status:** RFC written (LLP 0027)
- **Dependencies:** Contacts, audio system (LLP 0026), compositor (PiP, call overlay), networking, Expo account system
- **Complexity:** High. WebRTC, TURN/STUN infrastructure, group calling (SFU), PiP compositor integration.

### Calculator

Basic and scientific calculator.

- **Status:** Not started
- **Dependencies:** None
- **Complexity:** Very low. Perfect first Expo app to build and dogfood.
- **Notes:** Despite being simple, a well-designed calculator is a surprising delight moment. Good canvas for Nico to establish the app design language.

### AI Assistant

System-level intelligent assistant with deep OS integration and structured app actions.

- **Status:** RFC written (LLP 0024)
- **Dependencies:** AI model runtime (LLP 0025), app actions framework, system services
- **Complexity:** Very high. But this is a key differentiator — not a checkbox feature.

### App Store / Installer

Users need a way to discover and install apps. At launch this could be minimal — a curated list with search, not a full marketplace. The signed content-addressed bundle system (LLP 0009) and developer identity model (LLP 0020) provide the infrastructure.

- **Status:** Infrastructure designed (LLP 0009, LLP 0020), no app UI
- **Dependencies:** App bundle system, developer identity, networking
- **Complexity:** Medium for a minimal version, very high for a full marketplace.
- **Notes:** Could launch as a simple catalog/search UI over a curated app list. Full marketplace features (reviews, ratings, payment, editorial) come later.

### Media Player

Minimal player for audio and video files. Handles local files and provides system media controls (lock screen, notification).

- **Status:** Not started
- **Dependencies:** Audio system (LLP 0026), notification system (for media controls)
- **Complexity:** Low-medium.
- **Notes:** Needed because Messages, Browser, and file transfers will produce media files that need to open in *something*. This isn't about competing with Spotify — it's about registering for audio/video MIME types so the OS doesn't hit a dead end when the user taps a media file. Can be very simple.

## Tier 3: Defer

These apps are useful but not launch-critical. Users can get equivalent functionality from the browser or third-party apps.

### Calendar

- **Why defer:** Google Calendar in Chromium is good. Building a native calendar that's better than the web version is real work — recurring events, timezone handling, CalDAV sync, invitations, multi-account.
- **Why reconsider:** Calendar is one of the apps where "just use the browser" feels noticeably worse on mobile. Deep OS integration (event display on lock screen, smart scheduling with the assistant) is a differentiator. The AI assistant (LLP 0024) will want calendar data for scheduling — if the assistant is Tier 2, its most useful data source probably shouldn't be Tier 3.
- **Recommendation:** Defer from initial launch, but build in the first few months. Prioritize it as the first post-launch app. It's the strongest assistant integration surface and enables lock screen event display.

### Email

- **Why defer:** Gmail, Outlook, and other web email clients are excellent. Native email clients are massive to build and nobody loves them (see: every Android email app). The market has spoken — people use their provider's app or web client.
- **Recommendation:** Skip indefinitely. Let third-party Expo apps fill this niche if there's demand. Focus engineering effort elsewhere.

### Maps / Navigation

- **Why defer:** Building a maps app requires map tile data (license from Google/Mapbox/OSM), routing engines, location search, real-time traffic, turn-by-turn navigation with voice, transit data, business listings. This is a multi-year, multi-team effort.
- **Recommendation:** Skip. Google Maps works in the browser. If there's demand for a tighter integration, ship a thin wrapper around a web maps provider or rely on the Android compat layer for Google Maps. Consider a system-level location/geocoding API that third-party map apps can build on.

### Notes

- **Why defer:** Notes apps are abundant and people have strong preferences (Notion, Obsidian, Apple Notes, Google Keep). A default notes app rarely wins hearts.
- **Recommendation:** Skip. Good third-party Expo app opportunity.

### Weather

- **Why defer:** Weather is a widget/glance, not a destination app. Better served by a home screen widget or assistant integration than a standalone app.
- **Recommendation:** Skip as a standalone app. Build as an assistant capability and/or home screen widget when those systems exist.

### File Manager

- **Why defer:** Most users never open a file manager on their phone. Power users who want one can install a third-party option.
- **Recommendation:** Skip for launch. Add later as a simple Expo app.

## Dependency Graph

```
                    ┌──────────┐
                    │ Contacts │
                    └────┬─────┘
              ┌──────────┼──────────┐
              v          v          v
         ┌────────┐ ┌────────┐ ┌───────┐
         │ Phone  │ │Messages│ │ Call  │
         └────────┘ └────────┘ └───────┘

         ┌────────┐      ┌────────┐
         │ Camera │─────>│ Photos │
         └────────┘      └────────┘

         ┌──────────────────────────┐
         │ Compositor / Gesture     │──────────────────────┐
         │ (LLP 0007, 0008, 0033)  │                      │
         └────────────┬────────────┘                      │
                      │                                    │
              ┌───────┴───────┐                           │
              v               v                           v
      ┌──────────────┐ ┌────────────┐  ┌──────────────────────────┐
      │Home / Launcher│ │Lock Screen │  │ Notification Shade       │
      └──────────────┘ └────────────┘  │ Quick Settings            │
                                       │ Recent Apps               │
                                       │ Share Sheet               │
                                       │ Incoming Call UI          │
                                       └──────────────────────────┘

         ┌───────────┐   ┌──────────┐
         │ AI Runtime│──>│Assistant │
         │ (LLP 0025)│   │(LLP 0024)│
         └───────────┘   └──────────┘
```

## Build Order

Items at the same number can be developed in parallel. Items at a higher number depend on items above them being at least partially functional.

| Phase | Apps / Surfaces | Rationale |
|-------|----------------|-----------|
| **1** | **Calculator**, **Home / Launcher** (stub) | Calculator is trivial SDK dogfooding. A stub launcher is needed immediately to test anything else. |
| **2** | **Clock**, **Settings** (incremental), **Lock Screen** | Clock tests alarm/notification infra. Settings grows as system services appear. Lock screen is needed for daily-driver testing. |
| **3** | **Contacts** (app + system service) | Unblocks Phone, Messages, and Calling. |
| **3** | **Browser** (Chromium port — start now, ships later) | Long lead time. Start the port early; it can ship whenever it's ready. |
| **3** | **Camera** (pipeline — start now, ships later) | Very high complexity. Start early; iterate over months. |
| **4** | **Notification Shade**, **Quick Settings**, **Recent Apps**, **Share Sheet** | System surfaces needed once multiple apps exist. |
| **5** | **Photos** | Unblocks Camera for daily use (need somewhere to review shots). |
| **5** | **Phone / Dialer** + **Incoming Call UI** | Needs Contacts + telephony stack. Includes emergency calling (regulatory requirement). |
| **5** | **Media Player** | Needed once Messages and Browser produce media files. |
| **6** | **Messages** | Needs Contacts + telephony + Expo account infra. |
| **7** | **Expose Call** | Needs Contacts + audio + networking + Expo accounts. |
| **7** | **AI Assistant** | Needs model runtime + app actions framework. |
| **8** | **App Store** | Needs app bundle + identity infrastructure. Less urgent until third-party apps exist. |

## Accessibility

Accessibility is not an open question — it's a requirement. A TalkBack/VoiceOver equivalent (screen reader, switch access, magnification, hearing aid support) is needed for launch. This is both ethically correct and practically required: US carrier distribution requires Section 508 compliance, and EU accessibility regulations (European Accessibility Act, effective 2025) apply to smartphones.

Accessibility should be designed into the system surfaces and SDK from the start, not bolted on later. This likely needs its own LLP — the scope is too large to cover as a subsection here, but it cuts across every app and surface in this document.

## Open Questions

1. **Ringtone / notification sound management** — is this part of Settings, part of Clock, or its own surface?
2. **Screen recording / screenshot** — system utility in Quick Settings, or a standalone tool?
3. **Voice recorder** — simple utility that comes up surprisingly often. Tier 2 or Tier 3?
4. **Photos cloud backup** — major infrastructure decision. Expo cloud storage? Google Photos API integration? Needs its own design discussion as it's a key factor in phone switching.
5. **Downloads viewer** — the browser needs somewhere to show downloaded files. Minimal file list in browser settings, or a system-level downloads surface?
