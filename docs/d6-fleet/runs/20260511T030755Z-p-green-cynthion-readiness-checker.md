# 20260511T030755Z P-GREEN Cynthion Readiness Checker

Lane: `P-GREEN`
Status: Diagnostic A preflight ready; waiting for operator cable confirmation

## Purpose

Add and run a read-only checker for the current P-GREEN Cynthion handoff. The
checker does not start analyzer capture, move bitstreams, run `adb shell`,
reboot, flash, or run `fastboot`. It records whether the host-side preconditions
for the N-SILVER-style Diagnostic A are currently true.

## Tool

```text
scripts/check-p-green-cynthion-readiness.sh
```

## Result

Status file:

```text
/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-readiness/p-green-cynthion-readiness-20260511T030755Z.txt
```

Key fields:

```text
p_green_adb_state=device
p_green_adb_usb_path=4-2
p_green_fastboot_present=no
p_green_cynthion_present=yes
p_green_cynthion_line=mode=analyzer vendor=1d50 product_id=615b bus=3 address=24 serial=293784df30c460de product=-
local_cynthion_lock_present=no
latest_d6_audit_result=FAIL_D6_INCOMPLETE
latest_d6_pass_count=5
latest_d6_gap_count=26
diagnostic_a_preflight_ready=yes
diagnostic_a_preflight_missing=none
lane_status=READY_FOR_OPERATOR_CONFIRMED_P_GREEN_CYNTHION_DIAGNOSTIC_A
next_action=operator_confirm_run_card_diagnostic_a_cable_state_then_execute_wrapper
```

## Operator Confirmation Still Required

The checker cannot prove the bench cable state for Cynthion TARGET C or TARGET
A. Before Diagnostic A executes, the operator still needs to confirm:

```text
Cynthion CONTROL  -> Linux build-machine
Cynthion TARGET C -> Linux build-machine
Cynthion TARGET A -> empty
P-GREEN           -> direct Linux build-machine USB / ADB
```

Then run:

```sh
./scripts/run-p-green-cynthion-adb-inline-attended.sh \
  --execute \
  --changed-variable "mimic N-SILVER: build-machine on CONTROL and TARGET C, P-GREEN on TARGET A"
```

## D6 Consequence

No D6 gate closed. The latest audit remains `FAIL_D6_INCOMPLETE` with
`gap_count=26`.
