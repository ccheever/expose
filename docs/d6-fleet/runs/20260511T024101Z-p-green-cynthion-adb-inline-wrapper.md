# 20260511T024101Z P-GREEN Cynthion ADB Inline Wrapper

Lane: `P-GREEN`
Status: N-SILVER-style device-mode diagnostic wrapper ready; no phone capture run

## Purpose

Prepare a P-GREEN version of the topology that recovered N-SILVER ADB through
Cynthion:

```text
Cynthion CONTROL  -> build-machine
Cynthion TARGET C -> build-machine
Cynthion TARGET A -> P-GREEN
```

This is a diagnostic branch. It tests whether P-GREEN can appear as a normal
Android USB device through the P-GREEN Cynthion inline path while the
build-machine is the USB host. It does not prove the D6 keyboard path, because
P-GREEN is not acting as the USB host in this topology.

## Added Tooling

```text
scripts/run-p-green-cynthion-adb-inline-attended.sh
```

The wrapper:

- preflights P-GREEN direct ADB before the move;
- preflights the pinned P-GREEN Cynthion analyzer serial `293784df30c460de`;
- captures pcap while the operator moves P-GREEN to Cynthion TARGET A;
- polls for P-GREEN ADB during the inline window;
- records whether the ADB USB path changed from the preflight path;
- captures a serial-pinned read-only Android property inventory if inline ADB appears;
- asks the operator to restore P-GREEN to direct build-machine USB afterward.

Follow-up hardening at `2026-05-11T02:45:52Z` added the same local P-GREEN
Cynthion lock used by the stock Android phone-host wrapper, plus a bounded
capture wait with a 15-second grace period. This prevents concurrent local
wrappers from claiming analyzer `293784df30c460de` at the same time, and the
run summary records `capture_wait_timeout` if the guard fires.

## Verification

Syntax:

```sh
bash -n scripts/run-p-green-cynthion-adb-inline-attended.sh
```

Readiness check:

```sh
./scripts/run-p-green-cynthion-adb-inline-attended.sh \
  --check-ready \
  --changed-variable readiness-check-no-physical-change
```

Result:

```text
p_green_cynthion_adb_inline_preflight=pass
p_green_cynthion_adb_inline_ready=yes
mode=analyzer ... serial=293784df30c460de
63180DLCQ000AN device usb:4-2 product:mustang model:Pixel_10_Pro_XL device:mustang
pre_usb_path=4-2
```

Dry-run:

```sh
./scripts/run-p-green-cynthion-adb-inline-attended.sh \
  --duration 5 \
  --changed-variable dry-run-no-physical-change
```

Result:

```text
selected analyzer bus=3 address=24 serial=293784df30c460de hardware=r1.4 protocol=1.1
supported_speeds=auto,low,full,high
dry-run: would capture speed=auto (automatic speed selection)
dry-run: start_state=0x01 stop_state=0x00 power=preserve
dry-run: no capture control request was sent
```

Lock contention fixture:

```text
ERROR: P-GREEN Cynthion local lock is already held at /Users/ccheever/expose-build/cynthion/.locks/p-green-cynthion-293784df30c460de.lock (pid=test
script=manual-lock-test)
lock_contention_rc=1
```

## Next Command Shape

```sh
./scripts/run-p-green-cynthion-adb-inline-attended.sh \
  --execute \
  --changed-variable "mimic N-SILVER: build-machine on CONTROL and TARGET C, P-GREEN on TARGET A"
```

## D6 Consequence

A pass here would prove the inline Cynthion/cable path can carry normal Android
device-mode traffic for P-GREEN. It would not close any D6 gate by itself. The
D6-relevant topology remains P-GREEN as USB host on Cynthion TARGET C with the
Dell keyboard on TARGET A.
