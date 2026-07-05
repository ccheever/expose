# 20260511T043227Z N-SILVER Cynthion Operator Handoff

Lane: `N-SILVER`
Status: read-only handoff packet generated; normal readiness blocked by Mac lock

## Purpose

Generate a concise operator handoff packet for the next N-SILVER Cynthion step:
the same-analyzer known-host keyboard baseline. This reduces the chance of
moving the wrong Cynthion cable or interpreting a locked-Mac run as keyboard
evidence.

## Added Tooling

```text
scripts/print-n-silver-cynthion-operator-handoff.sh
scripts/summarize-n-silver-cynthion-handoff-status.sh
```

The script runs the N-SILVER known-host wrapper in `--check-ready` mode, writes
a Markdown handoff and summary, and runs the N-SILVER D6 audit. If normal
readiness is blocked before topology fields are printed, it performs a
check-only `--allow-locked` validation to capture analyzer, ADB, and topology
field state. It does not start a capture, move Cynthion bitstreams, run
`adb shell`, reboot, flash, or `fastboot boot`.

The summarizer reads the latest generated handoff summary and prints a compact
machine-readable status without re-running ADB, fastboot, Cynthion capture, or
the readiness generator.

## Verification

Syntax:

```sh
bash -n scripts/print-n-silver-cynthion-operator-handoff.sh
```

Generated handoff:

```text
handoff=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-cynthion-handoffs/20260511T043227Z-known-host-baseline/operator-handoff.md
summary=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-cynthion-handoffs/20260511T043227Z-known-host-baseline/summary.txt
check_ready_rc=1
allow_locked_topology_check_rc=0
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
```

Latest summarizer result:

```text
handoff_status=present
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

## Operator Packet Contents

The packet names the next physical topology:

```text
N-SILVER phone     -> direct Linux build-machine USB / ADB
Cynthion CONTROL  -> Linux build machine
Cynthion TARGET C -> this Mac
Cynthion TARGET A -> known keyboard
```

It also records the command:

```sh
./scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh \
  --execute \
  --label n-silver-dell-known-host-keypress-baseline
```

and the post-baseline restore state:

```text
Leave Cynthion CONTROL on the Linux build machine.
Restore Cynthion TARGET C to the Linux build machine.
Restore N-SILVER to Cynthion TARGET A.
Confirm build-machine ADB sees 00339362A000940 as device.
```

## D6 Consequence

No D6 gate closed. The current live blocker remains attended: unlock and focus
this Mac, then set the known-host topology. The generated handoff is an
operational artifact, not evidence of Expose PID 1, display text, keyboard
shell input, persistence, recovery, or reproduction.
