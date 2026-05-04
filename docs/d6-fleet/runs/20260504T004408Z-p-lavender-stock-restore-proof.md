# 20260504T004408Z P-LAVENDER Stock Restore Proof

Lane: `P-LAVENDER`
Attention: attended
Status: restore proof passed; post-restore ADB capture blocked on USB debugging
Classification: destructive official factory restore completed

## Purpose

Complete the P-LAVENDER restore proof after the operator confirmed the
bootloader unlock prompt. The phone returned to bootloader fastboot, reported
`unlocked=yes`, and the matching official `CP1A.260405.005` factory bundle was
flashed with the guarded, serial-pinned restore wrapper.

## Inputs

- Serial: `5B281JEA315841`
- Product: `stallion`
- Restore run:
  `/home/ccheever/expose-build/firmware/pixel-10a/restore-runs/20260504T004408Z`
- Factory layout:
  `/home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-cp1a.260405.005-factory-3ad1a9c1`
- Temporary run directory:
  `/home/ccheever/expose-build/tmp/20260504T002449Z-p-lavender-unlock-restore-proof`

## Unlock State

After the operator pressed the phone-side unlock confirmation, the device
returned to bootloader fastboot:

```text
5B281JEA315841         fastboot usb:4-2
unlocked: yes
product: stallion
```

## Command

```sh
ANDROID_SERIAL=5B281JEA315841 \
FASTBOOT_SERIAL=5B281JEA315841 \
EXPECTED_ADB_PRODUCT=stallion \
EXPECTED_FASTBOOT_PRODUCT=stallion \
PIXEL_RESTORE_SUBDIR=pixel-10a \
./scripts/restore-pixel-10-pro-xl-stock.sh --execute \
  /home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-cp1a.260405.005-factory-3ad1a9c1
```

## Restore Review

The restore reviewer passed:

```text
pass_count=16
gap_count=0
result=PASS
```

Review gates included:

- `execute=yes`
- `checksum_status=verified`
- `checksum_source=full-sha256`
- `device_product=stallion`
- `fastboot_serial=5B281JEA315841`
- `device_bootloader=stallion-16.4-14791556`
- `required_bootloader=stallion-16.4-14791556`
- `device_baseband=g5400i-251201-260127-B-14784805`
- `required_baseband=g5400i-251201-260127-B-14784805`
- transcript had no failure/error match
- transcript had completion/reboot markers

The restore transcript ended with `Rebooting` and `Finished. Total time:
59.800s` after flashing bootloader, radio, boot-chain partitions, logical
partitions, `userdata`, and `metadata`.

## Post-Restore Transport

After reboot, P-LAVENDER appeared to the host as Pixel MTP only:

```text
Bus 004 Device 023: ID 18d1:4ee1 Google Inc. Nexus/Pixel Device (MTP)
```

It did not appear in `adb devices -l` or `fastboot devices -l` during the
post-restore watch window. ADB stock capture failed because USB debugging was
not yet enabled/authorized on the newly wiped Android system:

```text
ERROR: Refusing serial '5B281JEA315841' product ''; expected 'stallion'.
```

## Result

Official stock restore proof is positive for the `CP1A.260405.005` factory
bundle. The remaining recovery-readiness gaps are post-restore stock Android
capture and post-restore bootloader capture, both blocked on attended USB
debugging/ADB authorization or a physical bootloader entry. No Pixel 10a D6
probe or custom image is authorized until those captures and a Pixel 10a
artifact review are complete.
