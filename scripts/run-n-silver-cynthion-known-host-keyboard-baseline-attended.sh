#!/bin/bash
# Expose OS - attended N-SILVER Cynthion known-host keyboard baseline.
# @ref LLP 0129#headless-analyzer-helper - same-analyzer known-host key evidence should precede HID interpretation on phone captures.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

BUILD_HOST="${BUILD_HOST:-build-machine}"
N_SILVER_PHONE_SERIAL="${N_SILVER_PHONE_SERIAL:-00339362A000940}"
N_SILVER_CYNTHION_SERIAL="${N_SILVER_CYNTHION_SERIAL:-2a3a4adf30c460de}"
LABEL="${LABEL:-n-silver-dell-known-host-keypress-baseline}"
DURATION=30
CAPTURE_SPEED="${CAPTURE_SPEED:-full}"
COUNTDOWN=5
EXECUTE=no
ALLOW_LOCKED=no
ALLOW_SILVER_ABSENT=no
CHECK_READY=no
TOPOLOGY_CONFIRM_TOKEN="n-silver-known-host-topology-ready"
TOPOLOGY_CONFIRM="${TOPOLOGY_CONFIRM:-}"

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
Usage: ./scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh [options]

Preflights and runs the N-SILVER Cynthion known-host keyboard baseline. This is
not a phone-host run: this Mac is the USB host, and the Dell/known keyboard is
the USB device. N-SILVER should remain visible on build-machine ADB separately
unless --allow-silver-absent is supplied.

Options:
  --execute              Actually run the attended capture. Without this, dry-run only.
  --check-ready          Only check attended-capture readiness; do not compile or capture.
  --duration SECONDS     Capture duration. Default: $DURATION.
  --capture-speed SPEED  Cynthion analyzer speed: auto, low, full, or high.
                         Default: $CAPTURE_SPEED.
  --countdown SECONDS    Countdown before capture starts. Default: $COUNTDOWN.
  --label NAME           Output label suffix. Default: $LABEL.
  --confirm-topology TOKEN
                         Required with --execute. Use: $TOPOLOGY_CONFIRM_TOKEN
  --allow-locked         Allow execution while this Mac reports a locked console.
  --allow-silver-absent  Allow the baseline while N-SILVER is not visible on ADB.
  -h, --help             Show this help.

Expected physical topology before --execute:
  N-SILVER phone: direct build-machine USB / ADB, or explicitly absent only with --allow-silver-absent.
  N-SILVER Cynthion CONTROL: build-machine.
  N-SILVER Cynthion TARGET C: this Mac.
  N-SILVER Cynthion TARGET A: Dell KB216 or the known keyboard/device.

The restored pass-through topology is not valid for this baseline:
  CONTROL -> build-machine, TARGET C -> build-machine, TARGET A -> N-SILVER.

The preflight verifies only software-observable state: Mac lock state,
selected analyzer visibility, and N-SILVER ADB/fastboot state. It cannot prove
the physical TARGET C/TARGET A cable placement until the operator sets it.

During the capture, click a blank text field on this Mac, type:
  asdfasdf
then hold:
  a
for about three seconds.

After the capture, restore the N-SILVER phone-host pre-capture topology if the
next planned step is the stock Android phone-host attach:
  CONTROL -> build-machine, TARGET C -> build-machine, TARGET A -> N-SILVER.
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
        --capture-speed|--speed)
            [ "$#" -ge 2 ] || {
                echo "ERROR: $1 needs a value" >&2
                exit 2
            }
            CAPTURE_SPEED="$2"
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
        --confirm-topology)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --confirm-topology needs a value" >&2
                exit 2
            }
            TOPOLOGY_CONFIRM="$2"
            shift 2
            ;;
        --allow-locked)
            ALLOW_LOCKED=yes
            shift
            ;;
        --allow-silver-absent)
            ALLOW_SILVER_ABSENT=yes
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
case "$CAPTURE_SPEED" in
    auto|low|full|high)
        ;;
    *)
        echo "ERROR: --capture-speed must be one of: auto, low, full, high" >&2
        exit 2
        ;;
esac
if [ "$EXECUTE" = yes ] && [ "$TOPOLOGY_CONFIRM" != "$TOPOLOGY_CONFIRM_TOKEN" ]; then
    echo "ERROR: --execute requires --confirm-topology $TOPOLOGY_CONFIRM_TOKEN after the operator has set the known-host topology" >&2
    echo "n_silver_known_host_keypress_baseline_ready=no"
    exit 2
fi

echo "n_silver_known_host_keypress_baseline_preflight=begin"
echo "execute=$EXECUTE"
echo "check_ready=$CHECK_READY"
echo "duration_s=$DURATION"
echo "capture_speed=$CAPTURE_SPEED"
echo "countdown_s=$COUNTDOWN"
echo "label=$LABEL"
echo "allow_locked=$ALLOW_LOCKED"
echo "allow_silver_absent=$ALLOW_SILVER_ABSENT"
echo "n_silver_cynthion_serial=$N_SILVER_CYNTHION_SERIAL"
echo "n_silver_known_host_execute_confirm_required=$TOPOLOGY_CONFIRM_TOKEN"
echo "n_silver_known_host_execute_confirmed=$([ "$TOPOLOGY_CONFIRM" = "$TOPOLOGY_CONFIRM_TOKEN" ] && echo yes || echo no)"

console_state="$(mac_console_state)"
echo "$console_state"
if { [ "$EXECUTE" = yes ] || [ "$CHECK_READY" = yes ]; } && [ "$ALLOW_LOCKED" != yes ] && printf '%s\n' "$console_state" | grep -Eq '^mac_(console|session_screen)_locked=Yes$'; then
    echo "ERROR: this Mac reports a locked console; unlock it and focus a visible text field before an attended capture" >&2
    echo "n_silver_known_host_keypress_baseline_ready=no"
    exit 1
fi

cynthion_list="$(ssh "$BUILD_HOST" \
    "source ~/expose-build/tools/cynthion-venv/bin/activate; python - list" \
    < "$REPO_ROOT/scripts/cynthion-run-selected.py")"
echo "$cynthion_list"
if ! printf '%s\n' "$cynthion_list" | grep -q "mode=analyzer .*serial=$N_SILVER_CYNTHION_SERIAL"; then
    echo "ERROR: N-SILVER Cynthion $N_SILVER_CYNTHION_SERIAL is not visible in analyzer mode" >&2
    exit 1
fi

adb_fastboot="$(ssh "$BUILD_HOST" 'adb devices -l; fastboot devices')"
echo "$adb_fastboot"
if ! printf '%s\n' "$adb_fastboot" | grep -q "^$N_SILVER_PHONE_SERIAL[[:space:]]\+device "; then
    if [ "$ALLOW_SILVER_ABSENT" != yes ]; then
        echo "ERROR: N-SILVER phone $N_SILVER_PHONE_SERIAL is not visible as build-machine ADB device" >&2
        echo "n_silver_known_host_keypress_baseline_ready=no"
        exit 1
    fi
    echo "warning=n_silver_adb_absent_allowed"
fi
if printf '%s\n' "$adb_fastboot" | awk -v serial="$N_SILVER_PHONE_SERIAL" '$1 == serial && $2 == "fastboot" { found=1 } END { exit found ? 0 : 1 }'; then
    echo "ERROR: N-SILVER $N_SILVER_PHONE_SERIAL is in fastboot; stop before known-host baseline" >&2
    exit 1
fi

echo "n_silver_known_host_keypress_baseline_preflight=pass"
echo "n_silver_known_host_keypress_baseline_physical_topology_verified=operator_required"
echo "n_silver_known_host_capture_topology_phone=direct_build_machine_adb"
echo "n_silver_known_host_capture_topology_control=build_machine"
echo "n_silver_known_host_capture_topology_target_c=this_mac"
echo "n_silver_known_host_capture_topology_target_a=known_keyboard"
echo "n_silver_known_host_restore_topology_phone=cynthion_target_a"
echo "n_silver_known_host_restore_topology_control=build_machine"
echo "n_silver_known_host_restore_topology_target_c=build_machine"
echo "n_silver_known_host_restore_adb_required=$N_SILVER_PHONE_SERIAL"
echo
echo "Operator action before the capture:"
echo "  1. If currently CONTROL -> build-machine, TARGET C -> build-machine, TARGET A -> N-SILVER, stop: that is restore/pass-through state."
echo "  2. N-SILVER phone should be direct on build-machine ADB, not on TARGET A."
echo "  3. N-SILVER Cynthion CONTROL stays on build-machine."
echo "  4. Connect this Mac to N-SILVER Cynthion TARGET C."
echo "  5. Connect the Dell/known keyboard to N-SILVER Cynthion TARGET A."
echo "  6. Unlock this Mac and focus a visible non-secure blank text field."
echo "  7. Verify a quick keyboard keystroke appears, then clear it."
echo "  8. During the capture window, type: asdfasdf"
echo "  9. Hold: a for about three seconds."
echo

if [ "$CHECK_READY" = yes ]; then
    echo "n_silver_known_host_keypress_baseline_ready=yes"
    echo "n_silver_known_host_keypress_baseline_ready_scope=software_preflight_only"
    exit 0
fi

if [ "$EXECUTE" != yes ]; then
    echo "dry_run=yes"
    CYNTHION_SERIAL="$N_SILVER_CYNTHION_SERIAL" \
        "$REPO_ROOT/scripts/run-p-green-cynthion-keypress-correlation.sh" \
        --duration "$DURATION" \
        --capture-speed "$CAPTURE_SPEED" \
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

CYNTHION_SERIAL="$N_SILVER_CYNTHION_SERIAL" \
    "$REPO_ROOT/scripts/run-p-green-cynthion-keypress-correlation.sh" \
    --execute \
    --duration "$DURATION" \
    --capture-speed "$CAPTURE_SPEED" \
    --label "$LABEL" \
    --keep-awake-led

latest_run="$(find "$HOME/expose-build/cynthion" -maxdepth 1 -type d -name "*-$LABEL" -print | sort | tail -1)"
if [ -n "$latest_run" ] && [ -f "$latest_run/correlation-classification.txt" ]; then
    echo "capture_window=END"
    echo "classification_path=$latest_run/correlation-classification.txt"
    cat "$latest_run/correlation-classification.txt"
else
    echo "capture_window=END"
fi

echo
echo "Operator restore after capture if the next step is N-SILVER stock phone-host attach:"
echo "n_silver_known_host_restore_topology_phone=cynthion_target_a"
echo "n_silver_known_host_restore_topology_control=build_machine"
echo "n_silver_known_host_restore_topology_target_c=build_machine"
echo "n_silver_known_host_restore_adb_required=$N_SILVER_PHONE_SERIAL"
echo "  1. Leave N-SILVER Cynthion CONTROL on build-machine."
echo "  2. Restore N-SILVER Cynthion TARGET C to build-machine."
echo "  3. Restore N-SILVER phone to N-SILVER Cynthion TARGET A."
echo "  4. Confirm build-machine ADB sees $N_SILVER_PHONE_SERIAL as device before any phone-host run."
