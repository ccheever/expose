#!/usr/bin/env bash
# Verify rescue host keys and print hardware inventory for Hetzner builders.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/cloud-builders/common.sh
. "$SCRIPT_DIR/common.sh"

usage() {
    cat >&2 <<'EOF'
Usage: scripts/cloud-builders/verify-hetzner-rescue.sh [builder...]

Verifies the documented rescue ED25519 host key for each builder and then
collects rescue OS, CPU, memory, disk, and installer inventory.

Builder defaults: 1 2 3
EOF
}

case "${1:-}" in
    -h|--help)
        usage
        exit 0
        ;;
esac

builders=("$@")
if [ "${#builders[@]}" -eq 0 ]; then
    builders=(1 2 3)
fi

for builder in "${builders[@]}"; do
    ip="$(builder_ip "$builder")"
    server="$(builder_server_number "$builder")"
    with_rescue_known_hosts "$builder" known_hosts

    log "Builder $builder (#$server, $ip): rescue ED25519 key verified"
    remote_root_ssh "$known_hosts" "$ip" 'set -u
echo "builder_hostname=$(hostname)"
echo "rescue_os=$(grep "^PRETTY_NAME=" /etc/os-release | cut -d= -f2- | tr -d "\"")"
echo "rescue_kernel=$(uname -r)"
echo "installimage=$([ -x /root/.oldroot/nfs/install/installimage ] && echo /root/.oldroot/nfs/install/installimage || true)"
echo "--- lscpu ---"
lscpu | sed -n "1,40p"
echo "--- memory ---"
free -h
echo "--- lsblk ---"
lsblk -o NAME,SIZE,TYPE,ROTA,MODEL,SERIAL,MOUNTPOINTS
echo "--- nvme ---"
if command -v nvme >/dev/null 2>&1; then nvme list || true; else echo "nvme-not-installed"; fi
echo "--- df ---"
df -h
echo "--- rescue authorized_keys ---"
ls -l /root/.ssh/authorized_keys
sed -n "1,5p" /root/.ssh/authorized_keys
'
    echo
done
