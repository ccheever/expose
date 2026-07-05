# 20260510T204133Z P-GREEN Dell Physical ASDF Enhanced Correlation

Lane: `P-GREEN`
Status: Mac locked before capture; unlocked repeat needed

## Purpose

Run the enhanced P-GREEN Cynthion known-host correlation wrapper while the
operator typed on the Dell KB216 keyboard attached through the P-GREEN
Cynthion. This was still a laptop-host baseline, not a phone run.

## Topology

```text
P-GREEN phone: directly on build-machine USB, stock Android ADB
P-GREEN Cynthion CONTROL: build-machine
P-GREEN Cynthion TARGET C: this Mac
P-GREEN Cynthion TARGET A: Dell KB216 keyboard
```

## Artifacts

```text
local_run_dir=/Users/ccheever/expose-build/cynthion/20260510T204133Z-p-green-dell-physical-asdf-enhanced-correlation
remote_run_dir=/home/ccheever/expose-build/cynthion/20260510T204133Z-p-green-dell-physical-asdf-enhanced-correlation
remote_pcap=/home/ccheever/expose-build/cynthion/20260510T204133Z-p-green-dell-physical-asdf-enhanced-correlation/p-green-dell-physical-asdf-enhanced-correlation.pcap
classification=/Users/ccheever/expose-build/cynthion/20260510T204133Z-p-green-dell-physical-asdf-enhanced-correlation/correlation-classification.txt
d6_audit=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-d6-audits/20260510T204300Z-physical-correlation-no-keypress-observed-audit.txt
```

## Result

The wrapper completed cleanly:

```text
monitor_rc=0
value_rc=0
event_rc=0
led_rc=0
capture_rc=0
```

Monitor selection logs confirm the intended Dell keyboard interface was used:

```text
raw HID monitor: vendor=0x413c product=0x2113 location=0x100000 usage_page=1 usage=6 max_input_report_size=8
value monitor: vendor=0x413c product=0x2113 location=0x100000 usage_page=1 usage=6
LED keepawake: vendor=0x413c product=0x2113 location=0x100000 usage_page=1 usage=6
```

Classification:

```text
classification=NO_KEYPRESS_OBSERVED_IDLE_POLLING
classification_note=Endpoint-1 polling was present, but no keypress evidence appeared in event, Dell HID value, raw HID, or pcap logs.
event_monitor_keydowns=0
value_hid_nonzero_values=0
raw_hid_nonzero_reports=0
pcap_ep1_in_nonzero_payloads=0
pcap_ep1_in_total=1215
pcap_duration_s=29.935850700
pcap_out_ep0_nonzero_payloads=51
ready_for_phone_cynthion_baseline=no
```

The LED keepawake path still generated nonzero control traffic, so the
analyzer/parser path remained live during the full window. The missing signal
is specifically physical keyboard input: no session keydown, no parsed Dell HID
value change, no raw Dell HID input report, and no nonzero endpoint-1
device-to-host payload.

## D6 Audit

The follow-up P-GREEN completion audit still fails:

```text
audit_result=FAIL_D6_INCOMPLETE
gap_count=26
```

After the lock-state hardening, a manifest-backed audit still fails with the
same D6 gap count:

```text
/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-d6-audits/20260510T215930Z-lock-state-hardening-manifest-audit.txt
audit_result=FAIL_D6_INCOMPLETE
pass_count=5
gap_count=26
audit_rc=3
```

A bare audit without `--manifest` was also saved at
`/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-d6-audits/20260510T215900Z-lock-state-hardening-still-incomplete-audit.txt`
and fails earlier with `manifest_present` missing, `pass_count=1`, and
`gap_count=30`; use the manifest-backed audit above for continuity with the
current P-GREEN D6 gap accounting.

Missing gates still include Expose kernel/PID1/no-stock-init evidence,
repeatable boot, built-in display text, keyboard shell input, rootfs
write/readback, reboot/power-cycle persistence, recovery documentation,
non-operator reproduction, and evidence/control transition.

## Interpretation

This result does not move P-GREEN to D6 and should not trigger a phone-side
Cynthion run. A later lock-state check found this Mac reporting
`mac_console_locked=Yes`, `mac_session_screen_locked=Yes`, and
`mac_session_screen_locked_time_epoch=1778445317`, which is
2026-05-10T20:35:17Z. That lock timestamp is before this 20:41Z capture, so
the run should not be treated as a clean physical typing baseline.

If the keys were not typed during the window, rerun the attended launcher after
unlocking the Mac. If the keys were typed while the Mac was locked, rerun after
unlocking because the session event/text-field evidence is ambiguous. If a
future unlocked run shows visible text but all device-specific layers remain
zero, the contradiction will be between visible host input and the recorded HID
and Cynthion layers.

After this result, `scripts/run-p-green-dell-physical-key-correlation-attended.sh`
was tightened to ask the operator to unlock this Mac, focus a visible
non-secure text field, verify a quick Dell keystroke appears, clear it, and
then type only during the capture window.

Dry-run verification of the tightened prompt passed:

```text
./scripts/run-p-green-dell-physical-key-correlation-attended.sh --duration 5 --countdown 0 --label p-green-dell-attended-launcher-prompt-dryrun
p_green_attended_correlation_preflight=pass
dry-run: would write classification=/Users/ccheever/expose-build/cynthion/20260510T205320Z-p-green-dell-attended-launcher-prompt-dryrun/correlation-classification.txt
```

The launcher now records lock state and blocks `--execute` when this Mac is
locked unless `--allow-locked` is explicitly supplied. Verification:

```text
./scripts/run-p-green-dell-physical-key-correlation-attended.sh --duration 5 --countdown 0 --label p-green-dell-attended-lock-preflight-dryrun2
mac_console_locked=Yes
mac_session_screen_locked=Yes
mac_session_screen_locked_time_epoch=1778445317
dry-run: execute would block until this Mac is unlocked, unless --allow-locked is supplied

./scripts/run-p-green-dell-physical-key-correlation-attended.sh --execute --duration 1 --countdown 0 --label p-green-dell-attended-locked-block-check
ERROR: this Mac reports a locked console; unlock it and focus a visible text field before an attended capture
rc=1
```

`scripts/classify-p-green-cynthion-correlation-run.py` now consumes those
lock-state fields. A fixture using the 20:41Z run summary plus
`mac_console_locked=Yes` and `mac_session_screen_locked=Yes` classifies as:

```text
classification=LOCKED_MAC_NO_KEYPRESS_OBSERVED
classification_note=The Mac was locked during the run, and no keypress evidence appeared in event, Dell HID value, raw HID, or pcap logs.
ready_for_phone_cynthion_baseline=no
```

The classifier also has a built-in regression check:

```text
python3 scripts/classify-p-green-cynthion-correlation-run.py --self-test
self_test=pass
```

That self-test covers locked no-key captures, key-report pass even with a
locked console when both host HID and pcap have nonzero evidence, host-event
only input, and ordinary idle polling.

The attended launcher also has a cheap readiness mode now:

```text
./scripts/run-p-green-dell-physical-key-correlation-attended.sh --check-ready
mac_console_locked=Yes
mac_session_screen_locked=Yes
p_green_attended_correlation_ready=no
rc=1
```

After the Mac is unlocked, the same command should be used before capture. It
checks lock state, P-GREEN build-machine ADB, fastboot absence, and the
selected P-GREEN Cynthion without starting a capture or compiling monitor
binaries.

## Post-Run Passive State

A passive follow-up check after the run found the expected hardware still
present:

```text
build-machine adb:
58160DLCQ001ZL device usb:5-1 product:mustang model:Pixel_10_Pro_XL device:mustang
63180DLCQ000AN device usb:4-2 product:mustang model:Pixel_10_Pro_XL device:mustang

build-machine fastboot:
empty

build-machine Cynthions:
mode=analyzer vendor=1d50 product_id=615b bus=3 address=22 serial=293784df30c460de product=-
mode=analyzer vendor=1d50 product_id=615b bus=7 address=17 serial=2a3a4adf30c460de product=-

this Mac HID:
0x413c 0x2113 USB Dell KB216 Wired Keyboard location=0x100000
```
