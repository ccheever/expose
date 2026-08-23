#!/usr/bin/env bash
# Build the N-BLACK-CASE rung-7b cold-boot image through the pinned ACM-163
# lineage and the exact 2604241447 stock-module closure.
# @ref LLP 0157#7-persistence — boot_a persistence is admitted only with an
# exact-build restore artifact and an attended untethered power-on.

set -euo pipefail

BUILD_ROOT="${EXPOSE_BUILD_ROOT:-/home/ccheever/expose-build}"
STOCK_MODULE_DIR="${STOCK_MODULE_DIR:-$HOME/rung7b-nblackcase-stock-modules-2604241447}"
MODULE_SIGNING_CERTS_STATE_DIR="${MODULE_SIGNING_CERTS_STATE_DIR:-$HOME/rung6-nblack-certs-state-001}"

export OUTPUT_LABEL="${OUTPUT_LABEL:-bootimg-exactphone-n-black-case-rung7b-cold-boot-from-acm163-002}"
export EXPOSE_INIT_TAG="exactphone-n-black-case-rung7b-cold-boot-from-acm163-002"
export EXPOSE_INIT_SHA256="707a0f545ea76c048f5e23aa3306e7405477d5bc507328858d27139bb226eab4"
export EXACT_HOST_SHA256="7455988092c33fe9226223b88f8dbf01dfc03bfb1181640de56f08270dbf7236"
export PAYLOAD_RELATIVE="src/phase0/nothing-builtin-init/payload/expose-rung7b-n-black-case-cold-boot-target.rc"
export PAYLOAD_SHA256="ff098ca9ab2e428cea1c9406dd3c31c0893a02ba022ec4f1f77ed84b25ac98b9"
export INSTALLED_BUILD="2604241447"
export MODULE_ARCHIVE_BUILD="2604241447"
export ARCHIVE_INSTALLED_BUILD_RELATION="match-declared"
export STOCK_BOOT="$BUILD_ROOT/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260424-1447/image-boot/boot.img"
export STOCK_BOOT_SHA256="9fd6503e2e8fd464b76cb1ce890050be2d0f8dec725bca86fdf935dac484beb6"
export STOCK_MODULE_DIR
export REPLACE_CHANGED_STOCK_MODULES=1
export MODULE_SIGNING_CERTS_STATE_DIR

exec "$(dirname "$0")/build-nothing-phone-exact-rung5-scroll-from-acm163.sh"
