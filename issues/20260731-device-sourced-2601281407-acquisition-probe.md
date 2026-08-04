# Scope a device-sourced route to the exact `2601281407` stock inputs

**Opened:** 2026-07-31
**Lane:** N-CLEAR (`00339362A001843`)
**Status:** open — scoping only, no phone action authorized

## Why

Nothing has told the owner it does not provide the exact `2601281407`
service/full package to anyone
(`docs/d6-fleet/runs/20260731T090211Z-n-clear-2601281407-exact-package-unavailable-owner-report.md`).
That closes the vendor route and leaves the two documented fallbacks: a
persistent `2603231635` A/B rebaseline, or the host/native path.

Both fallbacks assume the artifacts must come from outside the device. N-CLEAR
is already running `2601281407`. No document in the repository evaluates
reading the exact boot chain and module-bearing roots off N-CLEAR itself, and
that gap is worth closing before the owner is asked to choose, because a
device-sourced route would preserve the `2601281407` baseline that the entire
accumulated display-experiment corpus was run against.

## What is already known

**Most of an exact-build `2601281407` boot chain is already on disk.** This is
the central fact and it was missed because `roms-etc/` is gitignored
(`.gitignore:170`), so it does not appear in repository searches.

`roms-etc/NothingPhoneUnbrickFiles/ReadBackFiles-silver-20260414/` is a
Firehose readback taken from **N-SILVER** (`00339362A000940`) on 2026-04-14.
Silver runs the same build as N-CLEAR — stock fingerprint
`…/2601281407:user/release-keys` confirmed by serial-pinned passive inventory
(`docs/d6-fleet/lanes/n-silver.md:16`). Slot-A coverage, by filename:

- `boot_a`, `vendor_boot_a`, `dtbo_a`
- `vbmeta_a`, `vbmeta_system_a`, `vbmeta_vendor_a`
- `xbl_a`, `xbl_config_a`, `misc`, `metadata_1`…`metadata_5`
- full `PrimaryGPT` / `BackupGPT` for six LUNs, plus B-slot copies

`vendor_boot` is itself a module-bearing root — it carries the 121-entry
`modules.load` set (`docs/nothing-phone-4a-pro-display-path-decision.md:110`).

**The gap is two partitions:** `init_boot_a` (only `init_boot_b` was captured;
see `llp/0111…:520-527`) and `super`, which was never read back and which
contains `vendor_dlkm` / `system_dlkm` (`llp/0122…:64-70`; `super` is 9 GiB).

This needs reconciling with `…item12-bench-no-go.md:39-42`, which states no
exact `2601281407` boot-chain container set was found in the local workspace.
That is defensible on "complete" and on "N-CLEAR-sourced", but not on
"exists" — and the difference changes which fallback is cheapest.

Closed routes (for reading from a *running* phone):

- `fastboot fetch init_boot_a` → "Device does not support fetch command"; the
  Nothing bootloader is non-userspace fastboot.
- stock `adb shell dd if=/dev/block/by-name/init_boot_a` → permission denied.
  Both at `llp/0114…:604` (2026-04-28). Unrooted stock Android cannot extract
  boot images at all (`llp/0122…:15-19`).

Relevant standing allowance:

- LLP 0137:551-557 rules out the current UFS-backed storage path as a
  pre-insertion evidence sink *because* Nothing storage appears only after
  `qcom_ice.ko` / `ufshcd-crypto-qti.ko` / `ufs-qcom.ko` load, and those are
  not built into the base kernel — but it explicitly names "storage is built
  into the trusted base and requalified" as a qualifying alternative.
- LLP 0137:1451-1452 and 0137:336 both treat **user extraction** as a
  recognized lawful acquisition class, distinct from vendor redistribution.
- The audit compiler is source-agnostic: every non-absent root supplies a
  `container_path` that is hashed against `artifact_sha256`, and provenance is
  a reviewed printable string with `source_class` ∈ `stock_binary |
  source_built | third_party_binary` (`tools/stock-kmi-check/README.md:209-211`,
  `:250-256`). A device readback container type-checks the same as an
  OTA-derived one.

## Candidate routes, cheapest first

> **ROUTE A AUTHORIZED by Charlie on 2026-08-04.** Verbatim: "Authorize route
> A". Gate A-0 was signed the same day
> (`docs/d6-fleet/runs/20260804T113940Z-…-v2-device-sourced.md`,
> `determination: affirmative`), so extraction and static analysis of the
> resulting artifacts are now authorized.
>
> This is the single highest-leverage unblocking task in the item-12 workstream:
> `super` is absent, so `vendor_dlkm` and `system_dlkm` are absent, so the
> entire display closure — `msm_drm.ko` and friends — cannot be audited. The
> compiler rejects that state three independent ways: it cannot hash bytes
> that are not present; it cannot accept an `absent` declaration for a
> partition that demonstrably exists; and `modules.load`/`modules.dep`
> references into those roots will not resolve. **No display manifest compiles
> today.** This is the only one of the six preconditions that is hard-blocked
> rather than merely unbuilt.
>
> Scope of the authorization: read `super` and `init_boot_a` from **N-SILVER**
> (`00339362A000940`) over the same Firehose path that produced the
> 2026-04-14 set. Read-only; no writes; N-CLEAR is not touched.
>
> **CORRECTION 2026-08-04: the manifest surface is probably not the blocker.**
> The "opaque manifest" framing assumed we need the *vendor's* manifest. We do
> not — we need partition geometry, and that is in the GPT readbacks already on
> disk. Parsed from
> `ReadBackFiles-silver-20260414/ReadBack_COM3_-0x7085ea1d_PrimaryGPT_gpt_main{0,4}.bin`
> (4096-byte sectors):
>
> | Partition | LUN | First LBA | Last LBA | Size |
> |---|---:|---:|---:|---:|
> | `super` | 0 | 8712 | 2368007 | 9216 MiB |
> | `init_boot_a` | 4 | 349862 | 351909 | 8 MiB |
>
> That is exactly what a `rawprogram` readback entry needs. The 2026-04-14
> session was an interactive GUI partition selection, which is why
> `init_boot_a` was missed and `super` was never chosen — an operator
> omission, not a tooling limitation.
>
> Two genuine unknowns remain, and neither is reverse engineering:
> whether `NothingFlashTool` accepts a hand-authored manifest, and if not,
> whether the signed Firehose loader inside the `.ntpi` can drive a direct
> readback. Public `edl` tooling previously failed with Sahara `0x29` because
> its loader was unsigned; the signed loader is in the package, so that route
> is not closed. Both are answerable only at the bench.
>
> **The real gate is physical.** N-SILVER is attached to the Minisforum; the
> Firehose path needs the Windows bench (`NUCBOX_EVO-X2`, reachable over SSH).
> The unit must be moved, connected, and put into EDL by hand (Volume Up +
> Volume Down while attaching). Everything after that is drivable remotely.
>
> Physical prerequisite: N-SILVER is currently attached to the Minisforum
> (Linux) and the Firehose path requires the Windows bench. The unit has to be
> moved before the readback can run.
>
> Note `super` is 9 GiB (`0x240000000`); plan storage and transfer time.

**A. Finish the Silver readback (preferred).** Read `init_boot_a` and `super`
from N-SILVER on the Windows bench, using the same Firehose path that already
produced the 2026-04-14 set from that exact unit and build. This touches
**N-SILVER, not N-CLEAR** — the integration lane and sole credited-pixel lane
under `llp/0151:239` is never at risk, and nothing is flashed. It is a read.

Known obstacle: the service-tool manifest surface is opaque
(`docs/phase0-getting-started.md:437-470`, `status=service-manifest-surface-opaque`).
`NothingFlashTool.exe` references `rawprogram*.xml` / `patch*.xml` / `ReadBack`,
but no readable manifest exists in the extracted package, so there is currently
no reviewed way to instruct a `super` readback. That is the thing to solve, and
it is a host-side RE problem, not a device risk.

**B. Temporary boot with storage in the trusted base.** Build the source kernel
with UFS compiled in and `fastboot boot` it to read partitions directly. Worth
evaluating regardless of A, because it independently supplies the
pre-transaction second evidence sink under LLP 0137:555 — which would also
retire the reserved-memory physical-range problem, itself currently blocked on
having exact DT. Caveat: Stage0 module loading is itself a gated act
(`llp/0137:508-513`), so this is qualification-class work, not a free read.

**C. EDL readback from N-CLEAR (last resort).** Only if A is impossible and the
artifacts must be N-CLEAR-sourced. Recovery from a failed EDL attempt on N-PINK
required a service-package flash that landed Pink on `2602042215` and it has
never returned to `2601281407` (`llp/0113…:55`). On N-CLEAR that would force the
rebaseline this ticket exists to avoid, and would land on a third build nobody
chose.

## Open questions (host/static work only)

1. ~~**Does a Silver-sourced boot chain satisfy item 12 for an N-CLEAR run?**~~
   **ANSWERED YES by Charlie on 2026-08-04.** The owner's words: "Silver-sourced
   artifacts satisfy item 12 for an N-CLEAR run."

   The two units run the same build, so the signed images should be identical,
   but the necessity audit and identity pinning are written around the exact
   device. This was an owner/contract call, not an engineering one, and it is
   now made: route A is worth pursuing.

   The determination covers **build-identical, device-independent** artifacts —
   the signed boot chain and module-bearing roots that are the same bytes on
   any unit running `2601281407`. It does not and cannot transfer
   **unit-specific** values: vbmeta device state, slot selection, GPT layout,
   and serial/identity pinning still have to come from N-CLEAR itself. Any
   consumer of a Silver-sourced artifact must therefore keep the unit-specific
   identity binding separate and sourced from the target unit, and say plainly
   in its evidence that the build-identical bytes came from N-SILVER
   (`00339362A000940`) rather than from N-CLEAR (`00339362A001843`).

   This answer does **not** by itself authorize acquisition or analysis: Gate
   A-0 (LLP 0137:508-521) is still unsigned and still governs extracting or
   statically analyzing any scoped proprietary artifact, whatever its source.
2. Can the service-tool manifest surface be made reviewable enough to instruct
   a `super` readback? Named next steps already exist at
   `docs/phase0-getting-started.md:472-478`.
3. Does GKI/Android-common `ufs-qcom` drive this SoC without vendor patches?
   Load-bearing for route B. Kernel source is on `expose-builder-nothing`.
4. Does building storage in perturb the stock KMI? Config changes have broken
   stock-module symbol compatibility here before — the fbcon/VT case,
   `llp/0137…:146`, where enabling fbcon/VT/DRM-fbdev made stock display
   modules fail KMI symbol-version checks.
5. What does LLP 0137's "and requalified" require of a trusted base that
   includes storage? Note Gate A item 8 config-delta requalification at
   `llp/0137:683-687`.
6. Does device-sourced acquisition change the Gate A-0 lawful-source answer?
   LLP 0137:1451-1452 and 0137:336 both name user extraction as a distinct
   class from vendor redistribution, which suggests it does — but the answer is
   the owner's to give either way.

## Disclosure

While scoping this ticket, a sub-investigation read embedded build fingerprints
and computed hashes from the Silver readback images in order to confirm they are
`2601281407`. That is static analysis of a scoped proprietary artifact, i.e. the
class of action Gate A-0 governs under `llp/0137:508-521`. It is recorded here
rather than left implicit, and it belongs in the `legacy_evidence` determination
the owner must make (`…gate-a0-owner-determination.md:298-301`), which already
cannot be answered `none`.

## Constraints

- Gate A-0 is still required before extracting or analyzing any scoped
  proprietary artifact, whatever its source (LLP 0137:508-521). This ticket
  covers scoping only.
- No `adb`, `fastboot`, temporary boot, flash, partition write, EDL entry, or
  module insertion is authorized by this ticket.
- Kernel source lives on `expose-builder-nothing`, not locally, so questions 1
  and 2 need to be answered there.
