# 20260504T031111Z N-PINK Metadata Rootfs Currentness Audit

Lane: `N-PINK`
Attention: unattended / host-only
Status: ready / no rebuild needed

## Purpose

Check whether the blocked metadata-rootfs destructive candidate needs to be
rebuilt after the current-source volatile `-002` rebuild and later fleet work.
This audit is host-only: no `adb`, no `fastboot`, no flash, no reboot, and no
phone probe.

## Inputs

```text
metadata_candidate=bootimg-d6-pink-current-rm69260-metadata-rootfs-shell-001
metadata_candidate_commit=f385e25a3989743ee1cdbf9de2a67512440d470f
builder_boot_img=/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-metadata-rootfs-shell-001/boot.img
rootfs_bundle=/home/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T012450Z-n-pink-d6-metadata-rootfs-001
```

## Source Currentness

The metadata candidate was built from commit `f385e25a3989743ee1cdbf9de2a67512440d470f`.
That commit already contains the D6-specific keyboard shell titles:

```text
EXPOSE D6 SHELL
EXPOSE D6 OK
```

The only current-source diff under the relevant phone payload code since that
commit is in `src/phase0/nothing-builtin-init/payload/expose-tool.c`, and it
adds later DRM target-smoke display options unrelated to
`drm-keyboard-shell-session-nothing-ssusb-loop` or
`expose-drm-rm69260-foreground-keyboard-shell-d6-metadata-rootfs-target.rc`.
The metadata-rootfs payload RC itself has not changed.

## Builder Verification

Builder host:

```text
host=expose-builder-pixel
```

Artifact and bundle hashes:

```text
49a95459759487d551f9a657d0edc8804ac323f436700f83862e1b92165a4c61  /home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-metadata-rootfs-shell-001/boot.img
boot_bytes=100663296
bundle_present=yes
f2f6e9f42c4cdd1620b14a1c7b80a05cec3d94c462a882afffdab3484ad1d50b  /home/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T012450Z-n-pink-d6-metadata-rootfs-001/manifest.txt
3ea8b54e1ebdd364d0d861634190706becce4455ec524b3329378cd12e702fbf  /home/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T012450Z-n-pink-d6-metadata-rootfs-001/SHA256SUMS
ce9d1cb9cd843421da98e883404cab7a3ff32711cf31e7fd56e653a8a9a142f3  /home/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T012450Z-n-pink-d6-metadata-rootfs-001/n-pink-d6-metadata-rootfs-001.tar
```

Rootfs seed payload:

```text
664 225 evidence/README.txt
664 332 marker.txt
755 2368240 bin/busybox
755 252 init
```

Remote reviewer result:

```text
pass_count=37
gap_count=0
result=PASS
```

## Result

Do not rebuild or stage a new metadata-rootfs image just for source freshness.
The existing builder-only `-001` candidate is still the right blocked artifact
for the later destructive gate, once the volatile keyboard shell, target
sign-off, board claim, and recovery preflight blockers clear.
