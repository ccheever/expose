#!/bin/bash
# Expose OS - review a Pixel 10 Pro XL guarded stock restore run.
# @ref LLP 0134#common-safety-rules - P-GREEN restore proof must be serial-pinned and reviewed before any qualification or risky probe.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage:
  scripts/review-pixel-10-pro-xl-restore-run.sh /path/to/restore-run

Optional environment:
  EXPECTED_SERIAL    Defaults to 63180DLCQ000AN.
  EXPECTED_PRODUCT   Defaults to mustang.
EOF
}

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
    usage
    exit 0
fi

if [ "$#" -ne 1 ]; then
    usage
    exit 1
fi

RUN_DIR="${1%/}"
EXPECTED_SERIAL="${EXPECTED_SERIAL:-63180DLCQ000AN}"
EXPECTED_PRODUCT="${EXPECTED_PRODUCT:-mustang}"
SUMMARY_FILE="$RUN_DIR/summary.txt"
TRANSCRIPT_FILE="$RUN_DIR/flash-all-transcript.txt"
GETVAR_FILE="$RUN_DIR/getvar-all.txt"

PASS_COUNT=0
GAP_COUNT=0

status_line() {
    local status="$1"
    local gate="$2"
    local detail="$3"

    printf '%-5s %s - %s\n' "$status" "$gate" "$detail"
    if [ "$status" = "PASS" ]; then
        PASS_COUNT=$((PASS_COUNT + 1))
    else
        GAP_COUNT=$((GAP_COUNT + 1))
    fi
}

summary_value() {
    local key="$1"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$SUMMARY_FILE"
}

require_file() {
    local path="$1"
    local gate="$2"

    if [ -f "$path" ]; then
        status_line PASS "$gate" "$path"
    else
        status_line GAP "$gate" "missing $path"
    fi
}

value_equals() {
    local gate="$1"
    local actual="$2"
    local expected="$3"

    if [ "$actual" = "$expected" ]; then
        status_line PASS "$gate" "$actual"
    else
        status_line GAP "$gate" "expected '$expected', got '${actual:-missing}'"
    fi
}

value_nonempty() {
    local gate="$1"
    local actual="$2"

    if [ -n "$actual" ]; then
        status_line PASS "$gate" "$actual"
    else
        status_line GAP "$gate" "missing"
    fi
}

if [ ! -d "$RUN_DIR" ]; then
    echo "ERROR: Restore run directory not found: $RUN_DIR" >&2
    exit 1
fi

echo "Pixel 10 Pro XL Restore Run Review"
echo "run_dir=$RUN_DIR"
echo "expected_serial=$EXPECTED_SERIAL"
echo "expected_product=$EXPECTED_PRODUCT"
echo

require_file "$SUMMARY_FILE" summary
if [ ! -f "$SUMMARY_FILE" ]; then
    echo
    echo "result=FAIL"
    exit 1
fi

require_file "$GETVAR_FILE" getvar_all

EXECUTE_VALUE="$(summary_value execute)"
CHECKSUM_STATUS="$(summary_value checksum_status)"
CHECKSUM_SOURCE="$(summary_value checksum_source)"
DEVICE_PRODUCT="$(summary_value device_product)"
ANDROID_SERIAL_VALUE="$(summary_value android_serial)"
FASTBOOT_SERIAL_VALUE="$(summary_value fastboot_serial)"
DEVICE_BOOTLOADER="$(summary_value device_bootloader)"
REQUIRED_BOOTLOADER="$(summary_value required_bootloader)"
DEVICE_BASEBAND="$(summary_value device_baseband)"
REQUIRED_BASEBAND="$(summary_value required_baseband)"

value_equals execute "$EXECUTE_VALUE" yes
value_equals checksum_status "$CHECKSUM_STATUS" verified
value_equals checksum_source "$CHECKSUM_SOURCE" full-sha256
value_equals device_product "$DEVICE_PRODUCT" "$EXPECTED_PRODUCT"
value_equals fastboot_serial "$FASTBOOT_SERIAL_VALUE" "$EXPECTED_SERIAL"
if [ -n "$ANDROID_SERIAL_VALUE" ]; then
    value_equals android_serial "$ANDROID_SERIAL_VALUE" "$EXPECTED_SERIAL"
else
    status_line PASS android_serial "empty is acceptable if run started from fastboot and fastboot_serial is pinned"
fi
value_nonempty device_bootloader "$DEVICE_BOOTLOADER"
value_nonempty required_bootloader "$REQUIRED_BOOTLOADER"
value_equals bootloader_match "$DEVICE_BOOTLOADER" "$REQUIRED_BOOTLOADER"
value_nonempty device_baseband "$DEVICE_BASEBAND"
value_nonempty required_baseband "$REQUIRED_BASEBAND"
value_equals baseband_match "$DEVICE_BASEBAND" "$REQUIRED_BASEBAND"

if [ -f "$TRANSCRIPT_FILE" ]; then
    if grep -E -i -q '(^|[^A-Z])(FAILED|FAILURE|error:|fatal:)' "$TRANSCRIPT_FILE"; then
        status_line GAP transcript_errors "matched failure/error text in $TRANSCRIPT_FILE"
    else
        status_line PASS transcript_errors "no failure/error text"
    fi

    if grep -E -q 'finished|Finished|reboot|Reboot' "$TRANSCRIPT_FILE"; then
        status_line PASS transcript_completion "completion/reboot marker present"
    else
        status_line GAP transcript_completion "no completion/reboot marker found"
    fi
else
    status_line GAP transcript "missing $TRANSCRIPT_FILE"
fi

echo
echo "pass_count=$PASS_COUNT"
echo "gap_count=$GAP_COUNT"

if [ "$GAP_COUNT" -eq 0 ]; then
    echo "result=PASS"
    exit 0
fi

echo "result=FAIL"
exit 1
