#!/bin/bash
# Expose OS - attended N-SILVER Exact DirectScroll + real-text run from acm-163.
#
# @ref LLP 0126#nothing-phone-fleet — every phone command is pinned to
# N-SILVER's immutable serial and all runners share one filesystem lock.
# Keep byte-oriented marker matching deterministic across the builder and bench.

set -euo pipefail
export LC_ALL=C

SERIAL="00339362A000940"
EXPECTED_PRODUCT="FroggerPro"
EXPECTED_BUILD="2601281407"
EXPECTED_SLOT="_a"
# Pinned 2026-08-11 to image 201, the rung-8 prove-sampled DirectScroll successor to 193 (LLP 0163 / baca2dd; interior scroll frames flip-only), gate c438b484 reused from 587cfb4; boot.img 70a78f1c.
EXPECTED_IMAGE_SHA256="70a78f1ccb7652e98d5ebd289901102b41101760b11178b6e798cdd1082af6fd"
RUN_ROOT="${RUN_ROOT:-/home/ccheever/n-silver-scroll-201}"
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
[ -n "$EXPECTED_IMAGE_SHA256" ] ||
    die "PIN-BUMP REQUIRED: set EXPECTED_IMAGE_SHA256 to the reviewed image-188 hash"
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

cat <<'INSTRUCTIONS'

Attended DirectScroll observations for rung 5:
  1. Watch this terminal for scroll=armed and text=rasterizer-selected.
  2. Confirm the phone shows an eight-row list.
  3. Hold a finger on the list and drag up and down; the list should follow.
  4. Repeat with another Down/drag/Up sequence.
  5. Tap the host-owned orange DONE control to finish; otherwise the session
     ends cleanly after five minutes.

The runner records accepted phases, offsets, coalescing, and frame latency.
Your observation confirms the physical finger-to-list behavior.

INSTRUCTIONS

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
    deadline=$((SECONDS + 600))
    active=""
    while [ "$SECONDS" -lt "$deadline" ]; do
        for device in /dev/ttyACM0 /dev/ttyACM1 /dev/ttyACM2 /dev/ttyACM3; do
            if [ -e "$device" ] && [ "$device" != "$active" ]; then
                active="$device"
                echo "event=acm_open device=$device timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
                timeout 580 stdbuf -o0 cat "$device" || true
                active=""
            fi
        done
        sleep 1
    done
) > >(stdbuf -o0 tee "$EVIDENCE_ROOT/acm.log") 2>&1 &
ACM_PID="$!"

echo "event=fastboot_boot_begin timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" \
    >"$EVIDENCE_ROOT/timeline.txt"
timeout 180 fastboot -s "$SERIAL" boot "$BOOT_IMAGE" \
    >"$EVIDENCE_ROOT/fastboot-boot.txt" 2>&1
echo "event=fastboot_boot_returned timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" \
    >>"$EVIDENCE_ROOT/timeline.txt"

fastboot_was_absent=0
stock_returned_directly=0
# Image 188 gives the payload a 420-second outer ceiling and uses a bounded
# 10-second no-handoff dwell after DONE or the host's five-minute timeout.
for _ in $(seq 1 520); do
    if [ "$(adb -s "$SERIAL" get-state 2>/dev/null || true)" = "device" ] &&
        [ "$(adb -s "$SERIAL" shell getprop ro.build.version.incremental 2>/dev/null | tr -d '\r')" = "$EXPECTED_BUILD" ]; then
        stock_returned_directly=1
        echo "event=temporary_os_returned_directly_to_stock timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" \
            >>"$EVIDENCE_ROOT/timeline.txt"
        break
    fi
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
if [ "$stock_returned_directly" -ne 1 ] &&
    fastboot devices | awk -v serial="$SERIAL" '$1 == serial { found = 1 } END { exit !found }'; then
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

kill "$ACM_PID" 2>/dev/null || true
wait "$ACM_PID" 2>/dev/null || true
ACM_PID=""

{
    if grep -Fq "text=rasterizer-selected mode=exposure-sans" "$EVIDENCE_ROOT/acm.log"; then
        echo "text_rasterizer_selected=yes"
    else
        echo "text_rasterizer_selected=no"
    fi
    if grep -Eq "payload_exact_touch_begin .* haptic_mode=off glyph_mode=off run_target=direct-scroll" "$EVIDENCE_ROOT/acm.log"; then
        echo "direct_scroll_target_admitted=yes"
    else
        echo "direct_scroll_target_admitted=no"
    fi
    if grep -Eq "scroll=armed items=8 offset=48\.000 region=" "$EVIDENCE_ROOT/acm.log"; then
        echo "scroll_armed=yes"
    else
        echo "scroll_armed=no"
    fi
    accepted_scroll_events="$(grep -Fc 'scroll=accepted phase=' "$EVIDENCE_ROOT/acm.log" || true)"
    latency_frames="$(grep -Fc 'scroll=frame-latency ms=' "$EVIDENCE_ROOT/acm.log" || true)"
    missed_scroll_downs="$(grep -Fc 'touch=miss target=direct-scroll' "$EVIDENCE_ROOT/acm.log" || true)"
    echo "accepted_scroll_events=$accepted_scroll_events"
    echo "scroll_latency_frames=$latency_frames"
    echo "missed_scroll_downs=$missed_scroll_downs"
    grep -F 'scroll=accepted phase=' "$EVIDENCE_ROOT/acm.log" |
        sed 's/^/scroll_accepted_line=/' || true
    grep -F 'scroll=latency-summary frames=' "$EVIDENCE_ROOT/acm.log" |
        sed 's/^/scroll_latency_summary=/' || true
    if grep -Fq "execution=stage0-noncredit result=passed target=direct-scroll" "$EVIDENCE_ROOT/acm.log"; then
        echo "direct_scroll_transaction_passed=yes"
    else
        echo "direct_scroll_transaction_passed=no"
    fi
    echo "scroll_physical_observation=owner-required"
    echo "text_visual_observation=owner-required"
} | tee "$EVIDENCE_ROOT/review.txt"

echo
echo "Evidence: $EVIDENCE_ROOT"
echo "Please report: (a) list follows held-finger drags up/down yes/no, (b) real curved text yes/no."
