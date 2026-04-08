# LLP 0032: Derived Artifact Cache and Ahead-of-Time Preparation

**Type:** RFC
**Status:** Draft
**Systems:** Distribution, Runtime, Graphics, Performance
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-08
**Related:** LLP 0003, LLP 0009, LLP 0010, LLP 0029

## Summary

This RFC proposes a **Derived Artifact Service** for Expose: a system component that uses the content-addressed package store to build and manage local, device-specific artifacts that make apps start and render faster.

Examples include:

- Hermes bytecode and startup profiles
- native-module compatibility and prelink metadata
- shader and pipeline caches
- preprocessed image variants and mip chains
- optional text, font, and glyph warm seeds

The central idea is simple:

> If Expose already has immutable package bytes in a local store, it should do expensive derivation work at install time, update time, idle time, or charging time rather than in front of the user's finger.

## Motivation

LLP 0009 already gives Expose a strong base:

- immutable package objects
- local content-addressed storage
- atomic activation
- caching and prefetching hooks

That is more than a packaging story. It is also a performance opportunity.

Today, many expensive costs still tend to happen too late:

- runtime bytecode preparation
- shader compilation
- driver pipeline cache misses
- asset transcodes
- compatibility validation for native components

LLP 0003 already explicitly calls out shader pre-compilation as an unresolved graphics question. LLP 0029's readiness design also depends on having useful launch-critical state available quickly. These are not separate topics. They are different faces of the same platform need:

> Derived work should happen when the device has time, not only when the user is waiting.

## Design

### Core architecture

Expose should add a **Derived Artifact Service** with three responsibilities:

1. **Build**
Generate device-specific artifacts from immutable package objects.

2. **Cache**
Store the resulting artifacts locally under strong cache keys.

3. **Serve**
Make those artifacts available to launch, render, and install paths without redoing the work.

The service should be tightly integrated with the local content-addressed store from LLP 0009, but it should remain conceptually distinct:

- package objects are the source of truth
- derived artifacts are disposable local accelerators

Readiness snapshots and other captures of live user-visible UI are explicitly **out of scope** for this RFC. Those belong to LLP 0029. This RFC is about reusable preparation outputs derived from package contents and local execution history, not about storing last-seen UI state.

### Two artifact families

Not all derived artifacts have the same sharing and invalidation model. Expose should distinguish two families clearly.

#### 1. Deterministic derived artifacts

These are pure or near-pure functions of:

- signed package objects
- runtime version
- device or driver state
- artifact builder version

Examples:

- Hermes bytecode generated from a shipped source bundle
- native-module compatibility validation results
- image transcodes from packaged assets
- shader or pipeline caches keyed to exact driver state

These artifacts may be shareable across installs on the same device when policy allows, because they do not encode user behavior or user data.

#### 2. Local adaptive artifacts

These depend on local execution history, route usage, or user-specific behavior.

Examples:

- startup profiles learned from actual launches
- route warm sets based on observed usage
- optional checkpoint or prewarm metadata informed by local startup traces
- glyph or text warm sets informed by real use

These artifacts must be scoped **per app install and per user/profile**. They are not general content-store entries and should never be treated as globally deduplicable across users or unrelated installs.

### Artifact classes

#### 1. Runtime preparation artifacts

For Expo / Hermes apps:

- Hermes bytecode generated from source bundles when not already shipped that way
- optional deterministic startup manifests declared by the package
- per-install startup profiles identifying modules and assets used before first useful frame
- optional per-install checkpoint metadata for bounded prewarm stages from LLP 0029

For native or hybrid apps:

- ABI compatibility validation results
- symbol or loader metadata that accelerates startup
- native-module manifest resolution caches

#### 2. Graphics preparation artifacts

- shader binaries or pipeline caches keyed to the exact device and driver stack
- package-declared startup-route graphics warm sets
- optional per-install route warm sets learned from actual launches
- precomputed render-state bundles for common shell and app surfaces when they are derived from packaged content rather than live user state

This is where Expose should resolve LLP 0003's shader pre-compilation question into concrete platform machinery.

#### 3. Asset preparation artifacts

- icon and splash variants at device-appropriate resolutions
- preprocessed image variants and mipmaps
- route skeleton assets declared by the package
- transcodes tuned for the local GPU or decoder path when useful

#### 4. Text and font preparation artifacts

More speculative, but potentially valuable:

- font fallback maps
- package-declared glyph warm seeds for launch surfaces
- cached text preparation metadata for packaged static strings or known route skeletons
- optional per-install text or glyph warm sets derived from observed usage

This should be treated cautiously. Text derivation is easy to overcomplicate and hard to invalidate correctly.

### Cache keys and invalidation

Derived artifacts must be keyed more narrowly than the app package digest alone.

Deterministic derived artifacts must include:

- source object digest or manifest digest
- app runtime version
- device model or device-class identifier
- CPU architecture
- OS build id
- GPU driver and graphics stack version where relevant
- artifact schema version

This is critical for shader and pipeline caches. A useful shader cache on one driver version may be wrong or worthless on the next.

Local adaptive artifacts must include all of the above **plus**:

- app install identity
- user or profile identity
- adaptive-profile version
- any relevant grant or route-state generation needed to invalidate stale learned state safely

This is the main boundary between "content-derived cache" and "local learned accelerator." The two should not share the same namespace or invalidation rules.

### Artifact lifecycle

Derived artifacts should be built in phases:

#### Phase A: install-critical derivation

Work required before first activation or clearly worth doing immediately.

Examples:

- bytecode preparation if missing
- basic native-module compatibility validation
- launch-critical icon and skeleton asset preparation

### Install and first-launch budget

Install-critical derivation must be strictly bounded so it does not undermine LLP 0009's URL-first and instant-loading goals.

Rules:

- manifest verification, object fetch, and install-record activation remain the only hard prerequisites inherited from LLP 0009
- derived-artifact work may run on the critical path only if it is expected to complete within a small bounded budget on reference devices
- target budget: no more than **100 ms p95** of additional first-open delay attributable to derivation on reference devices
- if an artifact class cannot meet that bound, activation proceeds on the lazy path and derivation is deferred to idle time, charging time, or post-first-frame background work
- URL-first execution must never require completion of broad speculative artifact preparation before first open

This means Expose should prefer "good enough now, better next time" over "compile everything before the user can start."

#### Phase B: idle opportunistic derivation

Work that is useful soon but not worth blocking install or first launch.

Examples:

- startup-route graphics warm sets
- additional image variants
- non-critical runtime profiles

#### Phase C: charging-time aggressive derivation

Heavier work safe to defer.

Examples:

- broader shader or pipeline caches
- deeper per-route startup analysis
- cache regeneration after OS or driver updates

### Relationship to LLP 0009

This RFC extends the package-store model rather than replacing it.

LLP 0009 says:

- install after manifest verification and object fetch
- cache objects locally
- support prefetch and delta transport later

This RFC adds:

- device-specific derived caches keyed from those objects
- lifecycle policy for when derivation happens
- rules for invalidating and rebuilding derived state

The package bytes remain immutable and signed. Derived artifacts do not become new trust roots.

### Security model

Derived artifacts are local cache outputs, not installable app contents.

Rules:

- derivation always starts from already-verified source objects
- artifacts are invalid if the source digest changes
- artifacts do not expand an app's declared authority
- artifacts are safe to delete and rebuild at any time
- no artifact should be executable merely because it exists in cache; normal launch policy still applies

For local adaptive artifacts, Expose should also assume:

- the artifact may reveal something about how this install is used
- therefore it is scoped and deleted with that install or user profile
- it must not be exported, deduplicated across users, or mistaken for a signed package object

If Expose ever accepts developer-supplied prebuilt artifacts, the system should treat them as hints and validate or ignore them according to local policy.

### Storage policy

Derived artifacts compete with app data, media, and normal store contents. They need explicit budgets.

Policy:

- per-app quotas for derived state
- global quotas by artifact class
- LRU or score-based eviction
- readiness-critical artifacts survive longer than purely speculative ones
- all artifacts are rebuildable; eviction should be aggressive when storage is tight

### Integration with LLP 0029

LLP 0029's App Readiness Service becomes much more effective if the Derived Artifact Service can provide:

- launch-critical runtime preparation
- route skeleton assets
- startup shader and pipeline caches
- startup profiles describing what to prime first

These two RFCs are deliberately complementary:

- LLP 0029 owns *when* readiness work happens
- this RFC owns *what* reusable derivation outputs make readiness cheap

### Measurement

LLP 0010 should measure derived-artifact effectiveness with metrics such as:

- cold-launch improvement from empty cache -> warm cache
- first-frame shader-compilation stall count
- install-time cost versus later launch win
- storage cost per artifact class
- cache hit rate for launch-critical artifacts
- first-open-from-URL latency impact attributable to derivation
- deterministic-artifact hit rate versus local-adaptive-artifact hit rate

This is especially important because ahead-of-time work can easily become speculative waste if not constrained by measurement.

## Alternatives considered

### Do everything at first launch

Rejected. That is the default bad path this RFC exists to avoid.

### App-managed caches only

Rejected as the primary strategy. The package store gives the OS better invalidation and budgeting leverage than ad hoc per-app cache logic.

### Shipping all artifacts in the package

Rejected as the main strategy. Many artifacts are device- and driver-specific, which makes packaged prebuilds awkward, large, and fragile.

## Implementation plan

### Phase 1: Core artifact model

- define artifact classes and cache-key schema
- integrate **deterministic** artifact storage with the content-addressed store
- create a separate **per-install / per-user adaptive artifact cache** with distinct namespace and invalidation rules
- support bytecode preparation and native-module validation caches

### Phase 2: Graphics artifacts

- implement shader and pipeline cache handling
- tie invalidation to OS build and driver changes
- measure first-frame jank reduction

### Phase 3: Readiness integration

- feed launch-critical artifacts into LLP 0029 prewarm stages
- generate route-level startup profiles
- prioritize first-useful-frame wins

### Phase 4: Opportunistic derivation

- add idle and charging-time derivation queues
- add storage budgeting and eviction policies
- tune the ratio of install-time cost to later launch benefit

## Open questions

1. Which artifact classes produce the best early wins: Hermes startup profiles, shader caches, or asset preprocessing?

2. Should apps be allowed to ship optional prebuilt artifact hints, and if so, how much trust or validation should Expose require before using them?

3. What is the right storage budget policy on 256 GB devices versus smaller future devices?

4. How portable are Vulkan pipeline caches across target driver updates on the devices Expose cares about?

5. Is there a useful text-preparation artifact class here, or should text stay mostly runtime-driven until measurement proves otherwise?
