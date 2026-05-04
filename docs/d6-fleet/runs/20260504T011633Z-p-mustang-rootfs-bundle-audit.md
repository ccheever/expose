# 20260504T011633Z P-MUSTANG Pixel D6 Metadata Rootfs Bundle Audit

Lane: `P-MUSTANG`
Attention: unattended
Status: complete
Classification: host-side artifact prep plus read-only state check

## Purpose

Prepare and review a Porcelain-targeted Pixel D6 metadata-rootfs bundle so the
P-MUSTANG D6 completion auditor can distinguish "rootfs bundle missing" from
the remaining D4/D6 proof gaps. This does not authorize a Pixel metadata write,
does not boot a new phone payload, and does not reopen P-MUSTANG.

## Inputs

- Bundle:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260504T011633Z-p-mustang-d6-metadata-rootfs-audit`
- Expected lane: `P-MUSTANG`
- Expected serial: `58160DLCQ001ZL`
- Expected product: `mustang`
- Expected target directory: `/expose-metadata/d6`
- Payload size guard: `16777216` bytes
- Retained USB candidate evidence:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z`,
  prefix `expose-pixel-d4-017`

## Build Manifest

```text
label=p-mustang-d6-metadata-rootfs-audit
created_utc=20260504T011633Z
target_lane=P-MUSTANG
target_serial=58160DLCQ001ZL
target_product=mustang
target_dir=/expose-metadata/d6
metadata_budget_bytes=16777216
payload_bytes=2369099
busybox_sha256=78d159f088f53d38f4c6bc0963b2b3afcb666a25dcb60b116414e537c6faa2c9
busybox_size=2368240
```

Bundle hashes:

```text
SHA256SUMS sha256=a35cefd7e454ebfa1e68c3ff9efbe5f01198ea764604267779aae842af75066d
tar sha256=f46661471a2ef1dfc2ca90a4a2cf22c814fb136a6c0eb2207015bfb62ad2fa34
manifest sha256=cc501446e0f2fff7b7efc5f0944835971372f7711165f3755285a807e905e7c3
```

## Review Result

Command:

```sh
EXPECTED_LANE=P-MUSTANG \
EXPECTED_SERIAL=58160DLCQ001ZL \
EXPECTED_PRODUCT=mustang \
scripts/review-pixel-d6-metadata-rootfs-bundle.sh \
  /home/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260504T011633Z-p-mustang-d6-metadata-rootfs-audit
```

Result:

```text
pass_count=38
gap_count=0
result=PASS
```

The reviewer verified the manifest lane/serial/product, target directory,
payload size, required files, executable bits, checksum entries, and tarball
paths. This closes only the host-side bundle-review prerequisite for future
audits.

## D6 Audit Result

Command:

```sh
scripts/audit-p-mustang-d6-completion.sh \
  --baseline-dir /home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z \
  --baseline-prefix expose-pixel-d4-017 \
  --candidate-dir /home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z \
  --candidate-prefix expose-pixel-d4-017 \
  --rootfs-bundle /home/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260504T011633Z-p-mustang-d6-metadata-rootfs-audit
```

Result:

```text
usb_candidate_verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW
usb_candidate_downstream=no
usb_candidate_hid=no
usb_candidate_input=no
pass_count=2
gap_count=29
audit_result=FAIL_D6_INCOMPLETE
```

The rootfs bundle now passes inside the audit, but the retained 017 evidence is
still not a D6 candidate. It has no downstream keyboard/HID/input, no on-screen
shell loop, no rootfs write/readback, no reboot or physical power-cycle
persistence, no exact D6 image/rootfs/recovery manifest, and no non-operator
reproduction.

## Device State Check

After the operator reported returning Porcelain from bootloader to Android, a
serial-pinned read-only check on `build-machine` returned:

```text
adb_state=device
sys.boot_completed=1
fingerprint=google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys
fastboot_rows=0
```

No phone payload was booted, flashed, or written for this audit-prep step.

## Gate Status

P-MUSTANG remains a controlled evidence lane parked on stock Android. Future
Porcelain D6 claims must still pass the replication gate, candidate scanner,
and D6 completion auditor with concrete evidence paths. Destructive Pixel
metadata/rootfs work remains blocked by `docs/pixel-rootfs-target-decision.md`
and belongs to P-GREEN first after its restore, qualification, capsule, and
sign-off gates.
