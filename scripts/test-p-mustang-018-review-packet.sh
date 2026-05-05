#!/bin/bash
# Expose OS - no-device fixture tests for the P-MUSTANG 018 review packet.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel)"
TMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/p-mustang-018-review-packet.XXXXXX")"
trap 'rm -rf "$TMP_ROOT"' EXIT

FAKE_REVIEWER="$TMP_ROOT/fake-reviewer.sh"
cat >"$FAKE_REVIEWER" <<'EOF_FAKE_REVIEWER'
#!/bin/bash
set -euo pipefail
cat "$P_MUSTANG_FAKE_REVIEW_LOG"
exit "${P_MUSTANG_FAKE_REVIEW_RC:-0}"
EOF_FAKE_REVIEWER
chmod +x "$FAKE_REVIEWER"

write_review() {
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
        echo "regulator_class_present=${8:-missing}"
        echo "regulator_2_present=${9:-missing}"
        echo "fixed_usb_vreg_paths=${10:-missing}"
        echo "usb_power_uevent_present=${11:-missing}"
        echo "tcpm_power_uevent_present=${12:-missing}"
        echo "usb_voltage_current_present=${13:-missing}"
        echo "tcpm_voltage_current_present=${14:-missing}"
        echo "role_switch_waiting_supplier_values=${15:-missing}"
        echo "role_switch_waiting_supplier_active=${16:-missing}"
        echo "role_switch_device_links=${17:-missing}"
        echo "deferred_probe_detail=devices-deferred-t28:c410000.usb_phy-role-switch"
        echo "waiting_supplier_paths_detail=waiting-supplier-paths-t28:/sys/devices/platform/c410/waiting_for_supplier"
        echo "waiting_supplier_active_detail=role-c410-waiting-supplier-t28:1"
        echo "role_switch_waiting_supplier_detail=role-c410-waiting-supplier-t28:1"
        echo "role_switch_device_link_detail=role-c410-device-t28:../../../devices/platform/c410-role-switch-device"
        echo "device_link_detail=devlinks-supplier-t28:supplier:/sys/devices/platform/fixed_usb_vreg"
        echo "dp_altmode_detail=mode1-active-t28:active"
    } >"$path"
}

summary_value() {
    local key="$1"
    local file="$2"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$file" 2>/dev/null | tr -d '\r'
}

expect_packet() {
    local name="$1"
    local expected_rc="$2"
    local expected_packet="$3"
    local fake_review_rc="$4"
    shift 4
    local review_log="$TMP_ROOT/$name.review.fixture"
    local out_dir="$TMP_ROOT/$name.packet"
    local stdout_file="$TMP_ROOT/$name.stdout"
    local rc

    write_review "$review_log" "$@"
    set +e
    P_MUSTANG_018_REVIEWER="$FAKE_REVIEWER" \
    P_MUSTANG_FAKE_REVIEW_LOG="$review_log" \
    P_MUSTANG_FAKE_REVIEW_RC="$fake_review_rc" \
        "$REPO_ROOT/scripts/review-p-mustang-018-and-plan-next.sh" --output-dir "$out_dir" >"$stdout_file"
    rc=$?
    set -e

    if [ "$rc" -ne "$expected_rc" ]; then
        echo "FAIL $name rc expected=$expected_rc actual=$rc" >&2
        cat "$stdout_file" >&2
        exit 1
    fi

    for required_file in review.txt next-action.txt summary.txt review.stderr.txt next-action.stderr.txt; do
        if [ ! -f "$out_dir/$required_file" ]; then
            echo "FAIL $name missing $required_file" >&2
            exit 1
        fi
    done

    if [ "$(summary_value packet_result "$out_dir/summary.txt")" != "$expected_packet" ]; then
        echo "FAIL $name packet_result expected=$expected_packet" >&2
        cat "$out_dir/summary.txt" >&2
        exit 1
    fi

    if [ "$(summary_value phone_run_authorized "$out_dir/summary.txt")" != no ]; then
        echo "FAIL $name phone_run_authorized should stay no" >&2
        cat "$out_dir/summary.txt" >&2
        exit 1
    fi

    if [ "$(summary_value review_exit_code "$out_dir/summary.txt")" != "$fake_review_rc" ]; then
        echo "FAIL $name review_exit_code mismatch" >&2
        cat "$out_dir/summary.txt" >&2
        exit 1
    fi

    echo "PASS $name packet_result=$expected_packet"
}

expect_packet supplier_followup 0 READY_SUPPLIER_DEFER_FOLLOWUP 0 \
    PASS_018_BIND_AUDIT_CLASSIFIED 0 BIND_AUDIT_EXPLAINS_MISSING_POWER_TCPCI_CHAIN yes yes yes yes no no no no yes no yes yes no

SUPPLIER_PACKET="$TMP_ROOT/supplier_followup.packet/summary.txt"
if [ "$(summary_value next_candidate "$SUPPLIER_PACKET")" != pixel_waiting_supplier_bind_followup ]; then
    echo "FAIL supplier_followup next_candidate mismatch" >&2
    cat "$SUPPLIER_PACKET" >&2
    exit 1
fi
if [ "$(summary_value deferred_probe_listed "$SUPPLIER_PACKET")" != yes ]; then
    echo "FAIL supplier_followup deferred_probe_listed mismatch" >&2
    cat "$SUPPLIER_PACKET" >&2
    exit 1
fi
if [ "$(summary_value waiting_supplier_active "$SUPPLIER_PACKET")" != yes ]; then
    echo "FAIL supplier_followup waiting_supplier_active mismatch" >&2
    cat "$SUPPLIER_PACKET" >&2
    exit 1
fi
if [ "$(summary_value deferred_probe_detail "$SUPPLIER_PACKET")" != "devices-deferred-t28:c410000.usb_phy-role-switch" ]; then
    echo "FAIL supplier_followup deferred_probe_detail mismatch" >&2
    cat "$SUPPLIER_PACKET" >&2
    exit 1
fi
if [ "$(summary_value deferred_probe_chain_hint "$SUPPLIER_PACKET")" != generic_deferred_probe ]; then
    echo "FAIL supplier_followup deferred_probe_chain_hint mismatch" >&2
    cat "$SUPPLIER_PACKET" >&2
    exit 1
fi
if [ "$(summary_value deferred_probe_chain_hint_status "$SUPPLIER_PACKET")" != generic ]; then
    echo "FAIL supplier_followup deferred_probe_chain_hint_status mismatch" >&2
    cat "$SUPPLIER_PACKET" >&2
    exit 1
fi

expect_packet role_switch_summary 0 READY_SUPPLIER_DEFER_FOLLOWUP 0 \
    PASS_018_BIND_AUDIT_CLASSIFIED 0 BIND_AUDIT_EXPLAINS_MISSING_POWER_TCPCI_CHAIN yes yes yes yes no no no no yes no no yes no yes yes yes yes yes yes yes yes yes yes

ROLE_SWITCH_PACKET="$TMP_ROOT/role_switch_summary.packet/summary.txt"
if [ "$(summary_value next_candidate "$ROLE_SWITCH_PACKET")" != pixel_role_switch_supplier_bind_followup ]; then
    echo "FAIL role_switch_summary next_candidate mismatch" >&2
    cat "$ROLE_SWITCH_PACKET" >&2
    exit 1
fi
if [ "$(summary_value role_switch_waiting_supplier_values "$ROLE_SWITCH_PACKET")" != yes ]; then
    echo "FAIL role_switch_summary role_switch_waiting_supplier_values mismatch" >&2
    cat "$ROLE_SWITCH_PACKET" >&2
    exit 1
fi
if [ "$(summary_value role_switch_waiting_supplier_active "$ROLE_SWITCH_PACKET")" != yes ]; then
    echo "FAIL role_switch_summary role_switch_waiting_supplier_active mismatch" >&2
    cat "$ROLE_SWITCH_PACKET" >&2
    exit 1
fi
if [ "$(summary_value role_switch_device_links "$ROLE_SWITCH_PACKET")" != yes ]; then
    echo "FAIL role_switch_summary role_switch_device_links mismatch" >&2
    cat "$ROLE_SWITCH_PACKET" >&2
    exit 1
fi
if [ "$(summary_value role_switch_waiting_supplier_detail "$ROLE_SWITCH_PACKET")" != "role-c410-waiting-supplier-t28:1" ]; then
    echo "FAIL role_switch_summary role_switch_waiting_supplier_detail mismatch" >&2
    cat "$ROLE_SWITCH_PACKET" >&2
    exit 1
fi
if [ "$(summary_value role_switch_device_link_detail "$ROLE_SWITCH_PACKET")" != "role-c410-device-t28:../../../devices/platform/c410-role-switch-device" ]; then
    echo "FAIL role_switch_summary role_switch_device_link_detail mismatch" >&2
    cat "$ROLE_SWITCH_PACKET" >&2
    exit 1
fi

expect_packet review_gaps 1 BLOCKED_REVIEW_GAPS 1 \
    FAIL_REVIEW_GAPS 2 BIND_AUDIT_INCONCLUSIVE_REVIEW yes yes yes yes no no no no yes no no no no

expect_packet inconclusive_source_review 3 BLOCKED_INCONCLUSIVE_SOURCE_REVIEW 0 \
    PASS_018_BIND_AUDIT_CLASSIFIED 0 BIND_AUDIT_INCONCLUSIVE_REVIEW yes yes yes yes no no no no yes no no no no

expect_packet power_regulator_summary 0 READY_POWER_TCPCI_CHAIN_FIX 0 \
    PASS_018_BIND_AUDIT_CLASSIFIED 0 BIND_AUDIT_EXPLAINS_MISSING_POWER_TCPCI_CHAIN yes yes yes yes no no no no yes no no no no no no no yes no yes yes

POWER_PACKET="$TMP_ROOT/power_regulator_summary.packet/summary.txt"
if [ "$(summary_value power_refresh_fields_present "$POWER_PACKET")" != yes ]; then
    echo "FAIL power_regulator_summary power_refresh_fields_present should be yes" >&2
    cat "$POWER_PACKET" >&2
    exit 1
fi
if [ "$(summary_value next_candidate "$POWER_PACKET")" != pixel_power_supply_regulator_bind_followup ]; then
    echo "FAIL power_regulator_summary next_candidate mismatch" >&2
    cat "$POWER_PACKET" >&2
    exit 1
fi
if [ "$(summary_value regulator_class_present "$POWER_PACKET")" != no ]; then
    echo "FAIL power_regulator_summary regulator_class_present mismatch" >&2
    cat "$POWER_PACKET" >&2
    exit 1
fi
if [ "$(summary_value tcpm_power_uevent_present "$POWER_PACKET")" != no ]; then
    echo "FAIL power_regulator_summary tcpm_power_uevent_present mismatch" >&2
    cat "$POWER_PACKET" >&2
    exit 1
fi

DEFAULT_REVIEW="$TMP_ROOT/default.review.fixture"
DEFAULT_STDOUT="$TMP_ROOT/default.stdout"
DEFAULT_BUILD_ROOT="$TMP_ROOT/default-build-root"
write_review "$DEFAULT_REVIEW" \
    PASS_018_BIND_AUDIT_CLASSIFIED 0 BIND_AUDIT_EXPLAINS_MISSING_POWER_TCPCI_CHAIN yes yes yes yes no no no no yes no yes yes no

EXPOSE_BUILD_ROOT="$DEFAULT_BUILD_ROOT" \
P_MUSTANG_018_REVIEWER="$FAKE_REVIEWER" \
P_MUSTANG_FAKE_REVIEW_LOG="$DEFAULT_REVIEW" \
P_MUSTANG_FAKE_REVIEW_RC=0 \
    "$REPO_ROOT/scripts/review-p-mustang-018-and-plan-next.sh" >"$DEFAULT_STDOUT"

LATEST_LINK="$DEFAULT_BUILD_ROOT/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-review-packets/latest"
if [ ! -L "$LATEST_LINK" ]; then
    echo "FAIL default_output latest symlink missing" >&2
    cat "$DEFAULT_STDOUT" >&2
    exit 1
fi

LATEST_TARGET="$(readlink "$LATEST_LINK")"
if [ ! -f "$(dirname "$LATEST_LINK")/$LATEST_TARGET/summary.txt" ]; then
    echo "FAIL default_output summary behind latest missing" >&2
    cat "$DEFAULT_STDOUT" >&2
    exit 1
fi

if [ "$(summary_value packet_result "$DEFAULT_STDOUT")" != READY_SUPPLIER_DEFER_FOLLOWUP ]; then
    echo "FAIL default_output packet_result mismatch" >&2
    cat "$DEFAULT_STDOUT" >&2
    exit 1
fi
echo "PASS default_output latest_packet=READY_SUPPLIER_DEFER_FOLLOWUP"
