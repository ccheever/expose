# LLP 0077: Accounts and Identity Framework

**Type:** RFC
**Status:** Draft
**Systems:** Identity, Accounts, Security, Sync, SDK, Distribution
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-09
**Related:** LLP 0002, LLP 0004, LLP 0012, LLP 0021, LLP 0022, LLP 0028, LLP 0040, LLP 0066, LLP 0069, LLP 0070, LLP 0076

## Summary

This RFC defines Exposé's OS-level account framework — how users sign into their device, link third-party accounts for email, calendar, contacts, and other services, and how apps use those accounts through a unified capability-gated interface.

The design is structured in three layers:

1. **Exposé account (optional device identity).** An Expo account signed into the device itself. Unlocks settings sync, IAP entitlement sync (LLP 0076), cross-device continuity (LLP 0022), cloud backup, subscription family sharing, and app installation sync across devices. **Strictly optional** — the device is fully functional without one, in the same way a Mac works without an Apple ID. Setup nudges the user to sign in because it genuinely improves the experience, but the skip path is always a single tap and is never labeled as degraded.

2. **OS-level account framework.** A general mechanism for adding third-party accounts (Google, Microsoft, GitHub, Discord, Apple, Proton, and others) at the OS level. Apps access these accounts through the capability broker (LLP 0021) rather than each app prompting for its own credentials. Multiple accounts per service are first-class. The framework supports both data access mode (apps read/write the account's data) and identity-only mode (apps authenticate the user without data access).

3. **System services integration.** First-party apps (Mail, Calendar, Contacts, Files, Photos) consume the linked accounts automatically through the framework. Third-party apps request access explicitly via the capability broker.

Key design commitments:

- **Multiple accounts per service.** I have two Google accounts and three GitHub accounts; the framework must treat this as normal, not exceptional.
- **Local-first data storage.** Mail, calendar events, and contacts are cached locally (encrypted via fscrypt per LLP 0066) for offline use. Sync happens in the background.
- **Default-deny for third-party app access.** Apps declare which account types they need, and the capability broker prompts the user on first access, per app, per account.
- **Privileged secure OAuth browser.** OAuth flows do not run in app-owned WebViews. A system-managed secure browser surface handles them, preventing apps from tampering with the authentication flow.
- **Refresh tokens in the TEE.** Long-lived authentication material is stored in hardware-backed secure storage (LLP 0012), non-extractable.
- **Offer-don't-auto-pull for linked accounts from Expo cloud.** When you sign into an Exposé account that already has linked Google/GitHub/etc. accounts from Expo's web integration, the device offers to add them, with clear messaging. It never pulls them automatically.
- **Clean sign-out.** When a user removes an Exposé account, the associated cached data is deleted locally (short-term behavior). A cloud backup system will eventually let users back up before sign-out, but that is a future RFC.

## Motivation

### What the account framework needs to do

Modern phones are account hubs. Users want to read their email, see their calendar, access their cloud files, and use apps that depend on signing into various services. A fresh phone that offers none of this is useless; a phone that asks every app to handle its own authentication is frustrating and insecure.

The standard mobile OS answer is an OS-level account framework. iOS's Internet Accounts, Android's AccountManager, and macOS's System Settings → Internet Accounts all serve this purpose. They let users add an account once, grant permissions, and have multiple apps consume the same account without re-authenticating in each.

Exposé needs this, and it needs to do it better than the existing options on several dimensions:

1. **Multiple accounts per service handled well.** iOS technically supports adding multiple Gmail accounts, but the UX gets clunky fast. Exposé should treat "I have 2 Google accounts and want different apps to use different ones" as a normal workflow.

2. **No forced tie-in to a single provider.** Google wants Android users to use a Google account for everything. Apple wants iOS users to use iCloud. Exposé is neutral — our "primary" account (Expo) is optional, and third-party accounts are truly peers, not tiered below a preferred provider.

3. **Privacy model that respects the user.** Per-app access grants, clear audit logs, per-account revocation, no silent data harvesting.

4. **Agent-native access.** Accounts are part of the semantic substrate (LLP 0069). Agents can see which accounts are available (with appropriate capabilities), use them to fetch data, and respect the same scope restrictions that apps do.

5. **Offline-first.** The device works without network. Accounts can be added while online and their cached data remains usable offline. No "you're not connected, so your email doesn't work."

### Why this is its own RFC

Adjacent LLPs touch the account story but none defines it comprehensively:

- **LLP 0020** covers app trust and developer identity — who signed the app, not who the user is
- **LLP 0021** covers the capability broker — how capabilities are granted, not how accounts are represented
- **LLP 0022** covers cross-device continuity — requires identity but doesn't define it
- **LLP 0028** covers messaging — uses the account system but doesn't define it
- **LLP 0076** covers IAP — requires subscription entitlement sync which requires identity
- **LLP 0058 Step 21** mentions "identity and account system" as a step, but does not define it

This RFC fills that gap by defining the account framework that all of those depend on.

## Design

### The three-layer model

```
┌─────────────────────────────────────────────────────────────┐
│                Layer 1: Exposé Account                       │
│              (optional device identity)                      │
│                                                               │
│  - Settings sync across devices                               │
│  - IAP / subscription entitlement sync (LLP 0076)             │
│  - Cross-device continuity (LLP 0022)                         │
│  - Family sharing for subscriptions                           │
│  - Installation history sync                                  │
│  - Optional cloud backup (future)                             │
│  - Links to third-party accounts in the Expo cloud            │
└─────────────────────────────────────────────────────────────┘
                              │
                              │ (offers to pull, does not auto-pull)
                              ▼
┌─────────────────────────────────────────────────────────────┐
│           Layer 2: OS-Level Account Framework                │
│         (third-party linked accounts, first-class)           │
│                                                               │
│  - Add accounts: Google, Microsoft, GitHub, Discord, Apple,   │
│    Proton, custom OAuth                                       │
│  - Multiple accounts per service                              │
│  - Per-account scope grants (email, calendar, contacts, etc.) │
│  - Data access mode and identity-only mode                    │
│  - Refresh tokens in TEE; access tokens in memory             │
│  - Per-app access via capability broker (LLP 0021)            │
│  - Audit log of account usage                                 │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│          Layer 3: System Services Integration               │
│                                                               │
│  - Mail app consumes email accounts                           │
│  - Calendar app consumes calendar accounts                    │
│  - Contacts app consumes contact accounts                     │
│  - Files app consumes cloud storage accounts                  │
│  - Photos app consumes photo provider accounts                │
│  - Terminal and dev tools consume developer accounts          │
│  - Third-party apps request access via the broker            │
└─────────────────────────────────────────────────────────────┘
```

### Layer 1: The Exposé account

The Exposé account is the optional primary device identity. Under the hood it is an Expo account — Expo (the company) already operates an account system for their cloud services, and Exposé (the OS) uses it as the canonical identity rather than building a second one. This makes Expo the central identity provider for the OS, similar to Apple ID for Apple devices.

**What signing in provides:**

- **Settings sync.** Preferences, app layout, notification channels, accessibility settings, Focus modes — all syncable across the user's Exposé devices.
- **IAP and subscription entitlement sync** (LLP 0076). A subscription purchased on your phone is active on your tablet without re-purchasing.
- **Family sharing** for subscriptions and select content (LLP 0076).
- **Cross-device continuity** (LLP 0022): handoff, universal clipboard, AirDrop-equivalent, call/SMS continuity.
- **Installation sync.** When you sign into a new Exposé device, your app list is offered for restoration.
- **Cloud backup** (future). End-to-end encrypted backups of user data to Expo-operated or user-selected storage.
- **Device find / locate.** Find a lost phone via the Expo account.
- **Push identity.** The device registers with Expo's push service under the user's account, enabling per-user push routing.
- **Directory purchase history.** What apps you have bought, past installs, refund history.
- **Linked-account propagation.** As discussed below.

**What it does not provide (and will never provide):**

- Forced telemetry
- Ad targeting data
- Required usage for core device functions
- Silent background data collection

The Exposé account is fundamentally a cloud service tier built on top of a device that works without any cloud services. Refusing to sign in does not degrade the core device experience. The nudges are prominent but the skip path is always visible.

**First-run setup flow:**

After language, Wi-Fi, and account restore (if migrating), the setup flow shows:

```
┌─────────────────────────────────────────────┐
│    Sign in with your Exposé account         │
│                                             │
│  An Exposé account makes your phone more    │
│  useful by syncing your settings, apps,     │
│  and purchases across your devices. Your    │
│  data stays yours — Exposé never sells it   │
│  or uses it for advertising.                 │
│                                             │
│    [ Sign in ]                              │
│    [ Create account ]                        │
│    [ Skip for now ]                         │
│                                             │
│  You can always sign in later from          │
│  Settings → Account.                         │
└─────────────────────────────────────────────┘
```

"Skip for now" is the same visual weight as the other options. No red coloring, no "you will miss out on X" shaming text. The nudge is in the description copy, not in the button hierarchy. This matches the "your device, your rules" principle (LLP 0004) while still encouraging the Exposé account as the preferred path.

**Enterprise and kiosk scenarios:**

Enterprise devices may be configured to require a managed account (set by MDM), skip the Exposé account entirely, or require a specific account domain. The setup flow respects MDM configuration if present.

Kiosk devices skip account setup entirely. The account framework is optional, and the device is fully functional without any accounts.

**Signing out:**

From Settings → Account → Sign Out, the user can remove the Exposé account. The current design (short-term) deletes all locally cached sync data: downloaded app purchase history, sync metadata, continuity pairing records. App data itself (photos, documents, messages) is not deleted — that belongs to the user regardless of their Exposé account status.

The long-term design includes a cloud backup flow: before sign-out, the user is offered to back up their device to Expo-operated or user-configured storage. Sign-out then proceeds safely. That backup system is a future RFC (probably LLP 0078 or similar).

### Layer 2: The OS-level account framework

The account framework is a generic system for managing third-party accounts at the OS level. It is independent of the Exposé account — you can use it without an Exposé account, or with one.

#### Adding an account

From Settings → Accounts → Add Account, the user sees a list of providers:

```
Add Account

  Google                         >
  Microsoft                      >
  Apple                          >
  GitHub                         >
  Discord                        >
  Proton                         >
  Other (custom OAuth)           >
```

Tapping a provider starts an OAuth flow. This is handled by a **privileged secure OAuth browser** managed by the system, not by an app-owned WebView. The browser:

- Shows the URL bar so the user can verify `accounts.google.com`
- Cannot be tampered with by apps
- Has its own process sandbox separate from the app that triggered it
- Is the only surface that sees OAuth credentials during the flow
- Handles 2FA / hardware security keys / WebAuthn transparently via system-level integration

Once the user completes the OAuth flow:

1. The OS receives the authorization code at a system-registered redirect URI (`expose://auth/callback`).
2. The OS exchanges the code for a refresh token and an access token by talking to the provider directly.
3. The refresh token is stored in the TEE (LLP 0012), non-extractable.
4. The access token is kept in a system-managed memory region that expires when the token expires.
5. The account is registered in the system account database with its metadata (account ID, email, display name, provider, granted scopes, linked apps list).

#### Scope selection

After OAuth completes, the user is asked what to sync:

```
Sync with user@gmail.com?

  ☑ Email (Gmail)
  ☑ Calendar
  ☑ Contacts
  ☐ Drive files
  ☐ Photos (Google Photos)
  ☐ Tasks
  ☐ Keep notes

    [ Continue ]
```

Scopes checked here correspond to the OAuth scopes that the OS will request at the provider. Unchecked scopes are not requested (keeping the user's privacy footprint minimal). The user can revisit this in Settings → Accounts → [Account] at any time and grant more or fewer scopes.

#### Multiple accounts per service

The framework treats multiple accounts per service as a first-class concept, not an edge case. The user can add:
- `user@personal.com` (Google, personal)
- `user@company.com` (Google, work)
- `user@secondcompany.com` (Google, second job)

Each is a distinct account with:
- Its own stable identifier (email address + provider ID)
- Its own user-editable display name ("Personal Gmail," "Work Gmail," "Consulting Gmail")
- Its own profile picture (pulled from the provider if available)
- Its own token storage
- Its own sync state
- Its own granted scopes
- Its own per-app access grants

Settings → Accounts shows all accounts grouped by provider, with a badge count per provider if there are more than one:

```
Accounts

  Google (3)
    user@personal.com               >
    user@company.com                >
    user@secondcompany.com          >

  Microsoft (1)
    user@outlook.com                >

  GitHub (2)
    @personal-username              >
    @work-username                  >

  Discord (1)
    user#1234                       >

    [ + Add Account ]
```

Apps that request account access see a picker with the list of compatible accounts. The user picks one — or multiple, if the app supports multi-account use — for each app-to-account binding.

#### Two modes: data access and identity-only

The framework supports two distinct ways apps use accounts:

**Data access mode:** the app wants to read or write data in the account.

Examples:
- A mail client wants to read, send, and delete email in your Gmail account
- A calendar app wants to read and write events in your Outlook calendar
- A photo backup app wants to upload to Google Photos

Data access requires:
- OAuth scopes appropriate to the data (`gmail.modify`, `calendar.events`, `photoslibrary.appendonly`)
- The app declares its data access needs in its manifest
- The user grants the access per app, per account, via a capability broker prompt (LLP 0021)
- The app sees a scoped token that only allows the granted scopes

**Identity-only mode:** the app wants to authenticate who the user is without accessing their data.

Examples:
- A messaging app asks "Sign in with Discord" to identify the user
- A developer tool asks "Sign in with GitHub" to get a user identity
- A game uses "Sign in with Google" for cross-device save sync

Identity-only requires:
- Minimal OAuth scopes (`openid profile email`)
- The app gets a stable user ID and maybe an email address, nothing else
- The grant is lower-friction than data access (one tap, one prompt)
- No ongoing API access — the app just gets an identity assertion

Both modes go through the same framework, so the user sees consistent account management in Settings. But the capability broker treats them differently, with identity-only grants being low-friction and data access being more carefully scrutinized.

#### Scopes, grants, and revocation

Scopes flow in three levels:

1. **OAuth scopes at the provider.** What the OS has been granted by the provider (Gmail, Calendar, Contacts, etc.). Set when the account is added, modified when the user adjusts sync settings.

2. **Per-app grants in the OS.** Which apps have been granted access to which accounts and scopes. Each grant is a lease issued by the capability broker with a specific scope list.

3. **Per-request usage.** Each API call the app makes is scoped to the grant. The token the app holds does not include scopes beyond what was granted.

Revocation cascades:
- Remove an account at the OS level → revokes all app grants against that account, revokes the OAuth token at the provider, deletes locally cached data
- Revoke an app's grant → the app can no longer access the account, but the account remains in the OS
- Remove an app → automatically revokes all its account grants
- Revoke a scope → that specific data type becomes inaccessible; other scopes continue working

#### Account audit log

Settings → Privacy → Account Activity shows a log of account-related events:

- Accounts added and removed
- Scopes granted and revoked
- Apps that accessed accounts and when
- Amount of data accessed (rough counts, e.g., "read 47 emails," "wrote 3 calendar events")
- Failed authentication attempts

The log is local-only and is not sent anywhere. It exists to help the user understand who is using their accounts and detect unexpected activity.

### Layer 3: Priority providers

Tiered by launch priority:

#### Tier 1: Launch-critical

**Google**
- Protocols: OAuth 2.0 + Google APIs (Gmail API, Calendar API, People API, Drive API, Photos API, Tasks API, Keep API)
- Data types: email, calendar, contacts, files, photos, tasks, notes
- Scopes: granular per data type
- Identity: "Sign in with Google" (OpenID Connect)
- Notes: the biggest provider globally. Must work well for Exposé to be taken seriously. Google's APIs are well-documented but their access review for sensitive scopes (Gmail modify, Drive full access) is time-consuming. We will need to go through their verification process before users can grant these scopes.

**Microsoft**
- Protocols: OAuth 2.0 + Microsoft Graph
- Data types: email (Outlook, Exchange), calendar, contacts, OneDrive, Teams, To Do, OneNote
- Scopes: granular via Microsoft Graph permissions
- Identity: "Sign in with Microsoft" (OpenID Connect)
- Notes: critical for enterprise. Microsoft Graph is a unified API so integration is cleaner than Google's fragmented API surface. Supports both personal and work/school accounts.

Launch milestone: Mail, Calendar, and Contacts apps work well with Google and Microsoft accounts.

#### Tier 2: High-value, add early

**Apple**
- Protocols: CalDAV, CardDAV, IMAP (with app-specific passwords)
- Data types: iCloud Mail, iCloud Calendar, iCloud Contacts, (Reminders, Notes via limited protocols)
- Identity: "Sign in with Apple" (OpenID Connect)
- Notes: Apple actively makes non-Apple clients harder. iCloud Drive has no third-party API at all. Mail, Calendar, Contacts work via standard protocols with app-specific passwords that the user generates at appleid.apple.com. The framework shows a clear setup flow for this; it is more friction than Google/Microsoft but workable. "Sign in with Apple" is a major OpenID Connect provider and will be used by many apps.

**GitHub**
- Protocols: OAuth 2.0 + GitHub API
- Data types: not email/calendar — GitHub itself. Repositories, issues, pull requests, gists, actions.
- Identity: "Sign in with GitHub" (OpenID Connect; widely used for developer tools)
- Notes: important for developer identity and tools. The terminal app and code editors can use authenticated API access for git operations, issue tracking, etc. Multiple GitHub accounts per user is extremely common (personal + work orgs) and the framework handles this well.

**Discord**
- Protocols: OAuth 2.0 + Discord API (limited use — mostly identity)
- Data types: identity-only in most cases; some apps use Discord for messaging integration
- Identity: "Sign in with Discord" (increasingly common for gaming and community apps)
- Notes: Discord identity is used by a growing number of third-party services, especially games and communities. Must support at least the identity-only flow.

**Proton**
- Protocols: Proton-specific OAuth + Bridge protocol for mail (IMAP via a local bridge), CalDAV, CardDAV
- Data types: ProtonMail, ProtonCalendar, ProtonContacts, ProtonDrive (limited)
- Notes: privacy-focused users. Proton's end-to-end encryption model means some data is only decryptable client-side with the user's password. Integration requires supporting the Proton Bridge protocol or equivalent. This is non-trivial but signals that Exposé genuinely supports privacy-preserving providers, not just the big ones.

#### Tier 3: Important to specific audiences

**Fastmail** — JMAP + CalDAV + CardDAV. Privacy-focused, well-designed, mature APIs. Easy to integrate.

**Yahoo** — IMAP + CalDAV + CardDAV. Still a significant US email provider.

**GitLab, Bitbucket, Codeberg** — OAuth 2.0 + respective APIs. Developer alternatives to GitHub. Lower priority than GitHub but important to specific communities.

**Slack** — OAuth 2.0 + Slack Web API. Workplace integration. Many developers' primary communication tool.

**Zoom** — OAuth 2.0. Calendar integration (join links, scheduled meetings), identity.

**Twitter/X** — OAuth 2.0. Identity provider for some third-party apps; less reliable than it was.

**Dropbox** — OAuth 2.0 + Dropbox API. File storage alternative.

**iCloud Drive** — no third-party API. Documented as a known gap; no integration possible without Apple's cooperation.

#### Custom / Other

A "Custom OAuth" option in the Add Account picker allows the user to add any OAuth 2.0 or OpenID Connect provider by supplying:
- Provider name
- Authorization endpoint URL
- Token endpoint URL
- Scopes to request
- Client ID (and optionally client secret for confidential clients)
- Protocol bindings (CalDAV URL, IMAP server, etc.) if relevant

This makes Exposé a first-class client for any standards-compliant provider. Useful for self-hosted services (Nextcloud, Mailcow, etc.), regional providers, and emerging services that are not yet in the first-party list.

### Layer 4: Local data storage

For cached account data (mail, calendar, contacts), Exposé uses **local-first storage with background sync**. This follows what the Google Calendar and Gmail apps do well on mobile — calendar events are fully cached locally so you can view and edit offline, and mail metadata + recent messages are cached so you can read and compose offline.

#### Storage model

Each account's cached data lives in a system-managed local store:

- **Mail** — per-account maildir-style store with JMAP/IMAP-derived folder hierarchy. Message bodies cached for a configurable window (default: last 30 days + explicitly flagged). Attachments cached on demand.
- **Calendar** — per-account SQLite database with event data, recurrence rules, reminders. Full event body cached. Calendar subscriptions supported.
- **Contacts** — per-account SQLite database with vCard-compatible fields. Full contact records cached.
- **Files** — metadata cached; file contents cached on demand or on explicit "make available offline"
- **Photos** — metadata cached; thumbnails cached; full-resolution on demand

All stores live on the `store` partition (LLP 0066) encrypted via fscrypt with per-user keys. The data is accessible to the system services that own the store (Mail service, Calendar service, Contacts service) but not to arbitrary apps.

#### Sync strategy

Each account type has a sync strategy appropriate for the provider and data type:

- **Push mail** via IDLE (IMAP) or push notifications (JMAP, Gmail API, Exchange) when the connection is live
- **Pull mail** on a schedule for connections that don't support push
- **Calendar** syncs on change notifications when available, otherwise on a ~15-minute schedule
- **Contacts** sync on change notifications or ~hourly
- **Files** sync on demand (pull) or on local change (push)

Sync runs as a system service with its own process. It respects the device's power state (no aggressive syncing on low battery), interaction mode (slow down in Attentive/Dormant modes per LLP 0063), and the user's configured data policy (Wi-Fi only, limited cellular, etc. per LLP 0040).

#### Why local-first

1. **Offline use.** You can read your email, see your calendar, and check contacts without network. Basic phone functionality should not require connectivity.
2. **Privacy.** Data lives on your device, not in app-specific cloud silos where a third-party mail app caches your emails on its own servers.
3. **Speed.** Local access is near-instant. Remote API calls add latency that users feel.
4. **Consistency.** Multiple apps accessing the same email account see the same cached state rather than each making its own API calls and getting different rate-limited views.

#### Storage budgets

Cached account data can be significant. A power user with 5 years of Gmail history (~10 GB) plus an Exchange work mailbox (~5 GB) plus iCloud calendar (~100 MB) plus Google Photos (~50 GB if fully cached) is a lot of data.

The framework enforces budgets:
- Default cache window for mail: last 30 days of messages + flagged/starred messages forever + everything in the user's current view
- Default cache window for attachments: cached on open, evicted LRU
- Default cache for photos: thumbnails always, full-res on demand, evicted LRU
- User-configurable via Settings → Accounts → [Account] → Storage

When storage is low, the system evicts cache data automatically. Sync metadata is preserved so that re-caching is easy on the next sync.

### Layer 5: System services consuming accounts

The first-party apps (Mail, Calendar, Contacts, Files, Photos) consume the linked accounts through the framework without any app-level account management UI of their own:

#### Mail app

- Shows a unified inbox across all email accounts (configurable)
- Per-account folders in a sidebar
- Composes from any account (user picks at compose time)
- Respects account-specific signatures, aliases, and send-from addresses
- Thread view works across accounts (optional)
- Search across all accounts

No per-account sign-in flow inside the Mail app. If the user wants to add a new email account, Settings → Accounts → Add → Google (or whatever). The Mail app just picks up the new account automatically.

#### Calendar app

- Shows events from all calendar accounts in a unified view
- Color-coded per calendar
- Per-calendar visibility toggles
- Creates events in a user-selected default calendar (configurable, picked at event creation if needed)
- Respects account-specific time zones, working hours, availability settings

#### Contacts app

- Unified contact list with per-account color/label
- Duplicate detection across accounts (suggest merge)
- Creates contacts in the default account
- Respects each account's field schema (Exchange has different fields than Google)

#### Files app

- Shows cloud storage accounts as top-level sources (alongside "On This Device")
- Each account shows its folder hierarchy
- Documents can be made "available offline" for caching
- Search across accounts

#### Photos app

- Shows linked photo providers (Google Photos, iCloud Photos, etc.) as sources
- Optionally merges into a unified library view
- Face recognition and search (on-device, LLP 0025)

Third-party apps (when any exist post-launch) request account access through the capability broker. At launch, only Exposé's own apps exist, and they have implicit access to the accounts via the system (no per-app prompting).

### Layer 6: Third-party app API

When third-party apps exist, they use the framework via the Expo SDK:

```tsx
import { Accounts } from '@expose/accounts';

// Request an email account for a mail client
const account = await Accounts.request({
  type: 'email',
  providers: ['google', 'microsoft', 'apple', 'proton', 'generic-imap'],
  scopes: ['mail.read', 'mail.send'],
  multiple: false, // single account
});

if (account) {
  // account.id, account.emailAddress, account.displayName, account.provider
  // Use account.token for API calls, or use Mail.getMessages(account, ...)
}

// Identity-only mode
const identity = await Accounts.signIn({
  providers: ['google', 'github', 'discord'],
  mode: 'identity-only',
});

if (identity) {
  // identity.userId, identity.emailAddress (if in scope)
}
```

The request triggers a capability broker prompt if the app doesn't already have the capability granted. The user sees which accounts are compatible and which scopes will be granted, then accepts or denies.

For data access, the app does not get the raw OAuth token (which could be stored and exfiltrated). Instead, the app gets a scoped handle that it passes to system APIs (like `Mail.getMessages(handle, ...)`). The system performs the API calls with its stored token and returns results to the app. The token itself never leaves the system boundary.

This is an important security property: a compromised app cannot steal tokens. It can only do what the scoped handle allows it to do while the grant is active.

For identity-only mode, the app gets a signed ID token containing the user ID and email (if in scope). The token is short-lived and does not grant ongoing data access.

### Layer 7: Pulling linked accounts from the Expo cloud

Expo's existing web account system lets users link Google, GitHub, and other accounts to their Expo account. Those links live in Expo's cloud.

When a user signs into an Exposé device with an Expo account that has linked accounts in the cloud, the device offers to propagate them:

```
We noticed linked accounts in your Expo account.
Do you want to add them to this device?

  ☑ user@gmail.com (Google)
  ☑ @username (GitHub)
  ☐ user@work.com (Microsoft)

    [ Add selected ]    [ Skip ]

You can add or remove accounts anytime from Settings → Accounts.
```

Default checkmarks on for accounts that are likely useful (Google, GitHub), off for work accounts that might be sensitive (Microsoft), but the user can override. Nothing is added without explicit confirmation.

**Why not auto-pull:** Auto-propagating accounts would violate least surprise and risk leaking personal accounts onto work devices (or vice versa). Explicit opt-in is one extra tap that builds trust.

**Why offer at all:** For most users who linked their Google account to Expo, it's the same account they want on their phone anyway. The offer saves them from redoing the OAuth flow on every new device.

**Re-propagation on subsequent devices:** The same offer appears on each new Exposé device the user signs into. The list is not permanently committed — removing an account on one device does not remove it from the cloud link or from other devices.

### Layer 8: Security and privacy

**Token storage:**
- Refresh tokens (long-lived) are stored in the TEE (LLP 0012) and never leave the secure world
- Access tokens (short-lived, hours) are kept in a system-managed memory-only region
- When the device reboots, all access tokens are discarded and re-requested from refresh tokens on demand

**OAuth browser:**
- A dedicated system surface, not a WebView owned by any app
- Separate process with its own sandbox
- Shows the URL bar prominently so the user can verify they are on the real provider
- Supports all modern authentication flows: password + 2FA, WebAuthn, passkey, hardware security keys
- Cannot be scripted or tampered with by any app
- After the flow completes, the browser is dismissed and its process is terminated

**Per-app isolation:**
- Each app's grants are independent. Revoking app A does not affect app B.
- Apps cannot see which other apps have access to which accounts.
- Apps cannot enumerate accounts the user has added that the app has not been granted access to.

**Audit log:**
- Every access is logged locally for user review
- Logs are not sent anywhere
- User can see granular usage per app per account

**Revocation cascades:**
- Removing an account → revokes all app grants → revokes OAuth token at the provider → deletes cached data
- Removing an app → revokes all its grants → OAuth tokens at providers remain intact (the user may still have other apps using them)
- Changing an account password at the provider → the refresh token becomes invalid → the OS surfaces a re-auth prompt the next time sync runs

**Sign-out of an Exposé account:**
- Short-term: delete all locally cached sync data (settings sync metadata, continuity records, IAP entitlement cache)
- Long-term: offer backup to a user-selected location before deletion
- App-linked accounts (Google, Microsoft, etc.) are **not** removed by signing out of the Exposé account. They are managed separately. Signing out of Exposé does not log you out of Gmail.

**Encryption at rest:**
- All cached account data lives on the `store` partition (LLP 0066) encrypted via fscrypt
- Keys are tied to the user's device authentication
- An attacker with physical access cannot read cached mail, calendar, or contacts without the user's passcode / biometric

### Layer 9: Integration with other Exposé subsystems

**LLP 0021 capability broker:** Every account grant is a broker-managed capability. Apps declare what they need; users approve; the broker issues scoped leases. Revocation uses the broker's lease teardown mechanism.

**LLP 0022 cross-device continuity:** Accounts are synced across the user's Exposé devices via the Exposé account system. An account added on one device can be propagated to another (via the explicit offer flow).

**LLP 0069 agent-native OS:** Accounts are part of the semantic substrate. An agent with `system.inspect` can see that the user has Google/Microsoft/etc. accounts, and can request access to specific data through the same capability mechanism apps use. User handoff is required for first access to an account the agent has not previously used.

**LLP 0070 notifications:** Email, calendar, and messaging notifications from linked accounts flow through the standard notification pipeline. Push delivery uses the account's native push mechanism where possible (Gmail push, Exchange push, JMAP push), falls back to polling elsewhere.

**LLP 0076 IAP:** Subscription entitlements are tied to the Exposé account, not to individual third-party accounts. A subscription is active on any device where the user is signed in with the same Exposé account.

**LLP 0028 messaging:** Uses the account framework for linked accounts (Discord, Slack, iMessage via the Expose Messages protocol).

## Implementation plan

### Phase 1: Account framework foundation (Step 21-22 timeframe)

- [ ] System account database schema and API
- [ ] TEE integration for refresh token storage (depends on LLP 0012)
- [ ] Privileged secure OAuth browser surface
- [ ] OAuth client implementation (standards-compliant OAuth 2.0 + OIDC)
- [ ] Account registration, listing, removal APIs
- [ ] Multiple-account support as first-class
- [ ] Audit log

### Phase 2: Exposé account (Step 21-22 timeframe)

- [ ] Expo account integration — reuse Expo's existing account infrastructure
- [ ] Sign-in flow in first-run setup (with prominent skip path)
- [ ] Settings sync service
- [ ] IAP entitlement sync (connects to LLP 0076)
- [ ] Continuity pairing (connects to LLP 0022)
- [ ] Installation sync
- [ ] Sign-out: delete local cache (short-term)

### Phase 3: Tier 1 providers — Google and Microsoft (Step 22 timeframe)

- [ ] Google OAuth integration
- [ ] Google API clients: Gmail API, Calendar API, People API, Drive API
- [ ] Microsoft OAuth integration
- [ ] Microsoft Graph client: mail, calendar, contacts, OneDrive
- [ ] "Sign in with Google" and "Sign in with Microsoft" identity flows
- [ ] Google verification for sensitive scopes (long-lead; start the process early)

### Phase 4: Mail, Calendar, Contacts apps with account integration (Step 22-23 timeframe)

- [ ] Mail service (local IMAP/JMAP/Exchange/Gmail-API cache)
- [ ] Mail app UI with multi-account support
- [ ] Calendar service (local event cache)
- [ ] Calendar app UI with multi-calendar support
- [ ] Contacts service (local contact cache)
- [ ] Contacts app UI with multi-account support
- [ ] Default app selection in Settings
- [ ] Notification integration (LLP 0070)

### Phase 5: Tier 2 providers (Step 23-24 timeframe)

- [ ] Apple (iCloud CalDAV/CardDAV/IMAP with app-specific passwords)
- [ ] "Sign in with Apple" identity flow
- [ ] GitHub OAuth + GitHub API client
- [ ] "Sign in with GitHub" identity flow
- [ ] Discord OAuth (primarily identity-only)
- [ ] "Sign in with Discord" identity flow
- [ ] Proton integration (Proton Bridge protocol research + implementation)

### Phase 6: Cross-device linked account propagation (Step 23+ timeframe)

- [ ] Query Expo account for linked accounts
- [ ] Offer dialog on new device sign-in
- [ ] Explicit propagation with user consent

### Phase 7: Generic OAuth and custom providers (Step 24+ timeframe)

- [ ] Custom OAuth provider configuration UI
- [ ] Generic CalDAV/CardDAV/IMAP/JMAP clients usable with any compliant provider
- [ ] Self-hosted service integration documentation (Nextcloud, Mailcow, etc.)

### Phase 8: Tier 3 providers and expansion (Step 24+ timeframe, ongoing)

- [ ] Fastmail (JMAP)
- [ ] Yahoo (IMAP/CalDAV/CardDAV)
- [ ] GitLab, Bitbucket, Codeberg
- [ ] Slack, Zoom, Dropbox
- [ ] Others as demand emerges

### Phase 9: Cloud backup and safe sign-out (future RFC)

- [ ] Backup flow before Exposé account sign-out
- [ ] User-selectable backup target (Expo cloud, user-owned storage)
- [ ] Restore flow on new device
- [ ] This is a future LLP — see Open Questions

## Open questions

1. **Cloud backup RFC.** Long-term sign-out should offer backup before deleting local data. This is a separate RFC (probably next). What does Exposé's backup model look like? End-to-end encrypted, user-selected storage location, Expo-operated optional? Lots of design space.

2. **iCloud Drive access.** Apple provides no third-party API. Users with significant iCloud Drive usage cannot access their files from Exposé. Documented as a known limitation. Is there a workaround (e.g., a macOS companion app that syncs iCloud Drive to a user-accessible location)?

3. **Proton Bridge implementation.** Proton's end-to-end encryption model means some data is only decryptable client-side. The "Proton Bridge" is an app that runs locally and decrypts data for standard IMAP/SMTP clients. Do we embed Proton Bridge logic into Exposé's mail service, or require users to run Bridge on a separate device? The former is better UX but requires engaging with Proton for API or source access.

4. **Default account conflicts.** If a user has multiple accounts and multiple apps want a "default" mail account, what happens when different apps want different defaults? User picks per-app? Single global default? Probably per-app with a global default as fallback.

5. **Account sync frequency under power constraints.** LLP 0017 and LLP 0063 define aggressive power saving. How often do mail accounts sync when the phone is in Attentive or Dormant mode? Push delivery (Gmail, Exchange) is cheap; polling is expensive. Need concrete policies.

6. **Shared accounts.** Can two users share an Exposé device and each have their own set of linked accounts? This depends on multi-user support, which is a future concern. For now, one user per device, but the framework should not paint itself into a corner.

7. **Device transfer.** When a user sells or gives away their Exposé device, signing out and wiping is the obvious flow. Is there a "factory reset with no data recovery possible" option that deletes both local and Expo cloud data?

8. **Rate limit handling.** Google and Microsoft APIs have rate limits. When the user is actively syncing and hits a limit, what's the UX? Silent backoff? Error? Notification? Need clear policy.

9. **Offline account operations.** If the user composes an email offline, it queues for sending. If they edit a calendar event offline, it queues for update. Conflict resolution when sync resumes and the server has changed in the meantime — LWW? Merge? Ask the user? Per-provider answer.

10. **Developer account type registration.** In the future, third-party apps may want to register new account types (e.g., a decentralized identity provider). Does the framework allow this, and if so, what are the security rules?

11. **Credentials import from other platforms.** Moving from Android or iOS, the user may want to import their existing accounts rather than re-adding each one. Can we read the Android AccountManager or iOS Keychain? Probably not directly (different security models) but there may be paths via OAuth account handoff.

12. **Kids and restricted accounts.** If a child has an Exposé account under family sharing, are there restrictions on what accounts they can add? Probably yes — parental controls should allow/deny specific providers. Out of scope for v1 but worth noting.

## Commitment tests

1. **Exposé account is truly optional.** Test: a freshly set up device with no Exposé account sign-in can perform every core function (make calls, send SMS, use built-in apps, install apps from the Directory, connect to Wi-Fi, use Bluetooth, access camera, etc.). No feature is gated behind signing in.

2. **Multiple accounts per service work cleanly.** Test: adding three Google accounts and three GitHub accounts produces a clean, usable Settings → Accounts UI. Apps requesting an account see a picker with all three. Each account maintains its own independent state.

3. **OAuth flows happen in the privileged browser, not app WebViews.** Test: attempting to initiate OAuth from an app that tries to use its own WebView is blocked by the capability broker.

4. **Refresh tokens never leave the TEE.** Test: inspecting the system account database shows only opaque references to TEE-stored tokens, never the tokens themselves.

5. **Per-app revocation works.** Test: revoking app A's access to a Google account immediately blocks app A's in-flight API calls and makes future calls fail. Does not affect app B.

6. **Sign-out of Exposé account deletes local cache.** Test: after sign-out, no Exposé account metadata, settings sync state, or continuity data remains on the device.

7. **Linked-account propagation is opt-in.** Test: signing into an Exposé account with linked Google + GitHub accounts in the cloud shows the offer dialog. Tapping Skip adds nothing. Tapping Add Selected adds only checked items.

8. **Offline access works.** Test: disconnect network, open Mail app, see cached emails. Open Calendar, see cached events. Compose an email and have it queue for later sending.

## References

- LLP 0002: Expose OS Architecture
- LLP 0004: Architecture Principles ("your device, your rules")
- LLP 0012: Hardware Security TEE
- LLP 0021: Capability Broker and System Service Model
- LLP 0022: Cross-Device Continuity
- LLP 0028: Messaging
- LLP 0040: Networking Stack (metered network policy)
- LLP 0066: Filesystem and Partition Layout (storage, encryption)
- LLP 0069: Agent-Native Operating System
- LLP 0070: Notifications
- LLP 0076: In-App Purchases (entitlement sync depends on Exposé account)
- OAuth 2.0: https://oauth.net/2/
- OpenID Connect: https://openid.net/connect/
- Google API scopes: https://developers.google.com/identity/protocols/oauth2/scopes
- Microsoft Graph permissions: https://docs.microsoft.com/en-us/graph/permissions-reference
- Apple iCloud CalDAV/CardDAV: https://support.apple.com/guide/security/icloud-data-security-overview-sec3cac31b11/web
- JMAP: https://jmap.io/
- Proton Bridge: https://proton.me/mail/bridge
