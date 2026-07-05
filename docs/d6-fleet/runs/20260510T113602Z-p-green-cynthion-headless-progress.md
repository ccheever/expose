# 20260510T113602Z P-GREEN Cynthion Headless Progress

Lane: `P-GREEN`
Attention: host-only / Cynthion control / read-only phone inventory
Status: P-GREEN Cynthion analyzer-ready; P-GREEN phone transport absent

## Context

The active objective is to use Cynthion to move `P-GREEN` toward D6 while
recording findings. This note continues the build-machine Cynthion setup and
lane mapping recorded in
`docs/d6-fleet/runs/20260510T110222Z-build-machine-cynthion-inventory.md`.

No P-GREEN phone boot, reboot, flash, `fastboot boot`, Packetry capture, role
write, or destructive rootfs action was run.

## Live Host State

At `2026-05-10T11:31:55Z`, the build-machine saw only Porcelain and Lavender
through ADB:

```text
List of devices attached
58160DLCQ001ZL         device usb:5-1 product:mustang model:Pixel_10_Pro_XL device:mustang transport_id:10
5B281JEA315841         device usb:4-2 product:stallion model:Pixel_10a device:stallion transport_id:33
```

`fastboot devices` returned no rows. P-GREEN serial `63180DLCQ000AN` was absent
from both ADB and fastboot.

Two newer local-only build-machine artifacts show that the stale 2026-05-04
board recovery blocker is not the latest P-GREEN recovery state:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/bootloader-state/20260506T092425Z-p-green-fastboot-stuck-20260506/summary.txt
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/stock-state/20260506T093910Z-p-green-post-restore-stock/summary.txt
```

The post-restore stock summary records serial `63180DLCQ000AN`, product
`mustang`, build `CP1A.260405.005`, slot `_b`, bootloader state `unlocked`,
verified boot `orange`, and flash locked `0`.

## Cynthion State

The P-GREEN Cynthion mapping remains:

```text
P-GREEN = hardware_serial=X2ENFJ2MGJJVCIBAEA3FUGQN74 flash_uid=293784df30c460de
```

At the first live check, both mapped Cynthions were in Apollo Debugger mode
instead of analyzer mode:

```text
3-1 id=1d50:615c product=Apollo Debugger serial=X2ENFJ2MGJJVCIBAEA3FUGQN74 speed=12
7-1 id=1d50:615c product=Apollo Debugger serial=ZQOKKKKMGJJVCIBAEA3FSOQN74 speed=12
```

The installed `cynthion` 0.2.4 CLI does not expose a serial selector, and its
Python `Cynthion()` factory still has a multi-device serial-selection TODO.
A lower-level PyUSB/Apollo path was proven for Apollo-mode bitstream uploads:
select the Apollo Debugger by hardware serial, construct `ApolloDebugger` with
that selected device, and call Cynthion's installed `run_bitstream()` helper.
This path is captured as `scripts/cynthion-run-selected.py`; it was syntax
checked locally and its `list` plus dry-run P-GREEN analyzer modes were run
against the build machine with the Cynthion venv Python.

That path was used to upload the analyzer bitstream to P-GREEN only, then to
N-SILVER, leaving both devices in passive analyzer mode:

```text
3-1 id=1d50:615b product=USB Analyzer serial=293784df30c460de speed=480
7-1 id=1d50:615b product=USB Analyzer serial=2a3a4adf30c460de speed=480
```

`cynthion info` without `--force-offline` then verified both USB Analyzer stub
interfaces. This proves a safe serial-selected recovery path from Apollo mode
to analyzer mode while both Cynthions are attached. It does not prove
serial-selected Packetry capture or Facedancer emulation.

## Packetry And Facedancer

Packetry v0.5.0 is still launched in the build-machine GNOME desktop session,
but a plain SSH invocation fails GTK initialization. No headless Packetry
capture path is proven and no `.pcap` capture exists under the current
Cynthion evidence directory.

The installed Facedancer keyboard example constructs successfully in
`--print-only` mode:

```sh
python -m facedancer.devices.keyboard --print-only
```

That verifies the Python descriptor path only. It did not load the Facedancer
bitstream, connect to P-GREEN, emulate a keyboard, or type any D6 commands.

A local diagnostic wrapper, `scripts/cynthion-facedancer-keyboard-diagnostic.py`,
is present and syntax-checks, but it has not been executed against hardware. It
is not evidence of serial-selected Facedancer emulation or keyboard input.

## Interpretation

The Cynthion control side is ready for P-GREEN analyzer work, and the lane
mapping is now mechanically usable even with two Cynthions attached. The
blocked part is the phone/topology side: P-GREEN is not visible on build-machine
ADB or fastboot, and Packetry still needs either the build-machine desktop or a
separate proven headless capture path.

The next useful operator action is to make P-GREEN serial `63180DLCQ000AN`
visible again to build-machine ADB or fastboot, and separately validate the
P-GREEN analyzer `293784df30c460de` with a normal laptop-host plus known
keyboard before interpreting a phone capture.

Verification run:

```text
python3 -m py_compile scripts/cynthion-run-selected.py scripts/cynthion-facedancer-keyboard-diagnostic.py
ssh build-machine 'source ~/expose-build/tools/cynthion-venv/bin/activate; python - list' < scripts/cynthion-run-selected.py
ssh build-machine 'source ~/expose-build/tools/cynthion-venv/bin/activate; python - run analyzer --flash-uid 293784df30c460de --hardware-serial X2ENFJ2MGJJVCIBAEA3FUGQN74' < scripts/cynthion-run-selected.py
```
