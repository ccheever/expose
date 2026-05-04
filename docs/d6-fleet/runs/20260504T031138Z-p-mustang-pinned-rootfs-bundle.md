# 20260504T031138Z P-MUSTANG Pinned Rootfs Bundle

Lane: `P-MUSTANG`
Attention: unattended
Status: ready, current gate blocked
Classification: host-side rootfs artifact prep; no phone payload

## Purpose

Rebuild the Porcelain-targeted Pixel D6 metadata-rootfs bundle with the new
source/doc pinning fields from commit `601d934`, then make the P-MUSTANG intake
checker use that pinned bundle by default.

This does not authorize a Pixel metadata write. No `adb`, `fastboot`, flash,
boot, reboot, or phone-side write was run for the bundle build or review.

## Bundle

Path:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260504T030851Z-p-mustang-d6-metadata-rootfs-pinned
```

Build manifest:

```text
label=p-mustang-d6-metadata-rootfs-pinned
created_utc=20260504T030851Z
target_lane=P-MUSTANG
target_serial=58160DLCQ001ZL
target_product=mustang
target_dir=/expose-metadata/d6
metadata_budget_bytes=16777216
payload_bytes=2369128
busybox_sha256=78d159f088f53d38f4c6bc0963b2b3afcb666a25dcb60b116414e537c6faa2c9
busybox_size=2368240
source_ref=601d934caedf0c7d55796c519715fc37c4cd5dc5
rootfs_doc_path=docs/pixel-rootfs-target-decision.md
```

## Review

Command shape:

```sh
EXPECTED_LANE=P-MUSTANG \
EXPECTED_SERIAL=58160DLCQ001ZL \
EXPECTED_PRODUCT=mustang \
EXPECTED_SOURCE_REF=601d934caedf0c7d55796c519715fc37c4cd5dc5 \
EXPECTED_ROOTFS_DOC_PATH=docs/pixel-rootfs-target-decision.md \
scripts/review-pixel-d6-metadata-rootfs-bundle.sh \
  /home/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260504T030851Z-p-mustang-d6-metadata-rootfs-pinned
```

Result:

```text
PASS  source_ref - 601d934caedf0c7d55796c519715fc37c4cd5dc5
PASS  rootfs_doc_path - docs/pixel-rootfs-target-decision.md
PASS  marker_source_ref - 601d934caedf0c7d55796c519715fc37c4cd5dc5
PASS  marker_docs - docs/pixel-rootfs-target-decision.md
pass_count=42
gap_count=0
result=PASS
```

## Script Changes

- `scripts/check-p-mustang-max77759-intake.sh` now defaults to the pinned
  P-MUSTANG bundle and records the expected rootfs source/doc fields in status
  output.
- `scripts/audit-p-mustang-d6-completion.sh` now passes optional
  `EXPECTED_ROOTFS_SOURCE_REF` and `EXPECTED_ROOTFS_DOC_PATH` through to the
  nested rootfs bundle reviewer.

## Verification

P-MUSTANG intake against the new default bundle:

```text
rootfs_bundle=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260504T030851Z-p-mustang-d6-metadata-rootfs-pinned
rootfs_expected_source_ref=601d934caedf0c7d55796c519715fc37c4cd5dc5
rootfs_expected_doc_path=docs/pixel-rootfs-target-decision.md
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_pass_count=2
d6_audit_gap_count=29
intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE
exit_status=3
```

P-MUSTANG lane status still blocks as expected:

```text
green_d6_audit_result=FAIL_D6_INCOMPLETE
green_d6_audit_gap_count=25
intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
lane_status=BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
```

## Result

Host-side rootfs prep is stronger, but P-MUSTANG remains blocked. The lane still
lacks keyboard shell input, rootfs write/readback, persistence, recovery
manifest evidence, and non-operator reproduction on Porcelain.
