#!/bin/bash
# Expose OS - build a host-side Nothing D6 metadata rootfs staging bundle.
# @ref LLP 0120#s1-storage-rootfs-and-persistence — D6 persistence is rootfs/file survival, not permanent boot-image installation.
# @ref docs/nothing-rootfs-target-decision.md#conflict-with-existing-metadata-writers — D6 owns /expose-metadata/d6 and must not collide with /expose-metadata/aconfig evidence.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage:
  scripts/build-nothing-d6-metadata-rootfs-bundle.sh

Builds a non-destructive host-side staging bundle for the Nothing D6 metadata
rootfs. It does not write to a phone. The produced payload tree is intended to
be copied under /expose-metadata/d6 by a later, explicitly approved S1b run.

Optional environment:
  EXPOSE_BUILD_ROOT       Defaults to $HOME/expose-build.
  BUSYBOX_BIN             Statically linked BusyBox to stage.
  OUTPUT_DIR              Output bundle directory.
  METADATA_BUDGET_BYTES   Size guard. Defaults to 16777216 (25% of Clear's
                          64 MiB metadata partition).
  BUNDLE_LABEL            Marker label. Defaults to nothing-d6-metadata-rootfs.
EOF
}

if [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ]; then
    usage
    exit 0
fi
if [ "$#" -ne 0 ]; then
    usage
    exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
REPO_COMMIT="$(git -C "$REPO_ROOT" rev-parse HEAD 2>/dev/null || printf unknown)"
REPO_DIRTY="$(git -C "$REPO_ROOT" diff --quiet --ignore-submodules HEAD -- 2>/dev/null && printf no || printf yes)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
BUNDLE_LABEL="${BUNDLE_LABEL:-nothing-d6-metadata-rootfs}"
OUTPUT_DIR="${OUTPUT_DIR:-$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/d6-rootfs-bundles/$STAMP-$BUNDLE_LABEL}"
METADATA_BUDGET_BYTES="${METADATA_BUDGET_BYTES:-16777216}"

DEFAULT_BUSYBOX="$EXPOSE_BUILD_ROOT/ramdisk-probes/bootimg-m6-ramdisk-marker-001/root/bin/busybox"
if [ -z "${BUSYBOX_BIN:-}" ]; then
    if [ -f "$DEFAULT_BUSYBOX" ]; then
        BUSYBOX_BIN="$DEFAULT_BUSYBOX"
    else
        BUSYBOX_BIN="$EXPOSE_BUILD_ROOT/busybox/busybox"
    fi
fi

require_file() {
    if [ ! -f "$1" ]; then
        echo "ERROR: Required file not found: $1" >&2
        exit 1
    fi
}

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

sha256_file() {
    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum "$1" | awk '{ print $1 }'
    else
        shasum -a 256 "$1" | awk '{ print $1 }'
    fi
}

file_size() {
    if stat -c %s "$1" >/dev/null 2>&1; then
        stat -c %s "$1"
    else
        stat -f %z "$1"
    fi
}

payload_size() {
    find "$1" -type f -print0 |
        xargs -0 wc -c |
        awk '$2 == "total" { total = $1 } $2 != "total" { sum += $1 } END { print total ? total : sum + 0 }'
}

require_command awk
require_command find
require_command tar
require_file "$BUSYBOX_BIN"

if [ -e "$OUTPUT_DIR" ]; then
    echo "ERROR: Output directory already exists: $OUTPUT_DIR" >&2
    exit 1
fi

PAYLOAD_DIR="$OUTPUT_DIR/payload"
D6_DIR="$PAYLOAD_DIR/d6"

mkdir -p "$D6_DIR/bin" "$D6_DIR/evidence"

install -m 0755 "$BUSYBOX_BIN" "$D6_DIR/bin/busybox"

cat >"$D6_DIR/init" <<'EOF'
#!/expose-metadata/d6/bin/busybox sh
export PATH=/expose-metadata/d6/bin:/bin:/sbin:/usr/bin:/usr/sbin

echo "Expose D6 metadata rootfs init"
echo "marker:"
cat /expose-metadata/d6/marker.txt 2>/dev/null || true
exec /expose-metadata/d6/bin/busybox sh
EOF
chmod 0755 "$D6_DIR/init"

BUSYBOX_SHA256="$(sha256_file "$BUSYBOX_BIN")"
BUSYBOX_SIZE="$(file_size "$BUSYBOX_BIN")"

cat >"$D6_DIR/marker.txt" <<EOF
label=$BUNDLE_LABEL
created_utc=$STAMP
target=/expose-metadata/d6
busybox_sha256=$BUSYBOX_SHA256
busybox_size=$BUSYBOX_SIZE
source_ref=working-tree
source_commit=$REPO_COMMIT
source_dirty=$REPO_DIRTY
docs=docs/nothing-rootfs-target-decision.md
EOF

cat >"$D6_DIR/evidence/README.txt" <<'EOF'
This directory is reserved for D6 run evidence written from the Expose shell.
It intentionally lives under /expose-metadata/d6/evidence rather than
/expose-metadata/aconfig so it does not collide with stage0 probe artifacts.
EOF

PAYLOAD_BYTES="$(payload_size "$PAYLOAD_DIR")"
if [ "$PAYLOAD_BYTES" -gt "$METADATA_BUDGET_BYTES" ]; then
    echo "ERROR: Payload size $PAYLOAD_BYTES exceeds budget $METADATA_BUDGET_BYTES." >&2
    exit 1
fi

{
    echo "label=$BUNDLE_LABEL"
    echo "created_utc=$STAMP"
    echo "repo_root=$REPO_ROOT"
    echo "repo_commit=$REPO_COMMIT"
    echo "repo_dirty=$REPO_DIRTY"
    echo "output_dir=$OUTPUT_DIR"
    echo "payload_dir=$PAYLOAD_DIR"
    echo "target_dir=/expose-metadata/d6"
    echo "metadata_budget_bytes=$METADATA_BUDGET_BYTES"
    echo "payload_bytes=$PAYLOAD_BYTES"
    echo "busybox_bin=$BUSYBOX_BIN"
    echo "busybox_sha256=$BUSYBOX_SHA256"
    echo "busybox_size=$BUSYBOX_SIZE"
} >"$OUTPUT_DIR/manifest.txt"

(
    cd "$PAYLOAD_DIR"
    find . -type f | sort | while IFS= read -r path; do
        rel="${path#./}"
        printf '%s  %s\n' "$(sha256_file "$rel")" "$rel"
    done
) >"$OUTPUT_DIR/SHA256SUMS"

tar -C "$PAYLOAD_DIR" -cf "$OUTPUT_DIR/$BUNDLE_LABEL.tar" d6
printf '%s  %s\n' "$(sha256_file "$OUTPUT_DIR/$BUNDLE_LABEL.tar")" "$BUNDLE_LABEL.tar" >>"$OUTPUT_DIR/SHA256SUMS"

cat "$OUTPUT_DIR/manifest.txt"
