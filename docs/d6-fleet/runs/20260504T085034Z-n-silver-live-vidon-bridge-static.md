# 20260504T085034Z N-SILVER Live Vid-On/Bridge Static Closure

Lane: N-SILVER
Attention: unattended
Status: source/static plus retained Clear evidence
Classification: display blocker refinement; no phone run

## Purpose

Close duplicate Silver ideas around replaying selected RM69260 video-on
commands, full brightness commands, or bridge/post-enable hooks after the
foreground KMS commit. These remain tempting because they are directly adjacent
to the live panel/video-engine window.

## Inputs

- `docs/nothing-phone-4a-pro-display-path-decision.md`
- `llp/0120-fastest-path-to-d6-on-device-shell.plan.md`
- N-SILVER selected-DT vid-on note:
  `docs/d6-fleet/runs/20260504T003007Z-n-silver-dtbo-vidon-static.md`
- Retained Clear live vid-on evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T134123Z-d6-clear-drm-rm69260-mode120-vidon-during-hold-acm-132-orchestrator`
- Retained Clear live vid-on plus brightness evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T135206Z-d6-clear-drm-rm69260-mode120-vidon-brightness-during-hold-acm-133-orchestrator`
- Retained Clear bridge/post-enable evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T190258Z-d6-clear-drm-rm69260-mode120-bridge-postenable-acm-144-nowrap-orchestrator`

No phone command was run.

## Findings

The selected RM69260 DTBO branch is already known. The active `dtbo_idx=49`
node has no separate `qcom,mdss-dsi-on-command`,
`mdss-dsi-post-panel-on-command`, or `mdss-dsi-post-on-command` payload. Its
`qcom,vid-on-commands` are the 48-packet, 430-byte sequence with SHA-256
`d70d3a3229ca916a5012c90ae3b95f759839f378d8a5070a999ee9e31cc8370c`, matching
the foreground replay.

Clear `132` moved that exact vid-on replay into the live foreground window
instead of after DRM fd teardown. All 48 writes succeeded, DSI-1 changed to
`enabled=enabled`, command-DMA success used nonzero line fields,
`RETIRE_FRAME_TIME` became nonzero, and RM/Cesta stayed on. The display still
did not start: `actual_brightness=0`, `num_bl_frames=0`, userspace `VSYNC=0`,
measured frame count returned to zero, and trace still lacked `frame_done`,
`framedone`, `retire`, or `vsync` hits.

Clear `133` added the full DCS brightness packet after live vid-on. The
brightness tx was accepted and command-DMA again succeeded at nonzero lines,
but `actual_brightness` stayed zero and the same scanout negatives persisted.

Clear `144` then reran the strongest first-frame 120 branch with
expected-present, early-wakeup, bridge/post-enable kmsg greps, and durable
state. During the live foreground hold, DSI-1 was enabled, RM `CTRL_ENGINE`
and `VIDEO_ENGINE` were on, Cesta had `dsi0 en:1`, command-DMA line counters
advanced, `RETIRE_FRAME_TIME` became nonzero, and one immediate measured-FPS
sample reported `frame_count:1`. The result still failed display proof:
`num_bl_frames=0`, userspace `VSYNC=0 AVR_STATUS=-61`, measured FPS returned
to zero, command-DMA frame fields stayed `0000`, and post-close samples
released to RM engines off / Cesta `dsi0 en:0`. The retained kmsg surface did
not show a hidden `dsi_bridge`, `DSI_CMD_SET_ON`, or post-on hook beyond the
usual mode-set line.

## Decision

Close N-SILVER phone runs whose only new variable is selected-DT vid-on replay,
full DCS brightness replay, a separate selected-RM on-command replay,
`mdss-dsi-post-panel-on-command` / post-on search, or broad bridge/post-enable
logging around the same first-frame 120 foreground commit.

Reopen only if a new selected DT capture or stock log names a concrete command
payload, bridge callback, or post-enable side effect that differs from the
already-tested live vid-on/full-brightness/bridge-postenable sequence.

## Next

N-SILVER remains source-only. The remaining display blocker is below accepted
KMS, live selected-DT DCS command transmission, DSI enablement, Cesta votes,
generic CRTC vblank, and CRTC event delivery.
