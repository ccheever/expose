# Phase 0: Getting Started

Step-by-step guide for the first day with the Nothing Phone (4a) Pro.

## Before the phone arrives

### 1. Set up the build machine

Install Ubuntu 24.04 LTS on the mini PC. Then:

```bash
# Copy the setup script to the build machine (from your Mac)
scp scripts/setup-build-machine.sh user@build-machine:~/

# SSH in and run it
ssh user@build-machine
sudo ./setup-build-machine.sh

# Log out and back in to pick up environment variables
exit
ssh user@build-machine
```

### 2. Clone the mainline Linux kernel

```bash
cd ~/expose-build/kernel
git clone --depth=1 https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git
cd linux
```

This takes a few minutes. `--depth=1` skips history to save time and disk.

### 3. Install device tree tools

```bash
sudo apt install device-tree-compiler
```

## When the phone arrives

### Step 1: Enable developer mode and USB debugging

On the Nothing Phone:
1. Go to **Settings > About Phone**
2. Tap **Build Number** 7 times (this enables Developer Options)
3. Go to **Settings > System > Developer Options**
4. Enable **USB Debugging**
5. Enable **OEM Unlocking** (this allows bootloader unlock)
6. Connect the phone to the build machine via USB
7. On the phone, accept the "Allow USB debugging?" prompt

Verify the connection:
```bash
adb devices
# Should show your device with "device" (not "unauthorized")
```

### Step 2: Collect device information

Before unlocking anything, gather info about the stock system:

```bash
# What SoC, what kernel, what hardware
adb shell getprop ro.hardware
adb shell getprop ro.board.platform
adb shell cat /proc/cpuinfo
adb shell cat /proc/version
adb shell cat /proc/device-tree/model

# GPU info
adb shell getprop ro.hardware.egl
adb shell dumpsys SurfaceFlinger | head -50

# Display panel
adb shell cat /sys/class/drm/card0-DSI-1/modes 2>/dev/null || \
adb shell cat /sys/class/graphics/fb0/modes 2>/dev/null

# Touch controller
adb shell getevent -l | head -20
# (touch the screen a few times, then Ctrl+C)

# Modem info
adb shell getprop gsm.version.baseband
adb shell getprop ro.telephony.default_network

# Save all properties
adb shell getprop > ~/expose-build/firmware/device-props.txt
```

Save all of this output — it tells us exactly what hardware we're dealing with and what kernel drivers we need.

### Step 3: Extract firmware blobs

```bash
# Copy the extraction script to the build machine
scp scripts/extract-nothing-phone-firmware.sh user@build-machine:~/expose-build/

# Run it (pulls firmware from the phone via adb)
cd ~/expose-build
./extract-nothing-phone-firmware.sh
```

This extracts GPU, WiFi, Bluetooth, modem, and DSP firmware from the phone's vendor partition. It also pulls the stock boot image and device tree for reference.

**Important:** Keep the stock Android system intact until firmware extraction is complete. After unlocking the bootloader, the phone will factory reset.

### Step 4: Unlock the bootloader

**WARNING: This will wipe all data on the phone.** Make sure firmware extraction (Step 3) is done first.

```bash
# Reboot into bootloader
adb reboot bootloader

# Wait for the phone to show the bootloader screen, then:
fastboot flashing unlock

# The phone will show a confirmation screen.
# Use volume keys to select "Unlock" and press power to confirm.
# The phone will factory reset and reboot.
```

After the phone reboots into Android:
1. Skip through setup (don't sign into Google, just get to the home screen)
2. Re-enable Developer Options and USB Debugging (same as Step 1)

Verify bootloader is unlocked:
```bash
adb reboot bootloader
fastboot getvar unlocked
# Should show: unlocked: yes
```

### Step 5: Examine the stock device tree

The extracted device tree tells us the hardware layout — what's connected to what, which drivers the stock kernel uses:

```bash
cd ~/expose-build/firmware/nothing-4a-pro

# If we got a DTB, decompile it to readable format
dtc -I dtb -O dts -o dtb/stock-readable.dts dtb/stock.dtb 2>/dev/null

# Look at it
less dtb/stock-readable.dts
```

Key things to look for in the device tree:
- **Display panel:** What panel model, what DSI interface, what resolution
- **Touch controller:** I2C address, interrupt line, controller model (Goodix? Focaltech?)
- **GPU:** Adreno configuration, firmware paths
- **Modem:** QMI/QRTR nodes, shared memory regions
- **WiFi/BT:** ath11k or ath12k nodes, firmware paths

### Step 6: Configure the mainline kernel

```bash
cd ~/expose-build/kernel/linux

# Start with Qualcomm's defconfig (gets you most of the platform support)
make-kernel defconfig qcom_defconfig

# Or if there's no qcom_defconfig, use the generic ARM64 one:
# make-kernel defconfig

# Open the interactive config to enable/disable specific drivers
make-menuconfig
```

Key things to enable in menuconfig:
- `CONFIG_ARCH_QCOM=y` — Qualcomm platform support
- `CONFIG_DRM_MSM=y` — Qualcomm display driver
- `CONFIG_QCOM_QRTR=y` — Qualcomm IPC router (for modem)
- `CONFIG_ATH11K` or `CONFIG_ATH12K` — WiFi (check which one the device uses)
- `CONFIG_TOUCHSCREEN_*` — enable the touch controller driver (Goodix/Focaltech)
- `CONFIG_INPUT_TOUCHSCREEN=y`
- Disable things we don't need (NFS, SCSI, etc.) to speed up boot

### Step 7: Build the kernel

```bash
cd ~/expose-build/kernel/linux

# Build kernel and device tree blobs
make-kernel Image.gz dtbs

# The kernel image will be at:
#   arch/arm64/boot/Image.gz
#
# Device tree blobs will be at:
#   arch/arm64/boot/dts/qcom/*.dtb
```

### Step 8: Create a minimal initramfs

```bash
cd ~/expose-build/rootfs

# Create a minimal root filesystem
mkdir -p initramfs/{bin,sbin,dev,proc,sys,tmp,etc}

# Download and install a static BusyBox for ARM64
wget https://busybox.net/downloads/binaries/1.35.0-x86_64-linux-musl/busybox
# (You'll need the ARM64 version — build from source or find a prebuilt one)

# For now, use the cross-compiler to build BusyBox from source:
cd ~/expose-build
git clone https://git.busybox.net/busybox
cd busybox
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- defconfig
# Enable static build:
sed -i 's/# CONFIG_STATIC is not set/CONFIG_STATIC=y/' .config
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- -j$(nproc)
cp busybox ../rootfs/initramfs/bin/

# Create symlinks for common commands
cd ../rootfs/initramfs/bin
for cmd in sh ls cat echo mount mkdir mknod; do
    ln -sf busybox "$cmd"
done
cd ../sbin
for cmd in init reboot poweroff; do
    ln -sf ../bin/busybox "$cmd"
done

# Create init script
cat > ../init <<'INITEOF'
#!/bin/sh
echo "=== Expose OS Phase 0 ==="
echo ""

# Mount essential filesystems
mount -t proc proc /proc
mount -t sysfs sysfs /sys
mount -t devtmpfs devtmpfs /dev
mount -t tmpfs tmpfs /tmp

# Display kernel info
echo "Kernel: $(uname -r)"
echo "Machine: $(uname -m)"
echo ""

# Show what hardware we can see
echo "CPU:"
cat /proc/cpuinfo | head -10
echo ""

echo "Display:"
ls /sys/class/drm/ 2>/dev/null
echo ""

echo "Input devices:"
cat /proc/bus/input/devices 2>/dev/null | head -30
echo ""

echo "GPU:"
ls /sys/class/gpu/ 2>/dev/null || ls /sys/bus/platform/drivers/adreno/ 2>/dev/null
echo ""

echo "=== Boot complete. Dropping to shell. ==="
echo ""

# Start a shell
exec /bin/sh
INITEOF
chmod +x ../init

# Pack the initramfs
cd ~/expose-build/rootfs/initramfs
find . | cpio -o --format=newc | gzip > ~/expose-build/images/initramfs.cpio.gz
echo "Created initramfs at ~/expose-build/images/initramfs.cpio.gz"
```

### Step 9: Create a boot image and flash it

```bash
cd ~/expose-build/images

# Create an Android-format boot image
# (the Nothing Phone's bootloader expects this format)
mkbootimg \
    --kernel ../kernel/linux/arch/arm64/boot/Image.gz \
    --ramdisk initramfs.cpio.gz \
    --dtb ../kernel/linux/arch/arm64/boot/dts/qcom/YOUR_DEVICE.dtb \
    --cmdline "console=ttyMSM0,115200n8 earlycon root=/dev/ram0 rdinit=/init" \
    --header_version 4 \
    --os_version 14.0.0 \
    --os_patch_level 2026-04 \
    -o boot-expose.img

# Flash it (phone should be in bootloader mode)
# First, just boot it without writing to flash (safe, temporary):
fastboot boot boot-expose.img

# If it works, you can flash it permanently:
# fastboot flash boot boot-expose.img
```

**Note:** The `--header_version`, `--cmdline`, and DTB path will need adjustment based on what we learn from the stock boot image. The values above are starting points.

### Step 10: See if it boots

If `fastboot boot boot-expose.img` works, you should see kernel boot messages. If connected via USB serial:

```bash
# On the build machine, open a serial console
# (install screen or minicom if needed)
screen /dev/ttyUSB0 115200
```

If you don't have serial access, look at the phone's screen — the framebuffer console may show kernel messages and eventually drop to a shell prompt.

**What success looks like:**
- Kernel boot messages scrolling by
- "=== Expose OS Phase 0 ===" message
- A `# ` shell prompt where you can type commands
- `ls /sys/class/drm/` shows a display device

**What failure looks like:**
- Phone reboots to bootloader (kernel panic early in boot)
- Black screen (kernel booted but display driver didn't initialize)
- Bootloop (kernel loaded but crashed)

In all failure cases: kernel logs are the debugging tool. If you can get serial access, you'll see exactly where it fails.

## What to do if things go wrong

**Can't unlock bootloader:** Some carriers lock the bootloader permanently. The unlocked model should be fine. Check Nothing's support docs.

**Kernel doesn't boot at all:** The device tree is probably wrong. Compare your mainline DT against the stock DT dumped in Step 5. Common issues: wrong memory layout, wrong interrupt controller configuration, missing clock definitions.

**Boots but no display:** The display panel driver is missing or misconfigured. Check `dmesg` (via serial) for DRM/MSM errors. You may need to add the specific panel driver or configure the DSI link parameters.

**Boots but no touch:** The touch controller driver is missing or the I2C bus/address is wrong. Check `dmesg` for I2C errors. Cross-reference with the stock device tree.

**Don't panic.** This is iterative. Most phone ports go through 10-50 build-flash-debug cycles before everything works. Each cycle teaches you something about the hardware.

## After you have a shell prompt

Congratulations — you've booted mainline Linux on a phone. Next:

1. **Get WiFi working** (load firmware, enable ath11k/ath12k) — makes further development much easier (SSH in from your Mac)
2. **Get display working** if it isn't already
3. **Move to Vulkan validation** (Step 3 of the Phase 0 plan)
