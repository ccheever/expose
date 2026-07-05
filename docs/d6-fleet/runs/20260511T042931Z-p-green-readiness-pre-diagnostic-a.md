# 20260511T042931Z P-GREEN Readiness Before Diagnostic A

Lane: `P-GREEN`
Status: read-only readiness confirmed; no capture run

## Purpose

Refresh the P-GREEN Cynthion readiness state after generating the operator
handoff packets, before asking for another attended cable move.

## Command

```sh
./scripts/check-p-green-cynthion-readiness.sh
```

## Result

```text
status_file=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-readiness/p-green-cynthion-readiness-20260511T042931Z.txt
p_green_adb_state=device
p_green_adb_usb_path=4-2
p_green_direct_usb_move_identity=usb:4-2 sysfs=/sys/bus/usb/devices/4-2 id=18d1:4ee7 manufacturer=Google product=Pixel 10 Pro XL serial=63180DLCQ000AN speed=5000
p_green_fastboot_present=no
p_green_cynthion_present=yes
p_green_cynthion_line=mode=analyzer vendor=1d50 product_id=615b bus=3 address=24 serial=293784df30c460de product=-
local_cynthion_lock_present=no
latest_d6_audit_result=FAIL_D6_INCOMPLETE
latest_d6_pass_count=5
latest_d6_gap_count=26
diagnostic_a_preflight_ready=yes
diagnostic_a_operator_move_to=Cynthion_TARGET_A
diagnostic_b_operator_move_to=Cynthion_TARGET_C
lane_status=READY_FOR_OPERATOR_CONFIRMED_P_GREEN_CYNTHION_DIAGNOSTIC_A
```

## Consequence

The next useful P-GREEN Cynthion step is attended. Diagnostic A can be run to
prove or disprove the N-SILVER-style Android device-mode inline path, but it is
not D6 keyboard proof. Diagnostic B remains the D6-relevant phone-host keyboard
attach path.
