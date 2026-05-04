#!/bin/bash
# Expose OS - P-MUSTANG wrapper for the shared mustang module/bind audit 018 reviewer.
# @ref LLP 0134#p-mustang - Porcelain evidence must be reviewed before it can reopen a D4/D6 path.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
exec "$SCRIPT_DIR/review-p-green-module-bind-audit-018.sh" "$@"
