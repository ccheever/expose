#!/bin/bash
# Expose OS - scan Pixel USB evidence roots for P-MUSTANG replication candidates
# @ref docs/d6-fleet/runs/20260504T002411Z-p-mustang-controlled-replication-gate.md#capsule - Porcelain stays parked until a non-role-ladder Pixel result passes review

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
DEFAULT_EVIDENCE_ROOT="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/probe-evidence"
DEFAULT_BASELINE_DIR="$DEFAULT_EVIDENCE_ROOT/20260504T000514Z"
DEFAULT_BASELINE_PREFIX="expose-pixel-d4-017"

usage() {
    cat >&2 <<EOF
Usage: ./scripts/scan-p-mustang-replication-candidates.sh [options]

Options:
  --evidence-root DIR       Root to scan for Pixel evidence bundles
                            default: $DEFAULT_EVIDENCE_ROOT
  --baseline-dir DIR        P-MUSTANG 017 baseline bundle root or aconfig dir
                            default: $DEFAULT_BASELINE_DIR
  --baseline-prefix PREFIX  P-MUSTANG 017 baseline filename stem
                            default: $DEFAULT_BASELINE_PREFIX
  --include-baseline        Also scan the exact baseline evidence/prefix
  -h, --help                Show this help

Exit status:
  0  At least one scanned candidate is ready for board review.
  3  Evidence was scanned, but no candidate reopens P-MUSTANG.
  1  Required roots/scripts are missing or candidate evidence is malformed.
  2  Bad command-line usage.

This script is read-only. It discovers marker-complete Pixel evidence bundles
and runs check-p-mustang-replication-gate.sh on each one. A READY result is not
approval to touch Porcelain; it only means the board can review the candidate.
EOF
}

evidence_root="$DEFAULT_EVIDENCE_ROOT"
baseline_dir="$DEFAULT_BASELINE_DIR"
baseline_prefix="$DEFAULT_BASELINE_PREFIX"
include_baseline=no

while [ "$#" -gt 0 ]; do
    case "$1" in
        --evidence-root)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --evidence-root needs a value" >&2
                exit 2
            }
            evidence_root="$2"
            shift 2
            ;;
        --baseline-dir)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --baseline-dir needs a value" >&2
                exit 2
            }
            baseline_dir="$2"
            shift 2
            ;;
        --baseline-prefix)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --baseline-prefix needs a value" >&2
                exit 2
            }
            baseline_prefix="$2"
            shift 2
            ;;
        --include-baseline)
            include_baseline=yes
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "ERROR: unknown argument: $1" >&2
            usage
            exit 2
            ;;
    esac
done

gate="$SCRIPT_DIR/check-p-mustang-replication-gate.sh"

if [ ! -x "$gate" ]; then
    echo "ERROR: gate script is missing or not executable: $gate" >&2
    exit 1
fi

if [ ! -d "$evidence_root" ]; then
    echo "ERROR: evidence root not found: $evidence_root" >&2
    exit 1
fi

if [ ! -d "$baseline_dir" ]; then
    echo "ERROR: baseline directory not found: $baseline_dir" >&2
    exit 1
fi

normalize_dir() {
    local input="$1"

    if [ -d "$input/aconfig" ]; then
        input="$input/aconfig"
    fi

    (cd "$input" && pwd -P)
}

parse_field() {
    local file="$1"
    local key="$2"

    awk -v key="$key" '
        index($0, key "=") == 1 {
            print substr($0, length(key) + 2)
            found=1
            exit
        }
        END {
            if (!found) {
                print "missing"
            }
        }
    ' "$file"
}

baseline_norm="$(normalize_dir "$baseline_dir")"
tmp_dir="$(mktemp -d "${TMPDIR:-/tmp}/p-mustang-scan.XXXXXX")"
markers="$tmp_dir/markers.txt"
trap 'rm -rf "$tmp_dir"' EXIT

find "$evidence_root" -type f -name '*-marker-done.txt' -print 2>/dev/null |
    sort >"$markers"

cat <<EOF
P-MUSTANG replication candidate scan
evidence_root=$evidence_root
baseline_dir=$baseline_dir
baseline_prefix=$baseline_prefix
include_baseline=$include_baseline

EOF

printf '%-8s | %-42s | %-54s | %-80s | %s\n' "status" "gate_result" "candidate_prefix" "gate_reason" "candidate_dir"
printf '%-8s-+-%-42s-+-%-54s-+-%-80s-+-%s\n' \
    "--------" \
    "------------------------------------------" \
    "------------------------------------------------------" \
    "--------------------------------------------------------------------------------" \
    "-------------"

scanned=0
ready=0
malformed=0

while IFS= read -r marker; do
    candidate_dir="$(dirname "$marker")"
    candidate_prefix="$(basename "${marker%-marker-done.txt}")"
    candidate_norm="$(normalize_dir "$candidate_dir")"

    if [ "$include_baseline" != yes ] &&
        [ "$candidate_norm" = "$baseline_norm" ] &&
        [ "$candidate_prefix" = "$baseline_prefix" ]; then
        continue
    fi

    scanned=$((scanned + 1))
    out="$tmp_dir/gate-$scanned.txt"

    set +e
    "$gate" \
        --baseline-dir "$baseline_dir" \
        --baseline-prefix "$baseline_prefix" \
        --candidate-prefix "$candidate_prefix" \
        "$candidate_dir" >"$out" 2>&1
    rc=$?
    set -e

    gate_result="$(parse_field "$out" gate_result)"
    gate_reason="$(parse_field "$out" gate_reason)"

    case "$rc:$gate_result" in
        0:READY_FOR_BOARD_REVIEW)
            status=ready
            ready=$((ready + 1))
            ;;
        3:*)
            status=blocked
            ;;
        *)
            status=error
            malformed=$((malformed + 1))
            ;;
    esac

    printf '%-8s | %-42s | %-54s | %-80s | %s\n' \
        "$status" \
        "$gate_result" \
        "$candidate_prefix" \
        "$gate_reason" \
        "$candidate_dir"
done <"$markers"

cat <<EOF

scan_summary:
scanned=$scanned
ready=$ready
malformed=$malformed
EOF

if [ "$malformed" -gt 0 ]; then
    echo "scan_result=ERROR_MALFORMED_EVIDENCE"
    exit 1
fi

if [ "$ready" -gt 0 ]; then
    echo "scan_result=READY_CANDIDATE_FOUND"
    exit 0
fi

echo "scan_result=NO_READY_CANDIDATES"
exit 3
