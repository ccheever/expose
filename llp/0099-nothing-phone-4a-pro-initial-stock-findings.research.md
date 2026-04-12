# LLP 0099: Nothing Phone (4a) Pro Initial Stock Findings

**Type:** Research
**Status:** Active
**Systems:** Hardware, Boot, Display, Touch, Connectivity
**Author:** OpenAI Codex
**Date:** 2026-04-10
**Revised:** 2026-04-12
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
- `./scripts/extract-nothing-phone-firmware.sh`

These are the canonical Phase 0 probe tools for this device.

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

## Open Questions

1. Which stock OTA / factory package corresponds exactly to build `B4.1-260128-1407`?
2. Does the unpacked stock image confirm the WLAN chip as `qca6750`, `wcn7750`, or a board-specific packaging of the same family?
3. Where are the relevant panel and touch DT fragments split between `boot.img`, `vendor_boot.img`, and `dtbo.img` on this device?
4. What is the most useful next payload for `/first_stage_init`: richer kmsg breadcrumbs, persistent artifact capture, a minimal rescue shell, or an early `adbd` path?
5. Does `fastbootd` expose any additional read-only inspection path that the bootloader fastboot screen does not?
6. Where can we obtain the exact `FroggerPro` EDL / NothingFlashTool package or matching signed firehose loader for HWID `002d80e101cf0000` and PK hash prefix `3118d4be87c9eea4`?
