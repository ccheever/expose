#!/bin/bash
# Expose OS - N-SILVER Rung 10 real system-freeze, phone-self-disconnect cycle.
#
# @ref LLP 0126#nothing-phone-fleet — every phone command is pinned to
# N-SILVER's immutable serial and all N-SILVER runners share one lock.
# @ref LLP 0157#10-suspend-and-wake — Linux device PM owns the bounded display
# off/resume interval while Exact state stays resident. Nobody touches the
# cable: the phone drops its own dwc3-msm USB session (mode=none) so the vendor
# PM prepare hook admits freeze, rtc0 wakes it, the phone restores the session
# (mode=peripheral), and this host re-enumerates the same pinned ACM function
# and sends the serial-bound token. Software-only mode is unattended and earns
# no rung credit; attended mode adds the owner's visual/touch observations.

set -euo pipefail

SERIAL="00339362A000940"
EXPECTED_PRODUCT="FroggerPro"
EXPECTED_BUILD="2601281407"
EXPECTED_FINGERPRINT="Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys"
EXPECTED_SLOT="_a"
EXPECTED_USB_DEVPATH="usb:3-2"
EXPECTED_IMAGE_SHA256="23018bb0521a4d0e04b7cf7e202f8a9e440e6bea5c8480e156ce3d65a99f06ce"
RUN_ROOT="${RUN_ROOT:-/home/ccheever/n-silver-rung10-system-freeze-self-disconnect-331}"
BOOT_IMAGE="${BOOT_IMAGE:-$RUN_ROOT/boot.img}"
LOCK_PATH="${N_SILVER_LOCK_PATH:-/home/ccheever/n-silver-phone.lock}"
STAMP=""
EVIDENCE_ROOT=""
ACM_PID=""
CONTROL_PID=""

die() {
    echo "ERROR: $*" >&2
    exit 1
}

cleanup() {
    if [ -n "$CONTROL_PID" ]; then
        kill "$CONTROL_PID" 2>/dev/null || true
        wait "$CONTROL_PID" 2>/dev/null || true
    fi
    if [ -n "$ACM_PID" ]; then
        kill "$ACM_PID" 2>/dev/null || true
        wait "$ACM_PID" 2>/dev/null || true
    fi
}
trap cleanup EXIT

case "${1:-}" in
    --execute-attended) RUN_MODE="attended" ;;
    --execute-software-only) RUN_MODE="software-only" ;;
    *) die "pass --execute-software-only or --execute-attended" ;;
esac

command -v adb >/dev/null 2>&1 || die "adb is unavailable"
command -v fastboot >/dev/null 2>&1 || die "fastboot is unavailable"
command -v flock >/dev/null 2>&1 || die "flock is unavailable"
command -v timeout >/dev/null 2>&1 || die "timeout is unavailable"
[ -f "$BOOT_IMAGE" ] || die "boot image is missing: $BOOT_IMAGE"
[ "$(sha256sum "$BOOT_IMAGE" | awk '{ print $1 }')" = "$EXPECTED_IMAGE_SHA256" ] ||
    die "boot image SHA-256 is not the reviewed rung-10 artifact"

probe_exact_stock() {
    [ -e /sys/bus/usb/devices/3-2 ] &&
        [ "$(timeout 5 adb -s "$SERIAL" get-state 2>/dev/null || true)" = device ] &&
        [ "$(timeout 5 adb -s "$SERIAL" get-devpath 2>/dev/null | tr -d '\r\n' || true)" = "$EXPECTED_USB_DEVPATH" ] &&
        [ "$(timeout 5 adb -s "$SERIAL" shell getprop ro.product.device 2>/dev/null | tr -d '\r\n' || true)" = "$EXPECTED_PRODUCT" ] &&
        [ "$(timeout 5 adb -s "$SERIAL" shell getprop ro.build.version.incremental 2>/dev/null | tr -d '\r\n' || true)" = "$EXPECTED_BUILD" ] &&
        [ "$(timeout 5 adb -s "$SERIAL" shell getprop ro.build.fingerprint 2>/dev/null | tr -d '\r\n' || true)" = "$EXPECTED_FINGERPRINT" ] &&
        [ "$(timeout 5 adb -s "$SERIAL" shell getprop ro.boot.slot_suffix 2>/dev/null | tr -d '\r\n' || true)" = "$EXPECTED_SLOT" ] &&
        [ "$(timeout 5 adb -s "$SERIAL" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r\n' || true)" = 1 ]
}

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
EVIDENCE_ROOT="$RUN_ROOT/runs/$STAMP"
mkdir -p "$EVIDENCE_ROOT"
exec 9>"$LOCK_PATH"
flock -n 9 || die "another session owns N-SILVER"
echo "$EVIDENCE_ROOT" >"$RUN_ROOT/LATEST"

adb devices | awk -v serial="$SERIAL" \
    '$1 == serial && $2 == "device" { found = 1 } END { exit !found }' ||
    die "N-SILVER is not an authorized ADB device"

{
    echo "timestamp_utc=$STAMP"
    echo "mode=$RUN_MODE"
    echo "serial=$SERIAL"
    echo "image=$BOOT_IMAGE"
    echo "image_sha256=$EXPECTED_IMAGE_SHA256"
    echo "product=$(adb -s "$SERIAL" shell getprop ro.product.device | tr -d '\r')"
    echo "build=$(adb -s "$SERIAL" shell getprop ro.build.version.incremental | tr -d '\r')"
    echo "fingerprint=$(adb -s "$SERIAL" shell getprop ro.build.fingerprint | tr -d '\r')"
    echo "slot=$(adb -s "$SERIAL" shell getprop ro.boot.slot_suffix | tr -d '\r')"
    echo "boot_completed=$(adb -s "$SERIAL" shell getprop sys.boot_completed | tr -d '\r')"
    echo "usb_devpath=$(adb -s "$SERIAL" get-devpath | tr -d '\r')"
    adb devices
} >"$EVIDENCE_ROOT/preflight.txt"

grep -Fqx "product=$EXPECTED_PRODUCT" "$EVIDENCE_ROOT/preflight.txt" ||
    die "N-SILVER product changed"
grep -Fqx "build=$EXPECTED_BUILD" "$EVIDENCE_ROOT/preflight.txt" ||
    die "N-SILVER installed build changed"
grep -Fqx "fingerprint=$EXPECTED_FINGERPRINT" "$EVIDENCE_ROOT/preflight.txt" ||
    die "N-SILVER stock fingerprint changed"
grep -Fqx "slot=$EXPECTED_SLOT" "$EVIDENCE_ROOT/preflight.txt" ||
    die "N-SILVER active slot changed"
grep -Fqx "boot_completed=1" "$EVIDENCE_ROOT/preflight.txt" ||
    die "N-SILVER stock Android has not completed boot"
grep -Fqx "usb_devpath=$EXPECTED_USB_DEVPATH" "$EVIDENCE_ROOT/preflight.txt" ||
    die "N-SILVER moved from its pinned Minisforum USB path"

if [ "$RUN_MODE" = attended ]; then
cat <<'INSTRUCTIONS'

Attended Rung 10 observations (candidate 331, phone-self-disconnect):
  1. Confirm the phone first shows Count: 0. Do NOT touch the USB cable at any
     point; the phone drops and restores its own USB session.
  2. Shortly after Count: 0 appears the phone disconnects from this host,
     then the display should turn fully off for about five seconds and the
     same Count: 0 screen should return without a flash of another state.
  3. Within 20 seconds of Count: 0 returning, tap Increment once with a bare
     finger. Confirm Count: 1 and one short physical haptic click, then tap
     DONE once. (If you do nothing, the run finishes as software-only.)
  4. The phone then restores its USB session and replays its proof here.

INSTRUCTIONS
else
cat <<'INSTRUCTIONS'

Software-only Rung 10 cycle (candidate 331, phone-self-disconnect): no
operator action is required. The phone drops its own USB session, freezes for
five seconds on an rtc0 alarm, restores Count: 0, restores its USB session,
and replays its retained checkpoints over the reopened pinned ACM endpoint.
This run does not award attended rung credit.

INSTRUCTIONS
fi

adb -s "$SERIAL" reboot bootloader
for _ in $(seq 1 45); do
    if fastboot devices | awk -v serial="$SERIAL" \
        '$1 == serial { found = 1 } END { exit !found }'; then
        break
    fi
    sleep 1
done
fastboot devices | awk -v serial="$SERIAL" \
    '$1 == serial { found = 1 } END { exit !found }' ||
    die "N-SILVER did not enter fastboot"

{
    fastboot -s "$SERIAL" getvar product
    fastboot -s "$SERIAL" getvar current-slot
    fastboot -s "$SERIAL" getvar unlocked
    fastboot -s "$SERIAL" getvar secure
} >"$EVIDENCE_ROOT/fastboot-vars.txt" 2>&1
grep -Fq "product: $EXPECTED_PRODUCT" "$EVIDENCE_ROOT/fastboot-vars.txt" ||
    die "fastboot product is not N-SILVER"
grep -Fq "current-slot: a" "$EVIDENCE_ROOT/fastboot-vars.txt" ||
    die "fastboot current slot changed"
grep -Fq "unlocked: yes" "$EVIDENCE_ROOT/fastboot-vars.txt" ||
    die "N-SILVER bootloader is not unlocked"

(
    deadline=$((SECONDS + 720))
    usb_port="${EXPECTED_USB_DEVPATH#usb:}"
    suspend_window_disconnected=0
    while [ "$SECONDS" -lt "$deadline" ]; do
        for device in /dev/ttyACM0 /dev/ttyACM1 /dev/ttyACM2 /dev/ttyACM3; do
            [ -e "$device" ] || continue
            device_path="$(readlink -f "/sys/class/tty/${device##*/}/device" 2>/dev/null || true)"
            case "$device_path" in
                *"/$usb_port/"*) ;;
                *) continue ;;
            esac
            echo "event=acm_open device=$device usb_port=$usb_port sysfs=$device_path timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
            if ! exec {acm_fd}<>"$device"; then
                echo "event=acm_open_failed device=$device usb_port=$usb_port timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
                continue
            fi
            # Hold one bidirectional description and start its reader before
            # sending the reconnect token. The resident phone can begin its
            # bounded replay as soon as it consumes that token, so opening the
            # reader afterward would leave a race against the tty buffer.
            timeout 700 stdbuf -o0 cat <&"$acm_fd" &
            acm_reader_pid="$!"
            if [ "$suspend_window_disconnected" -eq 1 ]; then
                echo "event=acm_reopen_after_suspend_window device=$device usb_port=$usb_port timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
                reconnect_token_sent=0
                for attempt in $(seq 1 20); do
                    if printf 'RUNG10_USB_RECONNECTED_00339362A000940\n' >&"$acm_fd" 2>/dev/null; then
                        echo "event=acm_reconnect_token_sent device=$device usb_port=$usb_port attempt=$attempt token_serial=$SERIAL timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
                        reconnect_token_sent=1
                        break
                    fi
                    sleep 0.1
                done
                if [ "$reconnect_token_sent" -ne 1 ]; then
                    echo "event=acm_reconnect_token_failed device=$device usb_port=$usb_port timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
                fi
            fi
            # Reopen only the same pinned physical port. Candidate 330's phone
            # drops and restores its own session on that port around freeze.
            wait "$acm_reader_pid" 2>/dev/null || true
            exec {acm_fd}>&-
            echo "event=acm_close device=$device usb_port=$usb_port timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
            if grep -Fq "session=initial-frame-ready" \
                    "$EVIDENCE_ROOT/acm.log" 2>/dev/null &&
                ! grep -Fq "EXPOSE stage0 event=stage0_control_done" \
                    "$EVIDENCE_ROOT/acm.log" 2>/dev/null; then
                echo "event=acm_close_during_suspend_window device=$device usb_port=$usb_port timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
                suspend_window_disconnected=1
            fi
            sleep 0.2
            break
        done
        sleep 1
    done
) > >(stdbuf -o0 tee "$EVIDENCE_ROOT/acm.log") 2>&1 &
ACM_PID="$!"

echo "event=fastboot_boot_begin timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" \
    >"$EVIDENCE_ROOT/timeline.txt"

# Once the payload has returned its evidence to PID 1, request a normal reboot
# during the bounded ten-tick control window. This keeps a failed temporary
# run from falling through to its panic exit and requiring a physical restart.
# The command is written only to the immutable N-SILVER USB port.
(
    deadline=$((SECONDS + 900))
    usb_port="${EXPECTED_USB_DEVPATH#usb:}"
    while [ "$SECONDS" -lt "$deadline" ]; do
        if grep -Fq "EXPOSE stage0 event=stage0_control_done" \
                "$EVIDENCE_ROOT/acm.log" 2>/dev/null; then
            for attempt in $(seq 1 12); do
                for device in /dev/ttyACM0 /dev/ttyACM1 /dev/ttyACM2 /dev/ttyACM3; do
                    [ -e "$device" ] || continue
                    device_path="$(readlink -f "/sys/class/tty/${device##*/}/device" 2>/dev/null || true)"
                    case "$device_path" in
                        *"/$usb_port/"*) ;;
                        *) continue ;;
                    esac
                    if printf 'reboot\n' >"$device" 2>/dev/null; then
                        echo "event=stage0_reboot_command_sent attempt=$attempt device=$device usb_port=$usb_port timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" \
                            >>"$EVIDENCE_ROOT/timeline.txt"
                    fi
                done
                grep -Fq "EXPOSE ack command=reboot" "$EVIDENCE_ROOT/acm.log" \
                    2>/dev/null && exit 0
                sleep 0.5
            done
            echo "event=stage0_reboot_ack_not_seen timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" \
                >>"$EVIDENCE_ROOT/timeline.txt"
            exit 0
        fi
        sleep 0.2
    done
    echo "event=stage0_control_done_not_seen timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" \
        >>"$EVIDENCE_ROOT/timeline.txt"
) &
CONTROL_PID="$!"

timeout 180 fastboot -s "$SERIAL" boot "$BOOT_IMAGE" \
    >"$EVIDENCE_ROOT/fastboot-boot.txt" 2>&1
echo "event=fastboot_boot_returned timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" \
    >>"$EVIDENCE_ROOT/timeline.txt"

fastboot_was_absent=0
stock_returned_directly=0
for attempt in $(seq 1 7200); do
    if [ $((attempt % 10)) -eq 0 ] &&
        [ "$(adb -s "$SERIAL" get-state 2>/dev/null || true)" = device ] &&
        [ "$(adb -s "$SERIAL" shell getprop ro.build.version.incremental 2>/dev/null | tr -d '\r')" = "$EXPECTED_BUILD" ]; then
        stock_returned_directly=1
        echo "event=temporary_os_returned_directly_to_stock timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" \
            >>"$EVIDENCE_ROOT/timeline.txt"
        break
    fi
    if fastboot devices | awk -v serial="$SERIAL" \
        '$1 == serial { found = 1 } END { exit !found }'; then
        if [ "$fastboot_was_absent" -ne 1 ]; then
            sleep 1
            continue
        fi
        echo "event=temporary_os_returned_to_fastboot timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" \
            >>"$EVIDENCE_ROOT/timeline.txt"
        break
    fi
    fastboot_was_absent=1
    sleep 0.1
done

sleep 3
if [ "$stock_returned_directly" -ne 1 ] &&
    fastboot devices | awk -v serial="$SERIAL" \
        '$1 == serial { found = 1 } END { exit !found }'; then
    fastboot -s "$SERIAL" reboot >"$EVIDENCE_ROOT/fastboot-reboot.txt" 2>&1
    echo "event=stock_reboot_requested timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" \
        >>"$EVIDENCE_ROOT/timeline.txt"
fi

for _ in $(seq 1 180); do
    if [ "$(adb -s "$SERIAL" get-state 2>/dev/null || true)" = device ] &&
        [ "$(adb -s "$SERIAL" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ]; then
        break
    fi
    sleep 1
done
if [ "$(adb -s "$SERIAL" get-state 2>/dev/null || true)" = device ] &&
    [ "$(adb -s "$SERIAL" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ]; then
    echo "event=stock_adb_returned timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" \
        >>"$EVIDENCE_ROOT/timeline.txt"
else
    echo "event=stock_adb_not_seen timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" \
        >>"$EVIDENCE_ROOT/timeline.txt"
fi

kill "$CONTROL_PID" 2>/dev/null || true
wait "$CONTROL_PID" 2>/dev/null || true
CONTROL_PID=""

kill "$ACM_PID" 2>/dev/null || true
wait "$ACM_PID" 2>/dev/null || true
ACM_PID=""

if [ "$(adb -s "$SERIAL" get-state 2>/dev/null || true)" = device ]; then
    {
        echo "serial=$SERIAL"
        echo "product=$(adb -s "$SERIAL" shell getprop ro.product.device | tr -d '\r')"
        echo "build=$(adb -s "$SERIAL" shell getprop ro.build.version.incremental | tr -d '\r')"
        echo "fingerprint=$(adb -s "$SERIAL" shell getprop ro.build.fingerprint | tr -d '\r')"
        echo "slot=$(adb -s "$SERIAL" shell getprop ro.boot.slot_suffix | tr -d '\r')"
        echo "boot_completed=$(adb -s "$SERIAL" shell getprop sys.boot_completed | tr -d '\r')"
        echo "usb_devpath=$(adb -s "$SERIAL" get-devpath | tr -d '\r')"
    } >"$EVIDENCE_ROOT/postflight.txt"
else
    die "N-SILVER did not return to stock ADB"
fi

grep -Fqx "product=$EXPECTED_PRODUCT" "$EVIDENCE_ROOT/postflight.txt" ||
    die "N-SILVER postflight product changed"
grep -Fqx "build=$EXPECTED_BUILD" "$EVIDENCE_ROOT/postflight.txt" ||
    die "N-SILVER did not return to the exact stock build"
grep -Fqx "fingerprint=$EXPECTED_FINGERPRINT" "$EVIDENCE_ROOT/postflight.txt" ||
    die "N-SILVER postflight stock fingerprint changed"
grep -Fqx "slot=$EXPECTED_SLOT" "$EVIDENCE_ROOT/postflight.txt" ||
    die "N-SILVER postflight active slot changed"
grep -Fqx "boot_completed=1" "$EVIDENCE_ROOT/postflight.txt" ||
    die "N-SILVER stock Android did not complete boot"
grep -Fqx "usb_devpath=$EXPECTED_USB_DEVPATH" "$EVIDENCE_ROOT/postflight.txt" ||
    die "N-SILVER returned on an unexpected physical USB path"

has_marker() {
    grep -Fq "$1" "$EVIDENCE_ROOT/acm.log"
}

has_self_disconnect_marker() {
    grep -Eq \
        'suspend=usb-link-self-disconnected controller=a600000\.ssusb mode_readback=none ssusb_runtime_status=suspended dwc3_runtime_status=[^ ]+ phone_udc_state=[^ ]+ elapsed_ms=[0-9]+ polls=[0-9]+ host_acm_close=required' \
        "$EVIDENCE_ROOT/acm.log"
}

has_self_reattach_marker() {
    grep -Eq \
        'wake=usb-link-self-reattached phase=wake controller=a600000\.ssusb mode_readback=peripheral ssusb_runtime_status=[^ ]+ phone_udc_state=configured elapsed_ms=[0-9]+ polls=[0-9]+ proof=pending-pinned-host-token' \
        "$EVIDENCE_ROOT/acm.log"
}

has_quiesced_usb_marker() {
    grep -Eq \
        'suspend=usb-link-quiesce-ready controller=a600000\.dwc3 phone_udc_state=[^ ]+ gadget=bound usb_wakeup=enabled host_acm_close=required restore=not-required' \
        "$EVIDENCE_ROOT/acm.log"
}

ask_yes_no() {
    local prompt="$1" answer
    while true; do
        read -r -p "$prompt [yes/no] " answer || die "attended observation input ended"
        case "${answer,,}" in
            yes|y) echo yes; return ;;
            no|n) echo no; return ;;
            *) echo "Please answer yes or no." >&2 ;;
        esac
    done
}

screen_off_observation="unattended"
state_restored_observation="unattended"
touch_haptic_observation="unattended"
if [ "$RUN_MODE" = attended ]; then
    screen_off_observation="$(ask_yes_no "Did the display turn fully off for about five seconds?")"
    state_restored_observation="$(ask_yes_no "Did the same Count: 0 return without a different-state flash?")"
    touch_haptic_observation="$(ask_yes_no "Did the first post-wake tap show Count: 1 with one short click?")"
fi

{
    echo "run_mode=$RUN_MODE"
    echo "stock_postflight=yes"
    if has_marker "artifact_name=bootimg-exactphone-n-silver-rung10-system-freeze-self-disconnect-331-noncredit-diagnostic" &&
        has_marker "frame=count-0 atomic_submit=accepted completion=out-fence hold_seconds=0" &&
        has_marker "suspend=display-quiesce-requested frame=count-0 authority=linux-device-pm state=mem" &&
        has_marker "suspend=mem-sleep-selected requested=deep" &&
        has_marker "suspend=pm-test-armed level=devices" &&
        has_marker "suspend=usb-link-self-disconnect-begin controller=a600000.ssusb action=mode-none" &&
        has_self_disconnect_marker &&
        has_marker "suspend=usb-link-quiesce-admitted controller=a600000.dwc3 phone_udc_state=" &&
        has_marker "confirmation=phone-self-disconnect host_acm_close=required count_state=count-0" &&
        has_marker "suspend=haptic-quiesced mode=rt6010-stock-rtp play_readback=0" &&
        has_marker "suspend=touch-quiesced consumer=evdev-reader descriptor=closed" &&
        has_quiesced_usb_marker &&
        has_marker "event=acm_close_during_suspend_window device=/dev/ttyACM" &&
        has_marker "event=acm_reopen_after_suspend_window device=/dev/ttyACM" &&
        has_marker "event=acm_reconnect_token_sent device=/dev/ttyACM" &&
        has_marker "suspend=system-freeze-enter state=mem wake_source=rtc0" &&
        has_marker "usb_link=phone-self-disconnect host_acm_close=required usb_wakeup=enabled gadget=bound" &&
        has_marker "requested_off_seconds=5" &&
        grep -Eq "wake=system-freeze-returned state=mem wake_source=pm-test-auto-resume requested_off_seconds=5 elapsed_wall_ms=([4-9][0-9]{3}|[1-9][0-9]{4,}) " \
            "$EVIDENCE_ROOT/acm.log" &&
        has_marker "usb_wakeup_policy=retained-enabled usb_gadget_binding=retained" &&
        has_marker "wake=display-resume-begin frame=count-0 authority=linux-device-pm state=mem" &&
        has_marker "frame=wake-count-0 atomic_submit=accepted completion=out-fence" &&
        has_marker "wake=display-restored frame=count-0" &&
        has_marker "completion=out-fence-after-system-resume" &&
        has_marker "wake=touch-restored consumer=evdev-reader descriptor=reopened" &&
        has_marker "wake=state-restored exact_state=count-0" &&
        has_marker "session=interactive-ready" &&
        has_self_reattach_marker &&
        has_marker "wake=usb-link-self-reattach-token-required action=wait-for-pinned-host-token timeout_seconds=120" &&
        has_marker "wake=physical-usb-reconnected controller=a600000.dwc3 phone_udc_state=configured proof=pinned-minisforum-acm-reopen-token" &&
        has_marker "usb_link_policy=phone-self-disconnect" &&
        has_marker "execution=stage0-noncredit result=passed"; then
        echo "suspend_wake_software_cycle=yes"
    else
        echo "suspend_wake_software_cycle=no"
    fi
    if has_self_disconnect_marker &&
        has_marker "event=acm_close_during_suspend_window device=/dev/ttyACM" &&
        has_marker "event=acm_reopen_after_suspend_window device=/dev/ttyACM" &&
        has_marker "event=acm_reconnect_token_sent device=/dev/ttyACM" &&
        has_self_reattach_marker &&
        has_marker "wake=physical-usb-reconnected"; then
        echo "phone_self_usb_link_cycle=yes"
    else
        echo "phone_self_usb_link_cycle=no"
    fi
    echo "usb_link_policy=phone-self-disconnect"
    echo "attended_rung_credit=no"
    if {
        has_marker "event=stage0_rung10_output_replay result=begin" &&
            has_marker "event=stage0_rung10_output record=" &&
            has_marker "event=stage0_rung10_output_replay result=done";
    } || {
        has_marker "event=host_rung10_output_replay result=begin" &&
            has_marker "event=host_rung10_output record=" &&
            has_marker "event=host_rung10_output_replay result=done" &&
            has_marker "truncated=0";
    }; then
        echo "host_checkpoint_output_replay=yes"
    else
        echo "host_checkpoint_output_replay=no"
    fi
    if has_marker "touch=accepted count=1" &&
        has_marker "frame=count-1 atomic_submit=accepted" &&
        has_marker "haptic=pulse-complete mode=rt6010-stock-rtp" &&
        has_marker "execution=stage0-noncredit result=passed"; then
        echo "post_wake_real_touch_transaction=yes"
    else
        echo "post_wake_real_touch_transaction=no"
    fi
    echo "screen_off_visual_observation=$screen_off_observation"
    echo "state_restored_visual_observation=$state_restored_observation"
    echo "post_wake_touch_haptic_observation=$touch_haptic_observation"
} | tee "$EVIDENCE_ROOT/review.txt"

echo
echo "Evidence: $EVIDENCE_ROOT"
echo "Observations were recorded in review.txt (mode: $RUN_MODE)."

grep -Fqx "stock_postflight=yes" "$EVIDENCE_ROOT/review.txt" ||
    die "review does not prove exact stock postflight"
grep -Fqx "suspend_wake_software_cycle=yes" "$EVIDENCE_ROOT/review.txt" ||
    die "rung-10 software suspend/wake cycle did not pass"
grep -Fqx "phone_self_usb_link_cycle=yes" "$EVIDENCE_ROOT/review.txt" ||
    die "phone-self USB link drop/restore proof did not pass"
grep -Fqx "host_checkpoint_output_replay=yes" "$EVIDENCE_ROOT/review.txt" ||
    die "bounded reconnect checkpoint replay did not pass"
if [ "$RUN_MODE" = attended ]; then
    grep -Fqx "post_wake_real_touch_transaction=yes" "$EVIDENCE_ROOT/review.txt" ||
        die "post-wake real touch/haptic transaction did not pass"
    grep -Fqx "screen_off_visual_observation=yes" "$EVIDENCE_ROOT/review.txt" ||
        die "owner did not accept the screen-off observation"
    grep -Fqx "state_restored_visual_observation=yes" "$EVIDENCE_ROOT/review.txt" ||
        die "owner did not accept the state-restoration observation"
    grep -Fqx "post_wake_touch_haptic_observation=yes" "$EVIDENCE_ROOT/review.txt" ||
        die "owner did not accept the touch/haptic observation"
else
    echo "Software-only cycle passed; attended acceptance still required for rung credit."
fi
