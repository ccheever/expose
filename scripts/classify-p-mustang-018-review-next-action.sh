#!/bin/bash
# Expose OS - classify reviewed P-MUSTANG 018 output into the next Porcelain action.
# @ref LLP 0134#p-mustang - Porcelain 018 evidence must choose a source-backed successor before another phone run.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage:
  scripts/classify-p-mustang-018-review-next-action.sh REVIEW_LOG

Reads stdout from scripts/review-p-mustang-module-bind-audit-018.sh and emits
key=value fields describing the next P-MUSTANG action. This script is read-only
and does not inspect or touch a phone.
EOF
}

if [ "$#" -ne 1 ]; then
    usage
    exit 2
fi

REVIEW_LOG="$1"
if [ ! -f "$REVIEW_LOG" ]; then
    echo "ERROR: review log not found: $REVIEW_LOG" >&2
    exit 2
fi

value() {
    local key="$1"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$REVIEW_LOG" 2>/dev/null | tr -d '\r'
}

value_or_missing() {
    local value

    value="$(value "$1")"
    if [ -n "$value" ]; then
        printf '%s\n' "$value"
    else
        printf 'missing\n'
    fi
}

value_or_none() {
    local value

    value="$(value "$1")"
    if [ -n "$value" ]; then
        printf '%s\n' "$value"
    else
        printf 'none\n'
    fi
}

yes_value() {
    [ "$(value_or_missing "$1")" = yes ]
}

review_result="$(value_or_missing result)"
verdict="$(value_or_missing verdict)"
gap_count="$(value_or_missing gap_count)"
marker_done="$(value_or_missing marker_done)"
gcpm_present="$(value_or_missing gcpm_present)"
tcpm_present="$(value_or_missing tcpm_present)"
max77759_bind_present="$(value_or_missing max77759_bind_present)"
xhci_present="$(value_or_missing xhci_present)"
downstream="$(value_or_missing downstream)"
hid="$(value_or_missing hid)"
input="$(value_or_missing input)"
tcpm_debug_log_present="$(value_or_missing tcpm_debug_log_present)"
tcpm_debug_mux_host="$(value_or_missing tcpm_debug_mux_host)"
tcpm_debug_pd_traffic="$(value_or_missing tcpm_debug_pd_traffic)"
tcpm_debug_usb_comm_false="$(value_or_missing tcpm_debug_usb_comm_false)"
tcpm_debug_usb_comm_true="$(value_or_missing tcpm_debug_usb_comm_true)"
usb_comm_true="$(value_or_missing usb_comm_true)"
tcpc_regmap_present="$(value_or_missing tcpc_regmap_present)"
tcpc_regmap_range_0_95="$(value_or_missing tcpc_regmap_range_0_95)"
deferred_probe_listed="$(value_or_missing deferred_probe_listed)"
waiting_supplier_active="$(value_or_missing waiting_supplier_active)"
role_switch_waiting_supplier_values="$(value_or_missing role_switch_waiting_supplier_values)"
role_switch_waiting_supplier_active="$(value_or_missing role_switch_waiting_supplier_active)"
role_switch_device_links="$(value_or_missing role_switch_device_links)"
dp_altmode_active="$(value_or_missing dp_altmode_active)"
regulator_class_present="$(value_or_missing regulator_class_present)"
regulator_2_present="$(value_or_missing regulator_2_present)"
fixed_usb_vreg_paths="$(value_or_missing fixed_usb_vreg_paths)"
usb_power_uevent_present="$(value_or_missing usb_power_uevent_present)"
tcpm_power_uevent_present="$(value_or_missing tcpm_power_uevent_present)"
usb_voltage_current_present="$(value_or_missing usb_voltage_current_present)"
tcpm_voltage_current_present="$(value_or_missing tcpm_voltage_current_present)"
deferred_probe_detail="$(value_or_none deferred_probe_detail)"
waiting_supplier_paths_detail="$(value_or_none waiting_supplier_paths_detail)"
waiting_supplier_active_detail="$(value_or_none waiting_supplier_active_detail)"
role_switch_waiting_supplier_detail="$(value_or_none role_switch_waiting_supplier_detail)"
role_switch_device_link_detail="$(value_or_none role_switch_device_link_detail)"
device_link_detail="$(value_or_none device_link_detail)"
dp_altmode_detail="$(value_or_none dp_altmode_detail)"

detail_has() {
    case "$deferred_probe_detail" in
        *"$1"*) return 0 ;;
        *) return 1 ;;
    esac
}

deferred_probe_chain_hint=none
deferred_probe_chain_hint_status=not_applicable
if [ "$deferred_probe_listed" = yes ] || [ "$deferred_probe_detail" != none ]; then
    deferred_probe_chain_hint=generic_deferred_probe
    deferred_probe_chain_hint_status=generic
    if { detail_has "goog_usb_role_sw" || detail_has "google-usb-role-sw"; } &&
        detail_has "eusb-role-sw" &&
        detail_has "max77759tcpc-spmi" &&
        detail_has "Downstream phy mux" &&
        detail_has "dwc3-google" &&
        detail_has "dwc3_drd_sw"; then
        deferred_probe_chain_hint=pixel_eusb_role_sw_max77759_dwc3_drd_sw_deferred_probe
        deferred_probe_chain_hint_status=match
    fi
fi

power_refresh_fields_present=no
if [ "$regulator_class_present" != missing ] ||
    [ "$regulator_2_present" != missing ] ||
    [ "$usb_power_uevent_present" != missing ] ||
    [ "$tcpm_power_uevent_present" != missing ]; then
    power_refresh_fields_present=yes
fi

next_result=BLOCKED_REVIEW_NOT_USABLE
next_candidate=none
next_action=do_not_run_porcelain_fix_review_or_evidence_first
board_review_required=yes
phone_run_authorized=no

case "$review_result:$gap_count:$verdict" in
    FAIL_REVIEW_GAPS:*|*:missing:*|*:[1-9]*:*)
        next_result=BLOCKED_REVIEW_GAPS
        next_candidate=fix_missing_retained_files_or_restore_evidence
        next_action=fix_review_gaps_before_any_new_porcelain_phone_run
        ;;
    FAIL_018_INCOMPLETE:*|*:0:INCOMPLETE_MISSING_018_DONE_MARKER)
        next_result=BLOCKED_018_INCOMPLETE
        next_candidate=rerun_018_only_if_operator_board_locks_still_valid_and_failure_is_understood
        next_action=review_marker_restore_failure_before_any_successor
        ;;
    PASS_018_POSITIVE_USB_DELTA_REVIEW_REQUIRED:0:PROOF_D4_KEYBOARD_CANDIDATE_REVIEW)
        next_result=READY_D4_KEYBOARD_CANDIDATE_REVIEW
        next_candidate=pixel_d4_keyboard_shell_successor
        next_action=board_review_then_prepare_visible_keyboard_shell_payload_on_same_source_backed_path
        ;;
    PASS_018_POSITIVE_USB_DELTA_REVIEW_REQUIRED:0:USB_COMM_TRUE_NO_DOWNSTREAM_REVIEW)
        next_result=READY_USB_COMM_DOWNSTREAM_FOLLOWUP
        next_candidate=pixel_downstream_hub_or_dwc3_xhci_followup
        next_action=board_review_then_prepare_one_delta_downstream_or_dwc3_xhci_payload
        ;;
    PASS_018_BIND_AUDIT_CLASSIFIED:0:BIND_AUDIT_MISSING_TCPM_DEBUGFS_REVIEW)
        next_result=READY_TCPM_DEBUGFS_CAPTURE_FIX
        next_candidate=pixel_018_tcpm_debugfs_capture_refresh
        next_action=fix_debugfs_capture_or_mounting_before_interpreting_tcpm_state
        ;;
    PASS_018_BIND_AUDIT_CLASSIFIED:0:BIND_AUDIT_EXPLAINS_MISSING_POWER_TCPCI_CHAIN)
        next_result=READY_POWER_TCPCI_CHAIN_FIX
        next_candidate=pixel_google_charger_gcpm_or_max77759_bind_successor
        next_action=board_review_then_prepare_one_delta_power_tcpi_bind_payload
        ;;
    PASS_018_BIND_AUDIT_CLASSIFIED:0:BIND_CHAIN_PRESENT_STILL_NO_DOWNSTREAM)
        next_result=READY_BIND_CHAIN_PRESENT_DOWNSTREAM_FOLLOWUP
        next_candidate=pixel_dwc3_xhci_downstream_followup
        next_action=board_review_then_prepare_one_delta_dwc3_xhci_or_downstream_payload
        ;;
    PASS_018_BIND_AUDIT_CLASSIFIED:0:BIND_AUDIT_INCONCLUSIVE_REVIEW)
        next_result=BLOCKED_INCONCLUSIVE_SOURCE_REVIEW
        next_candidate=manual_source_review_required
        next_action=do_not_repeat_018_until_a_new_source_backed_variable_is_named
        ;;
esac

if [ "$review_result" = PASS_018_BIND_AUDIT_CLASSIFIED ] && [ "$gap_count" = 0 ]; then
    if yes_value role_switch_waiting_supplier_active || yes_value role_switch_waiting_supplier_values; then
        next_result=READY_SUPPLIER_DEFER_FOLLOWUP
        next_candidate=pixel_role_switch_supplier_bind_followup
        next_action=board_review_then_prepare_role_switch_supplier_one_delta_payload
    elif yes_value waiting_supplier_active; then
        next_result=READY_SUPPLIER_DEFER_FOLLOWUP
        next_candidate=pixel_waiting_supplier_bind_followup
        next_action=board_review_then_prepare_waiting_supplier_one_delta_payload
    elif yes_value deferred_probe_listed; then
        next_result=READY_SUPPLIER_DEFER_FOLLOWUP
        next_candidate=pixel_deferred_probe_bind_followup
        if [ "$deferred_probe_chain_hint_status" = match ]; then
            next_action=board_review_then_prepare_eusb_role_sw_max77759_dwc3_drd_sw_one_delta_payload
        else
            next_action=board_review_then_prepare_deferred_probe_or_devlink_one_delta_payload
        fi
    elif [ "$power_refresh_fields_present" = yes ] &&
        { [ "$regulator_class_present" = no ] ||
            [ "$regulator_2_present" = no ] ||
            [ "$usb_power_uevent_present" = no ] ||
            [ "$tcpm_power_uevent_present" = no ]; }; then
        next_candidate=pixel_power_supply_regulator_bind_followup
        next_action=board_review_then_prepare_one_delta_power_supply_regulator_bind_payload
    elif [ "$power_refresh_fields_present" = yes ] &&
        { [ "$usb_voltage_current_present" = no ] ||
            [ "$tcpm_voltage_current_present" = no ]; }; then
        next_candidate=pixel_vbus_current_negotiation_followup
        next_action=board_review_then_prepare_one_delta_vbus_current_or_tcpm_negotiation_payload
    elif [ "$gcpm_present" = no ] || [ "$tcpm_present" = no ] || [ "$max77759_bind_present" = no ]; then
        next_candidate=pixel_google_charger_gcpm_or_max77759_bind_successor
        next_action=board_review_then_prepare_one_delta_power_tcpi_bind_payload
    elif [ "$xhci_present" = yes ] &&
        [ "$downstream" = no ] &&
        [ "$tcpm_debug_log_present" = yes ] &&
        [ "$tcpm_debug_mux_host" = yes ] &&
        [ "$tcpm_debug_pd_traffic" = yes ] &&
        [ "$tcpm_debug_usb_comm_false" = yes ] &&
        [ "$usb_comm_true" = no ]; then
        next_result=READY_USB_COMM_CONTRACT_FOLLOWUP
        next_candidate=pixel_usb_comm_pd_contract_or_data_switch_followup
        next_action=board_review_then_prepare_one_delta_usb_comm_pd_contract_or_data_switch_payload
    elif [ "$xhci_present" = yes ] &&
        [ "$downstream" = no ] &&
        [ "$tcpm_debug_log_present" = yes ] &&
        [ "$tcpm_debug_mux_host" = yes ] &&
        [ "$tcpm_debug_pd_traffic" = no ]; then
        next_result=READY_TCPM_PD_TRAFFIC_CAPTURE_FIX
        next_candidate=pixel_tcpm_pd_traffic_capture_refresh
        next_action=fix_tcpm_pd_traffic_capture_before_dwc3_or_data_switch_payload
    elif [ "$verdict" != BIND_AUDIT_EXPLAINS_MISSING_POWER_TCPCI_CHAIN ] && yes_value dp_altmode_active; then
        next_result=READY_DP_ALTMODE_FOLLOWUP
        next_candidate=pixel_displayport_altmode_clear_followup
        next_action=board_review_then_prepare_dp_altmode_clear_or_capture_payload
    elif [ "$xhci_present" = yes ] && [ "$downstream" = no ]; then
        next_candidate=pixel_dwc3_xhci_downstream_followup
        next_action=board_review_then_prepare_one_delta_dwc3_xhci_or_downstream_payload
    fi
fi

if [ "$next_result" = READY_D4_KEYBOARD_CANDIDATE_REVIEW ] ||
    [ "$next_result" = READY_USB_COMM_DOWNSTREAM_FOLLOWUP ] ||
    [ "$next_result" = READY_BIND_CHAIN_PRESENT_DOWNSTREAM_FOLLOWUP ] ||
    [ "$next_result" = READY_POWER_TCPCI_CHAIN_FIX ] ||
    [ "$next_result" = READY_SUPPLIER_DEFER_FOLLOWUP ] ||
    [ "$next_result" = READY_DP_ALTMODE_FOLLOWUP ] ||
    [ "$next_result" = READY_USB_COMM_CONTRACT_FOLLOWUP ] ||
    [ "$next_result" = READY_TCPM_PD_TRAFFIC_CAPTURE_FIX ] ||
    [ "$next_result" = READY_TCPM_DEBUGFS_CAPTURE_FIX ]; then
    phone_run_authorized=no
fi

cat <<EOF
review_log=$REVIEW_LOG
review_result=$review_result
review_verdict=$verdict
review_gap_count=$gap_count
marker_done=$marker_done
gcpm_present=$gcpm_present
tcpm_present=$tcpm_present
max77759_bind_present=$max77759_bind_present
xhci_present=$xhci_present
downstream=$downstream
hid=$hid
input=$input
tcpm_debug_log_present=$tcpm_debug_log_present
tcpm_debug_mux_host=$tcpm_debug_mux_host
tcpm_debug_pd_traffic=$tcpm_debug_pd_traffic
tcpm_debug_usb_comm_false=$tcpm_debug_usb_comm_false
tcpm_debug_usb_comm_true=$tcpm_debug_usb_comm_true
usb_comm_true=$usb_comm_true
tcpc_regmap_present=$tcpc_regmap_present
tcpc_regmap_range_0_95=$tcpc_regmap_range_0_95
deferred_probe_listed=$deferred_probe_listed
waiting_supplier_active=$waiting_supplier_active
role_switch_waiting_supplier_values=$role_switch_waiting_supplier_values
role_switch_waiting_supplier_active=$role_switch_waiting_supplier_active
role_switch_device_links=$role_switch_device_links
dp_altmode_active=$dp_altmode_active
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
power_refresh_fields_present=$power_refresh_fields_present
next_result=$next_result
next_candidate=$next_candidate
next_action=$next_action
board_review_required=$board_review_required
phone_run_authorized=$phone_run_authorized
EOF

case "$next_result" in
    BLOCKED_REVIEW_GAPS|BLOCKED_018_INCOMPLETE|BLOCKED_REVIEW_NOT_USABLE)
        exit 1
        ;;
    BLOCKED_INCONCLUSIVE_SOURCE_REVIEW)
        exit 3
        ;;
    *)
        exit 0
        ;;
esac
