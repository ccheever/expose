# 20260504T022010Z P-MUSTANG Status Change Alert Hook

Lane: `P-MUSTANG`
Attention: unattended
Status: ready, disabled by default
Classification: read-only watcher tooling; no phone payload

## Purpose

The current P-MUSTANG unattended path is to keep Porcelain stock and poll the
combined Green/P-MUSTANG gate. The watcher already exits when the lane leaves
the blocked baseline, but it did not have an operator-attention hook for a
local `say` command or other notification.

This adds an opt-in `--status-change-command` option to
`scripts/watch-p-mustang-lane-status.sh`. The option is disabled by default. If
configured, the command runs only after `lane_status` changes away from the
baseline. It does not run on ordinary timeout while Green remains USB-only.

## Interface

Example local audio usage:

```sh
scripts/watch-p-mustang-lane-status.sh \
  --status-change-command 'say "P Mustang gate changed. Check the status file."'
```

The command receives:

```text
P_MUSTANG_WATCH_RESULT
P_MUSTANG_LANE_STATUS
P_MUSTANG_GREEN_LANE_STATUS
P_MUSTANG_GREEN_RECAPTURE_RESULT
P_MUSTANG_GREEN_QUALIFICATION_RESULT
P_MUSTANG_GREEN_MAX77759_RESULT
P_MUSTANG_INTAKE_RESULT
P_MUSTANG_D6_AUDIT_RESULT
P_MUSTANG_D6_AUDIT_GAP_COUNT
P_MUSTANG_STATUS_FILE
P_MUSTANG_SUMMARY_FILE
```

## Verification

Syntax and whitespace:

```sh
bash -n scripts/watch-p-mustang-lane-status.sh
git diff --check -- scripts/watch-p-mustang-lane-status.sh
```

Synthetic status-change fixture:

```text
rc=0
iteration=1 checker_rc=0 lane_status=READY_FOR_BOARD_REVIEW_NOT_PHONE_APPROVAL green_lane_status=READY_FOR_BOARD_REVIEW_NOT_PHONE_APPROVAL green_recapture_result=PASS green_qualification_result=PASS_QUALIFICATION_SMOKE green_max77759_result=READY_FOR_BOARD_REVIEW_NOT_PHONE_APPROVAL intake_result=READY_FOR_BOARD_REVIEW_NOT_PHONE_APPROVAL d6_audit_result=FAIL_D6_INCOMPLETE d6_audit_gap_count=18 status_file=<tmp>/p-mustang-status-20260504T022010Z.txt
status_change_command_rc=0
```

The hook wrote:

```text
STATUS_CHANGED|READY_FOR_BOARD_REVIEW_NOT_PHONE_APPROVAL|PASS_QUALIFICATION_SMOKE|<tmp>/p-mustang-status-20260504T022010Z.txt
```

Synthetic unchanged-baseline fixture with a hook command that would exit `44`:

```text
rc=3
iteration=1 checker_rc=3 lane_status=BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER green_lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER green_recapture_result=DRY_RUN_USB_ONLY green_qualification_result=DRY_RUN_BLOCKED_USB_ONLY green_max77759_result=BLOCKED_GATES_INCOMPLETE intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE d6_audit_result=FAIL_D6_INCOMPLETE d6_audit_gap_count=29 status_file=<tmp>/p-mustang-status-20260504T022010Z.txt
```

Summary remained a normal timeout and did not include
`final_status_change_command_rc`, confirming the hook did not run:

```text
final_result=TIMEOUT_BASELINE_STATUS
final_lane_status=BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
exit_status=3
```

Build-machine live baseline check after syncing
`/home/ccheever/projects/expose-p-mustang-main` to `origin/main` commit
`499f593`:

```sh
cd /home/ccheever/projects/expose-p-mustang-main
./scripts/watch-p-mustang-lane-status.sh \
  --check-device \
  --interval-seconds 0 \
  --max-iterations 1 \
  --status-change-command "exit 44"
```

Result:

```text
iteration=1 checker_rc=3 lane_status=BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER green_lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER green_recapture_result=DRY_RUN_USB_ONLY green_qualification_result=DRY_RUN_BLOCKED_USB_ONLY green_max77759_result=BLOCKED_GATES_INCOMPLETE intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE d6_audit_result=FAIL_D6_INCOMPLETE d6_audit_gap_count=29 status_file=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-status-watch/20260504T022205Z/p-mustang-status-20260504T022205Z.txt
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

The summary has no `final_status_change_command_rc`, so the deliberately
failing hook command did not run while the lane remained blocked.

## Result

Ready. This does not change P-MUSTANG's blocked state and does not authorize a
Porcelain phone run. It gives future unattended monitoring a safe way to call
`say` or another local alert when Green/P-MUSTANG status finally changes.
