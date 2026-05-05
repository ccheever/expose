#!/bin/bash
# Expose OS - create a no-device P-MUSTANG 018 review/next-action packet.
# @ref LLP 0134#p-mustang - reviewed Porcelain 018 evidence gates any successor.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
REVIEWER="${P_MUSTANG_018_REVIEWER:-$SCRIPT_DIR/review-p-mustang-module-bind-audit-018.sh}"
CLASSIFIER="${P_MUSTANG_018_CLASSIFIER:-$SCRIPT_DIR/classify-p-mustang-018-review-next-action.sh}"

usage() {
    cat >&2 <<'EOF'
Usage:
  scripts/review-p-mustang-018-and-plan-next.sh [--output-dir DIR] [reviewer args...]

Runs the P-MUSTANG 018 reviewer and next-action classifier, then writes:

  review.txt
  review.stderr.txt
  next-action.txt
  next-action.stderr.txt
  summary.txt

This is read-only and does not inspect or touch a phone. Reviewer arguments are
passed through unchanged, so these forms work:

  --wrapper-summary FILE
  --run-summary FILE
  --evidence-dir DIR

Environment:
  EXPOSE_BUILD_ROOT         Defaults to $HOME/expose-build.
  P_MUSTANG_018_REVIEWER   Test override for the reviewer command.
  P_MUSTANG_018_CLASSIFIER Test override for the classifier command.
EOF
}

OUTPUT_DIR=""
REVIEW_ARGS=()

while [ "$#" -gt 0 ]; do
    case "$1" in
        --output-dir)
            [ "$#" -ge 2 ] || { echo "ERROR: --output-dir requires a value." >&2; exit 2; }
            OUTPUT_DIR="$2"
            shift 2
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            REVIEW_ARGS+=("$1")
            shift
            ;;
    esac
done

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUTPUT_ROOT=""
if [ -z "$OUTPUT_DIR" ]; then
    OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-review-packets"
    OUTPUT_DIR="$OUTPUT_ROOT/$STAMP"
fi

mkdir -p "$OUTPUT_DIR"

REVIEW_FILE="$OUTPUT_DIR/review.txt"
REVIEW_STDERR="$OUTPUT_DIR/review.stderr.txt"
NEXT_ACTION_FILE="$OUTPUT_DIR/next-action.txt"
NEXT_ACTION_STDERR="$OUTPUT_DIR/next-action.stderr.txt"
SUMMARY_FILE="$OUTPUT_DIR/summary.txt"

value_from() {
    local key="$1"
    local file="$2"
    local value

    value="$(awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$file" 2>/dev/null | tr -d '\r')"
    if [ -n "$value" ]; then
        printf '%s\n' "$value"
    else
        printf 'missing\n'
    fi
}

set +e
if [ "${#REVIEW_ARGS[@]}" -eq 0 ]; then
    "$REVIEWER" >"$REVIEW_FILE" 2>"$REVIEW_STDERR"
else
    "$REVIEWER" "${REVIEW_ARGS[@]}" >"$REVIEW_FILE" 2>"$REVIEW_STDERR"
fi
review_exit_code=$?
"$CLASSIFIER" "$REVIEW_FILE" >"$NEXT_ACTION_FILE" 2>"$NEXT_ACTION_STDERR"
classifier_exit_code=$?
set -e

review_result="$(value_from result "$REVIEW_FILE")"
review_verdict="$(value_from verdict "$REVIEW_FILE")"
review_gap_count="$(value_from gap_count "$REVIEW_FILE")"
next_result="$(value_from next_result "$NEXT_ACTION_FILE")"
next_candidate="$(value_from next_candidate "$NEXT_ACTION_FILE")"
next_action="$(value_from next_action "$NEXT_ACTION_FILE")"
board_review_required="$(value_from board_review_required "$NEXT_ACTION_FILE")"
phone_run_authorized="$(value_from phone_run_authorized "$NEXT_ACTION_FILE")"
power_refresh_fields_present="$(value_from power_refresh_fields_present "$NEXT_ACTION_FILE")"
deferred_probe_listed="$(value_from deferred_probe_listed "$NEXT_ACTION_FILE")"
waiting_supplier_active="$(value_from waiting_supplier_active "$NEXT_ACTION_FILE")"
role_switch_waiting_supplier_values="$(value_from role_switch_waiting_supplier_values "$NEXT_ACTION_FILE")"
role_switch_waiting_supplier_active="$(value_from role_switch_waiting_supplier_active "$NEXT_ACTION_FILE")"
role_switch_device_links="$(value_from role_switch_device_links "$NEXT_ACTION_FILE")"
dp_altmode_active="$(value_from dp_altmode_active "$NEXT_ACTION_FILE")"
tcpm_debug_mux_host="$(value_from tcpm_debug_mux_host "$NEXT_ACTION_FILE")"
tcpm_debug_pd_traffic="$(value_from tcpm_debug_pd_traffic "$NEXT_ACTION_FILE")"
tcpm_debug_usb_comm_false="$(value_from tcpm_debug_usb_comm_false "$NEXT_ACTION_FILE")"
tcpm_debug_usb_comm_true="$(value_from tcpm_debug_usb_comm_true "$NEXT_ACTION_FILE")"
tcpc_regmap_present="$(value_from tcpc_regmap_present "$NEXT_ACTION_FILE")"
tcpc_regmap_range_0_95="$(value_from tcpc_regmap_range_0_95 "$NEXT_ACTION_FILE")"
regulator_class_present="$(value_from regulator_class_present "$NEXT_ACTION_FILE")"
regulator_2_present="$(value_from regulator_2_present "$NEXT_ACTION_FILE")"
fixed_usb_vreg_paths="$(value_from fixed_usb_vreg_paths "$NEXT_ACTION_FILE")"
usb_power_uevent_present="$(value_from usb_power_uevent_present "$NEXT_ACTION_FILE")"
tcpm_power_uevent_present="$(value_from tcpm_power_uevent_present "$NEXT_ACTION_FILE")"
usb_voltage_current_present="$(value_from usb_voltage_current_present "$NEXT_ACTION_FILE")"
tcpm_voltage_current_present="$(value_from tcpm_voltage_current_present "$NEXT_ACTION_FILE")"
deferred_probe_detail="$(value_from deferred_probe_detail "$NEXT_ACTION_FILE")"
deferred_probe_chain_hint="$(value_from deferred_probe_chain_hint "$NEXT_ACTION_FILE")"
deferred_probe_chain_hint_status="$(value_from deferred_probe_chain_hint_status "$NEXT_ACTION_FILE")"
waiting_supplier_paths_detail="$(value_from waiting_supplier_paths_detail "$NEXT_ACTION_FILE")"
waiting_supplier_active_detail="$(value_from waiting_supplier_active_detail "$NEXT_ACTION_FILE")"
role_switch_waiting_supplier_detail="$(value_from role_switch_waiting_supplier_detail "$NEXT_ACTION_FILE")"
role_switch_device_link_detail="$(value_from role_switch_device_link_detail "$NEXT_ACTION_FILE")"
device_link_detail="$(value_from device_link_detail "$NEXT_ACTION_FILE")"
dp_altmode_detail="$(value_from dp_altmode_detail "$NEXT_ACTION_FILE")"

packet_result="$next_result"
if [ "$packet_result" = missing ]; then
    packet_result=ERROR_REVIEW_PACKET
fi

cat >"$SUMMARY_FILE" <<EOF
packet_result=$packet_result
review_file=$REVIEW_FILE
review_stderr_file=$REVIEW_STDERR
next_action_file=$NEXT_ACTION_FILE
next_action_stderr_file=$NEXT_ACTION_STDERR
review_exit_code=$review_exit_code
classifier_exit_code=$classifier_exit_code
review_result=$review_result
review_verdict=$review_verdict
review_gap_count=$review_gap_count
next_result=$next_result
next_candidate=$next_candidate
next_action=$next_action
board_review_required=$board_review_required
phone_run_authorized=$phone_run_authorized
power_refresh_fields_present=$power_refresh_fields_present
deferred_probe_listed=$deferred_probe_listed
waiting_supplier_active=$waiting_supplier_active
role_switch_waiting_supplier_values=$role_switch_waiting_supplier_values
role_switch_waiting_supplier_active=$role_switch_waiting_supplier_active
role_switch_device_links=$role_switch_device_links
dp_altmode_active=$dp_altmode_active
tcpm_debug_mux_host=$tcpm_debug_mux_host
tcpm_debug_pd_traffic=$tcpm_debug_pd_traffic
tcpm_debug_usb_comm_false=$tcpm_debug_usb_comm_false
tcpm_debug_usb_comm_true=$tcpm_debug_usb_comm_true
tcpc_regmap_present=$tcpc_regmap_present
tcpc_regmap_range_0_95=$tcpc_regmap_range_0_95
regulator_class_present=$regulator_class_present
regulator_2_present=$regulator_2_present
fixed_usb_vreg_paths=$fixed_usb_vreg_paths
usb_power_uevent_present=$usb_power_uevent_present
tcpm_power_uevent_present=$tcpm_power_uevent_present
usb_voltage_current_present=$usb_voltage_current_present
tcpm_voltage_current_present=$tcpm_voltage_current_present
deferred_probe_detail=$deferred_probe_detail
deferred_probe_chain_hint=$deferred_probe_chain_hint
deferred_probe_chain_hint_status=$deferred_probe_chain_hint_status
waiting_supplier_paths_detail=$waiting_supplier_paths_detail
waiting_supplier_active_detail=$waiting_supplier_active_detail
role_switch_waiting_supplier_detail=$role_switch_waiting_supplier_detail
role_switch_device_link_detail=$role_switch_device_link_detail
device_link_detail=$device_link_detail
dp_altmode_detail=$dp_altmode_detail
review_args_count=${#REVIEW_ARGS[@]}
output_dir=$OUTPUT_DIR
summary_file=$SUMMARY_FILE
EOF

if [ -n "$OUTPUT_ROOT" ]; then
    if [ -d "$OUTPUT_ROOT/latest" ] && [ ! -L "$OUTPUT_ROOT/latest" ]; then
        echo "WARN: not updating latest because it is a real directory: $OUTPUT_ROOT/latest" >&2
    else
        rm -f "$OUTPUT_ROOT/latest"
        ln -s "$STAMP" "$OUTPUT_ROOT/latest"
    fi
fi

cat "$SUMMARY_FILE"

case "$packet_result" in
    READY_*)
        exit 0
        ;;
    BLOCKED_INCONCLUSIVE_SOURCE_REVIEW)
        exit 3
        ;;
    BLOCKED_REVIEW_GAPS|BLOCKED_018_INCOMPLETE|BLOCKED_REVIEW_NOT_USABLE|ERROR_*)
        exit 1
        ;;
    *)
        if [ "$classifier_exit_code" -ne 0 ]; then
            exit "$classifier_exit_code"
        fi
        if [ "$review_exit_code" -ne 0 ]; then
            exit "$review_exit_code"
        fi
        exit 0
        ;;
esac
