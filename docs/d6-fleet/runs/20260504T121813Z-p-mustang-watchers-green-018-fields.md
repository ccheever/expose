# 20260504T121813Z P-MUSTANG Watchers Green 018 Fields

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain, serial `58160DLCQ001ZL`
Agent: Codex P-MUSTANG

## Purpose

Make the passive Green module/bind audit 018 fields visible from P-MUSTANG watch
outputs. The status checker already reads Green's 018 dry-run summary without
touching any phone; this change carries those fields into live progress files,
final summaries, and status-change command environments.

## Change

Updated:

- `scripts/watch-p-mustang-lane-status.sh`
- `scripts/watch-p-mustang-build-machine-status.sh`

Both watchers now expose:

- `green_module_bind_audit_018_summary`
- `green_module_bind_audit_018_result`
- `green_module_bind_audit_018_gate_gap_count`
- `green_module_bind_audit_018_qualification_result`
- Green 018 image/hash status fields
- Green 018 board claim lanes
- Green 018 filesystem lock lanes

The optional status-change command environment also receives
`P_MUSTANG_GREEN_MODULE_BIND_AUDIT_018_*` variables for the summary, result,
gate count, qualification result, board lanes, and lock lanes.

## Verification

- `bash -n scripts/watch-p-mustang-lane-status.sh`
- `bash -n scripts/watch-p-mustang-build-machine-status.sh`
- `git diff --check -- scripts/watch-p-mustang-lane-status.sh scripts/watch-p-mustang-build-machine-status.sh`
- Mac SSH watcher, one no-device iteration:

```sh
./scripts/watch-p-mustang-build-machine-status.sh \
  --max-iterations 1 \
  --interval-seconds 0 \
  --status-root /tmp/p-mustang-build-watch-green-018-fields-local
```

- Build-machine watcher, one no-device iteration after syncing commit
  `5953244`:

```sh
EXPOSE_BUILD_ROOT=/home/ccheever/expose-build \
  ./scripts/watch-p-mustang-lane-status.sh \
  --max-iterations 1 \
  --interval-seconds 0 \
  --status-root /tmp/p-mustang-lane-watch-green-018-fields-remote
```

Both watcher checks exited `3` at the expected baseline:

```text
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
next_p_mustang_action=wait_for_operator_then_claim_and_run_p_mustang_018
green_module_bind_audit_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
green_module_bind_audit_018_gate_gap_count=0
green_module_bind_audit_018_qualification_result=PASS_QUALIFICATION_SMOKE
green_module_bind_audit_018_board_operator_lane=-
green_module_bind_audit_018_board_powered-hub-keyboard_lane=-
green_module_bind_audit_018_board_build-machine-adb-server_lane=-
green_module_bind_audit_018_board_build-machine-fastboot_lane=-
green_module_bind_audit_018_board_build-machine-usb-p-green_lane=-
green_module_bind_audit_018_board_pixel-destructive-write_lane=-
green_module_bind_audit_018_lock_build-machine-adb-server_lane=missing
green_module_bind_audit_018_lock_build-machine-fastboot_lane=missing
green_module_bind_audit_018_lock_build-machine-usb-p-green_lane=missing
green_module_bind_audit_018_lock_pixel-destructive-write_lane=missing
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
```

## Result

Ready. Future P-MUSTANG watch output now preserves the Green 018 passive
discriminator state without requiring a raw status-file open and without
running phone commands.
