#!/bin/bash
# Expose OS - Pixel 10 Pro XL native tmp-marker lifecycle probe runner
# @ref LLP 0108#busybox-wrapper-process-proof-on-normal-boot — once a delayed custom native payload survives into settled Android, the next question is whether it can leave a simple Android-visible filesystem marker

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

SUMMARY_BASENAME="${SUMMARY_BASENAME:-pixel-init-boot-native-tmp-marker-probe}" \
TARGET_PROCESS_NAME="${TARGET_PROCESS_NAME:-expose-native-marker}" \
TARGET_PROCESS_PREFIX="${TARGET_PROCESS_PREFIX:-native-marker}" \
TARGET_PROCESS_DISPLAY_NAME="${TARGET_PROCESS_DISPLAY_NAME:-NativeMarker}" \
TARGET_MARKER_PATH="${TARGET_MARKER_PATH:-/tmp/expose-native-linger-marker.txt}" \
WRAPPER_MODE="${WRAPPER_MODE:-linger-native-elf-tmp-marker-with-build-prop}" \
NATIVE_MARKER_DELAY_SECONDS="${NATIVE_MARKER_DELAY_SECONDS:-20}" \
NATIVE_MARKER_LINGER_SECONDS="${NATIVE_MARKER_LINGER_SECONDS:-180}" \
NATIVE_MARKER_PATH="${NATIVE_MARKER_PATH:-/tmp/expose-native-linger-marker.txt}" \
"$SCRIPT_DIR/run-pixel-10-pro-xl-init-boot-busybox-lifecycle-probe.sh" "$@"
