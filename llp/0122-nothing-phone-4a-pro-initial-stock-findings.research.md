# LLP 0122: Nothing Phone (4a) Pro Initial Stock Findings

**Type:** Research
**Status:** Active
**Systems:** Hardware, Boot, Display, Touch, Connectivity
**Author:** OpenAI Codex
**Date:** 2026-04-10
**Revised:** 2026-04-29
**Related:** LLP 0002, LLP 0058, LLP 0066, LLP 0091, LLP 0106, LLP 0107, docs/phase0-getting-started.md

## Summary

This document records the first live findings from a stock **Nothing Phone (4a) Pro** attached over USB and queried through `adb` and `fastboot` on **2026-04-10**. The goal is to ground the Phase 0 bring-up plan in actual device facts rather than assumptions copied forward from older Qualcomm phone workflows.

The most important result is operational, not architectural: **stock Android exposes enough data to identify the hardware stack, but not enough to extract the needed firmware blobs or boot images over unrooted `adb`.** On this device, firmware extraction needs either:

- an unpacked stock OTA / factory image, or
- a rooted shell / alternate boot environment

The helper scripts in `scripts/` were updated accordingly.

## Capture Artifacts

The current capture flow writes timestamped bundles under:

```text
$HOME/expose-build/firmware/nothing-4a-pro/stock-state/
$HOME/expose-build/firmware/nothing-4a-pro/bootloader-state/
```

Use:

- `./scripts/collect-nothing-phone-device-info.sh`
- `./scripts/capture-nothing-phone-bootloader-state.sh`
- `./scripts/collect-nothing-phone-probe-evidence.sh`
- `./scripts/build-nothing-phone-boot-probe-image.sh`
- `./scripts/run-nothing-phone-boot-probe.sh`
- `./scripts/extract-nothing-phone-firmware.sh`
- `./scripts/run-nothing-phone-stock-boot-control-probe.sh`

These are the canonical Phase 0 capture and low-risk transient probe tools for this device.

## Observed Device Identity

The stock system reports:

- Product codename: `FroggerPro`
- Retail model: `A069P`
- Hardware family: `qcom`
- Board platform: `sun`
- SoC model: `SM7750`
- GPU stack: `ro.hardware.egl=adreno`, `ro.hardware.vulkan=adreno`
- Build fingerprint: `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
- Kernel: `6.6.92-android15-8-g3637f4904cf5-ab13944661-4k`
- Bootloader: `00324-PAKALA-1`

## Bootloader and Partition Facts

Fastboot inspection confirmed:

- Bootloader state: `unlocked: yes`
- Active slot: `a`
- Slot count: `2`
- `boot_a`, `init_boot_a`, `vendor_boot_a`, `dtbo_a`, and `super` all exist
- Partition sizes observed:
  - `boot_a`: `0x6000000`
  - `vendor_boot_a`: `0x6000000`
  - `dtbo_a`: `0x3200000`
  - `init_boot_a`: `0x800000`
  - `super`: `0x240000000`

This aligns with LLP 0066's assumption that Expose must speak Android boot image formats rather than invent its own boot container on this hardware.

## Display Findings

Android display services and kernel log snippets reveal the following:

- Resolution: `1260 x 2800`
- Density: `480` (`~450 dpi`)
- Supported refresh rates: `30 / 60 / 90 / 120 / 144 Hz`
- Panel type property: `Flexible_AMOLED`
- Active stock mode during capture: `120 Hz`
- HDR types reported: `[2, 3, 4]`
- Max luminance reported by Android: `1600 nits`

The stock kernel logs identify the panel more specifically:

- Panel node / label: `qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe`
- Bound display panel string: `qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe`

This is the strongest current lead for the mainline DT and DRM bring-up path.

## Touch and Biometrics Findings

The stock input inventory and kernel logs identify the touch stack clearly:

- Input device name: `fts_ts`
- Transport: SPI (`/devices/platform/.../spi8/spi8.0/input/input4`)
- Driver banner: `FocalTech V4.2 20240407`
- Touch chip ID: `0x5672`
- Max touches: `10`
- Coordinate range: `1260 x 2800`
- IRQ GPIO: `525`
- Reset GPIO: `528`

This means the Phase 0 checklist should prefer a **FocalTech SPI** touchscreen path first, not Goodix or generic I2C touch assumptions.

Fingerprint is separate from touch:

- Fingerprint driver in logs: `goodix_fp`
- Fingerprint driver version: `V1.2.11`
- Under-display fingerprint support properties are present (`ro.vendor.sensor.udlight_sensor_support=true`)

Inference: touch and fingerprint are split across different vendors. The touch panel is FocalTech; the fingerprint path is Goodix-backed UDFPS.

## GPU, Display, and Interconnect Direction

The logs confirm a Qualcomm display and GPU stack consistent with the planned mainline approach:

- `adreno-gen7-gmu` appears during boot
- Qualcomm SDE / MSM DRM stack initializes successfully on stock
- DSI PHY and DSI controller probes succeed
- Display binds through Qualcomm MDSS / SDE components

Implication: LLP 0002's expectation that the Nothing Phone is the least risky mainline graphics target still looks correct. `CONFIG_ARCH_QCOM` + `CONFIG_DRM_MSM` remains the right first kernel direction.

## Wireless and Modem Findings

Observed stock behavior:

- Bluetooth kernel modules: `bluetooth.ko`, `btqca.ko`
- Bluetooth firmware mount: `/vendor/bt_firmware`
- Modem firmware mount: `/vendor/firmware_mnt`
- Radio userspace points at Qualcomm QMI (`libril-qc-hal-qmi.so`)
- CNSS / QMI services start during boot

Wi-Fi identification is not fully settled yet:

- Stock logs mention `qca_cld3_wcn7750`
- That path reports unsupported by the platform driver
- Stock then loads `qca_cld3_qca6750`

Inference: the effective WLAN path is Qualcomm CNSS + `qca_cld3`, but the exact mainline-facing chip/driver mapping still needs confirmation from the stock images or deeper DT inspection.

## Stock Access Constraints

### What worked

- `adb shell getprop`
- `adb shell dumpsys display`
- `adb shell dumpsys SurfaceFlinger`
- `adb shell getevent -lp`
- `adb shell service list`
- `adb logcat -d`
- `fastboot getvar all`

### What did not work on the stock user build

- Reading `/vendor/firmware*`
- Reading `/vendor/dsp`
- Reading boot partitions over `adb`
- Reading `/proc/device-tree/model` and `/proc/device-tree/compatible`
- Pulling `/proc/device-tree/` as a directory
- `fastboot fetch`

This invalidates the old assumption that the stock firmware blobs can simply be pulled over `adb` before unlock.

## Stock Bootargs Clues

One useful clue did leak through the stock logs even though `/proc/cmdline` itself was permission-gated. A hardware-adjacent service logged the active boot arguments, including:

- `console=ttynull`
- `qcom_geni_serial.con_enabled=0`
- `ignore_loglevel`
- `printk.devkmsg=on`
- `rootwait ro init=/init`
- `msm_drm.dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe`

Practical implication: a naive Phase 0 boot image that assumes a live serial console on `ttyMSM0` is likely to be blind on this device, even if the kernel is actually running. The panel selector also appears in boot metadata, which reinforces the idea that current experiments are leaning on stock `vendor_boot` / bootconfig behavior rather than on a complete upstream device tree.

## Stock Boot Bundle Findings

An unpacked `FroggerPro_B4.1-260323-1635` stock image bundle from the Nothing archive provides a much clearer picture of the boot layout:

- `boot.img` is header-v4 and contains the kernel only; its ramdisk is empty
- `init_boot.img` is header-v4 and contains the generic ramdisk only; its kernel payload is empty
- `vendor_boot.img` is header-v4 and contains:
  - vendor ramdisk: about `8.6 MiB`
  - DTB payload: about `8.0 MiB`
  - vendor cmdline including `video=vfb:640x400,bpp=32,memsize=3072000`, `console=ttynull`, `qcom_geni_serial.con_enabled=0`, `ignore_loglevel`, and `bootconfig`
- `vendor_boot` strings confirm `qcom,sun` and Qualcomm/Adreno display bindings in the shipped board description
- the first-stage fstab explicitly mounts `/boot`, `/init_boot`, `/vendor_boot`, and `/dtbo`, which matches the split-partition GKI layout already implied by fastboot

Practical implication: on this device, boot experiments need to treat `boot.img` and `init_boot.img` as separate control points. Replacing `boot.img` alone changes the kernel and boot cmdline, but not necessarily the generic ramdisk that executes `/init`.

## Practical Implications For Phase 0

1. **Do not rely on direct `adb pull` for firmware extraction on this device.**
2. **Acquire an official stock OTA / factory image early.** It is now a hard prerequisite for firmware blob capture unless root is available.
3. **Prioritize the following kernel paths first:**
   - Qualcomm ARM64 platform support
   - Qualcomm MSM / SDE DRM
   - Qualcomm modem / QMI / QRTR plumbing
   - FocalTech SPI touchscreen analysis, with the expectation that this may require new driver work rather than a simple Kconfig enable
   - Qualcomm Bluetooth (`btqca`) and WLAN path investigation
4. **Expect USB debugging trust to reset after bootloader round-trips.** The post-reboot authorization prompt is part of the normal workflow and should be called out in the guide.

## Upstream Kernel Reality Check

An April 11, 2026 check against the build machine's current upstream Linux tree found:

- `arch/arm64/configs/` includes `defconfig`, but not `qcom_defconfig`
- `arch/arm64/boot/dts/qcom/` includes newer Qualcomm SoCs such as `sm8750`
- no `sm7750`, `FroggerPro`, `A069P`, or `qcom,sun` device tree support is present yet
- no obvious upstream FocalTech SPI touchscreen driver matching the stock `fts_ts` stack is present in this tree

Practical implication: the current Phase 0 path cannot honestly assume "compile the Nothing Phone DT from upstream and boot it." The temporary bring-up experiment is narrower:

- build a generic ARM64 kernel with the right Qualcomm subsystems enabled
- assemble a GKI-style `boot.img` carrying only kernel + ramdisk
- leave the stock `vendor_boot` / `dtbo` partitions in place and test whether that is enough to reach early kernel execution

That is a useful probe, but it is not the same thing as full upstream device support.

## Stock Kernel Config Clues

The extracted stock kernel config adds two important constraints:

- `CONFIG_VT`, `CONFIG_FB`, and `CONFIG_DRM_FBDEV_EMULATION` are not set
- `CONFIG_PSTORE`, `CONFIG_PSTORE_CONSOLE`, and `CONFIG_PSTORE_RAM` are set
- `CONFIG_USB_CONFIGFS` and `CONFIG_USB_F_FS` are set
- `CONFIG_BLK_DEV_INITRD`, `CONFIG_RD_GZIP`, and `CONFIG_RD_LZ4` are set

Practical implication:

- do not expect a text console on the phone panel from the stock kernel path
- prefer `kmsg` / `pstore` breadcrumbs or Android-side log capture for observability
- a custom initramfs is structurally viable, but the right partition to carry it is likely `init_boot`, not `boot`

## D1a Display Module Inventory Snapshot

The LLP 0120 D1a silver/Linux inventory on 2026-04-29 extends the initial display findings with module-location and dependency-chain evidence. The bundle is:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/display-module-inventory/20260429T042448Z-d1a-silver-stock-artifact-inventory/
```

Key facts:

- stock artifact set: `FroggerPro_B4.1-260323-1635`
- silver serial: `00339362A000940`
- normal `modules.load`: 121 entries
- recovery `modules.load.recovery`: 347 entries
- display/touch/GPU extra request list: 15 modules
- expanded display dependency closure with the base normal load list: 170 modules
- normal `modules.load` includes `gpucc-sun.ko` and `dispcc-sun.ko`, but not `msm_drm.ko` or `drm_display_helper.ko`
- recovery `modules.load.recovery` includes `drm_dp_aux_bus.ko`, `drm_display_helper.ko`, `panel_event_notifier.ko`, `touchpanel_event_notify.ko`, `nt_display_notifier.ko`, `msm_drm.ko`, `msm_ext_display.ko`, `msm-mmrm.ko`, `spi-msm-geni.ko`, `q2spi-geni.ko`, and `goodix_fp.ko`
- `dtbo.img` strings still identify `qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe`, FocalTech-compatible touch strings, Goodix fingerprint strings, and the FroggerPro AMOLED power supply
- `vendor_boot` DTB strings include `qcom,sde-kms`, DSI controller/PHY paths, and display reserved-memory regions

The immediate D1 implication is that a bare normal boot module list is unlikely to bring up display by itself. The first credible Path B load-order candidate is the 170-module closure generated in the inventory bundle, not ad hoc `insmod` attempts.

## D1b Display Module Closure Probe Snapshot

Two silver/Linux non-persistent handoff probes on 2026-04-29 tested that 170-module closure on real hardware.

First, the fbcon/VT/DRM-fbdev candidate used:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-vendor-display-closure-handoff-001-silver/
```

It reached the expected source kernel marker, but only loaded 166 of 170 modules. The failed modules were:

- `drm_display_helper.ko`
- `msm_drm.ko`
- `qti_amoled_ecm.ko`
- `goodix_fp.ko`

The failure mode was KMI/symbol incompatibility after enabling the console-facing config: `devm_backlight_device_register`, DRM DP helpers, backlight helpers, `drm_panel_*`, `of_drm_find_panel`, and `drm_helper_mode_fill_fb_struct` either had missing symbols or version disagreements.

Second, the stock-KMI control used:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-vendor-display-closure-stockkmi-handoff-001-silver/
```

That probe reached the expected source kernel marker, loaded all 170 modules, and logged MSM DRM / SDE / DSI initialization, including DSI PHY/controller probe success, display component binding, and `msm_drm 1.4.0` initialization on minor 0. The immediate stage0 inventory still saw only `/sys/class/drm/version` and no `/sys/class/graphics`, which is expected for the stock-KMI config because VT/fbcon/fbdev are disabled.

Practical implication:

- Path B module order is now proven for the stock-compatible KMI.
- Enabling fbcon/VT/DRM fbdev before loading the stock display modules is not currently ABI-compatible.
- The next display experiment should keep stock KMI, wait until the asynchronous DRM bind completes, capture `/dev/dri` and `/sys/class/drm` in no-handoff mode, and prefer a tiny DRM renderer over fbcon unless an ABI-preserving console config is found.

A follow-up silver/Linux no-handoff status probe used:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-display-prekeyboard-acm-001-silver/
```

The boot image (`sha256=e8875de3729313556106ade0714683b5dc654833bdfaefd80eb3698947f303e9`) embedded the 170-module display closure plus USB ACM/status dependencies for 178 module requests. Post-Android pmsg evidence in:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T051252Z/
```

showed source stage0 marker `kleaf@expose-d1b-prekbd-acm-001` and pre-keyboard status `drm=11`, `graphics=-1`, `fb0=0/0`, `tty0=0/0`, `tty1=0/0`, with `/dev/dri/card0` present and DRM samples including `card0-sde-crtc-2` and `renderD128`. The build host also saw the ACM gadget as `/dev/ttyACM0`, but local permissions blocked opening the node. The display conclusion is still positive: stock-KMI no-handoff reaches a DRM/KMS device; the console conclusion remains negative for fbdev/VT.

## D3 DRM/KMS Renderer Snapshot

Follow-up silver/Linux no-handoff probes on 2026-04-29 ran a tiny DRM/KMS renderer from the stage0 payload.

The first artifact was:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-smoke-acm-001-silver/
```

Its boot image SHA-256 was `250b0b99a4d198e0b061da7f11539214cfe8896f7949a6d088ec472051d43070`. The post-Android pmsg bundle:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T053453Z/
```

recorded `payload_drm_smoke_begin`, then `payload_drm_smoke_done result=failed step=setcrtc errno=22 mode=5120x2560`. This proves the renderer reached the DRM card, selected a mode, and got as far as the legacy modeset ioctl before failing.

The second artifact added an atomic KMS fallback:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-drm-smoke-atomic-acm-001-silver/
```

Its boot image SHA-256 was `06e8ed7752b095d3a00cdca436120836fc9e28f6cd2c497578ecb5ab422c546f`. The post-Android pmsg bundle:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T054535Z/
```

recorded `payload_drm_smoke_legacy_failed errno=22 mode=5120x2560`, then `payload_drm_smoke_done result=failed step=atomic method=none errno=22 mode=5120x2560`.

Those two runs returned silver to stock Android on slot `_a` with verified boot `orange` and `sys_boot_completed=1`. The host-side ACM gadget enumerated each time as `Expose Stage0 Console`, but `/dev/ttyACM0` remained unreadable by the current Linux user.

The diagnostic/driver-preferred artifact then changed the variables that mattered:

```text
/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-stockkmi-kms-target-nonblock-001-silver/
```

Its boot image SHA-256 was `3ca9519a31ff70909bcda998088db48973009e65cf4b877f3afe022d89b551de`. The manual run directory and post-Android pmsg bundle were:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T063625Z-d1b-stockkmi-kms-target-nonblock-001-silver-manual/
/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T064014Z/
```

The improved scan found DRM resources `connectors=3`, `encoders=3`, `crtcs=4`, active CRTC `166` at `1080x2400`, and primary plane `88`. Plane-only updates on the active CRTC failed with `EINVAL`, but the full atomic path selected connector `62`, encoder `61`, CRTC `166`, plane `88`, mode `1080x2400x144vid_cmd`, and `XR24`. The submitted atomic properties included connector `CRTC_ID=20`, CRTC `MODE_ID=23`, CRTC `ACTIVE=22`, plane `FB_ID=17`, plane `CRTC_ID=20`, source properties `9/10/11/12`, and CRTC box properties `13/14/15/16`. Atomic `TEST_ONLY` succeeded, then the real nonblocking commit returned:

```text
payload_drm_atomic_result req=3 test=0 nb=1 ret=0 errno=0
```

Silver again returned to stock Android on slot `_a` with verified boot `orange` and `sys_boot_completed=1`.

Practical implication: the renderer can enumerate DRM/KMS, allocate/map/draw a dumb buffer, and now complete a real atomic KMS commit when it uses the driver-current connector `62` path. D3 is still not complete until physical pixels or an equivalent on-screen text proof are captured, but the software modeset gate is no longer the blocker.

## First Temporary Boot Probe

On April 11, 2026, a first `fastboot boot` probe was attempted with:

- an upstream ARM64 kernel
- a static BusyBox initramfs
- a header-v4 Android `boot.img` containing only kernel + ramdisk

Result:

- `fastboot boot` succeeded from the bootloader's perspective
- the phone showed the Nothing splash / "Powered by Android" screen
- the device disappeared from both `adb` and `fastboot` afterward
- no USB serial interface appeared on the host

Inference: the bootloader accepted the image and jumped into it, but the probe remained effectively blind after handoff. The most likely explanations are:

- early kernel or initramfs failure before userspace became externally visible, or
- a running kernel/userspace path with no usable console because stock bootargs disable the Qualcomm serial console and the first probe did not yet force built-in on-screen DRM console support

That outcome is still progress. It narrows the failure from "bootloader rejects the image" to "post-handoff visibility and bring-up are incomplete."

## Second Temporary Boot Probe

On April 11, 2026, a second probe reused the stock Nothing kernel from the extracted boot bundle, paired it with a custom Phase 0 ramdisk, and booted it with `fastboot boot`.

Result:

- `fastboot boot` again succeeded
- the phone returned all the way to stock Android instead of hanging at the splash screen
- Android logcat showed that the custom boot-image cmdline was appended and active, including:
  - `rdinit=/init`
  - `init=/init`
  - `qcom_geni_serial.con_enabled=1`
  - `panic=30`
- the custom ramdisk's `EXPOSE:` breadcrumbs did not appear, and Android reported no panic-derived `console-ramoops-0` file afterward

Inference: on this device, a transient custom `boot.img` can influence the kernel and cmdline, but it does **not** appear to replace the generic ramdisk path that ultimately runs early userspace. That strongly suggests that future initramfs probes should target `init_boot.img`, while `boot.img` remains useful for temporary kernel and cmdline experiments.

## Third Temporary Boot Probe

On April 11, 2026, a third probe combined:

- a flashed `init_boot` overlay built on top of the stock generic ramdisk
- a temporary stock-kernel `boot.img` whose cmdline changed `init=` and `rdinit=` to `/first_stage_init`
- a handoff from `/first_stage_init` back to the stock Android `/init`

Result:

- the phone booted all the way back to Android successfully
- Android logcat captured kernel lines showing:
  - `rdinit=/first_stage_init init=/first_stage_init`
  - `Run /first_stage_init as init process`
- `sys.boot_completed=1` afterward, which means the handoff back to stock Android init completed cleanly

Inference: Expose now has a working early-userspace hook on this device without needing a fully custom kernel or a full partition flash set. The next bring-up step is no longer "can we intercept early init at all?" It is "what is the highest-value instrumentation or control to add inside that first-stage hook before handing off to stock Android?"

## `init_boot` Flash Failure Mode

On April 12, 2026, a later `init_boot` probe changed from a temporary cmdline handoff to a wrapper-style replacement of the stock generic ramdisk's `/init`, then flashed that image to the active slot's `init_boot`.

Result:

- the phone stopped reaching Android
- it cycled between the unlocked-warning page, the Nothing splash screen, and the bootloader
- after additional attempts it dropped to a black-screen state and only reappeared on the Linux host as Qualcomm `05c6:9008` EDL / QDL mode
- a raw Sahara reset packet was accepted, but the device returned immediately to `9008`
- the closest public Nothing firehose loader in the current `bkerler/edl` loader set was rejected during upload with Sahara error `0x29`

Inference: flashing `init_boot` on this device is **not** a routine probe step. A malformed generic-ramdisk wrapper can remove every easy recovery path except EDL, and EDL recovery is gated on an exact model-matched signed firehose / Nothing flash package for `FroggerPro`.

Practical implication:

- keep `fastboot boot` as the default Phase 0 experiment mechanism
- do not treat `fastboot flash init_boot_*` as safe unless an exact `FroggerPro` EDL rescue path has already been obtained and tested
- if the phone falls to a black screen, `Volume Up + Volume Down` while attaching USB can still force host-visible `9008`, but that is only useful if the matching EDL package exists

## Pink `init_boot_a` Offline Readback Comparison

On April 15, 2026, the next safe step was to compare the pink unit's captured
`init_boot_a` readback against the staged stock `init_boot` image and the
historical local wrapper probe image, entirely offline and without moving any
device.

Artifacts:

- comparison script:
  `./scripts/analyze-nothing-phone-init-boot-readback.sh`
- comparison summary:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/init-boot-readback-analysis/20260415T080101Z/summary.txt`

Method:

- unpack the pink readback:
  `roms-etc/NothingPhoneUnbrickFiles/ReadBackFiles-pink-20260413/ReadBack_COM3_0x43cb8c00_init_boot_a_init_boot.img`
- unpack the staged stock image:
  `/Users/ccheever/expose-build/images/init_boot-stock-FroggerPro_B4.1-260323-1635.img`
- unpack the historical local wrapper image:
  `/Users/ccheever/expose-build/images/init_boot-expose-probe.img`
- compare:
  - boot-image header facts
  - ramdisk SHA-256
  - archive member sets
  - key file hashes for `/init`, `init.expose-stock`, `build.prop`, `snapuserd.rc`, `snapuserd_ramdisk`, and BusyBox
  - AVB-footer shape at the end of the full image

Observed result:

- the pink readback and the local wrapper probe both unpack as:
  - header version `4`
  - empty kernel
  - ramdisk size `4708685`
- the pink readback ramdisk SHA-256 is exactly the same as the local wrapper probe ramdisk SHA-256:
  `390db77a280130136ce5693678b19c2ed922abfc488c0e31e51a746340993918`
- the pink readback archive listing matches the local wrapper probe archive listing exactly
- the pink readback image begins with the local wrapper probe image byte-for-byte, then continues as zero padding out to the 8 MiB partition size with the same `AVBf` footer shape as staged stock
- the pink wrapper `/init` hash matches the local wrapper probe `/init` hash exactly:
  `de79ffa4c3c2f10c8ce4666a16c78752829a9b977897b96329e7495eb016ec00`
- the pink `init.expose-stock` hash matches the staged stock `/init` hash exactly:
  `4c7d5cd1dc0b3846a398a06672925fccec26e2015372fb4f190563600777493b`
- the pink `build.prop`, `snapuserd.rc`, and `snapuserd_ramdisk` all still match staged stock exactly
- compared with stock, the pink image adds:
  - `bin/busybox`
  - BusyBox symlinked helper commands under `bin/`
  - `init.expose-stock`
- compared with stock, the pink image omits:
  - `dev/null`
  - `dev/console`
  - `dev/urandom`
- the recovered wrapper `/init` contains a literal Linux host boot cmdline string rather than the runtime shell substitution `$(cat /proc/cmdline)`

Inference:

- the pink unit's flashed `init_boot_a` was not merely "some wrapper-style image"; it matches the historical local `init_boot-expose-probe.img` payload exactly
- the destructive delta was narrow:
  - stock `/init` moved to `init.expose-stock`
  - wrapper `/init` plus BusyBox payload added
  - stock `build.prop` and `snapuserd*` content preserved
  - stock special files under `dev/` lost from the archive
- the literal host cmdline in the recovered wrapper reveals a real builder bug in the historical template generation, not just a runtime logging quirk

Practical implication:

- the project now has exact artifact-level evidence for what was flashed into the pink unit's `init_boot_a`
- future recovery planning can treat the failure as a concrete generic-ramdisk-wrapper replacement with preserved stock footer shape, not as unexplained broad corruption of unrelated boot-chain content
- the current repo should no longer generate wrapper-mode `init_boot` probes with host-expanded shell substitutions

## Silver Unit Stock `boot.img` Control Probe

On April 14, 2026, the silver `FroggerPro` unit (LLP 0107 Unit 2) took the first post-incident control probe under LLP 0123's transient-only rules.

Inputs and artifacts:

- transient command path: `./scripts/run-nothing-phone-stock-boot-control-probe.sh`
- input image: `/home/ccheever/expose-build/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/image-boot/boot.img`
- pre-probe bootloader bundle:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260414T055136Z-pre-stock-boot-control-fastboot/`
- post-probe Android evidence bundle:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260414T055231Z-stock-boot-control/`
- post-probe bootloader bundle:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260414T055233Z-post-stock-boot-control-fastboot/`

Important limitation:

- the transient image came from staged stock bundle `FroggerPro_B4.1-260323-1635`
- the running silver-unit build remained `FroggerPro_B4.1-260128-1407`
- this was therefore a same-device adjacent-build control image, not an exact-build match

Result:

- `fastboot boot` accepted the stock image and transferred about `96 MiB`
- the phone returned to Android and was visible again over `adb`
- the post-probe Android evidence still reported:
  - product `FroggerPro`
  - model `A069P`
  - build fingerprint `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
  - bootloader `00324-PAKALA-1`
  - slot suffix `_a`
  - device state `unlocked`
- the post-probe bootloader bundle again reported `unlocked=yes`, `current_slot=a`, and `slot_count=2`
- no persistent partition write was performed

One tooling lesson also fell out of this run: the first version of the probe runner briefly misclassified the outcome as a fastboot return because the phone remained host-visible in fastboot during the normal post-`fastboot boot` handoff window. The runner was then corrected to require an observed fastboot exit before treating later fastboot visibility as the final result.

Inference:

- a transient `fastboot boot` of a same-device stock `boot.img` is compatible with a clean return to Android on the silver unit
- `boot.img` remains the right low-risk control point for future kernel / cmdline probes
- an adjacent-build stock `boot.img` may be good enough for a transient control test, but this is still **not** evidence that it is safe as a persistent flash target or as an exact stock-restore substitute

## Silver Unit Footer-Aware Repack Control

After the stock-image control succeeded, the next question was whether the project could rebuild a Nothing `boot.img` while preserving enough stock footer metadata to keep the transient path honest.

Artifacts:

- repack-control builder summary:
  `/home/ccheever/expose-build/images/nothing-phone-boot-repack-control-20260414T060458Z-work/summary.txt`
- repack-control image:
  `/home/ccheever/expose-build/images/nothing-phone-boot-repack-control-20260414T060458Z.img`
- probe runner bundle:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260414T060511Z-nothing-repack-control-20260414T060458Z/`
- post-probe Android evidence bundle:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260414T060546Z-nothing-repack-control-20260414T060458Z/`
- post-probe bootloader bundle:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260414T060547Z-post-nothing-repack-control-20260414T060458Z-fastboot/`

Construction details:

- source image: staged same-device stock `FroggerPro_B4.1-260323-1635` `boot.img`
- reconstruction method:
  - `unpack_bootimg --format=mkbootimg`
  - `mkbootimg`
  - `avbtool add_hash_footer --algorithm NONE` with the stock partition size, rollback index, salt, and `com.android.build.boot.*` properties preserved
- embedded `boot.img` cmdline: empty, matching the staged stock image
- persistent partition writes: none

Observed result:

- the footer-aware exact repack booted transiently and returned directly to Android
- the silver unit remained on build fingerprint `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
- the bootloader-visible post-probe state remained `unlocked=yes`, `current_slot=a`, `slot_count=2`

Interpretation:

- unlike the earlier ad hoc `mkbootimg` experiments, the repo now has a stock-metadata-preserving Nothing `boot.img` repack path that is proven on real hardware
- that repack control is the right baseline for later cmdline-only Nothing probes

## Silver Unit Footer-Aware Cmdline Breadcrumb Success

With the exact repack control proven, the next transient probe changed only the rebuilt `boot.img` cmdline by adding a unique marker.

Artifacts:

- cmdline-probe builder summary:
  `/home/ccheever/expose-build/images/nothing-phone-boot-cmdline-probe-20260414T060458Z-work/summary.txt`
- cmdline-probe image:
  `/home/ccheever/expose-build/images/nothing-phone-boot-cmdline-probe-20260414T060458Z.img`
- probe runner bundle:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260414T060633Z-froggerpro-cmdline-probe-20260414T060458Z/`
- post-probe Android evidence bundle:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260414T060710Z-froggerpro-cmdline-probe-20260414T060458Z/`
- post-probe bootloader bundle:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260414T060711Z-post-froggerpro-cmdline-probe-20260414T060458Z-fastboot/`

Probe marker:

- `expose_probe=froggerpro_cmdline_probe_20260414T060458Z`

Observed result:

- the footer-aware cmdline image booted transiently and returned directly to Android
- the post-probe Android evidence still reported the same unlocked silver-unit baseline:
  - product `FroggerPro`
  - model `A069P`
  - build fingerprint `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
  - slot suffix `_a`
  - bootloader `00324-PAKALA-1`
- the marker was recovered in Android-visible logs, including:
  - the kernel `Kernel command line:` line
  - the `Unknown kernel command line parameters ...` line
  - a direct `expose_probe=...` log line
  - a later vendor haptics `bootargs:` echo
- the post-probe bootloader bundle again reported `unlocked=yes`, `current_slot=a`, and `slot_count=2`
- no persistent partition write was performed

Interpretation:

- the project has now cleared the minimum reversible-probe success bar on the Nothing silver unit
- a footer-aware rebuilt `boot.img` with a cmdline marker can produce a recoverable breadcrumb on real `FroggerPro` hardware without persistent writes
- for this device, the preferred low-risk `boot.img` path is now:
  - build with `./scripts/build-nothing-phone-boot-probe-image.sh`
  - boot with `./scripts/run-nothing-phone-boot-probe.sh`
  - treat the older blind `mkbootimg` path as scratch tooling, not the main live-device path

## Canonical Linux Stock-Kernel Probe Runner

On April 14, 2026, the first canonical Linux-side stock-kernel probe flow was exercised on the silver unit through:

- `./scripts/build-phase0-stock-kernel-probe-image.sh`
- `./scripts/run-nothing-phone-stock-kernel-probe.sh`

Artifacts:

- first bundle from the initial runner attempt:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-bundles/20260414T121006Z-stock-kernel-probe/`
- corrected end-to-end bundle after fixing the runner packaging and handoff logic:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-bundles/20260414T121600Z-stock-kernel-probe/`
- stricter breadcrumb-verifying bundle after adding a per-run `expose_probe=` marker and waiting for completed boot:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-bundles/20260414T212201Z-stock-kernel-probe/`

Observed result:

- the stock-kernel builder completed successfully on the Linux build machine and produced:
  `/home/ccheever/expose-build/images/boot-expose-stock-kernel.img`
- the boot transcript shows a successful temporary handoff:
  - `Sending 'boot.img' (36968 KB) OKAY`
  - `Booting OKAY`
  - total fastboot time about `11.3s`
- the corrected runner then captured a full canonical probe bundle with:
  - pre-probe fingerprint `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
  - post-probe fingerprint unchanged
  - post-probe slot suffix still `_a`
  - post-probe bootloader string still `00324-PAKALA-1`
  - post-probe verified-boot device state still `orange` / unlocked
- the stricter runner then captured a second canonical bundle with:
  - `probe_marker=froggerpro_stock_kernel_probe_20260414T212201Z`
  - `probe_marker_observed=yes`
  - postboot `sys_boot_completed=1` inside the bundle summary itself
  - the same unchanged fingerprint / slot / bootloader state after return to Android

Probe evidence:

- the post-probe logcat contains the kernel `Kernel command line:` line showing the injected stock-kernel probe arguments, including:
  - `rdinit=/init`
  - `init=/init`
  - `qcom_geni_serial.con_enabled=1`
  - `msm_drm.dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe`
  - the probe's `panic=` override
- the post-probe logcat also records:
  - `Unknown kernel command line parameters ...`
  - `Run /init as init process`
  - `Registered ramoops as persistent store backend`
- the stricter runner's `probe-marker-hits.txt` records the same unique marker in three distinct places:
  - the `Unknown kernel command line parameters ...` line
  - a direct `expose_probe=...` log line
  - a later vendor haptics `bootargs:` echo

Important negative evidence:

- no `EXPOSE:` breadcrumbs were recovered from the custom initramfs
- `proc-cmdline`, `dmesg`, `pstore-ls`, and `proc-last-kmsg` remained unavailable from the returned Android userspace capture
- `pstore-pull.txt` reports `0 files pulled`

Interpretation:

- the canonical stock-kernel probe clearly ran at the kernel / cmdline level and returned cleanly to stock Android without any persistent partition write
- the stricter 20260414T212201Z run shows that the canonical Linux-side stock-kernel runner can now leave a per-run recoverable breadcrumb, not just a generic cmdline delta
- the evidence still does **not** prove that the custom BusyBox initramfs actually became the effective early userspace on this device
- this keeps the stock-kernel path aligned with the earlier device-family finding: on `FroggerPro`, a transient custom `boot.img` is a good control point for kernel and cmdline influence, but not yet a proven control point for taking over early userspace
- the first runner attempt also exposed one tooling bug: the postboot collector initially treated brief fastboot visibility during the normal handoff back to Android as a terminal failure; that behavior was then corrected so the canonical runner can complete end to end on the Linux host

## Stock-Kernel Init-Path Discriminator

On April 14, 2026, the next reversible question on the silver reserve unit was whether the canonical stock-kernel runner could prove anything stronger about early userspace without writing `init_boot`.

Inputs and artifacts:

- runner invocation:
  `ANDROID_SERIAL=00339362A000940 LABEL=stock-kernel-expose-init-probe PROBE_INIT_PATH=/expose-init ./scripts/run-nothing-phone-stock-kernel-probe.sh`
- evidence bundle:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-bundles/20260414T212740Z-stock-kernel-expose-init-probe/`

Construction details:

- the built temporary `boot.img` contained:
  - `rdinit=/expose-init`
  - `init=/expose-init`
  - `expose_probe=froggerpro_stock_kernel_probe_20260414T212740Z`
- the probe ramdisk also contained:
  - `/expose-init -> /init`

Observed result:

- `fastboot boot` again succeeded:
  - `Sending 'boot.img' (36968 KB) OKAY`
  - `Booting OKAY`
- the phone still returned cleanly to stock Android with:
  - unchanged fingerprint `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
  - unchanged slot suffix `_a`
  - unchanged unlocked / `orange` boot state
  - `sys_boot_completed=1`
- but the returned Android evidence differed sharply from the earlier `/init` control run:
  - `probe-marker-hits.txt` was empty
  - the recovered kernel `Kernel command line:` line showed stock-style `init=/init`
  - the later vendor `bootargs:` echo also showed stock-style `init=/init`
  - the unique `expose_probe=` marker was absent

Important comparison point:

- the earlier canonical `/init` stock-kernel bundle at:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-bundles/20260414T212201Z-stock-kernel-probe/`
  did recover the same style of per-run marker in the returned Android evidence

Inference:

- because the transient image definitely carried both the non-stock init path and a matching ramdisk alias, the missing marker is not best explained by a packaging mistake
- the differential result is instead most consistent with the device continuing to source effective early userspace from the stock generic ramdisk path associated with `init_boot`
- put differently: `boot.img` remains a good reversible control point for kernel and cmdline breadcrumbs, but it still does **not** look like the authoritative control point for the generic ramdisk that satisfies `init=...` on `FroggerPro`
- that makes the reserve-device answer narrower and more useful: the project no longer needs more boot-only init-path variants on the silver unit to justify the `init_boot` hypothesis

## Stock `init_boot` Component Analysis

On April 14, 2026, the next safe step was to stop using the silver reserve unit for early-userspace takeovers and instead analyze the staged stock `init_boot` ramdisk plus the live stock Android file surface.

Artifacts:

- analyzer script:
  `./scripts/analyze-nothing-phone-init-boot-stock-components.sh`
- analysis summary:
  `/home/ccheever/expose-build/images/nothing-init-boot-stock-component-analysis-20260415T011601Z/summary.txt`

Method:

- unpack the staged `FroggerPro_B4.1-260323-1635` stock `init_boot` ramdisk on the Linux build machine
- inventory its regular files, symlinks, build properties, and key binary strings
- compare that staged ramdisk shape against a read-only `adb` view of the live silver unit running build `FroggerPro_B4.1-260128-1407`

Observed staged ramdisk shape:

- regular files:
  - `/init`
  - `/system/bin/snapuserd_ramdisk`
  - `/system/etc/init/snapuserd.rc`
  - `/system/etc/ramdisk/build.prop`
- symlink:
  - `/system/bin/snapuserd -> snapuserd_ramdisk`
- `system/etc/ramdisk/build.prop` contains exactly the 15-key bootimage property family:
  - `ro.product.bootimage.{brand,device,manufacturer,model,name}`
  - `ro.bootimage.build.{date,date.utc,fingerprint,id,tags,type,version.incremental,version.release,version.release_or_codename,version.sdk}`
- the staged ramdisk `/init` is a static AArch64 Android binary that references:
  - `system/etc/ramdisk/build.prop`
  - `second_stage_resources`
  - `debug_ramdisk`
  - `snapuserd`

Observed live stock Android surface:

- `getprop` on the silver unit exposes the same 15 bootimage property keys under:
  - `ro.bootimage.*`
  - `ro.product.bootimage.*`
- the live phone also reports active virtual A/B properties such as:
  - `ro.virtual_ab.enabled=true`
  - `ro.virtual_ab.userspace.snapshots.enabled=true`
- `/system/etc/init/snapuserd.rc` is visible on the live phone and matches the staged stock file exactly
- `/system/etc/ramdisk/build.prop` is **not** present on the live phone
- `/system/bin/snapuserd_ramdisk` is **not** present on the live phone
- `/debug_ramdisk` and `/second_stage_resources` both exist as directories, but both are empty in the steady-state Android view

Interpretation:

- on `FroggerPro`, the stock generic ramdisk clearly contributes a durable Android-visible breadcrumb surface already: the `ro.bootimage.*` / `ro.product.bootimage.*` property family
- by contrast, passive filesystem residue from the ramdisk is weak:
  - the ramdisk `build.prop` file itself is not left behind as a readable live file
  - the ramdisk-only `snapuserd_ramdisk` helper is not visible after a normal boot
  - the two obvious scratch directories are empty in the steady-state view
- the visible live `snapuserd.rc` file is therefore not yet a strong breadcrumb target; even though it matches the staged stock file, that does not prove a harmless mutation there would survive into Android in a uniquely attributable way
- the safest future `init_boot` breadcrumb candidate is now much narrower:
  - on experiment-tier hardware only, start with an in-place mutation of an existing `system/etc/ramdisk/build.prop` bootimage property while leaving stock `/init` untouched
  - do **not** go back to wrapper-style `/init` replacement on the reserve unit

## Offline `init_boot` Property-Only Probe Prep

On April 15, 2026, the next safe step was to prove that the first experiment-tier `init_boot` breadcrumb could be prepared offline without mutating stock `/init` or losing ramdisk special files.

Artifacts:

- builder:
  `./scripts/build-phase0-init-boot-probe-image.sh`
- archive patch helper:
  `./scripts/patch-cpio-newc.py`
- offline output image:
  `/home/ccheever/expose-build/images/init_boot-expose-buildid-probe.img`
- offline build summary:
  `/home/ccheever/expose-build/images/init_boot-expose-buildid-probe.summary.txt`

Method:

- use `PROBE_MODE=ramdisk-build-prop`
- read the staged stock `init_boot` ramdisk only far enough to hash `/init` and inspect `system/etc/ramdisk/build.prop`
- replace only the existing `ro.bootimage.build.id` line inside the `newc` archive
- rebuild `init_boot.img` using the stock `init_boot` mkbootimg argument set
- verify the rebuilt ramdisk contents offline without touching the phone

Observed result:

- the rebuilt image summary records:
  - `mkbootimg_strategy=stock-init_boot-args`
  - `archive_mutation_strategy=newc-member-replace`
  - `bootability_status=offline-build-only`
  - `avb_footer_preserved=no`
- the targeted property changed:
  - `ro.bootimage.build.id`
  - from `AQ3A.250924.001`
  - to `AQ3A.250924.909`
- stock `/init` stayed byte-identical:
  - `stock_init_sha256=4c7d5cd1dc0b3846a398a06672925fccec26e2015372fb4f190563600777493b`
  - `rebuilt_init_sha256=4c7d5cd1dc0b3846a398a06672925fccec26e2015372fb4f190563600777493b`
  - `init_changed=no`
- unpacking the rebuilt ramdisk offline still showed the stock device nodes:
  - `dev/null`
  - `dev/console`
  - `dev/urandom`

Interpretation:

- a filesystem unpack / repack is not the right primitive for the first Nothing property-only `init_boot` breadcrumb on an unprivileged Linux host, because it can lose special-file fidelity
- archive-level member replacement is the right safe-preparation primitive for this specific experiment
- this is still only a staging result, not a device result:
  - no partition was written
  - no phone was flashed or booted
  - the resulting image remains for experiment-tier hardware only until a tested rescue path exists

## Offline Footer-Aware `init_boot` Property Probe Prep

Later on April 15, 2026, the next safe follow-on step was to make that property-only builder preserve the stock `init_boot` AVB footer as well, so the staged output would at least be structurally flash-shaped rather than a footerless placeholder.

Artifacts:

- footer-aware output image:
  `/home/ccheever/expose-build/images/init_boot-expose-buildid-probe-footer-aware.img`
- footer-aware build summary:
  `/home/ccheever/expose-build/images/init_boot-expose-buildid-probe-footer-aware.summary.txt`

Method:

- reuse the same archive-level `system/etc/ramdisk/build.prop` member replacement path
- recover the stock `mkbootimg` argument vector from `init_boot.img`
- parse the stock AVB footer from the staged stock `init_boot.img`
- re-add a stock-style hash footer with:
  - partition name `init_boot`
  - partition size `8388608`
  - rollback index `0`
  - the stock `com.android.build.init_boot.*` properties

Observed result:

- the rebuilt summary now reports:
  - `avb_footer_preserved=yes`
  - `mkbootimg_strategy=stock-init_boot-args`
  - `archive_mutation_strategy=newc-member-replace`
- direct `avbtool info_image` on the rebuilt output shows:
  - partition name `init_boot`
  - image size `8388608`
  - original image size `2977792`
  - the stock `com.android.build.init_boot.{os_version,fingerprint,security_patch}` property set preserved in the footer
- offline unpack verification still shows:
  - `ro.bootimage.build.id=AQ3A.250924.909`
  - stock `/init` SHA unchanged at `4c7d5cd1dc0b3846a398a06672925fccec26e2015372fb4f190563600777493b`
  - stock device nodes `dev/null`, `dev/console`, and `dev/urandom` still present

Interpretation:

- the host-side property-only Nothing `init_boot` path is now accurate in two separate ways:
  - it preserves the stock generic-ramdisk shape closely enough for offline inspection
  - it preserves the stock-style AVB footer metadata instead of silently producing a footerless image
- this still does **not** open the reserve-device gate
- the remaining blocker is no longer "can the host build a structurally plausible image?" It is "is there an experiment-tier device plus a proven rescue path that justify writing it anywhere?"

## Persistent `init_boot` Write Preflight Gate

On April 15, 2026, the next safe follow-on step was to encode that remaining blocker directly in a dry-run preflight instead of leaving it as LLP prose and operator memory.

Artifacts:

- preflight script:
  `./scripts/preflight-nothing-phone-init-boot-write.sh`
- silver-unit blocked preflight summary:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/init-boot-write-preflight/20260415T030524Z/summary.txt`

Method:

- inspect the staged footer-aware property-only probe image
- inspect the staged stock `init_boot` AVB footer
- confirm that the Linux host has the staged stock archive and staged Nothing service archive
- compare the connected device's live `ro.bootimage.build.fingerprint` against the staged stock `init_boot` footer fingerprint
- require explicit operator assertions for:
  - experiment-tier hardware
  - rescue-path repeatability on other hardware
  - fleet redundancy readiness
  - reviewed restore set
  - reviewed write / slot plan

Observed result against the connected silver unit:

- `status=blocked`
- the preflight did confirm several host-side prerequisites:
  - the probe image exists
  - the probe image still parses as `init_boot`
  - `avb_footer_preserved=yes`
  - the staged stock archive and staged service archive are both present
  - the connected device is a live unlocked `FroggerPro`
- the preflight then blocked for exactly the right reasons:
  - the connected serial is `00339362A000940`, which is the known-good reserve unit
  - the staged stock `init_boot` footer fingerprint `Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2603231635:user/release-keys` does **not** match the live bootimage fingerprint `Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2601281407:user/release-keys`
  - none of the experiment-tier / rescue-repeatability / restore-review operator assertions were provided

Interpretation:

- the project now has an explicit fail-closed write gate for Nothing `init_boot`
- the silver unit is blocked not by hand-wavy caution, but by concrete mismatches and unmet recovery-policy prerequisites
- that is the correct result for the current fleet state

## Manifest-Driven Experiment-Tier Write Plan

Later on April 15, 2026, the next safe follow-on step was to stop treating the preflight inputs as ambient shell state and make the future experiment-tier write plan reviewable as a manifest.

Artifacts:

- manifest template:
  `docs/nothing-phone-4a-pro-init-boot-experiment-tier-manifest.example.env`
- runbook:
  `docs/nothing-phone-4a-pro-init-boot-experiment-tier-runbook.md`
- manifest-driven silver-unit preflight summary:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/init-boot-write-preflight/20260415T033319Z/summary.txt`

Method:

- extend the dry-run preflight so a missing manifest keeps the result blocked
- require the manifest to name:
  - the exact connected device and expected live build
  - the exact `TARGET_SLOT`, `TARGET_PARTITION`, and `WRITE_ACTION`
  - the exact probe image path
  - the rescue runbook and validation record in the repo checkout
  - the reviewed rescue-manifest fingerprint for the staged stock `init_boot`
- run that manifest-driven preflight against the connected silver unit with:
  - `DEVICE_RISK_TIER=experiment`
  - all operator assertions set to `yes`
  - the real staged Linux-host artifact paths

Observed result:

- `status=blocked`
- the host-side and paperwork-side gates now pass cleanly:
  - the manifest was present
  - the write action matched `init_boot_b` and the intended probe image
  - the rescue runbook and validation record both resolved
  - the staged stock footer matched the reviewed rescue-manifest fingerprint
  - the live build matched the expected build in the manifest
- the remaining blockers were the true reserve-device disqualifiers:
  - connected serial `00339362A000940` is still the known-good reserve unit
  - staged stock `init_boot` footer fingerprint `.../2603231635` still does not match live bootimage fingerprint `.../2601281407`

Interpretation:

- the repo now distinguishes between:
  - missing operator paperwork
  - a coherent but still ineligible reserve-device plan
- that is a meaningful tightening of the safety model:
  - a future experiment-tier `init_boot` write cannot become "ready" accidentally through copied shell variables alone
  - the silver reserve unit remains blocked even when the manifest is fully populated
  - the next remaining gaps are fleet / hardware reality, not host ambiguity

## Staged Stock Restore-Set Review

The next safe follow-on step was to turn the remaining stock-asset question into its own host-side review artifact:

- do we actually have an exact staged stock restore set for the live silver unit
- or only a coherent but adjacent `FroggerPro_B4.1-260323-1635` set

Artifacts:

- restore-set review script:
  `./scripts/review-nothing-phone-stock-restore-set.sh`
- Linux-host reference summary:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/restore-set-review/20260415T040403Z/summary.txt`

Method:

- inventory the staged `image-boot/` chain under:
  - `boot.img`
  - `init_boot.img`
  - `vendor_boot.img`
  - `dtbo.img`
  - `vbmeta.img`
  - `vbmeta_system.img`
  - `vbmeta_vendor.img`
- parse the staged `init_boot` AVB footer
- read the staged `system/etc/ramdisk/build.prop` preview when present
- compare that staged bootimage identity against the connected device's live:
  - `ro.build.fingerprint`
  - `ro.bootimage.build.fingerprint`
- search the Linux host for any staged source archive or unpacked archive directory matching the live build incremental

Observed result:

- `status=adjacent-staged-set-only`
- the staged boot-chain image set is complete for the currently unpacked `FroggerPro_B4.1-260323-1635` archive
- staged `init_boot` AVB footer fingerprint is:
  - `Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2603231635:user/release-keys`
- staged ramdisk `build.prop` preview also points at:
  - `ro.bootimage.build.version.incremental=2603231635`
- the connected silver unit still reports:
  - live build fingerprint incremental `2601281407`
  - live bootimage fingerprint incremental `2601281407`
- no staged source archive file or unpacked archive directory on the Linux host matches live incremental `2601281407`

Interpretation:

- the project now has a concrete answer to the remaining restore-set question:
  - we have one coherent adjacent stock set staged locally
  - we do **not** yet have an exact staged stock set for the live silver unit
- that means the remaining blocker is no longer vague "asset uncertainty"
- it is the explicit absence of an exact `2601281407` staged restore set on the Linux host

## Pink Restore Write-Set Review

Once the exact pink `init_boot_a` payload was identified, the next safe step was
to turn that into a concrete first-write review artifact rather than leave it as
an implied conclusion spread across multiple LLPs.

Artifacts:

- restore write-set review script:
  `bash ./scripts/review-nothing-phone-pink-restore-write-set.sh`
- reference summary:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/pink-restore-write-set-review/20260415T080814Z/summary.txt`

Method:

- compare the pink and healthy silver readback sets for the specific partitions
  that matter to the first repair write
- carry forward the exact `init_boot_a` result from the offline readback
  analysis bundle
- search the local build root for exact-build `2601281407` stock assets
- search the staged Windows recovery tree for readable `rawprogram*.xml` or
  `patch*.xml` manifests

Observed result:

- `status=known-overwrite-adjacent-stock-only`
- the known overwritten partition is now explicit:
  - `init_boot_a`
- the pink `init_boot_a` payload still matches the historical local wrapper
  probe exactly
- the pink slot-a AVB-chain members outside `init_boot_a` match the healthy
  silver unit exactly for:
  - `boot_a`
  - `vendor_boot_a`
  - `dtbo_a`
  - `vbmeta_a`
  - `vbmeta_system_a`
  - `vbmeta_vendor_a`
- the per-device or per-state differences remain:
  - `metadata_1`
  - `metadata_2`
  - `metadata_3`
  - `gpt_main0`
  - `gpt_backup0`
- the evidence-based first-write set is therefore:
  - `boot_a`
  - `init_boot_a`
  - `vendor_boot_a`
  - `dtbo_a`
  - `vbmeta_a`
  - `vbmeta_system_a`
  - `vbmeta_vendor_a`
- the explicit defer/preserve set for the first pass is:
  - `xbl_a`
  - `xbl_config_a`
  - `misc`
  - `metadata_1`
  - `metadata_2`
  - `metadata_3`
  - `gpt_main0`
  - `gpt_backup0`
- the remaining blockers are now narrow and concrete:
  - no exact-build local stock assets for `2601281407`
  - no readable staged `rawprogram*.xml` / `patch*.xml` service manifests

Interpretation:

- the project now has an evidence-based first-write review rather than just a
  general policy statement
- the smallest honest first repair target is still a coherent slot-a AVB chain,
  not an isolated `init_boot_a` write
- but that review is still not write-ready, because the exact-build stock set
  and readable OEM manifest surface are both missing locally

## Service-Manifest Surface Review

Once the pink first-write set was explicit, the next safe step was to review the
staged `25111Pro` service package again, but this time against the concrete
first-write recommendation instead of against a generic "service package exists"
question.

Artifacts:

- service-manifest surface review script:
  `bash ./scripts/review-nothing-phone-service-manifest-surface.sh`
- reference summary:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/service-manifest-surface-review/20260415T081851Z/summary.txt`

Method:

- inventory the extracted `25111Pro` service-package directory
- extract manifest-related capability strings from `NothingFlashTool.exe`
- enumerate the rawprogram, patch, and programmer filename variants exposed by
  those strings
- search both the extracted service-package directory and all of `roms-etc/`
  for readable `rawprogram*.xml` / `patch*.xml` files
- try a cheap host-side archive listing of the `.ntpi` payload
- compare the readable local surface against the current evidence-based
  first-write set:
  - `boot_a`
  - `init_boot_a`
  - `vendor_boot_a`
  - `dtbo_a`
  - `vbmeta_a`
  - `vbmeta_system_a`
  - `vbmeta_vendor_a`

Observed result:

- `status=service-manifest-surface-opaque`
- `NothingFlashTool.exe` clearly exposes:
  - `LoadBinaryByNtpi`
  - `ReadBack`
  - rawprogram / patch parsing logic
  - rawprogram variants:
    - `rawprogram0.xml`
    - `rawprogram1.xml`
    - `rawprogram2.xml`
    - `rawprogram3.xml`
    - `rawprogram4.xml`
    - `rawprogram5.xml`
    - `rawprogram_unsparse0.xml`
    - `rawprogram_unsparse_all.xml`
    - `rawprogram_unsparse0_no_persist.xml`
    - `rawprogram_unsparse_all_no_persist.xml`
  - patch variants:
    - `patch0.xml`
    - `patch1.xml`
    - `patch2.xml`
    - `patch3.xml`
    - `patch4.xml`
    - `patch5.xml`
    - `patch_all.xml`
  - programmer variants:
    - `25111Pro_DP_Full.melf`
    - `25111Pro_DP_Lite.melf`
    - `25111_DP_Full.melf`
    - `25111_DP_Lite.melf`
- there are still no readable `rawprogram*.xml` or `patch*.xml` files:
  - inside the extracted service-package directory
  - anywhere under staged `roms-etc/`
- `NothingFlashTool.exe` strings do **not** expose slot-specific names for the
  current evidence-based first-write set
- cheap host-side archive probing still cannot enumerate the `.ntpi` payload
  contents

Interpretation:

- the staged OEM bundle now exposes a **variant-level** manifest hint surface,
  not a readable partition write map
- the `_no_persist` filenames are useful: they imply the OEM tool likely has at
  least one write-plan variant meant to avoid `persist`
- that hint is still weaker than a reviewed manifest, because the current local
  surface does not show which partitions each rawprogram / patch variant
  actually targets
- the blocker is now narrower than before:
  - not "we have no OEM surface at all"
  - but "the OEM surface is still capability-only and must be promoted either by
    dynamic Windows capture or deeper static reverse engineering"

## Open Questions

1. Which stock OTA / factory package corresponds exactly to build `B4.1-260128-1407`?
2. Does the unpacked stock image confirm the WLAN chip as `qca6750`, `wcn7750`, or a board-specific packaging of the same family?
3. Where are the relevant panel and touch DT fragments split between `boot.img`, `vendor_boot.img`, and `dtbo.img` on this device?
4. On experiment-tier hardware with a tested rescue path, which existing `system/etc/ramdisk/build.prop` key is the best first Nothing `init_boot` breadcrumb target: `ro.bootimage.build.id`, `ro.bootimage.build.version.incremental`, or some other same-file in-place edit?
5. Does `fastbootd` expose any additional read-only inspection path that the bootloader fastboot screen does not?
6. Where can we obtain the exact `FroggerPro` EDL / NothingFlashTool package or matching signed firehose loader for HWID `002d80e101cf0000` and PK hash prefix `3118d4be87c9eea4`?
7. Can a future Windows-side dynamic capture or deeper static RE recover the actual `rawprogram*.xml` / `patch*.xml` partition targets from the staged `25111Pro` service package?
