# 20260504T090926Z N-SILVER Trace-Wide Cross-Lane Closure

Lane: N-SILVER
Attention: unattended
Status: source/static plus retained Silver/Clear evidence
Classification: display blocker refinement; no phone run

## Purpose

Close broad SDE/DSI trace-widening as a Silver next step. The retained Silver
and Clear traces already prove the accepted RM69260 first-frame path reaches
the pre/post-kickoff region; another trace-only phone run is not a fresh
display-start variable unless source names a specific downstream side effect.

## Inputs

- `docs/nothing-phone-4a-pro-display-path-decision.md`
- `llp/0120-fastest-path-to-d6-on-device-shell.plan.md`
- Retained Silver trace-grep evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T021813Z-bootimg-d1b-stockkmi-drm-rm69260-sde-trace-grep-fixedinit-acm-069-silver-manual-acm/`
- Retained Silver trace-wide evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T023350Z-bootimg-d1b-stockkmi-drm-rm69260-sde-trace-wide-fixedinit-acm-070-silver-manual-acm/`
- Retained Clear expanded trace-grep evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T022718Z-d6-clear-drm-rm69260-sde-trace-grep-hid-080-orchestrator`
- Retained Clear first-frame 120 trace-wide evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T132142Z-d6-clear-drm-rm69260-mode120-trace-wide-acm-131-orchestrator`

No phone command was run.

## Findings

Silver `069` resolved the earlier trace-head truncation on the corrected
RM69260 tuple. The accepted atomic commit latched connector `62`, CRTC `164`,
plane `86`, framebuffer `71`, and mode `1260x2800`, with DSI-1 enabled, RM
`CTRL_ENGINE=ON` / `VIDEO_ENGINE=ON`, Cesta `dsi0` votes, and command-DMA line
movement. The trace reached `sde_crtc_commit_kickoff`,
`_sde_encoder_kickoff_phys`, `dsi_kickoff_msg_tx`,
`dsi_ctrl_hw_cmn_kickoff_command`, `sde_crtc_frame_event_work`, and
`sde_fence_signal`. The negative was already downstream: no retire trace hits,
no `framedone`/timeout kmsg hits, `num_bl_frames=0`, command-DMA frame fields
`0000`, and Cesta frame-region/handshake fields stayed zero.

Silver `070` widened the trace terms and proved the same deeper post-kickoff
region over ACM: DSI prepare/enable, command-DMA kickoff, command-DMA done
wait/ISR cleanup, video-mode vblank IRQ/callback, CRTC frame-event work, and
fence signaling. The widened negative stayed exact: `retire=0`, `vsync=0`,
`error=0`, `underrun=0`, `num_bl_frames=0`, and command-DMA frame fields
`0000`.

Clear `080` reproduced the widened trace on the HID lane and added
`sde_encoder_complete_commit`, DSI command-DMA wait/ISR cleanup, and repeated
video vblank IRQ/callbacks while the same dark frame-accounting signals
persisted. Clear `131` then repeated the closure on the current first-frame
120 branch after a timing-negative `130`: the foreground request returned ok
on `62:164:86:1260x2800:AB24:71:e0`, selected `1260x2800x120vid`, kept
RM/Cesta/video-engine liveness through the hold, and traced SDE/encoder/DSI
kickoff, CRTC frame-event work, fence signaling, vblank IRQ/callbacks,
`dsi_ctrl_dma_cmd_wait_for_done`, `dsi_ctrl_isr`, and
`_sde_encoder_wait_timeout`. It still had `num_bl_frames=0`, userspace
`VSYNC=0`, FPS/frame count returning to zero, no exact `frame_done`,
`framedone`, `retire`, `signal_frame`, or `vsync` trace terms, and no
`dsi_conn_post_kickoff` / `sde_kms_complete_commit` errors.

Together these traces move the blocker below broad pre/post-kickoff visibility.
The missing piece is a named stock side effect that arms downstream
panel/video frame-done or retire progression after the already-proven
KMS/DSI/vblank/CRTC-frame-event path.

## Decision

Close N-SILVER phone runs whose only new variable is broader SDE/DSI tracing,
more trace-grep terms, or generic pre/post-kickoff instrumentation.

Reopen only if source, stock logs, or a current live trace names a concrete
callback payload, frame-accounting latch, panel/video side effect, or failure
signature below the already-proven SDE kickoff, DSI kickoff/wait/ISR, vblank
callback, CRTC frame-event work, and fence-signal path.

## Next

N-SILVER remains source-only. The next useful display work must name a stock
SDM/HWC/MSM side effect that plausibly changes frame-done, retire,
`num_bl_frames`, measured FPS/frame count, panel brightness, or physical text;
another broad trace-only run should stay off the board.
