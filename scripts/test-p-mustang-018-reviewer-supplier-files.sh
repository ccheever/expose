#!/bin/bash
# Expose OS - fixture tests for P-MUSTANG 018 supplier-refresh reviewer gates.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel)"
TMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/p-mustang-018-reviewer-test.XXXXXX")"
trap 'rm -rf "$TMP_ROOT"' EXIT

EVIDENCE_ROOT="$TMP_ROOT/evidence"
ACONFIG_DIR="$EVIDENCE_ROOT/metadata-aconfig"
mkdir -p "$ACONFIG_DIR"

cat >"$EVIDENCE_ROOT/summary.txt" <<'EOF_SUMMARY'
adb_state=device
boot_completed=1
build_fingerprint=google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys
proc_version=Linux version fixture
serial=58160DLCQ001ZL
EOF_SUMMARY

write_evidence() {
    local name="$1"
    local content="${2:-none}"

    printf '%s\n' "$content" >"$ACONFIG_DIR/expose-pixel-d4-018-$name.txt"
}

BASE_REQUIRED=(
    module-bind-audit-phase
    proc-modules-t8
    sys-module-t8
    sys-bus-t8
    sys-class-t8
    platform-drivers-t8
    platform-devices-t8
    spmi-drivers-t8
    spmi-devices-t8
    power-supply-t8
    typec-class-t8
    usb-role-class-t8
    usb-devices-t8
    input-t8
    hidraw-t8
    debug-usb-t8
    debug-usb-devices-t8
    tcpm-debug-log-spmi-t8
    tcpm-debug-log-tcpc-t8
    tcpm-debug-log-plain-t8
    tcpm-debug-log-psy-t8
    regmap-tcpc-spmi-name-t8
    regmap-tcpc-spmi-range-t8
    regmap-spmi-tcpc-name-t8
    regmap-spmi-tcpc-range-t8
    regmap-10-0025-name-t8
    regmap-10-0025-range-t8
    regmap-10-0022-name-t8
    regmap-10-0022-range-t8
    proc-modules-t28
    power-supply-t28
    typec-class-t28
    usb-role-class-t28
    usb-devices-t28
    input-t28
    hidraw-t28
    debug-usb-t28
    debug-usb-devices-t28
    tcpm-debug-log-spmi-t28
    tcpm-debug-log-tcpc-t28
    tcpm-debug-log-plain-t28
    tcpm-debug-log-psy-t28
    regmap-tcpc-spmi-name-t28
    regmap-tcpc-spmi-range-t28
    regmap-spmi-tcpc-name-t28
    regmap-spmi-tcpc-range-t28
    regmap-10-0025-name-t28
    regmap-10-0025-range-t28
    regmap-10-0022-name-t28
    regmap-10-0022-range-t28
    kmsg-module
    kmsg-probe
    kmsg-tcpm
    kmsg-max777
    kmsg-usb-comm
)

SUPPLIER_REQUIRED=(
    sys-module-t28
    drv-max77759tcpc-t8
    drv-xhci-hcd-t8
    gcpm-dir-t8
    tcpm-psy-dir-t8
    port0-dir-t8
    xhci-nested-t8
    role-tcpc-device-t8
    debug-regmap-t8
    debug-regmap-t28
    devices-deferred-t8
    regulator-class-t8
    gcpm-uevent-t8
    usb-uevent-t8
    usb-voltage-now-t8
    usb-current-now-t8
    usb-voltage-max-t8
    usb-current-max-t8
    tcpm-uevent-t8
    tcpm-voltage-now-t8
    tcpm-current-now-t8
    tcpm-voltage-max-t8
    tcpm-current-max-t8
    mode1-active-t8
    dp-enabled-t8
    role-c450-waiting-supplier-t8
    role-c400-waiting-supplier-t8
    role-c410-waiting-supplier-t8
    role-tcpc-waiting-supplier-t8
    role-eusb-waiting-supplier-t8
    role-c450-device-t8
    role-c400-device-t8
    role-c410-device-t8
    role-eusb-device-t8
    c450-waiting-supplier-t8
    c400-nested-waiting-supplier-t8
    c400-root-waiting-supplier-t8
    xhci-waiting-supplier-t8
    waiting-supplier-paths-t8
    devlinks-supplier-t8
    devlinks-consumer-t8
    typec-mode-paths-t8
    regulator-2-name-t8
    regulator-2-state-t8
    regulator-2-microvolts-t8
    regulator-2-num-users-t8
    regulator-2-uevent-t8
    fixed-usb-vreg-paths-t8
    devices-deferred-t28
    regulator-class-t28
    gcpm-uevent-t28
    usb-uevent-t28
    usb-voltage-now-t28
    usb-current-now-t28
    usb-voltage-max-t28
    usb-current-max-t28
    tcpm-uevent-t28
    tcpm-voltage-now-t28
    tcpm-current-now-t28
    tcpm-voltage-max-t28
    tcpm-current-max-t28
    dp-enabled-t28
    mode1-active-t28
    role-c400-t28
    role-c410-t28
    role-c450-waiting-supplier-t28
    role-c400-waiting-supplier-t28
    role-c410-waiting-supplier-t28
    role-tcpc-waiting-supplier-t28
    role-eusb-waiting-supplier-t28
    role-c450-device-t28
    role-c400-device-t28
    role-c410-device-t28
    role-tcpc-device-t28
    role-eusb-device-t28
    c450-waiting-supplier-t28
    c400-nested-waiting-supplier-t28
    c400-root-waiting-supplier-t28
    xhci-waiting-supplier-t28
    waiting-supplier-paths-t28
    devlinks-supplier-t28
    devlinks-consumer-t28
    typec-mode-paths-t28
    regulator-2-name-t28
    regulator-2-state-t28
    regulator-2-microvolts-t28
    regulator-2-num-users-t28
    regulator-2-uevent-t28
    fixed-usb-vreg-paths-t28
    kmsg-defer
    kmsg-google-charger
    kmsg-tcpci
    kmsg-typec
    kmsg-xhci
    kmsg-hid
    kmsg-supplier
    kmsg-devlink
    kmsg-altmode
    kmsg-displayport
    kmsg-regulator
    kmsg-vbus
)

assert_payload_retains_required_files() {
    local payload="$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-pixel-module-bind-audit-018-readonly.rc"
    local missing=()
    local name

    for name in "${BASE_REQUIRED[@]}" "${SUPPLIER_REQUIRED[@]}"; do
        if ! grep -Fq "/expose-metadata/aconfig/expose-pixel-d4-018-$name.txt" "$payload"; then
            missing+=("$name")
        fi
    done

    if [ "${#missing[@]}" -gt 0 ]; then
        printf 'FAIL payload_retains_required_files missing=%s\n' "${missing[*]}" >&2
        exit 1
    fi

    printf 'PASS payload_retains_required_files\n'
}

assert_payload_retains_required_files

for name in "${BASE_REQUIRED[@]}" "${SUPPLIER_REQUIRED[@]}"; do
    write_evidence "$name"
done

write_evidence module-bind-audit-phase 'version=1,label=pixel-d4-module-bind-audit-018,phase=done'
write_evidence proc-modules-t8 'max77759tcpc'
write_evidence proc-modules-t28 'max77759tcpc'
write_evidence sys-module-t8 'max77759tcpc'
write_evidence power-supply-t8 $'gcpm\ntcpm-source-psy-spmi-max77759tcpc'
write_evidence power-supply-t28 $'gcpm\ntcpm-source-psy-spmi-max77759tcpc'
write_evidence typec-class-t8 'port0'
write_evidence typec-class-t28 'port0'
write_evidence usb-role-class-t8 $'c400000.dwc3-role-switch\nc410000.usb_phy-role-switch\nc450000.usb3-role-switch\ni2c-10-003e-eusb2-repeater-role-switch\nmax77759tcpc-spmi@4-role-switch'
write_evidence usb-role-class-t28 $'c400000.dwc3-role-switch\nc410000.usb_phy-role-switch\nc450000.usb3-role-switch\ni2c-10-003e-eusb2-repeater-role-switch\nmax77759tcpc-spmi@4-role-switch'
write_evidence usb-devices-t8 $'1-0:1.0\n2-0:1.0'
write_evidence usb-devices-t28 $'1-0:1.0\n2-0:1.0'
write_evidence tcpm-debug-log-spmi-t8 $'Requesting mux state 2, usb-role 1\nSetting usb_comm capable false'
write_evidence tcpm-debug-log-spmi-t28 $'Requesting mux state 2, usb-role 1\nSetting usb_comm capable false'
write_evidence regmap-tcpc-spmi-name-t8 'max77759tcpc'
write_evidence regmap-tcpc-spmi-range-t8 '0-95'
write_evidence regmap-tcpc-spmi-name-t28 'max77759tcpc'
write_evidence regmap-tcpc-spmi-range-t28 '0-95'
write_evidence regulator-class-t8 $'regulator.0\nregulator.2'
write_evidence regulator-class-t28 $'regulator.0\nregulator.2'
write_evidence regulator-2-name-t8 'fixed_usb_vreg'
write_evidence regulator-2-uevent-t8 'OF_NAME=fixed_usb_vreg'
write_evidence regulator-2-name-t28 'fixed_usb_vreg'
write_evidence regulator-2-uevent-t28 'OF_NAME=fixed_usb_vreg'
write_evidence mode1-active-t8 'yes'
write_evidence dp-enabled-t8 'N'
write_evidence mode1-active-t28 'yes'
write_evidence dp-enabled-t28 'N'
for role_name in c450 c400 c410 tcpc eusb; do
    write_evidence "role-$role_name-waiting-supplier-t8" '0'
    write_evidence "role-$role_name-waiting-supplier-t28" '0'
    write_evidence "role-$role_name-device-t8" "../../../devices/platform/$role_name-role-switch-device"
    write_evidence "role-$role_name-device-t28" "../../../devices/platform/$role_name-role-switch-device"
done
write_evidence fixed-usb-vreg-paths-t8 '/sys/devices/platform/fixed_usb_vreg'
write_evidence fixed-usb-vreg-paths-t28 '/sys/devices/platform/fixed_usb_vreg'
write_evidence usb-uevent-t8 'POWER_SUPPLY_NAME=usb'
write_evidence usb-uevent-t28 'POWER_SUPPLY_NAME=usb'
write_evidence tcpm-uevent-t8 $'POWER_SUPPLY_NAME=tcpm-source-psy-spmi-max77759tcpc\nPOWER_SUPPLY_USB_TYPE=USB_PD'
write_evidence tcpm-uevent-t28 $'POWER_SUPPLY_NAME=tcpm-source-psy-spmi-max77759tcpc\nPOWER_SUPPLY_USB_TYPE=USB_PD'
write_evidence usb-voltage-now-t8 '5000000'
write_evidence usb-current-now-t8 '3000000'
write_evidence usb-voltage-now-t28 '5000000'
write_evidence usb-current-now-t28 '3000000'
write_evidence tcpm-voltage-now-t8 '5000000'
write_evidence tcpm-current-now-t8 '3000000'
write_evidence tcpm-voltage-now-t28 '5000000'
write_evidence tcpm-current-now-t28 '3000000'
write_evidence kmsg-tcpm 'tcpm Requesting mux state 2, usb-role 1'
write_evidence kmsg-max777 'max77759 tcpc bound'
write_evidence kmsg-usb-comm 'usb_comm capable false'
write_evidence kmsg-google-charger 'google_charger probe complete'
write_evidence kmsg-tcpci 'tcpci max77759 probe complete'
write_evidence kmsg-typec 'typec port0 host'
write_evidence kmsg-xhci 'xhci-hcd root hub'
write_evidence kmsg-hid 'none'
write_evidence kmsg-regulator 'fixed_usb_vreg enabled'
write_evidence kmsg-vbus 'vbus source policy'
write_evidence role-c410-device-t28 '../../../devices/platform/c410-role-switch-device'
write_evidence devlinks-supplier-t28 'supplier:/sys/devices/platform/fixed_usb_vreg'
write_evidence devices-deferred-t28 'c410000.usb_phy-role-switch'

FULL_OUT="$TMP_ROOT/full.out"
if "$REPO_ROOT/scripts/review-p-mustang-module-bind-audit-018.sh" --evidence-dir "$EVIDENCE_ROOT" >"$FULL_OUT"; then
    grep -q '^result=PASS_018_BIND_AUDIT_CLASSIFIED$' "$FULL_OUT"
    grep -q '^regulator_class_present=yes$' "$FULL_OUT"
    grep -q '^fixed_usb_vreg_paths=yes$' "$FULL_OUT"
    grep -q '^usb_power_uevent_present=yes$' "$FULL_OUT"
    grep -q '^tcpm_voltage_current_present=yes$' "$FULL_OUT"
    grep -q '^role_switch_waiting_supplier_values=yes$' "$FULL_OUT"
    grep -q '^role_switch_waiting_supplier_active=no$' "$FULL_OUT"
    grep -q '^role_switch_device_links=yes$' "$FULL_OUT"
    grep -q '^dp_altmode_detail=.*dp-enabled-t28:N' "$FULL_OUT"
    grep -q '^deferred_probe_detail=.*devices-deferred-t28:c410000.usb_phy-role-switch' "$FULL_OUT"
    grep -q '^role_switch_device_link_detail=.*role-c410-device-t28:../../../devices/platform/c410-role-switch-device' "$FULL_OUT"
    grep -q '^device_link_detail=.*devlinks-supplier-t28:supplier:/sys/devices/platform/fixed_usb_vreg' "$FULL_OUT"
    echo "PASS supplier_refresh_complete"
else
    cat "$FULL_OUT" >&2
    exit 1
fi

MISSING_ROOT="$TMP_ROOT/missing-supplier"
cp -R "$EVIDENCE_ROOT" "$MISSING_ROOT"
rm "$MISSING_ROOT/metadata-aconfig/expose-pixel-d4-018-devlinks-supplier-t28.txt"
MISSING_OUT="$TMP_ROOT/missing.out"
if "$REPO_ROOT/scripts/review-p-mustang-module-bind-audit-018.sh" --evidence-dir "$MISSING_ROOT" >"$MISSING_OUT"; then
    cat "$MISSING_OUT" >&2
    echo "ERROR: P-MUSTANG review passed without a supplier-refresh file." >&2
    exit 1
fi
grep -q '^GAP   retained_devlinks-supplier-t28 - missing:' "$MISSING_OUT"
if ! grep -q '^result=FAIL_REVIEW_GAPS$' "$MISSING_OUT"; then
    cat "$MISSING_OUT" >&2
    exit 1
fi
echo "PASS supplier_refresh_missing_file_blocks"

MISSING_CLASSIFIER_ROOT="$TMP_ROOT/missing-classifier-source"
cp -R "$EVIDENCE_ROOT" "$MISSING_CLASSIFIER_ROOT"
rm "$MISSING_CLASSIFIER_ROOT/metadata-aconfig/expose-pixel-d4-018-role-tcpc-device-t8.txt"
MISSING_CLASSIFIER_OUT="$TMP_ROOT/missing-classifier.out"
if "$REPO_ROOT/scripts/review-p-mustang-module-bind-audit-018.sh" --evidence-dir "$MISSING_CLASSIFIER_ROOT" >"$MISSING_CLASSIFIER_OUT"; then
    cat "$MISSING_CLASSIFIER_OUT" >&2
    echo "ERROR: P-MUSTANG review passed without a classifier source file." >&2
    exit 1
fi
grep -q '^GAP   retained_role-tcpc-device-t8 - missing:' "$MISSING_CLASSIFIER_OUT"
if ! grep -q '^result=FAIL_REVIEW_GAPS$' "$MISSING_CLASSIFIER_OUT"; then
    cat "$MISSING_CLASSIFIER_OUT" >&2
    exit 1
fi
echo "PASS supplier_refresh_classifier_source_file_blocks"

ACTIVE_ROLE_ROOT="$TMP_ROOT/active-role-switch-supplier"
cp -R "$EVIDENCE_ROOT" "$ACTIVE_ROLE_ROOT"
printf '1\n' >"$ACTIVE_ROLE_ROOT/metadata-aconfig/expose-pixel-d4-018-role-c410-waiting-supplier-t28.txt"
ACTIVE_ROLE_OUT="$TMP_ROOT/active-role.out"
if "$REPO_ROOT/scripts/review-p-mustang-module-bind-audit-018.sh" --evidence-dir "$ACTIVE_ROLE_ROOT" >"$ACTIVE_ROLE_OUT"; then
    grep -q '^role_switch_waiting_supplier_active=yes$' "$ACTIVE_ROLE_OUT"
    grep -q '^waiting_supplier_active=yes$' "$ACTIVE_ROLE_OUT"
    grep -q '^waiting_supplier_active_detail=.*role-c410-waiting-supplier-t28:1' "$ACTIVE_ROLE_OUT"
    grep -q '^role_switch_waiting_supplier_detail=.*role-c410-waiting-supplier-t28:1' "$ACTIVE_ROLE_OUT"
    grep -q '^result=PASS_018_BIND_AUDIT_CLASSIFIED$' "$ACTIVE_ROLE_OUT"
    echo "PASS role_switch_waiting_supplier_active_surfaces"
else
    cat "$ACTIVE_ROLE_OUT" >&2
    exit 1
fi

SHARED_OUT="$TMP_ROOT/shared.out"
EXPECTED_SERIAL=58160DLCQ001ZL \
    "$REPO_ROOT/scripts/review-p-green-module-bind-audit-018.sh" --evidence-dir "$MISSING_ROOT" >"$SHARED_OUT"
grep -q '^result=PASS_018_BIND_AUDIT_CLASSIFIED$' "$SHARED_OUT"
echo "PASS shared_reviewer_supplier_refresh_opt_in"
