# 20260504T011900Z P-LAVENDER Host Artifact Review

Lane: `P-LAVENDER`
Attention: unattended
Status: host artifacts staged; phone run still blocked on post-restore recapture
Classification: build-only / static review

## Purpose

Use the post-restore `CP1A.260405.005` stock facts to prepare the smallest
Pixel 10a-specific stage0 smoke artifacts without touching the phone. This run
does not flash, boot, or probe P-LAVENDER. It exists so the next attended window
can spend time on post-restore captures and a guarded smoke decision instead of
waiting on a cold kernel checkout/build.

## Transport Check

P-LAVENDER did not appear in ADB or fastboot during the post-build checks. The
build host still saw Pixel USB devices as MTP:

```text
Bus 004 Device 019: ID 18d1:4ee1 Google Inc. Nexus/Pixel Device (MTP)
Bus 004 Device 023: ID 18d1:4ee1 Google Inc. Nexus/Pixel Device (MTP)
```

No phone command beyond transport listing was run.

## Stock Inputs

- Factory layout:
  `/home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-cp1a.260405.005-factory-3ad1a9c1`
- Stock `init_boot.img` SHA-256:
  `2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea`
- Stock `boot.img` SHA-256:
  `1ceccc8279e2c35e470eaffeecf98f77e8c5f6a08d9eaf31a008a473d4406b2e`
- `android-info.txt` requires board `stallion`, bootloader
  `stallion-16.4-14791556`, and baseband
  `g5400i-251201-260127-B-14784805`.

Stock boot inspection mapped `CP1A.260405.005` to:

```text
kernel_release=6.1.145-android14-11-gfa1d6308d1fe-ab14691759
common_tag=android14-6.1-2025-09_r22
common_commit=fa1d6308d1fe803c3fdebcd3ee6f7a1155fc3462
```

The older factory image maps to `android14-6.1-2025-08_r8`
(`c1de4747ac591582dce61ce3143a25cccdef3442`) and was not used for the staged
post-restore artifacts.

## Staged Artifacts

### Source-Built Boot Image

Builder: `expose-builder-pixel-a`

Source checkout:
`/home/ccheever/expose-build/kernel/pixel-10a/common-android14-6.1-2025-09-r22`

Run-facing copy on `build-machine`:
`/home/ccheever/expose-build/firmware/pixel-10a/probe-images/p-lavender-common-gki-builtin-initramfs-poll-handoff-001/boot.img`

SHA-256:
`168b03e15c4dc1fdaa71c245a16a1345a38bd1a1dc219b24026f508edd3886d2`

The artifact uses:

- public Android common/GKI source at
  `fa1d6308d1fe803c3fdebcd3ee6f7a1155fc3462`
- `BUILD_NUMBER=14691759`
- built-in initramfs source:
  `/home/ccheever/expose-build/initramfs/pixel-10a-p-lavender-common-gki-builtin-initramfs-poll-handoff-001/root`
- boot cmdline:
  `rdinit=/expose-init init=/expose-init expose.probe=p_lavender_common_gki_builtin_initramfs_poll_handoff_001 panic=30`

Review evidence on `build-machine`:

- `manifest.txt`
- `inputs.txt`
- `build.log`
- `kernel-inspection-summary.txt`
- `builtin-initramfs.manifest`

Important limitation: this is a public common/GKI comparison artifact. No
Pixel 10a Tensor G4 device-kernel source tree was proven.

### Init Boot Wrapper

Run-facing path on `build-machine`:
`/home/ccheever/expose-build/images/p-lavender-init-boot-wrapper-handoff-storage-smoke-001/init_boot.img`

SHA-256:
`71def6cff76f862913aa66ca51843c72b1344dacf8e5b2feff14b9f606ef3b07`

Static review:

- wrapper mode: `expose-init-poll-handoff-with-build-prop`
- `ro.bootimage.build.id=CP1A.260405.LAV001`
- storage probe enabled
- UFS driver diagnostic enabled
- display and USB role diagnostics disabled
- stock `/init` preserved as `/init.expose-stock`
- stock-init backup comparison: `stock_init_backup_matches=yes`
- AVB hash footer restored with `Algorithm: NONE`, matching the existing
  unlocked-device Pixel probe pattern

Review evidence:
`/home/ccheever/expose-build/images/p-lavender-init-boot-wrapper-handoff-storage-smoke-001/review`

## Script Change

`scripts/build-pixel-10-pro-xl-builtin-initramfs-boot-probe.sh` was updated so
the initramfs-root safety prefix and generated artifact limitation/product hints
can be overridden. Defaults remain `pixel-10-pro-xl` / `mustang`; this was
needed to keep the Pixel 10a build directory honestly labeled as `pixel-10a`
without weakening the existing safe-prefix guard.

## Result

Host-only artifact preparation advanced. P-LAVENDER now has a staged,
Pixel 10a-specific source-built `boot.img` candidate and a staged `stallion`
`init_boot` wrapper candidate on the phone host.

This is not authorization to run them. The next phone work is still blocked
until P-LAVENDER is ADB-authorized or manually placed into bootloader so the
post-restore Android and bootloader recaptures can be recorded. A future smoke
must capture the active slot immediately before flashing any `init_boot`
partition, claim build-machine resources, and restore the stock
`CP1A.260405.005` `init_boot.img` in the same run.
