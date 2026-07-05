# P-GREEN Diagnostic A Start Guard Documentation

Time: 2026-05-11T06:21:34Z
Lane: P-GREEN
Mode: documentation-only; no capture, phone command, flash, reboot, or cable
move.

## Summary

Clarified the operator-facing P-GREEN run card so `software_preflight_ready=yes`
is not confused with physical topology confirmation.

The next Diagnostic A run is only meaningful if all of these are true before
the wrapper is executed:

```text
Cynthion CONTROL  -> Linux build-machine
Cynthion TARGET C -> Linux build-machine
Cynthion TARGET A -> empty
P-GREEN           -> direct Linux build-machine USB / ADB
```

The guarded wrapper still prevents accidental execution without
`--confirm-topology p-green-diagnostic-a-topology-ready`, but the guard token is
only valid after the physical wiring has actually been checked. After the
wrapper starts capture and prints `capture_window=START`, the operator moves
the exact direct P-GREEN cable identified as `usb:4-2` to Cynthion TARGET A.

This does not change D6 status. P-GREEN remains blocked on attended physical
topology confirmation before the next Cynthion capture.
