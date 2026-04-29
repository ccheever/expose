#!/usr/bin/env bash
# Destructive installimage wrapper for a Hetzner cloud builder.
# @ref LLP 0125#phase-2-capture-and-prove-the-runbook - install is one-shot; post-install config is separate.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/cloud-builders/common.sh
. "$SCRIPT_DIR/common.sh"

IMAGE_DEFAULT="/root/.oldroot/nfs/images/Ubuntu-2404-noble-amd64-base.tar.gz"

builder=""
hostname=""
root_disk=""
image="$IMAGE_DEFAULT"
execute=0
reboot_after=0
allow_large_bios_gpt=0

usage() {
    cat >&2 <<'EOF'
Usage:
  scripts/cloud-builders/bring-up-hetzner-builder-install.sh --builder N [options]

Options:
  --hostname NAME           Installed OS hostname. Defaults from LLP 0125 inventory.
  --root-disk DEV           Disk to wipe for the OS. Defaults to the builder root disk.
  --image PATH              Hetzner installimage OS tarball.
  --execute                 Actually run installimage. Without this, print and upload only.
  --reboot                  Reboot into the installed OS after host-key capture.
  --allow-large-bios-gpt    Allow a >=2 TiB BIOS/GPT root disk install. Default refuses.
  -h, --help

This script is destructive when --execute is present. It wipes --root-disk.
The dedicated cache disk is intentionally not partitioned here; the idempotent
post-install runbook owns /var/cache/expose-build.
EOF
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --builder)
            builder="${2:-}"
            shift 2
            ;;
        --hostname)
            hostname="${2:-}"
            shift 2
            ;;
        --root-disk)
            root_disk="${2:-}"
            shift 2
            ;;
        --image)
            image="${2:-}"
            shift 2
            ;;
        --execute)
            execute=1
            shift
            ;;
        --reboot)
            reboot_after=1
            shift
            ;;
        --allow-large-bios-gpt)
            allow_large_bios_gpt=1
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
hostname="${hostname:-$(builder_default_hostname "$builder")}"
root_disk="${root_disk:-$(builder_root_disk "$builder")}"
ip="$(builder_ip "$builder")"

with_rescue_known_hosts "$builder" known_hosts
log "Builder $builder rescue key verified; target $hostname at $ip"

boot_mode="$(remote_root_ssh "$known_hosts" "$ip" 'if [ -d /sys/firmware/efi ]; then echo uefi; else echo bios; fi')"
root_disk_bytes="$(remote_root_ssh "$known_hosts" "$ip" "blockdev --getsize64 '$root_disk'")"
large_disk_threshold=$((2 * 1024 * 1024 * 1024 * 1024))
log "Detected rescue boot mode: $boot_mode; root disk bytes: $root_disk_bytes"

if [ "$boot_mode" = "bios" ] && [ "$root_disk_bytes" -ge "$large_disk_threshold" ] && [ "$allow_large_bios_gpt" -ne 1 ]; then
    die "Builder $builder is BIOS-booted with root disk $root_disk >= 2 TiB; review a GPT/bios_grub layout before installing, or rerun with --allow-large-bios-gpt"
fi

config_file="$(mktemp)"
{
    cat <<EOF
DRIVE1 $root_disk
SWRAID 0
SWRAIDLEVEL 1
BOOTLOADER grub
HOSTNAME $hostname
GOVERNOR performance
TAKE_OVER_RESCUE_SYSTEM_SSH_PUBLIC_KEYS yes

PART swap swap 32G
EOF

    if [ "$boot_mode" = "uefi" ]; then
        echo "FORCE_GPT 1"
        echo "PART /boot/efi esp 256M"
    fi

    cat <<EOF
PART /boot ext3 1024M
PART / ext4 all

IMAGE $image
EOF
} > "$config_file"

remote_config="/root/expose-installimage-$hostname.conf"
remote_root_scp "$known_hosts" "$config_file" "$ip" "$remote_config"
rm -f "$config_file"

log "Uploaded installimage config to $ip:$remote_config"
remote_root_ssh "$known_hosts" "$ip" "sed -n '1,120p' '$remote_config'"

if [ "$execute" -ne 1 ]; then
    cat >&2 <<EOF

Dry run complete. To wipe $root_disk and install $hostname:
  $0 --builder $builder --hostname $hostname --root-disk $root_disk --execute --reboot
EOF
    exit 0
fi

log "Running installimage on Builder $builder. This wipes $root_disk."
remote_root_ssh "$known_hosts" "$ip" "TERM=xterm /root/.oldroot/nfs/install/installimage -a -c '$remote_config'"

log "Capturing installed ED25519 host key from the installed root via verified rescue SSH"
remote_root_ssh "$known_hosts" "$ip" "set -euo pipefail
root_disk='$root_disk'
mountpoint=/mnt/expose-installed-root
mkdir -p \"\$mountpoint\"
root_part=\$(lsblk -b -rpno NAME,TYPE,FSTYPE,SIZE \"\$root_disk\" | awk '\$2 == \"part\" && \$3 == \"ext4\" { print \$4, \$1 }' | sort -n | tail -n 1 | awk '{ print \$2 }')
[ -n \"\$root_part\" ] || { echo 'ERROR: no ext4 root partition found on $root_disk' >&2; exit 1; }
if ! findmnt -rn \"\$mountpoint\" >/dev/null 2>&1; then
    mount -o ro \"\$root_part\" \"\$mountpoint\"
fi
pubkey=\$(sed -n '1p' \"\$mountpoint/etc/ssh/ssh_host_ed25519_key.pub\")
fingerprint=\$(ssh-keygen -lf \"\$mountpoint/etc/ssh/ssh_host_ed25519_key.pub\" -E sha256 | awk '{ print \$2 }')
printf 'INSTALLED_HOSTNAME=%s\\n' '$hostname'
printf 'INSTALLED_ROOT_PARTITION=%s\\n' \"\$root_part\"
printf 'INSTALLED_HOST_ED25519_PUBLIC_KEY=%s\\n' \"\$pubkey\"
printf 'INSTALLED_HOST_ED25519_FINGERPRINT=%s\\n' \"\$fingerprint\"
umount \"\$mountpoint\"
"

if [ "$reboot_after" -eq 1 ]; then
    log "Rebooting Builder $builder into installed OS"
    remote_root_ssh "$known_hosts" "$ip" "reboot" || true
else
    log "Install complete; Builder $builder remains in rescue until rebooted"
fi
