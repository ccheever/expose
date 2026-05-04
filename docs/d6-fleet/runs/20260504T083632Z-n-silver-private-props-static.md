# 20260504T083632Z N-SILVER Private-Property Static Closure

Lane: N-SILVER
Attention: unattended
Status: source/static plus retained historical evidence
Classification: display blocker refinement; no phone run

## Purpose

Classify whether another Silver run should target broad MSM/SDE private
properties such as ROI, `frame_data`, EPT, VM request, idle-PC, autorefresh,
AVR, LP, or scalar transfer-time latches.

## Inputs

- Historical run summaries:
  `llp/0120-fastest-path-to-d6-on-device-shell.plan.md` and
  `docs/nothing-phone-4a-pro-display-path-decision.md`
- Stock `msm_drm.ko`:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/ota-payload/FroggerPro_B4.1-260323-1635/vendor_dlkm.erofs/lib/modules/msm_drm.ko`
  SHA-256 `b40f4f88e1de5373b97f59b83aa8b3b2a9bfafd69551aa7b47c6e652bebc9556`

No phone command was run. This note consolidates already-retained Silver/Clear
evidence so the Silver lane does not reopen generic private-property probes.

## Findings

Silver/Clear private-property metadata already mapped the relevant corrected
RM69260 surface. Connector `62` exposes `dyn_transfer_time`,
`sde_drm_roi_v1`, `autorefresh`, `avr_step_state`, `EPT`, `dsc_mode`,
topology, `LP`, brightness, and dimming properties. CRTC `164` exposes
`idle_pc_state`, `vm_request_state`, `sde_drm_roi_v1`, `dim_layer_v1`, and
`frame_data`. Plane `86` exposes `scaler_v2`, `excl_rect_v1`, `src_config`,
and `ubwc_stats_roi`.

The scalar private properties that look tempting from inventory are already
accepted-but-insufficient. Clear/Silver closures show `autorefresh=1`,
`avr_step_state=1`, `dyn_transfer_time=6451`, `LP=0`, connector brightness,
and CRTC `idle_pc_state` variants can be present or accepted while the RM
first-frame state still stays dark. Those runs did not advance `num_bl_frames`,
userspace `VSYNC`, measured FPS/frame count, or command-DMA frame fields.

The pointer/private-ioctl paths also have source-shaped negative evidence:
Silver `063` accepted full-screen connector+CRTC `sde_drm_roi_v1`; Silver `067`
and Clear `077` accepted the decoded CRTC `frame_data` struct
`{ count=1, fb_ids[0]=fb_id, fb_ids[1]=0, fb_ids[2]=0 }`; Clear `079` returned
success from the plain connector-62 `MSM_EARLY_EPT` hint immediately before
the real commit; later stock-shaped `DisplayEarlyWakeUp()` and
`NotifyExpectedPresent()` probes also returned success. All of these retained
the known RM latch but kept the downstream dark counters unchanged.

The VM request path is actively unsuitable as a repeat target. The retained
`vm_request_state` series found value `1` can latch in a stock-shaped null
commit but poisons the following framebuffer `TEST_ONLY`; explicitly clearing
it on the target does not recover validation, and value `2` is rejected in the
null commit. That is a closed negative, not an open scalar to sweep.

Stock `msm_drm.ko` contains the expected handlers for these surfaces, including
ROI validation/copy helpers, `sde_plane_get_frame_data`,
`_sde_crtc_set_frame_data_buffers`, `msm_ioctl_display_early_ept`,
`sde_encoder_early_ept_hint`, VM request validation, idle-PC control,
autorefresh configuration, AVR setup, and `dyn_transfer_time`. Kernel string
presence plus exposed property names are not enough to justify another Silver
phone run when the stock-shaped or source-shaped values above have already
accepted and stayed insufficient.

## Decision

Close broad Silver run ideas based only on MSM/SDE private-property inventory:
`sde_drm_roi_v1`, `frame_data`, `EPT`, `MSM_EARLY_EPT`,
`NotifyExpectedPresent`, `DisplayEarlyWakeUp`, `vm_request_state`,
`idle_pc_state`, `autorefresh`, `avr_step_state`, `LP`, `dyn_transfer_time`,
or neighboring scalar/pointer property names.

This does not close a future named stock SDM/HWC side effect. Reopen this
family only if source or retained stock logs identify a concrete payload shape
that differs from the already-tested values, or a failure signature that ties
one of these paths to the missing RM video/panel retire latch rather than to
ordinary accepted KMS bookkeeping.

## Next

N-SILVER remains source-only. The next useful Silver source work should name a
new stock side effect below the accepted RM first-frame commit, not another
generic private-property write or pointer-shaped property guess.
