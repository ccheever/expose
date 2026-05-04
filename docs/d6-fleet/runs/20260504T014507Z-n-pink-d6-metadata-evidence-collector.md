# 20260504T014507Z N-PINK D6 Metadata Evidence Collector

Lane: `N-PINK`
Attention: unattended
Status: ready, not run on phone
Classification: read-only post-run evidence tooling

## Purpose

Add a read-only collector for `/metadata/d6` after a future N-PINK
metadata-rootfs run. The destructive payload writes the D6 rootfs marker,
transcript, phase, kmsg snippets, and file lists under that directory; the
collector gives the operator a repeatable way to copy those files after stock
Android returns.

## Script

```text
scripts/collect-nothing-d6-metadata-rootfs-evidence.sh
```

The script:

- requires a serial, such as `003163628001520`;
- uses only serial-pinned `adb`;
- lists regular files under `/metadata/d6`;
- copies safe relative paths into a timestamped local evidence directory;
- writes `summary.txt`, `metadata-d6-files.txt`, copied files, and `SHA256SUMS`;
- does not flash, reboot, erase, mount, chmod, or write to the phone.

## Verification

Syntax and usage checks:

```sh
bash -n scripts/collect-nothing-d6-metadata-rootfs-evidence.sh
scripts/collect-nothing-d6-metadata-rootfs-evidence.sh --help
```

No phone command was run by this verification.

## Future Use

After the blocked metadata-rootfs destructive capsule runs and stock Android
returns, use:

```sh
EXPOSE_BUILD_ROOT=/Users/ccheever/expose-build \
  scripts/collect-nothing-d6-metadata-rootfs-evidence.sh \
    --serial 003163628001520 \
    --label n-pink-current-metadata-rootfs-shell-001 \
    --adb /path/to/adb
```

If the collector passes, its output directory becomes candidate evidence for
`rootfs_write_readback_evidence` in the `scripts/audit-n-pink-d6-completion.sh`
claimed-run manifest. It still does not prove reboot or power-cycle persistence
unless those later captures are performed and recorded separately.
