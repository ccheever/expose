# Stage0 direct-manipulation demo should use the full phone display

- Status: Open
- Date: 2026-08-23
- System: Stage0 Exact presentation and input
- Feedback: N-BLACK rung-6 attended evaluation

## Problem

The current Exact demo renders a `320x240` logical surface at 3x scale
(`960x720`) centered on N-BLACK's `1260x2800` panel. The interaction concept
was sound, but the small letterboxed surface did not provide a useful first
impression of phone-scale scrolling or motion feel.

The scene is currently CPU-rasterized into RGBA8 and scanned out through
DRM/KMS. GPU acceleration alone is not the acceptance criterion: the first
priority is a full-screen interaction surface with correct touch mapping,
stable frame pacing, and enough content range to judge coast and elasticity.

## Resolution required

- Define a full-panel or aspect-filling logical viewport for the Stage0
  direct-manipulation demo.
- Preserve lossless pointer capture when a contact crosses any content or
  display boundary.
- Measure input-to-present latency and frame pacing on the full-size surface.
- Decide separately whether CPU rasterization remains adequate or whether
  scene rendering should move to a GPU-backed, preferably zero-copy path.
- Repeat owner feel evaluation on a physical phone.

@ref LLP 0157#6-fling-physics
