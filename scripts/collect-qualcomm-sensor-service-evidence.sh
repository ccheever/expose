#!/bin/bash
# Expose OS - Qualcomm sensor-service evidence capture
# @ref LLP 0118#9-immediate-driver-study-workstream - collect clean driver-study evidence before choosing HAL, QMI, or direct-IIO work

set -euo pipefail

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
OUTPUT_ROOT="${OUTPUT_ROOT:-$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/sensor-service-probe}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUTPUT_DIR="${OUTPUT_DIR:-$OUTPUT_ROOT/$STAMP}"
EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-}"
ADB_SERIAL="${ANDROID_SERIAL:-}"
FAILURES=()

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

capture_optional() {
    local target="$1"
    local label="$2"
    shift
    shift
    if "$@" >"$target" 2>&1; then
        return 0
    fi
    FAILURES+=("$label")
    return 0
}

trim_cr() {
    tr -d '\r'
}

adb_cmd() {
    if [ -n "$ADB_SERIAL" ]; then
        adb -s "$ADB_SERIAL" "$@"
    else
        adb "$@"
    fi
}

remote_sh() {
    printf '%s\n' "$1" | adb_cmd shell sh
}

adb_device_count() {
    adb devices 2>/dev/null | awk 'NR > 1 && NF >= 2 { count += 1 } END { print count + 0 }'
}

assert_adb_product_if_requested() {
    local product

    if [ -z "$EXPECTED_ADB_PRODUCT" ]; then
        return 0
    fi

    product="$(adb_cmd shell getprop ro.product.device 2>/dev/null | trim_cr || true)"
    if [ -z "$product" ]; then
        echo "ERROR: Could not determine adb product; unset EXPECTED_ADB_PRODUCT for non-Android Linux targets." >&2
        exit 1
    fi

    if [ "$product" != "$EXPECTED_ADB_PRODUCT" ]; then
        echo "ERROR: Refusing to capture adb device product '$product'; expected '$EXPECTED_ADB_PRODUCT'." >&2
        exit 1
    fi
}

capture_remote_filtered_dmesg() {
    local target="$1"
    local pattern
    pattern='remoteproc|adsp|slpi|ssc|sns|sensor|sensors|qrtr|qmi|fastrpc|rpmsg|glink|qcom_smd|registry|calib|iio|industrialio|icm|invensense|stk|sensortek|och|magnet|gyro|acceler|proximity|ambient|light'

    capture_optional "$target" "dmesg-sensor-service-filtered" \
        remote_sh "dmesg 2>/dev/null | grep -Ei '$pattern' || true"
}

capture_remote_filtered_ps() {
    local target="$1"
    local pattern
    pattern='sensor|sensors|sns|ssc|smgr|qrtr|qmi|rmtfs|remoteproc|fastrpc|adsp|slpi'

    capture_optional "$target" "ps-sensor-service-filtered" \
        remote_sh "(ps -A -o USER,PID,PPID,NAME,ARGS 2>/dev/null || ps -ef 2>/dev/null || ps 2>/dev/null) | grep -Ei '$pattern' || true"
}

capture_remote_filtered_logcat() {
    local target="$1"
    local pattern
    pattern='sensor|sensors|sns|ssc|smgr|suid|qsh|qrtr|qmi|registry|calib|icm536|och191|stk6b|acceler|gyro|magnet|proximity|ambient_light'

    capture_optional "$target" "logcat-sensor-service-filtered" \
        remote_sh "command -v logcat >/dev/null 2>&1 && logcat -b all -d 2>/dev/null | grep -Ei '$pattern' || true"
}

capture_remote_filtered_ss() {
    local target="$1"
    local pattern
    pattern='qrtr|qmi|qipcrtr|sensor|sns|ssc|glink|fastrpc|unix|netlink'

    capture_optional "$target" "ss-sensor-service-filtered" \
        remote_sh "command -v ss >/dev/null 2>&1 && ss -a 2>&1 | grep -Ei '$pattern' || true"
}

capture_iio_summary() {
    local target="$1"

    capture_optional "$target" "iio-summary" remote_sh '
        for device in /sys/bus/iio/devices/iio:device*; do
            [ -e "$device" ] || continue
            echo "## $device"
            [ -f "$device/name" ] && printf "name=" && cat "$device/name"
            for file in "$device"/*; do
                [ -f "$file" ] && basename "$file"
            done | sort
        done
    '
}

capture_sensor_artifact_metadata() {
    local target="$1"

    capture_optional "$target" "sensor-artifact-metadata" remote_sh '
        paths="/vendor/etc/sensors /vendor/etc/sns /odm/etc/sensors /odm/etc/sns /mnt/vendor/persist/sensors /persist/sensors"
        for root in $paths; do
            [ -e "$root" ] || continue
            echo "## $root"
            find "$root" -maxdepth 3 -type f -exec ls -l {} \; 2>/dev/null | sort
            if command -v sha256sum >/dev/null 2>&1; then
                find "$root" -maxdepth 3 -type f -exec sha256sum {} \; 2>/dev/null | sort
            fi
        done
    '
}

require_command adb

if [ -z "$ADB_SERIAL" ] && [ "$(adb_device_count)" -gt 1 ]; then
    echo "ERROR: Multiple adb devices are connected. Set ANDROID_SERIAL to the target device." >&2
    exit 1
fi

if ! adb_cmd get-state >/dev/null 2>&1 || ! adb_cmd shell true >/dev/null 2>&1; then
    echo "ERROR: No adb shell is reachable." >&2
    exit 1
fi

assert_adb_product_if_requested

mkdir -p "$OUTPUT_DIR"
if [ "$OUTPUT_DIR" = "$OUTPUT_ROOT/$STAMP" ]; then
    ln -sfn "$STAMP" "$OUTPUT_ROOT/latest"
fi

{
    echo "timestamp_utc=$STAMP"
    echo "serial=$(adb_cmd get-serialno)"
    echo "adb_state=$(adb_cmd get-state 2>/dev/null | trim_cr || true)"
    echo "android_serial_env=${ADB_SERIAL:-}"
    echo "expected_adb_product=${EXPECTED_ADB_PRODUCT:-}"
    echo "uname=$(remote_sh 'uname -a 2>/dev/null' | trim_cr || true)"
    echo "product=$(remote_sh 'getprop ro.product.device 2>/dev/null' | trim_cr || true)"
    echo "model=$(remote_sh 'getprop ro.product.model 2>/dev/null' | trim_cr || true)"
    echo "build_fingerprint=$(remote_sh 'getprop ro.build.fingerprint 2>/dev/null' | trim_cr || true)"
    echo "proc_cmdline=$(remote_sh 'cat /proc/cmdline 2>/dev/null' | trim_cr || true)"
} >"$OUTPUT_DIR/summary.txt"

capture_optional "$OUTPUT_DIR/uname.txt" "uname" remote_sh "uname -a"
capture_optional "$OUTPUT_DIR/proc-cmdline.txt" "proc-cmdline" remote_sh "cat /proc/cmdline"
capture_optional "$OUTPUT_DIR/proc-version.txt" "proc-version" remote_sh "cat /proc/version"
capture_optional "$OUTPUT_DIR/getprop.txt" "getprop" remote_sh "getprop"
capture_optional "$OUTPUT_DIR/dmesg.txt" "dmesg" remote_sh "dmesg"
capture_remote_filtered_dmesg "$OUTPUT_DIR/dmesg-sensor-service-filtered.txt"
capture_remote_filtered_logcat "$OUTPUT_DIR/logcat-sensor-service-filtered.txt"
capture_remote_filtered_ss "$OUTPUT_DIR/ss-sensor-service-filtered.txt"
capture_optional "$OUTPUT_DIR/ps-all.txt" "ps-all" remote_sh "ps -A -o USER,PID,PPID,NAME,ARGS 2>/dev/null || ps -ef 2>/dev/null || ps 2>/dev/null"
capture_remote_filtered_ps "$OUTPUT_DIR/ps-sensor-service-filtered.txt"
capture_optional "$OUTPUT_DIR/proc-net-list.txt" "proc-net-list" remote_sh "ls -1 /proc/net 2>/dev/null | sort"
capture_optional "$OUTPUT_DIR/dev-transport-nodes.txt" "dev-transport-nodes" remote_sh "ls -l /dev/* /dev/socket/* 2>/dev/null | grep -Ei 'qrtr|qmi|smd|rpmsg|glink|fastrpc|adsp|sns|ssc|sensor|ssgqmig|qcrild' || true"
capture_optional "$OUTPUT_DIR/remoteproc-ls.txt" "remoteproc-ls" remote_sh "for path in /sys/class/remoteproc /sys/kernel/debug/remoteproc; do [ -e \"\$path\" ] && echo \"## \$path\" && ls -la \"\$path\"; done"
capture_optional "$OUTPUT_DIR/remoteproc-state.txt" "remoteproc-state" remote_sh "for f in /sys/class/remoteproc/remoteproc*/name /sys/class/remoteproc/remoteproc*/state /sys/class/remoteproc/remoteproc*/firmware; do [ -e \"\$f\" ] && echo \"## \$f\" && cat \"\$f\"; done"
capture_optional "$OUTPUT_DIR/rpmsg-devices.txt" "rpmsg-devices" remote_sh "find /sys/bus/rpmsg/devices -maxdepth 2 -print 2>/dev/null | sort"
capture_optional "$OUTPUT_DIR/qrtr-lookup.txt" "qrtr-lookup" remote_sh "command -v qrtr-lookup >/dev/null 2>&1 && qrtr-lookup || true"
capture_optional "$OUTPUT_DIR/qrtr-lookup-verbose.txt" "qrtr-lookup-verbose" remote_sh "command -v qrtr-lookup >/dev/null 2>&1 && qrtr-lookup -v || true"
capture_optional "$OUTPUT_DIR/proc-net-qrtr.txt" "proc-net-qrtr" remote_sh "cat /proc/net/qrtr"
capture_optional "$OUTPUT_DIR/debug-qrtr.txt" "debug-qrtr" remote_sh "find /sys/kernel/debug/qrtr -maxdepth 3 -type f -print -exec cat {} \; 2>/dev/null"
capture_optional "$OUTPUT_DIR/iio-devices.txt" "iio-devices" remote_sh "find /sys/bus/iio/devices -maxdepth 3 -print 2>/dev/null | sort"
capture_iio_summary "$OUTPUT_DIR/iio-summary.txt"
capture_optional "$OUTPUT_DIR/iio-info.txt" "iio-info" remote_sh "command -v iio_info >/dev/null 2>&1 && iio_info || true"
capture_optional "$OUTPUT_DIR/i2c-devices.txt" "i2c-devices" remote_sh "find /sys/bus/i2c/devices -maxdepth 3 -print 2>/dev/null | sort"
capture_optional "$OUTPUT_DIR/spi-devices.txt" "spi-devices" remote_sh "find /sys/bus/spi/devices -maxdepth 3 -print 2>/dev/null | sort"
capture_optional "$OUTPUT_DIR/platform-sensor-device-names.txt" "platform-sensor-device-names" remote_sh "for device in /sys/bus/platform/devices/*; do [ -e \"\$device\" ] && basename \"\$device\"; done 2>/dev/null | grep -Ei 'qmi|qrtr|sensor|sns|ssc|slpi|adsp|fastrpc|icm|stk|och|magnet|gyro|proximity|light' || true"
capture_sensor_artifact_metadata "$OUTPUT_DIR/sensor-artifact-metadata.txt"
capture_optional "$OUTPUT_DIR/service-list.txt" "service-list" remote_sh "service list 2>/dev/null"
capture_optional "$OUTPUT_DIR/lshal-sensors.txt" "lshal-sensors" remote_sh "lshal 2>/dev/null | grep -Ei 'sensor|sensors|qti|nothing' || true"
capture_optional "$OUTPUT_DIR/dumpsys-sensorservice.txt" "dumpsys-sensorservice" remote_sh "dumpsys sensorservice 2>/dev/null"
capture_optional "$OUTPUT_DIR/cmd-sensorservice.txt" "cmd-sensorservice" remote_sh "cmd sensorservice 2>/dev/null"

if [ "${#FAILURES[@]}" -gt 0 ]; then
    printf '%s\n' "${FAILURES[@]}" >"$OUTPUT_DIR/capture-failures.txt"
fi

echo "Saved Qualcomm sensor-service evidence bundle to: $OUTPUT_DIR"
