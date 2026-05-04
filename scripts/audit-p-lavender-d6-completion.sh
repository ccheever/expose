#!/bin/bash
# Expose OS - P-LAVENDER wrapper for the Pixel D6 completion audit
# @ref LLP 0134#p-lavender - Lavender is a hardware-diversity Pixel lane; D6 still requires every LLP 0120 gate on this serial.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

EXPECTED_LANE=P-LAVENDER \
EXPECTED_SERIAL=5B281JEA315841 \
EXPECTED_PRODUCT=stallion \
AUDIT_USAGE_NAME=audit-p-lavender-d6-completion.sh \
exec "$SCRIPT_DIR/audit-p-mustang-d6-completion.sh" "$@"
