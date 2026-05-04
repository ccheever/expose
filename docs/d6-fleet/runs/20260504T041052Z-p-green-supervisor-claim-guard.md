# P-GREEN Supervisor Claim Guard

Type: Run
Status: Blocked
Lane: P-GREEN
Attention: Unattended, serial-pinned, non-destructive
Agent: Codex P-GREEN
Date: 2026-05-04T04:10:52Z

## Summary

The P-GREEN unattended post-restore supervisor now refuses `--execute` unless
the D6 fleet board and local filesystem lock owners both claim the shared
build-machine ADB, fastboot, and Green USB resources for `P-GREEN`.

No phone write, boot, flash, MAX77759 run, powered-hub action, keyboard action,
or destructive rootfs action occurred. The guarded supervisor accepted the
current P-GREEN claims and remains blocked because Green is still absent from
ADB and fastboot.

## Command

Host: `build-machine`

Worktree:

```text
/home/ccheever/projects/expose-p-green-rootfs-capsule-work
```

Git commit containing the guard:

```text
bd5c314 p-green: require claims for supervisor execute
```

Script SHA-256 after refresh:

```text
f3f908f4819a1390c47016b85ed38dd64e9b4962927bcb8c71eb40417ad24a43  scripts/supervise-p-green-postrestore-unattended.sh
```

Supervisor:

```text
old_pid=1308917
new_pid=1334131
log=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-postrestore-supervisor/supervisor-20260504T041051Z-claim-guard.out
run_dir=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-postrestore-supervisor/20260504T041051Z
```

The existing P-GREEN filesystem locks were retained and rewritten with the same
expiration:

```text
build-machine-adb-server.lock
build-machine-fastboot.lock
build-machine-usb-p-green.lock
expires_utc=2026-05-04T15:42:02Z
operation=extended-unattended-postrestore-supervisor-claim-guard
worktree=/home/ccheever/projects/expose-p-green-rootfs-capsule-work
```

## Latest Progress

```text
timestamp_utc=20260504T041052Z
iteration=1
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

## Result

`blocked`: the unattended supervisor is now claim-guarded and still waiting for
Green to present a controllable transport. The next required physical action is
to authorize USB debugging on Green or manually enter bootloader with
Power+Volume Down while it remains connected to `build-machine`.
