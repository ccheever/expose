# LLP 0054: Per-Device Feel Calibration and Tuning

**Type:** Plan
**Status:** Draft
**Systems:** Tooling, Performance, UX
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-08
**Related:** LLP 0004, LLP 0010, LLP 0033, LLP 0034, LLP 0035, LLP 0046, LLP 0047, LLP 0048

## Summary

This RFC proposes a formal per-device feel calibration program for Expose. The OS should not assume one universal set of constants for:

- touch filtering
- gesture thresholds
- spring parameters
- haptic amplitudes and offsets
- brightness ramp timing
- refresh-rate promotion and downshift policy

Instead, Expose should maintain device-specific parameter bundles validated through a repeatable tuning process on reference hardware.

## Motivation

Many of the highest-value "feel" improvements are real but fragile:

- touch prediction gains depend on digitizer characteristics
- a good spring on one screen size can feel wrong on another
- haptic envelopes vary by actuator
- brightness changes that feel smooth on one panel can feel abrupt on another

Apple's advantage here is not only architecture. It is ruthless per-device tuning. Expose should adopt that mindset explicitly.

## Design

### Product goals

1. Ship tuned parameters per reference device, not generic best guesses.
2. Make tuning data explicit, versioned, and reviewable.
3. Tie tuning back to the golden interactions benchmark suite.

### Parameter bundles

Expose should define per-device parameter bundles for high-leverage areas such as:

- touch prediction
- gesture recognizer thresholds
- scroll curves and directional lock thresholds
- display timing hysteresis
- brightness ramp speeds
- haptic gain and offsets

These bundles should be normal project artifacts, not hidden device-specific hacks.

### Calibration workflow

The workflow should include:

1. objective measurement on device
2. side-by-side subjective evaluation
3. benchmark trace review
4. signoff on parameter revisions

Some tuning is numeric, some is comparative, and both matter.

### Tooling

Expose should build a small "feel lab" harness that can:

- replay golden interactions consistently
- toggle candidate parameter sets quickly
- record traces and external measurements
- package parameter changes with their evidence

### Governance

Parameter changes should be treated as product changes. A new spring constant or edge threshold can alter the whole feel of the OS.

## Alternatives considered

### One parameter set for all devices

Rejected. That is simpler, but it throws away a major quality lever.

### Informal tuning only

Rejected. The best subjective decisions still need traceability and repeatability.

### Automated self-calibration at first boot

Promising as a supplement — the device could measure actuator response curves, audio latency, and touch-digitizer characteristics on first boot. But automated measurement cannot replace subjective evaluation for feel parameters like spring tension, gesture thresholds, and haptic intensity. Self-calibration should feed into the parameter bundle as measured baselines, not replace the human tuning workflow.

## Implementation plan

### Phase 1

- Define parameter bundle format and storage location.
- Cover a small set of high-value domains: touch, scroll, haptics, brightness.

### Phase 2

- Build a tuning harness tied to the benchmark suite.
- Start maintaining evidence-backed parameter revisions per device.

### Phase 3

- Expand tuning to more controls and transitions.
- Add release gating for major feel regressions on reference devices.

## Open questions

1. Which parameters most need per-device tuning in the first year?
2. How much of the tuning workflow can be automated without losing taste?
3. Where should the line be between shared family defaults and device-specific overrides?
