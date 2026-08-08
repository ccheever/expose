# Rung 4: retire the independent rung-1 construction path

**Date:** 2026-08-07
**Lane:** N-SILVER, stage0 noncredit diagnostic
**Status:** open — decision recorded; attended spot-check passed 2026-08-08 (rung 4 complete); items 2–4 below remain
**Related:** LLP 0157 rung 4 and open question 1,
[`docs/nothing-rung1-boot-failure-investigation.md`](../docs/nothing-rung1-boot-failure-investigation.md),
[`docs/nothing-acm163-reproducible-build.runbook.md`](../docs/nothing-acm163-reproducible-build.runbook.md)

LLP 0157 open question 1 asks whether the rung-1 initramfs construction should
be fixed or explicitly retired in favour of a clean, pinned ACM-163-derived
path. This is the answer, worked entirely off-device: no phone was touched.

## Decision

**Retire it.** Rebuild the rung-1 payload through the acm-163-derived path
documented in the runbook, and stop maintaining
`tools/run-nothing-rung1-unattended-build.sh` as a route to an attended
N-SILVER run.

The decisive fact is not that the rung-1 image is broken. It is that the
alternative is now *provably* better founded, and the retirement work doubles as
the cheapest remaining diagnostic.

## The headline correction

The rung-1 image does not die while unpacking its initramfs.

Both kernels were booted under `qemu-system-aarch64 -M virt` with no phone
involved. **The "failing" kernel boots.** It unpacks its compiled-in cpio,
execs `/expose-init` as PID 1 at 2.96 s, and successfully `finit_module`s real
vendor `.ko` files out of the initramfs (`gh_arm_drv`, `smem`, `socinfo`,
`sched-walt`, `msm_dma_iommu_mapping`, …). It then reaches its own terminal
refusal because QEMU's `virt` machine has no USB device controller —
`reason=module-list-failed`, spinning on `/sys/class/udc errno=2`. Dropping RAM
from 8 GB to 2 GB changed nothing.

So three things previously believed are wrong or unsupported:

- The archive is not merely parseable, it is fully unpackable and executable.
- `noncredit_init` is not "never executed" as a property of the code; it
  executes fine given a working platform. What it never got on the phone was a
  chance to run.
- Memory exhaustion during unpack is dead as a hypothesis. Independently: the
  **booting** image-185 archive carries 46.7 MB of content against the failing
  rung-1 archive's 30.9 MB. The image that works unpacks 51% *more*.

### The second pass completes too

The runs above had no external initrd, so only the compiled-in pass ran. Both
kernels were then re-booted with the stock `init_boot` ramdisk supplied as
`-initrd`, which is the second pass that owns the terminal banner on the phone.
They behave identically:

| | failing rung-1 kernel | known-good acm-163/185 kernel |
| --- | --- | --- |
| `Trying to unpack rootfs image as initramfs...` | 2.464282 | 2.991095 |
| `Freeing initrd memory: 2432K` | 2.680576 | 3.211527 |
| `Run /expose-init as init process` | 2.957170 | 3.320797 |

No `Unpacking initramfs failed` in any of the eight logs; the overlay took
216–220 ms in all four initrd runs and the failing kernel was marginally
*faster*. 2 GB matched 8 GB. The overlay demonstrably landed: the "unable to
open an initial console" warning present in the no-initrd runs disappears in
the initrd runs for both kernels. So the second-pass overlay of the generic
ramdisk onto the built-in rootfs state is **not** intrinsically broken for the
rung-1 archive either.

The staged ramdisk is LZ4, 2,492,961 bytes, SHA-256
`a0ed83e835b60ad470ab79d21144d0d091c0ce4b5899f03c59b1e7bfcc644839`, from
`init_boot.img` (header v4, `kernel_size` 0).

### How to read the phone kmsg — a correction that matters

The unpack runs on an **async kernel thread** while T1 continues initialising
concurrently. In the QEMU logs the banner and `Freeing initrd memory` are
printed by T11; on the phone the terminal line is `[0.251884][ T84]`, likewise
not T1.

So a phone log that *ends* at the unpack banner does not implicate the unpack.
It only says output ceased while that thread happened to be the last to print.
Whatever kills the phone at ~0.25 s could equally sit on the concurrent T1
path — early driver probe, device-tree handling, memory-map or console setup.
The entire "failure localized to the initramfs" framing of the original
investigation rests on a sequencing assumption that does not hold.

Two caveats keep this from being a phone verdict: the ramdisk came from the
`2603231635` firmware archive while the phone has `2601281407` installed, and
QEMU's `virt` memory map, device tree and bootloader handoff are not the
Nothing bootloader's. It remains a strong negative for the kernel-image-and-
archive class of causes and pushes the fault toward what only the phone
supplies.

The QEMU run also settles a documented contradiction. The investigation record
first read `Trying to unpack rootfs image as initramfs...` as the second-pass
banner, then retracted that on the grounds that it "appears in every boot".
Both observations were right and the retraction was unnecessary: with no
external initrd the banner does **not** appear at all in either kernel's QEMU
log. It appears in every *phone* boot because every phone boot has the
bootloader-supplied `init_boot` ramdisk. It is the second-pass banner, and it is
also normal.

## What is actually different between the two images

Only two things reach the phone differently. Everything else was measured
identical.

**Boot header — identical.** Both unpack under the project-pinned
`unpack_bootimg` to: header version 4, `ramdisk size: 0`, `boot.img signature
size: 0`, `os version: None`, `kernel_size` equal to the `Image` size. This
kills the hypothesis that the Minisforum's unpinned Ubuntu `/usr/bin/mkbootimg`
laid the image out differently and so handed the bootloader a wrong initrd
address. It did not.

**Difference 1 — the kernel image.** Same source commit
`3637f4904cf55eb3e7eccb9d747d754a4e199740`, same clang `11368308`, and a
configuration the prior investigation diffed directly out of both images'
`CONFIG_IKCONFIG` blobs: 7,751 lines each, differing in four settings
(`PAHOLE_VERSION` 125 vs 130, `INITRAMFS_SOURCE` path, `INITRAMFS_ROOT_UID/GID`).
Built on different hosts with different `pahole` versions and, on the
Minisforum, unpinned host boot-image tools. Now QEMU-exonerated as internally
sound.

**Difference 2 — the kernel command line.** 288 characters for the known-good
lineage, **727** for rung-1. The rung-1 image appends eight extra `expose.*`
assertion tokens, two of them 64-character hex digests. The Nothing bootloader
is independently known to have opinions about the command line — it ignores
`fastboot --cmdline` overrides outright, which is how three rounds of the
original investigation were invalidated. Nothing has been proven here. But it
is now one of only two live variables, and it is the one nobody has tested.

## Why retire rather than fix

1. **The alternative is now byte-reproducible.** The image the owner physically
   felt haptics from, `17c5c941…`, was rebuilt on a second machine from pinned
   inputs and came out identical to the byte. See the runbook. The rung-1 path
   has no comparable claim.
2. **They are the same builder underneath.** Both call
   `scripts/build-nothing-phone-source-kernel-boot-probe.sh`. The rung-1 route
   is a wrapper that feeds it a different, worse-founded input set: the
   unrelated `acm-151` config lineage, `pahole` v1.30, Ubuntu's `/usr/bin`
   boot-image tools instead of the project-staged pair the fleet runbook
   mandates, and a 439-character-longer command line. Retiring the wrapper
   loses no build capability.
3. **The wrapper's unique content is largely unvalidated.** Its distinctive
   parts are the noncredit marker/manifest contract, the module-list
   validation, and the `noncredit_init` PID-1 shim. The shim has never run on
   the phone. Four rounds of fixes were applied to it under a mistaken diagnosis.
   The marker contract is the piece worth keeping and it is portable — it is
   embedded JSON at `/expose-noncredit-image.json` plus command-line
   assertions, neither of which needs this construction path.
4. **Iterating it costs the scarce resource.** Every rung-1 experiment needs
   attended N-SILVER time, which is the same resource rungs 3, 5 and 6 need.
   Two days of it produced one usable data point.
5. **LLP 0157 explicitly invites this.** Rung 4 requires either a fix or an
   explicit retirement in favour of a reproducible ACM-163-derived path. The
   latter now exists and is documented.

## The discriminating next test, if anyone wants to close the diagnosis

Do not resume bisecting the rung-1 image. Instead, **rebuild the rung-1 payload
through the pinned acm-163-derived path** — the retirement work itself — using
the short 288-character command-line shape. That single artifact splits the two
remaining variables:

- **If it boots**, the fault was in the rung-1 build environment (the acm-151
  config lineage, `pahole` v1.30, or the unpinned host tools) or in the long
  command line, and the retirement has already fixed it. One further boot with
  the long command line restored separates those two.
- **If it does not boot**, the fault is in something only the phone supplies —
  the Nothing bootloader's command-line handling, the real load addresses and
  memory map, the device tree, or the handoff itself. It is *not* the archive
  or the second-pass overlay, both of which now have clean off-device
  negatives. A content bisect would be the wrong next move; capture
  `last_kmsg` immediately, and read it for what T1 was doing rather than for
  where the async unpack thread stopped printing.

Either way it is two attended boots instead of an open-ended hunt, and the first
one is work that has to happen anyway.

## Reproducibility defects found and fixed

Reproducing image-185 exactly required fixing two real defects in
`scripts/build-nothing-phone-source-kernel-boot-probe.sh`. Both are committed.

**Locale-dependent manifest ordering.** The `builtin-initramfs.manifest` was
ordered by a bare `sort`. Under `en_US.UTF-8` glibc ignores punctuation at the
first collation level, so entries reorder relative to the C locale and the
manifest SHA-256 changes. The kernel's own `usr/gen_initramfs.sh` already uses
`LC_ALL=C sort`, so the cpio was never at risk — but the manifest hash is the
pin the evidence chain leans on. Both sorts are now `LC_ALL=C`, and the build
records `lc_all=`.

**Ephemeral module-signing key.** `certs/Makefile` regenerates
`certs/signing_key.pem` every build and embeds the derived X.509 in `vmlinux`.
A byte diff of the two 50,293,248-byte images found **exactly four differing
runs totalling 1,430 bytes**: the certificate's serial, validity dates and RSA
modulus, plus the `NT_GNU_BUILD_ID` note derived from it. Nothing else in 50 MB
differed — which is itself the cleanest possible confirmation that everything
else about the build was already deterministic. A new optional
`MODULE_SIGNING_CERTS_STATE_DIR` input pins it, and the signing key and
certificate digests are now recorded on every build so an unpinned build still
leaves enough behind to pin a later reproduction.

Setting `CONFIG_MODULE_SIG_KEY` to an absolute path also stops the
regeneration, and was measured and rejected: the config string lands in the
`CONFIG_IKCONFIG` blob and changes the image anyway.

## The genuinely fragile thing that remains

The seed `.config` and `abi_symbollist.raw` for this lineage exist **only** as
build outputs in one directory on Builder 3, `root`-owned, inside a tree that
any cleanup would delete. They are not in this repository.

This is not hypothetical fragility. It is exactly what caused the rung-1
failure: acm-163's build tuple was believed lost, an unrelated `acm-151` config
was substituted, and the resulting image never reached userspace. The files are
now mirrored to Builder 2 at the same relative path and hash-pinned in the
runbook (`35f7a57c…` and `aae6416e…`), but they are still two copies of an
untracked artifact. Deciding where they should permanently live — and whether a
212 KB kernel `.config` and a 217 KB ABI symbol list belong in the repository —
is the obvious follow-up and is deliberately left open here.

## Claim ceiling — unchanged

The module-archive mismatch is **not** resolved by any of this and must not be
reported as such. The archive remains the reviewed
`2603231635-plus-exact-2601281407-touch-haptics-config` closure against
installed build `2601281407`, mismatch explicitly acknowledged.

What reproducibility buys is narrower and worth stating precisely: the mismatch
is now *stable and auditable*. The archive contents are pinned by a manifest
SHA-256 that no longer drifts with the operator's locale, so "the same
mismatch" is a checkable claim rather than an assertion. That is a smaller
result than resolving it, and it is the only part that improved.

These artifacts remain stage0 noncredit. No LLP 0137 item 12, no LLP 0147
`DeveloperPixelProof`, no LLP 0151 credit.

## Evidence

Builder 2 `expose-builder-pixel` (`91.98.185.209`), under
`/home/ccheever/expose-build/`:

| path | contents |
| --- | --- |
| `rung4-evidence/rung4-verification.md` | the four-hash match, produced by the committed builder |
| `rung4-evidence/repro-comparison.txt` | run 1 — naive rerun, three divergences |
| `rung4-evidence/repro2-comparison.txt` | run 2 — `LC_ALL=C`, manifest now matches |
| `rung4-evidence/repro3-comparison.txt` | run 3 — absolute `CONFIG_MODULE_SIG_KEY`, rejected |
| `rung4-evidence/repro4-comparison.txt` | run 4 — staged `certs/` state, `BYTE_IDENTICAL=yes` |
| `rung4-evidence/Image.b3-reference` | the Builder 3 reference `Image`, `4434d6d4…` |
| `rung4-evidence/headers/` | both boot images and their `unpack_bootimg` output |
| `rung4-pins/certs-state/certs/` | the pinned module-signing `certs/` state |
| `probes/nothing-4a-pro/…-185.rung4-verified/` | the reproduced artifact |
| `probes/nothing-4a-pro/…-185.builder3-reference/` | the Builder 3 reference record |

Builder 1 `expose-builder-pixel-a` (`162.55.135.198`), under
`/home/ccheever/rung4-qemu/`: both kernel images, the QEMU boot logs at 8 GB and
2 GB, and the reusable `boot.sh`. The relocatable QEMU 8.2.2 prefix is at
`/home/ccheever/qemu-prefix/root` — no root was required to build it.

Read-only sources: the failing construction record at
`ccheever@100.126.225.7:/home/ccheever/n-silver-rung1/`, and the known-good one
at `ccheever@142.132.203.62:/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-exactphone-n-silver-rt6010-stock-rtp-from-acm163-185/`.
Neither was modified.

## Next actions

1. ~~Attended spot-check: boot the reproduced `17c5c941…` on N-SILVER and
   repeat one genuine tap, Exposure Sans text, and one felt RT6010 pulse.~~
   Done 2026-08-08T00:14:22Z — 21 taps, owner-observed; see
   `docs/exact-drm-pixel-runs/20260808T001422Z-n-silver-acm163-reproduced-build-attended-spotcheck.md`.
2. Rebuild the rung-1 payload through the pinned path with the short command
   line. Retirement and diagnosis in one artifact.
3. Decide where the acm-163 `.config` and `abi_symbollist.raw` permanently live.
4. Mark `tools/run-nothing-rung1-unattended-build.sh` as retired for N-SILVER
   attended runs once (2) lands, rather than deleting it — its
   marker/manifest contract and its test suite are still the reference for the
   noncredit image class.
