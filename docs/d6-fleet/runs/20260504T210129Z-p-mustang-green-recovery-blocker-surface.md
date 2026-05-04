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

Latest local P-MUSTANG status after committing the remote Green lane-status
normalization, refreshing the build-machine dry-run, mirroring it locally, and
regenerating the build-machine wake-up packet:

```text
mustang_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
mustang_018_gate_gap_count=0
mustang_018_summary_source_ref=0de9e3e078e1d0886a82d8ee7237c7b36230cd01
mustang_018_source_ref=0de9e3e078e1d0886a82d8ee7237c7b36230cd01
mustang_018_summary_source_ref_matches=yes
mustang_018_attended_preflight_status=BLOCKED_018_CLAIMS_OR_LOCKS
mustang_018_attended_preflight_gap_count=11
mustang_018_build_machine_wakeup_freshness_result=CURRENT
mustang_018_build_machine_wakeup_remote_other_lane_claim_holders=P-GREEN
mustang_018_build_machine_wakeup_remote_green_lane_status=READY_FOR_RECAPTURE_AND_QUALIFICATION_CHAIN
mustang_018_build_machine_wakeup_remote_green_next_operator_action=wait_for_p_green_max77759_attended_gate_or_board_review
mustang_018_build_machine_wakeup_remote_green_supervisor_final_result=PASS_QUALIFICATION_SMOKE
mustang_018_build_machine_wakeup_remote_green_supervisor_action_result=PASS_QUALIFICATION_SMOKE
mustang_018_build_machine_wakeup_remote_green_supervisor_progress_stale=yes
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_result=MODULE_BIND_AUDIT_018_RUNNING
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_stale=yes
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_freshness_result=STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY
green_lane_status=BLOCKED_TARGET_ABSENT
green_next_operator_action=connect_green_to_build_machine_or_enter_bootloader
d6_audit_effective_result=FAIL_D6_INCOMPLETE
d6_audit_effective_gap_count=25
d6_audit_effective_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence
next_p_mustang_action=wait_for_other_lane_claims_release_then_claim_p_mustang_018
lane_status=BLOCKED_P_MUSTANG_018_OTHER_LANE_CLAIMS_OR_LOCKS
```

Artifacts:

```text
remote_dry_run=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T211213Z/summary.txt
local_dry_run=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T211213Z/summary.txt
build_machine_wakeup_packet=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets/20260504T211233Z/local-wrapper-summary.txt
local_status=/tmp/p-mustang-status-0de9e3e.txt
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
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && git fetch --quiet origin main && git merge --ff-only origin/main && EXPOSE_BUILD_ROOT=/home/ccheever/expose-build ./scripts/run-p-mustang-module-bind-audit-018.sh'
scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh --sync-remote
scripts/check-p-mustang-lane-status.sh > /tmp/p-mustang-status-0de9e3e.txt
```

All passed.
