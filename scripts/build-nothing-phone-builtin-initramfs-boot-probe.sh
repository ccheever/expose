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
  STAGE0_CONTROL_SECONDS   Control-loop duration. Defaults to 8.
  STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS
                            Optional pre-payload USB-control settle window. Defaults to 0.
  VENDOR_MODULES_DIR        Stock vendor ramdisk /lib/modules directory.
  VENDOR_MODULE_LOAD_LIST   Module load list to embed. Defaults to VENDOR_MODULES_DIR/modules.load.
  VENDOR_MODULE_EXPAND_DEPS Set to 1 to embed a modules.dep-expanded dependency-first load list.
  VENDOR_MODULE_EXTRA_LOAD_ENTRIES
                            Optional newline-separated module requests appended before dependency expansion.
  EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE
                            Optional newline-separated list of non-vendor .ko paths to copy into the initramfs.
  EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR
                            Directory containing modules listed by EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE.
  EXPOSE_INIT_EXTRA_MODULE_BASE_DIR
                            Absolute initramfs path for extra modules. Defaults to /expose-extra-modules.
  EXPOSE_INIT_EXTRA_MODULE_LOAD_ENTRIES
                            Optional newline-separated load entries for extra modules, appended after vendor modules.
  EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE
                            Optional newline-separated list of firmware blobs to copy into the initramfs.
  EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE_DIR
                            Directory containing files listed by EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE.
  EXPOSE_INIT_EXTRA_FIRMWARE_BASE_DIR
                            Absolute initramfs path for extra firmware. Defaults to /lib/firmware.
  EXPOSE_D6_ROOTFS_BUNDLE_DIR
                            Optional host-side D6 rootfs bundle to embed at
                            /expose-d6-rootfs. Accepts a bundle root containing
                            payload/d6 or a direct d6 directory.
  EXPOSE_D6_ROOTFS_SOURCE_DIR
                            Optional direct source directory for /expose-d6-rootfs.
                            Mutually exclusive with EXPOSE_D6_ROOTFS_BUNDLE_DIR.
  STAGE0_MODULE_LOAD_PASSES  Module load-list retry passes. Defaults to 4.
  STAGE0_DWELL_SECONDS      Dwell/poll duration. Defaults to 20 for no-handoff stage0, 3 for handoff stage0, and 10 for poll handoff.
  KERNEL_BASE_DIR          Android common kernel checkout.
  KERNEL_CONFIG            Seed kernel .config.
  ABI_SYMLIST              abi_symbollist.raw copied beside .config.
  CLANG_DIR                Android clang prebuilt root for kernel build.
  SYSTEM_TRUSTED_KEYS      Optional stock module-signing PEM.
  DISABLE_MODULE_SIG_PROTECT Defaults to 1 for the diagnostic silver lane.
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

normalize_module_list() {
    awk '
        {
            sub(/#.*/, "")
            gsub(/^[ \t]+|[ \t]+$/, "")
            if ($0 != "") {
                sub(/^\/lib\/modules\//, "")
                print
            }
        }
    ' "$1"
}

expand_module_load_list() {
    local request_list="$1"
    local modules_dep="$2"
    local output_list="$3"

    # @ref LLP 0120#d3-display-up-per-lane - dependency expansion must preserve msm_drm's DSI panel module parameter.
    awk '
        function trim(value) {
            sub(/#.*/, "", value)
            gsub(/^[ \t]+|[ \t]+$/, "", value)
            return value
        }

        function normalize(value) {
            value = trim(value)
            sub(/^\/lib\/modules\//, "", value)
            sub(/^\.\//, "", value)
            return value
        }

        function module_name(value, parts) {
            value = normalize(value)
            split(value, parts, /[ \t]+/)
            return parts[1]
        }

        function module_options(value, copy) {
            copy = normalize(value)
            if (copy !~ /[ \t]/) {
                return ""
            }
            sub(/^[^ \t]+[ \t]*/, "", copy)
            return copy
        }

        function visit(module, dep_count, i, dep, dep_parts) {
            module = module_name(module)
            if (module == "" || state[module] == 2) {
                return
            }
            if (state[module] == 1) {
                return
            }

            state[module] = 1
            dep_count = split(deps[module], dep_parts, " ")
            for (i = 1; i <= dep_count; i++) {
                dep = normalize(dep_parts[i])
                if (dep != "") {
                    visit(dep)
                }
            }
            state[module] = 2
            if (request_options[module] != "") {
                print module " " request_options[module]
            } else {
                print module
            }
        }

        FNR == NR {
            entry = normalize($0)
            module = module_name(entry)
            if (module != "") {
                requests[++request_count] = module
                request_options[module] = module_options(entry)
            }
            next
        }

        {
            line = $0
            sub(/#.*/, "", line)
            colon = index(line, ":")
            if (colon == 0) {
                next
            }

            module = module_name(substr(line, 1, colon - 1))
            dep_line = substr(line, colon + 1)
            dep_count = split(dep_line, raw_deps, /[ \t]+/)
            dep_list = ""
            for (i = 1; i <= dep_count; i++) {
                dep = module_name(raw_deps[i])
                if (dep != "") {
                    dep_list = dep_list " " dep
                }
            }
            deps[module] = dep_list
        }

        END {
            for (i = 1; i <= request_count; i++) {
                visit(requests[i])
            }
        }
    ' "$request_list" "$modules_dep" >"$output_list"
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
require_command cp
require_command find
require_command install
require_command ln
require_command mkdir
require_command realpath
require_command rm
require_command sha256sum
require_command stat

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
LABEL="${LABEL:-bootimg-builtin-native-initramfs-001-silver}"
PROBE_TAG="${PROBE_TAG:-builtin-native-initramfs-001}"
STOCK_BOOT_IMAGE="${STOCK_BOOT_IMAGE:-$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/image-boot/boot.img}"
OUTPUT_DIR="${OUTPUT_DIR:-$EXPOSE_BUILD_ROOT/probes/nothing-4a-pro/$LABEL}"
INITRAMFS_ROOT="${INITRAMFS_ROOT:-$EXPOSE_BUILD_ROOT/initramfs/nothing-$LABEL/root}"
AARCH64_CC="${AARCH64_CC:-aarch64-linux-gnu-gcc}"
NATIVE_INIT_SOURCE="${NATIVE_INIT_SOURCE:-$REPO_ROOT/src/phase0/nothing-builtin-init/expose-init.c}"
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
STAGE0_CONTROL_SECONDS="${STAGE0_CONTROL_SECONDS:-8}"
STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS="${STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS:-0}"
STAGE0_PAYLOAD_SOURCE_DIR="$REPO_ROOT/src/phase0/nothing-builtin-init/payload"
STAGE0_PAYLOAD_TOOL_SOURCE="$STAGE0_PAYLOAD_SOURCE_DIR/expose-tool.c"
STAGE0_PAYLOAD_RC="${STAGE0_PAYLOAD_RC:-$STAGE0_PAYLOAD_SOURCE_DIR/expose-rc}"
STAGE0_MODULE_LOAD_PASSES="${STAGE0_MODULE_LOAD_PASSES:-4}"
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
if [ "$NATIVE_INIT_STAGE0_POLL_NO_HANDOFF" = "1" ] && [ "$NATIVE_INIT_STAGE0_PAYLOAD" != "1" ]; then
    echo "ERROR: NATIVE_INIT_STAGE0_POLL_NO_HANDOFF requires NATIVE_INIT_STAGE0_PAYLOAD=1" >&2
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
VENDOR_MODULES_DIR="${VENDOR_MODULES_DIR:-$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/unpacked/_peek_vendor/lib/modules}"
VENDOR_MODULE_LOAD_LIST="${VENDOR_MODULE_LOAD_LIST:-$VENDOR_MODULES_DIR/modules.load}"
VENDOR_MODULE_EXPAND_DEPS="${VENDOR_MODULE_EXPAND_DEPS:-0}"
VENDOR_MODULE_EXTRA_LOAD_ENTRIES="${VENDOR_MODULE_EXTRA_LOAD_ENTRIES:-}"
EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE="${EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE:-}"
EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR="${EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR:-}"
EXPOSE_INIT_EXTRA_MODULE_BASE_DIR="${EXPOSE_INIT_EXTRA_MODULE_BASE_DIR:-}"
EXPOSE_INIT_EXTRA_MODULE_LOAD_ENTRIES="${EXPOSE_INIT_EXTRA_MODULE_LOAD_ENTRIES:-}"
EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE="${EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE:-}"
EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE_DIR="${EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE_DIR:-}"
EXPOSE_INIT_EXTRA_FIRMWARE_BASE_DIR="${EXPOSE_INIT_EXTRA_FIRMWARE_BASE_DIR:-}"
EXPOSE_D6_ROOTFS_BUNDLE_DIR="${EXPOSE_D6_ROOTFS_BUNDLE_DIR:-}"
EXPOSE_D6_ROOTFS_SOURCE_DIR="${EXPOSE_D6_ROOTFS_SOURCE_DIR:-}"
KERNEL_COMMIT="${KERNEL_COMMIT:-3637f4904cf55eb3e7eccb9d747d754a4e199740}"
KERNEL_CONFIG="${KERNEL_CONFIG:-$EXPOSE_BUILD_ROOT/kernel/out/android-common-6.6-2025-07_r10-bootimg-buildhost-marker-001/.config}"
ABI_SYMLIST="${ABI_SYMLIST:-$EXPOSE_BUILD_ROOT/kernel/out/android-common-6.6-2025-07_r10-bootimg-buildhost-marker-001/abi_symbollist.raw}"
CLANG_DIR="${CLANG_DIR:-$EXPOSE_BUILD_ROOT/prebuilts/clang/host/linux-x86/clang-prebuilts-11368308/clang-r510928}"
SYSTEM_TRUSTED_KEYS="${SYSTEM_TRUSTED_KEYS:-$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/module-signing-certs/from-stock-kernel/cert-00-020a9b00.pem}"
DISABLE_MODULE_SIG_PROTECT="${DISABLE_MODULE_SIG_PROTECT:-1}"
KBUILD_BUILD_USER="${KBUILD_BUILD_USER:-kleaf}"
KBUILD_BUILD_HOST="${KBUILD_BUILD_HOST:-expose-builtin-native}"
KBUILD_BUILD_TIMESTAMP="${KBUILD_BUILD_TIMESTAMP:-Sat Aug 16 00:04:49 UTC 2025}"
BOOT_CMDLINE_APPEND="${BOOT_CMDLINE_APPEND:-rdinit=/expose-init init=/expose-init expose.probe=$PROBE_TAG panic=30}"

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
    require_dir "$VENDOR_MODULES_DIR"
    require_file "$VENDOR_MODULE_LOAD_LIST"
    if [ "$VENDOR_MODULE_EXPAND_DEPS" = "1" ]; then
        require_file "$VENDOR_MODULES_DIR/modules.dep"
    fi
fi
if [ -n "$EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE" ] || [ -n "$EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR" ]; then
    if [ "$NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES" != "1" ]; then
        echo "ERROR: EXPOSE_INIT_EXTRA_MODULE_* requires NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES=1" >&2
        exit 1
    fi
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
fi
if [ -n "$EXPOSE_D6_ROOTFS_BUNDLE_DIR" ] && [ -n "$EXPOSE_D6_ROOTFS_SOURCE_DIR" ]; then
    echo "ERROR: Set only one of EXPOSE_D6_ROOTFS_BUNDLE_DIR or EXPOSE_D6_ROOTFS_SOURCE_DIR." >&2
    exit 1
fi

EXPOSE_BUILD_ROOT="$(realpath "$EXPOSE_BUILD_ROOT")"
OUTPUT_DIR="$(realpath -m "$OUTPUT_DIR")"
INITRAMFS_ROOT="$(realpath -m "$INITRAMFS_ROOT")"
if [ "$NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES" = "1" ]; then
    VENDOR_MODULES_DIR="$(realpath "$VENDOR_MODULES_DIR")"
    VENDOR_MODULE_LOAD_LIST="$(realpath "$VENDOR_MODULE_LOAD_LIST")"
fi
if [ -n "$EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE" ]; then
    EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE="$(
        cd "$(dirname "$EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE")" &&
            printf '%s/%s\n' "$(pwd)" "$(basename "$EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE")"
    )"
    EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR="$(
        cd "$EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR" &&
            pwd
    )"
fi
if [ -n "$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE" ]; then
    EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE="$(
        cd "$(dirname "$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE")" &&
            printf '%s/%s\n' "$(pwd)" "$(basename "$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE")"
    )"
    EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE_DIR="$(
        cd "$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE_DIR" &&
            pwd
    )"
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

case "$INITRAMFS_ROOT" in
    "$EXPOSE_BUILD_ROOT"/initramfs/*/root)
        ;;
    *)
        echo "ERROR: Refusing to recreate INITRAMFS_ROOT outside $EXPOSE_BUILD_ROOT/initramfs/*/root: $INITRAMFS_ROOT" >&2
        exit 1
        ;;
esac

mkdir -p "$OUTPUT_DIR" "$NATIVE_INIT_BUILD_DIR" "$STAGE0_PAYLOAD_BUILD_DIR"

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
    AARCH64_CFLAGS+=(-DEXPOSE_ENABLE_STAGE0_LOAD_VENDOR_MODULES=1 "-DEXPOSE_MODULE_LOAD_PASSES=$STAGE0_MODULE_LOAD_PASSES")
    if [ -n "$EXPOSE_INIT_EXTRA_MODULE_BASE_DIR" ]; then
        AARCH64_CFLAGS+=("-DEXPOSE_EXTRA_MODULE_BASE_DIR=\"$EXPOSE_INIT_EXTRA_MODULE_BASE_DIR\"")
    fi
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

"$AARCH64_CC" \
    "${AARCH64_CFLAGS[@]}" \
    -o "$NATIVE_INIT_BINARY" \
    "$NATIVE_INIT_SOURCE"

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
    echo "stage0_payload_source_dir=${STAGE0_PAYLOAD_SOURCE_DIR#$REPO_ROOT/}"
    echo "stage0_payload_tool_source=${STAGE0_PAYLOAD_TOOL_SOURCE#$REPO_ROOT/}"
    echo "stage0_payload_rc=${STAGE0_PAYLOAD_RC#$REPO_ROOT/}"
    echo "vendor_modules_dir=$VENDOR_MODULES_DIR"
    echo "vendor_module_load_list=$VENDOR_MODULE_LOAD_LIST"
    echo "vendor_module_expand_deps=$VENDOR_MODULE_EXPAND_DEPS"
    if [ -n "$VENDOR_MODULE_EXTRA_LOAD_ENTRIES" ]; then
        echo "vendor_module_extra_load_entries_begin"
        printf '%s\n' "$VENDOR_MODULE_EXTRA_LOAD_ENTRIES"
        echo "vendor_module_extra_load_entries_end"
    fi
    echo "extra_module_copy_source=${EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE:-}"
    echo "extra_module_source_dir=${EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR:-}"
    echo "extra_module_base_dir=${EXPOSE_INIT_EXTRA_MODULE_BASE_DIR:-}"
    if [ -n "$EXPOSE_INIT_EXTRA_MODULE_LOAD_ENTRIES" ]; then
        echo "extra_module_load_entries_begin"
        printf '%s\n' "$EXPOSE_INIT_EXTRA_MODULE_LOAD_ENTRIES"
        echo "extra_module_load_entries_end"
    fi
    echo "extra_firmware_source=${EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE:-}"
    echo "extra_firmware_source_dir=${EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE_DIR:-}"
    echo "extra_firmware_base_dir=${EXPOSE_INIT_EXTRA_FIRMWARE_BASE_DIR:-}"
    echo "d6_rootfs_bundle_dir=${EXPOSE_D6_ROOTFS_BUNDLE_DIR:-}"
    echo "d6_rootfs_source_dir=${EXPOSE_D6_ROOTFS_SOURCE_DIR:-}"
    echo "stage0_module_load_passes=$STAGE0_MODULE_LOAD_PASSES"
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
    {
        echo "stage0_payload_tool_source=${STAGE0_PAYLOAD_TOOL_SOURCE#$REPO_ROOT/}"
        echo "stage0_payload_rc_source=${STAGE0_PAYLOAD_RC#$REPO_ROOT/}"
        echo "stage0_payload_rc_build=$STAGE0_PAYLOAD_RC_BUILD"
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
fi
if [ "$NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES" = "1" ]; then
    MODULE_LOAD_OUTPUT="$INITRAMFS_ROOT/expose-modules.load"
    MODULE_LOAD_SOURCE="$VENDOR_MODULE_LOAD_LIST"
    MODULE_LOAD_REQUEST="$VENDOR_MODULE_LOAD_LIST"
    MODULE_MANIFEST="$OUTPUT_DIR/vendor-module-manifest.txt"
    MODULE_HASHES="$OUTPUT_DIR/vendor-module-hashes.sha256"
    module_count=0

    echo "Copying vendor modules from: $VENDOR_MODULES_DIR"
    mkdir -p "$INITRAMFS_ROOT/lib/modules"
    : >"$MODULE_LOAD_OUTPUT"
    : >"$MODULE_MANIFEST"
    : >"$MODULE_HASHES"

    if [ -n "$VENDOR_MODULE_EXTRA_LOAD_ENTRIES" ]; then
        MODULE_LOAD_REQUEST="$OUTPUT_DIR/vendor-module-load-request.txt"
        normalize_module_list "$VENDOR_MODULE_LOAD_LIST" >"$MODULE_LOAD_REQUEST"
        printf '%s\n' "$VENDOR_MODULE_EXTRA_LOAD_ENTRIES" |
            awk '
                {
                    sub(/#.*/, "")
                    gsub(/^[ \t]+|[ \t]+$/, "")
                    if ($0 != "") {
                        sub(/^\/lib\/modules\//, "")
                        print
                    }
                }
            ' >>"$MODULE_LOAD_REQUEST"
        echo "Appended extra vendor module requests to: $MODULE_LOAD_REQUEST"
    fi

    if [ "$VENDOR_MODULE_EXPAND_DEPS" = "1" ]; then
        MODULE_LOAD_SOURCE="$OUTPUT_DIR/vendor-module-load-expanded.txt"
        expand_module_load_list "$MODULE_LOAD_REQUEST" "$VENDOR_MODULES_DIR/modules.dep" "$MODULE_LOAD_SOURCE"
        original_count="$(normalize_module_list "$MODULE_LOAD_REQUEST" | awk 'END { print NR + 0 }')"
        expanded_count="$(awk 'END { print NR + 0 }' "$MODULE_LOAD_SOURCE")"
        echo "Expanded vendor module load list: $original_count -> $expanded_count entries"
    else
        MODULE_LOAD_SOURCE="$MODULE_LOAD_REQUEST"
    fi

    while IFS= read -r module_entry; do
        module_rel="${module_entry%%[[:space:]]*}"
        case "$module_rel" in
            ""|/*|*..*)
                echo "ERROR: Unsafe module path in $MODULE_LOAD_SOURCE: $module_entry" >&2
                exit 1
                ;;
        esac

        module_src="$VENDOR_MODULES_DIR/$module_rel"
        if [ ! -f "$module_src" ] &&
                [ -n "$EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR" ] &&
                [ "${EXPOSE_INIT_EXTRA_MODULE_BASE_DIR%/}" = "/lib/modules" ]; then
            extra_ordered_module_src="$EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR/$module_rel"
            if [ -f "$extra_ordered_module_src" ]; then
                # @ref LLP 0128#candidate-payload-rule - vendor_dlkm closure
                # probes need extra modules loaded at the dependency-expanded
                # request position, not merely copied into the initramfs.
                module_src="$extra_ordered_module_src"
            fi
        fi
        module_dst="$INITRAMFS_ROOT/lib/modules/$module_rel"
        if [ ! -f "$module_src" ]; then
            # Vendor's modules.dep references some .ko files that aren't actually packaged in the partition (e.g. pcie-pdc.ko, qcom_glink_spss.ko on Nothing Phone 4a Pro). Skip them with a warning so dep-expanded builds proceed; modules genuinely required at runtime will surface as load failures during stage0.
            echo "WARN: skipping missing vendor module: $module_src" >&2
            continue
        fi
        mkdir -p "$(dirname "$module_dst")"
        install -m 0644 "$module_src" "$module_dst"
        echo "$module_entry" >>"$MODULE_LOAD_OUTPUT"
        sha256sum "$module_src" >>"$MODULE_HASHES"
        printf '%s -> %s\n' "$module_src" "$module_dst" >>"$MODULE_MANIFEST"
        module_count=$((module_count + 1))
    done < <(normalize_module_list "$MODULE_LOAD_SOURCE")

    for module_metadata in modules.dep modules.softdep modules.alias modules.blocklist modules.load; do
        if [ -f "$VENDOR_MODULES_DIR/$module_metadata" ]; then
            install -m 0644 "$VENDOR_MODULES_DIR/$module_metadata" "$INITRAMFS_ROOT/lib/modules/$module_metadata"
        fi
    done

    if [ -n "$EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE" ]; then
        extra_module_base="${EXPOSE_INIT_EXTRA_MODULE_BASE_DIR#/}"
        extra_module_dest="$INITRAMFS_ROOT/$extra_module_base"
        extra_module_count=0
        mkdir -p "$extra_module_dest"
        while IFS= read -r module_entry || [ -n "$module_entry" ]; do
            module_rel="${module_entry%%[[:space:]]*}"
            case "$module_rel" in
                ""|\#*) continue ;;
                /*|*..*)
                    echo "ERROR: Unsafe extra module path in $EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE: $module_entry" >&2
                    exit 1
                    ;;
            esac
            module_src="$EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR/$module_rel"
            module_dst="$extra_module_dest/$module_rel"
            require_file "$module_src"
            mkdir -p "$(dirname "$module_dst")"
            install -m 0644 "$module_src" "$module_dst"
            sha256sum "$module_src" >>"$MODULE_HASHES"
            printf '%s -> %s\n' "$module_src" "$module_dst" >>"$MODULE_MANIFEST"
            extra_module_count=$((extra_module_count + 1))
        done <"$EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE"

        if [ -n "$EXPOSE_INIT_EXTRA_MODULE_LOAD_ENTRIES" ]; then
            printf '%s\n' "$EXPOSE_INIT_EXTRA_MODULE_LOAD_ENTRIES" |
                awk -v base="${EXPOSE_INIT_EXTRA_MODULE_BASE_DIR%/}/" '
                    {
                        sub(/#.*/, "")
                        gsub(/^[ \t]+|[ \t]+$/, "")
                        if ($0 != "") {
                            if (index($0, base) == 1) {
                                $0 = substr($0, length(base) + 1)
                            }
                            print
                        }
                    }
                ' >>"$MODULE_LOAD_OUTPUT"
        else
            normalize_module_list "$EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE" >>"$MODULE_LOAD_OUTPUT"
        fi
        echo "Copied $extra_module_count extra module load entries"
    fi

    echo "Copied $module_count vendor module load entries"
fi
if [ -n "$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE" ]; then
    # @ref LLP 0128#candidate-payload-rule - stage exact remoteproc firmware for one bounded readiness test.
    extra_firmware_base="${EXPOSE_INIT_EXTRA_FIRMWARE_BASE_DIR#/}"
    extra_firmware_dest="$INITRAMFS_ROOT/$extra_firmware_base"
    extra_firmware_count=0
    mkdir -p "$extra_firmware_dest"
    while IFS= read -r firmware_entry || [ -n "$firmware_entry" ]; do
        firmware_rel="${firmware_entry%%[[:space:]]*}"
        case "$firmware_rel" in
            ""|\#*) continue ;;
            /*|*..*)
                echo "ERROR: Unsafe extra firmware path in $EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE: $firmware_entry" >&2
                exit 1
                ;;
        esac
        firmware_src="$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE_DIR/$firmware_rel"
        firmware_dst="$extra_firmware_dest/$firmware_rel"
        require_file "$firmware_src"
        mkdir -p "$(dirname "$firmware_dst")"
        install -m 0644 "$firmware_src" "$firmware_dst"
        extra_firmware_count=$((extra_firmware_count + 1))
    done <"$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE"
    echo "Copied $extra_firmware_count extra firmware entries"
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
fi
if [ "$NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES" = "1" ] && [ -n "$EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE" ]; then
    {
        echo "extra_module_manifest_version=1"
        echo "extra_module_copy_source=$EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE"
        echo "extra_module_source_dir=$EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR"
        echo "extra_module_base_dir=$EXPOSE_INIT_EXTRA_MODULE_BASE_DIR"
        if [ -n "$EXPOSE_INIT_EXTRA_MODULE_LOAD_ENTRIES" ]; then
            echo "extra_module_load_entries_begin"
            printf '%s\n' "$EXPOSE_INIT_EXTRA_MODULE_LOAD_ENTRIES"
            echo "extra_module_load_entries_end"
        fi
        while IFS= read -r module_entry || [ -n "$module_entry" ]; do
            module_rel="${module_entry%%[[:space:]]*}"
            case "$module_rel" in
                ""|\#*) continue ;;
            esac
            printf 'source_sha256 %s  %s\n' \
                "$(sha256sum "$EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR/$module_rel" | awk '{ print $1 }')" \
                "$module_rel"
        done <"$EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE"
    } >"$OUTPUT_DIR/extra-module-manifest.txt"
fi
if [ -n "$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE" ]; then
    {
        echo "extra_firmware_manifest_version=1"
        echo "extra_firmware_source=$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE"
        echo "extra_firmware_source_dir=$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE_DIR"
        echo "extra_firmware_base_dir=$EXPOSE_INIT_EXTRA_FIRMWARE_BASE_DIR"
        while IFS= read -r firmware_entry || [ -n "$firmware_entry" ]; do
            firmware_rel="${firmware_entry%%[[:space:]]*}"
            case "$firmware_rel" in
                ""|\#*) continue ;;
            esac
            printf 'source_sha256 %s  %s\n' \
                "$(sha256sum "$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE_DIR/$firmware_rel" | awk '{ print $1 }')" \
                "$firmware_rel"
            printf 'initramfs_file %s %s  %s\n' \
                "0644" \
                "$(sha256sum "$INITRAMFS_ROOT/${EXPOSE_INIT_EXTRA_FIRMWARE_BASE_DIR#/}/$firmware_rel" | awk '{ print $1 }')" \
                "${EXPOSE_INIT_EXTRA_FIRMWARE_BASE_DIR%/}/$firmware_rel"
        done <"$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE"
    } >"$OUTPUT_DIR/extra-firmware-manifest.txt"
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
fi
echo "  initramfs_root=$INITRAMFS_ROOT"
