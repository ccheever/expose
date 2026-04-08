# LLP 0047: Touch Prediction and Input Resampling

**Type:** RFC
**Status:** Draft
**Systems:** Input, Compositor, Performance
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-08
**Related:** LLP 0008, LLP 0010, LLP 0030, LLP 0033, LLP 0034, LLP 0038

## Summary

This RFC proposes a system-owned touch prediction and input resampling pipeline for Expose. The compositor should:

- resample touch input to the display phase
- predict pointer position to the next presentation deadline
- choose conservative or aggressive prediction modes based on the active interaction
- correct prediction errors without visible snap-back

The goal is to make direct manipulation feel attached to the finger rather than trailing behind it.

## Motivation

Even on fast hardware, touch handling loses time in the pipeline:

- digitizer sample time
- transport and kernel delivery
- userspace read
- compositor processing
- GPU render
- display scanout

That delay is small in absolute terms but very noticeable in direct manipulation. The result is the familiar sensation that dragged content is following the finger instead of moving with it.

Expose already invests in compositor-owned motion and gesture arbitration. Prediction and resampling are the next obvious step because they attack latency before the frame is even drawn.

## Design

### Product goals

1. Reduce perceived touch-to-visual latency by roughly half a frame on supported devices — approximately 4ms at 120Hz and 8ms at 60Hz.
2. Improve drag, scroll, and stylus feel without corrupting app semantics.
3. Keep mispredictions rare, small, and well corrected.

### Input model

Each active pointer should maintain:

- a ring buffer of recent real samples
- a resampled current position aligned to display phase
- an optional predicted future position for the next frame
- gesture-context metadata from the compositor recognizer stack

Apps continue to receive real sample history and committed gesture state. Prediction remains compositor-owned.

### Resampling

Before predicting future motion, the compositor should resample recent input onto a stable timeline aligned to the current display phase. This improves velocity estimation and reduces jitter from irregular sample cadence.

The rule is:

- derive a clean `now` position from recent real samples
- then predict from that stabilized point to the next presentation deadline

### Prediction modes

Prediction should vary by interaction class:

- `aggressive`: fling onset, list scroll, sheet drag, map pan
- `balanced`: ordinary drag and direct manipulation
- `conservative`: selection handles, text caret drag, precision scrubbers
- `off`: interactions where correctness matters more than latency

When a gesture arena is already committed, the compositor can select the profile from the winning recognizer and active interaction type.

### Arbitration precedence

Prediction must follow LLP 0033's preview/commit model rather than invent its own semantic authority.

Rules:

1. **Real samples outrank predicted samples.** Prediction is a rendering aid, never a semantic input source.
2. **Committed recognizer state outranks provisional guesses.** Once an arena commits, the committed owner's profile governs prediction.
3. **During unresolved system/app conflicts, prediction may drive speculative compositor visuals only.** It must not advance recognizer state, satisfy timeouts, trigger cancellation, or leak into app-visible semantic callbacks.
4. **When ownership is unresolved, choose the most conservative profile compatible with the current speculative visual.** System-owned preview gestures may use their own preview profile; otherwise, unresolved app-side motion falls back to a conservative profile until commitment.

### Error handling

Prediction error should be handled by small, continuous correction:

- clamp maximum predicted displacement per frame
- damp prediction as velocity approaches zero
- reset quickly on abrupt direction change
- never expose predicted coordinates to app hit testing

The system should prefer slight underprediction to visible overshoot on precision interactions.

### Integration points

This pipeline should feed:

- compositor-owned gestures from LLP 0033
- scroll tracking and overscroll from LLP 0034
- compositor-native motion handoffs from LLP 0008
- latency benchmarks from LLP 0010

It should not bypass the semantic rules in LLP 0033. Predicted motion is subordinate to gesture arbitration and committed callback delivery.

### Measurement

Expose should evaluate prediction with:

- high-speed video and finger tracking
- average and p95 finger-to-object offset during drag
- user-comparison toggles on real devices

## Alternatives considered

### No prediction, only faster rendering

Rejected. Faster rendering helps, but it cannot erase sampling and scanout delay by itself.

### App-side prediction

Rejected. Prediction must happen at the compositor where gesture context and display deadlines are known.

### Fixed prediction horizon regardless of interaction type

Rejected. Precision interactions (selection handles, text caret drag) need conservative or no prediction to avoid visible overshoot, while flings and scrolls benefit from aggressive prediction. A single horizon would either feel laggy during scrolling or jittery during precision work.

## Implementation plan

### Phase 1

- Add resampling and basic prediction for single-finger direct manipulation.
- Ship a runtime toggle for side-by-side evaluation.

### Phase 2

- Tune by gesture class and device profile.
- Extend to multi-touch scroll and sheet interactions.

### Phase 3

- Add stylus-specific handling when stylus work becomes relevant.
- Fold prediction metrics into the public scoreboard.

## Open questions

1. Which predictor is best for target hardware: simple regression, Kalman, or a hybrid?
2. How should prediction interact with variable refresh rate and missed frames?
3. Which precision interactions should default to conservative mode or no prediction at all?
