# P-GREEN Extended Unattended Supervisor

Type: Run
Status: Blocked
Lane: P-GREEN
Attention: Unattended, serial-pinned, non-destructive
Agent: Codex P-GREEN
Date: 2026-05-04T03:42:26Z

## Summary

The original P-GREEN post-restore supervisor was restarted from the build-machine
worktree that includes the Pixel D6 metadata-rootfs status fields. The new
supervisor extends the unattended watch window to 720 one-minute iterations and
holds filesystem locks for the P-GREEN build-machine ADB, fastboot, and USB
resources until 2026-05-04T15:42:02Z.

No phone write, boot, flash, MAX77759 run, powered-hub action, keyboard action,
or destructive rootfs action occurred. Green remains MTP-only and absent from
ADB/fastboot.

## Command

Host: `build-machine`

Worktree:

```text
/home/ccheever/projects/expose-p-green-rootfs-capsule-work
```

Command:

```sh
ANDROID_SERIAL=63180DLCQ000AN \
FASTBOOT_SERIAL=63180DLCQ000AN \
EXPECTED_ADB_PRODUCT=mustang \
EXPECTED_FASTBOOT_PRODUCT=mustang \
scripts/supervise-p-green-postrestore-unattended.sh \
  --execute \
  --status-root /home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-postrestore-supervisor \
  --interval-seconds 60 \
  --max-iterations 720
```

Supervisor:

```text
old_pid=1215316
new_pid=1299917
log=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-postrestore-supervisor/supervisor-20260504T034226Z-extended.out
run_dir=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-postrestore-supervisor/20260504T034226Z
```

Filesystem locks:

```text
build-machine-adb-server.lock
build-machine-fastboot.lock
build-machine-usb-p-green.lock
expires_utc=2026-05-04T15:42:02Z
operation=extended-unattended-postrestore-supervisor
worktree=/home/ccheever/projects/expose-p-green-rootfs-capsule-work
```

## Latest Progress

```text
timestamp_utc=20260504T034227Z
iteration=1
checker_rc=0
lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
recapture_result=DRY_RUN_USB_ONLY
qualification_result=DRY_RUN_BLOCKED_USB_ONLY
max77759_result=BLOCKED_GATES_INCOMPLETE
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=25
next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader
last_action=none
last_action_result=none
```

## Boundaries

The supervisor is allowed to run only the already approved next P-GREEN
post-restore action:

- authorized ADB: run stock/unlocked bootloader recapture and the reversible
  qualification smoke;
- fastboot only: capture bootloader-only post-restore state and keep polling;
- qualification already passed: stop at the attended MAX77759 gate.

It does not run the MAX77759 handoff, powered-hub move, keyboard test, metadata
write, or Pixel destructive rootfs action.

## Result

`blocked`: the unattended infrastructure remains live, but Green still needs
operator action before it can advance. The next required physical action is to
enable and authorize USB debugging on Green, or manually enter bootloader with
Power+Volume Down and leave the phone connected to `build-machine`.
