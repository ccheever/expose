#!/usr/bin/env bash
# Build the N-BLACK rung-6 image through the pinned ACM-163 lineage.
# @ref LLP 0157#6-fling-physics — 40-row fling A/B on exact-build N-BLACK modules.

set -euo pipefail

BUILD_ROOT="${EXPOSE_BUILD_ROOT:-/home/ccheever/expose-build}"
STOCK_MODULE_DIR="${STOCK_MODULE_DIR:-$BUILD_ROOT/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/unpacked/_peek_vendor/lib/modules}"
MODULE_SIGNING_CERTS_STATE_DIR="${MODULE_SIGNING_CERTS_STATE_DIR:-/home/ccheever/rung6-nblack-certs-state-001}"

export OUTPUT_LABEL="${OUTPUT_LABEL:-bootimg-exactphone-n-black-rung6-fling-from-acm163-006}"
export EXPOSE_INIT_TAG="exactphone-n-black-rung6-fling-from-acm163-006"
export EXPOSE_INIT_SHA256="a9154b52cb3e2011da5290dfe61c785ac9f1ef67843046f0e6a3744b62ab399e"
export EXACT_COMMIT="5d07c1376015d40239691c46eb6b95c51fa0c0a1"
export EXACT_BRANCH="detached-n-black-rung12-text-input"
export EXACT_LINEAGE="fc8775a9a5+5d07c13760"
export EXACT_SOURCE_WORKTREE="/home/ccheever/expose-build/rung12-linux-check/exact"
export EXACT_HOST_SHA256="57c56767cb4f6c9ad49919102e0dddfd5d121e85c98d930e2d8e1fc19d13a823"
export EXPOSE_TOOL_SHA256="a19562f8013a6efe8a6a677c3fefd9853183abb58465a98b0e8011b216dd7a03"
export PAYLOAD_RELATIVE="src/phase0/nothing-builtin-init/payload/expose-rung6-n-black-fling-target.rc"
export PAYLOAD_SHA256="08ed0585f9d0970764baf8b18e4c11b5d5ff08203e4bf8e13dbbb77674098ea0"
export INSTALLED_BUILD="2603231635"
export MODULE_ARCHIVE_BUILD="2603231635"
export ARCHIVE_INSTALLED_BUILD_RELATION="match-declared"
export INTEGRATION_DELTA="artifact-tag,run-target:direct-scroll,static-aarch64-host,lossless-letterbox-pointer-capture,40-row-semantic-node-bound,direct-scroll-padding-range,pre-present-up-release-velocity,stage0-control-seconds:180-to-420,stage0-dwell-seconds:180-to-10"
export STOCK_MODULE_DIR
export MODULE_SIGNING_CERTS_STATE_DIR

exec "$(dirname "$0")/build-nothing-phone-exact-rung5-scroll-from-acm163.sh"
