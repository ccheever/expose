# 20260504T021138Z N-SILVER DSI Connector Postkickoff Static Closure

Lane: N-SILVER
Attention: unattended
Status: source/static only
Classification: display blocker refinement / no phone run

## Purpose

Classify the older `dsi_conn_post_kickoff ... failed to dfps update rc=-22` evidence so it stops being an active Silver next-build target.

## Inputs

- `msm_drm.ko`: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/ota-payload/FroggerPro_B4.1-260323-1635/vendor_dlkm.erofs/lib/modules/msm_drm.ko`, SHA-256 `b40f4f88e1de5373b97f59b83aa8b3b2a9bfafd69551aa7b47c6e652bebc9556`
- Prior diagnostic run: `bootimg-d6-clear-drm-rm69260-postkickoff-kmsg-acm-125`, evidence `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T120139Z-d6-clear-drm-rm69260-postkickoff-kmsg-acm-125-orchestrator/`
- First-frame 120 counterexamples: Clear `126`, `129`, `131`, and later first-frame-120 closures had no `dsi_conn_post_kickoff` / `sde_kms_complete_commit` error hits but still lacked `num_bl_frames`, measured FPS, and visible text.

## Findings

- `dsi_conn_post_kickoff()` is present at `0x159d68`.
- When connector/display state bit `0x10` is set, it calls `sde_encoder_get_programmed_fetch_time()` and then `dsi_ctrl_timing_db_update(host, 0, fetch_time)` for the active host. A nonzero return logs the `failed to dfps update ... rc=%d` family and returns `-EINVAL`.
- If a second host is present, the same timing-DB update can run for the second host.
- When panel/video conditions and state bit `0x20` are set, the function waits for dynamic refresh completion, clears dynamic-refresh PHY state, disables the dynamic refresh clock, and then clears the state bit.
- After those branches it clears the state bits corresponding to the timing update and dynamic-refresh path. It only calls `dsi_ctrl_setup_avr()` when the caller's postkickoff argument asks for AVR setup.
- `dsi_display_set_mode()` contains the larger DFPS/dynamic-clock/mode-update logic, but the known first-frame 120 path avoids the connector postkickoff error entirely.

## Interpretation

The run `125` failure is the stock-like 144-to-120 dynamic-refresh/timing-DB branch after accepted KMS, not the missing first-frame 120 display-start side effect. The clean first-frame 120 path already has KMS latch, RM/Cesta liveness, DSI kickoff/wait/ISR, video vblank IRQ/callback, and CRTC frame-event work without any connector postkickoff error.

Do not spend Silver transport or a build on more `dsi_conn_post_kickoff` / DFPS-error instrumentation unless a new live first-frame 120 trace shows this branch. The remaining blocker is still below the accepted first-frame 120 path: no sustained VSYNC, no measured FPS/frame count, no command-DMA frame accounting, no panel brightness, and no visible text.
