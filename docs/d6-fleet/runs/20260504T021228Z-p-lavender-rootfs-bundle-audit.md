# 20260504T021228Z P-LAVENDER Rootfs Bundle Audit

Lane: `P-LAVENDER`
Attention: unattended
Status: host artifact complete; D6 audit incomplete
Classification: host-side rootfs artifact / D6 audit

## Purpose

Prepare the non-destructive P-LAVENDER Pixel D6 metadata-rootfs bundle and run
the Lavender D6 completion audit against it. This does not call `adb`,
`fastboot`, reboot, flash, or write to any phone storage.

## Artifact

- Bundle:
  `/home/ccheever/expose-build/firmware/pixel-10a/d6-rootfs-bundles/20260504T021228Z-p-lavender-d6-metadata-rootfs-audit`
- Label:
  `p-lavender-d6-metadata-rootfs-audit`
- Target lane/serial/product:
  `P-LAVENDER` / `5B281JEA315841` / `stallion`
- Target directory:
  `/expose-metadata/d6`
- Payload bytes:
  `2369102`
- Metadata budget:
  `16777216`
- BusyBox sha256:
  `78d159f088f53d38f4c6bc0963b2b3afcb666a25dcb60b116414e537c6faa2c9`
- BusyBox size:
  `2368240`

Key hashes:

```text
9b72bbe5c145ac47a1a081d15dec989ee6e0bd56f45418edea3c0ad4f27632c3  SHA256SUMS
40fc91c8a01c137dc590b98a0816fd798309acc6227175ee07d1ec153f52b53b  manifest.txt
d8ee1af823337251dee7425b02acbe7080802886f3fa051046d5ddd083db87a7  p-lavender-d6-metadata-rootfs-audit.tar
40fc91c8a01c137dc590b98a0816fd798309acc6227175ee07d1ec153f52b53b  build.log
31ade2b1fc78b298caecd5e5efd2c50a7820874a35f1f3cce7f96ecbf7c5d30f  review.log
6756331cd759c1bdf903e4af67e0afe18b3fee398b83d7b6df2a94247353202a  d6-audit.log
```

## Review

Command:

```sh
BUNDLE_LABEL=p-lavender-d6-metadata-rootfs-audit \
TARGET_LANE=P-LAVENDER \
TARGET_SERIAL=5B281JEA315841 \
TARGET_PRODUCT=stallion \
OUTPUT_DIR=/home/ccheever/expose-build/firmware/pixel-10a/d6-rootfs-bundles/20260504T021228Z-p-lavender-d6-metadata-rootfs-audit \
./scripts/build-pixel-d6-metadata-rootfs-bundle.sh

EXPECTED_LANE=P-LAVENDER \
EXPECTED_SERIAL=5B281JEA315841 \
EXPECTED_PRODUCT=stallion \
./scripts/review-pixel-d6-metadata-rootfs-bundle.sh \
  /home/ccheever/expose-build/firmware/pixel-10a/d6-rootfs-bundles/20260504T021228Z-p-lavender-d6-metadata-rootfs-audit
```

Review result:

```text
pass_count=38
gap_count=0
result=PASS
```

## D6 Audit

Command:

```sh
./scripts/audit-p-lavender-d6-completion.sh \
  --rootfs-bundle /home/ccheever/expose-build/firmware/pixel-10a/d6-rootfs-bundles/20260504T021228Z-p-lavender-d6-metadata-rootfs-audit
```

Audit result:

```text
usb_candidate_verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW
usb_candidate_downstream=no
usb_candidate_hid=no
usb_candidate_input=no
pass_count=2
gap_count=29
audit_result=FAIL_D6_INCOMPLETE
```

The two passing checks were the USB comparator execution and the host-side
P-LAVENDER rootfs bundle review. Every real D6 gate remains missing because no
P-LAVENDER D6 run exists.

## Result

Complete as host-side artifact prep only. P-LAVENDER remains blocked on
ADB/fastboot transport and still lacks post-restore stock Android recapture,
post-restore unlocked bootloader recapture, qualification smoke, display text,
keyboard input, rootfs write/readback, reboot and power-cycle persistence, and
non-operator reproduction.
