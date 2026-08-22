#!/bin/bash
# N-CLEAR rung-17b native IMS DCM + discovery-dial temporary boot.
#
# Boots a discovery image whose QMI client hosts the AP-side IMS DCM service,
# registers IMS natively, and then — only after this host answers the
# device's nonce challenge — places one outgoing VoLTE call to the compiled,
# reviewed, consenting non-emergency peer number, holds it, and ends it
# natively. The Stage0 ACM console is owned by
# tools/rung17b/discovery_dial_controller.py for the whole run (it tees every
# line to acm.log). Discovery evidence only; no rung credit.
#
# Safety: the call is placed only when DISCOVERY_DIAL_ARMED=1 is exported by
# the operator for this invocation; otherwise the device's dial challenge is
# logged and left unanswered, and the image times out without dialing.
#
# @ref LLP 0126#nothing-phone-fleet — every adb/fastboot operation is pinned
# to N-CLEAR's immutable serial even when other fleet phones are attached.
# @ref LLP 0157#17b-phone-call — attended permit immediately before the sole
# Voice Dial; the peer number never crosses the console.
set -euo pipefail
SERIAL="00339362A001843"
EXPECTED_PRODUCT="FroggerPro"
EXPECTED_MODEL="A069P"
EXPECTED_BUILD="2601281407"
EXPECTED_SLOT="_a"
EXPECTED_IMAGE_SHA256="${EXPECTED_IMAGE_SHA256:?set EXPECTED_IMAGE_SHA256 to the reviewed image hash}"
RUN_ROOT="${RUN_ROOT:-/home/ccheever/n-clear-rung17b-dcm-discovery-call}"
BOOT_IMAGE="${BOOT_IMAGE:-$RUN_ROOT/boot.img}"
CONTROLLER="${CONTROLLER:-/home/ccheever/discovery_dial_controller.py}"
LOCK_PATH="${N_CLEAR_LOCK_PATH:-/home/ccheever/n-clear-phone.lock}"
CAPTURE_SECONDS="${CAPTURE_SECONDS:-660}"
DISCOVERY_DIAL_ARMED="${DISCOVERY_DIAL_ARMED:-0}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
EVIDENCE_ROOT="$RUN_ROOT/runs/$STAMP"
CTRL_PID=""
USB_KERNEL_PATH=""
die() { echo "ERROR: $*" >&2; exit 1; }
note() { echo "event=$1 timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" >>"$EVIDENCE_ROOT/timeline.txt"; }
cleanup() {
    if [ -n "$CTRL_PID" ]; then
        kill "$CTRL_PID" 2>/dev/null || true
        wait "$CTRL_PID" 2>/dev/null || true
    fi
}
trap cleanup EXIT
[ "${1:-}" = "--execute" ] || die "pass --execute for the temporary boot"
command -v adb >/dev/null 2>&1 || die "adb is unavailable"
command -v fastboot >/dev/null 2>&1 || die "fastboot is unavailable"
command -v flock >/dev/null 2>&1 || die "flock is unavailable"
command -v python3 >/dev/null 2>&1 || die "python3 is unavailable"
[ -f "$CONTROLLER" ] || die "controller is missing: $CONTROLLER"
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
USB_KERNEL_PATH="$(awk -v s="$SERIAL" '$1 == s { for (i = 1; i <= NF; i++) if ($i ~ /^usb:/) { sub(/^usb:/, "", $i); print $i; exit } }' "$EVIDENCE_ROOT/adb-devices-preflight.txt")"
[ -n "$USB_KERNEL_PATH" ] || die "N-CLEAR physical USB path is unavailable"
STOCK_KERNEL_BEFORE="$(adb -s "$SERIAL" shell cat /proc/version | tr -d '\r')"
{
    echo "timestamp_utc=$STAMP"
    echo "serial=$SERIAL"
    echo "usb_kernel_path=$USB_KERNEL_PATH"
    echo "image=$BOOT_IMAGE"
    echo "image_sha256=$EXPECTED_IMAGE_SHA256"
    echo "product=$(adb -s "$SERIAL" shell getprop ro.product.device | tr -d '\r')"
    echo "model=$(adb -s "$SERIAL" shell getprop ro.product.model | tr -d '\r')"
    echo "build=$(adb -s "$SERIAL" shell getprop ro.build.version.incremental | tr -d '\r')"
    echo "slot=$(adb -s "$SERIAL" shell getprop ro.boot.slot_suffix | tr -d '\r')"
    echo "operator=$(adb -s "$SERIAL" shell getprop gsm.sim.operator.numeric | tr -d '\r')"
    echo "stock_kernel_before=$STOCK_KERNEL_BEFORE"
    echo "dial_armed=$DISCOVERY_DIAL_ARMED"
    echo "credit_use=discovery-only"
} >"$EVIDENCE_ROOT/preflight.txt"
grep -Fqx "product=$EXPECTED_PRODUCT" "$EVIDENCE_ROOT/preflight.txt" || die "N-CLEAR product changed"
grep -Fqx "model=$EXPECTED_MODEL" "$EVIDENCE_ROOT/preflight.txt" || die "N-CLEAR model changed"
grep -Fqx "build=$EXPECTED_BUILD" "$EVIDENCE_ROOT/preflight.txt" || die "N-CLEAR installed build changed"
grep -Fqx "slot=$EXPECTED_SLOT" "$EVIDENCE_ROOT/preflight.txt" || die "N-CLEAR active slot changed"

adb -s "$SERIAL" reboot bootloader
for _ in $(seq 1 45); do
    fastboot devices | awk -v s="$SERIAL" '$1 == s {n++} END{exit n != 1}' && break
    sleep 1
done
fastboot devices | awk -v s="$SERIAL" '$1 == s {n++} END{exit n != 1}' ||
    die "N-CLEAR did not enter fastboot exactly once"
{
    fastboot -s "$SERIAL" getvar product
    fastboot -s "$SERIAL" getvar current-slot
    fastboot -s "$SERIAL" getvar unlocked
} >"$EVIDENCE_ROOT/fastboot-vars.txt" 2>&1
grep -Fq "product: $EXPECTED_PRODUCT" "$EVIDENCE_ROOT/fastboot-vars.txt" || die "fastboot product is not N-CLEAR"
grep -Fq "current-slot: a" "$EVIDENCE_ROOT/fastboot-vars.txt" || die "fastboot current slot changed"
grep -Fq "unlocked: yes" "$EVIDENCE_ROOT/fastboot-vars.txt" || die "N-CLEAR bootloader is not unlocked"

# The controller is the sole ACM reader/writer. It binds by physical USB
# topology like the other N-CLEAR runners.
armed_flag=()
[ "$DISCOVERY_DIAL_ARMED" = "1" ] && armed_flag=(--armed)
(
    deadline=$((SECONDS + CAPTURE_SECONDS))
    while [ "$SECONDS" -lt "$deadline" ]; do
        for device in /dev/ttyACM0 /dev/ttyACM1 /dev/ttyACM2 /dev/ttyACM3; do
            if [ -e "$device" ]; then
                device_path="$(readlink -f "/sys/class/tty/${device##*/}/device" 2>/dev/null || true)"
                case "$device_path" in
                    *"/$USB_KERNEL_PATH/"*|*"/$USB_KERNEL_PATH:"*) ;;
                    *) continue ;;
                esac
                echo "event=acm_open device=$device usb_kernel_path=$USB_KERNEL_PATH timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
                remaining=$((deadline - SECONDS))
                [ "$remaining" -gt 5 ] || break 2
                python3 "$CONTROLLER" --device "$device" --log "$EVIDENCE_ROOT/acm.log" \
                    --timeout-seconds "$remaining" "${armed_flag[@]}" || true
                echo "event=acm_closed device=$device timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
            fi
        done
        sleep 1
    done
) >"$EVIDENCE_ROOT/controller.log" 2>&1 &
CTRL_PID="$!"

: >"$EVIDENCE_ROOT/timeline.txt"
note fastboot_boot_begin
timeout 180 fastboot -s "$SERIAL" boot "$BOOT_IMAGE" >"$EVIDENCE_ROOT/fastboot-boot.txt" 2>&1
note fastboot_boot_returned

stock_returned_directly=0
fastboot_was_absent=0
for _ in $(seq 1 "$((CAPTURE_SECONDS + 40))"); do
    if [ "$(adb -s "$SERIAL" get-state 2>/dev/null || true)" = "device" ] &&
        [ "$(adb -s "$SERIAL" shell getprop ro.build.version.incremental 2>/dev/null | tr -d '\r')" = "$EXPECTED_BUILD" ]; then
        stock_returned_directly=1
        note temporary_os_returned_directly_to_stock
        break
    fi
    if fastboot devices | awk -v s="$SERIAL" '$1 == s {f=1} END{exit !f}'; then
        if [ "$fastboot_was_absent" -ne 1 ]; then sleep 1; continue; fi
        note temporary_os_returned_to_fastboot
        break
    fi
    fastboot_was_absent=1
    sleep 1
done
if [ "$stock_returned_directly" -ne 1 ] &&
    fastboot devices | awk -v s="$SERIAL" '$1 == s {f=1} END{exit !f}'; then
    fastboot -s "$SERIAL" reboot >"$EVIDENCE_ROOT/fastboot-reboot.txt" 2>&1
    note stock_reboot_requested
fi
post_kernel=""
for _ in $(seq 1 240); do
    if [ "$(adb -s "$SERIAL" get-state 2>/dev/null || true)" = "device" ] &&
        [ "$(adb -s "$SERIAL" shell getprop ro.build.version.incremental 2>/dev/null | tr -d '\r')" = "$EXPECTED_BUILD" ]; then
        post_kernel="$(adb -s "$SERIAL" shell cat /proc/version 2>/dev/null | tr -d '\r')"
        [ "$post_kernel" = "$STOCK_KERNEL_BEFORE" ] && break
    fi
    sleep 1
done
kill "$CTRL_PID" 2>/dev/null || true
wait "$CTRL_PID" 2>/dev/null || true
CTRL_PID=""
{
    echo "build=$(adb -s "$SERIAL" shell getprop ro.build.version.incremental 2>/dev/null | tr -d '\r')"
    echo "slot=$(adb -s "$SERIAL" shell getprop ro.boot.slot_suffix 2>/dev/null | tr -d '\r')"
    echo "stock_kernel_after=$post_kernel"
} >"$EVIDENCE_ROOT/postflight.txt"
[ "$post_kernel" = "$STOCK_KERNEL_BEFORE" ] || die "N-CLEAR did not return to its exact preflight stock kernel"
note stock_kernel_restored

LOG="$EVIDENCE_ROOT/acm.log"
{
    echo "acm_lines=$(wc -l <"$LOG")"
    echo "ims_dcm_ind_sent=$(grep -c 'pdp-activate-ind result=sent' "$LOG" || true)"
    echo "imsa_ready=$(grep -c 'imsa_ready registration=registered' "$LOG" || true)"
    echo "dial_ready=$(grep -c 'EXPOSE_RUNG17B_DIAL_READY_V1' "$LOG" || true)"
    echo "dial_go_sent=$(grep -c 'controller event=dial_go_sent' "$LOG" || true)"
    echo "voice_dial=$(grep -a 'voice_dial target=' "$LOG" | head -1)"
    echo "voice_states=$(grep -a -oE 'voice_target phase=[a-z-]+ sample=[0-9]+ state=[0-9]+' "$LOG" | awk '{print $3" "$4}' | uniq | tr '\n' ' ')"
    echo "voice_connected=$(grep -c 'voice_conversation_begin' "$LOG" || true)"
    echo "voice_hold_verified=$(grep -c 'voice_conversation_verified' "$LOG" || true)"
    echo "voice_end=$(grep -a 'voice_end ' "$LOG" | head -1)"
    echo "credit_use=discovery-only"
} >"$EVIDENCE_ROOT/summary.txt"
cat "$EVIDENCE_ROOT/summary.txt"
echo "Evidence dir: $EVIDENCE_ROOT"
