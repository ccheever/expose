# 20260504T014502Z P-GREEN Lane Status Checker

Lane: `P-GREEN`
Attention: unattended preparation
Status: ready, build-machine verified
Classification: read-only status checker; no phone write

## Purpose

Add one command that reports the current P-GREEN gate state without mutating
the phone. The checker runs only dry-run/passive wrappers and writes a
key/value status file for unattended polling.

## Script

Path:

```text
scripts/check-p-green-lane-status.sh
```

The checker records:

- post-restore recapture dry-run result;
- qualification-chain dry-run result, unless an existing qualification PASS is
  already present;
- MAX77759 handoff gate dry-run result and image-hash status;
- a single `lane_status` value.

## Verification

Syntax check:

```sh
bash -n scripts/check-p-green-lane-status.sh
```

Build-machine snapshot refresh:

```text
snapshot=/home/ccheever/projects/expose-p-green-main-20260504T014551Z
link=/home/ccheever/projects/expose-p-green-main
```

Verified build-machine result while Green remains MTP-only:

```text
status_file=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-status/p-green-status-20260504T014613Z.txt
recapture_result=DRY_RUN_USB_ONLY
recapture_adb_state=absent
recapture_fastboot_present=no
recapture_usb_present=yes
qualification_result=DRY_RUN_BLOCKED_USB_ONLY
max77759_result=BLOCKED_GATES_INCOMPLETE
max77759_gate_gap_count=1
max77759_probe_init_boot_status=pass
max77759_probe_boot_status=pass
max77759_stock_init_boot_status=pass
lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
```

## Result

Ready. This is a status/reporting helper only. It does not replace the
operator action needed to enable/authorize USB debugging or manually enter
bootloader.
