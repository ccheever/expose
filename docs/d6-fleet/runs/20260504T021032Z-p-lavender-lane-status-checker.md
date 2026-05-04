# 20260504T021032Z P-LAVENDER Lane Status Checker

Lane: `P-LAVENDER`
Attention: unattended
Status: blocked; USB-only target
Classification: read-only/dry-run lane status

## Purpose

Run the new P-LAVENDER status checker from a clean `build-machine` checkout.
The checker must stay dry-run only: no `adb shell`, reboot, flash, fastboot
boot, or probe payload is allowed while Lavender is still post-restore MTP-only.

## Command

Clean worktree:
`/home/ccheever/expose-build/tmp/p-lavender-status-20260504T0212Z`

```sh
./scripts/check-p-lavender-lane-status.sh
```

## Result

The checker reported the same transport blocker and confirmed the staged
artifacts still pass hash gates:

```text
recapture_result=DRY_RUN_USB_ONLY
recapture_adb_state=absent
recapture_fastboot_present=no
recapture_usb_present=yes
recapture_usb_sysfs_first_line=path=4-2 vendor=18d1 product_id=4ee1 serial=5B281JEA315841 manufacturer=Google product_name=Pixel 10a
qualification_result=DRY_RUN_BLOCKED_USB_ONLY
qualification_probe_boot_image_result=pass
qualification_probe_init_boot_image_result=pass
qualification_stock_init_boot_image_result=pass
lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader
exit_status=3
```

Status file:
`/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-status/p-lavender-status-20260504T021032Z.txt`

Qualification dry run:
`/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-qualification-chain-runs/20260504T021032Z`

Post-restore recapture dry run:
`/home/ccheever/expose-build/firmware/pixel-10a/post-restore-recapture-runs/20260504T021032Z`

## Interpretation

P-LAVENDER remains blocked on physical/Android transport, not on missing host
artifacts. The next useful operator action is to enable and authorize USB
debugging on Lavender, or hold Power + Volume Down to enter bootloader. Until
then, only dry-run status checks are useful.
