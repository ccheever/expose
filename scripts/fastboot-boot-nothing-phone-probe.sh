#!/bin/bash
# Expose OS - Nothing Phone (4a) Pro temporary probe boot wrapper
# @ref LLP 0110#c-reversible-probe-execution-on-hardware - reserve-device execution should stay on the narrow temporary-boot path
# @ref LLP 0112#first-implementation-target - the first canonical Nothing evidence bundle should be built around the safest reversible stock-kernel probe path

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

if [ "$#" -ne 1 ]; then
    echo "Usage: $0 /path/to/nothing-phone-probe-boot-image.img" >&2
    echo "A Nothing-specific probe image must be provided explicitly." >&2
    exit 1
fi

BOOT_IMAGE="$1"

export EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-FroggerPro}"
export EXPECTED_FASTBOOT_PRODUCT="${EXPECTED_FASTBOOT_PRODUCT:-}"

exec "$SCRIPT_DIR/fastboot-boot-phase0.sh" "$BOOT_IMAGE"
