#!/bin/bash
# Expose OS Phase 0 — temporary boot wrapper
# @ref LLP 0058#step-0-boot-linux-and-secondary-target-feasibility — use temporary fastboot boot before writing any persistent partition

set -euo pipefail

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
BOOT_IMAGE="${1:-$EXPOSE_BUILD_ROOT/images/boot-expose.img}"

if [ ! -f "$BOOT_IMAGE" ]; then
    echo "ERROR: Boot image not found: $BOOT_IMAGE" >&2
    exit 1
fi

if ! command -v adb >/dev/null 2>&1; then
    echo "ERROR: adb is required." >&2
    exit 1
fi

if ! command -v fastboot >/dev/null 2>&1; then
    echo "ERROR: fastboot is required." >&2
    exit 1
fi

echo "Rebooting device to bootloader"
adb reboot bootloader

for _ in $(seq 1 45); do
    if fastboot devices | grep -q .; then
        break
    fi
    sleep 1
done

if ! fastboot devices | grep -q .; then
    echo "ERROR: Device did not appear in fastboot mode." >&2
    exit 1
fi

echo "Temporarily booting $BOOT_IMAGE"
fastboot boot "$BOOT_IMAGE"
