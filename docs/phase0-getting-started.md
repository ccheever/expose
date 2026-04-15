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

`setup-build-machine.sh` now installs this too, so this step is only needed if you skipped the setup script or are working on another host.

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

### Step 2b: Capture the locked bootloader-visible state

Before unlocking anything, capture a separate fastboot-visible bundle:

```bash
./scripts/capture-nothing-phone-bootloader-state.sh --label locked
```

This saves a timestamped bootloader-state bundle under:

```bash
~/expose-build/firmware/nothing-4a-pro/bootloader-state/<timestamp>-locked/
```

It captures:

- `fastboot getvar all`
- the visible lock / slot / partition inventory
- bootloader version strings and other recovery-relevant fastboot variables

This is the bundle you will want later if the unlocked or post-probe state becomes ambiguous.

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

**WARNING: This will wipe all data on the phone.** Make sure the stock captures and firmware extraction (Steps 2, 2b, and 3) are done first.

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

Then capture the unlocked state as its own baseline:

```bash
./scripts/collect-nothing-phone-device-info.sh
./scripts/capture-nothing-phone-bootloader-state.sh --label unlocked
```

Treat that unlocked pair of bundles as the starting point for any later transient `fastboot boot` probe work.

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
#   ~/expose-build/kernel/linux/arch/arm64/boot/Image.gz
```

If you later gain an upstream-capable DTS for this device, rebuild with `dtbs` as well. For the current Nothing Phone path, `Image.gz` is the only guaranteed artifact from vanilla upstream.

### Step 8: Create a minimal initramfs

```bash
./scripts/build-phase0-initramfs.sh
```

### Step 9: Create a boot image and flash it

```bash
# Preferred live-device path for a reversible cmdline breadcrumb probe:
./scripts/build-nothing-phone-boot-probe-image.sh
BOOT_IMAGE=~/expose-build/images/nothing-phone-boot-<probe-tag>.img \
PROBE_LABEL=<probe-tag> \
./scripts/run-nothing-phone-boot-probe.sh

# Older scratch builder for ad hoc boot.img assembly:
./scripts/build-nothing-phone-boot-image.sh

# For a stock-kernel probe that keeps the real Nothing kernel but swaps the
# cmdline in a temporary boot image:
./scripts/build-phase0-stock-kernel-probe-image.sh

# First, boot it without writing anything persistent:
./scripts/fastboot-boot-phase0.sh

# Preferred: use the Nothing-specific runner that builds the stock-kernel
# probe image, boots it temporarily, and captures one canonical evidence bundle:
./scripts/run-nothing-phone-stock-kernel-probe.sh

# Only after repeated successful temporary boots should you even consider:
# fastboot flash boot ~/expose-build/images/boot-expose.img
```

The canonical reversible-probe bundle is written under:

```bash
~/expose-build/firmware/nothing-4a-pro/probe-bundles/<timestamp>-stock-kernel-probe/
```

That stock-kernel runner now appends a unique `expose_probe=<timestamped-marker>` token automatically and verifies that the returned Android logs contain it.

For a one-shot reversible discriminator around early userspace, the same runner also accepts an alternate init target:

```bash
ANDROID_SERIAL=<nothing-phone-serial> \
LABEL=stock-kernel-expose-init-probe \
PROBE_INIT_PATH=/expose-init \
./scripts/run-nothing-phone-stock-kernel-probe.sh
```

That mode builds a temporary image with both:

- `rdinit=/expose-init init=/expose-init` in the boot-image cmdline
- `/expose-init -> /init` inside the probe ramdisk

On the silver reserve unit, that probe still returned cleanly to stock Android but did **not** preserve the probe marker in the returned Android evidence. Treat that as support for the current model: temporary `boot.img` probes are good for kernel and cmdline experiments, while the authoritative generic-ramdisk / early-userspace path still appears to live behind `init_boot`.

If the Linux build machine has more than one Android phone attached, export the Nothing serial first so the `adb`-driven Nothing runners do not target the wrong handset:

```bash
export ANDROID_SERIAL=<nothing-phone-serial>
```

**Note:** Live testing on this Nothing device refined the model further. A temporary `boot.img` is useful for kernel and cmdline probes, and the existing flashed `vendor_boot` / `dtbo` partitions do remain in place. But because this device also has a separate `init_boot` partition, a custom ramdisk inside a transient `boot.img` does not appear to replace the generic ramdisk that actually runs `/init`. In practice:

- use temporary `boot.img` experiments for kernel and cmdline changes
- use `init_boot` if the goal is to replace early userspace with a custom Phase 0 initramfs
- keep `fastboot boot` as the first step for kernel probes because it avoids writing persistent partitions while the board-description path is still experimental
- prefer the footer-aware `build-nothing-phone-boot-probe-image.sh` + `run-nothing-phone-boot-probe.sh` path for live cmdline probes, because that path is now proven to return to Android and leave a recoverable marker in Android-visible logs on the silver unit

If you want to prepare the next experiment-tier `init_boot` breadcrumb offline without touching the phone, build the property-only variant:

```bash
PROBE_MODE=ramdisk-build-prop \
RAMDISK_PROP_KEY=ro.bootimage.build.id \
RAMDISK_PROP_VALUE=AQ3A.250924.909 \
OUTPUT_IMAGE=~/expose-build/images/init_boot-expose-buildid-probe.img \
./scripts/build-phase0-init-boot-probe-image.sh
```

That builder now writes a sibling summary file such as:

```bash
~/expose-build/images/init_boot-expose-buildid-probe.summary.txt
```

In `ramdisk-build-prop` mode it:

- leaves stock `/init` byte-identical
- rewrites only an existing `system/etc/ramdisk/build.prop` key inside the staged stock ramdisk
- patches the `newc` archive directly so device nodes and other special ramdisk entries survive the rebuild
- rebuilds `init_boot.img` with the stock mkbootimg arguments and re-adds the stock-style AVB hash footer when `avbtool` is available

The default footer-aware path now expects either:

- `avbtool` on `PATH`, or
- an official `avbtool.py` staged at `~/expose-build/tools/avbtool.py`

`setup-build-machine.sh` now creates `~/expose-build/tools/` for that purpose. The older wrapper mode still exists for experiment-tier work, but it uses a full filesystem repack and therefore depends on `fakeroot`.

Current offline verified result on the Linux build machine:

- output image: `~/expose-build/images/init_boot-expose-buildid-probe-footer-aware.img`
- summary: `~/expose-build/images/init_boot-expose-buildid-probe-footer-aware.summary.txt`
- summary fields:
  - `avb_footer_preserved=yes`
  - `archive_mutation_strategy=newc-member-replace`
  - `init_changed=no`
  - `ramdisk_prop_value_after=AQ3A.250924.909`

That still does **not** make the image safe to flash on the silver reserve unit. It only means the host-side property-only path is now honest about both ramdisk fidelity and AVB footer preservation.

Before any future persistent Nothing `init_boot` write, use the committed manifest template and runbook so the slot target, write action, and rescue story are reviewable instead of living in ad hoc shell state:

```bash
ANDROID_SERIAL=<target-serial> \
./scripts/review-nothing-phone-stock-restore-set.sh

cp docs/nothing-phone-4a-pro-init-boot-experiment-tier-manifest.example.env \
  ~/nothing-phone-init-boot-experiment-tier.env

$EDITOR ~/nothing-phone-init-boot-experiment-tier.env

./scripts/preflight-nothing-phone-init-boot-write.sh \
  --manifest ~/nothing-phone-init-boot-experiment-tier.env
```

See also:

- `scripts/review-nothing-phone-stock-restore-set.sh`
- `docs/nothing-phone-4a-pro-init-boot-experiment-tier-runbook.md`
- `docs/nothing-phone-4a-pro-init-boot-experiment-tier-manifest.example.env`

That writes a summary under:

```bash
~/expose-build/firmware/nothing-4a-pro/init-boot-write-preflight/<timestamp>/summary.txt
```

The gate is intentionally fail-closed. It checks:

- that an explicit operator manifest was provided
- that the staged probe image exists and still parses as an `init_boot` image with an AVB footer
- that the write plan names a coherent target slot, target partition, and `fastboot flash init_boot_<slot> ...` action
- that staged stock rescue assets are present locally
- that the rescue runbook and rescue validation record are present in the repo checkout
- that the connected device is actually a `FroggerPro`
- that the connected device matches the expected live build recorded in the manifest
- that the connected serial is not one of the known-good reserve serials
- that the staged stock `init_boot` footer matches the reviewed rescue-manifest fingerprint
- that the staged stock `init_boot` footer fingerprint matches the live device, unless the operator explicitly allows an adjacent reviewed stock set
- that the operator has explicitly asserted the experiment-tier and rescue-path prerequisites

Before you mark `STOCK_RESTORE_SET_REVIEWED=yes`, generate the restore-set review bundle:

```bash
ANDROID_SERIAL=<nothing-phone-serial> \
./scripts/review-nothing-phone-stock-restore-set.sh
```

That writes a summary under:

```bash
~/expose-build/firmware/nothing-4a-pro/restore-set-review/<timestamp>/summary.txt
```

Current Linux-host restore-set review on the silver reserve unit:

- summary: `~/expose-build/firmware/nothing-4a-pro/restore-set-review/20260415T040403Z/summary.txt`
- status: `adjacent-staged-set-only`
- staged boot-chain images are present for `boot`, `init_boot`, `vendor_boot`, `dtbo`, `vbmeta`, `vbmeta_system`, and `vbmeta_vendor`
- staged `init_boot` footer and ramdisk `build.prop` both point at bootimage build `2603231635`
- no staged source archive or unpacked archive directory matches the live build incremental `2601281407`

If you need to turn the pink-unit readbacks plus the recovered `init_boot_a`
payload into a concrete first-write review, run:

```bash
bash ./scripts/review-nothing-phone-pink-restore-write-set.sh
```

That writes a summary under:

```text
~/expose-build/firmware/nothing-4a-pro/pink-restore-write-set-review/<timestamp>/summary.txt
```

Current local result:

- `status=known-overwrite-adjacent-stock-only`
- known overwritten partition: `init_boot_a`
- pink `boot_a`, `vendor_boot_a`, `dtbo_a`, `vbmeta_a`, `vbmeta_system_a`, and `vbmeta_vendor_a` all match the healthy silver readbacks
- evidence-based first-write set:
  - `boot_a`
  - `init_boot_a`
  - `vendor_boot_a`
  - `dtbo_a`
  - `vbmeta_a`
  - `vbmeta_system_a`
  - `vbmeta_vendor_a`
- still blocked by:
  - no exact-build local stock assets for `2601281407`
  - no readable staged `rawprogram*.xml` / `patch*.xml` manifests

Interpret that correctly:

- the repo now knows the smallest honest first-write scope
- it still does **not** know enough to approve a write today

If you need to review how much OEM write-manifest surface is actually exposed by
the staged `25111Pro` service package, run:

```bash
bash ./scripts/review-nothing-phone-service-manifest-surface.sh
```

That writes a summary under:

```text
~/expose-build/firmware/nothing-4a-pro/service-manifest-surface-review/<timestamp>/summary.txt
```

Current local result:

- `status=service-manifest-surface-opaque`
- `NothingFlashTool.exe` exposes:
  - `rawprogram0.xml` through `rawprogram5.xml`
  - `rawprogram_unsparse0.xml`
  - `rawprogram_unsparse_all.xml`
  - `rawprogram_unsparse0_no_persist.xml`
  - `rawprogram_unsparse_all_no_persist.xml`
  - `patch0.xml` through `patch5.xml`
  - `patch_all.xml`
  - `25111Pro_DP_Full.melf`
  - `25111Pro_DP_Lite.melf`
- the tool strings also show:
  - `LoadBinaryByNtpi`
  - `ReadBack`
  - rawprogram / patch parsing error paths
- still missing:
  - any readable `rawprogram*.xml` or `patch*.xml` file in the extracted service package
  - any readable `rawprogram*.xml` or `patch*.xml` staged anywhere under `roms-etc`
  - any slot-specific partition names for the current first-write set in `NothingFlashTool.exe`
  - any host-side archive listing of the `.ntpi` payload

Interpret that correctly:

- the staged OEM bundle now gives a **variant-level** hint surface, not a
  reviewable write manifest
- the `_no_persist` filenames are useful evidence that the tool likely has more
  than one write-plan variant
- the repo still does **not** have a readable OEM partition write map for the
  current first-write recommendation
- the next honest step is still:
  - dynamic Windows capture of the tool's effective manifest surface, or
  - deeper static reverse engineering of the `.ntpi` / tool internals

Current Linux-host result on the silver reserve unit:

- summary: `~/expose-build/firmware/nothing-4a-pro/init-boot-write-preflight/20260415T033319Z/summary.txt`
- status: `blocked`
- the manifest-driven run did satisfy the write-plan, rescue-reference, and operator-assertion fields
- blockers:
  - the connected serial `00339362A000940` is the known-good reserve unit
  - the staged stock `init_boot` footer fingerprint `.../2603231635` does not match the live bootimage fingerprint `.../2601281407`

That is the correct outcome today. If this preflight ever returns `ready` for the silver unit before the fleet and rescue facts have changed, assume the gate is wrong.

Before planning any future Nothing `init_boot` experiment, run the stock-component pass first:

```bash
ANDROID_SERIAL=<nothing-phone-serial> \
./scripts/analyze-nothing-phone-init-boot-stock-components.sh
```

That writes a summary under:

```bash
~/expose-build/images/nothing-init-boot-stock-component-analysis-<timestamp>/summary.txt
```

Current result on `FroggerPro`:

- the staged stock `init_boot` ramdisk contains only `/init`, `snapuserd_ramdisk`, `snapuserd.rc`, and `system/etc/ramdisk/build.prop`, plus the `snapuserd -> snapuserd_ramdisk` symlink
- the live phone already exposes the full `ro.bootimage.*` / `ro.product.bootimage.*` property family in Android
- the live phone does **not** expose `/system/etc/ramdisk/build.prop` or `/system/bin/snapuserd_ramdisk` after a normal boot
- `/system/etc/init/snapuserd.rc` is visible and matches stock, but that alone does not prove it is the best durable breadcrumb surface

So the safest future `init_boot` breadcrumb candidate is an in-place edit of an existing bootimage property in `system/etc/ramdisk/build.prop` on experiment-tier hardware, not another `/init` wrapper on the silver reserve unit.

**Do not flash that `init_boot` probe casually.** Live testing on `FroggerPro` showed that a bad generic-ramdisk wrapper can push the phone out of Android, past ordinary fastboot recovery, and down into Qualcomm `9008` EDL mode. At that point, recovery depends on an exact model-matched Nothing / firehose package. Until that rescue path exists locally, treat persistent `init_boot` flashing as out of scope for routine Phase 0 experiments.

The later offline pink-unit readback comparison narrowed that warning further:

- the captured pink `init_boot_a` matches the historical local wrapper probe image payload, not just the general idea of a wrapper
- stock `build.prop` and `snapuserd*` content were preserved
- stock `/init` was moved to `init.expose-stock`
- wrapper `/init` plus BusyBox helpers were added
- `dev/null`, `dev/console`, and `dev/urandom` were absent from the flashed archive

If you need to review that failure shape again offline, use:

```bash
bash ./scripts/analyze-nothing-phone-init-boot-readback.sh
```

Treat wrapper-mode `init_boot` images as historical evidence and recovery input, not as a recommended workflow for the reserve device.

If you ever do need to force host-visible EDL from a black-screen state, the working hardware sequence on this device was:

```text
hold Volume Up + Volume Down
then attach USB
```

That is a recovery entry path, not a recovery solution by itself.

### Step 10: See if it boots

If a temporary `boot.img` probe works, the most realistic success criteria on this device are:

- Android boots with the modified kernel cmdline in effect, or
- the phone leaves recoverable crash evidence in `pstore` / logcat after reboot

Do not assume you will see text on the phone display. The stock kernel config for this device does not enable a traditional framebuffer console (`CONFIG_VT` / `CONFIG_FB` / `CONFIG_DRM_FBDEV_EMULATION` are not set).

If you later gain real serial access, use it:

```bash
# On the build machine, open a serial console
# (install screen or minicom if needed)
screen /dev/ttyUSB0 115200
```

If you do not have serial access, use `adb logcat -b all` after the phone reboots and look for:

- the effective kernel command line
- `pstore` / `ramoops` registration
- missing or present `console-ramoops-0`
- any explicit markers your probe ramdisk wrote into `kmsg`

**What success looks like:**
- Your custom cmdline appears in Android logcat after the probe boot
- A custom `init_boot` probe reaches its own `/init`
- `pstore` contains breadcrumbs from the probe after reboot
- `adb` or another reliable channel becomes available from the probe environment

**What failure looks like:**
- Phone reboots to bootloader (kernel panic early in boot)
- Nothing splash followed by fallback to stock Android
- Black screen (kernel booted but no visible console path exists)
- Bootloop (kernel loaded but crashed)

In all failure cases, kernel logs are still the debugging tool. On this device, that usually means `pstore`, Android-side logcat, or eventually a real serial path rather than expecting the panel to show text.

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
