# 20260504T112841Z P-MUSTANG 018 Local Launcher Unavailable Preflight

Lane: `P-MUSTANG`
Attention: unattended / local wrapper guard only
Phone commands: none
`adb`/`fastboot`: none
`say`: none

## Change

Hardened `scripts/run-p-mustang-module-bind-audit-018-attended-local.sh` so
`--execute` reads the remote build-machine board before it starts the remote
runner. If `Operator status` is missing or says unavailable/asleep/no-attended
runs, the local launcher exits before creating a remote execute session.

The launcher also preserves the remote runner's `result` when a remote execute
exits before the post-`fastboot boot` hook sentinel, so board/lock/operator
blocks are no longer reported only as a missing sentinel.

## Execute-Mode Guard Test

With the real build-machine board still set to:

```text
Operator status: unavailable-asleep-no-attended-runs
```

I ran:

```sh
./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh --execute --hook-timeout 1
```

Observed local summary:

```text
/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-attended-local/20260504T112814Z/summary.txt
remote_board_operator_status=unavailable-asleep-no-attended-runs
result=BLOCKED_REMOTE_OPERATOR_UNAVAILABLE
```

The remote wrapper `latest` summary stayed unchanged:

```text
remote_latest_before=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T112606Z/summary.txt
remote_latest_after=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T112606Z/summary.txt
```

The local summary had no `remote_execute_command`, no `remote_ssh_pid`, and no
`say_text`, proving the launcher stopped before remote execute setup and before
any audio prompt.

## Dry-Run Verification

Dry-run mode still refreshes the artifact gate:

```text
local_summary=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-attended-local/20260504T112830Z/summary.txt
remote_summary=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T112831Z/summary.txt
local_result=DRY_RUN_COMPLETE
remote_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
gate_gap_count=0
board_operator_status=unavailable-asleep-no-attended-runs
```

## Effect

While the operator is asleep, the Mac-side command now fails immediately and
clearly:

```text
result=BLOCKED_REMOTE_OPERATOR_UNAVAILABLE
```

The next real Porcelain phone action remains unchanged: only run 018 after the
operator returns and P-MUSTANG has fresh board and filesystem claims.
