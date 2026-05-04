# P-GREEN Corrected 018 Hub Attempt Restore Watch

Time: 2026-05-04T19:57:52Z
Lane: P-GREEN
Attention: attended hub attempt, recovery blocked
Classification: corrected 018 powered-hub attempt did not restore stock before Green disappeared from build-machine USB

## Summary

A second corrected 018 run was started as `20260504T195752Z` for the intended
powered-hub observation. The probe `init_boot_b` flash and `fastboot boot`
succeeded, but Green did not return to the build-machine as serial
`63180DLCQ000AN` during the normal timeout or the runner's recovery timeout.

The runner trap could not restore stock because the Green serial was absent
from both ADB and fastboot:

```text
fastboot_boot_probe_done=1
no_handoff_fastboot_return=0
recovery_watch_after_timeout_begin=1
recovery_watch_after_timeout_return=0
trap_restore_begin=1
trap_restore_done=0
trap_restore_warning=no_adb_or_fastboot_target
```

This means the lane must stay claimed until a later watcher or manual recovery
confirms stock `init_boot_b` has been restored and Android has booted.

## Evidence

Wrapper summary:
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-module-bind-audit-018-runs/20260504T195752Z/summary.txt`

Inner run summary:
`/home/ccheever/expose-build/images/p-green-module-bind-audit-018-readonly-run-20260504T195752Z.summary.txt`

Poll log:
`/home/ccheever/expose-build/images/p-green-module-bind-audit-018-readonly-run-20260504T195752Z.poll.txt`

Detached restore watcher:
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-module-bind-audit-018-runs/20260504T195752Z/recovery-watch-detached.sh`

Detached watcher log:
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-module-bind-audit-018-runs/20260504T195752Z/recovery-watch-detached.log`

Detached watcher summary:
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-module-bind-audit-018-runs/20260504T195752Z/recovery-watch-detached-summary.txt`

Current detached watcher session:

```text
screen session: pgreen_restore_195752
pid: 2474262
serial: 63180DLCQ000AN
stock init_boot: /home/ccheever/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273/unpacked/image/init_boot.img
```

Latest observed build-machine state at 2026-05-04T20:53:49Z:

```text
fastboot: no 63180DLCQ000AN
adb: no 63180DLCQ000AN
usb sysfs: no 63180DLCQ000AN
```

## Recovery Rule

Do not release P-GREEN's board claims or filesystem locks until one of these
is true:

- The detached watcher records stock `init_boot_b` restore and postrestore
  Android evidence for `63180DLCQ000AN`.
- A manual, serial-pinned recovery flashes the stock CP1A.260405.005
  `init_boot.img` to the active `init_boot_b` slot and captures Android
  `sys.boot_completed=1`.

The immediate operator action is to connect the Green phone, serial
`63180DLCQ000AN`, to the build-machine USB cable. If the phone is in Android,
leave it there for ADB. If it is in bootloader, leave it there for fastboot.
