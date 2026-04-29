#!/usr/bin/env bash
# Configure a tailnet-only Redis backend for shared sccache reuse across builders.
# @ref LLP 0125#shared-sccache-backend - Builder 2 hosts the bootstrap remote cache over Tailscale.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/cloud-builders/common.sh
. "$SCRIPT_DIR/common.sh"

cache_builder=2
maxmemory="64gb"
password_file=""
known_hosts_dir="$REPO_ROOT/.cache/cloud-builders"
redis_port=6379
sccache_version="0.14.0"
rotate_password=0

usage() {
    cat >&2 <<'EOF'
Usage:
  scripts/cloud-builders/configure-shared-sccache-redis.sh [options] [builder...]

Options:
  --cache-builder N       Builder that hosts Redis. Defaults to 2.
  --maxmemory SIZE        Redis maxmemory setting. Defaults to 64gb.
  --password-file FILE    File containing the Redis password. Generated if omitted.
  --rotate-password       Generate a new Redis password instead of preserving one.
  --known-hosts-dir DIR   Directory with known_hosts-builderN files.
  --sccache-version VER   Upstream sccache release to install. Defaults to 0.14.0.
  -h, --help

The script installs redis-server on the cache builder, binds it to that
builder's Tailscale IPv4 address, protects it with a password, and installs
/etc/expose-build/sccache.env on every selected builder.

The password is never written to git. If --password-file is omitted, the
script preserves the existing cache-builder password when present; otherwise
it generates one and copies it only to the builders.
EOF
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --cache-builder)
            cache_builder="${2:-}"
            shift 2
            ;;
        --maxmemory)
            maxmemory="${2:-}"
            shift 2
            ;;
        --password-file)
            password_file="${2:-}"
            shift 2
            ;;
        --rotate-password)
            rotate_password=1
            shift
            ;;
        --known-hosts-dir)
            known_hosts_dir="${2:-}"
            shift 2
            ;;
        --sccache-version)
            sccache_version="${2:-}"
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

case "$cache_builder" in
    1|2|3) ;;
    *) die "--cache-builder must be 1, 2, or 3" ;;
esac

builders=("$@")
if [ "${#builders[@]}" -eq 0 ]; then
    builders=(1 2 3)
fi

for builder in "${builders[@]}" "$cache_builder"; do
    case "$builder" in
        1|2|3) ;;
        *) die "unknown builder: $builder" ;;
    esac
    [ -f "$known_hosts_dir/known_hosts-builder$builder" ] || die "missing $known_hosts_dir/known_hosts-builder$builder"
done

tmpdir="$(mktemp -d)"
cleanup() {
    rm -rf "$tmpdir"
}
trap cleanup EXIT

cache_host="$(builder_ip "$cache_builder")"
cache_known_hosts="$known_hosts_dir/known_hosts-builder$cache_builder"
cache_hostname="$(builder_default_hostname "$cache_builder")"

if [ -n "$password_file" ]; then
    [ -f "$password_file" ] || die "password file not found: $password_file"
    redis_password="$(tr -d '\r\n' < "$password_file")"
elif [ "$rotate_password" = "1" ]; then
    require_cmd openssl
    redis_password="$(openssl rand -hex 32)"
else
    redis_password="$(
        ssh $(ssh_common_opts "$cache_known_hosts") "root@$cache_host" '
            set -euo pipefail
            if [ -r /etc/expose-build/sccache.env ]; then
                set -a
                . /etc/expose-build/sccache.env
                set +a
                printf "%s" "${SCCACHE_REDIS_PASSWORD:-}"
            elif [ -r /etc/redis/redis-expose-sccache.conf ]; then
                sed -n "s/^requirepass[[:space:]]*//p" /etc/redis/redis-expose-sccache.conf | head -n 1
            fi
        ' || true
    )"
    if [ -z "$redis_password" ]; then
        require_cmd openssl
        redis_password="$(openssl rand -hex 32)"
    fi
fi
[ -n "$redis_password" ] || die "empty Redis password"

install_sccache_script="$tmpdir/install-sccache.sh"
cat > "$install_sccache_script" <<'REMOTE'
#!/usr/bin/env bash
set -euo pipefail

sccache_version="$1"
if /usr/local/bin/sccache --version 2>/dev/null | grep -qx "sccache $sccache_version"; then
    exit 0
fi

tmpdir="$(mktemp -d)"
cleanup() {
    rm -rf "$tmpdir"
}
trap cleanup EXIT

asset="sccache-v${sccache_version}-x86_64-unknown-linux-musl.tar.gz"
url="https://github.com/mozilla/sccache/releases/download/v${sccache_version}/${asset}"
curl -fsSL "$url" -o "$tmpdir/$asset"
curl -fsSL "$url.sha256" -o "$tmpdir/$asset.sha256"
expected_sha="$(cat "$tmpdir/$asset.sha256")"
actual_sha="$(sha256sum "$tmpdir/$asset" | awk '{print $1}')"
[ "$actual_sha" = "$expected_sha" ]
tar -xzf "$tmpdir/$asset" -C "$tmpdir"
install -m 0755 "$(find "$tmpdir" -type f -name sccache | head -n 1)" /usr/local/bin/sccache
REMOTE
chmod +x "$install_sccache_script"

log "Resolving Tailscale IP for $cache_hostname"
cache_tailscale_ip="$(
    ssh $(ssh_common_opts "$cache_known_hosts") "root@$cache_host" \
        'tailscale ip -4 | head -n 1'
)"
[ -n "$cache_tailscale_ip" ] || die "could not resolve Tailscale IPv4 for $cache_hostname"

for builder in "${builders[@]}"; do
    host="$(builder_ip "$builder")"
    hostname="$(builder_default_hostname "$builder")"
    kh="$known_hosts_dir/known_hosts-builder$builder"
    log "Installing upstream sccache $sccache_version on $hostname"
    scp $(ssh_common_opts "$kh") "$install_sccache_script" "root@$host:/root/install-expose-sccache.sh"
    ssh $(ssh_common_opts "$kh") "root@$host" \
        "bash /root/install-expose-sccache.sh '$sccache_version' && rm -f /root/install-expose-sccache.sh && /usr/local/bin/sccache --version"
done

remote_configure="$tmpdir/configure-redis.sh"
cat > "$remote_configure" <<'REMOTE'
#!/usr/bin/env bash
set -euo pipefail

tailscale_ip="$1"
redis_port="$2"
maxmemory="$3"
password_file="$4"
redis_password="$(cat "$password_file")"

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y redis-server

install -d -m 0750 -o root -g redis /etc/redis
cat > /etc/redis/redis-expose-sccache.conf <<EOF
# Managed by scripts/cloud-builders/configure-shared-sccache-redis.sh.
bind 127.0.0.1 $tailscale_ip
protected-mode yes
port $redis_port
requirepass $redis_password
maxmemory $maxmemory
maxmemory-policy allkeys-lru
save ""
appendonly no
EOF
chmod 0640 /etc/redis/redis-expose-sccache.conf
chown root:redis /etc/redis/redis-expose-sccache.conf

if ! grep -qxF 'include /etc/redis/redis-expose-sccache.conf' /etc/redis/redis.conf; then
    printf '\ninclude /etc/redis/redis-expose-sccache.conf\n' >> /etc/redis/redis.conf
fi

install -d -m 0755 /etc/systemd/system/redis-server.service.d
cat > /etc/systemd/system/redis-server.service.d/expose-sccache.conf <<'EOF'
[Unit]
After=tailscaled.service
Wants=tailscaled.service
EOF

if ! grep -q 'iifname "tailscale0" tcp dport 6379 accept' /etc/nftables.conf; then
    sed -i '/tcp dport 22 accept/a\    iifname "tailscale0" tcp dport 6379 accept' /etc/nftables.conf
fi
nft -c -f /etc/nftables.conf
systemctl restart nftables

systemctl daemon-reload
systemctl enable redis-server
systemctl restart redis-server
redis-cli -h "$tailscale_ip" -p "$redis_port" -a "$redis_password" --no-auth-warning ping
REMOTE
chmod +x "$remote_configure"

password_payload="$tmpdir/redis-password"
printf '%s' "$redis_password" > "$password_payload"
chmod 0600 "$password_payload"

log "Installing Redis backend on $cache_hostname ($cache_tailscale_ip)"
scp $(ssh_common_opts "$cache_known_hosts") "$remote_configure" "root@$cache_host:/root/configure-expose-sccache-redis.sh"
scp $(ssh_common_opts "$cache_known_hosts") "$password_payload" "root@$cache_host:/root/expose-sccache-redis-password"
ssh $(ssh_common_opts "$cache_known_hosts") "root@$cache_host" \
    "bash /root/configure-expose-sccache-redis.sh '$cache_tailscale_ip' '$redis_port' '$maxmemory' /root/expose-sccache-redis-password && rm -f /root/expose-sccache-redis-password"

sccache_env="$tmpdir/sccache.env"
cat > "$sccache_env" <<EOF
# Managed by scripts/cloud-builders/configure-shared-sccache-redis.sh.
# Redis is bound to $cache_hostname over Tailscale only.
SCCACHE_REDIS_ENDPOINT=redis://$cache_tailscale_ip:$redis_port
SCCACHE_REDIS_PASSWORD=$redis_password
SCCACHE_REDIS_DB=0
SCCACHE_REDIS_KEY_PREFIX=expose
SCCACHE_IDLE_TIMEOUT=0
SCCACHE_IGNORE_SERVER_IO_ERROR=1
EOF
chmod 0600 "$sccache_env"

for builder in "${builders[@]}"; do
    host="$(builder_ip "$builder")"
    hostname="$(builder_default_hostname "$builder")"
    kh="$known_hosts_dir/known_hosts-builder$builder"
    log "Installing shared sccache env on $hostname"
    scp $(ssh_common_opts "$kh") "$sccache_env" "root@$host:/root/expose-sccache.env"
    ssh $(ssh_common_opts "$kh") "root@$host" '
        set -euo pipefail
        groupadd -f expose-build
        install -d -m 0755 -o root -g expose-build /etc/expose-build
        install -m 0640 -o root -g expose-build /root/expose-sccache.env /etc/expose-build/sccache.env
        rm -f /root/expose-sccache.env
        install -d -m 2775 -o root -g expose-build /var/cache/expose-build/sccache
        cat > /etc/systemd/system/expose-sccache.service <<'"'"'EOF'"'"'
[Unit]
Description=sccache server
After=network-online.target
Wants=network-online.target

[Service]
Type=forking
User=ccheever
Group=ccheever
SupplementaryGroups=expose-build
EnvironmentFile=-/etc/expose-build/sccache.env
Environment=SCCACHE_DIR=/var/cache/expose-build/sccache
Environment=SCCACHE_IDLE_TIMEOUT=0
ExecStart=/usr/local/bin/sccache --start-server
ExecStop=/usr/local/bin/sccache --stop-server
Restart=on-failure

[Install]
WantedBy=multi-user.target
EOF
        systemctl daemon-reload
        systemctl enable expose-sccache.service
        systemctl restart expose-sccache.service
        su - ccheever -c "test -r /etc/expose-build/sccache.env"
        systemctl is-active expose-sccache.service
    '
done

log "Shared sccache Redis backend installed at $cache_tailscale_ip:$redis_port"
