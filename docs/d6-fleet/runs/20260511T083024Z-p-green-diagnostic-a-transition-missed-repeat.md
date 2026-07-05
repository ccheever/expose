# P-GREEN Diagnostic A Transition Missed Repeat

Date: 2026-05-11T08:32:30Z
Lane: P-GREEN
Type: attended Cynthion Diagnostic A execute
Result: `NO_PHYSICAL_TRANSITION_OBSERVED`

## Context

The operator reported the Diagnostic A pre-capture topology as ready. The
wrapper was executed with the guarded confirmation token after software
readiness had passed.

Command:

```sh
./scripts/run-p-green-cynthion-adb-inline-attended.sh \
  --execute \
  --confirm-topology p-green-diagnostic-a-topology-ready \
  --countdown 20 \
  --changed-variable "Diagnostic A: pre-capture TARGET A empty; move P-GREEN to TARGET A after capture_window=START"
```

## Artifacts

```text
local_run_dir=/Users/ccheever/expose-build/cynthion/20260511T083024Z-p-green-cynthion-adb-inline-device-mode
remote_run_dir=/home/ccheever/expose-build/cynthion/20260511T083024Z-p-green-cynthion-adb-inline-device-mode
local_run_summary=/Users/ccheever/expose-build/cynthion/20260511T083024Z-p-green-cynthion-adb-inline-device-mode/run-summary.txt
inline_poll_log=/Users/ccheever/expose-build/cynthion/20260511T083024Z-p-green-cynthion-adb-inline-device-mode/inline-adb-poll.log
local_pcap_summary=/Users/ccheever/expose-build/cynthion/20260511T083024Z-p-green-cynthion-adb-inline-device-mode/pcap-summary.txt
```

Post-run restore/readiness check:

```text
/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-readiness/p-green-cynthion-readiness-20260511T083208Z.txt
```

## Result

The wrapper printed `capture_window=START` and the operator was told to move
the P-GREEN direct build-machine cable, identified as `usb:4-2` / serial
`63180DLCQ000AN`, to Cynthion TARGET A.

The direct ADB poll never observed P-GREEN disappear from the pre-capture USB
path:

```text
pre_usb_path=4-2
saw_absent_after_start=no
physical_transition_observed=no
last_capture_usb_path=4-2
inline_adb_seen=no
inline_path_changed=no
records=0
diagnostic_result=NO_PHYSICAL_TRANSITION_OBSERVED
restore_result=adb
```

The pcap summary had zero records:

```text
records=0
pcap_duration_s=0.000000000
nonzero_data_payloads=0
capture_log_first_event=Capture started at High Speed (480 Mbps)
```

The post-run readiness check confirmed P-GREEN restored as direct
build-machine ADB on the same path and the selected P-GREEN Cynthion analyzer
remained visible:

```text
p_green_adb_state=device
p_green_adb_usb_path=4-2
p_green_cynthion_present=yes
p_green_cynthion_line=mode=analyzer vendor=1d50 product_id=615b bus=3 address=24 serial=293784df30c460de product=-
local_cynthion_lock_present=no
```

## Interpretation

This is not evidence that P-GREEN cannot pass ADB through the Cynthion. It is
another invalid Diagnostic A attempt: from the build-machine's point of view,
P-GREEN never left the direct USB path during the capture window.

The next useful attended step is to positively identify the physical P-GREEN
direct data cable corresponding to Linux path `usb:4-2` before rerunning
Diagnostic A. During the capture window, that exact phone connection must
disappear from direct `adb devices -l` before any inline result is meaningful.

No D6 gate closed. Diagnostic A remains a device-mode isolation diagnostic,
not D6 keyboard proof.
