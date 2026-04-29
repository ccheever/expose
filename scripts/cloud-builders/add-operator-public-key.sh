#!/usr/bin/env bash
# Add a new operator SSH public key to the provisioned Hetzner builders.
# @ref LLP 0125#host-key-trust-boundary - additional operator keys are explicit access grants, not copied private keys.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/cloud-builders/common.sh
. "$SCRIPT_DIR/common.sh"

usage() {
    cat >&2 <<'EOF'
Usage:
  scripts/cloud-builders/add-operator-public-key.sh /path/to/operator.pub [builder...]

Builder defaults: 1 2 3.

Adds the public key to both root and ccheever authorized_keys on each selected
builder. This is for onboarding another laptop: generate a new key there, copy
only the .pub file here, and run this script from an already-authorized machine.
EOF
}

case "${1:-}" in
    -h|--help|"")
        usage
        exit 0
        ;;
esac

pubkey_file="$1"
shift
[ -f "$pubkey_file" ] || die "public key file not found: $pubkey_file"

pubkey="$(sed -n '1p' "$pubkey_file")"
case "$pubkey" in
    ssh-ed25519\ *|sk-ssh-ed25519@openssh.com\ *) ;;
    *) die "expected an ED25519 public key line in $pubkey_file" ;;
esac
case "$pubkey" in
    *$'\n'*|*$'\r'*) die "public key must be a single line" ;;
esac
pubkey_b64="$(printf '%s' "$pubkey" | base64 | tr -d '\n')"

builders=("$@")
if [ "${#builders[@]}" -eq 0 ]; then
    builders=(1 2 3)
fi

remote_program='
set -euo pipefail
pubkey="$(printf "%s" "$PUBKEY_B64" | base64 -d)"

install -d -m 0700 /root/.ssh
touch /root/.ssh/authorized_keys
grep -qxF "$pubkey" /root/.ssh/authorized_keys || printf "%s\n" "$pubkey" >> /root/.ssh/authorized_keys
chmod 0600 /root/.ssh/authorized_keys

install -d -m 0700 -o ccheever -g ccheever /home/ccheever/.ssh
touch /home/ccheever/.ssh/authorized_keys
grep -qxF "$pubkey" /home/ccheever/.ssh/authorized_keys || printf "%s\n" "$pubkey" >> /home/ccheever/.ssh/authorized_keys
chown ccheever:ccheever /home/ccheever/.ssh/authorized_keys
chmod 0600 /home/ccheever/.ssh/authorized_keys

printf "root_authorized_keys=%s\n" "$(grep -cF "$pubkey" /root/.ssh/authorized_keys)"
printf "ccheever_authorized_keys=%s\n" "$(grep -cF "$pubkey" /home/ccheever/.ssh/authorized_keys)"
'

for builder in "${builders[@]}"; do
    host="$(builder_ip "$builder")"
    known_hosts="$REPO_ROOT/.cache/cloud-builders/known_hosts-builder$builder"
    write_installed_known_hosts "$builder" "$known_hosts"

    log "Adding operator public key on Builder $builder ($host)"
    ssh $(ssh_common_opts "$known_hosts") "root@$host" "PUBKEY_B64='$pubkey_b64' bash -s" <<<"$remote_program"
done
