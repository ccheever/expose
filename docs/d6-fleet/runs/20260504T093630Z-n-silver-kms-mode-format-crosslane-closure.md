# 20260504T093630Z N-SILVER KMS Mode/Format Cross-Lane Closure

Lane: N-SILVER
Attention: unattended
Status: source/static plus retained Silver/Clear evidence
Classification: display blocker refinement; no phone run

## Purpose

Close duplicate Silver ideas around generic KMS mode/format retrying,
advertised-mode sweeps, framebuffer-format swaps, active-plane-only updates,
or no-`ALLOW_MODESET` current-state commits. These branches are already below
the current RM69260 blocker.

No phone command was run.

## Inputs

- Nothing display path decision log:
  `docs/nothing-phone-4a-pro-display-path-decision.md`
- Silver RM69260 ACM run log:
  `docs/nothing-phone-4a-pro-silver-rm69260-acm-run-log.md`
- N-SILVER plane/SSPP static closure:
  `docs/d6-fleet/runs/20260504T081351Z-n-silver-plane-sspp-static.md`
- LLP 0120 D6 display plan notes:
  `llp/0120-fastest-path-to-d6-on-device-shell.plan.md`

## Findings

The corrected RM69260 target is no longer a generic KMS discovery problem.
Retained Silver and Clear evidence repeatedly identifies connector `62`,
encoder `61`, CRTC `164`, primary plane `86`, and the `1260x2800` RM69260
video modes as the useful target surface.

Silver retained evidence already crossed the ordinary modeset gate many times:
the known RM tuple accepted `TEST_ONLY` and real commits with full-screen XR24
or AB24 framebuffers, connector `62`, CRTC `164`, plane `86`, and DSI-1/RM/Cesta
state live. Silver `055` ruled out the stock-HWC AB24 framebuffer format as the
missing latch: the atomic request accepted and the lower counters stayed dark.
Silver `061` then showed every advertised RM target mode across the tested
linear primary-plane formats passed atomic `TEST_ONLY`, so the next useful
variable is not another mode/format enumeration.

Clear independently closes the no-modeset branch. Clear `049f`/`050`/`053`
show active-plane-only or no-`ALLOW_MODESET` current-state attempts are not a
viable D3 path despite linear `XR24`/`AR24` support. Clear `102` confirmed
linear primary-plane `IN_FORMATS`, including `XR24`, `AR24`, and `AB24`. Clear
`104`/`105` then proved stock-SDM-style all-plane pre-null pruning and
foreground same-fd lifetime can keep the accepted AB24 target latched, but
still leave `num_bl_frames`, VSYNC/FPS, command-DMA frame accounting, and
visible text absent.

The plane/SSPP static closure already covers the broader stock HWC/device
composition and generated-plane-payload question: stock Android uses the same
active geometry and linear AB24 framebuffer surface, while no concrete
generated `src_config`, scaler, SSPP LUT/tonemap, UBWC-stats, QOS, solid-fill,
noise-layer, or mixer payload has been recovered for replay.

## Decision

Close N-SILVER phone runs whose only new variable is generic KMS mode
selection, advertised-mode sweep, XR24/AR24/AB24 framebuffer-format swap,
active-plane-only update, no-`ALLOW_MODESET` current-state commit, all-plane
pre-null cleanup, or foreground same-fd lifetime.

Reopen only if stock evidence names a concrete generated KMS/plane payload
that differs from the already accepted full-screen RM69260 commits and is tied
to a lower frame-accounting, panel/video, or visibility side effect.

## Next

Keep N-SILVER source-only. The first-frame 120 RM tuple remains the liveness
anchor; future display work must name a stock-generated side effect below the
accepted KMS/DSI/vblank/event path, not another generic mode or format retry.
