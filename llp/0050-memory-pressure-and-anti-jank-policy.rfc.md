# LLP 0050: Memory Pressure and Anti-Jank Policy

**Type:** RFC
**Status:** Draft
**Systems:** Runtime, Kernel, Performance, Power
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-08
**Related:** LLP 0010, LLP 0016, LLP 0017, LLP 0029, LLP 0030, LLP 0032, LLP 0038, LLP 0051, LLP 0055

## Summary

This RFC proposes a memory-pressure policy for Expose that optimizes for visible interaction quality rather than generic cache retention. The system should:

- reclaim and compact proactively during idle windows
- preserve headroom for the foreground app, current interaction, and likely next app
- avoid heavy reclaim, writeback, and destructive trimming during active interactions
- define predictable kill and trim tiers for suspended and background apps

The goal is simple: memory pressure should not suddenly turn into foreground jank.

## Motivation

A phone can have a fast compositor and still feel bad if the foreground path collides with:

- page faults on launch or resume
- synchronous reclaim during a scroll
- aggressive cache eviction just before an app switch
- image decode and upload work that tips the system into pressure at the wrong moment

Users do not experience these as "memory management." They experience them as random stickiness and hesitation.

## Design

### Product goals

1. Foreground interactions should almost never trigger emergency reclaim.
2. Launch and resume should benefit from preserved hot working sets.
3. Background trimming should be deliberate, legible, and biased toward idle time.

### Memory classes

The system should maintain four high-level memory classes:

- `active_interaction`
- `foreground_ready`
- `warm_background`
- `cold_background`

Memory decisions should favor them in that order.

### Budget precedence

When memory or reclaim budget is tight, Expose should allocate it in this order:

1. active interaction working set
2. first useful frame for the foreground target
3. visible and near-viewport assets needed immediately after that
4. warm background retention
5. speculative prewarm, broad prefetch, and quality-upgrade work

This precedence should be enforced through a shared budget manager rather than by asking each subsystem to "be careful."

### Interaction shield

During an active interaction timeline from LLP 0030, the system should aggressively avoid:

- synchronous compaction
- large writeback bursts
- deep reclaim that steals CPU from visible work
- speculative prewarm beyond already-admitted tasks

This does not mean ignoring memory pressure forever. It means the system should postpone expensive reactions until the visible milestone is satisfied whenever possible.

### Idle-time cleanup

When the device is idle, charging, or otherwise in a safe background window, the system should:

- trim cold app working sets
- compact fragmented memory
- push large writeback
- derive and cache startup artifacts from LLP 0032
- reduce the chance of later emergency reclaim

### App tiers

Apps should move through memory tiers that align with the lifecycle model in LLP 0016:

- `active`
- `suspended_hot`
- `suspended_warm`
- `terminated_relaunchable`

Snapshots and readiness tiers from LLP 0029 make it more acceptable to terminate colder apps, but only if the handoff quality remains good.

### Runtime and app hooks

Expose should provide explicit pressure signals:

- `normal`
- `warning`
- `critical`

But app callbacks are advisory. The OS remains authoritative on trimming, freezing, and killing.

### Admission control for expensive work

Large image decode, upload bursts, and speculative prewarm should consult a shared budget manager rather than independently assuming memory is available.

That manager should be authoritative across subsystems. Feed pipelines, artifact derivation, readiness prewarm, and other opportunistic work may request budget, but they do not get to overrule interaction shielding or foreground headroom targets.

LLP 0051's velocity-aware feed and image pipeline is a key consumer of this budget. Its decode, upload, and prefetch work should consult the shared budget manager and shed speculative work before expanding memory pressure during active interactions.

### Coordination with thermal policy

Memory pressure and thermal pressure often arrive together and should not be managed in isolation. LLP 0055 defines a thermal degradation ladder that sheds speculative and background work first; this RFC's interaction shield and idle-time cleanup policy should share the same interaction-protection semantics.

When both memory and thermal pressure are active simultaneously, the combined policy should:

- use a single interaction-protection window rather than two independent shields
- apply the more aggressive of the two shed-work schedules
- avoid contradictions where one policy reclaims work the other is trying to preserve

### Measurement

Expose should track:

- interaction-time reclaim events
- major faults during launch and resume
- foreground frame misses correlated with pressure
- kill and trim reasons by app tier

## Alternatives considered

### Traditional best-effort Linux reclaim only

Rejected. It optimizes for general throughput, not for the specific moments users feel.

### Keep as many apps resident as possible

Rejected. A warm background app is not worth more than a smooth foreground interaction.

### Centralized memory manager that replaces Linux VM entirely

Rejected. Linux's virtual memory subsystem has decades of optimization for page replacement, writeback, and compaction. The goal is to layer interaction-aware policy on top — steering when and how aggressively Linux reclaims — not to replace the VM with a custom allocator.

## Implementation plan

### Phase 1

- Define memory classes and app tiers.
- Add tracing for faults, reclaim, and writeback during golden interactions.

### Phase 2

- Add idle-time cleanup policy and interaction shields.
- Add explicit pressure signals to apps and runtimes.

### Phase 3

- Integrate with readiness, artifact caching, and feed/image admission control.
- Tune kill and trim policy on reference devices.

## Open questions

1. How much reserved headroom should Expose keep for the foreground app and likely next app?
2. Which Linux primitives give the best tradeoff among reclamation quality, predictability, and implementation cost?
3. When should the system sacrifice warm background retention in favor of fewer launch-time page faults?
