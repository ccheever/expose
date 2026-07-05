# 20260511T042430Z P-GREEN Cynthion Operator Handoff Packets

Lane: `P-GREEN`
Status: read-only handoff packets generated; no capture run

## Purpose

Generate concise operator handoff packets from live P-GREEN Cynthion readiness
evidence. This reduces the chance that the next attended move repeats the
earlier missed physical transition where P-GREEN stayed visible as direct
build-machine ADB on `usb:4-2`.

## Added Tooling

```text
scripts/print-p-green-cynthion-operator-handoff.sh
```

The script runs `scripts/check-p-green-cynthion-readiness.sh`, then writes a
Markdown handoff and summary for either:

- Diagnostic A: N-SILVER-style Android device-mode ADB through Cynthion.
- Diagnostic B: D6-relevant stock Android phone-host keyboard attach.

It is read-only. It does not start Cynthion capture, move bitstreams, run
`adb shell`, reboot, flash, or `fastboot boot`.

## Verification

Syntax:

```sh
bash -n scripts/print-p-green-cynthion-operator-handoff.sh
```

Generated Diagnostic A handoff:

```text
handoff=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T042422Z-diagnostic-A/operator-handoff.md
summary=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T042422Z-diagnostic-A/summary.txt
status=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T042422Z-diagnostic-A/readiness-status.txt
checker_rc=0
software_preflight_ready=yes
move_from=usb:4-2 sysfs=/sys/bus/usb/devices/4-2 id=18d1:4ee7 manufacturer=Google product=Pixel 10 Pro XL serial=63180DLCQ000AN speed=5000
move_to=Cynthion_TARGET_A
command=./scripts/run-p-green-cynthion-adb-inline-attended.sh --execute --countdown 20 --changed-variable "mimic N-SILVER: build-machine on CONTROL and TARGET C, P-GREEN on TARGET A"
success_signal=P-GREEN disappears from pre-capture direct USB identity and diagnostic_result=PASS_INLINE_ADB_THROUGH_CYNTHION
invalid_signal=diagnostic_result=NO_PHYSICAL_TRANSITION_OBSERVED or poll keeps showing the pre-capture direct USB identity
latest_d6_audit_result=FAIL_D6_INCOMPLETE
latest_d6_gap_count=26
```

Generated Diagnostic B handoff:

```text
handoff=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T042430Z-diagnostic-B/operator-handoff.md
summary=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T042430Z-diagnostic-B/summary.txt
status=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T042430Z-diagnostic-B/readiness-status.txt
checker_rc=0
software_preflight_ready=yes
move_from=usb:4-2 sysfs=/sys/bus/usb/devices/4-2 id=18d1:4ee7 manufacturer=Google product=Pixel 10 Pro XL serial=63180DLCQ000AN speed=5000
move_to=Cynthion_TARGET_C
command=./scripts/run-p-green-stock-android-cynthion-keyboard-attach-attended.sh --execute --run-audit --changed-variable "<one physical variable>"
success_signal=phone_host_result=PHONE_HOST_BUS_TRAFFIC_CAPTURED or any attach/reset/descriptor/configuration/interrupt-polling milestone
zero_packet_signal=phone_host_result=ZERO_PACKET_AFTER_PHONE_MOVE
invalid_signal=phone_host_result=NO_PHYSICAL_TRANSITION_OBSERVED or poll keeps showing the pre-capture direct USB identity
latest_d6_audit_result=FAIL_D6_INCOMPLETE
latest_d6_gap_count=26
```

## D6 Consequence

No D6 gate closed. The packets are operational handoff artifacts for the next
attended Cynthion move. Diagnostic B remains the D6-relevant stock Android
phone-host path; neither handoff is evidence of a completed Expose D6 boot.
