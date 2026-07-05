# 20260511T044813Z N-SILVER Handoff Frontmost App Signal

Lane: `N-SILVER`
Result: read-only handoff refreshed; compact status now surfaces the Mac
frontmost app

## Purpose

The detailed N-SILVER Cynthion handoff already recorded `mac_frontmost_app`,
but the compact status command did not print it. That made the one-command
handoff status weaker for the operator-facing focus requirement.

## Changes

- `scripts/print-n-silver-cynthion-operator-handoff.sh` now writes
  `mac_frontmost_app` into `summary.txt`.
- `scripts/summarize-n-silver-cynthion-handoff-status.sh` now prints
  `mac_frontmost_app`.
- `scripts/test-n-silver-cynthion-handoff-status.sh` now covers the propagated
  frontmost-app field in the fixture summary.

## Fresh Handoff

Regenerated the read-only handoff:

```text
/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-cynthion-handoffs/20260511T044813Z-known-host-baseline/operator-handoff.md
```

It reports:

```text
check_ready_rc=1
allow_locked_topology_check_rc=0
software_preflight_ready=no
mac_console_locked=Yes
mac_session_screen_locked=Yes
mac_lock_signal_conflict=yes
mac_frontmost_app=Messages
latest_d6_audit_result=FAIL_D6_INCOMPLETE
latest_d6_pass_count=4
latest_d6_gap_count=25
```

The compact status command now reports the same frontmost app:

```text
handoff_status=present
check_ready_rc=1
software_preflight_ready=no
mac_console_locked=Yes
mac_session_screen_locked=Yes
mac_lock_signal_conflict=yes
mac_frontmost_app=Messages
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
next_action=unlock_and_focus_mac_then_recheck_known_host_readiness
```

## Validation

```text
PASS n-silver-cynthion-handoff-status
```

`bash -n` passed for the changed handoff generator, summarizer, and fixture
test.

## Consequence

This is operator-error reduction only. It does not prove D6 and does not start
a capture. The next physical requirement remains:

```text
N-SILVER phone     -> direct Linux build-machine USB / ADB
Cynthion CONTROL  -> Linux build machine
Cynthion TARGET C -> this Mac
Cynthion TARGET A -> known keyboard
```

This Mac must be unlocked and focused into a visible non-secure text field
before running the normal readiness check again.
