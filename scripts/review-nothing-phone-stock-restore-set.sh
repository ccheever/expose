#!/bin/bash
# Expose OS - Nothing Phone (4a) Pro stock restore-set review
# @ref LLP 0106#restore-asset-model — the restore unit is the coherent AVB boot chain for one slot, not an isolated partition image
# @ref LLP 0109#phase-4-persistence-gate — reserve-device persistence must stop early when only an adjacent stock set is staged
# @ref LLP 0111#13-the-write-gate-now-has-a-reviewable-manifest-surface — restore-set review should be a concrete host artifact, not operator memory

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: ./scripts/review-nothing-phone-stock-restore-set.sh [--archive-root /path/to/unpacked-bundle] [--source-archive-dir /path/to/source-archives]

Default staged bundle:
  ~/expose-build/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635

Default source-archive directory:
  ~/expose-build/firmware/nothing-4a-pro/source-archives

Optional live-device comparison:
  Set ANDROID_SERIAL to compare the staged restore set against a live
  FroggerPro over read-only adb. If multiple adb devices are connected and
  ANDROID_SERIAL is unset, the live comparison is skipped.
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

join_lines() {
    local file="$1"
    if [ ! -s "$file" ]; then
        printf '\n'
        return
    fi

    paste -sd'|' "$file"
    printf '\n'
}

append_gap() {
    local gap="$1"
    GAPS+=("$gap")
    printf '%s\n' "$gap" >>"$GAPS_FILE"
}

fingerprint_incremental() {
    sed -n 's#.*/\([^/:][^:]*\):.*#\1#p'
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

record_component_inventory() {
    local label="$1"
    local path="$2"
    local present="no"
    local bytes=""
    local sha256=""

    if [ -f "$path" ]; then
        present="yes"
        bytes="$(wc -c <"$path" | tr -d ' ')"
        sha256="$(sha256sum "$path" | awk '{ print $1 }')"
    fi

    printf '%s\tpresent=%s\tbytes=%s\tsha256=%s\tpath=%s\n' "$label" "$present" "$bytes" "$sha256" "$path" >>"$COMPONENT_INVENTORY_FILE"
}

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
ARCHIVE_ROOT_DEFAULT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635"
SOURCE_ARCHIVE_DIR_DEFAULT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/source-archives"
AVBTOOL_PY="${AVBTOOL_PY:-$EXPOSE_BUILD_ROOT/tools/avbtool.py}"
ADB_SERIAL="${ANDROID_SERIAL:-}"
EXPECTED_PRODUCT="${EXPECTED_PRODUCT:-FroggerPro}"

ARCHIVE_ROOT="$ARCHIVE_ROOT_DEFAULT"
SOURCE_ARCHIVE_DIR="$SOURCE_ARCHIVE_DIR_DEFAULT"

while [ "$#" -gt 0 ]; do
    case "$1" in
        --archive-root)
            if [ "$#" -lt 2 ]; then
                echo "ERROR: --archive-root requires a path" >&2
                exit 1
            fi
            ARCHIVE_ROOT="$2"
            shift 2
            ;;
        --source-archive-dir)
            if [ "$#" -lt 2 ]; then
                echo "ERROR: --source-archive-dir requires a path" >&2
                exit 1
            fi
            SOURCE_ARCHIVE_DIR="$2"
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

IMAGE_BOOT_DIR="$ARCHIVE_ROOT/image-boot"
UNPACKED_DIR="$ARCHIVE_ROOT/unpacked"
STAGED_INIT_BOOT_IMAGE="$IMAGE_BOOT_DIR/init_boot.img"
STAGED_BUILD_PROP="$UNPACKED_DIR/_peek_init/system/etc/ramdisk/build.prop"
if [ ! -f "$STAGED_BUILD_PROP" ]; then
    STAGED_BUILD_PROP="$UNPACKED_DIR/_peek/system/etc/ramdisk/build.prop"
fi

OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/restore-set-review"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUTPUT_DIR="$OUTPUT_ROOT/$STAMP"
SUMMARY_FILE="$OUTPUT_DIR/summary.txt"
GAPS_FILE="$OUTPUT_DIR/gaps.txt"
AVAILABLE_SOURCE_ARCHIVES_FILE="$OUTPUT_DIR/available-source-archives.txt"
AVAILABLE_ARCHIVE_DIRS_FILE="$OUTPUT_DIR/available-archive-dirs.txt"
MATCHING_LIVE_SOURCE_ARCHIVES_FILE="$OUTPUT_DIR/matching-live-source-archives.txt"
MATCHING_LIVE_ARCHIVE_DIRS_FILE="$OUTPUT_DIR/matching-live-archive-dirs.txt"
COMPONENT_INVENTORY_FILE="$OUTPUT_DIR/component-inventory.txt"
LIVE_GETPROP_FILE="$OUTPUT_DIR/live-getprop.txt"
STAGED_INIT_BOOT_AVB_FILE="$OUTPUT_DIR/staged-init-boot-avb.txt"
STAGED_VBMETA_AVB_FILE="$OUTPUT_DIR/staged-vbmeta-avb.txt"
STAGED_VBMETA_SYSTEM_AVB_FILE="$OUTPUT_DIR/staged-vbmeta-system-avb.txt"
STAGED_VBMETA_VENDOR_AVB_FILE="$OUTPUT_DIR/staged-vbmeta-vendor-avb.txt"

mkdir -p "$OUTPUT_DIR"
: >"$GAPS_FILE"
: >"$COMPONENT_INVENTORY_FILE"

GAPS=()

ensure_avbtool

HOST_AVBTOOL_READY="no"
if [ "${#AVBTOOL[@]}" -gt 0 ]; then
    HOST_AVBTOOL_READY="yes"
else
    append_gap "avbtool is unavailable; stage avbtool.py under ~/expose-build/tools or install avbtool on PATH"
fi

if [ ! -d "$SOURCE_ARCHIVE_DIR" ]; then
    append_gap "source archive directory missing: $SOURCE_ARCHIVE_DIR"
else
    find "$SOURCE_ARCHIVE_DIR" -maxdepth 1 -mindepth 1 -type f | sort >"$AVAILABLE_SOURCE_ARCHIVES_FILE"
fi

ARCHIVE_PARENT_DIR="$(dirname "$ARCHIVE_ROOT")"
if [ ! -d "$ARCHIVE_PARENT_DIR" ]; then
    append_gap "archive parent directory missing: $ARCHIVE_PARENT_DIR"
else
    find "$ARCHIVE_PARENT_DIR" -maxdepth 1 -mindepth 1 -type d | sort >"$AVAILABLE_ARCHIVE_DIRS_FILE"
fi

STAGED_ARCHIVE_PRESENT="no"
if [ -d "$ARCHIVE_ROOT" ]; then
    STAGED_ARCHIVE_PRESENT="yes"
else
    append_gap "staged archive root missing: $ARCHIVE_ROOT"
fi

STAGED_ARCHIVE_LABEL="$(basename "$ARCHIVE_ROOT")"
STAGED_ARCHIVE_INCREMENTAL="$(printf '%s\n' "$STAGED_ARCHIVE_LABEL" | sed -n 's/^.*-\([0-9][0-9]*\)-\([0-9][0-9]*\)$/\1\2/p')"
if [ -z "$STAGED_ARCHIVE_INCREMENTAL" ]; then
    STAGED_ARCHIVE_INCREMENTAL="unknown"
fi

BOOT_CHAIN_FILES="boot.img init_boot.img vendor_boot.img dtbo.img vbmeta.img vbmeta_system.img vbmeta_vendor.img"
STAGED_BOOT_CHAIN_COMPLETE="yes"
for image_name in $BOOT_CHAIN_FILES; do
    image_path="$IMAGE_BOOT_DIR/$image_name"
    record_component_inventory "$image_name" "$image_path"
    if [ ! -f "$image_path" ]; then
        STAGED_BOOT_CHAIN_COMPLETE="no"
        append_gap "staged boot-chain image missing: $image_path"
    fi
done

STAGED_INIT_BOOT_FOOTER_FINGERPRINT=""
STAGED_INIT_BOOT_PARTITION_SIZE=""
STAGED_INIT_BOOT_ORIGINAL_SIZE=""
if [ -f "$STAGED_INIT_BOOT_IMAGE" ] && [ "$HOST_AVBTOOL_READY" = "yes" ]; then
    if "${AVBTOOL[@]}" info_image --image "$STAGED_INIT_BOOT_IMAGE" >"$STAGED_INIT_BOOT_AVB_FILE" 2>"$OUTPUT_DIR/staged-init-boot-avb.stderr"; then
        STAGED_INIT_BOOT_FOOTER_FINGERPRINT="$(parse_avb_prop "com.android.build.init_boot.fingerprint" "$STAGED_INIT_BOOT_AVB_FILE")"
        STAGED_INIT_BOOT_PARTITION_SIZE="$(parse_avb_value "Image size" "$STAGED_INIT_BOOT_AVB_FILE" | awk '{ print $1 }')"
        STAGED_INIT_BOOT_ORIGINAL_SIZE="$(parse_avb_value "Original image size" "$STAGED_INIT_BOOT_AVB_FILE" | awk '{ print $1 }')"
    else
        append_gap "could not parse staged init_boot AVB footer: $STAGED_INIT_BOOT_IMAGE"
    fi
fi

for vbmeta_name in vbmeta.img vbmeta_system.img vbmeta_vendor.img; do
    vbmeta_path="$IMAGE_BOOT_DIR/$vbmeta_name"
    vbmeta_output=""
    case "$vbmeta_name" in
        vbmeta.img)
            vbmeta_output="$STAGED_VBMETA_AVB_FILE"
            ;;
        vbmeta_system.img)
            vbmeta_output="$STAGED_VBMETA_SYSTEM_AVB_FILE"
            ;;
        vbmeta_vendor.img)
            vbmeta_output="$STAGED_VBMETA_VENDOR_AVB_FILE"
            ;;
    esac

    if [ -f "$vbmeta_path" ] && [ "$HOST_AVBTOOL_READY" = "yes" ]; then
        "${AVBTOOL[@]}" info_image --image "$vbmeta_path" >"$vbmeta_output" 2>"$OUTPUT_DIR/${vbmeta_name}.stderr" || true
    fi
done

STAGED_RAMDISK_BUILD_PROP_PRESENT="no"
STAGED_RAMDISK_FINGERPRINT=""
STAGED_RAMDISK_INCREMENTAL=""
if [ -f "$STAGED_BUILD_PROP" ]; then
    STAGED_RAMDISK_BUILD_PROP_PRESENT="yes"
    STAGED_RAMDISK_FINGERPRINT="$(sed -n 's/^ro\.bootimage\.build\.fingerprint=//p' "$STAGED_BUILD_PROP" | head -1)"
    STAGED_RAMDISK_INCREMENTAL="$(sed -n 's/^ro\.bootimage\.build\.version\.incremental=//p' "$STAGED_BUILD_PROP" | head -1)"
else
    append_gap "staged init_boot build.prop preview missing: $STAGED_BUILD_PROP"
fi

LIVE_CAPTURE="no"
LIVE_CAPTURE_REASON="adb-unavailable"
LIVE_SERIAL=""
LIVE_PRODUCT=""
LIVE_BUILD_FINGERPRINT=""
LIVE_BUILD_INCREMENTAL=""
LIVE_BOOTIMAGE_FINGERPRINT=""
LIVE_BOOTIMAGE_INCREMENTAL=""
LIVE_SLOT_SUFFIX=""
LIVE_STAGED_INIT_BOOT_MATCH="unknown"
LIVE_STAGED_ARCHIVE_INCREMENTAL_MATCH="unknown"
LIVE_EXACT_SOURCE_ARCHIVE_PRESENT="unknown"
LIVE_EXACT_ARCHIVE_DIR_PRESENT="unknown"

if command -v adb >/dev/null 2>&1; then
    LIVE_CAPTURE_REASON="device-unreachable"
    if [ -z "$ADB_SERIAL" ] && [ "$(adb_device_count)" -gt 1 ]; then
        LIVE_CAPTURE_REASON="multiple-adb-devices-set-ANDROID_SERIAL"
        append_gap "multiple adb devices detected; set ANDROID_SERIAL to the intended target"
    else
        if adb_cmd get-state >/dev/null 2>&1; then
            LIVE_CAPTURE="yes"
            LIVE_CAPTURE_REASON="captured"
            LIVE_SERIAL="$(adb_cmd get-serialno 2>/dev/null | trim_cr)"
            LIVE_PRODUCT="$(adb_shell_trimmed 'getprop ro.product.device')"
            LIVE_BUILD_FINGERPRINT="$(adb_shell_trimmed 'getprop ro.build.fingerprint')"
            LIVE_BOOTIMAGE_FINGERPRINT="$(adb_shell_trimmed 'getprop ro.bootimage.build.fingerprint')"
            LIVE_SLOT_SUFFIX="$(adb_shell_trimmed 'getprop ro.boot.slot_suffix')"
            LIVE_BUILD_INCREMENTAL="$(printf '%s\n' "$LIVE_BUILD_FINGERPRINT" | fingerprint_incremental)"
            LIVE_BOOTIMAGE_INCREMENTAL="$(printf '%s\n' "$LIVE_BOOTIMAGE_FINGERPRINT" | fingerprint_incremental)"
            adb_cmd shell getprop 2>/dev/null | trim_cr >"$LIVE_GETPROP_FILE"

            if [ "$LIVE_PRODUCT" != "$EXPECTED_PRODUCT" ]; then
                append_gap "connected adb product is '$LIVE_PRODUCT'; expected '$EXPECTED_PRODUCT'"
            fi

            if [ -n "$STAGED_INIT_BOOT_FOOTER_FINGERPRINT" ] && [ -n "$LIVE_BOOTIMAGE_FINGERPRINT" ]; then
                if [ "$STAGED_INIT_BOOT_FOOTER_FINGERPRINT" = "$LIVE_BOOTIMAGE_FINGERPRINT" ]; then
                    LIVE_STAGED_INIT_BOOT_MATCH="yes"
                else
                    LIVE_STAGED_INIT_BOOT_MATCH="no"
                    append_gap "staged init_boot footer fingerprint does not match live bootimage fingerprint"
                fi
            fi

            if [ -n "$STAGED_RAMDISK_INCREMENTAL" ] && [ -n "$LIVE_BOOTIMAGE_INCREMENTAL" ]; then
                if [ "$STAGED_RAMDISK_INCREMENTAL" = "$LIVE_BOOTIMAGE_INCREMENTAL" ]; then
                    LIVE_STAGED_ARCHIVE_INCREMENTAL_MATCH="yes"
                else
                    LIVE_STAGED_ARCHIVE_INCREMENTAL_MATCH="no"
                fi
            fi

            if [ -n "$LIVE_BUILD_INCREMENTAL" ] && [ -f "$AVAILABLE_SOURCE_ARCHIVES_FILE" ]; then
                grep -F "$LIVE_BUILD_INCREMENTAL" "$AVAILABLE_SOURCE_ARCHIVES_FILE" >"$MATCHING_LIVE_SOURCE_ARCHIVES_FILE" || true
                if [ -s "$MATCHING_LIVE_SOURCE_ARCHIVES_FILE" ]; then
                    LIVE_EXACT_SOURCE_ARCHIVE_PRESENT="yes"
                else
                    LIVE_EXACT_SOURCE_ARCHIVE_PRESENT="no"
                    append_gap "no staged source archive matches the live build incremental $LIVE_BUILD_INCREMENTAL"
                fi
            fi

            if [ -n "$LIVE_BUILD_INCREMENTAL" ] && [ -f "$AVAILABLE_ARCHIVE_DIRS_FILE" ]; then
                grep -F "$LIVE_BUILD_INCREMENTAL" "$AVAILABLE_ARCHIVE_DIRS_FILE" >"$MATCHING_LIVE_ARCHIVE_DIRS_FILE" || true
                if [ -s "$MATCHING_LIVE_ARCHIVE_DIRS_FILE" ]; then
                    LIVE_EXACT_ARCHIVE_DIR_PRESENT="yes"
                else
                    LIVE_EXACT_ARCHIVE_DIR_PRESENT="no"
                    append_gap "no unpacked staged archive directory matches the live build incremental $LIVE_BUILD_INCREMENTAL"
                fi
            fi
        else
            append_gap "target device is not reachable over adb for restore-set review"
        fi
    fi
else
    append_gap "adb is unavailable; live restore-set comparison could not run"
fi

STATUS="host-incomplete"
if [ "$STAGED_BOOT_CHAIN_COMPLETE" = "yes" ]; then
    STATUS="adjacent-staged-set-only"
fi

if [ "$LIVE_CAPTURE" = "yes" ]; then
    STATUS="adjacent-staged-set-only"
    if [ "$STAGED_BOOT_CHAIN_COMPLETE" = "no" ]; then
        STATUS="staged-set-incomplete"
    elif [ "$LIVE_STAGED_INIT_BOOT_MATCH" = "yes" ] && [ "$LIVE_EXACT_SOURCE_ARCHIVE_PRESENT" = "yes" ] && [ "$LIVE_EXACT_ARCHIVE_DIR_PRESENT" = "yes" ]; then
        STATUS="exact-staged-set-ready-for-review"
    fi
fi

{
    echo "timestamp_utc=$STAMP"
    echo "status=$STATUS"
    echo "output_dir=$OUTPUT_DIR"
    echo "archive_root=$ARCHIVE_ROOT"
    echo "staged_archive_present=$STAGED_ARCHIVE_PRESENT"
    echo "staged_archive_label=$STAGED_ARCHIVE_LABEL"
    echo "staged_archive_incremental=$STAGED_ARCHIVE_INCREMENTAL"
    echo "source_archive_dir=$SOURCE_ARCHIVE_DIR"
    echo "component_inventory=$COMPONENT_INVENTORY_FILE"
    echo "staged_boot_chain_complete=$STAGED_BOOT_CHAIN_COMPLETE"
    echo "staged_init_boot_image=$STAGED_INIT_BOOT_IMAGE"
    echo "staged_init_boot_footer_fingerprint=$STAGED_INIT_BOOT_FOOTER_FINGERPRINT"
    echo "staged_init_boot_partition_size=$STAGED_INIT_BOOT_PARTITION_SIZE"
    echo "staged_init_boot_original_image_size=$STAGED_INIT_BOOT_ORIGINAL_SIZE"
    echo "staged_ramdisk_build_prop_present=$STAGED_RAMDISK_BUILD_PROP_PRESENT"
    echo "staged_ramdisk_build_prop_path=$STAGED_BUILD_PROP"
    echo "staged_ramdisk_build_prop_fingerprint=$STAGED_RAMDISK_FINGERPRINT"
    echo "staged_ramdisk_build_prop_incremental=$STAGED_RAMDISK_INCREMENTAL"
    echo "avbtool_source=$AVBTOOL_SOURCE"
    echo "live_capture=$LIVE_CAPTURE"
    echo "live_capture_reason=$LIVE_CAPTURE_REASON"
    echo "live_serial=$LIVE_SERIAL"
    echo "live_product=$LIVE_PRODUCT"
    echo "live_slot_suffix=$LIVE_SLOT_SUFFIX"
    echo "live_build_fingerprint=$LIVE_BUILD_FINGERPRINT"
    echo "live_build_incremental=$LIVE_BUILD_INCREMENTAL"
    echo "live_bootimage_fingerprint=$LIVE_BOOTIMAGE_FINGERPRINT"
    echo "live_bootimage_incremental=$LIVE_BOOTIMAGE_INCREMENTAL"
    echo "live_staged_init_boot_footer_matches_bootimage=$LIVE_STAGED_INIT_BOOT_MATCH"
    echo "live_staged_archive_incremental_matches_bootimage=$LIVE_STAGED_ARCHIVE_INCREMENTAL_MATCH"
    echo "live_exact_source_archive_present=$LIVE_EXACT_SOURCE_ARCHIVE_PRESENT"
    echo "live_exact_archive_dir_present=$LIVE_EXACT_ARCHIVE_DIR_PRESENT"
    echo "available_source_archives_file=$AVAILABLE_SOURCE_ARCHIVES_FILE"
    echo "available_archive_dirs_file=$AVAILABLE_ARCHIVE_DIRS_FILE"
    echo "matching_live_source_archives_file=$MATCHING_LIVE_SOURCE_ARCHIVES_FILE"
    echo "matching_live_archive_dirs_file=$MATCHING_LIVE_ARCHIVE_DIRS_FILE"
    echo "gaps_file=$GAPS_FILE"
    echo "gap_count=${#GAPS[@]}"
    echo "gaps=$(join_lines "$GAPS_FILE")"
} >"$SUMMARY_FILE"

cat "$SUMMARY_FILE"

if [ -s "$GAPS_FILE" ]; then
    echo
    echo "Restore-set gaps:"
    sed -n '1,200p' "$GAPS_FILE"
fi
