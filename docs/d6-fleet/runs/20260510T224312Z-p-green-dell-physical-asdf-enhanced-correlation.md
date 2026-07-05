# 20260510T224312Z P-GREEN Dell Physical ASDF Enhanced Correlation

Lane: `P-GREEN`
Status: locked override allowed preflight; no keypress evidence observed

## Purpose

Repeat the P-GREEN known-host Dell/Cynthion correlation after the operator
reported that the Dell keyboard can type into this Mac. This was still a
laptop-host baseline, not a phone run.

## Topology

```text
P-GREEN phone: directly on build-machine USB, stock Android ADB
P-GREEN Cynthion CONTROL: build-machine
P-GREEN Cynthion TARGET C: this Mac
P-GREEN Cynthion TARGET A: Dell KB216 keyboard
```

## Artifacts

```text
local_run_dir=/Users/ccheever/expose-build/cynthion/20260510T224312Z-p-green-dell-physical-asdf-enhanced-correlation
remote_run_dir=/home/ccheever/expose-build/cynthion/20260510T224312Z-p-green-dell-physical-asdf-enhanced-correlation
remote_pcap=/home/ccheever/expose-build/cynthion/20260510T224312Z-p-green-dell-physical-asdf-enhanced-correlation/p-green-dell-physical-asdf-enhanced-correlation.pcap
classification=/Users/ccheever/expose-build/cynthion/20260510T224312Z-p-green-dell-physical-asdf-enhanced-correlation/correlation-classification.txt
d6_audit=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-d6-audits/20260510T224900Z-locked-override-no-keypress-manifest-audit.txt
```

## Preflight

The ordinary readiness check still blocked because the private macOS lock
fields reported a locked console:

```text
mac_console_locked=Yes
mac_session_screen_locked=Yes
mac_session_screen_locked_time_epoch=1778445317
```

A separate console-user check showed an apparent interactive GUI session:

```text
console_user=ccheever
frontmost_app=cmux
```

The capture was therefore run with `--allow-locked` to test whether the private
lock signal was stale. The hardware preflight passed with the override:

```text
P-GREEN Cynthion 293784df30c460de: analyzer mode visible on build-machine
P-GREEN phone 63180DLCQ000AN: ADB device on build-machine
fastboot: empty
```

After this run, both P-GREEN correlation wrappers were updated to record
`mac_console_user`, `mac_frontmost_app`, and
`mac_lock_signal_conflict=yes|no` beside the private lock fields.

## Result

The wrapper completed cleanly:

```text
monitor_rc=0
value_rc=0
event_rc=0
led_rc=0
capture_rc=0
```

Classification:

```text
classification=LOCKED_MAC_NO_KEYPRESS_OBSERVED
classification_note=The Mac was locked during the run, and no keypress evidence appeared in event, Dell HID value, raw HID, or pcap logs.
event_monitor_keydowns=0
value_hid_nonzero_values=0
raw_hid_nonzero_reports=0
pcap_ep1_in_nonzero_payloads=0
pcap_ep1_in_total=1214
pcap_duration_s=29.919775916
pcap_out_ep0_nonzero_payloads=51
ready_for_phone_cynthion_baseline=no
```

The pcap stayed active for the full capture window and again proved deliberate
host-to-device LED output traffic:

```text
nonzero_data_payloads=103
OUT addr=1 endpoint=0 payloads: 02 count=51, 00 count=51
IN addr=1 endpoint=1 payloads: 0000000000000000 count=1214
```

This run does not prove a device-to-host key-report failure. It proves that the
locked-override preflight is hardware-valid, the analyzer path remained alive,
and the synchronized capture still did not contain keypress evidence.

## D6 Audit

The manifest-backed audit after this locked-override no-key run still fails:

```text
audit_result=FAIL_D6_INCOMPLETE
pass_count=5
gap_count=26
audit_rc=3
```

Missing gates still include Expose kernel/PID1/no-stock-init evidence,
repeatable boot, built-in display text, keyboard shell input, rootfs
write/readback, reboot/power-cycle persistence, recovery documentation,
non-operator reproduction, and evidence/control transition.

## Interpretation

P-GREEN remains blocked before any phone-side Cynthion use. Do not move the
phone off the direct build-machine USB path. The next useful run is a visibly
focused, non-secure text-field capture where the operator confirms the Dell
keystrokes are typed during the capture window. If visible text appears during
that window while session events, parsed Dell HID values, raw Dell reports, and
endpoint-1 pcap payloads all stay zero, then the issue becomes a true
host-input versus HID/analyzer contradiction.

## Verification

```text
bash -n scripts/run-p-green-dell-physical-key-correlation-attended.sh scripts/run-p-green-cynthion-keypress-correlation.sh
python3 -m py_compile scripts/classify-p-green-cynthion-correlation-run.py
python3 scripts/classify-p-green-cynthion-correlation-run.py --self-test
./scripts/run-p-green-dell-physical-key-correlation-attended.sh --check-ready --allow-locked
```

The last command reports:

```text
mac_console_locked=Yes
mac_session_screen_locked=Yes
mac_console_user=ccheever
mac_frontmost_app=cmux
mac_lock_signal_conflict=yes
p_green_attended_correlation_ready=yes
```
