#!/usr/bin/env bash
# N-BLACK-CASE rung-7b attended cold-boot and exact-stock restore runner.
#
# Usage:
#   run-n-black-case-rung7b-attended.sh --preflight [bundle-dir]
#   run-n-black-case-rung7b-attended.sh --temporary-boot [bundle-dir]
#   run-n-black-case-rung7b-attended.sh --flash [bundle-dir]
#   run-n-black-case-rung7b-attended.sh --restore [bundle-dir]
#   run-n-black-case-rung7b-attended.sh --verify-stock [bundle-dir]
#
# --flash writes only boot_a and deliberately leaves the phone in the
# bootloader. The owner then selects Power off, disconnects USB, and presses
# Power. That physical, untethered power-on is the rung-7b observation.
# @ref LLP 0162#65-stage-7b--completed-on-n-black-case-only — boot_a is the sole experimental
# partition and exact stock restoration is immediate after observation.

set -euo pipefail

SERIAL="00333366J002730"
EXPECTED_PRODUCT="FroggerPro"
EXPECTED_BUILD="2604241447"
EXPECTED_SLOT="a"
EXPECTED_FINGERPRINT="Nothing/FroggerProEEA/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2604241447:user/release-keys"
EXPECTED_PROC_VERSION_FRAGMENT="6.6.92-android15-8-g3637f4904cf5-ab13944661-4k"
EXPECTED_BOOT_SIZE="0x6000000"
CANDIDATE_SHA256="fb7c6b002649a22658185c19d21e22bb4b21b967b7cb3dcee961fa500e392377"
STOCK_SHA256="9fd6503e2e8fd464b76cb1ce890050be2d0f8dec725bca86fdf935dac484beb6"
EXPECTED_IMAGE_SIZE="100663296"

ADB="${ADB:-$HOME/Library/Android/sdk/platform-tools/adb}"
FASTBOOT="${FASTBOOT:-$HOME/Library/Android/sdk/platform-tools/fastboot}"
TIMEOUT="${TIMEOUT:-/opt/homebrew/bin/timeout}"
STDBUF="${STDBUF:-/usr/bin/stdbuf}"
RUN_ROOT="${RUN_ROOT:-$HOME/expose-build/firmware/nothing-4a-pro/n-black-case-7b}"
CANDIDATE_IMAGE="${CANDIDATE_IMAGE:-$RUN_ROOT/images/rung7b-cold-boot-012.img}"
STOCK_IMAGE="${STOCK_IMAGE:-$RUN_ROOT/images/restore-stock-boot_a.img}"
MODE="${1:-}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
BUNDLE="${2:-$RUN_ROOT/bundles/$STAMP-${MODE#--}}"
SUMMARY="$BUNDLE/summary.txt"
ACM_PID=""

die() {
    printf 'ERROR: %s\n' "$*" >&2
    exit 1
}

record() {
    printf '%s\n' "$*" | tee -a "$SUMMARY"
}

require_file() {
    [ -f "$1" ] || die "missing file: $1"
}

image_sha256() {
    shasum -a 256 "$1" | awk '{ print $1 }'
}

image_size() {
    stat -f %z "$1"
}

verify_image() {
    local name="$1" path="$2" expected_sha="$3"
    require_file "$path"
    [ "$(image_size "$path")" = "$EXPECTED_IMAGE_SIZE" ] ||
        die "$name image size mismatch: $path"
    [ "$(image_sha256 "$path")" = "$expected_sha" ] ||
        die "$name image SHA-256 mismatch: $path"
    record "$name.path=$path"
    record "$name.sha256=$expected_sha"
    record "$name.size=$EXPECTED_IMAGE_SIZE"
}

fastboot_present() {
    "$FASTBOOT" devices </dev/null 2>/dev/null |
        awk -v serial="$SERIAL" '$1 == serial { found = 1 } END { exit !found }'
}

capture_serial_nodes() {
    local node
    for node in /dev/cu.usbmodem* /dev/tty.usbmodem*; do
        if [ -e "$node" ]; then
            printf '%s\n' "$node"
        fi
    done
    return 0
}

resolve_fresh_console() {
    capture_serial_nodes | awk '/\/cu\.usbmodem/ { print; exit }'
}

start_acm_capture() {
    (
        local reader_pid="" device="" deadline
        stop_reader() {
            if [ -n "$reader_pid" ]; then
                kill "$reader_pid" 2>/dev/null || true
                wait "$reader_pid" 2>/dev/null || true
            fi
            exit 0
        }
        trap stop_reader TERM INT
        deadline=$((SECONDS + 680))
        printf 'event=acm_wait_begin timestamp_utc=%s\n' "$(date -u +%Y%m%dT%H%M%SZ)"
        while [ "$SECONDS" -lt "$deadline" ]; do
            device="$(resolve_fresh_console)"
            if [ -z "$device" ] || [ ! -e "$device" ]; then
                sleep 1
                continue
            fi
            printf '%s\n' "$device" >"$BUNDLE/acm-device.txt"
            printf 'event=acm_open device=%s timestamp_utc=%s\n' \
                "$device" "$(date -u +%Y%m%dT%H%M%SZ)"
            /bin/stty -f "$device" 115200 raw -echo >"$BUNDLE/acm-stty.txt" 2>&1 || true
            "$TIMEOUT" 650 "$STDBUF" -o0 /bin/cat "$device" 2>/dev/null &
            reader_pid="$!"
            wait "$reader_pid" 2>/dev/null || true
            reader_pid=""
            printf 'event=acm_closed device=%s timestamp_utc=%s\n' \
                "$device" "$(date -u +%Y%m%dT%H%M%SZ)"
            sleep 1
        done
    ) >"$BUNDLE/acm.log" 2>&1 &
    ACM_PID="$!"
}

stop_acm_capture() {
    [ -n "$ACM_PID" ] || return 0
    kill "$ACM_PID" 2>/dev/null || true
    for _ in 1 2 3; do
        kill -0 "$ACM_PID" 2>/dev/null || break
        sleep 1
    done
    if kill -0 "$ACM_PID" 2>/dev/null; then
        kill -9 "$ACM_PID" 2>/dev/null || true
    fi
    wait "$ACM_PID" 2>/dev/null || true
    ACM_PID=""
}

cleanup() {
    stop_acm_capture
}
trap cleanup EXIT INT TERM

wait_fastboot() {
    local seconds="${1:-90}"
    for _ in $(seq 1 "$seconds"); do
        fastboot_present && return 0
        sleep 1
    done
    return 1
}

wait_adb_boot_completed() {
    local seconds="${1:-300}"
    for _ in $(seq 1 "$seconds"); do
        if [ "$("$ADB" -s "$SERIAL" get-state </dev/null 2>/dev/null || true)" = device ] &&
            [ "$("$ADB" -s "$SERIAL" shell getprop sys.boot_completed </dev/null 2>/dev/null | tr -d '\r')" = 1 ]; then
            return 0
        fi
        sleep 1
    done
    return 1
}

capture_adb_baseline() {
    "$ADB" devices -l </dev/null >"$BUNDLE/adb-devices.txt" 2>&1
    grep -Eq "^$SERIAL[[:space:]]+device([[:space:]]|$)" "$BUNDLE/adb-devices.txt" ||
        die "$SERIAL is not the sole expected ADB target"

    "$ADB" -s "$SERIAL" shell getprop </dev/null >"$BUNDLE/getprop.txt"
    "$ADB" -s "$SERIAL" shell cat /proc/version </dev/null >"$BUNDLE/proc-version.txt"
    "$ADB" -s "$SERIAL" shell dumpsys battery </dev/null >"$BUNDLE/battery.txt"

    local build slot fingerprint device_state proc_version level
    build="$("$ADB" -s "$SERIAL" shell getprop ro.build.version.incremental </dev/null | tr -d '\r')"
    slot="$("$ADB" -s "$SERIAL" shell getprop ro.boot.slot_suffix </dev/null | tr -d '\r_')"
    fingerprint="$("$ADB" -s "$SERIAL" shell getprop ro.build.fingerprint </dev/null | tr -d '\r')"
    device_state="$("$ADB" -s "$SERIAL" shell getprop ro.boot.vbmeta.device_state </dev/null | tr -d '\r')"
    proc_version="$(tr -d '\r\n' <"$BUNDLE/proc-version.txt")"
    level="$(awk '/^[[:space:]]*level:/ { print $2; exit }' "$BUNDLE/battery.txt")"

    [ "$build" = "$EXPECTED_BUILD" ] || die "installed build drifted: $build"
    [ "$slot" = "$EXPECTED_SLOT" ] || die "active slot drifted: $slot"
    [ "$fingerprint" = "$EXPECTED_FINGERPRINT" ] || die "stock fingerprint drifted: $fingerprint"
    [ "$device_state" = unlocked ] || die "bootloader state drifted: $device_state"
    case "$proc_version" in
        *"$EXPECTED_PROC_VERSION_FRAGMENT"*) ;;
        *) die "stock /proc/version drifted" ;;
    esac
    [ -n "$level" ] && [ "$level" -ge 50 ] || die "battery below 50% or unreadable: $level"

    record "adb.serial=$SERIAL"
    record "adb.build=$build"
    record "adb.slot=$slot"
    record "adb.fingerprint=$fingerprint"
    record "adb.device_state=$device_state"
    record "adb.battery_level=$level"
    record "adb.proc_version=$proc_version"
}

capture_previous_boot_evidence() {
    "$ADB" -s "$SERIAL" logcat -L -b all -d </dev/null \
        >"$BUNDLE/previous-boot-logcat.txt" 2>&1 || true
    "$ADB" -s "$SERIAL" shell ls -la /sys/fs/pstore </dev/null \
        >"$BUNDLE/previous-boot-pstore-list.txt" 2>&1 || true
    "$ADB" -s "$SERIAL" shell \
        'for file in /sys/fs/pstore/*; do [ -f "$file" ] || continue; echo "===== $file"; cat "$file"; done' \
        </dev/null >"$BUNDLE/previous-boot-pstore.txt" 2>&1 || true
}

enter_fastboot() {
    "$ADB" -s "$SERIAL" reboot bootloader </dev/null >"$BUNDLE/adb-reboot-bootloader.txt" 2>&1
    wait_fastboot 90 || die "$SERIAL did not enter bootloader fastboot"
}

fastboot_getvar() {
    local name="$1" file="$2"
    "$FASTBOOT" -s "$SERIAL" getvar "$name" </dev/null >"$file" 2>&1
}

capture_fastboot_baseline() {
    fastboot_present || die "$SERIAL is not in fastboot"
    "$FASTBOOT" devices </dev/null >"$BUNDLE/fastboot-devices.txt" 2>&1
    fastboot_getvar product "$BUNDLE/fastboot-product.txt"
    fastboot_getvar current-slot "$BUNDLE/fastboot-current-slot.txt"
    fastboot_getvar unlocked "$BUNDLE/fastboot-unlocked.txt"
    fastboot_getvar is-userspace "$BUNDLE/fastboot-is-userspace.txt"
    fastboot_getvar partition-size:boot_a "$BUNDLE/fastboot-boot-a-size.txt"
    fastboot_getvar battery-voltage "$BUNDLE/fastboot-battery-voltage.txt"

    grep -Eq "product:[[:space:]]*$EXPECTED_PRODUCT" "$BUNDLE/fastboot-product.txt" ||
        die "fastboot product mismatch"
    grep -Eq "current-slot:[[:space:]]*_?$EXPECTED_SLOT" "$BUNDLE/fastboot-current-slot.txt" ||
        die "fastboot slot mismatch"
    grep -Eq 'unlocked:[[:space:]]*yes' "$BUNDLE/fastboot-unlocked.txt" ||
        die "fastboot reports a locked bootloader"
    grep -Eq 'is-userspace:[[:space:]]*no' "$BUNDLE/fastboot-is-userspace.txt" ||
        die "target is userspace fastboot, not bootloader fastboot"
    grep -Eqi "partition-size:boot_a:[[:space:]]*$EXPECTED_BOOT_SIZE" "$BUNDLE/fastboot-boot-a-size.txt" ||
        die "boot_a size mismatch"

    record "fastboot.serial=$SERIAL"
    record "fastboot.product=$EXPECTED_PRODUCT"
    record "fastboot.slot=$EXPECTED_SLOT"
    record "fastboot.unlocked=yes"
    record "fastboot.boot_a_size=$EXPECTED_BOOT_SIZE"
}

return_stock_from_fastboot() {
    "$FASTBOOT" -s "$SERIAL" reboot </dev/null >"$BUNDLE/fastboot-reboot-stock.txt" 2>&1
    wait_adb_boot_completed 300 || die "stock Android did not return within 300 seconds"
    capture_adb_baseline
}

verify_common() {
    require_file "$ADB"
    require_file "$FASTBOOT"
    mkdir -p "$BUNDLE"
    : >>"$SUMMARY"
    record "timestamp_utc=$STAMP"
    record "mode=$MODE"
    record "bundle=$BUNDLE"
    record "write_scope=boot_a-only"
    record "forbidden=boot_b,set_active,init_boot,vendor_boot,dtbo,vbmeta,metadata"
    verify_image candidate "$CANDIDATE_IMAGE" "$CANDIDATE_SHA256"
    verify_image stock_boot_a "$STOCK_IMAGE" "$STOCK_SHA256"
}

temporary_boot() {
    local started_at ended_at elapsed_seconds preexisting_acm

    capture_adb_baseline
    enter_fastboot
    capture_fastboot_baseline
    require_file "$TIMEOUT"
    require_file "$STDBUF"
    preexisting_acm="$(capture_serial_nodes)"
    if [ -n "$preexisting_acm" ]; then
        printf '%s\n' "$preexisting_acm" >"$BUNDLE/preexisting-acm.txt"
        die "preexisting usbmodem node makes stage0 ACM attribution ambiguous"
    fi
    start_acm_capture
    started_at="$(date +%s)"
    "$FASTBOOT" -s "$SERIAL" boot "$CANDIDATE_IMAGE" </dev/null >"$BUNDLE/fastboot-boot-candidate.txt" 2>&1 ||
        die "temporary fastboot boot failed"
    record "temporary_boot.sent=yes"
    record "operator_action=drag the Expose list; DONE is deliberately disabled; wait for bounded timeout"

    local left_fastboot=0 result=none
    for _ in $(seq 1 620); do
        if fastboot_present; then
            if [ "$left_fastboot" = 1 ]; then result=fastboot; break; fi
        else
            left_fastboot=1
        fi
        if [ "$("$ADB" -s "$SERIAL" get-state </dev/null 2>/dev/null || true)" = device ]; then
            result=adb
            break
        fi
        sleep 1
    done
    ended_at="$(date +%s)"
    elapsed_seconds=$((ended_at - started_at))
    sleep 2
    stop_acm_capture
    grep -aE 'EXACTPHONE|payload_|execution=|touch=|scroll=|error=|result=failed' \
        "$BUNDLE/acm.log" >"$BUNDLE/acm-diagnostic.txt" 2>/dev/null || true
    record "temporary_boot.return=$result"
    record "temporary_boot.elapsed_seconds=$elapsed_seconds"
    record "temporary_boot.acm_log=$BUNDLE/acm.log"
    [ "$result" != none ] || die "temporary image did not return within 620 seconds"
    if [ "$result" = fastboot ]; then
        return_stock_from_fastboot
    else
        wait_adb_boot_completed 300 || die "Android returned but did not complete boot"
        capture_adb_baseline
    fi
    capture_previous_boot_evidence
    record "temporary_boot.recovered_stock=yes"
}

flash_candidate() {
    capture_adb_baseline
    enter_fastboot
    capture_fastboot_baseline
    "$FASTBOOT" -s "$SERIAL" flash boot_a "$CANDIDATE_IMAGE" </dev/null >"$BUNDLE/fastboot-flash-boot_a-candidate.txt" 2>&1 ||
        die "candidate boot_a flash failed"
    record "mutation=flash boot_a candidate"
    record "candidate_flash=passed"
    record "device_state=fastboot-awaiting-physical-power-off"
    record "next=select Power off physically; disconnect USB; press Power; observe Expose; reconnect USB"
}

restore_stock() {
    capture_fastboot_baseline
    "$FASTBOOT" -s "$SERIAL" flash boot_a "$STOCK_IMAGE" </dev/null >"$BUNDLE/fastboot-flash-boot_a-stock.txt" 2>&1 ||
        die "exact stock boot_a restore failed"
    record "mutation=flash boot_a exact stock"
    record "stock_restore_flash=passed"
    return_stock_from_fastboot
    record "stock_restore_android=passed"
}

case "$MODE" in
    --preflight)
        verify_common
        capture_adb_baseline
        record "preflight=passed"
        ;;
    --temporary-boot)
        verify_common
        temporary_boot
        ;;
    --flash)
        verify_common
        flash_candidate
        ;;
    --restore)
        verify_common
        restore_stock
        ;;
    --verify-stock)
        verify_common
        wait_adb_boot_completed 30 || die "stock Android is not boot-complete"
        capture_adb_baseline
        record "stock_verify=passed"
        ;;
    *)
        die "usage: $0 --preflight|--temporary-boot|--flash|--restore|--verify-stock [bundle-dir]"
        ;;
esac
