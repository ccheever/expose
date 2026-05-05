#!/bin/bash
# Expose OS - read-only P-MUSTANG lane status checker
# @ref LLP 0134#p-mustang - Porcelain's next phone action is the source-backed 018 diagnostic, gated by operator/claims.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/check-p-mustang-lane-status.sh [--status-file PATH] [--check-device]

Runs read-only/dry-run P-MUSTANG gate checks and writes a key=value status file.
This script does not flash, reboot, or start a phone probe.

Options:
  --status-file PATH   Write status to PATH.
  --check-device       Include serial-pinned read-only P-MUSTANG stock check.
  -h, --help           Show this help.

Environment:
  EXPECTED_SERIAL      Defaults to P-MUSTANG serial 58160DLCQ001ZL.
  EXPOSE_BUILD_ROOT    Defaults to $HOME/expose-build.
  BOARD_FILE           Defaults to docs/d6-fleet/board.md.
  LOCK_ROOT            Defaults to $HOME/.expose/d6-fleet/locks.
  P_GREEN_SUPERVISOR_PROGRESS
                       Optional P-GREEN supervisor progress file.
  P_GREEN_SUPERVISOR_SUMMARY
                       Optional P-GREEN supervisor summary file.
  P_GREEN_SUPERVISOR_MAX_AGE_SECONDS
                       Defaults to 900. Stale progress changes lane status.
  P_GREEN_MAX77759_REVIEW_LOG
                       Optional P-GREEN MAX77759 handoff review output. When
                       unset, the intake checker may use its committed
                       P-MUSTANG review-gate fallback.
  P_GREEN_MODULE_BIND_AUDIT_018_SUMMARY
                       Optional P-GREEN 018 summary to read passively. When
                       unset, the checker uses latest only if it has a review,
                       otherwise it falls back to the newest reviewed 018 run.
  P_GREEN_MODULE_BIND_AUDIT_018_REVIEW_LOG
                       Optional P-GREEN 018 review log to classify passively.
                       Defaults to review.txt next to the selected Green 018
                       summary.
  P_GREEN_MODULE_BIND_AUDIT_018_STALE_SECONDS
                       Age threshold for flagging the latest Green 018 summary
                       as stale. Defaults to 900.
  P_MUSTANG_MODULE_BIND_AUDIT_018_SUMMARY
                       Optional P-MUSTANG 018 summary to read. When unset, a
                       newer local attended-wrapper summary is preferred over
                       the local raw summary because Mac-side 018 dry-runs run
                       the raw checker on build-machine.
  P_MUSTANG_018_BUILD_MACHINE_WAKEUP_WRAPPER_SUMMARY
                       Optional local build-machine wake-up packet wrapper
                       summary to freshness-check. Defaults to the latest Mac
                       mirror.
  P_MUSTANG_018_AUTHORITATIVE_WAKEUP_PACKET_SUMMARY
                       Optional authoritative build-machine wake-up packet
                       summary fallback. Defaults to the latest build-machine
                       packet under EXPOSE_BUILD_ROOT.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
BOARD_FILE="${BOARD_FILE:-$REPO_ROOT/docs/d6-fleet/board.md}"
LOCK_ROOT="${LOCK_ROOT:-$HOME/.expose/d6-fleet/locks}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
STATUS_ROOT="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-mustang-status"
STATUS_FILE=""
CHECK_DEVICE=no
EXPECTED_SERIAL="${EXPECTED_SERIAL:-58160DLCQ001ZL}"
MUSTANG_018_REQUIRED_BOARD_RESOURCES="operator,powered-hub-keyboard,build-machine-adb-server,build-machine-fastboot,build-machine-usb-p-mustang,pixel-destructive-write"
MUSTANG_018_REQUIRED_LOCK_RESOURCES="build-machine-adb-server,build-machine-fastboot,build-machine-usb-p-mustang,pixel-destructive-write"
MUSTANG_018_ATTENDED_EXECUTE_COMMAND="./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh --execute"
MUSTANG_018_CLAIM_PLAN_COMMAND="./scripts/print-p-mustang-018-claim-plan.sh"
MUSTANG_018_WAKEUP_PACKET_COMMAND="./scripts/prepare-p-mustang-018-wakeup-packet.sh"
MUSTANG_018_BUILD_MACHINE_WAKEUP_PACKET_COMMAND="./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh --sync-remote"
MUSTANG_018_PREFLIGHT_READY_CHECK="mustang_018_attended_preflight_status=READY_FOR_018_ATTENDED_EXECUTE"
D6_CHECKLIST_STATUS_KEYS="lane_identity expose_kernel_active expose_pid1 no_stock_init host_repeatable_boot built_in_display_text keyboard_shell_input rootfs_bundle_review rootfs_write_readback reboot_persistence power_cycle_persistence image_source_partition_recovery_doc non_operator_reproduction evidence_control_transition"
MUSTANG_018_STATUS_SOURCE_REF="${P_MUSTANG_STATUS_SOURCE_REF:-$(git -C "$REPO_ROOT" rev-parse HEAD 2>/dev/null | tr -d '\r' || true)}"
MUSTANG_018_STATUS_SOURCE_REF_STATUS=local_git_head
if [ -n "${P_MUSTANG_STATUS_SOURCE_REF:-}" ]; then
    MUSTANG_018_STATUS_SOURCE_REF_STATUS=env_override
elif [ -z "$MUSTANG_018_STATUS_SOURCE_REF" ]; then
    MUSTANG_018_STATUS_SOURCE_REF=missing
    MUSTANG_018_STATUS_SOURCE_REF_STATUS=missing
fi
GREEN_SUPERVISOR_PROGRESS="${P_GREEN_SUPERVISOR_PROGRESS:-$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-postrestore-supervisor/latest-progress.txt}"
GREEN_SUPERVISOR_SUMMARY="${P_GREEN_SUPERVISOR_SUMMARY:-$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-postrestore-supervisor/latest/summary.txt}"
GREEN_SUPERVISOR_MAX_AGE_SECONDS="${P_GREEN_SUPERVISOR_MAX_AGE_SECONDS:-900}"
GREEN_MAX77759_REVIEW_LOG_EXPLICIT=no
if [ "${P_GREEN_MAX77759_REVIEW_LOG+x}" = x ]; then
    GREEN_MAX77759_REVIEW_LOG_EXPLICIT=yes
fi
GREEN_MAX77759_REVIEW_LOG="${P_GREEN_MAX77759_REVIEW_LOG:-$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-max77759-handoff-runs/latest/review.txt}"
GREEN_MODULE_BIND_AUDIT_018_SUMMARY_EXPLICIT=no
if [ "${P_GREEN_MODULE_BIND_AUDIT_018_SUMMARY+x}" = x ]; then
    GREEN_MODULE_BIND_AUDIT_018_SUMMARY_EXPLICIT=yes
fi
GREEN_MODULE_BIND_AUDIT_018_RUN_ROOT="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-module-bind-audit-018-runs"
GREEN_MODULE_BIND_AUDIT_018_DEFAULT_SUMMARY="$GREEN_MODULE_BIND_AUDIT_018_RUN_ROOT/latest/summary.txt"
GREEN_MODULE_BIND_AUDIT_018_SUMMARY="${P_GREEN_MODULE_BIND_AUDIT_018_SUMMARY:-$GREEN_MODULE_BIND_AUDIT_018_DEFAULT_SUMMARY}"
GREEN_MODULE_BIND_AUDIT_018_REVIEW_LOG="${P_GREEN_MODULE_BIND_AUDIT_018_REVIEW_LOG:-}"
GREEN_MODULE_BIND_AUDIT_018_STALE_SECONDS="${P_GREEN_MODULE_BIND_AUDIT_018_STALE_SECONDS:-900}"
MUSTANG_018_SUMMARY_EXPLICIT=no
if [ "${P_MUSTANG_MODULE_BIND_AUDIT_018_SUMMARY+x}" = x ]; then
    MUSTANG_018_SUMMARY_EXPLICIT=yes
fi
MUSTANG_018_RAW_SUMMARY="${P_MUSTANG_MODULE_BIND_AUDIT_018_SUMMARY:-$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/latest/summary.txt}"
MUSTANG_018_LOCAL_ATTENDED_SUMMARY="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-attended-local/latest/summary.txt"
MUSTANG_018_SUMMARY="$MUSTANG_018_RAW_SUMMARY"
MUSTANG_018_SUMMARY_SOURCE=raw
MUSTANG_018_BUILD_MACHINE_WAKEUP_WRAPPER_SUMMARY_EXPLICIT=no
if [ "${P_MUSTANG_018_BUILD_MACHINE_WAKEUP_WRAPPER_SUMMARY+x}" = x ]; then
    MUSTANG_018_BUILD_MACHINE_WAKEUP_WRAPPER_SUMMARY_EXPLICIT=yes
fi
MUSTANG_018_BUILD_MACHINE_WAKEUP_WRAPPER_SUMMARY="${P_MUSTANG_018_BUILD_MACHINE_WAKEUP_WRAPPER_SUMMARY:-$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets/latest/local-wrapper-summary.txt}"
MUSTANG_018_AUTHORITATIVE_WAKEUP_PACKET_SUMMARY="${P_MUSTANG_018_AUTHORITATIVE_WAKEUP_PACKET_SUMMARY:-$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-mustang-018-wakeup-packets/latest/summary.txt}"

while [ "$#" -gt 0 ]; do
    case "$1" in
        --status-file)
            [ "$#" -ge 2 ] || { echo "ERROR: --status-file requires a path." >&2; exit 2; }
            STATUS_FILE="$2"
            shift 2
            ;;
        --check-device)
            CHECK_DEVICE=yes
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "ERROR: Unknown argument: $1" >&2
            usage
            exit 2
            ;;
    esac
done

case "$GREEN_SUPERVISOR_MAX_AGE_SECONDS" in
    ''|*[!0-9]*)
        echo "ERROR: P_GREEN_SUPERVISOR_MAX_AGE_SECONDS must be a non-negative integer." >&2
        exit 2
        ;;
esac
case "$GREEN_MODULE_BIND_AUDIT_018_STALE_SECONDS" in
    ''|*[!0-9]*)
        echo "ERROR: P_GREEN_MODULE_BIND_AUDIT_018_STALE_SECONDS must be a non-negative integer." >&2
        exit 2
        ;;
esac

if [ -z "$STATUS_FILE" ]; then
    STATUS_FILE="$STATUS_ROOT/p-mustang-status-$STAMP.txt"
fi

STATUS_DIR="$(dirname "$STATUS_FILE")"
LOG_DIR="$STATUS_DIR/logs-$STAMP"
mkdir -p "$LOG_DIR"

summary_value() {
    local key="$1"
    local file="$2"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$file" 2>/dev/null | tr -d '\r'
}

summary_value_or_missing() {
    local value

    value="$(summary_value "$1" "$2")"
    if [ -n "$value" ]; then
        printf '%s\n' "$value"
    else
        printf 'missing\n'
    fi
}

is_uint() {
    case "$1" in
        ''|*[!0-9]*) return 1 ;;
        *) return 0 ;;
    esac
}

file_mtime_epoch() {
    stat -Lc %Y "$1" 2>/dev/null || stat -L -f %m "$1" 2>/dev/null || stat -c %Y "$1" 2>/dev/null || stat -f %m "$1" 2>/dev/null || printf 'missing\n'
}

parse_utc_epoch() {
    local timestamp="$1"

    date -u -d "$timestamp" +%s 2>/dev/null && return 0
    date -u -j -f "%Y-%m-%dT%H:%M:%SZ" "$timestamp" +%s 2>/dev/null && return 0
    return 1
}

board_operator_status() {
    awk -F: '
        $1 == "Operator status" {
            value = substr($0, index($0, ":") + 1)
            gsub(/^[[:space:]]+|[[:space:]]+$/, "", value)
            print value
            exit
        }
    ' "$BOARD_FILE" 2>/dev/null
}

board_claim_lane() {
    local resource="$1"

    awk -F'|' -v resource="$resource" '
        function trim_value(value) {
            gsub(/^[[:space:]]+|[[:space:]]+$/, "", value)
            return value
        }
        trim_value($2) == resource {
            print trim_value($4)
            exit
        }
    ' "$BOARD_FILE" 2>/dev/null
}

board_claim_expires() {
    local resource="$1"

    awk -F'|' -v resource="$resource" '
        function trim_value(value) {
            gsub(/^[[:space:]]+|[[:space:]]+$/, "", value)
            return value
        }
        trim_value($2) == resource {
            print trim_value($6)
            exit
        }
    ' "$BOARD_FILE" 2>/dev/null
}

lock_owner_file() {
    local resource="$1"
    local owner_file

    for owner_file in \
        "$LOCK_ROOT/$resource.lock/owner" \
        "$LOCK_ROOT/$resource.lock/claim.txt" \
        "$LOCK_ROOT/$resource/owner" \
        "$LOCK_ROOT/$resource/claim.txt" \
        "$LOCK_ROOT/$resource.lock" \
        "$LOCK_ROOT/$resource"
    do
        if [ -f "$owner_file" ]; then
            printf '%s\n' "$owner_file"
            return
        fi
    done

    printf '%s\n' "$LOCK_ROOT/$resource.lock/owner"
}

lock_claim_lane() {
    local resource="$1"
    local owner_file
    local lane

    owner_file="$(lock_owner_file "$resource")"
    lane="$(awk -F= '$1 == "lane" { print $2; exit }' "$owner_file" 2>/dev/null | awk '{$1=$1; print}')"
    if [ -n "$lane" ]; then
        printf '%s\n' "$lane"
        return
    fi

    lane="$(awk -F: 'tolower($1) == "lane" { print $2; exit }' "$owner_file" 2>/dev/null | awk '{$1=$1; print}')"
    if [ -n "$lane" ]; then
        printf '%s\n' "$lane"
        return
    fi

    awk -F'|' 'NF >= 2 { print $2; exit }' "$owner_file" 2>/dev/null | awk '{$1=$1; print}'
}

lock_claim_source_ref() {
    local resource="$1"
    local owner_file

    owner_file="$(lock_owner_file "$resource")"
    awk -F= '$1 == "source_ref" { print substr($0, length($1) + 2); exit }' "$owner_file" 2>/dev/null | awk '{$1=$1; print}'
}

lock_claim_expires() {
    local resource="$1"
    local owner_file
    local expires

    owner_file="$(lock_owner_file "$resource")"
    expires="$(awk -F= '$1 == "expires" || $1 == "expires_utc" { print substr($0, length($1) + 2); exit }' "$owner_file" 2>/dev/null | awk '{$1=$1; print}')"
    if [ -n "$expires" ]; then
        printf '%s\n' "$expires"
        return
    fi

    expires="$(awk -F: 'tolower($1) == "expires" || tolower($1) == "expires_utc" { print $2; exit }' "$owner_file" 2>/dev/null | awk '{$1=$1; print}')"
    if [ -n "$expires" ]; then
        printf '%s\n' "$expires"
        return
    fi

    awk -F'|' 'NF >= 5 { print $5; exit }' "$owner_file" 2>/dev/null | awk '{$1=$1; print}'
}

current_board_lane() {
    local value

    if [ ! -f "$BOARD_FILE" ]; then
        printf 'missing\n'
        return
    fi

    value="$(board_claim_lane "$1")"
    printf '%s\n' "${value:-missing}"
}

current_board_expires() {
    local value

    if [ ! -f "$BOARD_FILE" ]; then
        printf 'missing\n'
        return
    fi

    value="$(board_claim_expires "$1")"
    printf '%s\n' "${value:-missing}"
}

current_lock_lane() {
    local owner_file
    local value

    owner_file="$(lock_owner_file "$1")"
    if [ ! -f "$owner_file" ]; then
        printf 'missing\n'
        return
    fi

    value="$(lock_claim_lane "$1")"
    printf '%s\n' "${value:-missing}"
}

current_lock_source_ref() {
    local owner_file
    local value

    owner_file="$(lock_owner_file "$1")"
    if [ ! -f "$owner_file" ]; then
        printf 'missing\n'
        return
    fi

    value="$(lock_claim_source_ref "$1")"
    printf '%s\n' "${value:-missing}"
}

current_lock_expires() {
    local owner_file
    local value

    owner_file="$(lock_owner_file "$1")"
    if [ ! -f "$owner_file" ]; then
        printf 'missing\n'
        return
    fi

    value="$(lock_claim_expires "$1")"
    printf '%s\n' "${value:-missing}"
}

resolved_file() {
    readlink -f "$1" 2>/dev/null || printf '%s\n' "$1"
}

select_green_module_bind_audit_018_summary() {
    local requested="$1"
    local requested_resolved
    local candidate
    local candidate_dir

    requested_resolved="$(resolved_file "$requested")"
    if [ "$GREEN_MODULE_BIND_AUDIT_018_SUMMARY_EXPLICIT" = yes ]; then
        printf 'explicit\t%s\n' "$requested_resolved"
        return
    fi

    if [ -f "$requested_resolved" ] && [ -f "$(dirname "$requested_resolved")/review.txt" ]; then
        printf 'latest_reviewed\t%s\n' "$requested_resolved"
        return
    fi

    if [ -d "$GREEN_MODULE_BIND_AUDIT_018_RUN_ROOT" ]; then
        while IFS= read -r candidate; do
            candidate_dir="$(dirname "$candidate")"
            if [ -f "$candidate_dir/review.txt" ]; then
                printf 'reviewed_summary_fallback\t%s\n' "$(resolved_file "$candidate")"
                return
            fi
        done < <(find "$GREEN_MODULE_BIND_AUDIT_018_RUN_ROOT" -mindepth 2 -maxdepth 2 -type f -name summary.txt 2>/dev/null | sort -r)
    fi

    printf 'latest_unreviewed_or_missing\t%s\n' "$requested_resolved"
}

summary_mtime_epoch() {
    local file="$1"
    local mtime

    if [ ! -f "$file" ]; then
        printf 'missing\n'
        return
    fi

    mtime="$(file_mtime_epoch "$file")"
    if is_uint "$mtime"; then
        printf '%s\n' "$mtime"
    else
        printf 'missing\n'
    fi
}

mustang_018_summary_source_ref_value() {
    local file="$1"
    local value

    value="$(summary_value remote_source_ref "$file")"
    if [ -n "$value" ]; then
        printf '%s\n' "$value"
        return
    fi

    value="$(summary_value previous_wrapper_source_ref "$file")"
    if [ -n "$value" ]; then
        printf '%s\n' "$value"
        return
    fi

    summary_value source_ref "$file"
}

select_mustang_018_summary() {
    local raw_resolved
    local wrapper_resolved
    local raw_mtime
    local wrapper_mtime
    local raw_source_ref
    local wrapper_source_ref

    if [ "$MUSTANG_018_SUMMARY_EXPLICIT" = yes ]; then
        MUSTANG_018_SUMMARY="$MUSTANG_018_RAW_SUMMARY"
        MUSTANG_018_SUMMARY_SOURCE=explicit
        return
    fi

    raw_resolved="$(resolved_file "$MUSTANG_018_RAW_SUMMARY")"
    wrapper_resolved="$(resolved_file "$MUSTANG_018_LOCAL_ATTENDED_SUMMARY")"
    if [ ! -f "$wrapper_resolved" ] \
        || { [ -z "$(summary_value remote_result "$wrapper_resolved")" ] \
            && [ -z "$(summary_value previous_wrapper_result "$wrapper_resolved")" ]; }; then
        MUSTANG_018_SUMMARY="$MUSTANG_018_RAW_SUMMARY"
        MUSTANG_018_SUMMARY_SOURCE=raw
        return
    fi

    raw_source_ref="$(mustang_018_summary_source_ref_value "$raw_resolved")"
    wrapper_source_ref="$(mustang_018_summary_source_ref_value "$wrapper_resolved")"
    if [ "$wrapper_source_ref" = "$MUSTANG_018_STATUS_SOURCE_REF" ] && [ "$raw_source_ref" != "$MUSTANG_018_STATUS_SOURCE_REF" ]; then
        MUSTANG_018_SUMMARY="$MUSTANG_018_LOCAL_ATTENDED_SUMMARY"
        MUSTANG_018_SUMMARY_SOURCE=local_attended_remote_wrapper
        return
    fi
    if [ "$raw_source_ref" = "$MUSTANG_018_STATUS_SOURCE_REF" ] && [ "$wrapper_source_ref" != "$MUSTANG_018_STATUS_SOURCE_REF" ]; then
        MUSTANG_018_SUMMARY="$MUSTANG_018_RAW_SUMMARY"
        MUSTANG_018_SUMMARY_SOURCE=raw
        return
    fi

    raw_mtime="$(summary_mtime_epoch "$raw_resolved")"
    wrapper_mtime="$(summary_mtime_epoch "$wrapper_resolved")"
    if ! is_uint "$raw_mtime" || { is_uint "$wrapper_mtime" && [ "$wrapper_mtime" -ge "$raw_mtime" ]; }; then
        MUSTANG_018_SUMMARY="$MUSTANG_018_LOCAL_ATTENDED_SUMMARY"
        MUSTANG_018_SUMMARY_SOURCE=local_attended_remote_wrapper
    else
        MUSTANG_018_SUMMARY="$MUSTANG_018_RAW_SUMMARY"
        MUSTANG_018_SUMMARY_SOURCE=raw
    fi
}

mustang_018_summary_value_or_missing() {
    local key="$1"
    local value

    value="$(summary_value "remote_$key" "$MUSTANG_018_SUMMARY_RESOLVED")"
    if [ -n "$value" ]; then
        printf '%s\n' "$value"
        return
    fi

    value="$(summary_value "previous_wrapper_$key" "$MUSTANG_018_SUMMARY_RESOLVED")"
    if [ -n "$value" ]; then
        printf '%s\n' "$value"
        return
    fi

    summary_value_or_missing "$key" "$MUSTANG_018_SUMMARY_RESOLVED"
}

append_gap() {
    local gaps="$1"
    local gap="$2"

    if [ -n "$gaps" ]; then
        printf '%s,%s\n' "$gaps" "$gap"
    else
        printf '%s\n' "$gap"
    fi
}

d6_minimum_next_step_from_gap_keys() {
    local gap_keys="$1"
    local old_ifs="$IFS"
    local key
    local builtin_shell_display=no
    local usb_keyboard_input=no
    local rootfs_persistence=no
    local recovery_reproduction=no

    case "$gap_keys" in
        ''|missing|none|skipped)
            printf 'missing\n'
            return
            ;;
    esac

    IFS=,
    for key in $gap_keys; do
        IFS="$old_ifs"
        case "$key" in
            manifest:expose_kernel_active|manifest:expose_pid1|manifest:no_stock_init|manifest:host_repeatable_boot|manifest:built_in_display_text|manifest:expose_kernel_evidence|manifest:expose_pid1_evidence|manifest:no_stock_init_evidence|manifest:host_repeatable_boot_evidence|manifest:display_text_evidence|expose_kernel_active|expose_pid1|no_stock_init|host_repeatable_boot|built_in_display_text|expose_kernel_evidence|expose_pid1_evidence|no_stock_init_evidence|host_repeatable_boot_evidence|display_text_evidence)
                builtin_shell_display=yes
                ;;
            usb_keyboard_candidate|manifest:keyboard_shell_input|manifest:keyboard_shell_input_*|keyboard_shell_input|keyboard_shell_input_*)
                usb_keyboard_input=yes
                ;;
            manifest:rootfs_write_readback*|manifest:reboot_persistence*|manifest:power_cycle_persistence*|rootfs_write_readback*|reboot_persistence*|power_cycle_persistence*)
                rootfs_persistence=yes
                ;;
            manifest:image_source_partition_recovery_doc*|manifest:image_source_partition_recovery_evidence*|manifest:non_operator_reproduction*|manifest:evidence_control_transition*|image_source_partition_recovery_doc*|image_source_partition_recovery_evidence*|non_operator_reproduction*|evidence_control_transition*)
                recovery_reproduction=yes
                ;;
        esac
        IFS=,
    done
    IFS="$old_ifs"

    if [ "$builtin_shell_display" = yes ] || [ "$usb_keyboard_input" = yes ]; then
        printf 'attended_018_module_bind_audit_before_rootfs_persistence\n'
    elif [ "$rootfs_persistence" = yes ]; then
        printf 'rootfs_readback_and_persistence_after_keyboard_positive\n'
    elif [ "$recovery_reproduction" = yes ]; then
        printf 'recovery_reproduction_and_evidence_control_after_d6_run\n'
    else
        printf 'review_remaining_d6_gaps\n'
    fi
}

write_status() {
    printf '%s=%s\n' "$1" "$2" >>"$STATUS_FILE"
}

evaluate_mustang_018_attended_preflight() {
    local board_resources=(
        operator
        powered-hub-keyboard
        build-machine-adb-server
        build-machine-fastboot
        build-machine-usb-p-mustang
        pixel-destructive-write
    )
    local lock_resources=(
        build-machine-adb-server
        build-machine-fastboot
        build-machine-usb-p-mustang
        pixel-destructive-write
    )
    local gap_count=0
    local gaps=""
    local gates_blocked=no
    local operator_blocked=no
    local claims_blocked=no
    local locks_blocked=no
    local now_epoch
    local result
    local gate_gap_count
    local resource
    local lane
    local expires
    local expires_epoch
    local status
    local source_ref
    local expected_source_ref
    local summary_source_ref
    local summary_source_ref_matches
    local expected_source_ref_available=yes

    result="$(summary_value mustang_018_result "$STATUS_FILE")"
    gate_gap_count="$(summary_value mustang_018_gate_gap_count "$STATUS_FILE")"
    expected_source_ref="$(summary_value mustang_018_source_ref "$STATUS_FILE")"
    summary_source_ref="$(summary_value mustang_018_summary_source_ref "$STATUS_FILE")"
    if [ "$result" != DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE ]; then
        gaps="$(append_gap "$gaps" "018_result_${result:-missing}")"
        gap_count=$((gap_count + 1))
        gates_blocked=yes
    fi
    if [ "$gate_gap_count" != 0 ]; then
        gaps="$(append_gap "$gaps" "018_gate_gap_count_${gate_gap_count:-missing}")"
        gap_count=$((gap_count + 1))
        gates_blocked=yes
    fi
    if [ -z "$expected_source_ref" ] || [ "$expected_source_ref" = missing ]; then
        gaps="$(append_gap "$gaps" "018_source_ref_missing")"
        gap_count=$((gap_count + 1))
        gates_blocked=yes
        summary_source_ref_matches=missing
        expected_source_ref_available=no
    elif [ -z "$summary_source_ref" ] || [ "$summary_source_ref" = missing ]; then
        gaps="$(append_gap "$gaps" "018_summary_source_ref_missing")"
        gap_count=$((gap_count + 1))
        gates_blocked=yes
        summary_source_ref_matches=missing
    elif [ "$summary_source_ref" != "$expected_source_ref" ]; then
        gaps="$(append_gap "$gaps" "018_summary_source_ref_mismatch")"
        gap_count=$((gap_count + 1))
        gates_blocked=yes
        summary_source_ref_matches=no
    else
        summary_source_ref_matches=yes
    fi

    case "${BOARD_OPERATOR_STATUS:-missing}" in
        missing|-)
            gaps="$(append_gap "$gaps" operator_status_missing)"
            gap_count=$((gap_count + 1))
            operator_blocked=yes
            ;;
        *unavailable*|*asleep*|*no-attended-runs*)
            gaps="$(append_gap "$gaps" operator_unavailable)"
            gap_count=$((gap_count + 1))
            operator_blocked=yes
            ;;
    esac

    now_epoch="$(date -u +%s)"
    for resource in "${board_resources[@]}"; do
        lane="$(summary_value "mustang_018_board_${resource}_lane" "$STATUS_FILE")"
        expires="$(summary_value "mustang_018_board_${resource}_expires" "$STATUS_FILE")"
        if [ "$lane" != P-MUSTANG ]; then
            gaps="$(append_gap "$gaps" "board_${resource}_lane_${lane:-missing}")"
            gap_count=$((gap_count + 1))
            claims_blocked=yes
        fi
        if [ -z "$expires" ] || [ "$expires" = missing ] || [ "$expires" = "-" ]; then
            gaps="$(append_gap "$gaps" "board_${resource}_expires_missing")"
            gap_count=$((gap_count + 1))
            claims_blocked=yes
        elif ! expires_epoch="$(parse_utc_epoch "$expires")"; then
            gaps="$(append_gap "$gaps" "board_${resource}_expires_unparseable")"
            gap_count=$((gap_count + 1))
            claims_blocked=yes
        elif [ "$expires_epoch" -le "$now_epoch" ]; then
            gaps="$(append_gap "$gaps" "board_${resource}_expired")"
            gap_count=$((gap_count + 1))
            claims_blocked=yes
        fi
    done

    for resource in "${lock_resources[@]}"; do
        lane="$(summary_value "mustang_018_lock_${resource}_lane" "$STATUS_FILE")"
        if [ "$lane" != P-MUSTANG ]; then
            gaps="$(append_gap "$gaps" "lock_${resource}_lane_${lane:-missing}")"
            gap_count=$((gap_count + 1))
            locks_blocked=yes
            continue
        fi

        expires="$(summary_value "mustang_018_lock_${resource}_expires" "$STATUS_FILE")"
        if [ -z "$expires" ] || [ "$expires" = missing ] || [ "$expires" = "-" ]; then
            gaps="$(append_gap "$gaps" "lock_${resource}_expires_missing")"
            gap_count=$((gap_count + 1))
            locks_blocked=yes
        elif ! expires_epoch="$(parse_utc_epoch "$expires")"; then
            gaps="$(append_gap "$gaps" "lock_${resource}_expires_unparseable")"
            gap_count=$((gap_count + 1))
            locks_blocked=yes
        elif [ "$expires_epoch" -le "$now_epoch" ]; then
            gaps="$(append_gap "$gaps" "lock_${resource}_expired")"
            gap_count=$((gap_count + 1))
            locks_blocked=yes
        fi

        source_ref="$(summary_value "mustang_018_lock_${resource}_source_ref" "$STATUS_FILE")"
        if [ "$expected_source_ref_available" != yes ]; then
            locks_blocked=yes
        elif [ -z "$source_ref" ] || [ "$source_ref" = missing ]; then
            gaps="$(append_gap "$gaps" "lock_${resource}_source_ref_missing")"
            gap_count=$((gap_count + 1))
            locks_blocked=yes
        elif [ "$source_ref" != "$expected_source_ref" ]; then
            gaps="$(append_gap "$gaps" "lock_${resource}_source_ref_mismatch")"
            gap_count=$((gap_count + 1))
            locks_blocked=yes
        fi
    done

    if [ "$gap_count" -eq 0 ]; then
        status=READY_FOR_018_ATTENDED_EXECUTE
    elif [ "$operator_blocked" = yes ]; then
        status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING
    elif [ "$gates_blocked" = yes ]; then
        status=BLOCKED_018_GATES
    elif [ "$claims_blocked" = yes ] || [ "$locks_blocked" = yes ]; then
        status=BLOCKED_018_CLAIMS_OR_LOCKS
    else
        status=BLOCKED_018_PREFLIGHT_UNKNOWN
    fi

    write_status mustang_018_summary_source_ref_matches "$summary_source_ref_matches"
    write_status mustang_018_attended_preflight_status "$status"
    write_status mustang_018_attended_preflight_gap_count "$gap_count"
    write_status mustang_018_attended_preflight_gaps "${gaps:-none}"
}

run_capture() {
    local label="$1"
    shift
    local log="$LOG_DIR/$label.log"

    set +e
    "$@" >"$log" 2>&1
    local rc=$?
    set -e
    write_status "${label}_exit_code" "$rc"
    write_status "${label}_log" "$log"
    return 0
}

: >"$STATUS_FILE"
write_status timestamp_utc "$STAMP"
write_status expected_serial "$EXPECTED_SERIAL"
write_status check_device "$CHECK_DEVICE"
write_status status_file "$STATUS_FILE"
write_status log_dir "$LOG_DIR"
write_status board_file "$BOARD_FILE"
write_status lock_root "$LOCK_ROOT"
BOARD_OPERATOR_STATUS="$(board_operator_status)"
write_status board_operator_status "${BOARD_OPERATOR_STATUS:-missing}"

select_mustang_018_summary
MUSTANG_018_SUMMARY_RESOLVED="$(resolved_file "$MUSTANG_018_SUMMARY")"
write_status mustang_018_summary "$MUSTANG_018_SUMMARY_RESOLVED"
write_status mustang_018_summary_source "$MUSTANG_018_SUMMARY_SOURCE"
write_status mustang_018_raw_summary "$(resolved_file "$MUSTANG_018_RAW_SUMMARY")"
write_status mustang_018_local_attended_summary "$(resolved_file "$MUSTANG_018_LOCAL_ATTENDED_SUMMARY")"
if [ -f "$MUSTANG_018_SUMMARY_RESOLVED" ]; then
    write_status mustang_018_result "$(mustang_018_summary_value_or_missing result)"
    write_status mustang_018_gate_gap_count "$(mustang_018_summary_value_or_missing gate_gap_count)"
    write_status mustang_018_probe_init_boot_status "$(mustang_018_summary_value_or_missing probe_init_boot_status)"
    write_status mustang_018_probe_boot_status "$(mustang_018_summary_value_or_missing probe_boot_status)"
    write_status mustang_018_probe_boot_expected_sha256 "$(mustang_018_summary_value_or_missing probe_boot_expected_sha256)"
    write_status mustang_018_probe_boot_actual_sha256 "$(mustang_018_summary_value_or_missing probe_boot_actual_sha256)"
    write_status mustang_018_probe_boot_policy "$(mustang_018_summary_value_or_missing probe_boot_policy)"
    write_status mustang_018_probe_boot_policy_status "$(mustang_018_summary_value_or_missing probe_boot_policy_status)"
    write_status mustang_018_probe_boot_force_usb_comm_capable "$(mustang_018_summary_value_or_missing probe_boot_force_usb_comm_capable)"
    write_status mustang_018_probe_boot_cmdline_append "$(mustang_018_summary_value_or_missing probe_boot_cmdline_append)"
    write_status mustang_018_artifact_sha256s_status "$(mustang_018_summary_value_or_missing artifact_sha256s_status)"
    write_status mustang_018_summary_source_ref "$(mustang_018_summary_value_or_missing source_ref)"
    write_status mustang_018_summary_source_ref_status "$(mustang_018_summary_value_or_missing source_ref_status)"
    write_status mustang_018_source_ref "$MUSTANG_018_STATUS_SOURCE_REF"
    write_status mustang_018_source_ref_status "$MUSTANG_018_STATUS_SOURCE_REF_STATUS"
    write_status mustang_018_board_operator_status "${BOARD_OPERATOR_STATUS:-missing}"
    write_status mustang_018_board_operator_lane "$(current_board_lane operator)"
    write_status mustang_018_board_operator_expires "$(current_board_expires operator)"
    write_status mustang_018_board_powered-hub-keyboard_lane "$(current_board_lane powered-hub-keyboard)"
    write_status mustang_018_board_powered-hub-keyboard_expires "$(current_board_expires powered-hub-keyboard)"
    write_status mustang_018_board_build-machine-adb-server_lane "$(current_board_lane build-machine-adb-server)"
    write_status mustang_018_board_build-machine-adb-server_expires "$(current_board_expires build-machine-adb-server)"
    write_status mustang_018_board_build-machine-fastboot_lane "$(current_board_lane build-machine-fastboot)"
    write_status mustang_018_board_build-machine-fastboot_expires "$(current_board_expires build-machine-fastboot)"
    write_status mustang_018_board_build-machine-usb-p-mustang_lane "$(current_board_lane build-machine-usb-p-mustang)"
    write_status mustang_018_board_build-machine-usb-p-mustang_expires "$(current_board_expires build-machine-usb-p-mustang)"
    write_status mustang_018_board_pixel-destructive-write_lane "$(current_board_lane pixel-destructive-write)"
    write_status mustang_018_board_pixel-destructive-write_expires "$(current_board_expires pixel-destructive-write)"
    write_status mustang_018_lock_build-machine-adb-server_lane "$(current_lock_lane build-machine-adb-server)"
    write_status mustang_018_lock_build-machine-adb-server_source_ref "$(current_lock_source_ref build-machine-adb-server)"
    write_status mustang_018_lock_build-machine-adb-server_expires "$(current_lock_expires build-machine-adb-server)"
    write_status mustang_018_lock_build-machine-adb-server_owner_file "$(lock_owner_file build-machine-adb-server)"
    write_status mustang_018_lock_build-machine-fastboot_lane "$(current_lock_lane build-machine-fastboot)"
    write_status mustang_018_lock_build-machine-fastboot_source_ref "$(current_lock_source_ref build-machine-fastboot)"
    write_status mustang_018_lock_build-machine-fastboot_expires "$(current_lock_expires build-machine-fastboot)"
    write_status mustang_018_lock_build-machine-fastboot_owner_file "$(lock_owner_file build-machine-fastboot)"
    write_status mustang_018_lock_build-machine-usb-p-mustang_lane "$(current_lock_lane build-machine-usb-p-mustang)"
    write_status mustang_018_lock_build-machine-usb-p-mustang_source_ref "$(current_lock_source_ref build-machine-usb-p-mustang)"
    write_status mustang_018_lock_build-machine-usb-p-mustang_expires "$(current_lock_expires build-machine-usb-p-mustang)"
    write_status mustang_018_lock_build-machine-usb-p-mustang_owner_file "$(lock_owner_file build-machine-usb-p-mustang)"
    write_status mustang_018_lock_pixel-destructive-write_lane "$(current_lock_lane pixel-destructive-write)"
    write_status mustang_018_lock_pixel-destructive-write_source_ref "$(current_lock_source_ref pixel-destructive-write)"
    write_status mustang_018_lock_pixel-destructive-write_expires "$(current_lock_expires pixel-destructive-write)"
    write_status mustang_018_lock_pixel-destructive-write_owner_file "$(lock_owner_file pixel-destructive-write)"
else
    write_status mustang_018_result missing
    write_status mustang_018_gate_gap_count missing
    write_status mustang_018_probe_init_boot_status missing
    write_status mustang_018_probe_boot_status missing
    write_status mustang_018_probe_boot_expected_sha256 missing
    write_status mustang_018_probe_boot_actual_sha256 missing
    write_status mustang_018_probe_boot_policy missing
    write_status mustang_018_probe_boot_policy_status missing
    write_status mustang_018_probe_boot_force_usb_comm_capable missing
    write_status mustang_018_probe_boot_cmdline_append missing
    write_status mustang_018_artifact_sha256s_status missing
    write_status mustang_018_summary_source_ref missing
    write_status mustang_018_summary_source_ref_status missing
    write_status mustang_018_source_ref "$MUSTANG_018_STATUS_SOURCE_REF"
    write_status mustang_018_source_ref_status "$MUSTANG_018_STATUS_SOURCE_REF_STATUS"
    write_status mustang_018_board_operator_status "${BOARD_OPERATOR_STATUS:-missing}"
    write_status mustang_018_board_operator_lane "$(current_board_lane operator)"
    write_status mustang_018_board_operator_expires "$(current_board_expires operator)"
    write_status mustang_018_board_powered-hub-keyboard_lane "$(current_board_lane powered-hub-keyboard)"
    write_status mustang_018_board_powered-hub-keyboard_expires "$(current_board_expires powered-hub-keyboard)"
    write_status mustang_018_board_build-machine-adb-server_lane "$(current_board_lane build-machine-adb-server)"
    write_status mustang_018_board_build-machine-adb-server_expires "$(current_board_expires build-machine-adb-server)"
    write_status mustang_018_board_build-machine-fastboot_lane "$(current_board_lane build-machine-fastboot)"
    write_status mustang_018_board_build-machine-fastboot_expires "$(current_board_expires build-machine-fastboot)"
    write_status mustang_018_board_build-machine-usb-p-mustang_lane "$(current_board_lane build-machine-usb-p-mustang)"
    write_status mustang_018_board_build-machine-usb-p-mustang_expires "$(current_board_expires build-machine-usb-p-mustang)"
    write_status mustang_018_board_pixel-destructive-write_lane "$(current_board_lane pixel-destructive-write)"
    write_status mustang_018_board_pixel-destructive-write_expires "$(current_board_expires pixel-destructive-write)"
    write_status mustang_018_lock_build-machine-adb-server_lane "$(current_lock_lane build-machine-adb-server)"
    write_status mustang_018_lock_build-machine-adb-server_source_ref "$(current_lock_source_ref build-machine-adb-server)"
    write_status mustang_018_lock_build-machine-adb-server_expires "$(current_lock_expires build-machine-adb-server)"
    write_status mustang_018_lock_build-machine-adb-server_owner_file "$(lock_owner_file build-machine-adb-server)"
    write_status mustang_018_lock_build-machine-fastboot_lane "$(current_lock_lane build-machine-fastboot)"
    write_status mustang_018_lock_build-machine-fastboot_source_ref "$(current_lock_source_ref build-machine-fastboot)"
    write_status mustang_018_lock_build-machine-fastboot_expires "$(current_lock_expires build-machine-fastboot)"
    write_status mustang_018_lock_build-machine-fastboot_owner_file "$(lock_owner_file build-machine-fastboot)"
    write_status mustang_018_lock_build-machine-usb-p-mustang_lane "$(current_lock_lane build-machine-usb-p-mustang)"
    write_status mustang_018_lock_build-machine-usb-p-mustang_source_ref "$(current_lock_source_ref build-machine-usb-p-mustang)"
    write_status mustang_018_lock_build-machine-usb-p-mustang_expires "$(current_lock_expires build-machine-usb-p-mustang)"
    write_status mustang_018_lock_build-machine-usb-p-mustang_owner_file "$(lock_owner_file build-machine-usb-p-mustang)"
    write_status mustang_018_lock_pixel-destructive-write_lane "$(current_lock_lane pixel-destructive-write)"
    write_status mustang_018_lock_pixel-destructive-write_source_ref "$(current_lock_source_ref pixel-destructive-write)"
    write_status mustang_018_lock_pixel-destructive-write_expires "$(current_lock_expires pixel-destructive-write)"
    write_status mustang_018_lock_pixel-destructive-write_owner_file "$(lock_owner_file pixel-destructive-write)"
fi
evaluate_mustang_018_attended_preflight
write_status mustang_018_required_board_resources "$MUSTANG_018_REQUIRED_BOARD_RESOURCES"
write_status mustang_018_required_lock_resources "$MUSTANG_018_REQUIRED_LOCK_RESOURCES"
write_status mustang_018_attended_execute_command "$MUSTANG_018_ATTENDED_EXECUTE_COMMAND"
write_status mustang_018_claim_plan_command "$MUSTANG_018_CLAIM_PLAN_COMMAND"
write_status mustang_018_wakeup_packet_command "$MUSTANG_018_WAKEUP_PACKET_COMMAND"
write_status mustang_018_build_machine_wakeup_packet_command "$MUSTANG_018_BUILD_MACHINE_WAKEUP_PACKET_COMMAND"
MUSTANG_018_WAKEUP_FRESHNESS_FILE="$LOG_DIR/p-mustang-018-wakeup-packet-freshness.txt"
MUSTANG_018_WAKEUP_FRESHNESS_STDERR="$LOG_DIR/p-mustang-018-wakeup-packet-freshness-stderr.txt"
MUSTANG_018_WAKEUP_FRESHNESS_RC=missing
MUSTANG_018_BUILD_MACHINE_WAKEUP_WRAPPER_RESOLVED="$(resolved_file "$MUSTANG_018_BUILD_MACHINE_WAKEUP_WRAPPER_SUMMARY")"
MUSTANG_018_AUTHORITATIVE_WAKEUP_PACKET_RESOLVED="$(resolved_file "$MUSTANG_018_AUTHORITATIVE_WAKEUP_PACKET_SUMMARY")"
MUSTANG_018_WAKEUP_SUMMARY_RESOLVED="$MUSTANG_018_BUILD_MACHINE_WAKEUP_WRAPPER_RESOLVED"
MUSTANG_018_WAKEUP_SUMMARY_SOURCE=local_wrapper
if [ "$MUSTANG_018_BUILD_MACHINE_WAKEUP_WRAPPER_SUMMARY_EXPLICIT" = yes ]; then
    MUSTANG_018_WAKEUP_SUMMARY_SOURCE=explicit_wrapper
elif [ ! -f "$MUSTANG_018_WAKEUP_SUMMARY_RESOLVED" ] &&
    [ -f "$MUSTANG_018_AUTHORITATIVE_WAKEUP_PACKET_RESOLVED" ]; then
    MUSTANG_018_WAKEUP_SUMMARY_RESOLVED="$MUSTANG_018_AUTHORITATIVE_WAKEUP_PACKET_RESOLVED"
    MUSTANG_018_WAKEUP_SUMMARY_SOURCE=authoritative_packet_fallback
elif [ ! -f "$MUSTANG_018_WAKEUP_SUMMARY_RESOLVED" ]; then
    MUSTANG_018_WAKEUP_SUMMARY_SOURCE=missing_default
fi
if [ ! -f "$MUSTANG_018_WAKEUP_SUMMARY_RESOLVED" ] &&
    [ "$MUSTANG_018_BUILD_MACHINE_WAKEUP_WRAPPER_SUMMARY_EXPLICIT" = no ]; then
    {
        echo "packet_freshness_result=NOT_CHECKED_NO_LOCAL_MIRROR"
        echo "freshness_gap_count=0"
        echo "freshness_gaps=none"
    } >"$MUSTANG_018_WAKEUP_FRESHNESS_FILE"
    : >"$MUSTANG_018_WAKEUP_FRESHNESS_STDERR"
    MUSTANG_018_WAKEUP_FRESHNESS_RC=not_run
elif [ -x "$SCRIPT_DIR/check-p-mustang-018-wakeup-packet-current.sh" ]; then
    set +e
    "$SCRIPT_DIR/check-p-mustang-018-wakeup-packet-current.sh" \
        --summary "$MUSTANG_018_WAKEUP_SUMMARY_RESOLVED" \
        --expected-source-ref "$MUSTANG_018_STATUS_SOURCE_REF" \
        >"$MUSTANG_018_WAKEUP_FRESHNESS_FILE" 2>"$MUSTANG_018_WAKEUP_FRESHNESS_STDERR"
    MUSTANG_018_WAKEUP_FRESHNESS_RC=$?
    set -e
else
    {
        echo "packet_freshness_result=CHECKER_MISSING"
        echo "freshness_gap_count=1"
        echo "freshness_gaps=freshness_checker_missing"
    } >"$MUSTANG_018_WAKEUP_FRESHNESS_FILE"
    echo "ERROR: freshness checker missing" >"$MUSTANG_018_WAKEUP_FRESHNESS_STDERR"
fi
write_status mustang_018_build_machine_wakeup_wrapper_summary "$MUSTANG_018_BUILD_MACHINE_WAKEUP_WRAPPER_RESOLVED"
write_status mustang_018_build_machine_wakeup_wrapper_summary_explicit "$MUSTANG_018_BUILD_MACHINE_WAKEUP_WRAPPER_SUMMARY_EXPLICIT"
write_status mustang_018_build_machine_wakeup_authoritative_summary "$MUSTANG_018_AUTHORITATIVE_WAKEUP_PACKET_RESOLVED"
write_status mustang_018_build_machine_wakeup_summary "$MUSTANG_018_WAKEUP_SUMMARY_RESOLVED"
write_status mustang_018_build_machine_wakeup_summary_source "$MUSTANG_018_WAKEUP_SUMMARY_SOURCE"
write_status mustang_018_build_machine_wakeup_freshness_exit_code "$MUSTANG_018_WAKEUP_FRESHNESS_RC"
write_status mustang_018_build_machine_wakeup_freshness_file "$MUSTANG_018_WAKEUP_FRESHNESS_FILE"
write_status mustang_018_build_machine_wakeup_freshness_stderr "$MUSTANG_018_WAKEUP_FRESHNESS_STDERR"
write_status mustang_018_build_machine_wakeup_freshness_result "$(summary_value_or_missing packet_freshness_result "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_summary_kind "$(summary_value_or_missing summary_kind "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_freshness_gap_count "$(summary_value_or_missing freshness_gap_count "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_freshness_gaps "$(summary_value_or_missing freshness_gaps "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_expected_rootfs_source_ref "$(summary_value_or_missing expected_rootfs_source_ref "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_expected_rootfs_doc_path "$(summary_value_or_missing expected_rootfs_doc_path "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_d6_rootfs_bundle "$(summary_value_or_missing remote_d6_rootfs_bundle "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_source_ref "$(summary_value_or_missing remote_d6_rootfs_expected_source_ref "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_doc_path "$(summary_value_or_missing remote_d6_rootfs_expected_doc_path "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_source_ref_matches "$(summary_value_or_missing remote_d6_rootfs_expected_source_ref_matches "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_doc_path_matches "$(summary_value_or_missing remote_d6_rootfs_expected_doc_path_matches "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_wrapper_source_ref "$(summary_value_or_missing wrapper_source_ref "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_source_ref "$(summary_value_or_missing remote_mustang_018_source_ref "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_claim_plan_evidence "$(summary_value_or_missing remote_claim_plan_evidence "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_claim_plan_evidence_status "$(summary_value_or_missing remote_claim_plan_evidence_status "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_claim_plan_since_utc "$(summary_value_or_missing remote_claim_plan_since_utc "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_claim_plan_expires_utc "$(summary_value_or_missing remote_claim_plan_expires_utc "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_claim_plan_now_utc "$(summary_value_or_missing claim_plan_now_utc "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_claim_plan_expiry_status "$(summary_value_or_missing claim_plan_expiry_status "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_claim_plan_apply_policy "$(summary_value_or_missing claim_plan_apply_policy "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_attended_preflight_status "$(summary_value_or_missing remote_mustang_018_attended_preflight_status "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_attended_preflight_gap_count "$(summary_value_or_missing remote_mustang_018_attended_preflight_gap_count "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_attended_preflight_gaps "$(summary_value_or_missing remote_mustang_018_attended_preflight_gaps "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_attended_preflight_effective_authority "$(summary_value_or_missing remote_mustang_018_attended_preflight_effective_authority "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_attended_preflight_effective_status "$(summary_value_or_missing remote_mustang_018_attended_preflight_effective_status "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_attended_preflight_effective_gap_count "$(summary_value_or_missing remote_mustang_018_attended_preflight_effective_gap_count "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_attended_preflight_effective_gaps "$(summary_value_or_missing remote_mustang_018_attended_preflight_effective_gaps "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_local_run_dir "$(summary_value_or_missing local_run_dir "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_d6_audit_result "$(summary_value_or_missing remote_d6_audit_result "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_d6_audit_source_ref "$(summary_value_or_missing remote_d6_audit_source_ref "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_d6_audit_source_ref_status "$(summary_value_or_missing remote_d6_audit_source_ref_status "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_d6_audit_pass_count "$(summary_value_or_missing remote_d6_audit_pass_count "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_d6_audit_gap_count "$(summary_value_or_missing remote_d6_audit_gap_count "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_d6_audit_gap_keys "$(summary_value_or_missing remote_d6_audit_gap_keys "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_d6_audit_minimum_next_step "$(summary_value_or_missing remote_d6_audit_minimum_next_step "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_d6_objective "$(summary_value_or_missing remote_d6_objective "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_d6_required_deliverables "$(summary_value_or_missing remote_d6_required_deliverables "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_d6_required_evidence_paths "$(summary_value_or_missing remote_d6_required_evidence_paths "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_d6_completion_missing_requirements "$(summary_value_or_missing remote_d6_completion_missing_requirements "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_d6_completion_audit_status "$(summary_value_or_missing remote_d6_completion_audit_status "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_d6_audit_log "$(summary_value_or_missing remote_d6_audit_log "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_d6_gap_summary_result "$(summary_value_or_missing remote_d6_gap_summary_result "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_d6_gap_minimum_next_step "$(summary_value_or_missing remote_d6_gap_minimum_next_step "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_d6_prompt_to_artifact_checklist_items "$(summary_value_or_missing remote_d6_prompt_to_artifact_checklist_items "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
for d6_checklist_item in $D6_CHECKLIST_STATUS_KEYS; do
    write_status "mustang_018_build_machine_wakeup_remote_d6_checklist_${d6_checklist_item}_status" "$(summary_value_or_missing "remote_d6_checklist_${d6_checklist_item}_status" "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
done
write_status mustang_018_build_machine_wakeup_remote_candidate_scan_result "$(summary_value_or_missing remote_candidate_scan_result "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_candidate_scan_scanned "$(summary_value_or_missing remote_candidate_scan_scanned "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_candidate_scan_ready "$(summary_value_or_missing remote_candidate_scan_ready "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_candidate_scan_malformed "$(summary_value_or_missing remote_candidate_scan_malformed "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_candidate_scan_file "$(summary_value_or_missing remote_candidate_scan_file "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_other_lane_claim_holders "$(summary_value_or_missing remote_other_lane_claim_holders "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_board_claim_blocker_expiries "$(summary_value_or_missing remote_board_claim_blocker_expiries "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_lock_blocker_expiries "$(summary_value_or_missing remote_lock_blocker_expiries "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_board_claim_blocker_expired_resources "$(summary_value_or_missing remote_board_claim_blocker_expired_resources "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_board_claim_blocker_missing_expiry_resources "$(summary_value_or_missing remote_board_claim_blocker_missing_expiry_resources "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_lock_blocker_expired_resources "$(summary_value_or_missing remote_lock_blocker_expired_resources "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_lock_blocker_missing_expiry_resources "$(summary_value_or_missing remote_lock_blocker_missing_expiry_resources "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_blocking_claims_release_after_utc "$(summary_value_or_missing remote_blocking_claims_release_after_utc "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_blocker_reason "$(summary_value_or_missing remote_blocker_reason "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_safe_unattended_action "$(summary_value_or_missing remote_safe_unattended_action "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_lane_status "$(summary_value_or_missing remote_green_lane_status "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_next_operator_action "$(summary_value_or_missing remote_green_next_operator_action "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_supervisor_final_result "$(summary_value_or_missing remote_green_supervisor_final_result "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_supervisor_action_result "$(summary_value_or_missing remote_green_supervisor_action_result "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_supervisor_progress_stale "$(summary_value_or_missing remote_green_supervisor_progress_stale "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_summary "$(summary_value_or_missing remote_green_module_bind_audit_018_summary "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_summary_source "$(summary_value_or_missing remote_green_module_bind_audit_018_summary_source "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_summary "$(summary_value_or_missing remote_green_module_bind_audit_018_latest_summary "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_result "$(summary_value_or_missing remote_green_module_bind_audit_018_latest_result "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_gate_gap_count "$(summary_value_or_missing remote_green_module_bind_audit_018_latest_gate_gap_count "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_age_seconds "$(summary_value_or_missing remote_green_module_bind_audit_018_latest_age_seconds "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_stale "$(summary_value_or_missing remote_green_module_bind_audit_018_latest_stale "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_stale_threshold_seconds "$(summary_value_or_missing remote_green_module_bind_audit_018_latest_stale_threshold_seconds "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_review_present "$(summary_value_or_missing remote_green_module_bind_audit_018_latest_review_present "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_probe_init_boot_expected_sha256 "$(summary_value_or_missing remote_green_module_bind_audit_018_latest_probe_init_boot_expected_sha256 "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_probe_init_boot_actual_sha256 "$(summary_value_or_missing remote_green_module_bind_audit_018_latest_probe_init_boot_actual_sha256 "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_artifact_sha256s_expected_sha256 "$(summary_value_or_missing remote_green_module_bind_audit_018_latest_artifact_sha256s_expected_sha256 "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_artifact_sha256s_actual_sha256 "$(summary_value_or_missing remote_green_module_bind_audit_018_latest_artifact_sha256s_actual_sha256 "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_current "$(summary_value_or_missing remote_green_module_bind_audit_018_review_current "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_freshness_result "$(summary_value_or_missing remote_green_module_bind_audit_018_review_freshness_result "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_result "$(summary_value_or_missing remote_green_module_bind_audit_018_review_result "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_verdict "$(summary_value_or_missing remote_green_module_bind_audit_018_review_verdict "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_gap_count "$(summary_value_or_missing remote_green_module_bind_audit_018_review_gap_count "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_next_result "$(summary_value_or_missing remote_green_module_bind_audit_018_review_next_result "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_next_candidate "$(summary_value_or_missing remote_green_module_bind_audit_018_review_next_candidate "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_phone_run_authorized "$(summary_value_or_missing remote_green_module_bind_audit_018_review_phone_run_authorized "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_waiting_supplier_active "$(summary_value_or_missing remote_green_module_bind_audit_018_review_waiting_supplier_active "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_values "$(summary_value_or_missing remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_values "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_active "$(summary_value_or_missing remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_active "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_role_switch_device_links "$(summary_value_or_missing remote_green_module_bind_audit_018_review_role_switch_device_links "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_deferred_probe_listed "$(summary_value_or_missing remote_green_module_bind_audit_018_review_deferred_probe_listed "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_discriminator_summary "$(summary_value_or_missing remote_green_module_bind_audit_018_review_discriminator_summary "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_deferred_probe_detail "$(summary_value_or_missing remote_green_module_bind_audit_018_review_deferred_probe_detail "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_deferred_probe_chain_hint "$(summary_value_or_missing remote_green_module_bind_audit_018_review_deferred_probe_chain_hint "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_deferred_probe_chain_hint_status "$(summary_value_or_missing remote_green_module_bind_audit_018_review_deferred_probe_chain_hint_status "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_waiting_supplier_paths_detail "$(summary_value_or_missing remote_green_module_bind_audit_018_review_waiting_supplier_paths_detail "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_waiting_supplier_active_detail "$(summary_value_or_missing remote_green_module_bind_audit_018_review_waiting_supplier_active_detail "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_detail "$(summary_value_or_missing remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_detail "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_role_switch_device_link_detail "$(summary_value_or_missing remote_green_module_bind_audit_018_review_role_switch_device_link_detail "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_device_link_detail "$(summary_value_or_missing remote_green_module_bind_audit_018_review_device_link_detail "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_dp_altmode_detail "$(summary_value_or_missing remote_green_module_bind_audit_018_review_dp_altmode_detail "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_effective_authority "$(summary_value_or_missing remote_green_module_bind_audit_018_review_effective_authority "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_effective_freshness_result "$(summary_value_or_missing remote_green_module_bind_audit_018_review_effective_freshness_result "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_effective_next_result "$(summary_value_or_missing remote_green_module_bind_audit_018_review_effective_next_result "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_effective_next_candidate "$(summary_value_or_missing remote_green_module_bind_audit_018_review_effective_next_candidate "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_effective_phone_run_authorized "$(summary_value_or_missing remote_green_module_bind_audit_018_review_effective_phone_run_authorized "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_effective_waiting_supplier_active "$(summary_value_or_missing remote_green_module_bind_audit_018_review_effective_waiting_supplier_active "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_values "$(summary_value_or_missing remote_green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_values "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_active "$(summary_value_or_missing remote_green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_active "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_effective_role_switch_device_links "$(summary_value_or_missing remote_green_module_bind_audit_018_review_effective_role_switch_device_links "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_effective_deferred_probe_listed "$(summary_value_or_missing remote_green_module_bind_audit_018_review_effective_deferred_probe_listed "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_effective_discriminator_summary "$(summary_value_or_missing remote_green_module_bind_audit_018_review_effective_discriminator_summary "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_effective_deferred_probe_detail "$(summary_value_or_missing remote_green_module_bind_audit_018_review_effective_deferred_probe_detail "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_effective_deferred_probe_chain_hint "$(summary_value_or_missing remote_green_module_bind_audit_018_review_effective_deferred_probe_chain_hint "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_effective_deferred_probe_chain_hint_status "$(summary_value_or_missing remote_green_module_bind_audit_018_review_effective_deferred_probe_chain_hint_status "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_effective_waiting_supplier_paths_detail "$(summary_value_or_missing remote_green_module_bind_audit_018_review_effective_waiting_supplier_paths_detail "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_effective_waiting_supplier_active_detail "$(summary_value_or_missing remote_green_module_bind_audit_018_review_effective_waiting_supplier_active_detail "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_detail "$(summary_value_or_missing remote_green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_detail "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_effective_role_switch_device_link_detail "$(summary_value_or_missing remote_green_module_bind_audit_018_review_effective_role_switch_device_link_detail "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_effective_device_link_detail "$(summary_value_or_missing remote_green_module_bind_audit_018_review_effective_device_link_detail "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_effective_dp_altmode_detail "$(summary_value_or_missing remote_green_module_bind_audit_018_review_effective_dp_altmode_detail "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_review_packet_role_switch_waiting_supplier_values "$(summary_value_or_missing remote_mustang_018_review_packet_role_switch_waiting_supplier_values "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_review_packet_role_switch_waiting_supplier_active "$(summary_value_or_missing remote_mustang_018_review_packet_role_switch_waiting_supplier_active "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_review_packet_role_switch_device_links "$(summary_value_or_missing remote_mustang_018_review_packet_role_switch_device_links "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_review_packet_deferred_probe_detail "$(summary_value_or_missing remote_mustang_018_review_packet_deferred_probe_detail "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_review_packet_deferred_probe_chain_hint "$(summary_value_or_missing remote_mustang_018_review_packet_deferred_probe_chain_hint "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_review_packet_deferred_probe_chain_hint_status "$(summary_value_or_missing remote_mustang_018_review_packet_deferred_probe_chain_hint_status "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_review_packet_waiting_supplier_paths_detail "$(summary_value_or_missing remote_mustang_018_review_packet_waiting_supplier_paths_detail "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_review_packet_waiting_supplier_active_detail "$(summary_value_or_missing remote_mustang_018_review_packet_waiting_supplier_active_detail "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_review_packet_role_switch_waiting_supplier_detail "$(summary_value_or_missing remote_mustang_018_review_packet_role_switch_waiting_supplier_detail "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_review_packet_role_switch_device_link_detail "$(summary_value_or_missing remote_mustang_018_review_packet_role_switch_device_link_detail "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_review_packet_device_link_detail "$(summary_value_or_missing remote_mustang_018_review_packet_device_link_detail "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_remote_review_packet_dp_altmode_detail "$(summary_value_or_missing remote_mustang_018_review_packet_dp_altmode_detail "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_local_d6_audit_log "$(summary_value_or_missing local_d6_audit_log "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_local_d6_audit_gap_file "$(summary_value_or_missing local_d6_audit_gap_file "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_local_d6_audit_gap_summary_file "$(summary_value_or_missing local_d6_audit_gap_summary_file "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_build_machine_wakeup_local_candidate_scan_file "$(summary_value_or_missing local_candidate_scan_file "$MUSTANG_018_WAKEUP_FRESHNESS_FILE")"
write_status mustang_018_preflight_ready_check "$MUSTANG_018_PREFLIGHT_READY_CHECK"
write_status mustang_018_review_packet_status "$(mustang_018_summary_value_or_missing post_run_review_packet_status)"
write_status mustang_018_review_packet_exit_code "$(mustang_018_summary_value_or_missing post_run_review_packet_exit_code)"
write_status mustang_018_review_packet_result "$(mustang_018_summary_value_or_missing post_run_review_packet_packet_result)"
write_status mustang_018_review_packet_next_candidate "$(mustang_018_summary_value_or_missing post_run_review_packet_next_candidate)"
write_status mustang_018_review_packet_next_action "$(mustang_018_summary_value_or_missing post_run_review_packet_next_action)"
write_status mustang_018_review_packet_phone_run_authorized "$(mustang_018_summary_value_or_missing post_run_review_packet_phone_run_authorized)"
write_status mustang_018_review_packet_local_summary "$(mustang_018_summary_value_or_missing post_run_review_packet_summary)"
write_status mustang_018_review_packet_remote_output_dir "$(mustang_018_summary_value_or_missing post_run_review_packet_output_dir)"
write_status mustang_018_review_packet_remote_summary "$(mustang_018_summary_value_or_missing post_run_review_packet_summary_file)"
write_status mustang_018_review_packet_deferred_probe_listed "$(mustang_018_summary_value_or_missing post_run_review_packet_deferred_probe_listed)"
write_status mustang_018_review_packet_waiting_supplier_active "$(mustang_018_summary_value_or_missing post_run_review_packet_waiting_supplier_active)"
write_status mustang_018_review_packet_role_switch_waiting_supplier_values "$(mustang_018_summary_value_or_missing post_run_review_packet_role_switch_waiting_supplier_values)"
write_status mustang_018_review_packet_role_switch_waiting_supplier_active "$(mustang_018_summary_value_or_missing post_run_review_packet_role_switch_waiting_supplier_active)"
write_status mustang_018_review_packet_role_switch_device_links "$(mustang_018_summary_value_or_missing post_run_review_packet_role_switch_device_links)"
write_status mustang_018_review_packet_dp_altmode_active "$(mustang_018_summary_value_or_missing post_run_review_packet_dp_altmode_active)"
write_status mustang_018_review_packet_tcpm_debug_mux_host "$(mustang_018_summary_value_or_missing post_run_review_packet_tcpm_debug_mux_host)"
write_status mustang_018_review_packet_tcpm_debug_pd_traffic "$(mustang_018_summary_value_or_missing post_run_review_packet_tcpm_debug_pd_traffic)"
write_status mustang_018_review_packet_tcpm_debug_usb_comm_false "$(mustang_018_summary_value_or_missing post_run_review_packet_tcpm_debug_usb_comm_false)"
write_status mustang_018_review_packet_tcpm_debug_usb_comm_true "$(mustang_018_summary_value_or_missing post_run_review_packet_tcpm_debug_usb_comm_true)"
write_status mustang_018_review_packet_tcpc_regmap_present "$(mustang_018_summary_value_or_missing post_run_review_packet_tcpc_regmap_present)"
write_status mustang_018_review_packet_tcpc_regmap_range_0_95 "$(mustang_018_summary_value_or_missing post_run_review_packet_tcpc_regmap_range_0_95)"
write_status mustang_018_review_packet_power_refresh_fields_present "$(mustang_018_summary_value_or_missing post_run_review_packet_power_refresh_fields_present)"
write_status mustang_018_review_packet_regulator_class_present "$(mustang_018_summary_value_or_missing post_run_review_packet_regulator_class_present)"
write_status mustang_018_review_packet_regulator_2_present "$(mustang_018_summary_value_or_missing post_run_review_packet_regulator_2_present)"
write_status mustang_018_review_packet_fixed_usb_vreg_paths "$(mustang_018_summary_value_or_missing post_run_review_packet_fixed_usb_vreg_paths)"
write_status mustang_018_review_packet_usb_power_uevent_present "$(mustang_018_summary_value_or_missing post_run_review_packet_usb_power_uevent_present)"
write_status mustang_018_review_packet_tcpm_power_uevent_present "$(mustang_018_summary_value_or_missing post_run_review_packet_tcpm_power_uevent_present)"
write_status mustang_018_review_packet_usb_voltage_current_present "$(mustang_018_summary_value_or_missing post_run_review_packet_usb_voltage_current_present)"
write_status mustang_018_review_packet_tcpm_voltage_current_present "$(mustang_018_summary_value_or_missing post_run_review_packet_tcpm_voltage_current_present)"
write_status mustang_018_review_packet_deferred_probe_detail "$(mustang_018_summary_value_or_missing post_run_review_packet_deferred_probe_detail)"
write_status mustang_018_review_packet_deferred_probe_chain_hint "$(mustang_018_summary_value_or_missing post_run_review_packet_deferred_probe_chain_hint)"
write_status mustang_018_review_packet_deferred_probe_chain_hint_status "$(mustang_018_summary_value_or_missing post_run_review_packet_deferred_probe_chain_hint_status)"
write_status mustang_018_review_packet_waiting_supplier_paths_detail "$(mustang_018_summary_value_or_missing post_run_review_packet_waiting_supplier_paths_detail)"
write_status mustang_018_review_packet_waiting_supplier_active_detail "$(mustang_018_summary_value_or_missing post_run_review_packet_waiting_supplier_active_detail)"
write_status mustang_018_review_packet_role_switch_waiting_supplier_detail "$(mustang_018_summary_value_or_missing post_run_review_packet_role_switch_waiting_supplier_detail)"
write_status mustang_018_review_packet_role_switch_device_link_detail "$(mustang_018_summary_value_or_missing post_run_review_packet_role_switch_device_link_detail)"
write_status mustang_018_review_packet_device_link_detail "$(mustang_018_summary_value_or_missing post_run_review_packet_device_link_detail)"
write_status mustang_018_review_packet_dp_altmode_detail "$(mustang_018_summary_value_or_missing post_run_review_packet_dp_altmode_detail)"

GREEN_MODULE_BIND_AUDIT_018_SELECTION="$(select_green_module_bind_audit_018_summary "$GREEN_MODULE_BIND_AUDIT_018_SUMMARY")"
GREEN_MODULE_BIND_AUDIT_018_SUMMARY_SOURCE="${GREEN_MODULE_BIND_AUDIT_018_SELECTION%%	*}"
GREEN_MODULE_BIND_AUDIT_018_SUMMARY_RESOLVED="${GREEN_MODULE_BIND_AUDIT_018_SELECTION#*	}"
GREEN_MODULE_BIND_AUDIT_018_DEFAULT_SUMMARY_RESOLVED="$(resolved_file "$GREEN_MODULE_BIND_AUDIT_018_DEFAULT_SUMMARY")"
GREEN_MODULE_BIND_AUDIT_018_DEFAULT_MTIME_EPOCH="$(summary_mtime_epoch "$GREEN_MODULE_BIND_AUDIT_018_DEFAULT_SUMMARY_RESOLVED")"
GREEN_MODULE_BIND_AUDIT_018_DEFAULT_AGE_SECONDS=missing
GREEN_MODULE_BIND_AUDIT_018_DEFAULT_STALE=unknown
if is_uint "$GREEN_MODULE_BIND_AUDIT_018_DEFAULT_MTIME_EPOCH"; then
    GREEN_MODULE_BIND_AUDIT_018_DEFAULT_AGE_SECONDS=$(( $(date -u +%s) - GREEN_MODULE_BIND_AUDIT_018_DEFAULT_MTIME_EPOCH ))
    if [ "$GREEN_MODULE_BIND_AUDIT_018_DEFAULT_AGE_SECONDS" -lt 0 ]; then
        GREEN_MODULE_BIND_AUDIT_018_DEFAULT_STALE=clock_skew
    elif [ "$GREEN_MODULE_BIND_AUDIT_018_DEFAULT_AGE_SECONDS" -gt "$GREEN_MODULE_BIND_AUDIT_018_STALE_SECONDS" ]; then
        GREEN_MODULE_BIND_AUDIT_018_DEFAULT_STALE=yes
    else
        GREEN_MODULE_BIND_AUDIT_018_DEFAULT_STALE=no
    fi
fi
GREEN_MODULE_BIND_AUDIT_018_REVIEW_CURRENT=yes
GREEN_MODULE_BIND_AUDIT_018_REVIEW_FRESHNESS_RESULT=CURRENT
if [ "$GREEN_MODULE_BIND_AUDIT_018_SUMMARY_SOURCE" = reviewed_summary_fallback ] &&
    [ "$GREEN_MODULE_BIND_AUDIT_018_DEFAULT_SUMMARY_RESOLVED" != "$GREEN_MODULE_BIND_AUDIT_018_SUMMARY_RESOLVED" ]; then
    GREEN_MODULE_BIND_AUDIT_018_REVIEW_CURRENT=no
    GREEN_MODULE_BIND_AUDIT_018_REVIEW_FRESHNESS_RESULT=STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY
elif [ "$GREEN_MODULE_BIND_AUDIT_018_SUMMARY_SOURCE" = latest_unreviewed_or_missing ]; then
    GREEN_MODULE_BIND_AUDIT_018_REVIEW_CURRENT=no
    GREEN_MODULE_BIND_AUDIT_018_REVIEW_FRESHNESS_RESULT=NO_REVIEW_FOR_LATEST_GREEN_018_SUMMARY
fi
write_status green_module_bind_audit_018_summary "$GREEN_MODULE_BIND_AUDIT_018_SUMMARY_RESOLVED"
write_status green_module_bind_audit_018_summary_source "$GREEN_MODULE_BIND_AUDIT_018_SUMMARY_SOURCE"
write_status green_module_bind_audit_018_default_summary "$GREEN_MODULE_BIND_AUDIT_018_DEFAULT_SUMMARY_RESOLVED"
write_status green_module_bind_audit_018_latest_summary "$GREEN_MODULE_BIND_AUDIT_018_DEFAULT_SUMMARY_RESOLVED"
write_status green_module_bind_audit_018_latest_mtime_epoch "$GREEN_MODULE_BIND_AUDIT_018_DEFAULT_MTIME_EPOCH"
write_status green_module_bind_audit_018_latest_age_seconds "$GREEN_MODULE_BIND_AUDIT_018_DEFAULT_AGE_SECONDS"
write_status green_module_bind_audit_018_latest_stale "$GREEN_MODULE_BIND_AUDIT_018_DEFAULT_STALE"
write_status green_module_bind_audit_018_latest_stale_threshold_seconds "$GREEN_MODULE_BIND_AUDIT_018_STALE_SECONDS"
write_status green_module_bind_audit_018_latest_review_log "$(dirname "$GREEN_MODULE_BIND_AUDIT_018_DEFAULT_SUMMARY_RESOLVED")/review.txt"
if [ -f "$(dirname "$GREEN_MODULE_BIND_AUDIT_018_DEFAULT_SUMMARY_RESOLVED")/review.txt" ]; then
    write_status green_module_bind_audit_018_latest_review_present yes
else
    write_status green_module_bind_audit_018_latest_review_present no
fi
write_status green_module_bind_audit_018_latest_result "$(summary_value_or_missing result "$GREEN_MODULE_BIND_AUDIT_018_DEFAULT_SUMMARY_RESOLVED")"
write_status green_module_bind_audit_018_latest_gate_gap_count "$(summary_value_or_missing gate_gap_count "$GREEN_MODULE_BIND_AUDIT_018_DEFAULT_SUMMARY_RESOLVED")"
write_status green_module_bind_audit_018_latest_probe_init_boot_expected_sha256 "$(summary_value_or_missing probe_init_boot_expected_sha256 "$GREEN_MODULE_BIND_AUDIT_018_DEFAULT_SUMMARY_RESOLVED")"
write_status green_module_bind_audit_018_latest_probe_init_boot_actual_sha256 "$(summary_value_or_missing probe_init_boot_actual_sha256 "$GREEN_MODULE_BIND_AUDIT_018_DEFAULT_SUMMARY_RESOLVED")"
write_status green_module_bind_audit_018_latest_artifact_sha256s_expected_sha256 "$(summary_value_or_missing artifact_sha256s_expected_sha256 "$GREEN_MODULE_BIND_AUDIT_018_DEFAULT_SUMMARY_RESOLVED")"
write_status green_module_bind_audit_018_latest_artifact_sha256s_actual_sha256 "$(summary_value_or_missing artifact_sha256s_actual_sha256 "$GREEN_MODULE_BIND_AUDIT_018_DEFAULT_SUMMARY_RESOLVED")"
write_status green_module_bind_audit_018_review_current "$GREEN_MODULE_BIND_AUDIT_018_REVIEW_CURRENT"
write_status green_module_bind_audit_018_review_freshness_result "$GREEN_MODULE_BIND_AUDIT_018_REVIEW_FRESHNESS_RESULT"
if [ -f "$GREEN_MODULE_BIND_AUDIT_018_SUMMARY_RESOLVED" ]; then
    write_status green_module_bind_audit_018_result "$(summary_value_or_missing result "$GREEN_MODULE_BIND_AUDIT_018_SUMMARY_RESOLVED")"
    write_status green_module_bind_audit_018_gate_gap_count "$(summary_value_or_missing gate_gap_count "$GREEN_MODULE_BIND_AUDIT_018_SUMMARY_RESOLVED")"
    write_status green_module_bind_audit_018_qualification_result "$(summary_value_or_missing qualification_result "$GREEN_MODULE_BIND_AUDIT_018_SUMMARY_RESOLVED")"
    write_status green_module_bind_audit_018_probe_init_boot_status "$(summary_value_or_missing probe_init_boot_status "$GREEN_MODULE_BIND_AUDIT_018_SUMMARY_RESOLVED")"
    write_status green_module_bind_audit_018_probe_boot_status "$(summary_value_or_missing probe_boot_status "$GREEN_MODULE_BIND_AUDIT_018_SUMMARY_RESOLVED")"
    write_status green_module_bind_audit_018_stock_init_boot_status "$(summary_value_or_missing stock_init_boot_status "$GREEN_MODULE_BIND_AUDIT_018_SUMMARY_RESOLVED")"
    write_status green_module_bind_audit_018_artifact_sha256s_status "$(summary_value_or_missing artifact_sha256s_status "$GREEN_MODULE_BIND_AUDIT_018_SUMMARY_RESOLVED")"
    write_status green_module_bind_audit_018_board_operator_lane "$(summary_value_or_missing board_operator_lane "$GREEN_MODULE_BIND_AUDIT_018_SUMMARY_RESOLVED")"
    write_status green_module_bind_audit_018_board_powered-hub-keyboard_lane "$(summary_value_or_missing board_powered-hub-keyboard_lane "$GREEN_MODULE_BIND_AUDIT_018_SUMMARY_RESOLVED")"
    write_status green_module_bind_audit_018_board_build-machine-adb-server_lane "$(summary_value_or_missing board_build-machine-adb-server_lane "$GREEN_MODULE_BIND_AUDIT_018_SUMMARY_RESOLVED")"
    write_status green_module_bind_audit_018_board_build-machine-fastboot_lane "$(summary_value_or_missing board_build-machine-fastboot_lane "$GREEN_MODULE_BIND_AUDIT_018_SUMMARY_RESOLVED")"
    write_status green_module_bind_audit_018_board_build-machine-usb-p-green_lane "$(summary_value_or_missing board_build-machine-usb-p-green_lane "$GREEN_MODULE_BIND_AUDIT_018_SUMMARY_RESOLVED")"
    write_status green_module_bind_audit_018_board_pixel-destructive-write_lane "$(summary_value_or_missing board_pixel-destructive-write_lane "$GREEN_MODULE_BIND_AUDIT_018_SUMMARY_RESOLVED")"
    write_status green_module_bind_audit_018_lock_build-machine-adb-server_lane "$(summary_value_or_missing lock_build-machine-adb-server_lane "$GREEN_MODULE_BIND_AUDIT_018_SUMMARY_RESOLVED")"
    write_status green_module_bind_audit_018_lock_build-machine-fastboot_lane "$(summary_value_or_missing lock_build-machine-fastboot_lane "$GREEN_MODULE_BIND_AUDIT_018_SUMMARY_RESOLVED")"
    write_status green_module_bind_audit_018_lock_build-machine-usb-p-green_lane "$(summary_value_or_missing lock_build-machine-usb-p-green_lane "$GREEN_MODULE_BIND_AUDIT_018_SUMMARY_RESOLVED")"
    write_status green_module_bind_audit_018_lock_pixel-destructive-write_lane "$(summary_value_or_missing lock_pixel-destructive-write_lane "$GREEN_MODULE_BIND_AUDIT_018_SUMMARY_RESOLVED")"
else
    write_status green_module_bind_audit_018_result missing
    write_status green_module_bind_audit_018_gate_gap_count missing
    write_status green_module_bind_audit_018_qualification_result missing
    write_status green_module_bind_audit_018_probe_init_boot_status missing
    write_status green_module_bind_audit_018_probe_boot_status missing
    write_status green_module_bind_audit_018_stock_init_boot_status missing
    write_status green_module_bind_audit_018_artifact_sha256s_status missing
    write_status green_module_bind_audit_018_board_operator_lane missing
    write_status green_module_bind_audit_018_board_powered-hub-keyboard_lane missing
    write_status green_module_bind_audit_018_board_build-machine-adb-server_lane missing
    write_status green_module_bind_audit_018_board_build-machine-fastboot_lane missing
    write_status green_module_bind_audit_018_board_build-machine-usb-p-green_lane missing
    write_status green_module_bind_audit_018_board_pixel-destructive-write_lane missing
    write_status green_module_bind_audit_018_lock_build-machine-adb-server_lane missing
    write_status green_module_bind_audit_018_lock_build-machine-fastboot_lane missing
    write_status green_module_bind_audit_018_lock_build-machine-usb-p-green_lane missing
    write_status green_module_bind_audit_018_lock_pixel-destructive-write_lane missing
fi
if [ -z "$GREEN_MODULE_BIND_AUDIT_018_REVIEW_LOG" ]; then
    GREEN_MODULE_BIND_AUDIT_018_REVIEW_LOG="$(dirname "$GREEN_MODULE_BIND_AUDIT_018_SUMMARY_RESOLVED")/review.txt"
fi
GREEN_MODULE_BIND_AUDIT_018_REVIEW_LOG_RESOLVED="$(resolved_file "$GREEN_MODULE_BIND_AUDIT_018_REVIEW_LOG")"
GREEN_MODULE_BIND_AUDIT_018_SELECTED_REVIEW_LOG="$GREEN_MODULE_BIND_AUDIT_018_REVIEW_LOG_RESOLVED"
GREEN_MODULE_BIND_AUDIT_018_REVIEW_DETAIL_SOURCE=selected_review_log
GREEN_MODULE_BIND_AUDIT_018_REVIEW_DETAIL_REFRESH_LOG="$LOG_DIR/p-green-018-review-detail-refresh.txt"
GREEN_MODULE_BIND_AUDIT_018_REVIEW_DETAIL_REFRESH_STDERR="$LOG_DIR/p-green-018-review-detail-refresh-stderr.txt"
GREEN_MODULE_BIND_AUDIT_018_REVIEW_DETAIL_REFRESH_RC=not_run
if [ -f "$GREEN_MODULE_BIND_AUDIT_018_REVIEW_LOG_RESOLVED" ] &&
    [ "$(summary_value_or_missing deferred_probe_detail "$GREEN_MODULE_BIND_AUDIT_018_REVIEW_LOG_RESOLVED")" = missing ] &&
    [ -x "$SCRIPT_DIR/review-p-green-module-bind-audit-018.sh" ] &&
    [ -f "$GREEN_MODULE_BIND_AUDIT_018_SUMMARY_RESOLVED" ]; then
    set +e
    "$SCRIPT_DIR/review-p-green-module-bind-audit-018.sh" \
        "$GREEN_MODULE_BIND_AUDIT_018_SUMMARY_RESOLVED" \
        >"$GREEN_MODULE_BIND_AUDIT_018_REVIEW_DETAIL_REFRESH_LOG" \
        2>"$GREEN_MODULE_BIND_AUDIT_018_REVIEW_DETAIL_REFRESH_STDERR"
    GREEN_MODULE_BIND_AUDIT_018_REVIEW_DETAIL_REFRESH_RC=$?
    set -e
    if [ "$GREEN_MODULE_BIND_AUDIT_018_REVIEW_DETAIL_REFRESH_RC" -eq 0 ] &&
        [ "$(summary_value_or_missing deferred_probe_detail "$GREEN_MODULE_BIND_AUDIT_018_REVIEW_DETAIL_REFRESH_LOG")" != missing ]; then
        GREEN_MODULE_BIND_AUDIT_018_REVIEW_LOG_RESOLVED="$GREEN_MODULE_BIND_AUDIT_018_REVIEW_DETAIL_REFRESH_LOG"
        GREEN_MODULE_BIND_AUDIT_018_REVIEW_DETAIL_SOURCE=refreshed_review
    else
        GREEN_MODULE_BIND_AUDIT_018_REVIEW_DETAIL_SOURCE=selected_review_log_detail_refresh_failed
    fi
elif [ ! -f "$GREEN_MODULE_BIND_AUDIT_018_REVIEW_LOG_RESOLVED" ]; then
    GREEN_MODULE_BIND_AUDIT_018_REVIEW_DETAIL_SOURCE=missing_review_log
elif [ "$(summary_value_or_missing deferred_probe_detail "$GREEN_MODULE_BIND_AUDIT_018_REVIEW_LOG_RESOLVED")" != missing ]; then
    GREEN_MODULE_BIND_AUDIT_018_REVIEW_DETAIL_SOURCE=selected_review_log_with_detail
fi
GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE="$LOG_DIR/p-green-018-review-next-action.txt"
GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_STDERR="$LOG_DIR/p-green-018-review-next-action-stderr.txt"
GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_RC=not_run
if [ ! -f "$GREEN_MODULE_BIND_AUDIT_018_REVIEW_LOG_RESOLVED" ]; then
    : >"$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE"
    echo "P-GREEN 018 review log missing: $GREEN_MODULE_BIND_AUDIT_018_REVIEW_LOG_RESOLVED" >"$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_STDERR"
elif [ -x "$SCRIPT_DIR/classify-p-mustang-018-review-next-action.sh" ]; then
    set +e
    "$SCRIPT_DIR/classify-p-mustang-018-review-next-action.sh" \
        "$GREEN_MODULE_BIND_AUDIT_018_REVIEW_LOG_RESOLVED" \
        >"$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE" \
        2>"$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_STDERR"
    GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_RC=$?
    set -e
else
    : >"$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE"
    echo "P-MUSTANG 018 classifier missing" >"$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_STDERR"
    GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_RC=missing_classifier
fi
write_status green_module_bind_audit_018_review_log "$GREEN_MODULE_BIND_AUDIT_018_REVIEW_LOG_RESOLVED"
write_status green_module_bind_audit_018_review_selected_log "$GREEN_MODULE_BIND_AUDIT_018_SELECTED_REVIEW_LOG"
write_status green_module_bind_audit_018_review_detail_source "$GREEN_MODULE_BIND_AUDIT_018_REVIEW_DETAIL_SOURCE"
write_status green_module_bind_audit_018_review_detail_refresh_log "$GREEN_MODULE_BIND_AUDIT_018_REVIEW_DETAIL_REFRESH_LOG"
write_status green_module_bind_audit_018_review_detail_refresh_stderr "$GREEN_MODULE_BIND_AUDIT_018_REVIEW_DETAIL_REFRESH_STDERR"
write_status green_module_bind_audit_018_review_detail_refresh_exit_code "$GREEN_MODULE_BIND_AUDIT_018_REVIEW_DETAIL_REFRESH_RC"
write_status green_module_bind_audit_018_review_next_action_file "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE"
write_status green_module_bind_audit_018_review_next_action_stderr "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_STDERR"
write_status green_module_bind_audit_018_review_next_action_exit_code "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_RC"
green_018_review_tcpm_debug_mux_host="$(summary_value_or_missing tcpm_debug_mux_host "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE")"
green_018_review_tcpm_debug_pd_traffic="$(summary_value_or_missing tcpm_debug_pd_traffic "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE")"
green_018_review_tcpm_debug_usb_comm_false="$(summary_value_or_missing tcpm_debug_usb_comm_false "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE")"
green_018_review_tcpm_debug_usb_comm_true="$(summary_value_or_missing tcpm_debug_usb_comm_true "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE")"
green_018_review_tcpc_regmap_present="$(summary_value_or_missing tcpc_regmap_present "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE")"
green_018_review_tcpc_regmap_range_0_95="$(summary_value_or_missing tcpc_regmap_range_0_95 "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE")"
green_018_review_deferred_probe_listed="$(summary_value_or_missing deferred_probe_listed "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE")"
green_018_review_dp_altmode_active="$(summary_value_or_missing dp_altmode_active "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE")"
green_018_review_power_refresh_fields_present="$(summary_value_or_missing power_refresh_fields_present "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE")"
green_018_review_deferred_probe_detail="$(summary_value_or_missing deferred_probe_detail "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE")"
green_018_review_deferred_probe_chain_hint="$(summary_value_or_missing deferred_probe_chain_hint "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE")"
green_018_review_deferred_probe_chain_hint_status="$(summary_value_or_missing deferred_probe_chain_hint_status "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE")"
green_018_review_waiting_supplier_paths_detail="$(summary_value_or_missing waiting_supplier_paths_detail "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE")"
green_018_review_waiting_supplier_active_detail="$(summary_value_or_missing waiting_supplier_active_detail "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE")"
green_018_review_role_switch_waiting_supplier_detail="$(summary_value_or_missing role_switch_waiting_supplier_detail "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE")"
green_018_review_role_switch_device_link_detail="$(summary_value_or_missing role_switch_device_link_detail "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE")"
green_018_review_device_link_detail="$(summary_value_or_missing device_link_detail "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE")"
green_018_review_dp_altmode_detail="$(summary_value_or_missing dp_altmode_detail "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE")"
write_status green_module_bind_audit_018_review_result "$(summary_value_or_missing review_result "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE")"
write_status green_module_bind_audit_018_review_verdict "$(summary_value_or_missing review_verdict "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE")"
write_status green_module_bind_audit_018_review_gap_count "$(summary_value_or_missing review_gap_count "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE")"
write_status green_module_bind_audit_018_review_tcpm_debug_mux_host "$green_018_review_tcpm_debug_mux_host"
write_status green_module_bind_audit_018_review_tcpm_debug_pd_traffic "$green_018_review_tcpm_debug_pd_traffic"
write_status green_module_bind_audit_018_review_tcpm_debug_usb_comm_false "$green_018_review_tcpm_debug_usb_comm_false"
write_status green_module_bind_audit_018_review_tcpm_debug_usb_comm_true "$green_018_review_tcpm_debug_usb_comm_true"
write_status green_module_bind_audit_018_review_tcpc_regmap_present "$green_018_review_tcpc_regmap_present"
write_status green_module_bind_audit_018_review_tcpc_regmap_range_0_95 "$green_018_review_tcpc_regmap_range_0_95"
write_status green_module_bind_audit_018_review_deferred_probe_listed "$green_018_review_deferred_probe_listed"
write_status green_module_bind_audit_018_review_dp_altmode_active "$green_018_review_dp_altmode_active"
write_status green_module_bind_audit_018_review_waiting_supplier_active "$(summary_value_or_missing waiting_supplier_active "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE")"
write_status green_module_bind_audit_018_review_role_switch_waiting_supplier_values "$(summary_value_or_missing role_switch_waiting_supplier_values "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE")"
write_status green_module_bind_audit_018_review_role_switch_waiting_supplier_active "$(summary_value_or_missing role_switch_waiting_supplier_active "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE")"
write_status green_module_bind_audit_018_review_role_switch_device_links "$(summary_value_or_missing role_switch_device_links "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE")"
write_status green_module_bind_audit_018_review_power_refresh_fields_present "$green_018_review_power_refresh_fields_present"
write_status green_module_bind_audit_018_review_deferred_probe_detail "$green_018_review_deferred_probe_detail"
write_status green_module_bind_audit_018_review_deferred_probe_chain_hint "$green_018_review_deferred_probe_chain_hint"
write_status green_module_bind_audit_018_review_deferred_probe_chain_hint_status "$green_018_review_deferred_probe_chain_hint_status"
write_status green_module_bind_audit_018_review_waiting_supplier_paths_detail "$green_018_review_waiting_supplier_paths_detail"
write_status green_module_bind_audit_018_review_waiting_supplier_active_detail "$green_018_review_waiting_supplier_active_detail"
write_status green_module_bind_audit_018_review_role_switch_waiting_supplier_detail "$green_018_review_role_switch_waiting_supplier_detail"
write_status green_module_bind_audit_018_review_role_switch_device_link_detail "$green_018_review_role_switch_device_link_detail"
write_status green_module_bind_audit_018_review_device_link_detail "$green_018_review_device_link_detail"
write_status green_module_bind_audit_018_review_dp_altmode_detail "$green_018_review_dp_altmode_detail"
write_status green_module_bind_audit_018_review_discriminator_summary "tcpm_mux_host:$green_018_review_tcpm_debug_mux_host,tcpm_pd_traffic:$green_018_review_tcpm_debug_pd_traffic,tcpm_usb_comm_false:$green_018_review_tcpm_debug_usb_comm_false,tcpm_usb_comm_true:$green_018_review_tcpm_debug_usb_comm_true,tcpc_regmap:$green_018_review_tcpc_regmap_present,tcpc_regmap_0_95:$green_018_review_tcpc_regmap_range_0_95,deferred_probe:$green_018_review_deferred_probe_listed,dp_altmode:$green_018_review_dp_altmode_active,power_refresh:$green_018_review_power_refresh_fields_present"
write_status green_module_bind_audit_018_review_next_result "$(summary_value_or_missing next_result "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE")"
write_status green_module_bind_audit_018_review_next_candidate "$(summary_value_or_missing next_candidate "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE")"
write_status green_module_bind_audit_018_review_next_action "$(summary_value_or_missing next_action "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE")"
write_status green_module_bind_audit_018_review_phone_run_authorized "$(summary_value_or_missing phone_run_authorized "$GREEN_MODULE_BIND_AUDIT_018_NEXT_ACTION_FILE")"

green_018_review_effective_authority=local_status_review
green_018_review_effective_freshness_result="$(summary_value_or_missing green_module_bind_audit_018_review_freshness_result "$STATUS_FILE")"
green_018_review_effective_next_result="$(summary_value_or_missing green_module_bind_audit_018_review_next_result "$STATUS_FILE")"
green_018_review_effective_next_candidate="$(summary_value_or_missing green_module_bind_audit_018_review_next_candidate "$STATUS_FILE")"
green_018_review_effective_phone_run_authorized="$(summary_value_or_missing green_module_bind_audit_018_review_phone_run_authorized "$STATUS_FILE")"
green_018_review_effective_waiting_supplier_active="$(summary_value_or_missing green_module_bind_audit_018_review_waiting_supplier_active "$STATUS_FILE")"
green_018_review_effective_role_switch_waiting_supplier_values="$(summary_value_or_missing green_module_bind_audit_018_review_role_switch_waiting_supplier_values "$STATUS_FILE")"
green_018_review_effective_role_switch_waiting_supplier_active="$(summary_value_or_missing green_module_bind_audit_018_review_role_switch_waiting_supplier_active "$STATUS_FILE")"
green_018_review_effective_role_switch_device_links="$(summary_value_or_missing green_module_bind_audit_018_review_role_switch_device_links "$STATUS_FILE")"
green_018_review_effective_deferred_probe_listed="$(summary_value_or_missing green_module_bind_audit_018_review_deferred_probe_listed "$STATUS_FILE")"
green_018_review_effective_discriminator_summary="$(summary_value_or_missing green_module_bind_audit_018_review_discriminator_summary "$STATUS_FILE")"
green_018_review_effective_deferred_probe_detail="$(summary_value_or_missing green_module_bind_audit_018_review_deferred_probe_detail "$STATUS_FILE")"
green_018_review_effective_deferred_probe_chain_hint="$(summary_value_or_missing green_module_bind_audit_018_review_deferred_probe_chain_hint "$STATUS_FILE")"
green_018_review_effective_deferred_probe_chain_hint_status="$(summary_value_or_missing green_module_bind_audit_018_review_deferred_probe_chain_hint_status "$STATUS_FILE")"
green_018_review_effective_waiting_supplier_paths_detail="$(summary_value_or_missing green_module_bind_audit_018_review_waiting_supplier_paths_detail "$STATUS_FILE")"
green_018_review_effective_waiting_supplier_active_detail="$(summary_value_or_missing green_module_bind_audit_018_review_waiting_supplier_active_detail "$STATUS_FILE")"
green_018_review_effective_role_switch_waiting_supplier_detail="$(summary_value_or_missing green_module_bind_audit_018_review_role_switch_waiting_supplier_detail "$STATUS_FILE")"
green_018_review_effective_role_switch_device_link_detail="$(summary_value_or_missing green_module_bind_audit_018_review_role_switch_device_link_detail "$STATUS_FILE")"
green_018_review_effective_device_link_detail="$(summary_value_or_missing green_module_bind_audit_018_review_device_link_detail "$STATUS_FILE")"
green_018_review_effective_dp_altmode_detail="$(summary_value_or_missing green_module_bind_audit_018_review_dp_altmode_detail "$STATUS_FILE")"
if [ "$green_018_review_effective_next_result" = missing ]; then
    green_018_review_effective_authority=missing
fi
if [ "$(summary_value_or_missing mustang_018_build_machine_wakeup_freshness_result "$STATUS_FILE")" = CURRENT ] &&
    [ "$(summary_value_or_missing mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_next_result "$STATUS_FILE")" != missing ] &&
    { [ "$GREEN_MODULE_BIND_AUDIT_018_REVIEW_CURRENT" != yes ] || [ "$green_018_review_effective_next_result" = missing ]; }; then
    green_018_review_effective_authority=build_machine_wakeup_wrapper
    green_018_review_effective_freshness_result="$(summary_value_or_missing mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_freshness_result "$STATUS_FILE")"
    green_018_review_effective_next_result="$(summary_value_or_missing mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_next_result "$STATUS_FILE")"
    green_018_review_effective_next_candidate="$(summary_value_or_missing mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_next_candidate "$STATUS_FILE")"
    green_018_review_effective_phone_run_authorized="$(summary_value_or_missing mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_phone_run_authorized "$STATUS_FILE")"
    green_018_review_effective_waiting_supplier_active="$(summary_value_or_missing mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_waiting_supplier_active "$STATUS_FILE")"
    green_018_review_effective_role_switch_waiting_supplier_values="$(summary_value_or_missing mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_values "$STATUS_FILE")"
    green_018_review_effective_role_switch_waiting_supplier_active="$(summary_value_or_missing mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_active "$STATUS_FILE")"
    green_018_review_effective_role_switch_device_links="$(summary_value_or_missing mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_role_switch_device_links "$STATUS_FILE")"
    green_018_review_effective_deferred_probe_listed="$(summary_value_or_missing mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_deferred_probe_listed "$STATUS_FILE")"
    green_018_review_effective_discriminator_summary="$(summary_value_or_missing mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_discriminator_summary "$STATUS_FILE")"
    green_018_review_effective_deferred_probe_detail="$(summary_value_or_missing mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_deferred_probe_detail "$STATUS_FILE")"
    green_018_review_effective_deferred_probe_chain_hint="$(summary_value_or_missing mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_deferred_probe_chain_hint "$STATUS_FILE")"
    green_018_review_effective_deferred_probe_chain_hint_status="$(summary_value_or_missing mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_deferred_probe_chain_hint_status "$STATUS_FILE")"
    green_018_review_effective_waiting_supplier_paths_detail="$(summary_value_or_missing mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_waiting_supplier_paths_detail "$STATUS_FILE")"
    green_018_review_effective_waiting_supplier_active_detail="$(summary_value_or_missing mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_waiting_supplier_active_detail "$STATUS_FILE")"
    green_018_review_effective_role_switch_waiting_supplier_detail="$(summary_value_or_missing mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_detail "$STATUS_FILE")"
    green_018_review_effective_role_switch_device_link_detail="$(summary_value_or_missing mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_role_switch_device_link_detail "$STATUS_FILE")"
    green_018_review_effective_device_link_detail="$(summary_value_or_missing mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_device_link_detail "$STATUS_FILE")"
    green_018_review_effective_dp_altmode_detail="$(summary_value_or_missing mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_dp_altmode_detail "$STATUS_FILE")"
fi
write_status green_module_bind_audit_018_review_effective_authority "$green_018_review_effective_authority"
write_status green_module_bind_audit_018_review_effective_freshness_result "$green_018_review_effective_freshness_result"
write_status green_module_bind_audit_018_review_effective_next_result "$green_018_review_effective_next_result"
write_status green_module_bind_audit_018_review_effective_next_candidate "$green_018_review_effective_next_candidate"
write_status green_module_bind_audit_018_review_effective_phone_run_authorized "$green_018_review_effective_phone_run_authorized"
write_status green_module_bind_audit_018_review_effective_waiting_supplier_active "$green_018_review_effective_waiting_supplier_active"
write_status green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_values "$green_018_review_effective_role_switch_waiting_supplier_values"
write_status green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_active "$green_018_review_effective_role_switch_waiting_supplier_active"
write_status green_module_bind_audit_018_review_effective_role_switch_device_links "$green_018_review_effective_role_switch_device_links"
write_status green_module_bind_audit_018_review_effective_deferred_probe_listed "$green_018_review_effective_deferred_probe_listed"
write_status green_module_bind_audit_018_review_effective_discriminator_summary "$green_018_review_effective_discriminator_summary"
write_status green_module_bind_audit_018_review_effective_deferred_probe_detail "$green_018_review_effective_deferred_probe_detail"
write_status green_module_bind_audit_018_review_effective_deferred_probe_chain_hint "$green_018_review_effective_deferred_probe_chain_hint"
write_status green_module_bind_audit_018_review_effective_deferred_probe_chain_hint_status "$green_018_review_effective_deferred_probe_chain_hint_status"
write_status green_module_bind_audit_018_review_effective_waiting_supplier_paths_detail "$green_018_review_effective_waiting_supplier_paths_detail"
write_status green_module_bind_audit_018_review_effective_waiting_supplier_active_detail "$green_018_review_effective_waiting_supplier_active_detail"
write_status green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_detail "$green_018_review_effective_role_switch_waiting_supplier_detail"
write_status green_module_bind_audit_018_review_effective_role_switch_device_link_detail "$green_018_review_effective_role_switch_device_link_detail"
write_status green_module_bind_audit_018_review_effective_device_link_detail "$green_018_review_effective_device_link_detail"
write_status green_module_bind_audit_018_review_effective_dp_altmode_detail "$green_018_review_effective_dp_altmode_detail"

GREEN_STATUS_FILE="$STATUS_DIR/p-green-status-for-p-mustang-$STAMP.txt"
INTAKE_STATUS_FILE="$STATUS_DIR/p-mustang-intake-$STAMP.txt"

GREEN_STATUS_SOURCE=direct_checker
GREEN_SUPERVISOR_STATUS_FILE=""
GREEN_SUPERVISOR_STATUS_CHECK_TIMEOUT_SECONDS=missing
GREEN_SUPERVISOR_FINAL_RESULT=missing
GREEN_SUPERVISOR_EXIT_STATUS=missing
GREEN_SUPERVISOR_ACTION=missing
GREEN_SUPERVISOR_ACTION_RESULT=missing
GREEN_SUPERVISOR_TERMINAL=no
GREEN_SUPERVISOR_PROGRESS_MTIME_EPOCH=missing
GREEN_SUPERVISOR_PROGRESS_AGE_SECONDS=missing
GREEN_SUPERVISOR_PROGRESS_STALE=missing
if [ -f "$GREEN_SUPERVISOR_SUMMARY" ]; then
    GREEN_SUPERVISOR_FINAL_RESULT="$(summary_value_or_missing final_result "$GREEN_SUPERVISOR_SUMMARY")"
    GREEN_SUPERVISOR_EXIT_STATUS="$(summary_value_or_missing exit_status "$GREEN_SUPERVISOR_SUMMARY")"
    GREEN_SUPERVISOR_ACTION="$(summary_value_or_missing action "$GREEN_SUPERVISOR_SUMMARY")"
    GREEN_SUPERVISOR_ACTION_RESULT="$(summary_value_or_missing action_result "$GREEN_SUPERVISOR_SUMMARY")"
    if [ "$GREEN_SUPERVISOR_FINAL_RESULT" != missing ]; then
        GREEN_SUPERVISOR_TERMINAL=yes
    fi
fi
if [ -f "$GREEN_SUPERVISOR_PROGRESS" ]; then
    GREEN_SUPERVISOR_PROGRESS_MTIME_EPOCH="$(file_mtime_epoch "$GREEN_SUPERVISOR_PROGRESS")"
    if is_uint "$GREEN_SUPERVISOR_PROGRESS_MTIME_EPOCH"; then
        NOW_EPOCH="$(date -u +%s)"
        GREEN_SUPERVISOR_PROGRESS_AGE_SECONDS=$((NOW_EPOCH - GREEN_SUPERVISOR_PROGRESS_MTIME_EPOCH))
        if [ "$GREEN_SUPERVISOR_PROGRESS_AGE_SECONDS" -lt 0 ]; then
            GREEN_SUPERVISOR_PROGRESS_AGE_SECONDS=0
        fi
        if [ "$GREEN_SUPERVISOR_PROGRESS_AGE_SECONDS" -gt "$GREEN_SUPERVISOR_MAX_AGE_SECONDS" ]; then
            GREEN_SUPERVISOR_PROGRESS_STALE=yes
        else
            GREEN_SUPERVISOR_PROGRESS_STALE=no
        fi
    else
        GREEN_SUPERVISOR_PROGRESS_STALE=unknown
    fi
    GREEN_SUPERVISOR_STATUS_CHECK_TIMEOUT_SECONDS="$(summary_value_or_missing status_check_timeout_seconds "$GREEN_SUPERVISOR_PROGRESS")"
    GREEN_SUPERVISOR_STATUS_FILE="$(summary_value status_file "$GREEN_SUPERVISOR_PROGRESS")"
    if [ -n "$GREEN_SUPERVISOR_STATUS_FILE" ] &&
        [ "$GREEN_SUPERVISOR_STATUS_FILE" != missing ] &&
        [ -f "$GREEN_SUPERVISOR_STATUS_FILE" ]; then
        GREEN_STATUS_FILE="$GREEN_SUPERVISOR_STATUS_FILE"
        GREEN_STATUS_SOURCE=supervisor_latest_progress
        write_status green_lane_status_exit_code "$(summary_value_or_missing checker_rc "$GREEN_SUPERVISOR_PROGRESS")"
        write_status green_lane_status_log "$(summary_value_or_missing log_file "$GREEN_SUPERVISOR_PROGRESS")"
    elif [ -n "$(summary_value lane_status "$GREEN_SUPERVISOR_PROGRESS")" ]; then
        GREEN_STATUS_FILE="$GREEN_SUPERVISOR_PROGRESS"
        GREEN_STATUS_SOURCE=supervisor_latest_progress_progress_only
        write_status green_lane_status_exit_code "$(summary_value_or_missing checker_rc "$GREEN_SUPERVISOR_PROGRESS")"
        write_status green_lane_status_log "$(summary_value_or_missing log_file "$GREEN_SUPERVISOR_PROGRESS")"
    fi
fi

if [ "$GREEN_STATUS_SOURCE" = direct_checker ]; then
    run_capture green_lane_status \
        "$SCRIPT_DIR/check-p-green-lane-status.sh" \
        --status-file "$GREEN_STATUS_FILE"
fi

write_status green_status_file "$GREEN_STATUS_FILE"
write_status green_status_source "$GREEN_STATUS_SOURCE"
write_status green_supervisor_progress "$GREEN_SUPERVISOR_PROGRESS"
write_status green_supervisor_summary "$GREEN_SUPERVISOR_SUMMARY"
write_status green_supervisor_status_file "${GREEN_SUPERVISOR_STATUS_FILE:-missing}"
write_status green_supervisor_status_check_timeout_seconds "$GREEN_SUPERVISOR_STATUS_CHECK_TIMEOUT_SECONDS"
write_status green_supervisor_terminal "$GREEN_SUPERVISOR_TERMINAL"
write_status green_supervisor_final_result "$GREEN_SUPERVISOR_FINAL_RESULT"
write_status green_supervisor_exit_status "$GREEN_SUPERVISOR_EXIT_STATUS"
write_status green_supervisor_action "$GREEN_SUPERVISOR_ACTION"
write_status green_supervisor_action_result "$GREEN_SUPERVISOR_ACTION_RESULT"
write_status green_supervisor_max_age_seconds "$GREEN_SUPERVISOR_MAX_AGE_SECONDS"
write_status green_supervisor_progress_mtime_epoch "$GREEN_SUPERVISOR_PROGRESS_MTIME_EPOCH"
write_status green_supervisor_progress_age_seconds "$GREEN_SUPERVISOR_PROGRESS_AGE_SECONDS"
write_status green_supervisor_progress_stale "$GREEN_SUPERVISOR_PROGRESS_STALE"
write_status green_supervisor_iteration "$(summary_value_or_missing iteration "$GREEN_SUPERVISOR_PROGRESS")"
write_status green_supervisor_last_action "$(summary_value_or_missing last_action "$GREEN_SUPERVISOR_PROGRESS")"
write_status green_supervisor_last_action_result "$(summary_value_or_missing last_action_result "$GREEN_SUPERVISOR_PROGRESS")"
write_status green_lane_status "$(summary_value lane_status "$GREEN_STATUS_FILE")"
write_status green_recapture_result "$(summary_value recapture_result "$GREEN_STATUS_FILE")"
write_status green_qualification_result "$(summary_value qualification_result "$GREEN_STATUS_FILE")"
write_status green_max77759_result "$(summary_value max77759_result "$GREEN_STATUS_FILE")"
write_status green_max77759_gate_gap_count "$(summary_value max77759_gate_gap_count "$GREEN_STATUS_FILE")"
write_status green_d6_audit_result "$(summary_value_or_missing d6_audit_result "$GREEN_STATUS_FILE")"
write_status green_d6_audit_gap_count "$(summary_value_or_missing d6_audit_gap_count "$GREEN_STATUS_FILE")"
write_status green_d6_audit_pass_count "$(summary_value_or_missing d6_audit_pass_count "$GREEN_STATUS_FILE")"

GREEN_NEXT_OPERATOR_ACTION="$(summary_value next_operator_action "$GREEN_STATUS_FILE")"
if [ -z "$GREEN_NEXT_OPERATOR_ACTION" ]; then
    GREEN_NEXT_OPERATOR_ACTION=review_green_status_file
    case "$(summary_value lane_status "$GREEN_STATUS_FILE")" in
        BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER)
            GREEN_NEXT_OPERATOR_ACTION=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader
            ;;
        READY_FOR_RECAPTURE_AND_QUALIFICATION_CHAIN)
            GREEN_NEXT_OPERATOR_ACTION=run_p_green_postrestore_qualification_chain_execute
            ;;
        READY_FOR_BOOTLOADER_ONLY_RECAPTURE)
            GREEN_NEXT_OPERATOR_ACTION=run_p_green_bootloader_recapture_then_authorize_adb
            ;;
        READY_FOR_MAX77759_ATTENDED_GATE)
            GREEN_NEXT_OPERATOR_ACTION=operator_attended_p_green_max77759_handoff_then_board_review
            ;;
        BLOCKED_TARGET_ABSENT)
            GREEN_NEXT_OPERATOR_ACTION=reconnect_green_to_build_machine_or_place_in_bootloader
            ;;
    esac
fi
case "$GREEN_STATUS_SOURCE:$GREEN_SUPERVISOR_PROGRESS_STALE" in
    supervisor_latest_progress*:yes)
        if [ "$GREEN_SUPERVISOR_TERMINAL" != yes ]; then
            GREEN_NEXT_OPERATOR_ACTION=check_or_restart_p_green_supervisor
        fi
        ;;
esac
case "$GREEN_SUPERVISOR_FINAL_RESULT:$GREEN_NEXT_OPERATOR_ACTION" in
    PASS_QUALIFICATION_SMOKE:none|PASS_QUALIFICATION_SMOKE:review_green_status_file|PASS_QUALIFICATION_SMOKE:run_p_green_postrestore_qualification_chain_execute)
        GREEN_NEXT_OPERATOR_ACTION=wait_for_p_green_max77759_attended_gate_or_board_review
        ;;
esac
write_status green_next_operator_action "$GREEN_NEXT_OPERATOR_ACTION"

intake_args=(
    --status-file "$INTAKE_STATUS_FILE"
    --green-status-file "$GREEN_STATUS_FILE"
)
if [ "$GREEN_MAX77759_REVIEW_LOG_EXPLICIT" = yes ]; then
    intake_args+=(--green-max77759-review-log "$GREEN_MAX77759_REVIEW_LOG")
fi
if [ "$CHECK_DEVICE" = yes ]; then
    intake_args+=(--check-device)
fi

run_capture mustang_intake \
    "$SCRIPT_DIR/check-p-mustang-max77759-intake.sh" \
    "${intake_args[@]}"

write_status intake_status_file "$INTAKE_STATUS_FILE"
write_status intake_result "$(summary_value intake_result "$INTAKE_STATUS_FILE")"
write_status intake_gate_result "$(summary_value gate_result "$INTAKE_STATUS_FILE")"
write_status intake_candidate_scan_result "$(summary_value_or_missing candidate_scan_result "$INTAKE_STATUS_FILE")"
write_status intake_candidate_scan_scanned "$(summary_value_or_missing candidate_scan_scanned "$INTAKE_STATUS_FILE")"
write_status intake_candidate_scan_ready "$(summary_value_or_missing candidate_scan_ready "$INTAKE_STATUS_FILE")"
write_status intake_candidate_scan_malformed "$(summary_value_or_missing candidate_scan_malformed "$INTAKE_STATUS_FILE")"
write_status intake_candidate_scan_log "$(summary_value_or_missing candidate_scan_log "$INTAKE_STATUS_FILE")"
write_status intake_artifact_gaps "$(summary_value artifact_gaps "$INTAKE_STATUS_FILE")"
write_status intake_gap_count "$(summary_value gap_count "$INTAKE_STATUS_FILE")"
write_status intake_pass_count "$(summary_value pass_count "$INTAKE_STATUS_FILE")"
write_status intake_exit_status "$(summary_value exit_status "$INTAKE_STATUS_FILE")"
write_status d6_manifest "$(summary_value_or_missing d6_manifest "$INTAKE_STATUS_FILE")"
write_status d6_rootfs_bundle "$(summary_value_or_missing rootfs_bundle "$INTAKE_STATUS_FILE")"
write_status d6_rootfs_expected_source_ref "$(summary_value_or_missing rootfs_expected_source_ref "$INTAKE_STATUS_FILE")"
write_status d6_rootfs_expected_doc_path "$(summary_value_or_missing rootfs_expected_doc_path "$INTAKE_STATUS_FILE")"
write_status green_max77759_review_log "$(summary_value green_max77759_review_log "$INTAKE_STATUS_FILE")"
write_status green_max77759_review_requested_log "$(summary_value_or_missing green_max77759_review_requested_log "$INTAKE_STATUS_FILE")"
write_status green_max77759_review_result "$(summary_value green_max77759_review_result "$INTAKE_STATUS_FILE")"
write_status green_max77759_review_pass_count "$(summary_value green_max77759_review_pass_count "$INTAKE_STATUS_FILE")"
write_status green_max77759_review_gap_count "$(summary_value green_max77759_review_gap_count "$INTAKE_STATUS_FILE")"
write_status green_max77759_review_candidate_verdict "$(summary_value green_max77759_review_candidate_verdict "$INTAKE_STATUS_FILE")"
write_status green_max77759_review_candidate_downstream "$(summary_value green_max77759_review_candidate_downstream "$INTAKE_STATUS_FILE")"
write_status green_max77759_review_candidate_hid "$(summary_value green_max77759_review_candidate_hid "$INTAKE_STATUS_FILE")"
write_status green_max77759_review_candidate_input "$(summary_value green_max77759_review_candidate_input "$INTAKE_STATUS_FILE")"
write_status green_max77759_review_candidate_usb_comm_true "$(summary_value green_max77759_review_candidate_usb_comm_true "$INTAKE_STATUS_FILE")"
write_status green_max77759_review_passed "$(summary_value green_max77759_review_passed "$INTAKE_STATUS_FILE")"
write_status d6_audit_result "$(summary_value d6_audit_result "$INTAKE_STATUS_FILE")"
write_status d6_audit_source_ref "$(summary_value_or_missing d6_audit_source_ref "$INTAKE_STATUS_FILE")"
write_status d6_audit_source_ref_status "$(summary_value_or_missing d6_audit_source_ref_status "$INTAKE_STATUS_FILE")"
write_status d6_audit_gap_count "$(summary_value d6_audit_gap_count "$INTAKE_STATUS_FILE")"
write_status d6_audit_gap_keys "$(summary_value_or_missing d6_audit_gap_keys "$INTAKE_STATUS_FILE")"
write_status d6_audit_minimum_next_step "$(summary_value_or_missing d6_audit_minimum_next_step "$INTAKE_STATUS_FILE")"
write_status d6_objective "$(summary_value_or_missing d6_objective "$INTAKE_STATUS_FILE")"
write_status d6_required_deliverables "$(summary_value_or_missing d6_required_deliverables "$INTAKE_STATUS_FILE")"
write_status d6_required_evidence_paths "$(summary_value_or_missing d6_required_evidence_paths "$INTAKE_STATUS_FILE")"
write_status d6_completion_missing_requirements "$(summary_value_or_missing d6_completion_missing_requirements "$INTAKE_STATUS_FILE")"
write_status d6_completion_audit_status "$(summary_value_or_missing d6_completion_audit_status "$INTAKE_STATUS_FILE")"
write_status d6_prompt_to_artifact_checklist_items "$(summary_value_or_missing d6_prompt_to_artifact_checklist_items "$INTAKE_STATUS_FILE")"
write_status d6_checklist_lane_identity_status "$(summary_value_or_missing d6_checklist_lane_identity_status "$INTAKE_STATUS_FILE")"
write_status d6_checklist_expose_kernel_active_status "$(summary_value_or_missing d6_checklist_expose_kernel_active_status "$INTAKE_STATUS_FILE")"
write_status d6_checklist_expose_pid1_status "$(summary_value_or_missing d6_checklist_expose_pid1_status "$INTAKE_STATUS_FILE")"
write_status d6_checklist_no_stock_init_status "$(summary_value_or_missing d6_checklist_no_stock_init_status "$INTAKE_STATUS_FILE")"
write_status d6_checklist_host_repeatable_boot_status "$(summary_value_or_missing d6_checklist_host_repeatable_boot_status "$INTAKE_STATUS_FILE")"
write_status d6_checklist_built_in_display_text_status "$(summary_value_or_missing d6_checklist_built_in_display_text_status "$INTAKE_STATUS_FILE")"
write_status d6_checklist_keyboard_shell_input_status "$(summary_value_or_missing d6_checklist_keyboard_shell_input_status "$INTAKE_STATUS_FILE")"
write_status d6_checklist_rootfs_bundle_review_status "$(summary_value_or_missing d6_checklist_rootfs_bundle_review_status "$INTAKE_STATUS_FILE")"
write_status d6_checklist_rootfs_write_readback_status "$(summary_value_or_missing d6_checklist_rootfs_write_readback_status "$INTAKE_STATUS_FILE")"
write_status d6_checklist_reboot_persistence_status "$(summary_value_or_missing d6_checklist_reboot_persistence_status "$INTAKE_STATUS_FILE")"
write_status d6_checklist_power_cycle_persistence_status "$(summary_value_or_missing d6_checklist_power_cycle_persistence_status "$INTAKE_STATUS_FILE")"
write_status d6_checklist_image_source_partition_recovery_doc_status "$(summary_value_or_missing d6_checklist_image_source_partition_recovery_doc_status "$INTAKE_STATUS_FILE")"
write_status d6_checklist_non_operator_reproduction_status "$(summary_value_or_missing d6_checklist_non_operator_reproduction_status "$INTAKE_STATUS_FILE")"
write_status d6_checklist_evidence_control_transition_status "$(summary_value_or_missing d6_checklist_evidence_control_transition_status "$INTAKE_STATUS_FILE")"
write_status d6_audit_log "$(summary_value_or_missing d6_audit_log "$INTAKE_STATUS_FILE")"
write_status d6_audit_pass_count "$(summary_value d6_audit_pass_count "$INTAKE_STATUS_FILE")"
write_status d6_audit_exit_status "$(summary_value d6_audit_exit_status "$INTAKE_STATUS_FILE")"

D6_EFFECTIVE_AUTHORITY=p_mustang_intake
D6_EFFECTIVE_RESULT="$(summary_value d6_audit_result "$STATUS_FILE")"
D6_EFFECTIVE_SOURCE_REF="$(summary_value d6_audit_source_ref "$STATUS_FILE")"
D6_EFFECTIVE_SOURCE_REF_STATUS="$(summary_value d6_audit_source_ref_status "$STATUS_FILE")"
D6_EFFECTIVE_PASS_COUNT="$(summary_value d6_audit_pass_count "$STATUS_FILE")"
D6_EFFECTIVE_GAP_COUNT="$(summary_value d6_audit_gap_count "$STATUS_FILE")"
D6_EFFECTIVE_GAP_KEYS="$(summary_value d6_audit_gap_keys "$STATUS_FILE")"
D6_EFFECTIVE_LOG="$(summary_value d6_audit_log "$STATUS_FILE")"
D6_EFFECTIVE_MINIMUM_NEXT_STEP="$(summary_value d6_audit_minimum_next_step "$STATUS_FILE")"
D6_EFFECTIVE_OBJECTIVE="$(summary_value d6_objective "$STATUS_FILE")"
D6_EFFECTIVE_REQUIRED_DELIVERABLES="$(summary_value d6_required_deliverables "$STATUS_FILE")"
D6_EFFECTIVE_REQUIRED_EVIDENCE_PATHS="$(summary_value d6_required_evidence_paths "$STATUS_FILE")"
D6_EFFECTIVE_COMPLETION_MISSING_REQUIREMENTS="$(summary_value d6_completion_missing_requirements "$STATUS_FILE")"
D6_EFFECTIVE_COMPLETION_AUDIT_STATUS="$(summary_value d6_completion_audit_status "$STATUS_FILE")"
if [ -z "$D6_EFFECTIVE_MINIMUM_NEXT_STEP" ]; then
    D6_EFFECTIVE_MINIMUM_NEXT_STEP=missing
fi
if [ -z "$D6_EFFECTIVE_RESULT" ] || [ "$D6_EFFECTIVE_RESULT" = missing ]; then
    D6_EFFECTIVE_AUTHORITY=missing
fi
WAKEUP_FRESHNESS_RESULT="$(summary_value mustang_018_build_machine_wakeup_freshness_result "$STATUS_FILE")"
WAKEUP_REMOTE_D6_RESULT="$(summary_value mustang_018_build_machine_wakeup_remote_d6_audit_result "$STATUS_FILE")"
WAKEUP_REMOTE_D6_SOURCE_REF="$(summary_value mustang_018_build_machine_wakeup_remote_d6_audit_source_ref "$STATUS_FILE")"
WAKEUP_REMOTE_D6_SOURCE_REF_STATUS="$(summary_value mustang_018_build_machine_wakeup_remote_d6_audit_source_ref_status "$STATUS_FILE")"
WAKEUP_REMOTE_D6_PASS_COUNT="$(summary_value mustang_018_build_machine_wakeup_remote_d6_audit_pass_count "$STATUS_FILE")"
WAKEUP_REMOTE_D6_GAP_COUNT="$(summary_value mustang_018_build_machine_wakeup_remote_d6_audit_gap_count "$STATUS_FILE")"
WAKEUP_REMOTE_D6_GAP_KEYS="$(summary_value mustang_018_build_machine_wakeup_remote_d6_audit_gap_keys "$STATUS_FILE")"
WAKEUP_REMOTE_D6_LOG="$(summary_value mustang_018_build_machine_wakeup_remote_d6_audit_log "$STATUS_FILE")"
WAKEUP_REMOTE_D6_AUDIT_NEXT_STEP="$(summary_value mustang_018_build_machine_wakeup_remote_d6_audit_minimum_next_step "$STATUS_FILE")"
WAKEUP_REMOTE_D6_NEXT_STEP="$(summary_value mustang_018_build_machine_wakeup_remote_d6_gap_minimum_next_step "$STATUS_FILE")"
WAKEUP_REMOTE_D6_OBJECTIVE="$(summary_value mustang_018_build_machine_wakeup_remote_d6_objective "$STATUS_FILE")"
WAKEUP_REMOTE_D6_REQUIRED_DELIVERABLES="$(summary_value mustang_018_build_machine_wakeup_remote_d6_required_deliverables "$STATUS_FILE")"
WAKEUP_REMOTE_D6_REQUIRED_EVIDENCE_PATHS="$(summary_value mustang_018_build_machine_wakeup_remote_d6_required_evidence_paths "$STATUS_FILE")"
WAKEUP_REMOTE_D6_COMPLETION_MISSING_REQUIREMENTS="$(summary_value mustang_018_build_machine_wakeup_remote_d6_completion_missing_requirements "$STATUS_FILE")"
WAKEUP_REMOTE_D6_COMPLETION_AUDIT_STATUS="$(summary_value mustang_018_build_machine_wakeup_remote_d6_completion_audit_status "$STATUS_FILE")"
case "${D6_EFFECTIVE_RESULT:-missing}:$WAKEUP_FRESHNESS_RESULT:$WAKEUP_REMOTE_D6_RESULT" in
    missing:CURRENT:FAIL_*|missing:CURRENT:PASS_*|:CURRENT:FAIL_*|:CURRENT:PASS_*)
        D6_EFFECTIVE_AUTHORITY=build_machine_wakeup_wrapper
        D6_EFFECTIVE_RESULT="$WAKEUP_REMOTE_D6_RESULT"
        D6_EFFECTIVE_SOURCE_REF="$WAKEUP_REMOTE_D6_SOURCE_REF"
        D6_EFFECTIVE_SOURCE_REF_STATUS="$WAKEUP_REMOTE_D6_SOURCE_REF_STATUS"
        D6_EFFECTIVE_PASS_COUNT="$WAKEUP_REMOTE_D6_PASS_COUNT"
        D6_EFFECTIVE_GAP_COUNT="$WAKEUP_REMOTE_D6_GAP_COUNT"
        D6_EFFECTIVE_GAP_KEYS="$WAKEUP_REMOTE_D6_GAP_KEYS"
        D6_EFFECTIVE_LOG="$WAKEUP_REMOTE_D6_LOG"
        D6_EFFECTIVE_OBJECTIVE="$WAKEUP_REMOTE_D6_OBJECTIVE"
        D6_EFFECTIVE_REQUIRED_DELIVERABLES="$WAKEUP_REMOTE_D6_REQUIRED_DELIVERABLES"
        D6_EFFECTIVE_REQUIRED_EVIDENCE_PATHS="$WAKEUP_REMOTE_D6_REQUIRED_EVIDENCE_PATHS"
        D6_EFFECTIVE_COMPLETION_MISSING_REQUIREMENTS="$WAKEUP_REMOTE_D6_COMPLETION_MISSING_REQUIREMENTS"
        D6_EFFECTIVE_COMPLETION_AUDIT_STATUS="$WAKEUP_REMOTE_D6_COMPLETION_AUDIT_STATUS"
        D6_EFFECTIVE_MINIMUM_NEXT_STEP=missing
        ;;
esac
if [ "$WAKEUP_FRESHNESS_RESULT" = CURRENT ] && [ -n "$WAKEUP_REMOTE_D6_AUDIT_NEXT_STEP" ] && [ "$WAKEUP_REMOTE_D6_AUDIT_NEXT_STEP" != missing ]; then
    D6_EFFECTIVE_MINIMUM_NEXT_STEP="$WAKEUP_REMOTE_D6_AUDIT_NEXT_STEP"
elif [ "$WAKEUP_FRESHNESS_RESULT" = CURRENT ] && [ -n "$WAKEUP_REMOTE_D6_NEXT_STEP" ] && [ "$WAKEUP_REMOTE_D6_NEXT_STEP" != missing ]; then
    D6_EFFECTIVE_MINIMUM_NEXT_STEP="$WAKEUP_REMOTE_D6_NEXT_STEP"
elif [ -z "$D6_EFFECTIVE_MINIMUM_NEXT_STEP" ] || [ "$D6_EFFECTIVE_MINIMUM_NEXT_STEP" = missing ]; then
    D6_EFFECTIVE_MINIMUM_NEXT_STEP="$(d6_minimum_next_step_from_gap_keys "$D6_EFFECTIVE_GAP_KEYS")"
fi
write_status d6_audit_effective_authority "$D6_EFFECTIVE_AUTHORITY"
write_status d6_audit_effective_result "${D6_EFFECTIVE_RESULT:-missing}"
write_status d6_audit_effective_source_ref "${D6_EFFECTIVE_SOURCE_REF:-missing}"
write_status d6_audit_effective_source_ref_status "${D6_EFFECTIVE_SOURCE_REF_STATUS:-missing}"
write_status d6_audit_effective_pass_count "${D6_EFFECTIVE_PASS_COUNT:-missing}"
write_status d6_audit_effective_gap_count "${D6_EFFECTIVE_GAP_COUNT:-missing}"
write_status d6_audit_effective_gap_keys "${D6_EFFECTIVE_GAP_KEYS:-missing}"
write_status d6_audit_effective_log "${D6_EFFECTIVE_LOG:-missing}"
write_status d6_audit_effective_minimum_next_step "$D6_EFFECTIVE_MINIMUM_NEXT_STEP"
write_status d6_effective_objective "${D6_EFFECTIVE_OBJECTIVE:-missing}"
write_status d6_effective_required_deliverables "${D6_EFFECTIVE_REQUIRED_DELIVERABLES:-missing}"
write_status d6_effective_required_evidence_paths "${D6_EFFECTIVE_REQUIRED_EVIDENCE_PATHS:-missing}"
write_status d6_effective_completion_missing_requirements "${D6_EFFECTIVE_COMPLETION_MISSING_REQUIREMENTS:-missing}"
write_status d6_effective_completion_audit_status "${D6_EFFECTIVE_COMPLETION_AUDIT_STATUS:-missing}"

GREEN_LANE_STATUS="$(summary_value green_lane_status "$STATUS_FILE")"
INTAKE_RESULT="$(summary_value intake_result "$STATUS_FILE")"
INTAKE_EXIT_STATUS="$(summary_value intake_exit_status "$STATUS_FILE")"
MUSTANG_018_RESULT="$(summary_value mustang_018_result "$STATUS_FILE")"
MUSTANG_018_GATE_GAP_COUNT="$(summary_value mustang_018_gate_gap_count "$STATUS_FILE")"
MUSTANG_018_ATTENDED_PREFLIGHT_STATUS="$(summary_value mustang_018_attended_preflight_status "$STATUS_FILE")"
MUSTANG_018_ATTENDED_PREFLIGHT_GAPS="$(summary_value mustang_018_attended_preflight_gaps "$STATUS_FILE")"
GREEN_MAX77759_REVIEW_RESULT="$(summary_value green_max77759_review_result "$STATUS_FILE")"

LANE_STATUS=UNKNOWN
EXIT_STATUS=3

case "$INTAKE_RESULT" in
    READY_FOR_BOARD_REVIEW_NOT_PHONE_APPROVAL)
        LANE_STATUS=READY_FOR_BOARD_REVIEW_NOT_PHONE_APPROVAL
        EXIT_STATUS=0
        ;;
    ERROR_*)
        LANE_STATUS="$INTAKE_RESULT"
        EXIT_STATUS=1
        ;;
    BLOCKED_NO_READY_GREEN_CANDIDATE)
        case "$GREEN_LANE_STATUS" in
            BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER)
                LANE_STATUS=BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
                ;;
            READY_FOR_RECAPTURE_AND_QUALIFICATION_CHAIN)
                LANE_STATUS=BLOCKED_GREEN_READY_FOR_RECAPTURE_AND_QUALIFICATION
                ;;
            READY_FOR_BOOTLOADER_ONLY_RECAPTURE)
                LANE_STATUS=BLOCKED_GREEN_READY_FOR_BOOTLOADER_RECAPTURE
                ;;
            READY_FOR_MAX77759_ATTENDED_GATE)
                LANE_STATUS=BLOCKED_GREEN_READY_FOR_MAX77759_ATTENDED_RUN
                ;;
            STATUS_CHECK_TIMEOUT)
                LANE_STATUS=BLOCKED_GREEN_STATUS_CHECK_TIMEOUT
                ;;
            *)
                LANE_STATUS=BLOCKED_NO_READY_GREEN_CANDIDATE
                ;;
        esac
        EXIT_STATUS=3
        ;;
    BLOCKED_GREEN_MAX77759_REVIEW_REQUIRED)
        LANE_STATUS=BLOCKED_GREEN_MAX77759_REVIEW_REQUIRED
        EXIT_STATUS=3
        ;;
    BLOCKED_GREEN_MAX77759_REVIEWED_NEGATIVE)
        LANE_STATUS=BLOCKED_GREEN_MAX77759_REVIEWED_NEGATIVE
        EXIT_STATUS=3
        ;;
    *)
        if [ "$INTAKE_EXIT_STATUS" = 0 ]; then
            LANE_STATUS=READY_FOR_BOARD_REVIEW_NOT_PHONE_APPROVAL
            EXIT_STATUS=0
        elif [ "$INTAKE_EXIT_STATUS" = 1 ]; then
            LANE_STATUS=ERROR_INTAKE_CHECK
            EXIT_STATUS=1
        else
            LANE_STATUS=BLOCKED_UNKNOWN
            EXIT_STATUS=3
        fi
        ;;
esac

# The old Green/MAX77759 intake artifacts are not the current Porcelain phone
# path once their reviewed result is the known negative split and 018 is ready.
case "$INTAKE_RESULT:$GREEN_MAX77759_REVIEW_RESULT:$MUSTANG_018_RESULT:$MUSTANG_018_GATE_GAP_COUNT" in
    ERROR_ARTIFACT_GAPS:FAIL_MATCHES_BASELINE_SPLIT:DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE:0)
        LANE_STATUS=BLOCKED_GREEN_MAX77759_REVIEWED_NEGATIVE
        EXIT_STATUS=3
        ;;
esac

case "$GREEN_SUPERVISOR_FINAL_RESULT" in
    PASS_QUALIFICATION_SMOKE)
        if [ "$LANE_STATUS" = BLOCKED_GREEN_READY_FOR_RECAPTURE_AND_QUALIFICATION ] ||
            [ "$LANE_STATUS" = BLOCKED_NO_READY_GREEN_CANDIDATE ]; then
            LANE_STATUS=BLOCKED_GREEN_QUALIFIED_WAIT_MAX77759
        fi
        ;;
    FAIL_*|ERROR_*)
        LANE_STATUS=BLOCKED_GREEN_SUPERVISOR_FINAL_ERROR
        ;;
esac

case "$GREEN_STATUS_SOURCE:$GREEN_SUPERVISOR_PROGRESS_STALE:$GREEN_SUPERVISOR_TERMINAL" in
    supervisor_latest_progress*:yes:no)
        LANE_STATUS=BLOCKED_GREEN_SUPERVISOR_STALE
        ;;
esac

NEXT_P_MUSTANG_ACTION=review_p_mustang_status
case "$LANE_STATUS:$MUSTANG_018_RESULT:$MUSTANG_018_GATE_GAP_COUNT" in
    BLOCKED_GREEN_MAX77759_REVIEWED_NEGATIVE:DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE:0)
        case "$MUSTANG_018_ATTENDED_PREFLIGHT_STATUS" in
            READY_FOR_018_ATTENDED_EXECUTE)
                LANE_STATUS=READY_FOR_P_MUSTANG_018_ATTENDED_EXECUTE
                EXIT_STATUS=0
                NEXT_P_MUSTANG_ACTION=run_p_mustang_018_attended_execute
                ;;
            BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING)
                case ",$MUSTANG_018_ATTENDED_PREFLIGHT_GAPS," in
                    *,board_*_lane_[NP]-*,*|*,lock_*_lane_[NP]-*,*)
                        LANE_STATUS=BLOCKED_P_MUSTANG_018_OTHER_LANE_CLAIMS_OR_LOCKS
                        NEXT_P_MUSTANG_ACTION=wait_for_other_lane_claims_release_then_claim_p_mustang_018
                        ;;
                    *)
                        case "${BOARD_OPERATOR_STATUS:-missing}" in
                            missing|-)
                                LANE_STATUS=BLOCKED_OPERATOR_STATUS_MISSING_018_READY
                                NEXT_P_MUSTANG_ACTION=set_operator_status_then_claim_p_mustang_018
                                ;;
                            *)
                                LANE_STATUS=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
                                NEXT_P_MUSTANG_ACTION=wait_for_operator_then_claim_and_run_p_mustang_018
                                ;;
                        esac
                        ;;
                esac
                EXIT_STATUS=3
                ;;
            BLOCKED_018_GATES)
                LANE_STATUS=BLOCKED_P_MUSTANG_018_GATES
                EXIT_STATUS=3
                NEXT_P_MUSTANG_ACTION=refresh_p_mustang_018_dry_run_or_status_source_ref
                ;;
            BLOCKED_018_CLAIMS_OR_LOCKS)
                case ",$MUSTANG_018_ATTENDED_PREFLIGHT_GAPS," in
                    *,board_*_lane_[NP]-*,*|*,lock_*_lane_[NP]-*,*)
                        LANE_STATUS=BLOCKED_P_MUSTANG_018_OTHER_LANE_CLAIMS_OR_LOCKS
                        NEXT_P_MUSTANG_ACTION=wait_for_other_lane_claims_release_then_claim_p_mustang_018
                        ;;
                    *)
                        LANE_STATUS=BLOCKED_P_MUSTANG_018_CLAIMS_OR_LOCKS
                        NEXT_P_MUSTANG_ACTION=claim_operator_hub_build_machine_pixel_write_and_write_matching_locks
                        ;;
                esac
                EXIT_STATUS=3
                ;;
            *)
                LANE_STATUS=BLOCKED_P_MUSTANG_018_PREFLIGHT_UNKNOWN
                EXIT_STATUS=3
                NEXT_P_MUSTANG_ACTION=review_p_mustang_018_attended_preflight_status
                ;;
        esac
        ;;
    *:DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE:0)
        NEXT_P_MUSTANG_ACTION=review_intake_status_then_claim_p_mustang_018_if_board_permits
        ;;
    *)
        NEXT_P_MUSTANG_ACTION=keep_porcelain_stock_and_review_018_dry_run_gates
        ;;
esac

write_status next_p_mustang_action "$NEXT_P_MUSTANG_ACTION"
write_status lane_status "$LANE_STATUS"
write_status exit_status "$EXIT_STATUS"
ln -sfn "$(basename "$STATUS_FILE")" "$STATUS_DIR/latest.txt"

cat "$STATUS_FILE"
exit "$EXIT_STATUS"
