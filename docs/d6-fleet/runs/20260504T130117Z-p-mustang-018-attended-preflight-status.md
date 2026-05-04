# 20260504T130117Z P-MUSTANG 018 Attended Preflight Status

Lane: `P-MUSTANG`
Status: blocked; no phone run
Attention: no-device status hygiene

## Result

The P-MUSTANG status checker now emits a focused attended-execute preflight for
018. It requires all of these to be true before the status can become
`READY_FOR_018_ATTENDED_EXECUTE`:

- 018 artifact gates pass.
- Board operator status is present and not unavailable/asleep/no-attended-runs.
- Board claims for `operator`, `powered-hub-keyboard`,
  `build-machine-adb-server`, `build-machine-fastboot`,
  `build-machine-usb-p-mustang`, and `pixel-destructive-write` all name
  `P-MUSTANG` and have parseable non-expired expiries.
- Filesystem locks for `build-machine-adb-server`,
  `build-machine-fastboot`, `build-machine-usb-p-mustang`, and
  `pixel-destructive-write` all name `P-MUSTANG`.

The Mac-side attended launcher also now carries remote board-expiry and lock
owner-file fields into local wrapper summaries so Mac-local status can evaluate
the same preflight from the current remote 018 dry-run.

Current no-device local status, still blocked as expected:

```text
mustang_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
mustang_018_gate_gap_count=0
mustang_018_board_operator_status=unavailable-asleep-no-attended-runs
mustang_018_board_operator_lane=-
mustang_018_board_operator_expires=-
mustang_018_lock_build-machine-adb-server_owner_file=/home/ccheever/.expose/d6-fleet/locks/build-machine-adb-server/owner
mustang_018_attended_preflight_status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING
mustang_018_attended_preflight_gap_count=17
```

Representative gap list:

```text
operator_unavailable
board_operator_lane_-
board_operator_expires_missing
board_powered-hub-keyboard_lane_-
board_powered-hub-keyboard_expires_missing
board_build-machine-adb-server_lane_-
board_build-machine-adb-server_expires_missing
board_build-machine-fastboot_lane_-
board_build-machine-fastboot_expires_missing
board_build-machine-usb-p-mustang_lane_-
board_build-machine-usb-p-mustang_expires_missing
board_pixel-destructive-write_lane_-
board_pixel-destructive-write_expires_missing
lock_build-machine-adb-server_lane_missing
lock_build-machine-fastboot_lane_missing
lock_build-machine-usb-p-mustang_lane_missing
lock_pixel-destructive-write_lane_missing
```

## Verification

```text
bash -n scripts/check-p-mustang-lane-status.sh scripts/watch-p-mustang-build-machine-status.sh scripts/watch-p-mustang-lane-status.sh scripts/run-p-mustang-module-bind-audit-018-attended-local.sh
git diff --check -- scripts/check-p-mustang-lane-status.sh scripts/watch-p-mustang-build-machine-status.sh scripts/watch-p-mustang-lane-status.sh scripts/run-p-mustang-module-bind-audit-018-attended-local.sh
./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh
./scripts/check-p-mustang-lane-status.sh
```

## Next

No Porcelain phone command was run. After this lands on build-machine, the
build-machine watcher should surface `mustang_018_attended_preflight_*` fields
alongside the existing 018 gate and D6 audit fields.
