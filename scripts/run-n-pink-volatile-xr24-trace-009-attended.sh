#!/bin/bash
# Expose OS - guarded attended runner wrapper for N-PINK volatile XR24 trace 009.
# @ref LLP 0134#n-pink - Pink phone work is serial-pinned, attended, and claim-gated.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

if [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ]; then
    "$SCRIPT_DIR/run-n-pink-volatile-006-attended.sh" --help 2>&1 |
        sed 's/run-n-pink-volatile-006-attended.sh/run-n-pink-volatile-xr24-trace-009-attended.sh/g'
    exit 0
fi

export N_PINK_ATTENDED_LABEL="${N_PINK_ATTENDED_LABEL:-n-pink-current-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-009}"
export N_PINK_ATTENDED_SHA256="${N_PINK_ATTENDED_SHA256:-a9851a748bae472ad160c5ef4c0598bd8bb4647efca919aa12cab46f3c33df6d}"
export N_PINK_ATTENDED_WINDOWS_IMAGE="${N_PINK_ATTENDED_WINDOWS_IMAGE:-C:\\Users\\cchee\\projects\\expose\\roms-etc\\nothing-probe-inbox\\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-009\\boot.img}"
export N_PINK_ATTENDED_CAPSULE="${N_PINK_ATTENDED_CAPSULE:-docs/d6-fleet/runs/20260504T105542Z-n-pink-volatile-sgm-usbclosure-displayfallback-xr24-trace-009-run-capsule.md}"
export N_PINK_ATTENDED_RUN_ROOT_SLUG="${N_PINK_ATTENDED_RUN_ROOT_SLUG:-n-pink-volatile-xr24-trace-009-attended}"

exec "$SCRIPT_DIR/run-n-pink-volatile-006-attended.sh" "$@"
