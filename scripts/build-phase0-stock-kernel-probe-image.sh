#!/bin/bash
# Expose OS Phase 0 — build a temporary boot image using the stock Nothing kernel
# @ref LLP 0058#step-0-boot-linux-and-secondary-target-feasibility — early bring-up should prefer temporary boot images before touching persistent partitions
# @ref LLP 0099#first-temporary-boot-probe — the blind upstream-kernel probe reached the splash screen but gave poor observability, so the next probe reuses the stock kernel while keeping stock vendor_boot and dtbo in place
# @ref LLP 0099#stock-kernel-init-path-discriminator — the stock-kernel builder also supports alternate init-path discrimination without writing any partition

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
ARCHIVE_ROOT="${ARCHIVE_ROOT:-$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635}"
STOCK_KERNEL_IMAGE="${STOCK_KERNEL_IMAGE:-$ARCHIVE_ROOT/unpacked/boot/kernel}"
OUTPUT_IMAGE="${OUTPUT_IMAGE:-$EXPOSE_BUILD_ROOT/images/boot-expose-stock-kernel.img}"
PROBE_INIT_PATH="${PROBE_INIT_PATH:-/init}"
PROBE_CMDLINE="${PROBE_CMDLINE:-rdinit=$PROBE_INIT_PATH init=$PROBE_INIT_PATH rootwait ro ignore_loglevel printk.devkmsg=on printk.console_no_auto_verbose=1 qcom_geni_serial.con_enabled=1 msm_drm.dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe panic=30}"
PROBE_MARKER="${PROBE_MARKER:-}"

if [ ! -f "$STOCK_KERNEL_IMAGE" ]; then
    echo "ERROR: Stock kernel image not found: $STOCK_KERNEL_IMAGE" >&2
    echo "Unpack a stock FroggerPro boot bundle first." >&2
    exit 1
fi

PROBE_CMDLINE_EFFECTIVE="$PROBE_CMDLINE"
if [ -n "$PROBE_MARKER" ]; then
    PROBE_CMDLINE_EFFECTIVE="$PROBE_CMDLINE_EFFECTIVE expose_probe=$PROBE_MARKER"
fi

echo "Stock-kernel probe parameters:"
echo "  stock kernel: $STOCK_KERNEL_IMAGE"
echo "  init path:    $PROBE_INIT_PATH"
echo "  marker:       ${PROBE_MARKER:-<none>}"
echo "  cmdline:      $PROBE_CMDLINE_EFFECTIVE"

EXTRA_INIT_PATHS="$PROBE_INIT_PATH" "$SCRIPT_DIR/build-phase0-initramfs.sh"

KERNEL_IMAGE="$STOCK_KERNEL_IMAGE" \
OUTPUT_IMAGE="$OUTPUT_IMAGE" \
CMDLINE="$PROBE_CMDLINE_EFFECTIVE" \
"$SCRIPT_DIR/build-nothing-phone-boot-image.sh"
