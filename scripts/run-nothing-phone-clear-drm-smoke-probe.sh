#!/bin/bash
# Expose OS - Clear Nothing temporary D3 DRM/KMS smoke probe
# @ref LLP 0120#d3-display-up-per-lane - stock-KMI DRM needs a raw renderer smoke before D4 keyboard work

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage:
  scripts/run-nothing-phone-clear-drm-smoke-probe.sh

Builds, then temporarily boots, a Clear/macOS no-handoff stage0 image that:
  - loads the proven USB HID control modules plus msm_drm.ko and dependencies;
  - runs /expose-tool with the D3 DRM smoke rc;
  - tries an active-CRTC plane-only SETPLANE/atomic commit on /dev/dri/card0;
  - keeps HID status/reboot control available for evidence and recovery.

Important optional environment:
  LABEL                   Artifact label.
  PROBE_TAG               Runtime probe tag.
  BOOT_IMAGE              Existing boot.img to run. If unset, this script builds one.
  BUILD_ONLY              Set to 1 to build but not boot.
  FASTBOOT_SERIAL         Clear serial. Defaults through the underlying runner.
EOF
}

if [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ]; then
    usage
    exit 0
fi

if [ "$#" -ne 0 ]; then
    usage
    exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"

DEFAULT_DRM_MODULES=$'qti_pmic_glink.ko\nucsi_qti_glink.ko\neud.ko\ndwc3-msm.ko\nphy-msm-m31-eusb2.ko\nphy-msm-snps-eusb2.ko\nphy-msm-ssusb-qmp.ko\nrepeater-qti-pmic-eusb2.ko\nfsa4480-i2c.ko\naltmode-glink.ko\nusb_f_gsi.ko\nusb_f_cdev.ko\nusb_f_qdss.ko\nmsm_drm.ko'

export CHANNEL="${CHANNEL:-hid}"
export LABEL="${LABEL:-bootimg-d6-clear-drm-smoke-hid-006}"
export PROBE_TAG="${PROBE_TAG:-d6-clear-drm-smoke-hid-006}"
export PROBE_LABEL="${PROBE_LABEL:-$PROBE_TAG}"
export STAGE0_PAYLOAD_RC="${STAGE0_PAYLOAD_RC:-$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-drm-smoke.rc}"
export VENDOR_MODULE_EXTRA_LOAD_ENTRIES="${VENDOR_MODULE_EXTRA_LOAD_ENTRIES:-$DEFAULT_DRM_MODULES}"
export STAGE0_CONTROL_SECONDS="${STAGE0_CONTROL_SECONDS:-80}"
export STAGE0_DWELL_SECONDS="${STAGE0_DWELL_SECONDS:-100}"
export HOST_CAPTURE_SECONDS="${HOST_CAPTURE_SECONDS:-130}"
export HOST_MONITOR_SECONDS="${HOST_MONITOR_SECONDS:-260}"
export FINAL_DELAY_SECONDS="${FINAL_DELAY_SECONDS:-85}"
export WAIT_FOR_RETURN_SECONDS="${WAIT_FOR_RETURN_SECONDS:-360}"
export TOLERATE_FASTBOOT_BOOT_STATUS_READ_FAILURE="${TOLERATE_FASTBOOT_BOOT_STATUS_READ_FAILURE:-1}"
export KBUILD_BUILD_HOST="${KBUILD_BUILD_HOST:-expose-d3-drm-plane}"

exec "$SCRIPT_DIR/run-nothing-phone-clear-pre-keyboard-status-probe.sh"
