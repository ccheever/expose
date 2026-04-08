# LLP 0055: Thermal Degradation Policy for Interaction Quality

**Type:** RFC
**Status:** Draft
**Systems:** Power, Performance, Compositor, Runtime
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-08
**Related:** LLP 0010, LLP 0017, LLP 0030, LLP 0035, LLP 0041, LLP 0042, LLP 0048, LLP 0049, LLP 0050

## Summary

This RFC proposes a thermal policy for Expose that protects interaction quality before sacrificing visible responsiveness. When the device gets hot, the system should degrade less-important work and visual expense first:

- speculative prewarm
- background processing
- expensive visual effects
- heavy decode and upload
- display peak behavior that is not needed for the active interaction

Only after those measures are exhausted should the system tolerate meaningful degradation of direct-manipulation quality.

## Motivation

Thermal pressure is one of the main reasons phones feel worse after a few minutes of use. The common failure mode is not just "lower benchmark score." It is that the phone keeps spending heat on the wrong things and then drops frames in the moments users notice.

Expose should define an explicit degradation ladder instead of letting throttling emerge as an accident of independent subsystems.

## Design

### Product goals

1. Under thermal pressure, preserve active interaction quality as long as possible.
2. Make degradation legible and ordered rather than chaotic.
3. Let subsystems cooperate on one thermal policy instead of fighting over the remaining budget.

### Thermal states

Expose should define a small set of thermal states:

- `nominal`
- `warm`
- `hot`
- `critical`

Each state maps to an allowed quality envelope for major subsystems.

### Policy precedence and quality floor

Thermal policy must respect LLP 0004's product bar as far as hardware allows.

Rules:

1. **Active direct manipulation, typing, and first-useful-frame work outrank passive polish.**
2. **Thermal policy should cut speculative work, background work, and expensive effects before it cuts visible interaction quality.**
3. **For active direct manipulation, 60fps remains the intended floor.** Thermal policy may reduce refresh ambition above 60fps, visual richness, and passive animation quality first.
4. **Dropping below the 60fps interaction floor is a last-resort `critical`-state exception, not a normal thermal tactic.** If hardware-enforced throttling makes that unavoidable, Expose should record it as a visible exception rather than silently treating it as acceptable degradation.

### Degradation ladder

As the system moves upward in thermal severity, it should shed work roughly in this order:

1. speculative prewarm and background derivation
2. non-essential background sync and indexing
3. expensive visual effects such as heavy blur and shadow quality
4. image decode and upload budgets outside the current viewport
5. HDR peaks and aggressive display behavior
6. display refresh-rate downshift — request lower interactive modes from LLP 0048's `DisplayTimingService` while preserving the 60fps interaction floor
7. non-critical animation richness or passive frame targets

The intent is to spend heat on what the user is actively doing now.

### Interaction protection

During active touch, typing, or system gesture work, the scheduler and compositor should continue treating visible response as the top priority even in `hot` state. Thermal policy changes what else gets cut first.

This interaction-protection concept should share semantics with LLP 0050's interaction shield for memory pressure. When both thermal and memory pressure are active simultaneously, the system should use a single interaction-protection window and apply the more aggressive of the two shed-work schedules rather than running two independent policies that may contradict each other.

### Reporting and observability

Subsystems should be able to ask:

- current thermal state
- current quality envelope
- whether they are being asked to degrade or recover

This should integrate with AI, media, and brightness policy where those systems already reason about thermal headroom.

## Alternatives considered

### Let each subsystem handle thermal pressure independently

Rejected. That leads to duplicated work and the wrong parts of the stack giving up first.

### Keep quality constant until hard throttling

Rejected. Controlled graceful degradation is better than a sudden collapse.

### Expose thermal state to apps and let them self-manage

Rejected as the primary mechanism. Apps will not voluntarily degrade their own quality in a coordinated way — each app optimizes for itself. System-level coordination is necessary to enforce the degradation ladder. Apps may receive advisory thermal signals (as noted in Reporting), but the OS decides what gets cut and when.

## Implementation plan

### Phase 1

- Define thermal states and a shared policy surface.
- Cut speculative and background work first.

### Phase 2

- Add compositor, image, and display quality ladders.
- Benchmark heat-heavy scenarios against the degradation ladder.

### Phase 3

- Tune per-device thermal policy with LLP 0054.
- Integrate with release criteria for long-running interactions.

## Open questions

1. Which degradations are least visible to users during active use?
2. How quickly should the system recover quality when thermal state clears?
3. Which workloads need custom ladders instead of the default global ordering?
