#!/bin/bash
# Expose OS - check whether Pixel USB evidence is enough to reopen P-MUSTANG review
# @ref docs/d6-fleet/runs/20260504T002411Z-p-mustang-controlled-replication-gate.md#capsule - the Porcelain replication path is board-gated after a real Green non-role-ladder result

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
DEFAULT_BASELINE_DIR="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z"
DEFAULT_BASELINE_PREFIX="expose-pixel-d4-017"

usage() {
    cat >&2 <<EOF
Usage: ./scripts/check-p-mustang-replication-gate.sh [options] CANDIDATE_DIR

Options:
  --baseline-dir DIR         Baseline bundle root or aconfig dir
                             default: $DEFAULT_BASELINE_DIR
  --baseline-prefix PREFIX   Baseline filename stem
                             default: $DEFAULT_BASELINE_PREFIX
  --candidate-prefix PREFIX  Candidate filename stem if auto-detect is ambiguous
  -h, --help                 Show this help

Exit status:
  0  Candidate evidence is ready for board review.
  3  Candidate evidence is valid but does not reopen P-MUSTANG.
  1  Missing files or malformed evidence.
  2  Bad command-line usage.

This script never authorizes a phone run by itself. A ready result still needs
the P-MUSTANG controlled-replication capsule to be filled, reviewed, and
assigned by the board.
EOF
}

baseline_dir="$DEFAULT_BASELINE_DIR"
baseline_prefix="$DEFAULT_BASELINE_PREFIX"
candidate_prefix=""
positional=()

while [ "$#" -gt 0 ]; do
    case "$1" in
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
        --candidate-prefix)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --candidate-prefix needs a value" >&2
                exit 2
            }
            candidate_prefix="$2"
            shift 2
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        --)
            shift
            while [ "$#" -gt 0 ]; do
                positional+=("$1")
                shift
            done
            ;;
        -*)
            echo "ERROR: unknown option: $1" >&2
            usage
            exit 2
            ;;
        *)
            positional+=("$1")
            shift
            ;;
    esac
done

if [ "${#positional[@]}" -ne 1 ]; then
    usage
    exit 2
fi

candidate_dir="${positional[0]}"
comparator="$SCRIPT_DIR/compare-pixel-usb-evidence-signals.sh"

if [ ! -x "$comparator" ]; then
    echo "ERROR: comparator is missing or not executable: $comparator" >&2
    exit 1
fi

tmp_output="$(mktemp "${TMPDIR:-/tmp}/p-mustang-replication-gate.XXXXXX")"
trap 'rm -f "$tmp_output"' EXIT

cmd=(
    "$comparator"
    --baseline-prefix "$baseline_prefix"
)

if [ -n "$candidate_prefix" ]; then
    cmd+=(--candidate-prefix "$candidate_prefix")
fi

cmd+=("$baseline_dir" "$candidate_dir")

"${cmd[@]}" >"$tmp_output"
cat "$tmp_output"

trim() {
    sed 's/^[[:space:]]*//; s/[[:space:]]*$//'
}

candidate_value() {
    local key="$1"

    awk -F '|' -v key="$key" '
        {
            left=$1
            gsub(/^[[:space:]]+|[[:space:]]+$/, "", left)
            if (left == key) {
                value=$3
                gsub(/^[[:space:]]+|[[:space:]]+$/, "", value)
                print value
                found=1
                exit
            }
        }
        END {
            if (!found) {
                print "missing"
            }
        }
    ' "$tmp_output"
}

baseline_value() {
    local key="$1"

    awk -F '|' -v key="$key" '
        {
            left=$1
            gsub(/^[[:space:]]+|[[:space:]]+$/, "", left)
            if (left == key) {
                value=$2
                gsub(/^[[:space:]]+|[[:space:]]+$/, "", value)
                print value
                found=1
                exit
            }
        }
        END {
            if (!found) {
                print "missing"
            }
        }
    ' "$tmp_output"
}

candidate_verdict="$(candidate_value verdict)"
baseline_verdict="$(baseline_value verdict)"
candidate_marker_done="$(candidate_value marker_done)"
candidate_downstream="$(candidate_value downstream)"
candidate_hid="$(candidate_value hid)"
candidate_input="$(candidate_value input)"
candidate_usb_comm_true="$(candidate_value usb_comm_true)"

echo
echo "P-MUSTANG replication gate:"
echo "baseline_verdict=$baseline_verdict"
echo "candidate_verdict=$candidate_verdict"
echo "candidate_marker_done=$candidate_marker_done"
echo "candidate_downstream=$candidate_downstream"
echo "candidate_hid=$candidate_hid"
echo "candidate_input=$candidate_input"
echo "candidate_usb_comm_true=$candidate_usb_comm_true"

if [ "$candidate_marker_done" != yes ]; then
    echo "gate_result=BLOCKED_INCOMPLETE_EVIDENCE"
    echo "gate_reason=candidate evidence lacks a completed marker"
    exit 3
fi

if [ "$candidate_verdict" = "$baseline_verdict" ]; then
    echo "gate_result=BLOCKED_MATCHES_P_MUSTANG_017"
    echo "gate_reason=candidate does not improve or sharpen the 017 split"
    exit 3
fi

if [ "$candidate_verdict" = "PROOF_D4_KEYBOARD_CANDIDATE" ]; then
    echo "gate_result=READY_FOR_BOARD_REVIEW"
    echo "gate_reason=candidate has downstream USB plus HID/input; display, shell, persistence, recovery, and reproduction still require separate proof"
    exit 0
fi

if [ "$candidate_downstream" = yes ]; then
    echo "gate_result=READY_FOR_BOARD_REVIEW"
    echo "gate_reason=candidate adds downstream USB relative to the 017 split; HID/input and D6 gates still need review"
    exit 0
fi

if [ "$candidate_usb_comm_true" = yes ]; then
    echo "gate_result=READY_FOR_BOARD_REVIEW"
    echo "gate_reason=candidate reaches usb_comm=true and sharpens the split; downstream/HID still need review"
    exit 0
fi

if [ "$candidate_hid" = yes ] || [ "$candidate_input" = yes ]; then
    echo "gate_result=READY_FOR_BOARD_REVIEW"
    echo "gate_reason=candidate reports HID/input changes; inspect raw evidence before any Porcelain replication"
    exit 0
fi

echo "gate_result=BLOCKED_NO_ACTIONABLE_USB_DELTA"
echo "gate_reason=candidate differs from baseline but does not show downstream, HID/input, or usb_comm=true"
exit 3
