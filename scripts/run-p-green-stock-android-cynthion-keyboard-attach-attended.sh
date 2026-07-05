#!/bin/bash
# Expose OS - attended P-GREEN stock Android phone-side Cynthion attach.
# @ref LLP 0129#phone-side-baseline-after-known-host-pass - phone-side attempts must preserve the proven analyzer path and change one physical variable at a time.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

BUILD_HOST="${BUILD_HOST:-build-machine}"
P_GREEN_PHONE_SERIAL="${P_GREEN_PHONE_SERIAL:-63180DLCQ000AN}"
P_GREEN_CYNTHION_SERIAL="${P_GREEN_CYNTHION_SERIAL:-293784df30c460de}"
LOCAL_OUTPUT_ROOT="${LOCAL_OUTPUT_ROOT:-$HOME/expose-build/cynthion}"
REMOTE_OUTPUT_ROOT="${REMOTE_OUTPUT_ROOT:-/home/ccheever/expose-build/cynthion}"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
LABEL="p-green-stock-android-phone-side-dell-keyboard-attach"
DURATION=90
COUNTDOWN=5
RESTORE_TIMEOUT=120
SPEED=full
POWER=target-c
EVENT_LIMIT=40
CHANGED_VARIABLE="unspecified"
EXECUTE=no
CHECK_READY=no
RUN_AUDIT=no
TOPOLOGY_CONFIRM_TOKEN="p-green-diagnostic-b-topology-ready"
TOPOLOGY_CONFIRM="${TOPOLOGY_CONFIRM:-}"
D6_MANIFEST_FILE="$REPO_ROOT/docs/d6-fleet/templates/p-green-d6-claimed-run.manifest.template"
AUDIT_OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-d6-audits"

usage() {
    cat >&2 <<EOF
Usage: ./scripts/run-p-green-stock-android-cynthion-keyboard-attach-attended.sh [options]

Preflights the P-GREEN stock-Android phone-side Cynthion topology, captures the
phone-as-host attach attempt, summarizes the pcap, and then records whether
P-GREEN returns to build-machine ADB.

Options:
  --execute                  Actually run the attended capture. Without this, dry-run only.
  --check-ready              Only check readiness; do not capture.
  --duration SECONDS         Capture duration. Default: $DURATION.
  --countdown SECONDS        Countdown before capture starts. Default: $COUNTDOWN.
  --restore-timeout SECONDS  Time to wait for P-GREEN ADB after capture. Default: $RESTORE_TIMEOUT.
  --label NAME               Output label suffix. Default: $LABEL.
  --changed-variable TEXT    Physical/control variable changed for this attempt.
  --confirm-topology TOKEN   Required with --execute. Use: $TOPOLOGY_CONFIRM_TOKEN
  --speed SPEED              Analyzer speed: auto, low, full, high. Default: $SPEED.
  --power MODE               Analyzer power: preserve, target-c, control, aux, off. Default: $POWER.
  --event-limit COUNT        Capture log analyzer event limit. Default: $EVENT_LIMIT.
  --run-audit                Run the manifest-backed P-GREEN D6 audit after restore.
  --manifest FILE            D6 manifest for --run-audit. Default: $D6_MANIFEST_FILE.
  -h, --help                 Show this help.

Expected physical topology before the countdown:
  P-GREEN phone: directly connected to build-machine USB and visible as ADB.
  P-GREEN Cynthion CONTROL: build-machine.
  P-GREEN Cynthion TARGET A: Dell KB216 keyboard.
  P-GREEN Cynthion TARGET C: empty until capture_window=START.

Operator action during capture_window=START:
  1. Move P-GREEN from build-machine direct USB to Cynthion TARGET C using the
     one cable/adapter/timing variable named by --changed-variable.
     The wrapper must observe P-GREEN disappear from the direct build-machine
     USB path before a zero-packet capture is meaningful.
  2. If the phone wakes or prompts, leave stock Android running; do not flash or
     boot a custom image from this wrapper.
  3. Press a few Dell keyboard keys such as: asdfasdf
  4. Hold: a for about three seconds.

After capture_window=END:
  Move P-GREEN back to build-machine direct USB so this wrapper can confirm the
  pinned ADB serial returned.
EOF
}

die() {
    echo "ERROR: $*" >&2
    exit 1
}

validate_uint() {
    local name="$1"
    local value="$2"
    case "$value" in
        ''|*[!0-9]*)
            die "$name must be a non-negative integer"
            ;;
    esac
}

validate_label() {
    case "$1" in
        ''|*[!A-Za-z0-9._-]*)
            die "--label may contain only letters, digits, dot, underscore, and dash"
            ;;
    esac
}

remote_transport_snapshot() {
    ssh "$BUILD_HOST" 'adb devices -l; fastboot devices' 2>&1 || true
}

adb_has_p_green() {
    grep -q "^$P_GREEN_PHONE_SERIAL[[:space:]]\+device "
}

adb_line_for_p_green() {
    awk -v serial="$P_GREEN_PHONE_SERIAL" '$1 == serial && $2 == "device" { print; exit }'
}

fastboot_has_p_green() {
    awk -v serial="$P_GREEN_PHONE_SERIAL" '
        $1 == serial && $2 == "fastboot" { found=1 }
        END { exit found ? 0 : 1 }
    '
}

usb_path_from_adb_line() {
    sed -n 's/.* usb:\([^ ]*\).*/\1/p'
}

safe_usb_path() {
    case "$1" in
        ''|missing|*[!A-Za-z0-9._:-]*)
            return 1
            ;;
        *)
            return 0
            ;;
    esac
}

remote_usb_move_identity() {
    local usb_path="$1"
    if ! safe_usb_path "$usb_path"; then
        echo "usb:$usb_path sysfs=missing"
        return
    fi
    ssh "$BUILD_HOST" "
        p='/sys/bus/usb/devices/$usb_path'
        if [ ! -d \"\$p\" ]; then
            echo 'usb:$usb_path sysfs=missing'
            exit 0
        fi
        read_value() {
            [ -e \"\$p/\$1\" ] && tr -d '\r\n' < \"\$p/\$1\" || printf 'missing'
        }
        printf 'usb:%s sysfs=%s id=%s:%s manufacturer=%s product=%s serial=%s speed=%s' \
            '$usb_path' \
            \"\$p\" \
            \"\$(read_value idVendor)\" \
            \"\$(read_value idProduct)\" \
            \"\$(read_value manufacturer)\" \
            \"\$(read_value product)\" \
            \"\$(read_value serial)\" \
            \"\$(read_value speed)\"
        printf '\n'
    " 2>/dev/null | tr -d '\r' || true
}

extract_summary_field() {
    local field="$1"
    local path="$2"
    awk -v field="$field" '
        {
            for (i = 1; i <= NF; i++) {
                if ($i ~ "^" field "=") {
                    sub("^" field "=", "", $i)
                    print $i
                    exit
                }
            }
        }
    ' "$path" 2>/dev/null || true
}

extract_key_value() {
    local field="$1"
    local path="$2"
    awk -F= -v field="$field" '$1 == field { print substr($0, index($0, "=") + 1); exit }' "$path" 2>/dev/null || true
}

acquire_cynthion_lock() {
    mkdir -p "$(dirname "$LOCAL_LOCK_DIR")"
    if ! mkdir "$LOCAL_LOCK_DIR" 2>/dev/null; then
        owner="$(cat "$LOCAL_LOCK_DIR/owner" 2>/dev/null || true)"
        die "P-GREEN Cynthion local lock is already held at $LOCAL_LOCK_DIR ${owner:+($owner)}"
    fi
    {
        echo "pid=$$"
        echo "script=$(basename "$0")"
        echo "run_name=$RUN_NAME"
        echo "timestamp_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
    } > "$LOCAL_LOCK_DIR/owner"
    trap 'rm -rf "$LOCAL_LOCK_DIR"' EXIT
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
            [ "$#" -ge 2 ] || die "--duration needs a value"
            DURATION="$2"
            shift 2
            ;;
        --countdown)
            [ "$#" -ge 2 ] || die "--countdown needs a value"
            COUNTDOWN="$2"
            shift 2
            ;;
        --restore-timeout)
            [ "$#" -ge 2 ] || die "--restore-timeout needs a value"
            RESTORE_TIMEOUT="$2"
            shift 2
            ;;
        --label)
            [ "$#" -ge 2 ] || die "--label needs a value"
            LABEL="$2"
            shift 2
            ;;
        --changed-variable)
            [ "$#" -ge 2 ] || die "--changed-variable needs a value"
            CHANGED_VARIABLE="$2"
            shift 2
            ;;
        --confirm-topology)
            [ "$#" -ge 2 ] || die "--confirm-topology needs a value"
            TOPOLOGY_CONFIRM="$2"
            shift 2
            ;;
        --speed)
            [ "$#" -ge 2 ] || die "--speed needs a value"
            SPEED="$2"
            shift 2
            ;;
        --power)
            [ "$#" -ge 2 ] || die "--power needs a value"
            POWER="$2"
            shift 2
            ;;
        --event-limit)
            [ "$#" -ge 2 ] || die "--event-limit needs a value"
            EVENT_LIMIT="$2"
            shift 2
            ;;
        --run-audit)
            RUN_AUDIT=yes
            shift
            ;;
        --manifest)
            [ "$#" -ge 2 ] || die "--manifest needs a value"
            D6_MANIFEST_FILE="$2"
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

validate_uint "--duration" "$DURATION"
validate_uint "--countdown" "$COUNTDOWN"
validate_uint "--restore-timeout" "$RESTORE_TIMEOUT"
validate_uint "--event-limit" "$EVENT_LIMIT"
if [ "$DURATION" -le 0 ]; then
    die "--duration must be positive"
fi
if [ "$EVENT_LIMIT" -le 0 ]; then
    die "--event-limit must be positive"
fi
validate_label "$LABEL"

case "$SPEED" in
    auto|low|full|high) ;;
    *) die "--speed must be one of: auto, low, full, high" ;;
esac
case "$POWER" in
    preserve|target-c|control|aux|off) ;;
    *) die "--power must be one of: preserve, target-c, control, aux, off" ;;
esac
if [ "$RUN_AUDIT" = yes ] && [ ! -f "$D6_MANIFEST_FILE" ]; then
    die "D6 manifest not found: $D6_MANIFEST_FILE"
fi
if [ "$EXECUTE" = yes ] && [ "$TOPOLOGY_CONFIRM" != "$TOPOLOGY_CONFIRM_TOKEN" ]; then
    echo "ERROR: --execute requires --confirm-topology $TOPOLOGY_CONFIRM_TOKEN after the operator has confirmed the Diagnostic B topology" >&2
    echo "p_green_stock_android_cynthion_attach_ready=no"
    exit 2
fi

RUN_NAME="$TIMESTAMP-$LABEL"
LOCAL_RUN_DIR="$LOCAL_OUTPUT_ROOT/$RUN_NAME"
REMOTE_RUN_DIR="$REMOTE_OUTPUT_ROOT/$RUN_NAME"
REMOTE_PCAP="$REMOTE_RUN_DIR/$LABEL.pcap"
REMOTE_SUMMARY="$REMOTE_RUN_DIR/pcap-summary.txt"
CAPTURE_LOG="$LOCAL_RUN_DIR/capture.log"
SUMMARY_LOG="$LOCAL_RUN_DIR/pcap-summary.txt"
RUN_SUMMARY="$LOCAL_RUN_DIR/run-summary.txt"
CYNTHION_LIST_LOG="$LOCAL_RUN_DIR/cynthion-list.txt"
PRE_TRANSPORT_LOG="$LOCAL_RUN_DIR/pre-transport.txt"
CAPTURE_POLL_LOG="$LOCAL_RUN_DIR/capture-adb-poll.log"
RESTORE_POLL_LOG="$LOCAL_RUN_DIR/post-restore-poll.log"
POST_TRANSPORT_LOG="$LOCAL_RUN_DIR/post-restore-transport.txt"
AUDIT_LOG="$AUDIT_OUTPUT_ROOT/$TIMESTAMP-$LABEL-manifest-audit.txt"
LOCAL_LOCK_DIR="$LOCAL_OUTPUT_ROOT/.locks/p-green-cynthion-$P_GREEN_CYNTHION_SERIAL.lock"

acquire_cynthion_lock
mkdir -p "$LOCAL_RUN_DIR"

echo "p_green_stock_android_cynthion_attach_preflight=begin"
echo "run_name=$RUN_NAME"
echo "local_run_dir=$LOCAL_RUN_DIR"
echo "remote_run_dir=$REMOTE_RUN_DIR"
echo "remote_pcap=$REMOTE_PCAP"
echo "duration_s=$DURATION"
echo "speed=$SPEED"
echo "power=$POWER"
echo "execute=$EXECUTE"
echo "check_ready=$CHECK_READY"
echo "changed_variable=$CHANGED_VARIABLE"
echo "run_audit=$RUN_AUDIT"
echo "execute_confirm_required=$TOPOLOGY_CONFIRM_TOKEN"
echo "execute_confirmed=$([ "$TOPOLOGY_CONFIRM" = "$TOPOLOGY_CONFIRM_TOKEN" ] && echo yes || echo no)"

cynthion_list="$(ssh "$BUILD_HOST" \
    "source ~/expose-build/tools/cynthion-venv/bin/activate; python - list" \
    < "$REPO_ROOT/scripts/cynthion-run-selected.py")"
printf '%s\n' "$cynthion_list" | tee "$CYNTHION_LIST_LOG"
if ! printf '%s\n' "$cynthion_list" | grep -q "mode=analyzer .*serial=$P_GREEN_CYNTHION_SERIAL"; then
    die "P-GREEN Cynthion $P_GREEN_CYNTHION_SERIAL is not visible in analyzer mode"
fi

pre_transport="$(remote_transport_snapshot)"
printf '%s\n' "$pre_transport" | tee "$PRE_TRANSPORT_LOG"
pre_adb_line="$(printf '%s\n' "$pre_transport" | adb_line_for_p_green || true)"
pre_usb_path="$(printf '%s\n' "$pre_adb_line" | usb_path_from_adb_line || true)"
pre_usb_path="${pre_usb_path:-missing}"
pre_usb_move_identity="$(remote_usb_move_identity "$pre_usb_path")"
pre_usb_move_identity="${pre_usb_move_identity:-usb:$pre_usb_path sysfs=missing}"
if [ -z "$pre_adb_line" ]; then
    die "P-GREEN phone $P_GREEN_PHONE_SERIAL is not visible as build-machine ADB before capture"
fi
if printf '%s\n' "$pre_transport" | awk 'NF && $2 == "fastboot" { found=1 } END { exit found ? 0 : 1 }'; then
    die "unexpected fastboot transport visible before capture"
fi

echo "pre_adb_line=$pre_adb_line"
echo "pre_usb_path=$pre_usb_path"
echo "pre_usb_move_identity=$pre_usb_move_identity"
echo "p_green_stock_android_cynthion_attach_preflight=pass"

if [ "$CHECK_READY" = yes ]; then
    echo "p_green_stock_android_cynthion_attach_ready=yes"
    exit 0
fi

if [ "$EXECUTE" != yes ]; then
    echo "dry_run=yes"
    ssh "$BUILD_HOST" \
        "mkdir -p '$REMOTE_RUN_DIR'; source ~/expose-build/tools/cynthion-venv/bin/activate; python - capture --serial '$P_GREEN_CYNTHION_SERIAL' --duration '$DURATION' --speed '$SPEED' --power '$POWER' --event-limit '$EVENT_LIMIT' --output '$REMOTE_PCAP'" \
        < "$REPO_ROOT/scripts/cynthion-analyzer-headless-capture.py"
    echo "dry-run: no capture was started"
    echo "dry-run: operator should change exactly this variable next: $CHANGED_VARIABLE"
    exit 0
fi

ssh "$BUILD_HOST" "mkdir -p '$REMOTE_RUN_DIR'"

echo
echo "Operator action during the capture:"
echo "  changed_variable=$CHANGED_VARIABLE"
echo "  Direct P-GREEN cable identity: $pre_usb_move_identity"
echo "  At capture_window=START, unplug P-GREEN from direct build-machine USB and plug P-GREEN into Cynthion TARGET C."
echo "  Use only the named cable/adapter/timing variable for this attempt."
echo "  Press Dell keys such as asdfasdf, then hold a for about three seconds."
echo "  At capture_window=END, move P-GREEN back to build-machine USB."
echo

if [ "$COUNTDOWN" -gt 0 ]; then
    i="$COUNTDOWN"
    while [ "$i" -gt 0 ]; do
        echo "capture_starts_in=${i}s"
        sleep 1
        i=$((i - 1))
    done
fi

set +e
ssh "$BUILD_HOST" \
    "source ~/expose-build/tools/cynthion-venv/bin/activate; python - capture --serial '$P_GREEN_CYNTHION_SERIAL' --duration '$DURATION' --speed '$SPEED' --power '$POWER' --event-limit '$EVENT_LIMIT' --output '$REMOTE_PCAP' --execute" \
    < "$REPO_ROOT/scripts/cynthion-analyzer-headless-capture.py" \
    > "$CAPTURE_LOG" 2>&1 &
capture_pid=$!
set -e

sleep 1
echo "capture_window=START"
capture_deadline=$((SECONDS + DURATION))
capture_timeout=$((capture_deadline + 15))
capture_wait_timeout=no
: > "$CAPTURE_POLL_LOG"
saw_absent_after_start=no
saw_path_change_after_start=no
physical_transition_observed=no
last_capture_adb_line=missing
last_capture_usb_path=missing
next_direct_hint_elapsed=0
while kill -0 "$capture_pid" 2>/dev/null && [ "$SECONDS" -lt "$capture_timeout" ]; do
    remaining=$((capture_deadline - SECONDS))
    if [ "$remaining" -lt 0 ]; then
        remaining=0
    fi
    elapsed=$((DURATION - remaining))
    transport="$(remote_transport_snapshot)"
    adb_line="$(printf '%s\n' "$transport" | adb_line_for_p_green || true)"
    current_usb_path="$(printf '%s\n' "$adb_line" | usb_path_from_adb_line || true)"
    current_usb_path="${current_usb_path:-missing}"
    last_capture_adb_line="${adb_line:-missing}"
    last_capture_usb_path="$current_usb_path"
    {
        echo "poll_elapsed_s=$elapsed"
        printf '%s\n' "$transport"
        echo "adb_line=${adb_line:-missing}"
        echo "usb_path=$current_usb_path"
        echo
    } >> "$CAPTURE_POLL_LOG"
    if [ -z "$adb_line" ]; then
        if [ "$saw_absent_after_start" != yes ]; then
            echo "phone_host_poll_status=p_green_absent_from_direct_adb elapsed_s=$elapsed"
        fi
        saw_absent_after_start=yes
    elif [ "$current_usb_path" != "$pre_usb_path" ]; then
        echo "phone_host_poll_status=p_green_adb_path_changed elapsed_s=$elapsed usb_path=$current_usb_path"
        saw_path_change_after_start=yes
    elif [ "$elapsed" -ge "$next_direct_hint_elapsed" ]; then
        echo "phone_host_poll_status=still_direct_adb elapsed_s=$elapsed usb_path=$current_usb_path action=move_p_green_direct_data_cable_to_cynthion_target_c"
        next_direct_hint_elapsed=$((elapsed + 15))
    fi
    echo "capture_remaining_s=$remaining"
    sleep 5
done
if kill -0 "$capture_pid" 2>/dev/null && [ "$SECONDS" -ge "$capture_timeout" ]; then
    capture_wait_timeout=yes
    echo "capture_wait_timeout=yes"
    kill "$capture_pid" 2>/dev/null || true
fi

set +e
wait "$capture_pid"
capture_rc=$?
set -e
echo "capture_window=END"

summary_rc=0
ssh "$BUILD_HOST" \
    "python3 -s - '$REMOTE_PCAP' > '$REMOTE_SUMMARY'" \
    < "$REPO_ROOT/scripts/summarize-cynthion-usb2-pcap.py" || summary_rc=$?
if [ "$summary_rc" -eq 0 ]; then
    ssh "$BUILD_HOST" "cat '$REMOTE_SUMMARY'" > "$SUMMARY_LOG" || summary_rc=$?
fi

records="$(extract_summary_field records "$SUMMARY_LOG")"
pcap_duration="$(extract_summary_field duration_s "$SUMMARY_LOG")"
nonzero_data_payloads="$(extract_key_value nonzero_data_payloads "$SUMMARY_LOG")"
capture_log_first_event="$(awk '
    /^first_events:/ {
        if (getline line) {
            sub(/^[[:space:]]*[0-9]+ns[[:space:]]*/, "", line)
            print line
            exit
        }
    }
' "$CAPTURE_LOG" 2>/dev/null || true)"

records="${records:-missing}"
pcap_duration="${pcap_duration:-missing}"
nonzero_data_payloads="${nonzero_data_payloads:-missing}"
capture_log_first_event="${capture_log_first_event:-missing}"

if [ "$saw_absent_after_start" = yes ] || [ "$saw_path_change_after_start" = yes ]; then
    physical_transition_observed=yes
fi
if [ "$physical_transition_observed" = no ]; then
    phone_host_result=NO_PHYSICAL_TRANSITION_OBSERVED
else
    case "$records" in
        missing|0)
            phone_host_result=ZERO_PACKET_AFTER_PHONE_MOVE
            ;;
        *)
            phone_host_result=PHONE_HOST_BUS_TRAFFIC_CAPTURED
            ;;
    esac
fi

echo "restore_window=START"
echo "Move P-GREEN back to build-machine direct USB now."
: > "$RESTORE_POLL_LOG"
restore_result=timeout
restore_elapsed=0
while [ "$restore_elapsed" -le "$RESTORE_TIMEOUT" ]; do
    transport="$(remote_transport_snapshot)"
    {
        echo "poll_elapsed_s=$restore_elapsed"
        printf '%s\n' "$transport"
        echo
    } >> "$RESTORE_POLL_LOG"
    if printf '%s\n' "$transport" | adb_has_p_green; then
        restore_result=adb
        break
    fi
    if printf '%s\n' "$transport" | fastboot_has_p_green; then
        restore_result=fastboot
        break
    fi
    sleep 3
    restore_elapsed=$((restore_elapsed + 3))
done
printf '%s\n' "$transport" > "$POST_TRANSPORT_LOG"
echo "restore_window=END"
echo "restore_result=$restore_result"

audit_rc=not_run
audit_result=not_run
audit_pass_count=not_run
audit_gap_count=not_run
if [ "$RUN_AUDIT" = yes ]; then
    mkdir -p "$AUDIT_OUTPUT_ROOT"
    set +e
    "$REPO_ROOT/scripts/audit-p-green-d6-completion.sh" \
        --manifest "$D6_MANIFEST_FILE" > "$AUDIT_LOG" 2>&1
    audit_rc=$?
    set -e
    audit_result="$(extract_key_value audit_result "$AUDIT_LOG")"
    audit_pass_count="$(extract_key_value pass_count "$AUDIT_LOG")"
    audit_gap_count="$(extract_key_value gap_count "$AUDIT_LOG")"
    audit_result="${audit_result:-missing}"
    audit_pass_count="${audit_pass_count:-missing}"
    audit_gap_count="${audit_gap_count:-missing}"
fi

{
    echo "run_name=$RUN_NAME"
    echo "local_run_dir=$LOCAL_RUN_DIR"
    echo "remote_run_dir=$REMOTE_RUN_DIR"
    echo "remote_pcap=$REMOTE_PCAP"
    echo "remote_summary=$REMOTE_SUMMARY"
    echo "local_capture_log=$CAPTURE_LOG"
    echo "local_summary_log=$SUMMARY_LOG"
    echo "local_run_summary=$RUN_SUMMARY"
    echo "cynthion_list_log=$CYNTHION_LIST_LOG"
    echo "pre_transport_log=$PRE_TRANSPORT_LOG"
    echo "capture_poll_log=$CAPTURE_POLL_LOG"
    echo "post_restore_poll_log=$RESTORE_POLL_LOG"
    echo "post_transport_log=$POST_TRANSPORT_LOG"
    echo "duration_s=$DURATION"
    echo "speed=$SPEED"
    echo "power=$POWER"
    echo "event_limit=$EVENT_LIMIT"
    echo "changed_variable=$CHANGED_VARIABLE"
    echo "execute_confirm_required=$TOPOLOGY_CONFIRM_TOKEN"
    echo "execute_confirmed=$([ "$TOPOLOGY_CONFIRM" = "$TOPOLOGY_CONFIRM_TOKEN" ] && echo yes || echo no)"
    echo "pre_adb_line=$pre_adb_line"
    echo "pre_usb_path=$pre_usb_path"
    echo "pre_usb_move_identity=$pre_usb_move_identity"
    echo "saw_absent_after_start=$saw_absent_after_start"
    echo "saw_path_change_after_start=$saw_path_change_after_start"
    echo "physical_transition_observed=$physical_transition_observed"
    echo "last_capture_adb_line=$last_capture_adb_line"
    echo "last_capture_usb_path=$last_capture_usb_path"
    echo "capture_rc=$capture_rc"
    echo "capture_wait_timeout=$capture_wait_timeout"
    echo "summary_rc=$summary_rc"
    echo "records=$records"
    echo "pcap_duration_s=$pcap_duration"
    echo "nonzero_data_payloads=$nonzero_data_payloads"
    echo "capture_log_first_event=$capture_log_first_event"
    echo "phone_host_result=$phone_host_result"
    echo "restore_result=$restore_result"
    echo "restore_timeout_s=$RESTORE_TIMEOUT"
    echo "audit_log=$([ "$RUN_AUDIT" = yes ] && printf '%s' "$AUDIT_LOG" || printf 'not_run')"
    echo "audit_rc=$audit_rc"
    echo "audit_result=$audit_result"
    echo "audit_pass_count=$audit_pass_count"
    echo "audit_gap_count=$audit_gap_count"
} | tee "$RUN_SUMMARY"

echo "capture_log_tail:"
tail -30 "$CAPTURE_LOG" || true
if [ "$summary_rc" -eq 0 ]; then
    echo "pcap_summary:"
    cat "$SUMMARY_LOG"
else
    echo "pcap_summary=missing_or_failed"
fi
if [ "$RUN_AUDIT" = yes ]; then
    echo "d6_audit_tail:"
    tail -25 "$AUDIT_LOG" || true
fi

if [ "$capture_rc" -ne 0 ] || [ "$summary_rc" -ne 0 ] || [ "$restore_result" != adb ]; then
    exit 1
fi
if [ "$phone_host_result" = NO_PHYSICAL_TRANSITION_OBSERVED ]; then
    exit 1
fi
if [ "$RUN_AUDIT" = yes ] && [ "$audit_rc" != 0 ] && [ "$audit_rc" != 3 ]; then
    exit 1
fi
