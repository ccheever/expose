# 20260504T022006Z P-GREEN Watcher Live Progress

Lane: `P-GREEN`
Attention: unattended
Status: ready
Classification: read-only watcher usability improvement; no phone payload

## Purpose

Make the long-running P-GREEN lane watcher easier to inspect while it is still
sleeping between polls. Before this update, `summary.txt` only carried setup
fields until the watcher exited; the latest live result had to be read from
`watch.log` or the per-iteration status file.

## Change

`scripts/watch-p-green-lane-status.sh` now writes:

```text
<run-dir>/progress.txt
<status-root>/latest-progress.txt -> <run-dir>/progress.txt
```

after every poll. The progress file records the latest iteration, checker exit
code, lane status, recapture result, qualification result, MAX77759 result,
status file, and log file.

The watcher remains read-only. It still does not run `adb shell`, reboot,
flash, or start a phone probe.

## Verification

Syntax:

```sh
bash -n scripts/watch-p-green-lane-status.sh
```

Build-machine one-iteration command:

```sh
cd /home/ccheever/projects/expose-p-green-main
ANDROID_SERIAL=63180DLCQ000AN \
FASTBOOT_SERIAL=63180DLCQ000AN \
scripts/watch-p-green-lane-status.sh \
  --max-iterations 1 \
  --interval-seconds 0 \
  --status-root /home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-status-watch-progress-check
```

Expected current result while Green remains MTP-only:

```text
lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
recapture_result=DRY_RUN_USB_ONLY
qualification_result=DRY_RUN_BLOCKED_USB_ONLY
max77759_result=BLOCKED_GATES_INCOMPLETE
```

## Result

Ready. This only improves unattended status visibility. P-GREEN remains blocked
until Green is ADB-authorized or manually placed in bootloader.
