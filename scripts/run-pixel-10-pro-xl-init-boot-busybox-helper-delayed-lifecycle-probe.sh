#!/bin/bash
# Expose OS - Pixel 10 Pro XL helper-delayed BusyBox lifecycle probe runner
# @ref LLP 0108#busybox-wrapper-process-proof-on-normal-boot — compare the failing delayed-subshell path against a standalone helper-script delay to isolate whether the wrapper subshell shape is the culprit

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

WRAPPER_MODE="${WRAPPER_MODE:-linger-busybox-helper-delayed-ps-with-build-prop}" \
BUSYBOX_HELPER_DELAY_SECONDS="${BUSYBOX_HELPER_DELAY_SECONDS:-20}" \
"$SCRIPT_DIR/run-pixel-10-pro-xl-init-boot-busybox-lifecycle-probe.sh" "$@"
