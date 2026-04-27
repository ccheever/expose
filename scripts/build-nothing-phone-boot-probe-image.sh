#!/bin/bash
# Expose OS - Nothing Phone (4a) Pro footer-aware temporary boot probe image builder
# @ref LLP 0109#phase-3-transient-probes-only — after the stock control boot, later Nothing probes should change one variable at a time while keeping full pre/post evidence
# @ref LLP 0099#silver-unit-stock-bootimg-control-probe — the stock control boot succeeded, so the next low-risk step is a stock-metadata-preserving cmdline breadcrumb probe rather than a blind mkbootimg rebuild

set -euo pipefail

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
ARCHIVE_ROOT="${ARCHIVE_ROOT:-$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635}"
STOCK_BOOT_IMAGE="${STOCK_BOOT_IMAGE:-$ARCHIVE_ROOT/image-boot/boot.img}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
PROBE_TAG="${PROBE_TAG:-froggerpro_cmdline_probe_$STAMP}"
PROBE_CMDLINE="${PROBE_CMDLINE-expose_probe=$PROBE_TAG}"
WORK_DIR="${WORK_DIR:-$EXPOSE_BUILD_ROOT/images/nothing-phone-boot-probe-$STAMP}"
UNPACK_DIR="$WORK_DIR/unpack"
OUTPUT_IMAGE="${OUTPUT_IMAGE:-$EXPOSE_BUILD_ROOT/images/nothing-phone-boot-$PROBE_TAG.img}"
AVBTOOL_PY="${AVBTOOL_PY:-$EXPOSE_BUILD_ROOT/tools/avbtool.py}"
AVB_INFO_FILE="$WORK_DIR/stock-avb-info.txt"
VERIFY_INFO_FILE="$WORK_DIR/verify-info.txt"
SUMMARY_FILE="$WORK_DIR/summary.txt"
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

require_command unpack_bootimg
require_command mkbootimg
require_command python3
require_command sha256sum
require_file "$STOCK_BOOT_IMAGE"
require_file "$AVBTOOL_PY"

rm -rf "$WORK_DIR"
mkdir -p "$UNPACK_DIR" "$(dirname "$OUTPUT_IMAGE")"

echo "Unpacking stock Nothing boot image:"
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

python3 "$AVBTOOL_PY" info_image --image "$STOCK_BOOT_IMAGE" >"$AVB_INFO_FILE"

PARTITION_SIZE="$(parse_avb_value "Image size" "$AVB_INFO_FILE" | awk '{ print $1 }')"
ORIGINAL_IMAGE_SIZE="$(parse_avb_value "Original image size" "$AVB_INFO_FILE" | awk '{ print $1 }')"
ROLLBACK_INDEX="$(parse_avb_value "Rollback Index" "$AVB_INFO_FILE" | awk '{ print $1 }')"
SALT="$(sed -n 's/^      Salt: *//p' "$AVB_INFO_FILE" | head -1)"
PARTITION_NAME="$(sed -n 's/^      Partition Name: *//p' "$AVB_INFO_FILE" | head -1)"
BOOT_OS_VERSION="$(parse_avb_prop "com.android.build.boot.os_version" "$AVB_INFO_FILE")"
BOOT_FINGERPRINT="$(parse_avb_prop "com.android.build.boot.fingerprint" "$AVB_INFO_FILE")"
BOOT_SECURITY_PATCH="$(parse_avb_prop "com.android.build.boot.security_patch" "$AVB_INFO_FILE")"

if [ -z "$PARTITION_SIZE" ] || [ -z "$ORIGINAL_IMAGE_SIZE" ] || [ -z "$ROLLBACK_INDEX" ] || [ -z "$SALT" ] || [ -z "$PARTITION_NAME" ]; then
    echo "ERROR: Could not parse required AVB footer metadata from $STOCK_BOOT_IMAGE" >&2
    exit 1
fi

echo "Building Nothing probe boot image:"
echo "  output:         $OUTPUT_IMAGE"
echo "  cmdline marker: $PROBE_CMDLINE"
echo "  partition size: $PARTITION_SIZE"
echo "  payload size:   $ORIGINAL_IMAGE_SIZE"
if [ -n "$RAMDISK_IMAGE_OVERRIDE" ]; then
    echo "  ramdisk:        $RAMDISK_IMAGE_OVERRIDE"
fi

mkbootimg "${MKBOOTIMG_ARGS[@]}"

unpack_bootimg --boot_img "$OUTPUT_IMAGE" --out "$WORK_DIR/verify" >"$VERIFY_INFO_FILE"

python3 "$AVBTOOL_PY" add_hash_footer \
    --image "$OUTPUT_IMAGE" \
    --partition_name "$PARTITION_NAME" \
    --partition_size "$PARTITION_SIZE" \
    --algorithm NONE \
    --rollback_index "$ROLLBACK_INDEX" \
    --salt "$SALT" \
    --prop "com.android.build.boot.os_version:$BOOT_OS_VERSION" \
    --prop "com.android.build.boot.fingerprint:$BOOT_FINGERPRINT" \
    --prop "com.android.build.boot.security_patch:$BOOT_SECURITY_PATCH"

OUTPUT_SHA256="$(sha256sum "$OUTPUT_IMAGE" | awk '{ print $1 }')"

{
    echo "timestamp_utc=$STAMP"
    echo "probe_tag=$PROBE_TAG"
    echo "probe_cmdline=$PROBE_CMDLINE"
    echo "stock_boot_image=$STOCK_BOOT_IMAGE"
    echo "output_image=$OUTPUT_IMAGE"
    echo "output_sha256=$OUTPUT_SHA256"
    echo "partition_name=$PARTITION_NAME"
    echo "partition_size=$PARTITION_SIZE"
    echo "original_image_size=$ORIGINAL_IMAGE_SIZE"
    echo "rollback_index=$ROLLBACK_INDEX"
    echo "boot_os_version=$BOOT_OS_VERSION"
    echo "boot_fingerprint=$BOOT_FINGERPRINT"
    echo "boot_security_patch=$BOOT_SECURITY_PATCH"
    echo "embedded_cmdline=$(sed -n 's/^command line args: //p' "$VERIFY_INFO_FILE" | head -1)"
    echo "avb_info_file=$AVB_INFO_FILE"
    echo "verify_info_file=$VERIFY_INFO_FILE"
} >"$SUMMARY_FILE"

cat <<EOF
Created Nothing probe boot image: $OUTPUT_IMAGE
Summary: $SUMMARY_FILE

Embedded boot.img cmdline:
  $(sed -n 's/^command line args: //p' "$VERIFY_INFO_FILE" | head -1)

Suggested next step:
  BOOT_IMAGE="$OUTPUT_IMAGE" PROBE_LABEL="$PROBE_TAG" ./scripts/run-nothing-phone-boot-probe.sh
EOF
