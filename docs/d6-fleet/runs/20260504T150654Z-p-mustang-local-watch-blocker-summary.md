# 20260504T150654Z P-MUSTANG Local Watch Blocker Summary

Lane: `P-MUSTANG`
Attention: unattended / no-device local watcher parity
Phone commands: none
`adb`/`fastboot`: none
`say`: none

## Change

`scripts/watch-p-mustang-lane-status.sh` now writes the same per-poll
P-MUSTANG 018 blocker summary artifact that the build-machine SSH watcher
already writes. Each local watcher run now records:

```text
blocker_summary_file=<run-dir>/p-mustang-018-blocker-summary-<timestamp>.txt
final_blocker_summary_file=<same path>
p-mustang-018-blocker-summary-latest.txt -> latest blocker summary
```

The local status-change command environment also receives
`P_MUSTANG_BLOCKER_SUMMARY_FILE`.

## Verification

Host-only checks:

```text
bash -n scripts/watch-p-mustang-lane-status.sh
git diff --check -- scripts/watch-p-mustang-lane-status.sh
```

Live no-device local watcher:

```text
./scripts/watch-p-mustang-lane-status.sh --status-root /tmp/p-mustang-local-watch-blocker-summary --max-iterations 1 --interval-seconds 0
exit_status=3
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
blocker_summary_file=/tmp/p-mustang-local-watch-blocker-summary/20260504T150633Z/p-mustang-018-blocker-summary-20260504T150633Z.txt
```

The blocker summary reports:

```text
summary_result=BLOCKED
phone_run_authorized=no
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
mustang_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
mustang_018_gate_gap_count=0
operator_blocker=yes
gate_blocker=no
board_claim_blockers=operator,powered-hub-keyboard,build-machine-adb-server,build-machine-fastboot,build-machine-usb-p-mustang,pixel-destructive-write
lock_blockers=build-machine-adb-server,build-machine-fastboot,build-machine-usb-p-mustang,pixel-destructive-write
claim_plan_command=./scripts/print-p-mustang-018-claim-plan.sh
execute_command=./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh --execute
```

`progress.txt`, `summary.txt`, and the blocker summary all carry the future
`mustang_018_review_packet_*` fields.

## Result

P-MUSTANG remains operator-blocked for 018. Local unattended watcher output now
has the same compact blocker handoff artifact as the SSH watcher, without
touching the phone.
