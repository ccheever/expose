# 20260511T044508Z N-SILVER Known-Host Readiness Recheck

Lane: `N-SILVER`
Result: blocked before capture; this Mac still reports locked

## Purpose

Recheck the known-host keyboard baseline readiness after the operator reported
the current restored pass-through topology:

```text
CONTROL  -> linux build machine
TARGET A -> N-SILVER
TARGET C -> linux build machine
```

This was a read-only/readiness action. No capture was started, no phone command
was sent, and no cable movement was requested by the wrapper.

## Commands

```sh
./scripts/summarize-n-silver-cynthion-handoff-status.sh

./scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh \
  --check-ready \
  --label n-silver-known-host-pre-execute-ready
```

## Evidence

The compact handoff status at `2026-05-11T04:45:08Z` still reports:

```text
handoff_status=present
check_ready_rc=1
software_preflight_ready=no
mac_console_locked=Yes
mac_session_screen_locked=Yes
mac_lock_signal_conflict=yes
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

The direct readiness wrapper then stopped at the Mac lock gate:

```text
n_silver_known_host_keypress_baseline_preflight=begin
execute=no
check_ready=yes
label=n-silver-known-host-pre-execute-ready
allow_locked=no
allow_silver_absent=no
n_silver_cynthion_serial=2a3a4adf30c460de
mac_console_locked=Yes
mac_session_screen_locked=Yes
mac_console_user=ccheever
mac_frontmost_app=Messages
mac_lock_signal_conflict=yes
ERROR: this Mac reports a locked console; unlock it and focus a visible text field before an attended capture
n_silver_known_host_keypress_baseline_ready=no
```

## Consequence

The current pass-through topology remains useful for keeping N-SILVER visible,
but it is not the next D6-relevant capture topology. The next actionable step
is still:

```text
N-SILVER phone     -> direct Linux build-machine USB / ADB
Cynthion CONTROL  -> Linux build machine
Cynthion TARGET C -> this Mac
Cynthion TARGET A -> known keyboard
```

This Mac must be unlocked and focused into a visible non-secure text field
before running the normal readiness check again. D6 remains incomplete:
`FAIL_D6_INCOMPLETE`, `pass_count=4`, `gap_count=25`.
