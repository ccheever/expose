# Nothing Phone (4a) Pro Display Path Decision

Status: Draft
Date: 2026-04-29
Related: LLP 0120, LLP 0122, LLP 0114

## Decision

Current classification: **Path B confirmed; DRM/KMS atomic commit is accepted only through the full SDE connector/CRTC path so far; active-CRTC plane-only is blocked by `EINVAL`; fbcon/VT is not viable yet; the display blocker is now named as SDE command-mode framedone timeout (`_sde_encoder_phys_cmd_handle_framedone_timeout`) after the accepted full target commit**.

The stock artifacts strongly point to a vendor-module display path. The normal boot module list omits the main Qualcomm DRM/display helpers, while the recovery module list carries the display, panel notifier, touch, and DRM stack. A source-built in-tree MSM DRM + fbcon/VT candidate kernel built successfully, but the silver non-persistent probe returned to stock Android without the expected candidate kernel marker in `/proc/version`.

The 2026-04-29 silver/Linux D1b handoff probes split the remaining display question in two. With the stock-compatible kernel config, the 170-module display closure loads completely and reaches Qualcomm MSM DRM / SDE / DSI initialization. With fbcon/VT/DRM fbdev enabled, stock display modules fail KMI symbol-version checks. The follow-up Clear/macOS and silver/Linux no-handoff probes then proved that explicitly loading `msm_drm.ko` and dependencies exposes `/dev/dri/card0` before stock Android. Do not spend the next attempt on fbcon.

The first D3 DRM smoke renderer opened `/dev/dri/card0`, selected connector `33` at `5120x2560`, allocated and mapped a dumb XRGB8888 buffer, and drew the proof pattern, but both legacy `DRM_IOCTL_MODE_SETCRTC` and a direct atomic fallback returned `EINVAL`. The 2026-04-29 silver/Linux diagnostic pass found the driver-current tuple instead: connector `62`, encoder `61`, CRTC `166`, primary plane `88`, mode `1080x2400x144vid_cmd`, and `XR24`. Atomic `TEST_ONLY | ALLOW_MODESET` passed there, and the real nonblocking atomic commit returned `ret=0`; follow-up bounded child-commit runs repeated that result with a framebuffer hold, including Clear/macOS temporary HID runs. An attended silver visual check saw only a black panel after the Nothing logo disappeared. A corrected Clear/macOS active-CRTC plane-only smoke then failed for both `XR24` and `AR24` without connector/CRTC property writes or `ALLOW_MODESET`. The latest Clear runs show linear `XR24`/`AR24` support in `IN_FORMATS`, backlight/DSI state that is not fully enabled, and Android minidump `restart_info = _sde_encoder_phys_cmd_handle_framedone_timeout` after the accepted full commit. The next D3-facing work is the SDE command-mode framedone path, not another connector-33/raw-legacy or format/modifier scan.

## Evidence

Stock-artifact inventory bundle:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/display-module-inventory/20260429T042448Z-d1a-silver-stock-artifact-inventory/
```

Inventory facts:

- stock artifact set: `FroggerPro_B4.1-260323-1635`
- silver serial: `00339362A000940`
- `modules.load` count: 121
- `modules.load.recovery` count: 347
- display/touch/GPU extra request count: 15
- expanded display closure count: 170
- normal `modules.load` has `gpucc-sun.ko` and `dispcc-sun.ko`, but not `msm_drm.ko` or `drm_display_helper.ko`
- recovery `modules.load.recovery` has `drm_dp_aux_bus.ko`, `drm_display_helper.ko`, `panel_event_notifier.ko`, `touchpanel_event_notify.ko`, `nt_display_notifier.ko`, `msm_drm.ko`, `msm_ext_display.ko`, `msm-mmrm.ko`, `spi-msm-geni.ko`, `q2spi-geni.ko`, and `goodix_fp.ko`
- `dtbo.img` and `vendor_boot` DTB strings confirm the RM69260 BOE DSI panel, Qualcomm SDE/KMS bindings, DSI controller/PHY paths, and FroggerPro AMOLED power supply strings

Candidate in-tree kernel build:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1a-fbcon-msm-001-silver/
```

Important hashes and markers:

- output `boot.img` sha256: `ccd05ce3df0d0cb374c0c3970bf65471a6200a2a24511b1853ebf409f3092b4b`
- replacement kernel sha256: `36a1af06c13a492b24447ca9e8360e15e300c2240d2e6feac86b8d9f46328e1f`
- kernel marker expected in `/proc/version`: `kleaf@expose-d1a-fbcon-msm-001`
- source marker: `expose.d1a.fbcon.msm.001`
- enabled candidate options include `CONFIG_DRM_MSM=y`, `CONFIG_DRM_MSM_MDSS=y`, `CONFIG_DRM_MSM_DPU=y`, `CONFIG_DRM_MSM_DSI=y`, `CONFIG_DRM_FBDEV_EMULATION=y`, `CONFIG_FB=y`, `CONFIG_FRAMEBUFFER_CONSOLE=y`, `CONFIG_VT=y`, and `CONFIG_VT_CONSOLE=y`

Silver non-persistent probe:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T043138Z-d1a-fbcon-msm-001-silver/
```

Result:

- `fastboot boot` accepted the 98 MiB candidate image
- runner observed `saw_fastboot_handoff=yes`
- runner result was `android`
- post-probe Android returned as silver serial `00339362A000940`, slot `_a`, verified boot `orange`, `sys.boot_completed=1`
- post-probe `/proc/version` showed the stock-looking `kleaf@build-host` string, not `kleaf@expose-d1a-fbcon-msm-001`
- stock user restrictions denied `/proc/cmdline`, `dmesg`, pstore listing, and last-kmsg capture

Interpretation: the build artifact was real and contained the marker, but the phone-side evidence did not prove that this kernel reached Android as the active kernel. Treat the run as a candidate-kernel negative/fallback result, not as display evidence.

## Silver/Linux D1b Module-Closure Probes

Two non-persistent handoff probes ran on silver from the Linux build machine on 2026-04-29. Both used strict serial pinning for silver serial `00339362A000940` and returned to Android on slot `_a` with verified boot `orange`.

### fbcon/VT Kernel Config

Artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-vendor-display-closure-handoff-001-silver/
```

Evidence:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T044421Z-d1b-vendor-display-closure-handoff-001-silver/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T044510Z/
```

Result:

- active kernel marker: `kleaf@expose-d1b-vendor-display-001`
- module closure: 170 requested, 166 loaded, 4 failed
- failures: `drm_display_helper.ko`, `msm_drm.ko`, `qti_amoled_ecm.ko`, `goodix_fp.ko`
- failure class: symbol-version and missing-symbol errors, including `devm_backlight_device_register`, DRM DP helpers, backlight helpers, `drm_panel_*`, `of_drm_find_panel`, and `drm_helper_mode_fill_fb_struct`
- storage remained healthy: stage0 later saw 115 by-name entries and mounted `metadata` read-only

Interpretation: enabling fbcon/VT/DRM fbdev support before loading stock display modules changes enough exported-symbol ABI to break the Path B module stack. This is not the next viable console route.

### Stock-KMI Kernel Config

Artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-vendor-display-closure-stockkmi-handoff-001-silver/
```

Evidence:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T045224Z-d1b-vendor-display-closure-stockkmi-handoff-001-silver/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T045313Z/
```

Result:

- active kernel marker: `kleaf@expose-d1b-stockkmi-display-001`
- module closure: 170 requested, 170 loaded, 0 failed
- display modules loaded successfully, including `drm_display_helper.ko`, `msm_drm.ko`, `qti_amoled_ecm.ko`, and `goodix_fp.ko`
- MSM DRM / SDE / DSI logs show SMMU domains created, DSI PHY/controller probes succeeding, `msm_drm` binding display components, and DRM initializing `msm_drm 1.4.0` on minor 0
- during the immediate stage0 inventory, `/sys/class/drm` contained only `version`; `/sys/class/graphics` was absent because the stock-KMI config has no framebuffer console/fbdev substrate
- storage stayed healthy: stage0 saw 115 by-name entries and mounted `metadata` read-only

Interpretation: the Path B stock module closure is viable under the stock-compatible KMI. The display bring-up path is now about getting a usable Expose rendering/control surface after the vendor DRM stack binds, not about discovering the basic module order.

## Clear/macOS No-Handoff Probe

Artifact:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-prekbd-hid-msmdrm-001/
```

Evidence:

```text
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T050143Z-d6-clear-prekbd-hid-msmdrm-001-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T050259Z-d6-clear-prekbd-hid-msmdrm-001/
```

Result:

- Clear serial: `00339362A001843`
- output `boot.img` sha256: `9afa077edcb4774bd53cf0b5ab13049409d32537e74060361c4e96a4d582e2c1`
- same-boot HID control returned all six status lines, then `ack reboot`
- stage0 status after explicit `msm_drm.ko` dependency-expanded load: `drm=11`, `dri=1`, `card0=1/1`
- DRM samples included `card0-sde-crtc-*` and `renderD128`
- framebuffer and VT substrate remained absent: `graphics=-1`, `fb=0/0`, `tty0=0/0`, `tty1=0/0`
- Android returned cleanly to slot `_a` with `sys.boot_completed=1`

Interpretation: D1b is no longer blocked on creating a DRM device in no-handoff mode. The viable display substrate is DRM/KMS under stock-compatible KMI. There is still no evidence for fbcon, `/dev/fb0`, or `/dev/tty1`.

## Silver/Linux No-Handoff Cross-Check

Artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-display-prekeyboard-acm-001-silver/
```

Evidence:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T051108Z-d1b-stockkmi-display-prekeyboard-acm-001-silver-linux-acm-orchestrator/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T051252Z/
```

Result:

- silver serial: `00339362A000940`
- output `boot.img` sha256: `e8875de3729313556106ade0714683b5dc654833bdfaefd80eb3698947f303e9`
- source stage0 marker: `kleaf@expose-d1b-prekbd-acm-001`
- module bundle: 178 entries, starting from the proven 170-module display closure plus USB ACM/status dependencies
- pmsg-retained no-handoff status at tick 0: `drm=11`, `graphics=-1`, `fb0=0/0`, `tty0=0/0`, `tty1=0/0`, `role=1`, `udc=0`, `bound=0`
- samples included DRM nodes such as `card0-sde-crtc-2`, `renderD128`, and `/dev/dri/card0`
- USB role force then exposed `a600000.dwc3`, bound ACM successfully, and the Linux host enumerated `Expose Stage0 Console` on `/dev/ttyACM0`
- the host user could not open `/dev/ttyACM0` due permissions, so the authoritative status channel for this run is pmsg rather than live ACM text
- silver returned cleanly to Android on slot `_a` with verified boot `orange`

Interpretation: the Clear/macOS DRM result reproduces on silver/Linux with strict serial pinning. The remaining Linux-host issue is operator access to the ACM device node, not phone-side USB gadget creation.

## Silver/Linux DRM Smoke Renderer

The first stock-KMI no-handoff D3 renderer attempts ran on silver serial `00339362A000940` from the Linux build machine.

Legacy-only artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-smoke-acm-001-silver/
```

Evidence:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T053243Z-d1b-stockkmi-drm-smoke-acm-001-silver-linux-acm-orchestrator/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T053453Z/
```

Result:

- output `boot.img` sha256: `250b0b99a4d198e0b061da7f11539214cfe8896f7949a6d088ec472051d43070`
- pmsg reached `payload_drm_smoke_begin`
- renderer opened `/dev/dri/card0` and got far enough to report mode `5120x2560`
- `payload_drm_smoke_done result=failed step=setcrtc errno=22 mode=5120x2560`
- USB ACM still enumerated as `Expose Stage0 Console`, but host permissions blocked `/dev/ttyACM0` reads
- silver returned to Android on slot `_a` with verified boot `orange` and `sys.boot_completed=1`

Atomic-fallback artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-smoke-atomic-acm-001-silver/
```

Evidence:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T054327Z-d1b-stockkmi-drm-smoke-atomic-acm-001-silver-linux-acm-orchestrator/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T054535Z/
```

Result:

- output `boot.img` sha256: `06e8ed7752b095d3a00cdca436120836fc9e28f6cd2c497578ecb5ab422c546f`
- pmsg recorded `payload_drm_smoke_legacy_failed errno=22 mode=5120x2560`
- atomic fallback also failed: `payload_drm_smoke_done result=failed step=atomic method=none errno=22 mode=5120x2560`
- USB ACM enumerated again, but the host user still could not open `/dev/ttyACM0`
- silver returned to Android on slot `_a` with verified boot `orange` and `sys_boot_completed=1`

Interpretation: the stock-KMI no-handoff lane can enumerate DRM/KMS and can allocate/mmap/draw a dumb-buffer proof, but the display-up gate is now the actual modeset commit. Treat `/dev/dri/card0` presence as D1b success, not D3 success.

Instrumented/driver-preferred artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-kms-target-nonblock-001-silver/
```

Evidence:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T063625Z-d1b-stockkmi-kms-target-nonblock-001-silver-manual/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T064014Z/
```

Result:

- output `boot.img` sha256: `3ca9519a31ff70909bcda998088db48973009e65cf4b877f3afe022d89b551de`
- DRM resources reported 3 connectors, 3 encoders, 4 CRTCs, and max dimensions `20480x8640`
- CRTC `166` was already active/mode-valid at `1080x2400`
- active-CRTC plane-only attempts on primary plane `88` failed first: `XR24` and `AR24` both reported `atest=22`; legacy `SETPLANE` also reported `errno=22`
- the full atomic scan then selected connector `62`, encoder `61`, CRTC `166`, primary plane `88`, mode index `0`, `1080x2400x144vid_cmd`, `XR24`
- submitted property IDs included connector `CRTC_ID=20`, CRTC `MODE_ID=23`, CRTC `ACTIVE=22`, plane `FB_ID=17`, plane `CRTC_ID=20`, source props `9/10/11/12`, and CRTC box props `13/14/15/16`
- atomic `TEST_ONLY` succeeded on the connector-62 tuple, then the real nonblocking atomic commit returned `payload_drm_atomic_result req=3 test=0 nb=1 ret=0 errno=0`
- silver returned to Android on slot `_a` with verified boot `orange` and `sys_boot_completed=1`

Interpretation: raw KMS was not the blocker; the blocker was choosing the wrong connector/mode path and using a blocking commit. The viable D3 substrate is the stock-KMI MSM DRM path with full atomic commit on connector `62`/CRTC `166`/plane `88` at `1080x2400`. Physical visual confirmation is still not recorded because the Linux host ACM path remains blocked and the run relied on pmsg after Android return.

### Targeted Child-Commit Confirmation

Two follow-up silver/Linux no-handoff runs kept the same connector `62` / CRTC `166` / primary plane `88` / `1080x2400` tuple, moved the real nonblocking commit into a child process, and used the parent payload as the bounded reporting surface.

First child artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-kms-target-child-001-silver/
```

Evidence:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T070118Z-bootimg-d1b-stockkmi-kms-target-child-001-silver-manual/
```

Result:

- output `boot.img` sha256: `653b725091a08a499cedf590466a8c50b29774fc0de906c7ea9c7736bb010722`
- `fastboot boot` succeeded and silver returned to Android on slot `_a` with verified boot `orange`
- pmsg preserved the target tuple, connector state, CRTC state, mode selection, property IDs, submitted atomic values, and `payload_drm_atomic_result req=1 test=1 nb=0 ret=0 errno=0`
- pmsg volume was still too high: `logcat -L` ended with `Unexpected EOF` before the child commit result

Bounded-pmsg child artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-kms-target-child-lite-001-silver/
```

Evidence:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T071338Z-bootimg-d1b-stockkmi-kms-target-child-lite-001-silver-manual/
```

Result:

- output `boot.img` sha256: `e0ce002fef387ffab61aedc102a35ed05dd8da3105ab5ed10bd62c7a41352cae`
- runner timing was clean: the device left fastboot after `fastboot boot`, then returned over adb; final Android state was slot `_a`, verified boot `orange`, `sys_boot_completed=1`
- stage0 bound the ACM gadget internally (`usb_bind result=ok`, `usb_tty_open result=ok`, `usb_tty_write result=49`) but the Linux host monitor saw no `/dev/ttyACM*`
- host kernel logs during the run showed repeated USB enumeration failures (`error -62`, `error -110`, `error -71`) before stock Android re-enumerated as serial `00339362A000940`
- pmsg retained the decisive KMS path: `payload_drm_atomic_result req=1 test=1 nb=0 ret=0 errno=0`, then child real commit `payload_drm_atomic_result req=2 test=0 nb=1 ret=0 errno=0`, `payload_drm_atomic_done plane=88 nb=1 result=ok`, and `payload_drm_target_child_result ret=0 errno=0 hold=45`

Interpretation: the software KMS commit gate is repeatably crossed on the stock-KMI MSM DRM path. The remaining uncertainty is physical visibility, not generic KMS mechanics. The Linux host same-boot channel has two separate issues to keep distinct: one run enumerated ACM but user permissions blocked opening it; the later child-lite run failed earlier at USB enumeration, despite the phone-side gadget bind reporting success.

### Attended Physical Visibility Check

Attended silver/Linux rerun, 2026-04-29 UTC:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T072546Z-bootimg-d1b-stockkmi-kms-target-child-lite-001-silver-manual/
```

Result:

- reused `bootimg-d1b-stockkmi-kms-target-child-lite-001-silver` (`sha256=e0ce002fef387ffab61aedc102a35ed05dd8da3105ab5ed10bd62c7a41352cae`)
- operator watched the panel during the proof window and reported that after the Nothing logo disappeared, the screen stayed black; no color-band proof or text was visible
- software result still succeeded: `payload_drm_atomic_result req=1 test=1 nb=0 ret=0 errno=0`, child real commit `payload_drm_atomic_result req=2 test=0 nb=1 ret=0 errno=0`, and `payload_drm_target_child_result ret=0 errno=0 hold=45`
- phone returned cleanly to stock Android: slot `_a`, verified boot `orange`, `sys_boot_completed=1`
- host ACM still did not appear as `/dev/ttyACM*`; host kernel logs again showed repeated USB descriptor/enumeration errors before stock Android re-enumerated

Interpretation: this is a **negative physical-visibility result**, not a KMS commit failure. The framebuffer commit is accepted by the driver, but the committed buffer is not visible on the built-in panel under the current stage0 conditions.

### Silver Visibility Diagnostics

Visibility-target artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-kms-visibility-001-silver/
```

Evidence:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T075646Z-bootimg-d1b-stockkmi-kms-visibility-001-silver-manual/
```

Result:

- output `boot.img` sha256: `437b0d88381e7234852cb8fa815fcaf5f669644a9f71dd033e3f2acc8128fe32`
- pre-target visibility markers survived through pmsg; later target/post markers did not survive, so this run is pre-state evidence rather than another commit result
- panel backlight state before KMS target: `panel0-backlight b=3276 a=0 max=8191 p=0`; writing `bl_power=0` and max brightness reported success as `after=8191/0`
- DRM sysfs had `card0-DSI-1:connected/disabled/On/-`; the connector property dump already had `CRTC_ID=166`, while CRTC `166` had `ACTIVE=1` and `MODE_ID=258`
- plane `88` was primary (`type=1`), attached to CRTC `166`, but had `FB_ID=0` and all CRTC/SRC dimensions still zero before the proof path
- plane `88` `IN_FORMATS` blob parsed successfully: 48 formats, one linear modifier; the compact list includes `AR24`, `XR24`, and related RGB/XRGB/ARGB variants
- host ACM did not appear for this run; post-Android pmsg remained the only useful telemetry

Visibility-only artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-kms-visibility-only-001-silver/
```

Evidence:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T080806Z-bootimg-d1b-stockkmi-kms-visibility-only-001-silver-manual/
```

Result:

- output `boot.img` sha256: `e3459627672c72f76dd53ef2a16803833ee146cc31f639ac37bd8b78036aa163`
- the payload avoided KMS buffer allocation and commit; it was intended to isolate backlight/property state
- Linux host ACM enumerated and opened successfully as `/dev/ttyACM0`; udev identified `Expose Stage0 Console`, `ID_VENDOR_ID=1d6b`, `ID_MODEL_ID=0104`, `ID_SERIAL_SHORT=expose-stage0-clear`
- live serial capture succeeded with 574 bytes: `EXPOSE stage0 tick=1...11` plus `EXPOSE ack command=status tick=2`
- manual post-Android collection returned silver to `device`, slot `_a`, verified boot `orange`, `sys.boot_completed=1`
- `logcat -L` did not recover previous-boot pmsg for this run, so payload visibility markers were not available after Android return

Interpretation: the panel looks logically connected and the active CRTC path exists before our target commit, but `actual_brightness=0` is suspicious and must be measured after the unblank write in a telemetry path that actually survives. The important operational change is that the Linux host ACM bottleneck is now cleared for at least the visibility-only payload; the next Silver probe should send the payload summary over ACM, not only PID1 tick/status lines and not only pmsg.

Visibility-only ACM artifact:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-kms-visibility-only-acm-006-silver/
```

Evidence:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T092000Z-bootimg-d1b-stockkmi-kms-visibility-only-acm-006-silver-manual/
```

Result:

- output `boot.img` sha256: `7bd45473ba88b20751f5e5a65d569e8da9d5428efdce495611fc0185d97d3564`
- Linux host ACM opened `/dev/ttyACM0` as `ccheever` and captured 9347 bytes of same-boot telemetry
- PID1 delayed payload dispatch until ACM was live: `stage0_control_dispatch tick=2 by_name=115 usb_ready=1`
- `/expose-tool` inherited the PID1 ACM fd and emitted live payload markers, including `payload_enter`, `payload_drm_visibility_begin`, property dumps, `IN_FORMATS`, and `payload_drm_visibility_done result=ok errno=0 waited=0`
- after the unblank write, `panel0-backlight` still reported `brightness=8191 actual_brightness=0 bl_power=0`
- DRM sysfs still reported `card0-DSI-1:connected/disabled/On/-`; connector `62` had `CRTC_ID=166`, CRTC `166` had `ACTIVE=1` and `MODE_ID=258`, and plane `88` remained primary with linear `AR24`/`XR24` support
- the payload exited status 1 because two non-critical rc commands failed, but the visibility diagnostic itself returned `result=ok`

Interpretation: the Silver/Linux same-boot ACM path is now usable for payload results. The repeated `actual_brightness=0` and disabled DSI state make the next display work a panel/DSI/SDE enable-path probe, not another generic DRM enumeration pass.

## Clear/macOS DRM Smoke Renderer

The Clear/macOS HID route is the authoritative attended lane for same-boot no-handoff D3 follow-ups.

Atomic-fallback artifact:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-smoke-hid-004/
```

Evidence:

```text
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T055619Z-d6-clear-drm-smoke-hid-004-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T055759Z-d6-clear-drm-smoke-hid-004/
```

Result:

- output `boot.img` sha256: `e8f1b34b5ff9f4acae8ca8a274d910598afd2a96ae99957a703bef35a3d0d08a`
- HID status/reboot worked and Android returned on Clear serial `00339362A001843`, slot `_a`, verified boot `orange`
- legacy `SETCRTC` failed with `errno=22` for mode `5120x2560`
- atomic fallback selected connector `33`, CRTC `166`, primary plane `88`, and also failed atomic commit with `errno=22`

Instrumented atomic-scan artifact:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-smoke-hid-005/
```

Evidence:

```text
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T061051Z-d6-clear-drm-smoke-hid-005-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T061233Z-d6-clear-drm-smoke-hid-005/
```

Result:

- output `boot.img` sha256: `e206f7cb7720cc8932a07f2c0c67c10c83080cb2e1209c790a25e077967aee2d`
- DRM resources reported 3 connectors, 3 encoders, 4 CRTCs, and max dimensions `20480x8640`
- CRTC `166` was already mode-valid at `1080x2400`; CRTCs `231`, `240`, and `249` were also enumerated
- connected connector `33` was type `15` with 37 modes and encoder `32`
- primary plane `88` had `possible=0xf` and supported both `XR24` and `AR24`
- the scan logged modes from `5120x2560` and `2160x5120` down through common fallback modes such as `1920x1080`, `1366x768`, `1360x768`, `1280x800`, and `1280x768`
- every observed atomic `TEST_ONLY` candidate returned `errno=22`; no `ret=0` candidate was seen
- Android returned cleanly with `sys_boot_completed=1`; the host HID monitor found the gadget but received no status reports during the logging-heavy scan

Interpretation: generic raw KMS is no longer the fastest Nothing display route by itself. The remaining display work needs an MSM/SDE-specific missing piece: a DRM-client-helper path, an Android/HWC-style private property sequence, a panel/topology sysfs trigger, or a smaller named setup step. Further raw KMS attempts should change one of those variables explicitly.

Active-CRTC plane-only artifact:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-smoke-hid-009/
```

Evidence:

```text
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T071413Z-d6-clear-drm-smoke-hid-009-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T071416Z-d6-clear-drm-smoke-hid-009/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T071552Z-d6-clear-drm-smoke-hid-009/
```

Result:

- output `boot.img` sha256: `bc3b7f250dcb96305da2cb911502956d1f6af61efaa35feae872f63278b0248e`
- payload `expose-tool` sha256: `907b8e37a137ba5818c0132b9c1f05b582ccdb64531f3e9f066ac88e565c8128`
- payload rc sha256: `077febcfceabfd714745d0e696a01ec3915e9a26b732d841e104dba828c51a5c`
- the payload rc was the one-line active-CRTC smoke: `drm-smoke d3-drm-smoke /dev/dri/card0 8 24 /tmp/drm-smoke.txt`
- HID status/reboot remained healthy: 15 input reports, two host commands, `ack status`, and `ack reboot`
- DRM resources reported 3 connectors, 3 encoders, 4 CRTCs, and max dimensions `20480x8640`
- CRTC `166` was active at `1080x2400`
- the build submitted only legacy `SETPLANE` and atomic plane-only updates against plane `88`; it did not submit connector `CRTC_ID`, CRTC `MODE_ID`, CRTC `ACTIVE`, `ALLOW_MODESET`, or connector-plane fallback commits
- `XR24` failed with legacy `SETPLANE errno=22` and atomic plane-only `TEST_ONLY errno=22`
- `AR24` also failed with legacy `SETPLANE errno=22` and atomic plane-only `TEST_ONLY errno=22`; final marker was `payload_drm_smoke_done result=failed step=plane_only method=none errno=22 mode=1080x2400`
- Android returned to Clear serial `00339362A001843`, slot `_a`, verified boot `orange`, `sys_boot_completed=1`

Interpretation: the active plane by itself is not enough to write the current scanout buffer with a dumb-buffer FB under these constraints. The next useful probe should parse the `IN_FORMATS` blob and SDE plane/private properties for plane `88` and the active CRTC path. Do not spend another run on connector `33`, generic mode lists, or adding `ALLOW_MODESET` back to this lane.

Target-child Clear artifact:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-target-child-hid-001/
```

Evidence:

```text
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T075013Z-d6-clear-drm-target-child-hid-001-r3-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T075153Z-d6-clear-drm-target-child-hid-001-r3/
```

Result:

- output `boot.img` sha256: `8ed5ee576a45901dc04cbcc3f5f468dae731fbca80b4c9f1379d44848e44028e`
- built on Hetzner Builder 3 (`expose-builder-nothing`) from `/home/ccheever/projects/expose-codex-llp0120`, then copied back to the Mac for the attended Clear run
- runner environment pinned `ANDROID_SERIAL=00339362A001843` and `FASTBOOT_SERIAL=00339362A001843`; earlier unpinned attempts failed in pre-capture selection and are not image behavior evidence
- payload rc targeted connector `62`, CRTC `166`, primary plane `88`, mode `1080x2400`, and a 45 second hold
- stage0 pre-keyboard tick still had no fbdev/TTY substrate: `drm=1`, `fb0=0/0`, `tty0=0/0`, `tty1=0/0`; by payload time DRM resources were available
- the target tuple passed foreground atomic `TEST_ONLY`: `payload_drm_atomic_result req=1 test=1 nb=0 ret=0 errno=0`
- the forked real nonblocking commit also returned immediately: `payload_drm_atomic_result req=2 test=0 nb=1 ret=0 errno=0`, `payload_drm_atomic_done plane=88 nb=1 result=ok`, and `payload_drm_target_child_result ret=0 errno=0 hold=45`
- HID enumerated as `Expose Stage0 HID`; the host could send `status` and attempted `reboot`, but received zero input reports in this run
- Clear returned to stock Android on slot `_a` with verified boot `orange` and `sys_boot_completed=1`

Interpretation: Clear now repeats the silver software KMS result in the preferred same-boot temporary lane. The result does not prove physical visibility and does not fix HID input-report delivery; it only confirms that the full connector/CRTC/plane atomic path is accepted on Clear when the run is serial-pinned and built from the Hetzner Nothing builder.

### Clear Target-Commit Visibility Diagnostics

Clear/macOS follow-ups on 2026-04-29 UTC narrowed the remaining D3 question from "can KMS commit?" to "does the accepted commit become visible scanout?"

Decisive target-child repeat:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-target-child-hid-006/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T072658Z-d6-clear-drm-target-child-hid-006-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T072701Z-d6-clear-drm-target-child-hid-006/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T072838Z-d6-clear-drm-target-child-hid-006/
```

Result:

- output `boot.img` sha256: `564177fddf45eae874de83ab75387cf8d4e0913c88d64d30dfa20cdbb22c9911`
- foreground `TEST_ONLY` succeeded: `payload_drm_atomic_result req=1 test=1 nb=0 ret=0 errno=0`
- child real nonblocking commit succeeded: `payload_drm_atomic_result req=2 test=0 nb=1 ret=0 errno=0`, `payload_drm_atomic_done plane=88 nb=1 result=ok`, and `payload_drm_target_child_result ret=0 errno=0 hold=45`
- Clear returned to Android on slot `_a`

Visibility/property diagnostic:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-visibility-target-hid-007/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T074427Z-d6-clear-drm-visibility-target-hid-007-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T074430Z-d6-clear-drm-visibility-target-hid-007/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T074607Z-d6-clear-drm-visibility-target-hid-007/
```

Result:

- output `boot.img` sha256: `0dff71277241276a70eca14dbaded369c3f4bd798c050976a6ebd478d92620dc`
- no backlight class entries were visible at payload time: `payload_display_backlight entries=0 errno=0`
- no useful `/sys/class/drm` entries were visible to the payload: `payload_display_drm_sysfs entries=0 data=-`
- connector `62` already had `DPMS=0`, `CRTC_ID=166`, `panel_mode=2`, `bl_scale=1024`, `sv_bl_scale=65535`, `LP=0`, `frame_trigger_mode=0`, `dsc_mode=0`, `topology_control=0`
- CRTC `166` had `ACTIVE=1`, `MODE_ID=258`, `core_clk=660000000`, and high AB/IB votes
- primary plane `88` had `FB_ID=0`, `CRTC_ID=166`, zero CRTC/SRC geometry before the target commit, `alpha=65535`, and `zpos=0`
- plane `88` `IN_FORMATS` parsed as 48 formats and one linear modifier; `XR24` and `AR24` are supported, so the earlier plane-only failures are not explained by a missing fourcc/modifier
- target commit again returned `ret=0` with a 70 second hold, but HID did not attach this run

Core-state/post-commit diagnostics:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-core-state-target-hid-009/
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-child-post-state-hid-010/
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-child-post-state-hid-011/
```

Result:

- `-009` (`boot.img` sha256 `c93eeca7314c315ce77ae08b4f2eb3a755112bf0328bd5f939b8a707d74eda83`) proved pre-target core state: connector/CRTC active, but plane `88` still had `fb=0` and zero CRTC/SRC geometry before the target commit
- `-010` (`boot.img` sha256 `ee45d364e1b736a1041d6084998ab8d0d5d15b6d51d9bc1c1f23acee8b0e1361`) inserted post-commit child state reads; pmsg stopped after `payload_drm_atomic_done plane=88 nb=1 result=ok`, before any child-post state marker
- `-011` (`boot.img` sha256 `8c78071c47821fcd269c7e82d8043ea892cb8637be84c23c390b78c2fa8e8aed`) added checkpoints and HID attached; pmsg reached `payload_drm_target_child_commit_result ret=0 errno=0` and `payload_drm_target_child_post_step step=sleep_begin seconds=1`, but never reached `sleep_done`
- Clear returned to Android after `-010` and `-011`; `-011` created Android minidump/crashlog traces and `sys.first.rescue_reboot=1`, but pstore/last-kmsg remained inaccessible from stock Android

Visibility-post Clear artifact:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-visibility-post-hid-011/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T084554Z-d6-clear-drm-visibility-post-hid-011-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T084734Z-d6-clear-drm-visibility-post-hid-011/
```

Result:

- output `boot.img` sha256: `05dd44aa265a611a88dd4ba0396e002151d23586683f3bdf99a7f2e73be7e4de`
- built on Hetzner Builder 3 (`expose-builder-nothing`) from `/home/ccheever/projects/expose-codex-llp0120`, then copied back to the Mac for the serial-pinned Clear run
- the build used system Ubuntu clang 18.1.3 for this operational artifact because the current invocation did not use the staged canonical Android clang prebuilt path
- HID enumerated and the host sent both commands, but `input_report_count=0`; the structured status evidence is still pmsg/logcat after Android return
- pre-keyboard status still had no fbdev or TTY substrate: `drm=1`, `graphics=-1`, `fb0=0/0`, `tty0=0/0`, `tty1=0/0`
- backlight unblank/write reported success on `panel0-backlight`, changing `brightness` from `3276` to `8191`, but `actual_brightness` stayed `0` and `bl_power` stayed `0`
- `/sys/class/drm` had `card0-DSI-1:connected/disabled/On/-`; connector `62` had `CRTC_ID=166`, CRTC `166` had `ACTIVE=1` and `MODE_ID=258`, and plane `88` was primary but still had `FB_ID=0` and zero CRTC/SRC geometry before the target path
- plane `88` `IN_FORMATS` parsed as 48 formats with one linear modifier; the compact list includes `XR24` and `AR24`
- foreground atomic `TEST_ONLY` and child real nonblocking commit both returned `ret=0`; retained pmsg stopped at `payload_drm_target_child_post_step step=sleep_begin seconds=1` before `sleep_done`, child post-state, or `payload_done`

Interpretation: the accepted real commit still appears to wedge or reboot the temporary stage0 environment before even a one-second child sleep can complete. The newest clue is that the easy format/modifier explanation is gone while the panel path remains logically disabled: brightness writes succeed, but `actual_brightness=0` and DSI sysfs says `disabled`. This explains why software commit success has not become D3: the KMS API accepts the request, but the panel/DSI/display pipeline does not produce a stable observable session under the current stage0 conditions.

Visible-hold Clear artifact:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-visible-target-hid-012/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T085411Z-d6-clear-drm-visible-target-hid-012-orchestrator/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T085414Z-d6-clear-drm-visible-target-hid-012/
/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T085550Z-d6-clear-drm-visible-target-hid-012/
```

Result:

- output `boot.img` sha256: `e63a297dae94dc374759a5e6628a725668fd36c25701d9a67b52a706e5639a81`
- payload `expose-tool` sha256: `19b7059550445ba4bb86ca4e67941525b72b24730ed66d1c7e1a9d4170560ea1`
- payload rc sha256: `e0275986cc51ae280abfbec1cc314cd39244a226ea6851da9934c13e762b39a0`
- packaged `expose-drm-visible-target.rc`, which disables post-commit diagnostics and uses a 100 second visible hold
- foreground `TEST_ONLY` succeeded: `payload_drm_atomic_result req=1 test=1 nb=0 ret=0 errno=0`
- child real commit returned success and the child result marker survived: `payload_drm_atomic_result req=2 test=0 nb=1 ret=0 errno=0`, `payload_drm_target_child_commit_result ret=0 errno=0`, `payload_drm_target_child_result ret=0 errno=0 hold=100 post_diag=0`
- HID attached (`device_found_count=1`) and accepted two host reports, but produced zero input reports after the commit
- Clear returned to Android on slot `_a`, verified boot `orange`, `sys_boot_completed=1`
- Android minidump extraction reported `restart_info = _sde_encoder_phys_cmd_handle_framedone_timeout`; `sys.first.rescue_reboot=1` and `vendor.nt_dump.last_dump=panic_log_2026-04-29-01-55-55`

Interpretation: the blocker is now named. The accepted KMS request enters the SDE command-mode path and times out waiting for framedone. Next work should inspect the TE/vsync/frame-trigger path, DSI command-mode kickoff, panel low-power state, topology/private SDE properties, and any Android/HWC sequence needed before a standalone KMS client can present a frame.

## Pink/Windows Installed-Mode DRM Safety Run

Pink validated that a D3-class DRM/KMS telemetry image remains recoverable when installed to `boot_a`, but it did not produce usable no-handoff display telemetry.

Artifact:

```text
/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-persistent-boot-a-pink-drm-kms-props-001/
```

Evidence:

```text
roms-etc/nothing-windows-evidence-zips/20260429T060738Z-bootimg-persistent-boot-a-pink-drm-kms-props-001.zip
/Users/ccheever/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260429T060754Z/
```

Result:

- output `boot.img` sha256: `ce5f72f69877eaed0a39cca88cfe5962416e4cf7fe9d0d2b3dc76c424d21dff8`
- Windows wrapper review passed with `gap_count=0`, two passive captures, `probe_fastboot_ok=True`, and `restore_boot_ok=True`
- the image used bootloader-fastboot exit and did not enable Pink/Windows same-boot USB control
- no `payload_drm*` no-handoff telemetry survived into the copied-back Android logs after stock restore

Interpretation: this strengthens Pink as an installed-mode fallback for risky display images, but it does not move D3. Continue to use Clear/macOS HID or another durable same-boot evidence path for actual DRM/KMS modeset diagnostics.

## Console Substrate

Current substrate: **stock-KMI vendor DRM/KMS, no fbcon/VT, full atomic KMS commit repeatably accepted on connector `62`/CRTC `166`/plane `88`, but active-CRTC plane-only updates fail with `EINVAL` and the accepted full commit triggers SDE command-mode framedone timeout instead of a stable visible display session**.

Stock config does not enable VT, framebuffer console, or DRM fbdev emulation. The fbcon/VT kernel config breaks the stock display-module KMI. D3 should therefore treat fbcon as parked unless a later ABI-preserving config is found.

The leading substrate is still `/dev/dri/card0`, but the next work is SDE constraint discovery before assuming a tiny terminal renderer can update the active plane directly.

## Next Probe

Use Clear/macOS for same-boot HID-controlled temporary runs. Build Nothing artifacts on Hetzner Builder 3 and copy them back to the attached-phone host for the run. Use silver/Linux only for attached-phone orchestration, stock-artifact inventory, or parallel non-persistent phone work, with strict serial pinning.

1. Keep fbcon/VT disabled and preserve the stock-compatible KMI.
2. Do not rerun connector-33/5120x2560, legacy `SETCRTC`, active-plane-only, or wide property dumps; the known active objects are connector `62`, CRTC `166`, primary plane `88`, and `1080x2400`, and `IN_FORMATS` already supports linear `XR24`/`AR24`.
3. Build the next Nothing artifact on Hetzner Builder 3, then run it from the attached Clear/macOS host with `ANDROID_SERIAL=00339362A001843` and `FASTBOOT_SERIAL=00339362A001843`.
4. Move from generic KMS to the named SDE command-mode framedone blocker: TE/vsync/frame-trigger state, DSI command-mode kickoff, panel low-power state, topology control, and private SDE connector/CRTC properties that Android/HWC normally sets before presenting.
5. Route the payload result summary over the live same-boot channel where possible, but do not depend on HID input reports after the full target commit; `-011`/`-012` showed HID can attach while no input reports return after commit.
6. Keep pmsg volume bounded enough that final result markers survive `logcat -L`; write larger property/blob dumps to a file only if the same-boot evidence path can retrieve them.
7. Re-attempt a terminal renderer only after a static proof is physically visible and survives long enough to support an input/evidence transition.

Updated Path B time budget: the KMS commit gate is now crossed in software and repeat-confirmed, but the command-mode framedone timeout blocks a stable visible proof. Spend the next display slot on the SDE/DSI framedone path; defer the minimal text loop until a static proof is visible.

## Linux Host ACM Permissions

The build host has shown two ACM failure modes. In the earlier silver/Linux no-handoff run, the host enumerated the stage0 ACM gadget but did not allow user `ccheever` to open it. In the later child-lite KMS run, phone-side pmsg reported successful ACM bind and tty write, but the host never created `/dev/ttyACM*`; host kernel logs showed repeated USB descriptor/enumeration errors before stock Android re-enumerated.

The 2026-04-29 visibility-only run changed the operational state: `/dev/ttyACM0` enumerated as `Expose Stage0 Console`, opened successfully as user `ccheever`, and delivered live status text. Treat ACM permissions as fixed for the current Linux host session, but keep the rule installer documented for rebuilding the host or moving phones.

Preferred one-time root fix:

```sh
sudo scripts/setup-expose-stage0-linux-usb-permissions.sh --install
```

Equivalent direct rule install:

```sh
printf '%s\n' 'SUBSYSTEM=="tty", KERNEL=="ttyACM[0-9]*", ENV{ID_VENDOR_ID}=="1d6b", ENV{ID_MODEL_ID}=="0104", ENV{ID_SERIAL_SHORT}=="expose-stage0-clear", GROUP="plugdev", MODE="0660", TAG+="uaccess", ENV{ID_MM_DEVICE_IGNORE}="1"' | sudo tee /etc/udev/rules.d/60-expose-stage0-acm.rules
sudo udevadm control --reload-rules
sudo udevadm trigger --subsystem-match=tty
```

Fallback generic fix:

```sh
sudo usermod -aG dialout ccheever
```

The group change requires a new login session before it affects `ssh` shells.

## Serial Discipline

The Linux build machine also has Pixel serial `58160DLCQ001ZL` attached. Every silver command must pin:

```text
ANDROID_SERIAL=00339362A000940
FASTBOOT_SERIAL=00339362A000940
adb -s 00339362A000940 ...
fastboot -s 00339362A000940 ...
```
