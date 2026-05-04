# 20260504T125334Z P-MUSTANG Status Wrapper Source

Lane: `P-MUSTANG`
Status: blocked; no phone run
Attention: no-device status hygiene

## Result

The Mac-local P-MUSTANG status checker was reading the local raw 018 summary:

```text
/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T110112Z/summary.txt
mustang_018_result=BLOCKED_GATES_INCOMPLETE
mustang_018_gate_gap_count=5
```

That was stale for Mac-side work because recent 018 dry-runs execute the raw
gate on build-machine and write the current remote state into the local attended
launcher summary as `remote_*` fields.

The checker now prefers a newer local attended-wrapper summary when
`P_MUSTANG_MODULE_BIND_AUDIT_018_SUMMARY` is not explicit, and reads
`remote_*` fields as the canonical 018 gate values:

```text
mustang_018_summary=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-attended-local/20260504T125030Z/summary.txt
mustang_018_summary_source=local_attended_remote_wrapper
mustang_018_raw_summary=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T110112Z/summary.txt
mustang_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
mustang_018_gate_gap_count=0
mustang_018_probe_boot_policy=neutral_common_gki_no_force_usb_comm
mustang_018_probe_boot_policy_status=pass
```

The Mac-local checker can still report local intake artifact gaps because Green
and Pixel evidence roots are authoritative on build-machine. The intended
Mac-side lane status path remains the build-machine watcher. A one-iteration
remote watcher after the launcher guards reported:

```text
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
next_p_mustang_action=wait_for_operator_then_claim_and_run_p_mustang_018
mustang_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
mustang_018_gate_gap_count=0
green_module_bind_audit_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
green_module_bind_audit_018_gate_gap_count=0
intake_result=BLOCKED_GREEN_MAX77759_REVIEWED_NEGATIVE
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
status_file=/tmp/p-mustang-build-machine-status-after-guards/20260504T125309Z/p-mustang-build-machine-status-20260504T125309Z.txt
```

## Verification

```text
bash -n scripts/check-p-mustang-lane-status.sh
git diff --check -- scripts/check-p-mustang-lane-status.sh
./scripts/check-p-mustang-lane-status.sh
./scripts/watch-p-mustang-build-machine-status.sh --sync-remote --max-iterations 1 --interval-seconds 1 --status-root /tmp/p-mustang-build-machine-status-after-guards
```

## Next

No Porcelain phone command was run. The lane remains blocked only on operator
availability and fresh P-MUSTANG board/filesystem claims for 018.
