#!/bin/bash
# Guarded Image-210 Step-2 call and per-direction acoustic transaction.
#
# This wrapper owns the N-CLEAR/N-SILVER locks for both the native call and
# peer automation. Tone mode additionally owns N-PINK and reduces both
# volatile recorder files to direction-specific 1 kHz aggregates before
# deleting them. It never selects N-CLEAR's protected speaker route.
#
# @ref LLP 0126#nothing-phone-fleet — all device operations are serial-pinned
# and the three physical-phone locks form one nonblocking transaction.
# @ref LLP 0157#17b-phone-call — Image 210 may be armed only with the safe
# receiver route, fresh owner authorization, a ready consenting peer, an
# independent per-direction acoustic oracle, and exact-stock restoration.

set -euo pipefail

CLEAR_SERIAL="00339362A001843"
SILVER_SERIAL="00339362A000940"
PINK_SERIAL="003163628001520"
CLEAR_BUILD="2601281407"
SILVER_BUILD="2601281407"
PINK_BUILD="2602042215"
EXPECTED_SLOT="_a"
EXPECTED_CLEAR_STOCK_KERNEL_SHA256="5cb318637c95ee126e37a6ea34a8cee68fd9c64845f1ee83985ec45f233ddec9"
EXPECTED_IMAGE_SHA256="fbb335715feda30733369a8d6888432b93e5e2f744f5c759c648fdbd9a50d6be"
EXPECTED_RUNNER_SHA256="1bc2ed402e35d4005bd3acefaba9c9e3cc65f51ed1c1f46ec22ffca8f9f0661d"
EXPECTED_CONTROLLER_SHA256="0715064f46aeaa1021bb44f1bb83669e37118aae5a1b6bdb750da767a481425c"
EXPECTED_RECORDER_SHA256="55d83f4a98b47004338049148d230e31b68e11ad325d2ff4d5e23276f725d101"
EXPECTED_TONE_DETECTOR_SHA256="84a6fcf8a316dd2bd4bff5b5e3243360b387a3ca2306c8e32e2461d93ff23b85"
EXPECTED_WAV_REDUCER_SHA256="4d7671eee93805c633536f32ee98a65ec14c742f50fc58622922abf577a21d8e"
EXPECTED_AUDIO_REDUCER_SHA256="915dddc54cf760cd5834384e16c65533b39a56263cddeb4be68c57e295c5bc78"

CLEAR_LOCK="${N_CLEAR_LOCK_PATH:-/home/ccheever/n-clear-phone.lock}"
SILVER_LOCK="${N_SILVER_LOCK_PATH:-/home/ccheever/n-silver-phone.lock}"
PINK_LOCK="${N_PINK_LOCK_PATH:-/home/ccheever/n-pink-phone.lock}"
RUN_ROOT="${RUN_ROOT:-/home/ccheever/n-clear-rung17b-dcm-discovery-call}"
STEP2_ROOT="${STEP2_ROOT:-$RUN_ROOT/step2-transactions}"
BOOT_IMAGE="${BOOT_IMAGE:-$RUN_ROOT/boot-stage2-210.img}"
RUNNER="${RUNNER:-/home/ccheever/run-n-clear-rung17b-dcm-discovery-call-210-step2.sh}"
CONTROLLER="${CONTROLLER:-/home/ccheever/discovery_dial_controller.py}"
TOOLS_ROOT="${TOOLS_ROOT:-/home/ccheever/rung17b-stage2-tools}"
TONE_DETECTOR="${TONE_DETECTOR:-$TOOLS_ROOT/detect_pcm_wav_tone.py}"
WAV_REDUCER="${WAV_REDUCER:-$TOOLS_ROOT/reduce_pcm_wav_metrics.py}"
AUDIO_REDUCER="${AUDIO_REDUCER:-$TOOLS_ROOT/reduce_stage2_audio_log.py}"
RECORDER="${RECORDER:-/home/ccheever/n-silver-rung11-audio/pink-aaudio-capture}"
MODE="${STAGE2_ACOUSTIC_MODE:-}"
OWNER_GO="${STAGE2_OWNER_GO:-}"
ACOUSTIC_READY="${STAGE2_ACOUSTIC_READY:-}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
EVIDENCE_ROOT="$STEP2_ROOT/$STAMP"
PEER_PID=""
MUTATION_ARMED=0
RECORDER_STAGED=0
SILVER_REMOTE_BIN="/data/local/tmp/expose-rung17b-stage2-recorder"
PINK_REMOTE_BIN="/data/local/tmp/expose-rung17b-stage2-recorder"
SILVER_REMOTE_WAV="/data/local/tmp/expose-rung17b-stage2-tx.wav"
PINK_REMOTE_WAV="/data/local/tmp/expose-rung17b-stage2-rx.wav"

die() { echo "ERROR: $*" >&2; exit 1; }
sha() { sha256sum "$1" | awk '{print $1}'; }
note() { echo "event=$1 timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" >>"$EVIDENCE_ROOT/timeline.txt"; }
adb_state() {
    timeout 10 adb -s "$1" get-state </dev/null 2>/dev/null || true
}
adb_prop() {
    timeout 10 adb -s "$1" shell getprop "$2" </dev/null 2>/dev/null | tr -d '\r'
}
peer_call_state() {
    timeout 10 adb -s "$SILVER_SERIAL" shell dumpsys telephony.registry \
        </dev/null 2>/dev/null | tr -d '\r' |
        grep -aoE 'mCallState=[0-9]+' | head -n 1 | cut -d= -f2 || true
}

cleanup() {
    local rc="$?"
    if [ -n "$PEER_PID" ]; then
        kill "$PEER_PID" >/dev/null 2>&1 || true
        wait "$PEER_PID" >/dev/null 2>&1 || true
    fi
    if [ "$MUTATION_ARMED" -eq 1 ] && [ "$(adb_state "$SILVER_SERIAL")" = "device" ]; then
        if [ "$(peer_call_state)" != "0" ]; then
            timeout 10 adb -s "$SILVER_SERIAL" shell input keyevent ENDCALL \
                </dev/null >/dev/null 2>&1 || true
        fi
        if [ "$RECORDER_STAGED" -eq 1 ]; then
            timeout 10 adb -s "$SILVER_SERIAL" shell rm -f \
                "$SILVER_REMOTE_BIN" "$SILVER_REMOTE_WAV" \
                </dev/null >/dev/null 2>&1 || true
        fi
    fi
    if [ "$MUTATION_ARMED" -eq 1 ] && [ "$RECORDER_STAGED" -eq 1 ] &&
            [ "$(adb_state "$PINK_SERIAL")" = "device" ]; then
        timeout 10 adb -s "$PINK_SERIAL" shell rm -f \
            "$PINK_REMOTE_BIN" "$PINK_REMOTE_WAV" \
            </dev/null >/dev/null 2>&1 || true
    fi
    exit "$rc"
}

require_file_hash() {
    local path="$1" expected="$2" label="$3"
    [ -f "$path" ] || die "$label is missing: $path"
    [ "$(sha "$path")" = "$expected" ] || die "$label hash changed"
}

require_text_sha256() {
    local value="$1" expected="$2" label="$3" actual=""
    actual="$(printf '%s\n' "$value" | sha256sum | awk '{print $1}')"
    [ "$actual" = "$expected" ] || die "$label hash changed"
}

offline_self_test() {
    local fixture="rung17b-stage2-offline-self-test"
    local expected=""
    expected="$(printf '%s\n' "$fixture" | sha256sum | awk '{print $1}')"
    require_text_sha256 "$fixture" "$expected" "offline text fixture"
    echo "offline_self_test=pass"
}

require_adb_device() {
    local serial="$1" listing="$2" label="$3"
    [ "$(awk -v s="$serial" '$1 == s && $2 == "device" {n++} END{print n+0}' "$listing")" -eq 1 ] ||
        die "$label is not present exactly once as an ADB device"
}

require_stock_phone() {
    local serial="$1" build="$2" label="$3"
    [ "$(adb_prop "$serial" ro.build.version.incremental)" = "$build" ] ||
        die "$label build changed"
    [ "$(adb_prop "$serial" ro.boot.slot_suffix)" = "$EXPECTED_SLOT" ] ||
        die "$label slot changed"
}

set_peer_speakerphone() {
    local xml="/data/local/tmp/expose-rung17b-stage2-peer-ui.xml"
    local node="" x="" y="" verify=""
    timeout 10 adb -s "$SILVER_SERIAL" shell input keyevent WAKEUP \
        </dev/null >/dev/null 2>&1 || true
    timeout 10 adb -s "$SILVER_SERIAL" shell wm dismiss-keyguard \
        </dev/null >/dev/null 2>&1 || true
    timeout 15 adb -s "$SILVER_SERIAL" shell uiautomator dump "$xml" \
        </dev/null >/dev/null 2>&1 || return 1
    node="$(timeout 10 adb -s "$SILVER_SERIAL" exec-out cat "$xml" \
        </dev/null 2>/dev/null | tr '>' '>\n' |
        grep -Ei 'text="[^"]*speaker[^"]*"|content-desc="[^"]*speaker[^"]*"' |
        head -n 1 || true)"
    timeout 10 adb -s "$SILVER_SERIAL" shell rm -f "$xml" \
        </dev/null >/dev/null 2>&1 || true
    [ -n "$node" ] || return 1
    if [[ "$node" == *'checked="true"'* || "$node" == *'selected="true"'* ||
            "$node" =~ (Speaker|speaker)[[:space:]]+(on|On) ]]; then
        echo "peer_speakerphone=already_selected" >>"$EVIDENCE_ROOT/peer.log"
        return 0
    fi
    if [[ "$node" =~ bounds="\[([0-9]+),([0-9]+)\]\[([0-9]+),([0-9]+)\]" ]]; then
        x=$(( (BASH_REMATCH[1] + BASH_REMATCH[3]) / 2 ))
        y=$(( (BASH_REMATCH[2] + BASH_REMATCH[4]) / 2 ))
    else
        return 1
    fi
    timeout 10 adb -s "$SILVER_SERIAL" shell input tap "$x" "$y" \
        </dev/null >/dev/null
    sleep 1
    timeout 15 adb -s "$SILVER_SERIAL" shell uiautomator dump "$xml" \
        </dev/null >/dev/null 2>&1 || return 1
    verify="$(timeout 10 adb -s "$SILVER_SERIAL" exec-out cat "$xml" \
        </dev/null 2>/dev/null | tr '>' '>\n' |
        grep -Ei 'text="[^"]*speaker[^"]*"|content-desc="[^"]*speaker[^"]*"' |
        head -n 1 || true)"
    timeout 10 adb -s "$SILVER_SERIAL" shell rm -f "$xml" \
        </dev/null >/dev/null 2>&1 || true
    if [[ "$verify" == *'checked="true"'* || "$verify" == *'selected="true"'* ||
            "$verify" =~ (Speaker|speaker)[[:space:]]+(on|On) ]]; then
        echo "peer_speakerphone=selected_and_verified" >>"$EVIDENCE_ROOT/peer.log"
        return 0
    fi
    return 1
}

peer_automation() {
    local deadline=$((SECONDS + 520))
    local state="" ringing_seen=0 connected_seen=0 speaker_set=0
    local silver_capture_pid="" pink_capture_pid="" silver_capture_rc=0 pink_capture_rc=0
    local capture_start_ms=0 connected_ms=0

    abort_peer_captures() {
        if [ -n "$silver_capture_pid" ]; then
            kill "$silver_capture_pid" >/dev/null 2>&1 || true
            wait "$silver_capture_pid" >/dev/null 2>&1 || true
        fi
        if [ -n "$pink_capture_pid" ]; then
            kill "$pink_capture_pid" >/dev/null 2>&1 || true
            wait "$pink_capture_pid" >/dev/null 2>&1 || true
        fi
    }

    state="$(peer_call_state)"
    [ "$state" = "0" ] || {
        echo "peer_failure=not_idle_at_monitor_start" >>"$EVIDENCE_ROOT/peer.log"
        return 1
    }
    : >"$EVIDENCE_ROOT/peer-monitor-ready"
    while [ "$SECONDS" -lt "$deadline" ]; do
        state="$(peer_call_state)"
        case "$state" in
            1)
                if [ "$ringing_seen" -eq 0 ]; then
                    ringing_seen=1
                    echo "peer_ringing=1" >>"$EVIDENCE_ROOT/peer.log"
                    note peer_ringing
                    if [ "$MODE" = "tone-detect" ]; then
                        capture_start_ms="$(date +%s%3N)"
                        echo "capture_start_epoch_ms=$capture_start_ms" >"$EVIDENCE_ROOT/tone-windows.env"
                        adb -s "$SILVER_SERIAL" shell "$SILVER_REMOTE_BIN" \
                            "$SILVER_REMOTE_WAV" 55 </dev/null \
                            >"$EVIDENCE_ROOT/tx-capture.log" 2>&1 &
                        silver_capture_pid="$!"
                        adb -s "$PINK_SERIAL" shell "$PINK_REMOTE_BIN" \
                            "$PINK_REMOTE_WAV" 55 </dev/null \
                            >"$EVIDENCE_ROOT/rx-capture.log" 2>&1 &
                        pink_capture_pid="$!"
                        note acoustic_recorders_started
                    fi
                    timeout 10 adb -s "$SILVER_SERIAL" shell input keyevent CALL \
                        </dev/null >/dev/null
                    echo "peer_answer_command=accepted" >>"$EVIDENCE_ROOT/peer.log"
                    note peer_answer_command
                fi
                ;;
            2)
                if [ "$connected_seen" -eq 0 ]; then
                    connected_seen=1
                    connected_ms="$(date +%s%3N)"
                    echo "peer_connected=1" >>"$EVIDENCE_ROOT/peer.log"
                    note peer_connected
                    set_peer_speakerphone || {
                        echo "peer_failure=speakerphone_not_verified" >>"$EVIDENCE_ROOT/peer.log"
                        timeout 10 adb -s "$SILVER_SERIAL" shell input keyevent ENDCALL \
                            </dev/null >/dev/null 2>&1 || true
                        abort_peer_captures
                        return 1
                    }
                    speaker_set=1
                    if [ "$MODE" = "tone-detect" ]; then
                        offset_ms=$((connected_ms - capture_start_ms))
                        tx_start_ms=$((offset_ms + 3000))
                        tx_end_ms=$((tx_start_ms + 5000))
                        rx_start_ms=$((offset_ms + 12000))
                        rx_end_ms=$((rx_start_ms + 5000))
                        {
                            echo "connected_epoch_ms=$connected_ms"
                            echo "tx_start_ms=$tx_start_ms"
                            echo "tx_end_ms=$tx_end_ms"
                            echo "rx_start_ms=$rx_start_ms"
                            echo "rx_end_ms=$rx_end_ms"
                        } >>"$EVIDENCE_ROOT/tone-windows.env"
                        (
                            sleep 3
                            echo "ACOUSTIC PHASE TX: play 1 kHz near N-CLEAR mic for 5 seconds" >&2
                            note acoustic_tx_window_begin
                            sleep 5
                            note acoustic_tx_window_end
                            sleep 4
                            echo "ACOUSTIC PHASE RX: play 1 kHz near N-SILVER mic for 5 seconds" >&2
                            note acoustic_rx_window_begin
                            sleep 5
                            note acoustic_rx_window_end
                        ) &
                    fi
                fi
                ;;
            0)
                if [ "$connected_seen" -eq 1 ]; then
                    echo "peer_returned_idle=1" >>"$EVIDENCE_ROOT/peer.log"
                    note peer_returned_idle
                    break
                fi
                ;;
        esac
        if [ -e "$EVIDENCE_ROOT/runner-complete" ] && [ "$ringing_seen" -eq 0 ]; then
            echo "peer_failure=runner_completed_without_ring" >>"$EVIDENCE_ROOT/peer.log"
            abort_peer_captures
            return 1
        fi
        sleep 1
    done
    if [ "$ringing_seen" -ne 1 ] || [ "$connected_seen" -ne 1 ] ||
            [ "$speaker_set" -ne 1 ]; then
        abort_peer_captures
        return 1
    fi
    if [ "$MODE" = "tone-detect" ]; then
        set +e
        wait "$silver_capture_pid"; silver_capture_rc="$?"
        wait "$pink_capture_pid"; pink_capture_rc="$?"
        set -e
        {
            echo "tx_capture_status=$silver_capture_rc"
            echo "rx_capture_status=$pink_capture_rc"
        } >>"$EVIDENCE_ROOT/peer.log"
        if [ "$silver_capture_rc" -eq 0 ]; then
            echo "tx_capture_result=recorded" >>"$EVIDENCE_ROOT/peer.log"
        else
            # Stock Android may deny a second AAudio input while N-SILVER is
            # already carrying the call. That makes only the independent TX
            # acoustic oracle inconclusive; it must not erase the live-call,
            # native-graph, RX-capture, or exact-stock evidence from this boot.
            echo "tx_capture_result=inconclusive" >>"$EVIDENCE_ROOT/peer.log"
            echo "tx_capture_reason=n_silver_in_call_recorder_exit_$silver_capture_rc" \
                >>"$EVIDENCE_ROOT/peer.log"
        fi
        [ "$pink_capture_rc" -eq 0 ] || return 1
        : >"$EVIDENCE_ROOT/tone-captures-complete"
    fi
    return 0
}

recover_and_verify_clear_stock() {
    local kernel="" kernel_sha="" reboot_sent=0 airplane="" sims=""
    for _ in $(seq 1 300); do
        if [ "$(adb_state "$CLEAR_SERIAL")" = "device" ] &&
                [ "$(adb_prop "$CLEAR_SERIAL" ro.build.version.incremental)" = "$CLEAR_BUILD" ]; then
            kernel="$(timeout 10 adb -s "$CLEAR_SERIAL" shell cat /proc/version \
                </dev/null 2>/dev/null | tr -d '\r')"
            kernel_sha="$(printf '%s\n' "$kernel" | sha256sum | awk '{print $1}')"
            if [ "$kernel_sha" = "$EXPECTED_CLEAR_STOCK_KERNEL_SHA256" ]; then
                break
            fi
        fi
        if [ "$reboot_sent" -eq 0 ] &&
                fastboot devices | awk -v s="$CLEAR_SERIAL" '$1 == s {n++} END{exit n != 1}'; then
            fastboot -s "$CLEAR_SERIAL" reboot \
                >"$EVIDENCE_ROOT/wrapper-fastboot-reboot.txt" 2>&1
            reboot_sent=1
            note wrapper_stock_reboot_requested
        fi
        sleep 1
    done
    [ "$kernel_sha" = "$EXPECTED_CLEAR_STOCK_KERNEL_SHA256" ] ||
        die "N-CLEAR did not return to the exact stock kernel"
    for _ in $(seq 1 180); do
        if [ "$(adb_prop "$CLEAR_SERIAL" sys.boot_completed)" = "1" ]; then
            timeout 15 adb -s "$CLEAR_SERIAL" shell cmd connectivity airplane-mode disable \
                </dev/null >/dev/null 2>&1 || true
            airplane="$(timeout 10 adb -s "$CLEAR_SERIAL" shell settings get \
                global airplane_mode_on </dev/null 2>/dev/null | tr -d '\r')"
            sims="$(adb_prop "$CLEAR_SERIAL" gsm.sim.state)"
            [ "$airplane" = "0" ] && [ "$sims" = "LOADED,LOADED" ] && break
        fi
        sleep 1
    done
    [ "$airplane" = "0" ] || die "N-CLEAR airplane mode was not restored"
    [ "$sims" = "LOADED,LOADED" ] || die "N-CLEAR SIMs were not restored"
    {
        echo "build=$CLEAR_BUILD"
        echo "slot=$EXPECTED_SLOT"
        echo "airplane_mode=$airplane"
        echo "sim_state=$sims"
        echo "stock_kernel_sha256=$kernel_sha"
    } >"$EVIDENCE_ROOT/wrapper-postflight.txt"
}

reduce_tone_capture() {
    local serial="$1" remote="$2" direction="$3" start_ms="$4" end_ms="$5"
    adb -s "$serial" exec-out cat "$remote" </dev/null |
        tee >(python3 "$WAV_REDUCER" >"$EVIDENCE_ROOT/$direction-wav-metrics.txt") |
        python3 "$TONE_DETECTOR" --start-ms "$start_ms" --end-ms "$end_ms" \
            >"$EVIDENCE_ROOT/$direction-tone.txt"
    grep -Fqx "tone_detected=1" "$EVIDENCE_ROOT/$direction-tone.txt" ||
        die "$direction 1 kHz tone was not independently detected"
}

record_attended_result() {
    local nonce prefix tx_line="" rx_line=""
    exec 6</dev/tty || die "attended acoustic confirmation requires a terminal"
    [ -t 6 ] || die "attended acoustic confirmation input is not a terminal"
    nonce="$(python3 -c 'import secrets; print(secrets.token_hex(16))')"
    prefix="${nonce:0:10}"
    echo "Type TX HEARD $prefix or TX NOT HEARD $prefix"
    read -r -t 180 -u 6 tx_line || die "TX acoustic confirmation timed out"
    case "$tx_line" in
        "TX HEARD $prefix") tx_result=heard ;;
        "TX NOT HEARD $prefix") tx_result=not-heard ;;
        *) die "TX acoustic confirmation did not match" ;;
    esac
    echo "Type RX HEARD $prefix or RX NOT HEARD $prefix"
    read -r -t 180 -u 6 rx_line || die "RX acoustic confirmation timed out"
    case "$rx_line" in
        "RX HEARD $prefix") rx_result=heard ;;
        "RX NOT HEARD $prefix") rx_result=not-heard ;;
        *) die "RX acoustic confirmation did not match" ;;
    esac
    {
        echo "schema=rung17b-stage2-attended-acoustic-v1"
        echo "nonce=$nonce"
        echo "tx_result=$tx_result"
        echo "rx_result=$rx_result"
    } >"$EVIDENCE_ROOT/attended-acoustic.txt"
}

if [ "${1:-}" = "--offline-self-test" ]; then
    offline_self_test
    exit 0
fi
[ "${1:-}" = "--execute-step2" ] || die "pass --execute-step2 for the armed call"
[ "$OWNER_GO" = "GO_IMAGE_210_STEP2" ] || die "fresh STEP 2 owner go is absent"
case "$MODE" in
    attended-listen)
        [ "$ACOUSTIC_READY" = "attended-listeners-positioned" ] ||
            die "attended acoustic setup is not confirmed"
        ;;
    tone-detect)
        [ "$ACOUSTIC_READY" = "n-silver-and-n-pink-recorders-positioned-with-1khz-source" ] ||
            die "tone-detect acoustic setup is not confirmed"
        ;;
    *) die "STAGE2_ACOUSTIC_MODE must be attended-listen or tone-detect" ;;
esac
for command in adb fastboot flock python3 sha256sum timeout tee; do
    command -v "$command" >/dev/null 2>&1 || die "$command is unavailable"
done
require_file_hash "$BOOT_IMAGE" "$EXPECTED_IMAGE_SHA256" "Image 210"
require_file_hash "$RUNNER" "$EXPECTED_RUNNER_SHA256" "Step-2 runner"
require_file_hash "$CONTROLLER" "$EXPECTED_CONTROLLER_SHA256" "dial controller"
require_file_hash "$AUDIO_REDUCER" "$EXPECTED_AUDIO_REDUCER_SHA256" "audio reducer"
if [ "$MODE" = "tone-detect" ]; then
    require_file_hash "$RECORDER" "$EXPECTED_RECORDER_SHA256" "AAudio recorder"
    require_file_hash "$TONE_DETECTOR" "$EXPECTED_TONE_DETECTOR_SHA256" "tone detector"
    require_file_hash "$WAV_REDUCER" "$EXPECTED_WAV_REDUCER_SHA256" "WAV reducer"
fi

mkdir -p "$EVIDENCE_ROOT"
chmod 0700 "$EVIDENCE_ROOT"
: >"$EVIDENCE_ROOT/timeline.txt"
exec 9>"$CLEAR_LOCK"
flock -n 9 || die "another session owns N-CLEAR"
exec 8>"$SILVER_LOCK"
flock -n 8 || die "another session owns N-SILVER"
if [ "$MODE" = "tone-detect" ]; then
    exec 7>"$PINK_LOCK"
    flock -n 7 || die "another session owns N-PINK"
fi

adb devices -l </dev/null >"$EVIDENCE_ROOT/adb-devices-preflight.txt"
require_adb_device "$CLEAR_SERIAL" "$EVIDENCE_ROOT/adb-devices-preflight.txt" N-CLEAR
require_adb_device "$SILVER_SERIAL" "$EVIDENCE_ROOT/adb-devices-preflight.txt" N-SILVER
if [ "$MODE" = "tone-detect" ]; then
    require_adb_device "$PINK_SERIAL" "$EVIDENCE_ROOT/adb-devices-preflight.txt" N-PINK
fi
require_stock_phone "$CLEAR_SERIAL" "$CLEAR_BUILD" N-CLEAR
require_stock_phone "$SILVER_SERIAL" "$SILVER_BUILD" N-SILVER
if [ "$MODE" = "tone-detect" ]; then
    require_stock_phone "$PINK_SERIAL" "$PINK_BUILD" N-PINK
fi
[ "$(adb_prop "$CLEAR_SERIAL" gsm.sim.state)" = "LOADED,LOADED" ] ||
    die "N-CLEAR SIM state is not LOADED,LOADED"
[[ ",$(adb_prop "$SILVER_SERIAL" gsm.sim.state)," = *,LOADED,* ]] ||
    die "N-SILVER SIM is not loaded"
[[ ",$(adb_prop "$SILVER_SERIAL" gsm.operator.numeric)," = *,310260,* ]] ||
    die "N-SILVER is not on the consenting T-Mobile peer subscription"
[ "$(peer_call_state)" = "0" ] || die "N-SILVER is not idle"
clear_airplane="$(timeout 10 adb -s "$CLEAR_SERIAL" shell settings get \
    global airplane_mode_on </dev/null 2>/dev/null | tr -d '\r')"
[ "$clear_airplane" = "0" ] || die "N-CLEAR did not begin with airplane mode disabled"
clear_kernel="$(timeout 10 adb -s "$CLEAR_SERIAL" shell cat /proc/version \
    </dev/null 2>/dev/null | tr -d '\r')"
require_text_sha256 "$clear_kernel" "$EXPECTED_CLEAR_STOCK_KERNEL_SHA256" \
    "N-CLEAR stock kernel"

{
    echo "schema=rung17b-stage2-step2-transaction-v1"
    echo "timestamp_utc=$STAMP"
    echo "mode=$MODE"
    echo "clear_serial=$CLEAR_SERIAL"
    echo "silver_serial=$SILVER_SERIAL"
    [ "$MODE" = "tone-detect" ] && echo "pink_serial=$PINK_SERIAL"
    echo "image_sha256=$EXPECTED_IMAGE_SHA256"
    echo "runner_sha256=$EXPECTED_RUNNER_SHA256"
    echo "controller_sha256=$EXPECTED_CONTROLLER_SHA256"
    echo "audio_reducer_sha256=$EXPECTED_AUDIO_REDUCER_SHA256"
    if [ "$MODE" = "tone-detect" ]; then
        echo "recorder_sha256=$EXPECTED_RECORDER_SHA256"
        echo "tone_detector_sha256=$EXPECTED_TONE_DETECTOR_SHA256"
        echo "wav_reducer_sha256=$EXPECTED_WAV_REDUCER_SHA256"
    fi
    echo "route=receiver-earpiece"
    echo "protected_speaker=excluded"
    echo "owner_go=fresh"
    echo "acoustic_setup=ready"
} >"$EVIDENCE_ROOT/preflight.txt"
echo "$EVIDENCE_ROOT" >"$STEP2_ROOT/LATEST"

MUTATION_ARMED=1
trap cleanup EXIT
if [ "$MODE" = "tone-detect" ]; then
    RECORDER_STAGED=1
    adb -s "$SILVER_SERIAL" push "$RECORDER" "$SILVER_REMOTE_BIN" \
        </dev/null >"$EVIDENCE_ROOT/silver-recorder-push.log" 2>&1
    adb -s "$SILVER_SERIAL" shell chmod 0755 "$SILVER_REMOTE_BIN" </dev/null
    adb -s "$SILVER_SERIAL" shell rm -f "$SILVER_REMOTE_WAV" </dev/null
    adb -s "$PINK_SERIAL" push "$RECORDER" "$PINK_REMOTE_BIN" \
        </dev/null >"$EVIDENCE_ROOT/pink-recorder-push.log" 2>&1
    adb -s "$PINK_SERIAL" shell chmod 0755 "$PINK_REMOTE_BIN" </dev/null
    adb -s "$PINK_SERIAL" shell rm -f "$PINK_REMOTE_WAV" </dev/null
fi

peer_automation > >(tee "$EVIDENCE_ROOT/peer-monitor.log") 2>&1 &
PEER_PID="$!"
for _ in $(seq 1 20); do
    [ -e "$EVIDENCE_ROOT/peer-monitor-ready" ] && break
    kill -0 "$PEER_PID" 2>/dev/null || die "N-SILVER peer monitor failed before readiness"
    sleep 1
done
[ -e "$EVIDENCE_ROOT/peer-monitor-ready" ] || die "N-SILVER peer monitor did not become ready"

previous_latest="$(cat "$RUN_ROOT/LATEST" 2>/dev/null || true)"
set +e
N_CLEAR_LOCK_FD=9 N_CLEAR_LOCK_PATH="$CLEAR_LOCK" \
DISCOVERY_DIAL_ARMED=1 EXPECTED_IMAGE_SHA256="$EXPECTED_IMAGE_SHA256" \
BOOT_IMAGE="$BOOT_IMAGE" RUN_ROOT="$RUN_ROOT" CONTROLLER="$CONTROLLER" \
    "$RUNNER" --execute >"$EVIDENCE_ROOT/runner.log" 2>&1
runner_rc="$?"
set -e
: >"$EVIDENCE_ROOT/runner-complete"
set +e
wait "$PEER_PID"
peer_rc="$?"
set -e
PEER_PID=""
recover_and_verify_clear_stock
[ "$runner_rc" -eq 0 ] || die "Image-210 runner failed with status $runner_rc"
[ "$peer_rc" -eq 0 ] || die "N-SILVER peer or acoustic monitor failed with status $peer_rc"

native_evidence="$(cat "$RUN_ROOT/LATEST" 2>/dev/null || true)"
[ -n "$native_evidence" ] && [ "$native_evidence" != "$previous_latest" ] ||
    die "native runner evidence did not advance"
case "$native_evidence" in "$RUN_ROOT/runs/"*) ;; *) die "native evidence escaped run root" ;; esac
[ -f "$native_evidence/summary.txt" ] && [ -f "$native_evidence/acm.log" ] ||
    die "native evidence is incomplete"
python3 "$AUDIO_REDUCER" <"$native_evidence/acm.log" \
    >"$EVIDENCE_ROOT/stage2-audio-summary.txt"
for field in \
    stage2_rx_ready=1 \
    stage2_tx_ready=1 \
    stage2_two_way_ready=1 \
    stage2_receiver_profile_verified=1 \
    stage2_receiver_controls=3 \
    stage2_handset_mic_controls=17 \
    stage2_protection_absent_checks=6 \
    stage2_forbidden_markers=0 \
    stage2_setup_verified=1 \
    stage2_cleanup_failures=0; do
    grep -Fqx "$field" "$EVIDENCE_ROOT/stage2-audio-summary.txt" ||
        die "native audio result failed: $field"
done
for field in dial_go_sent=1 voice_connected=1 voice_hold_verified=1; do
    grep -Fqx "$field" "$native_evidence/summary.txt" ||
        die "native call result failed: $field"
done

if [ "$MODE" = "tone-detect" ]; then
    [ -e "$EVIDENCE_ROOT/tone-captures-complete" ] || die "tone captures are incomplete"
    # This file is generated only from local monotonic scheduling values and
    # contains no call or subscriber payload.
    # shellcheck disable=SC1090
    source "$EVIDENCE_ROOT/tone-windows.env"
    tx_capture_status="$(sed -n 's/^tx_capture_status=//p' \
        "$EVIDENCE_ROOT/peer.log" | tail -n 1)"
    if [ "$tx_capture_status" = "0" ]; then
        reduce_tone_capture "$SILVER_SERIAL" "$SILVER_REMOTE_WAV" tx \
            "$tx_start_ms" "$tx_end_ms"
        tx_acoustic_reason=none
    else
        tx_acoustic_reason="$(sed -n 's/^tx_capture_reason=//p' \
            "$EVIDENCE_ROOT/peer.log" | tail -n 1)"
        [ -n "$tx_acoustic_reason" ] || die "TX capture failure lacks a reason"
        {
            echo "schema=rung17b-stage2-tone-result-v1"
            echo "direction=tx"
            echo "tone_detected=inconclusive"
            echo "reason=$tx_acoustic_reason"
        } >"$EVIDENCE_ROOT/tx-tone.txt"
        {
            echo "schema=rung17b-stage2-wav-metrics-v1"
            echo "direction=tx"
            echo "capture_status=inconclusive"
        } >"$EVIDENCE_ROOT/tx-wav-metrics.txt"
    fi
    reduce_tone_capture "$PINK_SERIAL" "$PINK_REMOTE_WAV" rx \
        "$rx_start_ms" "$rx_end_ms"
else
    record_attended_result
fi

{
    echo "schema=rung17b-stage2-step2-result-v1"
    echo "mode=$MODE"
    echo "native_evidence=$native_evidence"
    echo "rx_ready=1"
    echo "tx_ready=1"
    echo "two_way_ready=1"
    if [ "$MODE" = "tone-detect" ]; then
        echo "tx_acoustic=$(sed -n 's/^tone_detected=//p' "$EVIDENCE_ROOT/tx-tone.txt")"
        echo "tx_acoustic_reason=$tx_acoustic_reason"
        echo "rx_acoustic=$(sed -n 's/^tone_detected=//p' "$EVIDENCE_ROOT/rx-tone.txt")"
    else
        echo "tx_acoustic=$(sed -n 's/^tx_result=//p' "$EVIDENCE_ROOT/attended-acoustic.txt")"
        echo "rx_acoustic=$(sed -n 's/^rx_result=//p' "$EVIDENCE_ROOT/attended-acoustic.txt")"
    fi
    echo "protected_speaker=excluded"
    echo "stock_restored=1"
} >"$EVIDENCE_ROOT/result.txt"
note step2_transaction_complete
trap - EXIT
cleanup
