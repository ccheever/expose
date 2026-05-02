#!/bin/bash
# Expose OS - Nothing Phone (4a) Pro post-probe evidence capture
# @ref LLP 0110#b-observability-first-probe-design - Nothing probes should optimize for evidence rather than heroics
# @ref LLP 0112#required-postboot-captures - the postboot evidence bundle must make degraded captures explicit

set -euo pipefail

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/probe-evidence"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUTPUT_DIR_ARG="${OUTPUT_DIR:-}"
PROBE_LABEL="${PROBE_LABEL:-}"
WAIT_FOR_ADB_SECONDS="${WAIT_FOR_ADB_SECONDS:-120}"
WAIT_FOR_BOOT_COMPLETED_SECONDS="${WAIT_FOR_BOOT_COMPLETED_SECONDS:-60}"
EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-FroggerPro}"
TARGET_MARKER_PATH="${TARGET_MARKER_PATH:-}"
RAMDISK_MARKER_PATH="${RAMDISK_MARKER_PATH:-}"
METADATA_ACONFIG_PATTERNS="${METADATA_ACONFIG_PATTERNS:-}"
ADB_SERIAL="${ANDROID_SERIAL:-}"
FASTBOOT_SERIAL="${FASTBOOT_SERIAL:-$ADB_SERIAL}"
FAILURES=()

usage() {
    cat >&2 <<EOF
Usage: $0 [--label LABEL] [--output-dir DIR]

Captures post-probe Android evidence from the Nothing Phone target.

Optional environment:
  TARGET_MARKER_PATH           Single Android-visible marker file to capture.
  RAMDISK_MARKER_PATH          Single ramdisk marker file to capture.
  METADATA_ACONFIG_PATTERNS    Space-separated filename globs under
                               /metadata/aconfig to capture, e.g.
                               'expose-clear-d4-ssusb-*.txt'.
EOF
}

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

capture_required() {
    local target="$1"
    local label="$2"
    shift
    shift
    if "$@" >"$target" 2>&1; then
        return 0
    fi
    echo "ERROR: Required capture failed: $label" >&2
    echo "See: $target" >&2
    exit 1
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

sha256_file() {
    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum "$1"
    else
        shasum -a 256 "$1"
    fi
}

adb_cmd() {
    if [ -n "$ADB_SERIAL" ]; then
        adb -s "$ADB_SERIAL" "$@"
    else
        adb "$@"
    fi
}

fastboot_has_target() {
    if ! command -v fastboot >/dev/null 2>&1; then
        return 1
    fi

    if [ -n "$FASTBOOT_SERIAL" ]; then
        fastboot devices 2>/dev/null | awk '{ print $1 }' | grep -Fx -q "$FASTBOOT_SERIAL"
        return
    fi

    fastboot devices 2>/dev/null | grep -q .
}

adb_device_count() {
    adb devices 2>/dev/null | awk 'NR > 1 && NF >= 2 { count += 1 } END { print count + 0 }'
}

resolve_adb_state() {
    if [ -n "$ADB_SERIAL" ]; then
        adb devices 2>/dev/null | awk -v serial="$ADB_SERIAL" '$1 == serial { print $2; exit }'
    else
        adb devices 2>/dev/null | awk 'NR > 1 && NF >= 2 { print $2; exit }'
    fi
}

assert_adb_product_if_available() {
    local product

    product="$(adb_cmd shell getprop ro.product.device 2>/dev/null | trim_cr || true)"
    if [ -n "$product" ] && [ "$product" != "$EXPECTED_ADB_PRODUCT" ]; then
        echo "ERROR: Refusing to use adb device product '$product'; expected '$EXPECTED_ADB_PRODUCT'." >&2
        exit 1
    fi
}

capture_filtered_logcat() {
    local target="$1"
    local pattern
    pattern='EXPOSE|fts|focal|goodix|touch|panel|dsi|display|mdss|drm|adreno|a7|wlan|wifi|bluetooth|qca|qrtr|qmi|modem|pstore|ramoops|panic|bootloader|vendor_boot|init_boot|bootargs|cmdline|rdinit='

    if command -v rg >/dev/null 2>&1; then
        capture_optional "$target" "logcat-filtered" bash -lc "adb logcat -b all -d | rg -i '$pattern' || true"
    else
        capture_optional "$target" "logcat-filtered" bash -lc "adb logcat -b all -d | grep -Ei '$pattern' || true"
    fi
}

filter_log_file() {
    local source="$1"
    local target="$2"
    local pattern
    pattern='EXPOSE|pstore|ramoops|panic|bootloader|vendor_boot|init_boot|bootargs|cmdline|rdinit='

    if [ ! -f "$source" ]; then
        FAILURES+=("$(basename "$target")")
        return 0
    fi

    if command -v rg >/dev/null 2>&1; then
        rg -i "$pattern" "$source" >"$target" || true
    else
        grep -Ei "$pattern" "$source" >"$target" || true
    fi
}

capture_metadata_aconfig_patterns() {
    local patterns="$1"
    local list_file="$OUTPUT_DIR/metadata-aconfig-files.txt"
    local metadata_dir="$OUTPUT_DIR/metadata-aconfig"
    local name

    if [ -z "$patterns" ]; then
        return 0
    fi

    mkdir -p "$metadata_dir"
    # Keep the globs literal until they reach the Android shell. Expanding a
    # glob through an intermediate variable does not reliably re-glob on-device.
    if ! adb_cmd shell "cd /metadata/aconfig 2>/dev/null || exit 0; for file in $patterns; do [ -f \"\$file\" ] && printf '%s\n' \"\$file\"; done; true" |
            trim_cr | LC_ALL=C sort -u >"$list_file"; then
        FAILURES+=("metadata-aconfig-list")
        return 0
    fi

    while IFS= read -r name; do
        case "$name" in
            ""|*/*)
                continue
                ;;
        esac
        capture_optional "$metadata_dir/$name" "metadata-aconfig-$name" \
            adb_cmd shell cat "/metadata/aconfig/$name" </dev/null
    done <"$list_file"

    if find "$metadata_dir" -maxdepth 1 -type f | grep -q .; then
        (
            cd "$OUTPUT_DIR"
            find metadata-aconfig -maxdepth 1 -type f |
                LC_ALL=C sort |
                while IFS= read -r file; do
                    sha256_file "$file"
                done
        ) >"$OUTPUT_DIR/metadata-selected.sha256"
    fi
}

wait_for_adb_shell() {
    local deadline=$((SECONDS + WAIT_FOR_ADB_SECONDS))
    local last_state=""
    local saw_fastboot=0
    local noted_fastboot=0

    while [ "$SECONDS" -lt "$deadline" ]; do
        if adb_cmd get-state >/dev/null 2>&1 && adb_cmd shell true >/dev/null 2>&1; then
            return 0
        fi

        if fastboot_has_target; then
            saw_fastboot=1
            last_state="fastboot"
            if [ "$noted_fastboot" -eq 0 ]; then
                echo "Fastboot observed during handoff; continuing to wait for adb..." >&2
                noted_fastboot=1
            fi
            sleep 2
            continue
        fi

        last_state="$(resolve_adb_state)"
        if [ "$last_state" = "unauthorized" ]; then
            echo "Waiting for adb authorization prompt to be accepted on the phone..." >&2
        fi
        sleep 2
    done

    echo "ERROR: Timed out waiting for adb after probe (${WAIT_FOR_ADB_SECONDS}s)." >&2
    if [ "$last_state" = "fastboot" ]; then
        echo "Last state observed: fastboot remained visible instead of returning to adb." >&2
    elif [ -n "$last_state" ]; then
        echo "Last adb state observed: $last_state" >&2
    elif [ "$saw_fastboot" -eq 1 ]; then
        echo "Fastboot was observed during handoff, but adb never stabilized afterward." >&2
    fi
    exit 1
}

wait_for_boot_completed() {
    local timeout="${WAIT_FOR_BOOT_COMPLETED_SECONDS:-0}"
    local deadline
    local boot_completed=""

    if [ "$timeout" -le 0 ]; then
        return 0
    fi

    deadline=$((SECONDS + timeout))
    while [ "$SECONDS" -lt "$deadline" ]; do
        boot_completed="$(adb_cmd shell getprop sys.boot_completed 2>/dev/null | trim_cr || true)"
        if [ "$boot_completed" = "1" ]; then
            return 0
        fi
        sleep 2
    done

    echo "Timed out waiting for sys.boot_completed=1; continuing with degraded postboot capture." >&2
    FAILURES+=("sys-boot-completed")
    return 0
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --label)
            shift
            [ "$#" -gt 0 ] || { usage; exit 1; }
            PROBE_LABEL="$1"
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

if [ -n "$OUTPUT_DIR_ARG" ]; then
    OUTPUT_DIR="$OUTPUT_DIR_ARG"
elif [ -n "$PROBE_LABEL" ]; then
    OUTPUT_DIR="$OUTPUT_ROOT/${STAMP}-${PROBE_LABEL}"
else
    OUTPUT_DIR="$OUTPUT_ROOT/$STAMP"
fi

require_command adb

if [ -z "$ADB_SERIAL" ] && [ "$(adb_device_count)" -gt 1 ]; then
    echo "ERROR: Multiple adb devices are connected. Set ANDROID_SERIAL to the target device." >&2
    exit 1
fi

echo "Waiting for device to become reachable over adb"
wait_for_adb_shell
assert_adb_product_if_available
wait_for_boot_completed

mkdir -p "$OUTPUT_DIR"
case "$OUTPUT_DIR" in
    "$OUTPUT_ROOT"/*)
        ln -sfn "$(basename "$OUTPUT_DIR")" "$OUTPUT_ROOT/latest"
        ;;
esac

{
    echo "timestamp_utc=$STAMP"
    echo "probe_label=$PROBE_LABEL"
    echo "serial=$(adb_cmd get-serialno)"
    echo "adb_state=$(adb_cmd get-state 2>/dev/null | trim_cr || true)"
    echo "bootmode=$(adb_cmd shell getprop ro.bootmode | trim_cr)"
    echo "build_fingerprint=$(adb_cmd shell getprop ro.build.fingerprint | trim_cr)"
    echo "slot_suffix=$(adb_cmd shell getprop ro.boot.slot_suffix | trim_cr)"
    echo "verifiedbootstate=$(adb_cmd shell getprop ro.boot.verifiedbootstate | trim_cr)"
    echo "flash_locked=$(adb_cmd shell getprop ro.boot.flash.locked | trim_cr)"
    echo "bootloader=$(adb_cmd shell getprop ro.boot.bootloader | trim_cr)"
    echo "sys_boot_completed=$(adb_cmd shell getprop sys.boot_completed | trim_cr)"
    if [ -n "$TARGET_MARKER_PATH" ]; then
        echo "target_marker_path=$TARGET_MARKER_PATH"
    fi
    if [ -n "$RAMDISK_MARKER_PATH" ]; then
        echo "ramdisk_marker_path=$RAMDISK_MARKER_PATH"
    fi
    if [ -n "$METADATA_ACONFIG_PATTERNS" ]; then
        echo "metadata_aconfig_patterns=$METADATA_ACONFIG_PATTERNS"
    fi
} >"$OUTPUT_DIR/summary.txt"

capture_required "$OUTPUT_DIR/getprop.txt" "getprop" adb_cmd shell getprop
capture_optional "$OUTPUT_DIR/proc-cmdline.txt" "proc-cmdline" adb_cmd shell cat /proc/cmdline
capture_optional "$OUTPUT_DIR/proc-version.txt" "proc-version" adb_cmd shell cat /proc/version
if [ -n "$TARGET_MARKER_PATH" ]; then
    capture_optional "$OUTPUT_DIR/target-marker-ls.txt" "target-marker-ls" adb_cmd shell ls -l "$TARGET_MARKER_PATH"
    capture_optional "$OUTPUT_DIR/target-marker.txt" "target-marker" adb_cmd shell cat "$TARGET_MARKER_PATH"
fi
if [ -n "$RAMDISK_MARKER_PATH" ]; then
    capture_optional "$OUTPUT_DIR/ramdisk-marker-ls.txt" "ramdisk-marker-ls" adb_cmd shell ls -l "$RAMDISK_MARKER_PATH"
    capture_optional "$OUTPUT_DIR/ramdisk-marker.txt" "ramdisk-marker" adb_cmd shell cat "$RAMDISK_MARKER_PATH"
fi
capture_metadata_aconfig_patterns "$METADATA_ACONFIG_PATTERNS"
capture_required "$OUTPUT_DIR/logcat-all.txt" "logcat-all" adb_cmd logcat -b all -d
capture_optional "$OUTPUT_DIR/logcat-last-all.txt" "logcat-last-all" adb_cmd logcat -L -b all -d
capture_optional "$OUTPUT_DIR/dmesg.txt" "dmesg" adb_cmd shell dmesg
capture_filtered_logcat "$OUTPUT_DIR/logcat-filtered.txt"
filter_log_file "$OUTPUT_DIR/logcat-last-all.txt" "$OUTPUT_DIR/logcat-last-filtered.txt"
capture_optional "$OUTPUT_DIR/pstore-ls.txt" "pstore-ls" adb_cmd shell ls -R /sys/fs/pstore
capture_optional "$OUTPUT_DIR/proc-last-kmsg.txt" "proc-last-kmsg" adb_cmd shell cat /proc/last_kmsg

mkdir -p "$OUTPUT_DIR/pstore"
adb_cmd pull /sys/fs/pstore "$OUTPUT_DIR/pstore" >"$OUTPUT_DIR/pstore-pull.txt" 2>&1 || true

if [ "${#FAILURES[@]}" -gt 0 ]; then
    printf '%s\n' "${FAILURES[@]}" >"$OUTPUT_DIR/capture-failures.txt"
fi

echo "Saved probe-evidence bundle to: $OUTPUT_DIR"
