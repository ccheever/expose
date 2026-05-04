# P-GREEN Supervisor Status Timeout

Type: Run
Status: Blocked
Lane: P-GREEN
Attention: Unattended, serial-pinned, non-destructive
Agent: Codex P-GREEN
Date: 2026-05-04T04:20:56Z

## Summary

The P-GREEN unattended supervisor now wraps each read-only status poll in a
bounded timeout. This prevents a future stalled `adb`/`fastboot` dry-run check
from wedging the long unattended loop while Green is waiting for a controllable
transport.

No phone write, boot, flash, MAX77759 run, powered-hub action, keyboard action,
or destructive rootfs action occurred. The live supervisor remains blocked
because Green is absent from ADB and fastboot.

## Command

Host: `build-machine`

Worktree:

```text
/home/ccheever/projects/expose-p-green-rootfs-capsule-work
```

Git commit containing the timeout:

```text
eca3e13 p-green: bound supervisor status polls
```

Script SHA-256 after refresh:

```text
646c2ddd18a970329ca1b95103f4b186edea59a188e82cb0517adb451ff1f8e6  scripts/supervise-p-green-postrestore-unattended.sh
```

Supervisor:

```text
old_pid=1334131
new_pid=1350979
log=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-postrestore-supervisor/supervisor-20260504T042055Z-status-timeout.out
run_dir=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-postrestore-supervisor/20260504T042055Z
```

The existing P-GREEN filesystem locks were retained and rewritten with the same
expiration:

```text
build-machine-adb-server.lock
build-machine-fastboot.lock
build-machine-usb-p-green.lock
expires_utc=2026-05-04T15:42:02Z
operation=extended-unattended-postrestore-supervisor-status-timeout
worktree=/home/ccheever/projects/expose-p-green-rootfs-capsule-work
```

## Latest Progress

```text
timestamp_utc=20260504T042056Z
iteration=1
status_check_timeout_seconds=45
checker_rc=0
lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
recapture_result=DRY_RUN_USB_ONLY
qualification_result=DRY_RUN_BLOCKED_USB_ONLY
max77759_result=BLOCKED_GATES_INCOMPLETE
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=25
later_destructive_capsule_present=yes
pixel_d6_payload_rc_present=yes
rootfs_target_signed_off=no
first_destructive_recovery_recorded=no
next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader
last_action=none
last_action_result=none
```

## Transport Snapshot

At 2026-05-04T04:21:02Z, build-machine ADB listed Silver, Porcelain, and
Lavender. Green serial `63180DLCQ000AN` was absent from ADB and `fastboot
devices -l` was empty.

## Result

`blocked`: the unattended supervisor is more resilient for the away window, but
P-GREEN still needs the physical transport action. The next required operator
action is to authorize USB debugging on Green or manually enter bootloader with
Power+Volume Down while it remains connected to `build-machine`.
