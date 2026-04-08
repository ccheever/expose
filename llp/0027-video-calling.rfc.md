# LLP 0027: Video Calling

**Type:** RFC
**Status:** Draft
**Systems:** Communication, System Services, SDK, Connectivity
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Revised:** 2026-04-08
**Related:** LLP 0019, LLP 0022, LLP 0026

## Summary

Expose should ship a first-party video calling app — **Expose Call** — that covers FaceTime's feature set as an open, standards-based alternative. The app is a system app with deep OS integration, but the underlying calling infrastructure is exposed through a brokered system call API so approved third-party apps can initiate and receive calls too.

The transport layer is **WebRTC** with Expose-hosted TURN/STUN infrastructure and an optional SFU for group calls. Calls between Expose devices use the Expo account identity system for discovery plus an Expo-hosted signaling/rendezvous service for setup and device reachability. Calls to non-Expose users work via shareable links (browser WebRTC, no app install required).

## Motivation

FaceTime is consistently cited as a top reason people stay on iPhone. It works, it's simple, and it's deeply integrated — you tap a contact and you're in a call. The Android ecosystem has no equivalent. Google Duo was rebranded into Meet, which is a conference tool, not a personal calling app. WhatsApp and Telegram fill the gap but are third-party apps without system integration.

Expose has an opportunity to ship what Android never has: a FaceTime-quality calling experience that's open.

Key advantages we have:

- **Expo accounts as identity.** No phone number required for Expose-to-Expose calls (though phone numbers work too).
- **Compositor integration.** Picture-in-picture, call UI overlays, and incoming call screens can be system-level, not hacks.
- **Audio system integration.** LLP 0026 already defines the `communication` audio session class with proper focus, routing, and interruption behavior.
- **Cross-device continuity.** LLP 0022's continuity daemon gives us a strong substrate for same-user call handoff between phone and desktop, though call setup between different users still needs its own signaling path.
- **Open to the web.** Anyone with a browser can join a call via a link. No app install, no account, no platform lock-in.

## Design

### Feature set

Expose Call should ship with parity to FaceTime's 2026 feature set:

#### Core calling

| Feature | Description |
|---------|-------------|
| **1:1 video** | Full-screen video call between two people. Front/back camera switching. |
| **1:1 audio** | Audio-only call. Lower bandwidth, works on poor connections. |
| **Group video** | Up to 32 participants. Speaker-focused layout with grid option. |
| **Group audio** | Audio-only group call. Same participant limit. |
| **Call links** | Shareable URL that anyone can use to join (browser WebRTC). No account needed for guests. |
| **Scheduled calls** | Create a call link with a title and time. Integrates with calendar. |

#### In-call features

| Feature | Description |
|---------|-------------|
| **Screen sharing** | Share your screen or a specific app window to the call. |
| **Portrait mode** | Background blur using depth data or ML segmentation. |
| **Reactions** | Hand gestures or tap-triggered 3D effects (hearts, thumbs up, confetti, etc.). |
| **Live captions** | Real-time speech-to-text displayed as captions. Classified `local only` under LLP 0025 because live call audio is latency-sensitive and privacy-sensitive. |
| **Spatial audio** | In group calls, voices are positioned in the stereo field based on participant grid position. |
| **Low-light enhancement** | ML-based brightness/noise correction for dark environments. |
| **Mute/unmute** | Microphone toggle with visual indicator to all participants. |
| **Camera on/off** | Video toggle. Shows avatar or initials when camera is off. |

#### System integration

| Feature | Description |
|---------|-------------|
| **Incoming call UI** | System-level full-screen or banner notification (like phone calls). Uses the system call screen, not an app notification. |
| **Picture-in-picture** | Leaving the app during a call shows a floating PiP window via compositor. |
| **Call handoff** | Move an active call between the same user's Expose phone and desktop companion (LLP 0022). |
| **Contact integration** | Calls can be initiated from the system contacts app or any contact card. |
| **Do Not Disturb** | Respects system DND, with allowlists for repeat callers and favorites. |
| **CallKit-equivalent SDK** | Approved third-party VoIP apps with the `realtime-communication` regulated background mode can use the same system call UI, incoming call screen, and audio routing. |

### Transport layer

#### Protocol: WebRTC

WebRTC is the only serious choice. It's standardized, battle-tested, supported in every browser, and handles the hard parts (ICE negotiation, SRTP encryption, codec negotiation, adaptive bitrate).

**Codec preferences:**
- **Video:** AV1 preferred (royalty-free, excellent quality/bitrate). VP9 fallback. H.264 fallback for browser interop.
- **Audio:** Opus (standard WebRTC audio codec, already excellent for voice).

**Encryption:** All media is encrypted end-to-end via SRTP with DTLS key exchange (standard WebRTC). For group calls using an SFU, we use **insertable streams** (WebRTC Encoded Transform) so the SFU can route packets without decrypting media content.

#### Infrastructure

```
┌──────────────┐         ┌──────────────┐
│  Expose      │         │  Expose      │
│  Device A    │◄───────►│  Device B    │
│  (WebRTC)    │  P2P    │  (WebRTC)    │
└──────┬───────┘         └──────┬───────┘
       │                        │
       │  (fallback)            │  (fallback)
       ▼                        ▼
┌──────────────────────────────────────┐
│          Expo TURN Servers           │
│   (relay when P2P fails - NAT, FW)  │
└──────────────────────────────────────┘

Group calls (3+ participants):

┌──────────┐  ┌──────────┐  ┌──────────┐
│ Device A │  │ Device B │  │ Device C │
└────┬─────┘  └────┬─────┘  └────┬─────┘
     │             │             │
     └─────────┬───┴─────────────┘
               ▼
     ┌──────────────────┐
     │   Expo SFU       │
     │  (Selective       │
     │   Forwarding      │
     │   Unit)           │
     └──────────────────┘
```

**1:1 calls** are peer-to-peer whenever possible. TURN relay is the fallback when symmetric NAT or corporate firewalls block P2P.

**Group calls** route through a Selective Forwarding Unit (SFU). The SFU doesn't decode or transcode — it receives each participant's stream and selectively forwards it to other participants based on what they need (e.g., only forwarding the active speaker's high-res stream, thumbnail streams for others). This is how all modern video calling at scale works (Zoom, Meet, FaceTime).

**SFU implementation options:**
- **mediasoup** (Node.js/Rust, open-source, battle-tested)
- **Janus** (C, open-source, mature)
- **LiveKit** (Go, open-source, modern, good SDK)
- **Custom** (Rust, based on webrtc-rs)

Recommendation: start with **self-hosted LiveKit** — it has excellent client SDKs, built-in simulcast, and active development while keeping routing metadata inside infrastructure we operate ourselves. Evaluate a custom Rust SFU later if we need tighter control or lower latency.

#### Signaling

WebRTC needs a signaling channel to exchange SDP offers/answers and ICE candidates. Options:

- **For Expose-to-Expose calls:** Use an Expo-hosted signaling/rendezvous service for all call setup. The caller authenticates with an Expo account, the service identifies the callee's reachable devices, delivers an incoming-call event, and relays SDP/ICE during setup. If the peers are on the same LAN, the service can still help them discover direct ICE candidates, but LLP 0022's Continuity channel is not used for cross-user call setup because it is scoped to devices on the same account.
- **For link-based calls with guests:** The signaling server handles everything. Guest connects via browser, gets a WebSocket to the signaling server.
- **For same-user handoff between phone and desktop:** LLP 0022's Continuity channel can transfer call state, device availability, and handoff control between a user's own signed-in devices after the call already exists.

The signaling server should stay as lightweight as possible — a rendezvous and relay layer for setup, not a media processor. Once the WebRTC connection is established, ongoing media flows peer-to-peer or through TURN/SFU as appropriate.

### Identity and discovery

#### Who can call whom?

1. **Expo account to Expo account.** This is the primary path. If you know someone's Expo username, you can call them (subject to their privacy settings). Like FaceTime with Apple IDs.

2. **Phone number.** If a user has linked a phone number to their Expo account, they're discoverable by phone number. This is how most people will find each other initially — import contacts, match phone numbers to Expo accounts.

3. **Call links.** Anyone can join via URL. No account needed. The link creator controls whether the call is open or requires approval to join.

#### Privacy controls

- **Who can call me:** Everyone / Contacts only / No one (DND handles the rest).
- **Phone number discoverability:** On / Off. When off, you're only reachable by Expo username or direct call link.
- **Block list.** System-level, shared with messaging (LLP 0028).

### Call quality and adaptation

The system should aggressively adapt to network conditions:

- **Simulcast:** Each sender transmits multiple quality layers (e.g., 1080p, 540p, 180p). The SFU or receiver selects the appropriate layer based on available bandwidth and display size.
- **Adaptive bitrate:** Continuously adjusts encoding bitrate based on packet loss and RTT.
- **Audio-only fallback:** If video quality degrades below usable threshold, offer to switch to audio-only.
- **Bandwidth estimation display:** Show a subtle connection quality indicator (like FaceTime's "Poor Connection" banner).
- **Graceful degradation order:** Resolution → framerate → video off → audio codec downgrade.

### SDK API

Third-party apps that receive approval for the `realtime-communication` regulated background mode should be able to:

1. **Register as a call provider** — receive incoming-call wakeups and report them to the system Call Service.
2. **Initiate calls** — launch the system call screen for outgoing calls through the brokered API.
3. **Report call state** — tell the system when a call starts, ends, is held, etc., so audio routing and DND work correctly.

This is the equivalent of Apple's CallKit. It means WhatsApp, Signal, Telegram calls on Expose can look and behave like native calls — same incoming call screen, same audio routing, same integration with call history — but only after the app clears the system's brokered approval flow described in LLP 0026.

```typescript
// Approved realtime-communication apps integrate through the brokered
// system Call Service rather than activating ringtone UI directly.
// @ref LLP 0026#incoming-calls-and-call-providers — system call UI and grant model
import { Calls } from 'expo-call';

// Register for incoming calls
Calls.registerVoIPPush(async (payload) => {
  await Calls.reportIncomingCall({
    providerCallId: payload.callId,
    displayName: payload.callerName,
    hasVideo: payload.hasVideo,
  });
});

// Start an outgoing call
const call = await Calls.startOutgoingCall({
  handle: { type: 'expoAccount', value: 'alice' },
  hasVideo: true,
});

// Report call connected (after WebRTC negotiation completes)
call.reportConnected();

// Report call ended
call.reportEnded({ reason: 'remoteEnded' });
```

### Reactions and effects

FaceTime's reaction system (hand-gesture-triggered 3D effects) is genuinely fun and differentiating. We should match it:

- **Gesture recognition:** On-device ML model detects hand gestures (thumbs up, heart hands, peace sign, etc.) from the camera feed.
- **3D effects:** Triggered effects render as compositor overlays on the video stream, visible to all participants.
- **Tap reactions:** Tap-triggered alternatives for when gestures aren't practical.
- **Effect transmission:** Effects are transmitted as lightweight metadata alongside the video stream (not baked into the video encoding). Each client renders effects locally. This means effects look good at any resolution and don't consume extra bandwidth.

### Live captions

Live captions should be classified as **`local only`** under LLP 0025. Call audio is both latency-sensitive and privacy-sensitive enough that we should not silently route it to cloud speech recognition for baseline captioning.

- **Model:** Whisper (or equivalent open model) running on-device via the AI runtime (LLP 0025).
- **Per-participant attribution:** Each participant's audio is captioned separately. Speaker labels are displayed.
- **Language detection:** Auto-detect spoken language. Support captioning in the detected language.
- **Translation (stretch):** Real-time translation of captions to the viewer's preferred language. Start with a local implementation if quality permits; if we ever allow cloud fallback for translation, it must be a separately disclosed path rather than an implicit extension of baseline captions.

### Privacy and security

- **E2E encryption** for all calls. The SFU never sees decrypted media.
- **No call recording by default.** If recording is added later, all participants must be notified (visual indicator + audio tone).
- **Minimal infrastructure metadata.** Call history is stored locally on-device for the user's call log. The operator of the signaling/TURN/SFU infrastructure necessarily sees routing metadata needed to reach devices and deliver incoming calls. In the preferred self-hosted model that operator is Expo; if we temporarily use a managed service, that provider is exposed to the same metadata and must be treated as a trusted infrastructure operator for metadata, never for media plaintext.
- **Signaling metadata** (who's connecting to whom, which devices were rung, TURN allocations, connection timing, and likely participant IP metadata) passes through the signaling and relay infrastructure during call setup. This is minimized, not used to process media content, and should age out quickly.

## Open questions

1. **SFU hosting model.** Do we run our own SFU fleet, or use a service like LiveKit Cloud temporarily? Running our own keeps call-routing metadata inside Expo-operated infrastructure and is most consistent with the privacy story. Using a service gets us to market faster but exposes that metadata to the provider.

2. **Interop with other calling apps.** Should Expose Call be able to receive calls from SIP/VoIP providers? This would enable interop with traditional phone systems without going through the cellular network. Probably not for v1, but worth considering.

3. **FaceTime interop.** Apple added FaceTime web links in iOS 15, allowing non-Apple users to join FaceTime calls via browser. Can we do the reverse — let Expose users join FaceTime links from our browser? It is worth testing because the join path is browser-based, but we should not assume zero-effort interop until we've validated Apple's auth and join flow constraints.

4. **Maximum group size.** FaceTime supports 32. We should match or exceed this. The SFU architecture supports it, but UI design for 30+ participants needs thought.

5. **Recording.** Should we support call recording at all? If so, how do we handle consent across jurisdictions?

## Implementation phases

**Phase 1 — Core calling (launch):**
- 1:1 video and audio calls between Expose accounts
- Phone number discovery
- System incoming call UI
- PiP
- Portrait mode (background blur)
- Call links for browser guests

**Phase 2 — Group and social:**
- Group calls (up to 32)
- Reactions and effects
- Screen sharing
- Spatial audio

**Phase 3 — Intelligence:**
- Live captions
- Live translation
- Call summaries (opt-in, `local preferred` with disclosure if cloud-routed)
- Brokered CallKit-equivalent SDK for approved third-party apps

**Phase 4 — Scale and polish:**
- Call handoff (LLP 0022)
- Scheduled calls with calendar integration
- Custom backgrounds (beyond blur)
- Noise cancellation improvements
