# LLP 0026: Audio System and Mixing Policy

**Type:** RFC
**Status:** Draft
**Systems:** OS, Runtime, System Services, SDK
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Revised:** 2026-04-08
**Related:** LLP 0002, LLP 0017, LLP 0019, LLP 0021

## Summary

This RFC defines how Expose plays audio and how overlapping audio from multiple apps is managed. The design has two parts:

1. **Audio plumbing:** how sound gets from app code to speakers/headphones (the stack).
2. **Audio policy:** how the system decides what to do when multiple apps want to make sound at the same time (focus, ducking, mixing).

The proposal is: **PipeWire as the audio server**, with an **iOS-inspired audio session model** exposed through the SDK. Apps request scoped audio sessions from the audio service; the system enforces mixing, ducking, routing, interruption, and background-continuation rules based on the session class plus capability and lifecycle policy. Some session classes are ordinary app-facing APIs, while others are system-owned or privileged-role-only.

## Motivation

A phone without good audio is not a phone. Audio touches:

- **Media playback** (music, podcasts, video)
- **Communication** (phone calls, VoIP, video chat)
- **Notifications and alerts** (ringtones, alarms, system sounds)
- **Games** (sound effects, background music)
- **Accessibility** (screen readers, spoken directions)
- **Recording** (microphone input, voice memos, video capture)

The hard problem is not playing a single sound — it is deciding what happens when a podcast is playing, a notification arrives, and a turn-by-turn direction fires at the same time. iOS and Android solve this differently, with meaningfully different user experiences.

## Background: How iOS and Android Handle This

### iOS: Audio Sessions

iOS uses **AVAudioSession** with a category system. Each app sets a category that declares its audio intent:

| Category | Behavior | Example |
|----------|----------|---------|
| **Ambient** | Mixes with other audio. Silenced by the mute switch. | A game with optional sound effects |
| **Solo Ambient** (default) | Interrupts other audio. Silenced by mute switch. | A casual game that is the main audio experience |
| **Playback** | Interrupts other audio. Ignores mute switch. | Music player, podcast app |
| **Record** | Silences other audio. Activates microphone. | Voice memo |
| **Play and Record** | Allows simultaneous play + record. | VoIP call, video chat |
| **Multi-Route** | Routes different audio to different outputs simultaneously. | DJ app sending monitor mix to headphones and main mix to speaker |

Key properties of the iOS model:

- **Categories are declarative.** The app says what kind of audio it is; the system decides what happens.
- **Interruptions are automatic.** When a Playback app starts, an Ambient app's audio stops. The interrupted app gets a notification and can respond (e.g., pause its UI).
- **Ducking is opt-in per session.** An app can set `.duckOthers` to lower other apps' volume instead of silencing them (e.g., navigation voice over music).
- **The mute switch is respected per category.** Ambient and Solo Ambient respect it; Playback and Record do not. This is a surprisingly important UX detail — alarms still go off when your phone is muted.
- **Audio route management is centralized.** The system handles switching between speaker, headphones, Bluetooth, etc. Apps get route-change notifications.

**What iOS gets right:** The category model is simple for developers and produces predictable behavior for users. Most apps only need to set one category and everything works. The mute switch behavior is well-understood by users.

**What iOS gets wrong:** The model is fairly rigid. The set of categories is fixed by Apple. Some legitimate use cases are awkward (e.g., a meditation app that wants to mix with background nature sounds from another app but also duck for notifications). Multi-app audio mixing is essentially not supported — iOS strongly favors one audio source at a time.

### Android: Audio Focus

Android uses **AudioFocus**, a request-grant system:

1. App requests audio focus with an `AudioFocusRequest` specifying:
   - **Usage** (media, alarm, notification, voice communication, etc.)
   - **Content type** (music, speech, movie, sonification)
   - **Focus gain type**: `GAIN` (permanent), `GAIN_TRANSIENT` (short, expects to return), `GAIN_TRANSIENT_MAY_DUCK` (short, other apps can just lower volume), `GAIN_TRANSIENT_EXCLUSIVE` (short, exclusive — like recording)
2. The system grants or denies the request.
3. Other apps receive focus-loss callbacks and are expected to respond (pause, duck, etc.).

The mixing is done by **AudioFlinger**, the audio server that runs as a system service. AudioFlinger mixes PCM streams from all active apps, with per-stream volume controlled by **AudioPolicyService**.

**AudioAttributes** classify audio streams by usage and content type, which determines:
- Which volume slider controls it (media, ring, alarm, notification, etc.)
- How it behaves during Do Not Disturb
- Whether it plays through the earpiece or speaker
- Priority for audio focus arbitration

**What Android gets right:** The focus system is more flexible than iOS's categories. Apps can negotiate — "I just need to duck you for a moment" vs. "I'm taking over." The separation of usage and content type gives finer-grained routing. Multiple apps can genuinely play audio simultaneously if they declare compatible focus types.

**What Android gets wrong:** Focus is advisory. Apps that lose focus are *expected* to pause or duck, but the system doesn't enforce it — a badly behaved app can keep blasting audio. This leads to the common Android experience of two apps playing audio at the same time in a fight. The model is also more complex for developers; many apps get audio focus wrong, especially around transient focus and ducking.

## Design

### 1. Audio Stack

```
┌─────────────────────────────────────┐
│          App (Expo / Native)        │
│   expose.audio.createPlayer(...)    │
│   expose.audio.createRecorder(...)  │
├─────────────────────────────────────┤
│       Expose Audio Service          │  ← System service (runs as daemon)
│  - Audio session management         │    Talks to apps via Binder (LLP 0013)
│  - Policy engine (focus/mixing)     │    Capability-gated (LLP 0021)
│  - Volume control per category      │
│  - Route management                 │
├─────────────────────────────────────┤
│           PipeWire                  │  ← Audio server
│  - Low-latency mixing              │    Handles PCM mixing, sample rate
│  - Graph-based audio routing        │    conversion, spatial audio
│  - Device management                │
├─────────────────────────────────────┤
│          ALSA (kernel)              │  ← Hardware abstraction
│  - Codec drivers                    │
│  - DMA, interrupts                  │
└─────────────────────────────────────┘
```

**Why PipeWire:**

- It is the modern Linux audio server, replacing both PulseAudio (consumer) and JACK (pro/low-latency). It handles both use cases.
- Graph-based routing model is powerful enough for complex audio scenarios (simultaneous Bluetooth call + speaker navigation + headphone music).
- Low-latency capable — can achieve sub-10ms round-trip latency, which matters for VoIP and real-time audio apps.
- Handles Bluetooth audio codecs (SBC, AAC, aptX, LDAC, LC3/LE Audio) via integration with BlueZ.
- Active upstream development with mobile use cases increasingly in scope (postmarketOS, Phosh, etc.).
- Session management via WirePlumber (the session manager) gives us programmable policy control.

**What Expose adds on top of PipeWire:**

PipeWire handles the plumbing (mixing, routing, device management). The **Expose Audio Service** handles the policy (what should play, what should duck, what should pause). This is analogous to Android's split between AudioFlinger (mixing) and AudioPolicyService (decisions), but using PipeWire instead of a custom mixer.

The audio service uses WirePlumber's Lua scripting interface to implement Expose's audio policy rules. When an app activates an audio session, the audio service adjusts PipeWire's routing graph accordingly — ducking streams, pausing streams, rerouting outputs.

Every active session is represented by a short-lived **session lease** owned by the audio service. Apps declare the families of audio behavior they may request in their manifest, but the service still validates the Binder caller identity, checks any required broker grant or special-access role, and may deny background continuation or privileged session classes even if the manifest declared them.

### 2. Audio Sessions (the app-facing model)

Expose uses an audio session model inspired by iOS but with improvements drawn from Android's flexibility. Apps do not set a global process-wide flag and hope the system behaves. They ask the audio service to activate a specific session class, the service validates that request, and the returned session lease becomes the object the policy engine reasons about.

#### Session ownership and eligibility

Not every session class is available to every app. Some are ordinary app-facing APIs, some are activated by system services on behalf of apps, and some require a privileged role approved through the capability broker.

#### Session types

| Type | Default policy | Who can activate it | Background continuation | Use case |
|------|----------------|---------------------|-------------------------|----------|
| **ambient** | Mixes with other output. Respects mute switch. | Any app | No | Game sound effects, optional UI sound |
| **media** | Interrupts other `media` and `ambient` unless mixing is explicitly enabled. Ignores mute switch. | Any app | Only with approved `background-audio` special access | Music, podcasts, audiobooks, video |
| **communication** | Interrupts everything except `accessibility`. Ignores mute switch. | Any foreground app with the needed microphone lease. Background continuation and incoming-call affordances require approved `realtime-communication` special access, mediated through the system Call Service. | While an active call/session exists | Phone calls, VoIP, video chat |
| **navigation** | Ducks active media with a speech-tuned fade. Ignores mute switch. | Foreground apps with location access. Background guidance requires approved `background-navigation` special access; trip tracking still needs either a trip-scoped location lease or a separate background-location grant. | While active guidance exists | Turn-by-turn directions |
| **recording** | Input is exclusive by default; playback behavior is configurable. | Any app with a microphone recording lease | Only with approved `background-recording` special access | Voice memos, audio capture |
| **notification** | Briefly ducks other output. Ignores mute switch. | Notification service only, on behalf of apps allowed to post audible notifications | N/A (transient) | Message alerts, app notifications |
| **ringtone** | Uses Ring stream and system DND/ringer policy. | Call Service only, on behalf of telephony or approved realtime-communication apps | N/A (transient) | Incoming call alert |
| **alarm** | Uses Alarm stream; may duck or override depending on user policy. Ignores mute switch. | Alarm/Clock service only, or approved alarm API on behalf of an app | N/A (transient) | Alarms, timers |
| **accessibility** | Never interrupted; ducks other output. | System accessibility service or approved third-party accessibility role only | While the role is active | Screen reader, spoken feedback |

Changes from iOS's model:

- **`navigation` is a first-class type.** On iOS, navigation audio is just a Playback session with `.duckOthers`. On Expose, it is its own type because the system can make smarter decisions — e.g., briefly lowering music volume for a direction, then restoring it, with a fade curve tuned for speech intelligibility.
- **`accessibility` is a first-class type.** Accessibility audio (screen readers, spoken descriptions) should never be interrupted by media or games. Giving it its own type lets the system enforce this, but it is gated behind the separate accessibility-service approval flow from LLP 0021 rather than being an arbitrary app-settable flag.
- **`notification`, `ringtone`, and `alarm` are separate from media.** On iOS, notifications use the system sound mechanism, not AVAudioSession. On Expose, they are part of the same policy model so the engine can reason about them uniformly, but they are system-owned session classes rather than direct third-party APIs.

#### Session options (modifiers)

In addition to the type, an app can set options on its audio session:

- **`mixWithOthers`**: Override the default interruption behavior and allow mixing where that session class permits it. A media player could set this to allow two media apps to coexist if the user intentionally chose that.
- **`duckOthers`**: Instead of fully interrupting, reduce others' volume. Applied automatically for `notification`, `navigation`, and `accessibility` policy, but some ordinary app-facing types can request it as well.
- **`interruptSpokenAudio`**: When this session interrupts others, escalate spoken-word audio (podcasts, audiobooks, TTS) from simple attenuation to a temporary cork, since ducked speech is unintelligible. This option belongs to the **interrupting** session, not the interrupted one.
- **`contentType`**: Classify the session's primary output as `speech`, `music`, `mixed`, or `sonification`. This is advisory metadata for policy decisions such as `interruptSpokenAudio`; it tells the system which sessions count as spoken content when another session asks to interrupt spoken audio specifically.
- **`allowBluetooth`**: Allow routing to Bluetooth audio devices (relevant for communication sessions where Bluetooth headsets have a different codec path).
- **`allowBluetoothA2DP`**: Allow high-quality Bluetooth audio (vs. the HFP/SCO profile used for calls).

System-reserved types do not expose this knob surface directly to third-party apps. Apps reach those behaviors through higher-level APIs such as notifications, alarms, call APIs, or accessibility-role APIs.

Ownership rule:

- the **interrupting** session chooses whether it wants `interruptSpokenAudio`
- the **interrupted** session declares whether its content should be treated as `speech`

#### Focus arbitration rules

When a session is activated, the Expose Audio Service applies these rules. Only the audio service, Call Service, notification service, alarm service, and approved accessibility services can activate the reserved classes listed above.

1. **`communication` interrupts everything** except `accessibility`. Phone calls and VoIP take priority. If a `media` session is active, it is corked at the audio-service layer rather than merely ducked; cooperating players typically map that to a visible paused state.

2. **`ringtone` uses the Ring stream and incoming-call policy.** While a call is ringing, active media is ducked or corked according to route and user setting; when the call is answered, the system Call Service transitions that session from `ringtone` to `communication`.

3. **`media` interrupts `ambient`** and other `media` sessions (unless `mixWithOthers` is set on the relevant sessions). This matches user expectation: opening Spotify pauses the podcast app.

4. **`notification` ducks active audio** briefly (typically 1-3 seconds). If the interrupting session requested `interruptSpokenAudio` and the active session is classified as `speech`, the spoken audio is corked instead of merely attenuated.

5. **`navigation` ducks `media`** with a smooth fade. Music volume drops, direction plays, music volume restores. The fade curve should be tuned so the direction is clearly audible without the music cut feeling jarring.

6. **`alarm` ducks or overrides** depending on user preferences. Alarms ignore the mute switch and follow the system's alarm-specific Do Not Disturb rules.

7. **`accessibility` is never interrupted.** Other audio ducks or corks for it. A screen reader announcement always gets through.

8. **`recording` and `communication` own microphone input exclusively by default.** If one session owns the microphone, competing input sessions are denied or terminated rather than mixed accidentally. Explicit multi-input exceptions, if any, should be added later as a separate policy decision.

9. **`ambient` mixes freely** with everything and is the lowest priority. If the system needs to reduce total audio load, ambient sessions are silenced first.

**Critical difference from Android:** These rules are **enforced by the system**, not advisory. When the audio service decides an app should be ducked, PipeWire's graph is modified to apply the duck — the app's audio stream volume is reduced server-side. The app receives an interruption callback so it can update its UI, but even if it ignores the callback, its audio is actually ducked. This prevents the "two apps fighting" problem.

**Critical difference from iOS:** The system allows more simultaneous audio when the app explicitly requests it (`mixWithOthers`). iOS is very aggressive about single-source audio; Expose gives apps the option to coexist when it makes sense (e.g., a white noise app mixed with a podcast).

#### Incoming calls and call providers

Expose should separate **call UX/policy** from **modem control**:

- the **Telephony Service** owns cellular signaling and modem integration, as described in LLP 0019
- the **Call Service** owns incoming-call UI, ringtone activation, lock-screen affordances, answer/decline controls, and transitions into active `communication` sessions

The Telephony Service uses the Call Service for carrier calls. Approved third-party apps with `realtime-communication` special access use that same Call Service through a brokered API.

Rules:

- third-party apps do **not** activate `ringtone` directly
- approved realtime-communication apps may call something like `Calls.reportIncomingCall(...)`
- the Call Service validates the app's grant, presents system-owned incoming-call UI, and activates `ringtone` on the app's behalf
- if the user answers, the Call Service grants the transition into an active `communication` session for that app
- if the app lacks the needed grant, is revoked, or is abusing the affordance, the Call Service can deny incoming-call presentation even if the app can otherwise do foreground VoIP

This keeps modem-specific telephony concerns inside LLP 0019's scope while giving internet-call apps a first-class, system-mediated path for ringing and call UI.

#### Interruption mechanics

The audio service enforces interruption with a small set of concrete actions:

- **Duck**: apply server-side gain reduction in PipeWire.
- **Cork**: stop consuming render frames from the interrupted session until the interruption ends.
- **Reroute**: move the session to a different output device or Bluetooth profile.
- **Terminate**: revoke the session lease and tear down the stream or recorder entirely.

This boundary matters:

- The audio service controls **audibility, routing, and device ownership**.
- The app or SDK controls **transport state** such as decoder position, buffering, playlist advance, and network prefetch.

For ordinary high-level SDK clients, the default `Audio` player and recorder should cooperate with these events automatically:

- a `duck` changes server-side gain only
- a `cork` pauses decoder/capture work and stream fetches associated with that player or recorder
- a `terminate` closes the session and surfaces an error or interruption-ended-without-resume event

For lower-level native clients, the system still enforces silence or mic revocation server-side, but the client must honor the interruption callback to pause decode, capture, buffering, or network activity. The platform should not promise magical reconstruction of arbitrary app state after interruption; automatic resume is an SDK-level convenience, not something PipeWire can infer from PCM streams alone.

### 3. Volume Model

Expose has separate volume levels for:

| Stream | Controlled by | Default behavior |
|--------|---------------|------------------|
| **Media** | Volume buttons (when media is active) | Most common volume the user adjusts |
| **Ring** | Volume buttons (when no media active) | Incoming calls, call alerts |
| **Notification** | Linked to Ring by default (unlinkable in settings) | Message sounds, app notifications |
| **Alarm** | Independent (settings only) | Always audible, cannot be zeroed via volume buttons |
| **Communication** | Independent (during active call, volume buttons adjust this) | In-call volume |
| **System** | Linked to Ring by default | UI sounds, keyboard clicks |
| **Accessibility** | Independent (settings only) | Screen reader, spoken feedback |

The volume button behavior is context-dependent (like iOS): they control whichever stream is currently most relevant. This is more intuitive than Android's approach of controlling ringer volume by default and requiring a tap to switch to media volume.

### 4. Audio Routing

Audio routing — deciding which output device gets which audio — is managed by the audio service, using PipeWire's routing graph under the hood.

**Route priority** (descending):

1. Wired headphones/USB audio (if connected)
2. Active Bluetooth audio device (if connected and selected)
3. Earpiece (for communication sessions only)
4. Speaker

**Route change behavior:** When headphones are disconnected, media pauses (not redirected to speaker). This prevents the "phone blasts music on the train" scenario and matches iOS behavior. Communication audio switches to speaker with a brief on-screen indicator.

**Per-session routing:** A `communication` session defaults to earpiece; a `media` session defaults to speaker. Apps can request specific routes but the system has final say.

**Bluetooth:** The audio service manages Bluetooth profile switching. When a call comes in while listening to music on Bluetooth headphones: switch from A2DP (high quality, one-way) to HFP (lower quality, bidirectional) for the `ringtone`/`communication` transition, then switch back when the call ends. PipeWire + BlueZ handle the codec negotiation; the audio, Call Service, and telephony stack cooperate on the switch based on session changes.

### 5. SDK Surface

The Expo SDK surface for audio should be simple for common cases:

```typescript
import { Audio, Calls } from 'expose-sdk';

// Simple playback — just works, media session by default
const player = await Audio.createPlayer({
  uri: 'song.mp3',
  contentType: 'music',
});
await player.play();

// Activate a foreground navigation session explicitly
const navigationSession = await Audio.activateSession({
  type: 'navigation',
  options: { duckOthers: true, interruptSpokenAudio: true },
});

// Listen for interruptions (to update UI)
Audio.onInterruption((event) => {
  if (event.type === 'began' && event.effect === 'corked') {
    // The default player has already paused transport work for us
    updatePlayButton('paused');
  } else if (event.type === 'ended' && event.mayResume) {
    updatePlayButton('ready');
  }
});

// Low-level clients can opt out of the default transport handling,
// but then must respond to interruption callbacks themselves.

// Recording requires the microphone capability (LLP 0021)
const recorder = await Audio.createRecorder({
  format: 'aac',
  sampleRate: 44100,
});
await recorder.start(); // triggers microphone prompt if not yet granted

// Report an incoming internet call through the system Call Service.
// Approved realtime-communication apps use this instead of activating
// ringtone audio directly.
await Calls.reportIncomingCall({
  providerCallId: 'call-123',
  displayName: 'Alice',
});

await navigationSession.deactivate();
```

Apps do **not** directly activate `notification`, `ringtone`, `alarm`, or `accessibility` sessions through this API surface:

- notification sounds go through the notification service
- incoming-call audio goes through the system Call Service; cellular telephony uses it, and approved VoIP apps report calls into it
- alarms and timers go through the alarm/clock API
- accessibility audio goes through the dedicated accessibility-service role APIs

### 6. Background Audio

Background audio is tied to the lifecycle and capability-broker model from LLP 0017 and LLP 0021. It is **not** a plain manifest bit. Background continuation requires:

1. declaration of the relevant background mode in the signed manifest
2. approval of that mode through the broker's special-access flow
3. an active session lease whose class matches the approved mode
4. a visible system indicator while the mode is in use

Eligible modes:

| Mode | Session classes | Allowed background work | User-visible affordance |
|------|-----------------|-------------------------|-------------------------|
| **`background-audio`** | `media` | decode, buffering, media-control handling, and network fetch directly required to maintain the currently playing item | now-playing controls on lock screen / notification surface |
| **`realtime-communication`** | `communication` | capture, playback, RTP/WebRTC transport, jitter buffers, echo cancellation, and call signaling for the active session | call indicator plus microphone/privacy indicators as needed |
| **`background-navigation`** | `navigation` | route guidance audio, route refresh, and trip-scoped location updates directly tied to the active trip | navigation indicator |
| **`background-recording`** | `recording` | capture, encode, and local file writes for the active recording session | persistent recording indicator |
| **Accessibility service role** | `accessibility` | speech synthesis and role-specific event handling allowed by the approved accessibility service | accessibility role indicator and normal privacy indicators where applicable |

These grants are intentionally narrow. They do **not** authorize arbitrary background compute or arbitrary networking just because audio is active. For example:

- a background media player may fetch the next audio segment for the item now playing, but may not start unrelated sync work
- a background recorder may write captured data locally, but uploading it later still needs a separate background-transfer policy
- a navigation app may request location and route refresh for the active trip, but not run general analytics jobs under the same lease

`background-navigation` is an execution class, not a general location permission. The composition rule is:

- foreground navigation starts with ordinary foreground location access
- when the user explicitly starts an active trip, the broker may mint a narrow **active-trip location lease** tied to that navigation session
- that lease is valid only while the trip is active and only for navigation-related location use
- apps that need passive tracking or location outside an active user-started trip must still request separate background location through LLP 0021's escalation path

The default navigation story should therefore be narrower than full background location. Most turn-by-turn apps should not need broad "track me anytime" authority just to keep speaking directions after the screen turns off.

If the grant is revoked, the indicator conditions are no longer met, or the app stops presenting the active session it was approved for, the audio service terminates the relevant session promptly in line with LLP 0021's revocation model.

### 7. System Sounds

System sounds (keyboard clicks, lock sound, screenshot sound, charging chime) are played through a lightweight system sound API that bypasses the full audio session model. They are:

- Always `ambient` type (mix with everything)
- Respect the mute switch
- Controlled by the System volume stream
- Played with minimal latency (pre-loaded, short PCM samples via PipeWire's low-latency path)

System sounds are distinct from notification, ringtone, and alarm playback. Those audible alerts still flow through the system-owned session classes above so the policy engine can reason about them.

The camera shutter sound is special: in some jurisdictions it is legally required and cannot be muted. The system handles this based on locale, not app code.

## Open Questions

1. **Spatial audio.** Should Expose support head-tracked spatial audio for headphones (like Apple's Spatial Audio)? PipeWire has some spatial audio support. This is a "nice to have" that could differentiate the platform but adds complexity. Probably not for v1.

2. **Multi-device audio.** AirPlay-like casting to speakers, group listening. Important feature but out of scope for initial audio system. Should be designed so the routing layer can support it later.

3. **Low-latency audio for music apps.** Pro audio apps (synthesizers, DAWs, guitar effects) need sub-10ms latency. PipeWire supports this but the policy engine needs to get out of the way for these apps. Should there be a `pro-audio` session type?

4. **Haptic-audio synchronization.** iOS tightly couples haptics and audio for system interactions. Expose should do this too, but it depends on haptic hardware capabilities of target devices. Needs investigation.

5. **What happens to the Android compat layer?** Android apps in the compat container will use Android's AudioFlinger internally. How does that bridge to PipeWire and the Expose audio policy? Probably: the compat container's AudioFlinger outputs to a PipeWire sink, and the compat bridge translates Android audio focus requests into Expose audio session activations.

6. **Ducking fade curves.** The specific volume curves for ducking (how fast, how far, what shape) are a UX detail that will need tuning with real hardware and real users. Should this be configurable per app or system-enforced?
