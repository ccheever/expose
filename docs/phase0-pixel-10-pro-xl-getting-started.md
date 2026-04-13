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
- with that same mode fix in place, changing `ro.bootimage.build.tags` to `releaze-keys` also returns to Android, keeps the full bootimage-property family intact, and exposes the modified bootimage build-tags value in Android while `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` stay stock
- with that same mode fix in place, changing `ro.bootimage.build.version.incremental` to `15001964` also returns to Android, keeps the full bootimage-property family intact, and exposes the modified bootimage build-version value in Android while `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` stay stock
- with that same mode fix in place, changing `ro.product.bootimage.brand` to `foogle` also returns to Android, keeps the full bootimage-property family intact, and exposes the modified bootimage-brand value in Android while `ro.bootimage.build.uuid` stays stock
- with that same mode fix in place, changing `ro.product.bootimage.device` to `musxang` also returns to Android, keeps the full bootimage-property family intact, and exposes the modified bootimage-device value in Android while `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` stay stock
- with that same mode fix in place, changing `ro.product.bootimage.manufacturer` to `Foogle` also returns to Android, keeps the full bootimage-property family intact, and exposes the modified bootimage-manufacturer value in Android while `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` stay stock
- with that same mode fix in place, changing `ro.product.bootimage.name` to `mustxng` also returns to Android, keeps the full bootimage-property family intact, and exposes the modified bootimage-name value in Android while `ro.product.bootimage.brand` and `ro.bootimage.build.uuid` stay stock
- with that same mode fix in place, changing `ro.product.brand_for_attestation` to `foogle` also returns to Android and keeps the full bootimage-property family intact, but the runtime attestation property still reads back as stock `google`
- staged stock image inspection shows that the attestation properties also exist in later partition `build.prop` files (`product`, `system_ext`, `vendor`, `vendor_dlkm`, `system_dlkm`), so they are not good `init_boot` breadcrumbs
- `WRAPPER_MODE=aggressive` keeps the earlier mount/background/marker behavior for research, but that mode is currently known to fall back to fastboot on this device
- `ro.bootimage.build.uuid`, `ro.bootimage.build.id`, `ro.bootimage.build.tags`, `ro.bootimage.build.version.incremental`, `ro.product.bootimage.brand`, `ro.product.bootimage.device`, `ro.product.bootimage.manufacturer`, and `ro.product.bootimage.name` are now all proven Android-visible `init_boot` breadcrumbs on this device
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
