# P-GREEN Cynthion Run Card

Updated: 2026-05-11T08:32:30Z

Use this when physically moving P-GREEN around the P-GREEN Cynthion. P-GREEN
serial is `63180DLCQ000AN`. P-GREEN Cynthion analyzer serial is
`293784df30c460de`.

## Current Known Facts

- The Mac/Dell known-host baseline passed on 2026-05-11T02:07Z.
- The first three stock Android phone-host attempts captured zero packets.
- Fresh D6 audit with the reviewed P-GREEN rootfs bundle copied locally is
  still `FAIL_D6_INCOMPLETE`, now with `pass_count=6` and `gap_count=25`:
  `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-d6-audits/20260511T080120Z-current-cynthion-handoff-still-incomplete-pgreen-objective-audit.txt`.
- Diagnostic A executes at 2026-05-11T03:10Z, 2026-05-11T03:12Z, and
  2026-05-11T08:30Z did not observe P-GREEN leaving direct build-machine ADB
  path `usb:4-2`; treat those as missed physical-transition attempts, not as
  proof that the inline Cynthion path failed.
- Both attended wrappers now record `physical_transition_observed` during the
  capture window. A missed P-GREEN move is classified as
  `NO_PHYSICAL_TRANSITION_OBSERVED` rather than as a USB failure.
- Both attended wrappers launch the capture process before printing
  `capture_window=START`; move the P-GREEN cable only after that line appears.
- Both attended wrappers require an explicit `--confirm-topology` token with
  `--execute`, so a capture cannot start until the operator has confirmed the
  pre-capture wiring.
- Treat `diagnostic_a_preflight_ready=yes` and `diagnostic_b_preflight_ready=yes`
  as software readiness only. They do not mean the bench is physically wired.
  The topology confirmation token is valid only after the listed CONTROL,
  TARGET C, TARGET A, and P-GREEN cable states have actually been checked.
- The N-SILVER-style topology is useful because Linux is both the Cynthion
  control host and the USB host on TARGET C. That gives host-side ADB and USB
  observability for an Android device-mode pass-through test. It is still the
  inverse role from D6, where P-GREEN must be the USB host for a keyboard.
- Read-only readiness checker:
  `scripts/check-p-green-cynthion-readiness.sh`.
- Read-only operator handoff generator:
  `scripts/print-p-green-cynthion-operator-handoff.sh`.
- Read-only compact handoff status:
  `scripts/summarize-p-green-cynthion-handoff-status.sh`.
- The latest generated handoff packets are:
  `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T082532Z-diagnostic-A/operator-handoff.md`
  and
  `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T082540Z-diagnostic-B/operator-handoff.md`.
- P-GREEN should stay stock Android and direct on build-machine ADB unless a
  wrapper is actively running and asks for a move.
- Current direct P-GREEN data path on the build machine:
  `usb:4-2`, `/sys/bus/usb/devices/4-2`, `18d1:4ee7`,
  `Google Pixel 10 Pro XL`, serial `63180DLCQ000AN`, speed `5000`.

## Diagnostic A: Mimic N-SILVER Device Mode

Purpose: prove whether normal Android device-mode ADB can pass through the
P-GREEN Cynthion inline path.

This mimics the N-SILVER advantage: Linux is both the Cynthion control host and
the USB host on TARGET C, so a pass can be checked with normal Linux ADB/USB
signals. This is not D6 keyboard proof because P-GREEN is acting as the USB
device, not as the USB host for the Dell keyboard.

Pre-capture cable state:

```text
Cynthion CONTROL  -> Linux build-machine
Cynthion TARGET C -> Linux build-machine
Cynthion TARGET A -> empty
P-GREEN           -> direct Linux build-machine USB / ADB
```

Do not start the command until the operator has confirmed that exact physical
state. In particular, P-GREEN stays on direct Linux build-machine USB/ADB until
the wrapper is already running and prints `capture_window=START`.

Command:

```sh
./scripts/run-p-green-cynthion-adb-inline-attended.sh \
  --execute \
  --confirm-topology p-green-diagnostic-a-topology-ready \
  --countdown 20 \
  --changed-variable "Diagnostic A: pre-capture TARGET A empty; move P-GREEN to TARGET A after capture_window=START"
```

Handoff packet:

```sh
./scripts/print-p-green-cynthion-operator-handoff.sh --diagnostic A
```

Readiness check:

```sh
./scripts/check-p-green-cynthion-readiness.sh
```

Latest verified status:

```text
diagnostic_a_preflight_ready=yes
diagnostic_a_preflight_scope=software_only
diagnostic_a_physical_topology_confirmed=no
diagnostic_a_execute_confirm_required=p-green-diagnostic-a-topology-ready
lane_status=READY_FOR_OPERATOR_CONFIRMED_P_GREEN_CYNTHION_DIAGNOSTIC_A
status_file=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T082532Z-diagnostic-A/readiness-status.txt
```

When the wrapper prints `capture_window=START`, move:

```text
P-GREEN direct build-machine data cable out
P-GREEN -> Cynthion TARGET A only
```

The wrapper must observe P-GREEN disappear from the pre-capture direct USB path
before an inline ADB result is meaningful. The direct cable is currently the
one the build machine reports as `usb:4-2` /
`/sys/bus/usb/devices/4-2` / `Google Pixel 10 Pro XL` /
serial `63180DLCQ000AN`. If the poll log keeps showing `usb:4-2`, the wrong
cable moved or no move occurred.

When the wrapper prints `capture_window=END`, restore:

```text
P-GREEN -> direct Linux build-machine USB / ADB
```

Useful result:

```text
diagnostic_result=PASS_INLINE_ADB_THROUGH_CYNTHION
```

Meaning: the P-GREEN inline Cynthion/cable path can carry normal Android
device-mode traffic. This narrows the phone-host keyboard zero-packet blocker
toward Type-C role/VBUS/host attach behavior.

Invalid result:

```text
diagnostic_result=NO_PHYSICAL_TRANSITION_OBSERVED
```

Meaning: P-GREEN stayed on direct build-machine ADB during the capture window.
Repeat only after positively identifying the actual P-GREEN data cable that
Linux reports as `usb:4-2`, then confirming that cable physically moves.

## Diagnostic B: D6-Relevant Stock Android Phone Host

Purpose: see whether P-GREEN stock Android, as USB host, produces any bus
milestone toward the Dell keyboard.

Pre-capture cable state:

```text
Cynthion CONTROL  -> Linux build-machine
Cynthion TARGET A -> Dell KB216 keyboard
Cynthion TARGET C -> empty
P-GREEN           -> direct Linux build-machine USB / ADB
```

Command shape:

```sh
./scripts/run-p-green-stock-android-cynthion-keyboard-attach-attended.sh \
  --execute \
  --confirm-topology p-green-diagnostic-b-topology-ready \
  --run-audit \
  --changed-variable "<one physical variable>"
```

Handoff packet:

```sh
./scripts/print-p-green-cynthion-operator-handoff.sh --diagnostic B
```

Latest verified status:

```text
diagnostic_b_preflight_ready=yes
diagnostic_b_preflight_scope=software_only
diagnostic_b_physical_topology_confirmed=no
diagnostic_b_execute_confirm_required=p-green-diagnostic-b-topology-ready
diagnostic_b_operator_confirm_required=CONTROL_to_build_machine,TARGET_A_Dell_KB216,TARGET_C_empty,P_GREEN_direct_build_machine_ADB
status_file=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/20260511T082540Z-diagnostic-B/readiness-status.txt
```

When the wrapper prints `capture_window=START`, move:

```text
P-GREEN direct build-machine data cable out
P-GREEN -> Cynthion TARGET C only
```

Then type on the Dell keyboard:

```text
asdfasdf
hold a for about three seconds
```

When the wrapper prints `capture_window=END`, restore:

```text
P-GREEN -> direct Linux build-machine USB / ADB
```

Useful result: any nonzero phone-host bus milestone, such as attach/reset,
descriptor requests, configuration, interrupt polling, or key reports.

The wrapper records `phone_host_result`. Interpret values as:

```text
PHONE_HOST_BUS_TRAFFIC_CAPTURED       useful phone-host evidence
ZERO_PACKET_AFTER_PHONE_MOVE          phone moved, but no bus packets captured
NO_PHYSICAL_TRANSITION_OBSERVED       invalid for phone-host diagnosis
```

## Stop Conditions

- Wrong Cynthion serial selected.
- P-GREEN does not return to direct build-machine ADB after a run.
- A wrapper reports `capture_wait_timeout=yes`.
- A run tries to use a custom phone image before stock Android attach behavior
  is understood.
- Someone proposes counting device-mode ADB-through-Cynthion as D6 keyboard
  proof.
