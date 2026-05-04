#!/bin/bash
# Expose OS - review P-LAVENDER Pixel 10a qualification smoke output
# @ref LLP 0134#p-lavender - Lavender qualification evidence must prove stallion-specific stock restore and probe artifacts.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage:
  scripts/review-p-lavender-qualification-smoke.sh /path/to/summary.txt

Optional environment:
  EXPECTED_SERIAL                    Defaults to 5B281JEA315841.
  EXPECTED_PRODUCT                   Defaults to stallion.
  EXPECTED_BUILD_FINGERPRINT         Defaults to CP1A.260405.005 stallion stock.
  EXPECTED_PROBE_BOOT_IMAGE_SHA256   Defaults to the P-LAVENDER common/GKI boot image.
  EXPECTED_PROBE_INIT_BOOT_SHA256    Defaults to the P-LAVENDER init_boot wrapper.
  EXPECTED_STOCK_INIT_BOOT_SHA256    Defaults to CP1A.260405.005 stock init_boot.
  EXPECTED_WRAPPER_MODE              Defaults to expose-init-poll-handoff-with-build-prop.
  EXPECTED_CONTROL_PROP_VALUE        Defaults to CP1A.260405.LAV001.
  EXPECTED_STOCK_CONTROL_PROP        Defaults to CP1A.260405.005.
EOF
}

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
    usage
    exit 0
fi

if [ "$#" -ne 1 ]; then
    usage
    exit 2
fi

SUMMARY_FILE="$1"
EXPECTED_SERIAL="${EXPECTED_SERIAL:-5B281JEA315841}"
EXPECTED_PRODUCT="${EXPECTED_PRODUCT:-stallion}"
EXPECTED_BUILD_FINGERPRINT="${EXPECTED_BUILD_FINGERPRINT:-google/stallion/stallion:16/CP1A.260405.005/15001963:user/release-keys}"
EXPECTED_PROBE_BOOT_IMAGE_SHA256="${EXPECTED_PROBE_BOOT_IMAGE_SHA256:-168b03e15c4dc1fdaa71c245a16a1345a38bd1a1dc219b24026f508edd3886d2}"
EXPECTED_PROBE_INIT_BOOT_SHA256="${EXPECTED_PROBE_INIT_BOOT_SHA256:-71def6cff76f862913aa66ca51843c72b1344dacf8e5b2feff14b9f606ef3b07}"
EXPECTED_STOCK_INIT_BOOT_SHA256="${EXPECTED_STOCK_INIT_BOOT_SHA256:-2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea}"
EXPECTED_WRAPPER_MODE="${EXPECTED_WRAPPER_MODE:-expose-init-poll-handoff-with-build-prop}"
EXPECTED_CONTROL_PROP_VALUE="${EXPECTED_CONTROL_PROP_VALUE:-CP1A.260405.LAV001}"
EXPECTED_STOCK_CONTROL_PROP="${EXPECTED_STOCK_CONTROL_PROP:-CP1A.260405.005}"
EXPECTED_CONTROL_PROP_KEY="${EXPECTED_CONTROL_PROP_KEY:-ro.bootimage.build.id}"
EXPECTED_BOOT_PROP_MARKER_ENABLED="${EXPECTED_BOOT_PROP_MARKER_ENABLED:-0}"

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
    local file="${2:-$SUMMARY_FILE}"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$file" 2>/dev/null | tr -d '\r'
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

require_dir() {
    local path="$1"
    local gate="$2"

    if [ -d "$path" ]; then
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

line_contains() {
    local gate="$1"
    local actual="$2"
    local expected="$3"

    if printf '%s' "$actual" | grep -F -q "$expected"; then
        status_line PASS "$gate" "$actual"
    else
        status_line GAP "$gate" "expected line containing '$expected', got '${actual:-missing}'"
    fi
}

check_evidence_dir() {
    local label="$1"
    local dir="$2"
    local evidence_summary="$dir/summary.txt"

    require_dir "$dir" "${label}_evidence_dir"
    require_file "$evidence_summary" "${label}_evidence_summary"
    if [ ! -f "$evidence_summary" ]; then
        return
    fi

    value_equals "${label}_serial" "$(summary_value serial "$evidence_summary")" "$EXPECTED_SERIAL"
    value_equals "${label}_adb_state" "$(summary_value adb_state "$evidence_summary")" device
    value_equals "${label}_boot_completed" "$(summary_value boot_completed "$evidence_summary")" 1
    value_equals "${label}_fingerprint" "$(summary_value build_fingerprint "$evidence_summary")" "$EXPECTED_BUILD_FINGERPRINT"
    value_equals "${label}_verifiedbootstate" "$(summary_value verifiedbootstate "$evidence_summary")" orange
    value_equals "${label}_flash_locked" "$(summary_value flash_locked "$evidence_summary")" 0
    value_equals "${label}_probe_boot_sha" "$(summary_value probe_boot_image_sha256 "$evidence_summary")" "$EXPECTED_PROBE_BOOT_IMAGE_SHA256"
    value_nonempty "${label}_proc_version" "$(summary_value proc_version "$evidence_summary")"
}

echo "P-LAVENDER Qualification Smoke Review"
echo "summary_file=$SUMMARY_FILE"
echo "expected_serial=$EXPECTED_SERIAL"
echo "expected_product=$EXPECTED_PRODUCT"
echo "expected_control_prop_value=$EXPECTED_CONTROL_PROP_VALUE"
echo

require_file "$SUMMARY_FILE" summary
if [ ! -f "$SUMMARY_FILE" ]; then
    echo
    echo "result=FAIL"
    exit 1
fi

value_equals pixel_probe_subdir "$(summary_value pixel_probe_subdir)" pixel-10a
value_equals pixel_factory_subdir "$(summary_value pixel_factory_subdir)" pixel-10a
value_equals probe_boot_image_sha256 "$(summary_value probe_boot_image_sha256)" "$EXPECTED_PROBE_BOOT_IMAGE_SHA256"
value_equals stock_init_boot_image_sha256 "$(summary_value stock_init_boot_image_sha256)" "$EXPECTED_STOCK_INIT_BOOT_SHA256"
value_equals probe_init_boot_image_sha256 "$(summary_value probe_init_boot_image_sha256)" "$EXPECTED_PROBE_INIT_BOOT_SHA256"
value_equals wrapper_mode "$(summary_value wrapper_mode)" "$EXPECTED_WRAPPER_MODE"
value_equals control_prop_key "$(summary_value control_prop_key)" "$EXPECTED_CONTROL_PROP_KEY"
value_equals control_prop_value "$(summary_value control_prop_value)" "$EXPECTED_CONTROL_PROP_VALUE"
value_equals preflight_adb_state "$(summary_value preflight_adb_state)" device
value_equals preflight_product "$(summary_value preflight_product)" "$EXPECTED_PRODUCT"
value_equals preflight_build_fingerprint "$(summary_value preflight_build_fingerprint)" "$EXPECTED_BUILD_FINGERPRINT"
value_equals preflight_control_prop "$(summary_value preflight_control_prop)" "$EXPECTED_STOCK_CONTROL_PROP"
value_equals expose_init_enable_boot_prop_marker "$(summary_value expose_init_enable_boot_prop_marker)" "$EXPECTED_BOOT_PROP_MARKER_ENABLED"

ACTIVE_SLOT="$(summary_value active_slot)"
case "$ACTIVE_SLOT" in
    a|b) status_line PASS active_slot "$ACTIVE_SLOT" ;;
    *) status_line GAP active_slot "expected a or b, got '${ACTIVE_SLOT:-missing}'" ;;
esac
value_equals init_boot_partition "$(summary_value init_boot_partition)" "init_boot_${ACTIVE_SLOT}"

EARLY_DIR="$(summary_value early_probe_evidence_dir)"
LATE_DIR="$(summary_value late_probe_evidence_dir)"
check_evidence_dir early "$EARLY_DIR"
check_evidence_dir late "$LATE_DIR"

value_equals early_probe_boot_completed "$(summary_value early_probe_boot_completed)" 1
value_equals late_probe_boot_completed "$(summary_value late_probe_boot_completed)" 1
line_contains early_probe_control_prop_line "$(summary_value early_probe_control_prop_line)" "[$EXPECTED_CONTROL_PROP_KEY]: [$EXPECTED_CONTROL_PROP_VALUE]"
line_contains late_probe_control_prop_line "$(summary_value late_probe_control_prop_line)" "[$EXPECTED_CONTROL_PROP_KEY]: [$EXPECTED_CONTROL_PROP_VALUE]"

value_equals postrestore_adb_state "$(summary_value postrestore_adb_state)" device
value_equals postrestore_boot_completed "$(summary_value postrestore_boot_completed)" 1
value_equals postrestore_control_prop "$(summary_value postrestore_control_prop)" "$EXPECTED_STOCK_CONTROL_PROP"
value_equals postrestore_boot_prop_marker_stage0 "$(summary_value postrestore_boot_prop_marker_stage0)" ""
value_nonempty postrestore_proc_version "$(summary_value postrestore_proc_version)"

if grep -E -i -q '(^|[^A-Z])(ERROR:|FAILED|FAILURE|fatal:)' "$SUMMARY_FILE"; then
    status_line GAP summary_errors "matched ERROR/FAILED/FAILURE/fatal text"
else
    status_line PASS summary_errors "none"
fi

echo
echo "pass_count=$PASS_COUNT"
echo "gap_count=$GAP_COUNT"

if [ "$GAP_COUNT" -eq 0 ]; then
    echo "result=PASS"
    exit 0
fi

echo "result=FAIL"
exit 3
