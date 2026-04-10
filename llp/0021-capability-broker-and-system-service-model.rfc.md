# LLP 0021: Capability Broker and System Service Model

**Type:** RFC
**Status:** Draft
**Systems:** Security, Runtime, System Services, SDK
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-08
**Revised:** 2026-04-10
**Related:** LLP 0002, LLP 0009, LLP 0013, LLP 0014, LLP 0020, LLP 0026

## Summary

This RFC defines how Expose grants and enforces access to system services.

The core design is a three-layer capability model:

1. **Declaration** in the signed capability manifest
2. **Persistent grant policy** stored by the system
3. **Runtime capability lease or handle** used for a specific operation or session

The capability broker is the **control plane**. It owns prompts, persistent grants, revocation, audit logs, and privileged-role approval. System services are the **data plane**. They enforce access locally using Binder caller identity plus broker-issued scoped leases and handles.

This produces the user experience Expose wants:

- very little approval at install time
- important decisions made in context at runtime
- picker-first access for photos, contacts, and files
- iOS-like permission UX without as many broad, confusing grants
- special handling for unusually powerful roles such as keyboards, accessibility services, and always-on VPN

## Motivation

Expose already has several pieces of the story:

- LLP 0009 defines signed capability manifests in the package format
- LLP 0013 defines Binder as the service IPC layer
- LLP 0020 defines trust tiers and distinguishes ordinary permissions from privileged entitlements

What is still missing is the operational model:

- what a capability actually is
- what is declared at install time versus granted at runtime
- how Binder caller identity and capability checks interact
- how revocation works while an app is running
- how special access roles are issued and re-checked
- how the user-facing permission system stays understandable

Expose should not copy either extreme:

- **Android's historical model** of broad manifest declarations plus install-time or coarse runtime approval
- **Ad hoc per-service prompting** with no explicit capability object model beneath it

The system should instead be explicit internally while staying simple externally:

- users see contextual prompts and clear settings
- developers use straightforward SDK calls
- the OS enforces revocable, scoped authority objects rather than ambient permission bits

## Design

### 1. What a capability is

In Expose, a capability is **not just a permission bit**.

It is the combination of:

1. a **declared request class** in the signed package metadata
2. a **grant record** saying what the user or system has allowed
3. a **runtime lease or handle** giving the app authority to perform a specific operation now

This distinction matters:

- the manifest says what the app may ask for
- the policy database says what has been approved
- the lease or handle is what the service actually enforces

The runtime lease or handle is the real enforcement primitive.

Most app developers should not manually manage raw capability tokens. In normal SDK use, the app calls a system API, the broker mediates if needed, and the service attaches or validates the lease behind the scenes. The main exception is **object-style capabilities** such as a picked photo handle or imported file handle, which naturally surface as returned objects in app code.

### 2. Capability classes

Expose should model four broad classes of access.

#### 2.1 Ordinary runtime permissions

Examples:

- camera
- microphone
- notifications
- location
- bluetooth
- broad photos access
- broad contacts access

These are user-controlled powers that are usually granted in context at runtime.

#### 2.2 Brokered object access

Examples:

- selected photos returned by the system photo picker
- selected contacts returned by the contact picker
- imported files or exported-file destinations
- share-sheet attachments

These should be the preferred path whenever possible. They are narrower, easier for users to understand, and often eliminate the need for a broad permission entirely.

Brokered object access also includes **user-mediated handoff** between apps. The object capability is not freely transferable by the source app; the broker or system surface re-mints authority for the target app during a system-owned handoff flow.

Brokered object access comes in two forms:

- **ephemeral brokered access** for the current chooser or picker flow, typically expiring quickly and not requiring manifest declaration
- **durable brokered access** that remains usable across launches or until explicit revocation, which does require manifest declaration because it broadens the app's lasting authority profile

#### 2.3 Regulated background modes

Examples:

- audio playback
- background recording / long-form microphone capture
- location tracking
- VoIP wake and incoming-call handling
- bluetooth or external-accessory communication
- system-scheduled background fetch
- background processing while charging and idle

These are OS-defined execution modes, not a generic permission to keep running. Expose supports only a closed set of named background modes. There is no catch-all `background execution` entitlement.

#### 2.4 Privileged entitlements

Examples:

- keyboard replacement
- accessibility service
- always-on VPN
- system assistant wake-word activation
- device administration or enterprise control surfaces

These are not ordinary first-use permissions. They are special system roles with dedicated approval flows.

### 3. Declaration model

Every installable app version includes a signed capability manifest as defined in LLP 0009.

The capability manifest declares:

- direct-access capability families the app may request later
- durable brokered access families the app may request
- regulated background modes the app may use
- privileged entitlements and special roles the app may request
- rationale strings for user-visible access

Expose should keep install-time approval minimal.

Rules:

- the user is usually **not** asked to approve ordinary permissions during install
- install UI may disclose especially powerful declared roles, but approval happens later in context
- an app cannot request direct subsystem access, durable brokered access, a privileged role, or a regulated background mode it did not declare
- an update that broadens the declared capability contract must trigger renewed review before the broader access becomes effective

Expose should distinguish **direct access** from **user-mediated brokered access**:

- invoking a system-owned picker, import/export panel, share sheet, or equivalent broker-owned chooser does **not** require declaring the broad underlying data domain in advance
- directly browsing the photo library, contacts database, filesystem domain, or long-lived device feature does require declaration
- persistent object handles or selected-item grants that remain usable across launches count as **durable brokered access** and must be declared
- a subsystem may expose a declaration-free foreground path while still requiring a declared regulated background mode for an exceptional delayed-completion path; LLP 0085's clipboard write continuation uses this pattern
- privileged entitlements always require declaration

This keeps the manifest as a meaningful contract without turning install into a wall of worthless consent.

### 4. Grant model

The capability broker maintains persistent grant records.

Grant records are keyed by:

- installed app identity
- capability class
- scope
- optional resource subset
- grant state

Common scopes include:

- `one_time`
- `while_using`
- `always`
- `selected_items`
- `foreground_only`
- `approximate`
- `precise`

Not every capability uses every scope. Expose should avoid presenting irrelevant choices just because the system can represent them.

Regulated background modes are **not** represented by a generic background scope bit. They are modeled separately as named mode grants with mode-specific semantics.

The rule is:

- the OS stores rich policy internally
- the prompt only shows the smallest set of choices that matters for this resource

### 5. Picker-first access

Expose should reduce permission complexity by preferring brokered pickers over broad grants.

#### Photos

Default path:

- app launches the system photo picker
- user selects specific items
- app receives handles for those items

Broad library access remains available, but it should be a separate escalation path rather than the default.

If an app wants durable reuse of selected assets across launches, that durable brokered access must be declared in the capability manifest.

#### Contacts

Default path:

- app launches the system contact picker
- user selects one or more contacts
- app receives scoped contact handles or snapshots

Many apps need "pick a person," not "read the user's entire address book."

If an app wants durable reuse of selected contacts across launches, that durable brokered access must be declared in the capability manifest.

#### Files

Default path:

- app launches import/export panels
- app receives transient file handles by default

This should be the standard way for apps to move data in and out of their sandbox.

Persistent bookmarks are a deliberate escalation path. They count as durable brokered access and must be declared in the capability manifest.

#### Location

Default path:

- first ask for foreground location while the app is visibly in use
- only ask for background location later if the app has a legitimate ongoing need

This mirrors iOS's general shape but should be presented more directly.

The design goal is not cleverer prompts. It is fewer broad prompts overall.

An important consequence is:

- `Photos.presentPicker()` or `Contacts.presentPicker()` should be usable without first declaring full-library or full-database access
- declaration is reserved for direct, durable, broader, or background-capable access

### 6. Architecture: broker as control plane, services as data plane

All app-to-service and service-to-service calls use Binder, per LLP 0013.

The enforcement model is split cleanly:

#### Capability broker responsibilities

- persistent grant storage
- system-owned permission prompts
- prompt-eligibility checks based on app state and user action
- privileged-entitlement approval flows
- audit logs and "last used" records
- revocation
- lease issuance
- policy evaluation against app trust tier and declaration state

#### System service responsibilities

- derive caller identity from Binder
- validate lease or handle scope locally
- enforce resource-specific policy
- terminate active sessions when leases are revoked
- never trust app-supplied identity strings as authorization input

The broker should not sit on the hot path for every privileged operation. That would centralize too much failure and latency.

#### Prompt eligibility

Ordinary permission prompts must be tightly gated.

Rules:

- the broker may present an ordinary permission prompt only when the requesting app is foreground-visible
- the prompt must be causally tied to an active user gesture or a clearly user-initiated flow
- background apps do not get to surprise the user with ordinary permission prompts
- if a background request lacks prior authority, the request fails or is deferred until the app returns to foreground and asks again in context
- Special Access flows may deep-link into a dedicated approval screen, but they still must be system-owned and visually distinct from ordinary prompts

The pattern is:

1. app calls a system service over Binder
2. service derives the caller from Binder UID and install record
3. if the request lacks a valid lease or handle, the service asks the broker to resolve policy
4. if the request is prompt-eligible, the broker may present a system prompt; otherwise it denies or defers
5. if approved, the broker issues a scoped lease
6. the service enforces future requests locally using that lease plus Binder caller identity

This keeps policy centralized without making the whole OS dependent on a single permission round-trip for every call.

### 7. Binder caller identity and lease validation

Binder caller identity is the canonical root of service-side authorization.

For every sensitive service request:

- the service obtains caller UID and PID from Binder
- the service maps that caller to the installed app identity
- the service evaluates any provided lease or object handle against that caller

The caller never gets to assert "I am app X" as an authority claim. Binder says who the caller is.

Every lease should be bound to:

- app install identity
- Binder UID
- target service or interface
- resource scope
- constraints
- expiry time or session lifetime
- grant generation or revocation state

This means a leaked lease reference is not sufficient by itself. The service still checks that the Binder caller is the app the lease was minted for.

The broker maintains a monotonic **grant generation** for each revocable grant domain. Any material change to a grant increments that generation.

Local enforcement is only acceptable with a freshness contract:

- every lease carries the grant generation it was minted against
- every lease also has a hard expiry
- services that validate locally must subscribe to broker revocation events for the grants they are currently honoring
- if a service loses that revocation subscription, it must stop trusting cached lease validation and fall back to synchronous broker validation or fail closed

Authenticated lease blobs without a revocation channel are not sufficient for safety-sensitive access on their own.

Expose should treat the exact wire format as an implementation detail. The default representation should be an **opaque broker-issued capability reference**. Services may validate that reference through cached broker state, authenticated lease metadata, or another efficient mechanism. The important design point is the binding, not whether the on-wire bytes are an integer handle or a compact authenticated blob.

### 8. Runtime leases and object handles

Runtime authority should usually be short-lived and scoped.

Examples:

- a camera preview session lease valid while the app is foregrounded
- a microphone recording lease valid for one active session
- a foreground location lease
- a transient handle to three photos selected from the picker
- a persistent file bookmark approved through an import panel

Object handles are capabilities too. They should behave like narrowed authority objects, not like reopened ambient access to a whole subsystem.

The SDK should surface these naturally:

- ordinary permissioned APIs look like ordinary APIs
- picker flows return handles or objects
- escalation to broader access is explicit

#### Broker-mediated delegation

Cross-app handoff is part of the base model, but it must be broker-mediated.

Rules:

- app A cannot simply pass its own lease or object handle to app B and expect it to work
- user-mediated handoff flows such as Share, Open In, import-from-app, and similar chooser surfaces are owned by the broker or another system surface
- in those flows, the system validates app A's authority to the source object, then mints a **new derived handle** for app B
- app B receives authority only to the object or subset explicitly handed off, not app A's broader access
- the target app never relies on app A's Binder identity after the handoff; it uses its own derived handle and Binder identity
- standard handoff flows mint **transient** derived handles by default
- if a flow would mint **durable** derived access for app B, the broker must verify that app B's signed manifest declares the relevant durable brokered access family
- durable derived access also requires an explicit user-visible durable-import step; without that, the broker must mint only a transient handle or deny the request

This keeps common app-to-app workflows first-class without making capabilities ambient or freely transferrable.

### 9. Revocation model

Revocation must work while the app is running.

When a user changes a grant or the system revokes access:

- future lease issuance is denied immediately
- existing leases become invalid
- relevant services are notified

Revocation semantics must be consistent across services:

- a grant-generation change invalidates all leases minted against the older generation
- services with active safety-sensitive sessions must receive revocation callbacks immediately
- stateless operations may use local validation caches only until lease expiry, and the default maximum expiry for such leases should be 30 seconds unless a service-specific RFC shortens it

Service behavior should be:

- **stateless operations** fail on the next call
- **active streams or sessions** are terminated promptly
- **background work** loses authority at the next checkpoint, or immediately if safety-sensitive

This matters most for:

- camera
- microphone
- location
- keyboard
- accessibility
- VPN

For picker-based resources, revocation is narrower:

- broad browsing access is revoked immediately
- already issued handles remain valid only within their documented lifetime
- persistent handles or bookmarks can be revoked individually from settings

For safety-sensitive live sessions such as camera, microphone, location, keyboard, accessibility, and VPN:

- revocation should terminate the active session immediately, not at some later lazy checkpoint
- if the service cannot confirm revocation freshness, it must pause or tear down the session rather than continue optimistically

The system should not promise impossible retroactive guarantees such as "bytes already read are unread now." It should promise that authority disappears promptly and mechanically once revoked.

### 10. Privileged entitlements and special access

Privileged entitlements are handled through dedicated system-owned flows, not ordinary first-use prompts.

Flow:

1. the app declares the entitlement in its signed capability manifest
2. the app or user initiates an enable flow
3. the broker presents a dedicated approval UI explaining the power clearly
4. if approved, the broker records a persistent special-access grant
5. the relevant service re-checks the grant on bind, start, and after updates

Examples:

- keyboard replacement
- accessibility service
- always-on VPN
- system assistant wake-word activation

Rules:

- privileged entitlements are never silently granted based on trust tier alone
- trust tier from LLP 0020 changes eligibility and friction according to the baseline policy below
- some entitlements have system-wide exclusivity or clear active-owner indicators

Examples of exclusivity:

- one active default keyboard at a time
- multiple VPNs may be active simultaneously (see LLP 0084)
- one active wake-word assistant provider at a time

#### Closed set of regulated background modes

Regulated background modes are governed separately from Special Access entitlements.

The supported mode families are:

- background task completion
- audio playback
- background recording / long-form microphone capture
- location tracking
- VoIP wake and incoming-call handling
- silent push wake for targeted refresh
- bluetooth or external-accessory communication
- system-scheduled background fetch
- background processing while charging and idle

Rules:

- there is no generic `background execution` or `keep alive` grant
- apps receive only the specific modes they declare
- each mode uses OS-defined semantics and time or power limits consistent with LLP 0017
- background fetch and background processing are system-scheduled, not app-scheduled
- audio, location, Bluetooth, and similarly continuous modes require visible system indicators while active
- background recording additionally depends on the related microphone permission and an active recording lease
- background recording may only continue from a recording session the user explicitly started while the app was foreground-visible; it may not begin silently from background execution
- adding a new background mode requires revising this RFC or a successor RFC

Regulated background modes are available to signed apps regardless of trust tier by default, but they do **not** all use the same approval model. Some are declaration-only OS scheduling policies; others require runtime permission escalation or explicit enablement.

#### Mode-specific approval semantics

| Mode | Approval model |
|------|----------------|
| Background task completion | Declaration only. No permission-style prompt. Grants only a bounded completion window for user-initiated in-progress work already started in foreground, consistent with LLP 0017's short completion budget. This covers cases such as finalizing a clipboard write after the user tapped Copy, finishing an export/share handoff, or flushing other foreground-started work that needs a brief post-background completion window. |
| Audio playback | No separate permission prompt. Granted by declaration plus active user initiation of playback. Visible system indicator and media controls while active. Subsystem-specific policies such as LLP 0026's `background-audio` mode live under this family. |
| Background recording / long-form microphone capture | Requires declaration plus ordinary microphone permission and a recording session started explicitly while foreground-visible. Persistent microphone indicator while active. Subject to audio-policy duration limits and periodic re-confirmation for unusually long recordings; cannot silently start from background execution. LLP 0026's `background-recording` mode lives under this family. |
| Location tracking | Requires declaration plus ordinary location permission, then an explicit escalation path to background location or a narrower subsystem-specific lease. Visible system indicator while active. LLP 0026's `background-navigation` mode lives under this family through its active-trip lease model. |
| VoIP wake and incoming-call handling | Requires declaration plus app eligibility for calling or messaging use. No generic perpetual prompt; wake handling is tied to user-configured account enablement, notifications, and OS call surfaces. LLP 0026's `realtime-communication` mode lives under this family. |
| Silent push wake for targeted refresh | Declaration only. No permission-style prompt. The OS may grant a short wake window in response to a validated silent push for targeted refresh, subject to broker policy, push quotas, and the same bounded execution expectations as LLP 0017. |
| Bluetooth or external-accessory communication | Requires declaration plus the relevant Bluetooth or accessory permission. Long-running active sessions must remain visible to the user. |
| System-scheduled background fetch | Declaration only. No permission-style prompt. OS may schedule it opportunistically, and the user can disable background refresh per app in Settings. |
| Background processing while charging and idle | Declaration only. No permission-style prompt. OS may run it only under charging and idle constraints, and the user can disable it per app in Settings. |

This keeps the background model close to LLP 0017's iOS-style approach instead of turning every background mode into another prompt family.

#### Baseline eligibility policy

The following baseline policy applies unless a later RFC tightens it for a specific subsystem.

| Entitlement | Tier 1 self-signed | Tier 2 identity-bound | Tier 3 directory-verified | Tier 4 system/OEM |
|------------|--------------------|-----------------------|---------------------------|-------------------|
| Keyboard replacement | Allowed with explicit advanced-user confirmation | Allowed | Allowed | Allowed |
| Always-on VPN | Allowed with explicit advanced-user confirmation | Allowed | Allowed | Allowed |
| Accessibility service | Allowed only with explicit advanced-user override | Allowed | Allowed | Allowed |
| System assistant wake-word activation | Not allowed by default | Allowed only with explicit advanced-user override | Allowed with explicit advanced-user confirmation | Allowed |
| Device administration / enterprise control | Not allowed by default | Allowed only under managed-device or work-profile policy | Allowed only under managed-device or work-profile policy | Allowed |

Interpretation:

- **Allowed** means available through the normal Special Access flow
- **Allowed with explicit advanced-user confirmation** means a stronger warning path than the normal Special Access flow
- **Allowed only with explicit advanced-user override** means hidden behind an expert-facing override and stronger persistent warnings
- **Not allowed by default** means ordinary consumer installs cannot obtain that role without managed policy or stronger platform trust

### 11. User-facing model

Expose should follow the best parts of iOS's permission UX while trying to be less confusing.

#### Prompting rules

- ask in context, at the moment the app tries to do the thing
- keep the prompt system-owned and visually consistent
- show only the choices that actually matter for that resource
- prefer narrow grants before broad ones
- do not surface ordinary permission prompts from background execution
- if a background-capable feature needs new authority, escalate through a foreground return path or Settings rather than a surprise background prompt

#### Settings surfaces

Expose should provide:

- a **per-app** permissions page
- a **per-capability** page listing apps with access
- a **Special Access** section for privileged entitlements
- usage history such as "last used camera 2 minutes ago"
- review and revocation for selected-item grants where practical

#### Domain defaults

- **Camera / microphone:** foreground, in-context prompt, persistent indicator while active
- **Background recording:** explicit foreground start, persistent microphone indicator while active, may continue only while a live recording session remains active, and long-form sessions are subject to re-confirmation under the audio policy
- **System assistant wake-word:** dedicated system-owned special access, explicit opt-in, persistent indicator while enabled, ordinary microphone indicator once active capture begins
- **Photos:** system picker first, full library only as explicit escalation
- **Contacts:** contact picker first, full contacts only as explicit escalation
- **Files:** import/export panels and persistent bookmarks instead of broad filesystem visibility
- **Location:** foreground first, background only as a second-step request
- **Notifications:** simple first-use prompt

The platform should be opinionated here. If the default API path encourages narrow access, the permission model becomes simpler without losing power.

### 12. Relationship to trust tiers

This RFC depends on LLP 0020's trust model.

Rules:

- trust tiers do **not** bypass ordinary runtime permissions for user data
- trust tiers may affect eligibility, warnings, and approval friction for privileged entitlements
- the signed capability manifest remains part of the app's contract regardless of trust tier

A Directory-verified app still needs camera consent. A self-signed app can still be useful and installable. The difference is in how much unusual system power the platform is willing to grant and how strongly it warns before doing so.

### 13. Developer-facing API shape

Expose's public SDK should hide most of the machinery.

Preferred developer experience:

- call `Camera.startPreview()` rather than manually requesting a token
- call `Photos.presentPicker()` to get selected assets
- request background location only through an explicit escalation path
- declare special roles in metadata and trigger dedicated enable flows when needed

Developers should think in terms of:

- what they want to do
- when they need to escalate
- what kind of handle or object they receive back

They should not need to think in terms of raw permission bits or hand-built authorization headers.

## Alternatives considered

### Android-style manifest permissions as the primary model

Rejected. Broad manifest declarations create noisy install-time or coarse runtime consent and do not map cleanly to selected-item access or revocable session authority.

### Service-local permission systems with no shared broker

Rejected. This would produce inconsistent prompts, duplicate policy logic, weak auditability, and drifting user experience across services.

### Routing every privileged operation through the broker

Rejected. Too much latency, too much centralization, and too much blast radius if the broker stalls.

### Trust tier bypasses for ordinary permissions

Rejected. It would make the trust system feel like a backdoor around user consent and would contradict LLP 0020.

## Implementation plan

### Phase 1: Policy vocabulary and manifests

- finalize capability classes and scopes
- align the package capability manifest schema in LLP 0009 with the broker model
- distinguish direct-access declarations from ephemeral broker-owned flows and durable brokered access
- define the closed set of regulated background modes
- define which powers are ordinary permissions versus privileged entitlements
- define prompt-eligibility rules shared across services

### Phase 2: Broker and service library

- implement the capability broker service
- implement persistent grant storage and audit records
- implement grant-generation tracking and revocation subscriptions
- build shared Binder-side validation libraries for system services

### Phase 3: Picker-first system surfaces

- ship photo picker, contact picker, and import/export panels as first-class brokered flows
- define object-handle lifetimes and persistence rules
- implement broker-mediated derived-handle handoff for Share, Open In, and related chooser flows

### Phase 4: Special Access flows

- build dedicated settings and approval flows for keyboard, accessibility, VPN, wake-word activation, and device-administration-style roles
- encode the baseline eligibility matrix into those flows
- add system indicators and active-owner state where required
- build separate approval and indicator flows for regulated background modes that are not treated as generic Special Access

### Phase 5: SDK integration

- update Expose and Expo-facing APIs so ordinary app code uses the broker model without manual token handling
- make escalation paths explicit in the SDK

## Open questions

1. **Lease wire format.** Should services validate opaque broker IDs against local broker-backed caches, or should the broker mint compact authenticated lease blobs that services can validate directly, provided the revocation-channel requirements above are still met?

2. **Contacts handle semantics.** Should selected-contact grants return immutable snapshots, live handles into the contacts database, or both?

3. **Enterprise policy overlay.** How should managed-device or work-profile policy restrict or pre-grant capabilities without corrupting the core user-facing model?

4. **Non-user-mediated delegation.** Beyond broker-owned share and chooser flows, should Expose eventually support explicit app-to-app delegation primitives, or should capabilities remain non-transferable except through system-owned mediation?
