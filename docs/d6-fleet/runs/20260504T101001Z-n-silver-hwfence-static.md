# 20260504T101001Z N-SILVER SDE Hardware-Fence Static Closure

Lane: `N-SILVER`
Attention: unattended
Status: source/log review only
Classification: display blocker refinement / no phone run

## Purpose

Classify the stock kernel line:

```text
[drm:_sde_rm_hw_blk_create_new:898] failed to init hw-fences, disabling hw-fences
```

This line is easy to mistake for the missing Silver display-start dependency
because N-SILVER still has dead lower frame-accounting after accepted KMS/DSI
commits, and the SDE debugfs inventory exposes `hw_fence_status`.

No phone command was run. P-LAVENDER still owned the shared build-machine
ADB/Fastboot path, and the user reported Lavender was at bootloader.

## Inputs

- Stock logs:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state/20260504T050510Z/logcat-hardware-snippets.txt`
  and
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-android-display-oracle/20260430T035523Z-clear-stock-display-on-oracle-087/logcat-d.txt`
- Stock module lists:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/loaded-modules.txt`
  and
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-hub-state/20260501T083558Z-clear-android-hub/proc-modules.txt`
- Retained D6 evidence summarized in
  `docs/nothing-phone-4a-pro-display-path-decision.md` and
  `llp/0120-fastest-path-to-d6-on-device-shell.plan.md`
- Clear self-refresh trace `095`:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T054552Z-d6-clear-drm-rm69260-selfrefresh-trace-ab24-hid-095/`
- Stock modules:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/ota-payload/FroggerPro_B4.1-260323-1635/vendor_dlkm.erofs/lib/modules/msm_drm.ko`
  SHA-256 `b40f4f88e1de5373b97f59b83aa8b3b2a9bfafd69551aa7b47c6e652bebc9556`
  and
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/ota-payload/FroggerPro_B4.1-260323-1635/vendor_dlkm.erofs/lib/modules/msm_hw_fence.ko`
  SHA-256 `1edcd0e6f63ad32341c1979b8ed6cabf0ab310407dd9c658d38f83fadc518124`

Useful reducers:

```sh
rg -n 'failed to init hw-fences|msm_hw_fence|synx_driver|hw_fence' \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-hub-state/20260501T083558Z-clear-android-hub/logcat-all.txt \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-hub-state/20260501T083558Z-clear-android-hub/proc-modules.txt

rg -n 'sde_hw_fence_enable|hw_fence_status|failed to init hw-fences' \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T054552Z-d6-clear-drm-rm69260-selfrefresh-trace-ab24-hid-095/logcat-last-all.txt \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T054552Z-d6-clear-drm-rm69260-selfrefresh-trace-ab24-hid-095/logcat-all.txt

strings \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/ota-payload/FroggerPro_B4.1-260323-1635/vendor_dlkm.erofs/lib/modules/msm_drm.ko \
  | rg 'hw-fences|hw_fence|sde_hw_fence|SYNX_CLIENT_HW_FENCE|Fence::'
```

## Findings

The line appears in stock-visible Android logs. In the current stock-state
snippet, SDE binds the RM69260 panel, SMMU blocks, writeback, DP, and Cesta,
maps the MDP address space, reports the SDE hardware revision, then prints:

```text
[drm:_sde_rm_hw_blk_create_new:898] failed to init hw-fences, disabling hw-fences
```

Android continues through mode discovery, DSI IRQ registration, and
`Initialized msm_drm ... on minor 0`. The stock display oracle has the same
line while Android is the visible working reference, so the message is not a
stage0-only failure and is not sufficient to explain the black first-frame
payloads.

The stock module lists also show that module presence is not the missing
variable: `synx_driver` is live and used by `msm_drm`, and `msm_hw_fence` is
live and used by both `msm_drm` and `synx_driver`. Stock still disables SDE
hardware fences inside the display resource-manager path.

The D6 evidence matches the stock-disabled state. The Silver/Clear SDE/DSI
debugfs closures already retained readable `hw_fence_status` surfaces with
`hw_fence_status=0` alongside accepted connector `62` / CRTC `164` / plane `86`
commits, RM `CTRL_ENGINE=ON` / `VIDEO_ENGINE=ON`, Cesta votes, and command-DMA
success while `num_bl_frames` and command-DMA frame fields stayed dark. Clear
`095` then tried to enable the SDE hardware-fence debug path and logged:

```text
event=payload_write_file_line_failed label=sde_hw_fence_enable errno=22 append=0 value=1
```

Static `msm_drm.ko` inspection shows the expected hardware-fence machinery:
`sde_hw_fence_init`, `sde_hw_setup_hw_fences_config`,
`sde_encoder_hw_fence_status`, `sde_encoder_hw_fence_signal`,
`sde_fence_prepare`, `sde_fence_create_hw_fence`, `SYNX_CLIENT_HW_FENCE_*`,
`output_fence_offset`, and the exact `failed to init hw-fences, disabling
hw-fences` string. That confirms it is real kernel support, but the stock
boot path disables it and falls back without losing visible Android display.

## Decision

Close N-SILVER runs whose only new variable is loading/reordering
`msm_hw_fence.ko` or `synx_driver.ko`, treating stock
`failed to init hw-fences` as a missing display-start dependency, writing a
generic SDE hardware-fence enable/debugfs knob, or replaying `hw_fence_status`
as a display-start payload.

Reopen only if a later stock trace shows hardware-fence init succeeding on the
same RM69260 selected path, or source review names a generated selected-RM
hardware-fence payload tied to lower frame-accounting progression and not just
generic fence/debugfs presence.

## Next

N-SILVER remains source-only. The display blocker is still downstream of
accepted KMS/DSI/RM liveness and stock-disabled SDE hardware fences.
