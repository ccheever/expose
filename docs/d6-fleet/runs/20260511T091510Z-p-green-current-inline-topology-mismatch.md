# P-GREEN Current Inline Topology Mismatch

Date: 2026-05-11T09:15:10Z
Lane: P-GREEN
Type: read-only topology check
Result: P-GREEN absent from build-machine ADB; Linux sees Dell keyboard on the P-GREEN Cynthion side

## Context

After repeated Diagnostic A runs classified as
`NO_PHYSICAL_TRANSITION_OBSERVED`, the operator reported:

```text
P-GREEN is connected to TARGET A
TARGET C is connected to Linux build-machine
CONTROL is connected to Linux build-machine
```

No capture was started for this check.

## Evidence

Commands:

```sh
ssh build-machine 'adb devices -l; fastboot devices; lsusb'
ssh build-machine 'lsusb -t; ... selected sysfs USB identities ...'
ssh build-machine 'adb -s 63180DLCQ000AN get-state'
```

Key results:

```text
adb devices -l:
00339362A000940 device usb:5-1 product:FroggerPro model:A069P device:FroggerPro

adb -s 63180DLCQ000AN get-state:
error: device '63180DLCQ000AN' not found

P-GREEN Cynthion:
DEV 3-1 1d50:615b
  product=USB Analyzer
  serial=293784df30c460de
  speed=480

Dell keyboard on the same Linux USB bus:
DEV 3-4 413c:2113
  product=Dell KB216 Wired Keyboard
  speed=1.5
```

## Interpretation

The current bench state is not producing the intended Diagnostic A result.
From Linux's point of view, P-GREEN is not visible through the Cynthion, while
the Dell KB216 keyboard is visible on the P-GREEN Cynthion side.

This supports treating the 09:09 guarded Diagnostic A rerun as another
physical/topology mismatch, not as evidence that the P-GREEN Cynthion inline
path failed.

No USB-A-to-USB-A cable is required or recommended. Diagnostic A needs the
phone's USB-C-to-USB-A data cable into Cynthion TARGET A. If that cable is not
available, Diagnostic A should stop and the next practical path is Diagnostic B:
Dell on TARGET A, P-GREEN direct on build-machine before capture, then P-GREEN
moved to TARGET C after `capture_window=START`.
