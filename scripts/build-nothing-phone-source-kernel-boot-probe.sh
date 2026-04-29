#!/bin/bash
# Expose OS - Nothing Phone (4a) Pro source-kernel temporary boot probe builder
# @ref LLP 0114#m5-controlled-kernel-delta - after M5 proved a real source delta can boot, kernel probes need a repeatable artifact builder instead of ad hoc remote shell blocks
# @ref LLP 0114#artifact-handoff - cross-machine probes travel as a small self-describing artifact directory
# @ref LLP 0114#m6-early-userspace-init_boot-gate - a boot.img ramdisk override is the reversible test before any init_boot write
# @ref LLP 0114#m7-built-in-initramfs-probe - built-in initramfs tests early userspace without flashing init_boot

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage:
  LABEL=bootimg-m5-prinfo-002 \
  KERNEL_BASE_DIR=$HOME/expose-build/kernel/android-common-6.6-2025-07_r10 \
  KERNEL_CONFIG=$HOME/expose-build/kernel/out/android-common-6.6-2025-07_r10-bootimg-sigprotect-off-001/.config \
  ABI_SYMLIST=$HOME/expose-build/kernel/out/android-common-6.6-2025-07_r10-bootimg-sigprotect-off-001/abi_symbollist.raw \
  CLANG_DIR=$HOME/expose-build/prebuilts/clang/host/linux-x86/clang-prebuilts-11368308/clang-r510928 \
  PRINFO_MARKER=expose.m5.prinfo.002 \
  KBUILD_BUILD_HOST=expose-m5-prinfo2 \
  scripts/build-nothing-phone-source-kernel-boot-probe.sh /path/to/stock-boot.img /path/to/output-dir

Required arguments:
  /path/to/stock-boot.img   Explicit stock Nothing Phone boot.img input.
  /path/to/output-dir       Explicit handoff directory to create/update.

Required environment:
  KERNEL_BASE_DIR            Git checkout that owns the Android common kernel source.
  KERNEL_CONFIG              Seed .config to copy into the build output directory.

Important optional environment:
  ABI_SYMLIST                abi_symbollist.raw to copy beside .config when the config references it.
  CLANG_DIR                  Clang prebuilt root; its bin/ is prepended to PATH.
  AVBTOOL_PY                 AOSP avbtool.py. Defaults to $EXPOSE_BUILD_ROOT/tools/avbtool.py.
  KERNEL_COMMIT              Commit/ref for the detached worktree. Defaults to KERNEL_BASE_DIR HEAD.
  KERNEL_WORKTREE            Worktree path. Defaults under $EXPOSE_BUILD_ROOT/kernel/worktrees/.
  KERNEL_OUT                 O= output path. Defaults under $EXPOSE_BUILD_ROOT/kernel/out/.
  PRINFO_MARKER              If set, inserts a pr_info marker after the stock linux_banner notice.
  KERNEL_PATCH_FILE          Optional git-apply patch to apply after the pr_info marker.
  SYSTEM_TRUSTED_KEYS        Optional PEM certificate bundle for CONFIG_SYSTEM_TRUSTED_KEYS.
  BOOT_RAMDISK_IMAGE         Optional ramdisk image to place in the repacked boot.img.
  BUILTIN_INITRAMFS_DIR      Optional directory to embed via CONFIG_INITRAMFS_SOURCE.
  BOOT_CMDLINE_APPEND        Optional token string appended to stock boot.img cmdline.
  BOOT_CMDLINE_OVERRIDE      Optional full replacement for boot.img cmdline.
  DISABLE_MODULE_SIG_PROTECT Defaults to 1; set to 0 to preserve CONFIG_MODULE_SIG_PROTECT.
  KBUILD_BUILD_USER          Defaults to kleaf.
  KBUILD_BUILD_HOST          Defaults to the probe label.
  KBUILD_BUILD_TIMESTAMP     Defaults to Sat Aug 16 00:04:49 UTC 2025.

The output directory receives:
  boot.img
  manifest.txt
  boot.img.sha256
  build.log
  inputs.txt
  kernel-source.diff
  builtin-initramfs.manifest (when BUILTIN_INITRAMFS_DIR is set)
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
ERROR: avbtool is required for footer-aware Nothing boot-image repacking.
Install avbtool or set AVBTOOL_PY to an official AOSP avbtool.py.
EOF
    exit 1
}

insert_prinfo_marker() {
    local marker="$1"
    local target="$2"

    MARKER="$marker" perl -0pi -e '
        BEGIN {
            our $count = 0;
            our $marker = $ENV{"MARKER"};
            die "marker must not contain a newline\n" if $marker =~ /\n/;
            $marker =~ s/\\/\\\\/g;
            $marker =~ s/"/\\"/g;
            our $needle = "\tpr_notice(\"%s\", linux_banner);\n";
            our $replacement = $needle . "\tpr_info(\"$marker: start_kernel reached controlled delta\\n\");\n";
        }
        our ($count, $needle, $replacement);
        $count += s/\Q$needle\E/$replacement/;
        END {
            die "expected exactly one linux_banner insertion point, found $count\n" unless $count == 1;
        }
    ' "$target"
}

if [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ]; then
    usage
    exit 0
fi

if [ "$#" -ne 2 ]; then
    usage
    exit 1
fi

INPUT_BOOT_IMAGE_ARG="$1"
OUT_DIR_ARG="$2"

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
export PATH="$EXPOSE_BUILD_ROOT/tools/bin:$EXPOSE_BUILD_ROOT/tools:$PATH"

require_command awk
require_command date
require_command git
require_command hostname
require_command make
require_command mkbootimg
require_command mktemp
require_command perl
require_command realpath
require_command sed
require_command sha256sum
require_command stat
require_command tee
require_command unpack_bootimg

require_file "$INPUT_BOOT_IMAGE_ARG"
require_dir "${KERNEL_BASE_DIR:-}"
require_file "${KERNEL_CONFIG:-}"

if [ -n "${ABI_SYMLIST:-}" ]; then
    require_file "$ABI_SYMLIST"
fi

if [ -n "${KERNEL_PATCH_FILE:-}" ]; then
    require_file "$KERNEL_PATCH_FILE"
fi

if [ -n "${SYSTEM_TRUSTED_KEYS:-}" ]; then
    require_file "$SYSTEM_TRUSTED_KEYS"
    require_command openssl
fi

if [ -n "${BOOT_RAMDISK_IMAGE:-}" ]; then
    require_file "$BOOT_RAMDISK_IMAGE"
fi

if [ -n "${BUILTIN_INITRAMFS_DIR:-}" ]; then
    require_dir "$BUILTIN_INITRAMFS_DIR"
    require_command find
    require_command sort
    require_command xargs
fi

if [ -n "${CLANG_DIR:-}" ]; then
    require_dir "$CLANG_DIR"
    require_dir "$CLANG_DIR/bin"
    export PATH="$CLANG_DIR/bin:$PATH"
fi

require_command clang
require_command pahole
require_command python3

mkdir -p "$OUT_DIR_ARG"

INPUT_BOOT_IMAGE="$(realpath "$INPUT_BOOT_IMAGE_ARG")"
OUT_DIR="$(realpath "$OUT_DIR_ARG")"
OUTPUT_BOOT_IMAGE="$OUT_DIR/boot.img"
BUILD_LOG="$OUT_DIR/build.log"
MANIFEST="$OUT_DIR/manifest.txt"
INPUTS="$OUT_DIR/inputs.txt"
OUTPUT_SHA_FILE="$OUT_DIR/boot.img.sha256"
KERNEL_SOURCE_DIFF="$OUT_DIR/kernel-source.diff"
KERNEL_BUILD_LOG="${KERNEL_BUILD_LOG:-$OUT_DIR/kernel-build.log}"
LABEL="${LABEL:-$(basename "$OUT_DIR")}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
REPO_COMMIT="$(git -C "$REPO_ROOT" rev-parse HEAD 2>/dev/null || echo unknown)"
REPO_DIRTY="unknown"
KERNEL_BASE_DIR="$(realpath "$KERNEL_BASE_DIR")"
KERNEL_CONFIG="$(realpath "$KERNEL_CONFIG")"
if [ -n "${SYSTEM_TRUSTED_KEYS:-}" ]; then
    SYSTEM_TRUSTED_KEYS="$(realpath "$SYSTEM_TRUSTED_KEYS")"
fi
if [ -n "${BOOT_RAMDISK_IMAGE:-}" ]; then
    BOOT_RAMDISK_IMAGE="$(realpath "$BOOT_RAMDISK_IMAGE")"
fi
if [ -n "${BUILTIN_INITRAMFS_DIR:-}" ]; then
    BUILTIN_INITRAMFS_DIR="$(realpath "$BUILTIN_INITRAMFS_DIR")"
fi
KERNEL_COMMIT="${KERNEL_COMMIT:-$(git -C "$KERNEL_BASE_DIR" rev-parse HEAD)}"
KERNEL_TREE_SLUG="$(basename "$KERNEL_BASE_DIR")-$LABEL"
KERNEL_WORKTREE="${KERNEL_WORKTREE:-$EXPOSE_BUILD_ROOT/kernel/worktrees/$KERNEL_TREE_SLUG}"
KERNEL_OUT="${KERNEL_OUT:-$EXPOSE_BUILD_ROOT/kernel/out/$KERNEL_TREE_SLUG}"
KERNEL_WORKTREE_PARENT="$(dirname "$KERNEL_WORKTREE")"
KERNEL_OUT_PARENT="$(dirname "$KERNEL_OUT")"
DISABLE_MODULE_SIG_PROTECT="${DISABLE_MODULE_SIG_PROTECT:-1}"
KERNEL_BUILD_USER="${KBUILD_BUILD_USER:-kleaf}"
KERNEL_BUILD_HOST="${KBUILD_BUILD_HOST:-$LABEL}"
KERNEL_BUILD_TIMESTAMP="${KBUILD_BUILD_TIMESTAMP:-Sat Aug 16 00:04:49 UTC 2025}"
MAKE_JOBS="${MAKE_JOBS:-$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 1)}"
SYSTEM_TRUSTED_KEYS_SHA256=""
SYSTEM_TRUSTED_KEYS_X509_FINGERPRINT=""
SYSTEM_TRUSTED_KEYS_SUBJECT=""
BOOT_RAMDISK_SHA256=""
BOOT_RAMDISK_SIZE=""
BUILTIN_INITRAMFS_MANIFEST="$OUT_DIR/builtin-initramfs.manifest"
BUILTIN_INITRAMFS_MANIFEST_SHA256=""

if [ -n "${SYSTEM_TRUSTED_KEYS:-}" ]; then
    SYSTEM_TRUSTED_KEYS_SHA256="$(sha256sum "$SYSTEM_TRUSTED_KEYS" | awk '{ print $1 }')"
    SYSTEM_TRUSTED_KEYS_X509_FINGERPRINT="$(openssl x509 -in "$SYSTEM_TRUSTED_KEYS" -noout -fingerprint -sha256 | sed 's/^[^=]*=//')"
    SYSTEM_TRUSTED_KEYS_SUBJECT="$(openssl x509 -in "$SYSTEM_TRUSTED_KEYS" -noout -subject | sed 's/^subject=//')"
fi

if [ -n "${BOOT_RAMDISK_IMAGE:-}" ]; then
    BOOT_RAMDISK_SHA256="$(sha256sum "$BOOT_RAMDISK_IMAGE" | awk '{ print $1 }')"
    BOOT_RAMDISK_SIZE="$(stat -c '%s' "$BOOT_RAMDISK_IMAGE")"
fi

if [ -n "${BUILTIN_INITRAMFS_DIR:-}" ]; then
    {
        echo "builtin_initramfs_manifest_version=2"
        echo "builtin_initramfs_dir=<normalized>"
        find "$BUILTIN_INITRAMFS_DIR" -printf '%M\t%s\t%P -> %l\n' | sort
        while IFS= read -r -d '' rel_path; do
            file_path="$BUILTIN_INITRAMFS_DIR/$rel_path"
            printf '%s  %s\n' "$(sha256sum "$file_path" | awk '{ print $1 }')" "$rel_path"
        done < <(cd "$BUILTIN_INITRAMFS_DIR" && find . -type f -printf '%P\0' | sort -z)
    } >"$BUILTIN_INITRAMFS_MANIFEST"
    BUILTIN_INITRAMFS_MANIFEST_SHA256="$(sha256sum "$BUILTIN_INITRAMFS_MANIFEST" | awk '{ print $1 }')"
fi

if git -C "$REPO_ROOT" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    if git -C "$REPO_ROOT" diff-index --quiet HEAD --; then
        REPO_DIRTY="no"
    else
        REPO_DIRTY="yes"
    fi
fi

if [ "$(realpath -m "$OUTPUT_BOOT_IMAGE")" = "$INPUT_BOOT_IMAGE" ]; then
    echo "ERROR: Output boot.img would overwrite the input image." >&2
    exit 1
fi

: >"$BUILD_LOG"
exec > >(tee -a "$BUILD_LOG") 2>&1
trap 'echo "ERROR: source-kernel probe build failed at line $LINENO" >&2' ERR

ensure_avbtool

TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/expose-nothing-source-kernel-boot.XXXXXX")"
cleanup() {
    if [ "${KEEP_WORK:-0}" = "1" ]; then
        echo "Keeping work directory: $TMP_DIR"
    else
        rm -rf "$TMP_DIR"
    fi
}
trap cleanup EXIT
trap 'echo "ERROR: source-kernel probe build failed at line $LINENO" >&2' ERR

UNPACK_DIR="$TMP_DIR/unpack"
VERIFY_DIR="$TMP_DIR/verify"
AVB_INFO_FILE="$TMP_DIR/stock-avb-info.txt"
AVB_PROPS_FILE="$TMP_DIR/stock-avb-props.tsv"
MKBOOTIMG_ARGS_FILE="$TMP_DIR/mkbootimg.args"
VERIFY_ARGS_FILE="$TMP_DIR/verify-mkbootimg.args"

mkdir -p "$UNPACK_DIR" "$VERIFY_DIR" "$KERNEL_WORKTREE_PARENT" "$KERNEL_OUT_PARENT"

echo "Nothing Phone source-kernel boot probe build"
echo "  label:          $LABEL"
echo "  stock_boot:     $INPUT_BOOT_IMAGE"
echo "  output_dir:     $OUT_DIR"
echo "  kernel_base:    $KERNEL_BASE_DIR"
echo "  kernel_commit:  $KERNEL_COMMIT"
echo "  kernel_worktree:$KERNEL_WORKTREE"
echo "  kernel_out:     $KERNEL_OUT"
echo "  config_seed:    $KERNEL_CONFIG"
if [ -n "${ABI_SYMLIST:-}" ]; then
    echo "  abi_symbollist: $(realpath "$ABI_SYMLIST")"
fi
if [ -n "${PRINFO_MARKER:-}" ]; then
    echo "  prinfo_marker:  $PRINFO_MARKER"
fi
if [ -n "${KERNEL_PATCH_FILE:-}" ]; then
    echo "  patch_file:     $(realpath "$KERNEL_PATCH_FILE")"
fi
if [ -n "${SYSTEM_TRUSTED_KEYS:-}" ]; then
    echo "  trusted_keys:   $SYSTEM_TRUSTED_KEYS"
    echo "  trusted_keys_sha256: $SYSTEM_TRUSTED_KEYS_SHA256"
    echo "  trusted_keys_x509_sha256: $SYSTEM_TRUSTED_KEYS_X509_FINGERPRINT"
fi
if [ -n "${BOOT_RAMDISK_IMAGE:-}" ]; then
    echo "  boot_ramdisk:   $BOOT_RAMDISK_IMAGE"
    echo "  boot_ramdisk_sha256: $BOOT_RAMDISK_SHA256"
    echo "  boot_ramdisk_size:   $BOOT_RAMDISK_SIZE"
fi
if [ -n "${BUILTIN_INITRAMFS_DIR:-}" ]; then
    echo "  builtin_initramfs: $BUILTIN_INITRAMFS_DIR"
    echo "  builtin_initramfs_manifest: $BUILTIN_INITRAMFS_MANIFEST"
    echo "  builtin_initramfs_manifest_sha256: $BUILTIN_INITRAMFS_MANIFEST_SHA256"
fi
if [ -n "${BOOT_CMDLINE_APPEND:-}" ]; then
    echo "  boot_cmdline_append: $BOOT_CMDLINE_APPEND"
fi
if [ -n "${BOOT_CMDLINE_OVERRIDE:-}" ]; then
    echo "  boot_cmdline_override: $BOOT_CMDLINE_OVERRIDE"
fi
echo "  repo_commit:    $REPO_COMMIT"
echo "  repo_dirty:     $REPO_DIRTY"
echo

if [ ! -e "$KERNEL_WORKTREE/.git" ]; then
    git -C "$KERNEL_BASE_DIR" worktree add --detach "$KERNEL_WORKTREE" "$KERNEL_COMMIT"
fi

git -C "$KERNEL_WORKTREE" reset --hard "$KERNEL_COMMIT" >/dev/null
git -C "$KERNEL_WORKTREE" clean -fdx >/dev/null

if [ -n "${PRINFO_MARKER:-}" ]; then
    echo "Inserting pr_info marker into init/main.c"
    insert_prinfo_marker "$PRINFO_MARKER" "$KERNEL_WORKTREE/init/main.c"
fi

if [ -n "${KERNEL_PATCH_FILE:-}" ]; then
    echo "Applying kernel patch file"
    git -C "$KERNEL_WORKTREE" apply "$(realpath "$KERNEL_PATCH_FILE")"
fi

git -C "$KERNEL_WORKTREE" diff >"$KERNEL_SOURCE_DIFF"

rm -rf "$KERNEL_OUT"
mkdir -p "$KERNEL_OUT"
cp "$KERNEL_CONFIG" "$KERNEL_OUT/.config"
if [ -n "${ABI_SYMLIST:-}" ]; then
    cp "$ABI_SYMLIST" "$KERNEL_OUT/abi_symbollist.raw"
fi

if [ -n "${SYSTEM_TRUSTED_KEYS:-}" ]; then
    "$KERNEL_WORKTREE/scripts/config" --file "$KERNEL_OUT/.config" --set-str SYSTEM_TRUSTED_KEYS "$SYSTEM_TRUSTED_KEYS"
fi

if [ -n "${BUILTIN_INITRAMFS_DIR:-}" ]; then
    "$KERNEL_WORKTREE/scripts/config" --file "$KERNEL_OUT/.config" --enable BLK_DEV_INITRD
    "$KERNEL_WORKTREE/scripts/config" --file "$KERNEL_OUT/.config" --set-str INITRAMFS_SOURCE "$BUILTIN_INITRAMFS_DIR"
    "$KERNEL_WORKTREE/scripts/config" --file "$KERNEL_OUT/.config" --set-val INITRAMFS_ROOT_UID 0
    "$KERNEL_WORKTREE/scripts/config" --file "$KERNEL_OUT/.config" --set-val INITRAMFS_ROOT_GID 0
fi

if [ "$DISABLE_MODULE_SIG_PROTECT" = "1" ]; then
    "$KERNEL_WORKTREE/scripts/config" --file "$KERNEL_OUT/.config" --disable MODULE_SIG_PROTECT
fi

export ARCH=arm64
export LLVM=1
export LLVM_IAS=1
export KCFLAGS="${KCFLAGS:-"-D__ANDROID_COMMON_KERNEL__"}"
export KBUILD_BUILD_USER="$KERNEL_BUILD_USER"
export KBUILD_BUILD_HOST="$KERNEL_BUILD_HOST"
export KBUILD_BUILD_TIMESTAMP="$KERNEL_BUILD_TIMESTAMP"

echo "Preparing kernel config"
make -C "$KERNEL_WORKTREE" O="$KERNEL_OUT" ARCH=arm64 LLVM=1 LLVM_IAS=1 olddefconfig >/dev/null

echo "Kernel config summary:"
grep -E '^(# )?CONFIG_(MODULE_SIG|MODULE_SIG_PROTECT|MODULE_SIG_FORCE|SYSTEM_TRUSTED_KEYS|SYSTEM_TRUSTED_KEYRING|SECONDARY_TRUSTED_KEYRING|BLK_DEV_INITRD|INITRAMFS|TRIM_UNUSED_KSYMS|UNUSED_KSYMS_WHITELIST)' "$KERNEL_OUT/.config" || true
echo

echo "Building kernel image"
make -C "$KERNEL_WORKTREE" O="$KERNEL_OUT" ARCH=arm64 LLVM=1 LLVM_IAS=1 -j"$MAKE_JOBS" >"$KERNEL_BUILD_LOG" 2>&1

KERNEL_IMAGE="$KERNEL_OUT/arch/arm64/boot/Image"
require_file "$KERNEL_IMAGE"

KERNEL_SHA256="$(sha256sum "$KERNEL_IMAGE" | awk '{ print $1 }')"
KERNEL_SIZE="$(stat -c '%s' "$KERNEL_IMAGE")"
KERNEL_RELEASE="$(sed -n 's/^#define UTS_RELEASE "\(.*\)"/\1/p' "$KERNEL_OUT/include/generated/utsrelease.h" | head -1)"
KERNEL_DIFF_STAT="$(git -C "$KERNEL_WORKTREE" diff --stat | tr '\n' ';' | sed 's/;*$//')"
TOOLCHAIN_VERSION="$(clang --version | head -1)"
PAHOLE_VERSION="$(pahole --version)"
MODULE_SYMVERS_LINES="<missing>"
ABI_SYMBOLS="<missing>"

if [ -f "$KERNEL_OUT/Module.symvers" ]; then
    MODULE_SYMVERS_LINES="$(wc -l <"$KERNEL_OUT/Module.symvers")"
fi

if [ -f "$KERNEL_OUT/abi_symbollist.raw" ]; then
    ABI_SYMBOLS="$(wc -l <"$KERNEL_OUT/abi_symbollist.raw")"
fi

INPUT_SHA256="$(sha256sum "$INPUT_BOOT_IMAGE" | awk '{ print $1 }')"
INPUT_SIZE="$(stat -c '%s' "$INPUT_BOOT_IMAGE")"

echo "Reading stock AVB footer metadata"
"${AVBTOOL[@]}" info_image --image "$INPUT_BOOT_IMAGE" >"$AVB_INFO_FILE"

PARTITION_SIZE="$(parse_avb_value "Image size" "$AVB_INFO_FILE" | awk '{ print $1 }')"
ORIGINAL_IMAGE_SIZE="$(parse_avb_value "Original image size" "$AVB_INFO_FILE" | awk '{ print $1 }')"
ROLLBACK_INDEX="$(parse_avb_value "Rollback Index" "$AVB_INFO_FILE" | awk '{ print $1 }')"
SALT="$(sed -n 's/^      Salt: *//p' "$AVB_INFO_FILE" | head -1)"
PARTITION_NAME="$(sed -n 's/^      Partition Name: *//p' "$AVB_INFO_FILE" | head -1)"
sed -n "s/^    Prop: \\([^ ][^ ]*\\) -> '\\(.*\\)'$/\\1\t\\2/p" "$AVB_INFO_FILE" >"$AVB_PROPS_FILE"

if [ -z "$PARTITION_SIZE" ] || [ -z "$ORIGINAL_IMAGE_SIZE" ] || [ -z "$ROLLBACK_INDEX" ] || [ -z "$SALT" ] || [ -z "$PARTITION_NAME" ]; then
    echo "ERROR: Could not parse required AVB footer metadata from $INPUT_BOOT_IMAGE" >&2
    exit 1
fi

if [ "$PARTITION_SIZE" != "$INPUT_SIZE" ]; then
    echo "ERROR: AVB partition size ($PARTITION_SIZE) does not match input image size ($INPUT_SIZE)." >&2
    exit 1
fi

echo "Unpacking stock boot image"
unpack_bootimg --boot_img "$INPUT_BOOT_IMAGE" --out "$UNPACK_DIR" --format=mkbootimg -0 >"$MKBOOTIMG_ARGS_FILE"

declare -a MKBOOTIMG_ARGS=()
while IFS= read -r -d '' arg; do
    MKBOOTIMG_ARGS+=("$arg")
done <"$MKBOOTIMG_ARGS_FILE"
ORIGINAL_MKBOOTIMG_ARGS=("${MKBOOTIMG_ARGS[@]}")

set_mkbootimg_arg --kernel "$KERNEL_IMAGE"
if [ -n "${BOOT_RAMDISK_IMAGE:-}" ]; then
    set_mkbootimg_arg --ramdisk "$BOOT_RAMDISK_IMAGE"
fi
if [ -n "${BOOT_CMDLINE_OVERRIDE:-}" ]; then
    set_mkbootimg_arg --cmdline "$BOOT_CMDLINE_OVERRIDE"
elif [ -n "${BOOT_CMDLINE_APPEND:-}" ]; then
    existing_cmdline_token="$(arg_token --cmdline "${MKBOOTIMG_ARGS[@]}")"
    existing_cmdline="${existing_cmdline_token#*:}"
    if [ "$existing_cmdline_token" = "absent:" ] || [ -z "$existing_cmdline" ]; then
        set_mkbootimg_arg --cmdline "$BOOT_CMDLINE_APPEND"
    else
        set_mkbootimg_arg --cmdline "$existing_cmdline $BOOT_CMDLINE_APPEND"
    fi
fi
set_mkbootimg_arg --output "$OUTPUT_BOOT_IMAGE"

echo "Repacking with replacement source-built kernel"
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

declare -a VERIFY_MKBOOTIMG_ARGS=()
while IFS= read -r -d '' arg; do
    VERIFY_MKBOOTIMG_ARGS+=("$arg")
done <"$VERIFY_ARGS_FILE"

OUTPUT_SHA256="$(sha256sum "$OUTPUT_BOOT_IMAGE" | awk '{ print $1 }')"
OUTPUT_SIZE="$(stat -c '%s' "$OUTPUT_BOOT_IMAGE")"
sha256sum "$OUTPUT_BOOT_IMAGE" >"$OUTPUT_SHA_FILE"

if [ "$OUTPUT_SIZE" != "$INPUT_SIZE" ]; then
    echo "ERROR: Repacked output size ($OUTPUT_SIZE) does not match input size ($INPUT_SIZE)." >&2
    exit 1
fi

HEADER_KEYS=(--header_version --pagesize --cmdline --os_version --os_patch_level)

{
    echo "script=$SCRIPT_DIR/build-nothing-phone-source-kernel-boot-probe.sh"
    echo "label=$LABEL"
    echo "input_boot_image=$INPUT_BOOT_IMAGE"
    echo "output_dir=$OUT_DIR"
    echo "repo_root=$REPO_ROOT"
    echo "repo_commit=$REPO_COMMIT"
    echo "repo_dirty=$REPO_DIRTY"
    echo "host=$(hostname)"
    echo "timestamp_utc=$STAMP"
    echo "kernel_base_dir=$KERNEL_BASE_DIR"
    echo "kernel_commit=$KERNEL_COMMIT"
    echo "kernel_worktree=$KERNEL_WORKTREE"
    echo "kernel_out=$KERNEL_OUT"
    echo "kernel_config=$KERNEL_CONFIG"
    echo "abi_symbollist=${ABI_SYMLIST:-}"
    echo "kernel_patch_file=${KERNEL_PATCH_FILE:-}"
    echo "prinfo_marker=${PRINFO_MARKER:-}"
    echo "system_trusted_keys=${SYSTEM_TRUSTED_KEYS:-}"
    echo "system_trusted_keys_sha256=$SYSTEM_TRUSTED_KEYS_SHA256"
    echo "system_trusted_keys_x509_sha256=$SYSTEM_TRUSTED_KEYS_X509_FINGERPRINT"
    echo "system_trusted_keys_subject=$SYSTEM_TRUSTED_KEYS_SUBJECT"
    echo "boot_ramdisk_image=${BOOT_RAMDISK_IMAGE:-}"
    echo "boot_ramdisk_sha256=$BOOT_RAMDISK_SHA256"
    echo "boot_ramdisk_size_bytes=$BOOT_RAMDISK_SIZE"
    echo "builtin_initramfs_dir=${BUILTIN_INITRAMFS_DIR:-}"
    echo "builtin_initramfs_manifest=${BUILTIN_INITRAMFS_DIR:+$BUILTIN_INITRAMFS_MANIFEST}"
    echo "builtin_initramfs_manifest_sha256=$BUILTIN_INITRAMFS_MANIFEST_SHA256"
    echo "boot_cmdline_append=${BOOT_CMDLINE_APPEND:-}"
    echo "boot_cmdline_override=${BOOT_CMDLINE_OVERRIDE:-}"
    echo "disable_module_sig_protect=$DISABLE_MODULE_SIG_PROTECT"
    echo "kbuild_build_user=$KERNEL_BUILD_USER"
    echo "kbuild_build_host=$KERNEL_BUILD_HOST"
    echo "kbuild_build_timestamp=$KERNEL_BUILD_TIMESTAMP"
    echo "kcflags=$KCFLAGS"
    echo "make_jobs=$MAKE_JOBS"
    echo "clang=$(command -v clang)"
    echo "toolchain_version=$TOOLCHAIN_VERSION"
    echo "pahole_version=$PAHOLE_VERSION"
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
    echo "stock_input_image_path=$INPUT_BOOT_IMAGE"
    echo "stock_input_sha256=$INPUT_SHA256"
    echo "stock_input_size_bytes=$INPUT_SIZE"
    echo "replacement_kernel_path=$KERNEL_IMAGE"
    echo "replacement_kernel_sha256=$KERNEL_SHA256"
    echo "replacement_kernel_size_bytes=$KERNEL_SIZE"
    echo "replacement_kernel_release=$KERNEL_RELEASE"
    echo "replacement_kernel_marker=KBUILD_BUILD_HOST=$KERNEL_BUILD_HOST"
    echo "controlled_source_marker=${PRINFO_MARKER:-}"
    echo "controlled_source_delta=${PRINFO_MARKER:+pr_info marker in start_kernel}"
    echo "kernel_source_commit=$KERNEL_COMMIT"
    echo "kernel_source_diff=$KERNEL_SOURCE_DIFF"
    echo "kernel_source_diff_stat=$KERNEL_DIFF_STAT"
    echo "diagnostic_config_delta=CONFIG_MODULE_SIG_PROTECT=$(if [ "$DISABLE_MODULE_SIG_PROTECT" = "1" ]; then echo n; else echo preserved; fi)"
    echo "system_trusted_keys=${SYSTEM_TRUSTED_KEYS:-}"
    echo "system_trusted_keys_sha256=$SYSTEM_TRUSTED_KEYS_SHA256"
    echo "system_trusted_keys_x509_sha256=$SYSTEM_TRUSTED_KEYS_X509_FINGERPRINT"
    echo "system_trusted_keys_subject=$SYSTEM_TRUSTED_KEYS_SUBJECT"
    echo "boot_ramdisk_image=${BOOT_RAMDISK_IMAGE:-}"
    echo "boot_ramdisk_sha256=$BOOT_RAMDISK_SHA256"
    echo "boot_ramdisk_size_bytes=$BOOT_RAMDISK_SIZE"
    echo "builtin_initramfs_dir=${BUILTIN_INITRAMFS_DIR:-}"
    echo "builtin_initramfs_manifest=${BUILTIN_INITRAMFS_DIR:+$BUILTIN_INITRAMFS_MANIFEST}"
    echo "builtin_initramfs_manifest_sha256=$BUILTIN_INITRAMFS_MANIFEST_SHA256"
    echo "boot_cmdline_append=${BOOT_CMDLINE_APPEND:-}"
    echo "boot_cmdline_override=${BOOT_CMDLINE_OVERRIDE:-}"
    echo "replacement_kernel_module_symvers_lines=$MODULE_SYMVERS_LINES"
    echo "replacement_kernel_abi_symbols=$ABI_SYMBOLS"
    echo "toolchain_version=$TOOLCHAIN_VERSION"
    echo "pahole_version=$PAHOLE_VERSION"
    echo "output_boot_image_path=$OUTPUT_BOOT_IMAGE"
    echo "output_boot_image_sha256=$OUTPUT_SHA256"
    echo "output_boot_image_size_bytes=$OUTPUT_SIZE"
    echo "boot_img_sha256_file=$OUTPUT_SHA_FILE"
    echo "build_log=$BUILD_LOG"
    echo "kernel_build_log=$KERNEL_BUILD_LOG"
    echo "inputs=$INPUTS"
    echo "partition_name=$PARTITION_NAME"
    echo "partition_size=$PARTITION_SIZE"
    echo "stock_original_image_size=$ORIGINAL_IMAGE_SIZE"
    echo "rollback_index=$ROLLBACK_INDEX"
    echo "salt=$SALT"
    echo "expected_success_condition=fastboot boot OKAY; adb returns; sys.boot_completed=1; slot remains _a; fingerprint remains stock; proc-version shows kleaf@$KERNEL_BUILD_HOST"
    echo "rollback_recovery_note=No persistent partitions are written by this probe. If adb does not return, inspect fastboot/USB state and use LLP 0113 recovery if the phone enters Qualcomm 9008."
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
echo "Created source-kernel boot probe artifact:"
echo "  boot.img=$OUTPUT_BOOT_IMAGE"
echo "  boot.img.sha256=$OUTPUT_SHA_FILE"
echo "  manifest=$MANIFEST"
echo "  build_log=$BUILD_LOG"
echo "  kernel_build_log=$KERNEL_BUILD_LOG"
echo "  inputs=$INPUTS"
if [ -n "${BUILTIN_INITRAMFS_DIR:-}" ]; then
    echo "  builtin_initramfs_manifest=$BUILTIN_INITRAMFS_MANIFEST"
fi
echo "  kernel_source_diff=$KERNEL_SOURCE_DIFF"
echo "  replacement_kernel_sha256=$KERNEL_SHA256"
echo "  output_sha256=$OUTPUT_SHA256"
echo "  output_size_bytes=$OUTPUT_SIZE"
