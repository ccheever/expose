# 20260504T092311Z N-PINK Volatile SGM Modefix 004 Result

Lane: `N-PINK`
Attention: attended
Classification: closed for the current `sgm-modefix-004` D6 keyboard-shell gate
Result: negative for D6 shell/input; manual stock `boot_a` restore passed

## Summary

The staged `n-pink-current-keyboard-shell-volatile-sgm-modefix-004` image was
run through the Windows installed `boot_a` handoff drill. This was the
foreground DRM shell modefix/checkpoint candidate built after the
`-sgm-003` D3-primer-to-black result.

The run did not produce D6 proof. No positive operator report of
`EXPOSE D6 SHELL` or typed `STATUS` / `MARK PINKD6` / `READMARK` / `DONE`
commands was received; after the restore window the operator reported Pink was
back on the Windows bench with a black screen. Treat this as no retained D6
shell/input proof.

The Windows wrapper timed out before it saw the probe return to fastboot, so
the retained drill review is correctly `needs-attention`. Windows PnP later
showed Pink as `Android Bootloader Interface` on serial `003163628001520`, and
a manual serial-pinned stock `boot_a` flash restored stock Android.

## Artifact

```text
label=n-pink-current-keyboard-shell-volatile-sgm-modefix-004
probe_sha256=67c85a31593a17eddb5e9d8e23a412c6da08c5222cfd5ddc794399127104bc22
windows_probe_path=C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-modefix-004\boot.img
stock_boot_a_sha256=ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87
```

## Windows Drill

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\cchee\projects\expose\scripts\run-nothing-phone-persistent-boot-a-handoff-drill.ps1 `
  -Serial 003163628001520 `
  -Label n-pink-current-keyboard-shell-volatile-sgm-modefix-004 `
  -ProbeImage C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-modefix-004\boot.img `
  -ExpectedProbeSha256 67c85a31593a17eddb5e9d8e23a412c6da08c5222cfd5ddc794399127104bc22 `
  -ExpectedProbeResult Fastboot `
  -FastbootWaitSeconds 300 `
  -AdbWaitSeconds 240
```

The drill directory was:

```text
C:\Users\cchee\projects\expose\roms-etc\nothing-persistent-boot-drills\20260504T091241Z-n-pink-current-keyboard-shell-volatile-sgm-modefix-004-windows
```

Drill summary:

```text
probe_fastboot_ok=False
unexpected_probe_boot_ok=False
restore_boot_ok=missing
status=failed
manual_restore_command="C:\Users\cchee\Android\platform-tools\fastboot.exe" flash boot_a "C:\Users\cchee\projects\expose\roms-etc\NothingPhoneUnbrickFiles\ReadBackFiles-pink-20260428-0024-fresh-bootchain-readback\ReadBack_COM3_0x43cb8c00_boot_a_boot.img"
```

## Manual Restore

After the wrapper failure, Windows PnP exposed the serial-pinned Android
bootloader interface:

```text
Android Bootloader Interface
USB\VID_18D1&PID_D00D\003163628001520
```

The manual restore command completed:

```cmd
cd /d C:\Users\cchee\Android\platform-tools
fastboot.exe -s 003163628001520 flash boot_a C:\Users\cchee\projects\expose\roms-etc\NothingPhoneUnbrickFiles\ReadBackFiles-pink-20260428-0024-fresh-bootchain-readback\ReadBack_COM3_0x43cb8c00_boot_a_boot.img
fastboot.exe -s 003163628001520 reboot
```

Post-restore ADB facts:

```text
adb_state=device
sys.boot_completed=1
slot=_a
fingerprint=Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2602042215:user/release-keys
kernel=Linux version 6.6.92-android15-8-g3637f4904cf5-ab13944661-4k (kleaf@build-host) #1 SMP PREEMPT Sat Aug 16 00:04:49 UTC 2025
```

## Evidence

```text
volatile_windows_zip=C:\Users\cchee\projects\expose\roms-etc\nothing-windows-evidence-zips\20260504T092305Z-n-pink-current-keyboard-shell-volatile-sgm-modefix-004.zip
volatile_local_zip=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-volatile-evidence/20260504T092301Z/20260504T092305Z-n-pink-current-keyboard-shell-volatile-sgm-modefix-004.zip
volatile_local_zip_sha256=eecaea31813ac31bee5b1e494ab06950511554c8a55a870d5f30aacd8cf931d5
volatile_review_dir=/Users/ccheever/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260504T092311Z
volatile_review_status=needs-attention
volatile_review_gap_count=1
volatile_review_gap=drill status expected passed got failed
intake_dir=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-volatile-intake/20260504T092707Z
intake_result=HOST_REVIEW_NEEDS_ATTENTION
post_restore_windows_zip=C:\Users\cchee\projects\expose\roms-etc\nothing-windows-evidence-zips\20260504T092621Z-n-pink-post-modefix-004-manual-restore-android.zip
post_restore_local_zip=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-postrestore-evidence/20260504T092621Z/20260504T092621Z-n-pink-post-modefix-004-manual-restore-android.zip
post_restore_zip_sha256=9929bb2fa85dde741dcc341144acbe6d2618281e875d0d901bf0b3ff78e6ef71
post_restore_review_dir=/Users/ccheever/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260504T092654Z
post_restore_review_status=passed
post_restore_review_gap_count=0
status_file=/Users/ccheever/expose-build/firmware/nothing-4a-pro/n-pink-status/n-pink-status-20260504T092719Z.txt
```

## Interpretation

This closes the current Pink volatile modefix path as negative. Because
`sgm-modefix-004` did not prove visible `EXPOSE D6 SHELL` or keyboard input,
the Pink metadata-rootfs `modefix-005` image remains blocked and must not be
staged or run for a destructive metadata write.

The useful result is recovery coverage: even after the wrapper missed the
probe return, Pink remained recoverable through the documented Windows
bootloader path and returned to stock Android with a passing passive bench
review.

## Machine Summary

```text
result=closed
lane=N-PINK
serial=003163628001520
host=Windows bench DESKTOP-L4B2E3H
artifact_sha256=67c85a31593a17eddb5e9d8e23a412c6da08c5222cfd5ddc794399127104bc22
proof_signal=not_met
disproof_signal=BLACK_SCREEN_NO_D6_SHELL_OR_KEYBOARD_PROOF
wrapper_restore_result=failed_timeout
manual_recovery_result=passed
d6_routing_change=do_not_stage_or_run_metadata_modefix_005_until_a_distinct_volatile_shell_path_passes
```
