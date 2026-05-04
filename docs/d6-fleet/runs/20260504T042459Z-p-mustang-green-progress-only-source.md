# 20260504T042459Z P-MUSTANG Green Progress-Only Source

Lane: `P-MUSTANG`
Attention: unattended status hardening
Status: ready, current gate blocked
Classification: read-only watcher reliability; no P-MUSTANG phone payload

## Purpose

Teach P-MUSTANG to keep trusting the P-GREEN supervisor progress file even when
the supervisor reports a bounded status-check timeout before a per-iteration
Green status file exists. Also teach P-MUSTANG to read the P-GREEN supervisor
summary as a terminal source so a successful stopped supervisor is not later
misclassified as stale.

This matters after `eca3e13` added `STATUS_CHECK_TIMEOUT_SECONDS` to the
P-GREEN supervisor. A timeout progress update can still be the current
authoritative Green state, and P-MUSTANG should not fall back to launching its
own Green lane checker while P-GREEN owns the build-machine ADB/fastboot claims.

No `adb`, `fastboot`, flash, boot, reboot, or Porcelain phone-side write was run
by this change.

## Changes

Updated scripts:

```text
scripts/check-p-mustang-lane-status.sh
scripts/watch-p-mustang-lane-status.sh
scripts/watch-p-mustang-build-machine-status.sh
```

`check-p-mustang-lane-status.sh` now uses
`green_status_source=supervisor_latest_progress_progress_only` when:

```text
P_GREEN_SUPERVISOR_PROGRESS exists
latest-progress.txt contains lane_status
latest-progress.txt status_file is missing
```

It also records:

```text
green_supervisor_status_file
green_supervisor_status_check_timeout_seconds
green_supervisor_terminal
green_supervisor_final_result
green_supervisor_action_result
```

and maps Green `lane_status=STATUS_CHECK_TIMEOUT` to:

```text
lane_status=BLOCKED_GREEN_STATUS_CHECK_TIMEOUT
```

The two P-MUSTANG watchers now print, summarize, and expose
`green_supervisor_status_check_timeout_seconds`,
`green_supervisor_final_result`, and `green_supervisor_action_result`.

## Verification

Syntax and whitespace:

```text
bash -n scripts/check-p-mustang-lane-status.sh scripts/watch-p-mustang-lane-status.sh scripts/watch-p-mustang-build-machine-status.sh
git diff --check -- scripts/check-p-mustang-lane-status.sh scripts/watch-p-mustang-lane-status.sh scripts/watch-p-mustang-build-machine-status.sh
```

Synthetic Green timeout progress file with missing referenced status file,
executed against a temporary build-machine checkout:

```text
CHECK_RC=3
green_status_file=/tmp/p-mustang-progress-only-fixture-20260504T042257Z/progress.txt
green_status_source=supervisor_latest_progress_progress_only
green_supervisor_status_file=/tmp/p-mustang-progress-only-fixture-20260504T042257Z/status/missing-status.txt
green_supervisor_status_check_timeout_seconds=45
green_supervisor_terminal=no
green_lane_status=STATUS_CHECK_TIMEOUT
green_next_operator_action=wait_for_next_supervisor_poll
intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE
lane_status=BLOCKED_GREEN_STATUS_CHECK_TIMEOUT
exit_status=3
```

Live Green supervisor progress after the operator attended Green and enabled a
usable transport:

```text
green_status_source=supervisor_latest_progress
green_supervisor_terminal=no
green_supervisor_status_check_timeout_seconds=45
green_supervisor_progress_stale=no
green_lane_status=READY_FOR_RECAPTURE_AND_QUALIFICATION_CHAIN
green_next_operator_action=none
intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE
lane_status=BLOCKED_GREEN_READY_FOR_RECAPTURE_AND_QUALIFICATION
exit_status=3
```

Terminal Green supervisor summary after it executed the qualification chain:

```text
green_status_source=supervisor_latest_progress
green_supervisor_terminal=yes
green_supervisor_final_result=PASS_QUALIFICATION_SMOKE
green_supervisor_action_result=PASS_QUALIFICATION_SMOKE
green_supervisor_progress_stale=no
green_lane_status=READY_FOR_RECAPTURE_AND_QUALIFICATION_CHAIN
green_next_operator_action=wait_for_p_green_max77759_attended_gate_or_board_review
intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE
lane_status=BLOCKED_GREEN_QUALIFIED_WAIT_MAX77759
exit_status=3
```

Mac-side watcher one-shot against the temporary build-machine checkout with
baseline `BLOCKED_GREEN_QUALIFIED_WAIT_MAX77759`:

```text
WATCH_RC=3
lane_status=BLOCKED_GREEN_QUALIFIED_WAIT_MAX77759
green_status_source=supervisor_latest_progress
green_supervisor_status_check_timeout_seconds=45
green_supervisor_final_result=PASS_QUALIFICATION_SMOKE
green_supervisor_action_result=PASS_QUALIFICATION_SMOKE
green_next_operator_action=wait_for_p_green_max77759_attended_gate_or_board_review
intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
```

P-GREEN supervisor progress at `20260504T042157Z` reported:

```text
lane_status=READY_FOR_RECAPTURE_AND_QUALIFICATION_CHAIN
recapture_result=DRY_RUN_ADB_READY
qualification_result=DRY_RUN_READY_FOR_EXECUTE
status_check_timeout_seconds=45
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=25
```

## Result

Ready. P-MUSTANG remains parked and blocked, but its status path no longer
duplicates Green checking when the Green supervisor has only a progress update.
Green reaching ADB-ready and then passing qualification smoke is useful
cross-lane progress, not Porcelain proof.
