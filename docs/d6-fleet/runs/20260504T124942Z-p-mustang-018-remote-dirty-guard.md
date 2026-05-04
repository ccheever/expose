# 20260504T124942Z P-MUSTANG 018 Remote Dirty Guard

Lane: `P-MUSTANG`
Status: ready; no phone run
Attention: no-device launcher guard verification

## Result

The local attended launcher now blocks `--execute` if the build-machine runner
checkout has uncommitted or untracked files, unless explicitly overridden with
`--allow-remote-dirty`. Dry-run still records the remote dirty count without
blocking.

Negative verification used a temporary build-machine clone with one untracked
file:

```text
remote_repo=/tmp/p-mustang-018-dirty-guard
local_git_head=e951116a7730eaf687c7eba980c85028c7b86918
remote_git_head=e951116a7730eaf687c7eba980c85028c7b86918
remote_git_status_count=1
remote_ref_status=match
allow_remote_dirty=no
result=BLOCKED_REMOTE_DIRTY_CHECKOUT
```

That negative test exited before the remote runner, board claim, lock creation,
ADB, fastboot, `say`, or any Porcelain phone command. The temporary clone was
removed afterward.

The normal remote checkout stayed clean and ready:

```text
/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-attended-local/20260504T124925Z/summary.txt
remote_ref_status=match
remote_git_status_count=0
remote_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
remote_gate_gap_count=0
remote_board_operator_status=unavailable-asleep-no-attended-runs
remote_probe_boot_policy=neutral_common_gki_no_force_usb_comm
remote_probe_boot_policy_status=pass
result=DRY_RUN_COMPLETE
```

## Verification

```text
bash -n scripts/run-p-mustang-module-bind-audit-018-attended-local.sh
git diff --check -- scripts/run-p-mustang-module-bind-audit-018-attended-local.sh
ssh build-machine 'rm -rf /tmp/p-mustang-018-dirty-guard && git clone -q /home/ccheever/projects/expose-p-mustang-main /tmp/p-mustang-018-dirty-guard && touch /tmp/p-mustang-018-dirty-guard/.p-mustang-dirty-guard-test && cd /tmp/p-mustang-018-dirty-guard && git rev-parse --short HEAD && git status --short'
./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh --execute --remote-repo /tmp/p-mustang-018-dirty-guard
ssh build-machine 'rm -rf /tmp/p-mustang-018-dirty-guard'
./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh
```

## Next

No D6 gate changed. The next Porcelain phone action remains the prepared 018
attended run only after operator availability, fresh P-MUSTANG board rows, and
matching filesystem locks.
