# LLP 0036: Built-in App Surface

**Type:** Plan
**Status:** Draft
**Systems:** Apps, System Services, UX, SDK
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Revised:** 2026-07-25
**Related:** LLP 0002, LLP 0007, LLP 0008, LLP 0009, LLP 0014, LLP 0016, LLP 0018, LLP 0019, LLP 0020, LLP 0021, LLP 0024, LLP 0025, LLP 0026, LLP 0027, LLP 0028, LLP 0033, LLP 0044, LLP 0141, LLP 0144

## Summary

Expose needs a set of first-party apps and system surfaces to be a usable phone on day one. This document catalogs every built-in app and system UI surface, assigns it to a ship tier, tracks its design status, and identifies dependencies. The goal is to ship the smallest credible set at launch and defer everything that users can get from the browser or third-party apps.

The real constraint is sequencing and infrastructure, not raw app count. Several apparently "simple" apps in this list depend on foundational services that need to exist first.

## Principles

1. **Fewer, better.** Every built-in app is code we maintain forever. Ship fewer apps and make them excellent rather than shipping a bloated default app suite.
2. **Browser is a real escape hatch.** We're shipping full Chromium (key decisions log, LLP 0016 §"Web browser: ship full Chromium"). That means Gmail, Google Calendar, Google Maps, and dozens of other services work on day one without us building anything. Lean on this.
3. **Dogfood the primary SDK.** Built-in apps should be Exact apps (Contract)
   wherever possible (LLP 0141). If Exact cannot build a great built-in app,
   that is a signal to fix the framework rather than bypass it. Designated
   shell UI (Lock Screen, Notification Shade, Quick Settings, Recent Apps,
   Incoming Call UI) and the System Keyboard are candidates for Exact Native
   under Draft LLP 0144; their process placement and promotion remain
   evidence-gated. The Browser remains a Chromium port. A
   built-in Expo/RN canary is required only for a release that deliberately
   activates and claims the secondary compatibility tier; it is not a
   standing dual-runtime or core-release obligation. This principle applies
   to Calculator, Clock, Settings, Photos, Contacts, App Store, and Media
   Player.
4. **Contacts is the spine.** The contacts data store is a dependency for Phone, Messages, and Calling. It needs to be designed early and well.

## App vs. System Surface

Several items in this document are really two deliverables:

1. A **brokered system layer**: service, picker, or privileged compositor surface that other apps depend on
2. A **first-party app UI** on top of that layer

This distinction matters for planning. LLP 0021's capability model makes contact picking and photo picking system-owned brokered flows, not just features inside ordinary apps. Likewise LLP 0014 makes the system keyboard a privileged compositor surface, not "just another app."

When an item has both layers, the system layer ships first and the app UI follows on top.

## Tier 1: Ship-blocking

These apps and surfaces are required for the OS to function as a phone. Without any one of them, the device is not usable.

### Home / Launcher

The shell. App grid, dock, widgets (if any), search entry point. This is the most-seen surface on the device and the primary expression of the grayscale-first design philosophy.

- **Status:** Not started
- **Dependencies:** Compositor (LLP 0007, LLP 0008), gesture recognition (LLP 0033)
- **Notes:** Exact Native is the preferred implementation candidate under
  Draft LLP 0144 (originally planned as an Expo app), but the surface and
  process placement are not yet accepted. It needs to feel instant — no
  perceptible launch time, ever. It must be one of the earliest surfaces built
  since every other app needs a shell to launch from during development.
  Temporary scaffolding is non-credit and must not turn the optional RN
  compatibility tier into a primary-path dependency.

### Phone / Dialer

Make and receive phone calls. Dial pad, recents, voicemail, in-call UI, DTMF, speakerphone, bluetooth audio routing.

- **Status:** Telephony stack researched (LLP 0019)
- **Dependencies:** contacts provider, telephony stack, audio system (LLP 0026), notification system service
- **Complexity:** Medium-high. The telephony integration is the hard part; the UI is straightforward.
- **Notes:** In-call UI must be a system overlay managed by the compositor, not a regular app window — see Incoming Call UI under System Surfaces. Call audio routing ties into LLP 0026.
- **Regulatory:** Must support emergency calling (911/112/etc.) with E911 location data. This is a legal requirement in the US (FCC) and EU for any device sold as a phone, not an optional feature. Emergency calls must work without a SIM card and without unlocking the device.

### Contacts

The contacts surface is two things:

1. The **contacts provider + contact picker**: system-owned identity infrastructure and brokered access flow
2. The **Contacts app**: the first-party UI for browsing, editing, and searching the address book

- **Status:** Not started
- **System layer dependencies:** capability broker (LLP 0021) for the picker flow; account / session service for Google sync, iCloud/CardDAV auth, and other identity-bound import paths. The provider itself is otherwise foundational.
- **App UI dependencies:** Contacts provider + contact picker
- **Complexity:** **High.** The UI is simple (list, detail, edit, search). The underlying system service is the hard part:
  - **Contacts provider:** A system service with a query interface, permissions model, and change notifications so that Phone, Messages, and Call can all read/write contacts through a well-defined API.
  - **Contact picker:** A broker-owned flow per LLP 0021. Apps should usually get selected-contact handles or snapshots rather than broad address-book access.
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
- **Dependencies:** contacts provider, telephony stack (for SMS/MMS), account / session service (Expo identity), notification system service
- **Complexity:** High. Custom protocol, E2E encryption, SMS integration, media handling, notifications.

### Camera

Photo and video capture. Viewfinder, shutter, mode switching, HDR, portrait mode (stretch), video recording.

- **Status:** Pipeline researched (LLP 0018)
- **Dependencies:** Camera HAL, compositor (for viewfinder), media library / photo picker (for capture handoff and review)
- **Complexity:** Very high. Camera quality is a phone-defining feature. The pipeline research in LLP 0018 is a strong start but implementation is enormous.
- **Notes:** Camera startup latency is the single most important metric. Target <300ms to first preview frame. Long lead time — start early, develop in parallel with other apps. The camera must not be blocked on the full Photos app UI; a lightweight review flow over the media library is sufficient while the gallery app matures. During Phase 3 (before the media library ships in Phase 4), the Camera will need a minimal inline capture-review UI.

### Photos / Gallery

The photos surface is also two things:

1. The **media library + photo picker**: system indexing/storage layer plus LLP 0021-style brokered photo selection
2. The **Photos app**: the first-party gallery/editor UI

- **Status:** Not started
- **System layer dependencies:** File system / media store, capability broker (LLP 0021)
- **App UI dependencies:** Media library + photo picker; Camera as a major content source
- **Complexity:** Medium-high. The basic viewer is straightforward; the media library, asset indexing, and picker semantics are the more foundational work. AI-powered features (search by content, face grouping, memories) are high-value but can come later.
- **Design priorities:**
  - Photo picker first. Apps should usually receive selected asset handles rather than broad photo-library access.
  - Fast asset indexing and thumbnail generation so both the picker and the gallery feel instant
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
- **Notes:** The browser is the escape hatch for every app we don't build (Gmail, Maps, and many others). It must be good. Needs a downloads UI so users can find files they've downloaded even without a full file manager.

### Settings

System configuration. Wi-Fi, Bluetooth, cellular, display, sound, notifications, accounts, storage, battery usage, about, developer options.

- **Status:** Not started
- **Dependencies:** All system services (it's the UI for everything)
- **Complexity:** Medium. Individually each settings panel is simple. The total surface area is large. Can be built incrementally — ship with the panels needed for basic device operation and add more over time.
- **Notes:** An ordinary Exact app (Contract), not a shell surface (LLP 0141; originally noted as a good Expo-app candidate). Settings doesn't need exotic performance — it needs to be clear and correct.

### Setup / Onboarding Wizard

The first thing any user sees. Language selection, Wi-Fi setup, Google/Expo account sign-in, contact import, data migration from old phone, biometric enrollment, notification preferences.

- **Status:** Not started
- **Dependencies:** Settings infrastructure, contacts provider (for import), account / session service, biometric enrollment, Wi-Fi/cellular
- **Complexity:** Medium. Each screen is simple, but the overall flow touches many system services and the data migration path (importing contacts, photos, messages from an old iPhone or Android phone) is a significant piece of work.
- **Notes:** This is literally the first impression of Expose. It must feel polished and fast. The data migration / phone switching story is critical for adoption — people won't switch if they lose their contacts and photos. Needs its own design discussion, possibly its own LLP, covering what data can be imported from iOS (via iCloud APIs, local backup, or cable transfer) and Android (via Google account sync, local backup, or cable transfer).

### Clock

Alarm, timer, stopwatch, world clock. People depend on their phone alarm to wake up every morning. Shipping without this makes the device unusable as a daily driver.

- **Status:** Not started
- **Dependencies:** Notification system service (for alarm alerts), audio system (for alarm sound)
- **Complexity:** Low. Excellent first-party Exact dogfooding candidate.
- **Notes:** The alarm must work reliably even when the device is in deep suspend (LLP 0016 §"Suspend strategy"). Alarms need to be registered with a system service that can schedule RTC wakeups, not just set timers in the app process. This is the one integration that's tricky despite the app itself being simple.

## Critical Infrastructure (not apps, not surfaces)

These are launch-critical prerequisites — system services that don't have a direct UI but sit on the critical path for multiple Tier 1 and Tier 2 apps/surfaces. They need to be built early and are easy to overlook because no user story asks for them directly.

The **audio system** (LLP 0026) is equally critical-path infrastructure — Phone, Clock, Incoming Call UI, Media Player, and Expose Call all depend on it. See that RFC for details; it's not duplicated here.

### Notification System Service

A daemon that accepts notifications from apps and system services, persists them, manages priority/grouping, and dispatches them to the appropriate surfaces (Lock Screen, Notification Shade, banners, sound/vibration). This is load-bearing infrastructure:

- **Clock** depends on it for alarm alerts (Phase 2)
- **Lock Screen** depends on it for notification display (Phase 2)
- **Notification Shade** is purely a UI over this service (Phase 4)
- **Media Player** depends on it for media controls (Phase 5)
- **Phone** depends on it for missed call/voicemail notifications (Phase 5)
- **Messages** depends on it for message notifications (Phase 6)
- Every third-party app depends on it

Must be functional by Phase 2. Needs its own API design — apps post structured notifications; the system decides how to present them.

### Capability Broker

The control plane from LLP 0021. It owns picker-based access, permission prompts, lease issuance, persistent grant policy, and privileged-access approval flows.

- **Contacts provider + contact picker** depends on it for broker-owned contact selection
- **Media library + photo picker** depends on it for selected-asset access
- **Share Sheet** depends on it for broker-owned chooser semantics and scoped attachment handles
- Every future file import/export surface depends on it

Must be functional before the contact picker, photo picker, and share sheet are real. If this service slips, multiple later phases become blocked simultaneously.

### Account / Identity & Session Service

Device-side account plumbing for Expose. This is distinct from the fact that Expo already has cloud account infrastructure: the phone still needs a local service for sign-in, secure token storage, session refresh, account switch/logout, and SDK-facing account APIs.

- **Setup / Onboarding Wizard** depends on it for Google/Expo sign-in
- **Contacts** depends on it for Google sync and other account-backed import paths
- **Messages** depends on it for Expo identity and key distribution
- **Expose Call** depends on it for Expo identity and reachability/signaling setup
- **Settings** depends on it for account management UI
- LLP 0022's continuity story assumes this exists on-device

Must be functional by Phase 2 so the device can sign in cleanly and by Phase 3 so account-backed sync paths can exist.

### Biometric Auth Service

Fingerprint sensor HAL integration, enrollment flow, and unlock verification. Users in 2026 will not accept PIN-only unlock.

- **Lock Screen** depends on it (Phase 2)
- **Setup Wizard** depends on it for enrollment (Phase 2)
- App-level biometric auth (confirming payments, viewing sensitive data) depends on it later

Hardware-specific: Nothing Phone (4a) Pro and Pixel 10 Pro XL have different fingerprint sensors (under-display optical vs. under-display ultrasonic). Both need HAL integration. Needs at least a research LLP.

## System Surfaces

These are not standalone apps but major UI surfaces that need design and engineering. Some are true Tier 1 launch blockers; others are Tier 2 day-one surfaces that materially improve usability but are not required for the OS to function as a phone. Each item below calls out its tier explicitly.

### System Keyboard / Text Input

First-party keyboard, text input protocol, keyboard switcher, and dictation entry point. Per LLP 0014 this is a privileged compositor surface, not an ordinary app.

- **Tier:** Tier 1
- **Status:** RFC written (LLP 0014)
- **Dependencies:** Compositor (LLP 0007, LLP 0008), input method manager, haptics, text input protocol
- **Notes:** This is existential to the product. It needs low latency, glide typing, reliable fallback, and correct secure-field behavior. Browser, Settings, Messages, Terminal, search, login, and app install flows all depend on it.

### Lock Screen

Always-on or wake-on-tap display. Shows time, date, notifications, and quick actions. Entry point for emergency calling (must be accessible without unlocking).

- **Tier:** Tier 1
- **Status:** Not started
- **Dependencies:** Compositor (LLP 0007), notification system service, biometric auth service (fingerprint/face)
- **Notes:** The lock screen is the most-seen surface after the home screen. It sets the first impression every time you pick up the phone. Grayscale-first design philosophy applies strongly here.

### Notification Center / Shade

Pull-down notification list. Grouped by app, actionable (reply, dismiss, expand), clearable.

- **Tier:** Tier 2
- **Status:** Not started
- **Dependencies:** Compositor, notification system service, gesture recognition (LLP 0033)
- **Notes:** Notification grouping and priority are critical — a notification system that overwhelms the user is worse than none. The AI assistant could help here (smart summary, priority ranking).

### Quick Settings / Control Center

Swipe-accessible toggles: Wi-Fi, Bluetooth, brightness, flashlight, Do Not Disturb, airplane mode, cellular data, screen rotation, volume. Possibly expandable to a fuller grid.

- **Tier:** Tier 2
- **Status:** Not started
- **Dependencies:** Compositor, system services for each toggle
- **Notes:** This is where flashlight, screen recording toggle, and other quick utilities live. They don't need standalone apps.

### Recent Apps / Task Switcher

View and switch between running apps. Swipe to dismiss. Clear all.

- **Tier:** Tier 2
- **Status:** Not started
- **Dependencies:** Compositor (LLP 0007, LLP 0008), gesture recognition (LLP 0033), app lifecycle (LLP 0016 §"App lifecycle")
- **Notes:** Performance-critical — this transition must be fluid. The compositor's app snapshot system feeds directly into this.

### Share Sheet

System-wide share target picker. Any app can register as a share source or destination. Used by Photos, Browser, Messages, and third-party apps.

- **Tier:** Tier 2
- **Status:** Not started
- **Dependencies:** package metadata / share-target registration, capability broker (LLP 0021)
- **Notes:** Gets referenced by multiple apps in this doc. It should piggyback on app bundle metadata rather than inventing a separate ad-hoc registration world.

### Incoming Call UI

Full-screen or banner overlay for incoming phone/video calls. Accept, decline, reply-with-message. Must work from lock screen, home screen, and within any app.

- **Tier:** Tier 1
- **Status:** Not started
- **Dependencies:** Compositor (overlay management), Phone/Dialer, Expose Call (LLP 0027), audio system (LLP 0026)
- **Notes:** This is a compositor-level surface, not part of the Phone app. It must interrupt any app smoothly and return cleanly when the call ends or is declined.

### Emergency / Safety

Emergency dialer, SOS gesture/shortcut, emergency contacts, and lock-screen medical ID. This is not a "nice to have" add-on to the Phone app; it is explicit launch scope for any device sold as a phone.

- **Tier:** Tier 1
- **Status:** Not started
- **Dependencies:** Lock Screen, Phone / Dialer, Contacts provider, location services, Settings
- **Notes:** Must be accessible without unlocking. Must work without a SIM card where regulations require it. Medical ID and emergency contacts need a well-defined lock-screen presentation that exposes only the intended subset of user data.

## Tier 2: Expected on day one

These aren't strictly required to make phone calls and send texts, but users will notice and be frustrated if they're missing. Ship them at launch if possible; if not, they're the first post-launch priority.

### Video / Audio Calling (Expose Call)

FaceTime equivalent. Video and audio calls to Expose users (via Expo account) and to anyone (via shareable browser link).

- **Status:** RFC written (LLP 0027)
- **Dependencies:** contacts provider, audio system (LLP 0026), compositor (PiP, call overlay), networking, account / session service (Expo identity), notification system service
- **Complexity:** High. WebRTC, TURN/STUN infrastructure, group calling (SFU), PiP compositor integration.

### Calculator

Basic and scientific calculator.

- **Status:** Not started
- **Dependencies:** None
- **Complexity:** Very low. A good first ordinary Exact app to build and dogfood.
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
- **Dependencies:** Audio system (LLP 0026), notification system service (for media controls)
- **Complexity:** Low-medium.
- **Notes:** Needed because Messages, Browser, and file transfers will produce media files that need to open in *something*. This isn't about competing with Spotify — it's about registering for audio/video MIME types so the OS doesn't hit a dead end when the user taps a media file. Can be very simple.

### YouTube

First-party YouTube app built as a thin native shell around Chromium's mobile web experience, with OS integrations for background audio, PiP, system media controls, and deep links.

- **Status:** RFC written (LLP 0044)
- **Dependencies:** Chromium/WebView, compositor (PiP), audio system (LLP 0026), deep-link registration
- **Complexity:** Low-medium. The shell is intentionally thin; the complexity is in the shared WebView/media integrations that also benefit Browser and Media Player.
- **Notes:** This is the main exception to the "just use the browser" rule. YouTube works in Chromium, but the dedicated shell closes the background-audio, PiP, media-control, and app-icon gap that users will notice immediately.

### Terminal

Terminal emulator plus real shell environment. Expose committed to this in LLP 0002; it is part of the product identity even if it is not required for basic phone functionality.

- **Status:** Not started
- **Dependencies:** System keyboard / text input, PTY support, shell environment, file system
- **Complexity:** Low-medium.
- **Notes:** Valuable very early for internal debugging and power-user credibility. It should be a first-class launcher app, not a hidden developer-only tool.

## Tier 3: Defer

These apps are useful but not launch-critical. Users can get equivalent functionality from the browser or third-party apps.

### Calendar

- **Why defer:** Google Calendar in Chromium is good. Building a native calendar that's better than the web version is real work — recurring events, timezone handling, CalDAV sync, invitations, multi-account.
- **Why reconsider:** Calendar is one of the apps where "just use the browser" feels noticeably worse on mobile. Deep OS integration (event display on lock screen, smart scheduling with the assistant) is a differentiator. The AI assistant (LLP 0024) will want calendar data for scheduling — if the assistant is Tier 2, its most useful data source probably shouldn't be Tier 3.
- **Recommendation:** Defer from initial launch, but build in the first few months. Prioritize it as the first post-launch app. It's the strongest assistant integration surface and enables lock screen event display.

### Email

- **Why defer:** Gmail, Outlook, and other web email clients are excellent. Native email clients are massive to build and nobody loves them (see: every Android email app). The market has spoken — people use their provider's app or web client.
- **Recommendation:** Skip indefinitely. Let third-party apps fill this niche
  if there is demand. Focus engineering effort elsewhere.

### Maps / Navigation

- **Why defer:** Building a maps app requires map tile data (license from Google/Mapbox/OSM), routing engines, location search, real-time traffic, turn-by-turn navigation with voice, transit data, business listings. This is a multi-year, multi-team effort.
- **Recommendation:** Skip. Google Maps works in the browser. If there's demand for a tighter integration, ship a thin wrapper around a web maps provider. Consider a system-level location/geocoding API that third-party map apps can build on.

### Notes

- **Why defer:** Notes apps are abundant and people have strong preferences (Notion, Obsidian, Apple Notes, Google Keep). A default notes app rarely wins hearts.
- **Recommendation:** Skip. Good third-party Exact app opportunity.

### Weather

- **Why defer:** Weather is a widget/glance, not a destination app. Better served by a home screen widget or assistant integration than a standalone app.
- **Recommendation:** Skip as a standalone app. Build as an assistant capability and/or home screen widget when those systems exist.

### File Manager

- **Why defer:** Most users never open a file manager on their phone. Power users who want one can install a third-party option.
- **Recommendation:** Skip for launch. Add later as a simple Exact app.

## Dependency Graph

```
         ┌────────────────────────┐
         │ Contacts Provider /    │
         │ Contact Picker         │
         └──┬────┬────┬───┬──┬───┘
            │    │    │   │  │
            v    │    │   │  v
  ┌────────────┐ │    │   │ ┌──────────────┐
  │ Contacts   │ │    │   │ │ Emergency /  │
  │ App        │ │    │   │ │ Safety       │
  └────────────┘ v    v   v └──────────────┘
           ┌────────┐ ┌────────┐ ┌───────┐
           │ Phone  │ │Messages│ │ Call  │
           └────────┘ └────────┘ └───────┘

         ┌────────────────────────┐
         │ Media Library /        │
         │ Photo Picker           │
         └───────┬─────────┬──────┘
                 │         │
                 v         v
            ┌────────┐ ┌────────────┐
            │ Camera │ │ Photos App │
            └────────┘ └────────────┘

  ┌─────────────────┐   ┌──────────────────┐   ┌──────────────────┐
  │ Notification    │   │ Capability       │   │ Account / Session│
  │ System Service  │   │ Broker           │   │ Service          │
  └──────┬──────────┘   └────────┬─────────┘   └────────┬─────────┘
         │                       │                      │
         ├──> Clock (alarms)     ├──> Contact Picker   ├──> Setup Wizard
         ├──> Lock Screen        ├──> Photo Picker     ├──> Contacts Sync
         ├──> Notification Shade ├──> Share Sheet      ├──> Messages
         ├──> Media Player       └──> File pickers     ├──> Expose Call
         ├──> Phone, Messages                            └──> Settings
         └──> All apps (notifications)

                     ┌──────────────────┐
                     │ Biometric Auth   │
                     │ Service          │
                     └────────┬─────────┘
                              │
                              ├──> Lock Screen (unlock)
                              ├──> Setup Wizard (enrollment)
                              └──> App-level auth (later)

         ┌──────────────────────────┐
         │ Compositor / Gesture     │────────────────────────────┐
         │ (LLP 0007, 0008, 0033)  │                            │
         └───┬────────┬────────────┘                            │
             │        │                                         │
             v        v                                         v
  ┌────────────────┐  ┌──────────────┐  ┌──────────────────────────┐
  │ System Keyboard│  │Home / Launcher│  │ Notification Shade       │
  └───┬────────┬───┘  └──────────────┘  │ Quick Settings            │
      │        │                        │ Recent Apps               │
      v        v                        │ Share Sheet               │
  ┌────────┐ ┌──────────────┐           │ Incoming Call UI          │
  │Lock    │ │ Terminal     │           └──────────────────────────┘
  │Screen  │ └──────────────┘
  │(PIN)   │
  └────────┘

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
| **2** | **Notification system service**, **Capability broker**, **Account / session service**, **Biometric auth service** | These are the real enablers for the rest of the plan. Notification service unblocks Clock and Lock Screen; the broker unblocks contact/photo/file picker flows; the account service unblocks sign-in, sync, Messages, and Expose Call; biometric auth unblocks modern unlock and enrollment. |
| **2** | **System Keyboard / Text Input**, **Clock**, **Settings** (incremental), **Lock Screen**, **Terminal** | Keyboard is required before Browser, Terminal, account login, and serious daily-driver use. Clock tests alarm/notification infra. Terminal is useful early for debugging and validates Expose's "real computer" thesis. |
| | | *Note: Phase 2 is broad but the items are mostly independent. Settings and Lock Screen will keep evolving through later phases — what ships in Phase 2 is initial versions, not final.* |
| **3** | **Contacts provider + contact picker** | This now builds on the broker and account/session plumbing from Phase 2. It is the real dependency that unblocks Phone, Messages, Calling, emergency flows, and third-party contact access. |
| **3** | **Browser** (Chromium port — start now, ships later) | Long lead time. Start the port early; it can ship whenever it's ready. |
| **3** | **Camera** (pipeline — start now, ships later) | Very high complexity. Start early; iterate over months. |
| | | *Note: Phase 3 is the resource peak. Contacts, Browser, and Camera require different expertise (system services, web engine porting, HAL/ISP). They parallelize well if staffed, but a very small team may need to stagger them.* |
| **4** | **Contacts app**, **Notification Shade**, **Quick Settings**, **Recent Apps**, **Share Sheet**, **Media library + photo picker** | Separates the brokered system layers from the product UIs built on top. The Tier 2 system surfaces live here rather than pretending to be launch blockers. |
| **5** | **Setup / Onboarding Wizard** | Needs Settings infra, contacts provider (for import), account/session service, biometric enrollment, and Wi-Fi/cellular. Build it once enough system services exist to make the flow real. Despite being Phase 5, this is the literal first impression of the product — budget extra polish time before launch. |
| **5** | **Photos app** | Depends on the media library and photo picker rather than inventing those semantics itself. |
| **5** | **Phone / Dialer** + **Incoming Call UI** + **Emergency / Safety** | Needs Contacts + telephony stack. Emergency/medical flows are explicit launch scope, not a follow-up. |
| **5** | **Media Player** | Needed once Messages and Browser produce media files. |
| **6** | **Messages** | Needs Contacts + telephony + Expo account infra. |
| **6** | **YouTube** | Depends on Chromium/WebView plus media-session and PiP integration. Valuable thin-shell app once Browser and audio/compositor primitives are real. |
| **7** | **Expose Call** | Needs Contacts + audio + networking + Expo accounts. |
| **7** | **AI Assistant** | Needs model runtime + app actions framework. |
| **8** | **App Store** | Needs app bundle + identity infrastructure. Less urgent until third-party apps exist. |

## Accessibility

Accessibility is not an open question — it's a requirement. A TalkBack/VoiceOver equivalent (screen reader, switch access, magnification, hearing aid support) is needed for launch. This is both ethically correct and practically required: US carrier distribution requires Section 508 compliance, and the European Accessibility Act (in effect since 2025) applies to smartphones.

Accessibility should be designed into the system surfaces and SDK from the start, not bolted on later. This likely needs its own LLP — the scope is too large to cover as a subsection here, but it cuts across every app and surface in this document.

## Open Questions

1. **Data migration / phone switching** — the Setup Wizard needs to import contacts, photos, and ideally messages from an old iPhone or Android. This is critical for adoption and probably needs its own LLP. What transfer methods do we support? Cable, Wi-Fi Direct, cloud account sync, local backup restore?
2. **Photos cloud backup** — major infrastructure decision. Expo cloud storage? Google Photos API integration? Needs its own design discussion as it's a key factor in phone switching.
3. **Screen recording / screenshot** — system utility in Quick Settings, or a standalone tool?
4. **Voice recorder** — simple utility that comes up surprisingly often. Tier 2 or Tier 3?
5. **Downloads viewer** — the browser needs somewhere to show downloaded files. Minimal file list in browser settings, or a system-level downloads surface?
6. **Biometric auth** — fingerprint sensor HAL integration for two different sensor types (Nothing vs. Pixel). Needs a research LLP.

*Resolved: Ringtone and notification sound management belongs in Settings (Sound & Haptics panel). Not a standalone surface.*
