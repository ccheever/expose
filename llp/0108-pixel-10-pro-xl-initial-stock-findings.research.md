# LLP 0108: Pixel 10 Pro XL Initial Stock Findings

**Type:** Research
**Status:** Active
**Systems:** Hardware, Boot, Recovery, Security, Graphics
**Author:** OpenAI Codex
**Date:** 2026-04-12
**Related:** LLP 0016, LLP 0058, LLP 0066, LLP 0087, LLP 0103, LLP 0104, LLP 0105, docs/phase0-pixel-10-pro-xl-getting-started.md, docs/pixel-10-pro-xl-recovery.md

## Summary

This document records the first live findings from a stock **Pixel 10 Pro XL** (`mustang`) attached over USB to the Ubuntu build machine on **2026-04-12** and queried through `adb`, `fastboot`, and the Pixel Phase 0 helper scripts.

The most important result is operational: the stock capture path works, the locked bootloader capture works, bootloader unlock works, Android Flash Tool restore worked on real hardware, and the phone returned cleanly to stock Android afterward.

The most important caution is also operational: the archived `bd1a.250702.001` factory bundle should still be treated as a **reference artifact**, not the active restore target. After the initial capture, the current official `CP1A.260405.005` factory image was downloaded and staged with Google's full SHA256, and Android Flash Tool restored the phone onto that build successfully. That newer bundle is now the correct active stock reference for this unit.

## Capture Artifacts

The current Pixel Phase 0 capture flow wrote:

```text
$HOME/expose-build/firmware/pixel-10-pro-xl/stock-state/20260412T235519Z/
$HOME/expose-build/firmware/pixel-10-pro-xl/bootloader-state/20260412T235546Z-locked/
$HOME/expose-build/firmware/pixel-10-pro-xl/bootloader-state/20260413T035953Z-unlocked/
$HOME/expose-build/firmware/pixel-10-pro-xl/stock-state/20260413T040448Z-unlocked-baseline/
$HOME/expose-build/firmware/pixel-10-pro-xl/bootloader-state/20260413T044415Z-restored-stock/
$HOME/expose-build/firmware/pixel-10-pro-xl/stock-state/20260413T044451Z-restored-stock/
$HOME/expose-build/firmware/pixel-10-pro-xl/restore-runs/20260413T044415Z-aft/
$HOME/expose-build/firmware/pixel-10-pro-xl/stock-state/20260413T051842Z-unlocked-probe-prep/
$HOME/expose-build/firmware/pixel-10-pro-xl/bootloader-state/20260413T051917Z-post-probe-fastboot/
$HOME/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260413T053217Z/
$HOME/expose-build/firmware/pixel-10-pro-xl/bootloader-state/20260413T053702Z-post-probe-cmdline-only-fastboot/
$HOME/expose-build/firmware/pixel-10-pro-xl/bootloader-state/20260413T054321Z-post-repacked-stock-control-fastboot/
$HOME/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-bd1a.250702.001-factory-c37e6f51/
$HOME/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273/
```

Scripts used:

- `./scripts/collect-pixel-10-pro-xl-device-info.sh`
- `./scripts/capture-pixel-10-pro-xl-bootloader-state.sh --label locked`
- `./scripts/stage-pixel-10-pro-xl-factory-image.sh roms-etc/mustang-bd1a.250702.001-factory-c37e6f51.zip`
- `./scripts/fastboot-boot-pixel-10-pro-xl-probe.sh`
- `./scripts/collect-pixel-10-pro-xl-probe-evidence.sh`

These are now the canonical initial probe tools for this device.

## Observed Device Identity

The stock Android capture reports:

- Product codename: `mustang`
- Retail model: `Pixel 10 Pro XL`
- Hardware string: `mustang`
- Board platform: `laguna`
- SoC manufacturer: `Google`
- SoC model: `Tensor G5`
- Hardware SKU: `GUL82`
- GPU stack: `ro.hardware.egl=powervr`, `ro.hardware.vulkan=powervr`
- Build ID: `BD1A.250702.001`
- Build fingerprint: `google/mustang/mustang:16/BD1A.250702.001/13724644:user/release-keys`
- First API level: `36`
- Android-reported slot suffix: `_a`
- Android-reported boot state: `locked`
- Android-reported verified boot state: `green`
- Android-reported flash lock state: `1`

Android-side properties also reported:

- Bootloader: `deepspace-1.0-13704183`
- Baseband: `g5400i-250625-250626-B-13698361,g5400i-250625-250626-B-13698361`

Those version strings matched the archived local bundle, but they did **not** match the locked-device fastboot `getvar` results captured separately. See the restore-path section below.

## Display, Input, and Security-Relevant Stock Findings

Observed Android display facts:

- Physical size: `1080x2404`
- Physical density: `390`

Observed input devices:

- Touch device: `synaptics_tcm_touch`
- Haptics-related input device: `cs40l26_input`
- Hardware key device: `gpio_keys`

The stock filtered log capture also confirmed that the device ships a substantial Trusty-based secure stack:

- `trusty` logs identify project `deepspace`
- Secretkeeper startup is visible
- KeyMint startup is visible

This supports LLP 0012's expectation that Pixel security work should be framed around the Trusty / Titan path rather than around a generic `/dev/tee*` assumption.

## Bootloader and Partition Facts

Locked fastboot capture confirmed:

- Product: `mustang`
- Bootloader lock state: `unlocked: no`
- Secure boot state: `secure: yes`
- Secure-boot mode: `PRODUCTION`
- Slot count: `2`
- Fastboot mode at capture time: bootloader fastboot, not userspace fastbootd (`is-userspace: no`)

Observed slot facts:

- Fastboot `current-slot: b`
- `slot-fastboot-ok:a: yes`
- `slot-fastboot-ok:b: yes`
- `slot-successful:a: yes`
- `slot-successful:b: no`
- `slot-retry-count:a: 2`
- `slot-retry-count:b: 3`

Important mismatch:

- Android reported `ro.boot.slot_suffix=_a`
- Fastboot reported `current-slot: b`

This discrepancy should be treated as a real open question rather than papered over. Future restore and probe work should rely on explicit fastboot captures at the time of action instead of assuming the Android property is the complete truth.

Observed partition layout facts:

- Slotted boot-chain partitions exist for `boot`, `init_boot`, `vendor_boot`, `vendor_kernel_boot`, `dtbo`, `vbmeta`, `vbmeta_system`, `vbmeta_vendor`, `bootloader`, and `radio`
- `pvmfw` is also slotted
- `super`, `metadata`, `misc`, and `userdata` are present but not slotted

Observed partition sizes:

- `boot_a` / `boot_b`: `0x4000000`
- `init_boot_a` / `init_boot_b`: `0x800000`
- `vendor_boot_a` / `vendor_boot_b`: `0x4000000`
- `vendor_kernel_boot_a` / `vendor_kernel_boot_b`: `0x4000000`
- `dtbo_a` / `dtbo_b`: `0x1000000`
- `super`: `0x1fc800000`
- `metadata`: `0x4000000`
- `misc`: `0x100000`
- `userdata`: `0x7d2b15000`

This confirms a modern split GKI-style boot chain rather than a simpler single-boot-partition layout.

## Factory Image and Restore-Path Findings

The archived local factory bundle staged successfully:

- Bundle: `roms-etc/mustang-bd1a.250702.001-factory-c37e6f51.zip`
- Staged directory: `$HOME/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-bd1a.250702.001-factory-c37e6f51/`
- Staging result: `found_image_count=18`, `flash_all_count=2`
- Checksum status: `prefix-verified`
- Checksum source: `filename-prefix`

Boot-critical staged images include:

- `boot.img`
- `init_boot.img`
- `vendor_boot.img`
- `vendor_kernel_boot.img`
- `dtbo.img`
- `vbmeta.img`
- `vbmeta_system.img`
- `vbmeta_vendor.img`
- `bootloader-mustang-deepspace-1.0-13704183.img`
- `radio-mustang-g5400i-250625-250626-b-13698361.img`

The staged bundle also contains:

- `flash-all.sh`
- `flash-all.bat`

The staged `android-info.txt` requires:

- `require board=rango|deepspace|frankel|blazer|mustang`
- `require version-bootloader=deepspace-1.0-13704183`
- `require version-baseband=g5400i-250625-250626-B-13698361`

The staged `fastboot-info.txt` confirms the expected Pixel restore flow:

- flash `boot`
- flash `init_boot`
- flash `dtbo`
- flash `vendor_kernel_boot`
- flash `pvmfw`
- flash `vendor_boot`
- flash `vbmeta`, `vbmeta_system`, and `vbmeta_vendor`
- `reboot fastboot`
- `update-super`
- flash logical partitions including `system`, `system_dlkm`, `system_ext`, `product`, `vendor`, and `vendor_dlkm`
- optionally erase `userdata` and `metadata`

This confirms that the official local restore path uses **both** bootloader fastboot and userspace fastbootd.

## Restore-Risk Mismatch Found During Locked Capture

The most important new caution from the locked fastboot capture is that `fastboot getvar all` reported newer version strings than the staged bundle requires:

- Fastboot-reported bootloader: `deepspace-16.4-14451019`
- Fastboot-reported baseband: `g5400i-250908-251105-B-14386369`

This conflicts with the Android-side properties, which reported the older `deepspace-1.0-13704183` / `g5400i-250625-250626-B-13698361` pair.

Broader implication:

- the archived `bd1a.250702.001` bundle remains useful for partition-layout and restore-flow inspection
- it should **not** yet be treated as the trusted active restore target for this phone
- before the first real restore proof, the project should fetch the current official Pixel factory image, verify it with Google's full published SHA256, and compare that bundle against the fastboot-side bootloader and baseband values

Until this mismatch is explained, fastboot-side values are the safer source for restore-risk analysis.

## Current Official Factory Image Findings

After the initial mismatch review, the current official Google factory image for `mustang` was downloaded and staged on 2026-04-12:

- Bundle: `mustang-cp1a.260405.005-factory-7d9d8273.zip`
- SHA-256: `7d9d82730ac54306622ca666cd97cc13991a33c05983a9aa75b6b8d4d61f1ab1`
- Staged directory: `$HOME/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273/`
- Checksum status: `verified`
- Checksum source: `full-sha256`

The staged `android-info.txt` for that official bundle requires:

- `require version-bootloader=deepspace-16.4-14791471`
- `require version-baseband=g5400i-251201-260127-B-14784805`

The locked-device fastboot capture reported:

- `version-bootloader: deepspace-16.4-14451019`
- `version-baseband: g5400i-250908-251105-B-14386369`

Interpretation:

- the attached phone appears to be on an older stock build than the current official Google factory image
- the newly downloaded official bundle is therefore a **forward update target**, not a same-build archival mirror of the delivered phone's current state
- this is still materially better than the older archived `bd1a.250702.001` bundle because it is full-SHA-verified and current, but the first proof-of-restore should still be treated as a real stock flashing event rather than as a no-op return to the exact pre-unlock firmware level

Practical implication:

- for local scripted restore work, `mustang-cp1a.260405.005-factory-7d9d8273` is now the best current candidate bundle in the repo environment
- for the first restore proof, Android Flash Tool remains the safer primary path because it minimizes operator mistakes while the project is still validating how this specific phone behaves across unlock and restore

## Post-Unlock Bootloader Findings

Bootloader unlock was completed on 2026-04-12 / 2026-04-13 UTC, and the unlocked bootloader state was captured before returning the phone to Android setup:

- unlocked-state bundle: `$HOME/expose-build/firmware/pixel-10-pro-xl/bootloader-state/20260413T035953Z-unlocked/`
- `unlocked: yes`
- `version-bootloader: deepspace-16.4-14451019`
- `version-baseband: g5400i-250908-251105-B-14386369`
- `current-slot: b`

Observed slot-state changes relative to the earlier locked capture:

- `slot-successful:b` changed from `no` to `yes`
- `slot-retry-count:b` changed from `3` to `2`
- `slot-unbootable:a: yes` was reported in the unlocked capture while `slot-unbootable:b: no` remained

Interpretation:

- the host-visible unlock flow is now proven on this unit
- the device is currently past the factory-reset boundary and must complete minimal Android setup again before any new `adb`-based stock capture can happen
- slot-health state can change across unlock and reboot transitions, so restore/probe work should keep capturing fastboot-visible slot data rather than assuming it stays static

## First Restore-Proof Result

The first real stock restore proof was completed with Android Flash Tool and captured as:

- restore note: `$HOME/expose-build/firmware/pixel-10-pro-xl/restore-runs/20260413T044415Z-aft/summary.txt`
- post-restore Android bundle: `$HOME/expose-build/firmware/pixel-10-pro-xl/stock-state/20260413T044451Z-restored-stock/`
- post-restore bootloader bundle: `$HOME/expose-build/firmware/pixel-10-pro-xl/bootloader-state/20260413T044415Z-restored-stock/`

The restored stock Android summary reports:

- build ID: `CP1A.260405.005`
- build fingerprint: `google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys`
- bootloader: `deepspace-16.4-14791471`
- baseband: `g5400i-251201-260127-B-14784805`
- slot suffix: `_b`
- bootloader state: `locked`
- verified boot state: `green`
- flash lock state: `1`

The restored bootloader fastboot capture independently confirms:

- `unlocked: no`
- `version-bootloader: deepspace-16.4-14791471`
- `version-baseband: g5400i-251201-260127-B-14784805`
- `current-slot: b`

Practical implication:

- the first full round-trip of stock capture -> unlock -> restore -> re-capture is now proven on hardware
- the current official `CP1A.260405.005` bundle is not just a candidate; it is now the actual known-good restored baseline for this phone
- Android Flash Tool returned the device to a **locked / green** stock state, which materially improves restore confidence for later probe work

## First Reversible Probe Result

After the restore proof, the device was unlocked again, an unlocked Android baseline was captured, and the first stock-derived transient probe image was built and booted.

Artifacts:

- unlocked Android baseline before probe:
  `$HOME/expose-build/firmware/pixel-10-pro-xl/stock-state/20260413T051842Z-unlocked-probe-prep/`
- unlocked bootloader state before probe:
  `$HOME/expose-build/firmware/pixel-10-pro-xl/bootloader-state/20260413T045632Z-unlocked-probe-prep/`
- transient probe image:
  `$HOME/expose-build/images/pixel-10-pro-xl-boot-probe.img`
- post-probe fastboot bundle:
  `$HOME/expose-build/firmware/pixel-10-pro-xl/bootloader-state/20260413T051917Z-post-probe-fastboot/`

Probe image construction details:

- stock kernel source: staged `CP1A.260405.005` `boot.img`
- boot image header version: `4`
- custom ramdisk: repo Phase 0 BusyBox initramfs
- transport method: `fastboot boot`
- persistent partition writes: none

Observed result:

- `fastboot boot` itself succeeded
- the device did **not** return to Android for evidence capture
- the post-probe evidence script reported: the device was visible in fastboot mode instead of `adb`
- a fastboot-visible state capture immediately afterward succeeded

Post-probe fastboot state:

- `unlocked: yes`
- `current-slot: b`
- `version-bootloader: deepspace-16.4-14791471`
- `version-baseband: g5400i-251201-260127-B-14784805`
- `is-userspace: no`

The post-probe `bootloader-hints.txt` did not show an obvious change relative to the pre-probe unlocked fastboot capture.

Interpretation:

- the first transient `fastboot boot` probe is now proven to be **reversible** on this unit
- the current stock-derived probe image is still **not sufficient to reach Android-side evidence capture**
- this means the project has cleared the "no persistent writes" and "clearly understood fastboot-visible failure mode" bar, but has **not yet** cleared the stronger "recoverable breadcrumb from the probe" bar described in LLP 0105 / the Phase 0 guide

Practical implication:

- the next step should be a more instrumented or more Pixel-specific probe image, not persistent flashing
- the phone should be restored to a known unlocked Android baseline between probe attempts so the evidence path stays clean

## First Probe Evidence After Recovery

After the first probe fell back to fastboot, the phone was rebooted to stock Android and a post-recovery evidence bundle was captured as:

- post-recovery evidence bundle:
  `$HOME/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260413T053217Z/`

Observed evidence:

- build fingerprint remained `google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys`
- slot suffix remained `_b`
- verified boot state remained `orange`
- flash lock state remained `0`
- filtered `logcat` still showed the expected Trusty / KeyMint bring-up for the unlocked stock boot
- `pstore` remained unreadable from stock Android (`Permission denied`)
- `/proc/last_kmsg` did not exist
- no custom `EXPOSE:` breadcrumb was recovered from Android-visible logs

Important interpretation boundary:

- the recovered `/proc/cmdline` from that bundle reflects the later stock Android boot after manual recovery, not the transient probe itself
- that bundle therefore proves recoverability and preserved unlocked Android state, but it does **not** prove that the transient probe's custom `boot.img` cmdline was ignored

## Cmdline-Only Probe Control

To isolate the custom ramdisk from the image-construction path, a second transient probe rebuilt the stock `boot.img` with only a unique boot-image cmdline marker and no intentional ramdisk change.

Artifacts:

- cmdline-only probe summary:
  `$HOME/expose-build/images/pixel-cmdline-probe-20260413T053644Z/summary.txt`
- cmdline-only probe image:
  `$HOME/expose-build/images/pixel-10-pro-xl-boot-cmdline-probe.img`
- post-fallback fastboot bundle:
  `$HOME/expose-build/firmware/pixel-10-pro-xl/bootloader-state/20260413T053702Z-post-probe-cmdline-only-fastboot/`

Construction details:

- source image: staged stock `CP1A.260405.005` `boot.img`
- reconstruction method: `unpack_bootimg --format=mkbootimg` followed by `mkbootimg`
- boot-image cmdline override:
  `expose_probe=pixel10xl_cmdline_only_20260413T053644Z panic=30`
- persistent partition writes: none

Observed result:

- `fastboot boot` again succeeded from the bootloader's point of view
- the phone again fell back to bootloader fastboot instead of returning directly to Android
- the post-fallback `bootloader-hints.txt` again matched the pre-probe unlocked fastboot state with no obvious new signal
- after rebooting back to stock Android, filtered `logcat` still did **not** show the marker string

Interpretation:

- the custom Phase 0 ramdisk is **not** the only reason the first probe failed
- on this device, even a narrowly modified rebuilt `boot.img` is not yet a working transient observability path

## Stock Boot Control

To verify that `fastboot boot` itself was still a viable mechanism on this unlocked Pixel, the untouched staged stock `boot.img` was booted transiently with no repacking.

Artifact:

- stock-boot control summary:
  `$HOME/expose-build/images/pixel-stock-boot-fastboot-boot-summary.txt`

Observed result:

- `fastboot boot` of the untouched staged `boot.img` succeeded
- the phone returned to Android over `adb`
- `sys.boot_completed` later reached `1`
- Android remained in the expected unlocked state (`ro.boot.vbmeta.device_state=unlocked`, `ro.boot.flash.locked=0`)

Interpretation:

- `fastboot boot <stock boot.img>` is viable on this unit
- the earlier failures are therefore not explained by USB transport, unlock state, or the basic idea of booting a `boot.img` transiently

## Boot-Image Repack Control Findings

To test whether the repackaging step itself was the failure boundary, the staged stock `boot.img` was unpacked and rebuilt with `mkbootimg` using the emitted reconstruction arguments and no intentional content changes.

Artifacts:

- repacked-stock control image:
  `$HOME/expose-build/images/pixel-10-pro-xl-boot-repacked-stock-control.img`
- repacked-stock control summary:
  `$HOME/expose-build/images/pixel-repacked-stock-control-rerun-summary.txt`
- post-fallback fastboot bundle:
  `$HOME/expose-build/firmware/pixel-10-pro-xl/bootloader-state/20260413T054321Z-post-repacked-stock-control-fastboot/`

Observed facts:

- untouched staged stock `boot.img` size: `67108864` bytes
- exact unpack/repack output size: `17244160` bytes
- the tail of the untouched stock image contains `AVBf`
- the tail of the repacked image does **not** contain that marker
- the exact repack still fell back to bootloader fastboot instead of returning to Android

Interpretation:

- the current `unpack_bootimg` -> `mkbootimg` repack path does **not** faithfully reproduce the staged Pixel `boot.img`
- the stock image is a full partition-sized image with trailing AVB/footer material that the current repack path drops
- on this Pixel, losing that trailing material is sufficient to make the transient boot fail, even when kernel, header version, and nominal boot-image payload are otherwise stock-derived

Practical implication at that stage:

- the repo's then-current `build-pixel-10-pro-xl-boot-probe-image.sh` output should **not** be treated as a viable transient probe image yet
- the safest known-good transient control for `boot.img` was the untouched staged stock image
- the next meaningful boot-image task was footer-aware / AVB-aware repacking, not more blind `mkbootimg` surgery

## Footer-Aware Unsigned AVB Repack Control

The next control replaced the missing stock footer with a new unsigned AVB hash footer:

- exact repack + minimal unsigned footer summary:
  `$HOME/expose-build/images/pixel-repacked-stock-control-avb-none-summary.txt`

Observed result:

- adding only `algorithm NONE` plus a hash descriptor made the repacked image acceptable enough to boot further than bootloader fastboot
- that image returned on `adb`, but in Android recovery rather than in a normal Android boot

Interpretation:

- an unsigned AVB hash footer is sufficient to move the repacked image past the earlier immediate fastboot rejection
- a minimal footer is still not enough to recreate the stock boot path cleanly on this device

## Footer-Aware Stock-Metadata Repack Success

The next control kept the exact unpack/repack payload but rebuilt the AVB footer with the stock rollback index, stock salt, and stock `com.android.build.boot.*` properties while still using `algorithm NONE`.

Artifacts:

- exact repack + stock-metadata unsigned footer summary:
  `$HOME/expose-build/images/pixel-repacked-stock-control-avb-none-stockmeta-summary.txt`

Observed result:

- the image returned directly to normal Android over `adb`
- `sys.boot_completed` reached `1`
- boot mode was the normal Android path (`ro.bootmode=unknown`)
- Android remained in the expected unlocked state (`ro.boot.vbmeta.device_state=unlocked`, `ro.boot.flash.locked=0`)

Runtime cmdline for that exact repack remained stock, as expected, because no cmdline change was requested.

Interpretation:

- the working `mustang` `boot.img` reproduction path is now known
- the essential practical recipe is:
  - rebuild the stock `boot.img` structure with `unpack_bootimg --format=mkbootimg`
  - append a new AVB hash footer with `algorithm NONE`
  - preserve the stock partition size, rollback index, salt, and `com.android.build.boot.*` properties
- this is enough for a reversible temporary `boot.img` on an unlocked Pixel 10 Pro XL without Google signing keys and without persistent writes

## Footer-Aware Cmdline Breadcrumb Success

With the working footer recipe in place, a final control rebuilt the staged stock `boot.img`, changed only the boot-image cmdline, and appended the same stock-metadata unsigned AVB footer.

Artifacts:

- footer-aware cmdline summary:
  `$HOME/expose-build/images/pixel-cmdline-stockmeta-summary.txt`
- footer-aware cmdline image:
  `$HOME/expose-build/images/pixel-10-pro-xl-boot-cmdline-stockmeta.img`
- post-probe evidence bundle:
  `$HOME/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260413T070430Z/`
- repo-builder end-to-end evidence bundle:
  `$HOME/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260413T070919Z/`

Probe marker:

- `expose_probe=pixel10xl_cmdline_stockmeta_20260413T070317Z`

Observed result:

- `unpack_bootimg` verification on the rebuilt image showed the embedded `boot.img` cmdline:
  `expose_probe=pixel10xl_cmdline_stockmeta_20260413T070317Z panic=30`
- `fastboot boot` of that footer-aware image returned directly to normal Android over `adb`
- `sys.boot_completed` reached `1`
- the runtime `/proc/cmdline` in the captured evidence bundle included the marker string and `panic=30`
- the phone remained unlocked and booted the expected stock build fingerprint

Interpretation:

- the project has now cleared LLP 0105's minimum probe-success bar on this device
- a reversible `boot.img` probe with **no persistent writes** can produce a recoverable breadcrumb on real Pixel 10 Pro XL hardware
- the breadcrumb path is a footer-aware rebuilt `boot.img` with a cmdline marker, not a blind `mkbootimg` repack and not yet a custom `initramfs` handoff

Practical implication:

- `build-pixel-10-pro-xl-boot-probe-image.sh` should now build this footer-aware cmdline probe by default
- the repo builder itself has now been exercised end-to-end on hardware, not just the one-off manual control commands
- future work can use this probe as the safe baseline before deciding whether deeper `init_boot` experimentation is worth the extra risk

## Footer-Aware Boot.img + Phase 0 Initramfs Probe

After the footer-aware cmdline path was proven, a follow-up transient probe reused the same working AVB/footer recipe but replaced the empty stock `boot.img` ramdisk with the repo's Phase 0 BusyBox initramfs and changed the cmdline to:

- `rdinit=/init init=/init rootwait ro ignore_loglevel printk.devkmsg=on printk.console_no_auto_verbose=1 expose_probe=pixel10xl_phase0_initramfs_20260413T080807Z panic=30`

Artifacts:

- initramfs probe summary:
  `$HOME/expose-build/images/pixel-phase0-initramfs-probe-summary.txt`
- post-probe evidence bundle:
  `$HOME/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260413T080845Z/`

Observed result:

- `fastboot boot` of the footer-aware custom-ramdisk image succeeded
- the phone returned directly to normal Android over `adb`
- `sys.boot_completed` reached `1`
- runtime `/proc/cmdline` preserved `rdinit=/init`, `init=/init`, the probe marker, and `panic=30`
- the evidence bundle still contained **no** `EXPOSE:` breadcrumbs from the custom BusyBox initramfs
- filtered `logcat` still did not show evidence that the custom ramdisk's `/init` actually ran

Interpretation:

- the footer-aware repack solved the Pixel acceptance problem for temporary `boot.img` images
- `boot.img` cmdline overrides definitely take effect on this device
- the custom `boot.img` ramdisk still does **not** have clear evidence of controlling early userspace on this device
- the current best inference matches the earlier Nothing finding: `boot.img` is a viable transient kernel/cmdline control point, but `init_boot` likely remains the real control point for generic-ramdisk `/init` replacement

Practical implication:

- `RAMDISK_IMAGE_OVERRIDE` is useful for controlled research, but a successful Android return with `rdinit=/init` is not enough to claim that the custom ramdisk executed
- the next meaningful early-userspace experiment, if the project chooses to continue, is likely an `init_boot`-focused transient or wrapper path rather than more blind `boot.img` ramdisk swaps

## Footer-Aware init_boot Repack and Wrapper Results

After the `boot.img` cmdline breadcrumb path was proven and the `boot.img` ramdisk path still lacked execution evidence, the next experiments moved to `init_boot`.

First, the repo's Pixel-specific `init_boot` wrapper builder was hardened to preserve the stock ramdisk's device nodes under `fakeroot`. The original missing-device-node hypothesis was real: without `fakeroot`, the extracted ramdisk lost `dev/null`, `dev/console`, `dev/urandom`, and `dev/kmsg`, which made the first wrapper attempt too ambiguous to trust.

That repaired builder was then tested with the original "aggressive" shell wrapper, which:

- mounted `proc`, `sysfs`, and `devtmpfs`
- logged to `/dev/kmsg`
- spawned background marker attempts for `/metadata` and `/data`
- finally `exec`'d the stock `/init`

Live result:

- the aggressive wrapper still fell back to bootloader fastboot
- the fastboot-visible failure capture at `20260413T082905Z-post-init-boot-wrapper-fakeroot` showed:
  - `current-slot:b`
  - `slot-retry-count:b:1`
  - `slot-successful:b:no`
  - `unlocked:yes`
- the staged stock `init_boot_b` image was flashed back immediately afterward and Android returned normally

That ruled out the earlier missing-device-node artifact as the primary explanation for the failure.

To isolate the repack path from the wrapper logic, an exact-stock `init_boot` control was built with the same Pixel-specific footer recipe:

- unpack stock `init_boot.img` with `unpack_bootimg --format=mkbootimg`
- extract and repack the stock ramdisk unchanged under `fakeroot`
- rebuild with `mkbootimg`
- append an unsigned AVB hash footer using the stock partition size, rollback index, salt, and `com.android.build.init_boot.*` properties

Live result:

- the exact-stock repack returned to Android
- evidence bundle: `20260413T083213Z`
- the phone remained `unlocked` with `flash_locked=0`

That proved the `init_boot` repack path itself is viable on this device when the stock ramdisk is preserved faithfully.

The next control kept the same footer-aware repack path but used a **minimal** shell wrapper:

- static BusyBox plus `/bin/sh`
- a minimal `/init` shell script that attempted one `EXPOSE-INITBOOT` write to `/dev/kmsg`
- immediate `exec` of the stock `/init`

Live result:

- the minimal wrapper also returned to Android
- evidence bundle: `20260413T083553Z`
- filtered search of the captured evidence did **not** find `EXPOSE-INITBOOT` or the unique probe tag

Practical implication:

- `init_boot` repacking is viable on this Pixel
- a shell-wrapper handoff from replacement `/init` to stock `/init` is also viable
- the earlier aggressive wrapper failure is therefore in the extra pre-handoff work, not in AVB/footer handling or in the basic idea of a shell-script `/init`
- even the working minimal wrapper still does **not** provide a durable Android-visible breadcrumb, so `init_boot` is now a proven control point but not yet a proven observability path

Follow-up wrapper observability controls were then tested without changing the proven boot path:

- a `deferred-kmsg` wrapper mode kept the same minimal handoff but spawned a delayed background process that attempted one later `EXPOSE-INITBOOT` write to `/dev/kmsg`
- a `deferred-data-marker` wrapper mode kept the same minimal handoff but spawned a background loop that waited for `/data/local/tmp` and attempted to write the probe tag there

Live results:

- both modes still returned to Android successfully
- neither mode produced a durable breadcrumb in the captured evidence
- the `deferred-data-marker` mode left no marker file at `/data/local/tmp/expose-init-boot-wrapper-ran.txt`

That sharpened the wrapper-side inference:

- the basic wrapper handoff path is viable
- a background child process launched before `exec` is **not** a reliable observability mechanism on this Pixel, at least in the simple forms tested here

The next control changed strategy entirely: instead of replacing `/init`, the repacked `init_boot` image kept the stock `init` binary untouched and injected a new `system/etc/init/expose-initboot-marker.rc` file containing:

- `on property:sys.boot_completed=1`
- `write /data/local/tmp/expose-init-boot-wrapper-ran.txt <probe-tag>`

Two live variants were tested:

- a normal run where the marker file did not already exist
- a stronger control where `/data/local/tmp/expose-init-boot-wrapper-ran.txt` was pre-seeded with `preseed_before_probe` before flashing

Live results:

- the rc-injection image also returned to Android
- unpacking the built probe image afterward confirmed that `system/etc/init/expose-initboot-marker.rc` was really present inside the flashed ramdisk
- the normal run still left no marker file
- the pre-seeded run left the file unchanged as `preseed_before_probe`

Practical implication:

- this was not a builder omission: the injected rc file was present in the image
- on this Pixel, either the added ramdisk rc file is not being imported in the way expected, or the `sys.boot_completed` trigger / `write` action from that injected location is not executing as assumed
- current evidence therefore supports a stronger conclusion: `init_boot` is a proven control point on this device, but neither wrapper children nor simple injected rc triggers have yet produced a durable Android-visible breadcrumb

Static analysis against AOSP then pointed to one narrower stock-supported path that is explicitly preserved across first- and second-stage init:

- `first_stage_init.cpp` copies `/system/etc/ramdisk/build.prop` from the generic ramdisk into `/second_stage_resources/system/etc/ramdisk/build.prop`
- `property_service.cpp` later calls `LoadPropertiesFromSecondStageRes()` before loading `/system/build.prop` and the other partition property files

That made `system/etc/ramdisk/build.prop` the next best candidate for a durable `init_boot` breadcrumb without touching `/init` or depending on rc imports from the ramdisk.

A new `ramdisk-build-prop` probe mode therefore rebuilt `init_boot.img` while leaving stock `/init` untouched and changing only:

- `ro.bootimage.build.uuid=<probe-tag>` inside `system/etc/ramdisk/build.prop`

Live result:

- the property-mode probe also returned to Android
- unpacking the flashed probe image afterward confirmed that the rebuilt ramdisk really contained:
  - all the original `ro.bootimage.*` / `ro.product.bootimage.*` lines
  - the modified `ro.bootimage.build.uuid=<probe-tag>` line
- but the post-boot evidence bundle at `20260413T091412Z` contained **none** of the normal `ro.bootimage.*` or `ro.product.bootimage.*` properties
- direct post-boot `getprop ro.bootimage.build.uuid` on that probe boot returned empty
- after restoring stock `init_boot`, the normal stock `ro.bootimage.build.uuid` value came back immediately

That first result still left one weaker explanation open: perhaps the disappearance was caused by deleting the stock `ro.bootimage.build.uuid` line and re-appending a modified copy at the end of the file, rather than by the value change itself.

To test that, the builder was tightened so `ramdisk-build-prop` replaced an existing property in place when it already existed, preserving the rest of the file layout. A second live probe then changed only the existing stock `ro.bootimage.build.uuid` value in place, using a same-length replacement string:

- `ro.bootimage.build.uuid=ExposeProbeUuid20260413T093500ZSameLenSeed1`

Live result:

- the in-place property-mode probe also returned to Android
- the probe evidence bundle at `20260413T094243Z` again contained **none** of the normal `ro.bootimage.*` or `ro.product.bootimage.*` properties
- the five `ro.product.*_for_attestation` properties from that same `system/etc/ramdisk/build.prop` file were still present in the same evidence bundle
- after restoring stock `init_boot`, the normal stock `ro.bootimage.build.uuid` value came back immediately

That still left one narrower question open: was the effect specific to editing the `ro.bootimage.build.*` block, or would any mutation to `system/etc/ramdisk/build.prop` trigger it?

To test that, a third live probe changed a non-bootimage property from the same file:

- `ro.product.brand_for_attestation=foogle`

Live result:

- the probe again returned to Android
- the post-boot evidence bundle at `20260413T095043Z` again contained **none** of the normal `ro.bootimage.*` or `ro.product.bootimage.*` properties
- the changed non-bootimage property did **not** surface in Android; `ro.product.brand_for_attestation` still read back as the stock value `google`
- after restoring stock `init_boot`, the stock `ro.bootimage.build.uuid` and `ro.product.brand_for_attestation` values were both present again

Those two negative probes turned out to share one builder artifact rather than one device-side semantic boundary. Direct inspection of the rebuilt probe images showed:

- the stock `system/etc/ramdisk/build.prop` inside `init_boot.img` had mode `0644`
- a comment-only probe that appended `# expose-probe-comment ...` to that same file also preserved mode `0644`
- both of those paths booted back to Android with the full `ro.bootimage.*` / `ro.product.bootimage.*` property family intact
- but the property-rewrite path had recreated `build.prop` as mode `0664`

After the builder was fixed to preserve the original mode on rewrite, the live results changed completely.

First, the same `ro.bootimage.build.uuid` probe was rerun with the mode-preserving builder:

- the probe returned to Android
- the evidence bundle at `20260413T101822Z` retained the full `ro.bootimage.*` / `ro.product.bootimage.*` property family
- `ro.bootimage.build.uuid` in Android changed to `ExposeProbeUuid20260413T093500ZSameLenSeed1`
- after restoring stock `init_boot`, the stock `ro.bootimage.build.uuid` value returned immediately

Then the non-bootimage control was rerun with the same fix:

- `ro.product.brand_for_attestation=foogle`
- the probe returned to Android
- the evidence bundle at `20260413T102047Z` retained the full `ro.bootimage.*` / `ro.product.bootimage.*` property family
- `ro.product.brand_for_attestation` still read back as the stock value `google`

Source-guided image inspection then explained that last result. Extracting staged stock partition images showed that the attestation properties are not unique to `init_boot`:

- `product.img`
- `system_ext.img`
- `vendor.img`
- `vendor_dlkm.img`
- `system_dlkm.img`

all carry the same `ro.product.*_for_attestation` lines in their partition `build.prop` files, while the `ro.bootimage.*` / `ro.product.bootimage.*` family did **not** appear in those later partitions.

Practical implication:

- the earlier “mutated ramdisk build.prop makes bootimage props disappear” boundary was real as an observation, but its cause was the builder accidentally relaxing `build.prop` from stock `0644` to `0664`
- a pure comment-only mutation of the ramdisk `build.prop` is safe on this Pixel and does not suppress the bootimage-property family
- a property rewrite is also safe when the original file mode is preserved
- `ro.bootimage.build.uuid` is now a proven reversible `init_boot` breadcrumb on this device
- `ro.product.*_for_attestation` values are **not** useful breadcrumbs for this path because later partition property files override them back to stock values

One narrower open question remained after that: whether the surviving breadcrumb path was limited to the `ro.bootimage.build.*` block, or whether the sibling `ro.product.bootimage.*` block would also survive into Android.

To answer that, a fourth mode-preserving live `init_boot` probe changed:

- `ro.product.bootimage.brand=foogle`

Live result:

- the probe returned to Android
- the post-boot evidence bundle at `20260413T103655Z` retained the full `ro.bootimage.*` / `ro.product.bootimage.*` property family
- `ro.product.bootimage.brand` in Android changed to `foogle`
- `ro.bootimage.build.uuid` stayed at the stock value during the same probe boot
- after restoring stock `init_boot`, `ro.product.bootimage.brand` immediately returned to `google`

The build-machine cycle summary for that probe is:

- `~/expose-build/images/pixel-init-boot-product-bootimage-brand-permfix-20260413T103547Z.summary.txt`

That materially tightens the current boundary:

- the surviving breadcrumb path is not limited to `ro.bootimage.build.uuid`
- at least one `ro.product.bootimage.*` key also survives later property loading on this device
- the attestation-family override model remains the best explanation for why `ro.product.*_for_attestation` mutations disappear while `ro.bootimage.*` and `ro.product.bootimage.*` mutations survive

To make the next rounds reproducible, a dedicated property-probe runner was added:

- `./scripts/run-pixel-10-pro-xl-init-boot-prop-probe.sh <property-key> <property-value>`

That runner now performs the whole property-only cycle on the build host:

- build the footer-aware `init_boot` probe image
- cache official AOSP `avbtool.py` under `~/expose-build/tools/avbtool.py` if `avbtool` is missing from PATH
- flash the active-slot `init_boot`
- capture the post-boot evidence bundle
- restore staged stock `init_boot`
- wait for `sys.boot_completed=1`
- write a timestamped cycle summary under `~/expose-build/images/`

The first live run through that runner targeted a second key from the same family:

- `ro.product.bootimage.device=musxang`

Live result:

- the probe returned to Android
- the post-boot evidence bundle at `20260413T181252Z` retained the full `ro.bootimage.*` / `ro.product.bootimage.*` property family
- `ro.product.bootimage.device` in Android changed to `musxang`
- `ro.product.bootimage.brand` stayed at the stock value `google` during the same probe boot
- `ro.bootimage.build.uuid` stayed at the stock value during the same probe boot
- after restoring stock `init_boot`, `ro.product.bootimage.device` immediately returned to `mustang`

The build-machine cycle summary for that runner-driven probe is:

- `~/expose-build/images/pixel-init-boot-prop-probe-ro.product.bootimage.device-20260413T181238Z.summary.txt`

The next runner-driven live probe targeted a second key from the `ro.bootimage.build.*` family:

- `ro.bootimage.build.version.incremental=15001964`

Live result:

- the probe returned to Android
- the post-boot evidence bundle at `20260413T181547Z` retained the full `ro.bootimage.*` / `ro.product.bootimage.*` property family
- `ro.bootimage.build.version.incremental` in Android changed to `15001964`
- `ro.product.bootimage.brand` stayed at the stock value `google` during the same probe boot
- `ro.bootimage.build.uuid` stayed at the stock value during the same probe boot
- after restoring stock `init_boot`, `ro.bootimage.build.version.incremental` immediately returned to `15001963`

The build-machine cycle summary for that runner-driven probe is:

- `~/expose-build/images/pixel-init-boot-prop-probe-ro.bootimage.build.version.incremental-20260413T181534Z.summary.txt`

The next two runner-driven live probes expanded both surviving families again:

- `ro.product.bootimage.manufacturer=Foogle`
- `ro.bootimage.build.id=CP1A.260405.006`

Live result for `ro.product.bootimage.manufacturer`:

- the probe returned to Android
- the post-boot evidence bundle at `20260413T181920Z` retained the full `ro.bootimage.*` / `ro.product.bootimage.*` property family
- `ro.product.bootimage.manufacturer` in Android changed to `Foogle`
- `ro.product.bootimage.brand` stayed at the stock value `google` during the same probe boot
- `ro.bootimage.build.uuid` stayed at the stock value during the same probe boot
- after restoring stock `init_boot`, `ro.product.bootimage.manufacturer` immediately returned to `Google`

Build-machine cycle summary:

- `~/expose-build/images/pixel-init-boot-prop-probe-ro.product.bootimage.manufacturer-20260413T181906Z.summary.txt`

Live result for `ro.bootimage.build.id`:

- the probe returned to Android
- the post-boot evidence bundle at `20260413T182112Z` retained the full `ro.bootimage.*` / `ro.product.bootimage.*` property family
- `ro.bootimage.build.id` in Android changed to `CP1A.260405.006`
- `ro.product.bootimage.brand` stayed at the stock value `google` during the same probe boot
- `ro.bootimage.build.uuid` stayed at the stock value during the same probe boot
- after restoring stock `init_boot`, `ro.bootimage.build.id` immediately returned to `CP1A.260405.005`

Build-machine cycle summary:

- `~/expose-build/images/pixel-init-boot-prop-probe-ro.bootimage.build.id-20260413T182058Z.summary.txt`

The next two runner-driven live probes continued the same-length sweep:

- `ro.product.bootimage.name=mustxng`
- `ro.bootimage.build.tags=releaze-keys`

Live result for `ro.product.bootimage.name`:

- the probe returned to Android
- the post-boot evidence bundle at `20260413T182445Z` retained the full `ro.bootimage.*` / `ro.product.bootimage.*` property family
- `ro.product.bootimage.name` in Android changed to `mustxng`
- `ro.product.bootimage.brand` stayed at the stock value `google` during the same probe boot
- `ro.bootimage.build.uuid` stayed at the stock value during the same probe boot
- after restoring stock `init_boot`, `ro.product.bootimage.name` immediately returned to `mustang`

Build-machine cycle summary:

- `~/expose-build/images/pixel-init-boot-prop-probe-ro.product.bootimage.name-20260413T182431Z.summary.txt`

Live result for `ro.bootimage.build.tags`:

- the probe returned to Android
- the post-boot evidence bundle at `20260413T182636Z` retained the full `ro.bootimage.*` / `ro.product.bootimage.*` property family
- `ro.bootimage.build.tags` in Android changed to `releaze-keys`
- `ro.product.bootimage.brand` stayed at the stock value `google` during the same probe boot
- `ro.bootimage.build.uuid` stayed at the stock value during the same probe boot
- after restoring stock `init_boot`, `ro.bootimage.build.tags` immediately returned to `release-keys`

Build-machine cycle summary:

- `~/expose-build/images/pixel-init-boot-prop-probe-ro.bootimage.build.tags-20260413T182623Z.summary.txt`

The next three runner-driven live probes continued the same-length sweep again:

- `ro.product.bootimage.model=Qixel 10 Pro XL`
- `ro.bootimage.build.type=uzer`
- `ro.bootimage.build.version.release_or_codename=17`

Live result for `ro.product.bootimage.model`:

- the probe returned to Android
- the post-boot evidence bundle at `20260413T183104Z` retained the full `ro.bootimage.*` / `ro.product.bootimage.*` property family
- `ro.product.bootimage.model` in Android changed to `Qixel 10 Pro XL`
- `ro.product.bootimage.brand` stayed at the stock value `google` during the same probe boot
- `ro.bootimage.build.uuid` stayed at the stock value during the same probe boot
- after restoring stock `init_boot`, `ro.product.bootimage.model` immediately returned to `Pixel 10 Pro XL`

Build-machine cycle summary:

- `~/expose-build/images/pixel-init-boot-prop-probe-ro.product.bootimage.model-20260413T183050Z.summary.txt`

Live result for `ro.bootimage.build.type`:

- the probe returned to Android
- the post-boot evidence bundle at `20260413T183238Z` retained the full `ro.bootimage.*` / `ro.product.bootimage.*` property family
- `ro.bootimage.build.type` in Android changed to `uzer`
- `ro.product.bootimage.brand` stayed at the stock value `google` during the same probe boot
- `ro.bootimage.build.uuid` stayed at the stock value during the same probe boot
- after restoring stock `init_boot`, `ro.bootimage.build.type` immediately returned to `user`

Build-machine cycle summary:

- `~/expose-build/images/pixel-init-boot-prop-probe-ro.bootimage.build.type-20260413T183225Z.summary.txt`

Live result for `ro.bootimage.build.version.release_or_codename`:

- the probe returned to Android
- the post-boot evidence bundle at `20260413T183430Z` retained the full `ro.bootimage.*` / `ro.product.bootimage.*` property family
- `ro.bootimage.build.version.release_or_codename` in Android changed to `17`
- `ro.product.bootimage.brand` stayed at the stock value `google` during the same probe boot
- `ro.bootimage.build.uuid` stayed at the stock value during the same probe boot
- after restoring stock `init_boot`, `ro.bootimage.build.version.release_or_codename` immediately returned to `16`

Build-machine cycle summary:

- `~/expose-build/images/pixel-init-boot-prop-probe-ro.bootimage.build.version.release_or_codename-20260413T183416Z.summary.txt`

The next three runner-driven live probes continued the build-version sweep:

- `ro.bootimage.build.version.release=17`
- `ro.bootimage.build.version.sdk=37`
- `ro.bootimage.build.version.sdk_full=36.2`

Live result for `ro.bootimage.build.version.release`:

- the probe returned to Android
- the post-boot evidence bundle at `20260413T183800Z` retained the full `ro.bootimage.*` / `ro.product.bootimage.*` property family
- `ro.bootimage.build.version.release` in Android changed to `17`
- `ro.product.bootimage.brand` stayed at the stock value `google` during the same probe boot
- `ro.bootimage.build.uuid` stayed at the stock value during the same probe boot
- after restoring stock `init_boot`, `ro.bootimage.build.version.release` immediately returned to `16`

Build-machine cycle summary:

- `~/expose-build/images/pixel-init-boot-prop-probe-ro.bootimage.build.version.release-20260413T183746Z.summary.txt`

Live result for `ro.bootimage.build.version.sdk`:

- the probe returned to Android
- the post-boot evidence bundle at `20260413T183948Z` retained the full `ro.bootimage.*` / `ro.product.bootimage.*` property family
- `ro.bootimage.build.version.sdk` in Android changed to `37`
- `ro.product.bootimage.brand` stayed at the stock value `google` during the same probe boot
- `ro.bootimage.build.uuid` stayed at the stock value during the same probe boot
- after restoring stock `init_boot`, `ro.bootimage.build.version.sdk` immediately returned to `36`

Build-machine cycle summary:

- `~/expose-build/images/pixel-init-boot-prop-probe-ro.bootimage.build.version.sdk-20260413T183935Z.summary.txt`

Live result for `ro.bootimage.build.version.sdk_full`:

- the probe returned to Android
- the post-boot evidence bundle at `20260413T184133Z` retained the full `ro.bootimage.*` / `ro.product.bootimage.*` property family
- `ro.bootimage.build.version.sdk_full` in Android changed to `36.2`
- `ro.product.bootimage.brand` stayed at the stock value `google` during the same probe boot
- `ro.bootimage.build.uuid` stayed at the stock value during the same probe boot
- after restoring stock `init_boot`, `ro.bootimage.build.version.sdk_full` immediately returned to `36.1`

Build-machine cycle summary:

- `~/expose-build/images/pixel-init-boot-prop-probe-ro.bootimage.build.version.sdk_full-20260413T184120Z.summary.txt`

The next three runner-driven live probes continued the same-length build-family sweep:

- `ro.bootimage.build.date.utc=1773135300`
- `ro.bootimage.build.date=Wed Apr 11 08:17:18 UTC 2027`
- `ro.bootimage.build.fingerprint=google/musxang/mustang:16/CP1A.260405.005/15001963:user/release-keys`

Live result for `ro.bootimage.build.date.utc`:

- the probe returned to Android
- the post-boot evidence bundle at `20260413T184641Z` retained the full `ro.bootimage.*` / `ro.product.bootimage.*` property family
- `ro.bootimage.build.date.utc` in Android changed to `1773135300`
- `ro.product.bootimage.brand` stayed at the stock value `google` during the same probe boot
- `ro.bootimage.build.uuid` stayed at the stock value during the same probe boot
- after restoring stock `init_boot`, `ro.bootimage.build.date.utc` immediately returned to `1773134299`

Build-machine cycle summary:

- `~/expose-build/images/pixel-init-boot-prop-probe-ro.bootimage.build.date.utc-20260413T184627Z.summary.txt`

Live result for `ro.bootimage.build.date`:

- the probe returned to Android
- the post-boot evidence bundle at `20260413T184832Z` retained the full `ro.bootimage.*` / `ro.product.bootimage.*` property family
- `ro.bootimage.build.date` in Android changed to `Wed Apr 11 08:17:18 UTC 2027`
- `ro.product.bootimage.brand` stayed at the stock value `google` during the same probe boot
- `ro.bootimage.build.uuid` stayed at the stock value during the same probe boot
- after restoring stock `init_boot`, `ro.bootimage.build.date` immediately returned to `Tue Mar 10 09:18:19 UTC 2026`

Build-machine cycle summary:

- `~/expose-build/images/pixel-init-boot-prop-probe-ro.bootimage.build.date-20260413T184819Z.summary.txt`

Live result for `ro.bootimage.build.fingerprint`:

- the probe returned to Android
- the post-boot evidence bundle at `20260413T185019Z` retained the full `ro.bootimage.*` / `ro.product.bootimage.*` property family
- `ro.bootimage.build.fingerprint` in Android changed to `google/musxang/mustang:16/CP1A.260405.005/15001963:user/release-keys`
- `ro.product.bootimage.brand` stayed at the stock value `google` during the same probe boot
- `ro.bootimage.build.uuid` stayed at the stock value during the same probe boot
- after restoring stock `init_boot`, `ro.bootimage.build.fingerprint` immediately returned to `google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys`

Build-machine cycle summary:

- `~/expose-build/images/pixel-init-boot-prop-probe-ro.bootimage.build.fingerprint-20260413T185006Z.summary.txt`

That completes the preserved stock `system/etc/ramdisk/build.prop` accounting on this device:

- the stock file contains only 22 live property lines
- 17 of those lines belong to the now-proven `ro.bootimage.*` / `ro.product.bootimage.*` breadcrumb set
- the remaining 5 lines are the `ro.product.*_for_attestation` family
- static image inspection shows that all 5 attestation keys also appear in later partition images: `product.img`, `system.img`, `system_ext.img`, `vendor.img`, `vendor_dlkm.img`, and `system_dlkm.img`
- there are therefore no untested same-file breadcrumb candidates left in the preserved ramdisk `build.prop` path

The next static pass also tightened the remaining `init_boot` surface:

- outside `build.prop`, the stock ramdisk is very small: `init`, a handful of `system/bin/*` helpers, device nodes, and one stock rc file at `system/etc/init/snapuserd.rc`
- that stock rc file defines only two `snapuserd` services and one `on property:init.svc.snapuserd=stopped` action that sets `snapuserd.ready=false`
- a normal unlocked Android boot on this device currently exposes no `snapuserd`-related properties in `getprop`
- so `snapuserd.rc` is not an obvious always-on breadcrumb path for normal boot testing

Two additional live controls narrowed that remaining surface further without changing boot behavior:

- a comment-only mutation of the existing ramdisk `system/etc/init/snapuserd.rc`
- a passive marker-file injection under `debug_ramdisk/`
- a passive marker-file injection under `second_stage_resources/`

Live result for the existing-stock-rc comment probe:

- the probe returned to Android
- the post-boot evidence bundle at `20260413T200658Z` still contained the stock `system/etc/init/snapuserd.rc` contents with no injected comment
- the live `/system/etc/init/snapuserd.rc` file also read back as stock during and after the probe cycle
- after restoring stock `init_boot`, the phone returned to Android cleanly

Build-machine cycle summary:

- `~/expose-build/images/pixel-init-boot-snapuserd-rc-comment-probe-20260413T200645Z.summary.txt`

Live result for the `debug_ramdisk` marker-file probe:

- the probe returned to Android
- the post-boot evidence bundle at `20260413T201030Z` showed `/debug_ramdisk` still present but empty
- `/debug_ramdisk/expose-probe.txt` did **not** exist during the probe boot
- `/second_stage_resources` also remained empty during that same probe boot
- after restoring stock `init_boot`, the phone returned to Android cleanly

Build-machine cycle summary:

- `~/expose-build/images/pixel-init-boot-ramdisk-file-probe-debug_ramdisk-expose-probe.txt-20260413T201016Z.summary.txt`

Live result for the `second_stage_resources` marker-file probe:

- the probe returned to Android
- the post-boot evidence bundle at `20260413T201242Z` showed `/second_stage_resources` still present but empty
- `/second_stage_resources/expose-probe.txt` did **not** exist during the probe boot
- `/debug_ramdisk` also remained empty during that same probe boot
- after restoring stock `init_boot`, the phone returned to Android cleanly

Build-machine cycle summary:

- `~/expose-build/images/pixel-init-boot-ramdisk-file-probe-second_stage_resources-expose-probe.txt-20260413T201229Z.summary.txt`

Those three controls materially tighten the boundary again:

- the visible live `system/etc/init/snapuserd.rc` file is not a straightforward persisted view of the ramdisk copy for this probe path
- the visible empty `/debug_ramdisk` and `/second_stage_resources` directories are not straightforward persisted file breadcrumb surfaces either
- the remaining viable `init_boot` breadcrumb path on this Pixel is still the preserved ramdisk `build.prop` property family, not passive filesystem residue

One further live control tested whether an existing stock rc action would survive if paired with a proven `build.prop` breadcrumb in the same `init_boot` image:

- mutate `ro.bootimage.build.id` from `CP1A.260405.005` to `CP1A.260405.006`
- at the same time, mutate the existing `system/etc/init/snapuserd.rc` action from `setprop snapuserd.ready false` to `setprop snapuserd.ready true`

Live result for that combined rc-action probe:

- the probe returned to Android
- the post-boot evidence bundle at `20260413T202339Z` showed `[ro.bootimage.build.id]: [CP1A.260405.006]`, so the `init_boot` image definitely took effect
- `snapuserd.ready` was still absent from Android during that same probe boot
- the captured live `system/etc/init/snapuserd.rc` tail still read back as stock `setprop snapuserd.ready false`
- after restoring stock `init_boot`, `ro.bootimage.build.id` immediately returned to `CP1A.260405.005` and `snapuserd.ready` remained absent

Build-machine cycle summary:

- `~/expose-build/images/pixel-init-boot-rc-action-probe-ro.bootimage.build.id-20260413T202326Z.summary.txt`

That materially tightens the boundary one more step:

- even an active mutation of the existing stock `snapuserd.rc` action did not surface into Android on a normal boot
- the proven breadcrumb remains the ramdisk `build.prop` property family, not the visible live rc file or its action result

At that point the source-level explanation also lined up with the hardware results:

- `first_stage_init.cpp` mounts fresh tmpfs instances on `/debug_ramdisk` and `/second_stage_resources`
- that same first-stage code explicitly copies only `/system/etc/ramdisk/build.prop` into `GetRamdiskPropForSecondStage()`
- it only copies files into `/debug_ramdisk` when `/force_debuggable` is present, and even then only the special debug-ramdisk files used by that path
- `property_service.cpp` later loads the preserved ramdisk property file from second-stage resources before loading the partition `build.prop` files
- the init README says second-stage init loads `/system/etc/init/hw/init.rc` and then the partition init trees `/{system,system_ext,vendor,odm,product}/etc/init/`

That gives the cleanest current explanation for the Pixel results:

- the preserved `build.prop` breadcrumb family works because AOSP explicitly copies and loads that file across the first-stage / second-stage boundary
- the empty live `/debug_ramdisk` and `/second_stage_resources` directories are expected because they are fresh tmpfs mountpoints, not generic pass-through views of the boot ramdisk
- the live `/system/etc/init/snapuserd.rc` file is best understood as system-partition content parsed by second-stage init, not as a generic preserved view of the `init_boot` copy
- so the repeated negative `snapuserd.rc`, `debug_ramdisk`, and `second_stage_resources` probes are consistent with platform design rather than an unexplained Pixel-specific quirk

Staged-image and live-device inspection then tightened that one step further:

- the unpacked stock `init_boot.img` ramdisk contains both `system/etc/init/snapuserd.rc` and `system/etc/ramdisk/build.prop`
- the unpacked stock `system.img` also contains `/etc/init/snapuserd.rc`, and its contents are byte-for-byte identical to the ramdisk copy (`sha256=3a6966f87823b2726a231e7244adf78ad91d581bf4e8b1580630ebb82cc6c498`)
- none of the other staged later-partition images checked here (`system_ext`, `product`, `vendor`, `vendor_dlkm`, `system_dlkm`) exposed `/etc/init/snapuserd.rc`
- the live phone on a normal Android boot exposes `/system/etc/init/snapuserd.rc` with that same stock checksum, but `/system/etc/ramdisk/build.prop` is absent, `/second_stage_resources/system/etc/ramdisk/build.prop` is absent, and `/second_stage_resources` remains empty
- the live root filesystem is mounted from a dm-backed ext4 block device on `/`, which matches normal system-as-root Android rather than a preserved first-stage tmpfs view

That image-backed cross-check strengthens the interpretation:

- the visible runtime `snapuserd.rc` file now has a straightforward stock-system explanation, not just an inference from failed mutation probes
- the preserved ramdisk `build.prop` path is still clearly active because its properties survive into Android, but it is consumed internally rather than left behind as a readable runtime file
- the surviving durable `init_boot` breadcrumb channel on this Pixel is therefore the ramdisk property family, not a generic visible file surface from the `init_boot` filesystem

One further stock-image inventory check narrowed the candidate surface again:

- the extracted stock `init_boot` ramdisk has only five regular files: `/init`, `/system/bin/snapuserd_ramdisk`, `/system/bin/toolbox_ramdisk`, `/system/etc/init/snapuserd.rc`, and `/system/etc/ramdisk/build.prop`
- in staged `system.img`, `/init` is also present, `/etc/init/snapuserd.rc` is present, but `/system/bin/snapuserd_ramdisk`, `/system/bin/toolbox_ramdisk`, `/system/etc/ramdisk/build.prop`, and `/etc/ramdisk/build.prop` are absent
- on the live phone after a normal boot, `/system/bin/snapuserd_ramdisk`, `/system/bin/toolbox_ramdisk`, and `/system/etc/ramdisk/build.prop` are all absent, while `/system/etc/init/snapuserd.rc` remains visible with the stock contents

That leaves a very narrow practical boundary for future work:

- the visible steady-state filesystem has no surviving ramdisk-only helper binaries to tag
- the visible steady-state filesystem has no surviving readable ramdisk `build.prop` file to tag
- the only stock `init_boot` artifact currently proven to survive into Android in a durable way is the property family loaded from that preserved ramdisk `build.prop`

## First-Stage Init and Ramdisk Helper Analysis

To make the next stock-analysis step reproducible, I added:

- `./scripts/analyze-pixel-10-pro-xl-init-boot-stock-components.sh`

and ran it on the Linux build machine against the staged `CP1A.260405.005` bundle. Summary artifact:

- `~/expose-build/images/pixel-init-boot-stock-component-analysis-20260413T204933Z/summary.txt`

That stock-component pass tightened the boundary again:

- the ramdisk `/init` and the system `/bin/init` are different binaries
- the ramdisk copy is statically linked (`sha256=01ad8c850f97b12d44b9a47d5b570631398a130a5725b5f95e7c7e502d9716eb`)
- the system copy is a dynamically linked PIE (`sha256=42164fa5d35b9ffd0e1630aa3058659d8082e4f26e6d7f6b9cd39012e4fea81e`)
- both binaries still carry strings for `/debug_ramdisk`, `/second_stage_resources`, and `/system/etc/ramdisk/build.prop`
- only the ramdisk `/init` references `/system/bin/snapuserd_ramdisk`; the system `/bin/init` does not
- the ramdisk `/init` contains no `toolbox_ramdisk` reference at all
- the extracted ramdisk symlink layout maps `snapuserd -> snapuserd_ramdisk` and `getevent,getprop,modprobe,setprop,start,stop -> toolbox_ramdisk`
- the ramdisk `snapuserd_ramdisk` and the system `/system/bin/snapuserd` are also different binaries (`sha256=68f394dbb3bb6a0ee64df38d245d27928aeda2c0a98ac3c2be9b6e0157eccc46` vs. `sha256=5f9e75d6319698c66b5be30e1a13a82b233bd0d8b5ab59186a8ee39dae1faf2f`), but their strings both point at snapshot / merge / proxy handoff logic

That matches the platform-side explanation already hinted at by AOSP source:

- `snapuserd_transition.cpp` exists specifically to keep `snapuserd` alive across the first-stage to second-stage / SELinux transition
- the stock strings in the ramdisk `/init` line up with that path: `"/system/bin/snapuserd_ramdisk"`, `"/first_stage_ramdisk/system/bin/snapuserd"`, and the various `snapuserd` transition messages are all present together

The live device state also matters here:

- the current normal boot still reports `ro.virtual_ab.enabled=true` and `ro.virtual_ab.userspace.snapshots.enabled=true`
- but the current normal boot exposes no `snapuserd.ready` property and no visible snapshot-merge state in `getprop`

That shifts the likely remaining stock-path candidates:

- `toolbox_ramdisk` is best understood as a ramdisk applet host for the symlinked helper commands, not as an always-on init-consumed control surface
- `snapuserd_ramdisk` is the only clearly init-consumed ramdisk-only helper left, but it now looks state-dependent on virtual A/B snapshot activity rather than a normal steady-state boot path
- the only proven always-on durable breadcrumb channel from stock `init_boot` on this Pixel remains the property family loaded from ramdisk `build.prop`

The next fastest normal-boot breadcrumb attempt then reused the working wrapper path, but with a side effect that should have been easier to observe than file writes or `/dev/kmsg`:

- I added `WRAPPER_MODE=deferred-debug-prop-with-build-prop` to `build-pixel-10-pro-xl-init-boot-probe-image.sh`
- that mode keeps the proven ramdisk `build.prop` control path, but also installs a BusyBox-backed `/init` wrapper that backgrounds a shell loop and repeatedly calls `/system/bin/setprop debug.expose.init_boot <probe-tag>` until property_service should be reachable
- I also added `./scripts/run-pixel-10-pro-xl-init-boot-debug-prop-probe.sh` to build, flash, capture evidence, restore stock, and summarize the result

Before running it, I confirmed on the live phone that:

- `debug.expose.test` can be set and read back successfully from a normal `adb shell`
- `/system/bin/setprop` resolves to the stock `toolbox` path on the running device
- by contrast, `sys.expose.test` and `persist.debug.expose.test` did not read back, so `debug.expose.*` was the safest custom property family for this probe

Live result for that BusyBox-backed debug-property probe:

- build-machine summary: `~/expose-build/images/pixel-init-boot-debug-prop-probe-debug.expose.init_boot-20260414T054324Z.summary.txt`
- probe evidence: `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T054337Z`
- the probe returned to Android cleanly
- the control property still survived during the probe boot as `[ro.bootimage.build.id]: [CP1A.260405.006]`
- the custom property `[debug.expose.init_boot]: [...]` never appeared in the probe evidence bundle
- after restoring stock `init_boot`, `ro.bootimage.build.id` returned to `CP1A.260405.005` and `debug.expose.init_boot` was empty again

That materially tightens the observability boundary again:

- the BusyBox-backed wrapper path is still viable enough to boot back to Android when paired with the proven ramdisk-property control
- but even a delayed custom-property side effect did not leave a durable Android-visible breadcrumb
- so the blocker is no longer just "can we modify something durable from stock `init_boot`?" but "can any wrapper-side work survive and surface into steady-state Android at all on a normal boot?"

## BusyBox Wrapper Process Proof On Normal Boot

The next normal-boot probe kept the same proven ramdisk-property control but simplified the wrapper side effect even further:

- I added `WRAPPER_MODE=linger-busybox-ps-with-build-prop` to `build-pixel-10-pro-xl-init-boot-probe-image.sh`
- that mode changes `ro.bootimage.build.id` to `CP1A.260405.006`, backgrounds `/bin/busybox sleep 180`, and then immediately `exec`s the stock `/init`
- I also added `./scripts/run-pixel-10-pro-xl-init-boot-busybox-ps-probe.sh` to build, flash, capture evidence, restore stock, and summarize the result

The key live runs were:

- `~/expose-build/images/pixel-init-boot-busybox-ps-probe-ro.bootimage.build.id-20260414T055425Z.summary.txt`
- `~/expose-build/images/pixel-init-boot-busybox-ps-probe-ro.bootimage.build.id-20260414T060001Z.summary.txt`

Those runs both returned to Android cleanly, preserved the control property as:

- `[ro.bootimage.build.id]: [CP1A.260405.006]`

and their raw evidence bundles showed a live BusyBox process in Android `ps` output:

- `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T055438Z/ps-all.txt`
- `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T060015Z/ps-all.txt`
- representative line: `root           146     1       2620   1280 0                   0 S busybox`

That is the first direct proof on this Pixel that wrapper-side BusyBox work survives into an early adb-visible part of a normal Android boot. The project no longer has to infer wrapper execution only from indirect boot success or from the ramdisk-property control path; it now has a direct Android-visible BusyBox process proof.

The negative results still matter:

- the earlier deferred custom-property probe did not surface `debug.expose.init_boot`
- no `/data/local/tmp` marker-file path has survived yet

So the boundary is now sharper:

- BusyBox execution from the `init_boot` wrapper is proven
- durable Android-visible side effects from that BusyBox process are still unproven
- the next work should focus on what that surviving process is actually allowed to do, not on whether it runs at all

The next capability-focused rerun kept the same known-good image shape and captured BusyBox-specific `/proc` state directly:

- build-machine summary: `~/expose-build/images/pixel-init-boot-busybox-ps-probe-ro.bootimage.build.id-20260414T062920Z.summary.txt`
- probe evidence: `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T062934Z`
- the probe again returned to Android cleanly and preserved `[ro.bootimage.build.id]: [CP1A.260405.006]`
- the live BusyBox process appeared as `PID=151`, `PPID=1`
- `/proc/151/attr/current` reported `u:r:kernel:s0`
- `/proc/151/status` reported `Uid: 0 0 0 0`, `Gid: 0 0 0 0`, and broad capability masks including `CapEff: 000001ffffffffff`
- reading `/proc/151/exe` from a normal `adb shell` failed with `Permission denied`

That materially sharpens the explanation for the earlier failures. The wrapper-side BusyBox process is not surviving as an ordinary Android daemon domain; it is surviving as a kernel-domain process. This is an inference from the SELinux and `/proc` evidence, but it is the best current explanation for why:

- the process can survive visibly in `ps`
- yet the earlier `debug.expose.init_boot` property write never surfaced
- and earlier `/data/local/tmp` marker-file attempts also failed

The execution question is therefore answered more strongly now:

- BusyBox runs
- it survives into an early adb-visible post-boot window
- but its surviving security context appears mismatched with the Android-facing side effects we first tried

That shifted the next work to a kernel-domain-compatible breadcrumb attempt rather than another Android-facing side effect.

The next environment comparison tightened the timing boundary further. On the same wrapper path:

- the early wrapper-side BusyBox child and its parent shell both saw a `rootfs`-based mount view that still exposed `/first_stage_ramdisk`
- the parent shell process identified itself as `init`
- a normal post-boot `adb shell` on the same phone instead ran as `u:r:shell:s0`, `Uid=2000`, `Gid=2000`, with `/` on the regular dm-7 system mount rather than on `rootfs`

So the BusyBox proof is real, but it belongs to a different runtime environment than a normal settled Android shell.

The next probe therefore added `WRAPPER_MODE=linger-busybox-kmsg-with-build-prop`:

- it kept the same proven `ro.bootimage.build.id=CP1A.260405.006` ramdisk-property control
- it delayed for 20 seconds inside the wrapper-side helper path
- it attempted to write `EXPOSE-INITBOOT: busybox lingering kmsg marker ...` to `/dev/kmsg`
- it then `exec`'d into a lingering BusyBox sleep so the process would still be visible in Android `ps`

Initial live result for that delayed-kmsg probe:

- build-machine summary: `~/expose-build/images/pixel-init-boot-busybox-kmsg-probe-ro.bootimage.build.id-20260414T101931Z.summary.txt`
- probe evidence: `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T101945Z`
- the probe again returned to Android cleanly and preserved `[ro.bootimage.build.id]: [CP1A.260405.006]`
- the live BusyBox process appeared as `PID=146`, `PPID=145`
- `/proc/146/attr/current` still reported `u:r:kernel:s0`
- `/proc/146/status` still reported broad capability masks including `CapEff: 000001ffffffffff`
- no tagged `EXPOSE-INITBOOT` line appeared in either `logcat -b kernel` or the full `logcat` bundle

That first delayed-kmsg capture turned out to be too early to validate a side effect that was intentionally delayed by 20 seconds. The runner has since been corrected to wait for a real post-boot observation window before collecting evidence, so the early capture is still valid for process-shape evidence but not as a decisive delayed-kmsg negative.

The next shared-filesystem breadcrumb attempt therefore moved to `/tmp` and kept the same wrapper shape:

- I added `WRAPPER_MODE=linger-busybox-tmp-marker-with-build-prop` to `build-pixel-10-pro-xl-init-boot-probe-image.sh`
- that mode keeps the same proven `ro.bootimage.build.id=CP1A.260405.006` ramdisk-property control, waits 20 seconds, attempts to write `/tmp/expose-initboot-busybox-marker.txt`, and then `exec`'s into a lingering BusyBox sleep
- I also added `./scripts/run-pixel-10-pro-xl-init-boot-busybox-tmp-probe.sh` to build, flash, wait for `sys.boot_completed=1` plus a short settle window, capture evidence, restore stock, and summarize the result

Corrected live result for that `/tmp` marker probe:

- build-machine summary: `~/expose-build/images/pixel-init-boot-busybox-tmp-probe-ro.bootimage.build.id-20260414T103838Z.summary.txt`
- probe evidence: `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T103936Z`
- the probe again returned to Android cleanly and preserved `[ro.bootimage.build.id]: [CP1A.260405.006]`
- by the later `boot_completed+5s` capture point, there was no longer a live BusyBox process in `ps`
- `/tmp/expose-initboot-busybox-marker.txt` did not exist in the probe evidence bundle

That changes the boundary in a more specific way:

- wrapper-side BusyBox execution is proven in an early adb-visible post-boot window
- it is not yet proven to survive until fully settled Android
- neither `/tmp` nor the earlier Android-facing side effects has produced a durable breadcrumb there

That was a clean negative result for the delayed `/tmp` helper shape, but it was not the final answer on BusyBox lifetime. The next step used a dedicated two-point lifecycle runner on the simpler known-good linger path:

- I added `./scripts/run-pixel-10-pro-xl-init-boot-busybox-lifecycle-probe.sh`
- it reuses `WRAPPER_MODE=linger-busybox-ps-with-build-prop`
- it captures once as soon as adb is reachable and again after `sys.boot_completed=1` plus a short settle window

Lifecycle result for that simpler linger path:

- build-machine summary: `~/expose-build/images/pixel-init-boot-busybox-lifecycle-probe-ro.bootimage.build.id-20260414T110945Z.summary.txt`
- early evidence: `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T111038Z`
- late evidence: `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T111047Z`
- the probe again returned to Android cleanly and preserved `[ro.bootimage.build.id]: [CP1A.260405.006]`
- the first capture already had `boot_completed=1` and `proc_uptime=26.02`
- the later capture had `boot_completed=1` and `proc_uptime=35.05`
- the same BusyBox PID `149` with parent PID `1` was still present in both captures

That changes the boundary again, but in a more useful way:

- the basic immediate `linger-busybox-ps-with-build-prop` path really does survive into settled Android on this Pixel
- the earlier no-BusyBox late result is therefore specific to the delayed `/tmp` marker wrapper shape rather than to generic post-boot reaping of BusyBox
- even apparently shared surfaces such as `/tmp` are still not producing a durable breadcrumb there
- the next likely explanation is now shape-specific rather than global: the delayed helper path, its intermediate shell, or the delayed side-effect block is the thing that fails before the marker appears

The next shape-isolation probe then removed the write entirely and kept only the delay:

- I added `./scripts/run-pixel-10-pro-xl-init-boot-busybox-delayed-lifecycle-probe.sh`
- it reuses the same two-point lifecycle capture logic but swaps in `WRAPPER_MODE=linger-busybox-delayed-ps-with-build-prop`
- that delayed wrapper performs no marker write at all; it only sleeps 20 seconds and then `exec`'s into `/bin/busybox sleep 180`

Delayed-no-write lifecycle result:

- build-machine summary: `~/expose-build/images/pixel-init-boot-busybox-lifecycle-probe-linger-busybox-delayed-ps-with-build-prop-ro.bootimage.build.id-20260414T111556Z.summary.txt`
- early evidence: `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T111714Z`
- late evidence: `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T111722Z`
- the probe again returned to Android cleanly and preserved `[ro.bootimage.build.id]: [CP1A.260405.006]`
- the first observation window timed out after `boot_completed=1` without ever seeing BusyBox
- neither the early nor the late capture showed any live `busybox` process

That isolates the failure more sharply:

- the delayed helper shape itself is enough to lose BusyBox before either capture point
- the `/tmp` marker write was not the thing killing the process
- the next likely culprit is the delayed helper's intermediate shell lifetime or some other effect of postponing the final `exec /bin/busybox sleep`

The next control removed the wrapper subshell from that hypothesis too:

- I added `./scripts/run-pixel-10-pro-xl-init-boot-busybox-helper-delayed-lifecycle-probe.sh`
- it reuses the same two-point lifecycle capture logic but swaps in `WRAPPER_MODE=linger-busybox-helper-delayed-ps-with-build-prop`
- that helper-delayed wrapper backgrounds a real executable at `/bin/expose-delayed-linger`, which sleeps 20 seconds and then `exec`'s into `/bin/busybox sleep 180`

Helper-delayed lifecycle result:

- build-machine summary: `~/expose-build/images/pixel-init-boot-busybox-lifecycle-probe-linger-busybox-helper-delayed-ps-with-build-prop-ro.bootimage.build.id-20260414T112437Z.summary.txt`
- early evidence: `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T112555Z`
- late evidence: `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T112603Z`
- the probe again returned to Android cleanly and preserved `[ro.bootimage.build.id]: [CP1A.260405.006]`
- neither the early nor the late capture showed any live `busybox` process

That narrows the boundary again:

- the wrapper subshell is not the main culprit
- both delayed shapes fail the same way
- the thing that kills survival is therefore not the `/tmp` write and not just the wrapper's shell syntax; it is some effect of postponing the final BusyBox linger by roughly 20 seconds into a later boot phase

The next threshold checks tightened that result further on the same helper-indirection path:

- with `BUSYBOX_HELPER_DELAY_SECONDS=1`, the run at `~/expose-build/images/pixel-init-boot-busybox-lifecycle-probe-linger-busybox-helper-delayed-ps-with-build-prop-ro.bootimage.build.id-20260414T120451Z.summary.txt` again returned to Android and preserved `[ro.bootimage.build.id]: [CP1A.260405.006]`, but neither `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T120610Z` nor `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T120619Z` showed any live `busybox` process
- with `BUSYBOX_HELPER_DELAY_SECONDS=0`, the run at `~/expose-build/images/pixel-init-boot-busybox-lifecycle-probe-linger-busybox-helper-delayed-ps-with-build-prop-ro.bootimage.build.id-20260414T120731Z.summary.txt` also preserved the control property, but again neither `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T120849Z` nor `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T120856Z` showed any live `busybox` process

That is the strongest current isolation result:

- direct backgrounding of `/bin/busybox sleep 180` survives into settled Android
- any shell/helper indirection before the final BusyBox linger appears to break survival
- the cliff is therefore not "any nonzero delay"; it is closer to "do not insert an intermediate helper path if you want the linger process to survive"

The next control removed the shell interpreter from that helper path too:

- I added `WRAPPER_MODE=linger-busybox-elf-helper-delayed-ps-with-build-prop` to `build-pixel-10-pro-xl-init-boot-probe-image.sh`
- that mode compiles a tiny static AArch64 ELF helper at `/bin/expose-delayed-linger`
- the helper does only `sleep(delay)` and then `exec("/bin/busybox", "busybox", "sleep", "180", ...)`
- I added `./scripts/run-pixel-10-pro-xl-init-boot-busybox-elf-helper-delayed-lifecycle-probe.sh`
- it reuses the same two-point lifecycle capture logic while swapping in that native helper path

Native-ELF helper lifecycle results:

- with `BUSYBOX_HELPER_DELAY_SECONDS=0`, the run at `~/expose-build/images/pixel-init-boot-busybox-lifecycle-probe-linger-busybox-elf-helper-delayed-ps-with-build-prop-ro.bootimage.build.id-20260414T212254Z.summary.txt` returned to Android, preserved `[ro.bootimage.build.id]: [CP1A.260405.006]`, and captured the same BusyBox PID `148` in both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T212413Z` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T212423Z`
- with `BUSYBOX_HELPER_DELAY_SECONDS=20`, the run at `~/expose-build/images/pixel-init-boot-busybox-lifecycle-probe-linger-busybox-elf-helper-delayed-ps-with-build-prop-ro.bootimage.build.id-20260414T212541Z.summary.txt` again preserved the control property, but neither `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T212659Z` nor `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T212707Z` showed any live `busybox` process
- with `BUSYBOX_HELPER_DELAY_SECONDS=1`, the run at `~/expose-build/images/pixel-init-boot-busybox-lifecycle-probe-linger-busybox-elf-helper-delayed-ps-with-build-prop-ro.bootimage.build.id-20260414T212813Z.summary.txt` again preserved the control property, but neither `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T212931Z` nor `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T212940Z` showed any live `busybox` process

That changes the interpretation in a useful way:

- the shell interpreter was part of the earlier failure surface, but not the whole thing
- a custom static native AArch64 helper can survive on this Pixel if it immediately hands off into the known-good BusyBox linger
- once that same native helper defers by even `1s`, the later BusyBox linger again disappears before either capture point

The next control removed the BusyBox handoff entirely:

- I added `WRAPPER_MODE=linger-native-elf-ps-with-build-prop` to `build-pixel-10-pro-xl-init-boot-probe-image.sh`
- that mode compiles a tiny static AArch64 binary at `/bin/expose-native-linger`
- the native linger process does only `sleep(delay); sleep(180); return 0`
- I added `./scripts/run-pixel-10-pro-xl-init-boot-native-linger-lifecycle-probe.sh`
- I generalized the lifecycle runner and evidence collector so they can watch an arbitrary target process rather than only `busybox`

Native linger lifecycle results:

- with `NATIVE_LINGER_DELAY_SECONDS=0`, the run at `~/expose-build/images/pixel-init-boot-native-linger-lifecycle-probe-linger-native-elf-ps-with-build-prop-ro.bootimage.build.id-20260415T011202Z.summary.txt` returned to Android, preserved `[ro.bootimage.build.id]: [CP1A.260405.006]`, and captured `expose-native-linger` itself as PID `129`, parent PID `1`, in both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T011235Z` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T011300Z`
- with `NATIVE_LINGER_DELAY_SECONDS=1`, the run at `~/expose-build/images/pixel-init-boot-native-linger-lifecycle-probe-linger-native-elf-ps-with-build-prop-ro.bootimage.build.id-20260415T011403Z.summary.txt` again returned to Android, preserved the control property, and captured `expose-native-linger` as PID `137`, parent PID `1`, in both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T011438Z` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T011502Z`
- with `NATIVE_LINGER_DELAY_SECONDS=20`, the run at `~/expose-build/images/pixel-init-boot-native-linger-lifecycle-probe-linger-native-elf-ps-with-build-prop-ro.bootimage.build.id-20260415T011602Z.summary.txt` again returned to Android, preserved the control property, and captured `expose-native-linger` as PID `149`, parent PID `1`, in both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T011636Z` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T011700Z`

That changes the boundary materially:

- later boot-phase delay by itself is not what kills persistence on this Pixel
- a custom native payload survives into settled Android even with `20s` delay
- the earlier cliff is therefore much more specific: delaying the eventual BusyBox handoff loses the later BusyBox process, while a delayed native linger process survives

The right next step after this result is no longer "can our own native payload survive?" It can. The next high-value question is whether that surviving native payload can produce a durable, Android-visible side effect or hand off into something richer than a sleep loop.

The next side-effect probe kept that same image shape but made the native helper self-report filesystem outcomes:

- I kept `WRAPPER_MODE=linger-native-elf-tmp-marker-with-build-prop` and reused `./scripts/run-pixel-10-pro-xl-init-boot-native-tmp-marker-probe.sh`
- I tightened `build-pixel-10-pro-xl-init-boot-probe-image.sh` so the helper now sets its kernel `comm` string to compact states like `enm_init`, `enm_dir_<errno>`, `enm_opn_<errno>`, `enm_wri_<errno>`, `enm_syn_<errno>`, or `enm_ok`
- that let the probe distinguish "marker file absent because ordinary adb shell could not see it" from "marker file absent because the helper itself failed before or during create"

Filesystem-result probe sequence:

- the first instrumented `/tmp` run at `~/expose-build/images/pixel-init-boot-native-tmp-marker-probe-linger-native-elf-tmp-marker-with-build-prop-ro.bootimage.build.id-20260415T013619Z.summary.txt` again returned to Android, preserved `[ro.bootimage.build.id]: [CP1A.260405.006]`, kept `expose-native-marker` alive as PID `145` in both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T013653Z` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T013717Z`, and ended with `Name:\tenm_opn_2`
- I then tightened the same helper to `stat()` the parent directory before `open()`, reran the same `/tmp` path at `~/expose-build/images/pixel-init-boot-native-tmp-marker-probe-linger-native-elf-tmp-marker-with-build-prop-ro.bootimage.build.id-20260415T014026Z.summary.txt`, and the late evidence bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T014124Z` ended with the stronger result `Name:\tenm_dir_2`
- that means the parent directory lookup itself returned `ENOENT` before the helper even attempted `open("/tmp/expose-native-linger-marker.txt", ...)`
- the important mismatch is that the same evidence bundle still showed `/tmp` mounted for that surviving process as `tmpfs /tmp rw,seclabel` in `native-marker-proc-mountinfo.txt`
- the same pattern held for `/metadata`: the run at `~/expose-build/images/pixel-init-boot-native-tmp-marker-probe-linger-native-elf-tmp-marker-with-build-prop-ro.bootimage.build.id-20260415T014314Z.summary.txt` preserved the control property and kept the helper alive, but its late evidence bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T014413Z` again ended with `Name:\tenm_dir_2` even though `native-marker-proc-mountinfo.txt` there still showed `/metadata` mounted rw from `/dev/block/sda10`
- `/dev` behaved the same way rather than like `/`: the run at `~/expose-build/images/pixel-init-boot-native-tmp-marker-probe-linger-native-elf-tmp-marker-with-build-prop-ro.bootimage.build.id-20260415T020639Z.summary.txt` kept the helper alive and preserved the control property, but its late bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T020737Z` ended with `Name:\tenm_dir_2` even though `native-marker-proc-mountinfo.txt` there showed `/dev` mounted rw as `tmpfs`
- `/bin` behaved the same way too: the run at `~/expose-build/images/pixel-init-boot-native-tmp-marker-probe-linger-native-elf-tmp-marker-with-build-prop-ro.bootimage.build.id-20260415T020922Z.summary.txt` again preserved the control property and kept the helper alive, but its late bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T021021Z` still ended with `Name:\tenm_dir_2`
- the root-path control at `~/expose-build/images/pixel-init-boot-native-tmp-marker-probe-linger-native-elf-tmp-marker-with-build-prop-ro.bootimage.build.id-20260415T014547Z.summary.txt` changed the failure mode: targeting `/.expose-native-marker.txt` kept the helper alive as PID `145`, and the late bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T014645Z` ended with `Name:\tenm_opn_13`
- `enm_opn_13` means the helper's parent directory lookup for `/` succeeded, but `open()` on the top-level rootfs path failed with `EACCES`
- the final alias check against `/first_stage_ramdisk/expose-native-marker.txt` at `~/expose-build/images/pixel-init-boot-native-tmp-marker-probe-linger-native-elf-tmp-marker-with-build-prop-ro.bootimage.build.id-20260415T021141Z.summary.txt` also preserved the control property and kept the helper alive, and its late bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T021240Z` ended with `Name:\tenm_opn_13`
- that means `/first_stage_ramdisk` is a reachable alias in the helper's lookup world, but creating new files there still fails later with `EACCES`

That new sequence materially tightens the runtime model:

- the surviving native payload is not simply "unable to write anywhere"
- instead, it appears to live in a rootfs-centered lookup world where `/` and `/first_stage_ramdisk` resolve, but later Android-visible mountpoints and other child paths such as `/tmp`, `/metadata`, `/dev`, and `/bin` can still appear in `mountinfo` while ordinary path lookup against those mountpoints returns `ENOENT`
- the next side-effect experiments should therefore move away from ordinary file creation and toward non-filesystem effects or rootfs aliases that do not require creating new path entries

The next bridge toward a real custom-userspace handoff was a delayed native stage1->stage2 exec experiment:

- I added `WRAPPER_MODE=handoff-native-elf-ps-with-build-prop` plus `./scripts/run-pixel-10-pro-xl-init-boot-native-handoff-lifecycle-probe.sh`
- that mode backgrounds `/bin/expose-native-stage1`, waits `NATIVE_LINGER_DELAY_SECONDS`, then tries to `exec` a second custom native binary as `expose-native-stage2`
- the first run at `~/expose-build/images/pixel-init-boot-native-handoff-lifecycle-probe-handoff-native-elf-ps-with-build-prop-ro.bootimage.build.id-20260415T030316Z.summary.txt` returned to Android, preserved `[ro.bootimage.build.id]: [CP1A.260405.006]`, and its early bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T030350Z` showed the expected `Name:\tenh1_init`
- the late bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T030414Z` then ended with `Name:\tenh1_ex_2`, which means the delayed `exec("/bin/expose-native-stage2", ...)` failed with `ENOENT`
- I then parameterized the stage2 exec path and reran the same probe with `NATIVE_STAGE2_EXEC_PATH=/first_stage_ramdisk/bin/expose-native-stage2`; the run at `~/expose-build/images/pixel-init-boot-native-handoff-lifecycle-probe-handoff-native-elf-ps-with-build-prop-ro.bootimage.build.id-20260415T030602Z.summary.txt` still ended with `Name:\tenh1_ex_2` in the late bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T030700Z`
- so the later handoff failure was not limited to the prettier Android-looking `/bin` alias; even the rootfs alias still hit `ENOENT` once the delayed stage transition happened

The sharper follow-up then bypassed later pathname lookup entirely:

- I added `WRAPPER_MODE=handoff-native-fexec-ps-with-build-prop` plus `./scripts/run-pixel-10-pro-xl-init-boot-native-fexec-handoff-lifecycle-probe.sh`
- that mode opens stage2 immediately while early path lookup still works, sleeps 20 seconds, then attempts `fexecve` on that already-open file descriptor
- the live run at `~/expose-build/images/pixel-init-boot-native-fexec-handoff-lifecycle-probe-handoff-native-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T030955Z.summary.txt` again returned to Android and preserved `[ro.bootimage.build.id]: [CP1A.260405.006]`
- the early bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T031029Z` showed `Name:\tehf1_wait`, which means the early `open("/bin/expose-native-stage2")` succeeded and stage1 was sleeping on schedule
- the late bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T031054Z` ended with `Name:\tehf1_fx_13`, which means the later `fexecve` itself failed with `EACCES`

That materially changes the interpretation again:

- delayed native stage2 launch is blocked by more than late pathname collapse alone
- path resolution is one blocker for delayed handoff, but it is not the only one
- even with an already-open stage2 file descriptor, the later exec boundary still rejects the second-stage transition with `EACCES`
- the next serious handoff experiments should therefore target the exec boundary itself rather than just path aliases

The immediate and threshold controls then tightened that handoff result further:

- the same pre-opened `fexecve` runner with `NATIVE_LINGER_DELAY_SECONDS=0` at `~/expose-build/images/pixel-init-boot-native-fexec-handoff-lifecycle-probe-handoff-native-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T031958Z.summary.txt` returned to Android, preserved `[ro.bootimage.build.id]: [CP1A.260405.006]`, and showed `expose-native-stage2` alive in both the early bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T032032Z` and the late bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T032057Z`
- that proves the second-stage native handoff itself is viable on this Pixel when it happens immediately
- the 1-second threshold check at `~/expose-build/images/pixel-init-boot-native-fexec-handoff-lifecycle-probe-handoff-native-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T032209Z.summary.txt` then showed `Name:\tehf1_fx_13` in both the early bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T032242Z` and the late bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T032307Z`
- so the exec-time cliff is now sharply bounded: `0s` works, `1s` already fails with `EACCES`

The final filesystem-detachment control then asked whether the backing file itself still mattered:

- I added `WRAPPER_MODE=handoff-native-memfd-ps-with-build-prop` plus `./scripts/run-pixel-10-pro-xl-init-boot-native-memfd-handoff-lifecycle-probe.sh`
- that mode opens and copies stage2 into an anonymous memfd before the delay, sleeps, then attempts delayed `fexecve` on the memfd rather than on the original file
- the live run at `~/expose-build/images/pixel-init-boot-native-memfd-handoff-lifecycle-probe-handoff-native-memfd-ps-with-build-prop-ro.bootimage.build.id-20260415T032620Z.summary.txt` again returned to Android and preserved `[ro.bootimage.build.id]: [CP1A.260405.006]`
- the early bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T032655Z` showed `Name:\tehm1_wait`, which means the source open, stage2 copy, and memfd preparation all succeeded before the delay
- the late bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T032719Z` then ended with `Name:\tehm1_fx_13`, so delayed `fexecve` still failed with `EACCES` even when the second-stage payload lived on an anonymous memfd

That narrows the exec boundary materially:

- the remaining blocker is not just late path resolution
- it is not just the original filesystem-backed stage2 file either
- immediate second-stage native launch works
- but any tested delayed second-stage exec path so far (`1s`, `20s`, file-backed, or memfd-backed) still trips an exec-time `EACCES` boundary

The delayed self-reexec control then removed the "distinct stage2 payload" variable:

- I added `WRAPPER_MODE=handoff-native-self-fexec-ps-with-build-prop` plus `./scripts/run-pixel-10-pro-xl-init-boot-native-self-fexec-lifecycle-probe.sh`
- that mode opens `/bin/expose-native-self-fexec` immediately, sleeps 20 seconds, then attempts `fexecve` back into that same already-open binary with an environment marker that switches it into its post-exec stage
- the live run at `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T040416Z.summary.txt` again returned to Android and preserved `[ro.bootimage.build.id]: [CP1A.260405.006]`
- the early bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T040450Z` showed `Name:\tehs1_wait`, which means the self-binary open succeeded and stage1 reached the delayed handoff point
- the late bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T040514Z` then ended with `Name:\tehs1_fx_13`, so the later delayed self-`fexecve` also failed with `EACCES`

That changes the interpretation in the useful way:

- the delayed exec boundary is no longer specific to switching into a distinct second-stage payload
- even a delayed re-exec of the same already-open binary still trips the same exec-time `EACCES` result
- the next explanation has to live at a more general delayed-exec policy boundary, not in stage2 pathname, backing-file, or "different program" effects

The millisecond-threshold follow-up then tightened that delayed-exec boundary materially:

- I extended the self-`fexecve` path to accept `NATIVE_LINGER_DELAY_MILLISECONDS`, using `nanosleep()` inside the generated helper, while leaving the existing second-based interface intact for the older probes
- the `100 ms` run at `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T053942Z.summary.txt` again returned to Android, preserved `[ro.bootimage.build.id]: [CP1A.260405.006]`, and both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T054016Z/native-self-fexec-proc-status.txt` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T054041Z/native-self-fexec-proc-status.txt` showed `Name:\tehs2_live`
- the `500 ms` run at `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T054147Z.summary.txt` behaved the same way: both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T054221Z/native-self-fexec-proc-status.txt` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T054245Z/native-self-fexec-proc-status.txt` showed `Name:\tehs2_live`
- the `700 ms` run at `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T054830Z.summary.txt` tightened that further: both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T054904Z/native-self-fexec-proc-status.txt` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T054928Z/native-self-fexec-proc-status.txt` still showed `Name:\tehs2_live`
- the `750 ms` run at `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T060353Z.summary.txt` tightened that again: both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T060428Z/native-self-fexec-proc-status.txt` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T060452Z/native-self-fexec-proc-status.txt` still showed `Name:\tehs2_live`
- the `775 ms` run at `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T060543Z.summary.txt` also still succeeded: both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T060616Z/native-self-fexec-proc-status.txt` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T060640Z/native-self-fexec-proc-status.txt` showed `Name:\tehs2_live`
- the first `790 ms` run at `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T062014Z.summary.txt` unexpectedly failed, with both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T062047Z/native-self-fexec-proc-status.txt` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T062112Z/native-self-fexec-proc-status.txt` showing `Name:\tehs1_fx_13`
- the `795 ms` run at `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T062218Z.summary.txt` then succeeded, with both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T062252Z/native-self-fexec-proc-status.txt` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T062317Z/native-self-fexec-proc-status.txt` showing `Name:\tehs2_live`
- the rerun at `790 ms` in `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T062420Z.summary.txt` also succeeded, with both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T062454Z/native-self-fexec-proc-status.txt` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T062518Z/native-self-fexec-proc-status.txt` showing `Name:\tehs2_live`
- the `800 ms` run at `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T055018Z.summary.txt` still remains the first consistent failure point: both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T055051Z/native-self-fexec-proc-status.txt` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T055116Z/native-self-fexec-proc-status.txt` showed `Name:\tehs1_fx_13`

That leaves the delayed-exec boundary in a much better place:

- delayed self-`fexecve` still works at `100 ms`
- delayed self-`fexecve` still works at `500 ms`
- delayed self-`fexecve` still works at `700 ms`
- delayed self-`fexecve` still works at `750 ms`
- delayed self-`fexecve` still works at `775 ms`
- delayed self-`fexecve` still works at `795 ms`
- delayed self-`fexecve` already fails at `800 ms`
- one `790 ms` run failed while a rerun at the same nominal delay succeeded
- so the current exec-time cliff sits right below `800 ms`, with observable run-to-run jitter in the high-`700 ms` range rather than a perfectly monotonic threshold

Toolchain inspection on the Ubuntu build machine then tightened the interpretation before the next hardware runs:

- disassembling `fexecve.o` from `$(aarch64-linux-gnu-gcc -print-file-name=libc.a)` showed that this glibc first issues raw syscall `281` in the exact `execveat(fd, "", argv, envp, AT_EMPTY_PATH)` shape and only falls back to `__fd_to_filename` + `__execve` if that first call returns `ENOSYS`
- that means the delayed self-`fexecve` failure cannot be explained purely as "glibc always converts to /proc/self/fd and execves the path" on this host toolchain

The next hardware controls then separated the raw `execveat` and explicit procfd path from each other:

- I added `WRAPPER_MODE=handoff-native-self-execveat-ps-with-build-prop` plus `./scripts/run-pixel-10-pro-xl-init-boot-native-self-execveat-lifecycle-probe.sh`
- that mode opens `/bin/expose-native-self-execveat` immediately, sleeps for the configured millisecond delay, and then calls raw `execveat(fd, "", argv, envp, AT_EMPTY_PATH)` back into that same already-open binary with the same environment-stage marker used by the self-`fexecve` control
- the `0 ms` control run at `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T063516Z.summary.txt` again returned to Android and both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T063550Z/native-self-execveat-proc-status.txt` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T063614Z/native-self-execveat-proc-status.txt` showed `Name:\teha2_live`
- the first `800 ms` raw self-`execveat` run at `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T063717Z.summary.txt` also showed `Name:\teha2_live` in both captures
- but the rerun at the same nominal `800 ms` delay in `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T072016Z.summary.txt` failed, with both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T072050Z/native-self-execveat-proc-status.txt` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T072115Z/native-self-execveat-proc-status.txt` showing `Name:\teha1_ex_13`
- the `900 ms`, `950 ms`, and `1000 ms` raw self-`execveat` runs at `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T064216Z.summary.txt`, `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T064421Z.summary.txt`, and `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T063938Z.summary.txt` all failed with `Name:\teha1_ex_13`
- I also added `WRAPPER_MODE=handoff-native-self-proc-fd-ps-with-build-prop` plus `./scripts/run-pixel-10-pro-xl-init-boot-native-self-proc-fd-lifecycle-probe.sh`
- that mode opens `/bin/expose-native-self-proc-fd` immediately, sleeps for the configured millisecond delay, and then calls plain `execve("/proc/self/fd/<fd>", argv, envp)` with the same environment-stage marker
- the `0 ms` procfd control run at `~/expose-build/images/pixel-init-boot-native-self-proc-fd-lifecycle-probe-handoff-native-self-proc-fd-ps-with-build-prop-ro.bootimage.build.id-20260415T071319Z.summary.txt` succeeded cleanly, with both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T071353Z/native-self-proc-fd-proc-status.txt` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T071417Z/native-self-proc-fd-proc-status.txt` showing `Name:\tehp2_live`
- the `800 ms` and `1000 ms` procfd runs at `~/expose-build/images/pixel-init-boot-native-self-proc-fd-lifecycle-probe-handoff-native-self-proc-fd-ps-with-build-prop-ro.bootimage.build.id-20260415T071524Z.summary.txt` and `~/expose-build/images/pixel-init-boot-native-self-proc-fd-lifecycle-probe-handoff-native-self-proc-fd-ps-with-build-prop-ro.bootimage.build.id-20260415T071728Z.summary.txt` both failed, with their captured proc states showing `Name:\tehp1_ex_13`

That corrects the earlier over-interpretation:

- the `800 ms` region is not a clean stable bypass for raw `execveat`; raw self-`execveat` now has both a success and a failure at that same nominal delay
- explicit procfd `execve("/proc/self/fd/N")` is not a rescue path; it already fails at `800 ms`
- the present useful boundary is therefore broader and more honest: delayed self-`fexecve` works through at least `795 ms` and fails by `800 ms`; raw self-`execveat(AT_EMPTY_PATH)` is also unstable at `800 ms` and definitely fails by `900 ms`; explicit procfd `execve` fails at `800 ms`

The next repeated-sweep step then answered whether raw self-`execveat` really has any stable success band around that edge:

- both `790 ms` repeats at `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T074521Z.summary.txt` and `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T074716Z.summary.txt` failed with `Name:\teha1_ex_13` in both early and late captures
- three fresh `800 ms` repeats at `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T074910Z.summary.txt`, `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T075104Z.summary.txt`, and `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T075259Z.summary.txt` also all failed with `Name:\teha1_ex_13`
- both `810 ms` repeats at `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T075454Z.summary.txt` and `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T075649Z.summary.txt` failed the same way

That makes the practical reading stronger:

- the earlier raw-`execveat` `800 ms` success is best treated as an outlier rather than as a stable pass point
- on repeated fresh runs, raw self-`execveat(AT_EMPTY_PATH)` is failing throughout the whole `790-810 ms` region
- the next meaningful threshold question is therefore lower than `790 ms`, not higher than `800 ms`

The next lower-threshold sweep then tightened that lower band:

- the two `760 ms` runs at `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T080338Z.summary.txt` and `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T080533Z.summary.txt` split, with the first failing at `Name:\teha1_ex_13` and the second succeeding at `Name:\teha2_live`
- both `770 ms` runs at `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T080728Z.summary.txt` and `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T080923Z.summary.txt` succeeded with `Name:\teha2_live`
- the `775 ms` band is mixed: `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T081529Z.summary.txt` failed with `Name:\teha1_ex_13`, while `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T081724Z.summary.txt` and `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T081917Z.summary.txt` both succeeded with `Name:\teha2_live`
- the `780 ms` band is also mixed: `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T081118Z.summary.txt` succeeded with `Name:\teha2_live`, while `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T081313Z.summary.txt` failed with `Name:\teha1_ex_13`

That leaves the threshold in the most useful current form:

- `770 ms` is the only clean repeated-success point so far
- `775-780 ms` are mixed rather than stable
- `790+ ms` is repeated failure
- the remaining instability question now sits between `770 ms` and `780 ms`, not above `790 ms`

This probe cycle also exposed a host-side safety issue. The Ubuntu build machine had a second handset attached (`serial=00339362A000940`, `product=FroggerPro`), and one early unqualified `fastboot getvar` call latched onto the wrong device before any flash occurred. To prevent that from recurring:

- `./scripts/fastboot-flash-active-init-boot.sh` now refuses to guess if a fastboot-visible device exists and neither `FASTBOOT_SERIAL` nor `ANDROID_SERIAL` is set
- the same helper now uses `FASTBOOT_SERIAL="${FASTBOOT_SERIAL:-$ANDROID_SERIAL}"` and can enforce `EXPECTED_FASTBOOT_PRODUCT=mustang`
- Pixel probe runners now call `./scripts/fastboot-flash-pixel-10-pro-xl-init-boot.sh`, which wraps the generic helper with the explicit `--i-understand-edl-risk` flag and `mustang` product pinning so Pixel restore no longer inherits the Nothing-phone defaults

That host-side hardening is part of the operational result, not just cleanup: once reversible boot work starts happening on a shared lab host, serial-pinned fastboot is mandatory rather than optional.

## Stock Access Constraints

The stock user build exposed enough information for Phase 0 orientation, but not everything:

What worked:

- `adb shell getprop`
- `adb shell dumpsys display`
- `adb shell dumpsys SurfaceFlinger`
- `adb shell wm size`
- `adb shell wm density`
- `adb shell getevent -lp`
- `adb shell service list`
- filtered `adb logcat -b all -d`
- `fastboot getvar all`

What did not work cleanly from the stock user build:

- `/proc/cmdline`
- recursive `/proc/device-tree` listing
- `/proc/device-tree/model`
- `/proc/device-tree/compatible`
- the probed DRM mode file path `/sys/class/drm/card0-DSI-1/modes`

Practical implication: the Pixel Phase 0 path can capture a lot without unlock, but board-description details still need either a different extraction path, deeper stock image inspection, or a later probe environment.

## AVB and Custom-Key Evidence Status

The locked bootloader capture showed normal AVB-related state such as:

- `avb-hastree-error-mode: restart`
- `secure: yes`
- `secure-boot: PRODUCTION`
- `unlocked: no`

It did **not** surface direct evidence of `avb_custom_key` or an equivalent variable in either the locked-state or unlocked-state `fastboot getvar all` captures.

This should be recorded as:

- custom AVB key evidence from current fastboot captures: `unclear`

That is consistent with LLP 0105's rule not to plan around custom-key support until the device has been inspected more directly after unlock.

## Operational Implications For Phase 0

1. The Phase 0 stock-capture scripts are viable on this device as written.
2. A locked bootloader round-trip into fastboot and back to Android is already proven.
3. The Pixel boot chain definitely includes `boot`, `init_boot`, `vendor_boot`, `vendor_kernel_boot`, `dtbo`, `vbmeta*`, and `pvmfw` as first-class restore concerns.
4. The archived local factory bundle is good enough for inspection and script validation, but not good enough to trust as the active restore target.
5. The current official `CP1A.260405.005` bundle is now staged and full-SHA-verified, and should replace the old archived bundle as the default restore candidate.
6. Because that bundle is newer than the current phone firmware, the first restore proof should be treated as a deliberate stock update / restore event rather than as a same-build round-trip.
7. Bootloader unlock itself is now proven on this unit.
8. The first Android Flash Tool restore proof is now proven on this unit.
9. The current known-good stock baseline for this phone is `CP1A.260405.005`, locked, green, slot `_b`, with bootloader `deepspace-16.4-14791471` and baseband `g5400i-251201-260127-B-14784805`.
10. The first transient `fastboot boot` probe is proven reversible on this unit, but a blind `mkbootimg` repack fell back to fastboot until the AVB footer path was understood.
11. `fastboot boot` of the untouched staged stock `boot.img` does return to Android on this unit, so the transient-boot transport path itself is viable.
12. Current Pixel `boot.img` repacks built with `mkbootimg` alone are not viable on this unit because they drop the stock image's trailing AVB/footer material.
13. A footer-aware repack using an unsigned AVB hash footer with the stock partition size, rollback index, salt, and `com.android.build.boot.*` properties returns cleanly to Android on this unit.
14. A footer-aware cmdline probe using that same AVB recipe produces a recoverable breadcrumb in runtime `/proc/cmdline` with no persistent partition writes.
15. A footer-aware `boot.img` ramdisk swap plus `rdinit=/init` still does not show evidence that the custom ramdisk's `/init` executed, despite the cmdline change surviving into runtime Android.
16. A footer-aware exact-stock `init_boot` repack also returns to Android on this unit, so the current `init_boot` repack path is viable when the stock ramdisk is preserved under `fakeroot`.
17. A minimal shell-wrapper `init_boot` probe that immediately `exec`s the stock `/init` also returns to Android, so shell-wrapper handoff itself is viable on this device.
18. The more aggressive `init_boot` wrapper still falls back to fastboot even after device-node preservation is fixed, so the failure boundary is in the wrapper's extra mounts / background work rather than in the repack machinery.
19. Even the working minimal `init_boot` wrapper still does not leave a durable `EXPOSE-INITBOOT` breadcrumb in captured Android evidence.
20. `deferred-kmsg` and `deferred-data-marker` wrapper variants also return to Android, but still do not leave durable breadcrumbs.
21. An rc-injection `init_boot` image that keeps stock `/init` and adds `system/etc/init/expose-initboot-marker.rc` also returns to Android.
22. The rc-injection image really does contain the added rc file, but neither a normal run nor a pre-seeded-marker control caused the expected `/data/local/tmp` marker update.
23. The current blocker is therefore no longer image construction or safe bootability; it is understanding what observability hook stock Pixel init will actually honor from this repacked `init_boot` ramdisk.
24. A comment-only mutation of `system/etc/ramdisk/build.prop` returns to Android and leaves the full `ro.bootimage.*` / `ro.product.bootimage.*` property family intact.
25. The earlier disappearing-bootimage-property result was caused by the builder rewriting `system/etc/ramdisk/build.prop` with mode `0664` instead of the stock `0644`.
26. After preserving the stock file mode on rewrite, an in-place same-length replacement of `ro.bootimage.build.uuid` returns to Android, keeps the full bootimage-property family intact, and surfaces the modified uuid value in Android.
27. Later partition `build.prop` files in `product`, `system_ext`, `vendor`, `vendor_dlkm`, and `system_dlkm` also carry the attestation properties, so those values are expected to override the ramdisk copy.
28. After preserving the stock file mode on rewrite, changing `ro.product.brand_for_attestation` to `foogle` returns to Android and keeps the bootimage-property family intact, but the runtime attestation property still reads back as stock `google`, matching that later-partition override model.
29. After preserving the stock file mode on rewrite, changing `ro.product.bootimage.brand` to `foogle` returns to Android, keeps the full bootimage-property family intact, and surfaces the modified bootimage-brand value in Android, so the durable breadcrumb set includes at least one `ro.product.bootimage.*` key as well as `ro.bootimage.build.uuid`.
30. The dedicated property-probe runner now automates the full build/flash/capture/restore cycle for these narrow `init_boot` experiments and can cache official AOSP `avbtool.py` locally when the host PATH does not provide `avbtool`.
31. After preserving the stock file mode on rewrite, changing `ro.product.bootimage.device` to `musxang` returns to Android, keeps the full bootimage-property family intact, and surfaces the modified bootimage-device value in Android while sibling `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` remain stock during that same probe boot.
32. After preserving the stock file mode on rewrite, changing `ro.bootimage.build.version.incremental` to `15001964` returns to Android, keeps the full bootimage-property family intact, and surfaces the modified bootimage build-version value in Android while sibling `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` remain stock during that same probe boot.
33. After preserving the stock file mode on rewrite, changing `ro.product.bootimage.manufacturer` to `Foogle` returns to Android, keeps the full bootimage-property family intact, and surfaces the modified bootimage-manufacturer value in Android while sibling `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` remain stock during that same probe boot.
34. After preserving the stock file mode on rewrite, changing `ro.bootimage.build.id` to `CP1A.260405.006` returns to Android, keeps the full bootimage-property family intact, and surfaces the modified bootimage build-id value in Android while sibling `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` remain stock during that same probe boot.
35. After preserving the stock file mode on rewrite, changing `ro.product.bootimage.name` to `mustxng` returns to Android, keeps the full bootimage-property family intact, and surfaces the modified bootimage-name value in Android while sibling `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` remain stock during that same probe boot.
36. After preserving the stock file mode on rewrite, changing `ro.bootimage.build.tags` to `releaze-keys` returns to Android, keeps the full bootimage-property family intact, and surfaces the modified bootimage build-tags value in Android while sibling `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` remain stock during that same probe boot.
37. After preserving the stock file mode on rewrite, changing `ro.product.bootimage.model` to `Qixel 10 Pro XL` returns to Android, keeps the full bootimage-property family intact, and surfaces the modified bootimage-model value in Android while sibling `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` remain stock during that same probe boot.
38. After preserving the stock file mode on rewrite, changing `ro.bootimage.build.type` to `uzer` returns to Android, keeps the full bootimage-property family intact, and surfaces the modified bootimage build-type value in Android while sibling `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` remain stock during that same probe boot.
39. After preserving the stock file mode on rewrite, changing `ro.bootimage.build.version.release_or_codename` to `17` returns to Android, keeps the full bootimage-property family intact, and surfaces the modified bootimage release-or-codename value in Android while sibling `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` remain stock during that same probe boot.
40. After preserving the stock file mode on rewrite, changing `ro.bootimage.build.version.release` to `17` returns to Android, keeps the full bootimage-property family intact, and surfaces the modified bootimage release value in Android while sibling `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` remain stock during that same probe boot.
41. After preserving the stock file mode on rewrite, changing `ro.bootimage.build.version.sdk` to `37` returns to Android, keeps the full bootimage-property family intact, and surfaces the modified bootimage sdk value in Android while sibling `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` remain stock during that same probe boot.
42. After preserving the stock file mode on rewrite, changing `ro.bootimage.build.version.sdk_full` to `36.2` returns to Android, keeps the full bootimage-property family intact, and surfaces the modified bootimage sdk-full value in Android while sibling `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` remain stock during that same probe boot.
43. After preserving the stock file mode on rewrite, changing `ro.bootimage.build.date.utc` to `1773135300` returns to Android, keeps the full bootimage-property family intact, and surfaces the modified bootimage build-date-utc value in Android while sibling `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` remain stock during that same probe boot.
44. After preserving the stock file mode on rewrite, changing `ro.bootimage.build.date` to `Wed Apr 11 08:17:18 UTC 2027` returns to Android, keeps the full bootimage-property family intact, and surfaces the modified bootimage build-date value in Android while sibling `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` remain stock during that same probe boot.
45. After preserving the stock file mode on rewrite, changing `ro.bootimage.build.fingerprint` to `google/musxang/mustang:16/CP1A.260405.005/15001963:user/release-keys` returns to Android, keeps the full bootimage-property family intact, and surfaces the modified bootimage fingerprint value in Android while sibling `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` remain stock during that same probe boot.
46. The preserved stock `system/etc/ramdisk/build.prop` path is now fully accounted for on this device: the 17 `ro.bootimage.*` / `ro.product.bootimage.*` lines are all proven Android-visible breadcrumbs, while the remaining 5 `ro.product.*_for_attestation` lines also appear in later partition images and are therefore not useful as durable `init_boot` breadcrumbs.
47. Outside `build.prop`, the stock `init_boot` ramdisk is minimal and its only stock rc file is `system/etc/init/snapuserd.rc`; because normal boots on this device expose no `snapuserd` properties in `getprop`, that rc path is not an obvious always-on breadcrumb channel.
48. A comment-only mutation of the existing ramdisk `system/etc/init/snapuserd.rc` returns to Android, but the live `/system/etc/init/snapuserd.rc` file still reads back as stock with no injected comment, so that visible file is not a straightforward persisted view of the ramdisk copy for this probe path.
49. A passive marker-file injection at `/debug_ramdisk/expose-probe.txt` returns to Android, but the file does not exist during the probe boot and `/debug_ramdisk` remains empty in captured evidence.
50. A passive marker-file injection at `/second_stage_resources/expose-probe.txt` also returns to Android, but the file does not exist during the probe boot and `/second_stage_resources` remains empty in captured evidence.
51. A combined probe that changes `ro.bootimage.build.id` to `CP1A.260405.006` and also flips the existing `snapuserd.rc` action from `setprop snapuserd.ready false` to `setprop snapuserd.ready true` returns to Android, and the build-id breadcrumb survives, but `snapuserd.ready` remains absent and the captured live `snapuserd.rc` tail still reads back as stock `setprop snapuserd.ready false`.
52. AOSP source now explains the above boundary directly: first-stage init creates fresh tmpfs mountpoints at `/debug_ramdisk` and `/second_stage_resources`, explicitly copies only the ramdisk `build.prop` into second-stage resources, and second-stage init later parses the partition init trees, so the surviving `init_boot` breadcrumb surface on this Pixel is the preserved ramdisk property file, not passive filesystem residue or the visible live `/system/etc/init/snapuserd.rc`.
53. Staged-image and live-device inspection support that same conclusion directly: the stock `init_boot` ramdisk contains both `system/etc/init/snapuserd.rc` and `system/etc/ramdisk/build.prop`, but stock `system.img` also contains `/etc/init/snapuserd.rc` with identical contents while the live phone exposes only `/system/etc/init/snapuserd.rc` and not the ramdisk `build.prop` file or a populated `/second_stage_resources`, so the visible runtime rc file belongs to normal system-as-root Android while the durable surviving `init_boot` breadcrumb remains the internally consumed ramdisk property family.
54. The stock `init_boot` regular-file inventory is only `/init`, `/system/bin/snapuserd_ramdisk`, `/system/bin/toolbox_ramdisk`, `/system/etc/init/snapuserd.rc`, and `/system/etc/ramdisk/build.prop`; of those, the two ramdisk helper binaries and the ramdisk `build.prop` path are absent from both staged `system.img` and the live phone after a normal boot, which leaves the internally loaded property family as the only currently proven durable `init_boot` artifact that survives into Android.
55. A reproducible stock-component pass now exists at `./scripts/analyze-pixel-10-pro-xl-init-boot-stock-components.sh`, and the run at `~/expose-build/images/pixel-init-boot-stock-component-analysis-20260413T204933Z/summary.txt` shows the ramdisk `/init` and the system `/bin/init` are different binaries: the ramdisk copy is statically linked, the system copy is a dynamically linked PIE, and both still carry the `debug_ramdisk` / `second_stage_resources` / ramdisk-`build.prop` strings.
56. That same stock-component pass shows only the ramdisk `/init` references `/system/bin/snapuserd_ramdisk`, while it contains no `toolbox_ramdisk` reference at all; the ramdisk symlink layout maps `snapuserd -> snapuserd_ramdisk` and the shell-like helper applets to `toolbox_ramdisk`.
57. The ramdisk `snapuserd_ramdisk` and the system `/system/bin/snapuserd` are distinct binaries, but both carry snapshot / merge / proxy handoff strings, which matches AOSP’s dedicated `snapuserd` transition path across the first-stage / second-stage boundary.
58. On the current normal boot, `ro.virtual_ab.enabled=true` and `ro.virtual_ab.userspace.snapshots.enabled=true`, but no `snapuserd.ready` property or other visible snapshot-merge state appears in `getprop`, so `snapuserd_ramdisk` now looks like a state-dependent first-stage helper rather than an always-on normal-boot breadcrumb surface.
59. A new `WRAPPER_MODE=deferred-debug-prop-with-build-prop` probe keeps the proven ramdisk `build.prop` control and backgrounds a BusyBox-backed shell loop that repeatedly calls `/system/bin/setprop debug.expose.init_boot <tag>` until property_service should be reachable; the live run at `~/expose-build/images/pixel-init-boot-debug-prop-probe-debug.expose.init_boot-20260414T054324Z.summary.txt` returned to Android and preserved the control property `ro.bootimage.build.id=CP1A.260405.006`, but the custom debug property never appeared in the captured evidence.
60. Because `debug.expose.test` can be set successfully from an ordinary `adb shell` on the same device, that negative result points away from simple property mutability and toward the harder boundary: wrapper-side work itself is still not surfacing durably into steady-state Android on a normal boot, even when the wrapper is otherwise boot-safe.
61. `WRAPPER_MODE=linger-busybox-ps-with-build-prop` is the first direct "BusyBox survives into Android" probe: it keeps the proven ramdisk-property control, backgrounds `/bin/busybox sleep 180`, and immediately hands off to the stock `/init`.
62. The live runs at `~/expose-build/images/pixel-init-boot-busybox-ps-probe-ro.bootimage.build.id-20260414T055425Z.summary.txt` and `~/expose-build/images/pixel-init-boot-busybox-ps-probe-ro.bootimage.build.id-20260414T060001Z.summary.txt` both returned to Android, preserved the control property `ro.bootimage.build.id=CP1A.260405.006`, and captured a live `busybox` process with parent PID `1` in the raw `ps` evidence bundles, proving wrapper-side BusyBox execution in an early adb-visible post-boot window.
63. The normal-boot execution boundary is therefore materially narrower now: wrapper-side BusyBox execution is proven on this Pixel, but durable side effects from that surviving BusyBox process are still unproven.
64. Once the build machine had a second handset attached in fastboot (`serial=00339362A000940`, `product=FroggerPro`), unqualified fastboot commands became unsafe enough to target the wrong device; `./scripts/fastboot-flash-active-init-boot.sh` now refuses to guess when a fastboot target already exists and no serial is pinned, and it can also enforce `EXPECTED_FASTBOOT_PRODUCT=mustang`.
65. The capability-focused rerun at `~/expose-build/images/pixel-init-boot-busybox-ps-probe-ro.bootimage.build.id-20260414T062920Z.summary.txt` again returned to Android, preserved the control property, and captured the BusyBox process as `PID=151`, `PPID=1`, `Uid=0`, `Gid=0`, with `/proc/151/attr/current` reporting `u:r:kernel:s0`.
66. `/proc/151/status` for that same run reported broad capability masks including `CapEff=000001ffffffffff`, while reading `/proc/151/exe` from an ordinary `adb shell` failed with `Permission denied`, which strongly suggests the surviving BusyBox process is not living in a normal Android app / daemon domain.
67. The best current inference is therefore that the earlier `setprop` and `/data/local/tmp` failures are not evidence that BusyBox failed to run; they are evidence that the surviving BusyBox process runs in a kernel-domain context whose allowed interactions differ sharply from ordinary Android userspace.
68. The initial delayed-kmsg probe at `~/expose-build/images/pixel-init-boot-busybox-kmsg-probe-ro.bootimage.build.id-20260414T101931Z.summary.txt` also returned to Android, preserved the control property, and again captured a live BusyBox process in `u:r:kernel:s0`, but that first evidence capture happened too early to validate a side effect that was intentionally delayed by 20 seconds.
69. On that initial delayed-kmsg run, the surviving BusyBox process appeared as `PID=146`, `PPID=145`, which matches the revised wrapper shape where a helper shell survives long enough to hand off into the lingering BusyBox sleep.
70. Process-environment comparison then tightened the boundary further: the early wrapper-side BusyBox child and its parent shell both saw a `rootfs`-based mount view that still exposed `/first_stage_ramdisk`, while a normal post-boot `adb shell` instead ran as `u:r:shell:s0`, `Uid=2000`, `Gid=2000`, with `/` on the regular dm-7 system mount.
71. The corrected `/tmp` marker probe at `~/expose-build/images/pixel-init-boot-busybox-tmp-probe-ro.bootimage.build.id-20260414T103838Z.summary.txt` also returned to Android and preserved the control property, but by the later `boot_completed+5s` capture point in `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T103936Z` there was no longer a live BusyBox process in `ps` and `/tmp/expose-initboot-busybox-marker.txt` did not exist.
72. The two-point lifecycle probe at `~/expose-build/images/pixel-init-boot-busybox-lifecycle-probe-ro.bootimage.build.id-20260414T110945Z.summary.txt` captured the same BusyBox PID `149` with parent PID `1` in both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T111038Z` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T111047Z`, with `boot_completed=1` and `proc_uptime` advancing from `26.02` to `35.05`.
73. The current boundary is therefore tighter in a more useful way: the basic immediate `linger-busybox-ps-with-build-prop` path does survive into settled Android on this Pixel, but the delayed helper variants still lose the process or the breadcrumb before the marker appears, and neither `/tmp` nor the earlier Android-facing side effects has produced a durable breadcrumb there.
74. The delayed-no-write lifecycle probe at `~/expose-build/images/pixel-init-boot-busybox-lifecycle-probe-linger-busybox-delayed-ps-with-build-prop-ro.bootimage.build.id-20260414T111556Z.summary.txt` also returned to Android and preserved the control property, but neither the early evidence bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T111714Z` nor the later bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T111722Z` showed any live BusyBox process.
75. That means the `20s` delayed helper shape itself is enough to lose BusyBox before either capture point, even when no marker write is attempted at all.
76. The helper-delayed lifecycle probe at `~/expose-build/images/pixel-init-boot-busybox-lifecycle-probe-linger-busybox-helper-delayed-ps-with-build-prop-ro.bootimage.build.id-20260414T112437Z.summary.txt` also returned to Android and preserved the control property, but neither the early evidence bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T112555Z` nor the later bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T112603Z` showed any live BusyBox process.
77. That rules out the wrapper subshell as the main culprit: both delayed shapes fail the same way.
78. The native-ELF helper control at `~/expose-build/images/pixel-init-boot-busybox-lifecycle-probe-linger-busybox-elf-helper-delayed-ps-with-build-prop-ro.bootimage.build.id-20260414T212254Z.summary.txt` also returned to Android, preserved the control property, and captured the same BusyBox PID `148` in both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T212413Z` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T212423Z`.
79. That is the first direct proof on this Pixel that a custom static native AArch64 helper can survive this wrapper path, as long as it immediately hands off into the known-good BusyBox linger.
80. The same native-ELF helper then failed with `BUSYBOX_HELPER_DELAY_SECONDS=1` at `~/expose-build/images/pixel-init-boot-busybox-lifecycle-probe-linger-busybox-elf-helper-delayed-ps-with-build-prop-ro.bootimage.build.id-20260414T212813Z.summary.txt` and with `BUSYBOX_HELPER_DELAY_SECONDS=20` at `~/expose-build/images/pixel-init-boot-busybox-lifecycle-probe-linger-busybox-elf-helper-delayed-ps-with-build-prop-ro.bootimage.build.id-20260414T212541Z`; both runs preserved the control property, but neither their early nor late evidence bundles showed any live BusyBox process.
81. The native-linger control at `~/expose-build/images/pixel-init-boot-native-linger-lifecycle-probe-linger-native-elf-ps-with-build-prop-ro.bootimage.build.id-20260415T011202Z.summary.txt` returned to Android, preserved the control property, and captured `expose-native-linger` itself as PID `129`, parent PID `1`, in both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T011235Z` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T011300Z`.
82. The same native linger process also survived with `NATIVE_LINGER_DELAY_SECONDS=1` at `~/expose-build/images/pixel-init-boot-native-linger-lifecycle-probe-linger-native-elf-ps-with-build-prop-ro.bootimage.build.id-20260415T011403Z` and with `NATIVE_LINGER_DELAY_SECONDS=20` at `~/expose-build/images/pixel-init-boot-native-linger-lifecycle-probe-linger-native-elf-ps-with-build-prop-ro.bootimage.build.id-20260415T011602Z`, with the same target process present in both early and late evidence bundles for each run.
83. The current boundary is therefore much more useful than before: later boot-phase delay does not kill persistence in general on this Pixel; a custom native payload survives even with `20s` delay, while the delayed BusyBox-handoff shapes specifically lose the later BusyBox process.
84. The current best next question is therefore no longer "can a custom native binary linger on its own?" It can. The next question is what durable, Android-visible side effect or richer handoff that surviving native payload can perform.
85. The first instrumented native-marker probe at `~/expose-build/images/pixel-init-boot-native-tmp-marker-probe-linger-native-elf-tmp-marker-with-build-prop-ro.bootimage.build.id-20260415T013619Z.summary.txt` kept `expose-native-marker` alive through both capture points and ended with `Name:\tenm_opn_2`, which means the helper reached `open()` on `/tmp/expose-native-linger-marker.txt` and got `ENOENT`.
86. The tightened rerun at `~/expose-build/images/pixel-init-boot-native-tmp-marker-probe-linger-native-elf-tmp-marker-with-build-prop-ro.bootimage.build.id-20260415T014026Z.summary.txt` sharpened that further: the late evidence bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T014124Z` ended with `Name:\tenm_dir_2`, so the helper's own parent-directory lookup against `/tmp` returned `ENOENT` before it even attempted create, despite the same process `mountinfo` showing `/tmp` mounted rw.
87. The `/metadata` path probe at `~/expose-build/images/pixel-init-boot-native-tmp-marker-probe-linger-native-elf-tmp-marker-with-build-prop-ro.bootimage.build.id-20260415T014314Z.summary.txt` ended the same way with `Name:\tenm_dir_2`, even though its late `mountinfo` still showed `/metadata` mounted rw from `/dev/block/sda10`.
88. The `/dev` path probe at `~/expose-build/images/pixel-init-boot-native-tmp-marker-probe-linger-native-elf-tmp-marker-with-build-prop-ro.bootimage.build.id-20260415T020639Z.summary.txt` also ended with `Name:\tenm_dir_2`, so even `/dev` looked like a later unreachable mountpoint from the helper's lookup world rather than like the rootfs itself.
89. The `/bin` path probe at `~/expose-build/images/pixel-init-boot-native-tmp-marker-probe-linger-native-elf-tmp-marker-with-build-prop-ro.bootimage.build.id-20260415T020922Z.summary.txt` ended the same way with `Name:\tenm_dir_2`, so ordinary child-path lookup is not working there either.
90. The root-path control at `~/expose-build/images/pixel-init-boot-native-tmp-marker-probe-linger-native-elf-tmp-marker-with-build-prop-ro.bootimage.build.id-20260415T014547Z.summary.txt` changed the failure mode to `Name:\tenm_opn_13`, proving that `/` itself resolves for the surviving native payload but top-level rootfs file creation fails with `EACCES`.
91. The `/first_stage_ramdisk` alias probe at `~/expose-build/images/pixel-init-boot-native-tmp-marker-probe-linger-native-elf-tmp-marker-with-build-prop-ro.bootimage.build.id-20260415T021141Z.summary.txt` also ended with `Name:\tenm_opn_13`, proving that `/first_stage_ramdisk` resolves like `/` rather than like `/tmp`, `/metadata`, `/dev`, or `/bin`.
92. The current filesystem boundary is therefore tighter than the earlier "marker missing" story: this payload lives in a rootfs-centered lookup world where `/` and `/first_stage_ramdisk` resolve, but child paths such as `/tmp`, `/metadata`, `/dev`, and `/bin` can still appear in `mountinfo` while ordinary path lookup against them returns `ENOENT`.
93. The first delayed native stage1->stage2 handoff probe at `~/expose-build/images/pixel-init-boot-native-handoff-lifecycle-probe-handoff-native-elf-ps-with-build-prop-ro.bootimage.build.id-20260415T030316Z.summary.txt` returned to Android, preserved the control property, and showed the expected stage1 early state, but its late bundle ended with `Name:\tenh1_ex_2`, which means the delayed `exec("/bin/expose-native-stage2", ...)` failed with `ENOENT`.
94. Repointing that same delayed path-based handoff to `NATIVE_STAGE2_EXEC_PATH=/first_stage_ramdisk/bin/expose-native-stage2` at `~/expose-build/images/pixel-init-boot-native-handoff-lifecycle-probe-handoff-native-elf-ps-with-build-prop-ro.bootimage.build.id-20260415T030602Z.summary.txt` still ended with `Name:\tenh1_ex_2`, so late pathname collapse is not specific to the `/bin` alias.
95. The pre-opened handoff control at `~/expose-build/images/pixel-init-boot-native-fexec-handoff-lifecycle-probe-handoff-native-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T030955Z.summary.txt` preserved the control property and showed `Name:\tehf1_wait` in the early bundle, which proves the early open of stage2 succeeded before the delay.
96. That same pre-opened handoff then ended with `Name:\tehf1_fx_13` in the late bundle, which means the later `fexecve` itself failed with `EACCES`.
97. The same pre-opened `fexecve` handoff with `NATIVE_LINGER_DELAY_SECONDS=0` at `~/expose-build/images/pixel-init-boot-native-fexec-handoff-lifecycle-probe-handoff-native-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T031958Z.summary.txt` showed `expose-native-stage2` alive in both early and late bundles, which proves immediate second-stage native launch is viable on this Pixel.
98. The 1-second threshold check at `~/expose-build/images/pixel-init-boot-native-fexec-handoff-lifecycle-probe-handoff-native-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T032209Z.summary.txt` already failed with `Name:\tehf1_fx_13` in both the early and late bundles, so the exec-time cliff appears between `0s` and `1s`.
99. The delayed memfd-backed handoff at `~/expose-build/images/pixel-init-boot-native-memfd-handoff-lifecycle-probe-handoff-native-memfd-ps-with-build-prop-ro.bootimage.build.id-20260415T032620Z.summary.txt` showed `Name:\tehm1_wait` early and `Name:\tehm1_fx_13` late, which means the source open, copy, and memfd preparation all succeeded but the later delayed `fexecve` still failed with `EACCES`.
100. The delayed self-reexec control at `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T040416Z.summary.txt` showed `Name:\tehs1_wait` early and `Name:\tehs1_fx_13` late, which means even delayed self-`fexecve` of the same already-open binary still fails with `EACCES`.
101. The `100 ms` self-`fexecve` threshold run at `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T053942Z.summary.txt` showed `Name:\tehs2_live` in both its early and late `native-self-fexec-proc-status.txt` captures, which proves delayed self-`fexecve` still works at `100 ms`.
102. The `500 ms` self-`fexecve` threshold run at `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T054147Z.summary.txt` also showed `Name:\tehs2_live` in both its early and late `native-self-fexec-proc-status.txt` captures, so the delayed self-reexec path still works at `500 ms`.
103. The `700 ms` self-`fexecve` threshold run at `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T054830Z.summary.txt` also showed `Name:\tehs2_live` in both its early and late `native-self-fexec-proc-status.txt` captures, so the delayed self-reexec path still works at `700 ms`.
104. The `750 ms` self-`fexecve` threshold run at `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T060353Z.summary.txt` also showed `Name:\tehs2_live` in both its early and late `native-self-fexec-proc-status.txt` captures, so the delayed self-reexec path still works at `750 ms`.
105. The `775 ms` self-`fexecve` threshold run at `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T060543Z.summary.txt` also showed `Name:\tehs2_live` in both its early and late `native-self-fexec-proc-status.txt` captures, so the delayed self-reexec path still works at `775 ms`.
106. The first `790 ms` self-`fexecve` threshold run at `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T062014Z.summary.txt` showed `Name:\tehs1_fx_13` in both its early and late `native-self-fexec-proc-status.txt` captures, but a rerun at the same nominal `790 ms` delay in `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T062420Z.summary.txt` showed `Name:\tehs2_live` in both captures.
107. The `795 ms` self-`fexecve` threshold run at `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T062218Z.summary.txt` also showed `Name:\tehs2_live` in both its early and late `native-self-fexec-proc-status.txt` captures.
108. The `800 ms` self-`fexecve` threshold run at `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T055018Z.summary.txt` still showed `Name:\tehs1_fx_13` in both its early and late `native-self-fexec-proc-status.txt` captures, so `800 ms` remains the first consistent failure point.
109. The current handoff boundary is therefore stronger and more useful than the earlier filesystem-only story: immediate second-stage native launch works, delayed self-`fexecve` works through at least `795 ms`, but `800 ms` still fails, and the one failed `790 ms` run means the edge has measurable run-to-run jitter right below the cliff.
110. Disassembling `fexecve.o` from `$(aarch64-linux-gnu-gcc -print-file-name=libc.a)` on the Ubuntu build machine showed that this glibc first issues raw syscall `281` in the exact `execveat(fd, "", argv, envp, AT_EMPTY_PATH)` shape and only falls back to `__fd_to_filename` + `__execve` if that first call returns `ENOSYS`.
111. The raw self-`execveat(AT_EMPTY_PATH)` control at `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T063516Z.summary.txt` showed `Name:\teha2_live` in both the early and late `native-self-execveat-proc-status.txt` captures, which proves the new control itself is viable when the delay is `0 ms`.
112. The first `800 ms` raw self-`execveat(AT_EMPTY_PATH)` run at `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T063717Z.summary.txt` showed `Name:\teha2_live` in both its early and late `native-self-execveat-proc-status.txt` captures, but the rerun at the same nominal delay in `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T072016Z.summary.txt` showed `Name:\teha1_ex_13` in both captures.
113. The `900 ms`, `950 ms`, and `1000 ms` raw self-`execveat(AT_EMPTY_PATH)` runs at `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T064216Z.summary.txt`, `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T064421Z.summary.txt`, and `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T063938Z.summary.txt` all showed `Name:\teha1_ex_13` in both early and late captures.
114. The explicit procfd control at `~/expose-build/images/pixel-init-boot-native-self-proc-fd-lifecycle-probe-handoff-native-self-proc-fd-ps-with-build-prop-ro.bootimage.build.id-20260415T071319Z.summary.txt` showed `Name:\tehp2_live` in both captures at `0 ms`, but the `800 ms` and `1000 ms` procfd runs at `~/expose-build/images/pixel-init-boot-native-self-proc-fd-lifecycle-probe-handoff-native-self-proc-fd-ps-with-build-prop-ro.bootimage.build.id-20260415T071524Z.summary.txt` and `~/expose-build/images/pixel-init-boot-native-self-proc-fd-lifecycle-probe-handoff-native-self-proc-fd-ps-with-build-prop-ro.bootimage.build.id-20260415T071728Z.summary.txt` both showed `Name:\tehp1_ex_13`.
115. The current exec boundary is therefore broader and less clean than the earlier raw-vs-fexec split suggested: delayed self-`fexecve` works through at least `795 ms` and fails by `800 ms`; raw self-`execveat(AT_EMPTY_PATH)` is also unstable at `800 ms` and definitely fails by `900 ms`; explicit procfd `execve` fails at `800 ms`.
116. The repeated raw self-`execveat(AT_EMPTY_PATH)` sweep at `790 ms` and `810 ms` in `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T074521Z.summary.txt`, `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T074716Z.summary.txt`, `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T075454Z.summary.txt`, and `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T075649Z.summary.txt` all showed `Name:\teha1_ex_13` in both early and late captures.
117. Three fresh `800 ms` raw self-`execveat(AT_EMPTY_PATH)` repeats at `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T074910Z.summary.txt`, `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T075104Z.summary.txt`, and `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T075259Z.summary.txt` also all showed `Name:\teha1_ex_13`.
118. The practical raw-`execveat` reading is therefore stronger than before: the earlier `800 ms` success is best treated as an outlier, and on repeated fresh runs raw self-`execveat(AT_EMPTY_PATH)` is failing throughout the whole `790-810 ms` region.
119. The lower-threshold raw self-`execveat(AT_EMPTY_PATH)` pair at `760 ms` in `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T080338Z.summary.txt` and `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T080533Z.summary.txt` split, with one failure (`Name:\teha1_ex_13`) and one success (`Name:\teha2_live`).
120. Both `770 ms` raw self-`execveat(AT_EMPTY_PATH)` runs at `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T080728Z.summary.txt` and `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T080923Z.summary.txt` showed `Name:\teha2_live` in both early and late captures.
121. The `775 ms` raw self-`execveat(AT_EMPTY_PATH)` band is mixed: `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T081529Z.summary.txt` failed with `Name:\teha1_ex_13`, while `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T081724Z.summary.txt` and `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T081917Z.summary.txt` both succeeded with `Name:\teha2_live`.
122. The `780 ms` raw self-`execveat(AT_EMPTY_PATH)` pair is also mixed: `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T081118Z.summary.txt` succeeded with `Name:\teha2_live`, while `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T081313Z.summary.txt` failed with `Name:\teha1_ex_13`.
123. The best current practical threshold is therefore: `770 ms` is the only clean repeated-success point so far; `775-780 ms` are mixed; `790+ ms` is repeated failure.

## Open Questions

1. Why do Android properties and fastboot report different bootloader and baseband versions on this device?
2. Why does Android report slot suffix `_a` while fastboot reports `current-slot: b` during the locked capture?
3. What is the cleanest source of truth for board-description data if stock `/proc/device-tree` access remains permission-gated?
4. Does the device expose a practical custom AVB key enrollment path after unlock, or is the evidence still only implicit?
5. Is there a published Google factory image matching the delivered phone's exact pre-unlock firmware level, or is `CP1A.260405.005` the earliest currently practical official restore target?
6. Why does the unlocked fastboot capture report `slot-unbootable:a: yes`, and is that a transient post-unlock artifact or a stable slot-health fact that matters for restore planning?
7. Which subset of the stock footer metadata is actually essential for the clean Android return path: rollback index, build properties, salt reuse, or some smaller combination?
8. Now that a minimal `init_boot` wrapper boots but still leaves no durable breadcrumb, what is the safest next increment that can produce evidence without reintroducing the aggressive wrapper's failure mode?
9. Why did the minimal wrapper's direct `/dev/kmsg` write fail to survive into captured Android evidence even though the wrapper itself appears to have booted successfully?
10. Why did the injected `system/etc/init/expose-initboot-marker.rc` file, confirmed present in the repacked image, fail to update even a pre-existing marker file on `/data/local/tmp` after `sys.boot_completed=1`?
11. Is the mode-sensitive behavior of the preserved ramdisk `build.prop` enforced by stock `init` itself, by a Pixel-specific patch, or by some later property-loading path?
12. Now that the preserved ramdisk `build.prop` path is fully accounted for, the passive filesystem-residue probes have failed, the first active stock-rc action probe did not surface, AOSP source says those non-property paths are not generically preserved, staged-image plus live-device inspection says the visible runtime `snapuserd.rc` belongs to normal system Android rather than a preserved ramdisk view, stock-component analysis says the only remaining clearly init-consumed ramdisk-only helper is the state-dependent `snapuserd_ramdisk` path, the BusyBox-backed deferred custom-property wrapper still left no durable signal, but the lingering BusyBox probe did prove a live BusyBox process in Android, what side effect is that surviving BusyBox process actually allowed to perform on a normal boot?
13. What SELinux domain, namespace, and filesystem / property permissions does that surviving BusyBox process retain after the stock `/init` handoff, and does that explain the property-setting and marker-file failures?
14. Why do the delayed BusyBox-handoff paths lose the later BusyBox process even though a custom native linger process survives through `boot_completed` with `0s`, `1s`, and `20s` delay? Is the cliff caused by the BusyBox handoff target itself, by an interaction unique to that exec path, or by something about how stock init treats the later BusyBox process tree?
15. Which non-filesystem side effects remain reachable from the surviving native payload now that plain file creation fails in both reachable rootfs aliases (`/`, `/first_stage_ramdisk`) and later-mounted Android-visible paths such as `/tmp`, `/metadata`, `/dev`, and `/bin` resolve as `ENOENT`?
16. What specific exec-time policy or kernel / LSM boundary produces this delayed-exec instability in the `770-780 ms` band on this Pixel, given that `770 ms` is the only clean repeated-success point so far, `775-780 ms` are mixed, and `790+ ms` is repeated failure across delayed self-`fexecve`, explicit procfd `execve`, and repeated raw self-`execveat(AT_EMPTY_PATH)` runs?
