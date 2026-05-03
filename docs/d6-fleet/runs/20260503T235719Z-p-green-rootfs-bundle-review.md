# 20260503T235719Z P-GREEN Pixel D6 Metadata Rootfs Bundle Review

Lane: `P-GREEN`
Attention: unattended
Status: complete
Classification: host-side artifact review only

## Purpose

Review the staged Pixel D6 metadata-rootfs bundle before any destructive
storage work is eligible for approval. This does not touch a phone, does not
claim board resources, and does not authorize a metadata write.

## Inputs

- Bundle:
  `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260503T234446Z-pixel-d6-metadata-rootfs`
- Expected lane: `P-GREEN`
- Expected serial: `63180DLCQ000AN`
- Expected product: `mustang`
- Expected target directory: `/expose-metadata/d6`
- Payload size guard: `16777216` bytes

## Command

```sh
./scripts/review-pixel-d6-metadata-rootfs-bundle.sh \
  /Users/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260503T234446Z-pixel-d6-metadata-rootfs
```

## Result

The reviewer returned `result=PASS`.

- `pass_count=38`
- `gap_count=0`
- Manifest target lane/serial/product matched `P-GREEN` /
  `63180DLCQ000AN` / `mustang`.
- Manifest target directory and marker target were both
  `/expose-metadata/d6`.
- Recalculated payload size matched the manifest: `2369087` bytes.
- Payload stayed under the `16777216` byte guard.
- Required payload files existed and were executable where expected:
  `d6/bin/busybox`, `d6/init`, `d6/marker.txt`, and
  `d6/evidence/README.txt`.
- The payload init shebang targets `/expose-metadata/d6/bin/busybox`.
- All `SHA256SUMS` entries matched, including tarball sha256
  `a8fe13c87b339918abbac12a9572ad0938fa5d197cda479cb5bfac405fc33116`.
- Tarball entries stay under `d6/`.

## Gate Status

This closes only the host-side bundle review gap. P-GREEN destructive metadata
work remains blocked on bootloader baseline, unlock/restore proof,
pre-write partition-size capture, board claim, a signed-off Pixel D6 boot
image/write capsule, and Charlie sign-off in
`docs/pixel-rootfs-target-decision.md`.
