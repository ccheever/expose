# 20260504T030717Z P-MUSTANG Green D6 Watch Active

Lane: `P-MUSTANG`
Attention: unattended
Status: active, current gate blocked
Classification: read-only remote watcher / local audio alert

## Purpose

Restart the detached Mac-side P-MUSTANG watcher after commit `b4b862e` so the
active long-running progress file includes Green's D6 audit fields.

No phone payload was started. The watcher only calls the remote read-only
P-MUSTANG status checker on `build-machine`.

## Active Process

Detached local session:

```text
screen session: p-mustang-watch
pid: 58536
```

Launch command shape:

```sh
cd /tmp/expose-p-mustang-manifest
./scripts/watch-p-mustang-build-machine-status.sh \
  --sync-remote \
  --interval-seconds 300 \
  --max-iterations 720 \
  --status-change-command 'say "P Mustang gate changed. Green action: $P_MUSTANG_GREEN_NEXT_OPERATOR_ACTION. Check latest progress."'
```

Log:

```text
/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-build-machine-status-watch/screen-logs/p-mustang-watch-20260504T030714Z.log
```

Progress:

```text
/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-build-machine-status-watch/latest-progress.txt
```

Stop command if needed:

```sh
screen -S p-mustang-watch -X quit
```

## First Poll

First progress file after restart:

```text
watcher_started_utc=20260504T030715Z
iteration=1
checker_rc=3
lane_status=BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
green_status_source=supervisor_latest_progress
green_supervisor_last_action=none
green_supervisor_last_action_result=none
green_lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
green_next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader
green_recapture_result=DRY_RUN_USB_ONLY
green_qualification_result=DRY_RUN_BLOCKED_USB_ONLY
green_max77759_result=BLOCKED_GATES_INCOMPLETE
green_d6_audit_result=FAIL_D6_INCOMPLETE
green_d6_audit_gap_count=25
intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
```

`screen -ls` confirmed:

```text
58536.p-mustang-watch (Detached)
```

## Result

Active and blocked. The audio watcher now surfaces both the Green-side D6 gap
count and P-MUSTANG's own D6 gap count while waiting for Green transport.
