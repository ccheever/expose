# LLP 0008: Compositor-Native Motion

**Type:** RFC
**Status:** Draft
**Systems:** Graphics, Compositor, Runtime, SDK
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-08
**Revised:** 2026-07-25
**Related:** LLP 0002, LLP 0004, LLP 0007, LLP 0010, LLP 0141, LLP 0144

## Summary

This RFC proposes that Expose's first platform-defining feature should be
**compositor-native motion for apps**. Exact apps are the mandatory primary
client under LLP 0141. Draft LLP 0144 separately proposes an Exact Native arm
for selected system-UI surfaces; it is not mandatory unless that Decision is
accepted. An activated Expo/React Native compatibility profile adapts to the
same framework-neutral transaction contract only for the motion features it
claims. Rather than waiting for a fully unified renderer, Expose should let
admitted app and system-UI producers declare transitions, gestures, and
animation graphs that are executed by the compositor/render service itself.
Once committed, these animations continue smoothly even if the producer
stalls.

The key idea is narrow and pragmatic: **own motion before owning all rendering**. Start with a layer-tree / surface-based model that lets the compositor animate transforms, opacity, clipping, corner radius, shadows, and system gestures independently of app frame production. This creates a user-visible differentiator much sooner than a full scene-graph renderer while also serving as a stepping stone toward the broader renderer/compositor work in LLP 0007.

This layer/surface transaction model is the **chosen v1 render contract** for Expose. Shared-memory scene-graph submission and a fully unified renderer remain later, benchmark-gated options rather than current platform assumptions.

## Motivation

Expose needs a first differentiator that users can feel immediately. Exact's
agent-verifiable authoring model is strategically important, but it is not by
itself a product advantage users can perceive. Smooth, interruptible,
low-latency motion is different: people notice it within seconds.

This is important for every producer and especially for any JS-hosted profile:

- **JS stalls are real where JS is present.** Exact JS/worklet profiles and an
  optional React Native profile can pause due to GC, expensive reconciliation,
  synchronous native calls, or heavy startup work.
- **Users blame the OS, not the app.** If system gestures or app transitions hitch, the whole platform feels cheap.
- **We control both sides of the interface.** Expose controls the compositor and the primary app framework, so we can define a motion protocol that would be impossible on Android or desktop Linux.

Most importantly, this is a better first bet than "solve rendering completely." LLP 0007 is ambitious and potentially valuable, but it is still a large multi-year graphics project. Compositor-native motion captures much of the experiential upside sooner:

- system gestures remain fluid under load
- app transitions feel native and consistent
- animation policy becomes part of the platform, not per-app improvisation
- Exact apps get a concrete feature that is uniquely better on Expose; if
  Draft LLP 0144 is accepted, promoted Exact Native system-UI surfaces use the
  same contract; an activated compatibility host can opt into it too

## Design

### Scope

This RFC covers **motion ownership**, not a full unified renderer.

Initial scope:

- Exact apps on the primary path
- promoted Exact Native system-UI surfaces only if Draft LLP 0144 is accepted
- an Expo/Fabric adapter only for a release that activates the compatibility
  tier and claims motion support
- compositor-owned transitions and gestures
- compositor-owned interpolation and spring physics
- animation of supported visual properties on committed layers
- graceful behavior when the app stops producing frames temporarily

Out of scope for the first implementation:

- full scene-graph rasterization in the compositor
- arbitrary app-defined drawing in the compositor
- producer paths that have not been admitted to the framework-neutral motion
  contract
- replacing Skia as the initial renderer

### Product goal

Expose should make the following statement true:

> An Exact app should keep system gestures and core transitions smooth when
> its producer briefly stalls. A system-UI or activated Expo producer must
> meet the same claim only for the motion surface its separately accepted
> profile supports.

That is the feature. Everything else in this RFC exists to make that statement mechanically true.

### Architecture

The first implementation uses a **layer protocol**, not a full scene-graph protocol. This is the v1 app-to-compositor contract for Expose.

Each admitted app or shell producer exposes a committed tree of visual layers
to the render service:

- surfaces or textures produced by the app renderer
- stable layer identities
- bounds, transforms, opacity, clipping, corner radius, z-order
- motion eligibility metadata
- animation descriptors for supported properties

The render service owns:

- frame scheduling
- interpolation
- spring simulation
- gesture arbitration
- transition orchestration
- final composition to screen

This is deliberately closer to iOS Core Animation than to a general-purpose canvas API. The compositor should be able to animate already-rendered content without needing the app to redraw on every animation frame.

The transport can still use shared memory, dmabuf FDs, and other zero-copy primitives where they help, but the semantic contract in v1 is layers/surfaces plus motion descriptors, not arbitrary scene-graph submission.

### Two data paths

Expose should treat rendering and motion as related but distinct paths:

1. **Content path**
App renders layer contents using its admitted renderer (the Exact presenter on
the primary path; Fabric-backed surfaces only in an activated Expo profile).

2. **Motion path**
App submits a declarative description of animatable properties and gesture relationships. The compositor executes these on its own frame loop.

This means the app is responsible for producing pixels when content changes, while the compositor is responsible for moving those pixels around smoothly and consistently.

### Supported animatable properties

The compositor-owned animation set should be intentionally narrow at first:

- translation
- scale
- rotation
- opacity
- clip rect / rounded clip
- corner radius
- shadow opacity / offset / blur radius where cached or otherwise affordable
- blur amount for system-owned surfaces only

Properties that require relayout or rerasterization on every frame should not be compositor-owned initially unless they have a specialized fast path.

### Gesture ownership

The compositor should own all gestures that cross app boundaries or are part of the platform's identity:

- swipe home
- app switcher reveal
- edge back gesture
- notification shade pull-down
- quick settings pull-up / pull-down
- sheet dismissal
- predictive navigation gestures

Apps participate by declaring gesture attachment points and transition semantics, but the compositor is the final authority on gesture arbitration and timing.

This avoids a common failure mode where the system gesture waits on an app callback before the UI moves.

### Public SDK surface

Expose should provide a public Exact-facing motion API that compiles down to
compositor-native primitives. A claimed Expo motion profile maps its supported
API into the same compositor contract.

The public model should include:

- screen transitions
- shared-element transitions
- sheet and modal transitions
- spring and timing animations
- gesture-linked transitions
- keyboard-driven layout transitions
- scroll physics hooks

The SDK should be declarative. Apps describe:

- which layers participate
- which properties are animatable
- which transition family to use
- what should happen on interruption
- how gestures map to progress

The compositor then executes the animation graph.

### Commit model

The app commits layer state and motion descriptors in transactions. A transaction is atomic from the compositor's perspective.

The compositor always renders from the most recent committed transaction. If the app stalls:

- ongoing compositor-owned animations continue
- system gestures continue
- cached layers continue to move
- app-driven content updates pause until the next commit

This "last committed state wins" model is essential. It gives Expose a graceful degradation mode instead of a total visual freeze.

### Degradation behavior

Not every visual effect can survive an app stall perfectly. The system should degrade in this order:

1. Keep platform gestures responsive at all costs
2. Keep transforms and opacity animations smooth
3. Reuse last committed content if live content is unavailable
4. Drop non-essential effect updates before dropping frame pacing

If an animation requires fresh content from the app every frame and that content is unavailable, the compositor should continue the outer motion with cached content rather than stalling the whole interaction.

### Performance targets

The first implementation should target:

- 120 Hz steady-state compositor frame pacing on supported hardware
- no visible hitch in supported compositor-owned transitions during a 100 ms
  producer stall, including a JS stall in profiles that carry JS
- sub-frame response for system gesture onset on supported hardware
- identical motion behavior across first-party Exact apps and Exact Native
  surfaces using the same descriptors; include Expo fixtures only when that
  profile is activated and claims motion support

These targets should be measured through the benchmark suite described in LLP 0010.

### Relationship to LLP 0007

This RFC is not a replacement for the unified renderer/compositor work in LLP 0007. It is the narrower path that should come first, and the one Expose should treat as the default v1 direction.

Recommended order:

1. Build compositor-native motion on top of layer/surface composition
2. Prove that the SDK and product feel materially better
3. Measure bottlenecks
4. Only then decide, based on LLP 0010 benchmark results, whether a deeper scene-graph renderer is justified

If LLP 0007 happens, the motion API and transaction model defined here should survive the renderer change.

### Relationship to Exact and Exact Native (2026-07-22, LLP 0141)

This motion model is framework-neutral at the compositor boundary. Exact apps
are mandatory clients of the descriptor and transaction contract. An
Expo/Fabric arm becomes mandatory only for a release that activates Expo
compatibility and claims the corresponding motion support. Draft LLP 0144
separately proposes **compositor-native motion as the no-JS motion story for
promoted Exact Native system-UI surfaces**. Exact's own Motion system executes
custom worklets on a Hermes instance (Exact repo LLP 0297), so
worklet-dependent features gate off in Exact Native's no-JS profiles (Exact
LLP 0331 §5.4). If LLP 0144 is accepted, those promoted surfaces declare
motion descriptors and the compositor executes them—no per-frame app-side
code or language runtime on the animation path. The still-open work is the
versioned Exact-to-LLP-0008 mapping and the disposition of features that
genuinely require per-frame app logic.

## Alternatives considered

### Full unified renderer first

Rejected as the first milestone. It may eventually be the right architecture, but it is too much work to serve as Expose's first product differentiator.

### Keep animations app-driven

Rejected. This is the default failure mode on platforms where UI smoothness depends on app health. Expose should specifically avoid that.

### Framework-private motion APIs

Rejected. The motion contract is framework-neutral: Exact and Exact Native use
the public declarative path, and any activated compatibility host maps into the
same contract rather than receiving a private escape hatch.

### Restrict compositor ownership to system UI only

Rejected. That would improve the shell but not the app experience, which is where Expose needs to differentiate.

## Implementation plan

### Phase 1: Motion protocol and shell integration

- Define the framework-neutral layer and transaction protocol between Exact
  producers and the compositor; this is the v1 fast path
- Implement compositor-owned transforms, opacity, and clipping
- Move launcher and app switcher transitions onto the protocol
- Implement swipe home and edge back as compositor-owned gestures

### Phase 2: Public SDK

- Expose declarative motion primitives through the public Exact SDK and
  framework adapters
- Support screen transitions, sheets, and shared-element transitions
- Add interruption semantics and spring/timing curves
- Dogfood in launcher and settings

### Phase 3: Stall resilience

- Add a benchmark mode that injects deliberate JS stalls
- Verify supported transitions remain smooth during stalls
- Expand the set of compositor-owned gestures and transitions

### Phase 4: Advanced paths

- Keyboard-driven transitions
- Scroll-linked motion primitives
- Optional bridge into the deeper renderer/compositor work from LLP 0007

## Open questions

1. How closely should this API align with Exact Motion while remaining a
   framework-neutral Expose compositor contract, and which mappings should an
   optional Reanimated profile support?

2. What is the minimum layer feature set that makes shared-element transitions feel great without forcing a full scene-graph submission model?

3. Which visual properties are worth making compositor-owned in v1, and which should stay app-driven until there is hard evidence they matter?

4. How should accessibility settings such as Reduce Motion interact with compositor-native transitions and physics?

5. What is the right policy when an app attempts to use motion primitives that the compositor cannot safely or efficiently own yet?
