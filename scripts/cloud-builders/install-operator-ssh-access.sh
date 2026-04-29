#!/usr/bin/env bash
# Install local SSH trust/cache files for operating the Hetzner builders.
# @ref LLP 0125#host-key-trust-boundary - new operator workstations must pin installed OS host keys before dispatching builds.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/cloud-builders/common.sh
. "$SCRIPT_DIR/common.sh"

install_repo_cache=0
install_ssh_config=0
install_user_known_hosts=0
identity_file="${IDENTITY_FILE:-~/.ssh/id_ed25519}"
ssh_config_file="${SSH_CONFIG_FILE:-$HOME/.ssh/config}"
known_hosts_file="${KNOWN_HOSTS_FILE:-$HOME/.ssh/known_hosts}"
host_mode="${BUILDER_SSH_HOST_MODE:-public}"

usage() {
    cat >&2 <<'EOF'
Usage:
  scripts/cloud-builders/install-operator-ssh-access.sh [options] [builder...]

Options:
  --repo-cache              Write repo-local .cache/cloud-builders/known_hosts-builderN files.
  --ssh-config              Install/update managed Host blocks in ~/.ssh/config.
  --known-hosts             Install/update managed installed-key block in ~/.ssh/known_hosts.
  --all                     Do all of the above.
  --host-mode MODE          SSH HostName target: public or tailscale. Defaults to public.
  --identity-file PATH      IdentityFile to write into ~/.ssh/config. Defaults to ~/.ssh/id_ed25519.
  -h, --help

Builder defaults: 1 2 3.

The script writes only public host-key material and SSH client config. It does
not copy private keys. A new workstation still needs an authorized private key
or its public key added to the builders.
EOF
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --repo-cache)
            install_repo_cache=1
            shift
            ;;
        --ssh-config)
            install_ssh_config=1
            shift
            ;;
        --known-hosts)
            install_user_known_hosts=1
            shift
            ;;
        --all)
            install_repo_cache=1
            install_ssh_config=1
            install_user_known_hosts=1
            shift
            ;;
        --host-mode)
            host_mode="${2:-}"
            [ -n "$host_mode" ] || die "--host-mode requires public or tailscale"
            shift 2
            ;;
        --identity-file)
            identity_file="${2:-}"
            [ -n "$identity_file" ] || die "--identity-file requires a path"
            shift 2
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        --)
            shift
            break
            ;;
        -*)
            die "unknown argument: $1"
            ;;
        *)
            break
            ;;
    esac
done

if [ "$install_repo_cache" -eq 0 ] && [ "$install_ssh_config" -eq 0 ] && [ "$install_user_known_hosts" -eq 0 ]; then
    install_repo_cache=1
fi

builders=("$@")
if [ "${#builders[@]}" -eq 0 ]; then
    builders=(1 2 3)
fi

case "$host_mode" in
    public|tailscale) ;;
    *) die "--host-mode must be public or tailscale" ;;
esac

write_managed_block() {
    local file="$1"
    local begin="$2"
    local end="$3"
    local block_file="$4"
    local dir tmp

    dir="$(dirname "$file")"
    if [ ! -d "$dir" ]; then
        install -d -m 0700 "$dir"
    fi
    touch "$file"
    tmp="$(mktemp)"
    awk -v begin="$begin" -v end="$end" '
        $0 == begin { skip = 1; next }
        $0 == end { skip = 0; next }
        !skip { print }
    ' "$file" > "$tmp"
    {
        cat "$tmp"
        printf '\n%s\n' "$begin"
        cat "$block_file"
        printf '%s\n' "$end"
    } > "$file"
    rm -f "$tmp"
    chmod 0600 "$file"
}

if [ "$install_repo_cache" -eq 1 ]; then
    for builder in "${builders[@]}"; do
        output="$REPO_ROOT/.cache/cloud-builders/known_hosts-builder$builder"
        write_installed_known_hosts "$builder" "$output"
        log "Wrote $output"
    done
fi

if [ "$install_user_known_hosts" -eq 1 ]; then
    tmp_known_hosts="$(mktemp)"
    for builder in "${builders[@]}"; do
        write_installed_known_hosts "$builder" "$tmp_known_hosts.builder"
        cat "$tmp_known_hosts.builder" >> "$tmp_known_hosts"
    done
    write_managed_block \
        "$known_hosts_file" \
        "# BEGIN EXPOSE HETZNER BUILDERS" \
        "# END EXPOSE HETZNER BUILDERS" \
        "$tmp_known_hosts"
    rm -f "$tmp_known_hosts" "$tmp_known_hosts.builder"
    log "Installed managed builder host keys in $known_hosts_file"
fi

if [ "$install_ssh_config" -eq 1 ]; then
    tmp_config="$(mktemp)"
    for builder in "${builders[@]}"; do
        hostname="$(builder_default_hostname "$builder")"
        ip="$(builder_ip "$builder")"
        host_target="$ip"
        if [ "$host_mode" = tailscale ]; then
            host_target="$(builder_tailscale_hostname "$builder")"
        fi
        repo_known_hosts="$REPO_ROOT/.cache/cloud-builders/known_hosts-builder$builder"
        if [ "$install_repo_cache" -ne 1 ]; then
            write_installed_known_hosts "$builder" "$repo_known_hosts"
        fi
        cat >> "$tmp_config" <<EOF
Host $hostname
    HostName $host_target
    User ccheever
    IdentityFile $identity_file
    IdentitiesOnly yes
    StrictHostKeyChecking yes
    UserKnownHostsFile $repo_known_hosts
    GlobalKnownHostsFile /dev/null

Host $hostname-root
    HostName $host_target
    User root
    IdentityFile $identity_file
    IdentitiesOnly yes
    StrictHostKeyChecking yes
    UserKnownHostsFile $repo_known_hosts
    GlobalKnownHostsFile /dev/null

EOF
    done
    for builder in "${builders[@]}"; do
        ip="$(builder_ip "$builder")"
        host_target="$ip"
        if [ "$host_mode" = tailscale ]; then
            host_target="$(builder_tailscale_hostname "$builder")"
        fi
        repo_known_hosts="$REPO_ROOT/.cache/cloud-builders/known_hosts-builder$builder"
        case "$builder" in
            2)
                cat >> "$tmp_config" <<EOF
Host expose-builder-nothing-primary
    HostName $host_target
    User ccheever
    IdentityFile $identity_file
    IdentitiesOnly yes
    StrictHostKeyChecking yes
    UserKnownHostsFile $repo_known_hosts
    GlobalKnownHostsFile /dev/null

EOF
                ;;
            3)
                cat >> "$tmp_config" <<EOF
Host expose-builder-nothing-secondary
    HostName $host_target
    User ccheever
    IdentityFile $identity_file
    IdentitiesOnly yes
    StrictHostKeyChecking yes
    UserKnownHostsFile $repo_known_hosts
    GlobalKnownHostsFile /dev/null

EOF
                ;;
        esac
    done
    write_managed_block \
        "$ssh_config_file" \
        "# BEGIN EXPOSE HETZNER BUILDERS" \
        "# END EXPOSE HETZNER BUILDERS" \
        "$tmp_config"
    rm -f "$tmp_config"
    log "Installed managed builder Host blocks in $ssh_config_file"
fi
