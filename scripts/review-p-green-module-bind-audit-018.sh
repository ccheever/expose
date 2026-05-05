#!/bin/bash
# Expose OS - review a P-GREEN module/bind audit 018 run
# @ref LLP 0134#p-green - the 018 audit must classify missing Pixel USB bind state before another role or rootfs experiment.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage:
  scripts/review-p-green-module-bind-audit-018.sh [--wrapper-summary FILE | --run-summary FILE | --evidence-dir DIR]

Reviews the future P-GREEN 018 read-only module/bind audit. The review checks
the guarded runner summary, the inner Pixel no-handoff run summary, stock
restore evidence, and the retained /metadata/aconfig expose-pixel-d4-018 files.

This script is read-only. A positive downstream/HID/input signal is only a D4
candidate; D6 still needs display text, shell input, persistence, recovery, and
reproduction proof.

Options:
  --wrapper-summary FILE       Summary from run-p-green-module-bind-audit-018.sh.
  --run-summary FILE           Inner run-pixel-10-pro-xl-d1b-prekeyboard summary.
  --evidence-dir DIR           Postrestore evidence directory containing 018 files.
  -h, --help                   Show this help.

Environment:
  EXPOSE_BUILD_ROOT            Defaults to $HOME/expose-build.
  EXPECTED_SERIAL              Defaults to 63180DLCQ000AN.
  EXPECTED_PRODUCT             Defaults to mustang.
  EXPECTED_BUILD_FINGERPRINT   Defaults to CP1A.260405.005 mustang stock.
  EXPECTED_PROBE_INIT_BOOT_SHA256
                              Defaults to the corrected Google CPM 018 image.
  REQUIRE_018_SUPPLIER_REFRESH_FILES
                              When yes, require retained supplier/deferred,
                              device-link, and DP-altmode discriminator files.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
EXPECTED_SERIAL="${EXPECTED_SERIAL:-63180DLCQ000AN}"
EXPECTED_PRODUCT="${EXPECTED_PRODUCT:-mustang}"
EXPECTED_BUILD_FINGERPRINT="${EXPECTED_BUILD_FINGERPRINT:-google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys}"
EXPECTED_PROBE_INIT_BOOT_SHA256="${EXPECTED_PROBE_INIT_BOOT_SHA256:-45fb85ce18312f71698f6ed270f80d42f49da08575038f0cd05a530366ee10a4}"
EXPECTED_PROBE_BOOT_SHA256="${EXPECTED_PROBE_BOOT_SHA256:-2ba1d2acdd8f6493ba442135bce033845bfc361d8e9d889c0f76326a1b946749}"
EXPECTED_STOCK_INIT_BOOT_SHA256="${EXPECTED_STOCK_INIT_BOOT_SHA256:-65d428ae0f32fe69b43ef52263af5923c9d2dc651fa4b0defc6f878bde342ef7}"
REQUIRE_018_SUPPLIER_REFRESH_FILES="${REQUIRE_018_SUPPLIER_REFRESH_FILES:-no}"
WRAPPER_SUMMARY=""
RUN_SUMMARY=""
EVIDENCE_DIR=""
POSITIONAL=()
GAP_COUNT=0
PASS_COUNT=0

while [ "$#" -gt 0 ]; do
    case "$1" in
        --wrapper-summary)
            [ "$#" -ge 2 ] || { echo "ERROR: --wrapper-summary requires a value." >&2; exit 2; }
            WRAPPER_SUMMARY="$2"
            shift 2
            ;;
        --run-summary)
            [ "$#" -ge 2 ] || { echo "ERROR: --run-summary requires a value." >&2; exit 2; }
            RUN_SUMMARY="$2"
            shift 2
            ;;
        --evidence-dir)
            [ "$#" -ge 2 ] || { echo "ERROR: --evidence-dir requires a value." >&2; exit 2; }
            EVIDENCE_DIR="$2"
            shift 2
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            POSITIONAL+=("$1")
            shift
            ;;
    esac
done

if [ "${#POSITIONAL[@]}" -gt 1 ]; then
    usage
    exit 2
fi

summary_value_from() {
    local key="$1"
    local file="$2"

    awk -F= -v key="$key" '$1 == key { value = substr($0, length(key) + 2) } END { print value }' "$file" 2>/dev/null | tr -d '\r'
}

if [ "${#POSITIONAL[@]}" -eq 1 ]; then
    if [ -d "${POSITIONAL[0]}" ]; then
        EVIDENCE_DIR="${POSITIONAL[0]}"
    elif [ -n "$(summary_value_from run_summary "${POSITIONAL[0]}")" ]; then
        WRAPPER_SUMMARY="${POSITIONAL[0]}"
    else
        RUN_SUMMARY="${POSITIONAL[0]}"
    fi
fi

if [ -z "$WRAPPER_SUMMARY" ] && [ -z "$RUN_SUMMARY" ] && [ -z "$EVIDENCE_DIR" ]; then
    WRAPPER_SUMMARY="$(readlink -f "$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-module-bind-audit-018-runs/latest/summary.txt" 2>/dev/null || true)"
fi

summary_value() {
    summary_value_from "$1" "$RUN_SUMMARY"
}

pass() {
    PASS_COUNT=$((PASS_COUNT + 1))
    printf 'PASS  %s - %s\n' "$1" "$2"
}

gap() {
    GAP_COUNT=$((GAP_COUNT + 1))
    printf 'GAP   %s - %s\n' "$1" "$2"
}

require_file() {
    local path="$1"
    local label="$2"

    if [ -f "$path" ]; then
        pass "$label" "$path"
        return 0
    fi
    gap "$label" "missing:$path"
    return 1
}

optional_file() {
    local path="$1"
    local label="$2"

    if [ -f "$path" ]; then
        pass "$label" "$path"
        return 0
    fi
    printf 'SOFT  %s - %s\n' "$label" "missing:$path"
    return 0
}

require_dir() {
    local path="$1"
    local label="$2"

    if [ -d "$path" ]; then
        pass "$label" "$path"
        return 0
    fi
    gap "$label" "missing:$path"
    return 1
}

value_equals() {
    local label="$1"
    local actual="$2"
    local expected="$3"

    if [ "$actual" = "$expected" ]; then
        pass "$label" "$actual"
    else
        gap "$label" "expected=$expected actual=${actual:-missing}"
    fi
}

value_nonempty() {
    local label="$1"
    local actual="$2"

    if [ -n "$actual" ]; then
        pass "$label" "$actual"
    else
        gap "$label" missing
    fi
}

normalize_evidence_dir() {
    local dir="$1"

    if [ -d "$dir/metadata-aconfig" ]; then
        printf '%s\n' "$dir/metadata-aconfig"
    elif [ -d "$dir/aconfig" ]; then
        printf '%s\n' "$dir/aconfig"
    else
        printf '%s\n' "$dir"
    fi
}

path_for() {
    printf '%s/expose-pixel-d4-018-%s.txt\n' "$ACONFIG_DIR" "$1"
}

file_has() {
    local name="$1"
    local pattern="$2"
    local path

    path="$(path_for "$name")"
    [ -f "$path" ] && grep -E -i -q "$pattern" "$path"
}

any_file_has() {
    local pattern="$1"
    shift
    local name

    for name in "$@"; do
        if file_has "$name" "$pattern"; then
            return 0
        fi
    done
    return 1
}

file_meaningful_has() {
    local name="$1"
    local pattern="$2"
    local path

    path="$(path_for "$name")"
    file_meaningful "$name" && grep -E -i -q "$pattern" "$path"
}

any_meaningful_file_has() {
    local pattern="$1"
    shift
    local name

    for name in "$@"; do
        if file_meaningful_has "$name" "$pattern"; then
            return 0
        fi
    done
    return 1
}

file_meaningful() {
    local name="$1"
    local path

    path="$(path_for "$name")"
    [ -s "$path" ] && ! grep -E -i -q '^(open_errno=|missing$|not found$|none$)' "$path"
}

compact_line() {
    printf '%s\n' "$1" | tr -d '\r' | awk '{$1=$1; gsub(/[[:space:]]+/, " "); print}' | cut -c1-180
}

compact_meaningful_lines() {
    local limit="$1"
    shift
    local emitted=0
    local name
    local path
    local line
    local compacted

    for name in "$@"; do
        path="$(path_for "$name")"
        [ -f "$path" ] || continue
        while IFS= read -r line || [ -n "$line" ]; do
            compacted="$(compact_line "$line")"
            [ -n "$compacted" ] || continue
            if printf '%s\n' "$compacted" | grep -E -i -q '^(open_errno=|missing$|not found$|none$)'; then
                continue
            fi
            if [ "$emitted" -gt 0 ]; then
                printf '; '
            fi
            printf '%s:%s' "$name" "$compacted"
            emitted=$((emitted + 1))
            if [ "$emitted" -ge "$limit" ]; then
                printf '\n'
                return
            fi
        done <"$path"
    done

    if [ "$emitted" -eq 0 ]; then
        printf 'none\n'
    else
        printf '\n'
    fi
}

compact_matching_lines() {
    local limit="$1"
    local pattern="$2"
    shift 2
    local emitted=0
    local name
    local path
    local line
    local compacted

    for name in "$@"; do
        path="$(path_for "$name")"
        [ -f "$path" ] || continue
        while IFS= read -r line || [ -n "$line" ]; do
            compacted="$(compact_line "$line")"
            [ -n "$compacted" ] || continue
            if ! printf '%s\n' "$compacted" | grep -E -i -q "$pattern"; then
                continue
            fi
            if [ "$emitted" -gt 0 ]; then
                printf '; '
            fi
            printf '%s:%s' "$name" "$compacted"
            emitted=$((emitted + 1))
            if [ "$emitted" -ge "$limit" ]; then
                printf '\n'
                return
            fi
        done <"$path"
    done

    if [ "$emitted" -eq 0 ]; then
        printf 'none\n'
    else
        printf '\n'
    fi
}

yes_no() {
    if "$@"; then
        echo yes
    else
        echo no
    fi
}

postrestore_value() {
    local run_key="$1"
    local evidence_key="$2"
    local value=""

    if [ -n "$RUN_SUMMARY" ] && [ -f "$RUN_SUMMARY" ]; then
        value="$(summary_value "$run_key")"
    fi
    if [ -z "$value" ] && [ -n "${EVIDENCE_SUMMARY:-}" ] && [ -f "$EVIDENCE_SUMMARY" ]; then
        value="$(summary_value_from "$evidence_key" "$EVIDENCE_SUMMARY")"
    fi
    printf '%s\n' "$value"
}

classify() {
    if [ "$marker_done" != yes ]; then
        echo "INCOMPLETE_MISSING_018_DONE_MARKER"
    elif [ "$downstream" = yes ] && { [ "$hid" = yes ] || [ "$input" = yes ]; }; then
        echo "PROOF_D4_KEYBOARD_CANDIDATE_REVIEW"
    elif [ "$gcpm_present" = no ] || [ "$tcpm_present" = no ] || [ "$max77759_bind_present" = no ]; then
        echo "BIND_AUDIT_EXPLAINS_MISSING_POWER_TCPCI_CHAIN"
    elif [ "$usb_comm_true" = yes ]; then
        echo "USB_COMM_TRUE_NO_DOWNSTREAM_REVIEW"
    elif [ "$tcpm_debug_log_present" = no ]; then
        echo "BIND_AUDIT_MISSING_TCPM_DEBUGFS_REVIEW"
    elif [ "$xhci_present" = yes ] && [ "$downstream" = no ] && [ "$hid" = no ] && [ "$input" = no ]; then
        echo "BIND_CHAIN_PRESENT_STILL_NO_DOWNSTREAM"
    else
        echo "BIND_AUDIT_INCONCLUSIVE_REVIEW"
    fi
}

echo "P-GREEN Module/Bind Audit 018 Review"
echo "expected_serial=$EXPECTED_SERIAL"
echo "expected_product=$EXPECTED_PRODUCT"

if [ -n "$WRAPPER_SUMMARY" ]; then
    echo "wrapper_summary=$WRAPPER_SUMMARY"
    if require_file "$WRAPPER_SUMMARY" wrapper_summary; then
        value_equals wrapper_result "$(summary_value_from result "$WRAPPER_SUMMARY")" MODULE_BIND_AUDIT_018_RUN_COMPLETE_REVIEW_REQUIRED
        value_equals wrapper_qualification_result "$(summary_value_from qualification_result "$WRAPPER_SUMMARY")" PASS_QUALIFICATION_SMOKE
        value_equals wrapper_probe_init_boot_status "$(summary_value_from probe_init_boot_status "$WRAPPER_SUMMARY")" pass
        value_equals wrapper_probe_boot_status "$(summary_value_from probe_boot_status "$WRAPPER_SUMMARY")" pass
        value_equals wrapper_stock_init_boot_status "$(summary_value_from stock_init_boot_status "$WRAPPER_SUMMARY")" pass
        RUN_SUMMARY="$(summary_value_from run_summary "$WRAPPER_SUMMARY")"
    fi
fi

if [ -n "$RUN_SUMMARY" ]; then
    echo "run_summary=$RUN_SUMMARY"
    if require_file "$RUN_SUMMARY" run_summary; then
        value_equals run_result "$(summary_value result)" done
        value_equals android_serial "$(summary_value android_serial)" "$EXPECTED_SERIAL"
        value_equals fastboot_serial "$(summary_value fastboot_serial)" "$EXPECTED_SERIAL"
        value_equals probe_init_boot_image_sha256 "$(summary_value probe_init_boot_image_sha256)" "$EXPECTED_PROBE_INIT_BOOT_SHA256"
        value_equals probe_boot_image_sha256 "$(summary_value probe_boot_image_sha256)" "$EXPECTED_PROBE_BOOT_SHA256"
        value_equals stock_init_boot_image_sha256 "$(summary_value stock_init_boot_image_sha256)" "$EXPECTED_STOCK_INIT_BOOT_SHA256"
        value_equals preflight_product "$(summary_value preflight_product)" "$EXPECTED_PRODUCT"
        value_equals no_handoff_fastboot_return "$(summary_value no_handoff_fastboot_return)" 1
        value_equals restore_stock_init_boot_begin "$(summary_value restore_stock_init_boot_begin)" 1
        value_equals fastboot_return_product "$(summary_value fastboot_return_product)" "$EXPECTED_PRODUCT"
        EVIDENCE_DIR="$(summary_value postrestore_evidence_dir)"
    fi
fi

if [ -z "$EVIDENCE_DIR" ]; then
    gap postrestore_evidence_dir missing
else
    echo "evidence_dir=$EVIDENCE_DIR"
    require_dir "$EVIDENCE_DIR" postrestore_evidence_dir
fi

EVIDENCE_SUMMARY="$EVIDENCE_DIR/summary.txt"
if [ -n "$EVIDENCE_DIR" ] && [ -d "$EVIDENCE_DIR" ]; then
    require_file "$EVIDENCE_SUMMARY" postrestore_evidence_summary
    value_equals postrestore_adb_state "$(postrestore_value postrestore_adb_state adb_state)" device
    value_equals postrestore_boot_completed "$(postrestore_value postrestore_boot_completed boot_completed)" 1
    value_equals postrestore_build_fingerprint "$(postrestore_value postrestore_build_fingerprint build_fingerprint)" "$EXPECTED_BUILD_FINGERPRINT"
    value_nonempty postrestore_proc_version "$(postrestore_value postrestore_proc_version proc_version)"
    value_equals evidence_serial "$(summary_value_from serial "$EVIDENCE_SUMMARY")" "$EXPECTED_SERIAL"
fi

ACONFIG_DIR="$(normalize_evidence_dir "$EVIDENCE_DIR")"
echo "aconfig_dir=$ACONFIG_DIR"
if ! require_dir "$ACONFIG_DIR" retained_018_aconfig_dir; then
    echo
    echo "pass_count=$PASS_COUNT"
    echo "gap_count=$GAP_COUNT"
    echo "result=FAIL_REVIEW_GAPS"
    exit 1
fi

for required_name in \
    module-bind-audit-phase \
    sys-bus-t8 \
    sys-class-t8 \
    spmi-drivers-t8 \
    spmi-devices-t8 \
    power-supply-t8 \
    typec-class-t8 \
    usb-role-class-t8 \
    usb-devices-t8 \
    input-t8 \
    hidraw-t8 \
    debug-usb-t8 \
    debug-usb-devices-t8 \
    tcpm-debug-log-spmi-t8 \
    tcpm-debug-log-tcpc-t8 \
    tcpm-debug-log-plain-t8 \
    tcpm-debug-log-psy-t8 \
    regmap-tcpc-spmi-name-t8 \
    regmap-tcpc-spmi-range-t8 \
    regmap-spmi-tcpc-name-t8 \
    regmap-spmi-tcpc-range-t8 \
    regmap-10-0025-name-t8 \
    regmap-10-0025-range-t8 \
    regmap-10-0022-name-t8 \
    regmap-10-0022-range-t8 \
    power-supply-t28 \
    typec-class-t28 \
    usb-role-class-t28 \
    usb-devices-t28 \
    input-t28 \
    hidraw-t28 \
    debug-usb-t28 \
    debug-usb-devices-t28 \
    tcpm-debug-log-spmi-t28 \
    tcpm-debug-log-tcpc-t28 \
    tcpm-debug-log-plain-t28 \
    tcpm-debug-log-psy-t28 \
    regmap-tcpc-spmi-name-t28 \
    regmap-tcpc-spmi-range-t28 \
    regmap-spmi-tcpc-name-t28 \
    regmap-spmi-tcpc-range-t28 \
    regmap-10-0025-name-t28 \
    regmap-10-0025-range-t28 \
    regmap-10-0022-name-t28 \
    regmap-10-0022-range-t28 \
    kmsg-module \
    kmsg-probe \
    kmsg-tcpm \
    kmsg-max777 \
    kmsg-usb-comm
do
    require_file "$(path_for "$required_name")" "retained_$required_name" || true
done

for optional_name in \
    proc-modules-t8 \
    sys-module-t8 \
    platform-drivers-t8 \
    platform-devices-t8 \
    proc-modules-t28
do
    optional_file "$(path_for "$optional_name")" "retained_$optional_name"
done

if [ "$REQUIRE_018_SUPPLIER_REFRESH_FILES" = yes ]; then
    for required_name in \
        sys-module-t28 \
        drv-max77759tcpc-t8 \
        drv-xhci-hcd-t8 \
        gcpm-dir-t8 \
        tcpm-psy-dir-t8 \
        port0-dir-t8 \
        xhci-nested-t8 \
        role-tcpc-device-t8 \
        debug-regmap-t8 \
        debug-regmap-t28 \
        devices-deferred-t8 \
        regulator-class-t8 \
        gcpm-uevent-t8 \
        usb-uevent-t8 \
        usb-voltage-now-t8 \
        usb-current-now-t8 \
        usb-voltage-max-t8 \
        usb-current-max-t8 \
        tcpm-uevent-t8 \
        tcpm-voltage-now-t8 \
        tcpm-current-now-t8 \
        tcpm-voltage-max-t8 \
        tcpm-current-max-t8 \
        mode1-active-t8 \
        dp-enabled-t8 \
        role-c450-waiting-supplier-t8 \
        role-c400-waiting-supplier-t8 \
        role-c410-waiting-supplier-t8 \
        role-tcpc-waiting-supplier-t8 \
        role-eusb-waiting-supplier-t8 \
        role-c450-device-t8 \
        role-c400-device-t8 \
        role-c410-device-t8 \
        role-eusb-device-t8 \
        c450-waiting-supplier-t8 \
        c400-nested-waiting-supplier-t8 \
        c400-root-waiting-supplier-t8 \
        xhci-waiting-supplier-t8 \
        waiting-supplier-paths-t8 \
        devlinks-supplier-t8 \
        devlinks-consumer-t8 \
        typec-mode-paths-t8 \
        regulator-2-name-t8 \
        regulator-2-state-t8 \
        regulator-2-microvolts-t8 \
        regulator-2-num-users-t8 \
        regulator-2-uevent-t8 \
        fixed-usb-vreg-paths-t8 \
        devices-deferred-t28 \
        regulator-class-t28 \
        gcpm-uevent-t28 \
        usb-uevent-t28 \
        usb-voltage-now-t28 \
        usb-current-now-t28 \
        usb-voltage-max-t28 \
        usb-current-max-t28 \
        tcpm-uevent-t28 \
        tcpm-voltage-now-t28 \
        tcpm-current-now-t28 \
        tcpm-voltage-max-t28 \
        tcpm-current-max-t28 \
        dp-enabled-t28 \
        mode1-active-t28 \
        role-c400-t28 \
        role-c410-t28 \
        role-c450-waiting-supplier-t28 \
        role-c400-waiting-supplier-t28 \
        role-c410-waiting-supplier-t28 \
        role-tcpc-waiting-supplier-t28 \
        role-eusb-waiting-supplier-t28 \
        role-c450-device-t28 \
        role-c400-device-t28 \
        role-c410-device-t28 \
        role-tcpc-device-t28 \
        role-eusb-device-t28 \
        c450-waiting-supplier-t28 \
        c400-nested-waiting-supplier-t28 \
        c400-root-waiting-supplier-t28 \
        xhci-waiting-supplier-t28 \
        waiting-supplier-paths-t28 \
        devlinks-supplier-t28 \
        devlinks-consumer-t28 \
        typec-mode-paths-t28 \
        regulator-2-name-t28 \
        regulator-2-state-t28 \
        regulator-2-microvolts-t28 \
        regulator-2-num-users-t28 \
        regulator-2-uevent-t28 \
        fixed-usb-vreg-paths-t28 \
        kmsg-defer \
        kmsg-google-charger \
        kmsg-tcpci \
        kmsg-typec \
        kmsg-xhci \
        kmsg-hid \
        kmsg-supplier \
        kmsg-devlink \
        kmsg-altmode \
        kmsg-displayport \
        kmsg-regulator \
        kmsg-vbus
    do
        require_file "$(path_for "$required_name")" "retained_$required_name" || true
    done
fi

marker_done="$(yes_no file_has module-bind-audit-phase 'phase=done')"
google_charger_module="$(yes_no any_file_has 'google[_-]charger|google,charger' proc-modules-t8 proc-modules-t28 sys-module-t8 sys-module-t28 kmsg-google-charger)"
max777_module="$(yes_no any_file_has 'max777|tcpci|maxim' proc-modules-t8 proc-modules-t28 sys-module-t8 sys-module-t28 kmsg-max777 kmsg-tcpci)"
gcpm_present="$(yes_no any_meaningful_file_has '(^|[[:space:]/])gcpm($|[[:space:]/])|POWER_SUPPLY_NAME=gcpm' power-supply-t8 power-supply-t28 gcpm-dir-t8 gcpm-uevent-t8 gcpm-uevent-t28)"
tcpm_present="$(yes_no any_file_has 'tcpm-source-psy-spmi-max77759tcpc|tcpm' power-supply-t8 power-supply-t28 tcpm-psy-dir-t8 kmsg-tcpm)"
max77759_bind_present="$(yes_no any_file_has 'max77759|spmi.*4|role-switch' drv-max77759tcpc-t8 role-tcpc-device-t8 role-tcpc-device-t28 usb-role-class-t8 usb-role-class-t28 kmsg-max777)"
typec_present="$(yes_no any_file_has 'port0|typec' typec-class-t8 typec-class-t28 port0-dir-t8 kmsg-typec)"
xhci_present="$(yes_no any_file_has 'xhci-hcd|usb1|usb2|1-0:1\\.0|2-0:1\\.0' usb-devices-t8 usb-devices-t28 xhci-nested-t8 drv-xhci-hcd-t8 kmsg-xhci)"
downstream="$(yes_no any_file_has '(^|[[:space:]])[12]-[1-9]' usb-devices-t8 usb-devices-t28)"
hid="$(yes_no any_meaningful_file_has 'hidraw[0-9]|hid-generic|usbhid|hid' hidraw-t8 hidraw-t28)"
input="$(yes_no any_meaningful_file_has 'usb|hid|keyboard|kbd|key' input-t8 input-t28)"
tcpm_debug_log_present="$(yes_no any_file_has 'Requesting mux state|Setting usb_comm capable|PD TX|Requesting PDO|cc=.*vbus|SRC_|SNK_' tcpm-debug-log-spmi-t8 tcpm-debug-log-tcpc-t8 tcpm-debug-log-plain-t8 tcpm-debug-log-psy-t8 tcpm-debug-log-spmi-t28 tcpm-debug-log-tcpc-t28 tcpm-debug-log-plain-t28 tcpm-debug-log-psy-t28)"
tcpm_debug_mux_host="$(yes_no any_file_has 'Requesting mux state [0-9]+, usb-role 1' tcpm-debug-log-spmi-t8 tcpm-debug-log-tcpc-t8 tcpm-debug-log-plain-t8 tcpm-debug-log-psy-t8 tcpm-debug-log-spmi-t28 tcpm-debug-log-tcpc-t28 tcpm-debug-log-plain-t28 tcpm-debug-log-psy-t28)"
tcpm_debug_pd_traffic="$(yes_no any_file_has 'PD (RX|TX)|Requesting (A?PDO)|state change' tcpm-debug-log-spmi-t8 tcpm-debug-log-tcpc-t8 tcpm-debug-log-plain-t8 tcpm-debug-log-psy-t8 tcpm-debug-log-spmi-t28 tcpm-debug-log-tcpc-t28 tcpm-debug-log-plain-t28 tcpm-debug-log-psy-t28)"
tcpm_debug_usb_comm_false="$(yes_no any_file_has 'Setting usb_comm capable false|usb_comm.*false|comm.*capable.*false' tcpm-debug-log-spmi-t8 tcpm-debug-log-tcpc-t8 tcpm-debug-log-plain-t8 tcpm-debug-log-psy-t8 tcpm-debug-log-spmi-t28 tcpm-debug-log-tcpc-t28 tcpm-debug-log-plain-t28 tcpm-debug-log-psy-t28)"
tcpm_debug_usb_comm_true="$(yes_no any_file_has 'Setting usb_comm capable true|usb_comm.*true|comm.*capable.*true' tcpm-debug-log-spmi-t8 tcpm-debug-log-tcpc-t8 tcpm-debug-log-plain-t8 tcpm-debug-log-psy-t8 tcpm-debug-log-spmi-t28 tcpm-debug-log-tcpc-t28 tcpm-debug-log-plain-t28 tcpm-debug-log-psy-t28)"
usb_comm_true="$(yes_no any_file_has 'Setting usb_comm capable true|usb_comm capable true|comm capable true' kmsg-usb-comm kmsg-tcpm kmsg-max777 tcpm-debug-log-spmi-t8 tcpm-debug-log-tcpc-t8 tcpm-debug-log-plain-t8 tcpm-debug-log-psy-t8 tcpm-debug-log-spmi-t28 tcpm-debug-log-tcpc-t28 tcpm-debug-log-plain-t28 tcpm-debug-log-psy-t28)"
tcpc_regmap_present="$(yes_no any_meaningful_file_has 'tcpci|max77759|maxim|max777|(^|[[:space:]])0-95($|[[:space:]])|(^|[[:space:]])00-95($|[[:space:]])' regmap-tcpc-spmi-name-t8 regmap-tcpc-spmi-range-t8 regmap-spmi-tcpc-name-t8 regmap-spmi-tcpc-range-t8 regmap-10-0025-name-t8 regmap-10-0025-range-t8 regmap-10-0022-name-t8 regmap-10-0022-range-t8 regmap-tcpc-spmi-name-t28 regmap-tcpc-spmi-range-t28 regmap-spmi-tcpc-name-t28 regmap-spmi-tcpc-range-t28 regmap-10-0025-name-t28 regmap-10-0025-range-t28 regmap-10-0022-name-t28 regmap-10-0022-range-t28 debug-regmap-t8 debug-regmap-t28)"
tcpc_regmap_range_0_95="$(yes_no any_meaningful_file_has '(^|[[:space:]])0-95($|[[:space:]])|(^|[[:space:]])00-95($|[[:space:]])' regmap-tcpc-spmi-range-t8 regmap-spmi-tcpc-range-t8 regmap-10-0025-range-t8 regmap-10-0022-range-t8 regmap-tcpc-spmi-range-t28 regmap-spmi-tcpc-range-t28 regmap-10-0025-range-t28 regmap-10-0022-range-t28)"
deferred_probe_listed="$(yes_no any_meaningful_file_has '[[:alnum:]_./:-]' devices-deferred-t8 devices-deferred-t28 kmsg-defer)"
regulator_class_present="$(yes_no any_meaningful_file_has 'regulator' regulator-class-t8 regulator-class-t28 kmsg-regulator)"
regulator_2_present="$(yes_no any_meaningful_file_has '[[:alnum:]_./:-]' regulator-2-name-t8 regulator-2-uevent-t8 regulator-2-name-t28 regulator-2-uevent-t28)"
fixed_usb_vreg_paths="$(yes_no any_meaningful_file_has 'fixed_usb_vreg' fixed-usb-vreg-paths-t8 fixed-usb-vreg-paths-t28)"
usb_power_uevent_present="$(yes_no any_meaningful_file_has 'POWER_SUPPLY_NAME=usb' usb-uevent-t8 usb-uevent-t28)"
tcpm_power_uevent_present="$(yes_no any_meaningful_file_has 'POWER_SUPPLY_NAME=tcpm-source-psy-spmi-max77759tcpc|POWER_SUPPLY_USB_TYPE' tcpm-uevent-t8 tcpm-uevent-t28)"
usb_voltage_current_present="$(yes_no any_meaningful_file_has '[1-9][0-9]{3,}' usb-voltage-now-t8 usb-current-now-t8 usb-voltage-max-t8 usb-current-max-t8 usb-voltage-now-t28 usb-current-now-t28 usb-voltage-max-t28 usb-current-max-t28)"
tcpm_voltage_current_present="$(yes_no any_meaningful_file_has '[1-9][0-9]{3,}' tcpm-voltage-now-t8 tcpm-current-now-t8 tcpm-voltage-max-t8 tcpm-current-max-t8 tcpm-voltage-now-t28 tcpm-current-now-t28 tcpm-voltage-max-t28 tcpm-current-max-t28)"
waiting_supplier_paths="$(yes_no any_meaningful_file_has 'waiting_for_supplier' waiting-supplier-paths-t8 waiting-supplier-paths-t28)"
role_switch_waiting_supplier_values="$(yes_no any_meaningful_file_has '(^|[^0-9])[01]([^0-9]|$)' role-c450-waiting-supplier-t8 role-c400-waiting-supplier-t8 role-c410-waiting-supplier-t8 role-tcpc-waiting-supplier-t8 role-eusb-waiting-supplier-t8 role-c450-waiting-supplier-t28 role-c400-waiting-supplier-t28 role-c410-waiting-supplier-t28 role-tcpc-waiting-supplier-t28 role-eusb-waiting-supplier-t28)"
role_switch_waiting_supplier_active="$(yes_no any_meaningful_file_has '(^|[^0-9])1([^0-9]|$)' role-c450-waiting-supplier-t8 role-c400-waiting-supplier-t8 role-c410-waiting-supplier-t8 role-tcpc-waiting-supplier-t8 role-eusb-waiting-supplier-t8 role-c450-waiting-supplier-t28 role-c400-waiting-supplier-t28 role-c410-waiting-supplier-t28 role-tcpc-waiting-supplier-t28 role-eusb-waiting-supplier-t28)"
role_switch_device_links="$(yes_no any_meaningful_file_has '[[:alnum:]_./:@-]' role-c450-device-t8 role-c400-device-t8 role-c410-device-t8 role-tcpc-device-t8 role-eusb-device-t8 role-c450-device-t28 role-c400-device-t28 role-c410-device-t28 role-tcpc-device-t28 role-eusb-device-t28)"
waiting_supplier_active="$(yes_no any_meaningful_file_has '(^|[^0-9])1([^0-9]|$)' c450-waiting-supplier-t8 c400-nested-waiting-supplier-t8 c400-root-waiting-supplier-t8 xhci-waiting-supplier-t8 role-c450-waiting-supplier-t8 role-c400-waiting-supplier-t8 role-c410-waiting-supplier-t8 role-tcpc-waiting-supplier-t8 role-eusb-waiting-supplier-t8 c450-waiting-supplier-t28 c400-nested-waiting-supplier-t28 c400-root-waiting-supplier-t28 xhci-waiting-supplier-t28 role-c450-waiting-supplier-t28 role-c400-waiting-supplier-t28 role-c410-waiting-supplier-t28 role-tcpc-waiting-supplier-t28 role-eusb-waiting-supplier-t28)"
device_link_paths="$(yes_no any_meaningful_file_has 'supplier:|consumer:' devlinks-supplier-t8 devlinks-consumer-t8 devlinks-supplier-t28 devlinks-consumer-t28 kmsg-devlink)"
dp_altmode_active="$(yes_no any_file_has 'yes|1|active' mode1-active-t8 dp-enabled-t8 mode1-active-t28 dp-enabled-t28 typec-mode-paths-t8 typec-mode-paths-t28 kmsg-altmode kmsg-displayport)"
deferred_probe_detail="$(compact_meaningful_lines 6 devices-deferred-t8 devices-deferred-t28 kmsg-defer)"
waiting_supplier_paths_detail="$(compact_meaningful_lines 8 waiting-supplier-paths-t8 waiting-supplier-paths-t28)"
waiting_supplier_active_detail="$(compact_matching_lines 8 '(^|[^0-9])1([^0-9]|$)' c450-waiting-supplier-t8 c400-nested-waiting-supplier-t8 c400-root-waiting-supplier-t8 xhci-waiting-supplier-t8 role-c450-waiting-supplier-t8 role-c400-waiting-supplier-t8 role-c410-waiting-supplier-t8 role-tcpc-waiting-supplier-t8 role-eusb-waiting-supplier-t8 c450-waiting-supplier-t28 c400-nested-waiting-supplier-t28 c400-root-waiting-supplier-t28 xhci-waiting-supplier-t28 role-c450-waiting-supplier-t28 role-c400-waiting-supplier-t28 role-c410-waiting-supplier-t28 role-tcpc-waiting-supplier-t28 role-eusb-waiting-supplier-t28)"
role_switch_waiting_supplier_detail="$(compact_meaningful_lines 10 role-c450-waiting-supplier-t8 role-c400-waiting-supplier-t8 role-c410-waiting-supplier-t8 role-tcpc-waiting-supplier-t8 role-eusb-waiting-supplier-t8 role-c450-waiting-supplier-t28 role-c400-waiting-supplier-t28 role-c410-waiting-supplier-t28 role-tcpc-waiting-supplier-t28 role-eusb-waiting-supplier-t28)"
role_switch_device_link_detail="$(compact_meaningful_lines 8 role-c450-device-t8 role-c400-device-t8 role-c410-device-t8 role-tcpc-device-t8 role-eusb-device-t8 role-c450-device-t28 role-c400-device-t28 role-c410-device-t28 role-tcpc-device-t28 role-eusb-device-t28)"
device_link_detail="$(compact_meaningful_lines 8 devlinks-supplier-t8 devlinks-consumer-t8 devlinks-supplier-t28 devlinks-consumer-t28 kmsg-devlink)"
dp_altmode_detail="$(compact_meaningful_lines 6 mode1-active-t8 dp-enabled-t8 mode1-active-t28 dp-enabled-t28 typec-mode-paths-t8 typec-mode-paths-t28 kmsg-altmode kmsg-displayport)"
verdict="$(classify)"

echo
echo "marker_done=$marker_done"
echo "google_charger_module=$google_charger_module"
echo "max777_module=$max777_module"
echo "gcpm_present=$gcpm_present"
echo "tcpm_present=$tcpm_present"
echo "max77759_bind_present=$max77759_bind_present"
echo "typec_present=$typec_present"
echo "xhci_present=$xhci_present"
echo "downstream=$downstream"
echo "hid=$hid"
echo "input=$input"
echo "tcpm_debug_log_present=$tcpm_debug_log_present"
echo "tcpm_debug_mux_host=$tcpm_debug_mux_host"
echo "tcpm_debug_pd_traffic=$tcpm_debug_pd_traffic"
echo "tcpm_debug_usb_comm_false=$tcpm_debug_usb_comm_false"
echo "tcpm_debug_usb_comm_true=$tcpm_debug_usb_comm_true"
echo "usb_comm_true=$usb_comm_true"
echo "tcpc_regmap_present=$tcpc_regmap_present"
echo "tcpc_regmap_range_0_95=$tcpc_regmap_range_0_95"
echo "deferred_probe_listed=$deferred_probe_listed"
echo "regulator_class_present=$regulator_class_present"
echo "regulator_2_present=$regulator_2_present"
echo "fixed_usb_vreg_paths=$fixed_usb_vreg_paths"
echo "usb_power_uevent_present=$usb_power_uevent_present"
echo "tcpm_power_uevent_present=$tcpm_power_uevent_present"
echo "usb_voltage_current_present=$usb_voltage_current_present"
echo "tcpm_voltage_current_present=$tcpm_voltage_current_present"
echo "waiting_supplier_paths=$waiting_supplier_paths"
echo "role_switch_waiting_supplier_values=$role_switch_waiting_supplier_values"
echo "role_switch_waiting_supplier_active=$role_switch_waiting_supplier_active"
echo "role_switch_device_links=$role_switch_device_links"
echo "waiting_supplier_active=$waiting_supplier_active"
echo "device_link_paths=$device_link_paths"
echo "dp_altmode_active=$dp_altmode_active"
echo "deferred_probe_detail=$deferred_probe_detail"
echo "waiting_supplier_paths_detail=$waiting_supplier_paths_detail"
echo "waiting_supplier_active_detail=$waiting_supplier_active_detail"
echo "role_switch_waiting_supplier_detail=$role_switch_waiting_supplier_detail"
echo "role_switch_device_link_detail=$role_switch_device_link_detail"
echo "device_link_detail=$device_link_detail"
echo "dp_altmode_detail=$dp_altmode_detail"
echo "verdict=$verdict"
echo "pass_count=$PASS_COUNT"
echo "gap_count=$GAP_COUNT"

if [ "$GAP_COUNT" -ne 0 ]; then
    echo "result=FAIL_REVIEW_GAPS"
    exit 1
fi

case "$verdict" in
    PROOF_D4_KEYBOARD_CANDIDATE_REVIEW|USB_COMM_TRUE_NO_DOWNSTREAM_REVIEW)
        echo "result=PASS_018_POSITIVE_USB_DELTA_REVIEW_REQUIRED"
        ;;
    BIND_AUDIT_MISSING_TCPM_DEBUGFS_REVIEW|BIND_AUDIT_EXPLAINS_MISSING_POWER_TCPCI_CHAIN|BIND_CHAIN_PRESENT_STILL_NO_DOWNSTREAM|BIND_AUDIT_INCONCLUSIVE_REVIEW)
        echo "result=PASS_018_BIND_AUDIT_CLASSIFIED"
        ;;
    *)
        echo "result=FAIL_018_INCOMPLETE"
        exit 1
        ;;
esac
