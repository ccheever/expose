# LLP 0114: Nothing Phone Temporary Boot Probe Cross-Machine Plan

**Type:** Plan
**Status:** Active
**Systems:** Boot, Recovery, Build, Device Support, Operations
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-27
**Revised:** 2026-04-29
**Related:** LLP 0099, LLP 0103, LLP 0107, LLP 0110, LLP 0111, LLP 0112, LLP 0113

## Summary

This plan defines the execution path for moving Nothing Phone (4a) Pro
(`FroggerPro` / `A069P`) hardware toward booting Expose-controlled software.

The original key split was:

> **Build and repack boot artifacts on the Linux build machine. Operate the phone, run `fastboot boot`, and recover from failures on the Windows machine.**

That remains the right split for the pink unit because:

- Android boot-image tooling, kernel builds, `mkbootimg`, `unpack_bootimg`, `dtc`, Clang/LLVM, and shell evidence tooling are Linux-native.
- The phone is currently attached to Windows and the proven Qualcomm `9008` recovery route is Windows `NothingFlashTool` with the staged `25111Pro` service package.
- Windows can run `adb` / `fastboot` reliably enough for the device operation step, but it should not become the primary kernel build environment.

As of 2026-04-28, LLP 0107 also allows a second experiment lane:

> **Pink remains the primary `init_boot` / early-userspace unit; silver may run Linux-side device-operation experiments after a fresh baseline capture; black becomes the replacement reserve candidate.**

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

For the pink unit, keep using Linux for builds and Windows for device operation
unless a later entry says otherwise. For the silver unit, Linux can now own both
build and device operation once the fresh baseline capture succeeds. Do not mix
pink and silver in the same evidence bundle.

### Linux silver device bench

The silver unit is connected to the Linux build machine as of the accelerated
2026-04-28 posture. Its first job was to produce fresh local evidence:

```bash
adb devices -l
export ANDROID_SERIAL=<silver-serial>
./scripts/collect-nothing-phone-device-info.sh
./scripts/capture-nothing-phone-bootloader-state.sh --label silver-linux-20260428
ANDROID_SERIAL=$ANDROID_SERIAL ./scripts/review-nothing-phone-stock-restore-set.sh
```

Only after those artifacts exist should silver take new persistent write risk.
The target slot, target partition, input image, stock restore image, and recovery
route must be named before the write.

Initial result, 2026-04-28:

- serial: `00339362A000940`
- stock-state bundle: `/home/ccheever/expose-build/firmware/nothing-4a-pro/stock-state/20260428T100812Z/`
- bootloader-state bundle: `/home/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T100822Z-silver-linux-20260428/`
- restore-set review: `/home/ccheever/expose-build/firmware/nothing-4a-pro/restore-set-review/20260428T100915Z/`
- Android state after capture: `sys.boot_completed=1`, slot `_a`
- live system fingerprint: `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
- live bootimage fingerprint: `Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2601281407:user/release-keys`
- restore review status: `adjacent-staged-set-only`; the staged `2603231635` archive is not an exact restore set for silver's live `2601281407` bootimage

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

Repo helper:

- `scripts/run-nothing-phone-windows-fastboot-boot-probe.ps1` runs a
  non-persistent `fastboot boot` probe from Windows, verifies the boot-image
  hash/length, captures pre/post ADB state, and stores evidence under
  `roms-etc\nothing-fastboot-boot-probes\`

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

### M7: Built-In Initramfs Probe

Goal:

> Test whether a source-built kernel can provide an early userspace path through
> `CONFIG_INITRAMFS_SOURCE`, without flashing `init_boot`.

This is different from the negative M6 ramdisk probes above. Those supplied an
external `boot.img` or raw fastboot ramdisk and were ignored in favor of the
installed `init_boot` generic ramdisk. A built-in kernel initramfs is unpacked by
the kernel before init selection, so it can add a unique `/expose-init` path
without replacing the installed stock `/init`.

Builder/tooling update:

- `scripts/build-nothing-phone-source-kernel-boot-probe.sh` now supports
  `BUILTIN_INITRAMFS_DIR`, `BOOT_CMDLINE_APPEND`, and `BOOT_CMDLINE_OVERRIDE`
- the builder records the built-in initramfs manifest and boot cmdline inputs in
  `inputs.txt` and `manifest.txt`
- the manifest path now preserves source boot-header fields separately from the
  repacked output fields for future builds
- `scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh` codifies the
  silver built-in initramfs lane by compiling a static native `/expose-init`,
  assembling the initramfs root, and delegating boot-image packaging to
  `scripts/build-nothing-phone-source-kernel-boot-probe.sh`
- the same builder can now embed stock vendor-ramdisk modules, optionally
  expand `modules.load` through `modules.dep` into dependency-first load order,
  and compile read-only by-name inspection plus storage parse/mount hooks into
  the native PID 1
- `src/phase0/nothing-builtin-init/expose-init.c` is the first native PID 1
  payload for this lane; it logs to `/dev/kmsg` and immediately `execve`s stock
  `/init`

Silver Linux probe, 2026-04-28:

- device serial: `00339362A000940`
- stock baseline before probe: `/home/ccheever/expose-build/firmware/nothing-4a-pro/stock-state/20260428T100812Z/`
- pre-probe bootloader capture:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T103253Z-pre-bootimg-builtin-initramfs-001-silver-fastboot/`
- stock boot container: `/home/ccheever/expose-build/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/image-boot/boot.img`, SHA-256 `119191c2641ab69d329200b5af3046a03e0d25e85d7b7947ec667fe6ee7377d4`
- built-in initramfs root: `/home/ccheever/expose-build/initramfs/nothing-builtin-initramfs-001/root`
- initramfs shape: static ARM64 BusyBox at `/bin/busybox`, `/bin/sh`, `/bin/mkdir`, `/bin/mknod`, `/bin/sleep`, and `/expose-init`
- boot artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-initramfs-001-silver/boot.img`
- boot artifact SHA-256: `c7b32eba14a69b6a82e38c308659db6f66c820c4fa21c861cd2ed137d948869b`
- replacement kernel SHA-256: `e586783373a960f60265de4bfee71e2ed8bdff37b41983d94bc11590a8bcf6de`
- config deltas: `CONFIG_INITRAMFS_SOURCE=/home/ccheever/expose-build/initramfs/nothing-builtin-initramfs-001/root`, `CONFIG_MODULE_SIG_PROTECT=n`, `CONFIG_SYSTEM_TRUSTED_KEYS` set to the extracted stock module-signing cert
- boot cmdline append: `rdinit=/expose-init init=/expose-init expose.probe=builtin-initramfs-001 panic=30`
- runner evidence bundle: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T103253Z-bootimg-builtin-initramfs-001-silver/`
- Android evidence bundle: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T103330Z/`
- post-probe bootloader capture: `/home/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T103335Z-post-bootimg-builtin-initramfs-001-silver-fastboot/`

Result:

- `fastboot boot` handed off and Android returned
- post-probe Android summary reported `sys_boot_completed=1`, slot `_a`,
  verified boot state `orange`, and the stock system fingerprint
  `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
- `/proc/version` during the probe showed the source-built kernel marker
  `kleaf@expose-builtin-initramfs`
- logcat recorded the kernel selecting `/expose-init`, then:
  `EXPOSE-BUILTIN-INITRAMFS: tag=builtin-initramfs-001 event=entered argv=`
  and
  `EXPOSE-BUILTIN-INITRAMFS: tag=builtin-initramfs-001 event=handoff target=/init`
- stock first-stage init started immediately afterward
- after the post-probe bootloader-state capture rebooted the device, silver was
  back in installed stock Android with `sys.boot_completed=1`, slot `_a`, and
  `/proc/version` `kleaf@build-host`

Interpretation:

- the earlier M6 "no non-persistent path" conclusion is superseded for
  source-built kernels with a built-in initramfs; it remains true for ordinary
  external `boot.img` and raw fastboot ramdisk inputs
- silver now has a Linux-only reversible early-userspace lane: custom PID 1 code
  can run from a non-persistent `fastboot boot` image and hand off to installed
  stock `init_boot`
- this does not install Expose and does not prove a persistent source-kernel or
  `init_boot` image on silver; it does provide the fastest low-write path for
  iterating early userspace on the Linux bench

Native `/expose-init` follow-up, 2026-04-28:

- builder: `scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh`
- native source: `src/phase0/nothing-builtin-init/expose-init.c`
- label: `bootimg-builtin-native-initramfs-001-silver`
- probe tag: `builtin-native-initramfs-001`
- boot artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-initramfs-001-silver/boot.img`
- boot artifact SHA-256: `cf92f3be5d0cf349ce83ab74d8e836ef138ae906244e617dda80e826d913b5e1`
- native `/expose-init` artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-initramfs-001-silver/native-init/expose-init`
- native `/expose-init` SHA-256: `63eaabdbb0d7d432ae7572e855fe37eb8fa2008d191eaed9e2393b0963f3ec6d`
- replacement kernel SHA-256: `b6bc7da558dd3c2a42f0d5c463424cb839f90492d4d49b68fe7bdd8dcf156aee`
- initramfs shape: only static native `/expose-init` plus empty `/dev`, `/proc`,
  and `/sys`; no BusyBox shell is present
- boot cmdline append: `rdinit=/expose-init init=/expose-init expose.probe=builtin-native-initramfs-001 panic=30`
- runner evidence bundle: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T104503Z-bootimg-builtin-native-initramfs-001-silver/`
- Android evidence bundle: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T104539Z/`
- post-probe bootloader capture: `/home/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T104546Z-post-bootimg-builtin-native-initramfs-001-silver-fastboot/`

Native result:

- `fastboot boot` sent `98304 KB`, booted `OKAY`, and Android returned
- post-probe Android summary reported `sys_boot_completed=1`, slot `_a`,
  verified boot state `orange`, and the stock system fingerprint
  `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
- `/proc/version` during the probe showed `kleaf@expose-builtin-native`
- logcat recorded `Run /expose-init as init process`, then
  `EXPOSE-BUILTIN-NATIVE-INIT: tag=builtin-native-initramfs-001 event=entered native=1 argc=1 argv0=/expose-init`
  and
  `EXPOSE-BUILTIN-NATIVE-INIT: tag=builtin-native-initramfs-001 event=handoff target=/init argv_count=1`
- stock first-stage init started immediately afterward
- after the post-probe bootloader-state capture rebooted the phone, silver was
  back on installed stock Android with `sys.boot_completed=1`, slot `_a`, stock
  fingerprint, and `/proc/version` `kleaf@build-host`

Native interpretation:

- the built-in initramfs lane now runs Expose-compiled native AArch64 code as
  PID 1, not just a BusyBox shell script
- the handoff path is reproducible from repo scripts, so future M7 iterations
  should modify the native payload in small increments rather than hand-editing
  initramfs roots on the Linux host

Native private observation follow-up, 2026-04-28:

- code change: `src/phase0/nothing-builtin-init/expose-init.c` now has an
  `EXPOSE_ENABLE_PRIVATE_OBSERVATION` compile-time path that performs one
  bounded observation before handoff
- builder input: `NATIVE_INIT_OBSERVE_PRIVATE_FS=1`
- label: `bootimg-builtin-native-private-observe-001-silver`
- probe tag: `builtin-native-private-observe-001`
- boot artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-private-observe-001-silver/boot.img`
- boot artifact SHA-256: `94780b3e98f6468d9359ca7a617c475e5dc699d25f37fc54ce93d06c4e60fedd`
- native `/expose-init` SHA-256: `e883d8082f7ac66ab00f4138560869ad47142dad784e1d23787d34b05534055c`
- replacement kernel SHA-256: `13099c80058148c2f3ef82eada4718cd5e14ae3ebbb47c5fe2d3079aa4e57d11`
- boot cmdline append: `rdinit=/expose-init init=/expose-init expose.probe=builtin-native-private-observe-001 panic=30`
- runner evidence bundle: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T174811Z-bootimg-builtin-native-private-observe-001-silver/`
- Android evidence bundle: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T174848Z/`
- post-probe bootloader capture: `/home/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T174853Z-post-bootimg-builtin-native-private-observe-001-silver-fastboot/`

Private observation result:

- `fastboot boot` sent `98304 KB`, booted `OKAY`, and Android returned
- post-probe Android summary reported `sys_boot_completed=1`, slot `_a`,
  verified boot state `orange`, and the stock system fingerprint
  `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
- `/proc/version` during the probe showed `kleaf@expose-builtin-observe`
- native PID 1 logged `uname` as
  `Linux 6.6.92-android15-8-g3637f4904cf5-ab13944661-4k+ aarch64`
- private `proc` mounted on `/expose-proc` and private `sysfs` mounted on
  `/expose-sys`
- native PID 1 read bounded prefixes of `/expose-proc/cmdline`,
  `/expose-proc/version`, and `/expose-proc/mounts`
- `/expose-sys/class/graphics` was absent, while `/expose-sys/class/drm` and
  `/expose-sys/class/power_supply` existed
- both `/expose-sys` and `/expose-proc` unmounted successfully before handoff
- stock first-stage init started immediately afterward
- after the post-probe bootloader-state capture rebooted the phone, silver was
  back on installed stock Android with `sys.boot_completed=1`, slot `_a`, stock
  fingerprint, and `/proc/version` `kleaf@build-host`

Private observation interpretation:

- native PID 1 can mount private `proc` and `sysfs`, read useful bounded Linux
  state, unmount those filesystems, and hand off to stock init without breaking
  Android boot
- this keeps the failed M6 pre-Android scout isolated: private `proc`/`sysfs`
  observation is safe when it avoids canonical mountpoints and unmounts before
  handoff
- the conservative next boundary would be private `/dev` behavior or one more
  private `sysfs` observation; the silver-only stage0 dwell below deliberately
  tested the riskier no-handoff boundary because silver is now an aggressive
  Linux bench unit

Native no-handoff stage0 dwell probe, 2026-04-28:

- code change: `src/phase0/nothing-builtin-init/expose-init.c` now has an
  `EXPOSE_ENABLE_STAGE0_DWELL` compile-time path that does not hand off to
  stock `/init`; it mounts canonical early filesystems, runs bounded inventory
  probes, sleeps briefly, then tries `sysrq` crash with clean reboot fallback
- builder input: `NATIVE_INIT_STAGE0_DWELL=1`, `STAGE0_DWELL_SECONDS=20`
- label: `bootimg-builtin-native-stage0-dwell-001-silver`
- probe tag: `builtin-native-stage0-dwell-001`
- boot artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-dwell-001-silver/boot.img`
- boot artifact SHA-256: `5302a3d69db633213e46f3f6f4ca232084df5031341c934a2f327a7a01d4c18b`
- native `/expose-init` SHA-256: `6724ec5e256f667b1d32aeb386746a6d212716b9a352586dd55f3c9f19732fec`
- replacement kernel SHA-256: `da7b1666bea6e61baea3f2d2ed3de874cba6f1768199ee0f3457fb259cc7fcb0`
- boot cmdline append: `rdinit=/expose-init init=/expose-init expose.probe=builtin-native-stage0-dwell-001 panic=30`
- runner evidence bundle: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T180423Z-bootimg-builtin-native-stage0-dwell-001-silver/`
- Android evidence bundle after stock return: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T180604Z/`
- post-return bootloader capture: `/home/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T180609Z-post-bootimg-builtin-native-stage0-dwell-001-silver-fastboot/`

Stage0 dwell result:

- `fastboot boot` sent `98304 KB`, booted `OKAY`, and the runner observed the
  device leave fastboot
- the runner later observed installed Android return within the configured
  timeout; subsequent ADB checks reported slot `_a`, stock system fingerprint,
  and stock `/proc/version` `kleaf@build-host`
- Android post-return logs showed `ramoops` registering a pstore backend, but
  `/sys/fs/pstore` yielded `0` pulled files, unrooted shell `ls` hit permission
  denied, and stock init reported no `console-ramoops-0` file to copy
- no retained `EXPOSE-BUILTIN-NATIVE-INIT` lines were found in the post-return
  Android evidence

Stage0 dwell interpretation:

- a silver-only no-handoff stage0 attempt did not leave the phone stuck in
  fastboot, crash-only recovery, or a non-booting Android state; the phone
  returned to installed stock Android without persistent writes
- the evidence channel is insufficient for no-handoff internals: because the
  current path exits through crash/reboot instead of stock handoff, logcat did
  not retain the native PID 1 inventory lines and pstore did not provide
  console output
- do not treat this as proof that every stage0 inventory probe ran; treat it as
  proof that the no-handoff boundary is operationally survivable on silver and
  needs a better evidence channel before adding more OS behavior
- the next aggressive-but-useful M7 step should either add a durable evidence
  channel for no-handoff runs or use a dwell-then-handoff mode so the same-boot
  Android log path can capture the stage0 observations

Native stage0 dwell-then-handoff probe plan, 2026-04-28:

- code change: `src/phase0/nothing-builtin-init/expose-init.c` now also has an
  `EXPOSE_ENABLE_STAGE0_DWELL_HANDOFF` compile-time path
- builder input: `NATIVE_INIT_STAGE0_DWELL_HANDOFF=1`,
  `STAGE0_DWELL_SECONDS=20`
- planned label: `bootimg-builtin-native-stage0-handoff-001-silver`
- planned probe tag: `builtin-native-stage0-handoff-001`
- expected behavior: native PID 1 mounts canonical `/proc`, `/sys`, `/dev`, and
  `/tmp`; runs the same bounded private and canonical inventory as the
  no-handoff stage0 probe; waits briefly; unmounts those canonical filesystems
  in reverse; then `execve`s stock `/init`
- acceptance: silver returns to installed stock Android and the same-boot
  Android evidence contains `EXPOSE-BUILTIN-NATIVE-INIT` lines for stage0
  entry, canonical mount results, inventory, dwell countdown, cleanup, and
  stock handoff
- risk note: this probe touches canonical mountpoints before stock first-stage
  init, but unlike the no-handoff probe it explicitly unmounts them before
  handoff and does not write persistent partitions

Native stage0 dwell-then-handoff long result, 2026-04-28:

- label: `bootimg-builtin-native-stage0-handoff-001-silver`
- probe tag: `builtin-native-stage0-handoff-001`
- dwell: `20` seconds
- boot artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-handoff-001-silver/boot.img`
- boot artifact SHA-256: `b325720035c0eddb3a6cd1bed2ac85b2e14c1401ad9e0927448d01bedf81f213`
- native `/expose-init` SHA-256: `d69b4bd80e9ead292b0536c4282ae41092acadc01c297611e75caba0c67db9ad`
- replacement kernel SHA-256: `feb8767ce6c444c8c3dd0c3a993e9785fac3fa7ad58389af03f60f30b7e35a2d`
- runner evidence bundle: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T182138Z-bootimg-builtin-native-stage0-handoff-001-silver/`
- Android evidence bundle: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T182235Z/`
- post-return bootloader capture: `/home/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T182327Z-post-bootimg-builtin-native-stage0-handoff-001-silver-fastboot/`

Long result:

- `fastboot boot` sent `98304 KB`, booted `OKAY`, and the runner observed
  Android return
- the Android evidence was not from the source kernel: `/proc/version` reported
  stock `kleaf@build-host`, the kernel command line was the installed stock
  command line, and no retained `EXPOSE-BUILTIN-NATIVE-INIT` lines were found
- pstore did not provide a crash record: `/sys/fs/pstore` yielded `0` pulled
  files and unrooted shell `ls` was denied

Long interpretation:

- the 20-second dwell-then-handoff image did not strand silver, but it also did
  not produce a surviving source-kernel Android boot
- the most likely boundary is timing before stock first-stage init rather than
  the mere existence of the handoff path; the short isolation below tested that
  directly

Native stage0 dwell-then-handoff short result, 2026-04-28:

- label: `bootimg-builtin-native-stage0-handoff-short-001-silver`
- probe tag: `builtin-native-stage0-handoff-short-001`
- dwell: `3` seconds
- boot artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-handoff-short-001-silver/boot.img`
- boot artifact SHA-256: `f62a44e1209971dbd4ef332dbccd4d38a9cb8165e27ed71e3424769b5f3641f2`
- native `/expose-init` SHA-256: `3ef363ad00b30317594ab9074c9e310679ea197865b7b2a1fb81f8720123f13b`
- replacement kernel SHA-256: `81edce7105ec4e74165e1abcf0891b2b074abbf197bc5ed82c2053c6f02fd1e0`
- boot cmdline append: `rdinit=/expose-init init=/expose-init expose.probe=builtin-native-stage0-handoff-short-001 panic=30`
- runner evidence bundle: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T183232Z-bootimg-builtin-native-stage0-handoff-short-001-silver/`
- Android evidence bundle: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T183311Z/`
- post-return bootloader capture: `/home/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T183317Z-post-bootimg-builtin-native-stage0-handoff-short-001-silver-fastboot/`

Short result:

- `fastboot boot` sent `98304 KB`, booted `OKAY`, and Android returned under the
  source kernel
- post-probe Android summary reported `sys_boot_completed=1`, slot `_a`,
  verified boot state `orange`, and the stock system fingerprint
  `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
- `/proc/version` reported `kleaf@expose-stage0-handoff-short`
- logcat retained `37` `EXPOSE-BUILTIN-NATIVE-INIT` lines from native PID 1
- retained markers included `event=entered`, `event=stage0_enter mode=handoff
  dwell_seconds=3`, successful canonical mounts for `/proc`, `/sys`, and `/tmp`,
  `event=stage0_mount_failed target=/dev type=devtmpfs errno=19`, private
  `/expose-proc` and `/expose-sys` observations, `3`, `2`, and `1` second dwell
  countdown markers, cleanup, and `event=handoff target=/init argv_count=1`
- canonical inventory found `/sys/class/udc`, `/sys/class/drm`, and
  `/sys/class/power_supply`; `/dev/block` and `/dev/block/by-name` were absent
  before stock `ueventd`
- cleanup unmounted `/tmp`, `/sys`, and `/proc` before stock handoff
- after the post-probe bootloader-state capture rebooted the phone, silver was
  back on installed stock Android with `sys.boot_completed=1`, slot `_a`, and
  stock `/proc/version` `kleaf@build-host`

Short interpretation:

- a short source-kernel native PID 1 stage0 window can touch canonical `/proc`,
  `/sys`, and `/tmp`, inventory useful early surfaces, clean up, and hand off to
  stock init while preserving same-boot evidence
- `devtmpfs` is not available in this early environment (`errno=19`), so the
  next own-OS step should not assume canonical `/dev` can be populated by simply
  mounting `devtmpfs`
- the 20-second variant likely crossed a boot timing/watchdog boundary; future
  handoff-mode probes should default to the short `3` second dwell unless they
  intentionally test timing limits
- this gives a practical bound for moving toward our own OS: stage0 can run
  native code and inspect early kernel state, but the first no-stock-init control
  plane must come up quickly and should use explicit device-node creation or
  another known-good `/dev` strategy

Native explicit `/dev` substrate probe plan, 2026-04-28:

- code change: `src/phase0/nothing-builtin-init/expose-init.c` now has an
  `EXPOSE_ENABLE_STAGE0_EXPLICIT_DEV` compile-time path for stage0 runs
- builder input: `NATIVE_INIT_STAGE0_DWELL_HANDOFF=1`,
  `NATIVE_INIT_STAGE0_EXPLICIT_DEV=1`
- planned label: `bootimg-builtin-native-stage0-explicit-dev-001-silver`
- planned probe tag: `builtin-native-stage0-explicit-dev-001`
- expected behavior: native PID 1 mounts canonical `/proc`, `/sys`, tmpfs-backed
  `/dev`, and `/tmp`; creates core character devices explicitly; attempts a
  `devpts` mount; synthesizes `/dev/block/*` nodes and `/dev/block/by-name/*`
  symlinks from `/sys/class/block`; runs the existing stage0 inventory; cleans
  up; then hands off to stock `/init`
- acceptance: silver returns to installed stock Android under the source kernel,
  logcat retains the explicit `/dev` node and block-device synthesis markers,
  and cleanup unmounts `/dev` before stock handoff
- reason: `devtmpfs` is unavailable in the proven early stage0 window, so own-OS
  work needs an explicit `/dev` path before trying a no-stock-init control plane

Native explicit `/dev` substrate result, 2026-04-28:

- label: `bootimg-builtin-native-stage0-explicit-dev-001-silver`
- probe tag: `builtin-native-stage0-explicit-dev-001`
- builder input: `NATIVE_INIT_STAGE0_DWELL_HANDOFF=1`,
  `NATIVE_INIT_STAGE0_EXPLICIT_DEV=1`, `STAGE0_DWELL_SECONDS=3`
- boot artifact: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-explicit-dev-001-silver/boot.img`
- boot artifact SHA-256: `5969da4a81a1970fe7ee8f1a3dda49f9335ec5b2b2d1ebf3023cae32fe715af3`
- native `/expose-init` SHA-256: `2227fa74f177bfe3d58450104d1fea9f8202d55962d49b9334870c83071ce87a`
- replacement kernel SHA-256: `8857e0467ae8945ac81c7a643e6d1aa7aadf2a4e76d0cc0d5ed47f5be4ca51a8`
- runner evidence bundle: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T184353Z-bootimg-builtin-native-stage0-explicit-dev-001-silver/`
- Android evidence bundle: `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T184432Z/`
- post-return bootloader capture: `/home/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T184439Z-post-bootimg-builtin-native-stage0-explicit-dev-001-silver-fastboot/`

Explicit `/dev` result:

- `fastboot boot` sent `98304 KB`, booted `OKAY`, and Android returned under the
  source kernel
- post-probe Android summary reported `sys_boot_completed=1`, slot `_a`,
  verified boot state `orange`, and the stock system fingerprint
  `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
- `/proc/version` reported `kleaf@expose-stage0-explicit-dev`
- logcat retained `85` `EXPOSE-BUILTIN-NATIVE-INIT` lines from native PID 1
- canonical `/dev` mounted as tmpfs with `event=stage0_mount target=/dev
  type=tmpfs mode=explicit result=ok`
- native PID 1 created `/dev/null`, `/dev/zero`, `/dev/full`, `/dev/random`,
  `/dev/urandom`, `/dev/tty`, `/dev/console`, `/dev/ptmx`, and observed
  `/dev/kmsg` already present after the kmsg logger reopened on tmpfs `/dev`
- `/dev/pts` mounted successfully as `devpts`
- `/sys/class/block` synthesis created `32` block device nodes with `0`
  failures, all for early `loop*` and `ram*` devices; no partition by-name
  symlinks were created
- stage0 inventory saw `/dev/block` and `/dev/block/by-name` exist, but
  `/dev/block/by-name` was empty
- cleanup unmounted `/tmp`, `/dev`, `/sys`, and `/proc` before handoff; stock
  handoff then logged `event=handoff target=/init argv_count=1`
- after the post-probe bootloader-state capture rebooted the phone, silver was
  back on installed stock Android with `sys.boot_completed=1`, slot `_a`, and
  stock `/proc/version` `kleaf@build-host`

Explicit `/dev` interpretation:

- a tmpfs-backed explicit `/dev` substrate is viable inside the short stage0
  window and survives cleanup plus stock handoff
- this gives future no-stock-init probes the basic character-device surface they
  need without `devtmpfs`
- real UFS/block partitions were not visible in this early window; own-OS work
  must either wait for storage enumeration, load/trigger the missing device
  path, or initially avoid depending on `/dev/block/by-name`
- `/sys/class/udc` still exists but has no entries at this point, so a USB
  gadget control plane also needs a later/probed bring-up step rather than an
  immediate configfs assumption

Native own-userspace poll handoff probe result, 2026-04-28:

- code change: `src/phase0/nothing-builtin-init/expose-init.c` now has an
  `EXPOSE_ENABLE_STAGE0_POLL_HANDOFF` compile-time path
- builder input: `NATIVE_INIT_STAGE0_POLL_HANDOFF=1`,
  `NATIVE_INIT_STAGE0_EXPLICIT_DEV=1`, `STAGE0_DWELL_SECONDS=10`
- label: `bootimg-builtin-native-stage0-poll-010-001-silver`
- probe tag: `builtin-native-stage0-poll-010-001`
- boot image:
  `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-poll-010-001-silver/boot.img`
- boot image SHA-256:
  `ffe5c735b569bfa8c46339442dbe3974b4c698093d430211daec69d433f346fe`
- native init SHA-256:
  `32e2b80941e45756e2bd3cda57af6b3c5322a8422f7aacdfe869a338015fec83`
- replacement kernel SHA-256:
  `758386bb4df2bb0d7be28c227430670be81a24cd570763b145135d5b6a69a9f7`
- runner evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T190444Z-bootimg-builtin-native-stage0-poll-010-001-silver`
- Android-side evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T190531Z`
- post-probe bootloader-state evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T190536Z-post-bootimg-builtin-native-stage0-poll-010-001-silver-fastboot`
- result: `fastboot boot` succeeded; Android returned with
  `sys.boot_completed=1` and `/proc/version` showing
  `kleaf@expose-stage0-poll-010` in the Android-side evidence bundle
- retained evidence: logcat preserved `124` native-init lines including
  `event=stage0_enter mode=poll_handoff poll_seconds=10`, ticks `0` through
  `10`, clean unmount of `/tmp`, `/dev`, `/sys`, and `/proc`, and
  `event=handoff target=/init argv_count=1`
- stage0 poll result: every tick reported
  `sys_block=32 dev_block=33 by_name=0 udc=0 power=0`, and repeated explicit
  block synthesis reported `nodes=32 by_name=0 failures=0`
- after the runner's post-probe bootloader-state capture rebooted the phone,
  silver was back on installed stock Android with `sys.boot_completed=1`, slot
  `_a`, and installed stock `/proc/version` `kleaf@build-host`

Poll interpretation:

- a 10-second own-PID-1 observation window is viable and evidence-preserving
  when it cleans up and hands off to stock init
- waiting from 3 seconds to 10 seconds does not make UFS partitions,
  `/dev/block/by-name`, UDC entries, or power-supply entries appear before
  stock first-stage init runs
- the fastest path toward our own OS is therefore not another passive dwell; it
  is to identify and trigger the missing storage/USB initialization path from
  our initramfs, or to carry enough stock first-stage behavior forward into a
  controlled custom init handoff

Native stage0 stock-module loading probe result, 2026-04-28:

- code change: `scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh`
  can now copy the stock vendor-ramdisk `modules.load` set into the built-in
  initramfs when `NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES=1`; the native init can
  `finit_module` that list before polling
- copied module source:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/unpacked/_peek_vendor/lib/modules`
- load-list size: `121` stock vendor module entries, about `9.44 MiB` of `.ko`
  payload
- single-pass label: `bootimg-builtin-native-stage0-modload-poll-010-001-silver`
  with boot image SHA-256
  `7ece52b5294b0646c3e833bf5dd80fdc9196d957a3c0f67314fd0ed34d46f7d3`
- single-pass Android evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T191714Z`
- single-pass result: Android returned under `kleaf@expose-stage0-modload-010`;
  direct `finit_module` loaded `48` modules, saw `1` already loaded, failed
  `72` with `errno=2`/unknown-symbol evidence, and did not expose UFS
- four-pass label: `bootimg-builtin-native-stage0-modpass-poll-010-001-silver`
  with boot image SHA-256
  `d285d8db6d56a212c9e519faf5b19f2f979441ddb9d3b4b14c72ce2c988a1c75`
- four-pass Android evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T192302Z`
- four-pass result: Android returned under `kleaf@expose-stage0-modpass-010`;
  `ufshcd-crypto-qti.ko` loaded, but `ufs-qcom.ko` still failed and polling
  stayed at `by_name=0`
- eight-pass label: `bootimg-builtin-native-stage0-modpass8-poll-010-001-silver`
- eight-pass boot image:
  `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-modpass8-poll-010-001-silver/boot.img`
- eight-pass boot image SHA-256:
  `d97bc7cec5b3f62fb674deeb1cd5547cfdb55e83c99f477b0a42ef9b8729dd05`
- eight-pass native init SHA-256:
  `93ff7527b792d81dcea10e4d857c1f5d652dda8b58be24b8765ce4ea2258dc6c`
- eight-pass replacement kernel SHA-256:
  `c93f15f62f04cffa9151558acc1d1c4a79f835fdda3ae44001492cc3392b1fae`
- eight-pass runner evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T192720Z-bootimg-builtin-native-stage0-modpass8-poll-010-001-silver`
- eight-pass Android evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T192807Z`
- eight-pass post-probe bootloader-state evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T192812Z-post-bootimg-builtin-native-stage0-modpass8-poll-010-001-silver-fastboot`
- eight-pass result: Android returned under
  `kleaf@expose-stage0-modpass8-010`; pass `7` loaded `ufs-qcom.ko`, and the
  next poll tick jumped from `sys_block=33 dev_block=34 by_name=0` to
  `sys_block=154 dev_block=155 by_name=115`
- eight-pass retained evidence: logcat preserved `641` native-init lines,
  `event=stage0_module_load_pass_done pass=7 requested=121 loaded=22 existed=99
  failed=0`, `event=stage0_module_load_done requested_per_pass=121 loaded=120
  existed=419 failed=308 skipped=0`, poll ticks `0` through `10`, and clean
  `event=handoff target=/init argv_count=1`
- after the runner's post-probe bootloader-state capture rebooted the phone,
  silver was back on installed stock Android with `sys.boot_completed=1`, slot
  `_a`, and installed stock `/proc/version` `kleaf@build-host`

Module-loading interpretation:

- this is the first probe where our own PID 1 brought up real UFS/block
  partitions before stock init ran
- stock `modules.load` is not topologically sorted for raw `finit_module`; a
  single pass and even four passes leave critical dependencies unresolved
- eight retry passes are enough to reproduce the storage side of stock
  first-stage module loading: `ufs-qcom.ko` loads, `/sys/class/block` grows to
  real storage devices, and synthesized `/dev/block/by-name` reaches `115`
  entries
- USB gadget and power-supply surfaces still reported `udc=0 power=0`, so
  storage is now the nearer custom-OS path than USB gadget console
- the next fastest custom-OS step is to make the module load phase cleaner
  (dependency-expanded or recursive rather than retry-pass), then mount a
  read-only known partition such as `/dev/block/by-name/metadata` or inspect
  selected by-name targets from our init before stock handoff

Native stage0 dependency-expanded storage inspection result, 2026-04-28:

- code change: `scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh`
  can now turn `modules.load` plus `modules.dep` into a dependency-first
  effective load list when `VENDOR_MODULE_EXPAND_DEPS=1`; the native init can
  read-only inspect selected `/dev/block/by-name` targets when
  `NATIVE_INIT_STAGE0_INSPECT_BY_NAME=1`
- builder input: `NATIVE_INIT_STAGE0_POLL_HANDOFF=1`,
  `NATIVE_INIT_STAGE0_EXPLICIT_DEV=1`,
  `NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES=1`,
  `NATIVE_INIT_STAGE0_INSPECT_BY_NAME=1`, `VENDOR_MODULE_EXPAND_DEPS=1`,
  `STAGE0_MODULE_LOAD_PASSES=1`, and `STAGE0_DWELL_SECONDS=10`
- label: `bootimg-builtin-native-stage0-depexp-inspect-010-001-silver`
- probe tag: `builtin-native-stage0-depexp-inspect-010-001`
- boot image:
  `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-depexp-inspect-010-001-silver/boot.img`
- boot image SHA-256:
  `75c7b7e2e502bf4e36586f5697d6f74769360be13beef15dd75a23fcf250382d`
- native init SHA-256:
  `2e31e818625177e0f42d399f5cfdc1f98a6aa8d30c4b539e037f4c78933ce560`
- replacement kernel SHA-256:
  `45d42e21de0a8d25a5863bdab60968d1178baef04917b2fa7d6bf0a9fa99e5b5`
- dependency-expanded module list:
  `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-depexp-inspect-010-001-silver/vendor-module-load-expanded.txt`,
  `120` entries from the `121` entry stock request list
- runner evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T200416Z-bootimg-builtin-native-stage0-depexp-inspect-010-001-silver`
- Android-side evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T200503Z`
- post-probe bootloader-state evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T200508Z-post-bootimg-builtin-native-stage0-depexp-inspect-010-001-silver-fastboot`

Dependency-expanded result:

- `fastboot boot` succeeded and Android returned with `sys_boot_completed=1`,
  slot `_a`, verified boot state `orange`, and the stock system fingerprint
  `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
- `/proc/version` in the same-boot evidence showed
  `kleaf@expose-stage0-depexp-010`
- logcat retained `259` `EXPOSE-BUILTIN-NATIVE-INIT` lines
- dependency-expanded loading succeeded in one pass:
  `event=stage0_module_load_pass_done pass=1 requested=120 loaded=120 existed=0
  failed=0 skipped=0` and
  `event=stage0_module_load_done requested_per_pass=120 loaded=120 existed=0
  failed=0 skipped=0`
- `qcom_ice.ko`, `ufshcd-crypto-qti.ko`, and `ufs-qcom.ko` loaded at indices
  `63`, `98`, and `100`, respectively, rather than requiring seven retry
  passes
- poll tick `0` matched the earlier pre-storage shape:
  `sys_block=33 dev_block=34 by_name=0`
- poll tick `1` and all later ticks reported real storage:
  `sys_block=154 dev_block=155 by_name=115`, with `synth_failures=0`
- native PID 1 performed successful read-only block inspections before stock
  handoff:
  `/dev/block/by-name/misc -> ../sda3` read `32` bytes beginning with hex
  `626f6f746f6e63652d626f6f746c6f61646572`,
  `/dev/block/by-name/metadata -> ../sda11` read `32` zero bytes, and
  `/dev/block/by-name/super -> ../sda6` read `32` zero bytes
- unsuffixed `boot`, `init_boot`, and `vendor_boot` inspection paths returned
  `errno=2`; later Android listing confirmed this device exposes those as
  `boot_a`/`boot_b`, `init_boot_a`/`init_boot_b`, and
  `vendor_boot_a`/`vendor_boot_b`
- cleanup unmounted `/tmp`, `/dev`, `/sys`, and `/proc`, then stock handoff
  logged `event=handoff target=/init argv_count=1`
- after the runner's post-probe bootloader-state capture rebooted the phone,
  silver was back on installed stock Android with `sys.boot_completed=1`, slot
  `_a`, stock fingerprint, and installed stock `/proc/version`
  `kleaf@build-host`

Dependency-expanded interpretation:

- the retry-pass module loader was a diagnostic bridge, not a necessary
  mechanism: dependency-first ordering from stock `modules.dep` brings up UFS
  cleanly in one pass with no failed module loads
- this is meaningful custom-OS progress because our own PID 1 now creates its
  own `/dev`, loads the storage driver stack, observes real UFS partitions, and
  reads raw block-device prefixes before stock init runs
- the read-only block target code should switch boot-chain probes to suffixed
  names (`boot_a`, `init_boot_a`, `vendor_boot_a` on the current slot) before
  using it to inspect exact boot-chain images
- the next fastest step toward running our own OS is to stop handing off after
  storage appears and instead mount a known read-only filesystem or launch a
  minimal no-stock-init control plane with bounded timeout/reboot recovery

Native stage0 read-only storage parse/mount result, 2026-04-28:

- code change: `src/phase0/nothing-builtin-init/expose-init.c` now has an
  `EXPOSE_ENABLE_STAGE0_STORAGE_PROBE` path; the builder exposes it as
  `NATIVE_INIT_STAGE0_STORAGE_PROBE=1`
- storage probe behavior: derive current slot from `/proc/bootconfig`, parse
  suffixed `boot`, `init_boot`, and `vendor_boot` headers, read the `super`
  dynamic-partition metadata geometry at offset `4096`, then mount `/metadata`
  read-only and unmount it before stock handoff
- final label: `bootimg-builtin-native-stage0-storage-probe-010-002-silver`
- probe tag: `builtin-native-stage0-storage-probe-010-002`
- builder input: `NATIVE_INIT_STAGE0_POLL_HANDOFF=1`,
  `NATIVE_INIT_STAGE0_EXPLICIT_DEV=1`,
  `NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES=1`,
  `NATIVE_INIT_STAGE0_STORAGE_PROBE=1`, `VENDOR_MODULE_EXPAND_DEPS=1`,
  `STAGE0_MODULE_LOAD_PASSES=1`, and `STAGE0_DWELL_SECONDS=10`
- boot image:
  `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-storage-probe-010-002-silver/boot.img`
- boot image SHA-256:
  `b972e1c0d88b26987e20cc12307228117e79a9bedd56e215f566c14ff4b4e60b`
- native init SHA-256:
  `c9bd6b1f7291ef80e5df706fc3ac9985a27309ce1d5628f5394a173f1a1920ef`
- replacement kernel SHA-256:
  `01fd4bc5c4bf4c9d275b13c8ecd8dbd506ad495ca10c81ef1b3fa6b1072c9084`
- dependency-expanded module list remained `120` entries; one-pass module load
  again reported `requested=120 loaded=120 existed=0 failed=0 skipped=0`
- runner evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T210307Z-bootimg-builtin-native-stage0-storage-probe-010-002-silver`
- Android-side evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T210354Z`
- post-probe bootloader-state evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T210359Z-post-bootimg-builtin-native-stage0-storage-probe-010-002-silver-fastboot`

Storage parse/mount result:

- `fastboot boot` succeeded and Android returned with `sys_boot_completed=1`,
  slot `_a`, verified boot state `orange`, and the stock system fingerprint
  `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
- `/proc/version` in same-boot evidence showed
  `kleaf@expose-stage0-storage-010`
- logcat retained `276` `EXPOSE-BUILTIN-NATIVE-INIT` lines
- poll tick `1` exposed real storage:
  `sys_block=154 dev_block=155 by_name=115`
- slot detection worked from `/proc/bootconfig`: `suffix=_a`
- native PID 1 parsed the current-slot boot-chain headers:
  `boot_a` had `magic=ANDROID`, `kernel_size=36596224`,
  `ramdisk_size=0`, `header_version=4`;
  `init_boot_a` had `magic=ANDROID`, `kernel_size=0`,
  `ramdisk_size=2492962`, `header_version=4`; and `vendor_boot_a` had
  `magic=VNDRBOOT`, `header_version=4`, `page_size=4096`, and
  `vendor_ramdisk_size=9048305`
- native PID 1 parsed `super` at offset `4096`; the little-endian magic was
  `0x616c4467`, matching Android logical-partition metadata geometry
- native PID 1 mounted `/dev/block/by-name/metadata` read-only as f2fs at
  `/expose-metadata`, listed root entries `vold`, `password_slots`,
  `bootstat`, `ota`, `watchdog`, `tradeinmode`, `prefetch`, `apex`,
  `staged-install`, `aconfig`, and `gsi`, then unmounted successfully
- the fallback `dsp` mount did not run because `/dev/block/by-name/dsp` was not
  synthesized in this stage0 by-name view; the successful metadata mount is the
  relevant acceptance point
- cleanup unmounted `/tmp`, `/dev`, `/sys`, and `/proc`, then stock handoff
  logged `event=handoff target=/init argv_count=1`
- after the runner's post-probe bootloader-state capture rebooted the phone,
  silver returned to installed stock Android with `sys.boot_completed=1`, slot
  `_a`, stock fingerprint, and installed stock `/proc/version`
  `kleaf@build-host`

Storage parse/mount interpretation:

- our own PID 1 can now bring up storage, parse boot-chain and dynamic-partition
  metadata, mount a real f2fs filesystem read-only, enumerate files from it, and
  cleanly unmount before stock init starts
- this crosses the practical "storage-backed own OS substrate" boundary without
  persistent writes
- this made a bounded no-stock-init control plane the next fastest step; that
  follow-up probe is recorded below

Native stage0 bounded control-plane result, 2026-04-28:

- code change: `src/phase0/nothing-builtin-init/expose-init.c` now has an
  `EXPOSE_ENABLE_STAGE0_CONTROL_PLANE` path that runs after stage0 storage
  appears; the builder exposes it as `NATIVE_INIT_STAGE0_CONTROL_PLANE=1` and
  records `STAGE0_CONTROL_SECONDS`
- guardrail: the builder and native source now require
  `NATIVE_INIT_STAGE0_STORAGE_PROBE=1` / `EXPOSE_ENABLE_STAGE0_STORAGE_PROBE`
  whenever the control plane is enabled, because the control-plane path reuses
  the read-only metadata mount helper
- control-plane behavior: mount `/dev/block/by-name/metadata` read-only at
  `/expose-control-metadata`, create a private tmpfs-backed
  `/tmp/expose-control`, count key directories once per second for a fixed
  duration, unmount metadata, remove temporary directories, then hand off to
  stock `/init`
- label: `bootimg-builtin-native-stage0-control-008-001-silver`
- probe tag: `builtin-native-stage0-control-008-001`
- builder input: `NATIVE_INIT_STAGE0_POLL_HANDOFF=1`,
  `NATIVE_INIT_STAGE0_EXPLICIT_DEV=1`,
  `NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES=1`,
  `NATIVE_INIT_STAGE0_STORAGE_PROBE=1`,
  `NATIVE_INIT_STAGE0_CONTROL_PLANE=1`, `VENDOR_MODULE_EXPAND_DEPS=1`,
  `STAGE0_MODULE_LOAD_PASSES=1`, `STAGE0_DWELL_SECONDS=3`, and
  `STAGE0_CONTROL_SECONDS=8`
- boot image:
  `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-control-008-001-silver/boot.img`
- boot image SHA-256:
  `b2fe92a7ea7d11b1f19d0171b475a68cb60e61c0721428fe727d9e24ca9bbcef`
- native init SHA-256:
  `b3f0ddb2d05e1b79118d47013aec3c3f573bd001c4999281ed269c44572c8e97`
- replacement kernel SHA-256:
  `bccf60784cab03e2238079bdb27fd163225b53a548b573236bc3576d4d0633e8`
- runner evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T213905Z-bootimg-builtin-native-stage0-control-008-001-silver`
- Android-side evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T213952Z`
- post-probe bootloader-state evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T213957Z-post-bootimg-builtin-native-stage0-control-008-001-silver-fastboot`

Bounded control-plane result:

- `fastboot boot` succeeded, the runner observed the expected fastboot handoff,
  and Android returned with `sys_boot_completed=1`, slot `_a`, verified boot
  state `orange`, and the stock system fingerprint
  `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
- `/proc/version` in same-boot evidence showed
  `kleaf@expose-stage0-control-008`
- logcat retained `303` `EXPOSE-BUILTIN-NATIVE-INIT` lines
- dependency-expanded loading again succeeded in one pass:
  `event=stage0_module_load_pass_done pass=1 requested=120 loaded=120 existed=0
  failed=0 skipped=0`
- storage appeared at poll tick `1` with
  `sys_block=154 dev_block=155 by_name=115` and `synth_failures=0`
- the storage-probe phase again parsed `boot_a`, `init_boot_a`,
  `vendor_boot_a`, and `super`, and mounted `/metadata` read-only as f2fs
- the control plane mounted the same metadata partition read-only at
  `/expose-control-metadata` and began with
  `event=stage0_control_begin seconds=8 metadata_mounted=1`
- control ticks `0` through `8` held a stable no-stock-init window with
  `by_name=115`, `metadata_entries=11`, and `tmp_entries=0`; uptime moved from
  about `1.59` seconds to `9.59` seconds while stock init was still paused
- metadata unmount succeeded with
  `event=umount target=/expose-control-metadata result=ok`, then native PID 1
  logged `event=stage0_control_done seconds=8 metadata_mounted=1`
- cleanup unmounted the stage0 private filesystems and stock handoff logged
  `event=handoff target=/init argv_count=1`
- after the runner's post-probe bootloader-state capture rebooted the phone,
  silver returned to installed stock Android with `adb` state `device`,
  `sys.boot_completed=1`, slot `_a`, and installed stock `/proc/version`
  `kleaf@build-host`

Native stage0 30-second control-plane extension, 2026-04-28:

- label: `bootimg-builtin-native-stage0-control-plane-001-silver`
- probe tag: `builtin-native-stage0-control-plane-001`
- builder input: `NATIVE_INIT_STAGE0_POLL_HANDOFF=1`,
  `NATIVE_INIT_STAGE0_EXPLICIT_DEV=1`,
  `NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES=1`,
  `NATIVE_INIT_STAGE0_INSPECT_BY_NAME=1`,
  `NATIVE_INIT_STAGE0_STORAGE_PROBE=1`,
  `NATIVE_INIT_STAGE0_CONTROL_PLANE=1`, `VENDOR_MODULE_EXPAND_DEPS=1`,
  `STAGE0_MODULE_LOAD_PASSES=1`, `STAGE0_DWELL_SECONDS=10`, and
  `STAGE0_CONTROL_SECONDS=30`
- boot image:
  `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-control-plane-001-silver/boot.img`
- boot image SHA-256:
  `5c5e98ce9d1edd97ee4a27b23c47110a44cad9f5a4b56c8252d68635c42cd765`
- native init SHA-256:
  `ff88698dfa1f3ee783badef89fa22249e06e71d825f4c1db4839e2513fb07e4e`
- replacement kernel SHA-256:
  `c428541175b85a3b58d537239f7af7fb8a31a33ac04aef043912eee712751aee`
- runner evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T214056Z-bootimg-builtin-native-stage0-control-plane-001-silver`
- Android-side evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T214213Z`
- post-probe bootloader-state evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T214218Z-post-bootimg-builtin-native-stage0-control-plane-001-silver-fastboot`
- Mac copies:
  `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-control-plane-001-silver/`,
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T214056Z-bootimg-builtin-native-stage0-control-plane-001-silver/`,
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T214213Z/`, and
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T214218Z-post-bootimg-builtin-native-stage0-control-plane-001-silver-fastboot/`

30-second result:

- `fastboot boot` sent `98304 KB`, booted `OKAY`, and the runner observed the
  expected fastboot handoff
- Android returned with `sys_boot_completed=1`, slot `_a`, verified boot state
  `orange`, and the stock system fingerprint
  `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
- same-boot evidence showed the source kernel marker
  `kleaf@expose-stage0-control-030`
- logcat retained `350` `EXPOSE-BUILTIN-NATIVE-INIT` lines
- dependency-expanded loading again succeeded in one pass:
  `event=stage0_module_load_done requested_per_pass=120 loaded=120 existed=0
  failed=0 skipped=0`
- storage and metadata setup succeeded again: `/dev/block/by-name/metadata`
  mounted read-only as f2fs at `/expose-metadata`, and the control-plane mount
  of the same partition at `/expose-control-metadata` also succeeded
- control ticks `0` through `30` held a stable no-stock-init window with
  `by_name=115`, `metadata_entries=11`, and `tmp_entries=0`
- stage0 uptime moved from about `1.64` seconds at control tick `0` to about
  `31.66` seconds at control tick `30`; stock init did not run until after the
  control loop and subsequent stage0 cleanup
- cleanup unmounted `/tmp`, `/dev`, `/sys`, and `/proc`, then stock handoff
  logged `event=handoff target=/init argv_count=1`
- after the runner's post-probe bootloader-state capture rebooted the phone,
  silver returned to installed stock Android with `sys.boot_completed=1`, slot
  `_a`, stock fingerprint, and installed stock `/proc/version`
  `kleaf@build-host`

Bounded control-plane interpretation:

- this is meaningful progress toward running our own OS: native PID 1 now
  controls the machine for a measured post-storage window of at least `30`
  seconds, with stock init not running, while using a private `/dev`, loading
  the vendor storage stack, mounting real persistent storage read-only, running
  an initramfs-resident loop, cleaning up, and handing off
- the next fastest step was to replace the observation loop with a deterministic
  initramfs-resident userspace payload; that follow-up probe is recorded in M8
  below
- after that payload is reproducible, the aggressive branch is a no-handoff
  stage0 that reboots after its own timeout, giving us a self-contained
  temporary OS boot rather than a stock-Android-assisted evidence path

Clear 30-second control-plane confirmation, 2026-04-28:

- device serial: `00339362A001843`
- label: `clear-unit3-stage0-control-plane-030-001`
- boot image:
  `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-control-plane-001-silver/boot.img`
- boot image SHA-256:
  `5c5e98ce9d1edd97ee4a27b23c47110a44cad9f5a4b56c8252d68635c42cd765`
- runner evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T215233Z-clear-unit3-stage0-control-plane-030-001/`
- Android-side evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T215347Z/`
- pre-probe bootloader-state evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T215233Z-pre-clear-unit3-stage0-control-plane-030-001-fastboot/`
- post-probe bootloader-state evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T215352Z-post-clear-unit3-stage0-control-plane-030-001-fastboot/`

Clear result:

- `fastboot boot` handed off and Android returned with `sys_boot_completed=1`,
  slot `_a`, verified boot state `orange`, and the stock system fingerprint
  `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
- same-boot evidence showed the source kernel marker
  `kleaf@expose-stage0-control-030`
- logcat retained `350` `EXPOSE-BUILTIN-NATIVE-INIT` lines
- dependency-expanded module loading succeeded in one pass:
  `event=stage0_module_load_done requested_per_pass=120 loaded=120 existed=0
  failed=0 skipped=0`
- storage reached `by_name=115` at poll tick `1`, current-slot boot-chain
  headers were parsed for `boot_a`, `init_boot_a`, and `vendor_boot_a`, and
  `super` metadata geometry read `magic_le=0x616c4467`
- `/dev/block/by-name/metadata` mounted read-only as f2fs at both
  `/expose-metadata` and `/expose-control-metadata`
- control ticks `0` through `30` held a stable no-stock-init window with
  `by_name=115`, `metadata_entries=11`, and `tmp_entries=0`
- cleanup and stock handoff completed with
  `event=handoff target=/init argv_count=1`
- post-probe bootloader-state capture still reported `unlocked=yes`, current
  slot `a`, slot count `2`, and `is-userspace=no`

Clear interpretation:

- the meaningful M7 control-plane frontier is now reproduced on the new Clear
  unit, not only on silver
- this gives the project a second unlocked handset that can run the
  non-persistent native PID 1 storage/control-plane lane before stock Android
  starts
- M8 can now move from plan to implementation without depending on a single
  device's behavior

### M8: Deterministic Initramfs Userspace Payload

Status: Hardware path complete on silver and Clear; hardened repeatability
pending rerun.

Goal:

> Replace the M7 bounded observation loop with a deterministic, repo-defined
> userspace payload that performs reproducible work from the silver stage0
> window and still hands off cleanly to stock init.

The M7 control-plane probes proved that native PID 1 can hold the machine for
30 seconds with private `/dev`, the stock vendor storage stack loaded, and a
read-only `metadata` mount. What they did not prove is that we can run
**reproducible userspace work** from initramfs — every probe so far has
embedded its work directly in `expose-init.c` behind compile-time flags, which
is fine for boundary-finding but bad as a basis for an actual OS payload.

M8 lifts the work out of `expose-init.c` and into a payload defined by repo
files: one or more static native helper binaries, an `expose-rc` driver
(native-interpreted for the first implementation) that runs them in a fixed
sequence, and explicit input/output contracts on tmpfs. `expose-init.c` becomes
a thin supervisor that mounts the substrate, executes the payload, captures its
evidence, then hands off.

Linux tasks:

1. Define the payload contents in repo source under
   `src/phase0/nothing-builtin-init/payload/` rather than as builder flags.
2. Provide static AArch64 binaries for whatever the payload needs (initial set
   suggested: a tiny boot-chain header parser, a metadata directory walker, and
   a kmsg logger). Do not depend on BusyBox alone — at least one helper must
   be Expose-compiled.
3. Add an `expose-rc` driver that runs the helpers in a fixed order, writes
   structured progress markers to `/dev/kmsg`, and exits with a deterministic
   status.
4. Update `scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh` to
   embed the fixed repo payload tree in the built-in initramfs; per-build flags
   may enable the stage0 lane, but the payload contents must come from repo
   files and must not be overridden by environment-specific source paths.
   `stage0-payload.manifest` records payload identity using repo-relative paths
   and label-independent hashes; the broader boot artifact may still vary by
   evidence label, runtime marker, or dwell.
5. Keep compile-time flags inside `expose-init.c` limited to selecting the
   stage0 lane; the payload rc, not PID 1, should drive the concrete work.

Silver tasks (Linux bench):

1. Run the probe with the existing `fastboot boot` flow.
2. Capture the standard runner + Android evidence bundles.
3. Confirm the `expose-rc` markers appear in same-boot logcat in the order the
   driver ran them.
4. Confirm stock Android returns with `sys.boot_completed=1`, slot `_a`, and
   the stock fingerprint.

Acceptance:

- the payload tree is defined in repo source, not generated from a builder flag
  matrix
- temporary boot succeeds and Android returns to authorized ADB
- `expose-rc` markers are present in same-boot logcat in the expected order
- stage0 cleanup and stock handoff still log successfully
- a second probe built from the same repo state produces a byte-identical
  `stage0-payload.manifest`

Stop condition:

- if the payload destabilizes stock init handoff, reduce scope (fewer helpers,
  shorter sequence) before retrying
- do not advance to M9 (no-handoff) until M8 is repeatable on silver

M8 implementation:

- payload source tree:
  `src/phase0/nothing-builtin-init/payload/`
- static payload tool source:
  `src/phase0/nothing-builtin-init/payload/expose-tool.c`
- payload rc source:
  `src/phase0/nothing-builtin-init/payload/expose-rc`
- builder switch:
  `NATIVE_INIT_STAGE0_PAYLOAD=1`, requiring `NATIVE_INIT_STAGE0_CONTROL_PLANE=1`
  and `NATIVE_INIT_STAGE0_STORAGE_PROBE=1`
- PID 1 behavior: after storage appears and read-only metadata is mounted at
  `/expose-control-metadata`, fork/exec `/expose-tool /expose-rc`, wait up to
  `STAGE0_CONTROL_SECONDS`, kill on timeout, snapshot `/tmp/expose-control`,
  unmount, clean up, and hand off to stock `/init`

M8 source-backed payload result, 2026-04-28:

- label: `bootimg-builtin-native-stage0-payload-030-002-silver`
- probe tag: `builtin-native-stage0-payload-030-002`
- builder input: `NATIVE_INIT_STAGE0_POLL_HANDOFF=1`,
  `NATIVE_INIT_STAGE0_EXPLICIT_DEV=1`,
  `NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES=1`,
  `NATIVE_INIT_STAGE0_INSPECT_BY_NAME=1`,
  `NATIVE_INIT_STAGE0_STORAGE_PROBE=1`,
  `NATIVE_INIT_STAGE0_CONTROL_PLANE=1`,
  `NATIVE_INIT_STAGE0_PAYLOAD=1`, `VENDOR_MODULE_EXPAND_DEPS=1`,
  `STAGE0_MODULE_LOAD_PASSES=1`, `STAGE0_DWELL_SECONDS=3`, and
  `STAGE0_CONTROL_SECONDS=30`
- boot image:
  `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-payload-030-002-silver/boot.img`
- boot image SHA-256:
  `d722a06ef81e3f975a4adbbaa78cd8ad0ca624082eaad76486eaa4f67a9793a4`
- native init SHA-256:
  `c93f5f1522949e14574bd3c9fa78e34db9f3c41b96453c711d97587750435960`
- payload tool SHA-256:
  `c100f9354328e4089a569c84939ab3c7b6a408ef7c33fb7fe8ef3e7fa4a096c7`
- embedded `expose-rc` SHA-256:
  `f5a801b70bf239d37d269d4e4a2863b411f99eb60985fe2e281ba60fc8efdfa2`
- replacement kernel SHA-256:
  `57e725e09bc9b9b46d6152c0d61d0ab4c411ac600711e885227b8e4cdf3b95a5`
- runner evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T220218Z-bootimg-builtin-native-stage0-payload-030-002-silver`
- Android-side evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T220257Z`
- post-probe bootloader-state evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T220304Z-post-bootimg-builtin-native-stage0-payload-030-002-silver-fastboot`

M8 result:

- `fastboot boot` succeeded, the runner observed the expected fastboot handoff,
  and Android returned with `sys_boot_completed=1`, slot `_a`, verified boot
  state `orange`, and the stock system fingerprint
  `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
- same-boot evidence showed the source kernel marker
  `kleaf@expose-stage0-payload-030`
- logcat retained `315` `EXPOSE-BUILTIN-NATIVE-INIT` lines and `36`
  `EXPOSE-STAGE0-PAYLOAD` lines
- dependency-expanded loading succeeded in one pass:
  `event=stage0_module_load_pass_done pass=1 requested=120 loaded=120 existed=0
  failed=0 skipped=0`
- storage appeared at poll tick `1` with
  `sys_block=154 dev_block=155 by_name=115`, and `/dev/block/by-name/metadata`
  mounted read-only as f2fs at both `/expose-metadata` and
  `/expose-control-metadata`
- `/expose-tool /expose-rc` ran under PID 1's `30` second timeout and completed
  with `event=payload_done script=/expose-rc lines=12 failures=0`; PID 1 then
  logged `event=stage0_payload_exit pid=184 timed_out=0 status=0
  elapsed_seconds=1`
- the payload wrote bounded tmpfs outputs under `/tmp/expose-control`; PID 1's
  post-payload snapshot saw `tmp_entries=8`
- payload storage reads included `super` at offset `4096` with first 16 bytes
  `67446c613400000012ff55f0aba7b506`, and `misc` at offset `0` with first 16
  bytes `626f6f746f6e63652d626f6f746c6f61`
- metadata root listing from the payload saw `11` entries, including `vold`,
  `password_slots`, `bootstat`, `ota`, `watchdog`, `tradeinmode`, `prefetch`,
  and `apex`
- cleanup unmounted the stage0 private filesystems and stock handoff logged
  `event=handoff target=/init argv_count=1`
- after the runner's post-probe bootloader-state capture rebooted the phone,
  silver returned to installed stock Android with `adb` state `device`,
  `sys.boot_completed=1`, slot `_a`, stock fingerprint, and installed stock
  `/proc/version` `kleaf@build-host`

M8 interpretation:

- this proves that the temporary OS path can run a distinct repo-defined
  initramfs-resident userspace program, execute a deterministic rc file, create
  tmpfs state, read persistent storage read-only, and still return to stock
  Android without persistent writes
- this is stronger than the M7 observation loop because the control-plane work
  is now data-driven by an embedded rc file and a separate tool binary, not
  hard-coded entirely inside PID 1
- post-review hardening now makes the payload source paths fixed to the repo,
  removes evidence-label dependence from the payload tool, emits
  `stage0-payload.manifest`, and sorts payload directory listings before
  logging or writing them
- M9 design work can proceed, but the first no-handoff execution should wait for
  a repeat M8 build/run on silver that records the hardened
  `stage0-payload.manifest` and confirms it is byte-identical across a second
  same-repo build

Hardened silver M8 repeat, 2026-04-28:

- code commit: `b156e3f18253c1b7d4e341d4146797ed78cd81cd`
- build state: Linux builder clean worktree, `repo_dirty=no`
- device serial: `00339362A000940`
- label: `bootimg-builtin-native-stage0-payload-001-silver`
- probe tag: `builtin-native-stage0-payload-001`
- builder input: `NATIVE_INIT_STAGE0_POLL_HANDOFF=1`,
  `NATIVE_INIT_STAGE0_EXPLICIT_DEV=1`,
  `NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES=1`,
  `NATIVE_INIT_STAGE0_INSPECT_BY_NAME=1`,
  `NATIVE_INIT_STAGE0_STORAGE_PROBE=1`,
  `NATIVE_INIT_STAGE0_CONTROL_PLANE=1`,
  `NATIVE_INIT_STAGE0_PAYLOAD=1`, `VENDOR_MODULE_EXPAND_DEPS=1`,
  `STAGE0_MODULE_LOAD_PASSES=1`, `STAGE0_DWELL_SECONDS=10`, and
  `STAGE0_CONTROL_SECONDS=20`
- boot image:
  `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-payload-001-silver/boot.img`
- boot image SHA-256:
  `cd09d6e0fe1723fee760fe32a63eba3955ef93618105a70071f0dce0189983d4`
- native init SHA-256:
  `bed042d31a06dd79374734fea43ef6df903c6b640bbfc6ffc76ef30e53241c7a`
- payload tool SHA-256:
  `2257c89f40d9626e01056a55fc00b0261bc10db0da233edd613464757cab2a64`
- embedded `expose-rc` SHA-256:
  `f5a801b70bf239d37d269d4e4a2863b411f99eb60985fe2e281ba60fc8efdfa2`
- replacement kernel SHA-256:
  `de1eddec0c3de0b1594e595250dd6ac0589b7353908703d2f51d969f372d0238`
- built-in initramfs manifest SHA-256:
  `a04b2eb21a32b060c4d457b48e069a56d331497b81067b39da719a4aece3e0ff`
- stage0 payload manifest:
  `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-payload-001-silver/stage0-payload.manifest`
- payload manifest identity: source tree
  `src/phase0/nothing-builtin-init/payload/`, tool source SHA-256
  `a7c670637f3ff9c7d018e9de14be93e4e230709c22bb189d926f8c0a433ac833`,
  rc source SHA-256
  `f5a801b70bf239d37d269d4e4a2863b411f99eb60985fe2e281ba60fc8efdfa2`,
  initramfs `expose-tool` SHA-256
  `2257c89f40d9626e01056a55fc00b0261bc10db0da233edd613464757cab2a64`,
  and initramfs `expose-rc` SHA-256
  `f5a801b70bf239d37d269d4e4a2863b411f99eb60985fe2e281ba60fc8efdfa2`
- runner evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T221328Z-bootimg-builtin-native-stage0-payload-001-silver`
- Android-side evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T221415Z`
- post-probe bootloader-state evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T221421Z-post-bootimg-builtin-native-stage0-payload-001-silver-fastboot`
- Mac copies:
  `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-payload-001-silver/`,
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T221328Z-bootimg-builtin-native-stage0-payload-001-silver/`,
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T221415Z/`, and
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T221421Z-post-bootimg-builtin-native-stage0-payload-001-silver-fastboot/`

Hardened repeat result:

- `fastboot boot` succeeded, the runner observed the expected fastboot handoff,
  and Android returned with `sys_boot_completed=1`, slot `_a`, verified boot
  state `orange`, and the stock system fingerprint
  `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
- same-boot evidence showed the source kernel marker
  `kleaf@expose-stage0-payload-020`
- logcat retained `329` `EXPOSE-BUILTIN-NATIVE-INIT` lines and `36`
  `EXPOSE-STAGE0-PAYLOAD` lines
- dependency-expanded module loading succeeded in one pass:
  `event=stage0_module_load_done requested_per_pass=120 loaded=120 existed=0
  failed=0 skipped=0`
- `/expose-tool /expose-rc` ran under PID 1's `20` second timeout and completed
  with `event=payload_done script=/expose-rc lines=12 failures=0`; PID 1 then
  logged `event=stage0_payload_exit pid=185 timed_out=0 status=0
  elapsed_seconds=1`
- the payload read `/proc/version`, sampled uptime, statted
  `/dev/block/by-name/metadata`, listed `/dev/block/by-name`, listed
  `/expose-control-metadata`, read the `super` metadata geometry at offset
  `4096`, read the `misc` prefix, wrote seven tmpfs output files under
  `/tmp/expose-control`, and logged completion
- payload reads confirmed the expected source kernel marker, `metadata` block
  device major/minor `8:11`, `super` geometry first 16 bytes
  `67446c613400000012ff55f0aba7b506`, and `misc` first 16 bytes
  `626f6f746f6e63652d626f6f746c6f61`
- PID 1's post-payload snapshot saw `by_name=115`, `metadata_entries=11`, and
  `tmp_entries=8`; cleanup completed and stock handoff logged
  `event=handoff target=/init argv_count=1`
- after the runner's post-probe bootloader-state capture rebooted the phone,
  silver returned to installed stock Android with `sys.boot_completed=1`, slot
  `_a`, stock fingerprint, and installed stock `/proc/version`
  `kleaf@build-host`

Clear M8 confirmation, 2026-04-28:

- code commit: `fbbf967f8002c71af6da15be4806ec7e51ee9e4a`
- build state: Linux builder clean worktree, `repo_dirty=no`
- device serial: `00339362A001843`
- label: `clear-unit3-stage0-payload-010-001`
- probe tag: `builtin-native-stage0-payload-010-001`
- boot image:
  `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-payload-010-001-clear/boot.img`
- boot image SHA-256:
  `d03e88b65f50b4f03bcc0f7f34d7f9f39e7846bbef23662bb14aab162c0a89e6`
- replacement kernel SHA-256:
  `8bf4f3b3d46f7872283e4709848567ef78d4c378be1e0482ba51bf1e618bce17`
- built-in initramfs manifest SHA-256:
  `4b7a6840ebd8691cd769c1315b286733b70cfeccfa82643a68b2e50ac8c28d7c`
- runner evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T220320Z-clear-unit3-stage0-payload-010-001/`
- Android-side evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T220406Z/`
- pre-probe bootloader-state evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T220320Z-pre-clear-unit3-stage0-payload-010-001-fastboot/`
- post-probe bootloader-state evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T220414Z-post-clear-unit3-stage0-payload-010-001-fastboot/`

Clear result:

- `fastboot boot` succeeded, Android returned with `sys_boot_completed=1`,
  slot `_a`, verified boot state `orange`, and the stock system fingerprint
  `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
- same-boot evidence showed the source kernel marker
  `kleaf@expose-stage0-payload-010`
- logcat retained `318` `EXPOSE-BUILTIN-NATIVE-INIT` lines and `36`
  `EXPOSE-STAGE0-PAYLOAD` lines
- dependency-expanded module loading succeeded in one pass:
  `event=stage0_module_load_done requested_per_pass=120 loaded=120 existed=0
  failed=0 skipped=0`
- metadata mounted read-only at `/expose-metadata` and
  `/expose-control-metadata`
- `/expose-tool /expose-rc` ran under PID 1's `10` second timeout and completed
  with `event=payload_done script=/expose-rc lines=12 failures=0`; PID 1 then
  logged `event=stage0_payload_exit pid=195 timed_out=0 status=0
  elapsed_seconds=1`
- the payload read `/proc/version`, sampled uptime, statted
  `/dev/block/by-name/metadata`, listed `/dev/block/by-name`, listed
  `/expose-control-metadata`, read the `super` metadata geometry at offset
  `4096`, read the `misc` prefix, wrote seven tmpfs output files under
  `/tmp/expose-control`, and logged completion
- payload reads confirmed the expected source kernel marker, `metadata` block
  device major/minor `8:11`, `super` geometry first 16 bytes
  `67446c613400000012ff55f0aba7b506`, and `misc` first 16 bytes
  `626f6f746f6e63652d626f6f746c6f61`
- PID 1's post-payload snapshot saw `by_name=115`, `metadata_entries=11`, and
  `tmp_entries=8`, then stock handoff logged
  `event=handoff target=/init argv_count=1`
- post-probe bootloader-state capture still reported `unlocked=yes`, current
  slot `a`, slot count `2`, and `is-userspace=no`

Clear interpretation:

- M8 is no longer a single-unit success: the repo-defined deterministic
  initramfs payload ran cleanly on Clear after also running on silver
- this increases confidence that M9 design can focus on no-handoff exit behavior
  rather than re-proving the storage substrate or payload interpreter, but the
  hardened `stage0-payload.manifest` repeatability check still needs a fresh
  same-repo rebuild before the first no-handoff execution

### M9: Self-Contained Temporary OS Session

Status: Pink, Silver, and Clear no-handoff return succeeded; stock-layout pmsg
trace evidence is now proven on Clear and the primary pink unit.

Goal:

> Prove a Nothing Phone can run a bounded session under our PID 1 without
> handing off to stock `/init`, then end deterministically without manual
> recovery.

This is the first milestone where the project owns the machine without stock
Android running underneath. The session must end on its own — by clean
`reboot()`, by `sysrq` panic, or by a kernel-watchdog reset triggered before
any persistent state is touched — so the device returns to installed stock
Android afterward without a cable, button combo, or Windows-side recovery.

M6's persistent stage0 supervisor failure is the cautionary precedent: a
no-handoff path on persistent `init_boot_a` already produced one Windows-side
restore. M9 keeps the no-handoff property but stays on silver's
non-persistent `fastboot boot` lane, so a worst-case crash recovers by a
single power-cycle plus reboot to stock — not by reflashing.

Linux tasks:

1. Add a no-handoff exit path to `expose-init`: a configured-duration session
   that ends by syscalling `reboot(LINUX_REBOOT_CMD_RESTART)` after explicit
   unmount, with a `sysrq`-trigger fallback if the orderly reboot fails. The
   builder also exposes `NATIVE_INIT_STAGE0_NO_HANDOFF_PANIC_EXIT=1` for the
   evidence-focused variant that intentionally exits by `sysrq` panic before
   cleanup, so pstore/ramoops can be tested directly.
2. Pick a durable evidence channel that survives no-handoff exit. The first M9
   silver attempt uses the existing non-persistent post-return collector as the
   retrieval path:

   ```bash
   ANDROID_SERIAL=00339362A000940 \
     ./scripts/collect-nothing-phone-probe-evidence.sh --label <m9-label>
   ```

   That collector captures `/sys/fs/pstore`, `/proc/last_kmsg`, `dmesg`, and
   filtered logcat after stock Android returns. This is intentionally still
   read-only with respect to Android storage. A read-only `metadata` mount may
   be used to inspect state, but it cannot be counted as a durable evidence
   channel because it cannot commit data. Any write to `metadata`, `misc`, or
   another persistent partition is a separate write-scoped experiment, not M9.
   If pstore/last-kmsg/dmesg do not retain the stage0 sequence, the run may
   still prove operational no-handoff return but fails the M9 evidence
   acceptance and must stop before adding more OS behavior.
3. Build a probe that reuses M8's deterministic payload but exits via the
   no-handoff path instead of `execve`-ing stock `/init`. The native PID 1
   source must fail closed unless no-handoff mode is paired with an explicit
   durable-evidence compile-time assertion; the builder exposes this as
   `NATIVE_INIT_STAGE0_DURABLE_EVIDENCE=1`.

Silver tasks:

1. Run the probe.
2. Confirm the device returns to installed stock Android after the bounded
   session, without manual key intervention.
3. Pull the durable evidence channel after the next stock boot and confirm
   it captured what stage0 actually did.

Acceptance:

- silver does not require manual recovery to return to stock Android
- the bounded session held PID 1 for the configured duration
- stock Android returns under the next boot with `sys.boot_completed=1`,
  slot `_a`, stock fingerprint, and stock `/proc/version`
- post-reboot evidence shows the stage0 sequence that ran, despite same-boot
  Android logcat being unavailable

Stop condition:

- do not run M9 until a non-persistent durable evidence channel is selected and
  its next-boot retrieval command is written into the runbook
- if the device requires manual recovery (button combo, Windows tooling,
  or USB host change) to return to stock Android, treat this as a stop-loss
  event
- do not retry without an additional safety margin: shorter timeout, more
  conservative cleanup, or a pre-tested kernel panic path that the bootloader
  is known to recover from

Clear M9 panic-lane attempt, 2026-04-28:

- code commit: `4211198517e491d52ec18476bccd492554e54aeb`
- build state: Linux builder clean worktree, `repo_dirty=no`
- device serial: `00339362A001843`
- label: `bootimg-builtin-native-stage0-m9-panic-001-clear`
- probe tag: `builtin-native-stage0-m9-panic-001`
- builder input: `NATIVE_INIT_STAGE0_POLL_NO_HANDOFF=1`,
  `NATIVE_INIT_STAGE0_NO_HANDOFF_PANIC_EXIT=1`,
  `NATIVE_INIT_STAGE0_DURABLE_EVIDENCE=1`,
  `NATIVE_INIT_STAGE0_EXPLICIT_DEV=1`,
  `NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES=1`,
  `NATIVE_INIT_STAGE0_INSPECT_BY_NAME=1`,
  `NATIVE_INIT_STAGE0_STORAGE_PROBE=1`,
  `NATIVE_INIT_STAGE0_CONTROL_PLANE=1`,
  `NATIVE_INIT_STAGE0_PAYLOAD=1`, `VENDOR_MODULE_EXPAND_DEPS=1`,
  `STAGE0_MODULE_LOAD_PASSES=1`, `STAGE0_DWELL_SECONDS=5`,
  `STAGE0_CONTROL_SECONDS=5`, `MAKE_JOBS=24`, and
  `KBUILD_BUILD_HOST=expose-stage0-m9-panic-001`
- boot image:
  `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-m9-panic-001-clear/boot.img`
- boot image SHA-256:
  `7c483366136ad786f62744816d5242c3989eef2b69b02f2d91065bfd0ef2121f`
- native init SHA-256:
  `199e165e3736f8b0ac8755f09c7c7885c439a799891c2ea080613ce4d96a7856`
- payload tool SHA-256:
  `5ecb4360d958119576928d199fae23af6cd79f2867d1c10122e5a42d5b65ce17`
- embedded `expose-rc` SHA-256:
  `f5a801b70bf239d37d269d4e4a2863b411f99eb60985fe2e281ba60fc8efdfa2`
- replacement kernel SHA-256:
  `fb8986a58a444b0d03964650c56bc87140b3efd8feb900c8c9e56ddb91411669`
- built-in initramfs manifest SHA-256:
  `1e6b01f66bb9c0e41120ad667ba6f4beddccf006bb5c0c6fe04c60cbd7b38044`
- stage0 payload manifest SHA-256:
  `b5a7fac6bd0a3485f8ed466fa7aa966fbd26e1c0f06e149903ba07c713cdcc5f`
- M8 repeatability gate: a second clean current-commit build,
  `bootimg-builtin-native-stage0-payload-nohandoff-panic-010-001-silver`,
  produced the same `stage0-payload.manifest` SHA-256
  `b5a7fac6bd0a3485f8ed466fa7aa966fbd26e1c0f06e149903ba07c713cdcc5f`
- runner evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T223826Z-clear-unit3-stage0-m9-panic-001/`
- Android-side evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T224005Z/`
- pre-probe bootloader-state evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T223826Z-pre-clear-unit3-stage0-m9-panic-001-fastboot/`
- post-probe bootloader-state evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T224014Z-post-clear-unit3-stage0-m9-panic-001-fastboot/`

Clear M9 result:

- `fastboot boot` succeeded, the runner observed fastboot handoff, and Clear
  returned to installed stock Android without manual recovery
- post-return Android evidence showed `sys_boot_completed=1`, slot `_a`,
  verified boot state `orange`, flash locked `0`, bootloader
  `00324-PAKALA-1`, and stock system fingerprint
  `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
- post-probe bootloader-state capture still reported `unlocked=yes`, current
  slot `a`, slot count `2`, and `is-userspace=no`
- unrooted post-return collection could not read the intended low-level
  evidence channels: `/proc/cmdline`, `dmesg`, `/proc/last_kmsg`, and
  `/sys/fs/pstore` all failed or were permission-denied; `adb root` also failed
  because the installed build is production `ro.debuggable=0`
- same-boot `EXPOSE-BUILTIN-NATIVE-INIT` and `EXPOSE-STAGE0-PAYLOAD` lines were
  not retained in Android logcat after the panic/reboot, so this run proves
  operational no-handoff return but does not satisfy M9's post-reboot stage0
  trace evidence acceptance
- Nothing's stock minidump pipeline did record a new dump after the run:
  `vendor.nt_dump.last_dump=panic_log_2026-04-28-15-40-11`, logcat showed
  creation of `/data/vendor/minidump/panic_log_2026-04-28-15-40-11`, and the
  extractor created `/mnt/vendor/nt_log/panic_log/NTpanic_1_2026-04-28-15-40-11`;
  those paths were not readable from unrooted ADB

Silver M9 clean-reboot and panic-exit attempts, 2026-04-28:

- clean-reboot label:
  `bootimg-builtin-native-stage0-payload-nohandoff-010-001-silver`
- clean-reboot probe tag:
  `builtin-native-stage0-payload-nohandoff-010-001`
- clean-reboot boot image SHA-256:
  `0467ddd520de57b75c0e80fcd0e27c185554c1ffbe66bc325e2079c3edd60f00`
- clean-reboot native init SHA-256:
  `ad9299df257b8df934001f6289b529027a03ea1c1382ec0b21a6a5a07dcefbd1`
- clean-reboot replacement kernel SHA-256:
  `48e4fe87d95427d35f30fae3c5fe4ca97c758f8b20df4269cf5453fbc9926d77`
- clean-reboot runner evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T221848Z-bootimg-builtin-native-stage0-payload-nohandoff-010-001-silver/`
- clean-reboot Android-side evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T221943Z/`
- panic-exit label:
  `bootimg-builtin-native-stage0-payload-nohandoff-panic-010-001-silver`
- panic-exit probe tag:
  `builtin-native-stage0-payload-nohandoff-panic-010-001`
- panic-exit builder input added
  `NATIVE_INIT_STAGE0_NO_HANDOFF_PANIC_EXIT=1`
- panic-exit boot image SHA-256:
  `28d53f381ebbbc3a9bb2a2b0c0cd129b3a24f124d0ed6953fb049116d6cdc940`
- panic-exit native init SHA-256:
  `e28780d6c7c44adcb21af2a8e5280b97dd8bed917721288e93c2d424be5cd2d4`
- panic-exit replacement kernel SHA-256:
  `430211f13042b786082484d52a521c3d6fea5075966fd9363b4deb64f05e96a9`
- shared payload tool SHA-256:
  `5ecb4360d958119576928d199fae23af6cd79f2867d1c10122e5a42d5b65ce17`
- shared embedded `expose-rc` SHA-256:
  `f5a801b70bf239d37d269d4e4a2863b411f99eb60985fe2e281ba60fc8efdfa2`
- shared `stage0-payload.manifest` SHA-256:
  `b5a7fac6bd0a3485f8ed466fa7aa966fbd26e1c0f06e149903ba07c713cdcc5f`
- panic-exit runner evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T224054Z-bootimg-builtin-native-stage0-payload-nohandoff-panic-010-001-silver/`
- panic-exit Android-side evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T224235Z/`
- panic-exit post-probe bootloader-state evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T224243Z-post-bootimg-builtin-native-stage0-payload-nohandoff-panic-010-001-silver-fastboot/`

Silver M9 result:

- both silver M9 variants returned to installed stock Android without manual
  recovery; runner result was `android`
- post-return Android reported `sys_boot_completed=1`, slot `_a`, verified
  boot state `orange`, and stock `/proc/version` `kleaf@build-host`
- the panic-exit variant proved the intended panic path fired: post-return
  `getprop` recorded `vendor.restart_reason=sysrq triggered crash`
- post-probe bootloader-state capture still reported `unlocked=yes`, current
  slot `a`, slot count `2`, and `is-userspace=no`
- unrooted post-return collection still did not retain stage0 internals:
  `/proc/cmdline`, `dmesg`, `/proc/last_kmsg`, and `/sys/fs/pstore` failed or
  were permission-denied, `adb pull /sys/fs/pstore` pulled `0` files, and no
  `EXPOSE-BUILTIN-NATIVE-INIT` or `EXPOSE-STAGE0-PAYLOAD` lines survived into
  post-return logcat
- the source-kernel config has `CONFIG_PSTORE=y`, `CONFIG_PSTORE_CONSOLE=y`,
  `CONFIG_PSTORE_PMSG=y`, and `CONFIG_PSTORE_RAM=y`; the lack of files after a
  confirmed `sysrq` panic means the current pstore/ramoops retrieval path is
  not sufficient for M9 trace acceptance
- the next evidence-focused move should be a persistent-log channel that stock
  Android can expose after reboot, most likely a minimal `/dev/pmsg0` writer or
  another bootloader/vendor minidump retrieval path that does not require root
  or writes to Android storage

Structured pmsg control, 2026-04-28:

- stock Android exposes `/dev/pmsg0` as writable to shell/log users, and
  `adb shell id` includes group `log`
- raw text written to `/dev/pmsg0` did not appear in post-reboot logcat, which
  meant the first test had not used Android's pmsg record protocol
- a host-built binary record matching AOSP liblog's pmsg layout
  (`android_pmsg_log_header_t`, `android_log_header_t`, priority byte,
  NUL-terminated tag, NUL-terminated message) was written from stock Android to
  `/dev/pmsg0`, followed by a normal reboot
- evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/structured-pmsg-stock-test-20260428T225234Z/`
- marker:
  `EXPOSE-PMSG-STRUCTURED-20260428T225234Z`
- result: post-reboot `logcat -L -b all -d` retained
  `EXPOSE-STOCK-PMSG: EXPOSE-PMSG-STRUCTURED-20260428T225234Z structured android pmsg test`
- interpretation: M9 has a viable non-persistent durable-evidence channel if
  `expose-init` and `expose-tool` mirror their kmsg lines into structured
  Android pmsg records before the no-handoff exit

Silver structured-pmsg stage0 attempts, 2026-04-28:

- implementation: `expose-init` and `expose-tool` gained gated structured
  Android pmsg mirroring with `NATIVE_INIT_STAGE0_PMSG_EVIDENCE=1`; the
  collector now captures `logcat -L -b all -d` as `logcat-last-all.txt` and a
  filtered previous-boot log
- pmsg record format follows the AOSP liblog pmsg writer shape already proven
  by the stock control: `android_pmsg_log_header_t`, `android_log_header_t`,
  priority byte, NUL-terminated tag, and NUL-terminated message
- panic-exit label:
  `bootimg-builtin-native-stage0-payload-nohandoff-pmsg-panic-010-001-silver`
- panic-exit probe tag:
  `builtin-native-stage0-payload-nohandoff-pmsg-panic-010-001`
- panic-exit boot image SHA-256:
  `38fedb8b95661ebe6411e6a8759ce64c5e608ec50941dd45100c26dd4e0fdd60`
- panic-exit native init SHA-256:
  `9f9de0782a68f9d9db2a9dbfb91178fda0ef5d001da19c3c1ef48188944564de`
- panic-exit replacement kernel SHA-256:
  `9f32bebf5341d2782cd375bedaf881e82fdae7df8994af03d1040934b57146f8`
- clean-reboot label:
  `bootimg-builtin-native-stage0-payload-nohandoff-pmsg-clean-010-001-silver`
- clean-reboot probe tag:
  `builtin-native-stage0-payload-nohandoff-pmsg-clean-010-001`
- clean-reboot boot image SHA-256:
  `bede3bc9b964ff42ac8b036df12716ca58a983f16a8635c8cd09249a27dd62a3`
- clean-reboot native init SHA-256:
  `5aa2087dbb62e17f85048f7556aadaa4172cb1a168192e7ba6765aac170db451`
- clean-reboot replacement kernel SHA-256:
  `42f011cf32a770537e23057a98df510c54903b872962ef0c7144e0bf7ee00dfa`
- shared payload tool SHA-256:
  `e81c3df41f49b785122043182ee50c53cc3c8f98670327f78c5621f00e9fb653`
- shared embedded `expose-rc` SHA-256:
  `f5a801b70bf239d37d269d4e4a2863b411f99eb60985fe2e281ba60fc8efdfa2`
- shared `stage0-payload.manifest` SHA-256:
  `af0f03e34013cb939fe517e7a4465f01e732570c5396006e2bf8337c8693476e`
- panic-exit Android-side evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T225743Z/`
- panic-exit runner evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T225602Z-bootimg-builtin-native-stage0-payload-nohandoff-pmsg-panic-010-001-silver/`
- clean-reboot Android-side evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T230858Z/`
- clean-reboot runner evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T230801Z-bootimg-builtin-native-stage0-payload-nohandoff-pmsg-clean-010-001-silver/`

Silver structured-pmsg result:

- both pmsg-enabled no-handoff variants returned to installed stock Android;
  runner result was `android`, post-return `sys_boot_completed=1`, slot `_a`,
  verified boot state `orange`, and stock `/proc/version` `kleaf@build-host`
- the panic-exit variant still proved the intended panic path fired:
  post-return evidence recorded `vendor.restart_reason=sysrq triggered crash`
- neither variant produced retrievable previous-boot pmsg evidence:
  `logcat-last-all.txt` contained only
  `logcat: Logcat read failure: No such file or directory`, and
  `logcat-last-filtered.txt` was empty
- the clean-reboot variant's current-boot logcat explicitly reported
  `NT_EVENT_LOG: reboot not because of kernel panic`, so the failed pmsg
  retrieval is not specific to the sysrq panic path
- interpretation: structured pmsg is proven from stock Android but is not yet
  a proven M9 durable-evidence channel from the temporary source-kernel
  stage0 path. Do not repeat no-handoff pmsg runs as the default evidence
  tactic. The only pmsg follow-up worth doing is a discriminator that writes
  pmsg from stage0, hands off to stock `/init`, then reboots stock Android and
  checks `logcat -L`; otherwise move to the M10 same-boot USB control surface,
  which does not depend on post-reboot production-Android access.

Clear pmsg/ramoops discriminator, 2026-04-28:

- Clear Unit 3 serial: `00339362A001843`
- stock structured-pmsg control still passed on Clear: evidence
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/structured-pmsg-stock-test-20260428T225234Z/`
  retained `EXPOSE-STOCK-PMSG` through `logcat -L` after a normal reboot
- pmsg no-handoff attempts without explicit ramoops parameters returned safely
  to stock Android but produced no previous-boot logcat evidence:
  `bootimg-builtin-native-stage0-m9-pmsg-panic-001-clear` returned with
  `vendor.restart_reason=sysrq triggered crash`, while
  `bootimg-builtin-native-stage0-m9-pmsg-reboot-001-clear` clean-rebooted; both
  post-return `logcat-last-all.txt` captures failed with
  `logcat: Logcat read failure: No such file or directory`
- M10 handoff inspection without ramoops parameters showed why those attempts
  could not work from the source-kernel stage0 path:
  `event=pmsg_node_probe_failed path=/sys/class/pmsg/pmsg0/dev errno=2`
- the same M10 image loaded the expanded `141`-module set successfully but still
  saw `/sys/class/udc` remain empty; it also mounted configfs and handed off
  without unmounting `/config`, which stock init later reported as a busy
  configfs mount
- adding explicit ramoops command-line parameters to a handoff image fixed the
  pmsg frontend:
  `ramoops.mem_address=0xaffbff000 ramoops.mem_size=0x400000
  ramoops.record_size=0x10000 ramoops.console_size=0x100000
  ramoops.pmsg_size=0x100000 ramoops.ftrace_size=0`
- artifact:
  `bootimg-builtin-native-stage0-m10-pmsg-ramoops-params-001-clear`, boot image
  SHA-256 `19d17b590dd22326af7601d32f9a7899a31ed320a38c4d74ec133731b194ef1c`
- evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T232041Z-clear-unit3-stage0-m10-pmsg-ramoops-params-001/`
  and
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T232121Z/`
- result: the source kernel logged `pstore : Registered ramoops as persistent
  store backend`, `ramoops : using module parameters`, created `/dev/pmsg0`,
  and retained same-boot `event=pmsg_node_ready path=/dev/pmsg0 major=253
  minor=0` through stock handoff
- no-handoff M9 with the same explicit ramoops parameters returned safely:
  `bootimg-builtin-native-stage0-m9-pmsg-ramoops-reboot-001-clear`, boot image
  SHA-256 `35825ea8458e1e2661a736223d7aa12f0c098a75f2b29285eaf44f0055ae1438`
- no-handoff evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T232603Z-clear-unit3-stage0-m9-pmsg-ramoops-reboot-001/`
  and
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T232700Z/`
- no-handoff result: `fastboot boot` returned `OKAY`, stock Android returned
  with `sys_boot_completed=1`, slot `_a`, stock fingerprint, and
  `logcat-last-all.txt` changed from `No such file or directory` to
  `logcat: Unexpected EOF!`
- stock DT inspection from
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/image-boot/vendor_boot.img`
  found the stock ramoops layout: `ramoops-region` size `0x400000`,
  `qcom_ramoops` `console-size=<0x200000>`, `pmsg-size=<0x200000>`,
  `mem-type=<0x02>`, and no stock `record-size` or `ftrace-size` property
- cached stock-layout M9 no-handoff then succeeded far enough to retrieve
  previous-boot pmsg markers:
  `bootimg-builtin-native-stage0-m9-pmsg-stock-layout-reboot-001-clear`,
  repo `b18a7cd3303930acafa293208ba7bdf3b81ff58a`, boot image SHA-256
  `f00bb5348bf122c3a735eaf5efff689d01ee091c695bf3541f56deb0e19f9cf4`
- cached stock-layout command-line append:
  `ramoops.mem_address=0xaffbff000 ramoops.mem_size=0x400000
  ramoops.record_size=0 ramoops.console_size=0x200000
  ramoops.pmsg_size=0x200000 ramoops.ftrace_size=0 ramoops.mem_type=2`
- cached stock-layout evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T235824Z-clear-unit3-stage0-m9-pmsg-stock-layout-reboot-001/`
  and
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T235920Z/`
- cached stock-layout result: `fastboot boot` handed off, stock Android
  returned with `sys_boot_completed=1`, slot `_a`, stock fingerprint, and
  `logcat -L` returned a readable previous-boot stream containing
  `EXPOSE-STAGE0` and `EXPOSE-STAGE0-PAYLOAD` milestone records; several
  marker bytes were corrupted, but record framing was accepted and the
  enter/poll/payload/control/cleanup sequence was visible
- an uncached follow-up with the same stock layout and `ramoops.mem_type=1`
  returned safely but regressed `logcat -L` back to `logcat: Unexpected EOF!`:
  `bootimg-builtin-native-stage0-m9-pmsg-stock-layout-uncached-reboot-001-clear`,
  repo `e47fd85dc5eea271e9878dff5f477217bf52ca07`, boot image SHA-256
  `459fe5a78dd3c9cab84719d1c3f48c8c3e5ed1178ea4ee7697b1a16eddf78f14`,
  evidence
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T000536Z-clear-unit3-stage0-m9-pmsg-uncached-reboot-001/`
  and
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T000655Z/`

Pink M9 temporary no-handoff stock-layout pmsg result, 2026-04-29 UTC:

- target unit: Pink / Unit 1
- target serial:
  `003163628001520`
- target host:
  Windows `DESKTOP-L4B2E3H` / `100.85.26.90`
- Linux build worktree:
  `/home/ccheever/expose-build/worktrees/expose-pink-m9-nohandoff-20260429T002736Z/`
- build repo commit:
  `1d14836f01720ab5fa095bc060390e1ed96fed76`, `repo_dirty=no`
- label:
  `bootimg-builtin-native-stage0-m9-pmsg-stock-layout-reboot-001-pink`
- probe tag:
  `builtin-native-stage0-m9-pmsg-stock-layout-reboot-001-pink`
- stock `boot_a` input:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/windows-readbacks/ReadBackFiles-pink-20260428-0024-fresh-bootchain-readback/ReadBack_COM3_0x43cb8c00_boot_a_boot.img`
- stock `boot_a` input SHA-256:
  `ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87`
- builder inputs: `NATIVE_INIT_STAGE0_POLL_NO_HANDOFF=1`,
  `NATIVE_INIT_STAGE0_DURABLE_EVIDENCE=1`,
  `NATIVE_INIT_STAGE0_PMSG_EVIDENCE=1`,
  `NATIVE_INIT_STAGE0_EXPLICIT_DEV=1`,
  `NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES=1`,
  `NATIVE_INIT_STAGE0_INSPECT_BY_NAME=1`,
  `NATIVE_INIT_STAGE0_STORAGE_PROBE=1`,
  `NATIVE_INIT_STAGE0_CONTROL_PLANE=1`,
  `NATIVE_INIT_STAGE0_PAYLOAD=1`, `VENDOR_MODULE_EXPAND_DEPS=1`,
  `STAGE0_MODULE_LOAD_PASSES=1`, `STAGE0_DWELL_SECONDS=5`,
  `STAGE0_CONTROL_SECONDS=5`, `MAKE_JOBS=24`, and
  `KBUILD_BUILD_HOST=expose-pink-m9-pmsg-001`
- boot command-line append:
  `rdinit=/expose-init init=/expose-init expose.probe=builtin-native-stage0-m9-pmsg-stock-layout-reboot-001-pink panic=30 ramoops.mem_address=0xaffbff000 ramoops.mem_size=0x400000 ramoops.record_size=0 ramoops.console_size=0x200000 ramoops.pmsg_size=0x200000 ramoops.ftrace_size=0 ramoops.mem_type=2`
- Linux build artifact:
  `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-m9-pmsg-stock-layout-reboot-001-pink/`
- Mac build artifact copy:
  `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-m9-pmsg-stock-layout-reboot-001-pink/`
- Windows inbox:
  `C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-builtin-native-stage0-m9-pmsg-stock-layout-reboot-001-pink\`
- boot image SHA-256:
  `0e2985a2348274dc1e58bafbce3b700648eedaf991afcba023ae23153ba5f087`
- replacement kernel SHA-256:
  `d48fc7f9bff84776390e95c927155e909cae7bd15ece1a8667a8ef0bc0c9bc9a`
- built-in initramfs manifest SHA-256:
  `6d190193d4900f62bfcaf81e32f0a5a6041c7e730a7f79cd810964e15ef17432`
- native init SHA-256:
  `715157798142895d82ff11f6a094d248e520b52780c4b8776560bc248f76c055`
- payload tool SHA-256:
  `6627cc43e6c4a0c025ccfe8d55d470c47c29ab286559a69138bc29e1db695c84`
- Windows runner:
  `scripts/run-nothing-phone-windows-fastboot-boot-probe.ps1`
- Windows evidence bundle:
  `C:\Users\cchee\projects\expose\roms-etc\nothing-fastboot-boot-probes\20260429T003502Z-bootimg-builtin-native-stage0-m9-pmsg-stock-layout-reboot-001-pink-windows\`
- Mac evidence copy:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/windows/20260429T003502Z-bootimg-builtin-native-stage0-m9-pmsg-stock-layout-reboot-001-pink-windows/`
- fastboot result: Windows `fastboot boot` sent `98304 KB`, reported
  `Booting OKAY`, and exited `0`
- post-return result: Android returned with `sys.boot_completed=1`, slot `_a`,
  product `FroggerPro`, and stock `/proc/version` `kleaf@build-host`
- previous-boot pmsg markers: `post-last-expose-markers.txt` contains
  `event=pmsg_node_ready`, `event=stage0_enter mode=poll_no_handoff`,
  `event=stage0_payload_begin`, `EXPOSE-STAGE0-PAYLOAD event=payload_enter`,
  `EXPOSE-STAGE0-PAYLOAD event=payload_done lines=12 failures=0`,
  `event=stage0_payload_exit timed_out=0 status=0`, and
  `event=stage0_cleanup_begin mode=poll_no_handoff`
- interpretation: the primary pink unit has now run the self-contained M9
  no-handoff stage0 image by temporary `fastboot boot`, executed the embedded
  payload, written retrievable stock-layout pmsg markers, and returned to
  installed stock Android without any partition write or restore step

Interpretation:

- pmsg is still the best non-persistent durable-evidence candidate; the
  source-kernel path needs explicit `ramoops.*` parameters before `/dev/pmsg0`
  exists, and those parameters must match stock's pmsg offset
- the original `Unexpected EOF!` result was primarily a source/stock pstore
  layout mismatch, not just record volume: the earlier 1 MiB console / 1 MiB
  pmsg split put source-written pmsg records at the wrong stock-read offset
- `NATIVE_INIT_STAGE0_PMSG_EVIDENCE=1` now means sparse marker records, not
  full log mirroring; the stage0 and payload binaries write only compact
  milestone records capped at `240` bytes
- stock-layout `mem_type=2` is currently the best pmsg mode: it produces
  readable markers but may corrupt individual bytes, so any future durable
  pmsg protocol should use short, redundant, checksummed milestone records
- the primary pink unit now satisfies M9's meaningful acceptance condition:
  no-handoff PID 1 execution, bounded payload work, autonomous return to stock
  Android, and retrievable previous-boot stage0 markers from a non-persistent
  `fastboot boot` image
- M10's USB configfs probe now detaches `/config` before stock handoff whenever
  it mounted configfs and did not bind a gadget
- the cached stock-layout run is good enough as a stage0 milestone proof, but
  not yet clean enough to treat pmsg as an arbitrary reliable data channel

### M10: Same-Boot USB Control Surface

Status: Clear EUD-preload ACM now provides a bidirectional same-boot macOS
control channel: stage0 reads host commands, ACKs `status`, and obeys `reboot`.
NCM still enumerates on macOS without a useful network interface. HID is an
available but unprobed fallback. Pink EUD-preload M10 temporary and persistent
`boot_a` no-handoff drills return safely on Windows, but still without a
host-visible endpoint.

Goal:

> Move from post-reboot inference to a live host-visible control path while
> Expose PID 1 is the only userspace running.

M9 proved no-handoff execution and self-return. Its remaining gap is
observability: stock production Android does not expose pstore, last-kmsg,
dmesg, or the vendor minidump bundle to unrooted ADB. M10 therefore targets a
same-boot channel instead of another reboot artifact.

Linux tasks:

1. Add a gated `expose-init` USB control probe behind
   `NATIVE_INIT_STAGE0_USB_CONTROL=1`. The probe mounts configfs, samples
   `/sys/class/udc` and `/config/usb_gadget`, and logs whether a gadget bind is
   possible.
2. Add a stricter `NATIVE_INIT_STAGE0_USB_CONTROL_BIND=1` gate for the CDC ACM
   attempt. The builder refuses this mode unless the image is also no-handoff,
   so a custom gadget cannot accidentally be handed to stock Android.
3. Allow the built-in initramfs builder to append USB-related vendor module
   requests before dependency expansion. The first Clear M10 run should request
   the USB controller/type-C stack explicitly rather than relying on stock
   `modules.load`, because M8 showed `udc=0` after the default module list.

Clear task:

1. First run a handoff inspection image with extra USB module requests and
   `NATIVE_INIT_STAGE0_USB_CONTROL=1`, but no gadget bind. This gives normal
   Android logcat evidence about configfs, UDC presence, and module behavior.
2. If the first run still has no UDC, run a second handoff image with
   `NATIVE_INIT_STAGE0_USB_ROLE_FORCE=1`. This one-shot probe logs and writes
   the Qualcomm USB role/mode sysfs knobs observed under stock Android:
   `/sys/class/usb_role/a600000.ssusb-role-switch/role`,
   `/sys/class/usb_role/a600000.dwc3-role-switch/role`, and
   `/sys/devices/platform/soc/a600000.ssusb/mode`.
3. Only if a UDC appears, run a no-handoff bind image with
   `NATIVE_INIT_STAGE0_USB_CONTROL_BIND=1` and a watchdog/reboot fallback.

Acceptance:

- configfs mounts successfully under stage0
- the probe records whether `/sys/class/udc` is still empty after loading the
  explicit USB module set
- if a UDC exists, the no-handoff bind image creates an ACM gadget and writes
  heartbeat/status text to `/dev/ttyGS0`
- Clear still returns to stock Android without manual recovery

Clear M10 handoff inspection result, 2026-04-28:

- label:
  `bootimg-builtin-native-stage0-m10-usb-inspect-001-clear`
- probe tag:
  `builtin-native-stage0-m10-usb-inspect-001`
- repo commit:
  `4ba9c2fd4767b672394e3d72b0e246e8e1575943`
- boot image SHA-256:
  `2c9faef3b333041e667e7e4c486a1c65ca4b48e258342999d6e769b0693a1a81`
- replacement kernel SHA-256:
  `ae5517e3938c88a25025ee029e76e60124de26351ee324c731dc4cad43f37e84`
- build artifact:
  `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-m10-usb-inspect-001-clear/`
- runner evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T231046Z-clear-unit3-stage0-m10-usb-inspect-001/`
- Android evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T231136Z/`
- bootloader evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T231046Z-pre-clear-unit3-stage0-m10-usb-inspect-001-fastboot/`
  and
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T231143Z-post-clear-unit3-stage0-m10-usb-inspect-001-fastboot/`
- runner result: `android`; post-return Android evidence recorded
  `sys_boot_completed=1`, slot `_a`, verified boot state `orange`, and
  `flash_locked=0`
- module result: the explicit USB/Type-C requests all loaded successfully,
  including `qti_pmic_glink.ko`, `ucsi_qti_glink.ko`, `dwc3-msm.ko`,
  `phy-msm-m31-eusb2.ko`, `phy-msm-snps-eusb2.ko`,
  `phy-msm-ssusb-qmp.ko`, `repeater-qti-pmic-eusb2.ko`, `fsa4480-i2c.ko`,
  `altmode-glink.ko`, `usb_f_gsi.ko`, `usb_f_cdev.ko`, and
  `usb_f_qdss.ko`
- USB result: configfs mounted successfully and `/config/usb_gadget` existed,
  but `/sys/class/udc` stayed empty from ticks 0 through 15:
  `event=stage0_usb_control_snapshot tick=15 udc=0 gadgets=0`
- stock-Android discriminator after return: with the same cable connected,
  Android eventually exposed `/sys/class/udc/a600000.dwc3`, two USB role
  switches under `/sys/class/usb_role/`, and
  `ro.boot.usbcontroller=sys.usb.controller=a600000.dwc3`
- interpretation: the basic M10 plumbing works, but a bind attempt is not yet
  justified. The next aggressive but reversible run should force/log the
  stock-observed USB role and mode surfaces in a handoff image before trying a
  no-handoff gadget bind.

Clear M10 role-force handoff result, 2026-04-28:

- label:
  `bootimg-builtin-native-stage0-m10-usb-role-force-001-clear`
- probe tag:
  `builtin-native-stage0-m10-usb-role-force-001`
- repo commit:
  `77102fc7d15d2445864c3d6a45f7e29341152eef`
- boot image SHA-256:
  `762d41edf73b58e3fab087c265bb42b89687aa8127cfad03f0bbe1d0059c7b28`
- replacement kernel SHA-256:
  `352c353764a265b42c70e32c5ce604f0bcd9b7947b12b0c055695d172bc537a8`
- build artifact:
  `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-m10-usb-role-force-001-clear/`
- runner evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T233017Z-clear-unit3-stage0-m10-usb-role-force-001/`
- Android evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T233113Z/`
- bootloader evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T233017Z-pre-clear-unit3-stage0-m10-usb-role-force-001-fastboot/`
  and
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T233120Z-post-clear-unit3-stage0-m10-usb-role-force-001-fastboot/`
- runner result: `android`; post-return Android evidence recorded
  `sys_boot_completed=1`
- USB result: role-force gave a more precise negative result. During stage0,
  `/sys/devices/platform/soc/a600000.ssusb` existed, but
  `/sys/devices/platform/soc/a600000.ssusb/a600000.dwc3` did not; the
  stock-observed role and mode files all failed with `errno=2`, including
  `/sys/class/usb_role/a600000.ssusb-role-switch/role`,
  `/sys/class/usb_role/a600000.dwc3-role-switch/role`, and
  `/sys/devices/platform/soc/a600000.ssusb/mode`
- UDC result: `/sys/class/udc` stayed empty through tick 20:
  `event=stage0_usb_control_snapshot tick=20 udc=0 gadgets=0`
- interpretation: the blocker is below configfs and below role selection. The
  Qualcomm `ssusb` platform device is present, but the driver-created DWC3
  child and sysfs controls are not present during our stage0 dwell.

Clear M10 recovery-module handoff result, 2026-04-28:

- label:
  `bootimg-builtin-native-stage0-m10-usb-recovery-modules-001-clear`
- probe tag:
  `builtin-native-stage0-m10-usb-recovery-modules-001`
- repo commit:
  `77102fc7d15d2445864c3d6a45f7e29341152eef`
- boot image SHA-256:
  `828ad9190af4b2a13a06d1d22216fa9914f992d75a40b251bf5fdb050c774b18`
- replacement kernel SHA-256:
  `1a108050b37f14395a2944e6044c12f65645225d967263e9c52f434fa85fe2dd`
- build artifact:
  `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-m10-usb-recovery-modules-001-clear/`
- runner evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T234129Z-clear-unit3-stage0-m10-usb-recovery-modules-001/`
- failed first Android capture:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T234249Z/`
- delayed manual Android capture:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T234734Z/`
- bootloader evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T234129Z-pre-clear-unit3-stage0-m10-usb-recovery-modules-001-fastboot/`
- module list: `_peek_vendor/lib/modules/modules.load.recovery`, expanded from
  347 requested entries to 341 dependency-first entries
- runner result: `fastboot boot` succeeded and the runner saw `result=android`,
  but the first postboot capture timed out waiting for stable ADB; the phone
  later reappeared, briefly showed fastboot, and returned to stock Android
  without manual recovery
- delayed manual evidence: stock Android reported `sys_boot_completed=1`,
  slot `_a`, verified boot state `orange`, `flash_locked=0`, and boot reason
  `bootloader`
- no `EXPOSE` stage0 lines were retrievable from the delayed capture, but the
  stock-side log recorded useful USB driver errors before eventual stock
  DWC3 bring-up:
  `msm-dwc3 a600000.ssusb: error -ENXIO: IRQ hs_phy_irq not found`,
  `msm-dwc3 a600000.ssusb: error -EINVAL: error finding dst node`,
  `msm-dwc3 a600000.ssusb: unable to get hsphy device`,
  `msm-dwc3 a600000.ssusb: Unable to get vbus regulator err: -19`, and
  `pmic_glink soc: qcom,pmic_glink: Failed to create device link (0x180) with a600000.ssusb`
- the later stock boot did eventually show
  `msm-dwc3 a600000.ssusb: DWC3 exited from low power mode` and
  `dwc3 a600000.dwc3: Adding to iommu group 48`
- interpretation: preloading the whole recovery module set is too blunt for
  the handoff lane. It probably perturbs stock init enough to cause an init
  abort/reboot, and it still did not give us same-boot stage0 USB evidence.
  The next M10 follow-up should be targeted driver/probe diagnostics: log
  platform driver bind/deferred-probe state for `a600000.ssusb`, mount/read
  debugfs if available, and test a smaller supplier-focused module subset
  rather than embedding all recovery modules.

Clear M10 role-force retry handoff result, 2026-04-28:

- label:
  `bootimg-builtin-native-stage0-m10-usb-role-retry-001-clear`
- probe tag:
  `builtin-native-stage0-m10-usb-role-retry-001`
- repo commit:
  `afbcbac0456b64b2a38521be4007c089c1ba8221`
- boot image SHA-256:
  `6604ed6fb43454162086d4e30c6dd1ed816055b03eeeb600b0faa5a1451b80b7`
- replacement kernel SHA-256:
  `c22ef16637814afeac43aee8325d74c945e94eeea1ac95d655bb23d6c9b3ec6d`
- native init SHA-256:
  `57605ae7bec05419f62c7ce14886017c921d063bcfc2dad20cb49825dbffa5f1`
- built-in initramfs manifest SHA-256:
  `4c15d3345e09f6933ce88631219f068dfe361f4a98b1bd6cf19f69a3c29c5bb8`
- build artifact:
  `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-m10-usb-role-retry-001-clear/`
- manual runner evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T235445Z-bootimg-builtin-native-stage0-m10-usb-role-retry-001-clear-manual/`
- Android evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T235602Z/`
- bootloader evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T235207Z-debug-pre-capture-test/`
  and
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T235620Z-post-bootimg-builtin-native-stage0-m10-usb-role-retry-001-clear-fastboot/`
- build inputs: `NATIVE_INIT_STAGE0_POLL_HANDOFF=1`,
  `NATIVE_INIT_STAGE0_EXPLICIT_DEV=1`,
  `NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES=1`,
  `NATIVE_INIT_STAGE0_USB_CONTROL=1`,
  `NATIVE_INIT_STAGE0_USB_ROLE_FORCE=1`,
  `NATIVE_INIT_STAGE0_PMSG_EVIDENCE=1`,
  `VENDOR_MODULE_EXPAND_DEPS=1`, `STAGE0_MODULE_LOAD_PASSES=1`,
  `STAGE0_DWELL_SECONDS=30`, and `STAGE0_USB_ROLE_FORCE_INTERVAL=5`
- runner note: the scripted pre-capture hit a transient fastboot/getvar hang, so
  the image was booted with a manual runner sequence using the successful
  standalone pre-capture. `fastboot boot` returned `OKAY`, Android returned,
  post-return evidence recorded `sys_boot_completed=1`, slot `_a`, verified
  boot state `orange`, and the post-bootloader capture returned to Android.
- module result: the expanded 141-module list loaded successfully in one pass,
  including `qti_pmic_glink.ko`, `ucsi_qti_glink.ko`, `dwc3-msm.ko`,
  `phy-msm-m31-eusb2.ko`, `phy-msm-snps-eusb2.ko`,
  `phy-msm-ssusb-qmp.ko`, `repeater-qti-pmic-eusb2.ko`, `fsa4480-i2c.ko`,
  `altmode-glink.ko`, `usb_f_gsi.ko`, `usb_f_cdev.ko`, and
  `usb_f_qdss.ko`
- role-retry result: stage0 attempted the stock-like role/mode writes at ticks
  `0`, `5`, `10`, `15`, `20`, `25`, and `30`. Every attempt still saw
  `/sys/devices/platform/soc/a600000.ssusb` and `/sys/class/usb_role`, but no
  `/sys/devices/platform/soc/a600000.ssusb/a600000.dwc3`, no
  `/sys/bus/platform/devices/a600000.dwc3`, no `ssusb` driver symlink, no DWC3
  driver symlink, no role-switch entries, and no `mode`, `dynamic_disable`,
  `bus_vote`, `orientation`, or `speed` files. All role/mode writes therefore
  failed open with `errno=2`.
- UDC result: `/sys/class/udc` stayed empty through tick `30`:
  `event=stage0_usb_control_snapshot tick=30 udc=0 gadgets=0`
- stock-Android discriminator after handoff: with the same cable and host,
  stock Android exposed `/sys/class/udc/a600000.dwc3`,
  `/sys/class/usb_role/a600000.ssusb-role-switch`,
  `/sys/class/usb_role/a600000.dwc3-role-switch`, the `ssusb` driver symlink to
  `msm-dwc3`, and the DWC3 child driver symlink to `dwc3`.
- interpretation: this closes the "maybe the role files appear later in our
  30-second stage0 window" branch. A no-handoff bind is still not justified.
  The next useful M10 work is not another role write; it is targeted probe
  diagnostics for why `msm-dwc3` does not bind/create `a600000.dwc3` under our
  PID 1 even after the module stack is loaded, especially driver bind state,
  deferred-probe state, required supplier links/regulators, and debugfs if
  available.

Clear M10 driver diagnostic handoff result, 2026-04-29:

- label:
  `bootimg-builtin-native-stage0-m10-usb-driver-diag-002-clear`
- probe tag:
  `builtin-native-stage0-m10-usb-driver-diag-002`
- repo commit:
  `33e031f5b67bdad40012fbf6f02c5a8d692b7f2c`
- boot image SHA-256:
  `02a8d00dbf24a4053d56e7a9dd9e7caa3c4233050f917931e8fec66a160b15ca`
- replacement kernel SHA-256:
  `b2b04955d6738a8dae6c9ad7813bb8782a906a6d23ff8eef77c33e9aff86cd6b`
- native init SHA-256:
  `00b4669637cc4cc25adb05f4c31705b347ccc19239776cf812300e81f6f97c1b`
- built-in initramfs manifest SHA-256:
  `5a2ca78b1acc7e7310df48e7914bf97146ad373eeb4f9af832d7af920666e973`
- expanded module-list SHA-256:
  `8dd3fc61d39efd8edb1c56cfbe0f074a5a37be9a233792c979c985e31f3776e6`
- build artifact:
  `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-m10-usb-driver-diag-002-clear/`
- manual runner evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T000848Z-bootimg-builtin-native-stage0-m10-usb-driver-diag-002-clear-manual/`
- Android evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T000940Z/`
- bootloader evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260429T000813Z-pre-bootimg-builtin-native-stage0-m10-usb-driver-diag-002-clear-fastboot/`
  and
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260429T001000Z-post-bootimg-builtin-native-stage0-m10-usb-driver-diag-002-clear-fastboot/`
- build inputs: `NATIVE_INIT_STAGE0_POLL_HANDOFF=1`,
  `NATIVE_INIT_STAGE0_EXPLICIT_DEV=1`,
  `NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES=1`,
  `NATIVE_INIT_STAGE0_USB_CONTROL=1`,
  `NATIVE_INIT_STAGE0_USB_ROLE_FORCE=1`,
  `NATIVE_INIT_STAGE0_USB_DRIVER_DIAG=1`,
  `NATIVE_INIT_STAGE0_PMSG_EVIDENCE=1`,
  `VENDOR_MODULE_EXPAND_DEPS=1`, `STAGE0_MODULE_LOAD_PASSES=1`,
  `STAGE0_DWELL_SECONDS=30`, and `STAGE0_USB_ROLE_FORCE_INTERVAL=5`.
  `NATIVE_INIT_STAGE0_USB_DRIVER_BIND` was not enabled.
- runner result: `fastboot boot` returned `OKAY`, the runner saw
  `result=android`, post-return Android was confirmed with
  `android_boot_completed_confirmed=1`, slot `_a`, verified boot state
  `orange`, and the post-bootloader capture returned to Android.
- diagnostic result: debugfs mounted successfully in stage0 and both
  `/sys/bus/platform/drivers/msm-dwc3/bind` and
  `/sys/bus/platform/drivers/dwc3/bind` existed with write-only mode `200`.
  The `a600000.ssusb` device reported modalias
  `of:NssusbT(null)Cqcom,dwc-usb3-msm`, compatible
  `qcom,dwc-usb3-msm`, and `(null)` `driver_override`, but its driver symlink
  never appeared. The DWC3 child
  `/sys/devices/platform/soc/a600000.ssusb/a600000.dwc3` also never appeared.
- supplier result: `a600000.ssusb` consistently had `12` supplier links and
  `0` consumer links. The sampled suppliers included
  `1600000.interconnect`, `soc`, `16e0000.interconnect`,
  `soc:interconnect@1`, `soc:qcom,pmic_glink`,
  `100000.clock-controller`, `f000000.pinctrl`, and
  `15000000.apps-smmu`.
- deferred-probe result: early samples of
  `/sys/kernel/debug/devices_deferred` included `a600000.ssusb platform:
  supplier 88e0000...`; later samples still included `a600000.ssusb` and ended
  with `reg-fixed-voltage: can't get GPIO a600000.ssusb`. The 256-byte prefix
  was enough to identify a supplier/deferred-probe blocker but not enough to
  preserve the full dependency line.
- USB result: `/sys/class/udc` stayed empty through tick `30`:
  `event=stage0_usb_control_snapshot tick=30 udc=0 gadgets=0`.
- stock-Android discriminator after handoff: stock Android again exposed
  `/sys/class/udc/a600000.dwc3`, the `ssusb` driver symlink to `msm-dwc3`, and
  the DWC3 child driver symlink to `dwc3`.
- interpretation: the next blocker is not configfs, module load, role writes,
  or driver registration. It is platform-device readiness: `msm-dwc3` is
  available, but `a600000.ssusb` remains deferred/unbound in Expose PID 1
  because one or more supplier/regulator/GPIO/EUD dependencies are not ready.
  A no-handoff bind poke is still premature. The next safe increment is a
  supplier-focused diagnostic that preserves chunked `devices_deferred`, logs
  every `a600000.ssusb` supplier link target/driver, and tracks likely stock
  dependencies such as `88e0000.qcom,msm-eud`, `139004.qcom,gdsc`,
  `24100000.interconnect`, `regulator.57`, and `1.gpio-regulator`.

Clear M10 driver-bind-poke / 60-second handoff result, 2026-04-29 UTC:

- label:
  `bootimg-builtin-native-stage0-m10-usb-driver-diag-002-clear-33e031f`
- probe tag:
  `builtin-native-stage0-m10-usb-driver-diag-002`
- repo commit:
  `33e031f5b67bdad40012fbf6f02c5a8d692b7f2c`
- boot image SHA-256:
  `f621b789bdaa7aea1773fadf5c88ec273c2693d0ad61914394ab1d785b1e9c7c`
- replacement kernel SHA-256:
  `7af005e335489d5ba72cd28d4d61abb9055773ede167621f9665d6d5360e6d6e`
- build artifact:
  `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-m10-usb-driver-diag-002-clear-33e031f/`
- runner evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T001058Z-clear-unit3-stage0-m10-usb-driver-diag-002/`
- Android evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T001233Z/`
- bootloader evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260429T001058Z-pre-clear-unit3-stage0-m10-usb-driver-diag-002-fastboot/`
  and
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260429T001311Z-post-clear-unit3-stage0-m10-usb-driver-diag-002-fastboot/`
- build inputs: same diagnostic module set as the previous driver diagnostic
  but with `STAGE0_DWELL_SECONDS=60` and
  `NATIVE_INIT_STAGE0_USB_DRIVER_BIND=1`; the default vendor `modules.load`
  plus `dwc3-msm.ko`, `usb_f_gsi.ko`, `usb_f_cdev.ko`, `usb_f_qdss.ko`, and
  `msm_drm.ko` expanded from 126 requests to 162 dependency-first entries
- runner result: `fastboot boot` succeeded, the runner saw
  `result=android`, Android returned with `sys_boot_completed=1`, slot `_a`,
  verified boot state `orange`, and the post-bootloader capture rebooted back
  to Android
- retained stage0 result: the Android log ring preserved ticks `40` through
  `60`. During that retained window, `/sys/bus/platform/drivers/msm-dwc3` and
  `/sys/bus/platform/drivers/dwc3` both existed with writable `bind` nodes, but
  `a600000.ssusb` still had no driver symlink, the DWC3 child still did not
  exist, and `/sys/class/udc` stayed empty through tick `60`
- supplier result: `a600000.ssusb` still had `12` supplier links and `0`
  consumers; retained samples again included interconnect suppliers,
  `soc:qcom,pmic_glink`, `100000.clock-controller`, `f000000.pinctrl`, and
  `15000000.apps-smmu`
- evidence limitation: the one-shot bind write occurred at tick `0`, but its
  exact write result scrolled out of the retained Android log before capture.
  Later retained state still proves that it did not leave `a600000.ssusb`
  bound or create `a600000.dwc3` during the 60-second stage0 dwell.
- exact-result follow-up: a later 30-second bind-poke run from repo commit
  `e0b0a3d963e659e6bd0043e61e2ae85f1961d52f` used label
  `bootimg-builtin-native-stage0-m10-usb-driver-bind-001-clear`, probe tag
  `builtin-native-stage0-m10-usb-driver-bind-001`, and boot image SHA-256
  `97e8212dd69976aed3dbc4c82a0ff64b3a95fb4e3ecb54acb91a65d7a0681776`.
  It preserved the tick-0 bind write results: writing `a600000.ssusb` to
  `/sys/bus/platform/drivers/msm-dwc3/bind` failed with `errno=11`
  (`EAGAIN`), and writing `a600000.dwc3` to
  `/sys/bus/platform/drivers/dwc3/bind` failed with `errno=19` (`ENODEV`).
  The phone returned safely to stock Android.
- interpretation: the aggressive bind poke did not move the stage0 USB
  frontier. The useful signal remains supplier/deferred-probe readiness, not
  forcing `bind` while dependencies are missing.

Supplier-focused diagnostic instrumentation prepared, 2026-04-29:

- `NATIVE_INIT_STAGE0_USB_DRIVER_DIAG=1` remains read-only unless the separate
  `NATIVE_INIT_STAGE0_USB_DRIVER_BIND=1` gate is explicitly enabled.
- The follow-up code now logs chunked
  `/sys/kernel/debug/devices_deferred` and regulator summaries, samples
  `/sys/class/regulator`, records supplier and consumer link targets and driver
  symlinks for `a600000.ssusb`, and tracks the named platform dependencies
  identified by the first driver diagnostic.
- Local AArch64 static compile check passed with the USB diagnostic flags using
  `scripts/aarch64-linux-musl-zig-cc`; the next execution step is a
  `driver-diag-003` handoff image with the same module list and no bind poke.

Clear M10 supplier-focused driver diagnostic result, 2026-04-29 UTC:

- label:
  `bootimg-builtin-native-stage0-m10-usb-driver-diag-003-clear`
- probe tag:
  `builtin-native-stage0-m10-usb-driver-diag-003`
- repo commit:
  `d12b562b1ca015e3e26207adcd1d0cf1230eec4b`
- boot image SHA-256:
  `7bc8e2b22425915a24bf2d90d913338df2582a6485a1d7c263595669591c87b2`
- replacement kernel SHA-256:
  `cad1edff9b9ba0659f9f63f61323dfdcfb2b8f5b806d3a2bb00aed2456494d7f`
- native init SHA-256:
  `217a4e2a3a8afe72e4ad73a8dd41ff6dcdc22268c8d4d67321769b8f8e040610`
- built-in initramfs manifest SHA-256:
  `6dc8d9c16f847922b5555e3bab3b7b2855af57086df8c605cc5e0a92a67d257b`
- expanded module-list SHA-256:
  `8dd3fc61d39efd8edb1c56cfbe0f074a5a37be9a233792c979c985e31f3776e6`
- build artifact:
  `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-m10-usb-driver-diag-003-clear/`
- runner evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T002727Z-clear-unit3-stage0-m10-usb-driver-diag-003/`
- Android evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T002831Z/`
- bootloader evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260429T002727Z-pre-clear-unit3-stage0-m10-usb-driver-diag-003-fastboot/`
  and
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260429T002839Z-post-clear-unit3-stage0-m10-usb-driver-diag-003-fastboot/`
- build inputs: same targeted USB diagnostic module set as
  `driver-diag-002`, with the supplier-focused logging from
  `b58e6a8`, `STAGE0_DWELL_SECONDS=30`, and no
  `NATIVE_INIT_STAGE0_USB_DRIVER_BIND` gate. The run used the stock-layout
  pmsg ramoops command-line split:
  `ramoops.mem_size=0x400000 ramoops.record_size=0
  ramoops.console_size=0x200000 ramoops.pmsg_size=0x200000
  ramoops.ftrace_size=0 ramoops.mem_type=2`.
- runner result: `fastboot boot` succeeded, the runner saw
  `result=android`, Android returned with `sys_boot_completed=1`, slot `_a`,
  verified boot state `orange`, product `FroggerPro`, and the post-bootloader
  capture returned to Android. A final post-capture check also reported
  `sys.boot_completed=1`, slot `_a`, stock fingerprint, and stock kernel.
- UDC result: `/sys/class/udc` stayed empty through the retained tick `30`
  window. The retained snapshots included
  `event=stage0_usb_control_snapshot tick=30 udc=0 gadgets=0`.
- deferred-probe result: chunked debugfs logging preserved the useful
  `devices_deferred` line. At tick `30`, `a600000.ssusb` was still deferred
  behind `1.gpio-regulator reg-fixed-voltage: can't get GPIO`. The same
  sample also contained an unrelated `soc:gpio_key` supplier wait.
- supplier result: `a600000.ssusb` still reported `12` suppliers and `0`
  consumers. The expanded samples included interconnect suppliers,
  `soc:qcom,pmic_glink`, `100000.clock-controller`, `f000000.pinctrl`,
  `15000000.apps-smmu`, `b220000.interrupt-controller`,
  `88e0000.qcom,msm-eud`, `24100000.interconnect`, and
  `139004.qcom,gdsc`.
- named dependency result: `139004.qcom,gdsc`, `24100000.interconnect`,
  `soc:qcom,pmic_glink`, `100000.clock-controller`, `f000000.pinctrl`, and
  `15000000.apps-smmu` all existed and had bound drivers during stage0.
  `88e0000.qcom,msm-eud` existed, had compatible `qcom,msm-eud`, and reported
  `status` `ok`, but had no driver symlink. `1.gpio-regulator` existed with
  compatible `regulator-fixed` but also had no driver symlink. `regulator.57`
  was not present as a platform device.
- stock-Android discriminator after handoff: stock init bound EUD shortly after
  handoff, logging `88e0000.qcom,msm-eud: ttyEUD0 ... is a EUD UART`, and
  later logged `msm-dwc3 a600000.ssusb: DWC3 exited from low power mode`.
- module metadata discriminator: the vendor tree contains `eud.ko`,
  `modules.alias` maps `qcom,msm-eud` to `eud`, `modules.load.recovery`
  requests `eud.ko`, and `modules.softdep` declares
  `softdep dwc3_msm pre: phy-generic phy-msm-snps-hs phy-msm-ssusb-qmp eud`.
  The current 141-module stage0 initramfs did not include `eud.ko`.
- interpretation: this materially narrows the M10 blocker. The next safe run
  should preload `eud.ko` with the existing targeted USB stack, still without a
  driver bind poke. If EUD binds during stage0 but `a600000.ssusb` remains
  deferred behind `1.gpio-regulator`, the follow-up should move to the fixed
  regulator/GPIO path rather than another DWC3 role or bind experiment.

Clear M10 EUD-preload USB diagnostic result, 2026-04-29 UTC:

- label:
  `bootimg-builtin-native-stage0-m10-usb-eud-diag-004-clear`
- probe tag:
  `builtin-native-stage0-m10-usb-eud-diag-004`
- repo commit:
  `4ea2ba18c2c762ad5eb0273858f30d61f3031c0c`
- boot image SHA-256:
  `9dc910e8696d4ac05d2bdb231305844a859883d0c6d8e15783e66a449c9ae7c9`
- replacement kernel SHA-256:
  `e919121699ee7a2f1eabf69c1c5b0b3b9ebc1f6f6f7bf7257457ca10a020b27e`
- native init SHA-256:
  `06bdf35a5950fde8f6b456deca3d3ad564029bed97404926f4595004871ceebd`
- built-in initramfs manifest SHA-256:
  `062d6bfdb5b5c1954862663b350f5426eee02873fb68af9b78c86807de2eb52f`
- expanded module-list SHA-256:
  `91153f008e076a4b2e59933269cfd04072f6e4ee2ca7ab0925ee9f4d37991e61`
- build artifact:
  `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-m10-usb-eud-diag-004-clear/`
- runner evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T003410Z-bootimg-builtin-native-stage0-m10-usb-eud-diag-004-clear/`
- Android evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T003514Z/`
- bootloader evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260429T003410Z-pre-bootimg-builtin-native-stage0-m10-usb-eud-diag-004-clear-fastboot/`
  and
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260429T003522Z-post-bootimg-builtin-native-stage0-m10-usb-eud-diag-004-clear-fastboot/`
- build inputs: same read-only handoff diagnostic lane as `driver-diag-003`,
  but `eud.ko` was appended to the targeted USB module requests before
  `dwc3-msm.ko`. Dependency expansion produced `142` entries from `134`
  requests; stage0 loaded all `142` modules in one pass.
- runner result: `fastboot boot` succeeded, the runner saw
  `result=android`, Android returned with `sys_boot_completed=1`, slot `_a`,
  verified boot state `orange`, product `FroggerPro`, and the post-bootloader
  capture returned to Android.
- EUD result: stage0 loaded `eud.ko` at module index `129` and the kernel
  immediately logged `88e0000.qcom,msm-eud: ttyEUD0 ... is a EUD UART`. The
  named dependency probe then showed `88e0000.qcom,msm-eud` bound to
  `../../../../bus/platform/drivers/msm-eud`.
- DWC3 result: stage0 loaded `dwc3-msm.ko` at module index `133`. The
  `a600000.ssusb` device bound to `msm-dwc3` during stage0. Before the first
  role-force write, the DWC3 child still did not exist and the poll snapshot
  reported `udc=0`; after writing `device` to the `a600000.ssusb` role switch,
  the kernel logged `DWC3 exited from low power mode`, created
  `/sys/devices/platform/soc/a600000.ssusb/a600000.dwc3`, and exposed
  `/sys/class/udc/a600000.dwc3`.
- USB result: this is the first M10 run with a stage0 UDC. At tick `0`, after
  role force, the snapshot reported
  `event=stage0_usb_control_snapshot tick=0 udc=1 gadgets=0`,
  selected `a600000.dwc3`, and read its state as `not attached`. The later
  poll ticks held `udc=1` through tick `30`. `NATIVE_INIT_STAGE0_USB_CONTROL_BIND`
  was not enabled, so no gadget was created or bound.
- deferred-probe result: `devices_deferred` no longer listed
  `a600000.ssusb`. It still listed `1.gpio-regulator platform: supplier
  c42d000.qcom,spmi:qcom,pm8550vs@3:pinctrl@8800 not ready`, plus the
  unrelated `soc:gpio_key` wait. In this run that fixed-regulator issue did
  not prevent `a600000.ssusb` from binding or `a600000.dwc3` from appearing.
- role/mode result: before role force, `a600000.ssusb` already exposed
  `mode`, `bus_vote`, `orientation`, `speed`, and
  `a600000.ssusb-role-switch`; `mode` and role were both `none`. The
  role-force attempt wrote `device` to the `ssusb` role switch, then wrote
  `peripheral` to `mode` and `1` to `dynamic_disable`. The `bus_vote` write
  failed with `errno=22`, but that was not fatal for UDC creation.
- interpretation: `eud.ko` was the missing stage0 prerequisite for the
  controller path. The M10 frontier has moved from "why is there no UDC?" to
  "can a no-handoff stage0 image bind a small configfs gadget to
  `a600000.dwc3` and give the host a same-boot control endpoint?" The next
  execution step is a no-handoff `NATIVE_INIT_STAGE0_USB_CONTROL_BIND=1`
  image using the EUD-preload module list and a bounded watchdog/reboot exit.

Clear M10 EUD-preload no-handoff gadget-bind result, 2026-04-29 UTC:

- label:
  `bootimg-builtin-native-stage0-m10-usb-eud-bind-005-clear`
- probe tag:
  `builtin-native-stage0-m10-usb-eud-bind-005`
- repo commit:
  `8850610f6b08aff2a9386ba8737dea337cd41e47`
- boot image SHA-256:
  `8b77ea76dd3449c574f64244c5f7b6d74ef9bbce3772f59dac135d2d8504465b`
- replacement kernel SHA-256:
  `eab38c0bbe21a31005fa31f4aef2a0b7d310865efd0622e865b9d20b19e153fa`
- native init SHA-256:
  `860b71cb73d1eb24e01c6b128e6f9a4d75a88aafa510416dabc49e5ab64ca4ad`
- built-in initramfs manifest SHA-256:
  `c97e2cb7cbc5d0d445068f201afe0aeb3be6296ebd25005e419246cb1e08a44c`
- expanded module-list SHA-256:
  `91153f008e076a4b2e59933269cfd04072f6e4ee2ca7ab0925ee9f4d37991e61`
- build artifact:
  `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-m10-usb-eud-bind-005-clear/`
- manual temporary-boot evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T004557Z-bootimg-builtin-native-stage0-m10-usb-eud-bind-005-clear-manual/`
- pre-bootloader evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260429T004505Z-pre-bootimg-builtin-native-stage0-m10-usb-eud-bind-005-clear-manual-fastboot/`
- host-monitor evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T004247Z-bootimg-builtin-native-stage0-m10-usb-eud-bind-005-clear-host-usb-monitor/`
  and
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T004538Z-bootimg-builtin-native-stage0-m10-usb-eud-bind-005-clear-host-serial-monitor/`
- post-return Android evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T004718Z-post-bootimg-builtin-native-stage0-m10-usb-eud-bind-005-clear/`
- build inputs: first no-handoff M10 gadget-bind image. It enabled
  `NATIVE_INIT_STAGE0_POLL_NO_HANDOFF=1`,
  `NATIVE_INIT_STAGE0_DURABLE_EVIDENCE=1`,
  `NATIVE_INIT_STAGE0_PMSG_EVIDENCE=1`, `NATIVE_INIT_STAGE0_PAYLOAD=1`,
  `NATIVE_INIT_STAGE0_STORAGE_PROBE=1`,
  `NATIVE_INIT_STAGE0_CONTROL_PLANE=1`,
  `NATIVE_INIT_STAGE0_USB_CONTROL=1`,
  `NATIVE_INIT_STAGE0_USB_CONTROL_BIND=1`,
  `NATIVE_INIT_STAGE0_USB_ROLE_FORCE=1`, and
  `NATIVE_INIT_STAGE0_USB_DRIVER_DIAG=1`, with the EUD-preload USB module
  list from `eud-diag-004`.
- cmdline/evidence caveat: this image used explicit ramoops parameters, but
  not the known-good stock-layout pmsg tuple from M9. Its cmdline used
  `ramoops.record_size=0x10000`, `ramoops.console_size=0x100000`, and
  `ramoops.pmsg_size=0x100000`, and did not include `ramoops.mem_type=2`.
- runner result: manual `fastboot boot` returned `OKAY`; the manual summary
  recorded `fastboot_boot_result=ok` and `result=fastboot`. After clearing a
  hung host-side `fastboot getvar` process, the phone was reachable over ADB
  again. The post-return evidence showed `sys_boot_completed=1`, slot `_a`,
  verified boot state `orange`, stock fingerprint, stock `kleaf@build-host`
  kernel, and stock Android exposing `/sys/class/udc/a600000.dwc3`.
- host endpoint result: the host serial monitor did not observe a new
  `/dev/cu.*` or `/dev/tty.*` device during the run. The macOS USB monitor
  artifact is too noisy to prove a transient CDC ACM enumeration.
- internal evidence result: no `EXPOSE-STAGE0` or `stage0_*` records from this
  run were recovered through `logcat -L`; stock Android also denied
  `/sys/fs/pstore` reads to the capture script. This run therefore proves that
  the no-handoff EUD gadget-bind image is operationally survivable, but it
  does not prove that configfs gadget bind succeeded or explain why the host
  did not receive a usable control endpoint.
- interpretation: M10 can now safely execute the risky no-handoff gadget-bind
  lane by temporary `fastboot boot`, but the evidence channel regressed. Do
  not vary the USB behavior yet. The next run should repeat the same
  EUD-preload gadget-bind image with the stock-layout M9 pmsg parameters
  (`record_size=0`, `console_size=0x200000`, `pmsg_size=0x200000`,
  `mem_type=2`) and, ideally, `NATIVE_INIT_STAGE0_EXIT_BOOTLOADER=1` so the
  host can anchor the no-handoff exit before rebooting stock Android.

Clear M10 EUD-preload gadget-bind pmsg/bootloader-exit result, 2026-04-29 UTC:

- label:
  `bootimg-builtin-native-stage0-m10-usb-eud-bind-pmsg-006-clear`
- probe tag:
  `builtin-native-stage0-m10-usb-eud-bind-pmsg-006`
- build repo commit:
  `d269033804bcbf6909133cbeada111d521296c00`, `repo_dirty=no`
- remote build worktree:
  `/home/ccheever/expose-build/tmp/expose-worktree-bootimg-builtin-native-stage0-m10-usb-eud-bind-pmsg-006-clear-20260429T005445Z/`
- build artifact:
  `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-m10-usb-eud-bind-pmsg-006-clear/`
- boot image SHA-256:
  `f2969b94d98430a50b1ca65a6c6921ee0d55dc666d7b1357ea80f604a03d5ac6`
- replacement kernel SHA-256:
  `2aec9719c64b27c331d4795d1ccfed536673df8f91e0be7a77b419e0e38cda5d`
- native init SHA-256:
  `a5a82582947b9b4c4d27ca140acb24475d3cd6a4ae128baf25662a6b6e39c016`
- built-in initramfs manifest SHA-256:
  `500c35b20a0d73d4caaf33a93446fa39e799ac04d6c05371717296ffebdfd188`
- expanded module-list SHA-256:
  `91153f008e076a4b2e59933269cfd04072f6e4ee2ca7ab0925ee9f4d37991e61`
- payload tool / rc / manifest SHA-256:
  `6627cc43e6c4a0c025ccfe8d55d470c47c29ab286559a69138bc29e1db695c84`,
  `f5a801b70bf239d37d269d4e4a2863b411f99eb60985fe2e281ba60fc8efdfa2`,
  and
  `05575e80be3a8269c9b0c88505815c6a18aef3125103a44dc7db307400abbb1e`
- build inputs: repeated the EUD-preload gadget-bind image with
  `NATIVE_INIT_STAGE0_POLL_NO_HANDOFF=1`,
  `NATIVE_INIT_STAGE0_EXIT_BOOTLOADER=1`,
  `NATIVE_INIT_STAGE0_DURABLE_EVIDENCE=1`,
  `NATIVE_INIT_STAGE0_PMSG_EVIDENCE=1`, `NATIVE_INIT_STAGE0_PAYLOAD=1`,
  `NATIVE_INIT_STAGE0_STORAGE_PROBE=1`,
  `NATIVE_INIT_STAGE0_CONTROL_PLANE=1`,
  `NATIVE_INIT_STAGE0_USB_CONTROL=1`,
  `NATIVE_INIT_STAGE0_USB_CONTROL_BIND=1`,
  `NATIVE_INIT_STAGE0_USB_ROLE_FORCE=1`, and
  `NATIVE_INIT_STAGE0_USB_DRIVER_DIAG=1`
- boot command-line append:
  `rdinit=/expose-init init=/expose-init expose.probe=builtin-native-stage0-m10-usb-eud-bind-pmsg-006 panic=30 ramoops.mem_address=0xaffbff000 ramoops.mem_size=0x400000 ramoops.record_size=0 ramoops.console_size=0x200000 ramoops.pmsg_size=0x200000 ramoops.ftrace_size=0 ramoops.mem_type=2`
- pre-bootloader evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260429T005813Z-pre-bootimg-builtin-native-stage0-m10-usb-eud-bind-pmsg-006-clear-fastboot/`
- manual temporary-boot evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T005924Z-bootimg-builtin-native-stage0-m10-usb-eud-bind-pmsg-006-clear-manual/`
- host monitor evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T005901Z-bootimg-builtin-native-stage0-m10-usb-eud-bind-pmsg-006-clear-host-usb-monitor/`
- stage0 bootloader-return evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260429T010021Z-post-bootimg-builtin-native-stage0-m10-usb-eud-bind-pmsg-006-clear-stage0-fastboot-return/`
- post-return Android evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T010033Z-post-bootimg-builtin-native-stage0-m10-usb-eud-bind-pmsg-006-clear/`
- temporary boot result: `fastboot boot` sent the `98304 KB` image, returned
  `OKAY`, and exited `0`. The phone disappeared from fastboot at
  `2026-04-29T00:59:38Z` and autonomously returned to bootloader fastboot at
  `2026-04-29T01:00:15Z`; the return state was slot `a`, product
  `FroggerPro`, and `is-userspace: no`.
- stock Android return: after the explicit host `fastboot reboot`, Android
  returned with `sys_boot_completed=1`, slot `_a`, verified boot state
  `orange`, stock fingerprint, and stock `/proc/version`.
- host endpoint result: the serial-device monitor ran from
  `2026-04-29T00:59:01Z` through `2026-04-29T01:02:31Z` and observed no new
  `/dev/cu.*` or `/dev/tty.*` device. The macOS `system_profiler SPUSBDataType`
  snapshots were empty on this host, so this run only strengthens the
  no-serial-endpoint result; it does not prove that no transient non-serial USB
  device enumerated.
- internal evidence result: no `EXPOSE-STAGE0`, probe-tag, or `stage0_*`
  records were recovered after the bootloader round-trip. The post-return
  `logcat -L -b all -d` capture failed with `logcat: Logcat read failure: No
  such file or directory`, `/sys/fs/pstore` was permission-denied to shell, and
  the post-return stock boot showed `/dev/pmsg0` present but no previous-boot
  Expose records available through unprivileged ADB.
- interpretation: the Clear M10 EUD gadget-bind path now has a reliable
  no-handoff loop-breaker: Expose-owned PID 1 can run the USB-control bind
  image, then return the phone to bootloader fastboot without handing off to
  stock `/init`. The same run did not produce a host control endpoint and did
  not make pmsg reliable across a bootloader round-trip. Treat
  `NATIVE_INIT_STAGE0_EXIT_BOOTLOADER=1` as the right safety anchor for further
  risky M10 experiments, but do not depend on pmsg/pstore as the sole
  explanatory channel when the exit path goes through fastboot.

M10 driver read-through notes, 2026-04-29 UTC:

- source tree:
  `/home/ccheever/expose-build/kernel/android-common-6.6-2025-07_r10/`,
  commit `3637f4904cf55eb3e7eccb9d747d754a4e199740`
- `drivers/usb/misc/qcom_eud.c`: the EUD driver does not enable itself at
  probe time. Its `enable` sysfs attribute writes the EUD enable registers and
  then calls `usb_role_switch_set_role(..., USB_ROLE_DEVICE)`. Its VBUS
  interrupt thread flips the same role switch between `DEVICE` and `HOST`.
  Stage0 currently gets the EUD prerequisite by loading `eud.ko` and forcing
  the role switch directly; a future discriminator should also log and, if
  present, write the EUD `enable` attribute so we know whether stock Android
  relies on that path rather than only the generic role-switch path.
- `drivers/usb/gadget/configfs.c`: writing a non-empty name to a gadget's
  `UDC` attribute sets `gadget_driver.udc_name` and calls
  `usb_gadget_register_driver()`. If the write returns success, configfs has
  passed the request into the UDC core; if it fails, the write path returns the
  errno directly. Stage0 already logs `stage0_usb_write` versus
  `stage0_usb_write_failed`, but the bootloader-exit runs lose those logs.
- `drivers/usb/gadget/udc/core.c`: a successful driver registration binds the
  gadget, calls the composite driver's `bind`, starts the UDC, sets
  `allow_connect=true`, and because `udc->vbus` defaults true, immediately
  calls the gadget controller pullup path. Therefore a confirmed successful
  configfs `UDC` write would move the failure search below configfs and into
  DWC3 pullup/link/host enumeration.
- `drivers/usb/gadget/function/f_acm.c`: ACM bind allocates two interface IDs
  and three endpoints (`IN`, `OUT`, `NOTIFY`) through `usb_ep_autoconfig`.
  Endpoint autoconfig failure reports `can't bind, err -19` through kernel
  logs. Without a surviving stage0 log channel, the current host-side
  no-endpoint observation cannot distinguish "ACM endpoint allocation failed"
  from "ACM bound but DWC3/Type-C never enumerated on the host."
- `drivers/usb/dwc3/gadget.c`: the DWC3 pullup path runs
  `pm_runtime_get_sync()`, `dwc3_gadget_soft_connect()`, a DWC3 core soft
  reset, event-buffer setup, gadget start, and finally sets `DCTL.RUN_STOP`.
  The current stage0 probe samples `/sys/class/udc/.../state` before bind, but
  should sample it again after the `UDC` write and after each console tick,
  together with `/config/usb_gadget/expose/UDC`, `/sys/class/tty/ttyGS0/dev`,
  and any DWC3 debugfs state that is readable.
- `drivers/soc/qcom/pmic_glink.c` and
  `drivers/soc/qcom/pmic_glink_altmode.c`: `pmic_glink` creates the UCSI and
  altmode auxiliary devices; the altmode worker drives Type-C switch, mux, and
  retimer state. M10 role-force logs should expand from `/sys/class/usb_role`
  and `a600000.ssusb` into `/sys/class/typec`, auxiliary `pmic_glink.*`
  devices, mux/retimer links, and their driver bindings.
- next instrumentation before another blind bind run: persist or externally
  observe the bind result. The narrowest code-side improvement is to record a
  compact post-bind summary after the `UDC` write: write errno, selected UDC,
  UDC state, configfs `UDC`, ttyGS0 sysfs presence, and role/mux state into a
  channel that survives bootloader-exit. The narrowest host-side improvement is
  to replace the empty `system_profiler` monitor with `ioreg` snapshots so
  non-serial USB enumeration is visible.

M10 host-side USB monitor improvement, 2026-04-29 UTC:

- added `scripts/monitor-macos-usb-enumeration.sh` for the next Clear M10
  gadget-bind run. The monitor captures initial/final serial-device lists,
  `system_profiler SPUSBDataType`, and three `ioreg` views (`IOUSB`,
  `IOUSBHost`, and focused `IOUSBHostDevice`), then stores full snapshots
  whenever any host-visible USB tree changes during the probe window. Hashing
  ignores volatile `IOKitDiagnostics` and USB controller statistics so idle
  hosts do not produce a snapshot every poll.
- this does not replace the need for a surviving stage0 post-bind summary, but
  it fixes the immediate host-side evidence gap from the previous run: a
  transient non-serial USB enumeration event should now produce a retained
  `change-events.tsv` row and matching `ioreg` snapshot bundle even if no
  `/dev/cu.*` or `/dev/tty.*` device appears.

Clear M10 EUD-preload gadget-bind pmsg and host-enumeration results,
2026-04-29 UTC:

- `bootimg-builtin-native-stage0-m10-usb-eud-bind-008-clear-usbpmsg`
  built from `dddc0f4ac4fa4f4b746061d13d117319112fe4ff`,
  `repo_dirty=no`, boot image SHA-256
  `c97127a635a63b3963dcfa1da08b06e96345d02b0512a3ceee4e74706c77db4d`.
  It added compact pmsg markers around the USB role force, configfs mount,
  UDC selection, gadget bind, and `ttyGS0` writes.
- `008` result: runner status `0`, `result=android`; Android returned with
  `sys_boot_completed=1`, slot `_a`, verified boot state `orange`, and stock
  `/proc/version`. Pmsg showed `usb_configfs result=ok`,
  `usb_snapshot tick=0 udc=1`, and `usb_bind result=setup_fail failures=1`.
  Host serial monitoring observed no new `/dev/cu.*` or `/dev/tty.*` device.
- `bootimg-builtin-native-stage0-m10-usb-eud-bind-009-clear-setupstep`
  built from `706ddef7c6ed7469537dfac768ca47cee7ef7db3`,
  `repo_dirty=no`, boot image SHA-256
  `b756a76a73cdd17c009c75c6d74ad56f4e29d3b47adba90b158028305c8cbcf9`.
  It preserved the `008` behavior and added per-step pmsg markers for gadget
  setup failures.
- `009` result: runner status `0`, `result=android`; Android returned healthy.
  Pmsg identified the setup failure as
  `event=usb_setup step=link errno=2`, followed by
  `event=usb_bind result=setup_fail failures=1`. That means the ACM function
  directory existed, but the configfs symlink target string was wrong for
  stage0's process context.
- `bootimg-builtin-native-stage0-m10-usb-eud-bind-010-clear-abslink`
  built from `500d9780ee874deeb48f52010e840153eef93cf0`,
  `repo_dirty=no`, boot image SHA-256
  `e7742467e757ba930ed17f6e5257b184b92571c09b22f5160443a406a6312f94`.
  It changed the ACM function symlink target from the relative
  `../../functions/acm.usb0` to absolute
  `/config/usb_gadget/expose/functions/acm.usb0`.
- `010` evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T013654Z-bootimg-builtin-native-stage0-m10-usb-eud-bind-010-clear-abslink-host-usb-monitor/`,
  post-probe Android evidence
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T013901Z/`,
  and post-probe bootloader evidence
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260429T013909Z-post-bootimg-builtin-native-stage0-m10-usb-eud-bind-010-clear-abslink-fastboot/`.
- `010` result: runner status `0`, `result=android`; Android returned healthy,
  slot `_a`, stock `/proc/version`, and `/sys/class/udc/a600000.dwc3`.
  Pmsg showed `usb_bind result=ok udc=a600000.dwc3`, followed by repeated
  `usb_tty_write ... errno=11` records, meaning the gadget was bound but no
  host-side ACM endpoint was opened.
- host enumeration result: macOS `ioreg` snapshots retained `65` observations of
  `Expose Stage0 Console@01100000` with `USB Vendor Name` `Expose OS`, serial
  `expose-stage0-clear`, `idVendor = 7531` (`0x1d6b`), `idProduct = 260`
  (`0x0104`), and `UsbEnumerationState = 2`. The host still did not create a
  new `/dev/cu.*` or `/dev/tty.*` serial node; the device appeared as
  `!registered, !matched`.
- interpretation: the M10 same-boot USB frontier has moved from "can stage0
  create a UDC?" past "can stage0 bind a configfs gadget?" to "which USB
  function/descriptor produces a host-usable interface on our current host?"
  For a Linux host, the existing ACM gadget is now a strong candidate for a
  `/dev/ttyACM*` control channel. For the Mac host, the next faster options are
  either try ECM/NCM/HID configfs functions or adjust ACM descriptors/IDs until
  macOS binds a driver.

Clear M10 EUD-preload NCM gadget-bind result, 2026-04-29 UTC:

- `bootimg-builtin-native-stage0-m10-usb-ncm-011-clear` built from
  `6975aa2cd269611893472228e847153286fd6d08`, `repo_dirty=no`, boot image
  SHA-256 `caea6fae8596eeaaae4e9b8daf1d760d62ca5fcba46ae7a8255836dded03d2d5`.
  The source change added `NATIVE_INIT_STAGE0_USB_GADGET_NCM=1`, which keeps
  the same no-handoff M10 bind path but swaps the configfs function from
  `acm.usb0` to `ncm.usb0` and records network snapshots instead of `ttyGS0`
  writes.
- build/run inputs matched the successful `010` Clear ACM bind path:
  EUD-preload vendor modules, expanded dependency list, stock-layout pmsg
  ramoops parameters, `NATIVE_INIT_STAGE0_USB_CONTROL=1`,
  `NATIVE_INIT_STAGE0_USB_CONTROL_BIND=1`,
  `NATIVE_INIT_STAGE0_USB_GADGET_NCM=1`,
  `NATIVE_INIT_STAGE0_USB_ROLE_FORCE=1`,
  `NATIVE_INIT_STAGE0_USB_DRIVER_DIAG=1`,
  `NATIVE_INIT_STAGE0_NO_HANDOFF_PANIC_EXIT=1`, and a 30-second dwell.
- evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T020051Z-bootimg-builtin-native-stage0-m10-usb-ncm-011-clear/`,
  post-probe Android evidence
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T020259Z/`,
  host USB monitor
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T015948Z-bootimg-builtin-native-stage0-m10-usb-ncm-011-clear-host-usb-monitor/`,
  host network monitor
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T020040Z-bootimg-builtin-native-stage0-m10-usb-ncm-011-clear-host-net-monitor/`,
  and post-probe bootloader evidence
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260429T020306Z-post-bootimg-builtin-native-stage0-m10-usb-ncm-011-clear-fastboot/`.
- device result: runner status `0`, `result=android`; Android returned healthy
  with serial `00339362A001843`, slot `_a`, verified boot state `orange`, and
  `sys.boot_completed=1`. The post-capture bootloader drill also reported
  `unlocked=yes`, `current_slot=a`, and the device then returned to Android
  ADB.
- pmsg result: `logcat -L` recovered `usb_bind result=ok
  udc=a600000.dwc3 function=ncm.usb0` followed by `usb_ncm_tick` records at
  ticks `0`, `5`, `10`, `15`, `20`, and `25`, each with `net=14`.
- host USB result: macOS retained a snapshot of
  `Expose Stage0 NCM@01100000` with `USB Vendor Name` `Expose OS`, serial
  `expose-stage0-clear`, `idVendor = 7531` (`0x1d6b`), `idProduct = 261`
  (`0x0105`), `USB Product Name` `Expose Stage0 NCM`, and
  `UsbEnumerationState = 2`. Like ACM, it remained `!registered, !matched`.
- host network result: the network monitor changed during the run, but
  `ifconfig -l` did not gain a new interface when the Expose NCM device was
  visible; the interface list was unchanged between initial, NCM-visible, and
  final snapshots. Existing `anpi*` / `en*` NCM-private interfaces were already
  present before the probe and are not evidence of an Expose link.
- interpretation: NCM confirms that the configfs gadget function can be swapped
  and bound under stage0, but macOS still stops at a device-level USB match.
  The next same-host M10 attempt should either try a different function macOS is
  more likely to claim (`ecm.usb0` or HID), or change descriptors/vendor IDs
  and capture interface-level `ioreg` state to learn why macOS does not set a
  usable configuration.

Pink M10 EUD-preload no-handoff USB-control result, 2026-04-29 UTC:

- target unit: Pink / Unit 1, serial `003163628001520`, Windows host
  `DESKTOP-L4B2E3H` / `100.85.26.90`
- label:
  `bootimg-builtin-native-stage0-m10-usb-eud-bind-007-pink`
- probe tag:
  `builtin-native-stage0-m10-usb-eud-bind-007-pink`
- build repo commit:
  `706ddef7c6ed7469537dfac768ca47cee7ef7db3`, `repo_dirty=no`
- Linux build worktree:
  `/home/ccheever/expose-build/worktrees/expose-pink-m10-eud-bind-007-20260429T012624Z`
- Linux build artifact:
  `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-m10-usb-eud-bind-007-pink/`
- Mac build artifact copy:
  `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-m10-usb-eud-bind-007-pink/`
- Windows inbox:
  `C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-builtin-native-stage0-m10-usb-eud-bind-007-pink\`
- stock `boot_a` input / restore image SHA-256:
  `ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87`
- boot image SHA-256:
  `278dc206b851a6e1cd03b76752dd15e96b425f99a3356ae9650a571040aa6891`
- replacement kernel SHA-256:
  `ccd9d5a346c841adb0b5c70a3917b6849b23f6889ed0bfbbcb57b6a861fec4f0`
- built-in initramfs manifest SHA-256:
  `bab615e7eeb66a8d50721c8021a7c565b27cbc5c942bbc2dbcf4a2ce9dd826ee`
- builder inputs: `NATIVE_INIT_STAGE0_POLL_NO_HANDOFF=1`,
  `NATIVE_INIT_STAGE0_EXIT_BOOTLOADER=1`,
  `NATIVE_INIT_STAGE0_DURABLE_EVIDENCE=1`,
  `NATIVE_INIT_STAGE0_PMSG_EVIDENCE=1`, `NATIVE_INIT_STAGE0_PAYLOAD=1`,
  `NATIVE_INIT_STAGE0_EXPLICIT_DEV=1`,
  `NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES=1`,
  `NATIVE_INIT_STAGE0_INSPECT_BY_NAME=1`,
  `NATIVE_INIT_STAGE0_STORAGE_PROBE=1`,
  `NATIVE_INIT_STAGE0_CONTROL_PLANE=1`,
  `NATIVE_INIT_STAGE0_USB_CONTROL=1`,
  `NATIVE_INIT_STAGE0_USB_CONTROL_BIND=1`,
  `NATIVE_INIT_STAGE0_USB_ROLE_FORCE=1`,
  `NATIVE_INIT_STAGE0_USB_DRIVER_DIAG=1`,
  `VENDOR_MODULE_EXPAND_DEPS=1`, `STAGE0_MODULE_LOAD_PASSES=1`,
  `STAGE0_CONTROL_SECONDS=30`, `STAGE0_DWELL_SECONDS=90`,
  `STAGE0_USB_ROLE_FORCE_INTERVAL=5`, `MAKE_JOBS=24`, and
  `KBUILD_BUILD_HOST=expose-pink-m10-usb-007`
- EUD-preload module requests were appended before dependency expansion:
  `qti_pmic_glink.ko`, `ucsi_qti_glink.ko`, `eud.ko`, `dwc3-msm.ko`,
  `phy-msm-m31-eusb2.ko`, `phy-msm-snps-eusb2.ko`,
  `phy-msm-ssusb-qmp.ko`, `repeater-qti-pmic-eusb2.ko`,
  `fsa4480-i2c.ko`, `altmode-glink.ko`, `usb_f_gsi.ko`,
  `usb_f_cdev.ko`, and `usb_f_qdss.ko`; the expanded vendor module list grew
  from `134` to `142` entries
- boot command-line append:
  `rdinit=/expose-init init=/expose-init expose.probe=builtin-native-stage0-m10-usb-eud-bind-007-pink panic=30 ramoops.mem_address=0xaffbff000 ramoops.mem_size=0x400000 ramoops.record_size=0 ramoops.console_size=0x200000 ramoops.pmsg_size=0x200000 ramoops.ftrace_size=0 ramoops.mem_type=2`
- temporary `fastboot boot` Windows evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-fastboot-boot-probes/20260429T013445Z-bootimg-builtin-native-stage0-m10-usb-eud-bind-007-pink-windows/`
- temporary host USB monitor evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-fastboot-boot-probes/20260429T013437Z-bootimg-builtin-native-stage0-m10-usb-eud-bind-007-pink-host-usb-monitor/`
- temporary result: Windows `fastboot boot` sent the `98304 KB` image,
  reported `Booting OKAY`, and returned to bootloader fastboot with
  `post_fastboot_ok=True`; the runner then rebooted stock Android, which
  returned with `sys.boot_completed=1`, slot `_a`, and stock
  `/proc/version` `kleaf@build-host`
- persistent `boot_a` Windows evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-persistent-boot-drills/20260429T014021Z-bootimg-builtin-native-stage0-m10-usb-eud-bind-007-pink-windows/`
- persistent host USB monitor evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-persistent-boot-drills/20260429T014012Z-bootimg-builtin-native-stage0-m10-usb-eud-bind-007-pink-persistent-host-usb-monitor/`
- persistent result: Windows `fastboot flash boot_a` wrote the no-handoff M10
  image, the phone autonomously returned to bootloader fastboot with
  `probe_fastboot_ok=True`, the runner restored the stock `boot_a` image with
  `restore_boot_ok=True`, and stock Android returned with `sys.boot_completed=1`,
  slot `_a`, and stock `/proc/version` `kleaf@build-host`
- host endpoint result: both Windows USB/PnP monitor windows observed only the
  normal `Android ADB Interface` (`USB\VID_18D1&PID_4E11`) and
  `Android Bootloader Interface` (`USB\VID_18D1&PID_D00D`) for this serial.
  No COM, CDC/ACM, RNDIS, Gadget, Qualcomm/EUD, or other host-visible control
  endpoint was retained.
- internal evidence result: post-return stock Android did not expose previous
  no-handoff `EXPOSE` pmsg/logcat records. `post-reboot-last-expose-markers`
  and `post-restore-last-expose-markers` were empty, so the positive evidence
  is the bootloader-return and stock-restore transcript, not durable stage0
  logs.
- evidence archive: Windows evidence was copied back through
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-evidence-zips/pink-m10-eud-bind-007-evidence.zip`,
  SHA-256
  `ddc8bc0f80b242a2b92292e2bde736520a724e3ecef896165f16de43873da1c6`
- interpretation: the pink primary unit now matches the Clear M10
  bootloader-exit safety boundary for both temporary and persistent installed
  `boot_a` execution. The EUD-preload USB-control/gadget-bind code path is
  operationally survivable on the Windows bench, but the pink run did not
  produce a usable or even host-visible Windows endpoint. The fastest next M10
  work should either switch the same EUD-preload bind image to a Linux host,
  where ACM is likely to become `/dev/ttyACM*`, or change the configfs
  function/descriptors toward a host driver Windows or macOS will actually
  bind.

Clear M10 EUD-preload gadget-bind serial console results, 2026-04-29 UTC:

- `bootimg-builtin-native-stage0-m10-usb-eud-bind-011-clear-ioreg`
  built from `acf2dfa12723598bea286a7fd21165e10c21e8e0`,
  `repo_dirty=no`, boot image SHA-256
  `fc0bba27a0fc14400da0447dbc3043dbb52b5356025b6424e92efb5df5fd2763`.
  It repeated the `010` absolute-function-link image from current `main`
  with stock-layout pmsg parameters, `STAGE0_CONTROL_SECONDS=8`, and
  `STAGE0_DWELL_SECONDS=30`.
- evidence: pre-probe bootloader state
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260429T014108Z-pre-bootimg-builtin-native-stage0-m10-usb-eud-bind-011-clear-ioreg-fastboot/`,
  host monitor
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T014129Z-bootimg-builtin-native-stage0-m10-usb-eud-bind-011-clear-ioreg-host-usb-ioreg-monitor/`,
  manual boot/serial evidence
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T014150Z-bootimg-builtin-native-stage0-m10-usb-eud-bind-011-clear-ioreg-manual/`,
  post-probe bootloader state
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260429T014600Z-post-bootimg-builtin-native-stage0-m10-usb-eud-bind-011-clear-ioreg-fastboot/`,
  and post-return Android evidence
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T014617Z-post-bootimg-builtin-native-stage0-m10-usb-eud-bind-011-clear-ioreg/`.
- `011` boot result: `fastboot boot` returned `0`; the device left fastboot,
  the runner timed out with `result=unknown`, fastboot later reappeared, and a
  manual reboot returned stock Android. Post-return Android evidence showed
  `sys_boot_completed=1`, slot `_a`, verified boot state `orange`, bootloader
  `00324-PAKALA-1`, and stock Nothing `FroggerPro` fingerprint.
- `011` host USB result: the macOS monitor saw `/dev/cu.usbmodem1101` plus
  `/dev/tty.usbmodem1101` appear. `ioreg` retained
  `Expose Stage0 Console@01100000`, `USB Vendor Name` `Expose OS`,
  `idVendor = 7531` (`0x1d6b`), `idProduct = 260` (`0x0104`),
  `AppleUSBACMControl`, `AppleUSBACMData`, and an `IOSerialBSDClient` with
  `IOCalloutDevice=/dev/cu.usbmodem1101`. This supersedes the earlier `010`
  Mac-host descriptor-mismatch concern.
- `012` reran the same boot image while
  `scripts/monitor-macos-usb-serial-console.sh` opened the callout device.
  Evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T015047Z-bootimg-builtin-native-stage0-m10-usb-eud-bind-012-clear-serial-open-host-serial-console/`,
  host USB monitor
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T015052Z-bootimg-builtin-native-stage0-m10-usb-eud-bind-012-clear-serial-open-host-usb-ioreg-monitor/`,
  runner
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T015059Z-bootimg-builtin-native-stage0-m10-usb-eud-bind-012-clear-serial-open/`,
  post-fastboot state
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260429T015201Z-post-bootimg-builtin-native-stage0-m10-usb-eud-bind-012-clear-serial-open-fastboot/`,
  and final Android evidence
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T015235Z-post-final-bootimg-builtin-native-stage0-m10-usb-eud-bind-012-clear-serial-open/`.
- `012` serial result: the host captured `1521` bytes, exactly stage0 prompts
  from tick `1` through tick `30`:
  `EXPOSE stage0 tick=N command=status|reboot|panic`. Host-side writes of
  `status` and `reboot` both returned success, but stage0 continued printing
  through tick `30` and returned to bootloader fastboot. This proves the
  stage0-to-host data path but does not prove host-to-stage0 command delivery.
- `013` changed only the macOS serial monitor to keep one bidirectional fd
  open for both the reader and writer, then sent `reboot` five seconds after
  opening. Evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T015716Z-bootimg-builtin-native-stage0-m10-usb-eud-bind-013-clear-bidir-reboot-host-serial-console/`,
  host USB monitor
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T015722Z-bootimg-builtin-native-stage0-m10-usb-eud-bind-013-clear-bidir-reboot-host-usb-ioreg-monitor/`,
  runner
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T015729Z-bootimg-builtin-native-stage0-m10-usb-eud-bind-013-clear-bidir-reboot/`,
  post-fastboot state
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260429T015831Z-post-bootimg-builtin-native-stage0-m10-usb-eud-bind-013-clear-bidir-reboot-fastboot/`,
  and final Android evidence
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T015847Z-post-final-bootimg-builtin-native-stage0-m10-usb-eud-bind-013-clear-bidir-reboot/`.
- `013` result: the serial monitor again captured `1521` bytes, ticks `1`
  through `30`, and the phone returned to bootloader fastboot before manual
  reboot to stock Android. Final Android evidence showed `sys_boot_completed=1`,
  slot `_a`, verified boot state `orange`, bootloader `00324-PAKALA-1`, and the
  stock Nothing `FroggerPro` fingerprint.
- `014` changed stage0's ACM side to keep `/dev/ttyGS0` open, set raw
  nonblocking termios, drain the tty before and after each prompt write, and
  ACK recognized commands. The image was
  `bootimg-builtin-native-stage0-m10-usb-eud-bind-014-clear-persistent-tty`,
  built from `f2cf512aaf70371eeb59a8ba6419828a5b14a4fd` with
  `repo_dirty=yes` for the local persistent-tty patch, boot image SHA-256
  `da3a997fc53203cd1a167c3e86ac7e0e91387e3cb6e3233d9097f34d36c729c9`,
  replacement kernel SHA-256
  `2c9a23083037a7943b426cf9de045267b20a59f4d48b20f1c6d74cd055a4cc70`,
  and built-in initramfs manifest SHA-256
  `51027fcf69e695649be4a068365d5569ac36874ba3a291df1d7fa483c64f9b78`.
  The build kept the EUD-preload module list from the successful ACM bind path
  and used `STAGE0_CONTROL_SECONDS=8`, `STAGE0_DWELL_SECONDS=30`,
  `STAGE0_MODULE_LOAD_PASSES=1`, and `KBUILD_BUILD_HOST=expose-m10-acm-014`.
- `014` evidence: host serial monitor
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T022810Z-bootimg-builtin-native-stage0-m10-usb-eud-bind-014-clear-persistent-tty-rerun-host-serial-console/`,
  host USB monitor
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T022810Z-bootimg-builtin-native-stage0-m10-usb-eud-bind-014-clear-persistent-tty-rerun-host-usb-ioreg-monitor/`,
  manual boot transcript
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T022831Z-bootimg-builtin-native-stage0-m10-usb-eud-bind-014-clear-persistent-tty-rerun-manual/`,
  and post-return Android evidence
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T023008Z/`.
- `014` host result: the serial monitor opened `/dev/cu.usbmodem1101`, wrote
  `status` successfully, captured `EXPOSE ack command=status tick=3`, wrote
  `reboot` successfully, captured `EXPOSE ack command=reboot tick=11`, and then
  observed the endpoint disappear as the command rebooted the phone. The monitor
  recorded `serial_read_bytes=558` and `result=interrupted`; in this run that
  interruption is expected command-induced disconnect, not a setup failure.
- `014` USB and return result: the host USB monitor retained
  `Expose Stage0 Console@01100000`, `USB Vendor Name` `Expose OS`,
  `idVendor = 7531` (`0x1d6b`), `idProduct = 260` (`0x0104`),
  `AppleUSBACMControl`, `AppleUSBACMData`, and an `IOSerialBSDClient` with
  `IOCalloutDevice=/dev/cu.usbmodem1101`. The manual boot transcript showed
  `fastboot boot` sent `98304 KB`, returned `Booting OKAY`, left fastboot, and
  later returned stock Android. Post-return Android evidence showed serial
  `00339362A001843`, `sys_boot_completed=1`, slot `_a`, verified boot state
  `orange`, bootloader `00324-PAKALA-1`, and the stock Nothing `FroggerPro`
  fingerprint.
- `014` pmsg result: recovered logcat records included
  `event=usb_bind result=ok udc=a600000.dwc3 function=acm.usb0`,
  `event=usb_tty_open result=ok tick=0`,
  `event=usb_tty_read tick=3 phase=prewrite bytes=7`,
  `event=usb_tty_command tick=3 command=status`, and
  `event=usb_tty_command tick=11 command=reboot`. The ACK pmsg entries carried
  stale nonzero `errno` values after successful writes; the host transcript is
  the authoritative ACK evidence for this run, and the source now only reports
  `errno` on failed ACM/HID reads and writes.
- setup caveat: two wrapper attempts failed before boot while collecting the
  pre-probe ADB product value, and one manual run started the host monitors too
  early so they expired before `fastboot boot`. Those are setup failures; the
  `20260429T022810Z` monitor plus `20260429T022831Z` manual boot are the clean
  `014` result.
- `015` repeated the persistent-tty ACM command path from a committed clean
  tree: `bootimg-builtin-native-stage0-m10-usb-eud-bind-015-clear-persistent-tty`
  built from `ff0d9afb27d3b1fe3becfff2e744b14f39432fbc` with `repo_dirty=no`,
  boot image SHA-256
  `6efcfb32e6012c88ceddf3bd500f67cccebea58677e20f0c779ac14b6e31f630`,
  replacement kernel SHA-256
  `7efe356474cff925861d426c96f9d45988c53253351e4284ebca287907b5d97e`,
  built-in initramfs manifest SHA-256
  `6e95d683b192f91bdd0765cd7b520a6b58b41c41ef1ece6b289695cebbc5e129`,
  and `KBUILD_BUILD_HOST=expose-m10-acm-015`. It kept the full pmsg/ramoops
  boot cmdline and the EUD-preload module list.
- `015` evidence: artifact
  `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-m10-usb-eud-bind-015-clear-persistent-tty/`,
  host serial monitor
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T023027Z-bootimg-builtin-native-stage0-m10-usb-eud-bind-015-clear-persistent-tty-host-serial-console/`,
  host USB monitor
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T023032Z-bootimg-builtin-native-stage0-m10-usb-eud-bind-015-clear-persistent-tty-host-usb-ioreg-monitor/`,
  runner
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T023041Z-bootimg-builtin-native-stage0-m10-usb-eud-bind-015-clear-persistent-tty/`,
  post-probe Android evidence
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T023140Z/`,
  post-bootloader state
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260429T023147Z-post-bootimg-builtin-native-stage0-m10-usb-eud-bind-015-clear-persistent-tty-fastboot/`,
  and final explicit Android evidence
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T023548Z-post-final-bootimg-builtin-native-stage0-m10-usb-eud-bind-015-clear-persistent-tty/`.
- `015` result: the serial monitor opened `/dev/cu.usbmodem1101`, wrote
  `status`, captured `EXPOSE ack command=status tick=2`, wrote `reboot`,
  captured `EXPOSE ack command=reboot tick=7`, and then saw the expected
  command-induced disconnect. The runner recorded `fastboot boot` `OKAY`,
  `saw_fastboot_handoff=yes`, and `result=android`; final Android evidence
  showed `sys_boot_completed=1`, slot `_a`, verified boot state `orange`,
  bootloader `00324-PAKALA-1`, and the stock Nothing `FroggerPro` fingerprint.
- `015` pmsg result: post-probe `logcat -L` preserved
  `event=stage0_enter mode=poll_no_handoff tag=builtin-native-stage0-m10-usb-eud-bind-015`,
  `event=usb_tty_command tick=2 command=status`, and
  `event=usb_tty_ack tick=2 command=status result=33 errno=22`. The
  command-induced reboot happened quickly enough that the host serial transcript
  is the authoritative evidence for the later `reboot` ACK.
- interpretation: M10 now has an operational same-boot ACM control channel on
  Clear/macOS. The next useful work is protocol and tooling hardening: explicit
  command framing, structured `status` payloads, host-monitor success semantics
  for command-induced disconnects, and only then more capable same-boot actions.

Clear M10 HID command gadget result, 2026-04-29 UTC:

- `bootimg-builtin-native-stage0-m10-usb-hid-command-014-clear` built from
  `cde6ffcdf19fa266efb1802340853ef2abef9572` with `repo_dirty=no`, boot image
  SHA-256 `d2ed893182528f7520c08a20aa5a6d86ff680d5e478191136c1b887f6530567c`,
  replacement kernel SHA-256
  `c07758b789b0bb4bf0d431330dd6224ab12b9bbc270d68177a1fbc356fffba26`,
  native init SHA-256
  `adf2bd94b6e48baadd734f5cb0094a708fc3eadf03d46d2eb995eef411f3374d`,
  and built-in initramfs manifest SHA-256
  `8a9a49f3e4c02128e1d70f8f595695ed72e4305eb3473caa0df4e1762d9a75a3`.
  The source change added a vendor-defined HID command path, cached
  `/dev/hidg0`, framed 64-byte `EXPO` reports, and a macOS IOHID host monitor
  at `scripts/monitor-macos-usb-hid-control.sh`.
- build/run inputs matched the successful EUD-preload USB path and enabled
  `NATIVE_INIT_STAGE0_USB_GADGET_HID=1` instead of ACM/NCM, with
  `NATIVE_INIT_STAGE0_USB_CONTROL_BIND=1`,
  `NATIVE_INIT_STAGE0_USB_ROLE_FORCE=1`,
  `NATIVE_INIT_STAGE0_USB_DRIVER_DIAG=1`, stock-layout pmsg ramoops parameters,
  `STAGE0_DWELL_SECONDS=30`, and the expanded 142-entry vendor USB module
  list.
- evidence: artifact
  `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-m10-usb-hid-command-014-clear/`,
  host HID control monitor
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T025059Z-bootimg-builtin-native-stage0-m10-usb-hid-command-014-clear-host-hid-control/`,
  host USB monitor
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T025059Z-bootimg-builtin-native-stage0-m10-usb-hid-command-014-clear-host-usb-monitor/`,
  runner
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T025108Z-bootimg-builtin-native-stage0-m10-usb-hid-command-014-clear/`,
  post-probe Android evidence
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T025206Z-bootimg-builtin-native-stage0-m10-usb-hid-command-014-clear/`,
  and post-probe bootloader state
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260429T025213Z-post-bootimg-builtin-native-stage0-m10-usb-hid-command-014-clear-fastboot/`.
- host USB result: macOS matched `Expose Stage0 HID@01100000` as a HID
  interface, with `USB Vendor Name` `Expose OS`, serial
  `expose-stage0-clear`, `idVendor = 7531` (`0x1d6b`), `idProduct = 262`
  (`0x0106`), `AppleUserUSBHostHIDDevice`, `IOHIDInterface`,
  `MaxInputReportSize = 64`, `MaxOutputReportSize = 64`, and the vendor-defined
  report descriptor `0600ff...b102c0`.
- command result: the host IOHID monitor sent a `status` output report at
  `2026-04-29T02:51:36Z`; stage0 replied with a 64-byte `ack status` input
  report. The monitor then sent `reboot` at `2026-04-29T02:51:41Z`; stage0
  replied with `ack reboot`, disconnected as expected, and the runner recorded
  `result=android`. The host monitor summary reported
  `input_report_count=3`, `send_report_count=2`, and `input_report_bytes=192`.
- return result: post-probe Android evidence showed serial `00339362A001843`,
  `sys_boot_completed=1`, slot `_a`, verified boot state `orange`, bootloader
  `00324-PAKALA-1`, and the stock Nothing `FroggerPro` fingerprint. The
  post-capture bootloader drill still reported `unlocked=yes` and
  `current_slot=a`.
- pmsg caveat: the fast command reboot only preserved the earliest sparse
  stage0 markers in `logcat -L`; the HID host transcript is the authoritative
  command/ACK evidence for this run.
- interpretation: HID gives M10 a second operational same-boot control path on
  Clear/macOS, this time with explicit binary framing rather than tty line
  discipline. ACM remains the simplest human/debug channel; HID is a better
  candidate for a structured host agent and for hosts where serial binding is
  unreliable.

Clear M10 NCM gadget result, 2026-04-29 UTC:

- `bootimg-builtin-native-stage0-m10-usb-ncm-011-clear` built from
  `6975aa2cd269611893472228e847153286fd6d08`, `repo_dirty=no`, boot image
  SHA-256 `caea6fae8596eeaaae4e9b8daf1d760d62ca5fcba46ae7a8255836dded03d2d5`,
  replacement kernel SHA-256
  `13c57102fdf0c51231f0c734a55566464182a7bcce6fc668ff2259f5b256c577`,
  and builtin initramfs manifest SHA-256
  `0855ace557b8e4bcdbe1b72a8121489eadf12ccdefff88901ff12330e839a21f`.
- evidence: runner
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T020051Z-bootimg-builtin-native-stage0-m10-usb-ncm-011-clear/`,
  host network monitor
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T020040Z-bootimg-builtin-native-stage0-m10-usb-ncm-011-clear-host-net-monitor/`,
  post-probe Android evidence
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T020259Z/`,
  post-bootloader state
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260429T020306Z-post-bootimg-builtin-native-stage0-m10-usb-ncm-011-clear-fastboot/`,
  and final Android evidence
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T020341Z-post-final-bootimg-builtin-native-stage0-m10-usb-ncm-011-clear/`.
- boot result: `fastboot boot` returned `0`, the runner saw Android return,
  and final Android evidence showed `sys_boot_completed=1`, slot `_a`, verified
  boot state `orange`, bootloader `00324-PAKALA-1`, and the stock Nothing
  `FroggerPro` fingerprint.
- host result: the monitor captured `Expose Stage0 NCM@01100000` with
  `USB Vendor Name` `Expose OS`, `idVendor = 7531` (`0x1d6b`), and
  `idProduct = 261` (`0x0105`), but the device was `!registered, !matched`.
  macOS did not create a usable stage0 network interface from this gadget. The
  later `AppleUSBDeviceNCMPrivateEthernetInterface` / `anpi*` observations were
  associated with the stock Android `18d1:4e11` return, not the Expose stage0
  NCM gadget.
- interpretation: ACM is currently the better macOS same-boot channel. NCM may
  still be useful after descriptor tuning, but this first NCM image did not
  advance beyond host-visible, unmatched USB enumeration.

Silver M10 role-force handoff result, 2026-04-28:

- label:
  `bootimg-builtin-native-stage0-m10-usb-role-force-001-silver`
- probe tag:
  `builtin-native-stage0-m10-usb-role-force-001`
- repo commit:
  `01bccf6357d02467f4554c6b5591772726112e15`
- boot image SHA-256:
  `8a761cf715e15d240451fe979173c8e6f1903ed54b06fa30bed0274780f677ce`
- native init SHA-256:
  `e87643baf35565ae10b655201a8633f533f8e83e7f2d9a39fa8cff741611b730`
- replacement kernel SHA-256:
  `3378d2c1cc0b6f640e61c5b432cc4476a3d5370be461a7e230a17563e5de9f8d`
- built-in initramfs manifest SHA-256:
  `0fd93102611448f5e9c9bcd749aea48573c7cbd9f46c810f9a936e53e18af1a1`
- build artifact:
  `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-m10-usb-role-force-001-silver/`
- runner evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T233039Z-bootimg-builtin-native-stage0-m10-usb-role-force-001-silver/`
- Android evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260428T233136Z/`
- bootloader evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T233039Z-pre-bootimg-builtin-native-stage0-m10-usb-role-force-001-silver-fastboot/`
  and
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260428T233141Z-post-bootimg-builtin-native-stage0-m10-usb-role-force-001-silver-fastboot/`
- runner result: `android`; post-return Android evidence recorded
  `sys_boot_completed=1`, slot `_a`, verified boot state `orange`,
  bootloader `00324-PAKALA-1`, and stock `/proc/version` `kleaf@build-host`
- build inputs: `NATIVE_INIT_STAGE0_POLL_HANDOFF=1`,
  `NATIVE_INIT_STAGE0_EXPLICIT_DEV=1`,
  `NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES=1`,
  `NATIVE_INIT_STAGE0_USB_CONTROL=1`,
  `NATIVE_INIT_STAGE0_USB_ROLE_FORCE=1`,
  `VENDOR_MODULE_EXPAND_DEPS=1`, `STAGE0_MODULE_LOAD_PASSES=1`, and
  `STAGE0_DWELL_SECONDS=20`
- module result: the expanded 141-module load list completed, including
  `qti_pmic_glink.ko`, `ucsi_qti_glink.ko`, `dwc3-msm.ko`,
  `phy-msm-m31-eusb2.ko`, `phy-msm-snps-eusb2.ko`,
  `phy-msm-ssusb-qmp.ko`, `repeater-qti-pmic-eusb2.ko`, `fsa4480-i2c.ko`,
  `altmode-glink.ko`, `usb_f_gsi.ko`, `usb_f_cdev.ko`, and
  `usb_f_qdss.ko`
- role-force result: at tick `0`, `/sys/devices/platform/soc/a600000.ssusb`
  and `/sys/class/usb_role` existed, but
  `/sys/devices/platform/soc/a600000.ssusb/a600000.dwc3`, both
  `/sys/class/usb_role/*-role-switch/role` files,
  `/sys/devices/platform/soc/a600000.ssusb/mode`,
  `dynamic_disable`, `bus_vote`, `orientation`, and `speed` were absent
  (`errno=2`), so all role/mode writes failed open
- USB result: configfs mounted, `/config/usb_gadget` existed, and stage0 kept
  polling through tick `20`, but `/sys/class/udc` stayed empty:
  `event=stage0_usb_control_snapshot tick=20 udc=0 gadgets=0`
- stock-Android discriminator after return: with the same cable and host,
  Android again exposed `/sys/class/udc/a600000.dwc3` and
  `ro.boot.usbcontroller=a600000.dwc3`
- interpretation: a no-handoff gadget bind is still not justified. The missing
  piece is not just loading the USB/Type-C modules or issuing the stock-like
  role writes once. The next M10 increment should retry/log the role surface
  later in stage0, after the DWC3 probe errors appear, and should record enough
  of `/sys/devices/platform/soc/a600000.ssusb` and the role-switch tree to
  identify the dependency stock init/userspace satisfies before `a600000.dwc3`
  becomes a UDC.

### Clear Persistent No-Handoff Autonomous Run

Purpose: move Clear from reversible handoff probes to a persistent
source-kernel boot image that runs Expose PID 1 without stock init, while still
creating a fastboot restore window at the end of the bounded session.

The current no-handoff code path is safe for temporary `fastboot boot`, but its
default exit is an ordinary reboot or panic. That is not a good persistent
`boot_a` behavior because it can loop directly back into the same no-handoff
image. For Clear's first persistent autonomous run, stage0 should use
`LINUX_REBOOT_CMD_RESTART2` with the `bootloader` argument before falling back
to ordinary reboot/panic. This keeps the experiment aggressive (stock Android
does not run) while making the intended next host-visible state fastboot, where
the stock `boot_a` image can be flashed immediately.

Candidate shape:

- target unit: Clear / Unit 3 (`00339362A001843`)
- target partition: active slot `boot_a`
- stock restore image:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/ReadBack_COM3_0x43cb8c00_boot_a_boot.img`,
  SHA-256 `ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87`
- stage0 mode: `NATIVE_INIT_STAGE0_POLL_NO_HANDOFF=1`
- exit mode: `NATIVE_INIT_STAGE0_EXIT_BOOTLOADER=1`
- evidence: pmsg markers, storage/control-plane logs, and fastboot transcript
- success condition: flashed `boot_a` runs Expose PID 1, does not hand off to
  stock `/init`, reaches bootloader by itself, and stock `boot_a` restore
  returns Android to `sys.boot_completed=1`

Result, 2026-04-29 UTC:

- execution label:
  `clear-autonomous-001`
- persistent drill bundle:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/persistent-boot-drill/20260429T004202Z-clear-autonomous-001/`
- pre-write bootloader-state bundle:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260429T004203Z-clear-autonomous-001-pre-persistent/`
- probe image:
  `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-persistent-boot-a-clear-no-handoff-autonomous-001/boot.img`
- probe SHA-256:
  `05a2a925350c6c924fd85aad345764c3cb5d6d2c2b0c3bfe029f8870f7b64917`
- repo commit in probe manifest:
  `ddc9b1575be87e88402cd74ce7065835256837bc`
- probe inputs: `NATIVE_INIT_STAGE0_POLL_NO_HANDOFF=1`,
  `NATIVE_INIT_STAGE0_EXIT_BOOTLOADER=1`,
  `NATIVE_INIT_STAGE0_DURABLE_EVIDENCE=1`,
  `NATIVE_INIT_STAGE0_PMSG_EVIDENCE=1`,
  `NATIVE_INIT_STAGE0_EXPLICIT_DEV=1`,
  `NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES=1`,
  `NATIVE_INIT_STAGE0_STORAGE_PROBE=1`,
  `NATIVE_INIT_STAGE0_CONTROL_PLANE=1`,
  `NATIVE_INIT_STAGE0_PAYLOAD=1`,
  `NATIVE_INIT_STAGE0_USB_CONTROL=1`,
  `NATIVE_INIT_STAGE0_USB_CONTROL_BIND=1`,
  `NATIVE_INIT_STAGE0_USB_ROLE_FORCE=1`,
  `NATIVE_INIT_STAGE0_USB_DRIVER_DIAG=1`,
  `VENDOR_MODULE_EXPAND_DEPS=1`, `STAGE0_MODULE_LOAD_PASSES=1`,
  `STAGE0_CONTROL_SECONDS=30`, and `STAGE0_DWELL_SECONDS=90`
- pre-write fastboot gates: `current-slot: a`, `is-userspace: no`,
  `unlocked: yes`, and `partition-size:boot_a: 0x6000000`
- probe flash command result: `fastboot flash boot_a` sent `98304 KB`, wrote
  `boot_a` `OKAY`, and exited `0`
- no-handoff exit result: the phone returned to bootloader fastboot by itself;
  the post-probe fastboot capture reported serial `00339362A001843`,
  `current-slot: a`, and `is-userspace: no`
- stock restore command result: `fastboot flash boot_a` sent `98304 KB`, wrote
  `boot_a` `OKAY`, and exited `0`
- post-restore result: Android returned with `sys.boot_completed=1`, slot
  `_a`, verified boot state `orange`, bootloader `00324-PAKALA-1`, system
  fingerprint
  `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`,
  bootimage fingerprint
  `Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2601281407:user/release-keys`,
  and `/proc/version` `kleaf@build-host`
- evidence limitation: unprivileged Android denied or lacked direct
  `proc-cmdline`, `dmesg`, `pstore-ls`, and `proc-last-kmsg` captures, and no
  `EXPOSE` pmsg/logcat markers were recovered after stock restore. The positive
  signal for this drill is therefore the bootloader-exit/restore transcript,
  not durable stage0 internals.
- host USB note: after the evidence bundle was captured, the Mac lost ADB and
  fastboot enumeration for this phone again. That happened after the successful
  post-restore capture, so it should be tracked as a USB bench stability issue
  rather than as evidence that the persistent boot drill failed.
- interpretation: this crosses the persistent no-handoff loop-breaker
  boundary. Expose-owned PID 1 can now run from installed `boot_a` without
  handing off to stock init and deliberately return the device to bootloader
  fastboot, where stock `boot_a` rollback can be applied in the same host
  session. The missing piece is a more reliable durable stage0 evidence channel
  than unprivileged post-restore pmsg/pstore reads.

#### Stage0 data marker channel

The pmsg/pstore path is not reliable enough as the only post-run evidence
channel on stock user builds: Android can deny direct pstore/dmesg reads, and
`logcat -L` did not recover the Clear no-handoff markers after stock `boot_a`
restore. The next evidence channel is a small stage0 marker that tries to land
in `/data/local/tmp` after stock Android mounts userdata.

Implementation shape:

- stage0 formats a marker with the probe tag, mode, handoff target, final
  block-device counts, storage/control-plane booleans, and marker paths
- before handoff or no-handoff exit, stage0 writes the same marker to
  `/debug_ramdisk/expose-stage0-marker.txt` when that path exists
- stage0 also forks a short-lived retry helper that attempts to write
  `/data/local/tmp/expose-stage0-marker.txt` while stock Android continues
  booting
- the built-in-initramfs builder can optionally add a tiny Android init rc that
  copies the ramdisk marker to `/data/local/tmp` on `sys.boot_completed=1`
- the Nothing evidence collector accepts `TARGET_MARKER_PATH` and
  `RAMDISK_MARKER_PATH` so the marker is pulled explicitly instead of relying
  on broad log filters

This marker channel is expected to work first on handoff probes, because the
retry helper can survive the PID 1 `execve` into stock init and observe
userdata later in the same boot. It is not by itself a complete no-handoff
durable-evidence solution when the experiment intentionally reboots to
bootloader before stock Android mounts `/data`; no-handoff still needs either a
direct persistent-storage writer or a bootloader/minidump retrieval path.

Clear stage0 data-marker handoff result, 2026-04-29 UTC:

- label:
  `bootimg-persistent-boot-a-clear-data-marker-handoff-001`
- probe tag:
  `persistent-boot-a-clear-data-marker-001`
- repo commit:
  `201ab96d1fc40d99cd88d96babf1604a58fe5c8d`
- build artifact:
  `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-persistent-boot-a-clear-data-marker-handoff-001/`
- persistent drill bundle:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/persistent-boot-drill/20260429T010824Z-clear-data-marker-handoff-002/`
- boot image SHA-256:
  `9772ec594d90f40e6615a531ab3ab59294b280d8ec60c790abf3f76e8b3bf892`
- replacement kernel SHA-256:
  `37ba6e6f71eaedb382e689b5a91fda6d7d8508add69c1e6356eb46d4ae7c0a9f`
- marker paths:
  `/data/local/tmp/expose-clear-stage0-marker-001.txt` and
  `/debug_ramdisk/expose-clear-stage0-marker-001.txt`
- probe inputs: `NATIVE_INIT_STAGE0_POLL_HANDOFF=1`,
  `NATIVE_INIT_STAGE0_DATA_MARKER=1`, `NATIVE_INIT_STAGE0_PMSG_EVIDENCE=1`,
  `NATIVE_INIT_STAGE0_EXPLICIT_DEV=1`,
  `NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES=1`,
  `NATIVE_INIT_STAGE0_STORAGE_PROBE=1`,
  `NATIVE_INIT_STAGE0_CONTROL_PLANE=1`,
  `NATIVE_INIT_STAGE0_PAYLOAD=1`, `VENDOR_MODULE_EXPAND_DEPS=1`,
  `STAGE0_MODULE_LOAD_PASSES=1`, `STAGE0_CONTROL_SECONDS=10`,
  `STAGE0_DWELL_SECONDS=10`, `STAGE0_DATA_MARKER_ATTEMPTS=180`, and
  `STAGE0_DATA_MARKER_INTERVAL_SECONDS=1`
- execution result: persistent `fastboot flash boot_a` wrote the probe image,
  Android returned to `sys.boot_completed=1` with `/proc/version`
  `kleaf@expose-clear-marker-001`, and the same run restored stock `boot_a`
  successfully; the post-restore kernel was back to `kleaf@build-host`
- stage0 evidence: retained logcat recorded `event=stage0_enter
  mode=poll_handoff`, `event=stage0_control_done seconds=10
  metadata_mounted=1`, `event=stage0_ramdisk_marker_written
  path=/debug_ramdisk/expose-clear-stage0-marker-001.txt`,
  `event=stage0_data_marker_spawned pid=183
  path=/data/local/tmp/expose-clear-stage0-marker-001.txt attempts=180
  interval=1`, cleanup of `/tmp`, `/dev`, `/sys`, and `/proc`, and
  `event=handoff target=/init argv0=/init argv_count=1`
- marker result: the target `/data/local/tmp` marker and ramdisk marker were
  both absent from post-boot ADB captures. No later `stage0_data_marker_written`
  or `stage0_data_marker_failed` line was recovered, so the inherited retry
  helper either did not survive stock init far enough to write userdata or lost
  permission/visibility before `/data/local/tmp` became writable. The ramdisk rc
  fallback also did not leave an observable copy, which suggests stock init did
  not import the injected built-in-initramfs `system/etc/init` file.
- interpretation: the data-marker plumbing is useful instrumentation for
  handoff logs, but it is not yet a durable same-boot `/data` handoff channel.
  The next evidence iteration should move the copier into a stock-init-visible
  `init_boot` rc path or write to a partition with an explicit Expose-side
  reader, rather than relying on a process inherited across stock init.

Pink persistent no-handoff v0 data-marker run, 2026-04-29 UTC:

- label:
  `bootimg-persistent-boot-a-v0-data-marker-300-001-pink`
- probe tag:
  `persistent-boot-a-v0-data-marker-300-001-pink`
- build repo commit:
  `10d1a51e05849e05c56681cb1dbca8f04b53b211`, `repo_dirty=no`
- Linux build worktree:
  `/home/ccheever/expose-build/worktrees/expose-pink-v0-data-marker-20260429T010603Z/`
- Linux build artifact:
  `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-persistent-boot-a-v0-data-marker-300-001-pink/`
- Mac build artifact copy:
  `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-persistent-boot-a-v0-data-marker-300-001-pink/`
- Windows inbox:
  `C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-persistent-boot-a-v0-data-marker-300-001-pink\`
- boot image SHA-256:
  `79b0b1147c1ff8ea735406316c841939a7b635c011512c59830abd00e639dcaf`
- replacement kernel SHA-256:
  `f656770803c2f3ccc15a81fbf9bc6a8d06cf62aa3303de52ff438bf3d7af6117`
- built-in initramfs manifest SHA-256:
  `8d20677ef9bec04984fa418a0642ef94239dc598e47b13a10e8a562838cad719`
- marker paths:
  `/data/local/tmp/expose-stage0-v0-data-marker-300-001-pink.txt` and
  `/debug_ramdisk/expose-stage0-v0-data-marker-300-001-pink.txt`
- builder inputs: `NATIVE_INIT_STAGE0_POLL_NO_HANDOFF=1`,
  `NATIVE_INIT_STAGE0_EXIT_BOOTLOADER=1`,
  `NATIVE_INIT_STAGE0_DURABLE_EVIDENCE=1`,
  `NATIVE_INIT_STAGE0_PMSG_EVIDENCE=1`,
  `NATIVE_INIT_STAGE0_DATA_MARKER=1`,
  `NATIVE_INIT_STAGE0_EXPLICIT_DEV=1`,
  `NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES=1`,
  `NATIVE_INIT_STAGE0_INSPECT_BY_NAME=1`,
  `NATIVE_INIT_STAGE0_STORAGE_PROBE=1`,
  `NATIVE_INIT_STAGE0_CONTROL_PLANE=1`,
  `NATIVE_INIT_STAGE0_PAYLOAD=1`, `VENDOR_MODULE_EXPAND_DEPS=1`,
  `STAGE0_MODULE_LOAD_PASSES=1`, `STAGE0_CONTROL_SECONDS=30`,
  `STAGE0_DWELL_SECONDS=300`,
  `STAGE0_DATA_MARKER_ATTEMPTS=360`,
  `STAGE0_DATA_MARKER_INTERVAL_SECONDS=1`, `MAKE_JOBS=24`, and
  `KBUILD_BUILD_HOST=expose-pink-v0dm-001`
- boot command-line append:
  `rdinit=/expose-init init=/expose-init expose.probe=persistent-boot-a-v0-data-marker-300-001-pink panic=30 ramoops.mem_address=0xaffbff000 ramoops.mem_size=0x400000 ramoops.record_size=0 ramoops.console_size=0x200000 ramoops.pmsg_size=0x200000 ramoops.ftrace_size=0 ramoops.mem_type=2`
- Windows evidence bundle:
  `C:\Users\cchee\projects\expose\roms-etc\nothing-persistent-boot-drills\20260429T011031Z-bootimg-persistent-boot-a-v0-data-marker-300-001-pink-windows\`
- Mac evidence copy:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-persistent-boot-drills/20260429T011031Z-bootimg-persistent-boot-a-v0-data-marker-300-001-pink-windows/`
- execution result: Windows `fastboot flash boot_a` wrote the no-handoff
  image, `fastboot reboot` started the installed probe, the phone stayed out
  of stock handoff for the configured `300` second dwell, then returned to
  bootloader fastboot by itself with `probe_fastboot_ok=True`; the runner
  flashed the stock `boot_a` image back, and stock Android returned with
  `restore_boot_ok=True`, slot `_a`, and `/proc/version` `kleaf@build-host`
- marker result: both explicit post-restore pulls failed with `No such file or
  directory` for the `/data/local/tmp` marker and the `/debug_ramdisk` marker;
  `post-restore-last-expose-markers.txt` was empty, and the retained
  post-restore logcat markers were stock-boot lines rather than no-handoff
  `EXPOSE` pmsg recovery
- interpretation: this is the strongest pink "Expose OS v0" run so far. The
  primary device ran Expose-owned PID 1 from installed `boot_a` for a bounded
  multi-minute no-handoff session, escaped the boot loop by returning to
  bootloader fastboot, and restored stock in the same Windows session. The
  data-marker result is negative for no-handoff, which is expected: stock init
  never runs during the Expose session, `/data` is not mounted by the current
  no-handoff stage0, and `/debug_ramdisk` is ephemeral after stock restore.
  The next evidence channel for no-handoff needs an Expose-side storage writer
  or a same-boot host control surface, not the current inherited
  `/data/local/tmp` copier.

Persistent source-kernel `boot_a` handoff candidate for pink, 2026-04-28:

- label:
  `bootimg-persistent-boot-a-stage0-handoff-001-pink`
- probe tag:
  `persistent-boot-a-stage0-handoff-001`
- repo commit:
  `d376c64b9ff5a8f7ca4eceb104a330295146b054`
- build worktree:
  `/home/ccheever/expose-build/worktrees/expose-persist-boot-a-d376-20260428T234116Z/`
- Linux build artifact:
  `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-persistent-boot-a-stage0-handoff-001-pink/`
- Mac / Windows inbox staging path:
  `/Users/ccheever/projects/expose/roms-etc/nothing-probe-inbox/bootimg-persistent-boot-a-stage0-handoff-001-pink/`
- boot image SHA-256:
  `cefeb5f4ba27a62326bdff6c3ff50e903146117463ce5a799050d438ab93a821`
- replacement kernel SHA-256:
  `aca87a7879f8c069dc44abd41e1d8fc0044315d6e130372fc0803a444148245e`
- built-in initramfs manifest SHA-256:
  `ff76a6d66ea19c877a8c777ed38096e20a1deb382b369f2e086e22a2ce107dd1`
- kernel marker:
  `KBUILD_BUILD_HOST=expose-persist-stage0-001`
- boot cmdline append:
  `rdinit=/expose-init init=/expose-init expose.probe=persistent-boot-a-stage0-handoff-001 panic=30`
- stage0 inputs: `NATIVE_INIT_STAGE0_POLL_HANDOFF=1`,
  `NATIVE_INIT_STAGE0_PMSG_EVIDENCE=1`,
  `NATIVE_INIT_STAGE0_EXPLICIT_DEV=1`,
  `NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES=1`,
  `NATIVE_INIT_STAGE0_STORAGE_PROBE=1`,
  `NATIVE_INIT_STAGE0_CONTROL_PLANE=1`,
  `NATIVE_INIT_STAGE0_PAYLOAD=1`,
  `VENDOR_MODULE_EXPAND_DEPS=1`, `STAGE0_MODULE_LOAD_PASSES=1`,
  `STAGE0_CONTROL_SECONDS=10`, and `STAGE0_DWELL_SECONDS=10`
- stock `boot_a` restore image:
  `/Users/ccheever/projects/expose/roms-etc/NothingPhoneUnbrickFiles/ReadBackFiles-pink-20260428-0024-fresh-bootchain-readback/ReadBack_COM3_0x43cb8c00_boot_a_boot.img`
- stock `boot_a` restore SHA-256:
  `ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87`
- execution helper:
  `scripts/run-nothing-phone-persistent-boot-a-handoff-drill.ps1`
- intended Windows command:
  `powershell -ExecutionPolicy Bypass -File .\scripts\run-nothing-phone-persistent-boot-a-handoff-drill.ps1 -Serial 003163628001520 -Label bootimg-persistent-boot-a-stage0-handoff-001-pink -ExpectedProbeSha256 cefeb5f4ba27a62326bdff6c3ff50e903146117463ce5a799050d438ab93a821`
- execution status: completed on the Windows bench; see the pink Windows
  persistent `boot_a` result below.
- interpretation: this is the aggressive `boot_a` candidate that directly
  moves toward a persistent Expose-controlled stage0 while preserving a known
  stock `boot_a` restore path. It deliberately avoids persistent `init_boot_a`
  and no-handoff boot loops for the first source-kernel persistence attempt.

Pink persistent no-handoff `boot_a` bootloader-exit result, 2026-04-29 UTC:

- target unit: Pink / Unit 1
- target serial:
  `003163628001520`
- target host:
  Windows `DESKTOP-L4B2E3H` / `100.85.26.90`
- label:
  `bootimg-builtin-native-stage0-m9-pmsg-stock-layout-bootloader-001-pink`
- probe tag:
  `builtin-native-stage0-m9-pmsg-stock-layout-bootloader-001-pink`
- build repo commit:
  `b8493db4c48c9a017e9211581a034ff015a5e2e9`, `repo_dirty=no`
- Linux build worktree:
  `/home/ccheever/expose-build/worktrees/expose-pink-m9-bootloader-exit-20260429T004127Z/`
- Linux build artifact:
  `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-m9-pmsg-stock-layout-bootloader-001-pink/`
- Mac build artifact copy:
  `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-m9-pmsg-stock-layout-bootloader-001-pink/`
- Windows inbox:
  `C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-builtin-native-stage0-m9-pmsg-stock-layout-bootloader-001-pink\`
- stock `boot_a` input / restore image SHA-256:
  `ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87`
- builder inputs: `NATIVE_INIT_STAGE0_POLL_NO_HANDOFF=1`,
  `NATIVE_INIT_STAGE0_EXIT_BOOTLOADER=1`,
  `NATIVE_INIT_STAGE0_DURABLE_EVIDENCE=1`,
  `NATIVE_INIT_STAGE0_PMSG_EVIDENCE=1`,
  `NATIVE_INIT_STAGE0_EXPLICIT_DEV=1`,
  `NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES=1`,
  `NATIVE_INIT_STAGE0_INSPECT_BY_NAME=1`,
  `NATIVE_INIT_STAGE0_STORAGE_PROBE=1`,
  `NATIVE_INIT_STAGE0_CONTROL_PLANE=1`,
  `NATIVE_INIT_STAGE0_PAYLOAD=1`, `VENDOR_MODULE_EXPAND_DEPS=1`,
  `STAGE0_MODULE_LOAD_PASSES=1`, `STAGE0_DWELL_SECONDS=5`,
  `STAGE0_CONTROL_SECONDS=5`, `MAKE_JOBS=24`, and
  `KBUILD_BUILD_HOST=expose-pink-m9-bl-001`
- boot command-line append:
  `rdinit=/expose-init init=/expose-init expose.probe=builtin-native-stage0-m9-pmsg-stock-layout-bootloader-001-pink panic=30 ramoops.mem_address=0xaffbff000 ramoops.mem_size=0x400000 ramoops.record_size=0 ramoops.console_size=0x200000 ramoops.pmsg_size=0x200000 ramoops.ftrace_size=0 ramoops.mem_type=2`
- boot image SHA-256:
  `0e19f1197728ae70907c28f02b1605a5eae1b0bba65afce0dd8951ca7273e5f6`
- replacement kernel SHA-256:
  `6753355392e8bbdce5ed0df8fa7ea908740337f9d373b3d53d2f0e47ec08fd14`
- native init SHA-256:
  `7a61cd141566fa647611d6d9e9ce7be65c154105a297bb19d71bdbcff1e5e8ea`
- payload tool SHA-256:
  `6627cc43e6c4a0c025ccfe8d55d470c47c29ab286559a69138bc29e1db695c84`
- temporary bootloader-exit validation bundle:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/windows/20260429T004608Z-bootimg-builtin-native-stage0-m9-pmsg-stock-layout-bootloader-001-pink-windows/`
- temporary validation result: Windows `fastboot boot` reported `Booting OKAY`,
  the probe reached bootloader fastboot (`current-slot: a`,
  `is-userspace: no`), and the runner rebooted back to stock Android with
  `sys.boot_completed=1`, slot `_a`, and `/proc/version` `kleaf@build-host`
- first persistent attempt note:
  `C:\Users\cchee\projects\expose\roms-etc\nothing-persistent-boot-drills\20260429T004918Z-bootimg-builtin-native-stage0-m9-pmsg-stock-layout-bootloader-001-pink-windows\`
  reached `probe_fastboot_ok=True`, but the runner then failed before restore
  because it lacked the `Capture-FastbootState` helper. Stock `boot_a` was
  manually flashed from that fastboot window and Android returned to
  `sys.boot_completed=1`.
- clean persistent drill bundle:
  `C:\Users\cchee\projects\expose\roms-etc\nothing-persistent-boot-drills\20260429T005127Z-bootimg-builtin-native-stage0-m9-pmsg-stock-layout-bootloader-001-pink-windows\`
- Mac clean persistent drill copy:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-persistent-boot-drills/20260429T005127Z-bootimg-builtin-native-stage0-m9-pmsg-stock-layout-bootloader-001-pink-windows/`
- clean persistent result: `fastboot flash boot_a` wrote the no-handoff image,
  `fastboot reboot` started the installed probe, the phone autonomously
  returned to bootloader fastboot (`probe_fastboot_ok=True`), the runner
  flashed the stock `boot_a` image back, and stock Android returned with
  `restore_boot_ok=True`, slot `_a`, and `/proc/version` `kleaf@build-host`
- evidence limitation: like Clear, the post-restore production Android capture
  did not expose previous-boot `EXPOSE` pmsg records after the bootloader
  round-trip. The positive signal is the installed-boot no-handoff
  fastboot-return transcript plus verified stock restore.
- interpretation: the primary pink unit has now crossed the persistent
  no-handoff loop-breaker boundary. Expose-owned PID 1 ran from installed
  `boot_a` without handing off to stock `/init`, returned the device to
  bootloader fastboot by itself, and stock `boot_a` rollback completed in the
  same Windows host session.

Silver accelerated persistent `boot_a` write scope, 2026-04-28:

- target unit: Silver / Unit 2
- target serial:
  `00339362A000940`
- target host:
  Linux build machine
- approved write set:
  `boot_a` only
- persistent probe image:
  `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-persistent-boot-a-stage0-handoff-001-pink/boot.img`
- persistent probe SHA-256:
  `cefeb5f4ba27a62326bdff6c3ff50e903146117463ce5a799050d438ab93a821`
- stock restore image:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/windows-readbacks/ReadBackFiles-silver-20260414/ReadBack_COM3_-0x7085ea1d_boot_a_boot.img`
- stock restore SHA-256:
  `b15be8573819b82f2ecd16f54417e7a922279fe7cbcd8d91caec7f6ba2e23219`
- stock restore AVB boot fingerprint:
  `Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2601281407:user/release-keys`
- expected live pre-state: Android `sys.boot_completed=1`, slot `_a`, system
  fingerprint
  `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`,
  bootimage fingerprint
  `Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2601281407:user/release-keys`,
  bootloader fastboot `unlocked: yes`, and `partition-size:boot_a:
  0x6000000`
- planned sequence: capture pre-state, flash the probe image to `boot_a`,
  reboot and capture Android evidence, then flash the stock restore image back
  to `boot_a` and capture post-restore evidence
- rationale: pink remains the preferred target for the documented successor
  step, but it is not reachable from this Mac/Linux session. Silver is already
  on the Linux bench and has a matching `boot_a` readback for its live
  `2601281407` bootimage, so this is the fastest executable persistent
  source-kernel stage0 handoff drill toward running Expose-controlled OS code
  on a device.

Silver accelerated persistent `boot_a` result, 2026-04-28:

- execution label:
  `persistent-boot-a-stage0-handoff-001-silver-fastboot-retry`
- evidence bundle:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/persistent-boot-drill/20260428T235139Z-persistent-boot-a-stage0-handoff-001-silver-fastboot-retry/`
- Mac evidence copy:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/persistent-boot-drill/20260428T235139Z-persistent-boot-a-stage0-handoff-001-silver-fastboot-retry/`
- pre-state bundle:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/persistent-boot-drill/20260428T235023Z-persistent-boot-a-stage0-handoff-001-silver/`
- note: the `20260428T235023Z` run stopped before any flash because the
  script's exact `partition-size:boot_a` string check did not allow fastboot's
  two-space formatting. The retry began from bootloader fastboot using the
  already captured pre-state.
- probe flash command result: `fastboot flash boot_a` sent `98304 KB`, wrote
  `boot_a` `OKAY`, and exited `0`
- probe boot result: Android returned with `sys.boot_completed=1`, slot `_a`,
  bootimage fingerprint
  `Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2601281407:user/release-keys`,
  and `/proc/version`
  `kleaf@expose-persist-stage0-001`
- probe marker result: `post-probe-expose-markers.txt` contains `402` marker
  lines, including `Run /expose-init as init process`,
  `event=stage0_enter mode=poll_handoff`, private `/proc`, `/sys`, `/dev`,
  and `/dev/pts` mounts, explicit device node creation, vendor module loading,
  and the `rdinit=/expose-init init=/expose-init
  expose.probe=persistent-boot-a-stage0-handoff-001` kernel command line
- stock restore command result: `fastboot flash boot_a` sent `98304 KB`, wrote
  `boot_a` `OKAY`, and exited `0`
- post-restore result: Android returned with `sys.boot_completed=1`, slot
  `_a`, bootimage fingerprint
  `Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2601281407:user/release-keys`,
  and `/proc/version` `kleaf@build-host`
- interpretation: this is meaningful progress. A non-stock source kernel with
  an Expose-controlled built-in native PID 1 stage0 has now survived a
  persistent `boot_a` flash, run from installed boot storage, handed off to
  stock Android, and been reverted to the stock `boot_a` image. The project no
  longer only has temporary `fastboot boot` evidence for this path.

Pink Windows persistent `boot_a` result, 2026-04-29 UTC:

- target unit: Pink / Unit 1
- target serial:
  `003163628001520`
- target host:
  Windows `DESKTOP-L4B2E3H` / `100.85.26.90`
- execution label:
  `bootimg-persistent-boot-a-stage0-handoff-001-pink`
- Windows evidence bundle:
  `C:\Users\cchee\projects\expose\roms-etc\nothing-persistent-boot-drills\20260429T001146Z-bootimg-persistent-boot-a-stage0-handoff-001-pink-windows\`
- Mac evidence copy:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/windows-persistent-boot-drills/20260429T001146Z-bootimg-persistent-boot-a-stage0-handoff-001-pink-windows/`
- runner hardening: `scripts/run-nothing-phone-persistent-boot-a-handoff-drill.ps1`
  was updated to avoid the PowerShell automatic `$args` collision, to capture
  native-command stderr without treating transient ADB / logcat stderr as a
  terminating script error, and to write future summaries as explicit UTF-8
- pre-state: Android reported `sys.boot_completed=1`, slot `_a`, system
  fingerprint
  `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2602042215:user/release-keys`
- probe flash command result: Windows `fastboot flash boot_a` sent `98304 KB`,
  wrote `boot_a` `OKAY`, and exited `0`
- probe boot result: Android returned with `sys.boot_completed=1`, slot `_a`,
  bootimage fingerprint
  `Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2602042215:user/release-keys`,
  verified boot state `orange`, and `/proc/version`
  `kleaf@expose-persist-stage0-001`
- probe marker result: `post-probe-expose-markers.txt` contains `403` marker
  lines, including `Run /expose-init as init process`,
  `event=stage0_enter mode=poll_handoff`, private `/proc`, `/sys`, `/dev`, and
  `/dev/pts` mounts, explicit device node creation, vendor module loading, and
  the `rdinit=/expose-init init=/expose-init
  expose.probe=persistent-boot-a-stage0-handoff-001` kernel command line
- stock restore command result: Windows `fastboot flash boot_a` sent
  `98304 KB`, wrote `boot_a` `OKAY`, and exited `0`
- post-restore result: Android returned with `sys.boot_completed=1`, slot
  `_a`, the same stock bootimage fingerprint, verified boot state `orange`, and
  `/proc/version` `kleaf@build-host`
- interpretation: the pink primary unit now has the same meaningful
  persistent source-kernel `boot_a` result as silver, using the Windows bench
  and the fresh pink stock restore image. Expose-controlled built-in native PID
  1 stage0 ran from installed boot storage on the intended primary device and
  stock `boot_a` rollback was verified in the same run.

### Successor sketches

These are deliberately not numbered milestones yet. They are recorded so the
plan does not pretend the ladder ends at M9.

- **Repeatable persistent source-kernel `boot_a` on pink.** The Windows-side
  pink flash/evidence/restore drill now passes. The next useful increment is
  repeatability and payload expansion on top of this path: keep the
  stock-`boot_a` rollback archive staged, then use the persistent source-kernel
  lane for progressively richer stage0 payloads instead of treating the first
  passing flash as a one-off.
- **Persistent no-handoff `boot_a` on pink with bootloader exit.** Completed
  on 2026-04-29 UTC, then extended to a `300` second no-handoff v0 run. The
  primary device can run Expose-owned PID 1 from installed `boot_a`, avoid
  stock handoff, return to bootloader fastboot by itself, and be restored to
  stock `boot_a` in the same Windows host session. The current `/data/local/tmp`
  marker path is negative for no-handoff evidence, so the next increment should
  add either Expose-side storage writes or a same-boot host control surface,
  not re-prove the loop-breaker.
- **Persistent stage0 on `init_boot_a` for pink.** Once M9 is repeatable on
  silver and the persistent `boot_a` path above stays repeatable on pink,
  consider re-attempting a stage0 supervisor in
  persistent `init_boot_a`. The M6 supervisor failure (EXP013) is the
  benchmark to beat: any persistent stage0 must demonstrably exit before stock
  init's watchdog window and must have a durable rollback signal.
- **Hardware bring-up axis.** Display panel, touch input, and a usable
  console are not part of this ladder. They will need their own plan once
  there is a stable enough custom userspace to host them. Do not let M-numbers
  on this plan grow to cover them; start a sibling plan instead.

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

## Why Not Operate The Pink Phone From Linux

Operating the pink phone from Linux is reasonable later, especially once a Linux workstation is physically attached to the device and `adb` / `fastboot` are proven there.

It is not the best next step for pink because:

- the phone is currently stable on Windows
- Windows platform-tools already proved `fastboot boot`
- the Qualcomm `9008` recovery path is Windows-native
- moving USB hosts now adds an extra variable before the no-op repack milestone

For silver, that tradeoff is different: the phone is already attached to Linux,
and the point of using it as a second experiment lane is to validate Linux-side
automation and reduce the Windows bench bottleneck.

## Execution Order

1. Commit this plan.
2. Copy the stock `boot_a` readback image to the Linux build machine.
3. Implement or run the no-op repack tooling on Linux.
4. Copy the no-op repack artifact directory to the Windows probe inbox.
5. Run the Windows execution template.
6. If M2 passes, try a metadata/cmdline marker probe.
7. If marker observability is insufficient, move to a kernel printk marker.
8. Only after those are repeatable, discuss `init_boot` and early userspace.

Parallel silver lane:

1. Capture fresh Linux-side Android and bootloader baselines for silver.
2. Review the staged stock restore set against the live silver build.
3. If the baseline is coherent, repeat the least risky already-proven drills on
   silver before inventing a new one.
4. Escalate silver to persistent writes only with a named stock restore image
   and an evidence directory for the specific write.

The operating principle is simple:

> Every step should either boot and leave evidence, or fail in a way that sends us back to a known-good Android or LLP 0113 recovery path.
