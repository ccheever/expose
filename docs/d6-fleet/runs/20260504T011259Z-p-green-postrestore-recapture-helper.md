# 20260504T011259Z P-GREEN Post-Restore Recapture Helper

Lane: `P-GREEN`
Attention: unattended preparation / semi-attended execution
Status: ready, target absent
Classification: host-side runner added; no phone capture performed

## Purpose

Add a guarded runner for the exact P-GREEN gap left after the unlock and
official restore proof: post-restore stock Android capture and post-restore
unlocked bootloader capture.

The helper defaults to a dry-run transport check. It only runs target captures
with `--execute`, pins both ADB and fastboot to Green serial
`63180DLCQ000AN`, and delegates the actual evidence collection to the existing
stock-state and bootloader-state scripts.

## Script

Path:

```text
scripts/recapture-p-green-post-restore-state.sh
```

Default serial/product gates:

```text
ANDROID_SERIAL=63180DLCQ000AN
FASTBOOT_SERIAL=63180DLCQ000AN
EXPECTED_ADB_PRODUCT=mustang
EXPECTED_FASTBOOT_PRODUCT=mustang
EXPECTED_BUILD_FINGERPRINT=google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys
EXPECTED_FLASH_LOCKED=0
EXPECTED_BOOTLOADER_STATE=unlocked
```

Execution modes:

- `auto`: if authorized ADB is present, capture stock Android first, then
  reboot/capture/review unlocked bootloader state; if only fastboot is present,
  capture/review unlocked bootloader state only.
- `stock`: require authorized ADB and capture post-restore stock Android.
- `bootloader`: require Green in authorized ADB or fastboot, then
  capture/review unlocked bootloader state.

Run outputs go under:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/post-restore-recapture-runs/<timestamp>
```

## Verification

Syntax check:

```sh
bash -n scripts/recapture-p-green-post-restore-state.sh
```

Dry-run no-target check used a temporary `EXPOSE_BUILD_ROOT` and returned exit
`2` as expected:

```text
Dry-run only. Transport snapshot saved to: <tmp>/firmware/pixel-10-pro-xl/post-restore-recapture-runs/20260504T011250Z
P-GREEN is absent from ADB and fastboot.
```

The dry-run writes only transport snapshots and a summary. It does not run
`adb shell`, reboot, fastboot getvars, stock capture, or bootloader capture.

After commit, the build-machine P-GREEN snapshot was refreshed:

```text
snapshot=/home/ccheever/projects/expose-p-green-main-20260504T011542Z
commit=a190bc378be587e91a0d07f3db2ff5412847c650
link=/home/ccheever/projects/expose-p-green-main
```

The helper was then dry-run from that snapshot on `build-machine` and returned
exit `2`, confirming the target remained absent without running target shell or
fastboot getvar commands:

```text
Dry-run only. Transport snapshot saved to: /home/ccheever/expose-build/firmware/pixel-10-pro-xl/post-restore-recapture-runs/20260504T011454Z
P-GREEN is absent from ADB and fastboot.
result=DRY_RUN_TARGET_ABSENT
```

## Operator Command

When Green is reconnected and authorized in Android, or manually placed in
bootloader, run on `build-machine`:

```sh
cd /home/ccheever/projects/expose-p-green-main

ANDROID_SERIAL=63180DLCQ000AN \
FASTBOOT_SERIAL=63180DLCQ000AN \
EXPECTED_ADB_PRODUCT=mustang \
EXPECTED_FASTBOOT_PRODUCT=mustang \
./scripts/recapture-p-green-post-restore-state.sh --execute
```

If the operator manually places Green in bootloader and ADB is unavailable,
the narrower bootloader-only form is:

```sh
cd /home/ccheever/projects/expose-p-green-main

ANDROID_SERIAL=63180DLCQ000AN \
FASTBOOT_SERIAL=63180DLCQ000AN \
EXPECTED_FASTBOOT_PRODUCT=mustang \
./scripts/recapture-p-green-post-restore-state.sh --execute --mode bootloader
```

## Result

Ready. No P-GREEN target was visible during the local or build-machine dry-run
tests, so the actual post-restore stock and unlocked bootloader recaptures
remain pending.

Until the helper produces passing capture paths and the bootloader reviewer
returns `result=PASS` with `EXPECTED_UNLOCKED=yes`, the P-GREEN qualification
smoke, MAX77759, role/VBUS, and rootfs probes remain blocked.
