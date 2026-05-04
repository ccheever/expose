# 20260504T003755Z P-GREEN MAX77759 Boot Image Packaging

Lane: `P-GREEN`
Attention: unattended
Status: complete
Classification: host-only packaged boot artifact

## Purpose

Package the reviewed MAX77759 common/GKI diagnostic build as a Pixel boot image
that can later be paired with the proven `init_boot` wrapper lane. This was a
host-only build. No phone, ADB, fastboot, flash, unlock, or metadata write was
performed.

This artifact is not approved for a P-GREEN phone run until Green has unlock
and official restore proof, qualification smoke, and an attended board claim.

## Inputs

- Expose snapshot on `build-machine`:
  `/home/ccheever/projects/expose-p-green-main-20260504T003700Z`
- Stable build-machine link:
  `/home/ccheever/projects/expose-p-green-main`
- Local source commit archived into that snapshot:
  `01e0f4d47408d09bca5edf11313e812e6429f5ca`
- Builder enhancement commit:
  `01e0f4d` (`pixel: allow extra Kleaf fragments`)
- Common/GKI workspace:
  `/home/ccheever/expose-build/kernel/workspaces/pixel-green-max77759-usbsw-config-20260504T0026Z`
- Patched `common` head:
  `6eb5b2a8c46b6393ccde67a51f2e2f56277791c6`
- Extra defconfig fragment:
  `/home/ccheever/expose-build/kernel/workspaces/pixel-green-max77759-usbsw-config-20260504T0026Z/expose/llp0134/p_green_max77759/p_green_max77759_defconfig`
- Extra defconfig content:
  `CONFIG_TYPEC_TCPCI_MAXIM=y`
- Stock CP1A.260405.005 boot container:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273/images/boot.img`

The archived snapshot does not include `.git`, so the generated manifest records
`repo_commit=unknown`. The exact archived source commit is recorded above.

## Build Command

```sh
cd /home/ccheever/projects/expose-p-green-main

LABEL=p-green-max77759-usbsw-builtin-initramfs-pmsg-poll-handoff-001
OUT=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-images/$LABEL
CHECKOUT=/home/ccheever/expose-build/kernel/workspaces/pixel-green-max77759-usbsw-config-20260504T0026Z
EXTRA=$CHECKOUT/expose/llp0134/p_green_max77759/p_green_max77759_defconfig

LABEL="$LABEL" \
PROBE_TAG="$LABEL" \
CHECKOUT_DIR="$CHECKOUT" \
OUTPUT_DIR="$OUT" \
KLEAF_DIST_DIR="$OUT/kleaf-dist" \
BUILD_NUMBER=14739656 \
KLEAF_EXTRA_DEFCONFIG_FRAGMENT="$EXTRA" \
KLEAF_EXTRA_GIT_PROJECTS=common \
NATIVE_INIT_STAGE0_POLL_HANDOFF=1 \
NATIVE_INIT_STAGE0_PMSG_EVIDENCE=1 \
NATIVE_INIT_STAGE0_EXPLICIT_DEV=1 \
STAGE0_DWELL_SECONDS=3 \
BOOT_CMDLINE_APPEND="rdinit=/expose-init init=/expose-init expose.probe=$LABEL panic=30 tcpci_maxim.force_usb_comm_capable=1" \
./scripts/build-pixel-10-pro-xl-builtin-initramfs-boot-probe.sh
```

The builder now appends the MAX77759 fragment into the generated
built-in-initramfs fragment, then runs stamped Kleaf with
`--extra_git_project common`. This avoids the invalid shortcut of repacking the
prior MAX77759 dist without the generated built-in initramfs.

## Result

- Output directory:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-images/p-green-max77759-usbsw-builtin-initramfs-pmsg-poll-handoff-001`
- Boot image:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-images/p-green-max77759-usbsw-builtin-initramfs-pmsg-poll-handoff-001/boot.img`
- Boot image sha256:
  `2ba1d2acdd8f6493ba442135bce033845bfc361d8e9d889c0f76326a1b946749`
- `Image.lz4` sha256:
  `a00d95ea19f3392262ca561695cc74ef1f0e2bb31ae26f45798ae92964ca6d35`
- `Image` sha256:
  `da6cf16b9588028c09eed483c3b3289ac20ee2f8f7a2064d01d3457f37595f71`
- `gki-info.txt` sha256:
  `3880a9429ce8a98aa80f7963bd9716753c770709e647c68e9fdeeabd6cc75120`
- Native `/expose-init` sha256:
  `e051474259a39a50c0336686dab3d26ba1111cc8fa72f1c66c598e9655e8ba63`
- Kernel release:
  `6.6.102-android15-8-g6eb5b2a8c46b-dirty-ab14739656-4k`
- Build log:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-images/p-green-max77759-usbsw-builtin-initramfs-pmsg-poll-handoff-001/build.log`
- Kleaf log:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-images/p-green-max77759-usbsw-builtin-initramfs-pmsg-poll-handoff-001/kleaf-build.log`
- Manifest:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-images/p-green-max77759-usbsw-builtin-initramfs-pmsg-poll-handoff-001/manifest.txt`
- Kernel inspection summary:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-images/p-green-max77759-usbsw-builtin-initramfs-pmsg-poll-handoff-001/kernel-inspection-summary.txt`

Inspection reports `ramdisk_size=0`, which is expected for the stock
`boot.img` container. The Expose ramdisk is built into the kernel and confirmed
through `CONFIG_INITRAMFS_SOURCE`.

## Verification

Kernel inspection confirmed:

```text
CONFIG_BLK_DEV_INITRD=y
CONFIG_INITRAMFS_SOURCE="/home/ccheever/expose-build/initramfs/pixel-10-pro-xl-p-green-max77759-usbsw-builtin-initramfs-pmsg-poll-handoff-001/root"
CONFIG_TYPEC_TCPM=y
CONFIG_TYPEC_TCPCI=y
CONFIG_TYPEC_TCPCI_MAXIM=y
```

Kernel string checks found:

```text
tcpci_maxim.force_usb_comm_capable
Expose diagnostic forcing usb_comm capable true
```

The final boot header cmdline is:

```text
rdinit=/expose-init init=/expose-init expose.probe=p-green-max77759-usbsw-builtin-initramfs-pmsg-poll-handoff-001 panic=30 tcpci_maxim.force_usb_comm_capable=1
```

Kleaf stable status retained the patched common worktree identity:

```text
STABLE_SCMVERSIONS {"common": "-g6eb5b2a8c46b-dirty-ab14739656"}
STABLE_SOURCE_DATE_EPOCHS {"common": "1768788369"}
```

## Caveats

- This is still a public common/GKI comparison artifact, not a proven Pixel 10
  Pro XL Tensor device-kernel source build.
- It has not been run on P-GREEN or any other phone.
- It must not be flashed or booted unattended.
- The first eligible phone run still needs the P-GREEN attended unlock and
  official restore-proof capsule, then the qualification smoke, before any
  MAX77759/USB switch probe is allowed.
