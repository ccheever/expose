# P-GREEN Diagnostic A User Topology Software Verification

Date: 2026-05-11T08:29:02Z
Lane: P-GREEN
Type: read-only verification
Result: software preflight ready; physical topology still operator-confirmed

## Context

The operator reported that P-GREEN was configured as requested for Diagnostic A.
Diagnostic A requires this pre-capture physical state:

```text
Cynthion CONTROL  -> Linux build-machine
Cynthion TARGET C -> Linux build-machine
Cynthion TARGET A -> empty
P-GREEN           -> direct Linux build-machine USB / ADB
```

This verification intentionally did not start a Cynthion capture and did not
move any phone or Cynthion cable.

## Evidence

Read-only readiness:

```sh
./scripts/check-p-green-cynthion-readiness.sh
```

Status file:

```text
/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-readiness/p-green-cynthion-readiness-20260511T082825Z.txt
```

Key results:

```text
p_green_adb_state=device
p_green_adb_usb_path=4-2
p_green_direct_usb_sysfs_path=/sys/bus/usb/devices/4-2
p_green_direct_usb_product=Pixel 10 Pro XL
p_green_direct_usb_serial=63180DLCQ000AN
p_green_cynthion_present=yes
p_green_cynthion_line=mode=analyzer vendor=1d50 product_id=615b bus=3 address=24 serial=293784df30c460de product=-
local_cynthion_lock_present=no
diagnostic_a_preflight_ready=yes
diagnostic_a_preflight_scope=software_only
diagnostic_a_physical_topology_confirmed=no
diagnostic_a_operator_confirm_required=CONTROL_to_build_machine,TARGET_C_to_build_machine,TARGET_A_empty,P_GREEN_direct_build_machine_ADB
```

Wrapper-level no-capture check:

```sh
./scripts/run-p-green-cynthion-adb-inline-attended.sh \
  --check-ready \
  --countdown 1 \
  --changed-variable "Diagnostic A verification only: no capture"
```

Key results:

```text
execute=no
check_ready=yes
execute_confirm_required=p-green-diagnostic-a-topology-ready
execute_confirmed=no
pre_adb_line=63180DLCQ000AN device usb:4-2 product:mustang model:Pixel_10_Pro_XL device:mustang transport_id:38
pre_usb_path=4-2
pre_usb_move_identity=usb:4-2 sysfs=/sys/bus/usb/devices/4-2 id=18d1:4ee7 manufacturer=Google product=Pixel 10 Pro XL serial=63180DLCQ000AN speed=5000
p_green_cynthion_adb_inline_preflight=pass
p_green_cynthion_adb_inline_ready=yes
```

## Interpretation

Software-visible requirements for Diagnostic A are ready: P-GREEN is direct on
build-machine ADB, the selected P-GREEN Cynthion analyzer is visible in analyzer
mode, fastboot is absent, and no local lock is present.

The remaining step is explicit operator confirmation of the physical-only
topology facts that software cannot prove without starting the diagnostic:
`TARGET C -> Linux build-machine` and `TARGET A -> empty`.

No D6 gate closed. The latest D6 audit remains:

```text
latest_d6_audit_result=FAIL_D6_INCOMPLETE
latest_d6_gap_count=25
```
