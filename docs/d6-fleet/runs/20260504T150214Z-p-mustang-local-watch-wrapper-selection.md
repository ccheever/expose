# 20260504T150214Z P-MUSTANG Local Watch Wrapper Selection

Lane: `P-MUSTANG`
Attention: unattended / no-device local status hardening
Phone commands: none
`adb`/`fastboot`: none
`say`: none

## Change

The local P-MUSTANG status checker now prefers the Mac attended-launcher
summary when it contains either `remote_*` dry-run fields or
`previous_wrapper_*` fields from a blocked execute preflight. This keeps the
Mac-side no-device checker from falling back to an older local raw 018 fixture
after a newer remote dry-run has proven the current 018 gates.

The local watcher also now carries the same P-MUSTANG 018 handoff and review
packet fields that the build-machine watcher already surfaces:

```text
mustang_018_required_board_resources
mustang_018_required_lock_resources
mustang_018_attended_execute_command
mustang_018_claim_plan_command
mustang_018_preflight_ready_check
mustang_018_review_packet_status
mustang_018_review_packet_result
mustang_018_review_packet_next_candidate
mustang_018_review_packet_next_action
mustang_018_review_packet_phone_run_authorized
mustang_018_review_packet_remote_summary
```

Finally, a reviewed-negative Green/MAX77759 legacy intake artifact error no
longer masks the current Porcelain path when 018 itself is ready. The legacy
intake error remains visible as `intake_result=ERROR_ARTIFACT_GAPS`, but
`lane_status` now reflects the actual 018 blocker.

## Verification

Host-only checks:

```text
bash -n scripts/check-p-mustang-lane-status.sh scripts/watch-p-mustang-lane-status.sh scripts/test-p-mustang-018-attended-preflight.sh
git diff --check -- scripts/check-p-mustang-lane-status.sh scripts/watch-p-mustang-lane-status.sh scripts/test-p-mustang-018-attended-preflight.sh
./scripts/test-p-mustang-018-attended-preflight.sh
PASS ready status=READY_FOR_018_ATTENDED_EXECUTE gaps=0
PASS operator_unavailable status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING gaps=1
PASS missing_lock status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=1
PASS expired_claim status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=6
PASS local_wrapper_previous source=local_attended_remote_wrapper
```

Live no-device local status:

```text
./scripts/check-p-mustang-lane-status.sh --status-file /tmp/p-mustang-local-status-after-legacy-intake-override.txt
exit_status=3
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
mustang_018_summary_source=local_attended_remote_wrapper
mustang_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
mustang_018_gate_gap_count=0
mustang_018_attended_preflight_status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING
mustang_018_attended_preflight_gap_count=17
intake_result=ERROR_ARTIFACT_GAPS
next_p_mustang_action=wait_for_operator_then_claim_and_run_p_mustang_018
```

Live no-device local watcher:

```text
./scripts/watch-p-mustang-lane-status.sh --status-root /tmp/p-mustang-local-watch-after-wrapper-select --max-iterations 1 --interval-seconds 0
exit_status=3
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
mustang_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
mustang_018_gate_gap_count=0
mustang_018_review_packet_status=missing
```

The watcher run directory contains the new review packet fields in
`progress.txt`, `summary.txt`, and the raw status file:

```text
/tmp/p-mustang-local-watch-after-wrapper-select/20260504T150145Z
```

Build-machine verification after fast-forwarding
`/home/ccheever/projects/expose-p-mustang-main` to commit `51c3c0e`:

```text
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && ./scripts/test-p-mustang-018-attended-preflight.sh'
PASS ready status=READY_FOR_018_ATTENDED_EXECUTE gaps=0
PASS operator_unavailable status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING gaps=1
PASS missing_lock status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=1
PASS expired_claim status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=6
PASS local_wrapper_previous source=local_attended_remote_wrapper
```

Remote no-device watcher sample:

```text
./scripts/watch-p-mustang-build-machine-status.sh --max-iterations 1 --interval-seconds 0 --status-root /tmp/p-mustang-build-watch-after-local-wrapper-select
exit_status=3
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
mustang_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
mustang_018_gate_gap_count=0
mustang_018_attended_preflight_gap_count=17
green_module_bind_audit_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
intake_result=BLOCKED_GREEN_MAX77759_REVIEWED_NEGATIVE
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
```

The build-machine watcher artifacts also contain `mustang_018_review_packet_*`
fields in `progress.txt`, `summary.txt`, the blocker summary, and the raw
status file under:

```text
/tmp/p-mustang-build-watch-after-local-wrapper-select/20260504T150402Z
```

## Result

P-MUSTANG remains blocked by operator availability plus board/lock claims. This
change does not authorize a phone run; it makes the unattended local status
surface match the current 018-ready blocker.
