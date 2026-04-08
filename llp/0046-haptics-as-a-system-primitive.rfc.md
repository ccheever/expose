# LLP 0046: Haptics as a System Primitive

**Type:** RFC
**Status:** Draft
**Systems:** Input, Audio, UX, Performance
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-08
**Related:** LLP 0004, LLP 0010, LLP 0014, LLP 0018, LLP 0026, LLP 0030, LLP 0036

## Summary

This RFC proposes that Expose should treat haptics as a core system primitive rather than a thin vibration API. The OS should provide:

- a semantic haptic event catalog for common interactions
- a low-latency trigger path for system-owned interactions
- device-specific calibration so the same semantic event feels consistent across hardware
- explicit integration with keyboard, camera, notifications, media controls, and system gestures

The product goal is simple: haptics should contribute to perceived precision and quality, not feel like an afterthought.

## Motivation

People feel haptic quality immediately. Keyboard taps, toggle snaps, shutter confirmation, notification pulses, and lock/unlock feedback all shape whether a phone feels expensive or cheap.

Expose already plans to invest heavily in motion, gestures, and keyboard latency. Without equally deliberate haptics, those interactions will still feel incomplete:

- the keyboard may render quickly but still feel mushy
- a camera shutter can look instant yet feel late
- sheets and toggles can animate well but lack tactile confidence
- app and system interactions will drift apart if every app improvises its own vibration patterns

The system should therefore own the timing, calibration, and semantic meaning of high-value haptic events.

## Design

### Product goals

Expose should make the following statements true:

1. Common system interactions have recognizable, consistent tactile feedback.
2. Keyboard and shutter haptics land close enough to visual feedback to feel intentional.
3. Third-party apps get a good semantic API, but cannot freely spam raw motor control on the hot path.

### Architecture

Expose should add a `HapticsService` with four responsibilities:

1. Maintain device-specific actuator capability data and calibration parameters.
2. Compile semantic haptic events into hardware-specific envelopes.
3. Provide a low-latency trigger path for system-owned interactions.
4. Enforce policy for app-triggered haptics, including accessibility and mute rules.

The service should support two API layers:

- `semantic` events such as `key_press`, `toggle_on`, `toggle_off`, `selection_change`, `success`, `warning`, `shutter`, `incoming_call_pulse`
- `privileged pattern` access for a small set of system components that truly need custom envelopes

Raw arbitrary waveform control should not be part of the ordinary SDK.

### Timing classes

Haptic events should be divided into three timing classes:

1. `interaction_critical`
Examples: keyboard key down, shutter press, lock/unlock confirmation, committed toggle.

2. `interaction_linked`
Examples: picker detents, sheet settling, scrubber ticks, scroll-to-top completion.

3. `ambient`
Examples: notification patterns, charging confirmation, background status pulses.

`interaction_critical` events should be able to bypass normal service scheduling and ride the same interaction timeline infrastructure as LLP 0030.

### Device calibration

Expose should store per-device calibration profiles covering:

- actuator spin-up latency
- amplitude response curve
- minimum perceivable pulse width
- preferred envelopes for semantic events
- lead or lag offsets needed for synchronization with audio and visuals

The semantic API is the portable contract. Calibration profiles are how the OS keeps that contract believable on different phones.

### Policy and accessibility

The haptics system should integrate with:

- silent mode and DND
- accessibility settings such as reduced haptics
- thermal and battery saver policy
- focus and foreground ownership

The system should distinguish between:

- `essential interaction haptics`
- `notification and ringtone haptics`
- `decorative app haptics`

These categories should not share identical suppression rules.

### SDK surface

Ordinary apps should use semantic calls such as:

- `Haptics.perform("selection_change")`
- `Haptics.perform("success")`
- `Haptics.perform("impact_light")`

Expose should also publish hooks from standard system primitives so apps do not have to manually trigger haptics for every control.

### Relationship to cross-modal synchronization

`HapticsService` owns the haptic channel: calibration, envelope compilation, and motor control. LLP 0053's `InteractionFeedbackService` is the cross-channel coordinator that schedules haptic events alongside visual and audio cues. `HapticsService` should expose a low-latency dispatch interface that the feedback service can call with pre-compiled envelopes and device-compensated timing offsets.

Apps that call `Haptics.perform()` directly bypass cross-modal synchronization. For interactions where audio or visual alignment matters, the preferred path is through LLP 0053's semantic events, which route to `HapticsService` internally.

### Measurement

The benchmark suite should add:

- key-press to actuator onset latency
- shutter press to haptic onset latency
- cross-device semantic consistency checks

## Alternatives considered

### Thin raw vibration API only

Rejected. It produces inconsistent feel and forces every app to rediscover the same tactile language.

### Haptics only for notifications

Rejected. Most perceived quality comes from interaction haptics, not background alerts.

### Defer to a cross-platform haptics abstraction

Rejected. Timing requirements for interaction-critical haptics are too tight for a generic abstraction layer. The system needs direct control over actuator scheduling and device-specific calibration. A cross-platform API can exist on top of the semantic layer, but it cannot replace the native timing path.

## Implementation plan

### Phase 1

- Add `HapticsService` and a semantic event catalog.
- Calibrate target devices for a small set of high-value events.
- Integrate with the system keyboard and camera shutter.

### Phase 2

- Add system-control integration for toggles, pickers, sheets, and lock/unlock.
- Add accessibility and mute-policy support.
- Extend benchmark coverage.

### Phase 3

- Add richer semantic categories and carefully bounded app-facing APIs.
- Investigate tightly synchronized audio-plus-haptic events with LLP 0053.

## Open questions

1. What haptic latency is actually achievable on the target devices with mainline-friendly drivers?
2. Which events deserve dedicated semantic names versus generic impact categories?
3. How much raw control, if any, should privileged third-party apps receive?
