# 20260504T021120Z P-MUSTANG Watcher Detail Fields

Lane: `P-MUSTANG`
Attention: unattended
Status: ready, baseline blocked
Classification: read-only status tooling; no phone payload

## Purpose

The P-MUSTANG lane-status checker now reports the upstream Green transport
state, the Green recapture/qualification/MAX77759 gates, the P-MUSTANG intake
result, and the D6 audit result in one status file. The watcher previously
printed only `lane_status`, so an unattended operator had to open the status
file to see which sub-gate moved.

This update keeps the watcher read-only and adds those existing fields to each
iteration line and to the final summary.

## Script

Path:

```text
scripts/watch-p-mustang-lane-status.sh
```

New per-iteration fields:

```text
green_lane_status
green_recapture_result
green_qualification_result
green_max77759_result
intake_result
d6_audit_result
d6_audit_gap_count
```

The same fields are written into `summary.txt` with `final_` prefixes.

## Verification

Syntax and whitespace:

```sh
bash -n scripts/watch-p-mustang-lane-status.sh
git diff --check -- scripts/watch-p-mustang-lane-status.sh
```

Fixture run with a fake `check-p-mustang-lane-status.sh` that returns the
current blocked baseline:

```text
rc=3
iteration=1 checker_rc=3 lane_status=BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER green_lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER green_recapture_result=DRY_RUN_USB_ONLY green_qualification_result=DRY_RUN_BLOCKED_USB_ONLY green_max77759_result=BLOCKED_GATES_INCOMPLETE intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE d6_audit_result=FAIL_D6_INCOMPLETE d6_audit_gap_count=29 status_file=<tmp>/p-mustang-status-20260504T021137Z.txt
```

Final summary fields from the same fixture:

```text
final_result=TIMEOUT_BASELINE_STATUS
final_lane_status=BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
final_green_lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
final_green_recapture_result=DRY_RUN_USB_ONLY
final_green_qualification_result=DRY_RUN_BLOCKED_USB_ONLY
final_green_max77759_result=BLOCKED_GATES_INCOMPLETE
final_intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE
final_d6_audit_result=FAIL_D6_INCOMPLETE
final_d6_audit_gap_count=29
exit_status=3
```

Build-machine verification after syncing `/home/ccheever/projects/expose-p-mustang-main`
to commit `01fbe55`:

```sh
cd /home/ccheever/projects/expose-p-mustang-main
./scripts/watch-p-mustang-lane-status.sh \
  --check-device \
  --interval-seconds 0 \
  --max-iterations 1
```

Result:

```text
iteration=1 checker_rc=3 lane_status=BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER green_lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER green_recapture_result=DRY_RUN_USB_ONLY green_qualification_result=DRY_RUN_BLOCKED_USB_ONLY green_max77759_result=BLOCKED_GATES_INCOMPLETE intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE d6_audit_result=FAIL_D6_INCOMPLETE d6_audit_gap_count=29 status_file=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-status-watch/20260504T021352Z/p-mustang-status-20260504T021352Z.txt
```

Summary:

```text
final_result=TIMEOUT_BASELINE_STATUS
final_lane_status=BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
final_green_lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
final_green_recapture_result=DRY_RUN_USB_ONLY
final_green_qualification_result=DRY_RUN_BLOCKED_USB_ONLY
final_green_max77759_result=BLOCKED_GATES_INCOMPLETE
final_intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE
final_d6_audit_result=FAIL_D6_INCOMPLETE
final_d6_audit_gap_count=29
exit_status=3
```

## Result

Ready. This does not change P-MUSTANG's blocked state and does not authorize a
Porcelain phone run. It makes the existing unattended watcher more useful while
Green remains the upstream USB-only gate.
