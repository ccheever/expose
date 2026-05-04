# 20260504T010126Z P-GREEN MAX77759 Init Boot Wrapper Build

Lane: `P-GREEN`
Attention: unattended
Status: complete
Classification: host-only packaged init_boot artifact

## Purpose

Prepare the future P-GREEN attended MAX77759 USB data-switch probe by pairing
the source-backed MAX77759 boot image with the proven Pixel direct-role/VBUS
root-port diagnostic `init_boot` wrapper shape from P-MUSTANG 017.

This was a host-only artifact build. No phone, ADB target command, fastboot
target command, flash, boot, restore, or metadata write was performed.

The artifact is not approved for a P-GREEN phone run until the post-restore
stock Android capture, post-restore unlocked bootloader capture, qualification
smoke, and attended hub/keyboard board claim have all passed.

## Inputs

- Expose snapshot on `build-machine`:
  `/home/ccheever/projects/expose-p-green-main-20260504T010126Z`
- Stable build-machine link:
  `/home/ccheever/projects/expose-p-green-main`
- Source commit archived into that snapshot:
  `241eb98b5e84ef997f2420a5aa48d546691d8a6d`
- Label:
  `p-green-max77759-usbsw-rootdiag-001-attended-wait`
- Paired MAX77759 boot image:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-images/p-green-max77759-usbsw-builtin-initramfs-pmsg-poll-handoff-001/boot.img`
- Paired MAX77759 boot image sha256:
  `2ba1d2acdd8f6493ba442135bce033845bfc361d8e9d889c0f76326a1b946749`
- Stock CP1A.260405.005 `init_boot.img` input:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273/unpacked/image/init_boot.img`
- Stock `init_boot.img` sha256:
  `65d428ae0f32fe69b43ef52263af5923c9d2dc651fa4b0defc6f878bde342ef7`
- Payload RC source:
  `src/phase0/nothing-builtin-init/payload/expose-pixel-direct-role-vbus-rootdiag-017-attended-wait.rc`
- Payload RC sha256:
  `58ff6dc43bfbb52574151318c7cfce1f02cfb20db099e453de123d7032c4ab70`
- Module load list source:
  `/home/ccheever/expose-build/images/p-green-max77759-usbsw-rootdiag-001-attended-wait/pixel-google-charger-gcpm.modules.load`
- Module load list sha256:
  `e2acc7277dd61b165829165d91737dfbe9326881511c9b4917bf7a553d8fde66`
- Supplemental module copy list sha256:
  `5f94a46c68ecae57792febb21e654984d845300eb8d9117e3b618bcfaa829578`
- Stock vendor_kernel_boot module source:
  `/home/ccheever/expose-build/images/pixel-vendor-kernel-boot-inventory-manual-20260429T014627Z/ramdisk/lib/modules`
- Supplemental module source:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/vendor-d4-displayfirst-extra-modules`

## Build Shape

The build used the Pixel `init_boot` wrapper builder with:

```text
WRAPPER_MODE=expose-init-poll-no-handoff-with-build-prop
EXPOSE_INIT_STAGE0_SECONDS=300
EXPOSE_INIT_STAGE0_CONTROL_SECONDS=240
EXPOSE_INIT_ENABLE_PMSG_EVIDENCE=1
EXPOSE_INIT_ENABLE_EXPLICIT_DEV=1
EXPOSE_INIT_ENABLE_LOAD_VENDOR_MODULES=1
EXPOSE_INIT_MODULE_LOAD_LIST_PATH=/expose-modules.load
EXPOSE_INIT_MODULE_BASE_DIR=/lib/modules
EXPOSE_INIT_MODULE_LOAD_PASSES=4
EXPOSE_INIT_ENABLE_STORAGE_PROBE=1
EXPOSE_INIT_ENABLE_UFS_DRIVER_DIAG=1
EXPOSE_INIT_ENABLE_CONTROL_PLANE=1
EXPOSE_INIT_ENABLE_DURABLE_EVIDENCE=1
EXPOSE_INIT_ENABLE_EXIT_BOOTLOADER=1
EXPOSE_INIT_ENABLE_PAYLOAD=1
```

The wrapper retains the 017 no-handoff payload timing: it waits for the
operator to move Green to the powered hub/keyboard, runs the direct role/VBUS
root-port diagnostic, records durable evidence to metadata if available, and
then exits bootloader for stock recovery flow.

## Result

- Output directory:
  `/home/ccheever/expose-build/images/p-green-max77759-usbsw-rootdiag-001-attended-wait`
- Built `init_boot.img`:
  `/home/ccheever/expose-build/images/p-green-max77759-usbsw-rootdiag-001-attended-wait/init_boot.img`
- Built `init_boot.img` sha256:
  `e49ff8b201c199c0a8c1d3ec95ad343380a083c2b4bd71d95a33bf769badf8d0`
- Build log sha256:
  `1828aca28c0100e4b40f1aebb44b737dc8002f846b716249a47bb04dae7a9c04`
- Inputs file sha256:
  `55d240db3472e3e827bbe41e554160b336da92dbfc12f8d376f2a98d713a4c32`
- `SHA256SUMS`:
  `/home/ccheever/expose-build/images/p-green-max77759-usbsw-rootdiag-001-attended-wait/SHA256SUMS`

Important embedded file hashes:

```text
3fb660db7c4ff5398e369c34f4ab870a9fabe769b010a61deb0c2e495a0dc058  work/root/init
01ad8c850f97b12d44b9a47d5b570631398a130a5725b5f95e7c7e502d9716eb  work/root/init.expose-stock
dcb6717f5071784405a8168fc2941268925af8040a7019fd3653748fa501ab7c  work/root/expose-tool
58ff6dc43bfbb52574151318c7cfce1f02cfb20db099e453de123d7032c4ab70  work/root/expose-rc
e2acc7277dd61b165829165d91737dfbe9326881511c9b4917bf7a553d8fde66  work/root/expose-modules.load
```

## Verification

The repacked `init_boot.img` unpack check reported:

```text
boot magic: ANDROID!
kernel_size: 0
ramdisk size: 4682697
os version: 16.0.0
os patch level: 2026-04
boot image header version: 4
boot.img signature size: 0
```

The stock AVB properties retained by the wrapper input are:

```text
Partition Name:        init_boot
Rollback Index:        1775347200
Prop: com.android.build.init_boot.os_version -> '16'
Prop: com.android.build.init_boot.fingerprint -> 'google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys'
Prop: com.android.build.init_boot.security_patch -> '2026-04-05'
```

Module verification:

```text
load_module_count=115
copy_module_count=18
root_module_count=18
```

The `init_boot` ramdisk embeds only the 18 supplemental modules from the D4
display/keyboard lane. The 115-entry load list targets modules supplied at
runtime by the stock vendor_kernel_boot ramdisk. The critical USB/MAX77759
load-list dependencies were found in that stock vendor_kernel_boot module
inventory:

```text
3b5f3371fc940e92a4b723a2ec4167a38f93ea7139cdd0b7adb8545c6189fe1a  dwc3-google.ko
6037fbeec189e2456edd14d29a7c86ef43aa3bfe4838371b3e2d04aecb088692  tcpci_max777x9_spmi.ko
9b6ea710215fb2f95648df1d6fbd7b310c5d9d0df34071209b17c0da250eb6dc  google-usb-phy.ko
f355ccaedc01e61fd0bb2c899f3e780b1853e7311437193c8c9aa3c369c44077  max77759_helper.ko
0f1a521c50ef2b2c42f6fd1188b6282c60bd5edbac6f390de4a63d4f22e4e683  tcpci_max77759.ko
9ce13d533533ac6c9f5a6c37e43ba6d6cd0cf6b164ab495869ba8f961d0844a6  xhci-sideband.ko
```

String checks in `work/expose-init` and `work/expose-tool` found the Green
label plus the direct-role, xHCI, desired-role, durable evidence, and control
plane paths used by the 017 payload shape.

## Caveats

- This artifact has not been booted or flashed on P-GREEN.
- P-GREEN is currently post-restore but not fully recaptured; at
  2026-05-04T01:08Z it was still absent from ADB and fastboot.
- Do not run this while the operator is away. The intended run requires the
  operator to move Green to the powered hub/keyboard during the switch window.
- Do not combine this with metadata rootfs writes or any other destructive D6
  experiment. The MAX77759 data-switch run is the only new variable this
  artifact is allowed to exercise once the lane gates pass.
