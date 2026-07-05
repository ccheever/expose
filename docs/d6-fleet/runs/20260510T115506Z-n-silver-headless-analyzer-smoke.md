# 20260510T115506Z N-SILVER Headless Analyzer Smoke

Lane: `N-SILVER`
Attention: host-only / selected Cynthion
Status: Headless analyzer control path proven; no phone transport

## Context

N-SILVER serial `00339362A000940` is still absent from build-machine ADB and
fastboot, so no D6 phone run was possible. The useful work was to remove
Cynthion-side ambiguity while keeping the phone untouched.

## Packetry / Source Finding

Packetry 0.5.0 is installed on build-machine and remains the preferred capture
viewer. Its source shows the normal capture flow is GTK UI driven. The only
non-GUI analyzer path is `--test-cynthion`, which is a hardware-in-the-loop
self-test: it rejects multiple Cynthions and uses the analyzer AUX test device,
not the fleet target topology.

Official Packetry docs also describe GUI capture: select a Cynthion in the
Device drop-down, select speed, click Capture, then attach the target device.
This keeps Packetry GUI useful for attended work but does not solve unattended
selection when P-GREEN and N-SILVER Cynthions are both attached.

## Helper Added

Added `scripts/cynthion-analyzer-headless-capture.py` for selected analyzer
listing, dry-run, and optional headless capture. It mirrors the Packetry
Cynthion analyzer USB control protocol but keeps execution guarded:

- `list` only enumerates attached analyzer devices.
- `capture` dry-runs by default.
- `capture --execute` is required before analyzer start/stop control requests.
- Default `--power preserve` leaves target power bits unchanged.
- Output is raw packet pcap with link type `LINKTYPE_USB_2_0` (`288`).

The helper was staged into `/home/ccheever/projects/expose/scripts/` on
build-machine and verified there with the Cynthion virtualenv.

## Verification

Local verification:

```text
python3 -m py_compile scripts/cynthion-analyzer-headless-capture.py
scripts/cynthion-analyzer-headless-capture.py self-test
self-test passed
```

Build-machine selected list:

```text
~/expose-build/tools/cynthion-venv/bin/python scripts/cynthion-analyzer-headless-capture.py list

mode=analyzer bus=3 address=10 serial=293784df30c460de product=- hardware=r1.4 interface=0 alt=0 protocol=1 endpoint=0x81
mode=analyzer bus=7 address=17 serial=2a3a4adf30c460de product=- hardware=r1.4 interface=0 alt=0 protocol=1 endpoint=0x81
```

N-SILVER dry-run:

```text
~/expose-build/tools/cynthion-venv/bin/python scripts/cynthion-analyzer-headless-capture.py capture --serial 2a3a4adf30c460de --speed auto --duration 1 --output /home/ccheever/expose-build/cynthion/dry-run-n-silver-headless.pcap

selected analyzer bus=7 address=17 serial=2a3a4adf30c460de hardware=r1.4 protocol=1.1
supported_speeds=auto,low,full,high
dry-run: would capture speed=auto (automatic speed selection)
dry-run: would write output=/home/ccheever/expose-build/cynthion/dry-run-n-silver-headless.pcap
dry-run: start_state=0x01 stop_state=0x00 power=preserve
dry-run: no capture control request was sent
```

N-SILVER short smoke capture with no target-side power change:

```text
selected analyzer bus=7 address=17 serial=2a3a4adf30c460de hardware=r1.4 protocol=1.1
supported_speeds=auto,low,full,high
capture starting speed=auto duration_s=0.250 output=/home/ccheever/expose-build/cynthion/20260510T115506Z-n-silver-headless-analyzer-smoke-filtered/n-silver-analyzer-smoke-filtered.pcap
capture stopped packets=0 pcap=/home/ccheever/expose-build/cynthion/20260510T115506Z-n-silver-headless-analyzer-smoke-filtered/n-silver-analyzer-smoke-filtered.pcap
first_events:
  0ns Capture started at High Speed (480 Mbps)
event_counts:
  1 Capture started at High Speed (480 Mbps)
```

The smoke pcap path is:

```text
/home/ccheever/expose-build/cynthion/20260510T115506Z-n-silver-headless-analyzer-smoke-filtered/n-silver-analyzer-smoke-filtered.pcap
```

It is 24 bytes, which is only the pcap header. That is expected with no
target-side device traffic. Header verification decoded the pcap header as:

```text
magic=0xa1b23c4d version=2.4 snaplen=65535 linktype=288
```

## Interpretation

This proves selected headless control of the N-SILVER analyzer without using
the Packetry GUI and without affecting P-GREEN's active Packetry GUI process.
It does not advance N-SILVER's D6 phone state because Silver remains absent
from ADB/fastboot and no target-side USB traffic was present.

The next useful physical action remains: recover or cable-check Silver until
`00339362A000940` is visible again, then run a serial-pinned passive inventory.
The next useful Cynthion action remains a known-good analyzer baseline with a
normal host plus known keyboard, now possible either through Packetry GUI or the
selected headless helper.

## Follow-Up Passive Check

At `2026-05-10T11:58:22Z`, build-machine still saw only Porcelain
(`58160DLCQ001ZL`) and P-GREEN (`63180DLCQ000AN`) on ADB; N-SILVER remained
absent from ADB and fastboot. Both mapped Cynthions remained analyzer-mode:

```text
mode=analyzer bus=3 address=10 serial=293784df30c460de product=- hardware=r1.4 interface=0 alt=0 protocol=1 endpoint=0x81
mode=analyzer bus=7 address=17 serial=2a3a4adf30c460de product=- hardware=r1.4 interface=0 alt=0 protocol=1 endpoint=0x81
```

No live Packetry/AppRun process was found after the headless smoke, so no
process was holding either analyzer at that point.

## AUX Test Follow-Up

Added an `aux-test` subcommand to
`scripts/cynthion-analyzer-headless-capture.py` for the Packetry-style analyzer
AUX self-test path. Dry-run selected the N-SILVER analyzer without sending any
control request:

```text
selected analyzer bus=7 address=17 serial=2a3a4adf30c460de hardware=r1.4 protocol=1.1
supported_speeds=auto,low,full,high
dry-run: would run AUX test device at test_speed=high capture_speed=auto
dry-run: would write output=/home/ccheever/expose-build/cynthion/dry-run-n-silver-aux-test.pcap
dry-run: start_state=0x01 stop_state=0x00 power=preserve
dry-run: no analyzer or AUX test-device control request was sent
```

The selected execute attempt did not enumerate the analyzer AUX test device
(`1209:000a`) in the current cabling:

```text
aux_test_error: RuntimeError: timed out waiting for selected analyzer test device
selected analyzer bus=7 address=17 serial=2a3a4adf30c460de hardware=r1.4 protocol=1.1
supported_speeds=auto,low,full,high
aux-test starting capture_speed=auto test_speed=high output=/home/ccheever/expose-build/cynthion/20260510T120416Z-n-silver-selected-aux-test-timeout/n-silver-selected-aux-test-timeout.pcap
capture stopped packets=0 pcap=/home/ccheever/expose-build/cynthion/20260510T120416Z-n-silver-selected-aux-test-timeout/n-silver-selected-aux-test-timeout.pcap
first_events:
  0ns Capture started at High Speed (480 Mbps)
  1114113933ns Capture stopped by request
event_counts:
  1 Capture started at High Speed (480 Mbps)
  1 Capture stopped by request
```

That proves selected analyzer start/stop still works and the helper now reports
the AUX failure cleanly, but it does not create a target-side or keyboard
baseline. The LLP 0129 normal host plus known-keyboard baseline is still
required before any phone-side Cynthion interpretation.

## Final Verification

After the AUX error-handling patch, local checks passed:

```text
python3 -m py_compile scripts/cynthion-analyzer-headless-capture.py scripts/cynthion-run-selected.py scripts/cynthion-facedancer-keyboard-diagnostic.py
scripts/cynthion-analyzer-headless-capture.py self-test
self-test passed
git diff --check
```

The updated helper was copied to build-machine and verified there:

```text
self-test passed
mode=analyzer bus=3 address=10 serial=293784df30c460de product=- hardware=r1.4 interface=0 alt=0 protocol=1 endpoint=0x81
mode=analyzer bus=7 address=17 serial=2a3a4adf30c460de product=- hardware=r1.4 interface=0 alt=0 protocol=1 endpoint=0x81
selected analyzer bus=7 address=17 serial=2a3a4adf30c460de hardware=r1.4 protocol=1.1
supported_speeds=auto,low,full,high
dry-run: would run AUX test device at test_speed=high capture_speed=auto
dry-run: would write output=/home/ccheever/expose-build/cynthion/dry-run-n-silver-aux-test.pcap
dry-run: start_state=0x01 stop_state=0x00 power=preserve
dry-run: no analyzer or AUX test-device control request was sent
```

At `2026-05-10T12:10:21Z`, the final passive build-machine inventory still
saw only Porcelain (`58160DLCQ001ZL`) and P-GREEN (`63180DLCQ000AN`) on ADB;
N-SILVER remained absent from ADB and fastboot.
