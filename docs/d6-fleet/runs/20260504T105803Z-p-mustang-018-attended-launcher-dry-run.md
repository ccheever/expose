# 20260504T105803Z P-MUSTANG 018 Attended Launcher Dry Run

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain / `58160DLCQ001ZL`
Status: unattended prep only; no phone command

## Why Porcelain Is Blocked

Porcelain is blocked on D6 for two separate reasons:

1. Technical: P-MUSTANG 017 reached the useful Pixel split
   (`c450`/desired host, normal orientation, xHCI/root hubs) but still had no
   downstream hub, HID/input, or positive `usb_comm=true`. P-GREEN's reviewed
   MAX77759 force-path reproduced the same split, so another Porcelain
   role-ladder or MAX77759-repeat run is not useful.
2. Operational: the next Porcelain diagnostic, module/bind audit 018, needs an
   attended powered-hub move and recovery readiness. The operator is now away,
   so no cable move, screen observation, keyboard check, or button recovery is
   available.

## Useful Work Done

- Fast-forwarded the build-machine P-MUSTANG checkout from `44386b3` to current
  `main` at `d70f9a3`.
- Added `scripts/run-p-mustang-module-bind-audit-018-attended-local.sh`, a
  Porcelain-specific local launcher. Dry-run mode only repeats the remote
  artifact gate. `--execute` still relies on the existing remote board/lock
  gates before any phone command, then uses the P-MUSTANG post-`fastboot boot`
  hook to speak exactly two operator prompts: powered-hub move and return to
  build-machine cable.
- Moved `run_label`, `run_summary`, and `run_log` summary fields earlier in
  `scripts/run-p-mustang-module-bind-audit-018.sh` so an executing wrapper can
  discover the inner evidence paths while the run is still active.

## Verification

- `bash -n scripts/run-p-mustang-module-bind-audit-018.sh
  scripts/run-p-mustang-module-bind-audit-018-attended-local.sh` passed.
- Local dry-run summary:
  `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-attended-local/20260504T105803Z/summary.txt`
- Remote dry-run summary:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T105804Z/summary.txt`
- Remote result: `DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE`
- Remote gate gap count: `0`

No `say` command was run, no board claims were changed, no filesystem locks
were created, and no Porcelain phone command was run.
