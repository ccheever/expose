# 20260511T042123Z N-SILVER Pass-Through Status After User Report

Lane: `N-SILVER`
Status: read-only confirmation of current pass-through state; no capture run

## Context

The operator reported the current cable state as:

```text
CONTROL  -> linux build machine
TARGET A -> N-SILVER
TARGET C -> linux build machine
```

This is the ADB/device-mode pass-through topology. It keeps N-SILVER visible to
the build machine as an Android USB device through the Cynthion path; it is not
the known-host keyboard baseline topology.

## Read-Only Check

At `2026-05-11T04:21:23Z`, build-machine read-only checks showed:

```text
00339362A000940 device usb:7-1 product:FroggerPro model:A069P device:FroggerPro transport_id:40
63180DLCQ000AN device usb:4-2 product:mustang model:Pixel_10_Pro_XL device:mustang transport_id:38
```

`fastboot devices` returned no devices.

Cynthion inventory:

```text
mode=analyzer vendor=1d50 product_id=615b bus=3 address=24 serial=293784df30c460de product=-
mode=analyzer vendor=1d50 product_id=615b bus=5 address=94 serial=2a3a4adf30c460de product=-
```

No N-SILVER watcher/status processes were active.

## D6 Consequence

This confirms transport stability only. It does not prove phone-host keyboard
attach, HID key reports, Expose PID 1, display text, keyboard shell input,
rootfs persistence, or any other D6 completion gate.

The next D6-relevant N-SILVER Cynthion step is still the same-analyzer
known-host baseline in this topology:

```text
N-SILVER phone     -> direct Linux build-machine USB / ADB
Cynthion CONTROL  -> Linux build-machine
Cynthion TARGET C -> this Mac
Cynthion TARGET A -> known keyboard
```
