#!/bin/bash
# Expose OS - macOS USB enumeration monitor for Nothing stage0 probes
# @ref LLP 0114#m10-same-boot-usb-control-surface - host monitor must catch non-serial USB enumeration during stage0 bind

set -euo pipefail

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/probe-evidence"
PROBE_LABEL="${PROBE_LABEL:-macos-usb-monitor}"
MONITOR_SECONDS="${MONITOR_SECONDS:-210}"
INTERVAL_SECONDS="${INTERVAL_SECONDS:-1}"
OUTPUT_DIR_ARG=""

usage() {
    cat >&2 <<EOF
Usage: $0 [--label LABEL] [--seconds SECONDS] [--interval SECONDS] [--output-dir DIR]

Continuously captures macOS USB enumeration state while a stage0 USB-control
probe runs. Full ioreg snapshots are stored at the initial state, final state,
and whenever the host-visible USB tree or serial device list changes.
EOF
}

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

require_positive_integer() {
    local name="$1"
    local value="$2"

    case "$value" in
        ""|*[!0-9]*)
            echo "ERROR: $name must be a positive integer: $value" >&2
            exit 1
            ;;
    esac

    if [ "$value" -le 0 ]; then
        echo "ERROR: $name must be greater than zero: $value" >&2
        exit 1
    fi
}

timestamp_utc() {
    date -u +%Y-%m-%dT%H:%M:%SZ
}

stamp_utc() {
    date -u +%Y%m%dT%H%M%SZ
}

file_hash() {
    shasum -a 256 "$1" | awk '{ print $1 }'
}

normalized_ioreg_hash() {
    sed -E \
        -e '/"IOKitDiagnostics" = /d' \
        -e '/"controller-statistics" = /d' \
        -e 's/, busy [0-9]+ \([0-9]+ ms\)/, busy X (X ms)/g' \
        "$1" | shasum -a 256 | awk '{ print $1 }'
}

capture_serial_devices() {
    {
        ls -1 /dev/cu.* /dev/tty.* 2>/dev/null || true
    } | sort -u
}

capture_current_state() {
    local prefix="$1"

    capture_serial_devices >"$prefix.serial-devices.txt"
    ioreg -p IOUSB -l -w0 >"$prefix.ioreg-iousb.txt" 2>&1 || true
    ioreg -p IOUSBHost -l -w0 >"$prefix.ioreg-iousbhost.txt" 2>&1 || true
    ioreg -p IOService -r -l -w0 -c IOUSBHostDevice >"$prefix.ioreg-usbhostdevice.txt" 2>&1 || true
}

capture_system_profiler_usb() {
    local target="$1"

    if command -v system_profiler >/dev/null 2>&1; then
        system_profiler SPUSBDataType -detailLevel mini >"$target" 2>&1 || true
    else
        echo "system_profiler unavailable" >"$target"
    fi
}

copy_snapshot() {
    local prefix="$1"
    local label="$2"
    local target_prefix="$OUTPUT_DIR/snapshots/$label"

    cp "$prefix.serial-devices.txt" "$target_prefix.serial-devices.txt"
    cp "$prefix.ioreg-iousb.txt" "$target_prefix.ioreg-iousb.txt"
    cp "$prefix.ioreg-iousbhost.txt" "$target_prefix.ioreg-iousbhost.txt"
    cp "$prefix.ioreg-usbhostdevice.txt" "$target_prefix.ioreg-usbhostdevice.txt"
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --label)
            shift
            if [ "$#" -eq 0 ]; then
                usage
                exit 1
            fi
            PROBE_LABEL="$1"
            ;;
        --seconds)
            shift
            if [ "$#" -eq 0 ]; then
                usage
                exit 1
            fi
            MONITOR_SECONDS="$1"
            ;;
        --interval)
            shift
            if [ "$#" -eq 0 ]; then
                usage
                exit 1
            fi
            INTERVAL_SECONDS="$1"
            ;;
        --output-dir)
            shift
            if [ "$#" -eq 0 ]; then
                usage
                exit 1
            fi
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

require_positive_integer MONITOR_SECONDS "$MONITOR_SECONDS"
require_positive_integer INTERVAL_SECONDS "$INTERVAL_SECONDS"
require_command ioreg
require_command shasum

STAMP="$(stamp_utc)"
if [ -n "$OUTPUT_DIR_ARG" ]; then
    OUTPUT_DIR="$OUTPUT_DIR_ARG"
else
    OUTPUT_DIR="$OUTPUT_ROOT/${STAMP}-${PROBE_LABEL}"
fi

TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/expose-macos-usb-monitor.XXXXXX")"
trap 'rm -rf "$TMP_DIR"' EXIT

mkdir -p "$OUTPUT_DIR/snapshots"
ln -sfn "$(basename "$OUTPUT_DIR")" "$OUTPUT_ROOT/latest-host-usb-monitor"

{
    echo "timestamp_utc=$STAMP"
    echo "probe_label=$PROBE_LABEL"
    echo "monitor_seconds=$MONITOR_SECONDS"
    echo "interval_seconds=$INTERVAL_SECONDS"
    echo "output_dir=$OUTPUT_DIR"
    echo "host_kernel=$(uname -srm)"
    echo "ioreg_hash_normalization=drop_IOKitDiagnostics_and_controller_statistics"
} >"$OUTPUT_DIR/summary.txt"

if [ "$(uname -s)" != "Darwin" ]; then
    echo "warning=non_darwin_host" >>"$OUTPUT_DIR/summary.txt"
fi

echo "timestamp_utc	elapsed_seconds	serial_changed	iousb_changed	iousbhost_changed	usbhostdevice_changed" \
    >"$OUTPUT_DIR/change-events.tsv"

capture_current_state "$TMP_DIR/initial"
copy_snapshot "$TMP_DIR/initial" "000-initial"
capture_system_profiler_usb "$OUTPUT_DIR/system-profiler-usb.initial.txt"

cp "$TMP_DIR/initial.serial-devices.txt" "$OUTPUT_DIR/serial-devices.initial.txt"

last_serial_hash="$(file_hash "$TMP_DIR/initial.serial-devices.txt")"
last_iousb_hash="$(normalized_ioreg_hash "$TMP_DIR/initial.ioreg-iousb.txt")"
last_iousbhost_hash="$(normalized_ioreg_hash "$TMP_DIR/initial.ioreg-iousbhost.txt")"
last_usbhostdevice_hash="$(normalized_ioreg_hash "$TMP_DIR/initial.ioreg-usbhostdevice.txt")"

serial_change_count=0
iousb_change_count=0
iousbhost_change_count=0
usbhostdevice_change_count=0
snapshot_count=1
monitor_start=$SECONDS
deadline=$((SECONDS + MONITOR_SECONDS))

while [ "$SECONDS" -lt "$deadline" ]; do
    sleep "$INTERVAL_SECONDS"
    capture_current_state "$TMP_DIR/current"

    current_serial_hash="$(file_hash "$TMP_DIR/current.serial-devices.txt")"
    current_iousb_hash="$(normalized_ioreg_hash "$TMP_DIR/current.ioreg-iousb.txt")"
    current_iousbhost_hash="$(normalized_ioreg_hash "$TMP_DIR/current.ioreg-iousbhost.txt")"
    current_usbhostdevice_hash="$(normalized_ioreg_hash "$TMP_DIR/current.ioreg-usbhostdevice.txt")"

    serial_changed=no
    iousb_changed=no
    iousbhost_changed=no
    usbhostdevice_changed=no
    changed=0

    if [ "$current_serial_hash" != "$last_serial_hash" ]; then
        serial_changed=yes
        serial_change_count=$((serial_change_count + 1))
        changed=1
    fi
    if [ "$current_iousb_hash" != "$last_iousb_hash" ]; then
        iousb_changed=yes
        iousb_change_count=$((iousb_change_count + 1))
        changed=1
    fi
    if [ "$current_iousbhost_hash" != "$last_iousbhost_hash" ]; then
        iousbhost_changed=yes
        iousbhost_change_count=$((iousbhost_change_count + 1))
        changed=1
    fi
    if [ "$current_usbhostdevice_hash" != "$last_usbhostdevice_hash" ]; then
        usbhostdevice_changed=yes
        usbhostdevice_change_count=$((usbhostdevice_change_count + 1))
        changed=1
    fi

    if [ "$changed" -eq 1 ]; then
        event_time="$(timestamp_utc)"
        snapshot_label="$(printf '%03d-%s-change' "$snapshot_count" "$(stamp_utc)")"
        copy_snapshot "$TMP_DIR/current" "$snapshot_label"
        printf '%s\t%d\t%s\t%s\t%s\t%s\n' \
            "$event_time" "$((SECONDS - monitor_start))" "$serial_changed" "$iousb_changed" \
            "$iousbhost_changed" "$usbhostdevice_changed" >>"$OUTPUT_DIR/change-events.tsv"
        snapshot_count=$((snapshot_count + 1))
    fi

    last_serial_hash="$current_serial_hash"
    last_iousb_hash="$current_iousb_hash"
    last_iousbhost_hash="$current_iousbhost_hash"
    last_usbhostdevice_hash="$current_usbhostdevice_hash"
done

capture_current_state "$TMP_DIR/final"
copy_snapshot "$TMP_DIR/final" "999-final"
capture_system_profiler_usb "$OUTPUT_DIR/system-profiler-usb.final.txt"
cp "$TMP_DIR/final.serial-devices.txt" "$OUTPUT_DIR/serial-devices.final.txt"

comm -13 "$TMP_DIR/initial.serial-devices.txt" "$TMP_DIR/final.serial-devices.txt" \
    >"$OUTPUT_DIR/serial-devices.added.txt" || true
comm -23 "$TMP_DIR/initial.serial-devices.txt" "$TMP_DIR/final.serial-devices.txt" \
    >"$OUTPUT_DIR/serial-devices.removed.txt" || true

added_serial_count="$(wc -l <"$OUTPUT_DIR/serial-devices.added.txt" | tr -d ' ')"
removed_serial_count="$(wc -l <"$OUTPUT_DIR/serial-devices.removed.txt" | tr -d ' ')"

{
    echo "finished_utc=$(timestamp_utc)"
    echo "serial_change_count=$serial_change_count"
    echo "iousb_change_count=$iousb_change_count"
    echo "iousbhost_change_count=$iousbhost_change_count"
    echo "usbhostdevice_change_count=$usbhostdevice_change_count"
    echo "added_serial_device_count=$added_serial_count"
    echo "removed_serial_device_count=$removed_serial_count"
    echo "snapshot_count=$((snapshot_count + 1))"
} >>"$OUTPUT_DIR/summary.txt"

echo "Saved macOS USB monitor bundle to: $OUTPUT_DIR"
