#!/bin/bash
# Expose OS - N-BLACK megapack demo session (temporary boot, no partition write).
#
# Temporarily boots a digest-pinned megapack image on N-BLACK, owns its stage0
# ACM console for the whole session (injecting Wi-Fi credentials when the
# Wi-Fi stage asks), streams lab events to the terminal, and returns the phone
# to stock Android when the lab's Exit tile ends the session or the session
# bound expires.
#
# Usage (on Bones):
#   BOOT_IMAGE=/path/boot.img EXPECTED_IMAGE_SHA256=<sha> \
#     [WIFI_CREDENTIALS=/secure/file-0600] [SESSION_SECONDS=3600] \
#     scripts/megapack/run-n-black-megapack.sh --execute
#
# @ref LLP 0126#nothing-phone-fleet — N-BLACK is the non-EEA 12/256 phone on
# Bones USB 2-1.2; N-BLACK-CASE on 2-1.1 must remain untouched.

set -euo pipefail
export LC_ALL=C

SERIAL="003383658003733"
# Bones pins N-BLACK to its USB port; another Mac (the demo laptop) sets this
# empty to skip the port check, keeping the serial/product/build/slot checks.
EXPECTED_ADB_USB="${EXPECTED_ADB_USB-usb:2-1.2}"
EXPECTED_PRODUCT="FroggerPro"
EXPECTED_BUILD="2603231635"
EXPECTED_SLOT="_a"
BOOT_IMAGE="${BOOT_IMAGE:?set BOOT_IMAGE to the megapack boot.img}"
EXPECTED_IMAGE_SHA256="${EXPECTED_IMAGE_SHA256:?set EXPECTED_IMAGE_SHA256}"
WIFI_CREDENTIALS="${WIFI_CREDENTIALS:-}"
SESSION_SECONDS="${SESSION_SECONDS:-3600}"
RUN_ROOT="${RUN_ROOT:-$HOME/n-black-megapack}"
LOCK_PATH="${N_BLACK_LOCK_PATH:-$HOME/n-black-phone.lock}"
PLATFORM_TOOLS="${PLATFORM_TOOLS:-$HOME/Library/Android/sdk/platform-tools}"
ADB="$PLATFORM_TOOLS/adb"
[ -x "$ADB" ] || ADB="$(command -v adb || true)"
FASTBOOT="$PLATFORM_TOOLS/fastboot"
[ -x "$FASTBOOT" ] || FASTBOOT="$(command -v fastboot || true)"
TIMEOUT="${TIMEOUT:-/opt/homebrew/bin/timeout}"
[ -x "$TIMEOUT" ] || TIMEOUT="$(command -v timeout || command -v gtimeout || true)"
if [ -z "$TIMEOUT" ]; then
    # Portable fallback: perl's alarm delivers SIGALRM to the exec'd command.
    TIMEOUT="$(mktemp -t expose-timeout)"
    printf '#!/bin/sh\nsecs=$1; shift\nexec perl -e '\''alarm shift; exec @ARGV'\'' "$secs" "$@"\n' >"$TIMEOUT"
    chmod +x "$TIMEOUT"
fi
FLOCK="${FLOCK:-/opt/homebrew/bin/flock}"
[ -x "$FLOCK" ] || FLOCK="$(command -v flock || true)"
SHA256SUM="${SHA256SUM:-/sbin/sha256sum}"
[ -x "$SHA256SUM" ] || SHA256SUM="$(command -v sha256sum || true)"
PYTHON="${PYTHON:-/usr/bin/python3}"
HERE="$(cd "$(dirname "$0")" && pwd)"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
EVIDENCE_ROOT="$RUN_ROOT/runs/$STAMP"
BRIDGE_PID=""
SESSION_ACTIVE=0

die() {
    echo "ERROR: $*" >&2
    exit 1
}

fastboot_present() {
    "$TIMEOUT" 5 "$FASTBOOT" devices 2>/dev/null |
        awk -v serial="$SERIAL" '$1 == serial { found = 1 } END { exit !found }'
}

stop_pid() {
    local pid="$1"
    [ -n "$pid" ] || return 0
    kill "$pid" 2>/dev/null || true
    for _ in 1 2 3; do
        kill -0 "$pid" 2>/dev/null || break
        sleep 1
    done
    kill -9 "$pid" 2>/dev/null || true
    wait "$pid" 2>/dev/null || true
}

recover_stock_bounded() {
    local state build completed
    for _ in $(seq 1 45); do
        state="$("$TIMEOUT" 5 "$ADB" -s "$SERIAL" get-state 2>/dev/null || true)"
        if [ "$state" = "device" ]; then
            build="$("$TIMEOUT" 5 "$ADB" -s "$SERIAL" shell getprop ro.build.version.incremental 2>/dev/null | tr -d '\r')"
            completed="$("$TIMEOUT" 5 "$ADB" -s "$SERIAL" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')"
            if [ "$build" = "$EXPECTED_BUILD" ] && [ "$completed" = 1 ]; then
                return 0
            fi
        fi
        if fastboot_present; then
            "$TIMEOUT" 15 "$FASTBOOT" -s "$SERIAL" reboot >/dev/null 2>&1 || true
        fi
        sleep 3
    done
    return 1
}

cleanup() {
    set +e
    stop_pid "$BRIDGE_PID"
    if [ "$SESSION_ACTIVE" = 1 ]; then
        echo "cleanup: attempting bounded serial-pinned return to stock" >&2
        recover_stock_bounded || true
    fi
}
trap cleanup EXIT

[ "${1:-}" = "--execute" ] || die "pass --execute for the attended temporary boot"
for tool in "$ADB" "$FASTBOOT" "$TIMEOUT" "$PYTHON"; do
    [ -x "$tool" ] || die "missing tool: $tool"
done
sha256_of() {
    if [ -n "$SHA256SUM" ]; then "$SHA256SUM" "$1"; else shasum -a 256 "$1"; fi | awk '{ print $1 }'
}
[ -f "$BOOT_IMAGE" ] || die "boot image is missing: $BOOT_IMAGE"
[ "$(sha256_of "$BOOT_IMAGE")" = "$EXPECTED_IMAGE_SHA256" ] ||
    die "boot image SHA-256 does not match EXPECTED_IMAGE_SHA256"
if [ -n "$WIFI_CREDENTIALS" ]; then
    [ -f "$WIFI_CREDENTIALS" ] || die "WIFI_CREDENTIALS file is missing"
    [ "$(stat -f %Lp "$WIFI_CREDENTIALS")" = 600 ] || die "WIFI_CREDENTIALS must be mode 0600"
fi

mkdir -p "$EVIDENCE_ROOT"
exec 9>"$LOCK_PATH"
if [ -n "$FLOCK" ]; then
    "$FLOCK" -n 9 || die "another session owns N-BLACK"
fi

"$ADB" devices -l >"$EVIDENCE_ROOT/adb-devices.txt"
awk -v serial="$SERIAL" -v usb="$EXPECTED_ADB_USB" '
    $1 == serial && $2 == "device" {
        if (usb == "") matched = 1
        for (i = 3; i <= NF; i++) if ($i == usb) matched = 1
    }
    END { exit !matched }
' "$EVIDENCE_ROOT/adb-devices.txt" ||
    die "N-BLACK is not an authorized adb device${EXPECTED_ADB_USB:+ at USB port $EXPECTED_ADB_USB}"

{
    echo "timestamp_utc=$STAMP"
    echo "image=$BOOT_IMAGE"
    echo "image_sha256=$EXPECTED_IMAGE_SHA256"
    echo "wifi_credentials=$([ -n "$WIFI_CREDENTIALS" ] && echo provided || echo none)"
    echo "product=$("$TIMEOUT" 8 "$ADB" -s "$SERIAL" shell getprop ro.product.device | tr -d '\r')"
    echo "build=$("$TIMEOUT" 8 "$ADB" -s "$SERIAL" shell getprop ro.build.version.incremental | tr -d '\r')"
    echo "slot=$("$TIMEOUT" 8 "$ADB" -s "$SERIAL" shell getprop ro.boot.slot_suffix | tr -d '\r')"
    echo "boot_completed=$("$TIMEOUT" 8 "$ADB" -s "$SERIAL" shell getprop sys.boot_completed | tr -d '\r')"
} >"$EVIDENCE_ROOT/preflight.txt"
grep -Fqx "product=$EXPECTED_PRODUCT" "$EVIDENCE_ROOT/preflight.txt" || die "N-BLACK product changed"
grep -Fqx "build=$EXPECTED_BUILD" "$EVIDENCE_ROOT/preflight.txt" || die "N-BLACK installed build changed"
grep -Fqx "slot=$EXPECTED_SLOT" "$EVIDENCE_ROOT/preflight.txt" || die "N-BLACK active slot changed"
grep -Fqx "boot_completed=1" "$EVIDENCE_ROOT/preflight.txt" || die "stock Android is not fully booted"

echo "Rebooting only N-BLACK to its bootloader..."
SESSION_ACTIVE=1
"$TIMEOUT" 15 "$ADB" -s "$SERIAL" reboot bootloader
for _ in $(seq 1 45); do
    fastboot_present && break
    sleep 1
done
fastboot_present || die "N-BLACK did not enter fastboot"
{
    "$TIMEOUT" 8 "$FASTBOOT" -s "$SERIAL" getvar product
    "$TIMEOUT" 8 "$FASTBOOT" -s "$SERIAL" getvar current-slot
    "$TIMEOUT" 8 "$FASTBOOT" -s "$SERIAL" getvar unlocked
} >"$EVIDENCE_ROOT/fastboot-vars.txt" 2>&1
grep -Fq "product: $EXPECTED_PRODUCT" "$EVIDENCE_ROOT/fastboot-vars.txt" || die "fastboot product is not N-BLACK"
grep -Eq 'current-slot: *_?a$' "$EVIDENCE_ROOT/fastboot-vars.txt" || die "N-BLACK fastboot slot changed"
grep -Fq "unlocked: yes" "$EVIDENCE_ROOT/fastboot-vars.txt" || die "N-BLACK bootloader is not unlocked"

# Any usbmodem node present now is not the phone's stage0 console.
ignore_args=()
for node in /dev/cu.usbmodem*; do
    [ -e "$node" ] && ignore_args+=(--ignore-device "$node")
done
bridge_args=(--log "$EVIDENCE_ROOT/acm.log" --seconds "$((SESSION_SECONDS + 120))" --reboot-after-session)
[ -n "$WIFI_CREDENTIALS" ] && bridge_args+=(--credentials "$WIFI_CREDENTIALS")
# The bridge also echoes human-readable progress lines for whoever is running
# the demo. It is one process, so stopping it never waits on a pipeline.
"$PYTHON" "$HERE/acm-bridge.py" "${bridge_args[@]}" ${ignore_args[@]+"${ignore_args[@]}"} \
    --echo 'session=interactive-ready|lab=|=unavailable|rung13 event=(config_accepted|connected)|wifi_config|result=(passed|failed)|reboot_requested' &
BRIDGE_PID="$!"

echo "event=fastboot_boot_begin timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" >"$EVIDENCE_ROOT/timeline.txt"
"$TIMEOUT" 180 "$FASTBOOT" -s "$SERIAL" boot "$BOOT_IMAGE" >"$EVIDENCE_ROOT/fastboot-boot.txt" 2>&1
echo "event=fastboot_boot_returned timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" >>"$EVIDENCE_ROOT/timeline.txt"

echo
echo "Expose is booting on N-BLACK. Hand over the phone once the launcher appears."
echo "Tap Exit on the launcher to end the session and return to stock Android."
echo

returned=""
fastboot_was_absent=0
deadline=$((SECONDS + SESSION_SECONDS))
while [ "$SECONDS" -lt "$deadline" ]; do
    if [ "$("$TIMEOUT" 5 "$ADB" -s "$SERIAL" get-state 2>/dev/null || true)" = device ]; then
        returned="adb"
        break
    fi
    if fastboot_present; then
        if [ "$fastboot_was_absent" -eq 1 ]; then
            returned="fastboot"
            break
        fi
    else
        fastboot_was_absent=1
    fi
    sleep 2
done
echo "returned_via=${returned:-session-bound-expired} timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" >"$EVIDENCE_ROOT/session-return.txt"


stop_pid "$BRIDGE_PID"; BRIDGE_PID=""
recover_stock_bounded || die "stock Android did not return fully booted within the bound"
SESSION_ACTIVE=0

{
    echo "interactive_ready=$(grep -ac 'session=interactive-ready target=lab' "$EVIDENCE_ROOT/acm.log" || true)"
    echo "accepted_taps=$(grep -ac 'lab=accepted' "$EVIDENCE_ROOT/acm.log" || true)"
    echo "glyph_pulses=$(grep -ac 'glyph=pulse-complete' "$EVIDENCE_ROOT/acm.log" || true)"
    echo "sidecar_requests=$(grep -ac 'lab=sidecar-request' "$EVIDENCE_ROOT/acm.log" || true)"
    echo "flings=$(grep -ac 'lab=fling-complete' "$EVIDENCE_ROOT/acm.log" || true)"
    echo "exit_passed=$(grep -ac 'result=passed target=lab completion=exit' "$EVIDENCE_ROOT/acm.log" || true)"
} | tee "$EVIDENCE_ROOT/summary.txt"
echo "$EVIDENCE_ROOT" >"$RUN_ROOT/LATEST"
echo "Evidence: $EVIDENCE_ROOT"
