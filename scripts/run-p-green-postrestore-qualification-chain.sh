#!/bin/bash
# Expose OS - P-GREEN post-restore recapture plus qualification smoke chain
# @ref LLP 0134#p-green - Green must close post-restore recaptures, then pass a reversible qualification smoke before MAX77759, role/VBUS, or rootfs risk.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/run-p-green-postrestore-qualification-chain.sh [--execute]

Default behavior is a dry-run readiness check. Pass --execute to:
  1. run the P-GREEN post-restore recapture helper,
  2. require stock+unlocked bootloader recapture PASS, and
  3. run/review the P-GREEN common/GKI init_boot qualification smoke.

This script does not replace the D6 board claim. Before --execute, claim:
  build-machine-adb-server, build-machine-fastboot, build-machine-usb-p-green.

Environment:
  ANDROID_SERIAL / FASTBOOT_SERIAL   Defaults to P-GREEN serial 63180DLCQ000AN.
  EXPECTED_ADB_PRODUCT               Defaults to mustang.
  EXPECTED_FASTBOOT_PRODUCT          Defaults to mustang.
  EXPOSE_BUILD_ROOT                  Defaults to $HOME/expose-build.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-qualification-chain-runs"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUTPUT_DIR="$OUTPUT_ROOT/$STAMP"
SUMMARY_FILE="$OUTPUT_DIR/summary.txt"

P_GREEN_SERIAL="63180DLCQ000AN"
ADB_SERIAL="${ANDROID_SERIAL:-$P_GREEN_SERIAL}"
FASTBOOT_SERIAL="${FASTBOOT_SERIAL:-$ADB_SERIAL}"
EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-mustang}"
EXPECTED_FASTBOOT_PRODUCT="${EXPECTED_FASTBOOT_PRODUCT:-mustang}"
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

latest_recapture_dir() {
    readlink -f "$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/post-restore-recapture-runs/latest" 2>/dev/null || true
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
    echo "output_dir=$OUTPUT_DIR"
} >"$SUMMARY_FILE"

RECAPTURE_LOG="$OUTPUT_DIR/recapture.log"

if [ "$EXECUTE" != "yes" ]; then
    set +e
    ANDROID_SERIAL="$ADB_SERIAL" \
    FASTBOOT_SERIAL="$FASTBOOT_SERIAL" \
    EXPECTED_ADB_PRODUCT="$EXPECTED_ADB_PRODUCT" \
    EXPECTED_FASTBOOT_PRODUCT="$EXPECTED_FASTBOOT_PRODUCT" \
    "$SCRIPT_DIR/recapture-p-green-post-restore-state.sh" | tee "$RECAPTURE_LOG"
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

    echo "Saved P-GREEN qualification-chain dry run to: $OUTPUT_DIR"
    exit 0
fi

ANDROID_SERIAL="$ADB_SERIAL" \
FASTBOOT_SERIAL="$FASTBOOT_SERIAL" \
EXPECTED_ADB_PRODUCT="$EXPECTED_ADB_PRODUCT" \
EXPECTED_FASTBOOT_PRODUCT="$EXPECTED_FASTBOOT_PRODUCT" \
"$SCRIPT_DIR/recapture-p-green-post-restore-state.sh" --execute | tee "$RECAPTURE_LOG"

summary_set recapture_log "$RECAPTURE_LOG"
RECAPTURE_DIR="$(latest_recapture_dir)"
record_recapture_summary "$RECAPTURE_DIR"
RECAPTURE_RESULT="$(summary_value result "$RECAPTURE_DIR/summary.txt")"

if [ "$RECAPTURE_RESULT" != "PASS_STOCK_AND_BOOTLOADER_RECAPTURED" ]; then
    echo "ERROR: Recapture result '$RECAPTURE_RESULT' does not qualify Green for smoke." >&2
    summary_set result "BLOCKED_RECAPTURE_${RECAPTURE_RESULT:-UNKNOWN}"
    exit 2
fi

SMOKE_SUMMARY="$OUTPUT_DIR/p-green-common-gki-init-boot-wrapper-smoke.summary.txt"
SMOKE_LOG="$OUTPUT_DIR/qualification-smoke.log"
REVIEW_LOG="$OUTPUT_DIR/qualification-smoke-review.log"

ANDROID_SERIAL="$ADB_SERIAL" \
FASTBOOT_SERIAL="$FASTBOOT_SERIAL" \
EXPECTED_ADB_PRODUCT="$EXPECTED_ADB_PRODUCT" \
EXPECTED_FASTBOOT_PRODUCT="$EXPECTED_FASTBOOT_PRODUCT" \
WRAPPER_MODE=expose-init-poll-handoff-with-build-prop \
CONTROL_PROP_VALUE=CP1A.260405.117 \
EXPOSE_INIT_ENABLE_BOOT_PROP_MARKER=1 \
SUMMARY_PATH="$SMOKE_SUMMARY" \
"$SCRIPT_DIR/run-pixel-10-pro-xl-common-gki-init-boot-wrapper-probe.sh" | tee "$SMOKE_LOG"

EXPECTED_SERIAL="$ADB_SERIAL" \
EXPECTED_CONTROL_PROP_VALUE=CP1A.260405.117 \
"$SCRIPT_DIR/review-p-green-qualification-smoke.sh" "$SMOKE_SUMMARY" | tee "$REVIEW_LOG"

summary_set smoke_summary "$SMOKE_SUMMARY"
summary_set smoke_log "$SMOKE_LOG"
summary_set smoke_review_log "$REVIEW_LOG"
summary_set smoke_review_result "$(summary_value result "$REVIEW_LOG")"

if grep -Fx -q "result=PASS" "$REVIEW_LOG"; then
    summary_set result PASS_QUALIFICATION_SMOKE
    echo "Saved P-GREEN qualification-chain run to: $OUTPUT_DIR"
    exit 0
fi

summary_set result FAIL_QUALIFICATION_SMOKE
exit 3
