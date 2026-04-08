# LLP 0014: Keyboard and Text Input

**Type:** RFC
**Status:** Draft
**Systems:** Compositor, Input, SDK, Security
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Related:** LLP 0002, LLP 0007, LLP 0008, LLP 0010, LLP 0013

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

However, the architecture also supports **pluggable input methods** — third-party keyboards that run as privileged Expo apps (or potentially Exact apps) on the fast rendering path. These are not second-class citizens performance-wise; they get the same scene graph integration as the system keyboard. They are, however, capability-gated (see Security section).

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
- **Field configuration:** input type (text, email, number, password, URL), autocorrect/autocapitalize hints, return key label, content type for autofill
- **Text operations:** insert, delete, replace range, set cursor, set selection, set marked text (for composing/IME)
- **Candidate bar:** suggestions displayed above the keyboard, committed on tap
- **Editor state sync:** bidirectional — the app tells the keyboard about cursor moves and programmatic text changes, the keyboard tells the app about committed text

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
- **Glide/swipe typing** supported from launch. This is table stakes — both iOS and Android have it. Users who rely on it will reject a keyboard without it.

#### Animations
- **Show/hide:** Compositor-native spring animation (LLP 0008). The app content resizes smoothly as the keyboard appears — no jumps, no black gaps.
- **Key press:** Subtle scale animation on the pressed key. Must complete within a single frame at 120Hz.

### 4. Keyboard Switching

Users must **always** have a reliable way to switch keyboards, regardless of what state the active keyboard is in. This is a safety mechanism.

- **Globe key:** A small globe icon in the bottom-left corner of every keyboard (system and third-party). Tapping it cycles to the next keyboard. Long-pressing it opens a keyboard picker showing all installed keyboards.
- **The globe key is rendered by the compositor, not the keyboard.** This is critical — a buggy or malicious third-party keyboard cannot hide or disable the switcher. The compositor owns this UI element and overlays it on top of whatever the active keyboard renders.
- **Quick cycle:** If you have 2-3 keyboards, tapping the globe cycles through them. Muscle memory for multilingual users who switch constantly.
- **Keyboard picker:** Long-press globe shows a list of all installed keyboards with their names and icons. Tap to switch. Also accessible from Settings.
- **Emergency fallback:** If the active third-party keyboard crashes or fails to render, the Input Method Manager automatically falls back to the system keyboard within 500ms. The user sees a brief flash, not a dead input field.

### 5. Dictation and Voice Input

#### The problem with built-in dictation

Every phone ships dictation, but third-party alternatives (Whispr Flow, Superwhisper, etc.) are dramatically better for many users. On iOS, these apps hack around the system by replacing the keyboard entirely or using accessibility APIs. This is fragile and creates a bad UX.

Expose should make voice input a **first-class pluggable capability**, not a hack.

#### Input Source protocol

The `InputSource` protocol generalizes text input beyond keyboards:

```
interface InputSource {
  // Metadata
  id: string;              // "com.whisprflow.dictation"
  type: "dictation" | "handwriting" | "scanning" | "custom";
  displayName: string;     // "Whispr Flow"
  icon: ImageSource;
  
  // Lifecycle
  activate(config: InputConfig): void;
  deactivate(): void;
  
  // Text delivery (same as keyboard)
  onCommitText(callback: (text: string) => void): void;
  onReplaceRange(callback: (range: Range, text: string) => void): void;
  onDeleteBackward(callback: () => void): void;
}
```

#### How dictation works

1. **Registration:** A dictation app (e.g., Whispr Flow) installs and registers as an `InputSource` of type `"dictation"` via Binder. This requires the `input_source.dictation` capability (see Security).

2. **Trigger:** Every keyboard (system and third-party) renders a **microphone button**. When the user taps it, the Input Method Manager routes the activation to the user's preferred dictation provider — not to a built-in engine.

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
CJK (Chinese, Japanese, Korean) input is architecturally different from alphabetic input:

- **Composing/marked text:** The user types phonetic input (pinyin, romaji, etc.) that appears as temporary "marked text" in the text field. This is not committed text — it's a work-in-progress that the user hasn't confirmed yet.
- **Candidate selection:** The input method shows a list of candidate characters/words. The user picks one, and only then is the text committed.
- **The Text Input Protocol must support marked text natively.** This means: `setMarkedText(text, selectionRange)`, `unmarkText()`, and tracking the marked text range in the editor state. This is not optional — it's required for CJK to work at all.

The protocol design above includes marked text support. The system keyboard's CJK implementations should use standard open-source input method engines (e.g., libpinyin for Chinese, libkkc or mozc for Japanese) rather than building from scratch.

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

#### Android compatibility layer

Android compat apps use Android's `InputMethodService` API. The compatibility layer bridges this to Expose's Input Method Manager:
- Android `EditorInfo` maps to our `TextInput.requestFocus` config
- Android `InputConnection` maps to our text operations
- The bridge adds ~1-2ms latency but is functionally complete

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

## Performance Targets

| Metric | Target | Notes |
|--------|--------|-------|
| Touch-to-character latency | < 20ms | Measured from finger contact to glyph rendered on display |
| Keyboard show animation | 250ms spring | Compositor-native, interruptible |
| Keyboard hide animation | 200ms spring | Faster than show — feels snappy |
| Key press haptic latency | < 10ms | Haptic must coincide with or slightly precede visual feedback |
| Autocorrect computation | < 5ms | Must not delay character rendering |
| Dictation activation | < 300ms | From mic button tap to recording indicator visible |
| Crash-to-fallback recovery | < 500ms | Third-party keyboard crash → system keyboard appears |

## Open Questions

1. **Emoji keyboard:** Is this a mode within the system keyboard (like iOS) or a separate input method? Leaning toward a mode within the system keyboard.

2. **Clipboard integration:** Should the keyboard show clipboard suggestions above the prediction bar (like iOS 16+)? Privacy implications — the keyboard can see clipboard contents.

3. **One-handed mode:** Support a shrunken keyboard docked left or right for large-screen devices? Probably yes, but design details TBD.

4. **System keyboard implementation language:** Rust (consistent with compositor), or an Expo/Exact app eating our own dogfood? The fast-path rendering works either way, but the development ergonomics differ. Leaning Rust for latency-critical input handling + Expo for the visual layout.

5. **Autocorrect model:** Ship a local language model, or use a traditional dictionary + rules approach? Local ML is better but increases binary size and memory usage. Could start with dictionary and upgrade.

6. **Physical keyboard support:** USB and Bluetooth keyboards. The Input Method Manager should handle this, but the protocol may need extensions for hardware key events, modifier state, etc.

7. **Accessibility:** VoiceOver/TalkBack-style screen reader interaction with the keyboard. Needs deep integration with the accessibility system (not yet designed).
