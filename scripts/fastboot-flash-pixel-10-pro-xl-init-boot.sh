#!/bin/bash
# Expose OS - Pixel 10 Pro XL guarded init_boot flash wrapper
# @ref LLP 0108#busybox-wrapper-process-proof-on-normal-boot — Pixel probe runners need an explicit-risk, serial-pinned init_boot flash path that targets mustang rather than inheriting Nothing-phone defaults

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

export EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-mustang}"
export EXPECTED_FASTBOOT_PRODUCT="${EXPECTED_FASTBOOT_PRODUCT:-mustang}"

"$SCRIPT_DIR/fastboot-flash-active-init-boot.sh" --i-understand-edl-risk "$@"
