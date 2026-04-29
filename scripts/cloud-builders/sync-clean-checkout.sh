#!/usr/bin/env bash
# Sync a clean repo checkout to the Hetzner builders using a local git bundle.
# @ref LLP 0125#canonical-smoke-test-manifest - clean smoke trees must not depend on builder GitHub credentials

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/cloud-builders/common.sh
. "$SCRIPT_DIR/common.sh"

usage() {
    cat >&2 <<'EOF'
Usage:
  scripts/cloud-builders/sync-clean-checkout.sh [options] [builder...]

Options:
  --all                    Sync builders 1 2 3. This is the default.
  --ref REF                Local git ref to bundle. Defaults to HEAD.
  --path PATH              Remote checkout path. Defaults to
                           /home/ccheever/projects/expose-clean-main.
  --host-mode MODE         tailscale or public. Defaults to tailscale.
  -h, --help               Show this help.

Builder defaults: 1 2 3.

The script intentionally uses a local git bundle instead of asking the builders
to clone from GitHub. The builders do not need private GitHub credentials for
routine clean smoke-test checkouts.
EOF
}

ref="HEAD"
clean_path="/home/ccheever/projects/expose-clean-main"
host_mode="tailscale"
builders=()

while [ "$#" -gt 0 ]; do
    case "$1" in
        --all)
            builders=(1 2 3)
            shift
            ;;
        --ref)
            ref="${2:-}"
            shift 2
            ;;
        --path)
            clean_path="${2:-}"
            shift 2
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

case "$clean_path" in
    /home/ccheever/projects/*) ;;
    *) die "--path must live under /home/ccheever/projects" ;;
esac

if [ "${#builders[@]}" -eq 0 ]; then
    builders=(1 2 3)
fi

require_cmd git
require_cmd scp
require_cmd ssh

commit="$(git -C "$REPO_ROOT" rev-parse "$ref")"
short_commit="$(git -C "$REPO_ROOT" rev-parse --short "$commit")"
tmpdir="$(mktemp -d)"
bundle="$tmpdir/expose-clean-$short_commit.bundle"
remote_bundle="/tmp/expose-clean-$short_commit.bundle"
bundle_ref="refs/codex-bundles/expose-clean-$short_commit"

cleanup() {
    git -C "$REPO_ROOT" update-ref -d "$bundle_ref" >/dev/null 2>&1 || true
    rm -rf "$tmpdir"
}
trap cleanup EXIT

log "Creating bundle for $commit"
git -C "$REPO_ROOT" update-ref "$bundle_ref" "$commit"
git -C "$REPO_ROOT" bundle create "$bundle" "$bundle_ref" >/dev/null
git -C "$REPO_ROOT" bundle verify "$bundle" >/dev/null

for builder in "${builders[@]}"; do
    case "$builder" in
        1|2|3) ;;
        *) die "unknown builder: $builder" ;;
    esac

    if [ "$host_mode" = "tailscale" ]; then
        host="$(builder_tailscale_hostname "$builder")"
    else
        host="$(builder_ip "$builder")"
    fi

    known_hosts="$REPO_ROOT/.cache/cloud-builders/known_hosts-builder$builder"
    write_installed_known_hosts "$builder" "$known_hosts"

    log "Syncing clean checkout to Builder $builder ($host)"
    scp $(ssh_common_opts "$known_hosts") "$bundle" "ccheever@$host:$remote_bundle" >/dev/null
    ssh $(ssh_common_opts "$known_hosts") "ccheever@$host" \
        "CLEAN_PATH=$(printf '%q' "$clean_path") COMMIT=$commit BUNDLE_PATH=$remote_bundle bash -s" <<'REMOTE'
set -euo pipefail

mkdir -p "$(dirname "$CLEAN_PATH")"
if [ ! -d "$CLEAN_PATH/.git" ]; then
    rm -rf "$CLEAN_PATH"
    git clone "$BUNDLE_PATH" "$CLEAN_PATH" >/dev/null
else
    git -C "$CLEAN_PATH" fetch "$BUNDLE_PATH" "$COMMIT" >/dev/null
fi

git -C "$CLEAN_PATH" checkout --detach "$COMMIT" >/dev/null
git -C "$CLEAN_PATH" reset --hard "$COMMIT" >/dev/null
git -C "$CLEAN_PATH" clean -fdx >/dev/null
rm -f "$BUNDLE_PATH"

printf 'commit='
git -C "$CLEAN_PATH" rev-parse HEAD
printf 'dirty_count='
git -C "$CLEAN_PATH" status --short | wc -l | tr -d ' '
printf '\n'
REMOTE
done
