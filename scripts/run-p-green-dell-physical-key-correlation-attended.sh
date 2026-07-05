#!/bin/bash
# Expose OS - attended P-GREEN/Dell physical key correlation launcher.
# @ref LLP 0129#headless-analyzer-helper - known-host Cynthion baseline must be classified before phone use.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

BUILD_HOST="${BUILD_HOST:-build-machine}"
P_GREEN_PHONE_SERIAL="${P_GREEN_PHONE_SERIAL:-63180DLCQ000AN}"
P_GREEN_CYNTHION_SERIAL="${P_GREEN_CYNTHION_SERIAL:-293784df30c460de}"
LABEL="${LABEL:-p-green-dell-physical-asdf-enhanced-correlation}"
DURATION=30
COUNTDOWN=5
EXECUTE=no
ALLOW_LOCKED=no
CHECK_READY=no

mac_console_state() {
    local ioreg_xml locked screen_locked locked_time console_user frontmost_app lock_signal_conflict
    ioreg_xml="$(ioreg -a -l -d 1 -w 0 2>/dev/null || true)"
    locked="$(printf '%s' "$ioreg_xml" | plutil -extract IOConsoleLocked raw -o - - 2>/dev/null || true)"
    screen_locked="$(printf '%s' "$ioreg_xml" | plutil -extract IOConsoleUsers.0.CGSSessionScreenIsLocked raw -o - - 2>/dev/null || true)"
    locked_time="$(printf '%s' "$ioreg_xml" | plutil -extract IOConsoleUsers.0.CGSSessionScreenLockedTime raw -o - - 2>/dev/null || true)"
    console_user="$(scutil <<< 'show State:/Users/ConsoleUser' 2>/dev/null | awk -F' : ' '/^[[:space:]]*Name[[:space:]]:/ { print $2; exit }' || true)"
    frontmost_app="$(osascript -e 'tell application "System Events" to get name of first application process whose frontmost is true' 2>/dev/null | tr '\r\n' ' ' | sed 's/[[:space:]]*$//' || true)"
    case "$locked" in
        true) locked=Yes ;;
        false) locked=No ;;
    esac
    case "$screen_locked" in
        true) screen_locked=Yes ;;
        false) screen_locked=No ;;
    esac
    lock_signal_conflict=no
    if { [ "$locked" = Yes ] || [ "$screen_locked" = Yes ]; } &&
        [ -n "$console_user" ] && [ "$console_user" != loginwindow ] &&
        [ -n "$frontmost_app" ] && [ "$frontmost_app" != loginwindow ]; then
        lock_signal_conflict=yes
    fi
    echo "mac_console_locked=${locked:-unknown}"
    echo "mac_session_screen_locked=${screen_locked:-unknown}"
    echo "mac_session_screen_locked_time_epoch=${locked_time:-unknown}"
    echo "mac_console_user=${console_user:-unknown}"
    echo "mac_frontmost_app=${frontmost_app:-unknown}"
    echo "mac_lock_signal_conflict=$lock_signal_conflict"
}

usage() {
    cat >&2 <<EOF
Usage: ./scripts/run-p-green-dell-physical-key-correlation-attended.sh [options]

Preflights the P-GREEN known-host Cynthion topology, then runs the enhanced
Dell physical-key correlation capture:
  - macOS session key events
  - parsed Dell HID element values
  - raw Dell HID reports
  - Cynthion endpoint-1 USB packets

Options:
  --execute             Actually run the attended capture. Without this, dry-run only.
  --check-ready         Only check attended-capture readiness; do not compile or capture.
  --duration SECONDS    Capture duration. Default: $DURATION.
  --countdown SECONDS   Countdown before capture starts. Default: $COUNTDOWN.
  --label NAME          Output label suffix. Default: $LABEL.
  --allow-locked        Allow execution while this Mac reports a locked console.
  -h, --help            Show this help.

Expected physical topology:
  P-GREEN phone remains directly connected to build-machine USB.
  P-GREEN Cynthion CONTROL = build-machine.
  P-GREEN Cynthion TARGET C = this Mac.
  P-GREEN Cynthion TARGET A = Dell KB216 keyboard.

During the capture, click a blank text field on this Mac, type:
  asdfasdf
then hold:
  a
for about three seconds.

Before the countdown starts, make sure this Mac is unlocked and a visible
non-secure text field is focused. If a quick test keystroke appears, clear it
and leave focus in that field for the capture window.
EOF
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --execute)
            EXECUTE=yes
            shift
            ;;
        --check-ready)
            CHECK_READY=yes
            shift
            ;;
        --duration)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --duration needs a value" >&2
                exit 2
            }
            DURATION="$2"
            shift 2
            ;;
        --countdown)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --countdown needs a value" >&2
                exit 2
            }
            COUNTDOWN="$2"
            shift 2
            ;;
        --label)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --label needs a value" >&2
                exit 2
            }
            LABEL="$2"
            shift 2
            ;;
        --allow-locked)
            ALLOW_LOCKED=yes
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "ERROR: unknown argument: $1" >&2
            usage
            exit 2
            ;;
    esac
done

case "$DURATION" in
    ''|*[!0-9]*)
        echo "ERROR: --duration must be a positive integer" >&2
        exit 2
        ;;
esac
case "$COUNTDOWN" in
    ''|*[!0-9]*)
        echo "ERROR: --countdown must be a non-negative integer" >&2
        exit 2
        ;;
esac
if [ "$DURATION" -le 0 ]; then
    echo "ERROR: --duration must be positive" >&2
    exit 2
fi

echo "p_green_attended_correlation_preflight=begin"
echo "execute=$EXECUTE"
echo "check_ready=$CHECK_READY"
echo "duration_s=$DURATION"
echo "countdown_s=$COUNTDOWN"
echo "label=$LABEL"
echo "allow_locked=$ALLOW_LOCKED"

console_state="$(mac_console_state)"
echo "$console_state"
if { [ "$EXECUTE" = yes ] || [ "$CHECK_READY" = yes ]; } && [ "$ALLOW_LOCKED" != yes ] && printf '%s\n' "$console_state" | grep -Eq '^mac_(console|session_screen)_locked=Yes$'; then
    echo "ERROR: this Mac reports a locked console; unlock it and focus a visible text field before an attended capture" >&2
    echo "p_green_attended_correlation_ready=no"
    exit 1
fi

cynthion_list="$(ssh "$BUILD_HOST" \
    "source ~/expose-build/tools/cynthion-venv/bin/activate; python - list" \
    < "$REPO_ROOT/scripts/cynthion-run-selected.py")"
echo "$cynthion_list"
if ! printf '%s\n' "$cynthion_list" | grep -q "mode=analyzer .*serial=$P_GREEN_CYNTHION_SERIAL"; then
    echo "ERROR: P-GREEN Cynthion $P_GREEN_CYNTHION_SERIAL is not visible in analyzer mode" >&2
    exit 1
fi

adb_fastboot="$(ssh "$BUILD_HOST" 'adb devices -l; fastboot devices')"
echo "$adb_fastboot"
if ! printf '%s\n' "$adb_fastboot" | grep -q "^$P_GREEN_PHONE_SERIAL[[:space:]]\+device "; then
    echo "ERROR: P-GREEN phone $P_GREEN_PHONE_SERIAL is not visible as build-machine ADB device" >&2
    exit 1
fi
if printf '%s\n' "$adb_fastboot" | awk 'NF && $2 == "fastboot" { found=1 } END { exit found ? 0 : 1 }'; then
    echo "ERROR: unexpected fastboot transport visible; stop before attended capture" >&2
    exit 1
fi

echo "p_green_attended_correlation_preflight=pass"
if [ "$EXECUTE" != yes ] && [ "$ALLOW_LOCKED" != yes ] && printf '%s\n' "$console_state" | grep -Eq '^mac_(console|session_screen)_locked=Yes$'; then
    echo "dry-run: execute would block until this Mac is unlocked, unless --allow-locked is supplied"
fi
echo
echo "Operator action during the capture:"
echo "  1. Unlock this Mac if needed."
echo "  2. Click a visible non-secure blank text field on this Mac."
echo "  3. Verify a quick Dell keystroke appears, then clear it."
echo "  4. During the capture window, type: asdfasdf"
echo "  5. Hold: a for about three seconds."
echo

if [ "$CHECK_READY" = yes ]; then
    echo "p_green_attended_correlation_ready=yes"
    exit 0
fi

if [ "$EXECUTE" != yes ]; then
    echo "dry_run=yes"
    "$REPO_ROOT/scripts/run-p-green-cynthion-keypress-correlation.sh" \
        --duration "$DURATION" \
        --label "$LABEL" \
        --keep-awake-led
    exit 0
fi

if [ "$COUNTDOWN" -gt 0 ]; then
    i="$COUNTDOWN"
    while [ "$i" -gt 0 ]; do
        echo "capture_starts_in=${i}s"
        sleep 1
        i=$((i - 1))
    done
fi
echo "capture_window=START"

"$REPO_ROOT/scripts/run-p-green-cynthion-keypress-correlation.sh" \
    --execute \
    --duration "$DURATION" \
    --label "$LABEL" \
    --keep-awake-led

latest_run="$(find "$HOME/expose-build/cynthion" -maxdepth 1 -type d -name "*-$LABEL" -print | sort | tail -1)"
if [ -n "$latest_run" ] && [ -f "$latest_run/correlation-classification.txt" ]; then
    echo "capture_window=END"
    echo "classification_path=$latest_run/correlation-classification.txt"
    cat "$latest_run/correlation-classification.txt"
fi
