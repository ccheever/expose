# 20260504T025901Z P-GREEN D6 Audit Status Progress

Lane: `P-GREEN`
Attention: unattended
Status: running, baseline blocked
Classification: read-only status/progress observability; no phone payload

## Purpose

Surface the P-GREEN D6 completion audit in the same status path that tracks
post-restore recapture, qualification, and MAX77759 readiness. This makes the
live unattended progress file show both the immediate transport blocker and
the remaining D6 gap count.

## Changes

Updated scripts:

```text
scripts/check-p-green-lane-status.sh
scripts/watch-p-green-lane-status.sh
scripts/supervise-p-green-postrestore-unattended.sh
```

`check-p-green-lane-status.sh` now records:

```text
d6_manifest_file
d6_rootfs_bundle
d6_audit_result
d6_audit_pass_count
d6_audit_gap_count
next_operator_action
```

The watcher and unattended supervisor now propagate `d6_audit_result`,
`d6_audit_gap_count`, and `next_operator_action` into live progress output.

## Verification

Build-machine one-iteration status smoke:

```text
status=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-status-d6-smoke/p-green-status-20260504T025852Z.txt
recapture_result=DRY_RUN_USB_ONLY
qualification_result=DRY_RUN_BLOCKED_USB_ONLY
max77759_result=BLOCKED_GATES_INCOMPLETE
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=25
lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader
```

Build-machine one-iteration watcher smoke:

```text
watch_rc=3
lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
recapture_result=DRY_RUN_USB_ONLY
qualification_result=DRY_RUN_BLOCKED_USB_ONLY
max77759_result=BLOCKED_GATES_INCOMPLETE
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=25
next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader
```

## Result

The live P-GREEN supervisor was restarted onto the updated progress format:

```text
old_pid=1192482
new_pid=1215316
boot_log=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-postrestore-supervisor/nohup-20260504T025949Z.log
```

Initial restarted progress:

```text
supervisor_started_utc=20260504T025949Z
iteration=1
lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
recapture_result=DRY_RUN_USB_ONLY
qualification_result=DRY_RUN_BLOCKED_USB_ONLY
max77759_result=BLOCKED_GATES_INCOMPLETE
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=25
next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader
last_action=none
```

This does not change Green's blocked state and does not run a phone payload.
Green remains MTP-only until ADB authorization or bootloader transport appears.
