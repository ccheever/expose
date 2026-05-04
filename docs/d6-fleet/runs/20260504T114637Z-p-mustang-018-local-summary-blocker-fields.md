# 20260504T114637Z P-MUSTANG 018 Local Summary Blocker Fields

Lane: `P-MUSTANG`
Attention: unattended / no-device local launcher dry-run
Phone commands: none
`adb`/`fastboot`: none
`say`: none

## Change

The Mac-side attended launcher now copies the remote P-MUSTANG 018 summary's
board, lock, result, and artifact gate fields into the local summary after a
remote dry-run, remote early exit, or locally blocked execute preflight. This
gives the operator one local artifact with the actual execution blockers instead
of requiring a separate SSH summary lookup before the attended run.

The copied fields include:

```text
remote_result
remote_gate_gap_count
remote_board_operator_status
remote_board_operator_lane
remote_board_powered-hub-keyboard_lane
remote_board_build-machine-adb-server_lane
remote_board_build-machine-fastboot_lane
remote_board_build-machine-usb-p-mustang_lane
remote_board_pixel-destructive-write_lane
remote_lock_build-machine-adb-server_lane
remote_lock_build-machine-fastboot_lane
remote_lock_build-machine-usb-p-mustang_lane
remote_lock_pixel-destructive-write_lane
remote_p_mustang_stock_oracle_status
remote_probe_init_boot_status
remote_probe_boot_status
remote_stock_init_boot_status
remote_artifact_sha256s_status
```

## Verification

Fast-forwarded the build-machine P-MUSTANG checkout to current `main`:

```sh
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && git pull --ff-only'
```

Then ran the local launcher in dry-run mode:

```sh
./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh
```

Observed local summary:

```text
local_run_dir=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-attended-local/20260504T114637Z
wrapper_summary=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T114638Z/summary.txt
remote_exit_code=0
remote_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
remote_gate_gap_count=0
remote_board_operator_status=unavailable-asleep-no-attended-runs
remote_board_operator_lane=-
remote_board_powered-hub-keyboard_lane=-
remote_board_build-machine-adb-server_lane=-
remote_board_build-machine-fastboot_lane=-
remote_board_build-machine-usb-p-mustang_lane=-
remote_board_pixel-destructive-write_lane=-
remote_lock_build-machine-adb-server_lane=missing
remote_lock_build-machine-fastboot_lane=missing
remote_lock_build-machine-usb-p-mustang_lane=missing
remote_lock_pixel-destructive-write_lane=missing
remote_p_mustang_stock_oracle_status=pass
remote_probe_init_boot_status=pass
remote_probe_boot_status=pass
remote_stock_init_boot_status=pass
remote_artifact_sha256s_status=pass
result=DRY_RUN_COMPLETE
```

Also rechecked execute preflight while the operator is unavailable:

```sh
./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh --execute --hook-timeout 1
```

Observed:

```text
local_run_dir=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-attended-local/20260504T114929Z
remote_board_operator_status=unavailable-asleep-no-attended-runs
previous_wrapper_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
previous_wrapper_gate_gap_count=0
previous_wrapper_board_operator_status=unavailable-asleep-no-attended-runs
previous_wrapper_board_operator_lane=-
previous_wrapper_board_powered-hub-keyboard_lane=-
previous_wrapper_board_build-machine-adb-server_lane=-
previous_wrapper_board_build-machine-fastboot_lane=-
previous_wrapper_board_build-machine-usb-p-mustang_lane=-
previous_wrapper_board_pixel-destructive-write_lane=-
previous_wrapper_lock_build-machine-adb-server_lane=missing
previous_wrapper_lock_build-machine-fastboot_lane=missing
previous_wrapper_lock_build-machine-usb-p-mustang_lane=missing
previous_wrapper_lock_pixel-destructive-write_lane=missing
previous_wrapper_p_mustang_stock_oracle_status=pass
previous_wrapper_probe_init_boot_status=pass
previous_wrapper_probe_boot_status=pass
previous_wrapper_stock_init_boot_status=pass
previous_wrapper_artifact_sha256s_status=pass
result=BLOCKED_REMOTE_OPERATOR_UNAVAILABLE
```

No remote execute command was started in that blocked preflight, and no audio
prompt ran.

## Result

Ready. P-MUSTANG 018 remains gated for attended execution, and the current local
launcher dry-run now states the actionable blocker directly: artifact gates pass,
but the operator is unavailable and the P-MUSTANG board/lock claims are absent.
