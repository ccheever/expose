#!/bin/bash
# N-CLEAR stock full-body QMI oracle across an outgoing VoLTE call to Verizon's
# nonpersonal #832 test recording.
#
# Boots the v3 full-body trace kernel under N-CLEAR's installed stock userspace
# (Wi-Fi off), places one call to the public #832 test service, holds it, ends
# it, and returns the phone to exact stock. The v3 kernel retains full QMI
# bodies for the non-identity allowlist plus Voice (service 9) and IMS RTP
# (service 40) so the native path can be diffed against the stock call setup.
# The only counterpart is the public Verizon test code #832; no person is
# called. Evidence stays on the bench host; discovery only, no rung credit.
#
# @ref LLP 0126#nothing-phone-fleet — pinned to N-CLEAR's serial and USB path.
# @ref LLP 0157#17b-phone-call — stock call is an oracle; Android telephony
# never enters the credited native path.
set -euo pipefail
SERIAL="${SERIAL:-00339362A001843}"
EXPECTED_PRODUCT="FroggerPro"
EXPECTED_MODEL="A069P"
EXPECTED_BUILD="2601281407"
EXPECTED_SLOT="_a"
EXPECTED_IMAGE_SHA256="${EXPECTED_IMAGE_SHA256:?set EXPECTED_IMAGE_SHA256 to the reviewed trace image hash}"
RUN_ROOT="${RUN_ROOT:-/home/ccheever/n-clear-stock-call-fullbody-oracle}"
EXPECTED_SERIAL_LABEL="${EXPECTED_SERIAL_LABEL:-$SERIAL}"
BOOT_IMAGE="${BOOT_IMAGE:-$RUN_ROOT/boot.img}"
LOCK_PATH="${N_CLEAR_LOCK_PATH:-/home/ccheever/n-clear-phone.lock}"
DIAL_URI="${DIAL_URI:-tel:%23832}"
PRE_DIAL_SECONDS="${PRE_DIAL_SECONDS:-30}"
HOLD_SECONDS="${HOLD_SECONDS:-25}"
POST_END_SECONDS="${POST_END_SECONDS:-10}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
EVIDENCE_ROOT="$RUN_ROOT/runs/$STAMP"
WIFI_BEFORE=""
LOGCAT_PIDS=()
die() { echo "ERROR: $*" >&2; exit 1; }
note() { echo "event=$1 timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)" >>"$EVIDENCE_ROOT/timeline.txt"; }
stop_logcats() { local pid; for pid in "${LOGCAT_PIDS[@]:-}"; do [ -n "$pid" ] && kill "$pid" 2>/dev/null || true; done; LOGCAT_PIDS=(); }
restore_wifi() {
    [ -n "$WIFI_BEFORE" ] || return 0
    [ "$WIFI_BEFORE" = "1" ] && adb -s "$SERIAL" shell svc wifi enable >/dev/null 2>&1 || adb -s "$SERIAL" shell svc wifi disable >/dev/null 2>&1 || true
}
cleanup() { stop_logcats; }
trap cleanup EXIT
[ "${1:-}" = "--execute" ] || die "pass --execute for the temporary boot"
for c in adb fastboot flock; do command -v $c >/dev/null 2>&1 || die "$c is unavailable"; done
[ -f "$BOOT_IMAGE" ] || die "boot image missing: $BOOT_IMAGE"
[ "$(sha256sum "$BOOT_IMAGE" | awk '{print $1}')" = "$EXPECTED_IMAGE_SHA256" ] || die "boot image SHA-256 is not the reviewed artifact"
mkdir -p "$EVIDENCE_ROOT"; chmod 0700 "$EVIDENCE_ROOT"
exec 9>"$LOCK_PATH"; flock -n 9 || die "another session owns N-CLEAR"
echo "$EVIDENCE_ROOT" >"$RUN_ROOT/LATEST"
adb devices -l >"$EVIDENCE_ROOT/adb-devices-preflight.txt"
[ "$(adb devices | awk -v s="$SERIAL" '$1==s && $2=="device"{n++} END{print n+0}')" -eq 1 ] || die "N-CLEAR not present exactly once"
STOCK_KERNEL_BEFORE="$(adb -s "$SERIAL" shell cat /proc/version | tr -d '\r')"
WIFI_BEFORE="$(adb -s "$SERIAL" shell settings get global wifi_on | tr -d '\r')"
{
    echo "timestamp_utc=$STAMP serial=$SERIAL image_sha256=$EXPECTED_IMAGE_SHA256"
    echo "product=$(adb -s "$SERIAL" shell getprop ro.product.device | tr -d '\r')"
    echo "model=$(adb -s "$SERIAL" shell getprop ro.product.model | tr -d '\r')"
    echo "build=$(adb -s "$SERIAL" shell getprop ro.build.version.incremental | tr -d '\r')"
    echo "slot=$(adb -s "$SERIAL" shell getprop ro.boot.slot_suffix | tr -d '\r')"
    echo "operator=$(adb -s "$SERIAL" shell getprop gsm.sim.operator.numeric | tr -d '\r')"
    echo "dial_uri=$DIAL_URI"
    echo "wifi_before=$WIFI_BEFORE stock_kernel_before=$STOCK_KERNEL_BEFORE"
    echo "credit_use=discovery-only"
} >"$EVIDENCE_ROOT/preflight.txt"
grep -Fqx "product=$EXPECTED_PRODUCT" "$EVIDENCE_ROOT/preflight.txt" || die "product changed"
grep -Fqx "build=$EXPECTED_BUILD" "$EVIDENCE_ROOT/preflight.txt" || die "build changed"
grep -Fqx "slot=$EXPECTED_SLOT" "$EVIDENCE_ROOT/preflight.txt" || die "slot changed"
adb -s "$SERIAL" shell svc wifi disable >/dev/null 2>&1 || true; sleep 3
[ "$(adb -s "$SERIAL" shell settings get global wifi_on | tr -d '\r')" = "0" ] || die "could not disable Wi-Fi"
: >"$EVIDENCE_ROOT/timeline.txt"; note wifi_disabled
adb -s "$SERIAL" reboot bootloader
for _ in $(seq 1 45); do fastboot devices | awk -v s="$SERIAL" '$1==s{n++} END{exit n!=1}' && break; sleep 1; done
fastboot devices | awk -v s="$SERIAL" '$1==s{n++} END{exit n!=1}' || die "did not enter fastboot exactly once"
{ fastboot -s "$SERIAL" getvar product; fastboot -s "$SERIAL" getvar current-slot; fastboot -s "$SERIAL" getvar unlocked; } >"$EVIDENCE_ROOT/fastboot-vars.txt" 2>&1
grep -Fq "product: $EXPECTED_PRODUCT" "$EVIDENCE_ROOT/fastboot-vars.txt" || die "fastboot product mismatch"
grep -Fq "unlocked: yes" "$EVIDENCE_ROOT/fastboot-vars.txt" || die "not unlocked"
note fastboot_boot_begin
timeout 180 fastboot -s "$SERIAL" boot "$BOOT_IMAGE" >"$EVIDENCE_ROOT/fastboot-boot.txt" 2>&1
note fastboot_boot_returned
for _ in $(seq 1 180); do
    [ "$(adb -s "$SERIAL" get-state 2>/dev/null || true)" = "device" ] &&
        [ "$(adb -s "$SERIAL" shell getprop ro.build.version.incremental 2>/dev/null | tr -d '\r')" = "$EXPECTED_BUILD" ] && break
    sleep 1
done
[ "$(adb -s "$SERIAL" get-state 2>/dev/null || true)" = "device" ] || die "trace boot did not expose ADB"
[ "$(adb -s "$SERIAL" shell cat /proc/version | tr -d '\r')" != "$STOCK_KERNEL_BEFORE" ] || die "trace boot did not replace the kernel"
note trace_adb_ready
adb -s "$SERIAL" logcat -b kernel -v monotonic >"$EVIDENCE_ROOT/kernel-live.log" 2>&1 & LOGCAT_PIDS+=("$!")
adb -s "$SERIAL" logcat -b radio -b system -v threadtime >"$EVIDENCE_ROOT/logcat-live.log" 2>&1 & LOGCAT_PIDS+=("$!")
for _ in $(seq 1 "$PRE_DIAL_SECONDS"); do sleep 1; done
note dial_begin
adb -s "$SERIAL" shell input keyevent WAKEUP >/dev/null 2>&1 || true
adb -s "$SERIAL" shell am start -W -a android.intent.action.CALL -d "$DIAL_URI" >"$EVIDENCE_ROOT/call-intent.txt" 2>&1 || true
for _ in $(seq 1 "$HOLD_SECONDS"); do sleep 1; done
note dial_end
adb -s "$SERIAL" shell input keyevent ENDCALL >/dev/null 2>&1 || true
for _ in $(seq 1 "$POST_END_SECONDS"); do sleep 1; done
note capture_window_elapsed
adb -s "$SERIAL" shell logcat -b kernel -d -v monotonic >"$EVIDENCE_ROOT/kernel.log" 2>&1 || true
stop_logcats; sleep 1
cat "$EVIDENCE_ROOT/kernel-live.log" "$EVIDENCE_ROOT/kernel.log" 2>/dev/null | grep -F 'EXPOSE_' | awk '!seen[$0]++' >"$EVIDENCE_ROOT/qmi-trace.log" || true
{
    echo "trace_lines=$(wc -l <"$EVIDENCE_ROOT/qmi-trace.log")"
    echo "voice_body_lines=$(grep -c 'EXPOSE_QMI_BODY .*service=9 ' "$EVIDENCE_ROOT/qmi-trace.log" || true)"
    echo "imsrtp_body_lines=$(grep -c 'lservice=40' "$EVIDENCE_ROOT/qmi-trace.log" || true)"
    echo "voice_state_lines=$(grep -c 'EXPOSE_QMI_VOICE_STATE' "$EVIDENCE_ROOT/qmi-trace.log" || true)"
    echo "credit_use=discovery-only"
} >"$EVIDENCE_ROOT/trace-summary.txt"
adb -s "$SERIAL" reboot; note stock_reboot_requested
post_kernel=""
for _ in $(seq 1 240); do
    if [ "$(adb -s "$SERIAL" get-state 2>/dev/null || true)" = "device" ] &&
        [ "$(adb -s "$SERIAL" shell getprop ro.build.version.incremental 2>/dev/null | tr -d '\r')" = "$EXPECTED_BUILD" ]; then
        post_kernel="$(adb -s "$SERIAL" shell cat /proc/version 2>/dev/null | tr -d '\r')"
        [ "$post_kernel" = "$STOCK_KERNEL_BEFORE" ] && break
    fi
    sleep 1
done
echo "stock_kernel_after=$post_kernel" >"$EVIDENCE_ROOT/postflight.txt"
[ "$post_kernel" = "$STOCK_KERNEL_BEFORE" ] || die "did not return to exact stock kernel"
note stock_kernel_restored
restore_wifi; note wifi_restored
cat "$EVIDENCE_ROOT/trace-summary.txt"; echo "Evidence dir: $EVIDENCE_ROOT"
