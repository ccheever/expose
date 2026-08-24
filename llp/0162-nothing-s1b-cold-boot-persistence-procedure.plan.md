# LLP 0162: Nothing S1b Cold Boot And Persistence Procedure

**Type:** Plan
**Status:** Active
**Revised:** 2026-08-23 (candidate 012 completed the untethered cold boot; exact stock restored)
**Systems:** Storage, Boot, Stage0, Display, Recovery, Operations, Device Support
**Author:** Charlie Cheever / Claude
**Date:** 2026-08-08
**Related:** LLP 0106, LLP 0107, LLP 0112, LLP 0113, LLP 0114, LLP 0120, LLP 0122, LLP 0126, LLP 0137, LLP 0151, LLP 0157, `docs/nothing-rootfs-target-decision.md`, `docs/nothing-acm163-reproducible-build.runbook.md`, `docs/d6-on-device-shell-demo.md`, `issues/20260807-rung4-initramfs-regression.md`

## Summary

This Plan is the concrete, reviewable procedure for LLP 0157 rung 7 — the
first cold power-on into Expose with on-device state surviving a physical
power cycle — on the Nothing Phone (4a) Pro. It exists because LLP 0157's
Governance section says rung 7's flash "requires the S1b machinery and
explicit owner authorization, **not this Plan**", and because the owner's
in-principle authorization was recorded with the explicit rider that "the
concrete procedure should still be reviewed before it runs."

The original 2026-08-08 revision was written entirely on paper. Stage 7a has
since run to completion, and §6.5 records the completed N-BLACK-CASE stage-7b
session: live baselines, exact artifacts, temporary validation, sole
`boot_a` write, host-command-free cold boot, and exact-stock restore.

Its central recommendation is to **split rung 7 into two stages** and to run
only the first one under the authority that already exists:

- **Stage 7a — S1b persistence proof.** Writes only the `metadata` partition,
  from a temporarily `fastboot boot`-supplied Expose image. No boot-chain
  partition is written. This is exactly what LLP 0120 S1b requires and exactly
  what `docs/nothing-rootfs-target-decision.md` was approved for.
- **Stage 7b — untethered cold boot.** Installs the Expose image to `boot_a`
  so that pressing power alone reaches Expose. This is what rung 7's headline
  observable ("Power on reaches Expose without the tether") literally
  promises, and it is **outside** the scope of the approved rootfs target
  decision record, which states the D6 boot is `fastboot boot`-supplied and
  that "no boot-chain partition write accompanies the rootfs write."

Both stages are specified below. Stage 7a completed on N-SILVER on 2026-08-12.
On 2026-08-23 the owner explicitly directed the project to achieve rung 7b on
N-BLACK-CASE. That instruction authorizes the device-specific `boot_a`
flash/restore sequence in §6.5; it does not authorize any other partition or
unit. The owner supplied the attended on-panel observation on 2026-08-23/24
UTC, and the device was immediately returned to exact stock.

## 1. Scope and claim

### What S1 completion requires

Per LLP 0120 §S1 and LLP 0157 rung 7, S1 is incomplete until **all** of the
following hold on one unit:

1. A marker file is written to the chosen on-device rootfs target **from the
   visible Expose surface on the phone's own display**, not from the host and
   not from stock Android.
2. The device is rebooted, and the marker reads back.
3. The device is **physically power-cycled** (power removed, device off, then
   powered on again), and the marker reads back again.
4. The readback is performed **from the Expose surface**, not only from stock
   Android (LLP 0120 S1b task 10).
5. If the boot image is host-supplied, the documented Expose boot path is
   re-entered after the power cycle before the marker is checked (LLP 0120
   §Explicit allowances).

<!-- @ref LLP 0120#s1-writable-persistent-rootfs — S1b tasks 5–10 are the operative acceptance list; this Plan is their Nothing-lane instantiation. -->

### What this Plan claims

Stage 7a is complete on N-SILVER. Stage 7b is complete on N-BLACK-CASE under
the owner's 2026-08-23 device-specific direction: the sole persistent
`boot_a` write, host-command-free untethered power-on, owner on-panel
observation, and exact-stock restore all passed. §6.5 records the evidence.

Charlie's recorded authorization — "It's fine whenever you want to do it. I
got these phones for this purpose." — is scoped by LLP 0157 to the *lane*:
Nothing S1b persistence. LLP 0157 states in the same paragraph that it "does
**not** relax how", and names the serialize-one-unit-first rule, LLP 0107
evidence discipline, LLP 0113 recovery mapping, and the `metadata` target as
still governing, and says the concrete procedure should still be reviewed.
**This document is that procedure, and it goes to Charlie for review before
any step runs.**

### What this Plan explicitly does not authorize

- Stage 7b on any unit other than N-BLACK-CASE. The approved target-decision
  record still assumes no boot-chain write, and the 2026-08-23 instruction is
  device- and rung-specific.
- Any write to `userdata`, `super`, `persist`, `modemst*`, `fsg`, `frp`,
  calibration or IMEI partitions, or any GPT modification.
- Any `init_boot` write. LLP 0113 §Things To Avoid still treats persistent
  `init_boot` flashing as non-routine, and LLP 0106 is the record of what
  happened last time.
- Any EDL / `9008` operation as a planned step. EDL appears here only as a
  fallback (§8.4), and LLP 0157 explicitly reads the owner's authorization as
  **not** blanket authority for EDL operations.
- Any Pixel-lane work. LLP 0120 gates Pixel S1 separately on S0.P and a
  Pixel-specific target/recovery decision.
- Any claim of LLP 0151 credited-pixel status, LLP 0137 item 12, or
  `DeveloperPixelProof`. The image lineage this Plan flashes from carries an
  acknowledged module-archive mismatch and remains **stage0 noncredit**.

### What governs, and what does not

<!-- @ref LLP 0157#7-cold-boot-and-persistent-rootfs — rung 7 names its governance explicitly; recording it here prevents the recurring 0137-Gate-A misattribution. -->

Governing: LLP 0120 S1a/S1b, `docs/nothing-rootfs-target-decision.md`, LLP
0107 persistent-write evidence discipline, LLP 0113 recovery ambiguity, LLP
0151's human stop boundary, LLP 0126 serial-pinning rules.

**Not** governing: LLP 0137 Gate A. Gate A is the vendor-island ladder (Gate A
authorizes building an island from static analysis; Gate B0 is the first gate
permitting vendor-island userspace to execute; B1 authorizes creditable
execution). Gate A-0 is the separate lawful-provenance and flash-authority
determination. Neither is a precondition for this rung, and neither is
satisfied by it.

## 2. The visible-shell problem, stated plainly

**Neither Nothing unit today has a visible Expose *shell*.** This is the
single largest gap between rung 7 as written and the fleet as it stands, and
it must be resolved before an attended session is scheduled.

| Unit | Visible Expose output on its own panel | Interactive Expose shell | Metadata rootfs write proven |
| --- | --- | --- | --- |
| N-CLEAR | **No** — D3 on the integrated shell path is the standing blocker | **Yes** — D4 run `011`, 2026-05-04, USB keyboard plus all four shell commands | **Yes** — seed written, survived stock recovery |
| N-SILVER | **Yes** — Exact UI, real text, live touch, haptics, Glyph, on a pinned reproducible lineage | **No** — no keyboard shell on this lineage | **No** — not demonstrated |

So N-CLEAR has a shell nobody can see, and N-SILVER has a surface with no
shell. Rung 7 needs both at once.

Two ways to close it:

- **A. Extend the N-SILVER surface.** Add a touch-driven `MARK` / `READMARK`
  affordance to the existing Exact/stage0 surface: a genuine `fts_ts` tap
  writes the marker to `metadata`, and the read-back value is rendered on the
  panel in Exposure Sans. Small delta on a byte-reproducible, hardware-proven
  lineage.
- **B. Make N-CLEAR's shell visible.** Requires the D3 fix to transfer.

Option A satisfies LLP 0157 rung 7 ("a marker is written and read back from
the visible Expose shell") and LLP 0120 S1b task 10 ("verify the marker from
the Expose shell, not only from stock Android"). It does **not** satisfy LLP
0120's D6 Interactive Text Input Contract, which requires typed characters,
per-keystroke echo, and Enter. That contract belongs to D6 and to N-CLEAR's
D4 lane; this Plan does not claim it. **Owner call — see §10, Q2.**

## 3. Unit selection

LLP 0120 S1b task 5: "Serialize the first destructive write per device family.
One unit goes first; recovery is verified before replicating."

That rule has arguably already been consumed for the Nothing family: N-CLEAR
went first, its `/metadata/d6` seed was written, and a later durable readback
proved the seed survived stock recovery. Under a strict reading, replication
to a second unit is therefore permitted. Under a conservative reading, the
"recovery verified" half was verified for *file-level writes into a live
metadata filesystem*, not for the erase-based rollback path (§8.2), which has
not been exercised on any Nothing unit. **This Plan adopts the conservative
reading and treats N-SILVER as a first write in its own right.**

### Recommendation: run stage 7a on N-SILVER — owner call

Serial `00339362A000940`, host `build-machine` (Tailscale `100.126.225.7`).

Rationale for:

1. **It is the only unit that can produce the observable.** Rung 7's success
   condition is a human seeing persisted state on the phone. N-SILVER has
   proven visible Exact output, real text, and genuine touch, all on the
   pinned reproducible acm-163 lineage. N-CLEAR's blocker is the ~150-run D3
   wall. Routing rung 7 to N-CLEAR makes rung 7 depend on solving D3 first.
2. **The image lineage is N-SILVER's.** The pinned runbook is explicitly
   "N-SILVER, stage0 noncredit diagnostic". The exact `2601281407` touch,
   haptic, and Glyph modules came from N-SILVER's own `vendor_dlkm` recovery
   archive. Moving the lineage to N-CLEAR is a new integration, not a
   transfer.
3. **The rung-1 precedent points the same way.** LLP 0157: "Rung 1 runs on
   N-SILVER first. Not the credited N-CLEAR lane... a first touch attempt is
   the wrong thing to spend the credited lane on." A first destructive write
   is a stronger version of the same argument.
4. **N-SILVER has a passed `boot_a` flash/restore drill** (2026-04-28, LLP
   0114 / LLP 0107), which is the precondition that would eventually matter
   for stage 7b.
5. **Nothing of unique value lives on N-SILVER's `metadata`.** The
   `/expose-metadata/aconfig/` evidence writers are the N-CLEAR D4 lane's, not
   N-SILVER's — to be confirmed as pre-flight step P7.

Rationale against, stated honestly:

1. **The sign-off names Clear.** `docs/nothing-rootfs-target-decision.md` is
   signed `APPROVE CLEAR METADATA` and closes with "Approval applies only to
   the metadata target on the unit named in the run capsule." The same
   document also says, three sections earlier, "the demo can move to silver or
   pink and the same FBE consequence applies on that unit." These two
   statements are in tension. Running on N-SILVER needs Charlie to say which
   he meant. **Owner call — §10, Q1.**
2. **N-CLEAR is the credited lane** (LLP 0151). Persistence proven on
   N-SILVER earns no LLP 0151 credit and will have to be repeated on N-CLEAR
   later. That is the same noncredit posture rungs 1–4 already operate under,
   and LLP 0157's open question 8 ("At what checkpoint should N-SILVER's
   noncredit diagnostics transfer to the credited N-CLEAR lane?") is still
   open. This Plan does not answer it and should not be read as answering it.

### A cheap discriminator that may change the answer

Before committing rung 7 to a lane, one **non-destructive, temporary-boot**
N-CLEAR run may be worth its attended time. N-CLEAR image `062`
(2026-04-29) already loaded `msm_gpi.ko` and `i2c-msm-geni.ko`, bound
SGM38120 at `0-0035`, and held `SGM_L1M/L2M/L3M/L4M/L7M` at `use=1, open=1`
through an accepted RM69260 commit — which is the exact configuration that
lit N-SILVER's panel on 2026-08-04. That run was judged a failure on
`num_bl_frames=0`, and `num_bl_frames` was subsequently proven not to track
emission on this self-emissive AMOLED. **N-CLEAR may already have had a lit
panel with nobody looking at it.** An attended repeat of the SGM-force display
path on N-CLEAR is a `fastboot boot`, no-write, ordinary-authority run that
would settle open question 8 cheaply. It is a recommendation, not part of this
procedure's critical path.

## 4. Pre-flight verification steps

Every item below is a fact this Plan could **not** establish from the
documents. None may be guessed at run time. All are read-only or host-side.

| # | Item | Why it is not known | How to establish |
| --- | --- | --- | --- |
| P1 | N-SILVER `metadata` partition size and block path | Measured only on N-CLEAR (`0x4000000` / 64 MiB, `sda11`) | `fastboot -s 00339362A000940 getvar partition-size:metadata`; confirm `/dev/block/by-name/metadata` from stage0 |
| P2 | N-SILVER stage0 can mount `metadata` **rw** as f2fs | Proven on N-CLEAR runs 194/195 only | Read-only mount first in a `fastboot boot` dry run, then rw, both bounded |
| P3 | Current contents of N-SILVER `/expose-metadata/**` | Unknown; the `aconfig/` writers are the N-CLEAR lane's | Listing + per-file sha256 from the same dry run |
| P4 | Whether `fastboot erase metadata` works on this unit and this bootloader | Never exercised on any Nothing unit | Do not test speculatively; treat as unproven and see §8.2 |
| P5 | Fresh N-SILVER stock `boot_a` readback and its sha256 | The runbook's stock `boot.img` `119191c2…` is from the **2603231635** archive, not N-SILVER's installed **2601281407** | Serial-pinned readback of N-SILVER's own `boot_a`, hashed, staged on the phone-owning host. **Required before stage 7b; not required for 7a** |
| P6 | Whether the gitignored 2026-04-14 N-SILVER Firehose readback under `roms-etc/` is complete enough to serve as a restore set | It is recorded as covering slot-A `boot_a`, `vendor_boot_a`, `dtbo_a`, the `vbmeta` trio, `xbl_a`, `misc`, and `metadata`, **missing `init_boot_a` and `super`** | Inspect on the host that holds it; `roms-etc/` is gitignored and invisible to repo search |
| P7 | Whether any live D4/E1 workstream depends on `/expose-metadata/aconfig/` content surviving | The target-decision record requires scheduling the first destructive run when nothing does | Check the D6 board and lane docs, and confirm with the owner |
| P8 | How a pre-write `metadata` snapshot leaves the device | See §7.2 — this is a real, unresolved gap | Owner call, §10 Q3 |
| P9 | The physical state of N-SILVER's bench (Cynthion inline topology, cabling) | The N-SILVER lane doc's topology notes are from 2026-05-11 and predate all rung 1–4 work | Read-only inventory from `build-machine` before the session |

## 5. Image, artifacts, and their provenance

### 5.1 What gets built

One new artifact, image **188** by the working numbering, built from the
pinned path in `docs/nothing-acm163-reproducible-build.runbook.md` with
`LC_ALL=C` and the staged module-signing `certs/` state. It is the image-187
Glyph payload plus a persistence layer:

- mount `/dev/block/by-name/metadata` rw as f2fs,
- create `/expose-metadata/d6/` per the target-decision layout,
- write the marker on an authenticated Exact tap,
- read it back and render the read-back bytes on the panel,
- write the evidence files, `sync`, unmount, and exit through the documented
  path.

Keep the kernel command line near the known-good 288-character shape and carry
long assertions in `/expose-noncredit-image.json`. The 727-character rung-1
command line is the leading remaining suspect for that lineage's failure and
the runbook says so explicitly.

### 5.2 Pinned inputs (from the runbook; all must hash-match before build)

| input | value / SHA-256 |
| --- | --- |
| kernel source | `android-common-6.6-2025-07_r10` @ `3637f4904cf55eb3e7eccb9d747d754a4e199740` |
| kernel source archive | `d0e33dd8fc2a1de982e3383e811ec0f67482ee14001744c94aa69943a2571e40` |
| kernel `.config` seed | `35f7a57c489497c215776d8efed374f598ac8ae77f664466f35ae83d83cbebde` |
| `abi_symbollist.raw` | `aae6416e2f45e2b354510cc8f86ef905657437143d7d7740e5d48a7b4b5b1b86` |
| repack donor `boot.img` (2603231635 archive) | `119191c2641ab69d329200b5af3046a03e0d25e85d7b7947ec667fe6ee7377d4` |
| stock module-signing cert | `901e3b8b74caa726c418e6b646ac3fa77fcbcd900975e2acc1693e63abababb8` |
| pinned module-signing key (hash only; key never committed) | `d4fef0eea5e1b1442455df5783d0fda11f7348fe95d778c478551cc1e7e02a5f` |
| clang | Android build `11368308` / `r510928`, `dc739fc44bb889146bd47732912cad457200af7de7c2fb5a7509b7a9974d6d67` |
| reference lineage anchor (image 185) | `boot.img` `17c5c9410e67e8b5ffea165c7a5bcefcf5906b123f5630908c8f63d837cdf816`, `Image` `4434d6d45541774d69722c4cd11e73127b442db5adec28194a7cbe988ffb6ce8` |
| last hardware-proven predecessor (image 187) | `08db036148073f1377067929ce9032668ee7108fce89673567a5e30f0a50a721` |

Record image 188's own `boot.img`, `Image`, `builtin-initramfs.manifest`, and
final `.config` sha256 so the next reproduction has a target. Builds run on
Builder 2; **builds never run on the phone-owning host**, and the artifact's
sha256 is re-verified on the host that physically owns N-SILVER before boot.

The rootfs payload is the already-prepared, non-destructive bundle from
`scripts/build-nothing-d6-metadata-rootfs-bundle.sh`, budget-guarded at
16,777,216 bytes (25% of a 64 MiB metadata partition — re-derive from P1):

- payload bytes 2,368,975
- tarball sha256 `2dcf18d96342788b698a0d31a475050b12953c81c8b182f8e575fafa82c7676d`
- `SHA256SUMS` sha256 `f8ada79e3e50d47614c73fd0f85316c93f8a7971bd075a0edd47b999eeef8364`
- BusyBox 2,368,240 bytes, sha256 `78d159f088f53d38f4c6bc0963b2b3afcb666a25dcb60b116414e537c6faa2c9`

Re-verify these against the bundle actually staged; they are dated 2026-05-03.

## 6. Flash steps

### 6.0 Serial pinning (mandatory, LLP 0126)

`build-machine` has N-SILVER, two Pixel 10 Pro XL bodies, and a Pixel 10a
attached. Unqualified `adb` or `fastboot` on that host is unsafe.

```sh
ssh build-machine
export ANDROID_SERIAL=00339362A000940
export FASTBOOT_SERIAL=00339362A000940
adb -s "$ANDROID_SERIAL" devices -l
fastboot -s "$FASTBOOT_SERIAL" getvar product
```

Every command in this procedure carries `-s "$…_SERIAL"`. A command without it
is an abort condition (§8.5, A0).

### 6.1 Stage 7a — partitions touched

| Partition | Operation | Mechanism |
| --- | --- | --- |
| `metadata` | **file-level write** into the existing f2fs, under `/expose-metadata/d6/` only | stage0 mount + write. **Not** `fastboot flash`, **not** `fastboot erase`, **not** `mkfs` |

That is the complete list. One partition, one write, no partition-level
operation of any kind.

### 6.2 Stage 7a — deliberately NOT flashed

`boot_a`, `boot_b`, `init_boot_*`, `vendor_boot_*`, `dtbo_*`, `vbmeta`,
`vbmeta_system`, `vbmeta_vendor`, `super`, `userdata`, `persist`, `modemst1`,
`modemst2`, `fsg`, `frp`, `misc`, `xbl*`, `abl*`, `tz*`, `hyp*`, `keymaster*`,
`storsec`, `logfs`, `toolsfv`, and the GPT. Nothing is erased. `/expose-metadata/aconfig/`
is not touched, moved, or rewritten.

The Expose image is supplied per session by `fastboot -s "$FASTBOOT_SERIAL"
boot <image-188>/boot.img`, which writes nothing.

### 6.3 Slot, service-tool label, and UFS boot LUN — resolve before any write

<!-- @ref LLP 0113#open-questions — the slot/LUN mapping is unresolved; the metadata target is chosen specifically so the unresolved part is off the critical path. -->

LLP 0113 records that the relationship among the `NothingFlashTool` dialog's
`Slot A` / `Slot B` links, Android `_a` / `_b` partition names, and UFS boot
LUN selection **is not understood**: a `Slot B` UI interaction produced writes
to A-labeled partitions and a final `Set Boot Lun: 1 Successfully`.

Resolution for stage 7a, in order, before any write:

1. **`metadata` is not slotted.** There is no `metadata_a` / `metadata_b`.
   The service tool's slot selector cannot select between metadata variants.
   Confirm on the unit: `fastboot -s "$FASTBOOT_SERIAL" getvar all` must show
   exactly one `partition-size:metadata` and no slot-suffixed metadata entry.
   If it shows a suffixed variant, **stop** — the target-decision record's
   central premise is wrong for this unit.
2. **`metadata` is not on the UFS boot LUN.** It shares a LUN with `userdata`.
   Confirm the block path resolves under the same disk as `userdata`
   (`/dev/block/by-name/metadata` and `/dev/block/by-name/userdata` on the
   same `sdX`) from stage0. `Boot Lun: 1` therefore does not select it.
3. **`metadata` is outside the `vbmeta` chain.** No AVB state, dm-verity
   state, or rollback index changes. Record `getvar` verified-boot state
   (`orange`) and `veritymode` (`enforcing`) before and after; they must be
   identical.
4. **Record the active slot anyway.** `fastboot -s "$FASTBOOT_SERIAL" getvar
   current-slot` must read `_a` (N-SILVER's recorded slot). A different value
   is an abort condition — it means the unit's state has drifted from every
   baseline this Plan relies on.
5. **The service tool is not used in stage 7a**, so no `Slot A`/`Slot B`
   dialog choice is made and no `Flash Userdata` checkbox is presented. If
   recovery escalates to the service tool (§8.4), `Flash Userdata` stays
   **unchecked** and `Slot B` UI flows are not selected, per LLP 0113
   §Things To Avoid.

For stage 7b the same ambiguity **does** bite, because `boot_a` is slotted.
See §6.5.

### 6.4 Stage 7a — ordered steps

1. **Baselines** (§7.2 evidence bundle, pre-write half). Stock `getprop`
   fingerprint, `fastboot getvar all`, partition inventory, verified-boot and
   verity state, `/expose-metadata/**` listing with per-file sha256.
2. **Dry run, read-only.** `fastboot boot` image 188 with the write path
   disarmed (mount `metadata` read-only, enumerate, render, exit). Confirms
   P1, P2, P3, and that the panel lights and Exact renders on this build. No
   write occurs. Return to stock Android; confirm `2601281407` and slot `_a`.
3. **Owner present.** The write run is attended. LLP 0151: any evidence of the
   form "the owner saw it" requires Charlie in the room.
4. **Write run.** `fastboot boot` image 188 armed. The payload mounts
   `metadata` rw, creates `/expose-metadata/d6/`, stages BusyBox + init +
   evidence dir from the verified bundle, and waits for input. The owner taps
   the on-screen `MARK` affordance. A genuine `fts_ts` contact routed through
   Exact writes `/expose-metadata/d6/marker.txt`; the payload `fsync`s, drops
   caches, re-reads the file from the block device, and renders the read-back
   bytes on the panel. `sync`, unmount, exit.
5. **Reboot.** `fastboot boot` image 188 again. Owner taps `READMARK`. The
   panel must show the same token.
6. **Physical power cycle.** Power fully off — owner-performed, physically
   observed off state, not a `reboot`. Then power on. Under stage 7a the unit
   boots **stock Android**, which is expected and is the tether that stage 7b
   removes. Re-enter the documented Expose boot path (`fastboot boot` image
   188), tap `READMARK`, and the panel must show the same token again.
7. **Post-write evidence.** Return to stock Android. Capture the read-only
   `/metadata/d6` listing with `scripts/collect-nothing-d6-metadata-rootfs-evidence.sh
   --serial 00339362A000940`. Confirm fingerprint and slot unchanged.
8. **Leave metadata in place.** LLP 0120: "Do not erase metadata unless
   recovery requires it or the board explicitly schedules cleanup."

### 6.5 Stage 7b — completed on N-BLACK-CASE only

The owner's 2026-08-23 directive to achieve rung 7b on N-BLACK-CASE is the
separate decision Q4 required. The authorized device and immutable inputs are:

- serial `00333366J002730`, product `FroggerPro`, EEA installed build
  `2604241447`, current slot `a`, bootloader `unlocked=yes`, bootloader-fastboot
  `is-userspace=no`, `boot_a` size `0x6000000`;
- candidate `rung7b-cold-boot-012.img`, size `100663296`, SHA-256
  `fb7c6b002649a22658185c19d21e22bb4b21b967b7cb3dcee961fa500e392377`;
- exact published `2604241447` stock `boot.img` restore, size `100663296`,
  SHA-256
  `9fd6503e2e8fd464b76cb1ce890050be2d0f8dec725bca86fdf935dac484beb6`;
- Bones runner `scripts/run-n-black-case-rung7b-attended.sh`, with evidence
  rooted at
  `~/expose-build/firmware/nothing-4a-pro/n-black-case-7b/bundles/`.

The candidate uses the `2604241447` boot donor and a 174-row exact stock
module closure. Of the 171 inherited modules, 170 are unchanged from the
prior build; `hapticdrv.ko` is replaced with the exact `2604241447` byte even
though this payload leaves haptics off. All three touch modules match the
installed archive. The candidate remains stage0/noncredit; exact release
provenance does not promote it across LLP 0137 or LLP 0151 credit gates.

Candidates through 010 embedded a host-native x86-64
`expose-exact-native-host-gate`, so the AArch64 phone returned an exec-format
failure at the UI boundary. Candidate 011 pins the known-good N-BLACK rung-6
static AArch64 host SHA-256 `a601f3c4…a161925` and static AArch64 tool SHA-256
`a19562f8…216dd7a03`. It omits the explicit ramoops command-line tuple: on the
exact 260424 release that tuple rebooted before replacement PID 1, while the
release's DT-supplied ramoops region remains present. The SHA-pinned init delta
retries pmsg node creation after vendor-module loading; stock shell permissions
still prevent reading `/sys/fs/pstore`, so timing and artifact provenance are
the machine-readable temporary-boot evidence. Candidate 011's pre-routing
DONE test could consume a real first contact. Candidate 012 deterministically
replaces that one AArch64 branch with `nop`, producing host SHA-256
`481942b6…b0a262`; its init, payload, tool, donor, and module closure are
otherwise unchanged.

Partitions touched: **`boot_a` only.** The ordered procedure is:

1. Run `--preflight`; require exact image hashes, stock Android fingerprint,
   slot `a`, unlocked bootloader state, battery at least 50%, and the named
   stock `/proc/version` fragment. Candidate 011 passed in bundle
   `20260823T104935Z-preflight`; candidate 012 repeated the same checks in its
   temporary and flash invocations.
2. Run `--temporary-boot`. The owner must see the Expose direct-scroll surface
   on the phone. Recover to stock Android before the persistent phase. The
   final candidate-012 run `20260823T234301Z-temporary-boot` passed: the owner
   saw the list move, ACM recorded 367 accepted scroll events and 396 accepted
   atomic DRM submissions without an explicit failure, the candidate returned
   to fastboot after 339 seconds, and the runner verified exact stock Android.
3. Run `--flash`. The runner enters bootloader fastboot, repeats the serial,
   product, slot, lock-state, userspace, partition-size, and image-hash checks,
   executes only `fastboot -s 00333366J002730 flash boot_a <candidate>`, and
   deliberately leaves the device in fastboot. It does not issue `reboot`.
   This passed in `20260823T234933Z-flash`.
4. The owner physically selects **Power off**, disconnects USB, and presses
   Power. No host command may occur between power-off and the observation.
   Rung 7b passes only if Expose reaches its direct-scroll surface on-panel.
   The owner performed that sequence without an intervening host command and
   reported seeing the Expose list on N-BLACK-CASE.
5. Reconnect USB. Let the bounded stage0 path return to fastboot, or use the
   documented physical bootloader chord. Run `--restore`; it writes only the
   exact stock image to `boot_a`, reboots, and requires the full EEA stock
   fingerprint and stock `/proc/version` fragment to return. The candidate
   returned to fastboot on its own; `20260824T000636Z-restore` restored exact
   stock build `2604241447`, slot `a`, fingerprint, and kernel.

The evidence summaries and their hashes are collected in
`docs/exact-drm-pixel-runs/20260823T234933Z-n-black-case-rung7b-untethered-cold-boot.md`.
The owner also reported rough whole-view overscroll and odd item circulation;
that interaction-quality follow-up is
`issues/20260823-n-black-case-scroll-overscroll-and-item-circulation.md` and
does not alter the successful untethered-cold-boot observation.

Do not use unsuffixed `fastboot flash boot`, run `set_active`, or touch
`boot_b`, `init_boot`, `vendor_boot`, `dtbo`, `vbmeta`, `metadata`, `userdata`,
or GPT. The exact stock artifact is a published build match rather than a live
partition readback: this bootloader does not support `fastboot fetch`. That
limitation is recorded in the read-only bundle
`20260823T072803Z-live-boot-a-readback` and is accepted for this one-partition
flash/restore drill. Blast radius remains strictly larger than stage 7a; see
§8.6.

## 7. Persistence mechanics

### 7.1 Where state lands

Per `docs/nothing-rootfs-target-decision.md` §Conflict with existing metadata
writers, D6 owns `/expose-metadata/d6/` and nothing else:

```
/expose-metadata/d6/bin/busybox
/expose-metadata/d6/init
/expose-metadata/d6/marker.txt
/expose-metadata/d6/evidence/
```

`/expose-metadata/aconfig/` belongs to D4/E1 instrumentation and is not
touched. The 25% budget (16,777,216 bytes against a 64 MiB partition) is
enforced by the bundle script and re-checked on device before the write.

### 7.2 Marker protocol, per LLP 0107 evidence discipline

<!-- @ref LLP 0107#unit-registry — LLP 0107's discipline is "capture evidence first"; the pre-write baseline is what makes the post-write delta interpretable. -->

LLP 0107 requires, before any persistent partition write: refreshed stock and
bootloader baselines; and recorded target partition, slot, input image
SHA-256, intended stock restore image SHA-256, and named recovery route.

The marker itself:

- **Token.** A run-unique nonce, generated on the host, recorded in the
  evidence bundle before the run: `NSILVER-S1B-<UTC-timestamp>-<8-hex>`. A
  fixed string like `CLEARD6` must not be reused — a stale token cannot be
  distinguished from a fresh one, which is exactly the failure mode LLP 0120
  §Disproofs names ("unchanged marker state").
- **Write.** Only after an authenticated Exact tap. Same fail-closed shape as
  the RT6010 and Glyph integrations: the routed handler is cross-checked
  against the handler Exact issued, and a mismatch is a hard error.
- **Durability.** `write` → `fsync(fd)` → `fsync(dirfd)` → `sync` →
  `echo 3 > /proc/sys/vm/drop_caches` → re-open and re-read. A readback that
  could have come from page cache is not evidence.
- **Readback.** Rendered on the panel in Exposure Sans so the owner reads the
  token off the phone, and simultaneously emitted on the ACM evidence channel.
  The owner's report and the machine record must agree; disagreement fails the
  run.
- **Seed distinction.** The staged bundle contains its own seed marker. The
  acceptance token must be **written after the tap** and must differ from the
  seed. LLP 0120 records a prior N-CLEAR run that reached `phase=pre_shell`
  with "the marker stayed at its seed value" — that is the precise thing this
  rule prevents from being miscounted as success.

**Unresolved: the pre-write partition snapshot.** The target-decision record's
pre-write step 1 asks for `dd if=/dev/block/by-name/metadata of=<host>/…` plus
sha256. On N-SILVER this has no demonstrated route: stock Android is a user
build with no `adb root`, and the only proven same-boot channel on the acm-163
lineage is ACM serial, which is not sized for 64 MiB. Options, for the owner:
(a) accept a reduced snapshot — partition size, filesystem inventory, full
`/expose-metadata/**` listing with per-file sha256, and preserved copies of
every existing file — recorded as a deliberate, documented deviation; (b) take
the full image through a Firehose/EDL readback on the Windows bench, which is
hours of work and pulls an EDL operation into a lane the owner scoped away
from EDL; or (c) route stage 7a to N-CLEAR, where a metadata write has already
happened. **Owner call — §10, Q3.** Note that the record's own rollback step 2
concedes the post-rollback image will not byte-match the pre-write image, so
the full snapshot's value is forensic rather than comparative.

### 7.3 Boot path to a visible Expose surface

`fastboot -s "$FASTBOOT_SERIAL" boot <image-188>/boot.img` from the
bootloader on `build-machine`, exactly as rungs 1–4 ran. The image reaches
Expose-owned PID 1, loads the reviewed module closure, brings up i2c bus 0 via
`i2c-msm-geni.ko`, binds `sgm38120` at `0-0035`, force-enables `SGM_L1M`
(1000 mV), `SGM_L2M` (1200 mV), `SGM_L4M` (1792 mV), `SGM_L3M` (2192 mV),
`SGM_L7M` (2792 mV) in stock-observed order, commits the RM69260 target on
connector `62` / CRTC `164` / plane `86`, and renders the Exact surface.

Do not use `num_bl_frames` as a display-up gate. It read `0` while the owner
was looking at a lit panel; the panel is self-emissive off the bias rails and
that counter is a backlight interpolation count.

Under stage 7a the power-on-into-Expose step is host-initiated, per LLP 0120
§Explicit allowances. Under stage 7b it is not. This is the difference between
the two stages and it should be stated plainly in whatever is claimed
afterwards.

## 8. Recovery and abort

### 8.1 Pre-flight backups required before the write run

1. Fresh stock-state bundle: `getprop` fingerprint, `sys.boot_completed`,
   slot, verified-boot state, verity mode.
2. Fresh bootloader-state bundle: `fastboot -s "$FASTBOOT_SERIAL" getvar all`,
   including `partition-size:metadata` and `current-slot`.
3. `/expose-metadata/**` listing with per-file sha256, and preserved copies of
   every file found there (this is the reduced snapshot of §7.2, and is
   required under every option).
4. Confirmed availability of the N-SILVER Firehose readback set (P6) and of
   the Windows bench (LLP 0126: `ssh cchee@100.85.26.90`) as the escalation
   path, even though stage 7a should never need it.
5. For stage 7b only: P5's fresh hashed `boot_a` readback, staged and verified
   on the phone-owning host.

### 8.2 Primary recovery for stage 7a

The metadata write is file-level. The first-line "recovery" is therefore
simply to delete `/expose-metadata/d6/` from stage0 and leave the filesystem
otherwise as found. Stock Android is not expected to care: the N-CLEAR
precedent is that files written under `/expose-metadata/` coexisted with a
booting stock Android across reboots.

Erase-based rollback, per the target-decision record, is the fallback if the
filesystem is left inconsistent:

```sh
fastboot -s 00339362A000940 erase metadata
fastboot -s 00339362A000940 reboot
```

Then: stock Android boots, performs a one-time userdata wipe (the FBE
consequence), and returns to setup. Verify by fingerprint match against the
baseline, `partition-size:metadata` unchanged, and `getvar all` matching the
most recent stock-oracle bundle.

**This path has never been exercised on a Nothing unit (P4).** Do not treat
its success as known. It is documented Android behavior and the tool reports
it as a normal flow, but that is a paper claim in this fleet.

### 8.3 Service-tool fallback

Only if `fastboot erase metadata` fails. `NothingFlashTool` / `25111Pro` per
LLP 0113 §Final Successful Flash, with `Flash Userdata` **unchecked** and no
`Slot B` UI flow, since what that path actually writes is still unresolved.
This requires moving the unit to the Windows bench, which currently owns
N-PINK. Physically moving N-SILVER is itself an owner-visible action.

### 8.4 EDL fallback

Reachable only through a scenario stage 7a cannot create, because stage 7a
writes no boot-chain partition. It is listed for completeness and because
stage 7b can reach it.

LLP 0106 is the record: a bad `init_boot` flash on N-PINK produced persistent
Qualcomm `05c6:9008`, public near-match programmers were rejected with Sahara
`0x29` (a signer/root-of-trust mismatch, not a transport glitch), and recovery
eventually came from the Windows `NothingFlashTool` with the signed
`25111Pro_DP_*.melf` programmers. The operative rules: do not play
random-loader roulette; do not keep hammering `Start`; confirm the host sees
`9008` and that Qualcomm drivers are installed before blaming the package.
Cost is hours plus Windows coordination.

**EDL is not authorized as a planned step by this Plan.** If a run reaches
`9008`, that is a stop-and-report event under LLP 0151, not a step to execute.

### 8.5 Abort criteria

Abort means: stop, do not write, power the unit down cleanly if it is safe to
do so, return to stock, and report. In order of the procedure:

- **A0 — any command issued without `-s "$SERIAL"` pinning.** Abort the
  session, re-inventory the bench, restart from step 1.
- **A1 — `getvar all` shows a slot-suffixed `metadata`.** The target-decision
  record's premise is wrong for this unit. Do not write.
- **A2 — `current-slot` is not `_a`.** Unit state has drifted from every
  baseline. Do not write.
- **A3 — verified-boot state is not `orange`, or `veritymode` is not
  `enforcing`.** Do not write; the baseline no longer describes the unit.
- **A4 — the dry run cannot mount `metadata` read-only.** Do not attempt rw.
  Route to a target/recovery investigation instead (LLP 0120 S1a stop-loss:
  "if the exact target/recovery mapping cannot be made concrete for a lane, do
  not destructively write that lane").
- **A5 — the dry run's `/expose-metadata/**` inventory shows content this Plan
  did not anticipate** (a live D4 lane's in-flight evidence, unexpected size,
  unreadable entries). Stop; resolve P7 with the owner.
- **A6 — the panel does not light in the dry run.** Rung 7 cannot produce its
  observable. Do not write; this becomes a display regression investigation.
- **A7 — free space after staging would exceed the 25% budget.** Do not write.
- **A8 — the write completes but the immediate post-`drop_caches` readback
  does not match the token.** Stop. Do not reboot into a state whose contents
  are unknown; capture evidence, then remove `/expose-metadata/d6/` from the
  same stage0 session.
- **A9 — the owner's read of the on-panel token disagrees with the ACM
  record.** Fail the run. A physical negative is not overruled by machine
  success; that rule was established across the RT6010 sequence and holds
  here.
- **A10 — stock Android does not return after any step.** Stop. Do not
  escalate to erase or to the service tool in the same session without owner
  contact.
- **A11 — the unit enters `9008`.** Stop and report (§8.4).

### 8.6 Maximum blast radius

**Stage 7a.** The realistic worst case is: `metadata` is left inconsistent,
`fastboot erase metadata` is required, and stock Android performs its one-time
`userdata` wipe on the next boot. Cost: N-SILVER's stock user data (which
holds nothing the project depends on — to be confirmed as P7) and the
`/expose-metadata/aconfig/` evidence files, which are preserved by the §8.1
pre-write copy. **No boot-chain partition is written, so no brick class is
reachable through the write itself.** `super`, `persist`, modem calibration,
and IMEI are untouched. Verified boot and AVB state are unchanged. The unit's
installed `2601281407` system survives.

The residual worst case is the ordinary risk of having a phone in fastboot on
a bench: an unrelated tooling accident. Serial pinning and the abort list
above are the controls.

**Stage 7b.** Strictly larger. A bad `boot_a` is normally recovered by
reflashing the stock readback from the bootloader; N-SILVER has passed that
exact drill. If the bootloader itself becomes unreachable, the escalation is
the service tool and then EDL, and a full service-tool restore would replace
N-SILVER's installed **`2601281407`** system.

**That is the single most consequential fact in this document.** Nothing has
told the owner it does not provide the exact `2601281407` service/full package
to anyone. Both Nothing units run `2601281407`. A full service-tool restore on
N-SILVER therefore permanently removes one of the project's two live copies of
an artifact that cannot be re-obtained, and it would damage the device-sourced
acquisition route scoped in
`issues/20260731-device-sourced-2601281407-acquisition-probe.md`. This is the
reason stage 7b must not ride along on stage 7a's authorization, and the
reason P5/P6 are hard preconditions rather than good practice.

## 9. Evidence plan

### 9.1 Bundle layout

One bundle per run, under the LLP 0107 / target-decision path on the
phone-owning host:

```
/Users/ccheever/expose-build/firmware/nothing-4a-pro/d6-bundles/<UTC-ts>-n-silver-s1b/
  00-plan/            this LLP's commit id, image label, marker token (pre-generated)
  01-prewrite/        getprop, getvar all, partition inventory, verified-boot state,
                      /expose-metadata/** listing + per-file sha256 + preserved copies
  02-image/           image-188 boot.img sha256, Image, manifest, .config sha256,
                      module-signing cert + key sha256, lc_all, inputs.txt, manifest.txt
  03-dryrun/          read-only mount transcript, ACM log, panel photo/video
  04-write/           ACM transcript, marker write + fsync + drop_caches + reread,
                      on-panel readback photo, owner verbatim report
  05-reboot/          second boot ACM transcript, READMARK, on-panel photo
  06-powercycle/      physical off evidence, re-entry transcript, READMARK, photo
  07-postwrite/       stock-Android read-only /metadata/d6 collection, getprop, getvar
  08-result/          acceptance table filled in, claim ceiling, deviations
```

Video per LLP 0120 D6 task 4 covers, in one continuous take where possible:
boot trigger, Expose PID 1 / no-stock-init state, kernel build id, visible
panel text, the tap that writes the marker, the on-panel readback, the reboot,
the physical power cycle, the re-entry, and the final readback.

A `run-capsule.yaml` per `docs/run-capsule.template.yaml` names the unit,
serial, host, boot mode, active slot, target partition, image sha256, intended
restore image sha256, named recovery route, and the FBE consequence
acknowledgement the target-decision record requires.

### 9.2 Acceptance table for S1b

Every row must pass. A partial pass is a partial pass and is recorded as one.

| # | Claim | Evidence | Pass condition |
| --- | --- | --- | --- |
| 1 | Expose owns the session | ACM: PID 1 identity, kernel build id, no stock `/init` handoff | Expose-owned PID 1, no `execve` of stock init |
| 2 | The image is the pinned lineage | image-188 sha256 set, re-verified on the phone-owning host | matches the recorded build outputs exactly |
| 3 | The panel shows Expose | owner observation + photo | owner reports readable Expose output on the built-in panel |
| 4 | The write is caused by a genuine touch | `touch=down` with real `fts_ts` coordinates, handler cross-check passes | no synthetic pointer, no host-issued write |
| 5 | The marker is on the block device | `fsync` + `sync` + `drop_caches` + re-read from `/expose-metadata/d6/marker.txt` | re-read bytes equal the pre-generated token |
| 6 | The token is fresh | token compared against the staged seed and all prior tokens | differs from seed and from every earlier run |
| 7 | It survives `reboot` | second boot, `READMARK` | on-panel token equals run token |
| 8 | It survives a **physical power cycle** | owner-observed powered-off state, then power on, re-entry, `READMARK` | on-panel token equals run token |
| 9 | Readback is from the Expose surface | on-panel render, owner reads it aloud | not read only from stock Android or only from the host |
| 10 | Owner and machine agree | owner verbatim report vs ACM record | identical token |
| 11 | Nothing else was written | post-run `getvar all`, fingerprint, slot, verified-boot, verity | all identical to the pre-write baseline |
| 12 | Recovery is available and named | bundle records restore route and the escalation ladder | present and specific, not "use the service tool" |
| 13 | Claim ceiling recorded | `08-result/` | stage0 noncredit; no LLP 0151 credit, no LLP 0137 item 12, no `DeveloperPixelProof` |

Rows 1–13 passing completes **LLP 0120 S1b** and **LLP 0157 rung 7 stage 7a**
on N-SILVER. It does **not** complete D6 (which additionally requires the
Interactive Text Input Contract and a non-operator reproduction), does not
by itself complete rung 7's untethered cold boot, and does not transfer to
N-CLEAR. Stage 7b was later completed separately on N-BLACK-CASE under §6.5.

## 10. Open questions for the owner

**Owner decisions, 2026-08-08** (Charlie, in the retained project
conversation, on the four questions needed to run stage 7a — "i'm down to try
this"): **Q1** N-SILVER, with the metadata approval extended to it. **Q2**
yes — the touch-driven `MARK`/`READMARK` surface satisfies rung 7's visible
shell; the D6 typed-text contract is explicitly not claimed. **Q3** reduced
snapshot via the proven ACM channel, accepting a documented deviation from
the full-dd requirement. **Q6** yes — spend one attended N-CLEAR slot on the
no-write SGM-force display repeat. **Q4** stays deferred until after 7a
passes, per this section's own recommendation. **Q5** is confirmed at
pre-flight P7 before the first destructive run.

**Q1 — Which unit, and does the `metadata` approval extend to it?**
This Plan recommends N-SILVER (§3). `docs/nothing-rootfs-target-decision.md`
is signed `APPROVE CLEAR METADATA` and says approval applies "only to the
metadata target on the unit named in the run capsule", while an earlier
section of the same document says the demo "can move to silver or pink and the
same FBE consequence applies on that unit." Confirm N-SILVER, or direct the
work to N-CLEAR and accept that D3 must be solved there first.

**Q2 — Does a touch-driven on-screen `MARK` / `READMARK` surface satisfy
"the visible Expose shell"?**
It satisfies LLP 0157 rung 7 and LLP 0120 S1b task 10 as written. It does not
satisfy LLP 0120's D6 Interactive Text Input Contract (typed characters, echo,
Enter), which this Plan does not claim. If you want rung 7 to also clear the
D6 shell contract, rung 7 acquires a keyboard dependency that is unproven on
N-SILVER and is the thing N-CLEAR has but cannot display.

**Q3 — Pre-write snapshot: reduced, full-via-EDL, or route to N-CLEAR?**
See §7.2. The full 64 MiB `dd` the target-decision record asks for has no
demonstrated route off N-SILVER.

**Q4 — Authorize stage 7b separately?**
Stage 7a leaves the power-on path tethered, which is honest but is not what
rung 7's one-line observable promises. **Answered 2026-08-23:** after stage 7a
passed, the owner explicitly directed stage 7b on N-BLACK-CASE. §6.5 records
the device-specific authority, exact-build inputs, sole `boot_a` write, and
exact-stock restore. The authorized sequence completed on 2026-08-23/24 UTC.
This answer does not authorize N-SILVER or another unit.

**Q5 — Is `/expose-metadata/aconfig/` content live for any current workstream?**
The target-decision record requires the first destructive run to be scheduled
when no parallel D4 instrumentation depends on it surviving (P7).

**Q6 — Spend one attended N-CLEAR slot on the SGM-force display repeat?**
§3's discriminator. It is a no-write `fastboot boot` run under ordinary
authority, and it could change the answer to Q1 and settle LLP 0157 open
question 8.

## 11. Contradictions and staleness found in the governing documents

Recorded because the next reader should not have to rediscover them.

1. **Silver-vs-Clear inside the rootfs target decision.** §"FBE / metadata
   interactions" says the demo "can move to silver or pink"; the Sign-off says
   approval "applies only to the metadata target on the unit named in the run
   capsule" and records `APPROVE CLEAR METADATA`. Q1.

2. **The FBE consequence is attributed to the write, not the recovery.** The
   record says "A D6 metadata write erases or fragments Android's FBE key
   handles" and that the next stock boot will require a userdata wipe. The
   observed N-CLEAR evidence contradicts the strong form: runs 194/195 wrote
   files under `/expose-metadata/aconfig/` and stock Android returned; the D6
   seed "survived stock recovery." The wipe is a consequence of
   `fastboot erase metadata`, i.e. of the *rollback*, not necessarily of a
   file-level write into a live f2fs. Treating it as automatic overstates
   stage 7a's blast radius; treating it as impossible would understate it.
   This Plan assumes the wipe only if erase-based rollback is invoked, and
   says so.

3. **Rung 7's headline versus its governance.** LLP 0157's ladder row 7 reads
   "Power on reaches Expose without the tether", but its governing S1b and the
   target-decision record both assume a `fastboot boot`-supplied image and no
   boot-chain write. As written, the two cannot both be satisfied. §1's 7a/7b
   split is the proposed resolution.

4. **The "first destructive write" is already spent — or is not.** LLP 0120
   and LLP 0157 both record that N-CLEAR's first destructive metadata write
   and readback passed, which under S1b task 5 would make N-SILVER a
   replication rather than a first write. But "recovery is verified before
   replicating" was verified only for file-level writes, never for the
   erase-based rollback (P4). §3 adopts the conservative reading.

5. **The restore image named in the pinned runbook is the wrong build.** The
   runbook's stock `boot.img` `119191c2…` comes from the
   `FroggerPro_B4.1-260323-1635` archive and is a repack donor, not a restore
   image for a unit running `2601281407`. Anyone reaching for "the stock
   boot.img" in the runbook during a stage 7b recovery would flash the wrong
   build. P5 exists because of this.

6. **Rung 4 is recorded complete in LLP 0157 but open in its own artifacts.**
   `docs/nothing-acm163-reproducible-build.runbook.md` still carries
   "**Status:** the reproduction is proven; the phone spot-check is
   outstanding", and `issues/20260807-rung4-initramfs-regression.md` still
   carries "**Status:** open — decision recorded, attended spot-check
   outstanding" with the spot-check as next action 1 — while LLP 0157 records
   rung 4 complete on 2026-08-08 with the attended spot-check performed
   (`docs/exact-drm-pixel-runs/20260808T001422Z-…`). Documentation lag, not a
   substantive conflict, but both files should be updated. This Plan treats
   the pinned path as available.

7. **The N-SILVER lane doc is badly stale.** `docs/d6-fleet/lanes/n-silver.md`
   is dated 2026-05-11 and still records "stable physical text output not
   proven" and `FAIL_D6_INCOMPLETE`, predating every rung 1–4 result. Do not
   plan bench topology from it without a fresh read-only inventory (P9).

8. **`num_bl_frames` may have buried a working N-CLEAR display path.** N-CLEAR
   image `062` held all five SGM rails open through an accepted RM69260 commit
   — the configuration that lit N-SILVER — and was judged negative on
   `num_bl_frames=0`, a counter later proven not to track emission on this
   panel. Q6.

## 12. Stage 7a implementation record (2026-08-08)

Recorded by the rung-7a workstream as this Plan's §5–§9 turned into artifacts.

### Arm-only dry validation — PASSED (`20260808T145742Z`)

The read-only dry image (189) booted on N-SILVER and the machine evidence
cleared every pre-flight gate this stage can prove without a write:

- `marker=budget total_bytes=65011712 used_bytes=45215744 free_bytes=19795968 d6_bytes=0`
- `marker=inventory-complete files=206 truncated=0` (the §7.2 reduced snapshot:
  206 files under `/expose-metadata/**` with per-file SHA-256)
- `text=rasterizer-selected mode=exposure-sans` and `frame=count-0
  atomic_submit=accepted` (panel up), `touch=discovered device_name=fts_ts`
- `payload_mount_block_ro label=metadata_ro fstype=f2fs result=ok`
- `execution=stage0-noncredit result=passed`

Pre-flight status after the dry run:

| # | Item | Status |
| --- | --- | --- |
| P1 | metadata size / block path | **satisfied** — `partition-size:metadata: 0x4000000` (64 MiB), unslotted |
| P2 | stage0 mounts metadata (ro proven; rw is the mark image) | **satisfied for ro**; rw exercised only in the attended write |
| P3 | current `/expose-metadata/**` contents | **satisfied** — 206 files inventoried with SHA-256 |
| P4 | `fastboot erase metadata` behavior | **unproven by design** — never tested speculatively (§8.2) |
| P5 | fresh stock `boot_a` readback | **not required for 7a** (stage 7b precondition) |
| P6 | Firehose readback completeness | **satisfied** — full slot-A chain present; only `init_boot_a` + `super` missing |
| P7 | no live D4 dependency on `/expose-metadata/aconfig/` | **satisfied on record**; final owner confirmation on the attended checklist |
| P8 | snapshot exfil route | **resolved** — reduced snapshot via ACM markers (owner Q3) |
| P9 | bench topology | **satisfied** — N-SILVER only on the Minisforum, no Cynthion inline |

Two findings surfaced:

1. **N-SILVER's `metadata` is ~70% full with stock content** (used 45.2 MiB of
   65 MiB; ~19.8 MiB free). This is legitimate stock data (FBE handles,
   aconfig, apex). It does not gate the write — the A7 budget was corrected to
   bound Expose's own `/expose-metadata/d6/` footprint (`d6_bytes=0`), not
   whole-partition usage — but it is real blast-radius context for §8.6.
2. **The reduced snapshot base64-preserved FBE key material** under
   `/expose-metadata/vold/metadata_encryption/key/` into the host evidence log.
   Filed as `issues/20260808-s1b-inventory-preserves-fbe-key-material.md` and
   is a **must-fix before the attended `--execute` run**, because the mark
   image (190) preserves the same way during its pre-write snapshot.

### Runner robustness

`scripts/run-n-silver-s1b-7a-attended.sh` matured through the dry runs: the
fastboot slot check accepts the bootloader's underscore-less `current-slot: a`;
the ACM capture and return detection follow the proven image-185 pattern
(600 s re-opening capture; fastboot-absent-then-present return); `back_to_stock`
polls for the bootloader before rebooting; and the dry verdict is judged from
the acm.log evidence *before* the return-to-stock cleanup, so a fragile USB
return cannot erase a validation the evidence already proves. After ~10 boot
cycles in one hour the phone's USB gadget began enumerating ttyACM
intermittently — a host/hardware artifact, not a code defect; a fresh dry pass
should run after a USB cooldown before the attended window.

### FBE-key fix, evidence scrub, and rung-5 reconciliation (2026-08-08)

- **FBE-key preservation fixed.** The reduced snapshot now content-preserves
  only the `/expose-metadata/aconfig/` allowlist; every other path is hashed
  streaming and never buffered, with an auditable `marker=preserve-skipped`
  line. Guarded by a unit test. Filed and detailed in
  `issues/20260808-s1b-inventory-preserves-fbe-key-material.md`.
- **Evidence scrubbed.** 1,708 base64 `marker=preserved` lines (148 of them
  vold key files) were redacted in place from three build-host `acm.log`
  files; the SHA-256 inventory lines were retained. No copy existed on the
  phone, in the repo, worktree, or git history (only path-name references do).
  Full accounting in the issue.
- **run_target / marker_mode collision reconciled.** Merged main (`0ce2018`)
  landed both rung-5's `run_target` and this Plan's `marker_mode` at argv[6].
  They now occupy distinct positions: **argv[6] = run_target** (`counter` /
  `direct-scroll`, the scene selector) and **argv[7] = marker_mode**
  (`off` / `s1b-*`). direct-scroll stays scene-only (no haptic/glyph/marker);
  the marker path rides only the counter scene. Both rc recipe families, the
  gen_registry enum_args for both positions, the fixtures, the tests, and
  commands.json were updated; stage0-check is 39/39.
- **Exact pin moved to `24c65ab5`.** rung-5's DirectScroll host code (now in
  merged main's `main.rs`) references Exact symbols that exist only at
  `24c65ab5`+, so the whole main lineage — including this triplet — builds
  against `24c65ab5` rather than the older `fc8775a9`.

> **Rung-5 rebase flag:** rung-5's image 188 was built self-consistently from
> its own branch and its zero-input validation is unaffected. But any *future*
> scroll image built from `main` uses this argv layout and the `24c65ab5`
> Exact pin — the rung-5 build script/runner pins must be rebased before
> image 189+ of that lineage.

The reconciled-main triplet (repo `518c77e`) is rebuilt and staged:
`189-dry` `fbe5dba6…`, `190-mark` `0ef0cf29…`, `191-readmark` `2e4b0073…`,
gate `3eeea717…`, tool `77298dc8…`. A fresh dry pass on a rested USB (per the
gate at the top of the attended checklist) still gates the attended `--execute`.

### Mount divergence — attended abort and fix (2026-08-08)

The first attended `--execute` aborted cleanly at the mount gate with no write;
the abort criteria and manual recovery worked (owner safe, metadata intact).

- **Root cause.** Stage0 init's control plane
  (`expose-init.c` `run_stage0_control_plane`) mounts the metadata device
  **read-only** at `/expose-control-metadata` and holds it for the whole
  payload window. The kernel refuses a second **read-write** mount of a device
  already mounted read-only (`sget()` → `EBUSY`), while a second **read-only**
  mount shares the superblock and succeeds. So the s1b-dry image
  (`mount-block-ro`) mounted fine and the s1b-mark image (`mount-block-rw`) got
  `errno=16`, `/proc/mounts` showed zero `/expose-metadata` mounts, and the
  marker aborted `found 0`.
- **Validation hole.** The dry/mark image split meant every dry pass validated
  a *different* mount mode than the write. Closed by making dry exercise the
  exact rw-capable path.
- **Fix (payload-side only; stage0 unchanged).** New fail-closed
  `remount-path-rw` / `remount-path-ro` stage0 directives. Both dry and mark now
  run the identical mount path: `mount-block-ro` (shares stage0's ro
  superblock, succeeds) → `remount-path-rw` (flips the shared superblock rw) →
  the tap → `remount-path-ro` → `umount`. `Stage0MarkerMode::requires_rw` now
  includes Dry, so the dry marker validates against the rw mount and writes
  nothing. stage0 keeps its safe ro hold. stage0-check 44/44.
- **Runner recovery hardened.** The attended runner's ACM capture had hit
  `/dev/ttyACM0: Permission denied` in a loop and leaked lock-holding
  processes. Now the capture child closes the flock fd (`exec 9>&-`), the `tee`
  is gone (it also inherited the fd and corrupted stdout), the capture gives up
  after 30 consecutive port-open failures instead of spinning, and `cleanup`
  performs a bounded **ACM-independent** fastboot recovery whenever a session
  was active — so a mid-run failure can never strand the phone or leak
  lock-holders.

Rebuilt mount-fixed triplet (repo `ae1fd39`): `189-dry 490f24c7`,
`190-mark 5d727700`, `191-readmark 72beabef`, gate `6b1c4eea`, tool `8ed399b4`.
Staged on the bench, pending a cooled-down dry pass (which now genuinely
exercises the rw mount) before the attended `--execute` is re-attempted.

### Token-delivery blocker — SSH vs uaccess seat ACL (2026-08-09)

The first attended MARK run reached the token handshake and aborted there,
fail-closed, no write. Cause: the runner delivers the run token by WRITING it
to the stage0 `/dev/ttyACM*` console, and on this Ubuntu 25.10 host that write
is denied to the SSH session.

- **Mechanism (why read worked but write didn't).** The ACM *capture* opens the
  console read-only (`cat`), and a read path exists for the SSH user; the token
  *write* opens it write-only and fails `EACCES`. Ubuntu 25.10 uses
  systemd-logind `uaccess`: a POSIX ACL grants the console to the
  physically-logged-in **seat** user, not to SSH sessions. dialout membership
  does not help — verified live: the owner added `ccheever` to dialout and the
  write still failed, because the effective write path is gated by the seat ACL
  (and the existing udev rule's own `TAG+="uaccess"` is what imposes it), not by
  the group bit.
- **Fix.** Repo-tracked `scripts/60-expose-stage0-usb.rules` sets `MODE="0666"`
  with **no** `uaccess` tag for the Expose stage0 console (idVendor 1d6b,
  idProduct 0104, serial `expose-stage0-clear`), plus ModemManager-ignore so MM
  does not grab the port. World-rw is seat-independent, so the SSH runner can
  write. Installed once via a documented `sudo` step (in the attended checklist
  and the rule header). The mark image is unchanged and still validated.
- **Early failure.** The runner's `--execute` preflight `require_token_write_channel`
  verifies the rule is installed and current (0666, no uaccess on the ttyACM
  line) **before booting**, and a runtime `test -w` on the console the moment it
  appears aborts within seconds if the rule did not apply — never again 90 s
  into the handshake, never a stranded session. See
  `issues/20260809-s1b-token-write-uaccess.md`.

### Runner `set -euo pipefail` hardening (2026-08-09/10)

After the udev fix, the dry `--execute` still died before the OWNER tap — not on
the phone but in the runner, three times, each a `set -e` kill in a different
place. All were reproduced off-line before fixing:

- **Stale-node latch.** `start_acm_capture` ran before the fastboot boot, latched
  a stale `ttyACM`, and captured nothing. Fixed by targeting the stage0 console
  through its `/dev/serial/by-id/*Stage0*Console*` by-id symlink, resolved only
  after the post-boot enumeration.
- **Empty `acm.log`.** A `preexisting="$(… | while read … [ -e ] && printf)"`
  pipeline exited non-zero when the last node was absent; with `pipefail` and an
  assignment-from-a-failing command-substitution, `set -e` killed the subshell
  before the first line was written. Replaced with an explicit `if`-loop
  (verified 39 bytes at 3 s on the bench).
- **Token-delivery exit-2.** `ls -l /dev/ttyACM* | sed` at the first probe
  iteration (no console yet, ~40 s enumeration) hit a glob no-match → `ls` exit 2
  → `pipefail` → `set -e`. Replaced with explicit node enumeration inside a
  `{ … } >>"$probe_log" 2>&1 || true` group that suspends `set -e`; swept the
  remaining `adb`/`ls` assignment landmines the same way.

Filed in `issues/20260810-empty-acm-log-set-e-subshell-kill.md`.

### Inventory determinism — hash-only reduced snapshot (2026-08-11)

With the runner fixed, the dry `--execute` became **intermittent**: back-to-back
runs, one reached `inventory-complete` (76 aconfig files) and one did not (104
files, ended at control-plane `tick=10`). The `/expose-metadata/aconfig/**` tree
grows between boots, and the FBE fix had made aconfig the content-**preserve**
allowlist — so each aconfig file streamed a `marker=inventory` line **plus**
base64 `marker=preserved` chunks. Over the slow ACM link (the ~40 s enumeration
is the same degraded USB; per-line latency, not just throughput, is the cost)
that variable ~280-line / ~25 KB stream sometimes overran the stage0 session
window before `inventory-complete`.

- **Fix (host-side only).** `MARKER_PRESERVE_CONTENT = false` in the gate: the
  reduced snapshot is now a **hash-only manifest** — one
  `marker=preserve-policy mode=hash-only` line, then per file a single
  `marker=inventory path=… size=… sha256=…`, then `inventory-complete`. No
  base64, no per-file skip lines. Cuts the stream ~60% by line count and ~43% by
  bytes, so `inventory-complete` fits the window regardless of serial speed or
  aconfig file-count drift.
- **Not a weakening of LLP 0107.** The write only *creates* `/expose-metadata/d6/`;
  a per-file path+size+SHA-256 baseline is a complete pre-write snapshot and
  re-hashing post-write proves the acceptance table's "nothing else was written"
  row. Detecting *whether* a file changed needs its hash, not its content;
  aconfig content is stock-recoverable and was never load-bearing. Hash-only is
  also **strictly safer** — no file content (incl. FBE key material) reaches the
  log at all, stronger than the earlier allowlist. The allowlist predicate and
  base64 path are kept, referenced but gated off, for a future fast-link
  re-enable. Coverage is recorded in
  `issues/20260811-inventory-hash-only-reduced-snapshot.md`.

Rebuilt hash-only triplet from canonical HEAD (repo `74f2c31`, after main's
rung-5 DirectScroll product crates merged): `189-dry 5fb2fc19`,
`190-mark 2376fab5`, `191-readmark 3a8039a7`, gate `c4b4621d`, tool `8ed399b4`
(unchanged), built against Exact `24c65ab5`. An interim gate built from a
tree behind main (`4efddd56`) did **not** reproduce from HEAD — the merged
DirectScroll crates link into the gate — so the whole triplet was rebuilt from
the merged source and re-pinned. Staged on the Minisforum bench with the
re-pinned runner; a cooled-down dry pass still gates the attended `--execute`.

### Original implementation notes

- **Image numbering deviation.** §5.1 said "image 188"; the rung-5 scroll
  workstream claimed 188 concurrently. Stage 7a uses a fixed-function triplet
  instead of one runtime-armed image — that is deliberately MORE conservative
  than §6.4's "same image, write path disarmed" wording, because arming is a
  build-time fact, never a runtime flag: **189** `…-s1b-dry-…` (metadata
  mounted read-only, inventory only), **190** `…-s1b-mark-…` (rw mount, the
  single tap-gated write), **191** `…-s1b-readmark-…` (read-only readback
  render). A mode↔mount mismatch is fatal in the host.
- **Run-unique token with pinned images.** The token cannot be baked into a
  pinned-SHA image and the Nothing bootloader ignores `fastboot --cmdline`, so
  the mark image performs a bounded pre-UI token handshake over the ACM
  channel (`TOKEN NSILVER-S1B-<UTC>-<8hex>`, ≤15 s, strict format, must differ
  from any existing marker content). No token, no UI, no write.
- **Reduced snapshot (owner Q3)** is implemented as host-side bounded
  inventory markers: per-file `marker=inventory … sha256=…`, emitted before any
  UI in every mode. As of 2026-08-11 this is a **hash-only manifest** — content
  preservation was dropped for determinism and safety (see the hash-only
  subsection above); path+size+SHA-256 is the pre-write baseline and no file
  content is logged. Documented deviation from the full-`dd` requirement stands
  as §7.2 records it. Independent forensic baseline: the 2026-04-14 Firehose
  readback already
  contains a partial N-SILVER `metadata` capture
  (`roms-etc/NothingPhoneUnbrickFiles/ReadBackFiles-silver-20260414/…metadata_1..5.img`,
  ~10.6 MiB of used regions).
- **P6 correction.** The readback set covers the full slot-A boot chain
  (`boot_a`, `vendor_boot_a`, `dtbo_a`, all three `vbmeta*_a`, `xbl_a`,
  `xbl_config_a`), `misc`, GPT primary+backup, the partial `metadata` capture,
  and most of slot B **including `init_boot_b`**; missing remain `init_boot_a`
  and `super` exactly as §4 stated. The B-slot `init_boot` is noted as an
  unverified near-substitute only; it satisfies nothing for 7b by itself.
- **P7 record.** Every `/expose-metadata/aconfig/` writer in the repo record
  belongs to the N-CLEAR D3/D4/D6 or Pixel lanes (May 2026); no live
  workstream depends on N-SILVER's metadata contents. Final owner confirmation
  stays on the attended checklist
  (`docs/n-silver-s1b-7a-attended-checklist.md`).
- **P9 record.** 2026-08-08 read-only inventory: the Minisforum bench holds
  N-SILVER only (`usb:5-1`, no Cynthion inline); **N-CLEAR is attached to no
  host** — plugging it in is an owner step on the checklist.
- **Q6 staging.** The named SGM-force artifact
  `bootimg-d6-clear-drm-rm69260-sgm-force-hid-060c` (`boot.img`
  `51a2195a…f83`, payload verified free of write directives) is staged at
  Minisforum `~/n-clear-sgm-force-060c-repeat/` with serial-pinned
  `run-attended.sh` (`scripts/run-n-clear-sgm-force-060c-attended.sh`). The
  fuller `sgm-sde-debugfs-full-hid-062` artifact is no longer present on
  Builder 2; 060c is the SGM-force path §3 names, and the repeat's oracle is
  the owner's eyes, so the debugfs extras are not needed.

## 13. What this Plan does not do

It authorizes only the N-BLACK-CASE stage-7b `boot_a` flash/restore sequence in
§6.5. It does not change LLP 0104's bars, LLP 0151's credited-pixel boundary,
or LLP 0120's D6 definition. It does not answer LLP 0157 open question 8 (when
N-SILVER diagnostics transfer to N-CLEAR). It does not resolve LLP 0113's slot
/ service-tool-label / UFS boot LUN ambiguity; the explicit `boot_a` target and
exact stock restore route around that ambiguity for this bounded drill only.
It does not claim LLP 0137 item 12, LLP 0147 `DeveloperPixelProof`, or LLP 0151
on-device credit, and exact-build provenance does not raise that ceiling.
