# 20260504T015521Z P-MUSTANG Lane Status Watcher

Lane: `P-MUSTANG`
Attention: unattended
Status: ready, baseline blocked
Classification: read-only status polling; no phone payload

## Purpose

Add a small polling wrapper for unattended P-MUSTANG monitoring. The script
repeatedly runs `scripts/check-p-mustang-lane-status.sh`, writes per-iteration
status files, and exits when P-MUSTANG leaves the expected blocked baseline.

The watcher is for monitoring only. It does not flash, reboot, or start a
phone probe.

## Script

Path:

```text
scripts/watch-p-mustang-lane-status.sh
```

Default baseline:

```text
BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
```

Typical unattended command:

```sh
cd /home/ccheever/projects/expose-p-mustang-main
scripts/watch-p-mustang-lane-status.sh --check-device
```

The default polls 12 times at 300-second intervals. It exits `0` if the lane
status changes away from the baseline, `3` if the baseline remains unchanged
through the poll window, and `1` for malformed/error status.

## Verification

Syntax:

```sh
bash -n scripts/watch-p-mustang-lane-status.sh
```

Build-machine one-iteration check:

```sh
cd /home/ccheever/projects/expose-p-mustang-main
scripts/watch-p-mustang-lane-status.sh \
  --max-iterations 1 \
  --interval-seconds 0 \
  --check-device \
  --status-root /home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-status-watch
```

Result:

```text
iteration=1 checker_rc=3 lane_status=BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER status_file=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-status-watch/20260504T015521Z/p-mustang-status-20260504T015521Z.txt
```

Watcher summary:

```text
run_dir=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-status-watch/20260504T015521Z
final_result=TIMEOUT_BASELINE_STATUS
final_iteration=1
final_checker_rc=3
final_lane_status=BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
exit_status=3
```

Underlying lane status:

```text
green_lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
green_recapture_result=DRY_RUN_USB_ONLY
green_qualification_result=DRY_RUN_BLOCKED_USB_ONLY
green_max77759_result=BLOCKED_GATES_INCOMPLETE
intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE
intake_gate_result=NO_READY_CANDIDATES
intake_artifact_gaps=0
lane_status=BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
```

## Result

Ready. The watcher gives the P-MUSTANG lane a single unattended polling command
while Porcelain remains parked. The current baseline is still blocked because
Green is USB-only and needs ADB authorization or manual bootloader entry before
candidate evidence can appear.
