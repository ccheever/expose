#!/bin/bash
# Expose OS - P-LAVENDER post-restore recapture plus qualification smoke chain
# @ref LLP 0134#p-lavender - Lavender must prove stallion restore recaptures before any D6 qualification smoke.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/run-p-lavender-postrestore-qualification-chain.sh [--execute]

Default behavior is a dry-run readiness check. Pass --execute to:
  1. run the P-LAVENDER post-restore recapture helper,
  2. require stock+unlocked bootloader recapture PASS, and
  3. run/review the P-LAVENDER common/GKI init_boot qualification smoke.

This script does not replace the D6 board claim. Before --execute, claim:
  build-machine-adb-server, build-machine-fastboot, build-machine-usb-p-lavender.

Environment:
  ANDROID_SERIAL / FASTBOOT_SERIAL   Defaults to P-LAVENDER serial 5B281JEA315841.
  EXPECTED_ADB_PRODUCT               Defaults to stallion.
  EXPECTED_FASTBOOT_PRODUCT          Defaults to stallion.
  EXPOSE_BUILD_ROOT                  Defaults to $HOME/expose-build.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/pixel-10a/p-lavender-qualification-chain-runs"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUTPUT_DIR="$OUTPUT_ROOT/$STAMP"
SUMMARY_FILE="$OUTPUT_DIR/summary.txt"

P_LAVENDER_SERIAL="5B281JEA315841"
ADB_SERIAL="${ANDROID_SERIAL:-$P_LAVENDER_SERIAL}"
FASTBOOT_SERIAL="${FASTBOOT_SERIAL:-$ADB_SERIAL}"
EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-stallion}"
EXPECTED_FASTBOOT_PRODUCT="${EXPECTED_FASTBOOT_PRODUCT:-stallion}"
EXPECTED_BUILD_FINGERPRINT="${EXPECTED_BUILD_FINGERPRINT:-google/stallion/stallion:16/CP1A.260405.005/15001963:user/release-keys}"
EXPECTED_PROBE_BOOT_IMAGE="$EXPOSE_BUILD_ROOT/firmware/pixel-10a/probe-images/p-lavender-common-gki-builtin-initramfs-poll-handoff-001/boot.img"
EXPECTED_PROBE_BOOT_IMAGE_SHA256="168b03e15c4dc1fdaa71c245a16a1345a38bd1a1dc219b24026f508edd3886d2"
EXPECTED_PROBE_INIT_BOOT_IMAGE="$EXPOSE_BUILD_ROOT/images/p-lavender-init-boot-wrapper-handoff-storage-smoke-001/init_boot.img"
EXPECTED_PROBE_INIT_BOOT_IMAGE_SHA256="71def6cff76f862913aa66ca51843c72b1344dacf8e5b2feff14b9f606ef3b07"
EXPECTED_STOCK_INIT_BOOT_IMAGE="$EXPOSE_BUILD_ROOT/firmware/pixel-10a/factory-images/stallion-cp1a.260405.005-factory-3ad1a9c1/unpacked/image/init_boot.img"
EXPECTED_STOCK_INIT_BOOT_IMAGE_SHA256="2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea"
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
        *)
            echo "ERROR: Unknown argument: $1" >&2
            usage
            exit 1
            ;;
    esac
done

if [ "$ADB_SERIAL" != "$P_LAVENDER_SERIAL" ] || [ "$FASTBOOT_SERIAL" != "$P_LAVENDER_SERIAL" ]; then
    echo "ERROR: P-LAVENDER qualification must pin both transports to $P_LAVENDER_SERIAL." >&2
    echo "ANDROID_SERIAL=$ADB_SERIAL FASTBOOT_SERIAL=$FASTBOOT_SERIAL" >&2
    exit 1
fi

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

summary_set() {
    printf '%s=%s\n' "$1" "$2" >>"$SUMMARY_FILE"
}

summary_value() {
    local key="$1"
    local file="$2"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$file" 2>/dev/null | tr -d '\r'
}

sha256_file() {
    sha256sum "$1" | awk '{ print $1 }'
}

verify_file_sha256() {
    local path="$1"
    local expected="$2"
    local label="$3"
    local actual

    if [ ! -f "$path" ]; then
        echo "ERROR: Missing $label: $path" >&2
        summary_set "${label}_path" "$path"
        summary_set "${label}_result" missing
        exit 1
    fi

    actual="$(sha256_file "$path")"
    summary_set "${label}_path" "$path"
    summary_set "${label}_sha256" "$actual"
    if [ "$actual" != "$expected" ]; then
        echo "ERROR: $label SHA-256 mismatch: expected $expected, got $actual" >&2
        summary_set "${label}_expected_sha256" "$expected"
        summary_set "${label}_result" mismatch
        exit 1
    fi
    summary_set "${label}_result" pass
}

latest_recapture_dir() {
    readlink -f "$EXPOSE_BUILD_ROOT/firmware/pixel-10a/post-restore-recapture-runs/latest" 2>/dev/null || true
}

record_recapture_summary() {
    local recapture_dir="$1"
    local recapture_summary="$recapture_dir/summary.txt"

    summary_set recapture_dir "$recapture_dir"
    summary_set recapture_summary "$recapture_summary"
    if [ -f "$recapture_summary" ]; then
        summary_set recapture_result "$(summary_value result "$recapture_summary")"
        summary_set recapture_adb_state "$(summary_value adb_state "$recapture_summary")"
        summary_set recapture_fastboot_present "$(summary_value fastboot_present "$recapture_summary")"
        summary_set recapture_usb_present "$(summary_value usb_present "$recapture_summary")"
        summary_set recapture_usb_sysfs_first_line "$(summary_value usb_sysfs_first_line "$recapture_summary")"
    else
        summary_set recapture_result missing
    fi
}

require_command adb
require_command fastboot
require_command sha256sum

mkdir -p "$OUTPUT_DIR"
ln -sfn "$(basename "$OUTPUT_DIR")" "$OUTPUT_ROOT/latest"

{
    echo "timestamp_utc=$STAMP"
    echo "execute=$EXECUTE"
    echo "android_serial=$ADB_SERIAL"
    echo "fastboot_serial=$FASTBOOT_SERIAL"
    echo "expected_adb_product=$EXPECTED_ADB_PRODUCT"
    echo "expected_fastboot_product=$EXPECTED_FASTBOOT_PRODUCT"
    echo "expected_build_fingerprint=$EXPECTED_BUILD_FINGERPRINT"
    echo "output_dir=$OUTPUT_DIR"
} >"$SUMMARY_FILE"

verify_file_sha256 "$EXPECTED_PROBE_BOOT_IMAGE" "$EXPECTED_PROBE_BOOT_IMAGE_SHA256" probe_boot_image
verify_file_sha256 "$EXPECTED_PROBE_INIT_BOOT_IMAGE" "$EXPECTED_PROBE_INIT_BOOT_IMAGE_SHA256" probe_init_boot_image
verify_file_sha256 "$EXPECTED_STOCK_INIT_BOOT_IMAGE" "$EXPECTED_STOCK_INIT_BOOT_IMAGE_SHA256" stock_init_boot_image

RECAPTURE_LOG="$OUTPUT_DIR/recapture.log"

if [ "$EXECUTE" != "yes" ]; then
    set +e
    ANDROID_SERIAL="$ADB_SERIAL" \
    FASTBOOT_SERIAL="$FASTBOOT_SERIAL" \
    EXPECTED_ADB_PRODUCT="$EXPECTED_ADB_PRODUCT" \
    EXPECTED_FASTBOOT_PRODUCT="$EXPECTED_FASTBOOT_PRODUCT" \
    EXPECTED_BUILD_FINGERPRINT="$EXPECTED_BUILD_FINGERPRINT" \
    "$SCRIPT_DIR/recapture-p-lavender-post-restore-state.sh" | tee "$RECAPTURE_LOG"
    RECAPTURE_RC=${PIPESTATUS[0]}
    set -e

    summary_set recapture_exit_code "$RECAPTURE_RC"
    summary_set recapture_log "$RECAPTURE_LOG"
    RECAPTURE_DIR="$(latest_recapture_dir)"
    record_recapture_summary "$RECAPTURE_DIR"
    RECAPTURE_RESULT="$(summary_value result "$RECAPTURE_DIR/summary.txt")"

    case "$RECAPTURE_RESULT" in
        DRY_RUN_ADB_READY)
            summary_set result DRY_RUN_READY_FOR_EXECUTE
            ;;
        DRY_RUN_FASTBOOT_READY)
            summary_set result DRY_RUN_BOOTLOADER_ONLY_RECAPTURE_READY_NOT_QUALIFICATION_READY
            ;;
        DRY_RUN_USB_ONLY)
            summary_set result DRY_RUN_BLOCKED_USB_ONLY
            ;;
        DRY_RUN_TARGET_ABSENT)
            summary_set result DRY_RUN_BLOCKED_TARGET_ABSENT
            ;;
        DRY_RUN_ADB_*)
            summary_set result "DRY_RUN_BLOCKED_${RECAPTURE_RESULT}"
            ;;
        *)
            summary_set result "DRY_RUN_BLOCKED_${RECAPTURE_RESULT:-UNKNOWN}"
            ;;
    esac

    echo "Saved P-LAVENDER qualification-chain dry run to: $OUTPUT_DIR"
    exit 0
fi

ANDROID_SERIAL="$ADB_SERIAL" \
FASTBOOT_SERIAL="$FASTBOOT_SERIAL" \
EXPECTED_ADB_PRODUCT="$EXPECTED_ADB_PRODUCT" \
EXPECTED_FASTBOOT_PRODUCT="$EXPECTED_FASTBOOT_PRODUCT" \
EXPECTED_BUILD_FINGERPRINT="$EXPECTED_BUILD_FINGERPRINT" \
"$SCRIPT_DIR/recapture-p-lavender-post-restore-state.sh" --execute | tee "$RECAPTURE_LOG"

summary_set recapture_log "$RECAPTURE_LOG"
RECAPTURE_DIR="$(latest_recapture_dir)"
record_recapture_summary "$RECAPTURE_DIR"
RECAPTURE_RESULT="$(summary_value result "$RECAPTURE_DIR/summary.txt")"

if [ "$RECAPTURE_RESULT" != "PASS_STOCK_AND_BOOTLOADER_RECAPTURED" ]; then
    echo "ERROR: Recapture result '$RECAPTURE_RESULT' does not qualify Lavender for smoke." >&2
    summary_set result "BLOCKED_RECAPTURE_${RECAPTURE_RESULT:-UNKNOWN}"
    exit 2
fi

SMOKE_SUMMARY="$OUTPUT_DIR/p-lavender-common-gki-init-boot-wrapper-smoke.summary.txt"
SMOKE_LOG="$OUTPUT_DIR/qualification-smoke.log"
REVIEW_LOG="$OUTPUT_DIR/qualification-smoke-review.log"

ANDROID_SERIAL="$ADB_SERIAL" \
FASTBOOT_SERIAL="$FASTBOOT_SERIAL" \
EXPECTED_ADB_PRODUCT="$EXPECTED_ADB_PRODUCT" \
EXPECTED_FASTBOOT_PRODUCT="$EXPECTED_FASTBOOT_PRODUCT" \
PIXEL_PROBE_SUBDIR=pixel-10a \
PIXEL_FACTORY_SUBDIR=pixel-10a \
PIXEL_FACTORY_BUNDLE_GLOB='stallion-*' \
PIXEL_STOCK_FACTORY_BUNDLE=stallion-cp1a.260405.005-factory-3ad1a9c1 \
PIXEL_IMAGE_LABEL=p-lavender \
PIXEL_PROBE_TAG_PREFIX=p_lavender \
PIXEL_SUMMARY_LABEL=p-lavender-common-gki-init-boot-wrapper-smoke \
PROBE_BOOT_IMAGE="$EXPECTED_PROBE_BOOT_IMAGE" \
STOCK_INIT_BOOT_IMAGE="$EXPECTED_STOCK_INIT_BOOT_IMAGE" \
PROBE_INIT_BOOT_IMAGE="$EXPECTED_PROBE_INIT_BOOT_IMAGE" \
SKIP_INIT_BOOT_BUILD=1 \
WRAPPER_MODE=expose-init-poll-handoff-with-build-prop \
CONTROL_PROP_VALUE=CP1A.260405.LAV001 \
TARGET_PROCESS_NAME=expose-init \
TARGET_PROCESS_PREFIX=p-lavender-expose-init \
TARGET_PROCESS_DISPLAY_NAME=PLavenderExposeInit \
EXPOSE_INIT_ENABLE_STORAGE_PROBE=1 \
EXPOSE_INIT_ENABLE_UFS_DRIVER_DIAG=1 \
EXPOSE_INIT_ENABLE_DISPLAY_DRIVER_DIAG=0 \
EXPOSE_INIT_ENABLE_DISPLAY_SUPPLIER_BIND_DIAG=0 \
EXPOSE_INIT_ENABLE_USB_DRIVER_DIAG=0 \
EXPOSE_INIT_ENABLE_USB_ROLE_FORCE=0 \
SUMMARY_PATH="$SMOKE_SUMMARY" \
"$SCRIPT_DIR/run-pixel-10-pro-xl-common-gki-init-boot-wrapper-probe.sh" | tee "$SMOKE_LOG"

EXPECTED_SERIAL="$ADB_SERIAL" \
EXPECTED_PRODUCT="$EXPECTED_ADB_PRODUCT" \
EXPECTED_BUILD_FINGERPRINT="$EXPECTED_BUILD_FINGERPRINT" \
EXPECTED_PROBE_BOOT_IMAGE_SHA256="$EXPECTED_PROBE_BOOT_IMAGE_SHA256" \
EXPECTED_PROBE_INIT_BOOT_SHA256="$EXPECTED_PROBE_INIT_BOOT_IMAGE_SHA256" \
EXPECTED_STOCK_INIT_BOOT_SHA256="$EXPECTED_STOCK_INIT_BOOT_IMAGE_SHA256" \
EXPECTED_CONTROL_PROP_VALUE=CP1A.260405.LAV001 \
"$SCRIPT_DIR/review-p-lavender-qualification-smoke.sh" "$SMOKE_SUMMARY" | tee "$REVIEW_LOG"

summary_set smoke_summary "$SMOKE_SUMMARY"
summary_set smoke_log "$SMOKE_LOG"
summary_set smoke_review_log "$REVIEW_LOG"
summary_set smoke_review_result "$(summary_value result "$REVIEW_LOG")"

if grep -Fx -q "result=PASS" "$REVIEW_LOG"; then
    summary_set result PASS_QUALIFICATION_SMOKE
    echo "Saved P-LAVENDER qualification-chain run to: $OUTPUT_DIR"
    exit 0
fi

summary_set result FAIL_QUALIFICATION_SMOKE
exit 3
