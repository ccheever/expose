# 20260511T023230Z P-GREEN Stock Android Attach Wrapper

Lane: `P-GREEN`
Status: attended phone-side Cynthion wrapper ready; no phone capture run

## Purpose

Turn the next stock Android phone-side Cynthion attach attempt into one
repeatable attended command. The wrapper keeps P-GREEN stock, checks the pinned
Cynthion analyzer serial, checks P-GREEN ADB before capture, records the
changed physical variable, captures and summarizes the pcap, then requires
P-GREEN to return to build-machine ADB.

## Added Tooling

```text
scripts/run-p-green-stock-android-cynthion-keyboard-attach-attended.sh
```

The default analyzer speed is `full`, matching the known-good Mac/Dell
baseline command. In that baseline the analyzer then reported low-speed
keyboard traffic. The earlier stock Android zero-packet attempts used analyzer
speed `auto` and reported only `Capture started at High Speed (480 Mbps)`, so
the next stock Android run should not silently repeat that setting.

Follow-up hardening at `2026-05-11T02:45:52Z` added a local P-GREEN Cynthion
lock and a bounded capture wait with a 15-second grace period. This prevents
the two P-GREEN attended wrappers from claiming analyzer
`293784df30c460de` at the same time, and records `capture_wait_timeout` in the
run summary if the wait guard ever fires.

Default topology:

```text
P-GREEN phone before capture: direct build-machine USB / ADB
P-GREEN Cynthion CONTROL: build-machine
P-GREEN Cynthion TARGET A: Dell KB216 keyboard
P-GREEN Cynthion TARGET C: empty until capture_window=START
```

During `capture_window=START`, the operator moves P-GREEN from build-machine
USB to Cynthion TARGET C using the one variable named by `--changed-variable`,
types on the Dell keyboard, then moves P-GREEN back to build-machine USB after
`capture_window=END`.

## Verification

Syntax:

```sh
bash -n scripts/run-p-green-stock-android-cynthion-keyboard-attach-attended.sh
```

Readiness check:

```sh
./scripts/run-p-green-stock-android-cynthion-keyboard-attach-attended.sh \
  --check-ready \
  --changed-variable readiness-check-no-physical-change-after-fastboot-parser-fix
```

Result:

```text
p_green_stock_android_cynthion_attach_preflight=pass
p_green_stock_android_cynthion_attach_ready=yes
mode=analyzer ... serial=293784df30c460de
63180DLCQ000AN device usb:4-2 product:mustang model:Pixel_10_Pro_XL device:mustang
```

Dry-run:

```sh
./scripts/run-p-green-stock-android-cynthion-keyboard-attach-attended.sh \
  --duration 5 \
  --changed-variable dry-run-no-physical-change-after-fastboot-parser-fix
```

Result:

```text
selected analyzer bus=3 address=24 serial=293784df30c460de hardware=r1.4 protocol=1.1
supported_speeds=auto,low,full,high
dry-run: would capture speed=full (Full Speed (12 Mbps))
dry-run: start_state=0x8d stop_state=0x8c power=target-c
dry-run: no capture control request was sent
```

Lock contention fixture:

```text
ERROR: P-GREEN Cynthion local lock is already held at /Users/ccheever/expose-build/cynthion/.locks/p-green-cynthion-293784df30c460de.lock (pid=test
script=manual-lock-test)
lock_contention_rc=1
```

## Next Command Shape

Use a concrete physical variable in the command. Example:

```sh
./scripts/run-p-green-stock-android-cynthion-keyboard-attach-attended.sh \
  --execute \
  --run-audit \
  --changed-variable "different known-good USB-C OTG adapter into Cynthion TARGET C"
```

## D6 Consequence

This is tooling only. It does not change the latest D6 result. P-GREEN still
needs phone-side evidence for Expose kernel/PID1/no-stock-init, visible text,
keyboard shell input, rootfs write/readback, persistence, recovery, and
non-operator reproduction.
