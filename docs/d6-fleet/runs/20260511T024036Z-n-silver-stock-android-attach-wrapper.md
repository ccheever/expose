# 20260511T024036Z N-SILVER Stock Android Attach Wrapper

Lane: `N-SILVER`
Status: attended phone-host Cynthion wrapper ready; no phone capture run

## Purpose

Prepare the first N-SILVER stock Android phone-host Cynthion keyboard attach
attempt without moving cables now. The wrapper checks the current ADB
pass-through topology, checks the selected N-SILVER Cynthion analyzer protocol,
records the one changed physical variable, captures and summarizes a pcap only
when `--execute` is supplied, and then requires N-SILVER to return to the
current build-machine ADB pass-through topology.

## Added Tooling

```text
scripts/run-n-silver-stock-android-cynthion-keyboard-attach-attended.sh
```

Default topology before capture:

```text
Cynthion CONTROL: build-machine
Cynthion TARGET C: build-machine ADB host cable
Cynthion TARGET A: N-SILVER, visible as build-machine ADB
```

During `capture_window=START`, the operator leaves CONTROL alone, moves
N-SILVER from TARGET A to TARGET C, puts the known keyboard/device on TARGET A,
types on the keyboard, and then restores the ADB pass-through after
`capture_window=END`:

```text
CONTROL -> build-machine
TARGET C -> build-machine
TARGET A -> N-SILVER
```

## Verification

Syntax:

```sh
bash -n scripts/run-n-silver-stock-android-cynthion-keyboard-attach-attended.sh
```

Readiness check:

```sh
./scripts/run-n-silver-stock-android-cynthion-keyboard-attach-attended.sh \
  --check-ready \
  --changed-variable readiness-check-no-physical-change
```

Result:

```text
n_silver_stock_android_cynthion_attach_preflight=pass
n_silver_stock_android_cynthion_attach_ready=yes
mode=analyzer ... serial=2a3a4adf30c460de ... protocol=1 ...
00339362A000940 device usb:7-1 product:FroggerPro model:A069P device:FroggerPro
```

Dry-run:

```sh
./scripts/run-n-silver-stock-android-cynthion-keyboard-attach-attended.sh \
  --duration 5 \
  --changed-variable dry-run-no-physical-change
```

Result:

```text
selected analyzer bus=5 address=94 serial=2a3a4adf30c460de hardware=r1.4 protocol=1.1
supported_speeds=auto,low,full,high
dry-run: would capture speed=full (Full Speed (12 Mbps))
dry-run: start_state=0x8d stop_state=0x8c power=target-c
dry-run: no capture control request was sent
dry-run: no capture was started
```

Follow-up readiness with the operator-confirmed pre-capture topology also
passed at `2026-05-11T02:42:29Z`; see
`docs/d6-fleet/runs/20260511T024229Z-n-silver-user-confirmed-precapture-check.md`.

## Next Command Shape

Use a concrete physical variable and run only when the operator is physically
present:

```sh
./scripts/run-n-silver-stock-android-cynthion-keyboard-attach-attended.sh \
  --execute \
  --run-audit \
  --changed-variable "known keyboard directly on TARGET A, N-SILVER moved to TARGET C"
```

## D6 Consequence

This is tooling only. It does not change the latest D6 result. N-SILVER still
needs Expose kernel/PID1/no-stock-init proof, visible built-in display text,
keyboard shell input, rootfs write/readback, persistence, recovery, and
non-operator reproduction.
