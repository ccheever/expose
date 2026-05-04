#!/bin/bash
# Expose OS - Pixel 10 Pro XL post-probe evidence capture
# @ref LLP 0105#phase-1-boot-chain-and-observability — early Pixel probe work only pays off if each experiment leaves recoverable evidence
# @ref LLP 0116#m3-evidence-and-runner-contract-update — Pixel built-in-initramfs probes need source-kernel and boot-image provenance in one bundle

set -euo pipefail

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
PIXEL_PROBE_SUBDIR="${PIXEL_PROBE_SUBDIR:-pixel-10-pro-xl}"
OUTPUT_ROOT="${PROBE_EVIDENCE_ROOT:-$EXPOSE_BUILD_ROOT/firmware/$PIXEL_PROBE_SUBDIR/probe-evidence}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUTPUT_DIR="$OUTPUT_ROOT/$STAMP"
WAIT_FOR_ADB_SECONDS="${WAIT_FOR_ADB_SECONDS:-120}"
WAIT_FOR_BOOT_COMPLETED_SECONDS="${WAIT_FOR_BOOT_COMPLETED_SECONDS:-60}"
EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-mustang}"
TARGET_PROCESS_NAME="${TARGET_PROCESS_NAME:-busybox}"
TARGET_PROCESS_PREFIX="${TARGET_PROCESS_PREFIX:-busybox}"
TARGET_MARKER_PATH="${TARGET_MARKER_PATH:-}"
DURABLE_STAGE0_MARKER_PATH="${DURABLE_STAGE0_MARKER_PATH:-}"
METADATA_ACONFIG_PATTERNS="${METADATA_ACONFIG_PATTERNS:-}"
PROBE_LABEL="${PROBE_LABEL:-}"
PROBE_BOOT_IMAGE="${PROBE_BOOT_IMAGE:-${BOOT_IMAGE:-}}"
PROBE_BOOT_IMAGE_SHA256="${PROBE_BOOT_IMAGE_SHA256:-}"
FAILURES=()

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
        sha256sum "$1" | awk '{ print $1 }'
        return
    fi
    if command -v shasum >/dev/null 2>&1; then
        shasum -a 256 "$1" | awk '{ print $1 }'
        return
    fi
    return 1
}

capture_process_details() {
    local prefix="$1"
    local pid="$2"

    if [ -z "$pid" ]; then
        return 0
    fi

    printf '%s\n' "$pid" >"$OUTPUT_DIR/${prefix}-pid.txt"
    capture_optional "$OUTPUT_DIR/${prefix}-proc-attr-current.txt" "${prefix}-proc-attr-current" adb shell sh -c "cat /proc/$pid/attr/current | tr -d '\\000'"
    capture_optional "$OUTPUT_DIR/${prefix}-proc-status.txt" "${prefix}-proc-status" adb shell cat "/proc/$pid/status"
    capture_optional "$OUTPUT_DIR/${prefix}-proc-cmdline.txt" "${prefix}-proc-cmdline" adb shell sh -c "cat /proc/$pid/cmdline | tr '\\000' ' '"
    capture_optional "$OUTPUT_DIR/${prefix}-proc-environ.txt" "${prefix}-proc-environ" adb shell sh -c "cat /proc/$pid/environ | tr '\\000' '\n'"
    capture_optional "$OUTPUT_DIR/${prefix}-proc-exe.txt" "${prefix}-proc-exe" adb shell ls -l "/proc/$pid/exe"
    capture_optional "$OUTPUT_DIR/${prefix}-proc-cwd.txt" "${prefix}-proc-cwd" adb shell ls -ld "/proc/$pid/cwd"
    capture_optional "$OUTPUT_DIR/${prefix}-proc-root.txt" "${prefix}-proc-root" adb shell ls -ld "/proc/$pid/root"
    capture_optional "$OUTPUT_DIR/${prefix}-proc-ns.txt" "${prefix}-proc-ns" adb shell ls -l "/proc/$pid/ns"
    capture_optional "$OUTPUT_DIR/${prefix}-proc-fd.txt" "${prefix}-proc-fd" adb shell ls -la "/proc/$pid/fd"
    capture_optional "$OUTPUT_DIR/${prefix}-proc-mountinfo.txt" "${prefix}-proc-mountinfo" adb shell cat "/proc/$pid/mountinfo"
    capture_optional "$OUTPUT_DIR/${prefix}-proc-mounts.txt" "${prefix}-proc-mounts" adb shell cat "/proc/$pid/mounts"
    capture_optional "$OUTPUT_DIR/${prefix}-proc-cgroup.txt" "${prefix}-proc-cgroup" adb shell cat "/proc/$pid/cgroup"
}

capture_target_process_details() {
    local pid=""
    local ppid=""

    if [ -f "$OUTPUT_DIR/ps-all.txt" ]; then
        pid="$(
            awk -v needle="$TARGET_PROCESS_NAME" '
                index($0, needle) {
                    print $2
                    exit
                }
            ' "$OUTPUT_DIR/ps-all.txt" | trim_cr || true
        )"
    fi

    if [ -z "$pid" ]; then
        pid="$(
            adb shell sh -c "
                ps -A -o USER,PID,PPID,NAME,ARGS 2>/dev/null |
                    awk 'index(\$0, \"$TARGET_PROCESS_NAME\") { print \$2; exit }'
            " 2>/dev/null | trim_cr || true
        )"
    fi

    if [ -z "$pid" ]; then
        return 0
    fi

    capture_process_details "$TARGET_PROCESS_PREFIX" "$pid"

    ppid="$(
        adb shell sh -c "
            awk '/^PPid:/ { print \$2; exit }' /proc/$pid/status
        " 2>/dev/null | trim_cr || true
    )"
    if [ -n "$ppid" ] && [ "$ppid" != "0" ]; then
        capture_process_details "${TARGET_PROCESS_PREFIX}-parent" "$ppid"
    fi
}

fastboot_has_device() {
    command -v fastboot >/dev/null 2>&1 && fastboot devices 2>/dev/null | grep -q .
}

assert_adb_product_if_available() {
    local product

    product="$(adb shell getprop ro.product.device 2>/dev/null | trim_cr || true)"
    if [ -n "$product" ] && [ "$product" != "$EXPECTED_ADB_PRODUCT" ]; then
        echo "ERROR: Refusing to use adb device product '$product'; expected '$EXPECTED_ADB_PRODUCT'." >&2
        exit 1
    fi
}

capture_logcat_pattern() {
    local target="$1"
    local label="$2"
    local pattern="$3"

    if command -v rg >/dev/null 2>&1; then
        capture_optional "$target" "$label" bash -lc "adb logcat -b all -d | rg -i '$pattern' || true"
    else
        capture_optional "$target" "$label" bash -lc "adb logcat -b all -d | grep -Ei '$pattern' || true"
    fi
}

filter_log_file() {
    local source="$1"
    local target="$2"
    local label="$3"
    local pattern="$4"

    if [ ! -f "$source" ]; then
        FAILURES+=("$label")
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
    if ! adb shell "cd /metadata/aconfig 2>/dev/null || exit 0; for file in $patterns; do [ -f \"\$file\" ] && printf '%s\n' \"\$file\"; done; true" |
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
            adb shell cat "/metadata/aconfig/$name" </dev/null
    done <"$list_file"

    if find "$metadata_dir" -maxdepth 1 -type f | grep -q .; then
        (
            cd "$OUTPUT_DIR"
            find metadata-aconfig -maxdepth 1 -type f |
                LC_ALL=C sort |
                xargs sha256sum
        ) >"$OUTPUT_DIR/metadata-selected.sha256"
    fi
}

capture_filtered_logcat() {
    local target="$1"
    local pattern
    pattern='EXPOSE-BUILTIN-NATIVE-INIT|EXPOSE-STAGE0|EXPOSE-INITBOOT|expose-init|expose\\.probe|rdinit=/expose-init|init=/expose-init|busybox|avb|verifiedboot|verity|ramoops|pstore|console-ramoops|panic|oops|kernel panic|bootloader|vendor_kernel_boot|vendor_boot|powervr|pvr|drm|dsi|panel|touch|fingerprint|trusty|titan'

    capture_logcat_pattern "$target" "logcat-filtered" "$pattern"
}

capture_builtin_initramfs_logcat() {
    local target="$1"
    local pattern
    pattern='EXPOSE-BUILTIN-NATIVE-INIT|EXPOSE-STAGE0|expose-init|expose\\.probe|rdinit=/expose-init|init=/expose-init|Run /expose-init as init process'

    capture_logcat_pattern "$target" "logcat-builtin-initramfs" "$pattern"
}

wait_for_adb_shell() {
    local deadline=$((SECONDS + WAIT_FOR_ADB_SECONDS))
    local last_state=""

    while [ "$SECONDS" -lt "$deadline" ]; do
        if adb get-state >/dev/null 2>&1 && adb shell true >/dev/null 2>&1; then
            return 0
        fi

        if fastboot_has_device; then
            echo "ERROR: Probe did not return to Android; device is visible in fastboot mode." >&2
            echo "Use ./scripts/capture-pixel-10-pro-xl-bootloader-state.sh with the matching PIXEL_BOOTLOADER_SUBDIR and expected-product overrides to capture the fastboot-visible state." >&2
            exit 1
        fi

        last_state="$(adb devices 2>/dev/null | awk 'NR > 1 && NF >= 2 { print $2; exit }')"
        if [ "$last_state" = "unauthorized" ]; then
            echo "Waiting for adb authorization prompt to be accepted on the phone..." >&2
        fi
        sleep 2
    done

    echo "ERROR: Timed out waiting for adb after probe (${WAIT_FOR_ADB_SECONDS}s)." >&2
    if [ -n "$last_state" ]; then
        echo "Last adb state observed: $last_state" >&2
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
        boot_completed="$(adb shell getprop sys.boot_completed 2>/dev/null | trim_cr || true)"
        if [ "$boot_completed" = "1" ]; then
            return 0
        fi
        sleep 2
    done

    echo "Timed out waiting for sys.boot_completed=1; continuing with degraded postboot capture." >&2
    FAILURES+=("sys-boot-completed")
    return 0
}

require_command adb

echo "Waiting for device to become reachable over adb"
wait_for_adb_shell
assert_adb_product_if_available
wait_for_boot_completed

mkdir -p "$OUTPUT_DIR"
ln -sfn "$STAMP" "$OUTPUT_ROOT/latest"

{
    echo "timestamp_utc=$STAMP"
    echo "pixel_probe_subdir=$PIXEL_PROBE_SUBDIR"
    echo "serial=$(adb get-serialno)"
    echo "adb_state=$(adb get-state 2>/dev/null | trim_cr || true)"
    echo "boot_completed=$(adb shell getprop sys.boot_completed | trim_cr)"
    echo "bootmode=$(adb shell getprop ro.bootmode | trim_cr)"
    echo "build_fingerprint=$(adb shell getprop ro.build.fingerprint | trim_cr)"
    echo "slot_suffix=$(adb shell getprop ro.boot.slot_suffix | trim_cr)"
    echo "verifiedbootstate=$(adb shell getprop ro.boot.verifiedbootstate | trim_cr)"
    echo "flash_locked=$(adb shell getprop ro.boot.flash.locked | trim_cr)"
    echo "proc_version=$(adb shell cat /proc/version 2>/dev/null | trim_cr || true)"
    echo "proc_cmdline=$(adb shell cat /proc/cmdline 2>/dev/null | trim_cr || true)"
    if [ -n "$PROBE_LABEL" ]; then
        echo "probe_label=$PROBE_LABEL"
    fi
    if [ -n "$PROBE_BOOT_IMAGE" ]; then
        echo "probe_boot_image=$PROBE_BOOT_IMAGE"
    fi
    if [ -n "$PROBE_BOOT_IMAGE_SHA256" ]; then
        echo "probe_boot_image_sha256=$PROBE_BOOT_IMAGE_SHA256"
    elif [ -n "$PROBE_BOOT_IMAGE" ] && [ -f "$PROBE_BOOT_IMAGE" ]; then
        if computed_probe_sha256="$(sha256_file "$PROBE_BOOT_IMAGE" 2>/dev/null)"; then
            echo "probe_boot_image_sha256=$computed_probe_sha256"
        fi
    fi
    if [ -n "$TARGET_MARKER_PATH" ]; then
        echo "target_marker_path=$TARGET_MARKER_PATH"
    fi
    if [ -n "$DURABLE_STAGE0_MARKER_PATH" ]; then
        echo "durable_stage0_marker_path=$DURABLE_STAGE0_MARKER_PATH"
    fi
    if [ -n "$METADATA_ACONFIG_PATTERNS" ]; then
        echo "metadata_aconfig_patterns=$METADATA_ACONFIG_PATTERNS"
    fi
} >"$OUTPUT_DIR/summary.txt"

capture_required "$OUTPUT_DIR/getprop.txt" "getprop" adb shell getprop
capture_optional "$OUTPUT_DIR/proc-uptime.txt" "proc-uptime" adb shell cat /proc/uptime
capture_optional "$OUTPUT_DIR/proc-cmdline.txt" "proc-cmdline" adb shell cat /proc/cmdline
capture_optional "$OUTPUT_DIR/proc-version.txt" "proc-version" adb shell cat /proc/version
capture_optional "$OUTPUT_DIR/system-etc-init-snapuserd.rc.txt" "system-etc-init-snapuserd.rc" adb shell cat /system/etc/init/snapuserd.rc
capture_optional "$OUTPUT_DIR/second-stage-resources-ls.txt" "second-stage-resources-ls" adb shell ls -la /second_stage_resources
capture_optional "$OUTPUT_DIR/debug-ramdisk-ls.txt" "debug-ramdisk-ls" adb shell ls -la /debug_ramdisk
capture_optional "$OUTPUT_DIR/second-stage-resources-tree.txt" "second-stage-resources-tree" adb shell ls -laR /second_stage_resources
capture_optional "$OUTPUT_DIR/debug-ramdisk-tree.txt" "debug-ramdisk-tree" adb shell ls -laR /debug_ramdisk
capture_optional "$OUTPUT_DIR/tmp-ls.txt" "tmp-ls" adb shell ls -la /tmp
capture_optional "$OUTPUT_DIR/tmp-expose-marker-ls.txt" "tmp-expose-marker-ls" adb shell ls -l /tmp/expose-initboot-busybox-marker.txt
capture_optional "$OUTPUT_DIR/tmp-expose-marker.txt" "tmp-expose-marker" adb shell cat /tmp/expose-initboot-busybox-marker.txt
if [ -n "$TARGET_MARKER_PATH" ]; then
    capture_optional "$OUTPUT_DIR/target-marker-ls.txt" "target-marker-ls" adb shell ls -l "$TARGET_MARKER_PATH"
    capture_optional "$OUTPUT_DIR/target-marker.txt" "target-marker" adb shell cat "$TARGET_MARKER_PATH"
fi
if [ -n "$DURABLE_STAGE0_MARKER_PATH" ]; then
    capture_optional "$OUTPUT_DIR/durable-stage0-marker-ls.txt" "durable-stage0-marker-ls" adb shell ls -l "$DURABLE_STAGE0_MARKER_PATH"
    capture_optional "$OUTPUT_DIR/durable-stage0-marker.txt" "durable-stage0-marker" adb shell cat "$DURABLE_STAGE0_MARKER_PATH"
fi
capture_metadata_aconfig_patterns "$METADATA_ACONFIG_PATTERNS"
capture_optional "$OUTPUT_DIR/ps-all.txt" "ps-all" adb shell sh -c 'ps -A -o USER,PID,PPID,NAME,ARGS 2>/dev/null || ps -A 2>/dev/null || ps 2>/dev/null'
capture_optional "$OUTPUT_DIR/ps-selinux.txt" "ps-selinux" adb shell sh -c 'ps -A -Z -o LABEL,USER,PID,PPID,NAME,ARGS 2>/dev/null || ps -A -Z 2>/dev/null || ps -AZ 2>/dev/null'
capture_required "$OUTPUT_DIR/logcat-all.txt" "logcat-all" adb logcat -b all -d
capture_optional "$OUTPUT_DIR/logcat-last-all.txt" "logcat-last-all" adb logcat -L -b all -d
capture_optional "$OUTPUT_DIR/logcat-kernel.txt" "logcat-kernel" adb logcat -b kernel -d
capture_optional "$OUTPUT_DIR/logcat-last-kernel.txt" "logcat-last-kernel" adb logcat -L -b kernel -d
capture_optional "$OUTPUT_DIR/dmesg.txt" "dmesg" adb shell dmesg
capture_filtered_logcat "$OUTPUT_DIR/logcat-filtered.txt"
capture_builtin_initramfs_logcat "$OUTPUT_DIR/logcat-builtin-initramfs.txt"
filter_log_file "$OUTPUT_DIR/logcat-all.txt" "$OUTPUT_DIR/logcat-ufs-storage.txt" "logcat-ufs-storage" 'EXPOSE-STAGE0.*ufs|stage0_ufs|3c400000\.ufs|ufshc|ufshcd|ufs[-_:. ]|deferred probe|probe defer|missing.*resource|resource.*missing'
filter_log_file "$OUTPUT_DIR/logcat-kernel.txt" "$OUTPUT_DIR/logcat-kernel-ufs-storage.txt" "logcat-kernel-ufs-storage" 'EXPOSE-STAGE0.*ufs|stage0_ufs|3c400000\.ufs|ufshc|ufshcd|ufs[-_:. ]|deferred probe|probe defer|missing.*resource|resource.*missing'
filter_log_file "$OUTPUT_DIR/dmesg.txt" "$OUTPUT_DIR/dmesg-ufs-storage.txt" "dmesg-ufs-storage" 'EXPOSE-STAGE0.*ufs|stage0_ufs|3c400000\.ufs|ufshc|ufshcd|ufs[-_:. ]|deferred probe|probe defer|missing.*resource|resource.*missing'
filter_log_file "$OUTPUT_DIR/logcat-last-all.txt" "$OUTPUT_DIR/logcat-last-filtered.txt" "logcat-last-filtered" 'EXPOSE-BUILTIN-NATIVE-INIT|EXPOSE-STAGE0|EXPOSE-INITBOOT|expose-init|expose\.probe|rdinit=/expose-init|init=/expose-init|ramoops|pstore|panic|bootloader|vendor_kernel_boot|vendor_boot'
filter_log_file "$OUTPUT_DIR/logcat-last-all.txt" "$OUTPUT_DIR/logcat-last-builtin-initramfs.txt" "logcat-last-builtin-initramfs" 'EXPOSE-BUILTIN-NATIVE-INIT|EXPOSE-STAGE0|expose-init|expose\.probe|rdinit=/expose-init|init=/expose-init|Run /expose-init as init process'
capture_optional "$OUTPUT_DIR/pstore-ls.txt" "pstore-ls" adb shell ls -R /sys/fs/pstore
capture_optional "$OUTPUT_DIR/proc-last-kmsg.txt" "proc-last-kmsg" adb shell cat /proc/last_kmsg
capture_target_process_details

mkdir -p "$OUTPUT_DIR/pstore"
adb pull /sys/fs/pstore "$OUTPUT_DIR/pstore" >"$OUTPUT_DIR/pstore-pull.txt" 2>&1 || true

if [ "${#FAILURES[@]}" -gt 0 ]; then
    printf '%s\n' "${FAILURES[@]}" >"$OUTPUT_DIR/capture-failures.txt"
fi

echo "Saved probe-evidence bundle to: $OUTPUT_DIR"
