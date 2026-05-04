#!/bin/bash
# Expose OS - Pixel 017 durable evidence analyzer
# @ref docs/pixel-usb-host-static-findings.md#post-017-candidate-max77759-usb-data-switch-enable-2026-05-03 - classify the 017 split before choosing a risky successor

set -euo pipefail

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
DEFAULT_PROBE_ROOT="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/probe-evidence"

usage() {
    cat >&2 <<'EOF'
Usage: ./scripts/analyze-pixel-017-durable-evidence.sh [bundle-or-aconfig-dir]

If no directory is supplied, the script searches:
  ~/expose-build/firmware/pixel-10-pro-xl/probe-evidence

The analyzer is read-only. It expects files named:
  expose-pixel-d4-017-*.txt

Pass either the durable bundle directory or its aconfig/ child.
EOF
}

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
    usage
    exit 0
fi

latest_default_bundle() {
    if [ ! -d "$DEFAULT_PROBE_ROOT" ]; then
        return 1
    fi

    find "$DEFAULT_PROBE_ROOT" -type f \
        -name 'expose-pixel-d4-017-marker-done.txt' 2>/dev/null |
        sort |
        tail -n 1 |
        sed 's#/expose-pixel-d4-017-marker-done\.txt$##'
}

INPUT_DIR="${1:-}"
if [ -z "$INPUT_DIR" ]; then
    INPUT_DIR="$(latest_default_bundle || true)"
fi

if [ -z "$INPUT_DIR" ] || [ ! -d "$INPUT_DIR" ]; then
    echo "ERROR: Pixel 017 evidence directory not found" >&2
    usage
    exit 1
fi

if [ -d "$INPUT_DIR/aconfig" ]; then
    EVIDENCE_DIR="$INPUT_DIR/aconfig"
    BUNDLE_DIR="$INPUT_DIR"
else
    EVIDENCE_DIR="$INPUT_DIR"
    BUNDLE_DIR="$(dirname "$INPUT_DIR")"
fi

prefix="$EVIDENCE_DIR/expose-pixel-d4-017"

path_for() {
    local name="$1"
    printf '%s-%s.txt\n' "$prefix" "$name"
}

file_has() {
    local name="$1"
    local pattern="$2"
    local path

    path="$(path_for "$name")"
    [ -f "$path" ] && grep -E -i -q "$pattern" "$path"
}

file_nonempty() {
    local name="$1"
    local path

    path="$(path_for "$name")"
    [ -s "$path" ] && ! grep -E -i -q 'open_errno=|missing|not found' "$path"
}

first_value() {
    local name="$1"
    local path

    path="$(path_for "$name")"
    if [ ! -f "$path" ]; then
        echo "missing"
        return
    fi

    tr -d '\000\r' <"$path" |
        sed -n '1{s/[[:space:]]*$//;p;q;}'
}

value_has() {
    local name="$1"
    local pattern="$2"

    first_value "$name" | grep -E -i -q "$pattern"
}

value_current_is() {
    local name="$1"
    local role="$2"

    first_value "$name" |
        grep -E -i -q "(^|[[:space:]])\\[$role\\]([[:space:]]|\$)|^$role\$"
}

count_matching_files() {
    local pattern="$1"

    find "$EVIDENCE_DIR" -maxdepth 1 -type f -name 'expose-pixel-d4-017-*.txt' -print |
        while IFS= read -r file; do
            if grep -E -i -q "$pattern" "$file"; then
                printf '%s\n' "$file"
            fi
        done |
        wc -l |
        tr -d ' '
}

status_line() {
    local status="$1"
    local gate="$2"
    local detail="$3"

    printf '%-7s %s - %s\n' "$status" "$gate" "$detail"
}

has_marker_done=no
has_root_hubs=no
has_xhci_child=no
has_downstream=no
has_hid=no
has_keyboard_input=no
has_typec_host_source=no
has_non_none_orientation=no
has_role_host=no
has_usb_comm_true=no

if [ -f "$(path_for marker-done)" ]; then
    has_marker_done=yes
fi

if file_has usb-devices-t3 '^(usb1|usb2|1-0:1\.0|2-0:1\.0)$' ||
    file_has usb-devices-t60 '^(usb1|usb2|1-0:1\.0|2-0:1\.0)$'; then
    has_root_hubs=yes
fi

if file_has c400-children-t3 'xhci-hcd' ||
    file_has c400-children-t60 'xhci-hcd'; then
    has_xhci_child=yes
fi

if file_has usb-devices-t15 '^(1-1|2-1)([^0-9]|$)' ||
    file_has usb-devices-t60 '^(1-1|2-1)([^0-9]|$)' ||
    file_has dev11-idVendor-t15 '^[0-9a-f]{4}$' ||
    file_has dev11-idVendor-t60 '^[0-9a-f]{4}$' ||
    file_has dev21-idVendor-t15 '^[0-9a-f]{4}$' ||
    file_has dev21-idVendor-t60 '^[0-9a-f]{4}$'; then
    has_downstream=yes
fi

if file_nonempty class-hidraw-t15 ||
    file_nonempty class-hidraw-t60 ||
    file_nonempty bus-hid-t15 ||
    file_nonempty bus-hid-t60; then
    has_hid=yes
fi

if file_has class-input-t15 'event[1-9]|input[1-9]' ||
    file_has class-input-t60 'event[1-9]|input[1-9]'; then
    has_keyboard_input=yes
fi

if value_current_is typec-data-t60 'host' && value_current_is typec-power-t60 'source'; then
    has_typec_host_source=yes
fi

if value_has typec-orientation-t60 'normal|reverse' ||
    value_has typec-orientation-t3 'normal|reverse'; then
    has_non_none_orientation=yes
fi

if value_has c450-role-t60 'host' || value_has desired-role-t60 'host'; then
    has_role_host=yes
fi

if file_has kmsg-usb-t60 'usb_comm.*true|Setting usb_comm capable true'; then
    has_usb_comm_true=yes
fi

verdict="INCOMPLETE"
next_step="Run 017 to completion and collect the durable metadata bundle."

if [ "$has_marker_done" = yes ]; then
    if [ "$has_downstream" = yes ] && { [ "$has_hid" = yes ] || [ "$has_keyboard_input" = yes ]; }; then
        verdict="PROOF_D4_KEYBOARD_CANDIDATE"
        next_step="Review display/operator evidence and decide the Pixel rootfs target before any persistence work."
    elif [ "$has_downstream" = yes ]; then
        verdict="PARTIAL_DOWNSTREAM_NO_HID"
        next_step="Inspect descriptors and HID/input module coverage before changing TCPC or DWC3 behavior."
    elif [ "$has_xhci_child" = yes ] || [ "$has_root_hubs" = yes ]; then
        if [ "$has_non_none_orientation" = yes ]; then
            if [ "$has_usb_comm_true" = yes ]; then
                verdict="SPLIT_ROOT_HUBS_USB_COMM_TRUE_NO_DOWNSTREAM"
                next_step="Treat the missing step as root-port/downstream connect or hub timing, not TCPC USB-switch enablement."
            else
                verdict="SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW"
                next_step="Move the next risky variable to P-GREEN after admission: source-backed MAX77759 USB data-switch enablement."
            fi
        else
            verdict="SPLIT_ROOT_HUBS_ORIENTATION_VBUSVALID"
            next_step="Stay on Type-C orientation / google-usb-phy VBUS-valid diagnostics before forcing TCPC data switch state."
        fi
    elif [ "$has_role_host" = yes ]; then
        verdict="SPLIT_ROLE_HOST_NO_XHCI"
        next_step="Stay on DWC3/role-switch host initialization; MAX77759 USB-switch work is premature."
    else
        verdict="NEGATIVE_NO_ROLE_HOST"
        next_step="First debug why the 014 role writes did not land."
    fi
fi

cat <<EOF
Pixel 017 Durable Evidence Analysis
bundle_dir=$BUNDLE_DIR
evidence_dir=$EVIDENCE_DIR

Signals:
EOF

status_line "$has_marker_done" marker_done "$(first_value marker-done)"
status_line "$has_role_host" c450_or_desired_host "c450=$(first_value c450-role-t60), desired=$(first_value desired-role-t60)"
status_line "$has_typec_host_source" typec_host_source "data=$(first_value typec-data-t60), power=$(first_value typec-power-t60)"
status_line "$has_non_none_orientation" typec_orientation "t3=$(first_value typec-orientation-t3), t60=$(first_value typec-orientation-t60)"
status_line "$has_xhci_child" xhci_child "$(first_value c400-children-t60)"
status_line "$has_root_hubs" root_hubs "usb-device files with root-hub entries=$(count_matching_files '^(usb1|usb2|1-0:1\.0|2-0:1\.0)$')"
status_line "$has_downstream" downstream "usb-device or descriptor evidence for 1-1/2-1"
status_line "$has_hid" hid "hidraw/bus-hid nonempty"
status_line "$has_keyboard_input" input "class-input contains non-baseline event/input nodes"
status_line "$has_usb_comm_true" usb_comm_true "kmsg usb_comm capable true"

cat <<EOF

Verdict:
$verdict

Next:
$next_step
EOF
