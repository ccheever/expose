#!/bin/bash
# Expose OS - no-device fixtures for P-MUSTANG 018 next-action classification.
# @ref LLP 0134#p-mustang - reviewed Porcelain evidence chooses the next source-backed branch.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
TMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/p-mustang-018-next-action.XXXXXX")"
trap 'rm -rf "$TMP_ROOT"' EXIT

write_log() {
    local path="$1"
    shift

    {
        echo "result=$1"
        echo "gap_count=$2"
        echo "verdict=$3"
        echo "marker_done=${4:-yes}"
        echo "gcpm_present=${5:-yes}"
        echo "tcpm_present=${6:-yes}"
        echo "max77759_bind_present=${7:-yes}"
        echo "xhci_present=${8:-no}"
        echo "downstream=${9:-no}"
        shift 9 || true
        echo "hid=${1:-no}"
        echo "input=${2:-no}"
        echo "tcpm_debug_log_present=${3:-yes}"
        echo "usb_comm_true=${4:-no}"
        echo "deferred_probe_listed=${5:-no}"
        echo "waiting_supplier_active=${6:-no}"
        echo "dp_altmode_active=${7:-no}"
        echo "role_switch_waiting_supplier_values=${8:-missing}"
        echo "role_switch_waiting_supplier_active=${9:-missing}"
        echo "role_switch_device_links=${10:-missing}"
        echo "deferred_probe_detail=devices-deferred-t28:c410000.usb_phy-role-switch"
        echo "waiting_supplier_paths_detail=waiting-supplier-paths-t28:/sys/devices/platform/c410/waiting_for_supplier"
        echo "waiting_supplier_active_detail=role-c410-waiting-supplier-t28:1"
        echo "role_switch_waiting_supplier_detail=role-c410-waiting-supplier-t28:1"
        echo "role_switch_device_link_detail=role-c410-device-t28:../../../devices/platform/c410-role-switch-device"
        echo "device_link_detail=devlinks-supplier-t28:supplier:/sys/devices/platform/fixed_usb_vreg"
        echo "dp_altmode_detail=mode1-active-t28:active"
    } >"$path"
}

expect_case() {
    local name="$1"
    local expected_rc="$2"
    local expected_next="$3"
    shift 3
    local log="$TMP_ROOT/$name.review.txt"
    local out="$TMP_ROOT/$name.out"
    local rc

    write_log "$log" "$@"
    set +e
    "$SCRIPT_DIR/classify-p-mustang-018-review-next-action.sh" "$log" >"$out"
    rc=$?
    set -e

    if [ "$rc" -ne "$expected_rc" ]; then
        echo "FAIL $name rc expected=$expected_rc actual=$rc" >&2
        cat "$out" >&2
        exit 1
    fi
    if ! grep -qx "next_result=$expected_next" "$out"; then
        echo "FAIL $name next_result expected=$expected_next" >&2
        cat "$out" >&2
        exit 1
    fi
    echo "PASS $name next_result=$expected_next"
}

expect_case keyboard_candidate 0 READY_D4_KEYBOARD_CANDIDATE_REVIEW \
    PASS_018_POSITIVE_USB_DELTA_REVIEW_REQUIRED 0 PROOF_D4_KEYBOARD_CANDIDATE_REVIEW yes yes yes yes yes yes yes no yes no no no no

expect_case missing_power_chain 0 READY_POWER_TCPCI_CHAIN_FIX \
    PASS_018_BIND_AUDIT_CLASSIFIED 0 BIND_AUDIT_EXPLAINS_MISSING_POWER_TCPCI_CHAIN yes no yes yes no no no no yes no no no no

expect_case supplier_followup 0 READY_SUPPLIER_DEFER_FOLLOWUP \
    PASS_018_BIND_AUDIT_CLASSIFIED 0 BIND_AUDIT_EXPLAINS_MISSING_POWER_TCPCI_CHAIN yes yes yes yes no no no no yes no yes yes no
if ! grep -qx "next_candidate=pixel_waiting_supplier_bind_followup" "$TMP_ROOT/supplier_followup.out"; then
    echo "FAIL supplier_followup next_candidate expected=pixel_waiting_supplier_bind_followup" >&2
    cat "$TMP_ROOT/supplier_followup.out" >&2
    exit 1
fi

expect_deferred_probe_followup() {
    local name=deferred_probe_followup
    local log="$TMP_ROOT/$name.review.txt"
    local out="$TMP_ROOT/$name.out"
    local rc

    write_log "$log" \
        PASS_018_BIND_AUDIT_CLASSIFIED 0 BIND_AUDIT_EXPLAINS_MISSING_POWER_TCPCI_CHAIN yes yes yes yes no no no no yes no yes no no
    set +e
    "$SCRIPT_DIR/classify-p-mustang-018-review-next-action.sh" "$log" >"$out"
    rc=$?
    set -e

    if [ "$rc" -ne 0 ]; then
        echo "FAIL $name rc expected=0 actual=$rc" >&2
        cat "$out" >&2
        exit 1
    fi
    for expected in \
        "next_result=READY_SUPPLIER_DEFER_FOLLOWUP" \
        "next_candidate=pixel_deferred_probe_bind_followup" \
        "next_action=board_review_then_prepare_deferred_probe_or_devlink_one_delta_payload" \
        "deferred_probe_detail=devices-deferred-t28:c410000.usb_phy-role-switch"
    do
        if ! grep -qx "$expected" "$out"; then
            echo "FAIL $name missing $expected" >&2
            cat "$out" >&2
            exit 1
        fi
    done
    echo "PASS $name next_candidate=pixel_deferred_probe_bind_followup"
}

expect_deferred_probe_followup

expect_green_deferred_probe_chain_hint() {
    local name=green_deferred_probe_chain_hint
    local log="$TMP_ROOT/$name.review.txt"
    local out="$TMP_ROOT/$name.out"
    local rc

    cat >"$log" <<'EOF'
result=PASS_018_BIND_AUDIT_CLASSIFIED
gap_count=0
verdict=BIND_AUDIT_EXPLAINS_MISSING_POWER_TCPCI_CHAIN
marker_done=yes
gcpm_present=yes
tcpm_present=yes
max77759_bind_present=yes
xhci_present=no
downstream=no
hid=no
input=no
tcpm_debug_log_present=yes
usb_comm_true=no
deferred_probe_listed=yes
waiting_supplier_active=no
dp_altmode_active=yes
role_switch_waiting_supplier_values=no
role_switch_waiting_supplier_active=no
role_switch_device_links=yes
deferred_probe_detail=kmsg-defer:google-usb-role-sw goog_usb_role_sw: probe deferred due to eusb-role-sw device is not ready; kmsg-defer:max77759tcpc-spmi spmi-max77759tcpc: Downstream phy mux not found, deferring probe; kmsg-defer:dwc3-google c450000.usb3: probe deferred due to dwc3_drd_sw is not ready
waiting_supplier_paths_detail=none
waiting_supplier_active_detail=none
role_switch_waiting_supplier_detail=none
role_switch_device_link_detail=role-tcpc-device-t8:../../../0-04
device_link_detail=none
dp_altmode_detail=mode1-active-t8:yes; dp-enabled-t8:N
EOF

    set +e
    "$SCRIPT_DIR/classify-p-mustang-018-review-next-action.sh" "$log" >"$out"
    rc=$?
    set -e

    if [ "$rc" -ne 0 ]; then
        echo "FAIL $name rc expected=0 actual=$rc" >&2
        cat "$out" >&2
        exit 1
    fi
    for expected in \
        "next_result=READY_SUPPLIER_DEFER_FOLLOWUP" \
        "next_candidate=pixel_deferred_probe_bind_followup" \
        "next_action=board_review_then_prepare_eusb_role_sw_max77759_dwc3_drd_sw_one_delta_payload" \
        "deferred_probe_chain_hint=pixel_eusb_role_sw_max77759_dwc3_drd_sw_deferred_probe" \
        "deferred_probe_chain_hint_status=match"
    do
        if ! grep -qx "$expected" "$out"; then
            echo "FAIL $name missing $expected" >&2
            cat "$out" >&2
            exit 1
        fi
    done
    echo "PASS $name chain_hint=match"
}

expect_green_deferred_probe_chain_hint

expect_role_switch_fields() {
    local name=role_switch_supplier_fields
    local log="$TMP_ROOT/$name.review.txt"
    local out="$TMP_ROOT/$name.out"
    local rc

    write_log "$log" \
        PASS_018_BIND_AUDIT_CLASSIFIED 0 BIND_AUDIT_EXPLAINS_MISSING_POWER_TCPCI_CHAIN yes yes yes yes no no no no yes no no yes no yes yes yes
    set +e
    "$SCRIPT_DIR/classify-p-mustang-018-review-next-action.sh" "$log" >"$out"
    rc=$?
    set -e

    if [ "$rc" -ne 0 ]; then
        echo "FAIL $name rc expected=0 actual=$rc" >&2
        cat "$out" >&2
        exit 1
    fi
    for expected in \
        "next_result=READY_SUPPLIER_DEFER_FOLLOWUP" \
        "next_candidate=pixel_role_switch_supplier_bind_followup" \
        "role_switch_waiting_supplier_values=yes" \
        "role_switch_waiting_supplier_active=yes" \
        "role_switch_device_links=yes" \
        "role_switch_waiting_supplier_detail=role-c410-waiting-supplier-t28:1" \
        "role_switch_device_link_detail=role-c410-device-t28:../../../devices/platform/c410-role-switch-device"
    do
        if ! grep -qx "$expected" "$out"; then
            echo "FAIL $name missing $expected" >&2
            cat "$out" >&2
            exit 1
        fi
    done
    echo "PASS $name role_switch_fields=yes"
}

expect_role_switch_fields

expect_case dp_altmode_followup 0 READY_DP_ALTMODE_FOLLOWUP \
    PASS_018_BIND_AUDIT_CLASSIFIED 0 BIND_AUDIT_INCONCLUSIVE_REVIEW yes yes yes yes no no no no yes no no no yes

expect_power_chain_with_dp_altmode() {
    local name=power_chain_with_dp_altmode
    local log="$TMP_ROOT/$name.review.txt"
    local out="$TMP_ROOT/$name.out"
    local rc

    cat >"$log" <<EOF
result=PASS_018_BIND_AUDIT_CLASSIFIED
gap_count=0
verdict=BIND_AUDIT_EXPLAINS_MISSING_POWER_TCPCI_CHAIN
marker_done=yes
gcpm_present=no
tcpm_present=yes
max77759_bind_present=yes
xhci_present=yes
downstream=no
hid=no
input=no
tcpm_debug_log_present=no
usb_comm_true=no
deferred_probe_listed=no
waiting_supplier_active=no
dp_altmode_active=yes
regulator_class_present=no
regulator_2_present=no
fixed_usb_vreg_paths=no
usb_power_uevent_present=no
tcpm_power_uevent_present=no
usb_voltage_current_present=no
tcpm_voltage_current_present=no
EOF

    set +e
    "$SCRIPT_DIR/classify-p-mustang-018-review-next-action.sh" "$log" >"$out"
    rc=$?
    set -e

    if [ "$rc" -ne 0 ]; then
        echo "FAIL $name rc expected=0 actual=$rc" >&2
        cat "$out" >&2
        exit 1
    fi
    if ! grep -qx "next_result=READY_POWER_TCPCI_CHAIN_FIX" "$out"; then
        echo "FAIL $name next_result expected=READY_POWER_TCPCI_CHAIN_FIX" >&2
        cat "$out" >&2
        exit 1
    fi
    if ! grep -qx "next_candidate=pixel_power_supply_regulator_bind_followup" "$out"; then
        echo "FAIL $name next_candidate expected=pixel_power_supply_regulator_bind_followup" >&2
        cat "$out" >&2
        exit 1
    fi
    echo "PASS $name next_result=READY_POWER_TCPCI_CHAIN_FIX"
}

expect_power_chain_with_dp_altmode

expect_case inconclusive 3 BLOCKED_INCONCLUSIVE_SOURCE_REVIEW \
    PASS_018_BIND_AUDIT_CLASSIFIED 0 BIND_AUDIT_INCONCLUSIVE_REVIEW yes yes yes yes no no no no yes no no no no

expect_case review_gaps 1 BLOCKED_REVIEW_GAPS \
    FAIL_REVIEW_GAPS 2 BIND_AUDIT_INCONCLUSIVE_REVIEW yes yes yes yes no no no no yes no no no no

expect_power_branch() {
    local name="$1"
    local expected_candidate="$2"
    local expected_action="$3"
    shift 3
    local log="$TMP_ROOT/$name.review.txt"
    local out="$TMP_ROOT/$name.out"
    local rc

    cat >"$log" <<EOF
result=PASS_018_BIND_AUDIT_CLASSIFIED
gap_count=0
verdict=BIND_AUDIT_EXPLAINS_MISSING_POWER_TCPCI_CHAIN
marker_done=yes
gcpm_present=yes
tcpm_present=yes
max77759_bind_present=yes
xhci_present=no
downstream=no
hid=no
input=no
tcpm_debug_log_present=yes
usb_comm_true=no
deferred_probe_listed=no
waiting_supplier_active=no
dp_altmode_active=no
regulator_class_present=$1
regulator_2_present=$2
fixed_usb_vreg_paths=$3
usb_power_uevent_present=$4
tcpm_power_uevent_present=$5
usb_voltage_current_present=$6
tcpm_voltage_current_present=$7
EOF

    set +e
    "$SCRIPT_DIR/classify-p-mustang-018-review-next-action.sh" "$log" >"$out"
    rc=$?
    set -e

    if [ "$rc" -ne 0 ]; then
        echo "FAIL $name rc expected=0 actual=$rc" >&2
        cat "$out" >&2
        exit 1
    fi
    if ! grep -qx "next_result=READY_POWER_TCPCI_CHAIN_FIX" "$out"; then
        echo "FAIL $name next_result expected=READY_POWER_TCPCI_CHAIN_FIX" >&2
        cat "$out" >&2
        exit 1
    fi
    if ! grep -qx "next_candidate=$expected_candidate" "$out"; then
        echo "FAIL $name next_candidate expected=$expected_candidate" >&2
        cat "$out" >&2
        exit 1
    fi
    if ! grep -qx "next_action=$expected_action" "$out"; then
        echo "FAIL $name next_action expected=$expected_action" >&2
        cat "$out" >&2
        exit 1
    fi
    if ! grep -qx "power_refresh_fields_present=yes" "$out"; then
        echo "FAIL $name missing power_refresh_fields_present=yes" >&2
        cat "$out" >&2
        exit 1
    fi
    echo "PASS $name next_candidate=$expected_candidate"
}

expect_power_branch power_regulator_branch \
    pixel_power_supply_regulator_bind_followup \
    board_review_then_prepare_one_delta_power_supply_regulator_bind_payload \
    no no no yes no yes yes

expect_power_branch vbus_current_branch \
    pixel_vbus_current_negotiation_followup \
    board_review_then_prepare_one_delta_vbus_current_or_tcpm_negotiation_payload \
    yes yes yes yes yes no no

expect_tcpm_contract_branch() {
    local name=tcpm_usb_comm_contract_branch
    local log="$TMP_ROOT/$name.review.txt"
    local out="$TMP_ROOT/$name.out"
    local rc

    cat >"$log" <<'EOF'
result=PASS_018_BIND_AUDIT_CLASSIFIED
gap_count=0
verdict=BIND_CHAIN_PRESENT_STILL_NO_DOWNSTREAM
marker_done=yes
gcpm_present=yes
tcpm_present=yes
max77759_bind_present=yes
xhci_present=yes
downstream=no
hid=no
input=no
tcpm_debug_log_present=yes
tcpm_debug_mux_host=yes
tcpm_debug_pd_traffic=yes
tcpm_debug_usb_comm_false=yes
tcpm_debug_usb_comm_true=no
usb_comm_true=no
tcpc_regmap_present=yes
tcpc_regmap_range_0_95=yes
deferred_probe_listed=no
waiting_supplier_active=no
dp_altmode_active=no
regulator_class_present=yes
regulator_2_present=yes
fixed_usb_vreg_paths=yes
usb_power_uevent_present=yes
tcpm_power_uevent_present=yes
usb_voltage_current_present=yes
tcpm_voltage_current_present=yes
EOF

    set +e
    "$SCRIPT_DIR/classify-p-mustang-018-review-next-action.sh" "$log" >"$out"
    rc=$?
    set -e

    if [ "$rc" -ne 0 ]; then
        echo "FAIL $name rc expected=0 actual=$rc" >&2
        cat "$out" >&2
        exit 1
    fi
    if ! grep -qx "next_result=READY_USB_COMM_CONTRACT_FOLLOWUP" "$out"; then
        echo "FAIL $name next_result expected=READY_USB_COMM_CONTRACT_FOLLOWUP" >&2
        cat "$out" >&2
        exit 1
    fi
    if ! grep -qx "next_candidate=pixel_usb_comm_pd_contract_or_data_switch_followup" "$out"; then
        echo "FAIL $name next_candidate expected=pixel_usb_comm_pd_contract_or_data_switch_followup" >&2
        cat "$out" >&2
        exit 1
    fi
    grep -qx "tcpm_debug_pd_traffic=yes" "$out"
    grep -qx "tcpm_debug_usb_comm_false=yes" "$out"
    echo "PASS $name next_result=READY_USB_COMM_CONTRACT_FOLLOWUP"
}

expect_tcpm_contract_branch

expect_tcpm_pd_capture_branch() {
    local name=tcpm_pd_traffic_capture_branch
    local log="$TMP_ROOT/$name.review.txt"
    local out="$TMP_ROOT/$name.out"
    local rc

    cat >"$log" <<'EOF'
result=PASS_018_BIND_AUDIT_CLASSIFIED
gap_count=0
verdict=BIND_CHAIN_PRESENT_STILL_NO_DOWNSTREAM
marker_done=yes
gcpm_present=yes
tcpm_present=yes
max77759_bind_present=yes
xhci_present=yes
downstream=no
hid=no
input=no
tcpm_debug_log_present=yes
tcpm_debug_mux_host=yes
tcpm_debug_pd_traffic=no
tcpm_debug_usb_comm_false=yes
tcpm_debug_usb_comm_true=no
usb_comm_true=no
tcpc_regmap_present=yes
tcpc_regmap_range_0_95=yes
deferred_probe_listed=no
waiting_supplier_active=no
dp_altmode_active=no
regulator_class_present=yes
regulator_2_present=yes
fixed_usb_vreg_paths=yes
usb_power_uevent_present=yes
tcpm_power_uevent_present=yes
usb_voltage_current_present=yes
tcpm_voltage_current_present=yes
EOF

    set +e
    "$SCRIPT_DIR/classify-p-mustang-018-review-next-action.sh" "$log" >"$out"
    rc=$?
    set -e

    if [ "$rc" -ne 0 ]; then
        echo "FAIL $name rc expected=0 actual=$rc" >&2
        cat "$out" >&2
        exit 1
    fi
    if ! grep -qx "next_result=READY_TCPM_PD_TRAFFIC_CAPTURE_FIX" "$out"; then
        echo "FAIL $name next_result expected=READY_TCPM_PD_TRAFFIC_CAPTURE_FIX" >&2
        cat "$out" >&2
        exit 1
    fi
    if ! grep -qx "next_candidate=pixel_tcpm_pd_traffic_capture_refresh" "$out"; then
        echo "FAIL $name next_candidate expected=pixel_tcpm_pd_traffic_capture_refresh" >&2
        cat "$out" >&2
        exit 1
    fi
    echo "PASS $name next_result=READY_TCPM_PD_TRAFFIC_CAPTURE_FIX"
}

expect_tcpm_pd_capture_branch
