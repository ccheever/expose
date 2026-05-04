# LLP 0135: Pixel 10a Initial Stock Findings

**Type:** Research
**Status:** Draft
**Systems:** Hardware, Pixel 10a, D6, Recovery, Device Support
**Author:** Codex
**Date:** 2026-05-03
**Related:** LLP 0108, LLP 0120, LLP 0126, LLP 0134, docs/d6-fleet/lanes/p-lavender.md

## Summary

This document is the admission notebook for the Pixel 10a Lavender lane
(`P-LAVENDER`) in LLP 0134. The attached physical unit has now reported stock
Android identity, locked bootloader baseline, unlock confirmation, official
stock restore proof, post-restore Android and bootloader recapture, and a
guarded Pixel 10a qualification smoke PASS.

The immediate job has moved from admission to a documented, recoverable
Pixel 10a D6 experiment lane. Official Google factory and OTA source URLs are
recorded, the matching `CP1A.260405.005` factory image is checksum-staged and
unpacked on `build-machine`, and host-only Pixel 10a smoke/rootfs artifacts are
available. The next useful work is host-side artifact analysis for a safer
reversible `stallion` discriminator. The first diagnostic run wrote stage0
markers but timed out before Android boot-completed, with no `card0`/panel
marker and a `max77759tcpc` supplier wait. The refined `handoff-002` artifact
reduced the module list to stock-selected Exynos display/USB modules and
disabled non-`stallion` supplier-bind pokes, but its phone run lost USB before
ADB evidence and required bootloader recovery before stock `init_boot_b`
restore. `handoff-003` restored the broader first-run module closure while
keeping supplier-bind pokes disabled; it brought back Android-side marker
evidence but still stopped before boot completion and had no DRM device node.
`handoff-004` expanded to a broad stock-order early-display list and is closed
negative: the phone disappeared from USB before evidence, bootloader fell back
to slot `a`, and stock recovery required restoring `init_boot_b` and setting
active slot `b`. A post-H004 stock supplier/devlink capture shows the H003
`11100000.phy` supplier wait maps to stock I2C `6-0025` under
`108d0000.hsi2c` / `max77759tcpc@25`, while stock DRM/card0 is the Exynos
chain `exynos-drm` / `19440000.drmdsim` / `19470000.drmdecon` /
`gs-drm-connector` / `panel-gs-staea`. The `handoff-005` artifact preserved
H003's 73-entry evidence-retaining module closure and added read-only `stal*`
markers for that I2C/devlink/Exynos DRM chain. Its phone run retained ADB
markers and restored stock, but it still did not boot-complete or create
`card0`: early markers showed `exynos-drm`, DSI, and `gs-drm-connector` bind,
while panel/card0 and the TCPC/PHY/DWC3/USB bind chain were absent at the
stage0 marker point. P-LAVENDER still must not run destructive storage work or
claim D6 until visible display text, keyboard input, shell loop, rootfs
write/readback, reboot/power-cycle persistence, and non-operator reproduction
exist.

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
hypothesis. A local restore proof has passed on the physical unit.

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

Captured facts for P-LAVENDER:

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
| Verified boot state | green from original Android; orange after unlock/restore | `getprop ro.boot.verifiedbootstate`; post-restore recapture |
| Flash lock state | `1` from original Android; `0` after unlock/restore | `getprop ro.boot.flash.locked`; post-restore recapture |
| Baseband | Android capture: `g5400i-250922-251029-B-14352203,g5400i-250922-251029-B-14352203`; pre-unlock fastboot: `g5400i-251201-260127-B-14784805` | Android stock capture; pre-unlock bootloader capture |
| Display size/density | `1080x2424`, density `420` | `wm size`, `wm density`, `dumpsys display` |
| Storage layout | Android by-name capture present | `/dev/block/by-name`; factory-image metadata pending |
| Restore image | `CP1A.260405.005` factory image checksum-staged and unpacked; requirements match fastboot-side bootloader/baseband | `docs/d6-fleet/runs/20260504T002511Z-p-lavender-unlock-restore-attempt.md`; build-machine restore-images and factory-images paths |
| Restore proof | positive wrapper proof; post-restore captures and qualification now pass | `docs/d6-fleet/runs/20260504T004408Z-p-lavender-stock-restore-proof.md`; `docs/d6-fleet/runs/20260504T043107Z-p-lavender-qualification-smoke-pass.md` |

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

No P-LAVENDER D6 phone probe or persistent write is authorized solely by this
document. Bootloader-side facts, unlock transition behavior, restore proof,
post-restore recapture, and qualification are now recorded; destructive work
still requires a separate board decision and operator approval.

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
then P-LAVENDER disappeared from both ADB and fastboot until the operator
confirmed the on-device unlock prompt and returned it to bootloader fastboot.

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

After restore, the phone initially appeared only as Pixel MTP (`18d1:4ee1`).
During the later operator window it became ADB-authorized and the post-restore
recapture plus guarded qualification chain completed:

- Qualification run:
  `/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-qualification-chain-runs/20260504T043107Z`
- Post-restore recapture:
  `/home/ccheever/expose-build/firmware/pixel-10a/post-restore-recapture-runs/20260504T043108Z`
- Stock Android recapture:
  `/home/ccheever/expose-build/firmware/pixel-10a/stock-state/20260504T043112Z-p-lavender-post-restore-stock`
- Bootloader recapture:
  `/home/ccheever/expose-build/firmware/pixel-10a/bootloader-state/20260504T043113Z-p-lavender-post-restore-unlocked`
- Results:
  `recapture_result=PASS_STOCK_AND_BOOTLOADER_RECAPTURED`,
  `qualification_result=PASS_QUALIFICATION_SMOKE`, qualification review
  `pass_count=46`, `gap_count=0`.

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

These artifacts were staged-only until the qualification gate. The
source-built boot image remains a public common/GKI comparison artifact; no
Pixel 10a Tensor G4 device-kernel source tree has been proven. A
2026-05-04T02:04Z guarded qualification-chain dry run verified the three staged
image hashes and stopped at `DRY_RUN_BLOCKED_USB_ONLY`. After post-restore
recapture, the 2026-05-04T04:31Z guarded chain booted the common/GKI probe,
restored stock `init_boot_b`, and reviewed PASS. This admits Lavender to a
future reversible `stallion` D1/D4 probe, not to destructive storage work.

## Host-Side D6 Rootfs Bundle

On 2026-05-04, non-destructive P-LAVENDER metadata-rootfs bundles were built
and reviewed on `build-machine`. The current source/doc-pinned bundle is:

- Bundle:
  `/home/ccheever/expose-build/firmware/pixel-10a/d6-rootfs-bundles/20260504T030822Z-p-lavender-d6-metadata-rootfs-source-doc-pin-001`
- Source ref:
  `601d934caedf0c7d55796c519715fc37c4cd5dc5`
- Rootfs decision doc:
  `docs/pixel-10a-rootfs-target-decision.md`
- Target lane/serial/product:
  `P-LAVENDER` / `5B281JEA315841` / `stallion`
- Target directory:
  `/expose-metadata/d6`
- Payload bytes:
  `2369147`
- Tarball SHA-256:
  `9153731257679f9964c6de2c4ef9ecd6507300ca7ea484aa5825765a567903d5`
- Review:
  `pass_count=42`, `gap_count=0`, `result=PASS`

This closes only the host-side P-LAVENDER rootfs bundle prep. It does not
approve a Pixel 10a metadata or userdata write. The P-LAVENDER D6 audit with
this bundle still reports `FAIL_D6_INCOMPLETE` with `gap_count=25` because no
P-LAVENDER D6 run, display proof, keyboard input, rootfs write/readback,
reboot/power-cycle persistence, or non-operator reproduction exists.

Static retained storage facts from the initial stock and pre-unlock captures
show the Pixel 10a maps `metadata` to `/dev/block/sda10`, `userdata` to
`/dev/block/sda34`, and `super` to `/dev/block/sda33`; fastboot reported
`partition-size:metadata=0x4000000`, `partition-size:userdata=0x1b51a15000`,
and `partition-size:super=0x1fc800000`, with all three non-slotted. Those facts
support future planning. The later post-restore recapture closes the fresh
state gap for planning, but it still does not approve any write.

## Stock Exynos Display And USB Inventory

Read-only stock inventory after qualification captured the Pixel 10a display
and USB module surface:

- Run note:
  `docs/d6-fleet/runs/20260504T081552Z-p-lavender-stock-exynos-display-usb-inventory.md`
- Inventory path:
  `/home/ccheever/expose-build/firmware/pixel-10a/stock-readonly-inventory/20260504T081552Z-p-lavender-stock-modules-display-usb`
- Key stock modules:
  `exynos_drm`, `gs_drm_connector`, `gs_panel`, `panel_gs_staea`,
  `panel_boe_nt37290`, `xhci_exynos`, `dwc3_exynos_usb`,
  `phy_exynos_usbdrd_eusb_super`, `tcpci_max77759`, `max77759_helper`,
  `google_tcpci_shim`, `google_cpm`, `google_charger`, and `google_bms`.
- Built-in display:
  `1080x2424`, stock product `staea-00C-00`.

A host-only follow-up extracted `vendor_kernel_boot`, `vendor_boot` 16K,
`vendor_dlkm`, and `system_dlkm` module lists and 52 selected display/USB
module hashes from the official `CP1A.260405.005` factory image:

- Capsule:
  `docs/d6-fleet/runs/20260504T082134Z-p-lavender-exynos-d1d4-capsule.md`
- Module inventory:
  `/home/ccheever/expose-build/firmware/pixel-10a/stallion-cp1a-module-inventory/20260504T082134Z-p-lavender-exynos-display-usb-module-inventory`

The first reviewed reversible handoff artifact then ran on the phone:

- Artifact review:
  `docs/d6-fleet/runs/20260504T084518Z-p-lavender-exynos-d1d4-artifact-review.md`
- Run note:
  `docs/d6-fleet/runs/20260504T085536Z-p-lavender-exynos-d1d4-handoff-run.md`
- Run path:
  `/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-exynos-d1d4-handoff-runs/20260504T084959Z`

The probe wrote `ro.bootimage.expose.stage0=1` plus module/display diagnostic
markers, but it did not reach Android boot-completed. It reported
`modreq=73`, `modload=48`, `modfail=52`, no `card0`/panel/subsystem marker,
and `display_def_sample=11100000.phy_platform:_wait_for_supplier_max77759tcpc_25`.
Stock `init_boot_b` was restored and stock Android returned with
`sys.boot_completed=1`. This makes the next Pixel 10a work host-side artifact
refinement, not destructive storage or a powered-hub D6 attempt.

That refinement is now recorded in
`docs/d6-fleet/runs/20260504T091055Z-p-lavender-exynos-d1d4-refined-artifact-review.md`.
Artifact `handoff-002` uses `init_boot.img` SHA
`0a5e0dad1f04b48b518282feb852c5770cde059f97170b900faa2d0e089d7506`, reduces
the module list to 27 stock-selected Exynos display/USB entries including the
extra BOE panel module, preserves stock `/init`, disables supplier-bind
diagnostics, and still avoids USB role forcing, payloads, and metadata/rootfs
writes.

The `handoff-002` phone run is recorded in
`docs/d6-fleet/runs/20260504T092406Z-p-lavender-exynos-d1d4-handoff-002-run.md`
with run directory
`/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-exynos-d1d4-handoff-runs/20260504T091550Z`.
After flashing active `init_boot_b` and temp-booting the common/GKI probe,
Lavender disappeared from ADB, fastboot, and USB sysfs before marker evidence
was captured. The runner was stopped, the operator recovered bootloader
manually, stock `init_boot_b` was restored, and post-restore Android returned
with `sys.boot_completed=1`, build `CP1A.260405.005`, slot `_b`, and stock
fingerprint
`google/stallion/stallion:16/CP1A.260405.005/15001963:user/release-keys`.
The result is `FAIL_NO_USB_ENUM_AFTER_TEMPBOOT_STOCK_RESTORED`; it closes no
D6 gate and argues against repeating `handoff-002` unchanged.

The next reviewed host artifact is
`docs/d6-fleet/runs/20260504T093601Z-p-lavender-exynos-d1d4-handoff-003-artifact-review.md`.
Artifact `handoff-003` uses `init_boot.img` SHA
`9ab0b0d4dbf5940f665bc5eb15c036927c3ce912e6b6f55a758132959fe81a52`, restores
the `handoff-001` 73-entry module closure that preserved ADB marker evidence,
keeps supplier-bind diagnostics disabled, preserves stock `/init`, and still
avoids USB role forcing, payloads, and metadata/rootfs writes. The shared
runner now uses a bounded serial-pinned wait for ADB so a repeat no-USB failure
does not hang indefinitely.

The `handoff-003` phone run is recorded in
`docs/d6-fleet/runs/20260504T094838Z-p-lavender-exynos-d1d4-handoff-003-run.md`
with run directory
`/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-exynos-d1d4-handoff-runs/20260504T094838Z`.
It retained ADB markers with `stage0=1`, `modreq=73`, `modload=46`,
`modfail=51`, `dispdiag=1`, `dispdefdrm=1`, `dispcard0=0`, `disppanel=0`, and
`prekbddrm=1`, but `sys.boot_completed` stayed blank and `/dev/dri` was
absent. Stock `init_boot_b` restore returned Android with `boot_completed=1`.

The follow-up `handoff-004` artifact and phone run are recorded in
`docs/d6-fleet/runs/20260504T095900Z-p-lavender-exynos-d1d4-handoff-004-artifact-review.md`
and
`docs/d6-fleet/runs/20260504T095926Z-p-lavender-exynos-d1d4-handoff-004-run.md`.
Artifact `handoff-004` used `init_boot.img` SHA
`779643dc91211fe6279212afda1c98b1e38df81300b192e7fedd2ff15a78e95a` and a
205-entry stock-order early-display module list, but the phone run produced no
ADB markers because Lavender disappeared from USB before evidence. Recovery
confirmed fastboot `current-slot: a`; restoring stock `init_boot_a` did not
return Android, then restoring stock `init_boot_b`, setting active slot `b`,
and rebooting restored stock `CP1A.260405.005` Android on `_b`. H004 should not
be repeated unchanged.

The post-H004 read-only supplier/devlink capture is recorded in
`docs/d6-fleet/runs/20260504T101631Z-p-lavender-stock-supplier-devlink-after-h004.md`
with inventory path
`/home/ccheever/expose-build/firmware/pixel-10a/stock-readonly-inventory/20260504T101631Z-p-lavender-stock-supplier-devlink-after-h004`.
It shows the stock TCPC/USB chain is I2C-based: `/sys/class/typec/port0`,
`/sys/class/usb_role/max77759tcpc@25-role-switch`, and the devlink class point
under `/sys/devices/platform/108d0000.hsi2c/i2c-6/6-0025`, and the `11100000.phy`
supplier link that H003 sampled is `i2c:6-0025--platform:11100000.phy`. The same
capture shows stock DRM/card0 is fully present through `exynos-drm`,
`19440000.drmdsim`, `19470000.drmdecon`, `gs-drm-connector`, and the
`panel-gs-staea` MIPI-DSI driver. H005 should therefore preserve H003's
evidence-retaining module closure and add narrow read-only `stallion`
I2C/devlink/Exynos display diagnostics instead of broadening the module list
again.

The follow-up H005 artifact review is recorded in
`docs/d6-fleet/runs/20260504T103600Z-p-lavender-exynos-d1d4-handoff-005-artifact-review.md`.
Artifact `handoff-005` uses `init_boot.img` SHA
`cd69ba88430a2d32cb2056b2143532d787217b8a1188e11569adb0cc3ef4b2e1`,
preserves H003's 73-entry module list SHA
`c7590f0b5955b23c08bcd672a2615b9b7be507091827d55bde20880d054d496f`, keeps
supplier-bind diagnostics disabled, preserves stock `/init`, and still avoids
USB role forcing, payloads, and metadata/rootfs writes. Its only behavioral
delta is a read-only `stallion` diagnostic under the existing display-driver
diagnostic path. The compact boot-prop value is now `expose-v15`, and the
runtime marker set includes `stal*` fields for `108d0000.hsi2c`, `i2c-6`,
`6-0025`, `max77759tcpc@25-role-switch`, the `11100000.phy` devlink supplier,
`11210000.dwc3`, `11210000.usb`, `exynos-drm`, `19440000.drmdsim`,
`19470000.drmdecon`, `gs-drm-connector`, `panel-gs-staea`, `/sys/class/drm/card0`,
and `/dev/dri/card0`. A phone run remains pending fresh board claims and lock
reconciliation.

The H005 phone run is recorded in
`docs/d6-fleet/runs/20260504T104401Z-p-lavender-exynos-d1d4-handoff-005-run.md`
with run directory
`/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-exynos-d1d4-handoff-runs/20260504T104401Z`.
The runner flashed active `init_boot_b`, temp-booted the common/GKI probe, and
first saw the target visible in fastboot, but ADB returned afterward with
retained H005 markers. The marker set showed `stage0=1`, `modreq=73`,
`modload=46`, `modfail=51`, `dispdrv=1`, `dispdrvsample=exynos-drm`,
`dispsub=1/1`, `dispdsi=1/1`, `staldsimb=1`, `stalexdrmb=1`, `stalgscb=1`,
and `stalhsi2c=1`, but `stalpanelb=0`, `stalcard0=0`, `staltcpcb=0`,
`stalphb=0`, `staldwc3b=0`, and `stalusbb=0`. The later ADB sysfs capture saw
the I2C/TCPC/role paths present by capture time, so the remaining blocker is
the early bind/order/dependency point rather than simple absence from the
factory image. Stock `init_boot_b` restore returned Android with
`sys.boot_completed=1`, build `CP1A.260405.005`, and slot `_b`.

After the H005 run, a host-only module-order review found that the stock
`vendor_boot_16k` module load list includes `i2c-exynos5.ko` and
`i2c-acpm.ko`, while H003/H005's evidence-retaining 73-entry list omitted both.
The reviewed H006 artifact is recorded in
`docs/d6-fleet/runs/20260504T110146Z-p-lavender-exynos-d1d4-handoff-006-artifact-review.md`.
Artifact `handoff-006` uses `init_boot.img` SHA
`dfd8ed1a672284be62749972480ed88a923c903d146abeaa932e8611b31b4451` and keeps
the same H005 source/marker set while adding exactly `i2c-exynos5.ko` and
`i2c-acpm.ko` after `max77779_contaminant.ko`. Its 75-entry module-list SHA is
`c3719cdf652f9f4a852a7ba23a0d398e80dda16acb7a250e6e97779d8edacd95`.
Supplier-bind diagnostics, USB role forcing, payloads, and metadata/rootfs
writes remain disabled. No H006 phone run was started because the operator was
unavailable/asleep; future execution requires fresh board claims and the same
reversible restore gate as H005.

The follow-up H007 host artifact is recorded in
`docs/d6-fleet/runs/20260504T195924Z-p-lavender-exynos-d1d4-handoff-007-artifact-review.md`.
Artifact `handoff-007` uses `init_boot.img` SHA
`a8c2b71051d267723d46d63b4c368e62140fb45d45997a739936990056c91a3c`, keeps
H006's 75-entry module list unchanged, and adds a read-only
`ro.bootimage.expose.modkeys` marker for the key `stallion` modules:
`i2c-exynos5`, `i2c-acpm`, `tcpci_max77759`, `usb_psy`,
`phy-exynos-usbdrd-eusb-super`, `dwc3-exynos-usb`, `exynos-drm`,
`gs-drm-connector`, `gs-panel`, `panel-gs-staea`, and
`panel-boe-nt37290`. The compact status marker is now `expose-v16`. H007 is
the preferred next phone-run target because it can explain an unchanged H005
bind state in terms of exact key-module load status. No H007 phone run was
started while P-GREEN held the shared build-machine ADB/fastboot and
`pixel-destructive-write` claims.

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

1. Keep H007 host-reviewed only while P-GREEN owns shared build-machine
   ADB/fastboot and `pixel-destructive-write`. Do not run Lavender phone writes,
   boot cycles, or recovery-sensitive commands under another lane's claim.
2. When shared claims are free and fresh P-LAVENDER claims exist, use the H007
   `stal*` and `modkeys` markers to test whether the stock `i2c-exynos5.ko` /
   `i2c-acpm.ko` addition advances the `108d0000.hsi2c` / `6-0025` /
   `11100000.phy` chain without H004's broad module expansion.
3. Keep metadata-rootfs writes blocked until visible shell/input proof,
   destructive-write claims, and explicit approval exist.
4. Promote this LLP to Active only after the Pixel 10a stock, restore,
   qualification, and next-gate evidence are stable enough to serve as a
   standing reference.
