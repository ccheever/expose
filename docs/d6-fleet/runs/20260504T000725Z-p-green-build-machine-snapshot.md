# 20260504T000725Z P-GREEN Build-Machine Clean Snapshot

Lane: `P-GREEN`
Attention: unattended
Status: complete
Classification: host-side staging only

## Purpose

Stage a clean current P-GREEN command workspace on `build-machine` without
touching the dirty shared checkout at `/home/ccheever/projects/expose`.

The shared checkout is behind `origin/main` and has many local modifications,
so it does not contain the P-GREEN reviewers added for the next operator
window. Rather than pulling or resetting that tree, this run unpacked the
committed local `HEAD` into a lane-specific snapshot.

## Result

- Snapshot:
  `/home/ccheever/projects/expose-p-green-main-20260504T000702Z`
- Stable link:
  `/home/ccheever/projects/expose-p-green-main`
- Source: local committed `HEAD` archived with `git archive`.
- Phone interaction: none.
- ADB/fastboot interaction: none.

The following checks passed on `build-machine`:

```sh
test -x /home/ccheever/projects/expose-p-green-main/scripts/review-pixel-10-pro-xl-bootloader-state.sh
test -x /home/ccheever/projects/expose-p-green-main/scripts/review-pixel-10-pro-xl-restore-run.sh
test -x /home/ccheever/projects/expose-p-green-main/scripts/review-pixel-d6-metadata-rootfs-bundle.sh
bash -n /home/ccheever/projects/expose-p-green-main/scripts/review-pixel-10-pro-xl-bootloader-state.sh \
  /home/ccheever/projects/expose-p-green-main/scripts/review-pixel-10-pro-xl-restore-run.sh \
  /home/ccheever/projects/expose-p-green-main/scripts/review-pixel-d6-metadata-rootfs-bundle.sh \
  /home/ccheever/projects/expose-p-green-main/scripts/capture-pixel-10-pro-xl-bootloader-state.sh \
  /home/ccheever/projects/expose-p-green-main/scripts/restore-pixel-10-pro-xl-stock.sh
```

## Gate Status

Future P-GREEN operator-window commands should run from
`/home/ccheever/projects/expose-p-green-main` unless that link is deliberately
refreshed or replaced. This avoids relying on the stale shared checkout while
leaving other lanes' build-machine state untouched.
