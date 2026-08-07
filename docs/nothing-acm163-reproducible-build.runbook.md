# Nothing N-SILVER: reproducible ACM-163-derived build path

**Date:** 2026-08-07
**Lane:** N-SILVER, stage0 noncredit diagnostic
**Status:** the reproduction is proven; the phone spot-check is outstanding.

This is the pinned construction path for the Nothing 4a Pro developer images
that have actually booted — the lineage that carried rung 1 (tap), rung 2
(Exposure Sans text), and rung 1b (felt RT6010 haptics). It exists so those
results stop depending on one builder's surviving output directories.

It supersedes the independent `tools/run-nothing-rung1-unattended-build.sh`
construction for N-SILVER attended runs. See
[`nothing-rung1-boot-failure-investigation.md`](./nothing-rung1-boot-failure-investigation.md)
and `issues/20260807-rung4-initramfs-regression.md` for why.

<!-- @ref LLP 0157#4-reproducible-known-good-build — this is the clean pinned path that rung 4 asks for; the attended spot-check consumes it directly. -->

## What "reproducible" was demonstrated to mean here

On 2026-08-07 the hardware-proven artifact
`bootimg-exactphone-n-silver-rt6010-stock-rtp-from-acm163-185` — the image the
owner felt haptics from — was rebuilt on a **different machine** from pinned
inputs and came out **byte-identical**:

| artifact | SHA-256 |
| --- | --- |
| `boot.img` | `17c5c9410e67e8b5ffea165c7a5bcefcf5906b123f5630908c8f63d837cdf816` |
| kernel `Image` (50,293,248 bytes) | `4434d6d45541774d69722c4cd11e73127b442db5adec28194a7cbe988ffb6ce8` |
| `builtin-initramfs.manifest` | `248ceaf9063f775c7fc0e89b539c5dbc0951f5a288407391eb4128a3980fad37` |
| final kernel `.config` | `06cc1a27b90f0822912ad54969e2e10e1e35cefc2d8d012858e61275bfab5e66` |

Reference build: Builder 3 `expose-builder-nothing` (Ryzen 5 3600, 12 threads),
2026-08-07T12:58:07Z.
Reproduction: Builder 2 `expose-builder-pixel` (EPYC 9454P, 96 threads),
2026-08-07T22:27:05Z, from the same absolute paths, using the command below
verbatim. Evidence: `/home/ccheever/expose-build/rung4-evidence/rung4-verification.md`.

Getting there required fixing two nondeterminism sources described below. A
naive rerun with identical declared inputs produced a *different* image.

## Pinned inputs

Every one of these must be present and hash-checked before a build is treated
as reproducing this lineage.

| input | value / SHA-256 |
| --- | --- |
| kernel source | `android-common-6.6-2025-07_r10` at commit `3637f4904cf55eb3e7eccb9d747d754a4e199740` |
| kernel source archive | `d0e33dd8fc2a1de982e3383e811ec0f67482ee14001744c94aa69943a2571e40` |
| kernel `.config` seed | `35f7a57c489497c215776d8efed374f598ac8ae77f664466f35ae83d83cbebde` |
| `abi_symbollist.raw` | `aae6416e2f45e2b354510cc8f86ef905657437143d7d7740e5d48a7b4b5b1b86` |
| stock `boot.img` | `119191c2641ab69d329200b5af3046a03e0d25e85d7b7947ec667fe6ee7377d4` |
| stock module-signing cert | `901e3b8b74caa726c418e6b646ac3fa77fcbcd900975e2acc1693e63abababb8` |
| clang | Android build `11368308` / `r510928`, binary `dc739fc44bb889146bd47732912cad457200af7de7c2fb5a7509b7a9974d6d67` |
| pahole | `v1.25` |
| `mkbootimg` / `unpack_bootimg` | project-staged pair under `$EXPOSE_BUILD_ROOT/tools/bin`, **never** Ubuntu's `/usr/bin` copies |
| `KBUILD_BUILD_USER` / `HOST` / `TIMESTAMP` | `kleaf` / `expose-d3-sgm-vblank` / `Sat Aug 16 00:04:49 UTC 2025` |
| collation locale | `LC_ALL=C` |
| module-signing `certs/` state | see [module signing key](#module-signing-key) |
| staged initramfs root | manifest `248ceaf9063f775c7fc0e89b539c5dbc0951f5a288407391eb4128a3980fad37` |

### Where the seed `.config` actually lives

The `.config` and `abi_symbollist.raw` are **not** in this repository. They live
only as build outputs at

```
$EXPOSE_BUILD_ROOT/kernel/out/android-common-6.6-2025-07_r10-bootimg-exactphone-n-silver-rust-drm-sgm-force-45s-acm-163/
```

on Builder 3, and are now mirrored to Builder 2 at the same relative path. On
Builder 3 they are `root`-owned inside an otherwise disposable output tree.

**This is the single most fragile thing about the known-good lineage.** The
2026-08-06 rung-1 failure began exactly here: acm-163's reviewed build tuple was
believed not to survive anywhere in the fleet, so an unrelated `acm-151` config
was substituted, and the resulting image never reached userspace. Treat those
two files as production inputs. Do not `make mrproper` that directory, and copy
them forward before decommissioning any builder. The hashes above are the
check.

## Why a naive rerun does not reproduce

### Locale-dependent manifest ordering

`build-nothing-phone-source-kernel-boot-probe.sh` recorded the
`builtin-initramfs.manifest` through a bare `sort`. Under `en_US.UTF-8`, glibc
collation ignores punctuation at the first level, so `54432 …` sorts before
`54 …` and the `drwxr-xr-x` directory block moves ahead of the `-rw-r--r--`
block. Under `LC_ALL=C` the byte order is used and the entries land where the
reference put them.

Only the recorded evidence hash was affected — the kernel's own
`usr/gen_initramfs.sh` already uses `LC_ALL=C sort`, so the cpio itself was
never at risk. But the manifest SHA-256 is the pin the rest of this document
leans on, so it must not depend on who is typing. Both sorts are now
`LC_ALL=C`, and the build records `lc_all=` in `inputs.txt`.

**Always export `LC_ALL=C` before invoking the builder.**

### Module signing key

`certs/Makefile` regenerates `certs/signing_key.pem` on every build when the
file is absent or older than `certs/x509.genkey`, and the derived self-signed
X.509 is embedded in `vmlinux`. That certificate was the *entire* remaining
difference between the reference and the reproduction: a byte diff of the two
50,293,248-byte `Image` files found exactly four differing runs totalling 1,430
bytes — the certificate's serial, validity dates and RSA modulus, plus the
`NT_GNU_BUILD_ID` note that follows from it. Nothing else in 50 MB differed.

Set `MODULE_SIGNING_CERTS_STATE_DIR` to a directory holding a prior build's
`certs/` state — exactly these five files, copied with mtimes preserved:

```
x509.genkey
signing_key.pem
.signing_key.pem.cmd
signing_key.x509
.signing_key.x509.cmd
```

The builder copies them with `cp -p` into `$KERNEL_OUT/certs` and refuses to
proceed if `x509.genkey` is newer than `signing_key.pem`, because that ordering
is what stops `if_changed` from regenerating the key. The reference state is
staged on Builder 2 at `$EXPOSE_BUILD_ROOT/rung4-pins/certs-state/certs`, key
SHA-256 `d4fef0eea5e1b1442455df5783d0fda11f7348fe95d778c478551cc1e7e02a5f`.

Two things that look like fixes and are not:

- **Do not** set `CONFIG_MODULE_SIG_KEY` to an absolute path. It works — the
  key stops being regenerated — but the config string lands in the
  `CONFIG_IKCONFIG` blob, which is inside the image, so the image changes
  anyway. This was measured, not assumed.
- **Do not** `touch` the staged files into the right order. If the ordering is
  wrong the staged state is wrong; fail instead.

The private key is deliberately **not** committed to this repository and is
never copied into a probe output directory. Only its SHA-256 is recorded. The
build now always records `module_signing_key_pinned`,
`module_signing_key_sha256`, `module_signing_cert_sha256` and
`module_signing_cert_fingerprint` in `inputs.txt` and `manifest.txt`, so an
unpinned build still leaves behind enough to pin a later reproduction.

For this noncredit diagnostic lane, reusing one key costs nothing:
`CONFIG_MODULE_SIG_PROTECT` is disabled and `CONFIG_MODULE_SIG_FORCE` is unset,
so signatures are not enforced. A future qualification lane should decide
deliberately whether it wants the ephemeral key back; that decision belongs to
LLP 0137's contract, not here.

## The command

Run on Builder 2 (`expose-builder-pixel`, the Nothing-primary compile lane) from
a clean checkout. Substitute `$LABEL` for a new artifact.

```sh
export LC_ALL=C LANG=C
export EXPOSE_BUILD_ROOT=/home/ccheever/expose-build
BR=$EXPOSE_BUILD_ROOT
BASE=bootimg-exactphone-n-silver-rust-drm-sgm-force-45s-acm-163
LABEL=bootimg-exactphone-n-silver-rt6010-stock-rtp-from-acm163-185

export PATH="$BR/tools/bin:$PATH"          # project mkbootimg ahead of /usr/bin
export LABEL
export KERNEL_BASE_DIR=$BR/kernel/android-common-6.6-2025-07_r10
export KERNEL_COMMIT=3637f4904cf55eb3e7eccb9d747d754a4e199740
export KERNEL_CONFIG=$BR/kernel/out/android-common-6.6-2025-07_r10-$BASE/.config
export ABI_SYMLIST=$BR/kernel/out/android-common-6.6-2025-07_r10-$BASE/abi_symbollist.raw
export CLANG_DIR=$BR/prebuilts/clang/host/linux-x86/clang-prebuilts-11368308/clang-r510928
export SYSTEM_TRUSTED_KEYS=$BR/firmware/nothing-4a-pro/module-signing-certs/from-stock-kernel/cert-00-020a9b00.pem
export MODULE_SIGNING_CERTS_STATE_DIR=$BR/rung4-pins/certs-state/certs
export BUILTIN_INITRAMFS_DIR=$BR/initramfs/nothing-$LABEL/root
export DISABLE_MODULE_SIG_PROTECT=1
export KBUILD_BUILD_USER=kleaf
export KBUILD_BUILD_HOST=expose-d3-sgm-vblank
export KBUILD_BUILD_TIMESTAMP='Sat Aug 16 00:04:49 UTC 2025'
export MAKE_JOBS=48
export BOOT_CMDLINE_APPEND="rdinit=/expose-init init=/expose-init expose.probe=$LABEL panic=30 ramoops.mem_address=0xaffbff000 ramoops.mem_size=0x400000 ramoops.record_size=0 ramoops.console_size=0x200000 ramoops.pmsg_size=0x200000 ramoops.ftrace_size=0 ramoops.mem_type=2"

scripts/build-nothing-phone-source-kernel-boot-probe.sh \
    "$BR/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/image-boot/boot.img" \
    "$BR/probes/nothing-4a-pro/$LABEL"
```

The staged initramfs root itself is produced by
`scripts/build-nothing-phone-exact-rung1b2-from-acm163.sh`, which carries its
own SHA-256 constants for every payload it installs on top of the acm-163 root.
That script is the payload layer; this document is the image layer.

## Keep the command line short

The boot header the phone consumes is byte-structurally identical between the
booting and non-booting lineages — header version 4, `ramdisk_size` 0, boot
signature size 0, `kernel_size` equal to the `Image` size. The two things that
actually differ are the kernel image and **the command line**: 288 characters
for the known-good lineage against 727 for the rung-1 image, which appended
eight extra `expose.*` assertion tokens including two 64-character hex digests.

Nothing has been proven about that difference, but the Nothing bootloader is
already known to have opinions here — it ignores `fastboot --cmdline`
overrides entirely. Until someone measures it, keep new artifacts near the
288-character shape and carry long assertions inside
`/expose-noncredit-image.json` rather than on the command line.

## Verification after any build

```sh
sha256sum $OUT/boot.img
grep -E '^(replacement_kernel_sha256|builtin_initramfs_manifest_sha256|final_kernel_config_sha256|module_signing_|lc_all|pahole_version)' $OUT/manifest.txt $OUT/inputs.txt
```

For a build that claims to reproduce image-185, all four hashes in the table at
the top must match exactly. For a new artifact, record the four values so the
next reproduction has a target.

## Claim ceiling

This path produces **stage0 noncredit diagnostic** artifacts. Reproducibility
does not raise that ceiling.

The module archive remains the reviewed
`2603231635-plus-exact-2601281407-touch-haptics-config` closure against
installed build `2601281407`, with the mismatch explicitly acknowledged.
Reproducing the image bit-for-bit makes the mismatch *stable and auditable* —
the archive contents are now pinned by a manifest hash that no longer drifts
with the operator's locale — but it does not resolve it. It does not claim LLP
0137 item 12, LLP 0147 `DeveloperPixelProof`, or LLP 0151 credit.

## Outstanding

The reproduced artifact is waiting on Builder 2 at

```
ccheever@91.98.185.209:/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-exactphone-n-silver-rt6010-stock-rtp-from-acm163-185.rung4-verified/boot.img
```

Copy it to the host that physically owns N-SILVER and verify its SHA-256 there
before booting; builds never run on the phone-owning host.

The reproduction is a machine result. It has not yet been booted. The attended
spot-check is to `fastboot boot` the reproduced
`17c5c9410e67e8b5ffea165c7a5bcefcf5906b123f5630908c8f63d837cdf816` on N-SILVER
and repeat one genuine `fts_ts` tap, Exposure Sans text, and one felt RT6010
pulse. Because the artifact is byte-identical to the image that already
produced all three on 2026-08-07, that run is a confirmation, not a new
experiment — but the rung is not complete without it.
