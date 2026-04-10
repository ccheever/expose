# LLP 0066: Filesystem and Partition Layout

**Type:** RFC
**Status:** Draft
**Systems:** OS, Kernel, Storage, Security, OTA
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-09
**Revised:** 2026-04-10 (store-layout, boot-metadata partitions, and update-path cross-links incorporated)
**Related:** LLP 0002, LLP 0009, LLP 0011, LLP 0016, LLP 0021, LLP 0063, LLP 0067, LLP 0068

## Summary

This RFC proposes Exposé's partition layout and filesystem choices for the Nothing Phone (4a) Pro and Pixel 10 Pro XL. The starting point is a mix that mirrors what modern Android uses, because Android has solved the same problem on the same class of hardware: Android boot images (`boot`, `init_boot`, `vendor_boot`) for the kernel handoff, dynamic logical partitions for verified read-only system images, and a flash-optimized encrypted writable volume for app and user data.

**Recommended layout:**

| Partition | Filesystem | Purpose |
|-----------|------------|---------|
| `boot`, `init_boot`, `vendor_boot` | Android boot image format | Kernel, ramdisks, and vendor boot metadata |
| `vbmeta*` (device-equivalent AVB metadata partitions) | AVB metadata | Boot-time verification descriptors for boot/system/vendor images |
| `misc` / `metadata` (device-equivalent boot metadata) | Boot-control metadata | Boot control block, slot retry counters, and update metadata |
| `super` | Dynamic partition container | Holds logical system/vendor partitions |
| `system_a`, `system_b` | EROFS + zstd + dm-verity | Read-only OS image (A/B slots for atomic OTA) |
| `vendor_a`, `vendor_b` | EROFS + zstd + dm-verity | Vendor firmware and per-device blobs |
| `userdata` | F2FS with fscrypt, quotas, and CE/DE policies | Shared growable writable pool containing `/store` and `/data` namespaces |
| `tmp` | tmpfs | In-memory scratch |

**Key decisions:**

1. **F2FS, not ext4, for writable partitions.** F2FS is flash-optimized and is Google's choice for Pixel devices.
2. **EROFS, not squashfs or ext4, for read-only system/vendor logical partitions.** EROFS compresses better than ext4 and is specifically designed for Android-style verified system images.
3. **Classical A/B logical partitions in v1, with Virtual A/B explicitly tracked and btrfs kept as a longer-horizon alternative.** The tradeoff is discussed in detail below. Classical A/B is the conservative default for first bring-up; Virtual A/B is the first space-saving alternative to evaluate; btrfs snapshots remain plausible but more radical.
4. **A dedicated `store` namespace and quota domain, not a fixed GPT partition.** The content-addressed package store remains logically separate from user data, but both live inside one growable `userdata` filesystem so free space is not stranded by an early partition-size guess.
5. **No dedicated cache partition.** Regenerable caches live either under `/store` (when keyed to immutable content) or in wipeable directories under `/data`. Modern seamless-update Android devices do not need a separate OTA cache partition.
6. **Full-disk encryption is not the model.** File-based encryption via fscrypt, matching modern Android (Credential Encrypted / Device Encrypted storage classes).

## Motivation

The filesystem layout is invisible to users when it is working and catastrophic when it is wrong. Once a device ships with a particular partition layout, changing it requires a full data migration on every device, which is expensive and risky. Making this decision carefully before the first public release matters more than most other early decisions.

Specific goals for Exposé's layout:

- **Security by default.** User data is encrypted at rest. The system image is verified on every boot. A compromised app cannot read the system partition or another app's data.
- **Atomic OTA updates with rollback.** A failed update must not brick the device. If the new system boots but crashes repeatedly, the device must automatically revert to the previous system.
- **Flash longevity.** Wear leveling and write amplification matter. Mobile eMMC/UFS has a finite number of program-erase cycles. Poor filesystem choices can dramatically shorten device life.
- **Fast, predictable app install.** The content-addressed package store (LLP 0009) is on the hot path for every app install and every instant-app load. It cannot be a bottleneck.
- **Graceful degradation under pressure.** When storage fills up, the system should recover gracefully rather than corrupting data or deadlocking.
- **Compatibility with the existing Linux filesystem ecosystem.** We ship Linux drivers, Chromium, Rust, and a lot of other software that expects standard POSIX filesystem semantics and glibc.

## The filesystem landscape

A full survey is in LLP 0011's filesystem research section (not yet written; this RFC fills that gap). The short version, focused on what matters for a mobile phone OS:

### ext4 — the safe default

Mature since 2008, every Linux developer knows it, `e2fsck` is rock solid, fscrypt integration is complete. Every existing mobile Linux distribution (postmarketOS, Mobian, SailfishOS, Ubuntu Touch) uses ext4 and nothing else.

Downsides for mobile:
- Designed for spinning disks, with fixed journal locations that create write hotspots on flash.
- No compression, no snapshots, no checksums on data.
- Flash-friendliness is entirely delegated to the eMMC/UFS FTL — ext4 itself does nothing to optimize for flash geometry.

For a new mobile OS, ext4 is the "boring, safe, works" choice. It would be defensible. But F2FS is specifically designed for this use case and has been battle-tested by Android at scale since ~2019.

### F2FS — flash-optimized Linux filesystem

Samsung developed F2FS starting in 2012, merged into Linux 3.8, and it is now the default for Pixel devices and most flagship Android devices. Its log-structured layout matches flash erase block geometry, reducing write amplification and extending flash lifespan. It supports the same fscrypt integration as ext4, so file-based encryption is a non-issue.

Specific advantages for mobile:
- Segment-aligned writes match NAND erase blocks.
- Checkpoint-based crash recovery is fast (unlike ext4's journal replay).
- LZ4/zstd compression per file, configurable.
- Adaptive logging adjusts to workload patterns.
- Mature tooling (`fsck.f2fs`, `mkfs.f2fs`, etc.) at this point.

Downsides:
- Smaller community than ext4. Fewer people debugging edge cases.
- More complex on-disk format; when things go wrong, recovery is harder than ext4.
- Does not support user-visible COW snapshots (unlike btrfs).

F2FS is the correct choice for the `data` and `store` writable volumes on Exposé. Wipeable transient caches should live as directories on those writable volumes rather than in a dedicated `cache` partition.

### EROFS — read-only, compressed

Enhanced Read-Only File System, merged into Linux 5.4 (2019), specifically designed for compressed read-only root images on mobile. Android 13+ uses EROFS for `/system` and `/vendor` on Pixel devices. Supports LZ4 and zstd block compression, typically achieving 30-50% compression ratios on Android system images.

Why this matters for Exposé:
- The OS image is a pile of binaries, libraries, fonts, assets, and config files that never change at runtime. A compressed read-only filesystem is the right shape.
- Pairs cleanly with dm-verity (device-mapper verity) for verified boot. The entire filesystem is hash-tree-verified at read time — any tampering is detected.
- Smaller system partition = more space for user data, or smaller OS download for updates.

EROFS is the correct choice for the read-only `system_*` and `vendor_*` logical partitions.

### Android-style boot artifacts and update topologies

Modern Android-class phones no longer look like "a FAT boot partition plus some ext4 partitions." Three specific realities matter for Exposé:

1. **Kernel handoff and verified-boot metadata use Android boot artifacts.** The bootloader expects `boot`, `init_boot`, and `vendor_boot` style images plus `vbmeta`-style verification metadata, not a generic FAT32 volume full of files.
2. **System partitions are typically dynamic logical partitions inside `super`.** That is the ecosystem Exposé is entering on Pixel- and Nothing-class hardware.
3. **Seamless update space savings are not just "A/B or btrfs."** Android's own answer is now **Virtual A/B** (compressed snapshots layered on top of dynamic partitions), which meaningfully reduces the classic A/B space penalty without switching filesystems.

That gives Exposé three realistic system-update topologies:

| Topology | Strength | Weakness |
|----------|----------|----------|
| **Classical A/B logical partitions** | Simplest mental model and rollback story | Pays the full inactive-slot space cost |
| **Virtual A/B (compressed snapshots)** | Keeps Android-compatible tooling while reducing space overhead | More moving parts in the update stack |
| **Filesystem-native snapshots (btrfs)** | Elegant rollback and multiple restore points | Largest architectural departure from Android norms |

**v1 decision:** start with classical A/B logical partitions because they are easiest to reason about during first custom bring-up. **Tracked next step:** evaluate Virtual A/B before revisiting the more radical btrfs path.

### btrfs — COW, snapshots, a real contender for the system partition

btrfs is a copy-on-write filesystem with first-class snapshots, transparent compression (zstd), data checksums, and multi-device support. Fedora Workstation defaulted to btrfs in 2020, openSUSE has used it by default for years, and it is considered production-quality for most desktop use cases.

**Why btrfs is tempting:** The snapshot-based OTA update model. Instead of maintaining two copies of the system partition (the classical A/B scheme), you have one btrfs partition with a snapshot taken before each update. The update writes new files to the live filesystem (as COW), and if anything goes wrong, you roll back to the snapshot. If the new state is stable, you delete the old snapshot.

Compared to **classical** A/B partitions:
- **Disk space:** btrfs snapshots only store the *changes* between snapshots, not full copies. A classical A/B scheme duplicates the entire system partition regardless of how small the update is. On a typical phone with a 4 GB system image, A/B wastes 4 GB; btrfs might waste 200-500 MB for an incremental update.
- **Update bandwidth:** similar story — btrfs send/receive can deliver just the delta.
- **Rollback semantics:** arguably cleaner with btrfs (you can keep multiple rollback points), but both schemes work.
- **Complexity:** btrfs is more complex than A/B + EROFS. The filesystem has to survive every edge case during update; A/B failure modes are simpler ("the other partition is still there").

Compared to **Virtual A/B**, btrfs still has an elegance advantage, but the disk-space argument is no longer a knockout. Virtual A/B gets much of the space win while staying inside the Android dynamic-partition ecosystem.

**Why we are not making btrfs the default:**

- btrfs is not battle-tested on mobile ARM64 at scale. Fedora on x86-64 desktops is a different workload profile.
- btrfs garbage collection ("balance" operations) can be slow and has historically been a problem on nearly-full devices, which phones often are.
- Android's billion-device experience with A/B and Virtual A/B has generated real tooling and real operational knowledge. btrfs for mobile is still comparatively uncharted territory.
- Classical A/B with EROFS is boring and works. Exposé can ship it confidently in v1 while keeping Virtual A/B as the first optimization path.

**Why btrfs is kept as a real option:** The snapshot model is genuinely elegant, and the disk-space savings matter on 128 GB devices. Exposé should:

1. Ship v1 with A/B + EROFS for the system partition.
2. Evaluate **Virtual A/B** on the target devices once first bring-up is stable.
3. Build a btrfs-based alternative in parallel only if Virtual A/B still leaves unacceptable constraints.
4. Compare the options on real update workloads: disk space usage, update bandwidth, rollback reliability, edge-case behavior when storage is nearly full.
5. If btrfs proves competitive or better than both classical and Virtual A/B, consider switching for a future release.

This is a case where "decide later based on measurement" is genuinely the right answer rather than a punt. The default is conservative; the alternative is tracked and evaluated.

### APFS, Fxfs, bcachefs — not viable

- **APFS** is Apple's, tied to Darwin, no mainline Linux driver, legal and technical dead end.
- **Fxfs** is Fuchsia's, runs as a user-space component on Zircon's VMO model, does not exist on Linux. Porting it would be a research project (LLP 0060 discusses why Fuchsia as a whole is not a starting point).
- **bcachefs** is a newer Linux COW filesystem with some appealing features (native encryption, checksums, compression) but is even less mature on mobile ARM64 than btrfs. Worth watching; not a v1 option.

### squashfs — considered and rejected

squashfs is an older read-only compressed filesystem. It would work for the system partition. EROFS is generally preferred over squashfs for mobile because:
- EROFS has better random-access performance (squashfs is optimized for sequential reads).
- EROFS is designed with mobile storage in mind; squashfs was originally for live CDs.
- Android already uses EROFS, so the tooling and bug fixes are targeted at our use case.

## Proposed partition layout

```
┌─────────────────────────────────────────────────────────────┐
│ Bootloader partitions (vendor-controlled, untouched by us)   │
│  - bootloader, modem fw, secure boot chains, etc.            │
├─────────────────────────────────────────────────────────────┤
│ boot / init_boot / vendor_boot                              │
│   Android boot image containers for kernel + ramdisks        │
├─────────────────────────────────────────────────────────────┤
│ vbmeta* / misc / metadata                                   │
│   verified-boot descriptors + slot / retry metadata          │
├─────────────────────────────────────────────────────────────┤
│ super             dynamic partition container                │
│   system_a        EROFS+dm-verity  ~3 GB                     │
│   system_b        EROFS+dm-verity  ~3 GB                     │
│   vendor_a        EROFS+dm-verity  ~500 MB                   │
│   vendor_b        EROFS+dm-verity  ~500 MB                   │
│   Exposé OS image + per-device vendor blobs                  │
├─────────────────────────────────────────────────────────────┤
│ userdata          F2FS+fscrypt    (shared growable pool)     │
│   /store  -> content-addressed package store, shared cache,  │
│              deterministic derived artifacts                  │
│   /data   -> user data, app private storage, settings, media │
│   quotas/reservations keep store growth from starving users  │
└─────────────────────────────────────────────────────────────┘

Ephemeral caches live under wipeable directories on `data`
tmpfs mounted at /tmp, /run, /var/run — in memory only
```

### Rationale for specific choices

**Why a separate `store` namespace instead of a separate fixed partition?**

The content-addressed package store (LLP 0009) and the shared package cache (LLP 0067) have several properties that make them distinct from user data:

- **Different lifecycle.** Store contents are immutable once written. Only a privileged installer writes to it; apps only read from it. This is closer to the system partition semantically, but it grows with app installs, so it cannot be read-only.
- **Different encryption model.** Store contents are already signed and content-addressed. They do not need per-user encryption (the signatures provide integrity, and the content is not secret — same apps on every device would share the same bytes). But they still benefit from fscrypt-style encryption against offline attacks.
- **Different backup story.** You do not back up the store — the packages can be re-downloaded. User data you back up.
- **Different size characteristics.** The store grows with installed apps. User data grows with photos, messages, downloaded files. Keeping them logically separate lets the system reason about "how much space are apps consuming" vs. "how much space is the user consuming" cleanly.

The important distinction is therefore **logical and policy-level**, not "must be a fixed-size GPT partition." A hard 20 GB `store` partition would create the wrong failure mode: `store` fills while `data` has free space, or vice versa. Exposé should instead use one growable `userdata` filesystem with:

- a `/store` namespace writable only by the installer and Tier 2 updater
- quota / reservation controls so store growth cannot silently consume all user-visible free space
- separate fscrypt policies and backup rules where appropriate

This keeps the lifecycle separation while avoiding stranded-space failures. If a future device class offers cheap, reliable dynamic repartitioning for writable volumes, Exposé can revisit separate physical store/data volumes later.

**Why Android boot images for `boot` / `init_boot` / `vendor_boot`?**

On the target devices, the bootloader expects Android boot image structures, not a generic FAT32 filesystem. Exposé should conform to that expectation rather than inventing a parallel boot path. The content is still small and unencrypted because the bootloader itself cannot decrypt — secure boot happens via signature/hash verification of the boot images, not via filesystem encryption.

**Why explicit AVB / boot metadata partitions?**

LLP 0068's OTA design depends on two categories of bootloader-visible metadata that are easy to forget if you only think in terms of filesystems:

- **AVB / `vbmeta` descriptors** anchoring boot-time verification of the boot images and dm-verity-protected logical partitions
- **Boot-control metadata** (typically `misc`, `metadata`, or a vendor equivalent) storing the boot control block, slot retry counters, and related update state

The exact partition names vary by device family, but the roles do not. Exposé therefore treats these partitions as part of the required layout, not as incidental bring-up details left outside the model.

**Why A/B slots?**

- Atomic OTA updates with rollback.
- Android's operational experience with A/B on billions of devices.
- Recovery is trivial: mark the other slot active, reboot.
- No filesystem complexity required — works with any filesystem (currently EROFS).

Downside: 2x the system partition disk usage in the **classical** A/B form. On a 128 GB device, that is ~6 GB spent on the second system slot. This is the cost we are paying for simplicity and battle-tested rollback in v1. Virtual A/B is the first candidate to reduce this cost without leaving the Android update model entirely.

**Why no dedicated `cache` partition?**

Classic Android devices once used a `cache` partition for OTA staging and miscellany. Modern seamless-update devices do not need it. Exposé should follow that lead:

- OTA payload staging happens in regular writable storage.
- Derived artifacts that are keyed from immutable content belong on `store`.
- Wipeable transient caches belong in directories on `data`.

This avoids spending a whole partition on a role that better lifecycle policies already cover.

**Why not encrypt the entire disk with dm-crypt?**

Full-disk encryption (FDE) via dm-crypt is the old model. It has several problems for a phone:

- **Decrypts at boot,** requiring the user to enter a passphrase before anything can happen. Fine for a laptop; terrible UX for a phone.
- **All or nothing.** A single key unlocks the entire disk. There is no way to let background services run (music, alarms) while the user's messages remain encrypted.
- **No distinction between "device is powered on" and "user has unlocked."** File-based encryption supports this distinction via separate key classes.

File-based encryption (fscrypt) is the modern answer:

- **Credential Encrypted (CE) storage** — decrypted when the user has authenticated (PIN, biometric). Most user data lives here.
- **Device Encrypted (DE) storage** — decrypted once the device is fully booted but before the user has authenticated. Data needed to run alarms, play music, handle incoming calls lives here.
- **Per-file and per-directory keys** allow fine-grained control. A lost or stolen device before first unlock exposes almost nothing.

This matches Android's CE/DE split, which is well-designed. Exposé adopts the same model.

### fscrypt key storage

fscrypt operates on **master keys** identified by opaque key identifiers. Directories are tagged with a key identifier in their inode metadata; fscrypt derives per-file keys from the master key internally. The DE/CE distinction is a policy abstraction that Exposé layers on top of fscrypt's key management, following the same model Android uses:

1. **Device Encrypted (DE) master key** — derived at boot from device identity + TEE-stored root. Provides access to alarm/background data. No user authentication required.
2. **Credential Encrypted (CE) master key** — derived at user unlock from the user's PIN/password/biometric + TEE-stored root. Provides access to user data.
3. **Per-file keys** derived internally by fscrypt from the master key, using the inode number and other context. The filesystem metadata stores the key identifier, not the key itself.

This matches the Android design and leans on LLP 0012 (Hardware Security TEE) for the root keys. See LLP 0012 for the TEE bring-up details.

**First-boot CE initialization.** Before the user sets a PIN or biometric during initial setup, CE storage is encrypted with a default key derived from the TEE root alone (no user secret). This is a known weakness — the device is encrypted at rest, but any boot can unlock CE until the user sets a credential. Android has the same behavior. Exposé should (a) strongly nudge users to set a PIN during initial setup, and (b) document that CE protection is only as strong as the user's credential.

### Bootloader trust chain

The boot chain begins at the SoC's immutable secure boot ROM, which verifies the bootloader, which in turn verifies the boot images before jumping to the kernel. On both target devices:

- **Pixel 10 Pro XL:** Google's bootloader supports a "custom AVB key" mode. After bootloader unlock (`fastboot flashing unlock`), a user can enroll a custom Android Verified Boot (AVB) key via `fastboot flash avb_custom_key`. Exposé signs its boot images with its own AVB key and instructs users to enroll it during installation. This gives Exposé a verified boot chain from the bootloader onward — the same mechanism GrapheneOS uses on Pixel devices. The bootloader shows a yellow "custom OS" warning screen; this is expected and documented.
- **Nothing Phone (4a) Pro:** Bootloader unlock is supported via Nothing's official process. Whether the Nothing bootloader supports custom AVB key enrollment needs to be validated during Phase 0 bring-up. If it does not, Exposé runs with an unlocked bootloader and relies on dm-verity (kernel → system partition) for integrity, accepting that the bootloader-to-kernel chain is not verified. This is the same posture as most custom Android distributions on non-Pixel hardware.

This creates two distinct device-security postures that the project should name explicitly rather than blur together:

- **Verified Exposé mode.** The target supports custom AVB key enrollment (or an equivalent user-controlled boot trust anchor). Exposé can then honestly promise bootloader-to-kernel verification for its own images.
- **Unlocked / integrity-only mode.** The target lacks a user-controllable boot trust anchor. Exposé still gets OTA payload verification, dm-verity at runtime, and A/B recovery behavior where the bootloader supports it, but it does **not** get Exposé-owned boot-chain verification on locked hardware.

These are both useful, but they are not the same security product. Device support and release messaging should state clearly which posture a target actually provides.

Exposé's OTA signing chain (LLP 0068) begins at the kernel; everything before the kernel is the SoC/OEM vendor's responsibility. The OTA root key, release key, and component keys all live in the verified system partition and are protected by dm-verity at runtime.

## Interactions with other LLPs

- **LLP 0009 (Signed Content-Addressed App Bundles):** The content-addressed package store lives under the `/store` namespace on the shared `userdata` filesystem. LLP 0009's deduplication and object model fit naturally on F2FS — each object is a file named by its content hash.
- **LLP 0067 (System-Wide Package Cache):** Builds on LLP 0009's content-addressed model to share common dependencies across apps. The immutable shared source objects live under `/store`.
- **LLP 0011 (Base System Selection):** The glibc + systemd decision is unaffected by this layout.
- **LLP 0012 (Hardware Security TEE):** Provides the root keys for fscrypt. Without a working TEE, encryption falls back to a software-only root (less secure but still meaningful).
- **LLP 0021 (Capability Broker):** File access is mediated by the broker for picker-first flows. The filesystem layout does not directly affect this, but the separation of `store` (shared) from `data` (per-app) simplifies the broker's access control logic.
- **LLP 0032 (Derived Artifact Cache):** Deterministic derived artifacts are keyed more narrowly than source package hashes and primarily live under `/store`. Wipeable transient scratch for derivation jobs lives on `/data` rather than in a separate cache partition.
- **LLP 0063 (Adaptive Driver Architecture):** Block device I/O goes through the kernel. The adaptive driver architecture applies to the block device driver the same way it applies to other subsystems: adaptive coalescing based on interaction mode, flash controller wake behavior tuned for mobile duty cycles. LLP 0063's eBPF objects live in `/lib/expose/bpf/` on the verified system image, so they are Tier 1 bytes updated via LLP 0068 rather than through `/store`.

## OTA update flow (A/B scheme)

The proposed OTA flow using A/B EROFS partitions:

1. **Check for update.** A system service checks a signed update manifest from the Exposé update server.
2. **Download.** Stream the update directly to the inactive system slot. The update payload is a new EROFS image (or a delta against the current image — dm-snapshot or the Android `update_engine` style).
3. **Verify.** Compute the dm-verity hash tree root and verify the signature.
4. **Stage the inactive slot's Tier 2 activation manifest.** The shared `/store` may already hold newly downloaded Exposé-managed Tier 2 component objects, but the inactive slot gets its own candidate activation manifest. The currently active slot's manifest is left untouched.
5. **Mark the inactive slot as "try next boot."** This is a tiny metadata write to the bootloader-visible boot control block. Atomic.
6. **Reboot.** The bootloader boots from the new slot.
7. **Boot success signal.** If the new system reaches the boot-success criteria defined in LLP 0068, mark the new slot as "confirmed." Otherwise, on next boot, the bootloader reverts to the previous slot and resumes using the previous slot's Tier 2 activation manifest too.
8. **Retain the inactive slot unchanged** until the next Tier 1 update overwrites it. Classical A/B reserves both slots up front; rollback availability does not create reclaimable user-data space.

Key properties:
- At no point is the device in a state where a power failure could brick it.
- Rollback is automatic on failure.
- The old system remains available until the new one is confirmed.

## Migration path and future work

### Migrating from a different layout

Initially, this layout is defined for new installs on the Nothing Phone (4a) Pro and Pixel 10 Pro XL. There is no existing Exposé deployment to migrate from. Users coming from stock Android wipe their device during installation — the partition layout is recreated from scratch.

### Migrating to a different layout later

If we later switch from classical A/B EROFS to Virtual A/B, the migration is non-trivial but does not require a user-data wipe: it involves changes to the update payload orchestration, dynamic partition metadata format, dm-snapshot lifecycle management, and bootloader cooperation with compressed snapshots. Both topologies use the same `super` container, so the underlying storage layout is compatible. If we later switch all the way to btrfs snapshots, existing users would need a full data migration. This is expensive but possible:

1. Back up user data (to cloud or local backup).
2. Repartition the device.
3. Restore user data.

Because this is expensive, we want to be confident about the initial choice. The A/B + EROFS default is intentionally conservative for exactly this reason.

### Watching for changes in the landscape

Filesystem development is ongoing. Specific things to watch:

- **bcachefs** maturity on ARM64 mobile. If it surpasses btrfs while remaining simpler, it could become the right answer.
- **F2FS compression** has been improving. If F2FS's compression becomes competitive with EROFS for read-heavy partitions, the system partition story simplifies (one filesystem everywhere).
- **EROFS write support** is a research topic. If EROFS gains limited write support (e.g., incremental updates to the compressed image without a full rewrite), the A/B scheme may become unnecessary.
- **Android's own direction.** Google is the biggest user of these update/storage schemes on mobile ARM64. Their direction on dynamic partitions and Virtual A/B is worth tracking closely.

## Open questions

1. **Exact slot sizes and writable-space policy.** The proposed system/vendor sizes are starting points. Measure the actual OS image size after Phase 1 bring-up and define the right `userdata` quota / reservation policy for `/store` versus `/data`.

2. **F2FS compression for `data`?** F2FS supports per-file compression. Enabling it by default for the data partition would save space at the cost of some CPU on reads. Is this worth the complexity?

3. **Block size alignment for EROFS vs. UFS/eMMC.** Storage controllers have their own block sizes. EROFS block size should be aligned to the hardware for best performance. Measure during bring-up.

4. **TRIM/discard policy.** The writable `userdata` filesystem needs periodic TRIM to let the FTL reclaim freed blocks. Mount option `discard` runs TRIM on every delete (simpler but more overhead); `fstrim` cron job runs batches (more efficient). Android uses the latter; Exposé should too.

5. **Per-user encryption.** Initially, Exposé is single-user. If we later support multiple user profiles, each profile needs its own fscrypt keys. Plan for this in the key management design now, even if we do not implement it until later.

6. **`.xpk` package contents vs. content-addressed objects.** LLP 0009 describes apps as a tree of content-addressed objects. When a user downloads an `.xpk` from a URL, those objects land under `/store`. Is there a distinction between "the `.xpk` file" and "the objects it contains"? Implementation detail, but needs to be clear in the installer.

7. **Virtual A/B and btrfs evaluation timeline.** When exactly do we compare classical A/B, Virtual A/B, and btrfs on the target devices? This RFC now commits to "Virtual A/B first, btrfs second," but the concrete milestone still needs to be assigned.

## References

- F2FS documentation: https://docs.kernel.org/filesystems/f2fs.html
- EROFS documentation: https://docs.kernel.org/filesystems/erofs.html
- btrfs documentation: https://btrfs.readthedocs.io/
- fscrypt: https://docs.kernel.org/filesystems/fscrypt.html
- dm-verity: https://docs.kernel.org/admin-guide/device-mapper/verity.html
- Android A/B system updates: https://source.android.com/docs/core/ota/ab
- Android Virtual A/B: https://source.android.com/docs/core/ota/virtual_ab
- Android boot and vendor boot partitions: https://source.android.com/docs/core/architecture/partitions
- Android file-based encryption: https://source.android.com/docs/security/features/encryption/file-based
- LLP 0009: Signed Content-Addressed App Bundles
- LLP 0011: Base System Selection
- LLP 0012: Hardware Security TEE
- LLP 0016: Key Decisions Log
- LLP 0021: Capability Broker and System Service Model
- LLP 0032: Derived Artifact Cache and AOT Preparation
- LLP 0063: Adaptive Driver Architecture
- LLP 0067: System-Wide Package Cache
