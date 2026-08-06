#!/bin/bash
# Expose OS - attended N-SILVER real-touch run from the acm-163 lineage.
#
# @ref LLP 0126#nothing-phone-fleet — every phone command is pinned to
# N-SILVER's immutable serial and the session owns one filesystem lock.
# @ref LLP 0157#1-tappable-counter-with-haptic-feedback — the owner supplies
# exactly one bare-finger tap only after live telemetry says touch=waiting.

set -euo pipefail

SERIAL="00339362A000940"
EXPECTED_PRODUCT="FroggerPro"
EXPECTED_BUILD="2601281407"
EXPECTED_SLOT="_a"
EXPECTED_IMAGE_SHA256="d14a2a7a5144a93139a0b281d41d6c5edff347c7f53f9243a3f39b9f5baf06eb"
RUN_ROOT="${RUN_ROOT:-/home/ccheever/n-silver-real-touch}"
BOOT_IMAGE="${BOOT_IMAGE:-$RUN_ROOT/boot.img}"
LOCK_PATH="${N_SILVER_LOCK_PATH:-/home/ccheever/n-silver-phone.lock}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
EVIDENCE_ROOT="$RUN_ROOT/runs/$STAMP"
ACM_PID=""

die() {
    echo "ERROR: $*" >&2
    exit 1
}

cleanup() {
    if [ -n "$ACM_PID" ]; then
        kill "$ACM_PID" 2>/dev/null || true
        wait "$ACM_PID" 2>/dev/null || true
    fi
}
trap cleanup EXIT

[ "${1:-}" = "--execute" ] || die "pass --execute for the attended temporary boot"
command -v adb >/dev/null 2>&1 || die "adb is unavailable"
command -v fastboot >/dev/null 2>&1 || die "fastboot is unavailable"
command -v flock >/dev/null 2>&1 || die "flock is unavailable"
[ -f "$BOOT_IMAGE" ] || die "boot image is missing: $BOOT_IMAGE"
[ "$(sha256sum "$BOOT_IMAGE" | awk '{ print $1 }')" = "$EXPECTED_IMAGE_SHA256" ] ||
    die "boot image SHA-256 is not the reviewed acm-163-derived artifact"

mkdir -p "$EVIDENCE_ROOT"
exec 9>"$LOCK_PATH"
flock -n 9 || die "another session owns N-SILVER"
echo "$EVIDENCE_ROOT" >"$RUN_ROOT/LATEST"

mapfile -t adb_serials < <(adb devices | awk '$2 == "device" { print $1 }')
[ "${#adb_serials[@]}" -eq 1 ] || die "expected exactly one authorized ADB device"
[ "${adb_serials[0]}" = "$SERIAL" ] || die "the ADB device is not N-SILVER"

{
    echo "timestamp_utc=$STAMP"
    echo "serial=$SERIAL"
    echo "image=$BOOT_IMAGE"
    echo "image_sha256=$EXPECTED_IMAGE_SHA256"
    echo "product=$(adb -s "$SERIAL" shell getprop ro.product.device | tr -d '\r')"
    echo "build=$(adb -s "$SERIAL" shell getprop ro.build.version.incremental | tr -d '\r')"
    echo "slot=$(adb -s "$SERIAL" shell getprop ro.boot.slot_suffix | tr -d '\r')"
    echo "boot_completed=$(adb -s "$SERIAL" shell getprop sys.boot_completed | tr -d '\r')"
} >"$EVIDENCE_ROOT/preflight.txt"

grep -Fqx "product=$EXPECTED_PRODUCT" "$EVIDENCE_ROOT/preflight.txt" ||
    die "N-SILVER product changed"
grep -Fqx "build=$EXPECTED_BUILD" "$EVIDENCE_ROOT/preflight.txt" ||
    die "N-SILVER installed build changed"
grep -Fqx "slot=$EXPECTED_SLOT" "$EVIDENCE_ROOT/preflight.txt" ||
    die "N-SILVER active slot changed"

adb -s "$SERIAL" reboot bootloader
for _ in $(seq 1 45); do
    fastboot devices | awk -v serial="$SERIAL" '$1 == serial { found = 1 } END { exit !found }' && break
    sleep 1
done
fastboot devices | awk -v serial="$SERIAL" '$1 == serial { found = 1 } END { exit !found }' ||
    die "N-SILVER did not enter fastboot"

{
    fastboot -s "$SERIAL" getvar product
    fastboot -s "$SERIAL" getvar current-slot
    fastboot -s "$SERIAL" getvar unlocked
    fastboot -s "$SERIAL" getvar secure
} >"$EVIDENCE_ROOT/fastboot-vars.txt" 2>&1
grep -Fq "product: $EXPECTED_PRODUCT" "$EVIDENCE_ROOT/fastboot-vars.txt" ||
    die "fastboot product is not N-SILVER"
grep -Fq "current-slot: a" "$EVIDENCE_ROOT/fastboot-vars.txt" ||
    die "fastboot current slot changed"
grep -Fq "unlocked: yes" "$EVIDENCE_ROOT/fastboot-vars.txt" ||
    die "N-SILVER bootloader is not unlocked"

(
    deadline=$((SECONDS + 300))
    active=""
    while [ "$SECONDS" -lt "$deadline" ]; do
        for device in /dev/ttyACM0 /dev/ttyACM1 /dev/ttyACM2 /dev/ttyACM3; do
            if [ -e "$device" ] && [ "$device" != "$active" ]; then
                active="$device"
                echo "event=acm_open device=$device timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
                timeout 280 stdbuf -o0 cat "$device" || true
                active=""
            fi
        done
        sleep 1
    done
) >"$EVIDENCE_ROOT/acm.log" 2>&1 &
ACM_PID="$!"

echo "event=fastboot_boot_begin timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" \
    >"$EVIDENCE_ROOT/timeline.txt"
timeout 180 fastboot -s "$SERIAL" boot "$BOOT_IMAGE" \
    >"$EVIDENCE_ROOT/fastboot-boot.txt" 2>&1
echo "event=fastboot_boot_returned timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" \
    >>"$EVIDENCE_ROOT/timeline.txt"

fastboot_was_absent=0
# acm-163 begins its 180-second control dwell after a payload that may itself
# run for 180 seconds, so allow the complete inherited lifecycle to return.
for _ in $(seq 1 520); do
    if fastboot devices | awk -v serial="$SERIAL" '$1 == serial { found = 1 } END { exit !found }'; then
        if [ "$fastboot_was_absent" -ne 1 ]; then
            sleep 1
            continue
        fi
        echo "event=temporary_os_returned_to_fastboot timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" \
            >>"$EVIDENCE_ROOT/timeline.txt"
        break
    fi
    fastboot_was_absent=1
    sleep 1
done

sleep 3
if fastboot devices | awk -v serial="$SERIAL" '$1 == serial { found = 1 } END { exit !found }'; then
    fastboot -s "$SERIAL" reboot >"$EVIDENCE_ROOT/fastboot-reboot.txt" 2>&1
    echo "event=stock_reboot_requested timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" \
        >>"$EVIDENCE_ROOT/timeline.txt"
fi

for _ in $(seq 1 120); do
    [ "$(adb -s "$SERIAL" get-state 2>/dev/null || true)" = "device" ] && break
    sleep 1
done
if [ "$(adb -s "$SERIAL" get-state 2>/dev/null || true)" = "device" ]; then
    echo "event=stock_adb_returned timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" \
        >>"$EVIDENCE_ROOT/timeline.txt"
else
    echo "event=stock_adb_not_seen timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" \
        >>"$EVIDENCE_ROOT/timeline.txt"
fi

echo "$EVIDENCE_ROOT"
