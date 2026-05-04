# P-LAVENDER Exynos D1/D4 Handoff 007 Run Capsule

Time: 2026-05-04T20:02:42Z
Lane: P-LAVENDER
Serial: `5B281JEA315841`
Host: `build-machine`
Status: queued; blocked by active P-GREEN shared-resource claims

## Purpose

Run the reviewed H007 artifact through the same reversible Lavender handoff path
used for H005. H007 keeps H006's narrow I2C-controller module addition and adds
`ro.bootimage.expose.modkeys` so the run can explain key-module load status if
the bind state remains negative.

This capsule uses the confirmed-fastboot wait wrapper. H005 proved that the
phone can remain briefly visible to fastboot immediately after `fastboot boot`
and still return to ADB later with retained markers, so a transient fastboot
listing is not by itself a stop condition.

## Required Claims

Before execution, `docs/d6-fleet/board.md` and
`$HOME/.expose/d6-fleet/locks/` must both show fresh P-LAVENDER ownership for:

- `operator`
- `build-machine-adb-server`
- `build-machine-fastboot`
- `build-machine-usb-p-lavender`
- `pixel-destructive-write`

The `operator` claim is for standby recovery only. No routine cable move,
powered hub, keyboard input, visual observation, supplier bind, USB role force,
payload, or metadata/rootfs write is part of this run.

## Inputs

- Probe `init_boot.img`:
  `/home/ccheever/expose-build/images/p-lavender-exynos-d1d4-handoff-007/init_boot.img`
- Probe `init_boot.img` SHA-256:
  `a8c2b71051d267723d46d63b4c368e62140fb45d45997a739936990056c91a3c`
- Probe `boot.img`:
  `/home/ccheever/expose-build/firmware/pixel-10a/probe-images/p-lavender-common-gki-builtin-initramfs-poll-handoff-001/boot.img`
- Probe `boot.img` SHA-256:
  `168b03e15c4dc1fdaa71c245a16a1345a38bd1a1dc219b24026f508edd3886d2`
- Stock restore `init_boot.img`:
  `/home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-cp1a.260405.005-factory-3ad1a9c1/unpacked/image/init_boot.img`
- Stock restore `init_boot.img` SHA-256:
  `2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea`
- Artifact review:
  `docs/d6-fleet/runs/20260504T195924Z-p-lavender-exynos-d1d4-handoff-007-artifact-review.md`

## Execution Command

Run from `build-machine` after claims and locks align:

```sh
cd /tmp/expose-p-lavender-watch
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
RUN_DIR="/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-exynos-d1d4-handoff-runs/$STAMP"
mkdir -p "$RUN_DIR"
ANDROID_SERIAL=5B281JEA315841 \
FASTBOOT_SERIAL=5B281JEA315841 \
PIXEL_PROBE_SUBDIR=pixel-10a \
PIXEL_FACTORY_SUBDIR=pixel-10a \
PIXEL_FACTORY_BUNDLE_GLOB='stallion-*' \
PIXEL_STOCK_FACTORY_BUNDLE=stallion-cp1a.260405.005-factory-3ad1a9c1 \
PIXEL_IMAGE_LABEL=p-lavender-exynos-d1d4-handoff-007 \
PIXEL_PROBE_TAG_PREFIX=p_lavender_exynos_d1d4_handoff_007 \
PIXEL_SUMMARY_LABEL=p-lavender-exynos-d1d4-handoff-007 \
PROBE_BOOT_IMAGE=/home/ccheever/expose-build/firmware/pixel-10a/probe-images/p-lavender-common-gki-builtin-initramfs-poll-handoff-001/boot.img \
PROBE_INIT_BOOT_IMAGE=/home/ccheever/expose-build/images/p-lavender-exynos-d1d4-handoff-007/init_boot.img \
STOCK_INIT_BOOT_IMAGE=/home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-cp1a.260405.005-factory-3ad1a9c1/unpacked/image/init_boot.img \
SUMMARY_PATH="$RUN_DIR/p-lavender-exynos-d1d4-handoff-007.summary.txt" \
SKIP_INIT_BOOT_BUILD=1 \
EXPECTED_ADB_PRODUCT=stallion \
EXPECTED_FASTBOOT_PRODUCT=stallion \
WRAPPER_MODE=expose-init-poll-handoff-with-build-prop \
CONTROL_PROP_KEY=ro.bootimage.build.id \
CONTROL_PROP_VALUE=CP1A.260405.LAVD1D4H007 \
TARGET_PROCESS_NAME=expose-init \
TARGET_PROCESS_PREFIX=p-lavender-expose-init \
TARGET_PROCESS_DISPLAY_NAME=LavenderExposeInit \
EXPOSE_INIT_STAGE0_SECONDS=10 \
EXPOSE_INIT_ENABLE_PMSG_EVIDENCE=1 \
EXPOSE_INIT_ENABLE_EXPLICIT_DEV=1 \
EXPOSE_INIT_ENABLE_LOAD_VENDOR_MODULES=1 \
EXPOSE_INIT_MODULE_LOAD_LIST_PATH=/expose-stage0-modules.load \
EXPOSE_INIT_MODULE_LOAD_SOURCE=/home/ccheever/expose-build/images/p-lavender-exynos-d1d4-handoff-007/module-plan/expose-stage0-modules.load \
EXPOSE_INIT_MODULE_BASE_DIR=/lib/modules \
EXPOSE_INIT_MODULE_LOAD_PASSES=4 \
EXPOSE_INIT_ENABLE_STORAGE_PROBE=1 \
EXPOSE_INIT_ENABLE_UFS_DRIVER_DIAG=1 \
EXPOSE_INIT_ENABLE_DISPLAY_DRIVER_DIAG=1 \
EXPOSE_INIT_ENABLE_DISPLAY_SUPPLIER_BIND_DIAG=0 \
EXPOSE_INIT_ENABLE_PRE_KEYBOARD_STATUS=1 \
EXPOSE_INIT_ENABLE_BOOT_PROP_MARKER=1 \
EXPOSE_INIT_BOOT_PROP_MARKER_PATH=/system/etc/ramdisk/build.prop \
EXPOSE_INIT_BOOT_PROP_MARKER_KEY=ro.bootimage.build.uuid \
EXPOSE_INIT_BOOT_PROP_MARKER_PREFIX=ro.bootimage.expose \
WAIT_FOR_ADB_SECONDS=180 \
FASTBOOT_RETURN_CONFIRM_SECONDS=5 \
WAIT_FOR_BOOT_COMPLETED_SECONDS=120 \
EARLY_CAPTURE_WINDOW_SECONDS=45 \
scripts/run-pixel-10-pro-xl-common-gki-init-boot-wrapper-probe.sh
```

## Stop Conditions

- Board/lock mismatch or any non-P-LAVENDER owner for required resources
- Wrong serial, wrong product, missing ADB authorization, or unexpected fastboot
  target
- Probe image SHA mismatch
- No USB/ADB/fastboot evidence after the temporary boot
- Automatic stock restore fails or Android does not return with stock
  `ro.bootimage.build.id=CP1A.260405.005`

If automatic restore fails and the phone is not visible to ADB/fastboot, use
`say` once and ask the operator for the exact physical recovery action needed.

## Fallback Capture And Restore

If the runner exits before stock restore but the phone later returns to ADB,
capture the retained marker channel before restoring:

```sh
RUN_DIR="${RUN_DIR:-/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-exynos-d1d4-handoff-runs/$STAMP}"
CAPTURE_DIR="$RUN_DIR/post-run-adb-capture-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$CAPTURE_DIR"
adb -s 5B281JEA315841 get-state >"$CAPTURE_DIR/basic.txt"
adb -s 5B281JEA315841 shell getprop >>"$CAPTURE_DIR/getprop.txt"
grep -F '[ro.bootimage.expose.' "$CAPTURE_DIR/getprop.txt" >"$CAPTURE_DIR/props.filtered.txt" || true
adb -s 5B281JEA315841 shell 'ls -l /sys/bus/platform/devices/108d0000.hsi2c /sys/bus/i2c/devices/i2c-6 /sys/bus/i2c/devices/6-0025 /sys/class/usb_role/max77759tcpc@25-role-switch /sys/class/devlink/i2c:6-0025--platform:11100000.phy /sys/bus/platform/devices/11100000.phy /sys/bus/platform/devices/11210000.dwc3 /sys/bus/platform/devices/11210000.usb 2>&1' >"$CAPTURE_DIR/stallion-supplier-nodes.txt" || true
adb -s 5B281JEA315841 shell 'ls -l /sys/class/drm/card0 /dev/dri /dev/dri/card0 2>&1; ls /sys/bus/platform/devices | grep -E "exynos-drm|drmdsim|drmdecon|gs-drm-connector|panel" || true' >"$CAPTURE_DIR/display-nodes.txt" || true
sha256sum "$CAPTURE_DIR"/* >"$CAPTURE_DIR/SHA256SUMS"
```

Then restore stock `init_boot_b` from serial-pinned bootloader fastboot:

```sh
adb -s 5B281JEA315841 reboot bootloader
fastboot -s 5B281JEA315841 getvar product
fastboot -s 5B281JEA315841 getvar current-slot
fastboot -s 5B281JEA315841 flash init_boot_b /home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-cp1a.260405.005-factory-3ad1a9c1/unpacked/image/init_boot.img
fastboot -s 5B281JEA315841 set_active b
fastboot -s 5B281JEA315841 reboot
adb -s 5B281JEA315841 wait-for-device
adb -s 5B281JEA315841 shell getprop sys.boot_completed
adb -s 5B281JEA315841 shell getprop ro.bootimage.build.id
```

## Expected Evidence

Positive discriminator evidence is retained `ro.bootimage.expose.*`, especially:

- `stali2c6`, `staltcpcb`, `stalrole`, `stalphb`, `staldwc3b`, `stalusbb`
- `stalpanelb`, `stalcard0`, `stalcard0dev`
- `modkeys`

This run does not claim D6 unless it unexpectedly reaches display/input/rootfs
proof, which is not expected from this diagnostic artifact.
