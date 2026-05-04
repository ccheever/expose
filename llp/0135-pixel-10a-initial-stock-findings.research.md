# LLP 0135: Pixel 10a Initial Stock Findings

**Type:** Research
**Status:** Draft
**Systems:** Hardware, Pixel 10a, D6, Recovery, Device Support
**Author:** Codex
**Date:** 2026-05-03
**Related:** LLP 0108, LLP 0120, LLP 0126, LLP 0134, docs/d6-fleet/lanes/p-lavender.md

## Summary

This document is the admission notebook for the Pixel 10a Lavender lane
(`P-LAVENDER`) in LLP 0134. It is intentionally not yet an Active stock finding:
the attached physical unit has reported its stock Android identity, a locked
bootloader baseline, unlock confirmation, and stock restore proof. It has not
yet passed post-restore Android/bootloader recapture or any phone-side Pixel
10a-specific smoke run.

The immediate job is to turn Pixel 10a from "stock Android ADB-visible on
`build-machine`" into a documented, recoverable D6 experiment lane. Official
Google factory and OTA source URLs are now recorded, and the current-build
factory and OTA images are checksum-staged on `build-machine`; the matching
factory zip is also unpacked into the standard factory-image layout. A
host-side stock `init_boot` component analysis exists for the first staged
bundle. A later bootloader-side capture showed newer fastboot-side
bootloader/baseband versions, so the matching official `CP1A.260405.005`
factory image is now staged too and has passed the guarded restore wrapper.
Host-only Pixel 10a smoke artifacts are now built and staged on the phone host,
but they are not hardware evidence. Until post-restore captures are real
evidence, P-LAVENDER must not run D6 probes, flashing, or destructive storage
work.

## Public Preflight

Official Google factory-image documentation says the factory-image packages are
for restoring Nexus or Pixel devices to their original firmware and that full
OTA sideloading is usually easier and safer for ordinary updates:

- <https://developers.google.com/android/images>
- <https://developers.google.com/android/ota>

The AOSP build-number/codename page retrieved during admission lists Pixel 10
series codenames for `frankel`, `blazer`, `mustang`, and `rango`, but the page
snapshot did not list Pixel 10a in its codename table:

- <https://source.android.com/docs/setup/reference/build-numbers>

After setting the documented DevSite acknowledgement cookie, Google's official
factory and OTA pages list Pixel 10a under codename `stallion`. The pages list
three Android 16 builds as of the 2026-04-07 page revision:

- `BD6A.251031.001.A4`
- `CP1A.260305.018`
- `CP1A.260405.005`

The physical unit's stock Android capture matches the first official build:
this Lavender unit reports product `stallion` and build `BD6A.251031.001.A4`.
The official source table is therefore no longer just a public-report
hypothesis. A local restore proof is still pending.

Official source rows captured for the attached unit's current build:

| Kind | Build | URL | SHA-256 |
| --- | --- | --- | --- |
| Factory | `BD6A.251031.001.A4` | <https://dl.google.com/dl/android/aosp/stallion-bd6a.251031.001.a4-factory-7420a527.zip> | `7420a527d57c9f52192c4d54e0add37ae41c87b3f0f5c468b3c467cfc9c33182` |
| Full OTA | `BD6A.251031.001.A4` | <https://dl.google.com/dl/android/aosp/stallion-ota-bd6a.251031.001.a4-babc6d73.zip> | `babc6d7386f898f76a3502ed0818b5ea607e813d5b088208d4efa637047bcadd` |

Additional official Pixel 10a rows:

| Build | Factory SHA-256 | OTA SHA-256 |
| --- | --- | --- |
| `CP1A.260305.018` | `0967f30d6b1ff3a52b42b13eec6ee437f2ae56a039c47a35cace341a16e6d205` | `c157843ae2a6d5031008efdafed278ceb4662e38c2827751b900f8e1127951ea` |
| `CP1A.260405.005` | `3ad1a9c15f8aaaffa69c985b43858ebdf94198ed04caa8ec99d0047ea9c2bc07` | `0a525a41af41cd1b245f67d6a4c1f2180ac3fdfdbba0a6180f5357a9d987e8ea` |

## Stock Android Capture

Read-only stock Android admission completed on 2026-05-03:

- Evidence path: `/home/ccheever/expose-build/firmware/pixel-10a/stock-state/20260503T233342Z-p-lavender-admission-final`
- Bundle index: `SHA256SUMS` sha256 `a6e08cec255415f2402048bcd524bec1a94ac35749034d018d17bb995747ee99`
- Lane run: `docs/d6-fleet/runs/20260503T232951Z-p-lavender-stock-admission.md`
- Capture script: `scripts/capture-pixel-10a-stock-admission.sh`

## Required Admission Facts

These are empty until captured from P-LAVENDER:

| Fact | Status | Evidence |
| --- | --- | --- |
| Transport serial | `5B281JEA315841` | stock admission capture |
| ADB product/codename | `stallion` | `getprop ro.product.device` |
| Fastboot product | `stallion` | `20260504T002511Z-p-lavender-pre-unlock-locked` |
| Retail model | Pixel 10a | `getprop ro.product.model` |
| Stock build ID | `BD6A.251031.001.A4` | `getprop ro.build.id` |
| Stock fingerprint | `google/stallion/stallion:16/BD6A.251031.001.A4/14430399:user/release-keys` | `getprop ro.build.fingerprint` |
| Active slot | `_a` from Android; `b` from pre-unlock fastboot | Android stock capture; `fastboot getvar current-slot` |
| Bootloader state | locked from Android; `unlocked=no` from pre-unlock fastboot | Android stock capture; `fastboot getvar unlocked` |
| Verified boot state | green from Android | `getprop ro.boot.verifiedbootstate`; bootloader capture pending |
| Flash lock state | `1` from Android | `getprop ro.boot.flash.locked`; bootloader capture pending |
| Baseband | Android capture: `g5400i-250922-251029-B-14352203,g5400i-250922-251029-B-14352203`; pre-unlock fastboot: `g5400i-251201-260127-B-14784805` | Android stock capture; pre-unlock bootloader capture |
| Display size/density | `1080x2424`, density `420` | `wm size`, `wm density`, `dumpsys display` |
| Storage layout | Android by-name capture present | `/dev/block/by-name`; factory-image metadata pending |
| Restore image | `CP1A.260405.005` factory image checksum-staged and unpacked; requirements match fastboot-side bootloader/baseband | `docs/d6-fleet/runs/20260504T002511Z-p-lavender-unlock-restore-attempt.md`; build-machine restore-images and factory-images paths |
| Restore proof | positive wrapper proof; post-restore captures pending | `docs/d6-fleet/runs/20260504T004408Z-p-lavender-stock-restore-proof.md`; restore run `20260504T004408Z` |

Additional stock properties:

- Hardware SKU: `GE1GQ`
- Platform: `zumapro`
- SoC: Google Tensor G4
- GPU properties: `ro.hardware.egl=mali`, `ro.hardware.vulkan=mali`
- Bootloader property: `stallion-16.4-14387552`
- First API level: `35`
- Built-in display: `1080x2424`, 60 Hz / 120 Hz stock modes, display product
  info `staea-00C-00`
- Android by-name storage includes slotted `boot`, `init_boot`,
  `vendor_boot`, `vendor_kernel_boot`, `dtbo`, `pvmfw`, `vbmeta`,
  `vbmeta_system`, and `vbmeta_vendor`, plus unslotted `metadata`, `misc`,
  `super`, and `userdata`

## Admission Run Plan

The first prepared run is:

- `docs/d6-fleet/runs/20260503T232951Z-p-lavender-stock-admission.md`

That run is deliberately limited to transport identity and stock Android
read-only capture. It may list visible transports to discover the pending
serial, but after discovery all target reads must use serial-pinned `adb -s`
or `fastboot -s` commands. It must stop if the Pixel 10a cannot be distinguished
from the other build-machine devices or if the phone requires screen input.

## Restore Notes

Pixel 10a should inherit the Tensor Pixel recovery posture from LLP 0108 and
the Pixel 10 Pro XL recovery ladder only as a starting point:

- fastboot-visible failures are usually recoverable;
- no Qualcomm EDL-style fallback should be assumed;
- Android Flash Tool is the safest first restore proof;
- a local factory-image restore is not the active path until the exact official
  Pixel 10a bundle is staged and checksum-verified.

Official source discovery and current-build checksum staging completed on
2026-05-04:

- Run note: `docs/d6-fleet/runs/20260503T234347Z-p-lavender-official-restore-source.md`
- Build-machine manifest path: `/home/ccheever/expose-build/firmware/pixel-10a/restore-images/20260503T234154Z-official-stallion-bd6a.251031.001.a4`
- Build-machine factory layout: `/home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-bd6a.251031.001.a4-factory-7420a527`
- Status: official source URLs and SHA-256 values recorded; current stock
  factory and full OTA zips fully downloaded and verified against
  `SHA256SUMS.expected` on `build-machine`; the factory zip is unpacked with
  `checksum_status=verified` and `checksum_source=full-sha256`.
- Staged bundle requirements: board `stallion`, bootloader
  `stallion-16.4-14387552`, baseband
  `g5400i-250922-251029-B-14352203`.

No P-LAVENDER custom boot or persistent write is authorized until this document
records bootloader-side facts, unlock transition behavior, and a physical-unit
restore proof.

An attended unlock/restore attempt on 2026-05-04 captured a passing
fastboot-side locked baseline:

- Run note:
  `docs/d6-fleet/runs/20260504T002511Z-p-lavender-unlock-restore-attempt.md`
- Bootloader-state path:
  `/home/ccheever/expose-build/firmware/pixel-10a/bootloader-state/20260504T002511Z-p-lavender-pre-unlock-locked`
- Result: product `stallion`, serial `5B281JEA315841`, `unlocked=no`, secure
  `yes`, current slot `b`, bootloader `stallion-16.4-14791556`, baseband
  `g5400i-251201-260127-B-14784805`, bootloader review `result=PASS`.

The unlock command `fastboot -s 5B281JEA315841 flashing unlock` returned OKAY,
then P-LAVENDER disappeared from both ADB and fastboot. Unlock completion is
not proven. The next attended action is physical inspection/recovery to
bootloader, then a fresh bootloader capture before any restore.

Because the fastboot-side bootloader/baseband did not match the previously
staged `BD6A.251031.001.A4` bundle, that bundle was not flashed. The matching
official `CP1A.260405.005` factory image is staged at:

```text
/home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-cp1a.260405.005-factory-3ad1a9c1
```

Its full factory zip SHA-256 is verified:

```text
3ad1a9c15f8aaaffa69c985b43858ebdf94198ed04caa8ec99d0047ea9c2bc07
```

The staged bundle requires board `stallion`, bootloader
`stallion-16.4-14791556`, and baseband
`g5400i-251201-260127-B-14784805`, matching the pre-unlock bootloader
capture.

The operator then confirmed the unlock prompt. P-LAVENDER returned to
bootloader fastboot as `unlocked=yes`, and the guarded stock restore wrapper
flashed the official `CP1A.260405.005` factory bundle:

- Run note:
  `docs/d6-fleet/runs/20260504T004408Z-p-lavender-stock-restore-proof.md`
- Restore run:
  `/home/ccheever/expose-build/firmware/pixel-10a/restore-runs/20260504T004408Z`
- Review result: `pass_count=16`, `gap_count=0`, `result=PASS`.

After restore, the phone rebooted and appeared as Pixel MTP (`18d1:4ee1`), but
not ADB or fastboot. Post-restore stock Android capture and post-restore
bootloader capture remain pending until USB debugging is enabled/authorized or
the phone is put into bootloader fastboot physically.

A future post-restore qualification capsule is prepared at
`docs/d6-fleet/runs/20260504T001900Z-p-lavender-postrestore-qualification-smoke.md`,
but it is blocked by the same post-restore capture gap before any command may
be filled in or run.

## Host Artifact Review

Host-only Pixel 10a artifact preparation completed on 2026-05-04:

- Run note:
  `docs/d6-fleet/runs/20260504T011900Z-p-lavender-host-artifact-review.md`
- Source-built boot candidate on `build-machine`:
  `/home/ccheever/expose-build/firmware/pixel-10a/probe-images/p-lavender-common-gki-builtin-initramfs-poll-handoff-001/boot.img`
- Source-built boot SHA-256:
  `168b03e15c4dc1fdaa71c245a16a1345a38bd1a1dc219b24026f508edd3886d2`
- Init boot wrapper candidate on `build-machine`:
  `/home/ccheever/expose-build/images/p-lavender-init-boot-wrapper-handoff-storage-smoke-001/init_boot.img`
- Init boot wrapper SHA-256:
  `71def6cff76f862913aa66ca51843c72b1344dacf8e5b2feff14b9f606ef3b07`

The restored `CP1A.260405.005` stock `boot.img` reports kernel release
`6.1.145-android14-11-gfa1d6308d1fe-ab14691759`, which maps to Android common
tag `android14-6.1-2025-09_r22` at commit
`fa1d6308d1fe803c3fdebcd3ee6f7a1155fc3462`. Builder 1
(`expose-builder-pixel-a`) produced a stamped common/GKI build with
`BUILD_NUMBER=14691759`; the final boot candidate preserves the
`google/stallion/stallion:16/CP1A.260405.005/15001963:user/release-keys`
boot-image fingerprint and embeds a built-in `/expose-init` initramfs.

The init boot wrapper is built from the verified `CP1A.260405.005`
`stallion` stock `init_boot.img`, sets
`ro.bootimage.build.id=CP1A.260405.LAV001`, preserves stock `/init` as
`/init.expose-stock`, and enables only storage/UFS read-only diagnostics.

These artifacts are staged-only. The source-built boot image is a public
common/GKI comparison artifact; no Pixel 10a Tensor G4 device-kernel source
tree has been proven. A 2026-05-04T02:04Z guarded qualification-chain dry run
verified the three staged image hashes, then stopped before phone action with
`DRY_RUN_BLOCKED_USB_ONLY` because Lavender was present only as Pixel MTP
(`18d1:4ee1`) and absent from ADB/fastboot. A phone run still requires
post-restore Android and bootloader recaptures, active-slot capture, board/lock
claims, and a stock `init_boot` restore in the same wrapper run.

## Host-Side D6 Rootfs Bundle

On 2026-05-04, a non-destructive P-LAVENDER metadata-rootfs bundle was built
and reviewed on `build-machine`:

- Bundle:
  `/home/ccheever/expose-build/firmware/pixel-10a/d6-rootfs-bundles/20260504T021228Z-p-lavender-d6-metadata-rootfs-audit`
- Target lane/serial/product:
  `P-LAVENDER` / `5B281JEA315841` / `stallion`
- Target directory:
  `/expose-metadata/d6`
- Payload bytes:
  `2369102`
- Tarball SHA-256:
  `d8ee1af823337251dee7425b02acbe7080802886f3fa051046d5ddd083db87a7`
- Review:
  `pass_count=38`, `gap_count=0`, `result=PASS`

This closes only the host-side P-LAVENDER rootfs bundle prep. It does not
approve a Pixel 10a metadata or userdata write. The P-LAVENDER D6 audit with
this bundle still reports `FAIL_D6_INCOMPLETE` with `gap_count=29` because no
P-LAVENDER D6 run, display proof, keyboard input, rootfs write/readback,
reboot/power-cycle persistence, or non-operator reproduction exists.

Static retained storage facts from the initial stock and pre-unlock captures
show the Pixel 10a maps `metadata` to `/dev/block/sda10`, `userdata` to
`/dev/block/sda34`, and `super` to `/dev/block/sda33`; fastboot reported
`partition-size:metadata=0x4000000`, `partition-size:userdata=0x1b51a15000`,
and `partition-size:super=0x1fc800000`, with all three non-slotted. Those facts
support future planning but are not post-restore/pre-write evidence. The
post-restore stock capture directory `20260504T004635Z-p-lavender-post-restore-stock`
is incomplete and contains no stock summary, `getprop`, or by-name capture.

## Stock Init Boot Component Analysis

Host-side stock `init_boot.img` analysis completed on 2026-05-04 against the
verified `BD6A.251031.001.A4` factory layout. This used only staged factory
image files on `build-machine`; it did not use ADB, fastboot, a bootloader
cycle, flashing, or phone storage.

- Run note:
  `docs/d6-fleet/runs/20260504T001544Z-p-lavender-stock-initboot-component-analysis.md`
- Analysis path:
  `/home/ccheever/expose-build/images/pixel-init-boot-stock-component-analysis-20260504T001544Z`
- Factory layout:
  `/home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-bd6a.251031.001.a4-factory-7420a527`

The stock ramdisk contains five regular files:

```text
/init
/system/bin/snapuserd_ramdisk
/system/bin/toolbox_ramdisk
/system/etc/init/snapuserd.rc
/system/etc/ramdisk/build.prop
```

It also contains seven symlinks. The toolbox ramdisk applets are
`getevent,getprop,modprobe,setprop,start,stop`, and `/system/bin/snapuserd`
points to `snapuserd_ramdisk`.

Static component checksums:

| Component | SHA-256 |
| --- | --- |
| Ramdisk `init` | `47e64fc61e210cccad93bf8058fc829539482ba05fd80cb98db77b72cffb5070` |
| System `init` | `acb6e69e98f8b81f85bc4c14c9d2a2573605def64f3c68356360d89864a27ef3` |
| Ramdisk `snapuserd_ramdisk` | `67f0602bafaa3ed641b6fc56e3fdfebd401a01a7bde58ddf7bd69dda00c6b6ff` |
| System `snapuserd` | `f2d678c6e66087fb1c69d0e323beb4c28dfcc8ef3dfe9d5e53f11f4808ac2944` |

Ramdisk `init` is not byte-identical to system `init`, and ramdisk
`snapuserd_ramdisk` is not byte-identical to system `snapuserd`. Ramdisk
`init` references `snapuserd_ramdisk`, `/system/bin/snapuserd`,
`/system/etc/ramdisk/build.prop`, `/debug_ramdisk`, and
`/second_stage_resources`, but not `toolbox_ramdisk`.

The system image has `/etc/init/snapuserd.rc`, but does not have the ramdisk
copies of `build.prop`, `snapuserd_ramdisk`, or `toolbox_ramdisk`.

## Next Updates

1. Enable/authorize USB debugging on restored P-LAVENDER, or physically enter
   bootloader fastboot.
2. Capture post-restore stock Android state.
3. Capture and review post-restore bootloader state.
4. Recheck the staged Pixel 10a smoke artifacts against the captured active
   slot before any phone run.
5. Promote this LLP to Active only after the stock capture, restore path, and
   post-restore recaptures are real evidence.
