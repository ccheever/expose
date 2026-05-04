# 20260504T030524Z P-MUSTANG Green D6 Status Fields

Lane: `P-MUSTANG`
Attention: unattended
Status: ready, current gate blocked
Classification: read-only status/progress observability; no phone payload

## Purpose

Surface P-GREEN's D6 completion audit in the P-MUSTANG status path. Green's
supervisor now publishes its own `d6_audit_result`, `d6_audit_gap_count`, and
`next_operator_action`, so P-MUSTANG should carry those through while it waits
for a board-approved Green candidate handoff.

No Porcelain phone payload was started. No Green phone payload was started by
this work. The live verification only consumed the existing P-GREEN supervisor
status and ran read-only P-MUSTANG status checks.

## Changes

Updated scripts:

```text
scripts/check-p-mustang-lane-status.sh
scripts/watch-p-mustang-lane-status.sh
scripts/watch-p-mustang-build-machine-status.sh
```

`check-p-mustang-lane-status.sh` now records these Green-side fields:

```text
green_d6_audit_result
green_d6_audit_gap_count
green_d6_audit_pass_count
```

It also prefers Green's own `next_operator_action` from the Green status file
when present, falling back to the legacy lane-status mapping only for older
status files.

Both P-MUSTANG watchers now print, summarize, and expose through their alert
environment:

```text
green_d6_audit_result
green_d6_audit_gap_count
```

## Verification

Syntax and whitespace:

```text
bash -n scripts/check-p-mustang-lane-status.sh scripts/watch-p-mustang-lane-status.sh scripts/watch-p-mustang-build-machine-status.sh
git diff --check -- scripts/check-p-mustang-lane-status.sh scripts/watch-p-mustang-lane-status.sh scripts/watch-p-mustang-build-machine-status.sh
```

Build-machine temp checkout, direct status checker:

```text
green_status_source=supervisor_latest_progress
green_lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
green_recapture_result=DRY_RUN_USB_ONLY
green_qualification_result=DRY_RUN_BLOCKED_USB_ONLY
green_max77759_result=BLOCKED_GATES_INCOMPLETE
green_d6_audit_result=FAIL_D6_INCOMPLETE
green_d6_audit_gap_count=25
green_d6_audit_pass_count=6
green_next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader
intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
lane_status=BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
CHECK_RC=3
```

Mac-side build-machine watcher against the temp checkout:

```text
WATCH_RC=3
lane_status=BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
green_status_source=supervisor_latest_progress
green_next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader
green_d6_audit_result=FAIL_D6_INCOMPLETE
green_d6_audit_gap_count=25
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
```

Build-machine lane watcher against the temp checkout:

```text
WATCH_RC=3
lane_status=BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
green_status_source=supervisor_latest_progress
green_next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader
green_d6_audit_result=FAIL_D6_INCOMPLETE
green_d6_audit_gap_count=25
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
```

## Result

Ready and still blocked. P-MUSTANG remains parked until Green leaves
`BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER`, produces reviewed phone evidence,
and the board assigns any Porcelain replication.
