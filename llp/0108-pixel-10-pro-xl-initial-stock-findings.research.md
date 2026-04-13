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
12. Beyond `ro.bootimage.build.uuid`, `ro.bootimage.build.id`, `ro.bootimage.build.tags`, `ro.bootimage.build.version.incremental`, and the now-proven `ro.product.bootimage.brand` / `ro.product.bootimage.device` / `ro.product.bootimage.manufacturer` / `ro.product.bootimage.name` keys, which additional ramdisk-sourced properties can survive later overrides and serve as durable `init_boot` breadcrumbs on this device?
