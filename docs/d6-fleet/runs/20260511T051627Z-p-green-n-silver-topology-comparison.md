# P-GREEN / N-SILVER Topology Comparison

Time: 2026-05-11T05:16:27Z
Lane: P-GREEN
Mode: documentation-only; no capture, phone command, flash, reboot, or cable move.

## Question

The operator asked why N-SILVER was set up with the Linux build machine connected
to both Cynthion CONTROL and TARGET C, what advantage that gives, and whether
P-GREEN should mimic it.

## Answer

The N-SILVER topology is an Android device-mode diagnostic:

```text
Cynthion CONTROL  -> Linux build-machine
Cynthion TARGET C -> Linux build-machine
Cynthion TARGET A -> phone
```

In that topology, Linux is the USB host on the target link, and the phone is the
USB device. The advantage is observability: the same build machine can drive the
Cynthion capture and also see normal Linux USB host evidence such as ADB
enumeration, direct disconnect/reconnect timing, and host-side USB logs.

P-GREEN's D6-relevant topology is the inverse role:

```text
Cynthion CONTROL  -> Linux build-machine
Cynthion TARGET C -> P-GREEN
Cynthion TARGET A -> Dell KB216 keyboard
```

There, P-GREEN is the USB host and the keyboard is the device. That is the path
that can become D6 keyboard evidence, but it is harder to diagnose because stock
Android phone-host role, VBUS, and attach behavior are less visible from the
control host. The first P-GREEN stock Android phone-host attempts produced
zero-packet captures, so the current blocker is still below HID and below normal
enumeration.

## Consequence

Mimicking N-SILVER for P-GREEN is useful as Diagnostic A, not as D6 proof. A
pass would show that P-GREEN can carry normal Android device-mode ADB through
the P-GREEN Cynthion inline path. That would narrow the remaining P-GREEN
problem toward phone-host Type-C/VBUS/role/attach behavior. A failure, if the
wrapper observes the physical move, would point back at a more basic Cynthion,
cable, or target-port issue.

The D6-relevant run remains Diagnostic B: P-GREEN on TARGET C as the USB host
and the Dell keyboard on TARGET A as the USB device.

## Next Operator Step

Recommended next diagnostic remains Diagnostic A only if we want to isolate the
N-SILVER-style device-mode path first:

```text
Cynthion CONTROL  -> Linux build-machine
Cynthion TARGET C -> Linux build-machine
Cynthion TARGET A -> empty
P-GREEN           -> direct Linux build-machine USB / ADB
```

After that physical pre-state is confirmed, run:

```sh
./scripts/run-p-green-cynthion-adb-inline-attended.sh \
  --execute \
  --confirm-topology p-green-diagnostic-a-topology-ready \
  --countdown 20 \
  --changed-variable "mimic N-SILVER: build-machine on CONTROL and TARGET C, P-GREEN on TARGET A"
```

Move the exact P-GREEN direct cable identified as `usb:4-2` /
`/sys/bus/usb/devices/4-2` / `Google Pixel 10 Pro XL` / serial
`63180DLCQ000AN` to Cynthion TARGET A only after `capture_window=START`, then
restore P-GREEN to direct build-machine USB/ADB after `capture_window=END`.
