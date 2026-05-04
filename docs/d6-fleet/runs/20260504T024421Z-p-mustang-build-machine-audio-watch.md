# 20260504T024421Z P-MUSTANG Build-Machine Audio Watch

Lane: `P-MUSTANG`
Attention: unattended
Status: ready, current gate blocked
Classification: read-only remote watcher / local audio alert

## Purpose

Bridge the P-MUSTANG watcher to the user's requested local `say` behavior.
The USB evidence must be gathered on `build-machine`, but audio alerts need to
run on an audio-capable Mac. The new script polls the remote read-only
P-MUSTANG checker over SSH, stores local progress files, and can run a local
status-change command when the remote lane leaves the baseline blocked state.

No phone payload was started. The remote command is still
`scripts/check-p-mustang-lane-status.sh --check-device`.

## Script

Path:

```text
scripts/watch-p-mustang-build-machine-status.sh
```

Typical local audio use:

```sh
scripts/watch-p-mustang-build-machine-status.sh --sync-remote \
  --status-change-command 'say "P Mustang gate changed. Check latest progress."'
```

The script writes local status under:

```text
$HOME/expose-build/firmware/pixel-10-pro-xl/p-mustang-build-machine-status-watch
```

and includes these key fields in `latest-progress.txt`:

```text
lane_status
green_lane_status
green_next_operator_action
green_recapture_result
green_qualification_result
green_max77759_result
intake_result
d6_audit_result
d6_audit_gap_count
```

When the status-change command runs, it receives:

```text
P_MUSTANG_REMOTE_WATCH_RESULT
P_MUSTANG_REMOTE_HOST
P_MUSTANG_REMOTE_REPO
P_MUSTANG_LANE_STATUS
P_MUSTANG_GREEN_LANE_STATUS
P_MUSTANG_GREEN_NEXT_OPERATOR_ACTION
P_MUSTANG_GREEN_RECAPTURE_RESULT
P_MUSTANG_GREEN_QUALIFICATION_RESULT
P_MUSTANG_GREEN_MAX77759_RESULT
P_MUSTANG_INTAKE_RESULT
P_MUSTANG_D6_AUDIT_RESULT
P_MUSTANG_D6_AUDIT_GAP_COUNT
P_MUSTANG_STATUS_FILE
P_MUSTANG_SUMMARY_FILE
P_MUSTANG_PROGRESS_FILE
```

## Verification

Syntax and whitespace:

```sh
bash -n scripts/watch-p-mustang-build-machine-status.sh
git diff --check -- scripts/watch-p-mustang-build-machine-status.sh
```

Live baseline poll:

```sh
scripts/watch-p-mustang-build-machine-status.sh --sync-remote \
  --interval-seconds 0 --max-iterations 1
```

Result:

```text
WATCH_RC=3
lane_status=BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
green_lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
green_next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader
green_recapture_result=DRY_RUN_USB_ONLY
green_qualification_result=DRY_RUN_BLOCKED_USB_ONLY
green_max77759_result=BLOCKED_GATES_INCOMPLETE
intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
```

Forced status-change hook test with a synthetic baseline:

```sh
scripts/watch-p-mustang-build-machine-status.sh --sync-remote \
  --status-root <tmp> \
  --interval-seconds 0 \
  --max-iterations 1 \
  --baseline-status FORCE_STATUS_CHANGE_FOR_TEST \
  --status-change-command 'printf "%s|%s|%s\n" "$P_MUSTANG_REMOTE_WATCH_RESULT" "$P_MUSTANG_LANE_STATUS" "$P_MUSTANG_GREEN_NEXT_OPERATOR_ACTION" > "$P_MUSTANG_PROGRESS_FILE.alert"'
```

Result:

```text
WATCH_RC=0
status_change_command_rc=0
STATUS_CHANGED|BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER|enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader
```

## Result

Ready. P-MUSTANG is still blocked on Green USB-only status, but the Mac can now
watch the build-machine gate and use local `say` if the status changes.
