# 20260511T020718Z P-GREEN Dell Physical ASDF Enhanced Correlation Pass

Lane: `P-GREEN`
Status: known-host Cynthion keyboard baseline passed; D6 still incomplete

## Purpose

Repeat the P-GREEN laptop-host Dell/Cynthion correlation after the Mac lock
signal cleared. This was still a known-host baseline, not a phone run.

## Topology

```text
P-GREEN phone: directly on build-machine USB, stock Android ADB
P-GREEN Cynthion CONTROL: build-machine
P-GREEN Cynthion TARGET C: this Mac
P-GREEN Cynthion TARGET A: Dell KB216 keyboard
```

## Artifacts

```text
local_run_dir=/Users/ccheever/expose-build/cynthion/20260511T020718Z-p-green-dell-physical-asdf-enhanced-correlation
remote_run_dir=/home/ccheever/expose-build/cynthion/20260511T020718Z-p-green-dell-physical-asdf-enhanced-correlation
remote_pcap=/home/ccheever/expose-build/cynthion/20260511T020718Z-p-green-dell-physical-asdf-enhanced-correlation/p-green-dell-physical-asdf-enhanced-correlation.pcap
classification=/Users/ccheever/expose-build/cynthion/20260511T020718Z-p-green-dell-physical-asdf-enhanced-correlation/correlation-classification.txt
d6_audit=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-d6-audits/20260511T020900Z-cynthion-key-report-baseline-pass-still-incomplete-manifest-audit.txt
```

## Preflight

The attended preflight passed without `--allow-locked`:

```text
mac_console_locked=No
mac_session_screen_locked=unknown
mac_console_user=ccheever
mac_frontmost_app=cmux
mac_lock_signal_conflict=no
P-GREEN Cynthion 293784df30c460de: analyzer mode visible on build-machine
P-GREEN phone 63180DLCQ000AN: ADB device on build-machine
fastboot: empty
```

## Result

The wrapper completed cleanly:

```text
monitor_rc=0
value_rc=0
all_keyboards_rc=0
event_rc=0
led_rc=0
capture_rc=0
```

Classification:

```text
classification=KEY_REPORT_BASELINE_PASS
classification_note=Cynthion and macOS Dell HID both observed nonzero key evidence.
ready_for_phone_cynthion_baseline=yes
event_monitor_keydowns=23
raw_hid_nonzero_reports=98
value_hid_nonzero_values=27
all_keyboard_dell_nonzero_reports=98
all_keyboard_non_dell_nonzero_reports=0
pcap_ep1_in_nonzero_payloads=98
pcap_ep1_in_total=1225
pcap_out_ep0_nonzero_payloads=51
```

The Cynthion pcap recorded the expected boot-keyboard input report payloads:

```text
IN addr=1 endpoint=1 total=1225
  0000000000000000 count=1127
  0000040000000000 count=75
  0000160000000000 count=8
  0000070000000000 count=8
  0000090000000000 count=7
```

Those nonzero payloads correspond to boot-keyboard keycodes:

```text
0x04 = a
0x16 = s
0x07 = d
0x09 = f
```

The all-keyboards monitor confirmed the nonzero reports came from the Dell
KB216 path, not the Apple internal keyboard:

```text
device_summary index=0 vendor=0x413c product=0x2113 location=0x100000 events=1213 printed=98 nonzero=98 name="Dell KB216 Wired Keyboard"
device_summary index=1 vendor=0xffffffffffffffff product=0xffffffffffffffff location=0xaa events=0 printed=0 nonzero=0 name="Apple Internal Keyboard / Trackpad"
```

## Interpretation

This closes the known-host Cynthion keyboard-baseline blocker. The P-GREEN
Cynthion analyzer, selected by serial `293784df30c460de`, can capture real
Dell keyboard device-to-host input reports while the Mac host receives the same
input.

This does not move P-GREEN to D6 by itself. It proves the analyzer path is good
enough to use for the next phone-side stock Android keyboard attach or later
D6 input experiment.

## D6 Audit

The manifest-backed P-GREEN completion audit after the baseline pass still
fails:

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

## Next Step

Do not claim D6 from this baseline. The next Cynthion step should use this
known-good analyzer path for a stock Android phone-side keyboard attach, with
P-GREEN moved only after an explicit cable-step prompt and with a clear plan to
restore build-machine ADB afterward.
