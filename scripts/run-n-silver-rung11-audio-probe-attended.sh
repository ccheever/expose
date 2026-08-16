#!/bin/bash
# Expose OS - N-SILVER rung 11 "Sound" Phase 1 audio-probe temporary boot.
#
# Zero-input probe: it loads the AudioReach closure, brings up the ADSP, dumps
# ALSA state + tinymix controls, and attempts a bare tinyplay. It DOES emit
# sound if anything works, so a positive is owner-confirmable later; the runner
# captures the full ACM/stage0 probe log and returns the phone to `device`.
#
# @ref LLP 0126#nothing-phone-fleet - every phone command is pinned to
# N-SILVER's immutable serial and all runners share one filesystem lock.
# @ref LLP 0157#11-sound - the machine log records enumeration + stream open
# facts; only an attended re-run can confirm whether a tone was audible.

set -euo pipefail

SERIAL="00339362A000940"
EXPECTED_PRODUCT="FroggerPro"
EXPECTED_BUILD="2601281407"
EXPECTED_SLOT="_a"
EXPECTED_IMAGE_SHA256="${EXPECTED_IMAGE_SHA256:?set EXPECTED_IMAGE_SHA256 to the reviewed image hash}"
RUN_ROOT="${RUN_ROOT:-/home/ccheever/n-silver-rung11-audio}"
BOOT_IMAGE="${BOOT_IMAGE:-$RUN_ROOT/boot.img}"
LOCK_PATH="${N_SILVER_LOCK_PATH:-/home/ccheever/n-silver-phone.lock}"
CAPTURE_SECONDS="${CAPTURE_SECONDS:-500}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
EVIDENCE_ROOT="$RUN_ROOT/runs/$STAMP"
ACM_PID=""

die() { echo "ERROR: $*" >&2; exit 1; }
cleanup() {
    if [ -n "$ACM_PID" ]; then
        kill "$ACM_PID" 2>/dev/null || true
        wait "$ACM_PID" 2>/dev/null || true
    fi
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
} >"$EVIDENCE_ROOT/preflight.txt"
grep -Fqx "product=$EXPECTED_PRODUCT" "$EVIDENCE_ROOT/preflight.txt" ||
    die "N-SILVER product changed"
grep -Fqx "build=$EXPECTED_BUILD" "$EVIDENCE_ROOT/preflight.txt" ||
    die "N-SILVER installed build changed"
grep -Fqx "slot=$EXPECTED_SLOT" "$EVIDENCE_ROOT/preflight.txt" ||
    die "N-SILVER active slot changed"

adb -s "$SERIAL" reboot bootloader
for _ in $(seq 1 45); do
    fastboot devices | awk -v s="$SERIAL" '$1 == s {f=1} END{exit !f}' && break
    sleep 1
done
fastboot devices | awk -v s="$SERIAL" '$1 == s {f=1} END{exit !f}' ||
    die "N-SILVER did not enter fastboot"
{
    fastboot -s "$SERIAL" getvar product
    fastboot -s "$SERIAL" getvar current-slot
    fastboot -s "$SERIAL" getvar unlocked
} >"$EVIDENCE_ROOT/fastboot-vars.txt" 2>&1
grep -Fq "product: $EXPECTED_PRODUCT" "$EVIDENCE_ROOT/fastboot-vars.txt" ||
    die "fastboot product is not N-SILVER"
grep -Fq "current-slot: a" "$EVIDENCE_ROOT/fastboot-vars.txt" ||
    die "fastboot current slot changed"
grep -Fq "unlocked: yes" "$EVIDENCE_ROOT/fastboot-vars.txt" ||
    die "N-SILVER bootloader is not unlocked"

# Capture the ACM/stage0 probe log for the whole control window.
(
    deadline=$((SECONDS + CAPTURE_SECONDS))
    active=""
    while [ "$SECONDS" -lt "$deadline" ]; do
        for device in /dev/ttyACM0 /dev/ttyACM1 /dev/ttyACM2 /dev/ttyACM3; do
            if [ -e "$device" ] && [ "$device" != "$active" ]; then
                active="$device"
                echo "event=acm_open device=$device timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
                timeout "$CAPTURE_SECONDS" stdbuf -o0 cat "$device" || true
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

stock_returned_directly=0
fastboot_was_absent=0
for _ in $(seq 1 "$((CAPTURE_SECONDS + 40))"); do
    if [ "$(adb -s "$SERIAL" get-state 2>/dev/null || true)" = "device" ] &&
        [ "$(adb -s "$SERIAL" shell getprop ro.build.version.incremental 2>/dev/null | tr -d '\r')" = "$EXPECTED_BUILD" ]; then
        stock_returned_directly=1
        echo "event=temporary_os_returned_directly_to_stock timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" \
            >>"$EVIDENCE_ROOT/timeline.txt"
        break
    fi
    if fastboot devices | awk -v s="$SERIAL" '$1 == s {f=1} END{exit !f}'; then
        if [ "$fastboot_was_absent" -ne 1 ]; then sleep 1; continue; fi
        echo "event=temporary_os_returned_to_fastboot timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" \
            >>"$EVIDENCE_ROOT/timeline.txt"
        break
    fi
    fastboot_was_absent=1
    sleep 1
done

sleep 3
if [ "$stock_returned_directly" -ne 1 ] &&
    fastboot devices | awk -v s="$SERIAL" '$1 == s {f=1} END{exit !f}'; then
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

# --- Machine review of the probe log ---
LOG="$EVIDENCE_ROOT/acm.log"
{
    echo "=== ADSP / remoteproc ==="
    grep -E "remoteproc|q6v5|adsp|is now up|pil|subsys" "$LOG" | grep -iE "remoteproc0|now up|state|adsp|q6v5" | head -40
    echo "=== module load summary (init) ==="
    grep -E "stage0_module_load_done|payload.*mod_|event=payload_stat.*sys/module" "$LOG" | head -60
    echo "=== APM up / machine / deferred / bind ==="
    grep -E "apm|deferred|register_card|Sound|msm_asoc|label=deferred|label=sound_|label=sun_|label=lpass_cdc|label=fsa_|label=usbss_|label=mod_|label=codec_|waiting_for_supplier|driver_override|probe_|load_ko|write_file_text|failed|modalias|compat" "$LOG" | head -200
    echo "=== /dev/snd + /proc/asound/cards + pcm ==="
    grep -E "label=dev_snd|label=asound_cards|label=asound_pcm|label=asound_devices|label=asound_card0_id" "$LOG" | head -80
    echo "=== tinymix dump result ==="
    grep -E "event=payload_tinymix_result|label=amix_dump|event=payload_tool_output label=amix" "$LOG" | head -120
    echo "=== TINYPLAY VERDICT ==="
    grep -E "event=payload_tinyplay_result|label=aplay_|event=payload_tool_output label=aplay" "$LOG" | head -80
    echo "=== fail-fast / unknown-command sanity ==="
    grep -E "payload_fail_fast_stop|payload_unknown_command|payload_command_failed" "$LOG" | head -20
} | tee "$EVIDENCE_ROOT/review.txt"

echo
echo "Full probe log: $LOG"
echo "Evidence dir:   $EVIDENCE_ROOT"
echo "NOTE: a bare tinyplay that opened+ran with tinyplay_result status=0 signal=0"
echo "timed_out=0 but no audible tone strongly implies the ACDB/graph is load-bearing."
echo "An attended re-run (owner listening) confirms audible vs silent."
