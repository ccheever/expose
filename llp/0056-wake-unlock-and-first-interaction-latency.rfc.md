# LLP 0056: Wake, Unlock, and First Interaction Latency

**Type:** RFC
**Status:** Draft
**Systems:** UX, Performance, Runtime, Compositor
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-08
**Related:** LLP 0010, LLP 0014, LLP 0017, LLP 0029, LLP 0030, LLP 0035

## Summary

This RFC proposes that Expose treat wake and unlock as a first-class latency pipeline rather than a loose sequence of independent steps. The path from:

- power button or lift
- to screen-on
- to unlock confirmation
- to first meaningful touch response

should be planned, measured, and optimized as one golden interaction.

## Motivation

Users repeat this flow constantly. A phone that scrolls beautifully once awake can still feel second-rate if:

- the display wakes late
- brightness ramps poorly
- biometric confirmation feels slow
- the first post-unlock swipe or tap lands into a half-ready shell

This is one of the highest-frequency trust-building interactions on the device.

## Design

### Product goals

1. Wake should produce immediate visual acknowledgement.
2. Unlock should hand off into a ready shell or target app without dead air.
3. The first post-unlock interaction should feel fully live, not like the device is still catching up.

### Pipeline stages

Expose should explicitly model each stage with an owner and a target budget:

| Stage | Target | Notes |
|---|---|---|
| 1. Wake trigger accepted | < 10ms | Kernel and power HAL |
| 2. Display power-up and initial brightness | < 50ms from wake | Panel-dependent; includes initial brightness ramp |
| 3. Lock-screen render ready | < 100ms from wake | Compositor should have a warm lock surface |
| 4. Biometric or credential confirmation | < 300ms from wake | Sensor + matching; hardware-dependent |
| 5. Unlock transition start | < 20ms from auth success | Compositor-owned transition |
| 6. Home or target app first useful frame | < 150ms from auth success | Depends on LLP 0029 readiness |
| 7. First post-unlock interaction readiness | < 200ms from auth success | The real "done" — a tap or swipe must find a live surface |

These budgets are initial targets for reference devices. The total wake-to-first-interaction target is under 500ms. Per-stage budgets should be validated and tuned through LLP 0054's calibration process.

### Coordination with readiness

The unlock path should cooperate with LLP 0029 so likely next surfaces are already at least snapshotted or primed when unlock begins.

### Immediate feedback

The system should acknowledge wake intent fast through some combination of:

- display activation
- subtle haptic or audio cue where appropriate
- a lock-screen or ambient surface that is ready even before everything else is

### First-interaction guarantee

Unlock should not be declared "done" merely because a transition ended. The real product requirement is that the next swipe, tap, or key press finds a live surface.

### Measurement

Expose should add benchmark stages for:

- button or lift to first visible pixel
- biometric success to transition onset
- biometric success to first useful home or app frame
- unlock complete to first scroll or tap response

## Alternatives considered

### Treat wake, unlock, and readiness as separate problems

Rejected. That is organizationally neat but product-wise wrong.

### Optimize only average unlock time

Rejected. The tail cases and the first interaction after unlock matter just as much.

### Pre-render the home screen continuously in the background

Rejected. The power cost of keeping a rendered home surface hot during standby outweighs the latency benefit. LLP 0029's readiness service provides a better tradeoff: snapshot and prime likely next surfaces during idle windows rather than rendering continuously.

## Implementation plan

### Phase 1

- Define pipeline stages and measurement hooks.
- Optimize wake acknowledgement and shell readiness.

### Phase 2

- Integrate with readiness service and biometric state transitions.
- Add first-interaction readiness checks.

### Phase 3

- Tune brightness ramp, haptic cues, and transition choreography per device.
- Publish wake and unlock traces as part of the golden scoreboard.

## Open questions

1. Which wake sources should be optimized first: button, lift, tap, or biometric-only flows?
2. How much lock-screen work can be prepared before a wake event without hurting standby power?
3. Which parts of the unlock path should be compositor-owned versus app or service owned?
