# 20260504T021644Z P-LAVENDER Storage Layout Static Review

Lane: `P-LAVENDER`
Attention: unattended
Status: static storage facts recorded; no write approval
Classification: retained capture review / no phone command

## Purpose

Extract the Pixel 10a storage facts already present in retained P-LAVENDER
admission and pre-unlock bootloader captures. This is host-side review only. It
does not call `adb`, `fastboot`, reboot, flash, or write storage.

## Inputs

- Stock admission bundle:
  `/home/ccheever/expose-build/firmware/pixel-10a/stock-state/20260503T233342Z-p-lavender-admission-final`
- Pre-unlock bootloader bundle:
  `/home/ccheever/expose-build/firmware/pixel-10a/bootloader-state/20260504T002511Z-p-lavender-pre-unlock-locked`

The apparent directory
`/home/ccheever/expose-build/firmware/pixel-10a/stock-state/20260504T004635Z-p-lavender-post-restore-stock`
is not a valid stock capture: it contains only transport listing files and no
`summary.txt`, `getprop.txt`, or `/dev/block/by-name` capture.

## Facts

Initial stock Android reported:

```text
serial=5B281JEA315841
product=stallion
build_fingerprint=google/stallion/stallion:16/BD6A.251031.001.A4/14430399:user/release-keys
slot_suffix=_a
bootloader_state=locked
verifiedbootstate=green
flash_locked=1
```

The stock `/dev/block/by-name` mapping includes:

```text
metadata -> /dev/block/sda10
userdata -> /dev/block/sda34
super -> /dev/block/sda33
boot_a -> /dev/block/sda13
boot_b -> /dev/block/sda23
init_boot_a -> /dev/block/sda14
init_boot_b -> /dev/block/sda24
vendor_boot_a -> /dev/block/sda15
vendor_boot_b -> /dev/block/sda25
vendor_kernel_boot_a -> /dev/block/sda16
vendor_kernel_boot_b -> /dev/block/sda26
```

Fastboot before unlock reported:

```text
product=stallion
current-slot=b
unlocked=no
partition-size:metadata=0x4000000
partition-size:userdata=0x1b51a15000
partition-size:super=0x1fc800000
has-slot:metadata=no
has-slot:userdata=no
has-slot:super=no
```

## Interpretation

These retained facts make `metadata` the same size class as the Pixel 10 Pro XL
candidate (`64 MiB`) and confirm it is non-slotted on Pixel 10a. They are still
not enough to approve a write:

- the facts are from pre-restore stock and pre-unlock bootloader captures;
- the post-restore stock Android recapture is missing;
- the post-restore unlocked bootloader recapture is missing;
- the immediate active slot must be captured before any `init_boot` flash;
- a Pixel 10a storage/write capsule and board claim would still be required.

## Result

P-LAVENDER now has retained static storage facts for host-side planning. No
metadata, userdata, or rootfs write is authorized.
