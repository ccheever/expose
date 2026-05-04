# 20260504T022151Z P-GREEN Status Change Alert Hook

Lane: `P-GREEN`
Attention: unattended
Status: ready, disabled by default
Classification: read-only watcher tooling; no phone payload

## Purpose

P-GREEN is currently blocked until Green leaves its USB-only/MTP state and
appears as an authorized ADB device or fastboot target. The watcher already
exits when the lane status changes from the USB-only baseline and now writes a
live progress file, but it did not have an opt-in alert hook for long
unattended monitoring.

This adds `--status-change-command` to
`scripts/watch-p-green-lane-status.sh`. The option is disabled by default. If
configured, the command runs only after `lane_status` changes away from the
baseline. It does not run on ordinary timeout while Green remains USB-only.

## Interface

Example local audio usage:

```sh
scripts/watch-p-green-lane-status.sh \
  --status-change-command 'say "P Green transport changed. Check the status file."'
```

The command receives:

```text
P_GREEN_WATCH_RESULT
P_GREEN_LANE_STATUS
P_GREEN_RECAPTURE_RESULT
P_GREEN_QUALIFICATION_RESULT
P_GREEN_MAX77759_RESULT
P_GREEN_STATUS_FILE
P_GREEN_SUMMARY_FILE
P_GREEN_PROGRESS_FILE
```

## Verification

Syntax:

```sh
bash -n scripts/watch-p-green-lane-status.sh
```

Build-machine synthetic status-change command with the current USB-only state
treated as changed by overriding the baseline:

```sh
cd /home/ccheever/projects/expose-p-green-main
ANDROID_SERIAL=63180DLCQ000AN \
FASTBOOT_SERIAL=63180DLCQ000AN \
scripts/watch-p-green-lane-status.sh \
  --max-iterations 1 \
  --interval-seconds 0 \
  --baseline-status SYNTHETIC_BASELINE_FOR_ALERT_TEST \
  --status-root /home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-status-watch-alert-check \
  --status-change-command 'printf "%s|%s|%s|%s\n" "$P_GREEN_WATCH_RESULT" "$P_GREEN_LANE_STATUS" "$P_GREEN_QUALIFICATION_RESULT" "$P_GREEN_STATUS_FILE" > /home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-status-watch-alert-check/alert.txt'
```

Expected hook output while Green remains MTP-only:

```text
STATUS_CHANGED|BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER|DRY_RUN_BLOCKED_USB_ONLY|/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-status-watch-alert-check/20260504T022413Z/p-green-status-20260504T022413Z.txt
```

Unchanged-baseline check with a hook command that would fail:

```sh
scripts/watch-p-green-lane-status.sh \
  --max-iterations 1 \
  --interval-seconds 0 \
  --status-root /home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-status-watch-alert-unchanged \
  --status-change-command 'exit 44'
```

Observed result: exit status `3` with `final_result=TIMEOUT_BASELINE_STATUS`
and no `final_status_change_command_rc`, proving the hook did not run while the
baseline stayed unchanged.

## Result

Ready. This does not change P-GREEN's blocked state and does not authorize a
phone run. It gives future unattended monitoring a safe way to notify a local
operator process when Green's transport finally changes.
