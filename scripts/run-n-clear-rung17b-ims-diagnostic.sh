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
# @ref LLP 0157#17b-phone-call — the WMS query is the sole v37 treatment;
# the historical second-Start axis is fixed to its reserve-only control arm.
EXPECTED_EXPERIMENT="${EXPECTED_EXPERIMENT:-post-dfs-wms-transport-registration-query-quiet-pre-no-dial-read-only}"
EXPECTED_NAS_STRATEGY_LEGACY="${EXPECTED_NAS_STRATEGY:-}"
EXPECTED_NAS_TAIL_STRATEGY_LEGACY="${EXPECTED_NAS_TAIL_STRATEGY:-}"
EXPECTED_NAS_TAIL_STRATEGY="reserve-nas-tail-24"
EXPECTED_IMS_LINK_LIVENESS_STRATEGY_LEGACY="${EXPECTED_IMS_LINK_LIVENESS_STRATEGY:-}"
EXPECTED_IMS_LINK_LIVENESS_STRATEGY="reserve-late-ims-rs-once"
EXPECTED_NAS_OWNER_LIFETIME_STRATEGY_LEGACY="${EXPECTED_NAS_OWNER_LIFETIME_STRATEGY:-}"
EXPECTED_NAS_OWNER_LIFETIME_STRATEGY="close-nas-owner-at-cutoff"
EXPECTED_IMS_WDS_SECOND_START_STRATEGY="${EXPECTED_IMS_WDS_SECOND_START_STRATEGY:-reserve-second-same-owner-ims-wds-start}"
HOST_REDUCTION_CONTRACT="first-required-substep-qmi-error-class-detail-closed-v8"
CELLULAR_DONE_INVALID_PROJECTION="producer-marker-joined-closed-first-gate-pre-entry-blocker-ims-link-liveness-nas-owner-lifetime-ims-wds-second-start-no-raw-v5"
IMS_LINK_LIVENESS_PROJECTION="producer-c0-plus110-slot4-single-rs-no-raw-closed-v1"
NAS_AUTO_REGISTER_ORDER_PROJECTION="closed-checkpoint-subordinate-error-code-no-raw-v1"
# @ref LLP 0157#v28-closed-pid1-payload-completion-tail-projection — PID1
# emits a closed parent tail after the payload child's terminal line.
STAGE0_PAYLOAD_COMPLETION_PROJECTION="pid1-exit-snapshot-control-done-consecutive-ticks-through10-eof-no-raw-v1"
NAS_OWNER_LIFETIME_PROJECTION="producer-a0-plus63000-clean-wds-close-vs-retain-through-continuity-no-raw-closed-v1"
IMS_WDS_SECOND_START_PROJECTION="same-owner-tx8-reserve-vs-accepted-start-a0-plus46000-two-drains-no-raw-closed-v1"
IMS_WDS_SECOND_START_ORDER_PROJECTION="closed-checkpoint-subordinate-error-code-no-raw-v1"
# @ref LLP 0157#v32-post-qmi-wlan0-optional-stat-tail-normalization — the
# reducer validates either closed source branch and drops its branch and values.
POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION="fixed-label-path-optional-missing-marker-or-stat-success-values-validated-dropped-no-raw-v1"
# @ref LLP 0157#v33-closed-nas-auto-register-continuity-order-checkpoint-projection
# — publish only a frozen reducer checkpoint and caught finite subordinate
# error code for the otherwise code-only continuity-order surface.
NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION="closed-checkpoint-subordinate-error-code-no-raw-v1"
# @ref LLP 0157#v34-closed-voice-gate-state-source-ordered-first-failed-check-projection
# — refine only the composite voice-gate checkpoint into one source-ordered
# first failed check; the rejected record and its values remain private.
NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION="closed-checkpoint-subordinate-error-code-source-ordered-first-failed-check-no-raw-v1"
# @ref LLP 0157#v35-post-qmi-failed-buffered-wait-wrapper-tail-normalization
# — validate and drop the one fixed failed-wait marker and its causally linked
# failure-valued wrapper/PID1 tail before surfacing the held invalid result.
POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION="fixed-status1-buffered-wait-command-failed-line79-payload-done-failures1-stage0-exit-status1-values-validated-dropped-no-raw-v1"
# @ref LLP 0157#v36-privacy-closed-ims-wds-second-start-rejection-class-projection
# — the fresh producer validates one closed rejection class and discards the
# result/error pair, handle, packet, and branch-local values.
IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION="result1-error26-no-effect-result1-other-nonzero-error-noncanonical-rejected-pair-values-validated-dropped-no-raw-v1"
# @ref LLP 0157#17b-phone-call — retain only exact WMS query success;
# registration status and raw QMI values remain private.
WMS_TRANSPORT_REGISTRATION_PROJECTION="exact-service5-message004a-empty-request-success-after-post-dfs-link-before-imsa-pre-registration-value-dropped-no-raw-v1"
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

# @ref LLP 0157#images-157-and-158-outcomes-and-v24-acm-returned-transport-repair
# — capture and its parent must use one exact post-boot transport predicate.
returned_transport_matches() {
    fastboot_usb_matches || stock_identity_matches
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
        "$EXPECTED_EXPERIMENT" "$EXPECTED_NAS_TAIL_STRATEGY" \
        "$EXPECTED_IMS_LINK_LIVENESS_STRATEGY" \
        "$EXPECTED_NAS_OWNER_LIFETIME_STRATEGY" \
        "$EXPECTED_IMS_WDS_SECOND_START_STRATEGY" \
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
EXPERIMENT = (
    "post-dfs-wms-transport-registration-query-quiet-pre-no-dial-"
    "read-only"
)
NAS_TAIL_STRATEGIES = {"reserve-nas-tail-24"}
IMS_LINK_LIVENESS_STRATEGIES = {
    "reserve-late-ims-rs-once": (1, 0, 0),
}
NAS_OWNER_LIFETIME_STRATEGIES = {
    "close-nas-owner-at-cutoff": (1, 0, 1, 1, 1, 1, 0, 0, 1),
}
IMS_WDS_SECOND_START_STRATEGIES = {
    "reserve-second-same-owner-ims-wds-start": (1, 0, 1, 1, 2, 1, 0, 0, 0),
    "send-second-same-owner-ims-wds-start-once": (0, 1, 1, 1, 2, 0, 1, 1, 1),
}
REDUCER_STATUS_VALIDATIONS = {"not-checked", "empty", "closed", "invalid"}
CHILD_OUTCOMES = {
    "not-started", "cleanup-terminated", "joined-clean", "acm-failed",
    "reducer-closed", "reducer-closed-acm-auxiliary-failure",
    "reducer-unclosed", "dual-failed",
}
CLOSED_REDUCER_STATUS = re.compile(
    rb"native IMS diagnostic reduction failed code=[a-z0-9_]+"
    rb"(?: [a-z][a-z0-9_]*=(?:-?[0-9]+|[a-z0-9][a-z0-9_-]*))*\n"
)
# Every member of this set has an explicit fieldless ReduceError emitter on
# the public-v37 adapter/core path.  Semantic invalid families are kept
# separate below so a reserved structured code can never fall through bare.
CODE_ONLY_REDUCER_CODES = {
    "input_bytes_bound", "input_line_bound", "experiment_contract",
    "final_observation_strategy_contract", "nas_auto_register_shape",
    "nas_auto_register_continuity_shape",
    "nas_auto_register_readiness_shape", "nas_auto_register_readiness_order",
    "imsa_pre_window_shape", "imsa_pre_window_order",
    "cellular_done_shape", "call_done_shape",
    "ims_link_liveness_shape", "ims_link_liveness_order",
    "nas_owner_lifetime_shape", "nas_owner_lifetime_order",
    "ims_wds_second_start_shape", "wms_transport_registration_contract",
    "nas_primary_projection_invalid", "io", "internal",
}
STRUCTURED_REDUCER_CODES = {
    "nas_auto_register_order",
    "nas_auto_register_continuity_order",
    "imsa_pre_window_invalid", "nas_auto_register_invalid",
    "nas_auto_register_continuity_invalid",
    "nas_auto_register_readiness_invalid",
    "cellular_done_invalid", "ims_link_liveness_invalid",
    "stage0_payload_completion_invalid", "nas_owner_lifetime_invalid",
    "ims_wds_second_start_invalid", "ims_wds_second_start_order",
}
REDUCER_CODES = CODE_ONLY_REDUCER_CODES | STRUCTURED_REDUCER_CODES
# @ref LLP 0157#v27-closed-nas-order-checkpoint-projection — Public NAS
# order failures expose only a frozen throw-site and closed subordinate code.
V27_PRIVATE_ADAPTER_SUBORDINATE_CODES = frozenset({
    "begin_contract", "call_done_order", "call_done_shape",
    "cellular_done_order", "cellular_done_shape", "dfs_policy_contract",
    "dfs_socket_contract", "dial_disabled_contract", "experiment_contract",
    "final_observation_strategy_contract",
    "imsa_final_entry_contract", "imsa_final_invalid_order",
    "imsa_final_invalid_shape", "imsa_final_observation_invalid",
    "imsa_final_slot_contract", "imsa_final_terminal_contract",
    "imsa_pair_eof", "imsa_pre_domain", "imsa_pre_no_registration",
    "imsa_pre_order", "imsa_pre_shape", "imsa_pre_tuple",
    "imsa_pre_window_invalid", "imsa_pre_window_order",
    "imsa_pre_window_shape", "imsa_registration_after_terminal",
    "imsa_registration_attempt_sequence", "imsa_registration_before_dfs",
    "imsa_registration_domain", "imsa_registration_no_status",
    "imsa_registration_previous_voice", "imsa_registration_shape",
    "imsa_registration_tuple", "imsa_registration_without_pre",
    "imsa_terminal_contract", "imsa_voice_domain", "imsa_voice_order",
    "imsa_voice_shape", "imsa_voice_tuple",
    "ims_owner_connection_contract", "ims_owner_immediate_settings_contract",
    "ims_owner_passive_connect_invalid",
    "ims_owner_passive_connect_invalid_order",
    "ims_owner_passive_connect_invalid_shape",
    "ims_owner_post_dfs_link_contract",
    "ims_owner_post_dfs_settings_contract", "ims_owner_ready_contract",
    "ims_owner_settings_deferred_contract", "ims_wds_continuity_invalid",
    "ims_wds_continuity_invalid_shape", "ims_wds_continuity_order",
    "input_bytes_bound", "input_line_bound", "internal",
    "legacy_nas_terminal_order", "mode_contract",
    "nas_primary_projection_invalid", "payload_done_duplicate",
    "payload_done_failures", "payload_done_order", "payload_done_shape",
    "wds_ready_contract", "wds_settings_contract",
})
V27_PRE_WINDOW_ADAPTER_SUBORDINATE_CODES = (
    V27_PRIVATE_ADAPTER_SUBORDINATE_CODES
    - {"imsa_pre_window_order", "imsa_pre_window_shape"}
)
V27_NAS_AUTO_REGISTER_ORDER_ALLOWED = {
    checkpoint: frozenset({"nas_auto_register_order"})
    for checkpoint in (
        "cellular-before-prefix-state", "cellular-dms-relation",
        "cellular-pre-window-relation", "cellular-cutoff-state",
        "cellular-terminal-status-relation",
        "cellular-success-marker-forbidden", "cellular-generic-failure-domain",
        "cellular-action-state", "cellular-invalid-marker-required",
        "cellular-pre-window-blocker-domain", "cellular-blocker-relation",
        "cellular-marker-relation", "cellular-liveness-pre-status",
        "cellular-liveness-marker-fsm", "cellular-liveness-status-relation",
        "action-entry-wds-adjacency", "cellular-invalid-marker-state",
        "prefix-terminal-state", "action-entry-state", "action-slot-state",
        "action-cutoff-state", "action-invalid-reachability",
        "action-invalid-wds-relation", "action-invalid-wds-unexpected",
        "cellular-done-duplicate", "cellular-liveness-done-status",
        "call-without-cellular", "call-without-continuity",
        "terminal-eof-state",
    )
}
V27_NAS_AUTO_REGISTER_ORDER_ALLOWED.update({
    "upstream-success-adapter": V27_PRIVATE_ADAPTER_SUBORDINATE_CODES,
    "completed-action-prefix-adapter": V27_PRIVATE_ADAPTER_SUBORDINATE_CODES,
    "post-payload": frozenset({"payload_done_duplicate"}),
    "cellular-invalid-marker-adjacency": frozenset({"cellular_done_order"}),
    "cellular-done-adjacency": frozenset({"call_done_order"}),
    "legacy-terminal-forbidden": frozenset({"legacy_nas_terminal_order"}),
    "pre-window-state": frozenset({"imsa_pre_window_order"}),
    "pre-window-adapter": V27_PRE_WINDOW_ADAPTER_SUBORDINATE_CODES,
})
# @ref LLP 0157#v28-closed-pid1-payload-completion-tail-projection —
# classify only the reducer's closed PID1-tail checkpoint/reason pairs.
V28_STAGE0_PAYLOAD_COMPLETION_ALLOWED = {
    checkpoint: frozenset({"shape", "order", "relation"})
    for checkpoint in (
        "payload-exit", "payload-snapshot", "control-done", "tail-ticks",
    )
}
V28_STAGE0_PAYLOAD_COMPLETION_ALLOWED["terminal-eof"] = frozenset({"order"})
# @ref LLP 0157#v29-a0-plus63000-nas-owner-lifetime-discriminator — project
# only the exact strategy-reachable producer failure union; raw progress and
# timing values have already been checked and discarded by the reducer.
V29_NAS_OWNER_LIFETIME_ALLOWED = {
    "close-nas-owner-at-cutoff": frozenset({
        ("cutoff-action", "internal-contract", "terminal-progress"),
        ("cutoff-action", "clock-invalid", "action-origin"),
        ("cutoff-action", "deadline-missed", "action-deadline"),
        ("cutoff-action", "wds-drain-invalid", "entry-wds-drain"),
        (
            "cutoff-action", "wds-continuity-loss",
            "entry-wds-continuity",
        ),
        ("cutoff-action", "owner-close-failed", "owner-action"),
        (
            "continuity-release", "internal-contract",
            "continuity-release",
        ),
    }),
    "retain-nas-owner-through-continuity": frozenset({
        ("cutoff-action", "internal-contract", "terminal-progress"),
        ("cutoff-action", "clock-invalid", "action-origin"),
        ("cutoff-action", "deadline-missed", "action-deadline"),
        ("cutoff-action", "wds-drain-invalid", "entry-wds-drain"),
        (
            "cutoff-action", "wds-continuity-loss",
            "entry-wds-continuity",
        ),
        ("cutoff-action", "internal-contract", "owner-action"),
        (
            "continuity-release", "internal-contract",
            "continuity-release",
        ),
        (
            "continuity-release", "owner-close-failed",
            "continuity-release",
        ),
    }),
}
# @ref LLP 0157#v30-a0-plus46000-accepted-second-same-owner-ims-wds-start-discriminator
# — accept only the producer's strategy-reachable closed failure triples.
V30_IMS_WDS_SECOND_START_ALLOWED = {
    "reserve-second-same-owner-ims-wds-start": frozenset({
        ("action-entry", "internal-contract", "action-entry"),
        ("action-entry", "clock-invalid", "action-origin"),
        ("action-entry", "deadline-missed", "send-deadline"),
        ("action-entry", "wds-drain-invalid", "entry-wds-drain"),
        ("action-entry", "wds-continuity-loss", "entry-wds-continuity"),
        ("action-entry", "internal-contract", "start-reserve"),
        ("action-window", "wds-pump-invalid", "action-window-rx"),
        ("action-window", "wds-continuity-loss", "action-window-continuity"),
        ("action-terminal", "wds-drain-invalid", "exit-wds-drain"),
        ("action-terminal", "wds-continuity-loss", "exit-wds-continuity"),
        ("action-terminal", "deadline-missed", "action-deadline"),
    }),
    "send-second-same-owner-ims-wds-start-once": frozenset({
        ("action-entry", "internal-contract", "action-entry"),
        ("action-entry", "clock-invalid", "action-origin"),
        ("action-entry", "deadline-missed", "send-deadline"),
        ("action-entry", "wds-drain-invalid", "entry-wds-drain"),
        ("action-entry", "wds-continuity-loss", "entry-wds-continuity"),
        ("action-entry", "internal-contract", "start-request"),
        ("action-entry", "start-send-failed", "start-send"),
        ("action-window", "wds-pump-invalid", "action-window-rx"),
        ("action-window", "wds-continuity-loss", "action-window-continuity"),
        ("action-window", "deadline-missed", "start-response-deadline"),
        ("action-window", "start-response-invalid", "start-response"),
        ("action-window", "start-rejected", "start-result"),
        ("action-window", "start-response-invalid", "start-handle"),
        ("action-terminal", "wds-drain-invalid", "exit-wds-drain"),
        ("action-terminal", "wds-continuity-loss", "exit-wds-continuity"),
        ("action-terminal", "deadline-missed", "action-deadline"),
    }),
}
# @ref LLP 0157#v36-privacy-closed-ims-wds-second-start-rejection-class-projection
# — append one producer-validated class to every v36 public invalid detail.
V36_IMS_WDS_SECOND_START_ALLOWED = {
    strategy: frozenset(
        (*detail, "not-applicable") for detail in details
    )
    for strategy, details in V30_IMS_WDS_SECOND_START_ALLOWED.items()
}
_V36_REJECTION_TARGET = (
    "action-window", "start-rejected", "start-result", "not-applicable",
)
V36_IMS_WDS_SECOND_START_ALLOWED[
    "send-second-same-owner-ims-wds-start-once"
] = (
    V36_IMS_WDS_SECOND_START_ALLOWED[
        "send-second-same-owner-ims-wds-start-once"
    ]
    - {_V36_REJECTION_TARGET}
    | {
        ("action-window", "start-rejected", "start-result", value)
        for value in (
            "canonical-no-effect",
            "canonical-other-error",
            "noncanonical-rejected-pair",
        )
    }
)
# @ref LLP 0157#v31-closed-ims-wds-second-start-order-checkpoint-projection
# — v31 exposes only the reducer throw-site class and its finite subordinate
# relation; the rejected record and all dynamic fields remain discarded.
V31_IMS_WDS_SECOND_START_ORDER_ALLOWED = {
    "action-await": frozenset({"unexpected-parent-record"}),
    "action-terminal": frozenset({"producer-state", "strategy-tuple"}),
    "action-invalid": frozenset({
        "producer-state", "row-tuple", "predecessor-relation",
    }),
    "wds-predecessor": frozenset({
        "producer-state", "continuity-relation", "invalid-adjacency",
    }),
    "post-terminal-slot": frozenset({"next-parent-record"}),
    "invalid-tail": frozenset({
        "voice-gate", "marker-order", "buffered-result", "wlan0-absence",
        "payload-done",
    }),
    "cellular-join": frozenset({
        "nonaxis-status", "marker-state", "done-relation", "qmi-status",
    }),
    "terminal-eof": frozenset({"incomplete"}),
}
# @ref LLP 0157#v35-post-qmi-failed-buffered-wait-wrapper-tail-normalization
# — v35 adds one closed relation for the fixed marker that follows the held
# status-1 buffered wait; every v31-v34 pair remains byte-for-byte unchanged.
V35_IMS_WDS_SECOND_START_ORDER_ALLOWED = {
    checkpoint: subordinate_codes
    for checkpoint, subordinate_codes
    in V31_IMS_WDS_SECOND_START_ORDER_ALLOWED.items()
}
V35_IMS_WDS_SECOND_START_ORDER_ALLOWED["invalid-tail"] = (
    V31_IMS_WDS_SECOND_START_ORDER_ALLOWED["invalid-tail"]
    | {"failed-wait-marker"}
)
# @ref LLP 0157#v33-closed-nas-auto-register-continuity-order-checkpoint-projection
# — close every direct or mapped v32 continuity-order throw site over its
# caught finite ErrorCode domain without retaining rejected input.
V33_NAS_AUTO_REGISTER_CONTINUITY_ORDER_ALLOWED = {
    checkpoint: frozenset({"nas_auto_register_continuity_order"})
    for checkpoint in (
        "continuity-terminal-position",
        "continuity-terminal-wds-required",
        "continuity-invalid-position-or-final-record",
        "continuity-invalid-final-relation",
        "voice-gate-to-continuity-entry",
        "cutoff-to-voice-gate",
        "final-wds-to-final-invalid",
        "voice-gate-state",
        "continuity-entry-state",
        "final-wds-state",
        "final-invalid-duplicate",
        "final-invalid-translation",
        "continuity-terminal-state",
        "continuity-terminal-final-kind",
        "continuity-terminal-final-invalid-required",
        "continuity-terminal-final-invalid-relation",
        "continuity-invalid-state",
        "continuity-invalid-private-start",
        "continuity-invalid-private-unexpected-success",
        "payload-done-state",
        "finish-observed-unexpected-success",
    )
}
V33_NAS_AUTO_REGISTER_CONTINUITY_ORDER_ALLOWED.update({
    "continuity-invalid-private-core": (
        V27_PRIVATE_ADAPTER_SUBORDINATE_CODES
        - {"imsa_final_observation_invalid", "ims_wds_continuity_invalid"}
    ),
    "finish-actual-core": V27_PRIVATE_ADAPTER_SUBORDINATE_CODES,
    "finish-observed-core": (
        V27_PRIVATE_ADAPTER_SUBORDINATE_CODES
        - {"ims_wds_continuity_invalid"}
    ),
    "finish-synthetic-core": V27_PRIVATE_ADAPTER_SUBORDINATE_CODES,
})
# @ref LLP 0157#v34-closed-voice-gate-state-source-ordered-first-failed-check-projection
# — v34 preserves the v33 checkpoint/subordinate relation and appends one
# closed failed-check value to every admitted status row.
V34_NAS_AUTO_REGISTER_VOICE_GATE_STATE_FAILED_CHECKS = frozenset({
    "gate-record-exact", "gate-required", "gate-not-seen",
    "gate-not-pending", "action-cutoff", "continuity-before-entry",
})
V34_NAS_AUTO_REGISTER_CONTINUITY_ORDER_ALLOWED = {
    (checkpoint, subordinate_code): frozenset({"not-applicable"})
    for checkpoint, subordinate_codes
    in V33_NAS_AUTO_REGISTER_CONTINUITY_ORDER_ALLOWED.items()
    for subordinate_code in subordinate_codes
}
V34_NAS_AUTO_REGISTER_CONTINUITY_ORDER_ALLOWED[
    ("voice-gate-state", "nas_auto_register_continuity_order")
] = V34_NAS_AUTO_REGISTER_VOICE_GATE_STATE_FAILED_CHECKS
V19_DETAIL_FIELDS = {
    "nas_auto_register_order": ("checkpoint", "subordinate_code"),
    "nas_auto_register_continuity_order": (
        "checkpoint", "subordinate_code", "failed_check",
    ),
    "stage0_payload_completion_invalid": ("checkpoint", "reason"),
    "nas_owner_lifetime_invalid": ("boundary", "reason", "failed_check"),
    "ims_wds_second_start_invalid": (
        "boundary", "reason", "failed_check", "rejection_class",
    ),
    "ims_wds_second_start_order": ("checkpoint", "subordinate_code"),
    "cellular_done_invalid": (
        "strategy", "failed_gate", "pre_window_entry_blocker",
        "action_state", "action_slots_completed",
        "continuity_state", "continuity_result",
        "readiness_slots_completed", "dms_success",
        "imsa_pre_window_status", "post_general_wds_success",
        "nas_action_status", "ims_link_liveness_status",
        "nas_owner_lifetime_status",
        "ims_wds_second_start_status",
        "nas_continuity_status",
        "nas_readiness_status", "nas_serving_observation",
        "nas_legacy_registration_one",
        "expected_nas_legacy_registration_one", "cellular_fixed_failure",
    ),
    "ims_link_liveness_invalid": (
        "strategy", "slot", "boundary", "reason", "failed_check",
        "liveness_status", "nas_requests_sent", "nas_responses",
        "nas_transactions_reserved", "nas_slots_completed",
        "nas_drain_checkpoints", "nas_next_transaction",
        "ims_wds_next_transaction", "imsa_next_transaction",
        "first_connected_age_ms", "action_origin_offset_ms",
        "action_deadline_ms", "deadline_met", "interface_ready",
        "source_ready", "socket_ready", "packet_ready",
        "entry_wds_drains", "packet_reserved", "packet_sent",
        "send_successes",
    ),
    "nas_auto_register_invalid": (
        "strategy", "slot", "boundary", "reason", "failed_check",
        "action_window_status", "nas_requests_sent", "nas_responses",
        "nas_transactions_reserved", "nas_slots_completed",
        "nas_drain_checkpoints", "nas_indications_consumed",
        "nas_legacy_registration_one", "nas_next_transaction", "owner_closed",
        "ims_wds_drains", "imsa_drain_checkpoints",
        "ims_wds_next_transaction", "imsa_next_transaction",
    ),
    "nas_auto_register_continuity_invalid": (
        "strategy", "boundary", "result", "continuity_status",
        "final_slots_completed", "final_wds_drains", "status",
        "reconfiguration", "wrong_family", "recovered", "current_connected",
        "malformed", "drain", "cause_shape", "basic_end", "verbose_type",
        "verbose_end", "bearer_age_5s_bucket", "final_age_3s_bucket",
        "nas_next_transaction", "ims_wds_next_transaction",
        "imsa_next_transaction",
    ),
    "nas_auto_register_readiness_invalid": (
        "strategy", "slot", "boundary", "reason", "failed_check",
        "readiness_status", "slots_completed", "registration_requests",
        "voice_requests", "response_successes", "registration_ready",
        "voice_ready_wwan", "imsa_next_transaction",
    ),
}
PRE_INVALID_FIELDS = (
    "strategy", "slot", "boundary", "reason", "failed_check",
    "pre_window_status", "slots_completed", "imsa_drain_checkpoints",
    "ims_wds_drains", "imsa_registration_requests",
    "imsa_response_successes", "imsa_registration_present",
    "imsa_registration_nonzero", "imsa_next_transaction",
    "ims_wds_next_transaction",
)
PRE_WDS_INVALID_SUFFIX = (
    "status", "reconfiguration", "wrong_family", "recovered",
    "current_connected", "malformed", "drain", "cause_shape",
    "basic_end", "verbose_type", "verbose_end", "bearer_age_5s_bucket",
)

# @ref LLP 0157#images-155-and-156-results-and-v23-nas-tail-query-discriminator
# — close the public v23 action-invalid projection without hidden C state.
def v23_action_invalid_detail_reachable(values):
    """Validate the strongest producer tuple visible in public stderr.

    The admitted reducer owns the relational check against the preceding raw
    indication checkpoint.  That checkpoint is deliberately absent from the
    public failure receipt, so this verifier existentially projects it while
    still closing every absolute boundary/check/reason/progress constraint.
    """
    uint_names = (
        "action_window_status", "nas_requests_sent", "nas_responses",
        "nas_transactions_reserved", "nas_slots_completed",
        "nas_drain_checkpoints", "nas_indications_consumed",
        "nas_legacy_registration_one", "nas_next_transaction",
        "owner_closed", "ims_wds_drains", "imsa_drain_checkpoints",
        "ims_wds_next_transaction", "imsa_next_transaction",
    )
    if re.fullmatch(r"-1|0|[1-9][0-9]*", values.get("slot", "")) is None:
        return False
    if any(
        re.fullmatch(r"0|[1-9][0-9]*", values.get(name, "")) is None
        for name in uint_names
    ):
        return False
    slot = int(values["slot"])
    status = int(values["action_window_status"])
    sent = int(values["nas_requests_sent"])
    responses = int(values["nas_responses"])
    reserved = int(values["nas_transactions_reserved"])
    completed = int(values["nas_slots_completed"])
    drains = int(values["nas_drain_checkpoints"])
    indications = int(values["nas_indications_consumed"])
    legacy_one = int(values["nas_legacy_registration_one"])
    transaction = int(values["nas_next_transaction"])
    owner_closed = int(values["owner_closed"])
    wds_drains = int(values["ims_wds_drains"])
    imsa_drains = int(values["imsa_drain_checkpoints"])
    strategy = values.get("strategy")
    boundary = values.get("boundary")
    reason = values.get("reason")
    failed_check = values.get("failed_check")
    if (
        strategy not in NAS_TAIL_STRATEGIES
        or int(values["ims_wds_next_transaction"]) not in {8, 9}
        or int(values["imsa_next_transaction"]) != 3
        or legacy_one != 0
        or not 0 <= indications <= 64
        or (reason == "indication-cap" and indications != 64)
    ):
        return False
    poll_tail, total_reserved, total_sent = (False, 25, 5)
    receive_reasons = {
        "transport", "response-status", "response-shape", "serving-state",
        "deadline", "unexpected-response", "unexpected-packet-type",
        "peer-mismatch", "packet-oversize", "wire-invalid",
        "indication-cap",
    }
    no_response_reasons = {
        "transport", "deadline", "unexpected-response",
        "unexpected-packet-type", "peer-mismatch", "packet-oversize",
        "wire-invalid", "indication-cap",
    }
    if failed_check == "owner-close":
        expected = (total_sent, total_sent, total_reserved, 7, 15, 31)
        return (
            slot == 7 and boundary == "owner-close"
            and reason == "transaction" and status == 1
            and legacy_one == 0
            and sent <= 29 and responses <= 29 and reserved <= 25
            and completed <= 7 and drains <= 15
            and 1 <= transaction <= 31
            and owner_closed == 1 and wds_drains == 1 and imsa_drains == 1
            and (sent, responses, reserved, completed, drains, transaction)
            != expected
        )
    if (
        responses > sent or sent - responses > 1
        or transaction != sent + reserved + 1
        or reserved > total_reserved or status not in {1, 2}
        or (strategy == "reserve-nas-tail-24" and legacy_one != 0)
    ):
        return False
    if failed_check == "internal-contract":
        return (
            slot == -1 and boundary == "prefix-open" and status == 1
            and reason in {"internal-contract", "transaction"}
            and (sent, responses, reserved, completed, drains, indications,
                 legacy_one, transaction, wds_drains, imsa_drains)
            == (0, 0, 0, 0, 0, 0, 0, 1, 0, 0)
            and owner_closed == int(reason == "transaction")
        )
    if failed_check == "prefix-open":
        return (
            slot == -1 and boundary == "prefix-open" and reason == "lookup"
            and status == 1 and owner_closed == 0
            and (sent, responses, reserved, completed, drains, indications,
                 legacy_one, transaction, wds_drains, imsa_drains)
            == (0, 0, 0, 0, 0, 0, 0, 1, 0, 0)
        )
    prefix_steps = {
        "bind": (0, "prefix-bind-response"),
        "serving": (1, "prefix-serving-response"),
        "system": (2, "prefix-system-response"),
        "signal": (3, "prefix-signal-response"),
        "rf-band": (4, "prefix-rf-band-response"),
    }
    for name, (prior, expected_boundary) in prefix_steps.items():
        send_check = "prefix-" + name + "-send"
        response_check = "prefix-" + name + "-response"
        if failed_check not in {send_check, response_check}:
            continue
        if (
            slot != -1 or boundary != expected_boundary or status != 1
            or reserved != 0 or completed != 0 or drains != 0
            or legacy_one != 0 or owner_closed != 1
            or wds_drains != 0 or imsa_drains != 0
        ):
            return False
        if failed_check == send_check:
            return (
                reason == "transport" and sent == prior
                and responses == prior and transaction == prior + 1
                and (prior != 0 or indications == 0)
            )
        if reason == "clock":
            return (
                sent == prior and responses == prior
                and transaction == prior + 1
                and (prior != 0 or indications == 0)
            )
        if reason not in receive_reasons:
            return False
        if reason == "serving-state":
            return (
                name == "serving" and sent == prior + 1
                and responses in {prior, prior + 1}
                and transaction == prior + 2
            )
        return (
            sent == prior + 1 and responses == prior
            and transaction == prior + 2
        )
    if failed_check == "transaction" and slot == -1:
        return (
            boundary == "prefix-rf-band-response" and reason == "transaction"
            and status == 1 and owner_closed == 1
            and (sent, responses, reserved, completed, drains, legacy_one,
                 transaction, wds_drains, imsa_drains)
            == (5, 5, 0, 0, 0, 0, 6, 0, 0)
        )
    if failed_check == "entry-imsa-drain":
        return (
            slot == -1 and boundary == "entry-imsa-drain"
            and reason == "imsa-drain" and status == 1
            and (sent, responses, reserved, completed, drains, legacy_one,
                 transaction, owner_closed, wds_drains, imsa_drains)
            == (5, 5, 0, 0, 0, 0, 6, 1, 0, 0)
        )
    if failed_check in {"entry-wds-drain", "entry-wds-continuity"}:
        semantic = failed_check == "entry-wds-continuity"
        return (
            slot == -1 and boundary == "entry-wds-drain"
            and reason == ("wds-continuity" if semantic else "wds-drain")
            and status == (2 if semantic else 1)
            and (sent, responses, reserved, completed, drains, legacy_one,
                 transaction, owner_closed, wds_drains, imsa_drains)
            == (5, 5, 0, 0, 0, 0, 6, 1, 0, 1)
        )
    if failed_check == "origin-clock":
        return (
            slot == -1 and boundary == "origin" and reason == "clock"
            and status == 1
            and (sent, responses, reserved, completed, drains, legacy_one,
                 transaction, owner_closed, wds_drains, imsa_drains)
            == (5, 5, 0, 0, 0, 0, 6, 1, 1, 1)
        )
    if failed_check == "window-end-rx":
        return (
            slot == 7 and boundary == "window-end" and status == 1
            and reason in no_response_reasons and sent == total_sent
            and responses == total_sent and reserved == total_reserved
            and completed == 7 and drains == 14 and transaction == 31
            and owner_closed == 1 and wds_drains == 1 and imsa_drains == 1
        )
    if (
        status != 1 or not 0 <= slot < 7 or owner_closed != 1
        or wds_drains != 1 or imsa_drains != 1
        or (slot == 0 and legacy_one != 0)
    ):
        return False
    prior_groups = max(0, slot - 1)
    base_sent = 5 + (4 * prior_groups if poll_tail else 0)
    base_reserved = (
        0 if slot == 0 else 1 + (0 if poll_tail else 4 * prior_groups)
    )
    base = (base_sent, base_sent, base_reserved, slot, 2 * slot,
            base_sent + base_reserved + 1)
    def legacy_reachable(response_count):
        if strategy == "reserve-nas-tail-24":
            return legacy_one == 0
        if slot == 0 or (slot == 1 and response_count == base_sent):
            return legacy_one == 0
        return legacy_one in {0, 1}
    if failed_check in {"slot-start-clock", "slot-start-deadline"}:
        return (
            boundary == "slot-start"
            and reason == ("clock" if failed_check == "slot-start-clock"
                           else "deadline")
            and (sent, responses, reserved, completed, drains, transaction)
            == base
            and legacy_reachable(responses)
        )
    if (
        failed_check == "transaction" and slot == 0
        and boundary == "slot-start"
    ):
        return (
            reason == "transaction"
            and (sent, responses, reserved, completed, drains, transaction)
            == base
            and legacy_reachable(responses)
        )
    if failed_check == "treatment-reserve":
        if boundary != "request-window" or reason != "transaction":
            return False
        progress = (sent, responses, reserved, completed, drains, transaction)
        if slot == 0:
            return progress == base
        if strategy != "reserve-nas-tail-24":
            return False
        return any(
            progress == (
                5, 5, base_reserved + ordinal, slot, 2 * slot,
                6 + base_reserved + ordinal,
            )
            for ordinal in range(4)
        )
    if failed_check == "transaction" and boundary == "slot-end":
        full_sent = base_sent + (4 if poll_tail and slot > 0 else 0)
        full_reserved = base_reserved + (1 if slot == 0 else (
            0 if poll_tail else 4
        ))
        return (
            reason == "transaction"
            and (sent, responses, reserved, completed, drains, transaction)
            == (full_sent, full_sent, full_reserved, slot + 1,
                2 * (slot + 1), full_sent + full_reserved + 1)
            and legacy_reachable(responses)
        )
    if failed_check in {"request-send", "request-response", "transaction"}:
        if slot == 0 or not poll_tail:
            return False
        for ordinal in range(4):
            before = (
                base_sent + ordinal, base_sent + ordinal, base_reserved, slot,
                2 * slot, base_sent + base_reserved + ordinal + 1,
            )
            after_send = (
                base_sent + ordinal + 1, base_sent + ordinal, base_reserved,
                slot, 2 * slot, base_sent + base_reserved + ordinal + 2,
            )
            progress = (sent, responses, reserved, completed, drains,
                        transaction)
            if (
                failed_check == "transaction" and reason == "transaction"
                and boundary == "request-window" and progress == before
                and legacy_reachable(responses)
            ):
                return True
            if (
                failed_check == "request-send" and reason == "transport"
                and boundary == "request-window" and progress == before
                and legacy_reachable(responses)
            ):
                return True
            if (
                failed_check == "request-response"
                and reason in (receive_reasons if ordinal == 0
                               else receive_reasons - {"serving-state"})
                and boundary == "request-window" and progress == after_send
                and legacy_reachable(responses)
            ):
                return True
        return False
    full_sent = base_sent + (4 if poll_tail and slot > 0 else 0)
    full_reserved = base_reserved + (1 if slot == 0 else (
        0 if poll_tail else 4
    ))
    full = (full_sent, full_sent, full_reserved, slot,
            full_sent + full_reserved + 1)
    progress = (sent, responses, reserved, completed, transaction)
    if not legacy_reachable(responses):
        return False
    if failed_check == "request-window-rx":
        return (
            boundary == "request-window" and reason in no_response_reasons
            and progress == full and drains == 2 * slot
        )
    if failed_check == "rx-cutoff-rx":
        return (
            boundary == "rx-cutoff" and reason in no_response_reasons
            and progress == full and drains == 2 * slot + 1
        )
    if failed_check == "slot-end-deadline":
        return (
            boundary == "slot-end" and reason == "deadline"
            and progress == full and drains == 2 * slot + 2
        )
    if failed_check == "transaction":
        return (
            boundary == "slot-end" and reason == "transaction"
            and (sent, responses, reserved, completed, transaction)
            == (full_sent, full_sent, full_reserved, slot + 1,
                full_sent + full_reserved + 1)
            and drains == 2 * slot + 2
        )
    return False


# @ref LLP 0157#v30-a0-plus46000-accepted-second-same-owner-ims-wds-start-discriminator
# — join the public NAS failure tuple to the tx8 -> tx9 action boundary.
def v30_action_invalid_wds_cursor_reachable(values):
    slot = int(values["slot"])
    boundary = values["boundary"]
    failed_check = values["failed_check"]
    observed = int(values["ims_wds_next_transaction"])
    slot5_post_action = (
        slot == 5
        and boundary == "slot-end"
        and failed_check in {"slot-end-deadline", "transaction"}
    )
    if observed == 8:
        return slot < 5 or (slot == 5 and not slot5_post_action)
    if observed == 9:
        return slot > 5 or slot5_post_action
    return False


def v30_defensive_nas_progress_guard_reachable(values):
    """Project either negated exact-progress guard after owner close."""
    maxima = {
        "action_window_status": 2,
        "nas_requests_sent": 29,
        "nas_responses": 29,
        "nas_transactions_reserved": 25,
        "nas_slots_completed": 7,
        "nas_drain_checkpoints": 15,
        "nas_indications_consumed": 64,
        "nas_legacy_registration_one": 1,
        "nas_next_transaction": 31,
        "owner_closed": 1,
        "ims_wds_drains": 1,
        "imsa_drain_checkpoints": 1,
        "ims_wds_next_transaction": 9,
        "imsa_next_transaction": 3,
    }
    parsed = {
        name: _closed_uint(values.get(name, ""), maximum)
        for name, maximum in maxima.items()
    }
    if any(value is None for value in parsed.values()):
        return False
    common = (
        values.get("reason") == "transaction"
        and values.get("failed_check") == "transaction"
        and parsed["action_window_status"] == 1
        and parsed["owner_closed"] == 1
        and 1 <= parsed["nas_next_transaction"] <= 31
        and parsed["ims_wds_next_transaction"] in {8, 9}
        and parsed["imsa_next_transaction"] == 3
    )
    return common and (
        (
            values.get("slot") == "5"
            and values.get("boundary") == "rx-cutoff"
        )
        or (
            values.get("slot") == "7"
            and values.get("boundary") == "window-end"
        )
    )


# @ref LLP 0157#v26-c0-plus110-late-ims-router-solicitation-discriminator —
# close the public C0+110 liveness-invalid projection over exact source stages.
def v26_ims_link_liveness_invalid_detail_reachable(values):
    integer_names = (
        "slot", "liveness_status", "nas_requests_sent", "nas_responses",
        "nas_transactions_reserved", "nas_slots_completed",
        "nas_drain_checkpoints", "nas_next_transaction",
        "ims_wds_next_transaction", "imsa_next_transaction",
        "first_connected_age_ms", "action_origin_offset_ms",
        "action_deadline_ms", "deadline_met", "interface_ready",
        "source_ready", "socket_ready", "packet_ready",
        "entry_wds_drains", "packet_reserved", "packet_sent",
        "send_successes",
    )
    parsed = {}
    for name in integer_names:
        raw = values.get(name, "")
        pattern = r"-1|0|[1-9][0-9]*" if name == "slot" else r"0|[1-9][0-9]*"
        if re.fullmatch(pattern, raw) is None:
            return False
        parsed[name] = int(raw)
    strategy = values.get("strategy")
    boundary = values.get("boundary")
    check = values.get("failed_check")
    reason_by_check = {
        "internal-contract": "internal-contract",
        "action-origin": "clock-invalid",
        "interface-ready": "interface-not-ready",
        "source-ready": "source-not-ready",
        "socket-ready": "socket-not-ready",
        "packet-ready": "packet-not-ready",
        "action-deadline": "deadline-missed",
        "interface-revalidate": "interface-not-ready",
        "source-revalidate": "source-not-ready",
        "entry-wds-drain": "wds-drain-invalid",
        "entry-wds-continuity": "wds-continuity-loss",
        "packet-reserve": "internal-contract",
        "packet-send": "send-failed",
        "socket-close": "socket-close-failed",
        "terminal-progress": "internal-contract",
    }
    if (
        strategy not in IMS_LINK_LIVENESS_STRATEGIES
        or boundary not in {"prepare", "slot-idle"}
        or check not in reason_by_check
        or values.get("reason") != reason_by_check[check]
        or parsed["slot"] != {"prepare": -1, "slot-idle": 4}[boundary]
        or parsed["liveness_status"]
            != (2 if check == "entry-wds-continuity" else 1)
        or parsed["first_connected_age_ms"] != 110000
        or parsed["action_deadline_ms"] != 100
    ):
        return False
    progress = tuple(
        parsed[name]
        for name in (
            "nas_requests_sent", "nas_responses", "nas_transactions_reserved",
            "nas_slots_completed", "nas_drain_checkpoints",
            "nas_next_transaction", "ims_wds_next_transaction",
            "imsa_next_transaction",
        )
    )
    if progress != {
        "prepare": (5, 5, 0, 0, 0, 6, 8, 3),
        "slot-idle": (5, 5, 17, 4, 10, 23, 8, 3),
    }[boundary]:
        return False
    ready = tuple(
        parsed[name]
        for name in (
            "deadline_met", "interface_ready", "source_ready", "socket_ready",
            "packet_ready", "entry_wds_drains", "packet_reserved",
            "packet_sent", "send_successes",
        )
    )
    zero = (0, 0, 0, 0, 0, 0, 0, 0, 0)
    valid_offset = 37000 <= parsed["action_origin_offset_ms"] <= 44900
    if boundary == "prepare":
        if check == "action-origin":
            return parsed["action_origin_offset_ms"] == 0 and ready == zero
        prefixes = {
            "internal-contract": zero,
            "interface-ready": zero,
            "source-ready": (0, 1, 0, 0, 0, 0, 0, 0, 0),
            "socket-ready": (0, 1, 1, 0, 0, 0, 0, 0, 0),
            "packet-ready": (0, 1, 1, 1, 0, 0, 0, 0, 0),
        }
        return valid_offset and check in prefixes and ready == prefixes[check]
    if not valid_offset:
        return False
    arm = IMS_LINK_LIVENESS_STRATEGIES[strategy]
    pre_action = (0, 1, 1, 1, 1, 0, 0, 0, 0)
    post_drain = (0, 1, 1, 1, 1, 1, 0, 0, 0)
    post_action = (0, 1, 1, 1, 1, 1, *arm)
    closed = (1, 1, 1, 1, 1, 1, *arm)
    if check == "action-deadline":
        return ready in {pre_action, post_drain, post_action}
    if check in {
        "interface-revalidate", "source-revalidate", "entry-wds-drain",
        "entry-wds-continuity",
    }:
        return ready == pre_action
    if check == "packet-reserve":
        return strategy == "reserve-late-ims-rs-once" and ready == post_drain
    if check == "packet-send":
        return strategy == "send-late-ims-rs-once" and ready == post_drain
    if check == "socket-close":
        return ready == closed
    if check == "terminal-progress":
        return ready in {pre_action, post_drain, closed}
    return False


# @ref LLP 0157#v29-a0-plus63000-nas-owner-lifetime-discriminator — join the
# producer's first failed gate, PRE blocker, liveness status, and owner status.
def v26_cellular_done_invalid_detail_reachable(values):
    integer_names = (
        "action_slots_completed", "readiness_slots_completed", "dms_success",
        "imsa_pre_window_status", "post_general_wds_success",
        "nas_action_status", "ims_link_liveness_status",
        "nas_owner_lifetime_status",
        "ims_wds_second_start_status",
        "nas_continuity_status",
        "nas_readiness_status", "nas_serving_observation",
        "nas_legacy_registration_one",
        "expected_nas_legacy_registration_one",
    )
    parsed = {}
    for name in integer_names:
        raw = values.get(name, "")
        if re.fullmatch(r"0|[1-9][0-9]*", raw) is None:
            return False
        parsed[name] = int(raw)
    strategy = values.get("strategy")
    failed_gate = values.get("failed_gate")
    blocker = values.get("pre_window_entry_blocker")
    action_state = values.get("action_state")
    continuity_state = values.get("continuity_state")
    result = values.get("continuity_result")
    fixed_failure = values.get("cellular_fixed_failure")
    fixed_failures = {"none", "syshealth"}
    if (
        strategy not in NAS_TAIL_STRATEGIES
        or failed_gate not in {
            "dms", "pre-window", "post-general-wds", "cellular-fixed",
        }
        or blocker not in {
            "not-reached", "ims-wds-prefix", "dfs-policy-prefix",
            "post-dfs-settings", "none",
        }
        or fixed_failure not in fixed_failures
    ):
        return False
    no_action = (
        action_state, parsed["action_slots_completed"],
        continuity_state, result, parsed["readiness_slots_completed"],
        parsed["nas_action_status"], parsed["ims_link_liveness_status"],
        parsed["nas_owner_lifetime_status"],
        parsed["ims_wds_second_start_status"],
        parsed["nas_continuity_status"],
        parsed["nas_readiness_status"], parsed["nas_serving_observation"],
        parsed["nas_legacy_registration_one"],
        parsed["expected_nas_legacy_registration_one"],
    ) == (
        "before-prefix", 0, "before-entry", "absent", 0,
        3, 3, 3, 3, 4, 2, 1, 0, 0,
    )
    if failed_gate in {"dms", "pre-window", "post-general-wds"}:
        expected_prefix = {
            "dms": (0, 3, 0),
            "pre-window": (1, 3, 0),
            "post-general-wds": (1, 0, 0),
        }[failed_gate]
        observed_prefix = (
            parsed["dms_success"], parsed["imsa_pre_window_status"],
            parsed["post_general_wds_success"],
        )
        expected_blockers = {
            "dms": {"not-reached"},
            "pre-window": {
                "ims-wds-prefix", "dfs-policy-prefix", "post-dfs-settings",
            },
            "post-general-wds": {"none"},
        }[failed_gate]
        return (
            no_action and observed_prefix == expected_prefix
            and blocker in expected_blockers
            and fixed_failure == "none"
        )
    if (
        failed_gate != "cellular-fixed"
        or blocker != "none"
        or fixed_failure != "syshealth"
        or (
            action_state, parsed["action_slots_completed"], continuity_state,
            parsed["dms_success"], parsed["imsa_pre_window_status"],
            parsed["post_general_wds_success"], parsed["nas_action_status"],
            parsed["ims_link_liveness_status"],
            parsed["nas_owner_lifetime_status"],
            parsed["ims_wds_second_start_status"],
            parsed["nas_serving_observation"],
        ) != ("owner-release", 7, "terminal", 1, 0, 1, 0, 0, 0, 0, 0)
        or parsed["nas_legacy_registration_one"]
            != parsed["expected_nas_legacy_registration_one"]
        or parsed["expected_nas_legacy_registration_one"] != 0
    ):
        return False
    terminal = {
        "survived": (0, 2, 0),
        "target-disconnected": (2, 0, 2),
        "non-target": (3, 0, 2),
    }.get(result)
    return terminal == (
        parsed["nas_continuity_status"],
        parsed["readiness_slots_completed"],
        parsed["nas_readiness_status"],
    )


def _closed_uint(raw, maximum):
    if re.fullmatch(r"0|[1-9][0-9]*", raw) is None:
        return None
    value = int(raw)
    return value if value <= maximum else None


def _closed_signed(raw, minimum, maximum):
    if re.fullmatch(r"0|[1-9][0-9]*|-[1-9][0-9]*", raw) is None:
        return None
    value = int(raw)
    return value if minimum <= value <= maximum else None


def _bucket_at_least(bucket, minimum):
    return bucket == "24plus" or (
        re.fullmatch(r"0|[1-9]|1[0-9]|2[0-3]", bucket) is not None
        and int(bucket) >= minimum
    )


def _cause_shape_reachable(
    cause_shape, basic_end, verbose_type, verbose_end
):
    basic_ends = {
        "absent", "client-end", "network-end", "regular-deactivation",
        "filter-tft", "other",
    }
    verbose_ends = {
        "absent": {"absent"},
        "internal": {
            "pdn-inactivity-timer", "mpit-expired", "network-initiated",
            "app-preempted", "data-policy", "radio-mobility",
            "resource-interface", "other",
        },
        "3gpp": {
            "regular-deactivation", "filter-tft", "auth-profile", "protocol",
            "other",
        },
        "mip": {"other"},
        "cm": {
            "pdn-inactivity-timer", "protocol-timeout", "client-end",
            "regular-deactivation", "explicit-deactivation",
            "radio-mobility", "other",
        },
        "ppp": {"other"},
        "ehrpd": {"other"},
        "ipv6": {"other"},
        "other": {"other"},
    }
    if (
        basic_end not in basic_ends
        or verbose_end not in verbose_ends.get(verbose_type, set())
    ):
        return False
    present = (basic_end != "absent", verbose_type != "absent")
    return {
        "none": (False, False),
        "basic": (True, False),
        "verbose": (False, True),
        "both": (True, True),
    }.get(cause_shape) == present


def _continuity_cause_reachable(
    status, cause_shape, basic_end, verbose_type, verbose_end, bearer_age
):
    if not _cause_shape_reachable(
        cause_shape, basic_end, verbose_type, verbose_end
    ):
        return False
    nonconnected = {
        "unknown", "disconnected", "suspended", "authenticating",
        "reserved", "mixed",
    }
    if status in nonconnected:
        return bearer_age == "24plus" or (
            re.fullmatch(
                r"0|[1-9]|1[0-9]|2[0-3]", bearer_age
            ) is not None
        )
    return cause_shape == "none" and bearer_age == "absent"


def v23_continuity_invalid_detail_reachable(values):
    uint_maxima = {
        "continuity_status": 3,
        "final_slots_completed": 16,
        "final_wds_drains": 33,
        "reconfiguration": 1,
        "wrong_family": 1,
        "recovered": 1,
        "current_connected": 1,
        "malformed": 1,
        "drain": 1,
        "nas_next_transaction": 31,
        "ims_wds_next_transaction": 9,
        "imsa_next_transaction": 3,
    }
    parsed = {
        name: _closed_uint(values.get(name, ""), maximum)
        for name, maximum in uint_maxima.items()
    }
    if any(value is None for value in parsed.values()):
        return False
    boundary = values.get("boundary")
    slots = parsed["final_slots_completed"]
    drains = parsed["final_wds_drains"]
    if boundary == "final-entry" and (slots, drains) == (0, 0):
        attempt, old_boundary = -1, "entry"
    elif boundary == "slot-start" and (slots, drains) == (0, 0):
        attempt, old_boundary = 0, "slot-start"
    elif (
        boundary == "slot-start" and 1 <= slots < 16
        and drains == 2 * slots
    ):
        attempt, old_boundary = slots, "slot-start"
    elif (
        boundary == "slot-post-subslots" and 0 <= slots < 16
        and drains == 2 * slots + 1
    ):
        attempt, old_boundary = slots, "slot-post-subslots"
    elif boundary == "final-cutoff" and (slots, drains) == (16, 32):
        attempt, old_boundary = 16, "window-end"
    else:
        return False
    status = values.get("status")
    flags = (
        parsed["reconfiguration"], parsed["wrong_family"],
        parsed["recovered"], parsed["current_connected"],
        parsed["malformed"], parsed["drain"],
    )
    cause = (
        values.get("cause_shape"), values.get("basic_end"),
        values.get("verbose_type"), values.get("verbose_end"),
        values.get("bearer_age_5s_bucket"),
    )
    final_age = values.get("final_age_3s_bucket")
    nonconnected = {
        "unknown", "disconnected", "suspended", "authenticating",
        "reserved", "mixed",
    }
    if (
        values.get("result") != "infrastructure-invalid"
        or parsed["continuity_status"] != 1
        or parsed["nas_next_transaction"] != 31
        or parsed["ims_wds_next_transaction"] != 9
        or parsed["imsa_next_transaction"] != 3
        or status not in {"none", "connected", *nonconnected}
        or not _continuity_cause_reachable(status, *cause)
    ):
        return False
    if status in nonconnected:
        if old_boundary == "entry":
            expected_final_age = "absent"
            bearer_ok = _bucket_at_least(cause[4], 13)
        elif old_boundary == "slot-start" and 1 <= attempt < 16:
            expected_final_age = str(attempt)
            bearer_ok = _bucket_at_least(cause[4], (68 + 3 * attempt) // 5)
        elif old_boundary == "slot-post-subslots":
            expected_final_age = str(attempt)
            bearer_ok = _bucket_at_least(cause[4], (70 + 3 * attempt) // 5)
        elif old_boundary == "window-end":
            expected_final_age = "16plus"
            bearer_ok = _bucket_at_least(cause[4], 23)
        else:
            return False
        if not bearer_ok or final_age != expected_final_age:
            return False
        if flags[3] == 1 and flags[2] != 1:
            return False
    else:
        if final_age != "absent":
            return False
        if status == "none":
            return False
        if status == "connected" and (flags[3] != 1 or flags[2] != 0):
            return False
    fallback = (
        status == "connected"
        and flags[:5] == (0, 0, 0, 1, 0)
        and cause == ("none", "absent", "absent", "absent", "absent")
    )
    if fallback:
        return flags[5] == 0 or not (
            old_boundary == "slot-start" and attempt == 0
        )
    if flags[5] != 1 or (
        old_boundary == "slot-start" and attempt == 0
    ):
        return False
    return (
        status in nonconnected
        or (
            status == "connected"
            and bool(flags[0] or flags[1] or flags[4])
        )
    )


def v23_readiness_invalid_detail_reachable(values):
    slot = _closed_signed(values.get("slot", ""), -1, 2)
    maxima = {
        "readiness_status": 1,
        "slots_completed": 2,
        "registration_requests": 2,
        "voice_requests": 2,
        "response_successes": 2,
        "registration_ready": 1,
        "voice_ready_wwan": 1,
        "imsa_next_transaction": 5,
    }
    parsed = {
        name: _closed_uint(values.get(name, ""), maximum)
        for name, maximum in maxima.items()
    }
    if slot is None or any(value is None for value in parsed.values()):
        return False
    completed = parsed["slots_completed"]
    registration_requests = parsed["registration_requests"]
    voice_requests = parsed["voice_requests"]
    responses = parsed["response_successes"]
    registration_ready = parsed["registration_ready"]
    voice_ready = parsed["voice_ready_wwan"]
    transaction = parsed["imsa_next_transaction"]
    progress = (
        completed, registration_requests, voice_requests, responses,
        registration_ready, voice_ready, transaction,
    )
    if (
        parsed["readiness_status"] != 1
        or registration_requests > 1
        or voice_requests > 1
        or responses > registration_requests + voice_requests
        or transaction < 3
    ):
        return False
    boundary = values.get("boundary")
    reason = values.get("reason")
    failed_check = values.get("failed_check")
    entry = (0, 0, 0, 0, 0, 0, 3)
    if failed_check == "entry-transaction":
        return (
            slot == -1 and boundary == "entry"
            and reason == "internal-contract" and progress == entry
        )
    if failed_check == "origin-clock":
        return (
            slot == -1 and boundary == "entry"
            and reason == "clock" and progress == entry
        )
    if failed_check == "internal-contract":
        return False
    if slot in {0, 1}:
        expected_boundary = (
            "registration-request" if slot == 0 else "voice-request"
        )
        slot_end_boundary = (
            "registration-slot-end" if slot == 0 else "voice-slot-end"
        )
        base = entry if slot == 0 else (
            1, 1, 0, 1, registration_ready, 0, 4,
        )
        if failed_check == "slot-start-deadline":
            return (
                boundary == expected_boundary
                and reason in {"clock", "deadline"} and progress == base
            )
        if failed_check == "request-send":
            return (
                boundary == expected_boundary
                and reason == "transport" and progress == base
            )
        after_send = list(base)
        after_send[1 if slot == 0 else 2] += 1
        after_send[6] += 1
        after_send = tuple(after_send)
        request_reasons = {
            "deadline", "transport", "peer-mismatch", "packet-oversize",
            "wire-invalid", "unexpected-response",
            "unexpected-packet-type", "unexpected-indication",
            "indication-cap",
        }
        if failed_check == "request-window-rx":
            return (
                boundary == expected_boundary
                and reason in request_reasons and progress == after_send
            )
        if failed_check == "request-response":
            return (
                boundary == expected_boundary
                and reason in {"response-status", "response-shape"}
                and progress == after_send
            )
        after_response = list(after_send)
        after_response[3] += 1
        if slot == 0:
            if voice_ready != 0:
                return False
            after_response[4] = registration_ready
        else:
            after_response[5] = voice_ready
        after_response = tuple(after_response)
        if failed_check == "slot-end-deadline":
            return (
                boundary == slot_end_boundary
                and reason == "deadline" and progress == after_response
            )
        if failed_check == "slot-end-rx":
            return (
                boundary == slot_end_boundary
                and reason in request_reasons - {"deadline"}
                and progress == after_response
            )
        return False
    if failed_check == "terminal-transaction":
        expected = (2, 1, 1, 2, registration_ready, voice_ready, 5)
        return (
            slot == 2 and boundary == "terminal"
            and reason == "transaction" and progress != expected
        )
    return False


def _pre_wds_projection_reachable(values, failed_check):
    status = values.get("status")
    bit_names = (
        "reconfiguration", "wrong_family", "recovered",
        "current_connected", "malformed", "drain",
    )
    bits = tuple(_closed_uint(values.get(name, ""), 1) for name in bit_names)
    if any(value is None for value in bits):
        return False
    cause = (
        values.get("cause_shape"), values.get("basic_end"),
        values.get("verbose_type"), values.get("verbose_end"),
        values.get("bearer_age_5s_bucket"),
    )
    nonconnected = {
        "unknown", "disconnected", "suspended", "authenticating",
        "reserved", "mixed",
    }
    if (
        status not in {"connected", *nonconnected}
        or not _continuity_cause_reachable(status, *cause)
    ):
        return False
    if status == "connected":
        if bits[3] != 1 or bits[2] != 0:
            return False
    elif bits[3] == 1 and bits[2] != 1:
        return False
    if failed_check.startswith("entry-"):
        age_ok = status not in nonconnected or cause[4] != "absent"
    else:
        age_ok = (
            status not in nonconnected or _bucket_at_least(cause[4], 12)
        )
    if not age_ok:
        return False
    semantic = (
        status in nonconnected
        or (status == "connected" and bool(bits[0] or bits[1] or bits[4]))
    )
    drain_failure = bits[5] == 1 and not semantic
    return semantic if failed_check.endswith("continuity") else drain_failure


def v23_pre_invalid_detail_reachable(values, shape):
    slot = _closed_signed(values.get("slot", ""), -1, 60)
    maxima = {
        "pre_window_status": 2,
        "slots_completed": 60,
        "imsa_drain_checkpoints": 61,
        "ims_wds_drains": 2,
        "imsa_registration_requests": 60,
        "imsa_response_successes": 60,
        "imsa_registration_present": 60,
        "imsa_registration_nonzero": 1,
        "imsa_next_transaction": 63,
        "ims_wds_next_transaction": 8,
    }
    parsed = {
        name: _closed_uint(values.get(name, ""), maximum)
        for name, maximum in maxima.items()
    }
    if slot is None or any(value is None for value in parsed.values()):
        return False
    failed_check = values.get("failed_check")
    reason = values.get("reason")
    reason_by_check = {
        "internal-contract": "internal-contract",
        "entry-imsa-drain": "imsa-drain",
        "entry-wds-drain": "wds-drain",
        "entry-wds-continuity": "wds-continuity",
        "origin-clock": "clock",
        "slot-start-clock": "clock",
        "slot-start-deadline": "deadline",
        "registration-send": "registration-transport",
        "registration-response": "registration-response",
        "registration-missing": "registration-missing",
        "registration-nonzero": "registration-nonzero",
        "request-window-rx": "imsa-drain",
        "request-window-deadline": "deadline",
        "slot-end-rx": "imsa-drain",
        "slot-end-deadline": "deadline",
        "unexpected-response": "unexpected-response",
        "transaction": "transaction",
        "cutoff-clock": "clock",
        "cutoff-wds-drain": "wds-drain",
        "cutoff-wds-continuity": "wds-continuity",
        "post-delay-clock": "clock",
        "post-delay-deadline": "deadline",
    }
    if (
        values.get("strategy") != "quiet-imsa-rx-60x1s"
        or reason_by_check.get(failed_check) != reason
        or parsed["ims_wds_next_transaction"] != 8
        or parsed["pre_window_status"]
            != (2 if reason == "wds-continuity" else 1)
    ):
        return False
    wds_checks = {
        "entry-wds-drain", "entry-wds-continuity",
        "cutoff-wds-drain", "cutoff-wds-continuity",
    }
    if (shape == "wds") != (failed_check in wds_checks):
        return False
    if (shape == "entry-imsa") != (failed_check == "entry-imsa-drain"):
        return False
    if shape == "entry-imsa":
        failure_classes = {
            "receive-stopped", "receive-transport", "peer-mismatch",
            "packet-oversize", "wire-invalid", "unexpected-indication",
            "indication-cap", "unexpected-bootstrap-bind-response",
            "unexpected-bootstrap-indications-response",
            "unexpected-other-response", "unexpected-packet-type",
        }
        indications = _closed_uint(
            values.get("entry_imsa_indications_consumed", ""), 64
        )
        failure_class = values.get("entry_imsa_drain_failure_class")
        if (
            failure_class not in failure_classes or indications is None
            or (failure_class == "indication-cap") != (indications == 64)
        ):
            return False
    elif shape == "wds" and not _pre_wds_projection_reachable(
        values, failed_check
    ):
        return False
    progress = (
        parsed["slots_completed"], parsed["imsa_drain_checkpoints"],
        parsed["ims_wds_drains"], parsed["imsa_registration_requests"],
        parsed["imsa_response_successes"],
        parsed["imsa_registration_present"],
        parsed["imsa_registration_nonzero"],
        parsed["imsa_next_transaction"],
    )
    zero = (0, 0, 0, 0, 0, 0, 0, 3)
    entry_wds = (0, 1, 0, 0, 0, 0, 0, 3)
    boundary = values.get("boundary")
    if failed_check == "internal-contract":
        return (
            slot == -1 and boundary == "entry"
            and progress[:7] == zero[:7] and 0 <= progress[7] <= 3
        )
    if failed_check == "entry-imsa-drain":
        return slot == -1 and boundary == "entry" and progress == zero
    if failed_check in {"entry-wds-drain", "entry-wds-continuity"}:
        return slot == -1 and boundary == "entry" and progress == entry_wds
    base = (
        parsed["slots_completed"], parsed["slots_completed"] + 1,
        1, 0, 0, 0, 0, 3,
    )
    if failed_check == "origin-clock":
        return slot == -1 and boundary == "entry" and progress == (
            0, 1, 1, 0, 0, 0, 0, 3,
        )
    if slot != parsed["slots_completed"]:
        return False
    if failed_check in {"slot-start-clock", "slot-start-deadline"}:
        return boundary == "slot-start" and progress == base
    if failed_check in {
        "registration-send", "registration-response",
        "registration-missing", "registration-nonzero",
    }:
        return False
    if failed_check in {"request-window-rx", "request-window-deadline"}:
        return boundary == "request-window" and progress == base
    if failed_check in {"slot-end-rx", "slot-end-deadline"}:
        return boundary == "slot-end" and progress == base
    if failed_check == "unexpected-response":
        return boundary in {"request-window", "slot-end"} and progress == base
    full = (60, 61, 1, 0, 0, 0, 0, 3)
    if failed_check == "transaction":
        return (
            (boundary == "slot-start" and progress == base)
            or (
                slot == 60 and boundary == "window-end"
                and progress == full
            )
        )
    if failed_check in {
        "cutoff-clock", "cutoff-wds-drain", "cutoff-wds-continuity",
    }:
        return slot == 60 and boundary == "window-end" and progress == full
    if failed_check in {"post-delay-clock", "post-delay-deadline"}:
        return (
            slot == 60 and boundary == "post-delay"
            and progress == (60, 61, 2, 0, 0, 0, 0, 3)
        )
    return False


def closed_reducer_status(
    value, selected_nas_strategy, selected_liveness_strategy,
    selected_owner_strategy, selected_second_start_strategy,
):
    if CLOSED_REDUCER_STATUS.fullmatch(value) is None:
        return False
    if (
        selected_nas_strategy not in NAS_TAIL_STRATEGIES
        or selected_liveness_strategy not in IMS_LINK_LIVENESS_STRATEGIES
        or selected_owner_strategy not in NAS_OWNER_LIFETIME_STRATEGIES
        or selected_second_start_strategy
            not in IMS_WDS_SECOND_START_STRATEGIES
    ):
        return False
    tokens = value[:-1].decode("ascii").split(" ")
    code = tokens[5].removeprefix("code=")
    if code not in REDUCER_CODES:
        return False
    fields = []
    seen = set()
    field_values = {}
    for token in tokens[6:]:
        key, separator, field_value = token.partition("=")
        if not separator or key in seen:
            return False
        seen.add(key)
        fields.append(key)
        field_values[key] = field_value
    if {"pre_strategy", "legacy_nas_attempts"} & seen:
        return False
    if code in CODE_ONLY_REDUCER_CODES:
        return not fields
    if not fields:
        return False
    expected = V19_DETAIL_FIELDS.get(code)
    if expected is not None:
        if code == "nas_auto_register_order":
            return (
                tuple(fields) == expected
                and field_values.get("subordinate_code") in (
                    V27_NAS_AUTO_REGISTER_ORDER_ALLOWED.get(
                        field_values.get("checkpoint"), frozenset()
                    )
                )
            )
        if code == "stage0_payload_completion_invalid":
            return (
                tuple(fields) == expected
                and field_values.get("reason") in (
                    V28_STAGE0_PAYLOAD_COMPLETION_ALLOWED.get(
                        field_values.get("checkpoint"), frozenset()
                    )
                )
            )
        if code == "nas_owner_lifetime_invalid":
            return (
                tuple(fields) == expected
                and (
                    field_values.get("boundary"),
                    field_values.get("reason"),
                    field_values.get("failed_check"),
                )
                in V29_NAS_OWNER_LIFETIME_ALLOWED[selected_owner_strategy]
            )
        if code == "ims_wds_second_start_invalid":
            return (
                tuple(fields) == expected
                and (
                    field_values.get("boundary"),
                    field_values.get("reason"),
                    field_values.get("failed_check"),
                    field_values.get("rejection_class"),
                )
                in V36_IMS_WDS_SECOND_START_ALLOWED[
                    selected_second_start_strategy
                ]
            )
        if code == "ims_wds_second_start_order":
            return (
                tuple(fields) == expected
                and field_values.get("subordinate_code") in (
                    V35_IMS_WDS_SECOND_START_ORDER_ALLOWED.get(
                        field_values.get("checkpoint"), frozenset()
                    )
                )
            )
        if code == "nas_auto_register_continuity_order":
            return (
                tuple(fields) == expected
                and field_values.get("failed_check") in (
                    V34_NAS_AUTO_REGISTER_CONTINUITY_ORDER_ALLOWED.get(
                        (
                            field_values.get("checkpoint"),
                            field_values.get("subordinate_code"),
                        ),
                        frozenset(),
                    )
                )
            )
        return (
            tuple(fields) == expected
            and bool(fields)
            and field_values.get("strategy") == (
                selected_liveness_strategy
                if code == "ims_link_liveness_invalid"
                else selected_nas_strategy
            )
            and (
                code != "nas_auto_register_invalid"
                or (
                    v30_defensive_nas_progress_guard_reachable(field_values)
                    or (
                        v23_action_invalid_detail_reachable(field_values)
                        and v30_action_invalid_wds_cursor_reachable(
                            field_values
                        )
                    )
                )
            )
            and (
                code != "cellular_done_invalid"
                or v26_cellular_done_invalid_detail_reachable(field_values)
            )
            and (
                code != "ims_link_liveness_invalid"
                or v26_ims_link_liveness_invalid_detail_reachable(field_values)
            )
            and (
                code != "nas_auto_register_continuity_invalid"
                or v23_continuity_invalid_detail_reachable(field_values)
            )
            and (
                code != "nas_auto_register_readiness_invalid"
                or v23_readiness_invalid_detail_reachable(field_values)
            )
        )
    if code == "imsa_pre_window_invalid":
        entry_imsa_fields = PRE_INVALID_FIELDS + (
            "entry_imsa_drain_failure_class",
            "entry_imsa_indications_consumed",
        )
        wds_fields = PRE_INVALID_FIELDS + PRE_WDS_INVALID_SUFFIX
        failed_check = field_values.get("failed_check")
        if tokens[6] != "strategy=quiet-imsa-rx-60x1s":
            return False
        if tuple(fields) == entry_imsa_fields:
            shape = "entry-imsa"
        elif tuple(fields) == wds_fields:
            shape = "wds"
        elif tuple(fields) == PRE_INVALID_FIELDS:
            shape = "base"
        else:
            return False
        return v23_pre_invalid_detail_reachable(field_values, shape)
    return False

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
     reducer_status_validation, child_outcome, experiment, nas_tail_strategy,
     ims_link_liveness_strategy, nas_owner_lifetime_strategy,
     ims_wds_second_start_strategy,
     admission_sha, stock_kernel_sha, image_sha, identity_sha, runner_sha,
     reducer_sha) = sys.argv[1:]
    if (not os.path.isabs(evidence_root) or not os.path.isabs(run_root)
            or os.path.dirname(evidence_root) != os.path.join(run_root, "runs")
            or os.path.basename(evidence_root) in {"", ".", ".."}
            or STAMP.fullmatch(stamp) is None
            or any(re.fullmatch(r"[0-9]+:[0-9]+", value) is None
                   for value in (run_root_id, runs_root_id, evidence_root_id))
            or re.fullmatch(r"0|[1-9][0-9]{0,2}", primary_status) is None
            or re.fullmatch(r"0|[1-9][0-9]{0,2}", final_status) is None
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
            or nas_tail_strategy not in NAS_TAIL_STRATEGIES
            or ims_link_liveness_strategy not in IMS_LINK_LIVENESS_STRATEGIES
            or nas_owner_lifetime_strategy not in NAS_OWNER_LIFETIME_STRATEGIES
            or ims_wds_second_start_strategy
                not in IMS_WDS_SECOND_START_STRATEGIES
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
                    and closed_reducer_status(
                        observed_reducer_status, nas_tail_strategy,
                        ims_link_liveness_strategy,
                        nas_owner_lifetime_strategy,
                        ims_wds_second_start_strategy,
                    )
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
                    "schema=nclear-rung17b-ims-diagnostic-failure-v16",
                    f"timestamp_utc={stamp}",
                    f"primary_exit_status={primary_status}",
                    f"final_exit_status={final_status}",
                    f"acm_exit_status={acm_exit_status}",
                    f"reducer_exit_status={reducer_exit_status}",
                    f"reducer_status_validation={reducer_status_validation}",
                    f"child_outcome={child_outcome}",
                    f"experiment={experiment}",
                    f"nas_tail_strategy={nas_tail_strategy}",
                    f"ims_link_liveness_strategy={ims_link_liveness_strategy}",
                    "ims_link_liveness_packets_reserved="
                    + str(IMS_LINK_LIVENESS_STRATEGIES[
                        ims_link_liveness_strategy
                    ][0]),
                    "ims_link_liveness_packets_sent="
                    + str(IMS_LINK_LIVENESS_STRATEGIES[
                        ims_link_liveness_strategy
                    ][1]),
                    "ims_link_liveness_send_successes="
                    + str(IMS_LINK_LIVENESS_STRATEGIES[
                        ims_link_liveness_strategy
                    ][2]),
                    f"nas_owner_lifetime_strategy={nas_owner_lifetime_strategy}",
                    "expected_nas_owner_lifetime_close_at_cutoff_strategy="
                    + str(NAS_OWNER_LIFETIME_STRATEGIES[
                        nas_owner_lifetime_strategy
                    ][0]),
                    "expected_nas_owner_lifetime_retain_through_continuity_strategy="
                    + str(NAS_OWNER_LIFETIME_STRATEGIES[
                        nas_owner_lifetime_strategy
                    ][1]),
                    "expected_nas_owner_lifetime_cutoff_terminal="
                    + str(NAS_OWNER_LIFETIME_STRATEGIES[
                        nas_owner_lifetime_strategy
                    ][2]),
                    "expected_nas_owner_lifetime_deadline_met="
                    + str(NAS_OWNER_LIFETIME_STRATEGIES[
                        nas_owner_lifetime_strategy
                    ][3]),
                    "expected_nas_owner_lifetime_entry_wds_drains="
                    + str(NAS_OWNER_LIFETIME_STRATEGIES[
                        nas_owner_lifetime_strategy
                    ][4]),
                    "expected_nas_owner_lifetime_owner_closed_at_cutoff="
                    + str(NAS_OWNER_LIFETIME_STRATEGIES[
                        nas_owner_lifetime_strategy
                    ][5]),
                    "expected_nas_owner_lifetime_owner_retained_at_cutoff="
                    + str(NAS_OWNER_LIFETIME_STRATEGIES[
                        nas_owner_lifetime_strategy
                    ][6]),
                    "expected_nas_owner_lifetime_owner_released_after_continuity="
                    + str(NAS_OWNER_LIFETIME_STRATEGIES[
                        nas_owner_lifetime_strategy
                    ][7]),
                    "expected_nas_owner_lifetime_total_close_calls="
                    + str(NAS_OWNER_LIFETIME_STRATEGIES[
                        nas_owner_lifetime_strategy
                    ][8]),
                    "ims_wds_second_start_strategy="
                    + ims_wds_second_start_strategy,
                    "expected_ims_wds_second_start_reserve_strategy="
                    + str(IMS_WDS_SECOND_START_STRATEGIES[
                        ims_wds_second_start_strategy
                    ][0]),
                    "expected_ims_wds_second_start_send_strategy="
                    + str(IMS_WDS_SECOND_START_STRATEGIES[
                        ims_wds_second_start_strategy
                    ][1]),
                    "expected_ims_wds_second_start_terminal="
                    + str(IMS_WDS_SECOND_START_STRATEGIES[
                        ims_wds_second_start_strategy
                    ][2]),
                    "expected_ims_wds_second_start_deadline_met="
                    + str(IMS_WDS_SECOND_START_STRATEGIES[
                        ims_wds_second_start_strategy
                    ][3]),
                    "expected_ims_wds_second_start_wds_drains="
                    + str(IMS_WDS_SECOND_START_STRATEGIES[
                        ims_wds_second_start_strategy
                    ][4]),
                    "expected_ims_wds_second_start_transactions_reserved="
                    + str(IMS_WDS_SECOND_START_STRATEGIES[
                        ims_wds_second_start_strategy
                    ][5]),
                    "expected_ims_wds_second_start_requests_sent="
                    + str(IMS_WDS_SECOND_START_STRATEGIES[
                        ims_wds_second_start_strategy
                    ][6]),
                    "expected_ims_wds_second_start_response_successes="
                    + str(IMS_WDS_SECOND_START_STRATEGIES[
                        ims_wds_second_start_strategy
                    ][7]),
                    "expected_ims_wds_second_start_accepted="
                    + str(IMS_WDS_SECOND_START_STRATEGIES[
                        ims_wds_second_start_strategy
                    ][8]),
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
        "$EXPECTED_EXPERIMENT" "$EXPECTED_NAS_TAIL_STRATEGY" \
        "$EXPECTED_IMS_LINK_LIVENESS_STRATEGY" \
        "$EXPECTED_NAS_OWNER_LIFETIME_STRATEGY" \
        "$EXPECTED_IMS_WDS_SECOND_START_STRATEGY" \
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
    (expected_sha, experiment, nas_tail_strategy, ims_link_liveness_strategy,
     nas_owner_lifetime_strategy, ims_wds_second_start_strategy,
     admission_path, *role_args) = sys.argv[1:]
    if len(role_args) % 2 or len(expected_sha) != 64:
        fail()
    paths = dict(zip(role_args[0::2], role_args[1::2]))
    if set(paths) != EXPECTED_ROLES:
        fail()
    raw, admission_identity = snapshot(admission_path, retain=True)
    if (len(raw) > MAX_JSON_BYTES
            or admission_identity["sha256"] != expected_sha
            or not raw.endswith(b"\n")):
        fail()
    document = json.loads(raw, object_pairs_hook=strict_object)
    canonical = (
        json.dumps(
            document, sort_keys=True, separators=(",", ":"), ensure_ascii=True
        ) + "\n"
    ).encode("ascii")
    if canonical != raw or set(document) != {
            "experiment", "files", "host_reduction",
            "ims_link_liveness_strategy", "ims_wds_second_start_strategy",
            "nas_owner_lifetime_strategy",
            "nas_tail_strategy", "safety", "schema"}:
        fail()
    if (
        document["schema"] != "nclear-rung17b-ims-diagnostic-admission-v37"
        or experiment
        != "post-dfs-wms-transport-registration-query-quiet-pre-no-dial-read-only"
        or document["experiment"] != experiment
        or nas_tail_strategy != "reserve-nas-tail-24"
        or document["nas_tail_strategy"] != "reserve-nas-tail-24"
        or document["ims_link_liveness_strategy"]
            != ims_link_liveness_strategy
        or document["ims_link_liveness_strategy"]
            != "reserve-late-ims-rs-once"
        or document["nas_owner_lifetime_strategy"]
            != nas_owner_lifetime_strategy
        or document["nas_owner_lifetime_strategy"]
            != "close-nas-owner-at-cutoff"
        or document["ims_wds_second_start_strategy"]
            != ims_wds_second_start_strategy
        or ims_wds_second_start_strategy
            != "reserve-second-same-owner-ims-wds-start"
    ):
        fail()
    arm = {
        "reserve-second-same-owner-ims-wds-start": {
            "ims_wds_second_start_reserve_strategy": 1,
            "ims_wds_second_start_send_strategy": 0,
            "ims_wds_second_start_terminal": 1,
            "ims_wds_second_start_deadline_met": 1,
            "ims_wds_second_start_wds_drains": 2,
            "ims_wds_second_start_transactions_reserved": 1,
            "ims_wds_second_start_requests_sent": 0,
            "ims_wds_second_start_response_successes": 0,
            "ims_wds_second_start_accepted": 0,
        },
    }.get(ims_wds_second_start_strategy)
    if arm is None:
        fail()
    fixed_owner = {
            "nas_owner_lifetime_close_at_cutoff_strategy": 1,
            "nas_owner_lifetime_retain_through_continuity_strategy": 0,
            "nas_owner_lifetime_cutoff_terminal": 1,
            "nas_owner_lifetime_deadline_met": 1,
            "nas_owner_lifetime_entry_wds_drains": 1,
            "nas_owner_lifetime_owner_closed_at_cutoff": 1,
            "nas_owner_lifetime_owner_retained_at_cutoff": 0,
            "nas_owner_lifetime_owner_released_after_continuity": 0,
            "nas_owner_lifetime_total_close_calls": 1,
    }
    expected_host_reduction = {
            "acm_capture_completion_default_deadline_seconds": 600,
            "acm_capture_completion_deadline_range_seconds": "240-600",
            "acm_capture_completion_descriptor_contract":
                "full-stage0-descriptor-single-tty-v1",
            "acm_capture_completion_eof_policy":
                "reader-0-or1-reenumerate-124-child-done-v1",
            "acm_capture_completion_projection":
                "returned-transport-after-acm-closed-v9",
            "acm_capture_completion_modem_qmi_wire_delta": 0,
            "acm_capture_completion_raw_retention": "none",
            "acm_capture_completion_requires_acm_observed": 1,
            "acm_capture_completion_transport_contract":
                "pinned-fastboot-or-full-exact-stock-after-acm-v1",
            "acm_capture_completion_treatment_schedule_delta": 0,
            "bootstrap_nas_primary_projection":
                "first-required-substep-qmi-error-class-detail-closed-v8",
            "cellular_done_invalid_projection":
                "producer-marker-joined-closed-first-gate-pre-entry-blocker-ims-link-liveness-nas-owner-lifetime-ims-wds-second-start-no-raw-v5",
            "ims_link_liveness_projection":
                "producer-c0-plus110-slot4-single-rs-no-raw-closed-v1",
            "nas_auto_register_order_projection":
                "closed-checkpoint-subordinate-error-code-no-raw-v1",
            "stage0_payload_completion_projection":
                "pid1-exit-snapshot-control-done-consecutive-ticks-through10-eof-no-raw-v1",
            "nas_owner_lifetime_projection":
                "producer-a0-plus63000-clean-wds-close-vs-retain-through-continuity-no-raw-closed-v1",
            "ims_wds_second_start_projection":
                "same-owner-tx8-reserve-vs-accepted-start-a0-plus46000-two-drains-no-raw-closed-v1",
            "ims_wds_second_start_order_projection":
                "closed-checkpoint-subordinate-error-code-no-raw-v1",
            "post_qmi_wlan0_optional_stat_projection":
                "fixed-label-path-optional-missing-marker-or-stat-success-values-validated-dropped-no-raw-v1",
            "nas_auto_register_continuity_order_projection":
                "closed-checkpoint-subordinate-error-code-no-raw-v1",
            "nas_auto_register_voice_gate_state_projection":
                "closed-checkpoint-subordinate-error-code-source-ordered-first-failed-check-no-raw-v1",
            "post_qmi_cellular_failed_wait_tail_projection":
                "fixed-status1-buffered-wait-command-failed-line79-payload-done-failures1-stage0-exit-status1-values-validated-dropped-no-raw-v1",
            "ims_wds_second_start_rejection_class_projection":
                "result1-error26-no-effect-result1-other-nonzero-error-noncanonical-rejected-pair-values-validated-dropped-no-raw-v1",
            "wms_transport_registration_projection":
                "exact-service5-message004a-empty-request-success-after-post-dfs-link-before-imsa-pre-registration-value-dropped-no-raw-v1",
            "producer_explicit_qmi_request_delta": 1,
            "producer_explicit_qmi_response_delta": 1,
            "producer_application_packet_delta": 0,
            "producer_owner_close_boundary_delta": 0,
            "producer_total_wire_delta":
                "one-wms-transport-registration-query-request-response-v1",
            "raw_retention": "forbidden",
        }
    host_reduction = document["host_reduction"]
    if (
        not isinstance(host_reduction, dict)
        or set(host_reduction) != set(expected_host_reduction)
        or any(
            type(host_reduction[key]) is not type(value)
            or host_reduction[key] != value
            for key, value in expected_host_reduction.items()
        )
    ):
        fail()
    critical = {
        "call_action": "compile-time-disabled",
        "cellular_ui_publication": "disabled-diagnostic",
        "dial_literal": "invalid-diagnostic-sentinel",
        "target": "diagnostic-none",
        "target_credit": "none",
        "wms_transport_query_strategy":
            "send-empty-once-post-dfs-pre-imsa",
        "wms_transport_query_service": 5,
        "wms_transport_query_message": "0x004a",
        "wms_transport_query_request_body_bytes": 0,
        "wms_transport_query_requests_sent": 1,
        "wms_transport_query_owner_retained_through_observation": 1,
        "nas_action_terminal_failure_projection":
            "closed-first-gate-pre-entry-blocker-ims-link-liveness-nas-owner-lifetime-ims-wds-second-start-no-raw-v5",
        "nas_action_terminal_failure_causal_behavior_delta": 0,
        "nas_action_terminal_failure_report_line_delta": 1,
        "nas_action_terminal_failure_success_report_line_delta": 0,
        "nas_action_terminal_failure_qmi_wire_delta": 0,
        "nas_action_terminal_failure_marker_family":
            "nas-auto-register-cellular-done-invalid-v1",
        "nas_action_terminal_failure_field_order":
            "cellular-done-invalid-21-field-order-v5",
        "nas_action_terminal_failure_field_count": 21,
        "nas_action_terminal_failure_emission_cardinality":
            "exactly-one-on-projected-failure-otherwise-zero",
        "pre_window_entry_blocker_projection":
            "first-blocking-prefix-closed-enum-v1",
        "pre_window_entry_blocker_field": "pre_window_entry_blocker",
        "pre_window_entry_blocker_field_position": "after-failed-gate-v1",
        "pre_window_entry_blocker_values":
            "not-reached|ims-wds-prefix|dfs-policy-prefix|post-dfs-settings|none",
        "pre_window_entry_blocker_priority":
            "ims-wds-prefix-then-dfs-policy-prefix-then-post-dfs-settings-v1",
        "pre_window_entry_blocker_report_field_delta": 1,
        "pre_window_entry_blocker_qmi_wire_delta": 0,
        "pre_window_entry_blocker_schedule_delta": 0,
        "pre_window_entry_blocker_owner_lifetime_delta": 0,
        "pre_window_entry_blocker_raw_retention": "none",
        "producer_behavior_delta_from_v18": 1,
        "qmi_tx_schedule_delta_from_v18": 1,
        "imsa_pre_window_strategy": "quiet-imsa-rx-60x1s",
        "imsa_pre_window_slots": 60,
        "imsa_pre_window_slot_ms": 1000,
        "imsa_pre_window_registration_requests": 0,
        "imsa_pre_window_response_successes": 0,
        "imsa_pre_window_registration_present": 0,
        "imsa_pre_window_transaction_delta": 0,
        "imsa_pre_window_final_transaction": 3,
        "post_pre_delay_ms": 8000,
        "post_pre_delay_deadline_offset_ms": 68000,
        "nas_tail_common_role":
            "fixed-reserve-no-send-supporting-schedule-v1",
        "nas_tail_projection":
            "fixed-reserve-transaction-6-through-30-no-send-v1",
        "nas_tail_fixed_transaction_6_reserved": 1,
        "nas_tail_fixed_transactions_7_30_reserved": 24,
        "nas_tail_reserved_transaction_count": 25,
        "nas_tail_fixed_request_wire_delta": 0,
        "nas_tail_fixed_response_wire_delta": 0,
        "nas_tail_cursor_delta": 0,
        "nas_tail_schedule_delta": 0,
        "nas_tail_receive_pump_delta": 0,
        "nas_tail_final_qmi_wire_delta": 0,
        "nas_tail_raw_retention": "none",
        "nas_action_requests_sent": 0,
        "nas_action_response_successes": 0,
        "nas_action_transactions_reserved": 1,
        "nas_action_schedule": "absolute-monotonic-7x9s-v1",
        "nas_action_slots": 7,
        "nas_action_slot_ms": 9000,
        "nas_action_request_window_ms": 900,
        "nas_action_rx_cutoff_ms": 1000,
        "nas_action_tail_cutoff_ms": 63000,
        "nas_action_total_continuity_horizon_ms": 111000,
        "nas_action_common_prefix_requests": 5,
        "nas_action_axis_transaction": 6,
        "nas_tail_initial_transaction": 7,
        "nas_tail_final_transaction": 30,
        "nas_action_final_transaction": 31,
        "nas_tail_reserved_tuple_count": 24,
        "nas_tail_reserved_groups": 6,
        "nas_tail_reserved_tuple_order": "0x0024-0x004d-0x004f-0x0031-v1",
        "nas_tail_reserve_response_policy": "type2-invalid-v1",
        "nas_tail_reserve_legacy_registration_one": 0,
        "nas_action_entry_ims_wds_drain_count": 1,
        "nas_action_entry_imsa_drain_count": 1,
        "nas_action_ims_wds_imsa_receive_contract":
            "clean-entry-unread-through-tail-cutoff-v1",
        "nas_owner_lifetime_second_start_role":
            "fixed-close-at-cutoff-after-second-start-treatment-v1",
        "nas_owner_lifetime_action_offset_ms": 63000,
        "nas_owner_lifetime_action_deadline_ms": 100,
        "nas_owner_lifetime_entry_wds_drains": 1,
        "nas_owner_lifetime_entry_wds_required_clean": 1,
        "nas_owner_lifetime_explicit_nas_request_delta": 0,
        "nas_owner_lifetime_explicit_nas_response_delta": 0,
        "nas_owner_lifetime_nas_receive_pump_delta": 0,
        "nas_owner_lifetime_nas_transaction_delta": 0,
        "nas_owner_lifetime_ims_link_liveness_packet_delta": 0,
        "nas_owner_lifetime_final_observer_role":
            "fixed-common-primary-endpoint-observer-v1",
        "nas_owner_lifetime_readiness_role":
            "post-primary-conditional-after-common-owner-release-v1",
        "nas_owner_lifetime_total_close_call_delta": 0,
        "nas_owner_lifetime_close_boundary_delta": 0,
        "nas_owner_lifetime_status_contract":
            "complete0-infrastructure-invalid1-pretreatment-semantic-loss2-not-attempted3-v1",
        "nas_owner_lifetime_status_field_position":
            "after-ims-link-liveness-status-v1",
        "nas_owner_lifetime_second_start_queue_role":
            "fixed-unread-unpumped-private-until-common-cutoff-v1",
        "nas_owner_lifetime_raw_retention": "none",
        "ims_link_liveness_causal_target":
            "fixed-reserve-no-send-supporting-second-start-schedule-v1",
        "ims_link_liveness_treatment":
            "packet-reservation-no-send-common-v1",
        "ims_link_liveness_packet_contract":
            "icmpv6-type133-code0-reserved0-no-options-kernel-checksum-v1",
        "ims_link_liveness_transport_contract":
            "raw-icmpv6-rmnet-data1-link-local-scoped-ff02-hoplimit255-v1",
        "ims_link_liveness_prior_rs_contract":
            "ordinary-kernel-link-up-rs-common-not-first-traffic-v1",
        "ims_link_liveness_source_contract":
            "one-usable-nontentative-link-local-transient-no-retention-v1",
        "ims_link_liveness_socket_contract":
            "common-raw-icmpv6-preparation-no-send-v1",
        "ims_link_liveness_checksum_contract":
            "built-kernel-icmpv6-pseudoheader-offset2-v1",
        "ims_link_liveness_kernel_raw_icmpv6_source_sha256":
            "f792d79c359210913f36838a84bb36b8067830096d37a8e2bbb29c454e7699ce",
        "ims_link_liveness_kernel_addrconf_source_sha256":
            "07873f2cab9081e0ffe8368367354432d9162e378cbcb5be2037a252f868bb16",
        "ims_link_liveness_kernel_ipv6_header_source_sha256":
            "669cb9519f49760b7f90b27dd18b2e0de00996badeb4f25c0336b83ee96c1737",
        "ims_link_liveness_route_contract":
            "scoped-ff02-no-route-mutation-v1",
        "ims_link_liveness_response_contract":
            "no-application-receive-no-ra-credit-v1",
        "ims_link_liveness_first_connected_age_ms": 110000,
        "ims_link_liveness_action_origin_offset_min_ms": 37000,
        "ims_link_liveness_action_origin_offset_max_ms": 44900,
        "ims_link_liveness_action_deadline_ms": 100,
        "ims_link_liveness_nas_slot": 4,
        "ims_link_liveness_terminal": 1,
        "ims_link_liveness_deadline_met": 1,
        "ims_link_liveness_entry_wds_drains": 1,
        "ims_link_liveness_packet_submission_delta": 0,
        "ims_link_liveness_qmi_wire_delta": 0,
        "ims_link_liveness_nas_wire_delta": 0,
        "ims_link_liveness_schedule_delta": 0,
        "ims_link_liveness_nas_receive_pump_delta": 0,
        "ims_link_liveness_second_start_role":
            "fixed-common-before-second-start-treatment-v1",
        "ims_link_liveness_final_observer_role":
            "fixed-common-primary-endpoint-observer-after-second-start-v1",
        "ims_link_liveness_entry_wds_drain_delta": 0,
        "ims_link_liveness_application_receive_delta": 0,
        "ims_link_liveness_raw_retention": "none",
        "ims_wds_second_start_causal_target":
            "strict-persistent-ims-wds-disconnect-after-action-terminal-through-fixed-final-continuity-v1",
        "ims_wds_second_start_treatment":
            "accepted-second-same-owner-ims-wds-start-once-v1",
        "ims_wds_second_start_action_offset_ms": 46000,
        "ims_wds_second_start_send_deadline_ms": 100,
        "ims_wds_second_start_response_window_ms": 900,
        "ims_wds_second_start_action_deadline_ms": 1000,
        "ims_wds_second_start_nas_slot": 5,
        "ims_wds_second_start_entry_wds_drains": 1,
        "ims_wds_second_start_exit_wds_drains": 1,
        "ims_wds_second_start_drains_required_clean": 1,
        "ims_wds_second_start_mux_id": 2,
        "ims_wds_second_start_subscription_id": 2,
        "ims_wds_second_start_ip_family": 6,
        "ims_wds_second_start_message_id": "0x0020",
        "ims_wds_second_start_transaction": 8,
        "ims_wds_second_start_next_transaction": 9,
        "ims_wds_second_start_request_tlv_order":
            "0x19-family6-0x31-profile3gpp1-0x32-profile3gpp2-ff-0x35-call-type1-v1",
        "ims_wds_second_start_accepted_response_contract":
            "qmi-result0-exact-sole-nonzero-handle-value-discarded-v1",
        "ims_wds_second_start_no_effect_contract": "invalid-not-accepted-v1",
        "ims_wds_second_start_transition_contract":
            "clean-pre-window-post-wds-no-continuity-transition-v1",
        "ims_wds_second_start_owner_delta": 0,
        "ims_wds_second_start_new_client_delta": 0,
        "ims_wds_second_start_stop_request_delta": 0,
        "ims_wds_second_start_link_configuration_delta": 0,
        "ims_wds_second_start_nas_request_delta": 0,
        "ims_wds_second_start_imsa_request_delta": 0,
        "ims_wds_second_start_router_solicitation_delta": 0,
        "ims_wds_second_start_explicit_request_delta": 1,
        "ims_wds_second_start_explicit_response_delta": 1,
        "ims_wds_second_start_reservation_delta": -1,
        "ims_wds_second_start_transaction_delta": 0,
        "ims_wds_second_start_status_contract":
            "complete0-infrastructure-invalid1-semantic-continuity-loss-invalid2-not-attempted3-v1",
        "ims_wds_second_start_status_field_position":
            "after-nas-owner-lifetime-status-v1",
        "ims_wds_second_start_raw_retention": "none",
        "ims_wds_second_start_rejection_class_projection":
            "result1-error26-no-effect-result1-other-nonzero-error-noncanonical-rejected-pair-values-validated-dropped-no-raw-v1",
        "ims_wds_second_start_rejection_class_field_position":
            "after-failed-check-universal-v1",
        "ims_wds_second_start_rejection_class_raw_retention": "none",
        "continuity_primary_endpoint":
            "persistent-strict-disconnected-after-second-start-terminal-through-final-v1",
        "continuity_primary_endpoint_boundary_match_required": 0,
        "continuity_event_time": "host-consumption-secondary",
        "nas_continuity_status_contract":
            "survived0-target-disconnected2-non-target3-v1",
        "ims_final_observation_survival_imsa_status": 4,
        "ims_final_observation_survival_final_window_status": 0,
        "ims_final_observation_target_disconnected_imsa_status": 5,
        "ims_final_observation_target_disconnected_final_window_status": 2,
        "ims_final_observation_non_target_imsa_status": 6,
        "ims_final_observation_non_target_final_window_status": 2,
        "ims_final_observation_strategy": "quiet-wds-rx-16x3s",
        "ims_final_observation_slots": 16,
        "ims_final_observation_wds_drain_count": 33,
        "post_outcome_readiness_only_after_continuity_terminal": 1,
        "post_outcome_readiness_slots": 2,
        "post_outcome_readiness_slot_ms": 1000,
        "post_outcome_readiness_receive_iteration_cap": 64,
        "post_outcome_readiness_initial_imsa_transaction": 3,
        "post_outcome_readiness_final_imsa_transaction": 5,
        "pdc_qms_contract": "bootstrap-vs-call-admission-v1",
        "pdc_target_selector_contract":
            "compile-time-minus1-call-admission-blocked-v1",
        "runner_child_status_contract": "closed-reducer-primary-v3",
        "runner_launch_receipt_schema":
            "nclear-rung17b-ims-diagnostic-launch-v16",
        "runner_failure_receipt_schema":
            "nclear-rung17b-ims-diagnostic-failure-v16",
        "runner_result_receipt_schema":
            "nclear-rung17b-ims-diagnostic-result-v19",
        "runner_success_summary_field_count": 133,
        "nas_owner_lifetime_receipt_projection":
            "launch-failure-selected-strategy-expected-nine-success-observed-status-nine-v1",
        "ims_wds_second_start_receipt_projection":
            "launch-failure-selected-strategy-expected-nine-success-observed-status-nine-v1",
        "payload_done_public_physical_lines": 81,
        "payload_done_private_v18_physical_lines": 80,
        "payload_done_normalization": "public-v19-to-private-v18-v1",
        "nas_action_strategy": "reserve-nas-tail-24",
        "nas_tail_transactions_reserved": 25,
        "nas_tail_requests": 0,
        "nas_tail_responses": 0,
        "nas_total_requests_sent": 5,
        "nas_total_responses": 5,
        "ims_link_liveness_packets_reserved": 1,
        "ims_link_liveness_packets_sent": 0,
        "ims_link_liveness_send_successes": 0,
        **fixed_owner,
        **arm,
    }
    safety = document["safety"]
    if (
        not isinstance(safety, dict)
        or any(
            key not in safety
            or type(safety[key]) is not type(value)
            or safety[key] != value
            for key, value in critical.items()
        )
        or "qmi_tx_wire_delta_from_v18" in safety
    ):
        fail()
    if (
        host_reduction["ims_wds_second_start_rejection_class_projection"]
        != safety["ims_wds_second_start_rejection_class_projection"]
    ):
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
            document, experiment, ims_wds_second_start_strategy,
            rooted_snapshots
        )
    except BaseException:
        fail()
    for role in ("boot_image", "build_identity", "reducer", "runner"):
        print(role + "=" + document["files"][role]["sha256"])
    print(
        "bootstrap_nas_primary_projection="
        + document["host_reduction"]["bootstrap_nas_primary_projection"]
    )
    print(
        "cellular_done_invalid_projection="
        + document["host_reduction"]["cellular_done_invalid_projection"]
    )
    print(
        "ims_link_liveness_projection="
        + document["host_reduction"]["ims_link_liveness_projection"]
    )
    print(
        "nas_auto_register_order_projection="
        + document["host_reduction"]["nas_auto_register_order_projection"]
    )
    print(
        "stage0_payload_completion_projection="
        + document["host_reduction"]["stage0_payload_completion_projection"]
    )
    print(
        "nas_owner_lifetime_projection="
        + document["host_reduction"]["nas_owner_lifetime_projection"]
    )
    print(
        "ims_wds_second_start_projection="
        + document["host_reduction"]["ims_wds_second_start_projection"]
    )
    print(
        "ims_wds_second_start_order_projection="
        + document["host_reduction"][
            "ims_wds_second_start_order_projection"
        ]
    )
    print(
        "post_qmi_wlan0_optional_stat_projection="
        + document["host_reduction"][
            "post_qmi_wlan0_optional_stat_projection"
        ]
    )
    print(
        "nas_auto_register_continuity_order_projection="
        + document["host_reduction"][
            "nas_auto_register_continuity_order_projection"
        ]
    )
    print(
        "nas_auto_register_voice_gate_state_projection="
        + document["host_reduction"][
            "nas_auto_register_voice_gate_state_projection"
        ]
    )
    print(
        "post_qmi_cellular_failed_wait_tail_projection="
        + document["host_reduction"][
            "post_qmi_cellular_failed_wait_tail_projection"
        ]
    )
    print(
        "ims_wds_second_start_rejection_class_projection="
        + document["host_reduction"][
            "ims_wds_second_start_rejection_class_projection"
        ]
    )
    print(
        "wms_transport_registration_projection="
        + document["host_reduction"][
            "wms_transport_registration_projection"
        ]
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

acm_capture_completion_matches() {
    [ "$1" = 1 ] && returned_transport_matches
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
        if acm_capture_completion_matches "$saw_acm"; then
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
    "${PYTHON_LAUNCH[@]}" - "$EVIDENCE_ROOT" "$EVIDENCE_ROOT_ID" \
        "$EXPECTED_NAS_TAIL_STRATEGY" \
        "$EXPECTED_IMS_LINK_LIVENESS_STRATEGY" \
        "$EXPECTED_NAS_OWNER_LIFETIME_STRATEGY" \
        "$EXPECTED_IMS_WDS_SECOND_START_STRATEGY" <<'PY'
import os
import re
import stat
import sys

CLOSED = re.compile(
    rb"native IMS diagnostic reduction failed code=[a-z0-9_]+"
    rb"(?: [a-z][a-z0-9_]*=(?:-?[0-9]+|[a-z0-9][a-z0-9_-]*))*\n"
)
NAS_TAIL_STRATEGIES = {"reserve-nas-tail-24"}
IMS_LINK_LIVENESS_STRATEGIES = {
    "reserve-late-ims-rs-once": (1, 0, 0),
}
NAS_OWNER_LIFETIME_STRATEGIES = {
    "close-nas-owner-at-cutoff": (1, 0, 1, 1, 1, 1, 0, 0, 1),
}
IMS_WDS_SECOND_START_STRATEGIES = {
    "reserve-second-same-owner-ims-wds-start": (1, 0, 1, 1, 2, 1, 0, 0, 0),
    "send-second-same-owner-ims-wds-start-once": (0, 1, 1, 1, 2, 0, 1, 1, 1),
}
# This duplicate verifier intentionally carries the same explicit public-v37
# code-only/structured partition as failure-receipt publication.
CODE_ONLY_REDUCER_CODES = {
    "input_bytes_bound", "input_line_bound", "experiment_contract",
    "final_observation_strategy_contract", "nas_auto_register_shape",
    "nas_auto_register_continuity_shape",
    "nas_auto_register_readiness_shape", "nas_auto_register_readiness_order",
    "imsa_pre_window_shape", "imsa_pre_window_order",
    "cellular_done_shape", "call_done_shape",
    "ims_link_liveness_shape", "ims_link_liveness_order",
    "nas_owner_lifetime_shape", "nas_owner_lifetime_order",
    "ims_wds_second_start_shape", "wms_transport_registration_contract",
    "nas_primary_projection_invalid", "io", "internal",
}
STRUCTURED_REDUCER_CODES = {
    "nas_auto_register_order",
    "nas_auto_register_continuity_order",
    "imsa_pre_window_invalid", "nas_auto_register_invalid",
    "nas_auto_register_continuity_invalid",
    "nas_auto_register_readiness_invalid",
    "cellular_done_invalid", "ims_link_liveness_invalid",
    "stage0_payload_completion_invalid", "nas_owner_lifetime_invalid",
    "ims_wds_second_start_invalid", "ims_wds_second_start_order",
}
REDUCER_CODES = CODE_ONLY_REDUCER_CODES | STRUCTURED_REDUCER_CODES
# @ref LLP 0157#v27-closed-nas-order-checkpoint-projection — Public NAS
# order failures expose only a frozen throw-site and closed subordinate code.
V27_PRIVATE_ADAPTER_SUBORDINATE_CODES = frozenset({
    "begin_contract", "call_done_order", "call_done_shape",
    "cellular_done_order", "cellular_done_shape", "dfs_policy_contract",
    "dfs_socket_contract", "dial_disabled_contract", "experiment_contract",
    "final_observation_strategy_contract",
    "imsa_final_entry_contract", "imsa_final_invalid_order",
    "imsa_final_invalid_shape", "imsa_final_observation_invalid",
    "imsa_final_slot_contract", "imsa_final_terminal_contract",
    "imsa_pair_eof", "imsa_pre_domain", "imsa_pre_no_registration",
    "imsa_pre_order", "imsa_pre_shape", "imsa_pre_tuple",
    "imsa_pre_window_invalid", "imsa_pre_window_order",
    "imsa_pre_window_shape", "imsa_registration_after_terminal",
    "imsa_registration_attempt_sequence", "imsa_registration_before_dfs",
    "imsa_registration_domain", "imsa_registration_no_status",
    "imsa_registration_previous_voice", "imsa_registration_shape",
    "imsa_registration_tuple", "imsa_registration_without_pre",
    "imsa_terminal_contract", "imsa_voice_domain", "imsa_voice_order",
    "imsa_voice_shape", "imsa_voice_tuple",
    "ims_owner_connection_contract", "ims_owner_immediate_settings_contract",
    "ims_owner_passive_connect_invalid",
    "ims_owner_passive_connect_invalid_order",
    "ims_owner_passive_connect_invalid_shape",
    "ims_owner_post_dfs_link_contract",
    "ims_owner_post_dfs_settings_contract", "ims_owner_ready_contract",
    "ims_owner_settings_deferred_contract", "ims_wds_continuity_invalid",
    "ims_wds_continuity_invalid_shape", "ims_wds_continuity_order",
    "input_bytes_bound", "input_line_bound", "internal",
    "legacy_nas_terminal_order", "mode_contract",
    "nas_primary_projection_invalid", "payload_done_duplicate",
    "payload_done_failures", "payload_done_order", "payload_done_shape",
    "wds_ready_contract", "wds_settings_contract",
})
V27_PRE_WINDOW_ADAPTER_SUBORDINATE_CODES = (
    V27_PRIVATE_ADAPTER_SUBORDINATE_CODES
    - {"imsa_pre_window_order", "imsa_pre_window_shape"}
)
V27_NAS_AUTO_REGISTER_ORDER_ALLOWED = {
    checkpoint: frozenset({"nas_auto_register_order"})
    for checkpoint in (
        "cellular-before-prefix-state", "cellular-dms-relation",
        "cellular-pre-window-relation", "cellular-cutoff-state",
        "cellular-terminal-status-relation",
        "cellular-success-marker-forbidden", "cellular-generic-failure-domain",
        "cellular-action-state", "cellular-invalid-marker-required",
        "cellular-pre-window-blocker-domain", "cellular-blocker-relation",
        "cellular-marker-relation", "cellular-liveness-pre-status",
        "cellular-liveness-marker-fsm", "cellular-liveness-status-relation",
        "action-entry-wds-adjacency", "cellular-invalid-marker-state",
        "prefix-terminal-state", "action-entry-state", "action-slot-state",
        "action-cutoff-state", "action-invalid-reachability",
        "action-invalid-wds-relation", "action-invalid-wds-unexpected",
        "cellular-done-duplicate", "cellular-liveness-done-status",
        "call-without-cellular", "call-without-continuity",
        "terminal-eof-state",
    )
}
V27_NAS_AUTO_REGISTER_ORDER_ALLOWED.update({
    "upstream-success-adapter": V27_PRIVATE_ADAPTER_SUBORDINATE_CODES,
    "completed-action-prefix-adapter": V27_PRIVATE_ADAPTER_SUBORDINATE_CODES,
    "post-payload": frozenset({"payload_done_duplicate"}),
    "cellular-invalid-marker-adjacency": frozenset({"cellular_done_order"}),
    "cellular-done-adjacency": frozenset({"call_done_order"}),
    "legacy-terminal-forbidden": frozenset({"legacy_nas_terminal_order"}),
    "pre-window-state": frozenset({"imsa_pre_window_order"}),
    "pre-window-adapter": V27_PRE_WINDOW_ADAPTER_SUBORDINATE_CODES,
})
# @ref LLP 0157#v28-closed-pid1-payload-completion-tail-projection —
# classify only the reducer's closed PID1-tail checkpoint/reason pairs.
V28_STAGE0_PAYLOAD_COMPLETION_ALLOWED = {
    checkpoint: frozenset({"shape", "order", "relation"})
    for checkpoint in (
        "payload-exit", "payload-snapshot", "control-done", "tail-ticks",
    )
}
V28_STAGE0_PAYLOAD_COMPLETION_ALLOWED["terminal-eof"] = frozenset({"order"})
# @ref LLP 0157#v29-a0-plus63000-nas-owner-lifetime-discriminator — project
# only the exact strategy-reachable producer failure union; raw progress and
# timing values have already been checked and discarded by the reducer.
V29_NAS_OWNER_LIFETIME_ALLOWED = {
    "close-nas-owner-at-cutoff": frozenset({
        ("cutoff-action", "internal-contract", "terminal-progress"),
        ("cutoff-action", "clock-invalid", "action-origin"),
        ("cutoff-action", "deadline-missed", "action-deadline"),
        ("cutoff-action", "wds-drain-invalid", "entry-wds-drain"),
        (
            "cutoff-action", "wds-continuity-loss",
            "entry-wds-continuity",
        ),
        ("cutoff-action", "owner-close-failed", "owner-action"),
        (
            "continuity-release", "internal-contract",
            "continuity-release",
        ),
    }),
    "retain-nas-owner-through-continuity": frozenset({
        ("cutoff-action", "internal-contract", "terminal-progress"),
        ("cutoff-action", "clock-invalid", "action-origin"),
        ("cutoff-action", "deadline-missed", "action-deadline"),
        ("cutoff-action", "wds-drain-invalid", "entry-wds-drain"),
        (
            "cutoff-action", "wds-continuity-loss",
            "entry-wds-continuity",
        ),
        ("cutoff-action", "internal-contract", "owner-action"),
        (
            "continuity-release", "internal-contract",
            "continuity-release",
        ),
        (
            "continuity-release", "owner-close-failed",
            "continuity-release",
        ),
    }),
}
# @ref LLP 0157#v30-a0-plus46000-accepted-second-same-owner-ims-wds-start-discriminator
# — accept only the producer's strategy-reachable closed failure triples.
V30_IMS_WDS_SECOND_START_ALLOWED = {
    "reserve-second-same-owner-ims-wds-start": frozenset({
        ("action-entry", "internal-contract", "action-entry"),
        ("action-entry", "clock-invalid", "action-origin"),
        ("action-entry", "deadline-missed", "send-deadline"),
        ("action-entry", "wds-drain-invalid", "entry-wds-drain"),
        ("action-entry", "wds-continuity-loss", "entry-wds-continuity"),
        ("action-entry", "internal-contract", "start-reserve"),
        ("action-window", "wds-pump-invalid", "action-window-rx"),
        ("action-window", "wds-continuity-loss", "action-window-continuity"),
        ("action-terminal", "wds-drain-invalid", "exit-wds-drain"),
        ("action-terminal", "wds-continuity-loss", "exit-wds-continuity"),
        ("action-terminal", "deadline-missed", "action-deadline"),
    }),
    "send-second-same-owner-ims-wds-start-once": frozenset({
        ("action-entry", "internal-contract", "action-entry"),
        ("action-entry", "clock-invalid", "action-origin"),
        ("action-entry", "deadline-missed", "send-deadline"),
        ("action-entry", "wds-drain-invalid", "entry-wds-drain"),
        ("action-entry", "wds-continuity-loss", "entry-wds-continuity"),
        ("action-entry", "internal-contract", "start-request"),
        ("action-entry", "start-send-failed", "start-send"),
        ("action-window", "wds-pump-invalid", "action-window-rx"),
        ("action-window", "wds-continuity-loss", "action-window-continuity"),
        ("action-window", "deadline-missed", "start-response-deadline"),
        ("action-window", "start-response-invalid", "start-response"),
        ("action-window", "start-rejected", "start-result"),
        ("action-window", "start-response-invalid", "start-handle"),
        ("action-terminal", "wds-drain-invalid", "exit-wds-drain"),
        ("action-terminal", "wds-continuity-loss", "exit-wds-continuity"),
        ("action-terminal", "deadline-missed", "action-deadline"),
    }),
}
# @ref LLP 0157#v36-privacy-closed-ims-wds-second-start-rejection-class-projection
# — append one producer-validated class to every v36 public invalid detail.
V36_IMS_WDS_SECOND_START_ALLOWED = {
    strategy: frozenset(
        (*detail, "not-applicable") for detail in details
    )
    for strategy, details in V30_IMS_WDS_SECOND_START_ALLOWED.items()
}
_V36_REJECTION_TARGET = (
    "action-window", "start-rejected", "start-result", "not-applicable",
)
V36_IMS_WDS_SECOND_START_ALLOWED[
    "send-second-same-owner-ims-wds-start-once"
] = (
    V36_IMS_WDS_SECOND_START_ALLOWED[
        "send-second-same-owner-ims-wds-start-once"
    ]
    - {_V36_REJECTION_TARGET}
    | {
        ("action-window", "start-rejected", "start-result", value)
        for value in (
            "canonical-no-effect",
            "canonical-other-error",
            "noncanonical-rejected-pair",
        )
    }
)
# @ref LLP 0157#v31-closed-ims-wds-second-start-order-checkpoint-projection
# — v31 exposes only the reducer throw-site class and its finite subordinate
# relation; the rejected record and all dynamic fields remain discarded.
V31_IMS_WDS_SECOND_START_ORDER_ALLOWED = {
    "action-await": frozenset({"unexpected-parent-record"}),
    "action-terminal": frozenset({"producer-state", "strategy-tuple"}),
    "action-invalid": frozenset({
        "producer-state", "row-tuple", "predecessor-relation",
    }),
    "wds-predecessor": frozenset({
        "producer-state", "continuity-relation", "invalid-adjacency",
    }),
    "post-terminal-slot": frozenset({"next-parent-record"}),
    "invalid-tail": frozenset({
        "voice-gate", "marker-order", "buffered-result", "wlan0-absence",
        "payload-done",
    }),
    "cellular-join": frozenset({
        "nonaxis-status", "marker-state", "done-relation", "qmi-status",
    }),
    "terminal-eof": frozenset({"incomplete"}),
}
# @ref LLP 0157#v35-post-qmi-failed-buffered-wait-wrapper-tail-normalization
# — v35 adds one closed relation for the fixed marker that follows the held
# status-1 buffered wait; every v31-v34 pair remains byte-for-byte unchanged.
V35_IMS_WDS_SECOND_START_ORDER_ALLOWED = {
    checkpoint: subordinate_codes
    for checkpoint, subordinate_codes
    in V31_IMS_WDS_SECOND_START_ORDER_ALLOWED.items()
}
V35_IMS_WDS_SECOND_START_ORDER_ALLOWED["invalid-tail"] = (
    V31_IMS_WDS_SECOND_START_ORDER_ALLOWED["invalid-tail"]
    | {"failed-wait-marker"}
)
# @ref LLP 0157#v33-closed-nas-auto-register-continuity-order-checkpoint-projection
# — close every direct or mapped v32 continuity-order throw site over its
# caught finite ErrorCode domain without retaining rejected input.
V33_NAS_AUTO_REGISTER_CONTINUITY_ORDER_ALLOWED = {
    checkpoint: frozenset({"nas_auto_register_continuity_order"})
    for checkpoint in (
        "continuity-terminal-position",
        "continuity-terminal-wds-required",
        "continuity-invalid-position-or-final-record",
        "continuity-invalid-final-relation",
        "voice-gate-to-continuity-entry",
        "cutoff-to-voice-gate",
        "final-wds-to-final-invalid",
        "voice-gate-state",
        "continuity-entry-state",
        "final-wds-state",
        "final-invalid-duplicate",
        "final-invalid-translation",
        "continuity-terminal-state",
        "continuity-terminal-final-kind",
        "continuity-terminal-final-invalid-required",
        "continuity-terminal-final-invalid-relation",
        "continuity-invalid-state",
        "continuity-invalid-private-start",
        "continuity-invalid-private-unexpected-success",
        "payload-done-state",
        "finish-observed-unexpected-success",
    )
}
V33_NAS_AUTO_REGISTER_CONTINUITY_ORDER_ALLOWED.update({
    "continuity-invalid-private-core": (
        V27_PRIVATE_ADAPTER_SUBORDINATE_CODES
        - {"imsa_final_observation_invalid", "ims_wds_continuity_invalid"}
    ),
    "finish-actual-core": V27_PRIVATE_ADAPTER_SUBORDINATE_CODES,
    "finish-observed-core": (
        V27_PRIVATE_ADAPTER_SUBORDINATE_CODES
        - {"ims_wds_continuity_invalid"}
    ),
    "finish-synthetic-core": V27_PRIVATE_ADAPTER_SUBORDINATE_CODES,
})
# @ref LLP 0157#v34-closed-voice-gate-state-source-ordered-first-failed-check-projection
# — v34 preserves the v33 checkpoint/subordinate relation and appends one
# closed failed-check value to every admitted status row.
V34_NAS_AUTO_REGISTER_VOICE_GATE_STATE_FAILED_CHECKS = frozenset({
    "gate-record-exact", "gate-required", "gate-not-seen",
    "gate-not-pending", "action-cutoff", "continuity-before-entry",
})
V34_NAS_AUTO_REGISTER_CONTINUITY_ORDER_ALLOWED = {
    (checkpoint, subordinate_code): frozenset({"not-applicable"})
    for checkpoint, subordinate_codes
    in V33_NAS_AUTO_REGISTER_CONTINUITY_ORDER_ALLOWED.items()
    for subordinate_code in subordinate_codes
}
V34_NAS_AUTO_REGISTER_CONTINUITY_ORDER_ALLOWED[
    ("voice-gate-state", "nas_auto_register_continuity_order")
] = V34_NAS_AUTO_REGISTER_VOICE_GATE_STATE_FAILED_CHECKS
V19_DETAIL_FIELDS = {
    "nas_auto_register_order": ("checkpoint", "subordinate_code"),
    "nas_auto_register_continuity_order": (
        "checkpoint", "subordinate_code", "failed_check",
    ),
    "stage0_payload_completion_invalid": ("checkpoint", "reason"),
    "nas_owner_lifetime_invalid": ("boundary", "reason", "failed_check"),
    "ims_wds_second_start_invalid": (
        "boundary", "reason", "failed_check", "rejection_class",
    ),
    "ims_wds_second_start_order": ("checkpoint", "subordinate_code"),
    "cellular_done_invalid": (
        "strategy", "failed_gate", "pre_window_entry_blocker",
        "action_state", "action_slots_completed",
        "continuity_state", "continuity_result",
        "readiness_slots_completed", "dms_success",
        "imsa_pre_window_status", "post_general_wds_success",
        "nas_action_status", "ims_link_liveness_status",
        "nas_owner_lifetime_status",
        "ims_wds_second_start_status",
        "nas_continuity_status",
        "nas_readiness_status", "nas_serving_observation",
        "nas_legacy_registration_one",
        "expected_nas_legacy_registration_one", "cellular_fixed_failure",
    ),
    "ims_link_liveness_invalid": (
        "strategy", "slot", "boundary", "reason", "failed_check",
        "liveness_status", "nas_requests_sent", "nas_responses",
        "nas_transactions_reserved", "nas_slots_completed",
        "nas_drain_checkpoints", "nas_next_transaction",
        "ims_wds_next_transaction", "imsa_next_transaction",
        "first_connected_age_ms", "action_origin_offset_ms",
        "action_deadline_ms", "deadline_met", "interface_ready",
        "source_ready", "socket_ready", "packet_ready",
        "entry_wds_drains", "packet_reserved", "packet_sent",
        "send_successes",
    ),
    "nas_auto_register_invalid": (
        "strategy", "slot", "boundary", "reason", "failed_check",
        "action_window_status", "nas_requests_sent", "nas_responses",
        "nas_transactions_reserved", "nas_slots_completed",
        "nas_drain_checkpoints", "nas_indications_consumed",
        "nas_legacy_registration_one", "nas_next_transaction", "owner_closed",
        "ims_wds_drains", "imsa_drain_checkpoints",
        "ims_wds_next_transaction", "imsa_next_transaction",
    ),
    "nas_auto_register_continuity_invalid": (
        "strategy", "boundary", "result", "continuity_status",
        "final_slots_completed", "final_wds_drains", "status",
        "reconfiguration", "wrong_family", "recovered", "current_connected",
        "malformed", "drain", "cause_shape", "basic_end", "verbose_type",
        "verbose_end", "bearer_age_5s_bucket", "final_age_3s_bucket",
        "nas_next_transaction", "ims_wds_next_transaction",
        "imsa_next_transaction",
    ),
    "nas_auto_register_readiness_invalid": (
        "strategy", "slot", "boundary", "reason", "failed_check",
        "readiness_status", "slots_completed", "registration_requests",
        "voice_requests", "response_successes", "registration_ready",
        "voice_ready_wwan", "imsa_next_transaction",
    ),
}
PRE_INVALID_FIELDS = (
    "strategy", "slot", "boundary", "reason", "failed_check",
    "pre_window_status", "slots_completed", "imsa_drain_checkpoints",
    "ims_wds_drains", "imsa_registration_requests",
    "imsa_response_successes", "imsa_registration_present",
    "imsa_registration_nonzero", "imsa_next_transaction",
    "ims_wds_next_transaction",
)
PRE_WDS_INVALID_SUFFIX = (
    "status", "reconfiguration", "wrong_family", "recovered",
    "current_connected", "malformed", "drain", "cause_shape",
    "basic_end", "verbose_type", "verbose_end", "bearer_age_5s_bucket",
)

# @ref LLP 0157#images-155-and-156-results-and-v23-nas-tail-query-discriminator
# — close the public v23 action-invalid projection without hidden C state.
def v23_action_invalid_detail_reachable(values):
    """Validate the strongest producer tuple visible in public stderr.

    The admitted reducer owns the relational check against the preceding raw
    indication checkpoint.  That checkpoint is deliberately absent from the
    public failure receipt, so this verifier existentially projects it while
    still closing every absolute boundary/check/reason/progress constraint.
    """
    uint_names = (
        "action_window_status", "nas_requests_sent", "nas_responses",
        "nas_transactions_reserved", "nas_slots_completed",
        "nas_drain_checkpoints", "nas_indications_consumed",
        "nas_legacy_registration_one", "nas_next_transaction",
        "owner_closed", "ims_wds_drains", "imsa_drain_checkpoints",
        "ims_wds_next_transaction", "imsa_next_transaction",
    )
    if re.fullmatch(r"-1|0|[1-9][0-9]*", values.get("slot", "")) is None:
        return False
    if any(
        re.fullmatch(r"0|[1-9][0-9]*", values.get(name, "")) is None
        for name in uint_names
    ):
        return False
    slot = int(values["slot"])
    status = int(values["action_window_status"])
    sent = int(values["nas_requests_sent"])
    responses = int(values["nas_responses"])
    reserved = int(values["nas_transactions_reserved"])
    completed = int(values["nas_slots_completed"])
    drains = int(values["nas_drain_checkpoints"])
    indications = int(values["nas_indications_consumed"])
    legacy_one = int(values["nas_legacy_registration_one"])
    transaction = int(values["nas_next_transaction"])
    owner_closed = int(values["owner_closed"])
    wds_drains = int(values["ims_wds_drains"])
    imsa_drains = int(values["imsa_drain_checkpoints"])
    strategy = values.get("strategy")
    boundary = values.get("boundary")
    reason = values.get("reason")
    failed_check = values.get("failed_check")
    if (
        strategy not in NAS_TAIL_STRATEGIES
        or int(values["ims_wds_next_transaction"]) not in {8, 9}
        or int(values["imsa_next_transaction"]) != 3
        or legacy_one != 0
        or not 0 <= indications <= 64
        or (reason == "indication-cap" and indications != 64)
    ):
        return False
    poll_tail, total_reserved, total_sent = (False, 25, 5)
    receive_reasons = {
        "transport", "response-status", "response-shape", "serving-state",
        "deadline", "unexpected-response", "unexpected-packet-type",
        "peer-mismatch", "packet-oversize", "wire-invalid",
        "indication-cap",
    }
    no_response_reasons = {
        "transport", "deadline", "unexpected-response",
        "unexpected-packet-type", "peer-mismatch", "packet-oversize",
        "wire-invalid", "indication-cap",
    }
    if failed_check == "owner-close":
        expected = (total_sent, total_sent, total_reserved, 7, 15, 31)
        return (
            slot == 7 and boundary == "owner-close"
            and reason == "transaction" and status == 1
            and legacy_one == 0
            and sent <= 29 and responses <= 29 and reserved <= 25
            and completed <= 7 and drains <= 15
            and 1 <= transaction <= 31
            and owner_closed == 1 and wds_drains == 1 and imsa_drains == 1
            and (sent, responses, reserved, completed, drains, transaction)
            != expected
        )
    if (
        responses > sent or sent - responses > 1
        or transaction != sent + reserved + 1
        or reserved > total_reserved or status not in {1, 2}
        or (strategy == "reserve-nas-tail-24" and legacy_one != 0)
    ):
        return False
    if failed_check == "internal-contract":
        return (
            slot == -1 and boundary == "prefix-open" and status == 1
            and reason in {"internal-contract", "transaction"}
            and (sent, responses, reserved, completed, drains, indications,
                 legacy_one, transaction, wds_drains, imsa_drains)
            == (0, 0, 0, 0, 0, 0, 0, 1, 0, 0)
            and owner_closed == int(reason == "transaction")
        )
    if failed_check == "prefix-open":
        return (
            slot == -1 and boundary == "prefix-open" and reason == "lookup"
            and status == 1 and owner_closed == 0
            and (sent, responses, reserved, completed, drains, indications,
                 legacy_one, transaction, wds_drains, imsa_drains)
            == (0, 0, 0, 0, 0, 0, 0, 1, 0, 0)
        )
    prefix_steps = {
        "bind": (0, "prefix-bind-response"),
        "serving": (1, "prefix-serving-response"),
        "system": (2, "prefix-system-response"),
        "signal": (3, "prefix-signal-response"),
        "rf-band": (4, "prefix-rf-band-response"),
    }
    for name, (prior, expected_boundary) in prefix_steps.items():
        send_check = "prefix-" + name + "-send"
        response_check = "prefix-" + name + "-response"
        if failed_check not in {send_check, response_check}:
            continue
        if (
            slot != -1 or boundary != expected_boundary or status != 1
            or reserved != 0 or completed != 0 or drains != 0
            or legacy_one != 0 or owner_closed != 1
            or wds_drains != 0 or imsa_drains != 0
        ):
            return False
        if failed_check == send_check:
            return (
                reason == "transport" and sent == prior
                and responses == prior and transaction == prior + 1
                and (prior != 0 or indications == 0)
            )
        if reason == "clock":
            return (
                sent == prior and responses == prior
                and transaction == prior + 1
                and (prior != 0 or indications == 0)
            )
        if reason not in receive_reasons:
            return False
        if reason == "serving-state":
            return (
                name == "serving" and sent == prior + 1
                and responses in {prior, prior + 1}
                and transaction == prior + 2
            )
        return (
            sent == prior + 1 and responses == prior
            and transaction == prior + 2
        )
    if failed_check == "transaction" and slot == -1:
        return (
            boundary == "prefix-rf-band-response" and reason == "transaction"
            and status == 1 and owner_closed == 1
            and (sent, responses, reserved, completed, drains, legacy_one,
                 transaction, wds_drains, imsa_drains)
            == (5, 5, 0, 0, 0, 0, 6, 0, 0)
        )
    if failed_check == "entry-imsa-drain":
        return (
            slot == -1 and boundary == "entry-imsa-drain"
            and reason == "imsa-drain" and status == 1
            and (sent, responses, reserved, completed, drains, legacy_one,
                 transaction, owner_closed, wds_drains, imsa_drains)
            == (5, 5, 0, 0, 0, 0, 6, 1, 0, 0)
        )
    if failed_check in {"entry-wds-drain", "entry-wds-continuity"}:
        semantic = failed_check == "entry-wds-continuity"
        return (
            slot == -1 and boundary == "entry-wds-drain"
            and reason == ("wds-continuity" if semantic else "wds-drain")
            and status == (2 if semantic else 1)
            and (sent, responses, reserved, completed, drains, legacy_one,
                 transaction, owner_closed, wds_drains, imsa_drains)
            == (5, 5, 0, 0, 0, 0, 6, 1, 0, 1)
        )
    if failed_check == "origin-clock":
        return (
            slot == -1 and boundary == "origin" and reason == "clock"
            and status == 1
            and (sent, responses, reserved, completed, drains, legacy_one,
                 transaction, owner_closed, wds_drains, imsa_drains)
            == (5, 5, 0, 0, 0, 0, 6, 1, 1, 1)
        )
    if failed_check == "window-end-rx":
        return (
            slot == 7 and boundary == "window-end" and status == 1
            and reason in no_response_reasons and sent == total_sent
            and responses == total_sent and reserved == total_reserved
            and completed == 7 and drains == 14 and transaction == 31
            and owner_closed == 1 and wds_drains == 1 and imsa_drains == 1
        )
    if (
        status != 1 or not 0 <= slot < 7 or owner_closed != 1
        or wds_drains != 1 or imsa_drains != 1
        or (slot == 0 and legacy_one != 0)
    ):
        return False
    prior_groups = max(0, slot - 1)
    base_sent = 5 + (4 * prior_groups if poll_tail else 0)
    base_reserved = (
        0 if slot == 0 else 1 + (0 if poll_tail else 4 * prior_groups)
    )
    base = (base_sent, base_sent, base_reserved, slot, 2 * slot,
            base_sent + base_reserved + 1)
    def legacy_reachable(response_count):
        if strategy == "reserve-nas-tail-24":
            return legacy_one == 0
        if slot == 0 or (slot == 1 and response_count == base_sent):
            return legacy_one == 0
        return legacy_one in {0, 1}
    if failed_check in {"slot-start-clock", "slot-start-deadline"}:
        return (
            boundary == "slot-start"
            and reason == ("clock" if failed_check == "slot-start-clock"
                           else "deadline")
            and (sent, responses, reserved, completed, drains, transaction)
            == base
            and legacy_reachable(responses)
        )
    if (
        failed_check == "transaction" and slot == 0
        and boundary == "slot-start"
    ):
        return (
            reason == "transaction"
            and (sent, responses, reserved, completed, drains, transaction)
            == base
            and legacy_reachable(responses)
        )
    if failed_check == "treatment-reserve":
        if boundary != "request-window" or reason != "transaction":
            return False
        progress = (sent, responses, reserved, completed, drains, transaction)
        if slot == 0:
            return progress == base
        if strategy != "reserve-nas-tail-24":
            return False
        return any(
            progress == (
                5, 5, base_reserved + ordinal, slot, 2 * slot,
                6 + base_reserved + ordinal,
            )
            for ordinal in range(4)
        )
    if failed_check == "transaction" and boundary == "slot-end":
        full_sent = base_sent + (4 if poll_tail and slot > 0 else 0)
        full_reserved = base_reserved + (1 if slot == 0 else (
            0 if poll_tail else 4
        ))
        return (
            reason == "transaction"
            and (sent, responses, reserved, completed, drains, transaction)
            == (full_sent, full_sent, full_reserved, slot + 1,
                2 * (slot + 1), full_sent + full_reserved + 1)
            and legacy_reachable(responses)
        )
    if failed_check in {"request-send", "request-response", "transaction"}:
        if slot == 0 or not poll_tail:
            return False
        for ordinal in range(4):
            before = (
                base_sent + ordinal, base_sent + ordinal, base_reserved, slot,
                2 * slot, base_sent + base_reserved + ordinal + 1,
            )
            after_send = (
                base_sent + ordinal + 1, base_sent + ordinal, base_reserved,
                slot, 2 * slot, base_sent + base_reserved + ordinal + 2,
            )
            progress = (sent, responses, reserved, completed, drains,
                        transaction)
            if (
                failed_check == "transaction" and reason == "transaction"
                and boundary == "request-window" and progress == before
                and legacy_reachable(responses)
            ):
                return True
            if (
                failed_check == "request-send" and reason == "transport"
                and boundary == "request-window" and progress == before
                and legacy_reachable(responses)
            ):
                return True
            if (
                failed_check == "request-response"
                and reason in (receive_reasons if ordinal == 0
                               else receive_reasons - {"serving-state"})
                and boundary == "request-window" and progress == after_send
                and legacy_reachable(responses)
            ):
                return True
        return False
    full_sent = base_sent + (4 if poll_tail and slot > 0 else 0)
    full_reserved = base_reserved + (1 if slot == 0 else (
        0 if poll_tail else 4
    ))
    full = (full_sent, full_sent, full_reserved, slot,
            full_sent + full_reserved + 1)
    progress = (sent, responses, reserved, completed, transaction)
    if not legacy_reachable(responses):
        return False
    if failed_check == "request-window-rx":
        return (
            boundary == "request-window" and reason in no_response_reasons
            and progress == full and drains == 2 * slot
        )
    if failed_check == "rx-cutoff-rx":
        return (
            boundary == "rx-cutoff" and reason in no_response_reasons
            and progress == full and drains == 2 * slot + 1
        )
    if failed_check == "slot-end-deadline":
        return (
            boundary == "slot-end" and reason == "deadline"
            and progress == full and drains == 2 * slot + 2
        )
    if failed_check == "transaction":
        return (
            boundary == "slot-end" and reason == "transaction"
            and (sent, responses, reserved, completed, transaction)
            == (full_sent, full_sent, full_reserved, slot + 1,
                full_sent + full_reserved + 1)
            and drains == 2 * slot + 2
        )
    return False


# @ref LLP 0157#v26-c0-plus110-late-ims-router-solicitation-discriminator —
# close the public C0+110 liveness-invalid projection over exact source stages.
def v26_ims_link_liveness_invalid_detail_reachable(values):
    integer_names = (
        "slot", "liveness_status", "nas_requests_sent", "nas_responses",
        "nas_transactions_reserved", "nas_slots_completed",
        "nas_drain_checkpoints", "nas_next_transaction",
        "ims_wds_next_transaction", "imsa_next_transaction",
        "first_connected_age_ms", "action_origin_offset_ms",
        "action_deadline_ms", "deadline_met", "interface_ready",
        "source_ready", "socket_ready", "packet_ready",
        "entry_wds_drains", "packet_reserved", "packet_sent",
        "send_successes",
    )
    parsed = {}
    for name in integer_names:
        raw = values.get(name, "")
        pattern = r"-1|0|[1-9][0-9]*" if name == "slot" else r"0|[1-9][0-9]*"
        if re.fullmatch(pattern, raw) is None:
            return False
        parsed[name] = int(raw)
    strategy = values.get("strategy")
    boundary = values.get("boundary")
    check = values.get("failed_check")
    reason_by_check = {
        "internal-contract": "internal-contract",
        "action-origin": "clock-invalid",
        "interface-ready": "interface-not-ready",
        "source-ready": "source-not-ready",
        "socket-ready": "socket-not-ready",
        "packet-ready": "packet-not-ready",
        "action-deadline": "deadline-missed",
        "interface-revalidate": "interface-not-ready",
        "source-revalidate": "source-not-ready",
        "entry-wds-drain": "wds-drain-invalid",
        "entry-wds-continuity": "wds-continuity-loss",
        "packet-reserve": "internal-contract",
        "packet-send": "send-failed",
        "socket-close": "socket-close-failed",
        "terminal-progress": "internal-contract",
    }
    if (
        strategy not in IMS_LINK_LIVENESS_STRATEGIES
        or boundary not in {"prepare", "slot-idle"}
        or check not in reason_by_check
        or values.get("reason") != reason_by_check[check]
        or parsed["slot"] != {"prepare": -1, "slot-idle": 4}[boundary]
        or parsed["liveness_status"]
            != (2 if check == "entry-wds-continuity" else 1)
        or parsed["first_connected_age_ms"] != 110000
        or parsed["action_deadline_ms"] != 100
    ):
        return False
    progress = tuple(
        parsed[name]
        for name in (
            "nas_requests_sent", "nas_responses", "nas_transactions_reserved",
            "nas_slots_completed", "nas_drain_checkpoints",
            "nas_next_transaction", "ims_wds_next_transaction",
            "imsa_next_transaction",
        )
    )
    if progress != {
        "prepare": (5, 5, 0, 0, 0, 6, 8, 3),
        "slot-idle": (5, 5, 17, 4, 10, 23, 8, 3),
    }[boundary]:
        return False
    ready = tuple(
        parsed[name]
        for name in (
            "deadline_met", "interface_ready", "source_ready", "socket_ready",
            "packet_ready", "entry_wds_drains", "packet_reserved",
            "packet_sent", "send_successes",
        )
    )
    zero = (0, 0, 0, 0, 0, 0, 0, 0, 0)
    valid_offset = 37000 <= parsed["action_origin_offset_ms"] <= 44900
    if boundary == "prepare":
        if check == "action-origin":
            return parsed["action_origin_offset_ms"] == 0 and ready == zero
        prefixes = {
            "internal-contract": zero,
            "interface-ready": zero,
            "source-ready": (0, 1, 0, 0, 0, 0, 0, 0, 0),
            "socket-ready": (0, 1, 1, 0, 0, 0, 0, 0, 0),
            "packet-ready": (0, 1, 1, 1, 0, 0, 0, 0, 0),
        }
        return valid_offset and check in prefixes and ready == prefixes[check]
    if not valid_offset:
        return False
    arm = IMS_LINK_LIVENESS_STRATEGIES[strategy]
    pre_action = (0, 1, 1, 1, 1, 0, 0, 0, 0)
    post_drain = (0, 1, 1, 1, 1, 1, 0, 0, 0)
    post_action = (0, 1, 1, 1, 1, 1, *arm)
    closed = (1, 1, 1, 1, 1, 1, *arm)
    if check == "action-deadline":
        return ready in {pre_action, post_drain, post_action}
    if check in {
        "interface-revalidate", "source-revalidate", "entry-wds-drain",
        "entry-wds-continuity",
    }:
        return ready == pre_action
    if check == "packet-reserve":
        return strategy == "reserve-late-ims-rs-once" and ready == post_drain
    if check == "packet-send":
        return strategy == "send-late-ims-rs-once" and ready == post_drain
    if check == "socket-close":
        return ready == closed
    if check == "terminal-progress":
        return ready in {pre_action, post_drain, closed}
    return False


# @ref LLP 0157#v29-a0-plus63000-nas-owner-lifetime-discriminator — join the
# producer's first failed gate, PRE blocker, liveness status, and owner status.
def v26_cellular_done_invalid_detail_reachable(values):
    integer_names = (
        "action_slots_completed", "readiness_slots_completed", "dms_success",
        "imsa_pre_window_status", "post_general_wds_success",
        "nas_action_status", "ims_link_liveness_status",
        "nas_owner_lifetime_status",
        "ims_wds_second_start_status",
        "nas_continuity_status",
        "nas_readiness_status", "nas_serving_observation",
        "nas_legacy_registration_one",
        "expected_nas_legacy_registration_one",
    )
    parsed = {}
    for name in integer_names:
        raw = values.get(name, "")
        if re.fullmatch(r"0|[1-9][0-9]*", raw) is None:
            return False
        parsed[name] = int(raw)
    strategy = values.get("strategy")
    failed_gate = values.get("failed_gate")
    blocker = values.get("pre_window_entry_blocker")
    action_state = values.get("action_state")
    continuity_state = values.get("continuity_state")
    result = values.get("continuity_result")
    fixed_failure = values.get("cellular_fixed_failure")
    fixed_failures = {"none", "syshealth"}
    if (
        strategy not in NAS_TAIL_STRATEGIES
        or failed_gate not in {
            "dms", "pre-window", "post-general-wds", "cellular-fixed",
        }
        or blocker not in {
            "not-reached", "ims-wds-prefix", "dfs-policy-prefix",
            "post-dfs-settings", "none",
        }
        or fixed_failure not in fixed_failures
    ):
        return False
    no_action = (
        action_state, parsed["action_slots_completed"],
        continuity_state, result, parsed["readiness_slots_completed"],
        parsed["nas_action_status"], parsed["ims_link_liveness_status"],
        parsed["nas_owner_lifetime_status"],
        parsed["ims_wds_second_start_status"],
        parsed["nas_continuity_status"],
        parsed["nas_readiness_status"], parsed["nas_serving_observation"],
        parsed["nas_legacy_registration_one"],
        parsed["expected_nas_legacy_registration_one"],
    ) == (
        "before-prefix", 0, "before-entry", "absent", 0,
        3, 3, 3, 3, 4, 2, 1, 0, 0,
    )
    if failed_gate in {"dms", "pre-window", "post-general-wds"}:
        expected_prefix = {
            "dms": (0, 3, 0),
            "pre-window": (1, 3, 0),
            "post-general-wds": (1, 0, 0),
        }[failed_gate]
        observed_prefix = (
            parsed["dms_success"], parsed["imsa_pre_window_status"],
            parsed["post_general_wds_success"],
        )
        expected_blockers = {
            "dms": {"not-reached"},
            "pre-window": {
                "ims-wds-prefix", "dfs-policy-prefix", "post-dfs-settings",
            },
            "post-general-wds": {"none"},
        }[failed_gate]
        return (
            no_action and observed_prefix == expected_prefix
            and blocker in expected_blockers
            and fixed_failure == "none"
        )
    if (
        failed_gate != "cellular-fixed"
        or blocker != "none"
        or fixed_failure != "syshealth"
        or (
            action_state, parsed["action_slots_completed"], continuity_state,
            parsed["dms_success"], parsed["imsa_pre_window_status"],
            parsed["post_general_wds_success"], parsed["nas_action_status"],
            parsed["ims_link_liveness_status"],
            parsed["nas_owner_lifetime_status"],
            parsed["ims_wds_second_start_status"],
            parsed["nas_serving_observation"],
        ) != ("owner-release", 7, "terminal", 1, 0, 1, 0, 0, 0, 0, 0)
        or parsed["nas_legacy_registration_one"]
            != parsed["expected_nas_legacy_registration_one"]
        or parsed["expected_nas_legacy_registration_one"] != 0
    ):
        return False
    terminal = {
        "survived": (0, 2, 0),
        "target-disconnected": (2, 0, 2),
        "non-target": (3, 0, 2),
    }.get(result)
    return terminal == (
        parsed["nas_continuity_status"],
        parsed["readiness_slots_completed"],
        parsed["nas_readiness_status"],
    )


def _closed_uint(raw, maximum):
    if re.fullmatch(r"0|[1-9][0-9]*", raw) is None:
        return None
    value = int(raw)
    return value if value <= maximum else None


def _closed_signed(raw, minimum, maximum):
    if re.fullmatch(r"0|[1-9][0-9]*|-[1-9][0-9]*", raw) is None:
        return None
    value = int(raw)
    return value if minimum <= value <= maximum else None


def _bucket_at_least(bucket, minimum):
    return bucket == "24plus" or (
        re.fullmatch(r"0|[1-9]|1[0-9]|2[0-3]", bucket) is not None
        and int(bucket) >= minimum
    )


def _cause_shape_reachable(
    cause_shape, basic_end, verbose_type, verbose_end
):
    basic_ends = {
        "absent", "client-end", "network-end", "regular-deactivation",
        "filter-tft", "other",
    }
    verbose_ends = {
        "absent": {"absent"},
        "internal": {
            "pdn-inactivity-timer", "mpit-expired", "network-initiated",
            "app-preempted", "data-policy", "radio-mobility",
            "resource-interface", "other",
        },
        "3gpp": {
            "regular-deactivation", "filter-tft", "auth-profile", "protocol",
            "other",
        },
        "mip": {"other"},
        "cm": {
            "pdn-inactivity-timer", "protocol-timeout", "client-end",
            "regular-deactivation", "explicit-deactivation",
            "radio-mobility", "other",
        },
        "ppp": {"other"},
        "ehrpd": {"other"},
        "ipv6": {"other"},
        "other": {"other"},
    }
    if (
        basic_end not in basic_ends
        or verbose_end not in verbose_ends.get(verbose_type, set())
    ):
        return False
    present = (basic_end != "absent", verbose_type != "absent")
    return {
        "none": (False, False),
        "basic": (True, False),
        "verbose": (False, True),
        "both": (True, True),
    }.get(cause_shape) == present


def _continuity_cause_reachable(
    status, cause_shape, basic_end, verbose_type, verbose_end, bearer_age
):
    if not _cause_shape_reachable(
        cause_shape, basic_end, verbose_type, verbose_end
    ):
        return False
    nonconnected = {
        "unknown", "disconnected", "suspended", "authenticating",
        "reserved", "mixed",
    }
    if status in nonconnected:
        return bearer_age == "24plus" or (
            re.fullmatch(
                r"0|[1-9]|1[0-9]|2[0-3]", bearer_age
            ) is not None
        )
    return cause_shape == "none" and bearer_age == "absent"


def v23_continuity_invalid_detail_reachable(values):
    uint_maxima = {
        "continuity_status": 3,
        "final_slots_completed": 16,
        "final_wds_drains": 33,
        "reconfiguration": 1,
        "wrong_family": 1,
        "recovered": 1,
        "current_connected": 1,
        "malformed": 1,
        "drain": 1,
        "nas_next_transaction": 31,
        "ims_wds_next_transaction": 9,
        "imsa_next_transaction": 3,
    }
    parsed = {
        name: _closed_uint(values.get(name, ""), maximum)
        for name, maximum in uint_maxima.items()
    }
    if any(value is None for value in parsed.values()):
        return False
    boundary = values.get("boundary")
    slots = parsed["final_slots_completed"]
    drains = parsed["final_wds_drains"]
    if boundary == "final-entry" and (slots, drains) == (0, 0):
        attempt, old_boundary = -1, "entry"
    elif boundary == "slot-start" and (slots, drains) == (0, 0):
        attempt, old_boundary = 0, "slot-start"
    elif (
        boundary == "slot-start" and 1 <= slots < 16
        and drains == 2 * slots
    ):
        attempt, old_boundary = slots, "slot-start"
    elif (
        boundary == "slot-post-subslots" and 0 <= slots < 16
        and drains == 2 * slots + 1
    ):
        attempt, old_boundary = slots, "slot-post-subslots"
    elif boundary == "final-cutoff" and (slots, drains) == (16, 32):
        attempt, old_boundary = 16, "window-end"
    else:
        return False
    status = values.get("status")
    flags = (
        parsed["reconfiguration"], parsed["wrong_family"],
        parsed["recovered"], parsed["current_connected"],
        parsed["malformed"], parsed["drain"],
    )
    cause = (
        values.get("cause_shape"), values.get("basic_end"),
        values.get("verbose_type"), values.get("verbose_end"),
        values.get("bearer_age_5s_bucket"),
    )
    final_age = values.get("final_age_3s_bucket")
    nonconnected = {
        "unknown", "disconnected", "suspended", "authenticating",
        "reserved", "mixed",
    }
    if (
        values.get("result") != "infrastructure-invalid"
        or parsed["continuity_status"] != 1
        or parsed["nas_next_transaction"] != 31
        or parsed["ims_wds_next_transaction"] != 9
        or parsed["imsa_next_transaction"] != 3
        or status not in {"none", "connected", *nonconnected}
        or not _continuity_cause_reachable(status, *cause)
    ):
        return False
    if status in nonconnected:
        if old_boundary == "entry":
            expected_final_age = "absent"
            bearer_ok = _bucket_at_least(cause[4], 13)
        elif old_boundary == "slot-start" and 1 <= attempt < 16:
            expected_final_age = str(attempt)
            bearer_ok = _bucket_at_least(cause[4], (68 + 3 * attempt) // 5)
        elif old_boundary == "slot-post-subslots":
            expected_final_age = str(attempt)
            bearer_ok = _bucket_at_least(cause[4], (70 + 3 * attempt) // 5)
        elif old_boundary == "window-end":
            expected_final_age = "16plus"
            bearer_ok = _bucket_at_least(cause[4], 23)
        else:
            return False
        if not bearer_ok or final_age != expected_final_age:
            return False
        if flags[3] == 1 and flags[2] != 1:
            return False
    else:
        if final_age != "absent":
            return False
        if status == "none":
            return False
        if status == "connected" and (flags[3] != 1 or flags[2] != 0):
            return False
    fallback = (
        status == "connected"
        and flags[:5] == (0, 0, 0, 1, 0)
        and cause == ("none", "absent", "absent", "absent", "absent")
    )
    if fallback:
        return flags[5] == 0 or not (
            old_boundary == "slot-start" and attempt == 0
        )
    if flags[5] != 1 or (
        old_boundary == "slot-start" and attempt == 0
    ):
        return False
    return (
        status in nonconnected
        or (
            status == "connected"
            and bool(flags[0] or flags[1] or flags[4])
        )
    )


def v23_readiness_invalid_detail_reachable(values):
    slot = _closed_signed(values.get("slot", ""), -1, 2)
    maxima = {
        "readiness_status": 1,
        "slots_completed": 2,
        "registration_requests": 2,
        "voice_requests": 2,
        "response_successes": 2,
        "registration_ready": 1,
        "voice_ready_wwan": 1,
        "imsa_next_transaction": 5,
    }
    parsed = {
        name: _closed_uint(values.get(name, ""), maximum)
        for name, maximum in maxima.items()
    }
    if slot is None or any(value is None for value in parsed.values()):
        return False
    completed = parsed["slots_completed"]
    registration_requests = parsed["registration_requests"]
    voice_requests = parsed["voice_requests"]
    responses = parsed["response_successes"]
    registration_ready = parsed["registration_ready"]
    voice_ready = parsed["voice_ready_wwan"]
    transaction = parsed["imsa_next_transaction"]
    progress = (
        completed, registration_requests, voice_requests, responses,
        registration_ready, voice_ready, transaction,
    )
    if (
        parsed["readiness_status"] != 1
        or registration_requests > 1
        or voice_requests > 1
        or responses > registration_requests + voice_requests
        or transaction < 3
    ):
        return False
    boundary = values.get("boundary")
    reason = values.get("reason")
    failed_check = values.get("failed_check")
    entry = (0, 0, 0, 0, 0, 0, 3)
    if failed_check == "entry-transaction":
        return (
            slot == -1 and boundary == "entry"
            and reason == "internal-contract" and progress == entry
        )
    if failed_check == "origin-clock":
        return (
            slot == -1 and boundary == "entry"
            and reason == "clock" and progress == entry
        )
    if failed_check == "internal-contract":
        return False
    if slot in {0, 1}:
        expected_boundary = (
            "registration-request" if slot == 0 else "voice-request"
        )
        slot_end_boundary = (
            "registration-slot-end" if slot == 0 else "voice-slot-end"
        )
        base = entry if slot == 0 else (
            1, 1, 0, 1, registration_ready, 0, 4,
        )
        if failed_check == "slot-start-deadline":
            return (
                boundary == expected_boundary
                and reason in {"clock", "deadline"} and progress == base
            )
        if failed_check == "request-send":
            return (
                boundary == expected_boundary
                and reason == "transport" and progress == base
            )
        after_send = list(base)
        after_send[1 if slot == 0 else 2] += 1
        after_send[6] += 1
        after_send = tuple(after_send)
        request_reasons = {
            "deadline", "transport", "peer-mismatch", "packet-oversize",
            "wire-invalid", "unexpected-response",
            "unexpected-packet-type", "unexpected-indication",
            "indication-cap",
        }
        if failed_check == "request-window-rx":
            return (
                boundary == expected_boundary
                and reason in request_reasons and progress == after_send
            )
        if failed_check == "request-response":
            return (
                boundary == expected_boundary
                and reason in {"response-status", "response-shape"}
                and progress == after_send
            )
        after_response = list(after_send)
        after_response[3] += 1
        if slot == 0:
            if voice_ready != 0:
                return False
            after_response[4] = registration_ready
        else:
            after_response[5] = voice_ready
        after_response = tuple(after_response)
        if failed_check == "slot-end-deadline":
            return (
                boundary == slot_end_boundary
                and reason == "deadline" and progress == after_response
            )
        if failed_check == "slot-end-rx":
            return (
                boundary == slot_end_boundary
                and reason in request_reasons - {"deadline"}
                and progress == after_response
            )
        return False
    if failed_check == "terminal-transaction":
        expected = (2, 1, 1, 2, registration_ready, voice_ready, 5)
        return (
            slot == 2 and boundary == "terminal"
            and reason == "transaction" and progress != expected
        )
    return False


def _pre_wds_projection_reachable(values, failed_check):
    status = values.get("status")
    bit_names = (
        "reconfiguration", "wrong_family", "recovered",
        "current_connected", "malformed", "drain",
    )
    bits = tuple(_closed_uint(values.get(name, ""), 1) for name in bit_names)
    if any(value is None for value in bits):
        return False
    cause = (
        values.get("cause_shape"), values.get("basic_end"),
        values.get("verbose_type"), values.get("verbose_end"),
        values.get("bearer_age_5s_bucket"),
    )
    nonconnected = {
        "unknown", "disconnected", "suspended", "authenticating",
        "reserved", "mixed",
    }
    if (
        status not in {"connected", *nonconnected}
        or not _continuity_cause_reachable(status, *cause)
    ):
        return False
    if status == "connected":
        if bits[3] != 1 or bits[2] != 0:
            return False
    elif bits[3] == 1 and bits[2] != 1:
        return False
    if failed_check.startswith("entry-"):
        age_ok = status not in nonconnected or cause[4] != "absent"
    else:
        age_ok = (
            status not in nonconnected or _bucket_at_least(cause[4], 12)
        )
    if not age_ok:
        return False
    semantic = (
        status in nonconnected
        or (status == "connected" and bool(bits[0] or bits[1] or bits[4]))
    )
    drain_failure = bits[5] == 1 and not semantic
    return semantic if failed_check.endswith("continuity") else drain_failure


def v23_pre_invalid_detail_reachable(values, shape):
    slot = _closed_signed(values.get("slot", ""), -1, 60)
    maxima = {
        "pre_window_status": 2,
        "slots_completed": 60,
        "imsa_drain_checkpoints": 61,
        "ims_wds_drains": 2,
        "imsa_registration_requests": 60,
        "imsa_response_successes": 60,
        "imsa_registration_present": 60,
        "imsa_registration_nonzero": 1,
        "imsa_next_transaction": 63,
        "ims_wds_next_transaction": 8,
    }
    parsed = {
        name: _closed_uint(values.get(name, ""), maximum)
        for name, maximum in maxima.items()
    }
    if slot is None or any(value is None for value in parsed.values()):
        return False
    failed_check = values.get("failed_check")
    reason = values.get("reason")
    reason_by_check = {
        "internal-contract": "internal-contract",
        "entry-imsa-drain": "imsa-drain",
        "entry-wds-drain": "wds-drain",
        "entry-wds-continuity": "wds-continuity",
        "origin-clock": "clock",
        "slot-start-clock": "clock",
        "slot-start-deadline": "deadline",
        "registration-send": "registration-transport",
        "registration-response": "registration-response",
        "registration-missing": "registration-missing",
        "registration-nonzero": "registration-nonzero",
        "request-window-rx": "imsa-drain",
        "request-window-deadline": "deadline",
        "slot-end-rx": "imsa-drain",
        "slot-end-deadline": "deadline",
        "unexpected-response": "unexpected-response",
        "transaction": "transaction",
        "cutoff-clock": "clock",
        "cutoff-wds-drain": "wds-drain",
        "cutoff-wds-continuity": "wds-continuity",
        "post-delay-clock": "clock",
        "post-delay-deadline": "deadline",
    }
    if (
        values.get("strategy") != "quiet-imsa-rx-60x1s"
        or reason_by_check.get(failed_check) != reason
        or parsed["ims_wds_next_transaction"] != 8
        or parsed["pre_window_status"]
            != (2 if reason == "wds-continuity" else 1)
    ):
        return False
    wds_checks = {
        "entry-wds-drain", "entry-wds-continuity",
        "cutoff-wds-drain", "cutoff-wds-continuity",
    }
    if (shape == "wds") != (failed_check in wds_checks):
        return False
    if (shape == "entry-imsa") != (failed_check == "entry-imsa-drain"):
        return False
    if shape == "entry-imsa":
        failure_classes = {
            "receive-stopped", "receive-transport", "peer-mismatch",
            "packet-oversize", "wire-invalid", "unexpected-indication",
            "indication-cap", "unexpected-bootstrap-bind-response",
            "unexpected-bootstrap-indications-response",
            "unexpected-other-response", "unexpected-packet-type",
        }
        indications = _closed_uint(
            values.get("entry_imsa_indications_consumed", ""), 64
        )
        failure_class = values.get("entry_imsa_drain_failure_class")
        if (
            failure_class not in failure_classes or indications is None
            or (failure_class == "indication-cap") != (indications == 64)
        ):
            return False
    elif shape == "wds" and not _pre_wds_projection_reachable(
        values, failed_check
    ):
        return False
    progress = (
        parsed["slots_completed"], parsed["imsa_drain_checkpoints"],
        parsed["ims_wds_drains"], parsed["imsa_registration_requests"],
        parsed["imsa_response_successes"],
        parsed["imsa_registration_present"],
        parsed["imsa_registration_nonzero"],
        parsed["imsa_next_transaction"],
    )
    zero = (0, 0, 0, 0, 0, 0, 0, 3)
    entry_wds = (0, 1, 0, 0, 0, 0, 0, 3)
    boundary = values.get("boundary")
    if failed_check == "internal-contract":
        return (
            slot == -1 and boundary == "entry"
            and progress[:7] == zero[:7] and 0 <= progress[7] <= 3
        )
    if failed_check == "entry-imsa-drain":
        return slot == -1 and boundary == "entry" and progress == zero
    if failed_check in {"entry-wds-drain", "entry-wds-continuity"}:
        return slot == -1 and boundary == "entry" and progress == entry_wds
    base = (
        parsed["slots_completed"], parsed["slots_completed"] + 1,
        1, 0, 0, 0, 0, 3,
    )
    if failed_check == "origin-clock":
        return slot == -1 and boundary == "entry" and progress == (
            0, 1, 1, 0, 0, 0, 0, 3,
        )
    if slot != parsed["slots_completed"]:
        return False
    if failed_check in {"slot-start-clock", "slot-start-deadline"}:
        return boundary == "slot-start" and progress == base
    if failed_check in {
        "registration-send", "registration-response",
        "registration-missing", "registration-nonzero",
    }:
        return False
    if failed_check in {"request-window-rx", "request-window-deadline"}:
        return boundary == "request-window" and progress == base
    if failed_check in {"slot-end-rx", "slot-end-deadline"}:
        return boundary == "slot-end" and progress == base
    if failed_check == "unexpected-response":
        return boundary in {"request-window", "slot-end"} and progress == base
    full = (60, 61, 1, 0, 0, 0, 0, 3)
    if failed_check == "transaction":
        return (
            (boundary == "slot-start" and progress == base)
            or (
                slot == 60 and boundary == "window-end"
                and progress == full
            )
        )
    if failed_check in {
        "cutoff-clock", "cutoff-wds-drain", "cutoff-wds-continuity",
    }:
        return slot == 60 and boundary == "window-end" and progress == full
    if failed_check in {"post-delay-clock", "post-delay-deadline"}:
        return (
            slot == 60 and boundary == "post-delay"
            and progress == (60, 61, 2, 0, 0, 0, 0, 3)
        )
    return False


# @ref LLP 0157#v30-a0-plus46000-accepted-second-same-owner-ims-wds-start-discriminator
# — join the public NAS failure tuple to the tx8 -> tx9 action boundary.
def v30_action_invalid_wds_cursor_reachable(values):
    slot = int(values["slot"])
    boundary = values["boundary"]
    failed_check = values["failed_check"]
    observed = int(values["ims_wds_next_transaction"])
    slot5_post_action = (
        slot == 5
        and boundary == "slot-end"
        and failed_check in {"slot-end-deadline", "transaction"}
    )
    if observed == 8:
        return slot < 5 or (slot == 5 and not slot5_post_action)
    if observed == 9:
        return slot > 5 or slot5_post_action
    return False


def v30_defensive_nas_progress_guard_reachable(values):
    """Project either negated exact-progress guard after owner close."""
    maxima = {
        "action_window_status": 2,
        "nas_requests_sent": 29,
        "nas_responses": 29,
        "nas_transactions_reserved": 25,
        "nas_slots_completed": 7,
        "nas_drain_checkpoints": 15,
        "nas_indications_consumed": 64,
        "nas_legacy_registration_one": 1,
        "nas_next_transaction": 31,
        "owner_closed": 1,
        "ims_wds_drains": 1,
        "imsa_drain_checkpoints": 1,
        "ims_wds_next_transaction": 9,
        "imsa_next_transaction": 3,
    }
    parsed = {
        name: _closed_uint(values.get(name, ""), maximum)
        for name, maximum in maxima.items()
    }
    if any(value is None for value in parsed.values()):
        return False
    common = (
        values.get("reason") == "transaction"
        and values.get("failed_check") == "transaction"
        and parsed["action_window_status"] == 1
        and parsed["owner_closed"] == 1
        and 1 <= parsed["nas_next_transaction"] <= 31
        and parsed["ims_wds_next_transaction"] in {8, 9}
        and parsed["imsa_next_transaction"] == 3
    )
    return common and (
        (
            values.get("slot") == "5"
            and values.get("boundary") == "rx-cutoff"
        )
        or (
            values.get("slot") == "7"
            and values.get("boundary") == "window-end"
        )
    )


def closed_reducer_status(
    value, selected_nas_strategy, selected_liveness_strategy,
    selected_owner_strategy, selected_second_start_strategy,
):
    if CLOSED.fullmatch(value) is None:
        return False
    if (
        selected_nas_strategy not in NAS_TAIL_STRATEGIES
        or selected_liveness_strategy not in IMS_LINK_LIVENESS_STRATEGIES
        or selected_owner_strategy not in NAS_OWNER_LIFETIME_STRATEGIES
        or selected_second_start_strategy
            not in IMS_WDS_SECOND_START_STRATEGIES
    ):
        return False
    tokens = value[:-1].decode("ascii").split(" ")
    code = tokens[5].removeprefix("code=")
    if code not in REDUCER_CODES:
        return False
    fields = []
    seen = set()
    field_values = {}
    for token in tokens[6:]:
        key, separator, field_value = token.partition("=")
        if not separator or key in seen:
            return False
        seen.add(key)
        fields.append(key)
        field_values[key] = field_value
    if {"pre_strategy", "legacy_nas_attempts"} & seen:
        return False
    if code in CODE_ONLY_REDUCER_CODES:
        return not fields
    if not fields:
        return False
    expected = V19_DETAIL_FIELDS.get(code)
    if expected is not None:
        if code == "nas_auto_register_order":
            return (
                tuple(fields) == expected
                and field_values.get("subordinate_code") in (
                    V27_NAS_AUTO_REGISTER_ORDER_ALLOWED.get(
                        field_values.get("checkpoint"), frozenset()
                    )
                )
            )
        if code == "stage0_payload_completion_invalid":
            return (
                tuple(fields) == expected
                and field_values.get("reason") in (
                    V28_STAGE0_PAYLOAD_COMPLETION_ALLOWED.get(
                        field_values.get("checkpoint"), frozenset()
                    )
                )
            )
        if code == "nas_owner_lifetime_invalid":
            return (
                tuple(fields) == expected
                and (
                    field_values.get("boundary"),
                    field_values.get("reason"),
                    field_values.get("failed_check"),
                )
                in V29_NAS_OWNER_LIFETIME_ALLOWED[selected_owner_strategy]
            )
        if code == "ims_wds_second_start_invalid":
            return (
                tuple(fields) == expected
                and (
                    field_values.get("boundary"),
                    field_values.get("reason"),
                    field_values.get("failed_check"),
                    field_values.get("rejection_class"),
                )
                in V36_IMS_WDS_SECOND_START_ALLOWED[
                    selected_second_start_strategy
                ]
            )
        if code == "ims_wds_second_start_order":
            return (
                tuple(fields) == expected
                and field_values.get("subordinate_code") in (
                    V35_IMS_WDS_SECOND_START_ORDER_ALLOWED.get(
                        field_values.get("checkpoint"), frozenset()
                    )
                )
            )
        if code == "nas_auto_register_continuity_order":
            return (
                tuple(fields) == expected
                and field_values.get("failed_check") in (
                    V34_NAS_AUTO_REGISTER_CONTINUITY_ORDER_ALLOWED.get(
                        (
                            field_values.get("checkpoint"),
                            field_values.get("subordinate_code"),
                        ),
                        frozenset(),
                    )
                )
            )
        return (
            tuple(fields) == expected
            and bool(fields)
            and field_values.get("strategy") == (
                selected_liveness_strategy
                if code == "ims_link_liveness_invalid"
                else selected_nas_strategy
            )
            and (
                code != "nas_auto_register_invalid"
                or (
                    v30_defensive_nas_progress_guard_reachable(field_values)
                    or (
                        v23_action_invalid_detail_reachable(field_values)
                        and v30_action_invalid_wds_cursor_reachable(
                            field_values
                        )
                    )
                )
            )
            and (
                code != "cellular_done_invalid"
                or v26_cellular_done_invalid_detail_reachable(field_values)
            )
            and (
                code != "ims_link_liveness_invalid"
                or v26_ims_link_liveness_invalid_detail_reachable(field_values)
            )
            and (
                code != "nas_auto_register_continuity_invalid"
                or v23_continuity_invalid_detail_reachable(field_values)
            )
            and (
                code != "nas_auto_register_readiness_invalid"
                or v23_readiness_invalid_detail_reachable(field_values)
            )
        )
    if code == "imsa_pre_window_invalid":
        entry_imsa_fields = PRE_INVALID_FIELDS + (
            "entry_imsa_drain_failure_class",
            "entry_imsa_indications_consumed",
        )
        wds_fields = PRE_INVALID_FIELDS + PRE_WDS_INVALID_SUFFIX
        if tokens[6] != "strategy=quiet-imsa-rx-60x1s":
            return False
        if tuple(fields) == entry_imsa_fields:
            shape = "entry-imsa"
        elif tuple(fields) == wds_fields:
            shape = "wds"
        elif tuple(fields) == PRE_INVALID_FIELDS:
            shape = "base"
        else:
            return False
        return v23_pre_invalid_detail_reachable(field_values, shape)
    return False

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
    (evidence_root, evidence_root_id, selected_nas_strategy,
     selected_liveness_strategy, selected_owner_strategy,
     selected_second_start_strategy) = sys.argv[1:]
    if (
        selected_nas_strategy not in NAS_TAIL_STRATEGIES
        or selected_liveness_strategy not in IMS_LINK_LIVENESS_STRATEGIES
        or selected_owner_strategy not in NAS_OWNER_LIFETIME_STRATEGIES
        or selected_second_start_strategy
            not in IMS_WDS_SECOND_START_STRATEGIES
    ):
        raise RuntimeError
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
        elif closed_reducer_status(
            status, selected_nas_strategy, selected_liveness_strategy,
            selected_owner_strategy,
            selected_second_start_strategy,
        ):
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
    [[ "$value" =~ ^(0|[1-9][0-9]*)$ ]] ||
        die "summary value is not canonical: $key"
    printf '%s\n' "$value"
}

validate_summary() {
    "${PYTHON_LAUNCH[@]}" - "$EVIDENCE_ROOT/ims-summary.txt" <<'PY'
import re
import sys

expected = (
    "qmi_begin",
    "diagnostic_mode",
    "wds_policy_ready",
    "wds_policy_settings_success",
    "ims_owner_connection_status_request_success",
    "ims_owner_connected_indication_success",
    "ims_owner_immediate_settings_transaction",
    "dfs_policy_success_steps",
    "ims_owner_post_dfs_settings_success",
    "ims_owner_post_dfs_settings_transaction",
    "wms_transport_registration_success",
    "imsa_pre_quiet_strategy",
    "imsa_pre_entry",
    "imsa_pre_slot_records",
    "imsa_pre_terminal",
    "imsa_pre_window_status",
    "imsa_pre_post_delay",
    "imsa_pre_slots_completed",
    "imsa_pre_drain_checkpoints",
    "ims_wds_pre_window_drains",
    "imsa_pre_registration_requests",
    "imsa_pre_response_successes",
    "imsa_pre_registration_present",
    "imsa_pre_registration_nonzero",
    "imsa_pre_transaction_delta",
    "ims_wds_pre_window_transaction_delta",
    "imsa_pre_final_transaction",
    "nas_tail_poll24_strategy",
    "nas_tail_reserve24_strategy",
    "nas_auto_register_prefix_terminal",
    "nas_auto_register_entry",
    "nas_auto_register_slot_records",
    "nas_auto_register_cutoff",
    "nas_auto_register_window_status",
    "nas_auto_register_slots_completed",
    "nas_auto_register_drain_checkpoints",
    "nas_auto_register_entry_wds_drains",
    "nas_auto_register_entry_imsa_drains",
    "nas_auto_register_common_prefix_requests",
    "nas_auto_register_common_prefix_responses",
    "nas_auto_register_action_requests",
    "nas_auto_register_action_responses",
    "nas_tail_transactions_reserved",
    "nas_tail_groups",
    "nas_tail_requests",
    "nas_tail_responses",
    "nas_auto_register_total_requests",
    "nas_auto_register_total_responses",
    "nas_auto_register_indications_consumed",
    "nas_auto_register_owner_closed",
    "nas_auto_register_final_transaction",
    "nas_legacy_registration_one",
    "ims_link_liveness_reserve_rs_strategy",
    "ims_link_liveness_send_rs_strategy",
    "ims_link_liveness_terminal",
    "ims_link_liveness_slot",
    "ims_link_liveness_deadline_met",
    "ims_link_liveness_entry_wds_drains",
    "ims_link_liveness_packets_reserved",
    "ims_link_liveness_packets_sent",
    "ims_link_liveness_send_successes",
    "nas_owner_lifetime_close_at_cutoff_strategy",
    "nas_owner_lifetime_retain_through_continuity_strategy",
    "nas_owner_lifetime_cutoff_terminal",
    "nas_owner_lifetime_deadline_met",
    "nas_owner_lifetime_entry_wds_drains",
    "nas_owner_lifetime_owner_closed_at_cutoff",
    "nas_owner_lifetime_owner_retained_at_cutoff",
    "nas_owner_lifetime_owner_released_after_continuity",
    "nas_owner_lifetime_total_close_calls",
    "ims_wds_second_start_reserve_strategy",
    "ims_wds_second_start_send_strategy",
    "ims_wds_second_start_terminal",
    "ims_wds_second_start_deadline_met",
    "ims_wds_second_start_wds_drains",
    "ims_wds_second_start_transactions_reserved",
    "ims_wds_second_start_requests_sent",
    "ims_wds_second_start_response_successes",
    "ims_wds_second_start_accepted",
    "imsa_final_paired_strategy",
    "imsa_final_quiet_strategy",
    "imsa_final_entry",
    "imsa_final_slot_start_records",
    "imsa_final_slot_post_records",
    "imsa_final_slots_completed",
    "ims_wds_final_window_drains",
    "imsa_final_registration_requests",
    "imsa_final_voice_requests",
    "imsa_final_ready_samples",
    "imsa_final_window_status",
    "imsa_final_completion_code",
    "imsa_final_transaction_delta",
    "imsa_final_terminal",
    "nas_auto_register_continuity_entry",
    "nas_auto_register_continuity_terminal",
    "nas_auto_register_continuity_survived",
    "nas_auto_register_primary_disconnect",
    "nas_auto_register_non_target_semantic",
    "nas_auto_register_continuity_boundary_code",
    "nas_auto_register_continuity_status_code",
    "nas_auto_register_continuity_reconfiguration",
    "nas_auto_register_continuity_wrong_family",
    "nas_auto_register_continuity_recovered",
    "nas_auto_register_continuity_current_connected",
    "nas_auto_register_continuity_cause_shape_code",
    "nas_auto_register_continuity_basic_end_code",
    "nas_auto_register_continuity_verbose_type_code",
    "nas_auto_register_continuity_verbose_end_code",
    "nas_auto_register_continuity_bearer_age_code",
    "nas_auto_register_continuity_final_age_code",
    "nas_auto_register_continuity_final_slots_completed",
    "nas_auto_register_continuity_final_wds_drains",
    "nas_auto_register_readiness_applicable",
    "nas_auto_register_readiness_slot_records",
    "nas_auto_register_readiness_terminal",
    "nas_auto_register_readiness_status",
    "nas_auto_register_readiness_registration_requests",
    "nas_auto_register_readiness_voice_requests",
    "nas_auto_register_readiness_response_successes",
    "nas_auto_register_registration_ready",
    "nas_auto_register_voice_ready_wwan",
    "nas_auto_register_readiness_final_transaction",
    "dfs_socket_query_batches",
    "voice_dial_records",
    "voice_dial_disabled_records",
    "dsd_initial_success",
    "ims_upstream_chain_success",
    "diagnostic_call_path_disabled",
    "qmi_call_done",
    "nas_serving_observation_success",
    "qmi_cellular_done",
    "payload_done",
    "payload_fail_fast",
)
try:
    raw = open(sys.argv[1], "rb").read()
except OSError:
    raise SystemExit(1)
lines = raw.splitlines(keepends=True)
if len(lines) != len(expected):
    raise SystemExit(1)
for key, line in zip(expected, lines):
    match = re.fullmatch(
        (re.escape(key) + r"=(0|[1-9][0-9]*)\n").encode(), line
    )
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
    "post-dfs-wms-transport-registration-query-quiet-pre-no-dial-read-only" ] ||
    die "EXPECTED_EXPERIMENT is invalid"
[ -z "$EXPECTED_NAS_STRATEGY_LEGACY" ] ||
    die "EXPECTED_NAS_STRATEGY is a rejected v22 selector"
[ -z "$EXPECTED_NAS_TAIL_STRATEGY_LEGACY" ] ||
    die "EXPECTED_NAS_TAIL_STRATEGY is a rejected v23-v25 selector"
[ "$EXPECTED_NAS_TAIL_STRATEGY" = reserve-nas-tail-24 ] ||
    die "internal NAS tail strategy changed"
[ -z "$EXPECTED_IMS_LINK_LIVENESS_STRATEGY_LEGACY" ] ||
    die "EXPECTED_IMS_LINK_LIVENESS_STRATEGY is a rejected v26-v28 selector"
[ "$EXPECTED_IMS_LINK_LIVENESS_STRATEGY" = reserve-late-ims-rs-once ] ||
    die "internal IMS-link-liveness strategy changed"
expected_liveness_packets_reserved=1
expected_liveness_packets_sent=0
expected_liveness_send_successes=0
[ -z "$EXPECTED_NAS_OWNER_LIFETIME_STRATEGY_LEGACY" ] ||
    die "EXPECTED_NAS_OWNER_LIFETIME_STRATEGY is a rejected v29 selector"
[ "$EXPECTED_NAS_OWNER_LIFETIME_STRATEGY" = close-nas-owner-at-cutoff ] ||
    die "internal NAS-owner-lifetime strategy changed"
expected_owner_tuple="1:0:1:1:1:1:0:0:1"
[ "$EXPECTED_IMS_WDS_SECOND_START_STRATEGY" = \
        reserve-second-same-owner-ims-wds-start ] ||
    die "IMS-WDS second-Start must remain on the reserve-only control arm"
expected_second_start_tuple="1:0:1:1:2:1:0:0:0"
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
[ "${#admission_lines[@]}" -eq 18 ] || die "diagnostic admission output changed"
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
[ "${admission_lines[5]}" = \
        "cellular_done_invalid_projection=$CELLULAR_DONE_INVALID_PROJECTION" ] ||
    die "diagnostic cellular-done projection admission is malformed"
ADMITTED_CELLULAR_DONE_INVALID_PROJECTION="${admission_lines[5]#*=}"
[ "${admission_lines[6]}" = \
        "ims_link_liveness_projection=$IMS_LINK_LIVENESS_PROJECTION" ] ||
    die "diagnostic admission IMS-link-liveness projection changed"
ADMITTED_IMS_LINK_LIVENESS_PROJECTION="${admission_lines[6]#*=}"
[ "${admission_lines[7]}" = \
        "nas_auto_register_order_projection=$NAS_AUTO_REGISTER_ORDER_PROJECTION" ] ||
    die "diagnostic admission NAS-order projection changed"
ADMITTED_NAS_AUTO_REGISTER_ORDER_PROJECTION="${admission_lines[7]#*=}"
[ "${admission_lines[8]}" = \
        "stage0_payload_completion_projection=$STAGE0_PAYLOAD_COMPLETION_PROJECTION" ] ||
    die "diagnostic admission stage0 payload-completion projection changed"
ADMITTED_STAGE0_PAYLOAD_COMPLETION_PROJECTION="${admission_lines[8]#*=}"
[ "${admission_lines[9]}" = \
        "nas_owner_lifetime_projection=$NAS_OWNER_LIFETIME_PROJECTION" ] ||
    die "diagnostic admission NAS-owner-lifetime projection changed"
ADMITTED_NAS_OWNER_LIFETIME_PROJECTION="${admission_lines[9]#*=}"
[ "${admission_lines[10]}" = \
        "ims_wds_second_start_projection=$IMS_WDS_SECOND_START_PROJECTION" ] ||
    die "diagnostic admission IMS-WDS second-Start projection changed"
ADMITTED_IMS_WDS_SECOND_START_PROJECTION="${admission_lines[10]#*=}"
[ "${admission_lines[11]}" = \
        "ims_wds_second_start_order_projection=$IMS_WDS_SECOND_START_ORDER_PROJECTION" ] ||
    die "diagnostic admission IMS-WDS second-Start order projection changed"
ADMITTED_IMS_WDS_SECOND_START_ORDER_PROJECTION="${admission_lines[11]#*=}"
[ "${admission_lines[12]}" = \
        "post_qmi_wlan0_optional_stat_projection=$POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION" ] ||
    die "diagnostic admission post-QMI wlan0 optional-stat projection changed"
ADMITTED_POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION="${admission_lines[12]#*=}"
[ "${admission_lines[13]}" = \
        "nas_auto_register_continuity_order_projection=$NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION" ] ||
    die "diagnostic admission NAS continuity-order projection changed"
ADMITTED_NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION="${admission_lines[13]#*=}"
[ "${admission_lines[14]}" = \
        "nas_auto_register_voice_gate_state_projection=$NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION" ] ||
    die "diagnostic admission voice-gate-state projection changed"
ADMITTED_NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION="${admission_lines[14]#*=}"
[ "${admission_lines[15]}" = \
        "post_qmi_cellular_failed_wait_tail_projection=$POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION" ] ||
    die "diagnostic admission failed-wait tail projection changed"
ADMITTED_POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION="${admission_lines[15]#*=}"
[ "${admission_lines[16]}" = \
        "ims_wds_second_start_rejection_class_projection=$IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION" ] ||
    die "diagnostic admission second-Start rejection-class projection changed"
ADMITTED_IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION="${admission_lines[16]#*=}"
[ "${admission_lines[17]}" = \
        "wms_transport_registration_projection=$WMS_TRANSPORT_REGISTRATION_PROJECTION" ] ||
    die "diagnostic admission WMS transport-registration projection changed"
ADMITTED_WMS_TRANSPORT_REGISTRATION_PROJECTION="${admission_lines[17]#*=}"
grep -Fqx "diagnostic_experiment=$EXPECTED_EXPERIMENT" "$BUILD_IDENTITY" ||
    die "build identity does not match the selected experiment"
grep -Fqx "nas_tail_strategy=$EXPECTED_NAS_TAIL_STRATEGY" "$BUILD_IDENTITY" ||
    die "build identity does not match the selected NAS-tail strategy"
grep -Fqx \
    "ims_link_liveness_strategy=$EXPECTED_IMS_LINK_LIVENESS_STRATEGY" \
    "$BUILD_IDENTITY" ||
    die "build identity does not match the selected IMS-link-liveness strategy"
grep -Fqx \
    "nas_owner_lifetime_strategy=$EXPECTED_NAS_OWNER_LIFETIME_STRATEGY" \
    "$BUILD_IDENTITY" ||
    die "build identity does not match the selected NAS-owner-lifetime strategy"
grep -Fqx \
    "ims_wds_second_start_strategy=$EXPECTED_IMS_WDS_SECOND_START_STRATEGY" \
    "$BUILD_IDENTITY" ||
    die "build identity does not match the selected IMS-WDS second-Start strategy"
for identity_contract in \
        "target=diagnostic-none" \
        "wms_transport_query_strategy=send-empty-once-post-dfs-pre-imsa" \
        "wms_transport_query_service=5" \
        "wms_transport_query_message=0x004a" \
        "wms_transport_query_request_body_bytes=0" \
        "wms_transport_query_requests_sent=1" \
        "wms_transport_query_owner_retained_through_observation=1" \
        "nas_action_terminal_failure_projection=closed-first-gate-pre-entry-blocker-ims-link-liveness-nas-owner-lifetime-ims-wds-second-start-no-raw-v5" \
        "nas_action_terminal_failure_causal_behavior_delta=0" \
        "nas_action_terminal_failure_report_line_delta=1" \
        "nas_action_terminal_failure_success_report_line_delta=0" \
        "nas_action_terminal_failure_qmi_wire_delta=0" \
        "nas_action_terminal_failure_marker_family=nas-auto-register-cellular-done-invalid-v1" \
        "nas_action_terminal_failure_field_order=cellular-done-invalid-21-field-order-v5" \
        "nas_action_terminal_failure_field_count=21" \
        "nas_action_terminal_failure_emission_cardinality=exactly-one-on-projected-failure-otherwise-zero" \
        "pre_window_entry_blocker_projection=first-blocking-prefix-closed-enum-v1" \
        "pre_window_entry_blocker_field=pre_window_entry_blocker" \
        "pre_window_entry_blocker_field_position=after-failed-gate-v1" \
        "pre_window_entry_blocker_values=not-reached|ims-wds-prefix|dfs-policy-prefix|post-dfs-settings|none" \
        "pre_window_entry_blocker_priority=ims-wds-prefix-then-dfs-policy-prefix-then-post-dfs-settings-v1" \
        "pre_window_entry_blocker_report_field_delta=1" \
        "pre_window_entry_blocker_qmi_wire_delta=0" \
        "pre_window_entry_blocker_schedule_delta=0" \
        "pre_window_entry_blocker_owner_lifetime_delta=0" \
        "pre_window_entry_blocker_raw_retention=none" \
        "producer_behavior_delta_from_v18=1" \
        "qmi_tx_schedule_delta_from_v18=1" \
        "imsa_pre_window_strategy=quiet-imsa-rx-60x1s" \
        "imsa_pre_window_registration_requests=0" \
        "imsa_pre_window_response_successes=0" \
        "imsa_pre_window_final_transaction=3" \
        "nas_action_strategy=$EXPECTED_NAS_TAIL_STRATEGY" \
        "nas_tail_common_role=fixed-reserve-no-send-supporting-schedule-v1" \
        "nas_tail_projection=fixed-reserve-transaction-6-through-30-no-send-v1" \
        "nas_tail_fixed_transaction_6_reserved=1" \
        "nas_tail_fixed_transactions_7_30_reserved=24" \
        "nas_tail_reserved_transaction_count=25" \
        "nas_tail_fixed_request_wire_delta=0" \
        "nas_tail_fixed_response_wire_delta=0" \
        "nas_tail_cursor_delta=0" \
        "nas_tail_schedule_delta=0" \
        "nas_tail_receive_pump_delta=0" \
        "nas_tail_final_qmi_wire_delta=0" \
        "nas_tail_raw_retention=none" \
        "nas_action_requests_sent=0" \
        "nas_action_response_successes=0" \
        "nas_action_transactions_reserved=1" \
        "nas_action_schedule=absolute-monotonic-7x9s-v1" \
        "nas_action_slots=7" \
        "nas_action_slot_ms=9000" \
        "nas_action_request_window_ms=900" \
        "nas_action_rx_cutoff_ms=1000" \
        "nas_action_tail_cutoff_ms=63000" \
        "nas_action_total_continuity_horizon_ms=111000" \
        "nas_action_common_prefix_requests=5" \
        "nas_action_axis_transaction=6" \
        "nas_tail_initial_transaction=7" \
        "nas_tail_final_transaction=30" \
        "nas_action_final_transaction=31" \
        "nas_tail_reserved_tuple_count=24" \
        "nas_tail_reserved_groups=6" \
        "nas_tail_reserved_tuple_order=0x0024-0x004d-0x004f-0x0031-v1" \
        "nas_tail_reserve_response_policy=type2-invalid-v1" \
        "nas_tail_reserve_legacy_registration_one=0" \
        "nas_action_entry_ims_wds_drain_count=1" \
        "nas_action_entry_imsa_drain_count=1" \
        "nas_action_ims_wds_imsa_receive_contract=clean-entry-unread-through-tail-cutoff-v1" \
        "nas_owner_lifetime_second_start_role=fixed-close-at-cutoff-after-second-start-treatment-v1" \
        "nas_owner_lifetime_action_offset_ms=63000" \
        "nas_owner_lifetime_action_deadline_ms=100" \
        "nas_owner_lifetime_entry_wds_drains=1" \
        "nas_owner_lifetime_entry_wds_required_clean=1" \
        "nas_owner_lifetime_explicit_nas_request_delta=0" \
        "nas_owner_lifetime_explicit_nas_response_delta=0" \
        "nas_owner_lifetime_nas_receive_pump_delta=0" \
        "nas_owner_lifetime_nas_transaction_delta=0" \
        "nas_owner_lifetime_ims_link_liveness_packet_delta=0" \
        "nas_owner_lifetime_final_observer_role=fixed-common-primary-endpoint-observer-v1" \
        "nas_owner_lifetime_readiness_role=post-primary-conditional-after-common-owner-release-v1" \
        "nas_owner_lifetime_total_close_call_delta=0" \
        "nas_owner_lifetime_close_boundary_delta=0" \
        "nas_owner_lifetime_status_contract=complete0-infrastructure-invalid1-pretreatment-semantic-loss2-not-attempted3-v1" \
        "nas_owner_lifetime_status_field_position=after-ims-link-liveness-status-v1" \
        "nas_owner_lifetime_second_start_queue_role=fixed-unread-unpumped-private-until-common-cutoff-v1" \
        "nas_owner_lifetime_raw_retention=none" \
        "ims_link_liveness_causal_target=fixed-reserve-no-send-supporting-second-start-schedule-v1" \
        "ims_link_liveness_treatment=packet-reservation-no-send-common-v1" \
        "ims_link_liveness_packet_contract=icmpv6-type133-code0-reserved0-no-options-kernel-checksum-v1" \
        "ims_link_liveness_transport_contract=raw-icmpv6-rmnet-data1-link-local-scoped-ff02-hoplimit255-v1" \
        "ims_link_liveness_prior_rs_contract=ordinary-kernel-link-up-rs-common-not-first-traffic-v1" \
        "ims_link_liveness_source_contract=one-usable-nontentative-link-local-transient-no-retention-v1" \
        "ims_link_liveness_socket_contract=common-raw-icmpv6-preparation-no-send-v1" \
        "ims_link_liveness_checksum_contract=built-kernel-icmpv6-pseudoheader-offset2-v1" \
        "ims_link_liveness_kernel_raw_icmpv6_source_sha256=f792d79c359210913f36838a84bb36b8067830096d37a8e2bbb29c454e7699ce" \
        "ims_link_liveness_kernel_addrconf_source_sha256=07873f2cab9081e0ffe8368367354432d9162e378cbcb5be2037a252f868bb16" \
        "ims_link_liveness_kernel_ipv6_header_source_sha256=669cb9519f49760b7f90b27dd18b2e0de00996badeb4f25c0336b83ee96c1737" \
        "ims_link_liveness_route_contract=scoped-ff02-no-route-mutation-v1" \
        "ims_link_liveness_response_contract=no-application-receive-no-ra-credit-v1" \
        "ims_link_liveness_first_connected_age_ms=110000" \
        "ims_link_liveness_action_origin_offset_min_ms=37000" \
        "ims_link_liveness_action_origin_offset_max_ms=44900" \
        "ims_link_liveness_action_deadline_ms=100" \
        "ims_link_liveness_nas_slot=4" \
        "ims_link_liveness_terminal=1" \
        "ims_link_liveness_deadline_met=1" \
        "ims_link_liveness_entry_wds_drains=1" \
        "ims_link_liveness_packet_submission_delta=0" \
        "ims_link_liveness_qmi_wire_delta=0" \
        "ims_link_liveness_nas_wire_delta=0" \
        "ims_link_liveness_schedule_delta=0" \
        "ims_link_liveness_nas_receive_pump_delta=0" \
        "ims_link_liveness_second_start_role=fixed-common-before-second-start-treatment-v1" \
        "ims_link_liveness_final_observer_role=fixed-common-primary-endpoint-observer-after-second-start-v1" \
        "ims_link_liveness_entry_wds_drain_delta=0" \
        "ims_link_liveness_application_receive_delta=0" \
        "ims_link_liveness_raw_retention=none" \
        "ims_wds_second_start_causal_target=strict-persistent-ims-wds-disconnect-after-action-terminal-through-fixed-final-continuity-v1" \
        "ims_wds_second_start_treatment=accepted-second-same-owner-ims-wds-start-once-v1" \
        "ims_wds_second_start_action_offset_ms=46000" \
        "ims_wds_second_start_send_deadline_ms=100" \
        "ims_wds_second_start_response_window_ms=900" \
        "ims_wds_second_start_action_deadline_ms=1000" \
        "ims_wds_second_start_nas_slot=5" \
        "ims_wds_second_start_entry_wds_drains=1" \
        "ims_wds_second_start_exit_wds_drains=1" \
        "ims_wds_second_start_drains_required_clean=1" \
        "ims_wds_second_start_mux_id=2" \
        "ims_wds_second_start_subscription_id=2" \
        "ims_wds_second_start_ip_family=6" \
        "ims_wds_second_start_message_id=0x0020" \
        "ims_wds_second_start_transaction=8" \
        "ims_wds_second_start_next_transaction=9" \
        "ims_wds_second_start_request_tlv_order=0x19-family6-0x31-profile3gpp1-0x32-profile3gpp2-ff-0x35-call-type1-v1" \
        "ims_wds_second_start_accepted_response_contract=qmi-result0-exact-sole-nonzero-handle-value-discarded-v1" \
        "ims_wds_second_start_no_effect_contract=invalid-not-accepted-v1" \
        "ims_wds_second_start_transition_contract=clean-pre-window-post-wds-no-continuity-transition-v1" \
        "ims_wds_second_start_owner_delta=0" \
        "ims_wds_second_start_new_client_delta=0" \
        "ims_wds_second_start_stop_request_delta=0" \
        "ims_wds_second_start_link_configuration_delta=0" \
        "ims_wds_second_start_nas_request_delta=0" \
        "ims_wds_second_start_imsa_request_delta=0" \
        "ims_wds_second_start_router_solicitation_delta=0" \
        "ims_wds_second_start_explicit_request_delta=1" \
        "ims_wds_second_start_explicit_response_delta=1" \
        "ims_wds_second_start_reservation_delta=-1" \
        "ims_wds_second_start_transaction_delta=0" \
        "ims_wds_second_start_status_contract=complete0-infrastructure-invalid1-semantic-continuity-loss-invalid2-not-attempted3-v1" \
        "ims_wds_second_start_status_field_position=after-nas-owner-lifetime-status-v1" \
        "ims_wds_second_start_raw_retention=none" \
        "ims_wds_second_start_rejection_class_projection=$IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION" \
        "ims_wds_second_start_rejection_class_field_position=after-failed-check-universal-v1" \
        "ims_wds_second_start_rejection_class_raw_retention=none" \
        "continuity_primary_endpoint=persistent-strict-disconnected-after-second-start-terminal-through-final-v1" \
        "continuity_primary_endpoint_boundary_match_required=0" \
        "continuity_event_time=host-consumption-secondary" \
        "nas_continuity_status_contract=survived0-target-disconnected2-non-target3-v1" \
        "ims_final_observation_survival_imsa_status=4" \
        "ims_final_observation_survival_final_window_status=0" \
        "ims_final_observation_target_disconnected_imsa_status=5" \
        "ims_final_observation_target_disconnected_final_window_status=2" \
        "ims_final_observation_non_target_imsa_status=6" \
        "ims_final_observation_non_target_final_window_status=2" \
        "ims_final_observation_strategy=quiet-wds-rx-16x3s" \
        "post_outcome_readiness_only_after_continuity_terminal=1" \
        "post_outcome_readiness_slots=2" \
        "post_outcome_readiness_slot_ms=1000" \
        "post_outcome_readiness_receive_iteration_cap=64" \
        "post_outcome_readiness_initial_imsa_transaction=3" \
        "post_outcome_readiness_final_imsa_transaction=5" \
        "pdc_qms_contract=bootstrap-vs-call-admission-v1" \
        "pdc_target_selector_contract=compile-time-minus1-call-admission-blocked-v1" \
        "runner_child_status_contract=closed-reducer-primary-v3" \
        "runner_launch_receipt_schema=nclear-rung17b-ims-diagnostic-launch-v16" \
        "runner_failure_receipt_schema=nclear-rung17b-ims-diagnostic-failure-v16" \
        "runner_result_receipt_schema=nclear-rung17b-ims-diagnostic-result-v19" \
        "runner_success_summary_field_count=133" \
        "nas_owner_lifetime_receipt_projection=launch-failure-selected-strategy-expected-nine-success-observed-status-nine-v1" \
        "ims_wds_second_start_receipt_projection=launch-failure-selected-strategy-expected-nine-success-observed-status-nine-v1" \
        "payload_done_public_physical_lines=81" \
        "payload_done_private_v18_physical_lines=80" \
        "payload_done_normalization=public-v19-to-private-v18-v1"; do
    grep -Fqx "$identity_contract" "$BUILD_IDENTITY" ||
        die "build identity does not match the closed diagnostic contract"
done
IFS=: read -r expected_owner_close_strategy \
    expected_owner_retain_strategy expected_owner_cutoff_terminal \
    expected_owner_deadline_met expected_owner_entry_wds_drains \
    expected_owner_closed_at_cutoff expected_owner_retained_at_cutoff \
    expected_owner_released_after_continuity expected_owner_total_close_calls \
    <<<"$expected_owner_tuple"
IFS=: read -r expected_second_start_reserve_strategy \
    expected_second_start_send_strategy expected_second_start_terminal \
    expected_second_start_deadline_met expected_second_start_wds_drains \
    expected_second_start_transactions_reserved \
    expected_second_start_requests_sent \
    expected_second_start_response_successes expected_second_start_accepted \
    <<<"$expected_second_start_tuple"
arm_identity="nas_tail_transactions_reserved=25
nas_tail_requests=0
nas_tail_responses=0
nas_total_requests_sent=5
nas_total_responses=5
ims_link_liveness_packets_reserved=$expected_liveness_packets_reserved
ims_link_liveness_packets_sent=$expected_liveness_packets_sent
ims_link_liveness_send_successes=$expected_liveness_send_successes
nas_owner_lifetime_close_at_cutoff_strategy=$expected_owner_close_strategy
nas_owner_lifetime_retain_through_continuity_strategy=$expected_owner_retain_strategy
nas_owner_lifetime_cutoff_terminal=$expected_owner_cutoff_terminal
nas_owner_lifetime_deadline_met=$expected_owner_deadline_met
nas_owner_lifetime_owner_closed_at_cutoff=$expected_owner_closed_at_cutoff
nas_owner_lifetime_owner_retained_at_cutoff=$expected_owner_retained_at_cutoff
nas_owner_lifetime_owner_released_after_continuity=$expected_owner_released_after_continuity
nas_owner_lifetime_total_close_calls=$expected_owner_total_close_calls
ims_wds_second_start_reserve_strategy=$expected_second_start_reserve_strategy
ims_wds_second_start_send_strategy=$expected_second_start_send_strategy
ims_wds_second_start_terminal=$expected_second_start_terminal
ims_wds_second_start_deadline_met=$expected_second_start_deadline_met
ims_wds_second_start_wds_drains=$expected_second_start_wds_drains
ims_wds_second_start_transactions_reserved=$expected_second_start_transactions_reserved
ims_wds_second_start_requests_sent=$expected_second_start_requests_sent
ims_wds_second_start_response_successes=$expected_second_start_response_successes
ims_wds_second_start_accepted=$expected_second_start_accepted"
while IFS= read -r identity_contract; do
    grep -Fqx "$identity_contract" "$BUILD_IDENTITY" ||
        die "build identity NAS cardinality does not match the selected arm"
done <<<"$arm_identity"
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
    echo "schema=nclear-rung17b-ims-diagnostic-launch-v16"
    echo "timestamp_utc=$STAMP"
    echo "serial=$SERIAL"
    echo "usb_port=$USB_PORT"
    echo "product=$PRODUCT"
    echo "model=$MODEL"
    echo "build=$BUILD"
    echo "slot=$SLOT_SUFFIX"
    echo "experiment=$EXPECTED_EXPERIMENT"
    echo "nas_tail_strategy=$EXPECTED_NAS_TAIL_STRATEGY"
    echo "ims_link_liveness_strategy=$EXPECTED_IMS_LINK_LIVENESS_STRATEGY"
    echo "ims_link_liveness_packets_reserved=$expected_liveness_packets_reserved"
    echo "ims_link_liveness_packets_sent=$expected_liveness_packets_sent"
    echo "ims_link_liveness_send_successes=$expected_liveness_send_successes"
    echo "nas_owner_lifetime_strategy=$EXPECTED_NAS_OWNER_LIFETIME_STRATEGY"
    echo "expected_nas_owner_lifetime_close_at_cutoff_strategy=$expected_owner_close_strategy"
    echo "expected_nas_owner_lifetime_retain_through_continuity_strategy=$expected_owner_retain_strategy"
    echo "expected_nas_owner_lifetime_cutoff_terminal=$expected_owner_cutoff_terminal"
    echo "expected_nas_owner_lifetime_deadline_met=$expected_owner_deadline_met"
    echo "expected_nas_owner_lifetime_entry_wds_drains=$expected_owner_entry_wds_drains"
    echo "expected_nas_owner_lifetime_owner_closed_at_cutoff=$expected_owner_closed_at_cutoff"
    echo "expected_nas_owner_lifetime_owner_retained_at_cutoff=$expected_owner_retained_at_cutoff"
    echo "expected_nas_owner_lifetime_owner_released_after_continuity=$expected_owner_released_after_continuity"
    echo "expected_nas_owner_lifetime_total_close_calls=$expected_owner_total_close_calls"
    echo "ims_wds_second_start_strategy=$EXPECTED_IMS_WDS_SECOND_START_STRATEGY"
    echo "expected_ims_wds_second_start_reserve_strategy=$expected_second_start_reserve_strategy"
    echo "expected_ims_wds_second_start_send_strategy=$expected_second_start_send_strategy"
    echo "expected_ims_wds_second_start_terminal=$expected_second_start_terminal"
    echo "expected_ims_wds_second_start_deadline_met=$expected_second_start_deadline_met"
    echo "expected_ims_wds_second_start_wds_drains=$expected_second_start_wds_drains"
    echo "expected_ims_wds_second_start_transactions_reserved=$expected_second_start_transactions_reserved"
    echo "expected_ims_wds_second_start_requests_sent=$expected_second_start_requests_sent"
    echo "expected_ims_wds_second_start_response_successes=$expected_second_start_response_successes"
    echo "expected_ims_wds_second_start_accepted=$expected_second_start_accepted"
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
    "$EXPECTED_NAS_TAIL_STRATEGY" "$EXPECTED_IMS_LINK_LIVENESS_STRATEGY" \
    "$EXPECTED_NAS_OWNER_LIFETIME_STRATEGY" \
    "$EXPECTED_IMS_WDS_SECOND_START_STRATEGY" \
    "$ADMITTED_HOST_REDUCTION_CONTRACT" \
    "$ADMITTED_CELLULAR_DONE_INVALID_PROJECTION" \
    "$ADMITTED_IMS_LINK_LIVENESS_PROJECTION" \
    "$ADMITTED_NAS_AUTO_REGISTER_ORDER_PROJECTION" \
    "$ADMITTED_STAGE0_PAYLOAD_COMPLETION_PROJECTION" \
    "$ADMITTED_NAS_OWNER_LIFETIME_PROJECTION" \
    "$ADMITTED_IMS_WDS_SECOND_START_PROJECTION" \
    "$ADMITTED_IMS_WDS_SECOND_START_ORDER_PROJECTION" \
    "$ADMITTED_POST_QMI_WLAN0_OPTIONAL_STAT_PROJECTION" \
    "$ADMITTED_NAS_AUTO_REGISTER_CONTINUITY_ORDER_PROJECTION" \
    "$ADMITTED_NAS_AUTO_REGISTER_VOICE_GATE_STATE_PROJECTION" \
    "$ADMITTED_POST_QMI_CELLULAR_FAILED_WAIT_TAIL_PROJECTION" \
    "$ADMITTED_IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION" \
    "$ADMITTED_WMS_TRANSPORT_REGISTRATION_PROJECTION" \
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
    if returned_transport_matches; then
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

settings_count="$(summary_value wds_policy_settings_success)"
post_dfs_settings_count="$(summary_value ims_owner_post_dfs_settings_success)"
status_request_count="$(summary_value ims_owner_connection_status_request_success)"
connected_indication_count="$(summary_value ims_owner_connected_indication_success)"
immediate_settings_transaction="$(summary_value ims_owner_immediate_settings_transaction)"
post_dfs_settings_transaction="$(summary_value ims_owner_post_dfs_settings_transaction)"
wms_transport_registration_success="$(summary_value wms_transport_registration_success)"
[ "$settings_count:$post_dfs_settings_count:$status_request_count:$connected_indication_count:$immediate_settings_transaction:$post_dfs_settings_transaction:$wms_transport_registration_success" = \
        "0:1:0:1:0:7:1" ] ||
    die "observed IMS-owner/WMS transaction schedule does not match v37"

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
[ "$pre_quiet_strategy:$pre_entry:$pre_slot_records:$pre_terminal:$pre_window_status:$pre_post_delay:$pre_slots_completed:$pre_drain_checkpoints:$pre_wds_drains:$pre_registration_requests:$pre_response_successes:$pre_registration_present:$pre_registration_nonzero:$pre_transaction_delta:$pre_wds_transaction_delta:$pre_final_transaction:$dfs_batches" = \
        "1:1:60:1:0:1:60:61:2:0:0:0:0:0:0:3:0" ] ||
    die "fixed quiet PRE is not exact"

nas_tail_poll24_strategy="$(summary_value nas_tail_poll24_strategy)"
nas_tail_reserve24_strategy="$(summary_value nas_tail_reserve24_strategy)"
nas_prefix_terminal="$(summary_value nas_auto_register_prefix_terminal)"
nas_entry="$(summary_value nas_auto_register_entry)"
nas_slot_records="$(summary_value nas_auto_register_slot_records)"
nas_cutoff="$(summary_value nas_auto_register_cutoff)"
nas_window_status="$(summary_value nas_auto_register_window_status)"
nas_slots_completed="$(summary_value nas_auto_register_slots_completed)"
nas_drain_checkpoints="$(summary_value nas_auto_register_drain_checkpoints)"
nas_entry_wds_drains="$(summary_value nas_auto_register_entry_wds_drains)"
nas_entry_imsa_drains="$(summary_value nas_auto_register_entry_imsa_drains)"
nas_prefix_requests="$(summary_value nas_auto_register_common_prefix_requests)"
nas_prefix_responses="$(summary_value nas_auto_register_common_prefix_responses)"
nas_action_requests="$(summary_value nas_auto_register_action_requests)"
nas_action_responses="$(summary_value nas_auto_register_action_responses)"
nas_tail_transactions_reserved="$(summary_value nas_tail_transactions_reserved)"
nas_tail_groups="$(summary_value nas_tail_groups)"
nas_tail_requests="$(summary_value nas_tail_requests)"
nas_tail_responses="$(summary_value nas_tail_responses)"
nas_total_requests="$(summary_value nas_auto_register_total_requests)"
nas_total_responses="$(summary_value nas_auto_register_total_responses)"
nas_indications="$(summary_value nas_auto_register_indications_consumed)"
nas_owner_closed="$(summary_value nas_auto_register_owner_closed)"
nas_final_transaction="$(summary_value nas_auto_register_final_transaction)"
nas_legacy_registration_one="$(summary_value nas_legacy_registration_one)"
nas_serving_observation_success="$(summary_value nas_serving_observation_success)"
[ "$nas_prefix_terminal:$nas_entry:$nas_slot_records:$nas_cutoff:$nas_window_status:$nas_slots_completed:$nas_drain_checkpoints:$nas_entry_wds_drains:$nas_entry_imsa_drains:$nas_prefix_requests:$nas_prefix_responses:$nas_tail_groups:$nas_final_transaction:$nas_serving_observation_success" = \
        "1:1:7:1:0:7:15:1:1:5:5:6:31:1" ] ||
    die "common NAS action schedule is not exact"
[ "$nas_indications" -le 64 ] ||
    die "NAS indication projection exceeds its receive cap"
[ "$EXPECTED_NAS_TAIL_STRATEGY:$nas_tail_poll24_strategy:$nas_tail_reserve24_strategy:$nas_action_requests:$nas_action_responses:$nas_tail_transactions_reserved:$nas_tail_requests:$nas_tail_responses:$nas_total_requests:$nas_total_responses:$nas_legacy_registration_one" = \
        "reserve-nas-tail-24:0:1:0:0:25:0:0:5:5:0" ] ||
    die "fixed reserve-only NAS schedule does not match admission"
case "$nas_legacy_registration_one" in
    0) nas_legacy_registration_boolean=false ;;
    1) nas_legacy_registration_boolean=true ;;
    *) die "legacy NAS registration is outside its closed boolean domain" ;;
esac

liveness_reserve_strategy="$(summary_value ims_link_liveness_reserve_rs_strategy)"
liveness_send_strategy="$(summary_value ims_link_liveness_send_rs_strategy)"
liveness_terminal="$(summary_value ims_link_liveness_terminal)"
liveness_slot="$(summary_value ims_link_liveness_slot)"
liveness_deadline_met="$(summary_value ims_link_liveness_deadline_met)"
liveness_entry_wds_drains="$(summary_value ims_link_liveness_entry_wds_drains)"
liveness_packets_reserved="$(summary_value ims_link_liveness_packets_reserved)"
liveness_packets_sent="$(summary_value ims_link_liveness_packets_sent)"
liveness_send_successes="$(summary_value ims_link_liveness_send_successes)"
[ "$liveness_terminal:$liveness_slot:$liveness_deadline_met:$liveness_entry_wds_drains" = \
        "1:4:1:1" ] ||
    die "IMS-link-liveness terminal schedule is not exact"
[ "$EXPECTED_IMS_LINK_LIVENESS_STRATEGY:$liveness_reserve_strategy:$liveness_send_strategy:$liveness_packets_reserved:$liveness_packets_sent:$liveness_send_successes" = \
        "reserve-late-ims-rs-once:1:0:1:0:0" ] ||
    die "fixed IMS-link-liveness cardinality does not match admission"

owner_close_strategy="$(summary_value nas_owner_lifetime_close_at_cutoff_strategy)"
owner_retain_strategy="$(summary_value nas_owner_lifetime_retain_through_continuity_strategy)"
owner_cutoff_terminal="$(summary_value nas_owner_lifetime_cutoff_terminal)"
owner_deadline_met="$(summary_value nas_owner_lifetime_deadline_met)"
owner_entry_wds_drains="$(summary_value nas_owner_lifetime_entry_wds_drains)"
owner_closed_at_cutoff="$(summary_value nas_owner_lifetime_owner_closed_at_cutoff)"
owner_retained_at_cutoff="$(summary_value nas_owner_lifetime_owner_retained_at_cutoff)"
owner_released_after_continuity="$(summary_value nas_owner_lifetime_owner_released_after_continuity)"
owner_total_close_calls="$(summary_value nas_owner_lifetime_total_close_calls)"
[ "$owner_close_strategy:$owner_retain_strategy:$owner_cutoff_terminal:$owner_deadline_met:$owner_entry_wds_drains:$owner_closed_at_cutoff:$owner_retained_at_cutoff:$owner_released_after_continuity:$owner_total_close_calls" = \
        "$expected_owner_tuple" ] ||
    die "NAS-owner-lifetime projection does not match admission"
[ "$nas_owner_closed" = "$owner_closed_at_cutoff" ] ||
    die "NAS cutoff owner state does not match owner-lifetime projection"

second_start_reserve_strategy="$(summary_value ims_wds_second_start_reserve_strategy)"
second_start_send_strategy="$(summary_value ims_wds_second_start_send_strategy)"
second_start_terminal="$(summary_value ims_wds_second_start_terminal)"
second_start_deadline_met="$(summary_value ims_wds_second_start_deadline_met)"
second_start_wds_drains="$(summary_value ims_wds_second_start_wds_drains)"
second_start_transactions_reserved="$(summary_value ims_wds_second_start_transactions_reserved)"
second_start_requests_sent="$(summary_value ims_wds_second_start_requests_sent)"
second_start_response_successes="$(summary_value ims_wds_second_start_response_successes)"
second_start_accepted="$(summary_value ims_wds_second_start_accepted)"
[ "$second_start_reserve_strategy:$second_start_send_strategy:$second_start_terminal:$second_start_deadline_met:$second_start_wds_drains:$second_start_transactions_reserved:$second_start_requests_sent:$second_start_response_successes:$second_start_accepted" = \
        "$expected_second_start_tuple" ] ||
    die "IMS-WDS second-Start projection does not match admission"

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

continuity_entry="$(summary_value nas_auto_register_continuity_entry)"
continuity_terminal="$(summary_value nas_auto_register_continuity_terminal)"
continuity_survived="$(summary_value nas_auto_register_continuity_survived)"
primary_disconnect="$(summary_value nas_auto_register_primary_disconnect)"
non_target_semantic="$(summary_value nas_auto_register_non_target_semantic)"
continuity_boundary_code="$(summary_value nas_auto_register_continuity_boundary_code)"
continuity_status_code="$(summary_value nas_auto_register_continuity_status_code)"
continuity_reconfiguration="$(summary_value nas_auto_register_continuity_reconfiguration)"
continuity_wrong_family="$(summary_value nas_auto_register_continuity_wrong_family)"
continuity_recovered="$(summary_value nas_auto_register_continuity_recovered)"
continuity_current_connected="$(summary_value nas_auto_register_continuity_current_connected)"
continuity_cause_shape_code="$(summary_value nas_auto_register_continuity_cause_shape_code)"
continuity_basic_end_code="$(summary_value nas_auto_register_continuity_basic_end_code)"
continuity_verbose_type_code="$(summary_value nas_auto_register_continuity_verbose_type_code)"
continuity_verbose_end_code="$(summary_value nas_auto_register_continuity_verbose_end_code)"
continuity_bearer_age_code="$(summary_value nas_auto_register_continuity_bearer_age_code)"
continuity_final_age_code="$(summary_value nas_auto_register_continuity_final_age_code)"
continuity_final_slots="$(summary_value nas_auto_register_continuity_final_slots_completed)"
continuity_final_drains="$(summary_value nas_auto_register_continuity_final_wds_drains)"
[ "$continuity_entry:$continuity_terminal" = "1:1" ] ||
    die "continuity endpoint is not sealed"
[ $((continuity_survived + primary_disconnect + non_target_semantic)) -eq 1 ] ||
    die "continuity outcome is not one-hot"
[ "$continuity_boundary_code" -ge 1 ] && [ "$continuity_boundary_code" -le 4 ] &&
    [ "$continuity_status_code" -le 7 ] &&
    [ "$continuity_cause_shape_code" -le 3 ] &&
    [ "$continuity_basic_end_code" -le 5 ] &&
    [ "$continuity_verbose_type_code" -le 8 ] &&
    [ "$continuity_verbose_end_code" -le 15 ] &&
    [ "$continuity_bearer_age_code" -le 25 ] &&
    [ "$continuity_final_age_code" -le 17 ] &&
    [ "$continuity_final_slots" -le 16 ] &&
    [ "$continuity_final_drains" -le 33 ] ||
    die "continuity closed projection is outside its domain"
for bit in "$continuity_reconfiguration" "$continuity_wrong_family" \
        "$continuity_recovered" "$continuity_current_connected"; do
    [ "$bit" -le 1 ] || die "continuity flag is outside its closed domain"
done
[ "$paired_strategy:$quiet_strategy:$final_registration_requests:$final_voice_requests:$final_ready_samples:$final_transaction_delta" = \
        "0:1:0:0:0:0" ] ||
    die "fixed quiet final observation changed"
[ "$final_slots:$final_wds_drains" = \
        "$continuity_final_slots:$continuity_final_drains" ] ||
    die "final progress and continuity projection disagree"

readiness_applicable="$(summary_value nas_auto_register_readiness_applicable)"
readiness_slot_records="$(summary_value nas_auto_register_readiness_slot_records)"
readiness_terminal="$(summary_value nas_auto_register_readiness_terminal)"
readiness_status="$(summary_value nas_auto_register_readiness_status)"
readiness_registration_requests="$(summary_value nas_auto_register_readiness_registration_requests)"
readiness_voice_requests="$(summary_value nas_auto_register_readiness_voice_requests)"
readiness_responses="$(summary_value nas_auto_register_readiness_response_successes)"
registration_ready="$(summary_value nas_auto_register_registration_ready)"
voice_ready_wwan="$(summary_value nas_auto_register_voice_ready_wwan)"
readiness_final_transaction="$(summary_value nas_auto_register_readiness_final_transaction)"

case "$continuity_survived:$primary_disconnect:$non_target_semantic" in
    1:0:0)
        [ "$continuity_boundary_code:$continuity_status_code:$continuity_reconfiguration:$continuity_wrong_family:$continuity_recovered:$continuity_current_connected:$continuity_cause_shape_code:$continuity_basic_end_code:$continuity_verbose_type_code:$continuity_verbose_end_code:$continuity_bearer_age_code:$continuity_final_age_code:$continuity_final_slots:$continuity_final_drains" = \
                "4:1:0:0:0:1:0:0:0:0:0:0:16:33" ] &&
            [ "$final_entry:$final_slot_starts:$final_slot_posts:$final_window_status:$final_completion_code:$final_terminal" = \
                "1:16:16:0:4:1" ] &&
            [ "$readiness_applicable:$readiness_slot_records:$readiness_terminal:$readiness_status:$readiness_registration_requests:$readiness_voice_requests:$readiness_responses:$readiness_final_transaction" = \
                "1:2:1:0:1:1:2:5" ] ||
            die "survival/readiness outcome is not exact"
        case "$registration_ready:$voice_ready_wwan" in
            0:0|0:1|1:0|1:1) ;;
            *) die "post-outcome readiness is outside its boolean domain" ;;
        esac
        result="continuity-survived"
        ;;
    0:1:0)
        [ "$continuity_status_code:$continuity_reconfiguration:$continuity_wrong_family:$continuity_recovered:$continuity_current_connected" = \
                "3:0:0:0:0" ] &&
            [ "$final_window_status:$final_completion_code:$final_terminal" = "2:5:0" ] &&
            [ "$readiness_applicable:$readiness_slot_records:$readiness_terminal:$readiness_status:$readiness_registration_requests:$readiness_voice_requests:$readiness_responses:$registration_ready:$voice_ready_wwan:$readiness_final_transaction" = \
                "0:0:0:2:0:0:0:0:0:3" ] ||
            die "primary disconnect outcome is not exact"
        result="primary-disconnect-observed"
        ;;
    0:0:1)
        [ "$final_window_status:$final_completion_code:$final_terminal" = "2:6:0" ] &&
            [ "$readiness_applicable:$readiness_slot_records:$readiness_terminal:$readiness_status:$readiness_registration_requests:$readiness_voice_requests:$readiness_responses:$registration_ready:$voice_ready_wwan:$readiness_final_transaction" = \
                "0:0:0:2:0:0:0:0:0:3" ] ||
            die "non-target semantic outcome is not exact"
        result="non-target-semantic-observed"
        ;;
    *) die "continuity outcome is unreachable" ;;
esac

case "$registration_ready" in
    0) registration_ready_boolean=false ;;
    1) registration_ready_boolean=true ;;
esac
case "$voice_ready_wwan" in
    0) voice_ready_wwan_boolean=false ;;
    1) voice_ready_wwan_boolean=true ;;
esac

# This is the last device observation before committing a success result.
# Cleanup repeats the proof on every pre-commit failure, but no failure
# publication is allowed to follow the durable success pointer below.
stock_identity_matches || die "final exact-stock identity was not proved"

# The commit window is short and non-device-mutating.  Defer termination so a
# signal cannot split durable success from the EXIT cleanup state machine.
trap '' INT TERM HUP

{
    echo "schema=nclear-rung17b-ims-diagnostic-result-v19"
    echo "result=$result"
    echo "experiment=$EXPECTED_EXPERIMENT"
    echo "nas_tail_strategy=$EXPECTED_NAS_TAIL_STRATEGY"
    echo "ims_link_liveness_strategy=$EXPECTED_IMS_LINK_LIVENESS_STRATEGY"
    echo "nas_owner_lifetime_strategy=$EXPECTED_NAS_OWNER_LIFETIME_STRATEGY"
    echo "ims_wds_second_start_strategy=$EXPECTED_IMS_WDS_SECOND_START_STRATEGY"
    echo "call_placed=false"
    echo "credit=false"
    echo "target=diagnostic-none"
    echo "causal_target=strict-persistent-ims-wds-disconnect-after-action-terminal-through-fixed-final-continuity-v1"
    echo "causal_projection=$IMS_WDS_SECOND_START_PROJECTION"
    echo "primary_endpoint=persistent-strict-disconnected-after-second-start-terminal-through-final-v1"
    echo "admission_sha256=$admission_sha"
    echo "image_sha256=$image_sha_before"
    echo "build_identity_sha256=$build_identity_sha"
    echo "runner_sha256=$runner_sha"
    echo "reducer_sha256=$reducer_sha"
    echo "nas_action_requests=$nas_action_requests"
    echo "nas_action_responses=$nas_action_responses"
    echo "nas_tail_transactions_reserved=$nas_tail_transactions_reserved"
    echo "nas_total_requests=$nas_total_requests"
    echo "nas_total_responses=$nas_total_responses"
    echo "nas_tail_groups=$nas_tail_groups"
    echo "nas_tail_requests=$nas_tail_requests"
    echo "nas_tail_responses=$nas_tail_responses"
    echo "nas_drain_checkpoints=$nas_drain_checkpoints"
    echo "nas_owner_closed=$nas_owner_closed"
    echo "nas_final_transaction=$nas_final_transaction"
    echo "nas_legacy_registration_one=$nas_legacy_registration_boolean"
    echo "ims_link_liveness_terminal=$liveness_terminal"
    echo "ims_link_liveness_slot=$liveness_slot"
    echo "ims_link_liveness_deadline_met=$liveness_deadline_met"
    echo "ims_link_liveness_entry_wds_drains=$liveness_entry_wds_drains"
    echo "ims_link_liveness_packets_reserved=$liveness_packets_reserved"
    echo "ims_link_liveness_packets_sent=$liveness_packets_sent"
    echo "ims_link_liveness_send_successes=$liveness_send_successes"
    echo "nas_owner_lifetime_status=0"
    echo "nas_owner_lifetime_close_at_cutoff_strategy=$owner_close_strategy"
    echo "nas_owner_lifetime_retain_through_continuity_strategy=$owner_retain_strategy"
    echo "nas_owner_lifetime_cutoff_terminal=$owner_cutoff_terminal"
    echo "nas_owner_lifetime_deadline_met=$owner_deadline_met"
    echo "nas_owner_lifetime_entry_wds_drains=$owner_entry_wds_drains"
    echo "nas_owner_lifetime_owner_closed_at_cutoff=$owner_closed_at_cutoff"
    echo "nas_owner_lifetime_owner_retained_at_cutoff=$owner_retained_at_cutoff"
    echo "nas_owner_lifetime_owner_released_after_continuity=$owner_released_after_continuity"
    echo "nas_owner_lifetime_total_close_calls=$owner_total_close_calls"
    echo "ims_wds_second_start_status=0"
    echo "ims_wds_second_start_reserve_strategy=$second_start_reserve_strategy"
    echo "ims_wds_second_start_send_strategy=$second_start_send_strategy"
    echo "ims_wds_second_start_terminal=$second_start_terminal"
    echo "ims_wds_second_start_deadline_met=$second_start_deadline_met"
    echo "ims_wds_second_start_wds_drains=$second_start_wds_drains"
    echo "ims_wds_second_start_transactions_reserved=$second_start_transactions_reserved"
    echo "ims_wds_second_start_requests_sent=$second_start_requests_sent"
    echo "ims_wds_second_start_response_successes=$second_start_response_successes"
    echo "ims_wds_second_start_accepted=$second_start_accepted"
    echo "continuity_survived=$continuity_survived"
    echo "primary_disconnect=$primary_disconnect"
    echo "non_target_semantic=$non_target_semantic"
    echo "continuity_boundary_code=$continuity_boundary_code"
    echo "continuity_status_code=$continuity_status_code"
    echo "continuity_reconfiguration=$continuity_reconfiguration"
    echo "continuity_wrong_family=$continuity_wrong_family"
    echo "continuity_recovered=$continuity_recovered"
    echo "continuity_current_connected=$continuity_current_connected"
    echo "continuity_cause_shape_code=$continuity_cause_shape_code"
    echo "continuity_basic_end_code=$continuity_basic_end_code"
    echo "continuity_verbose_type_code=$continuity_verbose_type_code"
    echo "continuity_verbose_end_code=$continuity_verbose_end_code"
    echo "continuity_bearer_age_code=$continuity_bearer_age_code"
    echo "continuity_final_age_code=$continuity_final_age_code"
    echo "continuity_final_slots_completed=$continuity_final_slots"
    echo "continuity_final_wds_drains=$continuity_final_drains"
    echo "readiness_applicable=$readiness_applicable"
    echo "registration_ready=$registration_ready_boolean"
    echo "voice_ready_wwan=$voice_ready_wwan_boolean"
    echo "readiness_final_transaction=$readiness_final_transaction"
    echo "imsa_pre_window_status=$pre_window_status"
    echo "imsa_pre_slots_completed=$pre_slots_completed"
    echo "imsa_pre_drain_checkpoints=$pre_drain_checkpoints"
    echo "ims_wds_pre_window_drains=$pre_wds_drains"
    echo "imsa_pre_final_transaction=$pre_final_transaction"
    echo "ims_final_window_status=$final_window_status"
    echo "imsa_final_completion_code=$final_completion_code"
    echo "imsa_final_slots_completed=$final_slots"
    echo "ims_wds_final_window_drains=$final_wds_drains"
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
