# P-GREEN Supervisor Rootfs Progress Fields

Type: Run
Status: Blocked
Lane: P-GREEN
Attention: Unattended, serial-pinned, non-destructive
Agent: Codex P-GREEN
Date: 2026-05-04T03:50:10Z

## Summary

The extended P-GREEN supervisor script was refreshed in the build-machine
P-GREEN worktree so `latest-progress.txt` exposes the Pixel D6 metadata-rootfs
gate fields directly, instead of requiring readers to parse the nested
`status_file`.

No phone write, boot, flash, MAX77759 run, powered-hub action, keyboard action,
or destructive rootfs action occurred. Green remains MTP-only and absent from
ADB/fastboot.

## Command

Host: `build-machine`

Worktree:

```text
/home/ccheever/projects/expose-p-green-rootfs-capsule-work
```

Script SHA-256 after refresh:

```text
0118cd994be63ab66f36dbb21ae4d7d34781bbc930433f2161c894605c07e32c  scripts/supervise-p-green-postrestore-unattended.sh
```

Supervisor:

```text
old_pid=1299917
new_pid=1308917
log=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-postrestore-supervisor/supervisor-20260504T035010Z-rootfs-fields.out
run_dir=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-postrestore-supervisor/20260504T035010Z
```

The existing P-GREEN filesystem locks were retained and rewritten with the same
expiration:

```text
build-machine-adb-server.lock
build-machine-fastboot.lock
build-machine-usb-p-green.lock
expires_utc=2026-05-04T15:42:02Z
operation=extended-unattended-postrestore-supervisor-rootfs-progress-fields
worktree=/home/ccheever/projects/expose-p-green-rootfs-capsule-work
```

## Latest Progress

```text
timestamp_utc=20260504T035011Z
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

`blocked`: the unattended watcher is healthier, but Green still needs operator
transport action before the lane can advance. The next required physical action
is to authorize USB debugging on Green or manually enter bootloader with
Power+Volume Down while it remains connected to `build-machine`.
