#!/bin/bash
# Expose OS - Pixel 10 Pro XL common/GKI kernel plus init_boot wrapper probe
# @ref LLP 0116#progress-note-expose-init-pid-1-init_boot-handoff-under-commongki-2026-04-29 - expose-init can run as PID 1 through Pixel init_boot while source common/GKI is active
# @ref LLP 0108#operational-implications-for-phase-0 - Pixel init_boot wrapper probes are reversible only when the stock init_boot restore path is part of the run
# @ref LLP 0120#d1-display-path-decision-all-active-lanes - Pixel D1b display probes need pre-keyboard status before any handoff/control transition

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/images"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
PIXEL_PROBE_SUBDIR="${PIXEL_PROBE_SUBDIR:-pixel-10-pro-xl}"
PIXEL_FACTORY_SUBDIR="${PIXEL_FACTORY_SUBDIR:-$PIXEL_PROBE_SUBDIR}"
PIXEL_FACTORY_BUNDLE_GLOB="${PIXEL_FACTORY_BUNDLE_GLOB:-mustang-*}"
PIXEL_STOCK_FACTORY_BUNDLE="${PIXEL_STOCK_FACTORY_BUNDLE:-mustang-cp1a.260405.005-factory-7d9d8273}"
PIXEL_IMAGE_LABEL="${PIXEL_IMAGE_LABEL:-$PIXEL_PROBE_SUBDIR}"
PIXEL_PROBE_TAG_PREFIX="${PIXEL_PROBE_TAG_PREFIX:-pixel10xl}"
PIXEL_SUMMARY_LABEL="${PIXEL_SUMMARY_LABEL:-pixel-common-gki-init-boot-wrapper-probe}"
STAGED_BUNDLE_DIR="${STAGED_BUNDLE_DIR:-}"

DEFAULT_PROBE_BOOT_IMAGE="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/probe-images/pixel10xl-common-gki-builtin-initramfs-pmsg-poll-handoff-002/boot.img"
PROBE_BOOT_IMAGE="${PROBE_BOOT_IMAGE:-$DEFAULT_PROBE_BOOT_IMAGE}"
STOCK_INIT_BOOT_IMAGE="${STOCK_INIT_BOOT_IMAGE:-$EXPOSE_BUILD_ROOT/firmware/$PIXEL_FACTORY_SUBDIR/factory-images/$PIXEL_STOCK_FACTORY_BUNDLE/unpacked/image/init_boot.img}"
PROBE_INIT_BOOT_IMAGE="${PROBE_INIT_BOOT_IMAGE:-$EXPOSE_BUILD_ROOT/images/$PIXEL_IMAGE_LABEL-common-gki-init-boot-wrapper-probe.img}"
SUMMARY_PATH="${SUMMARY_PATH:-$OUTPUT_ROOT/$PIXEL_SUMMARY_LABEL-$STAMP.summary.txt}"
AVBTOOL_CACHE_DIR="${AVBTOOL_CACHE_DIR:-$EXPOSE_BUILD_ROOT/tools}"
SKIP_INIT_BOOT_BUILD="${SKIP_INIT_BOOT_BUILD:-0}"

ADB_SERIAL="${ANDROID_SERIAL:-}"
FASTBOOT_SERIAL="${FASTBOOT_SERIAL:-$ADB_SERIAL}"
EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-mustang}"
EXPECTED_FASTBOOT_PRODUCT="${EXPECTED_FASTBOOT_PRODUCT:-mustang}"
WRAPPER_MODE="${WRAPPER_MODE:-linger-native-elf-ps-with-build-prop}"
CONTROL_PROP_KEY="${CONTROL_PROP_KEY:-ro.bootimage.build.id}"
CONTROL_PROP_VALUE="${CONTROL_PROP_VALUE:-CP1A.260405.116}"
TARGET_PROCESS_NAME="${TARGET_PROCESS_NAME:-expose-native-linger}"
TARGET_PROCESS_PREFIX="${TARGET_PROCESS_PREFIX:-common-gki-native-linger}"
TARGET_PROCESS_DISPLAY_NAME="${TARGET_PROCESS_DISPLAY_NAME:-CommonGkiNativeLinger}"
NATIVE_LINGER_SECONDS="${NATIVE_LINGER_SECONDS:-180}"
NATIVE_LINGER_DELAY_SECONDS="${NATIVE_LINGER_DELAY_SECONDS:-0}"
EXPOSE_INIT_STAGE0_SECONDS="${EXPOSE_INIT_STAGE0_SECONDS:-3}"
EXPOSE_INIT_ENABLE_PMSG_EVIDENCE="${EXPOSE_INIT_ENABLE_PMSG_EVIDENCE:-1}"
EXPOSE_INIT_ENABLE_EXPLICIT_DEV="${EXPOSE_INIT_ENABLE_EXPLICIT_DEV:-1}"
EXPOSE_INIT_ENABLE_INSPECT_BY_NAME="${EXPOSE_INIT_ENABLE_INSPECT_BY_NAME:-0}"
EXPOSE_INIT_ENABLE_LOAD_VENDOR_MODULES="${EXPOSE_INIT_ENABLE_LOAD_VENDOR_MODULES:-0}"
EXPOSE_INIT_MODULE_LOAD_LIST_PATH="${EXPOSE_INIT_MODULE_LOAD_LIST_PATH:-/expose-modules.load}"
EXPOSE_INIT_MODULE_LOAD_SOURCE="${EXPOSE_INIT_MODULE_LOAD_SOURCE:-}"
EXPOSE_INIT_MODULE_BASE_DIR="${EXPOSE_INIT_MODULE_BASE_DIR:-/lib/modules}"
EXPOSE_INIT_MODULE_LOAD_PASSES="${EXPOSE_INIT_MODULE_LOAD_PASSES:-4}"
EXPOSE_INIT_ENABLE_STORAGE_PROBE="${EXPOSE_INIT_ENABLE_STORAGE_PROBE:-0}"
EXPOSE_INIT_ENABLE_UFS_DRIVER_DIAG="${EXPOSE_INIT_ENABLE_UFS_DRIVER_DIAG:-0}"
EXPOSE_INIT_ENABLE_DISPLAY_DRIVER_DIAG="${EXPOSE_INIT_ENABLE_DISPLAY_DRIVER_DIAG:-0}"
EXPOSE_INIT_ENABLE_DISPLAY_SUPPLIER_BIND_DIAG="${EXPOSE_INIT_ENABLE_DISPLAY_SUPPLIER_BIND_DIAG:-0}"
EXPOSE_INIT_ENABLE_PRE_KEYBOARD_STATUS="${EXPOSE_INIT_ENABLE_PRE_KEYBOARD_STATUS:-0}"
EXPOSE_INIT_ENABLE_CONTROL_PLANE="${EXPOSE_INIT_ENABLE_CONTROL_PLANE:-0}"
EXPOSE_INIT_STAGE0_CONTROL_SECONDS="${EXPOSE_INIT_STAGE0_CONTROL_SECONDS:-8}"
EXPOSE_INIT_ENABLE_USB_CONTROL="${EXPOSE_INIT_ENABLE_USB_CONTROL:-0}"
EXPOSE_INIT_ENABLE_USB_CONTROL_BIND="${EXPOSE_INIT_ENABLE_USB_CONTROL_BIND:-0}"
EXPOSE_INIT_ENABLE_USB_GADGET_NCM="${EXPOSE_INIT_ENABLE_USB_GADGET_NCM:-0}"
EXPOSE_INIT_ENABLE_USB_GADGET_HID="${EXPOSE_INIT_ENABLE_USB_GADGET_HID:-0}"
EXPOSE_INIT_ENABLE_USB_ROLE_FORCE="${EXPOSE_INIT_ENABLE_USB_ROLE_FORCE:-0}"
EXPOSE_INIT_USB_ROLE_FORCE_INTERVAL="${EXPOSE_INIT_USB_ROLE_FORCE_INTERVAL:-5}"
EXPOSE_INIT_ENABLE_USB_DRIVER_DIAG="${EXPOSE_INIT_ENABLE_USB_DRIVER_DIAG:-0}"
EXPOSE_INIT_ENABLE_USB_DRIVER_BIND="${EXPOSE_INIT_ENABLE_USB_DRIVER_BIND:-0}"
EXPOSE_INIT_ENABLE_BOOT_PROP_MARKER="${EXPOSE_INIT_ENABLE_BOOT_PROP_MARKER:-0}"
EXPOSE_INIT_BOOT_PROP_MARKER_PATH="${EXPOSE_INIT_BOOT_PROP_MARKER_PATH:-/system/etc/ramdisk/build.prop}"
EXPOSE_INIT_BOOT_PROP_MARKER_KEY="${EXPOSE_INIT_BOOT_PROP_MARKER_KEY:-ro.bootimage.build.uuid}"
EXPOSE_INIT_BOOT_PROP_MARKER_PREFIX="${EXPOSE_INIT_BOOT_PROP_MARKER_PREFIX:-ro.bootimage.expose}"
WAIT_FOR_ADB_SECONDS="${WAIT_FOR_ADB_SECONDS:-180}"
FASTBOOT_RETURN_CONFIRM_SECONDS="${FASTBOOT_RETURN_CONFIRM_SECONDS:-5}"
WAIT_FOR_BOOT_COMPLETED_SECONDS="${WAIT_FOR_BOOT_COMPLETED_SECONDS:-120}"
POST_BOOT_COMPLETED_SETTLE_SECONDS="${POST_BOOT_COMPLETED_SETTLE_SECONDS:-5}"
EARLY_CAPTURE_WINDOW_SECONDS="${EARLY_CAPTURE_WINDOW_SECONDS:-45}"
EARLY_POLL_INTERVAL_SECONDS="${EARLY_POLL_INTERVAL_SECONDS:-1}"
PROBE_FLASHED=0
INIT_BOOT_PARTITION=""

if [ "$EXPOSE_INIT_ENABLE_PRE_KEYBOARD_STATUS" = "1" ]; then
    if [ "$WRAPPER_MODE" != "expose-init-poll-handoff-with-build-prop" ]; then
        echo "ERROR: EXPOSE_INIT_ENABLE_PRE_KEYBOARD_STATUS in this runner requires WRAPPER_MODE=expose-init-poll-handoff-with-build-prop." >&2
        exit 1
    fi
    if [ "$EXPOSE_INIT_ENABLE_BOOT_PROP_MARKER" != "1" ]; then
        echo "ERROR: EXPOSE_INIT_ENABLE_PRE_KEYBOARD_STATUS in this runner requires EXPOSE_INIT_ENABLE_BOOT_PROP_MARKER=1." >&2
        exit 1
    fi
fi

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

    mkdir -p "$AVBTOOL_CACHE_DIR"
    AVBTOOL_PY="$AVBTOOL_CACHE_DIR/avbtool.py"
    if [ -f "$AVBTOOL_PY" ]; then
        export AVBTOOL_PY
        return
    fi

    require_command curl
    require_command base64

    curl -L --silent "https://android.googlesource.com/platform/external/avb/+/main/avbtool.py?format=TEXT" |
        base64 -d >"$AVBTOOL_PY"
    chmod 0755 "$AVBTOOL_PY"
    export AVBTOOL_PY
}

sha256_file() {
    sha256sum "$1" | awk '{ print $1 }'
}

adb_cmd() {
    if [ -n "$ADB_SERIAL" ]; then
        adb -s "$ADB_SERIAL" "$@"
    else
        adb "$@"
    fi
}

fastboot_cmd() {
    if [ -n "$FASTBOOT_SERIAL" ]; then
        fastboot -s "$FASTBOOT_SERIAL" "$@"
    else
        fastboot "$@"
    fi
}

adb_device_count() {
    adb devices 2>/dev/null | awk 'NR > 1 && NF >= 2 { count += 1 } END { print count + 0 }'
}

fastboot_device_count() {
    fastboot devices 2>/dev/null | awk 'NF >= 1 { count += 1 } END { print count + 0 }'
}

fastboot_has_target() {
    if [ -n "$FASTBOOT_SERIAL" ]; then
        fastboot devices 2>/dev/null | awk '{ print $1 }' | grep -Fx -q "$FASTBOOT_SERIAL"
        return
    fi
    fastboot devices 2>/dev/null | grep -q .
}

getprop_value() {
    local key="$1"
    adb_cmd shell getprop "$key" 2>/dev/null | trim_cr
}

assert_adb_product() {
    local product

    product="$(getprop_value ro.product.device || true)"
    if [ -z "$product" ]; then
        echo "ERROR: Could not determine adb product." >&2
        exit 1
    fi

    if [ "$product" != "$EXPECTED_ADB_PRODUCT" ]; then
        echo "ERROR: Refusing adb product '$product'; expected '$EXPECTED_ADB_PRODUCT'." >&2
        exit 1
    fi
}

assert_fastboot_product() {
    local product

    product="$(
        fastboot_cmd getvar product 2>&1 |
            awk -F': ' '$1 ~ /product/ { print $2; exit }' |
            trim_cr
    )"

    if [ -z "$product" ]; then
        echo "ERROR: Could not determine fastboot product." >&2
        exit 1
    fi

    if [ "$product" != "$EXPECTED_FASTBOOT_PRODUCT" ]; then
        echo "ERROR: Refusing fastboot product '$product'; expected '$EXPECTED_FASTBOOT_PRODUCT'." >&2
        exit 1
    fi
}

wait_for_fastboot() {
    local attempts="${1:-60}"

    for _ in $(seq 1 "$attempts"); do
        if fastboot_has_target; then
            return 0
        fi
        sleep 1
    done
    return 1
}

record_adb_wait_failure() {
    local reason="$1"
    local last_state="$2"

    if [ -z "${SUMMARY_PATH:-}" ]; then
        return
    fi

    {
        echo "adb_wait_result=$reason"
        echo "adb_wait_last_state=$last_state"
        echo "adb_wait_fastboot_visible=$(if fastboot_has_target; then echo yes; else echo no; fi)"
    } >>"$SUMMARY_PATH" 2>/dev/null || true
}

wait_for_adb_shell() {
    local deadline=$((SECONDS + WAIT_FOR_ADB_SECONDS))
    local last_state=""
    local fastboot_seen_since=-1
    local fastboot_logged=0

    while [ "$SECONDS" -lt "$deadline" ]; do
        if adb_cmd shell true >/dev/null 2>&1; then
            return 0
        fi

        if fastboot_has_target; then
            if [ "$fastboot_seen_since" -lt 0 ]; then
                fastboot_seen_since=$SECONDS
            fi
            if [ "$fastboot_logged" -eq 0 ]; then
                {
                    echo "adb_wait_fastboot_seen=1"
                    echo "adb_wait_fastboot_confirm_seconds=$FASTBOOT_RETURN_CONFIRM_SECONDS"
                } >>"$SUMMARY_PATH" 2>/dev/null || true
                fastboot_logged=1
            fi
            if [ $((SECONDS - fastboot_seen_since)) -ge "$FASTBOOT_RETURN_CONFIRM_SECONDS" ]; then
                echo "ERROR: Probe did not return to Android; target remained visible in fastboot mode." >&2
                record_adb_wait_failure fastboot "$last_state"
                exit 1
            fi
            sleep 1
            continue
        else
            fastboot_seen_since=-1
        fi

        last_state="$(adb_cmd get-state 2>/dev/null | trim_cr || true)"
        if [ "$last_state" = "unauthorized" ]; then
            echo "Waiting for adb authorization prompt to be accepted on the phone..." >&2
        fi
        sleep 1
    done

    echo "ERROR: Timed out waiting for adb shell (${WAIT_FOR_ADB_SECONDS}s)." >&2
    if [ -n "$last_state" ]; then
        echo "Last adb state observed: $last_state" >&2
    fi
    record_adb_wait_failure timeout "$last_state"
    exit 1
}

wait_for_boot_completed() {
    local deadline=$((SECONDS + WAIT_FOR_BOOT_COMPLETED_SECONDS))

    wait_for_adb_shell
    while [ "$SECONDS" -lt "$deadline" ]; do
        if [ "$(getprop_value sys.boot_completed)" = "1" ]; then
            return 0
        fi
        sleep 2
    done

    echo "ERROR: Timed out waiting for sys.boot_completed=1 (${WAIT_FOR_BOOT_COMPLETED_SECONDS}s)." >&2
    exit 1
}

enter_fastboot_from_android() {
    assert_adb_product
    adb_cmd reboot bootloader
    if ! wait_for_fastboot 60; then
        echo "ERROR: Device did not enter fastboot." >&2
        exit 1
    fi
    assert_fastboot_product
}

restore_stock_if_needed() {
    if [ "$PROBE_FLASHED" -eq 0 ]; then
        return
    fi

    {
        echo "Restoring stock init_boot from trap"
        if ! fastboot_has_target; then
            if adb_cmd get-state >/dev/null 2>&1; then
                adb_cmd reboot bootloader
                wait_for_fastboot 60 || true
            fi
        fi
        if fastboot_has_target; then
            assert_fastboot_product
            fastboot_cmd flash "$INIT_BOOT_PARTITION" "$STOCK_INIT_BOOT_IMAGE"
            fastboot_cmd reboot
        else
            echo "WARNING: Could not restore stock init_boot automatically because neither adb nor fastboot is reachable."
        fi
    } >>"$SUMMARY_PATH" 2>&1 || true
}

target_process_ps_line() {
    adb_cmd shell ps -A -o USER,PID,PPID,NAME,ARGS 2>/dev/null |
        trim_cr |
        awk -v needle="$TARGET_PROCESS_NAME" 'index($0, needle) { print; exit }' || true
}

summary_field() {
    local key="$1"
    local file="$2"
    awk -F= -v key="$key" '$1 == key { print substr($0, index($0, "=") + 1); exit }' "$file" 2>/dev/null | trim_cr || true
}

captured_getprop_prefix_lines() {
    local prefix="$1"
    local file="$2"

    grep -F "[$prefix." "$file" 2>/dev/null | tr '\n' '|' | trim_cr || true
}

capture_probe_evidence() {
    local phase="$1"
    local wait_boot_completed="$2"

    {
        echo "Capturing $phase evidence"
        ANDROID_SERIAL="$ADB_SERIAL" \
        FASTBOOT_SERIAL="$FASTBOOT_SERIAL" \
        EXPECTED_ADB_PRODUCT="$EXPECTED_ADB_PRODUCT" \
        TARGET_PROCESS_NAME="$TARGET_PROCESS_NAME" \
        TARGET_PROCESS_PREFIX="$TARGET_PROCESS_PREFIX" \
        PROBE_LABEL="common-gki-init-boot-wrapper-$WRAPPER_MODE" \
        PROBE_BOOT_IMAGE="$PROBE_BOOT_IMAGE" \
        PIXEL_PROBE_SUBDIR="$PIXEL_PROBE_SUBDIR" \
        WAIT_FOR_ADB_SECONDS="$WAIT_FOR_ADB_SECONDS" \
        WAIT_FOR_BOOT_COMPLETED_SECONDS="$wait_boot_completed" \
        "$SCRIPT_DIR/collect-pixel-10-pro-xl-probe-evidence.sh"
    } >>"$SUMMARY_PATH" 2>&1

    readlink -f "$EXPOSE_BUILD_ROOT/firmware/$PIXEL_PROBE_SUBDIR/probe-evidence/latest"
}

require_command adb
require_command fastboot
require_command grep
require_command readlink
require_command sha256sum
if [ "$SKIP_INIT_BOOT_BUILD" != "1" ]; then
    ensure_avbtool
fi

if [ ! -f "$PROBE_BOOT_IMAGE" ]; then
    echo "ERROR: Probe boot image not found: $PROBE_BOOT_IMAGE" >&2
    exit 1
fi

if [ ! -f "$STOCK_INIT_BOOT_IMAGE" ]; then
    echo "ERROR: Stock init_boot image not found: $STOCK_INIT_BOOT_IMAGE" >&2
    exit 1
fi

if [ "$SKIP_INIT_BOOT_BUILD" = "1" ] && [ ! -f "$PROBE_INIT_BOOT_IMAGE" ]; then
    echo "ERROR: SKIP_INIT_BOOT_BUILD=1 but PROBE_INIT_BOOT_IMAGE was not found: $PROBE_INIT_BOOT_IMAGE" >&2
    exit 1
fi

if [ -z "$ADB_SERIAL" ] && [ "$(adb_device_count)" -gt 1 ]; then
    echo "ERROR: Multiple adb devices are connected. Set ANDROID_SERIAL to the Pixel serial." >&2
    exit 1
fi

if [ -z "$FASTBOOT_SERIAL" ] && [ "$(fastboot_device_count)" -gt 0 ]; then
    echo "ERROR: A fastboot device is already visible. Set FASTBOOT_SERIAL or ANDROID_SERIAL." >&2
    exit 1
fi

if [ "$EXPOSE_INIT_ENABLE_BOOT_PROP_MARKER" = "1" ]; then
    case "$EXPOSE_INIT_BOOT_PROP_MARKER_PATH" in
        /system/etc/ramdisk/build.prop) ;;
        *)
            echo "ERROR: EXPOSE_INIT_BOOT_PROP_MARKER_PATH must be /system/etc/ramdisk/build.prop for Pixel probes." >&2
            exit 1
            ;;
    esac
    case "$EXPOSE_INIT_BOOT_PROP_MARKER_KEY" in
        ro.bootimage.build.uuid) ;;
        *)
            echo "ERROR: EXPOSE_INIT_BOOT_PROP_MARKER_KEY must be ro.bootimage.build.uuid for Pixel probes." >&2
            exit 1
            ;;
    esac
    case "$EXPOSE_INIT_BOOT_PROP_MARKER_PREFIX" in
        ro.bootimage.*) ;;
        *)
            echo "ERROR: EXPOSE_INIT_BOOT_PROP_MARKER_PREFIX must stay under ro.bootimage.* for Pixel probes." >&2
            exit 1
            ;;
    esac
fi

mkdir -p "$OUTPUT_ROOT"
trap restore_stock_if_needed EXIT

{
    echo "timestamp_utc=$STAMP"
    echo "summary_path=$SUMMARY_PATH"
    echo "pixel_probe_subdir=$PIXEL_PROBE_SUBDIR"
    echo "pixel_factory_subdir=$PIXEL_FACTORY_SUBDIR"
    echo "pixel_factory_bundle_glob=$PIXEL_FACTORY_BUNDLE_GLOB"
    echo "pixel_stock_factory_bundle=$PIXEL_STOCK_FACTORY_BUNDLE"
    echo "pixel_image_label=$PIXEL_IMAGE_LABEL"
    echo "pixel_probe_tag_prefix=$PIXEL_PROBE_TAG_PREFIX"
    echo "probe_boot_image=$PROBE_BOOT_IMAGE"
    echo "probe_boot_image_sha256=$(sha256_file "$PROBE_BOOT_IMAGE")"
    echo "stock_init_boot_image=$STOCK_INIT_BOOT_IMAGE"
    echo "stock_init_boot_image_sha256=$(sha256_file "$STOCK_INIT_BOOT_IMAGE")"
    echo "probe_init_boot_image=$PROBE_INIT_BOOT_IMAGE"
    echo "skip_init_boot_build=$SKIP_INIT_BOOT_BUILD"
    echo "wrapper_mode=$WRAPPER_MODE"
    echo "control_prop_key=$CONTROL_PROP_KEY"
    echo "control_prop_value=$CONTROL_PROP_VALUE"
    echo "target_process_name=$TARGET_PROCESS_NAME"
    echo "target_process_prefix=$TARGET_PROCESS_PREFIX"
    echo "target_process_display_name=$TARGET_PROCESS_DISPLAY_NAME"
    echo "native_linger_seconds=$NATIVE_LINGER_SECONDS"
    echo "native_linger_delay_seconds=$NATIVE_LINGER_DELAY_SECONDS"
    echo "expose_init_stage0_seconds=$EXPOSE_INIT_STAGE0_SECONDS"
    echo "expose_init_enable_pmsg_evidence=$EXPOSE_INIT_ENABLE_PMSG_EVIDENCE"
    echo "expose_init_enable_explicit_dev=$EXPOSE_INIT_ENABLE_EXPLICIT_DEV"
    echo "expose_init_enable_inspect_by_name=$EXPOSE_INIT_ENABLE_INSPECT_BY_NAME"
    echo "expose_init_enable_load_vendor_modules=$EXPOSE_INIT_ENABLE_LOAD_VENDOR_MODULES"
    echo "expose_init_module_load_list_path=$EXPOSE_INIT_MODULE_LOAD_LIST_PATH"
    echo "expose_init_module_load_source=${EXPOSE_INIT_MODULE_LOAD_SOURCE:-}"
    echo "expose_init_module_base_dir=$EXPOSE_INIT_MODULE_BASE_DIR"
    echo "expose_init_module_load_passes=$EXPOSE_INIT_MODULE_LOAD_PASSES"
    echo "expose_init_enable_storage_probe=$EXPOSE_INIT_ENABLE_STORAGE_PROBE"
    echo "expose_init_enable_ufs_driver_diag=$EXPOSE_INIT_ENABLE_UFS_DRIVER_DIAG"
    echo "expose_init_enable_display_driver_diag=$EXPOSE_INIT_ENABLE_DISPLAY_DRIVER_DIAG"
    echo "expose_init_enable_display_supplier_bind_diag=$EXPOSE_INIT_ENABLE_DISPLAY_SUPPLIER_BIND_DIAG"
    echo "expose_init_enable_pre_keyboard_status=$EXPOSE_INIT_ENABLE_PRE_KEYBOARD_STATUS"
    echo "expose_init_enable_control_plane=$EXPOSE_INIT_ENABLE_CONTROL_PLANE"
    echo "expose_init_stage0_control_seconds=$EXPOSE_INIT_STAGE0_CONTROL_SECONDS"
    echo "expose_init_enable_usb_control=$EXPOSE_INIT_ENABLE_USB_CONTROL"
    echo "expose_init_enable_usb_control_bind=$EXPOSE_INIT_ENABLE_USB_CONTROL_BIND"
    echo "expose_init_enable_usb_gadget_ncm=$EXPOSE_INIT_ENABLE_USB_GADGET_NCM"
    echo "expose_init_enable_usb_gadget_hid=$EXPOSE_INIT_ENABLE_USB_GADGET_HID"
    echo "expose_init_enable_usb_role_force=$EXPOSE_INIT_ENABLE_USB_ROLE_FORCE"
    echo "expose_init_usb_role_force_interval=$EXPOSE_INIT_USB_ROLE_FORCE_INTERVAL"
    echo "expose_init_enable_usb_driver_diag=$EXPOSE_INIT_ENABLE_USB_DRIVER_DIAG"
    echo "expose_init_enable_usb_driver_bind=$EXPOSE_INIT_ENABLE_USB_DRIVER_BIND"
    echo "expose_init_enable_boot_prop_marker=$EXPOSE_INIT_ENABLE_BOOT_PROP_MARKER"
    echo "expose_init_boot_prop_marker_path=$EXPOSE_INIT_BOOT_PROP_MARKER_PATH"
    echo "expose_init_boot_prop_marker_key=$EXPOSE_INIT_BOOT_PROP_MARKER_KEY"
    echo "expose_init_boot_prop_marker_prefix=$EXPOSE_INIT_BOOT_PROP_MARKER_PREFIX"
    echo "fastboot_return_confirm_seconds=$FASTBOOT_RETURN_CONFIRM_SECONDS"
    echo "preflight_adb_state=$(adb_cmd get-state 2>/dev/null | trim_cr || true)"
    echo "preflight_product=$(getprop_value ro.product.device || true)"
    echo "preflight_build_fingerprint=$(getprop_value ro.build.fingerprint || true)"
    echo "preflight_control_prop=$(getprop_value "$CONTROL_PROP_KEY" || true)"
    echo "preflight_proc_version=$(adb_cmd shell cat /proc/version 2>/dev/null | trim_cr || true)"
    if [ "$SKIP_INIT_BOOT_BUILD" = "1" ]; then
        echo "Using prebuilt init_boot wrapper probe"
    else
        echo "Building init_boot wrapper probe"
    fi
} >"$SUMMARY_PATH"

assert_adb_product

if [ "$SKIP_INIT_BOOT_BUILD" != "1" ]; then
    PIXEL_FACTORY_SUBDIR="$PIXEL_FACTORY_SUBDIR" \
    PIXEL_FACTORY_BUNDLE_GLOB="$PIXEL_FACTORY_BUNDLE_GLOB" \
    PIXEL_IMAGE_LABEL="$PIXEL_IMAGE_LABEL" \
    PIXEL_PROBE_TAG_PREFIX="$PIXEL_PROBE_TAG_PREFIX" \
    STAGED_BUNDLE_DIR="$STAGED_BUNDLE_DIR" \
    STOCK_INIT_BOOT_IMAGE="$STOCK_INIT_BOOT_IMAGE" \
    WRAPPER_MODE="$WRAPPER_MODE" \
    RAMDISK_PROP_KEY="$CONTROL_PROP_KEY" \
    RAMDISK_PROP_VALUE="$CONTROL_PROP_VALUE" \
    OUTPUT_IMAGE="$PROBE_INIT_BOOT_IMAGE" \
    NATIVE_LINGER_SECONDS="$NATIVE_LINGER_SECONDS" \
    NATIVE_LINGER_DELAY_SECONDS="$NATIVE_LINGER_DELAY_SECONDS" \
    EXPOSE_INIT_STAGE0_SECONDS="$EXPOSE_INIT_STAGE0_SECONDS" \
    EXPOSE_INIT_ENABLE_PMSG_EVIDENCE="$EXPOSE_INIT_ENABLE_PMSG_EVIDENCE" \
    EXPOSE_INIT_ENABLE_EXPLICIT_DEV="$EXPOSE_INIT_ENABLE_EXPLICIT_DEV" \
    EXPOSE_INIT_ENABLE_INSPECT_BY_NAME="$EXPOSE_INIT_ENABLE_INSPECT_BY_NAME" \
    EXPOSE_INIT_ENABLE_LOAD_VENDOR_MODULES="$EXPOSE_INIT_ENABLE_LOAD_VENDOR_MODULES" \
    EXPOSE_INIT_MODULE_LOAD_LIST_PATH="$EXPOSE_INIT_MODULE_LOAD_LIST_PATH" \
    EXPOSE_INIT_MODULE_LOAD_SOURCE="$EXPOSE_INIT_MODULE_LOAD_SOURCE" \
    EXPOSE_INIT_MODULE_BASE_DIR="$EXPOSE_INIT_MODULE_BASE_DIR" \
    EXPOSE_INIT_MODULE_LOAD_PASSES="$EXPOSE_INIT_MODULE_LOAD_PASSES" \
    EXPOSE_INIT_ENABLE_STORAGE_PROBE="$EXPOSE_INIT_ENABLE_STORAGE_PROBE" \
    EXPOSE_INIT_ENABLE_UFS_DRIVER_DIAG="$EXPOSE_INIT_ENABLE_UFS_DRIVER_DIAG" \
    EXPOSE_INIT_ENABLE_DISPLAY_DRIVER_DIAG="$EXPOSE_INIT_ENABLE_DISPLAY_DRIVER_DIAG" \
    EXPOSE_INIT_ENABLE_DISPLAY_SUPPLIER_BIND_DIAG="$EXPOSE_INIT_ENABLE_DISPLAY_SUPPLIER_BIND_DIAG" \
    EXPOSE_INIT_ENABLE_PRE_KEYBOARD_STATUS="$EXPOSE_INIT_ENABLE_PRE_KEYBOARD_STATUS" \
    EXPOSE_INIT_ENABLE_CONTROL_PLANE="$EXPOSE_INIT_ENABLE_CONTROL_PLANE" \
    EXPOSE_INIT_STAGE0_CONTROL_SECONDS="$EXPOSE_INIT_STAGE0_CONTROL_SECONDS" \
    EXPOSE_INIT_ENABLE_USB_CONTROL="$EXPOSE_INIT_ENABLE_USB_CONTROL" \
    EXPOSE_INIT_ENABLE_USB_CONTROL_BIND="$EXPOSE_INIT_ENABLE_USB_CONTROL_BIND" \
    EXPOSE_INIT_ENABLE_USB_GADGET_NCM="$EXPOSE_INIT_ENABLE_USB_GADGET_NCM" \
    EXPOSE_INIT_ENABLE_USB_GADGET_HID="$EXPOSE_INIT_ENABLE_USB_GADGET_HID" \
    EXPOSE_INIT_ENABLE_USB_ROLE_FORCE="$EXPOSE_INIT_ENABLE_USB_ROLE_FORCE" \
    EXPOSE_INIT_USB_ROLE_FORCE_INTERVAL="$EXPOSE_INIT_USB_ROLE_FORCE_INTERVAL" \
    EXPOSE_INIT_ENABLE_USB_DRIVER_DIAG="$EXPOSE_INIT_ENABLE_USB_DRIVER_DIAG" \
    EXPOSE_INIT_ENABLE_USB_DRIVER_BIND="$EXPOSE_INIT_ENABLE_USB_DRIVER_BIND" \
    EXPOSE_INIT_ENABLE_BOOT_PROP_MARKER="$EXPOSE_INIT_ENABLE_BOOT_PROP_MARKER" \
    EXPOSE_INIT_BOOT_PROP_MARKER_PATH="$EXPOSE_INIT_BOOT_PROP_MARKER_PATH" \
    EXPOSE_INIT_BOOT_PROP_MARKER_KEY="$EXPOSE_INIT_BOOT_PROP_MARKER_KEY" \
    EXPOSE_INIT_BOOT_PROP_MARKER_PREFIX="$EXPOSE_INIT_BOOT_PROP_MARKER_PREFIX" \
    "$SCRIPT_DIR/build-pixel-10-pro-xl-init-boot-probe-image.sh" >>"$SUMMARY_PATH" 2>&1
fi

{
    echo "probe_init_boot_image_sha256=$(sha256_file "$PROBE_INIT_BOOT_IMAGE")"
    echo "Entering fastboot"
} >>"$SUMMARY_PATH"

enter_fastboot_from_android

ACTIVE_SLOT="$(
    fastboot_cmd getvar current-slot 2>&1 |
        awk -F': ' '/current-slot/ { gsub(/\r/, "", $2); print $2; exit }'
)"

if [ -z "$ACTIVE_SLOT" ]; then
    echo "ERROR: Could not determine active slot." >&2
    exit 1
fi

INIT_BOOT_PARTITION="init_boot_${ACTIVE_SLOT}"

{
    echo "active_slot=$ACTIVE_SLOT"
    echo "init_boot_partition=$INIT_BOOT_PARTITION"
    echo "Flashing wrapper init_boot without normal reboot"
} >>"$SUMMARY_PATH"

fastboot_cmd flash "$INIT_BOOT_PARTITION" "$PROBE_INIT_BOOT_IMAGE" >>"$SUMMARY_PATH" 2>&1
PROBE_FLASHED=1

{
    echo "Temporarily booting source-built common/GKI boot image"
} >>"$SUMMARY_PATH"
fastboot_cmd boot "$PROBE_BOOT_IMAGE" >>"$SUMMARY_PATH" 2>&1

wait_for_adb_shell

EARLY_CAPTURE_REASON="window-timeout"
EARLY_OBSERVED_TARGET_PROCESS_PS_LINE=""
EARLY_CAPTURE_DEADLINE=$((SECONDS + EARLY_CAPTURE_WINDOW_SECONDS))
while [ "$SECONDS" -lt "$EARLY_CAPTURE_DEADLINE" ]; do
    EARLY_OBSERVED_TARGET_PROCESS_PS_LINE="$(target_process_ps_line)"
    if [ -n "$EARLY_OBSERVED_TARGET_PROCESS_PS_LINE" ]; then
        EARLY_CAPTURE_REASON="target-process-seen"
        break
    fi
    sleep "$EARLY_POLL_INTERVAL_SECONDS"
done

{
    echo "early_capture_reason=$EARLY_CAPTURE_REASON"
    echo "early_observed_target_process_ps_line=$EARLY_OBSERVED_TARGET_PROCESS_PS_LINE"
} >>"$SUMMARY_PATH"

EARLY_EVIDENCE_DIR="$(capture_probe_evidence early 0)"

wait_for_boot_completed
sleep "$POST_BOOT_COMPLETED_SETTLE_SECONDS"
LATE_EVIDENCE_DIR="$(capture_probe_evidence late "$WAIT_FOR_BOOT_COMPLETED_SECONDS")"

{
    echo "early_probe_evidence_dir=$EARLY_EVIDENCE_DIR"
    echo "early_probe_boot_completed=$(summary_field boot_completed "$EARLY_EVIDENCE_DIR/summary.txt")"
    echo "early_probe_proc_version=$(summary_field proc_version "$EARLY_EVIDENCE_DIR/summary.txt")"
    echo "early_probe_control_prop_line=$(grep -F "[$CONTROL_PROP_KEY]:" "$EARLY_EVIDENCE_DIR/getprop.txt" | head -1 | trim_cr || true)"
    echo "early_probe_boot_prop_marker_key_line=$(grep -F "[$EXPOSE_INIT_BOOT_PROP_MARKER_KEY]:" "$EARLY_EVIDENCE_DIR/getprop.txt" | head -1 | trim_cr || true)"
    echo "early_probe_target_process_ps_line=$(grep -F "$TARGET_PROCESS_NAME" "$EARLY_EVIDENCE_DIR/ps-all.txt" 2>/dev/null | head -1 | trim_cr || true)"
    echo "early_probe_boot_prop_marker_lines=$(captured_getprop_prefix_lines "$EXPOSE_INIT_BOOT_PROP_MARKER_PREFIX" "$EARLY_EVIDENCE_DIR/getprop.txt")"
    echo "late_probe_evidence_dir=$LATE_EVIDENCE_DIR"
    echo "late_probe_boot_completed=$(summary_field boot_completed "$LATE_EVIDENCE_DIR/summary.txt")"
    echo "late_probe_proc_version=$(summary_field proc_version "$LATE_EVIDENCE_DIR/summary.txt")"
    echo "late_probe_control_prop_line=$(grep -F "[$CONTROL_PROP_KEY]:" "$LATE_EVIDENCE_DIR/getprop.txt" | head -1 | trim_cr || true)"
    echo "late_probe_boot_prop_marker_key_line=$(grep -F "[$EXPOSE_INIT_BOOT_PROP_MARKER_KEY]:" "$LATE_EVIDENCE_DIR/getprop.txt" | head -1 | trim_cr || true)"
    echo "late_probe_target_process_ps_line=$(grep -F "$TARGET_PROCESS_NAME" "$LATE_EVIDENCE_DIR/ps-all.txt" 2>/dev/null | head -1 | trim_cr || true)"
    echo "late_probe_boot_prop_marker_lines=$(captured_getprop_prefix_lines "$EXPOSE_INIT_BOOT_PROP_MARKER_PREFIX" "$LATE_EVIDENCE_DIR/getprop.txt")"
    echo "Restoring stock init_boot"
} >>"$SUMMARY_PATH"

adb_cmd reboot bootloader
if ! wait_for_fastboot 60; then
    echo "ERROR: Device did not return to fastboot for stock init_boot restore." >&2
    exit 1
fi
assert_fastboot_product
fastboot_cmd flash "$INIT_BOOT_PARTITION" "$STOCK_INIT_BOOT_IMAGE" >>"$SUMMARY_PATH" 2>&1
fastboot_cmd reboot >>"$SUMMARY_PATH" 2>&1
PROBE_FLASHED=0

wait_for_boot_completed

{
    echo "postrestore_adb_state=$(adb_cmd get-state 2>/dev/null | trim_cr || true)"
    echo "postrestore_boot_completed=$(getprop_value sys.boot_completed)"
    echo "postrestore_control_prop=$(getprop_value "$CONTROL_PROP_KEY")"
    echo "postrestore_boot_prop_marker_key=$(getprop_value "$EXPOSE_INIT_BOOT_PROP_MARKER_KEY")"
    echo "postrestore_boot_prop_marker_stage0=$(getprop_value "$EXPOSE_INIT_BOOT_PROP_MARKER_PREFIX.stage0")"
    echo "postrestore_proc_version=$(adb_cmd shell cat /proc/version 2>/dev/null | trim_cr || true)"
} >>"$SUMMARY_PATH"

cat "$SUMMARY_PATH"
