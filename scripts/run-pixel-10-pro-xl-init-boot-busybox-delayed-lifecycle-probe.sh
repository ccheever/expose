#!/bin/bash
# Expose OS - Pixel 10 Pro XL delayed BusyBox lifecycle probe runner
# @ref LLP 0108#busybox-wrapper-process-proof-on-normal-boot — compare the known-good immediate linger path against a delay-only variant to isolate whether the delay/shell shape fails before any side-effect write occurs

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

WRAPPER_MODE="${WRAPPER_MODE:-linger-busybox-delayed-ps-with-build-prop}" \
BUSYBOX_DELAYED_LINGER_DELAY_SECONDS="${BUSYBOX_DELAYED_LINGER_DELAY_SECONDS:-20}" \
"$SCRIPT_DIR/run-pixel-10-pro-xl-init-boot-busybox-lifecycle-probe.sh" "$@"
