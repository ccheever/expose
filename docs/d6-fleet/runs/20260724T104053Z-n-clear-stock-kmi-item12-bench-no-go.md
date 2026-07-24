# N-CLEAR Stock-KMI Item-12 Attended Bench — Pre-Transaction No-Go

<!-- @ref LLP 0137#stock-kmi-kernel-module-contract — a failed admission precondition stops before the first insertion -->
<!-- @ref LLP 0126#clear — this record names N-CLEAR but issued no device command -->
<!-- @ref LLP 0134#stop-conditions — missing identity, authority, or recovery proof stops the session -->

**Recorded:** 2026-07-24T10:40:53Z
**Lane:** N-CLEAR (`00339362A001843`)
**Operator availability:** present
**Decision:** `NO_GO_BEFORE_PHONE_ACTION`
**Item 12:** blocked
**N-CLEAR `brightness-shell-setmaster-015`:** locked

## Outcome

No `adb`, `fastboot`, temporary boot, flash, partition write, module insertion,
or other phone command was issued. The attended window stopped at the
host/static admission boundary because the exact stock inputs, owner authority,
and independent evidence-sink provisioning required by LLP 0137 were not
available. Continuing would have converted adjacent-build or unproven
retained-memory evidence into false credit.

## Exact N-CLEAR identity in the retained fleet evidence

- System fingerprint:
  `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
- Bootimage fingerprint:
  `Nothing/FroggerPro/FroggerPro:15/AQ3A.250924.001/2601281407:user/release-keys`
- Last recorded slot: `_a`
- Bootloader: `00324-PAKALA-1`
- Last recorded verified-boot state: `orange`
- Last recorded vbmeta device state: `unlocked`

The system and bootimage fingerprints are distinct identity fields. Neither
may be shortened to only the incremental number in a creditable manifest.

## Failed admission preconditions

1. **Exact stock inputs missing.** No complete `2601281407` full/service OTA,
   boot-chain container set, or module-bearing root set was found in the local
   workspace or on Builders 2/3. The exact multi-root dependency and necessity
   audit therefore cannot be compiled.
2. **Adjacent builds are ineligible.** Pink `2602042215` readbacks and the
   complete `2603231635` package are useful wrong-build fixtures, not N-CLEAR
   artifacts.
3. **Gate A-0 unsigned.** The checked-in owner-determination file is an
   explicitly non-authorizing template. It contains no lawful-source,
   extraction, modified-execution, provider-exposure, evidence-handling, or
   risk decision.
4. **Second evidence channel unprovisioned.** The host framework has no default
   physical address. No range is proven outside exact DT reservations, ramoops,
   kernel/initramfs placement, bootloader/recovery use, or other owners.
5. **Recovery and independence unproved.** The emergency record has not
   survived N-CLEAR's actual reset and no-module recovery-reader reload.
   Ramoops previously returned zero files in one retrieval attempt. Two
   separate retained-DRAM regions do not by themselves prove independent
   failure domains. The exact-kernel `NOMAP`/arm64 mapping path compiles, but
   cache/controller durability and bootloader non-overwrite are not static
   proofs.
6. **The 170-module candidate remains unaudited.** No static result in this
   session relabels it as the exact necessary union.

## Located adjacent-build material

These digests are recorded to prevent accidental substitution:

- Complete `2603231635` OTA:
  `c4242230ad877f7a4a13a1612d93190583ee68ac46dacd3fb47a72b06b5ec31b`
- `2603231635` boot archive:
  `9696020af2cc649f32a5d6d903d4cf14a96e341374c34a227a64b937a42a6d0d`
- `2603231635` firmware archive:
  `7f9a40aecb0160f148f849e430a2eef918d4ac6b16281fd1ecc2a954b6f869ff`
- `2603231635` `vendor_dlkm.img`:
  `91bff4786ba0fec29fc8341e1e80f82c8df9d5708a12000738249859385059e5`
- `2603231635` `system_dlkm.img`:
  `5a51f0d79f1af2317ff823f5439b864dbb4aa3702681e678471481f485abc1d4`

The Pink boot-chain readback is `2602042215`; it is not an exact N-CLEAR
restore or audit set.

## Host/static implementation evidence

Implementation parent commit:
`c64957e0c90708743cd94858e22109ca0e4f6199`

Passing checks:

- `./dev check`: 34 passed, 5 expected skips, 0 failed
- portable fail-closed transaction: 23/23
- production Linux helpers: 7/7
- multi-root audit compiler: 87/87
- emergency-record format/transaction/same-fd reader fixtures: 36/36,
  including the full fake temporary-boot/private-ADB/collector path
- request-module/autoload static fixture: pass
- signature-policy/protected-export static fixture: pass
- exact Android common driver-object compile: pass
- strict AArch64 musl production-backend compile: pass
- shell syntax and `git diff --check`: pass

Exact compile inputs/results:

- Android common source:
  `3637f4904cf55eb3e7eccb9d747d754a4e199740`
- Android clang: build `11368308`, `r510928`
- Compile-only emergency driver object SHA-256:
  `5f757744d9cc137bb18d4119c879a83e965558f28986d790845d60a6ada71b39`
- Exact staged two-patch-plus-driver diff SHA-256:
  `eb9073ac5396e89b25f80159f480302ed916179cc5ed8787acc3ad8a73ba7757`
- Strict AArch64 production backend object SHA-256:
  `f49251114fdb09e5c28ebb2792cde62f55dbf302af258b35251da4a87bd3a2ea`

The object hashes are compile evidence only. They used non-device dummy
range/proof values and are not bootable or admissible phone artifacts.

The post-review collector now requires a canonical runtime-component manifest,
the compiled runtime identity, the reviewed same-fd helper binary, exact
character-device `dev_t`, a strict ordered same-nonce preflight/terminal pair,
and a content-addressed serial/product/current-slot/boot-ID temporary-boot
transcript. Both wrapper and collector execute the reviewed `adb` snapshot
through their own bounded foreground server on a private loopback endpoint
with a minimal environment, and they prove the server was terminated. The
repository provides the helper-fragment builder, not a complete built-in-
transport recovery image. These controls close host false-positive paths;
they do not convert the absent recovery image or reset-persistence evidence
into a bench pass.

## Safe next decisions

1. Optionally make one bounded **availability-only** inquiry to Nothing
   Support for the exact signed `2601281407` full/service package and matching
   source/provenance inputs. Do not accept, download, receive, store, extract,
   or analyze any scoped artifact until Gate A-0 is completed and owner-signed.
2. If exact inputs cannot be obtained, decide whether to prepare a separate
   owner-approved **complete `2603231635` A/B rebaseline**. That is a persistent
   mutation with currently unproven rollback; it needs a distinct Gate A-0,
   claims/locks, package/AVB/rollback review, recovery plan, and attended
   capsule. A transient boot or boot-only flash would create a mixed-build
   tuple and is forbidden.
3. Whichever build is selected, complete the multi-root necessity audit,
   provision and prove both pre-UFS sinks, build a hash-pinned no-module
   recovery reader, and then copy/sign the item-12 qualification capsule.

No action in this record authorizes acquisition, rebaseline, flashing, or a
phone run.
