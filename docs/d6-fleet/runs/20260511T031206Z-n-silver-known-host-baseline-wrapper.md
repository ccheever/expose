# 20260511T031206Z N-SILVER Known-Host Baseline Wrapper

Lane: `N-SILVER`
Status: same-analyzer known-host keyboard baseline wrapper ready; no capture run

## Purpose

Prepare the N-SILVER Cynthion known-host keyboard baseline required before
interpreting HID key reports from a future phone-host capture as strong D6
input evidence. This is not a phone-host run: this Mac is the USB host, and
the Dell/known keyboard is the USB device.

## Added Tooling

```text
scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh
```

The wrapper reuses the existing Mac HID/event/Cynthion correlation helper with
the selected N-SILVER Cynthion serial:

```text
N-SILVER Cynthion analyzer serial: 2a3a4adf30c460de
N-SILVER phone serial: 00339362A000940
```

Expected physical topology before an executed capture:

```text
N-SILVER phone: direct build-machine USB / ADB, or explicitly absent only with --allow-silver-absent
N-SILVER Cynthion CONTROL: build-machine
N-SILVER Cynthion TARGET C: this Mac
N-SILVER Cynthion TARGET A: Dell KB216 or known keyboard/device
```

## Verification

Syntax:

```sh
bash -n scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh
```

Dry-run:

```sh
./scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh \
  --duration 2 \
  --label n-silver-known-host-baseline-wrapper-dry-run
```

Result:

```text
n_silver_known_host_keypress_baseline_preflight=pass
n_silver_known_host_keypress_baseline_physical_topology_verified=operator_required
mode=analyzer ... serial=2a3a4adf30c460de ...
00339362A000940 device usb:7-1 product:FroggerPro model:A069P device:FroggerPro
dry-run: compiled monitor=...
dry-run: compiled value_monitor=...
dry-run: compiled all_keyboards_monitor=...
dry-run: compiled event_monitor=...
dry-run: compiled led_keepalive=...
dry-run: would capture remote pcap=/home/ccheever/expose-build/cynthion/20260511T031206Z-n-silver-known-host-baseline-wrapper-dry-run/n-silver-known-host-baseline-wrapper-dry-run.pcap
dry-run: no Cynthion capture or monitor was started
```

Scope: this dry-run verifies software-observable readiness only. It cannot
prove that this Mac is physically on TARGET C or that the keyboard is on TARGET
A until the operator sets that topology.

## Next Command Shape

Use only when the operator has moved to the known-host topology and focused a
visible text field on this Mac:

```sh
./scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh \
  --execute \
  --label n-silver-dell-known-host-keypress-baseline
```

## D6 Consequence

This is tooling only. It does not change the latest N-SILVER D6 audit. It
creates the evidence path needed to tell whether later N-SILVER phone-host HID
reports are real keyboard reports on the same analyzer/cable path.

## Follow-Up Readiness

After hardening the wrapper to label software-only preflight scope, a
`--check-ready` run at `2026-05-11T03:20:19Z` correctly blocked because this
Mac reported a locked session:

```text
mac_console_locked=No
mac_session_screen_locked=Yes
mac_session_screen_locked_time_epoch=1778469866
mac_lock_signal_conflict=yes
ERROR: this Mac reports a locked console; unlock it and focus a visible text field before an attended capture
n_silver_known_host_keypress_baseline_ready=no
```

This lock-state block is historical and was superseded by the later software
readiness recheck below. The executed baseline still needs the operator to
focus a visible non-secure text field and set the TARGET C/TARGET A topology
from the run card.

## Neutral Serial Alias

At `2026-05-11T03:45:46Z`, the shared Mac/Cynthion correlation helper was
hardened to accept neutral `CYNTHION_SERIAL` while preserving the existing
`P_GREEN_CYNTHION_SERIAL` fallback. The N-SILVER wrapper now calls the helper
with `CYNTHION_SERIAL=2a3a4adf30c460de` instead of relying on a P-GREEN-named
environment variable.

Dry-run result:

```text
run_name=20260511T034546Z-n-silver-neutral-cynthion-serial-dry-run
cynthion_serial=2a3a4adf30c460de
mac_console_locked=Yes
mac_session_screen_locked=Yes
dry-run: compiled monitor=...
dry-run: compiled value_monitor=...
dry-run: compiled all_keyboards_monitor=...
dry-run: compiled event_monitor=...
dry-run: compiled led_keepalive=...
dry-run: no Cynthion capture or monitor was started
```

This is still tooling only. It confirms the N-SILVER wrapper can select the
right analyzer through a neutral interface. At this point the Mac lock state
was still unresolved; the later recheck below clears that software blocker.

## Software Readiness Recheck

After the Mac lock state cleared, a software-only `--check-ready` recheck at
`2026-05-11T03:56:55Z` passed:

```text
mac_console_locked=No
mac_session_screen_locked=unknown
mac_lock_signal_conflict=no
mode=analyzer ... serial=2a3a4adf30c460de ...
00339362A000940 device usb:7-1 product:FroggerPro model:A069P device:FroggerPro
n_silver_known_host_keypress_baseline_preflight=pass
n_silver_known_host_keypress_baseline_physical_topology_verified=operator_required
n_silver_known_host_keypress_baseline_ready=yes
n_silver_known_host_keypress_baseline_ready_scope=software_preflight_only
```

This clears the software lock/preflight blocker for the known-host baseline.
It still does not prove the physical TARGET C/TARGET A cable state. The next
executed baseline needs the operator to put N-SILVER directly on build-machine
ADB, this Mac on the N-SILVER Cynthion TARGET C port, the known keyboard on
TARGET A, and a visible non-secure Mac text field in focus.

## Runtime Restore Prompt

After the pass-through status check at `2026-05-11T04:21:23Z`, the wrapper was
hardened to print the post-baseline restore state at the end of any executed
capture:

```text
Leave N-SILVER Cynthion CONTROL on build-machine.
Restore N-SILVER Cynthion TARGET C to build-machine.
Restore N-SILVER phone to N-SILVER Cynthion TARGET A.
Confirm build-machine ADB sees 00339362A000940 as device before any phone-host run.
```

This is operator-error reduction only. It does not run a capture or close a D6
gate.

## Machine-Readable Topology Fields

At `2026-05-11T04:27:11Z`, the wrapper was also hardened to print the planned
capture and restore topology as machine-readable fields during preflight:

```text
n_silver_known_host_capture_topology_phone=direct_build_machine_adb
n_silver_known_host_capture_topology_control=build_machine
n_silver_known_host_capture_topology_target_c=this_mac
n_silver_known_host_capture_topology_target_a=known_keyboard
n_silver_known_host_restore_topology_phone=cynthion_target_a
n_silver_known_host_restore_topology_control=build_machine
n_silver_known_host_restore_topology_target_c=build_machine
n_silver_known_host_restore_adb_required=00339362A000940
```

A normal `--check-ready` run with label
`n-silver-known-host-topology-fields-check-ready` correctly blocked because the
Mac again reported:

```text
mac_console_locked=Yes
mac_session_screen_locked=Yes
mac_lock_signal_conflict=yes
n_silver_known_host_keypress_baseline_ready=no
```

A check-only validation with `--allow-locked` then confirmed analyzer
`2a3a4adf30c460de`, N-SILVER ADB `device` on `usb:7-1`, and the new topology
fields. This did not start a capture and does not make an attended execution
safe while the normal lock check is failing.
