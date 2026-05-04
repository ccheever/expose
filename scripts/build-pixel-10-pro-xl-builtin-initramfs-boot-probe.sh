#!/bin/bash
# Expose OS - Pixel 10 Pro XL common/GKI built-in initramfs boot probe builder
# @ref LLP 0116#m2-pixelkleaf-built-in-initramfs-builder - first Pixel artifact is explicitly common/GKI until Tensor device source is public

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage:
  scripts/build-pixel-10-pro-xl-builtin-initramfs-boot-probe.sh

Builds a Pixel 10 Pro XL CP1A temporary boot.img experiment from the public
Android common/GKI baseline. This is a comparison artifact, not a proven
mustang / Tensor G5 production-device kernel.

Important optional environment:
  LABEL              Artifact label. Defaults to pixel10xl-common-gki-builtin-initramfs-001.
  PROBE_TAG          Runtime marker tag. Defaults to LABEL.
  EXPOSE_BUILD_ROOT  Defaults to $HOME/expose-build.
  CHECKOUT_DIR       Common-kernel checkout prepared by setup-pixel-10-pro-xl-common-kernel-source.sh.
  STOCK_BOOT_IMAGE   CP1A stock mustang boot.img container to repack.
  OUTPUT_DIR         Artifact directory. Defaults under firmware/pixel-10-pro-xl/probe-images.
  INITRAMFS_ROOT     Built-in initramfs root assembled for CONFIG_INITRAMFS_SOURCE.
  INITRAMFS_ROOT_ALLOWED_PREFIXES
                     Colon-separated safe path prefixes for INITRAMFS_ROOT.
                     Defaults to $EXPOSE_BUILD_ROOT/initramfs/pixel-10-pro-xl-.
  AARCH64_CC         AArch64 static C compiler. Defaults to aarch64-linux-gnu-gcc.
  NATIVE_INIT_SOURCE Source file for /expose-init.
  NATIVE_INIT_STAGE0_DWELL_HANDOFF
                     Set to 1 for a short /expose-init delay before handing to stock /init.
  NATIVE_INIT_STAGE0_POLL_HANDOFF
                     Set to 1 for a bounded stage0 inventory/pmsg probe before handing to stock /init.
  NATIVE_INIT_STAGE0_PMSG_EVIDENCE
                     Set to 1 to write sparse markers to /dev/pmsg0 when available.
  NATIVE_INIT_STAGE0_EXPLICIT_DEV
                     Set to 1 to synthesize early /dev nodes, including /dev/pmsg0 when sysfs exposes it.
  STAGE0_DWELL_SECONDS
                     Stage0 handoff dwell/poll duration. Defaults to 10 for poll handoff, 3 for dwell handoff.
  BUILD_NUMBER       Defaults to 14739656, the CP1A stock kernel ab build number.
  BAZEL_TARGET       Defaults to //common:kernel_aarch64_dist.
  KLEAF_EXTRA_DEFCONFIG_FRAGMENT
                     Optional absolute or checkout-relative defconfig fragment
                     to append to the generated built-in-initramfs fragment.
  KLEAF_EXTRA_GIT_PROJECTS
                     Optional whitespace-separated projects passed as
                     repeated --extra_git_project args to stamped Kleaf.
  BOOT_CMDLINE_APPEND
                     Defaults to rdinit/init selection for /expose-init plus expose.probe.
  RUN_KLEAF_BUILD    Defaults to 1. Set to 0 only to package an existing KLEAF_DIST_DIR.
  KLEAF_DIST_DIR     Defaults to $OUTPUT_DIR/kleaf-dist.
  PIXEL_EXPECTED_FASTBOOT_PRODUCT
                     Product hint emitted in the suggested fastboot command.
                     Defaults to mustang.
  ARTIFACT_KIND      Manifest classification for this probe artifact.
  ARTIFACT_LIMITATION
                     Human-readable limitation emitted in manifests.
  KEEP_WORK          Set to 1 to keep temporary mkbootimg work.

The output directory receives:
  boot.img
  boot.img.sha256
  manifest.txt
  inputs.txt
  build.log
  native-init/
  builtin-initramfs.manifest
  kernel-inspection/
  kleaf-dist/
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

require_dir() {
    if [ ! -d "$1" ]; then
        echo "ERROR: Required directory not found: $1" >&2
        exit 1
    fi
}

sha256_file() {
    sha256sum "$1" | awk '{ print $1 }'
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

sanitize_for_path() {
    printf '%s' "$1" | tr -c 'A-Za-z0-9._-' '-'
}

escape_kconfig_string() {
    local value="$1"

    value="${value//\\/\\\\}"
    value="${value//\"/\\\"}"
    printf '%s' "$value"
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
ERROR: avbtool is required for footer-aware Pixel boot-image repacking.
Install avbtool or set AVBTOOL_PY to an official AOSP avbtool.py.
EOF
    exit 1
}

if [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ]; then
    usage
    exit 0
fi

if [ "$#" -ne 0 ]; then
    usage
    exit 1
fi

if [ "$(uname -s)" != "Linux" ]; then
    echo "ERROR: This builder is intended for the Linux build machine." >&2
    exit 1
fi

require_command awk
require_command date
require_command file
require_command find
require_command git
require_command hostname
require_command install
require_command mkbootimg
require_command mktemp
require_command realpath
require_command sed
require_command sha256sum
require_command sort
require_command stat
require_command tee
require_command unpack_bootimg

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
FACTORY_DIR="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273"
DEFAULT_STOCK_BOOT_IMAGE="$FACTORY_DIR/images/boot.img"
if [ ! -f "$DEFAULT_STOCK_BOOT_IMAGE" ]; then
    DEFAULT_STOCK_BOOT_IMAGE="$FACTORY_DIR/unpacked/image/boot.img"
fi

LABEL="${LABEL:-pixel10xl-common-gki-builtin-initramfs-001}"
PROBE_TAG="${PROBE_TAG:-$LABEL}"
LABEL_SAFE="$(sanitize_for_path "$LABEL")"
CHECKOUT_DIR="${CHECKOUT_DIR:-$EXPOSE_BUILD_ROOT/kernel/pixel-10-pro-xl/common-android15-6.6-2025-10-r22}"
STOCK_BOOT_IMAGE="${STOCK_BOOT_IMAGE:-$DEFAULT_STOCK_BOOT_IMAGE}"
OUTPUT_DIR="${OUTPUT_DIR:-$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/probe-images/$LABEL_SAFE}"
INITRAMFS_ROOT="${INITRAMFS_ROOT:-$EXPOSE_BUILD_ROOT/initramfs/pixel-10-pro-xl-$LABEL_SAFE/root}"
INITRAMFS_ROOT_ALLOWED_PREFIXES="${INITRAMFS_ROOT_ALLOWED_PREFIXES:-$EXPOSE_BUILD_ROOT/initramfs/pixel-10-pro-xl-}"
AARCH64_CC="${AARCH64_CC:-aarch64-linux-gnu-gcc}"
NATIVE_INIT_SOURCE="${NATIVE_INIT_SOURCE:-$REPO_ROOT/src/phase0/nothing-builtin-init/expose-init.c}"
NATIVE_INIT_STAGE0_DWELL_HANDOFF="${NATIVE_INIT_STAGE0_DWELL_HANDOFF:-0}"
NATIVE_INIT_STAGE0_POLL_HANDOFF="${NATIVE_INIT_STAGE0_POLL_HANDOFF:-0}"
NATIVE_INIT_STAGE0_PMSG_EVIDENCE="${NATIVE_INIT_STAGE0_PMSG_EVIDENCE:-0}"
NATIVE_INIT_STAGE0_EXPLICIT_DEV="${NATIVE_INIT_STAGE0_EXPLICIT_DEV:-0}"
if [ -z "${STAGE0_DWELL_SECONDS+x}" ]; then
    if [ "$NATIVE_INIT_STAGE0_POLL_HANDOFF" = "1" ]; then
        STAGE0_DWELL_SECONDS=10
    elif [ "$NATIVE_INIT_STAGE0_DWELL_HANDOFF" = "1" ]; then
        STAGE0_DWELL_SECONDS=3
    else
        STAGE0_DWELL_SECONDS=20
    fi
fi
BUILD_NUMBER="${BUILD_NUMBER:-14739656}"
BAZEL_TARGET="${BAZEL_TARGET:-//common:kernel_aarch64_dist}"
KLEAF_EXTRA_DEFCONFIG_FRAGMENT="${KLEAF_EXTRA_DEFCONFIG_FRAGMENT:-}"
KLEAF_EXTRA_GIT_PROJECTS="${KLEAF_EXTRA_GIT_PROJECTS:-}"
RUN_KLEAF_BUILD="${RUN_KLEAF_BUILD:-1}"
KLEAF_DIST_DIR="${KLEAF_DIST_DIR:-$OUTPUT_DIR/kleaf-dist}"
KLEAF_LOG="$OUTPUT_DIR/kleaf-build.log"
BOOT_CMDLINE_APPEND="${BOOT_CMDLINE_APPEND:-rdinit=/expose-init init=/expose-init expose.probe=$PROBE_TAG panic=30}"
PIXEL_EXPECTED_FASTBOOT_PRODUCT="${PIXEL_EXPECTED_FASTBOOT_PRODUCT:-mustang}"
ARTIFACT_KIND="${ARTIFACT_KIND:-common_gki_comparison_not_tensor_device_kernel}"
ARTIFACT_LIMITATION="${ARTIFACT_LIMITATION:-This image uses the public Android common/GKI CP1A-matching kernel source, not a proven Pixel 10 Pro XL Tensor device-kernel source tree.}"
KLEAF_FRAGMENT_DIR="$CHECKOUT_DIR/expose/llp0116/$LABEL_SAFE"
KLEAF_FRAGMENT_FILE="$KLEAF_FRAGMENT_DIR/pixel_builtin_initramfs_defconfig"
KLEAF_FRAGMENT_LABEL="//expose/llp0116/$LABEL_SAFE:pixel_builtin_initramfs_defconfig"
NATIVE_INIT_BUILD_DIR="$OUTPUT_DIR/native-init"
NATIVE_INIT_BINARY="$NATIVE_INIT_BUILD_DIR/expose-init"
BUILTIN_INITRAMFS_MANIFEST="$OUTPUT_DIR/builtin-initramfs.manifest"
BUILD_LOG="$OUTPUT_DIR/build.log"
MANIFEST="$OUTPUT_DIR/manifest.txt"
INPUTS="$OUTPUT_DIR/inputs.txt"
OUTPUT_BOOT_IMAGE="$OUTPUT_DIR/boot.img"
OUTPUT_SHA_FILE="$OUTPUT_DIR/boot.img.sha256"
INSPECTION_DIR="$OUTPUT_DIR/kernel-inspection"
REPACK_TMP_PARENT="${TMPDIR:-/tmp}"

require_command "$AARCH64_CC"
stage0_mode_count=0
for stage0_mode in "$NATIVE_INIT_STAGE0_DWELL_HANDOFF" "$NATIVE_INIT_STAGE0_POLL_HANDOFF"; do
    if [ "$stage0_mode" = "1" ]; then
        stage0_mode_count=$((stage0_mode_count + 1))
    fi
done
if [ "$stage0_mode_count" -gt 1 ]; then
    echo "ERROR: NATIVE_INIT_STAGE0_DWELL_HANDOFF and NATIVE_INIT_STAGE0_POLL_HANDOFF are mutually exclusive" >&2
    exit 1
fi
require_dir "$CHECKOUT_DIR"
require_file "$CHECKOUT_DIR/tools/bazel"
require_file "$NATIVE_INIT_SOURCE"
require_file "$STOCK_BOOT_IMAGE"
if [ -n "$KLEAF_EXTRA_DEFCONFIG_FRAGMENT" ]; then
    case "$KLEAF_EXTRA_DEFCONFIG_FRAGMENT" in
        /*) ;;
        *) KLEAF_EXTRA_DEFCONFIG_FRAGMENT="$CHECKOUT_DIR/$KLEAF_EXTRA_DEFCONFIG_FRAGMENT" ;;
    esac
    require_file "$KLEAF_EXTRA_DEFCONFIG_FRAGMENT"
fi

if [ "$(realpath -m "$OUTPUT_BOOT_IMAGE")" = "$(realpath "$STOCK_BOOT_IMAGE")" ]; then
    echo "ERROR: Output boot.img would overwrite stock input." >&2
    exit 1
fi

EXPOSE_BUILD_ROOT="$(realpath "$EXPOSE_BUILD_ROOT")"
CHECKOUT_DIR="$(realpath "$CHECKOUT_DIR")"
STOCK_BOOT_IMAGE="$(realpath "$STOCK_BOOT_IMAGE")"
if [ -n "$KLEAF_EXTRA_DEFCONFIG_FRAGMENT" ]; then
    KLEAF_EXTRA_DEFCONFIG_FRAGMENT="$(realpath "$KLEAF_EXTRA_DEFCONFIG_FRAGMENT")"
fi
OUTPUT_DIR="$(realpath -m "$OUTPUT_DIR")"
INITRAMFS_ROOT="$(realpath -m "$INITRAMFS_ROOT")"
KLEAF_DIST_DIR="$(realpath -m "$KLEAF_DIST_DIR")"
NATIVE_INIT_SOURCE="$(realpath "$NATIVE_INIT_SOURCE")"
export PATH="$EXPOSE_BUILD_ROOT/tools/bin:$EXPOSE_BUILD_ROOT/tools:$PATH"

initramfs_root_allowed=0
IFS=: read -r -a initramfs_allowed_prefixes <<<"$INITRAMFS_ROOT_ALLOWED_PREFIXES"
for initramfs_allowed_prefix in "${initramfs_allowed_prefixes[@]}"; do
    if [ -z "$initramfs_allowed_prefix" ]; then
        continue
    fi
    initramfs_allowed_prefix="$(realpath -m "$initramfs_allowed_prefix")"
    case "$INITRAMFS_ROOT" in
        "$initramfs_allowed_prefix"*/root)
            initramfs_root_allowed=1
            break
            ;;
    esac
done
if [ "$initramfs_root_allowed" -ne 1 ]; then
    echo "ERROR: Refusing to recreate INITRAMFS_ROOT outside allowed prefixes: $INITRAMFS_ROOT" >&2
    echo "Allowed prefixes: $INITRAMFS_ROOT_ALLOWED_PREFIXES" >&2
    exit 1
fi

mkdir -p "$OUTPUT_DIR" "$NATIVE_INIT_BUILD_DIR"
: >"$BUILD_LOG"
exec > >(tee -a "$BUILD_LOG") 2>&1
trap 'echo "ERROR: Pixel built-in initramfs probe build failed at line $LINENO" >&2' ERR

ensure_avbtool

TMP_DIR="$(mktemp -d "$REPACK_TMP_PARENT/expose-pixel10xl-builtin-boot.XXXXXX")"
cleanup() {
    if [ "${KEEP_WORK:-0}" = "1" ]; then
        echo "Keeping work directory: $TMP_DIR"
    else
        rm -rf "$TMP_DIR"
    fi
}
trap cleanup EXIT
trap 'echo "ERROR: Pixel built-in initramfs probe build failed at line $LINENO" >&2' ERR

UNPACK_DIR="$TMP_DIR/unpack"
VERIFY_DIR="$TMP_DIR/verify"
AVB_INFO_FILE="$TMP_DIR/stock-avb-info.txt"
OUTPUT_AVB_INFO_FILE="$TMP_DIR/output-avb-info.txt"
AVB_PROPS_FILE="$TMP_DIR/stock-avb-props.tsv"
MKBOOTIMG_ARGS_FILE="$TMP_DIR/mkbootimg.args"
VERIFY_ARGS_FILE="$TMP_DIR/verify-mkbootimg.args"
mkdir -p "$UNPACK_DIR" "$VERIFY_DIR"

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
REPO_COMMIT="$(git -C "$REPO_ROOT" rev-parse HEAD 2>/dev/null || echo unknown)"
REPO_DIRTY="unknown"
if git -C "$REPO_ROOT" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    if git -C "$REPO_ROOT" diff-index --quiet HEAD --; then
        REPO_DIRTY="no"
    else
        REPO_DIRTY="yes"
    fi
fi

COMMON_HEAD="$(git -C "$CHECKOUT_DIR/common" rev-parse HEAD)"
COMMON_DESCRIBE="$(git -C "$CHECKOUT_DIR/common" describe --tags --dirty --always 2>/dev/null || echo unknown)"
STOCK_SHA256="$(sha256_file "$STOCK_BOOT_IMAGE")"
STOCK_SIZE="$(stat -c '%s' "$STOCK_BOOT_IMAGE")"

echo "Pixel 10 Pro XL common/GKI built-in initramfs boot probe build"
echo "  label:       $LABEL"
echo "  artifact:    $ARTIFACT_KIND"
echo "  stock_boot:  $STOCK_BOOT_IMAGE"
echo "  output_dir:  $OUTPUT_DIR"
echo "  checkout:    $CHECKOUT_DIR"
echo "  common_head: $COMMON_HEAD"
echo "  probe_tag:   $PROBE_TAG"
echo

echo "Building native /expose-init"
declare -a AARCH64_CFLAGS=(
    -static
    -Os
    -s
    -Wall
    -Wextra
    "-DEXPOSE_INIT_TAG=\"$PROBE_TAG\""
)
if [ "$NATIVE_INIT_STAGE0_DWELL_HANDOFF" = "1" ]; then
    AARCH64_CFLAGS+=(-DEXPOSE_ENABLE_STAGE0_DWELL_HANDOFF=1 "-DEXPOSE_STAGE0_DWELL_SECONDS=$STAGE0_DWELL_SECONDS")
fi
if [ "$NATIVE_INIT_STAGE0_POLL_HANDOFF" = "1" ]; then
    AARCH64_CFLAGS+=(-DEXPOSE_ENABLE_STAGE0_POLL_HANDOFF=1 "-DEXPOSE_STAGE0_DWELL_SECONDS=$STAGE0_DWELL_SECONDS")
fi
if [ "$NATIVE_INIT_STAGE0_PMSG_EVIDENCE" = "1" ]; then
    AARCH64_CFLAGS+=(-DEXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE=1)
fi
if [ "$NATIVE_INIT_STAGE0_EXPLICIT_DEV" = "1" ]; then
    AARCH64_CFLAGS+=(-DEXPOSE_ENABLE_STAGE0_EXPLICIT_DEV=1)
fi
"$AARCH64_CC" "${AARCH64_CFLAGS[@]}" -o "$NATIVE_INIT_BINARY" "$NATIVE_INIT_SOURCE"
file "$NATIVE_INIT_BINARY" | tee "$NATIVE_INIT_BUILD_DIR/expose-init.file.txt"
if ! file "$NATIVE_INIT_BINARY" | grep -q 'ARM aarch64'; then
    echo "ERROR: Native init is not an AArch64 binary: $NATIVE_INIT_BINARY" >&2
    exit 1
fi
if ! file "$NATIVE_INIT_BINARY" | grep -q 'statically linked'; then
    echo "ERROR: Native init is not statically linked: $NATIVE_INIT_BINARY" >&2
    exit 1
fi
sha256sum "$NATIVE_INIT_BINARY" >"$NATIVE_INIT_BUILD_DIR/expose-init.sha256"
NATIVE_INIT_SHA256="$(sha256_file "$NATIVE_INIT_BINARY")"
NATIVE_INIT_SIZE="$(stat -c '%s' "$NATIVE_INIT_BINARY")"

{
    echo "probe_tag=$PROBE_TAG"
    echo "native_init_source=$NATIVE_INIT_SOURCE"
    echo "native_init_source_sha256=$(sha256_file "$NATIVE_INIT_SOURCE")"
    echo "native_init_stage0_dwell_handoff=$NATIVE_INIT_STAGE0_DWELL_HANDOFF"
    echo "native_init_stage0_poll_handoff=$NATIVE_INIT_STAGE0_POLL_HANDOFF"
    echo "native_init_stage0_pmsg_evidence=$NATIVE_INIT_STAGE0_PMSG_EVIDENCE"
    if [ "$NATIVE_INIT_STAGE0_PMSG_EVIDENCE" = "1" ]; then
        echo "native_init_stage0_pmsg_mode=sparse-markers"
    fi
    echo "native_init_stage0_explicit_dev=$NATIVE_INIT_STAGE0_EXPLICIT_DEV"
    echo "stage0_dwell_seconds=$STAGE0_DWELL_SECONDS"
    echo "aarch64_cc=$AARCH64_CC"
    printf 'aarch64_cflags='
    printf ' %q' "${AARCH64_CFLAGS[@]}"
    printf '\n'
    echo "native_init_binary=$NATIVE_INIT_BINARY"
    echo "native_init_sha256=$NATIVE_INIT_SHA256"
    echo "native_init_size_bytes=$NATIVE_INIT_SIZE"
} >"$NATIVE_INIT_BUILD_DIR/inputs.txt"

echo "Assembling built-in initramfs root: $INITRAMFS_ROOT"
rm -rf "$INITRAMFS_ROOT"
mkdir -p "$INITRAMFS_ROOT/dev" "$INITRAMFS_ROOT/proc" "$INITRAMFS_ROOT/sys"
install -m 0755 "$NATIVE_INIT_BINARY" "$INITRAMFS_ROOT/expose-init"
find "$INITRAMFS_ROOT" -maxdepth 3 -printf '%M %u %g %s %p -> %l\n' |
    sort >"$OUTPUT_DIR/initramfs-root-tree.txt"
sha256sum "$INITRAMFS_ROOT/expose-init" >"$OUTPUT_DIR/initramfs-expose-init.sha256"

{
    echo "builtin_initramfs_manifest_version=1"
    echo "builtin_initramfs_dir=<normalized>"
    echo "artifact_kind=$ARTIFACT_KIND"
    find "$INITRAMFS_ROOT" -printf '%M\t%s\t%P -> %l\n' | sort
    while IFS= read -r -d '' rel_path; do
        file_path="$INITRAMFS_ROOT/$rel_path"
        printf '%s  %s\n' "$(sha256_file "$file_path")" "$rel_path"
    done < <(cd "$INITRAMFS_ROOT" && find . -type f -printf '%P\0' | sort -z)
} >"$BUILTIN_INITRAMFS_MANIFEST"
BUILTIN_INITRAMFS_MANIFEST_SHA256="$(sha256_file "$BUILTIN_INITRAMFS_MANIFEST")"

echo "Creating Kleaf defconfig fragment: $KLEAF_FRAGMENT_FILE"
mkdir -p "$KLEAF_FRAGMENT_DIR"
cat >"$KLEAF_FRAGMENT_DIR/BUILD.bazel" <<'EOF'
package(default_visibility = ["//visibility:public"])

exports_files([
    "pixel_builtin_initramfs_defconfig",
])
EOF
INITRAMFS_ROOT_ESCAPED="$(escape_kconfig_string "$INITRAMFS_ROOT")"
cat >"$KLEAF_FRAGMENT_FILE" <<EOF
CONFIG_BLK_DEV_INITRD=y
CONFIG_INITRAMFS_SOURCE="$INITRAMFS_ROOT_ESCAPED"
CONFIG_INITRAMFS_ROOT_UID=0
CONFIG_INITRAMFS_ROOT_GID=0
EOF
if [ -n "$KLEAF_EXTRA_DEFCONFIG_FRAGMENT" ]; then
    {
        echo
        echo "# Appended from $KLEAF_EXTRA_DEFCONFIG_FRAGMENT"
        cat "$KLEAF_EXTRA_DEFCONFIG_FRAGMENT"
    } >>"$KLEAF_FRAGMENT_FILE"
fi

if [ "$RUN_KLEAF_BUILD" = "1" ]; then
    echo "Running stamped Kleaf common/GKI build with built-in initramfs"
    echo "  target:              $BAZEL_TARGET"
    echo "  defconfig_fragment:  $KLEAF_FRAGMENT_LABEL"
    if [ -n "$KLEAF_EXTRA_DEFCONFIG_FRAGMENT" ]; then
        echo "  extra_fragment:      $KLEAF_EXTRA_DEFCONFIG_FRAGMENT"
    fi
    if [ -n "$KLEAF_EXTRA_GIT_PROJECTS" ]; then
        echo "  extra_git_projects:  $KLEAF_EXTRA_GIT_PROJECTS"
    fi
    echo "  dist:                $KLEAF_DIST_DIR"
    mkdir -p "$KLEAF_DIST_DIR"
    (
        declare -a bazel_args=(run --config=stamp)
        for extra_git_project in $KLEAF_EXTRA_GIT_PROJECTS; do
            bazel_args+=(--extra_git_project "$extra_git_project")
        done
        bazel_args+=(--defconfig_fragment="$KLEAF_FRAGMENT_LABEL" "$BAZEL_TARGET" -- --destdir="$KLEAF_DIST_DIR")
        cd "$CHECKOUT_DIR"
        BUILD_NUMBER="$BUILD_NUMBER" tools/bazel "${bazel_args[@]}"
    ) 2>&1 | tee "$KLEAF_LOG"
fi

KERNEL_IMAGE_LZ4="$KLEAF_DIST_DIR/Image.lz4"
KERNEL_IMAGE="$KLEAF_DIST_DIR/Image"
GKI_INFO="$KLEAF_DIST_DIR/gki-info.txt"
require_file "$KERNEL_IMAGE_LZ4"
require_file "$KERNEL_IMAGE"
require_file "$GKI_INFO"

KERNEL_IMAGE_LZ4_SHA256="$(sha256_file "$KERNEL_IMAGE_LZ4")"
KERNEL_IMAGE_LZ4_SIZE="$(stat -c '%s' "$KERNEL_IMAGE_LZ4")"
KERNEL_IMAGE_SHA256="$(sha256_file "$KERNEL_IMAGE")"
KERNEL_IMAGE_SIZE="$(stat -c '%s' "$KERNEL_IMAGE")"
KERNEL_RELEASE="$(awk -F= '$1 == "kernel_release" { print $2; exit }' "$GKI_INFO")"
KLEAF_BOOT_IMAGE_SHA256=""
KLEAF_BOOT_IMAGE_SIZE=""
if [ -f "$KLEAF_DIST_DIR/boot.img" ]; then
    KLEAF_BOOT_IMAGE_SHA256="$(sha256_file "$KLEAF_DIST_DIR/boot.img")"
    KLEAF_BOOT_IMAGE_SIZE="$(stat -c '%s' "$KLEAF_DIST_DIR/boot.img")"
fi

echo "Reading stock AVB footer metadata"
"${AVBTOOL[@]}" info_image --image "$STOCK_BOOT_IMAGE" >"$AVB_INFO_FILE"

PARTITION_SIZE="$(parse_avb_value "Image size" "$AVB_INFO_FILE" | awk '{ print $1 }')"
ORIGINAL_IMAGE_SIZE="$(parse_avb_value "Original image size" "$AVB_INFO_FILE" | awk '{ print $1 }')"
ROLLBACK_INDEX="$(parse_avb_value "Rollback Index" "$AVB_INFO_FILE" | awk '{ print $1 }')"
SALT="$(sed -n 's/^      Salt: *//p' "$AVB_INFO_FILE" | head -1)"
PARTITION_NAME="$(sed -n 's/^      Partition Name: *//p' "$AVB_INFO_FILE" | head -1)"
sed -n "s/^    Prop: \\([^ ][^ ]*\\) -> '\\(.*\\)'$/\\1\t\\2/p" "$AVB_INFO_FILE" >"$AVB_PROPS_FILE"

if [ -z "$PARTITION_SIZE" ] || [ -z "$ORIGINAL_IMAGE_SIZE" ] || [ -z "$ROLLBACK_INDEX" ] || [ -z "$SALT" ] || [ -z "$PARTITION_NAME" ]; then
    echo "ERROR: Could not parse required AVB footer metadata from $STOCK_BOOT_IMAGE" >&2
    exit 1
fi

if [ "$PARTITION_SIZE" != "$STOCK_SIZE" ]; then
    echo "ERROR: AVB partition size ($PARTITION_SIZE) does not match stock image size ($STOCK_SIZE)." >&2
    exit 1
fi

echo "Unpacking stock boot image"
unpack_bootimg --boot_img "$STOCK_BOOT_IMAGE" --out "$UNPACK_DIR" --format=mkbootimg -0 >"$MKBOOTIMG_ARGS_FILE"

declare -a MKBOOTIMG_ARGS=()
while IFS= read -r -d '' arg; do
    MKBOOTIMG_ARGS+=("$arg")
done <"$MKBOOTIMG_ARGS_FILE"
ORIGINAL_MKBOOTIMG_ARGS=("${MKBOOTIMG_ARGS[@]}")

set_mkbootimg_arg --kernel "$KERNEL_IMAGE_LZ4"
if [ -n "$BOOT_CMDLINE_APPEND" ]; then
    existing_cmdline_token="$(arg_token --cmdline "${MKBOOTIMG_ARGS[@]}")"
    existing_cmdline="${existing_cmdline_token#*:}"
    if [ "$existing_cmdline_token" = "absent:" ] || [ -z "$existing_cmdline" ]; then
        set_mkbootimg_arg --cmdline "$BOOT_CMDLINE_APPEND"
    else
        set_mkbootimg_arg --cmdline "$existing_cmdline $BOOT_CMDLINE_APPEND"
    fi
fi
set_mkbootimg_arg --output "$OUTPUT_BOOT_IMAGE"

echo "Repacking CP1A stock boot.img container with common/GKI built-in-initramfs kernel"
printf '  mkbootimg'
print_shell_args "${MKBOOTIMG_ARGS[@]}"
mkbootimg "${MKBOOTIMG_ARGS[@]}"

declare -a AVB_FOOTER_ARGS=(
    add_hash_footer
    --image "$OUTPUT_BOOT_IMAGE"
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

echo "Verifying final boot image metadata"
unpack_bootimg --boot_img "$OUTPUT_BOOT_IMAGE" --out "$VERIFY_DIR" --format=mkbootimg -0 >"$VERIFY_ARGS_FILE"
"${AVBTOOL[@]}" info_image --image "$OUTPUT_BOOT_IMAGE" >"$OUTPUT_AVB_INFO_FILE"

declare -a VERIFY_MKBOOTIMG_ARGS=()
while IFS= read -r -d '' arg; do
    VERIFY_MKBOOTIMG_ARGS+=("$arg")
done <"$VERIFY_ARGS_FILE"

OUTPUT_SHA256="$(sha256_file "$OUTPUT_BOOT_IMAGE")"
OUTPUT_SIZE="$(stat -c '%s' "$OUTPUT_BOOT_IMAGE")"
sha256sum "$OUTPUT_BOOT_IMAGE" >"$OUTPUT_SHA_FILE"

if [ "$OUTPUT_SIZE" != "$STOCK_SIZE" ]; then
    echo "ERROR: Repacked output size ($OUTPUT_SIZE) does not match stock input size ($STOCK_SIZE)." >&2
    exit 1
fi

if [ -x "$SCRIPT_DIR/inspect-android-boot-kernel.sh" ]; then
    echo "Inspecting final boot image"
    "$SCRIPT_DIR/inspect-android-boot-kernel.sh" "$OUTPUT_BOOT_IMAGE" "$INSPECTION_DIR" >"$OUTPUT_DIR/kernel-inspection-summary.txt"
fi

HEADER_KEYS=(--header_version --pagesize --cmdline --os_version --os_patch_level)

{
    echo "script=$SCRIPT_DIR/build-pixel-10-pro-xl-builtin-initramfs-boot-probe.sh"
    echo "label=$LABEL"
    echo "probe_tag=$PROBE_TAG"
    echo "artifact_kind=$ARTIFACT_KIND"
    echo "artifact_limitation=$ARTIFACT_LIMITATION"
    echo "repo_root=$REPO_ROOT"
    echo "repo_commit=$REPO_COMMIT"
    echo "repo_dirty=$REPO_DIRTY"
    echo "host=$(hostname)"
    echo "timestamp_utc=$STAMP"
    echo "stock_boot_image=$STOCK_BOOT_IMAGE"
    echo "stock_boot_image_sha256=$STOCK_SHA256"
    echo "stock_boot_image_size_bytes=$STOCK_SIZE"
    echo "checkout_dir=$CHECKOUT_DIR"
    echo "common_head=$COMMON_HEAD"
    echo "common_describe=$COMMON_DESCRIBE"
    echo "kleaf_fragment_label=$KLEAF_FRAGMENT_LABEL"
    echo "kleaf_fragment_file=$KLEAF_FRAGMENT_FILE"
    echo "build_number=$BUILD_NUMBER"
    echo "bazel_target=$BAZEL_TARGET"
    echo "kleaf_extra_defconfig_fragment=$KLEAF_EXTRA_DEFCONFIG_FRAGMENT"
    echo "kleaf_extra_git_projects=$KLEAF_EXTRA_GIT_PROJECTS"
    echo "run_kleaf_build=$RUN_KLEAF_BUILD"
    echo "kleaf_dist_dir=$KLEAF_DIST_DIR"
    echo "kleaf_log=$KLEAF_LOG"
    echo "native_init_source=$NATIVE_INIT_SOURCE"
    echo "native_init_stage0_dwell_handoff=$NATIVE_INIT_STAGE0_DWELL_HANDOFF"
    echo "native_init_stage0_poll_handoff=$NATIVE_INIT_STAGE0_POLL_HANDOFF"
    echo "native_init_stage0_pmsg_evidence=$NATIVE_INIT_STAGE0_PMSG_EVIDENCE"
    echo "native_init_stage0_explicit_dev=$NATIVE_INIT_STAGE0_EXPLICIT_DEV"
    echo "stage0_dwell_seconds=$STAGE0_DWELL_SECONDS"
    echo "native_init_binary=$NATIVE_INIT_BINARY"
    echo "native_init_sha256=$NATIVE_INIT_SHA256"
    echo "builtin_initramfs_root=$INITRAMFS_ROOT"
    echo "builtin_initramfs_root_allowed_prefixes=$INITRAMFS_ROOT_ALLOWED_PREFIXES"
    echo "builtin_initramfs_manifest=$BUILTIN_INITRAMFS_MANIFEST"
    echo "builtin_initramfs_manifest_sha256=$BUILTIN_INITRAMFS_MANIFEST_SHA256"
    echo "boot_cmdline_append=$BOOT_CMDLINE_APPEND"
    echo "aarch64_cc=$AARCH64_CC"
    printf 'aarch64_cflags='
    printf ' %q' "${AARCH64_CFLAGS[@]}"
    printf '\n'
    echo "unpack_bootimg=$(command -v unpack_bootimg)"
    echo "mkbootimg=$(command -v mkbootimg)"
    echo "avbtool=$AVBTOOL_DESC"
} >"$INPUTS"

{
    echo "probe_label=$LABEL"
    echo "probe_tag=$PROBE_TAG"
    echo "artifact_kind=$ARTIFACT_KIND"
    echo "artifact_limitation=$ARTIFACT_LIMITATION"
    echo "build_timestamp_utc=$STAMP"
    echo "repo_commit=$REPO_COMMIT"
    echo "repo_dirty=$REPO_DIRTY"
    echo "linux_host_name=$(hostname)"
    echo "stock_input_image_path=$STOCK_BOOT_IMAGE"
    echo "stock_input_sha256=$STOCK_SHA256"
    echo "stock_input_size_bytes=$STOCK_SIZE"
    echo "common_kernel_checkout=$CHECKOUT_DIR"
    echo "common_kernel_head=$COMMON_HEAD"
    echo "common_kernel_describe=$COMMON_DESCRIBE"
    echo "replacement_kernel_path=$KERNEL_IMAGE_LZ4"
    echo "replacement_kernel_sha256=$KERNEL_IMAGE_LZ4_SHA256"
    echo "replacement_kernel_size_bytes=$KERNEL_IMAGE_LZ4_SIZE"
    echo "replacement_kernel_uncompressed_path=$KERNEL_IMAGE"
    echo "replacement_kernel_uncompressed_sha256=$KERNEL_IMAGE_SHA256"
    echo "replacement_kernel_uncompressed_size_bytes=$KERNEL_IMAGE_SIZE"
    echo "replacement_kernel_release=$KERNEL_RELEASE"
    echo "kleaf_boot_image_sha256=$KLEAF_BOOT_IMAGE_SHA256"
    echo "kleaf_boot_image_size_bytes=$KLEAF_BOOT_IMAGE_SIZE"
    echo "native_init_source=$NATIVE_INIT_SOURCE"
    echo "native_init_stage0_dwell_handoff=$NATIVE_INIT_STAGE0_DWELL_HANDOFF"
    echo "native_init_stage0_poll_handoff=$NATIVE_INIT_STAGE0_POLL_HANDOFF"
    echo "native_init_stage0_pmsg_evidence=$NATIVE_INIT_STAGE0_PMSG_EVIDENCE"
    echo "native_init_stage0_explicit_dev=$NATIVE_INIT_STAGE0_EXPLICIT_DEV"
    echo "stage0_dwell_seconds=$STAGE0_DWELL_SECONDS"
    echo "native_init_binary=$NATIVE_INIT_BINARY"
    echo "native_init_sha256=$NATIVE_INIT_SHA256"
    echo "native_init_size_bytes=$NATIVE_INIT_SIZE"
    echo "builtin_initramfs_root=$INITRAMFS_ROOT"
    echo "builtin_initramfs_manifest=$BUILTIN_INITRAMFS_MANIFEST"
    echo "builtin_initramfs_manifest_sha256=$BUILTIN_INITRAMFS_MANIFEST_SHA256"
    echo "kleaf_defconfig_fragment=$KLEAF_FRAGMENT_FILE"
    echo "kleaf_defconfig_fragment_label=$KLEAF_FRAGMENT_LABEL"
    echo "kleaf_extra_defconfig_fragment=$KLEAF_EXTRA_DEFCONFIG_FRAGMENT"
    echo "kleaf_extra_git_projects=$KLEAF_EXTRA_GIT_PROJECTS"
    echo "boot_cmdline_append=$BOOT_CMDLINE_APPEND"
    echo "output_boot_image_path=$OUTPUT_BOOT_IMAGE"
    echo "output_boot_image_sha256=$OUTPUT_SHA256"
    echo "output_boot_image_size_bytes=$OUTPUT_SIZE"
    echo "boot_img_sha256_file=$OUTPUT_SHA_FILE"
    echo "build_log=$BUILD_LOG"
    echo "kleaf_log=$KLEAF_LOG"
    echo "inputs=$INPUTS"
    echo "kernel_inspection_summary=$OUTPUT_DIR/kernel-inspection-summary.txt"
    echo "partition_name=$PARTITION_NAME"
    echo "partition_size=$PARTITION_SIZE"
    echo "stock_original_image_size=$ORIGINAL_IMAGE_SIZE"
    echo "rollback_index=$ROLLBACK_INDEX"
    echo "salt=$SALT"
    echo "expected_success_condition=fastboot boot OKAY; adb returns; sys.boot_completed=1; /proc/version shows replacement_kernel_release; logcat/logcat -L contains EXPOSE-BUILTIN-NATIVE-INIT or EXPOSE-STAGE0 entered and handoff markers"
    echo "risk_note=No persistent partitions are written by this artifact. Do not flash it. Treat a failed Android return as a boot-chain result to inspect from fastboot before retry."
    echo "suggested_fastboot_command=EXPECTED_FASTBOOT_PRODUCT=$PIXEL_EXPECTED_FASTBOOT_PRODUCT $SCRIPT_DIR/fastboot-boot-pixel-10-pro-xl-probe.sh $OUTPUT_BOOT_IMAGE"
    echo "suggested_evidence_command=PROBE_LABEL=$LABEL PROBE_BOOT_IMAGE=$OUTPUT_BOOT_IMAGE $SCRIPT_DIR/collect-pixel-10-pro-xl-probe-evidence.sh"
    echo
    echo "[boot_header_fields]"
    for key in "${HEADER_KEYS[@]}"; do
        input_token="$(arg_token "$key" "${ORIGINAL_MKBOOTIMG_ARGS[@]}")"
        output_token="$(arg_token "$key" "${VERIFY_MKBOOTIMG_ARGS[@]}")"
        echo "output_${key#--}=$(arg_value_for_manifest "$output_token")"
        echo "source_${key#--}=$(arg_value_for_manifest "$input_token")"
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
echo "Created Pixel common/GKI built-in initramfs boot probe artifact:"
echo "  label=$LABEL"
echo "  output_dir=$OUTPUT_DIR"
echo "  boot_img=$OUTPUT_BOOT_IMAGE"
echo "  boot_img_sha256=$OUTPUT_SHA256"
echo "  manifest=$MANIFEST"
echo "  inputs=$INPUTS"
echo "  build_log=$BUILD_LOG"
echo "  kleaf_log=$KLEAF_LOG"
echo "  builtin_initramfs_manifest=$BUILTIN_INITRAMFS_MANIFEST"
echo "  kernel_inspection_summary=$OUTPUT_DIR/kernel-inspection-summary.txt"
