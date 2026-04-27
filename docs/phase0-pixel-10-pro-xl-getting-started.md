# Phase 0: Pixel 10 Pro XL Getting Started

Step-by-step guide for the first day with the **Pixel 10 Pro XL** (`mustang`) as Expose's bounded parallel research device.

This guide follows [LLP 0105](../llp/0105-pixel-10-pro-xl-parallel-bring-up.plan.md): prioritize reversible progress, prove the restore path early, and treat the Pixel as a non-primary research track until it clears explicit gates.

For failure-mode-specific recovery decisions, use the companion [Pixel 10 Pro XL Recovery Ladder](./pixel-10-pro-xl-recovery.md).

## Goal

The immediate job on the Pixel is not "ship device #2."

The immediate job is:

1. capture the stock state
2. archive the official restore artifacts
3. understand the boot chain and partition layout
4. run only reversible probe experiments at first
5. gather enough evidence to decide whether the Pixel should `Advance`, `Park`, or `Drop for now`

## Before touching the phone

### 1. Set up the build machine

If you have not already prepared the Ubuntu build machine:

```bash
scp scripts/setup-build-machine.sh user@build-machine:~/
ssh user@build-machine
sudo ./setup-build-machine.sh
exit
ssh user@build-machine
```

This is the same build-machine setup used for the Nothing Phone path. The Pixel work is a bounded parallel track, not a separate infrastructure program.

### 2. Stage the local reference factory image, then compare it to the delivered device

The repo already contains a local archived factory bundle:

```text
roms-etc/mustang-bd1a.250702.001-factory-c37e6f51.zip
```

Start by staging that local reference artifact so you can inspect the partition set and restore metadata immediately:

```bash
./scripts/stage-pixel-10-pro-xl-factory-image.sh roms-etc/mustang-bd1a.250702.001-factory-c37e6f51.zip
```

Important reality:

- `bd1a.250702.001` is a 2025-07-era build and is likely older than the firmware a newly delivered device will actually ship with
- treat the local `roms-etc/` bundle as a **reference artifact first**, not automatically as the active restore target
- after stock capture on the real phone, compare the delivered device's build fingerprint, bootloader version, and baseband against the staged bundle
- if the delivered device is newer or materially different, re-download the current official factory image from Google and stage **that** as the active restore target before attempting the first restore proof

Official references:

- Google factory images: <https://developers.google.com/android/images>
- Android Flash Tool: <https://flash.android.com>
- AOSP bootloader unlock docs: <https://source.android.com/docs/core/architecture/bootloader/locking_unlocking>
- AOSP verified-boot / device-state docs: <https://source.android.com/docs/security/features/verifiedboot/device-state>

### 3. Install host tools

Make sure the host has at least:

- `adb`
- `fastboot`
- `unzip`
- `sha256sum` or `shasum -a 256`

For AVB experimentation later, also install `avbtool`. It is not required for the initial stock-capture steps.

Use a known-good USB-C **data** cable, ideally the one that shipped with the phone. Intermittent cables and flaky USB-A adapters waste hours by making ordinary bootloader transitions look like software failures.

## Step 1: Enable developer mode and USB debugging

On the Pixel:

1. Go to **Settings > About phone**
2. Tap **Build number** 7 times
3. Go to **Settings > System > Developer options**
4. Enable **USB debugging**
5. Enable **OEM unlocking**
6. Connect the phone to the build machine
7. Accept the USB debugging authorization prompt

Pixel-specific gotcha:

- on stock Pixels, the OEM-unlocking toggle may stay disabled until the phone has reached the internet and completed Google's carrier / policy check
- if the toggle is greyed out, connect to Wi-Fi, wait a bit, and check again rather than assuming the device is permanently locked

Verify `adb`:

```bash
adb devices
# Expect the device to appear with state "device"
```

If you have more than one Android device attached to the host, export `ANDROID_SERIAL=<pixel-serial>` before running the Pixel scripts.

## Step 2: Capture stock Android metadata

Before unlocking anything, capture the stock Android state:

```bash
./scripts/collect-pixel-10-pro-xl-device-info.sh
```

This writes a timestamped bundle under:

```text
~/expose-build/firmware/pixel-10-pro-xl/stock-state/<timestamp>/
```

It captures:

- `getprop`
- display and SurfaceFlinger state
- input-device inventory
- readable `/proc/device-tree` facts
- partition symlink inventory from the running system
- hardware-relevant `logcat` snippets for Tensor / PowerVR / AVB / Trusty / boot paths

## Step 3: Stage the factory image locally

Archive and unpack the official factory image bundle before making changes.

For the local `roms-etc/` bundle, the staging script can sanity-check the filename's embedded SHA256 prefix automatically. For any bundle you intend to use as the **active** restore target, prefer the full published Google SHA256.

```bash
./scripts/stage-pixel-10-pro-xl-factory-image.sh /path/to/pixel-factory-image.zip <expected-sha256>
```

The script also accepts a sidecar file such as `pixel-factory-image.zip.sha256` or `pixel-factory-image.zip.sha256sum`. For Google-style factory-image filenames it can also verify the embedded SHA256 prefix, but that is best treated as a local provenance sanity check rather than a substitute for the full published hash when preparing the active restore target.

If the staging directory for a bundle already exists, the script now refuses to overwrite it unless you pass `--force`.

This stages the bundle under:

```text
~/expose-build/firmware/pixel-10-pro-xl/factory-images/<bundle-name>/
```

The script keeps the original zip, verifies the outer bundle checksum, unpacks the bundle, extracts the inner `image-*.zip` if present, and copies the boot-critical artifacts it finds into a single `images/` directory for quick inspection.

Inspect what it found:

```bash
cd ~/expose-build/firmware/pixel-10-pro-xl/factory-images/<bundle-name>
find images -maxdepth 1 -type f | sort
```

Also inspect the staged metadata Google ships with the bundle:

```bash
sed -n '1,120p' android-info.txt
sed -n '1,120p' fastboot-info.txt
```

Do not assume the Pixel partition layout matches the Nothing Phone exactly. In particular, keep an eye out for:

- `boot.img`
- `init_boot.img`
- `vendor_boot.img`
- `vendor_kernel_boot.img`
- `dtbo.img`
- `vbmeta*.img`
- `super.img`

The real image bundle is the source of truth.

## Step 4: Capture bootloader state

Capture the bootloader-visible state while the phone is still stock:

```bash
./scripts/capture-pixel-10-pro-xl-bootloader-state.sh --label locked
```

By default this reboots the phone into the bootloader, captures fastboot variables and partition information, then reboots back to Android.

Artifacts go under:

```text
~/expose-build/firmware/pixel-10-pro-xl/bootloader-state/<timestamp>/
```

This is where you learn what the bootloader actually exposes:

- `fastboot getvar all`
- slot state
- lock state
- partition size variables
- whether partitions such as `vendor_kernel_boot` exist

The per-partition `has-slot:` and `partition-size:` captures in the bundle are convenience views over `fastboot getvar all`, not separate stronger evidence.

Modern Pixels have two fastboot modes:

- **bootloader fastboot**: reached with `adb reboot bootloader` or the physical key combo; used for `boot`, `init_boot`, `vendor_boot`, `dtbo`, `vbmeta*`, and similar boot-chain work
- **userspace fastbootd**: reached with `adb reboot fastboot` or as part of the stock flashing flow; used for logical/dynamic partitions inside `super`

The official stock restore path uses both. Treat them as different modes, not interchangeable names for the same state.

## Step 5: Understand the restore path before unlocking

Before any ambitious experiment, make sure the restore path is understood.

This step is intentionally named **understand**, not **prove**.

On a locked Pixel, you can verify artifacts, inspect the exact restore commands, and capture the locked bootloader state. You generally **cannot** complete a real host-side `flash-all` proof while the bootloader is still locked. The first full restore proof happens immediately after unlock and minimal setup.

Locked-phase restore confidence means:

1. you have the exact factory image archived locally
2. the archived bundle checksum is verified
3. you know where the staged `flash-all` script, `fastboot-info.txt`, and partition images live
4. you understand that the official script reboots into userspace fastboot and performs a wiping update flow
5. you have already captured stock Android and locked bootloader state so a failed later experiment does not destroy your baseline evidence

Recommended check:

```bash
cd ~/expose-build/firmware/pixel-10-pro-xl/factory-images/<bundle-name>/unpacked
find . -maxdepth 2 \( -name 'flash-all.sh' -o -name 'flash-all.bat' \) -print
```

You do not run the restore path yet. You do need to know exactly what it is before risking the device state.

## Step 6: Unlock the bootloader

Only do this after the stock-state and factory-image capture steps are complete.

If `adb` is unavailable, you can still reach the bootloader physically:

```text
power the phone off
hold Volume Down
press Power while still holding Volume Down
```

```bash
adb reboot bootloader
fastboot flashing unlock
```

The phone will show a physical confirmation screen and factory-reset itself if you confirm unlock.

After the device reboots:

1. complete the minimal Android setup flow
2. re-enable Developer options
3. re-enable USB debugging
4. re-enable OEM unlocking if Android requires it
5. accept the USB debugging prompt again

Verify unlock state:

```bash
adb reboot bootloader
fastboot getvar unlocked
# Expect: unlocked: yes
fastboot reboot
```

Then re-run the bootloader-state capture so you have both locked and unlocked records:

```bash
./scripts/capture-pixel-10-pro-xl-bootloader-state.sh --label unlocked
```

At this point, inspect the unlocked bootloader bundle for AVB-root-of-trust clues before planning around them:

```bash
cd ~/expose-build/firmware/pixel-10-pro-xl/bootloader-state/latest
sed -n '1,200p' bootloader-hints.txt
```

Record the result explicitly as one of:

- `present`
- `absent`
- `unclear`

Do not plan future security work around `avb_custom_key` as an assumed feature if the evidence is still `unclear`.

## Step 6b: Re-capture the unlocked stock baseline

Unlock changes the device state materially. Capture a fresh unlocked-stock baseline before you start restore proof or probe work:

```bash
./scripts/collect-pixel-10-pro-xl-device-info.sh --label unlocked-baseline
```

This gives you a clean post-unlock comparison point instead of leaving the locked-state bundle as the only stock baseline.

## Step 7: Prove the restore path on real hardware

This is the earliest point a full host-side proof is generally possible, because the bootloader is now unlocked.

The goal is simple:

1. flash the staged stock bundle with Google's official restore flow
2. boot the phone back into stock Android
3. re-enable USB debugging
4. re-capture stock Android and bootloader state

**Primary recommendation: Android Flash Tool**

For Tensor Pixels, Android Flash Tool is the primary officially-supported recovery path:

- it is Google's maintained host-assisted restore flow
- it handles the bootloader-fastboot to fastbootd transitions for you
- it is the closest thing this device class has to a supported unbrick toolchain

Use it for the first restore proof unless you specifically need the local-scripted path:

1. reboot to bootloader with `adb reboot bootloader` or the physical key combo
2. open <https://flash.android.com> in a supported Chromium-based browser
3. select the correct Pixel 10 Pro XL factory image for the delivered device, not automatically the older archived `bd1a.250702.001` bundle
4. let the tool complete the full flash and reboot sequence

Do not leave the primary restore proof undocumented. After a successful Android Flash Tool run, record at least:

- when the flash happened
- which exact build you selected
- whether the device returned cleanly to stock Android

Store that note under:

```text
~/expose-build/firmware/pixel-10-pro-xl/restore-runs/<timestamp>-aft/
```

**Secondary recommendation: local `flash-all.sh` path**

Use the staged local path when you want an operator-readable, repo-local restore flow and you have already confirmed the bundle actually matches the delivered device well enough to be a safe restore target.

Preflight the staged bundle first:

```bash
./scripts/restore-pixel-10-pro-xl-stock.sh \
    ~/expose-build/firmware/pixel-10-pro-xl/factory-images/<bundle-name>
```

Important realities:

- if the delivered device build is newer than the archived `bd1a.250702.001` bundle, stop and fetch a newer matching factory image before using the local restore path
- the guarded wrapper refuses prefix-only checksum verification for active restore use; the bundle must be re-staged with Google's full published SHA256
- the guarded wrapper checks `mustang`, records a preflight summary, compares the bundle's bootloader / baseband requirements against the connected device, and keeps a flashing transcript
- Google's script for this bundle uses a wiping update flow, so expect another userdata wipe
- the script reboots through userspace fastboot as part of the restore; do not interrupt it just because the device changes screens
- if the preflight fails, stop and fix the bundle/device mismatch rather than forcing the local path
- if the host loses the device during the scripted restore, stop and diagnose that before any custom probe work

Only after the preflight passes should you actually run the local scripted restore:

```bash
./scripts/restore-pixel-10-pro-xl-stock.sh --execute \
    ~/expose-build/firmware/pixel-10-pro-xl/factory-images/<bundle-name>
```

After the phone finishes booting:

1. complete the minimal Android setup flow again
2. re-enable Developer options
3. re-enable USB debugging
4. accept the host key prompt again
5. re-run:

```bash
./scripts/collect-pixel-10-pro-xl-device-info.sh --label restored-stock
./scripts/capture-pixel-10-pro-xl-bootloader-state.sh --label restored-stock
```

Phase 0 is not honestly done until this proof-of-restore cycle has succeeded once.

If the stock round-trip is not repeatable across `adb` -> bootloader fastboot -> flashing flow -> restored Android, mark the Pixel track **`Blocked on restore path`** and do not proceed to custom probes.

## Step 8: First reversible probe workflow

Do not start by flashing persistent partitions.

The first probe workflow should be:

1. build or obtain a temporary boot image
2. boot it transiently with `fastboot boot`
3. let the phone come back up or fail
4. capture evidence immediately

Recent-Pixel reality:

- `fastboot boot` is an **unlocked-bootloader-only** workflow on this class of device
- AVB expectations can still cause a temporary boot to fail in ways that look mysterious if the image is not prepared correctly
- if a probe depends on flashed `vbmeta` flags such as `--disable-verity` or `--disable-verification`, treat that as a higher-risk persistent step rather than a pure transient boot probe
- a failed `fastboot boot` on recent Pixels is not, by itself, evidence that the USB transport is broken

The Pixel-specific wrapper is:

```bash
./scripts/fastboot-boot-pixel-10-pro-xl-probe.sh /path/to/boot-image.img
```

This wrapper also works if the phone is already sitting in fastboot after a failed probe. It does not require a live `adb` session in that case.

Current recommended builder:

- first, prove the transport path with the untouched staged stock image:

```bash
./scripts/fastboot-boot-pixel-10-pro-xl-probe.sh \
    ~/expose-build/firmware/pixel-10-pro-xl/factory-images/<bundle-name>/unpacked/image/boot.img
```

- on live `mustang` hardware, that untouched stock `boot.img` does return to Android when booted transiently from an unlocked bootloader
- do **not** assume a rebuilt `boot.img` is equivalent just because it was produced from the same kernel payload

- the current repo builder is:

```bash
./scripts/build-pixel-10-pro-xl-boot-probe-image.sh
```

- this builder now follows the working hardware-proven path:
  - reconstruct the stock `boot.img` with `unpack_bootimg --format=mkbootimg`
  - change only the `boot.img` cmdline marker
  - append an unsigned AVB hash footer with `algorithm NONE`
  - preserve the stock partition size, rollback index, salt, and `com.android.build.boot.*` properties from the staged stock image
- on live `mustang` hardware, that footer-aware repack returns to normal Android and exposes the custom marker in `/proc/cmdline`
- by default the builder makes a **cmdline breadcrumb probe**, not a custom initramfs probe
- the builder also accepts `RAMDISK_IMAGE_OVERRIDE=/path/to/ramdisk` for research, but live testing still did **not** show evidence that a custom `boot.img` ramdisk executed even when `rdinit=/init` survived into runtime `/proc/cmdline`
- `avbtool` is required for this path; either install it or point `AVBTOOL_PY` at an official AOSP `avbtool.py`
- because modern Pixels also use a separate `init_boot` partition, this proves a reversible `boot.img` cmdline control point, not full early-userspace control

Right after the phone reboots or returns to Android, collect evidence:

```bash
./scripts/collect-pixel-10-pro-xl-probe-evidence.sh
```

The evidence script waits for `adb` to come back for a bounded period by default, so you do not have to race the USB re-enumeration manually.

This captures:

- `logcat -b all`
- filtered boot / AVB / panic / pstore snippets
- `dmesg`
- `getprop`
- `/sys/fs/pstore` if available
- current boot command line

Current `init_boot` status on live `mustang` hardware:

- the Pixel-specific `init_boot` builder is:

```bash
./scripts/build-pixel-10-pro-xl-init-boot-probe-image.sh
```

- for repeated property-only `init_boot` probes, use the higher-level runner:

```bash
./scripts/run-pixel-10-pro-xl-init-boot-prop-probe.sh ro.product.bootimage.device musxang
```

  It builds the probe image, flashes the active-slot `init_boot`, captures evidence, restores stock `init_boot`, and writes a timestamped summary under `~/expose-build/images/`. If `avbtool` is not installed in the host PATH, it caches the official AOSP `avbtool.py` under `~/expose-build/tools/avbtool.py` automatically.

- this builder now defaults to `WRAPPER_MODE=minimal`, which uses the same footer-aware repack path but only:
  - preserves the stock `init_boot` ramdisk device nodes under `fakeroot`
  - installs static BusyBox plus `/bin/sh`
  - replaces `/init` with a minimal shell wrapper that immediately `exec`s the stock `/init`
- on live hardware, an exact-stock `init_boot` repack built with the same footer metadata does return to Android
- on live hardware, the default minimal wrapper also returns to Android, so `init_boot` repacking and shell-wrapper handoff are both viable
- `WRAPPER_MODE=deferred-kmsg` and `WRAPPER_MODE=deferred-data-marker` are narrower research modes layered on top of that minimal wrapper; they also return to Android, but still did **not** leave durable breadcrumbs
- `WRAPPER_MODE=rc-write-data-marker` is the first non-wrapper control path: it keeps stock `/init` and injects a ramdisk rc file under `system/etc/init/`; that also returned to Android, but it still did **not** update the expected `/data/local/tmp` marker even in a pre-seeded-file control
- `WRAPPER_MODE=ramdisk-build-prop` is the first mode aimed at the AOSP-preserved generic-ramdisk property path: it leaves stock `/init` untouched and changes `system/etc/ramdisk/build.prop`
- `WRAPPER_MODE=ramdisk-build-prop-comment` is a pure comment-only control; on live hardware it also returns to Android and leaves the full bootimage-property family intact
- the builder now preserves the original `build.prop` mode on rewrite; this turned out to matter on live hardware because the earlier negative property probes had accidentally recreated the file as `0664` instead of the stock `0644`
- with that mode fix in place, an in-place same-length change to `ro.bootimage.build.uuid` returns to Android, keeps the full `ro.bootimage.*` / `ro.product.bootimage.*` family intact, and exposes the modified uuid value in Android
- with that same mode fix in place, changing `ro.bootimage.build.id` to `CP1A.260405.006` also returns to Android, keeps the full bootimage-property family intact, and exposes the modified bootimage build-id value in Android while `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` stay stock
- with that same mode fix in place, changing `ro.bootimage.build.date.utc` to `1773135300` also returns to Android, keeps the full bootimage-property family intact, and exposes the modified bootimage build-date-utc value in Android while `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` stay stock
- with that same mode fix in place, changing `ro.bootimage.build.date` to `Wed Apr 11 08:17:18 UTC 2027` also returns to Android, keeps the full bootimage-property family intact, and exposes the modified bootimage build-date value in Android while `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` stay stock
- with that same mode fix in place, changing `ro.bootimage.build.fingerprint` to `google/musxang/mustang:16/CP1A.260405.005/15001963:user/release-keys` also returns to Android, keeps the full bootimage-property family intact, and exposes the modified bootimage fingerprint value in Android while `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` stay stock
- with that same mode fix in place, changing `ro.bootimage.build.type` to `uzer` also returns to Android, keeps the full bootimage-property family intact, and exposes the modified bootimage build-type value in Android while `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` stay stock
- with that same mode fix in place, changing `ro.bootimage.build.tags` to `releaze-keys` also returns to Android, keeps the full bootimage-property family intact, and exposes the modified bootimage build-tags value in Android while `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` stay stock
- with that same mode fix in place, changing `ro.bootimage.build.version.release` to `17` also returns to Android, keeps the full bootimage-property family intact, and exposes the modified bootimage release value in Android while `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` stay stock
- with that same mode fix in place, changing `ro.bootimage.build.version.incremental` to `15001964` also returns to Android, keeps the full bootimage-property family intact, and exposes the modified bootimage build-version value in Android while `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` stay stock
- with that same mode fix in place, changing `ro.bootimage.build.version.sdk` to `37` also returns to Android, keeps the full bootimage-property family intact, and exposes the modified bootimage sdk value in Android while `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` stay stock
- with that same mode fix in place, changing `ro.bootimage.build.version.sdk_full` to `36.2` also returns to Android, keeps the full bootimage-property family intact, and exposes the modified bootimage sdk-full value in Android while `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` stay stock
- with that same mode fix in place, changing `ro.bootimage.build.version.release_or_codename` to `17` also returns to Android, keeps the full bootimage-property family intact, and exposes the modified bootimage release-or-codename value in Android while `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` stay stock
- with that same mode fix in place, changing `ro.product.bootimage.brand` to `foogle` also returns to Android, keeps the full bootimage-property family intact, and exposes the modified bootimage-brand value in Android while `ro.bootimage.build.uuid` stays stock
- with that same mode fix in place, changing `ro.product.bootimage.device` to `musxang` also returns to Android, keeps the full bootimage-property family intact, and exposes the modified bootimage-device value in Android while `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` stay stock
- with that same mode fix in place, changing `ro.product.bootimage.manufacturer` to `Foogle` also returns to Android, keeps the full bootimage-property family intact, and exposes the modified bootimage-manufacturer value in Android while `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` stay stock
- with that same mode fix in place, changing `ro.product.bootimage.name` to `mustxng` also returns to Android, keeps the full bootimage-property family intact, and exposes the modified bootimage-name value in Android while `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` stay stock
- with that same mode fix in place, changing `ro.product.bootimage.model` to `Qixel 10 Pro XL` also returns to Android, keeps the full bootimage-property family intact, and exposes the modified bootimage-model value in Android while `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` stay stock
- with that same mode fix in place, changing `ro.product.brand_for_attestation` to `foogle` also returns to Android and keeps the full bootimage-property family intact, but the runtime attestation property still reads back as stock `google`
- staged stock image inspection shows that the attestation properties also exist in later partition `build.prop` files (`product`, `system_ext`, `vendor`, `vendor_dlkm`, `system_dlkm`), so they are not good `init_boot` breadcrumbs
- `WRAPPER_MODE=aggressive` keeps the earlier mount/background/marker behavior for research, but that mode is currently known to fall back to fastboot on this device
- `WRAPPER_MODE=existing-rc-comment` is a stock-file control that appends a harmless comment to the existing ramdisk `system/etc/init/snapuserd.rc`; it also returns to Android, but the live `/system/etc/init/snapuserd.rc` file still reads back as stock with no injected comment
- `WRAPPER_MODE=existing-rc-setprop-with-build-prop` is an active stock-rc control that pairs a proven ramdisk `build.prop` breadcrumb with a minimal mutation of the existing `snapuserd.rc` action; on live hardware the control property still changes in Android, but `snapuserd.ready` remains absent and the live `snapuserd.rc` tail still reads back as stock `setprop snapuserd.ready false`
- `WRAPPER_MODE=ramdisk-marker-file` is a passive filesystem control that drops a marker file into a preserved ramdisk directory; on live hardware, probes at `/debug_ramdisk/expose-probe.txt` and `/second_stage_resources/expose-probe.txt` both return to Android, but neither file appears during the probe boot and both visible directories remain empty
- `ro.bootimage.build.uuid`, `ro.bootimage.build.id`, `ro.bootimage.build.date.utc`, `ro.bootimage.build.date`, `ro.bootimage.build.fingerprint`, `ro.bootimage.build.tags`, `ro.bootimage.build.type`, `ro.bootimage.build.version.incremental`, `ro.bootimage.build.version.release`, `ro.bootimage.build.version.release_or_codename`, `ro.bootimage.build.version.sdk`, `ro.bootimage.build.version.sdk_full`, `ro.product.bootimage.brand`, `ro.product.bootimage.device`, `ro.product.bootimage.manufacturer`, `ro.product.bootimage.model`, and `ro.product.bootimage.name` are now all proven Android-visible `init_boot` breadcrumbs on this device
- the preserved stock `system/etc/ramdisk/build.prop` is now fully accounted for on this device: its remaining five live property lines are the `ro.product.*_for_attestation` family, and all five also appear in later partition images, so there are no untested same-file breadcrumb candidates left in that preserved ramdisk property file
- outside `build.prop`, the stock `init_boot` ramdisk is very small; the only stock rc file in it is `system/etc/init/snapuserd.rc`, and both the first passive file-surface tests and the first active stock-rc action test outside `build.prop` failed cleanly, so there is no obvious always-on non-property breadcrumb channel left in the current stock ramdisk
- AOSP source now explains that boundary cleanly: first-stage init mounts fresh tmpfs instances on `/debug_ramdisk` and `/second_stage_resources`, then explicitly copies only `/system/etc/ramdisk/build.prop` into second-stage resources and only the debug-ramdisk files needed for forced-debuggable boots; second-stage init later loads `/system/etc/init/hw/init.rc` and then the partition `/{system,system_ext,vendor,odm,product}/etc/init/` trees, so the live `/system/etc/init/snapuserd.rc` file should be treated as system-partition content, not as a generic preserved `init_boot` artifact
- staged-image and live-device inspection now back that up directly: the unpacked `init_boot` ramdisk contains both `system/etc/init/snapuserd.rc` and `system/etc/ramdisk/build.prop`, but the unpacked `system.img` also contains `/etc/init/snapuserd.rc` with the same stock contents while none of the later partition images expose the ramdisk `build.prop` path; on the live phone, `/system/etc/init/snapuserd.rc` is present with the stock contents, but `/system/etc/ramdisk/build.prop` and `/second_stage_resources/system/etc/ramdisk/build.prop` are absent and `/second_stage_resources` stays empty, so the visible rc file belongs to normal system-as-root Android while the preserved ramdisk property file is consumed internally rather than left behind as a readable runtime file
- the stock `init_boot` regular-file inventory is smaller than it first looks: `/init`, `/system/bin/snapuserd_ramdisk`, `/system/bin/toolbox_ramdisk`, `/system/etc/init/snapuserd.rc`, and `/system/etc/ramdisk/build.prop`; in the staged `system.img`, `snapuserd.rc` and `/init` are also present, but the two `*_ramdisk` helper binaries and the ramdisk `build.prop` path are absent, and on the live phone all three of those unique ramdisk-side files are also absent, which makes the internally consumed property family the only proven durable `init_boot` artifact that survives into normal Android
- `./scripts/analyze-pixel-10-pro-xl-init-boot-stock-components.sh` now reproduces the stock first-stage comparison on the build machine and writes a summary under `~/expose-build/images/pixel-init-boot-stock-component-analysis-<timestamp>/summary.txt`
- that analysis shows the ramdisk `/init` and the system `/bin/init` are different binaries: the ramdisk copy is statically linked, the system copy is dynamically linked, and both still know about `/debug_ramdisk`, `/second_stage_resources`, and the preserved ramdisk `build.prop`
- only the ramdisk `/init` references `/system/bin/snapuserd_ramdisk`; it does not reference `toolbox_ramdisk` at all, while the ramdisk symlink layout maps `snapuserd -> snapuserd_ramdisk` and `getevent,getprop,modprobe,setprop,start,stop -> toolbox_ramdisk`
- the live phone still reports `ro.virtual_ab.enabled=true` and `ro.virtual_ab.userspace.snapshots.enabled=true`, but a normal boot exposes no `snapuserd.ready` property, so `snapuserd_ramdisk` now looks like a state-dependent first-stage snapshot helper rather than an always-on breadcrumb surface
- the practical consequence is that `toolbox_ramdisk` is no longer a serious candidate for further stock-path breadcrumb work, while `snapuserd_ramdisk` is only worth probing if we deliberately target the virtual A/B snapshot / merge path instead of normal steady-state boot
- `WRAPPER_MODE=deferred-debug-prop-with-build-prop` is the first explicit "BusyBox-backed wrapper does later Android work" probe: it keeps the proven ramdisk `build.prop` control, backgrounds a BusyBox shell loop, and repeatedly calls `/system/bin/setprop debug.expose.init_boot <tag>` until property_service should be reachable
- on live hardware, that probe still returns to Android and the control property `ro.bootimage.build.id=CP1A.260405.006` survives, but the custom debug property never appears in `getprop`
- `WRAPPER_MODE=linger-busybox-ps-with-build-prop` is the first direct "BusyBox is still alive in normal Android" probe: it keeps the same proven ramdisk-property control, backgrounds `/bin/busybox sleep 180`, and then hands off immediately to the stock `/init`
- the dedicated runner for that path is:

```bash
./scripts/run-pixel-10-pro-xl-init-boot-busybox-ps-probe.sh
```

  It builds the probe image, flashes the active-slot `init_boot`, captures `ps`, restores stock `init_boot`, and writes a summary under `~/expose-build/images/`
- on live hardware, the runs at `~/expose-build/images/pixel-init-boot-busybox-ps-probe-ro.bootimage.build.id-20260414T055425Z.summary.txt` and `~/expose-build/images/pixel-init-boot-busybox-ps-probe-ro.bootimage.build.id-20260414T060001Z.summary.txt` both returned to Android, preserved the control property `ro.bootimage.build.id=CP1A.260405.006`, and captured a live `busybox` process in `ps` with parent PID `1`
- that is the first direct proof on this Pixel that wrapper-side BusyBox work survives into an early adb-visible part of a normal Android boot
- the next capability pass at `~/expose-build/images/pixel-init-boot-busybox-ps-probe-ro.bootimage.build.id-20260414T062920Z.summary.txt` tightened that result further: the live BusyBox process appeared as PID `151`, parent PID `1`, SELinux context `u:r:kernel:s0`, and `/proc/151/status` showed UID `0`, GID `0`, and broad effective capabilities (`CapEff=000001ffffffffff`)
- that is a strong clue about the earlier side-effect failures: BusyBox is surviving, but it is surviving as a kernel-domain process rather than as an ordinary Android userspace daemon, which likely changes what it can do with property_service and `/data`
- a later process-environment comparison tightened the timing boundary further: the wrapper-side BusyBox child and its parent shell saw a `rootfs`-based mount view that still exposed `/first_stage_ramdisk`, while a normal post-boot `adb shell` ran as `u:r:shell:s0`, `uid=gid=2000`, with `/` on the regular dm-7 system mount
- `WRAPPER_MODE=linger-busybox-kmsg-with-build-prop` is the next kernel-domain-compatible breadcrumb attempt: it keeps the same proven ramdisk-property control, delays for 20 seconds, tries a tagged `/dev/kmsg` write, then `exec`s into a lingering BusyBox sleep so the process is still capturable afterward
- the dedicated runner for that path is:

```bash
./scripts/run-pixel-10-pro-xl-init-boot-busybox-kmsg-probe.sh
```

  It builds the probe image, flashes the active-slot `init_boot`, waits for a post-boot observation window, captures `ps` plus kernel logs, restores stock `init_boot`, and writes a summary under `~/expose-build/images/`
- on live hardware, the initial run at `~/expose-build/images/pixel-init-boot-busybox-kmsg-probe-ro.bootimage.build.id-20260414T101931Z.summary.txt` still returned to Android, preserved the control property `ro.bootimage.build.id=CP1A.260405.006`, and captured a live `busybox` process as PID `146` in SELinux context `u:r:kernel:s0`, but that first capture happened too early to validate a side effect that was intentionally delayed by 20 seconds
- the surviving BusyBox process also shifted from parent PID `1` to parent PID `145` on that run, which matches the new wrapper shape where a shell helper survives long enough to hand off into the lingering BusyBox sleep
- `WRAPPER_MODE=linger-busybox-tmp-marker-with-build-prop` is the first shared-filesystem breadcrumb attempt layered on top of that same wrapper shape: it delays for 20 seconds, writes a marker to `/tmp/expose-initboot-busybox-marker.txt`, then `exec`s into a lingering BusyBox sleep
- the dedicated runner for that path is:

```bash
./scripts/run-pixel-10-pro-xl-init-boot-busybox-tmp-probe.sh
```

  It builds the probe image, flashes the active-slot `init_boot`, waits for `sys.boot_completed=1` plus a short settle window, captures probe evidence, restores stock `init_boot`, and writes a summary under `~/expose-build/images/`
- on live hardware, the corrected run at `~/expose-build/images/pixel-init-boot-busybox-tmp-probe-ro.bootimage.build.id-20260414T103838Z.summary.txt` still returned to Android and preserved the control property `ro.bootimage.build.id=CP1A.260405.006`, but by the capture point at `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T103936Z` there was no longer a live `busybox` process in `ps` and no `/tmp/expose-initboot-busybox-marker.txt` visible to ordinary `adb shell`
- the dedicated two-point runner for the simplest known-good linger path is:

```bash
./scripts/run-pixel-10-pro-xl-init-boot-busybox-lifecycle-probe.sh
```

  It uses the same `linger-busybox-ps-with-build-prop` image shape, captures once as soon as adb is reachable, captures again after `sys.boot_completed=1` plus a short settle window, restores stock `init_boot`, and writes a summary under `~/expose-build/images/`
- on live hardware, the run at `~/expose-build/images/pixel-init-boot-busybox-lifecycle-probe-ro.bootimage.build.id-20260414T110945Z.summary.txt` showed the same BusyBox PID `149` present in both captures, with `boot_completed=1` and `proc_uptime=26.02` in the first evidence bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T111038Z` and `boot_completed=1` plus `proc_uptime=35.05` in the later bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T111047Z`
- that means the basic immediate `linger-busybox-ps-with-build-prop` path does survive into settled Android on this Pixel; the earlier no-BusyBox late result is specific to the delayed `/tmp` marker wrapper shape rather than to generic post-boot reaping of BusyBox
- the delay-only control for that hypothesis is:

```bash
./scripts/run-pixel-10-pro-xl-init-boot-busybox-delayed-lifecycle-probe.sh
```

  It reuses the same lifecycle runner but swaps in `WRAPPER_MODE=linger-busybox-delayed-ps-with-build-prop`, which adds only a `20s` delay before the final `exec /bin/busybox sleep 180` and performs no side-effect write at all
- on live hardware, the run at `~/expose-build/images/pixel-init-boot-busybox-lifecycle-probe-linger-busybox-delayed-ps-with-build-prop-ro.bootimage.build.id-20260414T111556Z.summary.txt` still returned to Android and preserved the control property `ro.bootimage.build.id=CP1A.260405.006`, but neither the early capture at `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T111714Z` nor the later capture at `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T111722Z` showed any live `busybox` process
- that isolates the failure more sharply: the `20s` delayed helper shape itself is enough to lose BusyBox before either capture point, even without any marker write
- the standalone-helper control for that hypothesis is:

```bash
./scripts/run-pixel-10-pro-xl-init-boot-busybox-helper-delayed-lifecycle-probe.sh
```

  It reuses the same lifecycle runner but swaps in `WRAPPER_MODE=linger-busybox-helper-delayed-ps-with-build-prop`, which backgrounds a real helper executable at `/bin/expose-delayed-linger` instead of using a shell subshell in `/init`
- on live hardware, the run at `~/expose-build/images/pixel-init-boot-busybox-lifecycle-probe-linger-busybox-helper-delayed-ps-with-build-prop-ro.bootimage.build.id-20260414T112437Z.summary.txt` still returned to Android and preserved the control property `ro.bootimage.build.id=CP1A.260405.006`, but neither the early capture at `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T112555Z` nor the later capture at `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T112603Z` showed any live `busybox` process
- that rules out the wrapper subshell as the main culprit: both the delayed-subshell and delayed-helper variants fail the same way
- tightening that further, the same helper-delayed path also failed with `BUSYBOX_HELPER_DELAY_SECONDS=1` at `~/expose-build/images/pixel-init-boot-busybox-lifecycle-probe-linger-busybox-helper-delayed-ps-with-build-prop-ro.bootimage.build.id-20260414T120451Z.summary.txt`, with no live `busybox` process in either `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T120610Z` or `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T120619Z`
- the same helper-indirection path also failed with `BUSYBOX_HELPER_DELAY_SECONDS=0` at `~/expose-build/images/pixel-init-boot-busybox-lifecycle-probe-linger-busybox-helper-delayed-ps-with-build-prop-ro.bootimage.build.id-20260414T120731Z.summary.txt`; the control property still changed, but there was no live `busybox` process in either `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T120849Z` or `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T120856Z`
- the native-ELF control for that hypothesis is:

```bash
./scripts/run-pixel-10-pro-xl-init-boot-busybox-elf-helper-delayed-lifecycle-probe.sh
```

  It reuses the same lifecycle runner but swaps in `WRAPPER_MODE=linger-busybox-elf-helper-delayed-ps-with-build-prop`, which compiles a tiny static AArch64 ELF helper at `/bin/expose-delayed-linger` that sleeps for the requested delay and then `exec`s `/bin/busybox sleep 180` with no shell interpreter in the helper path
- on live hardware, the `BUSYBOX_HELPER_DELAY_SECONDS=0` native-ELF run at `~/expose-build/images/pixel-init-boot-busybox-lifecycle-probe-linger-busybox-elf-helper-delayed-ps-with-build-prop-ro.bootimage.build.id-20260414T212254Z.summary.txt` returned to Android, preserved the control property `ro.bootimage.build.id=CP1A.260405.006`, and showed the same BusyBox PID `148` in both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T212413Z` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T212423Z`
- that is the first proof on this Pixel that a custom static native AArch64 helper can survive this wrapper path, as long as it immediately hands off into the known-good BusyBox linger
- the same native-ELF helper then failed with `BUSYBOX_HELPER_DELAY_SECONDS=1` at `~/expose-build/images/pixel-init-boot-busybox-lifecycle-probe-linger-busybox-elf-helper-delayed-ps-with-build-prop-ro.bootimage.build.id-20260414T212813Z.summary.txt`; although the control property still changed, neither `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T212931Z` nor `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T212940Z` showed any live `busybox` process
- the same native-ELF helper also failed with `BUSYBOX_HELPER_DELAY_SECONDS=20` at `~/expose-build/images/pixel-init-boot-busybox-lifecycle-probe-linger-busybox-elf-helper-delayed-ps-with-build-prop-ro.bootimage.build.id-20260414T212541Z.summary.txt`; again the control property still changed, but neither `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T212659Z` nor `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260414T212707Z` showed any live `busybox` process
- the next control removed the BusyBox handoff entirely:

```bash
./scripts/run-pixel-10-pro-xl-init-boot-native-linger-lifecycle-probe.sh
```

  It reuses the same two-point lifecycle runner but swaps in `WRAPPER_MODE=linger-native-elf-ps-with-build-prop`, which backgrounds a tiny static AArch64 process at `/bin/expose-native-linger` that simply sleeps for the requested delay and then lingers for 180 seconds with no BusyBox handoff
- on live hardware, the immediate run with `NATIVE_LINGER_DELAY_SECONDS=0` at `~/expose-build/images/pixel-init-boot-native-linger-lifecycle-probe-linger-native-elf-ps-with-build-prop-ro.bootimage.build.id-20260415T011202Z.summary.txt` returned to Android, preserved the control property, and captured `expose-native-linger` itself as PID `129`, parent PID `1`, in both the early evidence bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T011235Z` and the late bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T011300Z`
- the same custom native linger process also survived with `NATIVE_LINGER_DELAY_SECONDS=1` at `~/expose-build/images/pixel-init-boot-native-linger-lifecycle-probe-linger-native-elf-ps-with-build-prop-ro.bootimage.build.id-20260415T011403Z.summary.txt`, again with the same PID `137` present in both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T011438Z` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T011502Z`
- and it still survived with `NATIVE_LINGER_DELAY_SECONDS=20` at `~/expose-build/images/pixel-init-boot-native-linger-lifecycle-probe-linger-native-elf-ps-with-build-prop-ro.bootimage.build.id-20260415T011602Z.summary.txt`, with the same PID `149` present in both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T011636Z` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T011700Z`
- that is the strongest current isolation result: later boot-phase delay by itself is not the thing that kills persistence on this Pixel; a custom native payload survives even with `20s` delay, while the delayed BusyBox-handoff shapes still lose the later BusyBox process before capture
- the next side-effect probe reuses the same lifecycle runner through:

```bash
./scripts/run-pixel-10-pro-xl-init-boot-native-tmp-marker-probe.sh
```

  It keeps the proven `linger-native-elf-tmp-marker-with-build-prop` image shape, but the native helper now encodes its filesystem result into its kernel `comm` name so failures do not depend on whether the marker file is later visible from ordinary `adb shell`
- the tightened `/tmp` rerun at `~/expose-build/images/pixel-init-boot-native-tmp-marker-probe-linger-native-elf-tmp-marker-with-build-prop-ro.bootimage.build.id-20260415T014026Z.summary.txt` still returned to Android, preserved `[ro.bootimage.build.id]: [CP1A.260405.006]`, and kept `expose-native-marker` alive in both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T014059Z` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T014124Z`, but by the late capture its process status had changed to `Name:\tenm_dir_2`
- that `enm_dir_2` state means the helper's own `stat()` of the parent directory failed with `ENOENT` before it even attempted `open()`, which is stronger than the earlier `enm_opn_2` result from `~/expose-build/images/pixel-init-boot-native-tmp-marker-probe-linger-native-elf-tmp-marker-with-build-prop-ro.bootimage.build.id-20260415T013619Z.summary.txt`
- the important mismatch is that the same evidence bundle still showed `/tmp` mounted for that surviving process as `tmpfs /tmp rw,seclabel`, so from this payload's point of view the later Android-visible mount exists in the mount table but still does not resolve as a normal path lookup target
- the same pattern held for `/metadata`: the run at `~/expose-build/images/pixel-init-boot-native-tmp-marker-probe-linger-native-elf-tmp-marker-with-build-prop-ro.bootimage.build.id-20260415T014314Z.summary.txt` again preserved the control property and kept the helper alive, but its late status was again `Name:\tenm_dir_2` even though `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T014413Z/native-marker-proc-mountinfo.txt` still showed `/metadata` mounted rw from `/dev/block/sda10`
- `/dev` also behaved like those later Android mountpoints rather than like `/`: the run at `~/expose-build/images/pixel-init-boot-native-tmp-marker-probe-linger-native-elf-tmp-marker-with-build-prop-ro.bootimage.build.id-20260415T020639Z.summary.txt` again preserved the control property and kept the helper alive, but its late status was `Name:\tenm_dir_2` even though `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T020737Z/native-marker-proc-mountinfo.txt` showed `/dev` mounted rw as `tmpfs`
- `/bin` behaved the same way: the run at `~/expose-build/images/pixel-init-boot-native-tmp-marker-probe-linger-native-elf-tmp-marker-with-build-prop-ro.bootimage.build.id-20260415T020922Z.summary.txt` again kept the helper alive and preserved the control property, but its late status was still `Name:\tenm_dir_2`
- the root-path control at `~/expose-build/images/pixel-init-boot-native-tmp-marker-probe-linger-native-elf-tmp-marker-with-build-prop-ro.bootimage.build.id-20260415T014547Z.summary.txt` changed the failure mode in the useful way: targeting `/.expose-native-marker.txt` left the late process status at `Name:\tenm_opn_13`, which means `/` itself resolved from the helper's rootfs view, but the actual file create at the top-level root failed later with `EACCES`
- the final alias check against `/first_stage_ramdisk` at `~/expose-build/images/pixel-init-boot-native-tmp-marker-probe-linger-native-elf-tmp-marker-with-build-prop-ro.bootimage.build.id-20260415T021141Z.summary.txt` resolved like `/` rather than like `/tmp` or `/dev`: its late status was `Name:\tenm_opn_13`, which means `/first_stage_ramdisk` is a reachable alias in the helper's lookup world, but creates there still fail with `EACCES`
- that is the current filesystem boundary for the surviving native payload: `/` and `/first_stage_ramdisk` resolve but are not writable, while `/tmp`, `/metadata`, `/dev`, and `/bin` all appear in mountinfo yet still fail earlier with `ENOENT` at parent-directory lookup time; the next side-effect branch should therefore move away from ordinary file creation and toward non-filesystem effects or existing rootfs aliases that do not require new path creation
- the next bridge toward a real userspace handoff was a delayed custom native stage1->stage2 exec probe through:

```bash
./scripts/run-pixel-10-pro-xl-init-boot-native-handoff-lifecycle-probe.sh
```

  It uses `WRAPPER_MODE=handoff-native-elf-ps-with-build-prop`, starts `/bin/expose-native-stage1`, waits 20 seconds, then attempts to `exec` a second custom native binary as `expose-native-stage2`
- the first path-based handoff run at `~/expose-build/images/pixel-init-boot-native-handoff-lifecycle-probe-handoff-native-elf-ps-with-build-prop-ro.bootimage.build.id-20260415T030316Z.summary.txt` returned to Android, preserved `[ro.bootimage.build.id]: [CP1A.260405.006]`, and showed the expected early stage1 state in `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T030350Z`, but the late bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T030414Z` ended with `Name:\tenh1_ex_2`
- that `enh1_ex_2` state means the delayed `exec("/bin/expose-native-stage2", ...)` failed with `ENOENT`, which matches the earlier file-path probes
- a narrowed rerun with `NATIVE_STAGE2_EXEC_PATH=/first_stage_ramdisk/bin/expose-native-stage2` at `~/expose-build/images/pixel-init-boot-native-handoff-lifecycle-probe-handoff-native-elf-ps-with-build-prop-ro.bootimage.build.id-20260415T030602Z.summary.txt` still ended with `Name:\tenh1_ex_2`, so the later path-based handoff remained blocked even when it used the rootfs alias rather than the Android-looking `/bin` path
- the sharper follow-up is:

```bash
./scripts/run-pixel-10-pro-xl-init-boot-native-fexec-handoff-lifecycle-probe.sh
```

  It uses `WRAPPER_MODE=handoff-native-fexec-ps-with-build-prop`, opens stage2 immediately while path lookup still works, sleeps 20 seconds, then attempts `fexecve` on that already-open file descriptor
- on live hardware, the run at `~/expose-build/images/pixel-init-boot-native-fexec-handoff-lifecycle-probe-handoff-native-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T030955Z.summary.txt` again returned to Android, preserved the control property, and the early evidence bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T031029Z` showed `Name:\tehf1_wait`, which means the early `open("/bin/expose-native-stage2")` succeeded before the delay
- but the late evidence bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T031054Z` ended with `Name:\tehf1_fx_13`, which means the later `fexecve` itself failed with `EACCES`
- the immediate control changed that interpretation in the useful way: the same runner with `NATIVE_LINGER_DELAY_SECONDS=0` at `~/expose-build/images/pixel-init-boot-native-fexec-handoff-lifecycle-probe-handoff-native-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T031958Z.summary.txt` returned to Android, preserved the control property, and showed `expose-native-stage2` alive in both the early bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T032032Z` and the late bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T032057Z`
- that means delayed second-stage launch is possible in principle on this Pixel; the `fexecve` path itself is valid as long as the handoff happens immediately
- the 1-second threshold check at `~/expose-build/images/pixel-init-boot-native-fexec-handoff-lifecycle-probe-handoff-native-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T032209Z.summary.txt` then tightened the cliff sharply: both the early and late bundles ended with `Name:\tehf1_fx_13`, so even a `1s` delay is already enough to trip the later exec-time `EACCES` boundary
- the final filesystem-detachment control is:

```bash
./scripts/run-pixel-10-pro-xl-init-boot-native-memfd-handoff-lifecycle-probe.sh
```

  It uses `WRAPPER_MODE=handoff-native-memfd-ps-with-build-prop`, opens and copies stage2 into an anonymous memfd before the delay, then attempts delayed `fexecve` on the memfd rather than on the original file
- on live hardware, the run at `~/expose-build/images/pixel-init-boot-native-memfd-handoff-lifecycle-probe-handoff-native-memfd-ps-with-build-prop-ro.bootimage.build.id-20260415T032620Z.summary.txt` again returned to Android, preserved the control property, and the early bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T032655Z` showed `Name:\tehm1_wait`, which means the early source open, copy, and memfd preparation all succeeded before the delay
- but the late bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T032719Z` ended with `Name:\tehm1_fx_13`, so delayed `fexecve` still failed with `EACCES` even when the second-stage payload lived on an anonymous memfd
- the final control then removed the "distinct stage2 payload" variable itself:

```bash
./scripts/run-pixel-10-pro-xl-init-boot-native-self-fexec-lifecycle-probe.sh
```

  It uses `WRAPPER_MODE=handoff-native-self-fexec-ps-with-build-prop`, opens `/bin/expose-native-self-fexec` immediately, sleeps 20 seconds, then attempts `fexecve` back into that same already-open binary with an environment marker that switches it into its post-exec stage
- on live hardware, the run at `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T040416Z.summary.txt` again returned to Android, preserved the control property, and the early bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T040450Z` showed `Name:\tehs1_wait`, which means the self-binary open succeeded and the process reached the delayed handoff point
- but the late bundle `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T040514Z` ended with `Name:\tehs1_fx_13`, so the later delayed self-`fexecve` also failed with `EACCES`
- the threshold follow-up then tightened that result materially by adding millisecond-granularity delay control to the same self-`fexecve` path
- the `100 ms` run at `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T053942Z.summary.txt` preserved the control property and, crucially, both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T054016Z/native-self-fexec-proc-status.txt` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T054041Z/native-self-fexec-proc-status.txt` showed `Name:\tehs2_live`, so delayed self-`fexecve` still succeeds at `100 ms`
- the `500 ms` run at `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T054147Z.summary.txt` behaved the same way: both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T054221Z/native-self-fexec-proc-status.txt` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T054245Z/native-self-fexec-proc-status.txt` showed `Name:\tehs2_live`
- the `700 ms` run at `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T054830Z.summary.txt` tightened that further: both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T054904Z/native-self-fexec-proc-status.txt` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T054928Z/native-self-fexec-proc-status.txt` still showed `Name:\tehs2_live`
- the `750 ms` run at `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T060353Z.summary.txt` tightened that again: both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T060428Z/native-self-fexec-proc-status.txt` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T060452Z/native-self-fexec-proc-status.txt` still showed `Name:\tehs2_live`
- the `775 ms` run at `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T060543Z.summary.txt` also still succeeded: both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T060616Z/native-self-fexec-proc-status.txt` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T060640Z/native-self-fexec-proc-status.txt` showed `Name:\tehs2_live`
- the first `790 ms` run at `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T062014Z.summary.txt` unexpectedly failed, with both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T062047Z/native-self-fexec-proc-status.txt` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T062112Z/native-self-fexec-proc-status.txt` showing `Name:\tehs1_fx_13`
- the `795 ms` run at `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T062218Z.summary.txt` then succeeded, with both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T062252Z/native-self-fexec-proc-status.txt` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T062317Z/native-self-fexec-proc-status.txt` showing `Name:\tehs2_live`
- the rerun at `790 ms` in `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T062420Z.summary.txt` also succeeded, with both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T062454Z/native-self-fexec-proc-status.txt` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T062518Z/native-self-fexec-proc-status.txt` showing `Name:\tehs2_live`
- the `800 ms` run at `~/expose-build/images/pixel-init-boot-native-self-fexec-lifecycle-probe-handoff-native-self-fexec-ps-with-build-prop-ro.bootimage.build.id-20260415T055018Z.summary.txt` still remains the first consistent failure point: both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T055051Z/native-self-fexec-proc-status.txt` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T055116Z/native-self-fexec-proc-status.txt` showed `Name:\tehs1_fx_13`
- that is the current exec boundary on this Pixel: delayed self-`fexecve` works through at least `795 ms`, fails at `800 ms`, and the one `790 ms` failure means the edge has some run-to-run jitter right below the cliff
- static toolchain inspection then made one important constraint explicit: the Ubuntu AArch64 cross glibc here does **not** implement `fexecve` as a pure procfd wrapper
- disassembling `fexecve.o` out of `$(aarch64-linux-gnu-gcc -print-file-name=libc.a)` on the build machine shows it first issues raw syscall `281` with the exact `execveat(fd, "", argv, envp, AT_EMPTY_PATH)` shape, and only falls back to `__fd_to_filename` + `__execve` if that first call returns `ENOSYS`
- so the next controls split into two directions: a raw self-`execveat(AT_EMPTY_PATH)` helper, and an explicit `/proc/self/fd/N` helper
- the raw control was:

```bash
./scripts/run-pixel-10-pro-xl-init-boot-native-self-execveat-lifecycle-probe.sh
```

  It uses `WRAPPER_MODE=handoff-native-self-execveat-ps-with-build-prop`, opens `/bin/expose-native-self-execveat` immediately, sleeps for the configured millisecond delay, and then calls raw `execveat(fd, "", argv, envp, AT_EMPTY_PATH)` back into that same already-open binary with the same environment-stage marker used by the self-`fexecve` control
- the `0 ms` control run at `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T063516Z.summary.txt` again returned to Android and both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T063550Z/native-self-execveat-proc-status.txt` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T063614Z/native-self-execveat-proc-status.txt` showed `Name:\teha2_live`
- the first `800 ms` run at `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T063717Z.summary.txt` succeeded, with both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T063750Z/native-self-execveat-proc-status.txt` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T063815Z/native-self-execveat-proc-status.txt` showing `Name:\teha2_live`
- but the rerun at the same nominal `800 ms` delay in `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T072016Z.summary.txt` failed, with both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T072050Z/native-self-execveat-proc-status.txt` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T072115Z/native-self-execveat-proc-status.txt` showing `Name:\teha1_ex_13`
- the `900 ms` run at `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T064216Z.summary.txt` failed too: both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T064250Z/native-self-execveat-proc-status.txt` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T064315Z/native-self-execveat-proc-status.txt` showed `Name:\teha1_ex_13`
- the `950 ms` run at `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T064421Z.summary.txt` also failed the same way, with both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T064454Z/native-self-execveat-proc-status.txt` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T064519Z/native-self-execveat-proc-status.txt` showing `Name:\teha1_ex_13`
- the `1000 ms` run at `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T063938Z.summary.txt` had already failed in the same way, with both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T064012Z/native-self-execveat-proc-status.txt` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T064036Z/native-self-execveat-proc-status.txt` showing `Name:\teha1_ex_13`
- the explicit procfd control was:

```bash
./scripts/run-pixel-10-pro-xl-init-boot-native-self-proc-fd-lifecycle-probe.sh
```

  It uses `WRAPPER_MODE=handoff-native-self-proc-fd-ps-with-build-prop`, opens `/bin/expose-native-self-proc-fd` immediately, sleeps for the configured millisecond delay, and then calls plain `execve("/proc/self/fd/<fd>", argv, envp)` with the same environment-stage marker
- the `0 ms` procfd control run at `~/expose-build/images/pixel-init-boot-native-self-proc-fd-lifecycle-probe-handoff-native-self-proc-fd-ps-with-build-prop-ro.bootimage.build.id-20260415T071319Z.summary.txt` succeeded cleanly, with both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T071353Z/native-self-proc-fd-proc-status.txt` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T071417Z/native-self-proc-fd-proc-status.txt` showing `Name:\tehp2_live`
- the `800 ms` procfd run at `~/expose-build/images/pixel-init-boot-native-self-proc-fd-lifecycle-probe-handoff-native-self-proc-fd-ps-with-build-prop-ro.bootimage.build.id-20260415T071524Z.summary.txt` failed, with both `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T071558Z/native-self-proc-fd-proc-status.txt` and `~/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260415T071623Z/native-self-proc-fd-proc-status.txt` showing `Name:\tehp1_ex_13`
- the `1000 ms` procfd run at `~/expose-build/images/pixel-init-boot-native-self-proc-fd-lifecycle-probe-handoff-native-self-proc-fd-ps-with-build-prop-ro.bootimage.build.id-20260415T071728Z.summary.txt` also failed the same way
- that corrects the earlier over-interpretation: the `800 ms` region is not a clean stable bypass for raw `execveat`; it is a jittery delayed-exec cliff where raw self-`execveat`, explicit procfd `execve`, and self-`fexecve` all now show `EACCES` failures at or beyond the edge
- the current useful boundary is therefore: delayed self-`fexecve` works through at least `795 ms` and fails by `800 ms`; raw self-`execveat(AT_EMPTY_PATH)` is also unstable at `800 ms` and definitely fails by `900 ms`; explicit procfd `execve` fails at `800 ms`
- the next repeated-sweep step then checked whether raw self-`execveat` really has any stable success region around that edge by rerunning `790 ms`, `800 ms`, and `810 ms` several times
- both `790 ms` repeats at `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T074521Z.summary.txt` and `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T074716Z.summary.txt` failed with `Name:\teha1_ex_13`
- three fresh `800 ms` repeats at `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T074910Z.summary.txt`, `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T075104Z.summary.txt`, and `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T075259Z.summary.txt` also all failed with `Name:\teha1_ex_13`
- both `810 ms` repeats at `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T075454Z.summary.txt` and `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T075649Z.summary.txt` failed the same way
- so after repeated runs, the practical interpretation is stronger: the earlier raw-`execveat` `800 ms` success should be treated as an outlier, not as a stable pass point; on repeated fresh runs, raw self-`execveat` is failing throughout the `790-810 ms` region
- the next lower-threshold sweep then checked `760 ms`, `770 ms`, `775 ms`, and `780 ms`
- the two `760 ms` runs split: `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T080338Z.summary.txt` failed with `Name:\teha1_ex_13`, while `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T080533Z.summary.txt` succeeded with `Name:\teha2_live`
- both `770 ms` runs at `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T080728Z.summary.txt` and `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T080923Z.summary.txt` succeeded with `Name:\teha2_live`
- the `775 ms` band is mixed: `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T081529Z.summary.txt` failed with `Name:\teha1_ex_13`, but `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T081724Z.summary.txt` and `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T081917Z.summary.txt` both succeeded with `Name:\teha2_live`
- the `780 ms` band is also mixed: `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T081118Z.summary.txt` succeeded with `Name:\teha2_live`, while `~/expose-build/images/pixel-init-boot-native-self-execveat-lifecycle-probe-handoff-native-self-execveat-ps-with-build-prop-ro.bootimage.build.id-20260415T081313Z.summary.txt` failed with `Name:\teha1_ex_13`
- that makes the current practical threshold tighter: `770 ms` is the only clean repeated-success point so far; `775-780 ms` are mixed; `790+ ms` is repeated failure
- the Pixel runners now restore through `./scripts/fastboot-flash-pixel-10-pro-xl-init-boot.sh`, which wraps the generic flash helper with the explicit risk-ack flag and `mustang` product pinning so the build machine no longer inherits Nothing-phone defaults during Pixel restore
- on hosts with more than one attached Android / fastboot target, always export `ANDROID_SERIAL=<pixel-serial>` and `EXPECTED_FASTBOOT_PRODUCT=mustang` before running the flash/restore helpers; unqualified `fastboot` is unsafe once another device is already present on the host
- `avbtool` and `fakeroot` are required for this path

## Step 8.5: Minimum probe-success criterion

Do not move on to GPU Gate 1 just because a probe "did something."

The minimum acceptable success bar is:

- at least one reversible `fastboot boot` probe
- no persistent partition writes
- one recoverable breadcrumb from the probe, such as:
  - changed kernel command line in captured evidence
  - an early-init or kernel marker in filtered `logcat`
  - `pstore` / `last_kmsg` evidence tied to the probe
- clean return to stock Android or a clearly understood fastboot-visible failure mode

## Step 9: What to look for in the first probe

Success does **not** necessarily mean a visible shell on screen.

Useful early success signals include:

- the device returns to Android and leaves probe breadcrumbs in `logcat` or `pstore`
- the effective kernel command line changed in the expected way
- `pstore` contains panic evidence from the probe
- the probe proves which partition or image type actually controls early boot behavior

Failure signals include:

- immediate fallback to bootloader
- repeated bootloop with no evidence captured
- inability to restore stock state cleanly
- needing persistent flashing before basic observability exists

If you cannot explain what happened after a probe, the next step is better observability, not a more aggressive flash.

Operational note:

- if ordinary `adb` return plus `pstore` is still the only evidence path you have, observability remains imperfect
- until a serial/debug-accessory fallback is proven on real hardware, keep the Pixel probe track to **transient** `fastboot boot` experiments and do not let it escalate into casual persistent flashing

## Step 10: AVB custom key checkpoint

The Pixel's user-settable AVB root-of-trust path is one of its main advantages, but it is **not** an initial bring-up step.

Defer custom AVB key experiments until all of the following are true:

- factory-image restore is routine
- one real host-side proof-of-restore cycle has already succeeded
- locked vs unlocked state is documented on this device
- the boot chain and relevant partitions are understood
- you have a repeatable transient probe workflow

At that point, review AOSP's verified-boot device-state documentation before touching `avb_custom_key`.

## Suggested first-week output

By the end of the first serious Pixel session, the repo should have:

- one stock Android bundle
- one or more bootloader-state bundles
- one staged factory-image bundle
- one successful host-side proof-of-restore cycle back to stock
- one post-probe evidence bundle after a reversible experiment
- one explicit `present` / `absent` / `unclear` note for `avb_custom_key` or equivalent evidence
- enough notes to write the Pixel stock-findings LLP

That is already meaningful progress. Do not skip those steps just to chase a triangle demo early.
