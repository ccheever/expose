# 20260504T093331Z N-SILVER Passive Inventory

Lane: N-SILVER
Attention: unattended
Status: completed
Classification: passive transport inventory; no display probe

## Purpose

Confirm Silver transport state while the board allowed only a serial-pinned
passive inventory. This was not a display experiment and did not use fastboot,
reboot, display sysfs/debugfs reads, or any write path.

## Claims And Locks

Board claims were taken at `2026-05-04T09:33:31Z` and released at
`2026-05-04T09:34:20Z`:

- `build-machine-adb-server`
- `build-machine-usb-silver`

Matching filesystem locks were created under
`~/.expose/d6-fleet/locks/` for the same two resources and removed after the
post-run board update.

No `build-machine-fastboot`, destructive-write, operator, powered-hub, or
display-resource claim was used.

## Command Scope

The only phone-facing command path was serial-pinned ADB on `build-machine`
for serial `00339362A000940`:

```sh
adb -s 00339362A000940 get-state
adb -s 00339362A000940 shell getprop/uname passive inventory
```

## Result

The passive inventory completed:

```text
timestamp_utc=2026-05-04T09:34:09Z
host=ccheever-minisforum-AI-Series
serial=00339362A000940
adb_get_state=device
ro.serialno=00339362A000940
ro.product.device=FroggerPro
ro.product.model=A069P
ro.product.name=FroggerPro
ro.boot.slot_suffix=_a
ro.boot.verifiedbootstate=orange
sys.boot_completed=1
ro.build.fingerprint=Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys
uname=Linux localhost 6.6.92-android15-8-g3637f4904cf5-ab13944661-4k #1 SMP PREEMPT Sat Aug 16 00:04:49 UTC 2025 aarch64 Toybox
passive_inventory_done
```

## Interpretation

Silver is currently reachable as stock Android over serial-pinned ADB on
`build-machine`, with slot `_a`, product `FroggerPro`, model `A069P`, orange
verified boot, and Android boot-completed.

This only updates transport confidence. It does not reopen any display probe
branch and does not change the RM69260 blocker: the known first-frame 120 path
still needs a source-backed side effect below accepted KMS/DSI/vblank/frame
event delivery before another Silver display run is justified.

## Next

Keep N-SILVER source-only. If transport needs another check later, repeat only
a serial-pinned passive inventory after a fresh board claim and locks.
