#!/bin/bash
# Expose OS - Pixel 10 Pro XL footer-aware temporary boot probe image builder
# @ref LLP 0105#phase-1-boot-chain-and-observability — Pixel probe work should start with reversible temporary boots before persistent flashing
# @ref LLP 0108#footer-aware-cmdline-breadcrumb-success — the working mustang boot.img path is an unpack/repack plus an unsigned AVB hash footer that preserves stock boot metadata

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
FACTORY_ROOT="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/factory-images"
DEFAULT_STAGED_BUNDLE_DIR="$(
    ls -dt "$FACTORY_ROOT"/mustang-* 2>/dev/null | head -1 || true
)"
STAGED_BUNDLE_DIR="${STAGED_BUNDLE_DIR:-$DEFAULT_STAGED_BUNDLE_DIR}"
STOCK_BOOT_IMAGE="${STOCK_BOOT_IMAGE:-$STAGED_BUNDLE_DIR/unpacked/image/boot.img}"
WORK_DIR="${WORK_DIR:-$EXPOSE_BUILD_ROOT/images/pixel-10-pro-xl-boot-probe-work}"
UNPACK_DIR="$WORK_DIR/unpack"
OUTPUT_IMAGE="${OUTPUT_IMAGE:-$EXPOSE_BUILD_ROOT/images/pixel-10-pro-xl-boot-probe.img}"
PROBE_TAG="${PROBE_TAG:-pixel10xl_cmdline_probe_$(date -u +%Y%m%dT%H%M%SZ)}"
PROBE_CMDLINE="${PROBE_CMDLINE:-expose_probe=$PROBE_TAG panic=30}"
AVBTOOL_PY="${AVBTOOL_PY:-}"
AVB_INFO_FILE="$WORK_DIR/stock-avb-info.txt"
VERIFY_INFO_FILE="$WORK_DIR/verify-info.txt"
RAMDISK_IMAGE_OVERRIDE="${RAMDISK_IMAGE_OVERRIDE:-}"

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

set_mkbootimg_arg() {
    local key="$1"
    local value="$2"
    local -a updated=()
    local found=0
    local skip_next=0

    for ((i = 0; i < ${#MKBOOTIMG_ARGS[@]}; i++)); do
        if [ "$skip_next" -eq 1 ]; then
            skip_next=0
            continue
        fi

        if [ "${MKBOOTIMG_ARGS[$i]}" = "$key" ]; then
            updated+=("$key" "$value")
            found=1
            skip_next=1
            continue
        fi

        updated+=("${MKBOOTIMG_ARGS[$i]}")
    done

    if [ "$found" -eq 0 ]; then
        updated+=("$key" "$value")
    fi

    MKBOOTIMG_ARGS=("${updated[@]}")
}

ensure_avbtool() {
    if [ -n "$AVBTOOL_PY" ]; then
        require_file "$AVBTOOL_PY"
        AVBTOOL=(python3 "$AVBTOOL_PY")
        return
    fi

    if command -v avbtool >/dev/null 2>&1; then
        AVBTOOL=(avbtool)
        return
    fi

    cat >&2 <<'EOF'
ERROR: avbtool is required for footer-aware Pixel boot-image repacking.
Install avbtool or point AVBTOOL_PY at an official AOSP avbtool.py.

Example:
  curl -L 'https://android.googlesource.com/platform/external/avb/+/main/avbtool.py?format=TEXT' \
    | base64 -d >/tmp/avbtool.py
  AVBTOOL_PY=/tmp/avbtool.py ./scripts/build-pixel-10-pro-xl-boot-probe-image.sh
EOF
    exit 1
}

require_command unpack_bootimg
require_command mkbootimg
require_command python3
ensure_avbtool

if [ -z "$STAGED_BUNDLE_DIR" ] || [ ! -d "$STAGED_BUNDLE_DIR" ]; then
    echo "ERROR: Could not determine a staged Pixel factory-image directory." >&2
    echo "Set STAGED_BUNDLE_DIR explicitly or stage a Pixel factory image first." >&2
    exit 1
fi

require_file "$STOCK_BOOT_IMAGE"

rm -rf "$WORK_DIR"
mkdir -p "$UNPACK_DIR"

echo "Unpacking stock boot image:"
echo "  source: $STOCK_BOOT_IMAGE"
unpack_bootimg --boot_img "$STOCK_BOOT_IMAGE" --out "$UNPACK_DIR" --format=mkbootimg -0 >"$WORK_DIR/mkbootimg.args"

declare -a MKBOOTIMG_ARGS=()
while IFS= read -r -d '' arg; do
    MKBOOTIMG_ARGS+=("$arg")
done <"$WORK_DIR/mkbootimg.args"

set_mkbootimg_arg --cmdline "$PROBE_CMDLINE"
set_mkbootimg_arg --output "$OUTPUT_IMAGE"

if [ -n "$RAMDISK_IMAGE_OVERRIDE" ]; then
    require_file "$RAMDISK_IMAGE_OVERRIDE"
    set_mkbootimg_arg --ramdisk "$RAMDISK_IMAGE_OVERRIDE"
fi

"${AVBTOOL[@]}" info_image --image "$STOCK_BOOT_IMAGE" >"$AVB_INFO_FILE"

PARTITION_SIZE="$(parse_avb_value "Image size" "$AVB_INFO_FILE" | awk '{ print $1 }')"
ROLLBACK_INDEX="$(parse_avb_value "Rollback Index" "$AVB_INFO_FILE" | awk '{ print $1 }')"
SALT="$(sed -n 's/^      Salt: *//p' "$AVB_INFO_FILE" | head -1)"
PARTITION_NAME="$(sed -n 's/^      Partition Name: *//p' "$AVB_INFO_FILE" | head -1)"
BOOT_OS_VERSION="$(parse_avb_prop "com.android.build.boot.os_version" "$AVB_INFO_FILE")"
BOOT_FINGERPRINT="$(parse_avb_prop "com.android.build.boot.fingerprint" "$AVB_INFO_FILE")"
BOOT_SECURITY_PATCH="$(parse_avb_prop "com.android.build.boot.security_patch" "$AVB_INFO_FILE")"

if [ -z "$PARTITION_SIZE" ] || [ -z "$ROLLBACK_INDEX" ] || [ -z "$SALT" ] || [ -z "$PARTITION_NAME" ]; then
    echo "ERROR: Could not parse required AVB footer metadata from $STOCK_BOOT_IMAGE" >&2
    exit 1
fi

mkdir -p "$(dirname "$OUTPUT_IMAGE")"

echo "Building Pixel probe boot image:"
echo "  output:         $OUTPUT_IMAGE"
echo "  cmdline marker: $PROBE_CMDLINE"
echo "  partition size: $PARTITION_SIZE"
if [ -n "$RAMDISK_IMAGE_OVERRIDE" ]; then
    echo "  ramdisk:        $RAMDISK_IMAGE_OVERRIDE"
fi
mkbootimg "${MKBOOTIMG_ARGS[@]}"

unpack_bootimg --boot_img "$OUTPUT_IMAGE" --out "$WORK_DIR/verify" >"$VERIFY_INFO_FILE"

"${AVBTOOL[@]}" add_hash_footer \
    --image "$OUTPUT_IMAGE" \
    --partition_name "$PARTITION_NAME" \
    --partition_size "$PARTITION_SIZE" \
    --algorithm NONE \
    --rollback_index "$ROLLBACK_INDEX" \
    --salt "$SALT" \
    --prop "com.android.build.boot.os_version:$BOOT_OS_VERSION" \
    --prop "com.android.build.boot.fingerprint:$BOOT_FINGERPRINT" \
    --prop "com.android.build.boot.security_patch:$BOOT_SECURITY_PATCH"

sha256sum "$OUTPUT_IMAGE"

cat <<EOF
Created Pixel probe boot image: $OUTPUT_IMAGE

Embedded boot.img cmdline:
  $(sed -n 's/^command line args: //p' "$VERIFY_INFO_FILE" | head -1)

Suggested next steps:
  ./scripts/fastboot-boot-pixel-10-pro-xl-probe.sh $OUTPUT_IMAGE
  ./scripts/collect-pixel-10-pro-xl-probe-evidence.sh
EOF
