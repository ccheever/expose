#!/bin/bash
# Expose OS - Pixel 10 Pro XL footer-aware init_boot wrapper probe builder
# @ref LLP 0105#phase-1-boot-chain-and-observability — early-userspace work should stay narrowly scoped and evidence-driven
# @ref LLP 0108#footer-aware-bootimg--phase-0-initramfs-probe — boot.img cmdline control is proven, but custom boot.img ramdisks still lack execution evidence, so init_boot is the likely next control point
# @ref LLP 0116#progress-note-expose-init-pid-1-init_boot-handoff-under-commongki-2026-04-29 — Pixel can run expose-init as PID 1 through init_boot while source common/GKI is active
# @ref LLP 0120#d1-display-path-decision-all-active-lanes — Pixel D1b needs structured pre-keyboard display/console status in the proven init_boot wrapper lane

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
PIXEL_FACTORY_SUBDIR="${PIXEL_FACTORY_SUBDIR:-pixel-10-pro-xl}"
PIXEL_FACTORY_BUNDLE_GLOB="${PIXEL_FACTORY_BUNDLE_GLOB:-mustang-*}"
PIXEL_IMAGE_LABEL="${PIXEL_IMAGE_LABEL:-pixel-10-pro-xl}"
PIXEL_PROBE_TAG_PREFIX="${PIXEL_PROBE_TAG_PREFIX:-pixel10xl}"
FACTORY_ROOT="$EXPOSE_BUILD_ROOT/firmware/$PIXEL_FACTORY_SUBDIR/factory-images"
DEFAULT_STAGED_BUNDLE_DIR="$(
    ls -dt "$FACTORY_ROOT"/$PIXEL_FACTORY_BUNDLE_GLOB 2>/dev/null | head -1 || true
)"
STAGED_BUNDLE_DIR="${STAGED_BUNDLE_DIR:-$DEFAULT_STAGED_BUNDLE_DIR}"
STOCK_INIT_BOOT_IMAGE="${STOCK_INIT_BOOT_IMAGE:-$STAGED_BUNDLE_DIR/unpacked/image/init_boot.img}"
WORK_DIR="${WORK_DIR:-$EXPOSE_BUILD_ROOT/images/$PIXEL_IMAGE_LABEL-init-boot-probe-work}"
UNPACK_DIR="$WORK_DIR/unpack"
ROOT_DIR="$WORK_DIR/root"
MERGED_CPIO="$WORK_DIR/merged.cpio"
MERGED_RAMDISK="$WORK_DIR/merged-ramdisk.lz4"
OUTPUT_IMAGE="${OUTPUT_IMAGE:-$EXPOSE_BUILD_ROOT/images/$PIXEL_IMAGE_LABEL-init-boot-probe.img}"
AVB_INFO_FILE="$WORK_DIR/stock-init-boot-avb-info.txt"
VERIFY_INFO_FILE="$WORK_DIR/verify-info.txt"
AVBTOOL_PY="${AVBTOOL_PY:-}"
AARCH64_CC="${AARCH64_CC:-aarch64-linux-gnu-gcc}"
EXPOSE_INIT_SOURCE="${EXPOSE_INIT_SOURCE:-$REPO_ROOT/src/phase0/nothing-builtin-init/expose-init.c}"
EXPOSE_INIT_STAGE0_SECONDS="${EXPOSE_INIT_STAGE0_SECONDS:-3}"
EXPOSE_INIT_ENABLE_PMSG_EVIDENCE="${EXPOSE_INIT_ENABLE_PMSG_EVIDENCE:-1}"
EXPOSE_INIT_ENABLE_EXPLICIT_DEV="${EXPOSE_INIT_ENABLE_EXPLICIT_DEV:-1}"
EXPOSE_INIT_ENABLE_INSPECT_BY_NAME="${EXPOSE_INIT_ENABLE_INSPECT_BY_NAME:-0}"
EXPOSE_INIT_ENABLE_LOAD_VENDOR_MODULES="${EXPOSE_INIT_ENABLE_LOAD_VENDOR_MODULES:-0}"
EXPOSE_INIT_MODULE_LOAD_LIST_PATH="${EXPOSE_INIT_MODULE_LOAD_LIST_PATH:-/expose-modules.load}"
EXPOSE_INIT_MODULE_LOAD_SOURCE="${EXPOSE_INIT_MODULE_LOAD_SOURCE:-}"
EXPOSE_INIT_MODULE_BASE_DIR="${EXPOSE_INIT_MODULE_BASE_DIR:-/lib/modules}"
EXPOSE_INIT_MODULE_LOAD_PASSES="${EXPOSE_INIT_MODULE_LOAD_PASSES:-4}"
EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR="${EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR:-}"
EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE="${EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE:-}"
EXPOSE_INIT_EXTRA_MODULE_BASE_DIR="${EXPOSE_INIT_EXTRA_MODULE_BASE_DIR:-}"
EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE="${EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE:-}"
EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE_DIR="${EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE_DIR:-}"
EXPOSE_INIT_EXTRA_FIRMWARE_BASE_DIR="${EXPOSE_INIT_EXTRA_FIRMWARE_BASE_DIR:-}"
EXPOSE_INIT_ENABLE_STORAGE_PROBE="${EXPOSE_INIT_ENABLE_STORAGE_PROBE:-0}"
EXPOSE_INIT_ENABLE_UFS_DRIVER_DIAG="${EXPOSE_INIT_ENABLE_UFS_DRIVER_DIAG:-0}"
EXPOSE_INIT_ENABLE_DISPLAY_DRIVER_DIAG="${EXPOSE_INIT_ENABLE_DISPLAY_DRIVER_DIAG:-0}"
EXPOSE_INIT_ENABLE_DISPLAY_SUPPLIER_BIND_DIAG="${EXPOSE_INIT_ENABLE_DISPLAY_SUPPLIER_BIND_DIAG:-0}"
EXPOSE_INIT_ENABLE_PRE_KEYBOARD_STATUS="${EXPOSE_INIT_ENABLE_PRE_KEYBOARD_STATUS:-0}"
EXPOSE_INIT_ENABLE_CONTROL_PLANE="${EXPOSE_INIT_ENABLE_CONTROL_PLANE:-0}"
EXPOSE_INIT_STAGE0_CONTROL_SECONDS="${EXPOSE_INIT_STAGE0_CONTROL_SECONDS:-8}"
EXPOSE_INIT_ENABLE_DURABLE_EVIDENCE="${EXPOSE_INIT_ENABLE_DURABLE_EVIDENCE:-0}"
EXPOSE_INIT_ENABLE_EXIT_BOOTLOADER="${EXPOSE_INIT_ENABLE_EXIT_BOOTLOADER:-0}"
EXPOSE_INIT_ENABLE_PAYLOAD="${EXPOSE_INIT_ENABLE_PAYLOAD:-0}"
EXPOSE_INIT_PAYLOAD_TOOL_SOURCE="${EXPOSE_INIT_PAYLOAD_TOOL_SOURCE:-$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-tool.c}"
EXPOSE_INIT_PAYLOAD_RC_SOURCE="${EXPOSE_INIT_PAYLOAD_RC_SOURCE:-$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-rc}"
EXPOSE_INIT_ENABLE_USB_CONTROL="${EXPOSE_INIT_ENABLE_USB_CONTROL:-0}"
EXPOSE_INIT_ENABLE_USB_CONTROL_BIND="${EXPOSE_INIT_ENABLE_USB_CONTROL_BIND:-0}"
EXPOSE_INIT_ENABLE_USB_GADGET_NCM="${EXPOSE_INIT_ENABLE_USB_GADGET_NCM:-0}"
EXPOSE_INIT_ENABLE_USB_GADGET_HID="${EXPOSE_INIT_ENABLE_USB_GADGET_HID:-0}"
EXPOSE_INIT_ENABLE_USB_ROLE_FORCE="${EXPOSE_INIT_ENABLE_USB_ROLE_FORCE:-0}"
EXPOSE_INIT_USB_ROLE_FORCE_INTERVAL="${EXPOSE_INIT_USB_ROLE_FORCE_INTERVAL:-5}"
EXPOSE_INIT_ENABLE_USB_DRIVER_DIAG="${EXPOSE_INIT_ENABLE_USB_DRIVER_DIAG:-0}"
EXPOSE_INIT_ENABLE_USB_DRIVER_BIND="${EXPOSE_INIT_ENABLE_USB_DRIVER_BIND:-0}"
EXPOSE_INIT_ENABLE_BOOT_PROP_MARKER="${EXPOSE_INIT_ENABLE_BOOT_PROP_MARKER:-0}"
EXPOSE_INIT_BOOT_PROP_MARKER_PATH="${EXPOSE_INIT_BOOT_PROP_MARKER_PATH:-/system/etc/ramdisk/build.prop}"
EXPOSE_INIT_BOOT_PROP_MARKER_KEY="${EXPOSE_INIT_BOOT_PROP_MARKER_KEY:-ro.bootimage.build.uuid}"
EXPOSE_INIT_BOOT_PROP_MARKER_PREFIX="${EXPOSE_INIT_BOOT_PROP_MARKER_PREFIX:-ro.bootimage.expose}"
BUSYBOX_BIN="${BUSYBOX_BIN:-$EXPOSE_BUILD_ROOT/busybox/busybox}"
STOCK_INIT_BACKUP_NAME="${STOCK_INIT_BACKUP_NAME:-init.expose-stock}"
PROBE_TAG="${PROBE_TAG:-${PIXEL_PROBE_TAG_PREFIX}_init_boot_wrapper_$(date -u +%Y%m%dT%H%M%SZ)}"
WRAPPER_MODE="${WRAPPER_MODE:-minimal}"
DEFERRED_KMSG_DELAY_SECONDS="${DEFERRED_KMSG_DELAY_SECONDS:-20}"
DEFERRED_DATA_MARKER_MAX_ATTEMPTS="${DEFERRED_DATA_MARKER_MAX_ATTEMPTS:-60}"
DEFERRED_DATA_MARKER_INTERVAL_SECONDS="${DEFERRED_DATA_MARKER_INTERVAL_SECONDS:-1}"
DEFERRED_DEBUG_PROP_MAX_ATTEMPTS="${DEFERRED_DEBUG_PROP_MAX_ATTEMPTS:-60}"
DEFERRED_DEBUG_PROP_INTERVAL_SECONDS="${DEFERRED_DEBUG_PROP_INTERVAL_SECONDS:-1}"
BUSYBOX_LINGER_SECONDS="${BUSYBOX_LINGER_SECONDS:-180}"
BUSYBOX_KMSG_DELAY_SECONDS="${BUSYBOX_KMSG_DELAY_SECONDS:-20}"
BUSYBOX_TMP_MARKER_DELAY_SECONDS="${BUSYBOX_TMP_MARKER_DELAY_SECONDS:-20}"
BUSYBOX_DELAYED_LINGER_DELAY_SECONDS="${BUSYBOX_DELAYED_LINGER_DELAY_SECONDS:-20}"
BUSYBOX_HELPER_DELAY_SECONDS="${BUSYBOX_HELPER_DELAY_SECONDS:-20}"
NATIVE_LINGER_SECONDS="${NATIVE_LINGER_SECONDS:-180}"
NATIVE_LINGER_DELAY_SECONDS="${NATIVE_LINGER_DELAY_SECONDS:-0}"
NATIVE_LINGER_DELAY_MILLISECONDS="${NATIVE_LINGER_DELAY_MILLISECONDS:-$((NATIVE_LINGER_DELAY_SECONDS * 1000))}"
NATIVE_STAGE2_EXEC_PATH="${NATIVE_STAGE2_EXEC_PATH:-/bin/expose-native-stage2}"
NATIVE_MARKER_PATH="${NATIVE_MARKER_PATH:-/tmp/expose-native-linger-marker.txt}"
NATIVE_MARKER_DELAY_SECONDS="${NATIVE_MARKER_DELAY_SECONDS:-20}"
NATIVE_MARKER_LINGER_SECONDS="${NATIVE_MARKER_LINGER_SECONDS:-180}"
NATIVE_MARKER_CONTENT="${NATIVE_MARKER_CONTENT:-probe=$PROBE_TAG}"
RAMDISK_PROP_KEY="${RAMDISK_PROP_KEY:-ro.bootimage.build.uuid}"
RAMDISK_PROP_VALUE="${RAMDISK_PROP_VALUE:-$PROBE_TAG}"
RAMDISK_PROP_COMMENT="${RAMDISK_PROP_COMMENT:-# expose-probe-comment $PROBE_TAG}"
DEBUG_PROP_KEY="${DEBUG_PROP_KEY:-debug.expose.init_boot}"
DEBUG_PROP_VALUE="${DEBUG_PROP_VALUE:-$PROBE_TAG}"
RAMDISK_RC_PATH="${RAMDISK_RC_PATH:-system/etc/init/snapuserd.rc}"
RAMDISK_RC_COMMENT="${RAMDISK_RC_COMMENT:-# expose-probe-rc-comment $PROBE_TAG}"
RC_SET_PROP_KEY="${RC_SET_PROP_KEY:-snapuserd.ready}"
RC_SET_PROP_VALUE="${RC_SET_PROP_VALUE:-true}"
RAMDISK_FILE_PATH="${RAMDISK_FILE_PATH:-debug_ramdisk/expose-probe.txt}"
RAMDISK_FILE_CONTENT="${RAMDISK_FILE_CONTENT:-$PROBE_TAG}"
METADATA_MARKER_PATH="${METADATA_MARKER_PATH:-/metadata/expose/init-boot-wrapper-ran.txt}"
DATA_MARKER_PATH="${DATA_MARKER_PATH:-/data/local/tmp/expose-init-boot-wrapper-ran.txt}"
TMP_MARKER_PATH="${TMP_MARKER_PATH:-/tmp/expose-initboot-busybox-marker.txt}"
FAKEROOT_STATE_FILE="$WORK_DIR/fakeroot.state"

if [ "$EXPOSE_INIT_ENABLE_CONTROL_PLANE" = "1" ] && [ "$EXPOSE_INIT_ENABLE_STORAGE_PROBE" != "1" ]; then
    echo "ERROR: EXPOSE_INIT_ENABLE_CONTROL_PLANE requires EXPOSE_INIT_ENABLE_STORAGE_PROBE=1" >&2
    exit 1
fi
if [ "$EXPOSE_INIT_ENABLE_PAYLOAD" = "1" ] && [ "$EXPOSE_INIT_ENABLE_CONTROL_PLANE" != "1" ]; then
    echo "ERROR: EXPOSE_INIT_ENABLE_PAYLOAD requires EXPOSE_INIT_ENABLE_CONTROL_PLANE=1" >&2
    exit 1
fi
case "$WRAPPER_MODE" in
    expose-init-poll-no-handoff-with-build-prop)
        if [ "$EXPOSE_INIT_ENABLE_DURABLE_EVIDENCE" != "1" ]; then
            echo "ERROR: $WRAPPER_MODE requires EXPOSE_INIT_ENABLE_DURABLE_EVIDENCE=1" >&2
            exit 1
        fi
        if [ "$EXPOSE_INIT_ENABLE_PAYLOAD" != "1" ]; then
            echo "ERROR: $WRAPPER_MODE requires EXPOSE_INIT_ENABLE_PAYLOAD=1" >&2
            exit 1
        fi
        ;;
    expose-init-poll-handoff-with-build-prop)
        if [ "$EXPOSE_INIT_ENABLE_PRE_KEYBOARD_STATUS" = "1" ] && [ "$EXPOSE_INIT_ENABLE_BOOT_PROP_MARKER" != "1" ]; then
            echo "ERROR: EXPOSE_INIT_ENABLE_PRE_KEYBOARD_STATUS with $WRAPPER_MODE requires EXPOSE_INIT_ENABLE_BOOT_PROP_MARKER=1" >&2
            exit 1
        fi
        ;;
    *)
        if [ "$EXPOSE_INIT_ENABLE_PRE_KEYBOARD_STATUS" = "1" ]; then
            echo "ERROR: EXPOSE_INIT_ENABLE_PRE_KEYBOARD_STATUS requires WRAPPER_MODE=expose-init-poll-no-handoff-with-build-prop or WRAPPER_MODE=expose-init-poll-handoff-with-build-prop" >&2
            exit 1
        fi
        ;;
esac
if [ "$EXPOSE_INIT_ENABLE_PRE_KEYBOARD_STATUS" = "1" ] && [ "$EXPOSE_INIT_ENABLE_USB_CONTROL_BIND" != "1" ] && [ "$EXPOSE_INIT_ENABLE_BOOT_PROP_MARKER" != "1" ]; then
    echo "ERROR: EXPOSE_INIT_ENABLE_PRE_KEYBOARD_STATUS requires EXPOSE_INIT_ENABLE_USB_CONTROL_BIND=1 or EXPOSE_INIT_ENABLE_BOOT_PROP_MARKER=1" >&2
    exit 1
fi
if [ "$EXPOSE_INIT_ENABLE_USB_CONTROL_BIND" = "1" ] && [ "$EXPOSE_INIT_ENABLE_USB_CONTROL" != "1" ]; then
    echo "ERROR: EXPOSE_INIT_ENABLE_USB_CONTROL_BIND requires EXPOSE_INIT_ENABLE_USB_CONTROL=1" >&2
    exit 1
fi
if [ "$EXPOSE_INIT_ENABLE_USB_CONTROL_BIND" = "1" ] && [ "$WRAPPER_MODE" != "expose-init-poll-no-handoff-with-build-prop" ]; then
    echo "ERROR: EXPOSE_INIT_ENABLE_USB_CONTROL_BIND is only allowed with WRAPPER_MODE=expose-init-poll-no-handoff-with-build-prop" >&2
    exit 1
fi
if [ "$EXPOSE_INIT_ENABLE_USB_GADGET_NCM" = "1" ] && [ "$EXPOSE_INIT_ENABLE_USB_GADGET_HID" = "1" ]; then
    echo "ERROR: EXPOSE_INIT_ENABLE_USB_GADGET_NCM and EXPOSE_INIT_ENABLE_USB_GADGET_HID are mutually exclusive" >&2
    exit 1
fi
if [ "$EXPOSE_INIT_ENABLE_USB_GADGET_NCM" = "1" ] && [ "$EXPOSE_INIT_ENABLE_USB_CONTROL_BIND" != "1" ]; then
    echo "ERROR: EXPOSE_INIT_ENABLE_USB_GADGET_NCM requires EXPOSE_INIT_ENABLE_USB_CONTROL_BIND=1" >&2
    exit 1
fi
if [ "$EXPOSE_INIT_ENABLE_USB_GADGET_HID" = "1" ] && [ "$EXPOSE_INIT_ENABLE_USB_CONTROL_BIND" != "1" ]; then
    echo "ERROR: EXPOSE_INIT_ENABLE_USB_GADGET_HID requires EXPOSE_INIT_ENABLE_USB_CONTROL_BIND=1" >&2
    exit 1
fi
if [ "$EXPOSE_INIT_ENABLE_USB_ROLE_FORCE" = "1" ] && [ "$EXPOSE_INIT_ENABLE_USB_CONTROL" != "1" ]; then
    echo "ERROR: EXPOSE_INIT_ENABLE_USB_ROLE_FORCE requires EXPOSE_INIT_ENABLE_USB_CONTROL=1" >&2
    exit 1
fi
if [ "$EXPOSE_INIT_ENABLE_USB_DRIVER_DIAG" = "1" ] && [ "$EXPOSE_INIT_ENABLE_USB_ROLE_FORCE" != "1" ]; then
    echo "ERROR: EXPOSE_INIT_ENABLE_USB_DRIVER_DIAG requires EXPOSE_INIT_ENABLE_USB_ROLE_FORCE=1" >&2
    exit 1
fi
if [ "$EXPOSE_INIT_ENABLE_USB_DRIVER_BIND" = "1" ] && [ "$EXPOSE_INIT_ENABLE_USB_DRIVER_DIAG" != "1" ]; then
    echo "ERROR: EXPOSE_INIT_ENABLE_USB_DRIVER_BIND requires EXPOSE_INIT_ENABLE_USB_DRIVER_DIAG=1" >&2
    exit 1
fi
if [ "$EXPOSE_INIT_ENABLE_LOAD_VENDOR_MODULES" = "1" ]; then
    case "$EXPOSE_INIT_MODULE_LOAD_LIST_PATH" in
        /*) ;;
        *)
            echo "ERROR: EXPOSE_INIT_MODULE_LOAD_LIST_PATH must be absolute." >&2
            exit 1
            ;;
    esac
    case "$EXPOSE_INIT_MODULE_BASE_DIR" in
        /*) ;;
        *)
            echo "ERROR: EXPOSE_INIT_MODULE_BASE_DIR must be absolute." >&2
            exit 1
            ;;
    esac
fi
if [ "$EXPOSE_INIT_ENABLE_BOOT_PROP_MARKER" = "1" ]; then
    case "$EXPOSE_INIT_BOOT_PROP_MARKER_PATH" in
        /system/etc/ramdisk/build.prop) ;;
        *)
            echo "ERROR: EXPOSE_INIT_BOOT_PROP_MARKER_PATH must be /system/etc/ramdisk/build.prop for Pixel probes." >&2
            exit 1
            ;;
    esac
    case "$EXPOSE_INIT_BOOT_PROP_MARKER_KEY" in
        ro.bootimage.build.uuid) ;;
        *)
            echo "ERROR: EXPOSE_INIT_BOOT_PROP_MARKER_KEY must be ro.bootimage.build.uuid for Pixel probes." >&2
            exit 1
            ;;
    esac
    case "$EXPOSE_INIT_BOOT_PROP_MARKER_PREFIX" in
        ro.bootimage.*) ;;
        *)
            echo "ERROR: EXPOSE_INIT_BOOT_PROP_MARKER_PREFIX must stay under ro.bootimage.* for Pixel probes." >&2
            exit 1
            ;;
    esac
fi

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
ERROR: avbtool is required for footer-aware Pixel init_boot repacking.
Install avbtool or point AVBTOOL_PY at an official AOSP avbtool.py.
EOF
    exit 1
}

ensure_fakeroot() {
    if command -v fakeroot >/dev/null 2>&1; then
        FAKEROOT=(fakeroot -s "$FAKEROOT_STATE_FILE")
        return
    fi

    cat >&2 <<'EOF'
ERROR: fakeroot is required for Pixel init_boot wrapper repacking so stock device nodes
such as /dev/console and /dev/kmsg survive the rebuilt ramdisk.
EOF
    exit 1
}

build_delayed_linger_helper_binary() {
    local source="$1"
    local output="$2"

    if ! command -v "$AARCH64_CC" >/dev/null 2>&1; then
        echo "ERROR: Missing required AArch64 cross-compiler: $AARCH64_CC" >&2
        exit 1
    fi

    cat >"$source" <<EOF
#include <unistd.h>

static const unsigned helper_delay_seconds = ${BUSYBOX_HELPER_DELAY_SECONDS}u;
static const char *linger_seconds = "${BUSYBOX_LINGER_SECONDS}";

int main(void) {
    sleep(helper_delay_seconds);
    execl("/bin/busybox", "busybox", "sleep", linger_seconds, (char *)0);
    return 111;
}
EOF

    "$AARCH64_CC" -static -Os -s -o "$output" "$source"
}

build_native_linger_binary() {
    local source="$1"
    local output="$2"

    if ! command -v "$AARCH64_CC" >/dev/null 2>&1; then
        echo "ERROR: Missing required AArch64 cross-compiler: $AARCH64_CC" >&2
        exit 1
    fi

    cat >"$source" <<EOF
#include <unistd.h>

static const unsigned linger_delay_seconds = ${NATIVE_LINGER_DELAY_SECONDS}u;
static const unsigned linger_seconds = ${NATIVE_LINGER_SECONDS}u;

int main(void) {
    sleep(linger_delay_seconds);
    sleep(linger_seconds);
    return 0;
}
EOF

    "$AARCH64_CC" -static -Os -s -o "$output" "$source"
}

build_native_handoff_binaries() {
    local stage1_source="$1"
    local stage1_output="$2"
    local stage2_source="$3"
    local stage2_output="$4"

    if ! command -v "$AARCH64_CC" >/dev/null 2>&1; then
        echo "ERROR: Missing required AArch64 cross-compiler: $AARCH64_CC" >&2
        exit 1
    fi

    cat >"$stage2_source" <<EOF
#include <sys/prctl.h>
#include <unistd.h>

static const unsigned linger_seconds = ${NATIVE_LINGER_SECONDS}u;

int main(void) {
    prctl(PR_SET_NAME, "enh2_live", 0, 0, 0);
    sleep(linger_seconds);
    return 0;
}
EOF

    cat >"$stage1_source" <<EOF
#include <errno.h>
#include <stdio.h>
#include <sys/prctl.h>
#include <unistd.h>

static const unsigned handoff_delay_seconds = ${NATIVE_LINGER_DELAY_SECONDS}u;
static const unsigned failure_linger_seconds = ${NATIVE_LINGER_SECONDS}u;
static const char *stage2_exec_path = "${NATIVE_STAGE2_EXEC_PATH}";

static void set_comm_name(const char *name) {
    prctl(PR_SET_NAME, name, 0, 0, 0);
}

static void set_errno_name(int error_value) {
    char name[16];

    snprintf(name, sizeof(name), "enh1_ex_%d", error_value);
    set_comm_name(name);
}

int main(void) {
    set_comm_name("enh1_init");
    sleep(handoff_delay_seconds);
    set_comm_name("enh1_exec");
    execl(stage2_exec_path, "expose-native-stage2", (char *)0);
    set_errno_name(errno);
    sleep(failure_linger_seconds);
    return 111;
}
EOF

    "$AARCH64_CC" -static -Os -s -o "$stage1_output" "$stage1_source"
    "$AARCH64_CC" -static -Os -s -o "$stage2_output" "$stage2_source"
}

build_native_fexec_handoff_binaries() {
    local stage1_source="$1"
    local stage1_output="$2"
    local stage2_source="$3"
    local stage2_output="$4"

    if ! command -v "$AARCH64_CC" >/dev/null 2>&1; then
        echo "ERROR: Missing required AArch64 cross-compiler: $AARCH64_CC" >&2
        exit 1
    fi

    cat >"$stage2_source" <<EOF
#include <sys/prctl.h>
#include <unistd.h>

static const unsigned linger_seconds = ${NATIVE_LINGER_SECONDS}u;

int main(void) {
    prctl(PR_SET_NAME, "ehf2_live", 0, 0, 0);
    sleep(linger_seconds);
    return 0;
}
EOF

    cat >"$stage1_source" <<EOF
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <sys/prctl.h>
#include <unistd.h>

extern char **environ;

static const unsigned handoff_delay_seconds = ${NATIVE_LINGER_DELAY_SECONDS}u;
static const unsigned failure_linger_seconds = ${NATIVE_LINGER_SECONDS}u;
static const char *stage2_exec_path = "${NATIVE_STAGE2_EXEC_PATH}";

static void set_comm_name(const char *name) {
    prctl(PR_SET_NAME, name, 0, 0, 0);
}

static void set_errno_name(const char *prefix, int error_value) {
    char name[16];

    snprintf(name, sizeof(name), "ehf1_%s_%d", prefix, error_value);
    set_comm_name(name);
}

int main(void) {
    char *const argv[] = { "expose-native-stage2", 0 };
    int fd;

    set_comm_name("ehf1_open");
    fd = open(stage2_exec_path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        set_errno_name("op", errno);
        sleep(failure_linger_seconds);
        return 111;
    }

    set_comm_name("ehf1_wait");
    sleep(handoff_delay_seconds);
    set_comm_name("ehf1_exec");
    fexecve(fd, argv, environ);
    set_errno_name("fx", errno);
    close(fd);
    sleep(failure_linger_seconds);
    return 112;
}
EOF

    "$AARCH64_CC" -static -Os -s -o "$stage1_output" "$stage1_source"
    "$AARCH64_CC" -static -Os -s -o "$stage2_output" "$stage2_source"
}

build_native_self_fexec_binary() {
    local source="$1"
    local output="$2"

    if ! command -v "$AARCH64_CC" >/dev/null 2>&1; then
        echo "ERROR: Missing required AArch64 cross-compiler: $AARCH64_CC" >&2
        exit 1
    fi

    cat >"$source" <<EOF
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/prctl.h>
#include <time.h>
#include <unistd.h>

extern char **environ;

static const unsigned handoff_delay_milliseconds = ${NATIVE_LINGER_DELAY_MILLISECONDS}u;
static const unsigned linger_seconds = ${NATIVE_LINGER_SECONDS}u;
static const char *self_exec_path = "/bin/expose-native-self-fexec";
static const char *stage2_env_key = "EXPOSE_SELF_STAGE";
static const char *stage2_env_value = "2";

static void set_comm_name(const char *name) {
    prctl(PR_SET_NAME, name, 0, 0, 0);
}

static void set_errno_name(const char *prefix, int error_value) {
    char name[16];

    snprintf(name, sizeof(name), "ehs1_%s_%d", prefix, error_value);
    set_comm_name(name);
}

static int env_has_stage2(void) {
    size_t key_len = strlen(stage2_env_key);
    char **cursor;

    for (cursor = environ; cursor != 0 && *cursor != 0; cursor++) {
        if (strncmp(*cursor, stage2_env_key, key_len) == 0 && (*cursor)[key_len] == '=') {
            return strcmp(*cursor + key_len + 1, stage2_env_value) == 0;
        }
    }

    return 0;
}

static void delay_before_exec(void) {
    struct timespec request;

    request.tv_sec = handoff_delay_milliseconds / 1000u;
    request.tv_nsec = (long)(handoff_delay_milliseconds % 1000u) * 1000000L;
    while (nanosleep(&request, &request) != 0 && errno == EINTR) {
    }
}

int main(void) {
    char stage2_env[32];
    char *const argv[] = { "expose-native-self-fexec", 0 };
    char **envp;
    size_t env_count = 0;
    int fd;

    if (env_has_stage2()) {
        set_comm_name("ehs2_live");
        sleep(linger_seconds);
        return 0;
    }

    set_comm_name("ehs1_open");
    fd = open(self_exec_path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        set_errno_name("op", errno);
        sleep(linger_seconds);
        return 131;
    }

    set_comm_name("ehs1_wait");
    delay_before_exec();
    set_comm_name("ehs1_exec");

    snprintf(stage2_env, sizeof(stage2_env), "%s=%s", stage2_env_key, stage2_env_value);
    while (environ != 0 && environ[env_count] != 0) {
        env_count++;
    }

    envp = calloc(env_count + 2, sizeof(char *));
    if (envp == 0) {
        close(fd);
        set_comm_name("ehs1_oom");
        sleep(linger_seconds);
        return 132;
    }

    for (size_t i = 0; i < env_count; i++) {
        envp[i] = environ[i];
    }
    envp[env_count] = stage2_env;
    envp[env_count + 1] = 0;

    fexecve(fd, argv, envp);
    free(envp);
    set_errno_name("fx", errno);
    close(fd);
    sleep(linger_seconds);
    return 133;
}
EOF

    "$AARCH64_CC" -static -Os -s -o "$output" "$source"
}

build_native_self_execveat_binary() {
    local source="$1"
    local output="$2"

    if ! command -v "$AARCH64_CC" >/dev/null 2>&1; then
        echo "ERROR: Missing required AArch64 cross-compiler: $AARCH64_CC" >&2
        exit 1
    fi

    cat >"$source" <<EOF
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/prctl.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>

extern char **environ;

static const unsigned handoff_delay_milliseconds = ${NATIVE_LINGER_DELAY_MILLISECONDS}u;
static const unsigned linger_seconds = ${NATIVE_LINGER_SECONDS}u;
static const char *self_exec_path = "/bin/expose-native-self-execveat";
static const char *stage2_env_key = "EXPOSE_SELF_STAGE";
static const char *stage2_env_value = "2";

static void set_comm_name(const char *name) {
    prctl(PR_SET_NAME, name, 0, 0, 0);
}

static void set_errno_name(const char *prefix, int error_value) {
    char name[16];

    snprintf(name, sizeof(name), "eha1_%s_%d", prefix, error_value);
    set_comm_name(name);
}

static int env_has_stage2(void) {
    size_t key_len = strlen(stage2_env_key);
    char **cursor;

    for (cursor = environ; cursor != 0 && *cursor != 0; cursor++) {
        if (strncmp(*cursor, stage2_env_key, key_len) == 0 && (*cursor)[key_len] == '=') {
            return strcmp(*cursor + key_len + 1, stage2_env_value) == 0;
        }
    }

    return 0;
}

static void delay_before_exec(void) {
    struct timespec request;

    request.tv_sec = handoff_delay_milliseconds / 1000u;
    request.tv_nsec = (long)(handoff_delay_milliseconds % 1000u) * 1000000L;
    while (nanosleep(&request, &request) != 0 && errno == EINTR) {
    }
}

static int raw_execveat_empty_path(int fd, char *const argv[], char *const envp[]) {
#ifdef SYS_execveat
    return syscall(SYS_execveat, fd, "", argv, envp, AT_EMPTY_PATH);
#else
    errno = ENOSYS;
    return -1;
#endif
}

int main(void) {
    char stage2_env[32];
    char *const argv[] = { "expose-native-self-execveat", 0 };
    char **envp;
    size_t env_count = 0;
    int fd;

    if (env_has_stage2()) {
        set_comm_name("eha2_live");
        sleep(linger_seconds);
        return 0;
    }

    set_comm_name("eha1_open");
    fd = open(self_exec_path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        set_errno_name("op", errno);
        sleep(linger_seconds);
        return 141;
    }

    set_comm_name("eha1_wait");
    delay_before_exec();
    set_comm_name("eha1_exec");

    snprintf(stage2_env, sizeof(stage2_env), "%s=%s", stage2_env_key, stage2_env_value);
    while (environ != 0 && environ[env_count] != 0) {
        env_count++;
    }

    envp = calloc(env_count + 2, sizeof(char *));
    if (envp == 0) {
        close(fd);
        set_comm_name("eha1_oom");
        sleep(linger_seconds);
        return 142;
    }

    for (size_t i = 0; i < env_count; i++) {
        envp[i] = environ[i];
    }
    envp[env_count] = stage2_env;
    envp[env_count + 1] = 0;

    raw_execveat_empty_path(fd, argv, envp);
    free(envp);
    set_errno_name("ex", errno);
    close(fd);
    sleep(linger_seconds);
    return 143;
}
EOF

    "$AARCH64_CC" -static -Os -s -o "$output" "$source"
}

build_native_self_proc_fd_binary() {
    local source="$1"
    local output="$2"

    if ! command -v "$AARCH64_CC" >/dev/null 2>&1; then
        echo "ERROR: Missing required AArch64 cross-compiler: $AARCH64_CC" >&2
        exit 1
    fi

    cat >"$source" <<EOF
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/prctl.h>
#include <time.h>
#include <unistd.h>

extern char **environ;

static const unsigned handoff_delay_milliseconds = ${NATIVE_LINGER_DELAY_MILLISECONDS}u;
static const unsigned linger_seconds = ${NATIVE_LINGER_SECONDS}u;
static const char *self_exec_path = "/bin/expose-native-self-proc-fd";
static const char *stage2_env_key = "EXPOSE_SELF_STAGE";
static const char *stage2_env_value = "2";

static void set_comm_name(const char *name) {
    prctl(PR_SET_NAME, name, 0, 0, 0);
}

static void set_errno_name(const char *prefix, int error_value) {
    char name[16];

    snprintf(name, sizeof(name), "ehp1_%s_%d", prefix, error_value);
    set_comm_name(name);
}

static int env_has_stage2(void) {
    size_t key_len = strlen(stage2_env_key);
    char **cursor;

    for (cursor = environ; cursor != 0 && *cursor != 0; cursor++) {
        if (strncmp(*cursor, stage2_env_key, key_len) == 0 && (*cursor)[key_len] == '=') {
            return strcmp(*cursor + key_len + 1, stage2_env_value) == 0;
        }
    }

    return 0;
}

static void delay_before_exec(void) {
    struct timespec request;

    request.tv_sec = handoff_delay_milliseconds / 1000u;
    request.tv_nsec = (long)(handoff_delay_milliseconds % 1000u) * 1000000L;
    while (nanosleep(&request, &request) != 0 && errno == EINTR) {
    }
}

int main(void) {
    char proc_fd_path[64];
    char stage2_env[32];
    char *const argv[] = { "expose-native-self-proc-fd", 0 };
    char **envp;
    size_t env_count = 0;
    int fd;

    if (env_has_stage2()) {
        set_comm_name("ehp2_live");
        sleep(linger_seconds);
        return 0;
    }

    set_comm_name("ehp1_open");
    fd = open(self_exec_path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        set_errno_name("op", errno);
        sleep(linger_seconds);
        return 151;
    }

    set_comm_name("ehp1_wait");
    delay_before_exec();
    set_comm_name("ehp1_path");

    if (snprintf(proc_fd_path, sizeof(proc_fd_path), "/proc/self/fd/%d", fd) < 0) {
        close(fd);
        set_comm_name("ehp1_fmt");
        sleep(linger_seconds);
        return 152;
    }

    snprintf(stage2_env, sizeof(stage2_env), "%s=%s", stage2_env_key, stage2_env_value);
    while (environ != 0 && environ[env_count] != 0) {
        env_count++;
    }

    envp = calloc(env_count + 2, sizeof(char *));
    if (envp == 0) {
        close(fd);
        set_comm_name("ehp1_oom");
        sleep(linger_seconds);
        return 153;
    }

    for (size_t i = 0; i < env_count; i++) {
        envp[i] = environ[i];
    }
    envp[env_count] = stage2_env;
    envp[env_count + 1] = 0;

    set_comm_name("ehp1_exec");
    execve(proc_fd_path, argv, envp);
    free(envp);
    set_errno_name("ex", errno);
    close(fd);
    sleep(linger_seconds);
    return 154;
}
EOF

    "$AARCH64_CC" -static -Os -s -o "$output" "$source"
}

build_native_memfd_handoff_binaries() {
    local stage1_source="$1"
    local stage1_output="$2"
    local stage2_source="$3"
    local stage2_output="$4"

    if ! command -v "$AARCH64_CC" >/dev/null 2>&1; then
        echo "ERROR: Missing required AArch64 cross-compiler: $AARCH64_CC" >&2
        exit 1
    fi

    cat >"$stage2_source" <<EOF
#include <sys/prctl.h>
#include <unistd.h>

static const unsigned linger_seconds = ${NATIVE_LINGER_SECONDS}u;

int main(void) {
    prctl(PR_SET_NAME, "ehm2_live", 0, 0, 0);
    sleep(linger_seconds);
    return 0;
}
EOF

    cat >"$stage1_source" <<EOF
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/prctl.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>

extern char **environ;

static const unsigned handoff_delay_seconds = ${NATIVE_LINGER_DELAY_SECONDS}u;
static const unsigned failure_linger_seconds = ${NATIVE_LINGER_SECONDS}u;
static const char *stage2_exec_path = "${NATIVE_STAGE2_EXEC_PATH}";

static void set_comm_name(const char *name) {
    prctl(PR_SET_NAME, name, 0, 0, 0);
}

static void set_errno_name(const char *prefix, int error_value) {
    char name[16];

    snprintf(name, sizeof(name), "ehm1_%s_%d", prefix, error_value);
    set_comm_name(name);
}

static int create_memfd(const char *name) {
#ifdef SYS_memfd_create
    return syscall(SYS_memfd_create, name, 0);
#else
    errno = ENOSYS;
    return -1;
#endif
}

int main(void) {
    char buffer[4096];
    char *const argv[] = { "expose-native-stage2", 0 };
    int source_fd;
    int memfd;
    ssize_t bytes_read;

    set_comm_name("ehm1_open");
    source_fd = open(stage2_exec_path, O_RDONLY | O_CLOEXEC);
    if (source_fd < 0) {
        set_errno_name("op", errno);
        sleep(failure_linger_seconds);
        return 121;
    }

    set_comm_name("ehm1_mem");
    memfd = create_memfd("expose-stage2");
    if (memfd < 0) {
        set_errno_name("mf", errno);
        close(source_fd);
        sleep(failure_linger_seconds);
        return 122;
    }

    set_comm_name("ehm1_copy");
    while ((bytes_read = read(source_fd, buffer, sizeof(buffer))) > 0) {
        char *cursor = buffer;
        ssize_t remaining = bytes_read;

        while (remaining > 0) {
            ssize_t written = write(memfd, cursor, (size_t)remaining);
            if (written < 0) {
                set_errno_name("wr", errno);
                close(source_fd);
                close(memfd);
                sleep(failure_linger_seconds);
                return 123;
            }
            cursor += written;
            remaining -= written;
        }
    }

    if (bytes_read < 0) {
        set_errno_name("rd", errno);
        close(source_fd);
        close(memfd);
        sleep(failure_linger_seconds);
        return 124;
    }

    close(source_fd);

    if (lseek(memfd, 0, SEEK_SET) < 0) {
        set_errno_name("sk", errno);
        close(memfd);
        sleep(failure_linger_seconds);
        return 125;
    }

    set_comm_name("ehm1_wait");
    sleep(handoff_delay_seconds);
    set_comm_name("ehm1_exec");
    fexecve(memfd, argv, environ);
    set_errno_name("fx", errno);
    close(memfd);
    sleep(failure_linger_seconds);
    return 126;
}
EOF

    "$AARCH64_CC" -static -Os -s -o "$stage1_output" "$stage1_source"
    "$AARCH64_CC" -static -Os -s -o "$stage2_output" "$stage2_source"
}

build_native_marker_binary() {
    local source="$1"
    local output="$2"

    if ! command -v "$AARCH64_CC" >/dev/null 2>&1; then
        echo "ERROR: Missing required AArch64 cross-compiler: $AARCH64_CC" >&2
        exit 1
    fi

    cat >"$source" <<EOF
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/prctl.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <unistd.h>

static const unsigned marker_delay_seconds = ${NATIVE_MARKER_DELAY_SECONDS}u;
static const unsigned linger_seconds = ${NATIVE_MARKER_LINGER_SECONDS}u;
static const char *marker_path = "${NATIVE_MARKER_PATH}";
static const char *marker_content = "${NATIVE_MARKER_CONTENT}";

static void set_comm_name(const char *name) {
    prctl(PR_SET_NAME, name, 0, 0, 0);
}

static void set_errno_name(const char *prefix, int error_value) {
    char name[16];

    snprintf(name, sizeof(name), "enm_%s_%d", prefix, error_value);
    set_comm_name(name);
}

int main(void) {
    char buffer[256];
    char parent_dir[256];
    char *last_slash;
    int fd;
    int len;
    ssize_t written;
    struct stat st;

    set_comm_name("enm_init");
    sleep(marker_delay_seconds);

    if (snprintf(parent_dir, sizeof(parent_dir), "%s", marker_path) < 0) {
        set_comm_name("enm_pfmt");
        sleep(linger_seconds);
        return 6;
    }

    last_slash = strrchr(parent_dir, '/');
    if (last_slash == 0) {
        snprintf(parent_dir, sizeof(parent_dir), ".");
    } else if (last_slash == parent_dir) {
        last_slash[1] = '\\0';
    } else {
        *last_slash = '\\0';
    }

    if (stat(parent_dir, &st) < 0) {
        set_errno_name("dir", errno);
        sleep(linger_seconds);
        return 7;
    }

    if (!S_ISDIR(st.st_mode)) {
        set_comm_name("enm_notdir");
        sleep(linger_seconds);
        return 8;
    }

    len = snprintf(
        buffer,
        sizeof(buffer),
        "%s\\npid=%ld\\nppid=%ld\\n",
        marker_content,
        (long)getpid(),
        (long)getppid()
    );

    fd = open(marker_path, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644);
    if (fd < 0) {
        set_errno_name("opn", errno);
        sleep(linger_seconds);
        return 1;
    }

    if (len < 0) {
        set_comm_name("enm_fmt");
        close(fd);
        sleep(linger_seconds);
        return 2;
    }

    written = write(fd, buffer, (size_t)len);
    if (written < 0) {
        set_errno_name("wri", errno);
        close(fd);
        sleep(linger_seconds);
        return 3;
    }
    if (written != (ssize_t)len) {
        set_comm_name("enm_wri_shrt");
        close(fd);
        sleep(linger_seconds);
        return 4;
    }

    if (fsync(fd) < 0) {
        set_errno_name("syn", errno);
        close(fd);
        sleep(linger_seconds);
        return 5;
    }

    set_comm_name("enm_ok");
    close(fd);
    sleep(linger_seconds);
    return 0;
}
EOF

    "$AARCH64_CC" -static -Os -s -o "$output" "$source"
}

build_expose_init_binary() {
    local output="$1"
    local -a cflags=(
        -static
        -Os
        -s
        -Wall
        -Wextra
        "-DEXPOSE_INIT_TAG=\"$PROBE_TAG\""
        "-DEXPOSE_STOCK_INIT_PATH=\"/$STOCK_INIT_BACKUP_NAME\""
        "-DEXPOSE_STOCK_INIT_ARG0=\"/init\""
        "-DEXPOSE_STAGE0_DWELL_SECONDS=$EXPOSE_INIT_STAGE0_SECONDS"
    )

    case "$WRAPPER_MODE" in
        expose-init-poll-no-handoff-with-build-prop)
            cflags+=(-DEXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF=1)
            ;;
        *)
            cflags+=(-DEXPOSE_ENABLE_STAGE0_POLL_HANDOFF=1)
            ;;
    esac

    if ! command -v "$AARCH64_CC" >/dev/null 2>&1; then
        echo "ERROR: Missing required AArch64 cross-compiler: $AARCH64_CC" >&2
        exit 1
    fi

    require_file "$EXPOSE_INIT_SOURCE"

    if [ "$EXPOSE_INIT_ENABLE_PMSG_EVIDENCE" = "1" ]; then
        cflags+=(-DEXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE=1)
    fi
    if [ "$EXPOSE_INIT_ENABLE_EXPLICIT_DEV" = "1" ]; then
        cflags+=(-DEXPOSE_ENABLE_STAGE0_EXPLICIT_DEV=1)
    fi
    if [ "$EXPOSE_INIT_ENABLE_INSPECT_BY_NAME" = "1" ]; then
        cflags+=(-DEXPOSE_ENABLE_STAGE0_INSPECT_BY_NAME=1)
    fi
    if [ "$EXPOSE_INIT_ENABLE_LOAD_VENDOR_MODULES" = "1" ]; then
        cflags+=(
            -DEXPOSE_ENABLE_STAGE0_LOAD_VENDOR_MODULES=1
            "-DEXPOSE_MODULE_LOAD_LIST=\"$EXPOSE_INIT_MODULE_LOAD_LIST_PATH\""
            "-DEXPOSE_MODULE_BASE_DIR=\"$EXPOSE_INIT_MODULE_BASE_DIR\""
            "-DEXPOSE_MODULE_LOAD_PASSES=$EXPOSE_INIT_MODULE_LOAD_PASSES"
        )
        if [ -n "$EXPOSE_INIT_EXTRA_MODULE_BASE_DIR" ]; then
            cflags+=("-DEXPOSE_EXTRA_MODULE_BASE_DIR=\"$EXPOSE_INIT_EXTRA_MODULE_BASE_DIR\"")
        fi
    fi
    if [ "$EXPOSE_INIT_ENABLE_STORAGE_PROBE" = "1" ]; then
        cflags+=(-DEXPOSE_ENABLE_STAGE0_STORAGE_PROBE=1)
    fi
    if [ "$EXPOSE_INIT_ENABLE_UFS_DRIVER_DIAG" = "1" ]; then
        cflags+=(-DEXPOSE_ENABLE_STAGE0_UFS_DRIVER_DIAG=1)
    fi
    if [ "$EXPOSE_INIT_ENABLE_DISPLAY_DRIVER_DIAG" = "1" ]; then
        cflags+=(-DEXPOSE_ENABLE_STAGE0_DISPLAY_DRIVER_DIAG=1)
    fi
    if [ "$EXPOSE_INIT_ENABLE_DISPLAY_SUPPLIER_BIND_DIAG" = "1" ]; then
        cflags+=(-DEXPOSE_ENABLE_STAGE0_DISPLAY_SUPPLIER_BIND_DIAG=1)
    fi
    if [ "$EXPOSE_INIT_ENABLE_PRE_KEYBOARD_STATUS" = "1" ]; then
        cflags+=(-DEXPOSE_ENABLE_STAGE0_PRE_KEYBOARD_STATUS=1)
    fi
    if [ "$EXPOSE_INIT_ENABLE_CONTROL_PLANE" = "1" ]; then
        cflags+=(-DEXPOSE_ENABLE_STAGE0_CONTROL_PLANE=1 "-DEXPOSE_STAGE0_CONTROL_SECONDS=$EXPOSE_INIT_STAGE0_CONTROL_SECONDS")
    fi
    if [ "$EXPOSE_INIT_ENABLE_DURABLE_EVIDENCE" = "1" ]; then
        cflags+=(
            -DEXPOSE_ENABLE_STAGE0_DURABLE_EVIDENCE=1
            -DEXPOSE_ENABLE_STAGE0_DATA_MARKER=1
        )
    fi
    if [ "$EXPOSE_INIT_ENABLE_EXIT_BOOTLOADER" = "1" ]; then
        cflags+=(-DEXPOSE_ENABLE_STAGE0_EXIT_BOOTLOADER=1)
    fi
    if [ "$EXPOSE_INIT_ENABLE_PAYLOAD" = "1" ]; then
        cflags+=(-DEXPOSE_ENABLE_STAGE0_PAYLOAD=1)
    fi
    if [ "$EXPOSE_INIT_ENABLE_USB_CONTROL" = "1" ]; then
        cflags+=(-DEXPOSE_ENABLE_STAGE0_USB_CONTROL=1)
    fi
    if [ "$EXPOSE_INIT_ENABLE_USB_CONTROL_BIND" = "1" ]; then
        cflags+=(-DEXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND=1)
    fi
    if [ "$EXPOSE_INIT_ENABLE_USB_GADGET_NCM" = "1" ]; then
        cflags+=(-DEXPOSE_ENABLE_STAGE0_USB_GADGET_NCM=1)
    fi
    if [ "$EXPOSE_INIT_ENABLE_USB_GADGET_HID" = "1" ]; then
        cflags+=(-DEXPOSE_ENABLE_STAGE0_USB_GADGET_HID=1)
    fi
    if [ "$EXPOSE_INIT_ENABLE_USB_ROLE_FORCE" = "1" ]; then
        cflags+=(
            -DEXPOSE_ENABLE_STAGE0_USB_ROLE_FORCE=1
            "-DEXPOSE_STAGE0_USB_ROLE_FORCE_INTERVAL_TICKS=$EXPOSE_INIT_USB_ROLE_FORCE_INTERVAL"
        )
    fi
    if [ "$EXPOSE_INIT_ENABLE_USB_DRIVER_DIAG" = "1" ]; then
        cflags+=(-DEXPOSE_ENABLE_STAGE0_USB_DRIVER_DIAG=1)
    fi
    if [ "$EXPOSE_INIT_ENABLE_USB_DRIVER_BIND" = "1" ]; then
        cflags+=(-DEXPOSE_ENABLE_STAGE0_USB_DRIVER_BIND=1)
    fi
    if [ "$EXPOSE_INIT_ENABLE_BOOT_PROP_MARKER" = "1" ]; then
        cflags+=(
            -DEXPOSE_ENABLE_STAGE0_BOOT_PROP_MARKER=1
            "-DEXPOSE_STAGE0_BOOT_PROP_MARKER_PATH=\"$EXPOSE_INIT_BOOT_PROP_MARKER_PATH\""
            "-DEXPOSE_STAGE0_BOOT_PROP_MARKER_KEY=\"$EXPOSE_INIT_BOOT_PROP_MARKER_KEY\""
            "-DEXPOSE_STAGE0_BOOT_PROP_MARKER_PREFIX=\"$EXPOSE_INIT_BOOT_PROP_MARKER_PREFIX\""
        )
    fi

    "$AARCH64_CC" "${cflags[@]}" -o "$output" "$EXPOSE_INIT_SOURCE"
}

build_expose_payload_binary() {
    local output="$1"
    local -a cflags=(
        -static
        -Os
        -s
        -Wall
        -Wextra
    )

    if ! command -v "$AARCH64_CC" >/dev/null 2>&1; then
        echo "ERROR: Missing required AArch64 cross-compiler: $AARCH64_CC" >&2
        exit 1
    fi

    require_file "$EXPOSE_INIT_PAYLOAD_TOOL_SOURCE"

    if [ "$EXPOSE_INIT_ENABLE_PMSG_EVIDENCE" = "1" ]; then
        cflags+=(-DEXPOSE_ENABLE_PMSG_EVIDENCE=1)
    fi

    "$AARCH64_CC" "${cflags[@]}" -o "$output" "$EXPOSE_INIT_PAYLOAD_TOOL_SOURCE"
}

require_command unpack_bootimg
require_command mkbootimg
require_command python3
require_command cpio
require_command lz4
ensure_avbtool
ensure_fakeroot

if [ -n "$EXPOSE_INIT_MODULE_LOAD_SOURCE" ]; then
    require_file "$EXPOSE_INIT_MODULE_LOAD_SOURCE"
    EXPOSE_INIT_MODULE_LOAD_SOURCE="$(
        cd "$(dirname "$EXPOSE_INIT_MODULE_LOAD_SOURCE")" &&
            printf '%s/%s\n' "$(pwd)" "$(basename "$EXPOSE_INIT_MODULE_LOAD_SOURCE")"
    )"
fi
if [ -n "$EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE" ] || [ -n "$EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR" ]; then
    if [ -z "$EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE" ] || [ -z "$EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR" ]; then
        echo "ERROR: EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE and EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR must be set together." >&2
        exit 1
    fi
    require_file "$EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE"
    require_dir "$EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR"
    if [ -z "$EXPOSE_INIT_EXTRA_MODULE_BASE_DIR" ]; then
        EXPOSE_INIT_EXTRA_MODULE_BASE_DIR=/expose-extra-modules
    fi
    case "$EXPOSE_INIT_EXTRA_MODULE_BASE_DIR" in
        /*) ;;
        *)
            echo "ERROR: EXPOSE_INIT_EXTRA_MODULE_BASE_DIR must be absolute." >&2
            exit 1
            ;;
    esac
    EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE="$(
        cd "$(dirname "$EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE")" &&
            printf '%s/%s\n' "$(pwd)" "$(basename "$EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE")"
    )"
    EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR="$(
        cd "$EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR" &&
            pwd
    )"
fi
if [ -n "$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE" ] || [ -n "$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE_DIR" ]; then
    if [ -z "$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE" ] || [ -z "$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE_DIR" ]; then
        echo "ERROR: EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE and EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE_DIR must be set together." >&2
        exit 1
    fi
    require_file "$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE"
    require_dir "$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE_DIR"
    if [ -z "$EXPOSE_INIT_EXTRA_FIRMWARE_BASE_DIR" ]; then
        EXPOSE_INIT_EXTRA_FIRMWARE_BASE_DIR=/lib/firmware
    fi
    case "$EXPOSE_INIT_EXTRA_FIRMWARE_BASE_DIR" in
        /*) ;;
        *)
            echo "ERROR: EXPOSE_INIT_EXTRA_FIRMWARE_BASE_DIR must be absolute." >&2
            exit 1
            ;;
    esac
    EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE="$(
        cd "$(dirname "$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE")" &&
            printf '%s/%s\n' "$(pwd)" "$(basename "$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE")"
    )"
    EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE_DIR="$(
        cd "$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE_DIR" &&
            pwd
    )"
fi
if [ "$EXPOSE_INIT_ENABLE_PAYLOAD" = "1" ]; then
    require_file "$EXPOSE_INIT_PAYLOAD_TOOL_SOURCE"
    require_file "$EXPOSE_INIT_PAYLOAD_RC_SOURCE"
    EXPOSE_INIT_PAYLOAD_TOOL_SOURCE="$(
        cd "$(dirname "$EXPOSE_INIT_PAYLOAD_TOOL_SOURCE")" &&
            printf '%s/%s\n' "$(pwd)" "$(basename "$EXPOSE_INIT_PAYLOAD_TOOL_SOURCE")"
    )"
    EXPOSE_INIT_PAYLOAD_RC_SOURCE="$(
        cd "$(dirname "$EXPOSE_INIT_PAYLOAD_RC_SOURCE")" &&
            printf '%s/%s\n' "$(pwd)" "$(basename "$EXPOSE_INIT_PAYLOAD_RC_SOURCE")"
    )"
fi

if [ ! -x "$BUSYBOX_BIN" ]; then
    "$SCRIPT_DIR/build-phase0-initramfs.sh"
fi

if [ -z "$STAGED_BUNDLE_DIR" ] || [ ! -d "$STAGED_BUNDLE_DIR" ]; then
    echo "ERROR: Could not determine a staged Pixel factory-image directory." >&2
    echo "Set STAGED_BUNDLE_DIR explicitly or stage a Pixel factory image first." >&2
    exit 1
fi

require_file "$STOCK_INIT_BOOT_IMAGE"
require_file "$BUSYBOX_BIN"

rm -rf "$WORK_DIR"
mkdir -p "$UNPACK_DIR" "$ROOT_DIR"

echo "Unpacking stock init_boot image:"
echo "  source: $STOCK_INIT_BOOT_IMAGE"
unpack_bootimg --boot_img "$STOCK_INIT_BOOT_IMAGE" --out "$UNPACK_DIR" --format=mkbootimg -0 >"$WORK_DIR/mkbootimg.args"

declare -a MKBOOTIMG_ARGS=()
while IFS= read -r -d '' arg; do
    MKBOOTIMG_ARGS+=("$arg")
done <"$WORK_DIR/mkbootimg.args"

STOCK_RAMDISK_IMAGE="$UNPACK_DIR/ramdisk"
require_file "$STOCK_RAMDISK_IMAGE"

WRAPPER_TEMPLATE="$WORK_DIR/init.wrapper"
HELPER_TEMPLATE="$WORK_DIR/init.helper"
HELPER_ELF_SOURCE="$WORK_DIR/expose-delayed-linger.c"
HELPER_ELF_BINARY="$WORK_DIR/expose-delayed-linger"
NATIVE_LINGER_ELF_SOURCE="$WORK_DIR/expose-native-linger.c"
NATIVE_LINGER_ELF_BINARY="$WORK_DIR/expose-native-linger"
NATIVE_STAGE1_ELF_SOURCE="$WORK_DIR/expose-native-stage1.c"
NATIVE_STAGE1_ELF_BINARY="$WORK_DIR/expose-native-stage1"
NATIVE_STAGE2_ELF_SOURCE="$WORK_DIR/expose-native-stage2.c"
NATIVE_STAGE2_ELF_BINARY="$WORK_DIR/expose-native-stage2"
NATIVE_FEXEC_STAGE1_ELF_SOURCE="$WORK_DIR/expose-native-stage1-fexec.c"
NATIVE_FEXEC_STAGE1_ELF_BINARY="$WORK_DIR/expose-native-stage1-fexec"
NATIVE_FEXEC_STAGE2_ELF_SOURCE="$WORK_DIR/expose-native-stage2-fexec.c"
NATIVE_FEXEC_STAGE2_ELF_BINARY="$WORK_DIR/expose-native-stage2-fexec"
NATIVE_SELF_FEXEC_ELF_SOURCE="$WORK_DIR/expose-native-self-fexec.c"
NATIVE_SELF_FEXEC_ELF_BINARY="$WORK_DIR/expose-native-self-fexec"
NATIVE_SELF_EXECVEAT_ELF_SOURCE="$WORK_DIR/expose-native-self-execveat.c"
NATIVE_SELF_EXECVEAT_ELF_BINARY="$WORK_DIR/expose-native-self-execveat"
NATIVE_SELF_PROC_FD_ELF_SOURCE="$WORK_DIR/expose-native-self-proc-fd.c"
NATIVE_SELF_PROC_FD_ELF_BINARY="$WORK_DIR/expose-native-self-proc-fd"
NATIVE_MEMFD_STAGE1_ELF_SOURCE="$WORK_DIR/expose-native-stage1-memfd.c"
NATIVE_MEMFD_STAGE1_ELF_BINARY="$WORK_DIR/expose-native-stage1-memfd"
NATIVE_MEMFD_STAGE2_ELF_SOURCE="$WORK_DIR/expose-native-stage2-memfd.c"
NATIVE_MEMFD_STAGE2_ELF_BINARY="$WORK_DIR/expose-native-stage2-memfd"
NATIVE_MARKER_ELF_SOURCE="$WORK_DIR/expose-native-marker.c"
NATIVE_MARKER_ELF_BINARY="$WORK_DIR/expose-native-marker"
EXPOSE_INIT_BINARY="$WORK_DIR/expose-init"
EXPOSE_PAYLOAD_BINARY="$WORK_DIR/expose-tool"
RC_MARKER_TEMPLATE="$WORK_DIR/expose-initboot-marker.rc"
RAMDISK_PROP_TEMPLATE="$WORK_DIR/ramdisk-build.prop"
case "$WRAPPER_MODE" in
    minimal)
        cat >"$WRAPPER_TEMPLATE" <<EOF
#!/bin/sh
if [ -w /dev/kmsg ]; then
    echo "<6>EXPOSE-INITBOOT: minimal wrapper entered probe=$PROBE_TAG" >/dev/kmsg
fi
exec "/$STOCK_INIT_BACKUP_NAME" "\$@"
EOF
        BUSYBOX_COMMANDS=(sh)
        ;;
    deferred-kmsg)
        cat >"$WRAPPER_TEMPLATE" <<EOF
#!/bin/sh
(
    sleep $DEFERRED_KMSG_DELAY_SECONDS
    if [ -w /dev/kmsg ]; then
        echo "<6>EXPOSE-INITBOOT: deferred wrapper marker probe=$PROBE_TAG delay=$DEFERRED_KMSG_DELAY_SECONDS" >/dev/kmsg
    fi
) &
exec "/$STOCK_INIT_BACKUP_NAME" "\$@"
EOF
        BUSYBOX_COMMANDS=(sh sleep)
        ;;
    deferred-data-marker)
        cat >"$WRAPPER_TEMPLATE" <<EOF
#!/bin/sh
DATA_MARKER_PATH='$DATA_MARKER_PATH'
DATA_MARKER_DIR="\${DATA_MARKER_PATH%/*}"
PROBE_TAG='$PROBE_TAG'

(
    attempts=0
    while [ "\$attempts" -lt "$DEFERRED_DATA_MARKER_MAX_ATTEMPTS" ]; do
        if [ -d "\$DATA_MARKER_DIR" ]; then
            echo "\$PROBE_TAG" >"\$DATA_MARKER_PATH" 2>/dev/null || true
            break
        fi
        attempts=\$((attempts + 1))
        sleep "$DEFERRED_DATA_MARKER_INTERVAL_SECONDS"
    done
) &
exec "/$STOCK_INIT_BACKUP_NAME" "\$@"
EOF
        BUSYBOX_COMMANDS=(sh sleep)
        ;;
    deferred-debug-prop-with-build-prop)
        cat >"$WRAPPER_TEMPLATE" <<EOF
#!/bin/sh
DEBUG_PROP_KEY='$DEBUG_PROP_KEY'
DEBUG_PROP_VALUE='$DEBUG_PROP_VALUE'

(
    attempts=0
    while [ "\$attempts" -lt "$DEFERRED_DEBUG_PROP_MAX_ATTEMPTS" ]; do
        if [ -x /system/bin/setprop ] && [ -x /system/bin/getprop ]; then
            /system/bin/setprop "\$DEBUG_PROP_KEY" "\$DEBUG_PROP_VALUE" 2>/dev/null || true
            if [ "\$(/system/bin/getprop "\$DEBUG_PROP_KEY" 2>/dev/null)" = "\$DEBUG_PROP_VALUE" ]; then
                if [ -w /dev/kmsg ]; then
                    echo "<6>EXPOSE-INITBOOT: debug property set key=\$DEBUG_PROP_KEY probe=$PROBE_TAG" >/dev/kmsg
                fi
                break
            fi
        fi
        attempts=\$((attempts + 1))
        sleep "$DEFERRED_DEBUG_PROP_INTERVAL_SECONDS"
    done
) &
exec "/$STOCK_INIT_BACKUP_NAME" "\$@"
EOF
        BUSYBOX_COMMANDS=(sh sleep)
        ;;
    linger-busybox-ps-with-build-prop)
        cat >"$WRAPPER_TEMPLATE" <<EOF
#!/bin/sh
/bin/busybox sleep "$BUSYBOX_LINGER_SECONDS" &
exec "/$STOCK_INIT_BACKUP_NAME" "\$@"
EOF
        BUSYBOX_COMMANDS=(sh)
        ;;
    linger-busybox-delayed-ps-with-build-prop)
        cat >"$WRAPPER_TEMPLATE" <<EOF
#!/bin/sh
(
    /bin/busybox sleep "$BUSYBOX_DELAYED_LINGER_DELAY_SECONDS"
    exec /bin/busybox sleep "$BUSYBOX_LINGER_SECONDS"
) &
exec "/$STOCK_INIT_BACKUP_NAME" "\$@"
EOF
        BUSYBOX_COMMANDS=(sh)
        ;;
    linger-busybox-helper-delayed-ps-with-build-prop)
        cat >"$WRAPPER_TEMPLATE" <<EOF
#!/bin/sh
/bin/expose-delayed-linger &
exec "/$STOCK_INIT_BACKUP_NAME" "\$@"
EOF
        cat >"$HELPER_TEMPLATE" <<EOF
#!/bin/sh
/bin/busybox sleep "$BUSYBOX_HELPER_DELAY_SECONDS"
exec /bin/busybox sleep "$BUSYBOX_LINGER_SECONDS"
EOF
        BUSYBOX_COMMANDS=(sh)
        ;;
    linger-busybox-elf-helper-delayed-ps-with-build-prop)
        cat >"$WRAPPER_TEMPLATE" <<EOF
#!/bin/sh
/bin/expose-delayed-linger &
exec "/$STOCK_INIT_BACKUP_NAME" "\$@"
EOF
        build_delayed_linger_helper_binary "$HELPER_ELF_SOURCE" "$HELPER_ELF_BINARY"
        BUSYBOX_COMMANDS=(sh)
        ;;
    linger-native-elf-ps-with-build-prop)
        cat >"$WRAPPER_TEMPLATE" <<EOF
#!/bin/sh
/bin/expose-native-linger &
exec "/$STOCK_INIT_BACKUP_NAME" "\$@"
EOF
        build_native_linger_binary "$NATIVE_LINGER_ELF_SOURCE" "$NATIVE_LINGER_ELF_BINARY"
        BUSYBOX_COMMANDS=(sh)
        ;;
    handoff-native-elf-ps-with-build-prop)
        cat >"$WRAPPER_TEMPLATE" <<EOF
#!/bin/sh
/bin/expose-native-stage1 &
exec "/$STOCK_INIT_BACKUP_NAME" "\$@"
EOF
        build_native_handoff_binaries \
            "$NATIVE_STAGE1_ELF_SOURCE" "$NATIVE_STAGE1_ELF_BINARY" \
            "$NATIVE_STAGE2_ELF_SOURCE" "$NATIVE_STAGE2_ELF_BINARY"
        BUSYBOX_COMMANDS=(sh)
        ;;
    handoff-native-fexec-ps-with-build-prop)
        cat >"$WRAPPER_TEMPLATE" <<EOF
#!/bin/sh
/bin/expose-native-stage1-fexec &
exec "/$STOCK_INIT_BACKUP_NAME" "\$@"
EOF
        build_native_fexec_handoff_binaries \
            "$NATIVE_FEXEC_STAGE1_ELF_SOURCE" "$NATIVE_FEXEC_STAGE1_ELF_BINARY" \
            "$NATIVE_FEXEC_STAGE2_ELF_SOURCE" "$NATIVE_FEXEC_STAGE2_ELF_BINARY"
        BUSYBOX_COMMANDS=(sh)
        ;;
    handoff-native-self-fexec-ps-with-build-prop)
        cat >"$WRAPPER_TEMPLATE" <<EOF
#!/bin/sh
/bin/expose-native-self-fexec &
exec "/$STOCK_INIT_BACKUP_NAME" "\$@"
EOF
        build_native_self_fexec_binary \
            "$NATIVE_SELF_FEXEC_ELF_SOURCE" "$NATIVE_SELF_FEXEC_ELF_BINARY"
        BUSYBOX_COMMANDS=(sh)
        ;;
    handoff-native-self-execveat-ps-with-build-prop)
        cat >"$WRAPPER_TEMPLATE" <<EOF
#!/bin/sh
/bin/expose-native-self-execveat &
exec "/$STOCK_INIT_BACKUP_NAME" "\$@"
EOF
        build_native_self_execveat_binary \
            "$NATIVE_SELF_EXECVEAT_ELF_SOURCE" "$NATIVE_SELF_EXECVEAT_ELF_BINARY"
        BUSYBOX_COMMANDS=(sh)
        ;;
    handoff-native-self-proc-fd-ps-with-build-prop)
        cat >"$WRAPPER_TEMPLATE" <<EOF
#!/bin/sh
/bin/expose-native-self-proc-fd &
exec "/$STOCK_INIT_BACKUP_NAME" "\$@"
EOF
        build_native_self_proc_fd_binary \
            "$NATIVE_SELF_PROC_FD_ELF_SOURCE" "$NATIVE_SELF_PROC_FD_ELF_BINARY"
        BUSYBOX_COMMANDS=(sh)
        ;;
    handoff-native-memfd-ps-with-build-prop)
        cat >"$WRAPPER_TEMPLATE" <<EOF
#!/bin/sh
/bin/expose-native-stage1-memfd &
exec "/$STOCK_INIT_BACKUP_NAME" "\$@"
EOF
        build_native_memfd_handoff_binaries \
            "$NATIVE_MEMFD_STAGE1_ELF_SOURCE" "$NATIVE_MEMFD_STAGE1_ELF_BINARY" \
            "$NATIVE_MEMFD_STAGE2_ELF_SOURCE" "$NATIVE_MEMFD_STAGE2_ELF_BINARY"
        BUSYBOX_COMMANDS=(sh)
        ;;
    linger-native-elf-tmp-marker-with-build-prop)
        cat >"$WRAPPER_TEMPLATE" <<EOF
#!/bin/sh
/bin/expose-native-marker &
exec "/$STOCK_INIT_BACKUP_NAME" "\$@"
EOF
        build_native_marker_binary "$NATIVE_MARKER_ELF_SOURCE" "$NATIVE_MARKER_ELF_BINARY"
        BUSYBOX_COMMANDS=(sh)
        ;;
    expose-init-poll-handoff-with-build-prop|expose-init-poll-no-handoff-with-build-prop)
        build_expose_init_binary "$EXPOSE_INIT_BINARY"
        if [ "$EXPOSE_INIT_ENABLE_PAYLOAD" = "1" ]; then
            build_expose_payload_binary "$EXPOSE_PAYLOAD_BINARY"
        fi
        BUSYBOX_COMMANDS=()
        ;;
    linger-busybox-kmsg-with-build-prop)
        cat >"$WRAPPER_TEMPLATE" <<EOF
#!/bin/sh
(
    /bin/busybox sleep "$BUSYBOX_KMSG_DELAY_SECONDS"
    if [ -w /dev/kmsg ]; then
        echo "<6>EXPOSE-INITBOOT: busybox lingering kmsg marker probe=$PROBE_TAG delay=$BUSYBOX_KMSG_DELAY_SECONDS" >/dev/kmsg
    fi
    exec /bin/busybox sleep "$BUSYBOX_LINGER_SECONDS"
) &
exec "/$STOCK_INIT_BACKUP_NAME" "\$@"
EOF
        BUSYBOX_COMMANDS=(sh)
        ;;
    linger-busybox-tmp-marker-with-build-prop)
        cat >"$WRAPPER_TEMPLATE" <<EOF
#!/bin/sh
TMP_MARKER_PATH='$TMP_MARKER_PATH'
TMP_MARKER_DELAY='$BUSYBOX_TMP_MARKER_DELAY_SECONDS'
PROBE_TAG='$PROBE_TAG'

(
    /bin/busybox sleep "\$TMP_MARKER_DELAY"
    umask 022

    attr=''
    cgroup=''
    if [ -r /proc/self/attr/current ]; then
        IFS= read -r attr </proc/self/attr/current || true
    fi
    if [ -r /proc/self/cgroup ]; then
        IFS= read -r cgroup </proc/self/cgroup || true
    fi

    {
        echo "probe=\$PROBE_TAG"
        echo "mode=linger-busybox-tmp-marker-with-build-prop"
        echo "pid=\$\$"
        echo "ppid=\$PPID"
        echo "attr=\$attr"
        echo "cgroup=\$cgroup"
    } >"\$TMP_MARKER_PATH" 2>/dev/null || true

    exec /bin/busybox sleep "$BUSYBOX_LINGER_SECONDS"
) &
exec "/$STOCK_INIT_BACKUP_NAME" "\$@"
EOF
        BUSYBOX_COMMANDS=(sh)
        ;;
    rc-write-data-marker)
        cat >"$RC_MARKER_TEMPLATE" <<EOF
on property:sys.boot_completed=1
    write $DATA_MARKER_PATH $PROBE_TAG
EOF
        BUSYBOX_COMMANDS=()
        ;;
    ramdisk-build-prop)
        cat >"$RAMDISK_PROP_TEMPLATE" <<EOF
$RAMDISK_PROP_KEY=$RAMDISK_PROP_VALUE
EOF
        BUSYBOX_COMMANDS=()
        ;;
    ramdisk-build-prop-comment)
        cat >"$RAMDISK_PROP_TEMPLATE" <<EOF
$RAMDISK_PROP_COMMENT
EOF
        BUSYBOX_COMMANDS=()
        ;;
    existing-rc-comment)
        BUSYBOX_COMMANDS=()
        ;;
    existing-rc-setprop-with-build-prop)
        BUSYBOX_COMMANDS=()
        ;;
    ramdisk-marker-file)
        BUSYBOX_COMMANDS=()
        ;;
    aggressive)
        cat >"$WRAPPER_TEMPLATE" <<EOF
#!/bin/sh
PATH=/bin

PROBE_TAG='$PROBE_TAG'
STOCK_INIT='/$STOCK_INIT_BACKUP_NAME'
METADATA_MARKER_PATH='$METADATA_MARKER_PATH'
DATA_MARKER_PATH='$DATA_MARKER_PATH'

log() {
    if [ -w /dev/kmsg ]; then
        echo "<6>EXPOSE-INITBOOT: \$*" >/dev/kmsg
    fi
}

mount -t proc proc /proc 2>/dev/null || true
mount -t sysfs sysfs /sys 2>/dev/null || true
mount -t devtmpfs devtmpfs /dev 2>/dev/null || true

log "wrapper entered probe=\$PROBE_TAG"

if [ -r /proc/cmdline ]; then
    log "cmdline=\$(cat /proc/cmdline)"
fi

if [ -x "\$STOCK_INIT" ]; then
    log "handoff target present path=\$STOCK_INIT"
else
    log "handoff target missing path=\$STOCK_INIT"
fi

(
    sleep 1
    log "background marker after 1s probe=\$PROBE_TAG"
    sleep 4
    log "background marker after 5s probe=\$PROBE_TAG"

    for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
        if grep -q ' /metadata ' /proc/mounts 2>/dev/null; then
            mkdir -p "\$(dirname "\$METADATA_MARKER_PATH")" 2>/dev/null || true
            echo "\$PROBE_TAG" >"\$METADATA_MARKER_PATH" 2>/dev/null || true
            log "metadata marker attempted path=\$METADATA_MARKER_PATH"
            break
        fi
        sleep 1
    done

    for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
        if grep -q ' /data ' /proc/mounts 2>/dev/null; then
            mkdir -p "\$(dirname "\$DATA_MARKER_PATH")" 2>/dev/null || true
            echo "\$PROBE_TAG" >"\$DATA_MARKER_PATH" 2>/dev/null || true
            log "data marker attempted path=\$DATA_MARKER_PATH"
            break
        fi
        sleep 1
    done
) &

exec "\$STOCK_INIT" "\$@"
EOF
        BUSYBOX_COMMANDS=(sh mount cat sleep mkdir ls touch grep echo uname head dirname)
        ;;
    *)
        echo "ERROR: Unsupported WRAPPER_MODE: $WRAPPER_MODE" >&2
        echo "Use WRAPPER_MODE=minimal, WRAPPER_MODE=deferred-kmsg, WRAPPER_MODE=deferred-data-marker, WRAPPER_MODE=deferred-debug-prop-with-build-prop, WRAPPER_MODE=linger-busybox-ps-with-build-prop, WRAPPER_MODE=linger-busybox-delayed-ps-with-build-prop, WRAPPER_MODE=linger-busybox-helper-delayed-ps-with-build-prop, WRAPPER_MODE=linger-busybox-elf-helper-delayed-ps-with-build-prop, WRAPPER_MODE=linger-native-elf-ps-with-build-prop, WRAPPER_MODE=handoff-native-elf-ps-with-build-prop, WRAPPER_MODE=handoff-native-fexec-ps-with-build-prop, WRAPPER_MODE=handoff-native-self-fexec-ps-with-build-prop, WRAPPER_MODE=handoff-native-self-execveat-ps-with-build-prop, WRAPPER_MODE=handoff-native-self-proc-fd-ps-with-build-prop, WRAPPER_MODE=handoff-native-memfd-ps-with-build-prop, WRAPPER_MODE=linger-native-elf-tmp-marker-with-build-prop, WRAPPER_MODE=expose-init-poll-handoff-with-build-prop, WRAPPER_MODE=expose-init-poll-no-handoff-with-build-prop, WRAPPER_MODE=linger-busybox-kmsg-with-build-prop, WRAPPER_MODE=linger-busybox-tmp-marker-with-build-prop, WRAPPER_MODE=rc-write-data-marker, WRAPPER_MODE=ramdisk-build-prop, WRAPPER_MODE=ramdisk-build-prop-comment, WRAPPER_MODE=existing-rc-comment, WRAPPER_MODE=existing-rc-setprop-with-build-prop, WRAPPER_MODE=ramdisk-marker-file, or WRAPPER_MODE=aggressive." >&2
        exit 1
        ;;
esac
BUSYBOX_COMMANDS_STR="${BUSYBOX_COMMANDS[*]}"

FAKEROOT_SCRIPT="$WORK_DIR/fakeroot-repack.sh"
cat >"$FAKEROOT_SCRIPT" <<EOF
#!/bin/bash
set -euo pipefail
cd "$ROOT_DIR"
set +e
lz4 -dc "$STOCK_RAMDISK_IMAGE" | cpio -idmu --quiet
status=\$?
set -e
if [ "\$status" -ne 0 ] && [ "\$status" -ne 2 ]; then
    echo "ERROR: failed to extract stock init_boot ramdisk (cpio exit \$status)" >&2
    exit "\$status"
fi

if [ ! -x init ]; then
    echo "ERROR: Stock init_boot ramdisk did not contain an executable /init" >&2
    exit 1
fi

if [ "$WRAPPER_MODE" = "rc-write-data-marker" ]; then
    mkdir -p system/etc/init
    install -m 0644 "$RC_MARKER_TEMPLATE" system/etc/init/expose-initboot-marker.rc
elif [ "$WRAPPER_MODE" = "ramdisk-build-prop" ]; then
    mkdir -p system/etc/ramdisk
    if [ -f system/etc/ramdisk/build.prop ]; then
        awk -F= -v OFS='=' -v key="$RAMDISK_PROP_KEY" -v value="$RAMDISK_PROP_VALUE" '
            \$1 == key {
                print key, value
                seen=1
                next
            }
            { print }
            END {
                if (!seen) {
                    print key, value
                }
            }
        ' system/etc/ramdisk/build.prop >system/etc/ramdisk/build.prop.expose-tmp
        chmod --reference=system/etc/ramdisk/build.prop system/etc/ramdisk/build.prop.expose-tmp
        mv system/etc/ramdisk/build.prop.expose-tmp system/etc/ramdisk/build.prop
    else
        cat "$RAMDISK_PROP_TEMPLATE" >system/etc/ramdisk/build.prop
    fi
elif [ "$WRAPPER_MODE" = "ramdisk-build-prop-comment" ]; then
    mkdir -p system/etc/ramdisk
    if [ -f system/etc/ramdisk/build.prop ]; then
        cat "$RAMDISK_PROP_TEMPLATE" >>system/etc/ramdisk/build.prop
    else
        cat "$RAMDISK_PROP_TEMPLATE" >system/etc/ramdisk/build.prop
    fi
elif [ "$WRAPPER_MODE" = "deferred-debug-prop-with-build-prop" ]; then
    mkdir -p system/etc/ramdisk
    if [ -f system/etc/ramdisk/build.prop ]; then
        awk -F= -v OFS='=' -v key="$RAMDISK_PROP_KEY" -v value="$RAMDISK_PROP_VALUE" '
            \$1 == key {
                print key, value
                seen=1
                next
            }
            { print }
            END {
                if (!seen) {
                    print key, value
                }
            }
        ' system/etc/ramdisk/build.prop >system/etc/ramdisk/build.prop.expose-tmp
        chmod --reference=system/etc/ramdisk/build.prop system/etc/ramdisk/build.prop.expose-tmp
        mv system/etc/ramdisk/build.prop.expose-tmp system/etc/ramdisk/build.prop
    else
        cat "$RAMDISK_PROP_TEMPLATE" >system/etc/ramdisk/build.prop
    fi

    mv init "$STOCK_INIT_BACKUP_NAME"
    mkdir -p bin
    install -m 0755 "$BUSYBOX_BIN" bin/busybox
    for cmd in $BUSYBOX_COMMANDS_STR; do
        ln -sf busybox "bin/\$cmd"
    done
    install -m 0755 "$WRAPPER_TEMPLATE" init
elif [ "$WRAPPER_MODE" = "expose-init-poll-handoff-with-build-prop" ] || [ "$WRAPPER_MODE" = "expose-init-poll-no-handoff-with-build-prop" ]; then
    mkdir -p system/etc/ramdisk
    if [ -f system/etc/ramdisk/build.prop ]; then
        awk -F= -v OFS='=' -v key="$RAMDISK_PROP_KEY" -v value="$RAMDISK_PROP_VALUE" '
            \$1 == key {
                print key, value
                seen=1
                next
            }
            { print }
            END {
                if (!seen) {
                    print key, value
                }
            }
        ' system/etc/ramdisk/build.prop >system/etc/ramdisk/build.prop.expose-tmp
        chmod --reference=system/etc/ramdisk/build.prop system/etc/ramdisk/build.prop.expose-tmp
        mv system/etc/ramdisk/build.prop.expose-tmp system/etc/ramdisk/build.prop
    else
        cat "$RAMDISK_PROP_TEMPLATE" >system/etc/ramdisk/build.prop
    fi

    mv init "$STOCK_INIT_BACKUP_NAME"
    if [ "$EXPOSE_INIT_ENABLE_LOAD_VENDOR_MODULES" = "1" ] && [ -n "$EXPOSE_INIT_MODULE_LOAD_SOURCE" ]; then
        module_load_dest=".$EXPOSE_INIT_MODULE_LOAD_LIST_PATH"
        mkdir -p "\$(dirname "\$module_load_dest")"
        install -m 0644 "$EXPOSE_INIT_MODULE_LOAD_SOURCE" "\$module_load_dest"
    fi
    if [ -n "$EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE" ]; then
        extra_module_dest=".$EXPOSE_INIT_EXTRA_MODULE_BASE_DIR"
        mkdir -p "\$extra_module_dest"
        while IFS= read -r module_entry || [ -n "\$module_entry" ]; do
            case "\$module_entry" in
                ""|\#*) continue ;;
                /*|*..*)
                    echo "ERROR: unsafe extra module entry: \$module_entry" >&2
                    exit 1
                    ;;
            esac
            module_src="$EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR/\$module_entry"
            module_dst="\$extra_module_dest/\$module_entry"
            if [ ! -f "\$module_src" ]; then
                echo "ERROR: extra module not found: \$module_src" >&2
                exit 1
            fi
            mkdir -p "\$(dirname "\$module_dst")"
            install -m 0644 "\$module_src" "\$module_dst"
        done <"$EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE"
    fi
    if [ -n "$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE" ]; then
        extra_firmware_dest=".$EXPOSE_INIT_EXTRA_FIRMWARE_BASE_DIR"
        mkdir -p "\$extra_firmware_dest"
        while IFS= read -r firmware_entry || [ -n "\$firmware_entry" ]; do
            case "\$firmware_entry" in
                ""|\#*) continue ;;
                /*|*..*)
                    echo "ERROR: unsafe extra firmware entry: \$firmware_entry" >&2
                    exit 1
                    ;;
            esac
            firmware_src="$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE_DIR/\$firmware_entry"
            firmware_dst="\$extra_firmware_dest/\$firmware_entry"
            if [ ! -f "\$firmware_src" ]; then
                echo "ERROR: extra firmware not found: \$firmware_src" >&2
                exit 1
            fi
            mkdir -p "\$(dirname "\$firmware_dst")"
            install -m 0644 "\$firmware_src" "\$firmware_dst"
        done <"$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE"
    fi
    if [ "$EXPOSE_INIT_ENABLE_PAYLOAD" = "1" ]; then
        install -m 0755 "$EXPOSE_PAYLOAD_BINARY" expose-tool
        install -m 0644 "$EXPOSE_INIT_PAYLOAD_RC_SOURCE" expose-rc
    fi
    install -m 0755 "$EXPOSE_INIT_BINARY" init
elif [ "$WRAPPER_MODE" = "linger-busybox-ps-with-build-prop" ] || [ "$WRAPPER_MODE" = "linger-busybox-delayed-ps-with-build-prop" ] || [ "$WRAPPER_MODE" = "linger-busybox-helper-delayed-ps-with-build-prop" ] || [ "$WRAPPER_MODE" = "linger-busybox-elf-helper-delayed-ps-with-build-prop" ] || [ "$WRAPPER_MODE" = "linger-native-elf-ps-with-build-prop" ] || [ "$WRAPPER_MODE" = "handoff-native-elf-ps-with-build-prop" ] || [ "$WRAPPER_MODE" = "handoff-native-fexec-ps-with-build-prop" ] || [ "$WRAPPER_MODE" = "handoff-native-self-fexec-ps-with-build-prop" ] || [ "$WRAPPER_MODE" = "handoff-native-self-execveat-ps-with-build-prop" ] || [ "$WRAPPER_MODE" = "handoff-native-self-proc-fd-ps-with-build-prop" ] || [ "$WRAPPER_MODE" = "handoff-native-memfd-ps-with-build-prop" ] || [ "$WRAPPER_MODE" = "linger-native-elf-tmp-marker-with-build-prop" ] || [ "$WRAPPER_MODE" = "linger-busybox-kmsg-with-build-prop" ] || [ "$WRAPPER_MODE" = "linger-busybox-tmp-marker-with-build-prop" ]; then
    mkdir -p system/etc/ramdisk
    if [ -f system/etc/ramdisk/build.prop ]; then
        awk -F= -v OFS='=' -v key="$RAMDISK_PROP_KEY" -v value="$RAMDISK_PROP_VALUE" '
            \$1 == key {
                print key, value
                seen=1
                next
            }
            { print }
            END {
                if (!seen) {
                    print key, value
                }
            }
        ' system/etc/ramdisk/build.prop >system/etc/ramdisk/build.prop.expose-tmp
        chmod --reference=system/etc/ramdisk/build.prop system/etc/ramdisk/build.prop.expose-tmp
        mv system/etc/ramdisk/build.prop.expose-tmp system/etc/ramdisk/build.prop
    else
        cat "$RAMDISK_PROP_TEMPLATE" >system/etc/ramdisk/build.prop
    fi

    mv init "$STOCK_INIT_BACKUP_NAME"
    mkdir -p bin
    install -m 0755 "$BUSYBOX_BIN" bin/busybox
    for cmd in $BUSYBOX_COMMANDS_STR; do
        ln -sf busybox "bin/\$cmd"
    done
    if [ "$WRAPPER_MODE" = "linger-busybox-helper-delayed-ps-with-build-prop" ]; then
        install -m 0755 "$HELPER_TEMPLATE" bin/expose-delayed-linger
    elif [ "$WRAPPER_MODE" = "linger-busybox-elf-helper-delayed-ps-with-build-prop" ]; then
        install -m 0755 "$HELPER_ELF_BINARY" bin/expose-delayed-linger
    elif [ "$WRAPPER_MODE" = "linger-native-elf-ps-with-build-prop" ]; then
        install -m 0755 "$NATIVE_LINGER_ELF_BINARY" bin/expose-native-linger
    elif [ "$WRAPPER_MODE" = "handoff-native-elf-ps-with-build-prop" ]; then
        install -m 0755 "$NATIVE_STAGE1_ELF_BINARY" bin/expose-native-stage1
        install -m 0755 "$NATIVE_STAGE2_ELF_BINARY" bin/expose-native-stage2
    elif [ "$WRAPPER_MODE" = "handoff-native-fexec-ps-with-build-prop" ]; then
        install -m 0755 "$NATIVE_FEXEC_STAGE1_ELF_BINARY" bin/expose-native-stage1-fexec
        install -m 0755 "$NATIVE_FEXEC_STAGE2_ELF_BINARY" bin/expose-native-stage2
    elif [ "$WRAPPER_MODE" = "handoff-native-self-fexec-ps-with-build-prop" ]; then
        install -m 0755 "$NATIVE_SELF_FEXEC_ELF_BINARY" bin/expose-native-self-fexec
    elif [ "$WRAPPER_MODE" = "handoff-native-self-execveat-ps-with-build-prop" ]; then
        install -m 0755 "$NATIVE_SELF_EXECVEAT_ELF_BINARY" bin/expose-native-self-execveat
    elif [ "$WRAPPER_MODE" = "handoff-native-self-proc-fd-ps-with-build-prop" ]; then
        install -m 0755 "$NATIVE_SELF_PROC_FD_ELF_BINARY" bin/expose-native-self-proc-fd
    elif [ "$WRAPPER_MODE" = "handoff-native-memfd-ps-with-build-prop" ]; then
        install -m 0755 "$NATIVE_MEMFD_STAGE1_ELF_BINARY" bin/expose-native-stage1-memfd
        install -m 0755 "$NATIVE_MEMFD_STAGE2_ELF_BINARY" bin/expose-native-stage2
    elif [ "$WRAPPER_MODE" = "linger-native-elf-tmp-marker-with-build-prop" ]; then
        install -m 0755 "$NATIVE_MARKER_ELF_BINARY" bin/expose-native-marker
    fi
    install -m 0755 "$WRAPPER_TEMPLATE" init
elif [ "$WRAPPER_MODE" = "existing-rc-comment" ]; then
    if [ ! -f "$RAMDISK_RC_PATH" ]; then
        echo "ERROR: Existing rc file not found in stock ramdisk: $RAMDISK_RC_PATH" >&2
        exit 1
    fi
    printf '\n%s\n' "$RAMDISK_RC_COMMENT" >>"$RAMDISK_RC_PATH"
elif [ "$WRAPPER_MODE" = "existing-rc-setprop-with-build-prop" ]; then
    if [ ! -f "$RAMDISK_RC_PATH" ]; then
        echo "ERROR: Existing rc file not found in stock ramdisk: $RAMDISK_RC_PATH" >&2
        exit 1
    fi
    if [ ! -f system/etc/ramdisk/build.prop ]; then
        echo "ERROR: Expected ramdisk build.prop missing from stock ramdisk" >&2
        exit 1
    fi

    awk -F= -v OFS='=' -v key="$RAMDISK_PROP_KEY" -v value="$RAMDISK_PROP_VALUE" '
        \$1 == key {
            print key, value
            seen=1
            next
        }
        { print }
        END {
            if (!seen) {
                print key, value
            }
        }
    ' system/etc/ramdisk/build.prop >system/etc/ramdisk/build.prop.expose-tmp
    chmod --reference=system/etc/ramdisk/build.prop system/etc/ramdisk/build.prop.expose-tmp
    mv system/etc/ramdisk/build.prop.expose-tmp system/etc/ramdisk/build.prop

    awk -v key="$RC_SET_PROP_KEY" -v value="$RC_SET_PROP_VALUE" '
        \$1 == "setprop" && \$2 == key {
            print "    setprop " key " " value
            seen=1
            next
        }
        { print }
        END {
            if (!seen) {
                exit 19
            }
        }
    ' "$RAMDISK_RC_PATH" >"$RAMDISK_RC_PATH.expose-tmp" || {
        status=\$?
        rm -f "$RAMDISK_RC_PATH.expose-tmp"
        if [ "\$status" -eq 19 ]; then
            echo "ERROR: Existing rc setprop target not found: $RC_SET_PROP_KEY in $RAMDISK_RC_PATH" >&2
            exit 1
        fi
        exit "\$status"
    }
    chmod --reference="$RAMDISK_RC_PATH" "$RAMDISK_RC_PATH.expose-tmp"
    mv "$RAMDISK_RC_PATH.expose-tmp" "$RAMDISK_RC_PATH"
elif [ "$WRAPPER_MODE" = "ramdisk-marker-file" ]; then
    mkdir -p "$(dirname "$RAMDISK_FILE_PATH")"
    printf '%s\n' "$RAMDISK_FILE_CONTENT" >"$RAMDISK_FILE_PATH"
else
    mv init "$STOCK_INIT_BACKUP_NAME"
    mkdir -p bin
    install -m 0755 "$BUSYBOX_BIN" bin/busybox
    for cmd in $BUSYBOX_COMMANDS_STR; do
        ln -sf busybox "bin/\$cmd"
    done

    install -m 0755 "$WRAPPER_TEMPLATE" init
fi
find . -print0 | cpio --null -o --format=newc >"$MERGED_CPIO"
EOF
chmod 0755 "$FAKEROOT_SCRIPT"

"${FAKEROOT[@]}" bash "$FAKEROOT_SCRIPT"

lz4 -l -z -f "$MERGED_CPIO" "$MERGED_RAMDISK" >/dev/null

set_mkbootimg_arg --ramdisk "$MERGED_RAMDISK"
set_mkbootimg_arg --output "$OUTPUT_IMAGE"

"${AVBTOOL[@]}" info_image --image "$STOCK_INIT_BOOT_IMAGE" >"$AVB_INFO_FILE"

PARTITION_SIZE="$(parse_avb_value "Image size" "$AVB_INFO_FILE" | awk '{ print $1 }')"
ROLLBACK_INDEX="$(parse_avb_value "Rollback Index" "$AVB_INFO_FILE" | awk '{ print $1 }')"
SALT="$(sed -n 's/^      Salt: *//p' "$AVB_INFO_FILE" | head -1)"
PARTITION_NAME="$(sed -n 's/^      Partition Name: *//p' "$AVB_INFO_FILE" | head -1)"
INIT_BOOT_OS_VERSION="$(parse_avb_prop "com.android.build.init_boot.os_version" "$AVB_INFO_FILE")"
INIT_BOOT_FINGERPRINT="$(parse_avb_prop "com.android.build.init_boot.fingerprint" "$AVB_INFO_FILE")"
INIT_BOOT_SECURITY_PATCH="$(parse_avb_prop "com.android.build.init_boot.security_patch" "$AVB_INFO_FILE")"

if [ -z "$PARTITION_SIZE" ] || [ -z "$ROLLBACK_INDEX" ] || [ -z "$SALT" ] || [ -z "$PARTITION_NAME" ]; then
    echo "ERROR: Could not parse required AVB footer metadata from $STOCK_INIT_BOOT_IMAGE" >&2
    exit 1
fi

mkdir -p "$(dirname "$OUTPUT_IMAGE")"

echo "Building Pixel init_boot probe image:"
echo "  output:         $OUTPUT_IMAGE"
echo "  probe tag:      $PROBE_TAG"
echo "  wrapper mode:   $WRAPPER_MODE"
if [ "$WRAPPER_MODE" = "deferred-kmsg" ]; then
    echo "  deferred delay: $DEFERRED_KMSG_DELAY_SECONDS"
elif [ "$WRAPPER_MODE" = "deferred-data-marker" ]; then
    echo "  data attempts:  $DEFERRED_DATA_MARKER_MAX_ATTEMPTS"
    echo "  data interval:  $DEFERRED_DATA_MARKER_INTERVAL_SECONDS"
    echo "  data marker:    $DATA_MARKER_PATH"
elif [ "$WRAPPER_MODE" = "deferred-debug-prop-with-build-prop" ]; then
    echo "  debug prop:     $DEBUG_PROP_KEY"
    echo "  debug value:    $DEBUG_PROP_VALUE"
    echo "  debug attempts: $DEFERRED_DEBUG_PROP_MAX_ATTEMPTS"
    echo "  debug interval: $DEFERRED_DEBUG_PROP_INTERVAL_SECONDS"
    echo "  ramdisk prop:   $RAMDISK_PROP_KEY"
    echo "  prop value:     $RAMDISK_PROP_VALUE"
elif [ "$WRAPPER_MODE" = "linger-busybox-ps-with-build-prop" ]; then
    echo "  busybox linger: $BUSYBOX_LINGER_SECONDS"
    echo "  ramdisk prop:   $RAMDISK_PROP_KEY"
    echo "  prop value:     $RAMDISK_PROP_VALUE"
elif [ "$WRAPPER_MODE" = "linger-busybox-delayed-ps-with-build-prop" ]; then
    echo "  busybox delay:  $BUSYBOX_DELAYED_LINGER_DELAY_SECONDS"
    echo "  busybox linger: $BUSYBOX_LINGER_SECONDS"
    echo "  ramdisk prop:   $RAMDISK_PROP_KEY"
    echo "  prop value:     $RAMDISK_PROP_VALUE"
elif [ "$WRAPPER_MODE" = "linger-busybox-helper-delayed-ps-with-build-prop" ]; then
    echo "  busybox delay:  $BUSYBOX_HELPER_DELAY_SECONDS"
    echo "  busybox linger: $BUSYBOX_LINGER_SECONDS"
    echo "  helper path:    /bin/expose-delayed-linger"
    echo "  ramdisk prop:   $RAMDISK_PROP_KEY"
    echo "  prop value:     $RAMDISK_PROP_VALUE"
elif [ "$WRAPPER_MODE" = "linger-busybox-elf-helper-delayed-ps-with-build-prop" ]; then
    echo "  busybox delay:  $BUSYBOX_HELPER_DELAY_SECONDS"
    echo "  busybox linger: $BUSYBOX_LINGER_SECONDS"
    echo "  helper path:    /bin/expose-delayed-linger (ELF)"
    echo "  ramdisk prop:   $RAMDISK_PROP_KEY"
    echo "  prop value:     $RAMDISK_PROP_VALUE"
elif [ "$WRAPPER_MODE" = "linger-native-elf-ps-with-build-prop" ]; then
    echo "  native delay:   $NATIVE_LINGER_DELAY_SECONDS"
    echo "  native linger:  $NATIVE_LINGER_SECONDS"
    echo "  helper path:    /bin/expose-native-linger"
    echo "  ramdisk prop:   $RAMDISK_PROP_KEY"
    echo "  prop value:     $RAMDISK_PROP_VALUE"
elif [ "$WRAPPER_MODE" = "handoff-native-elf-ps-with-build-prop" ]; then
    echo "  handoff delay:  $NATIVE_LINGER_DELAY_SECONDS"
    echo "  stage2 linger:  $NATIVE_LINGER_SECONDS"
    echo "  helper path:    /bin/expose-native-stage1 -> /bin/expose-native-stage2"
    echo "  stage2 exec:    $NATIVE_STAGE2_EXEC_PATH"
    echo "  ramdisk prop:   $RAMDISK_PROP_KEY"
    echo "  prop value:     $RAMDISK_PROP_VALUE"
elif [ "$WRAPPER_MODE" = "handoff-native-fexec-ps-with-build-prop" ]; then
    echo "  handoff delay:  $NATIVE_LINGER_DELAY_SECONDS"
    echo "  stage2 linger:  $NATIVE_LINGER_SECONDS"
    echo "  helper path:    /bin/expose-native-stage1-fexec -> fexecve(stage2)"
    echo "  stage2 open:    $NATIVE_STAGE2_EXEC_PATH"
    echo "  ramdisk prop:   $RAMDISK_PROP_KEY"
    echo "  prop value:     $RAMDISK_PROP_VALUE"
elif [ "$WRAPPER_MODE" = "handoff-native-self-fexec-ps-with-build-prop" ]; then
    echo "  handoff delay:  $NATIVE_LINGER_DELAY_SECONDS"
    echo "  handoff ms:     $NATIVE_LINGER_DELAY_MILLISECONDS"
    echo "  self linger:    $NATIVE_LINGER_SECONDS"
    echo "  helper path:    /bin/expose-native-self-fexec -> delayed self-fexec"
    echo "  self open:      /bin/expose-native-self-fexec"
    echo "  ramdisk prop:   $RAMDISK_PROP_KEY"
    echo "  prop value:     $RAMDISK_PROP_VALUE"
elif [ "$WRAPPER_MODE" = "handoff-native-self-execveat-ps-with-build-prop" ]; then
    echo "  handoff delay:  $NATIVE_LINGER_DELAY_SECONDS"
    echo "  handoff ms:     $NATIVE_LINGER_DELAY_MILLISECONDS"
    echo "  self linger:    $NATIVE_LINGER_SECONDS"
    echo "  helper path:    /bin/expose-native-self-execveat -> delayed execveat(AT_EMPTY_PATH)"
    echo "  self open:      /bin/expose-native-self-execveat"
    echo "  ramdisk prop:   $RAMDISK_PROP_KEY"
    echo "  prop value:     $RAMDISK_PROP_VALUE"
elif [ "$WRAPPER_MODE" = "handoff-native-self-proc-fd-ps-with-build-prop" ]; then
    echo "  handoff delay:  $NATIVE_LINGER_DELAY_SECONDS"
    echo "  handoff ms:     $NATIVE_LINGER_DELAY_MILLISECONDS"
    echo "  self linger:    $NATIVE_LINGER_SECONDS"
    echo "  helper path:    /bin/expose-native-self-proc-fd -> execve(/proc/self/fd/N)"
    echo "  self open:      /bin/expose-native-self-proc-fd"
    echo "  ramdisk prop:   $RAMDISK_PROP_KEY"
    echo "  prop value:     $RAMDISK_PROP_VALUE"
elif [ "$WRAPPER_MODE" = "handoff-native-memfd-ps-with-build-prop" ]; then
    echo "  handoff delay:  $NATIVE_LINGER_DELAY_SECONDS"
    echo "  stage2 linger:  $NATIVE_LINGER_SECONDS"
    echo "  helper path:    /bin/expose-native-stage1-memfd -> memfd(stage2)"
    echo "  stage2 source:  $NATIVE_STAGE2_EXEC_PATH"
    echo "  ramdisk prop:   $RAMDISK_PROP_KEY"
    echo "  prop value:     $RAMDISK_PROP_VALUE"
elif [ "$WRAPPER_MODE" = "linger-native-elf-tmp-marker-with-build-prop" ]; then
    echo "  native delay:   $NATIVE_MARKER_DELAY_SECONDS"
    echo "  native linger:  $NATIVE_MARKER_LINGER_SECONDS"
    echo "  marker path:    $NATIVE_MARKER_PATH"
    echo "  marker content: $NATIVE_MARKER_CONTENT"
    echo "  helper path:    /bin/expose-native-marker"
    echo "  ramdisk prop:   $RAMDISK_PROP_KEY"
    echo "  prop value:     $RAMDISK_PROP_VALUE"
elif [ "$WRAPPER_MODE" = "expose-init-poll-handoff-with-build-prop" ] || [ "$WRAPPER_MODE" = "expose-init-poll-no-handoff-with-build-prop" ]; then
    echo "  expose init:    $EXPOSE_INIT_SOURCE"
    if [ "$WRAPPER_MODE" = "expose-init-poll-no-handoff-with-build-prop" ]; then
        echo "  stage0 mode:    poll_no_handoff"
    else
        echo "  stage0 mode:    poll_handoff"
    fi
    echo "  stage0 seconds: $EXPOSE_INIT_STAGE0_SECONDS"
    echo "  pmsg evidence:  $EXPOSE_INIT_ENABLE_PMSG_EVIDENCE"
    echo "  explicit /dev:  $EXPOSE_INIT_ENABLE_EXPLICIT_DEV"
    echo "  inspect by-name: $EXPOSE_INIT_ENABLE_INSPECT_BY_NAME"
    echo "  load modules:   $EXPOSE_INIT_ENABLE_LOAD_VENDOR_MODULES"
    echo "  module list:    $EXPOSE_INIT_MODULE_LOAD_LIST_PATH"
    echo "  module source:  ${EXPOSE_INIT_MODULE_LOAD_SOURCE:-none}"
    echo "  module base:    $EXPOSE_INIT_MODULE_BASE_DIR"
    echo "  module passes:  $EXPOSE_INIT_MODULE_LOAD_PASSES"
    echo "  extra modules:  ${EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE:-none}"
    echo "  extra source:   ${EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR:-none}"
    echo "  extra base:     ${EXPOSE_INIT_EXTRA_MODULE_BASE_DIR:-none}"
    echo "  extra firmware: ${EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE:-none}"
    echo "  firmware source: ${EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE_DIR:-none}"
    echo "  firmware base:  ${EXPOSE_INIT_EXTRA_FIRMWARE_BASE_DIR:-none}"
    echo "  storage probe:  $EXPOSE_INIT_ENABLE_STORAGE_PROBE"
    echo "  UFS driver diag: $EXPOSE_INIT_ENABLE_UFS_DRIVER_DIAG"
    echo "  display driver diag: $EXPOSE_INIT_ENABLE_DISPLAY_DRIVER_DIAG"
    echo "  display supplier bind diag: $EXPOSE_INIT_ENABLE_DISPLAY_SUPPLIER_BIND_DIAG"
    echo "  pre-keyboard status: $EXPOSE_INIT_ENABLE_PRE_KEYBOARD_STATUS"
    echo "  control plane:  $EXPOSE_INIT_ENABLE_CONTROL_PLANE"
    echo "  control seconds: $EXPOSE_INIT_STAGE0_CONTROL_SECONDS"
    echo "  durable evidence: $EXPOSE_INIT_ENABLE_DURABLE_EVIDENCE"
    echo "  exit bootloader:  $EXPOSE_INIT_ENABLE_EXIT_BOOTLOADER"
    echo "  payload:          $EXPOSE_INIT_ENABLE_PAYLOAD"
    echo "  payload tool:     $EXPOSE_INIT_PAYLOAD_TOOL_SOURCE"
    echo "  payload rc:       $EXPOSE_INIT_PAYLOAD_RC_SOURCE"
    echo "  usb control:      $EXPOSE_INIT_ENABLE_USB_CONTROL"
    echo "  usb bind:         $EXPOSE_INIT_ENABLE_USB_CONTROL_BIND"
    echo "  usb hid:          $EXPOSE_INIT_ENABLE_USB_GADGET_HID"
    echo "  usb ncm:          $EXPOSE_INIT_ENABLE_USB_GADGET_NCM"
    echo "  usb role force:   $EXPOSE_INIT_ENABLE_USB_ROLE_FORCE"
    echo "  usb driver diag:  $EXPOSE_INIT_ENABLE_USB_DRIVER_DIAG"
    echo "  boot prop marker: $EXPOSE_INIT_ENABLE_BOOT_PROP_MARKER"
    echo "  boot prop path:   $EXPOSE_INIT_BOOT_PROP_MARKER_PATH"
    echo "  boot prop key:    $EXPOSE_INIT_BOOT_PROP_MARKER_KEY"
    echo "  boot prop prefix: $EXPOSE_INIT_BOOT_PROP_MARKER_PREFIX"
    echo "  stock init backup: /$STOCK_INIT_BACKUP_NAME"
    echo "  ramdisk prop:   $RAMDISK_PROP_KEY"
    echo "  prop value:     $RAMDISK_PROP_VALUE"
elif [ "$WRAPPER_MODE" = "linger-busybox-kmsg-with-build-prop" ]; then
    echo "  busybox delay:  $BUSYBOX_KMSG_DELAY_SECONDS"
    echo "  busybox linger: $BUSYBOX_LINGER_SECONDS"
    echo "  ramdisk prop:   $RAMDISK_PROP_KEY"
    echo "  prop value:     $RAMDISK_PROP_VALUE"
elif [ "$WRAPPER_MODE" = "linger-busybox-tmp-marker-with-build-prop" ]; then
    echo "  busybox delay:  $BUSYBOX_TMP_MARKER_DELAY_SECONDS"
    echo "  busybox linger: $BUSYBOX_LINGER_SECONDS"
    echo "  tmp marker:     $TMP_MARKER_PATH"
    echo "  ramdisk prop:   $RAMDISK_PROP_KEY"
    echo "  prop value:     $RAMDISK_PROP_VALUE"
elif [ "$WRAPPER_MODE" = "rc-write-data-marker" ]; then
    echo "  data marker:    $DATA_MARKER_PATH"
elif [ "$WRAPPER_MODE" = "ramdisk-build-prop" ]; then
    echo "  ramdisk prop:   $RAMDISK_PROP_KEY"
    echo "  prop value:     $RAMDISK_PROP_VALUE"
elif [ "$WRAPPER_MODE" = "ramdisk-build-prop-comment" ]; then
    echo "  prop comment:   $RAMDISK_PROP_COMMENT"
elif [ "$WRAPPER_MODE" = "existing-rc-comment" ]; then
    echo "  rc path:        $RAMDISK_RC_PATH"
    echo "  rc comment:     $RAMDISK_RC_COMMENT"
elif [ "$WRAPPER_MODE" = "existing-rc-setprop-with-build-prop" ]; then
    echo "  rc path:        $RAMDISK_RC_PATH"
    echo "  rc setprop:     $RC_SET_PROP_KEY=$RC_SET_PROP_VALUE"
    echo "  ramdisk prop:   $RAMDISK_PROP_KEY"
    echo "  prop value:     $RAMDISK_PROP_VALUE"
elif [ "$WRAPPER_MODE" = "ramdisk-marker-file" ]; then
    echo "  file path:      $RAMDISK_FILE_PATH"
    echo "  file content:   $RAMDISK_FILE_CONTENT"
fi
echo "  partition size: $PARTITION_SIZE"
mkbootimg "${MKBOOTIMG_ARGS[@]}"

unpack_bootimg --boot_img "$OUTPUT_IMAGE" --out "$WORK_DIR/verify" >"$VERIFY_INFO_FILE"

"${AVBTOOL[@]}" add_hash_footer \
    --image "$OUTPUT_IMAGE" \
    --partition_name "$PARTITION_NAME" \
    --partition_size "$PARTITION_SIZE" \
    --algorithm NONE \
    --rollback_index "$ROLLBACK_INDEX" \
    --salt "$SALT" \
    --prop "com.android.build.init_boot.os_version:$INIT_BOOT_OS_VERSION" \
    --prop "com.android.build.init_boot.fingerprint:$INIT_BOOT_FINGERPRINT" \
    --prop "com.android.build.init_boot.security_patch:$INIT_BOOT_SECURITY_PATCH"

sha256sum "$OUTPUT_IMAGE"

cat <<EOF
Created Pixel init_boot probe image: $OUTPUT_IMAGE
Wrapper mode: $WRAPPER_MODE
$(if [ "$WRAPPER_MODE" = "deferred-kmsg" ]; then printf 'Deferred delay: %s seconds\n' "$DEFERRED_KMSG_DELAY_SECONDS"; fi)
$(if [ "$WRAPPER_MODE" = "deferred-data-marker" ]; then printf 'Data marker path: %s\nData attempts: %s\nData interval: %s seconds\n' "$DATA_MARKER_PATH" "$DEFERRED_DATA_MARKER_MAX_ATTEMPTS" "$DEFERRED_DATA_MARKER_INTERVAL_SECONDS"; fi)
$(if [ "$WRAPPER_MODE" = "deferred-debug-prop-with-build-prop" ]; then printf 'Debug property: %s=%s\nDebug attempts: %s\nDebug interval: %s seconds\nRamdisk property: %s=%s\n' "$DEBUG_PROP_KEY" "$DEBUG_PROP_VALUE" "$DEFERRED_DEBUG_PROP_MAX_ATTEMPTS" "$DEFERRED_DEBUG_PROP_INTERVAL_SECONDS" "$RAMDISK_PROP_KEY" "$RAMDISK_PROP_VALUE"; fi)
$(if [ "$WRAPPER_MODE" = "linger-busybox-ps-with-build-prop" ]; then printf 'BusyBox linger: %s seconds\nRamdisk property: %s=%s\n' "$BUSYBOX_LINGER_SECONDS" "$RAMDISK_PROP_KEY" "$RAMDISK_PROP_VALUE"; fi)
$(if [ "$WRAPPER_MODE" = "linger-busybox-delayed-ps-with-build-prop" ]; then printf 'BusyBox delayed-linger delay: %s seconds\nBusyBox linger: %s seconds\nRamdisk property: %s=%s\n' "$BUSYBOX_DELAYED_LINGER_DELAY_SECONDS" "$BUSYBOX_LINGER_SECONDS" "$RAMDISK_PROP_KEY" "$RAMDISK_PROP_VALUE"; fi)
$(if [ "$WRAPPER_MODE" = "linger-busybox-helper-delayed-ps-with-build-prop" ]; then printf 'BusyBox helper delay: %s seconds\nBusyBox linger: %s seconds\nHelper path: /bin/expose-delayed-linger\nRamdisk property: %s=%s\n' "$BUSYBOX_HELPER_DELAY_SECONDS" "$BUSYBOX_LINGER_SECONDS" "$RAMDISK_PROP_KEY" "$RAMDISK_PROP_VALUE"; fi)
$(if [ "$WRAPPER_MODE" = "linger-busybox-elf-helper-delayed-ps-with-build-prop" ]; then printf 'BusyBox ELF helper delay: %s seconds\nBusyBox linger: %s seconds\nHelper path: /bin/expose-delayed-linger (ELF)\nRamdisk property: %s=%s\n' "$BUSYBOX_HELPER_DELAY_SECONDS" "$BUSYBOX_LINGER_SECONDS" "$RAMDISK_PROP_KEY" "$RAMDISK_PROP_VALUE"; fi)
$(if [ "$WRAPPER_MODE" = "linger-native-elf-ps-with-build-prop" ]; then printf 'Native ELF delay: %s seconds\nNative ELF linger: %s seconds\nHelper path: /bin/expose-native-linger\nRamdisk property: %s=%s\n' "$NATIVE_LINGER_DELAY_SECONDS" "$NATIVE_LINGER_SECONDS" "$RAMDISK_PROP_KEY" "$RAMDISK_PROP_VALUE"; fi)
$(if [ "$WRAPPER_MODE" = "handoff-native-elf-ps-with-build-prop" ]; then printf 'Native handoff delay: %s seconds\nNative stage2 linger: %s seconds\nHelper path: /bin/expose-native-stage1 -> /bin/expose-native-stage2\nStage2 exec path: %s\nRamdisk property: %s=%s\n' "$NATIVE_LINGER_DELAY_SECONDS" "$NATIVE_LINGER_SECONDS" "$NATIVE_STAGE2_EXEC_PATH" "$RAMDISK_PROP_KEY" "$RAMDISK_PROP_VALUE"; fi)
$(if [ "$WRAPPER_MODE" = "handoff-native-fexec-ps-with-build-prop" ]; then printf 'Native fexec handoff delay: %s seconds\nNative stage2 linger: %s seconds\nHelper path: /bin/expose-native-stage1-fexec -> fexecve(stage2)\nStage2 open path: %s\nRamdisk property: %s=%s\n' "$NATIVE_LINGER_DELAY_SECONDS" "$NATIVE_LINGER_SECONDS" "$NATIVE_STAGE2_EXEC_PATH" "$RAMDISK_PROP_KEY" "$RAMDISK_PROP_VALUE"; fi)
$(if [ "$WRAPPER_MODE" = "handoff-native-self-fexec-ps-with-build-prop" ]; then printf 'Native self-fexec handoff delay: %s seconds\nNative self-fexec handoff delay: %s ms\nNative self linger: %s seconds\nHelper path: /bin/expose-native-self-fexec -> delayed self-fexec\nSelf open path: /bin/expose-native-self-fexec\nRamdisk property: %s=%s\n' "$NATIVE_LINGER_DELAY_SECONDS" "$NATIVE_LINGER_DELAY_MILLISECONDS" "$NATIVE_LINGER_SECONDS" "$RAMDISK_PROP_KEY" "$RAMDISK_PROP_VALUE"; fi)
$(if [ "$WRAPPER_MODE" = "handoff-native-self-execveat-ps-with-build-prop" ]; then printf 'Native self-execveat handoff delay: %s seconds\nNative self-execveat handoff delay: %s ms\nNative self linger: %s seconds\nHelper path: /bin/expose-native-self-execveat -> delayed execveat(AT_EMPTY_PATH)\nSelf open path: /bin/expose-native-self-execveat\nRamdisk property: %s=%s\n' "$NATIVE_LINGER_DELAY_SECONDS" "$NATIVE_LINGER_DELAY_MILLISECONDS" "$NATIVE_LINGER_SECONDS" "$RAMDISK_PROP_KEY" "$RAMDISK_PROP_VALUE"; fi)
$(if [ "$WRAPPER_MODE" = "handoff-native-self-proc-fd-ps-with-build-prop" ]; then printf 'Native self-proc-fd handoff delay: %s seconds\nNative self-proc-fd handoff delay: %s ms\nNative self linger: %s seconds\nHelper path: /bin/expose-native-self-proc-fd -> execve(/proc/self/fd/N)\nSelf open path: /bin/expose-native-self-proc-fd\nRamdisk property: %s=%s\n' "$NATIVE_LINGER_DELAY_SECONDS" "$NATIVE_LINGER_DELAY_MILLISECONDS" "$NATIVE_LINGER_SECONDS" "$RAMDISK_PROP_KEY" "$RAMDISK_PROP_VALUE"; fi)
$(if [ "$WRAPPER_MODE" = "handoff-native-memfd-ps-with-build-prop" ]; then printf 'Native memfd handoff delay: %s seconds\nNative stage2 linger: %s seconds\nHelper path: /bin/expose-native-stage1-memfd -> memfd(stage2)\nStage2 source path: %s\nRamdisk property: %s=%s\n' "$NATIVE_LINGER_DELAY_SECONDS" "$NATIVE_LINGER_SECONDS" "$NATIVE_STAGE2_EXEC_PATH" "$RAMDISK_PROP_KEY" "$RAMDISK_PROP_VALUE"; fi)
$(if [ "$WRAPPER_MODE" = "linger-native-elf-tmp-marker-with-build-prop" ]; then printf 'Native marker delay: %s seconds\nNative marker linger: %s seconds\nMarker path: %s\nMarker content: %s\nHelper path: /bin/expose-native-marker\nRamdisk property: %s=%s\n' "$NATIVE_MARKER_DELAY_SECONDS" "$NATIVE_MARKER_LINGER_SECONDS" "$NATIVE_MARKER_PATH" "$NATIVE_MARKER_CONTENT" "$RAMDISK_PROP_KEY" "$RAMDISK_PROP_VALUE"; fi)
$(if [ "$WRAPPER_MODE" = "expose-init-poll-handoff-with-build-prop" ] || [ "$WRAPPER_MODE" = "expose-init-poll-no-handoff-with-build-prop" ]; then stage0_manifest_mode=poll_handoff; if [ "$WRAPPER_MODE" = "expose-init-poll-no-handoff-with-build-prop" ]; then stage0_manifest_mode=poll_no_handoff; fi; printf 'Expose init source: %s\nStage0 mode: %s\nStage0 seconds: %s\nPmsg evidence: %s\nExplicit /dev: %s\nInspect by-name: %s\nLoad modules: %s\nModule list: %s\nModule source: %s\nModule base: %s\nModule passes: %s\nExtra module copy list: %s\nExtra module source: %s\nStorage probe: %s\nUFS driver diag: %s\nDisplay driver diag: %s\nPre-keyboard status: %s\nControl plane: %s\nControl seconds: %s\nDurable evidence: %s\nExit bootloader: %s\nPayload: %s\nPayload tool source: %s\nPayload rc source: %s\nUSB control: %s\nUSB control bind: %s\nUSB gadget HID: %s\nUSB gadget NCM: %s\nUSB role force: %s\nUSB role force interval: %s\nUSB driver diag: %s\nUSB driver bind: %s\nBoot prop marker: %s\nBoot prop marker path: %s\nBoot prop marker key: %s\nBoot prop marker prefix: %s\nStock init backup: /%s\nRamdisk property: %s=%s\n' "$EXPOSE_INIT_SOURCE" "$stage0_manifest_mode" "$EXPOSE_INIT_STAGE0_SECONDS" "$EXPOSE_INIT_ENABLE_PMSG_EVIDENCE" "$EXPOSE_INIT_ENABLE_EXPLICIT_DEV" "$EXPOSE_INIT_ENABLE_INSPECT_BY_NAME" "$EXPOSE_INIT_ENABLE_LOAD_VENDOR_MODULES" "$EXPOSE_INIT_MODULE_LOAD_LIST_PATH" "${EXPOSE_INIT_MODULE_LOAD_SOURCE:-none}" "$EXPOSE_INIT_MODULE_BASE_DIR" "$EXPOSE_INIT_MODULE_LOAD_PASSES" "${EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE:-none}" "${EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR:-none}" "$EXPOSE_INIT_ENABLE_STORAGE_PROBE" "$EXPOSE_INIT_ENABLE_UFS_DRIVER_DIAG" "$EXPOSE_INIT_ENABLE_DISPLAY_DRIVER_DIAG" "$EXPOSE_INIT_ENABLE_PRE_KEYBOARD_STATUS" "$EXPOSE_INIT_ENABLE_CONTROL_PLANE" "$EXPOSE_INIT_STAGE0_CONTROL_SECONDS" "$EXPOSE_INIT_ENABLE_DURABLE_EVIDENCE" "$EXPOSE_INIT_ENABLE_EXIT_BOOTLOADER" "$EXPOSE_INIT_ENABLE_PAYLOAD" "$EXPOSE_INIT_PAYLOAD_TOOL_SOURCE" "$EXPOSE_INIT_PAYLOAD_RC_SOURCE" "$EXPOSE_INIT_ENABLE_USB_CONTROL" "$EXPOSE_INIT_ENABLE_USB_CONTROL_BIND" "$EXPOSE_INIT_ENABLE_USB_GADGET_HID" "$EXPOSE_INIT_ENABLE_USB_GADGET_NCM" "$EXPOSE_INIT_ENABLE_USB_ROLE_FORCE" "$EXPOSE_INIT_USB_ROLE_FORCE_INTERVAL" "$EXPOSE_INIT_ENABLE_USB_DRIVER_DIAG" "$EXPOSE_INIT_ENABLE_USB_DRIVER_BIND" "$EXPOSE_INIT_ENABLE_BOOT_PROP_MARKER" "$EXPOSE_INIT_BOOT_PROP_MARKER_PATH" "$EXPOSE_INIT_BOOT_PROP_MARKER_KEY" "$EXPOSE_INIT_BOOT_PROP_MARKER_PREFIX" "$STOCK_INIT_BACKUP_NAME" "$RAMDISK_PROP_KEY" "$RAMDISK_PROP_VALUE"; fi)
$(if [ "$WRAPPER_MODE" = "linger-busybox-kmsg-with-build-prop" ]; then printf 'BusyBox kmsg delay: %s seconds\nBusyBox linger: %s seconds\nRamdisk property: %s=%s\n' "$BUSYBOX_KMSG_DELAY_SECONDS" "$BUSYBOX_LINGER_SECONDS" "$RAMDISK_PROP_KEY" "$RAMDISK_PROP_VALUE"; fi)
$(if [ "$WRAPPER_MODE" = "linger-busybox-tmp-marker-with-build-prop" ]; then printf 'BusyBox tmp-marker delay: %s seconds\nBusyBox linger: %s seconds\nTmp marker path: %s\nRamdisk property: %s=%s\n' "$BUSYBOX_TMP_MARKER_DELAY_SECONDS" "$BUSYBOX_LINGER_SECONDS" "$TMP_MARKER_PATH" "$RAMDISK_PROP_KEY" "$RAMDISK_PROP_VALUE"; fi)
$(if [ "$WRAPPER_MODE" = "rc-write-data-marker" ]; then printf 'Data marker path: %s\n' "$DATA_MARKER_PATH"; fi)
$(if [ "$WRAPPER_MODE" = "ramdisk-build-prop" ]; then printf 'Ramdisk property: %s=%s\n' "$RAMDISK_PROP_KEY" "$RAMDISK_PROP_VALUE"; fi)
$(if [ "$WRAPPER_MODE" = "ramdisk-build-prop-comment" ]; then printf 'Ramdisk comment: %s\n' "$RAMDISK_PROP_COMMENT"; fi)
$(if [ "$WRAPPER_MODE" = "existing-rc-comment" ]; then printf 'Ramdisk rc path: %s\nRamdisk rc comment: %s\n' "$RAMDISK_RC_PATH" "$RAMDISK_RC_COMMENT"; fi)
$(if [ "$WRAPPER_MODE" = "existing-rc-setprop-with-build-prop" ]; then printf 'Ramdisk rc path: %s\nRamdisk rc setprop: %s=%s\nRamdisk property: %s=%s\n' "$RAMDISK_RC_PATH" "$RC_SET_PROP_KEY" "$RC_SET_PROP_VALUE" "$RAMDISK_PROP_KEY" "$RAMDISK_PROP_VALUE"; fi)
$(if [ "$WRAPPER_MODE" = "ramdisk-marker-file" ]; then printf 'Ramdisk file path: %s\nRamdisk file content: %s\n' "$RAMDISK_FILE_PATH" "$RAMDISK_FILE_CONTENT"; fi)

Suggested next steps:
  ./scripts/fastboot-flash-active-init-boot.sh $OUTPUT_IMAGE
  Use a footer-aware boot.img cmdline probe or stock boot.img to observe whether the wrapper ran.
  Restore the staged stock init_boot image afterward with:
    ./scripts/fastboot-flash-active-init-boot.sh $STOCK_INIT_BOOT_IMAGE
EOF
