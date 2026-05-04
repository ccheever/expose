# 20260504T133901Z P-MUSTANG Local Launcher Dirty Guard

Lane: `P-MUSTANG`
Status: ready; no phone run
Attention: unattended/no-device launcher hardening

## Result

Hardened `scripts/run-p-mustang-module-bind-audit-018-attended-local.sh` so
`--execute` blocks when the Mac-side launcher file itself has uncommitted
changes, unless `--allow-local-launcher-dirty` is explicitly supplied.

The launcher still records total local git dirt for situational awareness, but
unrelated fleet edits no longer imply the attended launcher is dirty. The guard
is narrower than a whole-worktree local dirty block because this checkout often
contains unrelated board or LLP edits from other lanes.

No `adb`, `fastboot`, flash, boot, reboot, USB probe, board claim, lock, or
`say` command was run.

## Verification

```text
bash -n scripts/run-p-mustang-module-bind-audit-018-attended-local.sh
./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh
wrapper_summary=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T134055Z/summary.txt
remote_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
remote_gate_gap_count=0
remote_probe_boot_policy=neutral_common_gki_no_force_usb_comm
remote_probe_boot_policy_status=pass
result=DRY_RUN_COMPLETE
```

The dry-run path remains no-device: it only runs the remote 018 artifact gate
and writes a local summary.

The dirty-launcher execute guard was also exercised before commit while this
launcher file itself was modified:

```text
./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh --execute --hook-timeout 1
local_launcher_status_count=1
remote_ref_status=match
remote_git_status_count=0
result=BLOCKED_LOCAL_LAUNCHER_DIRTY
```

That stopped locally before any remote runner, phone command, or `say` prompt.

After committing and syncing build-machine to `4767a89`, the clean launcher path
was verified:

```text
./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh
local_git_status_count=6
local_launcher_status_count=0
remote_ref_status=match
remote_git_status_count=0
wrapper_summary=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T134215Z/summary.txt
remote_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
remote_gate_gap_count=0
result=DRY_RUN_COMPLETE

./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh --execute --hook-timeout 1
local_launcher_status_count=0
remote_ref_status=match
remote_git_status_count=0
remote_board_operator_status=unavailable-asleep-no-attended-runs
result=BLOCKED_REMOTE_OPERATOR_UNAVAILABLE
```

The committed execute attempt stopped before starting the remote runner and did
not run a phone command or `say`.
