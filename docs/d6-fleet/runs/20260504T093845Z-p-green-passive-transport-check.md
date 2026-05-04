# P-GREEN Passive Transport Check

Time: 2026-05-04T09:38:45Z
Lane: P-GREEN
Attention: passive build-machine transport check
Classification: serial-pinned inventory only; no reboot, fastboot state change, flash, or write

## Purpose

Confirm whether Green is currently ready for the later 018 module/bind audit
preflight, without consuming the operator or powered hub while N-CLEAR owns
those resources.

## Evidence

Build-machine summary:
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-passive-transport-checks/20260504T093845Z/summary.txt`

Key lines:

```text
adb_state=device
adb_prop_ro.product.device=mustang
adb_prop_ro.product.model=Pixel 10 Pro XL
adb_prop_ro.build.fingerprint=google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys
adb_prop_sys.boot_completed=1
adb_prop_ro.boot.slot_suffix=_b
adb_prop_ro.boot.verifiedbootstate=orange
adb_prop_ro.boot.flash.locked=0
fastboot_state_corrected=missing
usb_sysfs_path=/sys/bus/usb/devices/4-1
usb_idVendor=18d1
usb_idProduct=4ee7
usb_product=Pixel 10 Pro XL
usb_serial=63180DLCQ000AN
usb_speed=5000
usb_authorized=1
result=PASSIVE_TRANSPORT_CHECK_DONE
correction_result=PASSIVE_FASTBOOT_CHECK_DONE
```

The first fastboot parser in the shell snippet had a quoting error under
`set -u`; a corrected fastboot readback was appended to the same summary and
shows Green is not currently in fastboot.

## Interpretation

Green is presently reachable as stock Android ADB `device` on the build-machine
direct cable, serial `63180DLCQ000AN`, product `mustang`, slot `_b`, with stock
CP1A.260405.005 boot completed. The later 018 runner should be able to start
from its required stock-Android ADB preflight once the operator, powered hub,
build-machine, and `pixel-destructive-write` claims and locks align.

No phone state was changed by this check.
