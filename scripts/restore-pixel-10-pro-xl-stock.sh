#!/bin/bash
# Expose OS - Pixel 10 Pro XL guarded stock restore wrapper
# @ref LLP 0105#phase-0-stock-capture-and-restore-confidence — the local Pixel restore path should be guarded by product checks, bundle-compatibility review, and a recorded transcript before running flash-all.sh

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: restore-pixel-10-pro-xl-stock.sh [--execute] /path/to/staged-factory-bundle

Examples:
  ./scripts/restore-pixel-10-pro-xl-stock.sh \
      ~/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-*/ 

  ./scripts/restore-pixel-10-pro-xl-stock.sh --execute \
      ~/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-*/

Default behavior is a dry-run preflight. Pass --execute to actually run flash-all.sh.
Set ANDROID_SERIAL and/or FASTBOOT_SERIAL to pin the target phone; --execute
requires one of them so the factory flash-all.sh cannot choose among devices.
EOF
}

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
PIXEL_RESTORE_SUBDIR="${PIXEL_RESTORE_SUBDIR:-pixel-10-pro-xl}"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/$PIXEL_RESTORE_SUBDIR/restore-runs"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-mustang}"
EXPECTED_FASTBOOT_PRODUCT="${EXPECTED_FASTBOOT_PRODUCT:-mustang}"
ADB_SERIAL="${ANDROID_SERIAL:-}"
FASTBOOT_SERIAL="${FASTBOOT_SERIAL:-$ADB_SERIAL}"
EXECUTE="no"

while [ "$#" -gt 0 ]; do
    case "$1" in
        --execute)
            EXECUTE="yes"
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        --)
            shift
            break
            ;;
        -*)
            echo "ERROR: Unknown option: $1" >&2
            usage
            exit 1
            ;;
        *)
            break
            ;;
    esac
done

if [ "$#" -ne 1 ]; then
    usage
    exit 1
fi

STAGED_BUNDLE_DIR="${1%/}"
OUTPUT_DIR="$OUTPUT_ROOT/$STAMP"
SUMMARY_FILE="$OUTPUT_DIR/summary.txt"
TRANSCRIPT_FILE="$OUTPUT_DIR/flash-all-transcript.txt"

if [ "$EXECUTE" = "yes" ] && [ -z "$FASTBOOT_SERIAL" ]; then
    echo "ERROR: --execute requires ANDROID_SERIAL or FASTBOOT_SERIAL to pin the Pixel target." >&2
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
    # @ref LLP 0126#first-rule-find-the-host-before-the-phone - build-machine hosts multiple phones, so restore preflight must pin the intended serial.
    if [ -n "$ADB_SERIAL" ]; then
        adb -s "$ADB_SERIAL" "$@"
    else
        adb "$@"
    fi
}

fastboot_cmd() {
    # @ref LLP 0134#common-safety-rules - Pixel restore work must never guess among visible fastboot targets.
    if [ -n "$FASTBOOT_SERIAL" ]; then
        fastboot -s "$FASTBOOT_SERIAL" "$@"
    else
        fastboot "$@"
    fi
}

fastboot_has_device() {
    if [ -n "$FASTBOOT_SERIAL" ]; then
        fastboot devices 2>/dev/null | awk '{ print $1 }' | grep -Fx -q "$FASTBOOT_SERIAL"
        return
    fi
    fastboot devices 2>/dev/null | grep -q .
}

wait_for_fastboot() {
    local attempts="${1:-60}"
    for _ in $(seq 1 "$attempts"); do
        if fastboot_has_device; then
            return 0
        fi
        sleep 1
    done
    return 1
}

assert_adb_product() {
    local product

    product="$(adb_cmd shell getprop ro.product.device 2>/dev/null | trim_cr || true)"
    if [ -z "$product" ]; then
        echo "ERROR: Could not determine adb product before rebooting to bootloader." >&2
        exit 1
    fi

    if [ "$product" != "$EXPECTED_ADB_PRODUCT" ]; then
        echo "ERROR: Refusing to use adb device product '$product'; expected '$EXPECTED_ADB_PRODUCT'." >&2
        exit 1
    fi
}

fastboot_var() {
    local var_name="$1"

    fastboot_cmd getvar "$var_name" 2>&1 |
        awk -F': ' -v key="$var_name" '$1 == key { print $2; exit }' |
        trim_cr
}

assert_fastboot_product() {
    local product

    product="$(fastboot_var product || true)"
    if [ -z "$product" ]; then
        echo "ERROR: Could not determine fastboot product." >&2
        exit 1
    fi

    if [ "$product" != "$EXPECTED_FASTBOOT_PRODUCT" ]; then
        echo "ERROR: Refusing to use fastboot device product '$product'; expected '$EXPECTED_FASTBOOT_PRODUCT'." >&2
        exit 1
    fi
}

parse_requirement() {
    local key="$1"
    local file="$2"

    sed -n "s/^require ${key}=//p" "$file" | head -1
}

ensure_bootloader_fastboot() {
    local is_userspace

    if fastboot_has_device; then
        :
    else
        require_command adb
        if ! adb_cmd get-state >/dev/null 2>&1; then
            echo "ERROR: No device is available over adb or fastboot." >&2
            echo "Connect the Pixel with USB debugging enabled or place it in bootloader fastboot manually." >&2
            exit 1
        fi

        assert_adb_product
        echo "Rebooting device to bootloader fastboot"
        adb_cmd reboot bootloader
        if ! wait_for_fastboot 60; then
            echo "ERROR: Device did not appear in fastboot mode." >&2
            exit 1
        fi
    fi

    assert_fastboot_product
    is_userspace="$(fastboot_var is-userspace || true)"
    if [ "$is_userspace" = "yes" ]; then
        echo "Rebooting from userspace fastbootd to bootloader fastboot"
        fastboot_cmd reboot bootloader
        if ! wait_for_fastboot 60; then
            echo "ERROR: Device did not return to bootloader fastboot." >&2
            exit 1
        fi
        assert_fastboot_product
    fi
}

if [ ! -d "$STAGED_BUNDLE_DIR" ]; then
    echo "ERROR: Staged bundle directory not found: $STAGED_BUNDLE_DIR" >&2
    exit 1
fi

STAGING_METADATA_FILE="$STAGED_BUNDLE_DIR/staging-metadata.txt"
ANDROID_INFO_FILE="$STAGED_BUNDLE_DIR/android-info.txt"
FASTBOOT_INFO_FILE="$STAGED_BUNDLE_DIR/fastboot-info.txt"
FLASH_ALL_FILE="$(
    find "$STAGED_BUNDLE_DIR/unpacked" -type f -name 'flash-all.sh' -print -quit 2>/dev/null || true
)"

if [ ! -f "$STAGING_METADATA_FILE" ]; then
    echo "ERROR: Missing staging metadata: $STAGING_METADATA_FILE" >&2
    exit 1
fi

if [ ! -f "$ANDROID_INFO_FILE" ]; then
    echo "ERROR: Missing android-info.txt in staged bundle: $STAGED_BUNDLE_DIR" >&2
    exit 1
fi

if [ ! -f "$FASTBOOT_INFO_FILE" ]; then
    echo "ERROR: Missing fastboot-info.txt in staged bundle: $STAGED_BUNDLE_DIR" >&2
    exit 1
fi

if [ -z "$FLASH_ALL_FILE" ] || [ ! -f "$FLASH_ALL_FILE" ]; then
    echo "ERROR: Could not find flash-all.sh under $STAGED_BUNDLE_DIR/unpacked" >&2
    exit 1
fi

CHECKSUM_STATUS="$(awk -F= '$1 == "checksum_status" { print $2; exit }' "$STAGING_METADATA_FILE")"
CHECKSUM_SOURCE="$(awk -F= '$1 == "checksum_source" { print $2; exit }' "$STAGING_METADATA_FILE")"

if [ "$CHECKSUM_STATUS" != "verified" ]; then
    echo "ERROR: Local flash-all restore requires a fully verified factory bundle." >&2
    echo "Current checksum status: ${CHECKSUM_STATUS:-unknown} (${CHECKSUM_SOURCE:-unknown})" >&2
    echo "Re-stage the exact bundle with Google's full published SHA256, or use Android Flash Tool instead." >&2
    exit 1
fi

require_command fastboot
FASTBOOT_BIN="$(command -v fastboot)"
ensure_bootloader_fastboot

DEVICE_PRODUCT="$(fastboot_var product || true)"
DEVICE_BOOTLOADER="$(fastboot_var version-bootloader || true)"
DEVICE_BASEBAND="$(fastboot_var version-baseband || true)"
DEVICE_FASTBOOT_MODE="$(fastboot_var is-userspace || true)"

REQUIRED_BOARDS="$(parse_requirement board "$ANDROID_INFO_FILE" || true)"
REQUIRED_BOOTLOADER="$(parse_requirement version-bootloader "$ANDROID_INFO_FILE" || true)"
REQUIRED_BASEBAND="$(parse_requirement version-baseband "$ANDROID_INFO_FILE" || true)"

if [ -n "$REQUIRED_BOARDS" ]; then
    case "|$REQUIRED_BOARDS|" in
        *"|$DEVICE_PRODUCT|"*)
            ;;
        *)
            echo "ERROR: Staged bundle board requirement does not include the connected device." >&2
            echo "Required boards: $REQUIRED_BOARDS" >&2
            echo "Connected product: $DEVICE_PRODUCT" >&2
            exit 1
            ;;
    esac
fi

if [ -n "$REQUIRED_BOOTLOADER" ] && [ -n "$DEVICE_BOOTLOADER" ] && [ "$REQUIRED_BOOTLOADER" != "$DEVICE_BOOTLOADER" ]; then
    echo "ERROR: Bootloader version mismatch between device and staged bundle." >&2
    echo "Bundle requires: $REQUIRED_BOOTLOADER" >&2
    echo "Device reports:  $DEVICE_BOOTLOADER" >&2
    echo "Use Android Flash Tool or stage the exact factory image matching the delivered device." >&2
    exit 1
fi

if [ -n "$REQUIRED_BASEBAND" ] && [ -n "$DEVICE_BASEBAND" ] && [ "$REQUIRED_BASEBAND" != "$DEVICE_BASEBAND" ]; then
    echo "ERROR: Baseband version mismatch between device and staged bundle." >&2
    echo "Bundle requires: $REQUIRED_BASEBAND" >&2
    echo "Device reports:  $DEVICE_BASEBAND" >&2
    echo "Use Android Flash Tool or stage the exact factory image matching the delivered device." >&2
    exit 1
fi

mkdir -p "$OUTPUT_DIR"

{
    echo "timestamp_utc=$STAMP"
    echo "execute=$EXECUTE"
    echo "staged_bundle_dir=$STAGED_BUNDLE_DIR"
    echo "flash_all_file=$FLASH_ALL_FILE"
    echo "android_info_file=$ANDROID_INFO_FILE"
    echo "fastboot_info_file=$FASTBOOT_INFO_FILE"
    echo "checksum_status=$CHECKSUM_STATUS"
    echo "checksum_source=$CHECKSUM_SOURCE"
    echo "device_product=$DEVICE_PRODUCT"
    echo "device_bootloader=$DEVICE_BOOTLOADER"
    echo "device_baseband=$DEVICE_BASEBAND"
    echo "device_fastboot_mode=${DEVICE_FASTBOOT_MODE:-no}"
    echo "required_boards=$REQUIRED_BOARDS"
    echo "required_bootloader=$REQUIRED_BOOTLOADER"
    echo "required_baseband=$REQUIRED_BASEBAND"
    echo "android_serial=$ADB_SERIAL"
    echo "fastboot_serial=$FASTBOOT_SERIAL"
} >"$SUMMARY_FILE"

cp -f "$ANDROID_INFO_FILE" "$OUTPUT_DIR/android-info.txt"
cp -f "$FASTBOOT_INFO_FILE" "$OUTPUT_DIR/fastboot-info.txt"
fastboot_cmd getvar all >"$OUTPUT_DIR/getvar-all.txt" 2>&1 || true

if [ "$EXECUTE" != "yes" ]; then
    echo "Preflight passed. Summary written to: $SUMMARY_FILE"
    echo "Dry run only. Re-run with --execute to run: $FLASH_ALL_FILE"
    exit 0
fi

echo "Preflight passed. Running local stock restore via: $FLASH_ALL_FILE"
echo "Transcript will be written to: $TRANSCRIPT_FILE"

(
    WRAPPER_DIR="$OUTPUT_DIR/fastboot-wrapper"
    mkdir -p "$WRAPPER_DIR"
    cat >"$WRAPPER_DIR/fastboot" <<EOF
#!/bin/sh
exec "$FASTBOOT_BIN" -s "$FASTBOOT_SERIAL" "\$@"
EOF
    chmod 0755 "$WRAPPER_DIR/fastboot"
    cd "$(dirname "$FLASH_ALL_FILE")"
    PATH="$WRAPPER_DIR:$PATH" ANDROID_SERIAL="$FASTBOOT_SERIAL" bash "./$(basename "$FLASH_ALL_FILE")"
) 2>&1 | tee "$TRANSCRIPT_FILE"

echo "Local stock restore finished. Re-enable USB debugging and re-run the stock and bootloader capture scripts."
