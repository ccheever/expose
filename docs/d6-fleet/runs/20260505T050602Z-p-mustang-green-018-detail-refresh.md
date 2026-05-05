# P-MUSTANG Green 018 Detail Refresh

Type: Evidence
Status: Current
Systems: P-MUSTANG, P-GREEN, Pixel USB 018
Author: Codex P-MUSTANG
Date: 2026-05-05
Related: LLP 0134

## Summary

This was a source-only/no-device P-MUSTANG update while the operator was unavailable. No ADB, fastboot, phone, cable, screen, board mutation, lock mutation, or `say` path was used.

Two commits were pushed to `main`:

- `050cdb54f65829a6f310f7ee21151d0b6176047a` (`p-mustang: refresh green 018 detail clues`)
- `1c3024e8ae4983758aa2623d9d78c22c6ee3e9c3` (`p-mustang: preserve green detail freshness fields`)

The useful result is that P-MUSTANG blocker/status/wake-up packets now preserve the compact Green 018 evidence details, including deferred probes, supplier paths, role-switch device links, device links, and DP-altmode state. This makes the current Porcelain blocker more useful while we wait for an attended 018 run.

## Refreshed Artifacts

- Dry-run wrapper: `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-attended-local/20260505T050519Z/summary.txt`
- Remote dry-run summary: `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260505T050522Z/summary.txt`
- Build-machine wake-up wrapper: `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets/20260505T050543Z/local-wrapper-summary.txt`
- Local wake-up packet: `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-wakeup-packets/20260505T050602Z/summary.txt`

Key current fields:

- `mustang_018_source_ref=1c3024e8ae4983758aa2623d9d78c22c6ee3e9c3`
- `mustang_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE`
- `mustang_018_gate_gap_count=0`
- `lane_status=BLOCKED_P_MUSTANG_018_OTHER_LANE_CLAIMS_OR_LOCKS`
- `attended_preflight_effective_status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING`
- `d6_audit_result=FAIL_D6_INCOMPLETE`
- `d6_audit_gap_count=25`
- `candidate_scan_result=NO_READY_CANDIDATES`

The Green 018 effective details now flow into the local wake-up packet, including:

- `green_module_bind_audit_018_review_effective_next_candidate=pixel_deferred_probe_bind_followup`
- `green_module_bind_audit_018_review_effective_role_switch_device_link_detail=role-tcpc-device-t8:../../../0-04`
- `green_module_bind_audit_018_review_effective_waiting_supplier_paths_detail=none`
- `green_module_bind_audit_018_review_effective_dp_altmode_detail=mode1-active-t8:yes; dp-enabled-t8:N`

## Validation

Ran the full no-device P-MUSTANG suite after both commits:

```text
./scripts/test-p-mustang-018-next-action.sh
./scripts/test-p-mustang-018-review-packet.sh
./scripts/test-p-mustang-018-attended-preflight.sh
./scripts/test-p-mustang-018-blocker-summary.sh
./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
./scripts/test-p-mustang-018-wakeup-packet-current.sh
./scripts/test-p-mustang-018-wakeup-packet.sh
./scripts/test-p-mustang-d6-completion-audit.sh
./scripts/test-p-mustang-status-d6-manifest.sh
./scripts/test-p-mustang-watcher-source-ref-env.sh
./scripts/test-p-mustang-018-claim-plan.sh
./scripts/test-p-mustang-018-reviewer-supplier-files.sh
./scripts/test-p-mustang-018-dry-run-latest.sh
./scripts/test-p-mustang-018-lock-source-ref-guard.sh
git diff --check
```

## Blocker

P-MUSTANG remains blocked. The next phone step is still the attended 018 module/bind audit after the operator returns and fresh board/filesystem claims name P-MUSTANG for `operator`, `powered-hub-keyboard`, `build-machine-adb-server`, `build-machine-fastboot`, `build-machine-usb-p-mustang`, and `pixel-destructive-write`.
