# 20260504T151209Z P-MUSTANG Claim Plan Operator Status Meaning

Lane: `P-MUSTANG`
Attention: unattended / no-device claim-plan hardening
Phone commands: none
`adb`/`fastboot`: none
`say`: none

## Change

`scripts/print-p-mustang-018-claim-plan.sh` now distinguishes the operator
status line that should be written for a future attended window from the
current board state.

The dry-run output now includes:

```text
desired_board_header_operator_status_line=Operator status: available-attended-window
board_header_operator_status_line_meaning=desired_for_attended_window_not_current_state
board_header_operator_status_line=Operator status: available-attended-window
```

The legacy `board_header_operator_status_line` key remains for compatibility,
but the meaning key prevents treating the claim-plan dry run as current
authorization while the real board says the operator is asleep/unavailable.

## Verification

Host-only checks:

```text
bash -n scripts/print-p-mustang-018-claim-plan.sh scripts/test-p-mustang-018-claim-plan.sh
git diff --check -- scripts/print-p-mustang-018-claim-plan.sh scripts/test-p-mustang-018-claim-plan.sh
./scripts/test-p-mustang-018-claim-plan.sh
PASS p-mustang-018-claim-plan
```

Live dry-run sample:

```text
./scripts/print-p-mustang-018-claim-plan.sh
plan_result=DRY_RUN_PRINT_ONLY
phone_run_authorized=no
mutates_board=no
mutates_locks=no
touches_phone=no
desired_board_header_operator_status_line=Operator status: available-attended-window
board_header_operator_status_line_meaning=desired_for_attended_window_not_current_state
```

## Result

No phone run is authorized. The P-MUSTANG wake-up claim plan is clearer for the
operator-return path.
