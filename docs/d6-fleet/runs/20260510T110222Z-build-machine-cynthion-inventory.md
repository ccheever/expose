# 20260510T110222Z Build-Machine Cynthion Inventory

Lane: `P-GREEN` / `N-SILVER`
Attention: host-only / read-only
Status: Cynthions visible; host tooling installed; udev setup passed; Packetry staged; serial mapping confirmed

## Context

The operator reported that two Cynthions were attached to the Linux build
machine: the first on `P-GREEN`, and the second on `N-SILVER`. Clear is back on
this Mac.

This note records a host-only inventory. No `adb`, `fastboot`, phone boot,
flash, reboot, role write, or Packetry capture was run.

## Read-Only Inventory

Host:

```text
hostname=ccheever-minisforum-AI-Series
```

USB analyzer devices:

```text
/sys/bus/usb/devices/3-1 vendor=1d50 product_id=615b product=USB Analyzer serial=293784df30c460de bus=3 dev=5 speed=480
/sys/bus/usb/devices/7-1 vendor=1d50 product_id=615b product=USB Analyzer serial=2a3a4adf30c460de bus=7 dev=10 speed=480
```

The serial-to-lane mapping was later mechanically confirmed by unplugging the
`N-SILVER` Cynthion CONTROL connection and observing which device remained.

## Tooling

Initial `PATH` check found no `cynthion` or `packetry` command on the build
machine. A user-local Python venv was installed:

```text
~/expose-build/tools/cynthion-venv
cynthion=0.2.4
facedancer=3.1.2
python=3.13.7
```

Initial `cynthion info --force-offline` detected an Apollo stub interface but
failed reading USB string descriptors. `cynthion setup --check` identified the
cause:

```text
Checking: Linux udev rules
54-cynthion.rules not installed
Please run 'cynthion setup' to install.
```

The USB device nodes are currently root-owned:

```text
/dev/bus/usb/003/005 root:root crw-rw-r--
/dev/bus/usb/007/010 root:root crw-rw-r--
```

Passwordless sudo is not available over SSH:

```text
sudo-rs: interactive authentication is required
sudo_nopasswd=no
```

The operator then ran `cynthion setup` interactively. The follow-up check
passed:

```text
Checking: Linux udev rules
54-cynthion.rules is present
54-cynthion.rules matches factory rules
All checks completed successfully.
```

Follow-up `cynthion info --force-offline` succeeded and recorded both analyzer
bitstreams plus both Apollo Debugger identities:

```text
Bitstream serial number: 2a3a4adf30c460de
Bitstream serial number: 293784df30c460de

Hardware: Cynthion r1.4
Manufacturer: Great Scott Gadgets
Product: Apollo Debugger
Serial number: X2ENFJ2MGJJVCIBAEA3FUGQN74
Firmware version: v1.0.3
USB API version: 1.1
Flash UID: 293784df30c460de

Hardware: Cynthion r1.4
Manufacturer: Great Scott Gadgets
Product: Apollo Debugger
Serial number: ZQOKKKKMGJJVCIBAEA3FSOQN74
Firmware version: v1.0.3
USB API version: 1.1
Flash UID: 2a3a4adf30c460de
```

The repo-side follow-up confirmed `cynthion setup --check` now passes from
the remote shell.

Packetry was then staged from the official Great Scott Gadgets v0.5.0 release:

```text
path=~/expose-build/tools/packetry/packetry-x86_64.AppImage
version=Packetry 0.5.0
gtk_version=4.14.4
```

The installed `cynthion run` / `cynthion flash` command help does not expose a
serial selector in Cynthion 0.2.4. Avoid bitstream-changing commands while both
Cynthions are attached unless the target device has been isolated or a
separate serial-selection mechanism has been proven. Both devices are already
running the USB Analyzer bitstream, so Packetry analyzer bring-up does not
require a bitstream change.

## Next Steps

2026-05-10T11:23:08Z follow-up: after the operator reported unplugging
`N-SILVER`, the build machine still saw both Cynthion CONTROL interfaces:

```text
/sys/bus/usb/devices/3-1 vendor=1d50 product_id=615c product=Apollo Debugger serial=X2ENFJ2MGJJVCIBAEA3FUGQN74
/sys/bus/usb/devices/7-1 vendor=1d50 product_id=615c product=Apollo Debugger serial=ZQOKKKKMGJJVCIBAEA3FSOQN74
```

That does not identify the lane mapping. It likely means the unplug was on the
TARGET/phone side, not the CONTROL cable to the build machine, or that both
CONTROL cables remain connected through the same host/hub. Mapping still needs
a CONTROL-side unplug/replug test or physical label check.

2026-05-10T11:24:12Z follow-up: after the operator unplugged the `N-SILVER`
Cynthion CONTROL connection, only one Cynthion remained visible:

```text
/sys/bus/usb/devices/3-1 vendor=1d50 product_id=615c product=Apollo Debugger serial=X2ENFJ2MGJJVCIBAEA3FUGQN74
Flash UID: 293784df30c460de
```

Confirmed lane mapping:

```text
P-GREEN  = hardware_serial=X2ENFJ2MGJJVCIBAEA3FUGQN74 flash_uid=293784df30c460de
N-SILVER = hardware_serial=ZQOKKKKMGJJVCIBAEA3FSOQN74 flash_uid=2a3a4adf30c460de
```

1. Reconnect the `N-SILVER` Cynthion when Silver-side capture is needed, and
   verify that flash UID `2a3a4adf30c460de` returns.

2. Before any phone run, validate at least one Cynthion against a normal
   laptop-host plus known keyboard using Packetry or Facedancer per LLP 0129.

   ```sh
   ~/expose-build/tools/packetry/packetry-x86_64.AppImage
   ```

2026-05-10T11:27:32Z follow-up: P-GREEN was returned from Apollo Debugger mode
to the USB Analyzer bitstream with:

```sh
~/expose-build/tools/cynthion-venv/bin/cynthion run analyzer
```

Both analyzers were then visible:

```text
/sys/bus/usb/devices/3-1 vendor=1d50 product_id=615b product=USB Analyzer serial=293784df30c460de
/sys/bus/usb/devices/7-1 vendor=1d50 product_id=615b product=USB Analyzer serial=2a3a4adf30c460de
```

Packetry was launched into the active GNOME desktop session on the build
machine from:

```text
~/expose-build/tools/packetry/packetry-x86_64.AppImage
```

The process is running as:

```text
/tmp/.mount_packet*/AppRun.wrapped
```

The active Packetry process has its stdout/stderr redirected to:

```text
~/expose-build/cynthion/20260510T112543Z-p-green-known-keyboard-baseline/packetry-launch.log
```

It holds `/dev/bus/usb/003/010`, which maps to the P-GREEN analyzer
`293784df30c460de` at the time of the later live check. No Packetry capture
file had been written under `~/expose-build/cynthion/` yet.

No capture has been taken yet. The build-machine SSH session is a tty, and
Packetry requires the graphical desktop. The next operator step is to use the
local build-machine desktop, choose the P-GREEN analyzer
`293784df30c460de`, and capture a normal laptop-host plus known-keyboard
baseline before any phone path.

2026-05-10T11:33:04Z follow-up: a live read-only host check still found both
Cynthions in analyzer mode, but `N-SILVER` serial `00339362A000940` was absent
from ADB and fastboot. Only Porcelain (`58160DLCQ001ZL`) and Lavender
(`5B281JEA315841`) appeared in ADB. The follow-up is recorded in
`docs/d6-fleet/runs/20260510T113304Z-n-silver-cynthion-live-inventory.md`.
Do not interpret a Silver phone capture until Silver is cable-checked or
recovered and a fresh serial-pinned passive inventory exists.

2026-05-10T11:36:02Z follow-up: P-GREEN was also absent from build-machine ADB
and fastboot. A lower-level PyUSB/Apollo path was proven for selecting a
Cynthion by Apollo hardware serial while both Cynthions are attached; it was
captured in `scripts/cynthion-run-selected.py` and used to return P-GREEN
(`X2ENFJ2MGJJVCIBAEA3FUGQN74`) and then N-SILVER
(`ZQOKKKKMGJJVCIBAEA3FSOQN74`) to the passive USB Analyzer bitstream after a
live check found both in Apollo Debugger mode. The wrapper passed local
`py_compile` and remote `list` plus dry-run P-GREEN analyzer checks. Final
verification:

```text
/sys/bus/usb/devices/3-1 vendor=1d50 product_id=615b product=USB Analyzer serial=293784df30c460de
/sys/bus/usb/devices/7-1 vendor=1d50 product_id=615b product=USB Analyzer serial=2a3a4adf30c460de
```

The P-GREEN-specific follow-up is recorded in
`docs/d6-fleet/runs/20260510T113602Z-p-green-cynthion-headless-progress.md`.
No Packetry capture, Facedancer emulation, or phone command was run.

2026-05-10T11:58:22Z follow-up: later passive checks found no active
Packetry/AppRun process and no process holding either analyzer. Both Cynthions
remained analyzer-mode:

```text
mode=analyzer bus=3 address=10 serial=293784df30c460de product=- hardware=r1.4 interface=0 alt=0 protocol=1 endpoint=0x81
mode=analyzer bus=7 address=17 serial=2a3a4adf30c460de product=- hardware=r1.4 interface=0 alt=0 protocol=1 endpoint=0x81
```

The N-SILVER selected headless analyzer smoke is recorded in
`docs/d6-fleet/runs/20260510T115506Z-n-silver-headless-analyzer-smoke.md`.
