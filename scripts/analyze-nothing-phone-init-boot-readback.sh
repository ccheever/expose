#!/bin/bash
# Expose OS - Nothing Phone (4a) Pro offline init_boot readback analysis
# @ref LLP 0099#init_boot-flash-failure-mode — the pink-unit init_boot readback should be compared offline against stock and the historical local probe image before planning any repair write
# @ref LLP 0106#phase-3-minimal-first-write-set — recovery planning should identify the exact destructive init_boot delta from captured evidence, not from memory

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: ./scripts/analyze-nothing-phone-init-boot-readback.sh [--pink /path/to/init_boot_a.img] [--stock /path/to/stock-init_boot.img] [--probe /path/to/local-probe.img]

Defaults:
  pink  -> ./roms-etc/NothingPhoneUnbrickFiles/ReadBackFiles-pink-20260413/ReadBack_COM3_0x43cb8c00_init_boot_a_init_boot.img
  stock -> ~/expose-build/images/init_boot-stock-FroggerPro_B4.1-260323-1635.img
  probe -> ~/expose-build/images/init_boot-expose-probe.img

This analysis is fully offline and read-only. It unpacks the three init_boot
images, compares headers, ramdisk contents, key file hashes, AVB-footer shape,
and whether the pink readback matches the historical local probe image.
EOF
}

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

require_file() {
    if [ ! -f "$1" ]; then
        echo "ERROR: Required file not found: $1" >&2
        exit 1
    fi
}

sha256_file() {
    sha256sum "$1" | awk '{print $1}'
}

file_size_bytes() {
    wc -c <"$1" | tr -d ' '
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

parse_info_value() {
    local key="$1"
    local file="$2"

    awk -F': ' -v key="$key" '$1 == key { print $2; exit }' "$file"
}

file_sha_or_missing() {
    local path="$1"
    if [ -e "$path" ]; then
        sha256_file "$path"
    else
        echo "missing"
    fi
}

find_unpack_bootimg() {
    if command -v unpack_bootimg >/dev/null 2>&1; then
        UNPACK_BOOTIMG=(unpack_bootimg)
        UNPACK_BOOTIMG_SOURCE="command:unpack_bootimg"
        return
    fi

    local candidate="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}/mkbootimg/unpack_bootimg.py"
    if [ -f "$candidate" ]; then
        UNPACK_BOOTIMG=(python3 "$candidate")
        UNPACK_BOOTIMG_SOURCE="$candidate"
        return
    fi

    echo "ERROR: unpack_bootimg not found in PATH and no fallback unpack_bootimg.py found under \$EXPOSE_BUILD_ROOT/mkbootimg" >&2
    exit 1
}

unpack_image() {
    local image="$1"
    local out_dir="$2"
    local info_file="$3"

    mkdir -p "$out_dir"
    "${UNPACK_BOOTIMG[@]}" --boot_img "$image" --out "$out_dir" >"$info_file"
}

list_archive_entries() {
    local ramdisk_lz4="$1"
    local out_file="$2"

    lz4 -dc "$ramdisk_lz4" | cpio -it 2>/dev/null | sort -u >"$out_file"
}

extract_ramdisk() {
    local ramdisk_lz4="$1"
    local out_dir="$2"
    local stderr_file="$3"

    mkdir -p "$out_dir"
    (
        cd "$out_dir"
        set +e
        lz4 -dc "$ramdisk_lz4" | cpio -idmu --quiet >/dev/null 2>"$stderr_file"
        cpio_rc=$?
        set -e
        if [ "$cpio_rc" -ne 0 ] && [ "$cpio_rc" -ne 2 ]; then
            echo "ERROR: failed to extract ramdisk $ramdisk_lz4 (cpio exit $cpio_rc)" >&2
            exit "$cpio_rc"
        fi
    )
}

path_membership() {
    local path="$1"
    local listing="$2"

    if grep -Fx -q "$path" "$listing"; then
        echo "yes"
    else
        echo "no"
    fi
}

line_or_blank() {
    local pattern="$1"
    local file="$2"
    grep -F -m1 "$pattern" "$file" || true
}

footer_present() {
    local image="$1"
    python3 - "$image" <<'PY'
from pathlib import Path
import sys

data = Path(sys.argv[1]).read_bytes()
tail = data[-64:] if len(data) >= 64 else b""
print("yes" if tail[:4] == b"AVBf" else "no")
PY
}

footer_tail_hex() {
    local image="$1"
    python3 - "$image" <<'PY'
from pathlib import Path
import sys

data = Path(sys.argv[1]).read_bytes()
tail = data[-64:] if len(data) >= 64 else b""
print(tail.hex())
PY
}

require_command python3
require_command lz4
require_command cpio
require_command sha256sum
require_command awk
require_command cmp
require_command find
require_command grep
require_command paste
require_command sed
require_command sort
require_command comm

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"

PINK_IMAGE_DEFAULT="$REPO_ROOT/roms-etc/NothingPhoneUnbrickFiles/ReadBackFiles-pink-20260413/ReadBack_COM3_0x43cb8c00_init_boot_a_init_boot.img"
STOCK_IMAGE_DEFAULT="$EXPOSE_BUILD_ROOT/images/init_boot-stock-FroggerPro_B4.1-260323-1635.img"
PROBE_IMAGE_DEFAULT="$EXPOSE_BUILD_ROOT/images/init_boot-expose-probe.img"

PINK_IMAGE="$PINK_IMAGE_DEFAULT"
STOCK_IMAGE="$STOCK_IMAGE_DEFAULT"
PROBE_IMAGE="$PROBE_IMAGE_DEFAULT"

while [ "$#" -gt 0 ]; do
    case "$1" in
        --pink)
            PINK_IMAGE="$2"
            shift 2
            ;;
        --stock)
            STOCK_IMAGE="$2"
            shift 2
            ;;
        --probe)
            PROBE_IMAGE="$2"
            shift 2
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

require_file "$PINK_IMAGE"
require_file "$STOCK_IMAGE"
require_file "$PROBE_IMAGE"
find_unpack_bootimg

OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/init-boot-readback-analysis"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUTPUT_DIR="$OUTPUT_ROOT/$STAMP"
WORK_DIR="$OUTPUT_DIR/work"
SUMMARY_FILE="$OUTPUT_DIR/summary.txt"

mkdir -p "$OUTPUT_DIR" "$WORK_DIR"

STOCK_UNPACK_DIR="$WORK_DIR/stock-unpack"
PINK_UNPACK_DIR="$WORK_DIR/pink-unpack"
PROBE_UNPACK_DIR="$WORK_DIR/probe-unpack"

STOCK_INFO_FILE="$OUTPUT_DIR/stock-unpack-info.txt"
PINK_INFO_FILE="$OUTPUT_DIR/pink-unpack-info.txt"
PROBE_INFO_FILE="$OUTPUT_DIR/probe-unpack-info.txt"

unpack_image "$STOCK_IMAGE" "$STOCK_UNPACK_DIR" "$STOCK_INFO_FILE"
unpack_image "$PINK_IMAGE" "$PINK_UNPACK_DIR" "$PINK_INFO_FILE"
unpack_image "$PROBE_IMAGE" "$PROBE_UNPACK_DIR" "$PROBE_INFO_FILE"

STOCK_RAMDISK="$STOCK_UNPACK_DIR/ramdisk"
PINK_RAMDISK="$PINK_UNPACK_DIR/ramdisk"
PROBE_RAMDISK="$PROBE_UNPACK_DIR/ramdisk"

for ramdisk in "$STOCK_RAMDISK" "$PINK_RAMDISK" "$PROBE_RAMDISK"; do
    require_file "$ramdisk"
done

STOCK_LISTING="$OUTPUT_DIR/stock-archive-listing.txt"
PINK_LISTING="$OUTPUT_DIR/pink-archive-listing.txt"
PROBE_LISTING="$OUTPUT_DIR/probe-archive-listing.txt"

list_archive_entries "$STOCK_RAMDISK" "$STOCK_LISTING"
list_archive_entries "$PINK_RAMDISK" "$PINK_LISTING"
list_archive_entries "$PROBE_RAMDISK" "$PROBE_LISTING"

STOCK_ROOT="$WORK_DIR/stock-ramdisk"
PINK_ROOT="$WORK_DIR/pink-ramdisk"
PROBE_ROOT="$WORK_DIR/probe-ramdisk"

extract_ramdisk "$STOCK_RAMDISK" "$STOCK_ROOT" "$OUTPUT_DIR/stock-cpio-stderr.txt"
extract_ramdisk "$PINK_RAMDISK" "$PINK_ROOT" "$OUTPUT_DIR/pink-cpio-stderr.txt"
extract_ramdisk "$PROBE_RAMDISK" "$PROBE_ROOT" "$OUTPUT_DIR/probe-cpio-stderr.txt"

find "$STOCK_ROOT" -type f | sed "s#^$STOCK_ROOT##" | sort >"$OUTPUT_DIR/stock-regular-files.txt"
find "$PINK_ROOT" -type f | sed "s#^$PINK_ROOT##" | sort >"$OUTPUT_DIR/pink-regular-files.txt"
find "$PROBE_ROOT" -type f | sed "s#^$PROBE_ROOT##" | sort >"$OUTPUT_DIR/probe-regular-files.txt"

comm -13 "$STOCK_LISTING" "$PINK_LISTING" >"$OUTPUT_DIR/pink-added-vs-stock.txt"
comm -23 "$STOCK_LISTING" "$PINK_LISTING" >"$OUTPUT_DIR/pink-removed-vs-stock.txt"
comm -13 "$STOCK_LISTING" "$PROBE_LISTING" >"$OUTPUT_DIR/probe-added-vs-stock.txt"
comm -23 "$STOCK_LISTING" "$PROBE_LISTING" >"$OUTPUT_DIR/probe-removed-vs-stock.txt"
diff -ru "$STOCK_ROOT" "$PINK_ROOT" >"$OUTPUT_DIR/pink-vs-stock.diff" || true
diff -ru "$PINK_ROOT" "$PROBE_ROOT" >"$OUTPUT_DIR/pink-vs-probe.diff" || true

STOCK_INIT="$STOCK_ROOT/init"
PINK_INIT="$PINK_ROOT/init"
PROBE_INIT="$PROBE_ROOT/init"
PINK_STOCK_INIT_BACKUP="$PINK_ROOT/init.expose-stock"
PROBE_STOCK_INIT_BACKUP="$PROBE_ROOT/init.expose-stock"
STOCK_BUILD_PROP="$STOCK_ROOT/system/etc/ramdisk/build.prop"
PINK_BUILD_PROP="$PINK_ROOT/system/etc/ramdisk/build.prop"
PROBE_BUILD_PROP="$PROBE_ROOT/system/etc/ramdisk/build.prop"
STOCK_SNAPUSERD_RC="$STOCK_ROOT/system/etc/init/snapuserd.rc"
PINK_SNAPUSERD_RC="$PINK_ROOT/system/etc/init/snapuserd.rc"
PROBE_SNAPUSERD_RC="$PROBE_ROOT/system/etc/init/snapuserd.rc"
STOCK_SNAPUSERD_RAMDISK="$STOCK_ROOT/system/bin/snapuserd_ramdisk"
PINK_SNAPUSERD_RAMDISK="$PINK_ROOT/system/bin/snapuserd_ramdisk"
PROBE_SNAPUSERD_RAMDISK="$PROBE_ROOT/system/bin/snapuserd_ramdisk"
PINK_BUSYBOX="$PINK_ROOT/bin/busybox"
PROBE_BUSYBOX="$PROBE_ROOT/bin/busybox"

PINK_MATCHES_PROBE_PREFIX="$(
    python3 - "$PINK_IMAGE" "$PROBE_IMAGE" <<'PY'
from pathlib import Path
import sys

pink = Path(sys.argv[1]).read_bytes()
probe = Path(sys.argv[2]).read_bytes()
print("yes" if pink[:len(probe)] == probe else "no")
PY
)"

PINK_TAIL_NONZERO_AFTER_PROBE="$(
    python3 - "$PINK_IMAGE" "$PROBE_IMAGE" <<'PY'
from pathlib import Path
import sys

pink = Path(sys.argv[1]).read_bytes()
probe = Path(sys.argv[2]).read_bytes()
tail = pink[len(probe):]
print(sum(1 for byte in tail if byte != 0))
PY
)"

PINK_WRAPPER_DYNAMIC_CMDLINE="no"
if grep -F -q '$(cat /proc/cmdline)' "$PINK_INIT"; then
    PINK_WRAPPER_DYNAMIC_CMDLINE="yes"
fi

PINK_WRAPPER_LITERAL_BOOT_IMAGE="no"
if grep -F -q 'BOOT_IMAGE=' "$PINK_INIT"; then
    PINK_WRAPPER_LITERAL_BOOT_IMAGE="yes"
fi

{
    echo "timestamp_utc=$STAMP"
    echo "output_dir=$OUTPUT_DIR"
    echo "pink_image=$PINK_IMAGE"
    echo "stock_image=$STOCK_IMAGE"
    echo "probe_image=$PROBE_IMAGE"
    echo "unpack_bootimg_source=$UNPACK_BOOTIMG_SOURCE"
    echo "pink_image_size=$(file_size_bytes "$PINK_IMAGE")"
    echo "stock_image_size=$(file_size_bytes "$STOCK_IMAGE")"
    echo "probe_image_size=$(file_size_bytes "$PROBE_IMAGE")"
    echo "pink_image_sha256=$(sha256_file "$PINK_IMAGE")"
    echo "stock_image_sha256=$(sha256_file "$STOCK_IMAGE")"
    echo "probe_image_sha256=$(sha256_file "$PROBE_IMAGE")"
    echo "pink_header_version=$(parse_info_value 'boot image header version' "$PINK_INFO_FILE")"
    echo "stock_header_version=$(parse_info_value 'boot image header version' "$STOCK_INFO_FILE")"
    echo "probe_header_version=$(parse_info_value 'boot image header version' "$PROBE_INFO_FILE")"
    echo "pink_kernel_size=$(parse_info_value 'kernel_size' "$PINK_INFO_FILE")"
    echo "stock_kernel_size=$(parse_info_value 'kernel_size' "$STOCK_INFO_FILE")"
    echo "probe_kernel_size=$(parse_info_value 'kernel_size' "$PROBE_INFO_FILE")"
    echo "pink_ramdisk_size=$(parse_info_value 'ramdisk size' "$PINK_INFO_FILE")"
    echo "stock_ramdisk_size=$(parse_info_value 'ramdisk size' "$STOCK_INFO_FILE")"
    echo "probe_ramdisk_size=$(parse_info_value 'ramdisk size' "$PROBE_INFO_FILE")"
    echo "pink_cmdline=$(parse_info_value 'command line args' "$PINK_INFO_FILE")"
    echo "stock_cmdline=$(parse_info_value 'command line args' "$STOCK_INFO_FILE")"
    echo "probe_cmdline=$(parse_info_value 'command line args' "$PROBE_INFO_FILE")"
    echo "pink_footer_present=$(footer_present "$PINK_IMAGE")"
    echo "stock_footer_present=$(footer_present "$STOCK_IMAGE")"
    echo "probe_footer_present=$(footer_present "$PROBE_IMAGE")"
    echo "pink_footer_tail_hex=$(footer_tail_hex "$PINK_IMAGE")"
    echo "stock_footer_tail_hex=$(footer_tail_hex "$STOCK_IMAGE")"
    echo "probe_footer_tail_hex=$(footer_tail_hex "$PROBE_IMAGE")"
    echo "pink_footer_matches_stock=$(cmp -s <(tail -c 64 "$PINK_IMAGE") <(tail -c 64 "$STOCK_IMAGE") && echo yes || echo no)"
    echo "pink_ramdisk_sha256=$(sha256_file "$PINK_RAMDISK")"
    echo "stock_ramdisk_sha256=$(sha256_file "$STOCK_RAMDISK")"
    echo "probe_ramdisk_sha256=$(sha256_file "$PROBE_RAMDISK")"
    echo "pink_ramdisk_matches_probe=$(cmp -s "$PINK_RAMDISK" "$PROBE_RAMDISK" && echo yes || echo no)"
    echo "pink_ramdisk_matches_stock=$(cmp -s "$PINK_RAMDISK" "$STOCK_RAMDISK" && echo yes || echo no)"
    echo "pink_archive_listing_matches_probe=$(cmp -s "$PINK_LISTING" "$PROBE_LISTING" && echo yes || echo no)"
    echo "pink_archive_listing_matches_stock=$(cmp -s "$PINK_LISTING" "$STOCK_LISTING" && echo yes || echo no)"
    echo "pink_matches_probe_prefix=$PINK_MATCHES_PROBE_PREFIX"
    echo "pink_tail_nonzero_bytes_after_probe_prefix=$PINK_TAIL_NONZERO_AFTER_PROBE"
    echo "pink_init_sha256=$(file_sha_or_missing "$PINK_INIT")"
    echo "stock_init_sha256=$(file_sha_or_missing "$STOCK_INIT")"
    echo "probe_init_sha256=$(file_sha_or_missing "$PROBE_INIT")"
    echo "pink_init_matches_probe=$(cmp -s "$PINK_INIT" "$PROBE_INIT" && echo yes || echo no)"
    echo "pink_init_matches_stock=$(cmp -s "$PINK_INIT" "$STOCK_INIT" && echo yes || echo no)"
    echo "pink_init_expose_stock_sha256=$(file_sha_or_missing "$PINK_STOCK_INIT_BACKUP")"
    echo "probe_init_expose_stock_sha256=$(file_sha_or_missing "$PROBE_STOCK_INIT_BACKUP")"
    echo "pink_init_expose_stock_matches_stock_init=$(cmp -s "$PINK_STOCK_INIT_BACKUP" "$STOCK_INIT" && echo yes || echo no)"
    echo "pink_build_prop_matches_stock=$(cmp -s "$PINK_BUILD_PROP" "$STOCK_BUILD_PROP" && echo yes || echo no)"
    echo "pink_build_prop_matches_probe=$(cmp -s "$PINK_BUILD_PROP" "$PROBE_BUILD_PROP" && echo yes || echo no)"
    echo "pink_snapuserd_rc_matches_stock=$(cmp -s "$PINK_SNAPUSERD_RC" "$STOCK_SNAPUSERD_RC" && echo yes || echo no)"
    echo "pink_snapuserd_rc_matches_probe=$(cmp -s "$PINK_SNAPUSERD_RC" "$PROBE_SNAPUSERD_RC" && echo yes || echo no)"
    echo "pink_snapuserd_ramdisk_matches_stock=$(cmp -s "$PINK_SNAPUSERD_RAMDISK" "$STOCK_SNAPUSERD_RAMDISK" && echo yes || echo no)"
    echo "pink_snapuserd_ramdisk_matches_probe=$(cmp -s "$PINK_SNAPUSERD_RAMDISK" "$PROBE_SNAPUSERD_RAMDISK" && echo yes || echo no)"
    echo "pink_busybox_sha256=$(file_sha_or_missing "$PINK_BUSYBOX")"
    echo "probe_busybox_sha256=$(file_sha_or_missing "$PROBE_BUSYBOX")"
    echo "pink_busybox_matches_probe=$(cmp -s "$PINK_BUSYBOX" "$PROBE_BUSYBOX" && echo yes || echo no)"
    echo "pink_wrapper_has_runtime_cmdline_substitution=$PINK_WRAPPER_DYNAMIC_CMDLINE"
    echo "pink_wrapper_has_literal_boot_image_cmdline=$PINK_WRAPPER_LITERAL_BOOT_IMAGE"
    echo "pink_wrapper_cmdline_log_line=$(line_or_blank 'log "cmdline=' "$PINK_INIT")"
    echo "pink_has_init_expose_stock=$(path_membership 'init.expose-stock' "$PINK_LISTING")"
    echo "pink_has_bin_busybox=$(path_membership 'bin/busybox' "$PINK_LISTING")"
    echo "pink_has_dev_null=$(path_membership 'dev/null' "$PINK_LISTING")"
    echo "pink_has_dev_console=$(path_membership 'dev/console' "$PINK_LISTING")"
    echo "pink_has_dev_urandom=$(path_membership 'dev/urandom' "$PINK_LISTING")"
    echo "pink_added_paths_vs_stock=$(join_lines "$OUTPUT_DIR/pink-added-vs-stock.txt")"
    echo "pink_removed_paths_vs_stock=$(join_lines "$OUTPUT_DIR/pink-removed-vs-stock.txt")"
} >"$SUMMARY_FILE"

cat "$SUMMARY_FILE"
