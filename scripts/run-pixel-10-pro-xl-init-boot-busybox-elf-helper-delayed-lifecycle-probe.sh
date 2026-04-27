#!/bin/bash
# Expose OS - Pixel 10 Pro XL ELF-helper-delayed BusyBox lifecycle probe runner
# @ref LLP 0108#busybox-wrapper-process-proof-on-normal-boot — shell/helper-script indirection failed even at zero delay, so the next discriminating step is a tiny native AArch64 helper that sleeps and then execs BusyBox without a shell interpreter

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

WRAPPER_MODE="${WRAPPER_MODE:-linger-busybox-elf-helper-delayed-ps-with-build-prop}" \
BUSYBOX_HELPER_DELAY_SECONDS="${BUSYBOX_HELPER_DELAY_SECONDS:-0}" \
"$SCRIPT_DIR/run-pixel-10-pro-xl-init-boot-busybox-lifecycle-probe.sh" "$@"
