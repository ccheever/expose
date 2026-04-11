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

Before unlocking anything, gather info about the stock system.
Run this on whichever computer the phone is currently plugged into:

```bash
./scripts/collect-nothing-phone-device-info.sh
```

This saves a timestamped stock-state bundle under:

```bash
~/expose-build/firmware/nothing-4a-pro/stock-state/<timestamp>/
```

It captures the important non-destructive metadata: SoC / board platform, kernel version, display modes from Android services, touch device inventory, hardware-relevant `logcat` snippets, service inventory, `getprop`, and whatever of `/proc/device-tree` is readable on the stock build.

### Step 3: Extract firmware blobs

```bash
# If the phone is attached to this computer:
./scripts/extract-nothing-phone-firmware.sh

# If adb says the vendor firmware paths are permission denied,
# use an unpacked stock image instead:
./scripts/extract-nothing-phone-firmware.sh /path/to/unpacked-stock-image-dir

# At minimum, the unpacked directory should contain vendor.img.
# Ideally it also contains boot.img / vendor_boot.img / dtbo.img
# so you can keep the stock boot metadata around for reference.
```

On some stock user builds, direct `adb` reads of `/vendor/firmware*`, `/vendor/dsp`, and block devices are permission-gated. In that case, the `adb` path is still useful for capturing readable system metadata, but the actual firmware blobs and stock boot images need to come from an unpacked OTA / factory image or a rooted shell.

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
3. Re-accept the "Allow USB debugging?" prompt if Android asks again after the reboot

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

On this Nothing device class, the useful board-description payload may be split across `vendor_boot.img` and `dtbo.img` rather than living in a single boot-appended DTB. If `dtb/stock.dtb` is missing after extraction, that usually means you still need the stock `vendor_boot` / `dtbo` artifacts from an unpacked OTA.

Key things to look for in the device tree:
- **Display panel:** What panel model, what DSI interface, what resolution
- **Touch controller:** I2C address, interrupt line, controller model (Goodix? Focaltech?)
- **GPU:** Adreno configuration, firmware paths
- **Modem:** QMI/QRTR nodes, shared memory regions
- **WiFi/BT:** ath11k or ath12k nodes, firmware paths

### Step 6: Configure the mainline kernel

```bash
cd ~/expose-build/kernel/linux

# Current upstream on the build machine does not ship qcom_defconfig here.
# Start with the generic ARM64 baseline, then add the Qualcomm bits you need.
make-kernel defconfig

# Open the interactive config to enable/disable specific drivers
make-menuconfig
```

Key things to enable in menuconfig:
- `CONFIG_ARCH_QCOM=y` — Qualcomm platform support
- `CONFIG_DRM_MSM=y` — Qualcomm display driver
- `CONFIG_QRTR=y` — Qualcomm IPC router (for modem)
- `CONFIG_ATH11K` or `CONFIG_ATH12K` — WiFi (check which one the device uses)
- `CONFIG_TOUCHSCREEN_*` — check whether the needed touch controller driver actually exists upstream
- `CONFIG_INPUT_TOUCHSCREEN=y`
- Disable things we don't need (NFS, SCSI, etc.) to speed up boot

Reality check:
- The current upstream tree on the build machine does not contain a `qcom,sm7750` / Nothing Phone device tree yet.
- That means Phase 0 is not "compile the final Nothing DT and boot it." The immediate experiment is narrower: boot a generic ARM64 + Qualcomm-friendly kernel far enough to learn whether the stock `vendor_boot` / `dtbo` path can carry the board description for a temporary `fastboot boot` test.
- The specific FocalTech SPI touchscreen driver used by stock (`fts_ts`) does not appear to have an obvious upstream equivalent in this tree yet, so touch support is likely follow-on driver work rather than just a config toggle.
- Full mainline support for this phone will still require either extracted stock DT material or upstream `sm7750` device-tree work.

Shortcut for the current generic probe-kernel recipe:

```bash
./scripts/build-phase0-kernel.sh
```

### Step 7: Build the kernel

```bash
./scripts/build-phase0-kernel.sh

# The kernel image will be at:
#   ~/expose-build/linux/arch/arm64/boot/Image.gz
```

If you later gain an upstream-capable DTS for this device, rebuild with `dtbs` as well. For the current Nothing Phone path, `Image.gz` is the only guaranteed artifact from vanilla upstream.

### Step 8: Create a minimal initramfs

```bash
./scripts/build-phase0-initramfs.sh
```

### Step 9: Create a boot image and flash it

```bash
./scripts/build-nothing-phone-boot-image.sh

# First, boot it without writing anything persistent:
./scripts/fastboot-boot-phase0.sh

# Only after repeated successful temporary boots should you even consider:
# fastboot flash boot ~/expose-build/images/boot-expose.img
```

**Note:** On modern GKI-style Android devices like this one, the temporary boot image only carries the kernel + ramdisk. The existing flashed `vendor_boot` / `dtbo` partitions remain in place and are part of what makes the experiment viable at all. The boot wrapper deliberately uses `fastboot boot` first so we are not writing persistent partitions while the board-description path is still experimental.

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
