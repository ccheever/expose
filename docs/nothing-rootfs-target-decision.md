# Nothing Phone (4a) Pro — D6 Rootfs Target Decision

**Status:** Approved for Clear metadata target (no S1b destructive write scheduled)
**Required by:** LLP 0120 §S1.1 task 1
**Author:** Charlie Cheever / Claude
**Date:** 2026-05-02
**Related:** LLP 0107, LLP 0113, LLP 0120, LLP 0128, LLP 0130, `docs/nothing-phone-4a-pro-display-path-decision.md`

## Decision

**Primary D6 rootfs target: `metadata` partition.** All other partitions are
explicitly out of scope for the D6 destructive write. `userdata` is reserved
as a fallback only after LLP 0113's slot/UFS-Boot-Lun ambiguity is resolved
in writing.

Rationale in one paragraph: D6's rootfs requirement is busybox + a tiny init +
a marker file persisted across reboot and power cycle. The metadata partition
is already proven writable from stage0 on Clear (runs 194 and 195 wrote and
re-read `/expose-metadata/aconfig/*.txt` across reboot to stock Android),
is not slotted, is not under verified boot, has a clean `fastboot erase
metadata` recovery path that the device performs in normal flows, and has no
device-identity content. Choosing metadata removes the LLP 0113 service-tool
ambiguity from the S1 critical path entirely. The price is the small but now
quantified storage surface (64 MiB on Clear per the 2026-05-03 pre-write
baseline below) and a one-time conflict with the existing `expose-clear-*`
evidence writers, both of which are manageable.

This decision applies to D6 only. Post-D6 work that needs a real `userdata`
or a carved partition gets its own decision record.

## Candidates Considered

| Candidate | Size | Slotted | AVB-covered | Wipe cost | Recovery path | LLP 0113 ambiguity | Current users |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `metadata` | 64 MiB on Clear | No | No | clean wipe is intended | `fastboot erase metadata` (runs in normal flows) | None — not slotted, not in service-tool slot UI | Stage0 evidence files under `/expose-metadata/aconfig/*` |
| `userdata` | several GB | No | No | full user-data wipe | `fastboot -w` or service-tool `Flash Userdata` checked | **Yes** — LLP 0113 §"Open Questions" not yet resolved on what `Slot B` UI write to `_a` partitions actually means; LLP 0113 §"Things To Avoid" explicitly says keep `Flash Userdata` unchecked by default | Stock Android user data; FBE-encrypted |
| Carved new partition | n/a | n/a | n/a | requires GPT modification | repartition + restore | High — modifying the GPT on a Qualcomm device with vendor partitioning rules is in the "device-unique partitions" risk class | None |
| `persist` / `modemst*` / `fsg` / `frp` / calibration / IMEI partitions | varies | No | varies | catastrophic | none safe | n/a | Device identity, modem calibration, anti-rollback |

`persist` and the modem/identity partitions are excluded by LLP 0113 §"Do Not
Touch Device-Unique Partitions Casually" and are listed only to make the
exclusion explicit.

The carved-partition option is excluded because GPT modification on this
device falls in the same risk class as `init_boot` flashing per LLP 0113 — a
recovery cost that does not buy anything D6 needs.

## Why metadata-first

1. **Already proven writable from stage0.** The current 194 and 195 Clear
   runs mount `/dev/block/by-name/metadata` rw as f2fs, write durable files
   under `/expose-metadata/aconfig/`, unmount, and reboot. Files survive into
   stock Android. This is the same code path D6 will use.
2. **Not slotted.** LLP 0113 lists "why the final `Slot B` UI path wrote
   A-labeled partitions and set `Boot Lun: 1`" as an unresolved ambiguity.
   That ambiguity is purely about slotted boot-chain partitions and the
   service-tool slot selector. Metadata is not slotted, has a single name, and
   the service tool's slot selector does not affect it.
3. **Not under verified boot.** Metadata is not in the `vbmeta` chain. Stage0
   mounting it rw does not perturb verified boot, AVB, or dm-verity state.
   Verified boot state remains `orange` (unlocked) and `veritymode=enforcing`
   regardless of D6 writes here.
4. **Wipe is the documented recovery.** `fastboot erase metadata` is part of
   normal Android maintenance flows. The recovery cost is bounded and well
   understood. Pink/Windows installed-mode `boot_a` validation already
   exercises restore paths that touch this surface safely.
5. **Sufficient capacity.** D6 needs busybox (~2 MB statically linked) + an
   init script + marker files + a small evidence directory. This fits inside
   metadata with margin for the existing `aconfig/` evidence files, provided
   the directory layout in §"Conflict with existing metadata writers" is
   followed.
6. **No device identity at risk.** Metadata holds Android encryption metadata
   for FBE keys plus recovery state. Wiping it loses FBE key handles and
   requires a one-time userdata wipe on the next stock boot, which is the
   intended Android behavior on metadata loss. It does not affect IMEI, modem
   calibration, baseband, or any device-unique identity store.

## Why not userdata (yet)

`userdata` would provide more space for post-D6 work, but it carries three
properties that disqualify it as the D6 default:

1. **LLP 0113 ambiguity is unresolved for slot mapping.** The service-tool
   `Slot B` UI path that wrote A-labeled partitions and set `Boot Lun: 1`
   during the original Pink recovery means the operator does not yet have a
   confident model of what the service tool will do to userdata under each
   slot UI choice. Until that model is in writing, destructive userdata
   writes have an unbounded recovery surface.
2. **`Flash Userdata` default is unchecked for a reason.** LLP 0113 §"Do Not
   Check Flash Userdata Unless Wiping Is Intended" makes the wipe an explicit
   operator decision. D6 should not silently change that default.
3. **FBE coupling.** Userdata is FBE-encrypted with keys that live in
   metadata. Reformatting userdata for an Expose rootfs without a coordinated
   metadata wipe leaves stage0 looking at an unmounted/encrypted target
   surface, which adds bring-up complexity for no D6 benefit.

If a future workstream needs more than metadata can hold, write a separate
`docs/nothing-userdata-rootfs-target-decision.md` that resolves the LLP 0113
slot/UFS Boot Lun mapping first.

## Verified boot, AVB, dm-verity

- Metadata is not part of the `vbmeta` chain. Writing it does not change AVB
  state, dm-verity state, or rollback indices.
- Verified boot state stays `orange` (unlocked) and `veritymode=enforcing`
  irrespective of D6 metadata writes.
- The Expose stage0 boot used for D6 is `fastboot boot`-supplied per the LLP
  0120 §"Explicit allowances" clause, so no boot-chain partition write
  accompanies the rootfs write. The persistence proof is rootfs survival
  across power cycle plus re-entry of the documented Expose boot path; it is
  not a claim about installed boot images.
- Mounting metadata rw from stage0 uses the same f2fs path Android uses; it
  does not require disabling SELinux, AVB, or dm-verity in the kernel.

## FBE / metadata interactions

- A D6 metadata write erases or fragments Android's FBE key handles for the
  current `userdata` instance.
- On the next stock Android boot after a D6 demo, Android will detect the
  inconsistent key state and require a one-time userdata wipe. This is the
  expected, documented Android behavior on metadata loss.
- D6 demo unit must therefore be one whose `userdata` we are willing to wipe
  on the next stock-boot recovery. Default: use Clear for the demo (already
  the same-boot HID lane), and accept that the next post-demo stock-boot
  triggers a userdata wipe. This must be recorded in the run capsule.
- If the operator later needs the Clear unit's stock userdata preserved, the
  demo can move to silver or pink and the same FBE consequence applies on
  that unit.

## Recovery path

Primary recovery (no service tool needed):

```text
fastboot -s <serial> erase metadata
fastboot -s <serial> reboot
# stock Android boots, performs one-time userdata wipe (FBE consequence)
# then completes setup wizard or returns to setup
```

Verification after recovery:

1. ADB returns; `getprop` fingerprint matches the pre-decision baseline (see
   "Pre-write check" #2 below).
2. `cat /proc/partitions` shows the metadata partition with the same size as
   the baseline.
3. `fastboot getvar all` returns the same values it returned in the most
   recent stock-oracle bundle.

Service-tool fallback (only if `fastboot erase metadata` fails):

1. Use `NothingFlashTool` / `25111Pro` per LLP 0113 §"Final Successful
   Flash", with `Flash Userdata` **unchecked** unless wiping is explicitly
   intended.
2. Do not select `Slot B` UI flows unless the LLP 0113 open question on what
   that path actually writes is resolved first.

## Rollback procedure for the first S1b destructive write

This is the LLP 0107 persistent-write evidence bundle shape for the first
metadata write from the on-screen Expose shell.

Pre-write:

1. Capture passive metadata snapshot. From stock Android with adb root or
   from the running stage0:
   - `dd if=/dev/block/by-name/metadata of=<host>/metadata-pre-d6.img bs=1M`
   - `sha256sum <host>/metadata-pre-d6.img > metadata-pre-d6.sha256`
2. Capture stock-fingerprint baseline: `getprop`, `fastboot getvar all`,
   `cat /proc/partitions`. Save under
   `/Users/ccheever/expose-build/firmware/nothing-4a-pro/d6-bundles/<ts>-d6-prewrite/`.
3. Confirm a known-good stock boot.img is staged for the unit's slot.

Write:

1. Run the D6 boot image with the prepared S1b payload from the on-screen
   shell. The payload writes busybox + init + marker file under
   `/expose-metadata/d6/`. Existing `aconfig/` files are not touched.
2. Capture post-write metadata snapshot via the same stage0 path:
   `dd ... of=<host>/metadata-postwrite-d6.img` and sha256.

Power cycle and re-entry:

1. Power off.
2. Re-enter the documented Expose boot path (per `docs/d6-on-device-shell-demo.md`).
3. From the Expose shell, `cat /expose-metadata/d6/marker` and confirm the
   exact contents persisted.

Rollback:

1. `fastboot -s <serial> erase metadata` per "Recovery path" above.
2. `dd` post-rollback metadata image and sha256; confirm it differs from the
   pre-write snapshot only in the expected metadata-init shape (Android will
   re-create FBE skeleton on next boot; the partition will not byte-match the
   pre-write image, but it must reach the post-erase shape Android creates
   automatically).
3. Confirm `getprop` fingerprint matches baseline after the post-recovery
   stock boot completes.

Bundle the pre-write snapshot, write transcript, post-write snapshot,
post-power-cycle Expose-shell readback, and post-rollback snapshot under
`/Users/ccheever/expose-build/firmware/nothing-4a-pro/d6-bundles/<ts>/` per
LLP 0107 evidence discipline.

## Conflict with existing metadata writers

Stage0 currently writes evidence files under `/expose-metadata/aconfig/` (see
runs 194, 195, 196). D6 must not collide with those.

Convention going forward:

- D4 / E1 / instrumentation: keep writing under `/expose-metadata/aconfig/`
  with the existing `expose-clear-*-*.txt` naming.
- D6 rootfs: write under `/expose-metadata/d6/` only.
  - `/expose-metadata/d6/bin/busybox`
  - `/expose-metadata/d6/init`
  - `/expose-metadata/d6/marker.txt`
  - `/expose-metadata/d6/evidence/` for run-specific evidence written from
    the on-screen shell

The first D6 destructive run should be scheduled when no parallel D4
instrumentation depends on `/expose-metadata/aconfig/` content surviving.

## LLP 0113 open questions resolved for this target

For the metadata target only:

- "Why the final `Slot B` UI path wrote A-labeled partitions and set `Boot
  Lun: 1`" — **does not apply.** Metadata is not slotted; the service-tool
  slot UI does not select between metadata variants.
- "Whether `Boot Lun: 1` maps to a UFS boot LUN detail, an Android slot
  detail, or both" — **does not apply.** Metadata lives on the same UFS LUN
  as `userdata`, not on the boot LUN. The service-tool boot-LUN selector
  does not affect metadata.
- "What exact package metadata maps `25111Pro_release_user_20260204_221542.ntpi`
  to build incremental `2602042215`" — **does not gate D6.** D6 recovery
  uses `fastboot erase metadata`, not the service-tool restore package.
- "Whether a future service restore can be made more surgical than the broad
  selected-partition flash" — **does not gate D6.** Service tool is the
  fallback recovery only; primary recovery is fastboot erase.

These questions remain open for any future userdata-target decision.

## Pre-write check (one-shot phone time required)

Before this doc is signed off and the first S1b run is built, capture the
following from a passive readback (no destructive write):

1. **Exact metadata partition size.** From stock Android adb shell:
   `cat /proc/partitions | grep metadata` and
   `ls -la /dev/block/by-name/metadata`.
2. **Current `getprop` fingerprint** for the demo unit (Clear): save as the
   baseline against which post-recovery comparison runs.
3. **`fastboot getvar all` output** for the demo unit at the same time, save
   alongside the getprop baseline.

These three artifacts pin the rollback verification criteria. Capture is
unattended-allowed under LLP 0130 §"U-STOCK-NOHUB-CAPTURE" because no cable
move or role write is required.

### Pre-write check result, 2026-05-03

Captured for Clear serial `00339362A001843` from the local Mac with no cable
move and no role write:

- D6 prewrite bundle:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/d6-bundles/20260503T104147Z-clear-d6-prewrite/`
- Bootloader baseline:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260503T104147Z-d6-clear-prewrite-baseline/`
- Stock fingerprint:
  `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
- Slot and boot state: slot `_a`, verified boot `orange`, verity mode
  `enforcing`, Android boot completed after the bootloader capture.
- Metadata block path: `/dev/block/by-name/metadata -> /dev/block/sda11`.
- Exact metadata size: `partition-size:metadata: 0x4000000`, 67,108,864
  bytes / 64 MiB. The 25% D6 budget is therefore 16,777,216 bytes.
- Reference BusyBox already staged in the build tree is 2,368,240 bytes
  (`sha256=78d159f088f53d38f4c6bc0963b2b3afcb666a25dcb60b116414e537c6faa2c9`),
  leaving ample margin for a tiny init, marker file, and evidence directory.

Stock Android's unprivileged shell cannot read `/proc/partitions` or run
`blockdev --getsize64` on `metadata`; the exact size is therefore taken from
the fastboot `partition-size:metadata` value in the bootloader bundle.

### Host-side bundle prep, 2026-05-03

Non-destructive D6 rootfs staging is now repeatable with:

```sh
scripts/build-nothing-d6-metadata-rootfs-bundle.sh
```

The script builds a host-side payload tree and tarball only. It does not write
to the phone. The payload target remains `/expose-metadata/d6/` and the script
fails if the bundle exceeds the 16,777,216-byte budget.

Latest prepared bundle:

- Bundle:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260503T111636Z-nothing-d6-metadata-rootfs/`
- Payload bytes: 2,368,975.
- Tarball sha256:
  `2dcf18d96342788b698a0d31a475050b12953c81c8b182f8e575fafa82c7676d`
- `SHA256SUMS` sha256:
  `f8ada79e3e50d47614c73fd0f85316c93f8a7971bd075a0edd47b999eeef8364`

This removes the build/artifact-prep piece from the future S1b destructive
write. It does not approve or perform the write.

## Sign-off

D6 metadata target is approved for the first S1b destructive write only after:

- [x] The "Pre-write check" artifacts above are captured and reviewed.
- [x] The metadata partition size confirms busybox + init + evidence fits
      with margin (target: ≤25% of partition size used by D6).
- [x] Charlie has reviewed this doc and recorded approval here.

Approved by: Charlie Cheever (`APPROVE CLEAR METADATA` in attended chat)
Date: 2026-05-04T04:26:07Z

Approval applies only to the metadata target on the unit named in the run
capsule. Userdata, slotted partitions, GPT modification, and persist/modem
partitions remain out of scope under this decision.
