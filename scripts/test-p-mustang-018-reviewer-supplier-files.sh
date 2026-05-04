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
    devices-deferred-t8
    mode1-active-t8
    dp-enabled-t8
    c450-waiting-supplier-t8
    c400-nested-waiting-supplier-t8
    c400-root-waiting-supplier-t8
    xhci-waiting-supplier-t8
    waiting-supplier-paths-t8
    devlinks-supplier-t8
    devlinks-consumer-t8
    typec-mode-paths-t8
    devices-deferred-t28
    mode1-active-t28
    c450-waiting-supplier-t28
    c400-nested-waiting-supplier-t28
    c400-root-waiting-supplier-t28
    xhci-waiting-supplier-t28
    waiting-supplier-paths-t28
    devlinks-supplier-t28
    devlinks-consumer-t28
    typec-mode-paths-t28
    kmsg-defer
    kmsg-supplier
    kmsg-devlink
    kmsg-altmode
    kmsg-displayport
)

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
write_evidence usb-role-class-t8 'max77759tcpc-spmi@4-role-switch'
write_evidence usb-role-class-t28 'max77759tcpc-spmi@4-role-switch'
write_evidence usb-devices-t8 $'1-0:1.0\n2-0:1.0'
write_evidence usb-devices-t28 $'1-0:1.0\n2-0:1.0'
write_evidence tcpm-debug-log-spmi-t8 $'Requesting mux state 2, usb-role 1\nSetting usb_comm capable false'
write_evidence tcpm-debug-log-spmi-t28 $'Requesting mux state 2, usb-role 1\nSetting usb_comm capable false'
write_evidence regmap-tcpc-spmi-name-t8 'max77759tcpc'
write_evidence regmap-tcpc-spmi-range-t8 '0-95'
write_evidence regmap-tcpc-spmi-name-t28 'max77759tcpc'
write_evidence regmap-tcpc-spmi-range-t28 '0-95'
write_evidence kmsg-tcpm 'tcpm Requesting mux state 2, usb-role 1'
write_evidence kmsg-max777 'max77759 tcpc bound'
write_evidence kmsg-usb-comm 'usb_comm capable false'

FULL_OUT="$TMP_ROOT/full.out"
if "$REPO_ROOT/scripts/review-p-mustang-module-bind-audit-018.sh" --evidence-dir "$EVIDENCE_ROOT" >"$FULL_OUT"; then
    grep -q '^result=PASS_018_BIND_AUDIT_CLASSIFIED$' "$FULL_OUT"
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

SHARED_OUT="$TMP_ROOT/shared.out"
EXPECTED_SERIAL=58160DLCQ001ZL \
    "$REPO_ROOT/scripts/review-p-green-module-bind-audit-018.sh" --evidence-dir "$MISSING_ROOT" >"$SHARED_OUT"
grep -q '^result=PASS_018_BIND_AUDIT_CLASSIFIED$' "$SHARED_OUT"
echo "PASS shared_reviewer_supplier_refresh_opt_in"
