#!/bin/bash
# Expose OS - Pixel 10 Pro XL native-linger lifecycle probe runner
# @ref LLP 0108#busybox-wrapper-process-proof-on-normal-boot — after immediate native-helper-to-BusyBox execution was proven, the next sharper question is whether a custom native linger process can survive settled Android without handing off to BusyBox

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

SUMMARY_BASENAME="${SUMMARY_BASENAME:-pixel-init-boot-native-linger-lifecycle-probe}" \
TARGET_PROCESS_NAME="${TARGET_PROCESS_NAME:-expose-native-linger}" \
TARGET_PROCESS_PREFIX="${TARGET_PROCESS_PREFIX:-native-linger}" \
TARGET_PROCESS_DISPLAY_NAME="${TARGET_PROCESS_DISPLAY_NAME:-NativeLinger}" \
WRAPPER_MODE="${WRAPPER_MODE:-linger-native-elf-ps-with-build-prop}" \
NATIVE_LINGER_SECONDS="${NATIVE_LINGER_SECONDS:-180}" \
NATIVE_LINGER_DELAY_SECONDS="${NATIVE_LINGER_DELAY_SECONDS:-0}" \
"$SCRIPT_DIR/run-pixel-10-pro-xl-init-boot-busybox-lifecycle-probe.sh" "$@"
