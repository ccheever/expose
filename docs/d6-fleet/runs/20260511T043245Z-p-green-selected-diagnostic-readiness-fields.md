# 20260511T043245Z P-GREEN Selected Diagnostic Readiness Fields

Lane: `P-GREEN`
Status: read-only readiness and handoff refinement; no capture run

## Purpose

Make the P-GREEN handoff packets mechanically distinguish Diagnostic A and
Diagnostic B readiness instead of reporting a single generic preflight field.

## Changes

- `scripts/check-p-green-cynthion-readiness.sh` now emits:
  - `diagnostic_b_preflight_ready`
  - `diagnostic_b_preflight_missing`
  - `diagnostic_b_operator_confirm_required`
- `scripts/print-p-green-cynthion-operator-handoff.sh` now reads the selected
  diagnostic's own preflight fields.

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
status_file=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-readiness/p-green-cynthion-readiness-20260511T043245Z.txt
diagnostic_a_preflight_ready=yes
diagnostic_a_operator_confirm_required=CONTROL_to_build_machine,TARGET_C_to_build_machine,TARGET_A_empty,P_GREEN_direct_build_machine_ADB
diagnostic_b_preflight_ready=yes
diagnostic_b_operator_confirm_required=CONTROL_to_build_machine,TARGET_A_Dell_KB216,TARGET_C_empty,P_GREEN_direct_build_machine_ADB
latest_d6_audit_result=FAIL_D6_INCOMPLETE
latest_d6_gap_count=26
```

Generated packets:

```text
Diagnostic A handoff=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T043245Z-diagnostic-A/operator-handoff.md
Diagnostic B handoff=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T043245Z-diagnostic-B/operator-handoff.md
```

## Consequence

No D6 gate closed. The next useful step remains an attended cable move. The
latest Diagnostic A packet is the one to use if the operator chooses the
N-SILVER-style inline ADB check before the D6-relevant phone-host keyboard
attach.
