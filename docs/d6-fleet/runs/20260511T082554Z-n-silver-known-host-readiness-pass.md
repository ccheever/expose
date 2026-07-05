# 20260511T082554Z N-SILVER Known-Host Readiness Pass

Lane: `N-SILVER`
Result: known-host baseline readiness passed; capture not yet started

## Context

The operator reported that N-SILVER and the N-SILVER Cynthion had been
configured to the requested known-host topology:

```text
N-SILVER phone     -> direct USB to linux build machine
Cynthion CONTROL   -> linux build machine
Cynthion TARGET C  -> this Mac
Cynthion TARGET A  -> known USB keyboard
```

The first safe readiness check stopped before capture because the selected
N-SILVER Cynthion was in Apollo Debugger mode:

```text
mode=analyzer vendor=1d50 product_id=615b bus=3 address=24 serial=293784df30c460de product=-
mode=apollo vendor=1d50 product_id=615c bus=7 address=23 serial=ZQOKKKKMGJJVCIBAEA3FSOQN74 product=Apollo Debugger
ERROR: N-SILVER Cynthion 2a3a4adf30c460de is not visible in analyzer mode
```

Restored the analyzer bitstream on only the N-SILVER Cynthion hardware serial:

```sh
ssh build-machine '/home/ccheever/expose-build/tools/cynthion-venv/bin/python \
  /home/ccheever/projects/expose/scripts/cynthion-run-selected.py \
  run analyzer --hardware-serial ZQOKKKKMGJJVCIBAEA3FSOQN74 --execute'
```

Result:

```text
using existing Apollo Debugger bus=7 address=23 serial=ZQOKKKKMGJJVCIBAEA3FSOQN74
ran analyzer on selected Cynthion
```

## Readiness Check

Command:

```sh
./scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh \
  --check-ready \
  --label n-silver-known-host-pre-execute-ready
```

Important output:

```text
mac_console_locked=No
mac_session_screen_locked=unknown
mac_console_user=ccheever
mac_frontmost_app=cmux
mac_lock_signal_conflict=no
mode=analyzer vendor=1d50 product_id=615b bus=3 address=24 serial=293784df30c460de product=-
mode=analyzer vendor=1d50 product_id=615b bus=7 address=24 serial=2a3a4adf30c460de product=-
00339362A000940        device usb:5-1 product:FroggerPro model:A069P device:FroggerPro transport_id:41
n_silver_known_host_keypress_baseline_preflight=pass
n_silver_known_host_capture_topology_phone=direct_build_machine_adb
n_silver_known_host_capture_topology_control=build_machine
n_silver_known_host_capture_topology_target_c=this_mac
n_silver_known_host_capture_topology_target_a=known_keyboard
n_silver_known_host_keypress_baseline_ready=yes
n_silver_known_host_keypress_baseline_ready_scope=software_preflight_only
```

## Next Operator Step

Before execute, the operator must verify that the known keyboard on TARGET A
types into the focused non-secure Mac text field, then clear the field.

When the operator says `go`, run the guarded capture:

```sh
./scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh \
  --execute \
  --confirm-topology n-silver-known-host-topology-ready \
  --label n-silver-dell-known-host-keypress-baseline
```

During the capture window, type `asdfasdf`, then hold `a` for about three
seconds.

No known-host capture has run yet. This readiness pass is still not D6 proof.
