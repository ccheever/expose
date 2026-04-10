# LLP 0029: App Readiness, Predictive Launch, and Resume

**Type:** RFC
**Status:** Draft
**Systems:** Runtime, Compositor, UX, Performance
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-08
**Revised:** 2026-04-10
**Related:** LLP 0008, LLP 0009, LLP 0010, LLP 0016, LLP 0018, LLP 0021, LLP 0030, LLP 0032, LLP 0050, LLP 0056

## Summary

This RFC proposes an **App Readiness Service** for Expose: a system component that makes app launch and app resume feel immediate by combining three ideas:

1. **render and semantic snapshots** of the app's last committed UI
2. **bounded predictive prewarming** driven by clear user-intent signals
3. **atomic handoff** from a snapshot or skeleton state to the app's first useful live frame

The goal is to make "tap app icon -> useful visual response" a system feature, not an emergent property of whichever app happens to initialize fastest.

This is the general-platform version of the camera prewarming idea in LLP 0018. Camera should not be the only thing on the phone that feels instant.

## Motivation

LLP 0010 already identifies **cold app launch**, **warm app launch**, and **suspend / resume** as golden interactions. Those are not secondary metrics. They are among the first things users feel when deciding whether a phone is fast or cheap.

Expose already has several pieces that point in the right direction:

- compositor-native motion in LLP 0008
- an iOS-style suspended-by-default app lifecycle in LLP 0016
- a content-addressed local store in LLP 0009
- a strong camera-specific readiness strategy in LLP 0018

But there is still a gap between those pieces:

- LLP 0008 ensures transitions can stay smooth after they start
- LLP 0016 ensures background work stays bounded
- LLP 0009 makes app bytes cheap to cache and fetch
- LLP 0018 makes the camera feel prewarmed

What is missing is a general answer to:

> How does Expose make an ordinary app feel ready before its process has fully caught up?

Without a system answer, launch quality becomes inconsistent:

- some apps will show black or blank states while starting
- warm resume quality will depend on ad hoc app code
- the shell will animate beautifully into content that is not actually ready
- "suspended by default" will be correct for power, but may feel punitive for UX

Expose should instead adopt a stronger rule:

> App readiness is system-owned, bounded, and visible in traces.

## Design

### Product goal

Expose should make the following statement true:

> Tapping or switching to an app should produce an immediate, stable visual response, followed by a fast handoff to live content.

"Immediate" does not mean the app is already fully resumed. It means the user sees the right thing moving right away, rather than waiting through uncertainty.

### Non-goals

This RFC does not propose:

- unlimited app background execution
- apps keeping arbitrary code running just to look fast later
- speculative network fetches that bypass declared background policy
- a shared Hermes instance across apps

Readiness must improve feel without reopening Android-style battery drains.

### Readiness over residency

This RFC is **not** a strategy for keeping the maximum number of app processes resident.

The point of readiness state is the opposite:

- snapshots, route skeletons, and primed startup artifacts let Expose protect foreground headroom without making launch feel bad
- colder background apps should be reclaimable when that preserves the current interaction or the next foreground target
- a suspended app with a valid snapshot and primed launch path is often more valuable than a half-resident app that forces reclaim during the next user action

LLP 0050 should therefore treat readiness state as the mechanism that makes more aggressive, interaction-aware reclaim acceptable, not as a reason to hoard memory.

### Core architecture

Expose should add an **App Readiness Service** with four responsibilities:

1. **Snapshot manager**
Captures and stores the last committed visual and semantic state needed for a future fast resume.

2. **Prediction engine**
Uses narrow, legible signals of user intent to decide when a small amount of prewarm work is justified.

3. **Prewarm engine**
Performs bounded preparation work before activation: mapping package objects, priming runtime state, and optionally spawning a process to a checkpointed startup stage.

4. **Activation coordinator**
Owns the handoff from shell animation -> snapshot or skeleton -> first useful live app frame.

### Snapshot model

Every foreground Expo app should be able to participate in the readiness system, but whether a particular snapshot may later be shown is determined by **system-owned visibility policy**, not by the app alone.

A readiness snapshot consists of:

- a **visual snapshot** suitable for immediate presentation during launch or resume
- a **semantic snapshot** partitioned into shell-visible activation metadata and app-private restoration metadata
- a **readiness token** that binds the snapshot to the installed app version, activation key, visibility class, and relevant grant or auth generations

The visual snapshot should come from the app's last committed layer tree or scene graph fragment rather than from an ad hoc screenshot path when possible. That keeps the snapshot close to the compositor's own representation.

The snapshot must obey the following rules:

- secure text contents are redacted
- password, payment, health, and similarly sensitive surfaces may opt out entirely
- stale snapshots are invalidated on app update, permission revocation, account logout, account switch, app-auth generation changes, or developer-declared incompatible state changes
- snapshots are per-install and per-user, never shared across app identities

### Snapshot visibility policy

Readiness snapshots are not just cache entries. They are user-visible surfaces and must obey a system-owned privacy policy.

At minimum, Expose should classify snapshot eligibility into:

- **public**: safe to show on ordinary unlocked surfaces and restricted surfaces such as lock-screen entry points
- **unlocked_only**: safe only after device unlock; never shown from locked entry points
- **auth_bound**: safe only if an app-specific auth or session generation still matches
- **forbidden**: never show a stored visual snapshot; use skeleton or placeholder instead

Rules:

- the system may tighten exposure relative to app hints, but app code may not broaden exposure beyond system policy
- the shell may read only the activation metadata needed to choose a placeholder, match an activation target, and drive transition choreography
- app-private restoration metadata is returned to the app after activation and is not interpreted as shell-visible content
- if the system cannot prove that a stored snapshot is safe for the current surface, auth state, and grant state, it must not show it
- lock-screen launches and similarly restricted surfaces may only reuse `public` snapshots; everything else falls back to a skeleton or placeholder until the relevant unlock or re-auth step completes

### Snapshot fallback hierarchy

When Expose activates an app, it should use the best available ready state in this order:

1. **Fresh visual snapshot** from the same app install whose activation key matches the incoming target and current visibility policy
2. **Route skeleton** packaged or declared by the app for startup
3. **System-generated placeholder** using icon, theme, and minimal metadata

The user should never see a blank black rectangle if a better placeholder exists.

### Activation key matching

A visual snapshot may be reused only when its **activation key** matches the launch or resume target closely enough that showing it will not mislead the user.

The activation key should include:

- app install identity
- route identity
- stable restoration key or route-instance key
- deep-link or entity identity for parameterized destinations when relevant
- account or session generation
- visibility class and auth requirements

Matching only the route template is not sufficient. If Expose knows the user is opening a different conversation, document, product, or other route instance than the one represented by the stored snapshot, it should skip that visual snapshot and use a route skeleton or system placeholder instead.

If Expose cannot match the route-instance identity with high confidence, it must also treat the visual snapshot as non-matching and fall back. Snapshot reuse should fail closed on ambiguity, not fail open on guesswork.

### Readiness tiers

The system should explicitly model app readiness in tiers:

1. **Cold**
The app is installed but no runtime or snapshot state is ready.

2. **Snapshotted**
The app is suspended or terminated, but Expose has a valid snapshot or skeleton for immediate visual response.

3. **Primed**
The OS has mapped code and other frequently used package objects into memory and prepared launch metadata.

4. **Prewarmed**
The process or runtime has advanced through an initial startup checkpoint and can reach first useful frame quickly.

5. **Active**
The app is foreground and live.

This tiering matters because not every interaction needs full prewarming. Often a good snapshot plus a primed launch path is enough.

### Predictive prewarming

Expose should perform predictive prewarming only on **high-confidence, bounded** signals of user intent.

Good signals include:

- touch-down on an app icon before touch-up commits launch
- an app card becoming the focused card in the multitasker
- a notification being pressed or expanded
- a deep link transition initiated from another app or system surface
- a lock-screen control or Live Activity likely to open a specific app
- recency-based app-switch behavior when the user is clearly moving through a known loop

Weak or noisy signals such as generic time-of-day guessing should be secondary at most.

### What prewarming may do

Prewarming should be staged. The system may stop at any stage if confidence drops or resources tighten.

#### Stage 1: Store and runtime priming

- verify install record and manifest compatibility
- map Hermes bytecode or native entrypoint objects from the content-addressed store
- open frequently used package objects
- pre-resolve font and asset metadata
- prepare known Binder connections or service descriptors

#### Stage 2: Renderer and asset priming

- warm shader or pipeline caches needed for startup surfaces
- prime glyph atlas seeds or image decode metadata if available
- prepare startup route skeleton assets

#### Stage 3: Process prewarm

- spawn the app process
- initialize the runtime through a bounded checkpoint
- stop before ordinary app execution or externally visible side effects resume normal behavior

Whether Stage 3 is used should depend on app class, memory pressure, and measured benefit. It is the most powerful and the most expensive stage.

### Prewarm execution contract

Stage 3 process prewarm is not ordinary background execution. It runs inside a **pre-activation sandbox** owned by the system.

Rules:

- the system, not the app, defines which startup checkpoints are safe to cross during prewarm
- app-provided checkpoint metadata is advisory only; it may select among system-defined checkpoints but may not create new authority boundaries
- the capability broker does not issue ordinary live capability leases during prewarm; network, sensors, camera, microphone, notifications, analytics emission, and other externally visible side effects remain denied unless a separate privileged system path already owns them
- Binder access during prewarm is limited to a narrow allowlist of startup-safe, read-mostly services and install metadata checks
- timers, pushes, durable writes, and user-visible callbacks remain suppressed until activation commit
- if prewarm code attempts disallowed side effects, the system aborts or demotes that prewarm attempt rather than silently broadening authority
- prewarmed state is always discardable; reclaiming it must not break the correctness of the later cold, primed, or snapshotted launch path

This keeps bounded process prewarm compatible with LLP 0016's suspended-by-default lifecycle and LLP 0021's lease-based authority model.

### Activation flow

The launch or resume flow should look like this:

1. the shell recognizes likely activation and may begin prewarm work
2. on launch commit, the compositor starts the transition immediately and opens two milestones: **first visible response** and **first useful frame**
3. the shell displays the best available snapshot or skeleton permitted by visibility policy and activation-key matching
4. the Activation Coordinator promotes only the work needed to satisfy the current milestone
5. the app may submit one or more candidate live committed transactions while startup or resume continues
6. the compositor performs an atomic handoff only when a transaction satisfies the route's **first useful frame** contract, not merely when the first live transaction arrives

If the useful-frame milestone is missed, the system should continue presenting the safest available fallback state and then degrade to a route skeleton or bounded live loading state rather than flashing a stale or obviously wrong snapshot indefinitely.

The key rule is:

> transition start does not wait for app readiness, and app readiness does not bypass transition ownership by the compositor

### Relationship to LLP 0008

LLP 0008 gives Expose compositor-owned motion over committed layers. This RFC extends the same philosophy to launch and resume:

- motion remains compositor-owned
- the app contributes the best current content state it has
- if the app is not yet live, the shell continues with snapshot or skeleton state

This means Expose should degrade as:

1. live content
2. last committed snapshot
3. route skeleton
4. system placeholder

Not:

1. live content
2. frozen black box

### SDK responsibilities

Expose should add a small public readiness contract to the Expo SDK.

Apps should be able to declare:

- route identity and stable restoration keys
- which screen or subtree counts as the **first useful frame**
- whether a route supports a skeleton state
- whether a route contains sensitive content that should not be snapshotted
- advisory checkpoint metadata for bounded process prewarm within system-defined safe phases

The first-useful-frame contract should be mechanically checkable from system-observable transaction structure or route markers. It should not rely solely on an arbitrary app callback saying "ready now."

Apps should not need to manually implement custom launch snapshot plumbing for common cases.

### Power and memory policy

Readiness must remain subordinate to battery and memory health.

Rules:

- prewarmed apps are the first foreground-adjacent state to be reclaimed under memory pressure
- snapshot-only state is preferred over live prewarmed processes when memory is tight
- speculative prewarm work must never grant network or sensor access by itself
- aggressive prewarm may be more permissive when charging, less permissive on low battery
- per-app and global budgets must cap the number of prewarmed processes and warmed assets

This keeps readiness compatible with LLP 0016's suspended-by-default lifecycle rather than undermining it.

### Measurement

LLP 0010 should add readiness-aware metrics for launch and resume:

- time to first visible response
- time to first useful live frame
- time from first candidate live transaction to useful-frame satisfaction
- snapshot-to-useful handoff gap
- percentage of launches served from snapshot, skeleton, or cold path
- memory cost of active readiness state
- energy cost of predictive prewarming

The point is not just to "feel faster." It is to know exactly when readiness helps and when it wastes work.

## Alternatives considered

### App-managed launch caches only

Rejected as the main strategy. It leads to inconsistent quality, duplicated work, and first-party/private cheats.

### No predictive prewarming

Rejected. Snapshot-only launch helps, but touch-down, notification, and app-switcher signals are too valuable to ignore.

### Shared Hermes service for all apps

Rejected. LLP 0016 already decided on per-app Hermes instances. Readiness should work within that isolation model.

### Unlimited warm processes

Rejected. That is just Android-style background residency with a different name.

## Implementation plan

### Phase 1: Snapshot-first resume

- define readiness snapshot schema, visibility classes, and activation keys
- capture visual + semantic snapshots on suspend
- integrate snapshots into launcher and multitasker activation flows
- add secure redaction and invalidation rules

### Phase 2: Primed launch path

- prime package objects from the content-addressed store
- warm startup metadata and launch-critical renderer state
- measure cold-launch improvements against LLP 0010 fixtures

### Phase 3: Predictive prewarm

- add touch-down, multitasker-focus, and notification-driven prewarm triggers
- enforce global and per-app budgets
- trace predictive hit rate and wasted prewarms

### Phase 4: Bounded process prewarm

- define system-owned safe startup checkpoints and the pre-activation sandbox
- allow selected apps or routes to prewarm through those checkpoints
- validate that energy cost is justified by scoreboard wins and that disallowed side effects remain mechanically blocked

## Open questions

1. Which system-defined startup checkpoint is the first one valuable enough to standardize for a Hermes-based Expo app: before JS evaluation, after route resolution, or after some smaller framework-initialization stage?

2. How should semantic snapshot data be partitioned between shell-visible activation metadata and app-private restoration data so readiness does not become an accidental app-state leak?

3. Should route skeletons be app-authored assets, system-derived structures, or both?

4. How should snapshot visibility policy interact with app-specific re-auth requirements such as biometric gates over already-unlocked devices?

5. How much of predictive prewarming should be deterministic and explainable versus statistically learned from user behavior?
