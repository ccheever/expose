#!/bin/bash
# Expose OS - attended N-CLEAR repeat of the SGM-force display path (image 060c).
#
# @ref LLP 0162#3-unit-selection — N-CLEAR image 060c held all five SGM38120
# rails open through an accepted RM69260 commit — the configuration that lit
# N-SILVER — and was judged negative solely on num_bl_frames=0, a counter later
# proven not to track emission on this panel. This run repeats that exact
# artifact with a human watching the panel. No partition is written.
# @ref LLP 0157#open-questions — a lit N-CLEAR panel would move open question
# 8 (when noncredit diagnostics transfer to the credited lane).
#
# The oracle is the owner's eyes. Machine capture is best-effort only: the
# 060c payload was built for the macOS HID wrapper, so this Linux-bench repeat
# may capture little or no session telemetry. That does not reduce the run:
# the judgment error being corrected was trusting a counter over a human.

set -euo pipefail

SERIAL="00339362A001843"            # N-CLEAR only; N-SILVER also lives on this bench
EXPECTED_PRODUCT="FroggerPro"
EXPECTED_BUILD="2601281407"
EXPECTED_SLOT="_a"
EXPECTED_IMAGE_SHA256="51a2195a634871545c5926c1ebf50ced0da6fa4fa84187634667ed94fab74f83"
RUN_ROOT="${RUN_ROOT:-/home/ccheever/n-clear-sgm-force-060c-repeat}"
BOOT_IMAGE="${BOOT_IMAGE:-$RUN_ROOT/boot.img}"
LOCK_PATH="${N_CLEAR_LOCK_PATH:-/home/ccheever/n-clear-phone.lock}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
EVIDENCE_ROOT="$RUN_ROOT/runs/$STAMP"
SESSION_WATCH_SECONDS=600

die() {
    echo "ERROR: $*" >&2
    exit 1
}

[ "${1:-}" = "--execute" ] || die "pass --execute for the attended temporary boot"
command -v adb >/dev/null 2>&1 || die "adb is unavailable"
command -v fastboot >/dev/null 2>&1 || die "fastboot is unavailable"
command -v flock >/dev/null 2>&1 || die "flock is unavailable"
[ -f "$BOOT_IMAGE" ] || die "boot image is missing: $BOOT_IMAGE"
[ "$(sha256sum "$BOOT_IMAGE" | awk '{ print $1 }')" = "$EXPECTED_IMAGE_SHA256" ] ||
    die "boot image SHA-256 is not the reviewed 060c artifact"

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
Attended observation for the 060c display repeat:
  1. Watch the PHONE PANEL, not the terminal, from the moment it leaves the
     Nothing logo. The candidate outcome is any visible emission: a lit panel,
     a rainbow flash, EXPOSE text, or any non-black state.
  2. The session is untimed input-wise; the payload runs its fixed script and
     the device returns to the bootloader/stock on its own (up to ~10 min).
  3. Report exactly what you saw and roughly when. "Completely dark the whole
     time" is a decisive result too.
EOF

echo "rebooting N-CLEAR to bootloader..."
adb -s "$SERIAL" reboot bootloader
for _ in $(seq 1 30); do
    fastboot devices | awk -v serial="$SERIAL" '$1 == serial { found = 1 } END { exit !found }' && break
    sleep 2
done
fastboot devices | awk -v serial="$SERIAL" '$1 == serial { found = 1 } END { exit !found }' ||
    die "N-CLEAR did not enter fastboot"

{
    fastboot -s "$SERIAL" getvar product
    fastboot -s "$SERIAL" getvar current-slot
    fastboot -s "$SERIAL" getvar unlocked
} >"$EVIDENCE_ROOT/fastboot-vars.txt" 2>&1
grep -q "current-slot: *${EXPECTED_SLOT}" "$EVIDENCE_ROOT/fastboot-vars.txt" ||
    die "N-CLEAR is not on slot _a — state drifted from baseline, aborting (no boot)"

echo "temporary boot of 060c (writes nothing)..."
date -u +%Y%m%dT%H%M%SZ >"$EVIDENCE_ROOT/boot-started.txt"
fastboot -s "$SERIAL" boot "$BOOT_IMAGE" >"$EVIDENCE_ROOT/fastboot-boot.txt" 2>&1

echo "session running — owner watches the panel. Waiting for the device to return..."
returned=""
for _ in $(seq 1 $((SESSION_WATCH_SECONDS / 5))); do
    if fastboot devices | awk -v serial="$SERIAL" '$1 == serial { found = 1 } END { exit !found }'; then
        returned="fastboot"
        break
    fi
    if adb devices | awk -v serial="$SERIAL" '$1 == serial && $2 == "device" { found = 1 } END { exit !found }'; then
        returned="adb"
        break
    fi
    sleep 5
done
echo "returned_via=${returned:-none-within-timeout}" >"$EVIDENCE_ROOT/session-return.txt"
date -u +%Y%m%dT%H%M%SZ >>"$EVIDENCE_ROOT/session-return.txt"

if [ "$returned" = "fastboot" ]; then
    echo "requesting reboot to stock..."
    fastboot -s "$SERIAL" reboot >>"$EVIDENCE_ROOT/session-return.txt" 2>&1
fi

echo "waiting for stock Android..."
for _ in $(seq 1 60); do
    state="$(adb -s "$SERIAL" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')"
    [ "$state" = "1" ] && break
    sleep 5
done
{
    echo "build=$(adb -s "$SERIAL" shell getprop ro.build.version.incremental | tr -d '\r')"
    echo "boot_completed=$(adb -s "$SERIAL" shell getprop sys.boot_completed | tr -d '\r')"
    echo "slot=$(adb -s "$SERIAL" shell getprop ro.boot.slot_suffix | tr -d '\r')"
} >"$EVIDENCE_ROOT/postflight.txt"
grep -q "build=$EXPECTED_BUILD" "$EVIDENCE_ROOT/postflight.txt" ||
    die "stock did not return cleanly — report before any further action"

echo "done. Evidence: $EVIDENCE_ROOT"
echo "Report the owner's panel observation verbatim to the run record."
