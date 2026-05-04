# 20260504T090221Z N-SILVER Refresh-Command Cross-Lane Closure

Lane: N-SILVER
Attention: unattended
Status: source/static plus retained Clear evidence
Classification: display blocker refinement; no phone run

## Purpose

Close duplicate Silver ideas around replaying the exact selected-RM 120 Hz
DCS refresh command (`15010040000002fe00150100000000023701`) as a display-start
side effect.

## Inputs

- `docs/nothing-phone-4a-pro-display-path-decision.md`
- `llp/0120-fastest-path-to-d6-on-device-shell.plan.md`
- Retained Clear late refresh-command evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T124330Z-d6-clear-drm-rm69260-mode120-refresh-after-commit-acm-128-orchestrator`
- Retained Clear live refresh-command evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T125442Z-d6-clear-drm-rm69260-mode120-refresh-during-hold-acm-129-orchestrator`

No phone command was run.

## Findings

The selected RM69260 DTBO contains the exact 120 Hz refresh command. Clear
`128` first sent that command from the RC layer after `drm-target-smoke`
finished its internal 75 second foreground hold. That write ran safely and
Clear returned to stock Android, but it was not a valid live-display test:
the command was sent after the committing DRM fd had closed, when RM
`CTRL_ENGINE` / `VIDEO_ENGINE` were already off and Cesta `dsi0 en:0`.

Clear `129` moved the same command into the live foreground window with the
`stock-mode120-firstframe-refresh120-real-compact` target option. The write
succeeded (`last_cmd_tx_sts:0x1`) while the foreground KMS tuple stayed
latched on connector `62`, CRTC `164`, plane `86`, framebuffer `71`, and mode
`1260x2800x120vid`. RM `CTRL_ENGINE=ON` and `VIDEO_ENGINE=ON` stayed present,
Cesta kept `dsi0 en:1`, DSI-1 was enabled, and command-DMA reported nonzero
line positions (`triggered line 0102`, `successful line 0b43`).

The display proof stayed negative. During and after the live refresh-command
window, `num_bl_frames=0`, userspace `VSYNC=0 AVR_STATUS=-61`, measured FPS
returned from a transient `0.1 frame_count:1` sample to `0.0 frame_count:0`,
command-DMA frame fields stayed `0000`, trace had no exact `frame_done`,
`retire`, or `vsync` hits, and kmsg had no `dsi_conn_post_kickoff` or
`sde_kms_complete_commit` errors.

## Decision

Close N-SILVER phone runs whose only new variable is the selected-RM 120 Hz
refresh command, whether sent after the commit, during the live foreground
hold, or as another plain KMS refresh/mode-selection adjunct.

Reopen only if source or stock logs name a different selected-RM refresh
payload, a required ordering relative to a still-unnamed callback, or a lower
frame-accounting side effect not covered by Clear `129`.

## Next

N-SILVER remains source-only. The remaining display blocker is below accepted
KMS latch, live DSI command transmission, DSI enablement, RM/Cesta/video-engine
liveness, command-DMA line movement, and the exact selected-RM 120 Hz refresh
command.
