# N-SILVER: Nothing Phone (4a) Pro Silver

Updated: 2026-05-04T00:50:54Z
Agent: Codex N-SILVER lane

## Current State

- Device: Nothing Phone (4a) Pro Silver
- Serial: `00339362A000940`
- Host: `build-machine`
- Active slot: last recorded `_a`; current slot unverified without a new serial-pinned phone command
- Stock baseline: `FroggerPro_B4.1-260323-1635` stock artifact set; last known Android baseline returned on slot `_a`
- D-level reached: D3-class DRM/KMS commit and live Linux ACM telemetry; stable physical text output not proven
- Risk role: controlled-evidence
- Restore path: prefer transient `fastboot boot` probes with bounded auto-return; if left in fastboot, serial-pinned `fastboot -s 00339362A000940 reboot`; persistent writes require a separate board decision and reviewed stock restore set
- Last known good state: Android returned after the clean Silver display runs through the long foreground repaint series; later packet-DCS pulse `123` caused USB disappearance and the lane needs transport confirmation or physical recovery before another phone run
- Latest unattended artifacts: `149` plane metadata built from `62c1165b9d62b08af53abcea031b709835be5657`, `150` Silver dim-layer clear built from `12e24089b6e1804e3fe998edcd6e61613da4f43a`, and `151` Silver `sv_bl_scale=65535` built from `cdbcb4f3afb247d503974efd970d511df54678cc`; all are build-only and have not run on Silver.

## Current Blocker

Silver has narrowed the Nothing display problem below generic KMS tuple selection, module load order, SGM/AW rail binding, Cesta votes, brightness properties, bpp mode, BL scale, DT on/vid-on command replay, broad stock-like PowerOn/null-commit variants, and broad pre/post-kickoff tracing. Static decode of stock `msm_drm.ko` now shows the prior retained `sde_crtc_frame_event_work` value `0x19|0x4444` is a video-vblank-sourced CRTC frame-event carrying DONE plus release/retire-fence semantics, not an absence of frame-done-class events. The selected DTBO vid-on sequence already exactly matches the current foreground replay, and the tempting stock AI-scaler panel-feature branch is guarded by a static name mismatch: user-space DRM maps feature `15` to `SDE_DSPP_AIQE_AI_SCALER_V1`, while stock `msm_drm.ko` contains only `SDE_DSPP_AIQE_AI_SCALER_V`. Static video post-kickoff decode maps the remaining indirect calls to timing enable, optional DPU-sync/eSync/AVR hooks, and line-counter waits; selected-DTBO follow-up shows the active RM69260 node is DFPS-capable but lacks the QSync enable/command/min-fps/AVR-list and tearcheck properties found on neighboring VTD QSync nodes. That makes QSync, eSync, tearcheck, and another plain DFPS switch-command replay diagnostic-only rather than fresh display-start side effects. The RM69260 first-frame path accepts and latches connector `62`, CRTC `164`, plane `86`, and the full `1260x2800` framebuffer with RM engines, Cesta votes, DSI kickoff/wait paths, and CRTC frame-event work, but it still does not produce sustained `VSYNC`, measured FPS/frame count, `num_bl_frames`, command-DMA frame accounting, panel brightness, or repeatable visible text.

## Next Work

- Next unattended: keep source-reviewing RM69260 panel/video latch and stock SDM/MSM mode/power/post-switch side effects before spending Silver transport on `149`, `150`, or `151`; do not build AI-scaler from the static `SetPanelFeature(id=14)` clue until a current inventory confirms the exact live AIQE property name and blob surface, and do not build QSync/eSync/tearcheck, plain DFPS switch-command, or broad pre/post-kickoff traces without a named downstream side effect.
- Next semi-attended: after board claim and atomic locks, run only a serial-pinned passive transport inventory if needed to confirm whether Silver recovered from the packet-DCS instability.
- Next attended: one-variable Silver display probe only after a capsule names the exact stock side effect, proof/disproof signals, stop conditions, and restore route.
- Next aggressive/sacrificial: none; Silver is not assigned destructive or installed-mode work.
- Work explicitly not worth repeating: generic KMS mode/format/ROI/brightness/rail/SGM-force/Cesta/fence/reset/idle-PC/bpp/BL-scale/event-registration/vblank-wait/frame-trigger variants, QSync/eSync/tearcheck or plain DFPS switch-command variants, plus separate `mdss-dsi-on-command` replay for the selected RM node, already closed in LLP 0120 and the Silver run log; unqualified `adb` or `fastboot`; destructive rootfs work.

## Evidence

| Time | Label | Result | Evidence path | Notes |
| --- | --- | --- | --- | --- |
| 2026-04-29T05:11:08Z | `d1b-stockkmi-display-prekeyboard-acm-001-silver` | DRM nodes and ACM gadget reproduced on Silver/Linux | `docs/nothing-phone-4a-pro-display-path-decision.md` | First Silver no-handoff DRM/ACM cross-check; early ACM host permissions were still weak |
| 2026-04-29T19:42:04Z | `047` corrected RM69260 vid-on | accepted KMS target, dark panel | `docs/nothing-phone-4a-pro-silver-rm69260-acm-run-log.md` | Corrected module options, AW/SGM bound, RM engines on, brightness command delivered, `num_bl_frames=0` |
| 2026-04-29T20:22:29Z | `049` regulator compare | SGM bound but regulators not consumer-opened by KMS | `docs/nothing-phone-4a-pro-silver-rm69260-acm-run-log.md` | Led to SGM force-enable follow-up |
| 2026-04-29T20:xxZ | `050` SGM force-enable | SGM rails held open, still no frames | `docs/nothing-phone-4a-pro-silver-rm69260-acm-run-log.md` | Closes missing SGM opens as sufficient cause |
| 2026-04-29T21:xxZ | `052` SGM-held SDE/DSI debugfs | downstream video-kickoff/latch problem narrowed | `docs/nothing-phone-4a-pro-silver-rm69260-acm-run-log.md` | RM/DSI state readable; command-DMA frame fields still dead |
| 2026-04-30Txx:xxZ | `066`-`080` SDE/CRTC/event series | event bridge crossed, frame accounting still dead | `docs/nothing-phone-4a-pro-silver-rm69260-acm-run-log.md` | Vblank/commit traces occur; no sustained VSYNC/FPS/`num_bl_frames` |
| 2026-04-30Txx:xxZ | `122b` foreground atomic repaint | long hold accepted with live ACM, no display proof | `docs/nothing-phone-4a-pro-silver-rm69260-acm-run-log.md` | `ok=14370`, `failed=0`, engines/votes present, `actual_brightness=0`, `num_bl_frames=0` |
| 2026-04-30Txx:xxZ | `123` packet-DCS pulse | useful instability, not clean display success | `docs/nothing-phone-4a-pro-silver-rm69260-acm-run-log.md` | Repeated packet DCS writes succeeded, then Silver disappeared from ACM/ADB/fastboot; raw-DCS `124` must wait for recovery |
| 2026-05-03T23:36:27Z | `bootimg-d6-silver-drm-rm69260-mode120-plane-meta-acm-149` | build-only artifact ready, not run on phone | `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-silver-drm-rm69260-mode120-plane-meta-acm-149/manifest.txt` | Clean builder checkout at `62c1165b9d62b08af53abcea031b709835be5657`, `repo_dirty=no`, boot SHA-256 `22d3580b466f1e868ea3f558cfad6534a92ad33377a7eb19ae5a9013473a278f`; source hashes: `expose-tool.c` `6bde8bf7...`, Silver RC `ff3228e6...` |
| 2026-05-03T23:46:26Z | `bootimg-d6-silver-drm-rm69260-mode120-dimlayer-clear-acm-150` | build-only artifact ready, not run on phone | `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-silver-drm-rm69260-mode120-dimlayer-clear-acm-150/manifest.txt` | Clean builder checkout at `12e24089b6e1804e3fe998edcd6e61613da4f43a`, `repo_dirty=no`, boot SHA-256 `4f7ac6b5b5e41864bbc246ebc23c8a4142faf61a7ca97adf796e3886a18d621c`; source hashes: `expose-tool.c` `6bde8bf7...`, Silver RC `9bb3bdb5...` |
| 2026-05-04T00:07:48Z | `bootimg-d6-silver-drm-rm69260-mode120-svblscale-acm-151` | build-only artifact ready, not run on phone | `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-silver-drm-rm69260-mode120-svblscale-acm-151/manifest.txt` | Clean builder checkout at `cdbcb4f3afb247d503974efd970d511df54678cc`, `repo_dirty=no`, boot SHA-256 `9fa128c2dd3de3759761a49e232c4385b63e683101d7bd8e5f9fe2fee143d4e8`; source hashes: `expose-tool.c` `62a34482ff6d6139129f554e08ec3d4417c9f9f6259b60b530d02c73da8876c0`, Silver RC `e5b294c404e76ac64278d8382663d20a527da07c015e15fbb8ef87c92d33c053`. Prior Silver evidence proves connector `62` exposes `sv_bl_scale=65535`; this target writes only that missing atomic property and leaves dimming writes out until a safe value/blob shape is source-backed. |
| 2026-05-04T00:21:28Z | static frame-event decode | source/static only, no phone run | `docs/d6-fleet/runs/20260504T002128Z-n-silver-frame-event-static.md` | Stock `msm_drm.ko` disassembly maps prior `sde_crtc_frame_event_work` `0x19|0x4444` to a video-vblank CRTC frame event with DONE plus release/retire-fence semantics. The remaining blocker moves past event registration/vblank and into panel/video accounting or stock SDM/MSM mode/power/post-switch side effects. |
| 2026-05-04T00:30:07Z | static DTBO vid-on check | source/static only, no phone run | `docs/d6-fleet/runs/20260504T003007Z-n-silver-dtbo-vidon-static.md` | Selected `dtbo_idx=49` RM69260 video node has no separate `qcom,mdss-dsi-on-command` payload; its `qcom,vid-on-commands` are 48 packets / 430 bytes / SHA-256 `d70d3a3229ca916a5012c90ae3b95f759839f378d8a5070a999ee9e31cc8370c`, exactly matching the current foreground vid-on replay. |
| 2026-05-04T00:37:25Z | static AI-scaler guard | source/static only, no phone run | `docs/d6-fleet/runs/20260504T003725Z-n-silver-ai-scaler-static.md` | Stock user space maps panel feature `15` to `SDE_DSPP_AIQE_AI_SCALER_V1`, but stock `msm_drm.ko` contains only `SDE_DSPP_AIQE_AI_SCALER_V`; do not spend Silver transport on an AI-scaler blob probe until live inventory confirms the exact property name/blob surface. |
| 2026-05-04T00:44:24Z | static video post-kickoff decode | source/static only, no phone run | `docs/d6-fleet/runs/20260504T004424Z-n-silver-postkickoff-static.md` | Stock `sde_encoder_phys_vid_handle_post_kickoff` maps to timing enable, optional DPU-sync/eSync/AVR hooks, and line-counter waits; useful diagnostics, but not a new display-start target without a named stock side effect below the already-proven KMS/DSI/vblank/frame-event path. |
| 2026-05-04T00:50:54Z | static QSync/DFPS closure | source/static only, no phone run | `docs/d6-fleet/runs/20260504T005054Z-n-silver-qsync-dfps-static.md` | Selected `dtbo_idx=49` RM69260 video node is DFPS-capable (`120/144/90/60/30`) and carries stock switch commands, but lacks QSync enable/command/min-fps/AVR-list and tearcheck properties; the exact 120 Hz switch command, autorefresh, AVR, and transfer-time branches are already accepted-but-insufficient. |

## Risks

- Serial/host: `build-machine` has multiple phones; every command must pin `00339362A000940` and hold the relevant board resource plus `~/.expose/d6-fleet/locks/` lock.
- Recovery: Silver is useful as a controlled Nothing evidence lane; avoid persistent writes unless the board deliberately promotes it and records a write-scope/restore decision.
- Display: transient rainbow observations are clues only; D3 requires repeatable visible text or retained proof tied to the same display path.
- Input: Silver is not the current keyboard topology lane; do not spend Silver time on D4 hub/keyboard unless the board promotes it.
- Storage: no destructive D6 rootfs work is authorized on Silver.
