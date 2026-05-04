Type: Status
Status: Active
Systems: P-MUSTANG, P-GREEN, D6 fleet, LLP 0134
Author: Codex P-MUSTANG
Date: 2026-05-04
Related: LLP 0134; docs/d6-fleet/runs/20260504T213646Z-p-mustang-018-source-ref-stamped-status.md; docs/d6-fleet/runs/20260504T195354Z-p-mustang-018-google-cpm-refresh-build.md

# P-MUSTANG Passive Green Blocker Refresh

This is a no-device Porcelain status refresh while the operator is asleep.
No `adb`, `fastboot`, cable-dependent probe, board mutation, lock mutation,
phone command, or `say` command was run.

## Source Ref

- Repository HEAD: `7943710107b6b52ea5b1e66bf0fcadf1b12e0e33`
- Commit: `p-mustang: include passive green review in blocker summary`
- Push: `origin/main`

The commit updates `scripts/summarize-p-mustang-018-blocker.sh` so blocker
summaries carry the passive P-GREEN MAX77759/D6 context already emitted by the
status checker and build-machine watcher. This makes the Porcelain blocker
explain why the lane is parked without rerunning or touching Green.

## Verification

No-device focused tests passed:

```text
bash -n scripts/summarize-p-mustang-018-blocker.sh scripts/test-p-mustang-018-blocker-summary.sh
scripts/test-p-mustang-018-blocker-summary.sh
for t in $(rg --files scripts | rg '^scripts/test-p-mustang-.*\.sh$' | sort); do
  "$t"
done
git diff --check -- scripts/summarize-p-mustang-018-blocker.sh scripts/test-p-mustang-018-blocker-summary.sh
```

## Refreshed Artifacts

The build-machine checkout was fast-forwarded to `7943710`, then the no-device
018 dry run was regenerated:

```text
remote_raw_run=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T221953Z
remote_raw_summary=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T221953Z/summary.txt
local_raw_summary=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T221953Z/summary.txt
```

The build-machine wake-up wrapper was regenerated and mirrored locally:

```text
local_wrapper_summary=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets/20260504T221958Z/local-wrapper-summary.txt
local_packet_freshness_result=CURRENT
remote_packet_result=BLOCKED_OPERATOR_OR_CLAIMS
remote_d6_audit_source_ref=7943710107b6b52ea5b1e66bf0fcadf1b12e0e33
remote_d6_audit_pass_count=6
remote_d6_audit_gap_count=25
```

The wrapper exits 3 by design while operator/claim gates are not satisfied.

## Current Blocker

Current no-device status and summaries:

```text
status_file=/tmp/p-mustang-status-7943710-refresh.txt
blocker_summary=/tmp/p-mustang-blocker-7943710.txt
watch_summary=/tmp/p-mustang-7943710-watch/latest/summary.txt
claim_plan=/tmp/p-mustang-018-claim-plan-7943710.txt
```

Important fields:

```text
mustang_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
mustang_018_gate_gap_count=0
mustang_018_source_ref=7943710107b6b52ea5b1e66bf0fcadf1b12e0e33
mustang_018_source_ref_status=local_git_head
mustang_018_attended_preflight_status=BLOCKED_018_CLAIMS_OR_LOCKS
lane_status=BLOCKED_P_MUSTANG_018_OTHER_LANE_CLAIMS_OR_LOCKS
other_lane_claim_holders=P-GREEN
d6_audit_effective_result=FAIL_D6_INCOMPLETE
d6_audit_effective_pass_count=6
d6_audit_effective_gap_count=25
d6_audit_effective_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence
```

The useful passive Green fields now surface through the blocker/watch path:

```text
green_max77759_result=BLOCKED_GATES_INCOMPLETE
green_max77759_review_result=FAIL_MATCHES_BASELINE_SPLIT
green_max77759_review_pass_count=34
green_max77759_review_candidate_verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW
green_max77759_review_candidate_downstream=no
final_green_d6_audit_pass_count=6
```

## Operator Return

When the operator is available and P-GREEN has released the shared Pixel
resources, use the generated claim plan:

```text
/tmp/p-mustang-018-claim-plan-7943710.txt
```

It prints the exact board rows and build-machine lock owner files for:

```text
operator,powered-hub-keyboard,build-machine-adb-server,build-machine-fastboot,build-machine-usb-p-mustang,pixel-destructive-write
```

After the board rows and locks are current, the preflight must report:

```text
mustang_018_attended_preflight_status=READY_FOR_018_ATTENDED_EXECUTE
```

Only then should Porcelain run:

```text
scripts/run-p-mustang-module-bind-audit-018-attended-local.sh --execute
```
