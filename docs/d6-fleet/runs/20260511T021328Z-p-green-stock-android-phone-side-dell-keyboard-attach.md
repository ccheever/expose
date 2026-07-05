# 20260511T021328Z P-GREEN Stock Android Phone-Side Dell Keyboard Attach

Lane: `P-GREEN`
Status: phone-side Cynthion stock attach attempted; zero packets captured

## Purpose

Use the now-proven P-GREEN Cynthion analyzer path with P-GREEN stock Android as
the target host. This was not a custom image or D6 payload run.

## Intended Topology

```text
P-GREEN phone: stock Android host on Cynthion TARGET C
P-GREEN Cynthion CONTROL: build-machine
P-GREEN Cynthion TARGET A: Dell KB216 keyboard
```

The operator was instructed to move P-GREEN from build-machine direct USB to
Cynthion TARGET C during the 90-second capture, type `asdfasdf`, hold `a`, and
then restore P-GREEN to build-machine USB after capture completion.

## Artifacts

```text
local_run_dir=/Users/ccheever/expose-build/cynthion/20260511T021328Z-p-green-stock-android-phone-side-dell-keyboard-attach
remote_run_dir=/home/ccheever/expose-build/cynthion/20260511T021328Z-p-green-stock-android-phone-side-dell-keyboard-attach
remote_pcap=/home/ccheever/expose-build/cynthion/20260511T021328Z-p-green-stock-android-phone-side-dell-keyboard-attach/p-green-stock-android-phone-side-dell-keyboard-attach.pcap
remote_summary=/home/ccheever/expose-build/cynthion/20260511T021328Z-p-green-stock-android-phone-side-dell-keyboard-attach/pcap-summary.txt
local_summary=/Users/ccheever/expose-build/cynthion/20260511T021328Z-p-green-stock-android-phone-side-dell-keyboard-attach/pcap-summary.txt
d6_audit=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-d6-audits/20260511T021600Z-stock-phone-side-cynthion-no-packets-still-incomplete-manifest-audit.txt
```

## Result

The analyzer helper completed, but the pcap contained no target packets:

```text
capture_rc=0
records=0
duration_s=0.000000000
nonzero_data_payloads=0
capture_log_first_event=Capture started at High Speed (480 Mbps)
```

Per LLP 0129, a no-packet phone-side result means the first missing milestone
is below bus traffic: wrong port/cable/timing, the phone did not see attach, no
VBUS/role change, or the target host path did not become active. It is not HID
enumeration evidence and does not prove a keyboard-layer failure.

## Post-Capture State

P-GREEN was restored to the build-machine direct USB path immediately after the
capture:

```text
63180DLCQ000AN device usb:4-2 product:mustang model:Pixel_10_Pro_XL device:mustang
fastboot: empty
```

## D6 Audit

The manifest-backed P-GREEN completion audit still fails:

```text
audit_result=FAIL_D6_INCOMPLETE
pass_count=5
gap_count=26
audit_rc=3
```

## Follow-Up: USB-C Re-Seat / Orientation

A second 90-second stock Android phone-side attach attempt changed one physical
variable: P-GREEN was moved to Cynthion TARGET C with the USB-C connection
flipped or re-seated compared with the first attempt.

```text
local_run_dir=/Users/ccheever/expose-build/cynthion/20260511T021756Z-p-green-stock-android-phone-side-dell-keyboard-attach-flip-usbc
remote_pcap=/home/ccheever/expose-build/cynthion/20260511T021756Z-p-green-stock-android-phone-side-dell-keyboard-attach-flip-usbc/p-green-stock-android-phone-side-dell-keyboard-attach-flip-usbc.pcap
changed_variable=P-GREEN USB-C orientation/reseat into Cynthion TARGET C
capture_rc=0
records=0
nonzero_data_payloads=0
capture_log_first_event=Capture started at High Speed (480 Mbps)
```

P-GREEN again returned immediately to build-machine ADB afterward:

```text
63180DLCQ000AN device usb:4-2 product:mustang model:Pixel_10_Pro_XL device:mustang
fastboot: empty
```

The follow-up D6 audit still fails:

```text
/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-d6-audits/20260511T022000Z-stock-phone-side-cynthion-flip-no-packets-still-incomplete-manifest-audit.txt
audit_result=FAIL_D6_INCOMPLETE
pass_count=5
gap_count=26
audit_rc=3
```

## Follow-Up: Analyzer Power Preserve

A third 90-second stock Android phone-side attach attempt kept the same
physical topology and changed the analyzer control setting from
`--power target-c` to `--power preserve`.

```text
local_run_dir=/Users/ccheever/expose-build/cynthion/20260511T022125Z-p-green-stock-android-phone-side-dell-keyboard-attach-power-preserve
remote_pcap=/home/ccheever/expose-build/cynthion/20260511T022125Z-p-green-stock-android-phone-side-dell-keyboard-attach-power-preserve/p-green-stock-android-phone-side-dell-keyboard-attach-power-preserve.pcap
changed_variable=analyzer power mode preserve instead of target-c
capture_rc=0
records=0
nonzero_data_payloads=0
capture_log_first_event=Capture started at High Speed (480 Mbps)
```

P-GREEN again returned immediately to build-machine ADB afterward.

The follow-up D6 audit still fails:

```text
/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-d6-audits/20260511T022400Z-stock-phone-side-cynthion-power-preserve-no-packets-still-incomplete-manifest-audit.txt
audit_result=FAIL_D6_INCOMPLETE
pass_count=5
gap_count=26
audit_rc=3
```

## Interpretation

These runs advance the phone-side Cynthion work by identifying that the first
three stock Android attach attempts produced no bus traffic: initial attach,
USB-C re-seat/orientation, and analyzer `--power preserve`. They do not
invalidate the Mac/Dell baseline, which passed immediately before them. The
next phone-side attempt should change only one remaining physical variable at a
time, such as using a different cable/adapter into TARGET C, changing attach
timing, or using a known OTG hub/adapter that stock Android already accepts.
P-GREEN should still return to build-machine ADB after each attempt.
