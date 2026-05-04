# 20260504T035011Z N-SILVER Dimming Enable Cross-Lane Closure

Lane: `N-SILVER`
Scope: source/static review plus cross-lane Clear evidence; no Silver phone command
Status: closes duplicate Silver `dimming_dyn_ctrl=1` run; leaves `dimming_min_bl` split
Classification: accepted-but-insufficient display variable

## Summary

Clear run `157` executed the stock `DisplayBase::SetDimmingEnable(1)` side
effect on the same RM69260 first-frame 120 tuple Silver would use for a
one-variable dimming-enable probe. The run proved connector `62` property
`dimming_dyn_ctrl` was written with value `1`, the real foreground atomic commit
returned success, and the framebuffer latched on CRTC `164` / plane `86`.

The display-start signals did not improve enough to justify spending recovered
Silver transport on a duplicate `dimming_dyn_ctrl=1` run. During the live hold,
`num_bl_frames` stayed `0`, userspace `VSYNC` stayed `0`, measured FPS only had
one immediate `0.1 frame_count:1` sample before returning to `0.0
frame_count:0`, command-DMA frame fields stayed `0000`, and
`actual_brightness` stayed `0`.

N-CLEAR outcome evidence now records normal recovery: the runner classified the
probe as `result=fastboot`, captured post-run fastboot state for serial
`00339362A001843` on slot `a`, and serial-pinned recovery returned Clear to
stock Android on slot `_a`.

## Evidence

- Capsule: `docs/d6-fleet/runs/20260504T033716Z-n-clear-dimming-enable-artifact-capsule.md`
- N-CLEAR outcome:
  `docs/d6-fleet/runs/20260504T035005Z-n-clear-dimming-enable-run-157-outcome.md`
- Boot image:
  `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-mode120-dimming-enable-acm-157/boot.img`
  with SHA-256
  `6eb8b95e14d68e4756758a736495c8d6950a65922cd407f321f5432116d4c87b`.
- Runner evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T034348Z-d6-clear-drm-rm69260-mode120-dimming-enable-acm-157-nowrap/`
  and
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T034344Z-d6-clear-drm-rm69260-mode120-dimming-enable-acm-157-nowrap-orchestrator/`.
- Host serial console opened `/dev/cu.usbmodem2101`, accepted the `status`
  command, and finished cleanly with `result=ok` and `serial_read_bytes=101566`.
- Host USB monitor finished at `2026-05-04T03:49:45Z` with
  `added_serial_device_count=2`, `removed_serial_device_count=0`, and
  `snapshot_count=22`.
- Boot runner stdout records `result=fastboot` and post-run fastboot bundle
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260504T035003Z-post-d6-clear-drm-rm69260-mode120-dimming-enable-acm-157-nowrap-fastboot/`.
- Post-Android metadata capture:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T035118Z-d6-clear-drm-rm69260-mode120-dimming-enable-acm-157-post-android-metadata/`
  with `sys_boot_completed=1`, `slot_suffix=_a`, and the stock FroggerPro
  fingerprint.

## Accepted Side Effect

The retained serial log proves the dimming-enable side effect reached the live
DRM atomic request:

- `payload_drm_target_dimming_dyn_ctrl_enabled ... value=1`
- `payload_drm_atomic_dimming_dyn_ctrl_prop id=65 value=1` in both the
  test-only request and the real request
- real atomic result
  `req=2 test=0 nb=1 flags=0x600 ret=0 errno=0 conn=62 crtc=164 plane=86 fb=71`
- foreground latch
  `conn_crtc=164 active=1 mode=63 fb=71 plane_crtc=164`
- durable kmsg grep found retained `payload_drm_atomic_dimming_dyn_ctrl` hits

The standard first-frame target still brought the known live state up: DSI later
reported `enabled=enabled`, RM `CTRL_ENGINE = ON` / `VIDEO_ENGINE = ON`, and
Cesta kept `dsi0 en:1` during the foreground samples.

## Negative Display Result

The same retained samples kept the lower display proof negative:

- `target-foreground-post`, `post3`, `post15`, and `posthold` all reported
  backlight interpolation `0` via the `*_blf` readout.
- Userspace CRTC vsync stayed `VSYNC=0 AVR_STATUS=-61` during the live hold.
- FPS was transient only: the immediate sample reported `fps: 0.1 ...
  frame_count:1`, then `post3`, `post15`, and `posthold` all returned
  `fps: 0.0 ... frame_count:0`.
- Command-DMA line fields moved, but the trigger and success frame fields
  stayed `0000`.
- The backlight sysfs readout stayed `b=16383 a=0 max=16383`, so panel actual
  brightness remained zero.
- After the foreground fd closed, the post sample returned to inactive DRM/RM
  state and still had `VSYNC=0`, `fps: 0.0 frame_count:0`, and `post_blf=0`.

## Silver Decision

Do not queue a Silver run whose only new variable is stock
`SetDimmingEnable(1)` / connector `dimming_dyn_ctrl=1`. Clear `157` already
proved that side effect on the shared RM69260 tuple and showed no sustained
display-start improvement.

Reopen only if a later board update records a Silver-specific reason why Clear
`157` is not transferable, such as a confirmed Silver-only panel/boot-chain
selector difference or new live evidence contradicting the retained Clear
telemetry.

## Sibling `dimming_min_bl`

`dimming_min_bl` is not closed by run `157`. Source review shows it is a
separate stock path:

- `libsdmclient.so` exports separate binder/concurrency methods:
  `SDMServices::SetDimmingEnable` at `0xae08c`,
  `SDMServices::SetDimmingMinBl` at `0xae1a8`,
  `ConcurrencyMgr::SetDimmingEnable` at `0x44c50`, and
  `ConcurrencyMgr::SetDimmingMinBl` at `0x49ea0`.
- The concurrency methods dispatch to adjacent display vtable slots:
  `SetDimmingEnable` uses offset `0x3e0`; `SetDimmingMinBl` uses offset
  `0x3e8`.
- `libsdmcore.so` exports `DisplayBase::SetDimmingEnable(int)` at `0x5b840`
  and `DisplayBase::SetDimmingMinBl(int)` at `0x5ba80`.
- `SetDimmingEnable` loads the PP payload header at rodata `0x1d110`, feature
  id `0x15`, and stores `enable > 0 ? 1 : 0`.
- `SetDimmingMinBl` loads the adjacent PP payload header at rodata `0x1d120`,
  feature id `0x16`, clamps negative input to zero, and calls the same
  `SetPPConfig` virtual with a 40-byte payload.
- `libsdedrm.so` names both live connector properties,
  `dimming_dyn_ctrl` and `dimming_min_bl`.

Keep `dimming_min_bl` source-only until there is a concrete stock value,
callsite, or combined-payload reason. Do not combine it with `dimming_dyn_ctrl`
reflexively, because run `157` was intentionally one-variable evidence.
