# LLP 0071: Accessibility

**Type:** RFC
**Status:** Draft
**Systems:** Accessibility, Compositor, SDK, AI, Audio, Input
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-09
**Revised:** 2026-07-25
**Related:** LLP 0002, LLP 0004, LLP 0006, LLP 0008, LLP 0021, LLP 0023, LLP 0024, LLP 0025, LLP 0026, LLP 0033, LLP 0069, LLP 0141, LLP 0143; Exact repo: LLP 0331

> **Direction note (2026-07-25; LLP 0141 Active):** The unified
> semantic/accessibility substrate remains authoritative. Exact and Exact
> Native emit it on the primary path through Exact primitive defaults.
> Expo/React Native is a separate conditional compatibility tier: its adapter
> must meet the same contract only when a release elects to support and claim
> that tier. The Expo-primary API and Phase 1 wording were historical
> framing; the examples are retained only as conditional adapter-conformance
> material.

## Summary

This RFC defines Exposé's accessibility architecture — the specific services, features, and affordances that make the OS usable for disabled users — built on top of the unified agent-native semantic substrate established in LLP 0069.

The architectural principle, stated once more for emphasis:

> **The accessibility tree is the base layer that the agent tree extends.**

Exposé does not build a separate accessibility framework. Accessibility services are consumer classes (Class 3 per LLP 0069) of the same unified semantic substrate that AI assistants, DevTools, and test harnesses consume. Building good agent support and building good accessibility support are not two projects — they are one project, and this RFC describes the specific services that ship as part of it.

AI-derived descriptions and summaries are therefore treated as **accessibility enrichments**, not as substitutes for the base semantic contract. The platform still requires authored labels, roles, and actions for app-owned UI.

What this RFC covers:

1. **The accessibility services layer** — screen reader, switch control, voice control, magnification, live captions, sound recognition — all built as clients of LLP 0023's introspection service.
2. **Display accommodations** — dynamic type, bold text, high contrast, color filters, reduced motion, reduced transparency — implemented at the compositor level so every app inherits them automatically.
3. **Audio accommodations** — mono audio, balance, hearing aid integration, background sounds — integrated with LLP 0026's audio system.
4. **AI-powered accessibility enrichments** — fallback image description, content summarization, live caption generation, automatic translation — default-on via LLP 0025's on-device AI runtime, but layered on top of required base semantics rather than replacing them.
5. **Developer API** — how Exact primitives emit semantics by default, how native and conditional compatibility adapters plug in, and how to test accessibility during development.
6. **First-party commitment** — every Exposé built-in app ships with audited accessibility; shortcomings are P0 bugs; the platform ships with working accessibility from day one, not as a v2 concern.
7. **Situational accessibility** — features that help everyone in specific circumstances (driving, loud environments, bright sunlight, one-handed use) treated as first-class rather than niche.

What this RFC does *not* cover:

- The foundational agent-native substrate (that is LLP 0069).
- The semantic tree format and capability model (LLP 0023).
- The specific AI runtime or models (LLP 0025).
- Internationalization or IME support (future LLP).

## Motivation

### Why accessibility is architectural, not cosmetic

A mobile OS that ships without excellent accessibility is a mobile OS that has failed a population of users who had no other option. Unlike many product failures that affect some users more than others, accessibility failures are categorical: a blind user literally cannot use an OS without a working screen reader, a user with severe motor impairment literally cannot use an OS without switch control or voice control, a hearing-impaired user literally cannot use audio content without captions. The floor is not "below average"; the floor is "cannot be used at all."

iOS is famously excellent at accessibility. Apple has invested for twenty years, and the result is a genuinely usable platform for disabled users. Android has improved dramatically but remains behind iOS on polish and consistency across OEMs. Every other mobile OS attempt has shipped with accessibility as an afterthought and been correctly criticized for it.

Exposé is a new OS. It has the opportunity to ship with accessibility that matches or exceeds iOS on day one, because:

1. **The foundational architecture is agent-native (LLP 0069).** The same forcing function that produces good agent support produces good accessibility. We don't have to build accessibility on top of an API that wasn't designed for it — we're building it on top of an API that was designed for it from the start.

2. **AI is default-on (per the principles).** On-device AI (LLP 0025) makes features that were previously impractical — automatic image descriptions, real-time captioning of any audio, content summarization for cognitively-disabled users, translation across languages — cheap and practical. These are not speculative; they are shipping features on other platforms today. But they are fallback enrichments, not permission for developers to omit authored accessibility metadata.

3. **We control the whole stack.** Unlike Android's OEM fragmentation, Exposé ships one platform semantic contract and one enforcement model across its supported app tiers. We can require accessibility metadata in every shipped component and every distributed app, not merely encourage it.

4. **The cost of not doing this is permanent.** Accessibility retrofits are notoriously expensive and never as good as accessibility that was designed in. Getting this right in v1 is the difference between a platform disabled users can rely on and a platform disabled users are locked out of.

### The user populations (recap from LLP 0069)

Per LLP 0069, accessibility features serve user populations that overlap enormously with other consumer classes of the semantic substrate. To repeat the key insight: **if we build the substrate well, we serve all of these populations with one engineering effort.** Building an app that an agent can operate is the same as building an app that a screen reader can navigate. The question this RFC answers is not *how we build the substrate* (LLP 0069 answers that) but *what specific accessibility services we ship on top of it*.

## Design

### The architecture at a glance

```
┌──────────────────────────────────────────────────────┐
│                    User Populations                  │
│   Blind / Low-vision / Motor / Hearing / Cognitive   │
│    / Situational / Cross-ability / Able-bodied        │
└──────────────────────────────────────────────────────┘
                         │
           ┌─────────────┼─────────────┐
           │             │             │
           ▼             ▼             ▼
┌──────────────────┐  ┌──────────┐  ┌────────────────────┐
│ Accessibility    │  │ Display  │  │ Audio              │
│ services         │  │ accomm.  │  │ accommodations     │
│ (clients of     │  │          │  │                    │
│  LLP 0023)      │  │          │  │                    │
├──────────────────┤  ├──────────┤  ├────────────────────┤
│ - Screen reader  │  │ - Dyn.   │  │ - Mono audio       │
│ - Switch control │  │   Type   │  │ - Balance L/R      │
│ - Voice control  │  │ - Bold   │  │ - Hearing aids     │
│ - Magnification  │  │ - Color  │  │ - Background snd   │
│ - Live captions  │  │   filters│  │ - Live captions    │
│ - Sound recog.   │  │ - Reduce │  │ - Sound recog.     │
│ - Read-aloud     │  │   motion │  │ - Audio description│
└──────────────────┘  └──────────┘  └────────────────────┘
           │             │             │
           └─────────────┼─────────────┘
                         ▼
┌──────────────────────────────────────────────────────┐
│          LLP 0069 Unified Semantic Substrate         │
│        (compositor-owned semantic tree,              │
│         parallel to scene graph)                     │
└──────────────────────────────────────────────────────┘
                         │
                         ▼
┌──────────────────────────────────────────────────────┐
│ Exact / Exact Native apps (primary), native binaries │
│ and conditionally activated compatibility adapters   │
└──────────────────────────────────────────────────────┘
```

Three layers interact: apps produce semantic tree content, the compositor maintains the unified substrate, and the accessibility services (plus display and audio accommodations) read from and act on that substrate. Display and audio accommodations are slightly different — they are compositor-level or audio-system-level effects applied to the entire rendered/played output, not separate services.

### The accessibility services

#### Screen reader (Exposé VoiceOver-equivalent)

A dedicated system service that provides spoken feedback for visually impaired users. The canonical Class 3 agent (LLP 0069).

**Responsibilities:**
- Maintains accessibility focus — which semantic node the user is currently "on"
- Intercepts touch input with a modal interaction model: single tap focuses, double tap activates, swipe navigates to next/previous node
- Speaks the focused node's label via TTS (text-to-speech)
- Announces state changes (page transitions, focus moves, dynamic content updates)
- Announces toasts and live regions
- Navigates the semantic tree in multiple modes: linear (next/previous), hierarchical (in/out of containers), rotor (jump between specific roles — headings, links, buttons, form fields)
- Provides gestures for direct actions: scroll, activate, long-press equivalent
- Braille display output when connected
- Adjustable speech rate, pitch, voice selection
- Pronunciation overrides per word or per app

**Architecture:**
- Runs as a system daemon (`expose-screen-reader`) with a special-access role (LLP 0021)
- Holds `ui.observe`, `ui.act`, and a continuous session via LLP 0023's subscription API
- TTS engine is a separate system service (`expose-tts`) that the screen reader calls; it can also be called directly by other components (read-aloud, etc.)
- Speech output goes through the audio system (LLP 0026) as a distinct `accessibility` audio session type
- Touch input remapping happens at the compositor level: when the screen reader is active, the compositor routes touches to the screen reader first, which then invokes actions semantically rather than forwarding coordinates to apps

**Enabling and disabling:**
- Accessibility Shortcut (triple-click side button, configurable) toggles screen reader on/off quickly
- Settings → Accessibility → Screen Reader for full configuration
- Cannot be permanently disabled by apps — apps that interfere with screen reader operation are rejected from the Directory

**Interaction model (the core UX):**

With screen reader off:
- Tap a button → button activates
- Swipe left → scroll left

With screen reader on:
- Tap a button → screen reader says the button's label; button does NOT activate
- Double-tap anywhere → activate the focused element
- Swipe right → move focus to next element, screen reader announces it
- Swipe left → move focus to previous element
- Two-finger swipe up → read everything from the current position to the end
- Three-finger swipe up/down → scroll the screen
- Rotor gesture (two fingers twisting) → change navigation mode

This modal interaction is borrowed from VoiceOver directly. It is the single most important UX convention for blind users; every screen reader uses it; Exposé should not innovate here.

**What makes Exposé's screen reader better:**

1. **Tighter native consistency.** For Exposé-native surfaces that participate directly in the scene graph and semantic tree, visual updates and semantic updates commit together, so the classic "UI moved but accessibility tree lagged" failure mode is much rarer. Bridged content (WebViews, compat layers) may still be slightly lossy or lag by a bridge frame, and the system should treat that as a bridge limitation rather than pretending it cannot happen.
2. **AI-powered fallback context.** When a screen encounters content with missing authored description (for example, an unlabeled user-generated image), the screen reader can use LLP 0025's on-device AI to generate a cached or background fallback spoken description. This is an accessibility enrichment layered on top of the base tree, not a replacement for required app-owned labels, and focus/announcement must not wait on inference.
3. **Unified pronunciation.** Because LLP 0006 gives Exposé unified text rendering, the TTS engine has access to the same text layout the visual renderer uses. Complex text (emoji, math, mixed scripts) is handled consistently.
4. **Semantic labels for agent-native content.** Exact's built-in primitives carry roles, labels, state, and actions by default from their ordinary content and event declarations. Screen reader users do not get punished because an app forgot separate accessibility annotations for common controls. Any activated compatibility adapter must preserve the same defaults.

#### Switch Control

For users who cannot use direct touch — severe motor impairment, tetraplegia, users controlling the phone via head movements or sip-and-puff devices.

**How it works:**
- The phone connects to one or more external switches (physical buttons, foot pedals, head-tracking devices, eye-tracking devices).
- The system scans through interactive elements one at a time, highlighting the current candidate.
- The user activates the switch when the desired element is highlighted.
- Second switch press activates the element.

**Scanning modes:**
- **Automatic scanning** — the highlight moves automatically at a configurable rate; the user just presses the switch when the right element is highlighted
- **Manual scanning** — one switch moves the highlight, another activates
- **Single-switch scanning** — one switch both moves and activates, with a dwell for activation
- **Point scanning** — the highlight sweeps across rows and columns to find arbitrary positions
- **Item scanning** — the highlight jumps between semantically meaningful elements from the tree

**Supported switch hardware:**
- Physical switches via Bluetooth HID (MFi-equivalent)
- External keyboard keys (the user can bind any key as a switch)
- Screen as a switch (the whole screen is one big switch — tap anywhere)
- Head-tracking via front camera (face position → switch activations)
- Voice as a switch ("click" spoken command → activation)

**Architecture:**
- Runs as a system daemon (`expose-switch-control`)
- Uses LLP 0023's `ui.observe` to enumerate interactive elements, `ui.act` to activate them
- Highlight rendering happens at the compositor level (LLP 0008) as an overlay
- Input from external switches comes through the kernel evdev subsystem and is routed to the switch control service via the compositor's input pipeline (LLP 0033)

**What makes Exposé's switch control better:**

The accessibility tree is always current. The switch control service can always find the "next interactive element" without falling back to coordinate scanning. And because the substrate is the same one agents use, switch control automatically works on any new surface without the developer doing anything.

#### Voice Control

For users who cannot use direct touch but can speak — some motor impairments, temporary injuries (broken arm), situational accessibility (driving, cooking).

**How it works:**
- User speaks commands to operate the phone
- Commands are matched against the semantic tree: "Tap Send" targets the node labeled "Send"
- Numeric overlays can be enabled: every interactive element gets a number, user says "Tap 17" to invoke the 17th interactive element
- Grid mode: divide the screen into a grid, user says "Grid 3" to focus on grid cell 3, then can further subdivide

**Commands:**
- Semantic: "Tap [label]", "Open [app name]", "Swipe left", "Scroll down", "Go back"
- Numeric: "Tap 1", "Tap 2", etc. (when numeric overlay is visible)
- Grid: "Grid 1-9", "Show grid", "Hide grid"
- Dictation: "Type [text]" into the focused field
- System: "Turn on dark mode", "What time is it", "Read this to me"

**Architecture:**
- Runs as a system daemon (`expose-voice-control`) that holds `ui.observe` and `ui.act`
- Speech-to-text runs on-device via LLP 0025 or a dedicated voice recognition service
- Commands are matched against the current semantic tree — "Tap Send" finds the node with label "Send"
- Commands that are not semantic matches (dictation, system commands) are routed to the appropriate handler

**Integration with the system assistant:**

Voice Control is a subset of the system assistant (LLP 0024). The full assistant handles conversational requests ("What's the weather?"); Voice Control handles direct manipulation ("Tap Send"). The two can be enabled together — the user can say "What's the weather" and "Tap the button" in the same session, and the system routes each appropriately.

#### Magnification / Zoom

For low-vision users who need visual content larger than standard rendering.

**Features:**
- **Full-screen zoom** — the entire screen is zoomed; the user pans to see different parts
- **Window zoom** — a movable rectangle magnifies a portion of the screen
- **Text zoom** — text is zoomed without magnifying images or UI chrome (preserves layout)
- **Follow focus** — the zoom automatically follows the currently focused element (works with screen reader and switch control)
- **Adjustable magnification** from 1x to 15x

**Implementation:**
- Compositor-level effect (LLP 0008). Applied after scene graph composition, before scanout.
- GPU-accelerated so there is no performance cost
- Follow-focus uses the semantic tree to find the currently focused element's bounds and centers the zoom on it

#### Live Captions

Real-time speech-to-text for any audio playing on the device, overlaid on the screen.

**Use cases:**
- Videos without captions
- Voice calls
- Podcasts
- Video calls from third-party apps
- Ambient audio recordings

**Implementation:**
- Runs as a system service (`expose-live-captions`) that taps into the audio system (LLP 0026) at the post-mix point
- Uses LLP 0025's on-device speech-to-text model to transcribe
- Displays captions in a draggable, resizable overlay surface managed by the compositor
- Caption surface is above all apps; apps cannot hide it
- User can pause, scroll back, copy text

**Privacy:**
- All speech recognition is on-device
- No audio leaves the device
- Captions are ephemeral — not recorded, not saved

**Protected-audio policy:** When a user enables Live Captions once, it applies system-wide by default. But caption visibility is still governed by **system-owned privacy policy**, not by app discretion alone:

- The audio system and secure-surface model may suppress or redact captions for protected sessions or surfaces (for example, explicitly protected communication contexts or secure regions bridged from another platform).
- The suppression decision is keyed off LLP 0026 session metadata and LLP 0023 / LLP 0069 protected-surface semantics, not merely whether an app developer remembered to opt in.
- Apps may request **stricter** suppression for their own audio, but they are not the sole authority on whether protected content is captionable.

#### Sound Recognition

Notifies the user when specific sounds are detected in the environment. Primarily for hard-of-hearing or deaf users, but also useful for situational awareness.

**Recognized sounds:**
- Doorbell
- Smoke alarm / fire alarm
- Carbon monoxide alarm
- Baby crying
- Dog barking
- Shouting
- Appliance beeps (microwave, oven)
- Water running (useful for neurodivergent users)
- Siren (emergency vehicles)

**Implementation:**
- Runs a lightweight always-on model on the audio DSP (LLP 0018's sensor hub equivalent for audio)
- Wakes the main CPU only when a sound is detected
- Fires an Urgent-tier notification (LLP 0070) when a match occurs
- User can teach new sounds (record a sample, name it)

**Power management:**
- Always-on model is extremely low power (< 1 mW typical)
- Runs on the audio DSP, not the main CPU
- Compatible with Dormant mode per LLP 0063 — the audio DSP stays active while the rest of the system sleeps

**Privacy:**
- On-device only
- No audio is recorded or transmitted
- The model's output is a classification, not a recording

#### Read-Aloud / Spoken Content

Select text on any Exposé-native text surface, and on bridged content where the source platform exposes text ranges or selection actions through the bridge, and have it spoken.

**How it works:**
- Long-press on any text to invoke the text interaction menu
- "Read Aloud" option available
- The selected text is spoken via TTS
- A floating playback control appears (play/pause, speed, stop)

**Why it's better on Exposé:**
- LLP 0006 gives the system unified text rendering across Exact and native apps, plus any compatibility tier that has earned its text bridge
- On Exposé-native surfaces, the system knows where every character is because it rendered them
- On Exposé-native surfaces, the text selection model is unified
- Bridged content can participate when it exposes text ranges / selection through the semantic bridge; if it cannot, Read Aloud falls back to the text the source surface explicitly exposes rather than pretending arbitrary pixels are selectable text

**Use cases beyond visual impairment:**
- Cognitively disabled users who process audio better than text
- Users learning a new language (hear pronunciation)
- Users with dyslexia
- Situational: reading while driving

### Display accommodations

These are compositor-level effects applied to the entire rendered output. Because LLP 0008 owns the whole scene graph, these effects can be implemented once and every app inherits them automatically.

#### Dynamic Type

System-wide font scaling. The user picks a preferred text size; every app that uses system text styles automatically scales.

**How it works:**
- User sets a preferred text size in Settings → Accessibility → Display → Text Size
- A scaling factor is broadcast via the compositor (per LLP 0063's interaction mode broadcast pattern)
- Exact `text` primitives and platform text-style tokens observe the scaling factor and resize
- Native apps that use the Exposé text API also observe
- When Expo/React Native compatibility is claimed, its `<Text>` adapter observes the same factor
- Layout is recomputed when text size changes

**Supported range:**
- Standard sizes: xSmall, Small, Medium (default), Large, xLarge, xxLarge, xxxLarge
- Accessibility sizes: 4 additional larger sizes, reaching ~310% of default
- Apps should design layouts that accommodate the full range; the SDK provides layout primitives that adapt

**What developers do:**
- Use Exact's `text` primitive and platform text-style tokens, which observe Dynamic Type automatically
- Use system text styles (`.title`, `.body`, `.caption`) rather than hardcoded font sizes
- Test at the largest accessibility size during development — the layout should still work, even if elements wrap more aggressively
- The accessibility audit warns on text components with hardcoded sizes that don't respect Dynamic Type
- In a release that claims Expo compatibility, use the mapped React Native `<Text>` component and pass the same audit; this is a conditional adapter obligation, not the primary API

#### Bold Text

System-wide bold weight substitution. When enabled, all text uses the next-heavier weight available in each font.

**Implementation:**
- Compositor-level text shaping passes a "prefer bold" hint to FreeType/HarfBuzz (LLP 0006)
- Font weight resolution: if the app requested Regular, substitute Medium or Semibold; if the app requested Semibold, substitute Bold
- No synthetic bold (faking bold on a font that doesn't have a bold cut) — LLP 0006's policy is "no synthetic bold"

#### High Contrast

Increases contrast between foreground and background elements.

**What it does:**
- Pushes grays toward pure black or white
- Darkens borders and separators
- Makes button fills more opaque
- Increases text contrast against backgrounds

**Implementation:**
- Compositor post-processing shader
- App colors are transformed according to a contrast-boosting function
- Apps can provide their own high-contrast alternatives via a design token system

#### Color Filters

For users with color blindness or sensitivity.

**Filters:**
- Protanopia (red-blind): shifts red toward yellow
- Deuteranopia (green-blind): shifts green toward yellow
- Tritanopia (blue-blind): shifts blue toward green
- Grayscale
- Inverted (full invert)
- Smart Invert: invert colors but leave images, media, and known-dark-mode-compatible content unchanged
- Custom color tint

**Implementation:**
- Compositor post-processing shader applied after scene graph composition
- Configurable intensity (0% to 100%)
- Can be enabled via Accessibility Shortcut

#### Reduce Motion

Disables or limits animations for users who experience vertigo, nausea, or sensory overload from motion.

**What it affects:**
- Parallax effects (disabled)
- Auto-play videos (disabled or muted + frame-one only)
- Scroll physics (LLP 0034): less aggressive rubber-banding, no bounce effects, optional "always stop immediately when tapped"
- App transitions: replaced with fades (at the compositor level, LLP 0008)
- Animated GIFs: play on tap instead of auto-play
- Live Activity animations: slower or disabled
- Haptics tied to motion: optionally disabled

**Implementation:**
- Compositor-native. Because LLP 0008 owns animation timing, "Reduce Motion" can be implemented once and applied uniformly across every app. On iOS, some apps ignore Reduce Motion because they animate independently; on Exposé, they can't.
- The Reduce Motion flag is observable via the semantic substrate so apps that animate in their own JS can respect it

#### Reduce Transparency

Replaces blur effects and transparency with solid colors.

**What it affects:**
- Control Center / Quick Settings backgrounds (opaque instead of blurred)
- Notification banners (opaque)
- Modal overlays (opaque instead of frosted glass)
- Menu backgrounds

**Why it matters:** Transparency and blur can be visually confusing for users with certain vision conditions, and they can also cause performance issues on older devices.

#### Reduce White Point

Dims the screen below the normal minimum brightness. Useful for users with light sensitivity, for nighttime use, and for users who find standard minimum brightness too bright in dark environments.

**Implementation:**
- Compositor gamma adjustment applied after composition
- Range: 25% to 100% of standard minimum brightness

### Audio accommodations

#### Mono Audio

Merges stereo audio to mono. Useful for users with single-sided hearing loss or for users using only one earbud.

**Implementation:** LLP 0026's audio service provides a mono mix option applied at the post-mix stage.

#### Balance L/R

Adjusts the left/right balance of stereo output. Useful for users with asymmetric hearing loss.

**Implementation:** LLP 0026 audio service applies a gain difference between channels.

#### Hearing Aid Support

Direct support for MFi-equivalent hearing aids, Android ASHA (Audio Streaming for Hearing Aids), and Bluetooth LE Audio.

**Features:**
- Direct streaming from the phone to hearing aids without intermediate Bluetooth dongles
- Independent volume control per ear (for users with asymmetric hearing loss)
- Hearing aid programs (for different listening environments)
- Audiogram-based adjustments (for users whose hearing profile has been measured)
- Live Listen — phone microphone streams ambient audio to hearing aids (useful in noisy environments)

**Implementation:**
- LLP 0026 audio service integrates with BlueZ's ASHA and LE Audio support
- Hearing aid profile configured via Settings → Accessibility → Audio → Hearing Aids
- Phone pairs to hearing aids via a dedicated flow, not generic Bluetooth

#### Background Sounds

System-provided ambient sounds (white noise, pink noise, brown noise, rain, ocean, stream) that can play continuously or on a timer. Useful for:
- Users with ADHD or sensory processing differences
- Users who need to mask environmental noise
- Users who need audio grounding in quiet environments
- Everyone (situational use)

**Implementation:**
- A small set of built-in sound samples
- Background audio session type in LLP 0026
- Mix with other audio or duck other audio, configurable
- Timer support (play for 30 min, 1 hour, until sleep)

### AI-powered accessibility (default-on)

These features are enabled by default and run on-device via LLP 0025 for privacy. They are **enrichments layered on top of the base semantic tree**; they do not replace the required authored semantics for shipped UI.

#### Automatic image descriptions

When an image lacks authored alt text or description, the system may generate an AI fallback description. When a screen reader focuses that image, it can speak "image, [generated description]" instead of a useless bare "image" when the fallback is already available. If inference has not completed yet, the user still gets the base non-AI announcement immediately. Similarly, agents and the system assistant can read the generated fallback when appropriate.

**Implementation:**
- LLP 0025 provides a vision-language model for image description
- When an unlabeled image primitive enters the viewport, the system queues on-device description generation asynchronously; render and accessibility focus never wait on it
- The generated text is attached as accessibility enrichment metadata on the node, not as a silent replacement for the node's authored base label
- Results are cached (keyed on image content hash) so the same image doesn't get re-described
- For user photos (photos app), descriptions can be generated ahead of time during indexing

**Audit rule:** AI-generated descriptions do **not** satisfy the authored-accessibility contract for app-owned UI or shipped product assets. First-party apps and Directory-gated third-party apps still need real labels / alt text for the UI they ship. The AI fallback exists so users are not left with a blank experience when content is missing metadata, especially for user-generated or remote content.

**Privacy:**
- On-device inference
- No image content ever leaves the device
- User photos are not sent anywhere for processing

#### Automatic content summarization

For long-form text (articles, emails, documentation), the system can generate a concise summary on demand. Read-aloud can offer "summary first, then full content."

**Use cases:**
- Cognitively disabled users who need shorter content
- Users who want to skim before committing
- Users with limited time (situational)

**Implementation:**
- LLP 0025 provides a summarization model
- Triggered on explicit user request ("summarize this") or as an option in the read-aloud flow
- Summaries are marked as AI-generated in the UI

#### Automatic captioning

Beyond Live Captions (which capture any audio), the system can generate captions for video content that does not ship with them. Pre-loaded videos can be captioned on-demand; streaming video is captioned in real-time.

#### Automatic translation

Labels, content, and captions can be translated to the user's preferred language on the fly. On-device, using LLP 0025's translation models. Works for any app, not just apps that opt into localization.

**Use case:** a user who speaks Spanish uses an app that only ships English localization. The system translates the UI labels in real-time for the screen reader (and optionally for visual display via a "show translations" setting).

### Developer API

Accessibility semantics are the same as agent semantics (LLP 0069). There is one API, not two.

**Primary Exact primitive contract:**

Exact's built-in `column`, `text`, `button`, `image`, `input`, `list`, and
related host primitives are the primary API. Contract, Rust Native, and
React-through-Exact authoring all project into the same Exact primitive and
semantics contract. Ordinary content and event declarations provide the
default semantics; accessibility-only metadata is reserved for cases where
the visible content is insufficient.

This abridged Rust Native shape uses Exact's real primitive surface:

```rust
column(NodeKey::new("root")?)
    .child(
        text(NodeKey::new("status")?, "Document ready")
            .build(),
    )
    .child(
        button(NodeKey::new("save")?)
            .label("Save")
            .on_press(save_action)
            .build(),
    )
    .build()
```

Without a separate accessibility annotation, the `text` node contributes its
content, while the `button` kind, ordinary visible label, and press handler
contribute the button role, `Save` label, and activation action. Exact owns
the canonical projection; Expose validates and admits that semantics
generation alongside the matching scene generation rather than inferring a
second tree.

**Key properties of the primary API:**

- Exact primitive defaults make ordinary controls usable without duplicate accessibility declarations
- Explicit label, hint, state, relationship, live-region, and hidden/decorative metadata remain available when the ordinary content cannot express the full meaning
- Build-time and runtime diagnostics flag missing or contradictory semantics
- The accessibility audit in CI (LLP 0069) checks for missing labels, unlabeled images, invalid actions, and scene/semantics disagreement

**Conditional Expo/React Native compatibility adapter:**

The following is retained from the earlier Expo-primary design as an adapter
conformance example. It is required only when a release claims Expo/React
Native compatibility; it is not Exposé's primary accessibility API.

```tsx
// Default behavior: components have implicit accessibility
<Pressable onPress={handlePress}>
  <Text>Save</Text>
</Pressable>
// Automatically: role=button, label="Save", action=onPress

// Explicit when needed
<Pressable
  accessibilityLabel="Save document"
  accessibilityHint="Saves the current document to disk"
  onPress={handlePress}
>
  <Icon name="save" />
</Pressable>

// For custom semantics
<View
  accessibilityRole="group"
  accessibilityLabel="Credit card details"
>
  {/* ... */}
</View>

// For elements that should be invisible to accessibility
<View accessibilityHidden={true}>
  {/* Decorative content, ignored by screen reader */}
</View>

// For dynamic updates
<Text accessibilityLiveRegion="polite">
  {unreadCount} new messages
</Text>
```

- Existing React Native accessibility props (`accessibilityLabel`,
  `accessibilityRole`, and related state/action properties) map into the same
  Expose semantic contract.
- Default `Pressable`, `Text`, `Image`, and other admitted components must
  preserve useful implicit semantics rather than requiring Expose-only source
  changes.
- The adapter passes the same diagnostics and audits as Exact; bridge loss,
  lag, or unsupported semantics fail the claimed conformance fixture rather
  than weakening the primary contract.

**For other native and compatibility components:**

The same platform semantic metadata contract is available to other native
(Rust/C++) components and admitted compatibility bridges that participate in
the scene graph directly. LLP 0008 has the data structure; this RFC does not
redefine it.

**Testing:**

- **Accessibility inspector** — DevTools surface that shows the semantic tree for the current screen
- **Agent simulator** — as described in LLP 0069, an interactive surface that drives the app as an agent would, useful for testing both agent and accessibility support
- **Automated audits** — CI runs a set of rules against the semantic tree: every interactive element has a label, every app-owned image / media element that needs description has authored alt text, every screen has a heading, focus order is sensible. AI-generated fallback descriptions are visible in tooling but do not waive missing authored metadata for shipped UI.

### First-party commitment

Exposé's first-party apps (Settings, Phone, Messages, Camera, Photos, Files, Notes, Browser, etc.) ship with fully-audited accessibility from v1. This is non-negotiable.

**The commitment:**
- Every first-party app is usable end-to-end with screen reader only
- Every first-party app is usable with switch control
- Every first-party app is usable with voice control
- Every first-party app passes the automated accessibility audit
- Every first-party app is tested by an accessibility reviewer before release
- Bugs that break accessibility are P0 — treated with the same urgency as security bugs

**Third-party apps:**

- Apps in the Directory-verified tier (LLP 0020) must pass the accessibility audit, including the requirement that app-owned UI not rely on AI fallback in place of authored semantics
- Apps in the Identity-bound tier get audit reports but are not blocked
- Apps in lower tiers are self-signed; users are warned if accessibility is poor
- Exact primitive defaults are strong enough that an ordinary app passes the baseline audit with minimal developer work
- If a release claims Expo/React Native compatibility, the admitted Expo adapter must provide equivalent defaults and pass its separate conformance fixture

This is enforced by the distribution pipeline, not by hope.

### Situational accessibility

Features that serve disabled users also serve able-bodied users in specific situations. These are not "second-class" use cases — they are legitimate and worth designing for.

**Driving:**
- Voice control with eyes-on-the-road friendly responses
- Live Captions for phone calls
- Do Not Disturb While Driving mode
- Large text and high contrast for quick glances

**Noisy environment:**
- Live Captions for calls and videos
- Mono audio so a single earbud works
- Visual alerts for notifications

**Dark environment:**
- Reduce White Point
- Dark mode
- Dim screen on a bedtime schedule

**Bright environment:**
- High contrast
- Auto-brightness increased on sunny days

**One-handed use:**
- Reachability gesture (drag top of screen down)
- Voice control for distant elements
- Large tap targets

**Cognitive overload:**
- Focus modes (LLP 0070)
- Reduce Motion
- Background sounds
- Content summarization

Each of these is a feature that benefits many users. Framing them as "accessibility" rather than "convenience" is a recognition that disability and situational limitations are points on a continuum, not separate categories.

## Accessibility Shortcut

Triple-click the side button (or equivalent hardware gesture) to enable or disable a chosen accessibility feature quickly.

**Configurable action:**
- Screen Reader on/off
- Magnification on/off
- Color Filters on/off
- Reduce Motion on/off
- Voice Control on/off
- Switch Control on/off
- Assistive Touch on/off
- Guided Access on/off
- Or a menu of multiple options

**Why it matters:** Users who need accessibility features need them immediately, not after five taps through Settings. The shortcut is a physical hardware gesture that works even when the screen is unusable (e.g., accidentally disabled accessibility and now can't see anything).

### Guided Access

Lock the phone to a single app temporarily. Useful for:
- Handing the phone to a child
- Focused use (e.g., kiosk mode for a specific task)
- Accessibility users who need to disable certain gestures or screen regions
- Preventing accidental exit during critical moments

**Features:**
- Lock to the current app
- Disable specific regions of the screen (e.g., no access to the address bar in a browser)
- Disable the home gesture, app switcher, notification shade
- Timer-based auto-exit
- Password or biometric to exit

**Implementation:**
- A system mode managed by the compositor (LLP 0008)
- Input outside the locked app is intercepted and ignored
- Hardware buttons other than the exit gesture are disabled
- System surfaces (notifications, quick settings) are suppressed

### Magnifier

The phone's camera becomes a magnifying glass with freeze-frame and contrast enhancement.

**Features:**
- Live camera view zoomed and enhanced
- Freeze frame to examine details at leisure
- Contrast boost for reading small text on physical documents
- Flashlight for low-light conditions
- Filter modes for color blindness
- Take a photo of the magnified content for later reference

**Implementation:**
- A system app that ships with Exposé
- Uses the camera pipeline (LLP 0018) and compositor effects for zoom and enhancement
- Accessible via Accessibility Shortcut, from Settings, or as a regular app

### Assistive Touch

An on-screen button that replaces hardware gestures for users who can't perform them. Tapping the button brings up a menu of actions (home, app switcher, volume, screenshots, accessibility shortcut, etc.).

**Features:**
- Floating button, draggable to any screen position
- Menu of common actions, customizable
- Replaces hardware gestures (useful when a hardware button is broken or unreachable)
- Transparent when not in use
- Works with switch control and voice control

## Implementation plan

### Phase 1: Semantic substrate and primary Exact primitive proof

- [ ] Semantic tree format and maintenance (LLP 0069)
- [ ] Exact primitive defaults for text, button, image, input, list, state, and actions
- [ ] Exact-to-Expose scene and semantics generations admitted atomically
- [ ] Build-time warnings for missing or contradictory semantics
- [ ] First-party accessibility audit tooling
- [ ] Automated audit runs in CI

The bounded host proof follows LLP 0143 once that Plan is accepted; the phone
integration then carries the same contract into LLP 0058's compositor and
service sequence.

**Primary gate:** a simple pinned Exact app built from Exact primitive defaults
is fully navigable by an agent reading the admitted semantic tree, with no
accessibility-only code from the developer. The current reference shape is
Exact's real `CounterSession`: `text` contributes `Count: 0`, and the ordinary
`button` label plus press handler contribute the `Increment` role/label/action.
The scene and semantics for a generation commit together, activation reaches
the Exact-issued handler, and the resulting `Count: 1` generation remains
navigable.

**Conditional Expo conformance fixture:** only when a release elects to claim
Expo/React Native compatibility, run a separate pinned fixture whose default
`Pressable`/`Text` semantics cross the admitted RN host into the same Expose
tree with no Expose-specific source changes. Failure blocks that Expo
compatibility claim; it does not block an Exact/Exact Native release or weaken
the primary gate.

### Phase 2: The screen reader (Step 8-9 timeframe)

- [ ] Screen reader system daemon
- [ ] TTS engine (system service)
- [ ] Touch input remapping at the compositor level
- [ ] Focus management and navigation (linear, hierarchical, rotor)
- [ ] AI image description integration (LLP 0025)
- [ ] Accessibility Shortcut hardware gesture
- [ ] Screen reader test suite against all first-party apps

**Gate:** Settings, Phone, and Messages are fully usable with screen reader only.

### Phase 3: Display accommodations (Step 8-10 timeframe)

- [ ] Dynamic Type broadcast and layout integration
- [ ] Bold Text substitution
- [ ] High Contrast compositor shader
- [ ] Color Filters compositor shader
- [ ] Reduce Motion compositor integration
- [ ] Reduce Transparency
- [ ] Reduce White Point
- [ ] Magnification with follow-focus

### Phase 4: Audio accommodations (Step 11 timeframe)

- [ ] Mono Audio
- [ ] Balance L/R
- [ ] Hearing aid integration via BlueZ
- [ ] Background Sounds

### Phase 5: Switch Control (Step 10-11 timeframe)

- [ ] Switch Control system daemon
- [ ] Scanning engine (automatic, manual, point, item)
- [ ] External switch integration (Bluetooth HID, keyboard, head-tracking)
- [ ] Highlight rendering in compositor

### Phase 6: Voice Control (Step 12 timeframe, after speech-to-text lands)

- [ ] Voice Control system daemon
- [ ] On-device speech-to-text via LLP 0025
- [ ] Semantic command matching
- [ ] Numeric and grid overlay modes
- [ ] Integration with system assistant

### Phase 7: Live Captions and Sound Recognition (Step 15+ timeframe)

- [ ] Live Captions system service
- [ ] Real-time STT via LLP 0025
- [ ] Caption overlay in compositor
- [ ] Sound Recognition on audio DSP
- [ ] Notification integration

### Phase 8: Polish and Magnifier, Assistive Touch, Guided Access (Step 22+ timeframe)

- [ ] Magnifier app
- [ ] Assistive Touch
- [ ] Guided Access
- [ ] Full accessibility review of all system surfaces
- [ ] Third-party accessibility review by disabled users
- [ ] Accessibility certification readiness (Section 508, EN 301 549, WCAG 2.2)

## Open questions

1. **Third-party screen reader support.** iOS allows only Apple's VoiceOver; Android allows third-party screen readers (Jieshuo, TalkBack alternatives). Should Exposé allow third-party screen readers? Pro: user choice, innovation, specialized needs. Con: competing screen readers create inconsistency, security risk (a screen reader has enormous privilege).

2. **Braille display support.** MFi-equivalent braille display support is important for blind users who use braille. Vendor partnerships and protocol support need design. Probably Phase 4+.

3. **AAC (augmentative and alternative communication) apps.** Users who cannot speak rely on AAC apps to communicate. Exposé should provide a first-class AAC foundation, but the specific design (grid-based, symbol-based, text-based) needs research.

4. **Certification and compliance.** Section 508 (US), EN 301 549 (EU), WCAG 2.2 — Exposé should target these standards formally. What is the certification process, who certifies, how frequently?

5. **Voice control training.** Voice control works best when trained on the specific user's voice, accent, and speech patterns. On-device training is possible but requires careful design. iOS has this; Exposé should match.

6. **Accessibility reviewer relationships.** Who reviews accessibility? Charlie/the team aren't disabled users (as far as I know). Partnerships with disabled users for review, testing, and feedback are critical. This needs a plan, not hope.

7. **Apple Watch / Wear OS equivalent accessibility.** If Exposé ever ships a companion device, the accessibility story extends to that device. Out of scope for v1 but worth noting.

8. **Gesture customization.** Power users and users with specific needs may want custom gestures that don't fit the built-in accessibility features. How customizable is the gesture system? LLP 0033 has a gesture recognition model; the accessibility layer needs to integrate with it.

9. **Real-time cognitive support.** Beyond summarization and read-aloud, what features serve users with cognitive impairments? Reminders, routine assistance, step-by-step guidance — this is a large, underexplored space.

10. **Performance budget for accessibility features.** Screen reader, live captions, sound recognition, AI image description — running all of these simultaneously has a power and CPU cost. Budget per feature needs measurement.

## References

- LLP 0002: Expose OS Architecture
- LLP 0004: Architecture Principles (Principle 8: Agent-native by default)
- LLP 0006: Fonts and Text Rendering
- LLP 0008: Compositor-Native Motion
- LLP 0018: Camera Pipeline (for Magnifier)
- LLP 0021: Capability Broker and System Service Model
- LLP 0023: Agent Introspection and Automation
- LLP 0024: System Intelligent Assistant
- LLP 0025: AI Model Runtime
- LLP 0026: Audio System and Mixing Policy
- LLP 0033: Gesture Recognition
- LLP 0034: Scroll Physics
- LLP 0069: Exposé as an Agent-Native Operating System
- LLP 0070: Notifications
- **Exact RFC 0074: Accessibility as a First-Class System** — the philosophical foundation
- iOS Accessibility Framework (VoiceOver, Switch Control, Voice Control, Magnifier, etc.) — the reference implementation to match
- WCAG 2.2: https://www.w3.org/WAI/standards-guidelines/wcag/
- Section 508: https://www.section508.gov/
- EN 301 549: https://www.etsi.org/deliver/etsi_en/301500_301599/301549/
