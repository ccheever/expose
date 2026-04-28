# Pixel 10 Pro XL Stage0 Portability M1 Notes

Date: 2026-04-28

Related: LLP 0116, LLP 0108, LLP 0114

## Summary

This records the first build-machine source-discovery pass for LLP 0116 M1.

The concrete result is mixed:

- official AOSP metadata currently confirms the Pixel 10 Pro XL codename `mustang`
- the active CP1A stock `boot.img` maps to a public Android common-kernel tag
- the build machine can reproduce the CP1A common/GKI kernel line with a stamped Kleaf build whose release string matches stock
- the public Pixel kernel manifest surfaces checked in this pass still do **not** expose an obvious `mustang` or `laguna` production kernel branch matching stock build `CP1A.260405.005`

This means M1 has a reproducible common/GKI source baseline, but should not proceed by guessing a Pixel 9 or Android Common branch and calling it the Pixel 10 kernel. The common GKI source point is identified and buildable; the Pixel/Tensor device-source and module source path remains open.

## Sources Checked

- AOSP codenames, tags, and build numbers:
  <https://source.android.com/docs/setup/reference/build-numbers>
- AOSP Build Pixel kernels guide:
  <https://source.android.com/docs/setup/build/building-pixel-kernels>
- Android kernel manifest refs:
  <https://android.googlesource.com/kernel/manifest/+refs>
- Android project list:
  <https://android.googlesource.com/?format=JSON>

## Findings

### Device identity

The AOSP codenames table lists:

- Pixel 10 Pro Fold: `rango`
- Pixel 10 Pro XL: `mustang`
- Pixel 10 Pro: `blazer`
- Pixel 10: `frankel`

This matches the local LLP 0108 / factory-image assumption that the target device is `mustang`.

### Public Pixel kernel table

The AOSP Build Pixel kernels guide, last checked on 2026-04-28, lists production kernel manifest branches through Pixel 9 / Pixel 9a era devices, for example:

- Pixel 9a (`tegu`): `android-gs-tegu-6.1-android16`
- Pixel 9 Pro Fold (`comet`): `android-gs-comet-6.1-android16`
- Pixel 9 / 9 Pro / 9 Pro XL (`caimito` family): `android-gs-caimito-6.1-android16`

It does not list Pixel 10 (`frankel`), Pixel 10 Pro (`blazer`), Pixel 10 Pro XL (`mustang`), or Pixel 10 Pro Fold (`rango`).

### Public kernel manifest refs

The command:

```bash
git ls-remote --heads https://android.googlesource.com/kernel/manifest |
  rg -i 'mustang|laguna|rango|deepspace|frankel|blazer'
```

returned no matching Pixel 10 / Tensor G5 production branch.

The same ref list does contain current Android 16 GS branches for older Pixel families, including `android-gs-akita-6.1-android16`, `android-gs-caimito-6.1-android16`, `android-gs-comet-6.1-android16`, `android-gs-shusky-6.1-android16`, and `android-gs-tegu-6.1-android16`.

It also contains Android Common branches such as `common-android15-6.6-2026-04` and `common-android16-6.12-2026-03`, but those are not device production branches and should not be treated as `mustang` source without more evidence.

After the build-machine common/GKI build succeeded, this check was repeated on 2026-04-28 with the same result: no public Pixel 10 / Tensor G5 production branch matched those names.

### Public project list

The Android project list exposes current Google kernel device projects such as:

- `kernel/devices/google/akita`
- `kernel/devices/google/caimito`
- `kernel/devices/google/comet`
- `kernel/devices/google/shusky`
- `kernel/devices/google/tegu`
- `kernel/google-modules/soc/gs`

This pass did not find public `kernel/devices/google/mustang` or `kernel/devices/google/laguna` projects.

After the build-machine common/GKI build succeeded, the Android project list was rechecked on 2026-04-28 and still did not expose Pixel 10 device projects under the searched names.

### Active CP1A boot image extraction and inspection

This Mac does not currently have the full active `mustang-cp1a.260405.005-factory-7d9d8273` bundle staged under `$HOME/expose-build/firmware/pixel-10-pro-xl/factory-images/`. The full factory zip exists at Google's direct download URL, but is about 10 GB:

```text
https://dl.google.com/dl/android/aosp/mustang-cp1a.260405.005-factory-7d9d8273.zip
```

Instead of downloading the whole archive, `scripts/fetch-android-factory-boot-image.mjs` range-fetched only the zip metadata and stored inner `boot.img`:

```bash
scripts/fetch-android-factory-boot-image.mjs \
  "https://dl.google.com/dl/android/aosp/mustang-cp1a.260405.005-factory-7d9d8273.zip" \
  "$HOME/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273/remote-boot-extract-20260428/boot.img"
```

Fetch summary:

- factory size: `10014799494`
- factory ETag: `"5ae5171"`
- factory last modified: `Wed, 01 Apr 2026 17:31:25 GMT`
- inner image zip: `mustang-cp1a.260405.005/image-mustang-cp1a.260405.005.zip`
- inner image zip size: `9862932030`
- inner image zip offset: `139594033`
- `boot.img` offset: `139594542`
- `boot.img` size: `67108864`
- `boot.img` SHA256: `5d1d15f641a9e621c82cf76eeacdd5d702447ec0d521629036ff21d4cdf6c580`

Running:

```bash
scripts/inspect-android-boot-kernel.sh \
  "$HOME/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273/remote-boot-extract-20260428/boot.img" \
  "$HOME/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273/remote-boot-extract-20260428/kernel-inspection"
```

reported:

- boot header version: `4`
- kernel payload: offset `4096`, compressed size `17239798`, `lz4-legacy`
- decompressed kernel size: `36665856`
- kernel release: `6.6.102-android15-8-g6eb5b2a8c46b-ab14739656-4k`
- Linux version build user: `kleaf@build-host`
- build timestamp: `Mon Jan 19 02:06:09 UTC 2026`
- toolchain marker: Android clang `11368308`, LLVM `477610d4d0d988e69dbc3fae4fe86bff3f07f2b5`, LLD `18.0.0`
- boot image build fingerprint: `google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys`
- embedded IKCONFIG: present
- `CONFIG_INITRAMFS_SOURCE=""`

The CP1A boot image is therefore enough to anchor common-kernel source discovery without using an older factory image as a proxy.

### Common kernel source match

The CP1A kernel release suffix maps directly to Android common-kernel source:

```bash
git ls-remote https://android.googlesource.com/kernel/common |
  rg -i '6eb5b2a8c46b|14739656|android15-8|6\.6\.102'
```

reported:

```text
6eb5b2a8c46b6393ccde67a51f2e2f56277791c6  refs/tags/android15-6.6-2025-10_r22^{}
```

The adjacent common tag `android15-6.6.102_r00` exists, but peels to `7ca2e5eadb67f7474da25fff154f9332e9c3ff37`, not to the stock CP1A commit. For CP1A stock-kernel matching, `android15-6.6-2025-10_r22` is the stronger common-kernel source anchor.

The corresponding public common manifest branch also exists:

```text
refs/heads/common-android15-6.6-2025-10
```

Its `default.xml` points `common` at branch `android15-6.6-2025-10` and includes the Kleaf/build/toolchain projects needed for a common-kernel checkout. That is a plausible build-machine starting point for reproducing the GKI/common side of the stock kernel.

The repo-side setup command for the Linux build machine is:

```bash
scripts/setup-pixel-10-pro-xl-common-kernel-source.sh
```

That script initializes `common-android15-6.6-2025-10`, pins `kernel/common` to `android15-6.6-2025-10_r22`, records a pinned manifest, and prints the unmodified Kleaf common build command. It can also run that build directly with `RUN_BUILD=1`. For stock-like release metadata, run it with `RUN_BUILD=1 STAMP_BUILD=1`; the script defaults `BUILD_NUMBER` to CP1A's `14739656`.

### Build-machine common build execution

The Linux build machine executed the common-kernel checkout and build under:

```text
/home/ccheever/expose-build/kernel/pixel-10-pro-xl/common-android15-6.6-2025-10-r22
```

The setup summary recorded:

- manifest: `https://android.googlesource.com/kernel/manifest`
- manifest branch: `common-android15-6.6-2025-10`
- common tag: `android15-6.6-2025-10_r22`
- common commit/head: `6eb5b2a8c46b6393ccde67a51f2e2f56277791c6`
- pinned manifest: `expose-cp1a-common-kernel-manifest-pinned.xml`

The first `RUN_BUILD=1` pass succeeded with the plain developer build command:

```bash
tools/bazel run //common:kernel_aarch64_dist -- \
  --destdir=/home/ccheever/expose-build/kernel/pixel-10-pro-xl/common-android15-6.6-2025-10-r22/out/dist-cp1a-common
```

It produced 134 dist files, including `Image`, `Image.lz4`, `boot.img`, `vmlinux`, module archives, `system_dlkm.*.img`, `kernel-headers.tar.gz`, and `gki-info.txt`. The build completed successfully in 760 Bazel actions. Because this was an unstamped developer build, its `gki-info.txt` reported:

```text
kernel_release=6.6.102-android15-8-maybe-dirty-4k
```

That was useful as a toolchain smoke test but not ideal as the stock-comparison artifact.

A second incremental pass used Kleaf stamping with CP1A's stock Android build number:

```bash
BUILD_NUMBER=14739656 tools/bazel run --config=stamp //common:kernel_aarch64_dist -- \
  --destdir=/home/ccheever/expose-build/kernel/pixel-10-pro-xl/common-android15-6.6-2025-10-r22/out/dist-cp1a-common-stamped-ab14739656
```

That stamped build also produced 134 dist files and matched the stock kernel release string and timestamp:

```text
Linux version 6.6.102-android15-8-g6eb5b2a8c46b-ab14739656-4k (kleaf@build-host) ... #1 SMP PREEMPT Mon Jan 19 02:06:09 UTC 2026
```

Key stamped artifacts:

- `Image`: size `36665856`, SHA256 `bf0bff55b997d4af34f1c610516e8832465c4d1ecb0887b5e28a167b28c4fa56`
- `Image.lz4`: size `17239797`, SHA256 `767dc1d52f31dc1b973e1456b356768fc7c3ef5c313b66c0d787b6cad1923638`
- `boot.img`: size `67108864`, SHA256 `3eb4c5dbb9443775a94a4388c90c4aabedacbcb8ee14a92d43cdfaa778407adf`
- `vmlinux`: size `177713104`

The stamped build should be the M1 common/GKI baseline. It is still not byte-identical proof of the complete Pixel production kernel because it is a common-kernel build, not a `mustang` / Tensor G5 device-kernel build. It does, however, reproduce the stock CP1A common-kernel release metadata from public source and public Kleaf tooling.

This is not yet a complete Pixel/Tensor source match. It does not identify the `mustang` / Tensor G5 device-kernel manifest, vendor module sources, or Pixel-specific build target.

### Older local stock boot image comparison

This Mac also has the older `mustang-bd1a.250702.001-factory-c37e6f51` reference bundle. That bundle is not the LLP 0116 target stock build, so it should be used only as a comparison artifact. Running:

```bash
scripts/inspect-android-boot-kernel.sh \
  "$HOME/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-bd1a.250702.001-factory-c37e6f51/images/boot.img" \
  "$HOME/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-bd1a.250702.001-factory-c37e6f51/kernel-inspection-20260428"
```

reported:

- boot image SHA256: `d7758d0debe4b23ceef4e37241aeafd6e2f9f9f6c7fe8afd41be7da2bf06432e`
- boot header version: `4`
- kernel payload: offset `4096`, compressed size `17137652`, `lz4-legacy`
- decompressed kernel size: `36456960`
- kernel release: `6.6.82-android15-8-g55bfc90aa731-ab13641008-4k`
- Linux version build user: `kleaf@build-host`
- toolchain marker: Android clang `11368308`, LLVM `477610d4d0d988e69dbc3fae4fe86bff3f07f2b5`, LLD `18.0.0`
- boot image build fingerprint: `google/mustang/mustang:16/BD1A.250702.001/13724644:user/release-keys`
- embedded IKCONFIG: present
- `CONFIG_INITRAMFS_SOURCE=""`
- `CONFIG_BLK_DEV_INITRD=y`
- `CONFIG_MODULES=y`
- `CONFIG_MODVERSIONS=y`

The important M1 comparison is that both stock `mustang` boot images carry enough kernel provenance to drive source search without guessing, but CP1A is the active target and BD1A is only a comparison artifact.

## Implications For LLP 0116

M1 has executed the public common/GKI build path and remains open only for the Pixel/Tensor device-source question. The current public-source state identifies and builds the Android common-kernel source point for the stock CP1A `boot.img`, but does not yet provide the exact Tensor G5 / `mustang` device-kernel branch that LLP 0116 wants.

Do not substitute one of these as if it were proven:

- `android-gs-caimito-6.1-android16`
- `android-gs-tegu-6.1-android16`
- `common-android15-6.6-2026-04`
- `common-android16-6.12-2026-03`

Those may be useful comparison branches, but they do not establish a Pixel 10 Pro XL source match.

## Next Steps

1. Continue checking for a public `mustang` / `laguna` Pixel device manifest branch before treating M2 as a true Pixel/Tensor packaging path.
2. If no production branch appears, document the source-availability gap explicitly: GKI/common source is identifiable and buildable, but Pixel/Tensor device source is not.
3. Decide whether the next M2 experiment should be an intentionally incomplete common/GKI comparison artifact or should wait for device source. Do not let it masquerade as a complete Pixel production kernel.
4. If proceeding with a common/GKI comparison artifact, inject `CONFIG_INITRAMFS_SOURCE` through Kleaf from the stamped baseline and preserve the exact limitation in the build manifest.
5. Do not run a Pixel phone probe until the build manifest can say whether it is booting only common GKI, a complete Tensor device kernel, or an intentionally incomplete comparison artifact.
