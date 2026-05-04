#!/bin/bash
# Expose OS - P-GREEN post-restore recapture helper
# @ref LLP 0134#p-green-green-pixel-10-pro-xl-sacrificial-after-admission - Green must close post-restore stock and unlocked-bootloader recaptures before qualification or sacrificial probes.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/recapture-p-green-post-restore-state.sh [--execute] [--mode auto|stock|bootloader]

Default behavior is a dry-run transport check. Pass --execute to run captures.

Modes:
  auto        If authorized ADB is present, capture stock Android first and then
              reboot/capture unlocked bootloader state. If only fastboot is
              present, capture unlocked bootloader state only.
  stock       Require authorized ADB and capture post-restore stock Android.
  bootloader  Require fastboot, or authorized ADB so the helper can reboot to
              bootloader, then capture/review unlocked bootloader state.

Environment:
  ANDROID_SERIAL / FASTBOOT_SERIAL   Defaults to P-GREEN serial 63180DLCQ000AN.
  EXPECTED_ADB_PRODUCT               Defaults to mustang.
  EXPECTED_FASTBOOT_PRODUCT          Defaults to mustang.
  EXPECTED_BUILD_FINGERPRINT         Defaults to CP1A.260405.005 mustang stock.
  EXPOSE_BUILD_ROOT                  Defaults to $HOME/expose-build.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/post-restore-recapture-runs"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUTPUT_DIR="$OUTPUT_ROOT/$STAMP"
SUMMARY_FILE="$OUTPUT_DIR/summary.txt"

P_GREEN_SERIAL="63180DLCQ000AN"
ADB_SERIAL="${ANDROID_SERIAL:-$P_GREEN_SERIAL}"
FASTBOOT_SERIAL="${FASTBOOT_SERIAL:-$ADB_SERIAL}"
EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-mustang}"
EXPECTED_FASTBOOT_PRODUCT="${EXPECTED_FASTBOOT_PRODUCT:-mustang}"
EXPECTED_BUILD_FINGERPRINT="${EXPECTED_BUILD_FINGERPRINT:-google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys}"
EXPECTED_FLASH_LOCKED="${EXPECTED_FLASH_LOCKED:-0}"
EXPECTED_BOOTLOADER_STATE="${EXPECTED_BOOTLOADER_STATE:-unlocked}"
WAIT_FOR_BOOT_COMPLETED_SECONDS="${WAIT_FOR_BOOT_COMPLETED_SECONDS:-180}"
WAIT_FOR_FINAL_ADB_SECONDS="${WAIT_FOR_FINAL_ADB_SECONDS:-60}"
EXECUTE="no"
MODE="auto"

while [ "$#" -gt 0 ]; do
    case "$1" in
        --execute)
            EXECUTE="yes"
            shift
            ;;
        --mode)
            if [ "$#" -lt 2 ]; then
                echo "ERROR: --mode requires a value." >&2
                usage
                exit 1
            fi
            MODE="$2"
            shift 2
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "ERROR: Unknown argument: $1" >&2
            usage
            exit 1
            ;;
    esac
done

case "$MODE" in
    auto|stock|bootloader) ;;
    *)
        echo "ERROR: Unsupported mode: $MODE" >&2
        usage
        exit 1
        ;;
esac

if [ -z "$ADB_SERIAL" ] || [ -z "$FASTBOOT_SERIAL" ]; then
    echo "ERROR: P-GREEN recapture requires ANDROID_SERIAL/FASTBOOT_SERIAL pinning." >&2
    exit 1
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

adb_cmd() {
    adb -s "$ADB_SERIAL" "$@"
}

fastboot_cmd() {
    fastboot -s "$FASTBOOT_SERIAL" "$@"
}

adb_state_for_target() {
    adb devices 2>/dev/null | awk -v serial="$ADB_SERIAL" '$1 == serial { print $2; exit }'
}

fastboot_has_target() {
    fastboot devices 2>/dev/null | awk '{ print $1 }' | grep -Fx -q "$FASTBOOT_SERIAL"
}

read_sysfs_file() {
    local path="$1"
    if [ -r "$path" ]; then
        tr -d '\r' <"$path"
    fi
}

usb_sysfs_entries_for_target() {
    local devices_root="/sys/bus/usb/devices"
    local d serial vendor product_id manufacturer product_name

    if [ ! -d "$devices_root" ]; then
        return 0
    fi

    for d in "$devices_root"/*; do
        [ -e "$d/serial" ] || continue
        serial="$(read_sysfs_file "$d/serial" || true)"
        if [ "$serial" != "$ADB_SERIAL" ] && [ "$serial" != "$FASTBOOT_SERIAL" ]; then
            continue
        fi
        vendor="$(read_sysfs_file "$d/idVendor" || true)"
        product_id="$(read_sysfs_file "$d/idProduct" || true)"
        manufacturer="$(read_sysfs_file "$d/manufacturer" || true)"
        product_name="$(read_sysfs_file "$d/product" || true)"
        printf 'path=%s vendor=%s product_id=%s serial=%s manufacturer=%s product_name=%s\n' \
            "${d##*/}" "$vendor" "$product_id" "$serial" "$manufacturer" "$product_name"
    done
}

fastboot_var() {
    local var_name="$1"

    fastboot_cmd getvar "$var_name" 2>&1 |
        awk -F': ' -v key="$var_name" '$1 == key { print $2; exit }' |
        trim_cr
}

getprop_value() {
    local key="$1"
    adb_cmd shell getprop "$key" 2>/dev/null | trim_cr
}

summary_set() {
    local key="$1"
    local value="$2"
    printf '%s=%s\n' "$key" "$value" >>"$SUMMARY_FILE"
}

summary_path() {
    local key="$1"
    local path="$2"
    if [ -n "$path" ]; then
        summary_set "$key" "$path"
    fi
}

wait_for_boot_completed() {
    local deadline=$((SECONDS + WAIT_FOR_BOOT_COMPLETED_SECONDS))
    while [ "$SECONDS" -lt "$deadline" ]; do
        if adb_cmd shell true >/dev/null 2>&1 &&
            [ "$(getprop_value sys.boot_completed || true)" = "1" ]; then
            return 0
        fi
        sleep 2
    done
    echo "ERROR: Timed out waiting for P-GREEN sys.boot_completed=1." >&2
    return 1
}

wait_for_final_adb() {
    local deadline=$((SECONDS + WAIT_FOR_FINAL_ADB_SECONDS))
    while [ "$SECONDS" -lt "$deadline" ]; do
        if adb_cmd shell true >/dev/null 2>&1 &&
            [ "$(getprop_value sys.boot_completed || true)" = "1" ]; then
            return 0
        fi
        sleep 2
    done
    return 1
}

assert_adb_product() {
    local product

    product="$(getprop_value ro.product.device || true)"
    if [ "$product" != "$EXPECTED_ADB_PRODUCT" ]; then
        echo "ERROR: Refusing adb product '${product:-missing}'; expected '$EXPECTED_ADB_PRODUCT'." >&2
        exit 1
    fi
}

assert_stock_summary() {
    local stock_dir="$1"
    local stock_summary="$stock_dir/summary.txt"
    local serial product fingerprint flash_locked bootloader_state

    serial="$(awk -F= '$1 == "serial" { print substr($0, length($1) + 2); exit }' "$stock_summary")"
    product="$(awk -F= '$1 == "product" { print substr($0, length($1) + 2); exit }' "$stock_summary")"
    fingerprint="$(awk -F= '$1 == "build_fingerprint" { print substr($0, length($1) + 2); exit }' "$stock_summary")"
    flash_locked="$(awk -F= '$1 == "flash_locked" { print substr($0, length($1) + 2); exit }' "$stock_summary")"
    bootloader_state="$(awk -F= '$1 == "bootloader_state" { print substr($0, length($1) + 2); exit }' "$stock_summary")"

    if [ "$serial" != "$ADB_SERIAL" ]; then
        echo "ERROR: Stock capture serial '$serial' did not match '$ADB_SERIAL'." >&2
        exit 1
    fi
    if [ "$product" != "$EXPECTED_ADB_PRODUCT" ]; then
        echo "ERROR: Stock capture product '$product' did not match '$EXPECTED_ADB_PRODUCT'." >&2
        exit 1
    fi
    if [ "$fingerprint" != "$EXPECTED_BUILD_FINGERPRINT" ]; then
        echo "ERROR: Stock capture fingerprint '$fingerprint' did not match '$EXPECTED_BUILD_FINGERPRINT'." >&2
        exit 1
    fi
    if [ "$flash_locked" != "$EXPECTED_FLASH_LOCKED" ]; then
        echo "ERROR: Stock capture flash_locked '$flash_locked' did not match '$EXPECTED_FLASH_LOCKED'." >&2
        exit 1
    fi
    if [ "$bootloader_state" != "$EXPECTED_BOOTLOADER_STATE" ]; then
        echo "ERROR: Stock capture bootloader_state '$bootloader_state' did not match '$EXPECTED_BOOTLOADER_STATE'." >&2
        exit 1
    fi
}

capture_stock_android() {
    local stock_log="$OUTPUT_DIR/stock-capture.log"
    local stock_dir

    echo "Waiting for P-GREEN stock Android boot completion"
    wait_for_boot_completed
    assert_adb_product

    ANDROID_SERIAL="$ADB_SERIAL" \
    EXPECTED_ADB_PRODUCT="$EXPECTED_ADB_PRODUCT" \
    "$SCRIPT_DIR/collect-pixel-10-pro-xl-device-info.sh" \
        --label p-green-post-restore-stock | tee "$stock_log"

    stock_dir="$(readlink -f "$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/stock-state/latest")"
    assert_stock_summary "$stock_dir"
    summary_path stock_capture "$stock_dir"
    summary_path stock_capture_log "$stock_log"
}

capture_unlocked_bootloader() {
    local bootloader_log="$OUTPUT_DIR/bootloader-capture.log"
    local review_log="$OUTPUT_DIR/bootloader-review.log"
    local bootloader_dir

    ANDROID_SERIAL="$ADB_SERIAL" \
    FASTBOOT_SERIAL="$FASTBOOT_SERIAL" \
    EXPECTED_ADB_PRODUCT="$EXPECTED_ADB_PRODUCT" \
    EXPECTED_FASTBOOT_PRODUCT="$EXPECTED_FASTBOOT_PRODUCT" \
    REBOOT_AFTER_CAPTURE=yes \
    "$SCRIPT_DIR/capture-pixel-10-pro-xl-bootloader-state.sh" \
        --label p-green-post-restore-unlocked | tee "$bootloader_log"

    bootloader_dir="$(readlink -f "$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/bootloader-state/latest")"

    EXPECTED_SERIAL="$FASTBOOT_SERIAL" \
    EXPECTED_PRODUCT="$EXPECTED_FASTBOOT_PRODUCT" \
    EXPECTED_UNLOCKED=yes \
    EXPECTED_LABEL=p-green-post-restore-unlocked \
    EXPECT_REBOOT_AFTER=yes \
    "$SCRIPT_DIR/review-pixel-10-pro-xl-bootloader-state.sh" "$bootloader_dir" | tee "$review_log"

    if ! grep -Fx -q "result=PASS" "$review_log"; then
        echo "ERROR: Bootloader review did not pass." >&2
        exit 1
    fi

    summary_path bootloader_capture "$bootloader_dir"
    summary_path bootloader_capture_log "$bootloader_log"
    summary_path bootloader_review_log "$review_log"
}

require_command adb
require_command fastboot
mkdir -p "$OUTPUT_DIR"
ln -sfn "$(basename "$OUTPUT_DIR")" "$OUTPUT_ROOT/latest"

adb devices -l >"$OUTPUT_DIR/adb-devices-l.txt" 2>&1 || true
fastboot devices -l >"$OUTPUT_DIR/fastboot-devices-l.txt" 2>&1 || true
USB_SYSFS_FILE="$OUTPUT_DIR/usb-sysfs-target.txt"
usb_sysfs_entries_for_target >"$USB_SYSFS_FILE" || true

ADB_STATE="$(adb_state_for_target || true)"
FASTBOOT_PRESENT="no"
if fastboot_has_target; then
    FASTBOOT_PRESENT="yes"
fi
USB_PRESENT="no"
USB_SYSFS_FIRST_LINE=""
if [ -s "$USB_SYSFS_FILE" ]; then
    USB_PRESENT="yes"
    USB_SYSFS_FIRST_LINE="$(head -n 1 "$USB_SYSFS_FILE")"
fi

{
    echo "timestamp_utc=$STAMP"
    echo "execute=$EXECUTE"
    echo "mode=$MODE"
    echo "android_serial=$ADB_SERIAL"
    echo "fastboot_serial=$FASTBOOT_SERIAL"
    echo "expected_adb_product=$EXPECTED_ADB_PRODUCT"
    echo "expected_fastboot_product=$EXPECTED_FASTBOOT_PRODUCT"
    echo "expected_build_fingerprint=$EXPECTED_BUILD_FINGERPRINT"
    echo "adb_state=${ADB_STATE:-absent}"
    echo "fastboot_present=$FASTBOOT_PRESENT"
    echo "usb_present=$USB_PRESENT"
    echo "usb_sysfs_target=$USB_SYSFS_FILE"
    echo "usb_sysfs_first_line=$USB_SYSFS_FIRST_LINE"
    echo "adb_devices_l=$OUTPUT_DIR/adb-devices-l.txt"
    echo "fastboot_devices_l=$OUTPUT_DIR/fastboot-devices-l.txt"
} >"$SUMMARY_FILE"

if [ "$EXECUTE" != "yes" ]; then
    echo "Dry-run only. Transport snapshot saved to: $OUTPUT_DIR"
    if [ "${ADB_STATE:-}" = "device" ]; then
        echo "P-GREEN is authorized over ADB; rerun with --execute to capture stock and unlocked bootloader state."
        summary_set result DRY_RUN_ADB_READY
        exit 0
    fi
    if [ "$FASTBOOT_PRESENT" = "yes" ]; then
        echo "P-GREEN is in fastboot; rerun with --execute --mode bootloader to capture unlocked bootloader state."
        summary_set result DRY_RUN_FASTBOOT_READY
        exit 0
    fi
    if [ -n "${ADB_STATE:-}" ]; then
        echo "P-GREEN is visible over ADB as '${ADB_STATE}', not an authorized shell target."
        summary_set result "DRY_RUN_ADB_${ADB_STATE}"
        exit 2
    fi
    if [ "$USB_PRESENT" = "yes" ]; then
        echo "P-GREEN is present on USB but absent from ADB and fastboot: $USB_SYSFS_FIRST_LINE"
        summary_set result DRY_RUN_USB_ONLY
        exit 2
    fi
    echo "P-GREEN is absent from ADB and fastboot."
    summary_set result DRY_RUN_TARGET_ABSENT
    exit 2
fi

case "$MODE" in
    auto)
        if [ "${ADB_STATE:-}" = "device" ]; then
            capture_stock_android
            capture_unlocked_bootloader
            if wait_for_final_adb; then
                summary_set final_adb_boot_completed yes
            else
                summary_set final_adb_boot_completed no
            fi
            summary_set result PASS_STOCK_AND_BOOTLOADER_RECAPTURED
        elif [ "$FASTBOOT_PRESENT" = "yes" ]; then
            capture_unlocked_bootloader
            summary_set result PASS_BOOTLOADER_ONLY_RECAPTURED
        elif [ -n "${ADB_STATE:-}" ]; then
            echo "ERROR: P-GREEN is visible over ADB as '${ADB_STATE}', not authorized as device." >&2
            summary_set result "BLOCKED_ADB_${ADB_STATE}"
            exit 2
        elif [ "$USB_PRESENT" = "yes" ]; then
            echo "ERROR: P-GREEN is present on USB but absent from ADB and fastboot: $USB_SYSFS_FIRST_LINE" >&2
            summary_set result BLOCKED_USB_ONLY
            exit 2
        else
            echo "ERROR: P-GREEN is absent from ADB and fastboot." >&2
            summary_set result BLOCKED_TARGET_ABSENT
            exit 2
        fi
        ;;
    stock)
        if [ "${ADB_STATE:-}" != "device" ]; then
            echo "ERROR: --mode stock requires authorized ADB state=device for P-GREEN." >&2
            summary_set result BLOCKED_STOCK_REQUIRES_ADB
            exit 2
        fi
        capture_stock_android
        summary_set result PASS_STOCK_RECAPTURED
        ;;
    bootloader)
        if [ "${ADB_STATE:-}" != "device" ] && [ "$FASTBOOT_PRESENT" != "yes" ]; then
            echo "ERROR: --mode bootloader requires P-GREEN in authorized ADB or fastboot." >&2
            summary_set result BLOCKED_BOOTLOADER_REQUIRES_TRANSPORT
            exit 2
        fi
        capture_unlocked_bootloader
        summary_set result PASS_BOOTLOADER_RECAPTURED
        ;;
esac

echo "Saved P-GREEN post-restore recapture run to: $OUTPUT_DIR"
