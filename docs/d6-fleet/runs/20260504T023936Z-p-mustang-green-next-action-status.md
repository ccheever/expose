# 20260504T023936Z P-MUSTANG Green Next-Action Status

Lane: `P-MUSTANG`
Attention: unattended
Status: blocked, no phone run
Classification: read-only watcher/status observability

## Purpose

Make the P-MUSTANG combined status path carry the exact Green-side operator
action that currently blocks Porcelain replication. This keeps
`latest-progress.txt` useful during unattended polling without changing
P-GREEN's own lane scripts.

No phone payload was started. No flash, reboot, or probe command was added.

## Change

`scripts/check-p-mustang-lane-status.sh` now derives:

```text
green_next_operator_action
```

from the Green lane status consumed by P-MUSTANG. The current blocked mapping
is:

```text
BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
  -> enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader
```

`scripts/watch-p-mustang-lane-status.sh` now prints that field, includes it in
`progress.txt`, writes it in final summaries, and exposes it to the optional
status-change hook as:

```text
P_MUSTANG_GREEN_NEXT_OPERATOR_ACTION
```

## Verification

Syntax and whitespace:

```sh
bash -n scripts/check-p-mustang-lane-status.sh
bash -n scripts/watch-p-mustang-lane-status.sh
git diff --check -- scripts/check-p-mustang-lane-status.sh scripts/watch-p-mustang-lane-status.sh
```

Build-machine live check after syncing commit `cd27fd3`:

```sh
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && \
  git fetch --quiet origin main && \
  git reset --hard --quiet origin/main && \
  ./scripts/watch-p-mustang-lane-status.sh --check-device --interval-seconds 0 --max-iterations 1'
```

Result:

```text
WATCH_RC=3
lane_status=BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
green_lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
green_next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader
green_recapture_result=DRY_RUN_USB_ONLY
green_qualification_result=DRY_RUN_BLOCKED_USB_ONLY
green_max77759_result=BLOCKED_GATES_INCOMPLETE
intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
```

`latest-progress.txt` also contains:

```text
watcher_started_utc=20260504T023928Z
green_next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader
```

Live USB inventory still shows Porcelain in ADB and no Green ADB/fastboot
transport:

```text
ADB_DEVICES
00339362A000940        device usb:7-1 product:FroggerPro model:A069P device:FroggerPro transport_id:9
58160DLCQ001ZL         device usb:5-1 product:mustang model:Pixel_10_Pro_XL device:mustang transport_id:10

FASTBOOT_DEVICES

GOOGLE_USB
Bus 004 Device 019: ID 18d1:4ee1 Google Inc. Nexus/Pixel Device (MTP)
Bus 004 Device 023: ID 18d1:4ee1 Google Inc. Nexus/Pixel Device (MTP)
Bus 005 Device 091: ID 18d1:4ee7 Google Inc. Nexus/Pixel Device (charging + debug)
Bus 007 Device 009: ID 18d1:4e11 Google Inc. Nexus One
```

## Result

Blocked. The P-MUSTANG watcher now reports the exact next Green operator
action, but Porcelain remains parked and D6 is still incomplete.
