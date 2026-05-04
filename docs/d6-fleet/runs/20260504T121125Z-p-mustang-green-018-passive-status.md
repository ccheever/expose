# 20260504T121125Z P-MUSTANG Green 018 Passive Status

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain, serial `58160DLCQ001ZL`
Agent: Codex P-MUSTANG

## Purpose

Keep Porcelain's no-device status useful while the operator is asleep by
reading the latest staged P-GREEN module/bind audit 018 dry-run summary as a
passive artifact. This does not run Green's status checker, ADB, fastboot, or a
phone probe, and it does not reopen Porcelain by itself.

## Change

`scripts/check-p-mustang-lane-status.sh` now accepts
`P_GREEN_MODULE_BIND_AUDIT_018_SUMMARY`, defaulting to:

`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-module-bind-audit-018-runs/latest/summary.txt`

When present, the P-MUSTANG status file copies:

- Green 018 result and `gate_gap_count`.
- Green qualification result and image/hash statuses.
- Green 018 board lane fields.
- Green 018 filesystem lock lane fields.

The fields are informational. The current P-MUSTANG gate still respects Green's
reviewed MAX77759 negative result and Porcelain's own operator/claim gates.

## Verification

- `bash -n scripts/check-p-mustang-lane-status.sh`
- `git diff --check -- scripts/check-p-mustang-lane-status.sh`
- Build-machine no-device check after pushing commit `258232c`:

```sh
EXPOSE_BUILD_ROOT=/home/ccheever/expose-build \
  ./scripts/check-p-mustang-lane-status.sh \
  --status-file /tmp/p-mustang-green-018-passive-status.txt
```

Expected exit status remains `3` because Porcelain is not D6 and operator
attendance is unavailable.

Key fields:

```text
check_device=no
board_operator_status=unavailable-asleep-no-attended-runs
green_module_bind_audit_018_summary=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-module-bind-audit-018-runs/20260504T110038Z/summary.txt
green_module_bind_audit_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
green_module_bind_audit_018_gate_gap_count=0
green_module_bind_audit_018_qualification_result=PASS_QUALIFICATION_SMOKE
green_module_bind_audit_018_probe_init_boot_status=pass
green_module_bind_audit_018_probe_boot_status=pass
green_module_bind_audit_018_stock_init_boot_status=pass
green_module_bind_audit_018_artifact_sha256s_status=pass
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
intake_result=BLOCKED_GREEN_MAX77759_REVIEWED_NEGATIVE
green_max77759_review_result=FAIL_MATCHES_BASELINE_SPLIT
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
next_p_mustang_action=wait_for_operator_then_claim_and_run_p_mustang_018
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
```

## Result

Ready. P-MUSTANG now has passive visibility into Green's staged 018 path while
remaining blocked from unattended Porcelain phone work.
