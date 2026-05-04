# 20260504T031143Z P-LAVENDER D6 Rootfs Write Capsule

Lane: `P-LAVENDER`
Attention: attended or explicitly recovery-safe semi-attended only
Status: blocked-prepared; no write approval
Classification: future D6 metadata-rootfs write capsule

## Purpose

Pre-stage the exact first P-LAVENDER D6 metadata-rootfs write shape so a later
attended window does not need to improvise target, hashes, stop conditions, or
rollback. This capsule does not authorize a phone-side write. It may only run
after the gates below are closed and the board explicitly claims the required
resources.

## Capsule

```yaml
capsule_version: 1
lane_id: P-LAVENDER
device:
  name: Pixel 10a Lavender
  serial: 5B281JEA315841
  product: stallion
  expected_stock_build: google/stallion/stallion:16/CP1A.260405.005/15001963:user/release-keys
host:
  name: build-machine
  repo: /tmp/expose-p-lavender-watch
  source_ref: 49b2994
board_claims_required:
  - operator
  - build-machine-adb-server
  - build-machine-fastboot
  - build-machine-usb-p-lavender
  - pixel-destructive-write
  - metadata-destructive-write
serial_pinning:
  adb: adb -s 5B281JEA315841
  fastboot: fastboot -s 5B281JEA315841
preconditions:
  - docs/d6-fleet/runs/20260504T004408Z-p-lavender-stock-restore-proof.md remains the accepted restore proof
  - post-restore stock Android recapture passes on serial 5B281JEA315841 and product stallion
  - post-restore bootloader recapture passes on serial 5B281JEA315841, product stallion, unlocked=yes
  - active slot is captured from fastboot immediately before the run
  - scripts/run-p-lavender-postrestore-qualification-chain.sh --execute has reviewed PASS after those recaptures
  - docs/pixel-10a-rootfs-target-decision.md is approved by Charlie or a successor doc supersedes it
  - board claims and matching filesystem locks are held by P-LAVENDER for every claim listed above
  - operator is present, or a newer board decision explicitly marks this capsule recovery-safe semi-attended
stop_conditions:
  - any required board claim or filesystem lock is missing
  - any serial is not 5B281JEA315841
  - any product is not stallion
  - stock Android build fingerprint differs from CP1A.260405.005 without an updated capsule
  - post-restore bootloader current-slot is missing or inconsistent with the selected init_boot slot
  - metadata partition is missing, slotted, not 0x4000000 bytes, or not mapped to /dev/block/by-name/metadata
  - boot image, init_boot image, stock restore image, or rootfs bundle hash differs from this capsule
  - reviewer output has any gap or failure
  - phone does not return to a known stock or bootloader state during preflight
artifacts:
  source_boot_image:
    path: /home/ccheever/expose-build/firmware/pixel-10a/probe-images/p-lavender-common-gki-builtin-initramfs-poll-handoff-001/boot.img
    sha256: 168b03e15c4dc1fdaa71c245a16a1345a38bd1a1dc219b24026f508edd3886d2
  probe_init_boot:
    path: /home/ccheever/expose-build/images/p-lavender-init-boot-wrapper-handoff-storage-smoke-001/init_boot.img
    sha256: 71def6cff76f862913aa66ca51843c72b1344dacf8e5b2feff14b9f606ef3b07
    wrapper_mode: expose-init-poll-handoff-with-build-prop
  stock_init_boot_restore:
    path: /home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-cp1a.260405.005-factory-3ad1a9c1/unpacked/image/init_boot.img
    sha256: 2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea
  rootfs_bundle:
    path: /home/ccheever/expose-build/firmware/pixel-10a/d6-rootfs-bundles/20260504T030822Z-p-lavender-d6-metadata-rootfs-source-doc-pin-001
    label: p-lavender-d6-metadata-rootfs-source-doc-pin-001
    tar_sha256: 9153731257679f9964c6de2c4ef9ecd6507300ca7ea484aa5825765a567903d5
    manifest_sha256: 35592aee3eb3b92ab40517c8e3b14bb4e503332835cd54e9da4fde9196aab0da
    sha256sums_sha256: 535c9044fa83a5dc757728b5624ef186f0a44d0ce053b70be8da25b87cd18e70
    target_dir: /expose-metadata/d6
    source_ref: 601d934caedf0c7d55796c519715fc37c4cd5dc5
    rootfs_doc: docs/pixel-10a-rootfs-target-decision.md
writes:
  target_partition: metadata
  target_block_path: /dev/block/by-name/metadata
  target_namespace: /expose-metadata/d6
  allowed_files:
    - /expose-metadata/d6/bin/busybox
    - /expose-metadata/d6/init
    - /expose-metadata/d6/marker.txt
    - /expose-metadata/d6/evidence/
  forbidden_targets:
    - userdata
    - super
    - boot
    - init_boot
    - vendor_boot
    - vendor_kernel_boot
    - dtbo
    - vbmeta
    - identity/private/calibration partitions
pre_write_evidence:
  - stock Android recapture summary
  - bootloader recapture summary including current-slot and getvar all
  - rootfs bundle review log with result=PASS
  - metadata preimage if a safe read path exists; otherwise bounded metadata filesystem inventory from the Expose boot
proof:
  write_readback: from Expose-owned shell, cat /expose-metadata/d6/marker.txt and record exact marker contents
  reboot_persistence: reboot through the documented Expose path and re-read marker.txt from the on-screen shell
  power_cycle_persistence: physically power-cycle, re-enter documented Expose path, and re-read marker.txt from the on-screen shell
rollback:
  primary: fastboot -s 5B281JEA315841 erase metadata && fastboot -s 5B281JEA315841 reboot
  fallback: run the guarded CP1A.260405.005 factory restore-with-wipe flow already proven in docs/d6-fleet/runs/20260504T004408Z-p-lavender-stock-restore-proof.md
  post_rollback: re-capture stock Android and bootloader facts
forbidden_post_steps:
  - no userdata writes
  - no super writes
  - no GPT edits
  - no boot-chain writes beyond the already reviewed qualification wrapper and stock init_boot restore
  - no borrowing P-GREEN or P-MUSTANG evidence as P-LAVENDER proof
```

## Current Gate

The latest watcher status remains blocked:

```text
timestamp_utc=20260504T031045Z
lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
recapture_result=DRY_RUN_USB_ONLY
recapture_adb_state=absent
recapture_fastboot_present=no
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=25
next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader
```

## Conclusion

This capsule closes the paperwork shape for the future first metadata-rootfs
write, but it does not approve or perform that write. The immediate unblock is
still physical transport: enable and authorize USB debugging on Lavender, or
put Lavender in bootloader/fastboot and leave it connected.
