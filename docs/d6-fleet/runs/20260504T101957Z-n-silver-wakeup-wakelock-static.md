# 20260504T101957Z N-SILVER SDE Wakeup/Wakelock Static Closure

Lane: `N-SILVER`
Attention: unattended
Status: source/log review only
Classification: display blocker refinement / no phone run

## Purpose

Classify the SDE wakeup and wakelock strings in stock `msm_drm.ko` before they
turn into another Silver phone run. The tempting names are adjacent to the
already-tested expected-present and early-wakeup path, but D6 still needs a
lower RM69260 frame/backlight side effect or visible text proof, not generic PM
wake bookkeeping.

No phone command was run. N-SILVER remained source-only under the fleet board.

## Inputs

- Stock module:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/ota-payload/FroggerPro_B4.1-260323-1635/vendor_dlkm.erofs/lib/modules/msm_drm.ko`
  SHA-256 `b40f4f88e1de5373b97f59b83aa8b3b2a9bfafd69551aa7b47c6e652bebc9556`
- Stock logs under:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state/`,
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-android-display-oracle/`,
  and
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-hub-state/`
- Stock DTB:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock.dtb`
- Clear run `155` retained evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T021343Z-d6-clear-drm-rm69260-mode120-expected-early-repaint-acm-155-nowrap-orchestrator/`
- Existing N-SILVER closures:
  `docs/d6-fleet/runs/20260504T032700Z-n-silver-repaint-refresh-crosslane-closure.md`,
  `docs/d6-fleet/runs/20260504T083632Z-n-silver-private-props-static.md`,
  and
  `docs/d6-fleet/runs/20260504T085034Z-n-silver-live-vidon-bridge-static.md`

Useful reducers:

```sh
nm -n /Users/ccheever/expose-build/firmware/nothing-4a-pro/ota-payload/FroggerPro_B4.1-260323-1635/vendor_dlkm.erofs/lib/modules/msm_drm.ko \
  | rg 'sde_power_wakelock|sde_dbg_power_wakelock|sde_kms_display_early_wakeup|sde_encoder_early_wakeup|sde_encoder_early_wakeup_work_handler|sde_power_wakelock_debugfs_fops|dsi_wakelock'

strings /Users/ccheever/expose-build/firmware/nothing-4a-pro/ota-payload/FroggerPro_B4.1-260323-1635/vendor_dlkm.erofs/lib/modules/msm_drm.ko \
  | rg -n -C 2 'sde_power_wakelock_ctrl|_sde_dbg_power_wakelock_wr|dsi_wakelock|qcom,sde-wakeup-with-touch|sde_encoder_early_wakeup|sde_kms_display_early_wakeup|device cannot wakeup|early_wakeup'

rg -n 'sde_power_wakelock|dsi_wakelock|qcom,sde-wakeup-with-touch|device cannot wakeup|early_wakeup:' \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-android-display-oracle \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-hub-state

strings /Users/ccheever/expose-build/firmware/nothing-4a-pro/stock.dtb \
  | rg 'wakeup|sde-wakeup|touch|rm69260|qcom,mdss_dsi'
```

## Findings

The kernel strings and symbols are real. The stock module exports
`sde_power_wakelock_ctrl`, `_sde_dbg_power_wakelock_rd`,
`_sde_dbg_power_wakelock_wr`, `sde_kms_display_early_wakeup`,
`sde_encoder_early_wakeup`, `sde_encoder_early_wakeup_work_handler`, and a
debugfs fops object named `sde_power_wakelock_debugfs_fops`. Nearby strings
include `dsi_wakelock`, `qcom,sde-wakeup-with-touch`, `device cannot wakeup`,
and the early-wakeup copy/parameter error messages.

The stock log review did not find display-specific
`sde_power_wakelock`, `dsi_wakelock`, `qcom,sde-wakeup-with-touch`, or
`early_wakeup:` errors in the retained stock-state, stock-display-oracle, or
stock-hub captures. A `strings stock.dtb` pass also found no matching wakeup,
touch, RM69260, or `qcom,mdss_dsi` hit. That does not prove every boot-chain DT
fragment is absent, but it does mean the current selected-stock evidence does
not name a replayable wakeup-with-touch or wakelock payload.

The actual stock-shaped wakeup side effect has already been tested. Clear `155`
called `DisplayEarlyWakeUp` on display `164` before the real foreground atomic
and retained:

```text
event=payload_msm_display_early_wakeup phase=pre-real-atomic display=164 enable=1 count=1 ret=0 errno=0
```

The same run accepted expected-present, foreground atomic, and 160 repaint
flips, with short measured-FPS samples up to `frame_count=2`. The lower D6
proof still failed: userspace `VSYNC=0`, `num_bl_frames=0`, command-DMA frame
fields did not reach sustained frame progression, and no visible text proof was
recorded.

`qcom,sde-wakeup-with-touch` is also the wrong lane unless a new selected-RM
source proves otherwise. D6 is the foreground display shell path; touch wakeup
is a suspend/input wake capability, not a first-frame scanout primitive by
itself. Treating its raw kernel string as a panel-start variable would duplicate
the already-closed broad private-property and early-wakeup branches.

## Decision

Close N-SILVER phone runs whose only new variable is writing an SDE
power-wakelock/debugfs knob, forcing a generic DSI wakelock path, replaying
`qcom,sde-wakeup-with-touch` from the kernel string, or rerunning
`DisplayEarlyWakeUp` / expected-present from the wakelock names alone.

Reopen only if a later selected-RM DT capture, stock trace, or source decode
names a concrete wakeup/wakelock payload tied to RM69260 video-engine or frame
accounting progression, not just PM wake capability, touch wakeup, or debugfs
string presence.

## Next

N-SILVER remains source-only. The missing piece is still below accepted
KMS/DSI/RM liveness and below the already-accepted expected-present,
DisplayEarlyWakeUp, live vid-on, and repaint surfaces.
