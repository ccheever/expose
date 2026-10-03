#!/bin/bash
# One build-install-measure cycle for the heavy list (see ../listbench/cycle.sh).
#   cycle.sh <tag> [serial] [scenario] [--live]
set -e
TAG=${1:-expose-heavy-dev}; DEV=${2:-00333366J002730}; SCEN=${3:-fling}; LIVE=${4:-}
here=$(cd "$(dirname "$0")" && pwd)
"$here/../../sync-builder.sh"
ssh -o BatchMode=yes fleet-expo-build-1000 "export PATH=\$HOME/.bun-1.4.2/bin:\$HOME/.rustup/toolchains/1.97.0-x86_64-unknown-linux-gnu/bin:\$PATH RUSTUP_TOOLCHAIN=1.97.0-x86_64-unknown-linux-gnu
  cd ~/x2/expose/exact2/apps/heavybench && ./build-android.sh > ~/x2/build-heavy.log 2>&1 || { grep -E '^error|error\[' -A8 ~/x2/build-heavy.log | head -60; exit 1; }
  scp -q ../../shell/heavybench/build/outputs/apk/release/heavybench-release.apk charlies-mac-mini-bones-m416:bench-android/expose-heavy.apk"
ssh -o BatchMode=yes fleet-bones-m4 "~/bench-android/easy-install.sh $DEV ~/bench-android/expose-heavy.apk dev.exact.listbench.expose"
[ "$SCEN" = shot ] && exit 0
ssh -o BatchMode=yes fleet-expo-build-1000 "cd ~/x2/expose/exact2/apps/listbench && ./bench-expose.py run expose-heavy $SCEN $LIVE --device $DEV --tag $TAG 2>&1 | tail -14"
