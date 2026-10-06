#!/usr/bin/env bash
# Pinned boot_a flash for a phone that is ALREADY in bootloader fastboot.
# usage: flash-from-fastboot.sh <serial> <image> <sha256> [--dry-run]
# Writes only boot_a; leaves the phone in fastboot for a physical power cycle.
set -euo pipefail
SERIAL=$1; IMAGE=$2; SHA=$3; DRY=${4:-}
FASTBOOT=${FASTBOOT:-$(command -v fastboot || echo "$HOME/Library/Android/sdk/platform-tools/fastboot")}
die() { echo "ERROR: $*" >&2; exit 1; }
sha_of() { if command -v sha256sum >/dev/null; then sha256sum "$1" | cut -d' ' -f1; else shasum -a 256 "$1" | cut -d' ' -f1; fi; }
[ -f "$IMAGE" ] || die "missing image $IMAGE"
size=$(wc -c < "$IMAGE" | tr -d ' ')
[ "$size" = 100663296 ] || die "image size $size != 100663296"
got=$(sha_of "$IMAGE"); [ "$got" = "$SHA" ] || die "sha mismatch: $got"
"$FASTBOOT" devices | awk '{print $1}' | grep -qx "$SERIAL" || die "$SERIAL not in fastboot"
var() { "$FASTBOOT" -s "$SERIAL" getvar "$1" 2>&1 | awk -F': ' -v k="$1" '$1==k {print $2; exit}' | tr -d '\r '; }
[ "$(var product)" = FroggerPro ] || die "product mismatch"
[ "$(var current-slot)" = a ] || die "slot not a"
[ "$(var unlocked)" = yes ] || die "not unlocked"
[ "$(var partition-size:boot_a)" = 0x6000000 ] || die "boot_a size mismatch"
echo "checks=passed serial=$SERIAL sha=$SHA"
[ "$DRY" = --dry-run ] && { echo "dry-run: would run fastboot -s $SERIAL flash boot_a $IMAGE"; exit 0; }
"$FASTBOOT" -s "$SERIAL" flash boot_a "$IMAGE"
echo "candidate_flash=passed device_state=fastboot-awaiting-physical-power-off"
