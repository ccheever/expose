# 20260504T024834Z P-MUSTANG Detached Audio Watch Active

Lane: `P-MUSTANG`
Attention: unattended
Status: active, current gate blocked
Classification: read-only remote watcher / local audio alert

## Purpose

Start the Mac-side build-machine watcher so the P-MUSTANG lane can keep
polling while the operator is away and use local `say` if the Green/P-MUSTANG
gate leaves the blocked baseline.

No phone payload was started. The watcher only calls the remote read-only
P-MUSTANG status checker on `build-machine`.

## Active Process

Detached local session:

```text
screen session: p-mustang-watch
pid: 10079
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
/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-build-machine-status-watch/screen-logs/p-mustang-watch-20260504T024805Z.log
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

First progress file:

```text
watcher_started_utc=20260504T024805Z
iteration=1
checker_rc=3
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

`screen -ls` confirmed:

```text
10079.p-mustang-watch (Detached)
```

## Result

Blocked. The unattended audio watcher is active, but P-MUSTANG remains parked
until Green is ADB-authorized or left in bootloader and later produces reviewed
candidate evidence that the board assigns back to Porcelain.
