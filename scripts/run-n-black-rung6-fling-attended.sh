#!/bin/bash
# Expose OS - attended N-BLACK Exact fling-physics run from acm-163.
#
# Every state-changing device command is pinned to N-BLACK's immutable serial.
# The runner temporarily boots a digest-pinned image and never writes a phone
# partition. It captures a freshly enumerated macOS CDC ACM console, proves a
# real post-Up fling from marker order, and returns the phone to stock Android.
#
# @ref LLP 0126#nothing-phone-fleet — N-BLACK is the non-EEA 12/256 phone on
# Bones USB 2-1.2; N-BLACK-CASE on 2-1.1 must remain untouched and locked.
# @ref LLP 0157#6-fling-physics — credit needs a genuine finger release that
# visibly coasts, decelerates, and reaches a stable stop.

set -euo pipefail
export LC_ALL=C

SERIAL="003383658003733"
EXPECTED_ADB_USB="usb:2-1.2"
EXPECTED_PRODUCT="FroggerPro"
EXPECTED_BUILD="2603231635"
EXPECTED_SLOT="_a"
EXPECTED_IMAGE_SHA256="d7a07cff27d096fa294f65eb75b539e8bb501b290afeb788ba31b4c400b2e59a"
RUN_ROOT="${RUN_ROOT:-/Users/ccheever/n-black-rung6-003}"
ARTIFACT_NAME="bootimg-exactphone-n-black-rung6-fling-from-acm163-003"
BOOT_IMAGE="${BOOT_IMAGE:-$RUN_ROOT/$ARTIFACT_NAME/boot.img}"
LOCK_PATH="${N_BLACK_LOCK_PATH:-/Users/ccheever/n-black-phone.lock}"
PLATFORM_TOOLS="${PLATFORM_TOOLS:-/Users/ccheever/Library/Android/sdk/platform-tools}"
ADB="$PLATFORM_TOOLS/adb"
FASTBOOT="$PLATFORM_TOOLS/fastboot"
TIMEOUT="${TIMEOUT:-/opt/homebrew/bin/timeout}"
FLOCK="${FLOCK:-/opt/homebrew/bin/flock}"
SHA256SUM="${SHA256SUM:-/sbin/sha256sum}"
RG="${RG:-/opt/homebrew/bin/rg}"
STDBUF="${STDBUF:-/usr/bin/stdbuf}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
EVIDENCE_ROOT="$RUN_ROOT/runs/$STAMP"
SESSION_WATCH_SECONDS=390
ACM_PID=""
SESSION_ACTIVE=0

die() {
    echo "ERROR: $*" >&2
    exit 1
}

fastboot_present() {
    "$TIMEOUT" 5 "$FASTBOOT" devices 2>/dev/null |
        awk -v serial="$SERIAL" '$1 == serial { found = 1 } END { exit !found }'
}

target_processes() {
    ps -axo pid=,ppid=,etime=,command= |
        awk -v serial="$SERIAL" '
            index($0, "fastboot -s " serial) || index($0, "adb -s " serial) {
                print
                found = 1
            }
            END { exit !found }
        '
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
    local evdir="$1"
    (
        reader_pid=""
        stop_reader() {
            if [ -n "$reader_pid" ]; then
                kill "$reader_pid" 2>/dev/null || true
                wait "$reader_pid" 2>/dev/null || true
            fi
            exit 0
        }
        trap stop_reader TERM INT
        exec 9>&-
        deadline=$((SECONDS + SESSION_WATCH_SECONDS + 45))
        consecutive_failures=0
        active=""
        echo "event=acm_wait_begin timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
        while [ "$SECONDS" -lt "$deadline" ]; do
            device="$(resolve_fresh_console)"
            if [ -z "$device" ] || [ ! -e "$device" ]; then
                consecutive_failures=$((consecutive_failures + 1))
                if [ "$consecutive_failures" -ge 90 ]; then
                    echo "event=acm_giving_up reason=no-fresh-console"
                    break
                fi
                sleep 1
                continue
            fi
            consecutive_failures=0
            active="$device"
            echo "$device" >"$evdir/acm-device.txt"
            echo "event=acm_open device=$device timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
            /usr/sbin/ioreg -p IOUSBHost -l -w0 >"$evdir/ioreg-acm-open.txt" 2>&1 || true
            /bin/stty -f "$device" 115200 raw -echo >"$evdir/stty.txt" 2>&1 || true
            "$TIMEOUT" 420 "$STDBUF" -o0 /bin/cat "$device" 2>/dev/null &
            reader_pid="$!"
            wait "$reader_pid" 2>/dev/null || true
            reader_pid=""
            echo "event=acm_closed device=$active timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
            active=""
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
    if kill -0 "$ACM_PID" 2>/dev/null; then
        kill -9 "$ACM_PID" 2>/dev/null || true
    fi
    wait "$ACM_PID" 2>/dev/null || true
    ACM_PID=""
}

recover_stock_bounded() {
    local build
    local boot_completed
    for _ in $(seq 1 30); do
        if [ "$("$TIMEOUT" 5 "$ADB" -s "$SERIAL" get-state 2>/dev/null || true)" = "device" ]; then
            build="$("$TIMEOUT" 5 "$ADB" -s "$SERIAL" shell getprop ro.build.version.incremental 2>/dev/null | tr -d '\r' || true)"
            boot_completed="$("$TIMEOUT" 5 "$ADB" -s "$SERIAL" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)"
            if [ "$build" = "$EXPECTED_BUILD" ] && [ "$boot_completed" = "1" ]; then
                return 0
            fi
        fi
        if fastboot_present; then
            "$TIMEOUT" 15 "$FASTBOOT" -s "$SERIAL" reboot >/dev/null 2>&1 || true
        fi
        sleep 3
    done
    return 0
}

cleanup() {
    set +e
    stop_acm_capture
    if [ "$SESSION_ACTIVE" = "1" ]; then
        echo "cleanup: attempting bounded serial-pinned return to stock" >&2
        recover_stock_bounded
    fi
}
trap cleanup EXIT

[ "${1:-}" = "--execute" ] || die "pass --execute for the attended temporary boot"
[ -x "$ADB" ] || die "adb is missing: $ADB"
[ -x "$FASTBOOT" ] || die "fastboot is missing: $FASTBOOT"
[ -x "$TIMEOUT" ] || die "timeout is missing: $TIMEOUT"
[ -x "$FLOCK" ] || die "flock is missing: $FLOCK"
[ -x "$SHA256SUM" ] || die "sha256sum is missing: $SHA256SUM"
[ -x "$RG" ] || die "rg is missing: $RG"
[ -f "$BOOT_IMAGE" ] || die "boot image is missing: $BOOT_IMAGE"
[ "$("$SHA256SUM" "$BOOT_IMAGE" | awk '{ print $1 }')" = "$EXPECTED_IMAGE_SHA256" ] ||
    die "boot image SHA-256 is not the reviewed N-BLACK rung-6 artifact"

mkdir -p "$EVIDENCE_ROOT"
exec 9>"$LOCK_PATH"
"$FLOCK" -n 9 || die "another session owns N-BLACK"

# A command from another shell can ignore our advisory lock. Refuse to enter a
# device transition while any such serial-pinned adb/fastboot process exists.
if competing="$(target_processes)"; then
    printf '%s\n' "$competing" >"$EVIDENCE_ROOT/competing-processes.txt"
    die "another process is issuing commands to N-BLACK; see $EVIDENCE_ROOT/competing-processes.txt"
fi

"$ADB" devices -l >"$EVIDENCE_ROOT/adb-devices.txt"
awk -v serial="$SERIAL" -v usb="$EXPECTED_ADB_USB" '
    $1 == serial && $2 == "device" {
        for (i = 3; i <= NF; i++) if ($i == usb) matched = 1
    }
    END { exit !matched }
' "$EVIDENCE_ROOT/adb-devices.txt" ||
    die "N-BLACK is not authorized at its pinned Bones USB port $EXPECTED_ADB_USB"

preexisting_acm="$(capture_serial_nodes)"
[ -z "$preexisting_acm" ] || {
    printf '%s\n' "$preexisting_acm" >"$EVIDENCE_ROOT/preexisting-acm.txt"
    die "a preexisting usbmodem node makes fresh stage0-console attribution ambiguous"
}

{
    echo "timestamp_utc=$STAMP"
    echo "serial=$SERIAL"
    echo "adb_usb=$EXPECTED_ADB_USB"
    echo "image=$BOOT_IMAGE"
    echo "image_sha256=$EXPECTED_IMAGE_SHA256"
    echo "product=$("$TIMEOUT" 8 "$ADB" -s "$SERIAL" shell getprop ro.product.device | tr -d '\r')"
    echo "build=$("$TIMEOUT" 8 "$ADB" -s "$SERIAL" shell getprop ro.build.version.incremental | tr -d '\r')"
    echo "slot=$("$TIMEOUT" 8 "$ADB" -s "$SERIAL" shell getprop ro.boot.slot_suffix | tr -d '\r')"
    echo "boot_completed=$("$TIMEOUT" 8 "$ADB" -s "$SERIAL" shell getprop sys.boot_completed | tr -d '\r')"
} >"$EVIDENCE_ROOT/preflight.txt"
grep -Fqx "product=$EXPECTED_PRODUCT" "$EVIDENCE_ROOT/preflight.txt" ||
    die "N-BLACK product changed"
grep -Fqx "build=$EXPECTED_BUILD" "$EVIDENCE_ROOT/preflight.txt" ||
    die "N-BLACK installed build changed"
grep -Fqx "slot=$EXPECTED_SLOT" "$EVIDENCE_ROOT/preflight.txt" ||
    die "N-BLACK active slot changed"
grep -Fqx "boot_completed=1" "$EVIDENCE_ROOT/preflight.txt" ||
    die "stock Android is not fully booted"

/usr/sbin/ioreg -p IOUSBHost -l -w0 >"$EVIDENCE_ROOT/ioreg-preflight.txt" 2>&1 || true

cat <<'INSTRUCTIONS'

N-BLACK rung-6 attended interaction (the image writes no partition):
  1. Keep the phone in hand and watch for the forty-row list.
  2. Pull UP once at the initial top edge, release, and wait for spring-back.
  3. Starting near the middle, flick DOWN briskly and fully lift your finger.
     Confirm the list keeps moving, visibly slows, then becomes still.
  4. Repeat the DOWN flick twice, once shorter/slower and once longer/faster.
  5. Tap the orange DONE control only after every motion is fully stopped.

The log independently binds fling markers to genuine accepted finger-Up events.

INSTRUCTIONS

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
    "$TIMEOUT" 8 "$FASTBOOT" -s "$SERIAL" getvar secure
} >"$EVIDENCE_ROOT/fastboot-vars.txt" 2>&1
grep -Fq "product: $EXPECTED_PRODUCT" "$EVIDENCE_ROOT/fastboot-vars.txt" ||
    die "fastboot product is not N-BLACK"
grep -Eq 'current-slot: *_?a$' "$EVIDENCE_ROOT/fastboot-vars.txt" ||
    die "N-BLACK fastboot slot changed"
grep -Fq "unlocked: yes" "$EVIDENCE_ROOT/fastboot-vars.txt" ||
    die "N-BLACK bootloader is not unlocked"

start_acm_capture "$EVIDENCE_ROOT"
echo "event=fastboot_boot_begin timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" \
    >"$EVIDENCE_ROOT/timeline.txt"
"$TIMEOUT" 180 "$FASTBOOT" -s "$SERIAL" boot "$BOOT_IMAGE" \
    >"$EVIDENCE_ROOT/fastboot-boot.txt" 2>&1
echo "event=fastboot_boot_returned timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" \
    >>"$EVIDENCE_ROOT/timeline.txt"

armed=0
for _ in $(seq 1 100); do
    if "$RG" -a -q 'scroll=armed items=40 offset=0\.000 region=' "$EVIDENCE_ROOT/acm.log" 2>/dev/null; then
        armed=1
        break
    fi
    sleep 1
done
if [ "$armed" -eq 1 ]; then
    echo
    echo "READY: perform the four interactions now, wait for the final stop, then tap DONE."
else
    echo "WARNING: scroll=armed was not captured within 100 seconds; continue watching the phone." >&2
fi

returned=""
fastboot_was_absent=0
for _ in $(seq 1 "$SESSION_WATCH_SECONDS"); do
    if [ "$("$TIMEOUT" 5 "$ADB" -s "$SERIAL" get-state 2>/dev/null || true)" = "device" ] &&
        [ "$("$TIMEOUT" 5 "$ADB" -s "$SERIAL" shell getprop ro.build.version.incremental 2>/dev/null | tr -d '\r')" = "$EXPECTED_BUILD" ]; then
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
    sleep 1
done
{
    echo "returned_via=${returned:-none-within-timeout}"
    echo "timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
} >"$EVIDENCE_ROOT/session-return.txt"

stop_acm_capture
recover_stock_bounded
{
    echo "build=$("$TIMEOUT" 8 "$ADB" -s "$SERIAL" shell getprop ro.build.version.incremental 2>/dev/null | tr -d '\r')"
    echo "boot_completed=$("$TIMEOUT" 8 "$ADB" -s "$SERIAL" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')"
    echo "slot=$("$TIMEOUT" 8 "$ADB" -s "$SERIAL" shell getprop ro.boot.slot_suffix 2>/dev/null | tr -d '\r')"
} >"$EVIDENCE_ROOT/postflight.txt"
grep -Fqx "build=$EXPECTED_BUILD" "$EVIDENCE_ROOT/postflight.txt" ||
    die "stock Android did not return on the installed build"
grep -Fqx "boot_completed=1" "$EVIDENCE_ROOT/postflight.txt" ||
    die "stock Android did not finish booting"
grep -Fqx "slot=$EXPECTED_SLOT" "$EVIDENCE_ROOT/postflight.txt" ||
    die "stock Android returned on an unexpected slot"
SESSION_ACTIVE=0
/usr/sbin/ioreg -p IOUSBHost -l -w0 >"$EVIDENCE_ROOT/ioreg-postflight.txt" 2>&1 || true

# Ignore the gate's pre-interaction synthetic physics markers. A creditable
# physical fling begins only after scroll=armed and an accepted genuine Up; a
# later Down cancels a still-unfulfilled Up so events cannot be cross-paired.
awk '
    /scroll=armed items=40 offset=0\.000 region=/ { armed = 1 }
    !armed { next }
    /scroll=accepted phase=down / {
        downs++
        awaiting_begin = 0
        in_fling = 0
    }
    /scroll=accepted phase=moved / { moves++ }
    /scroll=accepted phase=up / {
        ups++
        awaiting_begin = 1
        in_fling = 0
    }
    /fling=begin / && awaiting_begin {
        begins++
        awaiting_begin = 0
        in_fling = 1
    }
    /fling=frame / && in_fling { fling_frames++ }
    /fling=settle / && in_fling {
        settles++
        distance = $0
        sub(/^.*distance=/, "", distance)
        sub(/ .*/, "", distance)
        if ((distance + 0) != 0) nonzero_distances++
        in_fling = 0
    }
    /overscroll=stretch / { overscroll_stretches++ }
    /overscroll=spring-back/ { spring_backs++ }
    END {
        printf "accepted_downs=%d\n", downs
        printf "accepted_moves=%d\n", moves
        printf "accepted_ups=%d\n", ups
        printf "physical_fling_begins=%d\n", begins
        printf "physical_fling_frames=%d\n", fling_frames
        printf "physical_fling_settles=%d\n", settles
        printf "physical_fling_nonzero_distances=%d\n", nonzero_distances
        printf "overscroll_stretches=%d\n", overscroll_stretches
        printf "overscroll_spring_backs=%d\n", spring_backs
    }
' "$EVIDENCE_ROOT/acm.log" >"$EVIDENCE_ROOT/physical-fling-summary.txt"

{
    cat "$EVIDENCE_ROOT/physical-fling-summary.txt"
    accepted_ups="$(sed -n 's/^accepted_ups=//p' "$EVIDENCE_ROOT/physical-fling-summary.txt")"
    fling_begins="$(sed -n 's/^physical_fling_begins=//p' "$EVIDENCE_ROOT/physical-fling-summary.txt")"
    fling_frames="$(sed -n 's/^physical_fling_frames=//p' "$EVIDENCE_ROOT/physical-fling-summary.txt")"
    fling_settles="$(sed -n 's/^physical_fling_settles=//p' "$EVIDENCE_ROOT/physical-fling-summary.txt")"
    nonzero_distances="$(sed -n 's/^physical_fling_nonzero_distances=//p' "$EVIDENCE_ROOT/physical-fling-summary.txt")"
    overscroll_stretches="$(sed -n 's/^overscroll_stretches=//p' "$EVIDENCE_ROOT/physical-fling-summary.txt")"
    spring_backs="$(sed -n 's/^overscroll_spring_backs=//p' "$EVIDENCE_ROOT/physical-fling-summary.txt")"
    if [ "${accepted_ups:-0}" -ge 3 ] &&
        [ "${fling_begins:-0}" -ge 2 ] &&
        [ "${fling_frames:-0}" -ge 4 ] &&
        [ "${fling_settles:-0}" -ge 2 ] &&
        [ "${nonzero_distances:-0}" -ge 2 ] &&
        [ "${overscroll_stretches:-0}" -ge 1 ] &&
        [ "${spring_backs:-0}" -ge 1 ]; then
        echo "physical_fling_machine_gate=yes"
    else
        echo "physical_fling_machine_gate=no"
    fi
    summary_frames="$(sed -n 's/^.*scroll=fling-summary total_fling_frames=\([0-9][0-9]*\).*$/\1/p' "$EVIDENCE_ROOT/acm.log" | tail -1)"
    echo "reported_total_fling_frames=${summary_frames:-0}"
    if "$RG" -a -q 'execution=stage0-noncredit result=passed target=direct-scroll .*archive_installed_build_relation=match-declared' "$EVIDENCE_ROOT/acm.log"; then
        echo "direct_scroll_transaction_passed=yes"
    else
        echo "direct_scroll_transaction_passed=no"
    fi
    if "$RG" -a -q 'session=done-button ' "$EVIDENCE_ROOT/acm.log"; then
        echo "attended_completion=done-button"
    else
        echo "attended_completion=not-done-button"
    fi
    echo "visible_coast_deceleration_stable_stop=owner-required"
    echo "bounded_elastic_return=owner-required"
} | tee "$EVIDENCE_ROOT/review.txt"

grep -Fqx 'physical_fling_machine_gate=yes' "$EVIDENCE_ROOT/review.txt" ||
    die "post-armed physical fling/settle and overscroll evidence is incomplete"
grep -Fqx 'direct_scroll_transaction_passed=yes' "$EVIDENCE_ROOT/review.txt" ||
    die "the authenticated direct-scroll transaction did not pass"
grep -Fqx 'attended_completion=done-button' "$EVIDENCE_ROOT/review.txt" ||
    die "the session did not end through authenticated DONE"

cat >"$EVIDENCE_ROOT/owner-observation.txt" <<'EOF'
visible_coast_deceleration_stable_stop=UNRECORDED
short_vs_long_flick_distinct=UNRECORDED
bounded_elastic_return=UNRECORDED
owner_notes=UNRECORDED
EOF

echo "$EVIDENCE_ROOT" >"$RUN_ROOT/LATEST"
echo
echo "Evidence: $EVIDENCE_ROOT"
echo "Report: coast/deceleration/stable-stop yes/no; short-vs-long distinct yes/no; elastic return yes/no; and any feel notes."
