#!/bin/bash
# Build the List Bench APK on Expose's exact2 UI layer (on the Linux builder:
# the NDK and Android SDK under ~/Android/Sdk). Expose and exact2 sit side by
# side: <root>/expose and <root>/exact2-expose.
#   build-android.sh            -> ../../shell/listbench/build/outputs/apk/release/listbench-release.apk
set -e
here=$(cd "$(dirname "$0")" && pwd)
NDK=${ANDROID_NDK_HOME:-$HOME/Android/Sdk/ndk/29.0.14206865}
TC=$NDK/toolchains/llvm/prebuilt/linux-x86_64/bin
export ANDROID_NDK_HOME=$NDK ANDROID_NDK_ROOT=$NDK
export CARGO_TARGET_AARCH64_LINUX_ANDROID_LINKER=$TC/aarch64-linux-android31-clang
export CC_aarch64_linux_android=$TC/aarch64-linux-android31-clang
export CXX_aarch64_linux_android=$TC/aarch64-linux-android31-clang++
export AR_aarch64_linux_android=$TC/llvm-ar
export ANDROID_HOME=${ANDROID_HOME:-$HOME/Android/Sdk}
cd "$here/../.."
cargo build -p listbench-android --target aarch64-linux-android --release
shell="$here/../../shell"
mkdir -p "$shell/listbench/build/rust/jniLibs/arm64-v8a"
cp target/aarch64-linux-android/release/libexposelistbench.so "$shell/listbench/build/rust/jniLibs/arm64-v8a/"
cd "$shell"
echo "sdk.dir=$ANDROID_HOME" > local.properties
./gradlew :listbench:assembleRelease -q
ls -la listbench/build/outputs/apk/release/listbench-release.apk
