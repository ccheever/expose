# P-GREEN Live Handoff Refresh

Time: 2026-05-11T04:55:41Z

## Result

Read-only readiness and operator handoff packets were refreshed after the
N-SILVER topology comparison. No capture, phone command, flash, reboot, or
cable move was run.

P-GREEN remains direct on the Linux build machine as ADB `device` at
`usb:4-2`. The direct USB identity to move is:

```text
usb:4-2 sysfs=/sys/bus/usb/devices/4-2 id=18d1:4ee7 manufacturer=Google product=Pixel 10 Pro XL serial=63180DLCQ000AN speed=5000
```

The selected P-GREEN Cynthion analyzer remains present:

```text
serial=293784df30c460de mode=analyzer
```

Both software preflights are ready:

```text
diagnostic_a_preflight_ready=yes
diagnostic_b_preflight_ready=yes
diagnostic_a_lane_status=READY_FOR_OPERATOR_CONFIRMED_P_GREEN_CYNTHION_DIAGNOSTIC_A
diagnostic_b_lane_status=READY_FOR_OPERATOR_CONFIRMED_P_GREEN_CYNTHION_DIAGNOSTIC_B
latest_d6_audit_result=FAIL_D6_INCOMPLETE
latest_d6_gap_count=25
```

## Artifacts

- Readiness:
  `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-readiness/p-green-cynthion-readiness-20260511T045541Z.txt`
- Diagnostic A handoff:
  `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T045541Z-diagnostic-A/operator-handoff.md`
- Diagnostic B handoff:
  `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T045541Z-diagnostic-B/operator-handoff.md`

## Consequence

Diagnostic A is the recommended next attended step if we want to mimic
N-SILVER first. It would prove or disprove normal Android device-mode ADB
through the P-GREEN Cynthion inline path. It is useful isolation evidence, but
it is not D6 keyboard proof because P-GREEN is the USB device in that topology.

Diagnostic B remains the D6-relevant stock Android phone-host keyboard path.
It should be run after choosing one physical variable to change and confirming
the pre-capture topology.
