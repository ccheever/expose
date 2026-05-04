# P-MUSTANG Scanner Reason Column

Time: 2026-05-04T00:55:25Z
Lane: P-MUSTANG
Agent: Codex P-MUSTANG
Attention: unattended
Result: ready tooling/no phone run

## Purpose

Make `scripts/scan-p-mustang-replication-candidates.sh` more useful for future
P-GREEN-to-P-MUSTANG evidence review by printing the `gate_reason` emitted by
`scripts/check-p-mustang-replication-gate.sh` for every candidate row.

This does not change the gate semantics, exit codes, or the P-MUSTANG blocked
state. It is only a read-only reporting improvement.

## Verification

Local checks:

```text
bash -n scripts/scan-p-mustang-replication-candidates.sh scripts/check-p-mustang-replication-gate.sh scripts/compare-pixel-usb-evidence-signals.sh
```

Synthetic fixtures:

```text
rc_all=0
blocked  | BLOCKED_MATCHES_P_MUSTANG_017 | expose-pixel-d4-blocked | candidate does not improve or sharpen the 017 split
ready    | READY_FOR_BOARD_REVIEW        | expose-pixel-d4-ready   | candidate has downstream USB plus HID/input; display, shell, persistence, recovery, and reproduction still require separate proof
scan_result=READY_CANDIDATE_FOUND

rc_blocked=3
blocked  | BLOCKED_MATCHES_P_MUSTANG_017 | expose-pixel-d4-blocked | candidate does not improve or sharpen the 017 split
scan_result=NO_READY_CANDIDATES
```

Build-machine retained evidence scan, using a copied test script set under
`/tmp/p-mustang-scan-script-reason`:

```text
blocked  | BLOCKED_NO_ACTIONABLE_USB_DELTA | expose-pixel-d4-014 | candidate differs from baseline but does not show downstream, HID/input, or usb_comm
scan_summary:
scanned=1
ready=0
malformed=0
scan_result=NO_READY_CANDIDATES
scan_exit=3
```

## Interpretation

No retained Pixel evidence reopens P-MUSTANG. The scanner now gives the board a
single-line reason for each blocked or ready candidate, which should reduce
manual parsing when a future Green MAX77759 evidence bundle appears.

## Summary

```text
lane=P-MUSTANG
classification=ready-tooling
phone_commands=none
script=scripts/scan-p-mustang-replication-candidates.sh
change=print gate_reason per candidate row
synthetic_ready_exit=0
synthetic_blocked_exit=3
build_machine_scan_exit=3
build_machine_scan_result=NO_READY_CANDIDATES
p_mustang_reopened=no
```
