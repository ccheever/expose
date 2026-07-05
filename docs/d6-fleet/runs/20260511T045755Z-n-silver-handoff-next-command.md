# 20260511T045755Z N-SILVER Handoff Next Command

Lane: `N-SILVER`
Result: compact handoff status now prints the next safe command

## Purpose

The compact N-SILVER Cynthion handoff status already printed the next action,
but the operator still had to find the corresponding command in the handoff
packet. The status now prints a `next_command` field.

## Changes

- `scripts/summarize-n-silver-cynthion-handoff-status.sh` now prints:
  - the readiness recheck command when the Mac is still locked; or
  - the guarded execute command when software readiness is already `yes`.
- `scripts/test-n-silver-cynthion-handoff-status.sh` now covers both command
  cases.

## Current Status

At `2026-05-11T04:57:55Z`, the status remains blocked:

```text
handoff_status=present
check_ready_rc=1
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

No capture, phone command, Cynthion bitstream switch, or cable movement was run.
This is only handoff clarity. The next physical requirement remains:

```text
N-SILVER phone     -> direct Linux build-machine USB / ADB
Cynthion CONTROL  -> Linux build machine
Cynthion TARGET C -> this Mac
Cynthion TARGET A -> known keyboard
```

Then unlock/focus this Mac and run the printed `next_command`.
