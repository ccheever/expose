# LLP 0113: Pink Nothing Phone Recovery Field Guide

**Type:** Guide
**Status:** Active
**Systems:** Boot, Recovery, Hardware, Device Support, Operations
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-27
**Revised:** 2026-04-29
**Related:** LLP 0103, LLP 0106, LLP 0107, LLP 0109, LLP 0110, LLP 0111, LLP 0112, LLP 0114, LLP 0120, LLP 0122

## Summary

This document records the successful recovery of the pink Nothing Phone (4a) Pro (`FroggerPro` / `A069P`) from Qualcomm `9008` EDL back to booting stock Android with authorized `adb`.

The high-level result:

> The pink unit is no longer hard-bricked. As of 2026-04-27 it boots Android 16, reports `sys.boot_completed=1`, accepts authorized `adb`, and exposes a stable fastboot surface when rebooted to bootloader.

The practical lesson:

> The Windows `NothingFlashTool` service package is now a real recovery path for this unit, but the recovery was not a single obvious button press. The final working path combined the exact `25111Pro` service package, `Check Status` / readback validation, a selected partition flash with `userdata` left unchecked, and careful host-side USB observation.

The operational stance after recovery:

- use stock Android plus `/data/local/tmp` for ordinary file drops and userspace experiments
- use temporary `fastboot boot` for boot-image probes when possible
- do not persistently flash `init_boot` as a routine experiment
- use the Windows bench for recovery readiness and installed-mode `boot_a` validation per LLP 0120, not for same-boot control unless the D6 lane requires it
- do not restart the temporary ADB/fastboot trap loops that were used during recovery
- capture a baseline before every new risky step

## Current Known-Good State

As of the post-recovery baseline captured on 2026-04-27:

- USB/ADB serial: `003163628001520`
- Android product: `FroggerPro`
- Android model: `A069P`
- Android device: `FroggerPro`
- build fingerprint: `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2602042215:user/release-keys`
- Android release: `16`
- build incremental: `2602042215`
- kernel: `6.6.92-android15-8-g3637f4904cf5-ab13944661-4k`
- active Android slot reported by Android props: `_a`
- fastboot `current-slot`: `a`
- bootloader state: unlocked
- verified boot state: `orange`
- vbmeta device state: `unlocked`
- `ro.boot.flash.locked`: `0`
- `ro.boot.veritymode`: `enforcing`
- `sys.boot_completed`: `1`
- `dev.bootcomplete`: `1`
- `init.svc.bootanim`: `stopped`

The recovered build is newer than the earlier stock capture in LLP 0122 / LLP 0107. Earlier captures recorded build incremental `2601281407`; the recovered service package boots incremental `2602042215`.

Post-recovery baseline artifacts:

- `roms-etc/pink-adb-baseline-20260427-042047/adb-devices.txt`
- `roms-etc/pink-adb-baseline-20260427-042047/getprop.txt`
- `roms-etc/pink-adb-baseline-20260427-042047/uname.txt`
- `roms-etc/pink-adb-baseline-20260427-042047/logcat-all.txt`
- `roms-etc/pink-adb-baseline-20260427-042047/dropbox-boot-crash.txt`

Some expected stock-user-build captures are permission-gated:

- `/proc/cmdline`: permission denied from unrooted `adb shell`
- `/proc/partitions`: permission denied from unrooted `adb shell`
- `dmesg`: permission denied from unrooted `adb shell`
- `bootctl`: inaccessible or absent from the stock shell path

That is not a recovery failure. It is the normal limitation of a production user build.

## USB Modes To Recognize

The host-visible USB mode is the quickest way to know where the phone actually is.

| State | Windows friendly name | VID/PID or command surface | Meaning |
|---|---|---|---|
| EDL / QDL | `Qualcomm HS-USB QDLoader 9008 (COM3)` | `USB\VID_05C6&PID_9008` | Qualcomm emergency download mode. Use `NothingFlashTool`; `adb` and `fastboot` will not see it. |
| Android ADB | `Android ADB Interface` | `USB\VID_18D1&PID_4E11` | Android is booted far enough for ADB. It may still be `unauthorized` until the phone UI accepts the RSA prompt. |
| Fastboot | `Android Bootloader Interface` | `USB\VID_18D1&PID_D00D` | Bootloader fastboot is alive. Use `fastboot devices`, `fastboot getvar all`, and temporary boot experiments. |

Useful Windows poll command:

```powershell
Get-PnpDevice -PresentOnly | Where-Object {
  $_.InstanceId -match 'VID_05C6&PID_9008|VID_18D1|VID_05C6|VID_2A70' -or
  $_.FriendlyName -match 'Qualcomm|QDLoader|Android|ADB|Fastboot|Nothing|MTP|Bootloader'
} | Format-Table -AutoSize Status,Class,FriendlyName,InstanceId
```

The `COM3` number is not itself important except as the current Windows serial-port assignment for this recovery session.

## Local Tooling And Artifacts

Windows platform tools:

- `C:\Users\cchee\Android\platform-tools\adb.exe`
- `C:\Users\cchee\Android\platform-tools\fastboot.exe`
- observed platform-tools version: `37.0.0-14910828`

Nothing service tool staging:

- `roms-etc/NothingPhoneUnbrickFiles/NothingFlashTool.exe`
- `roms-etc/NothingPhoneUnbrickFiles/flash.dll`
- `roms-etc/NothingPhoneUnbrickFiles/imageChecker.dll`
- `roms-etc/NothingPhoneUnbrickFiles/25111Pro_release_user_20260204_221542.ntpi`

Tool and package facts observed during recovery:

- `NothingFlashTool.exe` version shown in the UI: `v2.19.0.0`
- package project shown by the tool: `Nothing Phone (25111Pro)`
- package image version: `v1.3.0`
- programmer binary build date printed by the tool: `Oct 8 2025 @ 11:32:59`
- chip serial printed by the tool: `1137413120 (0x43cb8c00)`
- `Check Status` result: `SKU ROW`, `Ever Unlocked Yes`

Important local evidence:

- full fastboot state after recovery to bootloader: `roms-etc/pink-fastboot-getvar-20260427-now.txt`
- USB transition log: `roms-etc/pink-usb-watch-20260427-032350.log`
- successful flash log: `roms-etc/NothingPhoneUnbrickFiles/LogFiles/NT_Flash_Log_2026-04-27_03_11_32_472.txt`
- post-flash readback log archive: `roms-etc/NothingPhoneUnbrickFiles/LogFiles-pink-20260427-0329-after-usb-trap-readback-logs/`
- post-flash readback file archive: `roms-etc/NothingPhoneUnbrickFiles/ReadBackFiles-pink-20260427-0329-after-usb-trap-readback-logs/`
- earlier slot-A boot-chain readback: `roms-etc/NothingPhoneUnbrickFiles/ReadBackFiles-pink-20260425-slot-a-bootchain/`

Known stock boot-chain readback image paths from the earlier capture include:

- `roms-etc/NothingPhoneUnbrickFiles/ReadBackFiles-pink-20260425-slot-a-bootchain/ReadBack_COM3_0x43cb8c00_boot_a_boot.img`
- `roms-etc/NothingPhoneUnbrickFiles/ReadBackFiles-pink-20260425-slot-a-bootchain/ReadBack_COM3_0x43cb8c00_init_boot_a_init_boot.img`
- `roms-etc/NothingPhoneUnbrickFiles/ReadBackFiles-pink-20260425-slot-a-bootchain/ReadBack_COM3_0x43cb8c00_vendor_boot_a_vendor_boot.img`
- `roms-etc/NothingPhoneUnbrickFiles/ReadBackFiles-pink-20260425-slot-a-bootchain/ReadBack_COM3_0x43cb8c00_dtbo_a_dtbo.img`
- `roms-etc/NothingPhoneUnbrickFiles/ReadBackFiles-pink-20260425-slot-a-bootchain/ReadBack_COM3_0x43cb8c00_vbmeta_a_vbmeta.img`

Treat those readbacks as evidence and emergency comparison inputs, not as a reason to start flashing individual partitions casually.

## Recovery Timeline

### 1. Starting Failure Model

The pink unit was previously bricked after a persistent `init_boot` experiment. The best model remains the one in LLP 0106:

- `boot.img` probes are not the same risk class as persistent `init_boot` writes
- this device uses a split Android boot chain: `boot`, `init_boot`, `vendor_boot`, `dtbo`, and `vbmeta*`
- a bad generic ramdisk path in `init_boot` can remove the ordinary Android and fastboot surfaces
- after the bad write, the host repeatedly saw Qualcomm `9008`

LLP 0107 has since moved to an accelerated experiment posture, but the technical lesson still stands: persistent `init_boot` writes are not routine. They need fresh evidence, exact image provenance, a named restore image, and an operator decision that the possible EDL recovery cost is worth paying.

### 2. Service Package Validation

The Filewale service package was staged under `roms-etc/NothingPhoneUnbrickFiles/` and proved to be exact enough for this phone family:

- `NothingFlashTool` loaded the `.ntpi` package successfully
- `Check Status` worked and returned `SKU ROW` / `Ever Unlocked Yes`
- readback operations could reach Firehose and dump Nothing log partitions
- the tool consistently identified the package as `Nothing Phone (25111Pro)`

Earlier near-match public Qualcomm programmers had failed with Sahara rejection. The lesson is still: do not play random-loader roulette. This phone expects a signer-matched service path.

### 3. First Full Restore Was Not Sufficient

A prior full service restore attempt completed at the tool level but the phone still re-enumerated as `9008`.

Operationally, that means:

- a green `Task Complete` in `NothingFlashTool` proves the selected tool task ended, not that Android is recovered
- Windows USB state after reboot is the real test
- `Check Status` and `ReadBack Logs` are useful validation steps after a flash, because they show whether the programmer path is still working

### 4. Final Successful Flash

The final successful flash was done from `NothingFlashTool` with:

- `Flash Userdata` unchecked
- `Reboot After Complete` checked
- `Partitions -> Flash`
- `Slot B` selected in the partition dialog
- `Select All`
- `OK`
- `Start`

The UI reported:

- mode: `Flash`
- status: `Disconnect`
- progress: `100%`
- time: `525 s`
- information: `Task Complete`

The log is subtle and important. Even though the UI interaction involved `Slot B`, the successful flash log records writes to many A-labeled partitions and then sets a boot LUN:

- `super` chunks were written
- `vbmeta_system_a`, `vbmeta_vendor_a`, and `vbmeta_a` were written
- GPT primary and backup images were written
- `xbl_a`, `xbl_config_a`, `uefi_a`, `aop_a`, `tz_a`, `hyp_a`, `modem_a`, `abl_a`, `dsp_a`, `keymaster_a` were written
- `boot_a`, `vendor_boot_a`, `recovery_a`, `init_boot_a`, `dtbo_a` and related boot-chain partitions were written
- `toolsfv`, `logfs`, and `storsec` were written
- the final log line of interest was `[DoFirehoseWriteParititonTask] Set Boot Lun: 1 Successfully`

Do not over-interpret the UI's slot label. The exact relationship among the dialog's `Slot A` / `Slot B` links, `_a` / `_b` partition names, and UFS boot LUN selection is not fully understood yet. The field fact is narrower:

> In this incident, the above selected-partition flash was the first sequence that led from persistent `9008` back to Android/ADB.

### 5. ADB Authorization And Trap Loop

After the successful flash, Windows saw Android ADB:

```text
003163628001520        unauthorized transport_id:2
```

Unlocking the phone and accepting the USB debugging prompt changed the device to authorized ADB, but the temporary recovery traps were still running:

- an ADB loop waiting for a device and then running `adb reboot bootloader`
- a fastboot loop that ran `fastboot getvar all` and then `fastboot reboot bootloader`

Those loops created a visible cycle:

- green `START` bootloader text
- Nothing logo
- black screen
- repeat

This was not a new brick. It was host automation repeatedly catching and rebooting the phone. The fix was to stop the trap loops with `Ctrl+C`.

### 6. Stable Fastboot And Android Return

After the trap loops were stopped, fastboot was stable:

```text
003163628001520  fastboot
```

`fastboot getvar all` showed:

- `product:FroggerPro`
- `serialno:003163628001520`
- `unlocked:yes`
- `secure:yes`
- `is-userspace:no`
- `kernel:uefi`
- `current-slot:a`
- `slot-successful:a:yes`
- `slot-retry-count:a:6`
- `slot-unbootable:a:no`
- `slot-successful:b:no`
- `slot-retry-count:b:0`
- `slot-unbootable:b:no`
- `slot-count:2`
- `has-slot:boot:yes`
- `has-slot:system:no`

PowerShell reported `NativeCommandError` while capturing `fastboot getvar all` because fastboot writes bootloader variables to stderr. That is harmless when the expected variables are present and the final line says `Finished`.

With slot `a` already current and successful, `fastboot reboot` returned the phone to Android. ADB then reported:

```text
003163628001520        device product:FroggerPro model:A069P device:FroggerPro transport_id:3
```

## What To Do From Each State

### If Android ADB Is Working

This is the preferred state for ordinary work.

Confirm:

```powershell
C:\Users\cchee\Android\platform-tools\adb.exe devices -l
C:\Users\cchee\Android\platform-tools\adb.exe shell getprop sys.boot_completed
C:\Users\cchee\Android\platform-tools\adb.exe shell getprop ro.boot.slot_suffix
C:\Users\cchee\Android\platform-tools\adb.exe shell getprop ro.boot.verifiedbootstate
```

Expected good signs:

- device is listed as `device`, not `unauthorized`
- `sys.boot_completed=1`
- `ro.boot.slot_suffix=_a`
- `ro.boot.verifiedbootstate=orange`

Put files on the phone:

```powershell
C:\Users\cchee\Android\platform-tools\adb.exe push "C:\path\to\thing" /data/local/tmp/
C:\Users\cchee\Android\platform-tools\adb.exe shell chmod 755 /data/local/tmp/thing
C:\Users\cchee\Android\platform-tools\adb.exe shell /data/local/tmp/thing
```

Install APKs:

```powershell
C:\Users\cchee\Android\platform-tools\adb.exe install -r "C:\path\to\app.apk"
```

Capture a fresh baseline before risky work:

```powershell
$adb = 'C:\Users\cchee\Android\platform-tools\adb.exe'
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$out = "C:\Users\cchee\projects\expose\roms-etc\pink-adb-baseline-$stamp"
New-Item -ItemType Directory -Force -Path $out | Out-Null
& $adb devices -l | Tee-Object -FilePath (Join-Path $out 'adb-devices.txt')
& $adb shell getprop | Out-File -Encoding utf8 (Join-Path $out 'getprop.txt')
& $adb shell uname -a | Out-File -Encoding utf8 (Join-Path $out 'uname.txt')
& $adb shell logcat -d -b all | Out-File -Encoding utf8 (Join-Path $out 'logcat-all.txt')
```

### If ADB Says Unauthorized

This is usually not a boot failure.

Do:

1. unlock the phone
2. accept the USB debugging prompt
3. check "Always allow" for this host if appropriate
4. rerun `adb devices -l`

Do not start any loop that automatically runs `adb reboot bootloader` while waiting for authorization. It can catch the device immediately after authorization and make the phone look like it is boot-looping.

### If Fastboot Is Working

Confirm:

```powershell
C:\Users\cchee\Android\platform-tools\fastboot.exe devices
C:\Users\cchee\Android\platform-tools\fastboot.exe getvar current-slot
```

If the phone should return to Android:

```powershell
C:\Users\cchee\Android\platform-tools\fastboot.exe reboot
```

If the current slot is not `a`, or if slot state is suspicious, capture first:

```powershell
C:\Users\cchee\Android\platform-tools\fastboot.exe getvar all 2>&1 | Tee-Object C:\Users\cchee\projects\expose\roms-etc\pink-fastboot-getvar-$((Get-Date).ToString('yyyyMMdd-HHmmss')).txt
```

Then prefer the known-good slot:

```powershell
C:\Users\cchee\Android\platform-tools\fastboot.exe --set-active=a
C:\Users\cchee\Android\platform-tools\fastboot.exe reboot
```

For a temporary boot probe, use a real image path:

```powershell
C:\Users\cchee\Android\platform-tools\fastboot.exe boot "C:\path\to\real-boot.img"
```

The command below is only a placeholder and will fail:

```powershell
C:\Users\cchee\Android\platform-tools\fastboot.exe boot path\to\test-boot.img
```

That failure is harmless; it means the host could not find the literal file path.

### If The Phone Is In Qualcomm 9008

Confirm Windows sees:

```text
Qualcomm HS-USB QDLoader 9008 (COM3)
USB\VID_05C6&PID_9008
```

Then:

1. close any ADB or fastboot loops
2. start `NothingFlashTool.exe` from `roms-etc/NothingPhoneUnbrickFiles/`
3. verify the UI says `Product: Nothing Phone (25111Pro)`
4. run `Action -> Check Status`
5. confirm `SKU ROW` and `Ever Unlocked Yes`
6. run `ReadBack Logs` and preserve the generated `LogFiles` / `ReadBackFiles`
7. if restoring, keep `Flash Userdata` unchecked unless wiping is an intentional decision
8. keep `Reboot After Complete` checked
9. use the final successful flash pattern from this document
10. after `Task Complete`, watch Windows USB state rather than assuming success

If the tool stalls at `Start Sahara Protocol Init` or fails with `Firehose GetStorageInfo`, stop the task, unplug/replug if needed, and re-confirm Windows sees `9008`. Do not keep hammering `Start`.

If `Check Status` works but a restore still returns to `9008`, preserve the logs before changing anything else.

## Things To Avoid

### Do Not Treat Persistent init_boot Flashing As Routine

The original hard brick likely came from a persistent `init_boot` experiment. On this device, `init_boot` contains the generic ramdisk path and is more dangerous than a temporary `boot.img` probe.

Allowed default:

- `fastboot boot <real-image>` for temporary experiments, if the device accepts it
- `adb push` / `/data/local/tmp` for userspace work

High-risk operation:

- `fastboot flash init_boot*`

Before any future persistent `init_boot` flash, capture:

- a fresh Android and fastboot baseline
- a known-good stock restore path
- the pink unit assigned to an experiment tier
- the exact image provenance recorded
- an evidence bundle per LLP 0112 or an equivalent Windows-side bundle
- an explicit human decision that this is worth possible EDL recovery

### Do Not Touch Device-Unique Partitions Casually

Avoid writing these unless a vendor workflow explicitly requires it and the backups/provenance are understood:

- `persist`
- `modemst1`
- `modemst2`
- `fsg`
- `frp`
- calibration stores
- carrier/provisioning stores
- IMEI / modem identity related partitions

The service package can write many partitions. That does not mean every partition is safe to rewrite in an ad hoc experiment.

### Do Not Use Change Board Or Battery Information Workflows

`NothingFlashTool` exposes workflows beyond ordinary flashing, including `Change Board` and `Update Battery Information`.

Those are out of scope for Expose bring-up and recovery unless a future OEM/service instruction explicitly requires them. They may write identity, calibration, or provisioning state.

### Do Not Check Flash Userdata Unless Wiping Is Intended

The successful recovery kept `Flash Userdata` unchecked. Keep that as the default.

Only check it when:

- data preservation no longer matters
- the operator wants a full wipe
- the restore path has failed without wiping and the wipe is an explicit next step

### Do Not Leave Trap Loops Running

The recovery watch loops were useful as temporary sensors, but the ADB and fastboot loops became active agents once the device recovered.

In particular, avoid leaving loops running that do any of these:

- `adb reboot bootloader`
- `fastboot reboot bootloader`
- automatic flash commands
- automatic slot changes

Use passive USB polling by default. If an active trap is needed, stop it as soon as it catches the desired mode.

### Do Not Interpret One UI Signal Alone

Examples:

- `Task Complete` does not prove Android boots
- `Connected` in the flasher does not prove the phone is healthy
- `Disconnect` after flash may be good if the tool is rebooting the phone
- a short-lived USB flash may be the phone passing through a state too quickly to read
- PowerShell `NativeCommandError` during `fastboot getvar all` can be harmless because fastboot writes variables to stderr

Use the combination of:

- Windows USB mode
- `adb devices -l`
- `fastboot devices`
- `fastboot getvar all`
- Android `getprop`
- preserved flasher logs

## Current Bring-Up Path

The next practical milestone is not another unbrick. It is a controlled, reversible path for running our own code.

Recommended order:

1. Keep Android booting.
2. Use `adb push` into `/data/local/tmp` for simple binaries, scripts, APKs, and diagnostics.
3. Use stock Android to capture more hardware facts while the unit is healthy.
4. Build or identify a real test `boot.img`.
5. Try temporary `fastboot boot` before any persistent flash.
6. Record every boot probe with an evidence bundle.
7. Only after temporary probes are understood, revisit persistent boot-chain flashing.

This device currently has:

- unlocked bootloader
- `orange` verified boot state
- `veritymode=enforcing`
- writable `/data/local/tmp`
- stable ADB
- stable bootloader fastboot

That is enough to start useful Expose bring-up work without immediately changing verified system partitions.

## Open Questions

The recovery answered the biggest question, but several details remain unresolved:

- why the final `Slot B` UI path wrote A-labeled partitions and set `Boot Lun: 1`
- whether `Boot Lun: 1` maps to a UFS boot LUN detail, an Android slot detail, or both in this tool's terminology
- what exact package metadata maps `25111Pro_release_user_20260204_221542.ntpi` to build incremental `2602042215`
- whether a future service restore can be made more surgical than the broad selected-partition flash that worked here
- how much of the Windows-side rescue evidence should remain a lightweight bench capture versus a full LLP 0112-style bundle

Do not block ordinary ADB/userspace work on these questions. Do block future persistent boot-chain writes on the relevant ones.

## Bottom Line

The pink unit is alive again. The safe working surface is now:

- stock Android for ADB and userspace file drops
- fastboot for temporary boot probes
- Windows installed-mode `boot_a` flash/restore validation when a prepared probe and stock restore image are staged
- Nothing service tooling as a known recovery path if the phone falls back to `9008`

The sharp edge remains the same as before recovery: persistent early-boot partition writes, especially `init_boot`, can still turn a software experiment into an EDL recovery job. The difference now is that we have a documented way back.
