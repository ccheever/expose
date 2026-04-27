#!/bin/bash
# Expose OS - Pixel 10 Pro XL native self-execveat lifecycle probe runner
# @ref LLP 0108#busybox-wrapper-process-proof-on-normal-boot — once delayed self-fexec narrowed the cliff to the high-700ms range, the next control is raw delayed execveat(AT_EMPTY_PATH) to distinguish libc fexecve behavior from the underlying exec boundary

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

SUMMARY_BASENAME="${SUMMARY_BASENAME:-pixel-init-boot-native-self-execveat-lifecycle-probe}" \
TARGET_PROCESS_NAME="${TARGET_PROCESS_NAME:-expose-native-self-execveat}" \
TARGET_PROCESS_PREFIX="${TARGET_PROCESS_PREFIX:-native-self-execveat}" \
TARGET_PROCESS_DISPLAY_NAME="${TARGET_PROCESS_DISPLAY_NAME:-NativeSelfExecveat}" \
WRAPPER_MODE="${WRAPPER_MODE:-handoff-native-self-execveat-ps-with-build-prop}" \
NATIVE_LINGER_SECONDS="${NATIVE_LINGER_SECONDS:-180}" \
NATIVE_LINGER_DELAY_SECONDS="${NATIVE_LINGER_DELAY_SECONDS:-20}" \
"$SCRIPT_DIR/run-pixel-10-pro-xl-init-boot-busybox-lifecycle-probe.sh" "$@"
