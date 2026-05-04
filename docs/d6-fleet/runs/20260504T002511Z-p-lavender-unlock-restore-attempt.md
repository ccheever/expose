# 20260504T002511Z P-LAVENDER Unlock And Restore Attempt

Lane: `P-LAVENDER`
Attention: attended partial
Status: superseded by restore proof
Classification: destructive unlock transition attempted; restore continued in follow-up

## Purpose

Use a short attended window to advance the queued P-LAVENDER unlock/restore
proof. This run captured bootloader-side state, discovered the already staged
`BD6A.251031.001.A4` factory bundle did not match the device's fastboot-side
bootloader/baseband, sent the serial-pinned unlock command, and staged the
matching official `CP1A.260405.005` factory bundle. At the time this partial
note was written, the stock restore had not run because P-LAVENDER disappeared
from both ADB and fastboot after the unlock command. The operator then pressed
the phone-side unlock confirmation, the device returned to fastboot as
`unlocked=yes`, and the restore proof continued in
`docs/d6-fleet/runs/20260504T004408Z-p-lavender-stock-restore-proof.md`.

## Inputs

- Device: Pixel 10a Lavender
- Serial: `5B281JEA315841`
- Host: `build-machine`
- Temporary run directory:
  `/home/ccheever/expose-build/tmp/20260504T002449Z-p-lavender-unlock-restore-proof`
- Pre-unlock bootloader capture:
  `/home/ccheever/expose-build/firmware/pixel-10a/bootloader-state/20260504T002511Z-p-lavender-pre-unlock-locked`
- Matching restore bundle staged after baseline:
  `/home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-cp1a.260405.005-factory-3ad1a9c1`

## Pre-Unlock Baseline

Command:

```sh
ANDROID_SERIAL=5B281JEA315841 \
FASTBOOT_SERIAL=5B281JEA315841 \
EXPECTED_ADB_PRODUCT=stallion \
EXPECTED_FASTBOOT_PRODUCT=stallion \
PIXEL_BOOTLOADER_SUBDIR=pixel-10a \
REBOOT_AFTER_CAPTURE=no \
./scripts/capture-pixel-10-pro-xl-bootloader-state.sh --label p-lavender-pre-unlock-locked
```

Review result:

```text
pass_count=35
gap_count=0
result=PASS
```

Captured fastboot-side facts:

| Fact | Value |
| --- | --- |
| Product | `stallion` |
| Serial | `5B281JEA315841` |
| Unlocked | `no` |
| Secure | `yes` |
| Current slot | `b` |
| Slot count | `2` |
| Bootloader | `stallion-16.4-14791556` |
| Baseband | `g5400i-251201-260127-B-14784805` |

The fastboot-side slot, bootloader, and baseband differ from the earlier stock
Android admission facts. The pre-staged `BD6A.251031.001.A4` restore bundle
requires bootloader `stallion-16.4-14387552` and baseband
`g5400i-250922-251029-B-14352203`, so that bundle was not flashed.

## Unlock Attempt

Command:

```sh
fastboot -s 5B281JEA315841 flashing unlock
```

The command returned:

```text
OKAY [  0.015s]
Finished. Total time: 0.015s
```

After this command, serial `5B281JEA315841` disappeared from both
`adb devices -l` and `fastboot devices -l`. The first watch loop did not
observe the device returning on either transport. In the follow-up restore
proof, the phone returned to bootloader fastboot and reported `unlocked=yes`.

## Matching Restore Bundle

The official `CP1A.260405.005` factory zip was downloaded from Google's Pixel
10a table and verified against the published SHA-256:

```text
stallion-cp1a.260405.005-factory-3ad1a9c1.zip: OK
```

Staging metadata:

```text
input_sha256=3ad1a9c15f8aaaffa69c985b43858ebdf94198ed04caa8ec99d0047ea9c2bc07
checksum_status=verified
checksum_source=full-sha256
found_image_count=18
flash_all_count=2
```

Factory `android-info.txt` requirements match the pre-unlock bootloader
capture:

```text
require version-baseband=g5400i-251201-260127-B-14784805
require board=stallion
require version-bootloader=stallion-16.4-14791556
```

Boot-critical image checksums from the staged layout:

```text
2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea  images/init_boot.img
1ceccc8279e2c35e470eaffeecf98f77e8c5f6a08d9eaf31a008a473d4406b2e  images/boot.img
45ba2a125796ce162a2ea9c188cc5da3207a6c960b49010f9145c3b24ed0519e  images/bootloader-stallion-stallion-16.4-14791556.img
a9d1296f3079798ef91d2173b99e4d9bfe469a2cc596328b13e057107b407503  images/radio-stallion-g5400i-251201-260127-b-14784805.img
```

## Follow-Up Restore Command

The follow-up restore proof used:

```sh
ANDROID_SERIAL=5B281JEA315841 \
FASTBOOT_SERIAL=5B281JEA315841 \
EXPECTED_ADB_PRODUCT=stallion \
EXPECTED_FASTBOOT_PRODUCT=stallion \
PIXEL_RESTORE_SUBDIR=pixel-10a \
./scripts/restore-pixel-10-pro-xl-stock.sh --execute \
  /home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-cp1a.260405.005-factory-3ad1a9c1
```

## Result

Partial note superseded. Bootloader baseline and matching restore staging are
complete here; unlock and stock restore proof continued in
`docs/d6-fleet/runs/20260504T004408Z-p-lavender-stock-restore-proof.md`.
