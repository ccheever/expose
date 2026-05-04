#!/bin/bash
# Expose OS - compare Pixel USB evidence signal bundles
# @ref docs/d6-fleet/runs/20260504T002411Z-p-mustang-controlled-replication-gate.md#capsule - P-MUSTANG can only reopen after a reviewed non-role-ladder Pixel USB result is compared against the 017 split

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: ./scripts/compare-pixel-usb-evidence-signals.sh [options] BASELINE_DIR CANDIDATE_DIR

Options:
  --baseline-prefix PREFIX   Filename stem in BASELINE_DIR, e.g. expose-pixel-d4-017
  --candidate-prefix PREFIX  Filename stem in CANDIDATE_DIR
  -h, --help                 Show this help

Each directory may be either a durable bundle root or its aconfig/
metadata-aconfig child. The script is read-only. It extracts the same USB
role/root-hub/downstream/HID signals used by the Pixel 017 analyzer, then
compares the baseline and candidate side by side.
EOF
}

baseline_prefix_name=""
candidate_prefix_name=""
positional=()

while [ "$#" -gt 0 ]; do
    case "$1" in
        --baseline-prefix)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --baseline-prefix needs a value" >&2
                exit 2
            }
            baseline_prefix_name="$2"
            shift 2
            ;;
        --candidate-prefix)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --candidate-prefix needs a value" >&2
                exit 2
            }
            candidate_prefix_name="$2"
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

if [ "${#positional[@]}" -ne 2 ]; then
    usage
    exit 2
fi

normalize_dir() {
    local input="$1"

    if [ -d "$input/aconfig" ]; then
        printf '%s\n' "$input/aconfig"
    elif [ -d "$input/metadata-aconfig" ]; then
        printf '%s\n' "$input/metadata-aconfig"
    else
        printf '%s\n' "$input"
    fi
}

detect_prefix() {
    local dir="$1"
    local explicit_name="$2"
    local marker

    if [ -n "$explicit_name" ]; then
        explicit_name="${explicit_name%.txt}"
        explicit_name="${explicit_name%-marker-done}"
        printf '%s/%s\n' "$dir" "$explicit_name"
        return
    fi

    marker="$(
        find "$dir" -maxdepth 1 -type f -name '*-marker-done.txt' -print 2>/dev/null |
            sort |
            head -n 1
    )"

    if [ -z "$marker" ]; then
        echo "ERROR: no *-marker-done.txt file found in $dir; pass an explicit prefix" >&2
        exit 1
    fi

    printf '%s\n' "${marker%-marker-done.txt}"
}

path_for() {
    local prefix="$1"
    local name="$2"

    printf '%s-%s.txt\n' "$prefix" "$name"
}

file_has() {
    local prefix="$1"
    local name="$2"
    local pattern="$3"
    local path

    path="$(path_for "$prefix" "$name")"
    [ -f "$path" ] && grep -E -i -q "$pattern" "$path"
}

file_nonempty() {
    local prefix="$1"
    local name="$2"
    local path

    path="$(path_for "$prefix" "$name")"
    [ -s "$path" ] && ! grep -E -i -q 'open_errno=|missing|not found' "$path"
}

first_value() {
    local prefix="$1"
    local name="$2"
    local path

    path="$(path_for "$prefix" "$name")"
    if [ ! -f "$path" ]; then
        echo "missing"
        return
    fi

    tr -d '\000\r' <"$path" |
        sed -n '1{s/[[:space:]]*$//;p;q;}'
}

value_has() {
    local prefix="$1"
    local name="$2"
    local pattern="$3"

    first_value "$prefix" "$name" | grep -E -i -q "$pattern"
}

value_current_is() {
    local prefix="$1"
    local name="$2"
    local role="$3"

    first_value "$prefix" "$name" |
        grep -E -i -q "(^|[[:space:]])\\[$role\\]([[:space:]]|\$)|^$role\$"
}

yes_no() {
    if "$@"; then
        echo yes
    else
        echo no
    fi
}

count_matching_files() {
    local dir="$1"
    local stem="$2"
    local pattern="$3"

    find "$dir" -maxdepth 1 -type f -name "$stem-*.txt" -print |
        while IFS= read -r file; do
            if grep -E -i -q "$pattern" "$file"; then
                printf '%s\n' "$file"
            fi
        done |
        wc -l |
        tr -d ' '
}

write_signal() {
    local key="$1"
    local value="$2"

    printf '%s\t%s\n' "$key" "$value"
}

classify() {
    local marker_done="$1"
    local role_host="$2"
    local non_none_orientation="$3"
    local xhci_child="$4"
    local root_hubs="$5"
    local downstream="$6"
    local hid="$7"
    local input="$8"
    local usb_comm_true="$9"

    if [ "$marker_done" != yes ]; then
        echo "INCOMPLETE"
    elif [ "$downstream" = yes ] && { [ "$hid" = yes ] || [ "$input" = yes ]; }; then
        echo "PROOF_D4_KEYBOARD_CANDIDATE"
    elif [ "$downstream" = yes ]; then
        echo "PARTIAL_DOWNSTREAM_NO_HID"
    elif [ "$xhci_child" = yes ] || [ "$root_hubs" = yes ]; then
        if [ "$non_none_orientation" = yes ]; then
            if [ "$usb_comm_true" = yes ]; then
                echo "SPLIT_ROOT_HUBS_USB_COMM_TRUE_NO_DOWNSTREAM"
            else
                echo "SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW"
            fi
        else
            echo "SPLIT_ROOT_HUBS_ORIENTATION_VBUSVALID"
        fi
    elif [ "$role_host" = yes ]; then
        echo "SPLIT_ROLE_HOST_NO_XHCI"
    else
        echo "NEGATIVE_NO_ROLE_HOST"
    fi
}

extract_signals() {
    local dir="$1"
    local prefix="$2"
    local out="$3"
    local stem
    local marker_done
    local root_hubs
    local xhci_child
    local downstream
    local hid
    local input
    local typec_host_source
    local non_none_orientation
    local role_host
    local usb_comm_true

    stem="$(basename "$prefix")"

    marker_done="$(yes_no test -f "$(path_for "$prefix" marker-done)")"

    if file_has "$prefix" usb-devices-t3 '^(usb1|usb2|1-0:1\.0|2-0:1\.0)$' ||
        file_has "$prefix" usb-devices-t60 '^(usb1|usb2|1-0:1\.0|2-0:1\.0)$'; then
        root_hubs=yes
    else
        root_hubs=no
    fi

    if file_has "$prefix" c400-children-t3 'xhci-hcd' ||
        file_has "$prefix" c400-children-t60 'xhci-hcd'; then
        xhci_child=yes
    else
        xhci_child=no
    fi

    if file_has "$prefix" usb-devices-t15 '^(1-1|2-1)([^0-9]|$)' ||
        file_has "$prefix" usb-devices-t60 '^(1-1|2-1)([^0-9]|$)' ||
        file_has "$prefix" dev11-idVendor-t15 '^[0-9a-f]{4}$' ||
        file_has "$prefix" dev11-idVendor-t60 '^[0-9a-f]{4}$' ||
        file_has "$prefix" dev21-idVendor-t15 '^[0-9a-f]{4}$' ||
        file_has "$prefix" dev21-idVendor-t60 '^[0-9a-f]{4}$'; then
        downstream=yes
    else
        downstream=no
    fi

    if file_nonempty "$prefix" class-hidraw-t15 ||
        file_nonempty "$prefix" class-hidraw-t60 ||
        file_nonempty "$prefix" bus-hid-t15 ||
        file_nonempty "$prefix" bus-hid-t60; then
        hid=yes
    else
        hid=no
    fi

    if file_has "$prefix" class-input-t15 'event[1-9]|input[1-9]' ||
        file_has "$prefix" class-input-t60 'event[1-9]|input[1-9]'; then
        input=yes
    else
        input=no
    fi

    if value_current_is "$prefix" typec-data-t60 host && value_current_is "$prefix" typec-power-t60 source; then
        typec_host_source=yes
    else
        typec_host_source=no
    fi

    if value_has "$prefix" typec-orientation-t60 'normal|reverse' ||
        value_has "$prefix" typec-orientation-t3 'normal|reverse'; then
        non_none_orientation=yes
    else
        non_none_orientation=no
    fi

    if value_has "$prefix" c450-role-t60 host || value_has "$prefix" desired-role-t60 host; then
        role_host=yes
    else
        role_host=no
    fi

    if file_has "$prefix" kmsg-usb-t60 'usb_comm.*true|Setting usb_comm capable true'; then
        usb_comm_true=yes
    else
        usb_comm_true=no
    fi

    {
        write_signal evidence_dir "$dir"
        write_signal prefix "$stem"
        write_signal marker_done "$marker_done"
        write_signal verdict "$(classify "$marker_done" "$role_host" "$non_none_orientation" "$xhci_child" "$root_hubs" "$downstream" "$hid" "$input" "$usb_comm_true")"
        write_signal role_host "$role_host"
        write_signal c450_role_t60 "$(first_value "$prefix" c450-role-t60)"
        write_signal desired_role_t60 "$(first_value "$prefix" desired-role-t60)"
        write_signal typec_host_source "$typec_host_source"
        write_signal typec_data_t60 "$(first_value "$prefix" typec-data-t60)"
        write_signal typec_power_t60 "$(first_value "$prefix" typec-power-t60)"
        write_signal typec_orientation_t3 "$(first_value "$prefix" typec-orientation-t3)"
        write_signal typec_orientation_t60 "$(first_value "$prefix" typec-orientation-t60)"
        write_signal xhci_child "$xhci_child"
        write_signal c400_children_t60 "$(first_value "$prefix" c400-children-t60)"
        write_signal root_hubs "$root_hubs"
        write_signal root_hub_file_hits "$(count_matching_files "$dir" "$stem" '^(usb1|usb2|1-0:1\.0|2-0:1\.0)$')"
        write_signal downstream "$downstream"
        write_signal hid "$hid"
        write_signal input "$input"
        write_signal usb_comm_true "$usb_comm_true"
    } >"$out"
}

lookup_signal() {
    local file="$1"
    local key="$2"

    awk -F '\t' -v key="$key" '$1 == key {print $2; found=1; exit} END {if (!found) print "missing"}' "$file"
}

explain_candidate() {
    local baseline_file="$1"
    local candidate_file="$2"
    local baseline_verdict
    local candidate_verdict
    local candidate_downstream
    local candidate_hid
    local candidate_input
    local candidate_usb_comm_true

    baseline_verdict="$(lookup_signal "$baseline_file" verdict)"
    candidate_verdict="$(lookup_signal "$candidate_file" verdict)"
    candidate_downstream="$(lookup_signal "$candidate_file" downstream)"
    candidate_hid="$(lookup_signal "$candidate_file" hid)"
    candidate_input="$(lookup_signal "$candidate_file" input)"
    candidate_usb_comm_true="$(lookup_signal "$candidate_file" usb_comm_true)"

    if [ "$candidate_verdict" = "PROOF_D4_KEYBOARD_CANDIDATE" ]; then
        echo "Candidate has downstream plus HID/input. Review display/operator evidence and do not claim D6 until shell and persistence are proven."
    elif [ "$candidate_downstream" = yes ] && [ "$candidate_verdict" != "$baseline_verdict" ]; then
        echo "Candidate adds downstream USB relative to the baseline split, but HID/input still needs review."
    elif [ "$candidate_usb_comm_true" = yes ] && [ "$candidate_downstream" != yes ]; then
        echo "Candidate reaches usb_comm=true but still lacks downstream USB; next split is likely downstream/root-port/hub timing."
    elif [ "$candidate_verdict" = "$baseline_verdict" ]; then
        echo "Candidate matches the baseline verdict; do not reopen P-MUSTANG on this evidence alone."
    else
        echo "Candidate diverges from the baseline. Review the changed signals before assigning any Porcelain replication."
    fi
}

baseline_dir="$(normalize_dir "${positional[0]}")"
candidate_dir="$(normalize_dir "${positional[1]}")"

if [ ! -d "$baseline_dir" ]; then
    echo "ERROR: baseline evidence directory not found: $baseline_dir" >&2
    exit 1
fi

if [ ! -d "$candidate_dir" ]; then
    echo "ERROR: candidate evidence directory not found: $candidate_dir" >&2
    exit 1
fi

baseline_prefix="$(detect_prefix "$baseline_dir" "$baseline_prefix_name")"
candidate_prefix="$(detect_prefix "$candidate_dir" "$candidate_prefix_name")"

tmp_dir="$(mktemp -d "${TMPDIR:-/tmp}/pixel-usb-compare.XXXXXX")"
trap 'rm -rf "$tmp_dir"' EXIT

baseline_signals="$tmp_dir/baseline.tsv"
candidate_signals="$tmp_dir/candidate.tsv"

extract_signals "$baseline_dir" "$baseline_prefix" "$baseline_signals"
extract_signals "$candidate_dir" "$candidate_prefix" "$candidate_signals"

cat <<EOF
Pixel USB Evidence Signal Comparison
baseline_dir=$baseline_dir
candidate_dir=$candidate_dir
baseline_prefix=$(lookup_signal "$baseline_signals" prefix)
candidate_prefix=$(lookup_signal "$candidate_signals" prefix)

EOF

printf '%-24s | %-38s | %-38s | %s\n' "signal" "baseline" "candidate" "delta"
printf '%-24s-+-%-38s-+-%-38s-+-%s\n' \
    "------------------------" \
    "--------------------------------------" \
    "--------------------------------------" \
    "----------"

for key in \
    verdict \
    marker_done \
    role_host \
    c450_role_t60 \
    desired_role_t60 \
    typec_host_source \
    typec_data_t60 \
    typec_power_t60 \
    typec_orientation_t3 \
    typec_orientation_t60 \
    xhci_child \
    c400_children_t60 \
    root_hubs \
    root_hub_file_hits \
    downstream \
    hid \
    input \
    usb_comm_true; do
    baseline_value="$(lookup_signal "$baseline_signals" "$key")"
    candidate_value="$(lookup_signal "$candidate_signals" "$key")"
    if [ "$baseline_value" = "$candidate_value" ]; then
        delta="same"
    else
        delta="changed"
    fi
    printf '%-24s | %-38s | %-38s | %s\n' "$key" "$baseline_value" "$candidate_value" "$delta"
done

cat <<EOF

Interpretation:
$(explain_candidate "$baseline_signals" "$candidate_signals")
EOF
