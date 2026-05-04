# 20260504T024409Z P-GREEN Unattended Transport Supervisor

Lane: `P-GREEN`
Classification: unattended post-restore transport supervisor

## Purpose

Add a repeatable supervisor for the period after the operator confirmed Green's
bootloader unlock but before Green is visible to ADB or fastboot. The previous
watcher reports status only. This wrapper keeps the same read-only baseline
while Green is MTP-only, then starts the next allowed action automatically when
the transport changes.

## Scope

New script:

```bash
scripts/supervise-p-green-postrestore-unattended.sh
```

With `--execute`, the supervisor may run only these serial-pinned actions:

- `READY_FOR_RECAPTURE_AND_QUALIFICATION_CHAIN`: run
  `scripts/run-p-green-postrestore-qualification-chain.sh --execute`.
- `READY_FOR_BOOTLOADER_ONLY_RECAPTURE`: run
  `scripts/recapture-p-green-post-restore-state.sh --execute --mode bootloader`,
  then continue polling.
- `READY_FOR_MAX77759_ATTENDED_GATE`: stop and require the attended
  MAX77759/powered-hub gate.

It does not run MAX77759, powered-hub, keyboard, or destructive rootfs work.

## Current Green State

The latest build-machine check still sees Green as USB/MTP only:

```text
serial=63180DLCQ000AN
usb_path=4-1
vendor=18d1
product=4ee1
product_name=Pixel 10 Pro XL
adb=absent
fastboot=absent
lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
```

So the supervisor is expected to sleep until the operator either authorizes USB
debugging or leaves the phone in bootloader.

## Verification

```bash
bash -n scripts/supervise-p-green-postrestore-unattended.sh
scripts/supervise-p-green-postrestore-unattended.sh --help
```

Build-machine dry-run target after sync:

```bash
cd /home/ccheever/projects/expose-p-green-main
ANDROID_SERIAL=63180DLCQ000AN FASTBOOT_SERIAL=63180DLCQ000AN \
  scripts/supervise-p-green-postrestore-unattended.sh \
    --status-root /home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-postrestore-supervisor-smoke \
    --interval-seconds 0 \
    --max-iterations 1
```

Expected dry-run while MTP-only:

```text
lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
recapture_result=DRY_RUN_USB_ONLY
qualification_result=DRY_RUN_BLOCKED_USB_ONLY
max77759_result=BLOCKED_GATES_INCOMPLETE
final_result=TIMEOUT_NO_RUNNABLE_TRANSPORT
```

## Unattended Command

```bash
cd /home/ccheever/projects/expose-p-green-main
ANDROID_SERIAL=63180DLCQ000AN FASTBOOT_SERIAL=63180DLCQ000AN \
  nohup scripts/supervise-p-green-postrestore-unattended.sh \
    --execute \
    --status-root /home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-postrestore-supervisor \
    --interval-seconds 60 \
    --max-iterations 240 \
    > /home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-postrestore-supervisor/current.log 2>&1 &
```

Live progress file:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-postrestore-supervisor/latest-progress.txt
```

## Build-Machine Verification

After commit `9d0ff0a` was pushed to `main`, the clean Green snapshot was
refreshed in place:

```text
/home/ccheever/projects/expose-p-green-main -> expose-p-green-main-20260504T020408Z
```

`bash -n` passed on the build machine. A one-iteration supervisor dry-run
returned the expected blocked status:

```text
supervisor_rc=3
final_result=TIMEOUT_NO_RUNNABLE_TRANSPORT
final_lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
final_recapture_result=DRY_RUN_USB_ONLY
final_qualification_result=DRY_RUN_BLOCKED_USB_ONLY
final_max77759_result=BLOCKED_GATES_INCOMPLETE
```

## Launch

The old read-only Green watcher process was stopped and replaced with the
action-gated supervisor:

```text
stopped_old_watcher=1170029
new_supervisor_pid=1192482
boot_log=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-postrestore-supervisor/nohup-20260504T024740Z.log
```

Initial live progress:

```text
supervisor_started_utc=20260504T024740Z
execute=yes
lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
recapture_result=DRY_RUN_USB_ONLY
qualification_result=DRY_RUN_BLOCKED_USB_ONLY
max77759_result=BLOCKED_GATES_INCOMPLETE
last_action=none
```

Live progress file:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-postrestore-supervisor/latest-progress.txt
```

## Result

Running unattended. This does not claim D6. It only shortens the blocked
interval between operator USB authorization/bootloader entry and the next
P-GREEN gate.
