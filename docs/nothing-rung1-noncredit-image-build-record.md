# Rung 1 Noncredit Diagnostic Image — Build Record

**Date:** 2026-08-05
**Lane:** N-SILVER (owner decision, LLP 0157 §Owner decisions — not the credited
`N-CLEAR` lane)
**Status:** **FAILED HISTORICAL TUPLE — REBUILD/REBIND REQUIRED.** Cycle 4
returned unqualified **`READY`** for the third image tuple, but the 2026-08-06
attended boot returned to the bootloader in about 15 seconds without exposing
CDC ACM. The source/image/profile freeze is reopened and independent profile
review is **UNSATISFIED** pending a replacement tuple.

This records the latest boot image assembled for [LLP 0157](../llp/0157-visceral-checkpoint-ladder.plan.md)
rung 1, "tap the counter with a real finger." It was produced by
`tools/noncredit-boot-assembler` under the separated noncredit contract, not by
the LLP 0137 qualification builder. It is admissible only to the unchanged,
bounded attended procedure whose live gates remain pending at the phone.

## Two rejected builds and the real defect

The image SHA-256
`264e12b03fba51297b658ae52ace37b7a75b7f9583269600aab4250e4d1dfa5f`
built from Expose commit
`c9266e908f32c43b488de58f5671c3736fb6e575` is **void**. It remains recorded
only as a rejected predecessor and must not be used.

Independent profile review returned **`NOT READY`** because that image embedded
a 103-byte, six-entry `/expose-focaltech-touch-modules.load` (SHA-256
`970d893a3b80c8321c15f3320cd798b07429ef7dd1e04a436e8df14366676b9d`)
while staging only three named modules under `/expose-extra-modules/`. The
other three were already loaded by the recovered D3 list at positions 170,
147, and 14. The mismatch guaranteed failure when init looked for files absent
from the image.

The first finding was acted on in commit
`15ed5e7f280612baba22273bf2c6328003c364f6`, and both the image and comparison
report were rebuilt. The second independent review found that remediation was
cosmetic: `cmd_load_focaltech_touch_chain` still used a compiled-in six-entry
array and never read `/expose-focaltech-touch-modules.load`. Thus the image
would still attempt `panel_event_notifier.ko`, `hapticdrv.ko`, and `bootinfo.ko`
from `/expose-extra-modules/`, where they were not staged. Those modules are
already loaded by the recovered D3 list at positions 170, 147, and 14. The
second review returned **`NOT READY`**, so this second tuple is also void.

That second void tuple's image SHA-256 is
`cabf3caf16ccd958c7e5358109ff140d5077b77c5579152637ff897abeb856f5`.
Keeping it distinct from the `264e12b0…` tuple preserves the useful result that
two reviews found the same underlying defect at different depths: first the
staged-file/list mismatch, then the compiled loader that ignored the cosmetic
list correction.

The third build makes the three-entry read-only file drive the runtime order,
trims the compiled allowlist to those same three modules, and enforces
assembly-time equality across the compiled allowlist, runtime list, and staged
touch modules. The third independent review examined this tuple's repository
bindings but returned **`NOT READY`** because the attended runbook still pinned
the first void tuple. After that operator-layer drift was repaired and a
profile/runbook/build-record equality check was added, cycle 4 examined the
exact third tuple and returned unqualified **`READY`**.

The attended run exposed a deeper defect outside the payload branches cycle 4
reviewed. `noncredit_init.c` traversed the recovered 171-entry D3 list once and
returned to the bootloader on the first `finit_module` refusal. The D3 init
that established the golden behavior traversed that same dependency-sensitive
list in four retry passes. The list is therefore valid under supplier retry,
not a strict dependency order. Because the shim also gated the runtime that
created CDC ACM, its kmsg/pmsg-only terminal reason was invisible to the host.
The first replacement source added conservative multi-pass loading and tried
to create ACM before marker validation, but source comparison against the
working runtime found that the successful path treats the UDC as a later,
polled readiness surface and uses a more complete configfs and `/dev` setup.
The shim's pre-validation attempt did not reproduce that ordering or readiness
contract. It also wrote plain text to `/dev/pmsg0`, unlike the Android-framed
records the working runtime exposes through `adb logcat -L`.
The current replacement source keeps validation before all module insertion,
loads with the same conservative passes, then requires shim-owned ACM binding
before runtime handoff. Pre-module refusals use fsynced Android pmsg framing as
the no-handoff, no-root-stock fallback. This record cannot bind those new bytes
until a replacement image exists.

## Frozen-candidate artifact

| Field | Value |
| --- | --- |
| Name | `n-silver-rung1-exact-touch-v1-noncredit-diagnostic.noncredit-diagnostic.boot.img` |
| Size | 100,663,296 bytes |
| SHA-256 | `5b754197b4d1b8872c7f5d035513939d61294d17c7b57fab89475105e0a4fca3` |
| Header | Android boot v4, `ramdisk_size=0` — initramfs compiled into the kernel |

## Bound identities

| Input | Identity |
| --- | --- |
| Expose | commit `76229b88365e80fa2e134c667df377c4638d9fcf`; tree `c4bb59ee35b11d5ed6723aeedd7d8ccee49e8f6c` |
| Exact | `fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f` (pristine, zero dirty) |
| Kernel source | `3637f4904cf55eb3e7eccb9d747d754a4e199740`, clean detached worktree |
| Clang | `clang-r510928` build `11368308` — version string byte-identical to `acm-163`'s banner |
| Module archive | `FroggerPro_B4.1-260323-1635` |
| Reviewed module list | `a3dee548fc3120f55bede4081351a540acd599554170959e3cffb3d104a52935` |
| Stock signing cert | `901e3b8b…babb8`, matching the SHA recorded in LLP 0114 |
| Golden reference | `exactphone163.img`, `0331cc6c…77ee` |
| Comparison report | `f835422c829fab29f0cbd4cbc58ec2ad060ee01678cb51db5844419d9eb58732` |
| Comparison policy | `f8b675ab66fed4a33bce112dd50672eea4d81578168034a1589542bc702a4aad` |
| Ledger implementation | `89ade1cae60d6ebcfae55348580a80c2da045057d9163f6ac36aed6fec9eee80` |
| Comparison result | `equivalent=false`; 193 explained; 13 unexplained; 0 unused |
| Independent profile review | **UNSATISFIED — cycle 4 remains the historical review of this failed tuple; the replacement loader/image/profile binding requires a new independent review. Transcript: [`tools/llp0151/n-silver-rung1-exact-touch-v1/reviews/cycle-4.md`](../tools/llp0151/n-silver-rung1-exact-touch-v1/reviews/cycle-4.md)** |

## Independent review record

The frozen record retains all four review transcripts and all three
**`NOT READY`** findings:

| Cycle | Verdict | Tuple or binding examined | Transcript |
| --- | --- | --- | --- |
| 1 | **`NOT READY`** | Expose `c9266e908f32c43b488de58f5671c3736fb6e575`; image SHA-256 `264e12b03fba51297b658ae52ace37b7a75b7f9583269600aab4250e4d1dfa5f`; staged-file/load-list mismatch | [`cycle-1.md`](../tools/llp0151/n-silver-rung1-exact-touch-v1/reviews/cycle-1.md) |
| 2 | **`NOT READY`** | Expose `15ed5e7f280612baba22273bf2c6328003c364f6`; image SHA-256 `cabf3caf16ccd958c7e5358109ff140d5077b77c5579152637ff897abeb856f5`; compiled loader ignored the corrected list | [`cycle-2.md`](../tools/llp0151/n-silver-rung1-exact-touch-v1/reviews/cycle-2.md) |
| 3 | **`NOT READY`** | Third tuple, but the attended runbook still bound cycle 1's void identities | [`cycle-3.md`](../tools/llp0151/n-silver-rung1-exact-touch-v1/reviews/cycle-3.md) |
| 4 | **`READY`** | Expose `76229b88365e80fa2e134c667df377c4638d9fcf`; image SHA-256 `5b754197b4d1b8872c7f5d035513939d61294d17c7b57fab89475105e0a4fca3` | [`cycle-4.md`](../tools/llp0151/n-silver-rung1-exact-touch-v1/reviews/cycle-4.md) |

Cycle 4 freezes only that exact tuple and reviewed operator contract. It does
not record a boot, re-attestation, fresh runtime identity, owner tap, evidence
outcome, or ledger closure.

## The `acm-151` substitution

`acm-163`'s reviewed build tuple does not survive anywhere in the fleet — no
out-tree, config, or ABI symbollist on the Minisforum, either Hetzner builder,
or the Mac. The owner authorized substituting `acm-151`'s.

The substitution is better founded than it sounds. `acm-151` uses the **same
clang build 11368308**, and its `include/config/kernel.release` is
`6.6.92-android15-8-g3637f4904cf5-ab13944661-4k+` — **identical to `acm-163`'s
banner**. Same kernel commit, same compiler, same release string.

The shared kernel tree carries a `bootimg-kprint-002` debug printk in
`start_kernel`. A clean worktree was used instead, because that string is
**absent from the golden image** — `acm-163` was built without it.

## The module contract was recovered, not authored

`acm-163` compiles its initramfs into the kernel, so extracting it yields the
files the successful D3 run actually used — including `/expose-modules.load`
itself. The 171-entry base is byte-identical to the recovered file; it is not a
reconstruction.

The owner blessed a three-module touch delta, carried separately in
`/expose-focaltech-touch-modules.load` so the recovered contract stays visibly
unmodified: `touchpanel_event_notify.ko`, `spi-msm-geni.ko`, `ft3683g.ko`.
The frozen-candidate image's file is 54 bytes with SHA-256
`090457d4cb5b411ed5b266250dba7e010fb023cbe239b215308d10744c846af5`
and names exactly those three staged modules. The image stages exactly those
three touch modules plus the SGM helper `expose_sgm_force_regulators.ko`.

In the frozen-candidate build, the payload fully preparses this file before the
first insertion, accepts only the three compiled allowlist entries, rejects
duplicates or omissions, and uses the file's order for insertion rather than
a compiled-in order. The build
parses the same compiled allowlist and fails before assembly unless it equals
both this file and the actual staged touch-module set.

The payload binary is genuinely rebuilt on the Linux host in this artifact.
The earlier local verification could not compile `expose-tool.c` because macOS
lacks `sys/prctl.h`; its behavior was therefore unverified by compilation when
the loader fix was first reported.

Ordering is load-bearing and satisfied by construction. `msm_drm.ko` is last in
the recovered list, so appending touch after it guarantees the DRM panel exists
before `ft3683g` probes — otherwise the driver binds and its IRQ stays silent,
per [the FocalTech findings](./nothing-focaltech-touch-driver-findings.md).

## Comparison against `acm-163`

`equivalent: false` — 193 explained, **13 unexplained**, 0 unused explanations.
The frozen-candidate report contains the **same 13 difference IDs** the owner
reviewed and accepted; none was added, removed, or changed. Each traces to the
same deliberate decision:

| Difference | Why |
| --- | --- |
| `added:/expose-drm-probe`, `removed:/drm-probe` | Rename, two halves of one change |
| `removed:/expose-drm-presenter` | Superseded by the Exact host |
| `added:/expose-exact-native-host-gate` | The Exact host, new for this rung |
| `expose_sgm_force_regulators.ko` mode/sha/size | Rebuilt against this kernel |
| `expose-init:size` | The noncredit init variant |
| `expose-modules.load` mode/sha/size | The reviewed contract replaces the recovered file |
| `expose-rc:size` | Rung-1 payload recipe |
| `expose-tool:size` | Rebuilt |

Two properties of the report worth preserving:

- The scoped mode rule covers only regular `.ko` files under `/lib/modules/`
  transitioning `0644`→`0444`. It deliberately does **not** absorb
  `/expose-extra-modules/…:mode` or `/expose-modules.load:mode`, which still
  surface as unexplained. The bound holds.
- `unused_explanations: 0`, so the policy describes only differences that
  actually occur. Stale explanations fail the run.

## What the comparison caught

Four defects that reached or would have reached a device:

1. **Missing `/dev`, `/proc`, `/sys`.** Stage0 mounts devtmpfs, procfs and
   sysfs; mounting onto a nonexistent directory fails quietly. On device this
   most likely presents as a dark panel with no ACM output — during an attended
   run, the worst place to find it.
2. **Initramfs packed with builder ownership.** All 192 entries were uid/gid
   1000 against the golden's 189 at 0. `CONFIG_INITRAMFS_ROOT_UID=0` reads like
   "own everything as root" and is inert — it maps files owned by *that* uid to
   root, so `0` is a no-op.
3. **The wrong signing certificate.** `acm-151`'s generated key was initially
   supplied where the stock trusted cert belongs. That builds cleanly and then
   refuses every vendor module on device.
4. **Single-pass loading plus gated evidence.** The executed shim aborted on a
   retryable supplier miss in a list proven only under multi-pass loading, then
   wrote the reason solely to kmsg/pmsg while gating the runtime-owned ACM
   endpoint. The first source correction still placed ACM before the working
   path's module/readiness sequence and wrote unframed pmsg bytes. The corrected
   order is validation, conservative module passes, bounded UDC wait, required
   shim ACM bind, then runtime adoption; Android-framed pmsg preserves reasons
   that occur before ACM is reliable. The failed phone run had no host-readable
   reason.

## Limits

- **N-SILVER, not credited.** LLP 0151 pixel credit requires `N-CLEAR`.
- **No item-12 qualification claim.** The image asserts this positively in
  `/expose-noncredit-image.json` and in its own name.
- **Device attempt failed before handoff.** `fastboot boot` reported success,
  then the phone returned to the bootloader in about 15 seconds. No ACM node
  appeared, so the run produced no operator-readable reason and never reached
  touch observation.
- **Build provenance is `2603231635` against an installed `2601281407`**, the
  same transfer assumption carried by the FocalTech and haptics findings.
- **The image bytes and structural-comparison report are off-repository.** A
  repository-only reviewer cannot confirm the pinned image SHA-256 was
  produced by exactly the reviewed source or directly inspect the report.
- **The profile-pin test is manually invoked.** The repository has no CI
  aggregator for its device-lane `test-*.sh` scripts, so
  `scripts/test-n-silver-rung1-profile-pins.sh` is not wired into one. Cycle 4
  ran it directly and it passed.
- **The LLP 0151 successor profile is no longer frozen for execution.** Its
  old tuple remains historical evidence at
  `tools/llp0151/n-silver-rung1-exact-touch-v1/README.md`; rebuild, identity
  rebinding, structural comparison, and independent review are live gates.
