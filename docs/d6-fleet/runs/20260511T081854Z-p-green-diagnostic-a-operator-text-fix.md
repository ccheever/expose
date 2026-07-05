# P-GREEN Diagnostic A Operator Text Fix

Time: 2026-05-11T08:18:54Z
Lane: P-GREEN
Agent: Codex P-GREEN
Result: stale Diagnostic A dry-run prompt fixed; no capture run

## Issue

The Diagnostic A wrapper's help text already described the guarded sequence
correctly:

```text
TARGET A empty until capture_window=START
```

However, a non-execute dry-run still printed this stale line:

```text
dry-run: operator should set topology: CONTROL build-machine, TARGET C build-machine, TARGET A P-GREEN
```

That contradicted the run card and could cause P-GREEN to be moved before the
capture had started.

## Fix

Updated `scripts/run-p-green-cynthion-adb-inline-attended.sh` so the dry-run
prints the pre-capture topology and the later move as separate facts:

```text
dry-run: pre-capture topology: CONTROL build-machine, TARGET C build-machine, TARGET A empty, P-GREEN direct build-machine USB/ADB
dry-run: move P-GREEN to Cynthion TARGET A only after capture_window=START
```

The run summary also now records:

```text
pre_capture_topology=CONTROL build-machine; TARGET C build-machine; TARGET A empty; P-GREEN direct build-machine USB/ADB
capture_move=after capture_window=START move P-GREEN to Cynthion TARGET A
topology=CONTROL build-machine; TARGET C build-machine; TARGET A P-GREEN after capture_window_START
```

The execute path now also prints the pre-capture topology before the countdown:

```text
Pre-capture topology: CONTROL build-machine; TARGET C build-machine; TARGET A empty; P-GREEN direct build-machine USB/ADB.
Do not move P-GREEN before capture_window=START.
```

Added `scripts/test-p-green-diagnostic-a-operator-text.sh` to statically check
that the wrapper keeps the pre-capture topology and move timing explicit and
does not reintroduce the stale dry-run line.

## Validation

```text
bash -n scripts/run-p-green-cynthion-adb-inline-attended.sh scripts/test-p-green-diagnostic-a-operator-text.sh
./scripts/test-p-green-diagnostic-a-operator-text.sh
./scripts/run-p-green-cynthion-adb-inline-attended.sh --countdown 1 --changed-variable "dry-run after Diagnostic A operator text fix"
./scripts/run-p-green-cynthion-adb-inline-attended.sh --countdown 1 --changed-variable "dry-run after execute prompt pre-capture text fix"
./scripts/test-p-green-cynthion-wrapper-guards.sh
```

Results:

```text
PASS p-green-diagnostic-a-operator-text
PASS p-green-cynthion-wrapper-guards
```

The corrected dry-run selected analyzer `293784df30c460de`, confirmed
P-GREEN direct ADB on `usb:4-2`, and did not start capture.

Follow-up process and lock checks found no stale P-GREEN/Cynthion/Packetry
helper and no local Cynthion lock files.

## Consequence

This reduces operator ambiguity before the next attended Diagnostic A run. It
does not change D6 status and does not prove keyboard input. The next required
human step is still to confirm:

```text
Cynthion CONTROL  -> Linux build-machine
Cynthion TARGET C -> Linux build-machine
Cynthion TARGET A -> empty
P-GREEN           -> direct Linux build-machine USB / ADB
```

No capture, phone command, Cynthion mode switch, reboot, flash, rootfs write,
or cable move was run.
