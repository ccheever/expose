#!/bin/bash
# Expose OS - guarded P-MUSTANG stock USB oracle capture
# @ref LLP 0134#p-mustang - Porcelain is controlled evidence; stock USB captures must stay read-only and claim-gated.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/capture-p-mustang-stock-usb-oracle.sh [--execute]

Default behavior is a dry-run gate check. Execution captures read-only stock
Android USB/Type-C/module/bind state from Porcelain and requires current
P-MUSTANG board claims plus shared filesystem locks before any adb command.

This script does not reboot, flash, fastboot, write sysfs, change roles, write
metadata/userdata, or change the USB topology.

Before execution, the board must claim:
  build-machine-adb-server, build-machine-usb-p-mustang

Before execution, local filesystem locks must claim:
  build-machine-adb-server, build-machine-usb-p-mustang

Environment:
  ANDROID_SERIAL             Defaults to 58160DLCQ001ZL.
  EXPECTED_ADB_PRODUCT       Defaults to mustang.
  EXPECTED_BUILD_FINGERPRINT Defaults to stock CP1A.260405.005 mustang.
  EXPOSE_BUILD_ROOT          Defaults to $HOME/expose-build.
  BOARD_FILE                 Defaults to docs/d6-fleet/board.md.
  LOCK_ROOT                  Defaults to $HOME/.expose/d6-fleet/locks.
  ADB_TIMEOUT_SECONDS        Defaults to 25.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
BOARD_FILE="${BOARD_FILE:-$REPO_ROOT/docs/d6-fleet/board.md}"
LOCK_ROOT="${LOCK_ROOT:-$HOME/.expose/d6-fleet/locks}"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/stock-state"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
RUN_ID="$STAMP-p-mustang-stock-usb-oracle"
OUTPUT_DIR="$OUTPUT_ROOT/$RUN_ID"
SUMMARY_FILE="$OUTPUT_DIR/summary.txt"
EXECUTE=no
ADB_SERIAL="${ANDROID_SERIAL:-58160DLCQ001ZL}"
EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-mustang}"
EXPECTED_BUILD_FINGERPRINT="${EXPECTED_BUILD_FINGERPRINT:-google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys}"
ADB_TIMEOUT_SECONDS="${ADB_TIMEOUT_SECONDS:-25}"

while [ "$#" -gt 0 ]; do
    case "$1" in
        --execute)
            EXECUTE=yes
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "ERROR: Unknown argument: $1" >&2
            usage
            exit 2
            ;;
    esac
done

case "$ADB_TIMEOUT_SECONDS" in
    ''|*[!0-9]*)
        echo "ERROR: ADB_TIMEOUT_SECONDS must be a non-negative integer." >&2
        exit 2
        ;;
esac

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

summary_set() {
    printf '%s=%s\n' "$1" "$2" >>"$SUMMARY_FILE"
}

trim() {
    awk '{$1=$1; print}'
}

sha256_file() {
    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum "$1" | awk '{ print $1 }'
    elif command -v shasum >/dev/null 2>&1; then
        shasum -a 256 "$1" | awk '{ print $1 }'
    else
        echo "ERROR: Missing required command: sha256sum or shasum." >&2
        exit 1
    fi
}

sha256_manifest() {
    if command -v sha256sum >/dev/null 2>&1; then
        find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum
    else
        find . -type f ! -name SHA256SUMS -print | LC_ALL=C sort | while IFS= read -r path; do
            shasum -a 256 "$path"
        done
    fi
}

parse_utc_epoch() {
    local timestamp="$1"

    date -u -d "$timestamp" +%s 2>/dev/null && return 0
    date -u -j -f "%Y-%m-%dT%H:%M:%SZ" "$timestamp" +%s 2>/dev/null && return 0
    return 1
}

board_claim_lane() {
    local resource="$1"

    awk -F'|' -v resource="$resource" '
        function trim_value(value) {
            gsub(/^[[:space:]]+|[[:space:]]+$/, "", value)
            return value
        }
        trim_value($2) == resource {
            print trim_value($4)
            exit
        }
    ' "$BOARD_FILE"
}

board_claim_expires() {
    local resource="$1"

    awk -F'|' -v resource="$resource" '
        function trim_value(value) {
            gsub(/^[[:space:]]+|[[:space:]]+$/, "", value)
            return value
        }
        trim_value($2) == resource {
            print trim_value($6)
            exit
        }
    ' "$BOARD_FILE"
}

lock_claim_lane() {
    local resource="$1"
    local owner_file="$LOCK_ROOT/$resource.lock/owner"

    awk -F= '$1 == "lane" { print $2; exit }' "$owner_file" 2>/dev/null | trim
}

record_board_claim() {
    local resource="$1"
    local lane="missing"
    local expires="missing"

    if [ -f "$BOARD_FILE" ]; then
        lane="$(board_claim_lane "$resource")"
        expires="$(board_claim_expires "$resource")"
    fi
    summary_set "board_${resource}_lane" "${lane:-missing}"
    summary_set "board_${resource}_expires" "${expires:-missing}"
}

record_lock_claim() {
    local resource="$1"
    local owner_file="$LOCK_ROOT/$resource.lock/owner"
    local lane="missing"

    if [ -f "$owner_file" ]; then
        lane="$(lock_claim_lane "$resource")"
    fi
    summary_set "lock_${resource}_lane" "${lane:-missing}"
    summary_set "lock_${resource}_owner_file" "$owner_file"
}

check_board_claim() {
    local resource="$1"
    local lane
    local expires
    local now_epoch
    local expires_epoch

    if [ ! -f "$BOARD_FILE" ]; then
        summary_set gate_blocked_resource "$resource"
        summary_set gate_blocked_reason BOARD_FILE_MISSING
        return 1
    fi

    lane="$(board_claim_lane "$resource")"
    if [ "$lane" != "P-MUSTANG" ]; then
        summary_set gate_blocked_resource "$resource"
        summary_set gate_blocked_reason BOARD_CLAIM_NOT_P_MUSTANG
        summary_set gate_blocked_actual_lane "${lane:-missing}"
        return 1
    fi

    expires="$(board_claim_expires "$resource")"
    if [ -z "$expires" ] || [ "$expires" = "-" ]; then
        summary_set gate_blocked_resource "$resource"
        summary_set gate_blocked_reason BOARD_CLAIM_EXPIRY_MISSING
        summary_set gate_blocked_expires "${expires:-missing}"
        return 1
    fi

    now_epoch="$(date -u +%s)"
    if ! expires_epoch="$(parse_utc_epoch "$expires")"; then
        summary_set gate_blocked_resource "$resource"
        summary_set gate_blocked_reason BOARD_CLAIM_EXPIRY_UNPARSEABLE
        summary_set gate_blocked_expires "$expires"
        return 1
    fi
    if [ "$expires_epoch" -le "$now_epoch" ]; then
        summary_set gate_blocked_resource "$resource"
        summary_set gate_blocked_reason BOARD_CLAIM_EXPIRED
        summary_set gate_blocked_expires "$expires"
        return 1
    fi

    return 0
}

check_lock_claim() {
    local resource="$1"
    local owner_file="$LOCK_ROOT/$resource.lock/owner"
    local lane

    if [ ! -f "$owner_file" ]; then
        summary_set gate_blocked_resource "$resource"
        summary_set gate_blocked_reason LOCK_OWNER_MISSING
        summary_set gate_blocked_owner_file "$owner_file"
        return 1
    fi

    lane="$(lock_claim_lane "$resource")"
    if [ "$lane" != "P-MUSTANG" ]; then
        summary_set gate_blocked_resource "$resource"
        summary_set gate_blocked_reason LOCK_NOT_P_MUSTANG
        summary_set gate_blocked_actual_lane "${lane:-missing}"
        return 1
    fi

    return 0
}

gate_claims_and_locks() {
    local gaps=0
    local resource

    for resource in build-machine-adb-server build-machine-usb-p-mustang; do
        if ! check_board_claim "$resource"; then
            gaps=$((gaps + 1))
        fi
    done

    for resource in build-machine-adb-server build-machine-usb-p-mustang; do
        if ! check_lock_claim "$resource"; then
            gaps=$((gaps + 1))
        fi
    done

    summary_set gate_gap_count "$gaps"
    [ "$gaps" -eq 0 ]
}

capture_host() {
    local file="$1"
    shift
    local rc

    set +e
    "$@" >"$OUTPUT_DIR/$file" 2>"$OUTPUT_DIR/$file.stderr"
    rc=$?
    set -e
    summary_set "capture_${file//[^A-Za-z0-9_]/_}_rc" "$rc"
}

adb_shell_capture() {
    local file="$1"
    local command="$2"
    local rc

    set +e
    timeout "$ADB_TIMEOUT_SECONDS" adb -s "$ADB_SERIAL" shell sh -c "$command" >"$OUTPUT_DIR/$file" 2>"$OUTPUT_DIR/$file.stderr"
    rc=$?
    set -e
    summary_set "capture_${file//[^A-Za-z0-9_]/_}_rc" "$rc"
}

adb_getprop() {
    timeout "$ADB_TIMEOUT_SECONDS" adb -s "$ADB_SERIAL" shell getprop "$1" 2>/dev/null | tr -d '\r'
}

require_command awk
require_command date
require_command find
require_command mkdir
require_command sort

mkdir -p "$OUTPUT_ROOT"
collision=1
while [ -e "$OUTPUT_DIR" ]; do
    RUN_ID="$STAMP-p-mustang-stock-usb-oracle-$collision"
    OUTPUT_DIR="$OUTPUT_ROOT/$RUN_ID"
    SUMMARY_FILE="$OUTPUT_DIR/summary.txt"
    collision=$((collision + 1))
done
mkdir -p "$OUTPUT_DIR"
ln -sfn "$RUN_ID" "$OUTPUT_ROOT/latest-p-mustang-stock-usb-oracle"

{
    echo "timestamp_utc=$STAMP"
    echo "run_id=$RUN_ID"
    echo "execute=$EXECUTE"
    echo "android_serial=$ADB_SERIAL"
    echo "expected_adb_product=$EXPECTED_ADB_PRODUCT"
    echo "expected_build_fingerprint=$EXPECTED_BUILD_FINGERPRINT"
    echo "adb_timeout_seconds=$ADB_TIMEOUT_SECONDS"
    echo "output_dir=$OUTPUT_DIR"
    echo "board_file=$BOARD_FILE"
    echo "lock_root=$LOCK_ROOT"
    echo "mutation_policy=read_only_no_reboot_no_fastboot_no_flash_no_sysfs_writes_no_role_writes_no_metadata_writes"
} >"$SUMMARY_FILE"

for resource in build-machine-adb-server build-machine-usb-p-mustang; do
    record_board_claim "$resource"
done
for resource in build-machine-adb-server build-machine-usb-p-mustang; do
    record_lock_claim "$resource"
done

if ! gate_claims_and_locks; then
    if [ "$EXECUTE" = yes ]; then
        summary_set result BLOCKED_CLAIMS_OR_LOCKS_NOT_P_MUSTANG
        echo "ERROR: P-MUSTANG stock USB oracle is blocked by board claims or locks; see $SUMMARY_FILE" >&2
        exit 2
    fi
    summary_set result DRY_RUN_BLOCKED_CLAIMS_OR_LOCKS
    echo "P-MUSTANG stock USB oracle is blocked by current board claims or locks; see $SUMMARY_FILE"
    exit 0
fi

if [ "$EXECUTE" != yes ]; then
    summary_set result DRY_RUN_READY_FOR_EXECUTE
    echo "P-MUSTANG stock USB oracle gate passes; rerun with --execute to capture read-only stock state."
    echo "Saved dry run to: $OUTPUT_DIR"
    exit 0
fi

require_command adb
require_command timeout

capture_host adb-devices-l.txt adb devices -l
ADB_STATE="$(timeout "$ADB_TIMEOUT_SECONDS" adb -s "$ADB_SERIAL" get-state 2>/dev/null | tr -d '\r' || true)"
DEVICE_PRODUCT="$(adb_getprop ro.product.device || true)"
BUILD_FINGERPRINT="$(adb_getprop ro.build.fingerprint || true)"
BOOT_COMPLETED="$(adb_getprop sys.boot_completed || true)"
SLOT_SUFFIX="$(adb_getprop ro.boot.slot_suffix || true)"

{
    printf 'adb_state=%s\n' "${ADB_STATE:-missing}"
    printf 'ro.product.device=%s\n' "${DEVICE_PRODUCT:-missing}"
    printf 'ro.build.fingerprint=%s\n' "${BUILD_FINGERPRINT:-missing}"
    printf 'sys.boot_completed=%s\n' "${BOOT_COMPLETED:-missing}"
    printf 'ro.boot.slot_suffix=%s\n' "${SLOT_SUFFIX:-missing}"
} >"$OUTPUT_DIR/adb-state.txt"

summary_set adb_state "${ADB_STATE:-missing}"
summary_set ro_product_device "${DEVICE_PRODUCT:-missing}"
summary_set ro_build_fingerprint "${BUILD_FINGERPRINT:-missing}"
summary_set sys_boot_completed "${BOOT_COMPLETED:-missing}"
summary_set ro_boot_slot_suffix "${SLOT_SUFFIX:-missing}"

VALIDATION_GAPS=0
if [ "$ADB_STATE" != device ]; then
    summary_set validation_gap_adb_state "$ADB_STATE"
    VALIDATION_GAPS=$((VALIDATION_GAPS + 1))
fi
if [ "$DEVICE_PRODUCT" != "$EXPECTED_ADB_PRODUCT" ]; then
    summary_set validation_gap_product "$DEVICE_PRODUCT"
    VALIDATION_GAPS=$((VALIDATION_GAPS + 1))
fi
if [ "$BUILD_FINGERPRINT" != "$EXPECTED_BUILD_FINGERPRINT" ]; then
    summary_set validation_gap_fingerprint "$BUILD_FINGERPRINT"
    VALIDATION_GAPS=$((VALIDATION_GAPS + 1))
fi
if [ "$BOOT_COMPLETED" != 1 ]; then
    summary_set validation_gap_boot_completed "$BOOT_COMPLETED"
    VALIDATION_GAPS=$((VALIDATION_GAPS + 1))
fi
summary_set validation_gap_count "$VALIDATION_GAPS"

if [ "$VALIDATION_GAPS" -ne 0 ]; then
    summary_set result BLOCKED_DEVICE_VALIDATION_FAILED
    echo "ERROR: Porcelain stock validation failed; see $SUMMARY_FILE" >&2
    exit 2
fi

cat >"$OUTPUT_DIR/README.txt" <<EOF_README
P-MUSTANG stock USB oracle capture

This directory contains serial-pinned read-only stock Android evidence from
Porcelain. It is intended for comparison against future Pixel USB bind/module
evidence, especially P-GREEN 018-style captures.

Policy: no reboot, no fastboot command, no flashing, no sysfs writes, no role
writes, no metadata/userdata writes, and no topology change.
EOF_README

adb_shell_capture getprop.txt 'getprop'
adb_shell_capture cmd-usb.txt 'cmd usb'
adb_shell_capture dumpsys-usb.txt 'dumpsys usb'
adb_shell_capture proc-modules.txt 'cat /proc/modules'
adb_shell_capture proc-modules-usb-power.txt 'cat /proc/modules | grep -Ei "usb|typec|tcpc|tcpci|max777|charger|google_charger|gcpm|dwc3|xhci|hid|phy|role|extcon" || true'
adb_shell_capture sysfs-typec-usb-role-power.txt '
for root in /sys/class/typec /sys/class/usb_role /sys/class/power_supply; do
  echo "## $root"
  ls -la "$root" 2>&1 || true
done
for d in /sys/class/typec/* /sys/class/typec/*/* /sys/class/usb_role/* /sys/class/power_supply/*; do
  [ -e "$d" ] || continue
  echo
  echo "### $d"
  ls -la "$d" 2>&1 || true
  for name in data_role power_role port_type orientation supported_accessory_modes usb_power_delivery_revision modalias online present status current_now voltage_now current_max voltage_max input_current_limit type usb_type scope serial_number manufacturer model_name real_type capacity temp; do
    f="$d/$name"
    if [ -e "$f" ] && [ -r "$f" ]; then
      printf "%s=" "$name"
      cat "$f" 2>&1
    fi
  done
done'
adb_shell_capture sysfs-usb-devices.txt '
echo "## /sys/bus/usb/devices"
ls -la /sys/bus/usb/devices 2>&1 || true
for d in /sys/bus/usb/devices/*; do
  [ -e "$d" ] || continue
  echo
  echo "### $d"
  ls -la "$d" 2>&1 || true
  for name in authorized busnum devnum devpath idVendor idProduct manufacturer product serial speed version bConfigurationValue bDeviceClass bDeviceSubClass bDeviceProtocol bMaxPower maxchild removable rx_lanes tx_lanes urbnum; do
    f="$d/$name"
    if [ -e "$f" ] && [ -r "$f" ]; then
      printf "%s=" "$name"
      cat "$f" 2>&1
    fi
  done
done'
adb_shell_capture sysfs-hid-input.txt '
for root in /sys/class/hidraw /sys/class/input /proc/bus/input; do
  echo "## $root"
  ls -la "$root" 2>&1 || true
done
echo
echo "## /proc/bus/input/devices"
cat /proc/bus/input/devices 2>&1 || true'
adb_shell_capture sysfs-driver-bind-summary.txt '
for root in /sys/bus/platform/drivers /sys/bus/i2c/drivers /sys/bus/spmi/drivers /sys/bus/usb/drivers; do
  echo "## $root"
  ls -la "$root" 2>&1 || true
  for d in "$root"/*; do
    [ -e "$d" ] || continue
    base="${d##*/}"
    case "$base" in
      *gcpm*|*GCPM*|*charger*|*Charger*|*bms*|*BMS*|*max777*|*MAX777*|*tcpc*|*TCPC*|*tcpci*|*TCPCI*|*typec*|*TypeC*|*dwc3*|*DWC3*|*xhci*|*XHCI*|*usb*|*USB*|*eusb*|*EUSB*|*phy*|*PHY*|*role*|*Role*|*hid*|*HID*)
        echo
        echo "### $d"
        ls -la "$d" 2>&1 || true
        ;;
    esac
  done
done'
adb_shell_capture kernel-usb-logcat.txt 'logcat -d -b kernel -t 1200 2>&1 | grep -Ei "usb|typec|tcpc|tcpci|max777|charger|gcpm|dwc3|xhci|hid|role|vbus|pd" || true'
adb_shell_capture dmesg-usb.txt 'dmesg 2>&1 | grep -Ei "usb|typec|tcpc|tcpci|max777|charger|gcpm|dwc3|xhci|hid|role|vbus|pd" || true'

(
    cd "$OUTPUT_DIR"
    sha256_manifest >SHA256SUMS
)
SHA256SUMS_SHA256="$(sha256_file "$OUTPUT_DIR/SHA256SUMS")"
summary_set sha256sums_path "$OUTPUT_DIR/SHA256SUMS"
summary_set sha256sums_sha256 "$SHA256SUMS_SHA256"
summary_set result STOCK_USB_ORACLE_CAPTURE_COMPLETE

echo "P-MUSTANG stock USB oracle capture complete: $OUTPUT_DIR"
