# LLP 0114: Nothing Phone Temporary Boot Probe Cross-Machine Plan

**Type:** Plan
**Status:** Active
**Systems:** Boot, Recovery, Build, Device Support, Operations
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-27
**Revised:** 2026-04-28
**Related:** LLP 0099, LLP 0103, LLP 0107, LLP 0110, LLP 0111, LLP 0112, LLP 0113

## Summary

This plan defines the next execution path for moving the recovered pink Nothing Phone (4a) Pro (`FroggerPro` / `A069P`) toward booting Expose-controlled software.

The key split is:

> **Build and repack boot artifacts on the Linux build machine. Operate the phone, run `fastboot boot`, and recover from failures on the Windows machine.**

That is the least awkward path because:

- Android boot-image tooling, kernel builds, `mkbootimg`, `unpack_bootimg`, `dtc`, Clang/LLVM, and shell evidence tooling are Linux-native.
- The phone is currently attached to Windows and the proven Qualcomm `9008` recovery route is Windows `NothingFlashTool` with the staged `25111Pro` service package.
- Windows can run `adb` / `fastboot` reliably enough for the device operation step, but it should not become the primary kernel build environment.

The immediate milestone is not "install Expose." It is:

> **Prove that a boot image built by our toolchain can be temporarily booted with `fastboot boot` and return the phone to stock Android.**

Only after that should we move to custom kernels, early userspace hooks, or persistent partition writes.

## Current Starting Point

As of 2026-04-27:

- the pink unit has been recovered from Qualcomm `9008` to stock Android / authorized `adb` per LLP 0113
- the bootloader is unlocked
- current Android slot is `_a`
- `fastboot boot` of the stock readback `boot_a` image succeeds and returns to Android
- post-boot Android reports `sys.boot_completed=1`
- verified boot state is `orange`
- `veritymode` remains `enforcing`

The successful temporary boot used:

```text
C:\Users\cchee\projects\expose\roms-etc\NothingPhoneUnbrickFiles\ReadBackFiles-pink-20260425-slot-a-bootchain\ReadBack_COM3_0x43cb8c00_boot_a_boot.img
```

Stock boot image facts:

- size: `100663296` bytes
- SHA-256: `ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87`
- Windows evidence bundle from the successful stock temporary boot: `roms-etc/pink-fastboot-boot-stock-bootimg-20260427-044410/`

This proves the most important operational point:

> The phone can execute a non-persistent boot image supplied over fastboot.

### Fresh stock boot-chain readback gate

Status: complete on 2026-04-28.

Before any `init_boot_a` restore drill or breadcrumb probe, the project wanted a fresh read-only Windows `NothingFlashTool` readback of the current stock boot-chain inputs.

That gate is now closed.

Fresh baseline artifacts:

- Android baseline: `roms-etc/pink-stock-android-baseline-20260428-001526/`
- fastboot baseline: `roms-etc/pink-stock-fastboot-baseline-20260428-001554/`
- readback archive: `roms-etc/NothingPhoneUnbrickFiles/ReadBackFiles-pink-20260428-0024-fresh-bootchain-readback/`
- log archive: `roms-etc/NothingPhoneUnbrickFiles/LogFiles-pink-20260428-0024-fresh-bootchain-readback/`

The readback archive includes:

- `init_boot_a`
- `boot_a`
- `vendor_boot_a`
- `dtbo_a`
- `vbmeta_a`
- `vbmeta_system_a`
- `vbmeta_vendor_a`
- accidental extra `vbmeta_system_b`

Critical comparison:

```text
fresh init_boot_a sha256 = 2c062e4af85a0a755dc0d82b63644e5cc29fc119fb7d31220555f4147f3db1e0
old   init_boot_a sha256 = 2c062e4af85a0a755dc0d82b63644e5cc29fc119fb7d31220555f4147f3db1e0
match = true
```

Fresh boot-chain hashes:

```text
ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87  boot_a
3dd46f9a9b85f84d00ed224f69552ac91115cb1f224241e5dd361d7a2d346ce2  dtbo_a
2c062e4af85a0a755dc0d82b63644e5cc29fc119fb7d31220555f4147f3db1e0  init_boot_a
9ed660e28de524d6d955ba84a57de99ce9ab7dafe65922c308c2429786d5b119  vbmeta_a
3fa706e9bdae1930b69ed5d72ae8d4f89875af92248ab3cb7ada21b499e68d7e  vbmeta_system_a
738731a9a02b08560579cdc5b857acf21f563e5926fcbb72f59a155a5bc75bc2  vbmeta_vendor_a
7a6b16e71ccfa4c5c071cd74a43d0beeccbf0c2bf0f177c4459f933ba47b0f36  vendor_boot_a
```

After the readbacks, the phone returned to normal Android ADB:

```text
sys.boot_completed=1
ro.boot.slot_suffix=_a
ro.boot.verifiedbootstate=orange
```

This improves confidence in a future stock no-op `init_boot_a` restore drill, because the current restore image is now freshly captured and byte-for-byte identical to the older known-good `init_boot_a`. It does **not** remove the gating around modified `init_boot` probes; it only closes the readback prerequisite.

## Host Roles

### Linux build machine

The Linux build machine owns:

- unpacking stock boot images
- no-op repacking
- building or assembling probe boot images
- building custom kernels
- computing artifact hashes
- writing artifact manifests
- producing LLP 0112-style build-side evidence bundles

Preferred build root:

```text
~/expose-build/
```

Preferred Nothing workspace under the build root:

```text
~/expose-build/firmware/nothing-4a-pro/
~/expose-build/images/
~/expose-build/probes/nothing-4a-pro/
```

Useful repo scripts already exist, but some assume the device is attached to Linux:

- `scripts/build-phase0-kernel.sh`
- `scripts/build-phase0-stock-kernel-probe-image.sh`
- `scripts/build-nothing-phone-boot-image.sh`
- `scripts/run-nothing-phone-stock-kernel-probe.sh`
- `scripts/fastboot-boot-nothing-phone-probe.sh`
- `scripts/collect-nothing-phone-probe-evidence.sh`

For this cross-machine plan, use the build portions on Linux and the device portions on Windows until we intentionally move USB device operations to Linux.

### Windows device bench

The Windows machine owns:

- keeping the phone visible over USB
- running `adb.exe` and `fastboot.exe`
- running temporary `fastboot boot` probes
- capturing Windows USB state
- preserving post-boot `adb` evidence
- running `NothingFlashTool` if the phone falls back to Qualcomm `9008`

Known-good tools:

```text
C:\Users\cchee\Android\platform-tools\adb.exe
C:\Users\cchee\Android\platform-tools\fastboot.exe
C:\Users\cchee\projects\expose\roms-etc\NothingPhoneUnbrickFiles\NothingFlashTool.exe
```

Do not move first device-operation attempts into WSL just to keep everything on one terminal. USB passthrough is an unnecessary variable while Windows native platform-tools are already working.

## Artifact Handoff

Large boot artifacts should not be committed to the repo.

The handoff unit from Linux to Windows is a small directory containing:

```text
<probe-label>/
  boot.img
  manifest.txt
  boot.img.sha256
  build.log
  inputs.txt
```

The manifest must include:

- probe label
- build timestamp
- repo commit used to build scripts
- Linux host name
- stock input image path
- stock input SHA-256
- output boot image SHA-256
- intended Windows command
- expected success condition
- rollback / recovery note

Recommended Windows inbox:

```text
C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\
```

That directory is local operational state, not source. Commit only scripts, docs, and small manifests when they are useful as project history.

## Milestone Ladder

### M1: Stock Temporary Boot

Status: complete on 2026-04-27.

Command used:

```powershell
C:\Users\cchee\Android\platform-tools\adb.exe reboot bootloader
C:\Users\cchee\Android\platform-tools\fastboot.exe boot "C:\Users\cchee\projects\expose\roms-etc\NothingPhoneUnbrickFiles\ReadBackFiles-pink-20260425-slot-a-bootchain\ReadBack_COM3_0x43cb8c00_boot_a_boot.img"
```

Acceptance:

- `fastboot boot` reports `OKAY`
- phone returns to Android
- `adb devices -l` reports `device`
- `sys.boot_completed=1`
- no Qualcomm `9008`

### M2: No-Op Repacked Boot Image

Status: complete on 2026-04-27.

Goal:

> Prove our unpack/repack tooling can produce a boot image the phone accepts.

Linux tasks:

1. Copy the known-good stock `boot_a` image to the Linux build machine.
2. Record its SHA-256 and size.
3. Unpack it with Android boot-image tooling.
4. Repack it without intentional semantic changes.
5. Produce `manifest.txt`, `boot.img.sha256`, and `build.log`.

Windows tasks:

1. Copy the repacked `boot.img` into the Windows probe inbox.
2. Capture `adb devices -l` before the run.
3. Run `adb reboot bootloader`.
4. Run `fastboot boot <repacked boot.img>`.
5. Wait for Android ADB to return.
6. Capture post-boot props and logs.

Acceptance:

- the repacked image temporarily boots
- Android returns to authorized `adb`
- build fingerprint remains stock
- slot remains `_a`
- `sys.boot_completed=1`

Stop condition:

- If a no-op repack does not boot, do not try a custom kernel. Fix the boot-image reconstruction first.

Outcome:

- artifact label: `noop-repack-001`
- repo commit: `070f86d5237eb90ac75fe0591f2ab52f13cc07d3`
- stock input SHA-256: `ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87`
- repacked output SHA-256: `b24e622c22b96c29fe4d74108c9ecea517552d356745c107b614aa062f77accd`
- input and output size: `100663296` bytes
- Mac-side execution evidence: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-bundles/20260427T210059Z-noop-repack-001-mac/`
- Windows evidence copy: `C:\Users\cchee\projects\expose\roms-etc\pink-probe-20260427T210059Z-noop-repack-001-mac\`

Observed result:

- `fastboot boot` reported `OKAY`
- Android returned to authorized `adb`
- `sys.boot_completed=1`
- slot remained `_a`
- build fingerprint remained `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2602042215:user/release-keys`

### M3: Boot-Image Metadata / Cmdline Marker Probe

Status: complete on 2026-04-27.

Goal:

> Prove a controlled boot-image change can be observed after a temporary boot.

Preferred first marker:

- a harmless boot-image metadata or cmdline marker, if the bootloader and Android logs expose it

Example marker:

```text
expose.probe=bootimg-marker-001
```

This may not be visible from unrooted Android because `/proc/cmdline` is permission-gated on this stock user build. If the marker cannot be observed in `logcat` or another available source, treat that as an observability limitation rather than a boot failure.

Acceptance:

- image boots temporarily
- Android returns to ADB
- at least one post-boot evidence source shows the marker, or the evidence bundle explicitly records why the marker was not observable

Stop condition:

- If adding a metadata/cmdline marker breaks boot, return to M2 and inspect the exact header fields that changed.

Outcome:

- artifact label: `bootimg-marker-001`
- cmdline marker: `expose.probe=bootimg-marker-001`
- repo commit: `070f86d5237eb90ac75fe0591f2ab52f13cc07d3`
- stock input SHA-256: `ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87`
- marker output SHA-256: `8b1ee3f56173c30f65ddd07643dd794b71667eede48379d7c2b36b8881458a1f`
- input and output size: `100663296` bytes
- Mac-side execution evidence: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-bundles/20260427T221355Z-bootimg-marker-001-mac/`

Observed result:

- `fastboot boot` reported `OKAY`
- Android returned to authorized `adb`
- `sys.boot_completed=1`
- slot remained `_a`
- build fingerprint remained `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2602042215:user/release-keys`
- marker was observed in Android-visible logs at `postboot/probe-marker-hits.txt`; `logcat-all.txt` and `logcat-filtered.txt` both exposed `expose.probe=bootimg-marker-001` in bootargs / kernel command line output

### M4: Kernel Printk Marker Probe

Status: diagnostic source-built kernel acceptance complete on 2026-04-28 UTC.

Goal:

> Prove that a kernel built by us can boot while still using stock Android userspace and stock `init_boot` / `vendor_boot`.

Preferred kernel marker:

- a tiny `pr_info()` breadcrumb in a low-risk init path

Avoid changing `CONFIG_LOCALVERSION` as the first marker unless module compatibility is understood. Changing the kernel release string can affect module vermagic and make failures harder to interpret.

Linux tasks:

1. Identify the closest matching kernel source and config for the recovered build.
2. Build an arm64 kernel image with minimal deltas.
3. Add one printk breadcrumb that does not change the kernel release string.
4. Assemble a boot image that preserves the stock boot image format and compatible metadata.
5. Record the source commit, config, diff, and output hash.

Windows tasks:

1. Run the image with `fastboot boot`.
2. Capture `logcat -b all -d`.
3. Look for the marker in kernel logs surfaced through Android logging.
4. Confirm Android returns to normal ADB.

Acceptance:

- temporary boot succeeds
- Android reaches `sys.boot_completed=1`
- marker appears in evidence, or absence is explained by logging access limitations
- no persistent partitions are changed

Stop condition:

- If Android does not return, use fastboot or the LLP 0113 recovery path before trying another custom kernel.

Outcome:

- status: source-built kernel now reaches Android with full ABI exports, but M4 acceptance remains blocked because Android does not reach `sys.boot_completed=1`
- stock kernel source baseline investigated: Android common kernel tag `android15-6.6-2025-07_r10`, commit `3637f4904cf55eb3e7eccb9d747d754a4e199740`, with stock release string `6.6.92-android15-8-g3637f4904cf5-ab13944661-4k`
- `bootimg-kprint-001`: source-built kernel with a `pr_info()` marker in `start_kernel()`, built with Ubuntu clang/lld 20; boot image SHA-256 `f68ed4e755e2fa6738e4d0ee22591ba02fdbe1aa56806e1491695e0d4529e9a5`
- `bootimg-kprint-002`: same marker rebuilt with Android clang `r510928`, exact `KBUILD_BUILD_USER=kleaf`, `KBUILD_BUILD_HOST=build-host`, stock timestamp, stock local version, and `KCFLAGS=-D__ANDROID_COMMON_KERNEL__`; boot image SHA-256 `c95ef8257d753bc6e53c0cca3fb356210bc63ea20f681afa63577662c4d13bb1`
- both source-built images returned `OKAY` from `fastboot boot`, Android returned to authorized `adb`, `sys.boot_completed=1`, slot remained `_a`, and the build fingerprint remained stock
- neither source-built image satisfied M4 acceptance: Android-visible evidence showed the installed stock kernel (`kleaf@build-host`, Android clang build `11368308`) and the printk marker was absent, indicating the custom source-built kernel did not reach Android evidence capture and the device subsequently booted the installed stock kernel
- `stock-kernel-string-001`: diagnostic boot image made by same-size patching the stock kernel payload string `kleaf@build-host` to `expose-kprint002`; boot image SHA-256 `cf31fe4f6d91eb7d339b1caa8e890feb25355d86d8b3bf3727b436b4ae15975c`
- the diagnostic image did satisfy the temporary-boot path: `fastboot boot` returned `OKAY`, Android returned to authorized `adb`, `sys.boot_completed=1`, slot remained `_a`, fingerprint remained stock, and `expose-kprint002` appeared in both `proc-version.txt` and `logcat-all.txt`
- common capture failures for `proc-cmdline`, `dmesg`, `pstore-ls`, and `proc-last-kmsg` were recorded as expected unrooted-user-build permission gaps
- combined evidence bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-bundles/20260427T225159Z-llp0114-m4-kernel-probes-mac/`
- build-machine evidence copy: `~/expose-build/firmware/nothing-4a-pro/probe-bundles/20260427T225159Z-llp0114-m4-kernel-probes-mac/`
- Windows evidence copy: `C:\Users\cchee\projects\expose\roms-etc\pink-probe-20260427T225159Z-llp0114-m4-kernel-probes-mac`
- follow-up audit found the likely reason the first two source-built kernels fell back before Android evidence capture: `bootimg-kprint-002` had only 1,842 `Module.symvers` lines and 6,272 missing vendor-boot module import references, because it used too narrow an ABI symbol list
- `bootimg-noop-allabi-001`: clean no-op source-built kernel from the same Android common commit, using Android clang `r510928`, stock build metadata, and all AOSP arm64 ABI symbol lists (`android/abi_gki_aarch64*` except `.stg` and `.allowed_breaks`); boot image SHA-256 `b8e2e263daa5bd9a55bf8db500e4f859f87c4b9999a88ae221492e8cd561d5b6`
- `bootimg-noop-allabi-001` kernel image SHA-256 was `47871b6b1884736e0337ff9de865162b360deec4b6c5b108ebd71889739ac5a2`, size `36,792,832` bytes, with 9,155 `Module.symvers` lines; remaining vendor-module unresolved references dropped to 1,669 and were mostly vendor-module-to-vendor-module symbols rather than generic GKI exports
- `bootimg-noop-allabi-001` artifact locations: Linux `~/expose-build/probes/nothing-4a-pro/bootimg-noop-allabi-001/`, Mac `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-noop-allabi-001/`, Windows `C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-noop-allabi-001\`
- `bootimg-noop-allabi-001` did execute the source-built kernel: `fastboot boot` returned `OKAY`, Android returned to authorized `adb`, `/proc/version` showed the source-built Android clang `11209041` kernel, the build fingerprint remained stock, and the slot remained `_a`
- `bootimg-noop-allabi-001` did not satisfy M4 acceptance: `sys.boot_completed` remained unset after a 240 second wait; logcat showed repeated framework restarts/watchdog traces and repeated `vendor.cnd` / `libcne.so` Scudo aborts before boot completed
- all-ABI follow-up evidence bundles: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260427T232903Z-bootimg-noop-allabi-001/` and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260427T232937Z/`
- module/build audit bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/kernel-build-audit/20260427T231119Z-module-build-inputs/`
- stock kernel IKCONFIG was extracted successfully from the stock kernel payload; the stock config and `bootimg-noop-allabi-001` config differed only in compiler build id, pahole version, localversion derivation, and `CONFIG_MODULE_SCMVERSION`; audit bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/kernel-build-audit/20260427T234425Z-stock-config-compare/`
- exact stock clang was staged from AOSP prebuilt commit `42d100b025eb5f4a41781348016c148e9e912cf9`; it reports `Android (11368308, +pgo, +bolt, +lto, +mlgo, based on r510928) clang version 18.0.0`, matching the stock `/proc/version`
- `bootimg-noop-clang11368308-001`: clean no-op all-ABI kernel rebuilt with the exact stock clang build id; kernel image SHA-256 `c3ae5a8914d89868cff4a39fca4569f9a2c5a18b363f48fe250becd977453373`, boot image SHA-256 `e40ebc39482addd983a01bfd3eca327390d19d53f1dbbbd7a28d4a905acf2d28`
- `bootimg-noop-clang11368308-001` artifact locations: Linux `~/expose-build/probes/nothing-4a-pro/bootimg-noop-clang11368308-001/`, Mac `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-noop-clang11368308-001/`, Windows `C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-noop-clang11368308-001\`
- `bootimg-noop-clang11368308-001` returned to ADB with a stock-identical `/proc/version`, but `sys.boot_completed` remained unset in the direct post-probe bundle; because the runtime version string intentionally matches stock, later `sys.boot_completed=1` evidence after the post-bootloader reboot is ambiguous and must not be counted as proof that the no-op source-built kernel itself completed boot
- `bootimg-noop-clang11368308-001` evidence bundles: direct post-probe `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T000126Z/`; later stock-identical completion `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T000717Z/`
- `bootimg-buildhost-marker-001`: exact-clang all-ABI rebuild with `KBUILD_BUILD_HOST=expose-0114` as a metadata-only marker; kernel image SHA-256 `aae1a08c3a8113b9894a840b319c075d75aafe94fbe7c54c8386a610393089f3`, boot image SHA-256 `faccd02ae8403a38bf36d7b817b0ad739e20adbcf4ad61393baae75639b34a97`
- `bootimg-buildhost-marker-001` artifact locations: Linux `~/expose-build/probes/nothing-4a-pro/bootimg-buildhost-marker-001/`, Mac `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-buildhost-marker-001/`, Windows `C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-buildhost-marker-001\`
- `bootimg-buildhost-marker-001` proved the exact-clang source-built kernel reaches Android evidence: `/proc/version` showed `kleaf@expose-0114`, the build fingerprint remained stock, and the slot remained `_a`
- `bootimg-buildhost-marker-001` still did not satisfy M4 acceptance: `sys.boot_completed` remained unset after the evidence wait, and logcat again showed repeated `vendor.cnd` / `libcne.so` Scudo aborts before boot completed; evidence bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T001537Z/`
- CNE/WLAN failure audit bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/cne-audit/20260428T002237Z-vendor-cnd/`
- the audit found `vendor.cnd` starts `/system/vendor/bin/cnd`; `libcne.so` imports NL80211/WLAN/QMI-facing libraries and `WifiQosProvider::initialize()` constructs a `CneDriverInterface`; when that initialization fails, cleanup calls `CneDriverInterface::~CneDriverInterface()` / `NetlinkInterface::~NetlinkInterface()`, matching the repeated Scudo abort backtrace in the blocked source-built probes
- log comparison narrowed the failure below CNE: `bootimg-buildhost-marker-001` logged `6lowpan : exports protected symbol lowpan_nhc_add` and repeated `rfkill : exports protected symbol rfkill_alloc`, did not log `qca_cld3_qca6750: Loading driver v5.2.1.123K`, and later had `wificond: NL80211_CMD_GET_PROTOCOL_FEATURES failed`; stock boot had no protected-export rejections and did load `qca_cld3_qca6750`
- kernel module loader audit showed `CONFIG_MODULE_SIG_PROTECT=y`; under Android GKI protected exports, modules considered unsigned cannot import or export protected symbols, so stock vendor/system modules signed for the OEM stock kernel are treated as unsigned by a source-built kernel with a different generated signing key
- `bootimg-sigprotect-off-001`: exact-clang all-ABI rebuild from Android common commit `3637f4904cf55eb3e7eccb9d747d754a4e199740` with diagnostic config delta `CONFIG_MODULE_SIG_PROTECT=n` and marker `KBUILD_BUILD_HOST=expose-sigprot`; kernel image SHA-256 `4f03281ab7121698fbb70fdad28444dec278bfd57e0bf56f83cc4b972d551834`, boot image SHA-256 `7782d9d77bb4d4a8a6458bc0ee3c038657913ab2dce32d35e83929987249d1f8`
- `bootimg-sigprotect-off-001` artifact locations: Linux `~/expose-build/probes/nothing-4a-pro/bootimg-sigprotect-off-001/`, Mac `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-sigprotect-off-001/`
- `bootimg-sigprotect-off-001` satisfied M4 acceptance: `fastboot boot` returned `OKAY`, Android returned to authorized ADB, `sys.boot_completed=1`, slot remained `_a`, current stock build fingerprint remained `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2602042215:user/release-keys`, and `/proc/version` showed `kleaf@expose-sigprot`
- `bootimg-sigprotect-off-001` logcat showed the expected WLAN recovery path: no `exports protected symbol` lines, `qca_cld3_qca6750: Loading driver v5.2.1.123K`, `wlan_hdd_state wlan major(472) initialized`, `cnss-daemon: nl80211 response handler invoked`, and `wificond: createClientInterface: wiphy_index 0 iface_name wlan0`; `cnd`, `cnss-daemon`, and `wificond` were running after boot
- `bootimg-sigprotect-off-001` evidence bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T004501Z-bootimg-sigprotect-off-001/`

Interpretation:

- the temporary-boot handoff, boot image assembly, AVB footer restoration, and kernel payload replacement path are working
- source-built kernels must preserve the broad arm64 ABI export whitelist; the narrower Nothing-only ABI list is not compatible with this stock vendor module set
- exact stock clang and stock-extracted config remove the obvious compiler/config mismatch, but do not by themselves clear the userspace boot-completion blocker when `CONFIG_MODULE_SIG_PROTECT=y`
- stock-identical no-op builds are useful for narrowing inputs but are poor runtime proof because `/proc/version` cannot distinguish them from the installed stock kernel after a reboot fallback
- the earlier `vendor.cnd` / `libcne.so` Scudo loop was downstream of WLAN/NL80211 bring-up failing because protected-export module loading rejected stock modules under the source-built kernel's non-OEM module signing key
- `CONFIG_MODULE_SIG_PROTECT=n` is not yet a final product policy, but it proves an observable source-built kernel can temporarily boot this device to stock Android completion when the protected-export signing mismatch is removed
- M4 is unblocked; the next kernel work should keep the observable `KBUILD_BUILD_HOST` marker and either carry this diagnostic config delta deliberately or choose a production-compatible module signing / stock-module strategy before any persistent boot-chain experiment

### M5: Controlled Kernel Delta

Status: complete on 2026-04-28 UTC.

Goal:

> Make a small real kernel change while preserving the stock Android boot path.

Candidate deltas:

- enable a diagnostic config that does not affect ABI-sensitive vendor modules
- add additional early printk breadcrumbs
- add debugfs or trace instrumentation only if accessible and low-risk

Do not start with:

- large defconfig rewrites
- mainline kernel replacement
- vendor module ABI changes
- display/touch driver rewrites

Acceptance:

- temporary boot succeeds
- Android reaches ADB
- the intended delta is observable
- evidence bundle is complete

Outcome:

- `bootimg-m5-prinfo-001`: exact-clang all-ABI rebuild from Android common commit `3637f4904cf55eb3e7eccb9d747d754a4e199740`, carrying the known-booting diagnostic config delta `CONFIG_MODULE_SIG_PROTECT=n`, `KBUILD_BUILD_HOST=expose-m5-prinfo`, and one source delta in `init/main.c`
- source delta: `pr_info("expose.m5.prinfo.001: start_kernel reached controlled delta\n");` inserted immediately after the stock `linux_banner` notice in `start_kernel()`; recorded diff: `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-m5-prinfo-001/kernel-source.diff`
- kernel image SHA-256: `8878ab7b41c6e3168ddc9be7e9313e03e83d9c4ea4506fced268e94ff27647ef`
- boot image SHA-256: `e756f1418705fa1e652f5eb0c58b320b09f334c91fa2792ee69caa9581f7b0d4`
- artifact locations: Linux `~/expose-build/probes/nothing-4a-pro/bootimg-m5-prinfo-001/`, Mac `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-m5-prinfo-001/`
- execution evidence bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T010621Z-bootimg-m5-prinfo-001/`
- observed result: `fastboot boot` returned `OKAY`, Android returned to authorized ADB, `sys.boot_completed=1`, slot remained `_a`, verified boot state remained `orange`, and the current stock build fingerprint remained `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2602042215:user/release-keys`
- `/proc/version` showed `Linux version 6.6.92-android15-8-g3637f4904cf5-ab13944661-4k+ (kleaf@expose-m5-prinfo) ...`, proving the observable source-built M5 kernel stayed active through evidence capture
- logcat observed the source marker at early kernel log line 15: `expose.m5.prinfo.001: start_kernel reached controlled delta`
- WLAN/module path remained healthy: logcat showed `qca_cld3_qca6750: Loading driver v5.2.1.123K`, `wlan_hdd_state wlan major(475) initialized`, `cnss-daemon: nl80211 response handler invoked`, and `wificond: createClientInterface: wiphy_index 0 iface_name wlan0`; no protected-export rejection lines were observed
- `cnd`, `cnss-daemon`, and `wificond` were running after boot; the remaining fatal log lines were `qti-testscripts` / `vendor-qti-testscripts` SELinux context failures already seen on the passing diagnostic path, not the earlier `vendor.cnd` / `libcne.so` Scudo loop
- follow-up reproducibility step: `scripts/build-nothing-phone-source-kernel-boot-probe.sh` now turns the passing source-kernel probe shape into a repo script that creates a detached kernel worktree, applies an optional `pr_info()` marker or patch, builds with the exact stock clang, keeps the all-ABI whitelist, optionally disables `CONFIG_MODULE_SIG_PROTECT`, restores the stock boot AVB footer, and emits the standard handoff files
- `bootimg-m5-script-001`: first end-to-end validation of that script, using `PRINFO_MARKER=expose.m5.script.001` and `KBUILD_BUILD_HOST=expose-m5-script`; kernel image SHA-256 `02d92ee131f9b9490a55ecdfbe7101d60e3450ab58edb5e99c6b04bf707ae735`, boot image SHA-256 `0a1b0d46431df4701602ddfcabaf36d6287657a1ab4aaf9038e73af872132f1a`
- `bootimg-m5-script-001` artifact locations: Linux `~/expose-build/probes/nothing-4a-pro/bootimg-m5-script-001/`, Mac `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-m5-script-001/`
- `bootimg-m5-script-001` execution evidence bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T011559Z-bootimg-m5-script-001/`
- scripted-probe observed result: `fastboot boot` returned `OKAY`, Android returned to authorized ADB, `sys.boot_completed=1`, slot remained `_a`, `/proc/version` showed `kleaf@expose-m5-script`, and logcat observed `expose.m5.script.001: start_kernel reached controlled delta`; WLAN/NL80211 and `cnd`/`cnss-daemon`/`wificond` remained healthy
- `scripts/kernel-patches/nothing-phone-module-sigprotect-diagnostics.patch`: temporary Android GKI module-loader instrumentation that logs module `sig_ok` under `CONFIG_MODULE_SIG_PROTECT=y` and logs protected import/export denials
- `bootimg-modsigdiag-001`: scripted diagnostic build using the exact-clang all-ABI source baseline, `KBUILD_BUILD_HOST=expose-modsigdiag`, `PRINFO_MARKER=expose.modsigdiag.001`, the module-loader diagnostics patch, and preserved `CONFIG_MODULE_SIG_PROTECT=y`; kernel image SHA-256 `f54d2f9d394308da8136f2e83b15d3441c7d0e39d5e8efce02570f955def1122`, boot image SHA-256 `ebe9b17ef2dd66d00844a31bcd548fbb2e372894ede29effeefcae7477eebe1e`
- `bootimg-modsigdiag-001` artifact locations: Linux `~/expose-build/probes/nothing-4a-pro/bootimg-modsigdiag-001/`, Mac `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-modsigdiag-001/`
- `bootimg-modsigdiag-001` evidence bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T012428Z-bootimg-modsigdiag-001/`
- diagnostic result: `fastboot boot` returned `OKAY` and Android returned to ADB on slot `_a`, but `sys.boot_completed` remained unset as expected; `/proc/version` showed `kleaf@expose-modsigdiag`
- the diagnostic logs showed `expose.modsig.diag module sig_ok=0 module_sig_protect=1` for 99 loaded modules and no `sig_ok=1` module hits; `rfkill` was rejected twice for exporting protected symbol `rfkill_alloc` with `mod_sig_ok=0`; no protected import-denial lines were observed before capture
- the same downstream failure reproduced: `qca_cld3_qca6750` did not load, `wificond` logged `NL80211_CMD_GET_PROTOCOL_FEATURES failed`, and `vendor.cnd` re-entered the `libcne.so` Scudo crash loop before boot completion
- after capture, a normal reboot returned the phone to installed stock Android with `sys.boot_completed=1`, slot `_a`, stock fingerprint, and `/proc/version` showing `kleaf@build-host`
- production-compatible stock-cert follow-up: `rfkill.ko` from the OTA `system_dlkm` image carried a PKCS#7 module signature naming `CN=Build time autogenerated kernel key` with serial `5C57A2C535535B17561BC5B5035D2F5DF87E5CAB`, but no embedded certificate; scanning the stock boot kernel's built-in X.509 list found the matching cert at kernel image offset `0x20a9b00`
- extracted stock module-signing certificate: Linux `~/expose-build/firmware/nothing-4a-pro/module-signing-certs/from-stock-kernel/cert-00-020a9b00.pem`, Mac `/Users/ccheever/expose-build/firmware/nothing-4a-pro/module-signing-certs/from-stock-kernel/cert-00-020a9b00.pem`; DER SHA-256 `f24e19401d2edce015dcdbba4264d6f3117f250b1b6ad78e8609fecf950f4301`, PEM SHA-256 `901e3b8b74caa726c418e6b646ac3fa77fcbcd900975e2acc1693e63abababb8`, X.509 SHA-256 fingerprint `F2:4E:19:40:1D:2E:DC:E0:15:DC:DB:BA:42:64:D6:F3:11:7F:25:0B:1B:6A:D7:8E:86:09:FE:CF:95:0F:43:01`
- `scripts/build-nothing-phone-source-kernel-boot-probe.sh` now accepts `SYSTEM_TRUSTED_KEYS=/path/to/cert.pem` and records the trusted-key path, file hash, X.509 fingerprint, and subject in `inputs.txt` and `manifest.txt`
- `bootimg-stockcert-001`: scripted exact-clang all-ABI source build with preserved `CONFIG_MODULE_SIG_PROTECT=y`, `CONFIG_SYSTEM_TRUSTED_KEYS` set to the extracted stock cert, `KBUILD_BUILD_HOST=expose-stockcert`, `PRINFO_MARKER=expose.stockcert.001`, and the module-loader diagnostics patch; kernel image SHA-256 `9a8437ce9a2c0968a99022646d65a3ea5d3519b665bd1eb72349b7e40d37ca14`, boot image SHA-256 `724cf77e0bad0ae2903516b8e5f370b3d17b08211cdb25ea7404df71ab9b0027`
- `bootimg-stockcert-001` artifact locations: Linux `~/expose-build/probes/nothing-4a-pro/bootimg-stockcert-001/`, Mac `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-stockcert-001/`
- `bootimg-stockcert-001` evidence bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T014412Z-bootimg-stockcert-001/`
- `bootimg-stockcert-001` satisfied M5 acceptance without disabling protected module signing: `fastboot boot` returned `OKAY`, Android returned to authorized ADB, `sys.boot_completed=1`, slot remained `_a`, current stock build fingerprint remained `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2602042215:user/release-keys`, and `/proc/version` showed `kleaf@expose-stockcert`
- stock-cert diagnostics showed two built-in X.509 certs loaded at boot, `rfkill` changed to `expose.modsig.diag module sig_ok=1 module_sig_protect=1`, and there were zero protected import/export denial lines; 89 stock `system_dlkm` modules logged `sig_ok=1`, while unsigned vendor modules still logged `sig_ok=0` but no longer blocked boot
- WLAN/NL80211 and CNE recovered on the stock-cert path: `qca_cld3_qca6750` loaded, `wificond` did not log `NL80211_CMD_GET_PROTOCOL_FEATURES failed`, and the previous `vendor.cnd` / `libcne.so` Scudo loop did not recur
- after stock-cert capture, a normal reboot returned the phone to installed stock Android with `sys.boot_completed=1`, slot `_a`, stock fingerprint, and `/proc/version` showing `kleaf@build-host`
- `bootimg-stockcert-clean-001`: minimal scripted source build using the same stock cert path but no module-loader diagnostics patch and no `pr_info` source marker; the only runtime marker was `KBUILD_BUILD_HOST=expose-stockcert-clean`, and `kernel-source.diff` was empty
- `bootimg-stockcert-clean-001` kernel image SHA-256 `d0d3aa63d5336a604f599a51fd162a53c32405177b97df41d2011023bcd924da`; boot image SHA-256 `f609233de0d7c32b3814abac80463e3451b778760f072c79a97c688112d2510d`
- `bootimg-stockcert-clean-001` artifact locations: Linux `~/expose-build/probes/nothing-4a-pro/bootimg-stockcert-clean-001/`, Mac `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-stockcert-clean-001/`
- `bootimg-stockcert-clean-001` evidence bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T042839Z-bootimg-stockcert-clean-001/`
- `bootimg-stockcert-clean-001` satisfied the clean temporary-boot acceptance path: `fastboot boot` returned `OKAY`, Android returned to authorized ADB, `sys.boot_completed=1`, slot remained `_a`, current stock build fingerprint remained `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2602042215:user/release-keys`, and `/proc/version` showed `kleaf@expose-stockcert-clean`
- clean stock-cert logs loaded two built-in X.509 certs and had zero `exports protected symbol`, zero `imports protected symbol`, zero `NL80211_CMD_GET_PROTOCOL_FEATURES failed`, zero `vendor.cnd` Scudo aborts, and zero `CANNOT LINK EXECUTABLE` lines; WLAN/NL80211 came up with `qca_cld3_qca6750: Loading driver v5.2.1.123K`, `wlan_hdd_state wlan major(475) initialized`, `cnss-daemon: nl80211 response handler invoked`, and `wificond: createClientInterface: wiphy_index 0 iface_name wlan0`
- after clean stock-cert capture, a normal reboot returned the phone to installed stock Android with `sys.boot_completed=1`, slot `_a`, stock fingerprint, and `/proc/version` showing `kleaf@build-host`

Interpretation:

- the first real source-built kernel delta has passed the temporary-boot acceptance path
- the passing source-kernel build path is now reproducible from a repo script rather than an ad hoc terminal transcript
- continuing with temporary boot probes is now reasonable for small, reviewable kernel instrumentation changes, as long as the build keeps the all-ABI export whitelist and deliberately handles the module-signing/protected-export issue
- the protected-export failure is now proven and mitigated as a module trust problem, not merely an ABI-list problem: adding the stock boot kernel's module-signing public cert to `CONFIG_SYSTEM_TRUSTED_KEYS` restores `sig_ok=1` for stock `system_dlkm` modules such as `rfkill` while leaving `CONFIG_MODULE_SIG_PROTECT=y`
- `bootimg-stockcert-clean-001` is the current best temporary-boot baseline for source-kernel work: production-compatible module protection remains enabled, source diffs are empty, and the runtime marker is limited to build metadata
- persistent `boot_a` write and restore has now been tested as a separate drill; persistent `init_boot` or `vendor_boot` writes are still outside this milestone. The next risk boundary is deciding whether M6 early-userspace work is worth crossing and, if so, designing it around this clean stock-cert kernel baseline.

### Persistent `boot_a` Flash/Restore Drill

Goal:

> Prove that ordinary persistent `boot_a` writes and stock restore work before considering persistent early-userspace partitions.

Result:

- drill label: `persistent-boot-a-flash-restore-001`
- evidence bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/persistent-boot-drill/20260428T060951Z-persistent-boot-a-flash-restore-001/`
- pre-write Android stock-state bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state/20260428T060951Z/`
- pre-write bootloader-state bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T060954Z-pre-persistent-boot-a-flash-restore-001/`
- persistent source image: `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-stockcert-clean-001/boot.img`, SHA-256 `f609233de0d7c32b3814abac80463e3451b778760f072c79a97c688112d2510d`
- stock restore image: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/ReadBack_COM3_0x43cb8c00_boot_a_boot.img`, SHA-256 `ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87`
- source flash command result: `fastboot flash boot_a` sent `98304 KB`, wrote `boot_a` `OKAY`, and Android returned with `sys.boot_completed=1`, slot `_a`, stock build fingerprint, and `/proc/version` `kleaf@expose-stockcert-clean`
- source-installed evidence bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T061039Z/`
- stock restore command result: `fastboot flash boot_a` sent `98304 KB`, wrote `boot_a` `OKAY`, and Android returned with `sys.boot_completed=1`, slot `_a`, stock build fingerprint, and `/proc/version` `kleaf@build-host`
- post-restore Android stock-state bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state/20260428T061123Z/`
- post-restore bootloader-state bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T061137Z-post-persistent-boot-a-flash-restore-001/`

Interpretation:

- the Mac USB + fastboot path can perform a persistent `boot_a` flash and stock restore on this unlocked unit
- the clean stock-cert source kernel is safe enough for persistent `boot_a` logistics drills, not just `fastboot boot`
- this does not reduce the M6 `init_boot` risk: `boot_a` contains the kernel, while `init_boot_a` owns the generic ramdisk and remains the partition associated with the earlier brick

### M6: Early Userspace / init_boot Gate

Goal:

> Decide whether and how to run Expose-controlled early userspace.

This is the dangerous boundary. On this Android generation, the generic ramdisk path lives in `init_boot`, and the original brick likely came from a bad persistent `init_boot` experiment.

Before M6:

- M2 must pass
- M4 or M5 should pass
- the Windows recovery path from LLP 0113 must be ready
- a fresh Android baseline must be captured
- a fresh fastboot `getvar all` capture must be captured
- the exact `init_boot` image to be written must be archived with hashes
- the operator must explicitly accept possible Qualcomm `9008` recovery

Open question:

- Is there any non-persistent way on this device to override or supplement `init_boot` ramdisk behavior?

M6 gate attempt, 2026-04-28:

- fresh Android baseline before the gate: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state/20260428T043253Z/`
- fresh fastboot state before the gate: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T043304Z-pre-m6-init-boot-gate-001/`
- exact live `init_boot_a` could not be archived from the Mac: `fastboot fetch init_boot_a` failed with `Device does not support fetch command` in `/Users/ccheever/expose-build/firmware/nothing-4a-pro/init-boot-live-fetch/20260428T044020Z-pre-m6/`, and normal `adb shell dd if=/dev/block/by-name/init_boot_a` failed with `Permission denied`
- therefore the persistent M6 write gate is still not satisfied; the current exact live `init_boot` image remains unavailable without a fresh Windows ReadBack-style capture or another privileged extraction route
- `scripts/build-nothing-phone-source-kernel-boot-probe.sh` now supports `BOOT_RAMDISK_IMAGE` as of repo commit `3ab1fff15908a389a5d92302bb952bb0d4994ae9`; this was used only for a reversible `fastboot boot` test
- reversible ramdisk marker input: ReadBack `init_boot_a` image `/home/ccheever/expose-build/firmware/nothing-4a-pro/ReadBack_COM3_0x43cb8c00_init_boot_a_init_boot.img`, SHA-256 `1d56cdc52cf677ed3beb18d65decdcf798a11ef03d0062dbe134f2cc3a4ec387`; this is not a live-exact archive for persistent flashing
- marker ramdisk artifact: Linux `/home/ccheever/expose-build/ramdisk-probes/bootimg-m6-ramdisk-marker-001/ramdisk-marker.lz4`, Mac `/Users/ccheever/expose-build/ramdisk-probes/bootimg-m6-ramdisk-marker-001/ramdisk-marker.lz4`, SHA-256 `66297d36286d0cea57de7f1c679b2e6bbe5047f47ee66dce1c38b989bda1aef8`
- boot artifact `bootimg-m6-ramdisk-marker-001`: Linux `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-m6-ramdisk-marker-001/`, Mac `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-m6-ramdisk-marker-001/`; boot image SHA-256 `70c32dd1e87cc19610da3b842276e632adc5b4dd50bf39992dcad32ed03d6c2a`
- standard execution evidence: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T044905Z-bootimg-m6-ramdisk-marker-001/` and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T044940Z/`
- marker-specific execution evidence: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T045101Z-bootimg-m6-ramdisk-marker-001-marker-check/` plus collected Android evidence `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T045137Z/`
- acceptance state for the reversible probe: `fastboot boot` handed off, Android returned to ADB, `sys.boot_completed=1`, slot remained `_a`, build fingerprint remained `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2602042215:user/release-keys`, and `/proc/version` showed the source-built kernel marker `kleaf@expose-ramdisk-marker`
- ramdisk marker result: `expose_m6_boot_ramdisk_marker.txt` was not present at `/`, `/first_stage_ramdisk`, or `/debug_ramdisk`, and a shallow find did not discover it; logcat still showed init processing its ramdisk resources (`Freeing initrd memory`, `Copied ramdisk prop to /second_stage_resources/system/etc/ramdisk/build.prop`)
- interpretation: a v4 `boot.img` ramdisk supplied through `fastboot boot` can coexist with a successful temp boot, but it did not provide an observable non-persistent early-userspace file path on this `init_boot`-based device. The simplest non-persistent `boot.img` ramdisk override path should be treated as negative unless a lower-level boot-log capture proves otherwise.
- stronger reversible isolation probe `bootimg-m6-ramdisk-only-001`: supplied a marker-only 1 KiB cpio / 404 byte LZ4 `boot.img` ramdisk rather than a stock-derived generic ramdisk; artifact paths are Linux `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-m6-ramdisk-only-001/`, Mac `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-m6-ramdisk-only-001/`, boot image SHA-256 `66879ee24cadbd74b996eeca12b9c17909e17a074b51b243f8680dac151bb0f6`
- marker-only execution evidence: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T045913Z-bootimg-m6-ramdisk-only-001-marker-check/` plus collected Android evidence `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T045950Z/`
- marker-only result: `fastboot boot` returned `OKAY`, Android returned to ADB, `sys.boot_completed=1`, slot remained `_a`, the stock build fingerprint remained unchanged, and `/proc/version` showed `kleaf@expose-ramdisk-only`; the marker was absent from `/`, `/first_stage_ramdisk`, `/debug_ramdisk`, and `/second_stage_resources`
- marker-only log comparison: `Freeing initrd memory: 11272K` matched both `bootimg-stockcert-clean-001` and `bootimg-m6-ramdisk-marker-001`, despite the `boot.img` ramdisk shrinking from a stock-derived 3.9 MiB LZ4 payload to a 404 byte LZ4 payload
- raw fastboot form `bootimg-m6-raw-kernel-ramdisk-only-001`: used `fastboot --header-version 4 boot KERNEL RAMDISK` with the same source-built kernel image and the same 404 byte marker-only LZ4 ramdisk; local inputs are `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-m6-raw-kernel-ramdisk-only-001/Image` SHA-256 `ee8b676f9cc3e735624b243529ce4a61ebff422a2f49db47f67607f3ea2328c0` and `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-m6-raw-kernel-ramdisk-only-001/ramdisk-only.lz4` SHA-256 `aa3a8ef71349d1578f1807313f43a3f944dac218acbd7a3456710d3634e39100`
- raw fastboot evidence: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T050628Z-bootimg-m6-raw-kernel-ramdisk-only-001/` plus collected Android evidence `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T050706Z/`
- raw fastboot result: host fastboot reported `creating boot image - 36540416 bytes`, `Sending 'boot.img' (35684 KB) OKAY`, and `Booting OKAY`; Android returned to ADB with `sys.boot_completed=1`, slot `_a`, stock fingerprint, and `/proc/version` `kleaf@expose-ramdisk-only`
- raw fastboot marker/log result: the marker was absent from `/`, `/first_stage_ramdisk`, `/debug_ramdisk`, and `/second_stage_resources`, while logcat again showed `Freeing initrd memory: 11272K`; this matches the packaged `boot.img` marker-only probe
- updated interpretation: both packaged v4 `boot.img` and raw `fastboot boot KERNEL RAMDISK` ramdisk inputs are effectively ignored for early userspace on this device; the active generic ramdisk is coming from installed `init_boot`, so M6 still requires an exact live `init_boot` archive before any persistent early-userspace experiment
- reversible source-kernel live extraction attempts: `scripts/kernel-patches/nothing-phone-init-boot-proc-dump.patch` adds a temporary in-kernel reader for `/dev/block/by-name/init_boot_a`, capped at 8 MiB, with procfs, misc-device, tracefs, and delayed `/data/local/tmp` output surfaces; the patch is for temporary boot probes only and must not be used for persistent images
- procfs attempt `bootimg-m6-initboot-proc-dump-002`: artifact Mac `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-m6-initboot-proc-dump-002/`, boot image SHA-256 `183e02ddcfa09568aab3df329edd85372ee87690204e96b4636d7c9c33f3bc70`; evidence `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T053558Z-bootimg-m6-initboot-proc-dump-002/` and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T053635Z/`; Android booted with `kleaf@expose-initboot-dump`, but `shell` reads of `/proc/expose_init_boot_a` and `/proc/expose_init_boot_a_info` returned `Permission denied`
- misc-device attempt `bootimg-m6-initboot-dev-dump-001`: artifact Mac `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-m6-initboot-dev-dump-001/`, boot image SHA-256 `b553f3a4725a00d150914de50064ad2bf5a70e9d488dd5d4452b38830813b0b1`; evidence `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T054316Z-bootimg-m6-initboot-dev-dump-001/` and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T054353Z/`; Android booted with `kleaf@expose-initboot-dev`, but uevent/device policy exposed `/dev/expose_init_boot_a` as `crw------- root root`, so `shell` still received `Permission denied`
- tracefs attempt `bootimg-m6-initboot-trace-dump-001`: artifact Mac `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-m6-initboot-trace-dump-001/`, boot image SHA-256 `6a0c7e4a33c487b1802a606537c5014510ed6726a3dfbae7f4ce0e1c5a444af4`; evidence `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T054910Z-bootimg-m6-initboot-trace-dump-001/` and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T054949Z/`; Android booted with `kleaf@expose-initboot-trace`, but `shell` reads of `/sys/kernel/tracing/expose_init_boot_a` returned `Permission denied`
- delayed userdata-file attempt `bootimg-m6-initboot-file-dump-001`: artifact Mac `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-m6-initboot-file-dump-001/`, boot image SHA-256 `8d4a7df110621de4e25985141fae0e295cd6e8fbcf744b42b129d0a9846669d1`; evidence `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T055532Z-bootimg-m6-initboot-file-dump-001/` and `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T055736Z/`; Android booted with `kleaf@expose-initboot-file` and logged the delayed dump scheduling, but no `/data/local/tmp/expose_init_boot_a-live.img` or status file appeared
- updated extraction interpretation: a temp kernel can boot and create the intended reader surfaces, but Android SELinux/device policy blocks shell-facing kernel pseudo-files, and the kernel-created userdata-file path did not produce a file. The exact live `init_boot_a` archive remains blocked on Mac-only access.
- post-probe stock-state capture: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state/20260428T045244Z/`; the phone returned to installed stock Android with `sys.boot_completed=1`, slot `_a`, stock fingerprint, and `/proc/version` `kleaf@build-host`
- post-marker-only stock-state capture: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state/20260428T050032Z/`; the phone again returned to installed stock Android with `sys.boot_completed=1`, slot `_a`, stock fingerprint, and `/proc/version` `kleaf@build-host`
- post-raw-fastboot stock-state capture: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state/20260428T050748Z/`; the phone again returned to installed stock Android with `sys.boot_completed=1`, slot `_a`, stock fingerprint, and `/proc/version` `kleaf@build-host`
- post-live-extraction-attempt stock-state capture: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-state/20260428T055835Z/`; the phone again returned to installed stock Android with `sys.boot_completed=1`, slot `_a`, stock fingerprint, and `/proc/version` `kleaf@build-host`

Windows fresh boot-chain readback, 2026-04-28:

- Windows archive: `C:\Users\cchee\projects\expose\roms-etc\NothingPhoneUnbrickFiles\ReadBackFiles-pink-20260428-0024-fresh-bootchain-readback\`
- matching Windows logs: `C:\Users\cchee\projects\expose\roms-etc\NothingPhoneUnbrickFiles\LogFiles-pink-20260428-0024-fresh-bootchain-readback\`
- Mac archive: `/Users/ccheever/projects/expose/roms-etc/NothingPhoneUnbrickFiles/ReadBackFiles-pink-20260428-0024-fresh-bootchain-readback/`
- Mac build-root copy: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-readbacks/20260428-0024-fresh-bootchain-readback/`
- Linux build-machine copy: `/home/ccheever/expose-build/firmware/nothing-4a-pro/windows-readbacks/20260428-0024-fresh-bootchain-readback/`
- `Check Status` evidence in `COM3_0x43cb8c00_DeviceStatus.txt`: `SKU: ROW`, `Ever Unlocked: Yes`
- fresh `init_boot_a`: `ReadBack_COM3_0x43cb8c00_init_boot_a_init_boot.img`, size `8388608`, SHA-256 `2c062e4af85a0a755dc0d82b63644e5cc29fc119fb7d31220555f4147f3db1e0`
- fresh `boot_a`: `ReadBack_COM3_0x43cb8c00_boot_a_boot.img`, size `100663296`, SHA-256 `ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87`
- fresh `vendor_boot_a`: `ReadBack_COM3_0x43cb8c00_vendor_boot_a_vendor_boot.img`, size `100663296`, SHA-256 `7a6b16e71ccfa4c5c071cd74a43d0beeccbf0c2bf0f177c4459f933ba47b0f36`
- fresh `dtbo_a`: `ReadBack_COM3_0x43cb8c00_dtbo_a_dtbo.img`, size `52428800`, SHA-256 `3dd46f9a9b85f84d00ed224f69552ac91115cb1f224241e5dd361d7a2d346ce2`
- fresh `vbmeta_a`: `ReadBack_COM3_0x43cb8c00_vbmeta_a_vbmeta.img`, size `65536`, SHA-256 `9ed660e28de524d6d955ba84a57de99ce9ab7dafe65922c308c2429786d5b119`
- fresh `vbmeta_system_a`: `ReadBack_COM3_0x43cb8c00_vbmeta_system_a_vbmeta_system.img`, size `65536`, SHA-256 `3fa706e9bdae1930b69ed5d72ae8d4f89875af92248ab3cb7ada21b499e68d7e`
- fresh `vbmeta_vendor_a`: `ReadBack_COM3_0x43cb8c00_vbmeta_vendor_a_vbmeta_vendor.img`, size `65536`, SHA-256 `738731a9a02b08560579cdc5b857acf21f563e5926fcbb72f59a155a5bc75bc2`
- `init_boot_a-compare-to-20260425.txt` records that this fresh `init_boot_a` is byte-identical to the 2026-04-25 slot-A boot-chain readback, with the same SHA-256 `2c062e4af85a0a755dc0d82b63644e5cc29fc119fb7d31220555f4147f3db1e0`
- `unpack_bootimg` / `avbtool` inspection on the Linux build machine identified the image as Android boot image header v4 with AVB partition name `init_boot`, image size `8388608`, original image size `2498560`, rollback index `0`, salt `8325fc7a82a98c40646fcb24182dacf10cd9e740b0924fd800ea498e71533c43`, and footer fingerprint `Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2602042215:user/release-keys`
- the extracted ramdisk regular-file inventory is the expected minimal stock shape: `/init`, `/system/bin/snapuserd_ramdisk`, `/system/etc/init/snapuserd.rc`, and `/system/etc/ramdisk/build.prop`; the `build.prop` contains `ro.bootimage.build.fingerprint=Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2602042215:user/release-keys`
- Windows-side ADB after the readback still showed stock Android: `sys.boot_completed=1`, slot `_a`, build fingerprint `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2602042215:user/release-keys`, bootimage fingerprint `Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2602042215:user/release-keys`, device state `unlocked`, verified boot state `orange`, and `ro.boot.flash.locked=0`
- Windows-side fastboot after the readback still showed `current-slot: a`, `is-userspace: no`, `unlocked: yes`, and `partition-size:init_boot_a: 0x800000`; rebooting back to Android returned `sys.boot_completed=1`

Interpretation:

- the exact current `init_boot_a` restore image is now archived with hashes on Windows, Mac, and the Linux build machine
- the previous Mac-only blocker for M6 is removed; the remaining blocker is explicit operator acceptance of persistent `init_boot_a` risk and the choice of first write

Persistent `init_boot_a` stock-control drill, 2026-04-28:

- script: `scripts/run-nothing-phone-init-boot-stock-control-drill.sh`
- label: `init-boot-a-stock-control-003-linux`
- Linux evidence bundle: `/home/ccheever/expose-build/firmware/nothing-4a-pro/init-boot-stock-control-drill/20260428T081601Z-init-boot-a-stock-control-003-linux/`
- Mac evidence bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/init-boot-stock-control-drill/20260428T081601Z-init-boot-a-stock-control-003-linux/`
- input image: `/home/ccheever/expose-build/firmware/nothing-4a-pro/windows-readbacks/20260428-0024-fresh-bootchain-readback/ReadBack_COM3_0x43cb8c00_init_boot_a_init_boot.img`
- input image SHA-256: `2c062e4af85a0a755dc0d82b63644e5cc29fc119fb7d31220555f4147f3db1e0`
- input image size: `8388608`
- pre-flash Android state: `sys.boot_completed=1`, slot `_a`, system fingerprint `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2602042215:user/release-keys`, bootimage fingerprint `Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2602042215:user/release-keys`
- pre-flash fastboot state: `current-slot: a`, `is-userspace: no`, `unlocked: yes`, `partition-size:init_boot_a: 0x800000`
- flash result: `fastboot flash init_boot_a` sent `8192 KB`, wrote `init_boot_a` `OKAY`, and exited `0`
- reboot result: `fastboot reboot` returned `OKAY` and exited `0`
- post-flash Android state: `sys.boot_completed=1`, slot `_a`, same stock system fingerprint, same stock bootimage fingerprint, and `/proc/version` `kleaf@build-host`

Interpretation:

- persistent exact-stock `init_boot_a` write and reboot works from the Linux build machine on this unit
- this proves the fastboot write logistics and stock restore image for `init_boot_a`; it does not prove any repacked or modified `init_boot_a` image is bootable
- `fastboot getvar all` should be avoided in this drill path because it previously wedged the bootloader USB transport; the passing script uses only bounded targeted `getvar` calls before flashing
- the next prudent step is a repacked-stock `init_boot_a` control built from the same fresh image, followed by the same flash/evidence/restore discipline; only after that should a modified `build.prop` breadcrumb be considered

Persistent `init_boot_a` repacked-stock control, 2026-04-28:

- repacker script: `scripts/repack-nothing-phone-stock-init-boot-image.sh`
- flash runner: `scripts/run-nothing-phone-init-boot-stock-control-drill.sh`
- artifact label: `initboot-repack-stock-001`
- Linux artifact directory: `/home/ccheever/expose-build/probes/nothing-4a-pro/initboot-repack-stock-001/`
- Mac artifact directory: `/Users/ccheever/expose-build/probes/nothing-4a-pro/initboot-repack-stock-001/`
- stock input image: `/home/ccheever/expose-build/firmware/nothing-4a-pro/windows-readbacks/20260428-0024-fresh-bootchain-readback/ReadBack_COM3_0x43cb8c00_init_boot_a_init_boot.img`, SHA-256 `2c062e4af85a0a755dc0d82b63644e5cc29fc119fb7d31220555f4147f3db1e0`
- repacked output image: `/home/ccheever/expose-build/probes/nothing-4a-pro/initboot-repack-stock-001/init_boot.img`, SHA-256 `2c062e4af85a0a755dc0d82b63644e5cc29fc119fb7d31220555f4147f3db1e0`, size `8388608`
- result: the no-op repack was byte-identical to the fresh stock input; the unpacked ramdisk SHA-256 stayed `9809c41e778c1e6b20fb7c1ae1d507907624d096ef81f1efaf18eca90c73ff00`
- preserved header/footer fields: header version `4`, empty cmdline, no emitted pagesize/os_version/os_patch_level, AVB partition name `init_boot`, partition size `8388608`, original image size `2498560`, rollback index `0`, salt `8325fc7a82a98c40646fcb24182dacf10cd9e740b0924fd800ea498e71533c43`, and stock `com.android.build.init_boot.*` properties
- flash drill label: `init-boot-a-repack-stock-001-linux`
- Linux flash evidence bundle: `/home/ccheever/expose-build/firmware/nothing-4a-pro/init-boot-stock-control-drill/20260428T082221Z-init-boot-a-repack-stock-001-linux/`
- Mac flash evidence bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/init-boot-stock-control-drill/20260428T082221Z-init-boot-a-repack-stock-001-linux/`
- pre-flash Android state: `sys.boot_completed=1`, slot `_a`, system fingerprint `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2602042215:user/release-keys`, bootimage fingerprint `Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2602042215:user/release-keys`
- pre-flash fastboot state: `current-slot: a`, `is-userspace: no`, `unlocked: yes`, `partition-size:init_boot_a: 0x800000`
- flash result: `fastboot flash init_boot_a` sent `8192 KB`, wrote `init_boot_a` `OKAY`, and exited `0`
- reboot result: `fastboot reboot` returned `OKAY` and exited `0`
- post-flash Android state: `sys.boot_completed=1`, slot `_a`, same stock system fingerprint, same stock bootimage fingerprint, and `/proc/version` `kleaf@build-host`

Interpretation:

- the AOSP unpack/repack/footer path can reproduce the current stock `init_boot_a` byte-for-byte on this image
- flashing that repacked artifact path is accepted by the device and returns to stock Android
- the next risk boundary is a minimal semantic mutation, preferably a single `system/etc/ramdisk/build.prop` breadcrumb that preserves stock `/init`, stock helper binaries, stock rc files, special-file metadata, and the stock AVB descriptor family

Persistent `init_boot_a` build.prop breadcrumb, 2026-04-28:

- builder: `scripts/build-phase0-init-boot-probe-image.sh` with `PROBE_MODE=ramdisk-build-prop` and `scripts/patch-cpio-newc.py`
- flash runner: `scripts/run-nothing-phone-init-boot-stock-control-drill.sh`
- artifact label: `initboot-buildprop-breadcrumb-001`
- Linux artifact directory: `/home/ccheever/expose-build/probes/nothing-4a-pro/initboot-buildprop-breadcrumb-001/`
- Mac artifact directory: `/Users/ccheever/expose-build/probes/nothing-4a-pro/initboot-buildprop-breadcrumb-001/`
- stock input image: `/home/ccheever/expose-build/firmware/nothing-4a-pro/windows-readbacks/20260428-0024-fresh-bootchain-readback/ReadBack_COM3_0x43cb8c00_init_boot_a_init_boot.img`, SHA-256 `2c062e4af85a0a755dc0d82b63644e5cc29fc119fb7d31220555f4147f3db1e0`
- output image: `/home/ccheever/expose-build/probes/nothing-4a-pro/initboot-buildprop-breadcrumb-001/init_boot.img`, SHA-256 `c99fef03da410ea1b7498ecb2d6b9189fdcc17fd65c5395318dc589447f17a20`, size `8388608`
- mutation: `system/etc/ramdisk/build.prop` changed `ro.bootimage.build.id` from `AQ3A.250924.001` to `AQ3A.250924.EXP001`; file mode stayed `0644`
- non-mutated controls: stock `/init` hash stayed `4c7d5cd1dc0b3846a398a06672925fccec26e2015372fb4f190563600777493b`, and stock helper binaries / rc files were otherwise preserved by the cpio member-replacement path
- AVB result: output partition name stayed `init_boot`, total image size stayed `8388608`, rollback index stayed `0`, salt stayed `8325fc7a82a98c40646fcb24182dacf10cd9e740b0924fd800ea498e71533c43`, and the stock `com.android.build.init_boot.*` properties stayed unchanged
- AVB size note: the output AVB original image size became `2977792` bytes rather than the stock `2498560` bytes because the ramdisk archive was rewritten; the descriptor digest was recomputed accordingly
- flash drill label: `init-boot-a-buildprop-breadcrumb-001-linux`
- Linux flash evidence bundle: `/home/ccheever/expose-build/firmware/nothing-4a-pro/init-boot-stock-control-drill/20260428T082932Z-init-boot-a-buildprop-breadcrumb-001-linux/`
- Mac flash evidence bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/init-boot-stock-control-drill/20260428T082932Z-init-boot-a-buildprop-breadcrumb-001-linux/`
- pre-flash Android state: `sys.boot_completed=1`, slot `_a`, system fingerprint `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2602042215:user/release-keys`, bootimage fingerprint `Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2602042215:user/release-keys`
- pre-flash fastboot state: `current-slot: a`, `is-userspace: no`, `unlocked: yes`, `partition-size:init_boot_a: 0x800000`
- flash result: `fastboot flash init_boot_a` sent `8192 KB`, wrote `init_boot_a` `OKAY`, and exited `0`
- reboot result: `fastboot reboot` returned `OKAY` and exited `0`
- post-flash Android state: `sys.boot_completed=1`, slot `_a`, same stock system fingerprint, same stock bootimage fingerprint, verified boot state `orange`, and `/proc/version` `kleaf@build-host`
- marker result: Android-visible `ro.bootimage.build.id` reported `AQ3A.250924.EXP001` while `ro.bootimage.build.fingerprint` stayed `Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2602042215:user/release-keys`
- stock restore label: `restore-stock-after-buildprop-breadcrumb-001-linux`
- stock restore evidence bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/init-boot-stock-control-drill/20260428T083045Z-restore-stock-after-buildprop-breadcrumb-001-linux/`
- stock restore result: `fastboot flash init_boot_a` sent `8192 KB`, wrote `init_boot_a` `OKAY`, Android returned with `sys.boot_completed=1`, slot `_a`, stock fingerprints, verified boot state `orange`, and `ro.bootimage.build.id` reverted to `AQ3A.250924.001`

Interpretation:

- the first semantic persistent `init_boot_a` mutation passed and was reversible on this unit
- the stock ramdisk `system/etc/ramdisk/build.prop` path is Android-visible on the Nothing Phone, matching the earlier Pixel finding that init copies and loads this property family across the first-stage / second-stage boundary
- because stock `/init` and the stock helper/rc inventory were preserved, this is a property-loader proof, not yet proof that custom early-userspace code can execute from `init_boot`
- the next M6 risk boundary can move from "can any modified `init_boot_a` boot?" to a narrowly scoped execution probe, such as an rc-file breadcrumb or minimal `/init` wrapper, with the same immediate stock-restore discipline

Persistent `init_boot_a` minimal `/init` wrapper, 2026-04-28:

- builder: `scripts/build-phase0-init-boot-probe-image.sh` with `PROBE_MODE=init-wrapper-minimal-with-build-prop`
- flash runner: `scripts/run-nothing-phone-init-boot-stock-control-drill.sh`
- artifact label: `initboot-initwrap-minimal-001`
- Linux artifact directory: `/home/ccheever/expose-build/probes/nothing-4a-pro/initboot-initwrap-minimal-001/`
- Mac artifact directory: `/Users/ccheever/expose-build/probes/nothing-4a-pro/initboot-initwrap-minimal-001/`
- stock input image: `/home/ccheever/expose-build/firmware/nothing-4a-pro/windows-readbacks/20260428-0024-fresh-bootchain-readback/ReadBack_COM3_0x43cb8c00_init_boot_a_init_boot.img`, SHA-256 `2c062e4af85a0a755dc0d82b63644e5cc29fc119fb7d31220555f4147f3db1e0`
- output image: `/home/ccheever/expose-build/probes/nothing-4a-pro/initboot-initwrap-minimal-001/init_boot.img`, SHA-256 `e0a36873ea952fb18ae84ae9b46f7e7d3ea121eeab9beed0d038bf779ec6b0c5`, size `8388608`
- wrapper shape: stock `/init` moved to `/init.expose-stock`; static ARM64 BusyBox added at `/bin/busybox` with `/bin/sh`, `/bin/mkdir`, and `/bin/mknod` symlinks; new `/init` creates `/dev/kmsg` only if needed, logs two `EXPOSE-INITWRAP` lines, and immediately `exec`s `/init.expose-stock "$@"`
- control mutation: `system/etc/ramdisk/build.prop` changed `ro.bootimage.build.id` from `AQ3A.250924.001` to `AQ3A.250924.EXP002`; file mode stayed `0644`
- AVB result: output partition name stayed `init_boot`, total image size stayed `8388608`, output AVB original image size became `4714496`, rollback index stayed `0`, salt stayed `8325fc7a82a98c40646fcb24182dacf10cd9e740b0924fd800ea498e71533c43`, and the stock `com.android.build.init_boot.*` properties stayed unchanged
- flash drill label: `init-boot-a-initwrap-minimal-001-linux`
- Linux flash evidence bundle: `/home/ccheever/expose-build/firmware/nothing-4a-pro/init-boot-stock-control-drill/20260428T084548Z-init-boot-a-initwrap-minimal-001-linux/`
- Mac flash evidence bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/init-boot-stock-control-drill/20260428T084548Z-init-boot-a-initwrap-minimal-001-linux/`
- pre-flash Android state: `sys.boot_completed=1`, slot `_a`, system fingerprint `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2602042215:user/release-keys`, bootimage fingerprint `Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2602042215:user/release-keys`
- flash result: `fastboot flash init_boot_a` sent `8192 KB`, wrote `init_boot_a` `OKAY`, and exited `0`
- post-flash Android state: `sys.boot_completed=1`, slot `_a`, same stock system fingerprint, same stock bootimage fingerprint, verified boot state `orange`, and `/proc/version` `kleaf@build-host`
- control marker result: Android-visible `ro.bootimage.build.id` reported `AQ3A.250924.EXP002`
- execution marker result: logcat recorded `EXPOSE-INITWRAP: tag=initwrap-minimal-001 event=entered` and `EXPOSE-INITWRAP: tag=initwrap-minimal-001 event=handoff target=/init.expose-stock`
- stock restore label: `restore-stock-after-initwrap-minimal-001-linux`
- stock restore evidence bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/init-boot-stock-control-drill/20260428T084703Z-restore-stock-after-initwrap-minimal-001-linux/`
- stock restore result: `fastboot flash init_boot_a` sent `8192 KB`, wrote `init_boot_a` `OKAY`, Android returned with `sys.boot_completed=1`, slot `_a`, stock fingerprints, verified boot state `orange`, `ro.bootimage.build.id` reverted to `AQ3A.250924.001`, and a fresh post-restore logcat check had zero `EXPOSE-INITWRAP` hits

Interpretation:

- custom code in persistent `init_boot_a` executed as PID 1 before stock first-stage init and handed off successfully to stock Android
- this clears the most important M6 execution boundary: the device can run Expose-controlled early userspace from `init_boot` without breaking normal stock boot, at least for an immediate wrapper handoff
- the next risk boundary is no longer "can custom early userspace run?" but "how much work can happen before handoff without destabilizing first-stage init?"; the next increment should keep the EXP build.prop control and immediate stock restore discipline while adding exactly one bounded side effect

Persistent `init_boot_a` pre-Android scout failure and recovery, 2026-04-28:

- builder: `scripts/build-phase0-init-boot-probe-image.sh` with `PROBE_MODE=init-wrapper-preandroid-scout-with-build-prop`
- safety guard after failure: rebuilding this mode now requires `ALLOW_PREANDROID_SCOUT_RISK=yes`
- artifact label: `initboot-preandroid-scout-001`
- Linux artifact directory: `/home/ccheever/expose-build/probes/nothing-4a-pro/initboot-preandroid-scout-001/`
- Mac artifact directory: `/Users/ccheever/expose-build/probes/nothing-4a-pro/initboot-preandroid-scout-001/`
- stock input image: `/home/ccheever/expose-build/firmware/nothing-4a-pro/windows-readbacks/20260428-0024-fresh-bootchain-readback/ReadBack_COM3_0x43cb8c00_init_boot_a_init_boot.img`, SHA-256 `2c062e4af85a0a755dc0d82b63644e5cc29fc119fb7d31220555f4147f3db1e0`
- output image: `/home/ccheever/expose-build/probes/nothing-4a-pro/initboot-preandroid-scout-001/init_boot.img`, SHA-256 `e341272e6335527c5849ad675350d12a76aee2d0a9d5ba5de61616b95e019d07`, size `8388608`
- wrapper shape: stock `/init` moved to `/init.expose-stock`; static ARM64 BusyBox added with `/bin/sh`, `/bin/mkdir`, `/bin/mknod`, `/bin/mount`, `/bin/cat`, `/bin/uname`, `/bin/ls`, `/bin/sleep`, and `/bin/head`; new `/init` created or mounted `/dev`, `/proc`, `/sys`, and `/tmp`, logged early inventory to `/dev/kmsg`, slept for `60` seconds, then attempted to `exec` stock `/init`
- control mutation: `system/etc/ramdisk/build.prop` changed `ro.bootimage.build.id` from `AQ3A.250924.001` to `AQ3A.250924.EXP003`; file mode stayed `0644`
- AVB result: output partition name stayed `init_boot`, total image size stayed `8388608`, output AVB original image size became `4714496`, rollback index stayed `0`, salt stayed `8325fc7a82a98c40646fcb24182dacf10cd9e740b0924fd800ea498e71533c43`, and the stock `com.android.build.init_boot.*` properties stayed unchanged
- flash drill label: `init-boot-a-preandroid-scout-001-linux`
- Linux flash evidence bundle: `/home/ccheever/expose-build/firmware/nothing-4a-pro/init-boot-stock-control-drill/20260428T085450Z-init-boot-a-preandroid-scout-001-linux/`
- Mac flash evidence bundle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/init-boot-stock-control-drill/20260428T085450Z-init-boot-a-preandroid-scout-001-linux/`
- pre-flash Android state: `sys.boot_completed=1`, slot `_a`, system fingerprint `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2602042215:user/release-keys`, bootimage fingerprint `Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2602042215:user/release-keys`
- flash result: `fastboot flash init_boot_a` sent `8192 KB`, wrote `init_boot_a` `OKAY`, and exited `0`; `fastboot reboot` also returned `OKAY`
- failure result: Android did not return to `sys.boot_completed=1`; the user observed the device cycling between the Nothing logo and bootloader, and later paused on the bootloader menu with `Power Off` selected
- failed Linux restore attempts: `/home/ccheever/expose-build/firmware/nothing-4a-pro/init-boot-stock-control-drill/20260428T090238Z-restore-stock-after-preandroid-scout-001-linux/` and `/home/ccheever/expose-build/firmware/nothing-4a-pro/init-boot-stock-control-drill/20260428T091213Z-manual-fastboot-restore-stock-after-preandroid-scout-001-linux/`; the Linux bench did not regain useful USB visibility, so these did not restore the phone
- Windows restore image: `C:\Users\cchee\projects\expose\roms-etc\NothingPhoneUnbrickFiles\ReadBackFiles-pink-20260428-0024-fresh-bootchain-readback\ReadBack_COM3_0x43cb8c00_init_boot_a_init_boot.img`
- Windows restore evidence bundle: `C:\Users\cchee\projects\expose\roms-etc\nothing-recovery-evidence\20260428T0918Z-windows-fastboot-restore-stock-after-preandroid-scout-001\`
- Mac copy of Windows restore evidence: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-recovery-evidence/20260428T0918Z-windows-fastboot-restore-stock-after-preandroid-scout-001/`
- Windows restore result: `fastboot flash init_boot_a` sent `8192 KB`, wrote `init_boot_a` `OKAY`, and `fastboot reboot` returned `OKAY`
- post-restore Android state: Windows ADB returned with `sys.boot_completed=1`, slot `_a`, `ro.bootimage.build.id=AQ3A.250924.001`, `ro.bootimage.build.fingerprint=Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2602042215:user/release-keys`, `ro.build.fingerprint=Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2602042215:user/release-keys`, and verified boot state `orange`

Interpretation:

- the immediate minimal wrapper result remains valid: custom PID 1 code can run from persistent `init_boot_a` and hand off to stock Android
- this scout crossed a separate risk boundary and failed; the likely destabilizing factors are pre-mounting first-stage pseudo-filesystems, holding PID 1 for `60` seconds before stock init, or both
- do not repeat the pre-mount scout as a default step; the next increment should be smaller than this failure, such as an immediate-handoff wrapper with a single log-only side effect or a very short no-mount delay, followed by the same stock restore discipline

Persistent `init_boot_a` short no-mount delay wrapper, 2026-04-28:

- builder: `scripts/build-phase0-init-boot-probe-image.sh` at repo commit `ed20fb3` with `PROBE_MODE=init-wrapper-short-delay-with-build-prop`
- artifact label: `initboot-short-delay-001`
- Linux artifact directory: `/home/ccheever/expose-build/probes/nothing-4a-pro/initboot-short-delay-001/`
- Mac artifact directory: `/Users/ccheever/expose-build/probes/nothing-4a-pro/initboot-short-delay-001/`
- stock input image: `/home/ccheever/expose-build/firmware/nothing-4a-pro/windows-readbacks/20260428-0024-fresh-bootchain-readback/ReadBack_COM3_0x43cb8c00_init_boot_a_init_boot.img`, SHA-256 `2c062e4af85a0a755dc0d82b63644e5cc29fc119fb7d31220555f4147f3db1e0`
- output image: `/home/ccheever/expose-build/probes/nothing-4a-pro/initboot-short-delay-001/init_boot.img`, SHA-256 `23fe6be0bd38920f649d72f24f3e95ec9ffbc9ea8772c27038cd5be065ae2bfa`, size `8388608`
- wrapper shape: stock `/init` moved to `/init.expose-stock`; static ARM64 BusyBox added with `/bin/sh`, `/bin/mkdir`, `/bin/mknod`, and `/bin/sleep`; new `/init` creates `/dev/kmsg` if needed, logs `EXPOSE-DELAYWRAP`, sleeps for `5` seconds, then `exec`s stock `/init`
- control mutation: `system/etc/ramdisk/build.prop` changed `ro.bootimage.build.id` from `AQ3A.250924.001` to `AQ3A.250924.EXP004`; file mode stayed `0644`
- AVB result: output partition name stayed `init_boot`, total image size stayed `8388608`, output AVB original image size became `4714496`, rollback index stayed `0`, salt stayed `8325fc7a82a98c40646fcb24182dacf10cd9e740b0924fd800ea498e71533c43`, and the stock `com.android.build.init_boot.*` properties stayed unchanged
- Windows flash/restore label: `init-boot-a-short-delay-001-windows`
- Windows evidence bundle: `C:\Users\cchee\projects\expose\roms-etc\nothing-init-boot-drills\20260428T094502Z-init-boot-a-short-delay-001-windows\`
- Mac evidence copy: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-init-boot-drills/20260428T094502Z-init-boot-a-short-delay-001-windows/`
- pre-flash Android state: `sys.boot_completed=1`, slot `_a`, and `ro.bootimage.build.id=AQ3A.250924.001`
- flash result: `fastboot flash init_boot_a` sent `8192 KB`, wrote `init_boot_a` `OKAY`, and exited `0`; `fastboot reboot` also exited `0`
- probe boot result: Android returned with `sys.boot_completed=1` after about `35` seconds, slot `_a`, verified boot state `orange`, `ro.bootimage.build.id=AQ3A.250924.EXP004`, stock bootimage fingerprint `Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2602042215:user/release-keys`, and stock Android fingerprint `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2602042215:user/release-keys`
- execution marker result: `post-probe-logcat-all.txt` recorded `EXPOSE-DELAYWRAP: tag=short-delay-001 event=entered delay_seconds=5`, `event=sleep-before-handoff seconds=5`, and `event=handoff target=/init.expose-stock`
- stock restore result: Windows fastboot flashed the fresh stock `init_boot_a`, rebooted, and Android returned with `sys.boot_completed=1`, slot `_a`, verified boot state `orange`, `ro.bootimage.build.id=AQ3A.250924.001`, and the same stock fingerprints

Interpretation:

- holding custom PID 1 for `5` seconds without mounting `/proc`, `/sys`, `/devtmpfs`, or `/tmp` is tolerated on this unit
- this narrows the failed scout's likely cause to the pseudo-filesystem mounting sequence, the much longer `60` second hold, or the combined amount of pre-handoff work rather than any nonzero PID 1 delay
- the next risk boundary can either extend the no-mount delay in small increments or add one read-only observation that does not mount first-stage pseudo-filesystems before stock init

Persistent `init_boot_a` no-mount delay extensions, 2026-04-28:

- builder: `scripts/build-phase0-init-boot-probe-image.sh` at repo commit `1166c4f` with `PROBE_MODE=init-wrapper-short-delay-with-build-prop`
- shared shape: stock `/init` moved to `/init.expose-stock`; static ARM64 BusyBox added with `/bin/sh`, `/bin/mkdir`, `/bin/mknod`, and `/bin/sleep`; new `/init` creates `/dev/kmsg` only if needed, logs `EXPOSE-DELAYWRAP`, sleeps for the configured delay, then `exec`s stock `/init`; it does not mount `/proc`, `/sys`, `/devtmpfs`, or `/tmp`
- 30-second artifact label: `initboot-no-mount-delay-030`
- 30-second artifact directories: Linux `/home/ccheever/expose-build/probes/nothing-4a-pro/initboot-no-mount-delay-030/`, Mac `/Users/ccheever/expose-build/probes/nothing-4a-pro/initboot-no-mount-delay-030/`
- 30-second output image SHA-256: `8f43342b4467d339ef2c15cb6e870f9580fb98a9bbacacdcae4be8b80c43bd1f`, size `8388608`
- 30-second control mutation: `ro.bootimage.build.id` from `AQ3A.250924.001` to `AQ3A.250924.EXP005`
- 30-second Windows evidence: `C:\Users\cchee\projects\expose\roms-etc\nothing-init-boot-drills\20260428T095316Z-init-boot-a-no-mount-delay-030-windows\`; Mac copy `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-init-boot-drills/20260428T095316Z-init-boot-a-no-mount-delay-030-windows/`
- 30-second result: flash and reboot exited `0`; Android returned with `sys.boot_completed=1` at the runner's `125` second poll, slot `_a`, verified boot `orange`, stock fingerprints, and `ro.bootimage.build.id=AQ3A.250924.EXP005`; the stock restore then returned at the `30` second poll with `ro.bootimage.build.id=AQ3A.250924.001`
- 30-second note: the post-probe logcat bundle did not retain the early `EXPOSE-DELAYWRAP` lines, so this pass is evidenced by the EXP005 control property, successful Android boot, and stock restore rather than retained kmsg markers
- 60-second artifact label: `initboot-no-mount-delay-060`
- 60-second artifact directories: Linux `/home/ccheever/expose-build/probes/nothing-4a-pro/initboot-no-mount-delay-060/`, Mac `/Users/ccheever/expose-build/probes/nothing-4a-pro/initboot-no-mount-delay-060/`
- 60-second output image SHA-256: `709e4eb3fe294d3c1686c12c82528040849f7db23538ae2d43ba66c83fbc8a76`, size `8388608`
- 60-second control mutation: `ro.bootimage.build.id` from `AQ3A.250924.001` to `AQ3A.250924.EXP006`
- 60-second Windows evidence: `C:\Users\cchee\projects\expose\roms-etc\nothing-init-boot-drills\20260428T095907Z-init-boot-a-no-mount-delay-060-windows\`; Mac copy `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-init-boot-drills/20260428T095907Z-init-boot-a-no-mount-delay-060-windows/`
- 60-second result: flash and reboot exited `0`; Android returned with `sys.boot_completed=1` at the runner's `175` second poll, slot `_a`, verified boot `orange`, stock fingerprints, and `ro.bootimage.build.id=AQ3A.250924.EXP006`; the stock restore then returned at the `30` second poll with `ro.bootimage.build.id=AQ3A.250924.001`
- 60-second execution marker result: `post-probe-logcat-all.txt` recorded `EXPOSE-DELAYWRAP: tag=no-mount-delay-060 event=entered delay_seconds=60`, `event=sleep-before-handoff seconds=60`, and `event=handoff target=/init.expose-stock` exactly `60` seconds later

Interpretation:

- a no-mount PID 1 hold up to `60` seconds is tolerated on this device
- the failed pre-Android scout is now unlikely to have failed merely because custom PID 1 held control for `60` seconds; the more likely culprit is the scout's pseudo-filesystem mounting sequence, the inventory work performed before stock init, or interaction between those two
- the next aggressive but informative step is a single read-only observation before handoff that still avoids mounting first-stage pseudo-filesystems, followed by stock restore

Persistent `init_boot_a` no-mount `uname` observation, 2026-04-28:

- builder: `scripts/build-phase0-init-boot-probe-image.sh` at repo commit `830d939` with `PROBE_MODE=init-wrapper-uname-observe-with-build-prop`
- artifact label: `initboot-uname-observe-001`
- artifact directories: Linux `/home/ccheever/expose-build/probes/nothing-4a-pro/initboot-uname-observe-001/`, Mac `/Users/ccheever/expose-build/probes/nothing-4a-pro/initboot-uname-observe-001/`
- stock input image: `/home/ccheever/expose-build/firmware/nothing-4a-pro/windows-readbacks/20260428-0024-fresh-bootchain-readback/ReadBack_COM3_0x43cb8c00_init_boot_a_init_boot.img`, SHA-256 `2c062e4af85a0a755dc0d82b63644e5cc29fc119fb7d31220555f4147f3db1e0`
- output image: `/home/ccheever/expose-build/probes/nothing-4a-pro/initboot-uname-observe-001/init_boot.img`, SHA-256 `c2c76a0f1807a6f323bcb54ecee92bbe64cacfbb791d996754768549cb664182`, size `8388608`
- wrapper shape: stock `/init` moved to `/init.expose-stock`; static ARM64 BusyBox added with `/bin/sh`, `/bin/mkdir`, `/bin/mknod`, and `/bin/uname`; new `/init` creates `/dev/kmsg` only if needed, logs `EXPOSE-OBSWRAP`, runs `uname -a`, logs the output, then immediately `exec`s stock `/init`; it does not mount `/proc`, `/sys`, `/devtmpfs`, or `/tmp`
- control mutation: `system/etc/ramdisk/build.prop` changed `ro.bootimage.build.id` from `AQ3A.250924.001` to `AQ3A.250924.EXP007`; file mode stayed `0644`
- Windows evidence: `C:\Users\cchee\projects\expose\roms-etc\nothing-init-boot-drills\20260428T100850Z-init-boot-a-uname-observe-001-windows\`; Mac copy `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-init-boot-drills/20260428T100850Z-init-boot-a-uname-observe-001-windows/`
- result: flash and reboot exited `0`; Android returned with `sys.boot_completed=1` at the runner's `30` second poll, slot `_a`, verified boot `orange`, stock fingerprints, and `ro.bootimage.build.id=AQ3A.250924.EXP007`; the stock restore then returned at the `30` second poll with `ro.bootimage.build.id=AQ3A.250924.001`
- execution marker result: `post-probe-logcat-all.txt` recorded `EXPOSE-OBSWRAP: tag=uname-observe-001 event=entered observation=uname`, `uname=Linux (none) 6.6.92-android15-8-g3637f4904cf5-ab13944661-4k #1 SMP PREEMPT Sat Aug 16 00:04:49 UTC 2025 aarch64 GNU/Linux`, and `event=handoff target=/init.expose-stock`

Interpretation:

- a single no-mount syscall-backed observation before stock init is tolerated and can be captured through normal Android logcat after handoff
- this suggests the next boundary can add one similarly bounded observation or one narrowly scoped filesystem setup action at a time; the failed scout should not be repeated wholesale because it combined pseudo-filesystem mounting, inventory enumeration, and a long hold

Persistent `init_boot_a` private mount inventory, 2026-04-28:

- builder: `scripts/build-phase0-init-boot-probe-image.sh` at repo commit `4dd4b22` with `PROBE_MODE=init-wrapper-private-mount-inventory-with-build-prop`
- artifact label: `initboot-private-mount-inventory-001`
- artifact directories: Linux `/home/ccheever/expose-build/probes/nothing-4a-pro/initboot-private-mount-inventory-001/`, Mac `/Users/ccheever/expose-build/probes/nothing-4a-pro/initboot-private-mount-inventory-001/`
- stock input image: `/home/ccheever/expose-build/firmware/nothing-4a-pro/windows-readbacks/20260428-0024-fresh-bootchain-readback/ReadBack_COM3_0x43cb8c00_init_boot_a_init_boot.img`, SHA-256 `2c062e4af85a0a755dc0d82b63644e5cc29fc119fb7d31220555f4147f3db1e0`
- output image: `/home/ccheever/expose-build/probes/nothing-4a-pro/initboot-private-mount-inventory-001/init_boot.img`, SHA-256 `b6aaeaa150502fd2e490201a0ed03937d00362c7dec0ca43f6bbd209b52724fb`, size `8388608`
- wrapper shape: stock `/init` moved to `/init.expose-stock`; static ARM64 BusyBox added with private mount/inventory helpers; new `/init` creates `/dev/kmsg` only if needed, mounts private `/expose-proc`, `/expose-sys`, and `/expose-dev`, logs bounded inventory, unmounts in reverse order, then immediately `exec`s stock `/init`; it does not mount over stock `/proc`, `/sys`, `/dev`, or `/tmp`
- control mutation: `system/etc/ramdisk/build.prop` changed `ro.bootimage.build.id` from `AQ3A.250924.001` to `AQ3A.250924.EXP008`; file mode stayed `0644`
- Windows evidence: `C:\Users\cchee\projects\expose\roms-etc\nothing-init-boot-drills\20260428T102456Z-init-boot-a-private-mount-inventory-001-windows\`; Mac copy `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-init-boot-drills/20260428T102456Z-init-boot-a-private-mount-inventory-001-windows/`
- result: flash and reboot exited `0`; Android returned with `sys.boot_completed=1` at the runner's `30` second poll, slot `_a`, verified boot `orange`, stock fingerprints, and `ro.bootimage.build.id=AQ3A.250924.EXP008`; the stock restore then returned with `ro.bootimage.build.id=AQ3A.250924.001`
- execution marker result: `post-probe-logcat-all.txt` recorded private `proc` mounted on `/expose-proc`, private `sysfs` mounted on `/expose-sys`, private `devtmpfs` mount on `/expose-dev` failed, bounded `/proc/mounts` lines, `drm=version`, missing `/expose-sys/class/graphics`, missing `/expose-dev/block/by-name`, successful unmount of `/expose-sys` and `/expose-proc`, and handoff to `/init.expose-stock`

Interpretation:

- private `proc` and `sysfs` setup before stock init is tolerated when unmounted before handoff
- private `devtmpfs` did not mount in this context, so the failed scout's `/dev` behavior remains a separate risk boundary
- this result makes canonical mountpoint pollution less likely to be the only issue; next steps should isolate either private `/dev` setup or one additional private `sysfs` observation rather than reintroducing the full scout

Persistent `init_boot_a` private dev tmpfs isolation, 2026-04-28:

- builder: `scripts/build-phase0-init-boot-probe-image.sh` at repo commit `60f5495` with `PROBE_MODE=init-wrapper-private-dev-tmpfs-isolation-with-build-prop`
- artifact label: `initboot-private-dev-tmpfs-isolation-001`
- artifact directories: Linux `/home/ccheever/expose-build/probes/nothing-4a-pro/initboot-private-dev-tmpfs-isolation-001/`, Mac `/Users/ccheever/expose-build/probes/nothing-4a-pro/initboot-private-dev-tmpfs-isolation-001/`
- stock input image: `/home/ccheever/expose-build/firmware/nothing-4a-pro/windows-readbacks/20260428-0024-fresh-bootchain-readback/ReadBack_COM3_0x43cb8c00_init_boot_a_init_boot.img`, SHA-256 `2c062e4af85a0a755dc0d82b63644e5cc29fc119fb7d31220555f4147f3db1e0`
- output image: `/home/ccheever/expose-build/probes/nothing-4a-pro/initboot-private-dev-tmpfs-isolation-001/init_boot.img`, SHA-256 `2afb0d5310e080730265dd90ec8096b3c7c0522cbe0c37f0cd7acdd602200fb1`, size `8388608`
- wrapper shape: stock `/init` moved to `/init.expose-stock`; static ARM64 BusyBox added with private tmpfs/device-node helpers; new `/init` creates `/dev/kmsg` only if needed, mounts private tmpfs at `/expose-devtmp`, creates `null`, `zero`, `random`, `urandom`, and `kmsg` character devices there, writes one marker through private `/expose-devtmp/kmsg`, unmounts `/expose-devtmp`, then immediately `exec`s stock `/init`; it does not mount over stock `/proc`, `/sys`, `/dev`, or `/tmp`, and it does not mount `devtmpfs`
- control mutation: `system/etc/ramdisk/build.prop` changed `ro.bootimage.build.id` from `AQ3A.250924.001` to `AQ3A.250924.EXP009`; file mode stayed `0644`
- Windows evidence: `C:\Users\cchee\projects\expose\roms-etc\nothing-init-boot-drills\20260428T103632Z-init-boot-a-private-dev-tmpfs-isolation-001-windows\`; Mac copy `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-init-boot-drills/20260428T103632Z-init-boot-a-private-dev-tmpfs-isolation-001-windows/`
- runner note: the first stdin-backed PowerShell run stopped after `adb reboot bootloader` because `adb` consumed the remaining stdin; the phone was in fastboot, and the drill resumed with a file-backed PowerShell runner
- result: flash and reboot exited `0`; Android returned with `sys.boot_completed=1` at the runner's `30` second poll, slot `_a`, verified boot `orange`, stock fingerprints, and `ro.bootimage.build.id=AQ3A.250924.EXP009`; the stock restore then returned at the `30` second poll with `ro.bootimage.build.id=AQ3A.250924.001`
- execution marker result: `post-probe-logcat-all.txt` recorded private tmpfs mounted on `/expose-devtmp`, successful creation of private `null`, `zero`, `random`, `urandom`, and `kmsg` character devices, a successful write through `/expose-devtmp/kmsg`, successful unmount of `/expose-devtmp`, and handoff to `/init.expose-stock`; `post-restore-expose-markers.txt` was empty

Interpretation:

- a private tmpfs-backed device skeleton before stock init is tolerated when unmounted before handoff
- the earlier private `devtmpfs` failure is not a general inability to create device nodes from the wrapper; it is narrower to `devtmpfs` availability/permissions or to canonical `/dev` side effects
- the next boundary can be either a tiny private `/proc` + private dev tmpfs combined service substrate, or a direct but still short-lived handoff experiment that starts one controlled helper before returning to stock init

Persistent `init_boot_a` private proc/dev tmpfs substrate, 2026-04-28:

- builder: `scripts/build-phase0-init-boot-probe-image.sh` at repo commit `f8d5e88` with `PROBE_MODE=init-wrapper-private-proc-dev-tmpfs-substrate-with-build-prop`
- artifact label: `initboot-private-proc-dev-tmpfs-substrate-001`
- artifact directories: Linux `/home/ccheever/expose-build/probes/nothing-4a-pro/initboot-private-proc-dev-tmpfs-substrate-001/`, Mac `/Users/ccheever/expose-build/probes/nothing-4a-pro/initboot-private-proc-dev-tmpfs-substrate-001/`
- output image SHA-256: `e730468419d016229544ade7ebd2836711d35c7d5beec574614aa47dc603616b`, size `8388608`
- control mutation: `system/etc/ramdisk/build.prop` changed `ro.bootimage.build.id` from `AQ3A.250924.001` to `AQ3A.250924.EXP010`
- Windows evidence: `C:\Users\cchee\projects\expose\roms-etc\nothing-init-boot-drills\20260428T104828Z-init-boot-a-private-proc-dev-tmpfs-substrate-001-windows\`; Mac copy `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-init-boot-drills/20260428T104828Z-init-boot-a-private-proc-dev-tmpfs-substrate-001-windows/`
- result: flash and reboot exited `0`; Android returned with `sys.boot_completed=1` at the runner's `30` second poll, slot `_a`, stock fingerprints, and `ro.bootimage.build.id=AQ3A.250924.EXP010`; the stock restore then returned at the `30` second poll with `ro.bootimage.build.id=AQ3A.250924.001`
- marker result: `post-probe-expose-markers.txt` was empty, and `post-probe-logcat-all.txt` did not retain `EXPOSE-SUBSTRATE` or helper markers

Interpretation:

- EXP010 proved the image could boot and restore, but it did not prove the helper substrate because the marker path was negative
- the right follow-up was an observability-only rerun with duplicated marker writes and a short hold, not a larger functional step

Persistent `init_boot_a` private substrate observe rerun, 2026-04-28:

- builder: `scripts/build-phase0-init-boot-probe-image.sh` at repo commit `39325c7` with `PROBE_MODE=init-wrapper-private-proc-dev-tmpfs-substrate-observe-with-build-prop`
- artifact label: `initboot-private-proc-dev-tmpfs-substrate-observe-001`
- artifact directories: Linux `/home/ccheever/expose-build/probes/nothing-4a-pro/initboot-private-proc-dev-tmpfs-substrate-observe-001/`, Mac `/Users/ccheever/expose-build/probes/nothing-4a-pro/initboot-private-proc-dev-tmpfs-substrate-observe-001/`
- stock input image: `/home/ccheever/expose-build/firmware/nothing-4a-pro/windows-readbacks/20260428-0024-fresh-bootchain-readback/ReadBack_COM3_0x43cb8c00_init_boot_a_init_boot.img`, SHA-256 `2c062e4af85a0a755dc0d82b63644e5cc29fc119fb7d31220555f4147f3db1e0`
- output image: `/home/ccheever/expose-build/probes/nothing-4a-pro/initboot-private-proc-dev-tmpfs-substrate-observe-001/init_boot.img`, SHA-256 `50f2524b97804eb7f80f3bbc1efd12fc94ae6471212d3c088c5f4ca70e41a251`, size `8388608`
- wrapper shape: stock `/init` moved to `/init.expose-stock`; static ARM64 BusyBox added with `/bin/sh`, mount helpers, private device-node helpers, `head`, and `sleep`; new `/init` mounts private `/expose-proc` and private tmpfs `/expose-devtmp`, creates `null`, `zero`, `random`, `urandom`, and `kmsg`, starts one short-lived helper, waits for it, holds for `2` seconds, unmounts both private filesystems, then `exec`s stock `/init`
- control mutation: `system/etc/ramdisk/build.prop` changed `ro.bootimage.build.id` from `AQ3A.250924.001` to `AQ3A.250924.EXP011`; file mode stayed `0644`
- Windows evidence: `C:\Users\cchee\projects\expose\roms-etc\nothing-init-boot-drills\20260428T175642Z-init-boot-a-private-proc-dev-tmpfs-substrate-observe-001-windows\`; Mac copy `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-init-boot-drills/20260428T175642Z-init-boot-a-private-proc-dev-tmpfs-substrate-observe-001-windows/`
- result: flash and reboot exited `0`; Android returned with `sys.boot_completed=1`, slot `_a`, verified boot `orange`, stock fingerprints, and `ro.bootimage.build.id=AQ3A.250924.EXP011`; the stock restore then returned with `sys.boot_completed=1`, slot `_a`, stock fingerprints, and `ro.bootimage.build.id=AQ3A.250924.001`
- execution marker result: `post-probe-expose-markers.txt` recorded `46` marker lines, including private `proc` mounted on `/expose-proc`, private tmpfs mounted on `/expose-devtmp`, all five private device nodes present, the helper running with parent PID `1`, helper reads of `/expose-proc/self/status` and `/expose-proc/mounts`, helper exit status `0`, successful unmounts of `/expose-devtmp` and `/expose-proc`, and handoff to `/init.expose-stock`; the post-restore marker file contained no real marker lines

Interpretation:

- a tiny private `/proc` + private tmpfs device substrate can run a short-lived shell helper before stock init and still boot/restore cleanly
- this establishes a minimal service substrate boundary for future early-userspace work: one controlled helper, private mountpoints only, explicit unmount before handoff
- the next persistent `init_boot` step should add one small behavior inside this substrate, not expand to canonical mountpoints or a no-handoff OS session

Persistent `init_boot_a` native private substrate helper, 2026-04-28:

- builder: `scripts/build-phase0-init-boot-probe-image.sh` at repo commit `7389d53` with `PROBE_MODE=init-wrapper-private-proc-dev-tmpfs-native-substrate-with-build-prop`
- artifact label: `initboot-private-proc-dev-tmpfs-native-substrate-001`
- artifact directories: Linux `/home/ccheever/expose-build/probes/nothing-4a-pro/initboot-private-proc-dev-tmpfs-native-substrate-001/`, Mac `/Users/ccheever/expose-build/probes/nothing-4a-pro/initboot-private-proc-dev-tmpfs-native-substrate-001/`
- stock input image: `/home/ccheever/expose-build/firmware/nothing-4a-pro/windows-readbacks/20260428-0024-fresh-bootchain-readback/ReadBack_COM3_0x43cb8c00_init_boot_a_init_boot.img`, SHA-256 `2c062e4af85a0a755dc0d82b63644e5cc29fc119fb7d31220555f4147f3db1e0`
- output image: `/home/ccheever/expose-build/probes/nothing-4a-pro/initboot-private-proc-dev-tmpfs-native-substrate-001/init_boot.img`, SHA-256 `e4573fd57a9ef78f1aeaf92a46aefec556103fff87a0ec6f10ae198c1665c9b6`, size `8388608`
- native helper: static AArch64 ELF `/bin/expose-substrate-native-helper`, SHA-256 `6d06975cc54d1126ae275b2ec9539bced10032f65890653bbdaed2ced49abe5a`
- wrapper shape: same private substrate envelope as EXP011, but the helper is the native ELF rather than a shell script; the wrapper mounts private `/expose-proc` and private tmpfs `/expose-devtmp`, creates `null`, `zero`, `random`, `urandom`, and `kmsg`, starts the native helper, waits for it, holds for `2` seconds, unmounts both private filesystems, then `exec`s stock `/init`
- control mutation: `system/etc/ramdisk/build.prop` changed `ro.bootimage.build.id` from `AQ3A.250924.001` to `AQ3A.250924.EXP012`; file mode stayed `0644`
- Windows evidence: `C:\Users\cchee\projects\expose\roms-etc\nothing-init-boot-drills\20260428T181611Z-init-boot-a-private-proc-dev-tmpfs-native-substrate-001-windows\`; Mac copy `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-init-boot-drills/20260428T181611Z-init-boot-a-private-proc-dev-tmpfs-native-substrate-001-windows/`
- result: flash and reboot exited `0`; Android returned with `sys.boot_completed=1`, slot `_a`, verified boot `orange`, stock fingerprints, and `ro.bootimage.build.id=AQ3A.250924.EXP012`; the stock restore then returned with `sys.boot_completed=1`, slot `_a`, stock fingerprints, and `ro.bootimage.build.id=AQ3A.250924.001`
- execution marker result: `post-probe-expose-markers.txt` recorded `45` marker lines, including native helper PID `130`, parent PID `1`, `native=1`, `uname` for the stock kernel, native reads of `/expose-proc/self/status` and `/expose-proc/mounts`, all five private device nodes present with expected major/minor numbers, native exit status `0`, successful unmounts of `/expose-devtmp` and `/expose-proc`, and handoff to `/init.expose-stock`; the post-restore marker file contained no real marker lines

Interpretation:

- Expose-compiled native AArch64 code can run from persistent `init_boot_a` as an early-userspace helper under PID 1 supervision and return to stock Android cleanly
- the native helper confirms the private substrate is sufficient for a minimal service process without relying on shell semantics inside the helper
- the next step should keep this same envelope and add one small native capability, such as a private file-backed state handoff or a bounded native supervisor loop that exits before stock handoff

Persistent `init_boot_a` native stage0 supervisor failure and recovery, 2026-04-28:

- builder: `scripts/build-phase0-init-boot-probe-image.sh` at repo commit `0485d43` with `PROBE_MODE=init-wrapper-private-proc-dev-tmpfs-native-stage0-supervisor-with-build-prop`
- artifact label: `initboot-private-proc-dev-tmpfs-native-stage0-supervisor-001`
- artifact directories: Linux `/home/ccheever/expose-build/probes/nothing-4a-pro/initboot-private-proc-dev-tmpfs-native-stage0-supervisor-001/`, Mac `/Users/ccheever/expose-build/probes/nothing-4a-pro/initboot-private-proc-dev-tmpfs-native-stage0-supervisor-001/`
- stock input image: `/home/ccheever/expose-build/firmware/nothing-4a-pro/windows-readbacks/20260428-0024-fresh-bootchain-readback/ReadBack_COM3_0x43cb8c00_init_boot_a_init_boot.img`, SHA-256 `2c062e4af85a0a755dc0d82b63644e5cc29fc119fb7d31220555f4147f3db1e0`
- output image: `/home/ccheever/expose-build/probes/nothing-4a-pro/initboot-private-proc-dev-tmpfs-native-stage0-supervisor-001/init_boot.img`, SHA-256 `ced1484152bc5e6c5a21e0af08429fcc5715cdcb9b962cb1c9ba31d6b4d67aff`, size `8388608`
- native supervisor: static AArch64 ELF `/bin/expose-stage0-supervisor`, SHA-256 `60af367722cb862eec97e40cc6e99f1bc99028aa87c0070dacfce011c6db2735`
- wrapper shape: same private substrate envelope as EXP012, but the native ELF forks and reaps a child, logs heartbeat markers for a `30` second dwell, exits, then the wrapper is expected to unmount private filesystems and hand off to stock `/init`
- control mutation: `system/etc/ramdisk/build.prop` changed `ro.bootimage.build.id` from `AQ3A.250924.001` to `AQ3A.250924.EXP013`; file mode stayed `0644`
- Windows drill evidence: `C:\Users\cchee\projects\expose\roms-etc\nothing-init-boot-drills\20260428T182951Z-init-boot-a-private-proc-dev-tmpfs-native-stage0-supervisor-001-windows\`; Mac copy `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-init-boot-drills/20260428T182951Z-init-boot-a-private-proc-dev-tmpfs-native-stage0-supervisor-001-windows/`
- flash result: `fastboot flash init_boot_a` sent `8192 KB`, wrote `init_boot_a` `OKAY`, and exited `0`; `fastboot reboot` also returned `OKAY`
- failure result: Android did not return to ADB during the runner window, the runner could not enter fastboot for automatic restore, `probe_boot_ok=False`, `restore_boot_ok=False`, `post_probe_marker_count=0`, and `post_restore_marker_count=0`
- recovery screen: after physical key intervention the phone reached the bootloader fastboot menu with `Restart Bootloader` selected; Windows fastboot saw serial `003163628001520`
- manual Windows restore image: `C:\Users\cchee\projects\expose\roms-etc\NothingPhoneUnbrickFiles\ReadBackFiles-pink-20260428-0024-fresh-bootchain-readback\ReadBack_COM3_0x43cb8c00_init_boot_a_init_boot.img`
- manual Windows restore evidence: `C:\Users\cchee\projects\expose\roms-etc\nothing-recovery-evidence\20260428T1138Z-windows-fastboot-restore-stock-after-stage0-supervisor-001\`; Mac copy `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-recovery-evidence/20260428T1138Z-windows-fastboot-restore-stock-after-stage0-supervisor-001/`
- manual Windows restore result: `fastboot flash init_boot_a` sent `8192 KB`, wrote `init_boot_a` `OKAY`, `fastboot reboot` returned `OKAY`, and Android returned over ADB
- post-restore Android state: `sys.boot_completed=1`, slot `_a`, `ro.bootimage.build.id=AQ3A.250924.001`, `ro.bootimage.build.fingerprint=Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2602042215:user/release-keys`, and `ro.build.fingerprint=Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2602042215:user/release-keys`

Interpretation:

- EXP013 crossed the safe persistent `init_boot_a` envelope found by EXP011 and EXP012; a fork/reap native supervisor with a `30` second dwell did not produce a stock handoff observable by Android
- because no post-probe markers were captured, the failure cannot distinguish supervisor entry failure, child/supervisor failure, wrapper wait failure, handoff failure, or early reboot before log retention
- the phone remained recoverable through bootloader fastboot and stock `init_boot_a` restore, but this is now a known high-risk boundary for the pink unit
- do not repeat this exact supervisor probe as a default step; future persistent `init_boot_a` work should either shorten the dwell dramatically and add a marker before supervisor launch, or continue risky stage0 work through the silver temporary-boot source-kernel lane where recovery is less dependent on persistent partition restore

If no non-persistent path exists, `init_boot` work is a persistent flash experiment, not an ordinary probe.

## Windows Execution Template

Use this for each temporary boot probe:

```powershell
$adb = 'C:\Users\cchee\Android\platform-tools\adb.exe'
$fastboot = 'C:\Users\cchee\Android\platform-tools\fastboot.exe'
$image = 'C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\<probe-label>\boot.img'
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$out = "C:\Users\cchee\projects\expose\roms-etc\pink-probe-$stamp"

New-Item -ItemType Directory -Force -Path $out | Out-Null
& $adb devices -l | Tee-Object -FilePath (Join-Path $out 'adb-devices-before.txt')
Get-FileHash -Algorithm SHA256 $image | Tee-Object -FilePath (Join-Path $out 'boot-image.sha256.txt')

& $adb reboot bootloader
Start-Sleep -Seconds 3
& $fastboot devices | Tee-Object -FilePath (Join-Path $out 'fastboot-devices.txt')
& $fastboot boot $image 2>&1 | Tee-Object -FilePath (Join-Path $out 'fastboot-boot.txt')

& $adb wait-for-device
& $adb devices -l | Tee-Object -FilePath (Join-Path $out 'adb-devices-after.txt')
& $adb shell getprop | Out-File -Encoding utf8 (Join-Path $out 'getprop.txt')
& $adb shell uname -a | Out-File -Encoding utf8 (Join-Path $out 'uname.txt')
& $adb shell logcat -d -b all | Out-File -Encoding utf8 (Join-Path $out 'logcat-all.txt')
```

If `adb wait-for-device` does not return promptly, do not improvise. Check Windows USB state:

```powershell
Get-PnpDevice -PresentOnly | Where-Object {
  $_.InstanceId -match 'VID_05C6&PID_9008|VID_18D1|VID_05C6|VID_2A70' -or
  $_.FriendlyName -match 'Qualcomm|QDLoader|Android|ADB|Fastboot|Nothing|MTP|Bootloader'
} | Format-Table -AutoSize Status,Class,FriendlyName,InstanceId
```

Then choose the recovery route based on the observed mode:

- Android ADB: continue capture
- fastboot: capture `fastboot getvar all`, then `fastboot reboot`
- Qualcomm `9008`: use LLP 0113

## Linux Build Template

The exact script may change as the repo tooling improves, but the build machine should produce this shape:

```bash
export EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
export NOTHING_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro"
export PROBE_ROOT="$EXPOSE_BUILD_ROOT/probes/nothing-4a-pro"
export LABEL="noop-repack-001"
export OUT="$PROBE_ROOT/$LABEL"

mkdir -p "$OUT"

cp /path/to/stock/ReadBack_COM3_0x43cb8c00_boot_a_boot.img "$OUT/stock-boot.img"
sha256sum "$OUT/stock-boot.img" > "$OUT/stock-boot.img.sha256"

# Unpack and repack with AOSP boot image tools or an equivalent pinned tool.
# The first implementation task is to turn this section into a repo script
# that preserves header version, page size, cmdline, OS version, and image layout.

sha256sum "$OUT/boot.img" > "$OUT/boot.img.sha256"
```

The first repo script this plan wants is:

```text
scripts/repack-nothing-phone-stock-boot-image.sh
```

It should:

- require an explicit input boot image
- require an explicit output directory
- print the input SHA-256
- unpack the boot image
- preserve all boot header fields that `unpack_bootimg` exposes
- repack without semantic changes
- print the output SHA-256
- write a manifest

Do not hide boot-image metadata in transient terminal output. It must land in a manifest that can travel with the artifact.

## Stop-Loss Rules

Stop and reassess if any of these happen:

- a no-op repack fails to boot
- Windows sees Qualcomm `9008`
- the phone stops reaching ADB after a temporary boot
- fastboot reports a boot failure for a custom image after accepting stock
- the probe requires persistent `init_boot` modification earlier than M6
- evidence capture cannot explain what was booted

In a stop-loss state, the next move is documentation and recovery, not a second random image.

## Why Not Build Everything On Windows

Windows can run `adb` and `fastboot`, but it is the wrong default for boot artifact production.

Reasons:

- most Android boot-image tooling assumes Linux paths, shell semantics, and Python environments
- kernel build instructions and dependencies are Linux-first
- reproducing exact build environments is easier under the existing `~/expose-build` convention
- WSL adds USB and filesystem boundary questions without solving recovery

Windows remains essential because the proven service recovery tool is Windows-native and already configured.

## Why Not Operate The Phone From Linux

Operating the phone from Linux is reasonable later, especially once a Linux workstation is physically attached to the device and `adb` / `fastboot` are proven there.

It is not the best next step because:

- the phone is currently stable on Windows
- Windows platform-tools already proved `fastboot boot`
- the Qualcomm `9008` recovery path is Windows-native
- moving USB hosts now adds an extra variable before the no-op repack milestone

Once M2 and M3 are boring, a Linux-attached execution path can be added for convenience and automation.

## Execution Order

1. Commit this plan.
2. Copy the stock `boot_a` readback image to the Linux build machine.
3. Implement or run the no-op repack tooling on Linux.
4. Copy the no-op repack artifact directory to the Windows probe inbox.
5. Run the Windows execution template.
6. If M2 passes, try a metadata/cmdline marker probe.
7. If marker observability is insufficient, move to a kernel printk marker.
8. Only after those are repeatable, discuss `init_boot` and early userspace.

The operating principle is simple:

> Every step should either boot and leave evidence, or fail in a way that sends us back to a known-good Android or LLP 0113 recovery path.
