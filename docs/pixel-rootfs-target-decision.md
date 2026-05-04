# Pixel 10 Pro XL - D6 Rootfs Target Decision

**Status:** Draft (not approved for destructive Pixel writes)
**Required by:** LLP 0120 S1 storage/rootfs planning for a Pixel D6 hedge
**Author:** Charlie Cheever / Codex
**Date:** 2026-05-03
**Revised:** 2026-05-04
**Related:** LLP 0108, LLP 0116, LLP 0120, LLP 0126, LLP 0130, LLP 0134,
`docs/pixel-s0p-platform-device-diagnostic.md`,
`docs/d6-fleet/lanes/p-green.md`

## Proposed Decision

**Leading D6 rootfs target: `metadata`, with destructive use explicitly
blocked until P-GREEN proves keyboard input on the winning Pixel route,
captures a fresh pre-write baseline, and gets operator sign-off.**

This is a planning decision, not a write approval. The Pixel D6 rootfs need is
small: busybox, a tiny init/shell loop, marker files, and evidence written by
Expose-owned PID 1. `metadata` is the only current Pixel candidate that is
small, non-slotted, visible from the proven `init_boot` wrapper lane, already
used by Pixel stage0 for bounded durable markers, and recoverable through the
factory image's wipe path. The price is real: Pixel D4 already uses
`/metadata/aconfig/boot` for durable evidence, and Android FBE state is coupled
to metadata. Therefore the first destructive write must be done on P-GREEN only
after physical-unit restore proof and explicit sign-off.

## Current Gates

No command in this document authorizes a phone-side write. Before the first
Pixel D6 rootfs write:

1. P-GREEN has completed the serial-pinned locked bootloader baseline capsule
   in `docs/d6-fleet/runs/20260503T233302Z-p-green-bootloader-baseline.md`.
2. P-GREEN has completed the unlock transition and the official
   CP1A.260405.005 restore transcript reviewed PASS on the same physical
   serial, `63180DLCQ000AN`.
3. P-GREEN post-restore stock Android and unlocked-bootloader recaptures are
   closed on physical serial `63180DLCQ000AN`: qualification-chain run
   `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-qualification-chain-runs/20260504T042157Z/summary.txt`
   records `recapture_result=PASS_STOCK_AND_BOOTLOADER_RECAPTURED`.
4. Pre-write capture must record `fastboot getvar all`,
   `partition-size:metadata`, `partition-size:userdata`,
   `partition-size:super`, `current-slot`, `/dev/block/by-name`,
   `/proc/partitions`, stock fingerprint, and factory-image hashes.
5. The D6 board must claim P-GREEN for a destructive Pixel storage run and the
   run capsule must name `metadata` as the only writable target.
6. Charlie must sign off on this draft or an updated successor.

Until those gates pass, Pixel storage work remains planning, artifact review,
or read-only capture only.

## Evidence Baseline

- P-GREEN stock admission captured serial `63180DLCQ000AN`, product
  `mustang`, Pixel 10 Pro XL, build
  `google/mustang/mustang:16/CP1A.260305.018/14887507:user/release-keys`,
  Android slot property `_a`, locked bootloader properties, green verified
  boot, and `flash_locked=1`. Evidence:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/stock-state/20260503T232923Z-p-green-admission-stock`,
  indexed by `SHA256SUMS` sha256
  `1e65df4c0547df50f88580d41ec1c827fdcf167475dd50db326bbee01ce5fd81`.
- P-GREEN stock `/dev/block/by-name` shows `metadata -> /dev/block/sdb10`,
  `super -> /dev/block/sdb31`, `userdata_exp.ai -> /dev/block/sdb34`, and
  `userdata -> /dev/block/sdb35`. It also shows the device-unique and identity
  partitions that must not be touched: `efs`, `efs_backup`, `persist`,
  `modem_userdata`, `trusty_persist`, `trusty_userdata`, `frp`, `mfg_data`,
  and related bootloader/private state partitions.
- LLP 0108 recorded the same model's non-slotted partition sizes:
  `metadata=0x4000000`, `super=0x1fc800000`,
  `userdata=0x7d2b15000`, with `super`, `metadata`, `misc`, and `userdata`
  present but not slotted. P-GREEN's locked bootloader baseline then captured
  the same serial's slot `b`, `unlocked=no`, `secure=yes`, and partition-size
  facts in
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/bootloader-state/20260504T002358Z-p-green-locked`.
  Destructive write prep still needs a fresh post-restore/pre-write capture.
- The staged CP1A.260405.005 Pixel factory image on `build-machine` has
  `fastboot-info.txt` entries `if-wipe erase userdata` and
  `if-wipe erase metadata`. P-GREEN's serial-pinned official restore run
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/restore-runs/20260504T004535Z`
  reviewed PASS with `pass_count=16`, `gap_count=0`. The later Green
  qualification-chain run
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-qualification-chain-runs/20260504T042157Z/summary.txt`
  recorded stock recapture
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/stock-state/20260504T042158Z-p-green-post-restore-stock`,
  bootloader recapture
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/bootloader-state/20260504T042201Z-p-green-post-restore-unlocked`,
  `final_adb_boot_completed=yes`, and `result=PASS_QUALIFICATION_SMOKE`.
- LLP 0116 and `docs/pixel-s0p-platform-device-diagnostic.md` clear early
  Tensor storage visibility in the proven Pixel `init_boot` wrapper lane:
  `google-ufshcd` binds, real block devices appear, `/dev/block/by-name` is
  stable, `super` logical-partition metadata is readable, and `metadata`
  mounted read-only before stock handoff.
- Later Pixel D4 work used `metadata` for small durable marker files under
  `/metadata/aconfig/boot`, including the Type-C ladder live marker. One run
  showed an SELinux-label mistake, and the follow-up fixed the intended
  `aconfig_storage_metadata_file` label. That history is a reason to isolate
  D6 rootfs files outside `aconfig/`, not a reason to write metadata casually.

## Candidates Considered

| Candidate | Evidence | Decision |
| --- | --- | --- |
| `metadata` | Non-slotted; 64 MiB on same-model baseline; P-GREEN maps it to `sdb10`; stage0 has mounted it read-only and later read-write for tiny D4 markers; factory wipe flow can erase it. | Leading target, still gated. Use only after P-GREEN keyboard proof, fresh pre-write capture, destructive-write board claims, and sign-off. |
| `userdata` | Large non-slotted storage; P-GREEN maps it to `sdb35`; factory wipe flow can erase it. | Fallback only. It is FBE-coupled, wipes user state, and is not needed for D6's tiny rootfs. |
| `userdata_exp.ai` | P-GREEN maps it to `sdb34`; purpose is device/vendor-specific and not yet characterized. | Reject for D6. Treat as device/vendor data until an LLP says otherwise. |
| `super` | Large non-slotted dynamic-partition container; Pixel S0.P reads its logical-partition geometry magic. | Reject. It is the logical partition container for Android system/vendor/product state. |
| Boot chain: `boot`, `init_boot`, `vendor_boot`, `vendor_kernel_boot`, `dtbo`, `vbmeta*`, `pvmfw` | Slotted boot and AVB-sensitive surface already used for transient probes and restore. | Reject as rootfs storage. D6 may boot from host-supplied images, but rootfs persistence must not live in boot-chain partitions. |
| Identity/private state: `efs`, `efs_backup`, `persist`, `modem_userdata`, `trusty_persist`, `trusty_userdata`, `frp`, `mfg_data`, `devinfo`, `blenv`, `pinfo`, `rdbl` | Device identity, modem, Trusty, factory, anti-theft, bootloader, or private state. | Reject categorically. Do not include these in destructive experiments. |

## Metadata Constraints

The D6 layout must avoid the existing Pixel D4 marker namespace:

- D4 / instrumentation markers stay under `/expose-metadata/aconfig/` and,
  where stock Android readback is needed, `/metadata/aconfig/boot/`.
- D6 rootfs files use `/expose-metadata/d6/` only:
  `/expose-metadata/d6/bin/busybox`,
  `/expose-metadata/d6/init`,
  `/expose-metadata/d6/marker.txt`, and
  `/expose-metadata/d6/evidence/`.
- The first write should create only the minimum files needed for D6
  persistence. No recursive format, no partition table edits, and no writes to
  sibling by-name targets.
- The D6 run capsule must record whether stock Android is expected to relabel,
  ignore, or complain about `/metadata/d6`. D6 proof comes from the Expose
  shell readback across power cycle, not from stock Android browsing the files.

### Host-side bundle prep, 2026-05-03

Non-destructive D6 rootfs staging is now repeatable with:

```sh
scripts/build-pixel-d6-metadata-rootfs-bundle.sh
```

The script builds a host-side payload tree and tarball only. It does not call
`adb`, `fastboot`, or write to a phone. The payload target remains
`/expose-metadata/d6/` and the script fails if the bundle exceeds the
16,777,216-byte budget.

Latest prepared P-GREEN bundle:

- Bundle:
  `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260503T234446Z-pixel-d6-metadata-rootfs/`
- Payload bytes: 2,369,087.
- Tarball sha256:
  `a8fe13c87b339918abbac12a9572ad0938fa5d197cda479cb5bfac405fc33116`
- `SHA256SUMS` sha256:
  `2a9f6592cb2c4cb7ee52fe40a9b7c890d564c0c86c864f18785d3201c3923ce5`
- Target lane/serial in manifest: P-GREEN / `63180DLCQ000AN`.

Bundle review is repeatable with:

```sh
scripts/review-pixel-d6-metadata-rootfs-bundle.sh \
  /Users/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260503T234446Z-pixel-d6-metadata-rootfs
```

The 2026-05-03 P-GREEN review passed with `pass_count=38`, `gap_count=0`.
It verified the lane/serial/product, `/expose-metadata/d6` target, payload
size, required file layout, executable bits, marker fields, checksum entries,
and tarball paths. Evidence:
`docs/d6-fleet/runs/20260503T235719Z-p-green-rootfs-bundle-review.md`.

This removes the host-side rootfs artifact-prep piece from a future Pixel S1b
run. It does not approve or perform a metadata write.

### Build-machine refresh, 2026-05-04

A fresh P-GREEN bundle is staged on `build-machine`, matching the host that is
currently assigned to Green:

- Bundle:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260504T012419Z-p-green-d6-metadata-rootfs-audit/`
- Payload bytes: 2,369,095.
- Tarball sha256:
  `07e4a7636e1c9859a8b9309386b010efe669e6e35870985d35c52e42ba5ec695`
- `SHA256SUMS` sha256:
  `1dcb7fadf3f21e408deca5860e1ad438897a3841b023c132f3f4f91f42f21970`
- Target lane/serial in manifest: P-GREEN / `63180DLCQ000AN`.

Review command:

```sh
EXPECTED_LANE=P-GREEN \
EXPECTED_SERIAL=63180DLCQ000AN \
EXPECTED_PRODUCT=mustang \
scripts/review-pixel-d6-metadata-rootfs-bundle.sh \
  /home/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260504T012419Z-p-green-d6-metadata-rootfs-audit
```

The 2026-05-04 build-machine review passed with `pass_count=38`,
`gap_count=0`, `result=PASS`. Evidence:
`docs/d6-fleet/runs/20260504T012441Z-p-green-rootfs-bundle-build-machine-review.md`.

This refresh also remains non-destructive and does not approve metadata writes.

### D6 shell wrapper prep, 2026-05-04

The first P-GREEN destructive D6 shell capsule now has a host-only Pixel
`init_boot` wrapper artifact. It is documented in
`docs/d6-fleet/runs/20260504T031100Z-p-green-metadata-rootfs-destructive-capsule.md`.

- Wrapper:
  `/home/ccheever/expose-build/images/p-green-d6-metadata-rootfs-shell-directrole-001/init_boot.img`
- Wrapper sha256:
  `d70a424c299e031d483a9ef021ffa81f6e45ee0795d402b02fcec20da8ef5c3b`
- Paired MAX77759 boot image sha256:
  `2ba1d2acdd8f6493ba442135bce033845bfc361d8e9d889c0f76326a1b946749`
- Payload RC:
  `src/phase0/nothing-builtin-init/payload/expose-drm-pixel-card0-keyboard-shell-d6-metadata-rootfs-target.rc`

This artifact remains blocked from phone use. It only closes the host-side
"exact image and capsule" preparation gate; it does not satisfy the missing
keyboard proof, fresh pre-write capture, destructive-write board claim, first
destructive-write policy, or Charlie sign-off gates.

## FBE And Recovery Consequences

Metadata is not device identity, but it is not disposable scratch space either.
It participates in Android's FBE and recovery state. Erasing or corrupting it
can force a userdata wipe before stock Android becomes usable again.

That consequence is acceptable only on a unit assigned to the sacrificial Pixel
storage lane. For now that unit is P-GREEN after admission and qualification;
Porcelain/P-MUSTANG should remain the controlled Pixel evidence lane.

## First Destructive Write Shape

Pre-write:

1. Claim the D6 board resources for `build-machine`, P-GREEN USB, and the
   destructive Pixel metadata run.
2. Confirm `adb` and `fastboot` serials are `63180DLCQ000AN`; abort on any
   product other than `mustang`.
3. Capture stock Android and bootloader baselines, including the fastboot
   partition sizes listed in "Current Gates".
4. Save a host-side metadata image if stage0 or recovery can read it safely:
   `dd if=/dev/block/by-name/metadata of=<host>/metadata-pre-d6.img bs=1M`.
5. Confirm the staged stock `init_boot`, factory image, and wipe-capable
   restore flow are still present and hash-verified.

Write:

1. Boot the signed-off Pixel D6 image through the proven `init_boot` wrapper
   lane.
2. Mount `/dev/block/by-name/metadata` as the existing Pixel stage0 path does.
3. Create only `/expose-metadata/d6/...` files needed for the rootfs and
   marker proof.
4. Unmount metadata before reboot or handoff.

Power-cycle proof:

1. Power off the device.
2. Re-enter the documented Expose boot path.
3. From the on-screen Expose shell, read
   `/expose-metadata/d6/marker.txt` and record the exact contents.

Rollback:

1. Use `fastboot -s 63180DLCQ000AN erase metadata` as the first expected
   rollback if P-GREEN has already proven that path.
2. If stock Android does not recover cleanly, use the staged factory image
   flow with wipe, which includes `erase userdata` and `erase metadata`.
3. Re-capture stock fingerprint, fastboot partition sizes, slot state, and
   lock/unlock state after rollback.

## Sign-off

Pixel metadata is approved for a first destructive S1b write only after:

- [x] A host-side rootfs bundle exists and fits inside the 16,777,216-byte
      guard.
- [x] P-GREEN bootloader baseline has captured fastboot slot, lock state, and
      `partition-size:metadata`.
- [x] P-GREEN unlock transition is recorded.
- [x] P-GREEN post-restore stock Android and unlocked bootloader recaptures
      are reviewed on physical serial `63180DLCQ000AN`.
- [x] P-GREEN qualification smoke passes after those recaptures.
- [x] A run capsule names the exact boot image, rootfs bundle, metadata target,
      board claim, pre/post evidence, and rollback path.
- [ ] Charlie has reviewed this doc and recorded approval here.

Approved by: _________________________ Date: __________

Approval applies only to `metadata` on the unit named in the run capsule.
`userdata`, `userdata_exp.ai`, `super`, slotted boot-chain partitions, GPT
modification, and identity/private state partitions remain out of scope.

## Open Questions

- P-GREEN still needs a fresh destructive pre-write capture immediately before
  any metadata-rootfs phone run; the earlier post-restore recapture and
  qualification are necessary but not sufficient.
- The exact stock Android behavior after `/metadata/d6` files exist is not yet
  recorded.
- Pixel D6 still lacks D4 keyboard input, an on-screen shell loop, and a final
  no-handoff/control story, so this decision only removes one storage-planning
  blocker.
