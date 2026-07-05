# 20260511T043657Z P-GREEN Handoff Pre-Start Topology

Lane: `P-GREEN`
Status: read-only handoff refinement; no capture run

## Purpose

Make each generated P-GREEN handoff packet show the physical topology to
confirm before starting capture, not only the cable move during the capture
window.

## Change

`scripts/print-p-green-cynthion-operator-handoff.sh` now prints a
`Before Starting` section from the selected diagnostic's
`operator_confirm_required` readiness field. The summary also records
`confirm_required`.

## Verification

```sh
bash -n scripts/print-p-green-cynthion-operator-handoff.sh \
  scripts/check-p-green-cynthion-readiness.sh
./scripts/print-p-green-cynthion-operator-handoff.sh --diagnostic A
./scripts/print-p-green-cynthion-operator-handoff.sh --diagnostic B
```

Generated packets:

```text
Diagnostic A handoff=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T043657Z-diagnostic-A/operator-handoff.md
Diagnostic B handoff=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T043657Z-diagnostic-B/operator-handoff.md
```

The Diagnostic A packet now asks the operator to confirm:

```text
CONTROL_to_build_machine
TARGET_C_to_build_machine
TARGET_A_empty
P_GREEN_direct_build_machine_ADB
```

The Diagnostic B packet now asks the operator to confirm:

```text
CONTROL_to_build_machine
TARGET_A_Dell_KB216
TARGET_C_empty
P_GREEN_direct_build_machine_ADB
```

## Consequence

No D6 gate closed. This is an operator-error reduction step before the next
attended P-GREEN Cynthion move.
