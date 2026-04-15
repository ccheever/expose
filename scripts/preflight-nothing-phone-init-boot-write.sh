#!/bin/bash
# Expose OS - Nothing Phone (4a) Pro init_boot write preflight
# @ref LLP 0106#phase-6-post-recovery-hardening — persistent init_boot writes need a concrete safety gate that proves rescue assets and review state exist locally
# @ref LLP 0107#hard-rule — reserve hardware must not take persistent init_boot risk until the rescue path has been exercised on other hardware
# @ref LLP 0109#phase-4-persistence-gate — the silver unit stays closed to init_boot persistence until the fleet and rescue gates are explicitly satisfied

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: ./scripts/preflight-nothing-phone-init-boot-write.sh [--probe-image /path/to/probe.img]

This is a dry-run gate for future experiment-tier init_boot writes.
It never reboots, flashes, or writes any partition.

Operator assertions are provided through environment variables:

  DEVICE_RISK_TIER=experiment
  RESCUE_PATH_EXERCISED_ON_OTHER_HARDWARE=yes
  REDUNDANCY_READY=yes
  STOCK_RESTORE_SET_REVIEWED=yes
  WRITE_PLAN_REVIEWED=yes
  ALLOW_ADJACENT_STOCK_SET=yes   # optional; default is exact stock-footer match only

Optional device targeting:

  ANDROID_SERIAL=<target-serial>

The script writes a timestamped summary under:

  ~/expose-build/firmware/nothing-4a-pro/init-boot-write-preflight/<timestamp>/
EOF
}

require_file() {
    if [ ! -f "$1" ]; then
        return 1
    fi
}

trim_cr() {
    tr -d '\r'
}

parse_avb_value() {
    local key="$1"
    local file="$2"

    awk -F': *' -v key="$key" '$1 == key { print $2; exit }' "$file"
}

parse_avb_prop() {
    local key="$1"
    local file="$2"

    sed -n "s/^    Prop: $key -> '\\(.*\\)'$/\\1/p" "$file" | head -1
}

summary_default_for_image() {
    local image_path="$1"
    local summary_path="${image_path%.img}.summary.txt"

    if [ "$summary_path" = "$image_path" ]; then
        summary_path="${image_path}.summary.txt"
    fi

    printf '%s\n' "$summary_path"
}

ensure_avbtool() {
    if command -v avbtool >/dev/null 2>&1; then
        AVBTOOL=(avbtool)
        AVBTOOL_SOURCE="command:avbtool"
        return
    fi

    if [ -f "$AVBTOOL_PY" ]; then
        AVBTOOL=(python3 "$AVBTOOL_PY")
        AVBTOOL_SOURCE="$AVBTOOL_PY"
        return
    fi

    AVBTOOL=()
    AVBTOOL_SOURCE="missing"
}

adb_cmd() {
    if [ -n "$ADB_SERIAL" ]; then
        adb -s "$ADB_SERIAL" "$@"
    else
        adb "$@"
    fi
}

adb_device_count() {
    adb devices 2>/dev/null | awk 'NR > 1 && NF >= 2 { count += 1 } END { print count + 0 }'
}

adb_shell_trimmed() {
    adb_cmd shell "$1" 2>/dev/null | trim_cr
}

append_blocker() {
    local blocker="$1"
    BLOCKERS+=("$blocker")
    printf '%s\n' "$blocker" >>"$BLOCKERS_FILE"
}

value_or_unknown() {
    if [ -n "${1:-}" ]; then
        printf '%s\n' "$1"
    else
        printf 'unknown\n'
    fi
}

join_lines() {
    local file="$1"
    if [ ! -s "$file" ]; then
        printf '\n'
        return
    fi

    paste -sd'|' "$file"
    printf '\n'
}

is_blocked_reserve_serial() {
    local serial="$1"
    local blocked

    for blocked in $KNOWN_GOOD_RESERVE_SERIALS; do
        if [ "$serial" = "$blocked" ]; then
            return 0
        fi
    done

    return 1
}

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
ARCHIVE_ROOT="${ARCHIVE_ROOT:-$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635}"
STOCK_INIT_BOOT_IMAGE="${STOCK_INIT_BOOT_IMAGE:-$ARCHIVE_ROOT/image-boot/init_boot.img}"
STOCK_ARCHIVE_ZIP="${STOCK_ARCHIVE_ZIP:-$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/source-archives/FroggerPro_B4.1-260323-1635.zip}"
SERVICE_ARCHIVE="${SERVICE_ARCHIVE:-$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/source-archives/Nothing Phone (4a) Pro (A069P) (FroggerPro) 25111Pro [Nothing OS4.1 Android 16] Unbrick Firmware & FRP Reset File [20260204_221542]_Filewale.com.rar}"
PROBE_IMAGE_DEFAULT="$EXPOSE_BUILD_ROOT/images/init_boot-expose-buildid-probe-footer-aware.img"
PROBE_IMAGE="${PROBE_IMAGE:-$PROBE_IMAGE_DEFAULT}"
PROBE_SUMMARY_FILE="${PROBE_SUMMARY_FILE:-$(summary_default_for_image "$PROBE_IMAGE")}"
AVBTOOL_PY="${AVBTOOL_PY:-$EXPOSE_BUILD_ROOT/tools/avbtool.py}"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/init-boot-write-preflight"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUTPUT_DIR="$OUTPUT_ROOT/$STAMP"
SUMMARY_FILE="$OUTPUT_DIR/summary.txt"
BLOCKERS_FILE="$OUTPUT_DIR/blockers.txt"
STOCK_AVB_INFO_FILE="$OUTPUT_DIR/staged-stock-init-boot-avb.txt"
PROBE_AVB_INFO_FILE="$OUTPUT_DIR/probe-init-boot-avb.txt"
LIVE_GETPROP_FILE="$OUTPUT_DIR/live-getprop.txt"
EXPECTED_PRODUCT="${EXPECTED_PRODUCT:-FroggerPro}"
KNOWN_GOOD_RESERVE_SERIALS="${KNOWN_GOOD_RESERVE_SERIALS:-00339362A000940}"
DEVICE_RISK_TIER="${DEVICE_RISK_TIER:-unknown}"
RESCUE_PATH_EXERCISED_ON_OTHER_HARDWARE="${RESCUE_PATH_EXERCISED_ON_OTHER_HARDWARE:-no}"
REDUNDANCY_READY="${REDUNDANCY_READY:-no}"
STOCK_RESTORE_SET_REVIEWED="${STOCK_RESTORE_SET_REVIEWED:-no}"
WRITE_PLAN_REVIEWED="${WRITE_PLAN_REVIEWED:-no}"
ALLOW_ADJACENT_STOCK_SET="${ALLOW_ADJACENT_STOCK_SET:-no}"
ADB_SERIAL="${ANDROID_SERIAL:-}"

while [ "$#" -gt 0 ]; do
    case "$1" in
        --probe-image)
            if [ "$#" -lt 2 ]; then
                echo "ERROR: --probe-image requires a path" >&2
                exit 1
            fi
            PROBE_IMAGE="$2"
            PROBE_SUMMARY_FILE="$(summary_default_for_image "$PROBE_IMAGE")"
            shift 2
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "ERROR: Unknown option: $1" >&2
            usage
            exit 1
            ;;
    esac
done

mkdir -p "$OUTPUT_DIR"
: >"$BLOCKERS_FILE"

BLOCKERS=()

ensure_avbtool

HOST_AVBTOOL_READY="no"
if [ "${#AVBTOOL[@]}" -gt 0 ]; then
    HOST_AVBTOOL_READY="yes"
else
    append_blocker "avbtool is unavailable; stage avbtool.py under ~/expose-build/tools or install avbtool on PATH"
fi

STOCK_INIT_BOOT_PRESENT="no"
STOCK_INIT_BOOT_FINGERPRINT=""
STOCK_INIT_BOOT_PARTITION_SIZE=""
if require_file "$STOCK_INIT_BOOT_IMAGE"; then
    STOCK_INIT_BOOT_PRESENT="yes"
else
    append_blocker "staged stock init_boot image missing: $STOCK_INIT_BOOT_IMAGE"
fi

if [ "$STOCK_INIT_BOOT_PRESENT" = "yes" ] && [ "$HOST_AVBTOOL_READY" = "yes" ]; then
    if "${AVBTOOL[@]}" info_image --image "$STOCK_INIT_BOOT_IMAGE" >"$STOCK_AVB_INFO_FILE" 2>"$OUTPUT_DIR/staged-stock-init-boot-avb.stderr"; then
        STOCK_INIT_BOOT_FINGERPRINT="$(parse_avb_prop "com.android.build.init_boot.fingerprint" "$STOCK_AVB_INFO_FILE")"
        STOCK_INIT_BOOT_PARTITION_SIZE="$(parse_avb_value "Image size" "$STOCK_AVB_INFO_FILE" | awk '{ print $1 }')"
    else
        append_blocker "could not parse staged stock init_boot AVB footer: $STOCK_INIT_BOOT_IMAGE"
    fi
fi

STOCK_ARCHIVE_PRESENT="no"
if require_file "$STOCK_ARCHIVE_ZIP"; then
    STOCK_ARCHIVE_PRESENT="yes"
else
    append_blocker "staged same-device stock archive missing: $STOCK_ARCHIVE_ZIP"
fi

SERVICE_ARCHIVE_PRESENT="no"
if require_file "$SERVICE_ARCHIVE"; then
    SERVICE_ARCHIVE_PRESENT="yes"
else
    append_blocker "staged Nothing service archive missing: $SERVICE_ARCHIVE"
fi

PROBE_IMAGE_PRESENT="no"
PROBE_IMAGE_AVB_READY="no"
PROBE_IMAGE_PARTITION_NAME=""
PROBE_IMAGE_ORIGINAL_SIZE=""
PROBE_IMAGE_SUMMARY_PRESENT="no"
PROBE_IMAGE_SUMMARY_AVB_FOOTER="unknown"
if require_file "$PROBE_IMAGE"; then
    PROBE_IMAGE_PRESENT="yes"
else
    append_blocker "probe image missing: $PROBE_IMAGE"
fi

if [ "$PROBE_IMAGE_PRESENT" = "yes" ] && [ "$HOST_AVBTOOL_READY" = "yes" ]; then
    if "${AVBTOOL[@]}" info_image --image "$PROBE_IMAGE" >"$PROBE_AVB_INFO_FILE" 2>"$OUTPUT_DIR/probe-init-boot-avb.stderr"; then
        PROBE_IMAGE_AVB_READY="yes"
        PROBE_IMAGE_PARTITION_NAME="$(sed -n 's/^      Partition Name: *//p' "$PROBE_AVB_INFO_FILE" | head -1)"
        PROBE_IMAGE_ORIGINAL_SIZE="$(parse_avb_value "Original image size" "$PROBE_AVB_INFO_FILE" | awk '{ print $1 }')"
    else
        append_blocker "probe image AVB footer could not be parsed: $PROBE_IMAGE"
    fi
fi

if [ "$PROBE_IMAGE_AVB_READY" = "yes" ] && [ "$PROBE_IMAGE_PARTITION_NAME" != "init_boot" ]; then
    append_blocker "probe image partition name is '$PROBE_IMAGE_PARTITION_NAME'; expected init_boot"
fi

if require_file "$PROBE_SUMMARY_FILE"; then
    PROBE_IMAGE_SUMMARY_PRESENT="yes"
    PROBE_IMAGE_SUMMARY_AVB_FOOTER="$(awk -F= '$1 == "avb_footer_preserved" { print $2; exit }' "$PROBE_SUMMARY_FILE")"
else
    PROBE_IMAGE_SUMMARY_AVB_FOOTER="missing"
fi

if [ "$PROBE_IMAGE_SUMMARY_AVB_FOOTER" != "yes" ]; then
    append_blocker "probe image summary does not confirm avb_footer_preserved=yes: $PROBE_SUMMARY_FILE"
fi

if [ "$DEVICE_RISK_TIER" != "experiment" ]; then
    append_blocker "operator did not confirm experiment-tier hardware (DEVICE_RISK_TIER=experiment)"
fi

if [ "$RESCUE_PATH_EXERCISED_ON_OTHER_HARDWARE" != "yes" ]; then
    append_blocker "rescue path has not been asserted as exercised on other hardware"
fi

if [ "$REDUNDANCY_READY" != "yes" ]; then
    append_blocker "fleet redundancy has not been asserted as ready for persistent init_boot risk"
fi

if [ "$STOCK_RESTORE_SET_REVIEWED" != "yes" ]; then
    append_blocker "coherent stock restore set has not been asserted as reviewed"
fi

if [ "$WRITE_PLAN_REVIEWED" != "yes" ]; then
    append_blocker "write plan and slot target have not been asserted as reviewed"
fi

LIVE_CAPTURE="no"
LIVE_CAPTURE_REASON="adb-unavailable"
LIVE_SERIAL=""
LIVE_PRODUCT=""
LIVE_BUILD_FINGERPRINT=""
LIVE_BOOTIMAGE_FINGERPRINT=""
LIVE_BOOTIMAGE_DEVICE_STATE=""
LIVE_NOTHING_VERSION_ID=""
LIVE_RESERVE_SERIAL_MATCH="no"
LIVE_STAGED_STOCK_MATCH="unknown"

if command -v adb >/dev/null 2>&1; then
    LIVE_CAPTURE_REASON="device-unreachable"

    if [ -z "$ADB_SERIAL" ] && [ "$(adb_device_count)" -gt 1 ]; then
        LIVE_CAPTURE_REASON="multiple-adb-devices-set-ANDROID_SERIAL"
        append_blocker "multiple adb devices detected; set ANDROID_SERIAL to the intended target"
    else
        if adb_cmd get-state >/dev/null 2>&1; then
            LIVE_CAPTURE="yes"
            LIVE_CAPTURE_REASON="captured"
            LIVE_SERIAL="$(adb_cmd get-serialno 2>/dev/null | trim_cr)"
            LIVE_PRODUCT="$(adb_shell_trimmed 'getprop ro.product.device')"
            LIVE_BUILD_FINGERPRINT="$(adb_shell_trimmed 'getprop ro.build.fingerprint')"
            LIVE_BOOTIMAGE_FINGERPRINT="$(adb_shell_trimmed 'getprop ro.bootimage.build.fingerprint')"
            LIVE_BOOTIMAGE_DEVICE_STATE="$(adb_shell_trimmed 'getprop ro.boot.vbmeta.device_state')"
            LIVE_NOTHING_VERSION_ID="$(adb_shell_trimmed 'getprop ro.nothing.version.id')"
            adb_cmd shell getprop 2>/dev/null | trim_cr >"$LIVE_GETPROP_FILE"

            if [ "$LIVE_PRODUCT" != "$EXPECTED_PRODUCT" ]; then
                append_blocker "connected adb product is '$LIVE_PRODUCT'; expected '$EXPECTED_PRODUCT'"
            fi

            if is_blocked_reserve_serial "$LIVE_SERIAL"; then
                LIVE_RESERVE_SERIAL_MATCH="yes"
                append_blocker "connected serial $LIVE_SERIAL is listed as known-good reserve hardware"
            fi

            if [ "$LIVE_BOOTIMAGE_DEVICE_STATE" != "unlocked" ]; then
                append_blocker "connected device state is '$LIVE_BOOTIMAGE_DEVICE_STATE'; expected unlocked before any persistent write"
            fi

            if [ -n "$STOCK_INIT_BOOT_FINGERPRINT" ] && [ -n "$LIVE_BOOTIMAGE_FINGERPRINT" ]; then
                if [ "$STOCK_INIT_BOOT_FINGERPRINT" = "$LIVE_BOOTIMAGE_FINGERPRINT" ]; then
                    LIVE_STAGED_STOCK_MATCH="yes"
                else
                    LIVE_STAGED_STOCK_MATCH="no"
                    if [ "$ALLOW_ADJACENT_STOCK_SET" != "yes" ]; then
                        append_blocker "staged stock init_boot footer fingerprint does not match live bootimage fingerprint"
                    fi
                fi
            fi
        else
            append_blocker "target device is not reachable over adb for preflight"
        fi
    fi
else
    append_blocker "adb is unavailable; target-device preflight could not run"
fi

STATUS="ready"
if [ "${#BLOCKERS[@]}" -gt 0 ]; then
    STATUS="blocked"
fi

{
    echo "timestamp_utc=$STAMP"
    echo "status=$STATUS"
    echo "output_dir=$OUTPUT_DIR"
    echo "probe_image=$PROBE_IMAGE"
    echo "probe_image_present=$PROBE_IMAGE_PRESENT"
    echo "probe_image_summary_file=$PROBE_SUMMARY_FILE"
    echo "probe_image_summary_present=$PROBE_IMAGE_SUMMARY_PRESENT"
    echo "probe_image_summary_avb_footer_preserved=$PROBE_IMAGE_SUMMARY_AVB_FOOTER"
    echo "probe_image_avb_ready=$PROBE_IMAGE_AVB_READY"
    echo "probe_image_partition_name=$PROBE_IMAGE_PARTITION_NAME"
    echo "probe_image_original_image_size=$PROBE_IMAGE_ORIGINAL_SIZE"
    echo "stock_init_boot_image=$STOCK_INIT_BOOT_IMAGE"
    echo "stock_init_boot_present=$STOCK_INIT_BOOT_PRESENT"
    echo "stock_init_boot_footer_fingerprint=$STOCK_INIT_BOOT_FINGERPRINT"
    echo "stock_init_boot_partition_size=$STOCK_INIT_BOOT_PARTITION_SIZE"
    echo "stock_archive_zip=$STOCK_ARCHIVE_ZIP"
    echo "stock_archive_present=$STOCK_ARCHIVE_PRESENT"
    echo "service_archive=$SERVICE_ARCHIVE"
    echo "service_archive_present=$SERVICE_ARCHIVE_PRESENT"
    echo "avbtool_source=$AVBTOOL_SOURCE"
    echo "operator_device_risk_tier=$DEVICE_RISK_TIER"
    echo "operator_rescue_path_exercised_on_other_hardware=$RESCUE_PATH_EXERCISED_ON_OTHER_HARDWARE"
    echo "operator_redundancy_ready=$REDUNDANCY_READY"
    echo "operator_stock_restore_set_reviewed=$STOCK_RESTORE_SET_REVIEWED"
    echo "operator_write_plan_reviewed=$WRITE_PLAN_REVIEWED"
    echo "operator_allow_adjacent_stock_set=$ALLOW_ADJACENT_STOCK_SET"
    echo "live_capture=$LIVE_CAPTURE"
    echo "live_capture_reason=$LIVE_CAPTURE_REASON"
    echo "live_serial=$LIVE_SERIAL"
    echo "live_product=$LIVE_PRODUCT"
    echo "live_build_fingerprint=$LIVE_BUILD_FINGERPRINT"
    echo "live_bootimage_fingerprint=$LIVE_BOOTIMAGE_FINGERPRINT"
    echo "live_bootimage_device_state=$LIVE_BOOTIMAGE_DEVICE_STATE"
    echo "live_nothing_version_id=$LIVE_NOTHING_VERSION_ID"
    echo "live_matches_known_good_reserve_serial=$LIVE_RESERVE_SERIAL_MATCH"
    echo "live_staged_stock_footer_matches_bootimage=$LIVE_STAGED_STOCK_MATCH"
    echo "blockers_file=$BLOCKERS_FILE"
    echo "blocker_count=${#BLOCKERS[@]}"
    echo "blockers=$(join_lines "$BLOCKERS_FILE")"
} >"$SUMMARY_FILE"

cat "$SUMMARY_FILE"

if [ "$STATUS" = "blocked" ]; then
    echo
    echo "Preflight blockers:"
    sed -n '1,200p' "$BLOCKERS_FILE"
    exit 1
fi

