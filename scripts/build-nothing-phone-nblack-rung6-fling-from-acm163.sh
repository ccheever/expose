#!/usr/bin/env bash
# Build the N-BLACK rung-6 image through the pinned ACM-163 lineage.
# @ref LLP 0157#6-fling-physics — 40-row fling A/B on exact-build N-BLACK modules.

set -euo pipefail

BUILD_ROOT="${EXPOSE_BUILD_ROOT:-/home/ccheever/expose-build}"
STOCK_MODULE_DIR="${STOCK_MODULE_DIR:-$BUILD_ROOT/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/unpacked/_peek_vendor/lib/modules}"
MODULE_SIGNING_CERTS_STATE_DIR="${MODULE_SIGNING_CERTS_STATE_DIR:-$BUILD_ROOT/rung4-pins/certs-state/certs}"

export OUTPUT_LABEL="${OUTPUT_LABEL:-bootimg-exactphone-n-black-rung6-fling-from-acm163-001}"
export EXPOSE_INIT_TAG="exactphone-n-black-rung6-fling-from-acm163-001"
export EXPOSE_INIT_SHA256="22ddc4ad03012b7703dbd6a38ad51d6d991423fee15f097e77ca53ec71a845c8"
export EXACT_HOST_SHA256="7455988092c33fe9226223b88f8dbf01dfc03bfb1181640de56f08270dbf7236"
export PAYLOAD_RELATIVE="src/phase0/nothing-builtin-init/payload/expose-rung6-n-black-fling-target.rc"
export PAYLOAD_SHA256="08ed0585f9d0970764baf8b18e4c11b5d5ff08203e4bf8e13dbbb77674098ea0"
export INSTALLED_BUILD="2603231635"
export MODULE_ARCHIVE_BUILD="2603231635"
export ARCHIVE_INSTALLED_BUILD_RELATION="match-declared"
export STOCK_MODULE_DIR
export MODULE_SIGNING_CERTS_STATE_DIR

exec "$(dirname "$0")/build-nothing-phone-exact-rung5-scroll-from-acm163.sh"
