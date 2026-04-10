# LLP 0048: Display Phase and Refresh Rate Policy

**Type:** RFC
**Status:** Draft
**Systems:** Compositor, Display, Power, Performance
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-08
**Related:** LLP 0003, LLP 0010, LLP 0030, LLP 0035, LLP 0038, LLP 0042, LLP 0063, LLP 0071

## Summary

This RFC proposes a system-owned display timing policy for Expose. A `DisplayTimingService` should own:

- refresh-rate selection
- display-phase alignment
- input-triggered promotion to high refresh
- controlled downshift when content is static
- mode-switch hysteresis and power rules

The goal is not just high refresh rate. It is correct refresh rate at the correct moment, with the compositor and scheduler aligned to the same display timeline.

## Motivation

Phones often feel worse than their hardware should because display timing is incoherent:

- touch starts at 60Hz and ramps too slowly to 120Hz
- animations run at the wrong cadence for the current mode
- apps render just after the useful deadline instead of before it
- the system saves power in the wrong moments and wastes it in the wrong ones

Users do not experience "refresh rate" abstractly. They experience crispness, drag adhesion, scroll smoothness, and whether the display seems to wake up fast enough to match their intent.

## Design

### Product goals

1. Any active touch or gesture should promote the display to the best available interactive mode immediately.
2. Static scenes should drop to cheaper modes without visible instability.
3. Video playback should use cadence-friendly modes where supported.
4. Scheduler deadlines should be derived from actual display phase, not nominal frame rate alone.

### Content classes

The timing service should reason about a small number of scene classes:

- `direct_manipulation`
- `wake_unlock`
- `interactive_animation`
- `video_playback`
- `live_content`
- `mostly_static`
- `fully_idle`

These classes drive both refresh-rate policy and scheduler expectations, but they should be treated as **votes**, not as mutually exclusive world states. Mixed scenes are normal.

### Policy precedence

The timing service should resolve mixed scenes by precedence:

1. `direct_manipulation`
2. `wake_unlock`
3. `interactive_animation`
4. `video_playback`
5. `live_content`
6. `mostly_static`
7. `fully_idle`

Rules:

- the highest-precedence active class defines the interactive timing target for that moment
- lower-precedence classes may still contribute constraints, but they do not drag the system below the active higher-priority interaction target
- video cadence policy applies only when no higher-precedence interactive class is active
- once the higher-precedence class clears, the next eligible class resumes subject to hysteresis

LLP 0063's interaction mode is a valid **coarse hint** into this policy, but only as a tiebreaker within the range already allowed by the active content class. It may bias the choice toward the lower- or higher-power end of that range; it does not override content-class precedence.

This means, for example, that a sheet drag over video follows `direct_manipulation` timing while the drag is active, then returns to `video_playback` cadence once the interaction settles.

### Promotion rules

The following events should immediately request an interactive mode:

- touch down
- key down
- unlock start
- active scroll or drag
- compositor-owned transition start

Promotion should happen on touch-down, not after enough motion has accumulated to prove the interaction is real.

### Downshift rules

The system should downshift only after:

- content has been stable for a minimum hold interval
- no high-priority interaction is active
- no new frame burst is likely in the next short window

The policy should use hysteresis so the display does not flap between modes during intermittent activity.

### Display-phase alignment

The compositor, input predictor, and interaction scheduler should all reason against the same timing model:

- current hardware phase
- next useful presentation deadline
- estimated render budget for the current mode

This makes LLP 0030 more concrete because deadlines become physically tied to panel behavior.

### Video and special cases

The timing service should coordinate with media playback so 24fps, 25fps, and 30fps content can use cadence-friendly modes where the panel supports them. This policy should extend the video-specific reasoning already captured in LLP 0042 into a general system service.

Wake and unlock should also be treated as an explicit timing class rather than getting folded into a vague "interactive animation" bucket. That path is frequent enough to deserve its own precedence slot.

### Measurement

Expose should track:

- promotion latency from touch-down to high-refresh mode
- frame miss rate by display mode
- time spent in each mode by interaction type
- energy cost of incorrect promotion and late downshift

## Alternatives considered

### Always run at the highest refresh rate

Rejected. It wastes power and heat budget that could be spent elsewhere.

### Let each subsystem manage refresh rate independently

Rejected. The problem is cross-layer coordination, so the policy must be centralized.

### Rely on upstream Android or kernel LTPO infrastructure

Rejected. Stock LTPO/VRR drivers optimize for generic workloads without knowledge of Expose's compositor deadlines, gesture state, or interaction scheduler. Expose needs to drive mode selection from its own scene classification and interaction timeline, not react to framework hints after the fact.

## Implementation plan

### Phase 1

- Add a display timing service with scene classification and immediate promotion on touch.
- Export display-phase timing to the compositor and interaction scheduler.

### Phase 2

- Add stable downshift hysteresis and media cadence integration.
- Tune per-device mode-switch thresholds.

### Phase 3

- Add richer policy tied to thermal and battery constraints.
- Publish timing metrics through the benchmark suite.

## Open questions

1. How much VRR support is realistically available on the initial target devices under mainline-friendly stacks?
2. What promotion delay is acceptable before users perceive "late 120Hz"?
3. Which scenes should intentionally stay below max refresh even while live?
