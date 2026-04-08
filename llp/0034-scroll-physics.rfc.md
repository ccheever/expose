# LLP 0034: Scroll Physics

**Type:** RFC
**Status:** Draft
**Systems:** Compositor, Input, SDK, Runtime, Performance
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-08
**Revised:** 2026-04-08
**Related:** LLP 0007, LLP 0008, LLP 0010, LLP 0014, LLP 0030, LLP 0031, LLP 0033

## Summary

This RFC proposes that Expose should implement **scroll physics as a compositor-native primitive** — a system-level scroll engine that owns deceleration, rubber-banding, snap points, directional locking, nested scroll arbitration, pull-to-refresh, tap-to-stop, status bar scroll-to-top, scroll-linked animations, and content insertion viewport stability. Apps declare scrollable regions and content bounds; the compositor executes the physics on its own frame loop, independently of the app's render pipeline.

Scrolling is the most frequent continuous interaction on a phone. It is what people are doing most of the time they are holding the device. Getting scroll physics right — and getting them right *at the OS level* — is one of the highest-leverage things Expose can do for perceived quality.

## Motivation

### Scroll is how people judge a phone

Ask someone to compare two phones and they will scroll a list. They might not be able to articulate why one feels better, but they can feel it instantly. The difference between "this phone is fast" and "this phone feels cheap" often comes down to scroll physics and nothing else.

This is because scrolling exercises the entire stack simultaneously:

- Touch sampling rate and prediction
- Gesture recognition and velocity estimation
- Physics simulation (deceleration, friction, springs)
- Frame scheduling and display timing
- Content rendering and recycling
- Memory allocation and GC pressure
- Compositor composition and vsync

A single weak link anywhere in that chain shows up as a hitch, a judder, or a wrong-feeling deceleration curve. Users can feel sub-millisecond timing differences in scroll response. This is not hyperbole — Apple's iOS team has published research showing users can perceive latency differences as small as 2ms in direct manipulation interactions.

### Why iOS scroll feels better than Android

iOS scroll has felt better than Android for the entire history of both platforms. The gap has narrowed but never fully closed. The reasons are architectural, not just tuning:

**1. iOS scroll physics run in the render server, not the app.** `UIScrollView`'s deceleration and rubber-banding are executed by Core Animation's render server process, which runs at high priority independently of the app. If an app stutters during a scroll, the deceleration animation continues smoothly because it's not running in the app's process. Android's `OverScroller` runs in the app process — a GC pause means a scroll hitch.

**2. iOS uses exponential decay, not constant friction.** iOS deceleration follows an exponential curve — the scroll slows down proportionally to its current velocity. This produces a natural-feeling deceleration where fast flicks travel far and slow drags barely coast. Android historically used a more linear friction model that feels less natural, though this has improved in recent versions.

**3. iOS rubber-banding is logarithmic.** When you scroll past the edge of content, iOS uses a logarithmic resistance curve — the further you pull, the harder it gets. The feel is of stretching something elastic, not of fighting a damper. Android originally used a "glow" effect (no overscroll travel at all), then switched to a stretch effect in Android 12, but the resistance curve still doesn't feel as good as iOS.

**4. iOS has consistent scroll physics everywhere.** Because `UIScrollView` is the universal scroll container and its physics are system-defined, every app on iOS scrolls the same way. On Android, apps can (and do) use custom scroll implementations with different physics, creating inconsistency.

### Why compositor ownership matters for Expose

LLP 0008 establishes that the compositor should own motion to survive JS stalls. Scroll is the most important case of this principle:

- User flicks a feed list
- The flick gesture ends and deceleration begins
- The app's JS thread pauses for 80ms (GC, bridge traffic, whatever)
- **iOS behavior:** scroll deceleration continues perfectly smoothly because Core Animation owns it
- **Android behavior:** scroll hitches because `OverScroller` is ticking in the app
- **Expose target:** iOS behavior or better, because the compositor owns the physics

LLP 0031 identifies "compositor-owned fling and overscroll motion" as one of the highest-value fast-path opportunities for feed scroll. This RFC defines exactly what that means.

## Design

### Architecture

Scroll physics run in the compositor as part of the motion system defined in LLP 0008. The basic flow:

```
App                              Compositor
 │                                    │
 │── Declare ScrollRegion ───────────>│  (content bounds, direction, snap points)
 │                                    │
 │   (user touches inside region)     │
 │                                    │── Pan recognizer activates (LLP 0033)
 │                                    │── Begin tracking scroll position
 │                                    │
 │<── Content offset updates ─────────│  (for visible content management)
 │                                    │
 │   (user lifts finger)              │
 │                                    │── Capture release velocity
 │                                    │── Begin deceleration animation
 │                                    │── Continue scrolling on compositor frame loop
 │                                    │
 │<── Content offset updates ─────────│  (app can prefetch/recycle)
 │                                    │
 │   (scroll reaches content edge)    │
 │                                    │── Begin rubber-band physics
 │                                    │── Bounce back with spring animation
 │                                    │
 │   (user touches during decel)      │
 │                                    │── Immediately cancel deceleration
 │                                    │── Resume finger tracking, no delay
```

The compositor is the authority on scroll position at all times. The app is notified of position changes so it can manage content (load images, recycle cells, update text), but the app does not drive the scroll position — the compositor does.

### Recognizer tier and gesture integration

A `ScrollRegion` declared by an app compiles to a **Tier B** pan recognizer (LLP 0033) wired to the compositor scroll engine. The pan recognizer is declarative and compositor-compiled — it participates fully in system/app arbitration and drives compositor-owned motion without per-frame IPC. The scroll physics engine itself is system-level infrastructure, but the entry point is always an app-declared region.

When a scroll region's pan recognizer is in conflict with a system gesture (e.g., edge-back vs. scroll near the left edge), the scroll system follows the **preview/committed** delivery model from LLP 0033:

1. The compositor delivers touch samples to both the system recognizer and the scroll's Tier B pan recognizer simultaneously
2. During the unresolved conflict (~1 display interval on 120Hz), the scroll begins **speculative finger tracking** — the content follows the finger as reversible visual feedback
3. If the system recognizer claims the gesture: the scroll receives `Cancel`, speculative displacement reverses smoothly via spring animation
4. If the system recognizer fails: the scroll transitions seamlessly to committed tracking with no discontinuity — no replayed history, because the finger was already being tracked

This means scrolling feels instantaneous even when system gesture arbitration is in flight. The user never perceives a wait.

**Interaction timelines:** Scroll onset creates or continues an interaction timeline per LLP 0030. Active finger tracking carries a high-priority deadline (the next display frame). Deceleration after finger lift carries a lower-priority deadline — it should produce smooth frames but should not preempt an active touch in a different surface. Pull-to-refresh and snap animations carry the same lower priority as deceleration.

### 1. Deceleration

Deceleration is the physics of a flick scroll after the finger lifts. It determines how far and how fast the scroll coasts.

**Curve:** Exponential decay. The velocity as a continuous function of time is:

```
v(t) = v₀ × e^(-λt)
```

Where `v₀` is the release velocity, `λ` is the decay constant, and `t` is time since release in seconds. The decay constant relates to the familiar per-frame deceleration rate by `λ = -ln(decelerationRate) / frameInterval`. The implementation must use this time-continuous form so that frame drops and variable refresh rates do not change how far the scroll travels.

For readability, iOS-matching parameters are expressed as per-frame rates below, but the compositor must integrate against wall-clock time, not frame count.

**Default deceleration rate:** iOS's `UIScrollView.DecelerationRate.normal` is `0.998`. Apple documents this as a per-frame coefficient, but the actual iOS scrolling model is more complex than a single exponential — the effective behavior involves additional damping and threshold logic that the raw formula doesn't capture. Rather than reverse-engineering the exact model, we define the target empirically:

- A moderate flick (~1500 pt/s) should coast for roughly 1.5 seconds and cover ~800 points
- A hard flick (~4000 pt/s) should coast for roughly 2.5 seconds and cover ~2500 points
- A gentle flick (~500 pt/s) should coast for ~0.8 seconds and cover ~200 points

These are the empirical iOS targets to match. The implementation should derive λ from these target distances (approximately λ ≈ 1.9, consistent with the rate being applied at a higher frequency than once per display frame), then tune on hardware until the feel matches. The tuning rig (see "Beating iOS") is the authority, not the formula.

**Fast deceleration rate:** Roughly 5-8x the normal λ, for paging-style views where the user expects the scroll to stop quickly. Matches the feel of iOS's `UIScrollView.DecelerationRate.fast`. Exact value to be tuned empirically alongside the normal rate.

**Velocity capture:** The release velocity must be computed from the last ~100ms of touch data, not just the last two touch points. Using only the final two points is noisy and produces inconsistent flick behavior. The compositor should fit a velocity estimate from recent touch history, weighted toward more recent samples, and reject outlier points.

**Velocity clamping:** Maximum velocity should be capped at a sane limit (e.g., ~8000 pt/s) to prevent absurdly fast scrolling from accidental flicks. Minimum velocity below ~50 pt/s should not trigger deceleration at all — the scroll should stop at the lift position.

### 2. Rubber-Banding (Overscroll)

When the user scrolls past the edge of the content, the scroll should not stop dead. It should feel like stretching a rubber band — the further you pull, the harder it resists, and when you let go it snaps back.

**Resistance curve:** Logarithmic. The overscroll displacement is:

```
displayed_offset = max_overscroll × (1 - 1 / (finger_offset / max_overscroll × resistance + 1))
```

Where `resistance` controls how stiff the band feels (higher = stiffer) and `max_overscroll` caps the maximum visual displacement. This curve has the right shape: linear response for small overscroll (feels like normal scrolling at first), asymptotically approaching a limit for large overscroll (you can't pull it off the screen).

**Default parameters:**
- `max_overscroll`: ~120 points (roughly one row of content)
- `resistance`: 0.55 (matches iOS feel)

**Bounce-back:** When the finger lifts during overscroll, the scroll should animate back to the content edge using a critically damped spring. The spring should have:
- Natural frequency tuned so the bounce-back takes ~300-400ms
- Critical or slightly underdamped — a very subtle bounce adds life without feeling wobbly
- The bounce-back should overshoot by at most ~2-3 points, enough to feel alive but not distracting

**Momentum into overscroll:** If a deceleration animation reaches the content edge with remaining velocity, it should transition smoothly into rubber-banding — the content should "bounce" at the edge with amplitude proportional to the remaining velocity, then spring back. Not a hard stop followed by a separate bounce, but a continuous curve.

### 3. Directional Locking

When a scroll region supports both horizontal and vertical scrolling (or when the user's intent is ambiguous), the system should lock to the dominant direction after a small initial movement.

Directional locking is implemented *through* the scroll region's underlying Tier B pan recognizer, using the `direction_lock` property defined in LLP 0033. The scroll system does not have its own independent locking logic — it configures the pan recognizer, which performs the lock.

**Behavior:**
1. Touch begins — the pan recognizer is in `Possible`, no lock yet
2. Finger moves — the recognizer accumulates displacement in both axes
3. Once total displacement exceeds the recognizer's `min_distance` threshold (~8 points), compare horizontal and vertical components
4. If one axis has ≥2x the displacement of the other: the recognizer locks to that axis via `direction_lock`, zeroing out the other axis for all subsequent samples
5. If both axes are roughly equal: the recognizer allows free 2D panning (no lock)
6. Once locked, the lock persists for the entire gesture — it is a property of the recognizer instance, not the scroll engine

**Why this matters:** Without directional locking, diagonal scrolling in a vertical feed is infuriating. The content wobbles horizontally while the user is trying to scroll vertically. iOS gets this right; Android frequently gets it wrong because directional locking is left to the app.

**Single-axis scroll regions:** When a scroll region only supports one axis (`direction: Vertical` or `direction: Horizontal`), the pan recognizer is configured with a fixed `direction_lock` from the start. The recognizer will only activate for movement along that axis, which also means the orthogonal axis is available for other recognizers (e.g., a horizontal carousel inside a vertical feed — the vertical feed's pan recognizer ignores horizontal movement, so it doesn't compete with the carousel's recognizer).

**Override:** Apps can disable directional locking for views that intentionally support 2D scrolling (maps, canvases, etc.) by setting `directionalLockEnabled={false}`.

### 4. Snap Points

Many scroll interactions should snap to discrete positions: paging through a photo carousel, scrolling to section headers, snapping to list items.

**Snap types:**

| Type | Behavior |
|------|----------|
| `mandatory-start` | Always snap to the nearest snap point aligned to the leading edge of the scroll region |
| `mandatory-center` | Always snap to the nearest snap point aligned to the center |
| `proximity-start` | Snap to a nearby point if one is close, otherwise settle naturally |
| `proximity-center` | Proximity snap, center-aligned |
| `paging` | Snap to page boundaries (scroll region width/height). Exactly one page per flick. |

These types mirror the CSS Scroll Snap specification, which is well-designed and widely understood.

**Snap physics:** When the scroll would settle near a snap point (either during deceleration or on finger lift), the compositor redirects the scroll to the snap target using a spring animation. The spring parameters should produce a settle time of ~200-300ms — fast enough to feel responsive, slow enough to be visible.

**Paging flick threshold:** For paging snap, a flick should advance exactly one page if the velocity exceeds a threshold (~300 pt/s), even if the finger didn't travel far. This means a quick flick always pages, and a slow drag requires at least 50% displacement to commit. This matches iOS's `isPagingEnabled` behavior and is critical for carousels to feel right.

### 5. Tap-to-Stop

When a scroll is decelerating and the user taps the scrolling content, two things must happen:

1. **The deceleration stops immediately.** The scroll position freezes at wherever it was when the finger touched down.
2. **The tap does NOT trigger a tap action on the content underneath.** The tap is consumed by the scroll system — it stops the scroll, nothing else. No link opens, no item is selected, no button activates.

This is one of the most important invisible behaviors in a scroll system. iOS handles it correctly: `UIScrollView` consumes the stopping tap. If Expose gets this wrong — if a tap during deceleration accidentally opens a link or selects an item — the entire scroll system will feel broken and unreliable.

**Implementation:** When the scroll engine is in deceleration state and receives a new `Down` event, it cancels the deceleration animation and marks the tap recognizer for that touch as **suppressed**. The suppressed tap does not propagate to any app-level tap recognizer. If the user then lifts without dragging, nothing happens. If the user starts dragging from the stop point, a new scroll gesture begins normally.

**Edge case:** If deceleration velocity is very low (below ~30 pt/s, i.e., the scroll is nearly stopped), the stopping tap should still be consumed. The threshold for "scrolling" vs. "stopped" from the user's perspective is whether the deceleration animation is running, not how fast it's moving. Users don't perceive slow drift as "stopped" — they can see it, and they tap to make it stop.

### 6. Status Bar Tap to Scroll-to-Top

Tapping the status bar should scroll the foreground app's primary scroll view to the top. This is a system-level behavior (Tier A gesture in LLP 0033 terms) that targets an app's scroll region.

**Behavior:**
1. User taps the status bar area
2. The compositor identifies the target scroll region using this heuristic: the **visible, topmost-in-z-order scroll region** that has `scrollsToTop: true` (the default) and is currently scrolled past the origin. If multiple regions match, the topmost in z-order wins. If none match (all are already at the top, or all have opted out), the tap does nothing.
3. The scroll animates to offset zero using a spring animation, compositor-native
4. If the target scroll is already at the top, the tap does nothing (no bounce)

**`scrollsToTop` property:** Scroll regions opt into status bar scroll-to-top by default. Apps with complex layouts (tab bars, split views) should set `scrollsToTop: false` on non-primary scroll regions so the system targets the right one. This matches iOS's `UIScrollView.scrollsToTop` behavior.

**Why:** Users who know about this iOS feature use it constantly — it's the fastest way to get back to the top of a long feed. Omitting it would be a real friction point for iOS switchers.

**Integration:** The status bar tap is a Tier A system recognizer. It must resolve against the status bar's own interactive elements (clock, battery indicator, etc.) — a tap on a status bar button should activate the button, not scroll to top.

### 7. Scroll Indicators

Scroll indicators (the thin bars that appear at the edge of a scrollable region) should be compositor-rendered system UI, not app-rendered:

- **Appear** when the user touches a scrollable region or when the scroll position changes programmatically
- **Fade out** after ~1 second of inactivity, using a compositor-native opacity animation
- **Width and position** reflect the proportion and position of the visible content within the total content size
- **Do not consume touch events** — they are purely visual
- **Style:** thin (3pt), rounded, semi-transparent, matches the system visual style
- **Appearance hint:** Apps can request a light or dark indicator style (`indicatorStyle: "light" | "dark" | "auto"`) to ensure visibility against their content background. `auto` (default) infers from the system theme. This is the only styling apps can control — shape, size, and behavior are system-defined.

Apps can hide scroll indicators (`showsScrollIndicator: false`) but cannot otherwise restyle them. Consistency here is a feature — the user should always know "this is scrollable" from the indicator appearance.

### 8. Nested Scrolling

Phones are full of nested scroll situations: a horizontal carousel inside a vertical feed, a scrollable modal over a scrollable page, tabs with independent scroll positions inside a vertically-scrollable screen.

**Arbitration model:** When a touch lands inside a nested scrollable region:

1. The innermost scrollable region gets first claim on the gesture
2. If the inner region is at its scroll extent in the gesture direction (fully scrolled to the edge) and the finger continues in that direction, the gesture is **transferred** to the next outer scrollable region
3. Transfer happens seamlessly — the user should not perceive a discontinuity
4. If the inner region has content in the gesture direction, it consumes the gesture

**Example — horizontal carousel in a vertical feed:**
- User starts dragging horizontally: the carousel scrolls horizontally
- User starts dragging vertically: directional locking engages, the feed scrolls vertically (the carousel doesn't respond to vertical movement)
- User scrolls the carousel to the last item and keeps dragging: nothing happens (the carousel is at its extent, but the gesture is horizontal so it shouldn't transfer to the vertical feed)

**Example — scrollable bottom sheet over a scrollable page:**
- The sheet's scroll is at the top: dragging down dismisses the sheet (not the sheet's content)
- The sheet's content is scrolled down: dragging down scrolls the sheet's content up
- The sheet's content is at the bottom: further downward dragging could either bounce or begin sheet dismissal, depending on the app's declared behavior

Nested scroll arbitration is one of the hardest UX problems in mobile. iOS handles it well because `UIScrollView` nesting is well-defined. Android's `NestedScrollingParent`/`NestedScrollingChild` protocol works but is complex and error-prone. Expose should handle the common cases automatically and provide explicit APIs for the uncommon ones.

**Transfer policy:** The `nestedScrollTransfer` property controls when the inner region hands off to the outer:
- `"auto"` (default): transfer when the inner region is at its scroll extent *and* the finger continues in that direction with sufficient displacement or velocity. The system applies a small hysteresis to avoid accidental transfers from jitter.
- `"never"`: never transfer. The inner region rubber-bands at its extent instead of handing off. Useful for contained scroll views that should feel independent (e.g., an embedded code block).
- `"always-at-extent"`: transfer immediately when the inner region reaches its extent, with no additional velocity or displacement requirement. Useful for tightly coupled nested regions where the user expects seamless continuation (e.g., a collapsible header that transitions into a scrollable body).

**Gesture arena interaction:** Nested scroll transfer is a special case in LLP 0033's gesture arena model. Normally, an arena is created on `Down` and its recognizer set is fixed for the gesture's lifetime. Scroll transfer breaks this assumption: the winning recognizer changes mid-gesture without a new `Down` event. The implementation should handle this as an **intra-arena handoff** — the pointer stays in the same arena, but the active scroll region changes. The inner region's pan recognizer transitions to `Ended` (not `Cancelled` — it completed its portion successfully) and the outer region's pan recognizer activates from the current position and velocity, inheriting the interaction timeline. This is compositor-internal bookkeeping; from the user's perspective, the scroll simply continues into the outer region with no discontinuity.

### 9. Pull-to-Refresh

Pull-to-refresh is a universal gesture — users expect to pull down at the top of a list to refresh. It should be a system-level primitive, not reimplemented by every app.

**Behavior:**
1. User scrolls past the top of content (overscroll region)
2. A refresh indicator appears, following the rubber-band physics
3. Once pulled past a threshold (~80 points), the indicator transitions to "ready to refresh" state
4. On release past the threshold: the indicator settles to a fixed position (~60 points below the top), the app receives a **committed** refresh callback (per LLP 0033's delivery model — this triggers irreversible app work like network requests, so it must not fire during preview/speculative phases)
5. On release below the threshold: the indicator and overscroll snap back, no refresh triggered, no callback
6. The app calls a completion callback when the refresh is done; the indicator animates away

**Visual:** The refresh indicator is a compositor-rendered element (spinner or similar). Its position and animation are compositor-native — it continues animating during a JS stall. The indicator design should be part of the system visual language.

**Integration with rubber-banding:** Pull-to-refresh is implemented *on top of* the rubber-band physics, not as a replacement. The overscroll displacement follows the same logarithmic resistance curve. The refresh indicator is positioned at the overscroll offset.

### 10. Programmatic Scrolling

Apps need to scroll programmatically — scrolling to a specific item, scrolling to top on tab re-tap, adjusting position when content changes. Programmatic scrolls should use the same physics:

- `scrollTo(offset, animated: true)` → spring animation to the target offset, compositor-native
- `scrollTo(offset, animated: false)` → instant jump (rare, for layout recovery)
- `scrollToItem(id, position: 'center')` → scroll to make the item visible at the specified alignment

`scrollToItem` is a convenience that resolves to `scrollTo` under the hood. The app runtime resolves the item id to a content offset using the app's layout information (the compositor doesn't know individual item positions), then issues a `scrollTo` to the compositor. This resolution happens in the app process, but the resulting scroll animation is compositor-native. For items that haven't been laid out yet (e.g., scrolling to item 5000 in a virtualized list), the app must estimate the offset from available data (item count × average height) and refine as layout catches up — the scroll animation may adjust its target mid-flight.

Programmatic animations should be interruptible — if the user touches during a `scrollTo` animation, the animation cancels and the user takes control immediately.

### 11. Keyboard Avoidance

When the keyboard appears over a scrollable region containing a focused text field, the scroll should automatically adjust to keep the field visible:

1. Keyboard begins to appear (LLP 0014)
2. Compositor reads the focused field's bounds from the scene graph — since the scroll region is Tier B, the app's committed scene graph data includes the positions of all laid-out views, including the focused text field, in the scroll region's content coordinate space
3. Compositor computes whether the focused field is occluded by the keyboard's target height
4. If occluded: compositor animates the scroll position so the field is visible, in sync with the keyboard show animation
5. When the keyboard dismisses: scroll position may remain or return to its previous position, depending on whether the user scrolled while the keyboard was visible

This should happen at the compositor level, not in the app. The app doesn't need to implement `KeyboardAvoidingView` — it's built into the scroll system. The only requirement is that the app has committed a scene graph transaction that includes the focused field's bounds before the keyboard animation begins (which it will have, since focus change triggers a scene graph update).

### 12. Scroll and Content Pipeline

The compositor owns scroll position, but the app owns content. These must stay in sync:

**Content offset notifications:** The compositor sends the app the current scroll offset and velocity on every frame during active scroll. The app uses this to:
- Prefetch content ahead of the scroll direction
- Recycle off-screen cells
- Load images in the viewport
- Update any scroll-linked app state

**Commit pressure:** During fast scrolling, the compositor may advance position faster than the app can render new content. The scroll system must handle this gracefully:
- Scroll position continues to advance (the compositor doesn't wait for the app)
- Regions without rendered content display a placeholder (background color, skeleton, or last committed content stretched)
- Once the app catches up, content appears without interrupting the scroll animation

This is the scroll-specific instance of LLP 0008's "last committed state wins" model. The user never sees the scroll stutter because the compositor can't render content — they might see blank cells, but the scroll itself is smooth.

**Velocity-aware prefetch budget:** When the scroll velocity is high, the app should increase its prefetch window (prepare more cells ahead of the viewport). When velocity is low or zero, the prefetch window shrinks to save memory. The compositor should communicate scroll velocity intent alongside position.

**Content size changes during deceleration:** When the app updates `content_size` during an active deceleration (e.g., lazy loading appends new items as the user approaches the bottom), the compositor should absorb the change without interrupting the animation. Specifically: the deceleration curve continues unmodified, but the rubber-band edge moves to reflect the new content bounds. If the scroll was about to enter overscroll because it was reaching the old content edge, the new content silently extends the scrollable range and deceleration continues into the new content. This is the common case for infinite-scroll feeds — the user flicks down, and content loads just in time so they never hit the bottom.

### 13. Scroll-Linked Animations

Many common UI patterns drive visual properties from the scroll offset: parallax headers, collapsing toolbars, sticky section headers, scroll-driven opacity transitions, and "stretch" hero images. These are ubiquitous in production apps and must be compositor-native.

**Mechanism:** The scroll offset is exposed as a compositor-native animated value — the same kind of value that LLP 0033's gesture-animation coupling uses for Tier B declarative bindings. Apps declare mappings from scroll offset to other compositor-owned properties:

```jsx
import { useAnimatedScrollOffset, interpolate } from 'expo-animation';

function ParallaxHeader() {
  const scrollOffset = useAnimatedScrollOffset(scrollViewRef);
  
  // Compositor-native: header moves at half scroll speed
  const headerTranslateY = interpolate(scrollOffset, {
    inputRange: [0, 200],
    outputRange: [0, -100],
  });
  
  // Compositor-native: toolbar opacity fades as user scrolls
  const toolbarOpacity = interpolate(scrollOffset, {
    inputRange: [150, 200],
    outputRange: [0, 1],
    clamp: true,
  });
  
  return (
    <>
      <Animated.View style={{ transform: [{ translateY: headerTranslateY }] }}>
        <HeroImage />
      </Animated.View>
      <Animated.View style={{ opacity: toolbarOpacity }}>
        <Toolbar />
      </Animated.View>
    </>
  );
}
```

These bindings compile to compositor-level property drivers: on each frame, the compositor reads the current scroll offset and evaluates the interpolation to produce the driven property value. No JS callback runs per frame. This means parallax, collapsing headers, and similar effects continue to animate smoothly during JS stalls — the compositor already knows the scroll offset (it owns it) and the interpolation function (declared once by the app).

**Sticky headers:** Section headers that stick to the top of the viewport during scroll are a special case of scroll-linked animation. The header's vertical position is clamped between its natural content position and the top of the scroll region. This can be expressed as a scroll-linked transform, but because it's so common, it should also be available as a first-class `sticky` property on list items.

### 14. Content Insertion and Viewport Stability

When new content is inserted into a scroll region outside the visible viewport, the scroll position must adjust to keep the currently visible content stable. Without this, the viewport jumps — the user is reading one thing and suddenly sees something else.

**Above-viewport insertion (the common case):**
- New items are inserted above the current viewport (e.g., new messages arriving in a chat while the user is scrolled up reading older messages)
- The compositor must adjust the scroll offset by the height of the inserted content, so the visible content stays in place on screen
- From the user's perspective: nothing moves. The scroll indicator updates to reflect the new content, but the content they're looking at doesn't shift.

**Below-viewport insertion:**
- New items inserted below the viewport require no scroll adjustment — the content extends below what's visible, and the user won't see it until they scroll down

**At-viewport insertion:**
- Content inserted at or near the visible viewport edge is the tricky case. If the user is scrolled to the very bottom of a chat (the "tailing" position), new messages should push the viewport down to keep the newest message visible. If the user is scrolled up (not tailing), new messages should not move the viewport.

**Protocol:** The app communicates content size changes to the compositor as part of its scroll region update transaction. The transaction specifies: where the insertion happened, how much content was added, and whether the user is in a "tailing" position. The compositor adjusts the scroll offset atomically with the content size change — no intermediate frame where the viewport is in the wrong position.

This is the compositor-level equivalent of React Native's `maintainVisibleContentPosition`. By handling it in the compositor, we avoid the common failure mode where the app adjusts the scroll offset one frame late and the user sees a single-frame jump.

## Performance Targets

| Metric | Target | Notes |
|--------|--------|-------|
| Touch-to-scroll latency | < 12ms | From touch move to first visible pixel shift (may be speculative during system gesture arbitration — see Recognizer tier section) |
| Deceleration frame pacing | 0 dropped frames at 120Hz | During steady deceleration with cached content |
| Rubber-band onset | < 1 frame | Transition from normal scroll to overscroll must be imperceptible |
| Snap settle time | < 300ms | Time from deceleration stop to final snap position |
| Nested scroll transfer | < 1 frame | Transfer between nested scrollable regions must be seamless |
| Pull-to-refresh indicator | 0 dropped frames | Indicator animation must be perfectly smooth regardless of app state |
| Keyboard scroll adjustment | In sync with keyboard animation | No visible gap or lag between keyboard rise and scroll adjustment |
| JS stall resilience | Smooth through 200ms stall | Scroll deceleration continues with no visible hitch during a 200ms app pause |

These should be measured as part of the "Long-list scroll" golden interaction in LLP 0010.

## SDK Surface

### Expo SDK

```jsx
import { ScrollView, FlatList } from 'expo';

// Basic scroll view — physics are automatic
<ScrollView>
  {content}
</ScrollView>

// Horizontal paging
<ScrollView
  horizontal
  pagingEnabled          // paging snap type
  showsScrollIndicator={false}
>
  {pages}
</ScrollView>

// FlatList with pull-to-refresh
<FlatList
  data={items}
  renderItem={renderItem}
  onRefresh={handleRefresh}     // enables pull-to-refresh
  refreshing={isRefreshing}
  decelerationRate="fast"       // fast deceleration for picker-style lists
/>

// Snap points
<ScrollView
  snapToOffsets={[0, 200, 400, 600]}
  snapToAlignment="start"
  decelerationRate="fast"
/>
```

The API should be largely compatible with React Native's existing `ScrollView` and `FlatList` props. The difference is that on Expose, these props compile to compositor-native primitives instead of running in the app process.

**`decelerationRate` values:** String values (`"normal"`, `"fast"`) are preferred over raw numbers. They map to system-tuned curves that may be refined across OS versions via the tuning rig. Raw numbers (e.g., `0.998`) are accepted for backward compatibility with React Native, but they are interpreted as approximate hints — the system will map them to the closest named curve rather than using them as literal per-frame coefficients.

**Additional Expose-specific props:**

```jsx
<ScrollView
  // Compositor-native overscroll behavior
  overscrollBehavior="bounce"     // "bounce" | "stretch" | "none"
  
  // Directional locking (on by default for single-axis scroll views)
  directionalLockEnabled={true}
  
  // Nested scroll behavior
  nestedScrollEnabled={true}
  nestedScrollTransfer="auto"     // "auto" | "never" | "always-at-extent"
  
  // Scroll indicator appearance (light/dark/auto)
  indicatorStyle="auto"           // "light" | "dark" | "auto"
  
  // Status bar tap to scroll-to-top (default true, set false on non-primary scroll views)
  scrollsToTop={true}
  
  // Viewport stability for content inserted above viewport
  maintainVisibleContentPosition={{ minIndexForVisible: 0 }}
/>
```

### Low-level compositor API

For non-Expo apps or advanced use cases, the scroll region can be declared directly:

```
ScrollRegion {
  bounds: Rect              // visible scroll viewport
  content_size: Size        // total content dimensions
  direction: Vertical | Horizontal | Both
  deceleration: Normal | Fast | Custom { lambda: f32 }
  overscroll: Bounce | Stretch | None
  directional_lock: bool
  snap_points: Vec<SnapPoint>
  pull_to_refresh: bool
  nested_scroll: Auto | Never | AlwaysAtExtent
  scrolls_to_top: bool     // participate in status bar tap (default true)
  indicator_style: Light | Dark | Auto
  maintain_visible_content: Option<VisibleContentPolicy>
}
```

`Normal` and `Fast` map to system-tuned λ values that may be adjusted across OS versions as the tuning rig refines them. `Custom` accepts a raw λ for apps that genuinely need non-standard deceleration (games, custom pickers) but should be rare.

`VisibleContentPolicy` defines how the compositor maintains viewport stability during content changes (see Section 14):

```
VisibleContentPolicy {
  min_index_for_visible: u32   // first item index eligible for stability anchoring (usually 0)
  auto_scroll_to_bottom: bool  // when true and user is at the bottom ("tailing"), auto-scroll
                               // to keep the newest content visible on insertion
}
```

Content size change transactions include: insertion offset, content delta, and current tailing state. The compositor uses these plus the policy to decide whether and how to adjust the scroll offset atomically.

The compositor processes this declaration and manages all physics internally.

### 15. App-Owned Scroll Physics (Escape Hatch)

In rare cases, an app may need to control scroll physics directly — a game with custom momentum, a drawing canvas with inertial panning, a music app with a turntable metaphor, or a scroll interaction that simply doesn't fit any of the system's parameterized curves. For these cases, the scroll system offers an **app-owned physics mode** where the app takes over the physics simulation entirely.

**This is intentionally a worse default than system-owned scroll.** The app gives up:

- Compositor-native deceleration (scroll hitches during JS stalls)
- System-consistent feel (the app's scroll won't match the rest of the OS)
- Automatic rubber-banding, snap settling, and pull-to-refresh physics
- Scroll-linked animation fast paths (Section 13 bindings won't work)
- Future physics improvements the system ships across OS versions

The app gains full control over position on every frame. It receives raw touch events and velocity data from the compositor and commits scroll position back each frame. The compositor still owns the scroll region's clip bounds and scroll indicators, but the position curve is entirely the app's responsibility.

**When to use:** Almost never. Parameter-level customization (`decelerationRate`, snap points, `overscrollBehavior`) covers the vast majority of cases. App-owned mode is for situations where no parameterization of the system curves can produce the right feel — typically physics simulations, games, or novel interaction paradigms. If you're building a feed or a list, you should not be using this.

**SDK surface:**

```jsx
<ScrollView
  physicsMode="app-owned"
  onScrollPhysicsTick={({ offset, velocity, timestamp }) => {
    // App computes next position — runs every frame during active scroll
    const next = myCustomPhysics(offset, velocity, timestamp);
    return { offset: next };
  }}
/>
```

**Compositor API:**

```
ScrollRegion {
  ...
  physics_mode: SystemOwned | AppOwned
  // When AppOwned: compositor delivers touch/velocity events to app,
  // app commits scroll offset each frame.
  // Compositor still renders indicators and enforces clip bounds.
}
```

**Guardrails:** The compositor enforces hard bounds even in app-owned mode — the app cannot scroll outside the declared `content_size` plus a small overscroll margin. This prevents broken app physics from producing nonsensical visual states (content scrolled miles off screen). The app can request the overscroll margin be expanded for custom rubber-band effects, but cannot disable bounds entirely.

## Alternatives Considered

### App-owned scroll physics with compositor hints

The app runs the physics simulation and commits positions to the compositor, but tells the compositor the deceleration parameters so it can take over during stalls. Rejected — this is more complex than just having the compositor own it, and it introduces synchronization issues during the handoff.

### CSS-style scroll physics (web model)

Follow the web's scroll model, where the browser owns scroll but the physics are simpler. Rejected — web scroll physics are historically inferior to native mobile physics. The web is converging on native feel (scroll snap, overscroll-behavior), but we should start from the native model, not the web model.

### Per-app physics configuration

Let apps define their own deceleration curves and rubber-band parameters with full control. Partially accepted at two levels: (1) apps can adjust parameters within bounds (deceleration rate, snap points, overscroll behavior) while keeping system-owned curve shapes, and (2) apps can opt into full app-owned physics mode (Section 15) as an escape hatch, explicitly accepting the tradeoffs. The default remains system-owned — no app should *accidentally* make scrolling feel wrong on Expose, but apps that genuinely need custom physics can opt in with eyes open.

### Android-style stretch overscroll

Android 12+ uses a stretch effect instead of iOS-style bounce. The stretch distorts the content at the edge. It's visually interesting but feels less physical than bounce — you're warping pixels rather than moving them. Rejected as default. Could be offered as an option (`overscrollBehavior: "stretch"`) for apps that prefer it.

## Implementation Plan

### Phase 1: Core scroll engine

- Implement time-continuous exponential deceleration in the compositor
- Implement logarithmic rubber-banding with spring bounce-back
- Implement velocity capture from touch history (weighted least-squares, outlier rejection)
- Wire up to the Tier B pan recognizer from LLP 0033, including preview/committed delivery during system gesture arbitration
- Directional locking via pan recognizer `direction_lock`
- Tap-to-stop (consume stopping tap, suppress tap propagation)
- Basic scroll indicators with light/dark/auto styles

### Phase 2: Snap points and paging

- Implement snap point types (mandatory, proximity, paging)
- Snap redirection during deceleration
- Paging flick threshold logic
- Spring-based snap settle animation

### Phase 3: Nested scroll, pull-to-refresh, and system gestures

- Nested scroll arbitration and gesture transfer
- Pull-to-refresh system primitive
- Status bar tap to scroll-to-top (Tier A system recognizer)
- Keyboard avoidance integration with LLP 0014
- Programmatic scroll API

### Phase 4: Scroll-linked animations

- Expose scroll offset as a compositor-native animated value
- Implement declarative interpolation bindings (scroll offset → property drivers)
- Sticky header support as a first-class `sticky` property
- Integration with LLP 0033 Tier B fast-path binding system

### Phase 5: Content pipeline integration

- Content offset streaming to apps (committed callbacks per LLP 0033)
- Velocity-aware prefetch budget
- Placeholder rendering for unloaded content regions
- Content insertion viewport stability (`maintainVisibleContentPosition`)
- JS stall resilience testing (target: smooth through 200ms stall)

### Phase 6: Tuning and benchmarking

- Build the side-by-side tuning rig with live-adjustable parameters
- Integrate with LLP 0010 golden interactions benchmark
- Side-by-side comparison testing against iOS and Pixel
- Parameter tuning on reference hardware (see "Beating iOS" section)
- Edge case testing (extremely long lists, heterogeneous cell sizes, rapid direction changes)
- Interaction timeline integration with LLP 0030 deadline scheduling

## Beating iOS: Areas to Investigate

iOS's scroll physics are the best shipping implementation, but they are not perfect. The following are specific areas where Expose should experiment with improvements. All of these should be tried on reference hardware and evaluated empirically — side-by-side with an iPhone in the other hand.

### 1. Small flick responsiveness

iOS's exponential decay at 0.998 means a gentle flick barely coasts. Users sometimes have to flick harder than feels natural to scroll a meaningful distance. This is a real friction point for casual one-thumb scrolling.

**What to try:** A small additive velocity boost for low-velocity flicks. Below ~800 pt/s, add a constant (e.g., 100-200 pt/s) to the captured velocity before feeding it into the deceleration curve. The effect: gentle flicks scroll a bit further, hard flicks are unchanged. The boost should taper smoothly to zero as velocity increases, so there's no perceptible discontinuity.

Alternatively, use a slight S-curve mapping from finger velocity to initial scroll velocity — amplify small velocities, leave high velocities alone.

### 2. Deceleration tail

Hard flicks on iOS coast for a long time, with a slow tail at the end where the scroll is barely moving but hasn't quite stopped. Some users find themselves waiting for the scroll to settle, especially when they want to tap an item that's slowly drifting past.

**What to try:** A modified deceleration curve that's slightly steeper in the final phase. When velocity drops below a threshold (~100 pt/s), increase the deceleration rate from 0.998 toward 0.990 over a short ramp. The initial coast feels identical to iOS, but the scroll settles 200-300ms sooner. The key constraint: the transition from normal deceleration to faster tail deceleration must be imperceptible — no visible speed change, just a slightly shorter tail.

### 3. Velocity capture accuracy

The deceleration curve is only as good as the velocity estimate that feeds it. If velocity capture is noisy, identical-feeling flicks produce different scroll distances, which makes the whole system feel unpredictable.

**What to try:** Use the full touch history from the last ~100ms with a weighted least-squares fit, rejecting outlier points (finger slips, touch sensor noise). Weight recent samples more heavily. Compare against iOS's velocity estimation by performing identical flicks on both devices and measuring the variance in resulting scroll distance. If Expose's variance is lower, the same curve will feel more predictable and trustworthy even before any curve changes. Higher touch sampling rates (240Hz vs 120Hz) also help here — more data points means a better velocity estimate.

### 4. Rubber-band stiffness and personality

iOS's rubber-banding feels solid and precise. That's good, but there might be room for a slightly different personality — a touch more elasticity that makes the interface feel more alive and responsive.

**What to try:** Slightly reduce the `resistance` parameter in the logarithmic curve (e.g., 0.50 instead of 0.55) so the overscroll travels a bit further for the same finger displacement. Compensate with a spring bounce-back that has a tiny amount of underdamping — enough to produce a barely-perceptible overshoot (~1-2pt) when the content snaps back. The effect should be subliminal: the interface feels "lively" without feeling bouncy or unprofessional. This is a high-risk tuning area — too much and it feels cheap. Test carefully.

### 5. Latency advantage

If the compositor-native input path gives Expose 4-6ms less touch-to-scroll latency than iOS, the same deceleration curve will feel more responsive without any physics changes. The finger-to-content coupling is tighter during the drag phase, which makes the entire interaction feel more direct and controlled.

**What to try:** Measure touch-to-pixel latency on reference hardware and compare against iOS on equivalent hardware. If Expose achieves a measurable latency advantage, that advantage may be sufficient — the same iOS-matching curve feels better just from tighter tracking. Don't change the curve to compensate for latency; let the latency advantage speak for itself.

### Tuning rig

All of the above should be evaluated using a **side-by-side tuning app**: a test application on the reference device with live-adjustable parameters (sliders for deceleration rate, rubber-band stiffness, velocity boost, tail ramp threshold) and a matching scroll view on an iPhone for direct comparison. The tuning rig should also record scroll traces (velocity over time, position over time) for offline analysis.

The process: start with parameters that exactly match iOS. Change one thing at a time. A/B with the iPhone in the other hand. If a change doesn't make things clearly better on hardware, don't ship it. The goal is not to be different from iOS — it's to be better, and only where we can actually tell.

## Open Questions

1. ~~Should the deceleration curve be literally identical to iOS?~~ **Resolved:** Start with iOS-matching parameters, then empirically test the improvements described in "Beating iOS" above. Ship whatever feels best on hardware.

2. **How should variable-height content interact with snap points?** If content cells have different heights, the snap points change as the user scrolls. The compositor needs the app to communicate snap point positions, which may change as content loads. What's the update protocol?

3. **What's the right overscroll max displacement?** Too small and it feels stiff. Too large and it feels sloppy. iOS uses roughly 1/3 of the viewport height in the most extreme case. We should test on hardware and tune by feel.

4. **How does scroll physics interact with 120Hz vs 60Hz displays?** The physics must produce identical results regardless of frame rate (time-based integration), but some perceptual tuning may differ. A 120Hz display shows more intermediate frames during deceleration, which may make the same curve feel slower or faster than at 60Hz.

5. ~~Should we expose scroll position as a shared value for scroll-linked animations?~~ **Resolved:** Yes. See Section 13 (Scroll-Linked Animations). The scroll offset is a compositor-native animated value that drives other properties via declarative interpolation bindings, the same mechanism as LLP 0033's Tier B fast-path bindings.

6. **What's the interaction between scroll physics and the accessibility Reduce Motion setting?** Should deceleration be shorter? Should rubber-banding be disabled? Should snap animations be instant? iOS reduces motion in some scroll contexts but not others. We need a clear policy.

7. **What's the right `interpolate` API for scroll-linked animations?** The sketch in Section 13 uses a simple input/output range model, but real apps need extrapolation control, easing between keyframes, and possibly multi-dimensional mappings (scroll offset drives both translateY and opacity with different curves). The API should be expressive enough for production use without being a general-purpose animation language.
