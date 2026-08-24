#!/usr/bin/env bash
# Build the N-BLACK-CASE rung-7b cold-boot image through the pinned ACM-163
# lineage and the exact 2604241447 stock-module closure.
# @ref LLP 0157#7-cold-boot-and-persistent-rootfs — boot_a persistence is admitted only with an
# exact-build restore artifact and an attended untethered power-on.

set -euo pipefail

BUILD_ROOT="${EXPOSE_BUILD_ROOT:-/home/ccheever/expose-build}"
STOCK_MODULE_DIR="${STOCK_MODULE_DIR:-$HOME/rung7b-nblackcase-stock-modules-2604241447}"
MODULE_SIGNING_CERTS_STATE_DIR="${MODULE_SIGNING_CERTS_STATE_DIR:-$HOME/rung6-nblack-certs-state-001}"

# Candidate 012 changes only the static host gate. Reuse candidate 011's pinned
# init bytes/tag so the kernel rebuild has a one-instruction userspace delta.
export OUTPUT_LABEL="${OUTPUT_LABEL:-bootimg-exactphone-n-black-case-rung7b-cold-boot-from-acm163-012}"
export EXPOSE_INIT_TAG="exactphone-n-black-case-rung7b-cold-boot-from-acm163-011"
export EXPOSE_INIT_SHA256="b1bfca815bd13481c464cd66d9162e8316bae677a0afb22e5471f0b9da7ed0b8"
export EXACT_COMMIT="5d07c1376015d40239691c46eb6b95c51fa0c0a1"
export EXACT_BRANCH="detached-n-black-rung12-text-input"
export EXACT_LINEAGE="fc8775a9a5+5d07c13760"
export EXACT_SOURCE_WORKTREE="/home/ccheever/expose-build/rung12-linux-check/exact"
export EXACT_HOST_SHA256="481942b60afe22faa08e554657e9beaf69c52de8f775c43d32c51529adb0a262"
export EXPOSE_TOOL_SHA256="a19562f8013a6efe8a6a677c3fefd9853183abb58465a98b0e8011b216dd7a03"
export PAYLOAD_RELATIVE="src/phase0/nothing-builtin-init/payload/expose-rung7b-n-black-case-cold-boot-target.rc"
export PAYLOAD_SHA256="ff098ca9ab2e428cea1c9406dd3c31c0893a02ba022ec4f1f77ed84b25ac98b9"
export INSTALLED_BUILD="2604241447"
export MODULE_ARCHIVE_BUILD="2604241447"
export ARCHIVE_INSTALLED_BUILD_RELATION="match-declared"
export INTEGRATION_DELTA="artifact-tag,run-target:direct-scroll,static-aarch64-host,exact-260424-module-closure,pmsg-post-modules,no-explicit-ramoops,done-branch-nop"
export STOCK_BOOT="$BUILD_ROOT/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260424-1447/image-boot/boot.img"
export STOCK_BOOT_SHA256="9fd6503e2e8fd464b76cb1ce890050be2d0f8dec725bca86fdf935dac484beb6"
export STOCK_MODULE_DIR
export REPLACE_CHANGED_STOCK_MODULES=1
export EXPOSE_RAMOOPS_CMDLINE=0
export EXPOSE_INIT_SOURCE_PATCH="$(git -C "$(dirname "$0")" rev-parse --show-toplevel)/scripts/init-patches/n-black-case-rung7b-pmsg-post-modules.patch"
export EXPOSE_INIT_SOURCE_PATCH_SHA256="46793ae4cc080fcf619e25fc547dde5603c86388bcddb34922d441e6eebd94f7"
export MODULE_SIGNING_CERTS_STATE_DIR

exec "$(dirname "$0")/build-nothing-phone-exact-rung5-scroll-from-acm163.sh"
