#!/bin/bash
# Expose OS - correlate P-GREEN Cynthion pcap with macOS Dell HID reports.
# @ref LLP 0129#headless-analyzer-helper - known-host Cynthion baseline needs key-report evidence before phone use.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

BUILD_HOST="${BUILD_HOST:-build-machine}"
CYNTHION_SERIAL="${CYNTHION_SERIAL:-${P_GREEN_CYNTHION_SERIAL:-293784df30c460de}}"
DELL_VENDOR="${DELL_VENDOR:-0x413c}"
DELL_PRODUCT="${DELL_PRODUCT:-0x2113}"
DELL_LOCATION="${DELL_LOCATION:-0x100000}"
LOCAL_OUTPUT_ROOT="${LOCAL_OUTPUT_ROOT:-$HOME/expose-build/cynthion}"
REMOTE_OUTPUT_ROOT="${REMOTE_OUTPUT_ROOT:-/home/ccheever/expose-build/cynthion}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
LABEL="p-green-dell-keypress-correlation"
DURATION=30
CAPTURE_SPEED="${CAPTURE_SPEED:-full}"
EXECUTE=no
NONZERO_ONLY=yes
EVENT_MONITOR=yes
VALUE_MONITOR=yes
ALL_KEYBOARDS_MONITOR=yes
KEEP_AWAKE_LED=no
LED_INTERVAL_MS=1000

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
Usage: ./scripts/run-p-green-cynthion-keypress-correlation.sh [options]

Runs the next known-host P-GREEN Cynthion baseline:
  - remote build-machine headless Cynthion capture
  - local macOS Dell HID input-report monitor
  - local macOS Dell HID element-value monitor
  - local macOS keyboard event monitor
  - pcap summary generation

Options:
  --execute             Actually start the capture and monitor.
  --duration SECONDS    Capture/monitor duration. Default: $DURATION.
  --capture-speed SPEED Cynthion analyzer speed: auto, low, full, or high.
                        Default: $CAPTURE_SPEED.
  --label NAME          Output label suffix. Default: $LABEL.
  --all-reports         Log idle and nonzero host HID reports. Default logs nonzero only.
  --no-event-monitor    Do not run the macOS CGEvent keyboard event monitor.
  --no-value-monitor    Do not run the macOS Dell HID element-value monitor.
  --no-all-keyboards-monitor
                         Do not run the all-keyboards raw HID report monitor.
  --keep-awake-led      Pulse the Dell keyboard LED output report during capture to avoid early bus suspend.
  --led-interval-ms MS  LED pulse interval when --keep-awake-led is set. Default: $LED_INTERVAL_MS.
  -h, --help            Show this help.

Physical topology expected:
  P-GREEN Cynthion CONTROL = build-machine
  P-GREEN Cynthion TARGET C = this Mac
  P-GREEN Cynthion TARGET A = Dell KB216 keyboard
  P-GREEN phone serial 63180DLCQ000AN remains directly on build-machine USB
EOF
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --execute)
            EXECUTE=yes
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
        --label)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --label needs a value" >&2
                exit 2
            }
            LABEL="$2"
            shift 2
            ;;
        --all-reports)
            NONZERO_ONLY=no
            shift
            ;;
        --no-event-monitor)
            EVENT_MONITOR=no
            shift
            ;;
        --no-value-monitor)
            VALUE_MONITOR=no
            shift
            ;;
        --no-all-keyboards-monitor)
            ALL_KEYBOARDS_MONITOR=no
            shift
            ;;
        --keep-awake-led)
            KEEP_AWAKE_LED=yes
            shift
            ;;
        --led-interval-ms)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --led-interval-ms needs a value" >&2
                exit 2
            }
            LED_INTERVAL_MS="$2"
            shift 2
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
if [ "$DURATION" -le 0 ]; then
    echo "ERROR: --duration must be positive" >&2
    exit 2
fi
case "$LED_INTERVAL_MS" in
    ''|*[!0-9]*)
        echo "ERROR: --led-interval-ms must be a positive integer" >&2
        exit 2
        ;;
esac
if [ "$LED_INTERVAL_MS" -le 0 ]; then
    echo "ERROR: --led-interval-ms must be positive" >&2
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

RUN_NAME="$TIMESTAMP-$LABEL"
LOCAL_RUN_DIR="$LOCAL_OUTPUT_ROOT/$RUN_NAME"
REMOTE_RUN_DIR="$REMOTE_OUTPUT_ROOT/$RUN_NAME"
MONITOR_BIN="$LOCAL_RUN_DIR/mac-hid-keyboard-report-monitor"
VALUE_BIN="$LOCAL_RUN_DIR/mac-hid-keyboard-value-monitor"
ALL_KEYBOARDS_BIN="$LOCAL_RUN_DIR/mac-hid-all-keyboard-report-monitor"
EVENT_BIN="$LOCAL_RUN_DIR/mac-key-event-monitor"
LED_BIN="$LOCAL_RUN_DIR/mac-hid-set-keyboard-led"
MONITOR_LOG="$LOCAL_RUN_DIR/mac-hid-keyboard-report-monitor.log"
VALUE_LOG="$LOCAL_RUN_DIR/mac-hid-keyboard-value-monitor.log"
ALL_KEYBOARDS_LOG="$LOCAL_RUN_DIR/mac-hid-all-keyboard-report-monitor.log"
EVENT_LOG="$LOCAL_RUN_DIR/mac-key-event-monitor.log"
LED_LOG="$LOCAL_RUN_DIR/mac-hid-led-keepawake.log"
CAPTURE_LOG="$LOCAL_RUN_DIR/capture.log"
SUMMARY_LOG="$LOCAL_RUN_DIR/pcap-summary.txt"
CLASSIFY_LOG="$LOCAL_RUN_DIR/correlation-classification.txt"
REMOTE_PCAP="$REMOTE_RUN_DIR/$LABEL.pcap"
REMOTE_SUMMARY="$REMOTE_RUN_DIR/pcap-summary.txt"

echo "run_name=$RUN_NAME"
echo "local_run_dir=$LOCAL_RUN_DIR"
echo "remote_run_dir=$REMOTE_RUN_DIR"
echo "duration_s=$DURATION"
echo "capture_speed=$CAPTURE_SPEED"
echo "execute=$EXECUTE"
echo "cynthion_serial=$CYNTHION_SERIAL"
echo "nonzero_only=$NONZERO_ONLY"
echo "event_monitor=$EVENT_MONITOR"
echo "value_monitor=$VALUE_MONITOR"
echo "all_keyboards_monitor=$ALL_KEYBOARDS_MONITOR"
echo "keep_awake_led=$KEEP_AWAKE_LED"
console_state="$(mac_console_state)"
echo "$console_state"

mkdir -p "$LOCAL_RUN_DIR"
clang -Wall -Wextra -framework IOKit -framework CoreFoundation \
    "$REPO_ROOT/scripts/mac-hid-keyboard-report-monitor.c" \
    -o "$MONITOR_BIN"
if [ "$VALUE_MONITOR" = yes ]; then
    clang -Wall -Wextra -framework IOKit -framework CoreFoundation \
        "$REPO_ROOT/scripts/mac-hid-keyboard-value-monitor.c" \
        -o "$VALUE_BIN"
fi
if [ "$ALL_KEYBOARDS_MONITOR" = yes ]; then
    clang -Wall -Wextra -framework IOKit -framework CoreFoundation \
        "$REPO_ROOT/scripts/mac-hid-all-keyboard-report-monitor.c" \
        -o "$ALL_KEYBOARDS_BIN"
fi
if [ "$EVENT_MONITOR" = yes ]; then
    clang -Wall -Wextra -framework ApplicationServices \
        "$REPO_ROOT/scripts/mac-key-event-monitor.c" \
        -o "$EVENT_BIN"
fi
if [ "$KEEP_AWAKE_LED" = yes ]; then
    clang -Wall -Wextra -framework IOKit -framework CoreFoundation \
        "$REPO_ROOT/scripts/mac-hid-set-keyboard-led.c" \
        -o "$LED_BIN"
fi

if [ "$EXECUTE" != yes ]; then
    echo "dry-run: compiled monitor=$MONITOR_BIN"
    if [ "$VALUE_MONITOR" = yes ]; then
        echo "dry-run: compiled value_monitor=$VALUE_BIN"
    fi
    if [ "$ALL_KEYBOARDS_MONITOR" = yes ]; then
        echo "dry-run: compiled all_keyboards_monitor=$ALL_KEYBOARDS_BIN"
    fi
    if [ "$EVENT_MONITOR" = yes ]; then
        echo "dry-run: compiled event_monitor=$EVENT_BIN"
    fi
    if [ "$KEEP_AWAKE_LED" = yes ]; then
        echo "dry-run: compiled led_keepalive=$LED_BIN"
    fi
    echo "dry-run: would capture speed=$CAPTURE_SPEED remote pcap=$REMOTE_PCAP"
    echo "dry-run: would write monitor log=$MONITOR_LOG"
    if [ "$VALUE_MONITOR" = yes ]; then
        echo "dry-run: would write value monitor log=$VALUE_LOG"
    fi
    if [ "$ALL_KEYBOARDS_MONITOR" = yes ]; then
        echo "dry-run: would write all-keyboards monitor log=$ALL_KEYBOARDS_LOG"
    fi
    if [ "$EVENT_MONITOR" = yes ]; then
        echo "dry-run: would write event monitor log=$EVENT_LOG"
    fi
    if [ "$KEEP_AWAKE_LED" = yes ]; then
        echo "dry-run: would write LED keepawake log=$LED_LOG"
    fi
    echo "dry-run: would write classification=$CLASSIFY_LOG"
    echo "dry-run: no Cynthion capture or monitor was started"
    exit 0
fi

monitor_args=(
    --vendor "$DELL_VENDOR"
    --product "$DELL_PRODUCT"
    --location "$DELL_LOCATION"
    --timeout "$DURATION"
)
if [ "$NONZERO_ONLY" = yes ]; then
    monitor_args+=(--nonzero-only)
fi

ssh "$BUILD_HOST" "mkdir -p '$REMOTE_RUN_DIR'"

set +e
ssh "$BUILD_HOST" \
    "source ~/expose-build/tools/cynthion-venv/bin/activate; python - capture --serial '$CYNTHION_SERIAL' --duration '$DURATION' --speed '$CAPTURE_SPEED' --power target-c --output '$REMOTE_PCAP' --execute" \
    < "$REPO_ROOT/scripts/cynthion-analyzer-headless-capture.py" \
    > "$CAPTURE_LOG" 2>&1 &
capture_pid=$!
set -e

sleep 1
set +e
"$MONITOR_BIN" "${monitor_args[@]}" > "$MONITOR_LOG" 2>&1 &
monitor_pid=$!

value_pid=
if [ "$VALUE_MONITOR" = yes ]; then
    "$VALUE_BIN" "${monitor_args[@]}" > "$VALUE_LOG" 2>&1 &
    value_pid=$!
fi

all_keyboards_pid=
if [ "$ALL_KEYBOARDS_MONITOR" = yes ]; then
    all_keyboard_args=(--timeout "$DURATION")
    if [ "$NONZERO_ONLY" = yes ]; then
        all_keyboard_args+=(--nonzero-only)
    fi
    "$ALL_KEYBOARDS_BIN" "${all_keyboard_args[@]}" > "$ALL_KEYBOARDS_LOG" 2>&1 &
    all_keyboards_pid=$!
fi

event_pid=
if [ "$EVENT_MONITOR" = yes ]; then
    "$EVENT_BIN" --timeout "$DURATION" --keydown-only --tap session > "$EVENT_LOG" 2>&1 &
    event_pid=$!
fi

led_pid=
if [ "$KEEP_AWAKE_LED" = yes ]; then
    (
        end_time=$((SECONDS + DURATION))
        while [ "$SECONDS" -lt "$end_time" ]; do
            "$LED_BIN" \
                --vendor "$DELL_VENDOR" \
                --product "$DELL_PRODUCT" \
                --location "$DELL_LOCATION" \
                --value 0x02 \
                --restore 0x00 \
                --delay-ms 50 >> "$LED_LOG" 2>&1
            sleep "$(awk "BEGIN { printf \"%.3f\", $LED_INTERVAL_MS / 1000 }")"
        done
    ) &
    led_pid=$!
fi

wait "$monitor_pid"
monitor_rc=$?
value_rc=0
if [ -n "${value_pid:-}" ]; then
    wait "$value_pid"
    value_rc=$?
fi
all_keyboards_rc=0
if [ -n "${all_keyboards_pid:-}" ]; then
    wait "$all_keyboards_pid"
    all_keyboards_rc=$?
fi
event_rc=0
if [ -n "${event_pid:-}" ]; then
    wait "$event_pid"
    event_rc=$?
fi
led_rc=0
if [ -n "${led_pid:-}" ]; then
    wait "$led_pid"
    led_rc=$?
fi
wait "$capture_pid"
capture_rc=$?
set -e

ssh "$BUILD_HOST" \
    "python3 -s - '$REMOTE_PCAP' > '$REMOTE_SUMMARY'" \
    < "$REPO_ROOT/scripts/summarize-cynthion-usb2-pcap.py"
ssh "$BUILD_HOST" "cat '$REMOTE_SUMMARY'" > "$SUMMARY_LOG"

{
    echo "run_name=$RUN_NAME"
    echo "local_run_dir=$LOCAL_RUN_DIR"
    echo "remote_run_dir=$REMOTE_RUN_DIR"
    echo "remote_pcap=$REMOTE_PCAP"
    echo "remote_summary=$REMOTE_SUMMARY"
    echo "local_monitor_log=$MONITOR_LOG"
    if [ "$VALUE_MONITOR" = yes ]; then
        echo "local_value_monitor_log=$VALUE_LOG"
    fi
    if [ "$ALL_KEYBOARDS_MONITOR" = yes ]; then
        echo "local_all_keyboards_monitor_log=$ALL_KEYBOARDS_LOG"
    fi
    if [ "$EVENT_MONITOR" = yes ]; then
        echo "local_event_monitor_log=$EVENT_LOG"
    fi
    if [ "$KEEP_AWAKE_LED" = yes ]; then
        echo "local_led_keepawake_log=$LED_LOG"
    fi
    echo "local_capture_log=$CAPTURE_LOG"
    echo "local_summary_log=$SUMMARY_LOG"
    echo "local_classification_log=$CLASSIFY_LOG"
    echo "monitor_rc=$monitor_rc"
    echo "value_rc=$value_rc"
    echo "all_keyboards_rc=$all_keyboards_rc"
    echo "event_rc=$event_rc"
    echo "led_rc=$led_rc"
    echo "capture_rc=$capture_rc"
    echo "$console_state"
} | tee "$LOCAL_RUN_DIR/run-summary.txt"

classify_rc=0
python3 "$REPO_ROOT/scripts/classify-p-green-cynthion-correlation-run.py" \
    "$LOCAL_RUN_DIR" > "$CLASSIFY_LOG" 2>&1 || classify_rc=$?

echo "monitor_tail:"
tail -20 "$MONITOR_LOG" || true
if [ "$VALUE_MONITOR" = yes ]; then
    echo "value_monitor_tail:"
    tail -20 "$VALUE_LOG" || true
fi
if [ "$ALL_KEYBOARDS_MONITOR" = yes ]; then
    echo "all_keyboards_monitor_tail:"
    tail -30 "$ALL_KEYBOARDS_LOG" || true
fi
if [ "$EVENT_MONITOR" = yes ]; then
    echo "event_monitor_tail:"
    tail -20 "$EVENT_LOG" || true
fi
if [ "$KEEP_AWAKE_LED" = yes ]; then
    echo "led_keepawake_tail:"
    tail -20 "$LED_LOG" || true
fi
echo "pcap_summary:"
cat "$SUMMARY_LOG"
echo "classification:"
cat "$CLASSIFY_LOG"

if [ "$monitor_rc" -ne 0 ] || [ "$value_rc" -ne 0 ] || [ "$all_keyboards_rc" -ne 0 ] || [ "$led_rc" -ne 0 ] || [ "$capture_rc" -ne 0 ] || [ "$classify_rc" -ne 0 ]; then
    exit 1
fi
