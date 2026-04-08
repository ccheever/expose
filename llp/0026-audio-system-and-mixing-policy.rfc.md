# LLP 0026: Audio System and Mixing Policy

**Type:** RFC
**Status:** Draft
**Systems:** OS, Runtime, System Services, SDK
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Revised:** 2026-04-08
**Related:** LLP 0002, LLP 0017, LLP 0019, LLP 0021, LLP 0024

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
- **Voice assistant** (queries and spoken responses)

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

**PipeWire mobile maturity and risk mitigation:**

PipeWire is proven on desktop Linux but less battle-tested on phone hardware. PostmarketOS and Phosh provide some mobile validation, but their hardware coverage and user scale are limited compared to what Expose needs. Specific risk areas:

- **Hardware codec and DSP integration.** Phone SoCs (Tensor, Snapdragon) have vendor-specific audio DSP pipelines that may not have upstream PipeWire support. We may need to write or commission ALSA UCM profiles and PipeWire SPA plugins for target devices.
- **Power management.** PipeWire's timer-based scheduling was designed for desktops that are always plugged in. Mobile power budgets are tighter — see Section 9 for the power management strategy.
- **Bluetooth edge cases.** Profile switching under real-world conditions (noisy RF, multiple paired devices, LE Audio fallback) needs thorough testing on target hardware.

Mitigation: the Expose Audio Service is designed as a policy layer *above* PipeWire. If a specific PipeWire subsystem proves inadequate (e.g., Bluetooth codec negotiation on a particular chipset), we can replace that subsystem without redesigning the policy model. The session model, focus rules, and SDK surface are PipeWire-independent by design.

**What Expose adds on top of PipeWire:**

PipeWire handles the plumbing (mixing, routing, device management). The **Expose Audio Service** handles the policy (what should play, what should duck, what should pause). This is analogous to Android's split between AudioFlinger (mixing) and AudioPolicyService (decisions), but using PipeWire instead of a custom mixer.

The audio service drives PipeWire's routing graph through its native protocol to implement Expose's audio policy rules. WirePlumber may be used as the session/device manager for hardware enumeration and default routing, but the Expose policy engine is a separate service that owns focus arbitration, ducking, and interruption. This separation ensures that policy logic is not trapped inside WirePlumber's Lua scripting layer — it can be developed, tested, and debugged independently. If WirePlumber's Lua API proves too unstable or limited for a particular policy need, the audio service can drive PipeWire directly without rearchitecting.

When an app activates an audio session, the audio service adjusts PipeWire's routing graph accordingly — ducking streams, pausing streams, rerouting outputs.

Every active session is represented by a short-lived **session lease** owned by the audio service. Apps declare the families of audio behavior they may request in their manifest, but the service still validates the Binder caller identity, checks any required ordinary capability grant, mode-specific regulated-background eligibility state, or privileged role, and may deny background continuation or privileged session classes even if the manifest declared them.

**Latency targets by session type:**

| Session type | Target latency | Buffer strategy |
|-------------|----------------|-----------------|
| **communication** | < 10 ms round-trip | Smallest stable buffer; PipeWire quantum tuned for real-time |
| **assistant** | < 15 ms (input); < 50 ms (output) | Small buffer for mic capture; slightly relaxed for TTS playback |
| **ambient** (games) | < 20 ms | Small buffer; games need responsive sound effects |
| **navigation** | < 50 ms | Moderate buffer; speech doesn't need sub-frame latency |
| **media** | < 100 ms | Larger buffer acceptable; decode-ahead reduces wakeups |
| **notification** | < 30 ms | Pre-loaded PCM; low latency so alerts feel instant |
| **alarm** | < 50 ms | Moderate; reliability matters more than latency |
| **recording** | < 10 ms | Matches communication; low latency for monitoring |

These targets inform PipeWire quantum and buffer size configuration per session. The audio service may dynamically adjust PipeWire's quantum when the active session mix changes (e.g., switching from media-only to communication reduces the quantum).

### 2. Audio Sessions (the app-facing model)

Expose uses an audio session model inspired by iOS but with improvements drawn from Android's flexibility. Apps do not set a global process-wide flag and hope the system behaves. They ask the audio service to activate a specific session class, the service validates that request, and the returned session lease becomes the object the policy engine reasons about.

#### Session ownership and eligibility

Not every session class is available to every app. Some are ordinary app-facing APIs, some are activated by system services on behalf of apps, and some require a privileged role approved through the capability broker.

#### Session types

| Type | Default policy | Who can activate it | Background continuation | Use case |
|------|----------------|---------------------|-------------------------|----------|
| **ambient** | Mixes with other output. Respects mute switch. | Any app | No | Game sound effects, optional UI sound |
| **media** | Interrupts other `media` and `ambient` unless mixing is explicitly enabled. Ignores mute switch. | Any app | Only while `background-audio` remains eligible under LLP 0021's audio-playback background semantics | Music, podcasts, audiobooks, video |
| **communication** | Interrupts everything except `accessibility`. Ignores mute switch. | Any foreground app with the needed microphone lease. Background continuation and incoming-call affordances are mediated through the system Call Service and the `realtime-communication` mode's VoIP semantics. The mode has a system-owned pre-answer phase (`ringtone`) and an app-owned active-call phase (`communication`). | While an active call/session exists | Phone calls, VoIP, video chat |
| **navigation** | Ducks active media with a speech-tuned fade. Ignores mute switch. | Foreground apps with location access. Background guidance depends on the `background-navigation` mode and the location-tracking semantics in LLP 0021; trip tracking still needs either a trip-scoped location lease or a separate background-location grant. | While active guidance exists | Turn-by-turn directions |
| **assistant** | Ducks active media with a speech-tuned fade for TTS responses. Captures microphone for voice input. Ignores mute switch when explicitly invoked — the user asked for a response, so silencing it would be confusing. | System assistant service only (LLP 0024) | No — assistant is a foreground interaction; wake-word listening is handled separately by the assistant service's always-on pipeline (see below) | Voice assistant queries and spoken responses |
| **recording** | Input is exclusive by default; playback behavior is configurable. | Any app with a microphone recording lease | Only while `background-recording` remains eligible under LLP 0021's long-form recording semantics | Voice memos, audio capture |
| **notification** | Briefly ducks other output. Ignores mute switch. | Notification service only, on behalf of apps allowed to post audible notifications | N/A (transient) | Message alerts, app notifications |
| **ringtone** | Uses Ring stream and system DND/ringer policy. | Call Service only, on behalf of telephony or eligible realtime-communication apps | Only as the system-owned pre-answer phase of `realtime-communication` | Incoming call alert |
| **alarm** | Uses Alarm stream; may duck or override depending on user policy. Ignores mute switch. | Alarm/Clock service only, or approved alarm API on behalf of an app | N/A (transient) | Alarms, timers |
| **accessibility** | Never interrupted; ducks other output. | System accessibility service or approved third-party accessibility role only | While the role is active | Screen reader, spoken feedback |

Changes from iOS's model:

- **`navigation` is a first-class type.** On iOS, navigation audio is just a Playback session with `.duckOthers`. On Expose, it is its own type because the system can make smarter decisions — e.g., briefly lowering music volume for a direction, then restoring it, with a fade curve tuned for speech intelligibility.
- **`assistant` is a first-class type.** On iOS, Siri uses an internal audio session category that isn't part of the public API. On Expose, the assistant (LLP 0024) gets its own session type so the policy engine can handle it distinctly from both `communication` (assistant shouldn't fully interrupt media the way a phone call does) and `navigation` (assistant needs microphone access and has different lifecycle semantics). Assistant sessions duck media and capture the mic, but don't trigger the full call-style interruption flow.
- **`accessibility` is a first-class type.** Accessibility audio (screen readers, spoken descriptions) should never be interrupted by media or games. Giving it its own type lets the system enforce this, but it is gated behind the separate accessibility-service approval flow from LLP 0021 rather than being an arbitrary app-settable flag.
- **`notification`, `ringtone`, and `alarm` are separate from media.** On iOS, notifications use the system sound mechanism, not AVAudioSession. On Expose, they are part of the same policy model so the engine can reason about them uniformly, but they are system-owned session classes rather than direct third-party APIs.

#### Wake-word detection pipeline

The assistant session type covers explicit assistant invocations (button press, gesture). **Wake-word detection** ("Hey Expose" or similar) is a separate always-on pipeline that does not use the audio session model:

- **Hardware.** On supported SoCs (Tensor, Snapdragon), wake-word detection runs on the low-power audio DSP, not the main CPU. The DSP continuously monitors the microphone with a small keyword-spotting model, consuming minimal power (typically < 5 mW). The main CPU is not woken until a keyword match is detected.
- **User opt-in required.** Wake-word detection is off by default. The user must explicitly enable it through a dedicated system-owned assistant/privacy flow. This does **not** grant a general microphone permission to apps. It enables a system-owned low-power wake-word entitlement for the assistant service only, as defined by LLP 0024 and LLP 0021. Third-party apps and third-party assistants do not inherit this pathway by default.
- **Privacy indicator.** While wake-word detection is enabled, the system shows a persistent wake-word indicator in the assistant/privacy surfaces. The status-bar microphone indicator remains reserved for active OS-visible audio capture after the wake-word has fired and a normal `assistant` session begins. If the user disables wake-word detection, the DSP pipeline is torn down and the persistent indicator disappears.
- **Transition to session.** When the DSP detects a keyword match, it wakes the main CPU and the assistant service activates a normal `assistant` audio session for the interaction. From that point on, the standard session rules apply — the mic privacy indicator appears in the status bar, media is ducked, etc.
- **Full specification.** The wake-word pipeline, including DSP model updates, on-device vs. cloud recognition, and the privacy/capability model for always-on listening, is primarily owned by LLP 0024 and LLP 0021. This RFC defines only the audio boundary: wake-word detection feeds into the assistant session type but is not itself an audio session.

#### Session options (modifiers)

In addition to the type, an app can set options on its audio session:

- **`mixWithOthers`**: Override the default interruption behavior and allow mixing where that session class permits it. A media player could set this to allow two media apps to coexist if the user intentionally chose that.
- **`duckOthers`**: Instead of fully interrupting, reduce others' volume. Applied automatically for `notification`, `navigation`, `assistant`, and `accessibility` policy, but some ordinary app-facing types can request it as well.
- **`interruptSpokenAudio`**: When this session interrupts others, escalate spoken-word audio (podcasts, audiobooks, TTS) from simple attenuation to a temporary cork, since ducked speech is unintelligible. This option belongs to the **interrupting** session, not the interrupted one.
- **`contentType`**: Classify the session's primary output as `speech`, `music`, `mixed`, or `sonification`. This is advisory metadata for policy decisions such as `interruptSpokenAudio`; it tells the system which sessions count as spoken content when another session asks to interrupt spoken audio specifically.
- **`allowBluetooth`**: Allow routing to Bluetooth audio devices (relevant for communication sessions where Bluetooth headsets have a different codec path).
- **`allowBluetoothA2DP`**: Allow high-quality Bluetooth audio (vs. the HFP/SCO profile used for calls).

System-reserved types do not expose this knob surface directly to third-party apps. Apps reach those behaviors through higher-level APIs such as notifications, alarms, call APIs, or accessibility-role APIs.

Ownership rule:

- the **interrupting** session chooses whether it wants `interruptSpokenAudio`
- the **interrupted** session declares whether its content should be treated as `speech`

#### Focus arbitration rules

When a session is activated, the Expose Audio Service applies these rules. Only the audio service, Call Service, notification service, alarm service, assistant service, and approved accessibility services can activate the reserved classes listed above.

1. **`communication` interrupts everything** except `accessibility`. Phone calls and VoIP take priority. If a `media` session is active, it is corked at the audio-service layer rather than merely ducked; cooperating players typically map that to a visible paused state.

2. **`ringtone` uses the Ring stream and incoming-call policy.** While a call is ringing, active media is ducked or corked according to route and user setting. Active `assistant` sessions are corked immediately — a ringing phone takes priority over an in-progress assistant response. When the call is answered, the system Call Service transitions that session from `ringtone` to `communication`.

3. **`media` interrupts `ambient`** and other `media` sessions (unless `mixWithOthers` is set on the relevant sessions). This matches user expectation: opening Spotify pauses the podcast app.

4. **`notification` ducks active audio** briefly (typically 1-3 seconds). If the interrupting session requested `interruptSpokenAudio` and the active session is classified as `speech`, the spoken audio is corked instead of merely attenuated.

5. **`navigation` ducks `media`** with a smooth fade. Music volume drops, direction plays, music volume restores. The fade curve should be tuned so the direction is clearly audible without the music cut feeling jarring.

6. **`assistant` ducks `media` and `ambient`** with a speech-tuned fade, similar to `navigation`. When the assistant activates its microphone for voice capture, active `media` is ducked further (or corked if the content is speech) to improve recognition accuracy. Assistant sessions do not interrupt `communication` — if a call is active, the assistant falls back to text-only interaction. Assistant sessions do not interrupt `accessibility`. **Microphone conflict:** assistant voice capture is explicitly lower priority than `communication` and `recording`. If either of those sessions already owns the mic, the assistant does not steal it and instead falls back to text-only input (keyboard, on-screen). If the assistant is already capturing and a `communication` or `recording` session starts afterward, the assistant immediately relinquishes the mic, terminates active voice capture, and either continues in text-only mode or dismisses the voice interaction if text fallback is not viable. This preserves the exclusive-mic guarantee from rule 9 and avoids silently interrupting calls or recordings.

7. **`alarm` ducks or overrides** depending on user preferences. Alarms ignore the mute switch and follow the system's alarm-specific Do Not Disturb rules.

8. **`accessibility` is never interrupted.** Other audio ducks or corks for it. A screen reader announcement always gets through.

9. **`recording` and `communication` own microphone input exclusively by default.** If one session owns the microphone, competing input sessions are denied or terminated rather than mixed accidentally. `assistant` voice capture is a special lower-priority case: it may use the mic only when no `recording` or `communication` session currently owns it, and it must yield immediately if one of those sessions activates later. Explicit multi-input exceptions, if any, should be added later as a separate policy decision. When a `recording` or `communication` session activates the microphone, the system displays a persistent privacy indicator (microphone dot/pill in the status bar) so the user always knows when audio capture is active. This indicator is system-enforced and cannot be suppressed by apps.

10. **`ambient` mixes freely** with everything and is the lowest priority. If the system needs to reduce total audio load, ambient sessions are silenced first.

#### Ducking gain levels

The focus rules above specify *when* ducking occurs. The following are the default gain reduction levels, applied server-side in PipeWire:

| Scenario | Gain reduction | Rationale |
|----------|---------------|-----------|
| `notification` ducking `media` (music) | -12 dB | Brief; music should be noticeably quieter but still present |
| `notification` ducking `media` (speech) | cork (pause) | Ducked speech is unintelligible — better to pause |
| `navigation` ducking `media` | -14 dB | Direction must be clearly audible over music |
| `assistant` ducking `media` | -14 dB | Same rationale as navigation |
| `assistant` mic-active ducking `media` (speech) | cork (pause) | Ducked speech interferes with voice recognition |
| `accessibility` ducking other audio | -16 dB | Screen reader must be fully intelligible in all conditions |
| `ringtone` ducking `media` | -18 dB or cork | Depends on user setting and route; headphone route favors ducking, speaker route favors corking |

These values are starting points that will need tuning with real hardware and users. The audio service applies them as PipeWire node gain adjustments. The fade time for applying and removing the duck is a separate parameter (see Open Question 5).

**Critical difference from Android:** These rules are **enforced by the system**, not advisory. When the audio service decides an app should be ducked, PipeWire's graph is modified to apply the duck — the app's audio stream volume is reduced server-side. The app receives an interruption callback so it can update its UI, but even if it ignores the callback, its audio is actually ducked. This prevents the "two apps fighting" problem.

**Critical difference from iOS:** The system allows more simultaneous audio when the app explicitly requests it (`mixWithOthers`). iOS is very aggressive about single-source audio; Expose gives apps the option to coexist when it makes sense (e.g., a white noise app mixed with a podcast).

#### Incoming calls and call providers

Expose should separate **call UX/policy** from **modem control**:

- the **Telephony Service** owns cellular signaling and modem integration, as described in LLP 0019
- the **Call Service** owns incoming-call UI, ringtone activation, lock-screen affordances, answer/decline controls, and transitions into active `communication` sessions

The Telephony Service uses the Call Service for carrier calls. Eligible third-party apps whose `realtime-communication` background mode remains available under LLP 0021's VoIP semantics use that same Call Service through a brokered API.

Rules:

- third-party apps do **not** activate `ringtone` directly
- eligible realtime-communication apps may call something like `Calls.reportIncomingCall(...)`
- the Call Service validates the app's declaration, account/configuration state, notification/call eligibility, and other mode-specific conditions, then presents system-owned incoming-call UI and activates `ringtone` on the app's behalf
- if the user answers, the Call Service permits the transition into an active `communication` session for that app
- if the app no longer satisfies the relevant eligibility conditions, has been disabled for calling, or is abusing the affordance, the Call Service can deny incoming-call presentation even if the app can otherwise do foreground VoIP

This is intentionally a **two-phase** model under the single `realtime-communication` background-mode family:

- **pre-answer phase:** the system owns wake, incoming-call UI, and any transient `ringtone` playback
- **post-answer phase:** the app owns the active `communication` session and its ongoing media transport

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

#### Session lease lifecycle

A **session lease** is created when an app (or system service) successfully activates a session via the audio service. The lease is the object the policy engine tracks and reasons about.

**Creation.** The audio service validates the caller's identity, checks manifest declarations, any required ordinary capability grants, and any relevant mode-specific eligibility conditions, and if approved, returns a lease handle to the caller. The lease is immediately visible to the policy engine and triggers any necessary focus arbitration (ducking, corking, or interrupting other sessions).

**Duration.** A lease remains active as long as the owning caller (app or system service) holds it and the conditions for the session class remain met. There is no fixed timeout for foreground sessions. Background sessions are subject to the background-mode rules in Section 6 — if the conditions for background continuation are no longer met (e.g., a required permission or role is revoked, mode-specific eligibility ceases, or the session has been idle with no audio output for a configurable period), the lease is terminated.

**Idle timeout.** For background sessions, the audio service enforces an idle timeout (default: 60 seconds of silence). If a background `media` session produces no audio frames for 60 seconds, the lease is terminated and the app's background-audio mode ends. This prevents apps from holding a background lease indefinitely without actually playing audio. The 60-second window is long enough to accommodate short real-world gaps such as buffering over a slow connection or advancing to the next queued item. The idle timeout does not apply to `communication` sessions (a call may have long silences) or `recording` sessions (paused recordings are a valid state, though see the background recording limits below).

The SDK's default media player may request a **bounded transition grace** during intentional queue gaps, but this is not an unbounded keepalive:

- transition grace is only available to background `media` sessions with an active playback queue and a concrete next item already selected
- each grace window lasts at most 30 seconds
- no more than two consecutive grace windows may be granted without new audio frames being emitted
- the audio service extends grace only while it observes concrete forward progress such as buffer fill, file reads, or network fetch progress for the queued next item; a naked client keepalive ping is not sufficient
- user-paused playback does not qualify for transition grace

If those conditions are not met, the lease expires even if the client asks to keep it alive. The service, not the app, is the authority on whether background playback is still meaningfully active.

**Crash cleanup.** When the audio service detects that a client process has died (via Binder death notification or PipeWire stream disconnect), all leases owned by that process are terminated immediately. PipeWire streams are torn down, and any focus state changes caused by those leases are unwound — e.g., if the crashed app was ducking a media player, the media player's volume is restored.

**Explicit release.** The owning caller releases a lease through its session control surface. For apps, this is `session.deactivate()`. System services release their own leases through the corresponding internal service API. In all cases, the audio service tears down the PipeWire streams and unwinds focus state.

**Revocation.** The audio service or capability broker can revoke a lease at any time (e.g., if an ordinary capability grant or privileged role is revoked, if background-mode eligibility ceases, if the app violates policy, or if a higher-priority session needs exclusive access). The app receives a termination callback but the lease is already invalidated server-side — the app cannot prevent revocation.

**Background recording limits.** Although recording sessions are exempt from the idle timeout (paused recordings are a valid state), background recordings are subject to a maximum continuous duration (default: 8 hours). After this limit, the audio service shows a notification asking the user to confirm continuation. If the user does not respond within 60 seconds, the recording session is terminated. This prevents an app from holding a background mic lease indefinitely — a realistic recording session (meeting, lecture, sleep study) fits within 8 hours, and the re-confirmation is minimally intrusive for legitimate long-form recording.

#### Multiple sessions per app

An app may hold multiple audio sessions simultaneously when the use cases are genuinely distinct. Examples:

- A navigation app with a built-in music player might hold a `navigation` session for directions and a `media` session for music.
- A game might hold an `ambient` session for sound effects and a `media` session for its soundtrack.

Rules:

- Each session is evaluated independently by the policy engine. If a navigation app's `media` session is interrupted by another app's `media` session, its `navigation` session is unaffected.
- An app cannot hold two sessions of the same type simultaneously (e.g., two `media` sessions). Activating a second session of the same type replaces the first.
- The audio service enforces a per-app session limit (initially 3) to prevent resource abuse. System services are exempt.
- When an app holds multiple sessions, interruption callbacks identify which session was affected.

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

#### Volume button priority

The volume buttons control whichever stream is currently most relevant, determined by this priority algorithm:

1. **Active `communication` session** → buttons control Communication volume.
2. **Active `alarm` sounding** → buttons control Alarm volume (but alarm volume cannot be reduced to zero via buttons).
3. **Active `media` or `assistant` session producing audio** → buttons control Media volume.
4. **Active `navigation` session producing audio** → buttons control Media volume (navigation volume is derived from Media; the user adjusts one slider). This is a deliberate simplification: most users find a single slider easier than managing separate navigation and media volumes. If user testing reveals demand for independent navigation volume, it can be added as an opt-in setting without changing the default behavior or the button priority algorithm.
5. **Ringer is sounding** → buttons control Ring volume.
6. **Nothing active** → buttons control Ring volume (the default idle behavior).

If multiple conditions are true (e.g., a call is active and an alarm fires), the highest-priority match wins. The status bar or volume HUD briefly shows which stream is being adjusted so the user is never confused.

#### Headphone volume limiting

Some jurisdictions (EU, parts of Asia) require volume limiting for sustained headphone listening. Expose enforces this:

- When headphone output exceeds the jurisdiction's reference level (e.g., 85 dBA for EU), the system shows a warning and requires explicit user confirmation to continue at that volume.
- After a configurable cumulative listening duration at high volume (default: 20 hours, per EN 50332-3 / IEC 62368-1 Annex E guidance), the system resets headphone volume to the safe level and shows the warning again.
- This is implemented in the audio service, not in apps — apps cannot bypass it.
- The limits apply to wired and Bluetooth headphones. Speaker output is exempt.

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

// Multiple sessions — a navigation app with a built-in music player
const navSession = await Audio.activateSession({
  type: 'navigation',
  options: { duckOthers: true, interruptSpokenAudio: true },
});
const musicPlayer = await Audio.createPlayer({
  uri: 'playlist.mp3',
  contentType: 'music',
});
await musicPlayer.play(); // holds a separate media session

// Each session gets independent interruption callbacks
Audio.onInterruption((event) => {
  // event.sessionType tells you which session was affected
  if (event.sessionType === 'media' && event.type === 'began') {
    updateMusicUI('paused');
  }
  // navigation session is unaffected by media interruptions
});
```

Apps do **not** directly activate `notification`, `ringtone`, `alarm`, `assistant`, or `accessibility` sessions through this API surface:

- notification sounds go through the notification service
- incoming-call audio goes through the system Call Service; cellular telephony uses it, and approved VoIP apps report calls into it
- alarms and timers go through the alarm/clock API
- assistant audio goes through the system assistant service (LLP 0024)
- accessibility audio goes through the dedicated accessibility-service role APIs

### 6. Background Continuation

Background continuation is tied to the lifecycle and capability-broker model from LLP 0017 and LLP 0021. It is **not** a plain manifest bit. For sessions that continue via a regulated background mode, continuation requires:

1. declaration of the relevant background mode in the signed manifest
2. satisfaction of the mode-specific eligibility rules for that background-mode family in LLP 0021
3. an active session lease whose class matches one of the session classes permitted for that mode, or a system-owned transient session that the mode is explicitly allowed to activate on the app's behalf
4. a visible system indicator while the mode is in use

The names used in this RFC are subsystem-facing mode names that map onto LLP 0021's broader regulated background-mode families:

- `background-audio` maps to LLP 0021's **audio playback** family
- `realtime-communication` maps to LLP 0021's **VoIP wake and incoming-call handling** family
- `background-navigation` maps to LLP 0021's **location tracking** family, narrowed here to active-trip guidance
- `background-recording` maps to LLP 0021's **background recording / long-form microphone capture** family

Most modes map cleanly to a single session class, but they do not have to. `realtime-communication` is the explicit exception in this RFC: it may surface as a system-owned `ringtone` session during the pre-answer wake/ringing phase and as an app-owned `communication` session after answer.

Eligible modes:

| Mode | Session classes | Allowed background work | User-visible affordance |
|------|-----------------|-------------------------|-------------------------|
| **`background-audio`** | `media` | decode, buffering, media-control handling, and network fetch directly required to maintain the currently playing item | now-playing controls on lock screen / notification surface |
| **`realtime-communication`** | system-owned `ringtone` during incoming-call wake/ringing, then app-owned `communication` once answered | pre-answer wake handling, incoming-call signaling, system-owned ringing/UI, then capture, playback, RTP/WebRTC transport, jitter buffers, echo cancellation, and call signaling for the active session | call indicator plus microphone/privacy indicators as needed |
| **`background-navigation`** | `navigation` | route guidance audio, route refresh, and trip-scoped location updates directly tied to the active trip | navigation indicator |
| **`background-recording`** | `recording` | capture, encode, and local file writes for the active recording session | persistent recording indicator |

These modes are intentionally narrow. They do **not** authorize arbitrary background compute or arbitrary networking just because audio is active. For example:

- a background media player may fetch the next audio segment for the item now playing, but may not start unrelated sync work
- a background recorder may write captured data locally, but uploading it later still needs a separate background-transfer policy
- a navigation app may request location and route refresh for the active trip, but not run general analytics jobs under the same lease

`accessibility` is intentionally **not** listed as a regulated background mode. Accessibility continuity comes from the separately approved accessibility-service role defined in LLP 0021, not from the regulated background-mode family above. The service may continue speaking or handling accessibility events while the role is active, and it still shows its role indicator plus normal privacy indicators where applicable.

`background-navigation` is an execution class, not a general location permission. The composition rule is:

- foreground navigation starts with ordinary foreground location access
- when the user explicitly starts an active trip, the broker may mint a narrow **active-trip location lease** tied to that navigation session
- that lease is valid only while the trip is active and only for navigation-related location use
- apps that need passive tracking or location outside an active user-started trip must still request separate background location through LLP 0021's escalation path

The default navigation story should therefore be narrower than full background location. Most turn-by-turn apps should not need broad "track me anytime" authority just to keep speaking directions after the screen turns off.

If a required permission or role is revoked, the mode-specific eligibility conditions are no longer met, the indicator conditions are no longer met, or the app stops presenting the active session it was allowed to continue, the audio service terminates the relevant session promptly in line with LLP 0021's revocation model.

### 7. System Sounds and Notification Customization

System sounds (keyboard clicks, lock sound, screenshot sound, charging chime) are played through a lightweight system sound API that bypasses the full audio session model. They are:

- Always `ambient` type (mix with everything)
- Respect the mute switch
- Controlled by the System volume stream
- Played with minimal latency (pre-loaded, short PCM samples via PipeWire's low-latency path)

System sounds are distinct from notification, ringtone, and alarm playback. Those audible alerts still flow through the system-owned session classes above so the policy engine can reason about them.

The camera shutter sound is special: in some jurisdictions it is legally required and cannot be muted. The system handles this based on locale, not app code.

#### Notification sounds

Users expect to customize notification sounds per-app and per-contact. The notification service manages this:

- **System default sounds** ship as part of the OS and are pre-loaded into a sound pool for low-latency playback.
- **Per-app sounds.** Apps can bundle custom notification sounds in their package. The notification service loads these lazily and caches them. Custom sounds must be short (≤ 5 seconds) and in a supported format (WAV, OGG, AAC). The notification service rejects sounds that exceed the limit.
- **Per-contact sounds.** The contacts system stores a sound preference per contact. When a notification arrives from a recognized contact, the notification service uses the contact's preferred sound if set, falling back to the app's sound, then the system default.
- **Sound assets.** Custom sounds are referenced by a URI in the notification payload. The notification service resolves the URI, validates the asset, and plays it through a transient `notification` session. Apps cannot play arbitrary audio through the notification path — the service controls the audio.

### 8. Do Not Disturb Integration

Do Not Disturb (DND) interacts with the audio session model at the policy level. When DND is active, the audio service modifies its focus arbitration based on the DND mode:

| DND Mode | Behavior |
|----------|----------|
| **Off** | All session types behave normally. |
| **Priority only** | `notification` sessions are suppressed unless the notification is from a starred contact or priority app. `ringtone` sessions are suppressed unless the caller is in the allowed-callers list. `alarm`, `media`, `communication`, `navigation`, `assistant`, and `accessibility` are unaffected. |
| **Alarms only** | `notification` and `ringtone` are fully suppressed (no audio, no vibration). `alarm` plays normally. `media`, `communication`, `navigation`, `assistant`, and `accessibility` are unaffected. Active media keeps playing — DND silences incoming alerts, not ongoing playback. |
| **Total silence** | `notification`, `ringtone`, and `alarm` are all suppressed, including vibration. `media`, `communication`, `navigation`, `assistant`, and `accessibility` are unaffected. Users must explicitly enable this mode and are warned that alarms will neither sound nor vibrate. |

**Scheduled DND.** DND can be scheduled (e.g., 10 PM to 7 AM) or triggered automatically (e.g., during calendar events marked "busy"). The audio service checks DND state before activating any `notification`, `ringtone`, or `alarm` session.

**Repeat callers.** As on iOS, if the same caller calls twice within 3 minutes, the second call breaks through Priority-only DND. This is a safety feature — persistent calls often indicate an emergency.

**Per-app overrides.** Specific apps can be marked as "allowed during DND" in settings, but this applies only to **Priority only** mode. Their notifications may break through that mode even when they are not from a starred contact. These overrides do **not** bypass **Alarms only** or **Total silence**. This is distinct from the notification priority system — the override affects the *audio* policy for eligible notifications, not just their visibility.

**Interaction with session types:**

- `communication` is never suppressed by DND. If you answer a call, you hear it. DND controls whether the *incoming ring* is audible, not whether the call audio works once connected.
- `navigation` is never suppressed. Turn-by-turn directions continue during DND — silencing them would be a safety issue.
- `assistant` is never suppressed. The user explicitly invoked the assistant; silencing the response would be confusing.
- `accessibility` is never suppressed.

#### Vibration policy

Vibration is closely tied to audio policy and is managed by the audio service alongside sound:

- **Notifications.** When DND suppresses a notification's audio, vibration is also suppressed. In normal mode, notifications vibrate according to the user's ringer/vibrate setting (vibrate-on-ring, vibrate-on-silent, or never).
- **Ringtone.** Vibration follows the system ringer mode: ring + vibrate, vibrate only, or silent. The Call Service controls ringtone vibration patterns; apps cannot set custom vibration for incoming calls.
- **Alarms.** Outside of Total Silence, alarms follow the user's alarm-vibration setting and normally vibrate when they sound. In **Total Silence**, alarm vibration is also suppressed so the mode remains literal: no audible or haptic interruption from alarms. Because this is easy to misuse, enabling Total Silence requires an explicit warning that alarms will neither sound nor vibrate.
- **App-initiated haptics.** General haptic feedback (UI interactions, game effects) is handled by the haptic/vibration API separately from the audio session model. The audio service does not control app haptics — those follow their own mute/DND rules (typically: disabled when the system is in silent mode, unless the app has an explicit user setting).

The full haptic feedback system (patterns, intensities, synchronization with audio) may warrant its own LLP as it depends on target device hardware capabilities.

### 9. Power Management

Audio is one of the largest battery consumers on a phone. The audio system must balance latency against power draw, especially for background audio.

#### Buffer sizing strategy

PipeWire's quantum (processing period) directly affects CPU wakeup frequency and thus power consumption. Smaller quanta mean lower latency but more wakeups; larger quanta mean higher latency but fewer wakeups.

The audio service dynamically adjusts PipeWire's quantum based on the active session mix:

| Active sessions | Quantum | Approx. wakeups/sec | Rationale |
|----------------|---------|---------------------|-----------|
| `communication` or `recording` present | 64–128 samples (1.3–2.7 ms at 48 kHz) | 375–750 | Real-time latency required |
| `ambient` (game audio) only | 128–256 samples | 188–375 | Low latency for responsive effects |
| `media` foreground | 256–512 samples | 94–188 | Good balance of responsiveness and power |
| `media` background only | 1024–2048 samples | 23–47 | Maximize battery life; latency doesn't matter when screen is off |
| No active audio | PipeWire suspends | 0 | Full idle; hardware clock can gate off |

When multiple session types coexist, the quantum is set to the most demanding (smallest) value. When the demanding session ends, the quantum relaxes to the next appropriate level.

#### Background audio power budget

Background media playback (screen off, music playing) is one of the most common phone audio scenarios and the most power-sensitive. The strategy:

- **Large buffers.** Background media uses 1024–2048 sample quanta, reducing CPU wakeups to ~25–50/second.
- **Decoder batching.** The SDK's default media player decodes several seconds of audio ahead and fills a ring buffer. The CPU can sleep between decode batches.
- **Network batching.** For streaming media, the HTTP client fetches data in large chunks (e.g., 30 seconds ahead) rather than continuous small requests, allowing the radio to return to idle between fetches.
- **Codec offload.** On devices with hardware audio codec support (common on Qualcomm and Tensor SoCs), the audio service can route background media decode to the DSP, allowing the main CPU to sleep entirely during playback. This is device-specific and requires per-SoC integration work.

#### Idle suspension

When no audio sessions are active, PipeWire should be fully suspended — no periodic processing, no timer wakeups. The audio service monitors session state and tells PipeWire to suspend/resume as needed. This ensures that a phone sitting idle on a desk draws zero power for audio.

### 10. Android Audio Compatibility

Android apps running in the compatibility container (LLP 0002) need audio that works correctly and integrates with Expose's audio policy.

#### Architecture

```
┌──────────────────────────────────┐
│      Android App (in compat)     │
│   AudioTrack / MediaPlayer /     │
│   Oboe / AAudio                  │
├──────────────────────────────────┤
│   Compat AudioFlinger shim       │  ← Translates AudioFlinger calls
│   (inside the container)         │    to PipeWire client protocol
├──────────────────────────────────┤
│   Compat AudioPolicy bridge      │  ← Translates AudioFocus requests
│   (inside the container)         │    into Expose audio session activations
├──────────────────────────────────┤
│   PipeWire (host)                │  ← Receives streams like any other client
├──────────────────────────────────┤
│   Expose Audio Service (host)    │  ← Enforces policy uniformly
└──────────────────────────────────┘
```

#### Audio output

The compat container replaces Android's AudioFlinger with a shim that outputs to PipeWire instead of ALSA directly. From PipeWire's perspective, the compat container is just another client producing PCM streams. The shim must:

- Translate Android's `AudioAttributes` (usage, content type) into PipeWire stream properties so the Expose audio service can classify them correctly.
- Support the sample rates, channel layouts, and formats that Android apps expect (44.1 kHz, 48 kHz, mono, stereo, 5.1). PipeWire handles sample rate conversion natively.
- Maintain reasonable latency. The extra hop through the shim adds some overhead; the target is ≤ 5 ms additional latency on top of the base PipeWire latency for the session type.

#### Audio focus bridging

Android's audio focus model must map to Expose's session model:

| Android AudioAttributes usage | Expose session type |
|-------------------------------|---------------------|
| `USAGE_MEDIA` | `media` |
| `USAGE_GAME` | `ambient` (matches native Expose game behavior — games mix freely rather than interrupting media) |
| `USAGE_VOICE_COMMUNICATION` | `communication` (the post-answer active-call phase of `realtime-communication`) |
| `USAGE_NOTIFICATION_RINGTONE` | `ringtone` via the Call Service bridge; compat apps do not activate this session directly |
| `USAGE_NOTIFICATION` | `notification` (via notification service bridge) |
| `USAGE_ALARM` | `alarm` (via alarm service bridge) |
| `USAGE_ASSISTANCE_NAVIGATION_GUIDANCE` | `navigation` |
| `USAGE_ASSISTANCE_ACCESSIBILITY` | `accessibility` (only if the app holds an accessibility role) |
| `USAGE_ASSISTANCE_SONIFICATION`, `USAGE_UNKNOWN` | `ambient` |

The AudioPolicy bridge intercepts Android `AudioFocusRequest` calls and translates them:

- `AUDIOFOCUS_GAIN` → activate the corresponding Expose session type
- `AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK` → activate with `duckOthers` option
- `AUDIOFOCUS_LOSS` callback → generated when the Expose audio service ducks or corks the compat app's session

This means Android apps in the compat container are subject to Expose's enforced policy, not Android's advisory focus model. A badly-behaved Android app that ignores focus loss will still be ducked or corked server-side — the same guarantee Expose provides for native apps.

#### Incoming-call bridging

Compat Android apps do not receive direct access to reserved `ringtone` sessions. Instead, Android incoming-call reporting is bridged into the same Call Service path native Expose apps use.

- an Android Telecom / `ConnectionService` style incoming-call report is translated into the compat equivalent of `Calls.reportIncomingCall(...)`
- the Call Service validates the app's `realtime-communication` eligibility and other call-provider requirements before presenting system UI
- during the pre-answer phase, the Call Service owns wake, lock-screen affordances, and any transient `ringtone` playback on the compat app's behalf
- if the user answers, the compat app then activates `communication` for the active-call phase
- if the app is not eligible, the bridge rejects the incoming-call request rather than allowing direct ringtone playback

#### Audio input

Microphone access from compat Android apps goes through the same capability system as native apps. The compat bridge maps Android's `RECORD_AUDIO` permission check to Expose's microphone capability check (LLP 0021). If the app has been granted microphone access, the shim provides a PipeWire capture stream; if not, the recording call fails with a permission error that maps to Android's `SecurityException`.

#### Volume mapping

When an Android app calls `AudioManager.setStreamVolume()` or `AudioManager.adjustStreamVolume()`, the compat bridge maps Android's stream types to Expose's volume model:

| Android stream | Expose volume stream |
|---------------|---------------------|
| `STREAM_MUSIC` | Media |
| `STREAM_RING` | Ring |
| `STREAM_NOTIFICATION` | Notification |
| `STREAM_ALARM` | Alarm |
| `STREAM_VOICE_CALL` | Communication |
| `STREAM_SYSTEM` | System |

Volume changes from compat apps affect the same system-wide volume as native apps — there is no per-container volume isolation. This matches user expectation: if a compat app lowers media volume, native apps hear the same change.

#### Limitations

- **Multi-route audio** is unlikely to work for compat Android apps. Android's `USAGE_MEDIA` doesn't have an equivalent of PipeWire's multi-sink routing. Apps that require simultaneous output to multiple devices should be ported to native Expose.
- **Low-latency audio (Oboe/AAudio).** The compat shim adds latency. Android apps targeting sub-10ms latency (e.g., music production apps) will not achieve it through the compat layer and should be ported.
- **Bluetooth codec preferences.** Android apps that use private APIs to select Bluetooth codecs will not have those APIs available. Bluetooth codec selection is system-controlled on Expose.

## Open Questions

1. **Spatial audio.** Should Expose support head-tracked spatial audio for headphones (like Apple's Spatial Audio)? PipeWire has some spatial audio support. This is a "nice to have" that could differentiate the platform but adds complexity. Probably not for v1.

2. **Multi-device audio.** AirPlay-like casting to speakers, group listening. Important feature but out of scope for initial audio system. Should be designed so the routing layer can support it later.

3. **Low-latency audio for music apps.** Pro audio apps (synthesizers, DAWs, guitar effects) need sub-10ms latency. PipeWire supports this but the policy engine needs to get out of the way for these apps. Should there be a `pro-audio` session type?

4. **Haptic-audio synchronization.** iOS tightly couples haptics and audio for system interactions. Expose should do this too, but it depends on haptic hardware capabilities of target devices. Needs investigation.

5. **Ducking fade curves.** The specific volume curves for ducking (how fast, how far, what shape) are a UX detail that will need tuning with real hardware and real users. Should this be configurable per app or system-enforced?

6. **Audio effects and equalization.** Users expect at least a basic system-wide equalizer. PipeWire's graph model naturally supports inserting filter nodes into the routing graph, so a system EQ is architecturally straightforward. Questions: Should there be a per-app EQ in addition to the system-wide one? Should apps be able to insert their own PipeWire filter nodes, or is that a security/stability risk? Should loudness normalization (ReplayGain, EBU R128) be a system feature? This is likely a v2 feature but the routing graph should be designed to accommodate it.
