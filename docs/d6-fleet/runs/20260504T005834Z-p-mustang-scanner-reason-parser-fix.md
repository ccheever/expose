# P-MUSTANG Scanner Reason Parser Fix

Time: 2026-05-04T00:58:34Z
Lane: P-MUSTANG
Agent: Codex P-MUSTANG
Attention: unattended
Result: ready tooling/no phone run

## Purpose

The first build-machine run of the new scanner reason column showed that
`gate_reason` values containing `=` were truncated because the scanner parsed
fields with `awk -F '='`. The current blocked `014` reason ended at
`usb_comm` instead of preserving `usb_comm=true`.

This updates the scanner's field parser to split only at the first `=` and
return the rest of the line intact. It does not change gate semantics or
authorize any P-MUSTANG phone run.

## Verification

Local checks:

```text
bash -n scripts/scan-p-mustang-replication-candidates.sh scripts/check-p-mustang-replication-gate.sh scripts/compare-pixel-usb-evidence-signals.sh
git diff --check -- scripts/scan-p-mustang-replication-candidates.sh docs/d6-fleet/lanes/p-mustang.md docs/d6-fleet/runs/20260504T005525Z-p-mustang-scanner-reason-column.md docs/d6-fleet/runs/20260504T005834Z-p-mustang-scanner-reason-parser-fix.md
```

Build-machine read-only refresh:

```text
repo_ref=origin/main after parser fix
repo_status=0
adb_state=device
boot_completed=1
fingerprint=google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys
fastboot_rows=0
```

Post-fix scanner result:

```text
blocked  | BLOCKED_NO_ACTIONABLE_USB_DELTA | expose-pixel-d4-014 | candidate differs from baseline but does not show downstream, HID/input, or usb_comm=true
scan_summary:
scanned=1
ready=0
malformed=0
scan_result=NO_READY_CANDIDATES
scan_exit=3
```

## Summary

```text
lane=P-MUSTANG
classification=ready-tooling
phone_commands=serial-pinned read-only adb state/getprop only
script=scripts/scan-p-mustang-replication-candidates.sh
change=parse gate_reason values containing equals signs intact
build_machine_scan_exit=3
build_machine_scan_result=NO_READY_CANDIDATES
p_mustang_reopened=no
```
