# 20260504T001544Z P-LAVENDER Stock Init Boot Component Analysis

Lane: `P-LAVENDER`
Attention: unattended
Status: complete
Classification: host-side stock factory image analysis only

## Purpose

Analyze the stock Pixel 10a `init_boot.img` from the verified official
`BD6A.251031.001.A4` factory bundle before any Pixel 10a custom boot image is
eligible for consideration. This run does not touch a phone, does not claim
board resources, and does not authorize flashing or D6 probes.

## Inputs

- Device lane: Pixel 10a Lavender, serial `5B281JEA315841`
- Product: `stallion`
- Stock build: `BD6A.251031.001.A4`
- Factory bundle:
  `/home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-bd6a.251031.001.a4-factory-7420a527`
- Analysis output:
  `/home/ccheever/expose-build/images/pixel-init-boot-stock-component-analysis-20260504T001544Z`
- Analyzer:
  `scripts/analyze-pixel-10-pro-xl-init-boot-stock-components.sh`

## Command

```sh
ssh build-machine 'tmp=$(mktemp /tmp/analyze-pixel-initboot.XXXXXX.sh); cat > "$tmp"; chmod +x "$tmp"; "$tmp" "$HOME/expose-build/firmware/pixel-10a/factory-images/stallion-bd6a.251031.001.a4-factory-7420a527"; rc=$?; rm -f "$tmp"; exit $rc' \
  < scripts/analyze-pixel-10-pro-xl-init-boot-stock-components.sh
```

## Result

The analyzer completed successfully.

- `ramdisk_regular_file_count=5`
- `ramdisk_symlink_count=7`
- Regular files:
  `/init`, `/system/bin/snapuserd_ramdisk`,
  `/system/bin/toolbox_ramdisk`, `/system/etc/init/snapuserd.rc`,
  `/system/etc/ramdisk/build.prop`
- Toolbox ramdisk applets:
  `getevent,getprop,modprobe,setprop,start,stop`
- `/system/bin/snapuserd` in the ramdisk is a symlink to
  `snapuserd_ramdisk`.
- Ramdisk `init` and system `init` are different binaries:
  - ramdisk `init` sha256
    `47e64fc61e210cccad93bf8058fc829539482ba05fd80cb98db77b72cffb5070`
  - system `init` sha256
    `acb6e69e98f8b81f85bc4c14c9d2a2573605def64f3c68356360d89864a27ef3`
- Ramdisk `snapuserd_ramdisk` and system `snapuserd` are different binaries:
  - ramdisk `snapuserd_ramdisk` sha256
    `67f0602bafaa3ed641b6fc56e3fdfebd401a01a7bde58ddf7bd69dda00c6b6ff`
  - system `snapuserd` sha256
    `f2d678c6e66087fb1c69d0e323beb4c28dfcc8ef3dfe9d5e53f11f4808ac2944`
- Ramdisk `init` string references include `snapuserd_ramdisk`,
  `/system/bin/snapuserd`, `/system/etc/ramdisk/build.prop`,
  `/debug_ramdisk`, and `/second_stage_resources`; it does not reference
  `toolbox_ramdisk`.
- The system image has `/etc/init/snapuserd.rc`, but does not have
  `/system/etc/ramdisk/build.prop`, `/etc/ramdisk/build.prop`,
  `/system/bin/snapuserd_ramdisk`, `/bin/snapuserd_ramdisk`,
  `/system/bin/toolbox_ramdisk`, or `/bin/toolbox_ramdisk`.

## Gate Status

This closes only a host-side stock component analysis gap for the Pixel 10a
factory image. P-LAVENDER remains blocked from D6 probes, custom boot images,
flashing, and destructive storage work until bootloader-side baseline, unlock
transition, and physical restore proof are recorded.
