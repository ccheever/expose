# Pixel 10a - D6 Rootfs Target Decision

**Status:** Draft (not approved for destructive Pixel 10a writes)
**Required by:** LLP 0120 S1 storage/rootfs planning for the P-LAVENDER lane
**Author:** Charlie Cheever / Codex
**Date:** 2026-05-04
**Related:** LLP 0120, LLP 0126, LLP 0134, LLP 0135, `docs/pixel-rootfs-target-decision.md`, `docs/d6-fleet/lanes/p-lavender.md`

## Proposed Decision

**Leading P-LAVENDER D6 rootfs target: `metadata`. Post-restore recapture and
qualification are now closed, but every phone-side write remains blocked until
board promotion, board claims, a current write capsule, explicit operator
approval, and D6 display/input proof.**

This is a planning record only. It does not authorize formatting, writing, or
erasing any Pixel 10a partition.

`metadata` is the only current Pixel 10a candidate that matches the D6 storage
shape: it is non-slotted, 64 MiB, visible in retained stock Android by-name
captures, listed in fastboot partition-size output, large enough for the
reviewed P-LAVENDER host-side rootfs bundle, and recoverable through the
official factory image wipe path. The price is also real: `metadata` is tied to
Android FBE/recovery state and wiping or corrupting it can force a userdata
wipe. P-LAVENDER is currently a hardware-diversity lane, not the sacrificial
Pixel storage lane, so this document deliberately keeps the write gate closed.

## Current Gates

No command in this document authorizes a phone-side write. Before the first
P-LAVENDER D6 rootfs write:

1. The accepted post-restore stock Android recapture on serial
   `5B281JEA315841`, product `stallion`, must remain current.
2. The accepted post-restore unlocked bootloader recapture on the same serial,
   including current slot and `partition-size:metadata`, must remain current.
3. The accepted guarded P-LAVENDER qualification smoke must remain current.
4. The board must explicitly keep or promote P-LAVENDER into a role where
   destructive Pixel 10a storage risk is allowed.
5. A run capsule must name the exact boot image, rootfs bundle, metadata target,
   pre/post evidence, stop conditions, rollback procedure, and board claims.
6. The board must claim `build-machine-adb-server`, `build-machine-fastboot`,
   `build-machine-usb-p-lavender`, `pixel-destructive-write`, and
   `metadata-destructive-write`.
7. The first destructive write must be attended or explicitly marked
   recovery-safe semi-attended by a newer board decision.
8. Charlie must approve this draft or an updated successor.

Until the remaining gates pass, P-LAVENDER storage work remains host-side planning,
artifact review, read-only capture, or dry-run status checking only.

The reviewed Exynos D1/D4 handoff runs on 2026-05-04 did not change this
gate. The first wrote stage0 diagnostic markers, timed out before Android
boot-completed, found no `card0`/panel marker, and was restored to stock
`init_boot_b`. The refined `handoff-002` run lost USB before marker evidence,
required bootloader recovery, and was also restored to stock `init_boot_b`.
The reviewed `handoff-003` artifact is still only a reversible `init_boot`
diagnostic and does not change the storage gate. No metadata or userdata write
was attempted or approved.

## Evidence Baseline

Retained pre-restore stock Android evidence:

- Evidence path:
  `/home/ccheever/expose-build/firmware/pixel-10a/stock-state/20260503T233342Z-p-lavender-admission-final`
- Serial/product: `5B281JEA315841` / `stallion`
- Build:
  `google/stallion/stallion:16/BD6A.251031.001.A4/14430399:user/release-keys`
- Android slot property: `_a`
- `/dev/block/by-name` mappings:
  - `metadata -> /dev/block/sda10`
  - `super -> /dev/block/sda33`
  - `userdata -> /dev/block/sda34`
  - `boot_a -> /dev/block/sda13`
  - `boot_b -> /dev/block/sda23`
  - `init_boot_a -> /dev/block/sda14`
  - `init_boot_b -> /dev/block/sda24`

Retained pre-unlock bootloader evidence:

- Evidence path:
  `/home/ccheever/expose-build/firmware/pixel-10a/bootloader-state/20260504T002511Z-p-lavender-pre-unlock-locked`
- Product/serial: `stallion` / `5B281JEA315841`
- Current slot: `b`
- Unlocked: `no`
- `partition-size:metadata=0x4000000`
- `partition-size:userdata=0x1b51a15000`
- `partition-size:super=0x1fc800000`
- `has-slot:metadata=no`
- `has-slot:userdata=no`
- `has-slot:super=no`

Restore evidence:

- Official `CP1A.260405.005` factory restore proof passed review:
  `/home/ccheever/expose-build/firmware/pixel-10a/restore-runs/20260504T004408Z`
- Factory zip SHA-256:
  `3ad1a9c15f8aaaffa69c985b43858ebdf94198ed04caa8ec99d0047ea9c2bc07`
- Factory `android-info.txt` requires board `stallion`, bootloader
  `stallion-16.4-14791556`, and baseband
  `g5400i-251201-260127-B-14784805`.
- Factory `fastboot-info.txt` includes `if-wipe erase userdata` and
  `if-wipe erase metadata`.

Post-restore recapture and qualification evidence:

- Recapture run:
  `/home/ccheever/expose-build/firmware/pixel-10a/post-restore-recapture-runs/20260504T043108Z`
- Stock Android recapture:
  `/home/ccheever/expose-build/firmware/pixel-10a/stock-state/20260504T043112Z-p-lavender-post-restore-stock`
- Bootloader recapture:
  `/home/ccheever/expose-build/firmware/pixel-10a/bootloader-state/20260504T043113Z-p-lavender-post-restore-unlocked`
- Recapture result:
  `PASS_STOCK_AND_BOOTLOADER_RECAPTURED`, bootloader review `pass_count=35`,
  `gap_count=0`.
- Qualification run:
  `/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-qualification-chain-runs/20260504T043107Z`
- Qualification result:
  `PASS_QUALIFICATION_SMOKE`, smoke review `pass_count=46`, `gap_count=0`.
- Current restored fingerprint:
  `google/stallion/stallion:16/CP1A.260405.005/15001963:user/release-keys`
- Post-restore slot evidence:
  Android slot `_b`; fastboot current slot `b`.

Current state:

- P-LAVENDER is no longer transport-blocked for post-restore recapture.
- Stock Android ADB is authorized on serial `5B281JEA315841`.
- D6 remains incomplete: no no-handoff display text, physical keyboard input,
  shell loop, rootfs write/readback, reboot/power-cycle persistence, or
  non-operator reproduction exists.

## Host-Side Bundle

P-LAVENDER already has a reviewed non-destructive metadata-rootfs bundle. The
current source/doc-pinned bundle is:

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
- Bundle review:
  `pass_count=42`, `gap_count=0`, `result=PASS`

The bundle only proves host-side layout, size, and checksum discipline. It does
not prove on-device write/readback, reboot persistence, or power-cycle
persistence.

## Candidates Considered

| Candidate | Evidence | Decision |
| --- | --- | --- |
| `metadata` | Non-slotted; 64 MiB; maps to `sda10`; factory wipe flow can erase it; reviewed P-LAVENDER rootfs bundle fits under `/expose-metadata/d6`. | Leading target, still blocked. Use only after board promotion, current write capsule, board claims, visible shell/input proof, and explicit approval. |
| `userdata` | Large non-slotted partition at `sda34`; factory wipe flow can erase it. | Fallback only. It is FBE-coupled, wipes user state, and is not needed for the tiny D6 rootfs. |
| `super` | Non-slotted dynamic-partition container at `sda33`. | Reject. It owns Android system/vendor/product logical partitions. |
| Boot chain: `boot`, `init_boot`, `vendor_boot`, `vendor_kernel_boot`, `dtbo`, `vbmeta*`, `pvmfw` | Slotted boot and AVB-sensitive surfaces used for boot experiments and restore. | Reject as rootfs storage. D6 persistence must not live in boot-chain partitions. |
| Identity/private state partitions | Present in Pixel by-name layouts but not needed for D6. | Reject categorically. Do not include private, modem, Trusty, factory, anti-theft, bootloader, or calibration partitions in D6 storage experiments. |

## Layout Constraints

D6 rootfs files must use only this namespace:

```text
/expose-metadata/d6/bin/busybox
/expose-metadata/d6/init
/expose-metadata/d6/marker.txt
/expose-metadata/d6/evidence/
```

Instrumentation and D4 marker paths must stay separate from the D6 rootfs
namespace. No P-LAVENDER run may recursively format metadata, edit the GPT, or
write sibling by-name targets under this decision.

## Recovery Model

Expected primary rollback, after bootloader recapture proves the post-restore
fastboot state:

```text
fastboot -s 5B281JEA315841 erase metadata
fastboot -s 5B281JEA315841 reboot
```

Expected full restore fallback:

```text
cd /home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-cp1a.260405.005-factory-3ad1a9c1
# Use the guarded repo restore wrapper rather than ad hoc flash commands.
```

The full factory flow is known to contain `if-wipe erase metadata` and
`if-wipe erase userdata`, and the guarded restore wrapper has already reviewed
PASS on this physical serial. Direct `fastboot erase metadata` has not yet been
proven after the restore, so it remains an expected rollback path, not a
completed proof.

## First Destructive Write Shape

Pre-write:

1. Re-read the board and acquire filesystem locks matching every board claim.
2. Confirm `adb -s 5B281JEA315841 devices -l` and
   `fastboot -s 5B281JEA315841 getvar product` both identify `stallion`.
3. Capture stock Android and bootloader baselines, including current slot,
   `/dev/block/by-name`, `/proc/partitions`, `fastboot getvar all`, stock
   fingerprint, and factory-image hashes.
4. If a safe read path exists, save a metadata preimage or a bounded filesystem
   inventory before writing.

Write:

1. Boot the approved P-LAVENDER D6 image through the Pixel 10a qualification
   path.
2. Mount only `/dev/block/by-name/metadata`.
3. Create only `/expose-metadata/d6/...` files from the reviewed bundle.
4. Unmount metadata before reboot or poweroff.

Power-cycle proof:

1. Power off the phone.
2. Re-enter the documented Expose boot path.
3. From the on-screen Expose shell, read
   `/expose-metadata/d6/marker.txt` and record the exact contents.

Rollback:

1. Prefer `fastboot -s 5B281JEA315841 erase metadata` after it has been proven.
2. Fall back to the official `CP1A.260405.005` restore-with-wipe flow.
3. Re-capture stock Android and bootloader facts after rollback.

## Sign-Off

Pixel 10a metadata is approved for a first destructive S1b write only after:

- [x] A host-side P-LAVENDER rootfs bundle exists and passes review.
- [x] P-LAVENDER stock admission captured by-name storage facts.
- [x] P-LAVENDER pre-unlock bootloader captured fastboot partition sizes.
- [x] P-LAVENDER official `CP1A.260405.005` factory restore proof reviewed PASS.
- [x] P-LAVENDER post-restore stock Android recapture reviewed PASS.
- [x] P-LAVENDER post-restore unlocked bootloader recapture reviewed PASS.
- [x] P-LAVENDER qualification smoke reviewed PASS.
- [x] A run capsule names image hashes, bundle hashes, target, board claims,
      stop conditions, pre/post evidence, and rollback.
- [ ] Charlie has reviewed this doc and recorded approval here.

Approved by: _________________________ Date: __________

Approval applies only to `metadata` on P-LAVENDER serial `5B281JEA315841`.
`userdata`, `super`, slotted boot-chain partitions, GPT modification, and
identity/private state partitions remain out of scope.
