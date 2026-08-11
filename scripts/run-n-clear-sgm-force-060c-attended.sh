#!/bin/bash
# Expose OS - attended N-CLEAR SGM-force display discriminator.
#
# @ref LLP 0162#3-unit-selection — N-CLEAR's SGM-force display path held all
# five SGM38120 rails open through an accepted RM69260 commit — the config that
# lit N-SILVER — and was misjudged negative on num_bl_frames=0, a counter later
# proven not to track emission on this self-emissive panel. This run re-examines
# it with a MACHINE-DECIDABLE oracle: the payload emits the SGM rail-force
# result, the DRM/panel commit, and per-second emission samples over ACM, and
# holds a known non-black pattern for a fixed countdown window so a human
# observation is fair even across a blink. No partition is written.
# @ref LLP 0113#open-questions — the Nothing bootloader's fastboot reports the slot
# without the leading underscore ("current-slot: a"); getprop reports "_a".
#
# The result is decidable from acm.log even if the owner blinks; the owner's
# panel observation corroborates but is no longer the sole evidence.

set -euo pipefail

SERIAL="00339362A001843"            # N-CLEAR only; N-SILVER also lives on this bench
EXPECTED_PRODUCT="FroggerPro"
EXPECTED_BUILD="2601281407"
EXPECTED_SLOT="_a"
# Pinned by the build/stage step. The runner refuses any other bytes. Set to the
# ratified N-CLEAR display-discriminator image (see the image note in the run
# record); left as a placeholder until the base image is ratified and staged.
EXPECTED_IMAGE_SHA256="${EXPECTED_IMAGE_SHA256:-d86ffbc38d0f7246217a29bd8939f2ba6bea5c0b6157e5cf555383b6516ceb25}"
RUN_ROOT="${RUN_ROOT:-/home/ccheever/n-clear-sgm-display-hold}"
BOOT_IMAGE="${BOOT_IMAGE:-$RUN_ROOT/boot.img}"
LOCK_PATH="${N_CLEAR_LOCK_PATH:-/home/ccheever/n-clear-phone.lock}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
EVIDENCE_ROOT="$RUN_ROOT/runs/$STAMP"
# The payload holds its non-black pattern for a bounded countdown window; wait
# comfortably past that for the device to return on its own.
SESSION_WATCH_SECONDS=600

ACM_PID=""
SESSION_ACTIVE=0

die() {
    echo "ERROR: $*" >&2
    exit 1
}

serialpinned_fastboot_present() {
    fastboot devices | awk -v serial="$SERIAL" '$1 == serial { found = 1 } END { exit !found }'
}

# Bounded, ACM-INDEPENDENT recovery: never depends on the serial console, never
# loops unbounded, tolerates USB "Protocol error"/"Permission denied" flakiness.
# If the phone is in fastboot, reboot it; then wait a bounded time for stock.
recover_phone_bounded() {
    for _ in $(seq 1 20); do
        [ "$(adb -s "$SERIAL" get-state 2>/dev/null || true)" = "device" ] && return 0
        if serialpinned_fastboot_present; then
            fastboot -s "$SERIAL" reboot >/dev/null 2>&1 || true
        fi
        sleep 3
    done
    return 0
}

# Resolve the FRESHLY-enumerated Expose stage0 console, never a stale ttyACM
# left by a prior boot cycle. Prefers the stable by-id symlink (unique to serial
# expose-stage0-clear), then a node that appeared AFTER the pre-boot snapshot.
# @ref issues/20260809-s1b-token-write-uaccess.md — the stale-node-latch fix.
resolve_stage0_console() {
    local preexisting="$1" byid dev
    for byid in /dev/serial/by-id/*[Ss]tage0*[Cc]onsole* /dev/serial/by-id/*expose-stage0-clear*; do
        [ -e "$byid" ] || continue
        dev="$(readlink -f "$byid" 2>/dev/null)"
        [ -n "$dev" ] && [ -e "$dev" ] && { echo "$dev"; return 0; }
    done
    for dev in /dev/ttyACM0 /dev/ttyACM1 /dev/ttyACM2 /dev/ttyACM3; do
        [ -e "$dev" ] || continue
        case " $preexisting " in *" $dev "*) continue ;; esac
        echo "$dev"
        return 0
    done
    for dev in /dev/ttyACM0 /dev/ttyACM1 /dev/ttyACM2 /dev/ttyACM3; do
        [ -e "$dev" ] && { echo "$dev"; return 0; }
    done
    return 0
}

# Best-effort ACM evidence capture. Closes the flock fd in the child so a
# lingering capture can never hold N-CLEAR's lock after the runner exits; writes
# straight to acm.log (no tee); snapshots pre-boot ttyACM nodes and targets the
# FRESH console so evidence never comes from a stale node; gives up after 30
# consecutive failures instead of spinning under USB flakiness.
start_acm_capture() {
    local evdir="$1"
    (
        exec 9>&-
        # NB: an `x="$(pipeline)"` assignment whose pipeline exits non-zero (it
        # does when the last-checked node is absent) triggers `set -e` and would
        # KILL this subshell before it writes a single line — the empty-acm.log
        # regression. Use an explicit if-loop, which set -e exempts.
        preexisting=""
        for n in /dev/ttyACM0 /dev/ttyACM1 /dev/ttyACM2 /dev/ttyACM3; do
            if [ -e "$n" ]; then
                preexisting="$preexisting $n"
            fi
        done
        echo "event=acm_preexisting_nodes nodes=${preexisting:-none}"
        deadline=$((SECONDS + SESSION_WATCH_SECONDS + 40))
        consecutive_fail=0
        while [ "$SECONDS" -lt "$deadline" ]; do
            device="$(resolve_stage0_console "$preexisting")"
            if [ -z "$device" ] || [ ! -e "$device" ]; then
                consecutive_fail=$((consecutive_fail + 1))
                if [ "$consecutive_fail" -ge 30 ]; then
                    echo "event=acm_giving_up reason=no-fresh-console consecutive_fail=$consecutive_fail"
                    break
                fi
                sleep 1
                continue
            fi
            echo "$device" >"$evdir/acm-device.txt"
            echo "event=acm_open device=$device fresh=1"
            started=$SECONDS
            timeout 600 stdbuf -o0 cat "$device" 2>/dev/null || true
            if [ $((SECONDS - started)) -ge 3 ]; then
                consecutive_fail=0
            else
                consecutive_fail=$((consecutive_fail + 1))
                if [ "$consecutive_fail" -ge 30 ]; then
                    echo "event=acm_giving_up reason=port-unreadable consecutive_fail=$consecutive_fail"
                    break
                fi
            fi
            sleep 1
        done
    ) >"$evdir/acm.log" 2>&1 &
    ACM_PID="$!"
}

stop_acm_capture() {
    [ -n "$ACM_PID" ] || return 0
    kill "$ACM_PID" 2>/dev/null || true
    for _ in 1 2 3; do
        kill -0 "$ACM_PID" 2>/dev/null || break
        sleep 1
    done
    kill -9 "$ACM_PID" 2>/dev/null || true
    pkill -9 -P "$ACM_PID" 2>/dev/null || true
    wait "$ACM_PID" 2>/dev/null || true
    ACM_PID=""
}

cleanup() {
    stop_acm_capture
    if [ "$SESSION_ACTIVE" = "1" ]; then
        echo "cleanup: session was active — attempting bounded phone recovery" >&2
        recover_phone_bounded
    fi
    # fd 9 (the flock) is released automatically on exit; the ACM child does not
    # inherit it, so nothing is left holding N-CLEAR's lock.
}
trap cleanup EXIT

[ "${1:-}" = "--execute" ] || die "pass --execute for the attended temporary boot"
command -v adb >/dev/null 2>&1 || die "adb is unavailable"
command -v fastboot >/dev/null 2>&1 || die "fastboot is unavailable"
command -v flock >/dev/null 2>&1 || die "flock is unavailable"
case "$EXPECTED_IMAGE_SHA256" in
    @PIN_*) die "image SHA-256 is not pinned yet — ratify the N-CLEAR display image and pin it first" ;;
esac
[ -f "$BOOT_IMAGE" ] || die "boot image is missing: $BOOT_IMAGE"
[ "$(sha256sum "$BOOT_IMAGE" | awk '{ print $1 }')" = "$EXPECTED_IMAGE_SHA256" ] ||
    die "boot image SHA-256 is not the pinned N-CLEAR display artifact"

mkdir -p "$EVIDENCE_ROOT"
exec 9>"$LOCK_PATH"
flock -n 9 || die "another session owns N-CLEAR"

# N-CLEAR must be physically attached first (it is normally stored unplugged).
adb devices -l | grep -q "^${SERIAL}[[:space:]]" ||
    die "N-CLEAR ($SERIAL) is not attached and authorized on this host — plug it in and accept the ADB prompt"

{
    echo "timestamp_utc=$STAMP"
    echo "serial=$SERIAL"
    echo "image=$BOOT_IMAGE"
    echo "image_sha256=$EXPECTED_IMAGE_SHA256"
    echo "product=$(adb -s "$SERIAL" shell getprop ro.product.device | tr -d '\r')"
    echo "build=$(adb -s "$SERIAL" shell getprop ro.build.version.incremental | tr -d '\r')"
    echo "boot_completed=$(adb -s "$SERIAL" shell getprop sys.boot_completed | tr -d '\r')"
} >"$EVIDENCE_ROOT/preflight.txt"

grep -q "product=$EXPECTED_PRODUCT" "$EVIDENCE_ROOT/preflight.txt" ||
    die "unexpected product on $SERIAL"
grep -q "build=$EXPECTED_BUILD" "$EVIDENCE_ROOT/preflight.txt" ||
    die "unexpected installed build on $SERIAL"

cat <<'EOF'
Attended observation for the N-CLEAR display discriminator:
  1. Watch the PHONE PANEL from the moment it leaves the Nothing logo. The
     candidate outcome is any visible emission: a lit panel, the held non-black
     pattern, EXPOSE text, or any non-black state.
  2. The payload HOLDS its pattern for a fixed countdown window (watch the
     terminal for display_hold_countdown markers). "Completely dark the whole
     hold" is a decisive negative; a visible pattern is a decisive positive.
  3. The acm.log records the SGM rail-force result, the DRM commit, and
     per-sample emission state, so the run is decidable even if you blink.
EOF

echo "rebooting N-CLEAR to bootloader..."
SESSION_ACTIVE=1
adb -s "$SERIAL" reboot bootloader
for _ in $(seq 1 30); do
    serialpinned_fastboot_present && break
    sleep 2
done
serialpinned_fastboot_present || die "N-CLEAR did not enter fastboot"

{
    fastboot -s "$SERIAL" getvar product
    fastboot -s "$SERIAL" getvar current-slot
    fastboot -s "$SERIAL" getvar unlocked
} >"$EVIDENCE_ROOT/fastboot-vars.txt" 2>&1
# @ref LLP 0113#open-questions — fastboot prints "current-slot: a"; accept both
# the underscore-less bootloader form and the getprop "_a" form.
grep -Eq "current-slot: *_?${EXPECTED_SLOT#_}\$" "$EVIDENCE_ROOT/fastboot-vars.txt" ||
    die "N-CLEAR is not on slot ${EXPECTED_SLOT} — state drifted from baseline, aborting (no boot)"

echo "temporary boot of the display discriminator (writes nothing)..."
date -u +%Y%m%dT%H%M%SZ >"$EVIDENCE_ROOT/boot-started.txt"
start_acm_capture "$EVIDENCE_ROOT"
fastboot -s "$SERIAL" boot "$BOOT_IMAGE" >"$EVIDENCE_ROOT/fastboot-boot.txt" 2>&1

echo "session running — owner watches the panel; acm.log records the evidence."
returned=""
fastboot_was_absent=0
for _ in $(seq 1 "$SESSION_WATCH_SECONDS"); do
    if [ "$(adb -s "$SERIAL" get-state 2>/dev/null || true)" = "device" ] &&
        [ "$(adb -s "$SERIAL" shell getprop ro.build.version.incremental 2>/dev/null | tr -d '\r')" = "$EXPECTED_BUILD" ]; then
        returned="adb"
        break
    fi
    if serialpinned_fastboot_present; then
        if [ "$fastboot_was_absent" -eq 1 ]; then
            returned="fastboot"
            break
        fi
        sleep 1
        continue
    fi
    fastboot_was_absent=1
    sleep 1
done
{
    echo "returned_via=${returned:-none-within-timeout}"
    date -u +%Y%m%dT%H%M%SZ
} >"$EVIDENCE_ROOT/session-return.txt"

stop_acm_capture

# ACM-independent bounded return to stock.
recover_phone_bounded
{
    echo "build=$(adb -s "$SERIAL" shell getprop ro.build.version.incremental 2>/dev/null | tr -d '\r')"
    echo "boot_completed=$(adb -s "$SERIAL" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')"
    echo "slot=$(adb -s "$SERIAL" shell getprop ro.boot.slot_suffix 2>/dev/null | tr -d '\r')"
} >"$EVIDENCE_ROOT/postflight.txt"
grep -q "build=$EXPECTED_BUILD" "$EVIDENCE_ROOT/postflight.txt" ||
    die "stock did not return cleanly — report before any further action"
SESSION_ACTIVE=0

echo "=== machine verdict from acm.log ==="
if grep -aq "result=all_open requested=5" "$EVIDENCE_ROOT/acm.log" 2>/dev/null; then
    echo "sgm_force=all_five_rails_open"
else
    echo "sgm_force=NOT-CONFIRMED (check acm.log / capture)"
fi
grep -aoE "event=display_hold_(begin|countdown|end)[^ ]*.*" "$EVIDENCE_ROOT/acm.log" 2>/dev/null | tail -3 || true
grep -aoE "num_bl_frames=[0-9]+|actual_brightness=[0-9]+|emission=[a-z-]+" "$EVIDENCE_ROOT/acm.log" 2>/dev/null | sort -u | head || true

echo "done. Evidence: $EVIDENCE_ROOT"
echo "Report the owner's panel observation verbatim alongside the acm.log verdict."
