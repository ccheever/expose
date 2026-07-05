# 20260511T045121Z P-GREEN Diagnostic-Specific Handoff Status

Lane: `P-GREEN`
Status: read-only handoff refinement; no capture run

## Purpose

Avoid a confusing Diagnostic B handoff where the live `lane_status` and
`next_action` still referred to Diagnostic A.

## Change

`scripts/check-p-green-cynthion-readiness.sh` now emits selected diagnostic
status fields:

```text
diagnostic_a_lane_status=READY_FOR_OPERATOR_CONFIRMED_P_GREEN_CYNTHION_DIAGNOSTIC_A
diagnostic_a_next_action=operator_confirm_run_card_diagnostic_a_cable_state_then_execute_wrapper
diagnostic_b_lane_status=READY_FOR_OPERATOR_CONFIRMED_P_GREEN_CYNTHION_DIAGNOSTIC_B
diagnostic_b_next_action=operator_confirm_run_card_diagnostic_b_cable_state_then_execute_wrapper
```

`scripts/print-p-green-cynthion-operator-handoff.sh` reads the selected
diagnostic's status fields, falling back to the global lane status only if the
selected fields are missing.

## Verification

```sh
bash -n scripts/check-p-green-cynthion-readiness.sh \
  scripts/print-p-green-cynthion-operator-handoff.sh
./scripts/check-p-green-cynthion-readiness.sh
./scripts/print-p-green-cynthion-operator-handoff.sh --diagnostic A
./scripts/print-p-green-cynthion-operator-handoff.sh --diagnostic B
```

Latest readiness:

```text
status_file=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-readiness/p-green-cynthion-readiness-20260511T045112Z.txt
diagnostic_a_lane_status=READY_FOR_OPERATOR_CONFIRMED_P_GREEN_CYNTHION_DIAGNOSTIC_A
diagnostic_b_lane_status=READY_FOR_OPERATOR_CONFIRMED_P_GREEN_CYNTHION_DIAGNOSTIC_B
latest_d6_audit_result=FAIL_D6_INCOMPLETE
latest_d6_gap_count=25
```

Generated packets:

```text
Diagnostic A handoff=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T045121Z-diagnostic-A/operator-handoff.md
Diagnostic B handoff=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T045121Z-diagnostic-B/operator-handoff.md
```

The Diagnostic B packet now reports:

```text
lane_status=READY_FOR_OPERATOR_CONFIRMED_P_GREEN_CYNTHION_DIAGNOSTIC_B
next_action=operator_confirm_run_card_diagnostic_b_cable_state_then_execute_wrapper
```

## Consequence

No D6 gate closed. This only removes an operator-facing ambiguity from the
generated P-GREEN handoff packets.
