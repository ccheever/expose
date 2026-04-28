#!/bin/bash
# Expose OS - Nothing Phone (4a) Pro stock init_boot.img no-op repacker
# @ref LLP 0114#m6-early-userspace-init_boot-gate - repacked init_boot
# controls must preserve the stock ramdisk and AVB footer before mutations.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage:
  LABEL=initboot-repack-stock-001 scripts/repack-nothing-phone-stock-init-boot-image.sh /path/to/stock-init_boot.img /path/to/output-dir

Required arguments:
  /path/to/stock-init_boot.img   Explicit stock Nothing Phone init_boot input.
  /path/to/output-dir            Explicit artifact directory to create/update.

The output directory receives:
  init_boot.img
  manifest.txt
  init_boot.img.sha256
  build.log
  inputs.txt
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

parse_avb_value() {
    local key="$1"
    local file="$2"

    awk -F': *' -v key="$key" '$1 == key { print $2; exit }' "$file"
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

arg_token() {
    local key="$1"
    shift
    local -a args=("$@")

    for ((i = 0; i < ${#args[@]}; i++)); do
        if [ "${args[$i]}" = "$key" ]; then
            if [ "$((i + 1))" -lt "${#args[@]}" ]; then
                printf 'present:%s' "${args[$((i + 1))]}"
            else
                printf 'present:'
            fi
            return 0
        fi
    done

    printf 'absent:'
}

arg_value_for_manifest() {
    local token="$1"
    local value="${token#*:}"

    if [ "$token" = "absent:" ]; then
        printf '<not-emitted>'
    elif [ -z "$value" ]; then
        printf '<empty>'
    else
        printf '%s' "$value"
    fi
}

print_shell_args() {
    local arg

    for arg in "$@"; do
        printf ' %q' "$arg"
    done
    printf '\n'
}

ensure_avbtool() {
    if command -v avbtool >/dev/null 2>&1; then
        AVBTOOL=(avbtool)
        AVBTOOL_DESC="$(command -v avbtool)"
        return
    fi

    if [ -n "${AVBTOOL_PY:-}" ]; then
        require_file "$AVBTOOL_PY"
        AVBTOOL=(python3 "$AVBTOOL_PY")
        AVBTOOL_DESC="python3 $AVBTOOL_PY"
        return
    fi

    local default_avbtool_py="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}/tools/avbtool.py"
    if [ -f "$default_avbtool_py" ]; then
        AVBTOOL=(python3 "$default_avbtool_py")
        AVBTOOL_DESC="python3 $default_avbtool_py"
        return
    fi

    cat >&2 <<'EOF'
ERROR: avbtool is required for footer-aware Nothing init_boot repacking.
Install avbtool or set AVBTOOL_PY to an official AOSP avbtool.py.
EOF
    exit 1
}

if [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ]; then
    usage
    exit 0
fi

if [ "$#" -ne 2 ]; then
    usage
    exit 1
fi

INPUT_IMAGE_ARG="$1"
OUT_DIR_ARG="$2"

require_command awk
require_command date
require_command git
require_command hostname
require_command mkbootimg
require_command mktemp
require_command realpath
require_command sed
require_command sha256sum
require_command stat
require_command tee
require_command unpack_bootimg

require_file "$INPUT_IMAGE_ARG"

mkdir -p "$OUT_DIR_ARG"

INPUT_IMAGE="$(realpath "$INPUT_IMAGE_ARG")"
OUT_DIR="$(realpath "$OUT_DIR_ARG")"
OUTPUT_IMAGE="$OUT_DIR/init_boot.img"
BUILD_LOG="$OUT_DIR/build.log"
MANIFEST="$OUT_DIR/manifest.txt"
INPUTS="$OUT_DIR/inputs.txt"
OUTPUT_SHA_FILE="$OUT_DIR/init_boot.img.sha256"
LABEL="${LABEL:-$(basename "$OUT_DIR")}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
REPO_COMMIT="$(git -C "$REPO_ROOT" rev-parse HEAD 2>/dev/null || echo unknown)"
REPO_DIRTY="unknown"

if git -C "$REPO_ROOT" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    if git -C "$REPO_ROOT" diff-index --quiet HEAD --; then
        REPO_DIRTY="no"
    else
        REPO_DIRTY="yes"
    fi
fi

if [ "$(realpath -m "$OUTPUT_IMAGE")" = "$INPUT_IMAGE" ]; then
    echo "ERROR: Output init_boot.img would overwrite the input image." >&2
    exit 1
fi

: >"$BUILD_LOG"
exec > >(tee -a "$BUILD_LOG") 2>&1
trap 'echo "ERROR: repack failed at line $LINENO" >&2' ERR

ensure_avbtool

TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/expose-nothing-init-boot-repack.XXXXXX")"
cleanup() {
    if [ "${KEEP_WORK:-0}" = "1" ]; then
        echo "Keeping work directory: $TMP_DIR"
    else
        rm -rf "$TMP_DIR"
    fi
}
trap cleanup EXIT
trap 'echo "ERROR: repack failed at line $LINENO" >&2' ERR

UNPACK_DIR="$TMP_DIR/unpack"
VERIFY_DIR="$TMP_DIR/verify"
AVB_INFO_FILE="$TMP_DIR/stock-avb-info.txt"
AVB_PROPS_FILE="$TMP_DIR/stock-avb-props.tsv"
MKBOOTIMG_ARGS_FILE="$TMP_DIR/mkbootimg.args"
VERIFY_ARGS_FILE="$TMP_DIR/verify-mkbootimg.args"

mkdir -p "$UNPACK_DIR" "$VERIFY_DIR"

INPUT_SHA256="$(sha256sum "$INPUT_IMAGE" | awk '{ print $1 }')"
INPUT_SIZE="$(stat -c '%s' "$INPUT_IMAGE")"

echo "Nothing Phone stock init_boot.img no-op repack"
echo "  label:  $LABEL"
echo "  input:  $INPUT_IMAGE"
echo "  output: $OUT_DIR"
echo "  input_sha256=$INPUT_SHA256"
echo "  input_size_bytes=$INPUT_SIZE"
echo "  repo_commit=$REPO_COMMIT"
echo "  repo_dirty=$REPO_DIRTY"
echo

echo "Reading stock AVB footer metadata"
"${AVBTOOL[@]}" info_image --image "$INPUT_IMAGE" >"$AVB_INFO_FILE"

PARTITION_SIZE="$(parse_avb_value "Image size" "$AVB_INFO_FILE" | awk '{ print $1 }')"
ORIGINAL_IMAGE_SIZE="$(parse_avb_value "Original image size" "$AVB_INFO_FILE" | awk '{ print $1 }')"
ROLLBACK_INDEX="$(parse_avb_value "Rollback Index" "$AVB_INFO_FILE" | awk '{ print $1 }')"
SALT="$(sed -n 's/^      Salt: *//p' "$AVB_INFO_FILE" | head -1)"
PARTITION_NAME="$(sed -n 's/^      Partition Name: *//p' "$AVB_INFO_FILE" | head -1)"
sed -n "s/^    Prop: \([^ ][^ ]*\) -> '\(.*\)'$/\1\t\2/p" "$AVB_INFO_FILE" >"$AVB_PROPS_FILE"

if [ -z "$PARTITION_SIZE" ] || [ -z "$ORIGINAL_IMAGE_SIZE" ] || [ -z "$ROLLBACK_INDEX" ] || [ -z "$SALT" ] || [ -z "$PARTITION_NAME" ]; then
    echo "ERROR: Could not parse required AVB footer metadata from $INPUT_IMAGE" >&2
    exit 1
fi

if [ "$PARTITION_NAME" != "init_boot" ]; then
    echo "ERROR: AVB partition name is '$PARTITION_NAME'; expected init_boot." >&2
    exit 1
fi

if [ "$PARTITION_SIZE" != "$INPUT_SIZE" ]; then
    echo "ERROR: AVB partition size ($PARTITION_SIZE) does not match input image size ($INPUT_SIZE)." >&2
    exit 1
fi

echo "Unpacking with AOSP unpack_bootimg"
unpack_bootimg --boot_img "$INPUT_IMAGE" --out "$UNPACK_DIR" --format=mkbootimg -0 >"$MKBOOTIMG_ARGS_FILE"

declare -a MKBOOTIMG_ARGS=()
while IFS= read -r -d '' arg; do
    MKBOOTIMG_ARGS+=("$arg")
done <"$MKBOOTIMG_ARGS_FILE"

INPUT_RAMDISK_SHA256=""
if [ -f "$UNPACK_DIR/ramdisk" ]; then
    INPUT_RAMDISK_SHA256="$(sha256sum "$UNPACK_DIR/ramdisk" | awk '{ print $1 }')"
fi

set_mkbootimg_arg --output "$OUTPUT_IMAGE"

echo "Repacking with AOSP mkbootimg"
printf '  mkbootimg'
print_shell_args "${MKBOOTIMG_ARGS[@]}"
mkbootimg "${MKBOOTIMG_ARGS[@]}"

declare -a AVB_FOOTER_ARGS=(
    add_hash_footer
    --image "$OUTPUT_IMAGE"
    --partition_name "$PARTITION_NAME"
    --partition_size "$PARTITION_SIZE"
    --algorithm NONE
    --rollback_index "$ROLLBACK_INDEX"
    --salt "$SALT"
)

while IFS=$'\t' read -r prop_key prop_value; do
    if [ -n "$prop_key" ]; then
        AVB_FOOTER_ARGS+=(--prop "$prop_key:$prop_value")
    fi
done <"$AVB_PROPS_FILE"

echo "Restoring stock AVB footer metadata"
printf '  %s' "$AVBTOOL_DESC"
print_shell_args "${AVB_FOOTER_ARGS[@]}"
"${AVBTOOL[@]}" "${AVB_FOOTER_ARGS[@]}"

echo "Verifying final repack metadata"
unpack_bootimg --boot_img "$OUTPUT_IMAGE" --out "$VERIFY_DIR" --format=mkbootimg -0 >"$VERIFY_ARGS_FILE"

declare -a VERIFY_MKBOOTIMG_ARGS=()
while IFS= read -r -d '' arg; do
    VERIFY_MKBOOTIMG_ARGS+=("$arg")
done <"$VERIFY_ARGS_FILE"

OUTPUT_RAMDISK_SHA256=""
if [ -f "$VERIFY_DIR/ramdisk" ]; then
    OUTPUT_RAMDISK_SHA256="$(sha256sum "$VERIFY_DIR/ramdisk" | awk '{ print $1 }')"
fi

OUTPUT_SHA256="$(sha256sum "$OUTPUT_IMAGE" | awk '{ print $1 }')"
OUTPUT_SIZE="$(stat -c '%s' "$OUTPUT_IMAGE")"
sha256sum "$OUTPUT_IMAGE" >"$OUTPUT_SHA_FILE"

if [ "$OUTPUT_SIZE" != "$INPUT_SIZE" ]; then
    echo "ERROR: Repacked output size ($OUTPUT_SIZE) does not match input size ($INPUT_SIZE)." >&2
    exit 1
fi

if [ "$INPUT_RAMDISK_SHA256" != "$OUTPUT_RAMDISK_SHA256" ]; then
    echo "ERROR: Repacked output changed the unpacked ramdisk payload." >&2
    exit 1
fi

HEADER_KEYS=(--header_version --pagesize --cmdline --os_version --os_patch_level)
HEADER_MISMATCHES=()
for key in "${HEADER_KEYS[@]}"; do
    input_token="$(arg_token "$key" "${MKBOOTIMG_ARGS[@]}")"
    output_token="$(arg_token "$key" "${VERIFY_MKBOOTIMG_ARGS[@]}")"
    if [ "$input_token" != "$output_token" ]; then
        HEADER_MISMATCHES+=("$key: input=$(arg_value_for_manifest "$input_token") output=$(arg_value_for_manifest "$output_token")")
    fi
done

if [ "${#HEADER_MISMATCHES[@]}" -gt 0 ]; then
    echo "ERROR: Repacked output changed selected boot header fields:" >&2
    printf '  %s\n' "${HEADER_MISMATCHES[@]}" >&2
    exit 1
fi

{
    echo "script=$SCRIPT_DIR/repack-nothing-phone-stock-init-boot-image.sh"
    echo "label=$LABEL"
    echo "input_init_boot_image=$INPUT_IMAGE"
    echo "output_dir=$OUT_DIR"
    echo "repo_root=$REPO_ROOT"
    echo "repo_commit=$REPO_COMMIT"
    echo "repo_dirty=$REPO_DIRTY"
    echo "host=$(hostname)"
    echo "timestamp_utc=$STAMP"
    echo "unpack_bootimg=$(command -v unpack_bootimg)"
    echo "mkbootimg=$(command -v mkbootimg)"
    echo "avbtool=$AVBTOOL_DESC"
    echo "keep_work=${KEEP_WORK:-0}"
} >"$INPUTS"

{
    echo "probe_label=$LABEL"
    echo "build_timestamp_utc=$STAMP"
    echo "repo_commit=$REPO_COMMIT"
    echo "repo_dirty=$REPO_DIRTY"
    echo "linux_host_name=$(hostname)"
    echo "stock_input_image_path=$INPUT_IMAGE"
    echo "stock_input_sha256=$INPUT_SHA256"
    echo "stock_input_size_bytes=$INPUT_SIZE"
    echo "output_init_boot_image_path=$OUTPUT_IMAGE"
    echo "output_init_boot_image_sha256=$OUTPUT_SHA256"
    echo "output_init_boot_image_size_bytes=$OUTPUT_SIZE"
    echo "init_boot_img_sha256_file=$OUTPUT_SHA_FILE"
    echo "input_ramdisk_sha256=$INPUT_RAMDISK_SHA256"
    echo "output_ramdisk_sha256=$OUTPUT_RAMDISK_SHA256"
    echo "build_log=$BUILD_LOG"
    echo "inputs=$INPUTS"
    echo "partition_name=$PARTITION_NAME"
    echo "partition_size=$PARTITION_SIZE"
    echo "original_image_size=$ORIGINAL_IMAGE_SIZE"
    echo "rollback_index=$ROLLBACK_INDEX"
    echo "salt=$SALT"
    echo "intended_linux_command=IMAGE=\"$OUTPUT_IMAGE\" EXPECTED_IMAGE_SHA256=\"$OUTPUT_SHA256\" EXPECTED_IMAGE_LENGTH=\"$OUTPUT_SIZE\" scripts/run-nothing-phone-init-boot-stock-control-drill.sh"
    echo "expected_success_condition=fastboot flash init_boot_a OKAY; adb returns; sys.boot_completed=1; slot remains _a; system and bootimage fingerprints remain stock"
    echo "rollback_recovery_note=This is a persistent init_boot_a write. If adb does not return, inspect fastboot/USB state and use LLP 0113 recovery if the phone enters Qualcomm 9008."
    echo
    echo "[boot_header_fields]"
    for key in "${HEADER_KEYS[@]}"; do
        input_token="$(arg_token "$key" "${MKBOOTIMG_ARGS[@]}")"
        output_token="$(arg_token "$key" "${VERIFY_MKBOOTIMG_ARGS[@]}")"
        echo "input_${key#--}=$(arg_value_for_manifest "$input_token")"
        echo "output_${key#--}=$(arg_value_for_manifest "$output_token")"
    done
    echo
    echo "[avb_properties]"
    if [ -s "$AVB_PROPS_FILE" ]; then
        while IFS=$'\t' read -r prop_key prop_value; do
            echo "$prop_key=$prop_value"
        done <"$AVB_PROPS_FILE"
    else
        echo "<none>"
    fi
} >"$MANIFEST"

echo
echo "Created init_boot repack artifact:"
echo "  init_boot.img=$OUTPUT_IMAGE"
echo "  init_boot.img.sha256=$OUTPUT_SHA_FILE"
echo "  manifest=$MANIFEST"
echo "  build_log=$BUILD_LOG"
echo "  inputs=$INPUTS"
echo "  output_sha256=$OUTPUT_SHA256"
echo "  output_size_bytes=$OUTPUT_SIZE"
