#!/usr/bin/env bash
# Idempotent post-install provisioning for an Expose Hetzner cloud builder.
# @ref LLP 0125#stock-input-boundary - builders get operational build inputs, not blob-analysis workspaces.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/cloud-builders/common.sh
. "$SCRIPT_DIR/common.sh"

builder=""
host=""
hostname=""
ssh_user="root"
known_hosts=""
cache_disk=""
ccache_max_size=""
sccache_env=""
tailscale_authkey_file=""
format_cache_disk=0
skip_apt=0

usage() {
    cat >&2 <<'EOF'
Usage:
  scripts/cloud-builders/bring-up-hetzner-builder.sh --builder N --known-hosts FILE [options]

Options:
  --host HOST                  Installed OS public IP or alias. Defaults to builder IPv4.
  --hostname NAME              Expected OS hostname. Defaults from LLP 0125 inventory.
  --ssh-user USER              SSH user for provisioning. Defaults to root.
  --known-hosts FILE           known_hosts file containing the installed host key.
  --cache-disk DEV             Disk to dedicate to /var/cache/expose-build. Defaults to auto.
  --format-cache-disk          Allow wiping --cache-disk when it is not already mounted.
  --ccache-max-size SIZE       ccache max size. Defaults from builder inventory.
  --sccache-env FILE           Local env file to install at /etc/expose-build/sccache.env.
  --tailscale-authkey-file FILE Local file containing a Tailscale auth key for tailscale up.
  --skip-apt                   Skip package installation.
  -h, --help

The script is designed to be safe on rerun. The only destructive action is
formatting --cache-disk, and that requires --format-cache-disk.
EOF
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --builder)
            builder="${2:-}"
            shift 2
            ;;
        --host)
            host="${2:-}"
            shift 2
            ;;
        --hostname)
            hostname="${2:-}"
            shift 2
            ;;
        --ssh-user)
            ssh_user="${2:-}"
            shift 2
            ;;
        --known-hosts)
            known_hosts="${2:-}"
            shift 2
            ;;
        --cache-disk)
            cache_disk="${2:-}"
            shift 2
            ;;
        --format-cache-disk)
            format_cache_disk=1
            shift
            ;;
        --ccache-max-size)
            ccache_max_size="${2:-}"
            shift 2
            ;;
        --sccache-env)
            sccache_env="${2:-}"
            shift 2
            ;;
        --tailscale-authkey-file)
            tailscale_authkey_file="${2:-}"
            shift 2
            ;;
        --skip-apt)
            skip_apt=1
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            die "unknown argument: $1"
            ;;
    esac
done

[ -n "$builder" ] || die "--builder is required"
[ -n "$known_hosts" ] || die "--known-hosts is required for installed-OS trust"
[ -f "$known_hosts" ] || die "known_hosts file not found: $known_hosts"

host="${host:-$(builder_ip "$builder")}"
hostname="${hostname:-$(builder_default_hostname "$builder")}"
cache_disk="${cache_disk:-auto}"
ccache_max_size="${ccache_max_size:-$(builder_ccache_max_size "$builder")}"

tmpdir="$(mktemp -d)"
remote_script="$tmpdir/provision-expose-builder.sh"
remote_sccache_env=""
remote_tailscale_authkey=""

cleanup() {
    rm -rf "$tmpdir"
}
trap cleanup EXIT

cat > "$remote_script" <<'REMOTE'
#!/usr/bin/env bash
set -euo pipefail

target_hostname="$1"
cache_disk="$2"
ccache_max_size="$3"
format_cache_disk="$4"
skip_apt="$5"
remote_sccache_env="$6"
remote_tailscale_authkey="$7"
sccache_version="0.14.0"

log() {
    printf '==> %s\n' "$*"
}

ensure_line() {
    local line="$1"
    local file="$2"
    touch "$file"
    grep -qxF "$line" "$file" || printf '%s\n' "$line" >> "$file"
}

if [ "$(id -u)" -ne 0 ]; then
    echo "Run as root" >&2
    exit 1
fi

log "Setting hostname to $target_hostname"
hostnamectl set-hostname "$target_hostname"

log "Creating build user, group, and fixed paths"
groupadd -f expose-build
if ! id -u ccheever >/dev/null 2>&1; then
    useradd -m -s /bin/bash -G expose-build ccheever
else
    usermod -aG expose-build ccheever
fi

install -d -m 0700 -o ccheever -g ccheever /home/ccheever/.ssh
if [ -s /root/.ssh/authorized_keys ]; then
    install -m 0600 -o ccheever -g ccheever /root/.ssh/authorized_keys /home/ccheever/.ssh/authorized_keys
fi

install -d -m 0755 -o ccheever -g ccheever /home/ccheever/projects
install -d -m 0755 -o ccheever -g ccheever /home/ccheever/expose-build
install -d -m 0755 -o root -g expose-build /etc/expose-build

log "Preparing /var/cache/expose-build"
install -d -m 2775 -o root -g expose-build /var/cache/expose-build
if [ "$cache_disk" = "auto" ]; then
    root_source="$(findmnt -rn -o SOURCE /)"
    root_parent="$(lsblk -no PKNAME "$root_source" 2>/dev/null | sed 's#^#/dev/#')"
    cache_disk="$(lsblk -dnpo NAME,TYPE,ROTA | awk -v root="$root_parent" '$2 == "disk" && $3 == "0" && $1 != root { print $1; exit }')"
    log "Resolved cache disk to ${cache_disk:-root filesystem fallback}"
fi
if findmnt -rn /var/cache/expose-build >/dev/null 2>&1; then
    log "/var/cache/expose-build is already mounted"
elif [ -b "$cache_disk" ]; then
    while read -r child; do
        [ -n "$child" ] || continue
        mounted_at="$(findmnt -rn -S "$child" -o TARGET | head -n 1 || true)"
        if [ -n "$mounted_at" ] && [ "$mounted_at" != "/var/cache/expose-build" ]; then
            echo "Refusing to format $cache_disk because $child is mounted at $mounted_at" >&2
            exit 1
        fi
        if swapon --noheadings --raw --show=NAME | grep -Fxq "$child"; then
            echo "Refusing to format $cache_disk because $child is active swap" >&2
            exit 1
        fi
    done < <(lsblk -nrpo NAME "$cache_disk")
    if [ "$format_cache_disk" != "1" ]; then
        echo "Cache disk $cache_disk is available but not mounted; rerun with --format-cache-disk to wipe and use it" >&2
        exit 1
    fi
    log "Formatting $cache_disk for /var/cache/expose-build"
    if lsblk -nr "$cache_disk" | awk 'NR > 1 { found=1 } END { exit found ? 0 : 1 }'; then
        log "$cache_disk has existing partitions; wiping because --format-cache-disk was supplied"
    fi
    umount /var/cache/expose-build >/dev/null 2>&1 || true
    wipefs -af "$cache_disk"
    parted -s "$cache_disk" mklabel gpt
    parted -s "$cache_disk" mkpart primary ext4 1MiB 100%
    partprobe "$cache_disk" || true
    sleep 2
    part="${cache_disk}p1"
    if [ ! -b "$part" ]; then
        part="${cache_disk}1"
    fi
    label="expose-cache"
    mkfs.ext4 -F -L "$label" "$part"
    uuid="$(blkid -s UUID -o value "$part")"
    sed -i '\| /var/cache/expose-build |d' /etc/fstab
    ensure_line "UUID=$uuid /var/cache/expose-build ext4 defaults,noatime,nofail 0 2" /etc/fstab
    mount /var/cache/expose-build
else
    log "Cache disk $cache_disk not present; using root filesystem cache directory"
fi
chown root:expose-build /var/cache/expose-build
chmod 2775 /var/cache/expose-build

if [ "$skip_apt" != "1" ]; then
    log "Installing build and operations packages"
    export DEBIAN_FRONTEND=noninteractive
    apt-get update
    apt-get install -y \
        adb \
        android-sdk-libsparse-utils \
        bc \
        binutils-aarch64-linux-gnu \
        bison \
        build-essential \
        ca-certificates \
        ccache \
        clang \
        cmake \
        cpio \
        crossbuild-essential-arm64 \
        curl \
        device-tree-compiler \
        dwarves \
        fail2ban \
        fastboot \
        fakeroot \
        flex \
        g++-aarch64-linux-gnu \
        gcc-aarch64-linux-gnu \
        git \
        git-lfs \
        gnupg \
        htop \
        jq \
        kmod \
        libclang-dev \
        libelf-dev \
        libncurses-dev \
        libssl-dev \
        lld \
        llvm \
        lsb-release \
        lz4 \
        meson \
        mkbootimg \
        ninja-build \
        nftables \
        nvme-cli \
        openjdk-17-jdk-headless \
        pkg-config \
        python3 \
        python3-mako \
        python3-pip \
        python3-ply \
        python3-venv \
        python3-yaml \
        ripgrep \
        rsync \
        sccache \
        tmux \
        unzip \
        wget \
        xz-utils \
        zip \
        zstd
fi

# @ref LLP 0127#decision - Ubuntu sccache 0.7.7 validated as local-disk only here.
log "Installing upstream sccache $sccache_version"
if ! /usr/local/bin/sccache --version 2>/dev/null | grep -qx "sccache $sccache_version"; then
    sccache_tmp="$(mktemp -d)"
    sccache_asset="sccache-v${sccache_version}-x86_64-unknown-linux-musl.tar.gz"
    sccache_url="https://github.com/mozilla/sccache/releases/download/v${sccache_version}/${sccache_asset}"
    curl -fsSL "$sccache_url" -o "$sccache_tmp/$sccache_asset"
    curl -fsSL "$sccache_url.sha256" -o "$sccache_tmp/$sccache_asset.sha256"
    sccache_expected_sha="$(cat "$sccache_tmp/$sccache_asset.sha256")"
    sccache_actual_sha="$(sha256sum "$sccache_tmp/$sccache_asset" | awk '{print $1}')"
    [ "$sccache_actual_sha" = "$sccache_expected_sha" ]
    tar -xzf "$sccache_tmp/$sccache_asset" -C "$sccache_tmp"
    install -m 0755 "$(find "$sccache_tmp" -type f -name sccache | head -n 1)" /usr/local/bin/sccache
    rm -rf "$sccache_tmp"
fi

log "Configuring SSH hardening"
install -d -m 0755 /etc/ssh/sshd_config.d
cat > /etc/ssh/sshd_config.d/20-expose-builder.conf <<'EOF'
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin prohibit-password
PubkeyAuthentication yes
MaxAuthTries 3
LoginGraceTime 20s
MaxStartups 5:30:10
EOF
sshd -t
systemctl reload ssh || systemctl reload sshd || true

log "Configuring fail2ban"
install -d -m 0755 /etc/fail2ban/jail.d
cat > /etc/fail2ban/jail.d/expose-builder-sshd.conf <<'EOF'
[sshd]
enabled = true
maxretry = 3
findtime = 10m
bantime = 12h
backend = systemd
EOF
systemctl enable --now fail2ban
systemctl restart fail2ban

log "Configuring nftables packet filter"
cat > /etc/nftables.conf <<'EOF'
#!/usr/sbin/nft -f
flush ruleset

table inet expose_builder {
  chain input {
    type filter hook input priority 0; policy drop;
    iif "lo" accept
    ct state established,related accept
    ip protocol icmp accept
    ip6 nexthdr icmpv6 accept
    tcp dport 22 accept
    iifname "tailscale0" tcp dport 6379 accept
    udp dport 41641 accept
  }

  chain forward {
    type filter hook forward priority 0; policy drop;
  }

  chain output {
    type filter hook output priority 0; policy accept;
  }
}
EOF
nft -c -f /etc/nftables.conf
systemctl enable nftables
systemctl restart nftables

log "Configuring ccache and build environment"
install -d -m 2775 -o root -g expose-build /var/cache/expose-build/ccache
cat > /etc/profile.d/expose-build.sh <<EOF
export ARCH=arm64
export CROSS_COMPILE=aarch64-linux-gnu-
export EXPOSE_BUILD_ROOT="\$HOME/expose-build"
export PATH="\$EXPOSE_BUILD_ROOT/tools/bin:\$EXPOSE_BUILD_ROOT/tools:\$PATH"
export CCACHE_DIR=/var/cache/expose-build/ccache
export CCACHE_COMPRESS=1
export CCACHE_MAXSIZE=$ccache_max_size
export USE_CCACHE=1
export SCCACHE_DIR=/var/cache/expose-build/sccache
if [ -r /etc/expose-build/sccache.env ]; then
    set -a
    . /etc/expose-build/sccache.env
    set +a
fi
EOF
cat > /etc/ccache.conf <<EOF
cache_dir = /var/cache/expose-build/ccache
max_size = $ccache_max_size
compression = true
EOF
chown -R root:expose-build /var/cache/expose-build
chmod -R g+rwX /var/cache/expose-build
find /var/cache/expose-build -type d -exec chmod g+s {} +

if [ -n "$remote_sccache_env" ] && [ -s "$remote_sccache_env" ]; then
    log "Installing supplied sccache env"
    install -m 0640 -o root -g expose-build "$remote_sccache_env" /etc/expose-build/sccache.env
elif [ -e /etc/expose-build/sccache.env ]; then
    log "No sccache env supplied; preserving existing /etc/expose-build/sccache.env"
    chown root:expose-build /etc/expose-build/sccache.env
    chmod 0640 /etc/expose-build/sccache.env
else
    log "No sccache env supplied; installing placeholder"
    cat > /etc/expose-build/sccache.env <<'EOF'
# Populate through scripts/cloud-builders/bring-up-hetzner-builder.sh --sccache-env.
# S3 backend: SCCACHE_BUCKET, SCCACHE_ENDPOINT, SCCACHE_REGION, AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY.
# Redis backend: SCCACHE_REDIS_ENDPOINT=redis://<tailscale-ip>:6379 plus SCCACHE_REDIS_PASSWORD.
EOF
    chown root:expose-build /etc/expose-build/sccache.env
    chmod 0640 /etc/expose-build/sccache.env
fi

log "Installing sccache service"
cat > /etc/systemd/system/expose-sccache.service <<'EOF'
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
install -d -m 2775 -o root -g expose-build /var/cache/expose-build/sccache
systemctl daemon-reload
systemctl enable expose-sccache.service
systemctl restart expose-sccache.service || true

if ! command -v tailscale >/dev/null 2>&1; then
    log "Installing Tailscale"
    curl -fsSL https://tailscale.com/install.sh | sh
fi
if [ -n "$remote_tailscale_authkey" ] && [ -s "$remote_tailscale_authkey" ]; then
    log "Enrolling Tailscale as $target_hostname"
    authkey="$(tr -d '\n' < "$remote_tailscale_authkey")"
    rm -f "$remote_tailscale_authkey"
    tailscale up \
        --hostname="$target_hostname" \
        --authkey="$authkey" \
        --ssh=false \
        --accept-routes=false
else
    log "No Tailscale auth key supplied; package installed but tailscale up skipped"
fi

log "Running verification"
id ccheever
getent group expose-build
su - ccheever -c 'test -r /etc/expose-build/sccache.env'
ccache --version | sed -n '1p'
CCACHE_DIR=/var/cache/expose-build/ccache ccache --set-config=max_size="$ccache_max_size"
CCACHE_DIR=/var/cache/expose-build/ccache ccache -s || true
findmnt /var/cache/expose-build || true
sshd -T | grep -E '^(passwordauthentication|kbdinteractiveauthentication|permitrootlogin|maxauthtries|logingracetime|maxstartups) '
nft list ruleset | sed -n '1,120p'
systemctl is-active fail2ban
systemctl is-active nftables
systemctl is-active expose-sccache.service || true
su - ccheever -c 'SCCACHE_DIR=/var/cache/expose-build/sccache sccache -s | sed -n "1,35p"' || true
printf 'PROVISIONED_HOSTNAME=%s\n' "$(hostname)"
printf 'PROVISIONED_OS=%s\n' "$(grep "^PRETTY_NAME=" /etc/os-release | cut -d= -f2- | tr -d "\"")"
printf 'PROVISIONED_KERNEL=%s\n' "$(uname -r)"
REMOTE

chmod +x "$remote_script"

remote_script_path="/root/provision-expose-builder.sh"
scp $(ssh_common_opts "$known_hosts") "$remote_script" "$ssh_user@$host:$remote_script_path"

if [ -n "$sccache_env" ]; then
    [ -f "$sccache_env" ] || die "sccache env not found: $sccache_env"
    remote_sccache_env="/root/expose-sccache.env"
    scp $(ssh_common_opts "$known_hosts") "$sccache_env" "$ssh_user@$host:$remote_sccache_env"
fi

if [ -n "$tailscale_authkey_file" ]; then
    [ -f "$tailscale_authkey_file" ] || die "Tailscale auth key file not found: $tailscale_authkey_file"
    remote_tailscale_authkey="/root/expose-tailscale-authkey"
    scp $(ssh_common_opts "$known_hosts") "$tailscale_authkey_file" "$ssh_user@$host:$remote_tailscale_authkey"
fi

log "Provisioning $hostname on $host"
ssh $(ssh_common_opts "$known_hosts") "$ssh_user@$host" \
    "bash '$remote_script_path' '$hostname' '$cache_disk' '$ccache_max_size' '$format_cache_disk' '$skip_apt' '$remote_sccache_env' '$remote_tailscale_authkey'"
