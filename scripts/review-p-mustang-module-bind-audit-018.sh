#!/bin/bash
# Expose OS - P-MUSTANG wrapper for the shared mustang module/bind audit 018 reviewer.
# @ref LLP 0134#p-mustang - Porcelain evidence must be reviewed before it can reopen a D4/D6 path.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
EXPECTED_SERIAL="${EXPECTED_SERIAL:-58160DLCQ001ZL}"
EXPECTED_PROBE_INIT_BOOT_SHA256="${EXPECTED_PROBE_INIT_BOOT_SHA256:-fe44a4200c7800d11670dfdbd9ed7b65ecdc6a21559362e701a9d4053e15482b}"
EXPECTED_PROBE_BOOT_SHA256="${EXPECTED_PROBE_BOOT_SHA256:-38fda9fed29394c47bd24fd14ab809686c9f0f0c31c697f77d53d5a1c0b935d3}"
REQUIRE_018_SUPPLIER_REFRESH_FILES="${REQUIRE_018_SUPPLIER_REFRESH_FILES:-yes}"

usage() {
    cat >&2 <<'EOF'
Usage:
  scripts/review-p-mustang-module-bind-audit-018.sh [--wrapper-summary FILE | --run-summary FILE | --evidence-dir DIR]

Reviews a P-MUSTANG 018 module/bind audit by reusing the shared mustang
reviewer with Porcelain's serial and, when given a wrapper summary, reviewing
the inner run summary directly.

Environment:
  EXPOSE_BUILD_ROOT   Defaults to $HOME/expose-build.
  EXPECTED_SERIAL     Defaults to 58160DLCQ001ZL.
  EXPECTED_PROBE_INIT_BOOT_SHA256
                    Defaults to the P-MUSTANG 018 power-regulator +
                    google_cpm + role-switch supplier + DP-altmode t+28
                    refresh image SHA.
  EXPECTED_PROBE_BOOT_SHA256
                    Defaults to the neutral common/GKI boot probe image SHA.
  REQUIRE_018_SUPPLIER_REFRESH_FILES
                    Defaults to yes for P-MUSTANG supplier-refresh evidence.
EOF
}

summary_value() {
    local key="$1"
    local file="$2"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$file" 2>/dev/null | tr -d '\r'
}

review_run_summary_from_wrapper() {
    local wrapper_summary="$1"
    local run_summary

    run_summary="$(summary_value run_summary "$wrapper_summary")"
    if [ -z "$run_summary" ]; then
        echo "ERROR: P-MUSTANG wrapper summary does not contain run_summary: $wrapper_summary" >&2
        exit 2
    fi

    EXPECTED_SERIAL="$EXPECTED_SERIAL" \
    EXPECTED_PROBE_INIT_BOOT_SHA256="$EXPECTED_PROBE_INIT_BOOT_SHA256" \
    EXPECTED_PROBE_BOOT_SHA256="$EXPECTED_PROBE_BOOT_SHA256" \
    REQUIRE_018_SUPPLIER_REFRESH_FILES="$REQUIRE_018_SUPPLIER_REFRESH_FILES" \
        "$SCRIPT_DIR/review-p-green-module-bind-audit-018.sh" --run-summary "$run_summary"
}

if [ "$#" -eq 0 ]; then
    review_run_summary_from_wrapper \
        "$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/latest/summary.txt"
    exit 0
fi

case "$1" in
    --wrapper-summary)
        [ "$#" -ge 2 ] || { echo "ERROR: --wrapper-summary requires a value." >&2; exit 2; }
        review_run_summary_from_wrapper "$2"
        ;;
    -h|--help)
        usage
        ;;
    *)
        if [ "$#" -eq 1 ] && [ -f "$1" ] && [ -n "$(summary_value run_summary "$1")" ]; then
            review_run_summary_from_wrapper "$1"
        else
            EXPECTED_SERIAL="$EXPECTED_SERIAL" \
            EXPECTED_PROBE_INIT_BOOT_SHA256="$EXPECTED_PROBE_INIT_BOOT_SHA256" \
            EXPECTED_PROBE_BOOT_SHA256="$EXPECTED_PROBE_BOOT_SHA256" \
            REQUIRE_018_SUPPLIER_REFRESH_FILES="$REQUIRE_018_SUPPLIER_REFRESH_FILES" \
                "$SCRIPT_DIR/review-p-green-module-bind-audit-018.sh" "$@"
        fi
        ;;
esac
