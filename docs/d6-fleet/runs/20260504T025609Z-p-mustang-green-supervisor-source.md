# 20260504T025609Z P-MUSTANG Green Supervisor Source

Lane: `P-MUSTANG`
Attention: unattended
Status: ready, current gate blocked
Classification: read-only status plumbing / watcher refresh

## Purpose

Make the P-MUSTANG status checker consume P-GREEN's active supervisor progress
when it exists, instead of launching a second direct Green lane checker from
the P-MUSTANG watcher path. This keeps P-MUSTANG parked while Green owns the
build-machine ADB/fastboot/USB claims, and still surfaces the same operator
action and D6 audit fields to the Mac-side audio watcher.

No phone payload was started. The only live phone observation was passive
transport status from `build-machine`.

## Live Transport Snapshot

At `2026-05-04T02:54:34Z`, `build-machine` reported:

```text
ADB: 00339362A000940 FroggerPro
ADB: 58160DLCQ001ZL Pixel_10_Pro_XL / mustang
fastboot: none
USB: two Google MTP devices (18d1:4ee1)
USB: one Google charging+debug device (18d1:4ee7)
```

The P-GREEN supervisor latest progress still reported:

```text
iteration=7
lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
recapture_result=DRY_RUN_USB_ONLY
qualification_result=DRY_RUN_BLOCKED_USB_ONLY
max77759_result=BLOCKED_GATES_INCOMPLETE
last_action=none
last_action_result=none
```

The operator reported seeing bootloader briefly before the phone returned to
Android. Because Green was still absent from both ADB and fastboot on the
Linux host, I issued a local audio prompt with `say` asking the operator to
authorize USB debugging for the Linux computer or leave Green in bootloader.

## Script Changes

- `scripts/check-p-mustang-lane-status.sh` now reads
  `P_GREEN_SUPERVISOR_PROGRESS`, defaulting to the Green supervisor
  `latest-progress.txt`.
- If the supervisor progress names an existing Green `status_file`,
  P-MUSTANG uses that status as `green_status_source=supervisor_latest_progress`.
- If no supervisor status is available, P-MUSTANG falls back to the previous
  direct `scripts/check-p-green-lane-status.sh` path.
- Both P-MUSTANG watchers now print and summarize
  `green_status_source`, `green_supervisor_last_action`, and
  `green_supervisor_last_action_result`.

## Verification

Syntax and whitespace:

```text
bash -n scripts/check-p-mustang-lane-status.sh scripts/watch-p-mustang-lane-status.sh scripts/watch-p-mustang-build-machine-status.sh
git diff --check -- scripts/check-p-mustang-lane-status.sh scripts/watch-p-mustang-lane-status.sh scripts/watch-p-mustang-build-machine-status.sh
```

Build-machine temp checkout using the live Green supervisor:

```text
green_status_source=supervisor_latest_progress
green_supervisor_iteration=9
green_supervisor_last_action=none
green_supervisor_last_action_result=none
green_lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
green_next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
lane_status=BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
exit_status=3
CHECK_RC=3
```

Mac-side SSH watcher against the temp checkout:

```text
WATCH_RC=3
lane_status=BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
green_status_source=supervisor_latest_progress
green_supervisor_last_action=none
green_supervisor_last_action_result=none
green_next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader
green_recapture_result=DRY_RUN_USB_ONLY
green_qualification_result=DRY_RUN_BLOCKED_USB_ONLY
green_max77759_result=BLOCKED_GATES_INCOMPLETE
intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
```

## Result

Ready. P-MUSTANG still remains blocked at
`BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER`, but its watcher now
observes the active P-GREEN supervisor status instead of duplicating Green
resource polling.
