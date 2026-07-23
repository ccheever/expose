# LLP 0008: Compositor-Native Motion

**Type:** RFC
**Status:** Draft
**Systems:** Graphics, Compositor, Runtime, SDK
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-08
**Revised:** 2026-07-22
**Related:** LLP 0002, LLP 0004, LLP 0007, LLP 0010, LLP 0141

## Summary

This RFC proposes that Expose's first platform-defining feature should be **compositor-native motion for apps** (originally framed around Expo apps; per LLP 0141 the contract serves Exact and Expo apps equally, and doubles as the no-JS motion story for Exact Native shell surfaces). Rather than waiting for a fully unified renderer, Expose should let Expo apps declare transitions, gestures, and animation graphs that are executed by the compositor/render service itself. Once committed, these animations continue smoothly even if the app's JS thread stalls.

The key idea is narrow and pragmatic: **own motion before owning all rendering**. Start with a layer-tree / surface-based model that lets the compositor animate transforms, opacity, clipping, corner radius, shadows, and system gestures independently of app frame production. This creates a user-visible differentiator much sooner than a full scene-graph renderer while also serving as a stepping stone toward the broader renderer/compositor work in LLP 0007.

This layer/surface transaction model is the **chosen v1 render contract** for Expose. Shared-memory scene-graph submission and a fully unified renderer remain later, benchmark-gated options rather than current platform assumptions.

## Motivation

Expose needs a first differentiator that users can feel immediately. "Built on Expo" is interesting to developers, but it is not yet a product advantage users can perceive. Smooth, interruptible, low-latency motion is different: people notice it within seconds.

This is especially important for the React Native / Expo stack:

- **JS stalls are real.** Even well-written React Native apps occasionally pause due to GC, expensive reconciliation, synchronous native calls, or heavy startup work.
- **Users blame the OS, not the app.** If system gestures or app transitions hitch, the whole platform feels cheap.
- **We control both sides of the interface.** Expose controls the compositor and the primary app framework, so we can define a motion protocol that would be impossible on Android or desktop Linux.

Most importantly, this is a better first bet than "solve rendering completely." LLP 0007 is ambitious and potentially valuable, but it is still a large multi-year graphics project. Compositor-native motion captures much of the experiential upside sooner:

- system gestures remain fluid under load
- app transitions feel native and consistent
- animation policy becomes part of the platform, not per-app improvisation
- Expo gets a concrete feature that is uniquely better on Expose

## Design

### Scope

This RFC covers **motion ownership**, not a full unified renderer.

Initial scope:

- Exact and Expo apps (the original draft said "Expo apps only"; LLP 0141 makes Exact a co-equal client of the same motion contract — the compositor boundary is framework-neutral)
- compositor-owned transitions and gestures
- compositor-owned interpolation and spring physics
- animation of supported visual properties on committed layers
- graceful behavior when the app stops producing frames temporarily

Out of scope for the first implementation:

- full scene-graph rasterization in the compositor
- arbitrary app-defined drawing in the compositor
- ~~non-Expo apps on the fast path~~ *(superseded 2026-07-23: LLP 0141 makes the fast path framework-neutral — Exact apps, Expo apps, and Exact Native shell surfaces are co-equal clients; apps outside those tiers remain out of scope)*
- replacing Skia as the initial renderer

### Product goal

Expose should make the following statement true:

> An Expo app on Expose should keep system gestures and core transitions smooth even when the JS thread is briefly stalled.

That is the feature. Everything else in this RFC exists to make that statement mechanically true.

### Architecture

The first implementation uses a **layer protocol**, not a full scene-graph protocol. This is the v1 app-to-compositor contract for Expose.

Each Expo app exposes a committed tree of visual layers to the render service:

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
App renders layer contents using the current app renderer (initially Skia/Fabric-backed surfaces).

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

Expose should provide a public Expo-facing motion API that compiles down to compositor-native primitives.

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
- no visible hitch in supported compositor-owned transitions during a 100 ms JS stall
- sub-frame response for system gesture onset on supported hardware
- identical motion behavior across first-party Expo apps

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

This motion model is framework-neutral at the compositor boundary: Exact apps and Expo apps are co-equal clients of the same descriptor and transaction contract. Beyond that, LLP 0141 assigns this RFC a second job: **compositor-native motion is the designated no-JS motion story for Exact Native shell surfaces.** Exact's own Motion system executes worklets on a Hermes instance (Exact repo LLP 0297), so worklet-dependent features gate off in Exact Native's no-JS profiles (Exact LLP 0331 §5.4). On Expose, shell surfaces declare motion descriptors and the compositor executes them — no per-frame app-side code, no language runtime on the animation path. Design work owned by LLP 0141: mapping Exact's motion descriptor surface onto this RFC's transaction model, and deciding which Exact Motion features remain gated on Expose because they genuinely require per-frame app logic.

## Alternatives considered

### Full unified renderer first

Rejected as the first milestone. It may eventually be the right architecture, but it is too much work to serve as Expose's first product differentiator.

### Keep animations app-driven

Rejected. This is the default failure mode on platforms where UI smoothness depends on app health. Expose should specifically avoid that.

### Native-only motion APIs outside Expo

Rejected. The original point was to make Expo the privileged path that gets the best motion model on the platform. *(Superseded framing, 2026-07-23: per LLP 0141 the motion contract is framework-neutral — the point is that the SDK-level declarative motion API is the privileged path, for Exact and Expo clients alike, rather than native-only escape hatches.)*

### Restrict compositor ownership to system UI only

Rejected. That would improve the shell but not the app experience, which is where Expose needs to differentiate.

## Implementation plan

### Phase 1: Motion protocol and shell integration

- Define the layer and transaction protocol between Expo runtime and compositor; this is the v1 fast path
- Implement compositor-owned transforms, opacity, and clipping
- Move launcher and app switcher transitions onto the protocol
- Implement swipe home and edge back as compositor-owned gestures

### Phase 2: Public SDK

- Expose declarative motion primitives through the public Expo SDK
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

1. How closely should this API align with existing Expo/Reanimated mental models versus introducing a new Expose-specific motion layer?

2. What is the minimum layer feature set that makes shared-element transitions feel great without forcing a full scene-graph submission model?

3. Which visual properties are worth making compositor-owned in v1, and which should stay app-driven until there is hard evidence they matter?

4. How should accessibility settings such as Reduce Motion interact with compositor-native transitions and physics?

5. What is the right policy when an app attempts to use motion primitives that the compositor cannot safely or efficiently own yet?
