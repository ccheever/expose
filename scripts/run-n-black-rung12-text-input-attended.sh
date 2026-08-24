#!/bin/bash
# Expose OS - attended N-BLACK Exact text-input run from acm-163.
#
# Every state-changing device command is pinned to N-BLACK's immutable serial.
# The runner temporarily boots a digest-pinned image, captures a newly
# enumerated CDC ACM console, proves the requested focus/edit sequence, and
# returns the phone to stock Android without writing a partition.
#
# @ref LLP 0126#nothing-phone-fleet — N-BLACK is the non-EEA 12/256 phone on
# Bones USB 2-1.2; N-BLACK-CASE on 2-1.1 must remain untouched and locked.
# @ref LLP 0157#12-on-screen-keyboard — credit requires focus, key intent,
# insertion, deletion, and visible caret/state updates on a real Exact field.

set -euo pipefail
export LC_ALL=C

SERIAL="003383658003733"
EXPECTED_ADB_USB="usb:2-1.2"
EXPECTED_PRODUCT="FroggerPro"
EXPECTED_BUILD="2603231635"
EXPECTED_SLOT="_a"
EXPECTED_IMAGE_SHA256="815d308232597082b5ddef64df43805aaaf42f1decbbd58702e38f3cb7bd6c3e"
RUN_ROOT="${RUN_ROOT:-/Users/ccheever/n-black-rung12-001}"
ARTIFACT_NAME="bootimg-exactphone-n-black-rung12-text-input-from-acm163-001"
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
    local evidence_dir="$1"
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
            echo "$device" >"$evidence_dir/acm-device.txt"
            echo "event=acm_open device=$device timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
            /usr/sbin/ioreg -p IOUSBHost -l -w0 >"$evidence_dir/ioreg-acm-open.txt" 2>&1 || true
            /bin/stty -f "$device" 115200 raw -echo >"$evidence_dir/stty.txt" 2>&1 || true
            "$TIMEOUT" 420 "$STDBUF" -o0 /bin/cat "$device" 2>/dev/null &
            reader_pid="$!"
            wait "$reader_pid" 2>/dev/null || true
            reader_pid=""
            echo "event=acm_closed device=$device timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
            sleep 1
        done
    ) >"$evidence_dir/acm.log" 2>&1 &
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
    stop_acm_capture
    if [ "$SESSION_ACTIVE" = 1 ]; then
        echo "cleanup: attempting bounded serial-pinned return to stock" >&2
        recover_stock_bounded || true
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
    die "boot image SHA-256 is not the reviewed N-BLACK rung-12 artifact"

mkdir -p "$EVIDENCE_ROOT"
exec 9>"$LOCK_PATH"
"$FLOCK" -n 9 || die "another session owns N-BLACK"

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
grep -Fqx "product=$EXPECTED_PRODUCT" "$EVIDENCE_ROOT/preflight.txt" || die "N-BLACK product changed"
grep -Fqx "build=$EXPECTED_BUILD" "$EVIDENCE_ROOT/preflight.txt" || die "N-BLACK installed build changed"
grep -Fqx "slot=$EXPECTED_SLOT" "$EVIDENCE_ROOT/preflight.txt" || die "N-BLACK active slot changed"
grep -Fqx "boot_completed=1" "$EVIDENCE_ROOT/preflight.txt" || die "stock Android is not fully booted"
/usr/sbin/ioreg -p IOUSBHost -l -w0 >"$EVIDENCE_ROOT/ioreg-preflight.txt" 2>&1 || true

cat <<'INSTRUCTIONS'

N-BLACK rung-12 attended interaction (the image writes no partition):
  1. Tap the empty Exact text field. Confirm the touch keyboard and caret appear.
  2. Tap A, then D, then A. A is the leftmost key on the second row;
     D is the third key on that same row. Confirm the field reads "ada".
  3. Tap DEL once. DEL is the wide key at the far right of the bottom row.
     Confirm the last "a" disappears and the field reads "ad".
  4. Tap A once more. Confirm the final field value is "ada" with a visible caret.
  5. Tap the orange DONE control only after the final state is visibly stable.

The log independently binds focus and every edit to authenticated Exact actions,
accepted projections, and DRM-proven frames.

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
grep -Fq "product: $EXPECTED_PRODUCT" "$EVIDENCE_ROOT/fastboot-vars.txt" || die "fastboot product is not N-BLACK"
grep -Eq 'current-slot: *_?a$' "$EVIDENCE_ROOT/fastboot-vars.txt" || die "N-BLACK fastboot slot changed"
grep -Fq "unlocked: yes" "$EVIDENCE_ROOT/fastboot-vars.txt" || die "N-BLACK bootloader is not unlocked"

start_acm_capture "$EVIDENCE_ROOT"
echo "event=fastboot_boot_begin timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" >"$EVIDENCE_ROOT/timeline.txt"
"$TIMEOUT" 180 "$FASTBOOT" -s "$SERIAL" boot "$BOOT_IMAGE" >"$EVIDENCE_ROOT/fastboot-boot.txt" 2>&1
echo "event=fastboot_boot_returned timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" >>"$EVIDENCE_ROOT/timeline.txt"

armed=0
for _ in $(seq 1 100); do
    if "$RG" -a -q 'text-input=armed .*value_length=0 focused=0 keyboard=hidden caret=hidden' "$EVIDENCE_ROOT/acm.log" 2>/dev/null; then
        armed=1
        break
    fi
    sleep 1
done
if [ "$armed" -eq 1 ]; then
    echo
    echo "READY: focus the field; tap second-row A, second-row D, second-row A;"
    echo "then bottom-row far-right DEL, second-row A, verify final ada, and tap DONE."
else
    echo "WARNING: text-input=armed was not captured within 100 seconds; continue watching the phone." >&2
fi

returned=""
fastboot_was_absent=0
for _ in $(seq 1 "$SESSION_WATCH_SECONDS"); do
    if [ "$("$TIMEOUT" 5 "$ADB" -s "$SERIAL" get-state 2>/dev/null || true)" = device ] &&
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
recover_stock_bounded || die "stock Android did not return fully booted within the bound"
{
    echo "build=$("$TIMEOUT" 8 "$ADB" -s "$SERIAL" shell getprop ro.build.version.incremental 2>/dev/null | tr -d '\r')"
    echo "boot_completed=$("$TIMEOUT" 8 "$ADB" -s "$SERIAL" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')"
    echo "slot=$("$TIMEOUT" 8 "$ADB" -s "$SERIAL" shell getprop ro.boot.slot_suffix 2>/dev/null | tr -d '\r')"
} >"$EVIDENCE_ROOT/postflight.txt"
grep -Fqx "build=$EXPECTED_BUILD" "$EVIDENCE_ROOT/postflight.txt" || die "stock Android returned on an unexpected build"
grep -Fqx "boot_completed=1" "$EVIDENCE_ROOT/postflight.txt" || die "stock Android did not finish booting"
grep -Fqx "slot=$EXPECTED_SLOT" "$EVIDENCE_ROOT/postflight.txt" || die "stock Android returned on an unexpected slot"
SESSION_ACTIVE=0
/usr/sbin/ioreg -p IOUSBHost -l -w0 >"$EVIDENCE_ROOT/ioreg-postflight.txt" 2>&1 || true

awk '
    /text-input=armed .*value_length=0 focused=0 keyboard=hidden caret=hidden/ { armed = 1 }
    !armed { next }
    step == 0 && /text-input=accepted edit=focus .*value_length=0 focused=1 keyboard=shown caret=visible caret_index=0 / { step = 1; next }
    step == 1 && /text-input=accepted edit=insert .*value=a value_length=1 focused=1 keyboard=shown caret=visible caret_index=1 / { step = 2; next }
    step == 2 && /text-input=accepted edit=insert .*value=ad value_length=2 focused=1 keyboard=shown caret=visible caret_index=2 / { step = 3; next }
    step == 3 && /text-input=accepted edit=insert .*value=ada value_length=3 focused=1 keyboard=shown caret=visible caret_index=3 / { step = 4; next }
    step == 4 && /text-input=accepted edit=delete .*value=ad value_length=2 focused=1 keyboard=shown caret=visible caret_index=2 / { step = 5; next }
    step == 5 && /text-input=accepted edit=insert .*value=ada value_length=3 focused=1 keyboard=shown caret=visible caret_index=3 / { step = 6; next }
    /text-input=focus-intent / { focus_intents++ }
    /text-input=key-intent edit=insert / { insert_intents++ }
    /text-input=key-intent edit=delete / { delete_intents++ }
    END {
        printf "ordered_text_workflow=%s\n", (step == 6 ? "yes" : "no")
        printf "ordered_text_step=%d\n", step
        printf "focus_intents=%d\n", focus_intents
        printf "insert_intents=%d\n", insert_intents
        printf "delete_intents=%d\n", delete_intents
    }
' "$EVIDENCE_ROOT/acm.log" >"$EVIDENCE_ROOT/text-input-summary.txt"

{
    cat "$EVIDENCE_ROOT/text-input-summary.txt"
    if "$RG" -a -q 'execution=stage0-noncredit result=passed target=text-input accepted_actions=6 insertions=4 deletions=1 final_value=ada .*archive_installed_build_relation=match-declared' "$EVIDENCE_ROOT/acm.log"; then
        echo "text_input_transaction_passed=yes"
    else
        echo "text_input_transaction_passed=no"
    fi
    if "$RG" -a -q 'session=done-button target=text-input focused=1 insertions=4 deletions=1 final_value=ada accepted_actions=6' "$EVIDENCE_ROOT/acm.log"; then
        echo "attended_completion=done-button"
    else
        echo "attended_completion=not-done-button"
    fi
    echo "keyboard_caret_state_observation=owner-required"
    echo "visible_insertion_deletion_observation=owner-required"
} | tee "$EVIDENCE_ROOT/review.txt"

grep -Fqx 'ordered_text_workflow=yes' "$EVIDENCE_ROOT/review.txt" || die "the required focus/ada/DEL/A action order was not captured"
grep -Fqx 'text_input_transaction_passed=yes' "$EVIDENCE_ROOT/review.txt" || die "the authenticated text-input transaction did not pass"
grep -Fqx 'attended_completion=done-button' "$EVIDENCE_ROOT/review.txt" || die "the session did not end through authenticated DONE"

cat >"$EVIDENCE_ROOT/owner-observation.txt" <<'EOF'
touch_keyboard_appeared_after_focus=UNRECORDED
caret_visibly_advanced_with_insertion=UNRECORDED
delete_visibly_removed_final_character=UNRECORDED
final_ada_visible_and_stable=UNRECORDED
owner_notes=UNRECORDED
EOF

echo "$EVIDENCE_ROOT" >"$RUN_ROOT/LATEST"
echo
echo "Evidence: $EVIDENCE_ROOT"
echo "Report: keyboard-after-focus yes/no; caret advancement yes/no; visible delete yes/no; final ada stable yes/no; and any feel notes."
