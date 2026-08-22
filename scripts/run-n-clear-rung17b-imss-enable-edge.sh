#!/bin/bash
# Matched, no-dial N-CLEAR IMSS registration-enable edge experiment.
#
# ACM bytes cross only a private FIFO into the strict reducer. They are never
# written to a file, journal, shell variable, or diagnostic receipt.
# @ref LLP 0157#imss-registration-enable-edge — one-shot matched action edge

set -euo pipefail
export LC_ALL=C
umask 077
ulimit -c 0

SERIAL="00339362A001843"
USB_PORT="3-1"
PRODUCT="FroggerPro"
MODEL="A069P"
BUILD="2601281407"
SLOT_SUFFIX="_a"
FINGERPRINT="Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys"
STAGE0_USB_VENDOR="1d6b"
STAGE0_USB_PRODUCT_ID="0104"
STAGE0_USB_BCD_DEVICE="0001"
STAGE0_USB_MANUFACTURER="Expose OS"
STAGE0_USB_PRODUCT="Expose Stage0 Console"
STAGE0_USB_SERIAL="expose-stage0-clear"
STOCK_KERNEL_SHA256="${EXPECTED_STOCK_KERNEL_SHA256:-145da45aeccd8cddb2d5b5f2cd15b24bddddcf3d98e66a810ac6e822c55579ab}"
LOCK_PATH="/home/ccheever/n-clear-phone.lock"
CAPTURE_SECONDS="${CAPTURE_SECONDS:-300}"
RESTORE_SECONDS=600
PYTHON_LAUNCH=(
    /usr/bin/env -i LC_ALL=C PATH=/usr/bin:/bin PYTHONDONTWRITEBYTECODE=1
    /usr/bin/python3 -I -S -B
)

MODE="${1:-}"
ARM="${2:-}"
case "$MODE" in
    --verify-artifacts-only|--execute-attended) ;;
    *) echo "ERROR: mode" >&2; exit 2 ;;
esac
case "$ARM" in
    reserve|send) ;;
    *) echo "ERROR: arm" >&2; exit 2 ;;
esac

RUN_ROOT="${RUN_ROOT:-/home/ccheever/n-clear-rung17b-imss-enable-edge-$ARM}"
BOOT_IMAGE="$RUN_ROOT/boot.img"
BUILD_IDENTITY="$RUN_ROOT/rung17-build-identity.txt"
REDUCER="$RUN_ROOT/reduce_nclear_imss_enable.py"
RUNNER="$RUN_ROOT/run-n-clear-rung17b-imss-enable-edge.sh"
PAIR_MANIFEST="$RUN_ROOT/pair-common.txt"
ATTEMPT_LATCH="$RUN_ROOT/ATTEMPTED"
EXPECTED_IMAGE_SHA256="${EXPECTED_IMAGE_SHA256:?set reviewed image hash}"
EXPECTED_BUILD_IDENTITY_SHA256="${EXPECTED_BUILD_IDENTITY_SHA256:?set reviewed identity hash}"
EXPECTED_REDUCER_SHA256="${EXPECTED_REDUCER_SHA256:?set reviewed reducer hash}"
EXPECTED_RUNNER_SHA256="${EXPECTED_RUNNER_SHA256:?set reviewed runner hash}"
EXPECTED_PAIR_MANIFEST_SHA256="${EXPECTED_PAIR_MANIFEST_SHA256:?set reviewed pair-manifest hash}"
RESERVE_RESULT="${RESERVE_RESULT:-}"
EXPECTED_RESERVE_RESULT_SHA256="${EXPECTED_RESERVE_RESULT_SHA256:-}"

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
EVIDENCE_ROOT=""
FIFO_PATH=""
BOOT_SNAPSHOT=""
REDUCER_SNAPSHOT=""
REDUCER_STATUS_PATH=""
RESULT_TEMP=""
COMMIT_TEMP=""
LATEST_TEMP=""
ACM_PID=""
REDUCER_PID=""
TEMP_BOOT=0
TEMP_BOOT_WAS_ARMED=0
SUCCESS=0
FAILURE_PHASE="preflight"
STOCK_STATE="not-checked"
ATTEMPT_CONSUMED="no"
ATTEMPT_SHA256="absent"
ATTEMPT_CREATED_SHA256=""
LAUNCH_SHA256=""
ATTEMPT_POLICY="one-physical-attempt-per-arm-no-retry-v1"
CONTROL_ENDPOINT="not-applicable"
TREATMENT_ENDPOINT="not-applicable"
COMPARISON="not-applicable"
EFFECT_CLASS="not-applicable"
REDUCER_FAILURE_CODE="absent"

die() { FAILURE_PHASE="$1"; echo "ERROR: $1" >&2; exit 1; }
is_sha256() { [[ "$1" =~ ^[0-9a-f]{64}$ ]]; }
sha256_file() { sha256sum -- "$1" | awk 'NR == 1 { print $1 }'; }
adb_host() { timeout 15 adb "$@"; }
fastboot_host() { timeout 15 fastboot "$@"; }

identity_value() {
    local key="$1" path="$2"
    awk -F= -v key="$key" '
        $1 == key { count++; value = substr($0, length(key) + 2) }
        END { if (count != 1) exit 1; print value }
    ' "$path"
}

artifact_is_private_regular() {
    local path="$1" mode owner links
    [ -f "$path" ] && [ ! -L "$path" ] || return 1
    IFS=: read -r mode owner links < <(stat -Lc '%a:%u:%h' "$path")
    [ "$owner" = "$(id -u)" ] && [ "$links" = 1 ] || return 1
    case "$mode" in 400|444|600|644|700|755) ;; *) return 1 ;; esac
}

usb_attribute_matches() {
    [ -f "$1" ] && cmp -s -- "$1" <(printf '%s\n' "$2")
}

usb_sysfs_matches() {
    usb_attribute_matches "/sys/bus/usb/devices/$USB_PORT/serial" "$SERIAL"
}

stage0_usb_matches() {
    local root="/sys/bus/usb/devices/$USB_PORT"
    usb_attribute_matches "$root/idVendor" "$STAGE0_USB_VENDOR" &&
        usb_attribute_matches "$root/idProduct" "$STAGE0_USB_PRODUCT_ID" &&
        usb_attribute_matches "$root/bcdDevice" "$STAGE0_USB_BCD_DEVICE" &&
        usb_attribute_matches "$root/manufacturer" "$STAGE0_USB_MANUFACTURER" &&
        usb_attribute_matches "$root/product" "$STAGE0_USB_PRODUCT" &&
        usb_attribute_matches "$root/serial" "$STAGE0_USB_SERIAL"
}

adb_usb_matches() {
    local listing
    listing="$(adb_host devices -l 2>/dev/null || true)"
    printf '%s\n' "$listing" | awk -v serial="$SERIAL" -v usb="usb:$USB_PORT" '
        $1 == serial {
            count++; state = $2
            for (i = 3; i <= NF; i++) if ($i == usb) port = 1
        }
        END { exit !(count == 1 && state == "device" && port == 1) }
    ' && usb_sysfs_matches
}

fastboot_listing_matches() {
    awk -v serial="$SERIAL" -v usb="usb:$USB_PORT" '
        pending {
            if (NF == 1 && $1 == usb) matches++; else bad = 1
            pending = 0; next
        }
        $1 == serial {
            rows++
            if (NF == 3 && $2 == "fastboot" && $3 == usb) matches++
            else if (NF == 2 && $2 == "fastboot") pending = 1
            else bad = 1
        }
        END { if (pending) bad = 1; exit !(rows == 1 && matches == 1 && !bad) }
    '
}

fastboot_usb_matches() {
    local listing
    listing="$(fastboot_host devices -l 2>/dev/null || true)"
    printf '%s\n' "$listing" | fastboot_listing_matches && usb_sysfs_matches
}

adb_value() {
    local value
    value="$(adb_host -s "$SERIAL" shell "$@" 2>/dev/null | tr -d '\r')" ||
        return 1
    [[ "$value" != *$'\n'* ]] || return 1
    printf '%s\n' "$value"
}

adb_kernel_sha256() {
    local kernel
    adb_usb_matches || return 1
    kernel="$(adb_value cat /proc/version || true)"
    [ -n "$kernel" ] || return 1
    printf '%s' "$kernel" | sha256sum | awk 'NR == 1 { print $1 }'
}

stock_identity_matches() {
    adb_usb_matches || return 1
    [ "$(adb_value getprop ro.product.device || true)" = "$PRODUCT" ] || return 1
    [ "$(adb_value getprop ro.product.model || true)" = "$MODEL" ] || return 1
    [ "$(adb_value getprop ro.build.version.incremental || true)" = "$BUILD" ] || return 1
    [ "$(adb_value getprop ro.boot.slot_suffix || true)" = "$SLOT_SUFFIX" ] || return 1
    [ "$(adb_value getprop ro.build.fingerprint || true)" = "$FINGERPRINT" ] || return 1
    [ "$(adb_value getprop sys.boot_completed || true)" = 1 ] || return 1
    [ "$(adb_kernel_sha256 || true)" = "$STOCK_KERNEL_SHA256" ]
}

returned_transport_matches() { fastboot_usb_matches || stock_identity_matches; }

fastboot_value() {
    local key="$1" output values count
    output="$(fastboot_host -s "$SERIAL" getvar "$key" 2>&1)" || return 1
    values="$(printf '%s\n' "$output" |
        sed -n -E "s/^(\\(bootloader\\)[[:space:]]*)?${key}:[[:space:]]*//p")"
    count="$(printf '%s\n' "$values" | awk 'NF { n++ } END { print n+0 }')"
    [ "$count" = 1 ] || return 1
    printf '%s\n' "$values"
}

restore_stock() {
    local deadline next_action=0 kernel_sha
    [ "$TEMP_BOOT" -eq 1 ] || return 0
    deadline=$((SECONDS + RESTORE_SECONDS))
    while [ "$SECONDS" -lt "$deadline" ]; do
        if stock_identity_matches; then
            TEMP_BOOT=0
            STOCK_STATE="restored-and-proved"
            return 0
        fi
        if [ "$SECONDS" -ge "$next_action" ]; then
            if fastboot_usb_matches; then
                fastboot_host -s "$SERIAL" reboot >/dev/null 2>&1 || true
                next_action=$((SECONDS + 20))
            elif adb_usb_matches; then
                kernel_sha="$(adb_kernel_sha256 || true)"
                if [ -n "$kernel_sha" ] && [ "$kernel_sha" != "$STOCK_KERNEL_SHA256" ]; then
                    adb_host -s "$SERIAL" reboot >/dev/null 2>&1 || true
                    next_action=$((SECONDS + 20))
                fi
            fi
        fi
        sleep 1
    done
    STOCK_STATE="unproved"
    return 1
}

terminate_pid() {
    local pid="$1" target="$1"
    [ -n "$pid" ] || return 0
    [ "${2:-}" != group ] || target="-$pid"
    kill -TERM -- "$target" 2>/dev/null || true
    if ! timeout 5 tail --pid="$pid" -f /dev/null >/dev/null 2>&1; then
        kill -KILL -- "$target" 2>/dev/null || true
    fi
    wait "$pid" 2>/dev/null || true
}

fsync_paths() {
    "${PYTHON_LAUNCH[@]}" - "$@" <<'PY'
import os
import sys
for path in sys.argv[1:]:
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0)
    if not os.path.isdir(path):
        flags |= getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
PY
}

refresh_attempt_binding() {
    local candidate
    if [ -f "$ATTEMPT_LATCH" ] && [ ! -L "$ATTEMPT_LATCH" ]; then
        candidate="$(sha256_file "$ATTEMPT_LATCH" 2>/dev/null || true)"
        if is_sha256 "$candidate"; then
            ATTEMPT_CONSUMED="yes"
            ATTEMPT_SHA256="$candidate"
            return
        fi
    fi
    ATTEMPT_CONSUMED="no"
    ATTEMPT_SHA256="absent"
}

create_attempt_latch() {
    local launch_sha="$1" emitted_sha
    emitted_sha="$("${PYTHON_LAUNCH[@]}" - "$ATTEMPT_LATCH" "$ARM" \
        "$EXPECTED_PAIR_MANIFEST_SHA256" "$launch_sha" \
        "$ATTEMPT_POLICY" <<'PY'
import hashlib
import os
import sys

path, arm, pair_manifest_sha, launch_sha, policy = sys.argv[1:]
data = (f"schema=nclear-imss-enable-edge-attempt-v1\n"
        f"arm={arm}\n"
        f"pair_manifest_sha256={pair_manifest_sha}\n"
        f"launch_sha256={launch_sha}\n"
        f"attempt_policy={policy}\n").encode("ascii")
flags = (os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW |
         getattr(os, "O_CLOEXEC", 0))
fd = os.open(path, flags, 0o600)
try:
    offset = 0
    while offset < len(data):
        written = os.write(fd, data[offset:])
        if written <= 0:
            raise OSError("short attempt-latch write")
        offset += written
    os.fchmod(fd, 0o600)
    os.fsync(fd)
finally:
    os.close(fd)
directory = os.open(os.path.dirname(path), os.O_RDONLY |
    getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_CLOEXEC", 0))
try:
    os.fsync(directory)
finally:
    os.close(directory)
print(hashlib.sha256(data).hexdigest())
PY
)" || return 1
    is_sha256 "$emitted_sha" || return 1
    refresh_attempt_binding
    [ "$ATTEMPT_CONSUMED" = yes ] && [ "$ATTEMPT_SHA256" = "$emitted_sha" ]
}

cleanup() {
    local status=$?
    trap - EXIT
    trap '' INT TERM HUP
    set +e
    if [ -n "$ACM_PID" ]; then terminate_pid "$ACM_PID"; ACM_PID=""; fi
    if [ -n "$REDUCER_PID" ]; then terminate_pid "$REDUCER_PID"; REDUCER_PID=""; fi
    [ -z "$FIFO_PATH" ] || rm -f -- "$FIFO_PATH"
    [ -z "$REDUCER_STATUS_PATH" ] || rm -f -- "$REDUCER_STATUS_PATH"
    [ -z "$BOOT_SNAPSHOT" ] || rm -f -- "$BOOT_SNAPSHOT"
    [ -z "$REDUCER_SNAPSHOT" ] || rm -f -- "$REDUCER_SNAPSHOT"
    [ -z "$RESULT_TEMP" ] || rm -f -- "$RESULT_TEMP"
    [ -z "$COMMIT_TEMP" ] || rm -f -- "$COMMIT_TEMP"
    [ -z "$LATEST_TEMP" ] || rm -f -- "$LATEST_TEMP"
    if [ "$SUCCESS" -ne 1 ] && [ "$TEMP_BOOT_WAS_ARMED" -eq 1 ]; then
        TEMP_BOOT=1
        restore_stock || true
    elif [ "$TEMP_BOOT" -eq 1 ]; then
        restore_stock || true
    fi
    if [ "$SUCCESS" -ne 1 ] && [ -n "$EVIDENCE_ROOT" ] &&
            [ -f "$RUN_ROOT/LATEST" ] && [ ! -L "$RUN_ROOT/LATEST" ] &&
            cmp -s -- "$RUN_ROOT/LATEST" <(printf '%s\n' "$EVIDENCE_ROOT"); then
        rm -f -- "$RUN_ROOT/LATEST"
    fi
    if [ "$SUCCESS" -ne 1 ] && [ -n "$EVIDENCE_ROOT" ]; then
        rm -f -- "$EVIDENCE_ROOT/result.txt" "$EVIDENCE_ROOT/commit.txt"
    fi
    if [ "$SUCCESS" -ne 1 ] && [ -n "$EVIDENCE_ROOT" ]; then
        refresh_attempt_binding
        if [ -n "$ATTEMPT_CREATED_SHA256" ]; then
            ATTEMPT_CONSUMED="yes"
            ATTEMPT_SHA256="$ATTEMPT_CREATED_SHA256"
        fi
        {
            echo "schema=nclear-imss-enable-edge-failure-v3"
            echo "arm=$ARM"
            echo "phase=$FAILURE_PHASE"
            echo "reducer_failure_code=$REDUCER_FAILURE_CODE"
            echo "stock_state=$STOCK_STATE"
            echo "attempt_consumed=$ATTEMPT_CONSUMED"
            echo "attempt_sha256=$ATTEMPT_SHA256"
            if [ "$ATTEMPT_CONSUMED" = yes ]; then
                echo "retry_allowed=false"
            else
                echo "retry_allowed=true"
            fi
            echo "raw_retention=none"
        } >"$EVIDENCE_ROOT/failure-result.txt"
        chmod 0600 "$EVIDENCE_ROOT/failure-result.txt" || true
        fsync_paths "$EVIDENCE_ROOT/failure-result.txt" "$EVIDENCE_ROOT" || true
    fi
    exit "$status"
}
trap cleanup EXIT
trap 'FAILURE_PHASE=signal-int; exit 130' INT
trap 'FAILURE_PHASE=signal-term; exit 143' TERM HUP

positive_remaining_seconds() {
    local remaining=$(( $1 - $2 ))
    [ "$remaining" -gt 0 ] || return 1
    printf '%s\n' "$remaining"
}

read_reducer_failure_code() {
    "${PYTHON_LAUNCH[@]}" - "$1" <<'PY'
import os
import stat
import sys

allowed = {
    "action-cardinality", "action-order", "arm", "call-ascii",
    "call-cardinality", "call-duplicate", "call-number", "call-order",
    "call-target", "call-token", "call-values", "cellular-cardinality",
    "cellular-number", "cellular-values", "continuity-progress",
    "continuity-values", "disabled-order", "disabled-shape",
    "disabled-terminal-cardinality", "disabled-terminal-values",
    "final-cardinality", "final-row", "imsa-pre-cardinality",
    "imsa-pre-row", "imsa-pre-started", "imsa-pre-timeout", "input-cap",
    "invocation", "io-error", "line-ending", "line-shape", "pre-arm",
    "pre-cardinality", "ready-order", "ready-without-row",
    "recognized-prefix-malformed", "short-timeout", "terminal-order",
    "terminal-prefix", "unexpected-disabled", "unterminated-line",
    "value-error", "wrapper-after-terminal", "wrapper-buffered-result",
    "wrapper-control-shape", "wrapper-control-values", "wrapper-early",
    "wrapper-failed-wait", "wrapper-optional-stat", "wrapper-payload-done",
    "wrapper-pre-ticks", "wrapper-snapshot-shape", "wrapper-snapshot-values",
    "wrapper-stage0-exit-shape", "wrapper-stage0-exit-values",
    "wrapper-status", "wrapper-tick-order", "wrapper-tick-shape",
    "wrapper-tick-start", "wrapper-tick-truncated", "wrapper-truncated",
}
path = sys.argv[1]
fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
try:
    st = os.fstat(fd)
    if (not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or
            stat.S_IMODE(st.st_mode) != 0o600 or st.st_uid != os.getuid() or
            st.st_size > 256):
        raise SystemExit(1)
    data = os.read(fd, 257)
finally:
    os.close(fd)
prefix = b"imss_enable_contract code="
if len(data) != st.st_size or data.count(b"\n") != 1 or not data.endswith(b"\n"):
    raise SystemExit(1)
if b"\r" in data or not data.startswith(prefix):
    raise SystemExit(1)
try:
    code = data[len(prefix):-1].decode("ascii")
except UnicodeDecodeError:
    raise SystemExit(1)
if code not in allowed:
    raise SystemExit(1)
print(code)
PY
}

capture_acm() {
    local deadline device device_path remaining reader_pid="" reader_status
    local saw_acm=0
    local -a matches
    capture_cleanup() {
        trap - EXIT
        [ -z "$reader_pid" ] || terminate_pid "$reader_pid" group
    }
    trap capture_cleanup EXIT
    deadline=$((SECONDS + CAPTURE_SECONDS))
    while [ "$SECONDS" -lt "$deadline" ]; do
        if [ "$saw_acm" -eq 1 ] && returned_transport_matches; then return 0; fi
        stage0_usb_matches || { sleep 1; continue; }
        matches=()
        for device in /dev/ttyACM*; do
            [ -c "$device" ] || continue
            device_path="$(readlink -f "/sys/class/tty/${device##*/}/device" 2>/dev/null || true)"
            case "$device_path" in
                *"/$USB_PORT/"*|*"/$USB_PORT:"*) matches+=("$device") ;;
            esac
        done
        [ "${#matches[@]}" -le 1 ] || return 1
        if [ "${#matches[@]}" = 1 ]; then
            stage0_usb_matches || return 1
            saw_acm=1
            remaining="$(positive_remaining_seconds "$deadline" "$SECONDS")" || return 1
            setsid timeout "$remaining" stdbuf -o0 cat "${matches[0]}" &
            reader_pid=$!
            if wait "$reader_pid"; then reader_status=0; else reader_status=$?; fi
            reader_pid=""
            case "$reader_status" in
                0|1) sleep 1 ;;
                124) return 0 ;;
                *) return "$reader_status" ;;
            esac
        else
            sleep 1
        fi
    done
    return 1
}

verify_summary() {
    "${PYTHON_LAUNCH[@]}" - "$1" "$ARM" <<'PY'
import os
import re
import stat
import sys

path, arm = sys.argv[1:]
fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
try:
    st = os.fstat(fd)
    if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or st.st_size > 4096:
        raise SystemExit(1)
    data = os.read(fd, 4097)
finally:
    os.close(fd)
if len(data) > 4096 or not data.endswith(b"\n") or b"\r" in data:
    raise SystemExit(1)
rows = data.decode("ascii").splitlines()
fields = {}
for row in rows:
    if row.count("=") != 1:
        raise SystemExit(1)
    key, value = row.split("=", 1)
    if key in fields or re.fullmatch(r"[a-z][a-z0-9_]*", key) is None:
        raise SystemExit(1)
    fields[key] = value
common = ["schema", "arm", "baseline_enabled", "set_requests",
          "transactions_reserved", "value_delta", "imsa_registration_max",
          "imsa_state1_seen", "imsa_state2_seen", "imsa_voice_ready_wwan",
          "outcome"]
enabled = common[:6] + ["imsa_pre_attempts"] + common[6:]
expected = enabled
if list(fields) != expected or fields.get("schema") != "nclear-imss-enable-edge-v3" \
        or fields.get("arm") != arm:
    raise SystemExit(1)
if any(re.fullmatch(r"[0-9]+", fields[key]) is None for key in expected[2:-1]):
    raise SystemExit(1)
allowed = {"baseline-disabled", "registered-voice-ready",
           "registration-started-not-voice-ready", "clean-state0-timeout",
           "target-disconnected"}
if fields["outcome"] not in allowed:
    raise SystemExit(1)
sets = "1" if arm == "send" else "0"
reserved = "0" if arm == "send" else "1"
if fields["baseline_enabled"] == "1":
    if fields["set_requests"] != sets or fields["transactions_reserved"] != reserved:
        raise SystemExit(1)
else:
    if fields["outcome"] != "baseline-disabled" or fields["set_requests"] != "0" \
            or fields["transactions_reserved"] != "0" \
            or fields["imsa_pre_attempts"] != "0":
        raise SystemExit(1)
if fields["value_delta"] != "0":
    raise SystemExit(1)
pre = int(fields["imsa_pre_attempts"])
regmax = int(fields["imsa_registration_max"])
state1 = int(fields["imsa_state1_seen"])
state2 = int(fields["imsa_state2_seen"])
voice = int(fields["imsa_voice_ready_wwan"])
if state1 not in {0, 1} or state2 not in {0, 1} or voice not in {0, 1}:
    raise SystemExit(1)
if ((regmax == 0 and (state1, state2) != (0, 0)) or
        (regmax == 1 and (state1, state2) != (1, 0)) or
        (regmax == 2 and state2 != 1) or regmax not in {0, 1, 2}):
    raise SystemExit(1)
outcome = fields["outcome"]
if outcome == "baseline-disabled":
    if (fields["baseline_enabled"] != "0" or pre != 0 or regmax != 0 or
            state1 != 0 or state2 != 0 or voice != 0):
        raise SystemExit(1)
elif fields["baseline_enabled"] != "1":
    raise SystemExit(1)
elif outcome == "clean-state0-timeout":
    if pre != 60 or regmax != 0 or state1 != 0 or state2 != 0 or voice != 0:
        raise SystemExit(1)
elif outcome == "registration-started-not-voice-ready":
    if not 1 <= pre <= 60 or regmax == 0 or voice != 0:
        raise SystemExit(1)
elif outcome == "registered-voice-ready":
    if not 1 <= pre <= 60 or regmax != 2 or state2 != 1 or voice != 1:
        raise SystemExit(1)
elif outcome == "target-disconnected":
    if not 1 <= pre <= 60 or voice != 0 or (regmax == 0 and pre != 60):
        raise SystemExit(1)
PY
}

summary_value() {
    awk -F= -v key="$1" '$1 == key { print substr($0, length(key) + 2) }' \
        "$EVIDENCE_ROOT/imss-summary.txt"
}

summary_endpoint() {
    local outcome registration_max state1 state2 voice pre_attempts
    outcome="$(summary_value outcome)"
    registration_max="$(summary_value imsa_registration_max)"
    state1="$(summary_value imsa_state1_seen)"
    state2="$(summary_value imsa_state2_seen)"
    voice="$(summary_value imsa_voice_ready_wwan)"
    pre_attempts="$(summary_value imsa_pre_attempts)"
    case "$outcome:$registration_max:$state1:$state2:$voice:$pre_attempts" in
        target-disconnected:0:0:0:0:60)
            echo "target-disconnected-state0" ;;
        clean-state0-timeout:0:0:0:0:60)
            echo "survived-window-state0" ;;
        target-disconnected:1:1:0:0:*|target-disconnected:2:*:1:0:*)
            echo "target-disconnected-registration-progress" ;;
        registration-started-not-voice-ready:1:1:0:0:*|registration-started-not-voice-ready:2:*:1:0:*)
            echo "survived-window-registration-progress" ;;
        registered-voice-ready:2:*:1:1:*)
            echo "registered-voice-ready" ;;
        *) return 1 ;;
    esac
}

comparison_for_endpoints() {
    case "$1:$2" in
        target-disconnected-state0:target-disconnected-state0)
            echo "same-target-endpoint neutral" ;;
        target-disconnected-state0:survived-window-state0)
            echo "bearer-survival-progress progress" ;;
        target-disconnected-state0:target-disconnected-registration-progress)
            echo "ims-progress-before-disconnect progress" ;;
        target-disconnected-state0:survived-window-registration-progress)
            echo "ims-and-bearer-progress progress" ;;
        target-disconnected-state0:registered-voice-ready)
            echo "registered-voice-ready ready" ;;
        survived-window-state0:target-disconnected-state0)
            echo "bearer-regression regression" ;;
        survived-window-state0:survived-window-state0)
            echo "same-clean-endpoint neutral" ;;
        survived-window-state0:target-disconnected-registration-progress)
            echo "ims-progress-with-bearer-regression mixed" ;;
        survived-window-state0:survived-window-registration-progress)
            echo "ims-registration-progress progress" ;;
        survived-window-state0:registered-voice-ready)
            echo "registered-voice-ready ready" ;;
        *) return 1 ;;
    esac
}

open_and_lock_device() {
    "${PYTHON_LAUNCH[@]}" - "$LOCK_PATH" <<'PY'
import errno
import os
import stat
import sys

path = sys.argv[1]
flags = os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC
try:
    fd = os.open(path, flags, 0o600)
except OSError as error:
    if error.errno != errno.EEXIST:
        raise
else:
    os.close(fd)
st = os.lstat(path)
if (not stat.S_ISREG(st.st_mode) or stat.S_IMODE(st.st_mode) != 0o600 or
        st.st_uid != os.getuid() or st.st_nlink != 1):
    raise SystemExit(1)
PY
    [ "$?" -eq 0 ] || return 1
    exec 9<>"$LOCK_PATH"
    [ -f "$LOCK_PATH" ] && [ ! -L "$LOCK_PATH" ] || return 1
    [ "$(stat -Lc '%a:%u:%h' "$LOCK_PATH")" = "600:$(id -u):1" ] ||
        return 1
    [ "$(stat -Lc '%d:%i' "$LOCK_PATH")" = \
        "$(stat -Lc '%d:%i' "/proc/$$/fd/9")" ] || return 1
    flock -n 9 || return 1
    [ -f "$LOCK_PATH" ] && [ ! -L "$LOCK_PATH" ] || return 1
    [ "$(stat -Lc '%d:%i' "$LOCK_PATH")" = \
        "$(stat -Lc '%d:%i' "/proc/$$/fd/9")" ]
}

verify_pair_manifest() {
    "${PYTHON_LAUNCH[@]}" - "$PAIR_MANIFEST" \
        "$EXPECTED_PAIR_MANIFEST_SHA256" "$ARM" "$PAIR_REPO_COMMIT" \
        "$EXPECTED_IMAGE_SHA256" "$EXPECTED_BUILD_IDENTITY_SHA256" \
        "$EXPECTED_REDUCER_SHA256" "$EXPECTED_RUNNER_SHA256" \
        "$STOCK_KERNEL_SHA256" <<'PY'
import hashlib
import os
import re
import stat
import sys

(path, expected_sha, arm, repo_commit, image_sha, identity_sha, reducer_sha,
 runner_sha, stock_sha) = sys.argv[1:]
fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
try:
    st = os.fstat(fd)
    if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or st.st_size > 4096:
        raise SystemExit(1)
    chunks = []
    remaining = st.st_size
    while remaining:
        chunk = os.read(fd, remaining)
        if not chunk:
            raise SystemExit(1)
        chunks.append(chunk)
        remaining -= len(chunk)
finally:
    os.close(fd)
data = b"".join(chunks)
if hashlib.sha256(data).hexdigest() != expected_sha or not data.endswith(b"\n") \
        or b"\r" in data:
    raise SystemExit(1)
try:
    rows = data.decode("ascii").splitlines()
except UnicodeDecodeError:
    raise SystemExit(1)
fields = {}
for row in rows:
    if row.count("=") != 1:
        raise SystemExit(1)
    key, value = row.split("=", 1)
    if key in fields:
        raise SystemExit(1)
    fields[key] = value
keys = [
    "schema", "repo_commit", "reserve_image_sha256",
    "reserve_build_identity_sha256", "send_image_sha256",
    "send_build_identity_sha256", "reducer_sha256", "runner_sha256",
    "stock_kernel_sha256", "causal_contract", "reserve_release_contract",
    "treatment_matrix_contract", "wrapper_tail_contract", "parser_contract",
    "reducer_failure_contract", "attempt_policy",
]
sha = re.compile(r"[0-9a-f]{64}")
if (list(fields) != keys or
        fields["schema"] != "nclear-imss-enable-edge-pair-v3" or
        fields["repo_commit"] != repo_commit or
        re.fullmatch(r"[0-9a-f]{40}", repo_commit) is None or
        fields["reducer_sha256"] != reducer_sha or
        fields["runner_sha256"] != runner_sha or
        fields["stock_kernel_sha256"] != stock_sha or
        fields["causal_contract"] !=
            "true-to-true-imss-008f-reserve-vs-send-v2" or
        fields["reserve_release_contract"] !=
            "baseline-true-state0-target-disconnected-or-clean-timeout-v1" or
        fields["treatment_matrix_contract"] !=
            "two-control-by-five-treatment-endpoints-v1" or
        fields["wrapper_tail_contract"] !=
            "exact-buffered-wrapper-pid1-tail-through-eof-v1" or
        fields["parser_contract"] !=
            "crlf-uint32-sentinels-pre-dispatch-tick-closed-v1" or
        fields["reducer_failure_contract"] !=
            "single-allowlisted-code-no-raw-v1" or
        fields["attempt_policy"] !=
            "one-physical-attempt-per-arm-no-retry-v1"):
    raise SystemExit(1)
for key in ("reserve_image_sha256", "reserve_build_identity_sha256",
            "send_image_sha256", "send_build_identity_sha256",
            "reducer_sha256", "runner_sha256", "stock_kernel_sha256"):
    if sha.fullmatch(fields[key]) is None:
        raise SystemExit(1)
prefix = "reserve" if arm == "reserve" else "send"
if (fields[prefix + "_image_sha256"] != image_sha or
        fields[prefix + "_build_identity_sha256"] != identity_sha):
    raise SystemExit(1)
PY
}

verify_reserve_pair() {
    local result="$1" launch="$2" commit="$3" attempt="$4" summary="$5"
    "${PYTHON_LAUNCH[@]}" - "$result" "$launch" "$commit" "$attempt" \
        "$summary" \
        "$EXPECTED_RESERVE_RESULT_SHA256" "$PAIR_REPO_COMMIT" \
        "$EXPECTED_PAIR_MANIFEST_SHA256" \
        "$EXPECTED_REDUCER_SHA256" "$EXPECTED_RUNNER_SHA256" \
        "$STOCK_KERNEL_SHA256" "$SERIAL" "$USB_PORT" \
        "$PAIR_RESERVE_IMAGE_SHA256" \
        "$PAIR_RESERVE_BUILD_IDENTITY_SHA256" <<'PY'
import hashlib
import os
import re
import stat
import sys

(result_path, launch_path, commit_path, attempt_path, summary_path,
 expected_result_sha, pair_commit,
 pair_manifest_sha, reducer_sha, runner_sha, stock_sha, serial,
 usb_port, reserve_image_sha, reserve_identity_sha) = sys.argv[1:]

def read_fields(path, expected_keys):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        st = os.fstat(fd)
        if (not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or
                stat.S_IMODE(st.st_mode) != 0o600 or
                st.st_uid != os.getuid() or st.st_size > 8192):
            raise SystemExit(1)
        data = os.read(fd, 8193)
    finally:
        os.close(fd)
    if len(data) != st.st_size or not data.endswith(b"\n") or b"\r" in data:
        raise SystemExit(1)
    try:
        rows = data.decode("ascii").splitlines()
    except UnicodeDecodeError:
        raise SystemExit(1)
    fields = {}
    for row in rows:
        if row.count("=") != 1:
            raise SystemExit(1)
        key, value = row.split("=", 1)
        if key in fields:
            raise SystemExit(1)
        fields[key] = value
    if list(fields) != expected_keys:
        raise SystemExit(1)
    return fields, hashlib.sha256(data).hexdigest()

result_keys = [
    "schema", "arm", "pair_repo_commit", "pair_manifest_sha256",
    "baseline_enabled",
    "set_requests", "transactions_reserved", "value_delta",
    "imsa_pre_attempts", "imsa_registration_max", "imsa_state1_seen",
    "imsa_state2_seen", "imsa_voice_ready_wwan", "outcome",
    "control_endpoint", "treatment_endpoint", "comparison", "effect_class",
    "attempt_policy", "attempt_sha256", "call_attempted", "rung17b_credit",
    "image_sha256",
    "build_identity_sha256", "reducer_sha256", "runner_sha256",
    "launch_sha256", "summary_sha256", "stock_state",
]
launch_keys = [
    "schema", "timestamp_utc", "arm", "experiment", "pair_repo_commit",
    "pair_manifest_sha256",
    "serial", "usb_port", "image_sha256", "build_identity_sha256",
    "reducer_sha256", "runner_sha256", "stock_kernel_sha256",
    "expected_set_requests", "expected_transactions_reserved",
    "call_action", "target", "raw_retention", "restore_required",
    "attempt_policy",
]
commit_keys = [
    "schema", "result_sha256", "launch_sha256", "summary_sha256",
    "pair_manifest_sha256", "attempt_sha256", "stock_state",
]
attempt_keys = [
    "schema", "arm", "pair_manifest_sha256", "launch_sha256",
    "attempt_policy",
]
summary_keys = [
    "schema", "arm", "baseline_enabled", "set_requests",
    "transactions_reserved", "value_delta", "imsa_pre_attempts",
    "imsa_registration_max", "imsa_state1_seen", "imsa_state2_seen",
    "imsa_voice_ready_wwan", "outcome",
]
result, result_sha = read_fields(result_path, result_keys)
launch, launch_sha = read_fields(launch_path, launch_keys)
commit, _ = read_fields(commit_path, commit_keys)
attempt, attempt_sha = read_fields(attempt_path, attempt_keys)
summary, summary_sha = read_fields(summary_path, summary_keys)
sha = re.compile(r"[0-9a-f]{64}")
commit_re = re.compile(r"[0-9a-f]{40}")
control_by_outcome = {
    "target-disconnected": "target-disconnected-state0",
    "clean-state0-timeout": "survived-window-state0",
}
if (result["schema"] != "nclear-imss-enable-edge-result-v3" or
        result["arm"] != "reserve" or
        result_sha != expected_result_sha or
        result["pair_repo_commit"] != pair_commit or
        result["pair_manifest_sha256"] != pair_manifest_sha or
        commit_re.fullmatch(pair_commit) is None or
        result["baseline_enabled"] != "1" or
        result["set_requests"] != "0" or
        result["transactions_reserved"] != "1" or
        result["value_delta"] != "0" or
        result["imsa_pre_attempts"] != "60" or
        result["imsa_registration_max"] != "0" or
        result["imsa_state1_seen"] != "0" or
        result["imsa_state2_seen"] != "0" or
        result["imsa_voice_ready_wwan"] != "0" or
        result["outcome"] not in control_by_outcome or
        result["control_endpoint"] != control_by_outcome.get(result["outcome"]) or
        result["treatment_endpoint"] != "not-applicable-control" or
        result["comparison"] != "control" or
        result["effect_class"] != "neutral" or
        result["attempt_policy"] !=
            "one-physical-attempt-per-arm-no-retry-v1" or
        result["attempt_sha256"] != attempt_sha or
        result["call_attempted"] != "false" or
        result["rung17b_credit"] != "false" or
        result["image_sha256"] != reserve_image_sha or
        result["build_identity_sha256"] != reserve_identity_sha or
        result["reducer_sha256"] != reducer_sha or
        result["runner_sha256"] != runner_sha or
        result["launch_sha256"] != launch_sha or
        result["summary_sha256"] != summary_sha or
        result["stock_state"] != "restored-and-proved"):
    raise SystemExit(1)
for key in ("image_sha256", "build_identity_sha256", "reducer_sha256",
            "runner_sha256", "launch_sha256", "summary_sha256",
            "attempt_sha256"):
    if sha.fullmatch(result[key]) is None:
        raise SystemExit(1)
if (launch["schema"] != "nclear-imss-enable-edge-launch-v3" or
        re.fullmatch(r"[0-9]{8}T[0-9]{6}Z", launch["timestamp_utc"]) is None or
        launch["arm"] != "reserve" or
        launch["experiment"] !=
            "imss-registration-enable-idempotent-reassert-reserve-closed-parser-and-sentinel-control-no-dial-v3" or
        launch["pair_repo_commit"] != pair_commit or
        launch["pair_manifest_sha256"] != pair_manifest_sha or
        launch["serial"] != serial or launch["usb_port"] != usb_port or
        launch["image_sha256"] != result["image_sha256"] or
        launch["build_identity_sha256"] != result["build_identity_sha256"] or
        launch["reducer_sha256"] != reducer_sha or
        launch["runner_sha256"] != runner_sha or
        launch["stock_kernel_sha256"] != stock_sha or
        launch["expected_set_requests"] != "0" or
        launch["expected_transactions_reserved"] != "1" or
        launch["call_action"] != "compile-time-disabled" or
        launch["target"] != "diagnostic-none" or
        launch["raw_retention"] != "none" or
        launch["restore_required"] != "true" or
        launch["attempt_policy"] !=
            "one-physical-attempt-per-arm-no-retry-v1"):
    raise SystemExit(1)
if (attempt["schema"] != "nclear-imss-enable-edge-attempt-v1" or
        attempt["arm"] != "reserve" or
        attempt["pair_manifest_sha256"] != pair_manifest_sha or
        attempt["launch_sha256"] != launch_sha or
        attempt["attempt_policy"] !=
            "one-physical-attempt-per-arm-no-retry-v1"):
    raise SystemExit(1)
for key in summary_keys[1:]:
    if key in result and summary[key] != result[key]:
        raise SystemExit(1)
if summary["schema"] != "nclear-imss-enable-edge-v3":
    raise SystemExit(1)
if (commit["schema"] != "nclear-imss-enable-edge-commit-v3" or
        commit["result_sha256"] != result_sha or
        commit["launch_sha256"] != launch_sha or
        commit["summary_sha256"] != summary_sha or
        commit["pair_manifest_sha256"] != pair_manifest_sha or
        commit["attempt_sha256"] != attempt_sha or
        commit["stock_state"] != "restored-and-proved"):
    raise SystemExit(1)
print(result["control_endpoint"])
PY
}

for tool in adb fastboot flock sha256sum timeout stdbuf setsid; do
    command -v "$tool" >/dev/null 2>&1 || die "tool-$tool"
done
is_sha256 "$EXPECTED_IMAGE_SHA256" || die "image-hash-shape"
is_sha256 "$EXPECTED_BUILD_IDENTITY_SHA256" || die "identity-hash-shape"
is_sha256 "$EXPECTED_REDUCER_SHA256" || die "reducer-hash-shape"
is_sha256 "$EXPECTED_RUNNER_SHA256" || die "runner-hash-shape"
is_sha256 "$EXPECTED_PAIR_MANIFEST_SHA256" || die "pair-manifest-hash-shape"
is_sha256 "$STOCK_KERNEL_SHA256" || die "stock-hash-shape"
[ -d "$RUN_ROOT" ] && [ ! -L "$RUN_ROOT" ] || die "run-root"
for artifact in "$BOOT_IMAGE" "$BUILD_IDENTITY" "$REDUCER" "$RUNNER" \
        "$PAIR_MANIFEST"; do
    artifact_is_private_regular "$artifact" || die "artifact-shape"
done
[ "$(sha256_file "$BOOT_IMAGE")" = "$EXPECTED_IMAGE_SHA256" ] || die "image-hash"
[ "$(sha256_file "$BUILD_IDENTITY")" = "$EXPECTED_BUILD_IDENTITY_SHA256" ] || die "identity-hash"
[ "$(sha256_file "$REDUCER")" = "$EXPECTED_REDUCER_SHA256" ] || die "reducer-hash"
[ "$(sha256_file "$RUNNER")" = "$EXPECTED_RUNNER_SHA256" ] || die "runner-hash"
[ "$(sha256_file "$PAIR_MANIFEST")" = "$EXPECTED_PAIR_MANIFEST_SHA256" ] ||
    die "pair-manifest-hash"
[ -f "${BASH_SOURCE[0]}" ] && [ ! -L "${BASH_SOURCE[0]}" ] ||
    die "executing-runner-shape"
[ "$(readlink -f -- "${BASH_SOURCE[0]}")" = "$(readlink -f -- "$RUNNER")" ] ||
    die "executing-runner-path"
[ "$(stat -Lc '%d:%i' "${BASH_SOURCE[0]}")" = \
    "$(stat -Lc '%d:%i' "$RUNNER")" ] || die "executing-runner-identity"
[ "$(sha256_file "${BASH_SOURCE[0]}")" = "$EXPECTED_RUNNER_SHA256" ] ||
    die "executing-runner-hash"
PAIR_REPO_COMMIT="$(identity_value repo_commit "$BUILD_IDENTITY")" ||
    die "pair-repo-commit"
[[ "$PAIR_REPO_COMMIT" =~ ^[0-9a-f]{40}$ ]] || die "pair-repo-commit-shape"
verify_pair_manifest || die "pair-manifest-contract"
PAIR_RESERVE_IMAGE_SHA256="$(identity_value reserve_image_sha256 \
    "$PAIR_MANIFEST")" || die "pair-reserve-image"
PAIR_RESERVE_BUILD_IDENTITY_SHA256="$(identity_value \
    reserve_build_identity_sha256 "$PAIR_MANIFEST")" ||
    die "pair-reserve-identity"
is_sha256 "$PAIR_RESERVE_IMAGE_SHA256" || die "pair-reserve-image-shape"
is_sha256 "$PAIR_RESERVE_BUILD_IDENTITY_SHA256" ||
    die "pair-reserve-identity-shape"

set_requests=0
transactions_reserved=1
[ "$ARM" = reserve ] || { set_requests=1; transactions_reserved=0; }
experiment="imss-registration-enable-idempotent-reassert-$ARM-closed-parser-and-sentinel-control-no-dial-v3"
for row in \
    "variant=nclear-rung17b-imss-registration-enable-no-dial-diagnostic" \
    "diagnostic_experiment=$experiment" \
    "call_action=compile-time-disabled" \
    "target=diagnostic-none" \
    "target_credit=none" \
    "imss_registration_enable_arm=$ARM" \
    "imss_registration_enable_control_policy=closed-parser-and-sentinel-v3" \
    "imss_registration_enable_identity_schema=closed-parser-and-sentinel-control-v3" \
    "imss_registration_enable_causal_class=novel-idempotent-action-edge-not-stock-trigger-v1" \
    "imss_registration_enable_pre_required_value=1" \
    "imss_registration_enable_disabled_baseline_policy=refuse-before-write-v1" \
    "imss_registration_enable_set_request_body_hex=18010001" \
    "imss_registration_enable_set_requests=$set_requests" \
    "imss_registration_enable_transactions_reserved=$transactions_reserved" \
    "imss_registration_enable_post_required_value=1" \
    "imss_registration_enable_value_delta=0" \
    "imss_registration_enable_restore_requests=0" \
    "imsa_fixed_window=0" \
    "causal_contract=true-to-true-imss-008f-reserve-vs-send-v2" \
    "reserve_release_contract=baseline-true-state0-target-disconnected-or-clean-timeout-v1" \
    "treatment_matrix_contract=two-control-by-five-treatment-endpoints-v1" \
    "wrapper_tail_contract=exact-buffered-wrapper-pid1-tail-through-eof-v1" \
    "parser_contract=crlf-uint32-sentinels-pre-dispatch-tick-closed-v1" \
    "reducer_failure_contract=single-allowlisted-code-no-raw-v1" \
    "attempt_policy=$ATTEMPT_POLICY" \
    "control_endpoint_1=target-disconnected-state0" \
    "control_endpoint_2=survived-window-state0" \
    "treatment_endpoint_1=target-disconnected-state0" \
    "treatment_endpoint_2=survived-window-state0" \
    "treatment_endpoint_3=target-disconnected-registration-progress" \
    "treatment_endpoint_4=survived-window-registration-progress" \
    "treatment_endpoint_5=registered-voice-ready" \
    "comparison_matrix_rows=10" \
    "comparison_matrix_01=control-target-disconnected-state0__treatment-target-disconnected-state0__comparison-same-target-endpoint__effect-neutral" \
    "comparison_matrix_02=control-target-disconnected-state0__treatment-survived-window-state0__comparison-bearer-survival-progress__effect-progress" \
    "comparison_matrix_03=control-target-disconnected-state0__treatment-target-disconnected-registration-progress__comparison-ims-progress-before-disconnect__effect-progress" \
    "comparison_matrix_04=control-target-disconnected-state0__treatment-survived-window-registration-progress__comparison-ims-and-bearer-progress__effect-progress" \
    "comparison_matrix_05=control-target-disconnected-state0__treatment-registered-voice-ready__comparison-registered-voice-ready__effect-ready" \
    "comparison_matrix_06=control-survived-window-state0__treatment-target-disconnected-state0__comparison-bearer-regression__effect-regression" \
    "comparison_matrix_07=control-survived-window-state0__treatment-survived-window-state0__comparison-same-clean-endpoint__effect-neutral" \
    "comparison_matrix_08=control-survived-window-state0__treatment-target-disconnected-registration-progress__comparison-ims-progress-with-bearer-regression__effect-mixed" \
    "comparison_matrix_09=control-survived-window-state0__treatment-survived-window-registration-progress__comparison-ims-registration-progress__effect-progress" \
    "comparison_matrix_10=control-survived-window-state0__treatment-registered-voice-ready__comparison-registered-voice-ready__effect-ready" \
    "runner_summary_schema=nclear-imss-enable-edge-v3" \
    "runner_reducer_schema=nclear-imss-enable-edge-v3" \
    "runner_success_summary_field_count=12"; do
    grep -Fqx "$row" "$BUILD_IDENTITY" || die "identity-contract"
done

if [ "$MODE" = "--verify-artifacts-only" ]; then
    echo "N-CLEAR IMSS enable-edge artifacts verified: $ARM"
    SUCCESS=1
    exit 0
fi
[ -t 0 ] && [ -t 1 ] && [ -t 2 ] || die "attended-tty"
[ ! -e "$ATTEMPT_LATCH" ] && [ ! -L "$ATTEMPT_LATCH" ] ||
    die "arm-already-attempted"

if [ "$ARM" = send ]; then
    [ -n "$RESERVE_RESULT" ] && [[ "$RESERVE_RESULT" = */result.txt ]] &&
        [ -f "$RESERVE_RESULT" ] && [ ! -L "$RESERVE_RESULT" ] ||
        die "reserve-result"
    is_sha256 "$EXPECTED_RESERVE_RESULT_SHA256" || die "reserve-result-hash-shape"
    [ "$(sha256_file "$RESERVE_RESULT")" = "$EXPECTED_RESERVE_RESULT_SHA256" ] ||
        die "reserve-result-hash"
    RESERVE_LAUNCH="${RESERVE_RESULT%/result.txt}/launch.txt"
    RESERVE_COMMIT="${RESERVE_RESULT%/result.txt}/commit.txt"
    RESERVE_SUMMARY="${RESERVE_RESULT%/result.txt}/imss-summary.txt"
    [ -f "$RESERVE_LAUNCH" ] && [ ! -L "$RESERVE_LAUNCH" ] ||
        die "reserve-launch"
    [ -f "$RESERVE_COMMIT" ] && [ ! -L "$RESERVE_COMMIT" ] ||
        die "reserve-commit"
    [ -f "$RESERVE_SUMMARY" ] && [ ! -L "$RESERVE_SUMMARY" ] ||
        die "reserve-summary"
    RESERVE_EVIDENCE_ROOT="${RESERVE_RESULT%/result.txt}"
    RESERVE_RUNS_ROOT="$(dirname -- "$RESERVE_EVIDENCE_ROOT")"
    [ "$(basename -- "$RESERVE_RUNS_ROOT")" = runs ] ||
        die "reserve-runs-root"
    RESERVE_RUN_ROOT="$(dirname -- "$RESERVE_RUNS_ROOT")"
    RESERVE_ATTEMPT="$RESERVE_RUN_ROOT/ATTEMPTED"
    for reserve_dir in "$RESERVE_RUN_ROOT" "$RESERVE_RUNS_ROOT" \
            "$RESERVE_EVIDENCE_ROOT"; do
        [ -d "$reserve_dir" ] && [ ! -L "$reserve_dir" ] ||
            die "reserve-directory-shape"
    done
    artifact_is_private_regular "$RESERVE_RUN_ROOT/LATEST" &&
        cmp -s -- "$RESERVE_RUN_ROOT/LATEST" \
            <(printf '%s\n' "$RESERVE_EVIDENCE_ROOT") ||
        die "reserve-not-committed"
    [ -f "$RESERVE_ATTEMPT" ] && [ ! -L "$RESERVE_ATTEMPT" ] ||
        die "reserve-attempt"
    CONTROL_ENDPOINT="$(verify_reserve_pair "$RESERVE_RESULT" \
        "$RESERVE_LAUNCH" "$RESERVE_COMMIT" "$RESERVE_ATTEMPT" \
        "$RESERVE_SUMMARY")" ||
        die "reserve-pair"
fi

mkdir -p "$RUN_ROOT/runs"
[ -d "$RUN_ROOT/runs" ] && [ ! -L "$RUN_ROOT/runs" ] || die "runs-root"
chmod 0700 "$RUN_ROOT" "$RUN_ROOT/runs"
open_and_lock_device || die "device-lock"
stock_identity_matches || die "stock-preflight"
STOCK_STATE="stock-proved"

EVIDENCE_ROOT="$(mktemp -d "$RUN_ROOT/runs/${STAMP}.${ARM}.XXXXXX")"
chmod 0700 "$EVIDENCE_ROOT"
BOOT_SNAPSHOT="$EVIDENCE_ROOT/.boot.img"
REDUCER_SNAPSHOT="$EVIDENCE_ROOT/.reducer.py"
cp --reflink=auto -- "$BOOT_IMAGE" "$BOOT_SNAPSHOT"
cp -- "$REDUCER" "$REDUCER_SNAPSHOT"
chmod 0400 "$BOOT_SNAPSHOT" "$REDUCER_SNAPSHOT"
[ "$(sha256_file "$BOOT_SNAPSHOT")" = "$EXPECTED_IMAGE_SHA256" ] || die "boot-snapshot"
[ "$(sha256_file "$REDUCER_SNAPSHOT")" = "$EXPECTED_REDUCER_SHA256" ] || die "reducer-snapshot"

{
    echo "schema=nclear-imss-enable-edge-launch-v3"
    echo "timestamp_utc=$STAMP"
    echo "arm=$ARM"
    echo "experiment=$experiment"
    echo "pair_repo_commit=$PAIR_REPO_COMMIT"
    echo "pair_manifest_sha256=$EXPECTED_PAIR_MANIFEST_SHA256"
    echo "serial=$SERIAL"
    echo "usb_port=$USB_PORT"
    echo "image_sha256=$EXPECTED_IMAGE_SHA256"
    echo "build_identity_sha256=$EXPECTED_BUILD_IDENTITY_SHA256"
    echo "reducer_sha256=$EXPECTED_REDUCER_SHA256"
    echo "runner_sha256=$EXPECTED_RUNNER_SHA256"
    echo "stock_kernel_sha256=$STOCK_KERNEL_SHA256"
    echo "expected_set_requests=$set_requests"
    echo "expected_transactions_reserved=$transactions_reserved"
    echo "call_action=compile-time-disabled"
    echo "target=diagnostic-none"
    echo "raw_retention=none"
    echo "restore_required=true"
    echo "attempt_policy=$ATTEMPT_POLICY"
    if [ "$ARM" = send ]; then
        echo "reserve_result_sha256=$EXPECTED_RESERVE_RESULT_SHA256"
    fi
} >"$EVIDENCE_ROOT/launch.txt"
chmod 0600 "$EVIDENCE_ROOT/launch.txt"
fsync_paths "$EVIDENCE_ROOT/launch.txt" "$EVIDENCE_ROOT" "$RUN_ROOT/runs"
LAUNCH_SHA256="$(sha256_file "$EVIDENCE_ROOT/launch.txt")"
is_sha256 "$LAUNCH_SHA256" || die "launch-hash"

FAILURE_PHASE="attempt-latch"
create_attempt_latch "$LAUNCH_SHA256" ||
    die "attempt-latch"
ATTEMPT_CREATED_SHA256="$ATTEMPT_SHA256"

TEMP_BOOT=1
TEMP_BOOT_WAS_ARMED=1
FAILURE_PHASE="enter-fastboot"
adb_host -s "$SERIAL" reboot bootloader
deadline=$((SECONDS + 90))
while [ "$SECONDS" -lt "$deadline" ]; do fastboot_usb_matches && break; sleep 1; done
fastboot_usb_matches || die "fastboot-transport"
[ "$(fastboot_value product)" = "$PRODUCT" ] || die "fastboot-product"
[ "$(fastboot_value current-slot)" = a ] || die "fastboot-slot"
[ "$(fastboot_value unlocked)" = yes ] || die "fastboot-unlocked"

FIFO_PATH="$EVIDENCE_ROOT/.acm.pipe"
mkfifo -m 0600 "$FIFO_PATH"
REDUCER_STATUS_PATH="$EVIDENCE_ROOT/reducer-status.txt"
: >"$REDUCER_STATUS_PATH"
chmod 0600 "$REDUCER_STATUS_PATH"
"${PYTHON_LAUNCH[@]}" "$REDUCER_SNAPSHOT" "$ARM" <"$FIFO_PATH" \
    >"$EVIDENCE_ROOT/imss-summary.txt" 2>"$REDUCER_STATUS_PATH" &
REDUCER_PID=$!
capture_acm >"$FIFO_PATH" &
ACM_PID=$!

FAILURE_PHASE="temporary-boot"
timeout 180 fastboot -s "$SERIAL" boot "$BOOT_SNAPSHOT" \
    >"$EVIDENCE_ROOT/fastboot-boot.txt" 2>&1
chmod 0600 "$EVIDENCE_ROOT/fastboot-boot.txt"

FAILURE_PHASE="capture"
if wait "$ACM_PID"; then acm_status=0; else acm_status=$?; fi
ACM_PID=""
if wait "$REDUCER_PID"; then reducer_status=0; else reducer_status=$?; fi
REDUCER_PID=""
[ "$acm_status" = 0 ] || die "acm-status"
[ "$reducer_status" = 0 ] || {
    if reducer_failure_code="$(read_reducer_failure_code \
            "$REDUCER_STATUS_PATH" 2>/dev/null)"; then
        REDUCER_FAILURE_CODE="$reducer_failure_code"
        rm -f -- "$REDUCER_STATUS_PATH"
        REDUCER_STATUS_PATH=""
        die "reducer-contract"
    fi
    rm -f -- "$REDUCER_STATUS_PATH"
    REDUCER_STATUS_PATH=""
    die "reducer-unclosed"
}
[ ! -s "$REDUCER_STATUS_PATH" ] || {
    rm -f -- "$REDUCER_STATUS_PATH"
    REDUCER_STATUS_PATH=""
    die "reducer-unclosed"
}
rm -f -- "$REDUCER_STATUS_PATH" "$FIFO_PATH"
REDUCER_STATUS_PATH=""
FIFO_PATH=""

FAILURE_PHASE="restore"
restore_stock || die "stock-restore"
stock_identity_matches || die "stock-postflight"
STOCK_STATE="restored-and-proved"
[ "$(sha256_file "$BOOT_IMAGE")" = "$EXPECTED_IMAGE_SHA256" ] || die "image-posthash"
[ "$(sha256_file "$BUILD_IDENTITY")" = "$EXPECTED_BUILD_IDENTITY_SHA256" ] || die "identity-posthash"
[ "$(sha256_file "$REDUCER")" = "$EXPECTED_REDUCER_SHA256" ] || die "reducer-posthash"
[ "$(sha256_file "$RUNNER")" = "$EXPECTED_RUNNER_SHA256" ] || die "runner-posthash"
[ "$(sha256_file "$PAIR_MANIFEST")" = "$EXPECTED_PAIR_MANIFEST_SHA256" ] ||
    die "pair-manifest-posthash"
[ "$(sha256_file "$EVIDENCE_ROOT/launch.txt")" = "$LAUNCH_SHA256" ] ||
    die "launch-posthash"
artifact_is_private_regular "$ATTEMPT_LATCH" || die "attempt-postshape"
[ "$(sha256_file "$ATTEMPT_LATCH")" = "$ATTEMPT_CREATED_SHA256" ] ||
    die "attempt-posthash"
refresh_attempt_binding
[ "$ATTEMPT_CONSUMED" = yes ] &&
    [ "$ATTEMPT_SHA256" = "$ATTEMPT_CREATED_SHA256" ] ||
    die "attempt-postcontract"

verify_summary "$EVIDENCE_ROOT/imss-summary.txt" || die "summary-contract"
ENDPOINT="$(summary_endpoint)" || die "semantic-endpoint"
if [ "$ARM" = reserve ]; then
    case "$ENDPOINT" in
        target-disconnected-state0|survived-window-state0) ;;
        *) die "reserve-release-endpoint" ;;
    esac
    CONTROL_ENDPOINT="$ENDPOINT"
    TREATMENT_ENDPOINT="not-applicable-control"
    COMPARISON="control"
    EFFECT_CLASS="neutral"
else
    TREATMENT_ENDPOINT="$ENDPOINT"
    COMPARISON_FIELDS="$(comparison_for_endpoints \
        "$CONTROL_ENDPOINT" "$TREATMENT_ENDPOINT")" ||
        die "treatment-comparison"
    read -r COMPARISON EFFECT_CLASS <<<"$COMPARISON_FIELDS"
    [ -n "$COMPARISON" ] && [ -n "$EFFECT_CLASS" ] ||
        die "treatment-comparison-shape"
fi
rm -f -- "$BOOT_SNAPSHOT" "$REDUCER_SNAPSHOT"
BOOT_SNAPSHOT=""
REDUCER_SNAPSHOT=""

RESULT_TEMP="$(mktemp "$EVIDENCE_ROOT/.result.XXXXXX")"
{
    echo "schema=nclear-imss-enable-edge-result-v3"
    echo "arm=$ARM"
    echo "pair_repo_commit=$PAIR_REPO_COMMIT"
    echo "pair_manifest_sha256=$EXPECTED_PAIR_MANIFEST_SHA256"
    echo "baseline_enabled=$(summary_value baseline_enabled)"
    echo "set_requests=$(summary_value set_requests)"
    echo "transactions_reserved=$(summary_value transactions_reserved)"
    echo "value_delta=$(summary_value value_delta)"
    echo "imsa_pre_attempts=$(summary_value imsa_pre_attempts)"
    echo "imsa_registration_max=$(summary_value imsa_registration_max)"
    echo "imsa_state1_seen=$(summary_value imsa_state1_seen)"
    echo "imsa_state2_seen=$(summary_value imsa_state2_seen)"
    echo "imsa_voice_ready_wwan=$(summary_value imsa_voice_ready_wwan)"
    echo "outcome=$(summary_value outcome)"
    echo "control_endpoint=$CONTROL_ENDPOINT"
    echo "treatment_endpoint=$TREATMENT_ENDPOINT"
    echo "comparison=$COMPARISON"
    echo "effect_class=$EFFECT_CLASS"
    echo "attempt_policy=$ATTEMPT_POLICY"
    echo "attempt_sha256=$ATTEMPT_SHA256"
    echo "call_attempted=false"
    echo "rung17b_credit=false"
    echo "image_sha256=$EXPECTED_IMAGE_SHA256"
    echo "build_identity_sha256=$EXPECTED_BUILD_IDENTITY_SHA256"
    echo "reducer_sha256=$EXPECTED_REDUCER_SHA256"
    echo "runner_sha256=$EXPECTED_RUNNER_SHA256"
    echo "launch_sha256=$LAUNCH_SHA256"
    echo "summary_sha256=$(sha256_file "$EVIDENCE_ROOT/imss-summary.txt")"
    echo "stock_state=$STOCK_STATE"
    if [ "$ARM" = send ]; then
        echo "reserve_result_sha256=$EXPECTED_RESERVE_RESULT_SHA256"
    fi
} >"$RESULT_TEMP"
chmod 0600 "$EVIDENCE_ROOT/imss-summary.txt" "$RESULT_TEMP"
fsync_paths "$EVIDENCE_ROOT/imss-summary.txt" "$RESULT_TEMP" \
    "$EVIDENCE_ROOT" "$RUN_ROOT/runs"
trap '' INT TERM HUP
mv -T "$RESULT_TEMP" "$EVIDENCE_ROOT/result.txt"
RESULT_TEMP=""
fsync_paths "$EVIDENCE_ROOT/result.txt" "$EVIDENCE_ROOT"
COMMIT_TEMP="$(mktemp "$EVIDENCE_ROOT/.commit.XXXXXX")"
{
    echo "schema=nclear-imss-enable-edge-commit-v3"
    echo "result_sha256=$(sha256_file "$EVIDENCE_ROOT/result.txt")"
    echo "launch_sha256=$LAUNCH_SHA256"
    echo "summary_sha256=$(sha256_file "$EVIDENCE_ROOT/imss-summary.txt")"
    echo "pair_manifest_sha256=$EXPECTED_PAIR_MANIFEST_SHA256"
    echo "attempt_sha256=$ATTEMPT_SHA256"
    echo "stock_state=$STOCK_STATE"
} >"$COMMIT_TEMP"
chmod 0600 "$COMMIT_TEMP"
fsync_paths "$COMMIT_TEMP"
mv -T "$COMMIT_TEMP" "$EVIDENCE_ROOT/commit.txt"
COMMIT_TEMP=""
fsync_paths "$EVIDENCE_ROOT/commit.txt" "$EVIDENCE_ROOT"
LATEST_TEMP="$(mktemp "$RUN_ROOT/.LATEST.XXXXXX")"
printf '%s\n' "$EVIDENCE_ROOT" >"$LATEST_TEMP"
chmod 0600 "$LATEST_TEMP"
fsync_paths "$LATEST_TEMP"
mv -T "$LATEST_TEMP" "$RUN_ROOT/LATEST"
LATEST_TEMP=""
fsync_paths "$RUN_ROOT/LATEST" "$RUN_ROOT"
SUCCESS=1
echo "N-CLEAR IMSS enable-edge complete: arm=$ARM outcome=$(summary_value outcome)"
