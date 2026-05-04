# 20260504T003011Z P-MUSTANG Post-017 Stock Read-Only Capture

Lane: `P-MUSTANG`
Attention: unattended
Status: complete
Classification: read-only stock Android evidence / no reboot

## Purpose

Preserve a current Porcelain stock-Android baseline after the 017 split and
after the later P-GREEN MAX77759 build-only progress. This gives future
P-GREEN-to-P-MUSTANG comparison work a clean stock reference without spending a
new Porcelain payload.

No reboot, fastboot command, flash, metadata write, role write, or USB topology
change was performed. The capture used serial-pinned read-only `adb shell`
commands while Porcelain stayed on the build-machine USB cable.

## Coordination

Temporary local locks were created and then removed:

- `build-machine-adb-server`
- `build-machine-usb-p-mustang`

The lock directory was empty after the capture.

## Evidence

- Host: `build-machine`
- Serial: `58160DLCQ001ZL`
- Evidence directory:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/stock-state/20260504T003011Z-p-mustang-post017-stock-readonly`
- Stable symlink:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/stock-state/latest-p-mustang-post017-stock-readonly`
- `SHA256SUMS` sha256:
  `f416b29ff918f88cf91b47a1221c3564edc91ead5176937061f6699ee566198d`

Captured files:

- `README.txt`
- `adb-devices-l.txt`
- `adb-state.txt`
- `cmd-usb.txt`
- `dumpsys-usb.txt`
- `fastboot-devices.txt`
- `getprop.txt`
- `input-inventory.txt`
- `key-props.txt`
- `key-props-labeled.txt`
- `proc-modules-usb.txt`
- `usb-typec-sysfs.txt`

## Key Signals

```text
sys.boot_completed=1
ro.build.fingerprint=google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys
ro.boot.slot_suffix=_b
ro.boot.verifiedbootstate=orange
ro.boot.flash.locked=0
ro.boot.bootloader=deepspace-16.4-14791471
```

The Type-C files still show host/source as available options while current
roles remain device/sink:

```text
data_role=host [device]
power_role=source [sink]
port_type=[dual] source sink
```

`fastboot-devices.txt` is empty, confirming Porcelain stayed in Android rather
than bootloader/fastboot.

## Result

This is a stock baseline only, not D4/D6 progress. It confirms Porcelain is
safe on stock Android and preserves the current stock Type-C/USB/input state
for future comparison if the P-GREEN MAX77759 path produces a phone result that
the board asks P-MUSTANG to replicate.
