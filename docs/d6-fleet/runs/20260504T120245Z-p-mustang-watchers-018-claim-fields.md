# 20260504T120245Z P-MUSTANG Watchers 018 Claim Fields

Lane: `P-MUSTANG`
Attention: unattended / no-device watcher check
Phone commands: none
`adb`/`fastboot`: none
`say`: none

## Change

Updated both P-MUSTANG watchers so their progress and final summaries include
the P-MUSTANG 018 action, result, gate count, board lanes, and filesystem lock
lanes from `scripts/check-p-mustang-lane-status.sh`.

The local/SSH watcher also exports those values to any future
`--status-change-command` environment. No status-change command was configured
for verification, so no audio prompt ran.

## Verification

Ran the Mac-side SSH watcher for one no-device iteration:

```sh
./scripts/watch-p-mustang-build-machine-status.sh \
  --max-iterations 1 \
  --interval-seconds 0 \
  --status-root /tmp/p-mustang-build-watch-018-claim-fields-local
```

Observed:

```text
final_result=TIMEOUT_BASELINE_STATUS
final_lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
final_next_p_mustang_action=wait_for_operator_then_claim_and_run_p_mustang_018
final_mustang_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
final_mustang_018_gate_gap_count=0
final_mustang_018_board_operator_status=unavailable-asleep-no-attended-runs
final_mustang_018_board_operator_lane=-
final_mustang_018_board_powered-hub-keyboard_lane=-
final_mustang_018_board_build-machine-adb-server_lane=-
final_mustang_018_board_build-machine-fastboot_lane=-
final_mustang_018_board_build-machine-usb-p-mustang_lane=-
final_mustang_018_board_pixel-destructive-write_lane=-
final_mustang_018_lock_build-machine-adb-server_lane=missing
final_mustang_018_lock_build-machine-fastboot_lane=missing
final_mustang_018_lock_build-machine-usb-p-mustang_lane=missing
final_mustang_018_lock_pixel-destructive-write_lane=missing
exit_status=3
```

After committing and syncing the build-machine checkout, ran the build-machine
watcher for one no-device iteration:

```sh
./scripts/watch-p-mustang-lane-status.sh \
  --max-iterations 1 \
  --interval-seconds 0 \
  --status-root /tmp/p-mustang-lane-watch-018-claim-fields-remote
```

Observed the same claim-lane fields in both:

```text
/tmp/p-mustang-lane-watch-018-claim-fields-remote/latest/summary.txt
/tmp/p-mustang-lane-watch-018-claim-fields-remote/latest-progress.txt
```

## Result

Ready. The default no-device watchers still time out at the current baseline,
but they now show the exact attended-run blockers: operator unavailable,
required board lanes unclaimed, and required filesystem locks missing.
