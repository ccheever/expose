#!/bin/bash
# Expose OS - Pixel 10 Pro XL BusyBox-backed debug-property init_boot probe runner
# @ref LLP 0108#first-stage-init-and-ramdisk-helper-analysis — after ruling out toolbox_ramdisk and passive rc/file residue, the fastest normal-boot breadcrumb candidate is a BusyBox-backed wrapper that sets a safe debug property once property_service is reachable

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/images"
PROBE_IMAGE="${PROBE_IMAGE:-$EXPOSE_BUILD_ROOT/images/pixel-10-pro-xl-init-boot-probe.img}"
STOCK_IMAGE="${STOCK_IMAGE:-$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273/unpacked/image/init_boot.img}"
AVBTOOL_CACHE_DIR="${AVBTOOL_CACHE_DIR:-$EXPOSE_BUILD_ROOT/tools}"
CONTROL_PROP_KEY="${CONTROL_PROP_KEY:-ro.bootimage.build.id}"
CONTROL_PROP_VALUE="${CONTROL_PROP_VALUE:-CP1A.260405.006}"
DEBUG_PROP_KEY="${DEBUG_PROP_KEY:-debug.expose.init_boot}"
DEBUG_PROP_VALUE="${DEBUG_PROP_VALUE:-pixel10xl_busybox_probe_$(date -u +%Y%m%dT%H%M%SZ)}"
DEBUG_PROP_CLEAR_AFTER="${DEBUG_PROP_CLEAR_AFTER:-yes}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
PROBE_FLASHED=0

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

getprop_value() {
    local key="$1"
    adb shell getprop "$key" 2>/dev/null | trim_cr
}

clear_debug_prop() {
    adb shell setprop "$DEBUG_PROP_KEY" '' 2>/dev/null || true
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

SAFE_KEY="$(sanitize_for_filename "$DEBUG_PROP_KEY")"
SUMMARY_PATH="$OUTPUT_ROOT/pixel-init-boot-debug-prop-probe-${SAFE_KEY}-${STAMP}.summary.txt"

trap restore_stock_if_needed EXIT

mkdir -p "$OUTPUT_ROOT"

clear_debug_prop

{
    echo "timestamp_utc=$STAMP"
    echo "summary_path=$SUMMARY_PATH"
    echo "probe_image=$PROBE_IMAGE"
    echo "stock_image=$STOCK_IMAGE"
    echo "wrapper_mode=deferred-debug-prop-with-build-prop"
    echo "control_prop_key=$CONTROL_PROP_KEY"
    echo "control_prop_value=$CONTROL_PROP_VALUE"
    echo "debug_prop_key=$DEBUG_PROP_KEY"
    echo "debug_prop_value=$DEBUG_PROP_VALUE"
    echo "preflash_adb_state=$(adb get-state)"
    echo "preflash_slot_suffix=$(getprop_value ro.boot.slot_suffix)"
    echo "preflash_control_prop=$(getprop_value "$CONTROL_PROP_KEY")"
    echo "preflash_debug_prop=$(getprop_value "$DEBUG_PROP_KEY")"
    if [ -n "${AVBTOOL_PY:-}" ]; then
        echo "avbtool_py=$AVBTOOL_PY"
    fi
    echo "Building BusyBox-backed debug-property init_boot probe"
} >"$SUMMARY_PATH"

WRAPPER_MODE=deferred-debug-prop-with-build-prop \
RAMDISK_PROP_KEY="$CONTROL_PROP_KEY" \
RAMDISK_PROP_VALUE="$CONTROL_PROP_VALUE" \
DEBUG_PROP_KEY="$DEBUG_PROP_KEY" \
DEBUG_PROP_VALUE="$DEBUG_PROP_VALUE" \
"$SCRIPT_DIR/build-pixel-10-pro-xl-init-boot-probe-image.sh" >>"$SUMMARY_PATH" 2>&1

{
    echo "Flashing BusyBox-backed debug-property probe"
    "$SCRIPT_DIR/fastboot-flash-pixel-10-pro-xl-init-boot.sh" "$PROBE_IMAGE"
} >>"$SUMMARY_PATH" 2>&1
PROBE_FLASHED=1

{
    echo "Capturing probe evidence"
    "$SCRIPT_DIR/collect-pixel-10-pro-xl-probe-evidence.sh"
} >>"$SUMMARY_PATH" 2>&1

EVIDENCE_DIR="$(readlink -f "$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/probe-evidence/latest")"

{
    echo "probe_evidence_dir=$EVIDENCE_DIR"
    echo "probe_control_prop_line=$(grep -F "[$CONTROL_PROP_KEY]:" "$EVIDENCE_DIR/getprop.txt" | head -1 | trim_cr || true)"
    echo "probe_debug_prop_line=$(grep -F "[$DEBUG_PROP_KEY]:" "$EVIDENCE_DIR/getprop.txt" | head -1 | trim_cr || true)"
    echo "probe_wrapper_signal=$([ -n "$(grep -F "[$DEBUG_PROP_KEY]:" "$EVIDENCE_DIR/getprop.txt" | head -1 | trim_cr || true)" ] && echo yes || echo no)"
    echo "Restoring stock init_boot"
} >>"$SUMMARY_PATH"

"$SCRIPT_DIR/fastboot-flash-pixel-10-pro-xl-init-boot.sh" "$STOCK_IMAGE" >>"$SUMMARY_PATH" 2>&1
PROBE_FLASHED=0

adb wait-for-device
until [ "$(getprop_value sys.boot_completed)" = "1" ]; do
    sleep 2
done

if [ "$DEBUG_PROP_CLEAR_AFTER" = "yes" ]; then
    clear_debug_prop
fi

{
    echo "postrestore_adb_state=$(adb get-state)"
    echo "postrestore_boot_completed=$(getprop_value sys.boot_completed)"
    echo "postrestore_control_prop=$(getprop_value "$CONTROL_PROP_KEY")"
    echo "postrestore_debug_prop=$(getprop_value "$DEBUG_PROP_KEY")"
} >>"$SUMMARY_PATH"

cat "$SUMMARY_PATH"
