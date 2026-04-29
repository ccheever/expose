#!/usr/bin/env bash
# Print a read-only health summary for the Hetzner build fleet.
# @ref LLP 0125#done-criteria - reports fleet drift before scheduling builds

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/cloud-builders/common.sh
. "$SCRIPT_DIR/common.sh"

usage() {
    cat >&2 <<'EOF'
Usage:
  scripts/cloud-builders/check-builder-health.sh [options] [builder...]

Options:
  --all                    Check builders 1 2 3. This is the default.
  --host-mode MODE         tailscale or public. Defaults to tailscale.
  -h, --help               Show this help.

Builder defaults: 1 2 3.

The check is read-only. It verifies SSH reachability through pinned installed
host keys, Tailscale status, core services, disk headroom, repo cleanliness,
and active build processes.
EOF
}

host_mode="tailscale"
builders=()

while [ "$#" -gt 0 ]; do
    case "$1" in
        --all)
            builders=(1 2 3)
            shift
            ;;
        --host-mode)
            host_mode="${2:-}"
            shift 2
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        --*)
            die "unknown option: $1"
            ;;
        *)
            builders+=("$1")
            shift
            ;;
    esac
done

case "$host_mode" in
    tailscale|public) ;;
    *) die "--host-mode must be tailscale or public" ;;
esac

if [ "${#builders[@]}" -eq 0 ]; then
    builders=(1 2 3)
fi

require_cmd ssh

overall_status=0

for builder in "${builders[@]}"; do
    case "$builder" in
        1|2|3) ;;
        *) die "unknown builder: $builder" ;;
    esac

    hostname="$(builder_default_hostname "$builder")"
    if [ "$host_mode" = "tailscale" ]; then
        host="$(builder_tailscale_hostname "$builder")"
    else
        host="$(builder_ip "$builder")"
    fi

    known_hosts="$REPO_ROOT/.cache/cloud-builders/known_hosts-builder$builder"
    write_installed_known_hosts "$builder" "$known_hosts"

    printf '== Builder %s: %s (%s) ==\n' "$builder" "$hostname" "$host"
    if ! ssh $(ssh_common_opts "$known_hosts") "ccheever@$host" 'bash -s' <<'REMOTE'
set -euo pipefail

print_repo_state() {
    local label="$1"
    local path="$2"

    if [ ! -d "$path/.git" ]; then
        printf '%s=missing\n' "$label"
        return
    fi

    printf '%s_commit=' "$label"
    git -C "$path" rev-parse --short HEAD
    printf '%s_dirty_count=' "$label"
    git -C "$path" status --short | wc -l | tr -d ' '
}

printf 'hostname='
hostname

if command -v tailscale >/dev/null 2>&1; then
    tailscale status --json | python3 -c '
import json, sys
d = json.load(sys.stdin)
self = d.get("Self", {})
print("tailscale_backend=%s" % d.get("BackendState", "unknown"))
print("tailscale_dns=%s" % self.get("DNSName", ""))
print("tailscale_ips=%s" % ",".join(self.get("TailscaleIPs", [])))
'
else
    echo 'tailscale_backend=missing'
fi

for service in expose-sccache fail2ban nftables; do
    printf 'service_%s=' "$service"
    systemctl is-active "$service" 2>/dev/null || true
done

echo '[disk]'
df -h / /var/cache/expose-build "$HOME/expose-build" 2>/dev/null || true

echo '[repos]'
print_repo_state repo_standard "$HOME/projects/expose"
print_repo_state repo_clean "$HOME/projects/expose-clean-main"

echo '[active_builds]'
ps -eo pid,etime,stat,args |
    awk '
        /build-pixel|build-nothing|repo sync|tools\/bazel| make -C / &&
        !/awk / {
            print
            found = 1
        }
        END {
            if (!found) {
                print "<none>"
            }
        }
    '
REMOTE
    then
        overall_status=1
        printf 'ERROR: Builder %s health check failed\n' "$builder" >&2
    fi
done

exit "$overall_status"
