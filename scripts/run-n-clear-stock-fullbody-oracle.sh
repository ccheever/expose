#!/bin/bash
# N-CLEAR stock-userspace full-body QMI discovery oracle (rung 17b).
#
# Temporarily boots a source-kernel trace image underneath N-CLEAR's installed
# Android userspace with Wi-Fi disabled, streams the kernel trace and the
# userspace log buffers to the host for a bounded window, then returns the
# phone to its exact stock kernel and restores the Wi-Fi setting.
#
# Unlike the header-only oracles, this kernel retains full QMI bodies for the
# owner-authorized non-identity service allowlist and for every AP-hosted QMI
# service the modem calls (notably IMS DCM, service 770), plus raw
# diag-over-QRTR frames. Identity services (DMS/NAS/WMS/Voice/UIM/PBM/LOC) stay
# header-only. Evidence stays on the bench host; nothing here is rung credit.
#
# @ref LLP 0126#nothing-phone-fleet — every device operation is pinned to
# N-CLEAR's immutable serial while other phones remain attached.
# @ref LLP 0157#17b-phone-call — discovery oracle for the modem->AP IMS DCM
# contract; Android userspace never enters the credited native path.

set -euo pipefail

SERIAL="00339362A001843"
EXPECTED_PRODUCT="FroggerPro"
EXPECTED_MODEL="A069P"
EXPECTED_BUILD="2601281407"
EXPECTED_SLOT="_a"
EXPECTED_IMAGE_SHA256="${EXPECTED_IMAGE_SHA256:?set EXPECTED_IMAGE_SHA256 to the reviewed trace image hash}"
RUN_ROOT="${RUN_ROOT:-/home/ccheever/n-clear-rung17b-stock-fullbody-oracle}"
BOOT_IMAGE="${BOOT_IMAGE:-$RUN_ROOT/boot.img}"
LOCK_PATH="${N_CLEAR_LOCK_PATH:-/home/ccheever/n-clear-phone.lock}"
CAPTURE_AFTER_ADB_SECONDS="${CAPTURE_AFTER_ADB_SECONDS:-150}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
EVIDENCE_ROOT="$RUN_ROOT/runs/$STAMP"
WIFI_BEFORE=""
LOGCAT_PIDS=()

die() { echo "ERROR: $*" >&2; exit 1; }
note() { echo "event=$1 timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" >>"$EVIDENCE_ROOT/timeline.txt"; }

stop_logcats() {
    local pid
    for pid in "${LOGCAT_PIDS[@]:-}"; do
        [ -n "$pid" ] && kill "$pid" 2>/dev/null || true
    done
    LOGCAT_PIDS=()
}

wait_for_stock() {
    local limit="$1" i post_kernel
    for i in $(seq 1 "$limit"); do
        if [ "$(adb -s "$SERIAL" get-state 2>/dev/null || true)" = "device" ] &&
            [ "$(adb -s "$SERIAL" shell getprop ro.build.version.incremental 2>/dev/null | tr -d '\r')" = "$EXPECTED_BUILD" ]; then
            post_kernel="$(adb -s "$SERIAL" shell cat /proc/version 2>/dev/null | tr -d '\r')"
            if [ "$post_kernel" = "$STOCK_KERNEL_BEFORE" ]; then
                return 0
            fi
        fi
        sleep 1
    done
    return 1
}

restore_wifi() {
    [ -n "$WIFI_BEFORE" ] || return 0
    if [ "$WIFI_BEFORE" = "1" ]; then
        adb -s "$SERIAL" shell svc wifi enable >/dev/null 2>&1 || true
    else
        adb -s "$SERIAL" shell svc wifi disable >/dev/null 2>&1 || true
    fi
    sleep 3
    echo "wifi_after=$(adb -s "$SERIAL" shell settings get global wifi_on 2>/dev/null | tr -d '\r')" >>"$EVIDENCE_ROOT/postflight.txt"
}

cleanup() {
    stop_logcats
}
trap cleanup EXIT

[ "${1:-}" = "--execute" ] || die "pass --execute for the temporary boot"
command -v adb >/dev/null 2>&1 || die "adb is unavailable"
command -v fastboot >/dev/null 2>&1 || die "fastboot is unavailable"
command -v flock >/dev/null 2>&1 || die "flock is unavailable"
[ -f "$BOOT_IMAGE" ] || die "boot image is missing: $BOOT_IMAGE"
[ "$(sha256sum "$BOOT_IMAGE" | awk '{ print $1 }')" = "$EXPECTED_IMAGE_SHA256" ] ||
    die "boot image SHA-256 is not the reviewed artifact"

mkdir -p "$EVIDENCE_ROOT"
chmod 0700 "$EVIDENCE_ROOT"
exec 9>"$LOCK_PATH"
flock -n 9 || die "another session owns N-CLEAR"
echo "$EVIDENCE_ROOT" >"$RUN_ROOT/LATEST"

adb devices -l >"$EVIDENCE_ROOT/adb-devices-preflight.txt"
target_count="$(adb devices | awk -v s="$SERIAL" '$1 == s && $2 == "device" {n++} END{print n+0}')"
[ "$target_count" -eq 1 ] || die "N-CLEAR is not present exactly once as an authorized ADB device"
usb_kernel_path="$(awk -v s="$SERIAL" '$1 == s { for (i = 1; i <= NF; i++) if ($i ~ /^usb:/) { sub(/^usb:/, "", $i); print $i; exit } }' "$EVIDENCE_ROOT/adb-devices-preflight.txt")"
[ -n "$usb_kernel_path" ] || die "N-CLEAR physical USB path is unavailable"

STOCK_KERNEL_BEFORE="$(adb -s "$SERIAL" shell cat /proc/version | tr -d '\r')"
WIFI_BEFORE="$(adb -s "$SERIAL" shell settings get global wifi_on | tr -d '\r')"
{
    echo "timestamp_utc=$STAMP"
    echo "serial=$SERIAL"
    echo "usb_kernel_path=$usb_kernel_path"
    echo "image=$BOOT_IMAGE"
    echo "image_sha256=$EXPECTED_IMAGE_SHA256"
    echo "product=$(adb -s "$SERIAL" shell getprop ro.product.device | tr -d '\r')"
    echo "model=$(adb -s "$SERIAL" shell getprop ro.product.model | tr -d '\r')"
    echo "build=$(adb -s "$SERIAL" shell getprop ro.build.version.incremental | tr -d '\r')"
    echo "slot=$(adb -s "$SERIAL" shell getprop ro.boot.slot_suffix | tr -d '\r')"
    echo "wifi_before=$WIFI_BEFORE"
    echo "mobile_data_enabled=$(adb -s "$SERIAL" shell settings get global mobile_data | tr -d '\r')"
    echo "operator=$(adb -s "$SERIAL" shell getprop gsm.sim.operator.numeric | tr -d '\r')"
    echo "stock_kernel_before=$STOCK_KERNEL_BEFORE"
    echo "capture_window_seconds=$CAPTURE_AFTER_ADB_SECONDS"
    echo "retention=full-body-nonidentity-allowlist-plus-ap-hosted-services-plus-diag-raw"
    echo "credit_use=discovery-only"
} >"$EVIDENCE_ROOT/preflight.txt"
grep -Fqx "product=$EXPECTED_PRODUCT" "$EVIDENCE_ROOT/preflight.txt" || die "N-CLEAR product changed"
grep -Fqx "model=$EXPECTED_MODEL" "$EVIDENCE_ROOT/preflight.txt" || die "N-CLEAR model changed"
grep -Fqx "build=$EXPECTED_BUILD" "$EVIDENCE_ROOT/preflight.txt" || die "N-CLEAR installed build changed"
grep -Fqx "slot=$EXPECTED_SLOT" "$EVIDENCE_ROOT/preflight.txt" || die "N-CLEAR active slot changed"

# Wi-Fi off so IMS registers over the cellular bearer, like the native path.
adb -s "$SERIAL" shell svc wifi disable >/dev/null 2>&1 || true
sleep 3
[ "$(adb -s "$SERIAL" shell settings get global wifi_on | tr -d '\r')" = "0" ] || die "could not disable Wi-Fi before the trace boot"
: >"$EVIDENCE_ROOT/timeline.txt"
note wifi_disabled

adb -s "$SERIAL" reboot bootloader
for _ in $(seq 1 45); do
    fastboot devices | awk -v s="$SERIAL" '$1 == s {n++} END{exit n != 1}' && break
    sleep 1
done
fastboot devices | awk -v s="$SERIAL" '$1 == s {n++} END{exit n != 1}' ||
    die "N-CLEAR did not enter fastboot exactly once"
fastboot devices >"$EVIDENCE_ROOT/fastboot-devices.txt"
{
    fastboot -s "$SERIAL" getvar product
    fastboot -s "$SERIAL" getvar current-slot
    fastboot -s "$SERIAL" getvar unlocked
} >"$EVIDENCE_ROOT/fastboot-vars.txt" 2>&1
grep -Fq "product: $EXPECTED_PRODUCT" "$EVIDENCE_ROOT/fastboot-vars.txt" || die "fastboot product is not N-CLEAR"
grep -Fq "current-slot: a" "$EVIDENCE_ROOT/fastboot-vars.txt" || die "fastboot current slot changed"
grep -Fq "unlocked: yes" "$EVIDENCE_ROOT/fastboot-vars.txt" || die "N-CLEAR bootloader is not unlocked"

note fastboot_boot_begin
timeout 180 fastboot -s "$SERIAL" boot "$BOOT_IMAGE" >"$EVIDENCE_ROOT/fastboot-boot.txt" 2>&1
note fastboot_boot_returned

for _ in $(seq 1 180); do
    if [ "$(adb -s "$SERIAL" get-state 2>/dev/null || true)" = "device" ] &&
        [ "$(adb -s "$SERIAL" shell getprop ro.build.version.incremental 2>/dev/null | tr -d '\r')" = "$EXPECTED_BUILD" ]; then
        break
    fi
    sleep 1
done
[ "$(adb -s "$SERIAL" get-state 2>/dev/null || true)" = "device" ] || die "trace boot did not expose N-CLEAR ADB"
trace_kernel="$(adb -s "$SERIAL" shell cat /proc/version | tr -d '\r')"
[ "$trace_kernel" != "$STOCK_KERNEL_BEFORE" ] || die "trace boot did not replace the running kernel"
echo "trace_kernel=$trace_kernel" >"$EVIDENCE_ROOT/trace-kernel.txt"
note trace_adb_ready

# Live drains so neither the kernel ring nor logd rotation can drop records.
adb -s "$SERIAL" logcat -b kernel -v monotonic >"$EVIDENCE_ROOT/kernel-live.log" 2>&1 &
LOGCAT_PIDS+=("$!")
adb -s "$SERIAL" logcat -b main -b system -b radio -v threadtime >"$EVIDENCE_ROOT/logcat-live.log" 2>&1 &
LOGCAT_PIDS+=("$!")

for _ in $(seq 1 "$CAPTURE_AFTER_ADB_SECONDS"); do sleep 1; done
note capture_window_elapsed
adb -s "$SERIAL" shell logcat -b kernel -d -v monotonic >"$EVIDENCE_ROOT/kernel.log" 2>&1 || true
adb -s "$SERIAL" shell dumpsys telephony.registry >"$EVIDENCE_ROOT/telephony-registry.txt" 2>&1 || true
stop_logcats
sleep 1
cat "$EVIDENCE_ROOT/kernel-live.log" "$EVIDENCE_ROOT/kernel.log" 2>/dev/null | grep -F 'EXPOSE_' | awk '!seen[$0]++' >"$EVIDENCE_ROOT/qmi-trace.log" || true
{
    echo "trace_lines=$(wc -l <"$EVIDENCE_ROOT/qmi-trace.log")"
    echo "map_lines=$(grep -c 'EXPOSE_QMI_MAP' "$EVIDENCE_ROOT/qmi-trace.log" || true)"
    echo "tx_lines=$(grep -c 'EXPOSE_QMI_TX' "$EVIDENCE_ROOT/qmi-trace.log" || true)"
    echo "rx_lines=$(grep -c 'EXPOSE_QMI_RX' "$EVIDENCE_ROOT/qmi-trace.log" || true)"
    echo "body_lines=$(grep -c 'EXPOSE_QMI_BODY' "$EVIDENCE_ROOT/qmi-trace.log" || true)"
    echo "diag_raw_lines=$(grep -c 'EXPOSE_DIAG_RAW' "$EVIDENCE_ROOT/qmi-trace.log" || true)"
    echo "ims_state_lines=$(grep -c 'EXPOSE_QMI_IMS_STATE' "$EVIDENCE_ROOT/qmi-trace.log" || true)"
    echo "imsd_logcat_lines=$(grep -c ' imsd ' "$EVIDENCE_ROOT/logcat-live.log" || true)"
    echo "credit_use=discovery-only"
} >"$EVIDENCE_ROOT/trace-summary.txt"

adb -s "$SERIAL" reboot
note stock_reboot_requested
wait_for_stock 240 || die "N-CLEAR did not return to its exact preflight stock kernel"
{
    echo "build=$(adb -s "$SERIAL" shell getprop ro.build.version.incremental | tr -d '\r')"
    echo "slot=$(adb -s "$SERIAL" shell getprop ro.boot.slot_suffix | tr -d '\r')"
    echo "stock_kernel_after=$(adb -s "$SERIAL" shell cat /proc/version | tr -d '\r')"
} >"$EVIDENCE_ROOT/postflight.txt"
note stock_kernel_restored
restore_wifi
note wifi_restored

cat "$EVIDENCE_ROOT/trace-summary.txt"
echo "Evidence dir: $EVIDENCE_ROOT"
