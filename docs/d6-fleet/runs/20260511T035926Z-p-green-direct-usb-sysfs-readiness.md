# 20260511T035926Z P-GREEN Direct USB Sysfs Readiness

Lane: `P-GREEN`
Status: readiness checker now records the direct USB device identity

## Purpose

The two earlier P-GREEN inline diagnostic attempts missed the physical move:
P-GREEN stayed visible on direct build-machine ADB path `usb:4-2` throughout
capture. To reduce the chance of repeating that mistake, the readiness checker
now records the build-machine sysfs identity for the direct P-GREEN USB device.

## Change

Updated:

```text
scripts/check-p-green-cynthion-readiness.sh
scripts/run-p-green-cynthion-adb-inline-attended.sh
scripts/run-p-green-stock-android-cynthion-keyboard-attach-attended.sh
```

The checker now reads `/sys/bus/usb/devices/<adb-usb-path>` on the build
machine for the serial-pinned P-GREEN ADB transport and emits:

```text
p_green_direct_usb_sysfs_present
p_green_direct_usb_sysfs_path
p_green_direct_usb_busnum
p_green_direct_usb_devnum
p_green_direct_usb_devpath
p_green_direct_usb_id
p_green_direct_usb_manufacturer
p_green_direct_usb_product
p_green_direct_usb_serial
p_green_direct_usb_speed
p_green_direct_usb_authorized
p_green_direct_usb_move_identity
```

The check remains read-only: it does not start a capture, run `adb shell`,
reboot, flash, fastboot boot, or change Cynthion bitstreams.

The two attended wrappers now also print `pre_usb_move_identity` during
preflight and in the operator prompt so the cable identity is visible at the
moment of an attended move.

## Verification

Syntax:

```sh
bash -n scripts/check-p-green-cynthion-readiness.sh
```

Readiness run:

```text
status_file=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-readiness/p-green-cynthion-readiness-20260511T035926Z.txt
p_green_adb_state=device
p_green_adb_usb_path=4-2
p_green_direct_usb_sysfs_present=yes
p_green_direct_usb_sysfs_path=/sys/bus/usb/devices/4-2
p_green_direct_usb_busnum=4
p_green_direct_usb_devnum=78
p_green_direct_usb_devpath=2
p_green_direct_usb_id=18d1:4ee7
p_green_direct_usb_manufacturer=Google
p_green_direct_usb_product=Pixel 10 Pro XL
p_green_direct_usb_serial=63180DLCQ000AN
p_green_direct_usb_speed=5000
p_green_direct_usb_authorized=1
p_green_direct_usb_move_identity=usb:4-2 sysfs=/sys/bus/usb/devices/4-2 id=18d1:4ee7 manufacturer=Google product=Pixel 10 Pro XL serial=63180DLCQ000AN speed=5000
p_green_cynthion_present=yes
local_cynthion_lock_present=no
latest_d6_audit_result=FAIL_D6_INCOMPLETE
latest_d6_gap_count=26
diagnostic_a_preflight_ready=yes
```

Wrapper readiness checks:

```text
20260511T040214Z-p-green-cynthion-adb-inline-device-mode
pre_usb_move_identity=usb:4-2 sysfs=/sys/bus/usb/devices/4-2 id=18d1:4ee7 manufacturer=Google product=Pixel 10 Pro XL serial=63180DLCQ000AN speed=5000
p_green_cynthion_adb_inline_ready=yes

20260511T040229Z-p-green-stock-android-phone-side-dell-keyboard-attach
pre_usb_move_identity=usb:4-2 sysfs=/sys/bus/usb/devices/4-2 id=18d1:4ee7 manufacturer=Google product=Pixel 10 Pro XL serial=63180DLCQ000AN speed=5000
p_green_stock_android_cynthion_attach_ready=yes
```

Follow-up readiness run after adding machine-readable operator move fields:

```text
status_file=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-readiness/p-green-cynthion-readiness-20260511T042127Z.txt
diagnostic_a_operator_move_from=usb:4-2 sysfs=/sys/bus/usb/devices/4-2 id=18d1:4ee7 manufacturer=Google product=Pixel 10 Pro XL serial=63180DLCQ000AN speed=5000
diagnostic_a_operator_move_to=Cynthion_TARGET_A
diagnostic_a_success_signal=P-GREEN disappears from pre-capture direct USB identity and diagnostic_result=PASS_INLINE_ADB_THROUGH_CYNTHION
diagnostic_a_invalid_signal=diagnostic_result=NO_PHYSICAL_TRANSITION_OBSERVED or poll keeps showing the pre-capture direct USB identity
diagnostic_b_operator_move_from=usb:4-2 sysfs=/sys/bus/usb/devices/4-2 id=18d1:4ee7 manufacturer=Google product=Pixel 10 Pro XL serial=63180DLCQ000AN speed=5000
diagnostic_b_operator_move_to=Cynthion_TARGET_C
diagnostic_b_success_signal=phone_host_result=PHONE_HOST_BUS_TRAFFIC_CAPTURED or any attach/reset/descriptor/configuration/interrupt-polling milestone
diagnostic_b_zero_packet_signal=phone_host_result=ZERO_PACKET_AFTER_PHONE_MOVE
diagnostic_b_invalid_signal=phone_host_result=NO_PHYSICAL_TRANSITION_OBSERVED or poll keeps showing the pre-capture direct USB identity
```

## D6 Consequence

No D6 gate closed. This is operator-error reduction for the next attended
Cynthion move. The cable to move is the data connection that the build machine
currently sees as:

```text
usb:4-2 / /sys/bus/usb/devices/4-2 / Google Pixel 10 Pro XL / 63180DLCQ000AN
```
