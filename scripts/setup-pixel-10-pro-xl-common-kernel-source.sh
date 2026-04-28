#!/bin/bash
# Expose OS - Pixel 10 Pro XL CP1A common-kernel source checkout
# @ref LLP 0116#m1-tensor-kernel-source-build - CP1A maps to an Android common-kernel tag, but not yet to a public mustang device manifest.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage:
  scripts/setup-pixel-10-pro-xl-common-kernel-source.sh

Initializes the public Android common-kernel checkout that matches the active
Pixel 10 Pro XL CP1A stock boot.img common-kernel commit.

Environment:
  EXPOSE_BUILD_ROOT  Defaults to $HOME/expose-build.
  CHECKOUT_DIR       Defaults to $EXPOSE_BUILD_ROOT/kernel/pixel-10-pro-xl/common-android15-6.6-2025-10-r22.
  DIST_DIR           Defaults to $CHECKOUT_DIR/out/dist-cp1a-common.
  REPO_BIN           Optional explicit path to Google's repo tool.
  SYNC_JOBS          Defaults to nproc.
  RUN_BUILD          Set to 1 to run the unmodified Kleaf common build after checkout.
  STAMP_BUILD        Set to 1 with RUN_BUILD=1 to embed CP1A SCM/build metadata.
  BUILD_NUMBER       Defaults to 14739656, the CP1A stock kernel ab build number.
  ALLOW_NON_LINUX    Set to 1 to bypass the Linux host guard for dry-run experiments.

This is only the common/GKI source side. It does not prove public Pixel 10 Pro XL
device-kernel or Tensor module source availability.
EOF
}

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
    usage
    exit 0
fi

if [ "$#" -ne 0 ]; then
    usage
    exit 1
fi

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

sha256_file() {
    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum "$1" | awk '{ print $1 }'
        return
    fi
    if command -v shasum >/dev/null 2>&1; then
        shasum -a 256 "$1" | awk '{ print $1 }'
        return
    fi
    return 1
}

append_dist_summary() {
    local key_file
    local key_label
    local key_pair

    if [ ! -d "$DIST_DIR" ]; then
        return
    fi

    {
        echo "dist_file_count=$(find "$DIST_DIR" -maxdepth 1 -type f | wc -l | tr -d ' ')"
        if [ -f "$DIST_DIR/gki-info.txt" ]; then
            awk -F= '$1 == "kernel_release" { print "dist_kernel_release="$2 }' "$DIST_DIR/gki-info.txt"
        fi
        for key_pair in Image:image Image.lz4:image_lz4 boot.img:boot_img vmlinux:vmlinux gki-info.txt:gki_info; do
            key_file="${key_pair%%:*}"
            key_label="${key_pair#*:}"
            if [ -f "$DIST_DIR/$key_file" ]; then
                echo "dist_${key_label}_size=$(wc -c <"$DIST_DIR/$key_file" | tr -d ' ')"
                if key_sha="$(sha256_file "$DIST_DIR/$key_file" 2>/dev/null)"; then
                    echo "dist_${key_label}_sha256=$key_sha"
                fi
            fi
        done
    } >>"$SUMMARY_FILE"
}

resolve_repo_bin() {
    if [ -n "${REPO_BIN:-}" ]; then
        if [ ! -x "$REPO_BIN" ]; then
            echo "ERROR: REPO_BIN is not executable: $REPO_BIN" >&2
            exit 1
        fi
        printf '%s\n' "$REPO_BIN"
        return
    fi

    if command -v repo >/dev/null 2>&1; then
        command -v repo
        return
    fi

    local repo_path="$EXPOSE_BUILD_ROOT/tools/repo"
    mkdir -p "$(dirname "$repo_path")"
    echo "repo tool not found in PATH; downloading to $repo_path" >&2
    curl -L --fail --show-error --silent \
        https://storage.googleapis.com/git-repo-downloads/repo \
        -o "$repo_path"
    chmod +x "$repo_path"
    printf '%s\n' "$repo_path"
}

if [ "$(uname -s)" != "Linux" ] && [ "${ALLOW_NON_LINUX:-0}" != "1" ]; then
    echo "ERROR: This setup is intended for the Linux build machine." >&2
    echo "Set ALLOW_NON_LINUX=1 only for dry-run/source-control checks." >&2
    exit 1
fi

require_command curl
require_command git

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
MANIFEST_URL="${MANIFEST_URL:-https://android.googlesource.com/kernel/manifest}"
MANIFEST_BRANCH="${MANIFEST_BRANCH:-common-android15-6.6-2025-10}"
COMMON_REPO_URL="${COMMON_REPO_URL:-https://android.googlesource.com/kernel/common}"
COMMON_TAG="${COMMON_TAG:-android15-6.6-2025-10_r22}"
COMMON_COMMIT="${COMMON_COMMIT:-6eb5b2a8c46b6393ccde67a51f2e2f56277791c6}"
CHECKOUT_DIR="${CHECKOUT_DIR:-$EXPOSE_BUILD_ROOT/kernel/pixel-10-pro-xl/common-android15-6.6-2025-10-r22}"
SYNC_JOBS="${SYNC_JOBS:-$(nproc 2>/dev/null || echo 4)}"
RUN_BUILD="${RUN_BUILD:-0}"
STAMP_BUILD="${STAMP_BUILD:-0}"
BUILD_NUMBER="${BUILD_NUMBER:-14739656}"
if [ -z "${DIST_DIR:-}" ]; then
    if [ "$STAMP_BUILD" = "1" ]; then
        DIST_DIR="$CHECKOUT_DIR/out/dist-cp1a-common-stamped-ab$BUILD_NUMBER"
    else
        DIST_DIR="$CHECKOUT_DIR/out/dist-cp1a-common"
    fi
fi
SUMMARY_FILE="$CHECKOUT_DIR/expose-cp1a-common-kernel-source-summary.txt"
PINNED_MANIFEST_FILE="$CHECKOUT_DIR/expose-cp1a-common-kernel-manifest-pinned.xml"
if [ "$STAMP_BUILD" = "1" ]; then
    BUILD_LOG="$CHECKOUT_DIR/expose-cp1a-common-kernel-stamped-build.log"
else
    BUILD_LOG="$CHECKOUT_DIR/expose-cp1a-common-kernel-build.log"
fi

REPO_TOOL="$(resolve_repo_bin)"
export PATH="$(dirname "$REPO_TOOL"):$PATH"

mkdir -p "$CHECKOUT_DIR"
cd "$CHECKOUT_DIR"

echo "Initializing Android common-kernel manifest:"
echo "  checkout: $CHECKOUT_DIR"
echo "  manifest: $MANIFEST_URL"
echo "  branch:   $MANIFEST_BRANCH"
"$REPO_TOOL" init -u "$MANIFEST_URL" -b "$MANIFEST_BRANCH"

echo "Syncing Android common-kernel checkout with $SYNC_JOBS jobs"
"$REPO_TOOL" sync -c -j"$SYNC_JOBS"

echo "Pinning kernel/common to CP1A common-kernel tag:"
echo "  tag:    $COMMON_TAG"
echo "  commit: $COMMON_COMMIT"
git -C common fetch "$COMMON_REPO_URL" "refs/tags/$COMMON_TAG:refs/tags/$COMMON_TAG"
ACTUAL_COMMON_COMMIT="$(git -C common rev-parse "$COMMON_TAG^{commit}")"
if [ "$ACTUAL_COMMON_COMMIT" != "$COMMON_COMMIT" ]; then
    echo "ERROR: $COMMON_TAG resolved to unexpected commit." >&2
    echo "Expected: $COMMON_COMMIT" >&2
    echo "Actual:   $ACTUAL_COMMON_COMMIT" >&2
    exit 1
fi
git -C common checkout --detach "$COMMON_COMMIT"

"$REPO_TOOL" manifest -r >"$PINNED_MANIFEST_FILE" || true

{
    echo "timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
    echo "checkout_dir=$CHECKOUT_DIR"
    echo "manifest_url=$MANIFEST_URL"
    echo "manifest_branch=$MANIFEST_BRANCH"
    echo "common_repo_url=$COMMON_REPO_URL"
    echo "common_tag=$COMMON_TAG"
    echo "common_commit=$COMMON_COMMIT"
    echo "common_head=$(git -C common rev-parse HEAD)"
    echo "dist_dir=$DIST_DIR"
    echo "stamp_build=$STAMP_BUILD"
    if [ "$STAMP_BUILD" = "1" ]; then
        echo "build_number=$BUILD_NUMBER"
    fi
    echo "repo_bin=$REPO_TOOL"
    if repo_sha="$(sha256_file "$REPO_TOOL" 2>/dev/null)"; then
        echo "repo_bin_sha256=$repo_sha"
    fi
    echo "pinned_manifest=$PINNED_MANIFEST_FILE"
    if [ "$STAMP_BUILD" = "1" ]; then
        echo "suggested_build_command=BUILD_NUMBER=$BUILD_NUMBER tools/bazel run --config=stamp //common:kernel_aarch64_dist -- --destdir=$DIST_DIR"
    else
        echo "suggested_build_command=tools/bazel run //common:kernel_aarch64_dist -- --destdir=$DIST_DIR"
    fi
} >"$SUMMARY_FILE"

if [ "$RUN_BUILD" = "1" ]; then
    mkdir -p "$DIST_DIR"
    if [ "$STAMP_BUILD" = "1" ]; then
        echo "Running stamped Kleaf common-kernel build with BUILD_NUMBER=$BUILD_NUMBER"
        BUILD_NUMBER="$BUILD_NUMBER" tools/bazel run --config=stamp //common:kernel_aarch64_dist -- --destdir="$DIST_DIR" 2>&1 | tee "$BUILD_LOG"
    else
        echo "Running unmodified Kleaf common-kernel build"
        tools/bazel run //common:kernel_aarch64_dist -- --destdir="$DIST_DIR" 2>&1 | tee "$BUILD_LOG"
    fi
    find "$DIST_DIR" -maxdepth 1 -type f | sort >"$CHECKOUT_DIR/expose-cp1a-common-kernel-dist-files.txt"
    append_dist_summary
else
    cat <<EOF
Checkout prepared. To run the unmodified common-kernel build:

  cd "$CHECKOUT_DIR"
  tools/bazel run //common:kernel_aarch64_dist -- --destdir="$DIST_DIR"

Or rerun this script with RUN_BUILD=1.

To embed the CP1A stock SCM/build metadata, rerun with:

  RUN_BUILD=1 STAMP_BUILD=1 "$0"
EOF
fi

echo "Summary: $SUMMARY_FILE"
