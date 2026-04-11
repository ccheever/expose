#!/bin/bash
# Expose OS Phase 0 — assemble a temporary Nothing Phone boot image
# @ref LLP 0066#why-android-boot-images-for-boot-init_boot-vendor_boot — the bootloader expects Android boot image structures on target devices
# @ref LLP 0099#bootloader-and-partition-facts — this device exposes separate boot, init_boot, vendor_boot, and dtbo partitions, so Phase 0 only replaces boot.img and leaves stock vendor boot metadata in place
# @ref LLP 0099#stock-bootargs-clues — stock bootargs disable the Qualcomm serial console and carry the panel selector via boot metadata, so the probe cmdline should bias toward framebuffer visibility and explicit initramfs handoff

set -euo pipefail

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
IMAGES_DIR="$EXPOSE_BUILD_ROOT/images"
KERNEL_IMAGE="${KERNEL_IMAGE:-$EXPOSE_BUILD_ROOT/linux/arch/arm64/boot/Image.gz}"
RAMDISK_IMAGE="${RAMDISK_IMAGE:-$IMAGES_DIR/initramfs.cpio.gz}"
OUTPUT_IMAGE="${OUTPUT_IMAGE:-$IMAGES_DIR/boot-expose.img}"
MKBOOTIMG_PY="${MKBOOTIMG_PY:-$EXPOSE_BUILD_ROOT/mkbootimg/mkbootimg.py}"
CMDLINE="${CMDLINE:-console=tty0 console=ttyMSM0,115200n8 rdinit=/init init=/init rootwait ro ignore_loglevel printk.devkmsg=on printk.console_no_auto_verbose=1 qcom_geni_serial.con_enabled=1 msm_drm.dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe clk_ignore_unused pd_ignore_unused panic=30}"
HEADER_VERSION="${HEADER_VERSION:-4}"
OS_VERSION="${OS_VERSION:-}"
OS_PATCH_LEVEL="${OS_PATCH_LEVEL:-}"

require_file() {
    if [ ! -f "$1" ]; then
        echo "ERROR: Required file not found: $1" >&2
        exit 1
    fi
}

require_file "$KERNEL_IMAGE"
require_file "$RAMDISK_IMAGE"

if [ -x "$MKBOOTIMG_PY" ]; then
    MKBOOTIMG=(python3 "$MKBOOTIMG_PY")
elif command -v mkbootimg >/dev/null 2>&1; then
    MKBOOTIMG=(mkbootimg)
else
    echo "ERROR: mkbootimg not found. Install it or set MKBOOTIMG_PY." >&2
    exit 1
fi

mkdir -p "$IMAGES_DIR"

echo "Building Android boot image:"
echo "  kernel:  $KERNEL_IMAGE"
echo "  ramdisk: $RAMDISK_IMAGE"
echo "  header:  v$HEADER_VERSION"
echo "  output:  $OUTPUT_IMAGE"

MKBOOTIMG_ARGS=(
    --kernel "$KERNEL_IMAGE"
    --ramdisk "$RAMDISK_IMAGE"
    --cmdline "$CMDLINE"
    --header_version "$HEADER_VERSION"
    --output "$OUTPUT_IMAGE"
)

if [ -n "$OS_VERSION" ]; then
    MKBOOTIMG_ARGS+=(--os_version "$OS_VERSION")
fi

if [ -n "$OS_PATCH_LEVEL" ]; then
    MKBOOTIMG_ARGS+=(--os_patch_level "$OS_PATCH_LEVEL")
fi

"${MKBOOTIMG[@]}" "${MKBOOTIMG_ARGS[@]}"

sha256sum "$OUTPUT_IMAGE"
