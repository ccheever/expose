# 20260504T043059Z N-CLEAR Metadata Rootfs Host Staging

Lane: `N-CLEAR`
Attention: unattended
Status: host-staged / no phone run
Classification: approved-target rootfs staging; non-destructive

## Purpose

After Charlie approved the Clear `metadata` target, stage the Clear-specific
rootfs pieces needed for a future D6 shell run without touching the phone.

No `adb`, `fastboot`, reboot, flash, mount, or metadata write was run. The
current N-CLEAR blocker remains repeatable built-in display text.

## Payload RC

Clear now has a self-identifying metadata-rootfs shell payload:

```text
path=src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-foreground-keyboard-shell-d6-clear-metadata-rootfs-target.rc
sha256=8c60a9e4c516f0c1d1c577dacba6958a1459d19d56d2ca084cad1220a688fbcd
repo_commit=7456d4929dde1b32eed9dd7c7c282a35c9600541
```

It writes Clear labels under `/expose-metadata/d6`, seeds the expected marker
as `MARK_CLEARD6_expected`, and launches:

```text
drm-keyboard-shell-session-nothing-ssusb-loop d6-clear-metadata-rootfs-shell ...
```

When a future visible shell run is approved, the operator command sequence is:

```text
STATUS
MARK CLEARD6
READMARK
DONE
```

## Rootfs Bundle

Host-side bundle build:

```text
label=n-clear-d6-metadata-rootfs-approved-001
created_utc=20260504T043059Z
repo_commit=7456d4929dde1b32eed9dd7c7c282a35c9600541
repo_dirty=no
bundle_dir=/Users/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T043059Z-n-clear-d6-metadata-rootfs-approved-001
target_dir=/expose-metadata/d6
metadata_budget_bytes=16777216
payload_bytes=2369059
busybox_sha256=78d159f088f53d38f4c6bc0963b2b3afcb666a25dcb60b116414e537c6faa2c9
busybox_size=2368240
manifest_sha256=fc7036030112cf4325e86e8ce9eee6a3f941147ca88d85d54bb3a191d4e8ff50
sha256sums_sha256=367fc42451380242fa175ac521b631b0dfa2e3163e94bfabbd21a0693bc06739
tar_sha256=53a3fb81d296c78d717aea35dac8c733288258ae4b8a29790e489671135fa6da
```

Payload contents:

```text
0755 2368240 d6/bin/busybox
0755 252     d6/init
0644 342     d6/marker.txt
0644 225     d6/evidence/README.txt
```

Review:

```text
scripts/review-nothing-d6-metadata-rootfs-bundle.sh \
  /Users/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T043059Z-n-clear-d6-metadata-rootfs-approved-001

pass_count=37
gap_count=0
result=PASS
```

## Gates

This staging does not authorize or schedule a destructive run. A future Clear
metadata-rootfs phone run still requires:

- repeatable built-in display text on Clear;
- a fresh destructive run capsule naming the exact boot image and source ref;
- current board claims for `operator`, `this-mac-usb`,
  `powered-hub-keyboard`, and `metadata-destructive-write`;
- a current recovery bundle and serial-pinned rollback path for
  `00339362A001843`;
- proof that the same Clear route can show `EXPOSE D6 SHELL`, accept the typed
  command sequence, write `/expose-metadata/d6`, and read it back after reboot
  and physical power cycle.
