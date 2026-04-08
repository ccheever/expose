# LLP 0051: Velocity-Aware Feed and Image Pipeline

**Type:** RFC
**Status:** Draft
**Systems:** Runtime, SDK, Compositor, Performance
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-08
**Related:** LLP 0010, LLP 0031, LLP 0034, LLP 0037, LLP 0050

## Summary

This RFC proposes a feed and image pipeline that adapts its behavior to scroll velocity and viewport direction. The system should coordinate:

- image decode quality
- upload cadence
- prefetch window size
- cancellation policy
- placeholder strategy

against the compositor's live knowledge of scroll state.

The goal is to avoid the classic failure mode where a feed has good scroll physics on paper but still hitches because images and cell work arrive at the wrong time.

## Motivation

Scroll feel is determined by more than gesture recognition and fling physics. Real feeds also do:

- text layout
- image decode
- texture upload
- cache lookup
- placeholder replacement
- prefetch

If all of that work happens with no awareness of scroll velocity, the system burns CPU and memory on content the user will barely see, while starving the content they are about to see.

## Design

### Product goals

1. Fast flings should stay fluid even through image-heavy feeds.
2. The system should spend quality budget where the user is likely to land, not where they just were.
3. Image-heavy feeds built on the public SDK should benefit automatically.

### Velocity bands

The pipeline should treat scroll state in bands:

- `static`
- `slow_drag`
- `steady_scroll`
- `fast_fling`

The band affects decode, upload, and prefetch policy.

### Policy by band

In `fast_fling`:

- reduce or defer expensive decodes
- limit texture uploads per frame
- widen directional prefetch but bias toward cheap metadata and placeholders rather than fully decoded assets
- prefer low-cost placeholders over full-quality swaps

In `slow_drag` or `static`:

- complete higher-quality decodes
- allow richer image replacement
- fill in detail near the current viewport

### Budget and memory precedence

This pipeline is subordinate to LLP 0030's interaction deadlines and LLP 0050's memory-pressure budget manager.

Within the feed pipeline itself, work should be prioritized in this order:

1. pixels and uploads needed for the current viewport
2. near-forward placeholders and metadata for likely next-visible cells
3. high-quality upgrades for near-forward cells
4. farther-forward speculative prefetch
5. behind-viewport retention and quality upgrades

If the shared budget manager denies budget, the pipeline should shrink prefetch distance, drop quality upgrades, and cancel behind-viewport work before it expands decode or upload pressure.

### Direction-aware prefetch

The pipeline should bias prefetch in the direction of travel and shrink work behind the user. This sounds obvious, but many generic pipelines still prefetch symmetrically and waste bandwidth and memory.

### Upload budgeting

Texture upload should be budgeted against the frame timeline so a burst of newly decoded images cannot monopolize the next few frames.

### Public SDK fit

Expose should publish feed and image primitives that can opt into this behavior without app authors manually tuning every threshold. Advanced apps may override parts of the policy, but the default path should already be good.

### Measurement

The benchmark suite should add an image-heavy feed scenario and report:

- p95 and p99 scroll frame time
- decode and upload work admitted per band
- placeholder dwell time before final image swap

## Alternatives considered

### Generic image pipeline with no scroll awareness

Rejected. It wastes budget and works against the actual user interaction.

### App-specific feed tuning only

Rejected. The common case should be handled by the platform, not rediscovered in every app.

### Compositor-owned image decoding for all feed content

Rejected. Moving decode into the compositor would require it to understand app-specific content models, caching, and authentication. The compositor should own scroll velocity signals and upload budgeting, but actual decode and data fetching should remain in the app runtime where content knowledge lives.

## Implementation plan

### Phase 1

- Export scroll velocity and direction to the image pipeline.
- Add upload budgeting and decode cancellation hooks.

### Phase 2

- Add directional prefetch and velocity-aware placeholder policy.
- Benchmark against a realistic feed fixture.

### Phase 3

- Integrate with scene-graph-native or compiled runtime fast paths where they exist.
- Expose a polished public SDK surface.

## Open questions

1. Which parts of this policy belong in the public SDK versus an internal feed primitive?
2. How much visible quality degradation is acceptable during a fast fling?
3. What data model works best for apps that mix text-heavy and image-heavy cells in one feed?
