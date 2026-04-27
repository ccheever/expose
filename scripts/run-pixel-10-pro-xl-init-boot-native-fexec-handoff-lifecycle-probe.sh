#!/bin/bash
# Expose OS - Pixel 10 Pro XL native-fexec-handoff lifecycle probe runner
# @ref LLP 0108#busybox-wrapper-process-proof-on-normal-boot — after delayed path-based native handoff failed on late ENOENT, the next sharper question is whether pre-opening stage2 and using fexecve bypasses the pathname boundary

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

SUMMARY_BASENAME="${SUMMARY_BASENAME:-pixel-init-boot-native-fexec-handoff-lifecycle-probe}" \
TARGET_PROCESS_NAME="${TARGET_PROCESS_NAME:-expose-native-stage}" \
TARGET_PROCESS_PREFIX="${TARGET_PROCESS_PREFIX:-native-handoff}" \
TARGET_PROCESS_DISPLAY_NAME="${TARGET_PROCESS_DISPLAY_NAME:-NativeFexecHandoff}" \
WRAPPER_MODE="${WRAPPER_MODE:-handoff-native-fexec-ps-with-build-prop}" \
NATIVE_LINGER_SECONDS="${NATIVE_LINGER_SECONDS:-180}" \
NATIVE_LINGER_DELAY_SECONDS="${NATIVE_LINGER_DELAY_SECONDS:-20}" \
"$SCRIPT_DIR/run-pixel-10-pro-xl-init-boot-busybox-lifecycle-probe.sh" "$@"
