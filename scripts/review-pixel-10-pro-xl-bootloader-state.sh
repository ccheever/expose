#!/bin/bash
# Expose OS - review a Pixel 10 Pro XL bootloader-state capture.
# @ref LLP 0134#common-safety-rules - P-GREEN bootloader captures must be serial-pinned and reviewed before unlock, restore, or storage work.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage:
  scripts/review-pixel-10-pro-xl-bootloader-state.sh /path/to/bootloader-state-bundle

Optional environment:
  EXPECTED_SERIAL       Defaults to 63180DLCQ000AN.
  EXPECTED_PRODUCT      Defaults to mustang.
  EXPECTED_UNLOCKED     Defaults to no. Use yes for post-unlock captures.
  EXPECTED_LABEL        Optional exact summary label.
  EXPECT_REBOOT_AFTER   Defaults to yes.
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

BUNDLE_DIR="${1%/}"
EXPECTED_SERIAL="${EXPECTED_SERIAL:-63180DLCQ000AN}"
EXPECTED_PRODUCT="${EXPECTED_PRODUCT:-mustang}"
EXPECTED_UNLOCKED="${EXPECTED_UNLOCKED:-no}"
EXPECTED_LABEL="${EXPECTED_LABEL:-}"
EXPECT_REBOOT_AFTER="${EXPECT_REBOOT_AFTER:-yes}"

SUMMARY_FILE="$BUNDLE_DIR/summary.txt"
FASTBOOT_DEVICES_FILE="$BUNDLE_DIR/fastboot-devices.txt"
GETVAR_ALL_FILE="$BUNDLE_DIR/getvar-all.txt"
FAILURES_FILE="$BUNDLE_DIR/capture-failures.txt"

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

note_line() {
    local gate="$1"
    local detail="$2"

    printf '%-5s %s - %s\n' NOTE "$gate" "$detail"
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

summary_value() {
    local key="$1"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$SUMMARY_FILE"
}

getvar_file_for() {
    local key="$1"
    local suffix

    case "$key" in
        has-slot:*)
            suffix="${key#has-slot:}"
            printf '%s/has-slot-%s.txt\n' "$BUNDLE_DIR" "$suffix"
            ;;
        partition-size:*)
            suffix="${key#partition-size:}"
            printf '%s/partition-size-%s.txt\n' "$BUNDLE_DIR" "$suffix"
            ;;
        *)
            printf '%s/var-%s.txt\n' "$BUNDLE_DIR" "${key//:/-}"
            ;;
    esac
}

getvar_from_file() {
    local path="$1"
    local key="$2"

    awk -v key="$key" '
        {
            line = $0
            gsub(/\r/, "", line)
            sub(/^\(bootloader\)[[:space:]]*/, "", line)
            if (index(line, key ":") == 1) {
                value = substr(line, length(key) + 2)
                sub(/^[[:space:]]*/, "", value)
                print value
                exit
            }
        }
    ' "$path"
}

getvar_value() {
    local key="$1"
    local var_file
    local value=""

    var_file="$(getvar_file_for "$key")"
    if [ -f "$var_file" ]; then
        value="$(getvar_from_file "$var_file" "$key")"
    fi
    if [ -z "$value" ] && [ -f "$GETVAR_ALL_FILE" ]; then
        value="$(getvar_from_file "$GETVAR_ALL_FILE" "$key")"
    fi
    printf '%s\n' "$value"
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

hex_size_gt_zero() {
    local gate="$1"
    local value="$2"

    if printf '%s' "$value" | LC_ALL=C grep -E -q '^0x[0-9A-Fa-f]+$' && [ "$((value))" -gt 0 ]; then
        status_line PASS "$gate" "$value"
    else
        status_line GAP "$gate" "expected positive hex size, got '${value:-missing}'"
    fi
}

check_partition_size() {
    local part="$1"
    local value

    value="$(getvar_value "partition-size:$part")"
    hex_size_gt_zero "partition_size:$part" "$value"
}

check_has_slot() {
    local part="$1"
    local expected="$2"
    local value

    value="$(getvar_value "has-slot:$part")"
    value_equals "has_slot:$part" "$value" "$expected"
}

echo "Pixel 10 Pro XL Bootloader State Review"
echo "bundle_dir=$BUNDLE_DIR"
echo "expected_serial=$EXPECTED_SERIAL"
echo "expected_product=$EXPECTED_PRODUCT"
echo "expected_unlocked=$EXPECTED_UNLOCKED"
echo

if [ ! -d "$BUNDLE_DIR" ]; then
    echo "ERROR: Bootloader-state bundle not found: $BUNDLE_DIR" >&2
    exit 1
fi

require_file "$SUMMARY_FILE" summary
require_file "$FASTBOOT_DEVICES_FILE" fastboot_devices
require_file "$GETVAR_ALL_FILE" getvar_all

if [ ! -f "$SUMMARY_FILE" ] || [ ! -f "$GETVAR_ALL_FILE" ]; then
    echo
    echo "result=FAIL"
    exit 1
fi

if [ -f "$FAILURES_FILE" ]; then
    note_line capture_failures "optional capture failures recorded in $FAILURES_FILE; required gates are checked below"
else
    status_line PASS capture_failures "none"
fi

SUMMARY_LABEL="$(summary_value label)"
REBOOT_AFTER_CAPTURE="$(summary_value reboot_after_capture)"
SUMMARY_IS_USERSPACE="$(summary_value is_userspace)"
FASTBOOT_DEVICES_SUMMARY="$(summary_value fastboot_devices)"

if [ -n "$EXPECTED_LABEL" ]; then
    value_equals summary_label "$SUMMARY_LABEL" "$EXPECTED_LABEL"
else
    value_nonempty summary_label "$SUMMARY_LABEL"
fi
value_equals reboot_after_capture "$REBOOT_AFTER_CAPTURE" "$EXPECT_REBOOT_AFTER"
value_equals summary_is_userspace "$SUMMARY_IS_USERSPACE" no

if grep -E -q "^${EXPECTED_SERIAL}[[:space:]]" "$FASTBOOT_DEVICES_FILE"; then
    status_line PASS fastboot_devices_serial "$EXPECTED_SERIAL"
else
    status_line GAP fastboot_devices_serial "expected serial missing from fastboot-devices.txt"
fi
if printf '%s' "$FASTBOOT_DEVICES_SUMMARY" | grep -F -q "$EXPECTED_SERIAL"; then
    status_line PASS summary_fastboot_devices "$FASTBOOT_DEVICES_SUMMARY"
else
    status_line GAP summary_fastboot_devices "expected serial missing from summary"
fi

PRODUCT="$(getvar_value product)"
SERIALNO="$(getvar_value serialno)"
UNLOCKED="$(getvar_value unlocked)"
SECURE="$(getvar_value secure)"
CURRENT_SLOT="$(getvar_value current-slot)"
SLOT_COUNT="$(getvar_value slot-count)"
IS_USERSPACE="$(getvar_value is-userspace)"
BOOTLOADER_VERSION="$(getvar_value version-bootloader)"
BASEBAND_VERSION="$(getvar_value version-baseband)"

value_equals product "$PRODUCT" "$EXPECTED_PRODUCT"
value_equals serialno "$SERIALNO" "$EXPECTED_SERIAL"
value_equals unlocked "$UNLOCKED" "$EXPECTED_UNLOCKED"
value_equals secure "$SECURE" yes
case "$CURRENT_SLOT" in
    a|b) status_line PASS current_slot "$CURRENT_SLOT" ;;
    *) status_line GAP current_slot "expected a or b, got '${CURRENT_SLOT:-missing}'" ;;
esac
value_equals slot_count "$SLOT_COUNT" 2
value_equals is_userspace "$IS_USERSPACE" no
value_nonempty version_bootloader "$BOOTLOADER_VERSION"
value_nonempty version_baseband "$BASEBAND_VERSION"

check_has_slot metadata no
check_has_slot userdata no
check_has_slot super no
check_has_slot boot yes
check_has_slot init_boot yes
check_has_slot vendor_boot yes
check_partition_size metadata
check_partition_size userdata
check_partition_size super
check_partition_size boot_a
check_partition_size boot_b
check_partition_size init_boot_a
check_partition_size init_boot_b
check_partition_size vendor_boot_a
check_partition_size vendor_boot_b
check_partition_size vendor_kernel_boot_a
check_partition_size vendor_kernel_boot_b

echo
echo "pass_count=$PASS_COUNT"
echo "gap_count=$GAP_COUNT"

if [ "$GAP_COUNT" -eq 0 ]; then
    echo "result=PASS"
    exit 0
fi

echo "result=FAIL"
exit 1
