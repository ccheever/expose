# N-CLEAR AIQE Inventory Artifact 151

Time: 2026-05-04T00:47:34Z
Lane: `N-CLEAR`
Agent: Codex N-CLEAR
Attention: build-only, no phone contact
Result: artifact staged, not run

## Goal

Stage a passive RM69260 panel-feature inventory artifact that can answer whether the AIQE scaler panel-feature surface is live on Clear before any write candidate is built. The artifact uses the upgraded `drm-panel-feature-inventory` command from commit `848311d`, which writes a self-contained property report and emits full panel-feature blob chunks through retained kmsg/ACM/PMSG markers.

## Artifact

- Label: `bootimg-d6-clear-drm-rm69260-aiqe-inventory-acm-151`
- Local image: `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-aiqe-inventory-acm-151/boot.img`
- Builder image: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-aiqe-inventory-acm-151/boot.img`
- `boot.img` sha256: `27f7b09bee95c4d83fb0007a4f90a7832e4ba4edcf14094d31a2ae871bfda9df`
- Replacement kernel sha256: `6f31f0f5e8fd145ba9fd714accbf78b68d90e020d1c864d28e732953686f7db2`
- Payload tool sha256: `54ce166e26dd498a4e20345ee6090dfed8524f84bcefa04dd6ba945353ddd556`
- Payload RC sha256: `e0e13f26f2d4327dd7e678db5f2136c51107e5cab4a982f8e8ad995cabf7d1ce`
- Stage0 payload manifest sha256: `7e547a9dae4f7d5814ebe6abf86a751bf35a716257898b7acf900aa3545981fe`
- Built-in initramfs manifest sha256: `a2bb3d8740818afa43d180cce9e13248fa8bf69661d80949651d865d23eb02df`
- Source commit: `848311dc41c12cd018a5ee67212e8bd2a9b83fea` (`phase0: retain panel feature inventory details`)
- Source tree status at build: `repo_dirty=no`

## Command Plan

1. Claim `this-mac-usb` and create `~/.expose/d6-fleet/locks/this-mac-usb.lock`.
2. Confirm Clear serial `00339362A001843` is attached and no other lane holds the Mac USB claim.
3. Run `scripts/run-nothing-phone-boot-probe.sh` with `BOOT_IMAGE` pointing at the local image, ACM monitor enabled, final ACM `reboot`, and label `d6-clear-drm-rm69260-aiqe-inventory-acm-151-nowrap`.
4. If the runner returns to fastboot, use serial-pinned `fastboot -s 00339362A001843 reboot`, then collect Android-side evidence.
5. Release the board claim and lock after documenting the result.

## Expected Evidence

- `panel-feature-drm.txt` starts with the normal summary and then contains `format=drm_panel_feature_report_v1`.
- AIQE-related live properties should appear as `prop`, `prop_meta`, and, if nonzero, `blob`/`blob_chunk` records.
- If the AIQE scaler blob is present, recover contiguous `payload_drm_blob_report_chunk` records for the relevant AIQE property name from kmsg/ACM/PMSG evidence before designing any DRM write candidate.

## Recovery

This is a temporary `fastboot boot` artifact. It does not perform a DRM property write beyond the existing diagnostic `TEST_ONLY` smoke command in the inventory RC, and it does not write metadata rootfs. Expected recovery is stock Android or fastboot followed by serial-pinned `fastboot reboot`.
