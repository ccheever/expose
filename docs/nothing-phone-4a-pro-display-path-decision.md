# Nothing Phone (4a) Pro Display Path Decision

Status: Draft
Date: 2026-04-29
Related: LLP 0120, LLP 0122, LLP 0114

## Decision

Current classification: **Path B confirmed; DRM/KMS atomic commit viable and repeat-confirmed; fbcon/VT not viable yet; physical proof and terminal loop still pending**.

The stock artifacts strongly point to a vendor-module display path. The normal boot module list omits the main Qualcomm DRM/display helpers, while the recovery module list carries the display, panel notifier, touch, and DRM stack. A source-built in-tree MSM DRM + fbcon/VT candidate kernel built successfully, but the silver non-persistent probe returned to stock Android without the expected candidate kernel marker in `/proc/version`.

The 2026-04-29 silver/Linux D1b handoff probes split the remaining display question in two. With the stock-compatible kernel config, the 170-module display closure loads completely and reaches Qualcomm MSM DRM / SDE / DSI initialization. With fbcon/VT/DRM fbdev enabled, stock display modules fail KMI symbol-version checks. The follow-up Clear/macOS and silver/Linux no-handoff probes then proved that explicitly loading `msm_drm.ko` and dependencies exposes `/dev/dri/card0` before stock Android. Do not spend the next attempt on fbcon.

The first D3 DRM smoke renderer opened `/dev/dri/card0`, selected connector `33` at `5120x2560`, allocated and mapped a dumb XRGB8888 buffer, and drew the proof pattern, but both legacy `DRM_IOCTL_MODE_SETCRTC` and a direct atomic fallback returned `EINVAL`. The 2026-04-29 silver/Linux diagnostic pass found the driver-current tuple instead: connector `62`, encoder `61`, CRTC `166`, primary plane `88`, mode `1080x2400x144vid_cmd`, and `XR24`. Atomic `TEST_ONLY | ALLOW_MODESET` passed there, and the real nonblocking atomic commit returned `ret=0`; a follow-up bounded child-commit run repeated that result with a 45 second framebuffer hold. The next D3-facing work is physical visual confirmation plus a bounded terminal renderer on that tuple, not another connector-33/raw-legacy modeset.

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

Current substrate: **stock-KMI vendor DRM/KMS, no fbcon/VT, full atomic KMS commit repeatably viable on connector `62`/CRTC `166`/plane `88`**.

Stock config does not enable VT, framebuffer console, or DRM fbdev emulation. The fbcon/VT kernel config breaks the stock display-module KMI. D3 should therefore treat fbcon as parked unless a later ABI-preserving config is found.

The leading substrate is a small Expose terminal renderer over `/dev/dri/card0`.

## Next Probe

Use Clear/macOS for same-boot HID-controlled temporary runs. Use silver/Linux for build-machine-only inventory or parallel non-persistent work, with strict serial pinning.

1. Keep fbcon/VT disabled and preserve the stock-compatible KMI.
2. Do not rerun connector-33/5120x2560 or legacy `SETCRTC`; use connector `62`, CRTC `166`, primary plane `88`, `XR24`, `1080x2400`.
3. Keep pmsg volume bounded enough that final result markers survive `logcat -L`; avoid full property dumps after the candidate tuple is known.
4. Turn the static proof into a bounded terminal renderer, then capture physical visual confirmation.
5. Fix Linux host ACM permissions so `/dev/ttyACM0` can be read live; until then, pmsg remains the authoritative silver/Linux result channel.

Updated Path B time budget: the KMS commit gate is now crossed in software and repeat-confirmed. Spend the next display slot on visual confirmation and a minimal text loop; only consider MSM-helper/private-property work if the committed framebuffer is not physically visible.

## Linux Host ACM Permissions

The build host has shown two ACM failure modes. In the earlier silver/Linux no-handoff run, the host enumerated the stage0 ACM gadget but did not allow user `ccheever` to open it. In the later child-lite KMS run, phone-side pmsg reported successful ACM bind and tty write, but the host never created `/dev/ttyACM*`; host kernel logs showed repeated USB descriptor/enumeration errors before stock Android re-enumerated. The user is in `plugdev`, not `dialout`, and `sudo -n true` requires interactive authentication, so udev/group fixes could not be installed non-interactively during the 2026-04-29 runs.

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
