# 20260504T031620Z Nothing Rootfs Embed Builder Hook

Lane: `N-PINK` / `N-CLEAR`
Attention: unattended
Status: ready, not phone-run
Classification: builder plumbing for future approved D6 metadata-rootfs images

## Purpose

Teach the Nothing builtin-initramfs boot-image builder to embed a reviewed D6
rootfs payload at `/expose-d6-rootfs` without hand-copying files through the
generic extra-firmware path. This keeps future Nothing metadata-rootfs probe
images tied to a concrete reviewed bundle or source directory.

## Change

`scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh` now accepts:

```text
EXPOSE_D6_ROOTFS_BUNDLE_DIR
EXPOSE_D6_ROOTFS_SOURCE_DIR
```

The variables are mutually exclusive. A bundle directory may contain either
`payload/d6` or a direct `d6` directory. The selected source is copied into the
initramfs at:

```text
/expose-d6-rootfs
```

Safety checks:

- reject setting both rootfs source variables;
- reject a bundle without `payload/d6` or `d6`;
- reject rootfs sources containing symlinks;
- require `/expose-d6-rootfs/bin/busybox`;
- require `/expose-d6-rootfs/init`;
- write `d6-rootfs-manifest.txt` with mode, sha256, and initramfs paths.

`scripts/collect-nothing-d6-metadata-rootfs-evidence.sh` now points its `@ref`
to `LLP 0120#s1-writable-persistent-rootfs`.

## Validation

```text
bash -n scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh scripts/collect-nothing-d6-metadata-rootfs-evidence.sh
git diff --check
scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh --help | rg 'EXPOSE_D6_ROOTFS|expose-d6-rootfs|Mutually'
```

The full builder was not run on this Mac because the script targets the Linux
builder environment and uses Linux-specific tools such as `find -printf` and
`stat -c`.

## Result

No phone command was run and no D6 gate advanced. This prepares a cleaner,
reviewable path for future approved Nothing metadata-rootfs boot images after
the volatile keyboard-shell gate and target sign-off are complete.
