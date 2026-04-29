# Nothing Phone (4a) Pro Display Path Decision

Status: Draft
Date: 2026-04-29
Related: LLP 0120, LLP 0122, LLP 0114

## Decision

Current classification: **Path B confirmed for driver bring-up; DRM/KMS node viable; raw KMS display-up not yet viable; Path A/fbcon not viable yet**.

The stock artifacts strongly point to a vendor-module display path. The normal boot module list omits the main Qualcomm DRM/display helpers, while the recovery module list carries the display, panel notifier, touch, and DRM stack. A source-built in-tree MSM DRM + fbcon/VT candidate kernel built successfully, but the silver non-persistent probe returned to stock Android without the expected candidate kernel marker in `/proc/version`.

The 2026-04-29 silver/Linux D1b handoff probes split the remaining display question in two. With the stock-compatible kernel config, the 170-module display closure loads completely and reaches Qualcomm MSM DRM / SDE / DSI initialization. With fbcon/VT/DRM fbdev enabled, stock display modules fail KMI symbol-version checks. The follow-up Clear/macOS and silver/Linux no-handoff probes then proved that explicitly loading `msm_drm.ko` and dependencies exposes `/dev/dri/card0` before stock Android. Do not spend the next attempt on fbcon.

The first D3 DRM smoke renderer opened `/dev/dri/card0`, selected the 5120x2560 mode, allocated and mapped a dumb XRGB8888 buffer, and drew the proof pattern, but did not reach display-up: legacy `DRM_IOCTL_MODE_SETCRTC` returned `EINVAL`, and the atomic fallback returned `EINVAL` at commit. The next D3-facing work should instrument the exact KMS object/property state or use an MSM/DRM-client helper path; do not repeat the same uninstrumented raw modeset.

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

## Console Substrate

Current substrate: **stock-KMI vendor DRM/KMS, no fbcon/VT, raw KMS modeset still failing `EINVAL`**.

Stock config does not enable VT, framebuffer console, or DRM fbdev emulation. The fbcon/VT kernel config breaks the stock display-module KMI. D3 should therefore treat fbcon as parked unless a later ABI-preserving config is found.

The leading substrate is a small Expose terminal renderer over `/dev/dri/card0`.

## Next Probe

Use Clear/macOS for same-boot HID-controlled temporary runs. Use silver/Linux for build-machine-only inventory or parallel non-persistent work, with strict serial pinning.

1. Keep fbcon/VT disabled and preserve the stock-compatible KMI.
2. Do not rerun the uninstrumented raw modeset; both legacy and atomic commits failed with `EINVAL`.
3. Add pmsg/HID reporting for connector, encoder, CRTC, plane, property IDs, framebuffer format, and the exact atomic request.
4. Try the smallest MSM/DRM-client helper or driver-preferred path before considering any ABI-changing console config.
5. Fix Linux host ACM permissions so `/dev/ttyACM0` can be read live; until then, pmsg remains the authoritative silver/Linux result channel.

Updated Path B time budget: one focused KMS-property/MSM-helper follow-up. If that still cannot produce a drawable surface, park Nothing display until a specific DRM/userspace/sysfs trigger is identified.

## Linux Host ACM Permissions

The build host currently enumerates the stage0 ACM gadget but does not allow user `ccheever` to open it. The user is in `plugdev`, not `dialout`, and `sudo -n true` requires interactive authentication, so this could not be fixed non-interactively during the 2026-04-29 run.

Preferred one-time root fix:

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
