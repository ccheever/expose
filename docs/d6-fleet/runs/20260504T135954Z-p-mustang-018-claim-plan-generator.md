# 20260504T135954Z P-MUSTANG 018 Claim-Plan Generator

Lane: `P-MUSTANG`
Status: ready; no phone run
Attention: unattended/no-device wake-up preparation

## Result

Added `scripts/print-p-mustang-018-claim-plan.sh`, a dry-run-only helper that
prints the exact board row replacements and build-machine lock owner files
needed before the attended Porcelain 018 run. It also prints the required
operator status, preflight command, preflight-ready field, and attended execute
command.

The script reports:

```text
plan_result=DRY_RUN_PRINT_ONLY
phone_run_authorized=no
mutates_board=no
mutates_locks=no
touches_phone=no
required_board_resources=operator,powered-hub-keyboard,build-machine-adb-server,build-machine-fastboot,build-machine-usb-p-mustang,pixel-destructive-write
required_lock_resources=build-machine-adb-server,build-machine-fastboot,build-machine-usb-p-mustang,pixel-destructive-write
preflight_ready_check=mustang_018_attended_preflight_status=READY_FOR_018_ATTENDED_EXECUTE
execute_command=./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh --execute
```

This closes a wake-up friction point only. It does not approve execution; the
operator must be present, board rows must be current, filesystem locks must be
created on `build-machine`, and the no-device preflight must report
`READY_FOR_018_ATTENDED_EXECUTE` before the existing attended launcher can run.

No `adb`, `fastboot`, flash, boot, reboot, USB probe, board claim, lock, or
`say` command was run.

## Verification

```text
bash -n scripts/print-p-mustang-018-claim-plan.sh scripts/test-p-mustang-018-claim-plan.sh
./scripts/test-p-mustang-018-claim-plan.sh
PASS p-mustang-018-claim-plan

./scripts/print-p-mustang-018-claim-plan.sh --since 2026-05-04T14:00:00Z --minutes 45
plan_result=DRY_RUN_PRINT_ONLY
phone_run_authorized=no
expires_utc=2026-05-04T14:45:00Z
```
