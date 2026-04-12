#!/bin/bash
# Expose OS - Pixel 10 Pro XL temporary probe boot wrapper
# @ref LLP 0105#phase-1-boot-chain-and-observability — Pixel probe work should start with reversible temporary boots before persistent flashing

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

if [ "$#" -ne 1 ]; then
    echo "Usage: $0 /path/to/pixel-10-pro-xl-probe-boot-image.img" >&2
    echo "A Pixel-specific probe image must be provided explicitly." >&2
    exit 1
fi

BOOT_IMAGE="$1"

export EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-mustang}"
export EXPECTED_FASTBOOT_PRODUCT="${EXPECTED_FASTBOOT_PRODUCT:-mustang}"

exec "$SCRIPT_DIR/fastboot-boot-phase0.sh" "$BOOT_IMAGE"
