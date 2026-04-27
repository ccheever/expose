#!/bin/bash
# Expose OS - Pixel 10 Pro XL lingering BusyBox kmsg probe runner
# @ref LLP 0108#busybox-wrapper-process-proof-on-normal-boot — once BusyBox survival was proven, the next narrow question is whether that same wrapper path can leave a kernel-log breadcrumb without changing the boot shape materially

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/images"
PROBE_IMAGE="${PROBE_IMAGE:-$EXPOSE_BUILD_ROOT/images/pixel-10-pro-xl-init-boot-probe.img}"
STOCK_IMAGE="${STOCK_IMAGE:-$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273/unpacked/image/init_boot.img}"
AVBTOOL_CACHE_DIR="${AVBTOOL_CACHE_DIR:-$EXPOSE_BUILD_ROOT/tools}"
CONTROL_PROP_KEY="${CONTROL_PROP_KEY:-ro.bootimage.build.id}"
CONTROL_PROP_VALUE="${CONTROL_PROP_VALUE:-CP1A.260405.006}"
BUSYBOX_KMSG_DELAY_SECONDS="${BUSYBOX_KMSG_DELAY_SECONDS:-20}"
BUSYBOX_LINGER_SECONDS="${BUSYBOX_LINGER_SECONDS:-180}"
POST_BOOT_COMPLETED_SETTLE_SECONDS="${POST_BOOT_COMPLETED_SETTLE_SECONDS:-5}"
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

wait_for_boot_completed() {
    adb wait-for-device
    until [ "$(getprop_value sys.boot_completed)" = "1" ]; do
        sleep 2
    done
}

first_match() {
    local file="$1"
    local pattern="$2"

    grep -F "$pattern" "$file" 2>/dev/null | head -1 | trim_cr || true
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

SAFE_KEY="$(sanitize_for_filename "$CONTROL_PROP_KEY")"
SUMMARY_PATH="$OUTPUT_ROOT/pixel-init-boot-busybox-kmsg-probe-${SAFE_KEY}-${STAMP}.summary.txt"

trap restore_stock_if_needed EXIT

mkdir -p "$OUTPUT_ROOT"

{
    echo "timestamp_utc=$STAMP"
    echo "summary_path=$SUMMARY_PATH"
    echo "probe_image=$PROBE_IMAGE"
    echo "stock_image=$STOCK_IMAGE"
    echo "wrapper_mode=linger-busybox-kmsg-with-build-prop"
    echo "control_prop_key=$CONTROL_PROP_KEY"
    echo "control_prop_value=$CONTROL_PROP_VALUE"
    echo "busybox_kmsg_delay_seconds=$BUSYBOX_KMSG_DELAY_SECONDS"
    echo "busybox_linger_seconds=$BUSYBOX_LINGER_SECONDS"
    echo "post_boot_completed_settle_seconds=$POST_BOOT_COMPLETED_SETTLE_SECONDS"
    echo "preflash_adb_state=$(adb get-state)"
    echo "preflash_slot_suffix=$(getprop_value ro.boot.slot_suffix)"
    echo "preflash_control_prop=$(getprop_value "$CONTROL_PROP_KEY")"
    if [ -n "${AVBTOOL_PY:-}" ]; then
        echo "avbtool_py=$AVBTOOL_PY"
    fi
    echo "Building lingering BusyBox kmsg init_boot probe"
} >"$SUMMARY_PATH"

WRAPPER_MODE=linger-busybox-kmsg-with-build-prop \
RAMDISK_PROP_KEY="$CONTROL_PROP_KEY" \
RAMDISK_PROP_VALUE="$CONTROL_PROP_VALUE" \
BUSYBOX_KMSG_DELAY_SECONDS="$BUSYBOX_KMSG_DELAY_SECONDS" \
BUSYBOX_LINGER_SECONDS="$BUSYBOX_LINGER_SECONDS" \
"$SCRIPT_DIR/build-pixel-10-pro-xl-init-boot-probe-image.sh" >>"$SUMMARY_PATH" 2>&1

{
    echo "Flashing lingering BusyBox kmsg probe"
    "$SCRIPT_DIR/fastboot-flash-pixel-10-pro-xl-init-boot.sh" "$PROBE_IMAGE"
} >>"$SUMMARY_PATH" 2>&1
PROBE_FLASHED=1

{
    echo "Waiting for boot_completed before evidence capture"
} >>"$SUMMARY_PATH"
wait_for_boot_completed
sleep "$POST_BOOT_COMPLETED_SETTLE_SECONDS"

{
    echo "Capturing probe evidence"
    "$SCRIPT_DIR/collect-pixel-10-pro-xl-probe-evidence.sh"
} >>"$SUMMARY_PATH" 2>&1

EVIDENCE_DIR="$(readlink -f "$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/probe-evidence/latest")"
PROBE_BUSYBOX_PS_LINE="$(
    grep -E '(^|[[:space:]])busybox([[:space:]]|$)|(^|[[:space:]])sleep([[:space:]]|$).*[[:space:]]'"$BUSYBOX_LINGER_SECONDS"'([[:space:]]|$)' \
        "$EVIDENCE_DIR/ps-all.txt" 2>/dev/null |
        head -1 |
        trim_cr || true
)"
PROBE_BUSYBOX_PID="$(sed -n '1p' "$EVIDENCE_DIR/busybox-pid.txt" 2>/dev/null | trim_cr || true)"
PROBE_BUSYBOX_ATTR_CURRENT="$(sed -n '1p' "$EVIDENCE_DIR/busybox-proc-attr-current.txt" 2>/dev/null | trim_cr || true)"
PROBE_BUSYBOX_CMDLINE="$(sed -n '1p' "$EVIDENCE_DIR/busybox-proc-cmdline.txt" 2>/dev/null | trim_cr || true)"
PROBE_BUSYBOX_PARENT_PID="$(sed -n '1p' "$EVIDENCE_DIR/busybox-parent-pid.txt" 2>/dev/null | trim_cr || true)"
PROBE_BUSYBOX_PARENT_ATTR_CURRENT="$(sed -n '1p' "$EVIDENCE_DIR/busybox-parent-proc-attr-current.txt" 2>/dev/null | trim_cr || true)"
PROBE_BUSYBOX_PARENT_CMDLINE="$(sed -n '1p' "$EVIDENCE_DIR/busybox-parent-proc-cmdline.txt" 2>/dev/null | trim_cr || true)"
PROBE_BUSYBOX_NS_MNT="$(awk '/ mnt -> / { print $NF; exit }' "$EVIDENCE_DIR/busybox-proc-ns.txt" 2>/dev/null | trim_cr || true)"
PROBE_BUSYBOX_PARENT_NS_MNT="$(awk '/ mnt -> / { print $NF; exit }' "$EVIDENCE_DIR/busybox-parent-proc-ns.txt" 2>/dev/null | trim_cr || true)"
PROBE_KMSG_LINE="$(first_match "$EVIDENCE_DIR/logcat-kernel.txt" "EXPOSE-INITBOOT: busybox lingering kmsg marker")"
if [ -z "$PROBE_KMSG_LINE" ]; then
    PROBE_KMSG_LINE="$(first_match "$EVIDENCE_DIR/logcat-all.txt" "EXPOSE-INITBOOT: busybox lingering kmsg marker")"
fi

{
    echo "probe_evidence_dir=$EVIDENCE_DIR"
    echo "probe_control_prop_line=$(grep -F "[$CONTROL_PROP_KEY]:" "$EVIDENCE_DIR/getprop.txt" | head -1 | trim_cr || true)"
    echo "probe_busybox_ps_line=$PROBE_BUSYBOX_PS_LINE"
    echo "probe_busybox_pid=$PROBE_BUSYBOX_PID"
    echo "probe_busybox_attr_current=$PROBE_BUSYBOX_ATTR_CURRENT"
    echo "probe_busybox_cmdline=$PROBE_BUSYBOX_CMDLINE"
    echo "probe_busybox_ns_mnt=$PROBE_BUSYBOX_NS_MNT"
    echo "probe_busybox_parent_pid=$PROBE_BUSYBOX_PARENT_PID"
    echo "probe_busybox_parent_attr_current=$PROBE_BUSYBOX_PARENT_ATTR_CURRENT"
    echo "probe_busybox_parent_cmdline=$PROBE_BUSYBOX_PARENT_CMDLINE"
    echo "probe_busybox_parent_ns_mnt=$PROBE_BUSYBOX_PARENT_NS_MNT"
    echo "probe_kmsg_line=$PROBE_KMSG_LINE"
    echo "probe_busybox_signal=$([ -n "$PROBE_BUSYBOX_PS_LINE" ] && echo yes || echo no)"
    echo "probe_kmsg_signal=$([ -n "$PROBE_KMSG_LINE" ] && echo yes || echo no)"
    echo "Restoring stock init_boot"
} >>"$SUMMARY_PATH"

"$SCRIPT_DIR/fastboot-flash-pixel-10-pro-xl-init-boot.sh" "$STOCK_IMAGE" >>"$SUMMARY_PATH" 2>&1
PROBE_FLASHED=0

adb wait-for-device
wait_for_boot_completed

{
    echo "postrestore_adb_state=$(adb get-state)"
    echo "postrestore_boot_completed=$(getprop_value sys.boot_completed)"
    echo "postrestore_control_prop=$(getprop_value "$CONTROL_PROP_KEY")"
} >>"$SUMMARY_PATH"

cat "$SUMMARY_PATH"
