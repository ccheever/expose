# 20260504T015234Z P-MUSTANG Lane Status Checker

Lane: `P-MUSTANG`
Attention: unattended
Status: ready, current gate blocked
Classification: read-only status checker; no phone payload

## Purpose

Add one command that reports the current P-MUSTANG lane state without mutating
Porcelain. The checker refreshes the P-GREEN read-only lane status, runs the
P-MUSTANG MAX77759 intake gate against that status file, and writes a single
`lane_status` value for unattended polling.

## Script

Path:

```text
scripts/check-p-mustang-lane-status.sh
```

Default behavior avoids a Porcelain device check. Passing `--check-device`
adds the existing serial-pinned read-only stock check from
`scripts/check-p-mustang-max77759-intake.sh`.

The checker records:

- P-GREEN lane status and MAX77759 gate state;
- P-MUSTANG intake result, gate result, artifact gaps, and pass/gap counts;
- one P-MUSTANG `lane_status` classification.

## Verification

Syntax:

```sh
bash -n scripts/check-p-mustang-lane-status.sh
```

Build-machine command:

```sh
cd /home/ccheever/projects/expose-p-mustang-main
scripts/check-p-mustang-lane-status.sh \
  --status-file /home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-status/p-mustang-status-build-machine.txt \
  --check-device
```

Result:

```text
timestamp_utc=20260504T015234Z
expected_serial=58160DLCQ001ZL
check_device=yes
green_lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
green_recapture_result=DRY_RUN_USB_ONLY
green_qualification_result=DRY_RUN_BLOCKED_USB_ONLY
green_max77759_result=BLOCKED_GATES_INCOMPLETE
green_max77759_gate_gap_count=1
mustang_intake_exit_code=3
intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE
intake_gate_result=NO_READY_CANDIDATES
intake_artifact_gaps=0
intake_gap_count=1
intake_pass_count=8
intake_exit_status=3
lane_status=BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
exit_status=3
```

The underlying intake log also passed the Porcelain stock check:

```text
PASS  device_stock - adb=device boot_completed=1 fastboot_rows=0
```

## Result

Ready for unattended polling. The current P-MUSTANG state remains blocked:
Porcelain is stock and parked, and Green must be authorized for ADB or manually
entered into bootloader before the Pixel MAX77759 path can produce candidate
evidence for Porcelain board review.
