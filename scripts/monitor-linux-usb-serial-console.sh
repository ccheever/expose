#!/bin/bash
# Expose OS - Linux CDC ACM serial console monitor for stage0 probes
# @ref LLP 0114#m10-same-boot-usb-control-surface - ACM status/reboot commands are the simplest Linux same-boot control path

set -euo pipefail

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
OUTPUT_ROOT="${OUTPUT_ROOT:-$EXPOSE_BUILD_ROOT/firmware/expose-stage0/probe-evidence}"
PROBE_LABEL="${PROBE_LABEL:-linux-usb-serial-console}"
DEVICE_GLOB="${DEVICE_GLOB:-/dev/ttyACM*}"
OPEN_TIMEOUT_SECONDS="${OPEN_TIMEOUT_SECONDS:-150}"
CAPTURE_SECONDS="${CAPTURE_SECONDS:-90}"
FIRST_WRITE="${FIRST_WRITE:-status}"
FIRST_WRITE_DELAY_SECONDS="${FIRST_WRITE_DELAY_SECONDS:-2}"
FINAL_WRITE="${FINAL_WRITE:-}"
FINAL_WRITE_DELAY_SECONDS="${FINAL_WRITE_DELAY_SECONDS:-0}"
OUTPUT_DIR_ARG=""
reader_pid=""
OUTPUT_DIR=""
FINALIZED=0
SERIAL_FD_OPEN=0

usage() {
    cat >&2 <<EOF
Usage: $0 [--label LABEL] [--device-glob GLOB] [--open-timeout SECONDS]
          [--capture-seconds SECONDS] [--first-write TEXT] [--first-write-delay SECONDS]
          [--final-write TEXT] [--final-write-delay SECONDS] [--output-dir DIR]

Waits for a Linux CDC ACM stage0 serial endpoint, opens it, captures text, and
optionally sends newline-terminated commands such as "status".
EOF
}

require_nonnegative_integer() {
    local name="$1"
    local value="$2"

    case "$value" in
        ""|*[!0-9]*)
            echo "ERROR: $name must be a non-negative integer: $value" >&2
            exit 1
            ;;
    esac
}

timestamp_utc() {
    date -u +%Y-%m-%dT%H:%M:%SZ
}

stamp_utc() {
    date -u +%Y%m%dT%H%M%SZ
}

capture_serial_devices() {
    {
        ls -l /dev/ttyACM* 2>/dev/null || true
        if command -v udevadm >/dev/null 2>&1; then
            for node in /dev/ttyACM*; do
                [ -e "$node" ] || continue
                echo "== $node udev =="
                udevadm info -q property -n "$node" 2>/dev/null | sed -n '1,80p' || true
            done
        fi
    }
}

first_matching_device() {
    local devices

    devices="$(ls -1 $DEVICE_GLOB 2>/dev/null | sort | head -1 || true)"
    if [ -n "$devices" ]; then
        printf '%s\n' "$devices"
        return 0
    fi
    return 1
}

write_command() {
    local delay_seconds="$1"
    local command_text="$2"
    local label="$3"

    if [ -z "$command_text" ]; then
        return 0
    fi

    if [ "$delay_seconds" -gt 0 ]; then
        sleep "$delay_seconds"
    fi

    {
        echo "timestamp_utc=$(timestamp_utc)"
        echo "label=$label"
        echo "command=$command_text"
    } >>"$OUTPUT_DIR/writes.txt"

    if [ "$SERIAL_FD_OPEN" -ne 1 ]; then
        echo "result=failed reason=fd_not_open" >>"$OUTPUT_DIR/writes.txt"
        return 0
    fi

    if printf '%s\n' "$command_text" >&3 2>>"$OUTPUT_DIR/write-errors.txt"; then
        echo "result=ok" >>"$OUTPUT_DIR/writes.txt"
    else
        echo "result=failed" >>"$OUTPUT_DIR/writes.txt"
    fi
}

stop_reader() {
    if [ -n "$reader_pid" ] && kill -0 "$reader_pid" >/dev/null 2>&1; then
        kill "$reader_pid" >/dev/null 2>&1 || true
        wait "$reader_pid" >/dev/null 2>&1 || true
    fi
    if [ "$SERIAL_FD_OPEN" -eq 1 ]; then
        exec 3>&- 3<&- || true
        SERIAL_FD_OPEN=0
    fi
}

cleanup() {
    set +e
    stop_reader
    if [ -n "$OUTPUT_DIR" ] && [ -d "$OUTPUT_DIR" ] && [ "$FINALIZED" -eq 0 ]; then
        capture_serial_devices >"$OUTPUT_DIR/serial-devices.final.txt"
        {
            echo "finished_utc=$(timestamp_utc)"
            echo "result=interrupted"
            if [ -f "$OUTPUT_DIR/serial-read.txt" ]; then
                echo "serial_read_bytes=$(wc -c <"$OUTPUT_DIR/serial-read.txt" | tr -d ' ')"
            fi
        } >>"$OUTPUT_DIR/summary.txt"
        FINALIZED=1
    fi
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --label)
            shift
            [ "$#" -gt 0 ] || { usage; exit 1; }
            PROBE_LABEL="$1"
            ;;
        --device-glob)
            shift
            [ "$#" -gt 0 ] || { usage; exit 1; }
            DEVICE_GLOB="$1"
            ;;
        --open-timeout)
            shift
            [ "$#" -gt 0 ] || { usage; exit 1; }
            OPEN_TIMEOUT_SECONDS="$1"
            ;;
        --capture-seconds)
            shift
            [ "$#" -gt 0 ] || { usage; exit 1; }
            CAPTURE_SECONDS="$1"
            ;;
        --first-write)
            shift
            [ "$#" -gt 0 ] || { usage; exit 1; }
            FIRST_WRITE="$1"
            ;;
        --first-write-delay)
            shift
            [ "$#" -gt 0 ] || { usage; exit 1; }
            FIRST_WRITE_DELAY_SECONDS="$1"
            ;;
        --final-write)
            shift
            [ "$#" -gt 0 ] || { usage; exit 1; }
            FINAL_WRITE="$1"
            ;;
        --final-write-delay)
            shift
            [ "$#" -gt 0 ] || { usage; exit 1; }
            FINAL_WRITE_DELAY_SECONDS="$1"
            ;;
        --output-dir)
            shift
            [ "$#" -gt 0 ] || { usage; exit 1; }
            OUTPUT_DIR_ARG="$1"
            ;;
        --help|-h)
            usage
            exit 0
            ;;
        *)
            echo "ERROR: Unknown argument: $1" >&2
            usage
            exit 1
            ;;
    esac
    shift
done

require_nonnegative_integer OPEN_TIMEOUT_SECONDS "$OPEN_TIMEOUT_SECONDS"
require_nonnegative_integer CAPTURE_SECONDS "$CAPTURE_SECONDS"
require_nonnegative_integer FIRST_WRITE_DELAY_SECONDS "$FIRST_WRITE_DELAY_SECONDS"
require_nonnegative_integer FINAL_WRITE_DELAY_SECONDS "$FINAL_WRITE_DELAY_SECONDS"

STAMP="$(stamp_utc)"
if [ -n "$OUTPUT_DIR_ARG" ]; then
    OUTPUT_DIR="$OUTPUT_DIR_ARG"
else
    OUTPUT_DIR="$OUTPUT_ROOT/${STAMP}-${PROBE_LABEL}"
fi

mkdir -p "$OUTPUT_DIR"
ln -sfn "$(basename "$OUTPUT_DIR")" "$(dirname "$OUTPUT_DIR")/latest-host-serial-console"
trap cleanup EXIT

{
    echo "timestamp_utc=$STAMP"
    echo "probe_label=$PROBE_LABEL"
    echo "device_glob=$DEVICE_GLOB"
    echo "open_timeout_seconds=$OPEN_TIMEOUT_SECONDS"
    echo "capture_seconds=$CAPTURE_SECONDS"
    echo "first_write=$FIRST_WRITE"
    echo "first_write_delay_seconds=$FIRST_WRITE_DELAY_SECONDS"
    echo "final_write=$FINAL_WRITE"
    echo "final_write_delay_seconds=$FINAL_WRITE_DELAY_SECONDS"
    echo "host_kernel=$(uname -srm)"
    echo "host_user=$(id -un 2>/dev/null || true)"
    echo "host_groups=$(id -nG 2>/dev/null | tr ' ' ',' || true)"
} >"$OUTPUT_DIR/summary.txt"

capture_serial_devices >"$OUTPUT_DIR/serial-devices.initial.txt"

deadline=$((SECONDS + OPEN_TIMEOUT_SECONDS))
DEVICE_PATH=""
while [ "$SECONDS" -lt "$deadline" ]; do
    if DEVICE_PATH="$(first_matching_device)"; then
        break
    fi
    sleep 1
done

if [ -z "$DEVICE_PATH" ]; then
    echo "result=no_device" >>"$OUTPUT_DIR/summary.txt"
    echo "finished_utc=$(timestamp_utc)" >>"$OUTPUT_DIR/summary.txt"
    capture_serial_devices >"$OUTPUT_DIR/serial-devices.final.txt"
    FINALIZED=1
    echo "ERROR: No serial device matching $DEVICE_GLOB appeared." >&2
    exit 1
fi

{
    echo "device_path=$DEVICE_PATH"
    echo "device_opened_utc=$(timestamp_utc)"
} >>"$OUTPUT_DIR/summary.txt"
capture_serial_devices >"$OUTPUT_DIR/serial-devices.opened.txt"

if ! stty -F "$DEVICE_PATH" 115200 raw -echo >"$OUTPUT_DIR/stty.txt" 2>&1; then
    echo "stty_result=failed" >>"$OUTPUT_DIR/summary.txt"
fi

if ! exec 3<>"$DEVICE_PATH"; then
    {
        echo "result=open_failed"
        echo "finished_utc=$(timestamp_utc)"
    } >>"$OUTPUT_DIR/summary.txt"
    FINALIZED=1
    echo "ERROR: Could not open $DEVICE_PATH. Check udev permissions." >&2
    exit 1
fi
SERIAL_FD_OPEN=1

cat <&3 >"$OUTPUT_DIR/serial-read.txt" 2>"$OUTPUT_DIR/serial-read.err" &
reader_pid="$!"
echo "reader_pid=$reader_pid" >>"$OUTPUT_DIR/summary.txt"
echo "serial_fd=3" >>"$OUTPUT_DIR/summary.txt"

write_command "$FIRST_WRITE_DELAY_SECONDS" "$FIRST_WRITE" "first"

if [ -n "$FINAL_WRITE" ]; then
    write_command "$FINAL_WRITE_DELAY_SECONDS" "$FINAL_WRITE" "final"
    remaining=$((CAPTURE_SECONDS - FIRST_WRITE_DELAY_SECONDS - FINAL_WRITE_DELAY_SECONDS))
    if [ "$remaining" -gt 0 ]; then
        sleep "$remaining"
    fi
else
    sleep "$CAPTURE_SECONDS"
fi

capture_serial_devices >"$OUTPUT_DIR/serial-devices.final.txt"
if kill -0 "$reader_pid" >/dev/null 2>&1; then
    echo "reader_still_running=yes" >>"$OUTPUT_DIR/summary.txt"
else
    echo "reader_still_running=no" >>"$OUTPUT_DIR/summary.txt"
fi

stop_reader

{
    echo "finished_utc=$(timestamp_utc)"
    echo "result=ok"
    echo "serial_read_bytes=$(wc -c <"$OUTPUT_DIR/serial-read.txt" | tr -d ' ')"
} >>"$OUTPUT_DIR/summary.txt"
FINALIZED=1

echo "Saved Linux serial console bundle to: $OUTPUT_DIR"
