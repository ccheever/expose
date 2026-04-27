#!/bin/bash
# Expose OS - Nothing Phone (4a) Pro stock boot.img transient control probe

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

BOOT_IMAGE="${BOOT_IMAGE:-${STOCK_BOOT_IMAGE:-}}"
if [ -z "$BOOT_IMAGE" ]; then
    BOOT_IMAGE="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/image-boot/boot.img"
fi

PROBE_LABEL="${PROBE_LABEL:-stock-boot-control}" \
BOOT_IMAGE="$BOOT_IMAGE" \
"$SCRIPT_DIR/run-nothing-phone-boot-probe.sh"
