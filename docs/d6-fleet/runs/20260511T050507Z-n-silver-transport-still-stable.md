# 20260511T050507Z N-SILVER Transport Still Stable

Lane: `N-SILVER`
Result: read-only build-machine transport remains stable while the known-host
baseline is blocked by Mac lock

## Purpose

Confirm that the phone side stayed healthy while the current attended blocker
is local Mac unlock/focus for the known-host baseline.

## Evidence

Build-machine read-only ADB/fastboot status at `2026-05-11T05:05:07Z`:

```text
List of devices attached
00339362A000940        device usb:7-1 product:FroggerPro model:A069P device:FroggerPro transport_id:40
63180DLCQ000AN         device usb:4-2 product:mustang model:Pixel_10_Pro_XL device:mustang transport_id:38
```

`fastboot devices` had no rows.

Corrected Cynthion list, using the local selected-runner script streamed over
SSH:

```text
mode=analyzer vendor=1d50 product_id=615b bus=3 address=24 serial=293784df30c460de product=-
mode=analyzer vendor=1d50 product_id=615b bus=5 address=94 serial=2a3a4adf30c460de product=-
```

No active N-SILVER watcher/run processes were found; the only `pgrep` hit was
the `pgrep` command itself.

An initial ad hoc Cynthion list attempted to read
`/home/ccheever/expose/scripts/cynthion-run-selected.py` on build-machine and
failed because that path is not present there. The corrected check used the
same pattern as the wrappers: stream the local script into remote `python -`.

## Consequence

The phone-side transport remains good: N-SILVER is still ADB `device`, not
fastboot, and the N-SILVER analyzer is still in analyzer mode. This does not
advance D6 by itself. The live blocker remains Mac lock/focus and known-host
physical topology before the same-analyzer keyboard baseline can run.
