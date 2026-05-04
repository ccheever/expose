# P-MUSTANG Green Recovery Blocker Surface

**Date:** 2026-05-04T21:01:29Z  
**Lane:** P-MUSTANG / Porcelain `58160DLCQ001ZL`  
**Attention class:** Unattended / no-device  
**Author:** Codex P-MUSTANG

## Summary

Porcelain is still blocked from D6 by the attended 018 module-bind audit. The
current local board/lock view shows P-GREEN holding shared resources while
Green is recovery-blocked.

The P-MUSTANG blocker summary now names the other-lane holder and carries the
Green recovery context:

```text
other_lane_claim_holders=P-GREEN
green_lane_status=BLOCKED_TARGET_ABSENT
green_next_operator_action=connect_green_to_build_machine_or_enter_bootloader
remote_green_module_bind_audit_018_latest_result=MODULE_BIND_AUDIT_018_RUNNING
remote_green_module_bind_audit_018_latest_stale=yes
remote_green_module_bind_audit_018_review_freshness_result=STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY
```

The wake-up packet and build-machine wrapper now propagate the same fields into
their summaries and operator handoff text. This makes the practical unblock
clear without touching Green, board rows, locks, or any phone.

Follow-up: the wake-up freshness checker now normalizes the build-machine
packet's remote holder and Green lane status fields, and
`check-p-mustang-lane-status.sh` exposes them as:

```text
mustang_018_build_machine_wakeup_remote_other_lane_claim_holders
mustang_018_build_machine_wakeup_remote_green_lane_status
mustang_018_build_machine_wakeup_remote_green_next_operator_action
mustang_018_build_machine_wakeup_remote_green_supervisor_final_result
mustang_018_build_machine_wakeup_remote_green_supervisor_action_result
mustang_018_build_machine_wakeup_remote_green_supervisor_progress_stale
```

The local and build-machine watchers also carry these fields in progress files,
final summaries, status-change environment variables, and stdout. This keeps
local Porcelain status from hiding differences between local Green state and
the authoritative build-machine packet.

## Live State

Latest local P-MUSTANG status after refreshing the dry-run and build-machine
wake-up packet:

```text
mustang_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
mustang_018_gate_gap_count=0
mustang_018_summary_source_ref=b1d851a5e63a9382d5d4750221a042ac1dd1ecdb
mustang_018_source_ref=b1d851a5e63a9382d5d4750221a042ac1dd1ecdb
mustang_018_summary_source_ref_matches=yes
mustang_018_attended_preflight_status=BLOCKED_018_CLAIMS_OR_LOCKS
green_lane_status=BLOCKED_TARGET_ABSENT
green_next_operator_action=connect_green_to_build_machine_or_enter_bootloader
d6_audit_effective_result=FAIL_D6_INCOMPLETE
d6_audit_effective_gap_count=25
d6_audit_effective_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence
lane_status=BLOCKED_P_MUSTANG_018_OTHER_LANE_CLAIMS_OR_LOCKS
```

## Verification

```text
bash -n scripts/summarize-p-mustang-018-blocker.sh scripts/prepare-p-mustang-018-wakeup-packet.sh scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh scripts/test-p-mustang-018-blocker-summary.sh scripts/test-p-mustang-018-wakeup-packet.sh scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
bash -n scripts/check-p-mustang-018-wakeup-packet-current.sh scripts/check-p-mustang-lane-status.sh scripts/watch-p-mustang-lane-status.sh scripts/watch-p-mustang-build-machine-status.sh scripts/test-p-mustang-018-wakeup-packet-current.sh scripts/test-p-mustang-018-attended-preflight.sh scripts/test-p-mustang-watcher-source-ref-env.sh
scripts/test-p-mustang-018-blocker-summary.sh
scripts/test-p-mustang-018-wakeup-packet.sh
scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
scripts/test-p-mustang-018-wakeup-packet-current.sh
scripts/test-p-mustang-018-attended-preflight.sh
scripts/test-p-mustang-watcher-source-ref-env.sh
for t in $(rg --files scripts | rg '^scripts/test-p-mustang-.*\.sh$' | sort); do "$t" || exit $?; done
```

All passed.
