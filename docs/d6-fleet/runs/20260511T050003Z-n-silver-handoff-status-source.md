# 20260511T050003Z N-SILVER Handoff Status Source

Lane: `N-SILVER`
Result: compact handoff status now identifies its source and live-probe scope

## Purpose

`scripts/summarize-n-silver-cynthion-handoff-status.sh` intentionally reads the
latest generated handoff summary and does not touch ADB, fastboot, Cynthion, or
Packetry. The output now makes that explicit so a stale locked handoff is not
mistaken for a fresh live hardware check after the operator changes the bench.

## Changes

The summarizer now prints:

```text
status_source=latest_generated_handoff_summary
status_source_timestamp_utc=<summary timestamp>
status_live_probe=no
```

The fixture test covers these fields.

## Current Status

At `2026-05-11T05:00:03Z`, the compact status reported:

```text
handoff_status=present
status_source=latest_generated_handoff_summary
status_source_timestamp_utc=20260511T045223Z
status_live_probe=no
software_preflight_ready=no
mac_console_locked=Yes
mac_session_screen_locked=Yes
mac_frontmost_app=Messages
execute_confirm_required=n-silver-known-host-topology-ready
latest_d6_audit_result=FAIL_D6_INCOMPLETE
latest_d6_pass_count=4
latest_d6_gap_count=25
next_action=unlock_and_focus_mac_then_recheck_known_host_readiness
next_command=./scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh --check-ready --label n-silver-known-host-pre-execute-ready
```

## Validation

```text
PASS n-silver-cynthion-handoff-status
```

`bash -n` passed for the changed summarizer and fixture test.

## Consequence

This change does not advance D6 directly and does not start a capture. It makes
the current blocker safer to interpret: after changing cables or unlocking the
Mac, run the printed `next_command` to perform a fresh readiness check.
