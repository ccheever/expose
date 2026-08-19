#!/bin/bash
# Serial-pinned, no-dial N-CLEAR IMS bootstrap diagnostic.
#
# The temporary image contains no valid dial target and returns before its sole
# Voice Dial request. ACM bytes cross only a volatile FIFO into the exact
# admitted aggregate reducer; raw QMI/stage-0 output is never stored.

set -euo pipefail
export LC_ALL=C
umask 077
ulimit -c 0

SERIAL="00339362A001843"
USB_PORT="3-1"
STAGE0_USB_VENDOR="1d6b"
STAGE0_USB_PRODUCT_ID="0104"
STAGE0_USB_BCD_DEVICE="0001"
STAGE0_USB_MANUFACTURER="Expose OS"
STAGE0_USB_PRODUCT="Expose Stage0 Console"
STAGE0_USB_SERIAL="expose-stage0-clear"
PRODUCT="FroggerPro"
MODEL="A069P"
BUILD="2601281407"
SLOT_SUFFIX="_a"
FINGERPRINT="Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys"
RUN_ROOT="${RUN_ROOT:-/home/ccheever/n-clear-rung17b-ims-diagnostic}"
BOOT_IMAGE="$RUN_ROOT/boot.img"
BUILD_IDENTITY="$RUN_ROOT/rung17-build-identity.txt"
INTEGRATION_INPUTS="$RUN_ROOT/integration-inputs.sha256"
QMI_BINARY="$RUN_ROOT/expose-qmi-cellular"
QMI_SOURCE="$RUN_ROOT/expose-qmi-cellular.c"
PAYLOAD="$RUN_ROOT/expose-rung17b-n-clear-ims-diagnostic-target.rc"
BUILDER="$RUN_ROOT/build-nothing-phone-nclear-rung17-cellular-probe-from-acm163.sh"
REDUCER="$RUN_ROOT/reduce_nclear_native_ims.py"
ADMISSION_TOOL="$RUN_ROOT/nclear_ims_admission.py"
KERNEL_MANIFEST="$RUN_ROOT/kernel-manifest.txt"
BUILTIN_INITRAMFS_MANIFEST="$RUN_ROOT/builtin-initramfs.manifest"
ADMISSION="$RUN_ROOT/diagnostic-admission.json"
EXPECTED_ADMISSION_SHA256="${EXPECTED_ADMISSION_SHA256:-}"
EXPECTED_STOCK_KERNEL_SHA256="${EXPECTED_STOCK_KERNEL_SHA256:-}"
EXPECTED_EXPERIMENT="${EXPECTED_EXPERIMENT:-ims-owner-passive-connected-sole-post-dfs-pre-imsa-60x1s-read-only}"
# @ref LLP 0157#v18-imsa-message-identity-and-entry-drain-classification — v18's only arm
# axis is the common pre-window IMSA registration package.  The final window is
# fixed quiet and cannot be selected by the runner.
EXPECTED_PRE_STRATEGY="${EXPECTED_PRE_STRATEGY:-}"
HOST_REDUCTION_CONTRACT="first-required-substep-qmi-error-class-detail-closed-v3"
LOCK_PATH="/home/ccheever/n-clear-phone.lock"
PYTHON_BIN="/usr/bin/python3"
PYTHON_LAUNCH=(
    /usr/bin/env -i LC_ALL=C PATH=/usr/bin:/bin PYTHONDONTWRITEBYTECODE=1
    "$PYTHON_BIN" -I -S
)
CAPTURE_SECONDS="${CAPTURE_SECONDS:-600}"
RESTORE_SECONDS=600
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
EVIDENCE_ROOT=""
EVIDENCE_CANDIDATE=""
RUN_ROOT_ID=""
RUNS_ROOT_ID=""
EVIDENCE_ROOT_ID=""
FIFO_PATH=""
ACM_PID=""
REDUCER_PID=""
ACM_EXIT_STATUS=absent
REDUCER_EXIT_STATUS=absent
REDUCER_STATUS_VALIDATION=not-checked
CHILD_OUTCOME=not-started
DEFERRED_CHILD_SIGNAL=0
TEMP_BOOT=0
TEMP_BOOT_WAS_ARMED=0
BOOT_SNAPSHOT=""
REDUCER_SNAPSHOT=""
SUCCESS_LATEST_TEMP=""

die() { echo "ERROR: $*" >&2; exit 1; }
is_sha256() { [[ "$1" =~ ^[0-9a-f]{64}$ ]]; }
sha256_file() { sha256sum -- "$1" | awk 'NR == 1 { print $1 }'; }
adb_host() { timeout 15 adb "$@"; }
fastboot_host() { timeout 15 fastboot "$@"; }

usb_attribute_matches() {
    local path="$1" expected="$2"
    [ -f "$path" ] && cmp -s -- "$path" <(printf '%s\n' "$expected")
}

usb_sysfs_matches() {
    usb_attribute_matches "/sys/bus/usb/devices/$USB_PORT/serial" "$SERIAL"
}

stage0_usb_descriptor_matches() {
    local root="$1"
    usb_attribute_matches "$root/idVendor" "$STAGE0_USB_VENDOR" &&
        usb_attribute_matches "$root/idProduct" "$STAGE0_USB_PRODUCT_ID" &&
        usb_attribute_matches "$root/bcdDevice" "$STAGE0_USB_BCD_DEVICE" &&
        usb_attribute_matches "$root/manufacturer" "$STAGE0_USB_MANUFACTURER" &&
        usb_attribute_matches "$root/product" "$STAGE0_USB_PRODUCT" &&
        usb_attribute_matches "$root/serial" "$STAGE0_USB_SERIAL"
}

stage0_usb_matches() {
    # @ref LLP 0126#first-rule-find-the-host-before-the-phone — the temporary
    # gadget changes serial, so bind its complete descriptor to N-CLEAR's port.
    stage0_usb_descriptor_matches "/sys/bus/usb/devices/$USB_PORT"
}

adb_usb_matches() {
    local listing
    listing="$(adb_host devices -l 2>/dev/null || true)"
    printf '%s\n' "$listing" | awk -v serial="$SERIAL" -v usb="usb:$USB_PORT" '
        $1 == serial {
            count++
            state = $2
            for (i = 3; i <= NF; i++) if ($i == usb) port = 1
        }
        END { exit !(count == 1 && state == "device" && port == 1) }
    ' && usb_sysfs_matches
}

fastboot_listing_matches() {
    # @ref LLP 0126#first-rule-find-the-host-before-the-phone — bind both
    # fastboot output layouts to the one admitted serial and physical USB port.
    awk -v serial="$SERIAL" -v usb="usb:$USB_PORT" '
        target_complete {
            if (NF == 1 && $1 ~ /^usb:/) bad = 1
            target_complete = 0
        }
        target_pending {
            if (NF == 1 && $1 == usb) {
                matches++
                target_complete = 1
            } else {
                bad = 1
            }
            target_pending = 0
            next
        }
        $1 == serial {
            target_rows++
            if (NF == 3 && $2 == "fastboot" && $3 == usb) {
                matches++
                target_complete = 1
            } else if (NF == 2 && $2 == "fastboot") {
                target_pending = 1
            } else {
                bad = 1
            }
            next
        }
        END {
            if (target_pending) bad = 1
            exit !(target_rows == 1 && matches == 1 && !bad)
        }
    '
}

fastboot_usb_matches() {
    local listing
    listing="$(fastboot_host devices -l 2>/dev/null || true)"
    printf '%s\n' "$listing" | fastboot_listing_matches && usb_sysfs_matches
}

adb_value() {
    local value
    value="$(adb_host -s "$SERIAL" shell "$@" 2>/dev/null | tr -d '\r')" || return 1
    [[ "$value" != *$'\n'* ]] || return 1
    printf '%s\n' "$value"
}

stock_identity_matches() {
    adb_usb_matches || return 1
    [ "$(adb_value getprop ro.product.device || true)" = "$PRODUCT" ] || return 1
    [ "$(adb_value getprop ro.product.model || true)" = "$MODEL" ] || return 1
    [ "$(adb_value getprop ro.build.version.incremental || true)" = "$BUILD" ] || return 1
    [ "$(adb_value getprop ro.boot.slot_suffix || true)" = "$SLOT_SUFFIX" ] || return 1
    [ "$(adb_value getprop ro.build.fingerprint || true)" = "$FINGERPRINT" ] || return 1
    [ "$(adb_value getprop sys.boot_completed || true)" = 1 ] || return 1
    [ "$(adb_kernel_sha256 || true)" = "$EXPECTED_STOCK_KERNEL_SHA256" ]
}

adb_kernel_sha256() {
    local kernel
    adb_usb_matches || return 1
    kernel="$(adb_value cat /proc/version || true)"
    [ -n "$kernel" ] || return 1
    printf '%s' "$kernel" | sha256sum | awk 'NR == 1 { print $1 }'
}

restore_adb_action() {
    local kernel_sha="$1"
    if [ -z "$kernel_sha" ] || [ "$kernel_sha" = "$EXPECTED_STOCK_KERNEL_SHA256" ]; then
        printf 'wait\n'
    else
        printf 'reboot\n'
    fi
}

fastboot_value() {
    local key="$1" output values count
    output="$(fastboot_host -s "$SERIAL" getvar "$key" 2>&1)" || return 1
    values="$(printf '%s\n' "$output" |
        sed -n -E "s/^(\(bootloader\)[[:space:]]*)?${key}:[[:space:]]*//p")"
    count="$(printf '%s\n' "$values" | awk 'NF { count++ } END { print count+0 }')"
    [ "$count" = 1 ] || return 1
    printf '%s\n' "$values"
}

restore_stock() {
    local deadline kernel_sha next_action=0

    [ "$TEMP_BOOT" -eq 1 ] || return 0
    deadline=$((SECONDS + RESTORE_SECONDS))
    while [ "$SECONDS" -lt "$deadline" ]; do
        if stock_identity_matches; then
            TEMP_BOOT=0
            return 0
        fi
        if [ "$SECONDS" -ge "$next_action" ]; then
            if fastboot_usb_matches; then
                if fastboot_host -s "$SERIAL" reboot >/dev/null 2>&1; then
                    next_action=$((SECONDS + 20))
                fi
            elif adb_usb_matches; then
                kernel_sha="$(adb_kernel_sha256 || true)"
                if [ "$(restore_adb_action "$kernel_sha")" = reboot ] &&
                        adb_host -s "$SERIAL" reboot >/dev/null 2>&1; then
                    next_action=$((SECONDS + 20))
                fi
            fi
        fi
        sleep 1
    done
    return 1
}

terminate_pid() {
    local pid="$1" target="$1"
    [ -n "$pid" ] || return 0
    if [ "${2:-}" = group ]; then target="-$pid"; fi
    kill -TERM -- "$target" 2>/dev/null || true
    if ! timeout 5 tail --pid="$pid" -f /dev/null >/dev/null 2>&1; then
        kill -KILL -- "$target" 2>/dev/null || true
    fi
    wait "$pid" 2>/dev/null || true
}

child_job_is_registered() {
    local expected="$1" job

    for job in $(jobs -p); do
        [ "$job" != "$expected" ] || return 0
    done
    return 1
}

child_job_is_running() {
    local expected="$1" job

    for job in $(jobs -pr); do
        [ "$job" != "$expected" ] || return 0
    done
    return 1
}

wait_child_status() {
    local pid_name="$1" status_name="$2" pid status

    pid="${!pid_name}"
    [ -n "$pid" ] || return 0
    while child_job_is_running "$pid"; do
        [ "$DEFERRED_CHILD_SIGNAL" -eq 0 ] || return 1
        sleep 1 || true
    done
    if wait "$pid"; then
        status=0
    else
        status=$?
    fi
    # A deferred signal may interrupt wait before it consumes the child.  Keep
    # the registered job intact for cleanup; if wait did consume it, finish the
    # status/PID bookkeeping while signals remain deferred.
    if [ "$DEFERRED_CHILD_SIGNAL" -ne 0 ] &&
            child_job_is_registered "$pid"; then
        return 1
    fi
    printf -v "$status_name" '%s' "$status"
    printf -v "$pid_name" '%s' ''
}

terminate_child_status() {
    local pid_name="$1" status_name="$2" pid status

    pid="${!pid_name}"
    [ -n "$pid" ] || return 0
    if [ "${!status_name}" != absent ]; then
        printf -v "$pid_name" '%s' ''
        return 0
    fi
    # If a deferred join left the job registered and it completed before
    # cleanup's first probe, recover Bash's cached status without signalling a
    # now-unregistered numeric PID.
    if ! child_job_is_registered "$pid"; then
        if wait "$pid" 2>/dev/null; then
            status=0
        else
            status=$?
        fi
        printf -v "$status_name" '%s' "$status"
        printf -v "$pid_name" '%s' ''
        return 0
    fi
    if child_job_is_running "$pid"; then
        kill -TERM -- "$pid" 2>/dev/null || true
        if ! timeout 5 tail --pid="$pid" -f /dev/null >/dev/null 2>&1 &&
                child_job_is_running "$pid"; then
            kill -KILL -- "$pid" 2>/dev/null || true
        fi
    fi
    if wait "$pid" 2>/dev/null; then
        status=0
    else
        status=$?
    fi
    printf -v "$status_name" '%s' "$status"
    printf -v "$pid_name" '%s' ''
}

defer_child_signal() {
    local status="$1"

    [ "$DEFERRED_CHILD_SIGNAL" -ne 0 ] || DEFERRED_CHILD_SIGNAL="$status"
}

persist_failure_receipt() {
    local primary_status="$1" final_status="$2" restore_required="$3"
    local stock_state="$4"

    # @ref LLP 0157#17b-phone-call — a failed temporary boot may publish only
    # after exact-stock proof, private-state retirement, and closed-file fsync.
    [ -n "$EVIDENCE_ROOT" ] || return 0
    "${PYTHON_LAUNCH[@]}" - "$EVIDENCE_ROOT" "$RUN_ROOT" "$STAMP" \
        "$RUN_ROOT_ID" "$RUNS_ROOT_ID" "$EVIDENCE_ROOT_ID" \
        "$primary_status" "$final_status" "$restore_required" \
        "$stock_state" "$ACM_EXIT_STATUS" "$REDUCER_EXIT_STATUS" \
        "$REDUCER_STATUS_VALIDATION" "$CHILD_OUTCOME" \
        "$EXPECTED_EXPERIMENT" "$EXPECTED_PRE_STRATEGY" \
        "$EXPECTED_ADMISSION_SHA256" \
        "$EXPECTED_STOCK_KERNEL_SHA256" \
        "${image_sha_before:-${ADMITTED_BOOT_SHA256:-absent}}" \
        "${build_identity_sha:-${ADMITTED_BUILD_IDENTITY_SHA256:-absent}}" \
        "${runner_sha:-${ADMITTED_RUNNER_SHA256:-absent}}" \
        "${reducer_sha:-${ADMITTED_REDUCER_SHA256:-absent}}" <<'PY'
import errno
import hashlib
import os
import re
import stat
import sys

OUTPUTS = {
    "fastboot-boot.txt": 1024 * 1024,
    "ims-summary.txt": 128 * 1024,
    "launch-receipt.txt": 64 * 1024,
    "reducer-status.txt": 64 * 1024,
}
HASH = re.compile(r"(?:[0-9a-f]{64}|absent)")
STAMP = re.compile(r"[0-9]{8}T[0-9]{6}Z")
EXIT_STATUS = re.compile(r"(?:absent|0|[1-9][0-9]{0,2})")
EXPERIMENT = "ims-owner-passive-connected-sole-post-dfs-pre-imsa-60x1s-read-only"
PRE_STRATEGIES = {
    "query-imsa-registration-60x1s", "quiet-imsa-rx-60x1s",
}
REDUCER_STATUS_VALIDATIONS = {"not-checked", "empty", "closed", "invalid"}
CHILD_OUTCOMES = {
    "not-started", "cleanup-terminated", "joined-clean", "acm-failed",
    "reducer-closed", "reducer-closed-acm-auxiliary-failure",
    "reducer-unclosed", "dual-failed",
}
CLOSED_REDUCER_STATUS = re.compile(
    rb"native IMS diagnostic reduction failed code=[a-z0-9_]+"
    rb"(?: [a-z][a-z0-9_]*=(?:-?[0-9]+|[a-z0-9][a-z0-9-]*))*\n"
)
DOWNSTREAM_FAILURE_CODE = re.compile(
    rb"native IMS diagnostic reduction failed "
    rb"code=(?:imsa_final_observation_invalid|ims_wds_continuity_invalid)"
    rb"(?= |\n)"
)
NAS_PRIMARY_FAILED_CHECK = re.compile(
    rb" failed_check=bootstrap-init-nas-primary(?= |\n)"
)
NAS_PRIMARY_FAILURE_FIELD = re.compile(
    rb" nas_primary_failure_[a-z0-9_]+="
)
NAS_PRIMARY_FAILURE_SUFFIX = re.compile(
    rb" nas_primary_failure_phase=(?:bind-open|bind|serving|signal|event|"
    rb"system-info|indications|dual-standby|query-cc|query-4d|query-150|"
    rb"query-7e|query-7c) nas_primary_failure_outcome=(?:(?:lookup-failed|"
    rb"transport-failed|response-status-minus-1)|response-status-1 "
    rb"nas_primary_failure_qmi_error_class=(?:no-effect|unsupported-command|"
    rb"state-unavailable|other|request-invalid "
    rb"nas_primary_failure_qmi_error_detail=(?:malformed-message|"
    rb"missing-argument|argument-too-long|invalid-data-format|invalid-argument|"
    rb"invalid-operation)))\n\Z"
)
POST_NAS_FAILED_CHECK = re.compile(
    rb" failed_check=post-nas-health(?= |\n)"
)
OLD_POST_NAS_FAILED_CHECK = re.compile(
    rb" failed_check=post-nas-observation(?= |\n)"
)
POST_NAS_FAILURE_FIELD = re.compile(rb" post_nas_[a-z0-9_]+=")
POST_NAS_FAILURE_SUFFIX = re.compile(
    rb" post_nas_failure_phase=(open|bind|serving) "
    rb"post_nas_failure_outcome=(lookup-failed|transport-failed|"
    rb"response-status-1|response-status-minus-1|tlv-missing|tlv-duplicate|"
    rb"tlv-malformed|enum-invalid) post_nas_attempts=(0|[1-7])\n\Z"
)
# @ref LLP 0157#v18-imsa-message-identity-and-entry-drain-classification —
# only an exact entry IMSA drain failure carries the closed class/count suffix.
PRE_WINDOW_FAILURE = re.compile(
    rb"native IMS diagnostic reduction failed code=imsa_pre_window_invalid "
    rb"strategy=(query-imsa-registration-60x1s|quiet-imsa-rx-60x1s) "
    rb"slot=(-1|0|[1-9]|[1-5][0-9]|60) "
    rb"boundary=(entry|slot-start|request-window|slot-end|window-end|post-delay) "
    rb"reason=(internal-contract|clock|deadline|imsa-drain|unexpected-response|"
    rb"registration-transport|registration-response|registration-missing|"
    rb"registration-nonzero|transaction|wds-drain|wds-continuity|observer) "
    rb"failed_check=(internal-contract|entry-imsa-drain|entry-wds-drain|"
    rb"entry-wds-continuity|origin-clock|slot-start-clock|slot-start-deadline|"
    rb"registration-send|registration-response|registration-missing|"
    rb"registration-nonzero|request-window-rx|request-window-deadline|"
    rb"slot-end-rx|slot-end-deadline|unexpected-response|transaction|"
    rb"cutoff-clock|cutoff-wds-drain|cutoff-wds-continuity|post-delay-clock|"
    rb"post-delay-deadline) pre_window_status=([12]) "
    rb"slots_completed=(0|[1-9]|[1-5][0-9]|60) "
    rb"imsa_drain_checkpoints=(0|[1-9]|[1-5][0-9]|6[01]) "
    rb"ims_wds_drains=([0-2]) "
    rb"imsa_registration_requests=(0|[1-9]|[1-5][0-9]|60) "
    rb"imsa_response_successes=(0|[1-9]|[1-5][0-9]|60) "
    rb"imsa_registration_present=(0|[1-9]|[1-5][0-9]|60) "
    rb"imsa_registration_nonzero=([01]) "
    rb"imsa_next_transaction=(0|[1-9]|[1-5][0-9]|6[0-3]) "
    rb"ims_wds_next_transaction=8"
    rb"(?: status=(none|connected|unknown|disconnected|suspended|"
    rb"authenticating|reserved|mixed) reconfiguration=([01]) "
    rb"wrong_family=([01]) recovered=([01]) current_connected=([01]) "
    rb"malformed=([01]) drain=([01]) cause_shape=(none|basic|verbose|both) "
    rb"basic_end=(absent|client-end|network-end|regular-deactivation|"
    rb"filter-tft|other) verbose_type=(absent|mip|internal|cm|3gpp|ppp|"
    rb"ehrpd|ipv6|other) verbose_end=(absent|pdn-inactivity-timer|"
    rb"mpit-expired|network-initiated|app-preempted|regular-deactivation|"
    rb"data-policy|radio-mobility|resource-interface|filter-tft|auth-profile|"
    rb"protocol|protocol-timeout|client-end|explicit-deactivation|other) "
    rb"bearer_age_5s_bucket=(absent|[0-9]|1[0-9]|2[0-3]|24plus))?"
    rb"(?: entry_imsa_drain_failure_class=(receive-stopped|receive-transport|"
    rb"peer-mismatch|packet-oversize|wire-invalid|"
    rb"unexpected-indication|indication-cap|unexpected-bootstrap-bind-response|"
    rb"unexpected-bootstrap-indications-response|unexpected-other-response|"
    rb"unexpected-packet-type) entry_imsa_indications_consumed="
    rb"(0|[1-9]|[1-5][0-9]|6[0-4]))?\n\Z"
)
DOWNSTREAM_PRE_SUFFIX_FIELD = re.compile(
    rb" (?:pre_strategy|imsa_pre_window_status|imsa_pre_post_delay|"
    rb"imsa_pre_slots_completed|imsa_pre_drain_checkpoints|"
    rb"ims_wds_pre_window_drains|imsa_pre_registration_requests|"
    rb"imsa_pre_response_successes|imsa_pre_registration_present|"
    rb"imsa_pre_registration_nonzero|imsa_pre_transaction_delta|"
    rb"ims_wds_pre_window_transaction_delta|imsa_pre_final_transaction|"
    rb"legacy_nas_attempts)="
)
OBSOLETE_V17_FINAL_FIELD = re.compile(
    rb" (?:imsa_pre_(?:samples|registration_max)|"
    rb"pre_(?:samples|no_registration_observed|query_success|"
    rb"registration_present|registration_zero)|"
    rb"entry_imsa_transaction_(?:63))="
)
OBSOLETE_V17_FINAL_CHECK = re.compile(
    rb" failed_check=(?:pre-window-(?:registration|query)[a-z0-9-]*|"
    rb"entry-imsa-transaction-(?!mismatch(?= |\n))[a-z0-9-]+)(?= |\n)"
)
DOWNSTREAM_PRE_SUFFIX = re.compile(
    rb" pre_strategy=(query-imsa-registration-60x1s|quiet-imsa-rx-60x1s) "
    rb"imsa_pre_window_status=(0|3) imsa_pre_post_delay=([01]) "
    rb"imsa_pre_slots_completed=(0|60) imsa_pre_drain_checkpoints=(0|61) "
    rb"ims_wds_pre_window_drains=([02]) "
    rb"imsa_pre_registration_requests=(0|60) "
    rb"imsa_pre_response_successes=(0|60) "
    rb"imsa_pre_registration_present=(0|60) "
    rb"imsa_pre_registration_nonzero=0 "
    rb"imsa_pre_transaction_delta=(0|60) "
    rb"ims_wds_pre_window_transaction_delta=0 "
    rb"imsa_pre_final_transaction=(0|1|2|3|63) "
    rb"legacy_nas_attempts=(0|[1-7])\n\Z"
)
PRE_NOT_ATTEMPTED_FAILED_CHECKS = {
    b"bootstrap-init-syshealth", b"bootstrap-init-time-sync",
    b"bootstrap-init-pdc-primary", b"bootstrap-init-pdc-secondary",
    b"bootstrap-init-pdc-qms", b"bootstrap-init-voice-global",
    b"bootstrap-init-voice-secondary", b"bootstrap-init-voice-primary",
    b"bootstrap-init-imss-primary", b"bootstrap-init-imss-secondary",
    b"bootstrap-init-imsa", b"bootstrap-init-dfs-watch",
    b"bootstrap-init-nas-primary", b"bootstrap-init-nas-secondary",
    b"bootstrap-init-wds-primary", b"bootstrap-init-wds-secondary",
    b"bootstrap-init-dsd-secondary", b"bootstrap-init-dsd-primary",
    b"uim-data-plane-dpm", b"uim-data-plane-wda",
    b"uim-data-plane-ipa", b"uim-data-plane-uim-primary",
    b"uim-data-plane-uim-query", b"uim-data-plane-provisioning",
    b"uim-data-plane-dms", b"ims-owner-dfs-imss-rebind",
    b"ims-owner-dfs-dsd-secondary-rebind", b"ims-owner-dfs-admin-wds",
    b"ims-owner-dfs-dsd-primary-rebind", b"ims-owner-dfs-dsd-ims",
    b"ims-owner-dfs-control", b"ims-owner-dfs-wds",
    b"ims-owner-dfs-link-observer",
    b"ims-owner-dfs-wds-policy", b"ims-owner-dfs-ipa-filter",
    b"ims-owner-dfs-policy", b"post-dfs-settings-link",
}
# @ref LLP 0157#v18-imsa-message-identity-and-entry-drain-classification —
# status 0 already
# proves this producer dependency chain and its unchanged entry state.
PRE_COMPLETION_IMPOSSIBLE_FAILED_CHECKS = {
    b"internal-contract",
    b"bootstrap-init-dsd-secondary", b"bootstrap-init-dsd-primary",
    b"uim-data-plane-dpm", b"uim-data-plane-wda",
    b"uim-data-plane-ipa", b"uim-data-plane-dms",
    b"ims-owner-dfs-dsd-secondary-rebind", b"ims-owner-dfs-admin-wds",
    b"ims-owner-dfs-dsd-primary-rebind", b"ims-owner-dfs-dsd-ims",
    b"ims-owner-dfs-control", b"ims-owner-dfs-wds",
    b"ims-owner-dfs-qos-invariant", b"ims-owner-dfs-link-observer",
    b"ims-owner-dfs-wds-policy", b"ims-owner-dfs-ipa-filter",
    b"ims-owner-dfs-policy", b"post-dfs-settings-link",
    b"pre-window-incomplete", b"pre-window-dfs-socket-prepare",
    b"pre-window-dfs-socket-query", b"entry-imsa-fd",
    b"entry-ims-wds-fd", b"entry-imsa-transaction-mismatch",
    b"entry-ims-wds-transaction-not-8", b"entry-observer-unseen",
    b"entry-observer-transition", b"entry-observer-malformed",
    b"entry-observer-reconfiguration", b"entry-observer-wrong-family",
    b"entry-observer-failed", b"entry-observer-not-current",
}
PRE_NOT_ATTEMPTED_TRANSACTION_ZERO_CHECKS = {
    b"bootstrap-init-dsd-secondary", b"bootstrap-init-dsd-primary",
    b"uim-data-plane-dpm", b"uim-data-plane-wda", b"uim-data-plane-ipa",
    b"uim-data-plane-dms", b"ims-owner-dfs-dsd-secondary-rebind",
    b"ims-owner-dfs-admin-wds", b"ims-owner-dfs-dsd-primary-rebind",
    b"ims-owner-dfs-dsd-ims", b"ims-owner-dfs-control",
}
PRE_NOT_ATTEMPTED_TRANSACTION_SEVEN_CHECKS = {
    b"ims-owner-dfs-link-observer", b"ims-owner-dfs-wds-policy",
    b"ims-owner-dfs-ipa-filter", b"ims-owner-dfs-policy",
}
PRE_NOT_ATTEMPTED_IMSA_TRANSACTION_THREE_CHECKS = {
    b"bootstrap-init-dfs-watch", b"bootstrap-init-nas-primary",
    b"bootstrap-init-nas-secondary", b"bootstrap-init-wds-primary",
    b"bootstrap-init-wds-secondary", b"bootstrap-init-dsd-secondary",
    b"bootstrap-init-dsd-primary", b"uim-data-plane-dpm",
    b"uim-data-plane-wda", b"uim-data-plane-ipa",
    b"uim-data-plane-uim-primary", b"uim-data-plane-uim-query",
    b"uim-data-plane-provisioning", b"uim-data-plane-dms",
    b"ims-owner-dfs-imss-rebind", b"ims-owner-dfs-dsd-secondary-rebind",
    b"ims-owner-dfs-admin-wds", b"ims-owner-dfs-dsd-primary-rebind",
    b"ims-owner-dfs-dsd-ims", b"ims-owner-dfs-control",
    b"ims-owner-dfs-wds", b"ims-owner-dfs-link-observer",
    b"ims-owner-dfs-wds-policy", b"ims-owner-dfs-ipa-filter",
    b"ims-owner-dfs-policy", b"post-dfs-settings-link",
}
FINAL_INVALID_FAILURE = re.compile(
    rb"native IMS diagnostic reduction failed "
    rb"code=imsa_final_observation_invalid "
    rb"strategy=quiet-wds-rx-16x3s "
    rb"slot=(-1|0|[1-9]|1[0-6]) "
    rb"boundary=(entry|slot-start|slot-post-subslots|window-end) "
    rb"reason=(prerequisite|clock|deadline|wds-drain|imsa-drain|transaction) "
    rb"failed_check=([a-z0-9-]+) final_window_status=1 "
    rb"slots_completed=(0|[1-9]|1[0-6]) "
    rb"wds_drains=(0|[1-9]|[12][0-9]|3[0-3]) "
    rb"imsa_registration_requests=0 imsa_voice_requests=0 "
    rb"ims_wds_next_transaction=([0-8]) "
    rb"final_age_3s_bucket=absent"
)
FINAL_CONTINUITY_FAILURE = re.compile(
    rb"native IMS diagnostic reduction failed "
    rb"code=ims_wds_continuity_invalid phase=final-observation "
    rb"attempt=(-1|0|[1-9]|1[0-6]) "
    rb"boundary=(entry|slot-start|slot-post-subslots|window-end) "
    rb"status=(none|connected|unknown|disconnected|suspended|"
    rb"authenticating|reserved|mixed) "
    rb"reconfiguration=([01]) wrong_family=([01]) recovered=([01]) "
    rb"current_connected=([01]) malformed=([01]) drain=([01]) "
    rb"cause_shape=(none|basic|verbose|both) "
    rb"basic_end=(absent|client-end|network-end|regular-deactivation|"
    rb"filter-tft|other) "
    rb"verbose_type=(absent|mip|internal|cm|3gpp|ppp|ehrpd|ipv6|other) "
    rb"verbose_end=(absent|pdn-inactivity-timer|mpit-expired|"
    rb"network-initiated|app-preempted|regular-deactivation|data-policy|"
    rb"radio-mobility|resource-interface|filter-tft|auth-profile|protocol|"
    rb"protocol-timeout|client-end|explicit-deactivation|other) "
    rb"bearer_age_5s_bucket=(absent|[0-9]|1[0-9]|2[0-3]|24plus) "
    rb"dfs_policy_success_steps=5 imsa_registration_samples=0 "
    rb"imsa_registration_max=0 imsa_voice_samples=0 "
    rb"imsa_voice_available_wwan_samples=0 imsa_query_failures=0 "
    rb"dfs_socket_query_batches=0 "
    rb"final_age_3s_bucket=(absent|[0-9]|1[0-5]|16plus) "
    rb"strategy=quiet-wds-rx-16x3s "
    rb"slots_completed=(0|[1-9]|1[0-6]) "
    rb"wds_drains=(0|[1-9]|[12][0-9]|3[0-3]) "
    rb"imsa_registration_requests=0 imsa_voice_requests=0 "
    rb"final_window_status=2\n\Z"
)
NONCONNECTED_STATUS_CLASSES = {
    b"unknown", b"disconnected", b"suspended", b"authenticating",
    b"reserved", b"mixed",
}

def cause_shape_reachable(
        cause_shape, basic_end, verbose_type, verbose_end):
    verbose_end_by_type = {
        b"absent": {b"absent"},
        b"internal": {
            b"pdn-inactivity-timer", b"mpit-expired", b"network-initiated",
            b"app-preempted", b"data-policy", b"radio-mobility",
            b"resource-interface", b"other",
        },
        b"3gpp": {
            b"regular-deactivation", b"filter-tft", b"auth-profile",
            b"protocol", b"other",
        },
        b"mip": {b"other"},
        b"cm": {
            b"pdn-inactivity-timer", b"protocol-timeout", b"client-end",
            b"regular-deactivation", b"explicit-deactivation",
            b"radio-mobility", b"other",
        },
        b"ppp": {b"other"},
        b"ehrpd": {b"other"},
        b"ipv6": {b"other"},
        b"other": {b"other"},
    }
    if verbose_end not in verbose_end_by_type.get(verbose_type, set()):
        return False
    present = (basic_end != b"absent", verbose_type != b"absent")
    return {
        b"none": (False, False), b"basic": (True, False),
        b"verbose": (False, True), b"both": (True, True),
    }.get(cause_shape) == present

def final_runtime_failure_valid(
        slot, boundary, reason, slots_completed, wds_drains):
    if slot == -1:
        return (
            boundary == b"entry" and slots_completed == 0 and
            ((reason == b"wds-drain" and wds_drains == 0) or
             (reason == b"clock" and wds_drains == 1))
        )
    if 0 <= slot < 16:
        if slots_completed != slot:
            return False
        if boundary == b"slot-start":
            before = 1 if slot == 0 else 2 * slot
            if reason == b"clock":
                return wds_drains == before
            if reason == b"deadline":
                return wds_drains in {before, before + (slot != 0)}
            if reason == b"wds-drain":
                return slot != 0 and wds_drains == before
            if reason == b"imsa-drain":
                return wds_drains == before + (slot != 0)
            return False
        if boundary == b"slot-post-subslots":
            before = 2 * slot + 1
            if reason == b"deadline":
                return wds_drains in {before, before + 1}
            if reason == b"wds-drain":
                return wds_drains == before
            if reason == b"imsa-drain":
                return wds_drains == before + 1
        return False
    if slot == 16 and boundary == b"window-end" and slots_completed == 16:
        if reason == b"deadline":
            return wds_drains in {32, 33}
        if reason == b"wds-drain":
            return wds_drains == 32
        if reason in {b"imsa-drain", b"transaction"}:
            return wds_drains == 33
    return False

def final_invalid_failure_valid(value, pre_status):
    match = FINAL_INVALID_FAILURE.match(value)
    if match is None:
        return False
    (
        slot, boundary, reason, failed_check, slots_completed, wds_drains,
        ims_wds_transaction,
    ) = match.groups()
    slot, slots_completed, wds_drains, ims_wds_transaction = map(
        int, (slot, slots_completed, wds_drains, ims_wds_transaction)
    )
    remainder = value[match.end():]
    if failed_check == b"bootstrap-init-nas-primary":
        if NAS_PRIMARY_FAILURE_SUFFIX.fullmatch(remainder) is None:
            return False
        phase = re.search(
            rb" nas_primary_failure_phase=([^ ]+)", remainder
        ).group(1)
        outcome = re.search(
            rb" nas_primary_failure_outcome=([^ \n]+)", remainder
        ).group(1)
        if (phase == b"bind-open") != (outcome == b"lookup-failed"):
            return False
    elif failed_check == b"post-nas-health":
        if POST_NAS_FAILURE_SUFFIX.fullmatch(remainder) is None:
            return False
    elif remainder != b"\n":
        return False
    if failed_check != b"none":
        if pre_status == b"3":
            if (
                    failed_check in PRE_NOT_ATTEMPTED_TRANSACTION_ZERO_CHECKS
                    and ims_wds_transaction != 0):
                return False
            if (
                    failed_check in PRE_NOT_ATTEMPTED_TRANSACTION_SEVEN_CHECKS
                    and ims_wds_transaction != 7):
                return False
            if (
                    failed_check == b"post-dfs-settings-link" and
                    ims_wds_transaction not in {7, 8}):
                return False
            if (
                    failed_check == b"ims-owner-dfs-wds" and
                    ims_wds_transaction == 8):
                return False
        allowed = (
            PRE_NOT_ATTEMPTED_FAILED_CHECKS if pre_status == b"3" else
            ({
                *PRE_NOT_ATTEMPTED_FAILED_CHECKS,
                b"post-general-wds", b"post-nas-health",
            } - PRE_COMPLETION_IMPOSSIBLE_FAILED_CHECKS)
        )
        return (
            failed_check in allowed and reason == b"prerequisite" and
            slot == -1 and boundary == b"entry" and
            slots_completed == 0 and wds_drains == 0 and
            (pre_status == b"3" or ims_wds_transaction == 8)
        )
    return (
        pre_status == b"0" and ims_wds_transaction == 8 and
        final_runtime_failure_valid(
            slot, boundary, reason, slots_completed, wds_drains
        )
    )

def final_continuity_failure_valid(value, pre_status):
    match = FINAL_CONTINUITY_FAILURE.fullmatch(value)
    if match is None or pre_status != b"0":
        return False
    (
        attempt, boundary, status, reconfiguration, wrong_family, recovered,
        current_connected, malformed, drain, cause_shape, basic_end,
        verbose_type, verbose_end, bearer_age, final_age, slots_completed,
        wds_drains,
    ) = match.groups()
    attempt, slots_completed, wds_drains = map(
        int, (attempt, slots_completed, wds_drains)
    )
    flags = tuple(map(
        int,
        (reconfiguration, wrong_family, recovered, current_connected,
         malformed, drain),
    ))
    if boundary == b"entry" and attempt == -1:
        expected_progress = (0, 0)
        expected_final_age = b"absent"
        minimum_bearer_age = 13
    elif boundary == b"slot-start" and 1 <= attempt < 16:
        expected_progress = (attempt, 2 * attempt)
        expected_final_age = str(attempt).encode("ascii")
        minimum_bearer_age = (68 + 3 * attempt) // 5
    elif boundary == b"slot-post-subslots" and 0 <= attempt < 16:
        expected_progress = (attempt, 2 * attempt + 1)
        expected_final_age = str(attempt).encode("ascii")
        minimum_bearer_age = (70 + 3 * attempt) // 5
    elif boundary == b"window-end" and attempt == 16:
        expected_progress = (16, 32)
        expected_final_age = b"16plus"
        minimum_bearer_age = 23
    else:
        return False
    if (slots_completed, wds_drains) != expected_progress:
        return False
    if status in NONCONNECTED_STATUS_CLASSES:
        if bearer_age == b"absent" or final_age != expected_final_age:
            return False
        if (
                bearer_age != b"24plus" and
                int(bearer_age) < minimum_bearer_age):
            return False
    elif status == b"connected":
        if bearer_age != b"absent" or final_age != b"absent":
            return False
    else:
        return False
    if not cause_shape_reachable(
            cause_shape, basic_end, verbose_type, verbose_end):
        return False
    if status in NONCONNECTED_STATUS_CLASSES:
        if flags[3] == 1 and flags[2] != 1:
            return False
    elif (
            flags[3] != 1 or flags[2] != 0 or
            not any((flags[0], flags[1], flags[4]))):
        return False
    return (
        (status in NONCONNECTED_STATUS_CLASSES or cause_shape == b"none") and
        (status in NONCONNECTED_STATUS_CLASSES or basic_end == b"absent") and
        (status in NONCONNECTED_STATUS_CLASSES or verbose_type == b"absent")
    )

def downstream_failure_base_valid(value, pre_status):
    if value.startswith(
            b"native IMS diagnostic reduction failed "
            b"code=imsa_final_observation_invalid "):
        return final_invalid_failure_valid(value, pre_status)
    if value.startswith(
            b"native IMS diagnostic reduction failed "
            b"code=ims_wds_continuity_invalid phase=final-observation "):
        return final_continuity_failure_valid(value, pre_status)
    return False

def downstream_pre_suffix_base(value):
    match = DOWNSTREAM_PRE_SUFFIX.search(value)
    if match is None:
        return None
    (
        strategy, status, post_delay, slots, checkpoints, wds_drains,
        requests, successes, present, transaction_delta, final_transaction,
        legacy_nas_attempts,
    ) = match.groups()
    observed = tuple(
        map(
            int,
            (
                post_delay, slots, checkpoints, wds_drains, requests,
                successes, present, transaction_delta, final_transaction,
            ),
        )
    )
    if status == b"0":
        expected = (
            (1, 60, 61, 2, 60, 60, 60, 60, 63)
            if strategy == b"query-imsa-registration-60x1s"
            else (1, 60, 61, 2, 0, 0, 0, 0, 3)
        )
        if observed != expected:
            return None
    elif observed[:8] != (0, 0, 0, 0, 0, 0, 0, 0) or not (
            0 <= observed[8] <= 3):
        return None
    base = value[:match.start()] + b"\n"
    if DOWNSTREAM_PRE_SUFFIX_FIELD.search(base) is not None:
        return None
    legacy_nas_attempts = int(legacy_nas_attempts)
    failed_check = re.search(rb" failed_check=([a-z0-9-]+)(?= |\n)", base)
    failed_check = None if failed_check is None else failed_check.group(1)
    if not downstream_failure_base_valid(base, status):
        return None
    if status == b"3":
        if (
            not base.startswith(
                b"native IMS diagnostic reduction failed "
                b"code=imsa_final_observation_invalid "
                b"strategy=quiet-wds-rx-16x3s slot=-1 boundary=entry "
                b"reason=prerequisite "
            )
            or failed_check not in PRE_NOT_ATTEMPTED_FAILED_CHECKS
            or (
                failed_check in
                PRE_NOT_ATTEMPTED_IMSA_TRANSACTION_THREE_CHECKS
                and observed[8] != 3
            )
        ):
            return None
    elif failed_check in PRE_COMPLETION_IMPOSSIBLE_FAILED_CHECKS:
        return None
    if failed_check == b"post-nas-health":
        post_attempts = re.search(rb" post_nas_attempts=(0|[1-7])\n\Z", base)
        if (post_attempts is None or
                int(post_attempts.group(1)) != legacy_nas_attempts):
            return None
    if failed_check == b"uim-data-plane-dms" and legacy_nas_attempts != 0:
        return None
    after_health = {
        b"none",
        b"entry-imsa-fd", b"entry-ims-wds-fd",
        b"entry-imsa-transaction-mismatch",
        b"entry-ims-wds-transaction-not-8", b"entry-observer-unseen",
        b"entry-observer-transition", b"entry-observer-malformed",
        b"entry-observer-reconfiguration", b"entry-observer-wrong-family",
        b"entry-observer-failed", b"entry-observer-not-current",
    }
    if (failed_check in after_health or base.startswith(
            b"native IMS diagnostic reduction failed "
            b"code=ims_wds_continuity_invalid phase=final-observation ")) and (
            legacy_nas_attempts == 0):
        return None
    return base

def pre_window_failure_valid(match):
    if match is None:
        return False
    (
        strategy, slot, boundary, reason, failed_check, status,
        completed, checkpoints, wds_drains, requests, successes, present,
        nonzero, transaction, *failure_projection,
    ) = match.groups()
    wds_projection = failure_projection[:12]
    entry_failure_class, entry_indications_consumed = failure_projection[12:]
    slot, status, completed, checkpoints, wds_drains = map(
        int, (slot, status, completed, checkpoints, wds_drains)
    )
    requests, successes, present, nonzero, transaction = map(
        int, (requests, successes, present, nonzero, transaction)
    )
    expected_reason = {
        b"internal-contract": b"internal-contract",
        b"entry-imsa-drain": b"imsa-drain",
        b"entry-wds-drain": b"wds-drain",
        b"entry-wds-continuity": b"wds-continuity",
        b"origin-clock": b"clock",
        b"slot-start-clock": b"clock",
        b"slot-start-deadline": b"deadline",
        b"registration-send": b"registration-transport",
        b"registration-response": b"registration-response",
        b"registration-missing": b"registration-missing",
        b"registration-nonzero": b"registration-nonzero",
        b"request-window-rx": b"imsa-drain",
        b"request-window-deadline": b"deadline",
        b"slot-end-rx": b"imsa-drain",
        b"slot-end-deadline": b"deadline",
        b"unexpected-response": b"unexpected-response",
        b"transaction": b"transaction",
        b"cutoff-clock": b"clock",
        b"cutoff-wds-drain": b"wds-drain",
        b"cutoff-wds-continuity": b"wds-continuity",
        b"post-delay-clock": b"clock",
        b"post-delay-deadline": b"deadline",
    }
    if reason != expected_reason[failed_check]:
        return False
    entry_failure = failed_check == b"entry-imsa-drain"
    if entry_failure != (entry_failure_class is not None):
        return False
    if entry_failure:
        indications_consumed = int(entry_indications_consumed)
        if ((entry_failure_class == b"indication-cap") !=
                (indications_consumed == 64)):
            return False
    if (reason == b"wds-continuity") != (status == 2):
        return False
    wds_failed_checks = {
        b"entry-wds-drain", b"entry-wds-continuity",
        b"cutoff-wds-drain", b"cutoff-wds-continuity",
    }
    if (failed_check in wds_failed_checks) != (wds_projection[0] is not None):
        return False
    if wds_projection[0] is not None:
        (
            wds_status, reconfiguration, wrong_family, recovered,
            current_connected, malformed, drain, cause_shape, basic_end,
            verbose_type, verbose_end, bearer_age,
        ) = wds_projection
        flags = tuple(map(
            int,
            (
                reconfiguration, wrong_family, recovered, current_connected,
                malformed, drain,
            ),
        ))
        reconfiguration, wrong_family, recovered, current_connected, malformed, drain = flags
        verbose_end_by_type = {
            b"absent": {b"absent"},
            b"internal": {
                b"pdn-inactivity-timer", b"mpit-expired",
                b"network-initiated", b"app-preempted", b"data-policy",
                b"radio-mobility", b"resource-interface", b"other",
            },
            b"3gpp": {
                b"regular-deactivation", b"filter-tft", b"auth-profile",
                b"protocol", b"other",
            },
            b"mip": {b"other"},
            b"cm": {
                b"pdn-inactivity-timer", b"protocol-timeout", b"client-end",
                b"regular-deactivation", b"explicit-deactivation",
                b"radio-mobility", b"other",
            },
            b"ppp": {b"other"},
            b"ehrpd": {b"other"},
            b"ipv6": {b"other"},
            b"other": {b"other"},
        }
        basic_present = basic_end != b"absent"
        verbose_present = verbose_type != b"absent"
        cause_reachable = (
            verbose_end in verbose_end_by_type[verbose_type]
            and {
                b"none": (False, False), b"basic": (True, False),
                b"verbose": (False, True), b"both": (True, True),
            }[cause_shape] == (basic_present, verbose_present)
        )
        nonconnected = wds_status in {
            b"unknown", b"disconnected", b"suspended", b"authenticating",
            b"reserved", b"mixed",
        }
        if (
                failed_check == b"cutoff-wds-continuity" and nonconnected and
                (bearer_age == b"absent" or (
                    bearer_age != b"24plus" and int(bearer_age) < 12))):
            return False
        cause_state_reachable = cause_reachable and (
            (nonconnected and bearer_age != b"absent")
            or (
                not nonconnected and cause_shape == b"none"
                and bearer_age == b"absent"
            )
        )
        state_reachable = (
            wds_status != b"none"
            and not (wds_status == b"connected" and current_connected != 1)
            and not (wds_status == b"connected" and recovered != 0)
            and not (nonconnected and current_connected == 1 and recovered != 1)
            and cause_state_reachable
        )
        semantic = (
            bool(reconfiguration or wrong_family or malformed)
            if wds_status == b"connected"
            else malformed == 1 if wds_status == b"none" else nonconnected
        )
        drain_failure = drain == 1 and not semantic
        expected_semantic = failed_check.endswith(b"-continuity")
        if (
            not state_reachable
            or expected_semantic != semantic
            or (not expected_semantic and not drain_failure)
        ):
            return False
    query = strategy == b"query-imsa-registration-60x1s"
    progress = (
        completed, checkpoints, wds_drains, requests, successes, present,
        nonzero, transaction,
    )
    def base(slots, drains=1):
        count = slots if query else 0
        return (
            slots, slots + 1, drains, count, count, count, 0,
            3 + slots if query else 3,
        )
    zero = (0, 0, 0, 0, 0, 0, 0, 3)
    entry_wds = (0, 1, 0, 0, 0, 0, 0, 3)
    if failed_check == b"internal-contract":
        return (
            slot == -1 and boundary == b"entry" and
            progress[:7] == zero[:7] and 0 <= transaction <= 3
        )
    if failed_check == b"entry-imsa-drain":
        return slot == -1 and boundary == b"entry" and progress == zero
    if failed_check in {b"entry-wds-drain", b"entry-wds-continuity"}:
        return slot == -1 and boundary == b"entry" and progress == entry_wds
    if failed_check == b"origin-clock":
        return slot == -1 and boundary == b"entry" and progress == base(0)
    full = base(60)
    if failed_check in {
        b"cutoff-clock", b"cutoff-wds-drain", b"cutoff-wds-continuity",
    }:
        return slot == 60 and boundary == b"window-end" and progress == full
    if failed_check in {b"post-delay-clock", b"post-delay-deadline"}:
        return slot == 60 and boundary == b"post-delay" and progress == base(60, 2)
    if failed_check == b"transaction" and slot == 60:
        return boundary == b"window-end" and progress == full
    if slot != completed or not 0 <= completed < 60:
        return False
    current = base(completed)
    if query:
        sent = (
            completed, completed + 1, 1, completed + 1, completed,
            completed, 0, completed + 4,
        )
        missing = (
            completed, completed + 1, 1, completed + 1, completed + 1,
            completed, 0, completed + 4,
        )
        valid = (
            completed, completed + 1, 1, completed + 1, completed + 1,
            completed + 1, 0, completed + 4,
        )
        nonzero_progress = (*valid[:6], 1, valid[7])
    else:
        sent = missing = valid = nonzero_progress = None
    if failed_check in {b"slot-start-clock", b"slot-start-deadline"}:
        return boundary == b"slot-start" and progress == current
    if failed_check == b"registration-send":
        return query and boundary == b"slot-start" and progress == current
    if failed_check == b"registration-response":
        return query and boundary == b"request-window" and progress == sent
    if failed_check == b"registration-missing":
        return query and boundary == b"request-window" and progress == missing
    if failed_check == b"registration-nonzero":
        return query and boundary == b"request-window" and progress == nonzero_progress
    allowed = {sent, valid} if query else {current}
    if failed_check in {b"request-window-rx", b"request-window-deadline"}:
        return boundary == b"request-window" and progress in allowed
    if failed_check in {b"slot-end-rx", b"slot-end-deadline"}:
        return boundary == b"slot-end" and progress == (valid if query else current)
    if failed_check == b"unexpected-response":
        return boundary in {b"request-window", b"slot-end"} and progress in allowed
    if failed_check == b"transaction":
        return (
            boundary == b"slot-start" and progress == current
        ) or (
            query and boundary == b"request-window" and progress == sent
        )
    return False

def post_nas_failure_valid(match):
    if match is None:
        return False
    phase, outcome, attempts = match.groups()
    if phase == b"open":
        return outcome == b"lookup-failed" and attempts == b"0"
    if phase == b"bind":
        return outcome in {
            b"transport-failed", b"response-status-1",
            b"response-status-minus-1",
        } and attempts == b"0"
    return outcome in {
        b"transport-failed", b"response-status-1",
        b"response-status-minus-1", b"tlv-missing", b"tlv-duplicate",
        b"tlv-malformed", b"enum-invalid",
    } and attempts != b"0"

def closed_reducer_status(value):
    if CLOSED_REDUCER_STATUS.fullmatch(value) is None:
        return False
    if (OBSOLETE_V17_FINAL_FIELD.search(value) is not None or
            OBSOLETE_V17_FINAL_CHECK.search(value) is not None):
        return False
    if b"code=imsa_pre_window_invalid" in value:
        return pre_window_failure_valid(PRE_WINDOW_FAILURE.fullmatch(value))
    if b"code=imsa_pre_window_shape" in value:
        return value == (
            b"native IMS diagnostic reduction failed "
            b"code=imsa_pre_window_shape\n"
        )
    if b"code=imsa_pre_window_order" in value:
        return value == (
            b"native IMS diagnostic reduction failed "
            b"code=imsa_pre_window_order\n"
        )
    downstream = (
        value.startswith(
            b"native IMS diagnostic reduction failed "
            b"code=imsa_final_observation_invalid "
        )
        or value.startswith(
            b"native IMS diagnostic reduction failed "
            b"code=ims_wds_continuity_invalid phase=final-observation "
        )
    )
    downstream_code = DOWNSTREAM_FAILURE_CODE.match(value) is not None
    if downstream:
        value = downstream_pre_suffix_base(value)
        if value is None:
            return False
    elif downstream_code:
        return False
    elif DOWNSTREAM_PRE_SUFFIX_FIELD.search(value) is not None:
        return False
    if OLD_POST_NAS_FAILED_CHECK.search(value) is not None:
        return False
    primary_checks = NAS_PRIMARY_FAILED_CHECK.findall(value)
    projection_fields = NAS_PRIMARY_FAILURE_FIELD.findall(value)
    post_checks = POST_NAS_FAILED_CHECK.findall(value)
    post_fields = POST_NAS_FAILURE_FIELD.findall(value)
    if primary_checks and post_checks:
        return False
    if primary_checks:
        return (
            len(primary_checks) == 1
            and not post_fields
            and projection_fields in (
            [
                b" nas_primary_failure_phase=",
                b" nas_primary_failure_outcome=",
            ],
            [
                b" nas_primary_failure_phase=",
                b" nas_primary_failure_outcome=",
                b" nas_primary_failure_qmi_error_class=",
            ],
            [
                b" nas_primary_failure_phase=",
                b" nas_primary_failure_outcome=",
                b" nas_primary_failure_qmi_error_class=",
                b" nas_primary_failure_qmi_error_detail=",
            ],
        )
            and NAS_PRIMARY_FAILURE_SUFFIX.search(value) is not None
        )
    if post_checks:
        return (
            len(post_checks) == 1
            and not projection_fields
            and post_fields == [
                b" post_nas_failure_phase=",
                b" post_nas_failure_outcome=",
                b" post_nas_attempts=",
            ]
            and post_nas_failure_valid(POST_NAS_FAILURE_SUFFIX.search(value))
        )
    return not projection_fields and not post_fields

def fail():
    raise RuntimeError

def child_status_value(value):
    return None if value == "absent" else int(value)

def classify_child_outcome(acm_status, reducer_status, validation):
    if reducer_status == 1 and validation == "closed":
        return (
            "reducer-closed" if acm_status == 0
            else "reducer-closed-acm-auxiliary-failure"
        )
    if acm_status == 0 and reducer_status == 0 and validation == "empty":
        return "joined-clean"
    if acm_status == 0:
        return "reducer-unclosed"
    if reducer_status == 0 and validation == "empty":
        return "acm-failed"
    return "dual-failed"

def fields(value):
    return (
        value.st_dev, value.st_ino, value.st_mode, value.st_nlink,
        value.st_uid, value.st_gid, value.st_size, value.st_mtime_ns,
        value.st_ctime_ns,
    )

def open_directory(path=None, *, name=None, parent=None):
    flags = (os.O_RDONLY | os.O_DIRECTORY | getattr(os, "O_CLOEXEC", 0)
             | getattr(os, "O_NOFOLLOW", 0))
    fd = os.open(path if parent is None else name, flags,
                 **({} if parent is None else {"dir_fd": parent}))
    value = os.fstat(fd)
    if (not stat.S_ISDIR(value.st_mode) or value.st_uid != os.geteuid()
            or stat.S_IMODE(value.st_mode) != 0o700):
        os.close(fd)
        fail()
    return fd

def snapshot_output(directory_fd, name, limit):
    flags = (os.O_RDONLY | getattr(os, "O_CLOEXEC", 0)
             | getattr(os, "O_NOFOLLOW", 0)
             | getattr(os, "O_NONBLOCK", 0))
    try:
        fd = os.open(name, flags, dir_fd=directory_fd)
    except FileNotFoundError:
        return "absent", "absent", None
    try:
        before = os.fstat(fd)
        if (not stat.S_ISREG(before.st_mode) or before.st_uid != os.geteuid()
                or before.st_nlink != 1
                or stat.S_IMODE(before.st_mode) != 0o600
                or before.st_size > limit):
            fail()
        digest = hashlib.sha256()
        chunks = []
        consumed = 0
        while True:
            block = os.read(fd, min(64 * 1024, limit - consumed + 1))
            if not block:
                break
            consumed += len(block)
            if consumed > limit:
                fail()
            digest.update(block)
            chunks.append(block)
        os.fsync(fd)
        after = os.fstat(fd)
        if fields(before) != fields(after) or consumed != before.st_size:
            fail()
        return str(consumed), digest.hexdigest(), b"".join(chunks)
    finally:
        os.close(fd)

def write_all(fd, payload):
    written = 0
    while written < len(payload):
        count = os.write(fd, payload[written:])
        if count <= 0:
            fail()
        written += count

def create_exclusive(directory_fd, name, payload):
    flags = (os.O_WRONLY | os.O_CREAT | os.O_EXCL
             | getattr(os, "O_CLOEXEC", 0)
             | getattr(os, "O_NOFOLLOW", 0))
    fd = os.open(name, flags, 0o600, dir_fd=directory_fd)
    complete = False
    try:
        write_all(fd, payload)
        value = os.fstat(fd)
        if (not stat.S_ISREG(value.st_mode) or value.st_uid != os.geteuid()
                or value.st_nlink != 1
                or stat.S_IMODE(value.st_mode) != 0o600):
            fail()
        os.fsync(fd)
        complete = True
    finally:
        os.close(fd)
        if not complete:
            try:
                os.unlink(name, dir_fd=directory_fd)
            except OSError:
                pass

def verify_published_receipt(directory_fd, name, payload):
    flags = (os.O_RDONLY | getattr(os, "O_CLOEXEC", 0)
             | getattr(os, "O_NOFOLLOW", 0)
             | getattr(os, "O_NONBLOCK", 0))
    fd = os.open(name, flags, dir_fd=directory_fd)
    try:
        before = os.fstat(fd)
        if (not stat.S_ISREG(before.st_mode)
                or before.st_uid != os.geteuid()
                or before.st_nlink != 1
                or stat.S_IMODE(before.st_mode) != 0o600
                or before.st_size != len(payload)):
            fail()
        chunks = []
        remaining = len(payload) + 1
        while remaining:
            block = os.read(fd, remaining)
            if not block:
                break
            chunks.append(block)
            remaining -= len(block)
        if b"".join(chunks) != payload:
            fail()
        os.fsync(fd)
        if fields(before) != fields(os.fstat(fd)):
            fail()
    finally:
        os.close(fd)

def existing_pointer_is_safe(directory_fd, name):
    try:
        value = os.stat(name, dir_fd=directory_fd, follow_symlinks=False)
    except FileNotFoundError:
        return
    if (not stat.S_ISREG(value.st_mode) or value.st_uid != os.geteuid()
            or value.st_nlink != 1 or stat.S_IMODE(value.st_mode) != 0o600
            or value.st_size > 4096):
        fail()

def retire_regular(directory_fd, name, limit, expected=None):
    flags = (os.O_RDONLY | getattr(os, "O_CLOEXEC", 0)
             | getattr(os, "O_NOFOLLOW", 0)
             | getattr(os, "O_NONBLOCK", 0))
    try:
        fd = os.open(name, flags, dir_fd=directory_fd)
    except FileNotFoundError:
        return False
    try:
        before = os.fstat(fd)
        if (not stat.S_ISREG(before.st_mode)
                or before.st_uid != os.geteuid()
                or before.st_nlink != 1
                or stat.S_IMODE(before.st_mode) != 0o600
                or before.st_size > limit):
            fail()
        chunks = []
        consumed = 0
        while True:
            block = os.read(fd, min(64 * 1024, limit - consumed + 1))
            if not block:
                break
            consumed += len(block)
            if consumed > limit:
                fail()
            chunks.append(block)
        after = os.fstat(fd)
        if fields(before) != fields(after) or consumed != before.st_size:
            fail()
        if expected is not None and b"".join(chunks) != expected:
            return False
        path_value = os.stat(name, dir_fd=directory_fd, follow_symlinks=False)
        if fields(before) != fields(path_value):
            fail()
        os.unlink(name, dir_fd=directory_fd)
        os.fsync(directory_fd)
        return True
    finally:
        os.close(fd)

try:
    (evidence_root, run_root, stamp, run_root_id, runs_root_id,
     evidence_root_id, primary_status, final_status,
     restore_required, stock_state, acm_exit_status, reducer_exit_status,
     reducer_status_validation, child_outcome, experiment, pre_strategy,
     admission_sha, stock_kernel_sha, image_sha, identity_sha, runner_sha,
     reducer_sha) = sys.argv[1:]
    if (not os.path.isabs(evidence_root) or not os.path.isabs(run_root)
            or os.path.dirname(evidence_root) != os.path.join(run_root, "runs")
            or os.path.basename(evidence_root) in {"", ".", ".."}
            or STAMP.fullmatch(stamp) is None
            or any(re.fullmatch(r"[0-9]+:[0-9]+", value) is None
                   for value in (run_root_id, runs_root_id, evidence_root_id))
            or not primary_status.isdecimal()
            or not final_status.isdecimal()
            or not 0 <= int(primary_status) <= 255
            or not 0 <= int(final_status) <= 255
            or restore_required not in {"true", "false"}
            or stock_state not in {
                "restored-and-proved", "unchanged-and-proved", "unverified"
            }
            or EXIT_STATUS.fullmatch(acm_exit_status) is None
            or EXIT_STATUS.fullmatch(reducer_exit_status) is None
            or any(
                value != "absent" and not 0 <= int(value) <= 255
                for value in (acm_exit_status, reducer_exit_status)
            )
            or reducer_status_validation not in REDUCER_STATUS_VALIDATIONS
            or child_outcome not in CHILD_OUTCOMES
            or experiment != EXPERIMENT
            or pre_strategy not in PRE_STRATEGIES
            or re.fullmatch(r"[0-9a-f]{64}", admission_sha) is None
            or re.fullmatch(r"[0-9a-f]{64}", stock_kernel_sha) is None
            or any(HASH.fullmatch(value) is None for value in (
                image_sha, identity_sha, runner_sha, reducer_sha))):
        fail()
    acm_status_value = child_status_value(acm_exit_status)
    reducer_status_value = child_status_value(reducer_exit_status)
    if child_outcome == "not-started":
        if (acm_status_value is not None or reducer_status_value is not None
                or reducer_status_validation != "not-checked"):
            fail()
    elif child_outcome == "cleanup-terminated":
        if (acm_status_value is None and reducer_status_value is None
                or (reducer_status_value is None
                    and reducer_status_validation != "not-checked")
                or (reducer_status_value is not None
                    and reducer_status_validation == "not-checked")):
            fail()
    elif (acm_status_value is None or reducer_status_value is None
            or reducer_status_validation == "not-checked"
            or child_outcome != classify_child_outcome(
                acm_status_value,
                reducer_status_value,
                reducer_status_validation,
            )):
        fail()

    run_fd = open_directory(run_root)
    try:
        if f"{os.fstat(run_fd).st_dev}:{os.fstat(run_fd).st_ino}" != run_root_id:
            fail()
        runs_fd = open_directory(name="runs", parent=run_fd)
        try:
            if (f"{os.fstat(runs_fd).st_dev}:{os.fstat(runs_fd).st_ino}"
                    != runs_root_id):
                fail()
            evidence_fd = open_directory(
                name=os.path.basename(evidence_root), parent=runs_fd)
            try:
                if (f"{os.fstat(evidence_fd).st_dev}:{os.fstat(evidence_fd).st_ino}"
                        != evidence_root_id):
                    fail()
                # A failure before the success pointer is durably committed is
                # not a success.  Retire any partial result and any pointer to
                # this exact run before publishing the closed failure receipt.
                retire_regular(evidence_fd, "result.txt", 128 * 1024)
                retire_regular(
                    run_fd, "LATEST", 4096,
                    expected=(evidence_root + "\n").encode("ascii"),
                )
                identities = {
                    name: snapshot_output(evidence_fd, name, limit)
                    for name, limit in OUTPUTS.items()
                }
                observed_reducer_status = identities["reducer-status.txt"][2]
                observed_summary = identities["ims-summary.txt"][2]
                if observed_reducer_status is None:
                    observed_validation = "absent"
                elif not observed_reducer_status:
                    observed_validation = "empty"
                elif (
                    len(observed_reducer_status) <= 4096
                    and closed_reducer_status(observed_reducer_status)
                    and observed_summary == b""
                ):
                    observed_validation = "closed"
                else:
                    observed_validation = "invalid"
                if (
                    reducer_status_validation == "closed"
                    and observed_validation != "closed"
                ) or (
                    reducer_status_validation == "invalid"
                    and observed_validation not in {"absent", "invalid"}
                ) or (
                    reducer_status_validation == "empty"
                    and observed_validation not in {"empty", "absent"}
                ) or (
                    reducer_status_validation == "not-checked"
                    and observed_validation not in {"empty", "absent"}
                ):
                    fail()
                if child_outcome in {
                    "reducer-closed",
                    "reducer-closed-acm-auxiliary-failure",
                }:
                    if ((child_outcome == "reducer-closed"
                         and acm_exit_status != "0")
                            or (child_outcome ==
                                "reducer-closed-acm-auxiliary-failure"
                                and acm_exit_status == "0")
                            or reducer_exit_status != "1"
                            or reducer_status_validation != "closed"):
                        fail()
                lines = (
                    "schema=nclear-rung17b-ims-diagnostic-failure-v5",
                    f"timestamp_utc={stamp}",
                    f"primary_exit_status={primary_status}",
                    f"final_exit_status={final_status}",
                    f"acm_exit_status={acm_exit_status}",
                    f"reducer_exit_status={reducer_exit_status}",
                    f"reducer_status_validation={reducer_status_validation}",
                    f"child_outcome={child_outcome}",
                    f"experiment={experiment}",
                    f"pre_strategy={pre_strategy}",
                    f"admission_sha256={admission_sha}",
                    f"expected_stock_kernel_sha256={stock_kernel_sha}",
                    f"image_sha256={image_sha}",
                    f"build_identity_sha256={identity_sha}",
                    f"runner_sha256={runner_sha}",
                    f"reducer_sha256={reducer_sha}",
                    "call_action=compile-time-disabled",
                    "target=diagnostic-none",
                    "target_credit=none",
                    f"restore_required={restore_required}",
                    f"stock_state={stock_state}",
                    f"fastboot_boot_bytes={identities['fastboot-boot.txt'][0]}",
                    f"fastboot_boot_sha256={identities['fastboot-boot.txt'][1]}",
                    f"ims_summary_bytes={identities['ims-summary.txt'][0]}",
                    f"ims_summary_sha256={identities['ims-summary.txt'][1]}",
                    f"launch_receipt_bytes={identities['launch-receipt.txt'][0]}",
                    f"launch_receipt_sha256={identities['launch-receipt.txt'][1]}",
                    f"reducer_status_bytes={identities['reducer-status.txt'][0]}",
                    f"reducer_status_sha256={identities['reducer-status.txt'][1]}",
                )
                payload = ("\n".join(lines) + "\n").encode("ascii")
                temporary = f".failure-result.{stamp}.{os.getpid()}"
                created = False
                try:
                    create_exclusive(evidence_fd, temporary, payload)
                    created = True
                    os.link(temporary, "failure-result.txt",
                            src_dir_fd=evidence_fd, dst_dir_fd=evidence_fd,
                            follow_symlinks=False)
                    os.unlink(temporary, dir_fd=evidence_fd)
                    created = False
                    verify_published_receipt(
                        evidence_fd, "failure-result.txt", payload)
                    os.fsync(evidence_fd)
                    os.fsync(runs_fd)
                finally:
                    if created:
                        try:
                            os.unlink(temporary, dir_fd=evidence_fd)
                        except OSError:
                            pass
            finally:
                os.close(evidence_fd)
        finally:
            os.close(runs_fd)

        latest_payload = (evidence_root + "\n").encode("ascii")
        latest_temporary = f".LATEST_FAILURE.{stamp}.{os.getpid()}"
        latest_created = False
        try:
            existing_pointer_is_safe(run_fd, "LATEST_FAILURE")
            create_exclusive(run_fd, latest_temporary, latest_payload)
            latest_created = True
            os.replace(latest_temporary, "LATEST_FAILURE",
                       src_dir_fd=run_fd, dst_dir_fd=run_fd)
            latest_created = False
            os.fsync(run_fd)
        finally:
            if latest_created:
                try:
                    os.unlink(latest_temporary, dir_fd=run_fd)
                except OSError:
                    pass
    finally:
        os.close(run_fd)
except (OSError, RuntimeError, ValueError):
    raise SystemExit(1)
PY
}

cleanup() {
    local status=$? primary_status restore_required=false
    local child_cleanup=false ephemerals_removed=true
    local stock_state=unverified

    primary_status="$status"

    trap - EXIT
    trap '' INT TERM HUP
    if [ -n "$ACM_PID" ]; then
        child_cleanup=true
        terminate_child_status ACM_PID ACM_EXIT_STATUS || status=1
    fi
    if [ -n "$REDUCER_PID" ]; then
        child_cleanup=true
        terminate_child_status REDUCER_PID REDUCER_EXIT_STATUS || status=1
    fi
    if [ "$REDUCER_EXIT_STATUS" != absent ] &&
            [ "$REDUCER_STATUS_VALIDATION" = not-checked ]; then
        if ! REDUCER_STATUS_VALIDATION="$(classify_reducer_status)"; then
            REDUCER_STATUS_VALIDATION=invalid
        fi
    fi
    if [ "$child_cleanup" = true ] || {
            [ "$CHILD_OUTCOME" = not-started ] &&
            { [ "$ACM_EXIT_STATUS" != absent ] ||
              [ "$REDUCER_EXIT_STATUS" != absent ]; }
        }; then
        CHILD_OUTCOME=cleanup-terminated
    fi
    if [ -n "$EVIDENCE_CANDIDATE" ]; then
        if [ "$EVIDENCE_CANDIDATE" = "$EVIDENCE_ROOT" ] &&
                [ -n "$EVIDENCE_ROOT_ID" ]; then
            # The ready transition consists of two shell assignments.  Once
            # the pinned identity is published, the directory belongs to the
            # normal failure-receipt path even if a signal lands between them.
            EVIDENCE_CANDIDATE=""
        elif ! rmdir -- "$EVIDENCE_CANDIDATE"; then
            status=1
            printf '%s\n' \
                "ERROR: incomplete evidence directory could not be retired" \
                >&2 || true
        fi
        EVIDENCE_CANDIDATE=""
    fi
    if [ -z "$EVIDENCE_ROOT" ]; then
        stock_state=not-applicable
    elif [ "$TEMP_BOOT_WAS_ARMED" -eq 1 ]; then
        restore_required=true
        if [ "$TEMP_BOOT" -eq 0 ] && ! stock_identity_matches; then
            # A prior mainline restoration is history, not current proof.  Put
            # cleanup back into its bounded restoration state machine.
            TEMP_BOOT=1
        fi
        if restore_stock; then
            stock_state=restored-and-proved
        else
            status=1
            printf '%s\n' \
                "ERROR: N-CLEAR exact-stock restoration was not proved" \
                >&2 || true
        fi
    elif stock_identity_matches; then
        stock_state=unchanged-and-proved
    else
        status=1
    fi

    for ephemeral in "$FIFO_PATH" "$BOOT_SNAPSHOT" "$REDUCER_SNAPSHOT" \
            "$SUCCESS_LATEST_TEMP"; do
        [ -n "$ephemeral" ] || continue
        if ! rm -f -- "$ephemeral" || [ -e "$ephemeral" ] || [ -L "$ephemeral" ]; then
            ephemerals_removed=false
            status=1
        fi
    done
    FIFO_PATH=""
    BOOT_SNAPSHOT=""
    REDUCER_SNAPSHOT=""
    SUCCESS_LATEST_TEMP=""

    if [ "$status" -ne 0 ] && [ -n "$EVIDENCE_ROOT" ] &&
            [ "$ephemerals_removed" = true ]; then
        if ! persist_failure_receipt "$primary_status" "$status" \
                "$restore_required" "$stock_state"; then
            printf '%s\n' \
                "ERROR: failed-run receipt was not durably published" \
                >&2 || true
        fi
    elif [ "$status" -ne 0 ] && [ -n "$EVIDENCE_ROOT" ]; then
        printf '%s\n' \
            "ERROR: failed-run ephemerals could not be retired" \
            >&2 || true
    fi
    exit "$status"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM HUP

verify_admission() {
    "${PYTHON_LAUNCH[@]}" - "$EXPECTED_ADMISSION_SHA256" \
        "$EXPECTED_EXPERIMENT" "$EXPECTED_PRE_STRATEGY" \
        "$ADMISSION" \
        boot_image "$BOOT_IMAGE" \
        build_identity "$BUILD_IDENTITY" \
        integration_inputs "$INTEGRATION_INPUTS" \
        qmi_binary "$QMI_BINARY" \
        qmi_source "$QMI_SOURCE" \
        payload "$PAYLOAD" \
        builder "$BUILDER" \
        runner "$0" \
        reducer "$REDUCER" \
        admission_tool "$ADMISSION_TOOL" \
        kernel_manifest "$KERNEL_MANIFEST" \
        builtin_initramfs_manifest "$BUILTIN_INITRAMFS_MANIFEST" <<'PY'
import hashlib
import json
import os
import stat
import sys

EXPECTED_ROLES = {
    "admission_tool", "boot_image", "build_identity", "builder",
    "builtin_initramfs_manifest", "integration_inputs", "kernel_manifest",
    "payload", "qmi_binary", "qmi_source", "reducer", "runner",
}
MAX_FILE_BYTES = 256 * 1024 * 1024
MAX_JSON_BYTES = 128 * 1024

def fail():
    raise SystemExit("rooted diagnostic admission verification failed")

def snapshot(path, retain=False):
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags)
    try:
        before = os.fstat(fd)
        if (not stat.S_ISREG(before.st_mode) or before.st_size > MAX_FILE_BYTES
                or before.st_uid != os.geteuid() or before.st_nlink != 1
                or before.st_mode & 0o022):
            fail()
        digest = hashlib.sha256()
        chunks = []
        consumed = 0
        while True:
            chunk = os.read(fd, min(1024 * 1024, MAX_FILE_BYTES - consumed + 1))
            if not chunk:
                break
            consumed += len(chunk)
            if consumed > MAX_FILE_BYTES:
                fail()
            digest.update(chunk)
            if retain:
                chunks.append(chunk)
        after = os.fstat(fd)
        fields = lambda value: (
            value.st_dev, value.st_ino, value.st_mode, value.st_nlink,
            value.st_uid, value.st_gid, value.st_size, value.st_mtime_ns,
            value.st_ctime_ns,
        )
        if fields(before) != fields(after) or consumed != before.st_size:
            fail()
        return b"".join(chunks), {"sha256": digest.hexdigest(), "size": consumed}
    finally:
        os.close(fd)

def strict_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            fail()
        result[key] = value
    return result

try:
    expected_sha, experiment, pre_strategy, admission_path, *role_args = sys.argv[1:]
    if len(role_args) % 2 or len(expected_sha) != 64:
        fail()
    paths = dict(zip(role_args[0::2], role_args[1::2]))
    if set(paths) != EXPECTED_ROLES:
        fail()
    raw, admission_identity = snapshot(admission_path, retain=True)
    if (len(raw) > MAX_JSON_BYTES or admission_identity["sha256"] != expected_sha
            or not raw.endswith(b"\n")):
        fail()
    document = json.loads(raw, object_pairs_hook=strict_object)
    canonical = (json.dumps(document, sort_keys=True, separators=(",", ":"),
                            ensure_ascii=True) + "\n").encode("ascii")
    if canonical != raw or set(document) != {
            "experiment", "files", "host_reduction", "safety", "schema",
            "pre_strategy"}:
        fail()
    if document["schema"] != "nclear-rung17b-ims-diagnostic-admission-v18":
        fail()
    if (experiment !=
            "ims-owner-passive-connected-sole-post-dfs-pre-imsa-60x1s-read-only"
            or document["experiment"] != experiment
            or document["pre_strategy"] != pre_strategy):
        fail()
    arm = {
        "query-imsa-registration-60x1s":
            (60, 60, 60, 0, 3, 60, 63, "required-zero"),
        "quiet-imsa-rx-60x1s":
            (0, 0, 0, 0, 3, 0, 3, "not-performed"),
    }.get(pre_strategy)
    if arm is None:
        fail()
    if (
        document["host_reduction"] != {
            "bootstrap_nas_primary_projection":
                "first-required-substep-qmi-error-class-detail-closed-v3",
            "producer_wire_delta": 1,
            "raw_retention": "forbidden",
        }
        or type(document["host_reduction"].get("producer_wire_delta")) is not int
    ):
        fail()
    if document["safety"] != {
        "call_action": "compile-time-disabled",
        "cellular_ui_publication": "disabled-diagnostic",
        "dial_literal": "invalid-diagnostic-sentinel",
        "target": "diagnostic-none",
        "producer_behavior_delta_from_v17": 1,
        "qmi_tx_wire_delta_from_v17": 0,
        "qmi_tx_schedule_delta_from_v17": 0,
        "imsa_rx_indication_contract":
            "registration-0x0023-service-0x0024-v1",
        "imsa_rx_allowlist_delta_from_v17":
            "query-ids-0x0020-0x0021-to-indication-ids-0x0023-0x0024-v1",
        "imsa_rx_payload_retention": "none",
        "imsa_rx_unknown_invalid": 1,
        "imsa_rx_entry_failure_projection": "closed-class-count-v1",
        "ims_owner_connected_indication_required": 1,
        "ims_owner_connection_status_request_count": 0,
        "ims_owner_immediate_settings_transaction": 0,
        "ims_owner_link_configuration_phase": "post-dfs",
        "ims_owner_post_dfs_settings_request_count": 1,
        "ims_owner_post_dfs_settings_transaction": 7,
        "ims_owner_total_settings_request_count": 1,
        "imsa_pre_window_strategy": pre_strategy,
        "imsa_pre_window_causal_target":
            "sixty-empty-imsa-registration-query-package-v1",
        "imsa_pre_window_causal_projection":
            "whole-request-response-pump-package-v1",
        "imsa_pre_window_schedule": "absolute-monotonic-v1",
        "imsa_pre_window_slots": 60,
        "imsa_pre_window_slot_ms": 1000,
        "imsa_pre_window_window_ms": 60000,
        "imsa_pre_window_request_deadline_ms": 900,
        "imsa_pre_window_max_lateness_ms": 100,
        "imsa_pre_window_imsa_entry_drain_count": 1,
        "imsa_pre_window_imsa_cutoff_drain_count": 60,
        "imsa_pre_window_imsa_drain_checkpoints": 61,
        "imsa_pre_window_imsa_indication_message_type": 4,
        "imsa_pre_window_imsa_entry_drain_indication_cap": 64,
        "imsa_pre_window_imsa_indication_cap_per_slot": 64,
        "imsa_pre_window_imsa_type4_cap_exhaustion": "invalid",
        "ims_wds_pre_window_entry_drain_count": 1,
        "ims_wds_pre_window_entry_required_clean": 1,
        "ims_wds_pre_window_cutoff_drain_count": 1,
        "ims_wds_pre_window_drain_count": 2,
        "ims_wds_pre_window_drain_iteration_cap": 64,
        "ims_wds_pre_window_drain_cap_exhaustion": "invalid",
        "ims_wds_pre_window_request_delta": 0,
        "ims_wds_pre_window_transaction_delta": 0,
        "ims_wds_pre_window_cutoff_offset_ms": 60000,
        "ims_wds_pre_window_max_lateness_ms": 100,
        "ims_wds_pre_window_event_time": "host-boundary-only",
        "ims_wds_pre_window_observation":
            "clean-entry-and-cutoff-rx-only-v1",
        "imsa_pre_window_endpoint_pump": "continues-after-response-v1",
        "imsa_pre_window_status_contract":
            "complete0-infrastructure-invalid1-semantic-continuity-invalid2-not-attempted3-v1",
        "imsa_pre_window_failure_reachability":
            "upstream-no-pre-status3-attempted-invalid-terminal-v1",
        "imsa_pre_window_registration_requests": arm[0],
        "imsa_pre_window_response_successes": arm[1],
        "imsa_pre_window_registration_present": arm[2],
        "imsa_pre_window_registration_nonzero": arm[3],
        "imsa_pre_window_initial_transaction": arm[4],
        "imsa_pre_window_transaction_delta": arm[5],
        "imsa_pre_window_final_transaction": arm[6],
        "imsa_pre_window_registration_observation": arm[7],
        "imsa_pre_reverse_filter_prepare": "skipped",
        "imsa_pre_reverse_filter_query": "skipped",
        "imsa_pre_reverse_filter_owner": "forbidden",
        "post_pre_delay_schedule": "absolute-monotonic-v1",
        "post_pre_delay_ms": 8000,
        "post_pre_delay_deadline_offset_ms": 68000,
        "ims_final_observation_continue_after_ready": 1,
        "ims_final_observation_expected_imsa_status": 4,
        "ims_final_observation_expected_status": 0,
        "ims_final_observation_imsa_registration_request_count": 0,
        "ims_final_observation_imsa_voice_request_count": 0,
        "ims_final_observation_ims_wds_request_delta": 0,
        "ims_final_observation_max_lateness_ms": 100,
        "ims_final_observation_prerequisite_classifier": "first-failing-v1",
        "ims_final_observation_readiness": "not-observed",
        "ims_final_observation_registration_deadline_offset_ms": 1000,
        "ims_final_observation_request_timeout_ms": 900,
        "ims_final_observation_schedule": "absolute-monotonic-v1",
        "ims_final_observation_slot_ms": 3000,
        "ims_final_observation_slots": 16,
        "ims_final_observation_strategy": "quiet-wds-rx-16x3s",
        "ims_final_observation_subslot_ms": 1000,
        "ims_final_observation_voice_deadline_offset_ms": 2000,
        "ims_final_observation_wds_cutoff_offset_ms": 48000,
        "ims_final_observation_wds_drain_count": 33,
        "ims_final_observation_wds_post_subslots_offset_ms": 2000,
        "ims_final_observation_wds_slot_start_offset_ms": 0,
        "ims_final_observation_window_ms": 48000,
        "ims_wds_failure_recovery_window_ms": 3000,
        "ims_wds_disconnect_cause_projection": "closed-v2-cm",
        "ims_wds_bearer_age_bucket_ms": 5000,
        "ims_wds_bearer_age_bucket_cap": "24plus",
        "ims_wds_final_age_bucket_ms": 3000,
        "ims_wds_final_age_bucket_cap": "16plus",
        "legacy_nas_health_contract":
            "terminal-serving-qmi-success-single-known-state-v1",
        "legacy_nas_attempts_output_contract":
            "terminal-attempt-count-1-through-7-v1",
        "legacy_nas_registration_role":
            "informational-closed-boolean-v1",
        "legacy_nas_terminal_contract": "closed-v1",
        "legacy_nas_max_attempts": 7,
        "legacy_nas_interval_ms": 8000,
        "legacy_nas_aux_queries_per_attempt": 3,
        "legacy_nas_auto_register_max_requests": 1,
        "legacy_nas_split_qmi_wire_delta": 0,
        "pdc_qms_contract": "bootstrap-vs-call-admission-v1",
        "runner_child_status_contract": "closed-reducer-primary-v2",
        "target_credit": "none",
        "wds_policy_settings_request_count": 0,
    }:
        fail()
    if not isinstance(document["files"], dict) or set(document["files"]) != EXPECTED_ROLES:
        fail()
    semantic_roles = {
        "admission_tool", "build_identity", "builtin_initramfs_manifest",
        "integration_inputs", "kernel_manifest",
    }
    rooted_snapshots = {}
    for role, path in paths.items():
        retained, identity = snapshot(path, retain=(role in semantic_roles))
        if document["files"].get(role) != identity:
            fail()
        rooted_snapshots[role] = (retained, identity)

    try:
        admitted_verifier = {
            "__name__": "admitted_nclear_ims_admission",
            "__file__": paths["admission_tool"],
        }
        exec(
            compile(
                rooted_snapshots["admission_tool"][0],
                paths["admission_tool"],
                "exec",
            ),
            admitted_verifier,
        )
        admitted_verifier["_validate_document"](
            document, experiment, pre_strategy, rooted_snapshots
        )
    except BaseException:
        fail()
    for role in ("boot_image", "build_identity", "reducer", "runner"):
        print(role + "=" + document["files"][role]["sha256"])
    print(
        "bootstrap_nas_primary_projection="
        + document["host_reduction"]["bootstrap_nas_primary_projection"]
    )
except (OSError, UnicodeError, ValueError, TypeError, KeyError):
    fail()
PY
}

positive_remaining_seconds() {
    local deadline="$1" now="$2" remaining
    remaining=$((deadline - now))
    # GNU timeout treats zero as unbounded, so the capture boundary must fail.
    [ "$remaining" -gt 0 ] || return 1
    printf '%s\n' "$remaining"
}

capture_reader_action() {
    case "$1" in
        # The Linux gadget can enumerate more than once.  EOF or an I/O error
        # closes only that tty generation; keep the FIFO writer alive.
        0|1) printf 'retry\n' ;;
        124) printf 'done\n' ;;
        *) return 1 ;;
    esac
}

capture_acm() {
    local deadline device device_path reader_action remaining reader_pid=""
    local reader_status saw_acm=0
    local -a matches

    capture_child_cleanup() {
        trap - EXIT
        trap '' INT TERM HUP
        [ -z "$reader_pid" ] || terminate_pid "$reader_pid" group
    }
    trap capture_child_cleanup EXIT
    trap 'exit 130' INT
    trap 'exit 143' TERM HUP
    deadline=$((SECONDS + CAPTURE_SECONDS))
    while [ "$SECONDS" -lt "$deadline" ]; do
        if [ "$saw_acm" = 1 ] && fastboot_usb_matches; then
            return 0
        fi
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
            remaining="$(positive_remaining_seconds "$deadline" "$SECONDS")" ||
                return 1
            setsid timeout "$remaining" stdbuf -o0 cat "${matches[0]}" &
            reader_pid=$!
            if wait "$reader_pid"; then
                reader_status=0
            else
                reader_status=$?
            fi
            reader_pid=""
            reader_action="$(capture_reader_action "$reader_status")" ||
                return "$reader_status"
            case "$reader_action" in
                retry) sleep 1; continue ;;
                done) return 0 ;;
                *) return 1 ;;
            esac
        fi
        sleep 1
    done
    return 1
}

classify_reducer_status() {
    "${PYTHON_LAUNCH[@]}" - "$EVIDENCE_ROOT" "$EVIDENCE_ROOT_ID" <<'PY'
import os
import re
import stat
import sys

CLOSED = re.compile(
    rb"native IMS diagnostic reduction failed code=[a-z0-9_]+"
    rb"(?: [a-z][a-z0-9_]*=(?:-?[0-9]+|[a-z0-9][a-z0-9-]*))*\n"
)
DOWNSTREAM_FAILURE_CODE = re.compile(
    rb"native IMS diagnostic reduction failed "
    rb"code=(?:imsa_final_observation_invalid|ims_wds_continuity_invalid)"
    rb"(?= |\n)"
)
NAS_PRIMARY_FAILED_CHECK = re.compile(
    rb" failed_check=bootstrap-init-nas-primary(?= |\n)"
)
NAS_PRIMARY_FAILURE_FIELD = re.compile(
    rb" nas_primary_failure_[a-z0-9_]+="
)
NAS_PRIMARY_FAILURE_SUFFIX = re.compile(
    rb" nas_primary_failure_phase=(?:bind-open|bind|serving|signal|event|"
    rb"system-info|indications|dual-standby|query-cc|query-4d|query-150|"
    rb"query-7e|query-7c) nas_primary_failure_outcome=(?:(?:lookup-failed|"
    rb"transport-failed|response-status-minus-1)|response-status-1 "
    rb"nas_primary_failure_qmi_error_class=(?:no-effect|unsupported-command|"
    rb"state-unavailable|other|request-invalid "
    rb"nas_primary_failure_qmi_error_detail=(?:malformed-message|"
    rb"missing-argument|argument-too-long|invalid-data-format|invalid-argument|"
    rb"invalid-operation)))\n\Z"
)
POST_NAS_FAILED_CHECK = re.compile(
    rb" failed_check=post-nas-health(?= |\n)"
)
OLD_POST_NAS_FAILED_CHECK = re.compile(
    rb" failed_check=post-nas-observation(?= |\n)"
)
POST_NAS_FAILURE_FIELD = re.compile(rb" post_nas_[a-z0-9_]+=")
POST_NAS_FAILURE_SUFFIX = re.compile(
    rb" post_nas_failure_phase=(open|bind|serving) "
    rb"post_nas_failure_outcome=(lookup-failed|transport-failed|"
    rb"response-status-1|response-status-minus-1|tlv-missing|tlv-duplicate|"
    rb"tlv-malformed|enum-invalid) post_nas_attempts=(0|[1-7])\n\Z"
)
# @ref LLP 0157#v18-imsa-message-identity-and-entry-drain-classification —
# only an exact entry IMSA drain failure carries the closed class/count suffix.
PRE_WINDOW_FAILURE = re.compile(
    rb"native IMS diagnostic reduction failed code=imsa_pre_window_invalid "
    rb"strategy=(query-imsa-registration-60x1s|quiet-imsa-rx-60x1s) "
    rb"slot=(-1|0|[1-9]|[1-5][0-9]|60) "
    rb"boundary=(entry|slot-start|request-window|slot-end|window-end|post-delay) "
    rb"reason=(internal-contract|clock|deadline|imsa-drain|unexpected-response|"
    rb"registration-transport|registration-response|registration-missing|"
    rb"registration-nonzero|transaction|wds-drain|wds-continuity|observer) "
    rb"failed_check=(internal-contract|entry-imsa-drain|entry-wds-drain|"
    rb"entry-wds-continuity|origin-clock|slot-start-clock|slot-start-deadline|"
    rb"registration-send|registration-response|registration-missing|"
    rb"registration-nonzero|request-window-rx|request-window-deadline|"
    rb"slot-end-rx|slot-end-deadline|unexpected-response|transaction|"
    rb"cutoff-clock|cutoff-wds-drain|cutoff-wds-continuity|post-delay-clock|"
    rb"post-delay-deadline) pre_window_status=([12]) "
    rb"slots_completed=(0|[1-9]|[1-5][0-9]|60) "
    rb"imsa_drain_checkpoints=(0|[1-9]|[1-5][0-9]|6[01]) "
    rb"ims_wds_drains=([0-2]) "
    rb"imsa_registration_requests=(0|[1-9]|[1-5][0-9]|60) "
    rb"imsa_response_successes=(0|[1-9]|[1-5][0-9]|60) "
    rb"imsa_registration_present=(0|[1-9]|[1-5][0-9]|60) "
    rb"imsa_registration_nonzero=([01]) "
    rb"imsa_next_transaction=(0|[1-9]|[1-5][0-9]|6[0-3]) "
    rb"ims_wds_next_transaction=8"
    rb"(?: status=(none|connected|unknown|disconnected|suspended|"
    rb"authenticating|reserved|mixed) reconfiguration=([01]) "
    rb"wrong_family=([01]) recovered=([01]) current_connected=([01]) "
    rb"malformed=([01]) drain=([01]) cause_shape=(none|basic|verbose|both) "
    rb"basic_end=(absent|client-end|network-end|regular-deactivation|"
    rb"filter-tft|other) verbose_type=(absent|mip|internal|cm|3gpp|ppp|"
    rb"ehrpd|ipv6|other) verbose_end=(absent|pdn-inactivity-timer|"
    rb"mpit-expired|network-initiated|app-preempted|regular-deactivation|"
    rb"data-policy|radio-mobility|resource-interface|filter-tft|auth-profile|"
    rb"protocol|protocol-timeout|client-end|explicit-deactivation|other) "
    rb"bearer_age_5s_bucket=(absent|[0-9]|1[0-9]|2[0-3]|24plus))?"
    rb"(?: entry_imsa_drain_failure_class=(receive-stopped|receive-transport|"
    rb"peer-mismatch|packet-oversize|wire-invalid|"
    rb"unexpected-indication|indication-cap|unexpected-bootstrap-bind-response|"
    rb"unexpected-bootstrap-indications-response|unexpected-other-response|"
    rb"unexpected-packet-type) entry_imsa_indications_consumed="
    rb"(0|[1-9]|[1-5][0-9]|6[0-4]))?\n\Z"
)
DOWNSTREAM_PRE_SUFFIX_FIELD = re.compile(
    rb" (?:pre_strategy|imsa_pre_window_status|imsa_pre_post_delay|"
    rb"imsa_pre_slots_completed|imsa_pre_drain_checkpoints|"
    rb"ims_wds_pre_window_drains|imsa_pre_registration_requests|"
    rb"imsa_pre_response_successes|imsa_pre_registration_present|"
    rb"imsa_pre_registration_nonzero|imsa_pre_transaction_delta|"
    rb"ims_wds_pre_window_transaction_delta|imsa_pre_final_transaction|"
    rb"legacy_nas_attempts)="
)
OBSOLETE_V17_FINAL_FIELD = re.compile(
    rb" (?:imsa_pre_(?:samples|registration_max)|"
    rb"pre_(?:samples|no_registration_observed|query_success|"
    rb"registration_present|registration_zero)|"
    rb"entry_imsa_transaction_(?:63))="
)
OBSOLETE_V17_FINAL_CHECK = re.compile(
    rb" failed_check=(?:pre-window-(?:registration|query)[a-z0-9-]*|"
    rb"entry-imsa-transaction-(?!mismatch(?= |\n))[a-z0-9-]+)(?= |\n)"
)
DOWNSTREAM_PRE_SUFFIX = re.compile(
    rb" pre_strategy=(query-imsa-registration-60x1s|quiet-imsa-rx-60x1s) "
    rb"imsa_pre_window_status=(0|3) imsa_pre_post_delay=([01]) "
    rb"imsa_pre_slots_completed=(0|60) imsa_pre_drain_checkpoints=(0|61) "
    rb"ims_wds_pre_window_drains=([02]) "
    rb"imsa_pre_registration_requests=(0|60) "
    rb"imsa_pre_response_successes=(0|60) "
    rb"imsa_pre_registration_present=(0|60) "
    rb"imsa_pre_registration_nonzero=0 "
    rb"imsa_pre_transaction_delta=(0|60) "
    rb"ims_wds_pre_window_transaction_delta=0 "
    rb"imsa_pre_final_transaction=(0|1|2|3|63) "
    rb"legacy_nas_attempts=(0|[1-7])\n\Z"
)
PRE_NOT_ATTEMPTED_FAILED_CHECKS = {
    b"bootstrap-init-syshealth", b"bootstrap-init-time-sync",
    b"bootstrap-init-pdc-primary", b"bootstrap-init-pdc-secondary",
    b"bootstrap-init-pdc-qms", b"bootstrap-init-voice-global",
    b"bootstrap-init-voice-secondary", b"bootstrap-init-voice-primary",
    b"bootstrap-init-imss-primary", b"bootstrap-init-imss-secondary",
    b"bootstrap-init-imsa", b"bootstrap-init-dfs-watch",
    b"bootstrap-init-nas-primary", b"bootstrap-init-nas-secondary",
    b"bootstrap-init-wds-primary", b"bootstrap-init-wds-secondary",
    b"bootstrap-init-dsd-secondary", b"bootstrap-init-dsd-primary",
    b"uim-data-plane-dpm", b"uim-data-plane-wda",
    b"uim-data-plane-ipa", b"uim-data-plane-uim-primary",
    b"uim-data-plane-uim-query", b"uim-data-plane-provisioning",
    b"uim-data-plane-dms", b"ims-owner-dfs-imss-rebind",
    b"ims-owner-dfs-dsd-secondary-rebind", b"ims-owner-dfs-admin-wds",
    b"ims-owner-dfs-dsd-primary-rebind", b"ims-owner-dfs-dsd-ims",
    b"ims-owner-dfs-control", b"ims-owner-dfs-wds",
    b"ims-owner-dfs-link-observer",
    b"ims-owner-dfs-wds-policy", b"ims-owner-dfs-ipa-filter",
    b"ims-owner-dfs-policy", b"post-dfs-settings-link",
}
# @ref LLP 0157#v18-imsa-message-identity-and-entry-drain-classification —
# status 0 already
# proves this producer dependency chain and its unchanged entry state.
PRE_COMPLETION_IMPOSSIBLE_FAILED_CHECKS = {
    b"internal-contract",
    b"bootstrap-init-dsd-secondary", b"bootstrap-init-dsd-primary",
    b"uim-data-plane-dpm", b"uim-data-plane-wda",
    b"uim-data-plane-ipa", b"uim-data-plane-dms",
    b"ims-owner-dfs-dsd-secondary-rebind", b"ims-owner-dfs-admin-wds",
    b"ims-owner-dfs-dsd-primary-rebind", b"ims-owner-dfs-dsd-ims",
    b"ims-owner-dfs-control", b"ims-owner-dfs-wds",
    b"ims-owner-dfs-qos-invariant", b"ims-owner-dfs-link-observer",
    b"ims-owner-dfs-wds-policy", b"ims-owner-dfs-ipa-filter",
    b"ims-owner-dfs-policy", b"post-dfs-settings-link",
    b"pre-window-incomplete", b"pre-window-dfs-socket-prepare",
    b"pre-window-dfs-socket-query", b"entry-imsa-fd",
    b"entry-ims-wds-fd", b"entry-imsa-transaction-mismatch",
    b"entry-ims-wds-transaction-not-8", b"entry-observer-unseen",
    b"entry-observer-transition", b"entry-observer-malformed",
    b"entry-observer-reconfiguration", b"entry-observer-wrong-family",
    b"entry-observer-failed", b"entry-observer-not-current",
}
PRE_NOT_ATTEMPTED_TRANSACTION_ZERO_CHECKS = {
    b"bootstrap-init-dsd-secondary", b"bootstrap-init-dsd-primary",
    b"uim-data-plane-dpm", b"uim-data-plane-wda", b"uim-data-plane-ipa",
    b"uim-data-plane-dms", b"ims-owner-dfs-dsd-secondary-rebind",
    b"ims-owner-dfs-admin-wds", b"ims-owner-dfs-dsd-primary-rebind",
    b"ims-owner-dfs-dsd-ims", b"ims-owner-dfs-control",
}
PRE_NOT_ATTEMPTED_TRANSACTION_SEVEN_CHECKS = {
    b"ims-owner-dfs-link-observer", b"ims-owner-dfs-wds-policy",
    b"ims-owner-dfs-ipa-filter", b"ims-owner-dfs-policy",
}
PRE_NOT_ATTEMPTED_IMSA_TRANSACTION_THREE_CHECKS = {
    b"bootstrap-init-dfs-watch", b"bootstrap-init-nas-primary",
    b"bootstrap-init-nas-secondary", b"bootstrap-init-wds-primary",
    b"bootstrap-init-wds-secondary", b"bootstrap-init-dsd-secondary",
    b"bootstrap-init-dsd-primary", b"uim-data-plane-dpm",
    b"uim-data-plane-wda", b"uim-data-plane-ipa",
    b"uim-data-plane-uim-primary", b"uim-data-plane-uim-query",
    b"uim-data-plane-provisioning", b"uim-data-plane-dms",
    b"ims-owner-dfs-imss-rebind", b"ims-owner-dfs-dsd-secondary-rebind",
    b"ims-owner-dfs-admin-wds", b"ims-owner-dfs-dsd-primary-rebind",
    b"ims-owner-dfs-dsd-ims", b"ims-owner-dfs-control",
    b"ims-owner-dfs-wds", b"ims-owner-dfs-link-observer",
    b"ims-owner-dfs-wds-policy", b"ims-owner-dfs-ipa-filter",
    b"ims-owner-dfs-policy", b"post-dfs-settings-link",
}
FINAL_INVALID_FAILURE = re.compile(
    rb"native IMS diagnostic reduction failed "
    rb"code=imsa_final_observation_invalid "
    rb"strategy=quiet-wds-rx-16x3s "
    rb"slot=(-1|0|[1-9]|1[0-6]) "
    rb"boundary=(entry|slot-start|slot-post-subslots|window-end) "
    rb"reason=(prerequisite|clock|deadline|wds-drain|imsa-drain|transaction) "
    rb"failed_check=([a-z0-9-]+) final_window_status=1 "
    rb"slots_completed=(0|[1-9]|1[0-6]) "
    rb"wds_drains=(0|[1-9]|[12][0-9]|3[0-3]) "
    rb"imsa_registration_requests=0 imsa_voice_requests=0 "
    rb"ims_wds_next_transaction=([0-8]) "
    rb"final_age_3s_bucket=absent"
)
FINAL_CONTINUITY_FAILURE = re.compile(
    rb"native IMS diagnostic reduction failed "
    rb"code=ims_wds_continuity_invalid phase=final-observation "
    rb"attempt=(-1|0|[1-9]|1[0-6]) "
    rb"boundary=(entry|slot-start|slot-post-subslots|window-end) "
    rb"status=(none|connected|unknown|disconnected|suspended|"
    rb"authenticating|reserved|mixed) "
    rb"reconfiguration=([01]) wrong_family=([01]) recovered=([01]) "
    rb"current_connected=([01]) malformed=([01]) drain=([01]) "
    rb"cause_shape=(none|basic|verbose|both) "
    rb"basic_end=(absent|client-end|network-end|regular-deactivation|"
    rb"filter-tft|other) "
    rb"verbose_type=(absent|mip|internal|cm|3gpp|ppp|ehrpd|ipv6|other) "
    rb"verbose_end=(absent|pdn-inactivity-timer|mpit-expired|"
    rb"network-initiated|app-preempted|regular-deactivation|data-policy|"
    rb"radio-mobility|resource-interface|filter-tft|auth-profile|protocol|"
    rb"protocol-timeout|client-end|explicit-deactivation|other) "
    rb"bearer_age_5s_bucket=(absent|[0-9]|1[0-9]|2[0-3]|24plus) "
    rb"dfs_policy_success_steps=5 imsa_registration_samples=0 "
    rb"imsa_registration_max=0 imsa_voice_samples=0 "
    rb"imsa_voice_available_wwan_samples=0 imsa_query_failures=0 "
    rb"dfs_socket_query_batches=0 "
    rb"final_age_3s_bucket=(absent|[0-9]|1[0-5]|16plus) "
    rb"strategy=quiet-wds-rx-16x3s "
    rb"slots_completed=(0|[1-9]|1[0-6]) "
    rb"wds_drains=(0|[1-9]|[12][0-9]|3[0-3]) "
    rb"imsa_registration_requests=0 imsa_voice_requests=0 "
    rb"final_window_status=2\n\Z"
)
NONCONNECTED_STATUS_CLASSES = {
    b"unknown", b"disconnected", b"suspended", b"authenticating",
    b"reserved", b"mixed",
}

def cause_shape_reachable(
        cause_shape, basic_end, verbose_type, verbose_end):
    verbose_end_by_type = {
        b"absent": {b"absent"},
        b"internal": {
            b"pdn-inactivity-timer", b"mpit-expired", b"network-initiated",
            b"app-preempted", b"data-policy", b"radio-mobility",
            b"resource-interface", b"other",
        },
        b"3gpp": {
            b"regular-deactivation", b"filter-tft", b"auth-profile",
            b"protocol", b"other",
        },
        b"mip": {b"other"},
        b"cm": {
            b"pdn-inactivity-timer", b"protocol-timeout", b"client-end",
            b"regular-deactivation", b"explicit-deactivation",
            b"radio-mobility", b"other",
        },
        b"ppp": {b"other"},
        b"ehrpd": {b"other"},
        b"ipv6": {b"other"},
        b"other": {b"other"},
    }
    if verbose_end not in verbose_end_by_type.get(verbose_type, set()):
        return False
    present = (basic_end != b"absent", verbose_type != b"absent")
    return {
        b"none": (False, False), b"basic": (True, False),
        b"verbose": (False, True), b"both": (True, True),
    }.get(cause_shape) == present

def final_runtime_failure_valid(
        slot, boundary, reason, slots_completed, wds_drains):
    if slot == -1:
        return (
            boundary == b"entry" and slots_completed == 0 and
            ((reason == b"wds-drain" and wds_drains == 0) or
             (reason == b"clock" and wds_drains == 1))
        )
    if 0 <= slot < 16:
        if slots_completed != slot:
            return False
        if boundary == b"slot-start":
            before = 1 if slot == 0 else 2 * slot
            if reason == b"clock":
                return wds_drains == before
            if reason == b"deadline":
                return wds_drains in {before, before + (slot != 0)}
            if reason == b"wds-drain":
                return slot != 0 and wds_drains == before
            if reason == b"imsa-drain":
                return wds_drains == before + (slot != 0)
            return False
        if boundary == b"slot-post-subslots":
            before = 2 * slot + 1
            if reason == b"deadline":
                return wds_drains in {before, before + 1}
            if reason == b"wds-drain":
                return wds_drains == before
            if reason == b"imsa-drain":
                return wds_drains == before + 1
        return False
    if slot == 16 and boundary == b"window-end" and slots_completed == 16:
        if reason == b"deadline":
            return wds_drains in {32, 33}
        if reason == b"wds-drain":
            return wds_drains == 32
        if reason in {b"imsa-drain", b"transaction"}:
            return wds_drains == 33
    return False

def final_invalid_failure_valid(value, pre_status):
    match = FINAL_INVALID_FAILURE.match(value)
    if match is None:
        return False
    (
        slot, boundary, reason, failed_check, slots_completed, wds_drains,
        ims_wds_transaction,
    ) = match.groups()
    slot, slots_completed, wds_drains, ims_wds_transaction = map(
        int, (slot, slots_completed, wds_drains, ims_wds_transaction)
    )
    remainder = value[match.end():]
    if failed_check == b"bootstrap-init-nas-primary":
        if NAS_PRIMARY_FAILURE_SUFFIX.fullmatch(remainder) is None:
            return False
        phase = re.search(
            rb" nas_primary_failure_phase=([^ ]+)", remainder
        ).group(1)
        outcome = re.search(
            rb" nas_primary_failure_outcome=([^ \n]+)", remainder
        ).group(1)
        if (phase == b"bind-open") != (outcome == b"lookup-failed"):
            return False
    elif failed_check == b"post-nas-health":
        if POST_NAS_FAILURE_SUFFIX.fullmatch(remainder) is None:
            return False
    elif remainder != b"\n":
        return False
    if failed_check != b"none":
        if pre_status == b"3":
            if (
                    failed_check in PRE_NOT_ATTEMPTED_TRANSACTION_ZERO_CHECKS
                    and ims_wds_transaction != 0):
                return False
            if (
                    failed_check in PRE_NOT_ATTEMPTED_TRANSACTION_SEVEN_CHECKS
                    and ims_wds_transaction != 7):
                return False
            if (
                    failed_check == b"post-dfs-settings-link" and
                    ims_wds_transaction not in {7, 8}):
                return False
            if (
                    failed_check == b"ims-owner-dfs-wds" and
                    ims_wds_transaction == 8):
                return False
        allowed = (
            PRE_NOT_ATTEMPTED_FAILED_CHECKS if pre_status == b"3" else
            ({
                *PRE_NOT_ATTEMPTED_FAILED_CHECKS,
                b"post-general-wds", b"post-nas-health",
            } - PRE_COMPLETION_IMPOSSIBLE_FAILED_CHECKS)
        )
        return (
            failed_check in allowed and reason == b"prerequisite" and
            slot == -1 and boundary == b"entry" and
            slots_completed == 0 and wds_drains == 0 and
            (pre_status == b"3" or ims_wds_transaction == 8)
        )
    return (
        pre_status == b"0" and ims_wds_transaction == 8 and
        final_runtime_failure_valid(
            slot, boundary, reason, slots_completed, wds_drains
        )
    )

def final_continuity_failure_valid(value, pre_status):
    match = FINAL_CONTINUITY_FAILURE.fullmatch(value)
    if match is None or pre_status != b"0":
        return False
    (
        attempt, boundary, status, reconfiguration, wrong_family, recovered,
        current_connected, malformed, drain, cause_shape, basic_end,
        verbose_type, verbose_end, bearer_age, final_age, slots_completed,
        wds_drains,
    ) = match.groups()
    attempt, slots_completed, wds_drains = map(
        int, (attempt, slots_completed, wds_drains)
    )
    flags = tuple(map(
        int,
        (reconfiguration, wrong_family, recovered, current_connected,
         malformed, drain),
    ))
    if boundary == b"entry" and attempt == -1:
        expected_progress = (0, 0)
        expected_final_age = b"absent"
        minimum_bearer_age = 13
    elif boundary == b"slot-start" and 1 <= attempt < 16:
        expected_progress = (attempt, 2 * attempt)
        expected_final_age = str(attempt).encode("ascii")
        minimum_bearer_age = (68 + 3 * attempt) // 5
    elif boundary == b"slot-post-subslots" and 0 <= attempt < 16:
        expected_progress = (attempt, 2 * attempt + 1)
        expected_final_age = str(attempt).encode("ascii")
        minimum_bearer_age = (70 + 3 * attempt) // 5
    elif boundary == b"window-end" and attempt == 16:
        expected_progress = (16, 32)
        expected_final_age = b"16plus"
        minimum_bearer_age = 23
    else:
        return False
    if (slots_completed, wds_drains) != expected_progress:
        return False
    if status in NONCONNECTED_STATUS_CLASSES:
        if bearer_age == b"absent" or final_age != expected_final_age:
            return False
        if (
                bearer_age != b"24plus" and
                int(bearer_age) < minimum_bearer_age):
            return False
    elif status == b"connected":
        if bearer_age != b"absent" or final_age != b"absent":
            return False
    else:
        return False
    if not cause_shape_reachable(
            cause_shape, basic_end, verbose_type, verbose_end):
        return False
    if status in NONCONNECTED_STATUS_CLASSES:
        if flags[3] == 1 and flags[2] != 1:
            return False
    elif (
            flags[3] != 1 or flags[2] != 0 or
            not any((flags[0], flags[1], flags[4]))):
        return False
    return (
        (status in NONCONNECTED_STATUS_CLASSES or cause_shape == b"none") and
        (status in NONCONNECTED_STATUS_CLASSES or basic_end == b"absent") and
        (status in NONCONNECTED_STATUS_CLASSES or verbose_type == b"absent")
    )

def downstream_failure_base_valid(value, pre_status):
    if value.startswith(
            b"native IMS diagnostic reduction failed "
            b"code=imsa_final_observation_invalid "):
        return final_invalid_failure_valid(value, pre_status)
    if value.startswith(
            b"native IMS diagnostic reduction failed "
            b"code=ims_wds_continuity_invalid phase=final-observation "):
        return final_continuity_failure_valid(value, pre_status)
    return False


def downstream_pre_suffix_base(value):
    match = DOWNSTREAM_PRE_SUFFIX.search(value)
    if match is None:
        return None
    (
        strategy, status, post_delay, slots, checkpoints, wds_drains,
        requests, successes, present, transaction_delta, final_transaction,
        legacy_nas_attempts,
    ) = match.groups()
    observed = tuple(
        map(
            int,
            (
                post_delay, slots, checkpoints, wds_drains, requests,
                successes, present, transaction_delta, final_transaction,
            ),
        )
    )
    if status == b"0":
        expected = (
            (1, 60, 61, 2, 60, 60, 60, 60, 63)
            if strategy == b"query-imsa-registration-60x1s"
            else (1, 60, 61, 2, 0, 0, 0, 0, 3)
        )
        if observed != expected:
            return None
    elif observed[:8] != (0, 0, 0, 0, 0, 0, 0, 0) or not (
            0 <= observed[8] <= 3):
        return None
    base = value[:match.start()] + b"\n"
    if DOWNSTREAM_PRE_SUFFIX_FIELD.search(base) is not None:
        return None
    legacy_nas_attempts = int(legacy_nas_attempts)
    failed_check = re.search(rb" failed_check=([a-z0-9-]+)(?= |\n)", base)
    failed_check = None if failed_check is None else failed_check.group(1)
    if not downstream_failure_base_valid(base, status):
        return None
    if status == b"3":
        if (
            not base.startswith(
                b"native IMS diagnostic reduction failed "
                b"code=imsa_final_observation_invalid "
                b"strategy=quiet-wds-rx-16x3s slot=-1 boundary=entry "
                b"reason=prerequisite "
            )
            or failed_check not in PRE_NOT_ATTEMPTED_FAILED_CHECKS
            or (
                failed_check in
                PRE_NOT_ATTEMPTED_IMSA_TRANSACTION_THREE_CHECKS
                and observed[8] != 3
            )
        ):
            return None
    elif failed_check in PRE_COMPLETION_IMPOSSIBLE_FAILED_CHECKS:
        return None
    if failed_check == b"post-nas-health":
        post_attempts = re.search(rb" post_nas_attempts=(0|[1-7])\n\Z", base)
        if (post_attempts is None or
                int(post_attempts.group(1)) != legacy_nas_attempts):
            return None
    if failed_check == b"uim-data-plane-dms" and legacy_nas_attempts != 0:
        return None
    after_health = {
        b"none",
        b"entry-imsa-fd", b"entry-ims-wds-fd",
        b"entry-imsa-transaction-mismatch",
        b"entry-ims-wds-transaction-not-8", b"entry-observer-unseen",
        b"entry-observer-transition", b"entry-observer-malformed",
        b"entry-observer-reconfiguration", b"entry-observer-wrong-family",
        b"entry-observer-failed", b"entry-observer-not-current",
    }
    if (failed_check in after_health or base.startswith(
            b"native IMS diagnostic reduction failed "
            b"code=ims_wds_continuity_invalid phase=final-observation ")) and (
            legacy_nas_attempts == 0):
        return None
    return base

def pre_window_failure_valid(match):
    if match is None:
        return False
    (
        strategy, slot, boundary, reason, failed_check, status,
        completed, checkpoints, wds_drains, requests, successes, present,
        nonzero, transaction, *failure_projection,
    ) = match.groups()
    wds_projection = failure_projection[:12]
    entry_failure_class, entry_indications_consumed = failure_projection[12:]
    slot, status, completed, checkpoints, wds_drains = map(
        int, (slot, status, completed, checkpoints, wds_drains)
    )
    requests, successes, present, nonzero, transaction = map(
        int, (requests, successes, present, nonzero, transaction)
    )
    expected_reason = {
        b"internal-contract": b"internal-contract",
        b"entry-imsa-drain": b"imsa-drain",
        b"entry-wds-drain": b"wds-drain",
        b"entry-wds-continuity": b"wds-continuity",
        b"origin-clock": b"clock",
        b"slot-start-clock": b"clock",
        b"slot-start-deadline": b"deadline",
        b"registration-send": b"registration-transport",
        b"registration-response": b"registration-response",
        b"registration-missing": b"registration-missing",
        b"registration-nonzero": b"registration-nonzero",
        b"request-window-rx": b"imsa-drain",
        b"request-window-deadline": b"deadline",
        b"slot-end-rx": b"imsa-drain",
        b"slot-end-deadline": b"deadline",
        b"unexpected-response": b"unexpected-response",
        b"transaction": b"transaction",
        b"cutoff-clock": b"clock",
        b"cutoff-wds-drain": b"wds-drain",
        b"cutoff-wds-continuity": b"wds-continuity",
        b"post-delay-clock": b"clock",
        b"post-delay-deadline": b"deadline",
    }
    if reason != expected_reason[failed_check]:
        return False
    entry_failure = failed_check == b"entry-imsa-drain"
    if entry_failure != (entry_failure_class is not None):
        return False
    if entry_failure:
        indications_consumed = int(entry_indications_consumed)
        if ((entry_failure_class == b"indication-cap") !=
                (indications_consumed == 64)):
            return False
    if (reason == b"wds-continuity") != (status == 2):
        return False
    wds_failed_checks = {
        b"entry-wds-drain", b"entry-wds-continuity",
        b"cutoff-wds-drain", b"cutoff-wds-continuity",
    }
    if (failed_check in wds_failed_checks) != (wds_projection[0] is not None):
        return False
    if wds_projection[0] is not None:
        (
            wds_status, reconfiguration, wrong_family, recovered,
            current_connected, malformed, drain, cause_shape, basic_end,
            verbose_type, verbose_end, bearer_age,
        ) = wds_projection
        flags = tuple(map(
            int,
            (
                reconfiguration, wrong_family, recovered, current_connected,
                malformed, drain,
            ),
        ))
        reconfiguration, wrong_family, recovered, current_connected, malformed, drain = flags
        verbose_end_by_type = {
            b"absent": {b"absent"},
            b"internal": {
                b"pdn-inactivity-timer", b"mpit-expired",
                b"network-initiated", b"app-preempted", b"data-policy",
                b"radio-mobility", b"resource-interface", b"other",
            },
            b"3gpp": {
                b"regular-deactivation", b"filter-tft", b"auth-profile",
                b"protocol", b"other",
            },
            b"mip": {b"other"},
            b"cm": {
                b"pdn-inactivity-timer", b"protocol-timeout", b"client-end",
                b"regular-deactivation", b"explicit-deactivation",
                b"radio-mobility", b"other",
            },
            b"ppp": {b"other"},
            b"ehrpd": {b"other"},
            b"ipv6": {b"other"},
            b"other": {b"other"},
        }
        basic_present = basic_end != b"absent"
        verbose_present = verbose_type != b"absent"
        cause_reachable = (
            verbose_end in verbose_end_by_type[verbose_type]
            and {
                b"none": (False, False), b"basic": (True, False),
                b"verbose": (False, True), b"both": (True, True),
            }[cause_shape] == (basic_present, verbose_present)
        )
        nonconnected = wds_status in {
            b"unknown", b"disconnected", b"suspended", b"authenticating",
            b"reserved", b"mixed",
        }
        if (
                failed_check == b"cutoff-wds-continuity" and nonconnected and
                (bearer_age == b"absent" or (
                    bearer_age != b"24plus" and int(bearer_age) < 12))):
            return False
        cause_state_reachable = cause_reachable and (
            (nonconnected and bearer_age != b"absent")
            or (
                not nonconnected and cause_shape == b"none"
                and bearer_age == b"absent"
            )
        )
        state_reachable = (
            wds_status != b"none"
            and not (wds_status == b"connected" and current_connected != 1)
            and not (wds_status == b"connected" and recovered != 0)
            and not (nonconnected and current_connected == 1 and recovered != 1)
            and cause_state_reachable
        )
        semantic = (
            bool(reconfiguration or wrong_family or malformed)
            if wds_status == b"connected"
            else malformed == 1 if wds_status == b"none" else nonconnected
        )
        drain_failure = drain == 1 and not semantic
        expected_semantic = failed_check.endswith(b"-continuity")
        if (
            not state_reachable
            or expected_semantic != semantic
            or (not expected_semantic and not drain_failure)
        ):
            return False
    query = strategy == b"query-imsa-registration-60x1s"
    progress = (
        completed, checkpoints, wds_drains, requests, successes, present,
        nonzero, transaction,
    )
    def base(slots, drains=1):
        count = slots if query else 0
        return (
            slots, slots + 1, drains, count, count, count, 0,
            3 + slots if query else 3,
        )
    zero = (0, 0, 0, 0, 0, 0, 0, 3)
    entry_wds = (0, 1, 0, 0, 0, 0, 0, 3)
    if failed_check == b"internal-contract":
        return (
            slot == -1 and boundary == b"entry" and
            progress[:7] == zero[:7] and 0 <= transaction <= 3
        )
    if failed_check == b"entry-imsa-drain":
        return slot == -1 and boundary == b"entry" and progress == zero
    if failed_check in {b"entry-wds-drain", b"entry-wds-continuity"}:
        return slot == -1 and boundary == b"entry" and progress == entry_wds
    if failed_check == b"origin-clock":
        return slot == -1 and boundary == b"entry" and progress == base(0)
    full = base(60)
    if failed_check in {
        b"cutoff-clock", b"cutoff-wds-drain", b"cutoff-wds-continuity",
    }:
        return slot == 60 and boundary == b"window-end" and progress == full
    if failed_check in {b"post-delay-clock", b"post-delay-deadline"}:
        return slot == 60 and boundary == b"post-delay" and progress == base(60, 2)
    if failed_check == b"transaction" and slot == 60:
        return boundary == b"window-end" and progress == full
    if slot != completed or not 0 <= completed < 60:
        return False
    current = base(completed)
    if query:
        sent = (
            completed, completed + 1, 1, completed + 1, completed,
            completed, 0, completed + 4,
        )
        missing = (
            completed, completed + 1, 1, completed + 1, completed + 1,
            completed, 0, completed + 4,
        )
        valid = (
            completed, completed + 1, 1, completed + 1, completed + 1,
            completed + 1, 0, completed + 4,
        )
        nonzero_progress = (*valid[:6], 1, valid[7])
    else:
        sent = missing = valid = nonzero_progress = None
    if failed_check in {b"slot-start-clock", b"slot-start-deadline"}:
        return boundary == b"slot-start" and progress == current
    if failed_check == b"registration-send":
        return query and boundary == b"slot-start" and progress == current
    if failed_check == b"registration-response":
        return query and boundary == b"request-window" and progress == sent
    if failed_check == b"registration-missing":
        return query and boundary == b"request-window" and progress == missing
    if failed_check == b"registration-nonzero":
        return query and boundary == b"request-window" and progress == nonzero_progress
    allowed = {sent, valid} if query else {current}
    if failed_check in {b"request-window-rx", b"request-window-deadline"}:
        return boundary == b"request-window" and progress in allowed
    if failed_check in {b"slot-end-rx", b"slot-end-deadline"}:
        return boundary == b"slot-end" and progress == (valid if query else current)
    if failed_check == b"unexpected-response":
        return boundary in {b"request-window", b"slot-end"} and progress in allowed
    if failed_check == b"transaction":
        return (
            boundary == b"slot-start" and progress == current
        ) or (
            query and boundary == b"request-window" and progress == sent
        )
    return False

def post_nas_failure_valid(match):
    if match is None:
        return False
    phase, outcome, attempts = match.groups()
    if phase == b"open":
        return outcome == b"lookup-failed" and attempts == b"0"
    if phase == b"bind":
        return outcome in {
            b"transport-failed", b"response-status-1",
            b"response-status-minus-1",
        } and attempts == b"0"
    return outcome in {
        b"transport-failed", b"response-status-1",
        b"response-status-minus-1", b"tlv-missing", b"tlv-duplicate",
        b"tlv-malformed", b"enum-invalid",
    } and attempts != b"0"

def closed_reducer_status(value):
    if CLOSED.fullmatch(value) is None:
        return False
    if (OBSOLETE_V17_FINAL_FIELD.search(value) is not None or
            OBSOLETE_V17_FINAL_CHECK.search(value) is not None):
        return False
    if b"code=imsa_pre_window_invalid" in value:
        return pre_window_failure_valid(PRE_WINDOW_FAILURE.fullmatch(value))
    if b"code=imsa_pre_window_shape" in value:
        return value == (
            b"native IMS diagnostic reduction failed "
            b"code=imsa_pre_window_shape\n"
        )
    if b"code=imsa_pre_window_order" in value:
        return value == (
            b"native IMS diagnostic reduction failed "
            b"code=imsa_pre_window_order\n"
        )
    downstream = (
        value.startswith(
            b"native IMS diagnostic reduction failed "
            b"code=imsa_final_observation_invalid "
        )
        or value.startswith(
            b"native IMS diagnostic reduction failed "
            b"code=ims_wds_continuity_invalid phase=final-observation "
        )
    )
    downstream_code = DOWNSTREAM_FAILURE_CODE.match(value) is not None
    if downstream:
        value = downstream_pre_suffix_base(value)
        if value is None:
            return False
    elif downstream_code:
        return False
    elif DOWNSTREAM_PRE_SUFFIX_FIELD.search(value) is not None:
        return False
    if OLD_POST_NAS_FAILED_CHECK.search(value) is not None:
        return False
    primary_checks = NAS_PRIMARY_FAILED_CHECK.findall(value)
    projection_fields = NAS_PRIMARY_FAILURE_FIELD.findall(value)
    post_checks = POST_NAS_FAILED_CHECK.findall(value)
    post_fields = POST_NAS_FAILURE_FIELD.findall(value)
    if primary_checks and post_checks:
        return False
    if primary_checks:
        return (
            len(primary_checks) == 1
            and not post_fields
            and projection_fields in (
            [
                b" nas_primary_failure_phase=",
                b" nas_primary_failure_outcome=",
            ],
            [
                b" nas_primary_failure_phase=",
                b" nas_primary_failure_outcome=",
                b" nas_primary_failure_qmi_error_class=",
            ],
            [
                b" nas_primary_failure_phase=",
                b" nas_primary_failure_outcome=",
                b" nas_primary_failure_qmi_error_class=",
                b" nas_primary_failure_qmi_error_detail=",
            ],
        )
            and NAS_PRIMARY_FAILURE_SUFFIX.search(value) is not None
        )
    if post_checks:
        return (
            len(post_checks) == 1
            and not projection_fields
            and post_fields == [
                b" post_nas_failure_phase=",
                b" post_nas_failure_outcome=",
                b" post_nas_attempts=",
            ]
            and post_nas_failure_valid(POST_NAS_FAILURE_SUFFIX.search(value))
        )
    return not projection_fields and not post_fields

def fields(value):
    return (
        value.st_dev, value.st_ino, value.st_mode, value.st_nlink,
        value.st_uid, value.st_gid, value.st_size, value.st_mtime_ns,
        value.st_ctime_ns,
    )

def read_regular(directory_fd, name, limit):
    flags = (os.O_RDONLY | getattr(os, "O_CLOEXEC", 0)
             | getattr(os, "O_NOFOLLOW", 0)
             | getattr(os, "O_NONBLOCK", 0))
    fd = os.open(name, flags, dir_fd=directory_fd)
    try:
        before = os.fstat(fd)
        if (not stat.S_ISREG(before.st_mode)
                or before.st_uid != os.geteuid()
                or before.st_nlink != 1
                or stat.S_IMODE(before.st_mode) != 0o600
                or before.st_size > limit):
            raise RuntimeError
        chunks = []
        consumed = 0
        while True:
            block = os.read(fd, min(4096, limit - consumed + 1))
            if not block:
                break
            consumed += len(block)
            if consumed > limit:
                raise RuntimeError
            chunks.append(block)
        if fields(before) != fields(os.fstat(fd)) or consumed != before.st_size:
            raise RuntimeError
        return b"".join(chunks)
    finally:
        os.close(fd)

try:
    evidence_root, evidence_root_id = sys.argv[1:]
    flags = (os.O_RDONLY | os.O_DIRECTORY | getattr(os, "O_CLOEXEC", 0)
             | getattr(os, "O_NOFOLLOW", 0))
    directory_fd = os.open(evidence_root, flags)
    try:
        value = os.fstat(directory_fd)
        if (not stat.S_ISDIR(value.st_mode)
                or value.st_uid != os.geteuid()
                or stat.S_IMODE(value.st_mode) != 0o700
                or f"{value.st_dev}:{value.st_ino}" != evidence_root_id):
            raise RuntimeError
        status = read_regular(directory_fd, "reducer-status.txt", 4096)
        if not status:
            result = "empty"
        elif closed_reducer_status(status):
            summary = read_regular(directory_fd, "ims-summary.txt", 128 * 1024)
            result = "closed" if not summary else "invalid"
        else:
            result = "invalid"
    finally:
        os.close(directory_fd)
except (OSError, RuntimeError, ValueError):
    result = "invalid"
print(result)
PY
}

# @ref LLP 0157#17b-phone-call — a validated closed reducer record is the
# primary failure for every auxiliary ACM status.  A numeric shell status alone
# cannot prove whether ACM received a signal or deliberately returned that code.
arbitrate_child_statuses() {
    local acm_status="$1" reducer_status="$2" validation="$3"

    [[ "$acm_status" =~ ^(0|[1-9][0-9]{0,2})$ ]] &&
        [ "$acm_status" -le 255 ] || return 1
    [[ "$reducer_status" =~ ^(0|[1-9][0-9]{0,2})$ ]] &&
        [ "$reducer_status" -le 255 ] || return 1
    case "$validation" in empty|closed|invalid) ;; *) return 1 ;; esac
    case "$acm_status:$reducer_status:$validation" in
        0:1:closed) printf 'reducer-closed\n' ;;
        *:1:closed) printf 'reducer-closed-acm-auxiliary-failure\n' ;;
        0:0:empty) printf 'joined-clean\n' ;;
        0:*) printf 'reducer-unclosed\n' ;;
        *:0:empty) printf 'acm-failed\n' ;;
        *) printf 'dual-failed\n' ;;
    esac
}

summary_value() {
    local key="$1" value count
    value="$(awk -F= -v key="$key" '$1 == key { print $2; count++ } END { if (count != 1) exit 1 }' "$EVIDENCE_ROOT/ims-summary.txt")" ||
        die "summary key is absent or duplicated: $key"
    [[ "$value" =~ ^[0-9]+$ ]] || die "summary value is not canonical: $key"
    printf '%s\n' "$value"
}

validate_summary() {
    "${PYTHON_LAUNCH[@]}" - "$EVIDENCE_ROOT/ims-summary.txt" <<'PY'
import re
import sys

expected = (
    "qmi_begin", "diagnostic_mode", "wds_policy_ready",
    "wds_policy_settings_success",
    "ims_owner_connection_status_request_success",
    "ims_owner_connected_indication_success",
    "ims_owner_immediate_settings_transaction", "dfs_policy_success_steps",
    "ims_owner_post_dfs_settings_success",
    "ims_owner_post_dfs_settings_transaction",
    "imsa_pre_query_strategy", "imsa_pre_quiet_strategy",
    "imsa_pre_entry", "imsa_pre_slot_records", "imsa_pre_terminal",
    "imsa_pre_window_status", "imsa_pre_post_delay",
    "imsa_pre_slots_completed", "imsa_pre_drain_checkpoints",
    "ims_wds_pre_window_drains", "imsa_pre_registration_requests",
    "imsa_pre_response_successes", "imsa_pre_registration_present",
    "imsa_pre_registration_nonzero", "imsa_pre_transaction_delta",
    "ims_wds_pre_window_transaction_delta", "imsa_pre_final_transaction",
    "imsa_final_paired_strategy", "imsa_final_quiet_strategy",
    "imsa_final_entry", "imsa_final_slot_start_records",
    "imsa_final_slot_post_records", "imsa_final_slots_completed",
    "ims_wds_final_window_drains", "imsa_final_registration_requests",
    "imsa_final_voice_requests", "imsa_final_ready_samples",
    "imsa_final_window_status", "imsa_final_completion_code",
    "imsa_final_transaction_delta", "imsa_final_terminal",
    "dfs_socket_query_batches", "voice_dial_records",
    "voice_dial_disabled_records", "dsd_initial_success",
    "ims_upstream_chain_success",
    "diagnostic_call_path_disabled", "qmi_call_done",
    "legacy_nas_terminal", "nas_serving_observation_success",
    "legacy_nas_attempts", "nas_legacy_registration_one",
    "qmi_cellular_done", "payload_done", "payload_fail_fast",
)
try:
    raw = open(sys.argv[1], "rb").read()
except OSError:
    raise SystemExit(1)
lines = raw.splitlines(keepends=True)
if len(lines) != len(expected):
    raise SystemExit(1)
for key, line in zip(expected, lines):
    match = re.fullmatch((re.escape(key) + r"=([0-9]+)\n").encode(), line)
    if match is None or int(match.group(1)) > 1000:
        raise SystemExit(1)
PY
}

fsync_paths() {
    "${PYTHON_LAUNCH[@]}" - "$@" <<'PY'
import os
import sys
for path in sys.argv[1:]:
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_CLOEXEC", 0))
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
PY
}

prepare_run_directories() {
    "${PYTHON_LAUNCH[@]}" - "$RUN_ROOT" <<'PY'
import os
import stat
import sys

def open_directory(path=None, *, name=None, parent=None):
    flags = (os.O_RDONLY | os.O_DIRECTORY | getattr(os, "O_CLOEXEC", 0)
             | getattr(os, "O_NOFOLLOW", 0))
    fd = os.open(path if parent is None else name, flags,
                 **({} if parent is None else {"dir_fd": parent}))
    value = os.fstat(fd)
    if (not stat.S_ISDIR(value.st_mode) or value.st_uid != os.geteuid()
            or stat.S_IMODE(value.st_mode) != 0o700):
        os.close(fd)
        raise RuntimeError
    return fd

try:
    run_root = sys.argv[1]
    if not os.path.isabs(run_root):
        raise RuntimeError
    run_fd = open_directory(run_root)
    try:
        try:
            os.mkdir("runs", 0o700, dir_fd=run_fd)
            os.fsync(run_fd)
        except FileExistsError:
            pass
        runs_fd = open_directory(name="runs", parent=run_fd)
        try:
            run_value = os.fstat(run_fd)
            runs_value = os.fstat(runs_fd)
            print(f"run_root_id={run_value.st_dev}:{run_value.st_ino}")
            print(f"runs_root_id={runs_value.st_dev}:{runs_value.st_ino}")
        finally:
            os.close(runs_fd)
    finally:
        os.close(run_fd)
except (OSError, RuntimeError):
    raise SystemExit(1)
PY
}

[ "$#" -eq 1 ] || die "pass --verify-artifacts-only or --execute-unattended-no-dial"
MODE="$1"
case "$MODE" in
    --verify-artifacts-only|--execute-unattended-no-dial) ;;
    *) die "pass --verify-artifacts-only or --execute-unattended-no-dial" ;;
esac
is_sha256 "$EXPECTED_ADMISSION_SHA256" || die "set the externally reviewed EXPECTED_ADMISSION_SHA256"
if [ "$MODE" = "--execute-unattended-no-dial" ]; then
    is_sha256 "$EXPECTED_STOCK_KERNEL_SHA256" ||
        die "set the externally reviewed EXPECTED_STOCK_KERNEL_SHA256"
fi
[ "$EXPECTED_EXPERIMENT" = \
    "ims-owner-passive-connected-sole-post-dfs-pre-imsa-60x1s-read-only" ] ||
    die "EXPECTED_EXPERIMENT is invalid"
case "$EXPECTED_PRE_STRATEGY" in
    query-imsa-registration-60x1s|quiet-imsa-rx-60x1s) ;;
    *) die "EXPECTED_PRE_STRATEGY is invalid" ;;
esac
if [ "$MODE" = "--execute-unattended-no-dial" ]; then
    [[ "$RUN_ROOT" =~ ^/home/ccheever/n-clear-rung17b-ims-diagnostic(-[A-Za-z0-9._-]+)?$ ]] ||
        die "RUN_ROOT is outside the closed N-CLEAR diagnostic namespace"
fi
[[ "$CAPTURE_SECONDS" =~ ^[0-9]+$ ]] &&
    [ "$CAPTURE_SECONDS" -ge 240 ] && [ "$CAPTURE_SECONDS" -le 600 ] ||
    die "CAPTURE_SECONDS must be within 240..600"
for command_name in grep; do
    command -v "$command_name" >/dev/null 2>&1 || die "$command_name is unavailable"
done
[ -x "$PYTHON_BIN" ] && [ ! -w "$PYTHON_BIN" ] ||
    die "the fixed OS Python interpreter is missing or writable"
[ -x /usr/bin/env ] && [ ! -w /usr/bin/env ] ||
    die "the fixed environment launcher is missing or writable"
if [ "$MODE" = "--execute-unattended-no-dial" ]; then
    for command_name in adb fastboot flock sha256sum stat timeout stdbuf \
            readlink mkfifo tail setsid cp id awk sed tr cmp rmdir; do
        command -v "$command_name" >/dev/null 2>&1 || die "$command_name is unavailable"
    done
fi
for artifact in "$BOOT_IMAGE" "$BUILD_IDENTITY" "$INTEGRATION_INPUTS" \
        "$QMI_BINARY" "$QMI_SOURCE" "$PAYLOAD" "$BUILDER" "$REDUCER" \
        "$ADMISSION_TOOL" "$KERNEL_MANIFEST" \
        "$BUILTIN_INITRAMFS_MANIFEST" "$ADMISSION"; do
    [ -f "$artifact" ] && [ ! -L "$artifact" ] || die "a diagnostic admission artifact is missing or a symlink"
done
admission_values="$(verify_admission)" || die "diagnostic artifact admission failed"
mapfile -t admission_lines <<<"$admission_values"
[ "${#admission_lines[@]}" -eq 5 ] || die "diagnostic admission output changed"
[[ "${admission_lines[0]}" =~ ^boot_image=([0-9a-f]{64})$ ]] ||
    die "diagnostic boot admission is malformed"
ADMITTED_BOOT_SHA256="${BASH_REMATCH[1]}"
[[ "${admission_lines[1]}" =~ ^build_identity=([0-9a-f]{64})$ ]] ||
    die "diagnostic build-identity admission is malformed"
ADMITTED_BUILD_IDENTITY_SHA256="${BASH_REMATCH[1]}"
[[ "${admission_lines[2]}" =~ ^reducer=([0-9a-f]{64})$ ]] ||
    die "diagnostic reducer admission is malformed"
ADMITTED_REDUCER_SHA256="${BASH_REMATCH[1]}"
[[ "${admission_lines[3]}" =~ ^runner=([0-9a-f]{64})$ ]] ||
    die "diagnostic runner admission is malformed"
ADMITTED_RUNNER_SHA256="${BASH_REMATCH[1]}"
[ "${admission_lines[4]}" = \
        "bootstrap_nas_primary_projection=$HOST_REDUCTION_CONTRACT" ] ||
    die "diagnostic host-reduction admission is malformed"
ADMITTED_HOST_REDUCTION_CONTRACT="${admission_lines[4]#*=}"
grep -Fqx "diagnostic_experiment=$EXPECTED_EXPERIMENT" "$BUILD_IDENTITY" ||
    die "build identity does not match the selected experiment"
grep -Fqx "pre_strategy=$EXPECTED_PRE_STRATEGY" \
        "$BUILD_IDENTITY" ||
    die "build identity does not match the selected pre-window strategy"
for identity_contract in \
        "target=diagnostic-none" \
        "producer_behavior_delta_from_v17=1" \
        "qmi_tx_wire_delta_from_v17=0" \
        "qmi_tx_schedule_delta_from_v17=0" \
        "imsa_rx_indication_contract=registration-0x0023-service-0x0024-v1" \
        "imsa_rx_allowlist_delta_from_v17=query-ids-0x0020-0x0021-to-indication-ids-0x0023-0x0024-v1" \
        "imsa_rx_payload_retention=none" \
        "imsa_rx_unknown_invalid=1" \
        "imsa_rx_entry_failure_projection=closed-class-count-v1" \
        "imsa_pre_window_strategy=$EXPECTED_PRE_STRATEGY" \
        "imsa_pre_window_schedule=absolute-monotonic-v1" \
        "imsa_pre_window_imsa_drain_checkpoints=61" \
        "imsa_pre_window_imsa_entry_drain_indication_cap=64" \
        "imsa_pre_window_imsa_indication_cap_per_slot=64" \
        "ims_wds_pre_window_drain_count=2" \
        "ims_wds_pre_window_entry_required_clean=1" \
        "ims_wds_pre_window_event_time=host-boundary-only" \
        "ims_wds_pre_window_observation=clean-entry-and-cutoff-rx-only-v1" \
        "imsa_pre_window_endpoint_pump=continues-after-response-v1" \
        "imsa_pre_window_status_contract=complete0-infrastructure-invalid1-semantic-continuity-invalid2-not-attempted3-v1" \
        "imsa_pre_window_failure_reachability=upstream-no-pre-status3-attempted-invalid-terminal-v1" \
        "post_pre_delay_deadline_offset_ms=68000" \
        "ims_final_observation_strategy=quiet-wds-rx-16x3s" \
        "ims_final_observation_prerequisite_classifier=first-failing-v1" \
        "cellular_ui_publication=disabled-diagnostic" \
        "legacy_nas_health_contract=terminal-serving-qmi-success-single-known-state-v1" \
        "legacy_nas_registration_role=informational-closed-boolean-v1" \
        "legacy_nas_terminal_contract=closed-v1" \
        "legacy_nas_max_attempts=7" \
        "legacy_nas_interval_ms=8000" \
        "legacy_nas_aux_queries_per_attempt=3" \
        "legacy_nas_auto_register_max_requests=1" \
        "legacy_nas_split_qmi_wire_delta=0" \
        "legacy_nas_attempts_output_contract=terminal-attempt-count-1-through-7-v1" \
        "pdc_qms_contract=bootstrap-vs-call-admission-v1" \
        "runner_child_status_contract=closed-reducer-primary-v2"; do
    grep -Fqx "$identity_contract" "$BUILD_IDENTITY" ||
        die "build identity does not match the closed diagnostic contract"
done
if [ "$MODE" = "--verify-artifacts-only" ]; then
    echo "N-CLEAR diagnostic artifact admission verified"
    exit 0
fi

run_directory_values="$(prepare_run_directories)" ||
    die "N-CLEAR run directories are not direct private directories"
mapfile -t run_directory_lines <<<"$run_directory_values"
[ "${#run_directory_lines[@]}" -eq 2 ] ||
    die "N-CLEAR run-directory identity output changed"
[[ "${run_directory_lines[0]}" =~ ^run_root_id=([0-9]+:[0-9]+)$ ]] ||
    die "N-CLEAR run-root identity is malformed"
RUN_ROOT_ID="${BASH_REMATCH[1]}"
[[ "${run_directory_lines[1]}" =~ ^runs_root_id=([0-9]+:[0-9]+)$ ]] ||
    die "N-CLEAR runs-root identity is malformed"
RUNS_ROOT_ID="${BASH_REMATCH[1]}"
"${PYTHON_LAUNCH[@]}" - "$LOCK_PATH" <<'PY' || die "fixed N-CLEAR lock is unsafe"
import os
import stat
import sys
path = sys.argv[1]
flags = os.O_RDWR | os.O_CREAT | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
fd = os.open(path, flags, 0o600)
try:
    value = os.fstat(fd)
    if (not stat.S_ISREG(value.st_mode) or value.st_uid != os.geteuid()
            or value.st_nlink != 1 or stat.S_IMODE(value.st_mode) != 0o600):
        raise SystemExit(1)
finally:
    os.close(fd)
PY
lock_stat="$(stat -Lc '%d:%i:%h:%u:%g:%a' "$LOCK_PATH")"
exec 9<>"$LOCK_PATH"
[ "$(stat -Lc '%d:%i:%h:%u:%g:%a' "/proc/$$/fd/9")" = "$lock_stat" ] &&
    [ "$(stat -Lc '%d:%i:%h:%u:%g:%a' "$LOCK_PATH")" = "$lock_stat" ] ||
    die "fixed N-CLEAR lock identity changed"
flock -n 9 || die "another session owns N-CLEAR"

EVIDENCE_CANDIDATE="$(mktemp -d "$RUN_ROOT/runs/${STAMP}.nclear-ims.XXXXXX")"
chmod 0700 "$EVIDENCE_CANDIDATE"
EVIDENCE_ROOT_ID="$(stat -Lc '%d:%i' "$EVIDENCE_CANDIDATE")"
EVIDENCE_ROOT="$EVIDENCE_CANDIDATE"
EVIDENCE_CANDIDATE=""
image_stat_before="$(stat -Lc '%d:%i:%f:%h:%u:%g:%s:%Y:%Z' "$BOOT_IMAGE")"
image_sha_before="$ADMITTED_BOOT_SHA256"
admission_sha="$EXPECTED_ADMISSION_SHA256"
runner_sha="$ADMITTED_RUNNER_SHA256"
reducer_sha="$ADMITTED_REDUCER_SHA256"
build_identity_sha="$ADMITTED_BUILD_IDENTITY_SHA256"
BOOT_SNAPSHOT="$EVIDENCE_ROOT/.admitted-boot.img"
REDUCER_SNAPSHOT="$EVIDENCE_ROOT/.admitted-reducer.py"
cp --reflink=auto -- "$BOOT_IMAGE" "$BOOT_SNAPSHOT"
cp -- "$REDUCER" "$REDUCER_SNAPSHOT"
chmod 0400 "$BOOT_SNAPSHOT" "$REDUCER_SNAPSHOT"
[ "$(sha256_file "$BOOT_SNAPSHOT")" = "$ADMITTED_BOOT_SHA256" ] ||
    die "private boot snapshot differs from admission"
[ "$(sha256_file "$REDUCER_SNAPSHOT")" = "$ADMITTED_REDUCER_SHA256" ] ||
    die "private reducer snapshot differs from admission"

adb_usb_matches || die "N-CLEAR is not exactly present on its pinned ADB/USB transport"
stock_identity_matches || die "N-CLEAR exact stock identity is not ready"
stock_kernel_before="$(adb_value cat /proc/version)"
stock_identity_matches || die "N-CLEAR stock identity changed during preflight"
stock_kernel_sha="$(printf '%s' "$stock_kernel_before" | sha256sum | awk '{ print $1 }')"
[ "$stock_kernel_sha" = "$EXPECTED_STOCK_KERNEL_SHA256" ] ||
    die "N-CLEAR stock kernel differs from its external admission"

{
    echo "schema=nclear-rung17b-ims-diagnostic-launch-v5"
    echo "timestamp_utc=$STAMP"
    echo "serial=$SERIAL"
    echo "usb_port=$USB_PORT"
    echo "product=$PRODUCT"
    echo "model=$MODEL"
    echo "build=$BUILD"
    echo "slot=$SLOT_SUFFIX"
    echo "experiment=$EXPECTED_EXPERIMENT"
    echo "pre_strategy=$EXPECTED_PRE_STRATEGY"
    echo "admission_sha256=$admission_sha"
    echo "image_sha256=$image_sha_before"
    echo "image_stat=$image_stat_before"
    echo "build_identity_sha256=$build_identity_sha"
    echo "runner_sha256=$runner_sha"
    echo "reducer_sha256=$reducer_sha"
    echo "stock_kernel_sha256=$stock_kernel_sha"
    echo "call_action=compile-time-disabled"
    echo "target=diagnostic-none"
    echo "target_credit=none"
    echo "restore_required=true"
} >"$EVIDENCE_ROOT/launch-receipt.txt"
chmod 0600 "$EVIDENCE_ROOT/launch-receipt.txt"
fsync_paths "$EVIDENCE_ROOT/launch-receipt.txt" "$EVIDENCE_ROOT" "$RUN_ROOT/runs"

# Restoration is armed before the first command that changes phone state.
TEMP_BOOT=1
TEMP_BOOT_WAS_ARMED=1
adb_host -s "$SERIAL" reboot bootloader
fastboot_deadline=$((SECONDS + 90))
while [ "$SECONDS" -lt "$fastboot_deadline" ]; do
    fastboot_usb_matches && break
    sleep 1
done
fastboot_usb_matches || die "N-CLEAR did not enter pinned fastboot"
[ "$(fastboot_value product)" = "$PRODUCT" ] || die "fastboot product changed"
[ "$(fastboot_value current-slot)" = a ] || die "fastboot slot changed"
[ "$(fastboot_value unlocked)" = yes ] || die "temporary boot requires the reviewed unlocked N-CLEAR"
[ "$(verify_admission)" = "$admission_values" ] ||
    die "diagnostic artifacts changed before temporary boot"
[ "$(stat -Lc '%d:%i:%f:%h:%u:%g:%s:%Y:%Z' "$BOOT_IMAGE")" = "$image_stat_before" ] ||
    die "boot image identity changed before launch"

FIFO_PATH="$EVIDENCE_ROOT/.acm.pipe"
mkfifo -m 0600 "$FIFO_PATH"
: >"$EVIDENCE_ROOT/reducer-status.txt"
chmod 0600 "$EVIDENCE_ROOT/reducer-status.txt"
# Defer signals across the two background-launch/PID-assignment pairs so
# cleanup can always terminate and reap every process that has been started.
DEFERRED_CHILD_SIGNAL=0
trap 'defer_child_signal 130' INT
trap 'defer_child_signal 143' TERM HUP
"${PYTHON_LAUNCH[@]}" "$REDUCER_SNAPSHOT" "$EXPECTED_EXPERIMENT" \
    "$EXPECTED_PRE_STRATEGY" "$ADMITTED_HOST_REDUCTION_CONTRACT" \
    <"$FIFO_PATH" >"$EVIDENCE_ROOT/ims-summary.txt" \
    2>"$EVIDENCE_ROOT/reducer-status.txt" &
REDUCER_PID=$!
capture_acm >"$FIFO_PATH" &
ACM_PID=$!
trap 'exit 130' INT
trap 'exit 143' TERM HUP
[ "$DEFERRED_CHILD_SIGNAL" -eq 0 ] || exit "$DEFERRED_CHILD_SIGNAL"

timeout 180 fastboot -s "$SERIAL" boot "$BOOT_SNAPSHOT" \
    >"$EVIDENCE_ROOT/fastboot-boot.txt" 2>&1

transport_returned=0
transport_deadline=$((SECONDS + 600))
while [ "$SECONDS" -lt "$transport_deadline" ]; do
    if fastboot_usb_matches || stock_identity_matches; then
        transport_returned=1
        break
    fi
    sleep 1
done
[ "$transport_returned" = 1 ] || die "temporary image did not return on a pinned transport"

DEFERRED_CHILD_SIGNAL=0
trap 'defer_child_signal 130' INT
trap 'defer_child_signal 143' TERM HUP
if ! wait_child_status ACM_PID ACM_EXIT_STATUS; then
    exit "$DEFERRED_CHILD_SIGNAL"
fi
if ! wait_child_status REDUCER_PID REDUCER_EXIT_STATUS; then
    exit "$DEFERRED_CHILD_SIGNAL"
fi
trap 'exit 130' INT
trap 'exit 143' TERM HUP
[ "$DEFERRED_CHILD_SIGNAL" -eq 0 ] || exit "$DEFERRED_CHILD_SIGNAL"
REDUCER_STATUS_VALIDATION="$(classify_reducer_status)"
CHILD_OUTCOME="$(arbitrate_child_statuses "$ACM_EXIT_STATUS" \
    "$REDUCER_EXIT_STATUS" "$REDUCER_STATUS_VALIDATION")" ||
    die "child status arbitration failed"
case "$CHILD_OUTCOME" in
    joined-clean) ;;
    reducer-closed|reducer-closed-acm-auxiliary-failure)
        die "privacy-filtered reducer reported a closed failure code"
        ;;
    acm-failed) die "pinned ACM producer failed" ;;
    reducer-unclosed) die "privacy-filtered ACM reduction failed" ;;
    dual-failed) die "ACM producer and privacy-filtered reducer both failed" ;;
    *) die "child status arbitration returned an invalid outcome" ;;
esac
rm -f -- "$EVIDENCE_ROOT/reducer-status.txt"
rm -f -- "$FIFO_PATH"
FIFO_PATH=""
chmod 0600 "$EVIDENCE_ROOT/ims-summary.txt" "$EVIDENCE_ROOT/fastboot-boot.txt"

restore_stock || die "N-CLEAR did not return to exact stock"
stock_identity_matches || die "postflight exact stock identity changed"
[ "$(verify_admission)" = "$admission_values" ] ||
    die "diagnostic artifacts changed during the run"
[ "$(stat -Lc '%d:%i:%f:%h:%u:%g:%s:%Y:%Z' "$BOOT_IMAGE")" = "$image_stat_before" ] ||
    die "boot image identity changed during the run"
rm -f -- "$BOOT_SNAPSHOT" "$REDUCER_SNAPSHOT"
BOOT_SNAPSHOT=""
REDUCER_SNAPSHOT=""

summary="$EVIDENCE_ROOT/ims-summary.txt"
validate_summary || die "privacy-filtered summary schema changed"
[ "$(summary_value qmi_begin)" = 1 ] || die "native QMI did not start exactly once"
[ "$(summary_value diagnostic_mode)" = 1 ] || die "no-dial diagnostic marker is absent"
[ "$(summary_value wds_policy_ready)" = 1 ] || die "WDS policy owner was not ready exactly once"
[ "$(summary_value dfs_policy_success_steps)" = 5 ] || die "DFS policy prefix was incomplete"
[ "$(summary_value dsd_initial_success)" = 1 ] || die "dual DSD initialization was not proved"
[ "$(summary_value ims_upstream_chain_success)" = 1 ] || die "DSD/rebind/IMS policy chain was not proved"
[ "$(summary_value voice_dial_records)" = 0 ] || die "a forbidden dial record was observed"
[ "$(summary_value diagnostic_call_path_disabled)" = 1 ] || die "diagnostic call path status changed"
[ "$(summary_value qmi_call_done)" = 1 ] || die "native IMS bootstrap summary is absent"
[ "$(summary_value qmi_cellular_done)" = 1 ] || die "native cellular summary is absent"
[ "$(summary_value payload_done)" = 1 ] || die "stage0 recipe did not complete"
[ "$(summary_value payload_fail_fast)" = 0 ] || die "stage0 fail-fast marker was observed"

legacy_nas_terminal="$(summary_value legacy_nas_terminal)"
nas_serving_observation_success="$(summary_value nas_serving_observation_success)"
legacy_nas_attempts="$(summary_value legacy_nas_attempts)"
nas_legacy_registration_one="$(summary_value nas_legacy_registration_one)"
[ "$legacy_nas_terminal:$nas_serving_observation_success" = "1:1" ] ||
    die "legacy NAS terminal health was not proved exactly once"
case "$nas_legacy_registration_one" in
    0) nas_legacy_registration_boolean=false ;;
    1) nas_legacy_registration_boolean=true ;;
    *) die "legacy NAS registration is outside its closed boolean domain" ;;
esac
[ "$legacy_nas_attempts" -ge 1 ] && [ "$legacy_nas_attempts" -le 7 ] ||
    die "legacy NAS attempts are outside the admitted output domain"

settings_count="$(summary_value wds_policy_settings_success)"
post_dfs_settings_count="$(summary_value ims_owner_post_dfs_settings_success)"
status_request_count="$(summary_value ims_owner_connection_status_request_success)"
connected_indication_count="$(summary_value ims_owner_connected_indication_success)"
immediate_settings_transaction="$(summary_value ims_owner_immediate_settings_transaction)"
post_dfs_settings_transaction="$(summary_value ims_owner_post_dfs_settings_transaction)"
case "$EXPECTED_EXPERIMENT:$settings_count:$post_dfs_settings_count:$status_request_count:$connected_indication_count:$immediate_settings_transaction:$post_dfs_settings_transaction" in
    ims-owner-passive-connected-sole-post-dfs-pre-imsa-60x1s-read-only:0:1:0:1:0:7) ;;
    *) die "observed IMS-owner transaction schedule does not match the admitted experiment" ;;
esac
pre_query_strategy="$(summary_value imsa_pre_query_strategy)"
pre_quiet_strategy="$(summary_value imsa_pre_quiet_strategy)"
pre_entry="$(summary_value imsa_pre_entry)"
pre_slot_records="$(summary_value imsa_pre_slot_records)"
pre_terminal="$(summary_value imsa_pre_terminal)"
pre_window_status="$(summary_value imsa_pre_window_status)"
pre_post_delay="$(summary_value imsa_pre_post_delay)"
pre_slots_completed="$(summary_value imsa_pre_slots_completed)"
pre_drain_checkpoints="$(summary_value imsa_pre_drain_checkpoints)"
pre_wds_drains="$(summary_value ims_wds_pre_window_drains)"
pre_registration_requests="$(summary_value imsa_pre_registration_requests)"
pre_response_successes="$(summary_value imsa_pre_response_successes)"
pre_registration_present="$(summary_value imsa_pre_registration_present)"
pre_registration_nonzero="$(summary_value imsa_pre_registration_nonzero)"
pre_transaction_delta="$(summary_value imsa_pre_transaction_delta)"
pre_wds_transaction_delta="$(summary_value ims_wds_pre_window_transaction_delta)"
pre_final_transaction="$(summary_value imsa_pre_final_transaction)"
dfs_batches="$(summary_value dfs_socket_query_batches)"
[ "$pre_entry:$pre_slot_records:$pre_terminal:$pre_window_status:$pre_post_delay:$pre_slots_completed:$pre_drain_checkpoints:$pre_wds_drains:$pre_registration_nonzero:$pre_wds_transaction_delta:$dfs_batches" = \
        "1:60:1:0:1:60:61:2:0:0:0" ] ||
    die "common absolute pre-window IMSA/WDS boundary is not exact"

case "$EXPECTED_PRE_STRATEGY:$pre_query_strategy:$pre_quiet_strategy:$pre_registration_requests:$pre_response_successes:$pre_registration_present:$pre_transaction_delta:$pre_final_transaction" in
    query-imsa-registration-60x1s:1:0:60:60:60:60:63)
        result="query-package-complete"
        ;;
    quiet-imsa-rx-60x1s:0:1:0:0:0:0:3)
        result="quiet-control-complete"
        ;;
    *) die "pre-window strategy result does not match admission" ;;
esac

paired_strategy="$(summary_value imsa_final_paired_strategy)"
quiet_strategy="$(summary_value imsa_final_quiet_strategy)"
final_entry="$(summary_value imsa_final_entry)"
final_slot_starts="$(summary_value imsa_final_slot_start_records)"
final_slot_posts="$(summary_value imsa_final_slot_post_records)"
final_slots="$(summary_value imsa_final_slots_completed)"
final_wds_drains="$(summary_value ims_wds_final_window_drains)"
final_registration_requests="$(summary_value imsa_final_registration_requests)"
final_voice_requests="$(summary_value imsa_final_voice_requests)"
final_ready_samples="$(summary_value imsa_final_ready_samples)"
final_window_status="$(summary_value imsa_final_window_status)"
final_completion_code="$(summary_value imsa_final_completion_code)"
final_transaction_delta="$(summary_value imsa_final_transaction_delta)"
final_terminal="$(summary_value imsa_final_terminal)"
[ "$final_entry:$final_slot_starts:$final_slot_posts:$final_slots:$final_wds_drains:$final_window_status:$final_terminal" = \
        "1:16:16:16:33:0:1" ] ||
    die "fixed final-observation window is incomplete"

[ "$paired_strategy:$quiet_strategy:$final_registration_requests:$final_voice_requests:$final_ready_samples:$final_completion_code:$final_transaction_delta" = \
        "0:1:0:0:0:4:0" ] ||
    die "common quiet final-observation result does not match admission"

# This is the last device observation before committing a success result.
# Cleanup repeats the proof on every pre-commit failure, but no failure
# publication is allowed to follow the durable success pointer below.
stock_identity_matches || die "final exact-stock identity was not proved"

# The commit window is short and non-device-mutating.  Defer termination so a
# signal cannot split durable success from the EXIT cleanup state machine.
trap '' INT TERM HUP

{
    echo "schema=nclear-rung17b-ims-diagnostic-result-v8"
    echo "result=$result"
    echo "experiment=$EXPECTED_EXPERIMENT"
    echo "pre_strategy=$EXPECTED_PRE_STRATEGY"
    echo "call_placed=false"
    echo "credit=false"
    echo "target=diagnostic-none"
    echo "causal_target=sixty-empty-imsa-registration-query-package-v1"
    echo "causal_projection=whole-request-response-pump-package-v1"
    echo "admission_sha256=$admission_sha"
    echo "image_sha256=$image_sha_before"
    echo "build_identity_sha256=$build_identity_sha"
    echo "runner_sha256=$runner_sha"
    echo "reducer_sha256=$reducer_sha"
    echo "nas_legacy_registration_one=$nas_legacy_registration_boolean"
    echo "legacy_nas_attempts=$legacy_nas_attempts"
    echo "wds_policy_settings_success=$settings_count"
    echo "ims_owner_connection_status_request_success=$status_request_count"
    echo "ims_owner_connected_indication_success=$connected_indication_count"
    echo "ims_owner_immediate_settings_transaction=$immediate_settings_transaction"
    echo "ims_owner_post_dfs_settings_success=$post_dfs_settings_count"
    echo "ims_owner_post_dfs_settings_transaction=$post_dfs_settings_transaction"
    echo "imsa_pre_query_strategy=$pre_query_strategy"
    echo "imsa_pre_quiet_strategy=$pre_quiet_strategy"
    echo "imsa_pre_entry=$pre_entry"
    echo "imsa_pre_slot_records=$pre_slot_records"
    echo "imsa_pre_terminal=$pre_terminal"
    echo "imsa_pre_window_status=$pre_window_status"
    echo "imsa_pre_post_delay=$pre_post_delay"
    echo "imsa_pre_slots_completed=$pre_slots_completed"
    echo "imsa_pre_drain_checkpoints=$pre_drain_checkpoints"
    echo "ims_wds_pre_window_drains=$pre_wds_drains"
    echo "imsa_pre_registration_requests=$pre_registration_requests"
    echo "imsa_pre_response_successes=$pre_response_successes"
    echo "imsa_pre_registration_present=$pre_registration_present"
    echo "imsa_pre_registration_nonzero=$pre_registration_nonzero"
    echo "imsa_pre_transaction_delta=$pre_transaction_delta"
    echo "ims_wds_pre_window_transaction_delta=$pre_wds_transaction_delta"
    echo "imsa_pre_final_transaction=$pre_final_transaction"
    echo "imsa_final_paired_strategy=$paired_strategy"
    echo "imsa_final_quiet_strategy=$quiet_strategy"
    echo "imsa_final_entry=$final_entry"
    echo "imsa_final_slot_start_records=$final_slot_starts"
    echo "imsa_final_slot_post_records=$final_slot_posts"
    echo "imsa_final_slots_completed=$final_slots"
    echo "ims_wds_final_window_drains=$final_wds_drains"
    echo "imsa_final_registration_requests=$final_registration_requests"
    echo "imsa_final_voice_requests=$final_voice_requests"
    echo "imsa_final_ready_samples=$final_ready_samples"
    echo "imsa_final_window_status=$final_window_status"
    echo "imsa_final_completion_code=$final_completion_code"
    echo "imsa_final_transaction_delta=$final_transaction_delta"
    echo "imsa_final_terminal=$final_terminal"
    echo "ims_summary_sha256=$(sha256_file "$summary")"
    echo "stock_restored=true"
} >"$EVIDENCE_ROOT/result.txt"
chmod 0600 "$EVIDENCE_ROOT/result.txt"

fsync_paths "$EVIDENCE_ROOT/launch-receipt.txt" \
    "$EVIDENCE_ROOT/fastboot-boot.txt" "$summary" \
    "$EVIDENCE_ROOT/result.txt" "$EVIDENCE_ROOT" "$RUN_ROOT/runs"
SUCCESS_LATEST_TEMP="$(mktemp "$RUN_ROOT/.LATEST.${STAMP}.XXXXXX")"
printf '%s\n' "$EVIDENCE_ROOT" >"$SUCCESS_LATEST_TEMP"
chmod 0600 "$SUCCESS_LATEST_TEMP"
fsync_paths "$SUCCESS_LATEST_TEMP"
mv -T "$SUCCESS_LATEST_TEMP" "$RUN_ROOT/LATEST"
SUCCESS_LATEST_TEMP=""
fsync_paths "$RUN_ROOT/runs" "$RUN_ROOT"

# From this point on, all success evidence and its pointer are durable.  There
# must be no later failure-receipt path that could contradict that commit.
trap - EXIT
echo "N-CLEAR no-dial IMS diagnostic complete: result=$result" || true
echo "Evidence: $EVIDENCE_ROOT" || true
exit 0
