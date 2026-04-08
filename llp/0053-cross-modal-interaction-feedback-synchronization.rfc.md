# LLP 0053: Cross-Modal Interaction Feedback Synchronization

**Type:** RFC
**Status:** Draft
**Systems:** UX, Input, Audio, Performance
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-08
**Related:** LLP 0008, LLP 0010, LLP 0014, LLP 0018, LLP 0026, LLP 0030, LLP 0046

## Summary

This RFC proposes a synchronization layer for interaction feedback across visuals, audio, and haptics. Expose should treat many high-value interactions as a single timed event that may fan out into multiple channels:

- visual
- haptic
- audio

The OS should schedule those channels against one interaction timeline, compensating for known hardware latencies so they feel like one event to the user.

## Motivation

A premium-feeling interaction is rarely visual only. Examples:

- keyboard key press
- camera shutter
- toggle commit
- lock and unlock
- notification arrival

If the haptic is late, or the click sound leads badly, or the animation settles after the tactile pulse, the whole interaction feels sloppy even if each individual subsystem is good in isolation.

## Design

### Product goals

1. High-value interaction cues should feel unified across modalities.
2. Synchronization policy should be device-aware and measurable.
3. Apps should benefit through semantic events, not raw per-channel micromanagement.

### Feedback timeline

Expose should add an `InteractionFeedbackService` that accepts semantic events such as:

- `keyboard_key`
- `toggle_commit`
- `camera_shutter`
- `unlock_success`
- `notification_arrival`

Each event may declare one or more channels. The service schedules them so the perceived onset is aligned after accounting for:

- actuator spin-up
- audio output latency
- visual presentation latency

### Channel ownership

The synchronization service coordinates timing across channels but does not own the channels themselves:

- **Haptic channel:** owned by LLP 0046's `HapticsService`, which handles calibration, envelope compilation, and motor control
- **Audio channel:** owned by LLP 0026's audio mixing and session infrastructure
- **Visual channel:** owned by the compositor and interaction scheduler from LLP 0008 and LLP 0030

The feedback service dispatches pre-timed requests to each channel owner. It does not duplicate their calibration data or bypass their policy rules. Per-device compensation offsets live in the feedback service; per-channel calibration (e.g., actuator envelopes, audio output latency) lives in the channel owner.

### Ownership model

System interactions should use the service directly.

Third-party apps should normally trigger semantic events that the service maps into channel behavior. The service may suppress or degrade channels based on policy, mute state, and accessibility.

### Policy precedence

The synchronization layer is subordinate to semantic commitment and user policy.

Rules:

1. **Committed interaction semantics outrank synchronized cue delivery.** If a gesture or control state is still provisional under LLP 0033, only reversible visual preview is allowed.
2. **Audio and haptic cues must not fire from preview callbacks or other revocable gesture phases.** They may fire only from committed callbacks or from system-owned interactions whose semantics are already committed.
3. **User policy outranks requested synchronization.** Silent mode, DND, accessibility, and haptic/audio disablement may suppress channels even if the event would otherwise be synchronized.
4. **Visible response must not be delayed waiting for perfect cross-modal alignment.** If a secondary channel would arrive meaningfully late, the system should drop or degrade that channel rather than add latency to the primary visible response.

### Device compensation

Per-device profiles should include:

- audio lead or lag offsets
- haptic lead or lag offsets
- expected visual presentation delay for important surface classes

The same semantic event may need a different schedule on different phones.

### Scope

This RFC is not about synchronizing all media playback. It is specifically about short interaction cues where tens of milliseconds matter a lot perceptually.

### Measurement

Expose should test:

- key press visual-haptic skew
- shutter visual-haptic-audio skew
- toggle commit skew

Prefer external rig measurements where possible.

## Alternatives considered

### Let each subsystem fire independently

Rejected. That is exactly how timing drift appears.

### Expose raw sync primitives directly to apps

Rejected for the common case. Most apps need semantic events, not a latency-lab API.

### Synchronize by adding a fixed lead time to all secondary channels

Rejected. Hardware latencies vary by channel and device — a haptic actuator's spin-up time differs from audio output latency, and both differ across phones. A fixed offset would be reliably wrong on most hardware. Per-device, per-channel compensation profiles are necessary.

## Implementation plan

### Phase 1

- Add a feedback service and a small semantic event set.
- Integrate keyboard, shutter, and toggle interactions.

### Phase 2

- Add device compensation profiles and measurement tooling.
- Integrate notification and lock-state transitions.

### Phase 3

- Refine app-facing semantic APIs and accessibility policy.
- Publish synchronization metrics in the benchmark suite where appropriate.

## Open questions

1. Which interaction events are important enough to warrant explicit synchronization support?
2. How much per-device calibration is necessary before this materially helps?
3. Should app-facing APIs expose any timing hints beyond semantic event names?
