# 20260504T013420Z P-GREEN Recapture Helper USB-Only Detection

Lane: `P-GREEN`
Attention: unattended preparation
Status: ready, build-machine dry-run verified
Classification: script improvement; no phone write

## Purpose

The post-restore recapture helper previously reported Green as
`DRY_RUN_TARGET_ABSENT` whenever the serial was missing from ADB and fastboot.
After the passive USB inventory showed Green physically present as MTP-only,
that result was too coarse.

This update teaches `scripts/recapture-p-green-post-restore-state.sh` to scan
`/sys/bus/usb/devices` for the pinned Green serial and record a distinct
USB-only state.

## Behavior

When Green is present in sysfs but absent from ADB and fastboot, dry-run mode
now writes these summary keys:

```text
usb_present=yes
usb_sysfs_target=<run-dir>/usb-sysfs-target.txt
usb_sysfs_first_line=path=4-1 vendor=18d1 product_id=4ee1 serial=63180DLCQ000AN manufacturer=Google product_name=Pixel 10 Pro XL
result=DRY_RUN_USB_ONLY
```

Execution mode blocks before any capture and records `result=BLOCKED_USB_ONLY`
for the same condition.

The existing authorized-ADB and fastboot paths are unchanged.

## Verification

Syntax check:

```sh
bash -n scripts/recapture-p-green-post-restore-state.sh
```

Build-machine snapshot refresh:

```text
snapshot=/home/ccheever/projects/expose-p-green-main-20260504T013514Z
link=/home/ccheever/projects/expose-p-green-main
script_sha256=931598798013459a826780db0a1022627462ccb0782fe6e9de786e1bd98b8b5f
```

Verified dry-run:

```text
run=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/post-restore-recapture-runs/20260504T013538Z
P-GREEN is present on USB but absent from ADB and fastboot: path=4-1 vendor=18d1 product_id=4ee1 serial=63180DLCQ000AN manufacturer=Google product_name=Pixel 10 Pro XL
adb_state=absent
fastboot_present=no
usb_present=yes
usb_sysfs_first_line=path=4-1 vendor=18d1 product_id=4ee1 serial=63180DLCQ000AN manufacturer=Google product_name=Pixel 10 Pro XL
result=DRY_RUN_USB_ONLY
```

Verified execute-mode guard while Green remained MTP-only:

```text
run=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/post-restore-recapture-runs/20260504T013615Z
ERROR: P-GREEN is present on USB but absent from ADB and fastboot: path=4-1 vendor=18d1 product_id=4ee1 serial=63180DLCQ000AN manufacturer=Google product_name=Pixel 10 Pro XL
execute=yes
adb_state=absent
fastboot_present=no
usb_present=yes
result=BLOCKED_USB_ONLY
```

## Result

Ready. This does not unblock recapture by itself; it makes the blocked state
accurate so the operator knows to enable/authorize USB debugging or manually
enter bootloader instead of looking for a missing cable.
