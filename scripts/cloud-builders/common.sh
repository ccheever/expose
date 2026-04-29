#!/usr/bin/env bash
# Shared helpers for the Hetzner build-fleet runbooks.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

SSH_KEYSCAN_TIMEOUT="${SSH_KEYSCAN_TIMEOUT:-10}"
SSH_CONNECT_TIMEOUT="${SSH_CONNECT_TIMEOUT:-20}"
TAILNET_DOMAIN="${TAILNET_DOMAIN:-tailb248b0.ts.net}"

log() {
    printf '==> %s\n' "$*" >&2
}

die() {
    printf 'ERROR: %s\n' "$*" >&2
    exit 1
}

require_cmd() {
    command -v "$1" >/dev/null 2>&1 || die "missing required command: $1"
}

builder_ip() {
    case "${1:-}" in
        1) printf '162.55.135.198\n' ;;
        2) printf '91.98.185.209\n' ;;
        3) printf '142.132.203.62\n' ;;
        *) die "unknown builder: ${1:-<empty>}" ;;
    esac
}

builder_ipv6() {
    case "${1:-}" in
        1) printf '2a01:4f8:271:61c6::2\n' ;;
        2) printf '2a01:4f8:2210:29ec::2\n' ;;
        3) printf '2a01:4f8:261:4f4b::2\n' ;;
        *) die "unknown builder: ${1:-<empty>}" ;;
    esac
}

builder_server_number() {
    case "${1:-}" in
        1) printf '2984658\n' ;;
        2) printf '2985407\n' ;;
        3) printf '2986106\n' ;;
        *) die "unknown builder: ${1:-<empty>}" ;;
    esac
}

builder_rescue_ed25519_sha256() {
    case "${1:-}" in
        1) printf 'xoai5aWQBPS6Wpo13si+BIaV8QE869V2qj2QtN1jFRQ\n' ;;
        2) printf '4y4aD8QaRzjF2mmvvwOZqideBl8Q8o9ww5k/PxfsUgo\n' ;;
        3) printf 'Yu0/gAQCUvA3rWM1oKzZdrf7WRDmXmdImW232aZ1t/I\n' ;;
        *) die "unknown builder: ${1:-<empty>}" ;;
    esac
}

# @ref LLP 0125#build-reproducibility-contract - installed hostnames are stable trust identities.
builder_default_hostname() {
    case "${1:-}" in
        1) printf 'expose-builder-pixel-a\n' ;;
        2) printf 'expose-builder-pixel\n' ;;
        3) printf 'expose-builder-nothing\n' ;;
        *) die "unknown builder: ${1:-<empty>}" ;;
    esac
}

builder_tailscale_hostname() {
    printf '%s.%s\n' "$(builder_default_hostname "$1")" "$TAILNET_DOMAIN"
}

builder_root_disk() {
    case "${1:-}" in
        1|2|3) printf '/dev/nvme0n1\n' ;;
        *) die "unknown builder: ${1:-<empty>}" ;;
    esac
}

builder_cache_disk() {
    case "${1:-}" in
        1|2|3) printf '/dev/nvme1n1\n' ;;
        *) die "unknown builder: ${1:-<empty>}" ;;
    esac
}

builder_ccache_max_size() {
    case "${1:-}" in
        1|3) printf '350G\n' ;;
        2) printf '1000G\n' ;;
        *) die "unknown builder: ${1:-<empty>}" ;;
    esac
}

# @ref LLP 0125#host-key-trust-boundary - installed OS keys are the final SSH trust root; rescue keys are separate.
builder_installed_ed25519_public_key() {
    case "${1:-}" in
        1) printf 'ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIEG1RB2XjFaNDYvSEM+P7pYhvD5CYsf3eyfj3351mV4m root@expose-builder-pixel-a\n' ;;
        2) printf 'ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIMwEFKOwj3hEdfv3WqQ2eVbaxFfZ59pDtRDEzmzEwg03 root@expose-builder-pixel\n' ;;
        3) printf 'ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIEVfScCLq1Jg+s0xlkcSFN4iODPRn6H3Jzq3fldIZaFu root@expose-builder-nothing\n' ;;
        *) die "unknown builder: ${1:-<empty>}" ;;
    esac
}

write_installed_known_hosts() {
    local builder="$1"
    local output="$2"
    local ip hostname pubkey hostlist output_dir

    ip="$(builder_ip "$builder")"
    hostname="$(builder_default_hostname "$builder")"
    pubkey="$(builder_installed_ed25519_public_key "$builder")"
    hostlist="$ip,$hostname,$hostname.$TAILNET_DOMAIN"

    output_dir="$(dirname "$output")"
    if [ ! -d "$output_dir" ]; then
        install -d -m 0700 "$output_dir"
    fi
    printf '%s %s\n' "$hostlist" "$pubkey" > "$output"
    chmod 0600 "$output"
}

ssh_common_opts() {
    local known_hosts="$1"
    printf '%s\n' \
        -o BatchMode=yes \
        -o StrictHostKeyChecking=yes \
        -o "UserKnownHostsFile=$known_hosts" \
        -o GlobalKnownHostsFile=/dev/null \
        -o "ConnectTimeout=$SSH_CONNECT_TIMEOUT"
}

scan_rescue_key() {
    local builder="$1"
    local known_hosts="$2"
    local ip expected actual

    require_cmd ssh-keyscan
    require_cmd ssh-keygen

    ip="$(builder_ip "$builder")"
    expected="$(builder_rescue_ed25519_sha256 "$builder")"

    : > "$known_hosts"
    ssh-keyscan -T "$SSH_KEYSCAN_TIMEOUT" -t ed25519 "$ip" 2>/dev/null > "$known_hosts"
    [ -s "$known_hosts" ] || die "ssh-keyscan returned no ED25519 key for Builder $builder ($ip)"

    actual="$(ssh-keygen -lf "$known_hosts" -E sha256 | awk '{print $2}' | sed 's/^SHA256://')"
    [ "$actual" = "$expected" ] || die "Builder $builder rescue ED25519 mismatch: expected SHA256:$expected got SHA256:$actual"
}

with_rescue_known_hosts() {
    local builder="$1"
    local out_var="$2"
    local tmpdir kh_path

    tmpdir="$(mktemp -d)"
    kh_path="$tmpdir/known_hosts"
    scan_rescue_key "$builder" "$kh_path"
    printf -v "$out_var" '%s' "$kh_path"
}

remote_root_ssh() {
    local known_hosts="$1"
    local host="$2"
    shift 2
    ssh $(ssh_common_opts "$known_hosts") "root@$host" "$@"
}

remote_root_scp() {
    local known_hosts="$1"
    local source="$2"
    local host="$3"
    local dest="$4"
    scp $(ssh_common_opts "$known_hosts") "$source" "root@$host:$dest"
}

installed_known_hosts_from_public_key() {
    local host="$1"
    local pubkey="$2"
    local output="$3"

    case "$pubkey" in
        ssh-ed25519\ *) ;;
        *) die "installed host key is not an ED25519 public key: $pubkey" ;;
    esac

    printf '%s %s\n' "$host" "$pubkey" > "$output"
}
