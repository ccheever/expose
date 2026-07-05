#!/bin/bash
# Expose OS - P-GREEN wrapper for the Pixel D6 completion audit
# @ref LLP 0134#p-green-green-pixel-10-pro-xl-sacrificial-after-admission - Green is the sacrificial Pixel lane for risky USB/storage proof, but D6 still requires all LLP 0120 gates on this serial.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

EXPECTED_LANE=P-GREEN \
EXPECTED_SERIAL=63180DLCQ000AN \
EXPECTED_PRODUCT=mustang \
D6_OBJECTIVE=p_green_single_device_d6 \
AUDIT_USAGE_NAME=audit-p-green-d6-completion.sh \
exec "$SCRIPT_DIR/audit-p-mustang-d6-completion.sh" "$@"
