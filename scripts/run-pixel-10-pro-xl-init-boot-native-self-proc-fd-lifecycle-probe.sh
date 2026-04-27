#!/bin/bash
# Expose OS - Pixel 10 Pro XL native self-proc-fd lifecycle probe runner
# @ref LLP 0108#busybox-wrapper-process-proof-on-normal-boot — once static glibc fexecve was confirmed to route through /proc/self/fd and plain execve, the next control is to reproduce that procfd path explicitly on-device

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

SUMMARY_BASENAME="${SUMMARY_BASENAME:-pixel-init-boot-native-self-proc-fd-lifecycle-probe}" \
TARGET_PROCESS_NAME="${TARGET_PROCESS_NAME:-expose-native-self-proc-fd}" \
TARGET_PROCESS_PREFIX="${TARGET_PROCESS_PREFIX:-native-self-proc-fd}" \
TARGET_PROCESS_DISPLAY_NAME="${TARGET_PROCESS_DISPLAY_NAME:-NativeSelfProcFd}" \
WRAPPER_MODE="${WRAPPER_MODE:-handoff-native-self-proc-fd-ps-with-build-prop}" \
NATIVE_LINGER_SECONDS="${NATIVE_LINGER_SECONDS:-180}" \
NATIVE_LINGER_DELAY_SECONDS="${NATIVE_LINGER_DELAY_SECONDS:-20}" \
"$SCRIPT_DIR/run-pixel-10-pro-xl-init-boot-busybox-lifecycle-probe.sh" "$@"
