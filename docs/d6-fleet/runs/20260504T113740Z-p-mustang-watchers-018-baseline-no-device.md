# 20260504T113740Z P-MUSTANG Watchers 018 Baseline No-Device

Lane: `P-MUSTANG`
Attention: unattended / no-device watcher check
Phone commands: none
`adb`/`fastboot`: none
`say`: none

## Change

Updated the P-MUSTANG watchers for the current Porcelain lane state:

- default baseline is now `BLOCKED_OPERATOR_UNAVAILABLE_018_READY`;
- `scripts/watch-p-mustang-build-machine-status.sh` no longer asks the remote
  status checker to run `--check-device` by default;
- the SSH watcher has an explicit `--check-device` option for later attended or
  claim-safe windows.

This prevents a future default watcher from treating the current known block as
a status-change event, and avoids serial-pinned device reads while the operator
is unavailable.

## Verification

Ran the SSH watcher for one no-device iteration:

```sh
./scripts/watch-p-mustang-build-machine-status.sh \
  --max-iterations 1 \
  --interval-seconds 0 \
  --status-root /tmp/p-mustang-build-watch-no-device
```

Observed:

```text
watch_rc=3
baseline_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
check_device=no
final_result=TIMEOUT_BASELINE_STATUS
final_lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
exit_status=3
```

The underlying remote status file also recorded:

```text
check_device=no
board_operator_status=unavailable-asleep-no-attended-runs
mustang_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
next_p_mustang_action=wait_for_operator_then_claim_and_run_p_mustang_018
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
```

No status-change command was configured, so no `say` command ran.
