# 20260511T034245Z P-GREEN Cynthion Transition Guard Hardening

Lane: `P-GREEN`
Status: wrapper hardening complete; no capture run

## Purpose

Prevent the next attended P-GREEN Cynthion run from confusing a missed cable
move with a USB result. The previous Diagnostic A executes never observed
P-GREEN leaving direct build-machine ADB path `usb:4-2`, yet the raw summary
looked like another zero-packet capture. The wrappers now record the physical
transition explicitly.

## Changes

Updated:

```text
scripts/run-p-green-cynthion-adb-inline-attended.sh
scripts/run-p-green-stock-android-cynthion-keyboard-attach-attended.sh
```

The inline ADB diagnostic wrapper now:

- prints live `inline_poll_status=still_direct_adb` hints while P-GREEN remains
  on the pre-capture direct USB path;
- records `physical_transition_observed`, `last_capture_adb_line`, and
  `last_capture_usb_path` in the run summary;
- classifies a missed move as `diagnostic_result=NO_PHYSICAL_TRANSITION_OBSERVED`
  instead of generic `ZERO_PACKET_NO_INLINE_ADB`;
- exits nonzero for `NO_PHYSICAL_TRANSITION_OBSERVED`.

The D6-relevant stock Android phone-host wrapper now:

- records a capture-window ADB poll log at `capture-adb-poll.log`;
- prints live `phone_host_poll_status=still_direct_adb` hints while P-GREEN
  remains on direct build-machine USB;
- records `physical_transition_observed`, `last_capture_adb_line`, and
  `last_capture_usb_path` in the run summary;
- emits `phone_host_result=NO_PHYSICAL_TRANSITION_OBSERVED` when the phone never
  leaves direct ADB, or `phone_host_result=ZERO_PACKET_AFTER_PHONE_MOVE` when the
  physical transition happened but Cynthion still captured zero packets;
- exits nonzero only for the missed-transition case, while preserving zero-packet
  phone-move attempts as evidence.

## Verification

Syntax:

```sh
bash -n scripts/run-p-green-cynthion-adb-inline-attended.sh
bash -n scripts/run-p-green-stock-android-cynthion-keyboard-attach-attended.sh
```

Readiness checks:

```text
20260511T034215Z-p-green-cynthion-adb-inline-device-mode
p_green_cynthion_adb_inline_preflight=pass
p_green_cynthion_adb_inline_ready=yes
pre_usb_path=4-2

20260511T034225Z-p-green-stock-android-phone-side-dell-keyboard-attach
p_green_stock_android_cynthion_attach_preflight=pass
p_green_stock_android_cynthion_attach_ready=yes
pre_usb_path=4-2
```

Dry-runs:

```text
20260511T034231Z-p-green-cynthion-adb-inline-device-mode
dry-run: no capture control request was sent
dry-run: no capture was started

20260511T034236Z-p-green-stock-android-phone-side-dell-keyboard-attach
dry-run: no capture control request was sent
dry-run: no capture was started
```

Final readiness checker:

```text
status_file=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-readiness/p-green-cynthion-readiness-20260511T035725Z.txt
p_green_adb_state=device
p_green_adb_usb_path=4-2
p_green_cynthion_present=yes
local_cynthion_lock_present=no
latest_d6_audit_result=FAIL_D6_INCOMPLETE
latest_d6_gap_count=26
diagnostic_a_preflight_ready=yes
diagnostic_a_command=./scripts/run-p-green-cynthion-adb-inline-attended.sh --execute --countdown 20 --changed-variable "mimic N-SILVER: build-machine on CONTROL and TARGET C, P-GREEN on TARGET A"
```

Fresh D6 audit after the tooling-only hardening:

```text
audit=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-d6-audits/20260511T034300Z-transition-guard-hardening-still-incomplete-manifest-audit.txt
audit_result=FAIL_D6_INCOMPLETE
pass_count=5
gap_count=26
d6_completion_audit_status=FAIL
```

## D6 Consequence

No D6 gate closed. The hardening improves the next attended run's evidentiary
value: future zero-packet captures can be separated into "no physical phone
move happened" versus "the phone moved and still produced no observable bus
traffic."
