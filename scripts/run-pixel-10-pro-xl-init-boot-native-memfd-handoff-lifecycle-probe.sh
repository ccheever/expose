#!/bin/bash
# Expose OS - Pixel 10 Pro XL native-memfd-handoff lifecycle probe runner
# @ref LLP 0108#busybox-wrapper-process-proof-on-normal-boot — after delayed fexecve showed early open success but late exec EACCES, the next sharper question is whether copying stage2 into an anonymous memfd bypasses that late exec boundary

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

SUMMARY_BASENAME="${SUMMARY_BASENAME:-pixel-init-boot-native-memfd-handoff-lifecycle-probe}" \
TARGET_PROCESS_NAME="${TARGET_PROCESS_NAME:-expose-native-stage}" \
TARGET_PROCESS_PREFIX="${TARGET_PROCESS_PREFIX:-native-handoff}" \
TARGET_PROCESS_DISPLAY_NAME="${TARGET_PROCESS_DISPLAY_NAME:-NativeMemfdHandoff}" \
WRAPPER_MODE="${WRAPPER_MODE:-handoff-native-memfd-ps-with-build-prop}" \
NATIVE_LINGER_SECONDS="${NATIVE_LINGER_SECONDS:-180}" \
NATIVE_LINGER_DELAY_SECONDS="${NATIVE_LINGER_DELAY_SECONDS:-20}" \
"$SCRIPT_DIR/run-pixel-10-pro-xl-init-boot-busybox-lifecycle-probe.sh" "$@"
