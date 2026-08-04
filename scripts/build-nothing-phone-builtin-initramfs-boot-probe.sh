#!/bin/bash
# Expose OS - Nothing Phone (4a) Pro built-in initramfs boot probe builder
# @ref LLP 0114#m7-built-in-initramfs-probe - codifies the reversible Linux-side built-in initramfs lane after the first silver success
# @ref LLP 0114#m8-deterministic-initramfs-userspace-payload - M8 embeds a repo-defined payload with a label-independent manifest
# @ref LLP 0114#m9-self-contained-temporary-os-session - M9 uses the same payload without stock handoff
# @ref LLP 0114#m10-same-boot-usb-control-surface - M10 gates the risky USB gadget control path

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage:
  scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh

Builds a source-kernel boot.img with a native /expose-init embedded through
CONFIG_INITRAMFS_SOURCE. The output is intended for non-persistent fastboot boot.

Important optional environment:
  LABEL                    Artifact label. Defaults to bootimg-builtin-native-initramfs-001-silver.
  PROBE_TAG                Runtime marker tag. Defaults to builtin-native-initramfs-001.
  STOCK_BOOT_IMAGE         Stock boot.img container to repack.
  OUTPUT_DIR               Artifact directory.
  INITRAMFS_ROOT           Directory to assemble for CONFIG_INITRAMFS_SOURCE.
  AARCH64_CC               AArch64 cross compiler. Defaults to aarch64-linux-gnu-gcc.
  NATIVE_INIT_SOURCE       Source file for the native /expose-init.
  NATIVE_INIT_OBSERVE_PRIVATE_FS
                            Set to 1 to mount private proc/sysfs, log bounded observations, then unmount before handoff.
  NATIVE_INIT_STAGE0_DWELL  Set to 1 to run a bounded no-handoff stage0 dwell, then crash/reboot for stock return.
  NATIVE_INIT_STAGE0_DWELL_HANDOFF
                            Set to 1 to mount/inventory canonical early filesystems, dwell, unmount, then hand off.
  NATIVE_INIT_STAGE0_POLL_HANDOFF
                            Set to 1 to poll early block/USB/power surfaces, then unmount and hand off.
  NATIVE_INIT_STAGE0_POLL_NO_HANDOFF
                            Set to 1 to run the same poll/payload path, then reboot instead of handing off.
  NATIVE_INIT_STAGE0_NO_HANDOFF_PANIC_EXIT
                            Set to 1 to make the no-handoff path exit by sysrq panic instead of clean reboot.
  NATIVE_INIT_STAGE0_EXIT_BOOTLOADER
                            Set to 1 to reboot no-handoff runs to bootloader for fastboot restore.
  NATIVE_INIT_STAGE0_DURABLE_EVIDENCE
                            Set to 1 only after the M9 durable evidence channel is selected and documented.
  NATIVE_INIT_STAGE0_PMSG_EVIDENCE
                            Set to 1 to write sparse PID1/payload markers into Android pmsg for logcat -L retrieval.
  NATIVE_INIT_STAGE0_DATA_MARKER
                            Set to 1 to write a stage0 marker through the ramdisk and a retrying /data/local/tmp writer.
  STAGE0_DATA_MARKER_PATH   Android-visible marker path. Defaults to /data/local/tmp/expose-stage0-marker.txt.
  STAGE0_RAMDISK_MARKER_PATH
                            Ramdisk marker path copied by the optional Android init rc. Defaults to /debug_ramdisk/expose-stage0-marker.txt.
  STAGE0_DATA_MARKER_ATTEMPTS
                            Retry attempts for the /data/local/tmp marker writer. Defaults to 90.
  STAGE0_DATA_MARKER_INTERVAL_SECONDS
                            Retry interval for the /data/local/tmp marker writer. Defaults to 1.
  NATIVE_INIT_STAGE0_EXPLICIT_DEV
                            Set to 1 to use tmpfs /dev plus explicit device-node creation in stage0.
  NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES
                            Set to 1 to copy and load stock vendor-ramdisk modules before stage0 polling.
  NATIVE_INIT_STAGE0_INSPECT_BY_NAME
                            Set to 1 to read-only inspect selected /dev/block/by-name nodes during stage0 polling.
  NATIVE_INIT_STAGE0_STORAGE_PROBE
                            Set to 1 to parse slot-aware boot-chain targets and try a read-only metadata mount.
  NATIVE_INIT_STAGE0_CONTROL_PLANE
                            Set to 1 to run a bounded no-stock-init control loop after storage appears.
  NATIVE_INIT_STAGE0_USB_CONTROL
                            Set to 1 to inspect configfs/UDC and prepare a same-boot USB control surface.
  NATIVE_INIT_STAGE0_USB_CONTROL_BIND
                            Set to 1 to bind a CDC ACM gadget; only allowed with no-handoff mode.
  NATIVE_INIT_STAGE0_USB_GADGET_NCM
                            Set to 1 with USB_CONTROL_BIND to bind CDC NCM instead of the default CDC ACM gadget.
  NATIVE_INIT_STAGE0_USB_GADGET_HID
                            Set to 1 with USB_CONTROL_BIND to bind a vendor-defined HID gadget instead of the default CDC ACM gadget.
  NATIVE_INIT_STAGE0_USB_ROLE_FORCE
                            Set to 1 to retry/log Qualcomm USB role/mode activation before UDC polling.
  NATIVE_INIT_STAGE0_USB_DRIVER_DIAG
                            Set to 1 to log Qualcomm USB platform-driver/deferred-probe state.
  NATIVE_INIT_STAGE0_USB_DRIVER_BIND
                            Set to 1 to try one risky platform-driver bind poke during driver diagnostics.
  NATIVE_INIT_STAGE0_DISPLAY_DRIVER_DIAG
                            Set to 1 to log display/DRM platform-driver/deferred-probe state.
  NATIVE_INIT_STAGE0_DISPLAY_SUPPLIER_BIND_DIAG
                            Set to 1 to try one risky display supplier bind poke during display diagnostics.
  NATIVE_INIT_STAGE0_PRE_KEYBOARD_STATUS
                            Set to 1 to record display/fb/DRM/tty/USB-role status and return it over ACM/HID status before D4 keyboard-role work.
  STAGE0_USB_ROLE_FORCE_INTERVAL
                            Role-force retry interval in poll ticks. Defaults to 5.
  NATIVE_INIT_STAGE0_PAYLOAD
                            Set to 1 to embed /expose-tool and /expose-rc, then run them in the control loop.
  NATIVE_INIT_STAGE0_DRM_PRESENTER
                            Set to 1 to embed a prebuilt static AArch64 Rust presenter at /expose-drm-presenter.
  STAGE0_DRM_PRESENTER_BINARY
                            Required with NATIVE_INIT_STAGE0_DRM_PRESENTER=1. Path to the prebuilt presenter.
  STAGE0_CONTROL_SECONDS   Control-loop duration. Defaults to 8.
  STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS
                            Optional pre-payload USB-control settle window. Defaults to 0.
  STOCK_KMI_AUDIT_SPEC      Required when module loading is enabled. Multi-root
                            audit/allowlist input for tools/stock-kmi-check.
  STOCK_KMI_BUILD_MODE      qualification or creditable. Creditable rejects
                            pending necessity or evidence-sink proof.
                            Qualification requires the minimal poll-no-handoff
                            recovery profile and forbids payload/control paths.
                            Tier 3 also requires explicit /dev setup and pmsg
                            evidence so /dev/pmsg0 exists before insertion.
  STOCK_KMI_EMERGENCY_RECORD_PHYS_ADDR
  STOCK_KMI_EMERGENCY_RECORD_REGION_SIZE
                            Required with module loading. Explicit reviewed
                            lowercase 0x... range for the built-in independent
                            reserved-memory sink. No address is defaulted.
  EXPOSE_D6_ROOTFS_BUNDLE_DIR
                            Optional host-side D6 rootfs bundle to embed at
                            /expose-d6-rootfs. Accepts a bundle root containing
                            payload/d6 or a direct d6 directory.
  EXPOSE_D6_ROOTFS_SOURCE_DIR
                            Optional direct source directory for /expose-d6-rootfs.
                            Mutually exclusive with EXPOSE_D6_ROOTFS_BUNDLE_DIR.
  STAGE0_DWELL_SECONDS      Dwell/poll duration. Defaults to 20 for no-handoff stage0, 3 for handoff stage0, and 10 for poll handoff.
  KERNEL_BASE_DIR          Android common kernel checkout.
  KERNEL_CONFIG            Seed kernel .config.
  ABI_SYMLIST              abi_symbollist.raw copied beside .config.
  CLANG_DIR                Android clang prebuilt root for kernel build.
  SYSTEM_TRUSTED_KEYS      Optional stock module-signing PEM.
  DISABLE_MODULE_SIG_PROTECT Defaults to 0. Tier 3 module loading forbids 1.
  BOOT_CMDLINE_APPEND      Defaults to rdinit/init selection for /expose-init.

The script only builds an image. Run scripts/run-nothing-phone-boot-probe.sh
with BOOT_IMAGE pointing at OUTPUT_DIR/boot.img to execute it.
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

if [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ]; then
    usage
    exit 0
fi

if [ "$#" -ne 0 ]; then
    usage
    exit 1
fi

require_command file
require_command chmod
require_command cp
require_command find
require_command install
require_command ln
require_command mkdir
require_command realpath
require_command rm
require_command sha256sum
require_command stat
require_command python3

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
EXPOSE_REPO_COMMIT="$(git -C "$REPO_ROOT" rev-parse --verify HEAD 2>/dev/null || true)"
if [ -n "$EXPOSE_REPO_COMMIT" ] &&
        [ -z "$(git -C "$REPO_ROOT" status --porcelain --untracked-files=normal 2>/dev/null)" ]; then
    EXPOSE_REPO_DIRTY="no"
else
    EXPOSE_REPO_DIRTY="yes"
fi
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
LABEL="${LABEL:-bootimg-builtin-native-initramfs-001-silver}"
PROBE_TAG="${PROBE_TAG:-builtin-native-initramfs-001}"
STOCK_BOOT_IMAGE="${STOCK_BOOT_IMAGE:-$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/image-boot/boot.img}"
OUTPUT_DIR="${OUTPUT_DIR:-$EXPOSE_BUILD_ROOT/probes/nothing-4a-pro/$LABEL}"
INITRAMFS_ROOT="${INITRAMFS_ROOT:-$EXPOSE_BUILD_ROOT/initramfs/nothing-$LABEL/root}"
AARCH64_CC="${AARCH64_CC:-aarch64-linux-gnu-gcc}"
NATIVE_INIT_SOURCE="${NATIVE_INIT_SOURCE:-$REPO_ROOT/src/phase0/nothing-builtin-init/expose-init.c}"
PROJECT_NATIVE_INIT_SOURCE="$REPO_ROOT/src/phase0/nothing-builtin-init/expose-init.c"
NATIVE_INIT_OBSERVE_PRIVATE_FS="${NATIVE_INIT_OBSERVE_PRIVATE_FS:-0}"
NATIVE_INIT_STAGE0_DWELL="${NATIVE_INIT_STAGE0_DWELL:-0}"
NATIVE_INIT_STAGE0_DWELL_HANDOFF="${NATIVE_INIT_STAGE0_DWELL_HANDOFF:-0}"
NATIVE_INIT_STAGE0_POLL_HANDOFF="${NATIVE_INIT_STAGE0_POLL_HANDOFF:-0}"
NATIVE_INIT_STAGE0_POLL_NO_HANDOFF="${NATIVE_INIT_STAGE0_POLL_NO_HANDOFF:-0}"
NATIVE_INIT_STAGE0_NO_HANDOFF_PANIC_EXIT="${NATIVE_INIT_STAGE0_NO_HANDOFF_PANIC_EXIT:-0}"
NATIVE_INIT_STAGE0_EXIT_BOOTLOADER="${NATIVE_INIT_STAGE0_EXIT_BOOTLOADER:-0}"
NATIVE_INIT_STAGE0_DURABLE_EVIDENCE="${NATIVE_INIT_STAGE0_DURABLE_EVIDENCE:-0}"
NATIVE_INIT_STAGE0_PMSG_EVIDENCE="${NATIVE_INIT_STAGE0_PMSG_EVIDENCE:-0}"
NATIVE_INIT_STAGE0_DATA_MARKER="${NATIVE_INIT_STAGE0_DATA_MARKER:-0}"
STAGE0_DATA_MARKER_PATH="${STAGE0_DATA_MARKER_PATH:-/data/local/tmp/expose-stage0-marker.txt}"
STAGE0_RAMDISK_MARKER_PATH="${STAGE0_RAMDISK_MARKER_PATH:-/debug_ramdisk/expose-stage0-marker.txt}"
STAGE0_DATA_MARKER_ATTEMPTS="${STAGE0_DATA_MARKER_ATTEMPTS:-90}"
STAGE0_DATA_MARKER_INTERVAL_SECONDS="${STAGE0_DATA_MARKER_INTERVAL_SECONDS:-1}"
NATIVE_INIT_STAGE0_EXPLICIT_DEV="${NATIVE_INIT_STAGE0_EXPLICIT_DEV:-0}"
NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES="${NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES:-0}"
NATIVE_INIT_STAGE0_INSPECT_BY_NAME="${NATIVE_INIT_STAGE0_INSPECT_BY_NAME:-0}"
NATIVE_INIT_STAGE0_STORAGE_PROBE="${NATIVE_INIT_STAGE0_STORAGE_PROBE:-0}"
NATIVE_INIT_STAGE0_CONTROL_PLANE="${NATIVE_INIT_STAGE0_CONTROL_PLANE:-0}"
NATIVE_INIT_STAGE0_USB_CONTROL="${NATIVE_INIT_STAGE0_USB_CONTROL:-0}"
NATIVE_INIT_STAGE0_USB_CONTROL_BIND="${NATIVE_INIT_STAGE0_USB_CONTROL_BIND:-0}"
NATIVE_INIT_STAGE0_USB_GADGET_NCM="${NATIVE_INIT_STAGE0_USB_GADGET_NCM:-0}"
NATIVE_INIT_STAGE0_USB_GADGET_HID="${NATIVE_INIT_STAGE0_USB_GADGET_HID:-0}"
NATIVE_INIT_STAGE0_USB_ROLE_FORCE="${NATIVE_INIT_STAGE0_USB_ROLE_FORCE:-0}"
NATIVE_INIT_STAGE0_USB_DRIVER_DIAG="${NATIVE_INIT_STAGE0_USB_DRIVER_DIAG:-0}"
NATIVE_INIT_STAGE0_USB_DRIVER_BIND="${NATIVE_INIT_STAGE0_USB_DRIVER_BIND:-0}"
NATIVE_INIT_STAGE0_DISPLAY_DRIVER_DIAG="${NATIVE_INIT_STAGE0_DISPLAY_DRIVER_DIAG:-0}"
NATIVE_INIT_STAGE0_DISPLAY_SUPPLIER_BIND_DIAG="${NATIVE_INIT_STAGE0_DISPLAY_SUPPLIER_BIND_DIAG:-0}"
NATIVE_INIT_STAGE0_PRE_KEYBOARD_STATUS="${NATIVE_INIT_STAGE0_PRE_KEYBOARD_STATUS:-0}"
STAGE0_USB_ROLE_FORCE_INTERVAL="${STAGE0_USB_ROLE_FORCE_INTERVAL:-5}"
NATIVE_INIT_STAGE0_PAYLOAD="${NATIVE_INIT_STAGE0_PAYLOAD:-0}"
NATIVE_INIT_STAGE0_DRM_PRESENTER="${NATIVE_INIT_STAGE0_DRM_PRESENTER:-0}"
STAGE0_DRM_PRESENTER_BINARY="${STAGE0_DRM_PRESENTER_BINARY:-}"
STAGE0_CONTROL_SECONDS="${STAGE0_CONTROL_SECONDS:-8}"
STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS="${STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS:-0}"
STAGE0_PAYLOAD_SOURCE_DIR="$REPO_ROOT/src/phase0/nothing-builtin-init/payload"
STAGE0_PAYLOAD_TOOL_SOURCE="$STAGE0_PAYLOAD_SOURCE_DIR/expose-tool.c"
STAGE0_PAYLOAD_RC="${STAGE0_PAYLOAD_RC:-$STAGE0_PAYLOAD_SOURCE_DIR/expose-rc}"
STOCK_KMI_AUDIT_SPEC="${STOCK_KMI_AUDIT_SPEC:-}"
STOCK_KMI_BUILD_MODE="${STOCK_KMI_BUILD_MODE:-qualification}"
if [ -z "${STAGE0_DWELL_SECONDS+x}" ]; then
    if [ "$NATIVE_INIT_STAGE0_POLL_HANDOFF" = "1" ] || [ "$NATIVE_INIT_STAGE0_POLL_NO_HANDOFF" = "1" ]; then
        STAGE0_DWELL_SECONDS=10
    elif [ "$NATIVE_INIT_STAGE0_DWELL_HANDOFF" = "1" ]; then
        STAGE0_DWELL_SECONDS=3
    else
        STAGE0_DWELL_SECONDS=20
    fi
fi
if [ "$NATIVE_INIT_STAGE0_CONTROL_PLANE" = "1" ] && [ "$NATIVE_INIT_STAGE0_STORAGE_PROBE" != "1" ]; then
    echo "ERROR: NATIVE_INIT_STAGE0_CONTROL_PLANE requires NATIVE_INIT_STAGE0_STORAGE_PROBE=1" >&2
    exit 1
fi
if [ "$NATIVE_INIT_STAGE0_PAYLOAD" = "1" ] && [ "$NATIVE_INIT_STAGE0_CONTROL_PLANE" != "1" ]; then
    echo "ERROR: NATIVE_INIT_STAGE0_PAYLOAD requires NATIVE_INIT_STAGE0_CONTROL_PLANE=1" >&2
    exit 1
fi
if [ "$NATIVE_INIT_STAGE0_DRM_PRESENTER" = "1" ] && [ "$NATIVE_INIT_STAGE0_PAYLOAD" != "1" ]; then
    echo "ERROR: NATIVE_INIT_STAGE0_DRM_PRESENTER requires NATIVE_INIT_STAGE0_PAYLOAD=1" >&2
    exit 1
fi
if [ "$NATIVE_INIT_STAGE0_DRM_PRESENTER" = "1" ] && [ -z "$STAGE0_DRM_PRESENTER_BINARY" ]; then
    echo "ERROR: NATIVE_INIT_STAGE0_DRM_PRESENTER requires STAGE0_DRM_PRESENTER_BINARY" >&2
    exit 1
fi
if [ "$NATIVE_INIT_STAGE0_POLL_NO_HANDOFF" = "1" ] &&
        [ "$NATIVE_INIT_STAGE0_PAYLOAD" != "1" ] &&
        ! { [ "$NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES" = "1" ] &&
            [ "$STOCK_KMI_BUILD_MODE" = "qualification" ]; }; then
    echo "ERROR: NATIVE_INIT_STAGE0_POLL_NO_HANDOFF requires a payload except in the stock-KMI qualification profile" >&2
    exit 1
fi
if [ "$NATIVE_INIT_STAGE0_POLL_NO_HANDOFF" = "1" ] && [ "$NATIVE_INIT_STAGE0_DURABLE_EVIDENCE" != "1" ]; then
    echo "ERROR: NATIVE_INIT_STAGE0_POLL_NO_HANDOFF requires NATIVE_INIT_STAGE0_DURABLE_EVIDENCE=1" >&2
    exit 1
fi
if [ "$NATIVE_INIT_STAGE0_NO_HANDOFF_PANIC_EXIT" = "1" ] && [ "$NATIVE_INIT_STAGE0_POLL_NO_HANDOFF" != "1" ]; then
    echo "ERROR: NATIVE_INIT_STAGE0_NO_HANDOFF_PANIC_EXIT requires NATIVE_INIT_STAGE0_POLL_NO_HANDOFF=1" >&2
    exit 1
fi
if [ "$NATIVE_INIT_STAGE0_EXIT_BOOTLOADER" = "1" ] && [ "$NATIVE_INIT_STAGE0_DWELL" != "1" ] && [ "$NATIVE_INIT_STAGE0_POLL_NO_HANDOFF" != "1" ]; then
    echo "ERROR: NATIVE_INIT_STAGE0_EXIT_BOOTLOADER requires NATIVE_INIT_STAGE0_DWELL=1 or NATIVE_INIT_STAGE0_POLL_NO_HANDOFF=1" >&2
    exit 1
fi
if [ "$NATIVE_INIT_STAGE0_USB_CONTROL" = "1" ] && [ "$NATIVE_INIT_STAGE0_POLL_HANDOFF" != "1" ] && [ "$NATIVE_INIT_STAGE0_POLL_NO_HANDOFF" != "1" ]; then
    echo "ERROR: NATIVE_INIT_STAGE0_USB_CONTROL requires NATIVE_INIT_STAGE0_POLL_HANDOFF=1 or NATIVE_INIT_STAGE0_POLL_NO_HANDOFF=1" >&2
    exit 1
fi
if [ "$NATIVE_INIT_STAGE0_USB_CONTROL" = "1" ] && [ "$NATIVE_INIT_STAGE0_EXPLICIT_DEV" != "1" ]; then
    echo "ERROR: NATIVE_INIT_STAGE0_USB_CONTROL requires NATIVE_INIT_STAGE0_EXPLICIT_DEV=1" >&2
    exit 1
fi
if [ "$NATIVE_INIT_STAGE0_USB_CONTROL_BIND" = "1" ] && [ "$NATIVE_INIT_STAGE0_USB_CONTROL" != "1" ]; then
    echo "ERROR: NATIVE_INIT_STAGE0_USB_CONTROL_BIND requires NATIVE_INIT_STAGE0_USB_CONTROL=1" >&2
    exit 1
fi
if [ "$NATIVE_INIT_STAGE0_USB_CONTROL_BIND" = "1" ] && [ "$NATIVE_INIT_STAGE0_POLL_NO_HANDOFF" != "1" ]; then
    echo "ERROR: NATIVE_INIT_STAGE0_USB_CONTROL_BIND is only allowed with NATIVE_INIT_STAGE0_POLL_NO_HANDOFF=1" >&2
    exit 1
fi
if [ "$NATIVE_INIT_STAGE0_USB_GADGET_NCM" = "1" ] && [ "$NATIVE_INIT_STAGE0_USB_CONTROL_BIND" != "1" ]; then
    echo "ERROR: NATIVE_INIT_STAGE0_USB_GADGET_NCM requires NATIVE_INIT_STAGE0_USB_CONTROL_BIND=1" >&2
    exit 1
fi
if [ "$NATIVE_INIT_STAGE0_USB_GADGET_HID" = "1" ] && [ "$NATIVE_INIT_STAGE0_USB_CONTROL_BIND" != "1" ]; then
    echo "ERROR: NATIVE_INIT_STAGE0_USB_GADGET_HID requires NATIVE_INIT_STAGE0_USB_CONTROL_BIND=1" >&2
    exit 1
fi
if [ "$NATIVE_INIT_STAGE0_USB_GADGET_NCM" = "1" ] && [ "$NATIVE_INIT_STAGE0_USB_GADGET_HID" = "1" ]; then
    echo "ERROR: only one USB gadget function override may be enabled" >&2
    exit 1
fi
if [ "$NATIVE_INIT_STAGE0_USB_ROLE_FORCE" = "1" ] && [ "$NATIVE_INIT_STAGE0_USB_CONTROL" != "1" ]; then
    echo "ERROR: NATIVE_INIT_STAGE0_USB_ROLE_FORCE requires NATIVE_INIT_STAGE0_USB_CONTROL=1" >&2
    exit 1
fi
if [ "$NATIVE_INIT_STAGE0_USB_DRIVER_DIAG" = "1" ] && [ "$NATIVE_INIT_STAGE0_USB_ROLE_FORCE" != "1" ]; then
    echo "ERROR: NATIVE_INIT_STAGE0_USB_DRIVER_DIAG requires NATIVE_INIT_STAGE0_USB_ROLE_FORCE=1" >&2
    exit 1
fi
if [ "$NATIVE_INIT_STAGE0_USB_DRIVER_BIND" = "1" ] && [ "$NATIVE_INIT_STAGE0_USB_DRIVER_DIAG" != "1" ]; then
    echo "ERROR: NATIVE_INIT_STAGE0_USB_DRIVER_BIND requires NATIVE_INIT_STAGE0_USB_DRIVER_DIAG=1" >&2
    exit 1
fi
if [ "$NATIVE_INIT_STAGE0_DISPLAY_DRIVER_DIAG" = "1" ] && [ "$NATIVE_INIT_STAGE0_POLL_NO_HANDOFF" != "1" ] && [ "$NATIVE_INIT_STAGE0_POLL_HANDOFF" != "1" ]; then
    echo "ERROR: NATIVE_INIT_STAGE0_DISPLAY_DRIVER_DIAG requires NATIVE_INIT_STAGE0_POLL_NO_HANDOFF=1 or NATIVE_INIT_STAGE0_POLL_HANDOFF=1" >&2
    exit 1
fi
if [ "$NATIVE_INIT_STAGE0_DISPLAY_SUPPLIER_BIND_DIAG" = "1" ] && [ "$NATIVE_INIT_STAGE0_DISPLAY_DRIVER_DIAG" != "1" ]; then
    echo "ERROR: NATIVE_INIT_STAGE0_DISPLAY_SUPPLIER_BIND_DIAG requires NATIVE_INIT_STAGE0_DISPLAY_DRIVER_DIAG=1" >&2
    exit 1
fi
if [ "$NATIVE_INIT_STAGE0_PRE_KEYBOARD_STATUS" = "1" ] && [ "$NATIVE_INIT_STAGE0_POLL_NO_HANDOFF" != "1" ] && [ "$NATIVE_INIT_STAGE0_POLL_HANDOFF" != "1" ]; then
    echo "ERROR: NATIVE_INIT_STAGE0_PRE_KEYBOARD_STATUS requires NATIVE_INIT_STAGE0_POLL_NO_HANDOFF=1 or NATIVE_INIT_STAGE0_POLL_HANDOFF=1" >&2
    exit 1
fi
if [ "$NATIVE_INIT_STAGE0_PRE_KEYBOARD_STATUS" = "1" ] && [ "$NATIVE_INIT_STAGE0_USB_CONTROL_BIND" != "1" ] && [ "$NATIVE_INIT_STAGE0_PMSG_EVIDENCE" != "1" ] && [ "$NATIVE_INIT_STAGE0_DATA_MARKER" != "1" ]; then
    echo "ERROR: NATIVE_INIT_STAGE0_PRE_KEYBOARD_STATUS requires NATIVE_INIT_STAGE0_USB_CONTROL_BIND=1, NATIVE_INIT_STAGE0_PMSG_EVIDENCE=1, or NATIVE_INIT_STAGE0_DATA_MARKER=1" >&2
    exit 1
fi
if [ "$NATIVE_INIT_STAGE0_PRE_KEYBOARD_STATUS" = "1" ] && [ "$NATIVE_INIT_STAGE0_USB_GADGET_NCM" = "1" ]; then
    echo "ERROR: NATIVE_INIT_STAGE0_PRE_KEYBOARD_STATUS expects ACM or HID status, not NCM" >&2
    exit 1
fi
if [ "$NATIVE_INIT_STAGE0_USB_ROLE_FORCE" = "1" ]; then
    case "$STAGE0_USB_ROLE_FORCE_INTERVAL" in
        ''|*[!0-9]*)
            echo "ERROR: STAGE0_USB_ROLE_FORCE_INTERVAL must be a positive integer" >&2
            exit 1
            ;;
    esac
    if [ "$STAGE0_USB_ROLE_FORCE_INTERVAL" -lt 1 ]; then
        echo "ERROR: STAGE0_USB_ROLE_FORCE_INTERVAL must be positive" >&2
        exit 1
    fi
fi
if [ "$NATIVE_INIT_STAGE0_DATA_MARKER" = "1" ]; then
    case "$STAGE0_DATA_MARKER_PATH" in
        /data/local/tmp/*) ;;
        *)
            echo "ERROR: STAGE0_DATA_MARKER_PATH must live under /data/local/tmp for postboot adb collection." >&2
            exit 1
            ;;
    esac
    case "$STAGE0_RAMDISK_MARKER_PATH" in
        /debug_ramdisk/*) ;;
        *)
            echo "ERROR: STAGE0_RAMDISK_MARKER_PATH must live under /debug_ramdisk." >&2
            exit 1
            ;;
    esac
    case "$STAGE0_DATA_MARKER_ATTEMPTS" in
        ''|*[!0-9]*)
            echo "ERROR: STAGE0_DATA_MARKER_ATTEMPTS must be a positive integer" >&2
            exit 1
            ;;
    esac
    if [ "$STAGE0_DATA_MARKER_ATTEMPTS" -lt 1 ]; then
        echo "ERROR: STAGE0_DATA_MARKER_ATTEMPTS must be positive" >&2
        exit 1
    fi
    case "$STAGE0_DATA_MARKER_INTERVAL_SECONDS" in
        ''|*[!0-9]*)
            echo "ERROR: STAGE0_DATA_MARKER_INTERVAL_SECONDS must be a positive integer" >&2
            exit 1
            ;;
    esac
    if [ "$STAGE0_DATA_MARKER_INTERVAL_SECONDS" -lt 1 ]; then
        echo "ERROR: STAGE0_DATA_MARKER_INTERVAL_SECONDS must be positive" >&2
        exit 1
    fi
fi

KERNEL_BASE_DIR="${KERNEL_BASE_DIR:-$EXPOSE_BUILD_ROOT/kernel/android-common-6.6-2025-07_r10}"
EXPOSE_D6_ROOTFS_BUNDLE_DIR="${EXPOSE_D6_ROOTFS_BUNDLE_DIR:-}"
EXPOSE_D6_ROOTFS_SOURCE_DIR="${EXPOSE_D6_ROOTFS_SOURCE_DIR:-}"
KERNEL_COMMIT="${KERNEL_COMMIT:-3637f4904cf55eb3e7eccb9d747d754a4e199740}"
KERNEL_CONFIG="${KERNEL_CONFIG:-$EXPOSE_BUILD_ROOT/kernel/out/android-common-6.6-2025-07_r10-bootimg-buildhost-marker-001/.config}"
ABI_SYMLIST="${ABI_SYMLIST:-$EXPOSE_BUILD_ROOT/kernel/out/android-common-6.6-2025-07_r10-bootimg-buildhost-marker-001/abi_symbollist.raw}"
CLANG_DIR="${CLANG_DIR:-$EXPOSE_BUILD_ROOT/prebuilts/clang/host/linux-x86/clang-prebuilts-11368308/clang-r510928}"
SYSTEM_TRUSTED_KEYS="${SYSTEM_TRUSTED_KEYS:-$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/module-signing-certs/from-stock-kernel/cert-00-020a9b00.pem}"
DISABLE_MODULE_SIG_PROTECT="${DISABLE_MODULE_SIG_PROTECT:-0}"
KBUILD_BUILD_USER="${KBUILD_BUILD_USER:-kleaf}"
KBUILD_BUILD_HOST="${KBUILD_BUILD_HOST:-expose-builtin-native}"
KBUILD_BUILD_TIMESTAMP="${KBUILD_BUILD_TIMESTAMP:-Sat Aug 16 00:04:49 UTC 2025}"
BOOT_CMDLINE_APPEND="${BOOT_CMDLINE_APPEND:-rdinit=/expose-init init=/expose-init expose.probe=$PROBE_TAG panic=30}"
STOCK_KMI_EMERGENCY_RECORD_PHYS_ADDR="${STOCK_KMI_EMERGENCY_RECORD_PHYS_ADDR:-}"
STOCK_KMI_EMERGENCY_RECORD_REGION_SIZE="${STOCK_KMI_EMERGENCY_RECORD_REGION_SIZE:-}"

require_command "$AARCH64_CC"
stage0_mode_count=0
for stage0_mode in "$NATIVE_INIT_STAGE0_DWELL" "$NATIVE_INIT_STAGE0_DWELL_HANDOFF" "$NATIVE_INIT_STAGE0_POLL_HANDOFF" "$NATIVE_INIT_STAGE0_POLL_NO_HANDOFF"; do
    if [ "$stage0_mode" = "1" ]; then
        stage0_mode_count=$((stage0_mode_count + 1))
    fi
done
if [ "$stage0_mode_count" -gt 1 ]; then
    echo "ERROR: NATIVE_INIT_STAGE0_DWELL, NATIVE_INIT_STAGE0_DWELL_HANDOFF, NATIVE_INIT_STAGE0_POLL_HANDOFF, and NATIVE_INIT_STAGE0_POLL_NO_HANDOFF are mutually exclusive" >&2
    exit 1
fi
require_file "$NATIVE_INIT_SOURCE"
if [ "$NATIVE_INIT_STAGE0_PAYLOAD" = "1" ]; then
    require_file "$STAGE0_PAYLOAD_TOOL_SOURCE"
    require_file "$STAGE0_PAYLOAD_RC"
fi
if [ "$NATIVE_INIT_STAGE0_DRM_PRESENTER" = "1" ]; then
    require_file "$STAGE0_DRM_PRESENTER_BINARY"
fi
require_file "$STOCK_BOOT_IMAGE"
require_dir "$KERNEL_BASE_DIR"
require_file "$KERNEL_CONFIG"
if [ -n "${ABI_SYMLIST:-}" ]; then
    require_file "$ABI_SYMLIST"
fi
if [ -n "${CLANG_DIR:-}" ]; then
    require_dir "$CLANG_DIR"
fi
if [ -n "${SYSTEM_TRUSTED_KEYS:-}" ]; then
    require_file "$SYSTEM_TRUSTED_KEYS"
fi
if [ "$NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES" = "1" ]; then
    # @ref LLP 0137#stock-kmi-kernel-module-contract — a plain modules.load or
    # warning-shrunk dependency closure is never authority for Tier 3.
    project_native_init_realpath="$(realpath "$PROJECT_NATIVE_INIT_SOURCE")"
    selected_native_init_realpath="$(realpath "$NATIVE_INIT_SOURCE")"
    if [ "$selected_native_init_realpath" != "$project_native_init_realpath" ]; then
        echo "ERROR: Tier 3 module loading requires the repository's canonical expose-init.c" >&2
        exit 1
    fi
    NATIVE_INIT_SOURCE="$project_native_init_realpath"
    if ! printf '%s\n' "$EXPOSE_REPO_COMMIT" |
            grep -Eq '^[0-9a-f]{40,64}$'; then
        echo "ERROR: Tier 3 module loading requires an exact Expose repository commit" >&2
        exit 1
    fi
    if [ -z "$STOCK_KMI_AUDIT_SPEC" ]; then
        echo "ERROR: module loading requires STOCK_KMI_AUDIT_SPEC; legacy modules.load packaging is non-creditable" >&2
        exit 1
    fi
    require_file "$STOCK_KMI_AUDIT_SPEC"
    case "$STOCK_KMI_BUILD_MODE" in
        qualification|creditable) ;;
        *)
            echo "ERROR: STOCK_KMI_BUILD_MODE must be qualification or creditable" >&2
            exit 1
            ;;
    esac
    if [ "$STOCK_KMI_BUILD_MODE" = "creditable" ] &&
            [ "$EXPOSE_REPO_DIRTY" != "no" ]; then
        echo "ERROR: a creditable Tier 3 build requires a clean Expose repository" >&2
        exit 1
    fi
    if [ "$DISABLE_MODULE_SIG_PROTECT" != "0" ]; then
        echo "ERROR: Tier 3 module loading requires DISABLE_MODULE_SIG_PROTECT=0" >&2
        exit 1
    fi
    stock_kmi_execution_mode_count=0
    for stock_kmi_execution_mode in \
        "$NATIVE_INIT_STAGE0_DWELL_HANDOFF" \
        "$NATIVE_INIT_STAGE0_POLL_HANDOFF" \
        "$NATIVE_INIT_STAGE0_POLL_NO_HANDOFF"; do
        if [ "$stock_kmi_execution_mode" = "1" ]; then
            stock_kmi_execution_mode_count=$((stock_kmi_execution_mode_count + 1))
        fi
    done
    if [ "$stock_kmi_execution_mode_count" -ne 1 ] ||
            [ "$NATIVE_INIT_STAGE0_DWELL" = "1" ]; then
        echo "ERROR: module loading requires exactly one loader-invoking mode: dwell-handoff, poll-handoff, or poll-no-handoff" >&2
        exit 1
    fi
    if [ "$NATIVE_INIT_STAGE0_EXPLICIT_DEV" != "1" ] ||
            [ "$NATIVE_INIT_STAGE0_PMSG_EVIDENCE" != "1" ]; then
        echo "ERROR: Tier 3 module loading requires explicit /dev and pmsg node setup" >&2
        exit 1
    fi
    if [ "$STOCK_KMI_BUILD_MODE" = "qualification" ]; then
        # @ref LLP 0137#stock-kmi-kernel-module-contract — qualification is a
        # dedicated no-handoff loader/recovery image. It cannot continue from
        # credited modules into a payload, storage, driver poke, or handoff.
        if [ "$NATIVE_INIT_STAGE0_POLL_NO_HANDOFF" != "1" ] ||
                [ "$NATIVE_INIT_STAGE0_EXIT_BOOTLOADER" != "1" ]; then
            echo "ERROR: stock-KMI qualification requires poll-no-handoff with a bootloader exit" >&2
            exit 1
        fi
        for stock_kmi_forbidden_flag in \
            NATIVE_INIT_OBSERVE_PRIVATE_FS \
            NATIVE_INIT_STAGE0_DWELL \
            NATIVE_INIT_STAGE0_DWELL_HANDOFF \
            NATIVE_INIT_STAGE0_POLL_HANDOFF \
            NATIVE_INIT_STAGE0_DATA_MARKER \
            NATIVE_INIT_STAGE0_STORAGE_PROBE \
            NATIVE_INIT_STAGE0_CONTROL_PLANE \
            NATIVE_INIT_STAGE0_USB_CONTROL \
            NATIVE_INIT_STAGE0_USB_CONTROL_BIND \
            NATIVE_INIT_STAGE0_USB_GADGET_NCM \
            NATIVE_INIT_STAGE0_USB_GADGET_HID \
            NATIVE_INIT_STAGE0_USB_ROLE_FORCE \
            NATIVE_INIT_STAGE0_USB_DRIVER_DIAG \
            NATIVE_INIT_STAGE0_USB_DRIVER_BIND \
            NATIVE_INIT_STAGE0_DISPLAY_DRIVER_DIAG \
            NATIVE_INIT_STAGE0_DISPLAY_SUPPLIER_BIND_DIAG \
            NATIVE_INIT_STAGE0_PRE_KEYBOARD_STATUS \
            NATIVE_INIT_STAGE0_PAYLOAD; do
            if [ "${!stock_kmi_forbidden_flag}" != "0" ]; then
                echo "ERROR: stock-KMI qualification forbids $stock_kmi_forbidden_flag" >&2
                exit 1
            fi
        done
        if [ "${NATIVE_INIT_STAGE0_BOOT_PROP_MARKER:-0}" != "0" ] ||
                [ "${NATIVE_INIT_BOOT_PROP_MARKER:-0}" != "0" ] ||
                [ -n "$EXPOSE_D6_ROOTFS_BUNDLE_DIR" ] ||
                [ -n "$EXPOSE_D6_ROOTFS_SOURCE_DIR" ]; then
            echo "ERROR: stock-KMI qualification forbids boot-property and D6/rootfs write paths" >&2
            exit 1
        fi
    fi
fi
if [ -n "$EXPOSE_D6_ROOTFS_BUNDLE_DIR" ] && [ -n "$EXPOSE_D6_ROOTFS_SOURCE_DIR" ]; then
    echo "ERROR: Set only one of EXPOSE_D6_ROOTFS_BUNDLE_DIR or EXPOSE_D6_ROOTFS_SOURCE_DIR." >&2
    exit 1
fi

EXPOSE_BUILD_ROOT="$(realpath "$EXPOSE_BUILD_ROOT")"
OUTPUT_DIR="$(realpath -m "$OUTPUT_DIR")"
INITRAMFS_ROOT="$(realpath -m "$INITRAMFS_ROOT")"
if [ "$NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES" = "1" ]; then
    STOCK_KMI_AUDIT_SPEC="$(realpath "$STOCK_KMI_AUDIT_SPEC")"
fi
if [ -n "$EXPOSE_D6_ROOTFS_BUNDLE_DIR" ]; then
    require_dir "$EXPOSE_D6_ROOTFS_BUNDLE_DIR"
    EXPOSE_D6_ROOTFS_BUNDLE_DIR="$(cd "$EXPOSE_D6_ROOTFS_BUNDLE_DIR" && pwd)"
    if [ -d "$EXPOSE_D6_ROOTFS_BUNDLE_DIR/payload/d6" ]; then
        EXPOSE_D6_ROOTFS_SOURCE_DIR="$EXPOSE_D6_ROOTFS_BUNDLE_DIR/payload/d6"
    elif [ -d "$EXPOSE_D6_ROOTFS_BUNDLE_DIR/d6" ]; then
        EXPOSE_D6_ROOTFS_SOURCE_DIR="$EXPOSE_D6_ROOTFS_BUNDLE_DIR/d6"
    else
        echo "ERROR: EXPOSE_D6_ROOTFS_BUNDLE_DIR must contain payload/d6 or d6: $EXPOSE_D6_ROOTFS_BUNDLE_DIR" >&2
        exit 1
    fi
elif [ -n "$EXPOSE_D6_ROOTFS_SOURCE_DIR" ]; then
    require_dir "$EXPOSE_D6_ROOTFS_SOURCE_DIR"
    EXPOSE_D6_ROOTFS_SOURCE_DIR="$(cd "$EXPOSE_D6_ROOTFS_SOURCE_DIR" && pwd)"
fi
NATIVE_INIT_BUILD_DIR="$OUTPUT_DIR/native-init"
NATIVE_INIT_BINARY="$NATIVE_INIT_BUILD_DIR/expose-init"
STAGE0_PAYLOAD_BUILD_DIR="$OUTPUT_DIR/payload"
STAGE0_PAYLOAD_TOOL_BINARY="$STAGE0_PAYLOAD_BUILD_DIR/expose-tool"
STAGE0_PAYLOAD_RC_BUILD="$STAGE0_PAYLOAD_BUILD_DIR/expose-rc"
STAGE0_PAYLOAD_MANIFEST="$OUTPUT_DIR/stage0-payload.manifest"
STAGE0_DRM_PRESENTER_BUILD_BINARY="$STAGE0_PAYLOAD_BUILD_DIR/expose-drm-presenter"

case "$INITRAMFS_ROOT" in
    "$EXPOSE_BUILD_ROOT"/initramfs/*/root)
        ;;
    *)
        echo "ERROR: Refusing to recreate INITRAMFS_ROOT outside $EXPOSE_BUILD_ROOT/initramfs/*/root: $INITRAMFS_ROOT" >&2
        exit 1
        ;;
esac

mkdir -p "$OUTPUT_DIR" "$NATIVE_INIT_BUILD_DIR" "$STAGE0_PAYLOAD_BUILD_DIR"

STOCK_KMI_BUILD_DIR="$OUTPUT_DIR/stock-kmi"
STOCK_KMI_RUNTIME_MANIFEST="$STOCK_KMI_BUILD_DIR/runtime.manifest"
STOCK_KMI_COPY_PLAN="$STOCK_KMI_BUILD_DIR/copy-plan.tsv"
STOCK_KMI_BUILD_ENV="$STOCK_KMI_BUILD_DIR/build.env"
STOCK_KMI_AUDIT_REPORT="$STOCK_KMI_BUILD_DIR/audit-report.json"
STOCK_KMI_MANIFEST_SHA256=""
STOCK_KMI_COPY_PLAN_SHA256=""
STOCK_KMI_EXPECTED_KERNEL_CONFIG_SHA256=""
STOCK_KMI_EXPECTED_KMI_SHA256=""
STOCK_KMI_EXPECTED_ABI_SHA256=""
STOCK_KMI_EXPECTED_COMPILER_SHA256=""
STOCK_KMI_COMPILER=""
STOCK_KMI_STOCK_BUILD=""
STOCK_KMI_KERNEL_SOURCE_SHA256=""
STOCK_KMI_BOOT_CHAIN_SHA256=""
STOCK_KMI_STOCK_BOOT_IMAGE_SHA256=""
STOCK_KMI_MODULE_SIGNING_CERT_SHA256=""
STOCK_KMI_EMERGENCY_SINK0_KIND=""
STOCK_KMI_EMERGENCY_SINK0_PATH=""
STOCK_KMI_EMERGENCY_SINK1_KIND=""
STOCK_KMI_EMERGENCY_SINK1_PATH=""
STOCK_KMI_EMERGENCY_SINK1_MAJOR=""
STOCK_KMI_EMERGENCY_SINK1_MINOR=""
STOCK_KMI_EMERGENCY_SINK1_SYSFS_IDENTITY_SHA256=""
STOCK_KMI_EMERGENCY_SINK1_PROVISIONING_SHA256=""
STOCK_KMI_MAX_ARTIFACT_BYTES=$((128 * 1024 * 1024))
STOCK_KMI_BUILD_ENV_RECORDS=17
STOCK_KMI_EXPECTED_COPY_COUNT=0

if [ "$NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES" = "1" ]; then
    echo "Compiling the stock-KMI audit and runtime manifest"
    python3 "$REPO_ROOT/tools/stock-kmi-check/stock_kmi_check.py" compile \
        --spec "$STOCK_KMI_AUDIT_SPEC" \
        --mode "$STOCK_KMI_BUILD_MODE" \
        --output-dir "$STOCK_KMI_BUILD_DIR"
    require_file "$STOCK_KMI_RUNTIME_MANIFEST"
    require_file "$STOCK_KMI_COPY_PLAN"
    require_file "$STOCK_KMI_BUILD_ENV"
    require_file "$STOCK_KMI_AUDIT_REPORT"

    # build.env is data, not shell. Accept only the fixed key set and values
    # which cannot contain shell metacharacters before assigning them.
    stock_kmi_env_seen="|"
    stock_kmi_env_count=0
    while IFS= read -r stock_kmi_env_line || [ -n "$stock_kmi_env_line" ]; do
        stock_kmi_env_key="${stock_kmi_env_line%%=*}"
        stock_kmi_env_value="${stock_kmi_env_line#*=}"
        if [ "$stock_kmi_env_key" = "$stock_kmi_env_line" ] ||
                ! printf '%s\n' "$stock_kmi_env_key" |
                    grep -Eq '^[A-Z][A-Z0-9_]*$' ||
                ! printf '%s\n' "$stock_kmi_env_value" |
                    grep -Eq '^[A-Za-z0-9_./:-]+$'; then
            echo "ERROR: malformed stock-KMI build.env record" >&2
            exit 1
        fi
        case "$stock_kmi_env_seen" in
            *"|$stock_kmi_env_key|"*)
                echo "ERROR: duplicate key in stock-KMI build.env: $stock_kmi_env_key" >&2
                exit 1
                ;;
        esac
        case "$stock_kmi_env_key" in
            STOCK_KMI_EXPECTED_KERNEL_CONFIG_SHA256)
                STOCK_KMI_EXPECTED_KERNEL_CONFIG_SHA256="$stock_kmi_env_value"
                ;;
            STOCK_KMI_EXPECTED_KMI_SHA256)
                STOCK_KMI_EXPECTED_KMI_SHA256="$stock_kmi_env_value"
                ;;
            STOCK_KMI_EXPECTED_ABI_SHA256)
                STOCK_KMI_EXPECTED_ABI_SHA256="$stock_kmi_env_value"
                ;;
            STOCK_KMI_EXPECTED_COMPILER_SHA256)
                STOCK_KMI_EXPECTED_COMPILER_SHA256="$stock_kmi_env_value"
                ;;
            STOCK_KMI_COMPILER)
                STOCK_KMI_COMPILER="$stock_kmi_env_value"
                ;;
            STOCK_KMI_STOCK_BUILD)
                STOCK_KMI_STOCK_BUILD="$stock_kmi_env_value"
                ;;
            STOCK_KMI_KERNEL_SOURCE_SHA256)
                STOCK_KMI_KERNEL_SOURCE_SHA256="$stock_kmi_env_value"
                ;;
            STOCK_KMI_BOOT_CHAIN_SHA256)
                STOCK_KMI_BOOT_CHAIN_SHA256="$stock_kmi_env_value"
                ;;
            STOCK_KMI_MODULE_SIGNING_CERT_SHA256)
                STOCK_KMI_MODULE_SIGNING_CERT_SHA256="$stock_kmi_env_value"
                ;;
            STOCK_KMI_EMERGENCY_SINK0_KIND)
                STOCK_KMI_EMERGENCY_SINK0_KIND="$stock_kmi_env_value"
                ;;
            STOCK_KMI_EMERGENCY_SINK0_PATH)
                STOCK_KMI_EMERGENCY_SINK0_PATH="$stock_kmi_env_value"
                ;;
            STOCK_KMI_EMERGENCY_SINK1_KIND)
                STOCK_KMI_EMERGENCY_SINK1_KIND="$stock_kmi_env_value"
                ;;
            STOCK_KMI_EMERGENCY_SINK1_PATH)
                STOCK_KMI_EMERGENCY_SINK1_PATH="$stock_kmi_env_value"
                ;;
            STOCK_KMI_EMERGENCY_SINK1_MAJOR)
                STOCK_KMI_EMERGENCY_SINK1_MAJOR="$stock_kmi_env_value"
                ;;
            STOCK_KMI_EMERGENCY_SINK1_MINOR)
                STOCK_KMI_EMERGENCY_SINK1_MINOR="$stock_kmi_env_value"
                ;;
            STOCK_KMI_EMERGENCY_SINK1_SYSFS_IDENTITY_SHA256)
                STOCK_KMI_EMERGENCY_SINK1_SYSFS_IDENTITY_SHA256="$stock_kmi_env_value"
                ;;
            STOCK_KMI_EMERGENCY_SINK1_PROVISIONING_SHA256)
                STOCK_KMI_EMERGENCY_SINK1_PROVISIONING_SHA256="$stock_kmi_env_value"
                ;;
            *)
                echo "ERROR: unexpected key in stock-KMI build.env: $stock_kmi_env_key" >&2
                exit 1
                ;;
        esac
        stock_kmi_env_seen="${stock_kmi_env_seen}${stock_kmi_env_key}|"
        stock_kmi_env_count=$((stock_kmi_env_count + 1))
    done <"$STOCK_KMI_BUILD_ENV"

    if [ "$stock_kmi_env_count" -ne "$STOCK_KMI_BUILD_ENV_RECORDS" ]; then
        echo "ERROR: stock-KMI build.env must contain exactly $STOCK_KMI_BUILD_ENV_RECORDS records" >&2
        exit 1
    fi
    for stock_kmi_required_value in \
        "$STOCK_KMI_EXPECTED_KERNEL_CONFIG_SHA256" \
        "$STOCK_KMI_EXPECTED_KMI_SHA256" \
        "$STOCK_KMI_EXPECTED_ABI_SHA256" \
        "$STOCK_KMI_EXPECTED_COMPILER_SHA256" \
        "$STOCK_KMI_COMPILER" \
        "$STOCK_KMI_STOCK_BUILD" \
        "$STOCK_KMI_KERNEL_SOURCE_SHA256" \
        "$STOCK_KMI_BOOT_CHAIN_SHA256" \
        "$STOCK_KMI_MODULE_SIGNING_CERT_SHA256" \
        "$STOCK_KMI_EMERGENCY_SINK0_KIND" \
        "$STOCK_KMI_EMERGENCY_SINK0_PATH" \
        "$STOCK_KMI_EMERGENCY_SINK1_KIND" \
        "$STOCK_KMI_EMERGENCY_SINK1_PATH" \
        "$STOCK_KMI_EMERGENCY_SINK1_MAJOR" \
        "$STOCK_KMI_EMERGENCY_SINK1_MINOR" \
        "$STOCK_KMI_EMERGENCY_SINK1_SYSFS_IDENTITY_SHA256" \
        "$STOCK_KMI_EMERGENCY_SINK1_PROVISIONING_SHA256"; do
        if [ -z "$stock_kmi_required_value" ]; then
            echo "ERROR: stock-KMI compiler omitted a required build.env value" >&2
            exit 1
        fi
    done
    for stock_kmi_sha256_pin in \
        "$STOCK_KMI_EXPECTED_KERNEL_CONFIG_SHA256" \
        "$STOCK_KMI_EXPECTED_KMI_SHA256" \
        "$STOCK_KMI_EXPECTED_ABI_SHA256" \
        "$STOCK_KMI_EXPECTED_COMPILER_SHA256" \
        "$STOCK_KMI_KERNEL_SOURCE_SHA256" \
        "$STOCK_KMI_BOOT_CHAIN_SHA256" \
        "$STOCK_KMI_MODULE_SIGNING_CERT_SHA256"; do
        if ! printf '%s\n' "$stock_kmi_sha256_pin" |
                grep -Eq '^[0-9a-f]{64}$'; then
            echo "ERROR: stock-KMI build.env contains a non-canonical SHA-256 pin" >&2
            exit 1
        fi
    done
    if [ "$STOCK_KMI_EMERGENCY_SINK0_KIND" != "pmsg" ] ||
            [ "$STOCK_KMI_EMERGENCY_SINK0_PATH" != "/dev/pmsg0" ]; then
        echo "ERROR: Tier 3 sink 0 must be pmsg at /dev/pmsg0 for pre-insertion evidence" >&2
        exit 1
    fi
    # @ref LLP 0137#stock-kmi-kernel-module-contract — the concrete second
    # sink is a built-in, proof-bound reserved-memory endpoint. UFS/rootfs and
    # qualification-time placeholders are not pre-transaction durability.
    if [ "$STOCK_KMI_EMERGENCY_SINK1_KIND" != "reserved_memory" ] ||
            [ "$STOCK_KMI_EMERGENCY_SINK1_PATH" != \
                "/dev/expose-emergency-record" ]; then
        echo "ERROR: Tier 3 sink 1 must be reserved_memory at /dev/expose-emergency-record" >&2
        exit 1
    fi
    case "$STOCK_KMI_EMERGENCY_SINK1_PATH" in
        /dev/*)
            stock_kmi_sink1_node_name="${STOCK_KMI_EMERGENCY_SINK1_PATH#/dev/}"
            if [ -z "$stock_kmi_sink1_node_name" ] ||
                    [ "${stock_kmi_sink1_node_name#*/}" != "$stock_kmi_sink1_node_name" ]; then
                echo "ERROR: Tier 3 sink 1 must be a direct /dev character node" >&2
                exit 1
            fi
            ;;
        *)
            echo "ERROR: Tier 3 sink 1 provisioning requires a direct /dev character node" >&2
            exit 1
            ;;
    esac
    for stock_kmi_sink1_device_number in \
        "$STOCK_KMI_EMERGENCY_SINK1_MAJOR" \
        "$STOCK_KMI_EMERGENCY_SINK1_MINOR"; do
        if ! printf '%s\n' "$stock_kmi_sink1_device_number" |
                grep -Eq '^(0|[1-9][0-9]*)$' ||
                [ "$stock_kmi_sink1_device_number" -gt 1048575 ]; then
            echo "ERROR: Tier 3 sink 1 requires canonical reviewed major/minor numbers" >&2
            exit 1
        fi
    done
    if [ "$STOCK_KMI_EMERGENCY_SINK1_MAJOR" -eq 0 ]; then
        echo "ERROR: Tier 3 sink 1 cannot use reserved character-device major 0" >&2
        exit 1
    fi
    if [ "$STOCK_KMI_EMERGENCY_SINK1_MAJOR" -gt 4095 ]; then
        echo "ERROR: Tier 3 sink 1 major exceeds the Linux dev_t major field" >&2
        exit 1
    fi
    if ! printf '%s\n' "$STOCK_KMI_EMERGENCY_SINK1_SYSFS_IDENTITY_SHA256" |
            grep -Eq '^[0-9a-f]{64}$'; then
        echo "ERROR: Tier 3 sink 1 has a non-canonical sysfs identity digest" >&2
        exit 1
    fi
    if ! printf '%s\n' "$STOCK_KMI_EMERGENCY_SINK1_PROVISIONING_SHA256" |
            grep -Eq '^[0-9a-f]{64}$'; then
        echo "ERROR: every Tier 3 module-loading artifact requires proven sink 1 provisioning" >&2
        exit 1
    fi
    if [ -z "$STOCK_KMI_EMERGENCY_RECORD_PHYS_ADDR" ] ||
            [ -z "$STOCK_KMI_EMERGENCY_RECORD_REGION_SIZE" ]; then
        echo "ERROR: Tier 3 module loading requires an explicit reviewed emergency-record physical range" >&2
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
    STOCK_KMI_MANIFEST_SHA256="$(
        sha256sum "$STOCK_KMI_RUNTIME_MANIFEST" | awk '{ print $1 }'
    )"
    if [ "$(sha256sum "$SYSTEM_TRUSTED_KEYS" | awk '{ print $1 }')" != "$STOCK_KMI_MODULE_SIGNING_CERT_SHA256" ]; then
        echo "ERROR: configured stock trusted-key bundle differs from the audit" >&2
        exit 1
    fi

    # Revalidate the compiler handoff as an untrusted serialization boundary.
    # This binds build.env (including stock-build and boot-chain pins), the
    # canonical runtime manifest, copy plan, report, and original audit spec.
    # @ref LLP 0137#stock-kmi-kernel-module-contract — packaging must stage the
    # exact audited union, with no prefix confusion, duplicate, or oversized
    # artifact accepted between audit compilation and initramfs construction.
    STOCK_KMI_COPY_PLAN_SHA256="$(
        sha256sum "$STOCK_KMI_COPY_PLAN" | awk '{ print $1 }'
    )"
    stock_kmi_handoff_summary="$(
        python3 - \
            "$STOCK_KMI_RUNTIME_MANIFEST" \
            "$STOCK_KMI_COPY_PLAN" \
            "$STOCK_KMI_BUILD_ENV" \
            "$STOCK_KMI_AUDIT_REPORT" \
            "$STOCK_KMI_AUDIT_SPEC" \
            "$STOCK_KMI_BUILD_MODE" \
            "$STOCK_KMI_MAX_ARTIFACT_BYTES" \
            "$STOCK_BOOT_IMAGE" <<'PY'
import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path, PurePosixPath

manifest_path = Path(sys.argv[1])
plan_path = Path(sys.argv[2])
env_path = Path(sys.argv[3])
report_path = Path(sys.argv[4])
spec_path = Path(sys.argv[5])
expected_mode = sys.argv[6]
max_artifact_bytes = int(sys.argv[7])
stock_boot_path = Path(sys.argv[8])
sha_re = re.compile(r"[0-9a-f]{64}")
hex_re = re.compile(r"(?:[0-9a-f]{2})*")
env_keys = {
    "STOCK_KMI_EXPECTED_KERNEL_CONFIG_SHA256",
    "STOCK_KMI_EXPECTED_KMI_SHA256",
    "STOCK_KMI_EXPECTED_ABI_SHA256",
    "STOCK_KMI_EXPECTED_COMPILER_SHA256",
    "STOCK_KMI_COMPILER",
    "STOCK_KMI_STOCK_BUILD",
    "STOCK_KMI_KERNEL_SOURCE_SHA256",
    "STOCK_KMI_BOOT_CHAIN_SHA256",
    "STOCK_KMI_MODULE_SIGNING_CERT_SHA256",
    "STOCK_KMI_EMERGENCY_SINK0_KIND",
    "STOCK_KMI_EMERGENCY_SINK0_PATH",
    "STOCK_KMI_EMERGENCY_SINK1_KIND",
    "STOCK_KMI_EMERGENCY_SINK1_PATH",
    "STOCK_KMI_EMERGENCY_SINK1_MAJOR",
    "STOCK_KMI_EMERGENCY_SINK1_MINOR",
    "STOCK_KMI_EMERGENCY_SINK1_SYSFS_IDENTITY_SHA256",
    "STOCK_KMI_EMERGENCY_SINK1_PROVISIONING_SHA256",
}


def reject(message):
    raise SystemExit("ERROR: stock-KMI compiler handoff: " + message)


def bounded_bytes(path, limit, name):
    try:
        data = path.read_bytes()
    except OSError as exc:
        reject("{} read failed: {}".format(name, exc))
    if not data or len(data) > limit or not data.endswith(b"\n") or b"\0" in data:
        reject("{} is empty, overlong, unterminated, or contains NUL".format(name))
    return data


def canonical_lines(data, name, line_limit):
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        reject("{} is not UTF-8: {}".format(name, exc))
    lines = text[:-1].split("\n")
    if any(not line or len(line.encode("utf-8")) > line_limit for line in lines):
        reject("{} contains an empty or overlong record".format(name))
    return lines


def decode_hex(value, where):
    if not hex_re.fullmatch(value):
        reject("{} is not canonical lowercase hex".format(where))
    try:
        decoded = bytes.fromhex(value).decode("utf-8")
    except UnicodeDecodeError as exc:
        reject("{} is not UTF-8: {}".format(where, exc))
    if any(ord(ch) < 0x20 or ord(ch) > 0x7e for ch in decoded):
        reject("{} contains a control or non-ASCII byte".format(where))
    return decoded


def canonical_absolute(value, prefix, where):
    path = PurePosixPath(value)
    if (
        not value.startswith("/")
        or value.startswith("//")
        or str(path) != value
        or any(part in ("", ".", "..") for part in path.parts[1:])
        or not value.startswith(prefix.rstrip("/") + "/")
    ):
        reject("{} is not canonical below {}".format(where, prefix))
    return value


manifest_data = bounded_bytes(manifest_path, 256 * 1024, "runtime.manifest")
manifest_lines = canonical_lines(manifest_data, "runtime.manifest", 1024)
if manifest_lines[0] != "stock-kmi-manifest-v1":
    reject("runtime.manifest has the wrong header")
if not manifest_lines[-1].startswith("end\t"):
    reject("runtime.manifest has no final end record")

identities = {}
manifest_modules = []
manifest_firmware = []
parameter_count = 0
mode_count = 0
policy_count = 0
end_count = 0
destinations = set()
manifest_sinks = {}
for line_number, line in enumerate(manifest_lines[1:], 2):
    fields = line.split("\t")
    record = fields[0]
    where = "runtime.manifest:{}".format(line_number)
    if record == "mode":
        if len(fields) != 2 or fields[1] != expected_mode:
            reject("{} has the wrong mode".format(where))
        mode_count += 1
    elif record == "identity":
        if len(fields) != 3 or fields[1] in identities:
            reject("{} has a malformed or duplicate identity".format(where))
        identities[fields[1]] = decode_hex(fields[2], where + " identity")
    elif record == "policy":
        if (
            len(fields) != 4
            or fields[1] != "module_sig_protect=1"
            or fields[2] != "firmware_fallback_disabled=1"
        ):
            reject("{} has malformed policy".format(where))
        policy_count += 1
    elif record == "sink":
        if len(fields) != 6 or fields[1] not in ("0", "1"):
            reject("{} has malformed sink".format(where))
        sink_index = int(fields[1])
        sink_path = canonical_absolute(
            decode_hex(fields[3], where + " sink path"),
            "/",
            where + " sink path",
        )
        independence = decode_hex(fields[4], where + " independence")
        if (
            sink_index in manifest_sinks
            or not independence
            or (
                fields[5] != "pending"
                and not sha_re.fullmatch(fields[5])
            )
            or (expected_mode == "creditable" and fields[5] == "pending")
        ):
            reject("{} has duplicate or malformed sink evidence".format(where))
        manifest_sinks[sink_index] = (
            fields[2],
            sink_path,
            independence,
            fields[5],
        )
    elif record == "module":
        if len(fields) != 10:
            reject("{} has malformed module".format(where))
        try:
            index = int(fields[1])
        except ValueError:
            reject("{} has non-decimal module index".format(where))
        if str(index) != fields[1] or index != len(manifest_modules):
            reject("{} has non-canonical module order".format(where))
        destination = canonical_absolute(
            decode_hex(fields[3], where + " module path"),
            "/lib/modules/stock-kmi",
            where + " module path",
        )
        if (
            not sha_re.fullmatch(fields[4])
            or fields[9] not in ("sig_ok=0", "sig_ok=1")
            or destination in destinations
        ):
            reject("{} has a bad digest or duplicate destination".format(where))
        destinations.add(destination)
        manifest_modules.append(
            (fields[2], destination, fields[4], fields[9] == "sig_ok=1")
        )
    elif record == "parameter":
        if len(fields) != 4:
            reject("{} has malformed parameter".format(where))
        parameter_count += 1
    elif record == "firmware":
        # @ref LLP 0137#stock-kmi-kernel-module-contract — V1 can attribute
        # firmware only inside the synchronous finit_module window.
        if len(fields) != 5 or fields[4] != "synchronous":
            reject("{} has malformed firmware".format(where))
        destination = canonical_absolute(
            decode_hex(fields[1], where + " firmware path"),
            "/lib/firmware",
            where + " firmware path",
        )
        if not sha_re.fullmatch(fields[2]) or destination in destinations:
            reject("{} has a bad digest or duplicate destination".format(where))
        destinations.add(destination)
        manifest_firmware.append(
            (destination, fields[2], fields[3], fields[4])
        )
    elif record == "end":
        if len(fields) != 4 or line_number != len(manifest_lines):
            reject("{} has malformed or non-final end record".format(where))
        try:
            end_values = tuple(int(value) for value in fields[1:])
        except ValueError:
            reject("{} has non-decimal counts".format(where))
        if any(str(value) != raw for value, raw in zip(end_values, fields[1:])):
            reject("{} has non-canonical counts".format(where))
        if end_values != (
            len(manifest_modules),
            parameter_count,
            len(manifest_firmware),
        ):
            reject("{} counts do not match manifest records".format(where))
        end_count += 1
    else:
        reject("{} has unknown record {}".format(where, record))
if (
    mode_count != 1
    or policy_count != 1
    or end_count != 1
    or set(manifest_sinks) != {0, 1}
):
    reject("runtime.manifest requires one mode, policy, end, and two sinks")
required_runtime_identities = {
    "abi_sha256",
    "boot_chain_sha256",
    "bootconfig_sha256",
    "bootloader_version",
    "cmdline_sha256",
    "compiler",
    "compiler_sha256",
    "device_tree_sha256",
    "kernel_config_sha256",
    "kernel_release",
    "kernel_source_sha256",
    "kmi_sha256",
    "module_signing_cert_sha256",
    "slot",
    "stock_build",
    "vbmeta_device_state",
    "vbmeta_sha256",
    "verified_boot_state",
}
missing_runtime_identities = sorted(
    required_runtime_identities - set(identities)
)
if missing_runtime_identities:
    # @ref LLP 0137#stock-kmi-kernel-module-contract — compile-time claims
    # alone cannot credit a stock build; the runtime manifest must bind the
    # immutable bootconfig/vbmeta observations used by PID 1.
    reject(
        "runtime.manifest omits required identity key(s): {}".format(
            ", ".join(missing_runtime_identities)
        )
    )

env_data = bounded_bytes(env_path, 16 * 1024, "build.env")
env_lines = canonical_lines(env_data, "build.env", 1024)
env = {}
for line_number, line in enumerate(env_lines, 1):
    if line.count("=") != 1:
        reject("build.env:{} is malformed".format(line_number))
    key, value = line.split("=", 1)
    if key not in env_keys or key in env:
        reject("build.env:{} has unknown or duplicate key".format(line_number))
    env[key] = value
if set(env) != env_keys:
    reject("build.env does not contain the exact key set")
for key in (
    "STOCK_KMI_EMERGENCY_SINK1_MAJOR",
    "STOCK_KMI_EMERGENCY_SINK1_MINOR",
):
    value = env[key]
    if (
        not re.fullmatch(r"(?:0|[1-9][0-9]*)", value)
        or int(value) > 1048575
        or (
            key == "STOCK_KMI_EMERGENCY_SINK1_MAJOR"
            and int(value) == 0
        )
    ):
        reject("build.env {} is not a canonical dev_t component".format(key))
if not sha_re.fullmatch(
    env["STOCK_KMI_EMERGENCY_SINK1_SYSFS_IDENTITY_SHA256"]
):
    reject("build.env sink 1 sysfs identity is not canonical")
provisioning_sha256 = env[
    "STOCK_KMI_EMERGENCY_SINK1_PROVISIONING_SHA256"
]
if (
    provisioning_sha256 != "pending"
    and not sha_re.fullmatch(provisioning_sha256)
) or (expected_mode == "creditable" and provisioning_sha256 == "pending"):
    reject("build.env sink 1 provisioning proof is not creditable")

identity_bindings = {
    "kernel_config_sha256": env["STOCK_KMI_EXPECTED_KERNEL_CONFIG_SHA256"],
    "kmi_sha256": env["STOCK_KMI_EXPECTED_KMI_SHA256"],
    "abi_sha256": env["STOCK_KMI_EXPECTED_ABI_SHA256"],
    "compiler_sha256": env["STOCK_KMI_EXPECTED_COMPILER_SHA256"],
    "compiler": env["STOCK_KMI_COMPILER"],
    "stock_build": env["STOCK_KMI_STOCK_BUILD"],
    "kernel_source_sha256": env["STOCK_KMI_KERNEL_SOURCE_SHA256"],
    "boot_chain_sha256": env["STOCK_KMI_BOOT_CHAIN_SHA256"],
    "module_signing_cert_sha256": env[
        "STOCK_KMI_MODULE_SIGNING_CERT_SHA256"
    ],
}
for key, expected in identity_bindings.items():
    if identities.get(key) != expected:
        reject("build.env {} is not bound to runtime.manifest".format(key))
if manifest_sinks[0][:2] != (
    env["STOCK_KMI_EMERGENCY_SINK0_KIND"],
    env["STOCK_KMI_EMERGENCY_SINK0_PATH"],
) or manifest_sinks[1][:2] != (
    env["STOCK_KMI_EMERGENCY_SINK1_KIND"],
    env["STOCK_KMI_EMERGENCY_SINK1_PATH"],
):
    reject("build.env evidence sinks are not bound to runtime.manifest")

plan_data = bounded_bytes(plan_path, 256 * 1024, "copy-plan.tsv")
plan_lines = canonical_lines(plan_data, "copy-plan.tsv", 1024)
expected_plan = [
    ("module", destination, digest)
    for _name, destination, digest, _expected_sig_ok in manifest_modules
] + [
    ("firmware", destination, digest)
    for destination, digest, _requester, _timing in manifest_firmware
]
actual_plan = []
seen_rows = set()
seen_sources = set()
seen_destinations = set()
for line_number, line in enumerate(plan_lines, 1):
    fields = line.split("\t")
    where = "copy-plan.tsv:{}".format(line_number)
    if len(fields) != 4:
        reject("{} must contain exactly four fields".format(where))
    kind, source, destination, digest = fields
    if kind not in ("module", "firmware"):
        reject("{} has unknown kind".format(where))
    prefix = "/lib/modules/stock-kmi" if kind == "module" else "/lib/firmware"
    canonical_absolute(destination, prefix, where + " destination")
    if not sha_re.fullmatch(digest):
        reject("{} has non-canonical SHA-256".format(where))
    source_path = PurePosixPath(source)
    if (
        len(source.encode("utf-8")) > 4096
        or not source.startswith("/")
        or source.startswith("//")
        or str(source_path) != source
        or any(part in ("", ".", "..") for part in source_path.parts[1:])
        or any(ord(ch) < 0x20 or ord(ch) > 0x7e for ch in source)
    ):
        reject("{} source is not a canonical absolute path".format(where))
    row = (kind, source, destination, digest)
    if row in seen_rows or destination in seen_destinations:
        reject("{} duplicates a row or destination".format(where))
    seen_rows.add(row)
    seen_destinations.add(destination)
    # Repeating a module source is ambiguous. Firmware aliases may
    # intentionally contain the same bytes at distinct kernel request paths.
    if kind == "module":
        if source in seen_sources:
            reject("{} duplicates a module source".format(where))
        seen_sources.add(source)
    try:
        status = os.lstat(source)
    except OSError as exc:
        reject("{} source stat failed: {}".format(where, exc))
    if not stat.S_ISREG(status.st_mode) or status.st_size > max_artifact_bytes:
        reject("{} source is not a plain file or exceeds 128 MiB".format(where))
    actual_plan.append((kind, destination, digest))
if actual_plan != expected_plan:
    reject("copy-plan.tsv is not the exact ordered manifest union")


def no_duplicate_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            reject("audit-report.json contains duplicate key {!r}".format(key))
        result[key] = value
    return result


report_data = bounded_bytes(report_path, 4 * 1024 * 1024, "audit-report.json")
try:
    report = json.loads(report_data, object_pairs_hook=no_duplicate_object)
except (json.JSONDecodeError, UnicodeDecodeError) as exc:
    reject("audit-report.json parse failed: {}".format(exc))
canonical_report = (
    json.dumps(report, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    + "\n"
).encode("utf-8")
if report_data != canonical_report:
    reject("audit-report.json is not canonical")
if report.get("mode") != expected_mode or report.get("creditable") != (
    expected_mode == "creditable"
):
    reject("audit-report.json mode disagrees with the requested build")
outputs = report.get("outputs", {})
for output_name, output_data in (
    ("runtime_manifest_sha256", manifest_data),
    ("copy_plan_sha256", plan_data),
    ("build_env_sha256", env_data),
):
    if outputs.get(output_name) != hashlib.sha256(output_data).hexdigest():
        reject("audit-report.json {} is stale".format(output_name))
if report.get("spec_sha256") != hashlib.sha256(spec_path.read_bytes()).hexdigest():
    reject("audit-report.json does not bind the requested audit spec")
reported_sinks = report.get("evidence_sinks")
if (
    not isinstance(reported_sinks, list)
    or len(reported_sinks) != 2
    or not all(isinstance(row, dict) for row in reported_sinks)
    or reported_sinks[0].get("index") != 0
    or reported_sinks[0].get("kind")
    != env["STOCK_KMI_EMERGENCY_SINK0_KIND"]
    or reported_sinks[0].get("path")
    != env["STOCK_KMI_EMERGENCY_SINK0_PATH"]
    or reported_sinks[0].get("independence_id")
    != manifest_sinks[0][2]
    or reported_sinks[0].get("proof_sha256")
    != manifest_sinks[0][3]
    or reported_sinks[0].get("provisioning") is not None
    or reported_sinks[1].get("index") != 1
    or reported_sinks[1].get("kind")
    != env["STOCK_KMI_EMERGENCY_SINK1_KIND"]
    or reported_sinks[1].get("path")
    != env["STOCK_KMI_EMERGENCY_SINK1_PATH"]
    or reported_sinks[1].get("independence_id")
    != manifest_sinks[1][2]
    or reported_sinks[1].get("proof_sha256")
    != manifest_sinks[1][3]
    or not isinstance(reported_sinks[1].get("provisioning"), dict)
):
    reject("audit-report.json evidence sinks disagree with build.env")
reported_sink1_provisioning = reported_sinks[1]["provisioning"]
if (
    reported_sink1_provisioning.get("major")
    != int(env["STOCK_KMI_EMERGENCY_SINK1_MAJOR"])
    or reported_sink1_provisioning.get("minor")
    != int(env["STOCK_KMI_EMERGENCY_SINK1_MINOR"])
    or reported_sink1_provisioning.get("driver_builtin") is not True
    or reported_sink1_provisioning.get("sysfs_identity_sha256")
    != env["STOCK_KMI_EMERGENCY_SINK1_SYSFS_IDENTITY_SHA256"]
    or reported_sink1_provisioning.get("sha256")
    != env["STOCK_KMI_EMERGENCY_SINK1_PROVISIONING_SHA256"]
):
    reject("audit-report.json sink 1 provisioning disagrees with build.env")

reported_modules = report.get("audited_union")
if not isinstance(reported_modules, list) or len(reported_modules) != len(
    manifest_modules
):
    reject("audit-report.json module union count disagrees with manifest")
for index, ((name, _destination, digest, expected_sig_ok), row) in enumerate(
    zip(manifest_modules, reported_modules)
):
    if (
        not isinstance(row, dict)
        or row.get("index") != index
        or row.get("kernel_name") != name
        or row.get("sha256") != digest
        or row.get("dependency_closed") is not True
        or row.get("expected_sig_ok") is not expected_sig_ok
    ):
        reject("audit-report.json module union disagrees at index {}".format(index))
reported_firmware = report.get("firmware")
if (
    not isinstance(reported_firmware, list)
    or len(reported_firmware) != len(manifest_firmware)
    or not all(isinstance(row, dict) for row in reported_firmware)
    or [
        (
            row.get("staged_path"),
            row.get("sha256"),
            row.get("requester_module"),
            row.get("request_timing"),
        )
        for row in reported_firmware
    ]
    != manifest_firmware
):
    reject("audit-report.json firmware union disagrees with manifest")

inventory = report.get("inventory")
inventory_roots = inventory.get("roots") if isinstance(inventory, dict) else None
if not isinstance(inventory_roots, list):
    reject("audit-report.json has no boot-chain root inventory")
boot_roots = [
    row
    for row in inventory_roots
    if isinstance(row, dict)
    and row.get("kind") == "boot"
    and row.get("partition") == "boot"
    and row.get("state") != "absent"
]
if len(boot_roots) != 1:
    reject("audit report must contain exactly one present stock boot root")
boot_root = boot_roots[0]
boot_root_id = boot_root.get("id")
boot_root_digest = boot_root.get("artifact_sha256")
if (
    not isinstance(boot_root_id, str)
    or not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{0,30}", boot_root_id)
    or not isinstance(boot_root_digest, str)
    or not sha_re.fullmatch(boot_root_digest)
    or identities.get(f"root.{boot_root_id}.artifact_sha256")
    != boot_root_digest
    or identities.get(f"root.{boot_root_id}.partition") != "boot"
    or identities.get(f"root.{boot_root_id}.slot") != identities.get("slot")
    or identities.get(f"root.{boot_root_id}.state")
    != boot_root.get("state")
):
    reject("stock boot root is not bound to runtime.manifest")
try:
    boot_status = os.lstat(stock_boot_path)
except OSError as exc:
    reject("stock boot image stat failed: {}".format(exc))
if (
    not stat.S_ISREG(boot_status.st_mode)
    or boot_status.st_size <= 0
    or boot_status.st_size > 512 * 1024 * 1024
):
    reject("stock boot image is not a bounded plain file")
boot_digest = hashlib.sha256()
try:
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    boot_fd = os.open(stock_boot_path, flags)
    try:
        opened_status = os.fstat(boot_fd)
        if (
            opened_status.st_dev != boot_status.st_dev
            or opened_status.st_ino != boot_status.st_ino
            or opened_status.st_size != boot_status.st_size
        ):
            reject("stock boot image changed before hashing")
        while True:
            chunk = os.read(boot_fd, 1024 * 1024)
            if not chunk:
                break
            boot_digest.update(chunk)
        final_status = os.fstat(boot_fd)
        if (
            final_status.st_dev != opened_status.st_dev
            or final_status.st_ino != opened_status.st_ino
            or final_status.st_size != opened_status.st_size
            or final_status.st_mtime_ns != opened_status.st_mtime_ns
            or final_status.st_ctime_ns != opened_status.st_ctime_ns
        ):
            reject("stock boot image changed while hashing")
    finally:
        os.close(boot_fd)
except OSError as exc:
    reject("stock boot image read failed: {}".format(exc))
actual_boot_digest = boot_digest.hexdigest()
if actual_boot_digest != boot_root_digest:
    reject("STOCK_BOOT_IMAGE differs from the reviewed boot root")

print("{}\t{}".format(len(actual_plan), actual_boot_digest))
PY
    )"
    IFS=$'\t' read -r \
        STOCK_KMI_EXPECTED_COPY_COUNT \
        STOCK_KMI_STOCK_BOOT_IMAGE_SHA256 \
        <<<"$stock_kmi_handoff_summary"
    if ! printf '%s\n' "$STOCK_KMI_EXPECTED_COPY_COUNT" |
            grep -Eq '^(0|[1-9][0-9]*)$' ||
            ! printf '%s\n' "$STOCK_KMI_STOCK_BOOT_IMAGE_SHA256" |
                grep -Eq '^[0-9a-f]{64}$'; then
        echo "ERROR: malformed stock-KMI verified handoff summary" >&2
        exit 1
    fi
    if [ "$(sha256sum "$STOCK_KMI_COPY_PLAN" | awk '{ print $1 }')" != "$STOCK_KMI_COPY_PLAN_SHA256" ] ||
            [ "$(sha256sum "$STOCK_KMI_RUNTIME_MANIFEST" | awk '{ print $1 }')" != "$STOCK_KMI_MANIFEST_SHA256" ]; then
        echo "ERROR: stock-KMI compiler output changed during validation" >&2
        exit 1
    fi
fi

echo "Building native /expose-init"
declare -a AARCH64_CFLAGS=(
    -static
    -Os
    -s
    -Wall
    -Wextra
    "-DEXPOSE_INIT_TAG=\"$PROBE_TAG\""
)
if [ "$NATIVE_INIT_OBSERVE_PRIVATE_FS" = "1" ]; then
    AARCH64_CFLAGS+=(-DEXPOSE_ENABLE_PRIVATE_OBSERVATION=1)
fi
if [ "$NATIVE_INIT_STAGE0_DWELL" = "1" ]; then
    AARCH64_CFLAGS+=(-DEXPOSE_ENABLE_STAGE0_DWELL=1 "-DEXPOSE_STAGE0_DWELL_SECONDS=$STAGE0_DWELL_SECONDS")
fi
if [ "$NATIVE_INIT_STAGE0_DWELL_HANDOFF" = "1" ]; then
    AARCH64_CFLAGS+=(-DEXPOSE_ENABLE_STAGE0_DWELL_HANDOFF=1 "-DEXPOSE_STAGE0_DWELL_SECONDS=$STAGE0_DWELL_SECONDS")
fi
if [ "$NATIVE_INIT_STAGE0_POLL_HANDOFF" = "1" ]; then
    AARCH64_CFLAGS+=(-DEXPOSE_ENABLE_STAGE0_POLL_HANDOFF=1 "-DEXPOSE_STAGE0_DWELL_SECONDS=$STAGE0_DWELL_SECONDS")
fi
if [ "$NATIVE_INIT_STAGE0_POLL_NO_HANDOFF" = "1" ]; then
    AARCH64_CFLAGS+=(-DEXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF=1 "-DEXPOSE_STAGE0_DWELL_SECONDS=$STAGE0_DWELL_SECONDS")
fi
if [ "$NATIVE_INIT_STAGE0_NO_HANDOFF_PANIC_EXIT" = "1" ]; then
    AARCH64_CFLAGS+=(-DEXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF_PANIC_EXIT=1)
fi
if [ "$NATIVE_INIT_STAGE0_EXIT_BOOTLOADER" = "1" ]; then
    AARCH64_CFLAGS+=(-DEXPOSE_ENABLE_STAGE0_EXIT_BOOTLOADER=1)
fi
if [ "$NATIVE_INIT_STAGE0_DURABLE_EVIDENCE" = "1" ]; then
    AARCH64_CFLAGS+=(-DEXPOSE_ENABLE_STAGE0_DURABLE_EVIDENCE=1)
fi
if [ "$NATIVE_INIT_STAGE0_PMSG_EVIDENCE" = "1" ]; then
    AARCH64_CFLAGS+=(-DEXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE=1)
fi
if [ "$NATIVE_INIT_STAGE0_DATA_MARKER" = "1" ]; then
    AARCH64_CFLAGS+=(
        -DEXPOSE_ENABLE_STAGE0_DATA_MARKER=1
        "-DEXPOSE_STAGE0_DATA_MARKER_PATH=\"$STAGE0_DATA_MARKER_PATH\""
        "-DEXPOSE_STAGE0_RAMDISK_MARKER_PATH=\"$STAGE0_RAMDISK_MARKER_PATH\""
        "-DEXPOSE_STAGE0_DATA_MARKER_ATTEMPTS=$STAGE0_DATA_MARKER_ATTEMPTS"
        "-DEXPOSE_STAGE0_DATA_MARKER_INTERVAL_SECONDS=$STAGE0_DATA_MARKER_INTERVAL_SECONDS"
    )
fi
if [ "$NATIVE_INIT_STAGE0_EXPLICIT_DEV" = "1" ]; then
    AARCH64_CFLAGS+=(-DEXPOSE_ENABLE_STAGE0_EXPLICIT_DEV=1)
fi
if [ "$NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES" = "1" ]; then
    AARCH64_CFLAGS+=(
        -DEXPOSE_ENABLE_STAGE0_LOAD_VENDOR_MODULES=1
        "-DEXPOSE_STOCK_KMI_MANIFEST_SHA256=\"$STOCK_KMI_MANIFEST_SHA256\""
        "-DEXPOSE_STOCK_KMI_COMPILER=\"$STOCK_KMI_COMPILER\""
        "-DEXPOSE_STOCK_KMI_STOCK_BUILD=\"$STOCK_KMI_STOCK_BUILD\""
        "-DEXPOSE_STOCK_KMI_KERNEL_SOURCE_SHA256=\"$STOCK_KMI_KERNEL_SOURCE_SHA256\""
        "-DEXPOSE_STOCK_KMI_COMPILER_SHA256=\"$STOCK_KMI_EXPECTED_COMPILER_SHA256\""
        "-DEXPOSE_STOCK_KMI_ABI_SHA256=\"$STOCK_KMI_EXPECTED_ABI_SHA256\""
        "-DEXPOSE_STOCK_KMI_KERNEL_CONFIG_SHA256=\"$STOCK_KMI_EXPECTED_KERNEL_CONFIG_SHA256\""
        "-DEXPOSE_STOCK_KMI_KMI_SHA256=\"$STOCK_KMI_EXPECTED_KMI_SHA256\""
        "-DEXPOSE_STOCK_KMI_BOOT_CHAIN_SHA256=\"$STOCK_KMI_BOOT_CHAIN_SHA256\""
        "-DEXPOSE_STOCK_KMI_MODULE_SIGNING_CERT_SHA256=\"$STOCK_KMI_MODULE_SIGNING_CERT_SHA256\""
        -DEXPOSE_STOCK_KMI_MODULE_SIG_PROTECT=1
        -DEXPOSE_STOCK_KMI_FIRMWARE_FALLBACK_DISABLED=1
        "-DEXPOSE_STOCK_KMI_BOOTCONFIG_PATH=\"/proc/bootconfig\""
        "-DEXPOSE_STOCK_KMI_DEVICE_TREE_PATH=\"/sys/firmware/fdt\""
        "-DEXPOSE_STOCK_KMI_FIRMWARE_ROOT=\"/lib/firmware\""
        "-DEXPOSE_STOCK_KMI_EMERGENCY_SINK0_KIND=\"$STOCK_KMI_EMERGENCY_SINK0_KIND\""
        "-DEXPOSE_STOCK_KMI_EMERGENCY_SINK0_PATH=\"$STOCK_KMI_EMERGENCY_SINK0_PATH\""
        "-DEXPOSE_STOCK_KMI_EMERGENCY_SINK1_KIND=\"$STOCK_KMI_EMERGENCY_SINK1_KIND\""
        "-DEXPOSE_STOCK_KMI_EMERGENCY_SINK1_PATH=\"$STOCK_KMI_EMERGENCY_SINK1_PATH\""
        "-DEXPOSE_STOCK_KMI_EMERGENCY_SINK1_MAJOR=$STOCK_KMI_EMERGENCY_SINK1_MAJOR"
        "-DEXPOSE_STOCK_KMI_EMERGENCY_SINK1_MINOR=$STOCK_KMI_EMERGENCY_SINK1_MINOR"
        "-DEXPOSE_STOCK_KMI_EMERGENCY_SINK1_SYSFS_IDENTITY_SHA256=\"$STOCK_KMI_EMERGENCY_SINK1_SYSFS_IDENTITY_SHA256\""
        "-DEXPOSE_STOCK_KMI_EMERGENCY_SINK1_PROVISIONING_SHA256=\"$STOCK_KMI_EMERGENCY_SINK1_PROVISIONING_SHA256\""
        "-DEXPOSE_STOCK_KMI_EMERGENCY_RECORD_PHYS_ADDR=${STOCK_KMI_EMERGENCY_RECORD_PHYS_ADDR}ULL"
        "-DEXPOSE_STOCK_KMI_EMERGENCY_RECORD_REGION_SIZE=${STOCK_KMI_EMERGENCY_RECORD_REGION_SIZE}ULL"
    )
fi
if [ "$NATIVE_INIT_STAGE0_INSPECT_BY_NAME" = "1" ]; then
    AARCH64_CFLAGS+=(-DEXPOSE_ENABLE_STAGE0_INSPECT_BY_NAME=1)
fi
if [ "$NATIVE_INIT_STAGE0_STORAGE_PROBE" = "1" ]; then
    AARCH64_CFLAGS+=(-DEXPOSE_ENABLE_STAGE0_STORAGE_PROBE=1)
fi
if [ "$NATIVE_INIT_STAGE0_CONTROL_PLANE" = "1" ]; then
    AARCH64_CFLAGS+=(
        -DEXPOSE_ENABLE_STAGE0_CONTROL_PLANE=1
        "-DEXPOSE_STAGE0_CONTROL_SECONDS=$STAGE0_CONTROL_SECONDS"
        "-DEXPOSE_STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS=$STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS"
    )
fi
if [ "$NATIVE_INIT_STAGE0_USB_CONTROL" = "1" ]; then
    AARCH64_CFLAGS+=(-DEXPOSE_ENABLE_STAGE0_USB_CONTROL=1)
fi
if [ "$NATIVE_INIT_STAGE0_USB_CONTROL_BIND" = "1" ]; then
    AARCH64_CFLAGS+=(-DEXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND=1)
fi
if [ "$NATIVE_INIT_STAGE0_USB_GADGET_NCM" = "1" ]; then
    AARCH64_CFLAGS+=(-DEXPOSE_ENABLE_STAGE0_USB_GADGET_NCM=1)
fi
if [ "$NATIVE_INIT_STAGE0_USB_GADGET_HID" = "1" ]; then
    AARCH64_CFLAGS+=(-DEXPOSE_ENABLE_STAGE0_USB_GADGET_HID=1)
fi
if [ "$NATIVE_INIT_STAGE0_USB_ROLE_FORCE" = "1" ]; then
    AARCH64_CFLAGS+=(
        -DEXPOSE_ENABLE_STAGE0_USB_ROLE_FORCE=1
        "-DEXPOSE_STAGE0_USB_ROLE_FORCE_INTERVAL_TICKS=$STAGE0_USB_ROLE_FORCE_INTERVAL"
    )
fi
if [ "$NATIVE_INIT_STAGE0_USB_DRIVER_DIAG" = "1" ]; then
    AARCH64_CFLAGS+=(-DEXPOSE_ENABLE_STAGE0_USB_DRIVER_DIAG=1)
fi
if [ "$NATIVE_INIT_STAGE0_USB_DRIVER_BIND" = "1" ]; then
    AARCH64_CFLAGS+=(-DEXPOSE_ENABLE_STAGE0_USB_DRIVER_BIND=1)
fi
if [ "$NATIVE_INIT_STAGE0_DISPLAY_DRIVER_DIAG" = "1" ]; then
    AARCH64_CFLAGS+=(-DEXPOSE_ENABLE_STAGE0_DISPLAY_DRIVER_DIAG=1)
fi
if [ "$NATIVE_INIT_STAGE0_DISPLAY_SUPPLIER_BIND_DIAG" = "1" ]; then
    AARCH64_CFLAGS+=(-DEXPOSE_ENABLE_STAGE0_DISPLAY_SUPPLIER_BIND_DIAG=1)
fi
if [ "$NATIVE_INIT_STAGE0_PRE_KEYBOARD_STATUS" = "1" ]; then
    AARCH64_CFLAGS+=(-DEXPOSE_ENABLE_STAGE0_PRE_KEYBOARD_STATUS=1)
fi
if [ "$NATIVE_INIT_STAGE0_PAYLOAD" = "1" ]; then
    AARCH64_CFLAGS+=(-DEXPOSE_ENABLE_STAGE0_PAYLOAD=1)
fi

if [ "$NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES" = "1" ]; then
    stock_kmi_loader_invocation_defines=0
    for stock_kmi_cflag in "${AARCH64_CFLAGS[@]}"; do
        case "$stock_kmi_cflag" in
            -DEXPOSE_ENABLE_STAGE0_DWELL_HANDOFF=1|\
            -DEXPOSE_ENABLE_STAGE0_POLL_HANDOFF=1|\
            -DEXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF=1)
                stock_kmi_loader_invocation_defines=$((stock_kmi_loader_invocation_defines + 1))
                ;;
            -DEXPOSE_ENABLE_STAGE0_DWELL=1)
                echo "ERROR: module loading was paired with a mode that does not invoke the loader" >&2
                exit 1
                ;;
        esac
    done
    if [ "$stock_kmi_loader_invocation_defines" -ne 1 ]; then
        echo "ERROR: module-loading compile profile does not contain exactly one loader invocation" >&2
        exit 1
    fi
fi

if [ "$NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES" = "1" ] &&
        [ "$STOCK_KMI_BUILD_MODE" = "qualification" ]; then
    stock_kmi_qualification_required_defines=0
    for stock_kmi_cflag in "${AARCH64_CFLAGS[@]}"; do
        case "$stock_kmi_cflag" in
            -DEXPOSE_ENABLE_STAGE0_EXPLICIT_DEV=1|\
            -DEXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE=1|\
            -DEXPOSE_ENABLE_STAGE0_LOAD_VENDOR_MODULES=1|\
            -DEXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF=1|\
            -DEXPOSE_ENABLE_STAGE0_EXIT_BOOTLOADER=1|\
            -DEXPOSE_ENABLE_STAGE0_DURABLE_EVIDENCE=1)
                stock_kmi_qualification_required_defines=$((stock_kmi_qualification_required_defines + 1))
                ;;
            -DEXPOSE_ENABLE_PRIVATE_OBSERVATION=1|\
            -DEXPOSE_ENABLE_STAGE0_DWELL=1|\
            -DEXPOSE_ENABLE_STAGE0_DWELL_HANDOFF=1|\
            -DEXPOSE_ENABLE_STAGE0_POLL_HANDOFF=1|\
            -DEXPOSE_ENABLE_STAGE0_DATA_MARKER=1|\
            -DEXPOSE_ENABLE_STAGE0_STORAGE_PROBE=1|\
            -DEXPOSE_ENABLE_STAGE0_CONTROL_PLANE=1|\
            -DEXPOSE_ENABLE_STAGE0_USB_CONTROL=1|\
            -DEXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND=1|\
            -DEXPOSE_ENABLE_STAGE0_USB_GADGET_NCM=1|\
            -DEXPOSE_ENABLE_STAGE0_USB_GADGET_HID=1|\
            -DEXPOSE_ENABLE_STAGE0_USB_ROLE_FORCE=1|\
            -DEXPOSE_ENABLE_STAGE0_USB_DRIVER_DIAG=1|\
            -DEXPOSE_ENABLE_STAGE0_USB_DRIVER_BIND=1|\
            -DEXPOSE_ENABLE_STAGE0_DISPLAY_DRIVER_DIAG=1|\
            -DEXPOSE_ENABLE_STAGE0_DISPLAY_SUPPLIER_BIND_DIAG=1|\
            -DEXPOSE_ENABLE_STAGE0_PRE_KEYBOARD_STATUS=1|\
            -DEXPOSE_ENABLE_STAGE0_PAYLOAD=1)
                echo "ERROR: forbidden compile define escaped the stock-KMI qualification profile: $stock_kmi_cflag" >&2
                exit 1
                ;;
        esac
    done
    if [ "$stock_kmi_qualification_required_defines" -ne 6 ]; then
        echo "ERROR: stock-KMI qualification compile profile is incomplete" >&2
        exit 1
    fi
fi

declare -a NATIVE_INIT_SOURCES=("$NATIVE_INIT_SOURCE")
if [ "$NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES" = "1" ]; then
    NATIVE_INIT_SOURCES+=(
        "$REPO_ROOT/src/phase0/nothing-builtin-init/stock-kmi/stock_kmi.c"
        "$REPO_ROOT/src/phase0/nothing-builtin-init/stock-kmi/stock_kmi_linux.c"
        "$REPO_ROOT/src/phase0/nothing-builtin-init/stock-kmi/stock_kmi_sha256.c"
    )
fi
declare -a NATIVE_INIT_SOURCE_SHA256S=()
for native_init_source_path in "${NATIVE_INIT_SOURCES[@]}"; do
    require_file "$native_init_source_path"
    NATIVE_INIT_SOURCE_SHA256S+=(
        "$(sha256sum "$native_init_source_path" | awk '{ print $1 }')"
    )
done

"$AARCH64_CC" \
    "${AARCH64_CFLAGS[@]}" \
    -o "$NATIVE_INIT_BINARY" \
    "${NATIVE_INIT_SOURCES[@]}"

for native_init_source_index in "${!NATIVE_INIT_SOURCES[@]}"; do
    if [ "$(sha256sum "${NATIVE_INIT_SOURCES[$native_init_source_index]}" |
            awk '{ print $1 }')" != \
            "${NATIVE_INIT_SOURCE_SHA256S[$native_init_source_index]}" ]; then
        echo "ERROR: native init source changed during compilation: ${NATIVE_INIT_SOURCES[$native_init_source_index]}" >&2
        exit 1
    fi
done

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
{
    echo "probe_tag=$PROBE_TAG"
    echo "native_init_source=$NATIVE_INIT_SOURCE"
    echo "native_init_repo_commit=$EXPOSE_REPO_COMMIT"
    echo "native_init_repo_dirty=$EXPOSE_REPO_DIRTY"
    for native_init_source_index in "${!NATIVE_INIT_SOURCES[@]}"; do
        printf 'native_init_source_sha256=%s  %s\n' \
            "${NATIVE_INIT_SOURCE_SHA256S[$native_init_source_index]}" \
            "${NATIVE_INIT_SOURCES[$native_init_source_index]#$REPO_ROOT/}"
    done
    echo "native_init_observe_private_fs=$NATIVE_INIT_OBSERVE_PRIVATE_FS"
    echo "native_init_stage0_dwell=$NATIVE_INIT_STAGE0_DWELL"
    echo "native_init_stage0_dwell_handoff=$NATIVE_INIT_STAGE0_DWELL_HANDOFF"
    echo "native_init_stage0_poll_handoff=$NATIVE_INIT_STAGE0_POLL_HANDOFF"
    echo "native_init_stage0_poll_no_handoff=$NATIVE_INIT_STAGE0_POLL_NO_HANDOFF"
    echo "native_init_stage0_no_handoff_panic_exit=$NATIVE_INIT_STAGE0_NO_HANDOFF_PANIC_EXIT"
    echo "native_init_stage0_exit_bootloader=$NATIVE_INIT_STAGE0_EXIT_BOOTLOADER"
    echo "native_init_stage0_durable_evidence=$NATIVE_INIT_STAGE0_DURABLE_EVIDENCE"
    echo "native_init_stage0_pmsg_evidence=$NATIVE_INIT_STAGE0_PMSG_EVIDENCE"
    if [ "$NATIVE_INIT_STAGE0_PMSG_EVIDENCE" = "1" ]; then
        echo "native_init_stage0_pmsg_mode=sparse-markers"
    fi
    echo "native_init_stage0_data_marker=$NATIVE_INIT_STAGE0_DATA_MARKER"
    if [ "$NATIVE_INIT_STAGE0_DATA_MARKER" = "1" ]; then
        echo "stage0_data_marker_path=$STAGE0_DATA_MARKER_PATH"
        echo "stage0_ramdisk_marker_path=$STAGE0_RAMDISK_MARKER_PATH"
        echo "stage0_data_marker_attempts=$STAGE0_DATA_MARKER_ATTEMPTS"
        echo "stage0_data_marker_interval_seconds=$STAGE0_DATA_MARKER_INTERVAL_SECONDS"
    fi
    echo "native_init_stage0_explicit_dev=$NATIVE_INIT_STAGE0_EXPLICIT_DEV"
    echo "native_init_stage0_load_vendor_modules=$NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES"
    echo "native_init_stage0_inspect_by_name=$NATIVE_INIT_STAGE0_INSPECT_BY_NAME"
    echo "native_init_stage0_storage_probe=$NATIVE_INIT_STAGE0_STORAGE_PROBE"
    echo "native_init_stage0_control_plane=$NATIVE_INIT_STAGE0_CONTROL_PLANE"
    echo "native_init_stage0_usb_control=$NATIVE_INIT_STAGE0_USB_CONTROL"
    echo "native_init_stage0_usb_control_bind=$NATIVE_INIT_STAGE0_USB_CONTROL_BIND"
    echo "native_init_stage0_usb_gadget_ncm=$NATIVE_INIT_STAGE0_USB_GADGET_NCM"
    echo "native_init_stage0_usb_gadget_hid=$NATIVE_INIT_STAGE0_USB_GADGET_HID"
    echo "native_init_stage0_usb_role_force=$NATIVE_INIT_STAGE0_USB_ROLE_FORCE"
    echo "native_init_stage0_usb_driver_diag=$NATIVE_INIT_STAGE0_USB_DRIVER_DIAG"
    echo "native_init_stage0_usb_driver_bind=$NATIVE_INIT_STAGE0_USB_DRIVER_BIND"
    echo "native_init_stage0_display_driver_diag=$NATIVE_INIT_STAGE0_DISPLAY_DRIVER_DIAG"
    echo "native_init_stage0_display_supplier_bind_diag=$NATIVE_INIT_STAGE0_DISPLAY_SUPPLIER_BIND_DIAG"
    echo "native_init_stage0_pre_keyboard_status=$NATIVE_INIT_STAGE0_PRE_KEYBOARD_STATUS"
    echo "stage0_usb_role_force_interval=$STAGE0_USB_ROLE_FORCE_INTERVAL"
    echo "native_init_stage0_payload=$NATIVE_INIT_STAGE0_PAYLOAD"
    if [ "$NATIVE_INIT_STAGE0_DRM_PRESENTER" = "1" ]; then
        echo "native_init_stage0_drm_presenter=1"
        echo "stage0_drm_presenter_binary=$STAGE0_DRM_PRESENTER_BINARY"
    fi
    echo "stage0_payload_source_dir=${STAGE0_PAYLOAD_SOURCE_DIR#$REPO_ROOT/}"
    echo "stage0_payload_tool_source=${STAGE0_PAYLOAD_TOOL_SOURCE#$REPO_ROOT/}"
    echo "stage0_payload_rc=${STAGE0_PAYLOAD_RC#$REPO_ROOT/}"
    echo "stock_kmi_audit_spec=${STOCK_KMI_AUDIT_SPEC:-}"
    echo "stock_kmi_build_mode=$STOCK_KMI_BUILD_MODE"
    echo "stock_kmi_runtime_manifest=${NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES:+$STOCK_KMI_RUNTIME_MANIFEST}"
    echo "stock_kmi_manifest_sha256=$STOCK_KMI_MANIFEST_SHA256"
    echo "stock_kmi_copy_plan=${NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES:+$STOCK_KMI_COPY_PLAN}"
    echo "stock_kmi_copy_plan_sha256=$STOCK_KMI_COPY_PLAN_SHA256"
    echo "stock_kmi_expected_copy_count=$STOCK_KMI_EXPECTED_COPY_COUNT"
    echo "stock_kmi_audit_report=${NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES:+$STOCK_KMI_AUDIT_REPORT}"
    echo "stock_kmi_stock_build=$STOCK_KMI_STOCK_BUILD"
    echo "stock_kmi_kernel_source_sha256=$STOCK_KMI_KERNEL_SOURCE_SHA256"
    echo "stock_kmi_boot_chain_sha256=$STOCK_KMI_BOOT_CHAIN_SHA256"
    echo "stock_kmi_stock_boot_image_sha256=$STOCK_KMI_STOCK_BOOT_IMAGE_SHA256"
    echo "stock_kmi_emergency_sink0=$STOCK_KMI_EMERGENCY_SINK0_KIND:$STOCK_KMI_EMERGENCY_SINK0_PATH"
    echo "stock_kmi_emergency_sink1=$STOCK_KMI_EMERGENCY_SINK1_KIND:$STOCK_KMI_EMERGENCY_SINK1_PATH"
    echo "stock_kmi_emergency_sink1_major=$STOCK_KMI_EMERGENCY_SINK1_MAJOR"
    echo "stock_kmi_emergency_sink1_minor=$STOCK_KMI_EMERGENCY_SINK1_MINOR"
    echo "stock_kmi_emergency_sink1_sysfs_identity_sha256=$STOCK_KMI_EMERGENCY_SINK1_SYSFS_IDENTITY_SHA256"
    echo "stock_kmi_emergency_sink1_provisioning_sha256=$STOCK_KMI_EMERGENCY_SINK1_PROVISIONING_SHA256"
    echo "stock_kmi_emergency_record_phys_addr=$STOCK_KMI_EMERGENCY_RECORD_PHYS_ADDR"
    echo "stock_kmi_emergency_record_region_size=$STOCK_KMI_EMERGENCY_RECORD_REGION_SIZE"
    echo "d6_rootfs_bundle_dir=${EXPOSE_D6_ROOTFS_BUNDLE_DIR:-}"
    echo "d6_rootfs_source_dir=${EXPOSE_D6_ROOTFS_SOURCE_DIR:-}"
    echo "stage0_control_seconds=$STAGE0_CONTROL_SECONDS"
    echo "stage0_payload_dispatch_delay_seconds=$STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS"
    echo "stage0_dwell_seconds=$STAGE0_DWELL_SECONDS"
    echo "aarch64_cc=$AARCH64_CC"
    printf 'aarch64_cflags='
    printf ' %q' "${AARCH64_CFLAGS[@]}"
    printf '\n'
} >"$NATIVE_INIT_BUILD_DIR/inputs.txt"

if [ "$NATIVE_INIT_STAGE0_PAYLOAD" = "1" ]; then
    echo "Building stage0 /expose-tool payload"
    declare -a PAYLOAD_CFLAGS=(
        -static
        -Os
        -s
        -Wall
        -Wextra
    )
    if [ "$NATIVE_INIT_STAGE0_PMSG_EVIDENCE" = "1" ]; then
        PAYLOAD_CFLAGS+=(-DEXPOSE_ENABLE_PMSG_EVIDENCE=1)
    fi

    "$AARCH64_CC" \
        "${PAYLOAD_CFLAGS[@]}" \
        -o "$STAGE0_PAYLOAD_TOOL_BINARY" \
        "$STAGE0_PAYLOAD_TOOL_SOURCE"

    file "$STAGE0_PAYLOAD_TOOL_BINARY" | tee "$STAGE0_PAYLOAD_BUILD_DIR/expose-tool.file.txt"
    if ! file "$STAGE0_PAYLOAD_TOOL_BINARY" | grep -q 'ARM aarch64'; then
        echo "ERROR: Stage0 payload tool is not an AArch64 binary: $STAGE0_PAYLOAD_TOOL_BINARY" >&2
        exit 1
    fi
    if ! file "$STAGE0_PAYLOAD_TOOL_BINARY" | grep -q 'statically linked'; then
        echo "ERROR: Stage0 payload tool is not statically linked: $STAGE0_PAYLOAD_TOOL_BINARY" >&2
        exit 1
    fi
    sha256sum "$STAGE0_PAYLOAD_TOOL_BINARY" >"$STAGE0_PAYLOAD_BUILD_DIR/expose-tool.sha256"

    install -m 0644 "$STAGE0_PAYLOAD_RC" "$STAGE0_PAYLOAD_RC_BUILD"
    sha256sum "$STAGE0_PAYLOAD_RC_BUILD" >"$STAGE0_PAYLOAD_BUILD_DIR/expose-rc.sha256"
    if [ "$NATIVE_INIT_STAGE0_DRM_PRESENTER" = "1" ]; then
        install -m 0755 "$STAGE0_DRM_PRESENTER_BINARY" "$STAGE0_DRM_PRESENTER_BUILD_BINARY"
        file "$STAGE0_DRM_PRESENTER_BUILD_BINARY" |
            tee "$STAGE0_PAYLOAD_BUILD_DIR/expose-drm-presenter.file.txt"
        if ! file "$STAGE0_DRM_PRESENTER_BUILD_BINARY" | grep -q 'ARM aarch64'; then
            echo "ERROR: Stage0 DRM presenter is not an AArch64 binary: $STAGE0_DRM_PRESENTER_BUILD_BINARY" >&2
            exit 1
        fi
        if ! file "$STAGE0_DRM_PRESENTER_BUILD_BINARY" | grep -q 'statically linked'; then
            echo "ERROR: Stage0 DRM presenter is not statically linked: $STAGE0_DRM_PRESENTER_BUILD_BINARY" >&2
            exit 1
        fi
        sha256sum "$STAGE0_DRM_PRESENTER_BUILD_BINARY" \
            >"$STAGE0_PAYLOAD_BUILD_DIR/expose-drm-presenter.sha256"
    fi
    {
        echo "stage0_payload_tool_source=${STAGE0_PAYLOAD_TOOL_SOURCE#$REPO_ROOT/}"
        echo "stage0_payload_rc_source=${STAGE0_PAYLOAD_RC#$REPO_ROOT/}"
        echo "stage0_payload_rc_build=$STAGE0_PAYLOAD_RC_BUILD"
        if [ "$NATIVE_INIT_STAGE0_DRM_PRESENTER" = "1" ]; then
            echo "stage0_drm_presenter_binary=$STAGE0_DRM_PRESENTER_BINARY"
            echo "stage0_drm_presenter_sha256=$(sha256sum "$STAGE0_DRM_PRESENTER_BUILD_BINARY" | awk '{ print $1 }')"
        fi
        printf 'payload_cflags='
        printf ' %q' "${PAYLOAD_CFLAGS[@]}"
        printf '\n'
    } >"$STAGE0_PAYLOAD_BUILD_DIR/inputs.txt"

    {
        echo "stage0_payload_manifest_version=1"
        echo "payload_source_dir=${STAGE0_PAYLOAD_SOURCE_DIR#$REPO_ROOT/}"
        printf 'payload_cflags='
        printf ' %q' "${PAYLOAD_CFLAGS[@]}"
        printf '\n'
        printf 'source_sha256 %s  %s\n' \
            "$(sha256sum "$STAGE0_PAYLOAD_TOOL_SOURCE" | awk '{ print $1 }')" \
            "${STAGE0_PAYLOAD_TOOL_SOURCE#$REPO_ROOT/}"
        printf 'source_sha256 %s  %s\n' \
            "$(sha256sum "$STAGE0_PAYLOAD_RC" | awk '{ print $1 }')" \
            "${STAGE0_PAYLOAD_RC#$REPO_ROOT/}"
        printf 'initramfs_file %s %s %s\n' \
            "0755" \
            "$(sha256sum "$STAGE0_PAYLOAD_TOOL_BINARY" | awk '{ print $1 }')" \
            "expose-tool"
        printf 'initramfs_file %s %s %s\n' \
            "0644" \
            "$(sha256sum "$STAGE0_PAYLOAD_RC_BUILD" | awk '{ print $1 }')" \
            "expose-rc"
        if [ "$NATIVE_INIT_STAGE0_DRM_PRESENTER" = "1" ]; then
            printf 'initramfs_file %s %s %s\n' \
                "0755" \
                "$(sha256sum "$STAGE0_DRM_PRESENTER_BUILD_BINARY" | awk '{ print $1 }')" \
                "expose-drm-presenter"
        fi
    } >"$STAGE0_PAYLOAD_MANIFEST"
fi

echo "Assembling built-in initramfs root: $INITRAMFS_ROOT"
rm -rf "$INITRAMFS_ROOT"
mkdir -p "$INITRAMFS_ROOT/dev" "$INITRAMFS_ROOT/proc" "$INITRAMFS_ROOT/sys"
install -m 0755 "$NATIVE_INIT_BINARY" "$INITRAMFS_ROOT/expose-init"
if [ "$NATIVE_INIT_STAGE0_DATA_MARKER" = "1" ]; then
    mkdir -p "$INITRAMFS_ROOT/system/etc/init" "$INITRAMFS_ROOT/debug_ramdisk"
    cat >"$INITRAMFS_ROOT/system/etc/init/expose-stage0-data-marker.rc" <<EOF
on property:sys.boot_completed=1
    copy $STAGE0_RAMDISK_MARKER_PATH $STAGE0_DATA_MARKER_PATH
    chown shell shell $STAGE0_DATA_MARKER_PATH
    chmod 0666 $STAGE0_DATA_MARKER_PATH
EOF
fi
if [ "$NATIVE_INIT_STAGE0_PAYLOAD" = "1" ]; then
    install -m 0755 "$STAGE0_PAYLOAD_TOOL_BINARY" "$INITRAMFS_ROOT/expose-tool"
    install -m 0644 "$STAGE0_PAYLOAD_RC_BUILD" "$INITRAMFS_ROOT/expose-rc"
    if [ "$NATIVE_INIT_STAGE0_DRM_PRESENTER" = "1" ]; then
        install -m 0755 "$STAGE0_DRM_PRESENTER_BUILD_BINARY" \
            "$INITRAMFS_ROOT/expose-drm-presenter"
    fi
fi
if [ "$NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES" = "1" ]; then
    # @ref LLP 0137#stock-kmi-kernel-module-contract — copy exactly the
    # compiler-attested union; a missing or changed artifact aborts packaging.
    install -m 0400 "$STOCK_KMI_RUNTIME_MANIFEST" \
        "$INITRAMFS_ROOT/expose-stock-kmi.manifest"
    install -d -m 0755 "$INITRAMFS_ROOT/lib/firmware"
    stock_kmi_copy_count=0
    while IFS=$'\t' read -r stock_kmi_kind stock_kmi_source \
            stock_kmi_runtime_path stock_kmi_sha256 ||
            [ -n "$stock_kmi_kind$stock_kmi_source$stock_kmi_runtime_path$stock_kmi_sha256" ]; do
        case "$stock_kmi_kind" in
            module)
                case "$stock_kmi_runtime_path" in
                    /lib/modules/stock-kmi/*) ;;
                    *)
                        echo "ERROR: module copy-plan path has the wrong store prefix: $stock_kmi_runtime_path" >&2
                        exit 1
                        ;;
                esac
                ;;
            firmware)
                case "$stock_kmi_runtime_path" in
                    /lib/firmware/*) ;;
                    *)
                        echo "ERROR: firmware copy-plan path has the wrong store prefix: $stock_kmi_runtime_path" >&2
                        exit 1
                        ;;
                esac
                ;;
            *)
                echo "ERROR: invalid stock-KMI copy-plan kind: $stock_kmi_kind" >&2
                exit 1
                ;;
        esac
        stock_kmi_destination="$INITRAMFS_ROOT/${stock_kmi_runtime_path#/}"
        if [ -L "$stock_kmi_source" ] ||
                [ "$(realpath "$stock_kmi_source")" != "$stock_kmi_source" ]; then
            echo "ERROR: stock-KMI source is no longer a canonical plain path: $stock_kmi_source" >&2
            exit 1
        fi
        require_file "$stock_kmi_source"
        stock_kmi_source_size="$(stat -c '%s' "$stock_kmi_source")"
        if [ "$stock_kmi_source_size" -gt "$STOCK_KMI_MAX_ARTIFACT_BYTES" ]; then
            echo "ERROR: stock-KMI source exceeds 128 MiB: $stock_kmi_source" >&2
            exit 1
        fi
        if [ "$(sha256sum "$stock_kmi_source" | awk '{ print $1 }')" != "$stock_kmi_sha256" ]; then
            echo "ERROR: stock-KMI source changed after audit: $stock_kmi_source" >&2
            exit 1
        fi
        mkdir -p "$(dirname "$stock_kmi_destination")"
        install -m 0400 "$stock_kmi_source" "$stock_kmi_destination"
        if [ "$(sha256sum "$stock_kmi_destination" | awk '{ print $1 }')" != "$stock_kmi_sha256" ]; then
            echo "ERROR: staged stock-KMI artifact digest mismatch: $stock_kmi_destination" >&2
            exit 1
        fi
        if [ "$(stat -c '%s' "$stock_kmi_destination")" -ne "$stock_kmi_source_size" ]; then
            echo "ERROR: staged stock-KMI artifact size mismatch: $stock_kmi_destination" >&2
            exit 1
        fi
        stock_kmi_copy_count=$((stock_kmi_copy_count + 1))
    done <"$STOCK_KMI_COPY_PLAN"
    if [ "$stock_kmi_copy_count" -ne "$STOCK_KMI_EXPECTED_COPY_COUNT" ]; then
        echo "ERROR: staged stock-KMI row count differs from the canonical manifest" >&2
        exit 1
    fi
    if [ "$(sha256sum "$STOCK_KMI_COPY_PLAN" | awk '{ print $1 }')" != "$STOCK_KMI_COPY_PLAN_SHA256" ] ||
            [ "$(sha256sum "$STOCK_KMI_RUNTIME_MANIFEST" | awk '{ print $1 }')" != "$STOCK_KMI_MANIFEST_SHA256" ]; then
        echo "ERROR: stock-KMI compiler output changed during initramfs staging" >&2
        exit 1
    fi
    find "$INITRAMFS_ROOT/lib/firmware" -type d -exec chmod 0555 {} +
    echo "Copied $stock_kmi_copy_count exact stock-KMI module/firmware artifacts"
fi
if [ -n "$EXPOSE_D6_ROOTFS_SOURCE_DIR" ]; then
    # @ref LLP 0120#s1-writable-persistent-rootfs - D6 metadata-rootfs
    # payloads are copied into the initramfs first, then stage0 copies them
    # into /expose-metadata/d6 only in an explicitly approved phone run.
    d6_rootfs_dest="$INITRAMFS_ROOT/expose-d6-rootfs"
    require_dir "$EXPOSE_D6_ROOTFS_SOURCE_DIR"
    if find "$EXPOSE_D6_ROOTFS_SOURCE_DIR" -type l -print -quit | grep -q .; then
        echo "ERROR: Refusing D6 rootfs source with symlinks: $EXPOSE_D6_ROOTFS_SOURCE_DIR" >&2
        exit 1
    fi
    rm -rf "$d6_rootfs_dest"
    mkdir -p "$d6_rootfs_dest"
    cp -a "$EXPOSE_D6_ROOTFS_SOURCE_DIR/." "$d6_rootfs_dest/"
    require_file "$d6_rootfs_dest/bin/busybox"
    require_file "$d6_rootfs_dest/init"
    {
        echo "d6_rootfs_manifest_version=1"
        echo "d6_rootfs_bundle_dir=${EXPOSE_D6_ROOTFS_BUNDLE_DIR:-}"
        echo "d6_rootfs_source_dir=$EXPOSE_D6_ROOTFS_SOURCE_DIR"
        echo "d6_rootfs_initramfs_dir=/expose-d6-rootfs"
        (
            cd "$d6_rootfs_dest"
            find . -type f | sort | while IFS= read -r path; do
                rel="${path#./}"
                mode="$(stat -c '%a' "$rel")"
                printf 'initramfs_file %s %s %s\n' \
                    "$mode" \
                    "$(sha256sum "$rel" | awk '{ print $1 }')" \
                    "/expose-d6-rootfs/$rel"
            done
        )
    } >"$OUTPUT_DIR/d6-rootfs-manifest.txt"
    echo "Copied D6 rootfs payload from: $EXPOSE_D6_ROOTFS_SOURCE_DIR"
fi

find "$INITRAMFS_ROOT" -maxdepth 3 -printf '%M %u %g %s %p -> %l\n' |
    sort >"$OUTPUT_DIR/initramfs-root-tree.txt"
sha256sum "$INITRAMFS_ROOT/expose-init" >"$OUTPUT_DIR/initramfs-expose-init.sha256"
if [ "$NATIVE_INIT_STAGE0_PAYLOAD" = "1" ]; then
    sha256sum "$INITRAMFS_ROOT/expose-tool" >"$OUTPUT_DIR/initramfs-expose-tool.sha256"
    sha256sum "$INITRAMFS_ROOT/expose-rc" >"$OUTPUT_DIR/initramfs-expose-rc.sha256"
    if [ "$NATIVE_INIT_STAGE0_DRM_PRESENTER" = "1" ]; then
        sha256sum "$INITRAMFS_ROOT/expose-drm-presenter" \
            >"$OUTPUT_DIR/initramfs-expose-drm-presenter.sha256"
    fi
fi
echo "Building source-kernel boot image"
LABEL="$LABEL" \
KERNEL_BASE_DIR="$KERNEL_BASE_DIR" \
KERNEL_COMMIT="$KERNEL_COMMIT" \
KERNEL_CONFIG="$KERNEL_CONFIG" \
ABI_SYMLIST="$ABI_SYMLIST" \
CLANG_DIR="$CLANG_DIR" \
SYSTEM_TRUSTED_KEYS="$SYSTEM_TRUSTED_KEYS" \
DISABLE_MODULE_SIG_PROTECT="$DISABLE_MODULE_SIG_PROTECT" \
REQUIRE_STOCK_KMI_HARDENING="$NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES" \
STOCK_KMI_EXPECTED_KERNEL_CONFIG_SHA256="$STOCK_KMI_EXPECTED_KERNEL_CONFIG_SHA256" \
STOCK_KMI_EXPECTED_KMI_SHA256="$STOCK_KMI_EXPECTED_KMI_SHA256" \
STOCK_KMI_EXPECTED_ABI_SHA256="$STOCK_KMI_EXPECTED_ABI_SHA256" \
STOCK_KMI_EXPECTED_COMPILER_SHA256="$STOCK_KMI_EXPECTED_COMPILER_SHA256" \
STOCK_KMI_EXPECTED_MODULE_SIGNING_CERT_SHA256="$STOCK_KMI_MODULE_SIGNING_CERT_SHA256" \
STOCK_KMI_EXPECTED_KERNEL_SOURCE_SHA256="$STOCK_KMI_KERNEL_SOURCE_SHA256" \
STOCK_KMI_EXPECTED_STOCK_BOOT_SHA256="$STOCK_KMI_STOCK_BOOT_IMAGE_SHA256" \
STOCK_KMI_EMERGENCY_SINK1_KIND="$STOCK_KMI_EMERGENCY_SINK1_KIND" \
STOCK_KMI_EMERGENCY_SINK1_PATH="$STOCK_KMI_EMERGENCY_SINK1_PATH" \
STOCK_KMI_EMERGENCY_SINK1_MAJOR="$STOCK_KMI_EMERGENCY_SINK1_MAJOR" \
STOCK_KMI_EMERGENCY_SINK1_MINOR="$STOCK_KMI_EMERGENCY_SINK1_MINOR" \
STOCK_KMI_EMERGENCY_SINK1_PROVISIONING_SHA256="$STOCK_KMI_EMERGENCY_SINK1_PROVISIONING_SHA256" \
STOCK_KMI_EMERGENCY_RECORD_PHYS_ADDR="$STOCK_KMI_EMERGENCY_RECORD_PHYS_ADDR" \
STOCK_KMI_EMERGENCY_RECORD_REGION_SIZE="$STOCK_KMI_EMERGENCY_RECORD_REGION_SIZE" \
KBUILD_BUILD_USER="$KBUILD_BUILD_USER" \
KBUILD_BUILD_HOST="$KBUILD_BUILD_HOST" \
KBUILD_BUILD_TIMESTAMP="$KBUILD_BUILD_TIMESTAMP" \
BUILTIN_INITRAMFS_DIR="$INITRAMFS_ROOT" \
BOOT_CMDLINE_APPEND="$BOOT_CMDLINE_APPEND" \
"$SCRIPT_DIR/build-nothing-phone-source-kernel-boot-probe.sh" \
    "$STOCK_BOOT_IMAGE" \
    "$OUTPUT_DIR"

echo
echo "Created built-in initramfs boot probe:"
echo "  label=$LABEL"
echo "  probe_tag=$PROBE_TAG"
echo "  output_dir=$OUTPUT_DIR"
echo "  boot_img=$OUTPUT_DIR/boot.img"
echo "  native_init=$NATIVE_INIT_BINARY"
if [ "$NATIVE_INIT_STAGE0_PAYLOAD" = "1" ]; then
    echo "  payload_tool=$STAGE0_PAYLOAD_TOOL_BINARY"
    echo "  payload_rc=$STAGE0_PAYLOAD_RC_BUILD"
    echo "  payload_manifest=$STAGE0_PAYLOAD_MANIFEST"
    if [ "$NATIVE_INIT_STAGE0_DRM_PRESENTER" = "1" ]; then
        echo "  drm_presenter=$STAGE0_DRM_PRESENTER_BUILD_BINARY"
    fi
fi
echo "  initramfs_root=$INITRAMFS_ROOT"
