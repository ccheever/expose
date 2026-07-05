# 20260511T053924Z N-SILVER Objective Audit Refresh

Lane: `N-SILVER`
Status: objective not complete; Cynthion readiness tooling is current but D6
is still unproven

## Objective

Use the Cynthion to get N-SILVER to D6, record what is learned, and identify
anything needed from the operator.

## Success Criteria

The objective is complete only when N-SILVER has real D6 evidence, not
Cynthion transport, guard tooling, handoff packets, or readiness summaries.
The current audit contract requires:

- N-SILVER identity: lane, serial `00339362A000940`, product `FroggerPro`.
- Expose boot identity: Expose kernel active, Expose PID 1, stock init absent.
- Repeatable host boot.
- Built-in display text.
- Keyboard shell input.
- Rootfs write/readback under `/expose-metadata/d6`.
- Reboot and power-cycle persistence.
- Source/partition recovery documentation.
- Non-operator reproduction.
- Evidence-control transition.

## Prompt-To-Artifact Checklist

| Requirement | Evidence inspected | Status |
| --- | --- | --- |
| Use Cynthion on N-SILVER | `docs/d6-fleet/runs/20260511T023014Z-n-silver-cynthion-protocol1-restore.md`, `docs/d6-fleet/runs/20260511T050507Z-n-silver-transport-still-stable.md` | Partial: N-SILVER analyzer is restored to protocol `1`, ADB/device-mode pass-through works, and a live bus capture saw tokens during serial-pinned `adb get-state`. This is transport evidence only. |
| Establish safe next Cynthion run | `scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh`, `scripts/test-n-silver-known-host-wrapper-guard.sh`, `docs/d6-fleet/runs/20260511T045223Z-n-silver-known-host-execute-confirm-guard.md` | Complete for guarding: `--execute` requires `--confirm-topology n-silver-known-host-topology-ready`, and local guard coverage passes. |
| Provide current operator handoff | `/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-cynthion-handoffs/20260511T051117Z-known-host-baseline/operator-handoff.md`, `scripts/print-n-silver-cynthion-operator-handoff.sh`, `docs/d6-fleet/runs/20260511T051117Z-n-silver-operator-handoff-refresh.md` | Complete for the current next step. Handoff includes topology, guarded command, success/invalid signals, restore state, Mac lock status, and D6 audit status. |
| Provide compact handoff status | `scripts/summarize-n-silver-cynthion-handoff-status.sh`, `scripts/test-n-silver-cynthion-handoff-status.sh` | Complete for the latest generated handoff. It is explicitly non-live (`status_live_probe=no`), points at `status_source_timestamp_utc=20260511T051117Z`, and prints the next safe command. |
| Provide unattended readiness watch | `scripts/watch-n-silver-known-host-readiness.sh`, `scripts/test-n-silver-known-host-readiness-watch.sh`, `docs/d6-fleet/runs/20260511T051520Z-n-silver-readiness-watch-helper.md` | Complete for no-capture polling. It records `safe_mode=check_ready_only`, `execute_used=no`, and `topology_confirm_used=no`. Latest real watch remains blocked by Mac lock. |
| Provide compact readiness-watch status | `scripts/summarize-n-silver-known-host-readiness-watch.sh`, `scripts/test-n-silver-known-host-readiness-watch-status.sh`, `docs/d6-fleet/runs/20260511T052029Z-n-silver-readiness-watch-status-summarizer.md` | Complete for inspecting latest watch state without hardware access. Latest status is `watch_status=BLOCKED_MAC_LOCKED`, `ready=no`, `execute_used=no`. |
| Record what was learned | N-SILVER run notes, lane doc, board, operator log, LLP 0129 | Complete for current Cynthion findings and handoff tooling. |
| Tell user what is needed | Current handoff, run card, operator log, compact status commands | Complete: set known-host topology, unlock/focus this Mac, then run the printed readiness command. |
| Get N-SILVER to D6 | `./scripts/audit-n-silver-d6-completion.sh --manifest docs/d6-fleet/templates/n-silver-d6-claimed-run.manifest.template` | Not complete: `FAIL_D6_INCOMPLETE`, `pass_count=4`, `gap_count=25`. |

## Current Evidence

Read-only readiness-watch status at `2026-05-11T05:39:24Z`:

```text
readiness_watch_status=present
status_source=latest_readiness_watch_summary
status_source_timestamp_utc=20260511T051520Z
status_live_probe=no
watch_status=BLOCKED_MAC_LOCKED
ready=no
mac_console_locked=Yes
mac_session_screen_locked=Yes
mac_frontmost_app=Messages
safe_mode=check_ready_only
execute_used=no
topology_confirm_used=no
next_action=unlock_and_focus_mac_then_continue_readiness_watch_or_recheck
next_command=./scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh --check-ready --label n-silver-known-host-pre-execute-ready
watch_status_rc=3
```

Read-only compact handoff status at `2026-05-11T05:39:24Z`:

```text
handoff_status=present
status_source=latest_generated_handoff_summary
status_source_timestamp_utc=20260511T051117Z
status_live_probe=no
check_ready_rc=1
software_preflight_ready=no
mac_console_locked=Yes
mac_session_screen_locked=Yes
mac_frontmost_app=Messages
execute_confirm_required=n-silver-known-host-topology-ready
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
next_command=./scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh --check-ready --label n-silver-known-host-pre-execute-ready
handoff_status_rc=3
```

Manifest-backed D6 audit at `2026-05-11T05:39:24Z`:

```text
pass_count=4
gap_count=25
audit_result=FAIL_D6_INCOMPLETE
audit_rc=3
```

Final validation after linking this audit from the board, operator log, and
lane passed:

```text
git diff --check: pass
bash -n: pass for N-SILVER readiness-watch, readiness-watch-status,
handoff-status, known-host wrapper, stock Android attach wrapper, status, audit,
and shared Cynthion correlation scripts
PASS n-silver-known-host-readiness-watch-status
PASS n-silver-known-host-readiness-watch
PASS n-silver-cynthion-handoff-status
PASS n-silver-known-host-wrapper-guard
```

Expected-negative rechecks at `2026-05-11T05:47:51Z` remained unchanged:

```text
watch_status_rc=3
watch_status=BLOCKED_MAC_LOCKED
ready=no

handoff_status_rc=3
check_ready_rc=1
latest_d6_audit_result=FAIL_D6_INCOMPLETE
latest_d6_pass_count=4
latest_d6_gap_count=25

audit_rc=3
audit_result=FAIL_D6_INCOMPLETE
pass_count=4
gap_count=25
```

The concrete missing D6 gates are the manifest `yes` requirements and evidence
paths for Expose kernel/PID1/no-stock-init, repeatable boot, display text,
keyboard shell input, rootfs write/readback, reboot/power persistence,
recovery documentation, non-operator reproduction, evidence-control
transition, and rootfs bundle review.

## Consequence For D6

Progress is real but still preparatory: transport is recovered, the selected
N-SILVER Cynthion is usable, known-host baseline tooling is guarded, the
operator handoff is current, and readiness/status polling is explicit. None of
that proves N-SILVER D6.

The next D6-relevant N-SILVER action remains the same-analyzer known-host
keyboard baseline:

```text
N-SILVER phone     -> direct Linux build-machine USB / ADB
Cynthion CONTROL  -> Linux build machine
Cynthion TARGET C -> this Mac
Cynthion TARGET A -> known keyboard
```

After that topology is set, unlock/focus a visible non-secure Mac text field
and run:

```sh
./scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh \
  --check-ready \
  --label n-silver-known-host-pre-execute-ready
```

Only after normal readiness passes should the guarded execute command from the
handoff packet be used.
