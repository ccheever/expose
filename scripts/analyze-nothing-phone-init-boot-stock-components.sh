#!/bin/bash
# Expose OS - Nothing Phone (4a) Pro stock init_boot component analysis
# @ref LLP 0099#stock-init_boot-component-analysis — the next safe step after the reversible boot.img discriminator is offline stock init_boot analysis plus read-only adb comparison

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: ./scripts/analyze-nothing-phone-init-boot-stock-components.sh [staged-bundle-dir]

Default staged bundle:
  ~/expose-build/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635

Optional live-device comparison:
  Set ANDROID_SERIAL to compare the staged init_boot contents against a live
  Nothing phone over read-only adb. If multiple adb devices are connected and
  ANDROID_SERIAL is unset, the live comparison is skipped.
EOF
}

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

sha256_file() {
    sha256sum "$1" | awk '{print $1}'
}

join_lines() {
    paste -sd' ' "$1"
}

bool_from_grep() {
    local pattern="$1"
    local path="$2"
    if grep -F -q "$pattern" "$path"; then
        echo "yes"
    else
        echo "no"
    fi
}

adb_device_count() {
    adb devices 2>/dev/null | awk 'NR > 1 && NF >= 2 { count += 1 } END { print count + 0 }'
}

adb_shell_trimmed() {
    adb shell "$1" 2>/dev/null | tr -d '\r'
}

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
DEFAULT_BUNDLE_DIR="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635"

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
    usage
    exit 0
fi

BUNDLE_DIR="${1:-$DEFAULT_BUNDLE_DIR}"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/images"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
ANALYSIS_DIR="$OUTPUT_ROOT/nothing-init-boot-stock-component-analysis-$STAMP"
WORK_DIR="$ANALYSIS_DIR/work"
RAMDISK_DIR="$WORK_DIR/ramdisk-unpacked"
SUMMARY_PATH="$ANALYSIS_DIR/summary.txt"
STOCK_RAMDISK_IMAGE="$BUNDLE_DIR/unpacked/init_boot/ramdisk"
ADB_SERIAL="${ANDROID_SERIAL:-}"

require_command lz4
require_command cpio
require_command sha256sum
require_command file
require_command strings
require_command find
require_command sed
require_command grep
require_command paste
require_command cmp

if [ ! -f "$STOCK_RAMDISK_IMAGE" ]; then
    echo "ERROR: stock init_boot ramdisk not found: $STOCK_RAMDISK_IMAGE" >&2
    exit 1
fi

mkdir -p "$ANALYSIS_DIR" "$WORK_DIR" "$RAMDISK_DIR"

lz4 -dc "$STOCK_RAMDISK_IMAGE" >"$WORK_DIR/ramdisk.cpio"
(cd "$RAMDISK_DIR" && cpio -idmu <"$WORK_DIR/ramdisk.cpio" >/dev/null 2>&1 || true)

find "$RAMDISK_DIR" -type f | sed "s#^$RAMDISK_DIR##" | sort >"$ANALYSIS_DIR/ramdisk-regular-files.txt"
find "$RAMDISK_DIR" -type l -exec ls -l {} + 2>/dev/null | sed "s# $RAMDISK_DIR/# /#g" >"$ANALYSIS_DIR/ramdisk-symlinks.txt" || true

BUILD_PROP_PATH="$RAMDISK_DIR/system/etc/ramdisk/build.prop"
SNAPUSERD_RC_PATH="$RAMDISK_DIR/system/etc/init/snapuserd.rc"
INIT_PATH="$RAMDISK_DIR/init"
SNAPUSERD_RAMDISK_PATH="$RAMDISK_DIR/system/bin/snapuserd_ramdisk"
SNAPUSERD_PATH="$RAMDISK_DIR/system/bin/snapuserd"

for required_path in "$BUILD_PROP_PATH" "$SNAPUSERD_RC_PATH" "$INIT_PATH" "$SNAPUSERD_RAMDISK_PATH" "$SNAPUSERD_PATH"; do
    if [ ! -e "$required_path" ]; then
        echo "ERROR: expected stock ramdisk path missing: $required_path" >&2
        exit 1
    fi
done

cp "$BUILD_PROP_PATH" "$ANALYSIS_DIR/staged-build.prop"
cp "$SNAPUSERD_RC_PATH" "$ANALYSIS_DIR/staged-snapuserd.rc"

sed -n 's/^\([^#][^=]*\)=.*/\1/p' "$BUILD_PROP_PATH" >"$ANALYSIS_DIR/staged-build-prop-keys.txt"

file \
    "$INIT_PATH" \
    "$SNAPUSERD_PATH" \
    "$SNAPUSERD_RAMDISK_PATH" >"$ANALYSIS_DIR/file-types.txt"

sha256sum \
    "$INIT_PATH" \
    "$SNAPUSERD_PATH" \
    "$SNAPUSERD_RAMDISK_PATH" \
    "$BUILD_PROP_PATH" \
    "$SNAPUSERD_RC_PATH" >"$ANALYSIS_DIR/checksums.txt"

wc -c \
    "$INIT_PATH" \
    "$SNAPUSERD_PATH" \
    "$SNAPUSERD_RAMDISK_PATH" \
    "$BUILD_PROP_PATH" \
    "$SNAPUSERD_RC_PATH" >"$ANALYSIS_DIR/file-sizes.txt"

strings -a "$INIT_PATH" |
    grep -nE 'debug_ramdisk|second_stage_resources|system/etc/ramdisk/build.prop|snapuserd|first_stage_ramdisk' \
    >"$ANALYSIS_DIR/init-strings.txt" || true

strings -a "$SNAPUSERD_RAMDISK_PATH" |
    grep -nE 'socket_handoff|second_stage_socket_handoff|snapuserd.ready|snapshot-merge|property_service|metadata/ota|proxy' \
    >"$ANALYSIS_DIR/snapuserd-ramdisk-strings.txt" || true

strings -a "$SNAPUSERD_PATH" |
    grep -nE 'socket_handoff|second_stage_socket_handoff|snapuserd.ready|snapshot-merge|property_service|metadata/ota|proxy' \
    >"$ANALYSIS_DIR/snapuserd-strings.txt" || true

RAMDISK_FILE_COUNT="$(wc -l <"$ANALYSIS_DIR/ramdisk-regular-files.txt" | tr -d ' ')"
RAMDISK_SYMLINK_COUNT="$(wc -l <"$ANALYSIS_DIR/ramdisk-symlinks.txt" | tr -d ' ')"
BUILD_PROP_KEY_COUNT="$(wc -l <"$ANALYSIS_DIR/staged-build-prop-keys.txt" | tr -d ' ')"
SNAPUSERD_LINK_TARGET="$(sed -n 's#^.*/system/bin/snapuserd -> ##p' "$ANALYSIS_DIR/ramdisk-symlinks.txt")"
STAGED_BUILD_PROP_SHA256="$(sha256_file "$BUILD_PROP_PATH")"
STAGED_SNAPUSERD_RC_SHA256="$(sha256_file "$SNAPUSERD_RC_PATH")"
STAGED_INIT_SHA256="$(sha256_file "$INIT_PATH")"
STAGED_SNAPUSERD_SHA256="$(sha256_file "$SNAPUSERD_PATH")"
STAGED_SNAPUSERD_RAMDISK_SHA256="$(sha256_file "$SNAPUSERD_RAMDISK_PATH")"

LIVE_CAPTURE="no"
LIVE_CAPTURE_REASON="adb-unavailable"
LIVE_DEVICE_SERIAL=""
LIVE_DEVICE_PRODUCT=""
LIVE_BUILD_FINGERPRINT=""
LIVE_BOOTIMAGE_BUILD_FINGERPRINT=""
LIVE_BOOTIMAGE_PROPERTY_KEYS=""
LIVE_VIRTUAL_AB_KEYS=""
LIVE_HAS_SNAPUSERD_RC="unknown"
LIVE_HAS_RAMDISK_BUILD_PROP="unknown"
LIVE_HAS_SNAPUSERD_RAMDISK="unknown"
LIVE_HAS_DEBUG_RAMDISK="unknown"
LIVE_HAS_SECOND_STAGE_RESOURCES="unknown"
LIVE_DEBUG_RAMDISK_EMPTY="unknown"
LIVE_SECOND_STAGE_RESOURCES_EMPTY="unknown"
LIVE_SNAPUSERD_RC_MATCHES_STAGED="unknown"

if command -v adb >/dev/null 2>&1; then
    if [ -n "$ADB_SERIAL" ] || [ "$(adb_device_count)" -le 1 ]; then
        if adb get-state >/dev/null 2>&1; then
            LIVE_CAPTURE="yes"
            LIVE_CAPTURE_REASON="captured"
            LIVE_DEVICE_SERIAL="$(adb get-serialno 2>/dev/null | tr -d '\r')"
            LIVE_DEVICE_PRODUCT="$(adb_shell_trimmed 'getprop ro.product.device')"
            LIVE_BUILD_FINGERPRINT="$(adb_shell_trimmed 'getprop ro.build.fingerprint')"
            LIVE_BOOTIMAGE_BUILD_FINGERPRINT="$(adb_shell_trimmed 'getprop ro.bootimage.build.fingerprint')"

            adb shell getprop 2>/dev/null | tr -d '\r' >"$ANALYSIS_DIR/live-getprop.txt"
            grep -E 'ro\.bootimage|ro\.product\.bootimage|snapuserd|virtual_ab|ro\.build\.fingerprint|ro\.product\.device' \
                "$ANALYSIS_DIR/live-getprop.txt" >"$ANALYSIS_DIR/live-getprop-filtered.txt" || true

            LIVE_BOOTIMAGE_PROPERTY_KEYS="$(sed -n 's/^\[\(ro\.\(bootimage\|product\.bootimage\)[^]]*\)\].*/\1/p' "$ANALYSIS_DIR/live-getprop-filtered.txt" | paste -sd' ' -)"
            LIVE_VIRTUAL_AB_KEYS="$(sed -n 's/^\[\(ro\.virtual_ab[^]]*\)\].*/\1/p' "$ANALYSIS_DIR/live-getprop-filtered.txt" | paste -sd' ' -)"

            adb shell 'ls -ld /debug_ramdisk /second_stage_resources /system/etc/init/snapuserd.rc /system/etc/ramdisk/build.prop /system/bin/snapuserd_ramdisk 2>&1 || true' \
                2>/dev/null | tr -d '\r' >"$ANALYSIS_DIR/live-runtime-paths.txt"

            LIVE_HAS_SNAPUSERD_RC="$(adb_shell_trimmed '[ -e /system/etc/init/snapuserd.rc ] && echo yes || echo no')"
            LIVE_HAS_RAMDISK_BUILD_PROP="$(adb_shell_trimmed '[ -e /system/etc/ramdisk/build.prop ] && echo yes || echo no')"
            LIVE_HAS_SNAPUSERD_RAMDISK="$(adb_shell_trimmed '[ -e /system/bin/snapuserd_ramdisk ] && echo yes || echo no')"
            LIVE_HAS_DEBUG_RAMDISK="$(adb_shell_trimmed '[ -d /debug_ramdisk ] && echo yes || echo no')"
            LIVE_HAS_SECOND_STAGE_RESOURCES="$(adb_shell_trimmed '[ -d /second_stage_resources ] && echo yes || echo no')"
            LIVE_DEBUG_RAMDISK_EMPTY="$(adb_shell_trimmed '[ -d /debug_ramdisk ] && [ -z "$(ls -A /debug_ramdisk 2>/dev/null)" ] && echo yes || echo no')"
            LIVE_SECOND_STAGE_RESOURCES_EMPTY="$(adb_shell_trimmed '[ -d /second_stage_resources ] && [ -z "$(ls -A /second_stage_resources 2>/dev/null)" ] && echo yes || echo no')"

            if adb shell 'cat /system/etc/init/snapuserd.rc' 2>/dev/null | tr -d '\r' >"$ANALYSIS_DIR/live-snapuserd.rc"; then
                if cmp -s "$SNAPUSERD_RC_PATH" "$ANALYSIS_DIR/live-snapuserd.rc"; then
                    LIVE_SNAPUSERD_RC_MATCHES_STAGED="yes"
                else
                    LIVE_SNAPUSERD_RC_MATCHES_STAGED="no"
                fi
            fi
        else
            LIVE_CAPTURE_REASON="device-unreachable"
        fi
    else
        LIVE_CAPTURE_REASON="multiple-adb-devices-set-ANDROID_SERIAL"
    fi
fi

{
    echo "timestamp_utc=$STAMP"
    echo "analysis_dir=$ANALYSIS_DIR"
    echo "bundle_dir=$BUNDLE_DIR"
    echo "stock_ramdisk_image=$STOCK_RAMDISK_IMAGE"
    echo "staged_ramdisk_regular_file_count=$RAMDISK_FILE_COUNT"
    echo "staged_ramdisk_symlink_count=$RAMDISK_SYMLINK_COUNT"
    echo "staged_ramdisk_regular_files=$(join_lines "$ANALYSIS_DIR/ramdisk-regular-files.txt")"
    echo "staged_snapuserd_link_target=$SNAPUSERD_LINK_TARGET"
    echo "staged_build_prop_key_count=$BUILD_PROP_KEY_COUNT"
    echo "staged_build_prop_keys=$(join_lines "$ANALYSIS_DIR/staged-build-prop-keys.txt")"
    echo "staged_build_prop_sha256=$STAGED_BUILD_PROP_SHA256"
    echo "staged_snapuserd_rc_sha256=$STAGED_SNAPUSERD_RC_SHA256"
    echo "staged_init_sha256=$STAGED_INIT_SHA256"
    echo "staged_snapuserd_sha256=$STAGED_SNAPUSERD_SHA256"
    echo "staged_snapuserd_ramdisk_sha256=$STAGED_SNAPUSERD_RAMDISK_SHA256"
    echo "staged_init_file_type=$(file -b "$INIT_PATH")"
    echo "staged_snapuserd_file_type=$(file -b "$SNAPUSERD_PATH")"
    echo "staged_snapuserd_ramdisk_file_type=$(file -b "$SNAPUSERD_RAMDISK_PATH")"
    echo "staged_init_references_build_prop=$(bool_from_grep 'system/etc/ramdisk/build.prop' "$ANALYSIS_DIR/init-strings.txt")"
    echo "staged_init_references_second_stage_resources=$(bool_from_grep 'second_stage_resources' "$ANALYSIS_DIR/init-strings.txt")"
    echo "staged_init_references_debug_ramdisk=$(bool_from_grep 'debug_ramdisk' "$ANALYSIS_DIR/init-strings.txt")"
    echo "staged_init_references_snapuserd=$(bool_from_grep 'snapuserd' "$ANALYSIS_DIR/init-strings.txt")"
    echo "live_capture=$LIVE_CAPTURE"
    echo "live_capture_reason=$LIVE_CAPTURE_REASON"
    echo "live_device_serial=$LIVE_DEVICE_SERIAL"
    echo "live_device_product=$LIVE_DEVICE_PRODUCT"
    echo "live_build_fingerprint=$LIVE_BUILD_FINGERPRINT"
    echo "live_bootimage_build_fingerprint=$LIVE_BOOTIMAGE_BUILD_FINGERPRINT"
    echo "live_bootimage_property_keys=$LIVE_BOOTIMAGE_PROPERTY_KEYS"
    echo "live_virtual_ab_keys=$LIVE_VIRTUAL_AB_KEYS"
    echo "live_has_/system/etc/init/snapuserd.rc=$LIVE_HAS_SNAPUSERD_RC"
    echo "live_has_/system/etc/ramdisk/build.prop=$LIVE_HAS_RAMDISK_BUILD_PROP"
    echo "live_has_/system/bin/snapuserd_ramdisk=$LIVE_HAS_SNAPUSERD_RAMDISK"
    echo "live_has_/debug_ramdisk=$LIVE_HAS_DEBUG_RAMDISK"
    echo "live_has_/second_stage_resources=$LIVE_HAS_SECOND_STAGE_RESOURCES"
    echo "live_/debug_ramdisk_empty=$LIVE_DEBUG_RAMDISK_EMPTY"
    echo "live_/second_stage_resources_empty=$LIVE_SECOND_STAGE_RESOURCES_EMPTY"
    echo "live_snapuserd_rc_matches_staged=$LIVE_SNAPUSERD_RC_MATCHES_STAGED"
} >"$SUMMARY_PATH"

cat "$SUMMARY_PATH"
