# 20260504T020408Z P-GREEN Lane Status Watcher

Lane: `P-GREEN`
Attention: unattended
Status: ready, baseline blocked
Classification: read-only status polling; no phone payload

## Purpose

Add a polling wrapper for unattended P-GREEN monitoring. The script repeatedly
runs `scripts/check-p-green-lane-status.sh`, writes per-iteration status files,
and exits when P-GREEN leaves the expected USB-only blocked baseline.

The watcher is for monitoring only. It does not run `adb shell`, flash, reboot,
or start a phone probe. If the status changes to ADB-ready or bootloader-ready,
the next step is still the prepared recapture or qualification command under
the lane's existing attention and board-claim gates.

## Script

Path:

```text
scripts/watch-p-green-lane-status.sh
```

Default baseline:

```text
BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
```

Typical unattended command:

```sh
cd /home/ccheever/projects/expose-p-green-main
ANDROID_SERIAL=63180DLCQ000AN \
FASTBOOT_SERIAL=63180DLCQ000AN \
scripts/watch-p-green-lane-status.sh
```

The default polls 12 times at 300-second intervals. It exits `0` if the lane
status changes away from the baseline, `3` if the baseline remains unchanged
through the poll window, and `1` for malformed/error status.

## Verification

Syntax:

```sh
bash -n scripts/watch-p-green-lane-status.sh
```

Build-machine one-iteration check:

```sh
cd /home/ccheever/projects/expose-p-green-main
ANDROID_SERIAL=63180DLCQ000AN \
FASTBOOT_SERIAL=63180DLCQ000AN \
scripts/watch-p-green-lane-status.sh \
  --max-iterations 1 \
  --interval-seconds 0 \
  --status-root /home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-status-watch
```

Result:

```text
iteration=1 checker_rc=0 lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER recapture_result=DRY_RUN_USB_ONLY qualification_result=DRY_RUN_BLOCKED_USB_ONLY max77759_result=BLOCKED_GATES_INCOMPLETE status_file=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-status-watch/20260504T020547Z/p-green-status-20260504T020547Z.txt
```

Watcher summary:

```text
run_dir=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-status-watch/20260504T020547Z
final_result=TIMEOUT_BASELINE_STATUS
final_iteration=1
final_checker_rc=0
final_lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
final_recapture_result=DRY_RUN_USB_ONLY
final_qualification_result=DRY_RUN_BLOCKED_USB_ONLY
final_max77759_result=BLOCKED_GATES_INCOMPLETE
final_status_file=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-status-watch/20260504T020547Z/p-green-status-20260504T020547Z.txt
exit_status=3
```

## Result

Ready. The watcher gives the P-GREEN lane a single unattended polling command
while Green remains MTP-only. The current baseline is still blocked because
Green needs ADB authorization or manual bootloader entry before post-restore
recapture, qualification, MAX77759, or D6 evidence can advance.
