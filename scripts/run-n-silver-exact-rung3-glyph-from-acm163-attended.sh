#!/bin/bash
# Expose OS - attended N-SILVER Exact Glyph + haptic + real-text run from acm-163.
#
# @ref LLP 0126#nothing-phone-fleet — every phone command is pinned to
# N-SILVER's immutable serial and all runners share one filesystem lock.
# @ref LLP 0157#3-glyph — the owner confirms the verified AW20144-owned node
# set visibly lights and returns to off after each accepted genuine tap.
# @ref LLP 0157#1-tappable-counter-with-haptic-feedback — the owner supplies
# repeated bare-finger taps and reports whether the phone physically clicks.
# @ref LLP 0157#2-real-text — the owner confirms the Count labels are real glyphs.

set -euo pipefail

SERIAL="00339362A000940"
EXPECTED_PRODUCT="FroggerPro"
EXPECTED_BUILD="2601281407"
EXPECTED_SLOT="_a"
# PIN-BUMP REQUIRED before attended run: set the reviewed image-187 SHA-256.
EXPECTED_IMAGE_SHA256=""
RUN_ROOT="${RUN_ROOT:-/home/ccheever/n-silver-glyph-187}"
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
    die "PIN-BUMP REQUIRED: set EXPECTED_IMAGE_SHA256 to the reviewed image-187 hash"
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

Attended observations for rungs 1b, 2, and 3:
  1. Watch this terminal for glyph=armed, text=rasterizer-selected, and
     touch=waiting.
  2. Confirm the phone shows Count: 0 with ordinary curved font glyphs.
  3. Tap Increment several times with a bare finger.
  4. Notice whether each accepted tap gives one short physical click/buzz.
  5. Confirm the Glyph visibly lights once and returns fully off per tap.
  6. Confirm the display advances Count: 0 -> 1 -> 2 -> 3, etc.
  7. Tap the orange DONE button to finish; otherwise it times out after 5 min.

The runner records software evidence, but only your physical observations can
complete the haptic, visible-text, and visible-Glyph acceptance boundaries.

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
# Image 187 gives the payload a 420-second outer ceiling and uses a bounded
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
    if grep -Eq "payload_exact_touch_begin .* glyph_mode=glyph-aw20144" "$EVIDENCE_ROOT/acm.log"; then
        echo "glyph_mode_admitted=yes"
    else
        echo "glyph_mode_admitted=no"
    fi
    if grep -Fq "touch=down" "$EVIDENCE_ROOT/acm.log" &&
        grep -Fq "frame=count-1 atomic_submit=accepted" "$EVIDENCE_ROOT/acm.log" &&
        grep -Fq "execution=stage0-noncredit result=passed" "$EVIDENCE_ROOT/acm.log"; then
        echo "real_touch_exact_transaction_passed=yes"
    else
        echo "real_touch_exact_transaction_passed=no"
    fi
    if grep -Fq "haptic=armed mode=rt6010-stock-rtp" "$EVIDENCE_ROOT/acm.log"; then
        echo "rt6010_stock_rtp_armed=yes"
    else
        echo "rt6010_stock_rtp_armed=no"
    fi
    if grep -Eq "haptic=playback-started mode=rt6010-stock-rtp .* rtp_bytes=100 .* gain=127 play_readback=[1-9][0-9]*" "$EVIDENCE_ROOT/acm.log" &&
        grep -Eq "haptic=pulse-complete mode=rt6010-stock-rtp .* rtp_bytes=100 .* gain=127 .*play_start_readback=[1-9][0-9]* play_stop_readback=0" "$EVIDENCE_ROOT/acm.log"; then
        echo "haptic_software_pulse=rt6010-rtp-playback-confirmed-stopped"
    elif grep -Fq "haptic=unavailable" "$EVIDENCE_ROOT/acm.log"; then
        echo "haptic_software_pulse=unavailable"
    else
        echo "haptic_software_pulse=no-terminal-marker"
    fi
    glyph_i2c_inventory_count="$(grep -Fc 'glyph=i2c-device ' "$EVIDENCE_ROOT/acm.log" || true)"
    echo "glyph_i2c_inventory_count=$glyph_i2c_inventory_count"
    grep -F 'glyph=i2c-device ' "$EVIDENCE_ROOT/acm.log" |
        sed 's/^/glyph_i2c_inventory_line=/' || true
    if grep -Eq "glyph=armed mode=glyph-aw20144 node_count=[1-9][0-9]* nodes=[^ ]+ i2c=[^ ]+ max_brightness=[^ ]+ level=64 hold_ms=400" "$EVIDENCE_ROOT/acm.log"; then
        echo "glyph_aw20144_armed=yes"
    else
        echo "glyph_aw20144_armed=no"
    fi
    if grep -Eq "glyph=pulse-complete mode=glyph-aw20144 .* pulse_index=[1-9][0-9]* level=64 hold_ms=400 on_readback=64(,64)* off_readback=0(,0)*" "$EVIDENCE_ROOT/acm.log"; then
        echo "glyph_software_pulse=whole-bank-confirmed-off"
    elif grep -Fq "glyph=unavailable mode=glyph-aw20144" "$EVIDENCE_ROOT/acm.log"; then
        echo "glyph_software_pulse=unavailable"
    elif grep -Fq "glyph=pulse-failed mode=glyph-aw20144" "$EVIDENCE_ROOT/acm.log"; then
        echo "glyph_software_pulse=failed"
    else
        echo "glyph_software_pulse=no-terminal-marker"
    fi
    accepted_exact_taps="$(grep -Fc 'EXACTPHONE touch=accepted' "$EVIDENCE_ROOT/acm.log" || true)"
    missed_pointer_taps="$(grep -Fc 'EXACTPHONE touch=miss' "$EVIDENCE_ROOT/acm.log" || true)"
    echo "accepted_exact_taps=$accepted_exact_taps"
    echo "missed_pointer_taps=$missed_pointer_taps"
    echo "haptic_physical_observation=owner-required"
    echo "glyph_physical_observation=owner-required"
    echo "text_visual_observation=owner-required"
} | tee "$EVIDENCE_ROOT/review.txt"

echo
echo "Evidence: $EVIDENCE_ROOT"
echo "Please report: (a) click/buzz per accepted tap yes/no, (b) Glyph light/off per accepted tap yes/no, (c) real curved text yes/no."
