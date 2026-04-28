#!/bin/bash
# Expose OS - inspect Android boot.img kernel provenance without unpack_bootimg
# @ref LLP 0116#m1-tensor-kernel-source-build — M1 needs stock-kernel release/config markers before choosing a Tensor source branch

set -euo pipefail

usage() {
    cat >&2 <<'USAGE'
Usage: ./scripts/inspect-android-boot-kernel.sh /path/to/boot.img [output-dir]

Reads Android boot image v3/v4 headers, extracts the kernel payload, and reports
kernel release/config markers that help map a stock boot.img back to source.

If output-dir is provided, writes:
  summary.txt
  kernel-strings-filtered.txt
  kernel-config.txt
  kernel-config-selected.txt
USAGE
}

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
    usage
    exit 0
fi

if [ "$#" -lt 1 ] || [ "$#" -gt 2 ]; then
    usage
    exit 1
fi

BOOT_IMAGE="$1"
OUTPUT_DIR="${2:-}"

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

sha256_file() {
    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum "$1" | awk '{ print $1 }'
        return
    fi
    if command -v shasum >/dev/null 2>&1; then
        shasum -a 256 "$1" | awk '{ print $1 }'
        return
    fi
    return 1
}

read_u32_le() {
    local path="$1"
    local offset="$2"

    perl -e '
        use strict;
        use warnings;
        my ($path, $offset) = @ARGV;
        open my $fh, "<:raw", $path or die "open $path: $!\n";
        seek $fh, $offset, 0 or die "seek $path: $!\n";
        my $bytes = "";
        read($fh, $bytes, 4) == 4 or die "short read at $offset\n";
        print unpack("V", $bytes), "\n";
    ' "$path" "$offset"
}

read_hex() {
    local path="$1"
    local offset="$2"
    local count="$3"

    perl -e '
        use strict;
        use warnings;
        my ($path, $offset, $count) = @ARGV;
        open my $fh, "<:raw", $path or die "open $path: $!\n";
        seek $fh, $offset, 0 or die "seek $path: $!\n";
        my $bytes = "";
        read($fh, $bytes, $count) == $count or die "short read at $offset\n";
        print unpack("H*", $bytes), "\n";
    ' "$path" "$offset" "$count"
}

extract_ikconfig() {
    local kernel_image="$1"

    perl -0777 -ne 'if (/IKCFG_ST(\x1f\x8b\x08.*?)(?:IKCFG_ED)/s) { print $1 }' "$kernel_image" |
        gzip -dc 2>/dev/null || true
}

require_command dd
require_command gzip
require_command perl
require_command strings

if [ ! -f "$BOOT_IMAGE" ]; then
    echo "ERROR: boot image not found: $BOOT_IMAGE" >&2
    exit 1
fi

magic="$(read_hex "$BOOT_IMAGE" 0 8)"
if [ "$magic" != "414e44524f494421" ]; then
    echo "ERROR: '$BOOT_IMAGE' does not start with Android boot magic." >&2
    exit 1
fi

kernel_size="$(read_u32_le "$BOOT_IMAGE" 8)"
ramdisk_size="$(read_u32_le "$BOOT_IMAGE" 12)"
os_version="$(read_u32_le "$BOOT_IMAGE" 16)"
header_size="$(read_u32_le "$BOOT_IMAGE" 20)"
header_version="$(read_u32_le "$BOOT_IMAGE" 40)"

if [ "$header_version" -lt 3 ] || [ "$header_version" -gt 4 ]; then
    echo "ERROR: unsupported Android boot header version: $header_version" >&2
    echo "This helper currently supports v3/v4 boot images." >&2
    exit 1
fi

kernel_offset=4096
kernel_magic="$(read_hex "$BOOT_IMAGE" "$kernel_offset" 4)"
kernel_compression="raw"

case "$kernel_magic" in
    02214c18)
        require_command lz4
        kernel_compression="lz4-legacy"
        ;;
    04224d18)
        require_command lz4
        kernel_compression="lz4-frame"
        ;;
    1f8b*)
        kernel_compression="gzip"
        ;;
esac

tmp_dir="$(mktemp -d)"
trap 'rm -rf "$tmp_dir"' EXIT

compressed_kernel="$tmp_dir/kernel-payload.bin"
kernel_image="$tmp_dir/kernel-image.bin"
dd if="$BOOT_IMAGE" of="$compressed_kernel" bs=1 skip="$kernel_offset" count="$kernel_size" status=none

case "$kernel_compression" in
    lz4-legacy|lz4-frame)
        lz4 -dc "$compressed_kernel" >"$kernel_image"
        ;;
    gzip)
        gzip -dc "$compressed_kernel" >"$kernel_image"
        ;;
    raw)
        cp "$compressed_kernel" "$kernel_image"
        ;;
esac

kernel_image_size="$(wc -c <"$kernel_image" | tr -d ' ')"
boot_strings_file="$tmp_dir/boot-strings.txt"
all_strings_file="$tmp_dir/kernel-strings.txt"
strings_file="$tmp_dir/kernel-strings-filtered.txt"
config_file="$tmp_dir/kernel-config.txt"
selected_config_file="$tmp_dir/kernel-config-selected.txt"

strings -a "$BOOT_IMAGE" >"$boot_strings_file"
strings -a "$kernel_image" >"$all_strings_file"
grep -Ei 'Linux version|KERNEL_RELEASE|google/.+:user/release-keys|android[0-9]|clang version|CONFIG_INITRAMFS|IKCFG|laguna|deepspace|mustang' \
    "$all_strings_file" >"$strings_file" || true

extract_ikconfig "$kernel_image" >"$config_file"
if [ -s "$config_file" ]; then
    grep -E '^(CONFIG_INITRAMFS|CONFIG_IKCONFIG|CONFIG_LOCALVERSION|CONFIG_MODULES|CONFIG_MODVERSIONS|CONFIG_GKI|CONFIG_ANDROID|CONFIG_BLK_DEV_INITRD)' \
        "$config_file" >"$selected_config_file" || true
else
    : >"$selected_config_file"
fi

linux_version="$(awk '/^Linux version / { print; exit }' "$all_strings_file")"
kernel_release="$(awk '/^[0-9]+\.[0-9]+\.[0-9]+-android[^[:space:]]*$/ { print; exit }' "$all_strings_file")"
if [ -z "$kernel_release" ]; then
    kernel_release="$(awk '/^[0-9]+\.[0-9]+\.[0-9]+-android/ { print; exit }' "$all_strings_file")"
fi
build_fingerprint="$(awk 'index($0, "google/") && /:user\/release-keys/ { print; exit }' "$all_strings_file")"
boot_build_fingerprint="$(awk 'index($0, "google/") && /:user\/release-keys/ { print; exit }' "$boot_strings_file")"
config_initramfs_source=""
if [ -s "$config_file" ]; then
    config_initramfs_source="$(
        awk -F= '$1 == "CONFIG_INITRAMFS_SOURCE" {
            print substr($0, index($0, "=") + 1)
            exit
        }' "$config_file"
    )"
fi

if [ -n "$OUTPUT_DIR" ]; then
    mkdir -p "$OUTPUT_DIR"
    cp "$strings_file" "$OUTPUT_DIR/kernel-strings-filtered.txt"
    cp "$config_file" "$OUTPUT_DIR/kernel-config.txt"
    cp "$selected_config_file" "$OUTPUT_DIR/kernel-config-selected.txt"
fi

summary_path=""
if [ -n "$OUTPUT_DIR" ]; then
    summary_path="$OUTPUT_DIR/summary.txt"
fi

{
    echo "boot_image=$BOOT_IMAGE"
    if boot_sha="$(sha256_file "$BOOT_IMAGE" 2>/dev/null)"; then
        echo "boot_image_sha256=$boot_sha"
    fi
    echo "boot_header_version=$header_version"
    echo "boot_header_size=$header_size"
    echo "boot_os_version_raw=$os_version"
    echo "kernel_offset=$kernel_offset"
    echo "kernel_size=$kernel_size"
    echo "ramdisk_size=$ramdisk_size"
    echo "kernel_magic=$kernel_magic"
    echo "kernel_compression=$kernel_compression"
    echo "kernel_image_size=$kernel_image_size"
    if [ -n "$linux_version" ]; then
        echo "linux_version=$linux_version"
    fi
    if [ -n "$kernel_release" ]; then
        echo "kernel_release=$kernel_release"
    fi
    if [ -n "$build_fingerprint" ]; then
        echo "build_fingerprint=$build_fingerprint"
    fi
    if [ -n "$boot_build_fingerprint" ]; then
        echo "boot_image_build_fingerprint=$boot_build_fingerprint"
    fi
    if [ -s "$config_file" ]; then
        echo "ikconfig_available=yes"
    else
        echo "ikconfig_available=no"
    fi
    if [ -n "$config_initramfs_source" ]; then
        echo "config_initramfs_source=$config_initramfs_source"
    fi
    if [ -n "$OUTPUT_DIR" ]; then
        echo "kernel_strings_filtered=$OUTPUT_DIR/kernel-strings-filtered.txt"
        echo "kernel_config=$OUTPUT_DIR/kernel-config.txt"
        echo "kernel_config_selected=$OUTPUT_DIR/kernel-config-selected.txt"
    fi
} | tee ${summary_path:+"$summary_path"}
