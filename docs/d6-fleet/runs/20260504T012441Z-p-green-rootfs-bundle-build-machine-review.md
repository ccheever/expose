# 20260504T012441Z P-GREEN Build-Machine Rootfs Bundle Review

Lane: `P-GREEN`
Attention: unattended
Status: complete
Classification: host-side rootfs artifact; no phone write

## Purpose

Stage and review a fresh P-GREEN Pixel D6 metadata-rootfs bundle on
`build-machine`, so future Green D6 audits can reference a host-side rootfs
artifact local to the same host that will run Pixel phone probes.

This did not call `adb`, `fastboot`, or write to a phone.

## Artifact

- Bundle:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260504T012419Z-p-green-d6-metadata-rootfs-audit`
- Label:
  `p-green-d6-metadata-rootfs-audit`
- Target lane/serial/product:
  `P-GREEN` / `63180DLCQ000AN` / `mustang`
- Target directory:
  `/expose-metadata/d6`
- Payload bytes:
  `2369095`
- Metadata budget:
  `16777216`
- BusyBox sha256:
  `78d159f088f53d38f4c6bc0963b2b3afcb666a25dcb60b116414e537c6faa2c9`
- BusyBox size:
  `2368240`

Key hashes:

```text
1dcb7fadf3f21e408deca5860e1ad438897a3841b023c132f3f4f91f42f21970  SHA256SUMS
07e4a7636e1c9859a8b9309386b010efe669e6e35870985d35c52e42ba5ec695  p-green-d6-metadata-rootfs-audit.tar
17b3a69617ab62dab24023606139518ace6c76a32a9b9feba9fa48d17e915f17  manifest.txt
```

## Review

Command:

```sh
cd /home/ccheever/projects/expose-p-green-main

EXPECTED_LANE=P-GREEN \
EXPECTED_SERIAL=63180DLCQ000AN \
EXPECTED_PRODUCT=mustang \
./scripts/review-pixel-d6-metadata-rootfs-bundle.sh \
  /home/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260504T012419Z-p-green-d6-metadata-rootfs-audit
```

Result:

```text
pass_count=38
gap_count=0
result=PASS
```

The reviewer verified lane/serial/product, target directory, payload size,
required files, executable bits, checksum entries, and tarball paths.

## D6 Audit Check

The P-GREEN D6 auditor was run with this rootfs bundle but with the retained
P-MUSTANG 017 USB split as both baseline and candidate:

```text
usb_candidate_verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW
usb_candidate_downstream=no
usb_candidate_hid=no
usb_candidate_input=no
pass_count=2
gap_count=29
audit_result=FAIL_D6_INCOMPLETE
```

This is the expected result. The rootfs bundle review now passes, but P-GREEN
still lacks live on-device display, keyboard shell input, rootfs write/readback,
reboot and power-cycle persistence, exact D6 run manifest, and non-operator
reproduction.

## Result

Complete as host-side artifact prep. Destructive Pixel metadata writes remain
blocked by `docs/pixel-rootfs-target-decision.md`, the missing Green
post-restore recaptures, qualification smoke, board claim, and explicit
sign-off.
