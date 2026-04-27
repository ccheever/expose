#!/bin/bash
# Expose OS - Pixel 10 Pro XL native self-fexec lifecycle probe runner
# @ref LLP 0108#busybox-wrapper-process-proof-on-normal-boot — after immediate stage2 fexec worked but delayed stage2 fexec and delayed memfd handoff both failed with EACCES, the next control is delayed self-reexec to isolate whether delayed exec itself is blocked

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

SUMMARY_BASENAME="${SUMMARY_BASENAME:-pixel-init-boot-native-self-fexec-lifecycle-probe}" \
TARGET_PROCESS_NAME="${TARGET_PROCESS_NAME:-expose-native-self-fexec}" \
TARGET_PROCESS_PREFIX="${TARGET_PROCESS_PREFIX:-native-self-fexec}" \
TARGET_PROCESS_DISPLAY_NAME="${TARGET_PROCESS_DISPLAY_NAME:-NativeSelfFexec}" \
WRAPPER_MODE="${WRAPPER_MODE:-handoff-native-self-fexec-ps-with-build-prop}" \
NATIVE_LINGER_SECONDS="${NATIVE_LINGER_SECONDS:-180}" \
NATIVE_LINGER_DELAY_SECONDS="${NATIVE_LINGER_DELAY_SECONDS:-20}" \
"$SCRIPT_DIR/run-pixel-10-pro-xl-init-boot-busybox-lifecycle-probe.sh" "$@"
