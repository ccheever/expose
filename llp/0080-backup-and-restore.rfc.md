# LLP 0080: Backup and Restore

**Type:** RFC
**Status:** Draft
**Systems:** Storage, Security, Identity, Cloud, Migration
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-09
**Related:** LLP 0002, LLP 0004, LLP 0009, LLP 0012, LLP 0022, LLP 0066, LLP 0068, LLP 0077, LLP 0078

## Summary

This RFC defines Exposé's backup and restore system — how users protect their data against device loss, damage, or replacement, and how they migrate between devices. The design is important long-term but is explicitly deferred as a development priority until the OS itself is fast, stable, and polished.

**Key design decisions:**

1. **Three backup destinations, shipped incrementally.** Local USB backup first (simplest, no cloud dependency). User-chosen cloud storage second (Google Drive, OneDrive, or user's own server). Expo-operated cloud backup third (post-launch, the default easy path). All three produce the same encrypted backup format; they differ only in where the encrypted blob is stored.

2. **End-to-end encrypted by default.** The backup provider — whether Expo, Google, or the user's NAS — sees only opaque encrypted bytes. No backdoor. No "contact support to unlock." This follows directly from LLP 0004 ("your device, your rules").

3. **Recovery key** as the primary recovery mechanism. If the user loses their passcode AND their recovery key, the backup is unrecoverable. Social recovery (trusted contacts) is designed into the architecture but ships later.

4. **Daily backup** by default (overnight, Wi-Fi, charging). Critical data (messages, passwords) syncs more frequently. Manual and continuous options available.

5. **Selective restore.** Users choose which categories to restore on a new device.

6. **Rolling 30 days** of cloud backups. Single latest for local USB.

7. **Photo backup handled by photo sync** (LLP 0078) when cloud photo sync is active. Included in device backup only when no cloud photo sync is configured.

8. **"Switch from iPhone" and "Switch from Android" setup wizards** that are honest about what can transfer and what can't.

**Implementation priority:** This RFC documents the full design so it is ready when the team turns to it. The implementation sequence is:

- **Phase 1 (pre-launch):** Local USB backup only. Enough to protect against "I bricked my phone during development."
- **Phase 2 (around launch):** User-chosen cloud storage (Google Drive, OneDrive). Enough for early adopters to have real backup.
- **Phase 3 (post-launch):** Expo-operated cloud backup with free tier + paid tiers. The default experience for most users.
- **Phase 4 (post-launch):** Social recovery, device migration wizards, cross-platform import.

## Motivation

Backup is the feature users don't think about until they lose their phone in a taxi, drop it in a lake, or have it stolen. At that moment it is the single most important feature the OS ever shipped. A phone OS without reliable backup is a phone OS that loses users' memories, messages, and trust.

The mobile platforms have evolved their backup stories differently:

- **iOS (iCloud Backup):** The gold standard for ease of use. Automatic, daily, over Wi-Fi. Restore on a new iPhone is magic — scan the old phone, wait, and everything appears. For years, Apple held the encryption keys (meaning Apple/law enforcement could read backups). Since 2023, Advanced Data Protection offers E2E encryption as an opt-in.
- **Android (Google Backup):** Automatic backup to Google Drive. Less comprehensive than iCloud — app data backup depends on each app opting in (many don't), SMS backup is unreliable, and Google holds the encryption keys. Restore is decent but not as seamless as iOS.
- **Both:** Neither is E2E encrypted by default. Both can read your backups unless you explicitly opt into the stronger protection.

Exposé's opportunity:
- **E2E encrypted by default, not opt-in.** The default is private. The user never has to think "should I turn on encryption?" — it's always on.
- **Honest about what transfers.** Instead of pretending everything migrates perfectly (and then surprising users when it doesn't), the setup wizard shows exactly what will transfer and what won't.
- **Multiple storage targets.** Not locked into Expo's cloud. Use Google Drive, your own NAS, or a USB cable. Same format, same encryption, user's choice.

## Design

### What gets backed up

| Data category | Backed up? | Size estimate | Notes |
|---|---|---|---|
| **Messages** (Exposé Messages, SMS/MMS) | Always | 100 MB - 5 GB | E2E encrypted messages only exist on-device. Critical. |
| **Settings and preferences** | Always | < 50 MB | System settings, app settings, accessibility config, notification preferences, Focus modes |
| **Passwords / Keychain** | Always (extra encryption layer) | < 10 MB | Wi-Fi passwords, saved credentials, passkeys. Encrypted with a separate key derived from passcode. |
| **Contacts (local)** | Yes, if not synced to a cloud provider | < 50 MB | If synced to Google/Microsoft, already backed up there |
| **Calendar (local)** | Yes, if not synced | < 50 MB | Same logic as contacts |
| **Home screen layout** | Always | < 1 MB | App positions, folders, widgets |
| **App install list** | Always (via Exposé account per LLP 0077) | < 1 MB | Which apps are installed; apps re-download from the store on restore |
| **App data (per-app)** | Yes, for apps that declare backup-eligible data | Variable, 10 MB - 10 GB total | Apps declare in their manifest which data directories are backup-eligible |
| **Wallpapers, ringtones** | Always | < 50 MB | Custom selections |
| **Health/fitness data** | Yes (extra encryption layer) | < 100 MB | Sensitive; separate key like passwords |
| **Photos and videos** | Conditional | 0 - 200 GB | If cloud photo sync is active (LLP 0078), photos are already "backed up" there and excluded from device backup. If no cloud sync, included. |
| **Wi-Fi network passwords** | Always | < 1 MB | Encrypted |
| **Linked account metadata** | Yes (metadata only) | < 1 MB | Which accounts are linked, display names, scopes. NOT tokens (TEE-bound). User re-authenticates on restore. |
| **Notification preferences** | Always | < 1 MB | Per-app channel settings, Focus mode config |
| **Accessibility settings** | Always | < 1 MB | Critical — a visually impaired user's device must restore with accessibility enabled |
| **Content-addressed store** (LLP 0067) | No | — | Regenerable from app installs |
| **Derived artifacts** (LLP 0032) | No | — | Regenerable |
| **Cached data** | No | — | Regenerable |

**Total backup size (excluding photos):** typically 500 MB - 15 GB, depending on message history and app data.

**Total backup size (including photos, no cloud sync):** 10 - 200 GB.

### App data backup: opt-in by apps

Not all app data should be backed up. Cache, temporary files, and derived data are wasteful. Sensitive data might need special handling. The Exposé SDK provides a backup manifest:

```tsx
// In the app's createApp() or manifest
backup: {
  // Data directories eligible for backup
  include: [
    'documents/',      // User-created documents
    'state/',          // App state (preferences, progress)
    'databases/',      // SQLite databases with user data
  ],
  // Explicitly excluded
  exclude: [
    'cache/',          // Regenerable
    'tmp/',            // Temporary
    'downloads/',      // Large, user can re-download
  ],
  // Data that requires the extra encryption layer (like passwords/health)
  sensitive: [
    'databases/credentials.db',
  ],
}
```

Apps that don't declare a backup manifest get no app data backed up (default-deny). The Expo SDK provides sensible defaults for common patterns (e.g., SQLite databases in the standard location are included by default).

For Directory-verified apps (LLP 0020), the backup manifest is reviewed as part of the approval process — apps that mark nothing as backup-eligible when they clearly should (e.g., a notes app that doesn't back up notes) get flagged.

### Backup format

All backup destinations use the same encrypted format. The backup is a structured archive:

```
expose-backup-v1.xbk
├── manifest.json           (backup metadata: date, device, OS version, categories)
├── settings.enc            (system settings, encrypted)
├── messages.enc            (message database, encrypted)
├── keychain.enc            (passwords, encrypted with separate key)
├── health.enc              (health data, encrypted with separate key)
├── contacts.enc            (local contacts, encrypted)
├── calendar.enc            (local calendar, encrypted)
├── layout.enc              (home screen, encrypted)
├── apps/
│   ├── com.example.app1/
│   │   └── data.enc        (app data, encrypted)
│   ├── com.example.app2/
│   │   └── data.enc
│   └── ...
├── media/                  (only if no cloud photo sync)
│   ├── photos.enc.001      (photo data, split into chunks, encrypted)
│   ├── photos.enc.002
│   └── ...
└── verification.sig        (signature over the entire archive for integrity)
```

**Encryption:**

Two-layer encryption scheme:

1. **Backup encryption key (BEK):** Derived from the user's device passcode + a random salt stored alongside the backup. `BEK = HKDF(passcode, salt, "expose-backup-v1")`. Every `.enc` file is encrypted with AES-256-GCM using the BEK.

2. **Sensitive data key (SDK):** A second key derived from the passcode with a different salt. `SDK = HKDF(passcode, sensitive_salt, "expose-backup-v1-sensitive")`. Keychain and health data are encrypted with the SDK, then the result is encrypted again with the BEK. Double encryption means that even if the BEK is somehow compromised, sensitive data remains protected.

3. **Recovery key:** A randomly generated 256-bit key, presented to the user as a human-readable string (e.g., `XXXX-XXXX-XXXX-XXXX-XXXX-XXXX`). The recovery key can independently decrypt the BEK (via a key-wrapping mechanism where the BEK is also encrypted with the recovery key and stored in the backup manifest). The user is prompted to save the recovery key during backup setup.

**The storage provider never sees plaintext.** The encrypted `.xbk` file is uploaded as-is. The provider stores opaque bytes.

**Integrity:** The `verification.sig` file is a signature over the entire archive using a device-specific signing key. On restore, the signature is verified before any decryption. This detects tampering or corruption.

### Backup destinations

#### Destination 1: Local USB backup (Phase 1)

The simplest backup path and the first to ship. The user plugs their phone into a computer via USB-C and runs a backup.

**How it works:**

1. User connects phone to computer via USB-C.
2. The phone appears as a device in the Exposé companion tool (a lightweight CLI or GUI app for Mac/Windows/Linux).
3. User runs `expose backup create` (CLI) or clicks "Back Up" (GUI).
4. The phone generates the encrypted `.xbk` archive and streams it to the computer.
5. The archive is saved to a user-chosen location on the computer.

**Restore:**

1. Connect new phone via USB during setup.
2. Choose "Restore from backup."
3. Select the `.xbk` file on the computer.
4. Enter passcode (or recovery key) to decrypt.
5. Restore proceeds.

**Advantages:**
- No cloud dependency. Works offline.
- No storage limits. Bounded only by computer disk space.
- No subscription fees.
- Fastest transfer speed (USB 3.x is faster than any cloud upload).

**Disadvantages:**
- Manual. User has to remember to do it.
- Requires a computer and a cable.
- If the computer's disk fails, the backup is gone.
- No rolling history — single latest backup unless user manually manages versions.

**When this ships:** Pre-launch. Needed for the development team's own devices. Low engineering cost.

#### Destination 2: User-chosen cloud storage (Phase 2)

The user picks a cloud storage provider and the backup is uploaded there as an encrypted file.

**Supported providers:**
- Google Drive (via LLP 0077 account framework)
- OneDrive (via LLP 0077)
- Dropbox (if linked)
- WebDAV (for self-hosted servers, Nextcloud, etc.)
- S3-compatible (for power users with their own storage)

**How it works:**

1. Settings → Backup → Set Up Backup
2. User selects a cloud storage provider from their linked accounts (LLP 0077).
3. Exposé creates a backup folder in the user's cloud storage.
4. Backups are uploaded daily (overnight, Wi-Fi, charging) as encrypted `.xbk` files.
5. Rolling 30 days of backups are retained (older ones are deleted automatically).

**Restore:** Same flow as local — select backup from cloud storage during setup, enter passcode.

**Storage cost:** The cloud storage quota comes from the user's existing plan (Google Drive 15 GB free, OneDrive 5 GB free, etc.). A typical backup (excluding photos) is 500 MB - 5 GB, well within free tiers. If photos are included, the user may need a paid plan.

**Advantages:**
- Automatic. Set it up once and forget.
- Off-site. Survives device loss, theft, fire.
- User controls the storage provider and location.
- No Expo infrastructure needed.

**Disadvantages:**
- Requires a cloud account and sufficient storage.
- Upload speed depends on internet connection.
- Requires trust in the storage provider for availability (but not for privacy — the data is E2E encrypted).

**When this ships:** Around launch. The account framework (LLP 0077) provides the cloud storage integration. The backup service itself is a relatively small addition.

#### Destination 3: Expo-operated cloud backup (Phase 3)

The "it just works" option, analogous to iCloud Backup. Expo runs the storage. The user signs in with their Exposé account and backup is automatic.

**How it works:**

1. Sign in with Exposé account (LLP 0077).
2. Backup is enabled by default (user can disable in Settings → Backup).
3. Daily encrypted backup uploaded to Expo's cloud infrastructure.
4. Rolling 30 days of backups.
5. Restore on a new device: sign in with Exposé account → choose backup → enter passcode.

**Storage tiers (proposed, final pricing TBD):**
- **Free tier:** 5 GB. Covers settings, messages, passwords, contacts, calendar, app data for most users. Does NOT cover photos unless the user has very few.
- **Paid Tier 1:** 50 GB, $0.99/month. Covers everything for most users including a moderate photo library.
- **Paid Tier 2:** 200 GB, $2.99/month. Power users with large photo libraries.
- **Paid Tier 3:** 2 TB, $9.99/month. Professional/heavy users.

These are positioned below iCloud's pricing (which is $0.99/50GB, $2.99/200GB, $9.99/2TB — the same) and below Google One's pricing. Competitive but not loss-leading. The pricing can be refined post-launch based on actual usage patterns and infrastructure costs.

**Advantages:**
- The easiest path. Sign in and it works.
- Managed by Expo — reliability is our responsibility.
- Integrated with the Exposé account for seamless device migration.
- Revenue source for Expo (storage subscriptions).

**Disadvantages:**
- Requires Expo to operate cloud infrastructure (significant cost and operational burden).
- Requires the user to trust Expo for availability (but not privacy — E2E encrypted).
- Monthly cost for most users (free tier is small).

**When this ships:** Post-launch. Expo needs to set up cloud infrastructure, billing, and support. The backup format and encryption are identical to Destinations 1 and 2, so the engineering is mostly infrastructure, not backup logic.

### Backup scheduling

**Default: daily, overnight, Wi-Fi, charging.**

The backup service runs as a system daemon. It wakes overnight (aligned with LLP 0017 timer coalescing), checks whether a backup is due, and if so:

1. Generates an incremental backup (only data that changed since the last backup).
2. Encrypts the incremental.
3. Uploads to the configured destination (or writes to local storage).
4. On the destination, merges the incremental into the latest full backup (or stores incrementals separately with a periodic full snapshot, depending on the destination's capabilities).

**For critical data (messages, passwords):** These sync more frequently — potentially every few hours or on every significant change. The sync is small (just the delta) and encrypted. This way, a user who loses their phone in the afternoon doesn't lose the morning's messages.

**User-configurable:**
- Backup frequency: daily (default), every 12 hours, continuous, manual only
- Backup conditions: Wi-Fi only (default), Wi-Fi + unmetered cellular, any connection
- Backup time: overnight (default), specific time, whenever idle
- Power requirement: while charging (default), anytime above 50% battery

### Restore flow

#### Exposé → Exposé restore (new device or factory reset)

1. **First-run setup.** After language and Wi-Fi, the setup wizard offers: "Restore from backup" / "Set up as new."
2. **Choose source.** Sign in with Exposé account (→ Expo cloud backups) or select "Other" (→ USB backup, cloud storage backup).
3. **Select backup.** Show available backups with dates. User picks one (default: latest).
4. **Authenticate.** Enter passcode (the passcode from the old device) or recovery key.
5. **Select categories.** User picks what to restore:
   - ☑ Settings and preferences
   - ☑ Messages
   - ☑ Passwords / Keychain
   - ☑ Contacts
   - ☑ Calendar
   - ☑ App data
   - ☑ Home screen layout
   - ☐ Photos and videos (user wants to use Google Photos instead)
6. **Restore begins.** Progress bar. Settings apply first (so the device feels familiar immediately). Apps re-download from the store in the background.
7. **Re-authenticate accounts.** Linked accounts (Google, Microsoft, GitHub, etc.) need re-authentication because OAuth tokens are TEE-bound and can't transfer. The system surfaces a prompt for each: "Sign in to your Google account to reconnect."
8. **Done.** Device is usable during restore — apps download in the background while the user starts using the phone with their settings, messages, and contacts already present.

**Time estimate:** Settings + messages + contacts restore in < 5 minutes. App downloads take longer (depends on number of apps and connection speed). Photos (if included) take longest.

#### iPhone → Exposé migration

The hardest migration path because Apple locks down data export.

**What can transfer:**
- **Photos:** Via USB import from iPhone, or via Google Photos if the user has been syncing to Google.
- **Contacts:** Via vCard export (Contacts app → Share All Contacts), or if synced to Google/iCloud (CalDAV/CardDAV).
- **Calendar:** Via ICS export or Google/iCloud sync.
- **Wi-Fi passwords:** Manual re-entry (Apple does not expose Wi-Fi passwords for export... actually iOS 16+ shows them in Settings, so the user can read and re-enter them).
- **Some apps:** If the app exists on both platforms and syncs via a cloud service (Spotify, Netflix, banking apps), the user just signs in.
- **SMS/MMS history:** Third-party tools exist (iSMS2droid, etc.) but are lossy and unreliable. Honest answer: partial at best.

**What cannot transfer:**
- **iMessage history:** Apple's walled garden. No export API. Third-party tools are unreliable.
- **App data from iOS-only apps:** Gone.
- **Apple Keychain:** No export API. The user re-enters passwords as they encounter them.
- **Health data:** Apple allows export to a .zip, but the format is Apple-specific. Can be imported with a converter.
- **Apple Pay cards:** Re-add in Exposé's wallet (when it exists).

**The setup wizard is honest:**

```
┌─────────────────────────────────────────────┐
│    Switching from iPhone                    │
│                                             │
│  We can bring over:                         │
│  ✓ Photos and videos                        │
│  ✓ Contacts                                 │
│  ✓ Calendar events                          │
│  ~ Text messages (partial, some may be lost)│
│                                             │
│  We can't bring over:                       │
│  ✗ iMessage history                         │
│  ✗ App data from iOS-only apps              │
│  ✗ Saved passwords (you'll re-enter them)   │
│  ✗ Apple Pay cards                          │
│                                             │
│  Your apps that are available on Exposé     │
│  will be suggested for download.            │
│                                             │
│  [ Continue with transfer ]                 │
│  [ Set up as new instead ]                  │
└─────────────────────────────────────────────┘
```

No false promises. Users who understand what transfers and what doesn't are less likely to be surprised and frustrated.

**Transfer method:** USB-C cable from iPhone to Exposé device (direct transfer), or via Google account sync (contacts, calendar, photos that were synced to Google).

#### Android → Exposé migration

Easier than iPhone because Google services are the common ground.

**What can transfer (via Google account sync):**
- Contacts (Google Contacts)
- Calendar (Google Calendar)
- Photos (Google Photos)
- Drive files (Google Drive)
- App list (for suggesting Exposé equivalents)

**What can transfer (via direct transfer):**
- SMS/MMS history (via Android's SMS export or direct adb extraction)
- Wi-Fi passwords (if rooted or via Google backup)
- Some app data (if the app syncs via a cloud service)

**What cannot transfer:**
- App data from Android-only apps
- WhatsApp history (unless WhatsApp provides a cross-platform transfer tool — they've been working on this)
- Play Store purchases (different store)

**Transfer method:** Google account sign-in covers most of it. Direct USB cable transfer for SMS and local data. A "Switch from Android" wizard guides through the process.

### Recovery key

The recovery key is a randomly generated 256-bit value encoded as a human-readable string:

```
Your Exposé Recovery Key:
ABCD-EFGH-IJKL-MNOP-QRST-UVWX

Save this key in a safe place. If you forget your device
passcode, this key is the only way to access your backup.

Exposé cannot recover your data without this key.

[ I've saved my key ]    [ Remind me later ]
```

The recovery key is presented:
- During initial backup setup
- Any time the user changes their passcode
- On a reminder schedule if the user has never acknowledged saving it (every 30 days)

**The key is never stored on Expo's servers or anywhere outside the user's control.** It exists only:
- In the user's memory / written down / in a password manager
- Wrapped inside the backup file itself (encrypted under the recovery key, so knowing the recovery key + having the backup file = can decrypt)

**If the user loses both their passcode AND their recovery key:** The backup is unrecoverable. This is stated clearly during setup and acknowledged by the user. We do not offer a "contact support" recovery path because there is no backdoor. This is the price of real E2E encryption.

### Social recovery (future, Phase 4)

An enhancement to the recovery key model. The user designates N trusted contacts. To recover without the passcode or recovery key, the user asks M of N contacts to approve the recovery. Each contact holds a share of a recovery key (via Shamir's Secret Sharing). M shares are needed to reconstruct the key.

**Flow:**

1. User sets up social recovery: chooses 5 trusted contacts.
2. Each contact receives a share (via an E2E encrypted channel or in-person QR code).
3. If the user needs to recover without their passcode/key:
   - They contact 3 of 5 contacts and ask them to approve.
   - Each contact opens Exposé on their phone, navigates to Settings → Help a Friend Recover, and approves.
   - The 3 shares are combined to reconstruct the recovery key.
   - The user decrypts their backup.

**Security:**
- No single contact can recover alone (M-of-N threshold).
- Contacts don't learn anything about the backup contents — they hold a key share, not data.
- The user can change their recovery contacts at any time (new shares are generated).
- If a contact's device is compromised, the attacker gets one share, which is useless without M-1 more.

**When this ships:** Post-launch. The basic backup system works with recovery key only. Social recovery adds a user-friendly fallback for people who lose their recovery key.

### Backup and the agent-native substrate (LLP 0069)

Backup is agent-navigable. An agent with appropriate capabilities can:
- Check backup status ("when was my last backup?")
- Trigger a manual backup ("back up now")
- View backup history ("show me my backups from this week")
- Navigate to backup settings

Backup restore is NOT agent-automated. Restoring a backup is a privileged operation that requires the user's direct interaction — entering the passcode, selecting categories, confirming. No agent can trigger a restore without the user physically present and interacting.

### Storage management

Backups take space. The system provides tools to manage this:

**On-device:**
- Settings → Backup → Storage shows how much backup data exists locally (staged for upload, recent cache).
- "Delete local backup cache" frees space without affecting cloud backups.

**On the destination:**
- Settings → Backup → Cloud Storage shows how much space the backup is using on the destination.
- Rolling 30-day retention automatically cleans old backups.
- User can manually delete specific old backups.
- "Delete all backups" is available but requires confirmation and warns about consequences.

**Free tier management (Expo cloud):**
- If the backup exceeds the free tier (5 GB), the user is prompted to either: upgrade to a paid tier, exclude photos from backup (and use cloud photo sync instead), or reduce what's backed up.
- The system never silently stops backing up. If the backup can't complete, a notification surfaces: "Your backup couldn't complete because you've run out of storage. [Manage Storage]"

## Implementation plan

### Phase 1: Local USB backup (Step 22 timeframe, or earlier if needed)

- [ ] Backup format specification (`.xbk` structure)
- [ ] Encryption implementation (AES-256-GCM, key derivation, recovery key)
- [ ] Backup service daemon (data collection, encryption, packaging)
- [ ] USB companion tool (CLI for Mac/Linux, GUI deferred)
- [ ] Local restore during first-run setup
- [ ] Recovery key generation and presentation
- [ ] Basic backup/restore of: settings, messages, contacts, calendar, passwords, app data

### Phase 2: User-chosen cloud storage (Step 23 timeframe)

- [ ] Cloud upload integration via LLP 0077 account framework
- [ ] Google Drive backup destination
- [ ] OneDrive backup destination
- [ ] WebDAV backup destination (Nextcloud, self-hosted)
- [ ] Incremental backup (only changed data since last backup)
- [ ] Rolling 30-day retention with automatic cleanup
- [ ] Daily overnight scheduling with power/network awareness
- [ ] Backup status in Settings UI
- [ ] Notifications for failed backups

### Phase 3: Expo cloud backup (post-launch)

- [ ] Expo cloud storage infrastructure
- [ ] Free tier (5 GB) + paid tier billing integration (LLP 0076 payment infrastructure)
- [ ] Seamless setup: sign in with Exposé account → backup is on
- [ ] Storage management UI
- [ ] Tier upgrade prompts when free tier is full

### Phase 4: Migration wizards and social recovery (post-launch)

- [ ] "Switch from iPhone" wizard (USB import, Google sync, honest limitations)
- [ ] "Switch from Android" wizard (Google sync, SMS export, direct transfer)
- [ ] Social recovery (Shamir's Secret Sharing, trusted contacts)
- [ ] Photo backup integration with LLP 0078 (conditional inclusion based on cloud sync status)
- [ ] Health data backup with extra encryption layer

### Phase 5: Polish and edge cases (ongoing)

- [ ] Backup encryption key rotation when passcode changes
- [ ] Backup verification (periodic integrity check on stored backups)
- [ ] Bandwidth estimation and progress during restore
- [ ] Partial restore (restore just messages from an old backup onto a device that's already set up)
- [ ] Backup exclusion for specific apps (user can say "don't back up this app")
- [ ] Enterprise/MDM integration (IT can enforce backup policies)

## Open questions

1. **Expo cloud infrastructure.** Who runs it? AWS? GCP? Self-hosted? Multi-region for reliability? GDPR compliance for EU users (data must stay in EU)? These are infrastructure/ops questions, not backup design questions, but they need answers before Phase 3.

2. **Companion tool for USB backup.** The USB companion needs to run on Mac, Windows, and Linux. What technology? Electron is heavy. A native CLI is lightweight. A web-based tool (connect via USB + WebSerial) is interesting but limited. For v1, a CLI (`expose-backup` command) is probably sufficient; a GUI comes later.

3. **App data backup opt-in rate.** Android's experience shows that when app data backup is opt-in, most apps don't bother. The Expo SDK should make backup opt-in trivially easy (default directories are backed up unless explicitly excluded) so the opt-in rate is high. Apps that use the standard Expo data storage automatically get backup. Apps that use custom storage locations need to declare them.

4. **Message backup for E2E encrypted messages.** Exposé Messages (LLP 0028) uses E2E encryption. Backing up the message database means backing up the decrypted messages (since they're only decryptable on the sending/receiving devices). The backup itself is encrypted, but this means the backup contains messages in a form that could theoretically be decrypted by someone with the backup key. Is this acceptable? The alternative — not backing up messages — means messages are lost on device loss. iOS and Signal both back up messages (encrypted) and accept this tradeoff. We should too.

5. **Backup size growth over time.** A user who never deletes messages and takes lots of photos will have an ever-growing backup. The 30-day rolling window for cloud backups helps (old full backups are deleted), but the latest backup keeps growing. At what point do we warn the user or suggest cleanup?

6. **Multi-device backup.** If a user has two Exposé devices (phone + tablet), each has its own backup. Should they be managed separately (simpler) or as a unified family backup (more complex but avoids double-counting shared data)? Start with separate; unify later if the product needs it.

7. **Backup during OTA update.** Should the system take a backup before an OTA update (LLP 0068)? iOS does this automatically. It's a good safety net — if the update fails and the rollback also fails, the user can at least restore from the pre-update backup. This adds time to the update flow but is worth it. Probably yes.

8. **Legal/regulatory.** Some jurisdictions may have requirements about backup data storage, retention, and deletion. GDPR right to be deleted applies to backup data on Expo's cloud. If a user requests deletion, all backup copies must be purged. Need a clear data deletion flow.

9. **Backup of backup settings.** Meta-question: if the user's backup configuration (which destination, which categories, schedule) is stored on-device, it's lost if the device is lost. Should backup configuration itself be synced via the Exposé account (separate from the backup itself)? Probably yes — minimal data, high value.

10. **Testing backup reliability.** Backups that fail silently are worse than no backups (false sense of security). The backup service should periodically test a restore (decrypt a portion of the latest backup and verify integrity) and alert the user if something is wrong. "Your backup may be corrupted — please create a new one" is better than discovering this during an actual restore.

## Commitment tests

1. **E2E encryption is real.** Test: Extract the `.xbk` file from cloud storage. Attempt to read any content without the passcode or recovery key. Must fail completely. No metadata leakage (file names, data types, sizes beyond the total archive size).

2. **Recovery key works.** Test: Create a backup. "Forget" the passcode. Restore using only the recovery key. All data restores correctly.

3. **Unrecoverable without credentials.** Test: Create a backup. "Forget" both the passcode and recovery key. Attempt every reasonable attack on the `.xbk` file. Must be computationally infeasible to decrypt.

4. **Daily backup completes silently.** Test: Configure backup. Wait 24 hours. Verify a new backup exists on the destination without any user intervention.

5. **Selective restore works.** Test: Restore from backup, selecting only Messages and Settings. Verify messages and settings are restored. Verify photos are NOT restored. Verify apps are NOT re-downloaded.

6. **Cross-destination compatibility.** Test: Create a backup to USB. Copy the `.xbk` to Google Drive. Restore from Google Drive. All data restores correctly. The backup format is destination-agnostic.

7. **"Switch from iPhone" wizard is honest.** Test: Run the wizard with an iPhone connected. Verify it accurately reports what will and won't transfer. No false promises.

8. **Backup survives app uninstall.** Test: Back up a device with app data. Uninstall the app. Restore the backup on a new device. The app re-downloads and its backed-up data is restored.

## References

- LLP 0004: Architecture Principles ("your device, your rules")
- LLP 0009: Signed Content-Addressed App Bundles (app re-download during restore)
- LLP 0012: Hardware Security TEE (key storage, can't transfer TEE-bound tokens)
- LLP 0022: Cross-Device Continuity
- LLP 0028: Messaging (E2E encrypted message backup)
- LLP 0066: Filesystem and Partition Layout (data partition, encryption)
- LLP 0068: OTA System Updates (pre-update backup)
- LLP 0077: Accounts and Identity Framework (account metadata backup, cloud storage destinations)
- LLP 0078: Photos and Media Library (conditional photo backup)
- Apple iCloud Backup documentation
- Apple Advanced Data Protection documentation
- Android Backup documentation
- Shamir's Secret Sharing: https://en.wikipedia.org/wiki/Shamir%27s_secret_sharing
