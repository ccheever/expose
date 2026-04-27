#!/bin/bash
# Expose OS - Pixel 10 Pro XL stock init_boot component analysis
# @ref LLP 0108#first-stage-init-and-ramdisk-helper-analysis — stock-image analysis distinguishes always-on build.prop breadcrumbs from state-dependent first-stage snapuserd paths

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: ./scripts/analyze-pixel-10-pro-xl-init-boot-stock-components.sh [staged-bundle-dir]

Default staged bundle:
  ~/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273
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

bool_from_grep() {
    local pattern="$1"
    local path="$2"
    if grep -F -q "$pattern" "$path"; then
        echo "yes"
    else
        echo "no"
    fi
}

system_img_has_path() {
    local path="$1"
    local output

    output="$(debugfs -R "stat $path" "$SYSTEM_IMG" 2>&1 || true)"
    if printf '%s\n' "$output" | grep -F -q 'File not found by ext2_lookup'; then
        return 1
    fi
    if printf '%s\n' "$output" | grep -F -q 'Inode:'; then
        return 0
    fi
    return 1
}

dump_from_system_img() {
    local source_path="$1"
    local dest_name="$2"

    (
        cd "$SYSTEM_BIN_DIR"
        debugfs -R "dump $source_path $dest_name" "$SYSTEM_IMG" >/dev/null 2>&1
    )
}

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
DEFAULT_BUNDLE_DIR="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273"

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
    usage
    exit 0
fi

BUNDLE_DIR="${1:-$DEFAULT_BUNDLE_DIR}"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/images"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
ANALYSIS_DIR="$OUTPUT_ROOT/pixel-init-boot-stock-component-analysis-$STAMP"
WORK_DIR="$ANALYSIS_DIR/work"
UNPACK_DIR="$WORK_DIR/unpack"
RAMDISK_DIR="$WORK_DIR/ramdisk-unpacked"
SYSTEM_BIN_DIR="$WORK_DIR/system-bin"
SUMMARY_PATH="$ANALYSIS_DIR/summary.txt"
INIT_BOOT_IMG="$BUNDLE_DIR/unpacked/image/init_boot.img"
SYSTEM_IMG="$BUNDLE_DIR/unpacked/image/system.img"

require_command unpack_bootimg
require_command lz4
require_command cpio
require_command debugfs
require_command sha256sum
require_command file
require_command strings
require_command find
require_command sed
require_command grep
require_command cmp

if [ ! -f "$INIT_BOOT_IMG" ]; then
    echo "ERROR: init_boot image not found: $INIT_BOOT_IMG" >&2
    exit 1
fi

if [ ! -f "$SYSTEM_IMG" ]; then
    echo "ERROR: system image not found: $SYSTEM_IMG" >&2
    exit 1
fi

mkdir -p "$ANALYSIS_DIR" "$UNPACK_DIR" "$RAMDISK_DIR" "$SYSTEM_BIN_DIR"

unpack_bootimg --boot_img "$INIT_BOOT_IMG" --out "$UNPACK_DIR" >/dev/null
lz4 -dc "$UNPACK_DIR/ramdisk" >"$WORK_DIR/ramdisk.cpio"
(cd "$RAMDISK_DIR" && cpio -idmu <"$WORK_DIR/ramdisk.cpio" >/dev/null 2>&1 || true)

if ! dump_from_system_img /bin/init init; then
    echo "ERROR: Failed to dump /bin/init from system image." >&2
    exit 1
fi

if ! dump_from_system_img /system/bin/snapuserd snapuserd; then
    echo "ERROR: Failed to dump /system/bin/snapuserd from system image." >&2
    exit 1
fi

find "$RAMDISK_DIR" -type f | sed "s#^$RAMDISK_DIR##" | sort >"$ANALYSIS_DIR/ramdisk-regular-files.txt"
find "$RAMDISK_DIR" -type l -exec ls -l {} + | sed "s# $RAMDISK_DIR/# /#g" >"$ANALYSIS_DIR/ramdisk-symlinks.txt"

file \
    "$RAMDISK_DIR/init" \
    "$SYSTEM_BIN_DIR/init" \
    "$RAMDISK_DIR/system/bin/snapuserd_ramdisk" \
    "$SYSTEM_BIN_DIR/snapuserd" >"$ANALYSIS_DIR/file-types.txt"

sha256sum \
    "$RAMDISK_DIR/init" \
    "$SYSTEM_BIN_DIR/init" \
    "$RAMDISK_DIR/system/bin/snapuserd_ramdisk" \
    "$SYSTEM_BIN_DIR/snapuserd" >"$ANALYSIS_DIR/checksums.txt"

wc -c \
    "$RAMDISK_DIR/init" \
    "$SYSTEM_BIN_DIR/init" \
    "$RAMDISK_DIR/system/bin/snapuserd_ramdisk" \
    "$SYSTEM_BIN_DIR/snapuserd" >"$ANALYSIS_DIR/binary-sizes.txt"

strings -a "$RAMDISK_DIR/init" |
    grep -nE 'first_stage_ramdisk|second_stage_resources|debug_ramdisk|system/etc/ramdisk/build.prop|snapuserd_ramdisk|/system/bin/snapuserd|force_debuggable' \
    >"$ANALYSIS_DIR/ramdisk-init-strings.txt" || true

strings -a "$SYSTEM_BIN_DIR/init" |
    grep -nE 'first_stage_ramdisk|second_stage_resources|debug_ramdisk|system/etc/ramdisk/build.prop|snapuserd_ramdisk|/system/bin/snapuserd|force_debuggable' \
    >"$ANALYSIS_DIR/system-init-strings.txt" || true

strings -a "$RAMDISK_DIR/system/bin/snapuserd_ramdisk" |
    grep -nE 'socket_handoff|second_stage_socket_handoff|snapuserd.ready|snapshot-merge|proxy|metadata/ota|property_service' \
    >"$ANALYSIS_DIR/ramdisk-snapuserd-strings.txt" || true

strings -a "$SYSTEM_BIN_DIR/snapuserd" |
    grep -nE 'socket_handoff|second_stage_socket_handoff|snapuserd.ready|snapshot-merge|proxy|metadata/ota|property_service' \
    >"$ANALYSIS_DIR/system-snapuserd-strings.txt" || true

RAMDISK_INIT_SHA256="$(sha256_file "$RAMDISK_DIR/init")"
SYSTEM_INIT_SHA256="$(sha256_file "$SYSTEM_BIN_DIR/init")"
RAMDISK_SNAPUSERD_SHA256="$(sha256_file "$RAMDISK_DIR/system/bin/snapuserd_ramdisk")"
SYSTEM_SNAPUSERD_SHA256="$(sha256_file "$SYSTEM_BIN_DIR/snapuserd")"

RAMDISK_INIT_FILE_TYPE="$(file -b "$RAMDISK_DIR/init")"
SYSTEM_INIT_FILE_TYPE="$(file -b "$SYSTEM_BIN_DIR/init")"
RAMDISK_SNAPUSERD_FILE_TYPE="$(file -b "$RAMDISK_DIR/system/bin/snapuserd_ramdisk")"
SYSTEM_SNAPUSERD_FILE_TYPE="$(file -b "$SYSTEM_BIN_DIR/snapuserd")"

RAMDISK_FILE_COUNT="$(wc -l <"$ANALYSIS_DIR/ramdisk-regular-files.txt" | tr -d ' ')"
RAMDISK_SYMLINK_COUNT="$(wc -l <"$ANALYSIS_DIR/ramdisk-symlinks.txt" | tr -d ' ')"

RAMDISK_INIT_MATCHES_SYSTEM_INIT="no"
if cmp -s "$RAMDISK_DIR/init" "$SYSTEM_BIN_DIR/init"; then
    RAMDISK_INIT_MATCHES_SYSTEM_INIT="yes"
fi

RAMDISK_SNAPUSERD_MATCHES_SYSTEM_SNAPUSERD="no"
if cmp -s "$RAMDISK_DIR/system/bin/snapuserd_ramdisk" "$SYSTEM_BIN_DIR/snapuserd"; then
    RAMDISK_SNAPUSERD_MATCHES_SYSTEM_SNAPUSERD="yes"
fi

TOOLBOX_APPLETS="$(sed -n 's#^.*/system/bin/\([^ ]*\) -> toolbox_ramdisk$#\1#p' "$ANALYSIS_DIR/ramdisk-symlinks.txt" | paste -sd, -)"
SNAPUSERD_LINK_TARGET="$(sed -n 's#^.*/system/bin/snapuserd -> ##p' "$ANALYSIS_DIR/ramdisk-symlinks.txt")"

SYSTEM_IMG_HAS_ETC_INIT_SNAPUSERD_RC="no"
SYSTEM_IMG_HAS_SYSTEM_ETC_RAMDISK_BUILD_PROP="no"
SYSTEM_IMG_HAS_ETC_RAMDISK_BUILD_PROP="no"
SYSTEM_IMG_HAS_SYSTEM_BIN_SNAPUSERD_RAMDISK="no"
SYSTEM_IMG_HAS_BIN_SNAPUSERD_RAMDISK="no"
SYSTEM_IMG_HAS_SYSTEM_BIN_TOOLBOX_RAMDISK="no"
SYSTEM_IMG_HAS_BIN_TOOLBOX_RAMDISK="no"

if system_img_has_path '/etc/init/snapuserd.rc'; then
    SYSTEM_IMG_HAS_ETC_INIT_SNAPUSERD_RC="yes"
fi
if system_img_has_path '/system/etc/ramdisk/build.prop'; then
    SYSTEM_IMG_HAS_SYSTEM_ETC_RAMDISK_BUILD_PROP="yes"
fi
if system_img_has_path '/etc/ramdisk/build.prop'; then
    SYSTEM_IMG_HAS_ETC_RAMDISK_BUILD_PROP="yes"
fi
if system_img_has_path '/system/bin/snapuserd_ramdisk'; then
    SYSTEM_IMG_HAS_SYSTEM_BIN_SNAPUSERD_RAMDISK="yes"
fi
if system_img_has_path '/bin/snapuserd_ramdisk'; then
    SYSTEM_IMG_HAS_BIN_SNAPUSERD_RAMDISK="yes"
fi
if system_img_has_path '/system/bin/toolbox_ramdisk'; then
    SYSTEM_IMG_HAS_SYSTEM_BIN_TOOLBOX_RAMDISK="yes"
fi
if system_img_has_path '/bin/toolbox_ramdisk'; then
    SYSTEM_IMG_HAS_BIN_TOOLBOX_RAMDISK="yes"
fi

{
    echo "timestamp_utc=$STAMP"
    echo "analysis_dir=$ANALYSIS_DIR"
    echo "bundle_dir=$BUNDLE_DIR"
    echo "init_boot_img=$INIT_BOOT_IMG"
    echo "system_img=$SYSTEM_IMG"
    echo "ramdisk_regular_file_count=$RAMDISK_FILE_COUNT"
    echo "ramdisk_symlink_count=$RAMDISK_SYMLINK_COUNT"
    echo "ramdisk_regular_files=$(paste -sd' ' "$ANALYSIS_DIR/ramdisk-regular-files.txt")"
    echo "ramdisk_toolbox_applets=$TOOLBOX_APPLETS"
    echo "ramdisk_snapuserd_link_target=$SNAPUSERD_LINK_TARGET"
    echo "ramdisk_init_sha256=$RAMDISK_INIT_SHA256"
    echo "system_init_sha256=$SYSTEM_INIT_SHA256"
    echo "ramdisk_snapuserd_sha256=$RAMDISK_SNAPUSERD_SHA256"
    echo "system_snapuserd_sha256=$SYSTEM_SNAPUSERD_SHA256"
    echo "ramdisk_init_file_type=$RAMDISK_INIT_FILE_TYPE"
    echo "system_init_file_type=$SYSTEM_INIT_FILE_TYPE"
    echo "ramdisk_snapuserd_file_type=$RAMDISK_SNAPUSERD_FILE_TYPE"
    echo "system_snapuserd_file_type=$SYSTEM_SNAPUSERD_FILE_TYPE"
    echo "ramdisk_init_matches_system_init=$RAMDISK_INIT_MATCHES_SYSTEM_INIT"
    echo "ramdisk_snapuserd_matches_system_snapuserd=$RAMDISK_SNAPUSERD_MATCHES_SYSTEM_SNAPUSERD"
    echo "ramdisk_init_references_snapuserd_ramdisk=$(bool_from_grep '/system/bin/snapuserd_ramdisk' "$ANALYSIS_DIR/ramdisk-init-strings.txt")"
    echo "ramdisk_init_references_system_snapuserd=$(bool_from_grep '/system/bin/snapuserd' "$ANALYSIS_DIR/ramdisk-init-strings.txt")"
    echo "ramdisk_init_references_build_prop=$(bool_from_grep '/system/etc/ramdisk/build.prop' "$ANALYSIS_DIR/ramdisk-init-strings.txt")"
    echo "ramdisk_init_references_debug_ramdisk=$(bool_from_grep '/debug_ramdisk' "$ANALYSIS_DIR/ramdisk-init-strings.txt")"
    echo "ramdisk_init_references_second_stage_resources=$(bool_from_grep '/second_stage_resources' "$ANALYSIS_DIR/ramdisk-init-strings.txt")"
    echo "ramdisk_init_references_toolbox_ramdisk=$(bool_from_grep 'toolbox_ramdisk' "$ANALYSIS_DIR/ramdisk-init-strings.txt")"
    echo "system_init_references_snapuserd_ramdisk=$(bool_from_grep '/system/bin/snapuserd_ramdisk' "$ANALYSIS_DIR/system-init-strings.txt")"
    echo "system_init_references_build_prop=$(bool_from_grep '/system/etc/ramdisk/build.prop' "$ANALYSIS_DIR/system-init-strings.txt")"
    echo "system_init_references_debug_ramdisk=$(bool_from_grep '/debug_ramdisk' "$ANALYSIS_DIR/system-init-strings.txt")"
    echo "system_init_references_second_stage_resources=$(bool_from_grep '/second_stage_resources' "$ANALYSIS_DIR/system-init-strings.txt")"
    echo "system_img_has_/etc/init/snapuserd.rc=$SYSTEM_IMG_HAS_ETC_INIT_SNAPUSERD_RC"
    echo "system_img_has_/system/etc/ramdisk/build.prop=$SYSTEM_IMG_HAS_SYSTEM_ETC_RAMDISK_BUILD_PROP"
    echo "system_img_has_/etc/ramdisk/build.prop=$SYSTEM_IMG_HAS_ETC_RAMDISK_BUILD_PROP"
    echo "system_img_has_/system/bin/snapuserd_ramdisk=$SYSTEM_IMG_HAS_SYSTEM_BIN_SNAPUSERD_RAMDISK"
    echo "system_img_has_/bin/snapuserd_ramdisk=$SYSTEM_IMG_HAS_BIN_SNAPUSERD_RAMDISK"
    echo "system_img_has_/system/bin/toolbox_ramdisk=$SYSTEM_IMG_HAS_SYSTEM_BIN_TOOLBOX_RAMDISK"
    echo "system_img_has_/bin/toolbox_ramdisk=$SYSTEM_IMG_HAS_BIN_TOOLBOX_RAMDISK"
} >"$SUMMARY_PATH"

cat "$SUMMARY_PATH"
