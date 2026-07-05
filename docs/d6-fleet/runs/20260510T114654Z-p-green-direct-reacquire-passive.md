# 20260510T114654Z P-GREEN Direct Reacquire Passive

Lane: `P-GREEN`
Attention: operator cable move / passive transport check
Status: P-GREEN direct ADB transport reacquired; no phone image run

## Summary

The operator disconnected P-GREEN from the Cynthion/pass-through path and
connected it directly to the Linux build machine phone USB path. P-LAVENDER was
unplugged from the build-machine phone path during this change. The P-GREEN
Cynthion control/analyzer cable remained connected.

At `2026-05-10T11:46:41Z`, build-machine ADB found P-GREEN:

```text
63180DLCQ000AN         device usb:4-2 product:mustang model:Pixel_10_Pro_XL device:mustang transport_id:37
```

No `fastboot devices` rows were present.

## Passive Capture

A serial-pinned passive capture was written on the build machine:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/stock-state/20260510T114654Z-p-green-direct-reacquire-passive/summary.txt
```

Key values:

```text
serial=63180DLCQ000AN
ro.product.device=mustang
ro.product.model=Pixel 10 Pro XL
ro.build.fingerprint=google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys
ro.boot.slot_suffix=_b
ro.boot.verifiedbootstate=orange
ro.boot.flash.locked=0
sys.boot_completed=1
init.svc.adbd=running
```

The Cynthion control side remained visible in analyzer mode:

```text
P-GREEN  analyzer flash_uid=293784df30c460de
N-SILVER analyzer flash_uid=2a3a4adf30c460de
```

## Interpretation

The earlier 2026-05-10 P-GREEN blocker has moved from phone transport absent
to Cynthion-topology validation. Green is stock Android and serial-pinned on
ADB again. No `fastboot boot`, flash, reboot, Packetry capture, Facedancer
emulation, keyboard input, or D6 image run occurred in this step.

Per LLP 0129, do not interpret a phone-side Cynthion result until the P-GREEN
Cynthion has a known-good analyzer and/or Facedancer baseline against a normal
computer and keyboard.
