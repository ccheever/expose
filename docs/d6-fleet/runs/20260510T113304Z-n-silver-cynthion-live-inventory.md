# 20260510T113304Z N-SILVER Cynthion Live Inventory

Lane: `N-SILVER`
Attention: host-only / read-only
Status: Cynthion present; Silver phone transport absent

## Context

The current objective is to use Cynthion to move `N-SILVER` toward D6 while
recording findings. This note records the first live check after the
build-machine Cynthion setup and lane mapping were established in
`docs/d6-fleet/runs/20260510T110222Z-build-machine-cynthion-inventory.md`.

No phone boot, reboot, flash, `fastboot boot`, display probe, role write,
Packetry capture, or destructive rootfs action was run.

## Live Host State

Host:

```text
hostname=ccheever-minisforum-AI-Series
```

Build-machine Android / fastboot visibility:

```text
List of devices attached
58160DLCQ001ZL         device usb:5-1 product:mustang model:Pixel_10_Pro_XL device:mustang transport_id:10
5B281JEA315841         device usb:4-2 product:stallion model:Pixel_10a device:stallion transport_id:33
```

`N-SILVER` serial `00339362A000940` was absent from both ADB and fastboot.
A serial-pinned ADB check returned:

```text
error: device '00339362A000940' not found
```

A serial-pinned fastboot `getvar product` was started only as a presence check,
then stopped after it waited for serial `00339362A000940`.

## Cynthion State

Both mapped Cynthions are still attached and running the analyzer bitstream:

```text
/sys/bus/usb/devices/3-1 vendor=1d50 product_id=615b product=USB Analyzer serial=293784df30c460de bus=3 dev=8 speed=480
/sys/bus/usb/devices/7-1 vendor=1d50 product_id=615b product=USB Analyzer serial=2a3a4adf30c460de bus=7 dev=15 speed=480
```

The current lane mapping remains:

```text
P-GREEN  = hardware_serial=X2ENFJ2MGJJVCIBAEA3FUGQN74 flash_uid=293784df30c460de
N-SILVER = hardware_serial=ZQOKKKKMGJJVCIBAEA3FSOQN74 flash_uid=2a3a4adf30c460de
```

`cynthion info --force-offline` succeeded and reported both Cynthion r1.4
devices with firmware `v1.0.3`, USB API `1.1`, and analyzer bitstreams.

Packetry v0.5.0 remains launched in the build-machine GNOME session:

```text
/tmp/.mount_packet*/AppRun.wrapped
~/expose-build/tools/packetry/packetry-x86_64.AppImage
```

The active Packetry process holds `/dev/bus/usb/003/010`, which currently maps
to the P-GREEN analyzer `293784df30c460de`. No process was found holding the
N-SILVER analyzer `2a3a4adf30c460de`.

Running `packetry --help` over SSH failed at GTK initialization, so no headless
Packetry control path is proven.

## Interpretation

This does not advance `N-SILVER` toward a D6 phone run. It establishes that the
`N-SILVER` Cynthion CONTROL side is reachable, but the phone-side transport is
not currently visible on the build machine.

The useful next physical step is to cable-check or recover Silver until serial
`00339362A000940` is visible again, then run a serial-pinned passive inventory.
The useful next Cynthion step remains a known-good analyzer baseline with a
normal laptop-host plus known keyboard before interpreting any phone capture.

## Tooling Follow-Up

The installed `cynthion run` command still has no serial selector, which is
unsafe with both P-GREEN and N-SILVER attached. A guarded repo helper was added
at `scripts/cynthion-run-selected.py` to list attached Cynthions and dry-run or
execute a bitstream change against one selected unit by flash UID and hardware
serial.

The helper was tested without changing hardware state by streaming it to the
build machine venv:

```text
mode=analyzer vendor=1d50 product_id=615b bus=3 address=10 serial=293784df30c460de product=-
mode=analyzer vendor=1d50 product_id=615b bus=7 address=17 serial=2a3a4adf30c460de product=-

selected analyzer bus=7 address=17 flash_uid=2a3a4adf30c460de
dry-run: would request analyzer-to-Apollo handoff
dry-run: would wait for Apollo hardware_serial=ZQOKKKKMGJJVCIBAEA3FSOQN74
dry-run: would run target bitstream 'analyzer'
```

No `--execute` run was performed. The helper should be used before any future
N-SILVER Facedancer/analyzer bitstream switch, and the LLP 0129 known-good
baseline still comes before phone interpretation.

A separate selected-Facedancer diagnostic keyboard helper was prepared at
`scripts/cynthion-facedancer-keyboard-diagnostic.py`. Its first dry-run exposed
a Facedancer subclassing trap: dynamically subclassing the stock keyboard
without re-exposing `KeyboardConfiguration` produced an emulated device with no
USB configurations, and overriding the decorated `SET_CONFIGURATION` handler
would have bypassed Facedancer's normal request handler registration. The helper
now keeps the stock keyboard descriptor attached and logs configuration changes
from the generic control-request path instead.

The corrected helper was tested without changing hardware state:

```text
python3 -m py_compile scripts/cynthion-run-selected.py scripts/cynthion-facedancer-keyboard-diagnostic.py

mode=other bus=3 address=10 serial=293784df30c460de product=- interface_subclasses=0x10,0x00
mode=other bus=7 address=17 serial=2a3a4adf30c460de product=- interface_subclasses=0x10,0x00
```

The remote `keyboard --print-only` check now prints an emulated keyboard with
configuration `1`, HID descriptor, report descriptor, and interrupt IN endpoint
`0x83`. No N-SILVER Cynthion bitstream switch, Facedancer `--execute`, phone
run, reboot, flash, or Packetry capture was performed.

At `2026-05-10T11:46:55Z`, a final passive transport recheck still found
`N-SILVER` absent from ADB and fastboot. The visible ADB devices had changed to
Porcelain (`58160DLCQ001ZL`) and P-GREEN (`63180DLCQ000AN`); that may unblock
the P-GREEN lane separately, but it does not provide a Silver phone transport.

At `2026-05-10T11:55:16Z`, a selected headless analyzer helper was added and
smoke-tested against the N-SILVER analyzer only. It produced a short pcap-header
smoke artifact with `--power preserve`, no target-side packets, and no phone
commands. See
`docs/d6-fleet/runs/20260510T115506Z-n-silver-headless-analyzer-smoke.md`.

At `2026-05-10T11:58:22Z`, a final passive recheck still found N-SILVER absent
from ADB/fastboot, both Cynthions analyzer-mode, and no active Packetry/AppRun
process holding either analyzer.
