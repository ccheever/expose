# 20260511T024229Z N-SILVER User-Confirmed Pre-Capture Check

Lane: `N-SILVER`
Status: attended stock Android phone-host wrapper preflight passed; no capture run

## User-Confirmed Topology

The operator reported the current pre-capture wiring as:

```text
CONTROL: linux build machine
TARGET A: N-SILVER
TARGET C: linux build machine
```

This is the stable ADB/device-mode pass-through topology, not the phone-host
keyboard topology.

## Check

Command:

```sh
./scripts/run-n-silver-stock-android-cynthion-keyboard-attach-attended.sh \
  --check-ready \
  --changed-variable user-confirmed-precapture-topology-control-build-targeta-nsilver-targetc-build
```

Result:

```text
n_silver_stock_android_cynthion_attach_preflight=pass
n_silver_stock_android_cynthion_attach_ready=yes
mode=analyzer ... serial=2a3a4adf30c460de ... protocol=1 ...
00339362A000940 device usb:7-1 product:FroggerPro model:A069P device:FroggerPro
```

## Consequence

No physical capture was started. The next attended phone-host attempt can use
the wrapper, but the operator should move cables only after the wrapper prints
`capture_window=START`.

The phone-host attach can prove stock Android attach/enumeration milestones
through the N-SILVER Cynthion. If it reaches HID key-report interpretation, the
same N-SILVER analyzer still needs a known-host known-keyboard baseline before
using those reports as strong D6 input evidence.

## Final Remote State

A read-only checker run on `build-machine` at `2026-05-11T02:48:24Z` confirmed
the current bench state:

```text
silver_adb_state=device
lowlevel_usb_relevant_present=yes
lowlevel_usb_relevant_first=7-1 bus=7 dev=19 vid=18d1 pid=4e11 serial=00339362A000940 manufacturer=Nothing product=KERA-QRD_SN:8F7A15E3
cynthion_present=yes
cynthion_line=mode=analyzer bus=5 address=94 serial=2a3a4adf30c460de product=- hardware=r1.4 interface=0 alt=0 protocol=1 endpoint=0x81
cynthion_capture_dry_run_exit_code=0
cynthion_aux_dry_run_exit_code=0
cynthion_dry_run_guarded=yes
lane_status=TRANSPORT_ADB_VISIBLE_PASSIVE_INVENTORY_REQUIRED
d6_audit_result=FAIL_D6_INCOMPLETE
```

The same topology should be checked from `build-machine`; a local Mac checker
invocation does not see the build-machine-attached phone or Cynthion and is not
the bench truth for this wiring.
