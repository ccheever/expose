# 20260504T084440Z N-SILVER SyncPoints/Fence Static Closure

Lane: N-SILVER
Attention: unattended
Status: source/static plus retained Silver/Clear evidence
Classification: display blocker refinement; no phone run

## Purpose

Close duplicate Silver ideas around stock `PowerOn()` fences, SyncPoints, and
the CRTC `output_fence_offset` property. These are tempting because stock SDM
passes SyncPoints through the DRM PowerOn path, and the live RM69260 CRTC
exposes the related fence properties.

## Inputs

- `llp/0120-fastest-path-to-d6-on-device-shell.plan.md`
- `docs/nothing-phone-4a-pro-display-path-decision.md`
- Retained Silver `074` stock PowerOn fence closure:
  `bootimg-d1b-stockkmi-drm-rm69260-stock-poweron-fences-fixedinit-acm-074-silver`
- Retained Clear `134` output-fence-offset run:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T143323Z-d6-clear-drm-rm69260-mode120-fence-offsets-acm-134-orchestrator`
- Static display decode:
  `docs/d6-fleet/runs/20260504T011600Z-n-silver-sdm-display-state-static.md`

No phone command was run.

## Findings

Silver `074` corrected the earlier CRTC `OUT_FENCE_PTR` userspace fd storage
bug and reran the stock-SDM fence path on the RM69260 tuple. Connector
`RETIRE_FENCE` and CRTC `OUT_FENCE_PTR` were both present. The pre-null commit
returned connector fd `8` and CRTC fd `9`, the framebuffer atomic returned
connector fd `8` and CRTC fd `10`, and all returned fds signaled.

That success did not move the display-start blocker. The target still latched
connector `62`, CRTC `164`, plane `86`, full-screen geometry, brightness
`16383`, and the framebuffer, but `num_bl_frames=0`, userspace `VSYNC=0`,
measured FPS/frame count returned to zero, command-DMA frame fields stayed
`0000`, and trace greps still had no exact `frame_done`, `retire`, or `vsync`
hits.

Clear `134` then tested the next source-shaped branch from stock PowerOn:
adding connector `RETIRE_FENCE`, CRTC `OUT_FENCE_PTR`, and a minimal CRTC
`output_fence_offset` SyncPoints pointer to the live first-frame 120 foreground
request. The properties were present (`RETIRE_FENCE` prop `52`,
`OUT_FENCE_PTR` prop `19`, CRTC `output_fence_offset` prop `167`, connector
`RETIRE_FENCE_OFFSET` prop `53` log-only), and the `TEST_ONLY` request passed.
The real foreground atomic failed with `EINVAL` before the latch
(`ret=-1 errno=22`), the connector retire fence fd still signaled, the CRTC
out fence was absent, and post-failure state was dead: connector/plane
released, RM engines off, Cesta `dsi0 en:0`, `num_bl_frames=0`, `VSYNC=0`,
`RETIRE_FRAME_TIME=0`, measured frame count `0`, and no vblank/DSI
ISR/command-wait/frame-done/retire trace hits.

The 2026-05-04 static SDM display-state pass also classifies
`SetRefreshBeforeOff()` as an off-transition refresh/null/SyncPoints helper,
not a display-start side effect for the already-accepted first-frame 120 path.

## Decision

Close N-SILVER phone runs whose only new variable is stock fence waiting,
connector `RETIRE_FENCE`, CRTC `OUT_FENCE_PTR`, connector
`RETIRE_FENCE_OFFSET`, the minimal `output_fence_offset` SyncPoints payload, or
broad `SetRefreshBeforeOff()` / SyncPoints wrappers.

Reopen only if stock source or retained Android logs name a concrete generated
SyncPoints payload shape that differs from the already-tested signaled fence
waits and the invalid minimal `count=1 flags=3` output-fence-offset branch, and
ties that shape to vendor frame-accounting progression.

## Next

N-SILVER remains source-only. The next source branch should name a stock
video/panel side effect below accepted KMS, DSI kickoff, generic fence waits,
CRTC vblank, and CRTC frame-event delivery.
