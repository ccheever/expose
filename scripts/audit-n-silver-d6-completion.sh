#!/bin/bash
# Expose OS - audit whether N-SILVER evidence satisfies the D6 contract.
# @ref LLP 0120#what-d6-does-and-does-not-mean - D6 requires display, keyboard shell input, persistence, recovery, and reproduction on one device.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

EXPECTED_LANE="${EXPECTED_LANE:-N-SILVER}" \
EXPECTED_SERIAL="${EXPECTED_SERIAL:-00339362A000940}" \
EXPECTED_PRODUCT="${EXPECTED_PRODUCT:-FroggerPro}" \
exec "$SCRIPT_DIR/audit-n-pink-d6-completion.sh" "$@"
