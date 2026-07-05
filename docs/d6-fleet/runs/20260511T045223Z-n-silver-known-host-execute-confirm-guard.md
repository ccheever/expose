# 20260511T045223Z N-SILVER Known-Host Execute Confirm Guard

Lane: `N-SILVER`
Result: local execute guard added; handoff regenerated; no capture run

## Purpose

The known-host wrapper already printed the physical topology, but `--execute`
could still be launched from the restored pass-through state by mistake. The
wrapper now requires an explicit confirmation token before it will run an
attended capture.

## Changes

- `scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh`
  requires this extra flag with `--execute`:

```sh
--confirm-topology n-silver-known-host-topology-ready
```

- The guard exits locally with rc `2` before Cynthion, ADB, fastboot, capture,
  or phone access if the token is missing.
- `scripts/test-n-silver-known-host-wrapper-guard.sh` covers the missing-token
  path.
- `scripts/print-n-silver-cynthion-operator-handoff.sh` now includes the token
  in the generated execute command.
- `scripts/summarize-n-silver-cynthion-handoff-status.sh` now surfaces:

```text
execute_confirm_required=n-silver-known-host-topology-ready
execute_confirmed=no
```

## Read-Only Evidence

A check-only `--allow-locked` topology validation at `2026-05-11T04:52:23Z`
reported:

```text
n_silver_known_host_execute_confirm_required=n-silver-known-host-topology-ready
n_silver_known_host_execute_confirmed=no
mac_console_locked=Yes
mac_session_screen_locked=Yes
mac_frontmost_app=Messages
n_silver_known_host_keypress_baseline_preflight=pass
n_silver_known_host_keypress_baseline_ready=yes
n_silver_known_host_keypress_baseline_ready_scope=software_preflight_only
```

That validation was `--check-ready --allow-locked`; it did not start a capture.
Normal readiness remains blocked because execution does not allow the locked
Mac by default.

## Fresh Handoff

Regenerated the handoff:

```text
/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-cynthion-handoffs/20260511T045223Z-known-host-baseline/operator-handoff.md
```

It now prints the execute command as:

```sh
./scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh \
  --execute \
  --confirm-topology n-silver-known-host-topology-ready \
  --label n-silver-dell-known-host-keypress-baseline
```

The compact handoff status at `2026-05-11T04:52:27Z` still reports:

```text
software_preflight_ready=no
mac_console_locked=Yes
mac_session_screen_locked=Yes
mac_frontmost_app=Messages
execute_confirm_required=n-silver-known-host-topology-ready
execute_confirmed=no
latest_d6_audit_result=FAIL_D6_INCOMPLETE
latest_d6_pass_count=4
latest_d6_gap_count=25
next_action=unlock_and_focus_mac_then_recheck_known_host_readiness
```

## Validation

```text
PASS n-silver-known-host-wrapper-guard
PASS n-silver-cynthion-handoff-status
```

`bash -n` passed for the changed wrapper, handoff generator, summarizer, and
tests.

## Consequence

This is a safety improvement, not D6 proof. The next attended step still needs
the operator to set the known-host topology and unlock/focus this Mac:

```text
N-SILVER phone     -> direct Linux build-machine USB / ADB
Cynthion CONTROL  -> Linux build machine
Cynthion TARGET C -> this Mac
Cynthion TARGET A -> known keyboard
```
