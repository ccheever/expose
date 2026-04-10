# LLP 0068: OTA System Updates

**Type:** RFC
**Status:** Draft
**Systems:** OS, Security, Distribution, Boot, Storage
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-09
**Revised:** 2026-04-10 (trust-chain, slot-scoped Tier 2 activation, and hardware-mode refinements incorporated)
**Related:** LLP 0002, LLP 0004, LLP 0009, LLP 0012, LLP 0020, LLP 0032, LLP 0040, LLP 0063, LLP 0066, LLP 0067

## Summary

This RFC proposes Exposé's OTA system update mechanism. The design is intentionally conservative:

1. **A/B EROFS system partitions** (per LLP 0066) as the transport for the core OS. Two slots, bootloader-managed rollback, atomic commit on boot success.
2. **Delta payloads** for minimizing download size. The update server knows which version the user is on and sends only the bytes that differ.
3. **Signed and verified at every step, with separate trust chains.** OTA payload verification, boot-time AVB / `vbmeta` verification, and runtime Tier 2 component verification are distinct mechanisms and are kept separate in the design.
4. **Component updates via the content-addressed store.** Many "OS" things are actually in the shared package store (LLP 0067): Hermes, Chromium, the Expo SDK, system apps, fonts, ICU data, and potentially some Exposé-owned shared bundles. The object store is shared across the device, but activation is pinned by **slot-scoped component manifests** so A/B rollback remains honest.
5. **User agency by default, within honest hardware limits.** Exposé does not use server-side signing windows or forced-upgrade policy. Where the boot chain allows it, users can install older signed versions; where secure rollback counters on locked devices block that, the OS says so plainly and routes broader downgrades through explicit recovery / unlocked expert flows instead of pretending the limit does not exist.
6. **Verified mode and unlocked / integrity-only mode are distinct support tiers.** Devices with user-controllable AVB trust anchors can offer full Exposé-owned verified boot. Devices without that support can still use payload signatures, dm-verity, and, where the vendor bootloader supports it, A/B recovery, but they are a different security product and must be labeled as such.
7. **Bootloader-level rollback protection.** The bootloader tracks boot success over N attempts; failures automatically revert to the previous slot. This is the failsafe against a bad update.
8. **A rollback-safe data migration contract.** A/B only rolls back system/vendor bytes, not `/data`, so routine OTA updates are constrained to backward-compatible migrations while the previous slot remains the rollback target.
9. **Security patches are a separate channel with faster cadence** than feature updates. Critical security fixes can ship as component updates without a full OS update in most cases.

Classical A/B is the v1 Tier 1 mechanism. **Virtual A/B** and filesystem-native snapshots (btrfs or similar) remain tracked alternatives per LLP 0066. The design explicitly plans for a future migration if either evaluation proves favorable.

## Motivation

OTA system updates are one of the highest-stakes pieces of code in any operating system. They have three properties that are unusual for system software:

1. **A failure can brick the device.** Unlike an app crash, an update failure can leave the phone unbootable, unrecoverable without physical intervention, or worse — in a state where the user has lost their data.
2. **They are invisible when they work.** Users only notice updates when they break. Success looks like nothing; failure looks catastrophic.
3. **They are a prime attack surface.** An attacker who can subvert the update mechanism can ship themselves root on every Exposé device. Every mobile OS treats OTA security as P0.

Exposé therefore needs an update mechanism that is:

- **Mechanically reliable.** Can survive power loss, network interruption, corruption, and broken updates without bricking.
- **Rollback-capable.** A bad update can always be reverted, automatically or by the user.
- **Cryptographically verified.** Only updates signed by Exposé's authority can be installed. Signatures are verified at install and at every boot.
- **Honest to users.** No silent installs, no forced reboots, no dark patterns. Users are told what is happening.
- **Flexible enough to ship security fixes fast.** Critical CVEs should not wait for the next feature release.
- **Respectful of user agency.** Users can stay on older versions if they choose, roll back when they need to, and understand the tradeoffs.

The design has to thread all of these at once. That is why the RFC is conservative — we do not get to learn from "oh well, we messed up the update mechanism, let's try again next quarter" because a bad update can brick every device in the field.

## Design

### The two-tier update model

Exposé has two distinct categories of things that get updated, and they need different mechanisms:

**Tier 1: The core OS (system partition)**
- Kernel, initramfs, init system
- Core system services (compositor base, low-level drivers, Binder, systemd)
- Drivers, firmware loaders, and LLP 0063's eBPF objects under `/lib/expose/bpf/`
- Base libraries: glibc, Mesa, libcamera, etc.
- The minimal rootfs needed to boot and reach a working state

This lives in the EROFS system partitions (A/B slots per LLP 0066). Updates are image-level, atomic, and require a reboot.

**Tier 2: Everything else (package store)**
- Hermes runtime
- Chromium (huge component, benefits hugely from independent updates)
- Expo SDK modules
- System apps (Settings, Phone, Messages, Camera, Photos, etc.)
- Some system services that do not need to run before the store is mounted
- Exposé-owned shared base bundles from LLP 0067
- Fonts, ICU data

These live under the `/store` namespace on the shared writable pool as content-addressed objects (LLP 0009, LLP 0067). Updates are incremental, can happen without reboot, and use the existing content-addressed machinery.

This yields an important boundary that the rest of this RFC relies on:

- **Object storage is global.** `/store` is one deduplicated object pool shared by the whole device.
- **Activation is slot-scoped.** Each Tier 1 slot has a small **component activation manifest** in Device Encrypted system state that says which Exposé-managed Tier 2 component hashes that slot should load.

In other words, downloading a Tier 2 object does **not** make it globally active. A/B rollback switches both the Tier 1 slot and that slot's activation manifest together.

**The key architectural decision is: how much do we push into Tier 2?**

Aggressively pushing things into Tier 2 is a win because:
- Updates are smaller (only the changed component, not the whole OS image)
- Updates can ship faster (no alignment to OS release cadence)
- Reboot is not needed for most changes
- Critical security fixes can ship immediately for any component in Tier 2
- Users can roll back eligible individual components, not just whole OS versions

The cost is that Tier 2 components must be designed to update at runtime without breaking running processes. This is straightforward for stateless components (static libraries, data files) and harder for running services (you cannot upgrade the compositor without restarting it).

**Recommendation:** Everything that can be in Tier 2 should be. The system partition should contain only what is strictly needed to boot to a usable state where the store is mounted and Tier 2 components can run. Specifically:

- ✅ Tier 2: Hermes, Chromium, Expo SDK, system apps, WebKit fallback, media codecs (where safe), font files, ICU data, most system services that are not needed at early boot
- ⚠ Tier 2 if we can design for live update: compositor, Binder userspace, audio service
- 🚫 Tier 1 only: kernel, initramfs, init, drivers, low-level libraries (glibc, Mesa), udev rules, early-boot services

The boundary is negotiable and should be re-evaluated periodically. Over time, more things should migrate from Tier 1 to Tier 2 as we build the infrastructure to update them live.

### Tier 1 update topologies: classical A/B, Virtual A/B, and snapshots

LLP 0066 now makes the design space explicit:

| Topology | Status in Exposé | Why |
|----------|------------------|-----|
| **Classical A/B logical partitions** | **v1 choice** | Simplest bring-up and clearest rollback semantics |
| **Virtual A/B** | Explicit near-term evaluation path | Preserves Android-style tooling while reducing slot-space overhead |
| **Filesystem-native snapshots (btrfs)** | Longer-horizon alternative | Potentially elegant, but the biggest departure from Android norms |

This RFC therefore treats "A/B versus btrfs" as incomplete. The real sequence is:

1. Ship v1 on classical A/B.
2. Evaluate Virtual A/B on the target devices.
3. Revisit btrfs only if Virtual A/B still leaves unacceptable constraints.

### Tier 2 object storage vs. slot-scoped activation

The design uses a shared `/store`, but it does **not** use a single global "current version" pointer for Exposé-managed Tier 2 system components. Instead:

- Slot `A` has its own component activation manifest.
- Slot `B` has its own component activation manifest.
- The running system loads Tier 2 system components according to the manifest for the currently booted slot.
- A staged Tier 1 update may also stage a different Tier 2 manifest for the target slot without rewriting the old slot's manifest.

This is what makes the shared store compatible with A/B rollback. If the new slot fails boot-success and the bootloader returns to the previous slot, the previous slot also returns to its previous Tier 2 component set. Newly downloaded objects may remain present in `/store`, but they are inert until some slot activation manifest references them.

### Tier 1: A/B EROFS update flow

This is the classic Android A/B mechanism, adapted for Exposé. LLP 0066 establishes the partition layout:

```
system_a    EROFS + dm-verity, ~3 GB
system_b    EROFS + dm-verity, ~3 GB
vendor_a    EROFS + dm-verity, ~500 MB
vendor_b    EROFS + dm-verity, ~500 MB
```

**The full update flow:**

1. **Check for update.** The update service polls a signed update manifest from the configured Exposé update endpoints periodically (once per day by default, user-configurable). The manifest lists available versions and their metadata.

2. **Eligibility and user consent.** If a new version is available, the service evaluates the user's auto-update policy and either downloads silently (Wi-Fi + charging + user opted in) or surfaces a notification ("Update available — review and install").

3. **Determine target version and payload.** The client tells the server its current version. The server returns a delta payload (see "Update format" below) that transforms the current system slot into the target version. For a fresh device that has never updated, or if delta generation failed, the server returns a full image.

4. **Download payload.** The delta is streamed to a temporary file on the `data` partition. Interrupted downloads can resume. The download is rate-limited to respect metered networks (LLP 0040).

5. **Verify signature.** Before touching the inactive slot, the payload's signature is verified against Exposé's OTA public key from the currently running, already-verified OS image. Boot-time acceptance of the resulting slot remains governed by the separate AVB trust chain below. If verification fails, the payload is discarded.

6. **Apply to inactive slot.** The updater reads the delta and writes the new EROFS image to the inactive system slot (and vendor slot, if included). Writes use direct I/O to avoid polluting the page cache. The currently-running slot is completely untouched.

7. **Verify the written image.** After writing, the updater computes the dm-verity hash tree of the new slot and compares it against the signed manifest. If the hashes do not match, the write failed or the payload is corrupt; discard and try again.

8. **Stage the target slot's Tier 2 activation manifest.** If the release also updates Exposé-managed Tier 2 system components, the updater writes the candidate component activation manifest for the inactive slot into Device Encrypted system state. The currently active slot's manifest is left untouched.

9. **Set "try next boot" flag.** The updater writes a tiny metadata entry to the bootloader's boot control block: "on next boot, try the inactive slot." This is atomic — a power failure either before or after the write leaves the system in a known state.

10. **Notify user and reboot.** The user sees "Update ready. Install now / Tonight at 3 AM / Remind me later." On confirmation (or at the scheduled time), the device reboots.

11. **Boot from new slot.** The bootloader reads the boot control block, sees the "try next boot" flag, and boots from the new slot. As it boots, it decrements a "attempts remaining" counter in the boot control block.

12. **Boot success detection.** After the system reaches a defined "boot success" state, the update service signals the bootloader: "this slot is good. Commit." The v1 definition is: boot-complete services healthy, compositor running, home screen shown, no critical-service crash loop, and either (a) an actual user interaction after the updated slot reached the home screen, or (b) 10 minutes of stable idle after that point with watchdog pings still succeeding. This keeps the device in trial mode if it crashes early, but avoids waiting forever when the user updates and then sets the phone down.

13. **Commit.** The bootloader marks the new slot as the permanent active slot and the old slot as inactive. The old slot remains available as the one-step rollback target until a later Tier 1 update overwrites it. Classical A/B reserves both slots up front; this is rollback availability, not reclaimable free space.

14. **If boot fails.** If the new slot fails to reach the "boot success" state for N consecutive attempts (default: 3), the bootloader automatically reverts to the previous slot. Because the previous slot's Tier 2 activation manifest was never rewritten, rollback restores both Tier 1 and the previous Tier 2 component set together. The user sees a notification: "Update failed. Reverted to previous version. Please report this." The failed payload is retained for diagnosis.

### Update format: delta payloads

A full 3-4 GB OS image download per update is painful, especially on cellular. Delta payloads minimize the download size by shipping only the bytes that differ between the current and target versions.

**Delta generation:**

The update server pre-computes delta payloads for common version-pair transitions (current release → next release, current release → next security patch, etc.). For less common transitions (an old device that missed several updates), the server can compute deltas on-demand, fall back to a full image, or stage multiple sequential deltas.

Delta format options:

- **Binary diff (bsdiff / xdelta).** Operates on the compressed EROFS image bytes. Simple, efficient, well-understood. Android's early A/B implementation used bsdiff.
- **Block-level diff.** Operates on the uncompressed filesystem blocks. More efficient for small changes to large files. Android's current A/B implementation uses this (the `update_engine` payload format).
- **Content-addressed object diff.** For Tier 2 updates (package store), the difference is just "these new objects, these old objects to garbage-collect." No binary diff needed — the object model already provides the minimum delta.

**Recommendation:** Adapt Android's `update_engine` payload format for Tier 1 (mature, well-tested, minimizes size). Use content-addressed deltas for Tier 2 (no need to reinvent; LLP 0009's object model already provides this).

**Payload envelope:**

Every payload, delta or full, is wrapped in a signed envelope:

```
┌────────────────────────────────────────┐
│  Signature block                        │
│  - Signature algorithm: Ed25519         │
│  - Signature over all following fields  │
│  - Signer key ID                        │
├────────────────────────────────────────┤
│  Manifest                               │
│  - Source version (for deltas)          │
│  - Target version                        │
│  - Target dm-verity root hash           │
│  - Target filesystem size               │
│  - Payload hash (SHA-256)               │
│  - Security patch level                 │
│  - Timestamp                             │
│  - Changelog summary                    │
│  - Required minimum source version      │
├────────────────────────────────────────┤
│  Payload                                │
│  - Delta operations or full image       │
└────────────────────────────────────────┘
```

Signature verification happens before any writes to flash. The client never trusts any byte of the payload until the signature is verified. The signature covers the manifest, the payload, and the binding between them — an attacker cannot swap the payload of one update with the signature of another.

`Source version` and `Required minimum source version` are intentionally different fields:

- **Source version** is the exact build the delta was produced against.
- **Required minimum source version** is a lower bound on what the client may already be running for the payload to remain valid. In the common case of a simple exact-version delta, these are the same. They differ only when a payload is explicitly constructed to accept a family of nearby source builds that share the same rollback-safe migration and block-map assumptions.

If the client's current version is older than the required minimum, the payload must not apply; the server instead needs to chain another delta or serve a full image.

### Update distribution and federation

Exposé should not treat "one project-owned update server" as the whole design. The authoritative object is the **signed manifest plus hash-verified payload**, not the origin that delivered it.

The design answer is:

- Exposé publishes signed update manifests.
- Payloads and Tier 2 objects may be served from Exposé infrastructure, mirrors, or arbitrary CDNs.
- The manifest may list multiple candidate URLs for the same payload.
- Clients trust only the signature and digest, not the transport origin.

This makes the distribution layer federatable by default. A project outage, mirror outage, or CDN migration should not invalidate the update model so long as the signed manifest and payload hashes remain available.

### Tier 2: Component updates via the content-addressed store

Tier 2 updates use LLP 0009's content-addressed object model, extended with cross-app sharing per LLP 0067. The flow is different from Tier 1 because there is no separate Tier 2 partition slot and most updates do not require a reboot, even though activation is still scoped to the currently booted Tier 1 slot.

**The flow:**

1. **Check for update.** Same update manifest as Tier 1. The manifest lists Tier 2 components and their current hashes.
2. **Download.** For components that are newer than the local version, download the new object tree. The content-addressed store deduplicates — objects we already have are not re-downloaded.
3. **Verify signatures.** Each Tier 2 **system component** is signed by Exposé (or another explicitly trusted platform publisher). Signatures are verified before the objects are made visible to applications. Canonical boundary statement: **Exposé-signed Tier 2 components are part of the platform update trust model here; third-party app blobs in `/store` are not.** Ordinary third-party app updates continue to use LLP 0009's app-signing model and LLP 0067's shared-blob rules, not the OTA root of trust.
4. **Install to store.** New objects are written under `/store`. Old objects remain until GC reclaims them.
5. **Update the relevant slot activation manifest.** If the component is compatible with the currently running Tier 1 slot, the update service rewrites the current slot's activation manifest to point at the new hash. If the component depends on a newer Tier 1 release, the service may download the objects now but stage the new hash only in the target slot's candidate activation manifest.
6. **Activate according to component type.** For stateless components (static libraries, fonts, data files), the new version becomes available to any process in that slot that opens it fresh. Processes that already had the old version mapped continue using the old version until they restart or reopen it.
7. **Restart required for stateful components.** For live services (system apps, the compositor if it were a Tier 2 component), activation requires restarting the process. The update service schedules this at an opportune time (next launch, next device idle). This means "Tier 2 activates quickly" but not "every already-running process is instantly fixed."
8. **No reboot required for standalone Tier 2 updates.** The kernel does not restart. Other services do not restart. Only the specific component being updated. If the new component is staged only for a not-yet-booted Tier 1 slot, then it activates when that slot boots.
9. **GC keeps every rollback root alive.** Objects referenced by installed app manifests, the active slot activation manifest, the inactive slot rollback manifest, or an in-progress staged manifest are not reclaimable.

**Example: Chromium security update**

Chromium is huge (several hundred MB) and frequently needs security updates. With A/B system partition updates, a Chromium security fix would require:
- Building a new system image
- Generating a delta
- Notifying all users
- Downloading
- Reboot

That is the Android model and it is slow (sometimes weeks between upstream fix and user device). With Tier 2 updates:
- Chromium is a content-addressed component in the store
- The update manifest lists a new Chromium version
- If the new Chromium build is compatible with the current Tier 1 slot, the update service rewrites the current slot's activation manifest and users see a notification the next time they launch the browser: "Chromium updated"
- If the new Chromium build depends on a newer Tier 1 graphics stack, the objects may be fetched immediately but activation is staged only for the target slot until that system update lands
- Already-running browser or WebView host processes keep the old version until restart
- Old version is garbage-collected after a retention period

No reboot, no system update, hours from fix to delivery instead of weeks. Time-to-fix is still bounded by the longest-lived process using the old component, but that is materially better than waiting for a full Tier 1 reboot cycle. This is the payoff of pushing as much as possible into Tier 2.

### Data migration contract

This is the most important constraint that falls out of using classical A/B:

**A/B rollback reverts system/vendor bytes, not `/data`.**

That means Exposé cannot promise "rollback always works" unless the data model cooperates. The contract for routine OTA updates is therefore:

1. **Before slot commit, only rollback-safe migrations may run.** These are additive or backward-compatible migrations that leave the previous slot able to read the resulting data.
2. **Destructive or forward-only migrations are not part of ordinary OTA in v1.** If a migration would make `/data` unreadable by the previous slot, it needs a separate backup/restore mechanism or a future snapshot-capable design.
3. **Settings and app/system schemas must be dual-readable across one rollback boundary.** New fields may be added; old fields may not be destructively rewritten before the old slot ceases to be the rollback target.
4. **Derived artifacts are not part of the compatibility contract.** They are disposable caches and may be deleted/rebuilt on either side of the rollback boundary.

The practical consequence is that Exposé's OTA system is conservative by design: if a schema change cannot be made rollback-safe, it should not ship in the normal Tier 1 update path until a stronger data checkpoint mechanism exists.

Slot-scoped Tier 2 activation manifests are part of this rollback boundary too: a trial boot may read a different manifest for the new slot, but it must not rewrite the previous slot's manifest before boot success commit.

### Signing and verification

This is the most security-critical part of the entire OS and deserves detailed treatment.

**Separate trust chains:**

This RFC needs three distinct chains of trust, and they must not be conflated:

1. **Boot-time AVB / vbmeta trust chain.** The bootloader and secure hardware verify `boot`, `init_boot`, `vendor_boot`, `vbmeta`, and the dm-verity-protected system/vendor images before the new slot ever runs. The trust anchor for this chain lives in bootloader / secure-hardware state (or in a user-provisioned custom-key mechanism on devices that support one), not in the system partition being verified.
2. **OTA payload trust chain.** The running update service verifies the downloaded payload before writing the inactive slot. The public keys for this chain can live in the currently active, already-verified OS image because the updater is ordinary runtime code, not first-boot code.
3. **Tier 2 component trust chain.** The component loader verifies Exposé-signed Tier 2 component manifests and objects before activation. This is a runtime trust chain like the OTA payload chain, not a bootloader trust chain.

The important consequence is: **the bootloader cannot depend on keys or revocation lists stored only inside the system partition it is about to verify.** Runtime-managed trust metadata governs what the updater and component loader accept, not what the bootloader accepts at first boot.

Practical device story:

- The chain starts in the SoC secure boot ROM, then the vendor bootloader, then AVB / `vbmeta`, and only then the kernel and dm-verity-protected slot contents.
- On locked devices, everything before the kernel is the OEM / SoC vendor's trust chain, not something Exposé can retrofit in userspace.
- On Pixel-class devices, advanced users can switch the AVB trust anchor by unlocking the bootloader and provisioning a custom AVB key (for example via `fastboot flash avb_custom_key`).
- On Nothing / Qualcomm-class devices, equivalent custom-key support depends on what the vendor bootloader and fastboot implementation actually expose. Exposé must characterize that during bring-up rather than assume it exists.

This yields two distinct operating modes that the product and documentation must keep separate:

- **Verified Exposé mode.** The device supports a user-controlled AVB trust anchor for Exposé. In this mode, Exposé can promise that boot-time verification of its own images is anchored before the kernel starts.
- **Unlocked / integrity-only mode.** The device lacks that trust anchor. Exposé still gets payload signature verification, dm-verity, and whatever A/B retry behavior the vendor bootloader exposes, but the boot chain before the kernel remains OEM- or unlock-state-defined rather than Exposé-owned.

Rollback and downgrade UX should surface this distinction plainly. "Verified rollback to a previously trusted Exposé slot" and "best-effort rollback on an unlocked device" are not equivalent guarantees.

**Keys:**

Exposé has a small number of signing keys, each with a specific role:

1. **AVB boot key / custom-key authority.** Verifies boot images and `vbmeta` at boot. This anchor lives in bootloader or secure-hardware state, or in a user-provisioned custom-key slot on devices that support it. It is not a normal runtime-managed key.
2. **OTA root key.** The ultimate authority for OTA payload signing policy. Used to sign delegation records, not ordinary release payloads. Kept offline in a hardware security module. Compromise of this key would be catastrophic; rotation procedures must exist.
3. **OTA release key.** Signs ordinary Tier 1 release payloads. Delegated authority from the OTA root key, rotated regularly (e.g., yearly). Compromise is serious but recoverable via the OTA root key.
4. **Security patch key.** Signs Tier 1 security-only patches. Separate from the release key so the release key's loss does not affect security patch availability.
5. **Component signing keys.** One per major Tier 2 component (Chromium, Hermes, Expo SDK, system apps). Delegated by the OTA root or release authority and used only by the runtime component loader, not the bootloader.
6. **Recovery / archival signing key.** Used only for explicit recovery scenarios and signed historical images that Exposé still chooses to distribute. Kept offline in cold storage.

The AVB boot key (or custom-key slot) lives outside the OS image. The OTA and Tier 2 public keys ship in the active verified OS image and are used by the updater and runtime loaders.

The recovery / archival key is intentionally narrow. It signs full recovery images or historical restore images used in explicit factory-reset, offline reflash, or "return this device to a known clean baseline" flows. It is not part of the ordinary OTA cadence and should require an explicit recovery UI or expert path, not a background update.

**Verification points:**

An OS update is verified at multiple points:

1. **Download time.** Signature on the payload envelope is verified before any writes to flash.
2. **Write time.** The dm-verity hash tree is computed from the written image and verified against the signed manifest. This catches write corruption and tampered payloads.
3. **Boot time.** The bootloader verifies the new slot's boot images / `vbmeta` using the AVB trust anchor and rollback metadata that exist outside the slot itself. The kernel then verifies the dm-verity hash tree root before mounting the system partition.
4. **Continuous runtime.** dm-verity verifies every block of the system partition as it is read. An attacker who somehow modifies the underlying block device after boot triggers an integrity failure and kernel panic.
5. **Component activation.** Tier 2 component signatures are verified before the component is loaded into any process.

This is multiple layers of defense. An attacker must subvert every one of them to successfully install or run a tampered OS image.

**Key rotation and revocation:**

Key rotation procedures must be designed in from the start, because compromise does happen and "we don't know how to rotate" is a catastrophic failure mode.

- **Release key rotation:** yearly by default, or immediately on suspected compromise. The new release key is delegated by the OTA root key. Old payloads continue to verify against the old release key until they are retired.
- **Runtime revocation:** Compromised OTA or component keys are added to signed trust metadata distributed through normal updates. The updater and component loader honor this metadata when deciding what new payloads or components to accept.
- **Boot-time revocation / rotation:** AVB boot-key rotation is a separate, device-specific problem. If the target device supports updateable boot trust metadata or user-provisioned custom keys, Exposé should use that mechanism. If it does not, locked-device boot trust is bounded by what the vendor bootloader exposes and cannot be retrofitted purely by shipping a revocation list inside `/system`.
- **Trust root rotation:** The OTA root key itself can be rotated, but this is a very rare event that requires a carefully managed migration. A new root key is installed via a signed update that itself is signed by the old root. After a grace period, the old root is retired.

### Why we do NOT use SHSH-style signing windows

iOS famously prevents users from downgrading to older OS versions via a server-side signing challenge: the device asks Apple's server "is this version still being signed for me?" and Apple refuses to sign old versions after a short window. See the discussion in LLP 0066 and related material.

Exposé explicitly does not do this.

Reasons:

1. **User agency.** LLP 0004's "your device, your rules" principle is incompatible with Apple's policy that users cannot install old versions of the OS on their own devices.
2. **Open source and offline installs.** Exposé can be installed from a downloaded image without network access to an Exposé-controlled server. A signing-window mechanism would either have to be bypassed by this (making it toothless) or block offline installs (making the OS hostile to its own users).
3. **We are not fighting jailbreaks.** Apple's primary interest in SHSH was preventing users from downgrading to jailbreakable versions. Exposé has no equivalent concern.
4. **We support rollback as a feature.** Users who installed a buggy new version should be able to go back. iOS users cannot; Exposé users can.

What we *do* have:

- **Cryptographic verification.** Any OS image that tries to install must be signed by a trusted key. Unsigned or untrusted images require an explicit recovery / unlocked-bootloader / expert-override path supported by the device. Ordinary developer mode (LLP 0045) does not by itself unlock the boot chain or disable verified boot.
- **Warnings on old versions.** If a user tries to install a version with known security vulnerabilities, the installer warns prominently: "This version has known security issues that were fixed in version X.Y.Z. Install anyway?" The warning is honest about the risk, but the user can proceed.
- **Revocation of compromised keys.** If an OTA or Tier 2 component signing key is compromised, new payloads or components signed with that key are rejected regardless of how they reach the device. Boot-time AVB trust follows the separate boot-key rules above.

This combination gives us the security benefits of signed updates without Apple's user-hostile policies.

### Update triggering and install policy

When do updates actually happen? The design respects user agency (no surprises) while making sensible defaults easy.

**Default policy (after first-run setup):**

- **Check for updates:** once per day, over any connection
- **Download updates:** automatically, but only over Wi-Fi and only while charging
- **Install updates:** user-initiated by default. When an update is downloaded and ready, the user sees a notification and can choose "Install now," "Tonight at 3 AM," or "Remind me later."
- **Critical security updates:** same flow by default, but the user sees a stronger prompt ("Security update available — install now?") and the default action is "install" rather than "remind me later."

**User configuration:**

Every behavior is overrideable in Settings:

- Auto-download: off / Wi-Fi only (default) / any connection
- Auto-install: off (default) / security updates only / all updates
- Update channel: stable (default) / beta / nightly / security-only
- Check frequency: daily (default) / hourly / weekly / manual
- Install time window: tonight at 3 AM by default, configurable

**Scheduled installs:**

When the user picks "Tonight at 3 AM," the system wakes from suspend at the scheduled time, installs the update, and reboots. This is how iOS does silent overnight installs. On Exposé it is opt-in.

**What we do not do:**

- **No mandatory installs.** Users can defer updates indefinitely. The system will keep reminding them (with escalating urgency for security updates) but will not force an install.
- **No silent reboots during the day.** A reboot happens only when the user has consented to it or scheduled it. A user in the middle of a phone call is not going to have their phone restart.
- **No dark patterns in the update UI.** "Remind me later" is a first-class choice, not a three-tap hidden option. "Cancel" is available. Time estimates are honest.

### Rollback

Automatic rollback, user-initiated rollback, and version pinning are all supported.

**Automatic rollback (bootloader-level):**

This is the A/B scheme's native failsafe. If a new slot fails to boot successfully N times (default: 3), the bootloader reverts to the previous slot. The user sees a notification. The failed payload is retained for diagnosis.

This guarantee is only honest because of the data migration contract above: before commit, the update path is restricted to rollback-safe `/data` changes.

It is also only honest if the target device's rollback-index behavior preserves the bootloader's own A/B fallback path until boot success is committed. Exposé therefore has to validate per target device when rollback counters advance and ensure the ordinary failure-revert path is not accidentally burned before the new slot is accepted.

**User-initiated rollback:**

Until the next Tier 1 update overwrites the inactive slot, the previous slot remains the one-step local rollback target, subject to the device's AVB rollback-index semantics. Users can roll back via Settings → System → Advanced → Rollback to previous version. The flow:

1. User confirms the rollback.
2. Bootloader flag is set to boot from the previous slot.
3. Reboot.
4. The previous slot is now active, the current slot is now inactive, and the previous slot's Tier 2 activation manifest becomes current again automatically.
5. The just-abandoned slot becomes the inactive slot, so a second rollback is technically possible but intentionally not something the product should encourage.

Classical A/B does **not** reclaim user-visible free space by "expiring" rollback. The previous slot simply stops being the local rollback target once a newer Tier 1 update overwrites it. After that point, the user can no longer roll back to that specific version through the local slot mechanism, but can:

- Download an old version from the Exposé update server (if still hosted) and install it as a "downgrade" if the device's rollback policy still permits it, or through an explicit expert / recovery flow if it does not
- Restore from a backup that was taken on the old version

**Version pinning:**

A user can pin their current version: "do not update past this version." This is useful for:

- Users who need stability (e.g., the phone is used for a specific workflow that broke on the new version)
- Developers testing against a specific version
- Users who want to wait for community feedback on a new release before updating

Pinning is a first-class setting, not a hidden developer option.

**Rollback beyond the locally retained previous slot:**

Broader downgrade is bounded by hardware reality:

- On **locked devices**, secure rollback counters may make some older signed images unbootable once the device has advanced past their rollback index. Exposé must say this plainly in the UI rather than promising "any signed version" unconditionally.
- On devices / flows that support it, broader downgrade can still happen through **recovery, unlocked-bootloader, or user-provisioned custom-key expert paths**. That is the right place for "I understand the risk, install this older image anyway," not ordinary developer mode.

### Component updates via the package store (Tier 2 mechanics)

The mechanics of Tier 2 are mostly already specified by LLP 0067 (shared package cache). This section clarifies how they integrate with the OTA mechanism.

**Same update service, different transport:**

Tier 1 and Tier 2 updates are managed by the same update service on the device. The user sees one "Updates" section in Settings that lists both system updates and component updates. They are downloaded, verified, and installed through a unified pipeline, but use different mechanisms underneath:

- Tier 1 → delta payload → A/B slot write → reboot
- Tier 2 → content-addressed objects → store write → slot-manifest update → activation

LLP 0067's app-level shared dependency blobs participate in the same content-addressed store, but they are still governed by signed app manifests. This OTA RFC is about Exposé-managed system components, not about inventing a second independent trust model for third-party libraries.

**Component dependency model:**

Tier 2 components can depend on Tier 1 versions. A new Chromium version might require kernel 6.12+ or a specific graphics driver. The component's manifest declares this dependency. If the device is on an older system version, the update service may still fetch the new objects, but activation is deferred to the next compatible slot manifest until the system update lands. The existing version of the component continues running normally in the meantime. Users see a notification: "Chromium update available after next system update."

This means Tier 2 updates are not always strictly independent of Tier 1, but they are as independent as possible. Most Tier 2 updates have no Tier 1 dependency and ship immediately.

**Tier 2 rollback contract:**

Tier 2 rollback is not one monolithic promise. It depends on whether the component is stateless or carries persistent state:

- **Stateless components** (fonts, ICU data, many shared runtimes, read-only libraries) are freely rollbackable by repointing the current slot's activation manifest to the previous content hash.
- **Stateful components** (system apps or services with on-disk schemas, indexes, or caches) may only advertise rollback if their state remains dual-readable across one component rollback boundary or if they ship an explicit snapshot / restore plan.
- If a Tier 2 component cannot meet that contract, the update UI must mark it as **forward-only on the local device**. The component may still update live, but immediate rollback is not promised.

This is the Tier 2 analog of the Tier 1 `/data` migration contract: rollback is only honest when the data model cooperates.

**Rolling back a component:**

Tier 2 components that satisfy the rollback contract above can be rolled back independently of Tier 1 by repointing the current slot's activation manifest to the previous content-addressed hash. If a new Hermes runtime build has a regression, the user (or the automated regression detector) can roll back just that component. That rollback is still **global for every consumer of that shared component in that slot's component set**: every app using that Hermes build sees the change, even though each app still runs its own Hermes instance. If a component is marked forward-only, the remediation path is "update to a fixed newer version" rather than "roll back immediately."

### Security patch channel

Security patches ship on a separate, faster channel than feature updates.

**Why separate:**

- Users who defer feature updates should still get security patches.
- Security patches have a different review and testing burden — targeted fixes, minimal scope, fast turnaround.
- The same update infrastructure supports both, but the policies differ.

**How it works:**

- The update manifest distinguishes "feature updates" from "security updates" via a flag on each payload.
- Users can subscribe to the "security updates only" channel, which installs only security payloads and skips feature changes.
- Security updates have a different default notification behavior — more prominent, more frequent reminders, shorter defer window.
- Security patches can be Tier 1 or Tier 2. Most will be Tier 2 for faster delivery; kernel and driver patches remain Tier 1.

**Android's Security Patch Level model:**

Exposé adopts a similar monthly security bulletin model. Each month, the Exposé security team publishes a security bulletin listing CVEs patched and affected components. Users can see their current security patch level in Settings and understand when it was last updated.

But the SPL-style aggregate should not be the only user-visible metric. Settings and the bulletin should also expose per-component security state: affected component, fix version, and fix date for major Exposé-managed Tier 1 and Tier 2 components. The SPL is parity with Android norms; the per-component view is the honest operational picture.

### Bandwidth and power policy

Downloading 3-4 GB of OS image (or even a 500 MB delta) over cellular is rude. Exposé respects metered networks, user data budgets, and battery state.

**Download rules (default):**

- Wi-Fi + charging: download at full speed
- Wi-Fi + not charging: download at reduced speed
- Cellular + unmetered: download at reduced speed (if the user has allowed cellular updates)
- Cellular + metered (default): do not download
- Low battery: do not download (wait until charging)
- User-specified do-not-disturb window: do not download

These rules are overridable in Settings. The LLP 0040 network service provides the metering and connection information.

**Install rules:**

- Install is not allowed below 20% battery unless the user explicitly confirms
- Install is not allowed during an active phone call
- Install is not allowed while an emergency feature is active (location sharing during an emergency, etc.)
- Install during scheduled overnight window requires charging

### First boot after update

The first boot after an OS update has several responsibilities:

1. **Verify the new system.** dm-verity runs; integrity check on every block read. If this fails, boot aborts and rollback triggers.
2. **Run only rollback-safe schema migrations before commit.** The `data` partition may contain user data in formats that the new OS needs to migrate, but pre-commit migrations must remain readable by the previous slot.
3. **Load the trial slot's component activation manifest.** The booted slot sees only the Exposé-managed Tier 2 component set staged for that slot; the old slot's manifest remains untouched until commit.
4. **Rebuild derived artifact cache if needed.** If the kernel, Hermes version, or graphics stack changed, some cached artifacts (compiled shaders, Hermes bytecode) become invalid. The derived artifact service (LLP 0032) rebuilds them from immutable source objects.
5. **Update system state in a backward-compatible way.** New settings fields may be added; destructive rewrites are deferred until they are no longer on the rollback path.
6. **Signal boot success to the bootloader.** Once the user successfully interacts with the new system, the update service signals the bootloader to commit the new slot as permanent.
7. **Show a "what's new" notification.** Non-intrusive, user-configurable. Tap to see the changelog.
8. **Defer any non-rollback-safe cleanup.** Compaction or irreversible schema cleanup must wait until the old slot is no longer the active rollback target, or until an explicit backup/restore mechanism exists.

If first boot fails (dm-verity error, rollback-safe migration failure, repeated crashes), automatic rollback kicks in. The user sees a prominent "update failed" notification and a prompt to report the failure.

### What is explicitly out of scope

Exposé's OTA mechanism does not update:

- **Bootloader.** Signed by the SoC vendor (Qualcomm, Google). Updating the bootloader requires vendor tools and is not something a user-facing OS update should do.
- **Modem firmware.** Signed by the SoC/modem vendor. Updates require vendor tooling. We document which modem firmware version the device ships with and note that Exposé does not update it.
- **TEE firmware.** Signed by the SoC vendor. Security-critical but outside our authority.
- **GPU firmware.** Loaded from the vendor partition by Mesa. The firmware files themselves can be updated by shipping new ones in a Tier 1 system update, but the GPU firmware ABI contract is between the vendor and Mesa, not us.
- **SoC microcode.** N/A on ARM mobile, but if it were relevant, not in scope.

Users who need to update any of the above must use vendor-provided tools (which typically requires an unlocked bootloader). Exposé's update UI is clear about what it manages and what it does not.

## Implementation plan

### Phase 1: Minimal Tier 1 A/B updates (Step 19-20 timeframe)

- [ ] Boot control block integration with the bootloader (fastboot + Exposé boot record)
- [ ] A/B slot management: which slot is active, which is "try next boot," which is "last known good"
- [ ] Update service daemon: check for updates, download, verify, install
- [ ] Payload format: Android update_engine-compatible delta format
- [ ] Ed25519 signing and verification
- [ ] Define the rollback-safe `/data` migration contract and enforce it in the migration runner
- [ ] Define slot-scoped Tier 2 activation manifests in DE system state and make rollback / GC root rules explicit
- [ ] Characterize AVB rollback-index behavior on the target devices and define exactly which rollback / downgrade paths remain possible on locked devices versus recovery / unlocked expert flows
- [ ] Classify each target device as Verified Exposé mode or unlocked / integrity-only mode based on actual AVB custom-key behavior
- [ ] First end-to-end update on the Nothing Phone: boot Exposé, apply a no-op update, reboot into the updated slot, commit
- [ ] Rollback test: apply a known-bad update, verify bootloader fails over to the previous slot

### Phase 2: Production signing infrastructure (Step 20-21 timeframe)

- [ ] Key management: offline root key (HSM), release key rotation, revocation list
- [ ] Update server: signs payloads, serves manifests, tracks per-device versions for delta generation
- [ ] Delta generation pipeline: given two EROFS images, produce a delta payload
- [ ] Pre-compute deltas for common version pairs; fall back to full image when needed

### Phase 3: Tier 2 component updates (Step 21-22 timeframe)

- [ ] Package store GC and versioning (LLP 0067)
- [ ] Component manifest format: declares dependencies on Tier 1 versions and other Exposé-managed components
- [ ] Slot-scoped Tier 2 activation manifests rooted in DE system state; inactive-slot manifest retained as a rollback root until overwrite
- [ ] Live activation: stateless components activate immediately within the current slot, stateful components defer to next launch
- [ ] GC honors all rollback roots: installed app manifests, active slot manifest, inactive slot manifest, and staged target-slot manifest
- [ ] Per-component rollback for components that satisfy the rollback contract; forward-only marking and remediation policy for those that do not
- [ ] First Tier 2 update: ship a new Hermes or Chromium version via the store instead of the system partition

### Phase 4: User experience polish (Step 22+ timeframe)

- [ ] Settings UI for update channels, auto-install policies, and rollback affordances
- [ ] Notification design for update availability, security updates, failed updates
- [ ] "What's new" changelog presentation
- [ ] Version pinning
- [ ] Rollback through Settings (not just recovery mode)

### Phase 5: Security patch channel (Step 22+ timeframe)

- [ ] Separate security patch tagging and distribution
- [ ] Monthly security bulletin process (Exposé security team)
- [ ] Users can subscribe to security-only updates
- [ ] Fast-track Tier 2 security updates to reduce time-to-fix

### Phase 6: Virtual A/B and snapshot evaluation (Step 23+ timeframe)

This is where the alternative Tier 1 topology evaluation from LLP 0066 happens. Virtual A/B is evaluated first; btrfs follows only if it still looks worthwhile.

- [ ] Parallel Virtual A/B implementation on a test device
- [ ] Measure: disk space, update bandwidth, rollback reliability, crash recovery
- [ ] Compare against the shipping classical A/B mechanism
- [ ] If Virtual A/B is insufficient, build a parallel btrfs-based implementation and repeat the comparison
- [ ] Decision gate: stay with classical A/B, move to Virtual A/B, or plan a future snapshot migration?

## Migration path to alternative Tier 1 update topologies (future)

LLP 0066 keeps both Virtual A/B and btrfs snapshots as tracked alternatives to classical A/B. If the evaluation in Phase 6 is favorable, Exposé could migrate to one of those mechanisms in a future major version. The RFC structure here is designed to make that migration possible without a rewrite.

**What would need to change:**

- For **Virtual A/B**: update payload orchestration, snapshot lifecycle management, and boot-success integration with compressed snapshots
- For **btrfs**: the partition layout, the update payload format, the rollback mechanism, and the first-boot verification model

**What would not change:**

- The signing and verification model
- The user experience (channels, install policies, rollback UI)
- The Tier 2 component update mechanism (already filesystem-independent)
- The update server and payload distribution infrastructure

This migration is explicitly not in scope for v1. It is mentioned here to ensure the v1 design does not paint us into a corner that makes the future migration impossible.

## Open questions

1. **Security bulletin cadence.** Monthly is standard (Android, iOS, most Linux distros), but is it right for Exposé? Could we ship security patches faster if Tier 2 handles most of them? This interacts with the security team structure, which does not exist yet.

2. **Mirror governance and discovery.** The architectural answer is signed manifests plus transport-agnostic payload hosting on mirrors / CDNs. The remaining open question is operational: how are default mirrors discovered, ranked, rate-limited, and removed when they misbehave?

3. **Delta format specifics.** Exposé should pick a specific delta format in Phase 2. Candidates: Android's update_engine payload format (most tested), bsdiff (simpler), xdelta3 (more efficient). Measurement-based decision.

4. **Rollback UX window.** Even though classical A/B physically retains the inactive slot until the next Tier 1 update, how long should the Settings UI prominently offer rollback? This is a product question, not a disk-space question.

5. **Pre-update backup for forward-only migrations.** The current design avoids destructive migrations in normal OTA. If Exposé later needs them, should it require a cloud/local backup first? That is the obvious escape hatch, but it adds cost and operational complexity.

6. **Bootloader partnership.** The bootloader on the Nothing Phone (4a) Pro is Qualcomm's and is not open source. We rely on its boot control block implementation for A/B. If that has bugs or unexpected behavior, we may need to work around them. Phase 1 validation checks this.

7. **Release bar for unlocked / integrity-only targets.** If a target device lacks user-provisioned custom AVB key support, is unlocked / integrity-only mode acceptable for general release, or only for developer / preview support? The technical mode is defined above; the shipping bar is still a product/security decision.

8. **Update rate limiting on the server side.** When we ship an update to millions of devices (if we get there), all those devices checking in at once can overwhelm the update server. Need an exponential-backoff strategy, jittered polling, and possibly prioritized rollout (X% of devices per day).

9. **Chromium update cadence.** Chromium ships security updates roughly every 2 weeks. Can Exposé's Tier 2 pipeline keep up? This is a team-capacity question as much as a technical one.

10. **Recovery / expert escape hatches.** Ordinary developer mode (LLP 0045) does not unlock the boot chain or authorize arbitrary OS images. If Exposé supports installing unsigned or older images, that has to live in explicit recovery / unlocked-bootloader / custom-key expert flows with a clear "you are on an unsigned or non-standard build" indicator.

11. **Emergency hotfix process.** If a critical vulnerability is actively exploited in the wild, what is the fastest path from "fix committed" to "fix on user devices"? This needs a documented procedure, not just "we'll figure it out when it happens."

## References

- Android A/B updates: https://source.android.com/docs/core/ota/ab
- Android Virtual A/B: https://source.android.com/docs/core/ota/virtual_ab
- Android update_engine: https://android.googlesource.com/platform/system/update_engine/
- ChromeOS update model: https://www.chromium.org/chromium-os/chromiumos-design-docs/filesystem-autoupdate/
- iOS software update process (high level): https://support.apple.com/guide/security/system-software-updates-secdf5b7c5cb/web
- dm-verity: https://docs.kernel.org/admin-guide/device-mapper/verity.html
- bsdiff: http://www.daemonology.net/bsdiff/
- LLP 0002: Expose OS Architecture
- LLP 0004: Architecture Principles
- LLP 0009: Signed Content-Addressed App Bundles
- LLP 0012: Hardware Security TEE
- LLP 0020: App Trust and Developer Identity (similar signing model, different scope)
- LLP 0032: Derived Artifact Cache
- LLP 0040: Networking Stack
- LLP 0045: Developer Mode and Expert Overrides
- LLP 0066: Filesystem and Partition Layout
- LLP 0067: System-Wide Package Cache
