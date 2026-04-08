# LLP 0033: Gesture Recognition

**Type:** RFC
**Status:** Draft
**Systems:** Input, Compositor, SDK, Runtime
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Revised:** 2026-04-08
**Related:** LLP 0002, LLP 0007, LLP 0008, LLP 0010, LLP 0014, LLP 0030, LLP 0034

## Summary

This RFC proposes that Expose should provide **gesture recognition as an OS-level primitive** — a composable, declarative system for recognizing touch gestures that is shared by the compositor, system UI, and apps. Rather than leaving gesture recognition to per-app libraries or framework-level hacks, Expose should define a unified gesture recognizer model with **compositor-compiled recognizers for system gestures and the standard app gesture DSL**, plus **app-local custom recognizers** for cases that cannot be expressed declaratively. Arbitration happens in the compositor, committed callbacks are mirrored to the app runtime with explicit preview APIs for speculative visuals, and direct-manipulation motion starts immediately rather than waiting on a buffered arbitration window.

The design draws primarily from iOS's `UIGestureRecognizer` architecture (the best shipping gesture system on any platform), with ideas from Android's predictive back gesture, Palm/webOS's system-level gesture areas, and the broader research on touch prediction.

## Motivation

Gesture recognition is one of those things that seems simple until you try to make it feel right. Every touch interaction beyond a basic tap involves recognizing *what the user intends* from a stream of touch points — is this a scroll or a swipe? A tap or a long press? A pinch or a two-finger pan? Getting these judgments wrong, or getting them right but too late, makes the entire device feel broken.

### Why this must be an OS primitive

**1. Gesture arbitration crosses app boundaries.** When the user swipes from the left edge of the screen, is that the system back gesture or an in-app drawer open? The answer depends on context, and resolving it requires coordination between the compositor and the app. If gesture recognition lives entirely in the app, the system gesture either always wins (frustrating for apps) or always loses (frustrating for users). iOS solves this with `UIScreenEdgePanGestureRecognizer` and system gesture priority — a system-level concept, not an app-level one.

**2. Gesture-driven animations need to start before recognition completes.** LLP 0008 establishes that the compositor owns motion. But motion often begins *during* gesture recognition — the user starts dragging and the view should follow their finger immediately, before the system has decided whether this is a pan or a swipe. The gesture recognizer and the animation system need to be tightly coupled, which is hard if they live in different layers.

**3. Consistency across apps.** If every app implements its own scroll physics, its own swipe-to-dismiss threshold, its own long-press duration — the platform feels incoherent. iOS feels cohesive partly because `UIGestureRecognizer` enforces consistent recognition parameters across all apps. Android feels less cohesive partly because `GestureDetector` is a suggestion, not a constraint.

**4. Expo controls both sides.** Expose controls the compositor and the primary app framework. This means we can build a gesture system that is impossible on stock Android or iOS: one where the app's declarative gesture descriptions compile down to recognizers that the compositor can reason about *before* dispatching touch events to the app. This is the gesture equivalent of LLP 0008's insight that the compositor should own motion.

### What's wrong with existing approaches

**iOS (good, not great):** `UIGestureRecognizer` is the best shipping gesture system. Its state machine model, failure requirements, and simultaneous recognition are well-designed. But it has limitations: recognizers are imperative objects attached to views, not declarative descriptions. The system can't inspect an app's gesture configuration ahead of time. And the conflict resolution between system and app gestures (the `UIScreenEdgePanGestureRecognizer` priority system) is ad-hoc rather than principled.

**Android (mediocre):** `GestureDetector` and `ScaleGestureDetector` are utility classes, not a coherent system. Touch dispatch through `onInterceptTouchEvent` / `onTouchEvent` is notoriously confusing and error-prone. The view hierarchy does double duty as the gesture arbitration tree, which creates coupling between layout and input handling. Android's predictive back gesture is a more recent, better-designed addition — but it's bolted on, not integrated.

**React Native / Expo (library-level):** `react-native-gesture-handler` by Software Mansion is excellent for what it is — a library that provides iOS-style gesture recognition in React Native. But it operates above the native layer. It can't participate in system gesture arbitration, can't benefit from compositor-level touch prediction, and can't guarantee consistent physics across all apps. On Expose, we can make `react-native-gesture-handler`'s concepts native.

## Design

### Core model: Recognizers, States, and Arbitration

The gesture system has three layers:

```
┌─────────────────────────────────────────────────────┐
│                    Arbitration                       │
│  Resolves conflicts between competing recognizers    │
│  across system, app, and nested view boundaries      │
├─────────────────────────────────────────────────────┤
│                   Recognizers                        │
│  State machines that consume touch events and        │
│  emit gesture states (began, changed, ended, etc.)   │
├─────────────────────────────────────────────────────┤
│                  Touch Dispatch                      │
│  Delivers raw touch events from the input driver     │
│  to the compositor and then to recognizers           │
└─────────────────────────────────────────────────────┘
```

### 1. Touch Dispatch

Touch events flow from the kernel input driver through the compositor before reaching any recognizer.

**Touch event structure:**

```
TouchEvent {
  id: u32               // Stable identifier for this finger/pointer
  phase: Down | Move | Up | Cancel
  position: Point       // Screen coordinates
  timestamp: Instant    // Kernel-level timestamp, not delivery time
  pressure: f32         // 0.0–1.0 if available, 0.5 default
  radius: Size          // Touch contact area
  predicted: bool       // True if this is a predicted future position
}
```

**Delivery order:**

1. Kernel delivers touch events to the compositor's input thread
2. The first `Down` sample for a new gesture arena starts an interaction timeline per LLP 0030 and latches a hit-test chain for that pointer
3. Compositor performs hit testing against the scene graph to determine which surface(s) and recognizers are in that chain
4. System recognizers and eligible app recognizer kernels receive the touch stream immediately, from outermost (system) to innermost (app view)
5. The app runtime receives an immediate low-latency mirror of the stream for explicit preview observers and app-local recognizers
6. Arbitration resolves which recognizers may transition out of `Possible`; losing recognizers are cancelled, but raw delivery is never withheld pending arbitration

This is deliberately modeled on iOS's touch delivery, which delivers to all potentially interested recognizers simultaneously rather than Android's top-down interception model. Simultaneous delivery is essential for gesture arbitration — you can't decide which recognizer should win until they've all had a chance to evaluate the touch sequence.

**Touch-target latching:** A pointer's hit-test chain is fixed on `Down` and remains fixed until `Up` or `Cancel`. The system does not re-hit-test active touches under a moving finger on every frame, even if compositor-driven transforms move content underneath it. A winning recognizer may capture subsequent samples within the latched chain, but retargeting outside that chain is forbidden. A new finger starts a new latched chain.

**Preview vs. committed delivery:** App-visible gesture delivery has two phases. During an unresolved system/app conflict, the app may receive **preview** samples and preview recognizer updates, but these are explicitly revocable. Preview delivery may drive reversible visual affordances only. It must not trigger navigation, selection changes, network work, durable state mutation, analytics emission, haptics, or other irreversible side effects. Once arbitration commits ownership to the app recognizer, the runtime receives **committed** recognizer state and ordinary callbacks may run.

**Gesture arenas:** Individual pointers are latched independently, but recognizers compete in **gesture arenas** rather than as isolated fingers. The first pointer creates an arena rooted at the deepest gesture scope in its latched chain. That arena carries a single interaction id, deadline set, and trace context for LLP 0030. Additional pointers may join that arena only if they land within the same app surface and share a common gesture scope; when they do, they inherit the existing interaction timeline rather than starting a new one. Built-in multi-touch recognizers such as Pinch and Rotation may only activate from pointers in the same arena. Pointers from different surfaces, windows, or unrelated subtrees never merge into one app gesture; they create separate arenas or are ignored for that recognizer. When an arena is cancelled or committed, that decision applies to all participating pointers together.

**Touch prediction:** The compositor should generate predicted touch positions based on velocity and acceleration of recent touch points. Predicted events (marked `predicted: true`) are delivered ahead of actual events and allow recognizers and animations to react with lower apparent latency. Predicted positions are replaced by actual positions as they arrive. However, predicted events are **advisory only**: they may drive speculative visuals and smoothing, but they may not by themselves advance a recognizer's semantic state, satisfy a timeout, win arbitration, emit callbacks, or trigger cancellation of another recognizer. Only real samples can do that. iOS has done this since iOS 9 (`UITouch.predictedTouches`); Android added it later. We should have it from day one.

### 2. Recognizer State Machine

Every gesture recognizer is a state machine with the following states:

```
         ┌──────────┐
         │ Possible  │ ← Initial state for every touch sequence
         └────┬─────┘
              │
     ┌────────┴────────┐
     │                  │
     ▼                  ▼
┌─────────┐       ┌──────────┐
│ Failed   │       │  Began    │ ← Continuous gestures (pan, pinch, rotation)
└─────────┘       └────┬─────┘
                       │
                       ▼
                  ┌──────────┐
                  │ Changed   │ ← Updated on each touch move
                  └────┬─────┘
                       │
              ┌────────┴────────┐
              │                  │
              ▼                  ▼
         ┌─────────┐      ┌───────────┐
         │  Ended   │      │ Cancelled  │
         └─────────┘      └───────────┘


         ┌──────────┐
         │ Possible  │
         └────┬─────┘
              │
     ┌────────┴────────┐
     │                  │
     ▼                  ▼
┌─────────┐       ┌────────────┐
│ Failed   │       │ Recognized  │ ← Discrete gestures (tap, swipe)
└─────────┘       └────────────┘
```

**Continuous gestures** (pan, pinch, rotation, long press) transition through `Began → Changed → Ended/Cancelled` and report incremental updates.

**Discrete gestures** (tap, swipe) go directly from `Possible` to `Recognized` or `Failed` — they report a single event, not a stream.

This is the iOS model and it's the right one. The state machine makes it possible to reason about gesture lifecycle programmatically, which is essential for arbitration and for coupling gestures to animations.

### 3. Built-in Recognizer Types

Expose should ship the following recognizers as OS-level primitives:

| Recognizer | Type | Description |
|-----------|------|-------------|
| **Tap** | Discrete | Single tap, double tap, or N-tap. Configurable required number of taps and fingers. |
| **Long Press** | Continuous | Touch held in place beyond a duration threshold. Begins after threshold, ends on lift. |
| **Pan** | Continuous | One or more fingers dragging. Reports translation delta. Configurable minimum distance before recognition. |
| **Swipe** | Discrete | Quick directional movement. Configurable direction (up/down/left/right) and velocity threshold. |
| **Pinch** | Continuous | Two-finger scale gesture. Reports scale factor relative to initial distance. |
| **Rotation** | Continuous | Two-finger rotation. Reports angle delta in radians. |
| **Edge Pan** | Continuous | Pan that begins within a system-defined edge region. Used for system back gesture, app drawer, etc. |

Each recognizer exposes its configuration as declarative properties:

```
PanRecognizer {
  min_fingers: 1
  max_fingers: 2
  min_distance: 10.0    // points before recognition begins
  direction_lock: None | Horizontal | Vertical  // restrict to axis after initial movement
}

TapRecognizer {
  required_taps: 1
  required_fingers: 1
  max_duration: 300ms   // max time for all taps to complete
  max_movement: 10.0    // max finger movement allowed during tap
}
```

Apps can also define **custom recognizers**, but those are intentionally a lower tier than the built-ins. Built-in recognizers should cover 95%+ of use cases.

Hover and other non-contact stylus behaviors are deferred from the built-in set for now. They require a dedicated non-contact pointer event model rather than the contact-oriented `TouchEvent` defined above, and are treated as part of the stylus-specific work in Phase 4.

#### Execution boundary

Expose uses three recognizer tiers:

- **Tier A: system recognizers** run entirely in the compositor. These are the cross-app and platform-defining gestures from LLP 0008.
- **Tier B: declarative app recognizers** are built from the standard SDK gesture DSL and compile to compositor recognition kernels. These participate fully in system/app arbitration and can drive compositor-owned motion through predeclared bindings. Their committed state changes are mirrored to the app runtime, and preview updates are available through explicit preview APIs.
- **Tier C: app-local custom recognizers** run in the app process. They can observe the delivered touch stream and implement app-specific semantics that the standard DSL cannot express, but they do **not** block system gestures, do not participate in cross-boundary arbitration, and do not sit on the frame-critical path. Their outputs are advisory until the enclosing gesture arena is committed to the app side.

This boundary is deliberate. The compositor owns gesture arbitration, timing, and direct-manipulation motion. The app runtime owns semantic side effects and bespoke logic. If the app stalls, Tier A and Tier B recognizers continue from the last committed state just like compositor-owned motion in LLP 0008.

**Tier C commit promotion:** Custom recognizers are allowed to process preview samples continuously and maintain tentative internal state during unresolved conflicts. If the arena is later committed to the app side, that tentative state is promoted rather than restarted. Continuous recognizers begin committed delivery from their current state snapshot and continue normally from there; discrete recognizers may emit a single committed recognition if their condition is still satisfied by the real sample history. If the arena is cancelled, all tentative Tier C state is discarded and no committed callbacks fire. Timing and velocity calculations always use the original sample timestamps, not the later commit time.

### 4. Arbitration

Arbitration is the hard part. When multiple recognizers are interested in the same touch sequence, the system must decide which one wins — and it must decide fast enough that the user never perceives hesitation.

#### Arbitration rules

Recognizers declare relationships with each other:

**Failure requirement:** "Don't recognize me until this other recognizer has failed." Classic example: single-tap waits for double-tap to fail. Without this, double-tap would always fire two single-taps first.

```
single_tap.require_failure(double_tap)
```

**Simultaneous recognition:** "Allow me to recognize alongside this other recognizer." Example: pinch and rotation can be recognized simultaneously for a combined scale+rotate gesture.

```
pinch.allow_simultaneous(rotation)
```

**Priority:** "If both of us could recognize, prefer me." System gestures always have higher priority than app gestures. Within an app, recognizers closer to the root of the view hierarchy have higher priority by default (can be overridden), **except** for built-in scroll-region arbitration, which uses the innermost-first transfer model defined in LLP 0034.

Apps may not declare direct dependency edges against system recognizers via `require_failure`, `allow_simultaneous`, or similar APIs. Cross-boundary coordination must happen through standardized deferral and exclusion policies, not by naming specific platform recognizers in app code.

#### System gesture priority

System gestures (defined in LLP 0008) always win over app gestures. This is non-negotiable — the user must always be able to swipe home, pull down notifications, or go back.

However, system gestures should be **deferrable**, not just preemptive. The back gesture from the screen edge is a good example:

1. User touches near the left edge
2. The edge-pan recognizer and the app's pan recognizer both enter `Possible`
3. If the touch moves horizontally (toward center): the edge-pan recognizer wins, the app's recognizer is cancelled
4. If the touch moves vertically (scroll): the edge-pan recognizer fails, the app's recognizer proceeds

This deferred recognition lets apps use edge regions for their own gestures (map panning, carousel swiping) while still guaranteeing system gestures work. iOS does this well. Android's back gesture originally did not — it just swallowed edge touches — and was widely criticized for it.

**Edge exclusion zones:** Apps can request that specific regions near the screen edge be excluded from system gesture recognition. The system grants this selectively — full-screen games and drawing apps may get wider exclusion, but no app can fully disable system gestures. This matches iOS's `preferredScreenEdgesDeferringSystemGestures`.

#### Compositor-level arbitration

For system gestures, arbitration runs in the compositor itself — no round-trip to the app. The compositor knows the registered system recognizers, the compiled app recognizer kernels, and the currently active interaction timeline. When a touch arrives near a system gesture region, the compositor:

1. Starts tracking the touch in both the system recognizer and any competing app recognizer kernels on the same sample
2. Delivers the touch stream to the app immediately, marked as `provisional` while a system/app conflict remains unresolved
3. Allows only reversible compositor-owned visual feedback during the provisional phase
4. Suppresses committed app callbacks until the conflict is resolved; only explicit preview observers run during the provisional phase
5. If the system recognizer claims the gesture: the app-side recognizers receive `Cancel`, and any provisional app motion is rewound or handed off cleanly
6. If the system recognizer fails: the app recognizer continues without discontinuity; there is no replayed history because the app has already seen the stream

The key rule is that **continuous direct-manipulation conflicts must not insert a human-perceptible wait**. Edge-back vs. vertical scroll, sheet dismissal vs. nested pan, and similar conflicts should resolve within roughly one display interval on 120 Hz hardware and within at most two intervals on 60 Hz hardware. Longer temporal windows are acceptable only for **discrete** recognizers such as double-tap or long-press, and even there they may delay recognition, not raw touch delivery.

During the provisional phase, the compositor can begin **speculative animation** — e.g., showing the back gesture peek animation — using compositor-native motion (LLP 0008). If the gesture is subsequently cancelled, the animation reverses smoothly. This preserves the "instantaneous" feel without forcing the app to wait for a 100 ms arbitration buffer.

### 5. Gesture–Animation Coupling

This is where Expose can do something neither iOS nor Android does well: because LLP 0008 gives us compositor-native motion, gesture recognizers can drive animations directly through the compositor without per-frame IPC to the app.

**Gesture-driven animations:** A pan recognizer's translation can be mapped directly to a compositor-owned transform:

```
// Declarative binding: pan drives sheet position
pan_recognizer.on_change(|state| {
  sheet_layer.set_transform(
    translate(0, state.translation.y)
  )
})
```

When this binding is declared through the SDK, the compositor can execute it without waiting for the app to process each touch event and submit a new frame. The app commits the binding once; the compositor executes it at display refresh rate.

Only bindings that can be expressed as pure dataflow from recognizer state to compositor-owned properties are eligible for this fast path. Imperative app callbacks may observe recognizer updates, but the platform must not depend on those callbacks for per-frame motion.

**Velocity handoff:** When a gesture ends, the recognizer's final velocity should feed directly into a deceleration or spring animation. This is how scroll flick works — the pan gesture ends, and the scroll view continues with momentum based on release velocity. The compositor should own this deceleration, per LLP 0008's commit model.

**Interruptibility:** All gesture-driven animations must be interruptible. If the user grabs a decelerating scroll, the new touch should immediately take control. The compositor handles this by transitioning from the deceleration animation back to gesture-driven mode on the new `Down` event, with no visible discontinuity.

### 6. Scroll Physics

Scrolling is the single most important gesture interaction on a phone. It deserves special treatment.

Expose should provide **system-level scroll physics** as a built-in compositor primitive, not an app-level concern. The parameters:

- **Deceleration rate:** How quickly a flick scroll slows down. iOS uses ~0.998 per frame; Android uses a different curve. We should match iOS behavior by default — it feels better to most users and is what iOS switchers expect.
- **Rubber-banding:** Overscroll should feel like stretching a rubber band, not hitting a wall. The resistance should increase as you pull further past the edge. Again, iOS's behavior is the gold standard.
- **Snap points:** The system should natively support snap-to-item scrolling (paging, carousel, list item snapping) as a compositor primitive.
- **Velocity thresholds:** Minimum velocity to trigger a flick vs. treating it as a drag-and-release. Maximum velocity cap to prevent absurdly fast scrolling.

These parameters are **system defaults** that apps inherit automatically. Apps can choose among system-supported modes and tune bounded parameters when needed, but the 90% case should be zero-configuration.

The canonical scroll contract now lives in LLP 0034. In practice this means apps may not replace the fundamental curve shapes or nested-scroll transfer semantics with arbitrary custom physics.

By making scroll physics compositor-native:
- Scroll continues smoothly even if the app's JS thread stalls (LLP 0008's stall resilience)
- All apps feel consistent by default
- The benchmark suite (LLP 0010) can measure scroll physics at the compositor level

### 7. SDK Surface

The Expo SDK should expose gesture recognition through a declarative API that compiles down to the OS primitives described above.

The SDK surface therefore has two distinct parts:

- **Fast-path bindings** compile to Tier B compositor recognizers and compositor-owned motion.
- **Observer callbacks** mirror committed recognizer state into the app runtime for semantics, analytics, haptics, and other non-frame-critical work.

If an effect must stay smooth during app stalls, it belongs in the first category.

Apps may also opt into **preview callbacks** for unresolved cross-boundary conflicts. Preview callbacks exist only for speculative visual affordances and are explicitly revocable. They must not perform irreversible work.

**React-level API:**

```jsx
import { Gesture, GestureDetector } from 'expo-gestures';

function DismissibleCard({ children }) {
  const pan = Gesture.Pan()
    .direction('vertical')
    .bindTo(cardTranslateY, 'translationY') // compositor fast path
    .onFinalize((e) => {
      if (Math.abs(e.velocityY) > 500) {
        dismissCard({ velocityY: e.velocityY });
      } else {
        snapCardBack();
      }
    });

  return (
    <GestureDetector gesture={pan}>
      <Animated.View style={{ transform: [{ translateY: cardTranslateY }] }}>
        {children}
      </Animated.View>
    </GestureDetector>
  );
}
```

This API should be familiar to developers who have used `react-native-gesture-handler` — deliberately so. The key difference is that on Expose, the declarative portion of the gesture description compiles to compositor-level recognizers and animations rather than running entirely in the app process.

An `onUpdate`-style callback may still exist, but it is a committed observer hook rather than the primary execution path. The compositor must be able to keep the gesture-linked motion smooth even if that callback is delayed or coalesced.

**Composition:** Gestures compose declaratively:

```jsx
const pinch = Gesture.Pinch();
const rotation = Gesture.Rotation();
const combined = Gesture.Simultaneous(pinch, rotation);

const doubleTap = Gesture.Tap().numberOfTaps(2);
const singleTap = Gesture.Tap().requireExternalGestureToFail(doubleTap);
const taps = Gesture.Exclusive(doubleTap, singleTap);
```

`Simultaneous` allows both to recognize at once. `Exclusive` takes the first that recognizes, in priority order.

These composition APIs are for app-local graphs only. Apps cannot compose directly against system recognizers; cross-boundary coordination goes through `SystemGestures` deferral and exclusion policies.

By default, `onBegin` / `onUpdate` / `onEnd`-style hooks are committed callbacks. An app that wants speculative UI before commitment must opt into a separate preview API such as `onPreviewUpdate`, with the understanding that those updates may be revoked by cancellation.

**System gesture awareness:** Apps can query which system gestures are active in a given region, and the SDK handles edge exclusion requests:

```jsx
import { SystemGestures } from 'expo-gestures';

// Request deferred system gestures on the left edge
// (system still wins if the gesture is clearly horizontal)
SystemGestures.requestDeferral(['left-edge']);
```

### 8. Android Compatibility

Android compat apps (running in the ART container) use Android's standard `MotionEvent` dispatch. The compatibility layer bridges Expose's touch dispatch to Android's model:

- The `TouchEvent` shape in this RFC is a conceptual cross-platform model, not the exact compat wire format
- The compat layer synthesizes full Android actions: `ACTION_DOWN`, `ACTION_POINTER_DOWN`, `ACTION_MOVE`, `ACTION_POINTER_UP`, `ACTION_UP`, and `ACTION_CANCEL`
- Stable Expose pointer ids map to Android `pointerId`s, while per-event pointer indices are synthesized per Android's rules
- Screen coordinates are transformed into the target window and view's local coordinate space at dispatch time, while raw coordinates remain available through the Android APIs that expect them
- Historical samples are batched into `MotionEvent` history when input sampling outpaces app delivery, so Android gesture detectors still see dense motion data
- If Expose system arbitration later takes ownership, the compat app receives `ACTION_CANCEL` exactly as it would on Android after parent interception or system takeover
- System gestures work identically — the compat layer doesn't get special treatment

Android apps won't benefit from compositor-native gesture-animation coupling, but they will benefit from system-level arbitration and touch prediction. The compat layer should hide Expose's preview/commit split and present ordinary Android cancellation semantics rather than inventing new provisional callbacks.

### 9. Accessibility

Gesture recognition must integrate with accessibility from day one:

- **VoiceOver/TalkBack-style interaction** replaces standard gesture recognition with an accessibility-specific gesture set (single-tap to focus, double-tap to activate, swipe to navigate)
- **Switch control** and other alternative input methods bypass gesture recognition entirely and use the accessibility action protocol
- **Gesture timeouts** should be adjustable in accessibility settings — users with motor impairments may need longer tap durations, larger movement thresholds, or the ability to disable specific gestures

The accessibility system (not yet fully designed) should be able to override or modify any recognizer's parameters system-wide.

## Alternatives Considered

### App-level gesture recognition only

Rejected. This is Android's approach and it leads to inconsistent gesture behavior across apps, no system gesture arbitration, and no compositor-level optimization.

### Compositor recognizes all gestures

Rejected as too aggressive. System gestures should be compositor-native, but app gestures involve app-specific logic (which view was tapped, what action to take). The compositor should own arbitration and can own the animation, but the app must participate in defining what gestures it expects and how to respond.

### Port react-native-gesture-handler as-is

Rejected. RNGH is an excellent library but it operates above the native layer. It can't participate in system gesture arbitration, doesn't benefit from compositor-native motion, and wasn't designed to be an OS primitive. The *API shape* should be familiar to RNGH users, but the implementation should be fundamentally different.

### Follow Android's touch dispatch model

Rejected. `onInterceptTouchEvent` is one of the most confusing APIs in Android development. The top-down interception model forces parent views to guess whether they should steal touches, which leads to fragile gesture handling and frequent bugs. iOS's simultaneous-delivery-with-arbitration model is strictly better.

## Implementation Plan

### Phase 1: Core recognizer engine and system gestures

- Implement the recognizer state machine in the compositor (Rust)
- Implement latched touch-target chains and provisional delivery semantics
- Implement built-in recognizer types: Tap, Pan, Long Press, Edge Pan
- Wire up system gestures (home, back, notification shade) as compositor-native recognizers
- Implement basic arbitration: system vs. Tier B app recognizers, failure requirements
- Touch prediction with 1-frame lookahead

### Phase 2: App-facing SDK

- Define the IPC protocol for apps to register recognizers
- Implement the Expo SDK gesture API (`Gesture.Pan()`, etc.) and compile the built-in DSL to Tier B recognizer kernels
- Implement gesture-animation coupling through the compositor, including declarative fast-path bindings
- Add Pinch, Rotation, and Swipe recognizers
- Simultaneous and exclusive gesture composition

### Phase 3: Scroll integration and refinement

- Integrate with scroll physics engine (LLP 0034)
- Tune arbitration timing and thresholds against the golden interactions benchmark (LLP 0010), including explicit continuous-gesture latency budgets
- Android compat layer bridge
- Edge exclusion zone API

### Phase 4: Advanced features

- App-local custom recognizer protocol for Tier C extensions
- Multi-touch gesture recording and replay (for testing)
- Gesture analytics for the benchmark suite
- Stylus-specific recognizers (pressure curves, hover, barrel button)
- Accessibility gesture overrides

## Open Questions

1. **How expressive should the Tier B declarative gesture DSL be before apps have to drop to Tier C custom recognizers?** The boundary is now explicit, but the ergonomic cutoff still needs validation against real app patterns.

2. **How much of LLP 0034 should be restated here vs. referenced by contract?** Scroll physics now live in their own RFC, but this document still depends on their recognizer and velocity-handoff semantics.

3. **What exact latency budgets should continuous gesture conflicts target across device classes?** The qualitative rule is fixed: no human-perceptible wait. We still need benchmark-backed numbers for 60 Hz, 90 Hz, and 120 Hz hardware.

4. **How should gesture recognition interact with the keyboard?** LLP 0014 defines the keyboard as a compositor surface. Swipe typing is itself a gesture recognizer. The keyboard's internal gesture handling needs to coexist with the broader system.

5. **What touch sampling rate should we target?** Modern phones sample at 120-240Hz. Higher rates improve gesture recognition accuracy and touch prediction. The recognizer engine should handle variable-rate input gracefully.

6. **What limited hooks, if any, should accessibility have to override Tier B recognizers without breaking platform consistency?** The RFC commits to accessibility control, but the exact override surface is still open.
