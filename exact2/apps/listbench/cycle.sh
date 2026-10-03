#!/bin/bash
# One build-install-measure cycle from this Mac: sync to the builder, build
# the APK there, install it on a phone under its run lock (AOT-compiled, as
# every app in the benchmark is), and run one traced fling.
#   cycle.sh <tag> [serial] [scenario]
set -e
TAG=${1:-expose-dev}; DEV=${2:-00333366J002730}; SCEN=${3:-fling}
here=$(cd "$(dirname "$0")" && pwd)
"$here/../../sync-builder.sh"
ssh -o BatchMode=yes fleet-expo-build-1000 "export PATH=\$HOME/.bun-1.4.2/bin:\$HOME/.rustup/toolchains/1.97.0-x86_64-unknown-linux-gnu/bin:\$PATH RUSTUP_TOOLCHAIN=1.97.0-x86_64-unknown-linux-gnu
  cd ~/x2/expose/exact2/apps/listbench && ./build-android.sh > ~/x2/build.log 2>&1 || { grep -E '^error|error\[' -A8 ~/x2/build.log | head -60; exit 1; }
  scp -q ../../shell/listbench/build/outputs/apk/release/listbench-release.apk charlies-mac-mini-bones-m416:bench-android/expose-easy.apk"
ssh -o BatchMode=yes fleet-bones-m4 "~/bench-android/easy-install.sh $DEV ~/bench-android/expose-easy.apk dev.exact.easybench.expose"
ssh -o BatchMode=yes fleet-expo-build-1000 "cd ~/x2/expose/exact2/apps/listbench && ./bench-expose.py run expose-easy $SCEN --device $DEV --tag $TAG 2>&1 | tail -14"
