# 20260504T124709Z P-MUSTANG 018 Remote Ref Guard

Lane: `P-MUSTANG`
Status: ready; no phone run
Attention: no-device launcher guard verification

## Result

The local attended launcher now records local and remote git state before any
018 action and blocks `--execute` if the build-machine checkout HEAD differs
from the local checkout HEAD:

```text
local_git_head=bc5e5008f87b50b29eecaf275ab1ccadaf56e8f6
remote_git_head=286adec271c1dedb2cbbf8a36be15815ec369395
remote_ref_status=mismatch
result=BLOCKED_REMOTE_REF_MISMATCH
```

That guard ran before the remote runner was started. It appended the previous
remote 018 dry-run status and exited with code `2`; there was no `say`, board
claim, lock creation, ADB, fastboot, cable-dependent check, or Porcelain phone
command.

After syncing `/home/ccheever/projects/expose-p-mustang-main` to `bc5e500`, the
launcher dry-run returned to the expected ready state:

```text
/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-attended-local/20260504T124636Z/summary.txt
remote_ref_status=match
remote_git_status_count=0
remote_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
remote_gate_gap_count=0
remote_board_operator_status=unavailable-asleep-no-attended-runs
remote_probe_boot_policy=neutral_common_gki_no_force_usb_comm
remote_probe_boot_policy_status=pass
remote_probe_boot_force_usb_comm_capable=no
result=DRY_RUN_COMPLETE
```

## Verification

```text
bash -n scripts/run-p-mustang-module-bind-audit-018-attended-local.sh
git diff --check -- scripts/run-p-mustang-module-bind-audit-018-attended-local.sh
./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh
./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh --execute
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && git pull --ff-only && git rev-parse --short HEAD && git status --short'
./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh
```

## Next

This does not move Porcelain closer to D6 evidence by itself; it prevents the
next attended slot from accidentally executing stale source. The next phone
action remains 018 only after the operator is present and P-MUSTANG owns
`operator`, `powered-hub-keyboard`, `build-machine-adb-server`,
`build-machine-fastboot`, `build-machine-usb-p-mustang`, and
`pixel-destructive-write` plus matching filesystem locks.
