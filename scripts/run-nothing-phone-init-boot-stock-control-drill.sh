#!/bin/bash
# Expose OS - Nothing Phone (4a) Pro stock init_boot_a flash control drill
# @ref LLP 0114#m6-early-userspace-init_boot-gate - the first persistent
# init_boot_a step is an exact-stock write before any repacked image.

set -u

usage() {
    cat >&2 <<'EOF'
Usage:
  IMAGE=/path/to/stock-init_boot_a.img \
  SERIAL=003163628001520 \
  ./scripts/run-nothing-phone-init-boot-stock-control-drill.sh

This script is intentionally narrow:
- target partition is always init_boot_a
- input image must be the known fresh stock init_boot_a hash unless EXPECTED_IMAGE_SHA256 is overridden
- fastboot getvars are bounded with timeout
- fastboot getvar all is deliberately avoided
EOF
}

log_line() {
    printf '%s\n' "$1" | tee -a "$SUMMARY"
}

run_logged() {
    local name="$1"
    shift
    local path="$OUT/$name.txt"

    printf 'COMMAND:' >"$path"
    printf ' %q' "$@" >>"$path"
    printf '\n' >>"$path"
    "$@" >>"$path" 2>&1
    local code=$?
    printf 'EXITCODE: %s\n' "$code" >>"$path"
    return "$code"
}

run_logged_timeout() {
    local seconds="$1"
    local name="$2"
    shift 2
    local path="$OUT/$name.txt"

    printf 'COMMAND: timeout %s' "$seconds" >"$path"
    printf ' %q' "$@" >>"$path"
    printf '\n' >>"$path"
    timeout "$seconds" "$@" >>"$path" 2>&1
    local code=$?
    printf 'EXITCODE: %s\n' "$code" >>"$path"
    return "$code"
}

adb_trim() {
    adb -s "$SERIAL" "$@" 2>/dev/null | tr -d '\r' | sed -n '1p'
}

wait_fastboot() {
    local i=0
    while [ "$i" -lt "$FASTBOOT_WAIT_SECONDS" ]; do
        if fastboot devices | awk '{print $1}' | grep -Fxq "$SERIAL"; then
            return 0
        fi
        sleep 1
        i=$((i + 1))
    done
    return 1
}

wait_adb_boot_completed() {
    local i=0
    local booted=""
    while [ "$i" -lt "$ADB_WAIT_SECONDS" ]; do
        if adb -s "$SERIAL" get-state >/dev/null 2>&1; then
            booted="$(adb_trim shell getprop sys.boot_completed)"
            if [ "$booted" = "1" ]; then
                return 0
            fi
        fi
        sleep 1
        i=$((i + 1))
    done
    return 1
}

join_file_lines() {
    tr -d '\r' <"$1" | paste -sd ' ' -
}

fail() {
    log_line "status=failed"
    log_line "error=$1"
    exit 1
}

if [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ]; then
    usage
    exit 0
fi

SERIAL="${SERIAL:-003163628001520}"
IMAGE="${IMAGE:-}"
LABEL="${LABEL:-init-boot-a-stock-control-linux}"
EXPECTED_IMAGE_SHA256="${EXPECTED_IMAGE_SHA256:-2c062e4af85a0a755dc0d82b63644e5cc29fc119fb7d31220555f4147f3db1e0}"
EXPECTED_IMAGE_LENGTH="${EXPECTED_IMAGE_LENGTH:-8388608}"
EXPECTED_SLOT="${EXPECTED_SLOT:-_a}"
EXPECTED_SYSTEM_FINGERPRINT="${EXPECTED_SYSTEM_FINGERPRINT:-Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2602042215:user/release-keys}"
EXPECTED_BOOTIMAGE_FINGERPRINT="${EXPECTED_BOOTIMAGE_FINGERPRINT:-Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2602042215:user/release-keys}"
FASTBOOT_WAIT_SECONDS="${FASTBOOT_WAIT_SECONDS:-90}"
ADB_WAIT_SECONDS="${ADB_WAIT_SECONDS:-180}"
GETVAR_TIMEOUT="${GETVAR_TIMEOUT:-10s}"
FLASH_TIMEOUT="${FLASH_TIMEOUT:-60s}"
REBOOT_TIMEOUT="${REBOOT_TIMEOUT:-20s}"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
OUTPUT_ROOT="${OUTPUT_ROOT:-$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/init-boot-stock-control-drill}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT="$OUTPUT_ROOT/$STAMP-$LABEL"
SUMMARY="$OUT/summary.txt"

if [ -z "$IMAGE" ]; then
    usage
    exit 1
fi

mkdir -p "$OUT"

log_line "timestamp_utc=$STAMP"
log_line "label=$LABEL"
log_line "output_dir=$OUT"
log_line "serial=$SERIAL"
log_line "image=$IMAGE"

if [ ! -f "$IMAGE" ]; then
    fail "image missing"
fi

IMAGE_SHA256="$(sha256sum "$IMAGE" | awk '{print $1}')"
IMAGE_LENGTH="$(stat -c '%s' "$IMAGE")"
log_line "image_sha256=$IMAGE_SHA256"
log_line "image_length=$IMAGE_LENGTH"

if [ "$IMAGE_SHA256" != "$EXPECTED_IMAGE_SHA256" ]; then
    fail "image hash mismatch"
fi
if [ "$IMAGE_LENGTH" != "$EXPECTED_IMAGE_LENGTH" ]; then
    fail "image size mismatch"
fi

run_logged pre-adb-devices adb -s "$SERIAL" devices -l || true
run_logged pre-getprop adb -s "$SERIAL" shell getprop || true
run_logged pre-uname adb -s "$SERIAL" shell uname -a || true
run_logged pre-proc-version adb -s "$SERIAL" shell cat /proc/version || true

PRE_BOOT_COMPLETED="$(adb_trim shell getprop sys.boot_completed)"
PRE_SLOT="$(adb_trim shell getprop ro.boot.slot_suffix)"
PRE_SYSTEM_FINGERPRINT="$(adb_trim shell getprop ro.build.fingerprint)"
PRE_BOOTIMAGE_FINGERPRINT="$(adb_trim shell getprop ro.bootimage.build.fingerprint)"

log_line "pre_boot_completed=$PRE_BOOT_COMPLETED"
log_line "pre_slot=$PRE_SLOT"
log_line "pre_system_fingerprint=$PRE_SYSTEM_FINGERPRINT"
log_line "pre_bootimage_fingerprint=$PRE_BOOTIMAGE_FINGERPRINT"

if [ "$PRE_BOOT_COMPLETED" != "1" ]; then
    fail "pre boot_completed mismatch"
fi
if [ "$PRE_SLOT" != "$EXPECTED_SLOT" ]; then
    fail "pre slot mismatch"
fi
if [ "$PRE_SYSTEM_FINGERPRINT" != "$EXPECTED_SYSTEM_FINGERPRINT" ]; then
    fail "pre system fingerprint mismatch"
fi
if [ "$PRE_BOOTIMAGE_FINGERPRINT" != "$EXPECTED_BOOTIMAGE_FINGERPRINT" ]; then
    fail "pre bootimage fingerprint mismatch"
fi

run_logged adb-reboot-bootloader adb -s "$SERIAL" reboot bootloader || true
if ! wait_fastboot; then
    fail "fastboot did not appear"
fi

run_logged pre-fastboot-devices fastboot devices || true

if ! run_logged_timeout "$GETVAR_TIMEOUT" fastboot-getvar-current-slot fastboot -s "$SERIAL" getvar current-slot; then
    fail "fastboot current-slot getvar failed-or-timed-out"
fi
if ! run_logged_timeout "$GETVAR_TIMEOUT" fastboot-getvar-is-userspace fastboot -s "$SERIAL" getvar is-userspace; then
    fail "fastboot is-userspace getvar failed-or-timed-out"
fi
if ! run_logged_timeout "$GETVAR_TIMEOUT" fastboot-getvar-unlocked fastboot -s "$SERIAL" getvar unlocked; then
    fail "fastboot unlocked getvar failed-or-timed-out"
fi
if ! run_logged_timeout "$GETVAR_TIMEOUT" fastboot-getvar-init-boot-size fastboot -s "$SERIAL" getvar partition-size:init_boot_a; then
    fail "fastboot init_boot_a size getvar failed-or-timed-out"
fi

CURRENT_SLOT="$(join_file_lines "$OUT/fastboot-getvar-current-slot.txt")"
IS_USERSPACE="$(join_file_lines "$OUT/fastboot-getvar-is-userspace.txt")"
UNLOCKED="$(join_file_lines "$OUT/fastboot-getvar-unlocked.txt")"
PARTITION_SIZE="$(join_file_lines "$OUT/fastboot-getvar-init-boot-size.txt")"

log_line "fastboot_current_slot=$CURRENT_SLOT"
log_line "fastboot_is_userspace=$IS_USERSPACE"
log_line "fastboot_unlocked=$UNLOCKED"
log_line "fastboot_partition_size_init_boot_a=$PARTITION_SIZE"

case "$CURRENT_SLOT" in
    *"current-slot: a"*) ;;
    *) fail "unexpected current slot" ;;
esac
case "$IS_USERSPACE" in
    *"is-userspace: no"*) ;;
    *) fail "unexpected fastboot userspace state" ;;
esac
case "$UNLOCKED" in
    *"unlocked: yes"*) ;;
    *) fail "unexpected unlocked state" ;;
esac
case "$PARTITION_SIZE" in
    *"0x800000"*) ;;
    *) fail "unexpected init_boot_a partition size" ;;
esac

if run_logged_timeout "$FLASH_TIMEOUT" fastboot-flash-init_boot_a fastboot -s "$SERIAL" flash init_boot_a "$IMAGE"; then
    log_line "flash_exitcode=0"
else
    flash_code=$?
    log_line "flash_exitcode=$flash_code"
    fail "fastboot flash init_boot_a failed-or-timed-out"
fi

if run_logged_timeout "$REBOOT_TIMEOUT" fastboot-reboot fastboot -s "$SERIAL" reboot; then
    log_line "fastboot_reboot_exitcode=0"
else
    reboot_code=$?
    log_line "fastboot_reboot_exitcode=$reboot_code"
fi

if ! wait_adb_boot_completed; then
    run_logged failure-adb-devices adb devices -l || true
    run_logged failure-fastboot-devices fastboot devices || true
    fail "Android did not report sys.boot_completed=1 after stock-control init_boot_a flash"
fi

run_logged post-adb-devices adb -s "$SERIAL" devices -l || true
run_logged post-getprop adb -s "$SERIAL" shell getprop || true
run_logged post-uname adb -s "$SERIAL" shell uname -a || true
run_logged post-proc-version adb -s "$SERIAL" shell cat /proc/version || true
run_logged post-logcat-all adb -s "$SERIAL" shell logcat -d -b all || true

POST_BOOT_COMPLETED="$(adb_trim shell getprop sys.boot_completed)"
POST_SLOT="$(adb_trim shell getprop ro.boot.slot_suffix)"
POST_SYSTEM_FINGERPRINT="$(adb_trim shell getprop ro.build.fingerprint)"
POST_BOOTIMAGE_FINGERPRINT="$(adb_trim shell getprop ro.bootimage.build.fingerprint)"
POST_KERNEL="$(adb -s "$SERIAL" shell cat /proc/version 2>/dev/null | tr -d '\r')"

log_line "post_boot_completed=$POST_BOOT_COMPLETED"
log_line "post_slot=$POST_SLOT"
log_line "post_system_fingerprint=$POST_SYSTEM_FINGERPRINT"
log_line "post_bootimage_fingerprint=$POST_BOOTIMAGE_FINGERPRINT"
log_line "post_kernel=$POST_KERNEL"

if [ "$POST_BOOT_COMPLETED" != "1" ]; then
    fail "post boot_completed mismatch"
fi
if [ "$POST_SLOT" != "$EXPECTED_SLOT" ]; then
    fail "post slot mismatch"
fi
if [ "$POST_SYSTEM_FINGERPRINT" != "$EXPECTED_SYSTEM_FINGERPRINT" ]; then
    fail "post system fingerprint mismatch"
fi
if [ "$POST_BOOTIMAGE_FINGERPRINT" != "$EXPECTED_BOOTIMAGE_FINGERPRINT" ]; then
    fail "post bootimage fingerprint mismatch"
fi

log_line "status=passed"
log_line "result=stock-control init_boot_a persistent flash booted Android successfully"
