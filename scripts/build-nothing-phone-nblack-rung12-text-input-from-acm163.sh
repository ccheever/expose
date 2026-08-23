#!/usr/bin/env bash
# Build the N-BLACK rung-12 image through the pinned ACM-163 lineage.
# @ref LLP 0157#12-on-screen-keyboard — one controlled Exact text field and
# Expose-owned touch keyboard, including insertion, deletion, and caret state.

set -euo pipefail

BUILD_ROOT="${EXPOSE_BUILD_ROOT:-/home/ccheever/expose-build}"
STOCK_MODULE_DIR="${STOCK_MODULE_DIR:-$BUILD_ROOT/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/unpacked/_peek_vendor/lib/modules}"
MODULE_SIGNING_CERTS_STATE_DIR="${MODULE_SIGNING_CERTS_STATE_DIR:-/home/ccheever/rung6-nblack-certs-state-001}"

export OUTPUT_LABEL="${OUTPUT_LABEL:-bootimg-exactphone-n-black-rung12-text-input-from-acm163-001}"
export EXPOSE_INIT_TAG="exactphone-n-black-rung12-text-input-from-acm163-001"
export EXPOSE_INIT_SHA256="95788dde36da99323e91f48632d2f209a52063dbea539bb5a8299d1bc0e6b2c8"
export EXACT_COMMIT="5d07c1376015d40239691c46eb6b95c51fa0c0a1"
export EXACT_BRANCH="detached-n-black-rung12-text-input"
export EXACT_LINEAGE="fc8775a9a5+5d07c13760"
export EXACT_SOURCE_WORKTREE="/home/ccheever/expose-build/rung12-linux-check/exact"
export EXACT_HOST_SHA256="a601f3c4cfefd6ade8a19abb6d4436bb7e5f1133162c881108dd99f00a161925"
export EXPOSE_TOOL_SHA256="a19562f8013a6efe8a6a677c3fefd9853183abb58465a98b0e8011b216dd7a03"
export PAYLOAD_RELATIVE="src/phase0/nothing-builtin-init/payload/expose-rung12-n-black-text-input-target.rc"
export PAYLOAD_SHA256="bf7db2d616548900f17570494b0e395040635f9c11236e1bf06222ce0dea0dfb"
export INTEGRATION_DELTA="artifact-tag,run-target:text-input,controlled-text-field,touch-keyboard,stage0-control-seconds:180-to-420,stage0-dwell-seconds:180-to-10"
export INSTALLED_BUILD="2603231635"
export MODULE_ARCHIVE_BUILD="2603231635"
export ARCHIVE_INSTALLED_BUILD_RELATION="match-declared"
export STOCK_MODULE_DIR
export MODULE_SIGNING_CERTS_STATE_DIR

exec "$(dirname "$0")/build-nothing-phone-exact-rung5-scroll-from-acm163.sh"
