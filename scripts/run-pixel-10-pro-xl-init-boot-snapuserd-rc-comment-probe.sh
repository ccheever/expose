#!/bin/bash
# Expose OS - Pixel 10 Pro XL stock-rc comment init_boot probe runner
# @ref LLP 0108#footer-aware-init_boot-repack-and-wrapper-results — after exhausting ramdisk build.prop, the next safe branch is harmless mutations to existing stock init_boot artifacts

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/images"
PROBE_IMAGE="${PROBE_IMAGE:-$EXPOSE_BUILD_ROOT/images/pixel-10-pro-xl-init-boot-probe.img}"
STOCK_IMAGE="${STOCK_IMAGE:-$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273/unpacked/image/init_boot.img}"
AVBTOOL_CACHE_DIR="${AVBTOOL_CACHE_DIR:-$EXPOSE_BUILD_ROOT/tools}"
RC_PATH="${RC_PATH:-system/etc/init/snapuserd.rc}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
RC_COMMENT="${1:-#expose-probe-rc-comment-$STAMP}"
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

SUMMARY_PATH="$OUTPUT_ROOT/pixel-init-boot-snapuserd-rc-comment-probe-$STAMP.summary.txt"

trap restore_stock_if_needed EXIT

mkdir -p "$OUTPUT_ROOT"

{
    echo "timestamp_utc=$STAMP"
    echo "summary_path=$SUMMARY_PATH"
    echo "probe_image=$PROBE_IMAGE"
    echo "stock_image=$STOCK_IMAGE"
    echo "wrapper_mode=existing-rc-comment"
    echo "ramdisk_rc_path=$RC_PATH"
    echo "ramdisk_rc_comment=$RC_COMMENT"
    echo "preflash_adb_state=$(adb get-state)"
    echo "preflash_slot_suffix=$(adb shell getprop ro.boot.slot_suffix | trim_cr)"
    echo "preflash_rc_comment_present=$(adb shell cat /system/etc/init/snapuserd.rc 2>/dev/null | grep -F -q \"$RC_COMMENT\" && echo yes || echo no)"
    echo "Building init_boot stock-rc comment probe"
} >"$SUMMARY_PATH"

WRAPPER_MODE=existing-rc-comment \
RAMDISK_RC_PATH="$RC_PATH" \
RAMDISK_RC_COMMENT="$RC_COMMENT" \
"$SCRIPT_DIR/build-pixel-10-pro-xl-init-boot-probe-image.sh" >>"$SUMMARY_PATH" 2>&1

{
    echo "Flashing stock-rc comment probe"
    "$SCRIPT_DIR/fastboot-flash-pixel-10-pro-xl-init-boot.sh" "$PROBE_IMAGE"
} >>"$SUMMARY_PATH" 2>&1
PROBE_FLASHED=1

{
    echo "Capturing probe evidence"
    "$SCRIPT_DIR/collect-pixel-10-pro-xl-probe-evidence.sh"
} >>"$SUMMARY_PATH" 2>&1

EVIDENCE_DIR="$(readlink -f "$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/probe-evidence/latest")"
PROBE_RC_COMMENT_PRESENT=no
PROBE_RC_COMMENT_LINE=""
PROBE_SECOND_STAGE_RESOURCES=""

if [ -f "$EVIDENCE_DIR/system-etc-init-snapuserd.rc.txt" ]; then
    if grep -F -q "$RC_COMMENT" "$EVIDENCE_DIR/system-etc-init-snapuserd.rc.txt"; then
        PROBE_RC_COMMENT_PRESENT=yes
    fi
    PROBE_RC_COMMENT_LINE="$(grep -F "$RC_COMMENT" "$EVIDENCE_DIR/system-etc-init-snapuserd.rc.txt" | head -1 | trim_cr || true)"
fi

if [ -f "$EVIDENCE_DIR/second-stage-resources-ls.txt" ]; then
    PROBE_SECOND_STAGE_RESOURCES="$(tr '\n' ' ' <"$EVIDENCE_DIR/second-stage-resources-ls.txt" | trim_cr || true)"
fi

{
    echo "probe_evidence_dir=$EVIDENCE_DIR"
    echo "probe_rc_comment_present=$PROBE_RC_COMMENT_PRESENT"
    echo "probe_rc_comment_line=$PROBE_RC_COMMENT_LINE"
    echo "probe_second_stage_resources=$PROBE_SECOND_STAGE_RESOURCES"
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
    echo "postrestore_rc_comment_present=$(adb shell cat /system/etc/init/snapuserd.rc 2>/dev/null | grep -F -q \"$RC_COMMENT\" && echo yes || echo no)"
} >>"$SUMMARY_PATH"

cat "$SUMMARY_PATH"
