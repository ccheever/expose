#!/bin/bash
# Expose OS - Pixel 10 Pro XL ramdisk-file init_boot probe runner
# @ref LLP 0108#footer-aware-init_boot-repack-and-wrapper-results — after exhausting ramdisk build.prop, the next safe branch is non-executed filesystem breadcrumbs under preserved ramdisk directories

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/images"
PROBE_IMAGE="${PROBE_IMAGE:-$EXPOSE_BUILD_ROOT/images/pixel-10-pro-xl-init-boot-probe.img}"
STOCK_IMAGE="${STOCK_IMAGE:-$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273/unpacked/image/init_boot.img}"
AVBTOOL_CACHE_DIR="${AVBTOOL_CACHE_DIR:-$EXPOSE_BUILD_ROOT/tools}"
FILE_PATH="${1:-debug_ramdisk/expose-probe.txt}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
FILE_CONTENT="${2:-pixel10xl_ramdisk_file_probe_$STAMP}"
PROBE_FLASHED=0

FILE_PATH="${FILE_PATH#/}"
DEVICE_FILE_PATH="/$FILE_PATH"

trim_cr() {
    tr -d '\r'
}

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

sanitize_for_filename() {
    printf '%s' "$1" | tr -c 'A-Za-z0-9._-' '-'
}

ensure_avbtool() {
    if [ -n "${AVBTOOL_PY:-}" ]; then
        export AVBTOOL_PY
        return
    fi

    if command -v avbtool >/dev/null 2>&1; then
        return
    fi

    require_command curl
    require_command base64

    mkdir -p "$AVBTOOL_CACHE_DIR"
    AVBTOOL_PY="$AVBTOOL_CACHE_DIR/avbtool.py"
    if [ ! -f "$AVBTOOL_PY" ]; then
        curl -L --silent "https://android.googlesource.com/platform/external/avb/+/main/avbtool.py?format=TEXT" |
            base64 -d >"$AVBTOOL_PY"
        chmod 0755 "$AVBTOOL_PY"
    fi
    export AVBTOOL_PY
}

restore_stock_if_needed() {
    if [ "$PROBE_FLASHED" -eq 0 ]; then
        return
    fi

    {
        echo "Restoring stock init_boot (trap)"
        "$SCRIPT_DIR/fastboot-flash-pixel-10-pro-xl-init-boot.sh" "$STOCK_IMAGE"
    } >>"$SUMMARY_PATH" 2>&1 || true
}

require_command adb
require_command readlink
require_command grep

if [ ! -f "$STOCK_IMAGE" ]; then
    echo "ERROR: Stock init_boot image not found: $STOCK_IMAGE" >&2
    exit 1
fi

if ! adb get-state >/dev/null 2>&1; then
    echo "ERROR: Device is not reachable over adb." >&2
    exit 1
fi

ensure_avbtool

SAFE_PATH="$(sanitize_for_filename "$FILE_PATH")"
SUMMARY_PATH="$OUTPUT_ROOT/pixel-init-boot-ramdisk-file-probe-${SAFE_PATH}-$STAMP.summary.txt"

trap restore_stock_if_needed EXIT

mkdir -p "$OUTPUT_ROOT"

{
    echo "timestamp_utc=$STAMP"
    echo "summary_path=$SUMMARY_PATH"
    echo "probe_image=$PROBE_IMAGE"
    echo "stock_image=$STOCK_IMAGE"
    echo "wrapper_mode=ramdisk-marker-file"
    echo "ramdisk_file_path=$FILE_PATH"
    echo "device_file_path=$DEVICE_FILE_PATH"
    echo "ramdisk_file_content=$FILE_CONTENT"
    echo "preflash_adb_state=$(adb get-state)"
    echo "preflash_slot_suffix=$(adb shell getprop ro.boot.slot_suffix | trim_cr)"
    echo "preflash_file_present=$(adb shell test -f \"$DEVICE_FILE_PATH\" && echo yes || echo no)"
    echo "Building init_boot ramdisk-file probe"
} >"$SUMMARY_PATH"

WRAPPER_MODE=ramdisk-marker-file \
RAMDISK_FILE_PATH="$FILE_PATH" \
RAMDISK_FILE_CONTENT="$FILE_CONTENT" \
"$SCRIPT_DIR/build-pixel-10-pro-xl-init-boot-probe-image.sh" >>"$SUMMARY_PATH" 2>&1

{
    echo "Flashing ramdisk-file probe"
    "$SCRIPT_DIR/fastboot-flash-pixel-10-pro-xl-init-boot.sh" "$PROBE_IMAGE"
} >>"$SUMMARY_PATH" 2>&1
PROBE_FLASHED=1

{
    echo "Capturing probe evidence"
    "$SCRIPT_DIR/collect-pixel-10-pro-xl-probe-evidence.sh"
} >>"$SUMMARY_PATH" 2>&1

EVIDENCE_DIR="$(readlink -f "$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/probe-evidence/latest")"
PROBE_DEBUG_RAMDISK_TREE_HIT=""
PROBE_SECOND_STAGE_RESOURCES_TREE_HIT=""

if [ -f "$EVIDENCE_DIR/debug-ramdisk-tree.txt" ]; then
    PROBE_DEBUG_RAMDISK_TREE_HIT="$(grep -F "$DEVICE_FILE_PATH" "$EVIDENCE_DIR/debug-ramdisk-tree.txt" | head -1 | trim_cr || true)"
fi

if [ -f "$EVIDENCE_DIR/second-stage-resources-tree.txt" ]; then
    PROBE_SECOND_STAGE_RESOURCES_TREE_HIT="$(grep -F "$DEVICE_FILE_PATH" "$EVIDENCE_DIR/second-stage-resources-tree.txt" | head -1 | trim_cr || true)"
fi

{
    echo "probe_evidence_dir=$EVIDENCE_DIR"
    echo "probe_file_present=$(adb shell test -f \"$DEVICE_FILE_PATH\" && echo yes || echo no)"
    echo "probe_file_content=$(adb shell cat \"$DEVICE_FILE_PATH\" 2>/dev/null | trim_cr || true)"
    echo "probe_debug_ramdisk_tree_hit=$PROBE_DEBUG_RAMDISK_TREE_HIT"
    echo "probe_second_stage_resources_tree_hit=$PROBE_SECOND_STAGE_RESOURCES_TREE_HIT"
    echo "Restoring stock init_boot"
} >>"$SUMMARY_PATH"

"$SCRIPT_DIR/fastboot-flash-pixel-10-pro-xl-init-boot.sh" "$STOCK_IMAGE" >>"$SUMMARY_PATH" 2>&1
PROBE_FLASHED=0

adb wait-for-device
until [ "$(adb shell getprop sys.boot_completed | trim_cr)" = "1" ]; do
    sleep 2
done

{
    echo "postrestore_adb_state=$(adb get-state)"
    echo "postrestore_boot_completed=$(adb shell getprop sys.boot_completed | trim_cr)"
    echo "postrestore_file_present=$(adb shell test -f \"$DEVICE_FILE_PATH\" && echo yes || echo no)"
} >>"$SUMMARY_PATH"

cat "$SUMMARY_PATH"
