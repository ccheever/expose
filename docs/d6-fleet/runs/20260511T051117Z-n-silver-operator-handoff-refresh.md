# 20260511T051117Z N-SILVER Operator Handoff Refresh

Lane: `N-SILVER`
Result: refreshed handoff packet; normal readiness still blocked by Mac lock

## Purpose

Regenerate the N-SILVER same-analyzer known-host keyboard-baseline handoff so
the compact status and operator packet point at a current artifact.

## Command

```sh
./scripts/print-n-silver-cynthion-operator-handoff.sh
```

Expected result while the Mac is locked: nonzero wrapper status because normal
readiness is blocked before attended capture is safe.

## Evidence

Generated handoff:

```text
/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-cynthion-handoffs/20260511T051117Z-known-host-baseline/operator-handoff.md
```

Summary fields:

```text
timestamp_utc=20260511T051117Z
check_ready_rc=1
allow_locked_topology_check_rc=0
software_preflight_ready=no
software_preflight_scope=not_ready
mac_console_locked=Yes
mac_session_screen_locked=Yes
mac_lock_signal_conflict=yes
mac_frontmost_app=Messages
execute_confirm_required=n-silver-known-host-topology-ready
execute_confirmed=no
capture_phone=direct_build_machine_adb
capture_control=build_machine
capture_target_c=this_mac
capture_target_a=known_keyboard
restore_phone=cynthion_target_a
restore_control=build_machine
restore_target_c=build_machine
restore_adb=00339362A000940
latest_d6_audit_result=FAIL_D6_INCOMPLETE
latest_d6_pass_count=4
latest_d6_gap_count=25
audit_rc=3
```

The normal `--check-ready` path stopped at the local Mac lock gate. The
check-only `--allow-locked` topology validation then confirmed that the
software and remote transport side is still coherent:

```text
mode=analyzer ... serial=293784df30c460de ...
mode=analyzer ... serial=2a3a4adf30c460de ...
00339362A000940        device usb:7-1 product:FroggerPro model:A069P device:FroggerPro
n_silver_known_host_keypress_baseline_preflight=pass
n_silver_known_host_keypress_baseline_ready=yes
n_silver_known_host_keypress_baseline_ready_scope=software_preflight_only
```

The compact handoff status now points at this refreshed handoff:

```text
status_source=latest_generated_handoff_summary
status_source_timestamp_utc=20260511T051117Z
status_live_probe=no
check_ready_rc=1
next_action=unlock_and_focus_mac_then_recheck_known_host_readiness
next_command=./scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh --check-ready --label n-silver-known-host-pre-execute-ready
```

## Consequence

This is a clearer handoff artifact, not D6 evidence. It proves the next
software-side hurdle is not analyzer visibility or N-SILVER ADB transport when
lock checking is bypassed for inspection; the attended blocker remains normal
Mac unlock/focus plus physical topology confirmation before guarded `--execute`.
No capture ran, no phone command ran, no Cynthion mode was switched, and no
cable move was requested.

## Validation

After updating the run card, lane, board, and operator log, validation passed:

- `git diff --check`
- `./scripts/test-n-silver-cynthion-handoff-status.sh`
- `./scripts/test-n-silver-known-host-wrapper-guard.sh`

The compact handoff status points at the refreshed summary with
`status_source_timestamp_utc=20260511T051117Z` and expected blocked exit code
`3`.
