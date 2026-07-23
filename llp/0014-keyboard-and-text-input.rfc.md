# LLP 0014: Keyboard and Text Input

**Type:** RFC
**Status:** Draft
**Systems:** Compositor, Input, SDK, Security
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Revised:** 2026-07-22
**Related:** LLP 0002, LLP 0007, LLP 0008, LLP 0010, LLP 0013, LLP 0141

> **Direction note (2026-07-22, revised 2026-07-23; LLP 0141):** The system
> keyboard remains a privileged compositor surface exactly as this RFC
> decides. LLP 0141 settles the implementation question this RFC left open:
> it is built with **Exact Native** — Rust on the Exact kernel, no JavaScript
> runtime anywhere in the input path — hosted as a **compositor-embedded
> Exact kernel instance** (in the compositor process), which preserves this
> RFC's architecture-option-1 zero-IPC touch-delivery claim verbatim. The
> keyboard is not an out-of-process producer. Show/hide and gesture motion
> ride LLP 0008's compositor-native descriptors. The keyboard was the
> original motivating case for a lower-than-Expo system app tier; LLP 0141
> generalizes that reasoning to the whole shell.

## Summary

This RFC proposes the keyboard and text input architecture for Expose. The system ships with a first-party keyboard rendered as a privileged compositor surface on the fast path. Third-party keyboards are allowed but capability-gated to prevent accidental replacement and data exfiltration. A general **input source** protocol lets apps like Whispr Flow register as dictation providers that any keyboard can invoke. Autocorrect focuses on sensible spell correction rather than aggressive text expansion.

## Motivation

The keyboard is the highest-frequency interaction surface on a phone. People notice keyboard quality within seconds of picking up a new device — latency, autocorrect behavior, animation smoothness, haptic feedback. For users switching from iOS, the keyboard is the single biggest "feels wrong" risk.

Getting this right is existential for Expose:

- **Typing latency.** iOS achieves ~30ms touch-to-character. Android is historically worse. Our compositor targets <16ms touch-to-pixel, which means the keyboard can potentially beat both — but only if it renders on the fast path, not behind a Wayland buffer handoff.
- **Autocorrect muscle memory.** iOS users have years of autocorrect muscle memory. If our corrections feel unpredictable or too aggressive, switchers will hate the phone within an hour.
- **Keyboard show/hide animation.** Already identified in LLP 0008 as a compositor-native animation target and in LLP 0010 as a golden interaction. This must be frame-perfect.
- **Dictation is changing fast.** Apps like Whispr Flow are replacing built-in dictation with dramatically better AI-powered alternatives. A good input architecture should make this seamless, not fight it.
- **Security.** A keyboard sees everything you type — passwords, messages, credit card numbers. Third-party keyboard permissions are a real attack surface.

## Design

### 1. Architecture: System Surface + Pluggable Input Methods

The system keyboard is a **privileged compositor surface** — it is part of the compositor's own scene graph, rendered in the same GPU pass as the status bar, navigation bar, and app content. This is architecture option 1 from the initial discussion, chosen because:

- It guarantees the lowest possible input latency (no IPC hop for touch events)
- Keyboard show/hide animations are compositor-native (LLP 0008)
- The system keyboard is always available as a fallback — you can never get stuck

However, the architecture also supports **pluggable input methods** — third-party keyboards that run as privileged Exact or Expo apps on the fast rendering path. These get scene graph integration via shared memory (Layer 1 IPC), which is the fastest available path for out-of-process rendering. There is an honest performance asymmetry: the system keyboard is compositor-native (zero IPC for touch delivery), while third-party keyboards add one shared-memory hop (~0.5-1ms). This is a deliberate trade-off — the system keyboard gets the absolute best latency because it's the default experience, but third-party keyboards are still significantly faster than Android's IME framework. They are capability-gated (see Security section).

```
┌─────────────────────────────────────────────────┐
│                  Compositor                      │
│  ┌──────────┐  ┌──────────┐  ┌───────────────┐  │
│  │ Status   │  │   App    │  │   Keyboard    │  │
│  │ Bar      │  │ Content  │  │   Surface     │  │
│  └──────────┘  └──────────┘  └───────┬───────┘  │
│                                      │          │
│                              ┌───────┴───────┐  │
│                              │ Input Method  │  │
│                              │  Manager      │  │
│                              └───────┬───────┘  │
│                                      │          │
└──────────────────────────────────────┼──────────┘
                          ┌────────────┼────────────┐
                          │            │            │
                    ┌─────┴─────┐ ┌───┴────┐ ┌─────┴──────┐
                    │  System   │ │ Third  │ │ Dictation  │
                    │  Keyboard │ │ Party  │ │ Providers  │
                    │ (built-in)│ │ KB app │ │ (Whispr…)  │
                    └───────────┘ └────────┘ └────────────┘
```

#### Input Method Manager

The **Input Method Manager** is a compositor-level service that:

- Maintains the list of installed input methods and the user's active selection
- Routes touch events to the active keyboard
- Delivers committed text and editing operations to the focused app
- Manages keyboard show/hide lifecycle and animation
- Provides the keyboard switcher UI (see below)
- Brokers connections to dictation providers

It communicates with input method apps via the high-frequency shared-memory path (Layer 1 IPC from LLP 0013) for scene graph updates and touch events, and via Binder (Layer 2) for lifecycle and capability management.

### 2. Text Input Protocol

Apps request text input through a structured protocol. When a text field gains focus:

```
App                          Input Method Manager              Active Keyboard
 │                                    │                              │
 │── TextInput.requestFocus ─────────>│                              │
 │   { fieldType: "email",           │                              │
 │     autocorrect: true,            │                              │
 │     returnKeyType: "send",        │── ActivateKeyboard ─────────>│
 │     initialText: "…",            │   { config… }                │
 │     cursorPosition: 5 }          │                              │
 │                                    │<── KeyboardReady ────────────│
 │<── TextInput.didShow { height } ──│                              │
 │                                    │                              │
 │   (user types)                     │                              │
 │                                    │<── CommitText("h") ─────────│
 │<── TextInput.insertText("h") ─────│                              │
 │                                    │<── CommitText("i") ─────────│
 │<── TextInput.insertText("i") ─────│                              │
 │                                    │                              │
 │   (autocorrect replaces word)      │                              │
 │                                    │<── ReplaceRange(0,3,"the") ─│
 │<── TextInput.replaceRange(…) ─────│                              │
```

The protocol supports:
- **Field configuration:** input type (text, email, number, password, URL, phone), autocorrect/autocapitalize hints, return key label, content type for autofill
- **Text operations:** insert, delete, replace range, set cursor, set selection, set marked text (for composing/IME)
- **Specialized layouts:** When `fieldType` is `"phone"` or `"number"`, the Input Method Manager tells the keyboard to show a number pad layout instead of QWERTY. The system keyboard ships with built-in number pad, phone pad, email-optimized (@ and . prominent), and URL-optimized (no space bar, .com shortcut) layouts.
- **Candidate bar:** suggestions displayed above the keyboard, committed on tap
- **Editor state sync:** bidirectional — the app tells the keyboard about cursor moves and programmatic text changes, the keyboard tells the app about committed text
- **Paste handling:** Paste operations (from system clipboard) bypass the keyboard and go directly from the compositor to the app via `TextInput.replaceRange`. The active keyboard is *not* notified of paste content — this is intentional for privacy (a third-party keyboard shouldn't see what you paste). The keyboard is notified that a paste occurred (so it can update prediction state) but not the content.
- **Concurrent edit resolution:** When the app programmatically changes text (e.g., formatting, validation) while the user is typing, the Input Method Manager serializes edits through a single sequence counter. Both app and keyboard tag their edits with the last sequence number they saw. If edits arrive out of order, the Input Method Manager rebases the later edit against the current state. This is conceptually similar to OT (operational transform) but scoped to two participants, which avoids much of OT's complexity. That said, edge cases are genuinely tricky — overlapping range replacements, cursor repositioning during CJK composition, app-side validation that truncates text mid-keystroke. The implementation needs thorough fuzzing and the protocol should define a clear "conflict resolution failed, reset to app's state" fallback rather than trying to handle every possible interleaving. The keyboard receives an `onEditorStateChanged` event whenever the app modifies text, so it can update its internal model.
- **Undo/redo:** The Input Method Manager maintains an undo stack per text field session. Undo reverses the last text operation (whether from keyboard, paste, or autocorrect). Autocorrect undo (backspace after correction) is a special case of this. The undo stack is cleared when the text field loses focus.
- **Field-to-field transition:** When the user taps a different text field while the keyboard is already showing (e.g., filling out a form), the new field sends a `TextInput.requestFocus` with its config. The Input Method Manager does **not** dismiss and re-show the keyboard — it sends the keyboard an `UpdateConfig` with the new field's parameters (fieldType, autocorrect, returnKeyType, etc.). The keyboard updates its layout inline (e.g., switching from email to number pad). The old field receives `TextInput.didBlur`; the new field receives `TextInput.didFocus` with the current keyboard height. No `didHide`/`didShow` cycle, no animation — the keyboard stays up and adapts. If the field type change requires a dramatically different layout (QWERTY → number pad), the keyboard crossfades between layouts within a single frame.
- **Keyboard dismissal:** The protocol includes `TextInput.resignFocus` (app-initiated) and `InputMethod.requestDismiss` (keyboard-initiated). Dismissal triggers are: (1) the app calls `resignFocus` (e.g., user taps outside the text field), (2) the user swipes down from the **top 12dp edge of the keyboard surface** (compositor gesture — this narrow origin zone avoids conflicts with in-keyboard swipe gestures like swipe typing or swipe-to-alternate-character), (3) a system back gesture. The compositor owns the dismiss animation regardless of which path triggered it. After dismissal, the keyboard receives `onDeactivated` and the app receives `TextInput.didHide`.

### 3. System Keyboard

The built-in system keyboard is the default and the fallback. Design goals:

#### Layout and feel
- **QWERTY default** with standard iOS-style layout geometry (key sizes, spacing, key regions). Users switching from iOS should be able to type at near-normal speed immediately.
- **Haptic feedback** on every keypress. Tunable intensity in settings. This is non-negotiable for perceived quality.
- **Key pop-ups** on touch showing the character being typed. Helps accuracy, especially for new users.
- **Long-press for alternates** (accented characters, special symbols). Follow iOS conventions for alternate positions.

#### Autocorrect and prediction
- **Spell correction: yes.** Fix obvious typos ("teh" -> "the", "adn" -> "and"). Use a standard dictionary plus user-learned words.
- **Aggressive text expansion: no.** No "omw" -> "On my way!" style shortcuts by default. Users can set up their own text replacements in settings if they want them.
- **Prediction bar:** Show 3 word predictions above the keyboard. Center prediction is the autocorrect candidate (tap space to accept). Left and right are alternatives. This matches iOS behavior that switchers expect.
- **Learning:** The keyboard learns from what the user types and adjusts predictions over time. Learned data is stored locally, never leaves the device.
- **Undo autocorrect:** Tapping backspace after an autocorrection undoes it and shows the original word. This is critical — people rely on this.

#### Swipe typing
- **Glide/swipe typing** is a high-priority goal but deferred to Phase 2 (see Implementation Plan). Good swipe decoding is a hard ML/geometry problem — AOSP's implementation is tightly coupled to Android internals and can't be trivially ported. We need either a clean-room implementation, a port of an open-source swipe library, or a licensed engine. Shipping a mediocre swipe keyboard is worse than shipping no swipe and being upfront about it. Phase 1 ships without swipe; Phase 2 adds it once the core keyboard is solid.

#### Height customization
- Users can adjust keyboard height in Settings > Keyboard > Size. Three presets (compact, default, tall) plus a custom slider. Some people want a shorter keyboard for screen real estate; some want taller keys for accuracy.
- Third-party keyboards receive the user's height preference and should respect it, though they can define their own height range.

#### Animations
- **Show/hide:** Compositor-native spring animation (LLP 0008). The app content resizes smoothly as the keyboard appears — no jumps, no black gaps.
- **Key press:** Subtle scale animation on the pressed key. Must complete within a single frame at 120Hz.
- **Touch during animation:** During the show animation, the keyboard begins accepting touch input as soon as the first frame is rendered, even before the animation completes. Hit testing uses the key's *current animated position*, not its final resting position. This means a user who starts typing immediately gets correct key hits even while the keyboard is still sliding up. During the hide animation, touches on the departing keyboard are ignored — the compositor routes input to the app content being revealed beneath.
- **Landscape mode:** When the device rotates to landscape, the keyboard switches to a landscape layout — wider, shorter, with adjusted key sizing. The keyboard height customization range changes (landscape keyboards are typically 40-60% of the height of portrait keyboards). The globe key reserved region stays at 44x44 dp in the bottom-left. Landscape keyboard layout is a property of the keyboard implementation (each keyboard defines its own landscape variant), not the compositor — the compositor just provides the new surface dimensions on rotation. If a third-party keyboard doesn't provide a landscape layout, the keyboard renders at its portrait width, centered horizontally with padding on the sides — this is functional and avoids the distortion of stretched keys. The activation config includes `orientation` and `availableWidth` so keyboards can adapt.

### 4. Keyboard Switching

Users must **always** have a reliable way to switch keyboards, regardless of what state the active keyboard is in. This is a safety mechanism.

- **Globe key:** A small globe icon in the bottom-left corner of every keyboard (system and third-party). Tapping it cycles to the next keyboard. Long-pressing it opens a keyboard picker showing all installed keyboards.
- **The globe key is rendered by the compositor, not the keyboard.** This is critical — a buggy or malicious third-party keyboard cannot hide or disable the switcher. The compositor owns this UI element and overlays it on top of whatever the active keyboard renders.
- **Hidden when unnecessary:** If only one keyboard is installed (just the system keyboard, no additional languages or third-party keyboards), the globe key is not rendered and the reserved region is released. The activation config includes a `globeKeyActive: boolean` flag so keyboards know whether to leave space for it. When a second keyboard is installed or a language is added, the globe key appears on the next keyboard activation.
- **Reserved region:** When the globe key is active, the compositor reserves a **44x44 dp** region in the bottom-left corner of the keyboard surface for it. Third-party keyboards must not place interactive content in this region — it will be occluded by the compositor's overlay. The Input Method Manager reports the reserved region geometry to keyboards via the activation config so they can lay out around it. (On the system keyboard, the globe key is part of the keyboard's own layout and the compositor overlay is invisible — it only becomes visible on third-party keyboards.)
- **Quick cycle:** If you have 2-3 keyboards, tapping the globe cycles through them. Muscle memory for multilingual users who switch constantly.
- **Keyboard picker:** Long-press globe shows a list of all installed keyboards with their names and icons. Tap to switch. Also accessible from Settings.
- **Emergency fallback:** If the active third-party keyboard crashes or fails to render within the frame budget, the Input Method Manager automatically falls back to the system keyboard. Crash detection uses three signals: (1) the keyboard process exits unexpectedly, (2) the keyboard fails to submit a scene graph update within 500ms of activation, or (3) the keyboard submits frames but they fail validation (empty surface, out-of-bounds geometry). On any of these, the system keyboard is activated immediately. The user sees a brief flash and a toast notification ("Keyboard X stopped working — switched to system keyboard"), not a dead input field.

### 5. Dictation and Voice Input

#### The problem with built-in dictation

Every phone ships dictation, but third-party alternatives (Whispr Flow, Superwhisper, etc.) are dramatically better for many users. On iOS, these apps hack around the system by replacing the keyboard entirely or using accessibility APIs. This is fragile and creates a bad UX.

Expose should make voice input a **first-class pluggable capability**, not a hack.

#### Input Source protocol

The `InputSource` protocol generalizes text input beyond keyboards. The interface below is a **conceptual API** written in TypeScript for readability — the actual wire protocol is Binder transactions, with the Input Method Manager translating between the Binder transport and the callback-style API that keyboard/input source implementations see. Implementers work with the callback API; the Binder serialization is an internal detail of the Input Method Manager.

```
interface InputSource {
  // Metadata
  id: string;              // "com.whisprflow.dictation"
  type: "dictation" | "handwriting" | "scanning" | "custom";
  displayName: string;     // "Whispr Flow"
  icon: ImageSource;
  
  // Capabilities — what this source supports
  capabilities: {
    streaming: boolean;      // Can deliver partial results in real-time
    concurrent: boolean;     // Can operate alongside visible keyboard
    customUI: boolean;       // Wants to render its own UI in keyboard surface
  };
  
  // Lifecycle
  activate(config: InputConfig): void;
  deactivate(): void;
  
  // Text delivery (same as keyboard)
  onCommitText(callback: (text: string) => void): void;
  onReplaceRange(callback: (range: Range, text: string) => void): void;
  onDeleteBackward(callback: () => void): void;
  
  // Streaming — for real-time transcription
  // Partial results are always provisional: displayed with distinct styling
  // (e.g., gray text) and replaced entirely on each update. Only
  // onCommitText produces finalized text. The flow is:
  //   onPartialResult("Hel") → onPartialResult("Hello wo") → onCommitText("Hello world.")
  onPartialResult(callback: (text: string) => void): void;
  
  // State signaling
  onStateChanged(callback: (state: InputSourceState) => void): void;
  // States: "idle" | "listening" | "processing" | "error"
}
```

#### Concurrent mode

Some input sources (notably Whispr Flow's "always listening" mode) want to operate **alongside** the visible keyboard rather than replacing it. When `capabilities.concurrent` is true and the user enables concurrent mode:

- The keyboard remains visible and functional
- The dictation provider runs in the background, streaming partial results
- Committed text from dictation appears in the text field just like typed text
- The user can seamlessly switch between typing and speaking mid-sentence
- The Input Method Manager handles interleaving: if the user is typing and dictation commits text simultaneously, typing takes priority and dictation text is buffered until the user pauses. "Pause" is detected by a configurable idle timeout after the last keystroke — default 800ms. The dictation provider can negotiate a different threshold via `InputConfig.concurrentIdleMs`. Too short (<400ms) and dictation text interrupts mid-word; too long (>1500ms) and dictation feels laggy. The default should feel natural for most users without configuration.

#### How dictation works

1. **Registration:** A dictation app (e.g., Whispr Flow) installs and registers as an `InputSource` of type `"dictation"` via Binder. This requires the `input_source.dictation` capability (see Security).

2. **Trigger:** The system keyboard renders a **microphone button** that activates the user's preferred dictation provider. Third-party keyboards *can* render their own mic button (the Input Method Manager provides an API for it), but they aren't required to. If the active keyboard doesn't provide a dictation trigger **and** the user has a dictation provider installed, the **compositor renders a floating mic button** above the keyboard's top-right corner as a fallback — similar to how the globe key works. The fallback mic button only appears when there's a registered dictation provider; it doesn't show on keyboards that have no dictation to trigger, avoiding visual clutter.

3. **UI:** The dictation provider can render its own UI in the keyboard surface area (waveform visualization, language indicator, etc.). The compositor gives it the same surface dimensions as the keyboard.

4. **Text delivery:** The dictation provider commits text through the same `InputSource` protocol. From the app's perspective, it doesn't matter whether text came from typing or dictation — the same `TextInput` events arrive.

5. **Inline dictation:** For providers that support it (Whispr Flow does), dictation can happen inline — the user speaks, and text appears in the field in real-time, with corrections applied as context accumulates. The protocol supports `replaceRange` for this.

This architecture means:
- Whispr Flow works great out of the box — install, grant capability, it's your dictation provider everywhere
- The system keyboard doesn't need to ship its own dictation engine (though it can ship a basic one as fallback)
- Future input methods (handwriting, camera OCR, etc.) plug in the same way

### 6. Multi-Language and CJK Input

Multi-language support needs to be considered from day one, even if the initial implementation focuses on English.

#### Language switching
- Users can install multiple language keyboards and switch between them via the globe key
- Each language keyboard can have its own layout, autocorrect dictionary, and prediction model
- The system keyboard ships with a reasonable set of languages at launch (English, Spanish, French, German, Portuguese, Japanese, Chinese, Korean at minimum)

#### CJK composition
CJK (Chinese, Japanese, Korean) input is architecturally different from alphabetic input and has specific requirements that must be designed for from the start, not bolted on later.

##### Marked text (composing)
- The user types phonetic input (pinyin, romaji, hangul jamo, etc.) that appears as temporary "marked text" in the text field. This is not committed text — it's a work-in-progress that the user hasn't confirmed yet.
- **The Text Input Protocol must support marked text natively.** This means: `setMarkedText(text, selectionRange)`, `unmarkText()`, and tracking the marked text range in the editor state. This is not optional — it's required for CJK to work at all.
- Marked text must be visually distinct (typically underlined) and apps must not treat it as committed content. The Expo SDK's `<TextInput>` handles this automatically.

##### Candidate selection
- The input method shows a list of candidate characters/words. The user picks one, and only then is the text committed.
- **Candidate window positioning:** Candidates appear in a bar above the keyboard (same position as the prediction bar for alphabetic input). For inline candidate display (some Japanese IMEs prefer this), candidates can also appear in a floating window anchored to the marked text. This requires the compositor to support a **secondary overlay surface** that the keyboard controls, positioned in the app's rendering area above the keyboard — a non-trivial compositor feature. For Phase 3 launch, the candidate bar above the keyboard is sufficient; the floating inline window can be added as a compositor enhancement later. The Input Method Manager provides a positioning API (`requestCandidateOverlay(anchorRect)`) that returns whether the compositor supports it, so keyboards can fall back gracefully.
- **Multi-page navigation:** Candidate lists can be long (hundreds of candidates for common pinyin). The candidate bar supports horizontal scrolling with pagination. Swipe left/right to page through candidates.
- **Fuzzy matching:** Chinese pinyin input supports fuzzy matching (e.g., "zh" ↔ "z", "ch" ↔ "c", "sh" ↔ "s") because many users type imprecise pinyin. The input engine must support configurable fuzzy rules.

##### Chinese input specifics
- **Pinyin:** Primary input method. Use libpinyin or similar open-source engine. Must support full pinyin, abbreviated pinyin (first letters), and mixed input (Chinese + English without switching).
- **Handwriting:** Handwriting recognition is widely used for Chinese, especially by older users. This should be an `InputSource` of type `"handwriting"` — a natural fit for the pluggable architecture. The system can ship a basic handwriting recognizer or defer to third-party providers. The keyboard surface becomes a drawing canvas when handwriting mode is active.
- **Stroke input:** An alternative to pinyin used by some users. Lower priority but the architecture supports it as another input method.

##### Japanese input specifics
- **Romaji → kana → kanji conversion.** The user types romaji, it converts to hiragana (marked text), then the user selects kanji conversion from candidates. This is a multi-stage composition process.
- **Flick input:** A popular mobile-specific input method where the user flicks in different directions on a kana key to select variants. The system keyboard should support this layout in addition to romaji QWERTY.
- Use mozc (Google's open-source Japanese IME engine) or libkkc for the conversion backend.

##### Korean input specifics
- **Hangul jamo composition.** Individual jamo (consonants and vowels) are combined into syllable blocks in real-time as the user types. This is a real-time composition that happens at the character level, not the word level.
- The standard 2-bul (두벌식) layout is the default. 3-bul (세벌식) as an option.

##### Open-source IME engines
The system keyboard's CJK implementations should use standard open-source input method engines rather than building from scratch:
- **Chinese:** libpinyin, rime (highly configurable)
- **Japanese:** mozc, libkkc
- **Korean:** libhangul

These engines are mature and well-tested. ~~They run as libraries within the keyboard process, not as separate services — no additional IPC latency for candidate lookups.~~ **Revised under LLP 0141's fault model (2026-07-23):** third-party native libraries never run in the compositor process, so with the keyboard's render/input surface compositor-embedded, IME engines run in an isolated, restartable IME service. Candidate lookup crosses one IPC boundary; key-touch delivery does not (the zero-IPC claim covers touch → key commit, and candidate generation is already asynchronous to the keypress fast path). The latency budget for candidate lookup moves to the per-surface disposition table.

### 7. Security and Privacy

#### The threat model

A keyboard sees everything typed, including passwords, credit cards, messages, and search queries. A malicious keyboard is a perfect keylogger. Third-party keyboards must be treated as high-privilege, high-risk.

#### Capability model

Third-party keyboards require two capability grants:

1. **`input_method.keyboard`** — Permission to act as a keyboard. Granted when the user explicitly enables the keyboard in Settings > Keyboard > Manage Keyboards. This follows the iOS model: you don't accidentally enable a third-party keyboard.

2. **`input_method.network`** — Permission for the keyboard to access the network. **Denied by default.** A keyboard that doesn't need cloud features works fine without network access. A keyboard that wants to sync learned words, use cloud prediction, or phone home must request this separately, and the user sees a clear warning:

   > "This keyboard can send everything you type to the internet. Only allow this if you trust the developer."

This two-tier model means:
- A simple custom keyboard (e.g., one-handed layout, emoji board) works without network access and poses minimal risk
- A cloud-powered keyboard (Grammarly, etc.) can request network access with informed consent
- The user has clear, granular control

#### Password fields

When a password field is focused (`fieldType: "password"` or `secureTextEntry: true`), the Input Method Manager **automatically switches to the system keyboard** regardless of the user's default. Third-party keyboards never see password input. This matches iOS behavior and closes the most obvious attack vector.

Third-party keyboards receive an `onDeactivatedForSecurity` event so they can update their UI appropriately.

**Exception: credential managers.** Password managers (1Password, Bitwarden, etc.) need to autofill credentials into password fields. These apps don't operate as keyboards — they use the system's autofill protocol (separate from the text input protocol). However, some credential managers offer keyboard extensions for platforms without a strong autofill API. On Expose, the preferred path is the autofill API, not a keyboard extension. If a credential manager does ship a keyboard extension, it can request the **`input_method.credentials`** capability, which allows it to remain active on password fields. This capability requires:
- The app must be a verified credential manager. Verification is based on code signing with a well-known identity (the developer's public key is in a public registry), not Expose team approval — we don't want to be a gatekeeper. Any developer can ship a credential manager; the registry is for user trust signals ("this is really 1Password"), not permission gating.
- The user must explicitly grant `input_method.credentials` in Settings, with a clear warning
- The credential manager keyboard can push text to the password field (autofill via `commitText`), but the Input Method Manager enforces a read barrier: `onEditorStateChanged` events are suppressed, and the field's current text content is never shared with the keyboard. The keyboard still receives touch events (it needs them to render its own key layout), but it has no visibility into what the user has manually typed. It operates write-only.

This is a narrow exception. The vast majority of third-party keyboards should never need `input_method.credentials`. The preferred path for credential managers on Expose is the system autofill API (separate from the text input protocol), not a keyboard extension.

#### Dictation provider permissions

Dictation providers require:
- **`input_source.dictation`** — Permission to act as a dictation source
- **`microphone`** — Permission to access the microphone (standard capability)
- **`input_method.network`** — Almost always needed (for cloud speech recognition), same warning as keyboards

### 8. Integration with Apps

#### Expo SDK

Expo apps use the standard `<TextInput>` component, which maps to the Text Input Protocol:

```jsx
<TextInput
  keyboardType="email-address"    // → fieldType in protocol
  autoCorrect={true}              // → autocorrect hint
  returnKeyType="send"            // → return key label
  onChangeText={text => …}       // ← receives committed text
/>
```

Expo apps get text input for free — the SDK handles the protocol. No app-level keyboard code needed.

#### React to keyboard visibility

Apps need to know the keyboard height to adjust their layout. The compositor broadcasts keyboard geometry changes, and the Expo SDK exposes this as:

```jsx
import { useKeyboardHeight } from 'expo';

function ChatInput() {
  const keyboardHeight = useKeyboardHeight(); // animated value
  return <View style={{ paddingBottom: keyboardHeight }}>…</View>;
}
```

The height value is an animated value that tracks the compositor's keyboard animation — no layout jumps.

For the common case (push content up when keyboard appears), the SDK also provides a higher-level component:

```jsx
import { KeyboardAvoidingView } from 'expo';

function ChatScreen() {
  return (
    <KeyboardAvoidingView style={{ flex: 1 }}>
      <MessageList />
      <ChatInput />
    </KeyboardAvoidingView>
  );
}
```

`KeyboardAvoidingView` handles the layout adjustment automatically. The `useKeyboardHeight` hook is for custom layouts that need direct access to the animated height value.

## Performance Targets

| Metric | Target | Notes |
|--------|--------|-------|
| Touch-to-character latency | < 20ms | Measured from finger contact to glyph rendered on display |
| Keyboard show animation | 250ms spring | Compositor-native, interruptible |
| Keyboard hide animation | 200ms spring | Faster than show — feels snappy |
| Key press haptic latency | < 10ms | Haptic must coincide with or slightly precede visual feedback. **Needs hardware validation** — see Open Questions #6 |
| Autocorrect computation | < 5ms | Must not delay character rendering |
| Dictation activation | < 300ms | From mic button tap to recording indicator visible |
| Crash-to-fallback recovery | < 500ms | Third-party keyboard crash → system keyboard appears |

## Alternatives Considered

### Architecture option 2: Keyboard as a privileged Expo/Exact app (no system surface)

In this model, the system keyboard is itself an Expo app running on the fast rendering path — not a compositor-native surface. Third-party keyboards get the exact same integration. The compositor just composites whatever the active keyboard app renders.

**Pros:** Truly dogfooding our own app framework. Simpler compositor (doesn't need to know about keyboard internals). More natural path to third-party keyboard parity.

**Cons:** Adds at least one IPC hop for touch event delivery (compositor → keyboard app → committed text → compositor → app). Even on the fast shared-memory path, this risks adding 1-3ms to touch-to-character latency — a meaningful fraction of our <20ms budget. The system keyboard can never be "just an app" anyway because it must be the crash fallback, must handle password fields, and must render the globe key. Pretending it's a regular app creates a leaky abstraction.

**Why rejected:** Latency. The keyboard is the single most latency-sensitive UI element on the phone. Every extra hop matters. The system keyboard rendering as a compositor surface gives us the best shot at beating iOS on typing feel. Third-party keyboards can still get fast-path access — they just go through the Input Method Manager protocol rather than being compositor-native.

### Architecture option 3: Full Android-style IME framework

A complete abstraction layer — `InputMethodService` equivalent — where the keyboard is a fully decoupled service with a standardized interface. The system keyboard and third-party keyboards are architecturally identical.

**Pros:** Maximum flexibility. Clean separation. Well-understood design (Android has shipped this for 15+ years).

**Cons:** Android's IME framework is a major source of input latency. The abstraction layer adds marshalling, IPC, and synchronization overhead. It also makes compositor-native keyboard animations harder (the compositor doesn't own the keyboard surface, so coordinating show/hide with app layout requires cross-process negotiation). Android's IME framework is also extremely complex — `InputConnection` has dozens of methods, many with subtle behavioral contracts that are poorly documented and inconsistently implemented across apps.

**Why rejected:** Complexity and latency. We'd be recreating one of Android's worst architectural pain points. The pluggable input method protocol in option 1 gives us the extensibility we need without the full abstraction tax.

## Implementation Plan

### Phase 1: Core keyboard and text input (ship target)

The minimum viable keyboard that lets people actually use the phone.

1. **Text Input Protocol** — Define the Binder interface and shared-memory layout for text input. Implement the Input Method Manager as a compositor-level service.
2. **System keyboard: English QWERTY** — Key layout, touch handling, key pop-ups, haptic feedback. No autocorrect, no prediction — just a keyboard that reliably turns touches into characters.
3. **Secure text entry** — Password field handling: disable autocorrect and prediction, show each character briefly (~1s) then replace with a dot, suppress the candidate bar. This is basic `fieldType: "password"` behavior, distinct from Phase 2's auto-switch-to-system-keyboard security feature.
4. **Keyboard show/hide animation** — Compositor-native spring animation. App layout adjustment via `useKeyboardHeight`.
5. **Basic autocorrect + prediction** — Dictionary-based spell correction and 3-word prediction bar. Undo-autocorrect on backspace.
6. **Number pad / phone pad / email layouts** — Specialized layouts for non-text field types.

**Exit criteria:** A user can type an email, enter a password, fill out a form, and send a text message without wanting to throw the phone.

### Phase 2: Input extensibility

Make the keyboard ecosystem work.

7. **Third-party keyboard protocol** — Define the Input Method API for Expo/Exact apps. Implement capability grants (`input_method.keyboard`, `input_method.network`).
8. **Globe key and keyboard switching** — Compositor-rendered globe key, keyboard picker, emergency fallback.
9. **Swipe typing** — Either clean-room implementation, open-source port, or licensed engine. Evaluate options during Phase 1.
10. **InputSource protocol + dictation** — Define the InputSource API. Implement compositor fallback mic button. Enable Whispr Flow-style providers.
11. **Password field security** — Auto-switch to system keyboard. Credential manager exception.

**Exit criteria:** A third-party keyboard can be installed, enabled, and used. Whispr Flow can register as a dictation provider and work system-wide.

### Phase 3: International and CJK

12. **Multi-language keyboards** — Additional QWERTY layouts (Spanish, French, German, Portuguese). Language-specific autocorrect dictionaries.
13. **Chinese input** — Pinyin via libpinyin or rime. Candidate bar with multi-page navigation. Fuzzy matching.
14. **Japanese input** — Romaji + flick input layouts. Mozc backend for kana→kanji conversion.
15. **Korean input** — Hangul jamo composition. 2-bul layout.
16. **Handwriting input source** — Drawing canvas mode for CJK handwriting recognition.

**Exit criteria:** A user in Beijing, Tokyo, or Seoul can use the phone as their daily driver.

### Phase 4: Polish and advanced features

17. **Keyboard height customization** — Compact/default/tall presets + custom slider.
18. **One-handed mode** — Shrunken keyboard docked left or right.
19. **Concurrent dictation** — Whispr Flow "always listening" mode alongside visible keyboard.
20. **Clipboard suggestions** — Show recent clipboard content above prediction bar (with privacy controls).
21. **Local ML prediction** — Upgrade from dictionary-based to on-device language model.

### Dependencies

- Phase 1 depends on: compositor scene graph (LLP 0007/0008), Binder IPC (LLP 0013), Skia text rendering (LLP 0003)
- Phase 2 depends on: capability system (LLP 0002 §Security), app installation/lifecycle
- Phase 3 depends on: Phase 1 keyboard being stable, Phase 2 globe key (item 8) for language switching. If Phase 3 ships before Phase 2 is complete, an interim language switch can use long-press on the space bar (common pattern — GBoard and iOS both support this).
- Phase 4 items are independent of each other and can be reordered

## Open Questions

1. **Emoji keyboard:** Is this a mode within the system keyboard (like iOS) or a separate input method? Leaning toward a mode within the system keyboard.

2. **System keyboard implementation language:** ~~Rust (consistent with compositor), or an Expo/Exact app eating our own dogfood?~~ **Resolved by LLP 0141 (2026-07-23):** Rust on the Exact kernel (Exact Native), hosted as a compositor-embedded kernel instance — latency-critical input handling and the visual layer in the same no-JS surface. The split "Rust input + Expo visual layout" option is withdrawn.

3. **Physical keyboard support:** USB and Bluetooth keyboards. The Input Method Manager should handle this, but the protocol may need extensions for hardware key events, modifier state, etc. Needs consideration for: key repeat, modifier state tracking (shift/ctrl/alt/meta), shortcut handling (Cmd+C/V/Z etc.), and whether physical keyboard input bypasses the software keyboard entirely or routes through the same Input Method Manager.

4. **Accessibility:** VoiceOver/TalkBack-style screen reader interaction with the keyboard. Needs deep integration with the accessibility system (not yet designed). Key concerns: announcing key presses, navigating the keyboard grid with swipe gestures, reading prediction candidates, announcing autocorrections.

5. **Swipe typing engine:** Need to evaluate options during Phase 1. Candidates: (a) clean-room implementation using open research (computationally expensive to get right), (b) port an open-source engine (limited good options), (c) license a commercial engine (cost, dependency). This is a meaningful R&D question.

6. **Haptic driver:** Need to validate that <10ms haptic latency is achievable on Nothing Phone and Pixel hardware through mainline Linux's input subsystem, or whether we need a custom HAL/driver. Android achieves this via a custom HAL; on mainline Linux the haptic path goes through the input subsystem (ff-memless), which may add latency. Should be investigated early in Phase 1 since it affects perceived keyboard quality.

7. **Autofill UI and keyboard interaction:** The security section references "the system autofill API" as the preferred path for credential managers, but this API isn't defined in any LLP yet. Key question: where does autofill UI appear relative to the keyboard? As a bar above the prediction bar? A floating popup anchored to the text field? Inside the keyboard surface? This is a significant adjacent UX surface. Needs its own LLP or a section in the system services architecture (LLP 0002).

8. **Learned dictionary import from iOS.** For users switching from iPhone, their personal dictionary and text replacements represent years of training. iOS allows exporting text replacements (Settings > General > Keyboard > Text Replacement, shareable via sync) but not the learned prediction model. We should support importing iOS text replacements at minimum. The learned prediction model is harder — iOS doesn't export it, so users start from scratch. The keyboard should learn fast enough that this isn't painful (aggressive early learning, settling down over time). Worth investigating whether there's a way to bootstrap from message history or other on-device text if the user opts in.
