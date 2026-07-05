# 20260511T044204Z P-GREEN Handoff Move/Restore Fields

Lane: `P-GREEN`
Status: read-only handoff refinement; no capture run

## Purpose

Make the generated P-GREEN handoff packets state the full attended cable
contract:

- what topology to confirm before starting,
- when to move P-GREEN,
- where to move it,
- when to restore it,
- where to restore it.

## Change

`scripts/check-p-green-cynthion-readiness.sh` now emits selected diagnostic
move/restore timing fields:

```text
diagnostic_a_operator_move_when=after_capture_window_START
diagnostic_a_operator_restore_when=after_capture_window_END
diagnostic_a_operator_restore_to=direct_build_machine_USB_ADB
diagnostic_b_operator_move_when=after_capture_window_START
diagnostic_b_operator_restore_when=after_capture_window_END
diagnostic_b_operator_restore_to=direct_build_machine_USB_ADB
```

`scripts/print-p-green-cynthion-operator-handoff.sh` prints those fields in the
`Cable Move` section and records them in `summary.txt`.

## Verification

```sh
bash -n scripts/check-p-green-cynthion-readiness.sh \
  scripts/print-p-green-cynthion-operator-handoff.sh
./scripts/print-p-green-cynthion-operator-handoff.sh --diagnostic A
./scripts/print-p-green-cynthion-operator-handoff.sh --diagnostic B
```

Generated packets:

```text
Diagnostic A handoff=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T044204Z-diagnostic-A/operator-handoff.md
Diagnostic B handoff=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T044204Z-diagnostic-B/operator-handoff.md
```

## Consequence

No D6 gate closed. The next attended Diagnostic A packet now contains the full
cable move and restore contract in one place.
