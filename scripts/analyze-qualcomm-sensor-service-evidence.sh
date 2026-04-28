#!/bin/bash
# Expose OS - Qualcomm sensor-service evidence analyzer
# @ref LLP 0118#9-immediate-driver-study-workstream - reduce clean evidence bundles to driver-path decisions

set -euo pipefail

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
DEFAULT_BUNDLE_DIR="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/sensor-service-probe/latest"

usage() {
    cat >&2 <<'EOF'
Usage: ./scripts/analyze-qualcomm-sensor-service-evidence.sh [bundle-dir]

Default bundle-dir:
  ~/expose-build/firmware/nothing-4a-pro/sensor-service-probe/latest

The analyzer is read-only with respect to the device. It reads a local bundle
produced by collect-qualcomm-sensor-service-evidence.sh and prints the decision
gates from docs/qualcomm-sensor-service-probe-checklist.md.
EOF
}

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
    usage
    exit 0
fi

BUNDLE_DIR="${1:-$DEFAULT_BUNDLE_DIR}"
if [ -L "$BUNDLE_DIR" ]; then
    BUNDLE_DIR="$(cd "$(dirname "$BUNDLE_DIR")" && pwd)/$(readlink "$BUNDLE_DIR")"
fi

if [ ! -d "$BUNDLE_DIR" ]; then
    echo "ERROR: Bundle directory not found: $BUNDLE_DIR" >&2
    exit 1
fi

file_has() {
    local path="$1"
    local pattern="$2"

    [ -f "$path" ] && grep -E -i -q "$pattern" "$path"
}

file_has_fixed() {
    local path="$1"
    local pattern="$2"

    [ -f "$path" ] && grep -F -q "$pattern" "$path"
}

file_nonempty() {
    local path="$1"

    [ -s "$path" ]
}

missing_label() {
    local label="$1"
    local failures="$BUNDLE_DIR/capture-failures.txt"

    [ -f "$failures" ] && grep -Fx -q "$label" "$failures"
}

summary_value() {
    local key="$1"
    local file="$BUNDLE_DIR/summary.txt"

    if [ ! -f "$file" ]; then
        return 0
    fi

    sed -n "s/^$key=//p" "$file" | head -n 1
}

count_lines() {
    local path="$1"

    if [ ! -s "$path" ]; then
        echo 0
        return
    fi

    wc -l <"$path" | tr -d ' '
}

count_matching_lines() {
    local path="$1"
    local pattern="$2"

    if [ ! -f "$path" ]; then
        echo 0
        return
    fi

    grep -E -i "$pattern" "$path" | wc -l | tr -d ' '
}

first_matches() {
    local path="$1"
    local pattern="$2"
    local limit="${3:-8}"

    if [ ! -f "$path" ]; then
        return 0
    fi

    grep -E -i "$pattern" "$path" | head -n "$limit" || true
}

status_line() {
    local status="$1"
    local gate="$2"
    local detail="$3"

    printf '%-5s %s - %s\n' "$status" "$gate" "$detail"
}

has_android_sensor_api=no
has_stock_physical_sensors=no
has_sensor_daemons=no
has_sensor_configs=no
has_remoteproc_surface=no
has_qrtr_or_qmi_surface=no
has_readable_qrtr_inventory=no
has_iio_devices=no
has_direct_bus_entries=no

service_list="$BUNDLE_DIR/service-list.txt"
dumpsys_sensorservice="$BUNDLE_DIR/dumpsys-sensorservice.txt"
ps_sensor="$BUNDLE_DIR/ps-sensor-service-filtered.txt"
logcat_sensor="$BUNDLE_DIR/logcat-sensor-service-filtered.txt"
ss_sensor="$BUNDLE_DIR/ss-sensor-service-filtered.txt"
platform_names="$BUNDLE_DIR/platform-sensor-device-names.txt"
sensor_metadata="$BUNDLE_DIR/sensor-artifact-metadata.txt"
dev_transport="$BUNDLE_DIR/dev-transport-nodes.txt"
proc_net_list="$BUNDLE_DIR/proc-net-list.txt"
qrtr_lookup="$BUNDLE_DIR/qrtr-lookup.txt"
qrtr_lookup_verbose="$BUNDLE_DIR/qrtr-lookup-verbose.txt"
proc_net_qrtr="$BUNDLE_DIR/proc-net-qrtr.txt"
remoteproc_state="$BUNDLE_DIR/remoteproc-state.txt"
remoteproc_ls="$BUNDLE_DIR/remoteproc-ls.txt"
rpmsg_devices="$BUNDLE_DIR/rpmsg-devices.txt"
iio_devices="$BUNDLE_DIR/iio-devices.txt"
i2c_devices="$BUNDLE_DIR/i2c-devices.txt"
spi_devices="$BUNDLE_DIR/spi-devices.txt"

if file_has "$service_list" 'sensorservice|android\.hardware\.sensors' ||
    file_has "$dumpsys_sensorservice" 'Total [0-9]+ h/w sensors'; then
    has_android_sensor_api=yes
fi

if file_has "$dumpsys_sensorservice" 'icm536xx' &&
    file_has "$dumpsys_sensorservice" 'och191x' &&
    file_has "$dumpsys_sensorservice" 'stk_stk6b1x'; then
    has_stock_physical_sensors=yes
fi

if file_has "$ps_sensor" 'sscrpcd|sensorspd|qsap_sensors|sensors\.qti|android\.hardware\.sensors-service|sensor_extension'; then
    has_sensor_daemons=yes
fi

if file_has "$sensor_metadata" 'qrd_icm536xx_0\.json' &&
    file_has "$sensor_metadata" 'qrd_och191x_0\.json' &&
    file_has "$sensor_metadata" 'qrd_stk6b1x_0\.json'; then
    has_sensor_configs=yes
fi

if file_has "$platform_names" 'remoteproc|adsp|slpi|ssc' ||
    file_has "$remoteproc_state" 'remoteproc|running|adsp|slpi|ssc' ||
    file_has "$remoteproc_ls" 'remoteproc' ||
    file_has "$rpmsg_devices" 'rpmsg|glink|adsp|slpi'; then
    has_remoteproc_surface=yes
fi

if file_has "$platform_names" 'qrtr|qmi|fastrpc|glink' ||
    file_has "$ps_sensor" 'qrtr|qmi|fastrpc|glink|sscrpcd|sensorspd' ||
    file_has "$logcat_sensor" 'qsh|suid|qrtr|qmi|ssc|sns' ||
    file_has "$ss_sensor" 'qrtr|qmi|glink|fastrpc|ssgqmig' ||
    file_has "$dev_transport" 'qrtr|qmi|glink|fastrpc|smd|adsp|ssgqmig' ||
    file_has "$qrtr_lookup" '[0-9]' ||
    file_has "$qrtr_lookup_verbose" '[0-9]' ||
    { file_nonempty "$proc_net_qrtr" && ! file_has "$proc_net_qrtr" 'No such file|Permission denied'; }; then
    has_qrtr_or_qmi_surface=yes
fi

if { file_nonempty "$qrtr_lookup" && ! file_has "$qrtr_lookup" 'not found|No such file|Permission denied'; } ||
    { file_nonempty "$qrtr_lookup_verbose" && ! file_has "$qrtr_lookup_verbose" 'not found|No such file|Permission denied'; } ||
    { file_nonempty "$proc_net_qrtr" && ! file_has "$proc_net_qrtr" 'No such file|Permission denied'; }; then
    has_readable_qrtr_inventory=yes
fi

has_stock_qrtr_permission_block=no
if file_has "$ss_sensor" 'Cannot open netlink socket: Permission denied' ||
    file_has "$proc_net_qrtr" 'No such file or directory|Permission denied' ||
    ! file_has_fixed "$proc_net_list" 'qrtr'; then
    has_stock_qrtr_permission_block=yes
fi

if [ "$(count_matching_lines "$iio_devices" '/sys/bus/iio/devices/iio:device')" -gt 0 ]; then
    has_iio_devices=yes
fi

if [ "$(count_matching_lines "$i2c_devices" '/sys/bus/i2c/devices/[0-9]+-[0-9a-f]+')" -gt 0 ] ||
    [ "$(count_matching_lines "$spi_devices" '/sys/bus/spi/devices/spi')" -gt 0 ]; then
    has_direct_bus_entries=yes
fi

timestamp="$(summary_value timestamp_utc)"
product="$(summary_value product)"
model="$(summary_value model)"
kernel="$(summary_value uname)"
failure_count="$(count_lines "$BUNDLE_DIR/capture-failures.txt")"
i2c_device_count="$(count_matching_lines "$i2c_devices" '/sys/bus/i2c/devices/[0-9]+-[0-9a-f]+')"
spi_device_count="$(count_matching_lines "$spi_devices" '/sys/bus/spi/devices/spi')"
iio_device_count="$(count_matching_lines "$iio_devices" '/sys/bus/iio/devices/iio:device')"

cat <<EOF
Qualcomm Sensor-Service Evidence Analysis
bundle=$BUNDLE_DIR
timestamp=${timestamp:-unknown}
product=${product:-unknown}
model=${model:-unknown}
kernel=${kernel:-unknown}
capture_failure_count=$failure_count

Gates
EOF

if [ "$has_android_sensor_api" = yes ]; then
    status_line PASS "android-sensor-api" "Android sensor service evidence is present."
else
    status_line MISS "android-sensor-api" "No Android sensor service evidence; expected for native Linux bundles."
fi

if [ "$has_stock_physical_sensors" = yes ]; then
    status_line PASS "stock-physical-sensors" "icm536xx, och191x, and stk_stk6b1x all appear in dumpsys sensorservice."
else
    status_line MISS "stock-physical-sensors" "The three known Nothing physical sensors were not all found."
fi

if [ "$has_sensor_daemons" = yes ]; then
    status_line PASS "sensor-daemons" "Sensor/SSC daemon process names are present."
else
    status_line MISS "sensor-daemons" "No sscrpcd/sensorspd/qsap_sensors/sensors.qti-style process evidence."
fi

if [ "$has_sensor_configs" = yes ]; then
    status_line PASS "sensor-registry-configs" "Exact qrd_icm536xx/qrd_och191x/qrd_stk6b1x config metadata is present."
else
    status_line MISS "sensor-registry-configs" "Exact physical-sensor registry/config metadata was not found."
fi

if [ "$has_remoteproc_surface" = yes ]; then
    status_line PASS "remoteproc-surface" "Remoteproc/rpmsg/ADSP-style surface is visible."
else
    status_line MISS "remoteproc-surface" "No remoteproc/rpmsg/ADSP-style surface was visible."
fi

if [ "$has_qrtr_or_qmi_surface" = yes ]; then
    status_line PASS "qrtr-qmi-surface" "QRTR/QMI/fastrpc/glink-style surface is visible."
else
    status_line MISS "qrtr-qmi-surface" "No QRTR/QMI transport surface was visible."
fi

if [ "$has_readable_qrtr_inventory" = yes ]; then
    status_line PASS "qrtr-service-inventory" "A QRTR service inventory appears readable."
elif [ "$has_stock_qrtr_permission_block" = yes ]; then
    status_line WARN "qrtr-service-inventory" "No readable QRTR inventory from this shell; stock Android blocks the current path."
else
    status_line WARN "qrtr-service-inventory" "No readable QRTR service inventory; this is expected on locked-down stock Android."
fi

if [ "$has_iio_devices" = yes ]; then
    status_line INFO "iio-devices" "$iio_device_count IIO device path(s) are visible."
else
    status_line MISS "iio-devices" "No IIO devices are visible."
fi

if [ "$has_direct_bus_entries" = yes ]; then
    status_line INFO "direct-bus-entries" "$i2c_device_count I2C client path(s), $spi_device_count SPI device path(s). Names/IDs still required before direct driver work."
else
    status_line MISS "direct-bus-entries" "No direct I2C/SPI client entries are visible."
fi

if [ "$failure_count" -gt 0 ]; then
    status_line WARN "capture-failures" "$failure_count optional capture(s) failed; see capture-failures.txt."
else
    status_line PASS "capture-failures" "No optional capture failures recorded."
fi

cat <<'EOF'

Key Evidence
EOF

echo "Sensor processes:"
first_matches "$ps_sensor" 'sscrpcd|sensorspd|qsap_sensors|sensors\.qti|android\.hardware\.sensors-service|sensor_extension|qrtr|glink|fastrpc' 12 |
    sed 's/^/  /'

echo "Sensor service logs:"
first_matches "$logcat_sensor" 'qsh|suid|sensor|sensors|sns|ssc|registry|icm536|och191|stk6b' 12 |
    sed 's/^/  /'

echo "Transport access checks:"
first_matches "$ss_sensor" 'Permission denied|qrtr|qmi|glink|fastrpc|ssgqmig' 10 |
    sed 's/^/  /'
first_matches "$dev_transport" 'qrtr|qmi|glink|fastrpc|smd|adsp|ssgqmig|qcrild' 10 |
    sed 's/^/  /'

echo "Physical sensor config metadata:"
first_matches "$sensor_metadata" 'qrd_icm536xx_0\.json|qrd_och191x_0\.json|qrd_stk6b1x_0\.json|sns_reg_config|hals\.conf' 12 |
    sed 's/^/  /'

echo "Platform transport names:"
first_matches "$platform_names" 'remoteproc|adsp|slpi|ssc|qrtr|qmi|fastrpc|sensor|sns' 12 |
    sed 's/^/  /'

echo "Physical sensors from dumpsys:"
first_matches "$dumpsys_sensorservice" 'icm536xx|och191x|stk_stk6b1x' 12 |
    sed 's/^/  /'

cat <<'EOF'

Decision
EOF

if [ "$has_sensor_daemons" = yes ] && [ "$has_sensor_configs" = yes ]; then
    echo "- Stock baseline: Qualcomm/SSC sensor ownership is strongly supported."
else
    echo "- Stock baseline: Qualcomm/SSC sensor ownership is not fully proven by this bundle."
fi

if [ "$has_readable_qrtr_inventory" = yes ] && [ "$has_remoteproc_surface" = yes ]; then
    echo "- Native next step: inspect sensor-related QRTR/QMI services and start a clean IIO-facing service prototype if physical sensors enumerate."
elif [ "$has_remoteproc_surface" = yes ] && [ "$has_qrtr_or_qmi_surface" = yes ]; then
    echo "- Native next step: make QRTR service inventory readable; the transport surface exists, but enumeration is still missing."
elif [ "$has_direct_bus_entries" = yes ]; then
    echo "- Native next step: direct I2C/SPI is only a fallback. Collect names, chip IDs, IRQs, supplies, and mount matrices before driver work."
else
    echo "- Native next step: earlier platform bring-up is blocking sensor decisions."
fi

if missing_label "dmesg" || missing_label "remoteproc-state" || missing_label "proc-net-qrtr"; then
    echo "- Caveat: this bundle lacks at least one kernel/transport capture, so native Linux conclusions remain provisional."
fi
