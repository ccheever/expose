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
  MODULE_SIGNING_CERTS_STATE_DIR
                             All five required state files from a prior build's
                             $KERNEL_OUT/certs; pins the key for byte-exact builds.
  PRINFO_MARKER              If set, inserts a pr_info marker after the stock linux_banner notice.
  KERNEL_PATCH_FILE          Optional git-apply patch for diagnostic builds.
  KERNEL_PATCH_FILE_2        Optional second git-apply patch for diagnostics;
                             applied after KERNEL_PATCH_FILE.
                             Tier 3 rejects this override and automatically
                             applies the exact repository-pinned sig_ok trace
                             and emergency-record integration patches, then
                             installs the separately pinned driver source.
  SYSTEM_TRUSTED_KEYS        Optional PEM certificate bundle for CONFIG_SYSTEM_TRUSTED_KEYS.
  BOOT_RAMDISK_IMAGE         Optional ramdisk image to place in the repacked boot.img.
  BUILTIN_INITRAMFS_DIR      Optional directory to embed via CONFIG_INITRAMFS_SOURCE.
  BUILTIN_INITRAMFS_MTIME_EPOCH
                             Optional decimal Unix epoch required for every
                             built-in initramfs entry. When set, the builder
                             rejects any timestamp drift and records entry
                             mtimes in the retained manifest.
  BUILTIN_INITRAMFS_EXPECTED_TOPOLOGY_SHA256
                             Optional SHA-256 of the closed topology encoding
                             bound by the built-in initramfs manifest.
  BUILTIN_ONLY_NO_INSTALLED_INITBOOT_OVERLAY_DIAGNOSTIC_ONLY
                             Defaults to 0. Setting it to 1 requires a built-in
                             initramfs and enables CONFIG_INITRAMFS_FORCE so the
                             bootloader-supplied init_boot ramdisk is not overlaid.
                             This is a diagnostic-only, non-qualification delta.
  BOOT_CMDLINE_APPEND        Optional token string appended to stock boot.img cmdline.
  BOOT_CMDLINE_OVERRIDE      Optional full replacement for boot.img cmdline.
  DISABLE_MODULE_SIG_PROTECT Defaults to 0. Setting it to 1 always produces a
                             non-credit diagnostic artifact.
  REQUIRE_STOCK_KMI_HARDENING
                             Set to 1 for LLP 0137 Tier 3 builds. Enforces the
                             final signature and firmware-fallback policies and
                             exact reviewed config/KMI/toolchain digests.
  STOCK_KMI_EXPECTED_KERNEL_CONFIG_SHA256
  STOCK_KMI_EXPECTED_KMI_SHA256
  STOCK_KMI_EXPECTED_ABI_SHA256
  STOCK_KMI_EXPECTED_COMPILER_SHA256
  STOCK_KMI_EXPECTED_MODULE_SIGNING_CERT_SHA256
  STOCK_KMI_EXPECTED_KERNEL_SOURCE_SHA256
  STOCK_KMI_EXPECTED_STOCK_BOOT_SHA256
                             Required exact pins when hardening is enabled.
                             The source pin hashes these newline-terminated
                             canonical records:
                               base_archive_sha256=<hex>
                               stock_kmi_sig_ok_patch_sha256=<hex>
                               stock_kmi_emergency_record_patch_sha256=<hex>
                               stock_kmi_emergency_record_driver_sha256=<hex>
  STOCK_KMI_EMERGENCY_SINK1_KIND
  STOCK_KMI_EMERGENCY_SINK1_PATH
  STOCK_KMI_EMERGENCY_SINK1_MAJOR
  STOCK_KMI_EMERGENCY_SINK1_MINOR
  STOCK_KMI_EMERGENCY_SINK1_PROVISIONING_SHA256
                             Reviewed sink-1 pins. Tier 3 requires kind
                             reserved_memory and path
                             /dev/expose-emergency-record.
  STOCK_KMI_EMERGENCY_RECORD_PHYS_ADDR
  STOCK_KMI_EMERGENCY_RECORD_REGION_SIZE
                             Explicit lowercase 0x... physical range. There
                             is no default. The builder accepts only a
                             64-KiB-aligned, power-of-two 64 KiB..1 MiB range
                             whose canonical provisioning record hashes to
                             the reviewed sink-1 provisioning SHA-256.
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
  stock-kmi-emergency-record-provisioning.txt (Tier 3)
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
require_command chmod
require_command cmp
require_command cp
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
if [ -n "${KERNEL_PATCH_FILE_2:-}" ]; then
    require_file "$KERNEL_PATCH_FILE_2"
    [ -n "${KERNEL_PATCH_FILE:-}" ] ||
        die "KERNEL_PATCH_FILE_2 requires KERNEL_PATCH_FILE"
fi

if [ -n "${SYSTEM_TRUSTED_KEYS:-}" ]; then
    require_file "$SYSTEM_TRUSTED_KEYS"
    require_command openssl
fi

# @ref docs/nothing-acm163-reproducible-build.runbook.md#module-signing-key — certs/Makefile regenerates any in-tree key, and the embedded X.509 is the only remaining cross-machine image delta.
if [ -n "${MODULE_SIGNING_CERTS_STATE_DIR:-}" ]; then
    case "$MODULE_SIGNING_CERTS_STATE_DIR" in
        /*) ;;
        *)
            echo "ERROR: MODULE_SIGNING_CERTS_STATE_DIR must be an absolute path: $MODULE_SIGNING_CERTS_STATE_DIR" >&2
            exit 1
            ;;
    esac
    require_dir "$MODULE_SIGNING_CERTS_STATE_DIR"
    for certs_state_file in \
            x509.genkey \
            signing_key.pem \
            .signing_key.pem.cmd \
            signing_key.x509 \
            .signing_key.x509.cmd; do
        if [ ! -f "$MODULE_SIGNING_CERTS_STATE_DIR/$certs_state_file" ]; then
            echo "ERROR: MODULE_SIGNING_CERTS_STATE_DIR is missing required file: $certs_state_file" >&2
            exit 1
        fi
    done
fi

if [ -n "${BOOT_RAMDISK_IMAGE:-}" ]; then
    require_file "$BOOT_RAMDISK_IMAGE"
fi

if [ -n "${BUILTIN_INITRAMFS_DIR:-}" ]; then
    require_dir "$BUILTIN_INITRAMFS_DIR"
    require_command find
    require_command id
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
INPUT_BOOT_SOURCE_IMAGE="$INPUT_BOOT_IMAGE"
OUT_DIR="$(realpath "$OUT_DIR_ARG")"
OUTPUT_BOOT_IMAGE="$OUT_DIR/boot.img"
BUILD_LOG="$OUT_DIR/build.log"
MANIFEST="$OUT_DIR/manifest.txt"
INPUTS="$OUT_DIR/inputs.txt"
OUTPUT_SHA_FILE="$OUT_DIR/boot.img.sha256"
KERNEL_SOURCE_DIFF="$OUT_DIR/kernel-source.diff"
KERNEL_SOURCE_DIFF_SHA256=""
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
if [ -n "${MODULE_SIGNING_CERTS_STATE_DIR:-}" ]; then
    MODULE_SIGNING_CERTS_STATE_DIR="$(realpath "$MODULE_SIGNING_CERTS_STATE_DIR")"
fi
if [ -n "${BOOT_RAMDISK_IMAGE:-}" ]; then
    BOOT_RAMDISK_IMAGE="$(realpath "$BOOT_RAMDISK_IMAGE")"
fi
if [ -n "${BUILTIN_INITRAMFS_DIR:-}" ]; then
    BUILTIN_INITRAMFS_DIR="$(realpath "$BUILTIN_INITRAMFS_DIR")"
fi
KERNEL_COMMIT_REQUESTED="${KERNEL_COMMIT:-$(git -C "$KERNEL_BASE_DIR" rev-parse HEAD)}"
if ! KERNEL_COMMIT="$(
    git -C "$KERNEL_BASE_DIR" rev-parse --verify --end-of-options \
        "${KERNEL_COMMIT_REQUESTED}^{commit}"
)"; then
    echo "ERROR: KERNEL_COMMIT is not a commit in KERNEL_BASE_DIR: $KERNEL_COMMIT_REQUESTED" >&2
    exit 1
fi
KERNEL_TREE_SLUG="$(basename "$KERNEL_BASE_DIR")-$LABEL"
KERNEL_WORKTREE="${KERNEL_WORKTREE:-$EXPOSE_BUILD_ROOT/kernel/worktrees/$KERNEL_TREE_SLUG}"
KERNEL_OUT="${KERNEL_OUT:-$EXPOSE_BUILD_ROOT/kernel/out/$KERNEL_TREE_SLUG}"
KERNEL_WORKTREE_PARENT="$(dirname "$KERNEL_WORKTREE")"
KERNEL_OUT_PARENT="$(dirname "$KERNEL_OUT")"
DISABLE_MODULE_SIG_PROTECT="${DISABLE_MODULE_SIG_PROTECT:-0}"
REQUIRE_STOCK_KMI_HARDENING="${REQUIRE_STOCK_KMI_HARDENING:-0}"
BUILTIN_ONLY_NO_INSTALLED_INITBOOT_OVERLAY_DIAGNOSTIC_ONLY="${BUILTIN_ONLY_NO_INSTALLED_INITBOOT_OVERLAY_DIAGNOSTIC_ONLY:-0}"
STOCK_KMI_EXPECTED_KERNEL_CONFIG_SHA256="${STOCK_KMI_EXPECTED_KERNEL_CONFIG_SHA256:-}"
STOCK_KMI_EXPECTED_KMI_SHA256="${STOCK_KMI_EXPECTED_KMI_SHA256:-}"
STOCK_KMI_EXPECTED_ABI_SHA256="${STOCK_KMI_EXPECTED_ABI_SHA256:-}"
STOCK_KMI_EXPECTED_COMPILER_SHA256="${STOCK_KMI_EXPECTED_COMPILER_SHA256:-}"
STOCK_KMI_EXPECTED_MODULE_SIGNING_CERT_SHA256="${STOCK_KMI_EXPECTED_MODULE_SIGNING_CERT_SHA256:-}"
STOCK_KMI_EXPECTED_KERNEL_SOURCE_SHA256="${STOCK_KMI_EXPECTED_KERNEL_SOURCE_SHA256:-}"
STOCK_KMI_EXPECTED_STOCK_BOOT_SHA256="${STOCK_KMI_EXPECTED_STOCK_BOOT_SHA256:-}"
STOCK_KMI_EMERGENCY_SINK1_KIND="${STOCK_KMI_EMERGENCY_SINK1_KIND:-}"
STOCK_KMI_EMERGENCY_SINK1_PATH="${STOCK_KMI_EMERGENCY_SINK1_PATH:-}"
STOCK_KMI_EMERGENCY_SINK1_MAJOR="${STOCK_KMI_EMERGENCY_SINK1_MAJOR:-}"
STOCK_KMI_EMERGENCY_SINK1_MINOR="${STOCK_KMI_EMERGENCY_SINK1_MINOR:-}"
STOCK_KMI_EMERGENCY_SINK1_PROVISIONING_SHA256="${STOCK_KMI_EMERGENCY_SINK1_PROVISIONING_SHA256:-}"
STOCK_KMI_EMERGENCY_RECORD_PHYS_ADDR="${STOCK_KMI_EMERGENCY_RECORD_PHYS_ADDR:-}"
STOCK_KMI_EMERGENCY_RECORD_REGION_SIZE="${STOCK_KMI_EMERGENCY_RECORD_REGION_SIZE:-}"
KERNEL_BUILD_USER="${KBUILD_BUILD_USER:-kleaf}"
KERNEL_BUILD_HOST="${KBUILD_BUILD_HOST:-$LABEL}"
KERNEL_BUILD_TIMESTAMP="${KBUILD_BUILD_TIMESTAMP:-Sat Aug 16 00:04:49 UTC 2025}"
MAKE_JOBS="${MAKE_JOBS:-$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 1)}"
SYSTEM_TRUSTED_KEYS_SHA256=""
SYSTEM_TRUSTED_KEYS_X509_FINGERPRINT=""
SYSTEM_TRUSTED_KEYS_SUBJECT=""
MODULE_SIGNING_KEY_PINNED="no"
MODULE_SIGNING_KEY_SHA256=""
MODULE_SIGNING_CERT_SHA256=""
MODULE_SIGNING_CERT_FINGERPRINT=""
if [ -n "${MODULE_SIGNING_CERTS_STATE_DIR:-}" ]; then
    MODULE_SIGNING_KEY_PINNED="yes"
fi
BOOT_RAMDISK_SHA256=""
BOOT_RAMDISK_SIZE=""
BUILTIN_INITRAMFS_MANIFEST="$OUT_DIR/builtin-initramfs.manifest"
BUILTIN_INITRAMFS_MANIFEST_SHA256=""
BUILTIN_INITRAMFS_ROOT_UID=""
BUILTIN_INITRAMFS_ROOT_GID=""
BUILTIN_INITRAMFS_MTIME_EPOCH="${BUILTIN_INITRAMFS_MTIME_EPOCH:-}"
BUILTIN_INITRAMFS_EXPECTED_TOPOLOGY_SHA256="${BUILTIN_INITRAMFS_EXPECTED_TOPOLOGY_SHA256:-}"
BUILTIN_INITRAMFS_TOPOLOGY_SHA256=""
BUILTIN_INITRAMFS_ENTRY_COUNT=""
BUILTIN_INITRAMFS_REGULAR_FILE_COUNT=""
BUILTIN_INITRAMFS_ARCHIVE_ENTRY_COUNT=""
BUILTIN_INITRAMFS_ARCHIVE_REGULAR_FILE_COUNT=""
BUILTIN_INITRAMFS_ARCHIVE_SHA256=""
BUILTIN_INITRAMFS_ARCHIVE_VERIFIED="no"
if [ -n "${BUILTIN_INITRAMFS_DIR:-}" ]; then
    BUILTIN_INITRAMFS_ROOT_UID="$(id -u)"
    BUILTIN_INITRAMFS_ROOT_GID="$(id -g)"
fi
if [ -n "$BUILTIN_INITRAMFS_MTIME_EPOCH" ]; then
    if ! [[ "$BUILTIN_INITRAMFS_MTIME_EPOCH" =~ ^(0|[1-9][0-9]*)$ ]]; then
        echo "ERROR: BUILTIN_INITRAMFS_MTIME_EPOCH must be a canonical decimal Unix epoch" >&2
        exit 1
    fi
    if [ -z "${BUILTIN_INITRAMFS_DIR:-}" ]; then
        echo "ERROR: BUILTIN_INITRAMFS_MTIME_EPOCH requires BUILTIN_INITRAMFS_DIR" >&2
        exit 1
    fi
fi
if [ -n "$BUILTIN_INITRAMFS_EXPECTED_TOPOLOGY_SHA256" ]; then
    if ! [[ "$BUILTIN_INITRAMFS_EXPECTED_TOPOLOGY_SHA256" =~ ^[0-9a-f]{64}$ ]] ||
            [ "$BUILTIN_INITRAMFS_EXPECTED_TOPOLOGY_SHA256" = "$(printf '0%.0s' {1..64})" ]; then
        echo "ERROR: BUILTIN_INITRAMFS_EXPECTED_TOPOLOGY_SHA256 must be a nonzero lowercase SHA-256" >&2
        exit 1
    fi
    if [ -z "${BUILTIN_INITRAMFS_DIR:-}" ]; then
        echo "ERROR: BUILTIN_INITRAMFS_EXPECTED_TOPOLOGY_SHA256 requires BUILTIN_INITRAMFS_DIR" >&2
        exit 1
    fi
fi
STOCK_KMI_TRACE_PATCH_FILE="$REPO_ROOT/scripts/kernel-patches/nothing-phone-stock-kmi-sig-ok-trace.patch"
STOCK_KMI_TRACE_PATCH_SHA256=""
STOCK_KMI_EMERGENCY_RECORD_PATCH_FILE="$REPO_ROOT/scripts/kernel-patches/nothing-phone-stock-kmi-emergency-record.patch"
STOCK_KMI_EMERGENCY_RECORD_PATCH_SHA256=""
STOCK_KMI_EMERGENCY_RECORD_DRIVER_SOURCE="$REPO_ROOT/scripts/kernel-patches/nothing-phone-stock-kmi-emergency-record.c"
STOCK_KMI_EMERGENCY_RECORD_DRIVER_SHA256=""
STOCK_KMI_EMERGENCY_RECORD_PROVISIONING="$OUT_DIR/stock-kmi-emergency-record-provisioning.txt"
STOCK_KMI_EMERGENCY_RECORD_PROVISIONING_SHA256=""
STOCK_KMI_EMERGENCY_RECORD_CMDLINE_TOKEN=""
KERNEL_SOURCE_ARCHIVE_SHA256=""
KERNEL_SOURCE_SHA256=""

case "$BUILTIN_ONLY_NO_INSTALLED_INITBOOT_OVERLAY_DIAGNOSTIC_ONLY" in
    0|1) ;;
    *)
        echo "ERROR: BUILTIN_ONLY_NO_INSTALLED_INITBOOT_OVERLAY_DIAGNOSTIC_ONLY must be 0 or 1" >&2
        exit 1
        ;;
esac
if [ "$BUILTIN_ONLY_NO_INSTALLED_INITBOOT_OVERLAY_DIAGNOSTIC_ONLY" = "1" ]; then
    if [ -z "${BUILTIN_INITRAMFS_DIR:-}" ]; then
        echo "ERROR: built-in-only diagnostic requires BUILTIN_INITRAMFS_DIR" >&2
        exit 1
    fi
    if [ "$REQUIRE_STOCK_KMI_HARDENING" != "0" ]; then
        echo "ERROR: built-in-only diagnostic cannot claim Tier 3 hardening" >&2
        exit 1
    fi
fi

# @ref LLP 0137#stock-kmi-kernel-module-contract — the reviewed source
# identity is the exact resolved commit, not a mutable ref or dirty checkout.
# git-archive is deterministic for a fixed commit and excludes worktree state.
if git -C "$KERNEL_BASE_DIR" ls-tree -r "$KERNEL_COMMIT" |
        awk '$2 == "commit" { found = 1 } END { exit found ? 0 : 1 }'; then
    echo "ERROR: kernel source contains gitlinks; a git archive would omit source bytes" >&2
    exit 1
fi
KERNEL_SOURCE_ARCHIVE_SHA256="$(
    git -C "$KERNEL_BASE_DIR" archive --format=tar "$KERNEL_COMMIT" |
        sha256sum |
        awk '{ print $1 }'
)"
KERNEL_SOURCE_SHA256="$KERNEL_SOURCE_ARCHIVE_SHA256"

if [ "$REQUIRE_STOCK_KMI_HARDENING" = "1" ]; then
    require_file "$STOCK_KMI_TRACE_PATCH_FILE"
    require_file "$STOCK_KMI_EMERGENCY_RECORD_PATCH_FILE"
    require_file "$STOCK_KMI_EMERGENCY_RECORD_DRIVER_SOURCE"
    STOCK_KMI_TRACE_PATCH_FILE="$(realpath "$STOCK_KMI_TRACE_PATCH_FILE")"
    STOCK_KMI_EMERGENCY_RECORD_PATCH_FILE="$(
        realpath "$STOCK_KMI_EMERGENCY_RECORD_PATCH_FILE"
    )"
    STOCK_KMI_EMERGENCY_RECORD_DRIVER_SOURCE="$(
        realpath "$STOCK_KMI_EMERGENCY_RECORD_DRIVER_SOURCE"
    )"
    STOCK_KMI_TRACE_PATCH_SHA256="$(
        sha256sum "$STOCK_KMI_TRACE_PATCH_FILE" | awk '{ print $1 }'
    )"
    STOCK_KMI_EMERGENCY_RECORD_PATCH_SHA256="$(
        sha256sum "$STOCK_KMI_EMERGENCY_RECORD_PATCH_FILE" | awk '{ print $1 }'
    )"
    STOCK_KMI_EMERGENCY_RECORD_DRIVER_SHA256="$(
        sha256sum "$STOCK_KMI_EMERGENCY_RECORD_DRIVER_SOURCE" |
            awk '{ print $1 }'
    )"
    if [ -n "${KERNEL_PATCH_FILE:-}" ] || [ -n "${KERNEL_PATCH_FILE_2:-}" ]; then
        echo "ERROR: Tier 3 hardening rejects diagnostic kernel patch overrides; its exact two-patch plus driver set is automatic" >&2
        exit 1
    fi
    KERNEL_SOURCE_SHA256="$(
        printf '%s\n' \
            "base_archive_sha256=$KERNEL_SOURCE_ARCHIVE_SHA256" \
            "stock_kmi_sig_ok_patch_sha256=$STOCK_KMI_TRACE_PATCH_SHA256" \
            "stock_kmi_emergency_record_patch_sha256=$STOCK_KMI_EMERGENCY_RECORD_PATCH_SHA256" \
            "stock_kmi_emergency_record_driver_sha256=$STOCK_KMI_EMERGENCY_RECORD_DRIVER_SHA256" |
            sha256sum |
            awk '{ print $1 }'
    )"

    if [ "$STOCK_KMI_EMERGENCY_SINK1_KIND" != "reserved_memory" ] ||
            [ "$STOCK_KMI_EMERGENCY_SINK1_PATH" != \
                "/dev/expose-emergency-record" ]; then
        echo "ERROR: Tier 3 sink 1 must be reserved_memory at /dev/expose-emergency-record" >&2
        exit 1
    fi
    for device_number in \
        "$STOCK_KMI_EMERGENCY_SINK1_MAJOR" \
        "$STOCK_KMI_EMERGENCY_SINK1_MINOR"; do
        if ! printf '%s\n' "$device_number" |
                grep -Eq '^(0|[1-9][0-9]{0,6})$'; then
            echo "ERROR: Tier 3 emergency-record device number is not canonical decimal" >&2
            exit 1
        fi
    done
    if [ "$STOCK_KMI_EMERGENCY_SINK1_MAJOR" -lt 1 ] ||
            [ "$STOCK_KMI_EMERGENCY_SINK1_MAJOR" -gt 4095 ] ||
            [ "$STOCK_KMI_EMERGENCY_SINK1_MINOR" -gt 1048575 ]; then
        echo "ERROR: Tier 3 emergency-record device number is outside Linux dev_t bounds" >&2
        exit 1
    fi
    if ! printf '%s\n' "$STOCK_KMI_EMERGENCY_SINK1_PROVISIONING_SHA256" |
            grep -Eq '^[0-9a-f]{64}$'; then
        echo "ERROR: Tier 3 emergency-record provisioning proof must be a reviewed lowercase SHA-256" >&2
        exit 1
    fi
    if ! stock_kmi_region_normalized="$(
        python3 - \
            "$STOCK_KMI_EMERGENCY_RECORD_PHYS_ADDR" \
            "$STOCK_KMI_EMERGENCY_RECORD_REGION_SIZE" <<'PY'
import re
import sys

def parse(value, name):
    if re.fullmatch(r"0x[0-9a-f]{1,16}", value or "") is None:
        raise SystemExit(f"{name} must be canonical lowercase 0x hexadecimal")
    return int(value, 16)

base = parse(sys.argv[1], "physical address")
size = parse(sys.argv[2], "region size")
if base == 0:
    raise SystemExit("physical address zero is forbidden")
if size < 64 * 1024 or size > 1024 * 1024 or size & (size - 1):
    raise SystemExit("region size must be a power of two from 64 KiB through 1 MiB")
if base % (64 * 1024) or size % (64 * 1024):
    raise SystemExit("physical range must be 64-KiB aligned")
if base + size > 2**64:
    raise SystemExit("physical range overflows 64 bits")
print(f"0x{base:016x}\t0x{size:016x}")
PY
    )"; then
        echo "ERROR: invalid Tier 3 emergency-record physical range" >&2
        exit 1
    fi
    IFS=$'\t' read -r \
        STOCK_KMI_EMERGENCY_RECORD_PHYS_ADDR \
        STOCK_KMI_EMERGENCY_RECORD_REGION_SIZE \
        <<<"$stock_kmi_region_normalized"
    {
        echo "stock-kmi-emergency-record-provisioning-v1"
        echo "kind=$STOCK_KMI_EMERGENCY_SINK1_KIND"
        echo "path=$STOCK_KMI_EMERGENCY_SINK1_PATH"
        echo "physical_address=$STOCK_KMI_EMERGENCY_RECORD_PHYS_ADDR"
        echo "region_size=$STOCK_KMI_EMERGENCY_RECORD_REGION_SIZE"
        echo "device_major=$STOCK_KMI_EMERGENCY_SINK1_MAJOR"
        echo "device_minor=$STOCK_KMI_EMERGENCY_SINK1_MINOR"
        echo "record_format=stock-kmi-emergency-record-v1"
        echo "integration_patch_sha256=$STOCK_KMI_EMERGENCY_RECORD_PATCH_SHA256"
        echo "driver_source_sha256=$STOCK_KMI_EMERGENCY_RECORD_DRIVER_SHA256"
    } >"$STOCK_KMI_EMERGENCY_RECORD_PROVISIONING"
    STOCK_KMI_EMERGENCY_RECORD_PROVISIONING_SHA256="$(
        sha256sum "$STOCK_KMI_EMERGENCY_RECORD_PROVISIONING" |
            awk '{ print $1 }'
    )"
    if [ "$STOCK_KMI_EMERGENCY_RECORD_PROVISIONING_SHA256" != \
            "$STOCK_KMI_EMERGENCY_SINK1_PROVISIONING_SHA256" ]; then
        echo "ERROR: physical range/device/driver tuple differs from the reviewed sink-1 provisioning proof" >&2
        exit 1
    fi
    if [ -n "${BOOT_CMDLINE_OVERRIDE:-}" ]; then
        echo "ERROR: Tier 3 hardening forbids BOOT_CMDLINE_OVERRIDE" >&2
        exit 1
    fi
    case " ${BOOT_CMDLINE_APPEND:-} " in
        *" expose_emergency_record="*)
            echo "ERROR: BOOT_CMDLINE_APPEND must not supply an unreviewed expose_emergency_record parameter" >&2
            exit 1
            ;;
    esac
    STOCK_KMI_EMERGENCY_RECORD_CMDLINE_TOKEN="expose_emergency_record=$STOCK_KMI_EMERGENCY_RECORD_PHYS_ADDR,$STOCK_KMI_EMERGENCY_RECORD_REGION_SIZE,$STOCK_KMI_EMERGENCY_RECORD_PROVISIONING_SHA256"
    BOOT_CMDLINE_APPEND="${BOOT_CMDLINE_APPEND:+$BOOT_CMDLINE_APPEND }$STOCK_KMI_EMERGENCY_RECORD_CMDLINE_TOKEN"
fi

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
    if [ -n "$BUILTIN_INITRAMFS_MTIME_EPOCH" ]; then
        find "$BUILTIN_INITRAMFS_DIR" -print0 |
            while IFS= read -r -d '' initramfs_path; do
                if [ "$(stat -c '%Y' -- "$initramfs_path")" != \
                        "$BUILTIN_INITRAMFS_MTIME_EPOCH" ]; then
                    echo "ERROR: built-in initramfs entry has a noncanonical mtime: $initramfs_path" >&2
                    exit 1
                fi
            done
    fi
    BUILTIN_INITRAMFS_ENTRY_COUNT="$(
        find "$BUILTIN_INITRAMFS_DIR" -printf x | wc -c | tr -d '[:space:]'
    )"
    BUILTIN_INITRAMFS_REGULAR_FILE_COUNT="$(
        find "$BUILTIN_INITRAMFS_DIR" -type f -printf x |
            wc -c | tr -d '[:space:]'
    )"
    BUILTIN_INITRAMFS_TOPOLOGY_SHA256="$(
        python3 - "$BUILTIN_INITRAMFS_DIR" <<'PY'
import hashlib
import os
import stat
import sys

root = os.fsencode(sys.argv[1])
entries = {}


def visit(path, relative):
    info = os.lstat(path)
    mode = stat.filemode(info.st_mode).encode("ascii")
    target = os.readlink(path) if stat.S_ISLNK(info.st_mode) else b""
    entries[relative] = (mode, target)
    if stat.S_ISDIR(info.st_mode):
        for name in sorted(os.listdir(path)):
            child_relative = name if not relative else relative + b"/" + name
            visit(os.path.join(path, name), child_relative)


visit(root, b"")
encoded = bytearray(b"builtin-initramfs-topology-v1\0")
for relative in sorted(entries):
    mode, target = entries[relative]
    encoded.extend(mode + b"\0" + relative + b"\0" + target + b"\0")
print(hashlib.sha256(encoded).hexdigest())
PY
    )"
    if [ -n "$BUILTIN_INITRAMFS_EXPECTED_TOPOLOGY_SHA256" ] &&
            [ "$BUILTIN_INITRAMFS_TOPOLOGY_SHA256" != \
                "$BUILTIN_INITRAMFS_EXPECTED_TOPOLOGY_SHA256" ]; then
        echo "ERROR: built-in initramfs topology changed" >&2
        exit 1
    fi
    # The manifest SHA-256 is a cross-machine reproducibility pin, so its
    # ordering must not depend on the operator's locale. Entry mtimes are part
    # of the archive bytes when CONFIG_INITRAMFS_PRESERVE_MTIME=y, so retain
    # them instead of silently masking build-time entropy.
    {
        echo "builtin_initramfs_manifest_version=3"
        echo "builtin_initramfs_dir=<normalized>"
        echo "builtin_initramfs_mtime_epoch=${BUILTIN_INITRAMFS_MTIME_EPOCH:-<unconstrained>}"
        echo "builtin_initramfs_entry_count=$BUILTIN_INITRAMFS_ENTRY_COUNT"
        echo "builtin_initramfs_regular_file_count=$BUILTIN_INITRAMFS_REGULAR_FILE_COUNT"
        echo "builtin_initramfs_topology_sha256=$BUILTIN_INITRAMFS_TOPOLOGY_SHA256"
        find "$BUILTIN_INITRAMFS_DIR" -printf '%T@\t%M\t%s\t%P -> %l\n' | LC_ALL=C sort
        (cd "$BUILTIN_INITRAMFS_DIR" && find . -type f -printf '%P\0') |
            LC_ALL=C sort -z |
            while IFS= read -r -d '' rel_path; do
                file_path="$BUILTIN_INITRAMFS_DIR/$rel_path"
                printf '%s  %s\n' \
                    "$(sha256sum "$file_path" | awk '{ print $1 }')" \
                    "$rel_path"
            done
    } >"$BUILTIN_INITRAMFS_MANIFEST"
    BUILTIN_INITRAMFS_MANIFEST_SHA256="$(sha256sum "$BUILTIN_INITRAMFS_MANIFEST" | awk '{ print $1 }')"
fi

if git -C "$REPO_ROOT" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    if [ -z "$(git -C "$REPO_ROOT" status --porcelain --untracked-files=normal)" ]; then
        REPO_DIRTY="no"
    else
        REPO_DIRTY="yes"
    fi
fi

if [ "$(realpath -m "$OUTPUT_BOOT_IMAGE")" = "$INPUT_BOOT_IMAGE" ]; then
    echo "ERROR: Output boot.img would overwrite the input image." >&2
    exit 1
fi

if [ "$REQUIRE_STOCK_KMI_HARDENING" = "1" ]; then
    if ! printf '%s\n' "$STOCK_KMI_EXPECTED_STOCK_BOOT_SHA256" |
            grep -Eq '^[0-9a-f]{64}$'; then
        echo "ERROR: Tier 3 hardening requires a lowercase reviewed stock-boot SHA-256 pin" >&2
        exit 1
    fi
    if [ "$(sha256sum "$INPUT_BOOT_IMAGE" | awk '{ print $1 }')" != \
            "$STOCK_KMI_EXPECTED_STOCK_BOOT_SHA256" ]; then
        echo "ERROR: stock boot input differs from the reviewed Tier 3 root inventory" >&2
        exit 1
    fi
    if ! printf '%s\n' "$STOCK_KMI_EXPECTED_KERNEL_SOURCE_SHA256" |
            grep -Eq '^[0-9a-f]{64}$'; then
        echo "ERROR: Tier 3 hardening requires a lowercase kernel-source SHA-256 pin" >&2
        exit 1
    fi
    if [ "$KERNEL_SOURCE_SHA256" != "$STOCK_KMI_EXPECTED_KERNEL_SOURCE_SHA256" ]; then
        echo "ERROR: exact KERNEL_COMMIT archive plus pinned Tier 3 patch/driver set differs from reviewed source identity" >&2
        exit 1
    fi
    if [ -n "${PRINFO_MARKER:-}" ]; then
        echo "ERROR: Tier 3 hardening forbids an unreviewed pr_info source edit" >&2
        exit 1
    fi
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
PINNED_STOCK_BOOT_IMAGE="$TMP_DIR/reviewed-stock-boot.img"

mkdir -p "$UNPACK_DIR" "$VERIFY_DIR" "$KERNEL_WORKTREE_PARENT" "$KERNEL_OUT_PARENT"

if [ "$REQUIRE_STOCK_KMI_HARDENING" = "1" ]; then
    # @ref LLP 0137#stock-kmi-kernel-module-contract — consume a private
    # digest-verified snapshot, so a later pathname swap cannot change the
    # reviewed stock header, ramdisk, bootconfig, DT, or AVB footer.
    cp --reflink=auto -- "$INPUT_BOOT_SOURCE_IMAGE" "$PINNED_STOCK_BOOT_IMAGE"
    chmod 0400 "$PINNED_STOCK_BOOT_IMAGE"
    if [ "$(sha256sum "$PINNED_STOCK_BOOT_IMAGE" | awk '{ print $1 }')" != \
            "$STOCK_KMI_EXPECTED_STOCK_BOOT_SHA256" ]; then
        echo "ERROR: stock boot input changed while creating the pinned snapshot" >&2
        exit 1
    fi
    INPUT_BOOT_IMAGE="$PINNED_STOCK_BOOT_IMAGE"
fi

echo "Nothing Phone source-kernel boot probe build"
echo "  label:          $LABEL"
echo "  stock_boot:     $INPUT_BOOT_SOURCE_IMAGE"
echo "  output_dir:     $OUT_DIR"
echo "  kernel_base:    $KERNEL_BASE_DIR"
echo "  kernel_commit:  $KERNEL_COMMIT"
echo "  kernel_source_archive_sha256: $KERNEL_SOURCE_ARCHIVE_SHA256"
if [ "$REQUIRE_STOCK_KMI_HARDENING" = "1" ]; then
    echo "  stock_kmi_trace_patch: $STOCK_KMI_TRACE_PATCH_FILE"
    echo "  stock_kmi_trace_patch_sha256: $STOCK_KMI_TRACE_PATCH_SHA256"
    echo "  stock_kmi_emergency_record_patch: $STOCK_KMI_EMERGENCY_RECORD_PATCH_FILE"
    echo "  stock_kmi_emergency_record_patch_sha256: $STOCK_KMI_EMERGENCY_RECORD_PATCH_SHA256"
    echo "  stock_kmi_emergency_record_driver: $STOCK_KMI_EMERGENCY_RECORD_DRIVER_SOURCE"
    echo "  stock_kmi_emergency_record_driver_sha256: $STOCK_KMI_EMERGENCY_RECORD_DRIVER_SHA256"
    echo "  stock_kmi_emergency_record_provisioning: $STOCK_KMI_EMERGENCY_RECORD_PROVISIONING"
    echo "  stock_kmi_emergency_record_provisioning_sha256: $STOCK_KMI_EMERGENCY_RECORD_PROVISIONING_SHA256"
    echo "  stock_kmi_emergency_record_range: $STOCK_KMI_EMERGENCY_RECORD_PHYS_ADDR+$STOCK_KMI_EMERGENCY_RECORD_REGION_SIZE"
    echo "  stock_kmi_kernel_source_identity_sha256: $KERNEL_SOURCE_SHA256"
fi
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
if [ -n "${KERNEL_PATCH_FILE_2:-}" ]; then
    echo "  patch_file_2:   $(realpath "$KERNEL_PATCH_FILE_2")"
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
    echo "  builtin_initramfs_root_map: $BUILTIN_INITRAMFS_ROOT_UID:$BUILTIN_INITRAMFS_ROOT_GID -> 0:0"
    echo "  builtin_initramfs_topology_sha256: $BUILTIN_INITRAMFS_TOPOLOGY_SHA256"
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

if [ "$REQUIRE_STOCK_KMI_HARDENING" = "1" ]; then
    if [ "$(git -C "$KERNEL_WORKTREE" rev-parse HEAD)" != "$KERNEL_COMMIT" ] ||
            ! git -C "$KERNEL_WORKTREE" diff-index --quiet HEAD -- ||
            [ -n "$(git -C "$KERNEL_WORKTREE" ls-files --others --exclude-standard)" ]; then
        echo "ERROR: Tier 3 kernel worktree is not the exact reviewed commit" >&2
        exit 1
    fi
    for required_module_event in module_request module_load; do
        if ! grep -Eq \
                "TRACE_EVENT[[:space:]]*\\([[:space:]]*${required_module_event}[[:space:]]*," \
                "$KERNEL_WORKTREE/include/trace/events/module.h"; then
            echo "ERROR: reviewed kernel source lacks the $required_module_event trace event" >&2
            exit 1
        fi
    done
fi

if [ -n "${PRINFO_MARKER:-}" ]; then
    echo "Inserting pr_info marker into init/main.c"
    insert_prinfo_marker "$PRINFO_MARKER" "$KERNEL_WORKTREE/init/main.c"
fi

if [ "$REQUIRE_STOCK_KMI_HARDENING" = "1" ]; then
    # @ref LLP 0137#stock-kmi-kernel-module-contract — the pre-UFS evidence
    # endpoint is part of the reviewed base kernel, not a module in the union
    # it must be able to reject. Apply and copy only this digest-pinned set.
    echo "Applying exact Tier 3 kernel patch/driver set"
    for pinned_patch in \
        "$STOCK_KMI_TRACE_PATCH_FILE" \
        "$STOCK_KMI_EMERGENCY_RECORD_PATCH_FILE"; do
        git -C "$KERNEL_WORKTREE" apply --check "$pinned_patch"
        git -C "$KERNEL_WORKTREE" apply --index "$pinned_patch"
    done
    cp -- "$STOCK_KMI_EMERGENCY_RECORD_DRIVER_SOURCE" \
        "$KERNEL_WORKTREE/drivers/char/expose_emergency_record.c"
    chmod 0644 "$KERNEL_WORKTREE/drivers/char/expose_emergency_record.c"
    git -C "$KERNEL_WORKTREE" add drivers/char/expose_emergency_record.c
elif [ -n "${KERNEL_PATCH_FILE:-}" ]; then
    for diagnostic_patch in "$KERNEL_PATCH_FILE" ${KERNEL_PATCH_FILE_2:+"$KERNEL_PATCH_FILE_2"}; do
        echo "Applying kernel patch file: $(realpath "$diagnostic_patch")"
        git -C "$KERNEL_WORKTREE" apply --check "$(realpath "$diagnostic_patch")"
        git -C "$KERNEL_WORKTREE" apply "$(realpath "$diagnostic_patch")"
    done
fi

if [ "$REQUIRE_STOCK_KMI_HARDENING" = "1" ]; then
    if [ "$(sha256sum "$STOCK_KMI_TRACE_PATCH_FILE" | awk '{ print $1 }')" != \
                "$STOCK_KMI_TRACE_PATCH_SHA256" ] ||
            ! git -C "$KERNEL_WORKTREE" apply --reverse --check \
            "$STOCK_KMI_TRACE_PATCH_FILE" ||
            [ "$(sha256sum "$STOCK_KMI_EMERGENCY_RECORD_PATCH_FILE" |
                awk '{ print $1 }')" != \
                "$STOCK_KMI_EMERGENCY_RECORD_PATCH_SHA256" ] ||
            ! git -C "$KERNEL_WORKTREE" apply --reverse --check \
                "$STOCK_KMI_EMERGENCY_RECORD_PATCH_FILE" ||
            [ "$(sha256sum "$STOCK_KMI_EMERGENCY_RECORD_DRIVER_SOURCE" |
                awk '{ print $1 }')" != \
                "$STOCK_KMI_EMERGENCY_RECORD_DRIVER_SHA256" ] ||
            ! cmp -s "$STOCK_KMI_EMERGENCY_RECORD_DRIVER_SOURCE" \
                "$KERNEL_WORKTREE/drivers/char/expose_emergency_record.c" ||
            ! git -C "$KERNEL_WORKTREE" diff --quiet ||
            [ -n "$(git -C "$KERNEL_WORKTREE" ls-files --others \
                --exclude-standard)" ] ||
            [ "$(git -C "$KERNEL_WORKTREE" diff --cached --name-only)" != \
                $'drivers/char/Kconfig\ndrivers/char/Makefile\ndrivers/char/expose_emergency_record.c\ninclude/trace/events/module.h' ] ||
            ! grep -Fq '__entry->sig_ok = module_sig_ok(mod);' \
                "$KERNEL_WORKTREE/include/trace/events/module.h" ||
            ! grep -Fq 'sig_ok=%d' \
                "$KERNEL_WORKTREE/include/trace/events/module.h" ||
            ! grep -Fq 'early_param("expose_emergency_record"' \
                "$KERNEL_WORKTREE/drivers/char/expose_emergency_record.c" ||
            ! grep -Fq 'memblock_mark_nomap' \
                "$KERNEL_WORKTREE/drivers/char/expose_emergency_record.c"; then
        echo "ERROR: Tier 3 trace plus emergency-record source set was not applied exactly" >&2
        exit 1
    fi
fi

if [ "$REQUIRE_STOCK_KMI_HARDENING" = "1" ]; then
    git -C "$KERNEL_WORKTREE" diff --cached --binary --no-ext-diff \
        >"$KERNEL_SOURCE_DIFF"
else
    git -C "$KERNEL_WORKTREE" diff --binary --no-ext-diff \
        >"$KERNEL_SOURCE_DIFF"
fi
KERNEL_SOURCE_DIFF_SHA256="$(
    sha256sum "$KERNEL_SOURCE_DIFF" | awk '{ print $1 }'
)"

rm -rf "$KERNEL_OUT"
mkdir -p "$KERNEL_OUT"
if [ -n "${MODULE_SIGNING_CERTS_STATE_DIR:-}" ]; then
    mkdir -p "$KERNEL_OUT/certs"
    for certs_state_file in \
            x509.genkey \
            signing_key.pem \
            .signing_key.pem.cmd \
            signing_key.x509 \
            .signing_key.x509.cmd; do
        cp -p "$MODULE_SIGNING_CERTS_STATE_DIR/$certs_state_file" \
            "$KERNEL_OUT/certs/$certs_state_file"
    done
    if [ "$(stat -c %Y "$KERNEL_OUT/certs/x509.genkey")" -gt \
            "$(stat -c %Y "$KERNEL_OUT/certs/signing_key.pem")" ]; then
        echo "ERROR: x509.genkey is newer than signing_key.pem; certs/Makefile's if_changed rule would regenerate the module-signing key and the build would not reproduce" >&2
        exit 1
    fi
fi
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
    "$KERNEL_WORKTREE/scripts/config" --file "$KERNEL_OUT/.config" --set-val INITRAMFS_ROOT_UID "$BUILTIN_INITRAMFS_ROOT_UID"
    "$KERNEL_WORKTREE/scripts/config" --file "$KERNEL_OUT/.config" --set-val INITRAMFS_ROOT_GID "$BUILTIN_INITRAMFS_ROOT_GID"
fi

if [ "$BUILTIN_ONLY_NO_INSTALLED_INITBOOT_OVERLAY_DIAGNOSTIC_ONLY" = "1" ]; then
    # @ref docs/nothing-rung1-boot-failure-investigation.md#the-banner-is-the-second-pass — skip the second pass that owns the terminal banner.
    "$KERNEL_WORKTREE/scripts/config" --file "$KERNEL_OUT/.config" \
        --enable INITRAMFS_FORCE
fi

if [ "$DISABLE_MODULE_SIG_PROTECT" = "1" ]; then
    "$KERNEL_WORKTREE/scripts/config" --file "$KERNEL_OUT/.config" --disable MODULE_SIG_PROTECT
fi

if [ "$REQUIRE_STOCK_KMI_HARDENING" = "1" ]; then
    # @ref LLP 0137#stock-kmi-kernel-module-contract — compile the reviewed
    # sink identity into the base kernel and require the same proof-bound range
    # on the command line. No repository default can select physical memory.
    "$KERNEL_WORKTREE/scripts/config" --file "$KERNEL_OUT/.config" \
        --enable EXPOSE_EMERGENCY_RECORD
    "$KERNEL_WORKTREE/scripts/config" --file "$KERNEL_OUT/.config" \
        --set-val EXPOSE_EMERGENCY_RECORD_MAJOR \
        "$STOCK_KMI_EMERGENCY_SINK1_MAJOR"
    "$KERNEL_WORKTREE/scripts/config" --file "$KERNEL_OUT/.config" \
        --set-val EXPOSE_EMERGENCY_RECORD_MINOR \
        "$STOCK_KMI_EMERGENCY_SINK1_MINOR"
    "$KERNEL_WORKTREE/scripts/config" --file "$KERNEL_OUT/.config" \
        --set-val EXPOSE_EMERGENCY_RECORD_PHYS_ADDR \
        "$STOCK_KMI_EMERGENCY_RECORD_PHYS_ADDR"
    "$KERNEL_WORKTREE/scripts/config" --file "$KERNEL_OUT/.config" \
        --set-val EXPOSE_EMERGENCY_RECORD_REGION_SIZE \
        "$STOCK_KMI_EMERGENCY_RECORD_REGION_SIZE"
    "$KERNEL_WORKTREE/scripts/config" --file "$KERNEL_OUT/.config" \
        --set-str EXPOSE_EMERGENCY_RECORD_PROVISIONING_SHA256 \
        "$STOCK_KMI_EMERGENCY_RECORD_PROVISIONING_SHA256"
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

if [ -n "${BUILTIN_INITRAMFS_DIR:-}" ]; then
    if ! grep -Fqx "CONFIG_INITRAMFS_SOURCE=\"$BUILTIN_INITRAMFS_DIR\"" "$KERNEL_OUT/.config"; then
        echo "ERROR: final CONFIG_INITRAMFS_SOURCE does not name the requested built-in initramfs directory" >&2
        echo "  expected: CONFIG_INITRAMFS_SOURCE=\"$BUILTIN_INITRAMFS_DIR\"" >&2
        sed -n '/^CONFIG_INITRAMFS_SOURCE=/p' "$KERNEL_OUT/.config" >&2
        exit 1
    fi
    for expected_config in \
        "CONFIG_INITRAMFS_ROOT_UID=$BUILTIN_INITRAMFS_ROOT_UID" \
        "CONFIG_INITRAMFS_ROOT_GID=$BUILTIN_INITRAMFS_ROOT_GID"; do
        if ! grep -Fqx "$expected_config" "$KERNEL_OUT/.config"; then
            config_key="${expected_config%%=*}"
            echo "ERROR: final $config_key does not map the effective builder identity to root" >&2
            echo "  expected: $expected_config" >&2
            sed -n "/^${config_key}=/p" "$KERNEL_OUT/.config" >&2
            exit 1
        fi
    done
fi
if [ "$BUILTIN_ONLY_NO_INSTALLED_INITBOOT_OVERLAY_DIAGNOSTIC_ONLY" = "1" ] &&
        ! grep -Fqx 'CONFIG_INITRAMFS_FORCE=y' "$KERNEL_OUT/.config"; then
    echo "ERROR: built-in-only diagnostic requires final CONFIG_INITRAMFS_FORCE=y" >&2
    sed -n '/^CONFIG_INITRAMFS_FORCE=/p;/^# CONFIG_INITRAMFS_FORCE is not set$/p' \
        "$KERNEL_OUT/.config" >&2
    exit 1
fi

echo "Kernel config summary:"
grep -E '^(# )?CONFIG_(MODULES|MODULE_SIG|MODULE_SIG_PROTECT|MODULE_SIG_FORCE|SYSTEM_TRUSTED_KEYS|SYSTEM_TRUSTED_KEYRING|SECONDARY_TRUSTED_KEYRING|FW_LOADER_USER_HELPER|EXTRA_FIRMWARE|FIRMWARE_IN_KERNEL|TRACING|TRACEPOINTS|EVENT_TRACING|FTRACE|KPROBES|KPROBE_EVENTS|KALLSYMS|PSTORE|PSTORE_RAM|PSTORE_PMSG|BOOT_CONFIG|OF|OF_FLATTREE|SYSFS|BLK_DEV_INITRD|INITRAMFS|TRIM_UNUSED_KSYMS|UNUSED_KSYMS_WHITELIST|EXPOSE_EMERGENCY_RECORD.*)' "$KERNEL_OUT/.config" || true
echo

FINAL_KERNEL_CONFIG_SHA256="$(sha256sum "$KERNEL_OUT/.config" | awk '{ print $1 }')"
COMPILER_BINARY="$(command -v clang)"
COMPILER_SHA256="$(sha256sum "$COMPILER_BINARY" | awk '{ print $1 }')"

if [ "$REQUIRE_STOCK_KMI_HARDENING" = "1" ]; then
    # @ref LLP 0137#stock-kmi-kernel-module-contract — a creditable kernel must
    # preserve protected-symbol enforcement and disable userspace firmware
    # fallback in the final olddefconfig output, not merely in the seed config.
    if [ "$DISABLE_MODULE_SIG_PROTECT" != "0" ]; then
        echo "ERROR: Tier 3 hardening forbids DISABLE_MODULE_SIG_PROTECT=1" >&2
        exit 1
    fi
    if [ -z "${SYSTEM_TRUSTED_KEYS:-}" ] ||
            [ -z "$SYSTEM_TRUSTED_KEYS_SHA256" ]; then
        echo "ERROR: Tier 3 hardening requires the reviewed stock trusted-key bundle" >&2
        exit 1
    fi
    if ! grep -qx 'CONFIG_MODULE_SIG_PROTECT=y' "$KERNEL_OUT/.config"; then
        echo "ERROR: Tier 3 hardening requires final CONFIG_MODULE_SIG_PROTECT=y" >&2
        exit 1
    fi
    if grep -Eq '^CONFIG_FW_LOADER_USER_HELPER(_FALLBACK)?=y$' "$KERNEL_OUT/.config"; then
        echo "ERROR: Tier 3 hardening requires firmware userspace fallback disabled" >&2
        exit 1
    fi
    # @ref LLP 0137#stock-kmi-kernel-module-contract — request-name tracing
    # is creditable only when the attested /lib/firmware store is the sole
    # possible byte source. Runtime separately requires firmware_class.path
    # to remain empty.
    if ! grep -qx 'CONFIG_EXTRA_FIRMWARE=""' "$KERNEL_OUT/.config" ||
            grep -qx 'CONFIG_FIRMWARE_IN_KERNEL=y' "$KERNEL_OUT/.config"; then
        echo "ERROR: Tier 3 hardening forbids built-in extra firmware" >&2
        exit 1
    fi
    for required_config in \
        MODULES \
        MODULE_SIG \
        TRACING \
        TRACEPOINTS \
        EVENT_TRACING \
        FTRACE \
        KPROBES \
        KPROBE_EVENTS \
        KALLSYMS \
        PSTORE \
        PSTORE_RAM \
        PSTORE_PMSG \
        BOOT_CONFIG \
        OF \
        OF_FLATTREE \
        SYSFS \
        EXPOSE_EMERGENCY_RECORD; do
        if ! grep -qx "CONFIG_${required_config}=y" "$KERNEL_OUT/.config"; then
            echo "ERROR: Tier 3 hardening requires final CONFIG_${required_config}=y" >&2
            exit 1
        fi
    done
    if ! python3 - \
            "$KERNEL_OUT/.config" \
            "$STOCK_KMI_EMERGENCY_SINK1_MAJOR" \
            "$STOCK_KMI_EMERGENCY_SINK1_MINOR" \
            "$STOCK_KMI_EMERGENCY_RECORD_PHYS_ADDR" \
            "$STOCK_KMI_EMERGENCY_RECORD_REGION_SIZE" \
            "$STOCK_KMI_EMERGENCY_RECORD_PROVISIONING_SHA256" <<'PY'
import sys

values = {}
with open(sys.argv[1], encoding="utf-8") as config:
    for line in config:
        if line.startswith("CONFIG_EXPOSE_EMERGENCY_RECORD_") and "=" in line:
            key, value = line.rstrip("\n").split("=", 1)
            values[key] = value

expected_numbers = {
    "CONFIG_EXPOSE_EMERGENCY_RECORD_MAJOR": int(sys.argv[2], 10),
    "CONFIG_EXPOSE_EMERGENCY_RECORD_MINOR": int(sys.argv[3], 10),
    "CONFIG_EXPOSE_EMERGENCY_RECORD_PHYS_ADDR": int(sys.argv[4], 16),
    "CONFIG_EXPOSE_EMERGENCY_RECORD_REGION_SIZE": int(sys.argv[5], 16),
}
for key, expected in expected_numbers.items():
    try:
        actual = int(values[key], 0)
    except (KeyError, ValueError):
        raise SystemExit(f"missing or malformed {key}")
    if actual != expected:
        raise SystemExit(f"{key} mismatch")
expected_proof = f'"{sys.argv[6]}"'
if values.get("CONFIG_EXPOSE_EMERGENCY_RECORD_PROVISIONING_SHA256") != expected_proof:
    raise SystemExit("emergency-record provisioning proof mismatch")
PY
    then
        echo "ERROR: final emergency-record config differs from reviewed physical/device/proof pins" >&2
        exit 1
    fi
    for required_pin in \
        "$STOCK_KMI_EXPECTED_KERNEL_CONFIG_SHA256" \
        "$STOCK_KMI_EXPECTED_KMI_SHA256" \
        "$STOCK_KMI_EXPECTED_ABI_SHA256" \
        "$STOCK_KMI_EXPECTED_COMPILER_SHA256" \
        "$STOCK_KMI_EXPECTED_MODULE_SIGNING_CERT_SHA256" \
        "$STOCK_KMI_EXPECTED_KERNEL_SOURCE_SHA256"; do
        if ! printf '%s\n' "$required_pin" | grep -Eq '^[0-9a-f]{64}$'; then
            echo "ERROR: Tier 3 hardening requires six lowercase SHA-256 identity pins" >&2
            exit 1
        fi
    done
    if [ "$FINAL_KERNEL_CONFIG_SHA256" != "$STOCK_KMI_EXPECTED_KERNEL_CONFIG_SHA256" ]; then
        echo "ERROR: final kernel config differs from reviewed Tier 3 identity" >&2
        exit 1
    fi
    if [ "$COMPILER_SHA256" != "$STOCK_KMI_EXPECTED_COMPILER_SHA256" ]; then
        echo "ERROR: compiler binary differs from reviewed Tier 3 identity" >&2
        exit 1
    fi
    if [ "$SYSTEM_TRUSTED_KEYS_SHA256" != "$STOCK_KMI_EXPECTED_MODULE_SIGNING_CERT_SHA256" ]; then
        echo "ERROR: trusted-key bundle differs from reviewed Tier 3 identity" >&2
        exit 1
    fi
fi

echo "Building kernel image"
make -C "$KERNEL_WORKTREE" O="$KERNEL_OUT" ARCH=arm64 LLVM=1 LLVM_IAS=1 -j"$MAKE_JOBS" >"$KERNEL_BUILD_LOG" 2>&1

KERNEL_IMAGE="$KERNEL_OUT/arch/arm64/boot/Image"
require_file "$KERNEL_IMAGE"

if [ -n "${BUILTIN_INITRAMFS_DIR:-}" ] &&
        [ -n "$BUILTIN_INITRAMFS_MTIME_EPOCH" ]; then
    BUILTIN_INITRAMFS_ARCHIVE="$KERNEL_OUT/usr/initramfs_data.cpio"
    require_file "$BUILTIN_INITRAMFS_ARCHIVE"
    builtin_initramfs_archive_facts="$(
        python3 - \
            "$BUILTIN_INITRAMFS_ARCHIVE" \
            "$BUILTIN_INITRAMFS_MANIFEST" \
            "$BUILTIN_INITRAMFS_MTIME_EPOCH" \
            "$BUILTIN_INITRAMFS_ENTRY_COUNT" \
            "$BUILTIN_INITRAMFS_REGULAR_FILE_COUNT" \
            "$BUILTIN_INITRAMFS_TOPOLOGY_SHA256" <<'PY'
import hashlib
import re
import stat
import sys

(
    archive_path,
    manifest_path,
    epoch_text,
    entry_text,
    regular_text,
    topology_text,
) = sys.argv[1:]
epoch = int(epoch_text, 10)
expected_entry_count = int(entry_text, 10)
expected_regular_count = int(regular_text, 10)

with open(manifest_path, "rb") as handle:
    lines = handle.read().splitlines()
expected_header = [
    b"builtin_initramfs_manifest_version=3",
    b"builtin_initramfs_dir=<normalized>",
    b"builtin_initramfs_mtime_epoch=" + epoch_text.encode("ascii"),
    b"builtin_initramfs_entry_count=" + entry_text.encode("ascii"),
    b"builtin_initramfs_regular_file_count=" + regular_text.encode("ascii"),
    b"builtin_initramfs_topology_sha256=" + topology_text.encode("ascii"),
]
if lines[:6] != expected_header:
    raise SystemExit("built-in initramfs manifest header mismatch")

metadata = {}
digests = {}
for line in lines[6:]:
    if len(line) >= 67 and line[64:66] == b"  ":
        digest = line[:64].decode("ascii")
        path = line[66:].decode("ascii")
        if not re.fullmatch(r"[0-9a-f]{64}", digest) or path in digests:
            raise SystemExit("built-in initramfs digest row mismatch")
        digests[path] = digest
        continue
    fields = line.split(b"\t", 3)
    if len(fields) != 4:
        raise SystemExit("built-in initramfs metadata row mismatch")
    timestamp, mode_raw, size_raw, framed_path = fields
    if (
        not re.fullmatch(epoch_text.encode("ascii") + rb"\.0+", timestamp)
        or not re.fullmatch(
            rb"[bcdlps-][r-][w-][xSs-][r-][w-][xSs-][r-][w-][xTt-]",
            mode_raw,
        )
        or not re.fullmatch(rb"0|[1-9][0-9]*", size_raw)
    ):
        raise SystemExit("built-in initramfs metadata field mismatch")
    path_raw, separator, target_raw = framed_path.partition(b" -> ")
    if not separator:
        raise SystemExit("built-in initramfs metadata path mismatch")
    path = path_raw.decode("ascii")
    target = target_raw.decode("ascii")
    if (
        path in metadata
        or path.startswith("/")
        or (path and any(part in {"", ".", ".."} for part in path.split("/")))
        or (mode_raw.startswith(b"l") and not target)
        or (not mode_raw.startswith(b"l") and target)
    ):
        raise SystemExit("built-in initramfs metadata path mismatch")
    metadata[path] = (
        mode_raw.decode("ascii"),
        int(size_raw.decode("ascii"), 10),
        target,
    )

regular_paths = {path for path, facts in metadata.items() if facts[0].startswith("-")}
if (
    len(metadata) != expected_entry_count
    or len(regular_paths) != expected_regular_count
    or set(digests) != regular_paths
    or "" not in metadata
):
    raise SystemExit("built-in initramfs manifest topology mismatch")

topology = bytearray(b"builtin-initramfs-topology-v1\0")
for path in sorted(metadata):
    mode, _size, target = metadata[path]
    topology.extend(
        mode.encode("ascii")
        + b"\0"
        + path.encode("ascii")
        + b"\0"
        + target.encode("ascii")
        + b"\0"
    )
if hashlib.sha256(topology).hexdigest() != topology_text:
    raise SystemExit("built-in initramfs topology digest mismatch")

with open(archive_path, "rb") as handle:
    archive_bytes = handle.read()
offset = 0
archive = {}
while True:
    header = archive_bytes[offset : offset + 110]
    if len(header) != 110 or header[:6] not in {b"070701", b"070702"}:
        raise SystemExit("built-in initramfs newc header mismatch")
    try:
        values = [
            int(header[6 + index * 8 : 14 + index * 8], 16)
            for index in range(13)
        ]
    except ValueError as error:
        raise SystemExit("built-in initramfs newc field mismatch") from error
    mode, mtime, data_size, name_size = (
        values[1], values[5], values[6], values[11]
    )
    offset += 110
    name_raw = archive_bytes[offset : offset + name_size]
    if len(name_raw) != name_size or not name_raw.endswith(b"\0"):
        raise SystemExit("built-in initramfs newc name mismatch")
    offset += name_size
    offset = (offset + 3) & ~3
    data = archive_bytes[offset : offset + data_size]
    if len(data) != data_size:
        raise SystemExit("built-in initramfs newc data mismatch")
    offset += data_size
    offset = (offset + 3) & ~3
    name = name_raw[:-1].decode("ascii")
    if name == "TRAILER!!!":
        if data_size != 0:
            raise SystemExit("built-in initramfs trailer mismatch")
        break
    if name in archive:
        raise SystemExit("duplicate built-in initramfs archive path")
    archive[name] = (mode, mtime, data)

if any(archive_bytes[offset:]):
    raise SystemExit("built-in initramfs archive has nonzero trailing bytes")
if set(archive) != set(metadata) - {""}:
    raise SystemExit("built-in initramfs archive topology mismatch")

archive_regular_count = 0
for path, (mode, mtime, data) in archive.items():
    expected_mode, expected_size, expected_target = metadata[path]
    if stat.filemode(mode) != expected_mode or mtime != epoch:
        raise SystemExit("built-in initramfs archive metadata mismatch")
    if stat.S_ISREG(mode):
        archive_regular_count += 1
        if len(data) != expected_size or hashlib.sha256(data).hexdigest() != digests[path]:
            raise SystemExit("built-in initramfs archive file mismatch")
    elif stat.S_ISLNK(mode):
        expected_link_data = expected_target.encode("ascii") + b"\0"
        if len(data) != expected_size + 1 or data != expected_link_data:
            raise SystemExit("built-in initramfs archive symlink mismatch")
    elif data:
        raise SystemExit("built-in initramfs archive special-file data mismatch")

if len(archive) != expected_entry_count - 1 or archive_regular_count != expected_regular_count:
    raise SystemExit("built-in initramfs archive count mismatch")
print(len(archive), archive_regular_count)
PY
    )"
    read -r BUILTIN_INITRAMFS_ARCHIVE_ENTRY_COUNT \
        BUILTIN_INITRAMFS_ARCHIVE_REGULAR_FILE_COUNT \
        <<<"$builtin_initramfs_archive_facts"
    BUILTIN_INITRAMFS_ARCHIVE_SHA256="$(
        sha256sum "$BUILTIN_INITRAMFS_ARCHIVE" | awk '{ print $1 }'
    )"
    BUILTIN_INITRAMFS_ARCHIVE_VERIFIED="yes"
fi

if [ -f "$KERNEL_OUT/certs/signing_key.pem" ]; then
    MODULE_SIGNING_KEY_SHA256="$(sha256sum "$KERNEL_OUT/certs/signing_key.pem" | awk '{ print $1 }')"
fi
if [ -f "$KERNEL_OUT/certs/signing_key.x509" ]; then
    MODULE_SIGNING_CERT_SHA256="$(sha256sum "$KERNEL_OUT/certs/signing_key.x509" | awk '{ print $1 }')"
    if ! MODULE_SIGNING_CERT_FINGERPRINT="$(
        openssl x509 -inform DER -in "$KERNEL_OUT/certs/signing_key.x509" \
            -noout -fingerprint -sha256 2>/dev/null | sed 's/^[^=]*=//'
    )"; then
        MODULE_SIGNING_CERT_FINGERPRINT=""
    fi
fi

if [ "$REQUIRE_STOCK_KMI_HARDENING" = "1" ]; then
    if [ "$(sha256sum "$COMPILER_BINARY" | awk '{ print $1 }')" != \
                "$STOCK_KMI_EXPECTED_COMPILER_SHA256" ] ||
            [ "$(sha256sum "$SYSTEM_TRUSTED_KEYS" | awk '{ print $1 }')" != \
                "$STOCK_KMI_EXPECTED_MODULE_SIGNING_CERT_SHA256" ] ||
            [ "$(sha256sum "$STOCK_KMI_TRACE_PATCH_FILE" | awk '{ print $1 }')" != \
                "$STOCK_KMI_TRACE_PATCH_SHA256" ] ||
            ! git -C "$KERNEL_WORKTREE" apply --reverse --check \
                "$STOCK_KMI_TRACE_PATCH_FILE" ||
            [ "$(sha256sum "$STOCK_KMI_EMERGENCY_RECORD_PATCH_FILE" |
                awk '{ print $1 }')" != \
                "$STOCK_KMI_EMERGENCY_RECORD_PATCH_SHA256" ] ||
            ! git -C "$KERNEL_WORKTREE" apply --reverse --check \
                "$STOCK_KMI_EMERGENCY_RECORD_PATCH_FILE" ||
            [ "$(sha256sum "$STOCK_KMI_EMERGENCY_RECORD_DRIVER_SOURCE" |
                awk '{ print $1 }')" != \
                "$STOCK_KMI_EMERGENCY_RECORD_DRIVER_SHA256" ] ||
            ! cmp -s "$STOCK_KMI_EMERGENCY_RECORD_DRIVER_SOURCE" \
                "$KERNEL_WORKTREE/drivers/char/expose_emergency_record.c" ||
            ! git -C "$KERNEL_WORKTREE" diff --quiet ||
            [ -n "$(git -C "$KERNEL_WORKTREE" ls-files --others \
                --exclude-standard)" ] ||
            [ "$(git -C "$KERNEL_WORKTREE" diff --cached --name-only)" != \
                $'drivers/char/Kconfig\ndrivers/char/Makefile\ndrivers/char/expose_emergency_record.c\ninclude/trace/events/module.h' ] ||
            [ "$(git -C "$KERNEL_WORKTREE" diff --cached --binary \
                    --no-ext-diff | sha256sum | awk '{ print $1 }')" != \
                "$KERNEL_SOURCE_DIFF_SHA256" ]; then
        echo "ERROR: Tier 3 compiler, trusted key, or pinned source set changed during the kernel build" >&2
        exit 1
    fi
    require_file "$KERNEL_OUT/System.map"
    if ! awk '$3 == "_request_firmware" { found = 1 } END { exit found ? 0 : 1 }' \
            "$KERNEL_OUT/System.map"; then
        echo "ERROR: built kernel does not expose _request_firmware for the firmware-request monitor" >&2
        exit 1
    fi
    if ! awk '$3 ~ /^expose_emergency_record_init($|[.])/{ found = 1 }
            END { exit found ? 0 : 1 }' "$KERNEL_OUT/System.map"; then
        echo "ERROR: built kernel does not contain the built-in emergency-record driver" >&2
        exit 1
    fi
fi

KERNEL_SHA256="$(sha256sum "$KERNEL_IMAGE" | awk '{ print $1 }')"
KERNEL_SIZE="$(stat -c '%s' "$KERNEL_IMAGE")"
KERNEL_RELEASE="$(sed -n 's/^#define UTS_RELEASE "\(.*\)"/\1/p' "$KERNEL_OUT/include/generated/utsrelease.h" | head -1)"
if [ "$REQUIRE_STOCK_KMI_HARDENING" = "1" ]; then
    KERNEL_DIFF_STAT="$(
        git -C "$KERNEL_WORKTREE" diff --cached --stat |
            tr '\n' ';' |
            sed 's/;*$//'
    )"
else
    KERNEL_DIFF_STAT="$(
        git -C "$KERNEL_WORKTREE" diff --stat |
            tr '\n' ';' |
            sed 's/;*$//'
    )"
fi
TOOLCHAIN_VERSION="$(clang --version | head -1)"
PAHOLE_VERSION="$(pahole --version)"
MODULE_SYMVERS_LINES="<missing>"
ABI_SYMBOLS="<missing>"
MODULE_SYMVERS_SHA256="<missing>"
ABI_SYMLIST_SHA256="<missing>"

if [ -f "$KERNEL_OUT/Module.symvers" ]; then
    MODULE_SYMVERS_LINES="$(wc -l <"$KERNEL_OUT/Module.symvers")"
    MODULE_SYMVERS_SHA256="$(sha256sum "$KERNEL_OUT/Module.symvers" | awk '{ print $1 }')"
fi

if [ -f "$KERNEL_OUT/abi_symbollist.raw" ]; then
    ABI_SYMBOLS="$(wc -l <"$KERNEL_OUT/abi_symbollist.raw")"
    ABI_SYMLIST_SHA256="$(sha256sum "$KERNEL_OUT/abi_symbollist.raw" | awk '{ print $1 }')"
fi

if [ "$REQUIRE_STOCK_KMI_HARDENING" = "1" ]; then
    if [ "$MODULE_SYMVERS_SHA256" != "$STOCK_KMI_EXPECTED_KMI_SHA256" ]; then
        echo "ERROR: Module.symvers differs from reviewed Tier 3 KMI identity" >&2
        exit 1
    fi
    if [ "$ABI_SYMLIST_SHA256" != "$STOCK_KMI_EXPECTED_ABI_SHA256" ]; then
        echo "ERROR: ABI allowlist differs from reviewed Tier 3 KMI identity" >&2
        exit 1
    fi
fi

INPUT_SHA256="$(sha256sum "$INPUT_BOOT_IMAGE" | awk '{ print $1 }')"
INPUT_SIZE="$(stat -c '%s' "$INPUT_BOOT_IMAGE")"
if [ "$REQUIRE_STOCK_KMI_HARDENING" = "1" ] &&
        [ "$INPUT_SHA256" != "$STOCK_KMI_EXPECTED_STOCK_BOOT_SHA256" ]; then
    echo "ERROR: pinned stock boot snapshot changed before consumption" >&2
    exit 1
fi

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
if [ "$REQUIRE_STOCK_KMI_HARDENING" = "1" ] &&
        [ "$(sha256sum "$INPUT_BOOT_IMAGE" | awk '{ print $1 }')" != \
            "$STOCK_KMI_EXPECTED_STOCK_BOOT_SHA256" ]; then
    echo "ERROR: pinned stock boot snapshot changed during consumption" >&2
    exit 1
fi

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

if [ "$REQUIRE_STOCK_KMI_HARDENING" = "1" ]; then
    verified_cmdline_token="$(arg_token --cmdline "${VERIFY_MKBOOTIMG_ARGS[@]}")"
    if [ "$verified_cmdline_token" = "absent:" ] ||
            ! python3 - \
                "${verified_cmdline_token#*:}" \
                "$STOCK_KMI_EMERGENCY_RECORD_CMDLINE_TOKEN" <<'PY'
import sys

tokens = sys.argv[1].split()
expected = sys.argv[2]
matches = [token for token in tokens if token.startswith("expose_emergency_record=")]
if matches != [expected]:
    raise SystemExit("final cmdline lacks the one exact proof-bound emergency-record token")
PY
    then
        echo "ERROR: repacked Tier 3 boot image changed or omitted the emergency-record reservation" >&2
        exit 1
    fi
fi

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
    echo "input_boot_image=$INPUT_BOOT_SOURCE_IMAGE"
    echo "output_dir=$OUT_DIR"
    echo "repo_root=$REPO_ROOT"
    echo "repo_commit=$REPO_COMMIT"
    echo "repo_dirty=$REPO_DIRTY"
    echo "host=$(hostname)"
    echo "timestamp_utc=$STAMP"
    echo "kernel_base_dir=$KERNEL_BASE_DIR"
    echo "kernel_commit=$KERNEL_COMMIT"
    echo "kernel_source_archive_sha256=$KERNEL_SOURCE_ARCHIVE_SHA256"
    echo "stock_kmi_trace_patch_file=$STOCK_KMI_TRACE_PATCH_FILE"
    echo "stock_kmi_trace_patch_sha256=$STOCK_KMI_TRACE_PATCH_SHA256"
    echo "stock_kmi_emergency_record_patch_file=$STOCK_KMI_EMERGENCY_RECORD_PATCH_FILE"
    echo "stock_kmi_emergency_record_patch_sha256=$STOCK_KMI_EMERGENCY_RECORD_PATCH_SHA256"
    echo "stock_kmi_emergency_record_driver_source=$STOCK_KMI_EMERGENCY_RECORD_DRIVER_SOURCE"
    echo "stock_kmi_emergency_record_driver_sha256=$STOCK_KMI_EMERGENCY_RECORD_DRIVER_SHA256"
    echo "stock_kmi_emergency_record_provisioning=$STOCK_KMI_EMERGENCY_RECORD_PROVISIONING"
    echo "stock_kmi_emergency_record_provisioning_sha256=$STOCK_KMI_EMERGENCY_RECORD_PROVISIONING_SHA256"
    echo "stock_kmi_emergency_record_phys_addr=$STOCK_KMI_EMERGENCY_RECORD_PHYS_ADDR"
    echo "stock_kmi_emergency_record_region_size=$STOCK_KMI_EMERGENCY_RECORD_REGION_SIZE"
    echo "stock_kmi_emergency_record_major=$STOCK_KMI_EMERGENCY_SINK1_MAJOR"
    echo "stock_kmi_emergency_record_minor=$STOCK_KMI_EMERGENCY_SINK1_MINOR"
    echo "stock_kmi_kernel_source_identity_sha256=$KERNEL_SOURCE_SHA256"
    echo "kernel_worktree=$KERNEL_WORKTREE"
    echo "kernel_out=$KERNEL_OUT"
    echo "kernel_config=$KERNEL_CONFIG"
    echo "abi_symbollist=${ABI_SYMLIST:-}"
    echo "kernel_patch_file=${KERNEL_PATCH_FILE:-}"
    echo "kernel_patch_file_2=${KERNEL_PATCH_FILE_2:-}"
    echo "prinfo_marker=${PRINFO_MARKER:-}"
    echo "system_trusted_keys=${SYSTEM_TRUSTED_KEYS:-}"
    echo "system_trusted_keys_sha256=$SYSTEM_TRUSTED_KEYS_SHA256"
    echo "system_trusted_keys_x509_sha256=$SYSTEM_TRUSTED_KEYS_X509_FINGERPRINT"
    echo "system_trusted_keys_subject=$SYSTEM_TRUSTED_KEYS_SUBJECT"
    echo "module_signing_key_pinned=$MODULE_SIGNING_KEY_PINNED"
    echo "module_signing_certs_state_dir=${MODULE_SIGNING_CERTS_STATE_DIR:-}"
    echo "module_signing_key_sha256=$MODULE_SIGNING_KEY_SHA256"
    echo "module_signing_cert_sha256=$MODULE_SIGNING_CERT_SHA256"
    echo "module_signing_cert_fingerprint=$MODULE_SIGNING_CERT_FINGERPRINT"
    echo "boot_ramdisk_image=${BOOT_RAMDISK_IMAGE:-}"
    echo "boot_ramdisk_sha256=$BOOT_RAMDISK_SHA256"
    echo "boot_ramdisk_size_bytes=$BOOT_RAMDISK_SIZE"
    echo "builtin_initramfs_dir=${BUILTIN_INITRAMFS_DIR:-}"
    echo "builtin_initramfs_manifest=${BUILTIN_INITRAMFS_DIR:+$BUILTIN_INITRAMFS_MANIFEST}"
    echo "builtin_initramfs_manifest_sha256=$BUILTIN_INITRAMFS_MANIFEST_SHA256"
    echo "builtin_initramfs_root_uid=$BUILTIN_INITRAMFS_ROOT_UID"
    echo "builtin_initramfs_root_gid=$BUILTIN_INITRAMFS_ROOT_GID"
    echo "builtin_initramfs_mtime_epoch=${BUILTIN_INITRAMFS_MTIME_EPOCH:-}"
    echo "builtin_initramfs_entry_count=$BUILTIN_INITRAMFS_ENTRY_COUNT"
    echo "builtin_initramfs_regular_file_count=$BUILTIN_INITRAMFS_REGULAR_FILE_COUNT"
    echo "builtin_initramfs_topology_sha256=$BUILTIN_INITRAMFS_TOPOLOGY_SHA256"
    echo "builtin_initramfs_archive_entry_count=$BUILTIN_INITRAMFS_ARCHIVE_ENTRY_COUNT"
    echo "builtin_initramfs_archive_regular_file_count=$BUILTIN_INITRAMFS_ARCHIVE_REGULAR_FILE_COUNT"
    echo "builtin_initramfs_archive_sha256=$BUILTIN_INITRAMFS_ARCHIVE_SHA256"
    echo "builtin_initramfs_archive_verified=$BUILTIN_INITRAMFS_ARCHIVE_VERIFIED"
    echo "boot_cmdline_append=${BOOT_CMDLINE_APPEND:-}"
    echo "boot_cmdline_override=${BOOT_CMDLINE_OVERRIDE:-}"
    echo "disable_module_sig_protect=$DISABLE_MODULE_SIG_PROTECT"
    echo "require_stock_kmi_hardening=$REQUIRE_STOCK_KMI_HARDENING"
    echo "builtin_only_no_installed_initboot_overlay_diagnostic_only=$BUILTIN_ONLY_NO_INSTALLED_INITBOOT_OVERLAY_DIAGNOSTIC_ONLY"
    echo "stock_kmi_expected_kernel_config_sha256=$STOCK_KMI_EXPECTED_KERNEL_CONFIG_SHA256"
    echo "stock_kmi_expected_kmi_sha256=$STOCK_KMI_EXPECTED_KMI_SHA256"
    echo "stock_kmi_expected_abi_sha256=$STOCK_KMI_EXPECTED_ABI_SHA256"
    echo "stock_kmi_expected_compiler_sha256=$STOCK_KMI_EXPECTED_COMPILER_SHA256"
    echo "stock_kmi_expected_module_signing_cert_sha256=$STOCK_KMI_EXPECTED_MODULE_SIGNING_CERT_SHA256"
    echo "stock_kmi_expected_kernel_source_sha256=$STOCK_KMI_EXPECTED_KERNEL_SOURCE_SHA256"
    echo "stock_kmi_expected_stock_boot_sha256=$STOCK_KMI_EXPECTED_STOCK_BOOT_SHA256"
    echo "kbuild_build_user=$KERNEL_BUILD_USER"
    echo "kbuild_build_host=$KERNEL_BUILD_HOST"
    echo "kbuild_build_timestamp=$KERNEL_BUILD_TIMESTAMP"
    echo "kcflags=$KCFLAGS"
    echo "make_jobs=$MAKE_JOBS"
    echo "lc_all=${LC_ALL:-}"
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
    echo "stock_input_image_path=$INPUT_BOOT_SOURCE_IMAGE"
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
    echo "kernel_source_archive_sha256=$KERNEL_SOURCE_ARCHIVE_SHA256"
    echo "stock_kmi_trace_patch_sha256=$STOCK_KMI_TRACE_PATCH_SHA256"
    echo "stock_kmi_emergency_record_patch_sha256=$STOCK_KMI_EMERGENCY_RECORD_PATCH_SHA256"
    echo "stock_kmi_emergency_record_driver_sha256=$STOCK_KMI_EMERGENCY_RECORD_DRIVER_SHA256"
    echo "stock_kmi_emergency_record_provisioning=$STOCK_KMI_EMERGENCY_RECORD_PROVISIONING"
    echo "stock_kmi_emergency_record_provisioning_sha256=$STOCK_KMI_EMERGENCY_RECORD_PROVISIONING_SHA256"
    echo "stock_kmi_emergency_record_phys_addr=$STOCK_KMI_EMERGENCY_RECORD_PHYS_ADDR"
    echo "stock_kmi_emergency_record_region_size=$STOCK_KMI_EMERGENCY_RECORD_REGION_SIZE"
    echo "stock_kmi_emergency_record_device=$STOCK_KMI_EMERGENCY_SINK1_MAJOR:$STOCK_KMI_EMERGENCY_SINK1_MINOR"
    echo "stock_kmi_kernel_source_identity_sha256=$KERNEL_SOURCE_SHA256"
    echo "kernel_source_diff=$KERNEL_SOURCE_DIFF"
    echo "kernel_source_diff_sha256=$KERNEL_SOURCE_DIFF_SHA256"
    echo "kernel_source_diff_stat=$KERNEL_DIFF_STAT"
    echo "disable_module_sig_protect=$DISABLE_MODULE_SIG_PROTECT"
    echo "require_stock_kmi_hardening=$REQUIRE_STOCK_KMI_HARDENING"
    echo "diagnostic_config_delta=CONFIG_MODULE_SIG_PROTECT=$(if [ "$DISABLE_MODULE_SIG_PROTECT" = "1" ]; then echo n; else echo preserved; fi)"
    echo "builtin_initramfs_force=$(if [ "$BUILTIN_ONLY_NO_INSTALLED_INITBOOT_OVERLAY_DIAGNOSTIC_ONLY" = "1" ]; then echo y; else echo preserved; fi)"
    echo "bootloader_initrd_overlay=$(if [ "$BUILTIN_ONLY_NO_INSTALLED_INITBOOT_OVERLAY_DIAGNOSTIC_ONLY" = "1" ]; then echo skipped; else echo preserved; fi)"
    echo "final_kernel_config_sha256=$FINAL_KERNEL_CONFIG_SHA256"
    echo "compiler_binary=$COMPILER_BINARY"
    echo "compiler_binary_sha256=$COMPILER_SHA256"
    echo "system_trusted_keys=${SYSTEM_TRUSTED_KEYS:-}"
    echo "system_trusted_keys_sha256=$SYSTEM_TRUSTED_KEYS_SHA256"
    echo "system_trusted_keys_x509_sha256=$SYSTEM_TRUSTED_KEYS_X509_FINGERPRINT"
    echo "system_trusted_keys_subject=$SYSTEM_TRUSTED_KEYS_SUBJECT"
    echo "module_signing_key_pinned=$MODULE_SIGNING_KEY_PINNED"
    echo "module_signing_certs_state_dir=${MODULE_SIGNING_CERTS_STATE_DIR:-}"
    echo "module_signing_key_sha256=$MODULE_SIGNING_KEY_SHA256"
    echo "module_signing_cert_sha256=$MODULE_SIGNING_CERT_SHA256"
    echo "module_signing_cert_fingerprint=$MODULE_SIGNING_CERT_FINGERPRINT"
    echo "boot_ramdisk_image=${BOOT_RAMDISK_IMAGE:-}"
    echo "boot_ramdisk_sha256=$BOOT_RAMDISK_SHA256"
    echo "boot_ramdisk_size_bytes=$BOOT_RAMDISK_SIZE"
    echo "builtin_initramfs_dir=${BUILTIN_INITRAMFS_DIR:-}"
    echo "builtin_initramfs_manifest=${BUILTIN_INITRAMFS_DIR:+$BUILTIN_INITRAMFS_MANIFEST}"
    echo "builtin_initramfs_manifest_sha256=$BUILTIN_INITRAMFS_MANIFEST_SHA256"
    echo "builtin_initramfs_root_uid=$BUILTIN_INITRAMFS_ROOT_UID"
    echo "builtin_initramfs_root_gid=$BUILTIN_INITRAMFS_ROOT_GID"
    echo "builtin_initramfs_mtime_epoch=${BUILTIN_INITRAMFS_MTIME_EPOCH:-}"
    echo "builtin_initramfs_entry_count=$BUILTIN_INITRAMFS_ENTRY_COUNT"
    echo "builtin_initramfs_regular_file_count=$BUILTIN_INITRAMFS_REGULAR_FILE_COUNT"
    echo "builtin_initramfs_topology_sha256=$BUILTIN_INITRAMFS_TOPOLOGY_SHA256"
    echo "builtin_initramfs_archive_entry_count=$BUILTIN_INITRAMFS_ARCHIVE_ENTRY_COUNT"
    echo "builtin_initramfs_archive_regular_file_count=$BUILTIN_INITRAMFS_ARCHIVE_REGULAR_FILE_COUNT"
    echo "builtin_initramfs_archive_sha256=$BUILTIN_INITRAMFS_ARCHIVE_SHA256"
    echo "builtin_initramfs_archive_verified=$BUILTIN_INITRAMFS_ARCHIVE_VERIFIED"
    echo "boot_cmdline_append=${BOOT_CMDLINE_APPEND:-}"
    echo "boot_cmdline_override=${BOOT_CMDLINE_OVERRIDE:-}"
    echo "replacement_kernel_module_symvers_lines=$MODULE_SYMVERS_LINES"
    echo "replacement_kernel_module_symvers_sha256=$MODULE_SYMVERS_SHA256"
    echo "replacement_kernel_abi_symbols=$ABI_SYMBOLS"
    echo "replacement_kernel_abi_sha256=$ABI_SYMLIST_SHA256"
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
if [ "$REQUIRE_STOCK_KMI_HARDENING" = "1" ]; then
    echo "  stock_kmi_emergency_record_provisioning=$STOCK_KMI_EMERGENCY_RECORD_PROVISIONING"
fi
echo "  kernel_source_diff=$KERNEL_SOURCE_DIFF"
echo "  replacement_kernel_sha256=$KERNEL_SHA256"
echo "  output_sha256=$OUTPUT_SHA256"
echo "  output_size_bytes=$OUTPUT_SIZE"
