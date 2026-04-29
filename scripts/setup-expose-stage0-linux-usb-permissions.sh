#!/bin/bash
# Expose OS - Linux host udev setup/audit for stage0 USB control endpoints
# @ref LLP 0126#linux-build-machine - build-machine owns Pixel/Silver USB but lacks live stage0 endpoint permissions by default

set -euo pipefail

RULES_PATH="${RULES_PATH:-/etc/udev/rules.d/60-expose-stage0-usb.rules}"
GROUP_NAME="${GROUP_NAME:-plugdev}"
MODE="${MODE:-0660}"
ACTION="${1:---audit}"

usage() {
    cat >&2 <<EOF
Usage:
  $0 --audit
  sudo $0 --install

Installs or audits Linux udev rules for Expose stage0 USB control endpoints:
  - CDC ACM console: 1d6b:0104, serial expose-stage0-clear
  - vendor HID:      1d6b:0104 or 1d6b:0106, serial expose-stage0-clear

Environment:
  RULES_PATH   Defaults to $RULES_PATH
  GROUP_NAME   Defaults to $GROUP_NAME
  MODE         Defaults to $MODE
EOF
}

if [ "$#" -gt 1 ]; then
    usage
    exit 1
fi

case "$ACTION" in
    --audit|--install|--help|-h) ;;
    *)
        echo "ERROR: Unknown action: $ACTION" >&2
        usage
        exit 1
        ;;
esac

if [ "$ACTION" = "--help" ] || [ "$ACTION" = "-h" ]; then
    usage
    exit 0
fi

write_rules() {
    cat <<EOF
# Expose stage0 USB control endpoints.
# CDC ACM: idVendor=1d6b idProduct=0104 product="Expose Stage0 Console"
SUBSYSTEM=="tty", KERNEL=="ttyACM[0-9]*", ATTRS{idVendor}=="1d6b", ATTRS{idProduct}=="0104", ATTRS{serial}=="expose-stage0-clear", GROUP="$GROUP_NAME", MODE="$MODE", TAG+="uaccess", ENV{ID_MM_DEVICE_IGNORE}="1", ENV{ID_MM_PORT_IGNORE}="1"
SUBSYSTEM=="tty", KERNEL=="ttyACM[0-9]*", ENV{ID_VENDOR_ID}=="1d6b", ENV{ID_MODEL_ID}=="0104", ENV{ID_SERIAL_SHORT}=="expose-stage0-clear", GROUP="$GROUP_NAME", MODE="$MODE", TAG+="uaccess", ENV{ID_MM_DEVICE_IGNORE}="1", ENV{ID_MM_PORT_IGNORE}="1"

# Vendor HID: idVendor=1d6b idProduct=0106 product="Expose Stage0 HID"
SUBSYSTEM=="hidraw", KERNEL=="hidraw*", ATTRS{idVendor}=="1d6b", ATTRS{idProduct}=="0104", ATTRS{serial}=="expose-stage0-clear", GROUP="$GROUP_NAME", MODE="$MODE", TAG+="uaccess"
SUBSYSTEM=="hidraw", KERNEL=="hidraw*", ENV{ID_VENDOR_ID}=="1d6b", ENV{ID_MODEL_ID}=="0104", ENV{ID_SERIAL_SHORT}=="expose-stage0-clear", GROUP="$GROUP_NAME", MODE="$MODE", TAG+="uaccess"
SUBSYSTEM=="hidraw", KERNEL=="hidraw*", ATTRS{idVendor}=="1d6b", ATTRS{idProduct}=="0106", ATTRS{serial}=="expose-stage0-clear", GROUP="$GROUP_NAME", MODE="$MODE", TAG+="uaccess"
SUBSYSTEM=="hidraw", KERNEL=="hidraw*", ENV{ID_VENDOR_ID}=="1d6b", ENV{ID_MODEL_ID}=="0106", ENV{ID_SERIAL_SHORT}=="expose-stage0-clear", GROUP="$GROUP_NAME", MODE="$MODE", TAG+="uaccess"
EOF
}

audit_nodes() {
    local node

    echo "user=$(id -un 2>/dev/null || true)"
    echo "groups=$(id -nG 2>/dev/null | tr ' ' ',' || true)"
    echo "rules_path=$RULES_PATH"
    if [ -f "$RULES_PATH" ]; then
        echo "rules_present=1"
        sed -n '1,120p' "$RULES_PATH"
    else
        echo "rules_present=0"
    fi

    for node in /dev/ttyACM* /dev/hidraw*; do
        [ -e "$node" ] || continue
        echo "== $node =="
        ls -l "$node" || true
        if [ -r "$node" ] && [ -w "$node" ]; then
            echo "current_user_rw=1"
        else
            echo "current_user_rw=0"
        fi
        if command -v udevadm >/dev/null 2>&1; then
            udevadm info -q property -n "$node" 2>/dev/null | sed -n '1,80p' || true
        fi
    done
}

if [ "$ACTION" = "--audit" ]; then
    audit_nodes
    exit 0
fi

if [ "$(id -u)" -ne 0 ]; then
    echo "ERROR: --install must run as root. Use: sudo $0 --install" >&2
    exit 1
fi

install -d -m 0755 "$(dirname "$RULES_PATH")"
write_rules >"$RULES_PATH"
chmod 0644 "$RULES_PATH"

if command -v udevadm >/dev/null 2>&1; then
    udevadm control --reload-rules
    udevadm trigger --subsystem-match=tty || true
    udevadm trigger --subsystem-match=hidraw || true
fi

echo "Installed Expose stage0 USB udev rules at: $RULES_PATH"
audit_nodes
