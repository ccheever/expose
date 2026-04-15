#!/bin/bash
# Expose OS — Build Machine Setup
# Run this on a fresh Ubuntu 24.04 LTS installation.
# After running, the machine is ready for kernel builds, Mesa builds,
# and cross-compiling the Expose stack for ARM64 (aarch64).
#
# Usage: sudo ./setup-build-machine.sh

set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
    echo "Run this script as root: sudo ./setup-build-machine.sh"
    exit 1
fi

echo "=== Expose Build Machine Setup ==="
echo "Target: Ubuntu 24.04 LTS"
echo ""

# --- System update ---
echo "[1/8] Updating system packages..."
apt update && apt upgrade -y

# --- Core build tools ---
echo "[2/8] Installing core build tools..."
apt install -y \
    build-essential \
    bc \
    bison \
    flex \
    cmake \
    ninja-build \
    meson \
    pkg-config \
    git \
    curl \
    wget \
    python3 \
    python3-pip \
    python3-venv \
    python3-mako \
    python3-yaml \
    python3-ply \
    ccache \
    rsync \
    cpio \
    fakeroot \
    ripgrep \
    unzip \
    zip \
    lz4 \
    zstd \
    xz-utils \
    device-tree-compiler

# --- ARM64 cross-compilation toolchain ---
echo "[3/8] Installing ARM64 cross-compilation toolchain..."
apt install -y \
    gcc-aarch64-linux-gnu \
    g++-aarch64-linux-gnu \
    binutils-aarch64-linux-gnu \
    crossbuild-essential-arm64

# --- Linux kernel build dependencies ---
echo "[4/8] Installing kernel build dependencies..."
apt install -y \
    libssl-dev \
    libelf-dev \
    libncurses-dev \
    dwarves \
    kmod

# --- Android boot image and flashing tools ---
echo "[5/8] Installing Android/fastboot tools..."
apt install -y \
    android-sdk-libsparse-utils \
    fastboot \
    adb \
    mkbootimg

# --- Mesa / Vulkan build dependencies ---
echo "[6/8] Installing Mesa and Vulkan build dependencies..."
apt install -y \
    libdrm-dev \
    libvulkan-dev \
    vulkan-tools \
    libwayland-dev \
    libwayland-egl-backend-dev \
    wayland-protocols \
    libx11-dev \
    libx11-xcb-dev \
    libxcb-dri2-0-dev \
    libxcb-dri3-dev \
    libxcb-present-dev \
    libxcb-randr0-dev \
    libxcb-shm0-dev \
    libxcb-sync-dev \
    libxcb-xfixes0-dev \
    libxext-dev \
    libxfixes-dev \
    libxrandr-dev \
    libxshmfence-dev \
    libxxf86vm-dev \
    libexpat1-dev \
    libzstd-dev \
    llvm-dev \
    libclang-dev \
    clang \
    glslang-tools \
    spirv-tools

# --- Rust toolchain ---
echo "[7/8] Installing Rust toolchain..."
if ! command -v rustup &> /dev/null; then
    su - "${SUDO_USER:-$USER}" -c 'curl --proto "=https" --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y'
    su - "${SUDO_USER:-$USER}" -c 'source $HOME/.cargo/env && rustup target add aarch64-unknown-linux-gnu'
else
    echo "Rust already installed, adding ARM64 target..."
    su - "${SUDO_USER:-$USER}" -c 'rustup target add aarch64-unknown-linux-gnu'
fi

# --- Configure ccache for faster rebuilds ---
echo "[8/8] Configuring ccache..."
cat >> /etc/environment <<'EOF'
CCACHE_DIR=/var/cache/ccache
USE_CCACHE=1
CCACHE_MAXSIZE=20G
EOF
mkdir -p /var/cache/ccache
chown "${SUDO_USER:-$USER}":"${SUDO_USER:-$USER}" /var/cache/ccache

# --- Set up cross-compilation environment variables ---
PROFILE_SCRIPT="/etc/profile.d/expose-build.sh"
cat > "$PROFILE_SCRIPT" <<'ENVEOF'
# Expose OS cross-compilation defaults
export ARCH=arm64
export CROSS_COMPILE=aarch64-linux-gnu-
export EXPOSE_BUILD_ROOT="$HOME/expose-build"

# Convenience aliases
alias make-kernel='make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- -j$(nproc)'
alias make-menuconfig='make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- menuconfig'
ENVEOF

# --- Create workspace directories ---
WORKSPACE="/home/${SUDO_USER:-$USER}/expose-build"
su - "${SUDO_USER:-$USER}" -c "mkdir -p $WORKSPACE/{kernel,mesa,firmware,rootfs,images,tools}"

echo ""
echo "=== Setup complete ==="
echo ""
echo "Workspace: $WORKSPACE"
echo "  kernel/    — Linux kernel source and builds"
echo "  mesa/      — Mesa GPU driver source and builds"
echo "  firmware/  — Extracted firmware blobs from stock Android"
echo "  rootfs/    — Root filesystem for the phone"
echo "  images/    — Flashable boot images"
echo "  tools/     — Staged helper tools such as avbtool.py"
echo ""
echo "Quick start:"
echo "  1. Log out and back in (or run: source /etc/profile.d/expose-build.sh)"
echo "  2. cd ~/expose-build/kernel"
echo "  3. git clone https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git"
echo ""
echo "Cross-compilation is pre-configured:"
echo "  make-kernel        — build kernel for ARM64 using all cores"
echo "  make-menuconfig    — configure kernel interactively"
echo ""
echo "Next step: unlock the Nothing Phone bootloader and extract firmware."
