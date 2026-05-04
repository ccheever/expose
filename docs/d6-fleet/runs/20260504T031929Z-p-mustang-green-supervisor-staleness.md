# 20260504T031929Z P-MUSTANG Green Supervisor Staleness

Lane: `P-MUSTANG`
Attention: unattended
Status: ready, current gate blocked
Classification: read-only watcher reliability; no phone payload

## Purpose

Teach the P-MUSTANG status path to detect when it is consuming a stale
P-GREEN supervisor progress file. P-MUSTANG is intentionally parked on Green's
supervisor output while Green owns build-machine ADB/fastboot/USB resources,
but the Mac-side audio watcher should not silently trust old progress forever.

No `adb`, `fastboot`, flash, boot, reboot, or phone-side write was run by this
change.

## Changes

Updated scripts:

```text
scripts/check-p-mustang-lane-status.sh
scripts/watch-p-mustang-lane-status.sh
scripts/watch-p-mustang-build-machine-status.sh
```

`check-p-mustang-lane-status.sh` now records:

```text
green_supervisor_max_age_seconds
green_supervisor_progress_mtime_epoch
green_supervisor_progress_age_seconds
green_supervisor_progress_stale
```

The default stale threshold is `P_GREEN_SUPERVISOR_MAX_AGE_SECONDS=900`.
If P-MUSTANG is consuming `green_status_source=supervisor_latest_progress` and
the progress target is stale, the lane status becomes:

```text
BLOCKED_GREEN_SUPERVISOR_STALE
```

and the next action becomes:

```text
green_next_operator_action=check_or_restart_p_green_supervisor
```

The mtime helper follows the `latest-progress.txt` symlink to its target. This
matters because the symlink itself is older than the live `progress.txt` target.

## Verification

Syntax and whitespace:

```text
bash -n scripts/check-p-mustang-lane-status.sh scripts/watch-p-mustang-lane-status.sh scripts/watch-p-mustang-build-machine-status.sh
git diff --check -- scripts/check-p-mustang-lane-status.sh scripts/watch-p-mustang-lane-status.sh scripts/watch-p-mustang-build-machine-status.sh
```

Live default threshold against a temp build-machine checkout:

```text
green_status_source=supervisor_latest_progress
green_supervisor_progress_age_seconds=42
green_supervisor_progress_stale=no
green_next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader
lane_status=BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
CHECK_RC=3
```

Forced stale threshold:

```text
P_GREEN_SUPERVISOR_MAX_AGE_SECONDS=1
green_status_source=supervisor_latest_progress
green_supervisor_progress_age_seconds=54
green_supervisor_progress_stale=yes
green_next_operator_action=check_or_restart_p_green_supervisor
lane_status=BLOCKED_GREEN_SUPERVISOR_STALE
CHECK_RC=3
```

Mac-side watcher against the temp checkout:

```text
WATCH_RC=3
lane_status=BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
green_status_source=supervisor_latest_progress
green_supervisor_progress_age_seconds=2
green_supervisor_progress_stale=no
green_next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader
```

Build-machine lane watcher against the temp checkout:

```text
WATCH_RC=3
lane_status=BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
green_status_source=supervisor_latest_progress
green_supervisor_progress_age_seconds=12
green_supervisor_progress_stale=no
green_next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader
```

Read-only process check showed the active Green supervisor is still running:

```text
pid=1308917
cmd=scripts/supervise-p-green-postrestore-unattended.sh --execute ... --max-iterations 720
```

Live refresh after the operator reported briefly seeing bootloader and then
Android again:

```text
timestamp_utc=20260504T040929Z
supervisor_started_utc=20260504T035010Z
iteration=20
lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
recapture_adb_state=absent
recapture_fastboot_present=no
recapture_usb_present=yes
recapture_usb_sysfs_first_line=path=4-1 vendor=18d1 product_id=4ee1 serial=63180DLCQ000AN manufacturer=Google product_name=Pixel 10 Pro XL
next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader
```

## Result

Ready. P-MUSTANG remains blocked on Green USB authorization or bootloader
transport, but the watcher will now surface a stale Green supervisor as its
own lane status instead of silently trusting old progress.
