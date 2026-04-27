#!/bin/bash
# Expose OS - Pixel 10 Pro XL property-only init_boot probe runner
# @ref LLP 0108#footer-aware-init_boot-repack-and-wrapper-results — property-only init_boot probes are the safest proven early-userspace breadcrumb path on this Pixel so far

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/images"
PROBE_IMAGE="${PROBE_IMAGE:-$EXPOSE_BUILD_ROOT/images/pixel-10-pro-xl-init-boot-probe.img}"
STOCK_IMAGE="${STOCK_IMAGE:-$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273/unpacked/image/init_boot.img}"
AVBTOOL_CACHE_DIR="${AVBTOOL_CACHE_DIR:-$EXPOSE_BUILD_ROOT/tools}"
PROP_KEY="${1:-}"
PROP_VALUE="${2:-}"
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

if [ -z "$PROP_KEY" ] || [ -z "$PROP_VALUE" ]; then
    cat >&2 <<'EOF'
Usage: ./scripts/run-pixel-10-pro-xl-init-boot-prop-probe.sh <property-key> <property-value>

Example:
  ./scripts/run-pixel-10-pro-xl-init-boot-prop-probe.sh ro.product.bootimage.brand foogle
EOF
    exit 1
fi

require_command adb
require_command readlink
require_command grep
require_command sed

if [ ! -f "$STOCK_IMAGE" ]; then
    echo "ERROR: Stock init_boot image not found: $STOCK_IMAGE" >&2
    exit 1
fi

if ! adb get-state >/dev/null 2>&1; then
    echo "ERROR: Device is not reachable over adb." >&2
    exit 1
fi

ensure_avbtool

SAFE_KEY="$(sanitize_for_filename "$PROP_KEY")"
SUMMARY_PATH="$OUTPUT_ROOT/pixel-init-boot-prop-probe-${SAFE_KEY}-${STAMP}.summary.txt"

trap restore_stock_if_needed EXIT

mkdir -p "$OUTPUT_ROOT"

{
    echo "timestamp_utc=$STAMP"
    echo "summary_path=$SUMMARY_PATH"
    echo "probe_image=$PROBE_IMAGE"
    echo "stock_image=$STOCK_IMAGE"
    echo "wrapper_mode=ramdisk-build-prop"
    echo "ramdisk_prop_key=$PROP_KEY"
    echo "ramdisk_prop_value=$PROP_VALUE"
    echo "preflash_adb_state=$(adb get-state)"
    echo "preflash_slot_suffix=$(adb shell getprop ro.boot.slot_suffix | trim_cr)"
    echo "preflash_prop_value=$(adb shell getprop "$PROP_KEY" | trim_cr)"
    echo "preflash_brand=$(adb shell getprop ro.product.bootimage.brand | trim_cr)"
    echo "preflash_uuid=$(adb shell getprop ro.bootimage.build.uuid | trim_cr)"
    if [ -n "${AVBTOOL_PY:-}" ]; then
        echo "avbtool_py=$AVBTOOL_PY"
    fi
    echo "Building init_boot property probe"
} >"$SUMMARY_PATH"

WRAPPER_MODE=ramdisk-build-prop \
RAMDISK_PROP_KEY="$PROP_KEY" \
RAMDISK_PROP_VALUE="$PROP_VALUE" \
"$SCRIPT_DIR/build-pixel-10-pro-xl-init-boot-probe-image.sh" >>"$SUMMARY_PATH" 2>&1

{
    echo "Flashing property probe"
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
    echo "probe_bootimage_count=$(grep -E -c '\[ro\.bootimage\.|\[ro\.product\.bootimage\.' "$EVIDENCE_DIR/getprop.txt" || true)"
    echo "probe_prop_line=$(grep -F "[$PROP_KEY]:" "$EVIDENCE_DIR/getprop.txt" | head -1 | trim_cr)"
    echo "probe_brand_line=$(grep -F '[ro.product.bootimage.brand]:' "$EVIDENCE_DIR/getprop.txt" | head -1 | trim_cr)"
    echo "probe_uuid_line=$(grep -F '[ro.bootimage.build.uuid]:' "$EVIDENCE_DIR/getprop.txt" | head -1 | trim_cr)"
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
    echo "postrestore_prop_value=$(adb shell getprop "$PROP_KEY" | trim_cr)"
    echo "postrestore_brand=$(adb shell getprop ro.product.bootimage.brand | trim_cr)"
    echo "postrestore_uuid=$(adb shell getprop ro.bootimage.build.uuid | trim_cr)"
} >>"$SUMMARY_PATH"

cat "$SUMMARY_PATH"
