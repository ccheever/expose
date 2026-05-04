# 20260504T023002Z P-MUSTANG Watcher Live Progress

Lane: `P-MUSTANG`
Attention: unattended
Status: ready, baseline blocked
Classification: read-only watcher tooling; no phone payload

## Purpose

Port the live-progress behavior from the P-GREEN watcher to the P-MUSTANG
combined watcher. Long unattended P-MUSTANG polling now has a stable
`latest-progress.txt` symlink, so an operator or another agent can inspect the
current Green/P-MUSTANG gate state without opening each per-iteration status
file.

This does not run `adb shell`, flash, reboot, or start a phone probe.

## Script

Path:

```text
scripts/watch-p-mustang-lane-status.sh
```

New files per watch run:

```text
progress.txt
latest-progress.txt -> <watch-run>/progress.txt
```

The progress file records:

```text
iteration
checker_rc
lane_status
green_lane_status
green_recapture_result
green_qualification_result
green_max77759_result
intake_result
d6_audit_result
d6_audit_gap_count
status_file
log_file
```

The optional `--status-change-command` environment now also receives
`P_MUSTANG_PROGRESS_FILE`.

## Verification

Syntax and whitespace:

```sh
bash -n scripts/watch-p-mustang-lane-status.sh
git diff --check -- scripts/watch-p-mustang-lane-status.sh
```

Synthetic unchanged-baseline fixture:

```text
rc=3
iteration=1 checker_rc=3 lane_status=BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER green_lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER green_recapture_result=DRY_RUN_USB_ONLY green_qualification_result=DRY_RUN_BLOCKED_USB_ONLY green_max77759_result=BLOCKED_GATES_INCOMPLETE intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE d6_audit_result=FAIL_D6_INCOMPLETE d6_audit_gap_count=29 status_file=<tmp>/p-mustang-status-20260504T023002Z.txt
```

Progress output from the fixture:

```text
iteration=1
checker_rc=3
lane_status=BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
green_lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
green_recapture_result=DRY_RUN_USB_ONLY
green_qualification_result=DRY_RUN_BLOCKED_USB_ONLY
green_max77759_result=BLOCKED_GATES_INCOMPLETE
intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
```

Synthetic changed-status fixture verified that the status-change hook can read
`P_MUSTANG_PROGRESS_FILE` before it runs:

```text
rc=0
status_change_command_rc=0
P_MUSTANG_PROGRESS_FILE=<tmp>/progress.txt
```

## Result

Ready. P-MUSTANG remains blocked on Green USB-only status. This update only
improves unattended observability for the existing read-only watcher.
