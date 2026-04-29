#!/usr/bin/env bash
# Stage the canonical Nothing clang prebuilt on provisioned Hetzner builders.
# @ref LLP 0125#canonical-smoke-test-manifest - cloud builders need the exact Nothing clang input.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/cloud-builders/common.sh
. "$SCRIPT_DIR/common.sh"

CLANG_COMMIT="${CLANG_COMMIT:-42d100b025eb5f4a41781348016c148e9e912cf9}"
CLANG_BUILD_ID="${CLANG_BUILD_ID:-11368308}"
CLANG_BASENAME="${CLANG_BASENAME:-clang-r510928}"
CLANG_PARENT="${CLANG_PARENT:-/home/ccheever/expose-build/prebuilts/clang/host/linux-x86/clang-prebuilts-11368308}"
CLANG_TARGET="$CLANG_PARENT/$CLANG_BASENAME"
CLANG_URL="${CLANG_URL:-https://android.googlesource.com/platform/prebuilts/clang/host/linux-x86/+archive/$CLANG_COMMIT/$CLANG_BASENAME.tar.gz}"

usage() {
    cat >&2 <<'EOF'
Usage:
  scripts/cloud-builders/stage-nothing-clang-prebuilt.sh [builder...]

Defaults to the currently provisioned builders: 1 3.

Environment overrides:
  CLANG_COMMIT      AOSP prebuilts/clang commit. Defaults to LLP 0114's stock clang commit.
  CLANG_BUILD_ID    Expected Android clang build ID. Defaults to 11368308.
  CLANG_BASENAME    Expected prebuilt directory. Defaults to clang-r510928.
  CLANG_PARENT      Parent directory for canonical cloud-builder path.
  CLANG_URL         Archive URL to fetch on each builder.

The script downloads from android.googlesource.com directly on each builder,
verifies the staged clang version, then atomically installs the directory.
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
    builders=(1 3)
fi

remote_program='
set -euo pipefail

target="$1"
parent="$2"
basename="$3"
url="$4"
commit="$5"
build_id="$6"

check_clang() {
    local path="$1"
    [ -x "$path/bin/clang" ] || return 1
    "$path/bin/clang" --version | grep -q "Android ($build_id" || return 1
    "$path/bin/clang" --version | grep -q "$basename" || return 1
}

if check_clang "$target"; then
    echo "already-staged target=$target"
    "$target/bin/clang" --version | sed -n "1,3p"
    exit 0
fi

mkdir -p "$parent"
tmp="$(mktemp -d "$parent/.stage-$basename.XXXXXX")"
cleanup() {
    rm -rf "$tmp"
}
trap cleanup EXIT

echo "downloading url=$url"
curl -fL --retry 5 --retry-delay 2 --connect-timeout 20 "$url" | tar -xzf - -C "$tmp"

check_clang "$tmp"
count="$(find "$tmp" -type f | wc -l)"
size="$(du -sh "$tmp" | awk "{print \$1}")"

cat > "$tmp/EXPOSE_PREBUILT_PROVENANCE.txt" <<EOF
source_repo=https://android.googlesource.com/platform/prebuilts/clang/host/linux-x86
source_commit=$commit
source_archive=$url
expected_build_id=$build_id
expected_directory=$basename
staged_at_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)
file_count_before_provenance=$count
size_before_provenance=$size
EOF

install_name="$parent/.install-$basename.$$"
rm -rf "$install_name"
mv "$tmp" "$install_name"
trap - EXIT

if [ -e "$target" ]; then
    backup="$parent/.previous-$basename-$(date -u +%Y%m%dT%H%M%SZ)"
    mv "$target" "$backup"
fi
mv "$install_name" "$target"

echo "staged target=$target"
"$target/bin/clang" --version | sed -n "1,3p"
du -sh "$target"
find "$target" -type f | wc -l
'

for builder in "${builders[@]}"; do
    host="$(builder_ip "$builder")"
    known_hosts="$REPO_ROOT/.cache/cloud-builders/known_hosts-builder$builder"
    [ -f "$known_hosts" ] || die "installed known_hosts file not found: $known_hosts"

    log "Staging Nothing clang prebuilt on Builder $builder ($host)"
    ssh $(ssh_common_opts "$known_hosts") "ccheever@$host" \
        "bash -s -- '$CLANG_TARGET' '$CLANG_PARENT' '$CLANG_BASENAME' '$CLANG_URL' '$CLANG_COMMIT' '$CLANG_BUILD_ID'" \
        <<<"$remote_program"
done
