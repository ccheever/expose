#!/bin/bash
# Expose OS Phase 0 — build a generic ARM64 + Qualcomm probe kernel
# @ref LLP 0058#step-0-boot-linux-and-secondary-target-feasibility — the first boot experiment needs a minimal kernel with enough built-in support to reach early userspace and, ideally, show something on-screen
# @ref LLP 0099#upstream-kernel-reality-check — upstream does not yet have a Nothing Phone sm7750 device tree, so this script builds a probe kernel rather than pretending to produce final device support

set -euo pipefail

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
if [ -n "${KERNEL_SRC_DIR:-}" ]; then
    KERNEL_SRC_DIR="$KERNEL_SRC_DIR"
elif [ -d "$EXPOSE_BUILD_ROOT/kernel/linux" ]; then
    KERNEL_SRC_DIR="$EXPOSE_BUILD_ROOT/kernel/linux"
else
    # Backward-compatible fallback for older local layouts.
    KERNEL_SRC_DIR="$EXPOSE_BUILD_ROOT/linux"
fi
KERNEL_IMAGE="$KERNEL_SRC_DIR/arch/arm64/boot/Image.gz"

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

require_command make
require_command aarch64-linux-gnu-gcc

if [ ! -d "$KERNEL_SRC_DIR" ]; then
    echo "ERROR: Kernel source directory not found: $KERNEL_SRC_DIR" >&2
    exit 1
fi

if [ ! -x "$KERNEL_SRC_DIR/scripts/config" ]; then
    echo "ERROR: scripts/config not found in $KERNEL_SRC_DIR" >&2
    exit 1
fi

echo "Preparing Phase 0 kernel tree in $KERNEL_SRC_DIR"
(
    cd "$KERNEL_SRC_DIR"

    # Clean between config pivots so stale parallel-build state does not leak
    # between probe kernels.
    make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- clean >/dev/null
    make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- defconfig >/dev/null

    scripts/config \
        --enable ARCH_QCOM \
        --enable QCOM_GENI_SE \
        --enable SERIAL_MSM \
        --enable SERIAL_MSM_CONSOLE \
        --enable SERIAL_QCOM_GENI \
        --enable SERIAL_QCOM_GENI_CONSOLE \
        --enable QRTR \
        --enable QCOM_SMEM \
        --enable DEVTMPFS \
        --enable DEVTMPFS_MOUNT \
        --enable BLK_DEV_INITRD \
        --enable PRINTK_TIME \
        --enable MAGIC_SYSRQ \
        --set-val PANIC_TIMEOUT 30 \
        --enable DRM \
        --enable DRM_FBDEV_EMULATION \
        --enable DRM_MSM \
        --enable DRM_MSM_DPU \
        --enable DRM_MSM_DSI \
        --enable FB \
        --enable FRAMEBUFFER_CONSOLE \
        --enable VT \
        --enable VT_CONSOLE \
        --disable QCOM_OCMEM \
        --enable QCOM_LLCC

    make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- olddefconfig >/dev/null

    echo "Phase 0 kernel config summary:"
    egrep '^(CONFIG_(ARCH_QCOM|QCOM_GENI_SE|SERIAL_MSM|SERIAL_MSM_CONSOLE|SERIAL_QCOM_GENI|SERIAL_QCOM_GENI_CONSOLE|QRTR|QCOM_SMEM|DEVTMPFS|DEVTMPFS_MOUNT|BLK_DEV_INITRD|PRINTK_TIME|MAGIC_SYSRQ|PANIC_TIMEOUT|DRM|DRM_FBDEV_EMULATION|DRM_MSM|DRM_MSM_DPU|DRM_MSM_DSI|FB|FRAMEBUFFER_CONSOLE|VT|VT_CONSOLE|QCOM_LLCC))=' .config

    make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- -j"$(nproc)" Image.gz
)

if [ ! -f "$KERNEL_IMAGE" ]; then
    echo "ERROR: Expected kernel image missing: $KERNEL_IMAGE" >&2
    exit 1
fi

echo "Created kernel image:"
ls -lh "$KERNEL_IMAGE"
sha256sum "$KERNEL_IMAGE"
