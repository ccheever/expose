# 20260504T022803Z P-LAVENDER Lane Status Watcher

Lane: `P-LAVENDER`
Attention: unattended
Status: ready, baseline blocked
Classification: read-only status polling; no phone payload

## Purpose

Add a polling wrapper for unattended P-LAVENDER monitoring. The script repeatedly
runs `scripts/check-p-lavender-lane-status.sh`, writes per-iteration status
files, writes a live progress file, and exits when Lavender leaves the expected
USB-only blocked baseline.

The watcher is monitoring only. It does not run `adb shell`, reboot, flash,
`fastboot boot`, or any probe payload. If the lane changes to ADB-ready or
bootloader-ready, the next command is still the existing post-restore recapture
helper under the lane gates.

## Script

Path:

```text
scripts/watch-p-lavender-lane-status.sh
```

Default baseline:

```text
BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
```

Typical unattended command:

```sh
cd /tmp/expose-p-lavender-watch
ANDROID_SERIAL=5B281JEA315841 \
FASTBOOT_SERIAL=5B281JEA315841 \
EXPECTED_ADB_PRODUCT=stallion \
EXPECTED_FASTBOOT_PRODUCT=stallion \
scripts/watch-p-lavender-lane-status.sh
```

The default polls 12 times at 300-second intervals. It exits `0` if the lane
status changes away from the baseline, `3` if the baseline remains unchanged
through the poll window, and `1` for malformed/error status.

## Verification

Syntax:

```sh
bash -n scripts/watch-p-lavender-lane-status.sh
```

Build-machine one-iteration check:

```sh
cd /tmp/expose-p-lavender-watch
ANDROID_SERIAL=5B281JEA315841 \
FASTBOOT_SERIAL=5B281JEA315841 \
EXPECTED_ADB_PRODUCT=stallion \
EXPECTED_FASTBOOT_PRODUCT=stallion \
scripts/watch-p-lavender-lane-status.sh \
  --max-iterations 1 \
  --interval-seconds 0 \
  --status-root /home/ccheever/expose-build/firmware/pixel-10a/p-lavender-status-watch
```

Result:

```text
iteration=1 checker_rc=3 lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER recapture_result=DRY_RUN_USB_ONLY adb_state=absent fastboot_present=no usb_present=yes qualification_result=DRY_RUN_BLOCKED_USB_ONLY next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader status_file=/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-status-watch/20260504T022803Z/p-lavender-status-20260504T022803Z.txt
watcher_rc=3
```

Watcher summary:

```text
run_dir=/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-status-watch/20260504T022803Z
final_result=TIMEOUT_BASELINE_STATUS
final_iteration=1
final_checker_rc=3
final_lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
final_recapture_result=DRY_RUN_USB_ONLY
final_recapture_adb_state=absent
final_recapture_fastboot_present=no
final_recapture_usb_present=yes
final_qualification_result=DRY_RUN_BLOCKED_USB_ONLY
final_next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader
final_status_file=/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-status-watch/20260504T022803Z/p-lavender-status-20260504T022803Z.txt
exit_status=3
```

The underlying status file also preserved the artifact hash gates:

```text
qualification_probe_boot_image_result=pass
qualification_probe_init_boot_image_result=pass
qualification_stock_init_boot_image_result=pass
```

## Result

Ready. The watcher gives the P-LAVENDER lane a single unattended polling command
while Lavender remains MTP-only. The baseline is still blocked because Lavender
needs USB debugging enabled/authorized or manual bootloader entry before
post-restore recapture, qualification smoke, or any D6 phone evidence can
advance.
