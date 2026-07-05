# 20260510T132440Z N-SILVER Low-Level USB Inventory

Lane: `N-SILVER`
Attention: unattended / read-only build-machine USB inventory
Status: No low-level Silver USB device found

## Context

ADB and fastboot checks were repeatedly absent for N-SILVER serial
`00339362A000940`. I captured a read-only build-machine USB inventory to check
whether Silver was present below ADB/fastboot as another USB identity.

## Captured Files

Inventory directory:

```text
/home/ccheever/expose-build/firmware/nothing-4a-pro/n-silver-usb-lowlevel-inventory/20260510T132440Z
```

Files captured:

```text
host.txt
lsusb.txt
lsusb-tree.txt
usb-devices.txt
dmesg-tail.txt
relevant-grep.txt
```

`dmesg -T` was not readable by the build-machine user:

```text
dmesg: read kernel buffer failed: Operation not permitted
```

## Observed USB Devices

Relevant `/sys/bus/usb/devices` inventory:

```text
1-1 bus=1 dev=2 vid=2541 pid=fa03 serial=201801010001 manufacturer=Generic product=Realtek USB2.0 Finger Print Bridge
3-1 bus=3 dev=22 vid=1d50 pid=615b serial=293784df30c460de manufacturer=Cynthion Project product=USB Analyzer
3-4 bus=3 dev=4 vid=1d6b pid=0104 serial= manufacturer=JetKVM product=USB Emulation Device
3-5 bus=3 dev=3 vid=2c7c pid=7009 serial=000000000 manufacturer=MediaTek Inc. product=Wireless_Device
4-2 bus=4 dev=77 vid=18d1 pid=4ee7 serial=63180DLCQ000AN manufacturer=Google product=Pixel 10 Pro XL
5-1 bus=5 dev=91 vid=18d1 pid=4ee7 serial=58160DLCQ001ZL manufacturer=Google product=Pixel 10 Pro XL
7-1 bus=7 dev=17 vid=1d50 pid=615b serial=2a3a4adf30c460de manufacturer=Cynthion Project product=USB Analyzer
```

ADB agreed that the two Google devices were Pixels:

```text
58160DLCQ001ZL device usb:5-1 product:mustang model:Pixel_10_Pro_XL device:mustang
63180DLCQ000AN device usb:4-2 product:mustang model:Pixel_10_Pro_XL device:mustang
```

No `00339362A000940`, Nothing/FroggerPro, Qualcomm recovery (`05c6`/QUSB), or
additional Android/fastboot identity was present in the captured USB inventory.

## Interpretation

The N-SILVER blocker is below ADB/fastboot, not just an ADB authorization or
mode issue visible to Linux USB. Build-machine currently sees no low-level
Silver USB identity at all. The next useful action remains physical cable-check
or recovery until the serial or an identifiable recovery-mode USB device appears.
