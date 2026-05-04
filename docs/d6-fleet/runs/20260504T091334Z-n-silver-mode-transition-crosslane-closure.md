# 20260504T091334Z N-SILVER Mode-Transition Cross-Lane Closure

Lane: N-SILVER
Attention: unattended
Status: source/static plus retained Clear evidence
Classification: display blocker refinement; no phone run

## Purpose

Close duplicate Silver ideas around stock-like RM69260 144-to-120 mode
transition, DSI connector postkickoff/DFPS-error instrumentation, and
first-frame 144 Hz attempts. These branches are already covered by retained
Clear evidence and static postkickoff decode.

## Inputs

- `docs/nothing-phone-4a-pro-display-path-decision.md`
- `llp/0120-fastest-path-to-d6-on-device-shell.plan.md`
- Retained Clear 144-to-120 transition evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T135428Z-d6-clear-drm-rm69260-mode144-to-120-hid-122-orchestrator`
- Retained Clear postkickoff ACM diagnostic evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T120139Z-d6-clear-drm-rm69260-postkickoff-kmsg-acm-125-orchestrator`
- Retained Clear first-frame 120 evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T121647Z-d6-clear-drm-rm69260-mode120-firstframe-acm-126-orchestrator`
- Retained Clear first-frame 144 evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T122715Z-d6-clear-drm-rm69260-mode144-firstframe-acm-127-orchestrator`
- N-SILVER static DSI connector postkickoff decode:
  `docs/d6-fleet/runs/20260504T021138Z-n-silver-dsi-conn-postkickoff-static.md`
- N-SILVER static QSync/DFPS closure:
  `docs/d6-fleet/runs/20260504T005054Z-n-silver-qsync-dfps-static.md`

No phone command was run.

## Findings

Clear `122` tested the stock-oracle hint that Android programs RM69260 early
at 144 Hz and then transitions to the default 120 Hz mode. The payload used
`1260x2800x144vid` for the stock PowerOn-shaped pre-null commit and
`1260x2800x120vid` for the foreground AB24 target. Both pre-null atomic
requests returned `0`, and both foreground 120 Hz target requests returned
`0`. Foreground samples kept connector `62`, CRTC `164`, plane `86`,
`ACTIVE=1`, framebuffer `192`, and full-screen geometry latched through 15
seconds. The display proof stayed absent: after fd close the state released,
`num_bl_frames=0`, RM engines were off, `VSYNC=0`, measured FPS/frame count
stayed zero, and trace had vblank hits but no frame-done or retire hits.

Clear `125` made the failure signature exact on ACM for the same branch. The
accepted foreground KMS request latched connector `62`, CRTC `164`, plane
`86`, framebuffer `192`, and full-screen geometry while scanout stayed dead.
Kmsg showed `dsi_display_set_mode` at `fps=144`, then `failed to dfps update
host_0, rc=-22`, `DSI dfps update failed, rc=-22`, `failed to set mode`,
`dsi_conn_post_kickoff ... failed to dfps update rc=-22`, and
`sde_kms_complete_commit ... Connector Post kickoff failed rc=-22`.

The later static decode maps that `rc=-22` to
`dsi_ctrl_timing_db_update()` inside `dsi_conn_post_kickoff()` when the
dynamic-refresh state bit is set. That is a 144-to-120 DFPS/timing-DB branch,
not the active first-frame 120 blocker.

Clear `126` isolated first-frame 120 and avoided the postkickoff error. The
120 Hz foreground atomic returned ok, latched the same RM tuple, logged only
`dsi_display_set_mode ... fps=120`, had no `dsi_conn_post_kickoff` or
`sde_kms_complete_commit` error hits, and kept RM `CTRL_ENGINE=ON` /
`VIDEO_ENGINE=ON` plus Cesta `dsi0 en:1 pwr_override:1` through the hold. It
still did not produce scanout: `num_bl_frames=0`, `VSYNC=0`, measured FPS and
frame count stayed zero, trace had vblank hits but no `frame_done` or
`retire`, and command-DMA frame fields stayed `0000`.

Clear `127` isolated first-frame 144. It accepted the target atomic, but kmsg
captured `dsi_display_prepare ... DMS not supported on first frame`, RM
engines stayed off through the hold, and the same frame counters stayed dead.

## Decision

Close N-SILVER phone runs whose only new variable is stock-like 144-to-120
KMS mode transition, first-frame 144 Hz, more postkickoff/DFPS-error
instrumentation, or plain DFPS switch-command replay.

Reopen only if source or live trace evidence shows the DFPS/timing-DB
postkickoff branch on the first-frame 120 path, or names a different
selected-RM refresh/mode side effect below the already-proven first-frame 120
KMS/DSI/vblank path.

## Next

N-SILVER remains source-only. Use first-frame 120 as the display liveness
anchor; the next useful branch must name a downstream frame-start,
frame-done, retire, or panel/video-accounting side effect, not another 144 Hz
or DFPS transition.
