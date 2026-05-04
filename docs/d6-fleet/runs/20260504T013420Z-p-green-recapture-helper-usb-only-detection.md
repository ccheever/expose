# 20260504T013420Z P-GREEN Recapture Helper USB-Only Detection

Lane: `P-GREEN`
Attention: unattended preparation
Status: ready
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

Expected build-machine dry-run after snapshot refresh:

```text
P-GREEN is present on USB but absent from ADB and fastboot: path=4-1 vendor=18d1 product_id=4ee1 serial=63180DLCQ000AN manufacturer=Google product_name=Pixel 10 Pro XL
result=DRY_RUN_USB_ONLY
```

## Result

Ready. This does not unblock recapture by itself; it makes the blocked state
accurate so the operator knows to enable/authorize USB debugging or manually
enter bootloader instead of looking for a missing cable.
