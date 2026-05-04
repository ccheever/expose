# 20260504T023718Z P-LAVENDER Operator Unblock Queue

Lane: `P-LAVENDER`
Attention: operator-needed
Status: queued; current blocker is USB-only/MTP
Classification: operator action queue update; no phone payload

## Purpose

Replace the stale P-LAVENDER operator action that still described the
pre-restore unlock/restore step. Lavender has already completed unlock
confirmation and official `CP1A.260405.005` restore proof. The current
operator-needed action is narrower: make the restored phone visible as either
authorized ADB or bootloader fastboot so the post-restore recapture gate can
close.

## Current Evidence

Latest live status source:

```text
/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-status-watch/latest-progress.txt
```

Current blocked fields:

```text
lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
recapture_result=DRY_RUN_USB_ONLY
recapture_adb_state=absent
recapture_fastboot_present=no
recapture_usb_present=yes
qualification_result=DRY_RUN_BLOCKED_USB_ONLY
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=25
next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader
```

The host sees the physical phone as MTP-only:

```text
path=4-2 vendor=18d1 product_id=4ee1 serial=5B281JEA315841 manufacturer=Google product_name=Pixel 10a
```

After the operator reported pressing the Lavender bootloader-unlock button,
the build-machine poll from `2026-05-04T02:40:10Z` through
`2026-05-04T02:41:36Z` still reported:

```text
adb=absent fastboot=absent usb=usb:4-2:4ee1:Pixel 10a
```

## Operator Action

Preferred path:

1. Keep Lavender connected to `build-machine`.
2. Complete or skip Android setup enough to enable Developer options.
3. Enable USB debugging.
4. Approve the RSA prompt for `build-machine`.
5. Confirm the watcher or `adb devices -l` shows serial `5B281JEA315841` as
   `device`.

Fallback:

1. Hold Power + Volume Down to enter bootloader.
2. Confirm `fastboot devices -l` shows serial `5B281JEA315841`.
3. Run only the bootloader recapture first.
4. Return to stock Android and authorize ADB before the qualification chain can
   pass.

## Follow-Up Commands

Use the clean build-machine worktree and keep all transports serial-pinned:

```sh
cd /tmp/expose-p-lavender-watch
git fetch origin main
git switch --detach origin/main
```

If ADB is authorized:

```sh
ANDROID_SERIAL=5B281JEA315841 \
FASTBOOT_SERIAL=5B281JEA315841 \
EXPECTED_ADB_PRODUCT=stallion \
EXPECTED_FASTBOOT_PRODUCT=stallion \
scripts/recapture-p-lavender-post-restore-state.sh --execute
```

Expected passing result before any smoke:

```text
result=PASS_STOCK_AND_BOOTLOADER_RECAPTURED
```

If only bootloader fastboot is visible:

```sh
ANDROID_SERIAL=5B281JEA315841 \
FASTBOOT_SERIAL=5B281JEA315841 \
EXPECTED_ADB_PRODUCT=stallion \
EXPECTED_FASTBOOT_PRODUCT=stallion \
scripts/recapture-p-lavender-post-restore-state.sh --execute --mode bootloader
```

Expected partial result:

```text
result=PASS_BOOTLOADER_RECAPTURED
```

That partial result does not permit the qualification smoke. The stock Android
post-restore capture still needs authorized ADB.

Only after stock and bootloader recapture pass, the staged smoke chain becomes
eligible for semi-attended execution with board claims and locks:

```sh
ANDROID_SERIAL=5B281JEA315841 \
FASTBOOT_SERIAL=5B281JEA315841 \
EXPECTED_ADB_PRODUCT=stallion \
EXPECTED_FASTBOOT_PRODUCT=stallion \
scripts/run-p-lavender-postrestore-qualification-chain.sh --execute
```

## Result

Operator queue updated only. No phone payload command was run. The detached
read-only watcher continues polling P-LAVENDER status from `build-machine`.
