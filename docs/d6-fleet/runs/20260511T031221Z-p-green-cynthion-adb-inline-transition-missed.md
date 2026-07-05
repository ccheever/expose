# 20260511T031221Z P-GREEN Cynthion ADB Inline Transition Missed

Lane: `P-GREEN`
Status: attended diagnostic attempted twice; physical transition was not observed

## Purpose

Attempt the optional N-SILVER-style P-GREEN diagnostic topology:

```text
Cynthion CONTROL  -> build-machine
Cynthion TARGET C -> build-machine
Cynthion TARGET A -> P-GREEN
```

This topology tests Android device-mode ADB through the P-GREEN Cynthion inline
path. It is diagnostic only and does not prove D6 keyboard input, because
P-GREEN is not the USB host in this topology.

## Attempts

First attempt:

```text
run_name=20260511T031023Z-p-green-cynthion-adb-inline-device-mode
duration_s=60
changed_variable=mimic N-SILVER: build-machine on CONTROL and TARGET C, P-GREEN on TARGET A
local_run_summary=/Users/ccheever/expose-build/cynthion/20260511T031023Z-p-green-cynthion-adb-inline-device-mode/run-summary.txt
remote_pcap=/home/ccheever/expose-build/cynthion/20260511T031023Z-p-green-cynthion-adb-inline-device-mode/p-green-cynthion-adb-inline-device-mode.pcap
```

Second attempt, with a longer countdown and capture window:

```text
run_name=20260511T031221Z-p-green-cynthion-adb-inline-device-mode
duration_s=90
changed_variable=mimic N-SILVER retry with confirmed P-GREEN move from direct build-machine USB to Cynthion TARGET A
local_run_summary=/Users/ccheever/expose-build/cynthion/20260511T031221Z-p-green-cynthion-adb-inline-device-mode/run-summary.txt
remote_pcap=/home/ccheever/expose-build/cynthion/20260511T031221Z-p-green-cynthion-adb-inline-device-mode/p-green-cynthion-adb-inline-device-mode.pcap
```

Both attempts had the same key result:

```text
pre_usb_path=4-2
saw_absent_after_start=no
inline_adb_seen=no
inline_usb_path=missing
records=0
nonzero_data_payloads=0
diagnostic_result=ZERO_PACKET_NO_INLINE_ADB
restore_result=adb
```

The inline ADB poll logs show P-GREEN remained visible as direct build-machine
ADB on `usb:4-2` throughout each capture. Therefore the wrapper did not observe
the required physical transition from direct build-machine USB to Cynthion
TARGET A.

## Interpretation

These attempts are not valid evidence that the P-GREEN inline Cynthion path is
broken. They are evidence that the attended physical transition was missed or
that the wrong cable was moved. Because P-GREEN never disappeared from its
pre-capture direct USB path, the zero-packet pcaps should not be interpreted as
a Cynthion, cable, or Android device-mode failure.

## Consequence For D6

No D6 gate closed. The useful next action is either:

- rerun Diagnostic A with the operator explicitly moving the P-GREEN direct data
  cable to Cynthion TARGET A when `capture_window=START` prints, and watching
  for P-GREEN to disappear from `usb:4-2`; or
- skip this optional inverse-role diagnostic and return to the D6-relevant
  stock Android phone-host keyboard attach, changing one physical variable at a
  time.
