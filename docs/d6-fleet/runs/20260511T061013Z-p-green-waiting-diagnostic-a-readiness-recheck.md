# P-GREEN Waiting Diagnostic A Readiness Recheck

Time: 2026-05-11T06:10:13Z
Lane: P-GREEN
Mode: read-only readiness recheck while waiting for operator topology
confirmation; no capture, phone command, flash, reboot, or cable move.

## Summary

Ran `scripts/check-p-green-cynthion-readiness.sh` again after asking the
operator to set the Diagnostic A pre-capture topology. The software preflight
remains ready, but the required physical topology is still awaiting operator
confirmation.

## Current State

```text
p_green_adb_state=device
p_green_adb_usb_path=4-2
p_green_direct_usb_sysfs_present=yes
p_green_direct_usb_move_identity=usb:4-2 sysfs=/sys/bus/usb/devices/4-2 id=18d1:4ee7 manufacturer=Google product=Pixel 10 Pro XL serial=63180DLCQ000AN speed=5000
p_green_fastboot_present=no
p_green_cynthion_present=yes
p_green_cynthion_line=mode=analyzer vendor=1d50 product_id=615b bus=3 address=24 serial=293784df30c460de product=-
local_cynthion_lock_present=no
latest_d6_audit_result=FAIL_D6_INCOMPLETE
latest_d6_gap_count=25
diagnostic_a_preflight_ready=yes
diagnostic_b_preflight_ready=yes
lane_status=READY_FOR_OPERATOR_CONFIRMED_P_GREEN_CYNTHION_DIAGNOSTIC_A
next_action=operator_confirm_run_card_diagnostic_a_cable_state_then_execute_wrapper
```

Status artifact:
`/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-readiness/p-green-cynthion-readiness-20260511T061013Z.txt`

## Next Required Operator Confirmation

Diagnostic A pre-capture topology:

```text
Cynthion CONTROL  -> Linux build-machine
Cynthion TARGET C -> Linux build-machine
Cynthion TARGET A -> empty
P-GREEN           -> direct Linux build-machine USB / ADB
```

After that is true, the guarded command remains:

```sh
./scripts/run-p-green-cynthion-adb-inline-attended.sh \
  --execute \
  --confirm-topology p-green-diagnostic-a-topology-ready \
  --countdown 20 \
  --changed-variable "mimic N-SILVER: build-machine on CONTROL and TARGET C, P-GREEN on TARGET A"
```
